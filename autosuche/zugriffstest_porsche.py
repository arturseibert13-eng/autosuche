"""Langsam-Test: Sperrt der Porsche Finder wegen zu vieler Abfragen oder grundsätzlich?

Aufruf auf Arturs PC (oder in GitHub über „Porsche-Zugriff testen“):
    python -m autosuche.zugriffstest_porsche

Fragt nur 3 Seiten ab, mit je 2 Minuten Pause, ehrlicher User-Agent wie im Tageslauf.
Danach 1 Seite über den Browser-Helfer (echter Chrome/Edge), um zu sehen, ob der durchkommt.
Nichts wird umgangen; es wird nur festgehalten, was Porsche antwortet.
"""
from __future__ import annotations

import time
from datetime import datetime

import requests

from .suche.porsche import BASIS, USER_AGENT

SEITEN = [
    "at/de-AT/search/911?model=911&condition=new&page=1",
    "de/de-DE/search/macan?model=macan&condition=new&page=1",
    "nl/nl-NL/search/cayenne?model=cayenne&condition=new&page=1",
]
PAUSE = 120


def main() -> int:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "de,en;q=0.8"})
    ergebnisse = []
    for i, pfad in enumerate(SEITEN):
        if i:
            print(f"... {PAUSE} s Pause ...", flush=True)
            time.sleep(PAUSE)
        url = f"{BASIS}/{pfad}"
        try:
            r = session.get(url, timeout=30)
            zeile = (f"{datetime.now():%H:%M:%S}  {r.status_code}  {pfad}  "
                     f"Retry-After={r.headers.get('Retry-After', '-')}  Server={r.headers.get('Server', '-')}  "
                     f"Fahrzeugdaten={'ja' if 'items' in r.text else 'nein'}")
            ergebnisse.append(r.status_code)
        except requests.RequestException as e:
            zeile = f"{datetime.now():%H:%M:%S}  FEHLER  {pfad}  {e}"
            ergebnisse.append(None)
        print(zeile, flush=True)

    print()
    if all(c == 200 for c in ergebnisse):
        print("ERGEBNIS: Langsam funktioniert es. Der Tageslauf mit längeren Pausen sollte durchkommen.")
    elif all(c == 429 for c in ergebnisse):
        print("ERGEBNIS: Porsche sperrt schon die erste Abfrage nach langer Pause – die Sperre hängt nicht "
              "an der Menge. Automatische Abfragen sind offenbar nicht erwünscht; offizieller Zugang nötig.")
    else:
        print("ERGEBNIS: gemischt – siehe Zeilen oben.")

    print()
    print("Browser-Helfer: 1 Seite im echten Browser (Chrome/Edge) ...", flush=True)
    from .suche.porsche import Gesperrt, items_und_seiten
    from .suche.porsche_browser import FinderBrowser
    url = f"{BASIS}/{SEITEN[1]}"
    try:
        with FinderBrowser() as b:
            html = b.hole(url)
        items, seiten = items_und_seiten(html)
        print(f"ERGEBNIS Browser ({b.kanal}): kommt durch – {len(items)} Fahrzeuge auf Seite 1 von {seiten}.")
    except Gesperrt as e:
        print(f"ERGEBNIS Browser: gesperrt – {e}")
    except Exception as e:  # noqa: BLE001
        print(f"ERGEBNIS Browser: Fehler – {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
