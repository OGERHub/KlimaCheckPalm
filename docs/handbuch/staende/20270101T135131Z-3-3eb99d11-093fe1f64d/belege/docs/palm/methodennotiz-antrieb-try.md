# Methodennotiz: Antrieb idealisierter Schulhofläufe aus TRY-Daten

> Diese Notiz dokumentiert die frühe Wahl eines idealisierten TRY-Antriebs. Den
> implementierten Weg zur Wetterreihe, zum Fall und zum PALM-Antrieb beschreibt die
> [Meteodatenschnittstelle](../meteo-schnittstelle.md). Die damalige Weiterentwicklung
> des vereinfachten Antriebs steht in der [LES-Tagesgangmethode](methode-les-tagesgang.md).

Stand: 11.11.2026. Grundlage sind die hier verlinkten, gelesenen Quellen.
Projektentscheidungen sind als solche gekennzeichnet.

## 1. Was TRY-Daten liefern und wofür sie gedacht sind

Testreferenzjahre sind für die thermische Gebäudesimulation zugeschnitten,
beruhen auf DWD-Stationsdaten und stehen für das Klima einer Fläche von rund
100 km × 100 km; auf Stadtgebiete sind sie nicht ohne Weiteres anwendbar
([Wienert et al. 2013](../literatur/literatur.md#wienert2013)). Die aktuellen
TRY beruhen auf stündlichen 1-km-Rastern 1995–2012
([DWD TRY-Basis](../literatur/literatur.md#dwd_try_basis_v001);
[Krähenmann et al.](../literatur/literatur.md#kraehenmann2016)).
Die vorliegende Datei `try2015.FOX` (ENVI-met-JSON-Forcing) enthält je Stunde
2-m-Temperatur, 2-m-Feuchte, 10-m-Wind mit Richtung, kurzwellige direkte und
diffuse sowie langwellige Strahlung. **Höhenprofile enthält sie nicht.**

## 2. Wie Modelle mit solchen Daten idealisiert initialisieren

| Modell | Bodennah | Vertikale Struktur | Quelle |
| --- | --- | --- | --- |
| ENVI-met | Wind 10 m mit z0 am Bezugspunkt, Temperatur, Feuchte; mit Simple/Full Forcing Tagesgang aus der Reihe | 1D-Randmodell bis 2500 m; Anfangstemperatur als potentielle Temperatur in allen Schichten, Nullgradient, Schichtung entwickelt sich während der Initialisierung; Feuchte als Festwert in 2500 m (Empfehlung bis etwa 8 g/kg); Seitenränder bei Forcing immer „forced“ aus dem 1D-Modell | [Konfiguration v3](../literatur/literatur.md#envimet_v3_config), [Ränder](../literatur/literatur.md#envimet_lbc), [Support](../literatur/literatur.md#envimet_support) |
| ARPS | – | horizontal homogener, zeitlich konstanter, hydrostatischer Grundzustand aus Sondierung oder analytisch (isentrop, isotherm, konstante statische Stabilität) | [ARPS 4.0 Kap. 6](../literatur/literatur.md#arps4_ch6), [globcst.inc](../literatur/literatur.md#arps_globcst) |
| WRF (idealisiert) | – | Start aus einer mitgelieferten Sondierung; Grundzustand aus der Sondierung ohne Feuchte | [WRF Users' Guide](../literatur/literatur.md#wrf_ideal) |
| MUKLIMO_3 (DWD) | idealisierter heißer, wolkenloser Tag mit schwacher Anströmung | 3D-Oberrand 1500 m, angetrieben von einem 1D-Vorschaltmodell; Klimaaussagen über die Quadermethode (16 Läufe + ≥ 30-jährige Tagesreihe) | [KLIMPRAX 2017](../literatur/literatur.md#klimprax2017) |
| PALM-4U | Bodenwerte aus Reanalyse oder Messung | Profile aus WRF (Gradienten je Höhenband), 500 × 500 m bei 10 m, Oberrand 670 m, Clear-Sky, kein dynamischer Treiber; zyklische Ränder koppeln Boden und Luft, mit Dirichlet/Radiation „kann sich die Atmosphäre nicht frei entwickeln“ | [Glocke et al. 2025](../literatur/literatur.md#glocke2025) |
| PALM-4U | – | Vergleich von Anfangsprofilen aus Messmast + CERRA + ERA5, CERRA + ERA5 und ERA5 allein | [Loprieno et al. 2026](../literatur/literatur.md#loprieno2026egu) |
| PALM | – | eingebautes 1D-Modell für stationäre Windprofile zur 3D-Initialisierung (`set_1d-model_profiles`, `model_1d_mod.f90`) | [Maronga et al. 2020](../literatur/literatur.md#maronga2020) |

ARPS und WRF sind keine getrennten Entwicklungen: Ziele und Strategien von WRF ähneln
denen von ARPS, ARPS-Arbeiten zur Datenassimilation fließen in WRF ein
([Xue et al. 2003](../literatur/literatur.md#xue2003arps), S. 167). Zur WRF-Initialisierung
dienen ADAS und ARPS2WRF ([ARPS2WRF](../literatur/literatur.md#carpenter_arps2wrf)). Für die idealisierte
Initialisierung verfahren beide gleich.

## 3. Folgerung für KlimaCheck

Gemeinsames Muster: Die Stationsreihe bestimmt nur die bodennahen Werte und
deren Tagesgang; die vertikale Struktur wird durch einfache, ausdrücklich
gesetzte Annahmen (Sondierung, analytische Atmosphäre oder 1D-Modell)
festgelegt. Daraus für PALM:

1. **Ränder zyklisch**, Initialisierung `set_constant_profiles` bzw.
   `set_1d-model_profiles` für ein ausgeglichenes Windprofil (PALM-eigen).
2. **Bodenwerte aus der TRY** für Temperatur und Feuchte des gewählten Tages.
3. **Vertikal analytisch**: durchmischte Schicht bis zu einer gewählten Höhe,
   darüber Inversion (Annahme, im Fall dokumentieren).
4. **Projektentscheidungen (Nutzer, 11.11.2026):** schwache Anströmung um
   2 m/s; Modelloberrand 800–1500 m entsprechend der Grenzschicht bei
   Strahlungslagen; zunächst kein Nudging und kein Large-Scale-Forcing;
   Maßnahmen Bäume und Sonnensegel; einfach halten.
5. Grenzschichthöhe, Inversionsstärke und Feuchteprofil sind ohne Sondierung
   Annahmen; belegen lassen sie sich später mit Reanalyse (ERA5, CERRA).
