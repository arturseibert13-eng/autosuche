"""Excel-Bericht: Top-Liste (Anzahl laut config, derzeit 25) je Kategorie und Modell, europaweit nach Netto-EUR sortiert."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ..fahrzeug import Fahrzeug, NEU, GEBRAUCHT, SICHER, PRUEFEN, OFFEN

FARBE = {
    SICHER: PatternFill("solid", fgColor="D9EAD3"),
    PRUEFEN: PatternFill("solid", fgColor="FFF2CC"),
    OFFEN: PatternFill("solid", fgColor="F4CCCC"),
}
SYMBOL = {SICHER: "🟢 sicher", PRUEFEN: "🟡 prüfen", OFFEN: "🔴 offen"}
KOPF_FILL = PatternFill("solid", fgColor="44546A")
KOPF_FONT = Font(bold=True, color="FFFFFF")
HINWEIS_FILL = PatternFill("solid", fgColor="CDB68A")

TOP_SPALTEN = [
    ("Platz", 7), ("Netto €", 13), ("Markierung", 13), ("Grund", 40), ("Variante", 30),
    ("Land", 7), ("Händler", 28), ("EZ", 10), ("km", 9), ("Farbe", 18),
    ("Preis Inserat", 14), ("Währung", 9), ("Sondersteuer €", 14), ("Neu/Preis↓", 12), ("Link", 12),
]


def top_liste(fahrzeuge: list[Fahrzeug], kategorie: str, modell: str, anzahl: int) -> list[Fahrzeug]:
    kandidaten = [f for f in fahrzeuge
                  if f.kategorie == kategorie and f.modell == modell and f.netto_eur is not None]
    return sorted(kandidaten, key=lambda f: f.netto_eur)[:anzahl]


def _kopf(ws, spalten):
    for i, (name, breite) in enumerate(spalten, 1):
        c = ws.cell(row=1, column=i, value=name)
        c.fill, c.font = KOPF_FILL, KOPF_FONT
        c.alignment = Alignment(vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = breite
    ws.freeze_panes = "A2"


def _link(cell, url):
    cell.value = "öffnen"
    cell.hyperlink = url
    cell.font = Font(color="0563C1", underline="single")


def _status(f: Fahrzeug) -> str:
    teile = []
    if f.neu_seit_gestern:
        teile.append("NEU")
    if f.preis_gesenkt:
        teile.append("Preis ↓")
    return " ".join(teile)


def _top_blatt(wb, titel, liste, beispiel: bool):
    ws = wb.create_sheet(titel)
    _kopf(ws, TOP_SPALTEN)
    for r, f in enumerate(liste, 2):
        werte = [r - 1, f.netto_eur, SYMBOL[f.markierung], "; ".join(f.grund), f.variante, f.land,
                 f.haendler, f.erstzulassung.strftime("%m/%Y") if f.erstzulassung else "",
                 f.km, f.farbe_aussen, f.preis, f.waehrung, f.sondersteuer_eur, _status(f)]
        for c, w in enumerate(werte, 1):
            ws.cell(row=r, column=c, value=w)
        ws.cell(row=r, column=2).number_format = '#,##0 "€"'
        ws.cell(row=r, column=11).number_format = "#,##0"
        ws.cell(row=r, column=13).number_format = '#,##0 "€"'
        ws.cell(row=r, column=3).fill = FARBE[f.markierung]
        _link(ws.cell(row=r, column=15), f.link)
    if not liste:
        ws.cell(row=2, column=1, value="Keine Fahrzeuge mit berechenbarem Nettopreis gefunden.")
    _beispiel_hinweis(ws, beispiel, len(liste) + 3)


def _beispiel_hinweis(ws, beispiel, zeile):
    if beispiel:
        c = ws.cell(row=zeile, column=1, value="PROBELAUF mit erfundenen Beispieldaten – keine echten Fahrzeuge!")
        c.font = Font(bold=True)
        c.fill = HINWEIS_FILL


ALLE_SPALTEN = [
    ("Kategorie", 11), ("Modell", 9), ("Variante", 30), ("Zustand", 14), ("Netto €", 13), ("Markierung", 13),
    ("Grund", 40), ("Land", 7), ("Händler", 28), ("Ort", 16), ("EZ", 10), ("km", 9), ("kW", 6),
    ("Antrieb", 10), ("Kraftstoff", 10), ("Farbe außen", 18), ("Farbe innen", 18), ("CO₂ g/km", 9),
    ("Preis Inserat", 14), ("Währung", 9), ("Kurs", 8), ("MwSt. %", 8), ("MwSt.-Status", 12),
    ("Sondersteuer €", 14), ("Sondersteuer Art", 22), ("Rechenweg", 60), ("Kennzeichen", 12),
    ("Fahrzeug-ID", 18), ("Erstmals gesehen", 14), ("Zuletzt gesehen", 14), ("Neu/Preis↓", 12), ("Link", 10),
]


def _alle_blatt(wb, titel, fahrzeuge, beispiel):
    ws = wb.create_sheet(titel)
    _kopf(ws, ALLE_SPALTEN)
    for r, f in enumerate(fahrzeuge, 2):
        werte = [f.kategorie, f.modell, f.variante, f.zustand, f.netto_eur, SYMBOL[f.markierung],
                 "; ".join(f.grund), f.land, f.haendler, f.ort,
                 f.erstzulassung.strftime("%m/%Y") if f.erstzulassung else "", f.km, f.leistung_kw,
                 f.antrieb, f.kraftstoff, f.farbe_aussen, f.farbe_innen, f.co2_wltp, f.preis, f.waehrung,
                 f.kurs, f.mwst_satz, f.mwst_status, f.sondersteuer_eur, f.sondersteuer_art, f.rechenweg,
                 f.kennzeichen, f.id,
                 f.erstmals_gesehen.isoformat() if f.erstmals_gesehen else "",
                 f.zuletzt_gesehen.isoformat() if f.zuletzt_gesehen else "", _status(f)]
        for c, w in enumerate(werte, 1):
            ws.cell(row=r, column=c, value=w)
        ws.cell(row=r, column=5).number_format = '#,##0 "€"'
        ws.cell(row=r, column=6).fill = FARBE[f.markierung]
        _link(ws.cell(row=r, column=len(ALLE_SPALTEN)), f.link)
    if fahrzeuge:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(ALLE_SPALTEN))}{len(fahrzeuge) + 1}"
    _beispiel_hinweis(ws, beispiel, len(fahrzeuge) + 3)


def _protokoll_blatt(wb, protokoll: list[tuple[str, str]]):
    ws = wb.create_sheet("Protokoll")
    _kopf(ws, [("Punkt", 30), ("Details", 100)])
    for r, (punkt, text) in enumerate(protokoll, 2):
        ws.cell(row=r, column=1, value=punkt)
        ws.cell(row=r, column=2, value=text).alignment = Alignment(wrap_text=True, vertical="top")


def erstelle_excel(pfad: Path, fahrzeuge: list[Fahrzeug], modelle: list[str], anzahl: int,
                   protokoll: list[tuple[str, str]], beispiel: bool = False) -> dict:
    wb = Workbook()
    wb.remove(wb.active)
    uebersicht = {}
    for kategorie in (NEU, GEBRAUCHT):
        for modell in modelle:
            liste = top_liste(fahrzeuge, kategorie, modell, anzahl)
            _top_blatt(wb, f"{kategorie} – {modell}", liste, beispiel)
            uebersicht[(kategorie, modell)] = liste
    offen = [f for f in fahrzeuge if f.markierung == OFFEN]
    _alle_blatt(wb, "Offen", offen, beispiel)
    sortiert = sorted(fahrzeuge, key=lambda f: (f.kategorie, f.modell, f.netto_eur is None, f.netto_eur or 0))
    _alle_blatt(wb, "Alle Treffer", sortiert, beispiel)
    _protokoll_blatt(wb, protokoll)
    pfad.parent.mkdir(parents=True, exist_ok=True)
    wb.save(pfad)
    return uebersicht
