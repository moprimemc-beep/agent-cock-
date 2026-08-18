from __future__ import annotations

from rich.console import Console
from rich.table import Table

from ..db.models import Lead

console = Console()


def print_leads_table(
    leads: list[Lead],
    min_score: int = 0,
    show_contacted: bool = True,
    show_opted_out: bool = False,
) -> None:
    table = Table(title="Handwerk-Leads (sortiert nach Lead Score)")
    table.add_column("ID", justify="right")
    table.add_column("Firma")
    table.add_column("Branche")
    table.add_column("Stadt")
    table.add_column("Score", justify="right")
    table.add_column("Website")
    table.add_column("Status")
    table.add_column("Kontaktiert")
    table.add_column("Opt-out")

    filtered = [
        lead
        for lead in leads
        if lead.lead_score >= min_score
        and (show_contacted or not lead.contacted)
        and (show_opted_out or not lead.opted_out)
    ]
    filtered.sort(key=lambda lead: lead.lead_score, reverse=True)

    for lead in filtered:
        table.add_row(
            str(lead.id),
            lead.company_name,
            lead.branche_label,
            lead.city,
            str(lead.lead_score),
            lead.website or "- keine -",
            lead.status,
            "ja" if lead.contacted else "nein",
            "ja" if lead.opted_out else "nein",
        )

    console.print(table)
    console.print(f"\n{len(filtered)} Leads angezeigt (von {len(leads)} gesamt).")
