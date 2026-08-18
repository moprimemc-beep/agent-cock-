from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ExclusionList:
    """Verwaltet Ausschluss-/Opt-out-Listen (Firmenname oder Domain, eine pro Zeile).

    Wird vor dem Speichern und vor jedem E-Mail-Entwurf geprueft, damit
    ausgeschlossene Unternehmen nicht (erneut) kontaktiert werden.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._entries: set[str] = set()
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                "# Eine Firma/Domain pro Zeile, die niemals kontaktiert werden soll\n",
                encoding="utf-8",
            )
            return
        for line in self.path.read_text(encoding="utf-8").splitlines():
            entry = line.strip().lower()
            if entry and not entry.startswith("#"):
                self._entries.add(entry)

    def is_excluded(self, name: str, website: str | None = None) -> bool:
        name_l = name.strip().lower()
        if name_l in self._entries:
            return True
        if website:
            domain = (
                website.lower()
                .replace("https://", "")
                .replace("http://", "")
                .split("/")[0]
            )
            if domain in self._entries:
                return True
        return False

    def add(self, entry: str) -> None:
        entry = entry.strip().lower()
        if entry and entry not in self._entries:
            self._entries.add(entry)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(f"{entry}\n")
            logger.info("Zur Ausschlussliste hinzugefuegt: %s", entry)
