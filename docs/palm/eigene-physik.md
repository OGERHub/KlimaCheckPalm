# Wo KlimaCheck selbst Physik macht

Stand 06.12.2026, PALM 25.10.1, Zweig `feat/palm-konfiguration`. Dieses Inventar trennt zwei Dinge, die in
Paper und Fallbericht getrennt bleiben müssen: Was PALM rechnet, und was KlimaCheck vorher annimmt, umrechnet
oder nachher auswertet. Jede Zeile nennt die Fundstelle im Quellcode (Zeilen zum genannten Stand), das
Verfahren, die Herkunft und die Grenze. Literatur nur aus [literatur.md](../literatur/literatur.md).

Kategorien: **Annahme** (Wert ohne Messung oder Literatur), **Verfahren** (eigene Rechnung mit Quelle),
**Abbildung** (Umsetzung einer Eingabe in PALM-Größen), **Auswertung** (Rechnung auf PALM-Ausgaben).

## 1 Antrieb

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Tagesgang T, rH (Meteo-Profil) | `core/klimacheck_core/antrieb.py` Z. 59–76 | linear zwischen Minimum und Maximum, periodisch über Mitternacht | Verfahren wie ENVI-met „Simple Forcing“ (DECISIONS 11.11.) | kein Wettergeschehen, wolkenlos |
| Vorgabe heißer Tag | `antrieb.py` Z. 38–56 | 21/35 °C, 43/75 %, 2 m/s aus 180°, z0 0,1 m | Annahme (Projektleiter 11.11.); Richtung ohne Literaturbeleg | ein Idealtag |
| Θ-Profil | `antrieb.py` Z. 116–133 | Θ höhenkonstant bis z_i = (Θ_m − Θ0)/γ, darüber Θ0 + γz; γ = 0,0033 K/m | Verfahren nach [Holzworth 1964](../literatur/literatur.md#holzworth1964); die Form z_i = (Θ_m − Θ0)/γ ist dessen Anwendung auf das lineare Profil, nicht aus dem Artikel | T in 2 m gilt als Temperatur der Mischungsschicht |
| Θ aus T | `antrieb.py` Z. 89–108 (`exner`, `theta_aus_t`, `druck_hoehe`) | Θ = T·(1000 hPa/p)^(287/1005) mit dem Bodendruck des Falls; Idealtag 1000 hPa, Messreihe gemessenes Mittel über Vorlauf und Fenster (`fall_bauen.py` Z. 632–644) | wie PALM `exner_function`, `barometric_formula` (DECISIONS 21.12., S0-1/S0-2) | ein Druck je Fall |
| Feuchteprofil | `antrieb.py` Z. 79–86, 96 | Mischungsverhältnis höhenkonstant, Magnus mit PALM-Konstanten | Verfahren (PALM `magnus_0d`) | keine Feuchteschichtung |
| Windprofil | `antrieb.py` Z. 97–102 | logarithmisch durch den 10-m-Wert, ab 200 m konstant | Verfahren | neutrale Schichtung angenommen |
| Messreihe: Morgenprofil | `antrieb.py` Z. 285–294 | Θ0 = Θ des Minimums von T der letzten 24 h (Falldruck) | Annahme | |
| Vorlauf-Luft | `antrieb.py` Z. 447–506 (`vorlauf_fenster_h`, `vorlauf_stunden`, `vorlauf_luft`); `fall_bauen.py` Z. 630–631, 744–755; `fallrezept.py` Z. 25–37 | `spinup_pt_mean`/`_amplitude` in Θ aus den Stunden Beginn − max(24 h, Vorlaufdauer) bis Beginn, beide Enden eingeschlossen; Vorlaufdauer Vorgabe 24 h in allen Rechenarten (S0-8); „extreme“ trifft Tmin/Tmax, „wettergang“ kleinste Quadrate; Vorgabe nach Antriebsart (Messreihe „wettergang“, Idealtag „extreme“); cos(Zenit) wie PALM mit 1 h Verzug; PALM setzt pt, u, v am Vorlaufende zurück (`time_integration_spinup.f90:556–559`) | Verfahren (DECISIONS 21.12., S0-4) | Form von PALM fest; Maximum ≈ 1 h nach Sonnenhöchststand |
| Messreihe: Stationswerte | `site/gemeinsam/scripts/station_antrieb.py` Z. 17–31; `reihe_bauen.py` Z. 34–38 | Wert zur vollen Stunde = Mittel der angrenzenden Stundenmittel; Wind mindestens 2 m/s; feste Richtung (gewichtetes Mittel 6–20 Uhr oder Vorgabe); Messhöhe gilt als 10 m; ohne Messung 1000 hPa | Annahmen, im Protokoll je Fall | keine drehende Anströmung |
| Strahlung aus Messung | `station_antrieb.py` Z. 27–30; `antrieb.py` Z. 366–381 | Direkt = Global − Diffus (horizontal); PALM `external`, linear zwischen Stundenwerten; im Vorlauf clear-sky | Verfahren (DWD-Größen) | Vorlauf ohne Messstrahlung |
| Wassertemperatur ohne Messung | `antrieb.py` Z. 208–222; `validation/palm/les_tag/fall_bauen.py` Z. 680 | Wert nach meteorologischer Jahreszeit statt PALM-Vorgabe 283 K | Annahme (Festlegung 05.12.) | |
| Boden-Startwerte | `antrieb.py` Z. 304–325, 360; `fall_bauen.py` Z. 388–390 | Temperatur = Mittel der Luft über 24 h (Messreihe) bzw. Tagesmittel; Feuchte 0,25 m³/m³ in allen Schichten | Platzhalter (DECISIONS 15.11.); als Rezeptparameter je Schicht änderbar | PALM-Vorlauf stellt nur die Temperatur ein, die Feuchte bleibt Startwert |
| Sonnenhöhe, LES-Fenster | `antrieb.py` Z. 416–434, 521–542; `fall_bauen.py` Z. 614–623 | Formel wie PALM ohne Zeitgleichung; LES und RANS von 00:00 Ortszeit bis Sonnenuntergang, Ende aufgerundet (Beginn: Projektleiter 22.12.2026); Oberflächenmodus reiner Vorlauf 24 h bis Sonnenuntergang, ohne Fensterbeginn; Schwelle 1,5° wie PALM `min_stable_coszen` (`radiation_model_mod.f90`, Z. 451) | Verfahren wie PALM; Fenster: DECISIONS 21.12., S0-9 (ersetzt 30° vom 11.11.; Beginn ersetzt 22.12.) | Abweichung zur wahren Sonnenhöhe bis zur Zeitgleichung |
| Gedrehtes Gitter | `fall_bauen.py` Z. 630–635 | Windrichtung in den Modellrahmen umgerechnet | Abbildung | |

## 2 Gitter und Gebiet

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| `turbulence_closure` (LES) | `palm_parameter.py` Z. 29; `fall_bauen.py` Z. 263, 352; Parameterhilfe `ui.palm.parameter_help.turbulence_closure` | Vorgabe `1.5-order`, wählbar `1.5-order-dai` | Dai-Schließung: [dai2021](../literatur/literatur.md#dai2021), Mischungsweg nach Deardorff (1980) ersetzt durch 1/λ = 1/(κz) + 1/L_b (D80-R), getestet am stabilen GABLS1-Fall mit DALES und PALM bei 1–12,5 m | Gittersensitivität der stabilen Grenzschicht in PALM: [maronga2021](../literatur/literatur.md#maronga2021) (GABLS1, 12,5 m bis 1 m), die SGS-Optionen einschließlich D80-R beheben die Gitterabhängigkeit nicht vollständig |
| Vertikales Gitter | `core/klimacheck_core/domain.py` Z. 1–18, 65 ff. | dz gleichmäßig bis h_max + 5 m, darüber Streckung 1,08 bis 4 m; Höhe ≥ 7,5 · h_max | Richtlinie nach [Zheng et al. 2021](../literatur/literatur.md#zheng2021les) | |
| Puffer | `domain.py` Z. 120, 189 ff.; `fall_bauen.py` Z. 24 | homogener kurzer Rasen ringsum, Punktzahl auf günstige Vielfache | Festlegung 11.11./14.11. | Rand ohne Stadtstruktur |

## 3 Oberflächen und Materialien

Alle Materialwerte stehen in der Materialdatenbank (`core/klimacheck_core/materialdatenbank.json`, gelesen über `materialbestand.py`), auch die Projektannahmen `annahme:granitpflaster_albedo` (0,22) und `annahme:kronendichte:*` (LAD 0,5/1,0/1,5 m²/m³); der Code verdrahtet keine (ADR 0006, Entscheidung 9; Test `test_materialwerte_im_code.py`). Die Tabelle nennt, wo KlimaCheck diese Werte abbildet oder ersetzt.

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Albedo von Gebäuden | `core/klimacheck_core/palm_treiber.py` Z. 112–117, 151–155, 302, 314 | nächstliegender PALM-Albedotyp statt freiem Wert | Abbildung; Abweichung im Bericht | Rundung auf 42 Typen |
| Fassadenbegrünung | `palm_treiber.py` Z. 55–110 | Anteile Wand, Fenster, Grün so gesetzt, dass ihre Summe 1 ist; Fenster nach Gebäudetyp | Abbildung (PALM-Fensteranteile) | |
| Gründach auf Metalldach | `palm_treiber.py` Z. 157–202 | Ersatz durch häufigsten gedämmten Dachsatz | Festlegung 15.11. (Option B) | Dachaufbau geändert |
| Belag ohne eigene Schichten | `palm_treiber.py` Z. 375 ff. | PALM-Vorgabeschichten je Belagtyp | Abbildung | |
| Katalogbeläge mit eigenen PALM-Werten | `palm_treiber.py` Z. 441–452 | z. B. Sand mit Albedotyp „desert, sandy“ | Abbildung | |
| Standardbelag | `site/gemeinsam/scripts/gpkg_anlegen.py` Z. 1–14; `modellkarte_aktualisieren.py` Z. 3–6, 93 | nicht kartierte Flächen: Pflaster, Albedo 0,22, Emissivität 0,95 | Annahme, als ungeprüft markiert | |
| Rauigkeit | `palm_treiber.py` Z. 625 ff.; `fall_bauen.py` Z. 256, 340 | PALM begrenzt z0 (`allow_roughness_limitation = .T.`); KlimaCheck meldet die Begrenzung je Fall | PALM, Festlegung 15.11. | |
| ENVI-met-Übernahme | `site/gemeinsam/scripts/envimet_parameter.py` Z. 81–105; `envimet_standort.py` Z. 11–20, 119, 185 | LAI nach [Pocock et al. 2010](../literatur/literatur.md#pocock2010); Hecke LAD = LAI/h; kurzes Gras unter Gehölz; Standardbodenprofil für Zellen ohne Profil | Verfahren bzw. Annahmen | |
| MOF-Laubstreu | `site/gemeinsam/scripts/mof_laubstreu.py` Z. 1–6 | PALM-Vorgabe „bare soil, medium“ | Abbildung | Streu nicht eigens modelliert |

## 4 Vegetation

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Zellvegetation (Legacy) | `core/klimacheck_core/vegetation.py` Z. 1–24, 31–33 | Baum LAD 1,0 m²/m³ ab 40 % der Höhe, Hecke LAD 2,0 m²/m³ | Annahmen ohne Messgrundlage | |
| Parameterbaum | `vegetation.py` Z. 14–16 | Rotationsellipsoid, LAD aus Kronendichteklasse des Katalogs | Annahme | |
| PALM-Baum | `core/klimacheck_core/palm_baum.py` Z. 1–13 | Baumgenerator `palm_csd`; Werte: Maßnahme > Baumbibliothek (mit Quelle) > `palm_csd`-Vorgabe | PALM | |
| Baumvorschlag aus DOM | `core/klimacheck_core/dom_baum.py` Z. 19–22 | Schwellen 2 m Höhe, 3 m² Fläche, 95. Perzentil | Annahmen | |
| Überlagerung, Gelände | `vegetation.py` Z. 23; `kronenvolumen.py` Z. 50 ff. | Maximum je Zelle und Höhe; kein Laub unter Gebäudehöhe; Kronen geländefolgend verschoben | Abbildung | |
| Kronenwiderstand | `fall_bauen.py` Z. 323, 396; `core/klimacheck_core/palm_parameter.py` Z. 45 | `canopy_drag_coeff` = 0,15 | PALM-Vorgabe (Festlegung 06.12.; vorher 0,3 ohne Quelle) | artabhängig laut PALM-Doku |
| Transpiration der Kronen | `fall_bauen.py` Z. 324, 397 | `plant_canopy_transpiration = .T.` | Festlegung 11.11. (externe Prüfung E7) | Bodenfeuchte fest, siehe Abschnitt 7 |

## 5 Oberflächenmodus

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Rechnung | `fall_bauen.py` Z. 332–336, 719–733 | nur PALM-Vorlauf: Luft vorgegeben als Θ = Mittel + Amplitude · cos(Zenitwinkel), q = Tagesmittel | PALM-Vorlauf | keine Strömung, kein Luftaustausch |
| Wind für UTCI | `web/klimacheck_web/ergebnisse.py` Z. 153–172 | fester 10-m-Wind des Profils, ältere Fälle 2 m/s | Annahme | Wind räumlich konstant |
| Füllwerte über Gelände | `ergebnisse.py` Z. 457–468 | Median der gültigen Zellen | Abbildung (Luft im Vorlauf einheitlich) | |

## 6 Auswertung

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| UTCI | `core/klimacheck_core/komfort.py` Z. 52 ff. | Polynom nach [Bröde et al. 2012](../literatur/literatur.md#broede2012) über `pythermalcomfort` ([Tartarini und Schiavon 2020](../literatur/literatur.md#tartarini2020)) | Verfahren | |
| Lufttemperatur | `komfort.py` Z. 31–43; `ergebnisse.py` Z. 350, 537, 637 | T = Θ·Exner(p(z)) − 273,15, p(z) hydrostatisch aus dem Bodendruck des Falls (`ergebnisse.bodendruck`) | wie PALM (DECISIONS 21.12., S0-3) | Fälle ohne Druckangabe (vor S0): weiter Θ − 0,0098 K/m · z wie PALM-BIO |
| Wind für UTCI | `komfort.py` Z. 41–49; `ergebnisse.py` Z. 540 ff. | Betrag aus u, v, w (PALM-BIO: Summe der Beträge); logarithmisch auf 10 m mit z0 = 0,01 m; 0,5–17 m/s | Verfahren; Abweichung zu PALM bewusst (externe Prüfung E1) | |
| Relative Feuchte | `komfort.py` Z. 46–53 | aus q mit dem Druck p(z) der Lufttemperatur | Verfahren (S0-3) | Fälle vor S0: 1000 hPa |
| Sonnenstunden | `ergebnisse.py` Z. 661–662, 699–770 | DNI = Wert/sin(h) > 120 W/m²; unter 3° keine Sonne; Dauer = Ausgabeintervall | Schwelle nach [WMO-No. 8](../literatur/literatur.md#wmo_no8_2024), Kap. 8.1.1 S. 336 und Gl. 8.3 S. 340 („exceeds“, >); 3°: Rechengrenze Annex 8.B S. 349 (h < 3° → SD = 0). [WMDR](../literatur/literatur.md#wmo_wmdr_sunshine) sagt „equal to or more than“; KlimaCheck folgt WMO-No. 8 | hängt vom Ausgabeintervall ab |
| T_mrt, direkte Sonne je Säule | `ergebnisse.py` Z. 654–672 | Maximum der gültigen Werte je Säule | Abbildung | |
| Windrichtung | noch nicht umgesetzt (Leser über das Manifest) | aus `u_av`, `v_av` auf Zellmitte: atan2(u, v) · 180/π + 180, meteorologisch (Herkunft); wie PALM `diagnostic_output_quantities_mod.f90` Z. 1348–1352 | PALM-Formel; PALMs eigene Ausgabe `wdir` bricht mit SIGFPE ab (DECISIONS 07.12.) | Fehlwert bei u = v = 0; Gitterdrehung `drehung_grad` |

## 7 PALM-Grenzen, die KlimaCheck übernimmt

| Grenze | Fundstelle in PALM 25.10.1 | Wirkung | Umgang |
| --- | --- | --- | --- |
| Kronentranspiration mit fester Bodenfeuchte | `plant_canopy_model_mod.f90` Z. 331–336, 400–407; Aufrufe `radiation_model_mod.f90` Z. 5789, 9568, 10562 | `m_soil` 0,4, `m_wilt` 0,01, `m_sat` 0,51 sind `PARAMETER`; Wasserstressfaktor f4 ≈ 0,92: Bäume transpirieren stets fast ungestresst; gemessene Bodenfeuchte wirkt nur auf LSM-Flächen (Kraut, Streu, offener Boden, Bodenwärme), nicht auf Kronen. Kommentar im Quelltext: „needs to adjust or take from LSM“ | v0.2: Grenze im Fallbericht. v0.3: Kopplung an die LSM-Bodenfeuchte als PALM-Patch und Vorschlag an die PALM-Entwickler (Festlegung 06.12.) |
| Kein Regen ohne Wolkenphysik | `land_surface_model_mod.f90` Z. 1984 ff. | Niederschlag nur aus `prr` des Bulk-Modells | Regen in v0.3 |
| BIO nicht im Vorlauf | `time_integration.f90` Z. 1334, 1537 | keine UTCI aus PALM im Oberflächenmodus | UTCI in der Auswertung (Abschnitt 6) |
| Begrenzte Ausgabeliste | `modules.f90` Z. 609 | höchstens 500 Einträge in `data_output` | Ausgabekatalog (ADR 0006) |
| Fehlwerte in Topografie | `data_output_3d.f90` Z. 764–779 | 3D-Felder in Gebäude- und Bodenzellen leer | Auswertung je Säule |

Quellen PALM: [PALM-Quelltext und -Doku](../literatur/literatur.md#palm_src_docs_25_10).
