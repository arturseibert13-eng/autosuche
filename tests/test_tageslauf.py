"""Tests für Netz-Check, Sperr-Behandlung und Übernahme bei ausgefallenen Quellen."""
from datetime import date

import pytest
import requests

from autosuche.fahrzeug import Fahrzeug, SICHER, PRUEFEN
from autosuche.main import warte_auf_internet, verlauf_abgleichen, nicht_geprueft_uebernehmen
from autosuche.suche import porsche

HEUTE = date(2026, 12, 4)


def _fz(id_, land, markierung=SICHER, gesehen=date(2026, 12, 3)):
    return Fahrzeug(id=id_, land=land, link="x", variante=f"Macan {id_}", netto_eur=60000.0,
                    markierung=markierung, zuletzt_gesehen=gesehen, erstmals_gesehen=gesehen)


def test_internet_wartet_und_klappt_beim_dritten_versuch():
    aufrufe = []

    def holen(url, timeout):
        aufrufe.append(url)
        if len(aufrufe) < 3:
            raise requests.exceptions.ConnectionError("kein Netz")

    assert warte_auf_internet(versuche=5, pause=0, holen=holen, schlafen=lambda s: None)
    assert len(aufrufe) == 3


def test_internet_gibt_auf():
    def holen(url, timeout):
        raise requests.exceptions.ConnectionError("kein Netz")

    assert not warte_auf_internet(versuche=3, pause=0, holen=holen, schlafen=lambda s: None)


def test_ausgefallene_quelle_meldet_nicht_verkauft_und_uebernimmt():
    vortag = {"a": _fz("a", "FI"), "b": _fz("b", "DE")}
    weg = verlauf_abgleichen([], vortag, HEUTE, ausgefallen={"FI"})
    assert weg == ["Macan b (DE) nicht mehr verfügbar"]  # DE lief, Fahrzeug wirklich weg

    uebernommen = nicht_geprueft_uebernehmen(vortag, set(), {"FI"}, HEUTE)
    assert [f.id for f in uebernommen] == ["a"]
    assert uebernommen[0].markierung == PRUEFEN
    assert uebernommen[0].grund[-1] == "Quelle heute nicht abrufbar – Stand vom 03.12.2026"


def test_uebernahme_vermerk_nicht_doppelt_und_endet_nach_7_tagen():
    f = _fz("a", "FI")
    nicht_geprueft_uebernehmen({"a": f}, set(), {"FI"}, HEUTE)
    nicht_geprueft_uebernehmen({"a": f}, set(), {"FI"}, HEUTE)
    assert sum(g.startswith("Quelle heute nicht abrufbar") for g in f.grund) == 1

    alt = _fz("z", "FI", gesehen=date(2026, 11, 20))
    assert nicht_geprueft_uebernehmen({"z": alt}, set(), {"FI"}, HEUTE) == []


class _Antwort:
    def __init__(self, code, retry_after=None, text="<html></html>"):
        self.status_code = code
        self.headers = {"Retry-After": retry_after} if retry_after else {}
        self.text = text

    def raise_for_status(self):
        pass


class _Session:
    def __init__(self, antworten):
        self.antworten = list(antworten)

    def get(self, url, timeout):
        a = self.antworten.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


def test_429_mit_kurzer_pause_wird_einmal_wiederholt():
    pausen = []
    s = _Session([_Antwort(429, "10"), _Antwort(200, text="ok")])
    assert porsche._hole(s, "u", schlafen=pausen.append) == "ok"
    assert pausen == [11]


def test_429_mit_langer_pause_wird_nicht_wiederholt():
    s = _Session([_Antwort(429, "3600")])
    with pytest.raises(porsche.Gesperrt, match="3600 s Pause"):
        porsche._hole(s, "u", schlafen=lambda x: None)


def test_keine_verbindung_klarer_text():
    s = _Session([requests.exceptions.ConnectionError("Max retries exceeded")])
    with pytest.raises(porsche.KeineVerbindung, match="Internet am PC"):
        porsche._hole(s, "u")
