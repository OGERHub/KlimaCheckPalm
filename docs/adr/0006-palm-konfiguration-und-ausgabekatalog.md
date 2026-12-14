# ADR 0006 – PALM-Konfiguration, Kataloge, Ausgabe und Materialdatenbank

**Datum:** 2026-12-06 · **Status:** angenommen, Umsetzung in 0.2.0 (Zweig `feat/palm-konfiguration`) ·
**Entscheidung:** Projektleiter

Ergänzt [ADR 0004](0004-vollstaendige-3d-ausgabe.md). Siehe [Entscheidungsindex](../../DECISIONS.md).

## Anlass

ADR 0004 sollte nach der Begründung des Projektleiters vom 16.11.2026 verhindern, dass bereits gerechnete
Information verloren geht („beim Preis der Rechenzeit nicht sinnvoll, die vollen 3D-Daten wegzuschmeißen“). Umgesetzt
wurde die Speicherung von `u`, `v`, `w`, `theta` und `q` samt Zeitmitteln über die volle Domain. Alle übrigen
PALM-Größen blieben ungespeichert: Turbulenz und Druck, Strahlung und mittlere Strahlungstemperatur in 3D, Wand-
und Dachtemperaturen, Vegetation (Blattflächendichte, Transpiration, Wärmeeintrag), Bodenfeuchte. Für die Fragen,
die MOF (Wald, Saftfluss) und Liebig (Straßenraum, Klimaanpassung) aufwerfen, sind gerade diese Größen nötig.

Die Prüfung am 06.12.2026 zeigte außerdem: Welche Größen PALM annimmt, hängt von der Modellkonfiguration des Falls
ab, und diese Abhängigkeiten stecken heute in festen Namelist-Vorlagen von `fall_bauen`. Der einfache Weg (Hitze,
UTCI, Karten) reicht für Schülerlabor und erste Szenarien; MOF und Liebig zeigen, dass ein vollwertiges PALM-Setup
gebraucht wird. Beim Nachlesen fiel zudem auf, dass die Materialdatenbank eine Abschrift von Katalog und Code ist
und nicht deren Quelle.

## Grundsätze

- **Das Vorhandene bleibt.** Der einfache Fall läuft weiter wie bisher; alte Läufe bleiben lesbar. Die Läufe werden
  mit der neuen Ausgabe neu gerechnet, danach gilt ein klarer Schnitt.
- **Rechnen ist teurer als Speichern** (ohne Hochleistungsrechner): Speicher wird über den Schnitt auf den
  Auswertekern gespart, nicht über das Weglassen von Größen.
- **Nichts fällt still weg.** Was der Fallbau auslässt, ändert oder annimmt, steht im Fallbericht.
- **Die Doku wird je Schritt mitgebaut** (Code, Tests, Doku, Prüfbogen gemeinsam).

## Entscheidung

1. **`fall_bauen` universell und kaskadiert.** Der Fallbau kann am Ende jeden Namelist-Eintrag setzen. Damit
   Nutzer nicht untergehen, gibt es drei Stufen:
   - **Stufe 1, einfach:** Oberflächenmodus, LES, RANS wie bisher.
   - **Stufe 2:** LES mit der jeweils sinnvollen Physik.
   - **Stufe 3, Experte:** freie Konfiguration aus dem Parameterkatalog oder Einlesen selbst geschriebener
     Namelists; der Fallbau prüft sie gegen den Katalog und hält sie im Fallrezept fest.
2. **Modellkonfiguration ausdrücklich.** Jeder Fall hält fest, welche PALM-Module er nutzt (LES-Kern,
   Landoberfläche, Stadtoberfläche, Strahlungstransfer, Pflanzen, Biometeorologie). Die Konfiguration steht im
   Fallrezept. Wolkenphysik bleibt aus: KlimaCheck kommt von der Hitzefrage.
