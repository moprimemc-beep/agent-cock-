from __future__ import annotations

import datetime as dt
import logging
import re
from dataclasses import asdict, dataclass, field
from urllib import robotparser
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

CTA_KEYWORDS = [
    "jetzt anrufen",
    "angebot anfordern",
    "kontaktieren sie uns",
    "termin vereinbaren",
    "kostenlos anfragen",
    "jetzt anfragen",
    "anfrage senden",
    "rueckruf",
    "rückruf",
]
TRUST_KEYWORDS = [
    "meisterbetrieb",
    "innung",
    "zertifiziert",
    "referenzen",
    "kundenbewertungen",
    "tuev",
    "tüv",
    "handwerkskammer",
    "garantie",
]
COPYRIGHT_RE = re.compile(r"(?:©|copyright)\s*(\d{4})", re.IGNORECASE)


@dataclass
class WebsiteAnalysis:
    url: str
    reachable: bool
    final_url: str | None = None
    status_code: int | None = None
    response_time_seconds: float | None = None
    uses_https: bool = False
    has_viewport_meta: bool = False
    has_title: bool = False
    title_text: str | None = None
    has_contact_form: bool = False
    has_mailto: bool = False
    has_tel_link: bool = False
    has_impressum: bool = False
    has_datenschutz: bool = False
    has_cta: bool = False
    has_mixed_content: bool = False
    copyright_year: int | None = None
    positives: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    # modern | veraltet | neutral | unbekannt
    professional_impression: str = "unbekannt"

    def to_dict(self) -> dict:
        return asdict(self)


class WebsiteAnalyzer:
    """Analysiert eine Unternehmenswebsite anhand einfacher, nachvollziehbarer Heuristiken.

    Wichtig: es wird ausschliesslich die oeffentlich abrufbare Startseite per
    einfachem GET-Request geladen. Keine Umgehung von Logins/Captchas, robots.txt
    wird respektiert. Die Ladezeit ist nur eine grobe Naeherung (HTML-Dokument
    ohne Folge-Ressourcen), keine echte Lighthouse-Messung.
    """

    def __init__(self, timeout: int = 10, user_agent: str = "HandwerkLeadgenBot/1.0", max_retries: int = 1):
        self.timeout = timeout
        self.user_agent = user_agent
        self.max_retries = max_retries

    def _normalize_url(self, url: str) -> str:
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        return url

    def _robots_allowed(self, url: str) -> bool:
        try:
            parsed = urlparse(url)
            robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
            parser = robotparser.RobotFileParser()
            parser.set_url(robots_url)
            parser.read()
            return parser.can_fetch(self.user_agent, url)
        except Exception:
            # Bei Unklarheit (z.B. robots.txt nicht lesbar) nicht blockieren.
            return True

    def analyze(self, url: str) -> WebsiteAnalysis:
        norm_url = self._normalize_url(url)

        if not self._robots_allowed(norm_url):
            logger.info("robots.txt untersagt Zugriff auf %s", norm_url)
            analysis = WebsiteAnalysis(url=url, reachable=False)
            analysis.issues.append("robots.txt untersagt automatisierten Zugriff - Analyse uebersprungen")
            return analysis

        try:
            response = requests.get(
                norm_url,
                timeout=self.timeout,
                headers={"User-Agent": self.user_agent},
                allow_redirects=True,
            )
        except requests.RequestException as exc:
            logger.info("Website nicht erreichbar (%s): %s", url, exc)
            analysis = WebsiteAnalysis(url=url, reachable=False)
            analysis.issues.append("Website nicht erreichbar")
            return analysis

        analysis = WebsiteAnalysis(
            url=url,
            reachable=response.ok,
            final_url=response.url,
            status_code=response.status_code,
            response_time_seconds=response.elapsed.total_seconds(),
            uses_https=response.url.startswith("https://"),
        )

        if not response.ok:
            analysis.issues.append(f"HTTP-Statuscode {response.status_code}")
            return analysis

        if analysis.uses_https:
            analysis.positives.append("HTTPS aktiv")
        else:
            analysis.issues.append("Keine HTTPS-Verschluesselung")

        soup = BeautifulSoup(response.text, "lxml")

        viewport = soup.find("meta", attrs={"name": "viewport"})
        analysis.has_viewport_meta = viewport is not None
        if analysis.has_viewport_meta:
            analysis.positives.append("Mobile-Viewport vorhanden (mobiloptimiert)")
        else:
            analysis.issues.append("Kein Viewport-Meta-Tag - vermutlich nicht mobiloptimiert")

        title = soup.find("title")
        analysis.has_title = bool(title and title.get_text(strip=True))
        analysis.title_text = title.get_text(strip=True) if title else None
        if not analysis.has_title:
            analysis.issues.append("Kein aussagekraeftiger Seitentitel")

        text_lower = soup.get_text(" ", strip=True).lower()
        links_text = " ".join(a.get_text(" ", strip=True).lower() for a in soup.find_all("a"))
        buttons_text = " ".join(b.get_text(" ", strip=True).lower() for b in soup.find_all("button"))
        combined_interactive = f"{links_text} {buttons_text}"

        analysis.has_contact_form = soup.find("form") is not None
        analysis.has_mailto = soup.find("a", href=re.compile(r"^mailto:", re.I)) is not None
        analysis.has_tel_link = soup.find("a", href=re.compile(r"^tel:", re.I)) is not None

        if analysis.has_contact_form or analysis.has_mailto or analysis.has_tel_link:
            analysis.positives.append("Klare Kontaktmoeglichkeit vorhanden")
        else:
            analysis.issues.append("Keine klare Kontaktmoeglichkeit (kein Formular, kein mailto/tel-Link) gefunden")

        analysis.has_impressum = "impressum" in links_text
        analysis.has_datenschutz = "datenschutz" in links_text
        if analysis.has_impressum:
            analysis.positives.append("Impressum verlinkt (Vertrauenssignal)")
        else:
            analysis.issues.append("Kein Impressum-Link gefunden")

        analysis.has_cta = any(kw in combined_interactive for kw in CTA_KEYWORDS)
        if analysis.has_cta:
            analysis.positives.append("Erkennbarer Call-to-Action vorhanden")
        else:
            analysis.issues.append("Kein klarer Call-to-Action erkennbar")

        found_trust = [kw for kw in TRUST_KEYWORDS if kw in text_lower]
        if found_trust:
            analysis.positives.append("Vertrauenssignale gefunden: " + ", ".join(found_trust[:3]))

        match = COPYRIGHT_RE.search(response.text)
        if match:
            year = int(match.group(1))
            analysis.copyright_year = year
            current_year = dt.date.today().year
            if current_year - year >= 3:
                analysis.issues.append(f"Copyright-Jahr wirkt veraltet ({year})")

        if analysis.uses_https:
            http_resources = soup.find_all(src=re.compile(r"^http://"))
            analysis.has_mixed_content = len(http_resources) > 0
            if analysis.has_mixed_content:
                analysis.issues.append("Mixed Content: unverschluesselte Ressourcen auf HTTPS-Seite")

        if analysis.response_time_seconds and analysis.response_time_seconds > 3:
            analysis.issues.append(
                f"Langsame Antwortzeit (~{analysis.response_time_seconds:.1f}s fuer das HTML-Dokument)"
            )

        score_balance = len(analysis.positives) - len(analysis.issues)
        if score_balance >= 3:
            analysis.professional_impression = "modern"
        elif score_balance <= -2:
            analysis.professional_impression = "veraltet"
        else:
            analysis.professional_impression = "neutral"

        return analysis
