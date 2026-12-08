"""Schweden und Dänemark: welche Porsche Center es gibt und woher ihr Bestand kommt.

Geprüft am 08.12.2026 im Browser über porsche.com/sweden/dealersearch und porsche.dk.
Diese Liste erscheint jeden Tag im Protokoll, damit sichtbar ist, was automatisch
durchsucht wird und was Artur von Hand prüfen muss.
"""
from __future__ import annotations

# (Porsche Center, Bestandsseite, Status)
AUTOMATISCH = "automatisch"
MANUELL = "manuell prüfen"

PORSCHE_CENTER_SE = [
    # Hedin Performance Cars – Bestand auf hedinautomotive.se (eigene Website des Betreibers)
    ("Porsche Center Göteborg", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    ("Porsche Center Halmstad", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    ("Porsche Center Borås", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    ("Porsche Center Jönköping", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    ("Porsche Center Linköping", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    ("Porsche Center Umeå", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    ("Porsche Center Luleå", "https://hedinautomotive.se/bilar/kop-bil/alla-bilar", AUTOMATISCH),
    # Din Bil – dinbil.se zeigt ohne Skript nur die 12 neuesten Fahrzeuge, den Rest lädt die
    # Seite über eine interne Schnittstelle nach. Noch nicht freigegeben → von Hand.
    ("Porsche Center Stockholm", "https://dinbil.se/porsche/bilar-i-lager/alla-bilar-i-lager", MANUELL),
    ("Porsche Center Danderyd", "https://dinbil.se/porsche/bilar-i-lager/alla-bilar-i-lager", MANUELL),
    ("Porsche Service Center Östermalm", "https://dinbil.se/porsche/bilar-i-lager/alla-bilar-i-lager", MANUELL),
    # Diese Center verlinken nur auf Börsen (Wayke, Blocket) – laut Auftrag nicht erlaubt.
    ("Porsche Center Malmö", "https://www.wayke.se/aterforsaljare/porsche-center-malmo", MANUELL),
    ("Porsche Center Helsingborg", "https://www.wayke.se/aterforsaljare/porsche-center-helsingborg", MANUELL),
    ("Porsche Center Uppsala", "https://dealer.porsche.com/se/uppsala/sv-SE", MANUELL),
    ("Porsche Center Örebro", "https://dealer.porsche.com/se/orebro/sv-SE/Lagerbilar", MANUELL),
    ("Porsche Center Kalmar", "https://dealer.porsche.com/se/kalmar/sv-SE", MANUELL),
]

GRUND_SE = {
    "Porsche Center Stockholm": "dinbil.se zeigt ohne Skript nur 12 Fahrzeuge",
    "Porsche Center Danderyd": "dinbil.se zeigt ohne Skript nur 12 Fahrzeuge",
    "Porsche Service Center Östermalm": "dinbil.se zeigt ohne Skript nur 12 Fahrzeuge",
    "Porsche Center Malmö": "Bestand nur auf Wayke (Börse)",
    "Porsche Center Helsingborg": "Bestand nur auf Wayke (Börse)",
    "Porsche Center Uppsala": "Bestand nur auf Blocket (Börse)",
    "Porsche Center Örebro": "Bestand nur auf Blocket (Börse)",
    "Porsche Center Kalmar": "Bestand nur auf Blocket (Börse)",
}

DK_BESTAND = "https://www.porsche.dk/find-og-koeb/nye-og-brugte-biler/"
DK_GRUND = ("porsche.dk zeigt zuerst 14 Fahrzeuge (08.12.2026: 14 von 71), weitere nur über ein "
            "Formular-Token, das wir nicht auslesen; Preise inkl. "
            "Registreringsafgift ohne Betrag → Netto nicht berechenbar. Nicht automatisch.")


def protokoll_se() -> list[tuple[str, str]]:
    zeilen = []
    for name, link, status in PORSCHE_CENTER_SE:
        text = f"{status}: {link}"
        if status == MANUELL:
            text += f" ({GRUND_SE.get(name, '')})"
        zeilen.append((f"Schweden – {name}", text))
    return zeilen


def protokoll_dk() -> list[tuple[str, str]]:
    return [("Dänemark – alle Porsche Center (Semler)", f"{MANUELL}: {DK_BESTAND} ({DK_GRUND})")]
