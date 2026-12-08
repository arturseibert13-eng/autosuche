"""Nettopreis-Berechnung und Markierung (sicher / prüfen / offen).

Grundsatz aus CLAUDE.md: niemals raten. Lieber "prüfen" oder "offen" als ein
falscher Nettopreis ohne Warnung.
"""
from __future__ import annotations

from datetime import date

from ..fahrzeug import Fahrzeug, SICHER, PRUEFEN, OFFEN, GEBRAUCHT
from .at_nova import nova_herausrechnen
from .fi_autovero import autovero_herausrechnen


def _volle_jahre(ez: date | None, heute: date) -> int:
    if ez is None:
        return 0
    jahre = heute.year - ez.year
    if (heute.month, heute.day) < (ez.month, ez.day):
        jahre -= 1
    return max(0, jahre)


def _ist_elektro(f: Fahrzeug) -> bool:
    return f.kraftstoff.lower() in ("elektro", "electric", "ev", "bev")


def berechne_netto(f: Fahrzeug, steuern: dict, kurse: dict[str, float], heute: date) -> Fahrzeug:
    f.grund = []
    if "unklar" in (f.verfuegbarkeit or ""):
        f.grund.append("Verfügbarkeit prüfen (sofort lieferbar oder nur bestellbar)")
    f.netto_eur = None
    f.sondersteuer_eur = None
    land = steuern["laender"].get(f.land)

    if f.preis is None:
        return _offen(f, "kein Preis im Inserat")
    if land is None:
        return _offen(f, f"keine Steuerregeln für {f.land} hinterlegt")

    kurs = kurse.get(f.waehrung)
    if not kurs:
        return _offen(f, f"kein Wechselkurs für {f.waehrung}")
    f.kurs = kurs
    brutto_eur = f.preis / kurs
    mwst = float(land["mwst"])
    f.mwst_satz = mwst

    # --- MwSt.-Status ---
    mwst_abziehen = True
    if f.mwst_status == "differenz":
        mwst_abziehen = False
        f.grund.append("differenzbesteuert, keine MwSt. abgezogen")
    elif f.mwst_status != "ausweisbar":
        mwst_abziehen = False
        f.grund.append("MwSt.-Status unklar, keine MwSt. abgezogen")
    teiler = (1 + mwst / 100) if mwst_abziehen else 1.0

    art = land.get("sondersteuer", "keine")
    weg = [f"Preis {f.preis:,.0f} {f.waehrung}"]
    if f.waehrung != "EUR":
        weg.append(f"Kurs {kurs} → {brutto_eur:,.0f} EUR")

    # --- Nettopreis direkt aus der Preisaufschlüsselung des Händlers ---
    if f.netto_im_inserat is not None:
        f.netto_eur = round(f.netto_im_inserat / kurs, 2)
        if f.sondersteuer_im_inserat is not None:
            f.sondersteuer_eur = round(f.sondersteuer_im_inserat / kurs, 2)
            f.sondersteuer_art = f"{art.upper()} laut Inserat"
        f.rechenweg = "; ".join(weg + ["Netto laut Preisaufschlüsselung im Inserat"])
        if f.kategorie == GEBRAUCHT and f.sondersteuer_eur:
            f.grund.append("Gebraucht: Erstattung der Sondersteuer bei Export kann abweichen")
        f.markierung = PRUEFEN if f.grund else SICHER
        return f

    # --- Sondersteuer je Land ---
    if art == "keine":
        netto = brutto_eur / teiler

    elif art == "ungeprueft":
        netto = brutto_eur / teiler
        f.grund.append(f"Zulassungssteuer {land.get('name', f.land)} noch nicht geprüft")

    elif art in ("bpm", "registreringsafgift"):
        # Im Preis enthalten, keine MwSt. darauf. Nur herausrechenbar, wenn der Betrag genannt ist.
        name = "BPM" if art == "bpm" else "Registreringsafgift"
        if f.sondersteuer_im_inserat is not None:
            st_eur = f.sondersteuer_im_inserat / kurs
            netto = (brutto_eur - st_eur) / teiler
            f.sondersteuer_eur = round(st_eur, 2)
            f.sondersteuer_art = f"{name} laut Inserat"
            weg.append(f"{name} laut Inserat {st_eur:,.0f} EUR")
        else:
            return _offen(f, f"{name} im Preis enthalten, Betrag nicht genannt")

    elif art == "nova":
        if _ist_elektro(f):
            netto = brutto_eur / teiler
            f.sondersteuer_eur = 0.0
            f.sondersteuer_art = "NoVA 0 % (Elektro)"
        elif f.co2_wltp is None:
            return _offen(f, "CO₂-Wert fehlt, NoVA nicht berechenbar")
        else:
            jahr = f.erstzulassung.year if f.erstzulassung else heute.year
            erg = nova_herausrechnen(
                brutto_eur, f.co2_wltp, jahr, land["nova"],
                mwst if mwst_abziehen else 0.0,
                _volle_jahre(f.erstzulassung, heute),
            )
            netto = erg.netto
            f.sondersteuer_eur = erg.nova
            f.sondersteuer_art = f"NoVA {erg.satz_prozent} %"
            weg.append(f"NoVA {erg.satz_prozent} % (CO₂ {f.co2_wltp} g/km, Jahr {jahr}) = {erg.nova:,.0f} EUR, "
                       "MwSt. nur auf Netto")
            if f.kategorie == GEBRAUCHT:
                f.grund.append("Gebraucht: NoVA-Erstattung bei Export kann abweichen")

    elif art == "autovero":
        if f.sondersteuer_im_inserat is not None:
            av_eur = f.sondersteuer_im_inserat / kurs
            netto = autovero_herausrechnen(brutto_eur, av_eur, mwst if mwst_abziehen else 0.0)
            f.sondersteuer_eur = round(av_eur, 2)
            f.sondersteuer_art = "Autovero laut Inserat"
            weg.append(f"Autovero laut Inserat {av_eur:,.0f} EUR")
            if f.kategorie == GEBRAUCHT:
                f.grund.append("Gebraucht: Autovero-Erstattung bei Export ist geringer als die bezahlte Steuer")
        elif _ist_elektro(f):
            netto = brutto_eur / teiler
            f.sondersteuer_eur = 0.0
            f.sondersteuer_art = "Autovero vermutlich 0 % (Elektro)"
            f.grund.append("Elektro: Autovero mit 0 % angenommen, bitte bestätigen")
        else:
            return _offen(f, "Autovero nicht im Inserat genannt")

    else:
        return _offen(f, f"Sondersteuer '{art}' noch nicht umgesetzt")

    weg.append(f"MwSt. {mwst:g} % {'abgezogen' if mwst_abziehen else 'nicht abgezogen'}")
    f.netto_eur = round(netto, 2)
    f.rechenweg = "; ".join(weg)
    f.markierung = PRUEFEN if f.grund else SICHER
    return f


def _offen(f: Fahrzeug, grund: str) -> Fahrzeug:
    f.grund.append(grund)
    f.netto_eur = None
    f.markierung = OFFEN
    return f
