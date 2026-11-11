# Softwarestand

Stand: 11.11.2026. Diese Datei beschreibt, was im Repo implementiert und
getestet ist, welche externen Programme in welcher Version und mit welchen
Eingriffen verwendet werden und wie ein Lauf entsteht. Die fachliche
Begründung steht in [docs/palm/methode-les-tagesgang.md](palm/methode-les-tagesgang.md).

## 1. Repo: implementierte Bausteine

| Datei | Zweck | Tests |
|---|---|---|
| `core/klimacheck_core/standort.py` | Standortpaket im Speicher (`Standort`, `Baum`), Prüfung nach [spec/standortpaket.md](../spec/standortpaket.md), Einlesen aus Dateien | `core/tests/test_palm_treiber.py` |
| `core/klimacheck_core/materialkatalog_v0_1.json` | Materialcodes → PALM-Typen, Kronendichten (Annahmen gekennzeichnet) | ebd. |
| `core/klimacheck_core/palm_treiber.py` | Standortpaket → Felder des statischen Treibers (PIDS) | ebd. |
| `core/klimacheck_core/antrieb.py` | Antrieb wie ENVI-met Simple Forcing: `SimpleForcing` (einstellbare Eingaben), `linearer_tagesgang`, `stundenprofile` (Θ, q, u, v), `synthetic_yaml` (Konfiguration für PALM-meteo) | `core/tests/test_antrieb.py` (Sollwerte der ENVI-met-Dialoge, Parcel-Methode, Feuchte, Wind) |
| `core/klimacheck_core/domain.py` | `h_max` über Szenarien, `vertikales_gitter` (LES-Regel, Gleichheit PALM/PALM-meteo), `mit_puffer` (homogene Puffer, Kernmaske) | `core/tests/test_domain.py` |
| `validation/palm/schulhof_synthetisch.py` | statischer Treiber der Legacy-Szene v0.8 bzw. einer synthetischen Szene | – |
| `validation/palm/les_tag/fall_bauen.py` | LES-Tagesfall: puffert einen vorhandenen statischen Treiber, ergänzt `crs`, schreibt Namelist, PALM-meteo-Konfiguration und Kernmaske | – (Lauf `kc_tag_p1`) |
| `validation/palm/cdf_lesen.py`, `karte_bodenschnitt.py`, `messreihe/` | Auswertung, Messreihe des Oberflächenmodus | – |
| `scripts/literatur.py`, `scripts/pruefe_dokumentation.py` | Literaturliste aus `literatur.bib`; Prüfung von Kennungen und Verweisen | – |

Tests: `cd core && python3 -m unittest discover -s tests -v`. Sie brauchen nur
numpy. Stand 11.11.2026: 23 Tests, alle bestanden.

## 2. Externe Programme (außerhalb des Repos)

| Programm | Version | Ort | Eingriffe |
|---|---|---|---|
| PALM | 25.10.1, Commit `d0c15822` | Quelle `~/dev/_palm_src`, Build `~/dev/_palm_build`, Läufe `~/dev/_palm_runs` | keine; Build mit `CMAKE_POLICY_VERSION_MINIMUM=3.5` (CMake 4) |
| PALM-meteo | Version aus PALM 25.10.1 (`packages/dynamic_driver/palm_meteo`), installiert als `0+palm25.10.1` | `~/dev/_palm_meteo` mit `.venv` | zwei Patches, siehe unten |
| PALM-meteo 2.8.2 (PyPI) | nur zum Vergleich entpackt | `~/dev/_palm_meteo_282` | – ; beide Fehler auch dort vorhanden |

Patches unter `~/dev/_palm_runs/patches/`:

- `palmmeteo_synthetic_interp_next_time.patch`: behebt den TypeError bei
  Zeitreihen mit mehr als zwei Zeitpunkten.
- `palmmeteo_setup_stretch_wie_palm.patch`: Beginn der Streckung wie in PALM
  (`init_grid.f90`).
- `ISSUE_palmmeteo_entwurf.md`: Entwurf der Meldung an die Entwickler, nicht eingereicht.

Installation von PALM-meteo (Kopie aus dem PALM-Baum, ohne Git):

```bash
cp -r ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/dynamic_driver/palm_meteo ~/dev/_palm_meteo
cd ~/dev/_palm_meteo && python3 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip
SETUPTOOLS_SCM_PRETEND_VERSION=0+palm25.10.1 pip install -e .
# danach die beiden Patches einspielen (patch -p0 im Ordner palmmeteo_stdplugins)
```

PALM-Code (GPLv3) und PALM-meteo (GPL-3.0) bleiben außerhalb des Repos
([ADR 0002](adr/0002-palm-vorrang.md)).

## 3. Ablauf eines LES-Tagesfalls

```text
statischer Treiber (Legacy-Szene)          SimpleForcing (Tmin/Tmax, rH, Wind)
            │                                        │
            ▼                                        ▼
  fall_bauen.py ── Puffer, crs, Gitter (domain.py) ── synthetic_yaml (antrieb.py)
            │                                        │
            ├── INPUT/<fall>_static                  └── <fall>.yaml
            ├── INPUT/<fall>_p3d                              │
            └── <fall>_kern.npy                               ▼
                                                     pmeteo  →  INPUT/<fall>_dynamic
                                      │
                                      ▼
                    palmrun -c gfortran_default -r <fall> -a "d3#" -X 8
```

