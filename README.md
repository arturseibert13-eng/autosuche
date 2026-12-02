# Autosuche – AS Automobile Selection

Tägliche Suche nach Porsche 911, Macan und Cayenne auf den offiziellen Porsche-Börsen in Europa, verglichen als Nettopreis in EUR (ohne MwSt. und ohne Sondersteuern wie NoVA oder Autovero). Der vollständige Auftrag steht in [CLAUDE.md](CLAUDE.md).

## Was du ändern kannst (ohne Programmierung)

- **`config/suchauftraege.yaml`**: Modelle, Länder, max. Alter und km, Anzahl der Top-Plätze, Empfänger.
- **`config/steuern.yaml`**: MwSt.-Sätze und Regeln für die Sondersteuern, jeweils mit Quelle.

## Ablauf

1. Jeden Tag um **6:00 Uhr Wiener Zeit** startet GitHub die Suche automatisch (ab 04.12.2026).
2. Die Nettopreise werden berechnet, jedes Fahrzeug bekommt eine Markierung: 🟢 sicher, 🟡 prüfen, 🔴 offen.
3. Die Excel-Datei geht per E-Mail an office@automobile-selection.com und liegt zusätzlich 30 Tage als Download in GitHub unter **Actions**.
4. Die Tagesdaten werden unter `daten/` gespeichert, damit neue Fahrzeuge und Preissenkungen erkannt werden.

## Von Hand starten

GitHub → Repository **autosuche** → **Actions** → **Autosuche täglich** → **Run workflow**.
Mit dem Häkchen „Probelauf mit erfundenen Beispieldaten“ wird nur getestet, ob Excel und E-Mail funktionieren.

## Stand

- [x] Steuerberechnung DE, AT (NoVA), SE, FI (Autovero laut Inserat) mit Tests
- [x] Excel-Bericht und E-Mail-Versand über Brevo
- [x] Zeitplan 6:00 Uhr
- [ ] Porsche Finder anbinden (Schritt 2)
- [ ] weitere Länder und Sondersteuern (NL, DK, SI, …)
