# KlimaCheck Web – Anleitung

Stand 11.11.2026, Version 0.2. Kurzfassung: [Kurzanleitung](kurzanleitung.md).
Technischer Stand und Tests: [Softwarestand](../softwarestand.md).
Fachliche Begründung des LES-Aufbaus: [Methode LES-Tagesgang](../palm/methode-les-tagesgang.md).

## 1. Zweck und Grenzen

KlimaCheck Web ist die Oberfläche für den Vergleich von Schulhof-Szenarien mit dem
Stadtklimamodell PALM ([Maronga et al. 2020](../literatur/literatur.md#maronga2020)).
Ein Szenario ist der Ist-Zustand eines Standorts plus eine Liste von Maßnahmen (Beläge,
Vegetation). Aus jedem Szenario wird ein PALM-Fall gebaut und gerechnet; die Oberfläche
zeigt Ergebnisse und Differenzen im Hof.

Vorrang haben Laufzeit und der **relative** Vergleich von Szenarien, nicht die absolute
Güte einzelner Werte (Projektentscheidung 11.11.2026). Der Antrieb ist ein synthetischer
Strahlungstag, keine Messung. Ergebnisse sind nicht gegen Messungen geprüft.

## 2. Start

Auf hal2, einmalig:

```bash
bash ~/dev/klimacheck/scripts/venv_anlegen.sh --test
```

Das legt `~/dev/klimacheck/.venv` mit allen Paketen an (Import, Export, Fallbau, Web) und
führt alle Tests aus. Dann, mit geladener PALM-Umgebung (damit `palmrun` gefunden wird):

```bash
~/dev/klimacheck/web/starten.sh        # http://127.0.0.1:8008
```

`starten.sh` nutzt immer die Repo-venv, auch wenn eine andere venv aktiv ist. Ordner
(Umgebungsvariablen, Vorgaben):

| Variable | Vorgabe | Inhalt |
| --- | --- | --- |
| `KC_PAKETE` | `~/dev/klimacheck_daten/pakete` | Standortpakete |
| `KC_SZENARIEN` | `~/dev/klimacheck_daten/szenarien` | Szenarien je Standort, Meteo-Profile in `_antrieb/` |
| `KC_JOBS` | `~/dev/_palm_runs/JOBS` | PALM-Jobordner |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Arbeitsordner von `palmrun` (mit `tmp/`) |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | venv mit `pmeteo` |
| `KC_PALM_CSD` | `~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd` | Baumgenerator von PALM |
| `KC_PROTOKOLL` | `~/dev/klimacheck_daten/protokoll/web.jsonl` | Aktionsprotokoll |

## 3. Standorte

Ein Standort ist ein Standortpaket nach [spec/standortpaket.md](../../spec/standortpaket.md).

- **Legacy-Hof** (`legacy_hof_v08`): der synthetische Hof aus `legacy/klimacheck-v0.8`,
  erzeugt mit `validation/palm/legacy_standort.py`. Er liefert dieselben PALM-Felder wie der
  Treiber der bisherigen Testläufe (`kc_tag_v1` und folgende); das prüft
  `validation/palm/test_legacy_standort.py`.
- **Heliosschule** (`helios`): aus dem Helios-Import (LoD2, OSM, ALKIS, Baumkataster) über
  `site/helios-autoimport/scripts/standortpaket_exportieren.py`. Untersuchungsgebiet = Hof
  (`hof_heliosschule.geojson`) plus 50 m; dynamisches Gebiet = umschließendes Rechteck des Hofs.

Die Karte zeigt nur das dynamische Gebiet. Um es legt der Fallbau homogene Rasenpuffer;
sie sind ausgeblendet. **Ansicht** wechselt zwischen Material, Herkunft (1 geprüft oder
festgelegt, 2 automatisch, 3 Fallback) und Gebäudehöhe. Der Mauszeiger zeigt Koordinate
(EPSG:25832), Material, Vegetation und Herkunft.

## 4. Szenarien

- **Anlegen:** Name (1–24 Zeichen a–z, 0–9, _) und „Kopie von“ wählen. `ist` ist der
  unveränderte Standort und nimmt keine Maßnahmen an.
- **Speichern:** automatisch nach jeder Maßnahme als JSON-Datei
  `KC_SZENARIEN/<standort>/<name>.json`. Eine Maßnahme wird vorher auf den Standort
  angewendet; ungültige Maßnahmen (Baum auf Gebäude, fehlende Maße, unbekanntes Material)
  werden abgelehnt und nicht gespeichert.
- **Zurücknehmen:** entfernt die letzte Maßnahme.
- **Export / Import:** Export lädt die Maßnahmenliste als JSON herunter. Import legt aus einer
  solchen Datei ein neues Szenario an (Name aus dem Namensfeld, sonst aus dem Dateinamen) und
  prüft vorher alle Maßnahmen gegen den Standort.
- **Löschen:** benennt die Datei in `.geloescht` um; nichts wird endgültig gelöscht.

## 5. Maßnahmen und Vegetation

Lagen und Maße in Metern. Beläge ändern das Material der Zellen, deren Mittelpunkt in der
Fläche liegt; Gebäude bleiben unverändert. Geänderte Zellen erhalten die Herkunft 1
(festgelegt).

Vegetation gibt es in drei Stufen, die sich mischen lassen. Das Bearbeitungsformat ist von
PALM unabhängig; die Übersetzung in die PALM-Felder Blattflächendichte (LAD) und
Astflächendichte (BAD) macht allein `core/klimacheck_core/vegetation.py`.

| Stufe | Werkzeug | Eingaben | Übersetzung nach PALM |
| --- | --- | --- | --- |
| 1 einfach | Vegetation malen | Baumzellen, Hecke oder entfernen; Höhe; Pinselradius | Legacy-Regel: Baum LAD 1,0 m²/m³ von 40 % der Höhe bis zur Höhe, Hecke 2,0 m²/m³ vom Boden bis zur Höhe (Annahmen ohne Messgrundlage) |
| 2 mittel | Parameterbaum | Höhe, Kronenansatz, Kronenradius, Dichteklasse | Rotationsellipsoid, LAD aus der Dichteklasse des Materialkatalogs (Annahme) |
| 3 ernsthaft | PALM-Baum | Gattung; optional Höhe, Kronendurchmesser, LAI | Baumgenerator von palm_csd ([palm_csd](../literatur/literatur.md#palm_csd_25_10)) |

**PALM-Baum.** PALM selbst kennt keine Baumobjekte; es liest LAD und BAD aus dem statischen
Treiber. Diese Felder erzeugt der zu PALM gehörende Generator palm_csd aus Einzelbaumdaten:
Höhe, Kronendurchmesser, Stammdurchmesser, Kronenform (Ellipsoid, Zylinder, Kegel,
umgekehrter Kegel, Paraboloid, umgekehrtes Paraboloid) und LAI
([Heldens et al. 2020](../literatur/literatur.md#heldens2020)). Das vertikale LAD-Profil
folgt [Lalic und Mihailovic 2004](../literatur/literatur.md#lalic2004), normiert auf den LAI;
für flächige Vegetation kennt palm_csd zusätzlich das Profil nach
[Markkanen et al. 2003](../literatur/literatur.md#markkanen2003). Fehlende Werte kommen in
dieser Reihenfolge aus: Maßnahme, projekteigene Baumbibliothek
(`core/klimacheck_core/baumbibliothek.json`, nur Werte mit Literaturquelle), Vorgabetabelle
von palm_csd (`tree_defaults.csv`; Kronendurchmesser, Höhe und Stammdurchmesser dort aus der
Berliner Baumstatistik, LAI, Kronenverhältnis und Profilparameter als „missing“ markiert).
Woher jeder Wert stammt, steht im Fallbericht (`palm_baeume`, Feld `herkunft`). palm_csd
wird zur Laufzeit aus der PALM-Installation geladen und ist nicht Teil des Repositorys
(GPLv3). Die aus ENVI-met importierten Pflanzendaten der Legacy-Version werden nicht
verwendet.

Bäume ohne vollständige Maße (z. B. aus dem Baumkataster ohne Kronenansatz) werden orange
gestrichelt gezeigt und nicht ergänzt. Der Fallbau bricht dann ab, außer „unvollständige
Bäume weglassen“ ist gesetzt; die weggelassenen Bäume stehen im Fallbericht.

## 6. Meteo-Profil

Der Antrieb folgt dem Konzept des Simple Forcing in ENVI-met: Lufttemperatur und relative
Feuchte laufen linear zwischen Minimum und Maximum zu festen Uhrzeiten, der Wind ist fest
(Umsetzung und Profilaufbau: [Methode, Abschnitt 4](../palm/methode-les-tagesgang.md#4-antrieb)).
Über einem Standardmorgenprofil wächst eine Mischungsschicht, deren Höhe nach der
Paketmethode bestimmt wird ([Holzworth 1964](../literatur/literatur.md#holzworth1964)); der
Wind folgt einem logarithmischen Profil durch 10 m mit der Rauigkeit z0.

| Feld | `heisser_tag` | Bedeutung |
| --- | --- | --- |
| Tmin, um h | 21 °C, 5 Uhr | Tagesminimum der Lufttemperatur, Ortszeit |
| Tmax, um h | 35 °C, 16 Uhr | Tagesmaximum |
| rH min, um h | 43 %, 16 Uhr | Minimum der relativen Feuchte |
| rH max, um h | 75 %, 4 Uhr | Maximum |
| Wind 10 m | 2 m/s | Windgeschwindigkeit in 10 m |
| aus ° | 90 | Herkunftsrichtung (90 = Ost) |
| z0 | 0,1 m | Rauigkeitslänge für das Windprofil |

`heisser_tag` ist fest. Eigene Profile: Felder ändern, Namen eintragen, „Als Profil
speichern“ (Datei `KC_SZENARIEN/_antrieb/<name>.json`). Der Himmel ist immer wolkenlos
(Clear-Sky-Strahlung in PALM).

## 7. PALM-Fall

**Fall bauen** schreibt einen neuen Jobordner `KC_JOBS/<fall>` und rechnet noch nicht.
Fallnamen: `kc_<standort>_<szenario>[_ofl]_<n>`; ein bestehender Ordner wird nie
überschrieben.

- **Modus LES:** 24 h Vorlauf der Oberflächen (PALM-Spinup), danach Grobstruktursimulation
  der Strömung im LES-Fenster. Ränder über Offline-Nesting mit dynamischem Treiber aus
  PALM-meteo ([Kadasch et al. 2021](../literatur/literatur.md#kadasch2021)), Turbulenz am
  Einströmrand aus dem synthetischen Turbulenzgenerator. Ergebnisse: Θ, Wind, Oberflächen und
  BIO (T_mrt, UTCI; [Fröhlich und Matzarakis 2020](../literatur/literatur.md#froehlich2020palm)).
- **Modus Oberfläche:** nur der Vorlauf, er endet am Fensterende; Ausgabe halbstündlich
  während des Vorlaufs. Keine aufgelöste Strömung, kein dynamischer Treiber (kein pmeteo).
  Die Luft wird nur in den Zellen über Oberflächen vorgegeben, als Mittel + Amplitude ·
  cos(Zenitwinkel), um 1 h verzögert (PALM `time_integration_spinup.f90`); der Wind ist überall
  gleich. BIO rechnet PALM im Vorlauf nicht, deshalb gibt es in diesem Modus keine T_mrt- und
  UTCI-Werte. Er ist schnell (Größenordnung Minuten) und eignet sich für Oberflächentemperaturen;
  er stellt den Austausch anders dar als die LES (siehe [Methode](../palm/methode-les-tagesgang.md),
  Vergleich Oberflächenmodus gegen LES).
- **Fenster „Sonnenhöhe über 30°“** (Vorgabe): mit der Sonnenformel von PALM berechnet und auf
  volle Stunden gerundet; Köln, 20. Juli: 9–18 Uhr. Sonst gelten „von–bis“.
- **Puffer:** homogener Rasen um das dynamische Gebiet, in Vielfachen von h_max (Stufe 1:
  luv 1, lee 1, seitlich 0,5). Stufe 1 reicht nach dem Vergleich mit Stufe 2.
- **h_max und Gitter:** h_max ist die höchste Oberkante (Gebäude, alle Vegetationsstufen)
  **über alle Szenarien des Standorts**; alle Fälle bekommen damit dasselbe Gitter. 1 m bis
  h_max + 5 m, darüber gestreckt bis 4 m, Gesamthöhe mindestens 7,5 · h_max
  ([Zheng et al. 2021](../literatur/literatur.md#zheng2021les)). Kommt später eine höhere
  Maßnahme dazu, weichen ältere Fälle ab; die Falltabelle markiert sie mit „≠h_max“.
- **winddamp:** Dämpfung des Randwinds unter 7 m in PALM-meteo; im Hof ohne nachweisbare
  Wirkung, daher standardmäßig aus.

Im Jobordner liegen danach `INPUT/<fall>_static`, `INPUT/<fall>_p3d`, `<fall>.yaml`
(nur LES), `<fall>_kern.npy`, `<fall>_fall.json` (Zusammenfassung mit Meteo-Profil, Modus,
Gitter, Puffern, Vegetationsbericht), `<fall>_antrieb.json`, bei Szenarien
`<fall>_szenario.json` und `fall_bauen.log`.

## 8. Lauf

**Starten** in der Falltabelle schreibt `starten.sh` in den Jobordner und startet es im
Hintergrund: im Modus LES zuerst `pmeteo` (dynamischer Treiber), dann `palmrun` auf 8 Kernen;
danach `FERTIG`. Der Lauf läuft weiter, wenn der Browser geschlossen wird.

- **Ein Lauf zur Zeit:** Läuft schon ein PALM-Lauf (auch ein von Hand gestarteter; erkannt an
  einer frischen Datei `RUN_CONTROL` in `KC_PALM_ARBEIT/tmp`), ist „Starten“ gesperrt. Zwei
  Läufe auf denselben Kernen bremsen sich gegenseitig und machen Laufzeiten unbrauchbar.
- **Status:** gebaut, läuft (mit Anteil, Vorlauf oder LES und simulierter Ortszeit aus
  `RUN_CONTROL`), fertig, abgebrochen, Ausgabe vorhanden. Die Tabelle aktualisiert sich alle
  15 s.
- **Während des Laufs:** PALM schreibt die Ausgabe halbstündlich; die Zeitpunkte erscheinen im
  Ergebnisteil nach und nach.
- **Laufzeit (gemessen):** LES auf dem Legacy-Hof (136 × 120 × 56 Punkte) etwa 35 min je
  LES-Stunde plus 2 min Vorlauf auf unbelastetem hal2; ein Tag 9–18 Uhr also etwa 5,5 h. Der
  Oberflächenmodus brauchte für 24 h Vorlauf 297 s.

## 9. Ergebnisse

Fall und Größe wählen, Zeitregler schieben. Die Werte sind auf den Kern (Hof) beschränkt.

| Größe | Quelle | Bemerkung |
| --- | --- | --- |
| Θ 1,5 m, Wind 1,5 m | gemittelte Ausgabe (30 min) | im Oberflächenmodus Momentanwerte |
| T_mrt, UTCI, PET-Wahrnehmung | BIO-Ausgabe, Momentanwerte | nur LES |
| T_mrt, UTCI Mittel | BIO aus gemittelten Eingängen | nur LES, ruhiger als Momentanwerte |

**Vergleich:** Differenz Fall − Vergleich zur **gleichen Ortszeit**, blau negativ, rot positiv.
Die Oberfläche warnt, wenn Modus, Meteo-Profil oder h_max der beiden Fälle verschieden sind;
dann enthält die Differenz mehr als die Wirkung der Maßnahmen.

Turbulenz macht Momentanwerte einzelner Zellen unruhig. Zwei LES-Läufe derselben Szene
weichen schon voneinander ab (vorläufige Abschätzung aus einem Laufpaar in der Methode); eine
belastbare Schwelle, ab wann ein Zellunterschied echt ist, steht noch aus. Für Aussagen
Flächenmittel und die gemittelten Größen verwenden.

## 10. Protokoll und Logs

- **Protokoll:** Jede Änderung (Szenario angelegt, Maßnahme, zurückgenommen, importiert,
  gelöscht, Meteo-Profil, Fall gebaut mit Befehl, Lauf gestartet, fertig, abgebrochen) und
  jede abgelehnte Eingabe oder jeder Fehler wird als eine JSON-Zeile mit UTC-Zeit in
  `KC_PROTOKOLL` geschrieben. Die Oberfläche zeigt die letzten Einträge des Standorts.
- **Lauf-Logs:** „Log“ in der Falltabelle zeigt die letzten 200 Zeilen von `palmrun.log`,
  `pmeteo.log`, `fall_bauen.log` oder `starten.log` des Falls. Bei von Hand gestarteten Läufen
  wird `KC_PALM_ARBEIT/<fall>.log` gezeigt.

## 11. Schaltflächen

| Schaltfläche | Wirkung |
| --- | --- |
| Standort | Standortpaket wählen |
| Ansicht | Material, Herkunft oder Gebäudehöhe zeigen |
| Szenario-Auswahl | Szenario laden (`ist` = Ist-Zustand) |
| Löschen | Szenario-Datei in `.geloescht` umbenennen |
| Export | Szenario als JSON herunterladen |
| Import | Szenario aus JSON anlegen (vorher geprüft) |
| Anlegen | neues Szenario als Kopie des gewählten |
| Belag Kreis | Klick: Material im Kreis (Radius) |
| Belag Rechteck | Ziehen: Material im Rechteck |
| Vegetation malen | Klick: Baumzellen, Hecke oder Entfernen im Kreis (Stufe 1) |
| Parameterbaum | Klick: Ellipsoidbaum mit Höhe, Ansatz, Radius, Dichte (Stufe 2) |
| PALM-Baum | Klick: Baum der gewählten Gattung, Maße optional (Stufe 3) |
| Parameterbaum entfernen / PALM-Baum entfernen | Klick: nächsten Baum entfernen (1 m bzw. 2 m) |
| Info | nur ansehen |
| Letzte Maßnahme zurücknehmen | Rückgängig |
| Meteo-Profil, Als Profil speichern | Antrieb wählen bzw. als eigenes Profil speichern |
| Modus | LES oder Oberflächenmodus |
| Puffer | Pufferstufe 1–3 |
| Fenster Sonnenhöhe | LES-Fenster aus der Sonnenhöhe statt von–bis |
| winddamp | Randwinddämpfung in PALM-meteo |
| unvollständige Bäume weglassen | sonst Abbruch bei fehlenden Baummaßen |
| Fall bauen | Eingabedateien in neuen Jobordner schreiben |
| Starten (Tabelle) | pmeteo und palmrun im Hintergrund |
| Log (Tabelle) | Logs des Falls zeigen |
| Neu laden (Log, Protokoll) | Anzeige aktualisieren |
| Fall, Größe, Zeit, Vergleich | Ergebnisfeld bzw. Differenz wählen |
| Hilfe (Kopfzeile) | diese Hinweise im Browser |

## 12. Bekannte Grenzen

- Sonnensegel, Fassaden- und Dachmaßnahmen fehlen noch.
- Die Baumbibliothek ist leer; PALM-Bäume nutzen bis dahin die palm_csd-Vorgaben.
- Keine Gruppensitzungen; alle Nutzer teilen sich einen Zustand.
- Ein Lauf zur Zeit, keine Warteschlange.
- Keine Prüfung gegen Messungen; der Antrieb ist synthetisch.
- Die Oberfläche bildet das Gitter nordorientiert ab; ein gedrehter Hof braucht das umschließende
  Rechteck.

## Literatur

Alle Angaben mit Prüfvermerk in [literatur.md](../literatur/literatur.md):
[Maronga et al. 2020](../literatur/literatur.md#maronga2020),
[Kadasch et al. 2021](../literatur/literatur.md#kadasch2021),
[Fröhlich und Matzarakis 2020](../literatur/literatur.md#froehlich2020palm),
[Zheng et al. 2021](../literatur/literatur.md#zheng2021les),
[Holzworth 1964](../literatur/literatur.md#holzworth1964),
[Heldens et al. 2020](../literatur/literatur.md#heldens2020),
[Lalic und Mihailovic 2004](../literatur/literatur.md#lalic2004),
[Markkanen et al. 2003](../literatur/literatur.md#markkanen2003),
[palm_csd](../literatur/literatur.md#palm_csd_25_10),
[PALM-Quelltext und -Dokumentation](../literatur/literatur.md#palm_src_docs_25_10).