```bash
cd ~/dev/_palm_meteo && . .venv/bin/activate
python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
  --quelle ~/dev/_palm_runs/JOBS/kc_les_0721/INPUT/kc_les_0721_static \
  --jobs ~/dev/_palm_runs/JOBS --fall kc_tag_p1 --stufe 1
pmeteo -c ~/dev/_palm_runs/JOBS/kc_tag_p1/kc_tag_p1.yaml
cd ~/dev/_palm_runs
palmrun -c gfortran_default -r kc_tag_p1 -a "d3#" -X 8 -v -z < /dev/null > kc_tag_p1.log 2>&1
```

Optionen von `fall_bauen.py`:

- `--stufe 1|2|3`: Puffer 1/1/0,5, 2/3/1 oder 5/10/2,5 · h_max;
- `--tag`, `--von`, `--bis`: LES-Fenster in Ortszeit, Vorgabe 8–18 Uhr;
- `--utc-versatz`: Vorgabe 2 (MESZ);
- `--ohne-winddamp`.

## 4. Stand der Läufe

| Lauf | Zweck | Ergebnis |
|---|---|---|
| `kc_meteo_tag` | PALM-meteo `synthetic` mit stündlichem Tagesgang | nach Patch fehlerfrei; Θ, q und u am Rand geprüft (u unter 7 m durch `winddamp` gedämpft) |
| `kc_tag_p1` (30 min LES ab 08 Uhr) | erster LES-Tagesfall, Puffer Stufe 1, 136 × 120 × 56 | läuft: Treiber angenommen (kein DRV0005), Vorlauf 24 h in rund 2 min, Zeitschritt 0,24–0,29 s, Divergenz um 4·10⁻⁴; Warnungen siehe Methode Abschnitt 9. Lief noch mit ny = 120, die Rundung ist inzwischen korrigiert |

## 5. Bekannte Lücken

- Puffer-Testreihe, Lauf ohne `winddamp`, Laufzeit eines vollen Tages.
- Sonnensegel im statischen Treiber, Szenarioverwaltung, GUI.
- Helios-Import (`palm_treiber.py` + `domain.mit_puffer`) noch nicht im LES-Ablauf.
- Treiber für den Oberflächenmodus mit Wetterzeitreihe (Eingriff in PALM), zurückgestellt.

## 6. Vergleichslauf Puffer (Stand 11.11.2026, 10:30)

- Start: `validation/palm/les_tag/vergleich_starten.sh` baut `kc_tag_v1` (Stufe 1) und `kc_tag_v2` (Stufe 2) mit LES von 12–13 Uhr und rechnet beide nacheinander.
- Auswertung: `validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS`. Sie vergleicht im Kern Θ, Windbetrag (1,5 m, Mittel über das letzte Intervall), T_mrt und UTCI (BIO) mit den Schwellen 0,2 K, 0,1 m/s, 1 K und 1 K (Projektentscheidung).
- Der erste Startversuch brach ab. Ursache war ein Fehler in `fall_bauen.py`: Die Hilfsvariable der Rundungsschleife hieß wie der Ausgabepfad und überschrieb ihn, sodass der Treiber unter dem Namen der Punktzahl (z. B. `120`) ins aktuelle Verzeichnis geschrieben wurde. Behoben.
- Ausgabenamen: In der Datei `*_av_xy` heißen die Mittelwerte `theta_xy`, `u_xy`, `v_xy`, ohne den Zusatz `_av`.
- `kc_tag_v1` (Stufe 1, LES 12–13 Uhr) ist fertig: über die ganze Stunde stabil, Zeitschritt um 0,24 s, maximale Geschwindigkeiten unter 4 m/s. Die Ergebnisse sind laut Sichtprüfung des Projektleiters plausibel. Der Lauf war etwa 12 % schneller als nach `kc_tag_p1` erwartet. `kc_tag_v2` (Stufe 2) folgt automatisch.
- Puffervergleich ausgewertet: Stufe 1 reicht, alle Kernmittel unter den Schwellen. Bericht: [validation/ergebnisse/2026-11-11_puffervergleich](../validation/ergebnisse/2026-11-11_puffervergleich/bericht.md).
- **Vorbereitet (11.11.2026, 13:25):** `validation/palm/les_tag/lauf12_starten.sh` rechnet nacheinander:
  - `kc_ofl_v1`: Oberflächenmodus-Referenz zu `kc_tag_v1` mit gleichem statischem Treiber und Tag, Spinup-Sinus 28 ± 7 °C, Wind fest 2 m/s, Boden 301,15 K und 0,25 wie im Treiber, Ende 13 Uhr MESZ;
  - `kc_tag_v1_ow`: wie `kc_tag_v1`, aber ohne `winddamp`.
  - Wenn beide fertig sind, legt das Skript `~/dev/_palm_runs/LAUF12_FERTIG` an.
  - Danach folgt separat der Tageslauf `kc_tag_tag` (08–18 Uhr). Ob er mit oder ohne `winddamp` rechnet, entscheidet `kc_tag_v1_ow`.
