"""Porsche Finder (Porsche AG) – Abruf je Land.

Noch nicht angebunden: Wie der Porsche Finder seine Fahrzeugdaten lädt, wird in
Schritt 2 gemeinsam mit Artur im Browser untersucht. Bis dahin meldet das Modul
für jedes Land "noch nicht angebunden", damit nichts stillschweigend fehlt.

Regeln (CLAUDE.md, Abschnitt 8): höflich abfragen, keine CAPTCHAs oder
Bot-Sperren umgehen, bei Sperren Land überspringen und melden.
"""
from __future__ import annotations

from ..fahrzeug import Fahrzeug

USER_AGENT = "Autosuche AS Automobile Selection (office@automobile-selection.com)"
PAUSE_SEKUNDEN = 3


class NochNichtAngebunden(Exception):
    pass


def suche(land: str, auftrag: dict) -> list[Fahrzeug]:
    raise NochNichtAngebunden(f"Porsche Finder {land}: Datenquelle noch nicht angebunden (Schritt 2)")
