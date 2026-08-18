from __future__ import annotations

import logging
import time

import requests

from .base import LeadSource, RawCompany

logger = logging.getLogger(__name__)


class OverpassSource(LeadSource):
    """Findet Handwerksbetriebe ueber die OpenStreetMap Overpass API.

    Nutzt oeffentlich lizenzierte OSM-Daten (ODbL), kein Login/API-Key noetig.
    Siehe https://overpass-api.de/ - Nutzungsrichtlinien (moderates
    Anfragetempo, aussagekraeftiger User-Agent) werden hier beruecksichtigt.
    """

    name = "osm_overpass"

    def __init__(self, overpass_url: str, timeout: int = 30, request_delay: float = 1.5):
        self.overpass_url = overpass_url
        self.timeout = timeout
        self.request_delay = request_delay

    def _build_query(self, osm_tags: list[str], city: str) -> str:
        filters = []
        for tag in osm_tags:
            key, _, value = tag.partition("=")
            for element in ("node", "way"):
                filters.append(f'{element}["{key}"="{value}"](area.searchArea);')
        filters_str = "\n  ".join(filters)
        return f"""
[out:json][timeout:{self.timeout}];
area["name"="{city}"]["boundary"="administrative"]->.searchArea;
(
  {filters_str}
);
out center tags;
""".strip()

    def find_companies(self, trade: dict, bundesland: str, city: str) -> list[RawCompany]:
        query = self._build_query(trade["osm_tags"], city)
        try:
            response = requests.post(
                self.overpass_url,
                data={"data": query},
                headers={"User-Agent": "HandwerkLeadgenBot/1.0"},
                timeout=self.timeout,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            logger.warning(
                "Overpass-Anfrage fuer %s in %s fehlgeschlagen: %s", trade.get("label"), city, exc
            )
            return []
        finally:
            time.sleep(self.request_delay)

        try:
            data = response.json()
        except ValueError:
            logger.warning("Overpass-Antwort fuer %s in %s war kein gueltiges JSON", trade.get("label"), city)
            return []

        companies: list[RawCompany] = []
        for element in data.get("elements", []):
            tags = element.get("tags", {})
            name = tags.get("name")
            if not name:
                continue  # Ohne Namen kein verwertbarer Lead

            website = tags.get("website") or tags.get("contact:website")
            phone = tags.get("phone") or tags.get("contact:phone")
            email = tags.get("email") or tags.get("contact:email")

            street_parts = [tags.get("addr:street", ""), tags.get("addr:housenumber", "")]
            street = " ".join(p for p in street_parts if p).strip()
            addr_city = tags.get("addr:city", city)
            postcode = tags.get("addr:postcode", "")
            address = ", ".join(p for p in [street, f"{postcode} {addr_city}".strip()] if p) or None

            companies.append(
                RawCompany(
                    name=name.strip(),
                    branche_key=trade["key"],
                    branche_label=trade["label"],
                    city=addr_city or city,
                    bundesland=bundesland,
                    address=address,
                    website=website,
                    phone=phone,
                    email=email,
                    source=self.name,
                    source_id=f"{element['type']}/{element['id']}",
                )
            )

        logger.info("Overpass: %d Treffer fuer %s in %s", len(companies), trade.get("label"), city)
        return companies
