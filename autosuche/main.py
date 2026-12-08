"""Tageslauf: suchen -> Netto rechnen -> Verlauf -> Excel -> E-Mail.

Aufruf:
    python -m autosuche.main                 # echter Lauf
    python -m autosuche.main --beispiel      # Probelauf mit erfundenen Daten
    python -m autosuche.main --ohne-mail     # nur Excel erzeugen
    python -m autosuche.main --zeitplan      # vom GitHub-Zeitplan: läuft nur um 6 Uhr Wiener Zeit
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import yaml

from .bericht.email import sende, zusammenfassung_html
from .bericht.excel import erstelle_excel
from .fahrzeug import Fahrzeug, passt_zum_suchauftrag, SICHER, PRUEFEN
from .steuern.netto import berechne_netto
from .steuern.waehrung import lade_ezb_kurse
from .suche import porsche, autotalli_fi, hedin_se, dinbil_se, skandinavien

WURZEL = Path(__file__).resolve().parent.parent
WIEN = ZoneInfo("Europe/Vienna")


def lade_yaml(name: str) -> dict:
    return yaml.safe_load((WURZEL / "config" / name).read_text(encoding="utf-8"))


def lade_vortag(heute: date) -> dict[str, Fahrzeug]:
    ordner = sorted(p for p in (WURZEL / "daten").glob("*/fahrzeuge.json") if p.parent.name < heute.isoformat())
    if not ordner:
        return {}
    daten = json.loads(ordner[-1].read_text(encoding="utf-8"))
    return {d["id"]: Fahrzeug.aus_dict(d) for d in daten}


NETZ_TEST_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
UEBERNEHMEN_MAX_TAGE = 7  # so lange bleiben Fahrzeuge stehen, wenn ihre Quelle ausfällt


def warte_auf_internet(versuche: int = 10, pause: float = 60, url: str = NETZ_TEST_URL,
                       holen=requests.get, schlafen=time.sleep) -> bool:
    """Nach dem Aufwachen hat der PC oft noch kein Netz. Bis zu ~10 Minuten warten."""
    for i in range(versuche):
        try:
            holen(url, timeout=15)
            return True
        except requests.exceptions.RequestException:
            if i < versuche - 1:
                print(f"Noch keine Internetverbindung, neuer Versuch in {pause:.0f} s ...")
                schlafen(pause)
    return False


def nicht_geprueft_uebernehmen(vortag: dict[str, Fahrzeug], aktuelle: set[str],
                               ausgefallen: set[str], heute: date) -> list[Fahrzeug]:
    """Fahrzeuge aus Ländern, deren Quelle heute ausgefallen ist, mit Vermerk stehen lassen
    statt sie als „nicht mehr verfügbar“ zu melden."""
    uebernommen = []
    for k, v in vortag.items():
        if k in aktuelle or v.land not in ausgefallen:
            continue
        stand = v.zuletzt_gesehen or heute
        if (heute - stand).days > UEBERNEHMEN_MAX_TAGE:
            continue
        hinweis = f"Quelle heute nicht abrufbar – Stand vom {stand:%d.%m.%Y}"
        v.grund = [g for g in v.grund if not g.startswith("Quelle heute nicht abrufbar")] + [hinweis]
        if v.markierung == SICHER:
            v.markierung = PRUEFEN
        v.neu_seit_gestern = False
        v.preis_gesenkt = False
        uebernommen.append(v)
    return uebernommen


def verlauf_abgleichen(fahrzeuge: list[Fahrzeug], vortag: dict[str, Fahrzeug], heute: date,
                       ausgefallen: set[str] = frozenset()) -> list[str]:
    for f in fahrzeuge:
        alt = vortag.get(f.id)
        f.zuletzt_gesehen = heute
        if alt is None:
            f.erstmals_gesehen = heute
            f.neu_seit_gestern = bool(vortag)
        else:
            f.erstmals_gesehen = alt.erstmals_gesehen or heute
            if f.netto_eur is not None and alt.netto_eur is not None and f.netto_eur < alt.netto_eur - 1:
                f.preis_gesenkt = True
    aktuelle = {f.id for f in fahrzeuge}
    return [f"{v.variante} ({v.land}) nicht mehr verfügbar" for k, v in vortag.items()
            if k not in aktuelle and v.land not in ausgefallen]


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--beispiel", action="store_true")
    p.add_argument("--ohne-mail", action="store_true")
    p.add_argument("--zeitplan", action="store_true")
    p.add_argument("--ausgabe", default=str(WURZEL / "ausgabe"))
    args = p.parse_args(argv)

    jetzt = datetime.now(WIEN)
    heute = jetzt.date()
    auftrag = lade_yaml("suchauftraege.yaml")
    steuern = lade_yaml("steuern.yaml")

    if args.zeitplan:
        start = date.fromisoformat(str(auftrag.get("start_datum", "2000-01-01")))
        if heute < start:
            print(f"Zeitplan startet erst am {start}.")
            return 0
        if jetzt.hour < 6:
            print(f"Jetzt ist {jetzt:%H:%M} Wiener Zeit, Lauf erst ab 6 Uhr.")
            return 0
        # Nur einmal pro Tag (der PC kann aus dem Ruhezustand später aufwachen).
        if (WURZEL / "berichte" / f"Autosuche_Porsche_{heute.isoformat()}.xlsx").exists():
            print("Heute wurde bereits ein Bericht erstellt.")
            return 0

    if not args.beispiel and not warte_auf_internet():
        print("Keine Internetverbindung – kein Bericht. Der nächste geplante Lauf versucht es erneut.")
        return 1

    protokoll: list[tuple[str, str]] = [("Lauf", f"{jetzt:%d.%m.%Y %H:%M} Wiener Zeit"
                                         + (" – PROBELAUF mit Beispieldaten" if args.beispiel else ""))]
    probleme: list[str] = []

    # Wechselkurse
    try:
        kurse, kursdatum = lade_ezb_kurse()
        protokoll.append(("Wechselkurse", f"EZB vom {kursdatum}: " +
                          ", ".join(f"{k} {v}" for k, v in kurse.items() if k in ("SEK", "DKK", "PLN", "CZK", "HUF", "RON"))))
    except Exception as e:  # noqa: BLE001
        kurse = {"EUR": 1.0}
        probleme.append(f"EZB-Kurse nicht abrufbar ({e}); Fremdwährungen bleiben offen")
        protokoll.append(("Wechselkurse", "nicht abrufbar"))

    # Suche
    if args.beispiel:
        from .beispieldaten import erzeuge
        roh = erzeuge(heute)
        kurse.setdefault("SEK", 11.0)
        protokoll.append(("Datenquelle", "erfundene Beispieldaten"))
        ausgefallen = set()
    else:
        roh = []
        ausgefallen: set[str] = set()
        sperren_in_folge = 0
        finder_abgefragt = False
        for land in auftrag["laender"]:
            if land == "FI":
                try:
                    treffer, hinweise = autotalli_fi.suche(auftrag)
                    roh.extend(treffer)
                    protokoll.append(("Finnland (Porsche Center über Autotalli)", f"{len(treffer)} Fahrzeuge"))
                    protokoll.extend(("Hinweis FI", h) for h in hinweise)
                except Exception as e:  # noqa: BLE001
                    ausgefallen.add("FI")
                    probleme.append(f"Finnland: {e}")
                    protokoll.append(("Finnland", f"FEHLER: {e}"))
                continue
            if land == "SE":
                # Zwei Betreiber, zwei Quellen. Fällt eine aus, läuft die andere weiter.
                se_fehler = 0
                for name, modul in (("hedinautomotive.se", hedin_se), ("dinbil.se", dinbil_se)):
                    try:
                        treffer, hinweise = modul.suche(auftrag, heute)
                        roh.extend(treffer)
                        protokoll.append((f"Schweden (Porsche Center über {name})", f"{len(treffer)} Fahrzeuge"))
                        protokoll.extend(("Hinweis SE", h) for h in hinweise)
                    except Exception as e:  # noqa: BLE001
                        se_fehler += 1
                        probleme.append(f"Schweden ({name}): {e}")
                        protokoll.append((f"Schweden ({name})", f"FEHLER: {e}"))
                if se_fehler:
                    # Fahrzeuge vom Vortag stehen lassen statt sie als verkauft zu melden.
                    ausgefallen.add("SE")
                protokoll.extend(skandinavien.protokoll_se())
                continue
            if land == "DK":
                protokoll.extend(skandinavien.protokoll_dk())
                continue
            if land in porsche.NICHT_IM_FINDER:
                msg = f"{land}: nicht im Porsche Finder, offizielle Quelle noch offen"
                probleme.append(msg)
                protokoll.append((f"Porsche Finder {land}", f"FEHLER: {msg}"))
                continue
            if sperren_in_folge >= porsche.MAX_SPERREN_IN_FOLGE:
                ausgefallen.add(land)
                protokoll.append((f"Porsche Finder {land}", "heute ausgelassen (Porsche sperrt, "
                                  f"nach {porsche.MAX_SPERREN_IN_FOLGE} Sperren in Folge nicht weiter angefragt)"))
                continue
            if finder_abgefragt:
                time.sleep(porsche.PAUSE_ZWISCHEN_LAENDERN)
            finder_abgefragt = True
            try:
                treffer = porsche.suche(land, auftrag)
                roh.extend(treffer)
                sperren_in_folge = 0
                protokoll.append((f"Porsche Finder {land}", f"{len(treffer)} Fahrzeuge"))
            except Exception as e:  # noqa: BLE001 – ein Land darf die anderen nicht stoppen
                ausgefallen.add(land)
                if isinstance(e, porsche.Gesperrt):
                    sperren_in_folge += 1
                probleme.append(f"{land}: {e}")
                protokoll.append((f"Porsche Finder {land}", f"FEHLER: {e}"))

    fahrzeuge = [f for f in roh if passt_zum_suchauftrag(f, auftrag, heute)]
    for f in fahrzeuge:
        berechne_netto(f, steuern, kurse, heute)

    vortag = {} if args.beispiel else lade_vortag(heute)
    weg = verlauf_abgleichen(fahrzeuge, vortag, heute, ausgefallen)
    if weg:
        protokoll.append(("Nicht mehr verfügbar", "; ".join(weg)))
    uebernommen = nicht_geprueft_uebernehmen(vortag, {f.id for f in fahrzeuge}, ausgefallen, heute)
    if uebernommen:
        fahrzeuge.extend(uebernommen)
        protokoll.append(("Vom Vortag übernommen", f"{len(uebernommen)} Fahrzeuge aus heute nicht "
                          f"abrufbaren Quellen ({', '.join(sorted({f.land for f in uebernommen}))}), "
                          "markiert mit „Quelle heute nicht abrufbar“"))

    for code in auftrag["laender"]:
        l = steuern["laender"].get(code, {})
        protokoll.append((f"Steuern {code}", f"MwSt. {l.get('mwst')} %, Sondersteuer: {l.get('sondersteuer')}"
                          + (f", Rechner: {l[l['sondersteuer']].get('rechner')}" if l.get("sondersteuer") in l else "")))
    protokoll.append(("Stand Steuersätze", str(steuern.get("stand"))))
    for pr in probleme:
        protokoll.append(("Problem", pr))

    # Ausgabe
    ausgabe = Path(args.ausgabe)
    praefix = "PROBELAUF_" if args.beispiel else ""
    excel = ausgabe / f"{praefix}Autosuche_Porsche_{heute.isoformat()}.xlsx"
    uebersicht = erstelle_excel(excel, fahrzeuge, [str(m) for m in auftrag["modelle"]],
                                auftrag["top_anzahl"], protokoll, beispiel=args.beispiel)
    print(f"Excel: {excel} ({len(fahrzeuge)} Fahrzeuge)")

    if not args.beispiel:
        ziel = WURZEL / "daten" / heute.isoformat()
        ziel.mkdir(parents=True, exist_ok=True)
        (ziel / "fahrzeuge.json").write_text(
            json.dumps([f.als_dict() for f in fahrzeuge], ensure_ascii=False, indent=1), encoding="utf-8")

    if not auftrag.get("email_versand", False):
        print("E-Mail-Versand ist ausgeschaltet (config/suchauftraege.yaml).")
    elif not args.ohne_mail:
        betreff = ("PROBELAUF – " if args.beispiel else "") + f"Autosuche Porsche {heute:%d.%m.%Y}"
        html_text = zusammenfassung_html(uebersicht, fahrzeuge, probleme, f"{heute:%d.%m.%Y}", args.beispiel)
        sende(betreff, html_text, excel, auftrag)
        print(f"E-Mail an {auftrag['empfaenger']} verschickt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
