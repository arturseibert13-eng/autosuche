"""Schweden – Porsche Center der Hedin Performance Cars über hedinautomotive.se.

Quelle (geprüft am 08.12.2026 im Browser):
- porsche.com/sweden/dealersearch listet 14 Porsche Center. Die Seiten von Göteborg, Halmstad,
  Borås, Jönköping, Linköping, Umeå und Luleå (alle Hedin Performance Cars) verlinken unter
  „Bilar i lager“ auf den Bestand des Betreibers: hedinautomotive.se/bilar/kop-bil/...
- hedinautomotive.se ist die eigene Website des Betreibers (keine Börse). robots.txt erlaubt
  die Fahrzeugseiten; die Fahrzeug-Adressen stehen in den Sitemaps car_0.xml / car_1.xml.
- Jede Fahrzeugseite enthält strukturierte Daten: Preis inkl. moms, Preis exkl. moms
  („car_retail_price_exkl_vat“), ob die Mehrwertsteuer ausweisbar ist („car_vat_eligible“),
  Erstzulassung, km, FIN, CO₂ und als Verkäufer das Porsche Center.
- Hedin verkauft auch Porsche in anderen Autohäusern (z. B. Mercedes-Händler). Die werden
  ignoriert: nur Verkäufer „Porsche Center …“.

Höflich: eine Seite nach der anderen, Pause dazwischen, ehrlicher User-Agent.
Keine Bot-Prüfungen umgehen – bei Sperre wird abgebrochen und gemeldet.
"""
from __future__ import annotations

import json
import re
import time
from datetime import date

import requests

from ..fahrzeug import Fahrzeug
from .porsche import USER_AGENT, Gesperrt

BASIS = "https://hedinautomotive.se"
SITEMAPS = ["car_0.xml", "car_1.xml"]
PAUSE_SEKUNDEN = 3.0
CENTER = ["Göteborg", "Halmstad", "Borås", "Jönköping", "Linköping", "Umeå", "Luleå"]

# Fahrzeugadresse: /bilar/kop-bil/<nr>/<pc|lcv>-<nc|uc>-porsche-<modell>-<modelljahr>
ADRESSE_RE = re.compile(r"<loc>\s*(https://hedinautomotive\.se/bilar/kop-bil/(\d+)/"
                        r"[a-z]+-(nc|uc)-porsche-(911|macan|cayenne)[a-z0-9-]*?-(\d{4}))\s*</loc>")
MODELL = {"911": "911", "macan": "Macan", "cayenne": "Cayenne"}
KRAFTSTOFF = {"el": "Elektro", "hybrid": "Hybrid", "bensin": "Benzin", "diesel": "Diesel"}


def adressen_aus_sitemap(xml: str, gesucht: set[str], heute: date) -> list[tuple[str, str]]:
    """(Adresse, Modell) aller Porsche 911/Macan/Cayenne. Gebrauchte mit Modelljahr vor dem
    Vorjahr können nicht jünger als 12 Monate sein und werden gar nicht erst abgerufen."""
    ergebnis = []
    for url, _nr, zustand, modell_slug, jahr in ADRESSE_RE.findall(xml):
        modell = MODELL[modell_slug]
        if modell not in gesucht:
            continue
        if zustand == "uc" and int(jahr) < heute.year - 1:
            continue
        ergebnis.append((url, modell))
    return ergebnis


def _next_data(html: str) -> dict | None:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def _auto_objekt(daten: dict) -> dict | None:
    teile = ((daten.get("props") or {}).get("pageProps") or {}).get("componentProps") or {}
    for wert in teile.values():
        if isinstance(wert, dict) and isinstance(wert.get("car"), dict):
            return wert["car"]
    return None


def _verkaeufer(html: str) -> str:
    """Verkäufer aus den schema.org-Daten (offers.seller.name)."""
    for block in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            ld = json.loads(block)
        except json.JSONDecodeError:
            continue
        for obj in ld if isinstance(ld, list) else [ld]:
            seller = ((obj or {}).get("offers") or {}).get("seller") or {}
            if seller.get("name"):
                return seller["name"]
    return ""


def _zahl(wert) -> float | None:
    try:
        return float(wert) if wert not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _co2(text: str | None) -> int | None:
    m = re.search(r"(\d+)\s*g/km", text or "")
    return int(m.group(1)) if m else None


