# Mikroklimamodelle: Rolle und Implementierungsbezug

Stand: 10.11.2026. Dieses Verzeichnis ordnet Modelle nach ihrer Funktion für
KlimaCheck. Es ist kein Ranking und behauptet keine vollständig geprüfte
Release-/Lizenzübersicht aller Produkte. Direkt gelesene Quellstände sind in
[codefundstellen.md](codefundstellen.md) dokumentiert. Literatur und Code
sind getrennte Belege; eine Modellbeschreibung allein ist kein Nachweis für
jede einzelne Verfahrensvariante.

Das Ziel ist in Modell- und Implementierungsziel (`legacy/planung-eigener-kern/palm-prioritaet/modell-und-implementierungsziel.md`, nur im privaten Repository)
festgehalten; die [Zuordnung](zuordnung-bausteine.md) enthält sämtliche Kennungen.

## Die konkrete QGIS-Referenz: SOLWEIG + URock + SpatialTC

| Werkzeug | Rolle im Ablauf | Geprüfte Grundlage | Bedeutung für KlimaCheck |
| --- | --- | --- | --- |
| SOLWEIG in UMEP-Processing | Strahlung, Oberflächenparametrisierung und Tmrt. | [lindberg2008](literatur.md#lindberg2008), [lindberg2011](literatur.md#lindberg2011), [lindberg2016ground](literatur.md#lindberg2016ground), [wallenberg2020sw](literatur.md#wallenberg2020sw), [wallenberg2023lw](literatur.md#wallenberg2023lw); direkt gelesener Code [U-S](codefundstellen.md#u-s). | Referenz für Geometrie, Verschattung, Richtungsstrahlung und Tmrt. SOLWEIG selbst benötigt keinen RANS-Löser. Sein Bodenansatz und KlimaChecks geplante 1D-Leitung sind verschiedene Verfahren. |
| URock in UMEP-Processing | Diagnostisches dreidimensionales Windfeld aus Referenzwind, Gebäuden und Vegetation. | [bernard2023urock](literatur.md#bernard2023urock); Code [U-W](codefundstellen.md#u-w). | Röckle-Zonen und Massenbilanz statt eigener LES/RANS. Referenz und optionaler Importweg für A5/LU3/M4. |
| SpatialTC in UMEP-Processing | Verbindet SOLWEIG-Tmrt, URock-Windraster und Wetterdatei zu Komfortkarten. | [umep_spatialtc_manual](literatur.md#umep_spatialtc_manual); direkt gelesener Code [U-C](codefundstellen.md#u-c). | Im geprüften Code PET, UTCI und COMFA. Höhe und UTCI-Windumrechnung ausdrücklich übernehmen bzw. bewusst anders festlegen; nicht aus der älteren Handbuchangabe „nur PET“ ableiten. |
| UMEP als Plattform | QGIS-Vorverarbeitung, Modellaufrufe und Auswertung. | [lindberg2018](literatur.md#lindberg2018), [umep_processing_source](literatur.md#umep_processing_source). | Vorhandene Werkzeuge und Dateifluss nutzen; einheitliche Raster, Zeit und Metadaten sichern. |

Diese Kette ist eine verfügbare Referenzarchitektur. Sie ist in KlimaCheck
noch nicht als reproduzierbarer Standortlauf eingerichtet. Ihre vollständige
Installation ist keine Voraussetzung der Kernentwicklung. Für den frühen
Ist-/Plan-Durchlauf und PET/UTCI reicht definierter Referenzwind; URock bleibt
eine optionale Erweiterung. Fremdmodelle werden für den jeweils benötigten
Baustein-/Vergleichsfall eingerichtet, nicht gesammelt als Vorbedingung.

## Direkt geprüfte zusätzliche Physikvorlagen

| Modell / Modul | Übertragbare Bausteine | Primärbeschreibung und offener Code | Abgrenzung |
| --- | --- | --- | --- |
| PALM-USM | Oberflächenenergiebilanz, Gebäudeleitung, windabhängiger Wärmeübergang. | [resler2017](literatur.md#resler2017), [palm_source25101](literatur.md#palm_source25101); [P-U](codefundstellen.md#p-u). | Gebäude werden explizit aufgelöst. Kein konstanter Wärmeübergang je Flächenart als allgemeine Modellbeschreibung. |
| PALM-LSM | Boden-/Wasser-/Belagbausteine und thermische Materialparameter. | [maronga2020](literatur.md#maronga2020); [P-L](codefundstellen.md#p-l). | Offene Parameter sind verfügbar; Wahl für einen konkreten Schulhof bleibt dokumentierte Modellierung. |
| PALM-RTM | Kurz-/Langwelle, Mehrfachwechselwirkungen, Sicht- und Randbeziehungen. | [kurc2021](literatur.md#kurc2021); [P-R](codefundstellen.md#p-r). | Eine eigene vereinfachte Radiosity muss ihre Randbedingungen explizit definieren. |
| PALM-SLUrb | Einschichtige Schluchtbilanz, Austauschvarianten, Gebäude-/Belagtabellen. | [karttunen2025slurb](literatur.md#karttunen2025slurb); [P-S](codefundstellen.md#p-s). | Eigenständiges Modul für nicht aufgelöste Schluchten; nicht mit PALM-USM gleichsetzen. |
| PALM-Pflanzenmodul | LAD-Eingaben, Kronenwiderstand und Transpiration. | [maronga2020](literatur.md#maronga2020), [palm_source25101](literatur.md#palm_source25101); [P-V](codefundstellen.md#p-v). | Parametervarianten und benötigtes Wind-/Feuchtefeld je Übernahme angeben. |
| TEB | Aerodynamischer Austausch, Schluchtbilanz und Gebäude-/Oberflächenkonzepte. | [masson2000](literatur.md#masson2000), [masson2002](literatur.md#masson2002), [meyer2020](literatur.md#meyer2020), [teb_source](literatur.md#teb_source); [T-A](codefundstellen.md#t-a). | MASC95/BRUT82/KAND07 sind konkret implementiert. Ein Zweig ersetzt keine vollständige Beschreibung aller Flächenarten. |
| microclimc | Bodeninitialisierung, Thomas-Solver und Bestands-/Blattbilanz. | [maclean2021](literatur.md#maclean2021), [microclimc_source](literatur.md#microclimc_source); [C-B](codefundstellen.md#c-b). | Numerische Bausteine sind trotz des ökologischen Anwendungsgebiets relevant; ein Newton-Verfahren wird nicht pauschal als Codebefund behauptet. |
| SOLWEIG-Neuimplementierung UMEP-dev/solweig | Weitere Strahlungsimplementierung sowie öffentlich abgelegte Messvergleiche. | [umep_solweig_validation](literatur.md#umep_solweig_validation); [S-V](codefundstellen.md#s-v). | Eigener Code-/Versionsstand neben UMEP-Processing. Rechenparität und Messvalidierung unterscheiden. |

## Weitere Modelle mit relevanten Fachbeschreibungen

Die folgenden Literaturbezüge bleiben im Verzeichnis. Ihre gesamte aktuelle
Implementierung wurde in dieser Bearbeitung nicht geprüft; konkrete
Übernahmen brauchen eine benannte Datei/Version. Daraus folgt keine
Nichtverfügbarkeit ihrer Verfahren.

| Modell | Relevanz | Literatur / bisheriger Zugangshinweis |
| --- | --- | --- |
| uDALES | Oberflächenbilanz, Strahlung, Bäume in LES. | [suter2022](literatur.md#suter2022), [owens2024](literatur.md#owens2024), [grylls2021tree](literatur.md#grylls2021tree). |
| urbanMicroclimateFoam | Gekoppelte Strömung, Strahlung und Wärme-/Feuchtetransport. | [kubilay2018](literatur.md#kubilay2018); OpenFOAM-basierte Vorlage. |
| ENVI-met | Vergleich eines gekoppelten Mikroklimamodells, Vegetations-/Oberflächenprozesse. | [bruse1998](literatur.md#bruse1998), [sinsel2026](literatur.md#sinsel2026), [envimet_59_notes](literatur.md#envimet_59_notes). Release Notes belegen keine konkrete Austauschgleichung. |
| City-LES | Mehrskalige Stadtatmosphäre und Strahlung in LES. | [kusaka2024](literatur.md#kusaka2024). |
| CityFFD | Strömung und gekoppelter Stadtklimavergleich. | [wang2023cityffd](literatur.md#wang2023cityffd). |
| MITRAS | Hindernisauflösende Atmosphärenphysik. | [salim2018](literatur.md#salim2018), [samsel2026](literatur.md#samsel2026). |
| MUKLIMO_3 | Diagnostik/Modellierung städtischer Strömungs- und Thermodynamikprozesse. | [sievers2012](literatur.md#sievers2012), [sievers2016](literatur.md#sievers2016). |
| MISKAM | Strömung und Ausbreitung; keine vollständige KlimaCheck-Energiekette. | [eichhorn2010](literatur.md#eichhorn2010). |
| SOLENE-microclimat | Thermoradiative Kopplung, Materialien und Innen-/Außenbilanz. | [musy2021](literatur.md#musy2021). |
| SUEWS / SuPy | Energie- und Wasserbilanz, urbane Flüsse. | [jarvi2011](literatur.md#jarvi2011), [ward2016](literatur.md#ward2016). |
| TUF-3D | Dreidimensionale Oberflächenenergiebilanz und Wärmeübergang. | [krayenhoff2007](literatur.md#krayenhoff2007). |
| VTUF-3D | TUF-3D mit Vegetations-/Komfortbezug. | [nice2017](literatur.md#nice2017), Dissertation von 2016; Schlüssel historisch. |
| TUF-IOBES | Innen-/Außen-Kopplung. | [yaghoobian2012](literatur.md#yaghoobian2012). |
| Urban Weather Generator (UWG) | Stadtklimatisch modifizierter Wetterantrieb. | [bueno2012](literatur.md#bueno2012), Heftjahr 2013; keine eigene lokale Messung. |
| RayMan | Punkt-Strahlung und Komfort. | [matzarakis2007](literatur.md#matzarakis2007), [matzarakis2010](literatur.md#matzarakis2010). |
| SkyHelios | Räumliche Strahlungs-/Komfortberechnung und Windbezug. | [froehlich2018](literatur.md#froehlich2018). |
| SURM | Idealisiertes Straßenschlucht-Strahlungsmodell. | [fischereit2021](literatur.md#fischereit2021); nützlich für vereinfachte Vergleichsfälle. |
| DART | Detaillierter Strahlungstransfer. | [gastellu2015](literatur.md#gastellu2015); keine notwendige Vollimplementierung für KlimaCheck. |
| CitySim | Quartiers-/Gebäudeenergiebilanz. | [robinson2009](literatur.md#robinson2009). |
| Eddy3D / Surfer | Entkoppelte Komfortkette und Oberflächentemperaturen. | [kastner2022](literatur.md#kastner2022), [dogan2021](literatur.md#dogan2021). |
| Ladybug Tools / Honeybee | Arbeitsabläufe für Innen-/Außenkomfort. | [evola2019](literatur.md#evola2019), Konferenzbeitrag. |
| NicheMapR | Biophysikalischer Boden-/Bestandsansatz. | [kearney2017](literatur.md#kearney2017). |
| microclima | Gelände- und räumlicher Mikroklimabezug. | [maclean2019](literatur.md#maclean2019). |
| microclimf | Gerasterter Bestands-/Mikroklimaansatz. | [maclean_microclimf](literatur.md#maclean_microclimf); Preprint und neuere Zeitschriftenfassung unterscheiden. |
| KLAM_21 | Kaltluftabfluss; andere Frage als die Tages-Strahlungs-/Komfortkette. | [sievers2005](literatur.md#sievers2005), [sievers2016klam](literatur.md#sievers2016klam). |

## Zusätzliche Software- und Datenhinweise

- VoxCity: [fujiwara2026](literatur.md#fujiwara2026), Geodaten-/Voxelaufbau;
  für Strang B relevant, kein Ersatz der vollständigen Physikauswahl.
- PALM Static Driver, PALM-4U GUI und Geodata to ENVI-met: Kandidaten für
  Datenaufbereitung und Austauschformate. Genaue Exportversionen je Adapter
  prüfen; keine unversionierte Kompatibilitätszusage.
- SOLWEIG-GPU und UTherm: weitere Implementierungs-/Erweiterungshinweise aus
  dem bisherigen Verzeichnis; noch kein für KlimaCheck ausgewählter Quellstand.
- OTC3D, LASER/F, FITNAH-3D, Autodesk Forma, SimScale sowie GRAL/GRAMM:
  Kataloghinweise. Daraus werden hier keine belegten Austauschgleichungen,
  aktuellen Lizenzzusagen oder Umsetzungsempfehlungen abgeleitet.
- ASMUS, CityComfort+, Townscope, ClimateStudio sowie mesoskalige Antriebe
  (WRF-BEP/BEM, ICON/TERRA_URB, COSMO-DCEP) bleiben zusätzliche Recherchewege,
  falls eine konkrete Modellfrage sie erfordert.
