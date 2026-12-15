"""Porsche Finder (Porsche AG, finder.porsche.com) – Abruf je Land.

Datenweg (untersucht am 02.12.2026 gemeinsam mit Artur):
- Suchseiten /<land>/<sprache>/search/<modell>?model=<modell>&condition=<zustand>&page=<n>
  liefern 15 Fahrzeuge je Seite als strukturierte Daten im HTML (Next.js-Payload,
  Feld "items") inkl. Preis, MwSt.-Hinweis, CO2, Erstzulassung, km, FIN, Händler
  und – in Österreich – der Preisaufschlüsselung (Netto, MwSt., NoVA).
- robots.txt: /api und Filter wie Preis, km, Erstzulassung, Sortierung ("order")
  sind gesperrt. Wir verwenden daher nur model, condition und page und filtern
  Alter und km selbst.

Regeln (CLAUDE.md, Abschnitt 8): höflich abfragen, Pausen, keine CAPTCHAs oder
Bot-Sperren umgehen. Bei Sperre der direkten Abfrage (HTTP 429): auf den Browser-Helfer
(porsche_browser.py) umschalten. Sperrt auch der Browser: Land auslassen und Artur
benachrichtigen (autosuche/benachrichtigung.py).
"""
from __future__ import annotations

import json
import re
import time
from datetime import date

import requests

from ..fahrzeug import Fahrzeug

BASIS = "https://finder.porsche.com"
USER_AGENT = ("Mozilla/5.0 (compatible; AutosucheAS/1.0; "
              "+mailto:office@automobile-selection.com)")
PAUSE_SEKUNDEN = 6.0          # zwischen zwei Seiten (vorher 2 s – zu schnell)
PAUSE_ZWISCHEN_LAENDERN = 30.0
MAX_WARTEN_RETRY_AFTER = 120  # Sekunden: länger warten wir nicht, dann Land überspringen
MAX_SEITEN = 150

# Länder im Porsche Finder (geprüft 02.12.2026). SE, FI, DK sind nicht im Finder.
MAERKTE = {
    "DE": "de/de-DE", "AT": "at/de-AT", "NL": "nl/nl-NL", "BE": "be/nl-BE", "LU": "lu/fr-LU",
    "FR": "fr/fr-FR", "IT": "it/it-IT", "ES": "es/es-ES", "PT": "pt/pt-PT", "EE": "ee/et-EE",
    "LV": "lv/lv-LV", "LT": "lt/lt-LT", "PL": "pl/pl-PL", "CZ": "cz/cs-CZ", "SK": "sk/sk-SK",
    "HU": "hu/hu-HU", "SI": "si/sl-SI", "HR": "hr/hr-HR", "RO": "ro/ro-RO", "BG": "bg/bg-BG",
}
NICHT_IM_FINDER = {"SE", "FI", "DK"}

MODELL_SLUG = {"911": "911", "Macan": "macan", "Cayenne": "cayenne"}
ZUSTAENDE = ["new", "used", "porsche_approved"]

PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


class NochNichtAngebunden(Exception):
    pass


class Gesperrt(Exception):
    pass


# ---------------------------------------------------------------- Parsing

def payload_aus_html(html: str) -> str:
    teile = []
    for m in PUSH_RE.finditer(html):
        try:
            teile.append(json.loads(m.group(1)))
        except json.JSONDecodeError:
            continue
    return "".join(teile)


def items_und_seiten(html: str) -> tuple[list[dict], int]:
    payload = payload_aus_html(html)
    i = payload.find('"items":[')
    if i < 0:
        return [], 0
    items, _ = json.JSONDecoder().raw_decode(payload, i + len('"items":'))
    seiten = 1
    m = re.search(r'"totalPages":(\d+)', payload[max(0, i - 300):i])
    if m:
        seiten = int(m.group(1))
    return items, seiten


def _wert(v):
    return None if v in (None, "$undefined", "") else v


