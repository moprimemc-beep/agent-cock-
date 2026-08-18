from __future__ import annotations

import logging
from pathlib import Path

import click

from .compliance import ExclusionList
from .config import get_settings
from .dashboard.cli_dashboard import print_leads_table
from .dashboard.html_export import export_html
from .db.models import EmailDraft, Lead
from .db.session import get_session, init_db
from .logging_config import setup_logging
from .outreach.draft_generator import DraftGenerator
from .pipeline import run_daily

logger = logging.getLogger(__name__)


def _bootstrap():
    settings = get_settings()
    setup_logging(settings.log_level)
    init_db(settings.database_url)
    return settings


@click.group()
def cli():
    """Handwerk Lead-Generation-Agent.

    E-Mail-Versand ist in dieser Phase deaktiviert - "draft" erzeugt nur
    Entwuerfe, es wird nichts automatisch verschickt.
    """


@cli.command("init-db")
def init_database():
    """Datenbank initialisieren (Tabellen anlegen, falls noch nicht vorhanden)."""
    settings = _bootstrap()
    click.echo(f"Datenbank bereit: {settings.database_url}")


@cli.command()
def run():
    """Kompletten taeglichen Lauf ausfuehren: recherchieren, analysieren, bewerten, speichern."""
    settings = _bootstrap()
    stats = run_daily(settings)
    click.echo(f"Fertig: {stats}")


@cli.command()
def schedule():
    """Automatiklauf gemaess config.yaml (schedule.daily_time) blockierend starten."""
    from .scheduler import start

    start()


@cli.command()
@click.option("--min-score", default=0, show_default=True, type=int)
@click.option("--show-contacted/--hide-contacted", default=True)
@click.option("--format", "output_format", type=click.Choice(["table", "html"]), default="table")
@click.option("--output", default="data/dashboard.html", show_default=True)
def dashboard(min_score: int, show_contacted: bool, output_format: str, output: str):
    """Leads anzeigen, sortiert nach Lead Score."""
    _bootstrap()
    with get_session() as session:
        leads = session.query(Lead).all()
        if output_format == "table":
            print_leads_table(leads, min_score=min_score, show_contacted=show_contacted)
        else:
            path = export_html([lead for lead in leads if lead.lead_score >= min_score], output)
            click.echo(f"HTML-Dashboard geschrieben: {path}")


@cli.command()
@click.argument("lead_id", type=int)
def draft(lead_id: int):
    """Personalisierten E-Mail-ENTWURF fuer einen Lead erzeugen (wird NICHT versendet)."""
    settings = _bootstrap()
    email_cfg = settings.email
    generator = DraftGenerator(
        sender_name=email_cfg.get("sender_name", "Ihr Name"),
        company_name=email_cfg.get("company_name", "Ihre Agentur"),
    )
    with get_session() as session:
        lead = session.get(Lead, lead_id)
        if not lead:
            raise click.ClickException(f"Lead {lead_id} nicht gefunden.")

        subject, body = generator.generate(lead)
        email_draft = EmailDraft(lead_id=lead.id, subject=subject, body=body)
        session.add(email_draft)
        session.flush()

        out_dir = Path("data/drafts")
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"lead_{lead.id}_draft_{email_draft.id}.txt"
        out_path.write_text(f"Betreff: {subject}\n\n{body}", encoding="utf-8")

    click.echo(f"Entwurf gespeichert: {out_path}")
    click.echo("\n--- ENTWURF (nicht versendet) ---\n")
    click.echo(f"Betreff: {subject}\n")
    click.echo(body)


@cli.command("mark-contacted")
@click.argument("lead_id", type=int)
def mark_contacted(lead_id: int):
    """Lead manuell als kontaktiert markieren."""
    _bootstrap()
    with get_session() as session:
        lead = session.get(Lead, lead_id)
        if not lead:
            raise click.ClickException(f"Lead {lead_id} nicht gefunden.")
        lead.contacted = True
        lead.status = "kontaktiert"
    click.echo(f"Lead {lead_id} als kontaktiert markiert.")


@cli.command("opt-out")
@click.argument("entry")
def opt_out(entry: str):
    """Firma/Domain zur Ausschlussliste hinzufuegen und bestehende Leads markieren."""
    settings = _bootstrap()
    exclusion_list = ExclusionList(settings.compliance.get("exclusion_list_path", "config/exclusion_list.txt"))
    exclusion_list.add(entry)
    with get_session() as session:
        leads = session.query(Lead).all()
        updated = 0
        for lead in leads:
            if exclusion_list.is_excluded(lead.company_name, lead.website):
                lead.opted_out = True
                lead.status = "ausgeschlossen"
                updated += 1
    click.echo(f"'{entry}' zur Ausschlussliste hinzugefuegt. {updated} bestehende Leads aktualisiert.")


if __name__ == "__main__":
    cli()
