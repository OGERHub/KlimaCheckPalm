# Bausteine der Ausbauliste → belegte Verfahren → Lücken

Stand: 10.11.2026, Fassung 1. Grundlage: Ausbauliste Physik (Doc, Rev. 42),
Modellverzeichnis (`mikroklimamodelle.md`), Bibliothek (`literatur.bib`).
Jede Zuordnung ist an der genannten Quelle geprüft; **n. v.** = nicht
verifiziert. Modelle mit anderem Ansatz (z. B. microclimc als Punktmodell
für Vegetationsbestände) sind ausdrücklich mitgeführt, wenn sie für einen
Baustein Verfahren oder Literatur liefern.

**Status:** ✔ Verfahren und Primärquelle belegt, Prüfdaten öffentlich ·
◐ Verfahren belegt, aber Werte/Prüfdaten offen oder Modelle uneinig ·
✘ Lücke: kein belegtes einfaches Verfahren oder keine öffentlichen Prüfdaten.

## A Antrieb und Sonne

| Nr | Verfahren | Primärquelle | Modelle/Werkzeuge (belegt) | Prüfdaten | Status |
|---|---|---|---|---|---|
| A1 | NOAA/Meeus | meeus1998, noaa_solcalc | – (Standard) | analytisch | ✔ |
| A2 | Stündliche Wetterdatei (EPW, TRY); Clear-Sky-Fallback | hottel1976, liu1960; TRY-Basis dwd_try_basis, kraehenmann2016; neu: HOSTRADA (dwd_hostrada2024) als Grundlage aktueller TRY | UMEP-dev/solweig liest EPW; SOLWEIG-GPU liest ERA5/WRF | TRY, HOSTRADA öffentlich | ◐ TRY-Handbuch-Titel offen; EPW-Formatdoku n. v. |
| A3 | Erbs; Perez optional | erbs1982, perez1990 | SOLWEIG: Perez-Himmel als Option (UMEP-dev/solweig) | Cabauw (knmi_cesar_radiation) | ✔ |
| A4 | Gemessene Gegenstrahlung, sonst Parametrisierung | brutsaert1975, prata1996, crawford1999; Vergleich flerchinger2009 | City-LES, PALM-RTM rechnen Strahlung selbst; welche Formel SOLWEIG nutzt: n. v. | Cabauw; Lindenberg n. v. | ◐ Kein Konsens: beste klare Formeln Dilley, Prata, Ångström; Crawford-Wolkenkorrektur braucht Sonnenstrahlung → nachts offen |
| A5 | Log-Profil mit z0, d | macdonald1998; urban z0 kanda2007 | TEB (Widerstände überarbeitet in masson2002; Mascart **n. v.**) | Urban-PLUMBER (Wind) | ◐ z0 für Schulhöfe nur morphometrisch |
| A6 | Feuchte aus Datei | – | – | – | ✔ |
| A7 | Vortag verwerfen; Tiefentemperatur aus Monatsmittel | lipson2022 (10 Jahre Spin-up als Praxis) | Urban-PLUMBER-Protokoll | – | ◐ Spin-up-Länge für Tagesläufe nicht belegt |

## G Geometrie

| Nr | Verfahren | Primärquelle | Modelle (belegt) | Prüfdaten | Status |
|---|---|---|---|---|---|
| G1 | Variables Raster, CRS | – | PALM static driver, VoxCity (fujiwara2026) | – | ✔ |
| G2 | Rasterprismen | – | SOLWEIG 2.5D (lindberg2008), TUF-3D 3D-Raster (krayenhoff2007), PALM/uDALES Voxel (owens2024) | – | ✔ |
| G3 | Gelände je Zelle | – | SOLWEIG (DSM+DEM) | analytisch | ✔ |
| G4 | Randzone | – | SOLWEIG-GPU: 100 px Überlappung für Schattenübertrag | – | ◐ Breitenregel nicht belegt |
| G5 | Voxel-DDA | amanatides1987 | uDALES v2 nennt Voxel-Fehlerbild (owens2024) | Testfall analytisch | ✔ |

## K Kurzwelle · L Langwelle

