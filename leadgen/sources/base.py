from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RawCompany:
    """Ein aus einer Quelle recherchiertes Unternehmen (unbewertet)."""

    name: str
    branche_key: str
    branche_label: str
    city: str
    bundesland: str
    address: str | None
    website: str | None
    phone: str | None
    email: str | None
    source: str
    source_id: str


class LeadSource(ABC):
    """Basisklasse fuer Datenquellen zur Unternehmensrecherche.

    Weitere Quellen (z.B. eine Places-API) implementieren find_companies()
    und liefern ausschliesslich echte, oeffentlich verfuegbare Daten.
    """

    name: str = "base"

    @abstractmethod
    def find_companies(self, trade: dict, bundesland: str, city: str) -> list[RawCompany]:
        raise NotImplementedError