3. **Kataloge als Referenz, Standardfälle als Einstieg.** Referenz sind die Dokumentationsdatenbanken der
   PALM-Quellen 25.10.1: Parameterkatalog aus `namelists/*.yml` (31 Namelists), Ausgabekatalog aus
   `output_quantities/output_quantities.yml` und `namelists/surface_data_output_parameters.yml`; Bedingungen aus den
   Prüfroutinen im Quelltext, fehlende Erklärungen als eigene gekennzeichnet. Den vollen Katalog stemmt niemand
   allein; gestartet wird über Standardfälle, die direkt auf dem vollen Katalog laufen:

   | Standardfall | Rechenart | Physik | Ausgabe |
   |---|---|---|---|
   | Schülerlabor | Oberfläche | wie bisher | minimal |
   | Klimaanpassung Stadt (KAM-Schulhof, Liebig) | LES | volle Physik | Standard |
   | Bestandsklima Wald (MOF) | LES | volle Physik; Bodenfeuchte als statischer Startwert aus der Messung | Standard |
   | Experte | frei | frei | frei |

   Festlegung 07.12.2026: Codes `school_lab`, `urban_adaptation`, `forest_stand`, `expert` im PALM-Parameter
   `standard_case` (`core/klimacheck_core/standardfaelle.py`). „Volle Physik“ ist die LES-Vorlage von
   `fall_bauen` ohne neue Module: Offline-Nesting mit Turbulenzgenerator, Strahlung (clear-sky oder gemessen)
   mit Reflexionen und Raytracing, Land- und Stadtoberfläche, Pflanzenmodell mit Transpiration (Kronenwiderstand
   0,15), Biometeorologie, 24 h Oberflächenvorlauf; ohne Wolkenphysik. Wald: Bodenfeuchte als statischer
   Startwert, von Hand als acht Schichtwerte (Pflicht); ohne Kronen bricht der Fallbau ab. RANS gehört zu keinem
   Standardfall. Die Vorgaben stehen nach dem Bau ausdrücklich im Fallrezept.

4. **Ausgabestufen.** **minimal** nur für Oberflächenläufe; **Standard** ist die Stadtklima-Liste mit Strömung
   und Thermik, voller Vegetation, Hitze und Mensch, vollem Boden und allen Oberflächen über das Oberflächenmodul;
   **alles** ist alles, was die Konfiguration erreichbar macht. Immer mit Kernschnitt. Ausgabeintervall
   Vorgabe **1 h**, auch außerhalb des Expertenmodus einstellbar.
5. **Auflösen im Fallbau.** `fall_bauen` verbindet Katalog und Konfiguration zur gültigen Ausgabeliste, setzt die
   nötigen Parameter (Oberflächenmodul, `mrt_nlevels`), hält PALMs Grenze von 500 `data_output`-Einträgen ein
   (`modules.f90` Z. 609) und schreibt jede Auslassung mit Grund in den Fallbericht.
6. **Tickliste.** Im Expertenmodus ist der Ausgabekatalog eine geordnete Tickliste nach Gruppen mit Kurzerklärung,
   Einheit, Form und Speicherbedarf; Knöpfe für die Stufen; nicht verfügbare Größen ausgegraut mit Grund; Zähler
   gegen die Grenze von 500. Texte über das Sprachmodul mit Prüfbogen.
7. **Ausgabeverzeichnis je Lauf.** Nach dem Lauf (im Erfolgszweig von `batch.lauf_block` nach dem letzten Teil und
   vor `FERTIG`/`ablegen`) schneidet KlimaCheck die Ausgaben waagerecht auf `Auswertekern + max(1, ⌊10 m / dx⌋)` und
   senkrecht auf `z_top_save = relief + 3 * h_max` (standortweites `h_max`, `z = 0` am tiefsten Punkt; `zs_3d` und
   `zlad` ungeschnitten; im Expertenmodus volle Höhe) zu, schreibt sie komprimiert als NetCDF4-classic und legt das
   Manifest `<fall>_ausgabe.json` an (Größen, Dateiausschnitt, SHA-256, `rtm_rad_inswdir_up`-Gebietsmaximum sowie
   kompakte Rand-/Puffer-Höhenprofile R1 je Seite N/O/S/W an Außenrand `2·dx`, Puffermitte und Kernrahmen).
   `<fall>_kern.npy` bleibt in voller Domainform erhalten (`raumbezug()` und Vorschau bleiben unverändert). Die vollen
   Dateien werden erst nach geprüfter Manifest- und Rücklesekontrolle gelöscht, außer der Forschungsfall verlangt
   „volle Domain behalten“. Alle Auswertungen (Karten, Schnitte, Berichte, Nachrechnung, QGIS- und VAPOR-Export) lesen
   den Dateiversatz über das Manifest; ältere Läufe bleiben über die bisherigen Leser lesbar.