| Nr | Verfahren | Primärquelle | Modelle (belegt) | Prüfdaten | Status |
|---|---|---|---|---|---|
| K1 | Strahl zur Sonne, Kronen Beer-Lambert | lindberg2011; campbell1998 | SOLWEIG, PALM-RTM (kurc2021), City-LES | Göteborg: Daten n. v. öffentlich | ◐ |
| K2 | Isotrop, Perez optional | perez1990 | SOLWEIG (anisotrop als Option) | – | ✔ |
| K3 | Lambert-Radiosity | – | PALM-USM Mehrfachreflexion (resler2017), City-LES Radiosity (kusaka2024), urbanMicroclimateFoam Sichtfaktoren (kubilay2018), uDALES (suter2022) | Energieabschluss | ✔ |
| K4 | Glas, diffus | – | n. v. | – | ◐ |
| K5/K6 | Boden aus 3D-Radiosity | – | wie K3 | Landsat (eros2020landsat89) | ✔ |
| L1 | 3D-Langwelle | – | wie K3 | isothermer Hohlraum | ✔ |
| L3 | Blätter bei lokaler Luft | – | n. v. | – | ◐ |
| L4 | Emissionsgrade | kotthaus2014 (74 Proben, LWIR-Emission + Albedo; Daten slum2013) | – | SLUM öffentlich | ✔ |
| L5 | Fernfeld-Boden | – | n. v. | – | ✘ kein Modell dokumentiert das |

## V Vegetation

| Nr | Verfahren | Primärquelle | Modelle (belegt) | Prüfdaten | Status |
|---|---|---|---|---|---|
| V1 | LAD-Säulen | – | PALM (LAD je Gitterbox, resler2017), ENVI-met, urbanMicroclimateFoam (LAD-Porenzonen), uDALES-Baummodell (grylls2021tree) | – | ✔ |
| V2 | Ω-Clumping, k | Gap-Fraction-Modell mit Ω (Nilson 1971, nur sekundär belegt); campbell1998 | microclimc/NicheMapR (Bestand, anderer Ansatz) | LAD urbaner Bäume aus LiDAR: Einzelstudien, kein offener Katalog | ✘ Ω für Stadtbäume nicht belegt; LAD-Werte nur aus Einzelstudien |
| V3 | Kronenansatz | lindberg2011 (Stammzone in SOLWEIG 2.0) | SOLWEIG | – | ✔ |
| V4 | Blattbilanz | grylls2021tree (Penman-Monteith-Ableitung statt Blatttemperatur); jarvis1976 | uDALES, urbanMicroclimateFoam, VTUF-3D (MAESPA) | – | ◐ bewusst P3 |
| V5 | Saisonfaktoren | – | ENVI-met n. v. | – | ◐ |
| V6 | Niedrige Vegetation als Boden | noilhan1989 (ISBA) | TEB+ISBA (lemonsu2004 n. v. als Eintrag) | Cabauw | ✔ |

## S Boden · B Gebäude

| Nr | Verfahren | Primärquelle | Modelle (belegt) | Prüfdaten | Status |
|---|---|---|---|---|---|
| S1 | Implizite 1D-Leitung, Thomas | – (Lehrbuch) | microclimc (Thomas + Newton-Raphson, maclean2021), PALM-USM (Diffusion in Boden/Wand/Dach), TEB | Lindenberg (dwd_soil_*), analytisch | ✔ |
| S2 | Wärmeübergang | palyvos2008, defraeye2011 (Streuung ZU PRÜFEN am Text), louis1979, kanda2007 | TEB: Formeln je Fläche **n. v.** (masson2000 nicht im Text geprüft; masson2002 änderte die aerodynamischen Widerstände, Straße über z0 = 50 mm); PALM-USM: Wände Widerstand nach Krayenhoff & Voogt 2007 (TUF-3D), waagrechte Flächen wie PALM-LSM (resler2017, bestätigt über HARMO-17-Beitrag; Gleichung am Original ZU PRÜFEN); ENVI-met 5.9: Wärmeaustausch Wand–Luft umgestellt (envimet_59_notes; sinsel2026, Details n. v.) | Urban-PLUMBER (H) | ✘ **größte Lücke:** Formeln der Vorbilder erst teilweise am Original geprüft |
| S3 | Bulk-Verdunstung, β | noilhan1989, jarvis1976 | SUEWS, ISBA/TEB | Cabauw, Urban-PLUMBER (LE) | ◐ Oberflächenwiderstand Rasen-Werte offen |
| S4 | Niederschlag/Bewässerung | – | SUEWS (Wasserbilanz) | – | ◐ |
| S5 | Materialkatalog | kotthaus2014 (optisch), dvl2009 (Lehm) | ENVI-met/PALM-Datenbanken n. v. | – | ✘ offene Quelle für λ, ρc städtischer Beläge fehlt (ISO 10456 n. v.) |
| B1 | Mehrschicht-Säule | – | PALM-USM, TEB | check_layers | ✔ |
| B2 | Fassaden-Übergang höhenabhängig | harman2004 (Fluss je Schluchtfacette) | TEB | – | ✘ wie S2 |
| B3 | Einzonen-RC | iso13790 (5R1C), iso52016 | RC_BuildingSimulator (jayathissa_rc), DIBS (dibs) | – | ✔ |
| B4 | Gründach | – | n. v. | – | ◐ P3 |

## LU Luft · M Mensch · N Numerik

