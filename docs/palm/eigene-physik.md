# Wo KlimaCheck selbst Physik macht

[English](eigene-physik.en.md)

Die Tabellen erfassen KlimaChecks eigene Rechnungen, Abbildungen und Auswertungen
mit den vorhandenen Belegen. Datierte Beispiele nennen den jeweils geprüften Quellstand.
[Physikalische Grundlagen](../../SCIENCE.md) · [Meteodatenschnittstelle](../meteo-schnittstelle.md) · [PALM-Korrekturen](palm-source-corrections.md) · [Literatur](../literatur/literatur.md).

Die Exner- und Feuchteformeln lassen sich in antrieb.py und komfort.py gegen
den PALM-Quelltext verfolgen. Die Bodenjahreswelle verwendet die erste
Harmonische der Jahresreihe und eine Dämpfungstiefe aus der Wärmeleitfähigkeit
und Wärmekapazität nach PALM. Die unter Antrieb verlinkten Quellen belegen
die verwendeten Größen und Näherungen. Der Herkunftsweg für Material- und
Schichtwerte steht in der [Materialdatenbank](../materialdatenbank.md).

Kategorien: **Annahme** (Wert ohne Messung oder Literatur), **Verfahren** (eigene Rechnung mit Quelle),
**Abbildung** (Umsetzung einer Eingabe in PALM-Größen), **Auswertung** (Rechnung auf PALM-Ausgaben).

## Formel und Fundstelle

Die Beziehungen nennen den tatsächlich verwendeten Rechenweg. Die
nachfolgenden Inventartabellen ergänzen Herkunft, Werte und Grenzen.

