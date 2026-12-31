# Methode: LES eines Schulhofs über den Tag mit PALM

[English](methode-les-tagesgang.en.md)

Für neue Rezeptfälle gilt der Abschnitt zum aktuellen Rechenstand unten.
LES und RANS beginnen in der Vorgabe um Mitternacht Ortszeit und laufen bis
zum aufgerundeten Sonnenuntergang. Temperatur und Feuchte nutzen den
dokumentierten Falldruck, Messwind seine Bezugshöhe. Ausgabemittelung und
Prozesszahl folgen der Fallkonfiguration. Die ursprünglichen Versuchsfälle
und ihre Ergebnisse sind jeweils datiert.
[Eigene Verfahren](eigene-physik.md) · [Meteodatenschnittstelle](../meteo-schnittstelle.md) · [PALM-Korrekturen](palm-source-corrections.md).

Stand: 11.11.2026, ergänzt bis 14.11.2026 (gemessener Antrieb 4.5, Gelände 6.2, Ausgabe und
Verortung 7, Patch 8). Diese Beschreibung fasst die Methode zusammen, die am
11.11.2026 aus PALM-Doku, PALM-Quelltext und Literatur abgeleitet und mit dem
Projektleiter festgelegt wurde. Das Arbeitsprotokoll mit allen Zwischenschritten,
Irrwegen und Prüfungen steht in [sparsamer-aufbau-100m.md](sparsamer-aufbau-100m.md).
Die Entscheidung als solche ist in [ADR 0003](../adr/0003-les-tagesgang-offline-nesting.md)
festgehalten.

