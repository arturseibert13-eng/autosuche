"""Finnland – Autovero.

Die Autovero ist ein durchlaufender Posten, auf den keine MwSt. erhoben wird:
    Brutto = Netto * (1 + MwSt) + Autovero

Vorerst wird sie nur herausgerechnet, wenn der Betrag im Inserat steht.
Eine eigene Berechnung nach der offiziellen Formel kommt erst, wenn sie mit dem
Vero-Rechner (autoverolaskuri) an echten Fällen abgesichert ist.
"""
from __future__ import annotations


def autovero_herausrechnen(brutto: float, autovero: float, mwst_prozent: float) -> float:
    return (brutto - autovero) / (1 + mwst_prozent / 100)
