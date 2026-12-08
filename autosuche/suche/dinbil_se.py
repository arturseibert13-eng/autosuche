"""Schweden – Porsche Center Stockholm, Danderyd und Porsche Service Center Östermalm (Din Bil).

Quelle (geprüft am 08.12.2026 im Browser): Die offiziellen Händlerseiten
dealer.porsche.com/se/{stockholm,danderyd,ostermalm} verlinken unter „Bilar i lager“ auf
dinbil.se, die eigene Website des Betreibers Din Bil Sverige AB. robots.txt erlaubt alles.

Die Bestandsliste zeigt ohne Skript nur die 12 neuesten Fahrzeuge. Den Rest lädt die Seite
über ihre eigene Schnittstelle /api/lagerbilar/getcarswithfilter nach. Diese Schnittstelle zu
verwenden hat Artur am 08.12.2026 ausdrücklich freigegeben. Wir senden genau die Anfrage, die
auch die Seite selbst sendet, einmal pro Lauf.

Je Fahrzeug wird danach die Detailseite gelesen (normale Webseite), weil nur dort steht, ob die
moms ausweisbar ist („taxDeduct“), dazu FIN und CO₂.

Achtung: „mileage“ ist in schwedischen Meilen (1 mil = 10 km).
"""
from __future__ import annotations

import json
import re
import time
from datetime import date

import requests

from ..fahrzeug import Fahrzeug, alter_monate
from .porsche import USER_AGENT, Gesperrt

BASIS = "https://dinbil.se"
LISTE = f"{BASIS}/porsche/bilar-i-lager/alla-bilar-i-lager"
API = f"{BASIS}/api/lagerbilar/getcarswithfilter"
PAUSE_SEKUNDEN = 3.0
MAX_FAHRZEUGE = 500

# Genau so sendet es die Seite selbst (Porsche-Bereich von Din Bil, Stand 08.12.2026).
ANFRAGE = {
    "filterRequest": {"amountCarsToShow": [str(MAX_FAHRZEUGE)], "uniqueRetailerIds": []},
    "searchString": "",
    "allRetailerIds": [40957, 40907, 40908],
    "allLocationIds": ["40957", "40957B", "40907", "40907B", "40908", "70000P"],
    "retailers": [],
    "defaultBrand": "porsche",
    "defaultBrandCode": "P",
    "isDinBil": True,
}

KRAFTSTOFF = {"el": "Elektro", "bensin": "Benzin", "diesel": "Diesel"}


def modell_aus(auto: dict) -> str | None:
    t = f"{auto.get('modelGroup') or ''} {auto.get('model') or ''}".lower()
    if "911" in t or "992" in t:
        return "911"
    if "macan" in t:
        return "Macan"
    if "cayenne" in t:
        return "Cayenne"
    return None


def _datum(wert: str | None) -> date | None:
    return date.fromisoformat(wert[:10]) if wert else None


def vorauswahl(autos: list[dict], auftrag: dict, heute: date) -> list[tuple[dict, str]]:
    """Nur Porsche 911/Macan/Cayenne der Porsche Center, nicht zu alt, nicht zu weit gelaufen.
    So werden nur die passenden Detailseiten abgerufen."""
    gesucht = {str(m) for m in auftrag["modelle"]}
    ergebnis = []
    for a in autos:
        modell = modell_aus(a)
        if (a.get("brand") or "").lower() != "porsche" or modell not in gesucht:
            continue
        if not (a.get("dinBilRetailerName") or "").startswith("Porsche"):
            continue
        if a.get("unPublished"):
            continue
        km = (a.get("mileage") or 0) * 10
        if km > auftrag["max_km"]:
            continue
        ez = _datum(a.get("firstRegistrationDate"))
        if ez and alter_monate(ez, heute) > auftrag["max_alter_monate"]:
            continue
        ergebnis.append((a, modell))
    return ergebnis


