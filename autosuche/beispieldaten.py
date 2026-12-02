"""Erfundene Beispielfahrzeuge für den Probelauf (Excel und E-Mail testen).

Keine echten Fahrzeuge, Händler oder Links!
"""
from __future__ import annotations

import random
from datetime import date

from .fahrzeug import Fahrzeug

VARIANTEN = {
    "911": [("Carrera", 290, 226), ("Carrera T", 290, 230), ("Carrera S", 350, 236),
            ("Carrera 4S Cabriolet", 350, 241), ("Carrera GTS", 398, 244), ("Targa 4 GTS", 398, 251)],
    "Macan": [("Macan", 195, 220), ("Macan S", 265, 236), ("Macan 4 Electric", 300, 0),
              ("Macan Turbo Electric", 470, 0)],
    "Cayenne": [("Cayenne", 260, 263), ("Cayenne S", 349, 280), ("Cayenne E-Hybrid", 346, 39),
                ("Cayenne Coupé S", 349, 283)],
}
GRUNDPREIS_NETTO = {"911": 118_000, "Macan": 72_000, "Cayenne": 98_000}
LAND = {"DE": ("EUR", 1.19), "AT": ("EUR", 1.20), "SE": ("SEK", 1.25), "FI": ("EUR", 1.255)}
FARBEN = ["Schwarz", "Kreide", "Enzianblau Metallic", "GT-Silber Metallic", "Weiß"]


def erzeuge(heute: date, anzahl: int = 60, seed: int = 7) -> list[Fahrzeug]:
    rnd = random.Random(seed)
    liste = []
    for i in range(anzahl):
        modell = rnd.choice(list(VARIANTEN))
        variante, kw, co2 = rnd.choice(VARIANTEN[modell])
        land = rnd.choice(list(LAND))
        waehrung, mwst = LAND[land]
        zustand = rnd.choice(["Neuwagen", "Neuwagen", "Tageszulassung", "Vorführwagen", "Gebraucht"])
        ez, km = None, rnd.randint(5, 50)
        if zustand != "Neuwagen":
            ez = date(heute.year, rnd.randint(1, heute.month), 1)
            km = {"Tageszulassung": rnd.randint(10, 100), "Vorführwagen": rnd.randint(1000, 8000),
                  "Gebraucht": rnd.randint(3000, 28000)}[zustand]
        netto = GRUNDPREIS_NETTO[modell] * rnd.uniform(0.85, 1.5)
        if zustand != "Neuwagen":
            netto *= 0.9
        elektro = co2 == 0
        preis = netto * mwst
        autovero = None
        if land == "AT" and not elektro:
            preis = netto * 1.3 * mwst          # grob inkl. NoVA, nur Beispiel
        if land == "FI" and not elektro:
            autovero = round(netto * 0.25, -2)
            preis = netto * mwst + autovero
            if rnd.random() < 0.4:
                autovero = None                  # Inserat nennt Autovero nicht -> offen
        if waehrung == "SEK":
            preis *= 11.0
        liste.append(Fahrzeug(
            id=f"BEISPIEL-{i:03d}", land=land, link=f"https://example.com/beispiel/{i:03d}",
            haendler=f"Beispiel-Händler {rnd.randint(1, 9)}", ort="Beispielstadt",
            modell=modell, variante=variante, zustand=zustand, erstzulassung=ez, km=km, leistung_kw=kw,
            antrieb="Allrad" if "4" in variante or modell != "911" else "Heck",
            kraftstoff="Elektro" if elektro else ("Hybrid" if "Hybrid" in variante else "Benzin"),
            farbe_aussen=rnd.choice(FARBEN), farbe_innen="Schwarz",
            co2_wltp=None if (land == "AT" and rnd.random() < 0.15) else co2,
            preis=round(preis, -2), waehrung=waehrung,
            mwst_status="differenz" if (zustand == "Gebraucht" and rnd.random() < 0.3) else "ausweisbar",
            sondersteuer_im_inserat=autovero,
        ))
    return liste
