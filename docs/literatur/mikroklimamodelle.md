# Verzeichnis aktiver Mikroklimamodelle und Ableger

Stand: 10.11.2026, Fassung 1. Jede Zeile ist an der genannten Fundstelle
geprüft (Hersteller-/Projektseite, Repository, PyPI, Zenodo, Fachartikel).
**n. v.** = nicht verifiziert. „Aktiv“ heißt: Release, Commit oder Version
seit 2024 nachgewiesen; sonst steht das letzte belegte Datum dabei.
Literaturschlüssel verweisen auf `literatur.bib`.

## A Prognostische 3D-Modelle (Strömung + Energiebilanz)

| Modell | Physik (Kurz) | Lizenz / Zugang | Aktivität (Beleg) | Bezug | Referenz |
|---|---|---|---|---|---|
| ENVI-met | 3D RANS, Oberflächen-, Boden-, Vegetationsbilanz | kommerziell (ENVI-met GmbH, Essen) | v5.8 (Mai 2025), v5.9 (Dez. 2025, Kern bis 50 % schneller); Vergleich 5.6/5.9 gegen Messungen (Uni Mainz) | envi-met.com, help.envi-met.com | bruse1998 |
| PALM / PALM-4U | LES oder RANS, Oberflächen- und Gebäudemodell, 3D-Strahlung (RTM), Biometeorologie | GPL-3.0 | Release 25.10 (Vortrag TU Dresden, 23.04.2026); GitLab mit CI | gitlab.palm-model.org, docs.palm-model.org | maronga2020, kurc2021, froehlich2020palm |
| MUKLIMO_3 | 3D, Stromfunktion/Vorticity; Thermodynamikversion für Tagesgänge | DWD-Wirkmodell; PC-Basisversion | Berichte DWD 240 (Teil 1) und 248 (Teil 2, 2016); Einsatz ZAMG/GeoSphere | dwdbib.dwd.de | sievers2012, sievers2016 |
| MITRAS (M-SYS) | 3D nichthydrostatisch, hindernisauflösend, Strahlung, Vegetation, Niederschlag | Universität Hamburg; Zugang n. v. | v3.3, GMD 19, 4885 (Juni 2026) | mi.uni-hamburg.de | salim2018, samsel2026 |
| MISKAM | 3D nichthydrostatisch, Strömung und Ausbreitung | kommerziell (giese-eichhorn / Lohmeyer) | v6.1 im Handbuch (2011); aktuellere Version n. v. | – | eichhorn2010 |
| FITNAH-3D | 3D, Impuls, Masse, innere Energie, Feuchte; Waldparametrisierung | kommerziell (GEO-NET) | Version 2022v003 für Klimaanalyse Berlin 2022 | berlin.de/umweltatlas | – (Herstellerdoku n. v.) |
| KLAM_21 | 2D-Kaltluftabfluss (Einschicht) | DWD | Einsatz Klimastudie Wiesbaden 2022 | dwdbib.dwd.de | sievers2005, sievers2016klam |
| uDALES | LES, Oberflächenenergiebilanz je Fassade, Mehrfachreflexion, Bäume | GPL | v2.0 (GMD 2024) | github.com/uDALES/u-dales | suter2022, owens2024, grylls2021 |
| City-LES | meteorologisches LES, Radiosity kurz/lang, Bäume, UTCI/WBGT/MRT, GPU | Universität Tsukuba; Zugang n. v. | Version 2.0 (JAMES, Okt. 2024) | – | kusaka2024 |
| CityFFD | Fast Fluid Dynamics (semi-Lagrange), LES, GPU (CUDA), Kopplung WRF/CityBEM | Concordia; Zugang n. v. | Multi-GPU-Version (CSME 2025) | – | wang2023cityffd |
| urbanMicroclimateFoam | OpenFOAM-RANS + Wärme-/Feuchtetransport in Baustoffen + Sichtfaktor-Radiosity + Vegetation | GPL-3.0 | Solver 2024 (COUPLED 2025); getestet OpenFOAM v6–v8, v12 | github.com/OpenFOAM-BuildingPhysics/urbanMicroclimateFoam | kubilay2018 |
| SOLENE-microclimat | thermoradiatives Modell SOLENE + Code_Saturne-CFD + Gebäude-/Bodenmodelle | CRENAU Nantes; Nutzung über Soleneos | ICUC12-Beitrag 2025 | – | musy2021 |

