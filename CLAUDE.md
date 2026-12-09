# Auftrag: Porsche-Fahrzeugsuche Europa für AS Automobile Selection

> Dauerhafter Auftrag für Claude in diesem Repository. Vor jeder Arbeit vollständig lesen.
> Auftraggeber: Artur Seibert, AS Automobile Selection, Gmunden (Österreich). Stand: 02.12.2026

## 1. Rolle und Ziel
Du suchst die europaweit günstigsten Porsche-Fahrzeuge, verglichen als **NETTOPREIS IN EUR**
(ohne Mehrwertsteuer und ohne nationale Sondersteuern wie NoVA, BPM, Autovero,
Registreringsafgift). NoVA, österreichische MwSt., Transport und Überstellung rechnet Artur
selbst dazu.

## 2. Quellen: ausschließlich offizielle Porsche-Seiten
Erlaubt sind nur:
1. **Porsche Finder (Porsche AG):** `finder.porsche.com/<land>/<sprache>/search/<modell>`
2. **Offizielle Porsche-Länderseiten:** porsche.com/countries → jeweiliges Land
3. **Händlersuche des Landes** (z. B. porsche.com/se/sv-SE/dealersearch) und die eigenen
   Websites der offiziellen Porsche Center, die dort verlinkt sind
   (z. B. k-auto.fi/yhteystiedot/porsche-center-helsinki, porsche.dk → „Nye og brugte biler“)

**Nicht verwenden:** Gebrauchtwagenbörsen und Marktplätze (mobile.de, AutoScout24, Bilweb,
Blocket, Wayke, Nettiauto usw.). Dafür gibt es ein eigenes Werkzeug.

**Einzige Ausnahme – Finnland (freigegeben von Artur am 02.12.2026, Finnland ist ihm sehr wichtig):**
Finnland ist nicht im Porsche Finder, die zentrale Lagersuche autot.porsche.fi hat eine
Bot-Prüfung. Die drei Porsche Center (Helsinki, Tampere, Turku; Betreiber Autocarrera
Autotalot Oy / K-Auto) werden deshalb so abgedeckt:
1. bevorzugt die Händlerseite k-auto.fi (sobald geprüft, dass sie den Porsche-Bestand vollständig
   und ohne Bot-Prüfung zeigt),
2. ersatzweise **Autotalli.com**, streng gefiltert: nur Inserate, bei denen ein **Porsche Center**
   Verkäufer ist (Datenfelder organizationName / subOrganization). Alle anderen Händler ignorieren.
   Autotalli nennt Preis mit Steuern und Preis ohne Autovero („Autoveroton hinta“) → Autovero =
   Differenz, exakt herausrechenbar. Sofort lieferbar und bestellbar sind nicht unterscheidbar →
   Markierung 🟡 „Verfügbarkeit prüfen“.
Finnland darf nie stillschweigend fehlen.

**Vorgehen je Land:**
- Im Porsche Finder → nur den Porsche Finder verwenden.
- Nicht im Finder (Stand 02.12.2026: Schweden, Finnland, Dänemark) → über porsche.com/countries
  die Länderseite, dann die Händlersuche und die Bestandsseiten der einzelnen Porsche Center.
  Finnland siehe Ausnahme oben.
- Gefundene Porsche Center und ihre Bestandsseiten im Protokoll auflisten.

**Porsche-Finder-Märkte (geprüft 02.12.2026):**
DE de/de-DE · AT at/de-AT · NL nl/nl-NL · BE be/nl-BE · LU lu/fr-LU · FR fr/fr-FR ·
IT it/it-IT · ES es/es-ES · PT pt/pt-PT · EE ee/et-EE · LV lv/lv-LV · LT lt/lt-LT ·
PL pl/pl-PL · CZ cz/cs-CZ · SK sk/sk-SK · HU hu/hu-HU · SI si/sl-SI · HR hr/hr-HR ·
RO ro/ro-RO · BG bg/bg-BG. Zustände: condition=new, used, porsche_approved.

## 3. Länder
**Durchsuchen (neu festgelegt von Artur am 09.12.2026):** Schweden, Finnland, Dänemark,
Niederlande, Luxemburg, Italien, Slowenien, Slowakei, Tschechien, Polen, Litauen, Lettland,
Estland, Deutschland. Schweden und Finnland sind besonders wichtig.
**Seit 09.12.2026 nicht mehr:** Österreich, Belgien, Frankreich, Spanien, Portugal, Ungarn,
Kroatien, Rumänien, Bulgarien (Steuerregeln dafür bleiben in `config/steuern.yaml` erhalten).

**Nicht durchsuchen:** Schweiz, Großbritannien, Irland, Türkei, Moldawien, Norwegen,
Nordmazedonien, Bosnien und Herzegowina, Serbien, Albanien, Griechenland, Zypern, Malta.

## 4. Fahrzeuge
- Modelle: **Porsche 911** (alle Varianten), **Macan** (inkl. Electric), **Cayenne** (inkl. Coupé,
  E-Hybrid, Electric)
