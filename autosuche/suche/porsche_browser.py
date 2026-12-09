"""Browser-Helfer für den Porsche Finder.

Wenn finder.porsche.com die direkte Abfrage mit „Zu viele Anfragen“ (HTTP 429) ablehnt,
öffnet der Tageslauf die Seiten stattdessen in einem echten Browser auf Arturs PC –
so wie ein Mensch: Seite laden, lesen, Pause, nächste Seite.

Regeln (CLAUDE.md, Abschnitt 8):
- Nur offizielle Porsche-Seiten (finder.porsche.com), nur lesen, keine Formulare, kein Login.
- Langsam: zufällige Pause von 8–14 Sekunden zwischen zwei Seiten.
- Der Browser gibt sich nicht als etwas anderes aus (kein Tarnen, kein gefälschter User-Agent).
- CAPTCHAs, „Bist du ein Mensch?“-Prüfungen oder Sicherheits-Checkpoints werden NIE
  angeklickt, gelöst oder umgangen. Erscheint so etwas, gilt das Land als gesperrt und
  Artur wird benachrichtigt.

Technik: Playwright (Python-Paket, kommt über requirements.txt) steuert den Chrome bzw.
Edge, der auf dem PC ohnehin installiert ist. Es muss nichts von Hand installiert werden.
Arturs persönliches Chrome-Profil (Lesezeichen, Anmeldungen) wird NICHT verwendet –
jeder Lauf startet mit einem leeren, frischen Browserprofil.
"""
from __future__ import annotations

import random
import time

from .porsche import BASIS, Gesperrt, payload_aus_html

PAUSE_MIN = 8.0
PAUSE_MAX = 14.0
SEITEN_TIMEOUT_MS = 60_000
# Reihenfolge: zuerst der installierte Google Chrome, sonst Microsoft Edge (ist auf jedem Windows).
KANAELE = ("chrome", "msedge")
SPERR_WOERTER = ("captcha", "security checkpoint", "verify you are human", "bist du ein mensch",
                 "are you a robot", "access denied", "too many requests")
# Bilder, Videos und Schriften werden nicht geladen: weniger Last für Porsche, schneller für uns.
NICHT_LADEN = {"image", "media", "font"}


class BrowserFehlt(Exception):
    pass


def ist_sperrseite(status: int | None, html: str) -> str | None:
    """Liefert den Sperrgrund, wenn die Seite keine Fahrzeugdaten, sondern eine Sperre zeigt."""
    if status in (403, 429):
        return f"Zugriff gesperrt ({status}) auch im Browser – nicht umgangen"
    if '"items":[' in payload_aus_html(html):
        return None
    text = html[:20000].lower()
    for wort in SPERR_WOERTER:
        if wort in text:
            return f"Sperr- oder Prüfseite im Browser („{wort}“) – nicht umgangen, manuell prüfen"
    return "Browser: Seite ohne Fahrzeugdaten (Aufbau geändert oder unbekannte Sperre), manuell prüfen"


class FinderBrowser:
    """Ein Browser für den ganzen Lauf. Benutzung:

        with FinderBrowser() as b:
            html = b.hole(url)
    """

    def __init__(self, headless: bool = True, schlafen=time.sleep):
        self.headless = headless
        self.schlafen = schlafen
        self.kanal = None
        self._pw = self._browser = self._seite = None
        self._erste = True

    def __enter__(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as e:
            raise BrowserFehlt("Python-Paket „playwright“ fehlt (pip install -r requirements.txt)") from e
        self._pw = sync_playwright().start()
        fehler = []
        for kanal in KANAELE:
            try:
                self._browser = self._pw.chromium.launch(channel=kanal, headless=self.headless)
                self.kanal = kanal
                break
            except Exception as e:  # noqa: BLE001
                fehler.append(f"{kanal}: {str(e).splitlines()[0]}")
        if self._browser is None:
            self._pw.stop()
            raise BrowserFehlt("weder Chrome noch Edge startbar (" + "; ".join(fehler) + ")")
        kontext = self._browser.new_context(locale="de-DE", timezone_id="Europe/Vienna")
        kontext.route("**/*", lambda r: r.abort() if r.request.resource_type in NICHT_LADEN
                      else r.continue_())
        self._seite = kontext.new_page()
        return self

    def __exit__(self, *exc):
        try:
            if self._browser:
                self._browser.close()
        finally:
            if self._pw:
                self._pw.stop()
        return False

    def hole(self, url: str) -> str:
        if not url.startswith(BASIS + "/"):
            raise ValueError(f"Browser-Helfer öffnet nur den Porsche Finder, nicht {url}")
        if not self._erste:
            self.schlafen(random.uniform(PAUSE_MIN, PAUSE_MAX))
        self._erste = False
        antwort = self._seite.goto(url, wait_until="domcontentloaded", timeout=SEITEN_TIMEOUT_MS)
        html = self._seite.content()
        grund = ist_sperrseite(antwort.status if antwort else None, html)
        if grund:
            raise Gesperrt(f"{grund}: {url}")
        return html
