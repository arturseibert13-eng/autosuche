"""Schweden über dinbil.se (Porsche Center Stockholm/Danderyd/Östermalm) – echte Fälle vom 08.12.2026."""
import json
from datetime import date
from pathlib import Path

import yaml

from autosuche.fahrzeug import NEU, GEBRAUCHT, SICHER, PRUEFEN, passt_zum_suchauftrag
from autosuche.steuern.netto import berechne_netto
from autosuche.suche.dinbil_se import vorauswahl, details_aus_html, fahrzeug_aus

WURZEL = Path(__file__).parent.parent
STEUERN = yaml.safe_load((WURZEL / "config" / "steuern.yaml").read_text(encoding="utf-8"))
AUFTRAG = yaml.safe_load((WURZEL / "config" / "suchauftraege.yaml").read_text(encoding="utf-8"))
HEUTE = date(2026, 12, 8)
SEK = 11.0

# Cayenne E-Hybrid, Porsche Service Center Östermalm (dinbil.se/.../caw03x).
# Echte EZ ist 21.08.2025 (zu alt); für den Test auf 21.08.2026 gesetzt, sonst echte Werte.
CAYENNE = {"id": 341863, "regNumber": "CAW03X", "used": True, "brand": "Porsche", "model": "Cayenne",
           "modelGroup": "Cayenne", "version": "E-Hybrid", "fuelType": "Hybrid el/bensin",
           "driveType": "Fyrhjulsdrift", "mileage": 2650, "firstRegistrationDate": "2026-08-21T00:00:00.000Z",
           "carInfoSaleName": "Cayenne E-Hybrid", "dinBilRetailerName": "Porsche Service Center Östermalm",
           "colorLabel": "Svart", "pricePoints": {"actualCost": 975000, "cost": 975000}, "unPublished": False}
# 911 Carrera, Porsche Center Stockholm (lyp11f) – EZ 28.03.2025, also älter als 12 Monate
CARRERA = dict(CAYENNE, id=1, regNumber="LYP11F", model="911 2+2-seater", modelGroup="911", mileage=183,
               firstRegistrationDate="2025-03-28T00:00:00.000Z", carInfoSaleName="911 Carrera",
               dinBilRetailerName="Porsche Center Stockholm", pricePoints={"actualCost": 1495000})
# Cayenne S Electric, Neuwagen, Porsche Center Stockholm (skg69c)
NEUWAGEN = dict(CAYENNE, id=2, regNumber="SKG69C", used=False, mileage=0, firstRegistrationDate=None,
                carInfoSaleName="Cayenne S Electric", fuelType="El", dinBilRetailerName="Porsche Center Stockholm",
                pricePoints={"actualCost": 1953600})
VOLVO = dict(CAYENNE, id=3, brand="Volvo", model="XC60", modelGroup="XC60")


def detailseite(tax: bool, fin: str = "WP1ZZZ9Y0SDA11116") -> str:
    nd = {"props": {"pageProps": {"page": {"car": {"taxDeduct": tax, "chassiNumber": fin, "interior": "Läder"}},
                                  "preProcessedCarInfoData": {"co2WLTP": "35 g/km", "effect": "346 kW"}}}}
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(nd)}</script>'


def test_echte_ez_zu_alt():
    alt = dict(CAYENNE, firstRegistrationDate="2025-08-21T00:00:00.000Z")
    assert vorauswahl([alt], AUFTRAG, HEUTE) == []


def test_vorauswahl_alter_marke():
    ausw = vorauswahl([CAYENNE, CARRERA, NEUWAGEN, VOLVO], AUFTRAG, HEUTE)
    assert [a["regNumber"] for a, _ in ausw] == ["CAW03X", "SKG69C"]   # 911 zu alt, Volvo raus


def test_mil_in_km_und_netto():
    f = fahrzeug_aus(CAYENNE, "Cayenne", details_aus_html(detailseite(True)))
    assert f.km == 26500 and f.kategorie == GEBRAUCHT and f.co2_wltp == 35 and f.leistung_kw == 346
    assert f.link.endswith("/caw03x") and f.ausstattung == "FIN WP1ZZZ9Y0SDA11116"
    assert passt_zum_suchauftrag(f, AUFTRAG, HEUTE)
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert f.markierung == SICHER and abs(f.netto_eur - 975000 / 1.25 / SEK) < 0.01


def test_vmb_differenzbesteuert():
    f = fahrzeug_aus(CAYENNE, "Cayenne", details_aus_html(detailseite(False)))
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert f.mwst_status == "differenz" and f.markierung == PRUEFEN
    assert abs(f.netto_eur - 975000 / SEK) < 0.01


def test_ohne_detailseite_unklar():
    f = fahrzeug_aus(NEUWAGEN, "Cayenne", {})
    assert f.kategorie == NEU and f.mwst_status == "unbekannt"
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert f.markierung == PRUEFEN