8. **Prüfung statt Ausprobieren.** Der Ausgabetest (`validation/palm/ausgabe_test.sh`) rechnet je Standardfall
   einen kurzen Referenzlauf, darunter einen mit Bäumen (MOF oder Steinmühle), und prüft, dass PALM die aufgelöste
   Liste annimmt; Pflicht bei neuer PALM-Version und Katalogänderung.
9. **Materialdatenbank als einzige Quelle der Materialwerte.** Heute liest der Fallbau Materialwerte aus
   `materialkatalog_v0_1.json`, `baumbibliothek.json` und aus PALM-Tabellen, die in `palm_treiber.py` abgeschrieben
   sind (`ALBEDO_TYP`, `VEG_Z0`, `FENSTER_ANTEIL` u. a.); `materialdatenbank.json` ist eine Abschrift davon
   (`scripts/materialdatenbank_extrahieren.py`, Stand 17.11.) und veraltet mit jeder Code-Änderung. Künftig:
   - Katalogmaterialien, Bäume und PALM-Tabellen stehen mit Beleg in der Materialdatenbank; der Code liest sie dort
     und verdrahtet keine Materialwerte.
   - Laufparameter (Kronenwiderstand, Bodenstartwerte, Ausgabe) sind keine Materialwerte; sie gehören in den
     Parameterkatalog und das Fallrezept.
   - Das Extraktionsskript wird Importwerkzeug für bewusste Aktualisierungen (z. B. neue PALM-Version).
   - Ein Test meldet Materialwerte im Code, die nicht aus der Datenbank kommen.

   Umgesetzt 07.12.2026: `palm_treiber.py` liest Albedotypen, Vegetationsrauigkeit und Fensteranteil aus der
   Datenbank (zahlengleich zu den früheren Tabellen), `palm_baum.py` die Literaturwerte je Gattung
   (`baumbibliothek.json` entfällt), Oberfläche, Laufmappe und Hilfe die Belagswerte
   (`materialbestand.oberflaechen`; `materialien_palm.json` und `scripts/palm_materialwerte.py` entfallen). Der
   Belagkatalog bleibt eine eigene Datei mit Zuordnungen und verweist mit `db:<Kennung>#<Eigenschaft>` auf
   Projektannahmen in der Datenbank (Granitpflaster-Albedo, Kronendichteklassen). Das Extraktionsskript bereitet den
   Bestand auf und vergleicht mit `--palm` eine neue PALM-Version; der lokale ENVI-met-Teil ist entfernt.
   Test: `core/tests/test_materialwerte_im_code.py`.
10. **Eigene Physik offenlegen.** Was KlimaCheck selbst annimmt, umrechnet oder auswertet, und welche PALM-Grenzen
    es übernimmt, steht in [Wo KlimaCheck selbst Physik macht](../palm/eigene-physik.md) und wird je Änderung
    mitgeführt. Erste Folge: `canopy_drag_coeff` zurück auf die PALM-Vorgabe 0,15.

## Nicht in diesem Schritt

- **Antrieb aus Feldern:** ERA5 zurückgestellt; ICON oder WRF nur, wenn die PALM-meteo-Plugins (`icon`, `wrf`) es
  ohne Eigenbau leisten, in einem eigenen Zweig. Stationen bleiben beim Plugin `synthetic`.
