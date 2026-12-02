"""Österreich – NoVA (Normverbrauchsabgabe) für PKW.

Offizieller Rechner: BMF NoVA-Rechner (siehe config/steuern.yaml).
Die MwSt. wird NICHT auf die NoVA erhoben (seit 2016 nicht mehr Teil der
MwSt.-Bemessungsgrundlage). Bestätigt durch die Preisaufschlüsselung im
Porsche Finder AT (Netto + 20 % MwSt. auf Netto + NoVA + NoVA-Zuschlag):
    Brutto = Netto * (1 + MwSt) + NoVA
    NoVA   = Netto * Satz + Malus - Abzugsposten   (nie negativ)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class NovaErgebnis:
    netto: float          # Fahrzeugwert ohne MwSt. und ohne NoVA
    nova: float
    satz_prozent: int
    malus: float
    abzugsposten: float


def nova_satz(co2: int, jahr: int, regeln: dict) -> int:
    abzug_tab = {int(k): v for k, v in regeln["abzugsbetrag_g"].items()}
    if jahr not in abzug_tab:
        raise ValueError(f"Kein NoVA-Abzugsbetrag für {jahr} in config/steuern.yaml")
    roh = (co2 - abzug_tab[jahr]) / 5
    satz = int(roh + 0.5) if roh > 0 else 0  # kaufmännisch gerundet
    return min(satz, int(regeln["hoechstsatz_prozent"]))


def achtel_faktor(volle_jahre_seit_ez: int) -> float:
    """Malus und Abzugsposten werden je vollem Jahr seit EZ um ein Achtel reduziert."""
    return max(0.0, 1 - volle_jahre_seit_ez / 8)


def nova_herausrechnen(
    brutto: float,
    co2: int,
    jahr: int,
    regeln: dict,
    mwst_prozent: float,
    volle_jahre_seit_ez: int = 0,
    elektro: bool = False,
) -> NovaErgebnis:
    m = mwst_prozent / 100
    if elektro:
        return NovaErgebnis(round(brutto / (1 + m), 2), 0.0, 0, 0.0, 0.0)

    s = nova_satz(co2, jahr, regeln) / 100
    f = achtel_faktor(volle_jahre_seit_ez)
    malus = max(0, co2 - regeln["malus_grenze_g"]) * regeln["malus_je_g_eur"] * f
    abzug = regeln["abzugsposten_eur"] * f

    netto = (brutto - malus + abzug) / (1 + m + s)
    nova = netto * s + malus - abzug
    if nova <= 0:
        return NovaErgebnis(round(brutto / (1 + m), 2), 0.0, round(s * 100), round(malus, 2), round(abzug, 2))
    return NovaErgebnis(round(netto, 2), round(nova, 2), round(s * 100), round(malus, 2), round(abzug, 2))
