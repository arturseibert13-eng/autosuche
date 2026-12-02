from datetime import date
from pathlib import Path

import yaml

from autosuche.fahrzeug import Fahrzeug, SICHER, PRUEFEN, OFFEN, NEU, GEBRAUCHT, passt_zum_suchauftrag
from autosuche.steuern.at_nova import nova_satz, nova_herausrechnen
from autosuche.steuern.netto import berechne_netto
from autosuche.steuern.waehrung import parse_ezb_xml

STEUERN = yaml.safe_load((Path(__file__).parent.parent / "config" / "steuern.yaml").read_text())
NOVA = STEUERN["laender"]["AT"]["nova"]
HEUTE = date(2026, 12, 2)
KURSE = {"EUR": 1.0, "SEK": 11.0}


def fz(**kw):
    basis = dict(id="x", land="DE", link="https://example.org", modell="911", zustand="Neuwagen", preis=119000.0)
    basis.update(kw)
    return Fahrzeug(**basis)


# --- NoVA ---

def test_nova_satz_2026():
    assert nova_satz(91, 2026, NOVA) == 0
    assert nova_satz(241, 2026, NOVA) == 30       # (241-91)/5 = 30
    assert nova_satz(900, 2026, NOVA) == 80       # Höchstsatz


def test_nova_echter_fall_porsche_finder_at():
    # Echtes Inserat Porsche Finder AT (02.12.2026), 911 GT3 Touring, CO2 312 g/km:
    # Netto 179.083,69 + 31.443,38 = 210.527,07; MwSt 42.105,41; NoVA 44 % 92.631,91; Zuschlag 12.210,00
    erg = nova_herausrechnen(357_474.39, 312, 2026, NOVA, 20)
    assert erg.satz_prozent == 44
    assert abs(erg.netto - 210_527.07) < 0.02
    assert abs(erg.nova - (92_631.91 + 12_210.00)) < 0.02


def test_nova_rueckrechnung_ist_konsistent():
    # Netto 100.000, CO2 241 g/km, 2026 -> Satz 30 %, Malus (241-155)*80 = 6.880; MwSt nur auf Netto
    netto = 100_000
    nova = netto * 0.30 + 6_880 - 350
    brutto = netto * 1.2 + nova
    erg = nova_herausrechnen(brutto, 241, 2026, NOVA, 20)
    assert abs(erg.netto - netto) < 0.01
    assert abs(erg.nova - nova) < 0.01


def test_nova_null_bei_niedrigem_co2():
    erg = nova_herausrechnen(60_000, 80, 2026, NOVA, 20)
    assert erg.nova == 0
    assert abs(erg.netto - 50_000) < 0.01


def test_nova_gebraucht_achtel():
    netto = 100_000
    nova = netto * 0.30 + 6_880 * 7 / 8 - 350 * 7 / 8
    brutto = netto * 1.2 + nova
    erg = nova_herausrechnen(brutto, 241, 2026, NOVA, 20, volle_jahre_seit_ez=1)
    assert abs(erg.netto - netto) < 0.01


# --- Netto und Markierung ---

def test_deutschland_neuwagen_sicher():
    f = berechne_netto(fz(preis=119_000.0), STEUERN, KURSE, HEUTE)
    assert f.markierung == SICHER
    assert f.netto_eur == 100_000.0
    assert f.kategorie == NEU


def test_schweden_waehrung():
    f = berechne_netto(fz(land="SE", preis=1_375_000.0, waehrung="SEK"), STEUERN, KURSE, HEUTE)
    assert f.markierung == SICHER
    assert f.netto_eur == 100_000.0   # 1.375.000 / 11 / 1,25


def test_oesterreich_ohne_co2_offen():
    f = berechne_netto(fz(land="AT"), STEUERN, KURSE, HEUTE)
    assert f.markierung == OFFEN
    assert f.netto_eur is None


def test_oesterreich_gebraucht_pruefen():
    f = berechne_netto(fz(land="AT", co2_wltp=241, zustand="Tageszulassung",
                          erstzulassung=date(2026, 6, 1), km=50), STEUERN, KURSE, HEUTE)
    assert f.kategorie == GEBRAUCHT
    assert f.markierung == PRUEFEN
    assert f.netto_eur is not None


def test_finnland_ohne_autovero_offen():
    f = berechne_netto(fz(land="FI"), STEUERN, KURSE, HEUTE)
    assert f.markierung == OFFEN


def test_finnland_mit_autovero():
    # Brutto = Netto*1,255 + Autovero
    f = berechne_netto(fz(land="FI", preis=100_000 * 1.255 + 30_000, sondersteuer_im_inserat=30_000.0),
                       STEUERN, KURSE, HEUTE)
    assert f.markierung == SICHER
    assert abs(f.netto_eur - 100_000) < 0.01


def test_differenzbesteuert_pruefen():
    f = berechne_netto(fz(mwst_status="differenz", zustand="Gebraucht", erstzulassung=date(2026, 3, 1)),
                       STEUERN, KURSE, HEUTE)
    assert f.markierung == PRUEFEN
    assert f.netto_eur == 119_000.0


# --- Filter und Kategorie ---

def test_filter_alter_und_km():
    auftrag = {"modelle": ["911", "Macan", "Cayenne"], "max_km": 30000, "max_alter_monate": 12}
    assert passt_zum_suchauftrag(fz(), auftrag, HEUTE)
    assert not passt_zum_suchauftrag(fz(km=31000, erstzulassung=date(2026, 5, 1)), auftrag, HEUTE)
    assert not passt_zum_suchauftrag(fz(erstzulassung=date(2025, 10, 1)), auftrag, HEUTE)
    assert not passt_zum_suchauftrag(fz(modell="Panamera"), auftrag, HEUTE)


def test_tageszulassung_ist_gebraucht():
    assert fz(zustand="Tageszulassung", erstzulassung=date(2026, 11, 1)).kategorie == GEBRAUCHT


def test_ezb_xml():
    xml = """<gesmes:Envelope xmlns:gesmes="http://www.gesmes.org/xml/2002-08-01"
    xmlns="http://www.ecb.int/vocabulary/2002-08-01/eurofxref"><Cube><Cube time="2026-12-02">
    <Cube currency="SEK" rate="11.1"/><Cube currency="DKK" rate="7.46"/></Cube></Cube></gesmes:Envelope>"""
    kurse, datum = parse_ezb_xml(xml)
    assert datum == "2026-12-02"
    assert kurse["SEK"] == 11.1 and kurse["EUR"] == 1.0
