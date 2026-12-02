"""Finnland – Neuwagen der offiziellen Porsche Center (Helsinki, Tampere, Turku) über Autotalli.com.

Ausnahme von der Regel "nur Porsche-Seiten", freigegeben von Artur am 02.12.2026,
weil Finnland nicht im Porsche Finder ist und autot.porsche.fi eine Bot-Prüfung hat.
Streng gefiltert: nur Inserate, bei denen ein Porsche Center Verkäufer ist.

Hintergrund (geprüft 02.12.2026): Finnland ist nicht im Porsche Finder. Die offizielle
Lagersuche des Importeurs (autot.porsche.fi) ist durch eine Bot-Prüfung geschützt, die
wir nicht umgehen. Die Porsche Center (Helsinki, Tampere, Turku; Autocarrera Autotalot /
K-Auto) stellen ihre Neuwagen auf Autotalli.com ein.

Vorteil: Autotalli nennt je Fahrzeug den Preis mit Steuern ("priceWithTaxes") und den
Preis ohne Autovero ("priceWithoutTaxes", "Autoveroton hinta"). Die Autovero ergibt sich
als Differenz und wird so exakt herausgerechnet.

Einschränkung: Die Liste enthält sofort verfügbare und nur bestellbare Fahrzeuge
("heti ajoon" / "tilattava"). Die Unterscheidung lädt die Seite per Skript nach
(Pfad /wicket, laut robots.txt gesperrt), daher wird jedes Fahrzeug mit "prüfen" markiert.
"""
from __future__ import annotations

import re
import time

import requests

from ..fahrzeug import Fahrzeug
from .porsche import USER_AGENT, Gesperrt

BASIS = "https://www.autotalli.com"
PAUSE_SEKUNDEN = 2.0
MAX_SEITEN = 15

def modell_aus_text(text: str) -> str | None:
    t = text.lower()
    if "911" in t:
        return "911"
    if "macan" in t:
        return "Macan"
    if "cayenne" in t:
        return "Cayenne"
    return None


LINK_RE = re.compile(r'(/uusi-auto/\d+/porsche/[a-z0-9\-]+/[a-z0-9\-]*)')


def _feld(html: str, name: str) -> str | None:
    m = re.search(r'"' + name + r'":"([^"]*)"', html)          # Text
    if m:
        return re.sub(r"\\+u([0-9A-Fa-f]{4})", lambda u: chr(int(u.group(1), 16)), m.group(1))
    m = re.search(r'"' + name + r'":([^",}\]]*)', html)        # Zahl
    return m.group(1) if m else None


def fahrzeug_aus_detail(html: str, pfad: str) -> Fahrzeug | None:
    modell = modell_aus_text(pfad)
    if not modell:
        return None
    org = " ".join(filter(None, [_feld(html, "subOrganization"), _feld(html, "organizationName")]))
    if "porsche" not in org.lower():
        return None   # nur Porsche Center
    try:
        mit = float(_feld(html, "priceWithTaxes"))
        ohne = float(_feld(html, "priceWithoutTaxes"))
    except (TypeError, ValueError):
        return None
    autovero = round(mit - ohne, 2) if mit >= ohne else None
    co2 = _feld(html, "emissionsCO2")
    produkt = _feld(html, "productType") or f"Porsche {modell}"
    kraftstoff = {"ELECTRICITY": "Elektro", "HYBRID_PLUGIN": "Hybrid", "PETROL": "Benzin"}.get(
        _feld(html, "fuelType") or "", _feld(html, "fuelType") or "")
    center = next((c.strip() for c in (_feld(html, "subOrganization") or "").split(",") if "Porsche" in c), "")
    nr = pfad.split("/")[2]
    f = Fahrzeug(
        id=f"autotalli-FI-{nr}",
        land="FI",
        link=BASIS + pfad,
        haendler=center or org,
        modell=modell,
        variante=re.sub(r"^Porsche\s+", "", produkt),
        zustand="Neuwagen",
        kraftstoff=kraftstoff,
        co2_wltp=int(float(co2)) if co2 not in (None, "", "null") else None,
        preis=mit,
        waehrung="EUR",
        mwst_status="ausweisbar",
        sondersteuer_im_inserat=autovero,
        verfuegbarkeit="sofort oder bestellbar (unklar)",
    )
    return f


def _hole(session, url):
    r = session.get(url, timeout=30)
    if r.status_code in (403, 429, 503) or "captcha" in r.text[:5000].lower():
        raise Gesperrt(f"Autotalli gesperrt ({r.status_code})")
    r.raise_for_status()
    return r.text


def suche(auftrag: dict) -> tuple[list[Fahrzeug], list[str]]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    gesucht = {str(m) for m in auftrag["modelle"]}
    hinweise = ["Finnland: nur Neuwagen der Porsche Center über Autotalli; Gebrauchte noch nicht abgedeckt"]
    pfade: list[str] = []
    for seite in range(1, MAX_SEITEN + 1):
        url = f"{BASIS}/uudet-autot/listaa/porsche" + (f"/sivu/{seite}" if seite > 1 else "")
        html = _hole(session, url)
        time.sleep(PAUSE_SEKUNDEN)
        neu = [p for p in dict.fromkeys(LINK_RE.findall(html)) if p not in pfade]
        if not neu:
            break
        pfade.extend(neu)
    ergebnis = {}
    for pfad in pfade:
        if modell_aus_text(pfad) not in gesucht:
            continue
        f = fahrzeug_aus_detail(_hole(session, BASIS + pfad), pfad)
        time.sleep(PAUSE_SEKUNDEN)
        if f:
            ergebnis[f.id] = f
    return list(ergebnis.values()), hinweise
