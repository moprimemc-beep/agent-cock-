from __future__ import annotations

import json
import logging

from .analysis.website_analyzer import WebsiteAnalyzer
from .compliance import ExclusionList
from .config import Settings
from .db.models import Lead
from .db.session import get_session
from .dedup import build_dedup_key
from .scoring.lead_scorer import LeadScorer
from .sources.osm_overpass import OverpassSource

logger = logging.getLogger(__name__)


def _iter_targets(regions: list[dict], trades: list[dict]):
    for region in regions:
        bundesland = region.get("bundesland", "unbekannt")
        for city in region.get("cities", []):
            for trade in trades:
                yield bundesland, city, trade


def run_daily(settings: Settings) -> dict:
    research_cfg = settings.research
    analysis_cfg = settings.analysis
    scoring_cfg = settings.scoring
    compliance_cfg = settings.compliance

    source = OverpassSource(
        overpass_url=research_cfg.get("overpass_url", "https://overpass-api.de/api/interpreter"),
        timeout=research_cfg.get("request_timeout_seconds", 30),
    )
    analyzer = WebsiteAnalyzer(
        timeout=analysis_cfg.get("request_timeout_seconds", 10),
        user_agent=analysis_cfg.get("user_agent", "HandwerkLeadgenBot/1.0"),
    )
    scorer = LeadScorer(thresholds=scoring_cfg.get("thresholds"))
    exclusion_list = ExclusionList(compliance_cfg.get("exclusion_list_path", "config/exclusion_list.txt"))

    daily_limit = research_cfg.get("daily_limit", 25)
    regions = research_cfg.get("regions", [])
    trades = research_cfg.get("trades", [])

    stats = {"gefunden": 0, "neu": 0, "duplikate": 0, "ausgeschlossen": 0, "fehler": 0}

    with get_session() as session:
        existing_source_ids = {row[0] for row in session.query(Lead.source_id).all()}
        existing_dedup_keys = {row[0] for row in session.query(Lead.dedup_key).all()}

        new_count = 0
        for bundesland, city, trade in _iter_targets(regions, trades):
            if new_count >= daily_limit:
                break

            try:
                companies = source.find_companies(trade, bundesland, city)
            except Exception:
                logger.exception("Fehler bei der Recherche fuer %s in %s", trade.get("label"), city)
                stats["fehler"] += 1
                continue

            for company in companies:
                if new_count >= daily_limit:
                    break

                stats["gefunden"] += 1

                if company.source_id in existing_source_ids:
                    stats["duplikate"] += 1
                    continue

                dedup_key = build_dedup_key(company.name, company.city)
                if dedup_key in existing_dedup_keys:
                    stats["duplikate"] += 1
                    continue

                excluded = exclusion_list.is_excluded(company.name, company.website)

                analysis = None
                if company.website and not excluded:
                    try:
                        analysis = analyzer.analyze(company.website)
                    except Exception:
                        logger.exception("Fehler bei der Website-Analyse: %s", company.website)
                        stats["fehler"] += 1

                result = scorer.score(company, analysis)

                lead = Lead(
                    company_name=company.name,
                    branche_key=company.branche_key,
                    branche_label=company.branche_label,
                    city=company.city,
                    bundesland=company.bundesland,
                    address=company.address,
                    website=company.website,
                    contact_phone=company.phone,
                    contact_email=company.email,
                    source=company.source,
                    source_id=company.source_id,
                    dedup_key=dedup_key,
                    has_website=bool(company.website),
                    website_analysis_json=json.dumps(analysis.to_dict(), ensure_ascii=False) if analysis else None,
                    lead_score=result.score,
                    score_reasons_json=json.dumps(result.reasons, ensure_ascii=False),
                    status="ausgeschlossen" if excluded else "neu",
                    opted_out=excluded,
                )
                session.add(lead)
                existing_source_ids.add(company.source_id)
                existing_dedup_keys.add(dedup_key)
                new_count += 1

                if excluded:
                    stats["ausgeschlossen"] += 1
                else:
                    stats["neu"] += 1

    logger.info("Taeglicher Lauf abgeschlossen: %s", stats)
    return stats
