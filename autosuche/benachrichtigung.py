"""Artur benachrichtigen, wenn Porsche-Finder-Länder heute fehlen (z. B. auch der Browser-Helfer gesperrt).

Wege (alle, die verfügbar sind):
1. GitHub-Meldung („Issue“) im Repository – GitHub schickt Artur dazu automatisch eine E-Mail.
   Braucht im Ablauf GITHUB_TOKEN und GITHUB_REPOSITORY (setzt GitHub Actions selbst).
2. E-Mail über Brevo an den Empfänger aus config/suchauftraege.yaml, wenn BREVO_API_KEY gesetzt
   und warnung_per_email nicht ausgeschaltet ist.
3. Warnhinweis in der GitHub-Ablaufanzeige (gelbes Dreieck).
"""
from __future__ import annotations

import html
import os

import requests

GITHUB_API = "https://api.github.com"


def text_finder_gesperrt(laender: list[str], probleme: list[str], datum: str) -> tuple[str, str]:
    titel = f"Autosuche {datum}: Porsche Finder – {', '.join(laender)} fehlen"
    zeilen = [
        f"Der Tageslauf vom {datum} konnte diese Länder im Porsche Finder nicht abrufen: "
        f"**{', '.join(laender)}**.",
        "",
        "Meist heißt das: Porsche hat die direkte Abfrage abgelehnt und auch der Browser-Helfer kam "
        "nicht durch (genauer Grund unten). Sperren und Prüfseiten werden bewusst nicht umgangen.",
        "",
        "Im Bericht stehen für diese Länder die Fahrzeuge vom letzten erfolgreichen Lauf "
        "(markiert „Quelle heute nicht abrufbar“).",
        "",
        "Gemeldete Fehler:",
        *[f"- {p}" for p in probleme],
        "",
        "Was tun: Porsche Finder im eigenen Chrome öffnen und prüfen, ob die Seite normal lädt. "
        "Den Lauf kann man unter Actions → „Autosuche täglich“ → „Run workflow“ später erneut starten "
        "(an Tagen mit Bericht erst nach dem Löschen des Tagesberichts).",
    ]
    return titel, "\n".join(zeilen)


def github_meldung(titel: str, text: str, holen=None) -> str:
    holen = holen or requests.post
    token = os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not token or not repo:
        return "GitHub-Meldung: nicht möglich (kein GITHUB_TOKEN)"
    r = holen(f"{GITHUB_API}/repos/{repo}/issues", timeout=30,
              headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
              json={"title": titel, "body": text})
    if r.status_code >= 300:
        return f"GitHub-Meldung fehlgeschlagen ({r.status_code})"
    return f"GitHub-Meldung erstellt: {r.json().get('html_url', '')}"


def email_meldung(titel: str, text: str, auftrag: dict, holen=None) -> str:
    from .bericht.email import BREVO_URL
    holen = holen or requests.post
    schluessel = os.environ.get("BREVO_API_KEY")
    if not auftrag.get("warnung_per_email", True):
        return "E-Mail-Warnung: ausgeschaltet"
    if not schluessel:
        return "E-Mail-Warnung: nicht möglich (BREVO_API_KEY fehlt)"
    inhalt = "<br>".join(html.escape(z) for z in text.replace("**", "").splitlines())
    r = holen(BREVO_URL, timeout=60, headers={"api-key": schluessel, "accept": "application/json"},
              json={"sender": {"email": auftrag["absender"], "name": auftrag.get("absender_name", "Autosuche")},
                    "to": [{"email": auftrag["empfaenger"]}], "subject": titel,
                    "htmlContent": f"<p>{inhalt}</p>"})
    if r.status_code >= 300:
        return f"E-Mail-Warnung fehlgeschlagen ({r.status_code})"
    return f"E-Mail-Warnung an {auftrag['empfaenger']} verschickt"


def melde(titel: str, text: str, auftrag: dict) -> list[str]:
    print(f"::warning title=Porsche Finder gesperrt::{titel}")
    ergebnisse = []
    for weg in (lambda: github_meldung(titel, text), lambda: email_meldung(titel, text, auftrag)):
        try:
            ergebnisse.append(weg())
        except Exception as e:  # noqa: BLE001 – Benachrichtigung darf den Lauf nicht stoppen
            ergebnisse.append(f"Benachrichtigung fehlgeschlagen: {e}")
    for e in ergebnisse:
        print(e)
    return ergebnisse
