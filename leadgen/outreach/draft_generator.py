from __future__ import annotations

import json
from pathlib import Path

from ..db.models import Lead

TEMPLATE_PATH = Path(__file__).parent / "templates" / "default_de.txt"


class DraftGenerator:
    """Erzeugt einen personalisierten E-Mail-ENTWURF fuer einen Lead.

    Es wird nichts versendet - siehe leadgen/outreach/send.py. Der Text
    bezieht sich ausschliesslich auf tatsaechlich erkannte Schwachstellen
    (aus den gespeicherten Score-Gruenden) bzw. das Fehlen einer Website und
    enthaelt keine erfundenen Behauptungen.
    """

    def __init__(self, sender_name: str, company_name: str, template_path: Path = TEMPLATE_PATH):
        self.sender_name = sender_name
        self.company_name = company_name
        self.template_path = Path(template_path)

    def generate(self, lead: Lead) -> tuple[str, str]:
        if lead.opted_out:
            raise ValueError(f"Lead {lead.id} ist von der Kontaktaufnahme ausgeschlossen (Opt-out).")

        reasons = json.loads(lead.score_reasons_json or "[]")
        issue_lines = [r.replace("  - Schwachstelle: ", "") for r in reasons if r.startswith("  - Schwachstelle:")]

        if not lead.has_website:
            situation = (
                "ist uns aufgefallen, dass Ihr Unternehmen aktuell online nicht mit einer eigenen "
                "Website auffindbar ist"
            )
        elif issue_lines:
            top_issues = issue_lines[:2]
            situation = (
                "haben wir uns Ihre Website kurz angesehen und dabei ein paar Punkte bemerkt, die "
                "sich verbessern liessen: " + "; ".join(top_issues)
            )
        else:
            situation = "sind wir auf Ihr Unternehmen aufmerksam geworden"

        template = self.template_path.read_text(encoding="utf-8")
        body = template.format(
            firma=lead.company_name,
            stadt=lead.city,
            branche=lead.branche_label,
            situation=situation,
            absender_name=self.sender_name,
            absender_firma=self.company_name,
        )
        subject = f"Kurze Frage zu {lead.company_name} und Ihrem Online-Auftritt"
        return subject, body
