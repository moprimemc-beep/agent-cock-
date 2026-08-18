# Handwerk Lead-Generation-Agent

Automatisiertes System, das deutsche Handwerksunternehmen recherchiert, deren
Online-Auftritt analysiert und daraus priorisierte, nachvollziehbar bewertete
Leads in einer Datenbank speichert.

**Wichtig:** E-Mail-Versand ist aktuell deaktiviert. Das System erzeugt nur
personalisierte E-Mail-**Entwürfe** (`leadgen draft <lead_id>`). Der
automatische Versand wird erst nach einem erfolgreichen Testlauf und
ausdrücklicher Freigabe implementiert (siehe `leadgen/outreach/send.py`).

## Architektur

```
leadgen/
  config.py            Laedt .env + config.yaml
  logging_config.py    Konsole + rotierende Log-Datei (logs/leadgen.log)
  dedup.py             Normalisierung/Dedup-Key fuer Firmennamen
  compliance.py         Ausschluss-/Opt-out-Liste (config/exclusion_list.txt)
  db/
    models.py           SQLAlchemy-Modelle: Lead, EmailDraft
    session.py           Engine/Session (SQLite -> spaeter Postgres per DATABASE_URL)
  sources/
    base.py              Interface LeadSource / RawCompany
    osm_overpass.py       Recherche ueber OpenStreetMap Overpass API (kostenlos, kein Key)
  analysis/
    website_analyzer.py   Website-Heuristiken (Mobile, HTTPS, Kontakt, CTA, Trust, ...)
  scoring/
    lead_scorer.py         Regelbasiertes 0-100-Scoring mit Begruendung
  outreach/
    draft_generator.py     Erzeugt personalisierten E-Mail-ENTWURF
    send.py                 Platzhalter, wirft NotImplementedError (Versand noch aus)
  dashboard/
    cli_dashboard.py        Konsolen-Tabelle, sortiert nach Score
    html_export.py           Statischer HTML-Export
  pipeline.py             Orchestriert: recherchieren -> analysieren -> bewerten -> speichern
  scheduler.py            Optionaler Dauerprozess fuer taeglichen Automatiklauf (APScheduler)
  cli.py                  Kommandozeilen-Einstiegspunkt
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # DATABASE_URL etc. bei Bedarf anpassen
```

## Nutzung

```bash
# Datenbank initialisieren
python -m leadgen.cli init-db

# Einen kompletten Recherche-/Bewertungslauf ausfuehren
python -m leadgen.cli run

# Leads ansehen (nach Score sortiert)
python -m leadgen.cli dashboard
python -m leadgen.cli dashboard --min-score 75 --format html --output data/dashboard.html

# E-Mail-Entwurf fuer einen Lead erzeugen (KEIN Versand)
python -m leadgen.cli draft 1

# Lead manuell als kontaktiert markieren (z.B. nach manuellem Versand)
python -m leadgen.cli mark-contacted 1

# Firma/Domain dauerhaft ausschliessen (Opt-out)
python -m leadgen.cli opt-out "Musterfirma GmbH"
```

## Automatisierung

Zwei Optionen, gleichwertig nutzbar:

1. **OS-Cron** (empfohlen fuer Server): täglich um 08:00 Uhr
   ```
   0 8 * * * cd /pfad/zum/projekt && .venv/bin/python -m leadgen.cli run >> logs/cron.log 2>&1
   ```
2. **Eingebauter Scheduler** (blockierender Prozess, z.B. als systemd-Service):
   ```bash
   python -m leadgen.cli schedule
   ```
   Uhrzeit ist in `config.yaml` unter `schedule.daily_time` einstellbar.

Der Tagesumfang (Anzahl neuer Unternehmen pro Lauf) ist in `config.yaml`
unter `research.daily_limit` einstellbar. Bereits bekannte Unternehmen
(gleiche Quelle+ID oder gleicher normalisierter Name+Stadt) werden
automatisch uebersprungen.

## Konfiguration

- `config.yaml` – Regionen, Gewerke, Tageslimit, Scoring-Schwellen, Scheduler-Uhrzeit
- `.env` (aus `.env.example`) – Secrets/Verbindungsdaten, niemals in Git
- `config/exclusion_list.txt` – Firmen/Domains, die nie recherchiert/kontaktiert werden

## Lead Score

0–100, transparent und regelbasiert (siehe `leadgen/scoring/lead_scorer.py`):

- 90–100 = sehr guter Lead
- 75–89 = guter Lead
- 50–74 = mittelmaessig
- 0–49 = nicht priorisieren

Jeder Lead speichert die konkreten Gruende (`score_reasons_json`), z.B.
"Keine Website vorhanden", "Kein Viewport-Meta-Tag", "Kein Impressum-Link".
Fehlt eine Information, wird sie nicht erfunden, sondern als `None`/unbekannt
gespeichert.

## Rechtliches / Datenschutz

- Datenquelle ist OpenStreetMap (Overpass API), oeffentlich lizenzierte
  Geschaeftsdaten (ODbL), kein Login, kein Key noetig.
- Die Website-Analyse laedt nur die oeffentliche Startseite per einfachem
  GET-Request, respektiert `robots.txt` und umgeht keine Logins/Captchas.
- Es werden ausschliesslich oeffentlich verfuegbare **geschaeftliche**
  Kontaktdaten gespeichert (z.B. aus dem Impressum/Firmenprofil), keine
  privaten E-Mail-Adressen.
- `config/exclusion_list.txt` und das `opted_out`-Flag werden bei jedem Lauf
  und vor jedem E-Mail-Entwurf geprueft.
- Vor produktivem Einsatz zusaetzlich pruefen: eigene Impressumspflicht,
  DSGVO-Grundlage fuer B2B-Kaltakquise, Wettbewerbsrecht (UWG) fuer den
  spaeteren E-Mail-Versand.

## Roadmap (Erweiterungspunkte)

RECHERCHE → LEAD-SCORING → CRM/DATENBANK → E-MAIL-ENTWURF → **E-MAIL-VERSAND**
→ ANTWORT-ERKENNUNG → FOLLOW-UP

Die ersten vier Stufen sind implementiert. Naechste Schritte:

1. **E-Mail-Versand**: `leadgen/outreach/send.py` implementieren (SMTP-Daten
   liegen bereits vorbereitet in `.env`), inkl. Freigabe-Workflow
   (`approved_for_sending`-Flag ist im `EmailDraft`-Modell bereits vorhanden).
2. **Antwort-Erkennung**: IMAP/Webhook-Auswertung eingehender Antworten,
   Verknuepfung mit `Lead`/`EmailDraft`.
3. **Follow-up**: zeitgesteuerte Zweit-/Drittansprache fuer Leads ohne
   Antwort, basierend auf `contacted`/`status`.

## Tests

Kleine, netzwerkfreie Tests fuer Scoring und Duplikaterkennung:

```bash
python tests/test_scoring.py
python tests/test_dedup.py
```
