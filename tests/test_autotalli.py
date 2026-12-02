"""Finnland über Autotalli – nachgebaut nach echtem Inserat (02.12.2026)."""
from datetime import date
from pathlib import Path

import yaml

from autosuche.fahrzeug import NEU, PRUEFEN
from autosuche.steuern.netto import berechne_netto
from autosuche.suche.autotalli_fi import fahrzeug_aus_detail

STEUERN = yaml.safe_load((Path(__file__).parent.parent / "config" / "steuern.yaml").read_text())

HTML_PORSCHE = ('{"organizationName":"Autocarrera Autotalot Oy","subOrganization":"K-Auto Espoo,Porsche Center Helsinki,'
                'Porsche Center Tampere","priceWithTaxes":132855.0,"priceWithoutTaxes":125312.0,'
                '"emissionsCO2":90,"productType":"Porsche Cayenne E-Hybrid","fuelType":"HYBRID_PLUGIN"}')
HTML_ANDERER = HTML_PORSCHE.replace("Porsche Center Helsinki,Porsche Center Tampere", "Autoliike X").replace(
    "Autocarrera Autotalot Oy", "Autoliike X Oy")


def test_porsche_center_autovero_aus_differenz():
    f = fahrzeug_aus_detail(HTML_PORSCHE, "/uusi-auto/243840/porsche/cayenne/e-hybrid")
    assert f.modell == "Cayenne" and f.kategorie == NEU and f.haendler == "Porsche Center Helsinki"
    assert f.sondersteuer_im_inserat == 7543.0
    berechne_netto(f, STEUERN, {"EUR": 1.0}, date(2026, 12, 2))
    assert abs(f.netto_eur - 125312 / 1.255) < 0.01
    assert f.markierung == PRUEFEN   # Verfügbarkeit unklar


def test_andere_haendler_werden_ignoriert():
    assert fahrzeug_aus_detail(HTML_ANDERER, "/uusi-auto/1/porsche/cayenne/x") is None
