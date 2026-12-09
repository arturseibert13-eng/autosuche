# Autosuche – AS Automobile Selection

Tägliche Suche nach Porsche 911, Macan und Cayenne auf den offiziellen Porsche-Börsen in Europa, verglichen als Nettopreis in EUR (ohne MwSt. und ohne Sondersteuern wie NoVA oder Autovero). Der vollständige Auftrag steht in [CLAUDE.md](CLAUDE.md).

## Was du ändern kannst (ohne Programmierung)

- **`config/suchauftraege.yaml`**: Modelle, Länder, max. Alter und km, Anzahl der Top-Plätze, Empfänger.
- **`config/steuern.yaml`**: MwSt.-Sätze und Regeln für die Sondersteuern, jeweils mit Quelle.

## Ablauf

1. Jeden Tag um **6:00 Uhr Wiener Zeit** startet GitHub die Suche automatisch (ab 04.12.2026).
2. Die Nettopreise werden berechnet, jedes Fahrzeug bekommt eine Markierung: 🟢 sicher, 🟡 prüfen, 🔴 offen.
3. Die Excel-Datei wird im Ordner **`berichte/`** abgelegt (E-Mail-Versand vorerst aus, einschaltbar in `config/suchauftraege.yaml`).
4. Die Tagesdaten werden unter `daten/` gespeichert, damit neue Fahrzeuge und Preissenkungen erkannt werden.

## Von Hand starten

GitHub → Repository **autosuche** → **Actions** → **Autosuche täglich** → **Run workflow**.
Mit dem Häkchen „Probelauf mit erfundenen Beispieldaten“ wird nur getestet, ob Excel und E-Mail funktionieren.

## Stand

- [x] Steuerberechnung: DE, AT (NoVA, mit echtem Fall geprüft), NL (BPM offen), übrige Länder MwSt. + Hinweis „prüfen“
- [x] Excel-Bericht und E-Mail-Versand über Brevo
- [x] Zeitplan 6:00 Uhr
- [x] Porsche Finder angebunden (seit 09.12.2026: NL, LU, IT, SI, SK, CZ, PL, LT, LV, EE, DE; SE, FI, DK nicht im Finder)
- [x] Browser-Helfer: sperrt der Finder, werden die Seiten langsam in Chrome/Edge geöffnet; klappt auch das nicht, kommt eine GitHub-Meldung
- [x] Finnland: Porsche Center über Autotalli (Autovero exakt)
- [x] Ergebnis: Top 25 aus ganz Europa je Kategorie und Modell
- [ ] Schweden, Dänemark, weitere Sondersteuern
