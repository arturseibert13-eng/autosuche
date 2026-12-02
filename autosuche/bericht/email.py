"""Versand über die Brevo-API. Der Schlüssel kommt nur aus der Umgebung (GitHub Secret BREVO_API_KEY)."""
from __future__ import annotations

import base64
import html
import os
from pathlib import Path

import requests

from ..fahrzeug import Fahrzeug, NEU, GEBRAUCHT, PRUEFEN, OFFEN

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def zusammenfassung_html(uebersicht: dict, fahrzeuge: list[Fahrzeug], probleme: list[str],
                         datum: str, beispiel: bool) -> str:
    z = []
    if beispiel:
        z.append("<p style='background:#CDB68A;padding:8px'><b>PROBELAUF mit erfundenen Beispieldaten.</b> "
                 "Das sind keine echten Fahrzeuge. Getestet werden Steuerrechnung, Excel und Versand.</p>")
    z.append(f"<h2>Autosuche Porsche – {html.escape(datum)}</h2>")
    neu = sum(f.neu_seit_gestern for f in fahrzeuge)
    pruefen = sum(f.markierung == PRUEFEN for f in fahrzeuge)
    offen = sum(f.markierung == OFFEN for f in fahrzeuge)
    z.append(f"<p>{len(fahrzeuge)} Fahrzeuge gefunden · {neu} neu seit gestern · "
             f"🟡 {pruefen} zu prüfen · 🔴 {offen} ohne Nettopreis</p>")
    z.append("<h3>Günstigstes Fahrzeug je Liste (netto)</h3><table cellpadding='4' style='border-collapse:collapse'>")
    z.append("<tr style='background:#44546A;color:#fff'><th>Liste</th><th>Netto €</th><th>Variante</th>"
             "<th>Land</th><th>Markierung</th></tr>")
    for (kategorie, modell), liste in uebersicht.items():
        if liste:
            f = liste[0]
            betrag = f"{f.netto_eur:,.0f}".replace(",", ".")
            z.append(f"<tr><td>{kategorie} – {html.escape(modell)}</td>"
                     f"<td style='text-align:right'>{betrag}</td>"
                     f"<td><a href='{html.escape(f.link)}'>{html.escape(f.variante)}</a></td>"
                     f"<td>{f.land}</td><td>{f.markierung}</td></tr>")
        else:
            z.append(f"<tr><td>{kategorie} – {html.escape(modell)}</td><td colspan='4'>keine Treffer</td></tr>")
    z.append("</table>")
    if probleme:
        z.append("<h3>Probleme beim Abruf</h3><ul>" +
                 "".join(f"<li>{html.escape(p)}</li>" for p in probleme) + "</ul>")
    z.append("<p>Alle Details stehen in der Excel-Datei im Anhang.</p>")
    return "\n".join(z)


def sende(betreff: str, html_text: str, anhang: Path, auftrag: dict) -> None:
    schluessel = os.environ.get("BREVO_API_KEY")
    if not schluessel:
        raise RuntimeError("BREVO_API_KEY ist nicht gesetzt (GitHub Secret fehlt?)")
    daten = {
        "sender": {"email": auftrag["absender"], "name": auftrag.get("absender_name", "Autosuche")},
        "to": [{"email": auftrag["empfaenger"]}],
        "subject": betreff,
        "htmlContent": html_text,
        "attachment": [{"name": anhang.name, "content": base64.b64encode(anhang.read_bytes()).decode()}],
    }
    antwort = requests.post(BREVO_URL, json=daten, timeout=60,
                            headers={"api-key": schluessel, "accept": "application/json"})
    if antwort.status_code >= 300:
        raise RuntimeError(f"Brevo-Versand fehlgeschlagen: {antwort.status_code} {antwort.text[:300]}")