| Nr | Verfahren | Primärquelle | Modelle (belegt) | Prüfdaten | Status |
|---|---|---|---|---|---|
| LU1 | Einschicht-Kronenraum | masson2000, harman2004 | TEB, SUEWS, UWG (bueno2012) | Urban-PLUMBER (nur Turmhöhe) | ✘ Austauschkoeffizient auf Schulhofgröße nicht belegt; kein öffentlicher Prüffall |
| LU2 | Städtische Station | – | HOSTRADA enthält UHI-Intensität (dwd_hostrada2024) | DWD Stadtklimastationen | ◐ |
| M1 | Sechs Richtungen, 0,22/0,06 | thorsson2007, hoeppe1992; VDI 3787 Bl. 2 (vdi3787b2_2022) | SOLWEIG, PALM-Biomet (froehlich2020palm), RayMan | Göteborg-Messreihen öffentlich n. v. | ◐ Prüfdaten offen |
| M2 | Bezugshöhe | – | – | – | ◐ |
| M3 | PET, UTCI | hoeppe1999, broede2012, jendritzky2012, walther2018, tartarini2020 | utci.org-Fortran; Testdaten broede_utci_testdata | UTCI-Testdaten öffentlich (1000 Fälle) | ✔ UTCI; ◐ PET (keine offizielle Referenz) |
| M4/M5 | Wind, Feuchte aus Antrieb | broede2012 (UTCI: 10-m-Wind) | – | – | ✔ |
| M7 | Kinder | – | – | – | ✘ bewusst weggelassen |
| N1 | Newton für T⁴ | – | microclimc (Newton-Raphson) | Zeitschrittkonvergenz | ✔ |
| N2 | Rechenzeit | – | SOLWEIG-GPU, UMEP-dev/solweig (Rust), CityFFD (GPU) | Helios-Szene | ✔ |
| N3 | Energieaudit | – | – | jede Rechnung | ✔ |

## Konsolidierte Lücken (nach Gewicht)

1. **S2/B2 Wärmeübergang.** Korrigiert am 10.11.2026. Bestätigt sind:
   PALM-USM rechnet Wände mit einem Widerstand nach Krayenhoff & Voogt
   (2007, TUF-3D) und waagrechte Flächen wie das PALM-Landoberflächenmodell
   (resler2017); ENVI-met hat in 5.9 den Wärmeaustausch Wand–Luft
   umgestellt (envimet_59_notes, sinsel2026). Nicht geprüft sind die
   TEB-Formeln je Fläche (masson2000/masson2002), die Gleichungen in
   resler2017 und sinsel2026 selbst und die Streubreite nach defraeye2011
   und palyvos2008. Erst danach lässt sich ein Verfahren begründet wählen.
2. **M1/K1/V Prüfdaten Tmrt.** Die Göteborg-Messreihen aus lindberg2008
   und lindberg2011 sind als öffentlicher Datensatz nicht gefunden. Der
   Prüfstand der Ausbauliste stützt sich darauf. Zu klären: UMEP-Testdaten
   (UMEP-dev/solweig enthält ein Göteborg-Demo), sonst Autoren anfragen
   oder Ersatz suchen.
3. **V2 Kronendichte.** Ω-Konzept belegt, Werte für Stadtbäume nicht;
   LAD nur aus LiDAR-Einzelstudien. Kronendichteklasse bleibt Eingabe mit
   ausgewiesener Unsicherheit.
4. **LU1 Austauschkoeffizient.** Schluchtmodelle (TEB, harman2004) liefern
   Formen, aber kein Prüffall auf Schulhofgröße. Bleibt die eine freie
   Größe, so wie in der Ausbauliste benannt.
5. **S5 Thermische Materialwerte.** Optisch offen (SLUM), thermisch keine
   offene, zitierfähige Tabelle gefunden.
6. **A4 nachts bei Wolken.** Crawford-Korrektur nur tagsüber; nachts
   braucht es Bewölkung aus der Datei oder gemessene Gegenstrahlung.
7. **L5 Fernfeld** ohne Vorbild in den Modellbeschreibungen.

Offen gebliebene Literaturangaben: Watmuff et al. (1977) Titel; Palyvos
(2008) Heft; Liu & Jordan (1960) DOI; Crawford & Duchon (1999) DOI;
TRY-Handbuch; DWD-Stundenwerte Bodentemperatur; KNMI TR-384; Eddy3D-DOI;
SOLENE-Kapitelautoren; DART-5-DOI; Matzarakis 2007 DOI; Maclean 2019 DOI;
Nilson (1971) Primärangabe; Defraeye et al. (2011) DOI; Masson et al.
(2002) Endseite/DOI; Grylls & van Reeuwijk (2021) Zeitschrift; DIBS Jahr;
Urheber UTCI-Testdatensatz (Zenodo 5503968).
