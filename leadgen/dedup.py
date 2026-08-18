from __future__ import annotations

import re

# Wichtig: laengere/zusammengesetzte Rechtsformen zuerst, damit sie vor den
# kuerzeren Teilstrings (z.B. "kg" in "gmbh & co. kg") entfernt werden.
_LEGAL_SUFFIXES = [
    "gmbh & co. kg",
    "gmbh & co kg",
    "gmbh",
    "e.k.",
    "e.g.",
    "ohg",
    "gbr",
    "kg",
    "ag",
    "ug",
    "inh.",
    "inhaber",
]


def normalize_company_name(name: str) -> str:
    normalized = name.lower().strip()
    for suffix in _LEGAL_SUFFIXES:
        normalized = normalized.replace(suffix, "")
    normalized = re.sub(r"[^a-z0-9äöüß]+", "", normalized)
    return normalized


def build_dedup_key(name: str, city: str) -> str:
    return f"{normalize_company_name(name)}|{normalize_company_name(city)}"