PALM-Fundstellen beziehen sich auf PALM 25.10.1, Commit `d0c15822`
([PALM-Quelltext und -Doku](../literatur/literatur.md#palm_src_docs_25_10)). Die
Pfade sind relativ zu `packages/palm/model/`. Projektentscheidungen sind als
solche gekennzeichnet. Alle übrigen Aussagen sind mit Quelle oder Codestelle belegt.

## 1. Fragestellung und Rahmen

- **Ziel:** ein Schulhof bei schwacher Anströmung an einem wolkenlosen, heißen
  Strahlungstag. Gesucht sind die Wirkung von Maßnahmen (Bäume, Sonnensegel)
  und plausible Absolutwerte von Lufttemperatur, Wind, T_mrt und UTCI in
  Aufenthaltshöhe.
- **Zeitfenster:** Die frühen Versuche zielten auf die Aufenthaltszeiten
  zwischen 08 und 18 Uhr. Für heutige Rezeptfälle gilt der dokumentierte
  S0-Stand. In der Vorgabe beginnt LES um Mitternacht Ortszeit, der
  Oberflächenvorlauf liegt 24 Stunden davor. Das Ende folgt dem Sonnenfenster.
- **Modell:** PALM mit USM/BSM, LSM, RTM, PCM und BIO. Dieser Bericht
  beschreibt die LES. RANS war in der damaligen Methodenwahl verworfen und
  ist heute ein eigener Rechenmodus.
- **Versuchsaufbau:** Die gefrorene Hofgeometrie und die Prozesszahl in den
  frühen Laufberichten bezeichnen den damaligen Versuch. Neue Fälle verwenden
  das gebundene Standortpaket, den Rechenmodus und die Prozesszahl ihres Rezepts.
  [PALM-Vorrang](../adr/0002-palm-vorrang.md) · [Fallrezept](../../spec/fallrezept.md).

## 2. Entscheidungen im Überblick

| Thema | Festlegung | Begründung (Kurzform) | Abschnitt |
|---|---|---|---|
| Seitenränder | Offline-Nesting über den dynamischen Treiber, Dirichlet an allen vier Seiten und oben | Ein zyklisches Gebiet von 100 m rechnet einen „unendlichen Schulhof“, der seine eigene Abwärme ansaugt. Ein fester Einstrom liefert keinen Tagesgang. | 3 |
| Antrieb | idealer Tagesgang: T und rH linear zwischen einstellbarem Min und Max, Wind konstant in 10 m, wolkenlos | einfachste anerkannte Form; einstellbar für Szenarien | 4 |
| Vertikalprofil | Mischungsschicht über festem Morgenprofil, z_i nach der Parcel-Methode | Strahlungstag, ohne Advektion; konsistent mit Θ(t) | 4.3 |
| Turbulenz am Rand | synthetischer Turbulenzgenerator (STG), Standardeinstellungen | Pflicht beim Offline-Nesting | 5 |
| Domainhöhe | In der Vorgabe mindestens 7,5 · h_max zuzüglich Relief, Mindesthöhe und Streckungsbeginn werden ebenfalls berücksichtigt | LES-Richtlinie für gebäudeauflösende Strömung | 6.1 |
| Vertikales Gitter | Vorgabe: 1 m Grundschichtdicke, Streckungsbeginn bei mindestens 20 m oder h_max + Relief + 5 m, auf ein Vielfaches der Grundschichtdicke aufgerundet. Darüber Streckung um 8 % bis 4 m. | fein in der Rauigkeitsunterschicht, sparsam darüber | 6.2 |
| Höhenanker | Ein gemeinsamer Projektanker kann die Mindesthöhe der Fälle vereinheitlichen. Der Fallbau berücksichtigt auch die höchste Oberkante der gewählten Szene. | Die Auswertung prüft die tatsächlichen Gitter vor einem Vergleich. | 6.2 |
| Puffer | Rasenrand nach dem Wind oder gleichmäßig; Breiten und FFT-Anpassung stehen im Fall. Die frühen Stufenversuche sind unten datiert. | Abstand zum Rand und Entwicklung der Einströmturbulenz; Sensitivität abhängig vom Fall | 6.3 |
| Punktzahlen | Fallabhängige Zerlegung und FFT-Anpassung | Prozesszahl nach Fall, FFT-Wahl bei LES | 6.4 |

## 3. Seitenränder: warum Offline-Nesting

1. **Zyklische Ränder** sind auf 100 m die einzige Möglichkeit ohne Einstromstrecke.
   Turbulentes Recycling braucht nach der PALM-Doku bei schwachem Wind eine
   Strecke in der Größenordnung von 1000 m
   ([Gronemeier et al. 2017](../literatur/literatur.md#gronemeier2017), zitiert in
   `docs/content/Reference/Boundary_Conditions.md`).
   - Zyklisch heißt aber: Die Zuluft ist die Abluft des eigenen Hofs.
   - Unter einem Deckel erwärmt sich die Säule um H/(ρ c_p h). Bei H ≈ 200 W/m²
     und h = 120 m sind das grob 5 K/h.
   - Plausible Absolutwerte sind so nicht zu erreichen (Diskussion 11.11.2026).
2. **Fester Einstrom** (`dirichlet/radiation`) behält das Anfangsprofil den
   ganzen Tag. Ein Start bei 35 °C liefert keinen Tagesgang (Projektleiter).
3. **Offline-Nesting** ([Kadasch et al. 2021](../literatur/literatur.md#kadasch2021))
   gibt zeitabhängige Randwerte an allen Seiten und oben vor. Das ist eine
   Randbedingung und kein Nudging und kein Large-Scale-Forcing
   (Projektentscheidung).

Im Code von PALM 25.10.1 nachgeprüft:

- `nesting_offline = .T.` setzt `bc_lr`, `bc_ns`, `bc_uv_t`, `bc_pt_t` und
  `bc_q_t` auf `'nesting_offline'` (`src/parin.f90`, Zeile 817 ff.).
  Eine zyklische Richtung ist damit ausgeschlossen.
- Links und rechts, Süd und Nord sind dann Dirichlet-Ränder
  (`src/init_pegrid.f90`, Zeile 709 ff.). Der Ausstrom ist **kein**
  Radiation-Rand. Eine anderslautende Aussage in
  [Krč et al. 2026](../literatur/literatur.md#krc2026meteo), Abschnitt 1.3,
  gilt für diesen Code nicht.
- Pflichten (`src/nesting_offl_mod.f90`, Zeile 2592 ff.):
  - nur in der Root-Domain;
  - beim Kaltstart `initializing_actions = 'read_from_file'`; beim Restart
    ist stattdessen `read_restart_data` zulässig;
  - Turbulenzgenerator.
- Die Höhenstufen des Treibers müssen auf 0,1 · min(dz) genau mit `zu`/`zw`
  übereinstimmen, sonst bricht PALM mit DRV0005 ab
  (`src/netcdf_data_input_mod.f90`, Zeile 2266 ff.). PALM interpoliert nicht vertikal.

## 4. Antrieb

### 4.1 Eingaben (einstellbar)

Vorgabe ist ein heißer Tag mit den in der Tabelle festgelegten Projektwerten. TRY-Tage dienen als Quelle für plausible
Werte. Für Stadtgebiete sind sie nur bedingt repräsentativ
([Wienert et al. 2013](../literatur/literatur.md#wienert2013);
[Methodennotiz TRY](methodennotiz-antrieb-try.md)).

| Eingabe | Vorgabe |
|---|---|
| Tmin, Uhrzeit | 21 °C, 05 Uhr |
| Tmax, Uhrzeit | 35 °C, 16 Uhr |
| rH max, Uhrzeit | 75 %, 04 Uhr |
| rH min, Uhrzeit | 43 %, 16 Uhr |
| Verlauf | linear zwischen Min und Max, über Mitternacht fortgesetzt (fest) |
| Wind in 10 m, Richtung, z0 | 2 m/s, 180° (Süd; bis 11.11.2026 abends 90°, Ost), 0,1 m. Heiße Tage mit Wind aus Südost bis Südwest gelten als realitätsnäher (fachliche Einschätzung, Festlegung 11.11.2026, ohne Literaturbeleg) |
| Bewölkung | 0 (fest); die Strahlung rechnet PALM als Clear-Sky |

KlimaCheck berechnet den Verlauf mit `antrieb.linearer_tagesgang`. Die Interpolation läuft stündlich, auch über Mitternacht.

### 4.2 Warum diese einfache Form genügt

- An einem wolkenlosen, windarmen Strahlungstag wird die Grenzschicht fast nur
  durch Aufheizen von unten angetrieben.
- Mischungsschichtmodelle sind genau für solche Tage gemacht. CLASS gelingt am
  besten an „golden days“ und wurde gegen Radiosonden weltweit geprüft
  ([Vilà-Guerau de Arellano et al. 2015](../literatur/literatur.md#vila2015class);
  [Wouters et al. 2019](../literatur/literatur.md#wouters2019class4gl)).
- Für realistische Tage mit wechselnder Wetterlage treibt die PALM-Community
  mit Mesoskalenmodellen an ([Kadasch et al. 2021](../literatur/literatur.md#kadasch2021);
  [Krč et al. 2026](../literatur/literatur.md#krc2026meteo)). Das brauchen wir hier nicht.
- Ein Radiosondenprofil wäre möglich. Ein Standardprofil ist aber einfacher
  (Projektentscheidung: keep it simple).

### 4.3 Profile am Rand und am Oberrand (stündlich)

- **Θ:**
  - Bis z_i bleibt Θ auf der aus T(t) und Falldruck berechneten
    Mischungsschichttemperatur. Darüber folgt das Profil Θ0 + γ z.
    Θ0 entsteht aus dem Temperaturminimum derselben Druckumrechnung.
  - γ = 3,3 K/km entspricht der Normatmosphäre: g/c_p − 6,5 K/km.
  - KlimaCheck wendet das Schnittpunktverfahren nach [Holzworth 1964](../literatur/literatur.md#holzworth1964)
    auf das lineare Profil an. `antrieb._profile` berechnet z_i = max(Θ_m − Θ₀, 0)/γ.
    Bei Θ_m unter Θ₀ gilt Θ_m nur auf Höhe null. In positiven Höhen gilt
    dann das feste Profil Θ₀ + γz.
  - Eine Alternative wäre das Slab-Modell nach
    [Batchvarova und Gryning 1991](../literatur/literatur.md#batchvarova1991).
    Es braucht aber einen Wärmestrom, und den hat TRY nicht.
- **q:** höhenkonstant aus rH(t), T(t) und dem Bodendruck. Der
  Sättigungsdampfdruck wird nach der Magnus-Formel mit den Konstanten aus
  PALM berechnet (`basic_constants_and_equations_mod.f90`, `magnus_0d`).
- **u, v:** logarithmisches Profil durch den Geschwindigkeitswert der
  Windbezugshöhe. Bei Messreihen gilt die dokumentierte Messhöhe. Ab der
  Obergrenze des logarithmischen Profils bleibt die Geschwindigkeit konstant.
  Wetterrichtungen sind meteorologisch und werden beim Fallbau in das
  Modellgitter gedreht. Die LES kann stündliche Richtungen verwenden.
- **Benannte Vereinfachungen:**
  - Die aus der bodennahen Temperatur berechnete potentielle Temperatur
    dient als Wert der Mischungsschicht. Das ist die in der Methode
    dokumentierte Näherung. Die bodennahe Schicht über dem Hof bildet PALM aus.
  - Θ aus T mit dem Bodendruck des Falls: Θ = T·(1000 hPa/p)^(R/c_p), R/c_p = 287/1005 wie PALM
    (`basic_constants_and_equations_mod.f90`, `exner_function`; `core/klimacheck_core/antrieb.py`,
    `theta_aus_t`). Idealtag p = 1000 hPa; Messreihe das gemessene Mittel über den Vorlauf (S0-4-Fenster) und das
    Rechenfenster. Derselbe Druck geht als `p_surf` an PALM-meteo (LES) bzw. als `surface_pressure` in die
    Namelist (Oberflächenmodus, RANS) und in q; PALM rechnet damit T = Θ·Exner(p) am Boden auf die
    vorgegebene T zurück (DECISIONS 21.12., S0-1 und S0-2). Fälle vor dem 21.12.2026 setzten Θ = T + 273,15
    (LES mit gemessenem `p_surf`: Luft bei 994 hPa um ≈ 0,5 K zu kalt; Oberfläche und RANS ohne
    `surface_pressure`, also 1013,25 hPa: ≈ 1,1 K zu warm); sie bleiben unverändert (S0-7).
  - Die Bodentemperaturen berechnet boden.anfangszustand: Jahreswelle der gewählten Bodenquelle (HOSTRADA, TRY oder Messreihe über zwölf Monate), Handwert mit Begründung als Exponentialprofil, beim Idealtag das Potsdamer Monatsmittel als standortfremde Ersatzparametrisierung (DECISIONS 22.12., Datenbezug 7). Im Expertenmodus ersetzt soil_temperature_c die berechneten Werte. Die Bodenfeuchte startet mit der Vorgabe 0,25 m³/m³, sofern soil_moisture nicht anders gesetzt ist.
  - Das Standardprofil ergibt am Nachmittag unrealistisch hohe z_i (rund 4 km).
    Für eine Domain von etwa 130 m spielt das keine Rolle, denn z_i liegt ab
    etwa 6 Uhr über dem Oberrand.
- **Zeit:** Die Ortszeit des Falls wird in UTC umgerechnet, da PALMs
  `origin_date_time` in UTC steht. Bei Standortpaketen bestimmt die
  gespeicherte Zeitzone für neue Rezepte den zum Datum passenden Versatz,
  etwa MEZ oder MESZ. Vorhandene Rezepte behalten ihren gespeicherten Versatz;
  eine Abweichung zur Zeitzone wird in den Fallangaben vermerkt.
  Die feste MEZ-Zeitachse importierter Stundenreihen bleibt davon getrennt.

### 4.4 Werkzeug

Der dynamische Treiber entsteht mit dem Plugin `synthetic` von PALM-meteo
([Krč et al. 2026](../literatur/literatur.md#krc2026meteo), Abschnitt 2.3.9).
Wir nehmen die Version, die mit PALM 25.10.1 ausgeliefert wird. Zwei Fehler
wurden gefunden, lokal behoben und gegengeprüft (Abschnitt 8).

### 4.5 Gemessener Antrieb (Messreihe)

Übersicht aller Antriebswege, Bedarf von PALM und Adapter: [Antrieb: Wege, Bedarf, Adapter](antrieb-wege.md).

Für reale Tage, etwa die Steinmühle am 26./27.06.2026, ersetzt eine Messreihe den linearen
Tagesgang: `fall_bauen.py --antrieb-reihe <name>_protokoll.json`. Das Protokoll stammt aus
`antrieb_bauen.py` (Stationsdaten und DWD-Strahlung und -Druck; Modellzeit fest MEZ, UTC+1,
[Antriebswege 4.3](antrieb-wege.md#43-eigene-messung)).

- **Profile:** wie in 4.3, aber mit gemessenem T, rH und Wind je Stunde und nicht
  periodisch. Θ0 entsteht aus dem Temperaturminimum der letzten 24 Stunden
  durch Umrechnung mit dem Falldruck; am Reihenanfang zählen die vorhandenen
  Stunden. Für Θ und q verwendet der heutige Fallbau denselben Falldruck aus
  Vorlauf und Rechenfenster. Für die Schulstation ohne Richtungsaufzeichnung
  wird eine feste Windrichtung angegeben. Bei einer vollständigen
  Richtungsreihe kann die LES stündliche Richtungen verwenden.
  *Überholt (Stand vor S0):* p_surf als Druckmittel allein im Rechenfenster
  und Bodenstart als T-Mittel der 24 h vor dem Start. Heute stammt der
  Bodenstart aus der Bodenquelle des Falls, siehe
  [Abschnitt 13](#13-vorgaben-nach-s0-und-ihre-grundlage).
- **Gegenprobe:** Enthält die Reihe genau den linearen Tagesgang, liefert sie am zweiten Tag
  dieselben Profile wie das einfache Profil (`core/tests/test_antrieb.py`, Klasse `Messreihe`).
  Die Kennwerte des Ortstags (für Vorlauf und Puffer) stimmen für die Steinmühle mit der
  KlimaCheck-JSON aus `antrieb_bauen.py` überein.
- **Strahlung:** `radiation_scheme = 'external'`. `fall_bauen.py` schreibt
  `<fall>_strahlung.json` (Global, diffus, langwellig, W/m², horizontal, stündlich ab dem
  Startzeitpunkt). `strahlung_einfuegen.py` trägt sie nach `pmeteo` als `time_rad`,
  `rad_sw_in`, `rad_sw_in_dif`, `rad_lw_in` in den dynamischen Treiber ein, aufgebaut wie
  bei PALM-meteo (`lod` 1, f4, Füllwert −9999). Vor dem Schreiben prüft das Skript
  den gemeinsamen UTC-Ursprung und die Abdeckung der Randzeiten. Der Batch-Läufer
  ruft es nach erfolgreicher Treibererzeugung selbst auf. PALM verwendet im
  `external`-Zweig den ersten Wert bei Modellzeit null. Danach interpoliert es
  zwischen den Stützstellen mit der Strahlungszeit plus aktuellem Modellzeitschritt,
  begrenzt auf die nächste Stützstelle (`radiation_model_mod.f90`, Zeilen 6064–6081).
- **Strahlung bei tief stehender Sonne:** PALM bildet die horizontale direkte
  Komponente aus Global minus Diffus. Im standardmäßigen RTM-Zweig `cache`
  wird bei positiver Sonnenhöhe der Anteil oberhalb von Solarkonstante mal
  Kosinus des Zenitwinkels von direkt zu diffus verschoben. Bei der Projektion
  auf Flächen begrenzt PALM den Nenner auf mindestens 0,0262.
  Das entspricht einem Sonnenstand von etwa 1,5° und stabilisiert die Projektion
  nahe dem Horizont (`radiation_model_mod.f90`, Zeilen 6233–6243, 8916–8929
  und 9123–9129). Die stündlichen Werte im Treiber bleiben dabei erhalten.
- **Vorlauf:** PALM 25.10.1 rechnet im Vorlauf auch bei `external` clear-sky
  (`radiation_model_mod.f90`, Zeile 1641–1646 und 3398–3403, ohne Schalter). PALM-meteo
  könnte Strahlung für den Vorlauf schreiben (`radiation.spinup_length` in `template.yaml`),
  diese PALM-Version liest sie dort aber nicht. Gemessene Strahlung wirkt deshalb erst ab dem
  Startzeitpunkt; im Oberflächenmodus, der nur aus dem Vorlauf besteht, gar nicht. Dort
  werden nur die Kennwerte des Tags verwendet, und `<fall>_fall.json` vermerkt das.
  Gegenbefund: [Radović et al. (2026)](../literatur/literatur.md#radovic2026) rechnen mit PALM 25.04
  den Vorlauf als eigenständigen Modus mit Strahlung aus WRF über das `external`-Schema. Ob 25.04
  hier anders programmiert ist oder ob dafür PALM angepasst wurde, ist ungeklärt; der Vergleich mit
  dem 25.04-Quelltext steht aus. Entscheidung Projektleiter 13.11.2026: PALM wird nicht gepatcht,
  die Einschränkung gilt ([Arbeitsstand](../../STATE.md), Merkzettel).

**Strahlungsquellen** (geprüft 13.11.2026):

| Quelle | Größen | Auflösung | Einschränkungen |
|---|---|---|---|
| DWD 10 min `solar` ([Beschreibung](../literatur/literatur.md#dwd_solar_10min)) | Global, diffus, langwellig abwärts | Station, 10 min, UTC | dünnes Netz (Steinmühle: 20,4 km bis 01639); **verwendet** |
| DWD stündlich `solar` ([Beschreibung](../literatur/literatur.md#dwd_solar_hourly)) | `FG_LBERG`, `FD_LBERG`, `ATMO_LBERG` | Station, Stunde, ab 1945 | 56 Stationen; Zeitbezug (`MESS_DATUM_WOZ`) vor Nutzung klären |
| LSA SAF ([Produkte](../literatur/literatur.md#lsasaf_radiation)) | MDSSFTD global und diffus, MDSLF langwellig | 3 km, 15 bzw. 30 min | Registrierung; MDSLF operationell erst ab 2016 |
| CAMS ([Datensatz](../literatur/literatur.md#cams_solar_timeseries)) | GHI, BHI, DHI, BNI | Punktzeitreihe, ab 1 min, ab 2004 | keine Langwelle; Zeitbezug nur für den 1-min-Modus angegeben |
| ERA5-Zeitreihe ([Datensatz](../literatur/literatur.md#era5_sl_timeseries)) | laut Seite nicht einzeln genannt | 0,25°, stündlich, ab 1940 | nächster Gitterpunkt; ob ssrd, fdir, strd enthalten sind, offen |

## 5. Turbulenz am Einlass

- Der STG wird über die Namelist `&stg_par` eingeschaltet
  (`src/synthetic_turbulence_generator_mod.f90`, Zeile 1124 ff.).
- Die Reynolds-Spannungen werden nach Rotach et al. (1996) aus den
  Einstromprofilen, z_i, u* und dem Wärmestrom parametrisiert. Die
  Turbulenzstatistik wird alle `dt_stg_adjust` = 1800 s angepasst, was für
  Tagesgänge wichtig ist (`docs/content/data/namelists/stg_par.yml`).
- **Grenze 1:** Der Vorlauf für voll entwickelte konvektive Turbulenz
  beträgt nach dem PALM-Guide d = 2 u_h z_i / w*. Im Mesoskalenkontext sind das
  typischerweise 10–15 km (`docs/content/Guide/Modules/Mesoscale_nesting/index.md`;
  [Kadasch et al. 2021](../literatur/literatur.md#kadasch2021)). Auf 100 m plus
  Puffer ist die konvektive Turbulenz am Einlass nicht entwickelt. Im Hof
  entsteht sie an Gebäuden, Bäumen und durch das Aufheizen.
- **Grenze 2:** Ein Oberrand, der die konvektive Grenzschicht deckelt, senkt
  die TKE. Bei h/5 bzw. h/10 sind es bis zu 61 % bzw. 44 %
  ([Grylls et al. 2020](../literatur/literatur.md#grylls2020)).
- Beide Grenzen gehören in jeden Bericht. Sie betreffen vor allem die
  turbulenten Größen, weniger die strahlungsdominierten wie T_mrt.

## 6. Domain

### 6.1 Höhe

| Quelle | Oberrand | Geltungsbereich |
|---|---|---|
| COST 732 (Franke et al. 2007), wiedergegeben in [FAIRMODE WG4](../literatur/literatur.md#fairmode_wg4) | mindestens 5 H_max über dem höchsten Gebäude | Stadtströmung, vorwiegend RANS |
| AIJ ([Tominaga et al. 2008](../literatur/literatur.md#tominaga2008aij)) | 5H oder mehr; mit Umgebung so hoch wie die Grenzschicht; Blockierung < 3 % | Fußgängerwind, RANS |
| LES-Richtlinie ([Zheng et al. 2021](../literatur/literatur.md#zheng2021les)) | Gesamthöhe 7,5H; luv 5H, lee 10H; 2,5H ist die gesamte Breite der quer periodischen Straßenschlucht, kein Seitenabstand | LES einer Straßenschlucht |

- PALM nennt keine Zahl.
- Der Sinn aller Regeln ist der Blockierungseffekt eines festen Oberrands. Der
  gilt auch bei vorgegebenem Wind am Oberrand.
- Die Nesting-Literatur zu PALM verlangt, dass die Höhe mit der Grenzschicht
  skaliert und die Breite mehrere Grenzschichthöhen umfasst
  ([Hellsten et al. 2021](../literatur/literatur.md#hellsten2021)). Auf
  100 × 100 m ist das nicht erfüllbar. Daraus folgt die Grenze in Abschnitt 5.
- **Zielhöhe:** In der Vorgabe nimmt der Fallbau den größten Wert aus
  7,5 · h_max + Relief, der Mindesthöhe des Falls und dem Streckungsbeginn
  plus vier Grundschichtdicken. Die LES-Namelist setzt standardmäßig
  `rayleigh_damping_factor = 0.01`. PALM setzt ohne vorgegebene Höhe den Beginn
  der Dämpfung auf zwei Drittel der obersten skalaren Gitterhöhe
  (`check_parameters.f90`, Zeilen 1192–1197). Bei einer Expertenvorgabe gilt
  die wirksame Höhe aus der Namelist. Der Gitterblock in `fall.json` enthält
  weiterhin den berechneten Standard. Zur Stärke der Dämpfung verweist die
  PALM-Doku auf [Khan et al. 2025](../literatur/literatur.md#khan2025wes).

### 6.2 Vertikales Gitter

- **Feiner Bereich bis zur Streckungsgrenze.** Der Fallbau addiert zu h_max
  das Relief (höchster minus tiefster Geländewert im zugeschnittenen Paket)
  und den feinen Puffer. Der Puffer beträgt standardmäßig 5 m. Seit der
  Entscheidung vom 30.12.2026 ist 20 m über dem Modellnullpunkt die
  Untergrenze. Der größere Wert wird auf ein Vielfaches von dz aufgerundet.
  - Zwischen Boden und zu(1) = dz/2 verwendet PALM die Ähnlichkeitstheorie
    nach Monin und Obukhov (MOST).
  - Feiner ist dort nicht automatisch besser, denn z0 wird auf das 0,5-Fache
    der Höhe der bodennahen Schicht begrenzt.
- **Streckfaktor 1,08**, höchstens 1,10–1,12 nach der PALM-Doku
  (`dz_stretch_factor`, mit Verweis auf Kalnay de Rivas 1972). dz_max ist 4 m.
- **Höhenanker:** Die Web-Fallvorbereitung trägt bei fehlendem Festwert
  einen Projektanker in das Rezept ein. Der Fallbau verwendet den höheren
  Wert aus diesem Anker und der höchsten Oberkante der gewählten Szene.
  Der gemeinsame Anker unterstützt Fallvergleiche. Zusätzlich müssen das
  Relief, Zuschnitt und Gitterparameter der verglichenen Fälle passen.
- **PALM und PALM-meteo müssen dieselben Höhenstufen haben.**
  - PALM-meteo kennt nur die alten Streckungsparameter `dz_stretch_level`,
    `dz_stretch_factor` und `dz_max`. PALM nimmt sie noch an
    (`src/init_grid.f90`, Zeile 181 ff.).
  - Die beiden Programme beginnen die Streckung nach unterschiedlichen
    Bedingungen (Abschnitt 8.2). PALM-meteo ist deshalb lokal an PALM angeglichen.
  - Zusätzlich wählt `domain.vertikales_gitter` die Streckhöhe als ganzzahliges
    Vielfaches von dz und vergleicht beide Verfahren mit einer Toleranz von
    0,1 · dz. Die Schichtzahl des gebauten Falls ist ein Vielfaches von acht.
- **Mindestabstand:** PALM-meteo berechnet aus dem Static Driver einen
  Oberflächenindex und verlangt bis zur Streckung drei weitere Schichten
  (`nscl_free`). Diese Prüfung verwendet Gelände, Gebäude und LAD aus dem
  gebauten Treiber.

Rechenprobe vom 30.12.2026 auf Basis von `0e000a3` mit der 20-m-Untergrenze,
den Standardparametern des Fallbaus und flachem Gelände.

| h_max | nz | fein bis | Oberrand |
|---|---|---|---|
| 12 m | 48 | 20 m | 101,9 m |
| 14,8 m | 56 | 20 m | 133,9 m |
| 20 m | 64 | 25 m | 150,9 m |

### 6.3 Puffer

Für neue LES-Rezepte stehen die Pufferkarten „Nach Literatur“ und „Maximal
verkleinert“ bereit. Nach Wind verwendet der Fallbau die stündliche
Anströmung, mit Vorgabefaktor 2; der gleichmäßige Puffer hat dieselbe
Breite auf allen Seiten. Die FFT-Wahl kann die gewünschten Breiten ändern.
Maßgeblich sind die im Fall gespeicherten gerechneten Breiten.
Luv und Lee orientieren sich am Verhältnis der zitierten LES-Richtlinie;
der Seitenabstand ist eine gesonderte Projektannahme, nicht deren Vorgabe.
[Bedienung und Grenzen](../web/de/anleitung.md#rand-ausgaben-und-modellzeit-im-fallformular)

Die folgenden Stufen und Laufbefunde beschreiben den historischen
Versuchsplan. Die damalige Stabilität eines Laufs belegt nicht automatisch
die Stabilität anderer Standorte, Antriebe oder Pufferwahlen.

- **Homogene Oberfläche:** kurzer Rasen (vegetation_type 3, soil_type 2). Das
  entspricht der Legacy-Zuordnung. Die Werte sind einstellbar.
- **Lage:** Luv und Lee ergeben sich aus der Windrichtung. Ab ±67,5° zur
  Seitennormalen gilt eine Seite als Seitenpuffer.
- **Kernmaske:** Mit ihr blendet die GUI die Puffer aus (Projektentscheidung).
- **Stufen** in Vielfachen von h_max (luv/lee/seitlich): 1/1/0,5, dann 2/3/1,
  dann 5/10/2,5. In der letzten Stufe folgen Luv und Lee der LES-Richtlinie;
  der seitliche Wert ist die damalige Projektwahl. Die Stufen
  werden nacheinander auf Stabilität über den Tag getestet (Projektentscheidung).
- **Stabil** heißt:
  - Der Lauf endet ohne Abbruch.
  - Zeitschritt und Divergenz bleiben unauffällig.
  - Die Massenkorrektur am Oberrand bleibt klein.
  - Θ driftet im Kern nicht.
- **Festlegung 11.11.2026 (Projektentscheidung):** Stufe 1 bleibt, wenn sie über den Tag stabil ist. Zwingend ist aber ein Vergleichslauf mit Stufe 2. Er zeigt, wie empfindlich die Kernwerte auf den Puffer reagieren. Stufe 1 hat 136 × 120 m (nach der FFT-Rundung 136 × 136 m), die LES-Richtlinie ergäbe für h_max = 14,8 m etwa 322 × 174 m.
- **Ergebnis des Vergleichs (11.11.2026):** Stufe 1 reicht in diesem einstündigen Vergleich. Die mittleren absoluten Zellabweichungen liegen unter den damaligen Schwellen: Θ 0,08 K, Wind 0,07 m/s, T_mrt 0,26 K, UTCI 0,78 K. Bei UTCI liegt das 95-%-Perzentil bei 2,1 K, unter anderem weil Momentanwerte verglichen wurden. Bericht: [Puffervergleich](../../validation/ergebnisse/2026-11-11_puffervergleich/bericht.md).
- **Nachtrag (11.11.2026, abends): Stufe 1 ist für die Stabilität zu klein.** Mit dem Standortpaket
  des Legacy-Hofs brachen alle LES mit Stufe 1 (136 × 120 Zellen) im ersten LES-Schritt ab
  (SIGFPE in `calc_ol`, `surface_layer_fluxes_mod.f90` Zeile 817), unabhängig von Startzeit
  (9, 10, 12 Uhr), winddamp und Transpiration; Treiber ohne NaN (`treiber_pruefen.py`). Mit
  Stufe 3 (328 × 176 Zellen, `kc_legacyho_ist_les_5`) lief die LES. Der Vergleich oben bleibt für
  die Ergebnisse gültig, wo Stufe 1 lief; als Vorgabe gilt jetzt Faktor 5 (= Stufe 3). Ein
  kleinster stabiler Faktor wird nicht bestimmt, weil er von Modellkonfiguration und
  Anströmrichtung abhängt (Entscheidung 11.11.2026).
  Ein Lauf des Projektleiters mit Stufe 2 (luv 2, lee 3, seitlich 1 · h_max) lief am Abend des
  11.11.2026 stabil (Zwischenstand während des Laufs; Fallname und Ende nachtragen). Die Vorgabe blieb
  zunächst Faktor 5.
- **Festlegung 14.11.2026 (Projektleiter): Vorgabe Faktor 2.** Faktor 2 läuft stabil (Burntest D,
  `kb_d_r180_ist_les`, 459 LES-Minuten, 12.–13.11.2026) und ist schneller; Weboberfläche,
  Rechenprofile (`site/gemeinsam/rechenprofile.json`) und Laufzeitschätzung nehmen 2.
- **Ausreichend** ist ein Puffer, wenn sich Θ, Wind, T_mrt und UTCI in 1,1 m
  im Kern gegenüber der vorigen Stufe weniger als eine vorher festgelegte
  Schwelle ändern.
- **Kurztest gleichmäßiger Puffer (creu 25.12.2026, Rechentest „LES schneller“):** Liebig, Ist-Zustand, 14 Uhr
  Ortszeit, Kaltstart, 30 Modellsekunden, Pufferart gleichmäßig, FFT-Anpassung „kleiner“. Stärkster Aufwind
  (`wmax` aus `RUN_CONTROL`, Ort jeweils im Kern) am Ende der 30 Sekunden:

  | Lauf | Puffer N × h_max | Punkte x × y | stärkster Aufwind (m/s) | gegenüber N = 2 |
  | --- | --- | --- | --- | --- |
  | R1 | 2 | 261 × 421 | 2,83 | – |
  | R4 | 1 | 211 × 379 | 2,87 | +1 % |
  | R5 | 0,5 | 183 × 353 | 3,02 | +7 % |
  | R6 | 0,25 | 169 × 337 | 3,74 | +32 % |

  30 Modellsekunden nach einem Kaltstart sagen nichts über den eingeschwungenen Tagesgang (Einschwingen 3 bis 6 h,
  Abschnitt 14). Die Tabelle zeigt nur, dass ein schmaler Rand schon in den ersten Sekunden auf den Kern wirkt. Wie
  stark ein schmaler Puffer den Wind im eingeschwungenen Zustand verfälscht, ist nicht untersucht. Daher trägt die
  Karte „Maximal verkleinert“ im Fallformular den Hinweis „Risiko“, und die Vorgabe bleibt „Nach Literatur“
  (DECISIONS 25.12.).

### 6.4 Punktzahlen

Die Prozesszahl gehört zum jeweiligen Fall. Die Regel für die
Gebietszerlegung und die Vorgabe des Drucklösers stehen in der
[Laufverwaltung](../laufverwaltung.md). Bei der LES bestimmt die Wahl der
FFT-Anpassung, ob die horizontale Länge verkleinert, vergrößert oder
beibehalten wird. Die Funktionen fft_zellen und fft_punkte_anpassen wenden
diese Wahl an. Für nichtzyklische Ränder bewertet die FFT die horizontale
Punktzahl abzüglich eins. Die feste Prozesszahl und Rundung in den frühen
Versuchen beziehen sich auf die damalige Konfiguration.
[FFT-Auswahl im Code](../../core/klimacheck_core/domain.py).

## 7. Laufkonfiguration

| Baustein | Einstellung | Bemerkung |
|---|---|---|
| Turbulenzmodell | `1.5-order` (LES) | |
| Oberflächen-Vorlauf | `spinup_time` = 86400 s in allen Rechenarten (S0-8); Mittel und Amplitude in Θ an die Stunden des Vorlaufs angepasst (S0-4; vor dem 21.12.2026 aus Tmin/Tmax des Lauftags) | Der Vorlauf ist mit Offline-Nesting im Code vorgesehen (`nesting_offl_mod.f90`, Zeilen 407 und 3016) |
| Strahlung | Idealtag `clear-sky`; LES mit vorhandener Strahlungsreihe `external`; RTM mit Reflexionen | Im Oberflächenvorlauf bleibt auch bei `external` Clear-Sky wirksam, siehe 4.5. |
| Pflanzen | PCM aus dem statischen Treiber, `canopy_drag_coeff` = 0,15 (PALM-Vorgabe; bis 06.12.2026 0,3 ohne Quelle), `plant_canopy_transpiration = .T.` (ab 11.11.2026, externe Prüfung E7); ohne Krone kein PCM (PCM0013) | |
| Komfort | BIO, `thermal_comfort = .T.`; Ausgabe `bio_mrt*`, `bio_utci*`, `bio_perct*` | |
| Ausgabe | Der Fall setzt Ausgabeintervall und Mittelung. Für die LES können geländefolgende Masken und 2-m-/10-m-Diagnosen ausgegeben werden. Die wirksame Ausgabehöhe ergibt sich aus der zugehörigen Ebene und dem vertikalen Gitter. | Feste xy-Schnitte können in höher gelegenem Gelände leer sein. Im Oberflächenmodus bleiben Luft und Wind vorgegeben, die Diagnosen oberhalb der ersten Ebene geben Werte des Anfangsprofils wieder. [Auswertung und Höhenbezug](eigene-physik.md#6-auswertung) · [Namelist-Auflösung](../../core/klimacheck_core/palm_parameter.py) |
| Verortung | `origin_x/y` ist die untere linke Rasterecke nach Zuschnitt und Puffer; daraus entstehen `origin_lat/lon`. Die Variable `crs` trägt den zugehörigen vollständigen UTM-32N-Attributsatz (EPSG:25832 oder 32632); `rotation_angle` modulo 360°. | PALM-meteo verlangt `crs`; PALM liest den vollen Attributsatz (`netcdf_data_input_mod.f90`, Zeile 1004 ff.). Georeferenz und Herkunft folgen dem Standortpaket; die synthetische Geometrie der frühen Versuche ist davon zu unterscheiden. |

Die frühere Ausgabe mit einem 30-Minuten-Mittel und den Schnitten der
1-m-Konfiguration ist im Versuchsteil dokumentiert. Bei der Auswertung
eines konkreten Laufs gelten dessen Namelist, Zeitachse und Ausgabequelle.

## 8. Eingriffe in Werkzeuge

Die vollständigen PALM-Quellen bleiben außerhalb des Repos (GPL); das Repo enthält
die Patches und den Code zum Erzeugen der fallbezogenen Quellkopien. Die beiden
ursprünglichen Korrekturen an PALM-meteo stehen als ein Patch in
`install/patches/palm_meteo_25.10.1_klimacheck.patch` (GPL-3.0-or-later) und werden von
`install/03_palm_meteo.sh` angewendet, die Originale als `.orig` neben den Dateien. Die ersten
Einzelpatches liegen auf hal2 unter `~/dev/_palm_runs/patches/`.

Zusätzlich wendet die Installation den Patch
`install/patches/palm_meteo_lad_modellgitter.patch` an. Er berücksichtigt einen
ausdrücklich als Modellgitter bezeichneten Höhenbezug der LAD bei der
Oberflächenhöhenprüfung. Der heutige KlimaCheck-Static-Driver setzt dieses
optionale Attribut nicht. [Kronenvolumenvertrag](../../spec/standortpaket.md#aufgeloeste-kronenvolumen)

Neue LES-Fälle erhalten außerdem die später ergänzte Korrektur des
Interpolationszweigs von `qv_2m`. Zusammen mit den unten erläuterten
Änderungen sind es sechs PALM-Korrekturen in drei Dateien. Geltungsbereich
und Höhenbeschränkung stehen bei den
[PALM-Quelltextkorrekturen](palm-source-corrections.md#4-humidity-at-2-m).

1. **PALM-meteo `synthetic.py`, `interp_next_time`:**
   - Fehler: Eine Liste wird mit einem Datum indiziert. Ab dem zweiten
     Zeitintervall bricht der Lauf mit TypeError ab. Bestätigt im Probelauf
     `kc_meteo_tag`.
   - Korrektur: `dt <= self.next_dt`.
2. **PALM-meteo `setup.py`, Beginn der Streckung:**
   - Fehler: PALM-meteo prüft `lev + dzs >= dz_stretch_level`. PALM bildet die
     Streckhöhe dagegen auf die nächsttiefere zu-Ebene ab und prüft an der
     vorherigen Ebene.
   - Korrektur: wie in PALM. Gegenprobe für dz = 0,5, 1 und 2 m und
     Streckhöhen 2–60 m in Schritten von 0,1 m: keine Abweichung.
3. **Historischer Gegencheck:** Beide Fehler wurden damals auch in
   PALM-meteo 2.8.2 (PyPI) festgestellt. Als damaliger Stand ist ein noch
   nicht eingereichter Entwurf unter
   `~/dev/_palm_runs/patches/ISSUE_palmmeteo_entwurf.md` vermerkt. Das ist
   keine erneute Prüfung heutiger Paketfassungen oder des Meldestatus.
4. **PALM `synthetic_turbulence_generator_mod.f90`, `calc_coeff_matrix` (creu 24.12.2026):**
   - Fehler: Die LES `kc_palm_liebig_ist_ist_v0_2_0_1` brach beim Start von Teil 7 (Modellzeit 3:00) mit
     SIGFPE in Zeile 2383 ab, dritte Schleife von `calc_coeff_matrix` (Zeilen 2380–2387). Die Wurzel
     `SQRT( a33(k) )` steht dort im Zweig `IF ( a33(k) > 10E-6_wp )`. GCC 13.3 vektorisiert die
     Schleife mit `-O3` und rechnet die Wurzel vor der Abfrage (`sqrtpd` im Objektcode); bei negativem
     `a33` löst `-ffpe-trap=invalid` aus, obwohl das Ergebnis verworfen würde. Negativ wird `a33` bei
     bestimmten Windrichtungen im Modellgitter, etwa um 21° oder −68° zur x-Achse (atan(v/u)).
     Befund des Projektleiters vom 24.12.2026.
   - Korrektur: genau eine Zeile `!GCC$ NOVECTOR` direkt vor `DO  k = nzb+1, nzt+1` dieser Schleife. Sie
     schaltet nur die Vektorisierung dieser Schleife ab; die Formeln bleiben gleich. Mit der Zeile rechnete
     derselbe Lauf ab der Sicherung weiter.
   - Umsetzung: kein Patch am installierten PALM. Jede LES bekommt die korrigierte Datei in
     `<job>/USER_CODE/`; palmrun übersetzt sie über `%user_source_path` mit
     (`core/klimacheck_core/palm_quelltext.py`, [Laufverwaltung](../laufverwaltung.md#palm-quelltextkorrektur-je-les),
     [DECISIONS](../../DECISIONS.md)). Gegenprobe am 24.12.2026 mit gfortran 13.3 und den Optionen aus
     `.palm.config.gfortran_parallel`: eine Testschleife mit negativem `a33` brach ohne die Zeile mit
     SIGFPE ab und lieferte mit ihr `10E-8`. Der Test `core/tests/test_palm_quelltext.py` prüft die
     korrigierte Fassung. Fundstellen: PALM 25.10.1, Commit `d0c15822`
     ([PALM-Quelltext und -Doku](../literatur/literatur.md#palm_src_docs_25_10)).
5. **PALM `nesting_offl_mod.f90`, `nesting_offl_bc` (creu 25.12.2026):**
   - Fehler: `nesting_offl_bc` setzt u und v an den Randwerten der vier Seiten aus dem dynamischen Treiber,
     aber nicht an den Eckpunkten außerhalb des Gebiets (zum Beispiel `u(:,nys-1,nxl)` oder
     `v(:,nyn+1,nxr+1)`). Dort bleibt der Startwind stehen. Befund des Projektleiters vom 25.12.2026: Daraus
     entsteht an den Ecken eine künstliche Scherung, die subskalige turbulente kinetische Energie (SGS-TKE, der
     nicht aufgelöste Teil der Turbulenz) wächst, und der Zeitschritt fällt (0,23 statt 0,35 s).
   - Korrektur: ein Block „!-- KlimaCheck: update the corner ghost points“ direkt vor „!-- Finally, set second
     time level.“ in `nesting_offl_bc`. Er belegt je Ecke mit Dirichlet-Rand auf beiden Seiten die u- und
     v-Eckpunkte mit dem aktuellen Randwind der Nachbarzelle; sonst ändert er nichts.
   - Umsetzung wie bei Punkt 4: korrigierte Datei in `<job>/USER_CODE/` (`palm_quelltext.korrigieren_ecken`,
     Vorlage des Projektleiters `<job>/USER_CODE/nesting_offl_mod.f90`). Die Einfügestelle muss genau einmal und
     innerhalb von `nesting_offl_bc` stehen, sonst Meldung. Der Test `core/tests/test_palm_quelltext.py`
     übersetzt den Block mit gfortran an einem kleinen Feld: Alle acht u- und v-Eckbereiche tragen danach den
     aktuellen Randwind, das Innere bleibt unverändert.
6. **PALM `synthetic_turbulence_generator_mod.f90`, Seeds (creu 25.12.2026):**
   - Befund des Projektleiters: `stg_generate_seed_yz` und `stg_generate_seed_xz` summieren je Randpunkt über ein
     Rechteck aus (2 n_y + 1) × (2 n_z + 1) Punkten, n in Wirbelgröße. Im Rechentest R1 (14 Uhr Ortszeit) brauchte
     `synthetic_turbulence_gen` 87,6 von 254 s (0,80 s je Zeitschritt), davon 85,2 s „STG f_n factors“; im Testlauf
     T1 um Mitternacht 0,03 s je Schritt. In Teil 9 des gesicherten Laufs `kc_palm_liebig_ist_ist_v0_2_0_1`: 3895 von
     16780 s.
   - Korrektur: Der Filter ist je Höhe trennbar (b_y(jj,k) · b_z(kk,k)). Erst über z in ein Hilfsfeld `seed_z`
     summieren, dann waagerecht, gibt dasselbe bis auf Rundung (`palm_quelltext.korrigieren_seed`, Vorlage des
     Projektleiters `patch_stg.py`). Genau vier Fundstellen (je Routine lokal und verteilt),
     sonst Meldung. Dieselbe Datei wie Punkt 4; beide Korrekturen wirken zusammen.
   - Der Test `core/tests/test_palm_quelltext.py` übersetzt die Routinen im Wortlaut von PALM 25.10.1 alt und
     korrigiert mit den Optionen der palmrun-Konfiguration und vergleicht für Wirbelgrößen 3, 30 und 90 Punkte:
     höchstens 1E-12 relative Abweichung (Vorlage des Projektleiters `stg_vergleich.f90`).
   - Die drei PALM-Korrekturen der Punkte 4 bis 6 und die beiden Randfehler (v am Westrand in `stg_main`,
     Feuchte `q_p` am Südrand in `nesting_offl_bc`, [DECISIONS](../../DECISIONS.md) 25.12.2026), stehen mit Datei,
     Routine, Zeile, Folge und Beleg auf der deutschen Seite mit englischer Gegenfassung:
     [PALM source corrections](palm-source-corrections.md). Dort liegt auch der Patch
     `install/patches/palm_25.10.1_klimacheck.patch` gegen das unveränderte PALM 25.10.1.
7. **`winddamp` (PALM-meteo, berichtigt 25.12.2026):**
   - Das Plugin wirkt nur auf den Startwind der LES, die Variablen `init_atmosphere_u`, `_v` und `_w` im
     dynamischen Treiber (`palmmeteo_stdplugins/winddamp.py`, `write_data`), nicht auf die Randwerte während
     der Rechnung. Es soll Instabilitäten des Drucklösers im ersten Zeitschritt vermeiden (Docstring der
     Klasse `WindDampPlugin`).
   - Mit den Werten von KlimaCheck (`damping_dist: 2`, `num_zeroed: 1`, `stagger_method: minimum`;
     `core/klimacheck_core/antrieb.py`, `_synthetic_text`) ist der zellbezogene Faktor in Hindernissen
     und bei einem waagerechten Gitterschritt Abstand 0, bei zwei Schritten 0,5, weiter weg 1.
     Gezählt werden Schritte entlang der x- und y-Achse; auf den versetzten Windflächen gilt das
     Minimum der beiden Nachbarzellen.
   - Neue LES im Fallformular haben `winddamp` bei beiden Pufferkarten ein.
     Vorlagen und feste Profile behalten ihren gespeicherten Wert, soweit die
     gewählte Pufferart ihn zulässt. „Gleichmäßig“ verlangt immer ein.
     Der direkte Fallbau hat die Dämpfung ebenfalls an, sofern nicht
     `--ohne-winddamp` angegeben ist. Die frühere Vorgabe aus stammt aus dem
     historischen Versuch in Abschnitt 11 und gilt nicht allgemein für heutige Fälle
     ([DECISIONS](../../DECISIONS.md), creu 25.12.2026).

## 9. Warnungen im ersten Lauf und ihr Umgang

Die datierten Laufzeiten und Fehlermeldungen sind historische Befunde.
Für heutige Fälle gelten die gespeicherte FFT-Wahl, die Installationsprüfung
des parallelen NetCDF und die dokumentierten Modellanpassungen. Offene
Ursachenfragen alter Ausgabedateien sind damit nicht nachträglich geklärt.

| Meldung | Bedeutung | Umgang |
|---|---|---|
| PAC0203 | FFT-Länge ny = 119 enthält den Primfaktor 17 | gemessen in `kc_tag_p1`: fft_y 51 s gegen fft_x 31 s, Nachteil etwa 20 s von 1144 s (2 %). Die Rundung auf 136 Punkte hätte 13 % mehr Zellen gekostet, zwischen 112 und 132 gibt es keine durch 4 teilbare Alternative. Die Warnung bleibt deshalb bewusst stehen, `FFT_RUNDUNG = False`. **Stetiger Puffer (creu 24.12.2026):** In `kc_liebig_ist_v0_2_0_3` ist die FFT-Länge Nord–Süd eine Primzahl (480 Zellen: 479, 488 Zellen: 487); gemessen in `MONITORING` (`_cpu.004`, `.006`, `.008`, `.009`) kostet fft_y mit 479 rund 20,5 % der Rechenzeit, fft_x mit 215 = 5 · 43 rund 5,8 %. Pauschales Aufrunden wäre zu teuer (296 → 344, +16 %). Deshalb nimmt der stetige Puffer je Achse nach dem Aufrunden auf `VIELFACHES` die nächste günstige Punktzahl, wenn sie höchstens 6 % größer ist (`domain.fft_punkte`, `FFT_ZUSCHLAG_MAX`; 480 → 496, 216 bleibt); der stufige Puffer bleibt unverändert. **FFT-Anpassung als Wahl (creu 25.12.2026):** In neuen LES-Rezepten gilt statt der 6-%-Regel die Wahl `fft_anpassung` (Vorgabe „kleiner“: nächste günstige Länge nach unten), jede ganze Punktzahl je Achse, auch ungerade; der Unterschied geht gleichmäßig auf gegenüberliegende Seiten (`domain.fft_zellen`, DECISIONS 25.12.). Im Testlauf `kc_test_lesschnell_t1_n2_konservativ` (264 × 456, alte Regel) brauchte fft_x mit Länge 263 rund 28,4 % der Rechenzeit |
| STG0012 | Die Grenzschicht aus dem Treiber reicht über den Oberrand; Störungen können aufschaukeln | Folge der flachen Domain (Abschnitte 5 und 6.1). UMAX, WMAX und Divergenz werden beobachtet. Wenn nötig, wird der Oberrand erhöht |
| PAC0191 | DOM-Meldung beim Schreiben von DATA_TOPO_SURF | Laut Kommentar im Code (`data_output_topo_and_surface_setup_mod.f90`, Zeile 434) eine bekannte Fehlmeldung. In `kc_tag_p1` fehlt die Datei aber in der Ausgabe, die Meldung war also nicht folgenlos. Die Datei enthält nur Geometrie für die Darstellung und wird für die Auswertung nicht gebraucht. In `kc_ofl_v1` und `kc_tag_v1_ow` (11.11.2026) nennt die Meldung die NetCDF-Ursache: „Parallel operation on file opened for non-parallel access“. Die Datei wird also parallel beschrieben, aber nicht parallel geöffnet. Ob das an der Ausgabeeinstellung (`netcdf_data_format`) oder an der NetCDF-Bibliothek ohne Parallel-I/O liegt, ist noch zu prüfen |
| LSM0048 (Abbruch) | z0 einer natürlichen Fläche ≥ 0,5 · z_mo; z_mo ist der Abstand der ersten Gitterebene zur Oberfläche, bei dz = 1 m also 0,5 m, die Grenze 0,25 m (`land_surface_model_mod.f90`, Zeile 3868–3913). Am 15.11.2026 brach so jeder Fall von `opendata_steinmuehle` nach Sekunden ab: Gehölz ist `vegetation_type` 16 mit z0 = 0,25 m, also genau auf der Grenze (PALM prüft mit ≥). Wald- und Hochgrastypen (4–8, 11, 14, 17, 18) lägen weit darüber | **Entscheidung Projektleiter 15.11.2026:** `allow_roughness_limitation = .T.` (PALM setzt z0 auf 0,5 · z_mo), aber nicht still. `fall_bauen.py` prüft vorab dieselbe Bedingung (`palm_treiber.rauigkeit_begrenzt`), schreibt jede Begrenzung mit Belag, Zellenzahl, altem und neuem z0 als `palm_anpassungen` in `<fall>_fall.json` und ins Log („ACHTUNG Modellanpassung“); die Oberfläche zeigt sie in der Fallliste („⚠ PALM-Anpassung“) und bei den Ergebnissen. Für Gehölz bei dz = 1 m bleibt der Wert gleich (0,25 m). Grenze: Auf 1 m Gitter lässt sich hohe Vegetation über z0 nicht abbilden; Bäume gehören in die Kronen (LAD), nicht in die Rauigkeit |
| SIGFPE `urban_surface_mod.f90:5097` (Abbruch im ersten Vorlauf-Schritt) | Gründach auf Dach mit dünner, sehr leitfähiger Außenschicht (Liebig: 110 Zellen auf 1–2 cm Stahl, lambda 45). PALM koppelt Grün direkt an die äußerste Dachschicht (`usm_wall_heat_model`, Z. 3733–3768); der Kopplungsterm fehlt in der Zeitschrittregel (`usm_timestep`, Z. 5326–5354), die explizite Rechnung schaukelt auf bis zum Überlauf in T⁴. Eingegrenzt mit `usm_bisektion.py` (15.11.2026): u0 Kontrolle Absturz, u1 ohne Gründach läuft, u2 ohne Glasdach Absturz, u3 ohne beides läuft, u4 ohne eigene Gebäudeparameter (Gründach auf Vorgaben des Gebäudetyps) läuft. Gegenprobe mit Fix: `kc_liebig_test_b` (Oberflächenmodus, 1 h Vorlauf, neuer Fallbau) läuft durch | **Entscheidung Projektleiter 15.11.2026 (Option B):** unter Gründach statt eines Dachs mit Außenschicht lambda/Dicke > 100 W/(m²K) die thermischen Schichten des häufigsten geeigneten Dachsatzes im Modellgebiet des Falls. Geeignet sind Sätze mit unkritischer Außenschicht und ohne Fensteranteil. Sätze mit mindestens einer Schicht mit λ ≤ 0,1 W/(m K) haben Vorrang. Die Auswahl wird nach dem Zuschnitt des Standortpakets getroffen (`palm_treiber.gruendach_unterbau`) und erscheint in `palm_anpassungen`. Betrifft Pakete mit eigenen Gebäudesätzen |

## 10. Laufzeit (gemessen, `kc_tag_p1`)

Historischer Versuch vom 11.11.2026. Die Tagesdauer unten ist die damalige
Hochrechnung aus 30 Minuten LES, keine aktuelle Laufzeitmessung eines Tages.

- 136 × 120 × 56 Punkte, 8 Prozesse (2 × 4); 24 h Vorlauf und 30 min LES in 1144 s.
- Davon entfallen 111 s auf den Vorlauf. Die LES braucht etwa 0,5 min Rechenzeit pro simulierter Minute, ein Tag von 08–18 Uhr also rund 5 h.
- Anteile: prognostische Gleichungen 41 %, Drucklöser 16 % (FFT x und y zusammen 7 %), Turbulenzgenerator 14 %, Vorlauf 10 %, LSM 4 %.
- Der Turbulenzgenerator lässt sich über `dt_stg_call` billiger machen (Doku `stg_par.yml`). Das ist noch nicht getestet.

<a id="11-offen"></a>

## 11. Historische Versuche und damalige offene Punkte

Dieser Abschnitt bewahrt die datierten Untersuchungen und damaligen
Arbeitsaufträge. Heutige Rechenarten, Ausgaben und Vorgaben stehen oben,
in Abschnitt 13 und im [Arbeitsstand](../../STATE.md). Die damaligen offenen
Punkte sind nach diesem heutigen Stand einzuordnen.

- **Vergleich mit dem reinen Oberflächenmodus (beschlossen 11.11.2026, nächste Sitzung):** Fall `kc_ofl_v1`.
  - Derselbe statische Treiber wie `kc_tag_v1`, derselbe Tag (20. Juli) und Ort, Clear-Sky mit RTM.
  - Spinup-Sinus mit gleichem Mittel und gleicher Amplitude (28 ± 7 °C), fester Wind 2 m/s.
  - Der Vorlauf endet um 13 Uhr Ortszeit, Ausgabe auch während des Vorlaufs.
  - Vergleich im Kern mit `kc_tag_v1` zwischen 12 und 13 Uhr: Oberflächentemperaturen sowie T_mrt und UTCI.
  - Er zeigt die Wirkung der aufgelösten Atmosphäre gegenüber vorgegebener Luft.
  - Geprüft (11.11.2026, Quelltext PALM 25.10.1): BIO rechnet im Vorlauf nicht.
    `bio_calculate_thermal_index_maps` wird nur in `time_integration.f90` (Zeile 1334 und 1537)
    aufgerufen, nicht in `time_integration_spinup.f90`; die BIO-Variablen stehen zwar in der
    Ausgabe von `kc_ofl_v1`, sind aber nicht berechnet. Verglichen werden deshalb nur
    Oberflächengrößen (tsurf, rad_net, shf, qsws) und Θ in der untersten Höhe
    (`validation/palm/les_tag/vergleich_oberflaeche.py`).
  - T_mrt im Oberflächenmodus (ab 11.11.2026, Quelltext PALM 25.10.1): `time_integration_spinup.f90`
    ruft `radiation_interaction` auf (Zeile 386), dort wird T_mrt der MRT-Boxen berechnet;
    `data_output_3d` wird im Vorlauf ebenfalls aufgerufen (Zeile 504). Der Oberflächenmodus gibt
    deshalb `rtm_mrt` (3D) mit `mrt_nlevels = 1` und `mrt_minlevel = INT(1,099 m / dz)` aus, wie
    `bio_init` die Ebene ohne Nutzervorgabe setzt. Noch nicht gegen BIO-T_mrt einer LES verglichen.
  - Ergebnis 13 Uhr Ortszeit, Kern 100 × 100 m, Momentanwerte (11.11.2026,
    `vergleich_kc_ofl_v1_kc_tag_v1.json`), LES minus Oberflächenmodus:

    | Größe | Oberflächenmodus | LES | Mittel LES − ofl | mittl. abs. Abw. | P95 |
    |---|---|---|---|---|---|
    | T_surf | 315,17 K | 318,65 K | +3,49 K | 3,89 K | 10,11 K |
    | fühlbarer Wärmestrom | 133,1 W/m² | 126,8 W/m² | −6,3 | 45,8 | 153,1 |
    | latenter Wärmestrom | 184,8 W/m² | 158,9 W/m² | −25,9 | 25,9 | 76,2 |
    | Strahlungsbilanz | 424,8 W/m² | 409,5 W/m² | −15,4 | 18,6 | 65,4 |
    | Θ unterste Ausgabehöhe | 306,85 K | 306,11 K | −0,75 | 1,13 | 2,03 |

    BIO im Vorlauf: 0 gültige Zellen (bestätigt die Quelltextprüfung). Die Oberflächen sind in der LES
    wärmer, obwohl die bodennahe Luft kühler ist, und verdunsten weniger. Das passt zu schwächerem
    Austausch: Im Vorlauf weht der feste Wind überall, in der LES im Hof im Mittel 0,89 m/s in 1,5 m.
    Die niedrigere Strahlungsbilanz der LES ist mit der höheren Ausstrahlung der wärmeren Flächen
    verträglich (Abschätzung 4εσT³·ΔT ≈ 24 W/m² bei ε = 0,95, T = 317 K, ΔT = 3,5 K; der Rest
    gleicht sich vermutlich über die stärkere Gegenstrahlung warmer Nachbarflächen aus, ungeprüft). Getrennt sind diese Ursachen nicht: Lufttemperatur (Sinus gegen linear),
    Windfeld und eine Stunde LES nach dem Vorlauf wirken gemeinsam.
  - Rauschen zwischen zwei LES-Läufen derselben Szene (`kc_tag_v1_ow` gegen `kc_tag_v1`, 13 Uhr,
    Momentanwerte; einziger Unterschied `winddamp`, das im Hof nicht nachweisbar wirkt, 11.11.2026):

    | Größe | Mittel LES − LES | mittl. abs. Abw. | P95 | zum Vergleich ofl gegen LES: Mittel / mittl. abs. Abw. |
    |---|---|---|---|---|
    | T_surf | −0,04 K | 0,52 K | 1,79 K | +3,49 / 3,89 K |
    | fühlbarer Wärmestrom | −3,3 W/m² | 22,7 | 102,1 | −6,3 / 45,8 |
    | latenter Wärmestrom | +0,5 W/m² | 4,6 | 20,4 | −25,9 / 25,9 |
    | Strahlungsbilanz | +0,4 W/m² | 3,8 | 12,3 | −15,4 / 18,6 |
    | Θ unterste Ausgabehöhe | +0,03 K | 0,45 K | 1,42 K | −0,75 / 1,13 K |

    Die Unterschiede zwischen Oberflächenmodus und LES bei Oberflächentemperatur, Verdunstung,
    Strahlungsbilanz und bodennaher Lufttemperatur liegen deutlich über diesem Rauschen. Beim
    fühlbaren Wärmestrom nicht: Der Mittelwertunterschied ist von der Schwankung nicht zu trennen,
    und die Hälfte der zellweisen Abweichung ist schon zwischen zwei LES-Läufen vorhanden.
    Momentanwerte einzelner Zellen sind beim fühlbaren Wärmestrom nicht interpretierbar.
    Diese Abschätzung ist vorläufig und wird nicht als Schwelle verwendet: nur zwei Läufe, eine
    Stunde nach LES-Start (Strömung noch nicht eingeschwungen), ein Zeitpunkt in der Mittagshitze.
    Belastbare Schwellen für den Ist/Plan-Vergleich brauchen eigene Sensitivitätsläufe (mehrere
    Realisierungen, längeres Fenster, mehrere Tageszeiten); offen.
  - Einordnung: Beide Läufe liefern Werte im erwartbaren Bereich ihrer Annahmen. Der Unterschied ist
    eine Empfindlichkeit gegenüber der Darstellung des Austauschs (im Vorlauf vorgegebener, überall
    gleicher Wind ohne aufgelöste Turbulenz und ohne Abschattung durch Gebäude; in der LES aufgelöste
    Strömung), keine Fehlerangabe für den Oberflächenmodus. Welche Darstellung näher an der
    Wirklichkeit liegt, entscheidet erst ein Messvergleich.
  - Lufttemperatur im Vorlauf (`time_integration_spinup.f90`, Zeile 270 ff.): nur in den Zellen
    über Oberflächen, `spinup_pt_mean + spinup_pt_amplitude · cos(Zenitwinkel)`, um 1 h verzögert.
    Mit 28 ± 7 °C am 20. Juli bei 51° N ergab das in Fällen vor dem 21.12.2026 etwa 26 bis 34 °C statt
    21 bis 35 °C (Rechnung: cos Z zwischen −0,32 und 0,86), und eine Messreihe nahm die Kennwerte des
    Lauftags statt der 24 h davor (Liebig v0_2_0_1: im Mittel +3,04 K, größte Abweichung +9,19 K um 06:00 MESZ
    am 09.07.; Werkzeugwerte der alten Belegung in der Tabelle unten).
  - Seit dem 21.12.2026 (DECISIONS, S0-4; `antrieb.py`, `vorlauf_luft`): Die Kennwerte stammen aus den
    Stunden Rechenbeginn − N h bis Rechenbeginn (`origin_date_time`), beide Enden eingeschlossen,
    N = max(24 h, Vorlaufdauer), bei 24 h also 25 Werte (Messreihe deren Stunden, Idealtag der lineare Tagesgang),
    in Θ mit dem Bodendruck des Falls. cos(Zenit) wie PALM `solar_angle` (Deklinationskonstanten aus
    `radiation_model_mod.f90`, Z. 2490–2492, Lage aus der Namelist, Zeit simulated_time − spinup_time
    − 3600 s). Verfahren je Fall (`vorlauf_verfahren`): „extreme“ (Vorgabe) trifft Tmin und Tmax des
    Fensters genau; „wettergang“ gleicht die Stundenwerte nach kleinsten Quadraten an. Fallangaben und
    Laufmappe nennen Verfahren, erreichte Extreme, mittlere und größte Abweichung mit Ortszeit. PALMs
    Form legt das Maximum etwa 1 h nach dem Sonnenhöchststand; Liebig 09./10.07.2015 mit „extreme“ und
    25 Werten bis zum eingefrorenen Beginn (10.07. 07:00 UTC): mittlere Abweichung −0,17 K, größte −4,4 K
    um 20 Uhr MESZ.
  - Vorgabe des Verfahrens nach Antriebsart (Projektleiter 21.12.2026): ohne eigene Wahl im Rezept
    Messreihe „wettergang“, Idealtag „extreme“ (`fallrezept.VORLAUF_VORGABE`); die Fallangaben nennen
    die Herkunft (`verfahren_herkunft`). Begründung: Ein Idealtag ist periodisch, jeder Morgen gleich,
    „extreme“ trifft Tmin und Tmax. Eine mehrtägige Messreihe hat wechselnde Tiefstwerte; eine Kurve
    kann nur ein Minimum abbilden, „wettergang“ minimiert die Quadratsumme über alle Stundenwerte.
  - Was PALM im Vorlauf mit der Luft macht (PALM 25.10.1, `time_integration_spinup.f90`): Vor dem
    Vorlauf werden pt, u und v gesichert (Z. 197–208); die Zellen über Land- und Stadtoberflächen
    bekommen einen Wind aus `u_init`/`v_init` mit mindestens 0,1 m/s (Z. 210–233). In jedem Zeitschritt
    setzt PALM in diesen Zellen pt = `spinup_pt_mean` + `spinup_pt_amplitude` · cos(Zenit) mit der Zeit
    simulated_time − spinup_time − 1 h (Z. 269–298), die Lufttemperatur folgt der Einstrahlung also
    1 h verspätet; die übrige Atmosphäre wird nicht gerechnet, nur Oberflächen-, Wand- und Bodenmodell
    mit Strahlung (Z. 318–366, 373 ff.). Am Vorlaufende schreibt PALM pt, pt_p, u und v auf den
    gesicherten Anfangszustand zurück (Z. 556–559). Weiter wirken nur die im Vorlauf gerechneten
    Oberflächen-, Wand- und Bodentemperaturen. Die PALM-Namelist-Doku sagt dasselbe:
    „the near-surface temperatures are reset after the spinup to their initial values“ (`spinup_time`),
    und die Amplitude „does not match the true temperature amplitude during spinup“, weil die
    Einstrahlung von Tag und Lage abhängt (`spinup_pt_amplitude`; `docs/content/data/namelists/
    initialization_parameters.yml`, Z. 2368–2401, Quellstand d0c15822).
  - Nachrechnung mit `scripts/vorlauf_luft_vergleich.py` (22.12.2026, Stand a41e665 mit den Änderungen
    der Nachbesserungen 2 und 3), Vorlaufende 10.07.2015 00:00 MESZ (neuer LES-Beginn), 25 Stundenwerte 08.07. 22:00 bis
    09.07. 22:00 UTC, Liebig-Lage 50,80501° N, 8,76354° O. Abweichung Modell − Stundenwert in K:

    | Antrieb | Belegung | mean/amp (K) | Mittel | Vorlaufende | letzte 6 h | größte (Ortszeit) |
    | --- | --- | --- | --- | --- | --- | --- |
    | Messreihe `kc_liebig_ist_v0_2_0_1` | extreme | 293,65/13,72 | −0,84 | −5,73 | −5,24 | −5,73 (10.07. 00:00) |
    | | wettergang | 295,12/11,48 | 0,00 | −3,87 | −4,11 | +5,26 (09.07. 07:00) |
    | | alt (Lauftag) | 299,27/7,42 | +3,04 | +1,00 | −0,55 | +9,19 (09.07. 06:00) |
    | Idealtag `heisser_tag` (21/35 °C) | extreme | 297,61/11,99 | −0,17 | −4,05 | −2,86 | −4,05 (10.07. 00:00) |
    | | wettergang | 298,86/8,09 | 0,00 | −2,12 | −2,19 | +3,40 (09.07. 05:00) |
    | | alt | 301,15/7,00 | +1,99 | +0,37 | −0,05 | +5,87 (09.07. 05:00) |

    Die Tabelle zeigt, wie weit die vorgegebene Vorlauf-Luft von den Stundenwerten abweicht, **nicht**
    den Fehler der Oberflächentemperaturen am LES-Beginn; der ist nicht bestimmt. Druck für Exner:
    wie im Fallbau, Messreihe Mittel über Vorlauf und Rechenfenster (08.07. 22:00 bis 10.07. 20:00 UTC,
    995,85 hPa), Idealtag 1000 hPa. Die alte Belegung ist die der
    Fälle vor S0 ((Tmin + Tmax)/2 + 273,15 K, (Tmax − Tmin)/2 des Lauftags); für Liebig gibt das die
    Werte der eingefrorenen Namelist (299,27/7,42 K).
  - Vorlaufdauer (DECISIONS, S0-8): Vorgabe 24 h in allen Rechenarten, auch RANS (vorher 6 h), einstellbar
    über `surface_spinup_h`. Nach [maronga2020](../literatur/literatur.md#maronga2020), Abschnitt 4.7, konvergiert der
    Tagesgang der obersten Materialschicht nach 24 h; tiefere Bodenschichten stellt kein Vorlauf ein (S0-5).
  - Bekannter Unterschied: Im Oberflächenmodus ist die Lufttemperatur ein Sinus, im LES-Treiber linear. Ein linearer Verlauf im Oberflächenmodus braucht den zurückgestellten PALM-Eingriff „Wetterantrieb im Oberflächenmodus“.

- **Beginn ersetzt am 22.12.2026 (Projektleiter, DECISIONS S0-9):** Die LES beginnt um 00:00 Ortszeit des
  Lauftags, das Ende bleibt Sonnenuntergang (1,5°, aufgerundet); der Vorlauf liegt 24 h davor (Vortag
  00–00 Uhr). Liebig 10.07.2015: 0–22 Uhr MESZ, 22 h. RANS ebenso. Der Oberflächenmodus ist reiner Vorlauf von
  24 h bis Sonnenuntergang und verwendet keinen Fensterbeginn; ohne Rezept bleibt `fall_bauen.py` bei 8–18 Uhr.
  Begründung: Nach [belda2021](../literatur/literatur.md#belda2021) (Abschnitt 3, S. 4449) liegt die Abweichung
  durch den vereinfachten Vorlauf in den ersten Stunden nach Ende des Vorlaufs und klingt danach ab; die
  Unterschiede zwischen den verglichenen Läufen setzen überwiegend erst nach Sonnenaufgang ein. Ein Start um
  00:00 lässt diesen Anfangseffekt bis Sonnenaufgang abklingen.
- **Ersetzt am 21.12.2026 (DECISIONS S0-9; Beginn seit 22.12. ersetzt, siehe oben):** LES-Fenster von Sonnenaufgang bis Sonnenuntergang,
  Schwelle 1,5° Sonnenhöhe an beiden Enden, angelehnt an PALMs Untergrenze für den
  Zenitkosinus `min_stable_coszen = 0.0262` (`radiation_model_mod.f90`, Z. 451).
  Beginn auf die volle Stunde
  abgerundet, Ende aufgerundet (`antrieb.py`, `les_fenster`). Begründung Ende: Werte für den Aufenthalt auf der
  Straße bis Sonnenuntergang. Liebig 10.07.2015 und Steinmühle 26.06.2026: 5–22 Uhr MESZ,
  17 h statt 9 h; Köln 20. Juli 5–22 Uhr. Die Vorgabe 30° war eine Sparvorgabe.
- Festgelegt (11.11.2026, durch S0-9 ersetzt): LES-Fenster = Zeitraum mit Sonnenhöhe über 30°; Vorrang haben Laufzeit
  und der relative Vergleich der Szenarien, nicht die absolute Güte. Berechnet mit der Sonnenformel
  von PALM (`radiation_model_mod.f90`, Zeile 2490 ff. und 7983 ff., ohne Zeitgleichung) in
  `core/klimacheck_core/antrieb.py` (`sonnenhoehe`, `les_fenster`), auf volle Stunden gerundet,
  weil der PALM-meteo-Antrieb stündlich ist. Köln (50,94° N, 6,96° O), 20. Juli: 09:04–18:01 MESZ,
  also 9–18 Uhr. `fall_bauen.py --sonne-ab 30`; Weboberfläche: Vorgabe. Tests weiter auf der
  Legacy-Szene. Ohne `winddamp` als Vorgabe (kein nachweisbarer Einfluss, siehe unten).
- Erledigt: Lauf ohne `winddamp` (`kc_tag_v1_ow` gegen `kc_tag_v1`, 12–13 Uhr, 11.11.2026). Im Kern
  mittlere absolute Abweichung Θ 0,082 K (P95 0,195), Wind 0,065 m/s (P95 0,197), T_mrt 0,10 K
  (P95 0,30), UTCI 0,63 K (P95 1,68); Kernmittel fast gleich (Θ 305,414/305,403 K, Wind 0,892/0,892 m/s,
  UTCI 39,78/39,75 °C). Alle unter den Schwellen aus 6.3. Die Abweichungen liegen in der Größe des
  Puffervergleichs, also auf dem Niveau der turbulenten Schwankung der Momentanwerte; ein Einfluss
  von `winddamp` auf den Hof ist nicht nachweisbar. Die Laufzeit (3858 s gegen 2113 s bei gleicher
  Zeitschrittzahl) ist wegen gleichzeitiger Last auf hal2 nicht aussagekräftig.
- Erledigt: Vergleichslauf Stufe 1 gegen Stufe 2 (6.3). Offen: Laufzeit des vollen Tages, zeitlich gemittelte Ausgabe von T_mrt und UTCI. BIO bietet sie an: `bio_mrt*_xy_av` und `bio_utci*_xy_av` (`biometeorology_mod.f90`, Zeile 655 ff.). UTCI wird dabei aus gemittelten Eingangsgrößen berechnet, nicht als Mittel der Momentanwerte. Ab sofort schreibt `fall_bauen.py` beide aus.
- RANS war in der damaligen Methodenwahl ausgeschlossen. PALM rechnet RANS mit expliziter Diffusion, der Zeitschritt ist begrenzt durch 0,125 · min(dx², dz²) / max(K_h, 2 K_m) (`src/timestep.f90`, Zeile 279 ff.). Damals gemessen bei 1 m: 0,034 s (RANS `tke-l`) gegen 0,24–0,29 s (LES). Heute ist RANS ein gesonderter experimenteller [Rechenweg](experten-referenzfaelle.md#experimenteller-rans-rechenweg).
- Schwelle für die Konvergenz der Puffer.
- Sonnensegel waren als Maßnahme vorgesehen; seit der Entscheidung vom
  15.11.2026 werden sie nicht als eigene Maßnahme angeboten
  ([DECISIONS](../../DECISIONS.md), [Studien](../studien.md)). Die Festlegung
  vom 31.12.2026 erweitert dies um ein undurchlässiges
  [Schattendach](schattendach.md) mit freiem Luftraum darunter;
  durchlässige Tücher und eine elektrische PV-Bilanz bleiben außerhalb des Umfangs.
- Der Import der Helios-Standortdaten über `core/klimacheck_core/palm_treiber.py`
  und `domain.mit_puffer` war hier als damaliger Arbeitsauftrag vermerkt.
  Der heutige Paket-/Fallbau ist oben beschrieben; der alte Eintrag ist kein
  neuer Importauftrag oder Nachweis eines bestimmten heutigen Datenbestands.

## 12. Stand der Quellenprüfung

Vollständig geprüft sind unter anderem [Hellsten et al. 2021](../literatur/literatur.md#hellsten2021), [Kadasch et al. 2021](../literatur/literatur.md#kadasch2021), [Zheng et al. 2021](../literatur/literatur.md#zheng2021les), [Grylls et al. 2020](../literatur/literatur.md#grylls2020), [Tominaga et al. 2008](../literatur/literatur.md#tominaga2008aij), [Batchvarova und Gryning 1991](../literatur/literatur.md#batchvarova1991) und [Khan et al. 2025](../literatur/literatur.md#khan2025wes).

## 13. Vorgaben nach S0 und ihre Grundlage

| Vorgabe | Wert | Grundlage | Art |
|---|---|---|---|
| Θ aus T mit Druck | Θ = T·(1000 hPa/p)^(287/1005) | PALM `exner_function` (DECISIONS S0-1) | PALM-Quelltext |
| Bodendruck je Fall | Idealtag 1000 hPa; Messreihe Mittel über Vorlauf und Rechenfenster | DECISIONS S0-2 | Festlegung Projektleiter |
| UTCI-Lufttemperatur | T = Θ·Exner(p(z)) − 273,15 | PALM (DECISIONS S0-3); Polynom [broede2012](../literatur/literatur.md#broede2012) S. 489, 491 | PALM-Quelltext / Literatur |
| Vorlauf-Luft | pt = Mittel + Amplitude · cos(Zenit), 1 h Verzug; Verfahren nach Antriebsart (Messreihe „wettergang“, Idealtag „extreme“) | PALM `time_integration_spinup.f90:269–298`; [maronga2020](../literatur/literatur.md#maronga2020) Gl. 93; Verfahren DECISIONS S0-4 | PALM-Quelltext / Literatur / Festlegung Projektleiter |
| Vorlaufdauer | 24 h | [maronga2020](../literatur/literatur.md#maronga2020) Abschn. 4.7 (ad hoc ≥ 24 h); [belda2021](../literatur/literatur.md#belda2021) 48 h, [resler2021](../literatur/literatur.md#resler2021) 2 d, [kadasch2021](../literatur/literatur.md#kadasch2021) 2 d, jeweils ohne Herleitung; 24 h als Minimum wegen Rechenzeit (DECISIONS S0-8); Gegenposition: [glocke2025](../literatur/literatur.md#glocke2025) Abschn. 2.4, S. 59, zwei Jahre Bodenvorlauf, „to allow deeper soil layers to adapt“ | Literatur / Festlegung Projektleiter |
| LES- und RANS-Beginn | 00:00 Ortszeit | [belda2021](../literatur/literatur.md#belda2021) S. 4449; [kadasch2021](../literatur/literatur.md#kadasch2021) 3D-Start 00:00 UTC; [woo2025atmosphere](../literatur/literatur.md#woo2025atmosphere) Auswertung nach 15 bzw. 23 h; DECISIONS 22.12. | Literatur / Festlegung Projektleiter |
| LES-Ende | Sonnenuntergang, 1,5° | PALM `min_stable_coszen`, `radiation_model_mod.f90:451`; Aufenthalt bis Sonnenuntergang (DECISIONS S0-9) | PALM-Quelltext / Festlegung Projektleiter |
| Sonnenstunden | DNI > 120 W/m², ab 3° Sonnenhöhe | [wmo_no8_2024](../literatur/literatur.md#wmo_no8_2024) Kap. 8.1.1, Gl. 8.3, 8.3(b), Annex 8.B | Literatur |
| Mischungsschicht | z_i nach dem Verfahren nach Holzworth | [holzworth1964](../literatur/literatur.md#holzworth1964) S. 236 | Literatur |
| Bodentemperatur mit Jahresreihe | T(z, t) = Tm + A·e^(−z/d)·cos(ω(t − t_max) − z/d), ω = 2π/365 d, d = √(2κ/ω), κ = λ/C; Tm, A, t_max aus der ersten Harmonischen (Kleinste-Quadrate-Fit über die Tagespositionen, Periode 365 d) der Tagesmittel der Lufttemperatur; Jahresreihe nach der Bodenquelle des Falls, 12 Kalendermonate bis zum Monat des Vorlaufbeginns: `hostrada` tas der Zelle, `try` Gesamtreihe des TRY-Laufs oder TRY2015 Jahr der Zelle, `messung` ganz gemessene Monate, übrige aus HOSTRADA derselben Zelle (gekennzeichnet); Bodenquelle Pflicht (Vorauswahl nach Präferenz nur im Formular); t = Vorlaufbeginn; Bodenoberfläche = Jahreswelle der Luft ohne Versatz (Vereinfachung); Temperatur in K | λ, C, Schichten und Rand nach PALM `land_surface_model_mod.f90:3788–3797`, `soil_pars` :498–505, :1474–1484; Bodentyp mit größtem Flächenanteil im Static-Treiber; Jahresgang bis 1,80 m Tiefe [jarrah2022](../literatur/literatur.md#jarrah2022); DECISIONS S0-5, Datenbezug (7) | PALM-Quelltext / Literatur / Festlegung Projektleiter |
| Bodentemperatur ohne Jahresreihe (Handwert) | Pflicht-Handwert der tiefsten Temperatur T_tief mit Pflicht-Begründung; T(z) = T_tief + (T_oben − T_tief)·exp(−z/d), T_oben = Mittel der ersten 24 Stundenwerte der Lufttemperatur im Anpassungsfenster, d wie oben; Vorschläge im Formular: Potsdam-Monatsmittel 2 m des Monats des Vorlaufbeginns und 2-m-Werte nach Oberflächenart | [heissler2021](../literatur/literatur.md#heissler2021), Tab. B-9, S. 193 (`core/klimacheck_core/boden_potsdam_heissler2021.json`); [glocke2025](../literatur/literatur.md#glocke2025) Tab. 3, S. 60 (`core/klimacheck_core/boden_glocke2025.json`); DECISIONS Datenbezug (7) | Festlegung Projektleiter / Literatur (Vorschläge) |
| Bodentemperatur beim Idealtag | Monatsmittel des Vorlaufbeginns in 2 m Tiefe, Potsdam, für alle Schichten und den Rand, standortfremde Ersatzparametrisierung; keine Bodenquelle wählbar | [heissler2021](../literatur/literatur.md#heissler2021), Tab. B-9, S. 193; DECISIONS S0-5, Datenbezug (7) | Literatur / Festlegung Projektleiter |
| Antrieb aus HOSTRADA | Augenblickswerte zur vollen UTC-Stunde; Globalstrahlung um die volle Stunde = Mittel aus rsds(t) und rsds(t + 1 h); Wind in 10 m und Temperatur/Feuchte in 2 m laut Datensatzbeschreibung; Diffus über den Direktanteil der TRY derselben Zelle je N × Sonnenhöhe (< 10°, 10–30°, ≥ 30°); Gegenstrahlung nach Dilley/Unsworth | [dwd_hostrada2024](../literatur/literatur.md#dwd_hostrada2024); [bbsr2017try](../literatur/literatur.md#bbsr2017try) Kap. 4.6.2; [flerchinger2009](../literatur/literatur.md#flerchinger2009) Tab. 1, 2; DECISIONS Datenbezug (4, 5); [Antriebswege 8](antrieb-wege.md#8-hostrada-aus-dem-lokalen-spiegel) | Literatur / Festlegung Projektleiter |
| Windmesshöhe | Bezugshöhe des Log-Profils = Messhöhe der Reihe (Protokoll `messhoehen_m.wind`, sonst 10 m); 10-m-Wind aus dem Profil | DECISIONS Datenbezug (6), S0-6 | Festlegung Projektleiter |
| Tiefer Rand | Oberflächenmodus und RANS: Welle bei 3,86 m (`deep_soil_temperature`); LES: gleich der untersten Schicht, `deep_soil_temperature_c` wirkt nicht | PALM `land_surface_model_mod.f90:1484`, :3290–3296, :3589 | PALM-Quelltext |
| Bodenfeuchte | 0,25 m³/m³, Experteneinstellung `soil_moisture`; geht auch in κ ein | DECISIONS 15.11., S0-5 | Festlegung Projektleiter |
| Wind im Oberflächenmodus und RANS | logarithmisches Profil wie im LES-Treiber (0 unter z0, log bis 200 m, darüber konstant) über `u_profile`, `v_profile`, `uv_heights`; PALM-Warnung PAC0060 | PALM `check_parameters.f90:654–703`; DECISIONS S0-6 | PALM-Quelltext / Festlegung Projektleiter |
| Einschwingzeit | zwei Wirbelumläufe τ (S0-10) | [kadasch2021](../literatur/literatur.md#kadasch2021), [woo2026james](../literatur/literatur.md#woo2026james), [nazarian2025urbantales](../literatur/literatur.md#nazarian2025urbantales), [nelson2017pof](../literatur/literatur.md#nelson2017pof), [woo2025atmosphere](../literatur/literatur.md#woo2025atmosphere) (Abschnitt 14) | Literatur / Festlegung Projektleiter |
| Rauschen | Ensemble-Rezeptserie | DECISIONS 22.12.; Ensemblegröße [keskinen2025](../literatur/literatur.md#keskinen2025); Umsetzung im [Arbeitsstand](../../STATE.md) | Festlegung Projektleiter / Literatur |

Weitere Quellen zu Vorlauf und Startzeit aus der Recherche vom 21.12.2026 werden nach ihrer Prüfung am
Original ergänzt.

## 14. Vorlauf, LES-Beginn und Einschwingen: Literaturstand (geprüft 22.12.2026)

**a) Oberflächenvorlauf.**
- [maronga2020](../literatur/literatur.md#maronga2020), Abschn. 4.7, S. 1353–1354: Der Tagesgang der obersten
  Materialschicht konvergiert nach 24 h, in 0,8 m Tiefe sind die Schwankungen vernachlässigbar; die Empfehlung
  von mindestens 24 h ist ausdrücklich ad hoc.
- [belda2021](../literatur/literatur.md#belda2021), Abschn. 2.2.1: 48 h ohne Herleitung.
- [resler2021](../literatur/literatur.md#resler2021), Abschn. 3.1, S. 4806: 2 d ohne Herleitung; Abschn. 5.1.7,
  S. 4823: Straßenschlucht-Test mit Start 03:00 nach 24 h.
- [kadasch2021](../literatur/literatur.md#kadasch2021), S. 5449–5450: 2 d Oberflächenvorlauf, 3D-Start 00:00 UTC.
- [resler2024](../literatur/literatur.md#resler2024), Abschn. 2.4, S. 7519: Oberflächenvorlauf ohne Dynamik,
  danach 6 h Initialisierung mit vollem Modell; beide nicht ausgewertet, Dauer nicht begründet.
- [glocke2025](../literatur/literatur.md#glocke2025), Abschn. 2.4, S. 59: Die Anfangstemperaturen des Bodens
  kommen aus einem zweijährigen parametrisierten Bodenvorlauf ohne interaktive Atmosphäre; der lange Vorlauf
  ist gewählt, „to allow deeper soil layers to adapt“. In den eigentlichen Läufen dauert der Bodenvorlauf 3 d.

**b) LES-Beginn.**
- [belda2021](../literatur/literatur.md#belda2021), S. 4449: Die Abweichung durch den vereinfachten Vorlauf liegt
  in den ersten Stunden nach Ende des Vorlaufs und klingt danach ab; die Unterschiede zwischen den verglichenen
  Läufen setzen überwiegend erst nach Sonnenaufgang ein.
- [woo2025atmosphere](../literatur/literatur.md#woo2025atmosphere), Abschn. 2.3: 24-h-Lauf von 15 LST bis 15 LST
  ohne Oberflächenvorlauf, weil die Oberflächentemperaturen gemessen vorgegeben sind; Auswertungen um 06 LST
  (nach 15 h) und 14 LST (nach 23 h). S. 7: Für urbane LES mit Einströmturbulenz ist kein absolutes
  Konvergenzkriterium etabliert.

**c) Einschwingen und Kriterien.**
- [kadasch2021](../literatur/literatur.md#kadasch2021), Abschn. 4.3, S. 5455–5456: Die Strömung ist nach etwa zwei
  Wirbelumläufen voll entwickelt. Einströmstrecke d ≈ 2,0 u_h z_i/w* um 10 und 13 UTC; für das Kriterium ±10 %
  der TKE 10–15 km um 13 UTC und 20–30 km um 10 UTC; um 16 UTC kein Gleichgewicht.
- [woo2026james](../literatur/literatur.md#woo2026james), Abschn. 2.1: Quasi-Gleichgewicht des Vorläufers über die
  vertikal integrierte Gesamt-TKE bis z_i (Kim 2001), 5400 s instabil, 75 600 s neutral und stabil; Hauptlauf
  10 800 s, ausgewertet die letzte Stunde. Abschn. 3.3: Einströmstrecke als Abstand, ab dem die TKE in 0,5 z_i im
  Band ±10 % des Gleichgewichts bleibt; bei U_g = 10 m/s instabil SPM 7,0 km, STG 12,32 km, CPM 13,32 km,
  NOT 21,36 km; neutral CPM 17,74 km, SPM 25,02 km, STG 32,58 km, NOT ohne Konvergenz in 51,2 km; stabil
  SPM 4,16 km, STG 5,79 km, CPM 7,29 km, NOT ohne Gleichgewicht in 12 km.
- [nazarian2025urbantales](../literatur/literatur.md#nazarian2025urbantales), Abschn. 2a und 3: 4 h Einschwingen
  (etwa 140 Wirbelumläufe H/u_τ), geprüft am Abflachen der volumengemittelten kinetischen Energie; neutral,
  periodische Ränder, keine Einströmstrecke.
- [nelson2017pof](../literatur/literatur.md#nelson2017pof), Abschn. II.B: Kriterium 2|P − ε|/(|P| + |ε|) ≤ 0,02,
  gemittelt über eine Wirbelumlaufdauer H/u*; Abschn. III–IV: 10 Umläufe statt über 65 mit konstantem
  Druckgradienten; Kanalströmung, periodisch.

**d) Übertragbarkeit.** Die Kriterien in c) stammen aus stationären oder periodischen Rechnungen (woo2026james,
nazarian2025urbantales, nelson2017pof) bzw. aus einem Fall mit Offline-Nesting (kadasch2021); für urbane LES mit
Einströmturbulenz nennt woo2025atmosphere kein absolutes Kriterium.