## B Strahlung, Tmrt, Komfortindizes (diagnostisch, ohne Strömungslöser)

| Modell | Physik (Kurz) | Lizenz / Zugang | Aktivität (Beleg) | Bezug | Referenz |
|---|---|---|---|---|---|
| SOLWEIG in UMEP | 2.5D-Raster (DSM/CDSM), SVF, Schatten, 6-Richtungs-Tmrt; Version 2022a | offen (QGIS-Plugin) | „UMEP for processing“ 3.0, 13.05.2026 | github.com/UMEP-dev/UMEP | lindberg2008, lindberg2011, lindberg2018 |
| UMEP-dev/solweig | SOLWEIG-Neuimplementierung in Rust + Python, GPU, Kacheln, EPW-Eingang, UTCI/PET | AGPL-3.0 (aktuelle Beta; ältere Betas GPL-3.0) | PyPI 0.1.0b45 | github.com/UMEP-dev/solweig | lindberg2008 |
| SOLWEIG-GPU | SOLWEIG auf PyTorch/CUDA, Kacheln, ERA5/WRF-Antrieb | GPL-3.0 | PyPI 1.2.x; Doku implementiert 2022a | github.com/nvnsudharsan/solweig-gpu | – (Software) |
| UTherm | erweitert SOLWEIG/SOLWEIG-GPU um Oberflächen-, Dach-, Kronenbilanz und diagnostischen Wind | GPL-3.0+ | GitHub (CI Python 3.10–3.12) | github.com/urbx-lab/UTherm | – |
| RayMan (Pro) | Punktmodell: Strahlungsflüsse, Tmrt, PET/mPET, UTCI | frei (DWD Freiburg) | Review 2025 (134 Studien) | urbanclimate.uni-freiburg.de | matzarakis2007, matzarakis2010 |
| SkyHelios | räumliche SVF, Sonnenscheindauer, Wind, PET/UTCI | DWD / Uni Freiburg; Zugang n. v. | Grundlagenartikel 2018 | – | froehlich2018 |
| SURM | Tmrt in idealisierten symmetrischen Schluchten, modular | offen (WDCC) | 2020/21 | doi:10.35089/WDCC/SURM | fischereit2021 |
| OTC3D | Tmrt aus Oberflächen-Sichtbarkeit, SVF, Schatten | GitHub (Lizenz n. v.) | n. v. | github.com/tiffanyts/OTC3D | – |
| LASER/F | Stadtklimamodell (Latent, Sensible, Radiation/Fluxes) | n. v. | Validierung Straßburg, Remote Sensing 18, 1271 (2026) | – | – (n. v.) |
| DART | 3D-Strahlungstransfer (Raytracing + diskrete Ordinaten), sichtbar bis TIR, Strahlungsbilanz | Lizenz Univ. Paul Sabatier, frei für Forschung/Lehre | aktiv (dart.omp.eu) | cesbio.cnrs.fr/dart | gastellu2015 |

## C Oberflächen-/Stadtenergiebilanz als Baustein

| Modell | Physik (Kurz) | Lizenz / Zugang | Aktivität (Beleg) | Bezug | Referenz |
|---|---|---|---|---|---|
| TEB (Town Energy Balance) | Einschicht-Schluchtmodell, Gebäudeenergie | CeCILL 2.1 | letzter Push 01.11.2022 | github.com/TEB-model/teb | masson2000, meyer2020 |
| SUEWS / SuPy | Energie- und Wasserbilanz, anthropogene Wärme | offen | v2025.11.20 (Zenodo); supy 2026.4.3rc1 | github.com/UMEP-dev/SUEWS | jarvi2011, ward2016 |
| TUF-3D | 3D-Raster, Oberflächentemperaturen bis Subfassaden-Skala | n. v. | Grundlage für VTUF-3D | – | krayenhoff2007 |
| VTUF-3D | TUF-3D + MAESPA-Bäume, Tmrt, UTCI | n. v. | Einsatz Berlin (ICUC12, 2025) | mothlight.github.io | nice2017 |
| TUF-IOBES | TUF-3D gekoppelt mit Innenraum-Energiesimulation | n. v. | 2012 | – | yaghoobian2012 |
| Urban Weather Generator (uwg) | morpht ländliche EPW-Dateien zu Stadtklima | GPL-3.0 | uwg 5.8.13 (PyPI); letzter Push 15.10.2024 | github.com/ladybug-tools/uwg | bueno2012 |