def details_aus_html(html: str) -> dict:
    """Aus der Detailseite: moms ausweisbar, FIN, CO₂, Leistung, Innenfarbe."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return {}
    try:
        pp = json.loads(m.group(1))["props"]["pageProps"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return {}
    auto = ((pp.get("page") or {}).get("car")) or {}
    info = pp.get("preProcessedCarInfoData") or {}
    co2 = re.search(r"(\d+)", info.get("co2WLTP") or "")
    kw = re.search(r"(\d+)\s*kW", info.get("effect") or "")
    return {
        "taxDeduct": auto.get("taxDeduct"),
        "fin": auto.get("chassiNumber") or "",
        "co2": int(co2.group(1)) if co2 else None,
        "kw": int(kw.group(1)) if kw else None,
        "innen": auto.get("interior") or "",
    }


def fahrzeug_aus(auto: dict, modell: str, details: dict) -> Fahrzeug:
    reg = (auto.get("regNumber") or "").strip()
    preis = ((auto.get("pricePoints") or {}).get("actualCost")
             or (auto.get("pricePoints") or {}).get("cost"))
    ez = _datum(auto.get("firstRegistrationDate"))
    if not auto.get("used"):
        zustand = "Tageszulassung" if ez else "Neuwagen"
    else:
        zustand = "Gebraucht"
    steuer = details.get("taxDeduct")
    mwst = "ausweisbar" if steuer is True else ("differenz" if steuer is False else "unbekannt")
    hinweis = {"ausweisbar": "Moms avdragsgill", "differenz": "Moms nicht avdragsgill (VMB)",
               "unbekannt": "Moms-Status nicht gefunden"}[mwst]
    variante = auto.get("carInfoSaleName") or " ".join(filter(None, [auto.get("model"), auto.get("version")]))
    if modell.lower() not in variante.lower():
        variante = f"{modell} {variante}"
    fin = details.get("fin") or ""
    return Fahrzeug(
        id=f"dinbil-SE-{auto.get('id')}",
        land="SE",
        link=f"{LISTE}/{reg.lower()}",
        haendler=auto.get("dinBilRetailerName") or "",
        ort="Stockholm",
        modell=modell,
        variante=variante,
        zustand=zustand,
        erstzulassung=ez,
        km=int(auto.get("mileage") or 0) * 10,       # schwedische mil → km
        leistung_kw=details.get("kw"),
        antrieb={"Fyrhjulsdrift": "Allrad", "Bakhjulsdrift": "Heck"}.get(auto.get("driveType") or "", ""),
        kraftstoff=("Hybrid" if "hybrid" in (auto.get("fuelType") or "").lower()
                    else KRAFTSTOFF.get((auto.get("fuelType") or "").lower(), auto.get("fuelType") or "")),
        farbe_aussen=auto.get("colorLabel") or auto.get("color") or "",
        farbe_innen=details.get("innen") or "",
        co2_wltp=details.get("co2"),
        kennzeichen=reg,
        verfuegbarkeit=(f"Lieferung {auto['estimatedDeliveryMonth']}" if auto.get("estimatedDeliveryMonth")
                        else "im Lager"),
        preis=float(preis) if preis else None,
        waehrung="SEK",
        mwst_status=mwst,
        preis_hinweis=hinweis,
        ausstattung=f"FIN {fin}" if fin.startswith("WP") else "",
    )


def _pruefe(r: requests.Response, url: str) -> None:
    if r.status_code in (403, 429, 503) or "captcha" in r.text[:5000].lower():
        raise Gesperrt(f"dinbil.se gesperrt ({r.status_code}), manuell prüfen: {url}")


def suche(auftrag: dict, heute: date | None = None) -> tuple[list[Fahrzeug], list[str]]:
    heute = heute or date.today()
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "sv,de;q=0.8,en;q=0.6"})

    r = s.post(API, params={"limit": MAX_FAHRZEUGE, "searchString": "", "sort": "DateUpdated_DESC"},
               json=ANFRAGE, headers={"Accept": "application/json", "Referer": LISTE}, timeout=60)
    _pruefe(r, LISTE)
    r.raise_for_status()
    daten = r.json()
    autos = daten.get("filteredCars") or []
    gesamt = daten.get("count")
    time.sleep(PAUSE_SEKUNDEN)

    hinweise = []
    if gesamt is not None and gesamt > len(autos):
        hinweise.append(f"Din Bil: nur {len(autos)} von {gesamt} Fahrzeugen geliefert – Liste unvollständig")

    ergebnis = []
    auswahl = vorauswahl(autos, auftrag, heute)
    for auto, modell in auswahl:
        reg = (auto.get("regNumber") or "").strip().lower()
        details = {}
        if reg:
            url = f"{LISTE}/{reg}"
            d = s.get(url, timeout=30)
            _pruefe(d, url)
            if d.status_code == 200:
                details = details_aus_html(d.text)
            time.sleep(PAUSE_SEKUNDEN)
        ergebnis.append(fahrzeug_aus(auto, modell, details))
    hinweise.insert(0, f"Din Bil (Porsche Center Stockholm, Danderyd, Östermalm): {len(autos)} Fahrzeuge im "
                       f"Bestand, {len(auswahl)} passende 911/Macan/Cayenne geprüft")
    return ergebnis, hinweise
