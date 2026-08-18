from __future__ import annotations

from dataclasses import dataclass

from ..analysis.website_analyzer import WebsiteAnalysis
from ..sources.base import RawCompany


@dataclass
class ScoreResult:
    score: int
    reasons: list[str]


class LeadScorer:
    """Regelbasiertes, nachvollziehbares Scoring (0-100) mit Begruendung je Punkt.

    Gewichtung:
      - Erreichbarkeit/Basisdaten:   max 20
      - Website-Bedarf:              max 50 (keine/fehlerhafte/veraltete Website = hoher Bedarf)
      - Branchen-/Regionsrelevanz:   max 20
      - Kontaktierbarkeit:           max 10
    """

    def __init__(self, thresholds: dict | None = None):
        self.thresholds = thresholds or {"sehr_gut": 90, "gut": 75, "mittel": 50}

    def score(self, company: RawCompany, analysis: WebsiteAnalysis | None) -> ScoreResult:
        points = 0
        reasons: list[str] = []

        # 1) Erreichbarkeit / Basisdaten (max 20)
        if company.phone:
            points += 10
            reasons.append("+10 Telefonnummer oeffentlich verfuegbar")
        else:
            reasons.append("+0 Keine Telefonnummer gefunden")

        if company.address:
            points += 5
            reasons.append("+5 Vollstaendige Adresse vorhanden")
        if company.email:
            points += 5
            reasons.append("+5 Geschaeftliche E-Mail-Adresse oeffentlich verfuegbar")

        # 2) Website-Bedarf (max 50)
        if not company.website:
            points += 50
            reasons.append("+50 Keine Website vorhanden - hoher Handlungsbedarf")
        elif analysis is None:
            points += 20
            reasons.append("+20 Website vorhanden, aber nicht analysierbar (z.B. robots.txt oder nicht erreichbar)")
        elif not analysis.reachable:
            points += 45
            reasons.append("+45 Website nicht erreichbar/defekt - wirkt vernachlaessigt")
        else:
            issue_count = len(analysis.issues)
            website_need_points = min(45, issue_count * 7)
            points += website_need_points
            reasons.append(f"+{website_need_points} {issue_count} Schwachstellen auf der bestehenden Website erkannt")
            for issue in analysis.issues:
                reasons.append(f"  - Schwachstelle: {issue}")
            if analysis.professional_impression == "modern":
                reasons.append("Hinweis: Website wirkt bereits modern - ggf. geringere Prioritaet")

        # 3) Branchen-/Regionsrelevanz (max 20)
        points += 15
        reasons.append(f"+15 Branche passt zum Zielkundenprofil ({company.branche_label})")
        if company.bundesland:
            points += 5
            reasons.append("+5 Region eindeutig zuordenbar")

        # 4) Kontaktierbarkeit (max 10)
        if company.phone or company.email:
            points += 10
            reasons.append("+10 Mindestens ein direkter Kontaktkanal vorhanden")
        else:
            reasons.append("+0 Kein direkter Kontaktkanal gefunden - Lead schwer erreichbar")

        final_score = max(0, min(100, points))
        reasons.insert(0, f"Gesamtscore: {final_score}/100")
        return ScoreResult(score=final_score, reasons=reasons)

    def category(self, score: int) -> str:
        if score >= self.thresholds.get("sehr_gut", 90):
            return "sehr guter Lead"
        if score >= self.thresholds.get("gut", 75):
            return "guter Lead"
        if score >= self.thresholds.get("mittel", 50):
            return "mittelmaessig"
        return "nicht priorisieren"
