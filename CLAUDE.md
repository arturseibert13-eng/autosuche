# Autosuche – Projektauftrag

> Diese Datei ist der dauerhafte Auftrag für Claude in diesem Repository. Lies sie vor jeder Arbeit vollständig.
> Auftraggeber: Artur Seibert, **AS Automobile Selection** (Gmunden, Österreich), Fahrzeughandel und -vermittlung, Schwerpunkt B2B.
> Stand: 02.12.2026

---

## 1. Ziel

Baue und pflege eine automatische Suche, die **täglich** die **offiziellen Fahrzeugbörsen der Hersteller** in Europa durchsucht. Gefunden werden sollen die **europaweit günstigsten** passenden Fahrzeuge, verglichen als **Nettopreis in EUR**.

Zweck: Artur kauft Fahrzeuge für seine Kunden (Privat, Firmen, Händler) dort ein, wo sie netto am günstigsten sind. Entscheidend ist deshalb nicht der angezeigte Preis, sondern der **Preis ohne Mehrwertsteuer und ohne nationale Sondersteuern** (NoVA, BPM, Autovero usw.). NoVA, österreichische MwSt. sowie Transport und Überstellung rechnet Artur selbst dazu.

**Abgrenzung:** Gebrauchtwagenbörsen (mobile.de, AutoScout24 usw.) gehören **nicht** zu diesem Projekt, dafür gibt es Arturs Kaufgesuche-Werkzeug. Diese Suche nutzt ausschließlich die offiziellen Börsen der Hersteller.

---

## 2. Umfang: Start mit Porsche

**Marke:** nur **Porsche**, und zwar ausschließlich über die offiziellen Seiten der **Porsche AG** (Porsche Finder auf porsche.com bzw. finder.porsche.com der jeweiligen Länder, inkl. Porsche Approved). **Nicht** über Seiten der Porsche Holding.

**Modelle (alle Varianten, Karosserien und Antriebe):**
- **Porsche 911** (Carrera, Carrera T, S, 4S, GTS, Targa, Cabriolet, Turbo, GT-Modelle usw.)
- **Porsche Macan** (Verbrenner und Electric)
- **Porsche Cayenne** (inkl. Coupé, E-Hybrid und Electric)

**Fahrzeugalter und Laufleistung:**
- Neuwagen
- Tageszulassungen
- Vorführwagen
- Gebrauchte bis **12 Monate** ab Erstzulassung und bis **30.000 km**

Ältere Fahrzeuge oder Fahrzeuge mit mehr als 30.000 km werden nicht erfasst.

**Später, nicht jetzt:** Mercedes-Benz (G 63), BMW und weitere Marken. Erst nach ausdrücklicher Freigabe durch Artur.

Die Suchaufträge (Marke, Modelle, Alters- und km-Grenzen) stehen in `config/suchauftraege.yaml`, damit Artur sie ohne Programmierung ändern kann.

---

## 3. Länder

**Zu durchsuchen:**

| Region | Länder |
|---|---|
| DACH / Benelux | Deutschland, Österreich, Niederlande, Belgien, Luxemburg |
| West / Süd | Frankreich, Italien, Spanien, Portugal |
| Nord | Dänemark, Schweden, Finnland |
| Baltikum | Estland, Lettland, Litauen |
| Mittel-/Osteuropa | Polen, Tschechien, Slowakei, Ungarn, Slowenien, Kroatien, Rumänien, Bulgarien |

Für Porsche sind **Schweden und Finnland** besonders interessant. Sie dürfen bei Fehlern nie stillschweigend wegfallen.

**Stand 02.12.2026:** Schweden, Finnland und Dänemark sind **nicht im Porsche Finder**. Die offizielle Quelle dort ist noch zu klären (gehört sie zur Porsche AG?). Bis dahin erscheinen sie im Protokoll als „Quelle noch offen“.

**Nicht prüfen (ausdrückliche Vorgabe von Artur):**
Schweiz, Großbritannien, Irland, Türkei, Moldawien, Norwegen, Nordmazedonien, Bosnien und Herzegowina, Serbien, Albanien, Griechenland, Zypern, Malta.

Bietet Porsche in einem Land keine eigene Börse an, wird das im Protokoll vermerkt („keine offizielle Börse gefunden“).

---

## 4. Steuern: Netto-Rechnung (Kern des Projekts)

Jeder Treffer bekommt neben dem angezeigten Preis einen **Nettopreis in EUR**.