def _zahl(text: str | None) -> float | None:
    """'€ 179.083,69' oder '179 083,69 €' -> 179083.69"""
    if not text:
        return None
    t = re.sub(r"[^\d,.\-]", "", text)
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".") if len(t.split(",")[-1]) == 2 else t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def mwst_status(hinweis: str, zustand: str) -> str:
    h = (hinweis or "").lower()
    if any(w in h for w in ("nicht ausweisbar", "not deductible", "niet aftrekbaar", "non déductible",
                            "non deducibile", "nie podlega", "marge", "margin", "differenz")):
        return "differenz"
    if any(w in h for w in ("ausweisbar", "deductible", "aftrekbaar", "déductible", "deducibile",
                            "deducible", "dedutível", "odpočet", "odbitn", "visszaigényelhető")):
        return "ausweisbar"
    if zustand == "new":
        return "ausweisbar"   # Neuwagen vom Porsche Zentrum sind regelbesteuert
    return "unbekannt"


def aufschluesselung(item: dict) -> tuple[float | None, float | None]:
    """Netto und Sondersteuer aus der Preisaufschlüsselung (z. B. AT: Netto, MwSt., NoVA)."""
    kats = ((item.get("description") or {}).get("detailedBreakdown") or {}).get("categories") or []
    netto = 0.0
    sonder = 0.0
    gefunden_netto = gefunden_sonder = False
    for k in kats:
        for e in k.get("items") or []:
            label = (e.get("label") or "").lower()
            betrag = _zahl(e.get("value"))
            if betrag is None:
                continue
            if "netto" in label or "net" in label.split():
                netto += betrag
                gefunden_netto = True
            elif "nova" in label or "bpm" in label or "autovero" in label:
                sonder += betrag
                gefunden_sonder = True
    return (round(netto, 2) if gefunden_netto else None, round(sonder, 2) if gefunden_sonder else None)


def fahrzeug_aus_item(item: dict, land: str, markt: str, modell: str) -> Fahrzeug | None:
    meta = item.get("meta") or {}
    preis = _wert(meta.get("priceValue"))
    zustand_roh = _wert(meta.get("condition")) or ""
    ez_roh = _wert(meta.get("firstRegistration"))
    ez = date.fromisoformat(ez_roh[:10]) if ez_roh else None

    if zustand_roh == "new":
        zustand = "Tageszulassung" if ez else "Neuwagen"
    else:
        zustand = "Gebraucht"

    seller = meta.get("seller") or {}
    adr = seller.get("addressComponents") or {}
    hinweis = _wert((item.get("description") or {}).get("additionalPriceInformation")) or ""
    netto = sonder = None
    if land == "AT" and preis is not None:
        # Aufbau geprüft für AT: Netto + 20 % MwSt. auf Netto + NoVA (+ Zuschlag) = Gesamtpreis.
        n, s = aufschluesselung(item)
        if n is not None and s is not None and abs(n * 1.2 + s - float(preis)) < 2:
            netto, sonder = n, s
    motor = (_wert(meta.get("engineType")) or "").upper()
    kraftstoff = {"PETROL": "Benzin", "ELECTRIC": "Elektro", "PLUG_IN_HYBRID": "Hybrid",
                  "HYBRID": "Hybrid", "DIESEL": "Diesel"}.get(motor, motor.title())
    co2 = _wert(meta.get("co2Emissions"))
    slug = item.get("listingUrlSlug") or item.get("id")

    return Fahrzeug(
        id=f"porsche-{land}-{item.get('id')}",
        land=land,
        link=f"{BASIS}/{markt}/details/{slug}",
        haendler=_wert(seller.get("name")) or "",
        ort=_wert(adr.get("city")) or "",
        modell=modell,
        variante=_wert(meta.get("title")) or "",
        zustand=zustand,
        erstzulassung=ez,
        km=_wert((meta.get("mileage") or {}).get("value")),
        leistung_kw=_wert(meta.get("enginePower")),
        antrieb={"ALL_WHEEL_DRIVE": "Allrad", "REAR_WHEEL_DRIVE": "Heck"}.get(_wert(meta.get("drivetrain")) or "", ""),
        kraftstoff=kraftstoff,
        farbe_aussen=_wert(meta.get("color")) or "",
        farbe_innen=_wert(meta.get("interiorColor")) or "",
        co2_wltp=int(co2) if co2 is not None else None,
        kennzeichen="",
        preis=float(preis) if preis is not None else None,
        waehrung=_wert(meta.get("priceCurrency")) or "EUR",
        mwst_status=mwst_status(hinweis, zustand_roh),
        preis_hinweis=hinweis,
        netto_im_inserat=netto,
        sondersteuer_im_inserat=sonder,
        ausstattung=f"FIN {meta.get('vin')}" if _wert(meta.get("vin")) else "",
    )


