# Softwarestand

Stand 15.11.2026, Version 0.9.26 ([CHANGELOG](../CHANGELOG.md)); Neuerungen seit 0.9.18 im CHANGELOG. Was im Repository implementiert und
getestet ist, welche Programme außerhalb laufen und wie ein Fall entsteht. Was offen ist, steht im
[Arbeitsstand](arbeitsstand.md); die fachliche Begründung in der
[Methode](palm/methode-les-tagesgang.md). Der Stand vom 11.11.2026 (Läufe, Puffervergleich,
Datenweg Helios) steht als Verlauf in [stand-und-naechste-schritte.md](palm/stand-und-naechste-schritte.md).

## 1. Bausteine im Repository

Aufrufe aller Skripte: [Werkzeuge](werkzeuge.md).

| Bereich | Inhalt | Beschreibung |
|---|---|---|
| `core/klimacheck_core` | Standortpaket, statischer Treiber, Vegetation und palm_csd-Bäume, Szenarien, Antrieb (ideal und gemessen), Gitter und Puffer, UTCI, Schatten, Daten- und Arbeitsordner, Laufzeitschätzung | [core/README.md](../core/README.md) |
| `site/gemeinsam/scripts` | Landesadapter HE und NRW mit Quellenrezepten, Kartierung und Export (offene Daten), ENVI-met-Import und Lage, Standort- und Antriebsrezepte, DWD, Projektläufer, Datenmanifest | [site/README.md](../site/README.md), [Ablage](ablage.md), [ENVI-met-Adapter](envimet-adapter.md) |
| `validation/palm/les_tag` | Fallbau für PALM (`fall_bauen.py`: Treiber, Namelist, PALM-meteo-Konfiguration, Kernmaske), gemessene Strahlung in den dynamischen Treiber, Prüfskripte | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/burntest` | Burntest A–D: Läufer, Matrix, Auswertung A–C | [Burntest](palm/burntest.md) |
| `web/` | Weboberfläche 0.9.24 und Batchläufer (`klimacheck_web.batch`) | [web/README.md](../web/README.md), [Anleitung](web/anleitung.md) |
| `install/` | Einrichtung auf einem Rechner, Prüfung mit Rauchtest, Datenordner packen und umziehen; KlimaCheck-Patch für PALM-meteo (`install/patches`, GPL-3.0-or-later) | [install/README.md](../install/README.md) |
| `scripts/` | Literaturliste, Dokumentationsprüfung, venv | [Werkzeuge](werkzeuge.md) |

## 2. Tests

Gezählt am 14.11.2026 in einer Umgebung nur mit numpy (übersprungen = braucht Zusatzpakete):

| Suite | Tests | ohne Zusatzpakete |
|---|---|---|
| `core/tests` | 72 | 67 bestanden, 5 übersprungen (palm_csd, pythermalcomfort) |
| `web/tests` | 33 | 28 bestanden, 5 übersprungen (netCDF4) |
| `site/gemeinsam/tests` | 101 | 93 bestanden, 8 übersprungen (fiona, geopandas, rasterio, shapely, pyproj, netCDF4) |
| `validation/palm/burntest/test_burntest.py` | 14 | 13 bestanden, 1 übersprungen |
| `validation/palm/les_tag/test_fall_bauen.py`, `test_strahlung_einfuegen.py`, `validation/palm/test_legacy_standort.py` | – | brauchen netCDF4, pyproj |

Vollständig mit der Repo-venv auf dem Rechenrechner: `bash install/pruefen.sh`.

## 3. Programme außerhalb des Repositoriums

| Programm | Version | Ort (Vorgabe) | Eingriffe |
|---|---|---|---|
| PALM | 25.10.1, Commit `d0c15822` | `~/dev/_palm_src`, Build `~/dev/_palm_build`, Läufe `KC_PALM_ARBEIT` (`~/dev/_palm_runs`) | keine; Build mit `CMAKE_POLICY_VERSION_MINIMUM=3.5` (CMake 4) |
| PALM-meteo | aus PALM 25.10.1 (`packages/dynamic_driver/palm_meteo`) | `~/dev/_palm_meteo` mit `.venv` | `install/patches/palm_meteo_25.10.1_klimacheck.patch` (Zeitreihen mit mehr als zwei Zeitpunkten, Streckung wie PALM) |
| palm_csd | aus PALM 25.10.1 | `KC_PALM_CSD` | keine; zur Laufzeit geladen |

Einrichtung: `install/02_palm.sh`, `install/03_palm_meteo.sh`. PALM und PALM-meteo (GPLv3) liegen
nicht im Repository ([ADR 0002](adr/0002-palm-vorrang.md)).

## 4. Wie ein Fall entsteht

```text
Projekt (KC_DATEN/projekte/<p>)                       Weboberfläche
  basis/standort.json ── site/projekt.sh <p> basis ──► paket/   ◄── Standort wählen, Szenario
  klima/*.json        ── site/projekt.sh <p> klima ──► Messreihe       Meteo-Profil
  projekt.json        ── site/projekt.sh <p> faelle ─► Batch  ◄────── Batch oder Einzelfall
                                                         │
                                 klimacheck_web.batch: starten.sh je Fall
                                                         │
   fall_bauen.py --paket --szenario --hmax --antrieb|--antrieb-reihe --modus les|oberflaeche
        → INPUT/<fall>_static, _p3d, <fall>.yaml, <fall>_kern.npy, <fall>_fall.json
   pmeteo -c <fall>.yaml → INPUT/<fall>_dynamic          (nur LES)
   strahlung_einfuegen.py                                 (nur LES mit gemessener Strahlung)
   palmrun -r <fall> -c gfortran_default -a "d3#" -X 8
                                                         │
                     Weboberfläche: Ergebnisse (Maske, 2-m-Diagnosen, UTCI), Differenzen
```

Jeder ausgeführte Befehl steht im `batch.log` und im Erweitert-Modus der Weboberfläche.
