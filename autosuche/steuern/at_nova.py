"""Österreich – NoVA (Normverbrauchsabgabe) für PKW.

Offizieller Rechner: BMF NoVA-Rechner (siehe config/steuern.yaml).
Die MwSt. wird auch auf die NoVA erhoben:
    Brutto = (Netto + NoVA) * (1 + MwSt)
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
    netto_inkl_nova = brutto / (1 + mwst_prozent / 100)
    if elektro:
        return NovaErgebnis(netto_inkl_nova, 0.0, 0, 0.0, 0.0)

    s = nova_satz(co2, jahr, regeln)
    f = achtel_faktor(volle_jahre_seit_ez)
    malus = max(0, co2 - regeln["malus_grenze_g"]) * regeln["malus_je_g_eur"] * f
    abzug = regeln["abzugsposten_eur"] * f

    netto = (netto_inkl_nova - malus + abzug) / (1 + s / 100)
    nova = netto * s / 100 + malus - abzug
    if nova <= 0:
        return NovaErgebnis(netto_inkl_nova, 0.0, s, malus, abzug)
    return NovaErgebnis(round(netto, 2), round(nova, 2), s, round(malus, 2), round(abzug, 2))
