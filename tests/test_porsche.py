"""Tests für das Auslesen des Porsche Finders – nachgebaut nach dem echten Seitenaufbau (02.12.2026)."""
import json
from datetime import date
from pathlib import Path

import yaml

from autosuche.fahrzeug import NEU, GEBRAUCHT, SICHER, PRUEFEN, OFFEN
from autosuche.steuern.netto import berechne_netto
from autosuche.suche.porsche import items_und_seiten, fahrzeug_aus_item, mwst_status, _zahl

STEUERN = yaml.safe_load((Path(__file__).parent.parent / "config" / "steuern.yaml").read_text())
HEUTE = date(2026, 12, 2)

AT_GT3 = {
    "id": "95PPQ7", "listingUrlSlug": "porsche-911-gt3-mit-touringpaket-neu-95PPQ7",
    "meta": {
        "title": "911 GT3 mit Touring-Paket",
        "seller": {"name": "Porsche Zentrum Wien Liesing", "addressComponents": {"city": "Wien"}},
        "condition": "new", "priceCurrency": "EUR", "priceValue": 357474.39,
        "mileage": {"value": 0, "unitCode": "KMT"}, "vin": "WP0ZZZ998VS280264",
        "color": "Oakgrünmetallic Neo", "firstRegistration": "$undefined", "engineType": "PETROL",
        "drivetrain": "REAR_WHEEL_DRIVE", "co2Emissions": 312, "enginePower": 375,
    },
    "description": {
        "additionalPriceInformation": "inkl. NoVA und inkl. MwSt",
        "detailedBreakdown": {"categories": [{"key": "total-price", "items": [
            {"label": "Fahrzeuggrundpreis netto", "value": "€ 179.083,69"},
            {"label": "Preis für Sonderausstattungen netto", "value": "€ 31.443,38"},
            {"label": "Mehrwertsteuer (20 %)", "value": "€ 42.105,41"},
            {"label": "NoVA (44 %)", "value": "€ 92.631,91"},
            {"label": "NoVA Zuschlag", "value": "€ 12.210,00"},
        ]}]},
    },
}

DE_GEBRAUCHT = {
    "id": "ABC123", "listingUrlSlug": "porsche-911-turbo-cabriolet-ABC123",
    "meta": {"title": "911 Turbo Cabriolet", "seller": {"name": "Porsche Zentrum X"}, "condition": "preowned",
             "priceCurrency": "EUR", "priceValue": 179900, "mileage": {"value": 21475},
             "firstRegistration": "2026-03-18", "engineType": "PETROL", "co2Emissions": 275},
    "description": {"additionalPriceInformation": "inkl. MwSt. (nicht ausweisbar)"},
}


def html_wie_finder(items, total_pages=4):
    payload = ('f4:["$","$Lf6",null,{"marketplaceId":"at","languageTag":"de-AT",'
               f'"pages":{{"activePage":1,"totalPages":{total_pages}}},"items":' + json.dumps(items) + "}]\n")
    return ("<html><script>self.__next_f.push([1," + json.dumps(payload) + "])</script></html>")


def test_items_aus_html():
    items, seiten = items_und_seiten(html_wie_finder([AT_GT3, DE_GEBRAUCHT]))
    assert seiten == 4
    assert [i["id"] for i in items] == ["95PPQ7", "ABC123"]


def test_at_neuwagen_netto_aus_aufschluesselung_sicher():
    f = fahrzeug_aus_item(AT_GT3, "AT", "at/de-AT", "911")
    assert f.kategorie == NEU
    assert f.netto_im_inserat == 210_527.07
    assert abs(f.sondersteuer_im_inserat - 104_841.91) < 0.01
    berechne_netto(f, STEUERN, {"EUR": 1.0}, HEUTE)
    assert f.markierung == SICHER
    assert f.netto_eur == 210_527.07
    assert f.link.endswith("/at/de-AT/details/porsche-911-gt3-mit-touringpaket-neu-95PPQ7")


def test_at_ohne_aufschluesselung_wird_berechnet():
    item = json.loads(json.dumps(AT_GT3))
    item["description"].pop("detailedBreakdown")
    f = fahrzeug_aus_item(item, "AT", "at/de-AT", "911")
    berechne_netto(f, STEUERN, {"EUR": 1.0}, HEUTE)
    assert abs(f.netto_eur - 210_527.07) < 0.02
    assert f.markierung == SICHER


def test_de_differenzbesteuert():
    f = fahrzeug_aus_item(DE_GEBRAUCHT, "DE", "de/de-DE", "911")
    assert f.kategorie == GEBRAUCHT and f.mwst_status == "differenz"
    berechne_netto(f, STEUERN, {"EUR": 1.0}, HEUTE)
    assert f.markierung == PRUEFEN and f.netto_eur == 179_900


def test_nl_bpm_offen():
    item = json.loads(json.dumps(DE_GEBRAUCHT))
    item["meta"]["condition"] = "new"
    item["meta"]["firstRegistration"] = "$undefined"
    item["description"]["additionalPriceInformation"] = "BTW aftrekbaar"
    f = fahrzeug_aus_item(item, "NL", "nl/nl-NL", "911")
    assert f.mwst_status == "ausweisbar"
    berechne_netto(f, STEUERN, {"EUR": 1.0}, HEUTE)
    assert f.markierung == OFFEN


def test_ungepruefte_sondersteuer_ist_pruefen():
    item = json.loads(json.dumps(DE_GEBRAUCHT))
    item["description"]["additionalPriceInformation"] = "TVA déductible"
    f = fahrzeug_aus_item(item, "FR", "fr/fr-FR", "911")
    berechne_netto(f, STEUERN, {"EUR": 1.0}, HEUTE)
    assert f.markierung == PRUEFEN
    assert abs(f.netto_eur - 179_900 / 1.2) < 0.01


def test_hilfsfunktionen():
    assert _zahl("€ 179.083,69") == 179083.69
    assert _zahl("1 234 567 Ft") == 1234567
    assert mwst_status("inkl. MwSt. (ausweisbar)", "preowned") == "ausweisbar"
    assert mwst_status("inkl. MwSt.", "preowned") == "unbekannt"
    assert mwst_status("inkl. NoVA und inkl. MwSt", "new") == "ausweisbar"


def test_nl_nur_gebraucht_keine_neuwagen():
    from autosuche.suche.porsche import suche
    neu = json.loads(json.dumps(DE_GEBRAUCHT))
    neu.update(id="NEU001", listingUrlSlug="porsche-911-NEU001")
    neu["meta"].update(condition="new", firstRegistration="$undefined")
    tz = json.loads(json.dumps(DE_GEBRAUCHT))   # Tageszulassung: condition new, aber mit EZ
    tz.update(id="TZ0001", listingUrlSlug="porsche-911-TZ0001")
    tz["meta"]["condition"] = "new"
    html = html_wie_finder([neu, tz, DE_GEBRAUCHT], total_pages=1)
    auftrag = {"modelle": ["911"], "nur_gebraucht_laender": ["NL"]}
    nl = {f.id.split("-")[-1] for f in suche("NL", auftrag, hole_seite=lambda url: html)}
    de = {f.id.split("-")[-1] for f in suche("DE", auftrag, hole_seite=lambda url: html)}
    assert "NEU001" not in nl and {"TZ0001", "ABC123"} <= nl
    assert "NEU001" in de
