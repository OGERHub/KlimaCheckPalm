# Antrieb für PALM: Wege, Bedarf, Adapter

Stand 15.11.2026, Version 0.9.20. Analyse vor der Umsetzung, ergänzt um die ersten Adapter (TRY, eigene CSV) und die Ablage: Auf welchen Wegen lässt sich KlimaCheck
antreiben, was braucht PALM dafür in welcher Auflösung und in welchem Format, und welches Futter braucht
jeder Adapter. Gelesen wurden der PALM-Quelltext 25.10.1 (`netcdf_data_input_mod.f90`,
`nesting_offl_mod.f90`, `land_surface_model_mod.f90`, `radiation_model_mod.f90`), PALM-meteo
(`packages/dynamic_driver/palm_meteo`, README und `palmmeteo_stdplugins/`) und der KlimaCheck-Code
(`core/klimacheck_core/antrieb.py`, `validation/palm/les_tag/fall_bauen.py`, `strahlung_einfuegen.py`,
`site/gemeinsam/scripts/antrieb_bauen.py`, `station_antrieb.py`, `dwd_holen.py`). Vertiefung: [Methode
LES-Tagesgang](methode-les-tagesgang.md), Abschnitt 4; [Methodennotiz TRY](methodennotiz-antrieb-try.md);
[ENVI-met-Adapter](../envimet-adapter.md#antrieb-aus-stationsdaten-und-dwd).

## 1. Kurzfassung

| Weg | Futter | Was PALM davon sieht | Stand in KlimaCheck |
| --- | --- | --- | --- |
| 1 Idealtag (Simple Forcing) | Tmin, Tmax, rH min/max mit Uhrzeiten, Wind 10 m, Richtung, z0 | konstruierte, horizontal homogene Profile; Strahlung clear-sky | umgesetzt, in der Oberfläche |
| 2 Testreferenzjahr (TRY) | TRY-Datei der Rasterzelle (2015 oder 2045), gewählte Periode | wie 3, aber synthetische Stundenreihe; mit Windrichtung, Bedeckung und Strahlung | umgesetzt 15.11.2026: `reihe_bauen.py try` |
| 3 Eigene Messung | Stations-CSV (T, rH, Wind) mit Metadaten; DWD-Strahlung und -Druck; oder eine von Hand zusammengestellte Stunden-CSV (Ecowitt, Weather Underground, Logger) | konstruierte Profile aus gemessenen Stundenwerten; gemessene Strahlung (`external`) | umgesetzt: `antrieb_bauen.py` (Station + DWD), `reihe_bauen.py csv` (eigene CSV mit HERKUNFT.md) |
| 4 Adapter zu anderen Modellen | ENVI-met FOX/SIMX (als Quelle) | wie 3 | nur Gegenrichtung umgesetzt (KlimaCheck schreibt FOX/SIMX für ENVI-met) |
| 5 DWD-Stationsnetz (ergänzt) | nächste DWD-Station: T, rH, Wind mit Richtung, Strahlung, Druck | wie 3, mit gemessener Windrichtung | teilweise: `dwd_holen.py` holt nur Strahlung und Lufttemperatur/Druck |
| 6 Wettermodell (ergänzt) | Ausgaben von ICON, WRF oder ALADIN | echte 3D-Anfangs- und Randwerte, Windfeld, Schichtung, ggf. Strahlung | nicht umgesetzt; PALM-meteo kann es nativ |
| 7 Klimaänderung als Delta (ergänzt) | Messung oder Idealtag plus Änderungssignal (z. B. +ΔT) | wie 1 oder 3 | nicht umgesetzt |
| 8 Boden und Wasser (ergänzt) | Bodenfeuchte und -temperatur nach Tiefe, Wassertemperatur | Startwerte der Bodenschichten, Wassertemperatur | Wasser umgesetzt; Boden fest (Abschnitt 2.4) |
| 9 Schwachwind (Annahme, ergänzt) | Reihe oder Idealtag ohne Mindestwind | Wind wie gemessen, bis 0 m/s | Eingaben möglich seit 0.9.19, LES-Stabilität in Probe (Abschnitt 4.9) |

Kern der Analyse: Alle Wege außer 6 enden im selben Zwischenformat, einer stündlichen Punktreihe
(Abschnitt 3). Aus ihr konstruiert KlimaCheck die Profile mit denselben Annahmen. Die Wege
unterscheiden sich also im Futter und in dessen Herkunft, nicht in der Physik am Rand. Nur ein
Wettermodell (Weg 6) liefert eine echte dreidimensionale Atmosphäre.

## 2. Was PALM braucht

### 2.1 Drei Eingaben

| Eingabe | Inhalt | Erzeugt von |
| --- | --- | --- |
| Statischer Treiber `<fall>_static` (NetCDF, PIDS) | Gelände, Gebäude, Oberflächen, Boden- und Vegetationstypen, Bäume | `core/klimacheck_core/palm_treiber.py` aus dem Standortpaket |
| Dynamischer Treiber `<fall>_dynamic` (NetCDF, PIDS) | Atmosphäre: Anfangszustand, Randwerte über die Zeit, Bodenstart, optional Strahlung | PALM-meteo (`pmeteo`) aus `<fall>.yaml`; Strahlung danach mit `strahlung_einfuegen.py` |
| Namelist `<fall>_p3d` | Datum und Uhrzeit (`origin_date_time`), Vorlauf, Schemata (`radiation_scheme`), Wassertemperatur | `fall_bauen.py` |

Nur die LES nutzt den dynamischen Treiber (`initializing_actions = 'read_from_file'`, Offline-Nesting).
Der Oberflächenmodus rechnet nur den Vorlauf ohne Treiber (`set_constant_profiles`); die Luft folgt dort
`spinup_pt_mean` und `spinup_pt_amplitude`, die Strahlung ist immer clear-sky ([Methode](methode-les-tagesgang.md), 4.5).
Beide Werte stehen in Θ und stammen aus den Stunden Rechenbeginn − max(24 h, Vorlaufdauer) bis Rechenbeginn, beide
Enden eingeschlossen (DECISIONS 21.12., S0-4). Der Bodendruck des
Falls geht in der LES als `p_surf` an PALM-meteo, im Oberflächenmodus und in RANS als `surface_pressure` in die
Namelist; ohne ihn nähme PALM 1013,25 hPa (`modules.f90`, Z. 1014) und rechnete die Luft um ≈ 1,1 K zu warm
(S0-2).

### 2.2 Variablen des dynamischen Treibers

| Variable | Inhalt | Zeit | Raum | Quelle im PALM-Code |
| --- | --- | --- | --- | --- |
| `init_atmosphere_pt`, `_qv`, `_u`, `_v`, `_w` | Anfangszustand: potentielle Temperatur, Mischungsverhältnis, Wind | Startzeitpunkt | `lod` 1: ein Profil über `z`/`zw`; `lod` 2: 3D-Feld | `netcdf_data_input_mod.f90` |
| `ls_forcing_left_*`, `_right_*`, `_south_*`, `_north_*`, `_top_*` (je `pt`, `qv`, `u`, `v`, `w`) | Werte an den vier Seitenrändern und am Oberrand | Zeitachse `time` (s ab `origin_date_time`) | Randflächen auf dem PALM-Gitter (Seite: Höhe × Randlänge, oben: x × y) | `nesting_offl_mod.f90` |
| `surface_forcing_surface_pressure` | Bodendruck | `time` | ein Wert je Zeit | `nesting_offl_mod.f90` |
| `init_soil_t`, `init_soil_m` | Bodentemperatur und Bodenfeuchte (m³/m³) | Start | Bodenschichten `zsoil`; Profil oder 3D | `land_surface_model_mod.f90` |
| `time_rad`, `rad_sw_in`, `rad_sw_in_dif`, `rad_lw_in` (optional) | Global-, Diffus- und langwellige Strahlung, W/m² | eigene Achse `time_rad` | `lod` 1: eine Zeitreihe; `lod` 2: Felder | `radiation_model_mod.f90`, nur mit `radiation_scheme = 'external'` |

**Zeit:** PALM interpoliert zwischen den Zeitpunkten des Treibers linear. KlimaCheck schreibt stündlich
(`timestep: 1 h` in der YAML). Die Strahlung muss die Randzeiten abdecken, sonst bricht PALM ab (RAD0039;
`strahlung_einfuegen.py` prüft das vorher).

**Raum:** Die Randwerte liegen auf dem PALM-Gitter. PALM-meteo interpoliert vertikal von den
Profilhöhen der Quelle auf die PALM-Höhen. Bei synthetischen Profilen sind alle Ränder horizontal
gleich; bei einem Wettermodell interpoliert PALM-meteo horizontal vom Modellgitter (Kilometer)
bilinear, bei ICON über eine Triangulation (README, Stufe 4).

### 2.3 Wer was festlegt

Datum, Uhrzeit und Lage bestimmen den Sonnenstand. Sie stehen in der Namelist und im statischen
Treiber, nicht im dynamischen. Ohne gemessene Strahlung (`clear-sky`) braucht PALM sonst nichts: Die
Sonne folgt aus Ort und Zeit, Wolken gibt es nicht.

### 2.4 Initialisierung in KlimaCheck heute

Literatur zu Vorlauf, LES-Beginn und Einschwingen: [Methode, Abschnitt 14](methode-les-tagesgang.md#14-vorlauf-les-beginn-und-einschwingen-literaturstand-geprüft-22122026).

- **Atmosphäre:** Das erste Stundenprofil ist der Anfangszustand. Vorher läuft ein Vorlauf von 24 h
  (`spinup_time = 86400`), der nur die Oberflächen einschwingt. Seit 21.12.2026 gilt die Vorgabe 24 h in allen
  Rechenarten, auch RANS (vorher 6 h); einstellbar über `surface_spinup_h` (DECISIONS 21.12., S0-8;
  [maronga2020](../literatur/literatur.md#maronga2020), Abschnitt 4.7).
- **Vorlauf-Luft:** PALM setzt im Vorlauf nur in den Zellen über Land- und Stadtoberflächen
  pt = `spinup_pt_mean` + `spinup_pt_amplitude` · cos(Zenit), Zeit 1 h zurückverschoben
  (`time_integration_spinup.f90:269–298`), und schreibt am Vorlaufende pt, pt_p, u und v auf den
  Anfangszustand zurück (Z. 556–559). Weiter wirken nur die im Vorlauf gerechneten Oberflächen-, Wand- und
  Bodentemperaturen (PALM-Namelist-Doku `spinup_time`; die Amplitude entspricht nach `spinup_pt_amplitude`
  nicht der tatsächlichen). KlimaCheck passt Mittel und Amplitude an die Stundenwerte des Vorlaufs an
  (DECISIONS S0-4): ohne eigene Wahl Messreihe „wettergang“, Idealtag „extreme“. Nachrechnung und
  Begründung: [Methode 4.5](methode-les-tagesgang.md); Werkzeug `scripts/vorlauf_luft_vergleich.py`.
- **LES-Fenster:** Beginn 00:00 Ortszeit des Lauftags (Projektleiter 22.12.2026), Ende Sonnenuntergang mit
  Schwelle 1,5° Sonnenhöhe wie PALMs `min_stable_coszen = 0.0262` (`radiation_model_mod.f90`, Z. 451),
  auf die volle Stunde aufgerundet (`antrieb.py`, `les_fenster`; DECISIONS 21.12., S0-9). Liebig 10.07.2015:
  0–22 Uhr MESZ, 22 h; RANS ebenso. Der Oberflächenmodus ist reiner Vorlauf von 24 h bis Sonnenuntergang und
  verwendet keinen Fensterbeginn. Vorher mit 30° und Rundung 9–18 Uhr, 9 h.
- **Boden:** `init_soil_t` ist das Mittel der Lufttemperatur der 24 h vor dem Start, der **Anfangswert** der
  Bodenfeuchte ist in beiden Modi 0,25 m³/m³ in allen Schichten (`_synthetic_text` in `antrieb.py` mit vier
  Stützhöhen 0,05/0,25/0,7/1,5 m; im Oberflächenmodus `soil_moisture` in der Namelist für die acht Schichten).
  Das PALM-LSM ist mehrschichtig: acht Schichten von 0,01 bis 1,86 m Dicke, zusammen 2,93 m
  (`dz_soil_default` in `land_surface_model_mod.f90`, PALM 25.10.1). Im Vorlauf bleibt die Feuchte stehen
  (`calc_soil_moisture_during_spinup = .F.`, Vorgabe), danach rechnet PALM sie prognostisch weiter
  (`lsm_soil_model`). Gemessene Bodenwerte gehen nicht ein. Wie PALM die vier Stützhöhen des dynamischen
  Treibers auf die acht Schichten legt, ist nicht nachgelesen.
- **Wasser:** Tagesmittel der gemessenen Wassertemperatur, sonst Wert aus dem Meteo-Profil oder dem
  Standortpaket.

### 2.5 Bekannte Abweichungen der Läufe vor S0

Läufe, die vor der Umstellung vom 21.12.2026 (DECISIONS S0-1 bis S0-9) gebaut wurden, bleiben
unverändert (S0-7); unter `KC_DATEN` ändert sich nichts. Der veröffentlichte Methodenbericht bleibt
unverändert. Die Befunde:

- **B1:** LES mit gemessenem Bodendruck (`p_surf`), Θ aber als T + 273,15 gesetzt. PALM rechnet
  T = Θ·Exner(p); bei 994 hPa liegt die Luft im Antrieb ≈ 0,5 K unter der Vorgabe.
- **B2:** Oberflächenmodus und RANS ohne `surface_pressure`, also 1013,25 hPa (`modules.f90`, Z. 1014),
  `pt_surface` = T + 273,15; die Luft liegt ≈ 1,1 K zu warm.
- **B3:** Die UTCI-Nachrechnung liest Θ als T (Θ − 273,15 − 0,0098 K/m · z, 1000 hPa). Für diese Läufe
  bleibt sie so (`ergebnisse.bodendruck` ohne `druck`); die Laufmappe vermerkt
  `built_before_pressure_theta_correction`.
- **A:** Vorlauf-Luft mit Mittel und Halbspanne von Tmin/Tmax des Lauftags, über 24 h, ohne Anpassung an
  PALMs cos(Zenit)-Form und ohne Θ. Die Zahlen dazu (unten und in [Methode 4.5](methode-les-tagesgang.md))
  beschreiben die Abweichung der vorgegebenen Luft von den Stundenwerten, nicht den Fehler der
  Oberflächentemperaturen zu Rechenbeginn; der ist für diese Läufe nicht bestimmt.
- **C:** Boden in allen Schichten und am Tiefenrand auf der Lufttemperatur des Tags, Bodenfeuchte 0,25
  (Teil 2, S0-5).
- **D:** Oberflächenmodus: Wind in allen Höhen gleich dem 10-m-Wind (Teil 2, S0-6).

| Lauf(gruppe) | Rechenart, Antrieb | Befunde | Vorlauf | Fenster |
| --- | --- | --- | --- | --- |
| Eingefrorene Liebig-Fälle `kc_liebig_ist_v0_2_0_x` (gebaut: `_1`, `_3`; `_2` und `kc_liebig_ist_ofl_v0_2_0_1` nur Rezept im Jobordner) | LES, Messreihe 10.07.2015, `p_surf` 99400 Pa | B1, A (`spinup_pt_mean` 299,27 K, `spinup_pt_amplitude` 7,42 K; vorgegebene Luft gegenüber den Stundenwerten der Messreihe im Mittel +3,04 K, größte Abweichung +9,19 K um 06:00 MESZ am 09.07.; `scripts/vorlauf_luft_vergleich.py`, Vorlaufende 10.07. 00:00 MESZ), B3, C | 24 h, alte Anpassung | LES-Beginn 9 Uhr MESZ aus `sonne_ab` 30 (8,8 → 9 gerundet), Ende 18 Uhr; `origin_date_time` 2015-07-10 07:00 UTC |
| OpenData-Fallpaar 0.1.0 `kc_opendata_steinmuehle_ist_ofl_3` und `kc_opendata_steinmuehle_dc_entsiegelung_ofl_3` | Oberflächenmodus, Idealtag heißer Tag 20.07.2026 (Tmin 21, Tmax 37 °C) | B2 (`pt_surface` 302,15 K ohne `surface_pressure`), A (`spinup_pt_mean` 302,15 K, `spinup_pt_amplitude` 8,00 K), B3, C (`soil_temperature` und `deep_soil_temperature` 302,15 K, `soil_moisture` 0,25), D (`ug_surface`/`vg_surface` in allen Höhen) | 24 h, alte Anpassung | Fenster 9–18 Uhr aus `sonne_ab` 30, Rechenbeginn am Fensterende: `origin_date_time` 2026-07-20 16:00 UTC |

Fundstellen (nur gelesen): `<KC_DATEN>/0.2/jobs/kc_liebig_ist_v0_2_0_{1,3}/INPUT/*_p3d`, `*_fall.json`,
`*.yaml`; `<KC_DATEN>/projekte/opendata_steinmuehle/ergebnisse/<fall>/lauf/<fall>_parin.000` und
`<fall>_fall.json`. Gegenprobe neue Vorlauf-Luft für Liebig mit derselben `origin_date_time` (25
Stundenwerte 09.07. 07:00 bis 10.07. 07:00 UTC, „extreme“): mittlere Abweichung der vorgegebenen Luft
−0,17 K, größte −4,37 K um 20 Uhr MESZ. Mit dem LES-Beginn 00:00 MESZ (Vorlaufende 10.07. 00:00) gibt
`scripts/vorlauf_luft_vergleich.py` (22.12.2026, Stand be97ce2 mit den Änderungen der Nachbesserungen 2 und 3;
Druck wie im Fallbau 995,85 hPa) für die alte Belegung +3,04 K im Mittel, für „wettergang“ 0,00 K und für
„extreme“ −0,84 K (Tabelle in [Methode 4.5](methode-les-tagesgang.md)).

## 3. Das Zwischenformat: die Reihe

Alle Wege außer dem Wettermodell laufen über ein Zwischenformat, das `antrieb_bauen.py` als
`<name>_protokoll.json` schreibt und `antrieb.reihe_laden` liest (Klasse `Reihe`):

| Feld | Einheit | Pflicht | Bemerkung |
| --- | --- | --- | --- |
| Zeit | UTC, stündlich, lückenlos | ja | Ortszeit über die Zeitzone der Quelle |
| T | °C in 2 m | ja | |
| rH | % | ja | daraus q mit der Magnus-Formel wie PALM |
| Wind | m/s in 10 m | ja | Mindestwind schon angewandt (heute 2 m/s) |
| Druck | Pa | ja | Mittel über Vorlauf und Fenster ist der Bodendruck des Falls (Θ, q, `p_surf`/`surface_pressure`; DECISIONS 21.12., S0-2) |
| Richtung | Grad, meteorologisch | ja | heute **fest** für die ganze Reihe |
| Global, diffus, langwellig | W/m², horizontal | nein | fehlt sie: clear-sky |
| Wassertemperatur | °C | nein | |

Daraus konstruiert `antrieb.py` die Profile mit festen Annahmen. Θ ist bis zur Mischungsschichthöhe z_i
konstant, die Höhe folgt der Parcel-Methode (Holzworth). q ist höhenkonstant. Der Wind folgt einem
logarithmischen Profil bis 200 m, darüber ist er konstant. Die Richtung bleibt fest, die Ränder sind
horizontal homogen. Diese Annahmen gelten für Idealtag, Messung und TRY gleichermaßen. Was das Futter
nicht enthält (Schichtung über 2 m, Windprofil, Wolken außer über die gemessene Strahlung), kommt
immer aus diesen Annahmen.

## 4. Die Wege im Einzelnen

### 4.1 Idealtag

**Futter:** Tmin, Tmax, rH min/max mit Uhrzeiten, Wind in 10 m, Richtung, z0; dazu Datum und Ort.
**Adapter:** `SimpleForcing` → `synthetic_yaml` → PALM-meteo `synthetic`. **Grenzen:** wolkenlos,
periodischer Tag, keine Herkunft nötig, aber auch keine Aussage über einen realen Tag. Zweck:
Vergleich von Maßnahmen unter kontrollierten Bedingungen (Richtungsstudien `heiss37_r*`).

### 4.2 Testreferenzjahr

**Futter:** die TRY-Datei der Rasterzelle des Standorts vom DWD (2015 oder 2045, Jahr, extremer Sommer oder Winter)
mit Herkunftsangaben, und die gewählten Tage. TRY-Daten sind synthetische, aber aus Messrastern abgeleitete
Stundenreihen und stehen für das Klima einer größeren Fläche, nicht für die Stadt ([Methodennotiz
TRY](methodennotiz-antrieb-try.md), Abschnitt 1). Das TRY hat **kein Kalenderjahr**.

**Adapter:** `site/gemeinsam/scripts/reihe_bauen.py try` (umgesetzt 15.11.2026). Zeitbezug laut TRY-Handbuch
(Juli 2017, Abschnitt 3.1, beiliegend in `gemeinsam/klima/try/<zelle>/`):
- Alle Zeiten sind MEZ, die Stunde HH läuft von 1 bis 24.
- Temperatur und Feuchte sind ½ h vor HH gemessen.
- Wind und Richtung sind das 10-min-Mittel vor HH.
- Direkte (B) und diffuse (D) Strahlung sind Mittel der vergangenen Stunde.
- Die atmosphärische Wärmestrahlung (A) gilt zur vollen Stunde.

Der Adapter bildet daraus Werte zur vollen Stunde wie bei den Stationsreihen. T, RF, x, B und D sind das Mittel
der Zeilen h und h+1. Wind, Richtung, Druck und A kommen aus Zeile h. Global = B + D. Das Kalenderjahr setzt
`--jahr`, Vorgabe aus dem Dateinamen.

**Auswahl der Tage von Hand** (`--von`, `--bis`). Hilfen sind die heißesten Drei-Tage-Fenster und Kriterien
für Hochdruck, also wenig Wind und wenig Bewölkung. Für die Zelle der Steinmühle liegen
`heat_periods.csv` und das R-Skript des Projektleiters bei. In RF und x des TRY selbst weichen die Feuchten
voneinander ab: Über das ganze Jahr ist die rH aus x im Mittel 0,5 Prozentpunkte höher als RF, die
Streuung beträgt 2,5 Prozentpunkte, in Einzelstunden bis 15 Prozentpunkte. Der Adapter nutzt RF und
vermerkt die größte Abweichung im gewählten Fenster.

**Bezug und Einsatz (Projektleiter, 15.11.2026):** Die TRY-Jahre stammen aus dem Klimaberatungsmodul des DWD
(Kundenportal, manueller Download je Kachel). Sie sind die abgestimmten Referenzdaten für Planungszwecke. Für
Extremsimulationen gelten sie nur eingeschränkt: Der Bezugszeitraum 1995–2012 enthielt nach Einschätzung des
Projektleiters außer 2003 keine Hitze wie die Jahre seit etwa 2018. Für Extreme dient deshalb TRY2045 (extremer
Sommer) und, für reale Tage, die eigene Messung. Der stündliche 1-km-Basisdatensatz der TRY auf opendata.dwd.de
(`grids_germany/hourly/Project_TRY/`, 1995–2012, je Größe Monatsdateien als NetCDF;
[Krähenmann et al.](../literatur/literatur.md#dwd_try_basis_v001)) wird deshalb vorerst nicht als Quelle
angebunden; höchstens einmalig für den Server, wenn ein bestimmter realer Tag aus diesem Zeitraum gebraucht wird.

**Gebaut (15.11.2026), Fenster abgestimmt mit dem Projektleiter;** gleiche Fenster für die Steinmühle
(`projekte/steinmuehle/klima/`, Kachel 507694087595) und die Liebigstraße (`projekte/liebig/klima/`, Kachel
508068087732), weil beide Kacheln dieselben Witterungsabschnitte enthalten:

| Reihe | Datei | Tage | Charakter (Tmax je Tag, Steinmühle) |
| --- | --- | --- | --- |
| `try2015_hitze` | TRY2015 extremer Sommer | 08.–10.07. | Aufbau einer Hitzeperiode, wenig Wind, kaum Wolken: 30,1 / 32,3 / 33,7 °C |
| `try2015_spitze` | TRY2015 extremer Sommer | 19.–21.07. | einzelner Spitzentag vor Abkühlung: 26,6 / 29,7 / 33,3 °C, am 22.07. 23,7 °C |
| `try2045_hitze` | TRY2045 extremer Sommer | 08.–12.08. | fünf heiße Tage mit zwei Spitzen: 35,2 / 36,6 / 34,1 / 34,2 / 36,9 °C |

Die Tagesmaxima stammen aus den TRY-Zeilen; die Reihen enthalten Werte zur vollen Stunde (Mittel zweier Zeilen)
und liegen deshalb etwas darunter. An der Liebigstraße ist der Wind schwächer: In `try2015_hitze` liegt er dort in
82 von 98 Stunden unter dem Mindestwind von 2 m/s.

### 4.3 Eigene Messung

**Futter:**
- Stationsexport mit T, rH und Wind (Stundenmittel).
- Metadaten: Betreiber, Koordinaten, **Messhöhe**, Zeitzone, Lizenz, Abrufdatum. Für die Steinmühle fehlen
  Koordinaten, Messhöhe und Lizenz (`eingaben/station_2026-06/HERKUNFT.md`).
- Strahlung und Druck vom DWD, weil die Schulstation sie nicht misst.
- Optional die Wassertemperatur.

**Adapter:** `antrieb_bauen.py` (Rezept) → `station_antrieb.py` → Reihe, dazu FOX/SIMX für ENVI-met.

**Grenzen der Steinmühle-Reihe:**
- Wind in allen 48 Stunden auf 2 m/s angehoben.
- Richtung fest 180°, weil die Station keine misst.
- Strahlung aus 20,4 km Entfernung (DWD 01639).
- Die gemessene Bodenfeuchte des Wäldchens geht nicht ein (2.4).

### 4.4 Adapter zu anderen Modellen

Zwei Richtungen:
- **KlimaCheck → ENVI-met (umgesetzt):** Aus derselben Reihe entstehen FOX (Full Forcing) und SIMX.
  Beide Modelle bekommen so nachweislich denselben Antrieb; das ist die Grundlage für einen fairen
  Vergleich.
- **ENVI-met → KlimaCheck (fehlt):** FOX → Reihe. Damit ließe sich jeder vorhandene ENVI-met-Antrieb
  übernehmen, auch der TRY-Antrieb der Liebigstraße. Das Futter ist die FOX-Datei und ihre Herkunft.

### 4.5 Windrichtung, wenn sie fehlt

Eine eigene Station ohne Windfahne oder eine weit entfernte DWD-Station auf einer Kuppe liefert keine
brauchbare Richtung für den Hof. Besser ist die Richtung aus Modelldaten am nächsten Gitterpunkt
(Wettermodell oder Reanalyse). Dort liegt der Wind oberhalb der Grenzschicht; die bodennahe Richtung lässt
sich daraus über die Ekman-Spirale annähern: In der Reibungsschicht dreht der Wind zum Boden hin gegen den
Uhrzeigersinn (Nordhalbkugel), zum tieferen Druck. Der anzusetzende Drehwinkel über Land ist vor einer
Umsetzung aus der Fachliteratur festzulegen; noch nicht implementiert. Umsetzung: ein Adapter, der die Richtung je Stunde in
eine vorhandene Reihe einträgt, mit Quelle und Drehwinkel in der Herkunft. PALM nutzt heute ohnehin eine
feste Richtung je Lauf (Abschnitt 3); die Reihe hält die Richtung je Stunde schon fest (`richtung_gemessen`),
die feste Richtung ist das mit der Geschwindigkeit gewichtete Mittel der gewählten Tage oder eine Vorgabe.

### 4.5a DWD-Stationsnetz

Für Standorte ohne eigene Station. **Futter:** die nächste DWD-Station mit T, rH, Wind mit Richtung,
Strahlung und Druck. **Adapter:** `dwd_holen.py` (holt heute `solar` und `air_temperature`) und
`station_antrieb.py`. Zu ergänzen wäre das Windprodukt; dann ändert sich auch die Richtung von Stunde
zu Stunde. **Grenze:** Die Station liegt meist außerhalb der Stadt.

### 4.6 Wettermodell

PALM-meteo verarbeitet nativ die Ausgaben von WRF, ICON und ALADIN, dazu synthetische Profile
([PALM-meteo](../literatur/literatur.md#palmmeteo_code2026), README). Es liefert dreidimensionale
Anfangs- und Randwerte, ein echtes Windfeld und eine echte Schichtung, auch Strahlung, und
gleicht die Massenbilanz an den Rändern aus.

**Futter:** Modellausgaben für den Tag und das Gebiet, einschließlich Boden. Ob und wie lange
ICON-Ausgaben des DWD für zurückliegende Tage frei verfügbar sind, ist vor einer Umsetzung zu prüfen.
ERA5 ist kein Eingang von PALM-meteo; dafür bräuchte es WRF dazwischen. **Aufwand:** hoch (Abruf,
größeres Gebiet, Rechenzeit).

**Gewinn:** der einzige Weg ohne konstruierte Profile. Er wäre auch der natürliche Weg für
Schwachwind: Ein Wettermodell liefert, was die Atmosphäre tatsächlich tat, statt eines angehobenen
Mindestwinds. Ob die LES von KlimaCheck mit synthetischen Profilen bei Wind nahe null stabil läuft,
ist nicht getestet (Probe in Abschnitt 4.9).

### 4.7 Klimaänderung als Delta

**Futter:** eine Messreihe oder ein Idealtag und ein Änderungssignal, etwa +ΔT, mit Quelle.
**Adapter:** Reihe → Reihe mit verschobener Temperatur und angepasster Feuchte. Einfach und transparent,
aber ohne Änderung von Wind, Strahlung und Schichtung. Ergänzung zu TRY 2045, kein Ersatz.

### 4.8 Boden und Wasser

Bodenfeuchte und Bodentemperatur sind eigener Antrieb. Sie bestimmen Verdunstung und Wärmeleitung,
also die Wirkung von Entsiegelung und Grün (siehe Belag-Erklärung in der Oberfläche).

**Futter:** gemessene Werte nach Tiefe zum Starttag. Die Steinmühle hat sie im Wäldchen das ganze
Jahr. **Adapter (fehlt):** Bodenwerte in die Reihe aufnehmen und an `soil_m`/`soil_t` in der YAML
sowie an `soil_moisture` in der Namelist geben. Die Tiefen sind auf die Stützhöhen der YAML
(0,05, 0,25, 0,7, 1,5 m) und die acht Schichten der Namelist abzubilden.

**Festlegung Projektleiter (15.11.2026):**
- Gemessene Bodenfeuchte ersetzt nur den Startwert, die Tiefenverteilung bleibt PALMs Vorgabe. Das wird nicht zu
  einem Profil ausgebaut, weil außer in Sonderexperimenten höchstens der Oberboden gemessen ist.
- Die Wäldchen-Messungen der Steinmühle sind für den Standort begründbar übertragbar: Der Standort steht auf
  Bauschutt mit Mutterboden, einem Kultisol.
- PALM wird nicht an das Bodenprofil von ENVI-met angeglichen. Jedes Modell behält sein Standardprofil.
  ENVI-met nutzt den Boden als Randbedingung, PALM hat ein gekoppeltes Landoberflächenmodell. Diese Kopplung ist
  auf das eigene Profil abgestimmt, deshalb sind die ENVI-met-Schichten für PALM keine Wahrheit.

### 4.9 Schwachwind und Windstille

**Worum es geht.** An heißen Tagen ist es in Höfen oft fast windstill. Gerade dann ist die
Belastung am größten, und gerade dann zählen Schatten und Verdunstung am meisten. Bisher hebt
KlimaCheck schwachen Wind an: `antrieb_bauen.py` und `reihe_bauen.py` setzen jede Stunde auf
mindestens `--wind-min` (Vorgabe 2 m/s), der Idealtag `heisser_tag` hat 2 m/s. Die Vorgabe ist aus
dem ENVI-met-Weg übernommen; eine Begründung für genau 2 m/s steht im Repository nicht. An der
Liebigstraße wird so in `try2015_hitze` der Wind in 82 von 98 Stunden angehoben, das Modell rechnet
also einen windigeren Tag als den gemessenen.

**Warum ein LES das grundsätzlich kann.** Ein LES löst die großen Wirbel selbst auf. Ohne
Grundströmung treibt die Sonne die Luft trotzdem an: Warme Luft steigt über heißen Flächen auf,
kühlere sinkt nach (freie Konvektion). Das ist der Normalfall der Konvektionsstudien, für die LES
entwickelt wurden. Ein Mindestwind ist also keine Eigenschaft von PALM.

**Warum es hier trotzdem ungetestet ist.** KlimaCheck rechnet nicht in einem periodischen Kasten,
sondern mit Offline-Nesting: Die Ränder bekommen stündliche Profile aus dem Treiber, am Einströmrand
erzeugt der synthetische Turbulenzgenerator (STG) Wirbel. Beides ist für eine Grundströmung gebaut.
Im PALM-Quelltext 25.10.1 sind die Teilungen im STG mit kleinen Zuschlägen abgesichert (`+1E-5`,
`+1E-10`), eine offensichtliche Teilung durch den Mittelwind gibt es nicht. Wie sich Rand und STG
bei 0 m/s verhalten, ob Luft unkontrolliert ein- oder ausströmt, und ob die Zeitschrittsteuerung
damit zurechtkommt, ist mit KlimaCheck-Fällen noch nicht gerechnet worden. Der Oberflächenmodus ist
nicht betroffen: Er rechnet keinen Wind, sondern nimmt den 10-m-Wind des Profils fest.

**Was jetzt geht (0.9.19).**

- Idealtag mit Wind 0: Beim Speichern eines Profils ist „Wind 10 m“ = 0 erlaubt (vorher nur über 0);
  Beispielprofil `gemeinsam/klima/meteo/heiss37_still.json` (wie `heiss37_r180`, Wind 0).
- Reihe wie gemessen: `reihe_bauen.py … --wind-min 0` hebt nichts an; das Protokoll zählt
  `wind_angehoben` = 0. Beispiel `projekte/liebig/klima/try2015_hitze_still` (TRY 2015 extremer
  Sommer, 08.–10.07., gemessener Wind 0,3–2,4 m/s).
- Die Oberfläche zeigt bei jeder Messreihe, in wie vielen Stunden der Wind angehoben wurde und welche
  feste Richtung PALM bekommt.
- Projekte können eine fertige Reihe direkt nennen: im Projektrezept
  `{"name": "try2015_hitze_still", "art": "messung", "reihe": "klima/try2015_hitze_still/try2015_hitze_still_protokoll.json"}`
  statt eines Antriebsrezepts.
- Rechenprofil `les_mittag`: LES 12–15 Uhr Ortszeit, sonst wie `les_standard`. Kurz genug für eine
  Probe, und es liegt in der Zeit stärkster Einstrahlung.

**Die Probe.** Liebigstraße, Ist-Zustand, je ein Paar mit und ohne Mindestwind:

```bash
site/projekt.sh liebig faelle --szenario ist --klima heiss37_r180 --rechnung les_mittag
site/projekt.sh liebig faelle --szenario ist --klima heiss37_still --rechnung les_mittag
site/projekt.sh liebig faelle --szenario ist --klima try2015_hitze --rechnung les_mittag
site/projekt.sh liebig faelle --szenario ist --klima try2015_hitze_still --rechnung les_mittag
```

Als stabil gilt ein Lauf, wenn er (1) ohne Abbruch durchläuft, (2) keine NaN in den Ausgaben hat,
(3) der Zeitschritt nicht dauerhaft auf das Minimum fällt (CFL-Meldungen im Log), (4) die
Lufttemperatur im Hof im Bereich der Randwerte plus der beobachteten Überwärmung bleibt und (5) die
Strömung keine Randartefakte zeigt, etwa einen Strahl, der vom Einströmrand quer durch das Gebiet
läuft. Verglichen werden die Paare: Bei Windstille sollten Lufttemperatur und UTCI im Hof höher und
die Unterschiede zwischen Sonne und Schatten größer sein.

**Was bei Schwachwind eigentlich weht (Projektleiter, 15.11.2026).** Die Windspitzen, die eine Station an heißen,
windschwachen Tagen misst, sind zum großen Teil thermische Ablösungen (Thermikblasen über heißen Flächen), keine
großräumige Strömung. Daraus folgt dreierlei:

1. Die idealisierten Läufe in 45°-Schritten fangen die Richtungsfrage ein Stück weit ab; bei Schwachwind ist
   aber wichtiger, ob die kurzen thermischen Spitzen abgebildet werden.
2. Eine LES erzeugt diese Ablösungen selbst, aus der Erwärmung der Oberflächen. Ein RANS-Modell muss sie
   wegmitteln und braucht dafür einen Grundwind von um 2 m/s; darunter wird es instabil
   ([ENVI-met nennt unter 0,8 m/s eine Prüfgrenze](../literatur/literatur.md#envimet_support)). RANS kann
   Ablösungen nur sehr schwach nachbilden.
3. Auch die LES erzeugt Ablösungen nur dort, wo Gitter, Oberflächen und Antrieb sie zulassen. Die Stellen, an
   denen sie entstehen, werden damit entscheidend für die Belastung bei Windstille. Die Oberflächentemperatur ist
   zusammen mit der Struktur (Gebäude, Kanten, Flächenwechsel) im Verhältnis zur Windrichtung eine gute
   Grundlage, Ablösungen vorherzusagen, so wie ein Streckenflieger Thermik sucht. Das macht den schnellen
   Oberflächenmodus wertvoll, ohne dass er die LES ersetzt oder ihr die Orte vorgibt.

**Folgen für Läufe und Auswertung (Vorschlag):**
- Die Rauschschwelle hängt von der Lage ab: Bei Windstille dominieren die Ablösungen die Momentanfelder, die
  Unterschiede zweier LES mit anderer Zufallsfolge werden größer als bei 2 m/s. Für die Schwachwindlage braucht
  es ein eigenes Rauschpaar, sonst gilt die Schwelle aus `heiss37_r180` nicht.
- Auswertung über die 30-min-Mittel (die LES gibt sie aus) und über die Vertikalgeschwindigkeit: wo treten
  Aufwinde gehäuft auf (Häufigkeit von w > 0 bzw. Mittel von w in 1,5 m und in einigen Metern Höhe; `w_xy_av`
  und die Maskenausgabe gibt es schon). Das ist eine Größe für die Mikroebene.
- Grenze des Gitters: Das Modellgebiet reicht nur gut 100 m hoch (opendata Steinmühle: Oberrand 130,9 m). Die
  oberflächennahen Ablösungen sind aufgelöst, die großen Thermikschläuche einer konvektiven Grenzschicht nicht;
  deren Wirkung kommt nur über die Randprofile aus PALM-meteo herein.
- In der Meteolage-Analyse: Stationswind an Hitzetagen ist daher kein Maß für den Grundwind, mit dem ein
  RANS-Modell anzutreiben wäre. Stundenmittel und Böen (eigenes DWD-Produkt) getrennt betrachten.

**Wie es danach weitergeht.**

- Läuft es stabil: Mindestwind als Vorgabe auf 0 oder auf einen kleinen Wert senken und die
  Begründung hier festhalten; Burntest-Fall mit Wind 0 aufnehmen.
- Läuft es nicht: Mindestwind behalten und in der Oberfläche als bekannte Grenze zeigen. Der
  bessere Weg für echte Windstille ist dann ein Wettermodell (Abschnitt 4.6) oder ein periodischer
  Lauf ohne Nesting, beides eigene Vorhaben.

**Bodenstart bleibt fest.** Die Bodenfeuchte startet beim Platzhalter 0,25 m³/m³ (Abschnitt 4.8) und
entwickelt sich ab Ende des Vorlaufs prognostisch. Sie ist
schwer zu parametrisieren: Sie hängt von Bodenart, Verdichtung und Bewässerung ab und ändert sich
über wenige Meter. Ein geschätzter Wert je Fläche wäre eine weitere Annahme, keine Messung. Für den
Vergleich von Varianten ist ein gleicher, fester Startwert die ehrlichere Wahl; für Aussagen über den
Betrag der Verdunstung ist er eine Grenze.

### 4.10 Gesamtreihe und Kalender

**Idee (Projektleiter, 15.11.2026, nach dem Kalender von ENVI-met):** Statt für jede Frage ein Fenster als
eigene Reihe zu bauen, wird jede Quelle einmal ganz gebaut. Ein Kalender zeigt die Tage nach Herkunft und
Nutzbarkeit; der Fall wählt den Tag. Für fest definierte Ergebnisse (Studien, Burntest) bleibt das
benannte Fenster der einfachere Weg; für freies Modellieren ist der Kalender flexibler.

**Umsetzung (0.9.20):**

- `reihe_bauen.py try … --ganz` (auch `csv … --ganz`) baut die Gesamtreihe: alle Stunden, im Protokoll
  `"gesamt": true` und in `tage` alle Tage, für die Vortag 0 Uhr bis Folgetag 1 Uhr (MEZ) lückenlos vorliegen.
  Beim TRY sind das der 03.01. bis 30.12. (die Datei beginnt am 01.01. um 1 Uhr MEZ).
- Ablage je TRY-Zelle: `gemeinsam/klima/try/<zelle>/reihen/try<jahr>_<variante>_<zelle>/`. Gebaut am
  15.11.2026: extremer Sommer 2015 und 2045 für die Zellen Steinmühle (`507694087595`) und Liebigstraße
  (`508068087732`), je 8760 Stunden, rund 2,9 MB.
- Beim Anlegen eines Falls schneidet `klimacheck_core.antrieb.reihe_ausschnitt` den Tag aus: Vortag 0 Uhr bis
  Folgetag 1 Uhr, also derselbe Ausschnitt, den `reihe_bauen.py --von T --bis T` schreibt (Test:
  `test_reihe_bauen.py`, Stunden gleich). Die feste Richtung für PALM wird für diesen Tag neu gemittelt
  (6–20 Uhr MESZ), außer sie war mit `--richtung` vorgegeben. Eingefroren wird nur der Ausschnitt.
- Mindestwind je Fall: Einstellung `wind_min` (Oberfläche „Mindestwind m/s“ unter der Messreihe; im
  Projektrezept `"wind_min": 0` bei einer Klimabedingung `messung`). Die Reihe bleibt unverändert; der Fall
  rechnet `wind = max(wind_gemessen, wind_min)`. Damit braucht der Schwachwindvergleich (Abschnitt 4.9)
  keine eigene `_still`-Reihe mehr.
- Oberfläche: „Kalender“ neben „Tagesgang“ zeigt die Monate der Reihe; Farbe = Herkunft (TRY olivgelb,
  Station oder eigene Messung grün, grau = für einen Fall nicht nutzbar), fett rot = Tmax ≥ 30 °C; Klick
  wählt den Tag. Daten: `GET /api/messreihe/kalender`.

**Beispiel Liebigstraße, 10.07.2015:** Der Ausschnitt aus der Gesamtreihe stimmt in allen 50 Stunden mit
`try2015_hitze` überein. Die Richtung für PALM ist 31,8° (nur dieser Tag) statt 66,9° (Mittel über
08.–10.07.); mit Mindestwind 2 m/s werden 43 der 50 Stunden angehoben.

**Noch nicht:**
- ein Fall über mehrere Tage (heute ein Tag: Vorlauf und LES-Fenster an diesem Tag);
- Quellen mischen (Lücken der Messung aus einer anderen Quelle füllen, Herkunft je Stunde in `quelle`);
  der Kalender liest `quelle` je Stunde schon, wenn es sie gibt;
- Station plus DWD als Gesamtreihe: `antrieb_bauen.py` schreibt weiter Fenster.

## 5. Folgerungen

1. **Ein Zwischenformat für alle Punktquellen.** Die Reihe ist der Vertrag zwischen Adaptern und PALM.
   Zu erweitern sind die Richtung je Stunde, Bodenfeuchte und Bodentemperatur nach Tiefe sowie die
   Messhöhen. Ein neuer Weg ist dann nur noch ein Adapter Quelle → Reihe.
2. **Jede Reihe trägt ihre Herkunft und ihre Annahmen** (Mindestwind, feste Richtung, Strahlungsquelle
   und Abstand, fehlende Metadaten). Das steht heute in `HERKUNFT.md` und im Protokoll. Die
   Oberfläche sollte es zeigen; das ist der Vorschlag vom 15.11.2026.
3. **Reihenfolge der Adapter (Vorschlag):**
   1. Boden aus Messung (kleiner Aufwand, direkter Nutzen für Kimos Wäldchen und für Entsiegelung).
   2. FOX → Reihe (öffnet TRY 2015 und jeden ENVI-met-Antrieb).
   3. DWD-Wind mit Richtung.
   4. TRY-Datei direkt.
   5. Wettermodell über PALM-meteo, als eigenes Vorhaben.
4. **Grenze für alle Punktquellen:** Die vertikale Struktur ist konstruiert. Aussagen über Schichtung
   und Windfeld über dem Hof kommen nicht aus den Daten, sondern aus den Annahmen in Abschnitt 3.

## 6. Korrektur

Der Hinweistext im Belag-Fenster der Oberfläche sagte bis 15.11.2026, die LES übernehme die
Bodenfeuchte „aus dem dynamischen Treiber (PALM-meteo)“. Das stimmt technisch, der Wert dort ist aber
der feste Startwert 0,25 m³/m³ aus `antrieb.py`. Korrigiert in derselben Änderung wie dieses Dokument.

## 7. Ablage: wo die Daten für eine Reihe hingehören

Eine Reihe muss nicht vollautomatisch entstehen. Wer sie von Hand zusammenstellt, legt die Teile so ab
(Datenordner `<KC_DATEN>`, [Ablage](../ablage.md)):

| Was | Wohin | Pflicht daneben |
| --- | --- | --- |
| DWD-TRY-Dateien einer Zelle (alle Varianten, Handbuch) | `gemeinsam/klima/try/<zelle>/` | `HERKUNFT.md`: Bezugsweg, Abrufdatum, Nutzung (GeoNutzV, Quellenvermerk), Ort der Zelle; `eingaben.sha256`. Jeder Nutzer lädt seine Kachel mit dem eigenen Konto im Klimaberatungsmodul des DWD, im Browser oder mit `try_holen.py --lage …` (fragt Login und Zustimmungen ab, speichert nichts davon); KlimaCheck liefert keine TRY-Dateien mit |
| DWD-Stationsdaten | `gemeinsam/dwd/<station>/` | schreibt `dwd_holen.py` selbst |
| Export einer eigenen Station (Schule, Logger) | `projekte/<projekt>/eingaben/station_<zeitraum>/` | `HERKUNFT.md` (unten) |
| Ecowitt, Weather Underground, andere Einzelquellen | `projekte/<projekt>/eingaben/<quelle>_<zeitraum>/`: die Rohdatei, wie geladen, und die von Hand gebaute `reihe.csv` | `HERKUNFT.md` (unten), mit den Bearbeitungsschritten von der Rohdatei zur CSV |
| Rezept für Station + DWD | `projekte/<projekt>/klima/<rezept>.json` | – |
| Gebaute Reihe | `projekte/<projekt>/klima/<name>/` mit `<name>_protokoll.json` und `HERKUNFT.md` | entsteht mit `antrieb_bauen.py` oder `reihe_bauen.py`; erscheint in der Oberfläche unter „Wetter“ → „Messreihen“ |
| Gesamtreihe einer TRY-Zelle | `gemeinsam/klima/try/<zelle>/reihen/try<jahr>_<variante>_<zelle>/` | `reihe_bauen.py try … --ganz`; Tag im Kalender der Oberfläche (Abschnitt 4.10) |

**Pflichtangaben in `HERKUNFT.md` für eigene Daten:**
- Anbieter oder Gerät (Typ, Sensoren) und Betreiber.
- Ort: Koordinaten mit Bezug und Höhe.
- Messhöhen von Temperatur, Feuchte und Wind; Umgebung (Dach, Wiese, Hof).
- Zeitzone und Zeitbezug der Werte (Stundenmittel, Momentanwert).
- Zeitraum, Abrufdatum und Abrufweg.
- Lizenz oder Nutzungserlaubnis.
- Bearbeitung von der Rohdatei zur CSV: Spalten, Einheiten (etwa °F → °C, mph → m/s), Mittelung,
  Lückenbehandlung.

`reihe_bauen.py csv` baut ohne diese Datei nicht und übernimmt sie in die Herkunft der Reihe. Das
CSV-Format (Spalten `zeit_utc`, `t_c`, `rh`, `wind`, optional `richtung`, `p_hpa`, `sw_global`, `sw_dif`,
`lw`, `wasser_c`) steht im Kopf des Skripts und in [Werkzeuge](../werkzeuge.md).

**Aufrufe:**

```bash
cd ~/dev/klimacheck && . ~/.config/klimacheck/umgebung.sh; PY=.venv/bin/python
$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge> --trocken   # Login, zeigt die Zelle
$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge>             # lädt und legt ab
D=$KC_DATEN/gemeinsam/klima/try/507694087595
$PY site/gemeinsam/scripts/reihe_bauen.py try $D/TRY2045_507694087595_Somm.dat --von 08-09 --bis 08-11 \
    --ziel $KC_DATEN/projekte/steinmuehle/klima/try2045_hitze --trocken
$PY site/gemeinsam/scripts/reihe_bauen.py try $D/TRY2045_507694087595_Somm.dat --ganz \
    --ziel $D/reihen/try2045_somm_507694087595                                 # Gesamtreihe für den Kalender
$PY site/gemeinsam/scripts/reihe_bauen.py csv $KC_DATEN/projekte/<p>/eingaben/ecowitt_2026-07/reihe.csv \
    --ziel $KC_DATEN/projekte/<p>/klima/ecowitt_2026-07
```

## Herkunft des Idealtags (Weg 1)

Die Eingabestruktur orientiert sich am früheren Simple Forcing von ENVI-met, heute Basic Meteorology
[@envimet2025simpleforcing]: Tmin, Tmax, rH min und rH max mit je einer Uhrzeit, stündlich linear dazwischen,
periodisch über Mitternacht. Umsetzung:
`core/klimacheck_core/antrieb.py` (`linearer_tagesgang`), eigener Code. Laut Docstring liefert sie dasselbe Ergebnis wie
der Simple-Forcing-Dialog im QGIS-Plugin Geodata to ENVI-met [@simon2022geodata2envimet] (`update_temp_and_hum_simpleforcing`);
kein Code übernommen.