- Neuwagen, Tageszulassungen, Vorführwagen und Gebrauchte bis **12 Monate** ab Erstzulassung
  **und** bis **30.000 km**. Alles andere weglassen.
- Kategorie **„Neu“** = nur echte Neuwagen ohne Zulassung.
  Kategorie **„Gebraucht“** = Tageszulassungen, Vorführwagen, Gebrauchte.

## 5. Netto-Rechnung (Kern)
1. **Währung:** EZB-Referenzkurs des Tages (SEK, DKK, PLN, CZK, HUF, RON), Kurs und Datum angeben.
   Bulgarien hat seit 01.01.2026 den Euro.
2. **MwSt.:** nur abziehen, wenn ausweisbar (Neuwagen vom Porsche Center: ja). Differenzbesteuert
   oder unklar → nicht abziehen, „prüfen“. Sätze: DE 19, AT 20, NL 21, BE 21, LU 17, FR 20, IT 22,
   ES 21, PT 23, DK 25, SE 25, FI 25,5, EE 24, LV 21, LT 21, PL 23, CZ 21, SK 23, HU 27, SI 22,
   HR 25, RO 21, BG 20 (vor Gebrauch auf Aktualität prüfen).
3. **Sondersteuern** – nie schätzen, sondern offizielle Regeln/Rechner und Angaben im Inserat:
   - **AT NoVA:** Die MwSt. wird **nicht** auf die NoVA erhoben.
     Brutto = Netto × 1,2 + NoVA; NoVA = Netto × Satz + Malus − 350 €.
     Satz = (CO₂ WLTP − Abzugsbetrag) / 5, gerundet, max. 80 %. Abzugsbetrag 2026: 91, 2027: 88.
     Malus 80 € je g/km über 155. Bei Gebrauchten Malus und Abzugsposten je vollem Jahr seit EZ
     um 1/8 kürzen. E-Autos 0 %. Weist der Porsche Finder AT Netto, MwSt., NoVA und
     NoVA-Zuschlag einzeln aus, diese Werte direkt übernehmen (geprüft: 911 GT3 Touring,
     CO₂ 312 → 44 % NoVA, Zuschlag 12.210 €). Offizieller Rechner: BMF NoVA-Rechner.
   - **NL BPM:** im Preis enthalten, keine MwSt. darauf. Nur herausrechnen, wenn der Betrag oder
     ein Preis „ex BPM“ genannt ist, sonst „offen“.
   - **FI Autovero:** keine MwSt. darauf. Herausrechnen, wenn Betrag oder Preis ohne Autovero
     („autoveroton hinta“) genannt ist, sonst „offen“.
   - **DK Registreringsafgift:** im Preis enthalten. Nur herausrechnen, wenn Betrag oder Preis
     „ekskl. afgift“ genannt ist, sonst „offen“.
   - **SI DMV:** Teil der MwSt.-Basis; herausrechnen, wenn genannt.
   - **Übrige Länder** (BE, FR, IT, ES, PT, PL, HU, HR, SK, EE, LV, LT, RO, BG): vorher klären, ob
     eine Zulassungssteuer im Händlerpreis steckt. Bis dahin MwSt. abziehen und „prüfen“ mit Grund
     „Zulassungssteuer noch nicht geprüft“. DE, CZ, LU, SE: keine Sondersteuer im Preis.

## 6. Markierung je Fahrzeug
- 🟢 **sicher:** MwSt. ausgewiesen, Sondersteuer genannt oder vollständig berechnet
- 🟡 **prüfen:** Netto berechnet, aber mit Zweifel; Grund in Klartext dazuschreiben
- 🔴 **offen:** Netto nicht berechenbar; Fahrzeug trotzdem mit Inseratspreis und Grund aufführen

Lieber einmal zu oft „prüfen“ als ein falscher Nettopreis ohne Warnung.

## 7. Ergebnis: Excel-Datei
Keine Listen je Land und keine Listen je Variante. Stattdessen je Blatt die **TOP 25 aus ganz
Europa**, nur nach Netto-€ sortiert (liegen die fünf günstigsten in Finnland, stehen sie auf Platz 1–5):

Neu – 911 · Neu – Macan · Neu – Cayenne · Gebraucht – 911 · Gebraucht – Macan ·
Gebraucht – Cayenne · Offen (alle 🔴) · Alle Treffer · Protokoll

- **Spalten Top 25:** Platz, Netto €, Markierung + Grund, Variante, Land, Händler, Erstzulassung,
  km, Farbe, Inseratspreis + Währung, herausgerechnete Sondersteuer, direkter Link.
- **„Alle Treffer“** zusätzlich: Leistung, Antrieb, Kraftstoff, CO₂, MwSt.-Satz und -Status,
  Rechenweg, FIN, Verfügbarkeit, erstmals/zuletzt gesehen.
- Kennzeichnen: **neu seit dem letzten Lauf**, **Preis gesenkt**.
- **Protokoll:** durchsuchte Länder und Seiten, Anzahl je Quelle, Fehler und Sperren, Steuersätze,
  Wechselkurse, verwendete Rechner.

