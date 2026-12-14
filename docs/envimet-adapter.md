# ENVI-met-Adapter: eigene Modelle über eine Parameterliste nach PALM

Stand 21.11.2026 (PALM-z0, PALM-Fenster, PALM- und Literaturwerte; [Übertrag](homogenisierung.md#übertrag-envi-met--palm-stand-21112026)). Ziel: ENVI-met-Modelle, die mit QGIS (geodata2ENVI-met bzw. qgis2envimet)
entstanden sind, mit **den selbst gewählten Parametrisierungen** nach PALM übertragen. Übertragen
werden die Domain aus der INX und die Kennwerte aus einer gepflegten Parameterliste.
Die Übersetzung ist nach Klassen geregelt, nicht nach Modell: Jedes ENVI-met-Modell, dessen
Kennungen in der Liste stehen, wird gleich behandelt.

## Grundsätze

- **Der allgemeine ENVI-met-Adapter liest keine ENVI-met-Datenbank.** Er liest nur INX und
  Parameterliste. `database.edb` und `projectdatabase.edb` werden dort nicht geöffnet.
- **Kein fremder Code.** Der INX-Leser ist eigenständiges Python (Standardbibliothek und numpy).
- **Klasse + Kennung.** ENVI-met-Kennungen sind nur innerhalb ihrer Klasse eindeutig
  (`0200LG` ist PROFILE und PLANT); Schlüssel ist immer das Paar.
- **Streng statt raten.** Jede verwendete Kennung, jeder Pflichtparameter und jede Einheit wird
  geprüft. Fehlt etwas, steht es als Lücke im Bericht; es gibt keine stillen Ersatzwerte.
- **Prüfstatus bleibt sichtbar.** Kennungen, die in der Liste als „PALM-Prüfung offen“ oder mit
  Warnung geführt sind, werden übersetzt und im Bericht als Warnung aufgeführt.

## Aufruf

```bash
.venv/bin/python site/gemeinsam/scripts/envimet_import.py pruefen <modell.inx> <liste.xlsx|.csv> [<weitere Liste> …] \
    [--bericht bericht.json]
```

Liebig-Modell (Stand 12.11.2026): Materialmatrix, `vg_projektboeden.csv`, Pflanzenmatrix,
`pflanzen_zuordnung.csv` und zuletzt `material_quellen.csv`; 62 von 62 Kennungen übersetzt,
100 Korrekturen verwendet.

Für `.xlsx`-Listen braucht es `openpyxl` (in der KlimaCheck-venv, `site/gemeinsam/requirements.txt`).
Für die Erkennung der Baumgattungen palm_csd (`KC_PALM_CSD`, wie `core/klimacheck_core/palm_baum.py`).
Ausgabe: Gitter, Rotation, Zahl der Kennungen, vollständig übersetzte Kennungen, Lücken,
Warnungen. Rückgabe 1, solange Lücken bestehen. Der JSON-Bericht enthält je Kennung den
PALM-Satz mit Herkunft jedes Werts (Quelle und Datenstatus aus der Liste).

## MOF-sapflow-Laubstreu

Der gesonderte Lauf `site/gemeinsam/scripts/mof_laubstreu.py` überträgt Code 12 der MOF-Bodenkarte
als Materialcode 102 „Laubstreu auf Lehm“. Wiese (Code 3) und Farn-/Krautschicht (Code 101) bleiben
eigene Klassen. Die Rasterlage wird gegen jede INX geprüft, bevor deren `ID_soilprofile`-Matrix
zellenweise geändert wird. Das Skript aktualisiert außerdem die drei vorbereiteten PALM-Static-Driver.
Der Aufruf ist in [werkzeuge.md](werkzeuge.md) gelistet; ohne `--anwenden` prüft es alle Eingaben.
Die MOF-INX-Dateien führen `Metric` und UTM-Zone 32, aber keinen EPSG-Code. Für diese Dateien
gibt `--inx-epsg 32632` den vom Projektleiter bestätigten INX-Quellbezug WGS 84 / UTM 32N an.
Vorhandene EPSG-Angaben haben Vorrang. Das Standortpaket und die INX nutzen das Zellgitter derselben
Referenz-INX. Der Patch prüft Ursprung, Größe, Zellweite und Drehung und überträgt die Belegung
auf diesem Gitter. Er ändert weder Koordinaten noch die vorhandenen KBS-Angaben oder Höhen.

Für PALM verwendet Code 102 `vegetation_type = 1` und `soil_type = 2`. Albedo 0,08, Emissivität
0,94 und Rauigkeit z₀ = 0,005 m sind die PALM-25.10.1-Werte des vorhandenen Materials
`kultisol_offen` (bare soil / medium) aus der Materialdatenbank (`palm:vegetation_pars:1`). Das ist ein
Modellproxy für die Oberflächenparameter, keine Messung der Laubstreu. `parameter_quellen` im Paket
führt je Wert Quelle, Einheit und räumlichen Geltungsbereich; die Laufmappe gibt diese Angaben mit
den Materialwerten aus. Fehlende Parameter erscheinen als PALM-Vorgabe.

Für ENVI-met wird je Datenbank ein eigenes Profil `0100LS` angelegt. Es übernimmt die 19 Lehm-
Soil-IDs des vorhandenen MOF-Profils `0100LO` und setzt dessen Profilfelder z₀, Albedo und
Emissivität auf dieselben Werte wie der PALM-Proxy. Die INX-Zellen mit Materialcode 102 erhalten
die neue Profil-ID. Damit bleibt Lehm das mineralische Bodenprofil unter der Auflage; die
Auflage selbst ist in diesem Profil keine zusätzliche thermische oder hydraulische Schicht.
Die Dämmwirkung und Wasserspeicherung der Streu bleiben eine getrennte Modellierungsaufgabe.
Das Skript ergänzt die jeweilige bestehende Projekt-Userdatabase im XML-EDB-Format für ENVI-met
5.9 und im JSON-EDB-Format für 6.0.

Der Serializer-Test prüft Rasterlage, Klassenbelegung, Profil-ID, Lehm-Soil-IDs und PALM-NetCDF-
Parameterfelder. Er weist nicht nach, dass der jeweilige ENVI-met-Lauf die Profil-Albedo tatsächlich
verwendet. Dafür muss je Version ein Lauf erzeugt und die ausgegebene „Surface Albedo“ auf den
Laubstreuzellen geprüft werden. Solche ENVI-met-Ergebnisdateien liegen hier nicht vor.

## Parameterliste

Blatt „Parameterwerte“ einer `.xlsx` oder eine `.csv`/`.tsv` mit den Spalten
`Typ, Kennung, Beschreibung, Parameter, Wert, Einheit, Original-Quelle, Datenstatus`.
Ein optionales Blatt „Übersicht“ (`Typ, Kennung, Status je Item, Offener Punkt / Warnung`) liefert
den Prüfstatus. Die Listen liegen im Datenordner unter `<KC_DATEN>/gemeinsam/listen/` ([Ablage](ablage.md); groß, daher nur im Manifest versioniert).
Mehrere Listen werden zusammengeführt; derselbe Parameter darf mehrfach vorkommen, aber nur mit
gleichem Wert und gleicher Einheit, sonst bricht das Lesen ab. Gewollte Änderungen stehen in einer
Korrekturliste mit Datenstatus „Korrektur“: Sie ersetzen den früheren Wert ausdrücklich, und der
Bericht führt jede verwendete Ersetzung mit altem und neuem Wert und Quelle auf.

Pflichtparameter und Einheiten (Abweichung = Lücke):

| Klasse | Parameter | Einheit |
| --- | --- | --- |
| PROFILE | `soilprofil` (19 SOIL-Kennungen, oben zuerst), `Albedo`, `Emissivität`, `z0_Length` | –, 0–1, 0–1, m |
| SOIL, alle | `versiegelung` (0 Boden, 1 versiegelt, 2 Wasser) | – |
| SOIL, versiegelt | `waerme_lf`, `volumenw` | W/(m·K), 10⁶ J/(m³·K) |
| SOIL, Boden | `VG_alpha`, `VG_n`, `VG_Ks`, `VG_theta_s`, `VG_theta_r`, `nfc`, `nwilt`; optional `VG_l` | m⁻¹, –, m/s, m³/m³, – |
| WALL | `Materials` (3 MATERIAL-Kennungen, außen zuerst), `ThicknessLayers`, `RoughnessLength` | –, m, m |
| MATERIAL | `ThermalConductivity`, `Density`, `SpecificHeat`, `Reflection`, `Emissivity`, `Transmission` | W/(m·K), kg/m³, J/(kg·K), 0–1 |

## Übersetzungsregeln

PALM-Zielgrößen nach dem [PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101)
(`land_surface_model_mod`, `radiation_model_mod`, `urban_surface_mod`).

**PROFILE.** Die oberste SOIL-Schicht bestimmt die Flächenart: versiegelt → `pavement`,
Boden → `vegetation` (offener Boden), Wasser → `water`. Albedo → `albedo_pars[0]`;
Emissivität → `pavement_pars[3]`, `vegetation_pars[11]` bzw. `water_pars[6]`. z0 wird nicht
überschrieben: Es gilt PALMs Vorgabe des gewählten `pavement_type`, `vegetation_type` bzw.
`water_type` (`land_surface_model_mod.f90`, PALM 25.10.1). `z0_Length` ist eine ENVI-met-Größe und
wird nur als `z0_envimet` mitgeführt; Begründung wie bei WALL.

**Bodenschichten.** ENVI-met rechnet mit 19 festen Schichten (Untergrenzen 1, 2, 3, 4, 6, 8, 10,
20, 30, 40, 50, 100, 150, 200, 250, 300, 350, 400, 450 cm; ENVI-met 5.9, Profileditor).
PALM nutzt mit Belagsflächen aus dem Treiber nur die Vorgabeschichtung `dz_soil_default`
(1, 2, 4, 6, 14, 26, 54, 186 cm; andere `dz_soil` lehnt PALM dann ab, Meldung LSM0029).
Jede PALM-Schicht erhält die ENVI-met-Schichten nach Überlappung:

- mehr als die Hälfte versiegelt → Belag (`pavement_subsurface_pars`): λ dickengewichtet
  harmonisch (Reihenschaltung), ρc dickengewichtet arithmetisch;
- sonst Boden (`soil_pars`): van-Genuchten-Werte der dicksten natürlichen ENVI-met-Schicht;
  Feldkapazität und Welkepunkt aus `nfc`/`nwilt` (Werte siehe unten);
- Belag muss in PALM zusammenhängend von oben liegen; Belag unter Boden ist eine Lücke;
- gemischte PALM-Schichten erscheinen als Warnung mit Versiegelungsanteil.

- Katalogbeläge im selben Paket (z. B. eine Maßnahme „Belag“ mit `pflaster_standard`) haben keine eigenen
  Schichten. Sobald der Treiber `pavement_subsurface_pars` enthält, setzt PALM für jede Belagfläche
  `nzt_pavement` auf die unterste Bodenschicht und übernimmt nur definierte Werte; eine Zelle ganz ohne
  Werte behält λ = 0, der Lauf bricht im Spinup ab (SIGFPE in `lsm_timestep`;
  `land_surface_model_mod.f90`, Z. 3217–3263 und 5992,
  [PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101)). Der Treiber füllt diese Zellen
  daher mit PALMs Vorgabeaufbau ihres `pavement_type` (`palm:belagaufbau:<typ>` der Materialdatenbank);
  der Bericht nennt die Anzahl (`belag_unterbau_ergaenzt`). Gilt ab 22.11.2026; ältere Fälle mit
  Belagmaßnahmen auf ENVI-met-Paketen neu bauen.

Die Schichtung verändert dünne Beläge: 4 cm Beton (`0200PP`) werden in PALM zu 3 cm Belag,
weil die PALM-Schicht 3–7 cm nur zu 25 % versiegelt ist. Der Bericht nennt jeden solchen Fall.

**Bodenhydraulik: PALM-Bodenklassen.** Für natürliche Bodenschichten gilt die ganze Bodenklasse
aus PALMs `soil_pars` ([PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101)):
van-Genuchten-Parameter, Feldkapazität und Welkepunkt (Entscheidung des Projektleiters,
12.11.2026). PALMs Feldkapazität und Welkepunkt sind der Wassergehalt bei −10 kPa und −1500 kPa
auf der eigenen Retentionskurve der Klasse (nachgerechnet: Klassen 1, 3–6 auf ±0,006; Klasse 2
„medium“ weicht ab, 0,347/0,151 in der Tabelle gegen 0,306/0,086 gerechnet). Feldkapazitäten aus
anderen Kurven (Carsel & Parrish, ENVI-met) passen nicht zu PALMs Kurven; ENVI-met setzt sie
bewusst hoch, damit Bäume genug Wasser haben. Zuordnung über die FAO-Texturklassen der
[HWSD](literatur/literatur.md#hwsd2012) (coarse: unter 18 % Ton und über 65 % Sand):

| ENVI-met | PALM-Klasse | α [m⁻¹] | l | n | Ks [m/s] | θs | FK | WP | θr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Sand `0200SD`, lehmiger Sand `0200LS` | 1 coarse | 3,83 | 1,25 | 1,38 | 6,94 · 10⁻⁶ | 0,403 | 0,244 | 0,059 | 0,025 |
| sandiger Lehm `0200SL`, Lehm `0200LE` | 2 medium | 3,14 | −2,342 | 1,28 | 1,16 · 10⁻⁶ | 0,439 | 0,347 | 0,151 | 0,010 |
| Kies/Schotter `0200GV`, Tragschicht `0200UF` | 1 coarse | 3,83 | 1,25 | 1,38 | aus `hydro_lf` | aus `ns` | 0,244 | 0,059 | 0,025 |

Gleiches gilt für die LEGACY-Kennungen `0000SD`, `0000LS`, `0000SL`, `0000LE`. Sandiger Lehm ist ein
Grenzfall (USDA-Klasse reicht über die 65-%-Sandgrenze). Bei den Projektböden bleiben
Porenvolumen und gesättigte Leitfähigkeit aus der Projektdatenbank; die frühere
Zweipunktanpassung (`<KC_DATEN>/gemeinsam/listen/vg_projektboeden.csv`) ist damit ersetzt.

**WALL (Wand und Dach).** Drei Schichten, außen zuerst (ENVI-met-Wandeditor: frei wählbare
Dicken, „Outside“ links). Je Schicht λ und ρc = Dichte · spezifische Wärme aus MATERIAL.
PALM hat vier Wandschichten: Die innerste ENVI-met-Schicht wird halbiert, Material und
Gesamtdicke bleiben gleich. Albedo und Emissivität vom äußeren Material. z0 ist PALMs eigener
Wert für Gebäudeflächen, 0,001 m (`building_pars` Parameter 18/36, in allen sieben `building_type`
gleich; `urban_surface_mod.f90`, PALM 25.10.1, [Quellstand](literatur/literatur.md#palm_source25101)).
`RoughnessLength` aus der Liste wird nur als `z0_envimet` mitgeführt und nicht übertragen: An
senkrechten Wänden geht z0 in PALM linear als relative Rauigkeit rw = z0 / 0,001 m in den
Wärmeübergang nach TUF3D ein (httc = rw·(11,8 + 4,2·Ueff) − 4, `usm_surface_energy_balance`);
der frühere Listenwert 0,02 m ergab dort etwa 20-fachen konvektiven Übergang. Auf Dachflächen
wirkt z0 über die Monin-Obukhov-Formulierung nur logarithmisch. ENVI-met selbst rechnet Fassaden in
5.9.0 standardmäßig nach DIN 6946 („new default“, Monin-Obukhov nur bis v4.4; laut Hilfetext mit eigenem,
höherem z0; Bildschirmfoto ENVI-guide, lokal `<KC_DATEN>/gemeinsam/envimet/belege/envimet_guide_5.9.0_expert_other.png`); welche Rolle
`RoughnessLength` dort spielt, ist ohne Quellcode nicht prüfbar. Der Bericht nennt je Kennung, wie viele Gebäude sie als Wand und wie viele als
Dach verwenden. Transmittiert das äußere Material (Glas), folgt eine Warnung: In PALM gehört das
zum Fensteranteil der Wand- bzw. Dachfläche. Im 2,5D-Modell hat jedes Gebäude genau eine Wand- und
eine Dachkennung; Glasdächer sind deshalb als eigene kleine Gebäude angelegt (Liebig: 57
Teilstücke mit Dach `0200G1`/`0200G2`, zusammen 167 m² in 12 Flächen, Wand jeweils `0000B2`).

**PLANT3D (3D-Bäume) → PALM-Einzelbäume über palm_csd.** Übernommen werden je Baum die
Position (Wurzelzelle, Zellmitte), Höhe (`Height`) und Kronendurchmesser (`Width`) als Geometrie
des ENVI-met-Modells (vom Projektleiter angepasst, im Bericht als Modellgeometrie ausgewiesen) sowie die Gattung aus dem lateinischen Namen (`AlternativeName`,
`Description`; erkannt gegen die Gattungen in palm_csd `tree_defaults.csv`). LAI und Kronenform
setzt `core/klimacheck_core/palm_baum.py`: zuerst aus der projekteigenen Baumbibliothek
(Literaturwerte je Gattung in der Materialdatenbank), sonst die palm_csd-Vorgabe; der
Bericht nennt jede Gattung ohne Literaturwert. Die ENVI-met-LAD-Matrix und die Pflanzenphysiologie
(A-gs, `rs_min`) werden nicht übernommen. Legacy-Bäume ohne Art erhalten Gattung „Default“, die
Form aus dem Namen („Conic“ → Kegel, „Spherical“ → Kugel). Ist eine Kennung in der Liste mehrdeutig
(mehrere Varianten, z. B. `0000PA`), ist das eine Lücke. Die Pflanzenliste darf im Format der
Plants/Greenings-Quellenmatrix (Blatt „Detailparameter“) vorliegen.

Baumbibliothek, Stand 12.11.2026: Sommer-LAI für Einzelbäume nach
[Moser-Reischl et al. 2025](literatur/literatur.md#mosereischl2025) (Tab. 3, LAI = b · BHD^a,
ausgewertet beim mittleren BHD der Stichprobe aus Tab. 1) für *Tilia cordata* (3,64),
*Robinia pseudoacacia* (3,84), *Acer platanoides* (3,03), *Prunus avium* (2,72),
*Corylus colurna* (3,05), *Carpinus betulus* (2,70), *Fagus sylvatica* (3,10),
*Gleditsia triacanthos* (1,42), *Quercus robur* (2,45); Kronenform Kugel/Ellipsoid für Linde,
Robinie und Spitzahorn nach [Franceschi et al. 2022](literatur/literatur.md#franceschi2022)
(Tab. 5). Ohne Literaturwert bisher: *Picea*, *Juglans*, *Salix*, *Malus*.

**PLANT (Säulenpflanzen) und GREENING** brauchen eine Zuordnungsliste
(`<KC_DATEN>/gemeinsam/listen/pflanzen_zuordnung.csv`, Entscheidungen des Projektleiters vom 12.11.2026) mit dem
Parameter `KC_Klasse` je Kennung, bei flächiger Vegetation zusätzlich `PALM_vegetation_type`.
Die Höhe kommt aus der Pflanzenliste. Der LAI folgt
[Pocock et al. 2010](literatur/literatur.md#pocock2010), Tab. 3 (Sommermonate):

| `KC_Klasse` | Darstellung in PALM | LAI | Messbereich |
| --- | --- | --- | --- |
| `gras` | Oberflächenvegetation, LAI → `vegetation_pars[1]` | 7,06 + 4,05 · log₁₀ h | h 0,05–1,45 m |
| `halbnatuerlich` | Oberflächenvegetation, LAI → `vegetation_pars[1]` | 4,31 + 3,33 · log₁₀ h | h 0,05–1,70 m |
| `hecke_alt` (alt, jährlich geschnitten) | aufgelöste LAD-Säule, LAD = LAI/h | 10,27 − 0,58 · s | s 1,5–5,5 m |
| `hecke_neu` (2–20 Jahre) | aufgelöste LAD-Säule, LAD = LAI/h | 2,54 + 1,34 · s | s 1,0–3,0 m |
| `gehoelz` (Baumbestand, z. B. Ufergehölz) | palm_csd-Vegetationsfläche (`vegetation_height`, `lai`, `vegetation_type`) | frei: Parameter `LAI` | – |

Für `gehoelz` stehen in der Zuordnungsliste `LAI` (m²/m², Pflicht, kein Vorgabewert) und
`PALM_vegetation_type`; die Höhe kommt aus der Pflanzenliste, optional überschrieben durch
`Hoehe_PALM` (m). Die ENVI-met-Kennung bleibt eine Säulenpflanze; in PALM wird sie zur
Vegetationsfläche, deren senkrechtes LAD-Profil palm_csd setzt ([Markkanen et al. 2003](literatur/literatur.md#markkanen2003),
`lad_alpha`/`lad_beta` der palm_csd-Einstellungen, für alle Flächen gleich). Kronenansatz und
Dichteprofil der ENVI-met-Säule werden daher nicht übertragen, nur Höhe und LAI. Richtwerte für
sommergrüne Laubbaumbestände in Europa nach [Iio & Ito 2014](literatur/literatur.md#iio2014)
(Gattungen Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia; 233 Werte,
auf halbe Gesamtblattfläche normiert): 25. Perzentil 4,5, Median 5,7, 75. Perzentil 6,9.

s = Höhe + halbe Breite. Der Hecken-LAI bezieht sich auf die senkrechte Projektion der Hecke
(dort um 10 % Holzanteil reduziert). Die Vorzeichen der Steigungen fehlen im Textauszug des
Artikels; sie sind an Tab. 1 geprüft (mittlere alte Hecke 4,1 m hoch, 3,6 m breit → 6,85,
Tab. 1: 6,8; neue Hecke 1,9 m, 1,3 m → 5,96, Tab. 1: 5,9). Annahmen: konstante LAD über die
Höhe (Pocock gibt kein Profil); die Heckenbreite je Zelle ist der kürzere zusammenhängende Lauf
gleicher Kennung in Zeile bzw. Spalte des INX-Gitters; außerhalb des Messbereichs gilt der LAI am
Bereichsrand (keine Extrapolation), der Bericht zählt diese Zellen. Liebig-Modell, Median der
Zellen: dichte Hecken (`hecke_alt`) LAD 9,1 / 4,3 / 1,8 m²/m³ bei 1 / 2 / 4 m Höhe, lichte
(`hecke_neu`) 5,9 / 3,3 / 1,6 m²/m³. Efeu als Bodendecker hat keine eigene Quelle und läuft als
`halbnatuerlich`.

GREENING mit `KC_Klasse` `gruendach_extensiv` bzw. `gruendach_intensiv` wird zur Dachbegrünung des
Kerns (`gruen_dach` = 1, `gruen_dach_art` = 2 bzw. 1) mit den PALM-Vorgaben; Substrat und Pflanze
aus ENVI-met werden nicht übertragen und im Bericht genannt. Verwendete Kennungen dieser Klassen sind Lücken,
bis die Pflanzenliste vorliegt.

GREENING (ENVI-met 5.9, Begrünungseditor) besteht aus einer PLANT-Kennung mit Pflanzendicke
(z. B. 0,30 m) und optional einem Substrat aus drei SOIL-Schichten mit frei wählbaren Dicken,
geordnet von der Pflanze zur Wand bzw. zum Dach (Beispiel `0100FU`: 5 cm `0200SL`, 5 cm `0200SL`,
5 cm `0200SY`). Übertragen wird davon nur die Art der Dachbegrünung (siehe oben).

## Freie Quellen der Parameterliste

Die Korrekturliste `<KC_DATEN>/gemeinsam/listen/material_quellen.csv` (Datenstatus „Korrektur“, Stand 12.11.2026)
ersetzt Werte der Materialliste durch Werte mit freier Quelle; der Bericht nennt jede Ersetzung.
Baustoffwerte stammen vorrangig aus dem Datensatz von [Johra 2021](literatur/literatur.md#johra2021)
(CC BY-SA 4.0), der je Wert die Primärquelle nennt; fehlt dort ein Material, aus der
[SEAI-Tabelle](literatur/literatur.md#seai_deap), [AccuRate](literatur/literatur.md#nathers_accurate)
oder [IES VE](literatur/literatur.md#iesve_tabelle6), für Abdichtungen aus
[ubakus](literatur/literatur.md#ubakus_bitumen).

| Kennung | Material | λ [W/(m·K)] | ρ [kg/m³] | c [J/(kg·K)] bzw. ρc [MJ/(m³·K)] | Quelle |
| --- | --- | --- | --- | --- | --- |
| SOIL `0200AB` | Asphalt | 0,82 | – | ρc 1,94 | PALM `pavement_type` 2 |
| SOIL `0200BA`, `0000BA` | Basalt | 3,5 | 2850 | 1000 | Johra: ISO 12524 |
| SOIL `0200GR` | Granit | 2,8 | 2600 | 1000 | Johra: ISO 12524 |
| SOIL `0200ZB`, `0000ZB` | Beton | 1,65 | 2200 | 1000 | Johra: ISO 12524 |
| SOIL `0200BR` | Klinker | 1,1 | 2100 | 840 | Johra: IEA Annex 14 |
| SOIL `0200WD`, `0000WD` | Holz (Kiefer) | 0,12 | 450 | 1880 | Johra: IEA Annex 14 |
| SOIL `0200SY` | Polystyrol | 0,037 | 30 | 1470 | Johra: IEA Annex 14 |
| SOIL `0200MB` | Mineralgemisch (Näherung) | 0,96 | 1800 | 1000 | IES VE, stone chippings |
| MATERIAL `0000B2` | gebrannter Ziegel | 0,398 | 1612 | 840 | Johra: Messung Aalborg; c IEA Annex 14 |
| MATERIAL `0200B3` | Vollziegel | 1,1 | 2100 | 840 | Johra: IEA Annex 14 |
| MATERIAL `0200C2` | Porenbeton | 0,21 | 600 | 1000 | Johra: CSTB RT 2012 |
| MATERIAL `0200CE` | Faserzement | 0,45 | 1800 | 933 | SEAI; c aus AccuRate-ρc 1,68 |
| MATERIAL `0200G2` | Plexiglas | 0,18 | 1180 | 1500 | Johra: ISO 12524 |
| MATERIAL `0200IN` | Dämmung (Steinwolle) | 0,036 | 140 | 840 | Johra: IEA Annex 14 |
| MATERIAL `0200R1`, `0200RD` | Tondachziegel | 1,0 | 2000 | 840 | SEAI; c IEA Annex 14 |
| MATERIAL `0200UA` | Schiefer | 2,2 | 2400 | 1000 | Johra: ISO 12524 |
| MATERIAL `0200ST`, `020BST`, `020DST`, `020RST` | Stahl | 45 | 7800 | 480 | Johra: IEA Annex 14 |
| MATERIAL `0203AB`, `020FGM`, `020FWM` | Bitumen-Dichtbahn | 0,23 | 1100 | 1000 | ubakus: ISO 10456 |

Bitumenbahn: ubakus-Datensatz „Dichtbahn, Bitumen“ (Schweißbahn, Daten nach DIN EN ISO
10456:2010-05, konservativer Mittelwert). Zum Vergleich: [IBO](literatur/literatur.md#ibo_abdichtungen)
führt die Polymerbitumen-Dichtungsbahn mit 0,17 W/(m·K); gemessen an bitumengetränkter Dachpappe
sind es 1496 J/(kg·K) trocken bei 20 °C ([FSRI](literatur/literatur.md#fsri_dachpappe)), ein anderes
Produkt (699 kg/m³).

Unverändert und bestätigt: Glas `0200G1` (1,0 / 2500 / 750, Johra: ISO 12524), PVC `0200PV`
(0,19 / 1200 / 1470, Johra: IEA Annex 14).

**Tartan und Kunstrasen.** Die ENVI-met-Profile `0201TT` (4 cm Beton) und `0201KR` (7 cm Holz)
bildeten den Aufbau nicht ab. Neu (ENVI-met-Datei `<KC_DATEN>/gemeinsam/envimet/tartan_kunstrasen_korrektur.edb`,
gleiche Werte in der Korrekturliste), Belagswerte aus PALMs `pavement_type` 13/14 mit den dort
genannten Quellen; Schichtdicken sind Annahmen:

| Profil | Aufbau | Albedo | Emissivität |
| --- | --- | --- | --- |
| `0201TT` Tartan | 2 cm `0201TA` (λ 0,12, ρc 2,12; Heldens 2010), 8 cm Asphalt `0200AB`, 20 cm `0200UF` | 0,31 | 0,91 |
| `0201KR` Kunstrasen | 3 cm `0201KS` (λ 0,42, ρc 0,63; Yaghoobian et al. 2009), 3 cm Elastikschicht `0201EL` (λ 0,10, ρc 0,378; Zellgummi, Johra: ISO 12524), 24 cm `0200UF` | 0,08 | 0,95 |

**Albedo, Emissivität, Kies-Hydraulik (21.11.2026).** Für PALM gelten nur PALM-Werte und freie
Literatur; ENVI-met-Datenbankwerte werden nicht übertragen. Grund: ENVI-met und PALM sind
unterschiedlich kalibriert, und ob ENVI-met seine Datenbankwerte intern anpasst, ist ohne Quellcode
nicht prüfbar. Rangfolge je Wert: passende PALM-Klasse
([PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101), `pavement_pars`, `albedo_pars`,
`vegetation_pars`, `building_pars`, mit den dort im Code genannten Quellen), sonst Messwerte nach
Material und Farbe aus [Kotthaus et al. 2014](literatur/literatur.md#kotthaus2014), Tab. C.1
(Breitband-Albedo 300–2500 nm, Emissivität 8–14 µm; Mittel über die genannten Proben), sonst die
nächste PALM-Klasse mit dem Vermerk „PALM-Klasse, Material nicht gemessen“:

| Kennung | Fläche | Albedo / Emissivität | Herkunft |
| --- | --- | --- | --- |
| PROFILE `0200ST` | Asphaltstraße | 0,08 / 0,95 | PALM Asphalt (Masson et al. 2002; Oke 1987) |
| PROFILE `0200PG`, `0200U7`, `0200PE` | Betonpflaster grau, mit Splitt, durchlässig | 0,25 / 0,93 | PALM Pflastersteine (Oke 1987; Göttsche & Hulley 2012) |
| PROFILE `0200PP` | Betonbelag | 0,35 / 0,90 | PALM Beton (Yaghoobian et al. 2009) |
| PROFILE `0200PL` | Betonpflaster hell | 0,42 / 0,95 | Kotthaus C006, Beton weiß |
| PROFILE `0200WD` | Holzdielen | 0,20 / 0,90 | PALM Holz (Roberts et al. 2006; Oke 1987) |
| PROFILE `0200GS` | Granitpflaster | 0,40 / 0,91 | Kotthaus G001–G005 |
| PROFILE `0200U3` | Natursteinpflaster rot | 0,37 / 0,92 | Kotthaus Sandstein S001/S003/S005 |
| PROFILE `0200KG` | Klinkerpflaster gelb | 0,43 / 0,96 | Kotthaus B014 |
| PROFILE `0200BA` | Basaltpflaster | 0,30 / 0,95 | PALM-Klasse sett (Albedo eigene Schätzung in PALM, nicht gemessen; ε Mandanici et al. 2016) |
| PROFILE `0200U5` | Basaltsplitt | 0,12 / 0,92 | PALM Kies (Masson et al. 2002; Göttsche & Hulley 2012) |
| PROFILE `0200LG`, `0201GR`, `0200U4` | heller Kies, wassergebundene Decke | 0,12 / 0,92 | PALM-Klasse Kies, Material nicht gemessen |
| PROFILE `0200LO`, `0200SD`, `0200SL` | offener Boden | – / 0,94 | PALM `vegetation_type` 1 |
| MATERIAL `0000B2` | Backstein | 0,33 / 0,94 | Kotthaus B004/B011/B013 (Ziegelton rot) |
| MATERIAL `0200R1` | Dachziegel Terrakotta | 0,20 / 0,94 | Kotthaus R001/R004/R010/R012/R013 (Keramik rot) |
| MATERIAL `0200RD` | Dachziegel dunkel | 0,16 / 0,92 | Kotthaus R007 |
| MATERIAL `0200UA` | Schiefer | 0,12 / 0,92 | Kotthaus L001u/L001d |
| MATERIAL `0203AB` | Bitumenbahn dunkel | 0,07 / 0,93 | Kotthaus A007 |
| MATERIAL `0200PV` | PVC-Dachbahn | 0,43 / 0,93 | Kotthaus V002 (hellgrau) |
| MATERIAL `020DST` | Stahlblech dunkel lackiert | 0,12 / 0,94 | Kotthaus Z005 |
| MATERIAL `0200PL` | Putz | 0,30 / 0,93 | PALM-Klasse bright facade, nicht gemessen; ε PALM-Wand |
| MATERIAL `020FGM`, `020FWM`, `0200CE` | Flachdach grau/weiß, Faserzement | 0,30 / 0,93 | PALM-Klasse roof bright, nicht gemessen; ε PALM-Dach (`building_type` 5) |
| MATERIAL `0200ST`, `020BST`, `020RST` | Stahl blank | 0,15 / 0,70 | PALM-Klasse metal (Oke 1987; Mandanici et al. 2016), nicht gemessen |
| SOIL `0200GV`, `0200UF` | Kies, Tragschicht | Ks 6,94 · 10⁻⁶ m/s, θs 0,403 | PALM-Klasse coarse, nicht gemessen |

Damit verschwinden Unterschiede der ENVI-met-Modelle, die keine Messung stützt (z. B. weiß/grau bei
Flachdächern). Werkzeug und Rückweg liegen lokal bei den ENVI-met-Daten:
`<KC_DATEN>/gemeinsam/envimet/listen_palm_literatur_2026-11-21.py` schreibt die Zeilen (Datenstatus
„Korrektur“, Quellenspalte mit ENVI-met-Ausgangswert) in `material_quellen.csv`;
`rueckuebertrag_2026-11-21.csv` daneben nennt je Wert ENVI-met-Wert, PALM-Wert, Art (PALM, Literatur,
PALM-Klasse) und Quelle, für eine Übertragung zurück in die ENVI-met-Projektdatenbank.

## Rückübertrag in die ENVI-met-Projektdatenbank

Einträge der Projektdatenbank überschreiben gleichnamige Einträge der Systemdatenbank (Angabe des
Projektleiters). `<KC_DATEN>/gemeinsam/envimet/projectdatabase.edb` enthält deshalb seit 12.11.2026 alle Korrekturen,
die ENVI-met-Fehler beheben, unter der ursprünglichen Kennung (Gruppe „Projekt | Korrektur
2026-11-12“; Vorstand: `projectdatabase_vor_korrektur_2026-11-12.edb`):

- SOIL `0200BA`, `0000BA`, `0200GR`, `0200ZB`, `0000ZB`, `0200BR`, `0200WD`, `0000WD`, `0200SY`,
  `0200MB` (λ, ρc) und neu `0201TA`, `0201KS`, `0201EL`;
- MATERIAL `0000B2`, `0200B3`, `0200C2`, `0200CE`, `0200G2`, `0200IN`, `0200R1`, `0200RD`,
  `0200UA`, `0200ST`, `020BST`, `020DST`, `020RST`, `0203AB`, `020FGM`, `020FWM`, `0200PL`, `0200CO`
  (λ, ρ, c; Albedo und Emissivität unverändert);
- PROFILE `0201TT`, `0201KR` (Aufbau wie oben), `0201GR` (durchlässiger Kies wie `0200LG` statt
  versiegeltem Basalt; Albedo 0,38 wie `0200LG`, Annahme) und `0200TL` (Emissivität 0,7 → 0,9 wie
  das Standardprofil `0200SL`);
- WALL `02KSWA`, `02KSDA` (Schul-/Bürobauteile, siehe unten);
- PLANT3D `02KPAL` (Silberpappel unter eindeutiger Kennung, siehe unten).

Nicht übertragen werden PALM-Werte: Bodenhydraulik (van Genuchten, Feldkapazität, Welkepunkt) und
der Asphalt nach PALM (`0200AB` bleibt bei den ENVI-met-Werten, die plausibel sind). Geprüft:
Alle Kennungen des Liebig- und des Stonemill-Modells sind in System- oder Projektdatenbank
vorhanden, ebenso alle Schichten der verwendeten Profile und Wände. Die Materialkorrekturen
wirken im Liebig-Modell über die gleichen Kennungen; geändert wurden dort nur Ursprung und Gras
auf Belag (Abschnitte „Lage und Drehung“, „Standortpaket“).

Nachvollzug (lokal, nicht versioniert, weil die Datenbanken ENVI-met-Inhalte tragen):
`<KC_DATEN>/gemeinsam/envimet/README_envimet_korrektur.md` nennt alte und korrigierte Dateien mit Prüfsummen. Die
Skripte `projektdb_korrektur.py`, `stonemill_korrektur.py` und `inx_korrektur.py` dort erzeugen die korrigierten
Dateien byte-gleich. `inx_rueckpruefung.py` prüft beide Modelle samt Schichten gegen die
Projektdatenbank: Stand 12.11.2026 ohne Fehler (korrigierte INX: Liebig 48, Stonemill 45 wirksame
Korrekturwerte). `inx_korrektur.py` setzt Ursprung und Gras auf Boden.

## Stonemill

`<KC_DATEN>/projekte/steinmuehle/eingaben/historie/stonemill.inx` (2-m-Gitter 157 × 145 × 25): Alle 36 Gebäude hatten Wand und Dach
`000000` (ENVI-met-Vorgabewand), keines ist begrünt. `stonemill_korrigiert.inx` (jetzt `<KC_DATEN>/projekte/steinmuehle/eingaben/`) weist
ihnen Bauteile nach dem Referenzgebäude für Nichtwohngebäude zu
([GModG Anlage 2](literatur/literatur.md#gmodg_anlage2), Raumtemperatur ≥ 19 °C: Außenwand
U = 0,28, Dach U = 0,20 W/(m²K)) und setzt die Modellvorgaben `commonWallMaterial`/
`commonRoofMaterial` ebenso; die Prüfsumme im Kopf steht wie im Liebig-Modell auf 0.

| Kennung | Aufbau (außen → innen) | U [W/(m²K)] |
| --- | --- | --- |
| `02KSWA` Außenwand | 1 cm Putz `0200PL`, 12 cm Steinwolle `0200IN`, 18 cm Beton `0200CO` | 0,28 |
| `02KSDA` Flachdach | 1 cm Bitumenbahn `020FGM`, 18 cm Steinwolle `0200IN`, 20 cm Beton `0200CO` | 0,19 |

Die Außenwand entspricht dem Aufbau der ENVI-met-Vorgabewand mit korrigierter Dämmung. Putz und
Beton haben jetzt Werte mit Quelle ([Johra 2021](literatur/literatur.md#johra2021): plaster 1,
CSTB; medium concrete 3, ISO 12524). Für den Adapter liegen die alten Werte der Vorgabewand in
`<KC_DATEN>/gemeinsam/listen/default_wand_000000.csv`.

Die Baumsäulen `0000SM` (20 m, sehr dicht), `0000BS` (20 m, mitteldicht) und `0000T0` (10 m,
mitteldicht) sind das Ufergehölz der Lahn (Weide, Buche u. a.; Angabe des Projektleiters). Sie
bleiben in ENVI-met Säulenpflanzen und laufen im Adapter als `gehoelz` mit LAI 6,9 (sehr dicht,
75. Perzentil) bzw. 5,7 (mitteldicht, Median) und PALM-Vegetationstyp 17 (Mischwald). 20 der 78
Zellen von `0000BS` liegen auf `0200WW` (Wasser). Der 3D-Baum `0000PA` ist in der
ENVI-met-Systemdatenbank doppelt vergeben (Silberpappel und Palme). Die Silberpappel steht deshalb
als `02KPAL` in der Projektdatenbank (Kopie von „LEGACY: Populus Alba“, 7 m hoch, 5 m breit), und
das korrigierte Modell verwendet diese Kennung (Entscheidung des Projektleiters). Damit wird das
Stonemill-Modell vollständig übersetzt (36 von 36); für *Populus* gibt es noch keinen Literatur-LAI
in der Baumbibliothek.

Wirksamkeit der Korrekturen in beiden Modellen: [Beispielrechnung](envimet-wirksamkeit.md).

## INX-Leser

`site/gemeinsam/scripts/envimet_inx.py` liest Kopf, Gitter (`grids-I/J/Z`, `dx`, `dy`,
`dz-base`, Teleskop), `modelRotation`, Ursprung `realworldLowerLeft_X/Y` mit EPSG, Gelände,
`buildings2D` (`zTop`, `zBottom`, `buildingNr`), `ID_plants1D`, `ID_soilprofile`,
`Buildinginfo` (Wand-, Dachmaterial, Begrünung) und `3Dplants`. Die erste Textzeile einer
Matrix ist der Nordrand; der Leser liefert Felder `[j, i]` mit j = 0 im Süden. Geprüft am
Liebig-Modell: Mit dieser Lesart steht 1 von 87 Bäumen auf einer Gebäudezelle, ohne Umkehr 28.

`PROFILE/000000` steht in ENVI-met für das Standard-Bodenprofil „Loamy Soil“ (Angabe des
Projektleiters); der Adapter übersetzt es als `PROFILE/0200LO` (`--standardprofil` ändert das).

Gebäudeeinträge ohne Zelle im Gitter werden ignoriert und im Bericht gezählt. 3D-Gebietsdateien
(`isFull3DDesign`) werden abgelehnt.

## Lage und Drehung

`site/gemeinsam/scripts/envimet_lage.py` passt die 3D-Pflanzen einer INX über gleiche Kennungen
starr (Drehung und Verschiebung, ohne Maßstab) auf georeferenzierte Punkte einer GeoPackage ein.
Ausgabe: Drehung im Uhrzeigersinn, Weltlage der Modellecke (i = 0, j = 0), Restabstände. Mit
`--flaechen` zählt es, wie viele INX-Gebäudezellen in Referenzflächen liegen, einmal mit
`realworldLowerLeft` und einmal mit dem eingepassten Ursprung.

Liebig (`base-liebieg-1m_v6_try.inx` gegen `liebig_cleanup.gpkg`, 12.11.2026):

| Größe | Wert |
|---|---|
| eingepasste Bäume | 87 |
| Drehung im Uhrzeigersinn | 74,23° (`modelRotation` 74,23) |
| Restabstand Median / P90 / max | 0,40 / 0,54 / 0,66 m |
| Modellecke i = 0, j = 0 (EPSG:25832) | 483443,09 / 5628169,85 |
| `realworldLowerLeft` (EPSG:32632) | 483456,91 / 5628162,50 |
| Versatz | 15,6 m, im Modell (+10,8 m; +11,3 m) |
| INX-Gebäudezellen in `roof_sources`, mit `realworldLowerLeft` | 32 % |
| INX-Gebäudezellen in `roof_sources`, eingepasst | 86 % |

Damit gilt: Positive `modelRotation` dreht im Uhrzeigersinn wie PALM-`rotation_angle`, mit gleichem
Vorzeichen. −74,23° passt nicht (Restabstand über 180 m). `realworldLowerLeft` ist aber nicht die
Weltlage der Modellecke. Der Unterschied zwischen EPSG:32632 und EPSG:25832 erklärt die 15,6 m
nicht, eine Drehung um die Gebietsmitte ebenfalls nicht. Für den statischen Treiber gilt der
eingepasste Ursprung. Bäume und Dächer der GeoPackage sind realweltlich richtig verortet; die Lage vom Projektleiter manuell bestätigt (Angabe 21.11.2026).

Seit 14.11.2026 schreibt `envimet_standort.py` eine INX-Lage in EPSG:32632 (ohne `--lage`) als
EPSG:25832 mit unveränderten Zahlen. Grundlage ist die EPSG-Transformation 1149 („ETRS89 to WGS 84 (1)“):
Verschiebung null, Genauigkeit 1 m. Beide Abbildungen sind UTM-Zone 32 mit gleichen Parametern. Der
Bericht nennt die Umstellung (`epsg_inx`).

Gegenprobe mit OpenStreetMap ([OSM über Overpass](literatur/literatur.md#osm_overpass2026),
12.11.2026, 115 Gebäude im Gebiet): Drei von vier geprüften Dachflächen aus `roof_sources` liegen ohne Verschiebung zu 71 bis
92 % in OSM-Gebäuden. Die vierte fehlt in OSM. Die GeoPackage ist also realweltlich verortet;
falsch ist nur `realworldLowerLeft` der INX. Die korrigierte INX
(`base-liebieg-1m_v6_try_korrigiert.inx`, siehe `<KC_DATEN>/gemeinsam/envimet/README_envimet_korrektur.md`) trägt den
eingepassten Ursprung. Rest: Die Rasterschichten (Boden, Gebäude) passen mit weiteren rund
1,5 m Verschiebung noch besser zur GeoPackage als die Bäume (Übereinstimmung Boden 77 → 95 %),
das liegt im Bereich der Rasterung.

## Standortpaket

`site/gemeinsam/scripts/envimet_standort.py` baut aus INX und Parameterliste ein Standortpaket
([Vertrag](../spec/standortpaket.md)); `--ziel` schreibt es (braucht rasterio), ohne `--ziel` wird
nur gebaut und mit `core.standort.pruefe` geprüft.

Für die gepflegten Standorte steht der vollständige Aufruf als Standortrezept im Projektordner
(`<KC_DATEN>/projekte/<projekt>/basis/standort.json`, [Ablage](ablage.md)) und wird mit
`site/gemeinsam/scripts/standort_bauen.py` ausgeführt. Der Läufer bricht ab, ohne das Ziel zu
berühren, wenn eine Eingabe fehlt oder `pruefe` Befunde meldet. Er schreibt in einen Nachbarordner,
legt das alte Paket nach `<eltern>/.sicherung/<ordner>_<Zeitstempel>` und tauscht erst dann; ins
Paket kommen `rezept.json` (mit Commit), `eingaben.sha256` und `bericht.json`. `--trocken` baut und
prüft nur und nennt die Eingaben, die sich seit dem letzten Paket geändert haben.

| Teil | Regel |
|---|---|
| Lage | Modellecke und Drehung aus `--lage` (envimet_lage.py), sonst `realworldLowerLeft` und `modelRotation`; Raster in Kartenorientierung (Zeile 0 = Modell-Nordrand) |
| Boden | je Kombination aus Profil und flächiger Pflanze ein Paket-Code ab 101 in `materialien.json` |
| Belag | Basistyp `pavement_type` 1; Schichten, Albedo, Emissivität aus dem Profil; z0 PALM-Vorgabe des Typs |
| natürlicher Boden | ohne Pflanze `vegetation_type` 1 (nackter Boden) mit Profil-Albedo und -Emissivität; mit flächiger Pflanze oder unter Gehölz deren `vegetation_type` und LAI, Albedo und Emissivität des Vegetationstyps (die Profil-Emissivität gilt dem Boden, nicht der Pflanze; nur als `emissivity_envimet` mitgeführt) |
| unter Gehölzbestand | kurzes Gras (`vegetation_type` 3), Annahme |
| Basistyp Boden | `soil_type` 2; die Schichtwerte kommen aus der Liste |
| Profil fehlt oder `000000` | Standardprofil `0200LO` (Annahme) |
| Albedo 0 im Profil | keine Vorgabe (PALM-Wert des Basistyps) |
| Wasser | `water_type` 1, Emissivität und z0 PALM-Vorgabe (Profilwert nur als `emissivity_envimet`); Pflanzen darauf entfallen, ein Gehölzbestand darüber bleibt |
| flächige Pflanze auf Belag | nicht übertragbar, Warnung; in den INX korrigiert (unten) |
| Hecke | `veg_typ` 2, Höhe, LAD nach Pocock et al. (2010) |
| Gehölz | `veg_typ` 3, Höhe, frei belegter LAI |
| Gebäude | Höhe `zTop`; je WALL-Kennung ein Gebäudesatz mit 4 Schichten; Fensteranteil 0, bei transmittierendem Außenmaterial (Glasdach) 1; nennt die Liste `Fensteranteil` und `Fenster_WALL`, gilt dieser Anteil. Fensterflächen sind immer PALM-Fenster des `building_type` (`fenster_palm_vorgabe`); die ENVI-met-Glaswand steht nur als `fenster_envimet` im Satz |
| Begrünung | Dachbegrünung aus GREENING; Fassadenbegrünung wird nicht übertragen |
| Bäume | PLANT3D → `pflanzen.json` in Weltkoordinaten |

Flächige Pflanzen auf Belag: Im Liebig-Modell standen 6576 Zellen Gras und Kraut auf `0200PP`
(4 cm Beton über Boden), dazu 4 Zellen auf `0200PG` und `0200WD`. Die Flächen sind von Hand
erfasst. Entscheidung Projektleiter 12.11.2026: Gras auf Boden. Die korrigierten INX tragen dort
`0200SL`, den Boden unter dem Beton von `0200PP` (Liebig 6576 Zellen, Stonemill 4).

Fenster: Die 2,5D-INX führt je Gebäude eine Wandkennung und keinen Fensteranteil. Im
Liebig-Modell trugen alle 4298 Gebäude die Backsteinwand `0000B2`. Entscheidung Projektleiter
12.11.2026: 20 % Fenster. Die korrigierte INX trägt dafür die eigene Kennung `02KB20`. In der
Projektdatenbank besteht sie aus dem Mischmaterial `02KBGM` (80 % Backstein `0000B2`, 20 % Glas
`0200G1`, flächengewichtet; U_eff 1,615 W/(m²K), Transmission 0,18), damit ENVI-met sich
näherungsweise wie mit Fenstern verhält. `<KC_DATEN>/gemeinsam/listen/fenster_zuordnung.csv` gibt ihr für den
PALM-Übertrag getrennt Backstein `0000B2`, `Fensteranteil` 0,2 und
`Fenster_WALL` `0200G1` (Wärmeschutzglas, Transmission 0,9). PALM setzt `building_fraction`
Wand 0,8 und Fenster 0,2 in Erd- und Obergeschoss. Die Fensterflächen sind seit 21.11.2026
PALM-Fenster des `building_type` (KAM-Pakete: Typ 5 „office 1951–2000“ aus dem Katalog: vier Schichten
zusammen 8 cm, λ 0,19 W/(m·K), ρc 1,736 MJ/(m³·K), Transmissivität 0,65, Albedotyp 37 (0,12),
Emissivität 0,87; `urban_surface_mod.f90`, `usm_define_pars`). Die ENVI-met-Glaswand `0200G1` ist
massives Glas ohne Scheibenzwischenraum (3 cm, λ 1, Transmission 0,9, Albedo 0,05): als PALM-Fenster
hätte sie einen etwa sechsmal kleineren Wärmedurchlasswiderstand der Schichten als PALMs Verglasung,
also eine Einfachscheibe. Ohne Innenraummodell verlässt die durchgelassene Kurzwelle die Energiebilanz
der Fläche (`usm_wall_heat_model`). Gleiches gilt für Glasdächer (Fensteranteil 1).

Ergebnis 12.11.2026 (korrigierte INX, ohne Befund von `pruefe`):

| Modell | Gitter | Bodensätze | Gebäudesätze | Gebäudezellen | Hecke | Gehölz | Bäume |
|---|---|---|---|---|---|---|---|
| Liebig | 162 × 329, 1 m, 74,23° | 20 | 15 | 12837 | 1142 | 0 | 87 |
| Stonemill | 157 × 145, 2 m, −0,39° | 15 | 2 | 2788 | 775 | 618 | 31 |

## Antrieb aus Stationsdaten und DWD

Ein Rezept, ein Aufruf:

```bash
$PY site/gemeinsam/scripts/antrieb_bauen.py <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json [--holen] [--trocken]
```

`--holen` lädt vorher mit `dwd_holen.py` die DWD-Daten nach `dwd.ordner/<Stations-ID>/`: Die Station
ist die nächste zur INX-Lage, die den Zeitraum (ein Tag vor dem ersten Tag bis zum letzten, UTC) in
allen Produkten (`solar`, `air_temperature`) laut den DWD-Stationslisten abdeckt; `dwd.station_id`
legt sie fest. Abgelegt werden die ZIPs unverändert, die Stationslisten, die Beschreibungs-PDFs sowie
`herkunft.json` (URL, Last-Modified, sha256, Abrufzeit je Datei) und `HERKUNFT.md`. Ohne `--holen`
nimmt der Läufer die im Rezept genannten ZIPs oder, wenn keine genannt sind, `herkunft.json` aus
`dwd.ordner`. Der Abruf läuft auf dem eigenen Rechner; die Arbeitsumgebung des Assistenten erreicht
opendata.dwd.de nicht.

Das Rezept nennt Stationsexport, INX, SIMX-Vorlage, Tage, Mindestwind, Richtung und die DWD-Station
mit ihren Rohdaten-ZIPs. `antrieb_bauen.py` prüft die Eingaben, baut in einen Nachbarordner, sichert
das alte Ergebnis nach `.sicherung/` und tauscht dann, wie `standort_bauen.py`. Ins Ergebnis kommen
die FOX, `_full.simx` (Full Forcing), `_simple.simx` (24 Stundenwerte TAir/Qrel), `_antrieb.json`
für `fall_bauen.py --antrieb`, das Protokoll aller Stundenwerte sowie `rezept.json`,
`eingaben.sha256` und `HERKUNFT.md`.

| Größe | Quelle | Regel |
|---|---|---|
| Temperatur, Feuchte, Wind | Stationsexport (Stundenmittel) | Wert zur vollen Stunde = Mittel der beiden angrenzenden Stundenmittel; Wind mindestens `wind_min`, Richtung fest |
| Zeit | Station UTC+`station_utc`, Modell aus `locationTimeZone_Longitude` der INX | DWD-Daten sind UTC |
| Globalstrahlung, diffus, langwellig | DWD 10 min `solar` (DS_10, GS_10, LS_10; J/cm², vorangegangene 10 min) | W/m²-Mittel über [h−30 min, h+30 min); swDif = DS, swDir = GS − DS (horizontal), lwRad = LS; `forceRadClouds` 1 |
| Luftdruck | DWD 10 min `air_temperature` (PP_10, hPa, Stationshöhe) | Wert zur vollen Stunde; für Feuchteumrechnung und `pProfile` |
| Wolken | – | −999 wie in `try2015.FOX` |

Die Rohdaten liegen unverändert in `<KC_DATEN>/gemeinsam/dwd/<Stations-ID>/`, mit Prüfsummen in `herkunft.json`
und den Beschreibungs-PDFs des DWD, aus denen die Spaltenbedeutung stammt; `dwd_cdc.py` liest die ZIPs direkt und bricht bei falscher
Stations-ID oder fehlendem Wert (−999) im gebrauchten Fenster ab. Für Steinmühle (26./27.06.2026)
liegt die nächste DWD-Station mit Strahlung, 01639 Gießen/Wettenberg, 20,4 km von der INX-Lage
entfernt; die Tagessummen der FOX stimmen mit den 10-min-Summen überein (28,70 und 26,84 MJ/m²).
Beide Tage waren dort nicht wolkenlos: am 26.06. ab etwa 14:20 UTC, am 27.06. um 06:40 und
13:30–15:00 UTC.

`swDir` horizontal: Die [ENVI-met-Onlinedokumentation](literatur/literatur.md#envimet_doku_atmosphere) beschreibt nur die Ausgabe (dort ist die direkte
Kurzwelle normal zur Sonne, diffus und reflektiert horizontal), nicht die FOX-Eingabe. Geprüft ist
deshalb an `try2015.FOX` (`<KC_DATEN>/gemeinsam/klima/try/`): `swDir` wächst dort mit der Sonnenhöhe (größter Wert 136 W/m²
unter 10°, 828 W/m² bei 60–70°; Sonnenhöhe für 50,8° N, 8,77° O, Wert für die Stunde vor dem
Stempel), ist also Direktstrahlung auf die Horizontale; als Normalstrahlung lägen klare Werte schon
bei tiefer Sonne bei einigen hundert W/m². Die DWD-Kette schreibt dieselbe Größe, und so wird es auch in Studien gemacht:
[Eingrüber et al. 2023](literatur/literatur.md#eingrueber2023) bilden die Direktstrahlung für ENVI-met 5.0
als Global- minus Diffusstrahlung, was ebenfalls horizontal ist, ohne die Bezugsebene zu nennen. Offen bleibt, ob
`try2015.FOX` mit dem ENVI-met-Forcing-Manager erzeugt wurde; nur dann belegt sie auch, was das
Modell erwartet.

## Offen

- Erledigt 13./14.11.2026: Pakete geschrieben (`site/projekt.sh <projekt> basis`), Fälle gebaut und
  gerechnet (`kc_steinmuehle_ist_ofl_3`, LES `kc_steinmuehle_ist_3`), mit Gelände, Wasser und
  EPSG:25832. Der Fallbau rechnet bei gedrehtem Gitter die Windrichtung in den Modellrahmen um
  (geografisch − `drehung_grad`, für Antrieb und Puffer) und verschiebt den Ursprung beim Puffern
  und Zuschneiden entlang der Modellachsen; die Paket-Raster `wand_code`, `dach_code`, `veg_lad`,
  `veg_lai` werden mitgepuffert (Test: `core/tests/test_paket_materialien.py`).
- Erledigt 21.11.2026: Liebig, Lage vom Projektleiter manuell bestätigt (Angabe 21.11.2026). Offen bleibt nur, woher der Versatz von `realworldLowerLeft`
  in der INX kommt; für PALM gilt der eingepasste Ursprung.
- PALM `rotation_angle` bezieht sich auf geografisch Nord, die Einpassung auf UTM-Gitternord;
  die Meridiankonvergenz von etwa −0,2° bleibt bewusst unberücksichtigt (Begründung in
  todo-analyse (internes Archiv), Abschnitt 3).
- Erledigt 21.11.2026: Stonemill: Das Modell ist auf denselben offenen Daten aufgebaut wie OpenData Steinmühle; die Drehung (`modelRotation` −0,39°) stammt aus ENVI-met (Angabe des Projektleiters 21.11.2026).
- Mineralgemisch `0200MB` nur genähert.
