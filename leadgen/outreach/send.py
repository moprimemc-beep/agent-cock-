"""E-Mail-Versand - bewusst NICHT aktiviert.

Dieses Modul ist der vorgesehene Erweiterungspunkt fuer die naechste Phase
(RECHERCHE -> LEAD-SCORING -> CRM -> E-MAIL-ENTWURF -> E-MAIL-VERSAND ->
ANTWORT-ERKENNUNG -> FOLLOW-UP). Der automatische Versand darf erst nach
einem erfolgreichen, manuell geprueften Testlauf und ausdruecklicher
Freigabe implementiert und aktiviert werden (siehe README.md, "Roadmap").
"""

from __future__ import annotations


def send_draft(*args, **kwargs):
    raise NotImplementedError(
        "E-Mail-Versand ist in dieser Phase deaktiviert. Aktivierung erst nach "
        "ausdruecklicher Freigabe und erfolgreichem Testlauf."
    )
