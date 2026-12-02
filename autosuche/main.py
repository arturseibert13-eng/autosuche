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
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from .bericht.email import sende, zusammenfassung_html
from .bericht.excel import erstelle_excel
from .fahrzeug import Fahrzeug, passt_zum_suchauftrag
from .steuern.netto import berechne_netto
from .steuern.waehrung import lade_ezb_kurse
from .suche import porsche, autotalli_fi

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


def verlauf_abgleichen(fahrzeuge: list[Fahrzeug], vortag: dict[str, Fahrzeug], heute: date) -> list[str]:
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
    return [f"{v.variante} ({v.land}) nicht mehr verfügbar" for k, v in vortag.items() if k not in aktuelle]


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
    else:
        roh = []
        for land in auftrag["laender"]:
            if land == "FI":
                try:
                    treffer, hinweise = autotalli_fi.suche(auftrag)
                    roh.extend(treffer)
                    protokoll.append(("Finnland (Porsche Center über Autotalli)", f"{len(treffer)} Fahrzeuge"))
                    protokoll.extend(("Hinweis FI", h) for h in hinweise)
                except Exception as e:  # noqa: BLE001
                    probleme.append(f"Finnland: {e}")
                    protokoll.append(("Finnland", f"FEHLER: {e}"))
                continue
            try:
                treffer = porsche.suche(land, auftrag)
                roh.extend(treffer)
                protokoll.append((f"Porsche Finder {land}", f"{len(treffer)} Fahrzeuge"))
            except Exception as e:  # noqa: BLE001 – ein Land darf die anderen nicht stoppen
                probleme.append(str(e))
                protokoll.append((f"Porsche Finder {land}", f"FEHLER: {e}"))

    fahrzeuge = [f for f in roh if passt_zum_suchauftrag(f, auftrag, heute)]
    for f in fahrzeuge:
        berechne_netto(f, steuern, kurse, heute)

    vortag = {} if args.beispiel else lade_vortag(heute)
    weg = verlauf_abgleichen(fahrzeuge, vortag, heute)
    if weg:
        protokoll.append(("Nicht mehr verfügbar", "; ".join(weg)))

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
