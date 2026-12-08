"""Schweden über hedinautomotive.se – nachgebaut nach echten Fahrzeugseiten (08.12.2026)."""
import json
from datetime import date
from pathlib import Path

import yaml

from autosuche.fahrzeug import NEU, GEBRAUCHT, SICHER, PRUEFEN, passt_zum_suchauftrag
from autosuche.steuern.netto import berechne_netto
from autosuche.suche.hedin_se import adressen_aus_sitemap, fahrzeug_aus_detail

WURZEL = Path(__file__).parent.parent
STEUERN = yaml.safe_load((WURZEL / "config" / "steuern.yaml").read_text(encoding="utf-8"))
AUFTRAG = yaml.safe_load((WURZEL / "config" / "suchauftraege.yaml").read_text(encoding="utf-8"))
HEUTE = date(2026, 12, 8)
SEK = 11.0   # Testkurs: 1 EUR = 11 SEK

# Porsche 911 Turbo S, Porsche Center Göteborg (hedinautomotive.se/bilar/kop-bil/263982)
AUTO_911 = {
    "car_is_used": True, "car_is_sample": False, "car_emission_mixed_text": "261 g/km",
    "car_version": "Turbo S", "car_price": 3495000, "car_odometer": 3200, "car_odometer_unit": "KMT",
    "car_is_factory_vehicle": False, "car_fuel": "Hybrid", "car_model": "911", "car_id": "263982",
    "car_brand": "Porsche", "car_vat_eligible": True, "car_regno": "DCG03Z",
    "car_retail_price_exkl_vat": 2796000, "car_price_currency": "SEK", "car_condition": "Begagnad",
    "car_drive": "Fyrhjulsdrift", "car_chassino": "WP0ZZZ990TS259695", "car_color": "Röd",
    "car_power_text": "711 hk", "car_model_text": "Turbo S PTS GTS Red", "car_site_city": "Mölndal",
    "car_firstregistration": "2026-06-29T00:00:00+00:00",
}
# Porsche Macan GTS (Neuwagen), Porsche Center Umeå (hedinautomotive.se/bilar/kop-bil/250472)
AUTO_MACAN = {
    "car_is_used": False, "car_is_sample": False, "car_price": 1441100, "car_retail_price_exkl_vat": 1152880,
    "car_vat_eligible": True, "car_price_currency": "SEK", "car_brand": "Porsche", "car_model": "Macan",
    "car_id": "250472", "car_odometer": 0, "car_odometer_unit": "KMT", "car_fuel": "El",
    "car_emission_mixed_text": "0 g/km", "car_model_text": "GTS / Privatleasing från 14.300kr",
    "car_chassino": "3039CCAF-033A-44F1-80E2-1FD59081AE9A",
}
# Porsche 911 GT3 Touring, Porsche Center Umeå – moms nicht ausweisbar (VMB)
AUTO_VMB = {
    "car_is_used": True, "car_is_sample": False, "car_price": 2449995, "car_retail_price_exkl_vat": 0,
    "car_vat_eligible": False, "car_price_currency": "SEK", "car_brand": "Porsche", "car_model": "911",
    "car_id": "243410", "car_odometer": 2500, "car_odometer_unit": "KMT", "car_fuel": "Bensin",
    "car_model_text": "GT3 Touring / PDK / PPF-foliering / PCCB",
}


def seite(auto: dict, verkaeufer: str) -> str:
    nd = {"props": {"pageProps": {"componentProps": {"916252c3": {"car": auto}, "x": {"campaignCards": []}}}}}
    ld = {"@type": ["Product", "Car"], "offers": {"@type": "Offer", "price": auto["car_price"],
                                                 "seller": {"@type": "Organization", "name": verkaeufer}}}
    return (f'<html><head><script type="application/ld+json" data-next-head="">{json.dumps(ld)}</script></head>'
            f'<body><script id="__NEXT_DATA__" type="application/json">{json.dumps(nd)}</script></body></html>')


def test_gebrauchter_911_netto_laut_haendler():
    f = fahrzeug_aus_detail(seite(AUTO_911, "Porsche Center Göteborg"),
                            "https://hedinautomotive.se/bilar/kop-bil/263982/pc-uc-porsche-911-2026", "911")
    assert f.land == "SE" and f.haendler == "Porsche Center Göteborg"
    assert f.kategorie == GEBRAUCHT and f.erstzulassung == date(2026, 6, 29) and f.km == 3200
    assert f.variante == "911 Turbo S PTS GTS Red" and f.co2_wltp == 261 and f.ausstattung == "FIN WP0ZZZ990TS259695"
    assert passt_zum_suchauftrag(f, AUFTRAG, HEUTE)
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert f.markierung == SICHER
    assert abs(f.netto_eur - 2796000 / SEK) < 0.01          # = 3.495.000 / 1,25 / Kurs


def test_neuwagen_macan_leasingtext_weg():
    f = fahrzeug_aus_detail(seite(AUTO_MACAN, "Porsche Center Umeå"), "u", "Macan")
    assert f.kategorie == NEU and f.variante == "Macan GTS" and f.kraftstoff == "Elektro"
    assert f.ausstattung == ""                               # interne Nummer ist keine FIN
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert f.markierung == SICHER and abs(f.netto_eur - 1152880 / SEK) < 0.01


def test_vmb_wird_differenzbesteuert_markiert():
    f = fahrzeug_aus_detail(seite(AUTO_VMB, "Porsche Center Umeå"), "u", "911")
    assert f.mwst_status == "differenz" and f.netto_im_inserat is None and f.variante == "911 GT3 Touring"
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert f.markierung == PRUEFEN and "differenzbesteuert" in " ".join(f.grund)
    assert abs(f.netto_eur - 2449995 / SEK) < 0.01           # keine MwSt. abgezogen


def test_andere_hedin_haeuser_werden_ignoriert():
    assert fahrzeug_aus_detail(seite(AUTO_911, "Mercedes-Benz Göteborg"), "u", "911") is None


def test_unplausibles_netto_wird_nicht_uebernommen():
    auto = dict(AUTO_911, car_retail_price_exkl_vat=2000000)
    f = fahrzeug_aus_detail(seite(auto, "Porsche Center Göteborg"), "u", "911")
    assert f.netto_im_inserat is None
    berechne_netto(f, STEUERN, {"EUR": 1.0, "SEK": SEK}, HEUTE)
    assert abs(f.netto_eur - 3495000 / 1.25 / SEK) < 0.01


def test_sitemap_filter():
    xml = "".join(f"<url><loc>https://hedinautomotive.se/bilar/kop-bil/{u}</loc></url>" for u in [
        "263982/pc-uc-porsche-911-2026", "218266/pc-nc-porsche-macan-2026", "124912/pc-uc-porsche-911-2020",
        "264726/pc-uc-porsche-718-2025", "100038/pc-uc-ford-puma-2024", "264707/pc-nc-porsche-cayenne-2027"])
    adr = adressen_aus_sitemap(xml, {"911", "Macan", "Cayenne"}, HEUTE)
    assert [m for _, m in adr] == ["911", "Macan", "Cayenne"]   # 2020er-911, 718 und Ford fallen weg


def test_daenemark_ohne_betrag_offen():
    from autosuche.fahrzeug import Fahrzeug, OFFEN
    f = Fahrzeug(id="dk", land="DK", link="x", modell="Macan", zustand="Neuwagen", preis=899000, waehrung="DKK")
    berechne_netto(f, STEUERN, {"EUR": 1.0, "DKK": 7.46}, HEUTE)
    assert f.markierung == OFFEN and "Registreringsafgift" in f.grund[0]
