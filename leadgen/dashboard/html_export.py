from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ..db.models import Lead

_ROW_TEMPLATE = """
<tr>
  <td>{id}</td>
  <td>{company_name}</td>
  <td>{branche_label}</td>
  <td>{city}</td>
  <td class="score score-{score_class}">{lead_score}</td>
  <td>{website}</td>
  <td>{status}</td>
</tr>
"""

_PAGE_TEMPLATE = """<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>Handwerk-Leads Dashboard</title>
<style>
  body {{ font-family: sans-serif; margin: 2rem; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #ccc; padding: 0.4rem 0.6rem; text-align: left; }}
  th {{ background: #222; color: #fff; }}
  .score-hoch {{ background: #d4f4dd; font-weight: bold; }}
  .score-mittel {{ background: #fff4cc; }}
  .score-niedrig {{ background: #f8d7da; }}
</style>
</head>
<body>
<h1>Handwerk-Leads Dashboard</h1>
<p>Stand: {generated_at}</p>
<table>
<thead>
<tr><th>ID</th><th>Firma</th><th>Branche</th><th>Stadt</th><th>Score</th><th>Website</th><th>Status</th></tr>
</thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>
"""


def _score_class(score: int) -> str:
    if score >= 75:
        return "hoch"
    if score >= 50:
        return "mittel"
    return "niedrig"


def export_html(leads: list[Lead], output_path: str | Path) -> Path:
    sorted_leads = sorted(leads, key=lambda lead: lead.lead_score, reverse=True)
    rows = "".join(
        _ROW_TEMPLATE.format(
            id=lead.id,
            company_name=lead.company_name,
            branche_label=lead.branche_label,
            city=lead.city,
            lead_score=lead.lead_score,
            score_class=_score_class(lead.lead_score),
            website=lead.website or "- keine -",
            status=lead.status,
        )
        for lead in sorted_leads
    )
    html = _PAGE_TEMPLATE.format(generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"), rows=rows)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path
