"""Tests für Browser-Helfer, Umschalten bei Sperre und Benachrichtigung (09.12.2026)."""
import json

import pytest

from autosuche import benachrichtigung
from autosuche.suche import porsche
from autosuche.suche.porsche_browser import ist_sperrseite, FinderBrowser

AUFTRAG = {"modelle": ["911"], "finder_browser_helfer": True}


def _seite(items):
    payload = json.dumps({"totalPages": 1, "items": items}, separators=(",", ":"))
    return f'<script>self.__next_f.push([1,{json.dumps(payload)}])</script>'


ITEM = {"id": "X1", "meta": {"title": "911 Carrera", "condition": "new", "priceValue": 150000,
                             "priceCurrency": "EUR", "firstRegistration": "$undefined"}}


def test_sperrseite_erkannt_aber_datenseite_nicht():
    assert ist_sperrseite(200, _seite([ITEM])) is None
    assert ist_sperrseite(200, _seite([])) is None          # Land ohne Treffer ist keine Sperre
    assert "nicht umgangen" in ist_sperrseite(429, "<html>Vercel Security Checkpoint</html>")
    assert "security checkpoint" in ist_sperrseite(200, "<html>Vercel Security Checkpoint</html>")
    assert "captcha" in ist_sperrseite(200, "<div class=captcha></div>")
    assert "ohne Fahrzeugdaten" in ist_sperrseite(200, "<html>leer</html>")


def test_browser_oeffnet_nur_porsche_finder():
    with pytest.raises(ValueError):
        FinderBrowser().hole("https://www.mobile.de/")


class _Browser:
    kanal = "chrome"

    def __init__(self, gesperrt=()):
        self.gesperrt = set(gesperrt)
        self.urls = []
        self.zu = False

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.zu = True

    def hole(self, url):
        self.urls.append(url)
        land = [k for k, v in porsche.MAERKTE.items() if f"/{v}/" in url][0]
        if land in self.gesperrt:
            raise porsche.Gesperrt("Zugriff gesperrt (429) auch im Browser")
        return _seite([ITEM])


def _direkt_gesperrt_ab(land_ab):
    def direkt(land, auftrag):
        if land == land_ab or direkt.gesperrt:
            direkt.gesperrt = True
            raise porsche.Gesperrt("Zugriff gesperrt (429)")
        return []
    direkt.gesperrt = False
    return direkt


def test_bei_sperre_wird_auf_browser_umgeschaltet():
    b = _Browser()
    erg = porsche.alle_laender(["NL", "DE", "IT"], AUFTRAG, browser_starten=lambda: b,
                               schlafen=lambda s: None, direkt=_direkt_gesperrt_ab("DE"))
    assert erg["ausgefallen"] == set()
    assert {f.land for f in erg["treffer"]} == {"DE", "IT"}   # DE im Browser wiederholt
    assert any("Browser-Helfer" in z for _, z in erg["protokoll"])
    assert b.zu


def test_browser_auch_gesperrt_dann_aufhoeren_und_melden():
    b = _Browser(gesperrt={"NL", "DE"})
    erg = porsche.alle_laender(["NL", "DE", "IT", "PL"], AUFTRAG, browser_starten=lambda: b,
                               schlafen=lambda s: None, direkt=_direkt_gesperrt_ab("NL"))
    assert erg["gesperrt"] == ["NL", "DE", "IT", "PL"]
    assert erg["ausgefallen"] == {"NL", "DE", "IT", "PL"}
    assert not any("/it/" in u or "/pl/" in u for u in b.urls)   # nach 2 Sperren nicht weiter gefragt


def test_browser_startet_nicht():
    def kaputt():
        raise RuntimeError("weder Chrome noch Edge")
    erg = porsche.alle_laender(["NL", "DE"], AUFTRAG, browser_starten=kaputt,
                               schlafen=lambda s: None, direkt=_direkt_gesperrt_ab("NL"))
    assert erg["ausgefallen"] == {"NL", "DE"}
    assert any("startet nicht" in p for p in erg["probleme"])


def test_meldung_github_und_email(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    monkeypatch.setenv("GITHUB_REPOSITORY", "x/y")
    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    gesendet = []

    class _R:
        status_code = 201

        def json(self):
            return {"html_url": "https://github.com/x/y/issues/1"}

    monkeypatch.setattr(benachrichtigung.requests, "post", lambda url, **kw: gesendet.append((url, kw)) or _R())
    titel, text = benachrichtigung.text_finder_gesperrt(["NL", "DE"], ["NL: gesperrt"], "10.12.2026")
    ergebnis = benachrichtigung.melde(titel, text, {"empfaenger": "a@b", "absender": "c@d"})
    assert "NL, DE" in titel
    assert gesendet[0][0].endswith("/repos/x/y/issues")
    assert any("issues/1" in e for e in ergebnis)
    assert any("BREVO_API_KEY fehlt" in e for e in ergebnis)