| Größe | Beziehung und Geltung | Fundstellen |
| --- | --- | --- |
| Potentielle Temperatur und Mischungsverhältnis | Exner Π = (p/p₀)^(R_d/c_p). Θ = T_K / Π. Aus relativer Feuchte und Magnus-Sättigungsdampfdruck folgt e, daraus q = (R_d/R_v) · e/(p − e). Für neue Fälle gilt der Falldruck. Für die Rückrechnung gilt e = q·p/(R_d/R_v + q). | [Antrieb und Druck](../../core/klimacheck_core/antrieb.py), [Feuchterückrechnung](../../core/klimacheck_core/komfort.py), [PALM-Quelltext](../literatur/literatur.md#palm_src_docs_25_10) |
| Atmosphärenprofil | Bis einschließlich z_i gilt Θ_m, darüber Θ₀ + γz. KlimaCheck setzt z_i = max(Θ_m − Θ₀, 0)/γ. Bei Θ_m unter Θ₀ bleibt der Wert aus der Reihe nur auf Höhe null erhalten. T aus der Reihe wird vorher auf Θ umgerechnet. | [Profile im Code](../../core/klimacheck_core/antrieb.py), [Holzworth](../literatur/literatur.md#holzworth1964), [LES-Methode](methode-les-tagesgang.md#43-profile-am-rand-und-am-oberrand-stündlich) |
| Bodentemperatur | κ = λ/C, d = √(2κ/ω). Die erste Harmonische der Tagesmittel ergibt T_m, Amplitude A und Zeitpunkt t_max. In Tiefe z gilt T_m + A·exp(−z/d)·cos(ω(t − t_max) − z/d). Ausgewertet werden die Schichtmitten zum Vorlaufbeginn. | [Bodenberechnung](../../core/klimacheck_core/boden.py), [Handrechnungstest](../../core/tests/test_boden.py), [PALM-Bodenmodell](../literatur/literatur.md#palm_src_docs_25_10) |
| HOSTRADA-Kurzwelleneingang | G(t) = (rsds(t) + rsds(t+1 h))/2. Der Anteil f = ΣB/Σ(B+D) stammt aus der TRY derselben Zelle in der Klasse aus Bedeckung und Sonnenhöhe. Für den Diffusanteil gilt D = G·(1 − f). | [Berechnung](../../core/klimacheck_core/hostrada.py), [HOSTRADA](../literatur/literatur.md#dwd_hostrada2024), [TRY-Handbuch](../literatur/literatur.md#bbsr2017try) |
| HOSTRADA-Gegenstrahlung | Aus dem Taupunkt folgt e₀ in kPa, aus Lufttemperatur T₀ in K und e₀ folgt der Zahlenwert w = 4650·e₀/T₀. Wolkenlos L_clr = 59,38 + 113,7·(T₀/273,16)^6 + 96,96·√(w/25). Mit c = clt/8 ergibt sich L = (1 − 0,84c)·L_clr + 0,84c·σT₀^4. Zur Einheitenlesart siehe die Erläuterung im Inventar unten. | [Berechnung](../../core/klimacheck_core/hostrada.py), [Handrechnungstest](../../core/tests/test_hostrada.py), [Flerchinger et al., Tab. 1 und 2](../literatur/literatur.md#flerchinger2009) |
| Windhöhe für UTCI | u₁₀ = u(z)·ln(10/z₀)/ln(z/z₀) mit z₀ = 0,01 m. Die Auswertung nutzt die zur gewählten Ausgabe ermittelte Höhe und begrenzt anschließend den 10-m-Wert für die UTCI-Auswertung. | [Komfortrechnung](../../core/klimacheck_core/komfort.py), [Auswertungsquellen](../../web/klimacheck_web/ergebnisse.py), [PALM-BIO](../literatur/literatur.md#palm_src_docs_25_10) |

### Wärmeleitung für den Bodenstart

KlimaCheck zählt die gültigen `soil_type`-Zellen des gebauten Static Drivers
einschließlich der Pufferflächen. Bei Gleichstand gilt die kleinere Typnummer.
Der gewählte Typ liefert den Sättigungswert m_sat aus PALMs Bodentabelle.
Für die Temperaturrechnung wird jeder der acht Feuchtewerte auf m_sat
begrenzt. Ihr arithmetisches Mittel ist m. Für die volumetrische
Wärmekapazität C und die Wärmeleitfähigkeit λ gelten die PALM-Formeln.

- C = ρc_Boden · (1 − m_sat) + ρc_Wasser · m
- λ_sat = λ_Matrix^(1 − m_sat) · λ_Wasser^m
- Ke = 1 + log₁₀(max(0.1, m/m_sat))
- λ = λ_trocken + Ke · (λ_sat − λ_trocken)

Für Jahreswelle und Handwertprofil gilt eine Dämpfungstiefe aus λ/C für alle
Schichten des Falls. PALM erhält die acht eingegebenen Feuchtewerte. Es
begrenzt sie beim Initialisieren je Fläche und Schicht und berechnet die
Wärmeleitung mit den lokalen Eigenschaften. Thermische Belagschichten
verwenden dabei ihre eigenen Werte. Quellen sind `boden.bodentyp`,
`boden.anfangszustand`, `boden.waermeleitung` und `land_surface_model_mod.f90`
(PALM 25.10.1, Zeilen 204–210, 498–505, 3611–3627 und 3779–3797).
[PALM-Bodenmodell](../literatur/literatur.md#palm_source25101)

## 1 Antrieb

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Tagesgang T, rH (Meteo-Profil) | `core/klimacheck_core/antrieb.py` (`linearer_tagesgang`) | linear zwischen Minimum und Maximum, periodisch über Mitternacht | KlimaCheck-Verfahren (DECISIONS 11.11.) | kein Wettergeschehen, wolkenlos |
| Vorgabe heißer Tag | `antrieb.py` (`SimpleForcing`) | 21/35 °C, 43/75 %, 2 m/s aus 180°, z0 0,1 m | Annahme (Projektleiter 11.11.); Richtung ohne Literaturbeleg | ein Idealtag |
| Θ-Profil | `antrieb.py` (`_profile`) | Θ höhenkonstant bis z_i = max(Θ_m − Θ₀, 0)/γ, darüber Θ₀ + γz. γ = 0,0033 K/m. | Das Schnittpunktverfahren nach [Holzworth 1964](../literatur/literatur.md#holzworth1964) wird in KlimaCheck auf das lineare Profil angewendet und auf nichtnegative Höhen begrenzt. | T in 2 m gilt als Temperatur der Mischungsschicht. |
| Θ aus T | `antrieb.py` (`exner`, `theta_aus_t`, `druck_hoehe`) | Θ = T·(1000 hPa/p)^(287/1005) mit dem Bodendruck des Falls; Idealtag 1000 hPa, Messreihe gemessenes Mittel über Vorlauf und Fenster (`fall_bauen.main`, Bodendruck aus den Zeiten von Vorlauf und Fenster) | wie PALM `exner_function`, `barometric_formula` (DECISIONS 21.12., S0-1/S0-2) | ein Druck je Fall |
| Feuchteprofil | `antrieb.py` (`magnus`, `mischungsverhaeltnis`, `_profile`); Messreihe `reihenprofile` (`q_druck`) | Mischungsverhältnis höhenkonstant, Magnus mit PALM-Konstanten; Druck der Bodendruck des Falls in allen Rechenarten, bei LES mit Messreihe seit Block A, 23.12.2026 (`fall.json` `druck.q` = `p_boden`; ältere Fälle mit dem Druck je Stunde, die Profilansicht zeigt q wie gerechnet) | Verfahren (PALM `magnus_0d`; DECISIONS 21.12., S0-2) | keine Feuchteschichtung |
| Windprofil | `antrieb.py` (`windform`, `wind_in_10m`, `_profile`); Oberflächenmodus und RANS `antrieb.py` (`windprofil_namelist`), `fall_bauen.windprofil_text` und die Namelistvorlage `fall_bauen.P3D_PROFILE` | logarithmisch durch den Wert in der Bezugshöhe (Windmesshöhe der Reihe, Protokoll `messhoehen_m.wind`, sonst 10 m; `SimpleForcing.wind_hoehe_m`, `wind_in_10m`), 0 unter z0, ab 200 m konstant; in Oberflächenmodus und RANS als `u_profile`/`v_profile`/`uv_heights` mit `uv_heights(1) = 0` (PALM `check_parameters.f90:654–703`, Warnung PAC0060) | Verfahren (DECISIONS S0-6; Bezugshöhe Datenbezug (6), 22.12.2026) | neutrale Schichtung angenommen; Mindestwind gilt für den Wert in Messhöhe |
| Messreihe: Morgenprofil | `antrieb.py` (`reihenprofile`) | Θ0 = Θ des Minimums von T der letzten 24 h (Falldruck) | Annahme | |
| Vorlauf-Luft | `antrieb.py` (`vorlauf_fenster_h`, `vorlauf_stunden`, `vorlauf_luft`); `fall_bauen.P3D_PROFILE` (`spinup_pt_mean`, `spinup_pt_amplitude`) und `fall_bauen.main`; `fallrezept.VORGABEN`, `fallrezept.vorlauf_verfahren` | `spinup_pt_mean`/`_amplitude` in Θ aus den Stunden Beginn − max(24 h, Vorlaufdauer) bis Beginn, beide Enden eingeschlossen; Vorlaufdauer Vorgabe 24 h in allen Rechenarten (S0-8); „extreme“ trifft Tmin/Tmax, „wettergang“ kleinste Quadrate; Vorgabe nach Antriebsart (Messreihe „wettergang“, Idealtag „extreme“); cos(Zenit) wie PALM mit 1 h Verzug; PALM setzt pt, u, v am Vorlaufende zurück (`time_integration_spinup.f90:556–559`) | Verfahren (DECISIONS 21.12., S0-4) | Form von PALM fest; Maximum ≈ 1 h nach Sonnenhöchststand |
| Messreihe: Stationswerte | station_antrieb.py und antrieb.reihenprofile | Benachbarte Stundenmittel ergeben den Wert zur vollen Stunde. Der Stationsadapter benötigt mangels Richtungswerten eine feste Richtung. Bei Reihen mit stündlicher Richtung nutzt die LES diese im Modellrahmen. | [Zeitbezug, Messhöhen und Herkunft](../meteo-schnittstelle.md) | Standortbezug der Station im Rezept beachten |
| Strahlung aus Messung | station_antrieb.zur_vollen_stunde, station_antrieb.main, antrieb.reihe_laden, antrieb.strahlung_rechenwerte und antrieb.strahlung_reihe | Direkt = Global − Diffus (horizontal); PALM `external`, linear zwischen Stundenwerten; im Vorlauf clear-sky | Verfahren (DWD-Größen) | Vorlauf ohne Messstrahlung |
| Strahlungsbegrenzung | `antrieb.py` (`strahlung_rechenwerte` in `reihe_laden`, `strahlung_pruefen`, `diffus_einstufen`); `reihen_import.py` (`sw_dir_begrenzt`, `strahlung_obergrenzen`, `mu0_max`) | Rechenwert global = max(global, 0), diffus = min(max(diffus, 0), global), für alle Reihen und Rechenarten; Messwerte bleiben in Protokoll, Reihenkopie und Roh-CSV; `sw_dir` aus den begrenzten Werten; Upload lehnt global oder diffus unter −4 W/m² und über den BSRN-Grenzen ab (global ≤ Sa·1,5·µ0^1,2 + 100, diffus ≤ Sa·0,95·µ0^1,2 + 50, Sa = 1368 W/m² · 1,034, µ0 größter Kosinus des Zenitwinkels ± 1 h), diffus über global nur eingestuft (Zenitwinkel < 75°: < 1,05; 75° bis < 93°: < 1,10, bei global > 50 W/m²) | PALM bildet direkt = global − diffus ohne Untergrenze (`radiation_model_mod.f90`, `radiation_external`); Grenzen [long_dutton2002_bsrn_qc](../literatur/literatur.md#long_dutton2002_bsrn_qc); Sa: PALM `solar_constant` (`basic_constants_and_equations_mod.f90`) | Einstufung an Stundenwerten (BSRN nennt keine Mittelungszeit); Differenz bis 5 W/m² als minimal ist eigene Annahme |
| Lage und Zelle | `standort.py` (`lage_aus_paket`, `zelle_3034`, `zelle_aus_lage`, `ecke_wgs84`); `palm_treiber.py` (`pids_felder`); `fall_bauen.py` (`paket_static`, `reihe_zuordnung`) | Gebietsmitte = Transform von `gebaeude_hoehe_m.tif` · (W/2, H/2) für Sonnenfenster und Zelle; Zelle 1 km EPSG:3034, Zellmitten …500 m, Grenzpunkt zur östlichen/nördlichen Zelle; `origin_lat`/`origin_lon` und Namelist = untere linke Ecke; „standortfremd“ nur bei eigenen Messreihen = Zelle der Reihe ≠ Zelle des Falls; TRY- und HOSTRADA-Reihen nur aus der Zelle des Falls, sonst Abbruch (`msg.forcing.series_cell_mismatch`) | Abbildung (DECISIONS Datenbezug (3), (6); PALM `netcdf_data_input_mod.f90:454`, `check_parameters.f90:764–767`) | eine Zelle je Fall, Mitte des Gebiets |
| Antrieb aus HOSTRADA | `core/klimacheck_core/hostrada.py` (`zellwerte`); `site/gemeinsam/scripts/reihe_bauen.py` (`hostrada_bauen`) | Augenblickswerte zur vollen UTC-Stunde: t_c = tas, rh = hurs, wind = sfcWind in 10 m (Datensatzbeschreibung EN, Abschnitt ABSTRACT; `hostrada.WIND_HOEHE_M`, `--wind-hoehe` nur zum Überschreiben), richtung = sfcWind_direction, p_hpa = ps (hPa trotz units „Pa“); uhi nicht verwendet (in tas enthalten) | Verfahren (DECISIONS Datenbezug (4), (5)); [dwd_hostrada2024](../literatur/literatur.md#dwd_hostrada2024) | 1-km-Rasterwert statt Ortsmessung |
| Strahlung aus HOSTRADA | `hostrada.py` (`global_um_stunde`, `direktanteil_tabelle`, `diffus`, `gegenstrahlung`) | Zeitbezug: `rsds(t)` = Mittel über [t − 1 h, t) (`time_bnds` der Datei falsch); sw_global(t) = (rsds(t) + rsds(t + 1 h))/2. „Version 2“: sw_dif = sw_global·(1 − Direktanteil), Direktanteil = ΣB/Σ(B + D) der TRY2015 Jahr derselben Zelle je N × Sonnenhöhe (Mitte der Vorstunde; < 10°, 10–30°, ≥ 30°; Vorgabe `n_sonnenhoehe`, Projektleiter 22.12.2026; `n` nur zum Überschreiben). Klassenwert energiegewichtet (Projektleiter 22.12.2026): Für eine Klasse k mit den Stunden i gilt mit f_k = ΣB_i/ΣG_i und G_i = B_i + D_i die Summe Σ G_i·(1 − f_k) = ΣG_i − f_k·ΣG_i = ΣG_i − ΣB_i = ΣD_i; die Diffusstrahlung der Klasse bleibt in der Summe erhalten. Das ungewichtete Stundenmittel f̄_k = (1/n)·Σ(B_i/G_i) erfüllt das nur, wenn B_i/G_i nicht mit G_i zusammenhängt; in der TRY liegt f̄_k in allen 27 Klassen unter ΣB/ΣG (B/G wächst mit G), D wird damit überschätzt. Kreuzvalidierung (`scripts/direktanteil_pruefen.py`, TRY2015 Jahr der Liebig-Zelle, gerade gegen ungerade Tage, 4543 Stunden, mittleres D 124,4 W/m², Lauf 22.12.2026), RMSE/Bias von D in W/m², energiegewichtet gegen ungewichtet: konstant 82,3/0,0 gegen 123,6/+47,0, N 47,8/+0,5 gegen 64,9/+22,6, N × 3 Klassen 45,1/+0,6 gegen 48,8/+8,7; kleinste Klasse 37 h; Klassentabelle in der Ausgabe des Skripts. Struktur nach [bbsr2017try](../literatur/literatur.md#bbsr2017try) Kap. 4.6.2. Gegenstrahlung nach [flerchinger2009](../literatur/literatur.md#flerchinger2009) Tab. 1 und 2: Dilley und O'Brien wolkenlos, Unsworth und Monteith mit c = clt/8, eo aus tdew (Magnus wie PALM), σ wie PALM; w = 4650·eo/To wie gedruckt (Die Fußnote zu Tab. 1 in Flerchinger et al. (2009) nennt für w die Einheit cm; der Zahlenwert von w = 4650·eo/To (eo in kPa, To in K) entspricht mm bzw. kg/m². Die Lesart wie gedruckt ist plausibel: bei 20 °C und Taupunkt 10 °C Lclr ≈ 318 W/m², εclr ≈ 0,76 (als cm gelesen 260 W/m², 0,62), und gegen die vom DWD berechnete TRY-Gegenstrahlung bei N = 0 der Liebig-Zelle Bias +13,6 statt −36,3 W/m². Das Original Dilley und O'Brien (1998) ist nicht eingesehen (Projektleiter 22.12.2026).) TRY-Handbuch Gl. 4.10 nicht verwendet: ea in Pa durch die TRY bestätigt, Koeffizienten nicht reproduzierbar (angepasst a ≈ 0,61–0,63, b ≈ 0,12–0,14; Handbuchformel +18 bis +21 W/m² gegen die vom DWD berechnete TRY-Gegenstrahlung bei N = 0), vermutlich weil der DWD SDLcs mit COSMO-CLM-Werten rechnet (TRY-Handbuch Gl. 4.11). | eigene Ableitung (Direktanteil); Literatur (Gegenstrahlung); DECISIONS Datenbezug (5) | Direktanteil aus einem repräsentativen Jahr, nicht aus der Stunde; Vergleiche nur gegen die vom DWD berechnete TRY, gegen Messung erst mit Gießen; Diffus aus SARAH-3 später |
| Wassertemperatur ohne Messung | `antrieb.py` (`wasser_annahme`, `wasser_tagesmittel`); `fall_bauen.main` (Wassertemperatur ohne Angabe) | Wert nach meteorologischer Jahreszeit statt PALM-Vorgabe 283 K | Annahme (Festlegung 05.12.) | |
| Boden-Startwerte | `core/klimacheck_core/boden.py`; fall_bauen.boden_anfang und fall_bauen.main; `antrieb.py` (`_synthetic_text`); `fallrezept.py` (`_bodenquellen`, Prüfsummen der Jahresdaten) | Temperatur aus der Jahreswelle T(z, t) = Tm + A·e^(−z/d)·cos(ω(t − t_max) − z/d) der Jahresreihe der Bodenquelle des Falls (HOSTRADA, TRY, Messreihe mit Ergänzung aus HOSTRADA; 12 Monate bis zum Monat des Vorlaufbeginns) zum Vorlaufbeginn, κ = λ/C nach PALM (`land_surface_model_mod.f90:3788–3797`, `soil_pars` :498–505) mit Bodentyp größten Flächenanteils und Fallfeuchte; bei gewähltem Handwert mit Begründung T(z) = T_tief + (T_oben − T_tief)·exp(−z/d), T_tief ist der Grenzwert in der Tiefe, T_oben das Mittel der ersten 24 Stundenwerte des Anpassungsfensters; beim Idealtag Potsdam-Monatsmittel in 2 m ([heissler2021](../literatur/literatur.md#heissler2021), Tab. B-9, S. 193) für alle Schichten und den Rand; Startfeuchte standardmäßig 0,25 m³/m³; LES-Treiber acht Werte auf den Schichtmitten | DECISIONS S0-5, Datenbezug (7); Feuchte Platzhalter (DECISIONS 15.11.); Experteneinstellungen je Schicht haben Vorrang | Bodenoberfläche = Jahreswelle der Luft ohne Versatz; eine Welle auch unter Belägen; `deep_soil_temperature_c` wirkt in der LES nicht, dort ist der Rand die unterste Schicht (`land_surface_model_mod.f90:3589`); Feuchte bleibt Startwert im Vorlauf |
| Sonnenhöhe, LES-Fenster | `antrieb.py` (`cos_zenit`, `sonnenhoehe`, `rechenbeginn`, `les_fenster`); `fall_bauen.main` (`rechenbeginn`) | Formel wie PALM ohne Zeitgleichung; Antriebsfenster bei LES und RANS ab 00:00 Ortszeit (Beginn: Projektleiter 22.12.2026). Ende ist die letzte Minute über der eingestellten Sonnenhöhe, auf die volle Stunde aufgerundet. Im Oberflächenmodus endet der Vorlauf dort. Die Vorgabe für die Sonnenhöhe ist 1,5° nach PALM `min_stable_coszen` (`radiation_model_mod.f90`, Z. 451) | Verfahren wie PALM; Fenster: DECISIONS 21.12., S0-9 (ersetzt 30° vom 11.11.; Beginn ersetzt 22.12.) | Abweichung zur wahren Sonnenhöhe bis zur Zeitgleichung |
| Gedrehtes Gitter | `fall_bauen.main` (`drehung_grad`), `antrieb.richtung_modellrahmen` | Windrichtung in den Modellrahmen umgerechnet | Abbildung | |

## 2 Gitter und Gebiet

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| `turbulence_closure` (LES) | palm_parameter.FELDER, fall_bauen.P3D, fall_bauen.P3D_PROFILE und die Parameterhilfe | Vorgabe `1.5-order`, wählbar `1.5-order-dai` | Dai-Schließung: [dai2021](../literatur/literatur.md#dai2021), Mischungsweg nach Deardorff (1980) ersetzt durch 1/λ = 1/(κz) + 1/L_b (D80-R), getestet am stabilen GABLS1-Fall mit DALES und PALM bei 1–12,5 m | Gittersensitivität der stabilen Grenzschicht in PALM: [maronga2021](../literatur/literatur.md#maronga2021) (GABLS1, 12,5 m bis 1 m), die SGS-Optionen einschließlich D80-R beheben die Gitterabhängigkeit nicht vollständig |
| Vertikales Gitter | domain.vertikales_gitter und palm_parameter.FELDER | Streckungsbeginn frühestens bei 20 m. Der Fallbau nimmt den größeren Wert aus 20 m und h_max + Relief + feinem Puffer (standardmäßig 5 m) und rundet auf ein Vielfaches von dz auf. Standardfaktor 1,08 bis zur maximalen Schichtdicke 4 m. Zielhöhe mindestens 7,5 · h_max + Relief, die Mindesthöhe des Falls und vier Grundschichtdicken über dem Streckungsbeginn. Der Fallbau rundet die Schichtzahl auf ein Vielfaches von acht auf. | [Zheng et al. (2021)](../literatur/literatur.md#zheng2021les) · [Fallbau](../../core/klimacheck_core/domain.py) | Der Fallbau prüft die vorberechneten Höhenstufen. PALM-meteo prüft zusätzlich den freien Bereich über der Oberflächenschicht. |
| Puffer | fall_bauen.main und paket_static, domain.puffer_stetig, puffer_gleichmaessig und fft_zellen | Kurzer Rasen am Rand. Die Breite folgt der Windregel oder einer gleichmäßigen Wahl. Bei LES bestimmt das Rezept die FFT-Anpassung. | [Pufferregeln](methode-les-tagesgang.md#63-puffer), [FFT-Anpassung](methode-les-tagesgang.md#64-punktzahlen) | Homogene Randoberfläche. Breite und Richtung stehen in den Fallangaben. |

## 3 Oberflächen und Materialien

Materialwerte und Schichten stammen aus der Materialdatenbank und den
gebundenen Paketdefinitionen. Für Granit-Fahrbahn, Granit-Parktasche und die
drei Kronendichteklassen führt die Datenbank literaturgestützte Projektwerte
mit Belegen. Der historische Präfix „annahme:“ gehört zur Kennung. Maßgeblich
sind der Datensatz, sein Beleg und der beim Fallbau gebundene Stand.
[Materialdatenbank](../materialdatenbank.md) · [Granitbeläge](granit-fahrbahn.md).

Die dokumentierte Quellenrangfolge ist eine Pflegeregel. Der Fallbau
verwendet die gewählten und gebundenen Materialdefinitionen; er sucht
nicht während der Rechnung eine andere Literaturquelle. Nutzerfassungen
ersetzen im Editor die Systemdefinition derselben Kennung vollständig,
bereits gespeicherte Zuweisungen behalten ihren Definitionsstand.
[Materialeditor](../../spec/materialeditor.md).

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Albedo von Gebäuden | palm_treiber.albedo_typ und parameterfelder | nächstliegender PALM-Albedotyp statt freiem Wert | Abbildung; Abweichung im Bericht | Rundung auf 42 Typen |
| Fassadenbegrünung | palm_treiber.begruenung | Anteile Wand, Fenster und Grün ergeben zusammen 1. Der Fensteranteil stammt aus dem eigenen Gebäudesatz oder aus der PALM-Vorgabe. | Abbildung (PALM-Fensteranteile) | Grün ist auf den Anteil außerhalb der Fenster begrenzt. |
| Gründach auf Metalldach | palm_treiber.gruendach_unterbau und parameterfelder | Thermische Schichten aus dem häufigsten geeigneten Dachsatz im Modellgebiet des Falls. Gedämmte Sätze haben Vorrang. | Festlegung 15.11. (Option B) | Der Ersatz steht in den `palm_anpassungen`. Albedotyp, Emissivität und Rauigkeitslänge des Dachs behalten ihre Werte. |
| Belag ohne eigene Schichten | palm_treiber.unterbau_ergaenzen | Sobald der Treiber eigene Belagschichten enthält, ergänzt er die übrigen Belagzellen ohne Schichtwerte aus den PALM-Vorgaben ihres Typs. | [Materialdatenbank](../materialdatenbank.md) | Der Treiberbericht nennt die Anzahl der ergänzten Zellen. |
| Katalogbeläge mit eigenen PALM-Werten | palm_treiber.pids_felder | z. B. Sand mit Albedotyp „desert, sandy“ | Abbildung | |
| Standardbelag | gpkg_anlegen.anlegen, modellkarte_aktualisieren.effective_and_report, standortpaket_exportieren.exportieren und palm_treiber.pids_felder | Die Kartierung kennzeichnet unbestimmte Flächen mit dem Materialcode des Standardbelags. Das GeoPackage trägt zusätzlich optische Attribute für die Kartierung. Im Bodenraster steht der Code, den der Fallbau über Katalog und Materialdefinitionen auflöst. | [Materialdatenbank](../materialdatenbank.md) · [Export](../../site/gemeinsam/scripts/standortpaket_exportieren.py) | Die Kennzeichnung als ungeprüft betrifft die Kartierung und die Zuordnung vor Ort. |
| Rauigkeit | palm_treiber.rauigkeit_begrenzt und die Namelistvorlagen fall_bauen.P3D und fall_bauen.P3D_PROFILE | PALM begrenzt z0 (`allow_roughness_limitation = .T.`); KlimaCheck meldet die Begrenzung je Fall | PALM, Festlegung 15.11. | |
| Hecken (Liebig-Neuaufbau) | hecken.pocock_lai, heckenbreite und hecken_lad; palm_liebig_neuaufbau.hecken | Maske und Höhe aus dem Paket (`veg_typ == 2`, `veg_hoehe_m.tif`); LAI nach [Pocock et al. 2010](../literatur/literatur.md#pocock2010) Tab. 3, Klasse `hecke_neu`, Koeffizienten aus `materialdatenbank.json` (`regeln/pocock_lai`), am Bereichsrand geklemmt; LAD = max(LAI, 0)/h; Breite = kürzerer zusammenhängender Lauf gleich hoher Heckenzellen (Zeile/Spalte) · Zellgröße | Verfahren (DECISIONS 22.12.) | Breite aus dem Raster, nicht gemessen |
| MOF-Laubstreu | Werkzeug `mof_laubstreu.py` (am 29.12.2026 entfernt) | PALM-Vorgabe „bare soil, medium“ | Abbildung | Streu nicht eigens modelliert |

Die Pocock-Beziehungen der Materialdatenbank werden nicht bei jeder
Vegetationsfläche automatisch angewandt. Neue und in der Höhe geänderte
Hecken verwenden `hecke_neu`, wenn das Eingangspaket eigene `veg_lad` hat;
unveränderte Hecken behalten ihren Wert. Ohne eigenes Feld bleibt die
Hecken-LAD von 2,0 m²/m³ eine Annahme. Der Treiber erhält bei der Verteilung
eigener Hecken-LAD auf ganze Höhenschichten den Blattflächenindex.
Der Liebig-Neuaufbau ruft die Heckenregel ausdrücklich auf.

PALM-Einzelbäume verwenden je Parameter Maßnahme, belegten Bibliothekswert
oder palm_csd-Vorgabe. Die aus Literatur abgeleiteten Bibliotheks-LAI sind
je Gattung fest gespeichert; ein anderer Stammdurchmesser berechnet sie
nicht neu. Ein ausdrücklich gesetzter LAI hat Vorrang. Parameterbäume
verwenden dagegen ihre Dichteklasse und Kronengeometrie.
[Materialregeln und Grenzen](../materialdatenbank.md#regeln-für-materialwerte).

Für Dach- und Fassadenflächen übernimmt PALM die Begrünungsart aus der
jeweiligen Gebäudesäule. Beim Initialisieren überschreibt es den
Blattflächenindex 1,5 aus der Gebäudetabelle. Der extensive Zweig setzt ihn
auf 2 bei 0,20 m Substrat, der intensive auf 4 bei 0,80 m. Die hydraulischen
Standardwerte des Substrats setzt PALM einmal pro Prozess anhand seiner
ersten Gebäudefläche. Bei extensiven Dächern ohne intensive Dächer oder
Fassadengrün setzt der Fallbau den extensiven Typ in allen Gebäudezellen.
Bei der Kombination extensiver Dächer mit intensiven Dächern oder Fassadengrün
weist der Laufbericht auf die Abhängigkeit von der ersten Fläche hin
(DECISIONS 28.12.2026, B3 und B8, `urban_surface_mod.f90` 2104–2173, 2497–2500,
2597–2602 und 6640–6645,
[PALM-Quellstand 25.10.1](../literatur/literatur.md#palm_source25101)).

## 4 Vegetation

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Zellvegetation (Legacy) | vegetation.lad_bad_feld | Baum LAD 1,0 m²/m³ ab 40 % der Höhe, Hecke LAD 2,0 m²/m³ | Annahmen ohne Messgrundlage | |
| Parameterbaum | vegetation.lad_bad_feld und die Kronendichteklassen des Materialkatalogs | Die Krone wird als Rotationsellipsoid abgebildet. Der LAD-Wert folgt der gewählten Kronendichteklasse. Trifft keine Schichtmitte die Krone, erhält die nächste freie Schicht die Dichte mal freie Kronenlänge in der Rastersäule geteilt durch Schichtdicke. Das Dach zählt an der Stammzelle eines Dachbaums genau einmal. | [Materialdatenbank und Belege](../materialdatenbank.md) | Die geometrische Abbildung vereinfacht Einzelkronen. Der Beleg der Klasse steht im Datensatz. |
| PALM-Baum | palm_baum.aufgeloest und lad_bad | Baumgenerator `palm_csd`; Werte: Maßnahme > Baumbibliothek (mit Quelle) > `palm_csd`-Vorgabe | PALM | |
| Baumvorschlag aus DOM | dom_baum.vorschlag | Schwellen 2 m Höhe, 3 m² Fläche, 95. Perzentil | Annahmen | |
| Überlagerung, Gelände | vegetation.lad_bad_feld, kronenvolumen.lagen_ueber_grund und palm_treiber.pids_felder | Der Baumadapter kombiniert überlappende Kronen mit dem Maximum pro Zelle und Schicht. Aufgelöste Kronenvolumen liefern die Schichtwerte direkt über lokalem Boden. Der Static Driver erhält diesen Geländebezug und setzt die vertikale Zuordnung in Gebäudesäulen um. | [Standortpaket, Kronenvolumen](../../spec/standortpaket.md#aufgeloeste-kronenvolumen), DECISIONS 28.12.2026 (B5) | Werte mehrerer überlappender Kronen werden nicht addiert. |
| Kronenwiderstand | fall_bauen.P3D, fall_bauen.P3D_PROFILE und palm_parameter.FELDER | `canopy_drag_coeff` = 0,15 | PALM-Vorgabe (Festlegung 06.12.; vorher 0,3 ohne Quelle) | artabhängig laut PALM-Doku |
| Transpiration der Kronen | Namelistvorlagen `fall_bauen.P3D` und `fall_bauen.P3D_PROFILE` | `plant_canopy_transpiration = .T.` | Festlegung 11.11. (externe Prüfung E7) | Bodenfeuchte fest, siehe Abschnitt 7 |

## 5 Oberflächenmodus

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| Rechnung | Namelistvorlage `fall_bauen.P3D_PROFILE` (`spinup_time`, `spinup_pt_mean`, `spinup_pt_amplitude`) | PALM-Vorlauf mit Θ = Mittel + Amplitude · cos(Zenitwinkel), Sonnenstand um eine Stunde verzögert. Konstantes q als Mittel der aus dem linearen Temperatur- und Feuchtetagesgang abgeleiteten Stundenwerte bei Falldruck | PALM-Vorlauf | keine Strömung, kein Luftaustausch |
| Wind für UTCI | ergebnisse._ofl_wind und ergebnisse._utci_oberflaeche | Der 10-m-Wind steht in den Fallangaben. Fehlt er in einem älteren Fall, verwendet der Leser die dokumentierte Ersatzvorgabe. | Fallangaben antrieb.wind_10m, Ersatzvorgabe OFL_WIND_ANNAHME_MS | Der Wind ist im Oberflächenmodus räumlich konstant. |
| Füllwerte über Gelände | ergebnisse.homogen und ergebnisse._utci_oberflaeche | Median der gültigen Zellen | Abbildung (Luft im Vorlauf einheitlich) | |

## 6 Auswertung

| Was | Fundstelle | Verfahren oder Wert | Herkunft | Grenze |
| --- | --- | --- | --- | --- |
| UTCI | komfort.utci, ergebnisse._utci_les und ergebnisse._utci_oberflaeche | Polynom nach [Bröde et al. 2012](../literatur/literatur.md#broede2012) über `pythermalcomfort` ([Tartarini und Schiavon 2020](../literatur/literatur.md#tartarini2020)) | Verfahren | |
| Lufttemperatur | komfort.lufttemperatur, ergebnisse.bodendruck und ergebnisse._utci_les | T = Θ·Exner(p(z)) − 273,15, p(z) hydrostatisch aus dem Bodendruck des Falls (`ergebnisse.bodendruck`) | wie PALM (DECISIONS 21.12., S0-3) | Fälle ohne Druckangabe (vor S0): weiter Θ − 0,0098 K/m · z wie PALM-BIO |
| Wind für UTCI | ergebnisse._maske und _utci_les, komfort.wind_auf_10m und komfort.utci | Die LES-Auswertung nutzt zuerst die geländefolgende Maske, dann die 2-m-/10-m-Diagnosen, zuletzt die feste xy-Ebene nahe 1,5 m. Aus Komponenten berechneter Wind ist der euklidische Betrag. Höhenkorrektur und Begrenzung folgen der UTCI-Regel oben. | [Komfortrechnung](../../core/klimacheck_core/komfort.py) · [PALM-BIO](../literatur/literatur.md#palm_src_docs_25_10), Vergleich E1 | Die wirksame Ausgabehöhe hängt von Quelle und Gitter ab. |
| Relative Feuchte | komfort.rh_aus_q und druck_aus_t, ergebnisse._utci_les | aus q mit dem Druck p(z) der Lufttemperatur; aus den 2-m-Diagnosen `qv_2m`, `ta_2m` mit dem Druck in 2 m aus `ta_2m` und dem Bodendruck des Falls (`druck_aus_t`, seit Block A, 23.12.2026) | Verfahren (S0-3) | Fälle vor S0: 1000 hPa |
| Sonnenstunden | ergebnisse.sonnenstunden_daten und ergebnisse._schrittweiten_s | DNI = Wert/sin(h) > 120 W/m²; unter 3° keine Sonne. Jede Ausgabe zählt höchstens den Ausgabetakt aus `dt_data_output`. Fehlt er, gilt der Median der positiven Abstände oder bei nur einer Ausgabe der bisherige Ersatz von 1800 s. Doppelte Zeiten zählen einmal. | Schwelle nach [WMO-No. 8](../literatur/literatur.md#wmo_no8_2024), Kap. 8.1.1 S. 336 und Gl. 8.3 S. 340 („exceeds“, >); 3°: Rechengrenze Annex 8.B S. 349 (h < 3° → SD = 0). [WMDR](../literatur/literatur.md#wmo_wmdr_sunshine) sagt „equal to or more than“; KlimaCheck folgt WMO-No. 8 | Für die Kartensumme zählt nur die Schnittdauer mit den letzten 24 Stunden. Die Kurve umfasst den ganzen Lauf. |
| T_mrt, direkte Sonne je Säule | ergebnisse.mrt_spalten und ergebnisse.inswdir_spalten | Maximum der gültigen Werte je Säule | Abbildung | |
| Windrichtungskarte aus der Ausgabe | Kartenentwurf (DECISIONS 07.12.), unabhängig vom stündlich drehenden LES-Antrieb | aus `u_av`, `v_av` auf Zellmitte: atan2(u, v) · 180/π + 180, meteorologisch (Herkunft); wie PALM `diagnostic_output_quantities_mod.f90` Z. 1348–1352 | PALM-Formel; PALMs eigene Ausgabe `wdir` bricht mit SIGFPE ab (DECISIONS 07.12.) | Fehlwert bei u = v = 0; Gitterdrehung `drehung_grad` |

**Feuchtdiagnose in 2 m.** Der Interpolationszweig von
`calc_2m_mixing_ratio` in PALM 25.10.1 multipliziert den Abstand
von der unteren Stützstelle mit der Schichtweite Δz. Bei linearer
Interpolation steht Δz im Nenner. Bei einem Schichtabstand von 1 m
sind beide Faktoren zahlenmäßig gleich. Bei anderen Abständen kann
`qv_2m` abweichen. Für neue LES-Ausgaben teilt die fallbezogene
PALM-Quellkopie durch Δz. KlimaCheck liest das gespeicherte
`qv_2m`, wenn die UTCI-Auswertung auf die 2-m-/10-m-Diagnosen
zurückfällt. Die geländefolgende Maske liefert dem UTCI ihren eigenen
Feuchtewert aus `q`. Fundstellen sind `calc_2m_mixing_ratio` in
`diagnostic_output_quantities_mod.f90` im PALM-Quellstand
`d0c15822` und `ergebnisse._utci_les`.
[Korrektur, Gegenprobe und Nachrechnung](palm-source-corrections.md#4-humidity-at-2-m)

## 7 PALM-Grenzen, die KlimaCheck übernimmt

| Grenze | Fundstelle in PALM 25.10.1 | Wirkung | Umgang |
| --- | --- | --- | --- |
| Kronentranspiration mit fester Bodenfeuchte | `plant_canopy_model_mod.f90` Z. 331–336, 400–407; Aufrufe `radiation_model_mod.f90` Z. 5789, 9568, 10562 | `m_soil` 0,4, `m_wilt` 0,01, `m_sat` 0,51 sind `PARAMETER`; Wasserstressfaktor f4 ≈ 0,92: Bäume transpirieren stets fast ungestresst; gemessene Bodenfeuchte wirkt nur auf LSM-Flächen (Kraut, Streu, offener Boden, Bodenwärme), nicht auf Kronen. Kommentar im Quelltext: „needs to adjust or take from LSM“ | Grenze im Fallbericht. Die Kopplung an die LSM-Bodenfeuchte ist als weiterer PALM-Eingriff vorgesehen (Festlegung 06.12.). |
| Kein Regen ohne Wolkenphysik | `land_surface_model_mod.f90` Z. 1984 ff. | Niederschlag nur aus `prr` des Bulk-Modells | Niederschlag liegt außerhalb der beschriebenen Antriebskette. |
| BIO nicht im Vorlauf | `time_integration.f90` Z. 1334, 1537 | keine UTCI aus PALM im Oberflächenmodus | UTCI in der Auswertung (Abschnitt 6) |
| Begrenzte Ausgabeliste | `modules.f90` Z. 609 | höchstens 500 Einträge in `data_output` | Ausgabekatalog (ADR 0006) |
| Fehlwerte in Topografie | `data_output_3d.f90` Z. 764–779 | 3D-Felder in Gebäude- und Bodenzellen leer | Auswertung je Säule |

Quellen PALM: [PALM-Quelltext und -Doku](../literatur/literatur.md#palm_src_docs_25_10).