## D Plattformen und Planungswerkzeuge

| Werkzeug | Kern | Lizenz / Zugang | Aktivität (Beleg) | Referenz |
|---|---|---|---|---|
| Ladybug Tools (Honeybee UTCI Comfort Map) | EnergyPlus-Oberflächentemperaturen + Radiance für Kurzwelle | offen (Rhino/Grasshopper) | Forum-Doku 2024 | evola2019 (Validierung) |
| Eddy3D | OpenFOAM-RANS, entkoppelte Jahres-Komfortanalyse; Plugin UMCF für urbanMicroclimateFoam | Rhino/Grasshopper-Plugin | Lehrprojekte 2025/26 (Georgia Tech) | kastner2022, dogan2021 |
| CitySim (Solver) / CitySim Pro | Gebäudeenergie und Strahlungsaustausch im Quartier | Solver offen (EPFL), Pro-GUI kostenlos (kaemco) | Pro-Version 27.04.2025 | robinson2009 |
| Autodesk Forma Microclimate | Sonne, Tageslicht, Wind + Wetterdaten → UTCI | kommerziell | „Tech Preview“ in Revit 2027 | – |
| SimScale | Cloud-CFD (LBM), Fußgänger-Windkomfort, UTCI | kommerziell | Produktseite 2026 | – |

## E Ökologische Mikroklimamodelle (Gelände, Bestand, Boden)

| Modell | Kern | Lizenz | Aktivität | Bezug | Referenz |
|---|---|---|---|---|---|
| NicheMapR (microclimate) | Punktmodell, Strahlung, Bodenwärme/-wasser, Schnee | GPL-3.0 | aktiv (Push 2025) | github.com/mrke/NicheMapR | kearney2017 |
| microclima | gerasterte Geländeeffekte, Kaltluft | GPL-2 | Doku 2024 | github.com/ilyamaclean/microclima | maclean2019 |
| microclimc | Bestand oben/innen/unten, Thomas- und Newton-Verfahren | GPL-2 | 2023 | github.com/ilyamaclean/microclimc | maclean2021 |
| microclimf | gerastert, C++ mit R-Front-End, Lagrange-Bestandsmodell | GPL-2 | Preprint (EcoEvoRxiv) | github.com/ilyamaclean/microclimf | maclean_microclimf |

## F Ableger für Eingangsdaten (Strang B)

| Werkzeug | Zweck | Beleg |
|---|---|---|
| Geodata to ENVI-met (QGIS) | Geodaten → ENVI-met, NetCDF-Ausgabe | Version 4.0, 02.07.2025 (plugins.qgis.org) |
| VoxCity | offene Geodaten → Voxel-Stadtmodell, Solar/SVF, Export ENVI-met/Rhino | fujiwara2026 |
| PALM-4U GUI (Fraunhofer) | Static Driver für PALM-4U | gitlab.cc-asp.fraunhofer.de/palm_gui/palm4u_gui |
| PALM Static-Driver-Werkzeug | Eingangsdaten passend zur aktuellen PALM-Version | GMD 19, 5515 (2026) |
| GRAL/GRAMM | Strömung um Gebäude + Lagrange-Ausbreitung (Luftqualität, keine Energiebilanz) | GPL-3.0, github.com/GralDispersionModel |

## Noch nicht geprüft (nächste Runde)

ASMUS (Groß), CityComfort+, Townscope, Ansys-Anwendungen, ClimateStudio,
Meso-/Stadtschemata als Antrieb (WRF-BEP/BEM, ICON/TERRA_URB, COSMO-DCEP),
weitere SOLWEIG-Portierungen, GitLab-/Zenodo-Suche nach kleinen
Forschungscodes, Lizenzen von Ladybug Tools und SUEWS.