### 4.1 Währung
Täglicher EZB-Referenzkurs (`https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml`) für SEK, DKK, PLN, CZK, HUF, RON. Kurs und Datum im Ergebnis speichern. (Bulgarien hat seit 01.01.2026 den Euro.)

### 4.2 Mehrwertsteuer
- Neuwagen und Fahrzeuge vom Markenhändler sind in der Regel **regelbesteuert**, die MwSt. wird herausgerechnet.
- Ist ein Gebrauchter **differenzbesteuert** (Margenbesteuerung) oder ist der Status unklar, wird keine MwSt. abgezogen. Das Fahrzeug wird dann als **„prüfen“** markiert (siehe 4.5).
- Die Normalsätze stehen mit Stand-Datum in `config/steuern.yaml`, z. B. DE 19 %, AT 20 %, NL 21 %, BE 21 %, LU 17 %, FR 20 %, IT 22 %, ES 21 %, PT 23 %, DK 25 %, SE 25 %, FI 25,5 %, CZ 21 %, SK 23 %, HU 27 %, SI 22 %, HR 25 %, PL 23 %, RO 21 %, BG 20 %, EE 24 %, LV 21 %, LT 21 %. **Vor Gebrauch jeden Satz auf Aktualität prüfen.**

### 4.3 Sondersteuern: mit den offiziellen Rechnern bzw. Berechnungsregeln der Länder
Sondersteuern werden **nicht geschätzt**. Sie werden mit der offiziellen Berechnungsmethode des jeweiligen Landes ermittelt, und zwar mit genau den Daten, die dieser Rechner verlangt. Dabei immer beachten, ob die MwSt. auch auf die Sondersteuer erhoben wird.

| Land | Steuer | Offizielle Quelle / Rechner | Benötigte Daten |
|---|---|---|---|
| AT | **NoVA** (MwSt. wird **nicht** auf die NoVA erhoben; bestätigt durch die Preisaufschlüsselung im Porsche Finder AT, die Netto, MwSt., NoVA und NoVA-Zuschlag einzeln ausweist) | NoVA-Rechner des BMF (verlinkt auf bmf.gv.at → NoVA-Steuersatz; gesetzlich vorgesehener Rechner laut NoVA-Selbstberechnungsverordnung 2026) | CO₂ WLTP, Erstzulassung, Fahrzeugwert, Antriebsart |
| NL | **BPM** bzw. Rest-BPM (keine MwSt. darauf) | Belastingdienst: BPM-Tarife und Rückerstattung bei Export („teruggaaf bpm bij export“); Fahrzeugdaten über RDW Open Data per **Kennzeichen (kenteken)** | Kennzeichen, CO₂, Erstzulassung, Kraftstoff, km bzw. Abschreibung |
| FI | **Autovero** (keine MwSt. darauf) | Vero.fi: Autovero-Rechner (autoverolaskuri) und Regeln zur Rückerstattung bei Export (vientipalautus) | Preis, CO₂, Erstzulassung, Ausstattung, Fahrzeugdaten |
| DK | **Registreringsafgift** | Motorstyrelsen / Skattestyrelsen: Rückerstattung bei Export (eksportgodtgørelse), d. h. die Steuer, die bei Import desselben Fahrzeugs fällig wäre, abzüglich 15 %, mindestens 8.500 DKK | Fahrzeugwert, Erstzulassung, Zustand, Ausstattung |
| SI | **DMV** (Teil der MwSt.-Basis) | FURS: DMV-Kalkulator (fu.gov.si → Davek na motorna vozila) | Nettopreis, CO₂, Euro-Norm, Antrieb, Hubraum |
| BE, ES, PT, HR, PL, HU, EE, LV, LT, RO, BG u. a. | Zulassungs- bzw. Luxussteuer, falls vorhanden | Vor der Umsetzung je Land den offiziellen Rechner bzw. die Rechtsgrundlage suchen und klären, ob die Steuer im angezeigten Preis enthalten ist | je nach Land |