- **Regen:** in PALM nur über die Wolkenphysik; Version 0.3.
- **Bodenfeuchte der Kronen:** PALM rechnet die Transpiration mit fester Bodenfeuchte. In 0.2 Grenze im
  Fallbericht, PALM bleibt ungepatcht; Kopplung an die LSM-Bodenfeuchte in 0.3.

## Bisher bekannt (Ausgabetests 06.12.2026 HumF ohne Bäume, 07.12.2026 Steinmühle mit Bäumen)

| Größe | PALM-Meldung | Folge |
|---|---|---|
| `qv` | PAC0121: verlangt `bulk_cloud_model` | nur mit Wolkenphysik; ohne sie ist `q` der Wasserdampf |
| `pcm_*` | PAC0133 „illegal value“ | nur mit Pflanzenmodell (Kronenzellen) |
| `rtm_mrt*` | RAD0006: verlangt `mrt_nlevels > 0` | Fallbau setzt `mrt_nlevels = 1`, Ebene 1,1 m wie im Oberflächenmodus |
| `qsws_liq`, `qsws_soil`, `qsws_veg` im Oberflächenmodul | SDO0007 „not yet implemented in the surface output“ | als Schnitte (`*_xy`) |
| `wdir`, `wdir_10m*` | keine; SIGFPE in `doq_3d_data_averaging` (07.12.2026): `atan2(0,0)` am Boden und in Gebäudezellen, mit `-O3` über die libmvec-Vektorfassung (glibc ≥ 2.35), die bei (0,0) „invalid“ auslöst | nicht ausgeben; Windrichtung im Leser aus `u_av`/`v_av` |
| `usm_t_green_<d>` (ohne Schicht) | keine; SIGSEGV in `usm_data_output_3d` (07.12.2026): von der Prüfung angenommen (`varlist1`), in der Ausgabe nur mit Schicht, `iwl` bleibt ungesetzt | nur `usm_t_green_<k>_<d>` wie in der PALM-Doku |

Gemessen (Ausgabetest Steinmühle 07.12.2026, Gitter 176 × 184 × 81, `gfortran_parallel`, unkomprimiert):
Standard etwa 0,67 GiB je Ausgabezeit (Momentanwert und Zeitmittel), also rund 7 GB für einen Tag von 8 bis 18 Uhr bei
stündlicher Ausgabe; alles etwa 3,1 GiB je Ausgabezeit, rund 33 GB je Tag. Ein 3D-Feld braucht etwa 10 MiB je
Ausgabezeit. Kernschnitt und Komprimierung (Schritt 4) verkleinern das: Liebig (240 × 360 × 88, 07.12.2026) von 4,0 GiB
auf 0,51 GiB (13,1 %), davon Kompression allein auf 26 %. Die Stufe alles lief mittags (12 Uhr), nachts
(1 Uhr) und abends (21 Uhr Ortszeit, 20.07.) ohne Abbruch und ohne abgelehnte Größe (`ausgabe_test.sh`, `VON`/`BIS`).

## Reihenfolge der Umsetzung

Je Schritt mit Tests, Doku und Prüfbogen.

1. Parameter- und Ausgabekatalog aus den PALM-YAMLs; Stufen minimal, Standard, alles; Standardfälle;
   Konfiguration im Fallrezept.
2. Auflösen in `fall_bauen`, Fallbericht; Ausgabetest an einem Fall mit Bäumen.
3. Materialdatenbank als Quelle, Fallbau liest daraus; Test gegen verdrahtete Werte.
4. Kernschnitt, Komprimierung, Manifest nach dem Lauf. *Umgesetzt 07.12.2026 (`zuschnitt.py`, `batch.lauf_block`).*
5. Leser über das Manifest; bisherige Leser für alte Läufe. *Umgesetzt 07.12.2026 für 3D, xy und Masken; eigener
   Leser der Flächenausgabe und Windrichtung aus `u_av`/`v_av` offen.*
6. Oberfläche: Stufen, Ausgabeintervall, Tickliste im Expertenmodus, eigene Namelists.
7. VAPOR-Export.