# ---------------------------------------------------------------- Abruf

class KeineVerbindung(Exception):
    pass


def _retry_after(antwort: requests.Response) -> int | None:
    wert = antwort.headers.get("Retry-After", "").strip()
    return int(wert) if wert.isdigit() else None


def _sperr_text(antwort: requests.Response) -> str:
    teile = [f"Zugriff gesperrt ({antwort.status_code})"]
    ra = _retry_after(antwort)
    if ra is not None:
        teile.append(f"Porsche bittet um {ra} s Pause")
    server = antwort.headers.get("Server")
    if server:
        teile.append(f"Server: {server}")
    return ", ".join(teile)


def _hole(session: requests.Session, url: str, schlafen=time.sleep) -> str:
    """Eine Seite holen. Bei 429 mit kurzer Retry-After-Angabe einmal warten und erneut fragen.
    Bot-Prüfungen werden nie umgangen (CLAUDE.md, Abschnitt 8)."""
    for versuch in range(2):
        try:
            antwort = session.get(url, timeout=30)
        except requests.exceptions.ConnectionError as e:
            raise KeineVerbindung("keine Verbindung zu finder.porsche.com (Internet am PC prüfen)") from e
        if "captcha" in antwort.text[:5000].lower():
            raise Gesperrt(f"Bot-Prüfung (CAPTCHA), manuell prüfen: {url}")
        if antwort.status_code == 429 and versuch == 0:
            ra = _retry_after(antwort)
            if ra is not None and ra <= MAX_WARTEN_RETRY_AFTER:
                schlafen(ra + 1)
                continue
        if antwort.status_code in (403, 429):
            raise Gesperrt(_sperr_text(antwort))
        antwort.raise_for_status()
        return antwort.text
    raise Gesperrt("Zugriff gesperrt (429)")


def suche(land: str, auftrag: dict, hole_seite=None) -> list[Fahrzeug]:
    """Alle Fahrzeuge eines Landes. hole_seite(url) -> html; ohne Angabe direkte Abfrage."""
    if land in NICHT_IM_FINDER:
        raise NochNichtAngebunden(f"{land}: nicht im Porsche Finder, offizielle Quelle noch offen")
    markt = MAERKTE.get(land)
    if not markt:
        raise NochNichtAngebunden(f"{land}: kein Porsche-Finder-Markt hinterlegt")

    if hole_seite is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "de,en;q=0.8"})

        def hole_seite(url):
            html = _hole(session, url)
            time.sleep(PAUSE_SEKUNDEN)
            return html
    ergebnis: dict[str, Fahrzeug] = {}
    # Länder, in denen nur Gebrauchte (inkl. Tageszulassungen) erfasst werden, keine Neuwagen
    nur_gebraucht = land in (auftrag.get("nur_gebraucht_laender") or [])

    for modell in auftrag["modelle"]:
        modell = str(modell)
        slug = MODELL_SLUG.get(modell)
        if not slug:
            continue
        for zustand in ZUSTAENDE:
            seite, seiten = 1, 1
            while seite <= min(seiten, MAX_SEITEN):
                url = f"{BASIS}/{markt}/search/{slug}?model={slug}&condition={zustand}&page={seite}"
                html = hole_seite(url)
                items, seiten = items_und_seiten(html)
                for it in items:
                    f = fahrzeug_aus_item(it, land, markt, modell)
                    if f and not (nur_gebraucht and f.zustand == "Neuwagen"):
                        ergebnis[f.id] = f
                seite += 1
    return list(ergebnis.values())


# ---------------------------------------------------------------- Ablauf über alle Finder-Länder

MAX_BROWSER_SPERREN_IN_FOLGE = 2   # sperrt Porsche auch den Browser zweimal, hören wir für heute auf


