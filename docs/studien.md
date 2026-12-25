# Studien: Steinmühle, Liebigstraße, Methodenfall

Stand 15.11.2026 (Studie A neu gefasst), Version 0.9.23. Konzept für drei Studien: welche Läufe, welche Szenarien, wie verglichen
wird, mit den Aufrufen. Die Variantennamen sind Vorschläge; die Szenarien legt der Projektleiter in der
Weboberfläche an (Standort wählen, Reiter „Szenario“, „Anlegen“) und trägt die Namen dann in `varianten` der
jeweiligen `projekt.json` ein. Ausnahme: Die Szenarien des Demonstrationsfalls (Studie C) legt ein Skript an.
Publikationsweg: Publikationsstrategie (internes Archiv). Grundlagen: [Ablage](ablage.md), [Anleitung](web/de/anleitung.md),
[Burntest](palm/burntest.md), Publikationsstrategie in `docs/protokoll-publikationspotenzial-lehrerfortbildung.md`
und `docs/recherche-anwendungsluecke-mikroklimasimulation.md` (beide Arbeitsstand 14.11.2026, nicht versioniert).

## 1. Gemeinsame Bausteine

**Klimabedingungen** (gleich in beiden Projekten, damit Standorte vergleichbar sind):

| Name | Art | Inhalt | Zweck |
| --- | --- | --- | --- |
| `heiss37_r000` … `heiss37_r315` | ideal | heißer Strahlungstag, Tmax 37 °C (16 Uhr), Tmin 21 °C, rH 43–75 %, Wind 2 m/s in 10 m, wolkenlos; Anströmung in 45°-Schritten | Richtungsabhängigkeit, Hotspots, Robustheit der Rangfolge; entspricht den ENVI-met-Idealläufen (Simple Forcing, 45°) |
| `messung_20260627` | messung | gemessener 27.06.2026, Station Steinmühle (`klima/antrieb_2026-06.json`) | realer Tag, Abgleich mit Beobachtung und ENVI-met Full Forcing |
| `try2015_hitze`, `try2015_spitze`, `try2045_hitze` (Fenster) und die TRY-Gesamtreihen | messung | Testreferenzjahr 2015 bzw. 2045, extremer Sommer, je Zelle (`reihe_bauen.py`; Kalender in der Oberfläche) | Gegenwart gegen Zukunft. Rechenbar seit 0.9.18 bzw. 0.9.20 ([Antrieb, 4.2 und 4.10](palm/antrieb-wege.md#42-testreferenzjahr)) |


Die Idealprofile legt `meteo_richtungen.py` an; Werte außer Tmax und Wind sind die des heißen Tags
(`core/klimacheck_core/antrieb.py`). Tmax 37 °C und 2 m/s sind Festlegungen des Projektleiters (14.11.2026).

**Rechnungen** (`site/gemeinsam/rechenprofile.json`): `oberflaeche_standard` (Minuten je Lauf, für das
Screening über alle Richtungen), `les_standard` (Stunden bis Tage je Lauf, Puffer-Faktor 2, Fenster bis Sonnenuntergang bei
1,5° Sonnenhöhe, seit 21.12.2026 nach DECISIONS S0-9, vorher 30°; Beginn seit 22.12.2026 um 0 Uhr Ortszeit; für die Hauptaussagen). Die Rauschprofile `les_rauschen_e1/e2` entfallen: Rauschen in die Ensemble-Rezeptserie verschoben (Projektleiter 22.12.2026, [STATE.md](../STATE.md), Ensemble-Werkzeug).

**Rechenaufwand, grob:** Oberflächenmodus etwa 10 min je Lauf. LES Steinmühle (184 × 216 × 80 Punkte,
Puffer 2, 8 Prozesse) für 9–18 Uhr: ein bis zwei Tage je Lauf; die genaue Rate liefert der laufende Fall
`kc_steinmuehle_ist_1`. Deshalb rechnet die LES nur ausgewählte Richtungen.

**Vergleichsregeln für alle Studien:**

1. Maßnahmenwirkung nur als Variante − Basis bei gleicher Klimabedingung und gleicher Rechnung (Reiter
   „Maßnahmen vergleichen“, Export `site/projekt.sh <projekt> export`).
2. Unterschiede zwischen Rechnungen (LES gegen Oberflächenmodus), Richtungen oder Klimabedingungen im Reiter
   „Simulationen vergleichen“; das ist eine eigene Frage, keine Maßnahmenwirkung.
3. Kenngrößen: T_mrt und UTCI (30-min-Mittel), Oberflächentemperatur, Lufttemperatur 2 m; je Nutzungsfläche
   (Fläche im Tagesgang, z. B. Pausenhof, Sportfeld, Gehweg) Mittel 10–17 Uhr und Maximum, Anteil UTCI ≥ 32 °C
   (starke Wärmebelastung); Energiebilanz und Bodentemperatur nach Tiefe zur Erklärung.
4. LES-Unterschiede gelten erst oberhalb der Rauschschwelle (Studie C, F4); vorher nur als Tendenz berichten.
   Die Läufe für die Schwelle kommen aus der Ensemble-Rezeptserie, nicht mehr aus eigenen Rechenprofilen
   (Rauschen in die Ensemble-Rezeptserie verschoben (Projektleiter 22.12.2026, [STATE.md](../STATE.md), Ensemble-Werkzeug)).
5. Oberflächenmodus nur relativ (Luft und Wind vorgegeben): Rangfolge und Muster, keine absoluten UTCI-Werte.

## 2. Studie A: Steinmühle, Jugend forscht – wann reicht welches Modell?

Neu gefasst 15.11.2026 nach Diskussion mit dem Projektleiter; die Fassung vom 14.11. (Hotspots und
Maßnahmen-Screening) steht im git-Verlauf. Gemeinsame Werkzeuge:
[Auswertung](auswertung-konzept.md). Stoßrichtung anders als das Paper (internes Archiv): hier ist die
Frage selbst das Ergebnis.

**Frage (Jugend-forscht-Projekt):** Unter welchen Bedingungen reicht ein schnelles Modell (Strahlung und Oberfläche) für eine
Planungsaussage, und wann braucht es die LES? Bedingungen sind Datengrundlage, Wetterlage und Maßstab der
Aussage.

**Faktoren:**

| Faktor | Stufen |
| --- | --- |
| Datenstufe | D1 `opendata_steinmuehle` (offene Daten, automatisiert); D2 `steinmuehle` (ENVI-met-Modell des Jugend-forscht-Projekts, Handarbeit, Herkunftslücke dokumentiert) |
| Modellstufe | M1 Oberflächenmodus (Strahlung, Oberflächenenergiebilanz, T_mrt; Luft und Wind vorgegeben); M2 LES. ENVI-met (RANS) rechnet das Jugend-forscht-Projekt selbst als externe Referenz |
| Lage | L1 Schwachwind-Hitze, feucht; L2 häufigste Anströmung bei Hitze. Beide aus dem Projektschritt `wind`; bis dahin Platzhalter `heiss37_still` und `heiss37_r180` |
| Maßnahme | drei Bäume im Innenhof, gleiche Lage und Maße in D1 und D2 (einmal als Koordinaten festgelegt); Innenbereich und Maßnahmengebiet markiert im Szenario `core` ([Auswertung, Zonen](auswertung-konzept.md#3-zonen)) |
| Maßstab | Bank (Messfläche), Innenhof (Zone), Hof (gesamt) |

**Kriterium, vorab festgelegt** (je Maßstab und Größe T_mrt, Oberflächentemperatur, UTCI): Das schnelle Modell
reicht, wenn (1) das Vorzeichen von Bäume − ist mit der LES übereinstimmt, (2) die Rangfolge übereinstimmt,
sobald mehrere Varianten verglichen werden, und (3) |Δ_M1 − Δ_M2| unter der Rauschschwelle der LES liegt.
Erwartung, nicht Ergebnis: bei T_mrt eher ja, bei UTCI und Luft eher nein, bei L1 deutlicher als bei L2.

**Läufe:** 2 Datenstufen × 2 Lagen × (ist, Bäume) × 2 Modellstufen = 16, davon 8 LES. Dazu je Datenstufe ein
Rauschpaar (D1 aus dem Paper, C2; D2 eigenes Paar). L1 setzt voraus, dass die LES bei Schwachwind stabil läuft
([Antrieb, 4.9](palm/antrieb-wege.md#49-schwachwind-und-windstille); Probe an der Liebigstraße in der Kette).
Rechenzeit grob: LES D2 etwa 20 h, D1 etwa 48 h; die 8 LES zusammen rund 11 Tage.

**Vergleich D1 gegen D2:** Die Gitter sind verschieden (184 × 216 gegen 336 × 400 Punkte, beide 1 m,
EPSG:25832). Verglichen wird nur in gemeinsamen Zonen, nicht Zelle für Zelle.

**Auswertung:** Zonenstatistik (Makro), UTCI-Zerlegung und Energiebilanz (Prozess: warum weichen M1 und M2 ab),
Reichweite der Baumwirkung (Mikro: bis wohin reicht der Schatten, bis wohin die Luftwirkung).

**Offen:** Lagen aus `wind` (Schwellen für Schwachwind und Feuchte); Lage der drei Bäume; Zonen digitalisieren
(Bank, Innenhof); Rolle der Schülerinnen und Schüler bei Auswertung und Nennung.

## 3. Studie B: Liebigstraße, Plan gegen Realität

**Frage** (Frühkonzept „Plan vs. Realität: Klimaanpassung ohne Grün?“, Ansätze 1a/1b): Was leistet der
geplante Umbau der Liebigstraße klimaökologisch, und was wäre unter den strukturellen Bedingungen (überwiegend
Tiefbau, kaum Grün) realistisch zusätzlich möglich?

**Szenarien (Vorschlag):**

| Name | Inhalt |
| --- | --- |
| `ist` | vor dem Umbau (Basis) |
| `liebig_plan` | Umbau wie geplant (Planunterlagen, MoVe35); das vorhandene leere Szenario `liebig_rad` dafür füllen oder umbenennen |
| `liebig_plan_baeume` | Plan + Straßenbäume, wo Leitungen und Querschnitt es zulassen |
| `liebig_plan_entsiegelt` | Plan + entsiegelte Nebenflächen, helle Beläge |
| `liebig_gruen` | Gegenentwurf mit Begrünung (Bäume, Entsiegelung, Fassaden), Obergrenze des Möglichen |

**Stufe B1, Screening:** alle Szenarien × 8 Richtungen + Messung im Oberflächenmodus. Die Straße liegt in einer
Achse; Anströmung längs und quer verändert Schatten und Belüftung, deshalb alle Richtungen.

**Stufe B2, LES:** `ist`, `liebig_plan`, `liebig_gruen` × Hauptrichtung aus B1 (längs oder quer zur Straße,
mit der größten Wirkung) × `heiss37` und × `messung_20260627`. Vergleich: Plan − ist (was der Umbau bewirkt),
Grün − Plan (was zusätzlich möglich wäre), je Gehweg, Fahrbahn, Aufenthaltsflächen. Ergebnis für den Unterricht:
„Was kann eine Maßnahme leisten – und was nicht?“ in Zahlen (ΔT_mrt, ΔUTCI, Anteil starker Belastung).

**Stufe B3, TRY:** sobald der TRY-Antrieb gebaut ist, `ist` und `liebig_plan` × 2015/2045 (Oberflächenmodus,
dann LES für ein Paar): Reicht der Plan unter künftiger Hitze?

Der Vergleich mit einer grünen Referenzstraße (Frühkonzept, Ansatz 3) wäre ein eigenes Projekt mit eigenem
Standortpaket; nicht Teil dieser Kette.

## 4. Studie C: Methodenfall für den Softwareartikel (Burntest F)

**Zweck:** Nach der Publikationsstrategie ist der erste Artikel eine Softwarebeschreibung (damals JORS-Metapaper, seit 05.12.2026 Ziel SoftwareX,
Zenodo-Archiv). Er braucht einen kleinen, vollständig nachvollziehbaren Demonstrationsfall und Nachweise, dass
KlimaCheck seine eigenen Schritte richtig ausführt: Eingaben richtig übersetzen, Ausgaben richtig auswerten,
einfache und erweiterte Bedienung identisch, Unterschiede über dem Rauschen. Physikalische Güte gegen Messungen ist
nicht Teil davon und wird im Artikel als Grenze genannt.

**Demonstrationsfall** (geändert 14.11.2026, Begründung in der Publikationsstrategie (internes Archiv),
Abschnitt 2): Projekt `opendata_steinmuehle` aus offenen Daten, damit Dritte den Fall nachbauen können;
Klimabedingung nur `heiss37_r180`. Synthetische Szenarien im gepflasterten Hof, je Maßnahmenart eines und
die Gesamtvariante `dc_alle` (`site/gemeinsam/scripts/demo_szenarien.py`); gerechnet werden davon nur
`dc_entsiegelung`, `dc_baeume`, `dc_kombi`, `dc_alle`, die übrigen dienen dem Eingabetest F1. Läufe: C0 diese vier und
ist im Oberflächenmodus, C1 `ist`, `dc_entsiegelung`, `dc_baeume`, `dc_kombi`, `dc_alle` als LES, C2 `ist` mit
zwei weiteren Zufallsfolgen (Rauschen in die Ensemble-Rezeptserie verschoben (Projektleiter 22.12.2026, [STATE.md](../STATE.md), Ensemble-Werkzeug)); dazu der Export für QGIS. Einzelheiten: Publikationsstrategie (internes Archiv),
Abschnitt 4.

**Burntest F:**

| Teil | Frage | Läufe | Nachweis |
| --- | --- | --- | --- |
| F1 Eingabetreue | Ändert jede Maßnahme genau die beabsichtigten PALM-Eingaben und sonst nichts? | keine PALM-Läufe, nur Fallbau | Static Driver Variante gegen Basis: geänderte Zellen nur innerhalb der Maßnahmenflächen, Werte wie beabsichtigt |
| F2 Auswertungstreue | Stimmen Karten, Tagesgänge und Export mit den PALM-Dateien überein? | fertige Fälle aus C1 | Größen direkt aus der NetCDF-Datei gegen `ergebnisse.feld` und GeoTIFF; UTCI KlimaCheck gegen PALM-BIO als Kenngröße |
| F3 Reproduzierbarkeit, einfach = erweitert | Ergibt derselbe Fall zweimal gebaut (Oberfläche einfach, Kommandozeile mit expliziten Vorgaben) identische Eingaben? | keine PALM-Läufe | Static Driver und Namelist identisch bis auf den Fallnamen |
| F4 Rauschschwelle | Wie groß sind Unterschiede zweier LES desselben Falls mit anderer Zufallsfolge? | C2: `ist` × `heiss37_r180` mit zwei weiteren Zufallsfolgen (2 LES, `opendata_steinmuehle`); Rauschen in die Ensemble-Rezeptserie verschoben (Projektleiter 22.12.2026, [STATE.md](../STATE.md), Ensemble-Werkzeug) | Flächenmittel und 95-%-Perzentil der Differenzen je Größe und Zeit; Schwelle für A2 und B2 |
| F5 Laufzeit | Was kostet ein Fall? | aus allen Läufen | Wandzeit je LES-Minute und Gitter aus `MONITORING` (wie Kerntest) |
| F6 Installation | Läuft die Kette auf einem frischen Rechner? | Installation | `install/installieren.sh`, `install/pruefen.sh --rauchtest` auf einem zweiten Rechner, Protokoll |

Burntest D (Modusvergleich auf dem Legacy-Hof, 26 Läufe, etwa 8 Tage) wird durch die Paare Oberflächenmodus
gegen LES aus C0/C1 (und A1/A2) ersetzt; dieselbe Frage am echten Standort, ohne eigene Läufe. Die
Rauschschwelle aus C2 gilt für das Gitter von `opendata_steinmuehle`; ob sie auf die Steinmühle (ENVI-met-Basis)
übertragbar ist, zeigt erst ein Rauschpaar dort.

## 5. Aufrufe

Alle auf hal2 im Repository, Umgebung geladen:

```bash
cd ~/dev/klimacheck && . ~/.config/klimacheck/umgebung.sh
PY=.venv/bin/python
```

**Einmalig: Idealprofile und Klimabedingungen** (legt `heiss37_r000` … `r315` an und trägt sie in beide
Projekte ein; erst `--trocken` ansehen):

```bash
$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt steinmuehle --trocken
$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt steinmuehle
$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt liebig
site/projekt.sh steinmuehle      # Status: Klimabedingungen, Fälle
```

Die Profile entstehen beim ersten Aufruf; der zweite trägt sie nur noch ins Projekt ein.

*Die Aufrufe A0–A2 gehören zur Fassung von Studie A vom 14.11.2026 (Hotspots, Maßnahmen-Screening); die Aufrufe für die neue Fassung folgen, sobald Lagen, Bäume und Zonen festgelegt sind.*

**Studie A0 (Hotspots, nur `ist`):**

```bash
site/projekt.sh steinmuehle faelle --szenario ist --rechnung oberflaeche_standard --trocken
site/projekt.sh steinmuehle faelle --szenario ist --rechnung oberflaeche_standard
# Batch starten: der angezeigte Startbefehl (die Weboberfläche plant keine Batches mehr, 25.12.2026)
```

**Studie A1/B1 (Screening), nachdem die Szenarien angelegt und in `varianten` eingetragen sind:**

```bash
site/projekt.sh steinmuehle faelle --rechnung oberflaeche_standard
site/projekt.sh liebig faelle --rechnung oberflaeche_standard
```

**Studie A2/B2 (LES), je Szenario und Klimabedingung ein Batch:**

```bash
for sz in ist kam_kombi kam_baeume; do
  for kl in heiss37_r180 messung_20260627; do
    site/projekt.sh steinmuehle faelle --szenario $sz --klima $kl --rechnung les_standard
  done
done
for sz in ist liebig_plan liebig_gruen; do
  for kl in heiss37_r180 messung_20260627; do       # heiss37_r180 durch die Hauptrichtung aus B1 ersetzen
    site/projekt.sh liebig faelle --szenario $sz --klima $kl --rechnung les_standard
  done
done
```

Alle Fälle stehen in einer Warteschlange und rechnen in der Reihenfolge des Anlegens
([Laufverwaltung](laufverwaltung.md)). Nach einem
Abbruch (Neustart, Stromausfall) denselben `faelle`-Aufruf wiederholen: fertige Fälle und Fälle in einem noch
wartenden oder laufenden Batch werden übersprungen, der Rest kommt in einen neuen Durchgang. Ein abgebrochener
PALM-Lauf beginnt dabei von vorn (noch kein PALM-Restart). Lange Batchnamen kürzt `projekt.py` auf 32 Zeichen
mit einer Prüfsumme.

**Studie C, Demonstrationsfall** (`opendata_steinmuehle`; Szenarien sind seit 14.11.2026 in `projekt.json`
eingetragen; die Rechnungen `les_rauschen_e1/e2` sind seit 22.12.2026 dort ausgetragen und entfallen, Rauschen in die Ensemble-Rezeptserie verschoben (Projektleiter 22.12.2026, [STATE.md](../STATE.md), Ensemble-Werkzeug)):

```bash
$PY site/gemeinsam/scripts/demo_szenarien.py --trocken            # Szenarien dc_* (schon angelegt)
$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt opendata_steinmuehle
site/projekt.sh opendata_steinmuehle faelle --klima heiss37_r180 --rechnung oberflaeche_standard        # C0, 5 Läufe
for sz in ist dc_entsiegelung dc_baeume dc_kombi dc_alle; do                                            # C1, 5 LES
  site/projekt.sh opendata_steinmuehle faelle --szenario $sz --klima heiss37_r180 --rechnung les_standard
done
```

C2 (Rauschpaar) entsteht künftig über die Ensemble-Rezeptserie aus dem eingefrorenen LES-Rezept von `ist`
(STATE.md, Ensemble-Werkzeug), nicht über `faelle --rechnung`.

Jeder Aufruf erst mit `--trocken` ansehen. Eine Rechnung muss in `rechnung` der `projekt.json` stehen, sonst
lehnt `faelle` ab.

**Studie C, F1 bis F4 auswerten** (`validation/palm/burntest_f.py`):

```bash
for sz in dc_entsiegelung dc_hell dc_baeume dc_kombi dc_hecke dc_palmbaum dc_entfernen dc_gruendach \
          dc_fassade dc_neubau dc_abriss dc_aufstockung dc_alle; do                                  # F1 + F3
  $PY validation/palm/burntest_f.py eingaben opendata_steinmuehle --szenario $sz --klima heiss37_r180
done
$PY validation/palm/burntest_f.py auswertung <fall>                       # F2, je Fall aus C1
$PY validation/palm/burntest_f.py rauschen <fall_e0> <fall_e1> <fall_e2>  # F4: ist aus C1 und die beiden Ensemblefälle aus C2
```

**Export nach QGIS** (alle Fälle und Vergleiche eines Projekts):

```bash
site/projekt.sh steinmuehle export
site/projekt.sh liebig export
site/projekt.sh opendata_steinmuehle export
```

## 6. Offene Punkte

- TRY als Antrieb (FOX-Leser, heißeste Periode wählen) und die Datei für 2045.
- Hotspot-Kriterium (oberstes Fünftel in sechs von acht Richtungen) ist ein Vorschlag; Festlegung nach A0.
- Hauptrichtung für die LES: ohne Windstatistik für Hitzetage am Standort Projektvorgabe Süd; eine
  Auswertung der Station (Richtung an Tagen über 30 °C) würde sie begründen.
- Sonnensegel: nicht als eigene Maßnahme (Entscheidung Projektleiter 15.11.2026). Wenn überhaupt, dann als
  poröser Baum ohne Verdunstung, also eine Krone mit Blattflächendichte und abgeschalteter Transpiration. Der
  Weg über angehobene 3D-Gebäude (`buildings_3d`, `lod = 2`) wäre undurchlässig, mindestens 1 m dick und hätte
  Wärmekapazität.