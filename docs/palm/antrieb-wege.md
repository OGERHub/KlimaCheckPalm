# Antrieb für PALM: Wege, Bedarf, Adapter

Die Beschreibung des laufenden Importwegs, der Zeitbezüge und der Übergabe an
den Rechenfall steht in der [Meteodatenschnittstelle](../meteo-schnittstelle.md).
Für TRY und HOSTRADA wird die Rasterzelle am Fallstandort verwendet. Der
historische Einstieg unten stammt aus der frühen Adapterplanung.

Stand 15.11.2026, Version 0.9.20. Analyse vor der Umsetzung, ergänzt um die ersten Adapter (TRY, eigene CSV) und die Ablage: Auf welchen Wegen lässt sich KlimaCheck
antreiben, was braucht PALM dafür in welcher Auflösung und in welchem Format, und welches Futter braucht
jeder Adapter. Gelesen wurden der PALM-Quelltext 25.10.1 (`netcdf_data_input_mod.f90`,
`nesting_offl_mod.f90`, `land_surface_model_mod.f90`, `radiation_model_mod.f90`), PALM-meteo
(`packages/dynamic_driver/palm_meteo`, README und `palmmeteo_stdplugins/`) und der KlimaCheck-Code
(`core/klimacheck_core/antrieb.py`, `validation/palm/les_tag/fall_bauen.py`, `strahlung_einfuegen.py`,
`site/gemeinsam/scripts/antrieb_bauen.py`, `station_antrieb.py`, `dwd_holen.py`). Vertiefung: [Methode
LES-Tagesgang](methode-les-tagesgang.md), Abschnitt 4; [Methodennotiz TRY](methodennotiz-antrieb-try.md).

## 1. Kurzfassung