def alle_laender(laender: list[str], auftrag: dict, browser_starten=None, schlafen=time.sleep,
                 direkt=None) -> dict:
    """Fragt die Finder-Länder nacheinander ab.

    1. Zuerst direkt (schnell, wenig Last).
    2. Sperrt Porsche (HTTP 429/403), wird ab diesem Land der Browser-Helfer verwendet –
       das gesperrte Land wird im Browser noch einmal vollständig abgefragt.
    3. Sperrt auch der Browser zweimal in Folge, werden die restlichen Länder heute ausgelassen.

    Ergebnis: dict mit treffer, protokoll, probleme, ausgefallen, gesperrt (Länder, die heute
    trotz Browser fehlen -> Benachrichtigung an Artur).
    """
    direkt = direkt or suche
    if browser_starten is None and auftrag.get("finder_browser_helfer", True):
        from .porsche_browser import FinderBrowser
        browser_starten = FinderBrowser
    erg = {"treffer": [], "protokoll": [], "probleme": [], "ausgefallen": set(), "gesperrt": []}
    modus = "direkt"
    browser = None
    browser_sperren = 0
    erstes = True
    try:
        for land in laender:
            if modus == "aus":
                erg["ausgefallen"].add(land)
                erg["gesperrt"].append(land)
                erg["protokoll"].append((f"Porsche Finder {land}", "heute ausgelassen (Porsche sperrt auch "
                                         "den Browser-Helfer; nicht weiter angefragt)"))
                continue
            if not erstes:
                schlafen(PAUSE_ZWISCHEN_LAENDERN)
            erstes = False

            if modus == "direkt":
                try:
                    treffer = direkt(land, auftrag)
                    erg["treffer"].extend(treffer)
                    erg["protokoll"].append((f"Porsche Finder {land}", f"{len(treffer)} Fahrzeuge (direkt)"))
                    continue
                except Gesperrt as e:
                    erg["protokoll"].append((f"Porsche Finder {land}", f"direkt gesperrt ({e}) – "
                                             "ab jetzt über den Browser-Helfer"))
                    if browser_starten is None:
                        erg["ausgefallen"].add(land)
                        erg["gesperrt"].append(land)
                        erg["probleme"].append(f"{land}: {e} (Browser-Helfer ausgeschaltet)")
                        continue
                    modus = "browser"
                except Exception as e:  # noqa: BLE001 – ein Land darf die anderen nicht stoppen
                    erg["ausgefallen"].add(land)
                    erg["probleme"].append(f"{land}: {e}")
                    erg["protokoll"].append((f"Porsche Finder {land}", f"FEHLER: {e}"))
                    continue

            # Browser-Helfer
            if browser is None:
                try:
                    browser = browser_starten()
                    browser.__enter__()
                except Exception as e:  # noqa: BLE001
                    browser = None
                    msg = f"Browser-Helfer startet nicht: {e}"
                    erg["probleme"].append(msg)
                    erg["protokoll"].append(("Browser-Helfer", f"FEHLER: {msg}"))
                    erg["ausgefallen"].add(land)
                    erg["gesperrt"].append(land)
                    modus = "aus"
                    continue
                erg["protokoll"].append(("Browser-Helfer", f"gestartet ({getattr(browser, 'kanal', '') or 'Browser'})"))
            try:
                treffer = suche(land, auftrag, hole_seite=browser.hole)
                erg["treffer"].extend(treffer)
                browser_sperren = 0
                erg["protokoll"].append((f"Porsche Finder {land}", f"{len(treffer)} Fahrzeuge (Browser-Helfer)"))
            except Exception as e:  # noqa: BLE001
                erg["ausgefallen"].add(land)
                erg["probleme"].append(f"{land}: {e}")
                erg["protokoll"].append((f"Porsche Finder {land}", f"FEHLER (Browser-Helfer): {e}"))
                if isinstance(e, Gesperrt):
                    erg["gesperrt"].append(land)
                    browser_sperren += 1
                    if browser_sperren >= MAX_BROWSER_SPERREN_IN_FOLGE:
                        modus = "aus"
    finally:
        if browser is not None:
            browser.__exit__(None, None, None)
    return erg