def fahrzeug_aus_detail(html: str, url: str, modell: str) -> Fahrzeug | None:
    daten = _next_data(html)
    auto = _auto_objekt(daten) if daten else None
    if not auto:
        return None
    if (auto.get("car_brand") or "").lower() != "porsche":
        return None
    haendler = _verkaeufer(html)
    if not haendler.lower().startswith("porsche center"):
        return None   # nur offizielle Porsche Center, keine anderen Hedin-Autohäuser

    preis = _zahl(auto.get("car_price"))
    if (auto.get("car_price_currency") or "SEK") != "SEK":
        return None
    ausweisbar = auto.get("car_vat_eligible") is True
    netto = _zahl(auto.get("car_retail_price_exkl_vat")) if ausweisbar else None
    # Plausibilität: Netto laut Händler muss zum Preis inkl. 25 % moms passen.
    if netto is not None and preis is not None and abs(netto * 1.25 - preis) > 2:
        netto = None

    ez_roh = auto.get("car_firstregistration")
    ez = date.fromisoformat(ez_roh[:10]) if ez_roh else None
    if not auto.get("car_is_used"):
        zustand = "Tageszulassung" if ez else "Neuwagen"
    elif auto.get("car_is_sample"):
        zustand = "Vorführwagen"
    else:
        zustand = "Gebraucht"

    km = _zahl(auto.get("car_odometer"))
    if km is not None and (auto.get("car_odometer_unit") or "KMT") != "KMT":
        km = None
    fin = auto.get("car_chassino") or ""
    if not fin.startswith("WP"):
        fin = ""   # Neuwagen ohne FIN zeigen hier eine interne Nummer
    text = re.sub(r"\s*VAT\s*/\s*Leasbar", "", auto.get("car_model_text") or "", flags=re.I)
    text = text.split(" / ")[0].strip() or (auto.get("car_version") or "")   # „/ Privatleasing …“ weg
    variante = text if modell.lower() in text.lower() else f"{modell} {text}".strip()
    kraftstoff = KRAFTSTOFF.get((auto.get("car_fuel") or "").lower(), auto.get("car_fuel") or "")
    ps = re.search(r"(\d+)\s*hk", auto.get("car_power_text") or "")

    return Fahrzeug(
        id=f"hedin-SE-{auto.get('car_id')}",
        land="SE",
        link=url,
        haendler=haendler,
        ort=auto.get("car_site_city") or "",
        modell=modell,
        variante=variante,
        zustand=zustand,
        erstzulassung=ez,
        km=int(km) if km is not None else None,
        leistung_kw=round(int(ps.group(1)) * 0.7355) if ps else None,
        antrieb={"Fyrhjulsdrift": "Allrad", "Bakhjulsdrift": "Heck"}.get(auto.get("car_drive") or "", ""),
        kraftstoff=kraftstoff,
        farbe_aussen=auto.get("car_color") or "",
        co2_wltp=_co2(auto.get("car_emission_mixed_text")),
        kennzeichen=auto.get("car_regno") or "",
        verfuegbarkeit="bestellt / im Zulauf" if auto.get("car_is_factory_vehicle") else "im Lager",
        preis=preis,
        waehrung="SEK",
        mwst_status="ausweisbar" if ausweisbar else "differenz",
        preis_hinweis="Inkl. moms (avdragsgill)" if ausweisbar else "Moms nicht avdragsgill (VMB)",
        netto_im_inserat=netto,
        ausstattung=f"FIN {fin}" if fin else "",
    )


def _hole(session: requests.Session, url: str) -> str | None:
    r = session.get(url, timeout=30)
    if r.status_code in (403, 429, 503) or "captcha" in r.text[:5000].lower():
        raise Gesperrt(f"hedinautomotive.se gesperrt ({r.status_code}), manuell prüfen: {url}")
    if r.status_code in (404, 410):
        return None   # inzwischen verkauft
    r.raise_for_status()
    return r.text


def suche(auftrag: dict, heute: date | None = None) -> tuple[list[Fahrzeug], list[str]]:
    heute = heute or date.today()
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "sv,de;q=0.8,en;q=0.6"})
    gesucht = {str(m) for m in auftrag["modelle"]}

    adressen: list[tuple[str, str]] = []
    for sm in SITEMAPS:
        xml = _hole(session, f"{BASIS}/{sm}")
        time.sleep(PAUSE_SEKUNDEN)
        if xml:
            adressen.extend(adressen_aus_sitemap(xml, gesucht, heute))
    adressen = list(dict.fromkeys(adressen))

    ergebnis: dict[str, Fahrzeug] = {}
    andere = 0
    for url, modell in adressen:
        html = _hole(session, url)
        time.sleep(PAUSE_SEKUNDEN)
        if not html:
            continue
        f = fahrzeug_aus_detail(html, url, modell)
        if f:
            ergebnis[f.id] = f
        else:
            andere += 1
    hinweise = [f"Hedin (Porsche Center {', '.join(CENTER)}): {len(adressen)} Porsche-Seiten geprüft, "
                f"{len(ergebnis)} von Porsche Centern, {andere} von anderen Hedin-Häusern ignoriert"]
    return list(ergebnis.values()), hinweise