**Regeln dazu:**
1. Für jedes Land werden **URL des offiziellen Rechners**, Rechtsgrundlage, Formel und Stand-Datum in `config/steuern.yaml` dokumentiert.
2. Wo möglich, die offizielle Formel nachprogrammieren und mit Testfällen aus dem offiziellen Rechner absichern. Die offiziellen Rechner nicht automatisch mit Massenabfragen belasten.
3. Fehlen die benötigten Daten (z. B. kein NL-Kennzeichen, kein CO₂-Wert), wird die Sondersteuer **nicht geraten**. Das Fahrzeug bekommt den Status **„offen“** (siehe 4.5).
4. Bei Neuwagen (≤ 6 Monate oder ≤ 6.000 km) gilt: Sie werden bei Lieferung in ein anderes EU-Land immer im Bestimmungsland versteuert. Der Nettopreis ist die richtige Vergleichsbasis.
5. Bei Tageszulassungen, Vorführwagen und Gebrauchten ist die Sondersteuer im Herkunftsland eventuell schon bezahlt und nur teilweise oder gar nicht erstattbar. Das wird mit vermerkt.

### 4.4 Nachvollziehbarkeit
Jeder Nettowert speichert, wie er entstanden ist: angezeigter Preis, Währung und Kurs, MwSt.-Satz, MwSt.-Status, herausgerechnete Sondersteuer, verwendete Daten (CO₂, Kennzeichen, Erstzulassung), Quelle bzw. Rechner und Datum.

### 4.5 Sicherheit der Kalkulation: Markierung
Jedes Fahrzeug bekommt eine von drei Markierungen, gut sichtbar in allen Listen:

| Markierung | Bedeutung |
|---|---|
| 🟢 **sicher** | MwSt. ausgewiesen, Sondersteuer mit vollständigen Daten offiziell berechnet oder im Inserat genannt |
| 🟡 **prüfen** | Nettopreis berechnet, aber es gibt einen Zweifel. Der Grund steht in Klartext dabei, z. B. „MwSt.-Status unklar“, „CO₂-Wert aus Typdaten statt aus Inserat“, „Aktionspreis“, „Leistung weicht ab“, „Differenzbesteuerung möglich“ |
| 🔴 **offen** | Nettopreis nicht berechenbar (z. B. Sondersteuer ohne Kennzeichen nicht ermittelbar). Fahrzeug wird trotzdem aufgeführt, mit angezeigtem Preis und Grund |

Lieber einmal zu oft „prüfen“ als ein falscher Nettopreis ohne Warnung.

---

## 5. Was pro Fahrzeug erfasst wird

Modell (911 / Macan / Cayenne), Variante (z. B. Carrera 4S Cabriolet), Leistung (kW/PS), Antrieb, Kraftstoff bzw. Elektro, Farbe außen/innen, wichtige Sonderausstattung (soweit angezeigt), **Kategorie (Neu / Gebraucht)**, Zustand (Neuwagen, Tageszulassung, Vorführwagen, Gebraucht), Erstzulassung, km, Verfügbarkeit, Land, Händler (Porsche Zentrum), Ort, **angezeigter Preis + Währung**, MwSt.-Satz und -Status, herausgerechnete Sondersteuer, **Netto EUR**, **Markierung (sicher / prüfen / offen) + Grund**, CO₂ (WLTP), Kennzeichen (falls angezeigt), FIN bzw. Fahrzeug-ID, **direkter Link**, Datum erstmals gesehen, Datum zuletzt gesehen.

**Kategorie:**
- **Neu** = ausschließlich echte Neuwagen ohne Zulassung
- **Gebraucht** = Tageszulassungen, Vorführwagen und Gebrauchte bis 12 Monate / 30.000 km

---

## 6. Tägliches Ergebnis (Excel + E-Mail)

**Keine** Listen je Land und **keine** Listen je Variante (also keine eigene Liste für Carrera T, Carrera S, Carrera 4S usw.).

Stattdessen: **Top 20 der günstigsten Fahrzeuge aus ganz Europa**, sortiert nur nach Netto-EUR, getrennt nach **Kategorie** und **Modell**. Liegen z. B. die fünf günstigsten in Finnland, stehen auf Platz 1–5 diese fünf aus Finnland, auf Platz 6 das günstigste aus Deutschland usw.

**Aufbau der Excel-Datei (ein Blatt je Liste):**

| Blatt | Inhalt |
|---|---|
| Neu – 911 | Top 20, alle 911-Varianten gemeinsam |
| Neu – Macan | Top 20 |
| Neu – Cayenne | Top 20 |
| Gebraucht – 911 | Top 20 |
| Gebraucht – Macan | Top 20 |
| Gebraucht – Cayenne | Top 20 |
| Offen | alle Fahrzeuge mit Markierung 🔴, ohne Nettopreis, mit Grund |
| Alle Treffer | vollständige Liste mit allen Feldern aus Abschnitt 5, filterbar |
| Protokoll | durchsuchte Länder, Fehler und Sperren, verwendete Steuersätze, Wechselkurse, Rechner |