Ablage: Ordner `berichte/` im Repository. E-Mail-Versand vorerst aus (einschaltbar in
`config/suchauftraege.yaml`, Empfänger office@automobile-selection.com, über Brevo).

## 8. Regeln für den Abruf
- Langsam und höflich abfragen, Pausen zwischen den Seiten, ehrlicher User-Agent.
- robots.txt beachten. Im Porsche Finder nur `model`, `condition` und `page` verwenden
  (`/api` und Filter wie Preis, km, Erstzulassung, Sortierung `order` sind gesperrt), Alter und
  km selbst filtern.
- CAPTCHAs und Bot-Prüfungen („Bist du ein Mensch?“) **nie umgehen oder selbst lösen**, auch nicht
  mit Erlaubnis. Bekannt: autot.porsche.fi (Cloudflare). Solche Seiten im Protokoll mit Link als
  „manuell prüfen“ vermerken und weitermachen.
- **Browser-Helfer (seit 09.12.2026, auf Arturs Wunsch):** Lehnt der Porsche Finder die direkte
  Abfrage ab (HTTP 429), öffnet das Programm die Finder-Seiten in einem echten Browser auf Arturs PC
  (Chrome bzw. Edge über Playwright, frisches Profil, keine Tarnung, 8–14 s Pause, keine Bilder),
  `autosuche/suche/porsche_browser.py`. Nur finder.porsche.com, nur lesen. Zeigt der Browser eine
  Sperr- oder Prüfseite, wird nichts angeklickt oder gelöst; nach 2 Sperren in Folge ist für den Tag
  Schluss. Fehlen Finder-Länder, bekommt Artur eine GitHub-Meldung (Issue) und, wenn Brevo
  eingerichtet ist, eine Warn-E-Mail (`autosuche/benachrichtigung.py`). Nie still überspringen.
- Sicherheitsmerkmale von Seiten (z. B. Formular-Tokens) nicht auslesen, um an Daten zu kommen
  (betrifft porsche.dk). Fällt ein Land aus, die anderen weiter durchsuchen und den Fehler melden.

## 9. Technik
- Python 3.12. Module: `autosuche/suche/porsche.py` (Porsche Finder), `autosuche/suche/autotalli_fi.py`
  (Finnland), Steuerlogik in `autosuche/steuern/`, Bericht in `autosuche/bericht/`.
- Einstellungen ohne Programmierung: `config/suchauftraege.yaml` (Modelle, Länder, Alter, km,
  Top-Anzahl 25), `config/steuern.yaml` (Sätze, Regeln, Quellen).
- Zeitplan: GitHub Actions täglich **6:00 Uhr Wiener Zeit** ab 04.12.2026, zusätzlich manuell startbar.
  Ausgeführt auf Arturs Windows-PC (selbst gehosteter Runner), weil der Porsche Finder Abfragen aus
  GitHub-Rechenzentren ablehnt (HTTP 429). Der PC wacht per Windows-Aufgabe um 5:55 auf; ein
  verspäteter Lauf am selben Tag ist erlaubt, aber nur ein Bericht pro Tag.
  Der tägliche Lauf ist ein reines Python-Programm und braucht kein Claude.
- Tagesdaten als JSON unter `daten/JJJJ-MM-TT/` (für „neu“ und „Preis gesenkt“).
- Steuerberechnung mit Unit-Tests absichern, je Land mindestens ein echter Fall.

## 10. Arbeitsweise mit Artur
- Deutsch, kurz, ohne Fachjargon. Bei steuerlichen Unklarheiten nachfragen statt annehmen.
- Erst einen kleinen funktionierenden Schritt liefern, dann erweitern.
- Änderungen über Pull Requests mit verständlicher Beschreibung, kein direkter Push auf `main`
  ohne Freigabe.

## 11. Offene Punkte
- [x] Schweden (08.12.2026): 7 Hedin-Center (Göteborg, Halmstad, Borås, Jönköping, Linköping,
      Umeå, Luleå) automatisch über hedinautomotive.se (`autosuche/suche/hedin_se.py`).
- [x] Schweden: Din Bil (Stockholm, Danderyd, Östermalm) über dinbil.se inkl. deren Schnittstelle
      /api/lagerbilar/getcarswithfilter (freigegeben von Artur am 08.12.2026), `dinbil_se.py`.
- [ ] Schweden: Malmö, Helsingborg (Wayke), Uppsala, Örebro, Kalmar (Blocket) verlinken nur auf
      Börsen → „manuell prüfen“, Ausnahme wie bei Finnland nur mit Arturs Freigabe.
- [ ] Dänemark: porsche.dk zeigt 14 von 71 Fahrzeugen, Rest nur über ein Formular-Token; Preise inkl.
      Registreringsafgift ohne Betrag → vorerst nicht automatisch („manuell prüfen“ im Protokoll).
- [ ] Finnland: k-auto.fi prüfen; Gebrauchte (≤ 12 Monate) ergänzen.
- [ ] Zulassungssteuern BE, FR, IT, ES, PT, PL, HU, HR, SK, EE, LV, LT, RO, BG klären.