| Weg | Futter | Was PALM davon sieht | Stand in KlimaCheck |
| --- | --- | --- | --- |
| 1 Idealtag (Simple Forcing) | Tagesgang aus Temperatur- und Feuchteextremen mit Uhrzeiten, Wind und Rauigkeit | konstruierte Profile, wolkenlose Strahlung | in den Rechenmodi als Idealtag wählbar |
| 2 Testreferenzjahr (TRY) | TRY-Datei der Rasterzelle (2015 oder 2045), gewählte Periode | wie 3, aber synthetische Stundenreihe; mit Windrichtung, Bedeckung und Strahlung | umgesetzt 15.11.2026: `reihe_bauen.py try` |
| 3 Eigene Messung | Stationsaufbereitung oder CSV mit Herkunft, optional Strahlung | Profile aus Stundenwerten, bei LES ggf. externe Strahlung | Reihenbau per CLI oder CSV-Upload mit [dokumentierter Schnittstelle](../meteo-schnittstelle.md) |
| 4 Adapter zu anderen Modellen | Antriebsdateien anderer Modelle (als Quelle) | wie 3 | nicht umgesetzt; ENVI-met-Ausbau 22.12.2026: KlimaCheck liest und schreibt keine ENVI-met-Dateien mehr |
| 5 DWD-Stationsnetz (ergänzt) | nächste DWD-Station: T, rH, Wind mit Richtung, Strahlung, Druck | wie 3, mit gemessener Windrichtung | teilweise: `dwd_holen.py` holt nur Strahlung und Lufttemperatur/Druck |
| 6 Wettermodell (ergänzt) | Ausgaben von ICON, WRF oder ALADIN | echte 3D-Anfangs- und Randwerte, Windfeld, Schichtung, ggf. Strahlung | nicht umgesetzt; PALM-meteo kann es nativ |
| 7 Klimaänderung als Delta (ergänzt) | Messung oder Idealtag plus Änderungssignal (z. B. +ΔT) | wie 1 oder 3 | nicht umgesetzt |
| 8 Boden und Wasser (ergänzt) | Bodenfeuchte und -temperatur nach Tiefe, Wassertemperatur | Startwerte der Bodenschichten, Wassertemperatur | Wasser umgesetzt; Bodentemperatur aus der Jahreswelle der Bodenquelle (HOSTRADA der Zelle, TRY, Messmonate mit HOSTRADA ergänzt) oder einem Handwert mit Begründung; Potsdam-Monatsmittel nur beim Idealtag (S0-5, DECISIONS Datenbezug 7); Feuchte fest (Abschnitt 2.4) |
| 9 Schwachwind | Windreihe oder Windvorgabe des Idealtags | Wind entsprechend der Rechenart | LES verwendet die Messwerte. Für Oberfläche und RANS gilt die Mindestwindregel in der Fallkopie (Abschnitt 4.9). |
| 10 HOSTRADA | Stundenwerte der Zelle des Falls, TRY für den Direktanteil | Profile, bei LES ggf. externe Strahlung | aus lokalem Spiegel, siehe [Abschnitt 8](#8-hostrada-aus-dem-lokalen-spiegel) |

TRY, HOSTRADA und eigene Messreihen verwenden dasselbe stündliche Zwischenformat
(Abschnitt 3). KlimaCheck leitet daraus die Randprofile ab. Beim Idealtag
erstellt es die Profile aus den gewählten Wetterparametern. Ein räumlicher
Antrieb aus einem Wettermodell ist in KlimaCheck als weiterer Weg beschrieben.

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

**Zeit:** KlimaCheck schreibt stündlich (`timestep: 1 h` in der YAML). Der
Strahlungsanhang prüft den UTC-Ursprung gegen die Zeitachse des Treibers und
verlangt eine Strahlungsreihe über das gesamte Randfenster. PALM interpoliert
die externe Strahlung zur Strahlungszeit plus Modellzeitschritt bis höchstens
zur nächsten Stützstelle. Bei Modellzeit null gilt der erste Wert.
[Strahlungsübergabe und PALM-Quellstellen](methode-les-tagesgang.md#45-gemessener-antrieb-messreihe)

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
- **Boden (DECISIONS S0-5, umgesetzt 22.12.2026; Bodenquelle nach Datenbezug (7) vom 22.12.2026):** Die
  Bodentemperatur zum Vorlaufbeginn kommt aus der analytischen Jahreswelle einer Jahresreihe der Lufttemperatur
  (`core/klimacheck_core/boden.py`). Die Quelle wählt der Fall (`boden_quelle`, Pflicht außer beim Idealtag; ohne Angabe bricht der Fallbau ab,
  die Vorauswahl nach Präferenz gibt es nur im Formular): HOSTRADA
  (tas der Zelle des Falls), TRY (beim TRY-Lauf seine Gesamtreihe, sonst TRY2015 Jahr der Zelle) oder die
  Messreihe (ganz gemessene Monate, übrige aus HOSTRADA derselben Zelle, Monate je Quelle in den Fallangaben);
  Die Jahresreihe umfasst zwölf Kalendermonate bis zum Monat des Vorlaufbeginns.
  Fehlen benötigte Eingaben, bricht der Fallbau ab. Bei ausdrücklicher Wahl
  des Handwerts geben Nutzende T_tief mit Begründung an. Es gilt
  T(z) = T_tief + (T_oben − T_tief)·exp(−z/d). T_tief ist der Grenzwert, dem
  sich das Profil mit zunehmender Tiefe nähert. T_oben ist das Mittel der
  ersten 24 Stundenwerte des Anpassungsfensters für die Vorlauf-Luft. Bei
  einem kürzeren Vorlauf kann dieses Fenster vor dem Vorlauf beginnen. Beim Idealtag gilt
  das Monatsmittel in 2 m Tiefe in Potsdam ([heissler2021](../literatur/literatur.md#heissler2021), Tab. B-9,
  S. 193) für alle Schichten und den Rand, gekennzeichnet als standortfremde Ersatzparametrisierung. Die
  Bodenfeuchte startet standardmäßig mit 0,25 m³/m³ je Schicht. Über
  `soil_moisture` lässt sich ein eigenes Startprofil aus acht Schichtwerten
  eingeben, auch aus Messungen abgeleitet. Oberflächenmodus und RANS:
  `soil_temperature` an den acht Schichtmitten 0,005 … 2,0 m und `deep_soil_temperature` bei 3,86 m. LES:
  Die YAML-Eingaben `soil_t` und `soil_m` liefern `init_soil_t` und `init_soil_m`
  mit acht Werten auf denselben Schichtmitten. PALM interpoliert linear auf seine Schichten (zwischen den
  Stützstellen linear, außerhalb nächster Wert, `interpolate_soil_profile`, `land_surface_model_mod.f90:6277–6328`)
  und setzt den Rand gleich der untersten Schicht (:3589). Das PALM-LSM hat acht Schichten von 0,01 bis 1,86 m
  Dicke, zusammen 2,93 m (`dz_soil_default`, :213–216). Im Vorlauf bleibt die Feuchte stehen
  (`calc_soil_moisture_during_spinup = .F.`, Vorgabe), danach rechnet PALM sie prognostisch weiter
  (`lsm_soil_model`). Eigene Startwerte können über die Expertenparameter
  eingetragen werden. Die Fallangabe `boden` hält Verfahren, Bodenquelle,
  Reihe, Bodentyp, Feuchte, κ, d, Tm, A, Phase sowie die von KlimaCheck
  berechneten Schicht- und Randtemperaturen fest, soweit sie zum Verfahren
  gehören. Bei überschriebenen Temperaturen stehen die Eingabewerte in der
  Namelist oder der PALM-meteo-YAML und unter `palm_parameter.eingabewerte`.
  Für die Starttemperatur verwendet KlimaCheck eine Dämpfungstiefe für den
  ganzen Fall. Sie beruht auf dem Mittel der acht Feuchtewerte nach Begrenzung
  auf die Sättigung des häufigsten Bodentyps einschließlich der Pufferzellen.
  Namelist und PALM-meteo-YAML enthalten die eingegebenen Feuchtewerte. Beim
  Initialisieren begrenzt PALM sie je Fläche und Schicht.
  [Wärmeleitungsformel](eigene-physik.md#wärmeleitung-für-den-bodenstart)
- **Wind im Oberflächenmodus und RANS (DECISIONS S0-6):** logarithmisches Profil wie im LES-Treiber über
  `u_profile`, `v_profile`, `uv_heights` (`uv_heights(1) = 0`, u = v = 0); PALM interpoliert linear auf das
  Gitter und meldet PAC0060 (Coriolis an, Profile vorgegeben), ohne abzubrechen (`check_parameters.f90:654–703`).
  Bezugshöhe des Profils ist in allen Rechenarten (auch in den LES-Treiberprofilen, `antrieb._profile`)
  die Windmesshöhe der Reihe (Protokoll `messhoehen_m.wind`, z. B. Steinmühle 8 m; sonst 10 m); `wind_10m` in
  den Fallangaben ist der Profilwert in 10 m, der Mindestwind gilt für den Wert in Messhöhe (Datenbezug (6)).
- **Lage und Ursprung (Datenbezug (3), 22.12.2026):** Sonnenfenster und Zelle aus der Gebietsmitte der
  Georeferenz (`standort.lage_aus_paket`); `origin_lat`/`origin_lon` und Namelist `latitude`/`longitude` =
  untere linke Ecke des Modellgitters (Abschnitt 8.1).
- **Wasser:** Für paketbasierte Fälle gilt zuerst die ausdrückliche
  Fallvorgabe. Danach folgen das Tagesmittel der gemessenen Wassertemperatur,
  der Wert aus dem Meteo-Profil, die Angabe des Standortpakets und die nach
  Jahreszeit gewählte Annahme. Der Static Driver erhält den wirksamen Wert
  und der Fall hält seine Herkunft fest.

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
- **E (Datenbezug vom 22.12.2026):** Läufe vor dem Datenbezug bleiben eingefroren und unverändert. Für sie
  gilt: Sonnenfenster aus `paket.json` `breite`/`laenge` (Liebig 50,8/8,77 statt der Gebietsmitte
  50,80473/8,76759); `origin_lat`/`origin_lon` im Static-Treiber aus `fall_bauen.paket_static` schon die untere
  linke Ecke, in `palm_treiber.pids_felder` dagegen `paket.json` `breite`/`laenge`; Boden nach S0-5 in der
  Fassung vom 21.12. (Zuordnung über `projekt.json` und ±500 m, sonst Potsdam); Wind von Messreihen als 10 m
  behandelt; keine Prüfung von Standort und Stationslage. Die Fallangaben dieser Läufe nennen keine
  `antrieb_zuordnung` und keine `zelle_3034`.

| Lauf(gruppe) | Rechenart, Antrieb | Befunde | Vorlauf | Fenster |
| --- | --- | --- | --- | --- |
| Eingefrorene Liebig-Fälle `kc_liebig_ist_v0_2_0_x` (gebaut: `_1`, `_3`; `_2` und `kc_liebig_ist_ofl_v0_2_0_1` nur Rezept im Jobordner) | LES, Messreihe 10.07.2015, `p_surf` 99400 Pa | B1, A (`spinup_pt_mean` 299,27 K, `spinup_pt_amplitude` 7,42 K; vorgegebene Luft gegenüber den Stundenwerten der Messreihe im Mittel +3,04 K, größte Abweichung +9,19 K um 06:00 MESZ am 09.07.; `scripts/vorlauf_luft_vergleich.py`, Vorlaufende 10.07. 00:00 MESZ), B3, C | 24 h, alte Anpassung | LES-Beginn 9 Uhr MESZ aus `sonne_ab` 30 (8,8 → 9 gerundet), Ende 18 Uhr; `origin_date_time` 2015-07-10 07:00 UTC |
| OpenData-Fallpaar 0.1.0 `kc_opendata_steinmuehle_ist_ofl_3` und `kc_opendata_steinmuehle_dc_entsiegelung_ofl_3` | Oberflächenmodus, Idealtag heißer Tag 20.07.2026 (Tmin 21, Tmax 37 °C) | B2 (`pt_surface` 302,15 K ohne `surface_pressure`), A (`spinup_pt_mean` 302,15 K, `spinup_pt_amplitude` 8,00 K), B3, C (`soil_temperature` und `deep_soil_temperature` 302,15 K, `soil_moisture` 0,25), D (`ug_surface`/`vg_surface` in allen Höhen) | 24 h, alte Anpassung | Fenster 9–18 Uhr aus `sonne_ab` 30, Rechenbeginn am Fensterende: `origin_date_time` 2026-07-20 16:00 UTC |

Fundstellen (nur gelesen): `<KC_DATEN>/0.2/jobs/kc_liebig_ist_v0_2_0_{1,3}/INPUT/*_p3d`, `*_fall.json`,
`*.yaml`; `<KC_DATEN>/projekte/opendata_steinmuehle/ergebnisse/<fall>/lauf/<fall>_parin.000` und
`<fall>_fall.json`. Gegenprobe neue Vorlauf-Luft für Liebig mit derselben `origin_date_time` (25
Stundenwerte 09.07. 07:00 bis 10.07. 07:00 UTC, „extreme“): mittlere Abweichung der vorgegebenen Luft
−0,17 K, größte −4,37 K um 20 Uhr MESZ. Mit dem LES-Beginn 00:00 MESZ (Vorlaufende 10.07. 00:00) gibt
`scripts/vorlauf_luft_vergleich.py` (22.12.2026, Stand a41e665 mit den Änderungen der Nachbesserungen 2 und 3;
Druck wie im Fallbau 995,85 hPa) für die alte Belegung +3,04 K im Mittel, für „wettergang“ 0,00 K und für
„extreme“ −0,84 K (Tabelle in [Methode 4.5](methode-les-tagesgang.md)).

## 3. Das Zwischenformat: die Reihe

TRY, HOSTRADA und eigene Reihen verwenden das Zwischenformat `<name>_protokoll.json`.
Die Wetterwerkzeuge und der Webimport schreiben es, `antrieb.reihe_laden` liest es
als `Reihe`. Ein Idealtag entsteht aus seinen Parametern.

| Feld | Einheit | Pflicht | Bemerkung |
| --- | --- | --- | --- |
| Zeit | UTC und feste MEZ, stündlich, lückenlos | ja | `utc` und `modellzeit` bezeichnen dieselbe Stunde. Die Ortszeit des Falls folgt aus Standort und Datum. |
| T | °C | ja | Die Messhöhe kann in der Herkunft stehen. HOSTRADA liefert die Temperatur in 2 m Höhe. |
| rH | % | ja | daraus q mit der Magnus-Formel wie PALM |
| Wind | m/s in der Messhöhe | ja | Bezugshöhe des Log-Windprofils `messhoehen_m.wind` (HOSTRADA 10 m, Steinmühle 8 m). Fehlt sie, gilt 10 m als vermerkte Annahme (`fall.json`, `antrieb.wind_hoehe_herkunft`, HERKUNFT.md). Im Protokoll gilt `wind` = `wind_gemessen` nach dem Zeitabgleich. Den Mindestwind setzt der Fall je Rechenart in der Reihenkopie ([DECISIONS](../../DECISIONS.md) W1). |
| Druck | hPa im Protokoll, Pa in der geladenen Reihe | ja, mit dokumentierter Füllregel | `reihe_laden` multipliziert `p_hpa` mit 100. Für den Bodendruck mittelt der Fall die Vorlaufstunden und bei LES und RANS zusätzlich die Stunden des gewählten Rechenfensters (Θ, q, `p_surf`/`surface_pressure`, DECISIONS 21.12., S0-2). |
| Richtung | Grad, meteorologisch | je nach Wind und Fall | `richtung_gemessen` darf leer sein. Für LES mit stündlicher Richtung ergänzt die Fallkopie fehlende Richtungen bei Wind. Die Regeln für feste Richtung, Windstille und sich aufhebende Richtungen stehen unter [Windrichtung](#45-windrichtung-wenn-sie-fehlt). |
| Global, diffus, langwellig | W/m², horizontal | nein | fehlt sie: clear-sky; die Reihe behält den Messwert, gerechnet wird mit global ≥ 0 und diffus zwischen 0 und global (unten) |
| Wassertemperatur | °C | nein | |

Neben dem Protokoll liegen nur noch `HERKUNFT.md` und bei Gesamtreihen die Periodenmerker
`<name>_perioden.json` (Abschnitt 4.10); `reihe_bauen.py` zählt diese drei Dateien als eigene und überschreibt
mit `--ersetzen` nur Protokoll und `HERKUNFT.md`. Die Rechenregeln für TRY und CSV (Lesen, Stunden, Fenster,
Protokoll, Annahmen, Herkunftstexte, Schreiben) stehen einmal in `klimacheck_core.reihen_import`; Skript und
Oberfläche rufen dieselben Funktionen (Block C, creu 24.12.2026).

**Strahlung: Messwert behalten, Rechenwert begrenzen** (Entscheidung creu 24.12.2026).
`antrieb.reihe_laden` verwendet für alle Reihen global = max(global, 0)
und diffus = min(max(diffus, 0), global). Die Differenz im Strahlungseingang
ist dadurch nichtnegativ. In PALM wird die direkte horizontale Komponente
anschließend für die Flächenprojektion durch den Zenitkosinus mit numerischer
Untergrenze geteilt. [Behandlung tiefer Sonne](methode-les-tagesgang.md#45-gemessener-antrieb-messreihe)
Protokoll, Reihenkopie und Roh-CSV behalten in `sw_global` und
`sw_dif` den Messwert, `lw` bleibt unverändert; `sw_dir` im Protokoll einer CSV und einer Stationsreihe
(`station_antrieb.py`) wird mit derselben Funktion (`reihen_import.sw_dir_begrenzt`) aus den begrenzten Werten gebildet
(global und diffus erst auf ≥ 0, diffus dann auf höchstens global; global −2 und diffus −3 ergeben 0); vorhandene
Stationsreihen werden dafür nicht neu gebaut. PALM bekommt `sw_dir` nicht, es bildet die Direktstrahlung selbst aus
global und diffus. Die CSV-Prüfung nimmt global und diffus ab −4 W/m² an (untere
Grenze physikalisch möglicher Werte nach BSRN, [Long und Dutton 2002](../literatur/literatur.md#long_dutton2002_bsrn_qc),
S. 1) und lehnt darunter mit Zeilennummer ab (Fehlkennungen wie −999); diffus über
global wird nie abgelehnt. `antrieb.strahlung_pruefen` stuft diffus über global ein, negative Werte gehen dabei mit 0
ein; die Einstufung steuert nur die Meldung, nicht die Begrenzung. Minimal ist:

- bei global > 50 W/m² und Zenitwinkel < 75°: diffus/global < 1,05;
- bei global > 50 W/m² und Zenitwinkel 75° bis unter 93°: diffus/global < 1,10 (BSRN, S. 3, „Diffuse Ratio“; BSRN
  lässt genau 75° offen, hier zählt 75° zum zweiten Bereich);
- bei global ≤ 50 W/m² oder Zenitwinkel ≥ 93°: Differenz bis 5 W/m², **eigene Annahme** (creu 24.12.2026), denn BSRN
  hat dort keinen Test.

Alles darüber ist groß. Der Zenitwinkel kommt aus `antrieb.cos_zenit` (Sonnenformel wie PALM) mit der Stationslage,
projizierte Lagen nach WGS84 umgerechnet, und der Stunde in UTC. Das BSRN-Dokument nennt keine Mittelungszeit; hier
werden die Grenzen auf Stundenwerte angewendet. Ohne bekannte Lage (`reihe_bauen.py csv` ohne Zuordnung) stehen nur
Anzahl und größte Abweichung da, Einstufung „ohne Lage nicht möglich“. Gibt es Abweichungen, nennen `HERKUNFT.md` der
Reihe (CSV, Upload und Stationsweg `antrieb_bauen.py`/`station_antrieb.py`), die Antwort des Uploads und die Ausgabe
von `reihe_bauen.py csv` die Anzahl minimaler und großer Abweichungen, bei großen die größte Differenz und bis zu zehn
Zeitpunkte in UTC, sowie die Anzahl negativer Werte; ohne Abweichung steht dort nichts. Beim Fallbau zählen nur die
Stunden, die `antrieb.strahlung_reihe` an PALM übergibt (ab Rechenbeginn; der Vorlauf rechnet clear-sky), nur bei LES
und nur, wenn dort begrenzt wurde: `fall.json` (`antrieb_reihe.strahlung_begrenzt`) und Einzelbericht ab Schema 6.
Gemessene Strahlung geht nur bei LES an PALM; Oberfläche und RANS rechnen clear-sky und erhalten keine Angabe. TRY und
HOSTRADA haben keine Stationslage, dort zählt die Lage des Falls. Wird eine eigene Reihe nachträglich zugeordnet
(`messreihe.zuordnen`, Oberfläche und `reihe_bauen.py zuordnen`) und hat sie begrenzte Stunden, hängt die Zuordnung den
Strahlungsabschnitt mit der neuen Lage eingestuft an `HERKUNFT.md` an und vermerkt, dass er die frühere Angabe ersetzt.

Daraus konstruiert `antrieb.py` die Profile mit festen Annahmen. Θ ist bis zur Mischungsschichthöhe z_i
konstant, die Höhe folgt der Parcel-Methode (Holzworth). q ist höhenkonstant. Der Wind folgt einem
logarithmischen Profil bis 200 m, darüber ist er konstant. Die Richtung folgt [DECISIONS](../../DECISIONS.md) W2:
LES mit Messreihe rechnet mit der Richtung je Stunde, Oberfläche, RANS und Idealtag mit fester Richtung je Lauf. Die
Ränder sind horizontal homogen. Diese Annahmen gelten für Idealtag, Messung und TRY gleichermaßen. Was das Futter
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
82 von 98 Stunden unter 2 m/s.

**Schnitt 0.2 (23.12.2026, [DECISIONS](../../DECISIONS.md) W4 und W6):** Die drei Auszüge je Projekt entfallen. Sie
liegen unverändert unter `<KC_DATEN>/archiv/reihen-0.1/projekte/<projekt>/klima/<name>/` (HERKUNFT.md mit Grund
und SHA-256 je Datei). Ein Fall nimmt den Tag aus der TRY-Gesamtreihe der Zelle (Abschnitt 4.10). Rezepte und
Projekte, die noch auf einen Auszug zeigen, werden nicht umgestellt; Laden und Fallanlage melden „Reihe mit dem
Schnitt 0.2 entfallen, Gesamtreihe mit Periode verwenden“ (`klimacheck_core.messreihe.ENTFALLEN_0_2`). Es bleiben
die Steinmühle-Messreihen, `liebig/try2015_hitze_still` und `mof_sapflow/mofwiese_20180623`.

### 4.3 Eigene Messung

**Futter:**
- Stationsexport mit T, rH und Wind (Stundenmittel).
- Metadaten: Betreiber, Koordinaten, **Messhöhe**, Zeitzone, Lizenz, Abrufdatum. Für die Steinmühle fehlen
  Koordinaten, Messhöhe und Lizenz (`eingaben/station_2026-06/HERKUNFT.md`).
- Strahlung und Druck vom DWD, weil die Schulstation sie nicht misst.
- Optional die Wassertemperatur.

**Adapter:** `antrieb_bauen.py` (Rezept) → `station_antrieb.py` → Reihe (`<name>_protokoll.json`,
`<name>_antrieb.json`). Die Modellzeit ist fest MEZ (UTC+1) wie in `reihe_bauen.py`; das Protokoll hält
`zeit_modell_utc` 1.0 und den Zeitbezug im Klartext (`zeitbezug`) fest (Projektleiter 22.12.2026, ersetzt die
Zeitzone aus der INX). Das Rezept nennt die Stationszeit (`station_utc`) und die feste Richtung (`richtung`); beide haben
keine Vorgabe (creu 24.12.2026). Fehlt `station_utc`, bricht `station_antrieb.py` mit Meldung ab. Die Station misst keine
Richtung, deshalb ist `richtung` nach Grundsatz W2 Pflicht, außer die Reihe ist durchgehend windstill; dann steht die
Richtung null mit der Herkunft „Windstille“ im Protokoll. Eine angegebene Richtung steht wie bei CSV mit der Herkunft
„--richtung“ (`richtung_herkunft`) im Protokoll und gilt im Fall als vorgegeben (`antrieb.richtung_art`). Reihen, die
vorher gebaut wurden, haben keine `richtung_herkunft`; ihre feste Zahl gilt weiter als vorgegeben.

**Grenzen der Steinmühle-Reihe:**
- Wind seit 23.12.2026 ohne Anhebung, wie gemessen ([DECISIONS](../../DECISIONS.md) W1); der gemessene Wind liegt in
  allen 48 Stunden unter 2 m/s.
- Richtung fest 180° (Rezeptfeld `richtung`), weil die Station keine misst.
- Strahlung aus 20,4 km Entfernung (DWD 01639).
- Die gemessene Bodenfeuchte des Wäldchens geht nicht ein (2.4).

### 4.4 Adapter zu anderen Modellen

Keiner. Mit dem ENVI-met-Ausbau (Entscheidung 22.12.2026) schreibt `station_antrieb.py` keine FOX- und
SIMX-Dateien mehr, und es gibt keinen Weg FOX → Reihe. Die früher geschriebenen Dateien liegen unter
`<KC_DATEN>/archiv/envimet/`. Ein Adapter für Antriebsdateien anderer Modelle bliebe ein eigener Auftrag.

### 4.5 Windrichtung, wenn sie fehlt

Die Schnittstelle erfasst stündliche Richtungen, soweit sie in der Reihe
vorliegen. In LES werden sie für jede Stunde in das Modellgitter gedreht.
Oberflächenmodus, RANS und Idealtag verwenden eine feste Richtung für den
jeweiligen Fall. Bei Reihen entsteht sie nach den dokumentierten
Richtungsregeln oder als ausdrücklich angegebene Vorgabe.

Eine Ableitung fehlender Richtungen aus Wettermodell oder Reanalyse war ein
früherer Vorschlag. Die Regeln des implementierten Weges folgen unten.
[Reihenimport und Herkunft](../meteo-schnittstelle.md) · [DECISIONS W2](../../DECISIONS.md).

**Grundsatz (Entscheidung creu 24.12.2026):** Wind über 0 ohne Richtung kommt in keiner Rechnung vor. Die Richtung
steht in den Daten, ergibt sich bestimmt aus ihnen oder ist ausdrücklich vorgegeben, nie ein stiller Ersatzwert (auch
nicht 0° oder das Mittel aller Tage). Maßgeblich ist der Rechenwind, also der Wind nach dem Mindestwind:

- Upload und Kommandozeile prüfen gleich (`reihen_import.richtung_pruefen`): Gibt es Stunden mit Wind über 0 und
  Richtung, ist keine feste Richtung zulässig; gibt es Wind über 0, aber in keiner dieser Stunden eine Richtung, ist
  die feste Richtung Pflicht; ist es durchgehend windstill, wird keine verlangt, eine angegebene angenommen, sonst
  steht im Protokoll `richtung` null mit Herkunft „Windstille“. Richtungswerte bei Wind 0 zählen nicht.
- Das Übersichtsmittel im Protokoll (6–20 Uhr der nutzbaren Tage, dort leer aus allen Stunden mit Wind und Richtung,
  mit Vermerk) ist nur Anzeige und geht in keinen Fall ein.
- LES: Richtung je Stunde, Lücken nach W2. Bei Windstille ohne Richtung wird gebaut; `fall.json`, Bericht und Anzeige
  nennen keine Richtung, der Puffer hat auf allen Seiten die größte Stufenbreite (`puffer_zusatz`
  „windstill_ohne_richtung“).
- Oberfläche und RANS: Richtung des Falls aus 6–20 Uhr Ortszeit des Lauftags (`antrieb.richtung_des_falls`); hat der
  Tag keine, aus den nach W2 interpolierten Richtungen der Reihenkopie, mit Vermerk. Hat auch die Reihenkopie keine
  und ist der Rechenwind über 0 (Mindestwind), braucht der Fall eine feste Richtung: Formular, Hauptseite, Batch
  (`richtung_fest`) und Kommandozeile (`fall_bauen.py --richtung-fall`) fragen sie genau dann ab
  (`fallrezept.richtung_bedarf`), ohne sie bricht das Anlegen mit Meldung ab. Sie steht in der Reihenkopie mit Herkunft
  „im Fall vorgegeben“; hat die Reihe eine Richtung, wird eine solche Angabe abgelehnt. Gleiches gilt für LES aus einer
  Reihe ohne jede Richtung.
- Eine Prüfung im Kern vor dem Bau sichert das für alle Wege ab (`antrieb.richtung_grundsatz_pruefen`).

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

Die Bodenfeuchte ist ein Startwert. Standardmäßig setzt KlimaCheck in jeder
Schicht 0,25 m³/m³ ein. Für einen Fall können acht eigene Startwerte,
auch aus Messungen abgeleitete Werte, über `soil_moisture` eingegeben werden.
Der Standardfall Wald verlangt diese Eingabe. Die Zuordnung von
Messtiefen zu den acht Schichtmitten (0,005 … 2,0 m) erfolgt vor der Eingabe.
Im Oberflächenmodus und in RANS stehen die Werte in der Namelist unter
`soil_moisture`, bei LES unter `soil_m` in der PALM-meteo-YAML. Daraus
schreibt PALM-meteo `init_soil_m` in den dynamischen Treiber.
Der Wetterreihenimport verarbeitet Luft- und Strahlungsdaten sowie optional
Wassertemperatur. Angaben zur Bodenfeuchte werden separat am Fall gesetzt.

**Historische Festlegung vom 15.11.2026:**
- Damals war die Eingabe eines eigenen Tiefenprofils nicht vorgesehen, weil
  in der Regel nur der Oberboden gemessen wurde. Der aktuelle Fallbau kann
  ein aus Messwerten abgeleitetes schichtweises Startprofil übernehmen.
- Die Wäldchen-Messungen der Steinmühle sind für den Standort begründbar übertragbar: Der Standort steht auf
  Bauschutt mit Mutterboden, einem Kultisol.
- PALM wird nicht an das Bodenprofil von ENVI-met angeglichen. Jedes Modell behält sein Standardprofil.
  ENVI-met nutzt den Boden als Randbedingung, PALM hat ein gekoppeltes Landoberflächenmodell. Diese Kopplung ist
  auf das eigene Profil abgestimmt, deshalb sind die ENVI-met-Schichten für PALM keine Wahrheit.

### 4.9 Schwachwind und Windstille

**Stand 23.12.2026 ([DECISIONS](../../DECISIONS.md) W1):** Reihen heben den Wind nicht mehr an
(`wind` = `wind_gemessen`, Option `--wind-min` entfallen). Der Mindestwind gilt je Fall und Rechenart, nur bei
Oberflächenmodus (Vorgabe 0,5 m/s) und RANS (2 m/s); neue LES-Fälle rechnen immer mit dem gemessenen Wind
(Ergänzung F2, Abschnitt 4.10). Der Text dieses Abschnitts beschreibt den Stand davor und die Schwachwindprobe.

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
- Reihe wie gemessen: seit 23.12.2026 jede neue Reihe. Beispiel aus der Zeit davor
  `projekte/liebig/klima/try2015_hitze_still` (gebaut mit `--wind-min 0`, `wind_angehoben` = 0; TRY 2015
  extremer Sommer, 08.–10.07., gemessener Wind 0,3–2,4 m/s).
- Die Oberfläche zeigt bei jeder Messreihe die feste Richtung für PALM und, nur bei einer Ausnahmereihe mit
  eingebautem Mindestwind, in wie vielen Stunden der Wind angehoben wurde.
- Projekte können eine fertige Reihe direkt nennen: im Projektrezept
  `{"name": "try2015_hitze_still", "art": "messung", "reihe": "klima/try2015_hitze_still/try2015_hitze_still_protokoll.json"}`
  statt eines Antriebsrezepts.
- Rechenprofil `les_mittag`: LES 12–15 Uhr Ortszeit, sonst wie `les_standard`. Kurz genug für eine
  Probe, und es liegt in der Zeit stärkster Einstrahlung.

**Die Probe.** Liebigstraße, Ist-Zustand, je ein Paar mit und ohne Mindestwind. Historisch (vor 0.2): Die
Klimabedingung `try2015_hitze` ist mit dem Schnitt 0.2 entfallen ([DECISIONS](../../DECISIONS.md) W4/W6; Reihe
unter `archiv/reihen-0.1/projekte/liebig/klima/try2015_hitze`, der Aufruf meldet „Reihe mit dem Schnitt 0.2
entfallen“). Heute entspricht dem Paar ein Fall aus der TRY-Gesamtreihe mit Datum (08.–10.07.) und je einem
Mindestwind (Abschnitt 4.10).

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

**Bodenstart bleibt im Vergleich gleich.** Die Bodenfeuchte startet mit dem
eingestellten Schichtprofil oder dem Standardwert 0,25 m³/m³
(Abschnitt 4.8). Im Vorlauf bleibt sie fest. Die tatsächliche Bodenfeuchte
hängt von Bodenart, Verdichtung und Bewässerung ab und ändert sich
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
  `"gesamt": true` und in `tage` alle Tage, für die Vortag 0 Uhr MEZ minus 1 h bis Folgetag 1 Uhr MEZ (51 Stunden)
  lückenlos vorliegen. Die Stunde vor Vortag 0 Uhr MEZ braucht der Ausschnitt bei 24 h Vorlauf im Sommer (Lauf ab
  0 Uhr MESZ, unten); so nennt der Kalender nur Tage, die sich auch anlegen lassen (creu 24.12.2026, vorher ab
  Vortag 0 Uhr MEZ). Beim TRY sind das weiter der 03.01. bis 30.12. (die Datei beginnt am 01.01. um 1 Uhr MEZ). Weil TRY ein synthetisches Jahr
  ist, hängt der Ausschnitt beim Anlegen eines Falls den Dezember derselben Reihe davor, wenn der Vorlauf vor den
  1. Januar reicht (creu 24.12.2026).
- Ablage je TRY-Zelle: `gemeinsam/klima/try/<zelle>/reihen/try<jahr>_<variante>_<zelle>/`. Gebaut am
  15.11.2026: extremer Sommer 2015 und 2045 für die Zellen Steinmühle (`507694087595`) und Liebigstraße
  (`508068087732`), je 8760 Stunden, rund 2,9 MB; am 23.12.2026 ohne Anhebung neu erzeugt (nur gemessener Wind,
  alle anderen Stundenfelder gleich).
- Beim Anlegen eines Falls schneidet `klimacheck_core.antrieb.reihe_ausschnitt` den Tag aus: vom Vorlaufbeginn bis
  Folgetag 1 Uhr (MEZ); kopiert wird so viel, wie der Vorlauf verlangt, also 0 Uhr Ortszeit des Lauftags minus 24 h
  oder minus der eingetragenen Vorlaufdauer `surface_spinup_h` bis 72 h (creu 24.12.2026; vorher ab Vortag 0 Uhr MEZ,
  im Sommer fehlte dem Lauf ab 0 Uhr MESZ eine Stunde). Bei 24 h ist das eine Stunde mehr als der Ausschnitt von
  `reihe_bauen.py --von T --bis T` (Test: `test_reihe_bauen.py`, Stunden ab der zweiten gleich). Die feste Richtung für PALM wird für diesen Tag neu gemittelt
  (6–20 Uhr Ortszeit des Lauftags, `antrieb.richtung_des_falls`; Grundsatz in Abschnitt 4.5), außer sie war mit
  `--richtung` vorgegeben. Eingefroren wird nur der Ausschnitt. Oberfläche und Direktaufruf `fall_bauen.py
  --antrieb-reihe` ohne `--rezept` nutzen dafür dieselbe Funktion `fallrezept.reihenkopie` (creu 24.12.2026).
- Ortszeit (Entscheidung creu 24.12.2026): Der UTC-Versatz eines neuen Falls folgt aus der Zeitzone des
  Standortpakets (`paket.json` `zeitzone`) und dem Lauftag, Versatz um 12 Uhr Ortszeit (`klimacheck_core.ortszeit`);
  kein Eingabefeld, keine Vorgabe 2. Am Umstellungstag gilt der Versatz von 12 Uhr, mit Vermerk in `fall.json`
  (`ortszeit`). Für TRY 2045 gelten die heutigen Umstellungsregeln (Annahme). Ohne Paket ist `--utc-versatz` Pflicht.
- Mindestwind je Fall und Rechenart ([DECISIONS](../../DECISIONS.md) W1, umgesetzt und ergänzt 23.12.2026): Die
  Reihe speichert nur den gemessenen Wind (`wind` = `wind_gemessen`, kein `wind_min`). Einstellung `wind_min` des
  Falls nur bei Oberflächenmodus und RANS (Oberfläche „Mindestwind m/s“ unter der Messreihe, Simulationsassistent
  unter den Grundeinstellungen; im Projektrezept `"wind_min"` bei einer Klimabedingung `messung`). Leer gilt die
  Vorgabe der Rechenart: Oberflächenmodus 0,5 m/s, RANS 2 m/s (`klimacheck_core.fallrezept.MINDESTWIND_VORGABE`).
  Neue LES-Fälle rechnen immer mit dem gemessenen Wind: leer und 0 zulässig, über 0 Meldung
  `msg.case_recipe.wind_min_not_for_les` (`fallrezept.mindestwind_les_pruefen`, Ergänzung F2); eine Rezeptkopie
  auf LES aus einer Vorlage mit angehobenem Wind wird abgelehnt (`msg.case_recipe.copy_les_with_raised_wind`).
  Angewandt wird genau einmal beim Anlegen des Rezepts (F1): `klimacheck_core.antrieb.mindestwind_anwenden` rechnet
  `wind = max(wind_gemessen, wind_min)` immer aus `wind_gemessen`, auch bei `wind_min` im Kopf, und schreibt
  `wind_min`, `wind_min_herkunft` („rezept“ oder „vorgabe_rechenart“) und `wind_angehoben` in die Reihenkopie im
  Jobordner; das Fallrezept hält die Zahl fest. Der Fallbau liest nur diese Kopie und hebt nichts an. Vorhandene
  Rezepte und Kopien bleiben unverändert, lesbar und baubar (F3). Der Idealtag bleibt unverändert. Der
  Schwachwindvergleich (Abschnitt 4.9) braucht keine eigene `_still`-Reihe.
- Direktaufruf `validation/palm/les_tag/fall_bauen.py --antrieb-reihe <protokoll>` (Nachträge zu S1, 23.12.2026)
  wie die Oberfläche: Ohne `--rezept` bestimmt der Fallbau Wert und Herkunft mit `fallrezept.mindestwind`
  (`--wind-min` 0 bis 10 m/s, nur Oberflächenmodus und RANS; sonst die Vorgabe der Rechenart), schreibt die Zahl in
  das Rezept und wendet `mindestwind_anwenden` auf die ganze Reihe an (kein Tagesausschnitt, Richtung und übrige
  Felder bleiben), bevor `fallrezept.vorbereiten` die Kopie `<fall>_antrieb_reihe.json` einfriert. Die
  Quelldatei bleibt unverändert. Fehlt `wind_gemessen` in einer Stunde, bricht der Aufruf vor dem Jobordner ab
  (`msg.forcing.wind_min_requires_measured_wind`). Mit `--rezept` wird die vorhandene Kopie unverändert gelesen.
  `<fall>_fall.json` nennt unter `antrieb_reihe` `wind_min`, `wind_min_herkunft` und `wind_angehoben` aus dem
  Kopf der Kopie. Tests: `test_fall_bauen.py`, `test_mindestwind_*`.
- Oberfläche: „Kalender“ neben „Tagesgang“ zeigt die Monate der Reihe; Farbe = Herkunft (TRY olivgelb,
  Station oder eigene Messung grün, grau = für einen Fall nicht nutzbar), fett rot = Tmax ≥ 30 °C; Klick
  wählt den Tag. Daten: `GET /api/messreihe/kalender`.
- Periodenmerker ([DECISIONS](../../DECISIONS.md) W4, umgesetzt in Block C, creu 24.12.2026): benannte Zeiträume einer
  Gesamtreihe, etwa „Hitze“ 08.–10.07. im TRY2015. Sie stehen in einer eigenen Datei `<name>_perioden.json` neben dem
  Protokoll (`version`, je Merker `name` 1–40 Zeichen, `von`, `bis`, `bemerkung`, `angelegt_am`); das Protokoll bleibt
  bytegleich, Rezepte mit dieser Reihe als Antrieb oder Bodenquelle `try` prüfen und bauen weiter. Nur bei
  Gesamtreihen, alle Tage des Zeitraums müssen nutzbar sein, der Name ist je Reihe eindeutig; geschrieben wird unter
  Sperre und atomar (`klimacheck_core.perioden`). Anlegen und Löschen nur die Verwaltung (Oberfläche oder
  `reihe_bauen.py periode <protokoll> --name … --von … --bis … [--bemerkung …]`, `--entfernen <name>`); wählen kann
  jeder, der die Reihe sieht. Im Kalender stehen die Merker als Knöpfe über den Monaten: Ein Klick hebt die Tage
  hervor und wählt den ersten. Ein Merker legt keine Fälle an und ändert keine Regel; ein Fall bleibt ein Tag. Ist
  die Datei beschädigt, meldet der Kalender das und bleibt benutzbar.

**Beispiel Liebigstraße, 10.07.2015:** Der Ausschnitt aus der Gesamtreihe stimmt in allen 50 Stunden mit
`try2015_hitze` überein. Die Richtung für PALM ist 31,8° (nur dieser Tag) statt 66,9° (Mittel über
08.–10.07.); mit Mindestwind 2 m/s (RANS-Vorgabe) werden 43 der 50 Stunden angehoben.

**Noch nicht:**
- ein Fall über einen ganzen Merkerzeitraum oder mehrere Tage (heute ein Tag: Vorlauf und LES-Fenster an diesem Tag);
- Quellen mischen (Lücken der Messung aus einer anderen Quelle füllen, Herkunft je Stunde in `quelle`);
  der Kalender liest `quelle` je Stunde schon, wenn es sie gibt;
- Station plus DWD als Gesamtreihe: `antrieb_bauen.py` schreibt weiter Fenster.

## 5. Folgerungen

1. **Ein Zwischenformat für alle Punktquellen.** Die Reihe ist der Vertrag zwischen Adaptern und PALM.
   Zu erweitern sind Bodenfeuchte und Bodentemperatur nach Tiefe; Richtung je Stunde (W2) und Messhöhen
   trägt die Reihe inzwischen. Ein neuer Weg ist dann nur noch ein Adapter Quelle → Reihe.
2. **Jede Reihe trägt ihre Herkunft und ihre Annahmen** (feste Richtung, Strahlungsquelle und Abstand,
   fehlende Metadaten; den Mindestwind trägt seit 23.12.2026 nicht mehr die Reihe, sondern die Reihenkopie des
   Falls, [DECISIONS](../../DECISIONS.md) W1). Das steht heute in `HERKUNFT.md` und im Protokoll. Die
   Oberfläche sollte es zeigen; das ist der Vorschlag vom 15.11.2026.
3. **Reihenfolge der Adapter (Vorschlag):**
   1. Boden aus Messung (kleiner Aufwand, direkter Nutzen für Kimos Wäldchen und für Entsiegelung).
   2. DWD-Wind mit Richtung.
   3. TRY-Datei direkt.
   4. Wettermodell über PALM-meteo, als eigenes Vorhaben.

   (Der frühere Punkt „FOX → Reihe“ entfällt mit dem ENVI-met-Ausbau vom 22.12.2026.)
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
| HOSTRADA-Monatsdateien (DWD OpenData) | `gemeinsam/klima/hostrada/<parameterverzeichnis>/`, unverändert | `SHA256SUMS` und `download_<zeitraum>.log` im Ordner `hostrada/`; `hostrada_holen.py` (Abschnitt 8) |
| Reihe aus HOSTRADA für eine Zelle | `projekte/<projekt>/klima/<name>/` | `reihe_bauen.py hostrada`; `HERKUNFT.md` mit Dateien, SHA-256, Abrufdatum, Lizenz, Umrechnungen |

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

**Upload in der Oberfläche** ([DECISIONS](../../DECISIONS.md) W5, umgesetzt in Block C, creu 24.12.2026). „Reihe
hochladen“ neben „Kalender“ unter **Wetter → Zeitreihen**:

- *Eigene CSV* (`POST /api/messreihe/hochladen`, Körper die CSV-Datei, Angaben in der Abfrage): Recht
  `wetter_bearbeiten` und Projektleitung des Zielprojekts, die Verwaltung in jedem Projekt; ein Profil mit
  begrenzter Wetterliste lehnt ab. Höchstens 10 MB, UTF-8 oder Windows-1252. Pflichtangaben sind Name, Anbieter oder
  Betreiber, Station oder Gerät, Ort, Stationslage, Abrufdatum, Lizenz, Bearbeitung und der Zeitbezug; Messhöhen
  optional; eine feste Richtung nach dem Grundsatz in Abschnitt 4.5. Gelesen wird wie in `reihe_bauen.py csv`
  (`reihen_import.csv_lesen`, creu 24.12.2026): Spaltennamen ohne Rand-Leerzeichen, Groß-/Kleinschreibung egal,
  doppelte Spalten abgelehnt; unbekannte Spalten nennt die Meldung samt den gültigen Namen, angelegt wird erst nach
  der Bestätigung „Diese Spalten nicht verwenden“ (der Server nimmt genau die bestätigte Liste an, Kommandozeile
  `--nicht-verwenden`), HERKUNFT.md nennt sie. Deutsches Excel: Semikolon mit Dezimalkomma oder -punkt, Zeit auch
  als `TT.MM.JJJJ HH:MM[:SS]` (UTC); ganz leere Endzeilen werden übergangen, Tausendertrennzeichen nicht angenommen.
  Geprüft wird mit Zeilennummer: volle Stunden in UTC ohne Versatz, keine Lücke, keine doppelte Stunde, keine leeren
  oder nicht endlichen Werte, Strahlung ganz oder gar nicht, Wertebereiche (`t_c` −60 bis 60 °C, `rh` 0 bis 100 %,
  `wind` 0 bis 75 m/s und `wasser_c` −2 bis 40 °C nach WMO-No. 8, Ausgabe 2008, Annex 1.B, `richtung` 0 bis 360°,
  `p_hpa` 800 bis 1100, global und diffus ab −4 W/m², global höchstens Sa·1,5·µ0^1,2 + 100 und diffus höchstens
  Sa·0,95·µ0^1,2 + 50 W/m² mit Sa = 1368 W/m² · 1,034 und µ0 dem größten Kosinus des Zenitwinkels ± 1 h um den
  Zeitstempel (nachts 0, ohne Lage 1), `lw` 40 bis 700 W/m², BSRN; diffus über global wird nur eingestuft,
  Abschnitt 3) und mindestens ein nutzbarer Tag. **Zeitbezug** (Pflicht, ohne Vorauswahl): „Mittel um die volle
  Stunde oder Augenblickswert“, „Mittel der Stunde davor“ (Wert zur Stunde h aus den Zeilen h und h+1) oder „Mittel
  der Stunde danach“ (aus h−1 und h); Geschwindigkeit und Skalare gemittelt, Richtung mit `antrieb.richtungsmittel`,
  die Randstunde ohne Partner entfällt; Prüfung und Strahlungsbericht an den Originalzeilen. **Druck:** Lücken in
  `p_hpa` werden zwischen Messwerten linear gefüllt, am Rand mit dem nächsten Messwert; fehlt die Spalte, gilt
  1000 hPa. Die Stunden tragen im Protokoll `p_hpa_herkunft`; Dialog, Antwort, HERKUNFT.md (Anzahl, längste Lücke),
  `fall.json` (`druck.quelle` `messreihe_mittel_gefuellt` oder `messreihe_annahme`) und Einzelbericht nennen es. Gebaut wird immer eine Gesamtreihe: die Rohdatei als
  `projekte/<p>/eingaben/<name>/reihe.csv` mit `HERKUNFT.md` aus den Angaben, die Reihe in
  `projekte/<p>/klima/<name>/`, zugeordnet wie mit `messreihe.zuordnung`. Gibt es den Namen schon, wird nichts
  überschrieben; bei jedem Fehler bleibt nichts liegen. Eine Vorlage liefert `GET /api/messreihe/vorlage`.
- *DWD-TRY* (`POST /api/admin/try/hochladen`, nur Verwaltung): ZIP aus dem Klimaberatungsmodul oder eine `.dat`,
  höchstens 50 MB, entpackt höchstens 100 MB. Übernommen werden nur TRY-Dateien (`TRY<jahr>_<kachel>_<Jahr|Somm|Wint>.dat`,
  Kopf mit Rechts- und Hochwert, 8760 Stunden) und das Handbuch (PDF), flach, ohne Pfade aus der ZIP; genau eine
  Kachel. Neue Kachel: Ordner wie `try_holen.py` mit `HERKUNFT.md` (Bezugsweg, Abrufdatum, Nutzung, Quellenvermerk)
  und `eingaben.sha256`. Vorhandene Kachel: fehlende Dateien kommen dazu, `eingaben.sha256` und `HERKUNFT.md`
  („Ergänzt am …“) werden nachgeführt; gleiche Prüfsumme nutzt die vorhandene Datei, eine andere Prüfsumme lehnt
  ab, ohne etwas zu ändern. Vorhandene Dateien prüft der Upload selbst (creu 24.12.2026): weicht eine vom Eintrag in
  `eingaben.sha256` ab, Meldung und nichts geändert; fehlt eine eingetragene Datei und hat der Upload ihre
  Prüfsumme, wird sie wieder ergänzt, sonst abgelehnt; liegt eine Datei ohne Eintrag vor und hat der Upload denselben
  Inhalt, wird der Eintrag nachgetragen. Scheitert ein Schritt, haben auch `eingaben.sha256` und `HERKUNFT.md` wieder
  den alten Inhalt. Die Verwaltung wählt die zu bauenden Gesamtreihen (vorgewählt die Sommer-Varianten),
  Namen `try<jahr>_<variante>_<kachel>`; eine vorhandene Gesamtreihe bleibt unverändert und wird gemeldet.

Danach ist die neue Reihe gewählt; der Tag kommt aus dem Kalender. Die Rechenregeln sind dieselben wie bei
`reihe_bauen.py` (`klimacheck_core.reihen_import`); TRY-Ablage aus `try_holen.py` und Upload teilen
`reihen_import.try_ablegen` und die Herkunftstexte.

**Aufrufe:**

```bash
cd ~/dev/klimacheck && . ~/.config/klimacheck/umgebung.sh; PY=.venv/bin/python
$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge> --trocken   # Login, zeigt die Zelle
$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge>             # lädt und legt ab
D=$KC_DATEN/gemeinsam/klima/try/507694087595
$PY site/gemeinsam/scripts/reihe_bauen.py try $D/TRY2045_507694087595_Somm.dat --von 08-09 --bis 08-11 \
    --ziel $KC_DATEN/projekte/<p>/klima/<name> --trocken
$PY site/gemeinsam/scripts/reihe_bauen.py try $D/TRY2045_507694087595_Somm.dat --ganz \
    --ziel $D/reihen/try2045_somm_507694087595                                 # Gesamtreihe für den Kalender
$PY site/gemeinsam/scripts/reihe_bauen.py csv $KC_DATEN/projekte/<p>/eingaben/ecowitt_2026-07/reihe.csv \
    --ziel $KC_DATEN/projekte/<p>/klima/ecowitt_2026-07
$PY site/gemeinsam/scripts/reihe_bauen.py periode $D/reihen/try2045_somm_507694087595/try2045_somm_507694087595_protokoll.json \
    --name Hitze --von 2045-08-08 --bis 2045-08-12                         # Periodenmerker (4.10)
```

## 8. HOSTRADA aus dem lokalen Spiegel

Festlegungen des Projektleiters vom 22.12.2026 (DECISIONS, Datenbezug (1)–(8)). HOSTRADA („High-resolution grids
of hourly variables for Germany“, Version 1.0, [dwd_hostrada2024](../literatur/literatur.md#dwd_hostrada2024))
liefert stündliche 1-km-Raster in EPSG:3034. Methodenquelle ist [kraehenmann2016](../literatur/literatur.md#kraehenmann2016);
sie beschreibt die Vorgängerraster 1995–2012. Quellen je Standort in der Reihenfolge der Vorauswahl: HOSTRADA,
TRY, eigene Messreihe; alle gleichrangig als Antrieb und als Bodenquelle. Fehlt eine Quelle oder ein Monat,
bricht der Bau mit einer Meldung ab; es gibt kein Ausweichen.

**Spiegel.** `hostrada_holen.py --von JJJJ-MM --bis JJJJ-MM [--parameter …]` lädt die Monatsdateien unverändert
nach `<KC_DATEN>/gemeinsam/klima/hostrada/<Parameterverzeichnis>/` (`wget -c`, Wiederholungen) und führt
`SHA256SUMS` und das Download-Protokoll im Ordner `hostrada/`. Kein Login, keine Registrierung, Lizenz GeoNutzV.
Im selben Ordner liegen die Datensatzbeschreibungen `DESCRIPTION_gridsgermany_hourly_hostrada_en.pdf` und
`BESCHREIBUNG_gridsgermany_hourly_hostrada_de.pdf` (Stand 05.07.2024, SHA-256 in `SHA256SUMS` und `HERKUNFT.md`
des Archivs, geprüft 22.12.2026). Messhöhen laut DESCRIPTION, Abschnitt ABSTRACT: „wind speed and direction (at 10m
height)“; Temperatur, Taupunkt, relative Feuchte und Mischungsverhältnis „at 2m height“.

**Befunde am Juni 2026** (alle 11 Dateien vollständig gelesen, Projektleiter): Gitter 720 × 938, X ab 3670500,
Y ab 2242500, aufsteigend, 1000 m; 720 Stunden 01.06. 00 UTC bis 30.06. 23 UTC lückenlos; Landmaske je Stunde
gleich; in den Zellen Liebig (3916500/2672500), Steinmühle (3915500/2668500) und MOF-Mitte (3910500/2676500)
kein Fehlwert.

| Variable | Einheit in der Datei | Zeitbezug | Verwendung |
| --- | --- | --- | --- |
| `tas` | °C × 0,1 | Augenblickswert zur vollen UTC-Stunde | t_c; Bodenquelle `hostrada` |
| `hurs` | % × 0,1 | Augenblickswert | rh |
| `tdew` | °C × 0,1 (long_name „Daily Mean“ falsch) | stündlicher Augenblickswert | eo für die Gegenstrahlung |
| `mixr` | g/kg × 0,1 | Augenblickswert | nicht verwendet |
| `ps`, `psl` | hPa, ganzzahlig, obwohl units = „Pa“ | Augenblickswert | p_hpa = ps; psl nicht verwendet |
| `sfcWind` | m/s × 0,1 | Augenblickswert | wind; Höhe 10 m laut Datensatzbeschreibung (`--wind-hoehe` nur zum Überschreiben) |
| `sfcWind_direction` | Grad, ganzzahlig, Nord als 0 und 360, kein Calm-Code | Augenblickswert | richtung |
| `clt` | Achtel | Augenblickswert | c = clt/8; Klasse des Direktanteils |
| `uhi` | °C × 0,1 | Augenblickswert | nicht verwendet: in `tas` enthalten |
| `rsds` | W/m² × 0,1 | Wert mit Stempel t = Mittel über [t − 1 h, t); `time_bnds` der Datei ([t, t + 1 h)) falsch | sw_global |

Der Zeitbezug von `rsds` ist am Juni 2026 für die Zelle Steinmühle geprüft und deckt sich mit der
DWD-Beschreibung und dem TRY-Handbuch ([bbsr2017try](../literatur/literatur.md#bbsr2017try): B, D, A sind Mittel
der vergangenen Stunde).

### 8.1 Lage und Zelle

Gebietsmitte aus der Georeferenz des Pakets (`standort.lage_aus_paket`): Transform des Bezugsrasters
`gebaeude_hoehe_m.tif` · (Spalten/2, Zeilen/2), EPSG und Drehung aus `paket.json`; `paket.json` `breite`/`laenge`
werden nicht verwendet. Zelle = 1-km-Zelle in EPSG:3034, die die Gebietsmitte enthält; Zellmitten auf …500 m,
ein Punkt auf der Zellgrenze gehört zur östlichen bzw. nördlichen Zelle (`standort.zelle_3034`). Beim
Datenneubau steht sie in `paket.json` als `zelle_3034`. `origin_lat`/`origin_lon` sind einheitlich die exakte
untere linke Ecke des Modellgitters (`standort.ecke_wgs84`): PALM liest „latitude of lower left corner“
(`netcdf_data_input_mod.f90:454`) und überschreibt mit Static-Treiber die Namelist-Werte
(`check_parameters.f90:764–767`); KlimaCheck setzt die Namelist gleich. Liebig: Gebietsmitte 50,80473° N,
8,76759° O → Zelle 3916500/2672500 (= TRY-Kachel 508068087732).

### 8.2 Reihe aus HOSTRADA

```bash
$PY site/gemeinsam/scripts/reihe_bauen.py hostrada (--zelle <rw> <hw> | --paket <paketordner>) \
    --von JJJJ-MM-TT --bis JJJJ-MM-TT [--wind-hoehe <m>] [--direktanteil n] \
    --ziel $KC_DATEN/projekte/<p>/klima/<name> [--trocken]
```

Der Reihenbau liest von 0 Uhr MEZ am Tag vor `--von` bis 1 Uhr MEZ am
Tag nach `--bis`, `rsds` eine Stunde darüber hinaus. Dieses Fenster
wird als fertige Reihe in den Fall übernommen. Ein LES-Fall mit Beginn um
0 Uhr MESZ braucht bei 24 Stunden Vorlauf bereits den Wert um 23 Uhr MEZ
zwei Kalendertage vor dem Lauftag. Für einen solchen Fall muss die gebaute
Reihe früher beginnen, etwa mit `--von` am Tag vor dem geplanten Lauftag.
Bei verlängertem Vorlauf ist dessen voller Bedarf zu berücksichtigen.

- t_c = tas, rh = hurs (2 m), wind = sfcWind (10 m, Bezugshöhe des Log-Windprofils), richtung = sfcWind_direction,
  p_hpa = ps. Protokoll: `messhoehen_m` und `messhoehen_herkunft` (Fundstelle oder „überschrieben mit --wind-hoehe“).
- sw_global um die volle Stunde t = (rsds(t) + rsds(t + 1 h))/2, also das Mittel über [t − 1 h, t + 1 h).
- sw_dif = sw_global · (1 − Direktanteil), Direktanteil = ΣB/Σ(B + D) aus der TRY2015 Jahr derselben Zelle je
  Klasse (eigene Ableitung „Version 2“, Struktur nach [bbsr2017try](../literatur/literatur.md#bbsr2017try)
  Kap. 4.6.2). Klasse: Bedeckung N (`n`) oder N × Sonnenhöhe in der Mitte der Vorstunde (< 10°, 10–30°, ≥ 30°;
  `n_sonnenhoehe`). Vorgabe ist `n_sonnenhoehe` (Projektleiter 22.12.2026), `--direktanteil n` nur zum
  Überschreiben. Klassenwert energiegewichtet ΣB/ΣG (Projektleiter 22.12.2026): je Klasse gibt Σ G·(1 − ΣB/ΣG)
  genau ΣD, das ungewichtete Stundenmittel von B/G nicht (Herleitung in
  [eigene-physik.md](eigene-physik.md)). Grundlage: `scripts/direktanteil_pruefen.py` an der TRY2015 Jahr der
  Liebig-Zelle 508068087732 (gerade gegen ungerade Tage, 4543 Stunden mit G > 0 und N ≤ 8, mittleres D
  124,4 W/m²; Lauf 22.12.2026, Arbeitsstand auf f01a0f5), RMSE und Bias (Modell − TRY) der Diffusstrahlung D in W/m²:

  | Auflösung | Klassen | RMSE ΣB/ΣG | Bias ΣB/ΣG | RMSE Mittel B/G | Bias Mittel B/G |
  | --- | --- | --- | --- | --- | --- |
  | konstant | 1 | 82,3 | 0,0 | 123,6 | +47,0 |
  | Monat | 12 | 77,8 | 0,0 | 110,6 | +39,5 |
  | N (`n`) | 9 | 47,8 | +0,5 | 64,9 | +22,6 |
  | N × Sonnenhöhe (`n_sonnenhoehe`) | 27 | 45,1 | +0,6 | 48,8 | +8,7 |

  Kleinste der 27 Klassen: N = 0, Sonnenhöhe < 10°, 37 h; Klassentabelle mit Stunden, beiden Mitteln und Streuung
  in der Ausgabe des Skripts. Fehlt eine Klasse in der TRY: Abbruch.
- lw nach [flerchinger2009](../literatur/literatur.md#flerchinger2009), Tab. 1 und 2: wolkenlos nach Dilley und
  O'Brien (1998, nach Flerchinger et al. 2009) Lclr = 59,38 + 113,7·(To/273,16)^6 + 96,96·√(w/25),
  w = 4650·eo/To, eo in kPa, To in K; Wolken nach Unsworth und Monteith (1975, nach Flerchinger et al. 2009)
  εa = (1 − 0,84·c)·εclr + 0,84·c, εclr = Lclr/(σ·To^4), Ld = εa·σ·To^4; eo aus tdew mit der Magnus-Formel wie
  PALM, c = clt/8, σ wie PALM `sigma_sb`.
  Formel wie gedruckt. Die Fußnote zu Tab. 1 in Flerchinger et al. (2009) nennt für w die Einheit cm; der Zahlenwert von w = 4650·eo/To (eo in kPa, To in K) entspricht mm bzw. kg/m². Die Lesart wie gedruckt ist plausibel: bei 20 °C und Taupunkt 10 °C Lclr ≈ 318 W/m², εclr ≈ 0,76 (als cm gelesen 260 W/m², 0,62), und gegen die vom DWD berechnete TRY-Gegenstrahlung bei N = 0 der Liebig-Zelle Bias +13,6 statt −36,3 W/m². Das Original Dilley und O'Brien (1998) ist nicht eingesehen (Projektleiter 22.12.2026).
- TRY-Handbuch Gl. 4.10 (wolkenlose Gegenstrahlung, [bbsr2017try](../literatur/literatur.md#bbsr2017try)) wird im
  Antrieb nicht verwendet. Nachgerechnet an den Stunden mit N = 0 der TRY der Liebig-Zelle (22.12.2026): Die
  Einheit von ea in Pa ist durch die TRY bestätigt (mit hPa Bias −55,8, mit kPa −86,0 W/m²). Die Koeffizienten
  sind nicht reproduzierbar: Die Handbuchformel liegt +18 bis +21 W/m² über der vom DWD berechneten
  TRY-Gegenstrahlung (2015 Jahr +21,2, Sommer +19,1, Winter +17,8, 2045 Jahr +20,0 W/m²); angepasst ergeben sich
  a ≈ 0,61–0,63 und b ≈ 0,12–0,14 (RMSE 9,7–10,1 W/m²). Vermutlich rechnet der DWD die wolkenlose Gegenstrahlung
  SDLcs mit COSMO-CLM-Werten (TRY-Handbuch Gl. 4.11). Alle Vergleiche hier sind gegen die vom DWD berechnete
  Gegenstrahlung A der TRY, nicht gegen Messungen; ein Vergleich gegen Messung folgt mit Gießen.
- `HERKUNFT.md` der Reihe führt die HOSTRADA-Dateien und Datensatzbeschreibungen
  mit SHA-256, Abrufdaten aus dem Spiegelprotokoll, Lizenz GeoNutzV, Zitierweise,
  Methodenquelle, EUMETSAT CM SAF CLAAS V003 / SARAH V003 laut acknowledgment
  und die Umrechnungen. Zur TRY-Quelldatei der Direktanteile werden der
  Dateiname und im Protokoll die abgeleitete Klassentabelle gespeichert.
  Ihre Eingabeprüfsumme gehört derzeit nicht zum Herkunftsnachweis der Reihe.

### 8.3 Eigene Messreihen

Bevor eine eigene Messreihe in einem Fall verwendet wird, braucht sie einen Standort, die Lage der Station
(Breite/Länge WGS84 oder Rechts-/Hochwert mit EPSG) und daraus die Zelle nach 8.1; sonst bricht der Fallbau ab.
Zuordnen beim Import (Antriebsrezept: `standort`, `station_lage`, `messhoehen_m`; `station_antrieb.py` und
`reihe_bauen.py csv` mit `--standort`, `--lage-wgs84` oder `--lage … --epsg`, `--messhoehe wind=8`; `dwd_holen.py
--rezept` sucht die nächste DWD-Station zur `station_lage` und bricht ohne sie mit
`msg.forcing.dwd_recipe_location_required` ab, Projektleiter 22.12.2026) oder
nachträglich (`reihe_bauen.py zuordnen <protokoll> … --angaben "<woher>"`; in der Oberfläche der Dialog
„Standort und Stationslage zuordnen“ unter Simulation → Wetter, Recht `wetter_bearbeiten`, `POST
/api/messreihe/zuordnen`; Verwaltung `/api/admin/messreihe/zuordnen`; Prüfung im Server mit
`klimacheck_core.messreihe.zuordnung`; der Dialog ordnet nur Reihen aus Projekten zu, die der Zugang bearbeiten
darf, Reihen unter `gemeinsam/` bleiben der Verwaltung). Die Messhöhen je Größe kommen aus Rezept bzw. HERKUNFT
und sind optional; fehlt die Windhöhe, gilt 10 m als Annahme, vermerkt in `fall.json` und in der `HERKUNFT.md` der
Reihe (Projektleiter 22.12.2026). Eine eigene Messreihe heißt
„standortfremd“, wenn ihre Zelle nicht die des Falls ist; `fall.json` kennzeichnet sie (`antrieb_zuordnung`,
`antrieb_reihe.standortfremd`). TRY- und HOSTRADA-Reihen gelten nur aus der eigenen Zelle des Falls: weicht ihre
Zelle ab, bricht der Fallbau mit `msg.forcing.series_cell_mismatch` ab; aus der eigenen Zelle werden sie nicht
gekennzeichnet (Projektleiter 22.12.2026).

Abbrüche beim Zuordnen und im Fallbau (Nachauftrag K1/K2, Projektleiter 22.12.2026):
- **Zelle unbekannt (K1).** Nennt eine TRY- oder HOSTRADA-Reihe keine 1-km-Zelle (TRY: Rechts- und Hochwert im
  Dateikopf, HOSTRADA: `zelle_3034`), bricht der Fallbau mit Standortpaket ab (`msg.forcing.series_cell_unknown`);
  ebenso, wenn die Zelle des Falls aus dem Paket nicht bestimmbar ist (`msg.forcing.case_cell_unknown`). Ohne
  Zelle ist nicht prüfbar, ob die Reihe zum Fall gehört.
- **Stationslage passt nicht zur Zelle (K2).** Liegt die gespeicherte `station_lage` einer eigenen Messreihe nicht
  in ihrer gespeicherten `zelle_3034`, bricht der Fallbau mit `msg.forcing.series_location_cell_mismatch` ab;
  Standort und Stationslage sind dann neu zuzuordnen.

Steinmühle-Station: Ost 482950,78 / Nord 5624263,05 m (EPSG:25832), Zelle
3915500/2668500, Wind 8 m, Temperatur und Feuchte 2 m. MOF-Messung: Mitte des Südostquadranten des MOF-Gebiets,
477825/5632116 m (EPSG:25832), Zelle 3910500/2676500.

## Herkunft des Idealtags (Weg 1)

Die Eingabestruktur orientiert sich am früheren Simple Forcing von ENVI-met, heute Basic Meteorology
[@envimet2025simpleforcing]: Tmin, Tmax, rH min und rH max mit je einer Uhrzeit, stündlich linear dazwischen,
periodisch über Mitternacht. Umsetzung:
`core/klimacheck_core/antrieb.py` (`linearer_tagesgang`), eigener Code. Laut Docstring liefert sie dasselbe Ergebnis wie
der Simple-Forcing-Dialog im QGIS-Plugin Geodata to ENVI-met [@simon2022geodata2envimet] (`update_temp_and_hum_simpleforcing`);
kein Code übernommen.