**Spalten in den Top-20-Blättern:** Platz, Netto €, Markierung + Grund, Variante, Land, Händler, Erstzulassung, km, Farbe, angezeigter Preis + Währung, herausgerechnete Sondersteuer, Link. Fahrzeuge mit 🟡 stehen im Ranking, die Markierung ist farbig hervorgehoben. Fahrzeuge mit 🔴 stehen nicht im Ranking, sondern im Blatt „Offen“.

Zusätzlich je Blatt kenntlich machen: **neu seit gestern** und **Preis gesenkt**.

**Versand:** täglich per E-Mail an **office@automobile-selection.com**, mit der Excel-Datei im Anhang und einer kurzen Zusammenfassung im Text (günstigstes Fahrzeug je Liste, Anzahl neuer Treffer, Anzahl „prüfen“ und „offen“, Probleme beim Abruf). Zugangsdaten für den Mailversand nur über GitHub Secrets.

---

## 7. Technik

- **Sprache:** Python 3.12. Je Marke ein Modul (zuerst `suche/porsche.py`) mit einheitlicher Schnittstelle. Steuerlogik getrennt in `steuern/`, je Land eine Datei.
- **Datenquelle:** die Suchseiten des Porsche Finders (`/<land>/<sprache>/search/<modell>?model=…&condition=…&page=…`), die die Fahrzeugdaten strukturiert im HTML mitliefern. Laut robots.txt sind `/api` sowie Filter wie Preis, km, Erstzulassung und Sortierung (`order`) gesperrt. Deshalb werden nur `model`, `condition` und `page` verwendet und Alter und km selbst gefiltert.
- **Zeitplan:** GitHub Actions, täglich um **6:00 Uhr Wiener Zeit** (Sommer-/Winterzeit beachten, GitHub rechnet in UTC), zusätzlich manuell startbar. Der tägliche Lauf ist ein reines Python-Programm und braucht kein Claude.
- **Daten:** Tagesergebnisse als JSON unter `daten/JJJJ-MM-TT/` im Repository, damit Verlauf und Preisänderungen nachvollziehbar sind.
- **Tests:** Steuerberechnung mit Unit-Tests absichern (je Land mindestens ein Fall, der mit dem offiziellen Rechner nachgeprüft wurde). Ein falscher Nettopreis ist schlimmer als ein fehlender.

## 8. Regeln für den Abruf

- Höflich abfragen: Pausen zwischen den Anfragen, keine Massenabfragen, ehrlicher User-Agent.
- **CAPTCHAs oder Bot-Sperren nie umgehen.** Seite überspringen und im Protokoll melden.
- Nutzungsbedingungen beachten. Wenn eine Seite automatische Abfragen ausdrücklich untersagt, Artur informieren, statt weiterzumachen.
- Fällt ein Land aus, läuft die Suche für die übrigen weiter, und der Fehler steht im Protokoll und in der E-Mail.

---

## 9. Arbeitsweise mit Artur

- Artur ist Fachmann für Fahrzeughandel, nicht für Programmierung. Erkläre Ergebnisse und Entscheidungen auf Deutsch, kurz und ohne Fachjargon.
- Erst einen kleinen funktionierenden Schritt liefern, dann erweitern. **Prototyp: Porsche 911, Macan, Cayenne in Deutschland, Österreich, Schweden und Finnland.** Danach die übrigen Länder.
- Bei steuerlichen Unklarheiten nachfragen statt annehmen.
- Änderungen über Pull Requests mit verständlicher Beschreibung. Kein direkter Push auf `main` ohne Freigabe.

---

## 10. Offene Punkte

- [ ] Sollen die Treffer zusätzlich in das bestehende Kaufgesuche-Werkzeug übernommen werden?

**Erledigt / entschieden (02.12.2026):** Start mit Porsche (911, Macan, Cayenne); G 63 und BMW vorerst nicht; Irland gestrichen; E-Mail office@automobile-selection.com; Versand täglich 6:00 Uhr; „Neu“ nur echte Neuwagen, Tageszulassungen zählen zu „Gebraucht“.
