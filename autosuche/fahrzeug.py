"""Datenmodell für ein gefundenes Fahrzeug."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional

SICHER = "sicher"
PRUEFEN = "prüfen"
OFFEN = "offen"

NEU = "Neu"
GEBRAUCHT = "Gebraucht"


@dataclass
class Fahrzeug:
    # Herkunft
    id: str                      # eindeutige ID (z. B. Finder-ID oder FIN)
    land: str                    # ISO-Code, z. B. "DE"
    link: str
    haendler: str = ""
    ort: str = ""

    # Fahrzeug
    modell: str = ""             # "911", "Macan", "Cayenne"
    variante: str = ""           # z. B. "Carrera 4S Cabriolet"
    zustand: str = ""            # Neuwagen, Tageszulassung, Vorführwagen, Gebraucht
    erstzulassung: Optional[date] = None
    km: Optional[int] = None
    leistung_kw: Optional[int] = None
    antrieb: str = ""
    kraftstoff: str = ""         # Benzin, Hybrid, Elektro ...
    farbe_aussen: str = ""
    farbe_innen: str = ""
    ausstattung: str = ""
    co2_wltp: Optional[int] = None   # g/km kombiniert
    kennzeichen: str = ""
    verfuegbarkeit: str = ""

    # Preis laut Inserat
    preis: Optional[float] = None
    waehrung: str = "EUR"
    mwst_status: str = "ausweisbar"  # ausweisbar | differenz | unbekannt
    sondersteuer_im_inserat: Optional[float] = None  # in Inserats-Währung, falls genannt
    netto_im_inserat: Optional[float] = None         # Nettopreis laut Preisaufschlüsselung, falls genannt
    preis_hinweis: str = ""                          # z. B. "inkl. MwSt. (ausweisbar)"

    # Ergebnis der Netto-Rechnung
    kurs: Optional[float] = None
    mwst_satz: Optional[float] = None
    sondersteuer_eur: Optional[float] = None
    sondersteuer_art: str = ""
    netto_eur: Optional[float] = None
    markierung: str = OFFEN
    grund: list[str] = field(default_factory=list)
    rechenweg: str = ""

    # Verlauf
    erstmals_gesehen: Optional[date] = None
    zuletzt_gesehen: Optional[date] = None
    neu_seit_gestern: bool = False
    preis_gesenkt: bool = False

    @property
    def kategorie(self) -> str:
        """Neu = nur echte Neuwagen ohne Zulassung. Alles andere = Gebraucht."""
        if self.zustand == "Neuwagen" and self.erstzulassung is None:
            return NEU
        return GEBRAUCHT

    def als_dict(self) -> dict:
        d = asdict(self)
        d["kategorie"] = self.kategorie
        for k in ("erstzulassung", "erstmals_gesehen", "zuletzt_gesehen"):
            if d[k] is not None:
                d[k] = d[k].isoformat()
        return d

    @classmethod
    def aus_dict(cls, d: dict) -> "Fahrzeug":
        d = dict(d)
        d.pop("kategorie", None)
        for k in ("erstzulassung", "erstmals_gesehen", "zuletzt_gesehen"):
            if d.get(k):
                d[k] = date.fromisoformat(d[k])
        return cls(**d)


def alter_monate(ez: date, heute: date) -> int:
    return (heute.year - ez.year) * 12 + (heute.month - ez.month) - (1 if heute.day < ez.day else 0)


def passt_zum_suchauftrag(f: Fahrzeug, auftrag: dict, heute: date) -> bool:
    if f.modell not in [str(m) for m in auftrag["modelle"]]:
        return False
    if f.km is not None and f.km > auftrag["max_km"]:
        return False
    if f.erstzulassung is not None and alter_monate(f.erstzulassung, heute) > auftrag["max_alter_monate"]:
        return False
    return True
