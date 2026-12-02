"""EZB-Referenzkurse (1 EUR = x Fremdwährung)."""
from __future__ import annotations

import xml.etree.ElementTree as ET

import requests

EZB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"


def lade_ezb_kurse(timeout: int = 20) -> tuple[dict[str, float], str]:
    """Gibt (Kurse, Datum) zurück. EUR ist immer 1.0."""
    antwort = requests.get(EZB_URL, timeout=timeout)
    antwort.raise_for_status()
    return parse_ezb_xml(antwort.text)


def parse_ezb_xml(text: str) -> tuple[dict[str, float], str]:
    root = ET.fromstring(text)
    kurse: dict[str, float] = {"EUR": 1.0}
    datum = ""
    for el in root.iter():
        if el.tag.endswith("Cube"):
            if "time" in el.attrib:
                datum = el.attrib["time"]
            if "currency" in el.attrib:
                kurse[el.attrib["currency"]] = float(el.attrib["rate"])
    return kurse, datum


def in_eur(betrag: float, waehrung: str, kurse: dict[str, float]) -> float | None:
    kurs = kurse.get(waehrung)
    if not kurs:
        return None
    return betrag / kurs
