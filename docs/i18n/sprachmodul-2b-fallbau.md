# Sprachmodul, Meldungen: Bereich `msg.case_build.*` (Prüfbogen 2)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), Abschnitt B. Gelesen wurden die Dateien
vollständig, nicht nur die Fundstellen aus [meldungsliste.csv](meldungsliste.csv): `core/klimacheck_core/standort.py`,
`domain.py`, `palm_treiber.py`, `palm_baum.py`, `vegetation.py`, `referenzzustand.py`, `materialbestand.py`.
`vegetation.py` hat keine Meldungen. Zwei Stellen fehlen im Inventar, weil sie in einer Hinweisliste stehen und die
Spracherkennung sie übersieht (`standort.py` Z. 98 und 138); sie sind unten mit „Nachzügler“ markiert.

**Erreichbarkeit:** Fallbau (`fall_bauen.py`, aus der Oberfläche gestartet), Standortpaket lesen (`speicher.py`,
`plan.py`, `export.py`) und Modellexport (`server.py` → `modellexport.py` → `referenzzustand.py`) laufen über den Server;
deren Meldungen werden Codes. Nur über Werkzeuge erreichbar sind `materialbestand.aufteilen` (Aufruf allein aus
`scripts/materialdatenbank_extrahieren.py`) und der `TypeError` in `referenzzustand._kanonisch` (Programmfehler); dort
gilt die Regel für Schicht 5b: englischer Text im Code, kein Modulschlüssel.

**Laufende Nummern** beginnen bei 1 (Runde 1). `standort.pruefe` zählt Bäume heute ab 0 (`enumerate`, Z. 153, 160);
`tree_number` ist künftig `i + 1`. In der Anzeige wird aus „Baum 0“ also „Baum 1“ (entschieden 22.11.).
Rasterindizes (z. B. `subset` in C) bleiben 0-basiert.

**Sammelmeldungen** (`site_package_unusable`, `greening_unusable`, `site_unresolvable`): `findings` ist eine Liste
verschachtelter Meldungsobjekte. Die Anzeige rendert jeden Befund in der gewählten Sprache und gibt die Liste lesbar aus:
in der Oberfläche als Aufzählung unter dem Satz der Sammelmeldung, im Text der HTTP-Antwort (`detail`, `message.text`)
mit einer eingerückten Zeile je Befund wie heute (`"\n  "`). Das Protokoll bleibt beim JSONL-Vertrag: ein Ereignis, eine
JSON-Zeile, darin `code` und `params.findings` als strukturierte Liste; die Protokollansicht kann jeden Befund auf einer
eigenen Zeile darstellen. Rohe Objekte oder die Python-Darstellung einer Liste erscheinen nirgends;
`message.params.findings` bleibt für Aufrufer strukturiert.

## Umsetzung und Abnahme

Das Fallbau-Skript gibt bei einem Fachfehler zusätzlich zum Logtext eine
mit `KLIMACHECK_MELDUNG` markierte JSON-Zeile aus. Der Web-Einzelbau liest die
Zeile aus der Prozessausgabe. Batchstatus und Pipeline lesen sie bei einem
Bauabbruch aus `fall_bauen.log`. Die Oberfläche erhält den lokalisierten
Text und öffentliche Parameter. Ein Fehler ohne strukturierte Meldung
liefert die allgemeine Fallbaumeldung. Technische Details stehen im Log.

Die Abnahme löst mit einem synthetischen Standortpaket zwei Rasterbefunde im
echten Bauprozess aus. Der Einzelweg und der erzeugte Batch-Schritt liefern
dieselben strukturierten Befunde. Die Texte wurden in DE und EN geprüft.
Eine Laufzeitmeldung für fehlendes palm_csd wurde über die Prozessgrenze
geprüft, einschließlich HTTP 500 und des internen Pfads im Protokoll.
[API-Abnahme](../../web/tests/test_profile.py)

## A. Prüfung des Standortpakets (`standort.pruefe`, Hinweisliste)

Die Befunde werden gesammelt und gemeinsam ausgelöst: im Fallbau als `site_package_unusable` (D), im Modellexport als
`site_unresolvable` (E). In 1.1 ist jeder Befund selbst `{code, params}`; die Sammelmeldung trägt sie als Liste.
Die Befunde stehen außerdem in `puffer.treiber.befunde` jedes Falls; in allen 25 Fällen des Datenordners ist die Liste
leer, es gibt also keinen Altbestand.

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 98 | {name}: Form {a.shape} statt {form} (Nachzügler) | `msg.case_build.raster_shape_mismatch` | `raster`, `shape`, `expected_shape` | |
| 100 | veg_typ und veg_hoehe nur gemeinsam | `msg.case_build.vegetation_type_height_pair` | – | |
| 106 | Ungültiges Kronenvolumen im Standortpaket | `msg.case_build.canopy_volume_invalid` | `diagnostic_detail` nur Protokoll | |
| 105 | gebaeude_hoehe enthält NaN | `msg.case_build.building_height_nan` | – | |
| 107 | {n} Gebäudezellen mit Bodenmaterial (erwartet Code 0) | `msg.case_build.building_cells_with_ground_material` | `cell_count` | |
| 111 | Paket-Materialcodes überschneiden den Katalog: {doppelt} | `msg.case_build.package_codes_overlap_catalog` | `codes` (Liste) | |
| 119 | {name}: Codes ohne Gebäudesatz in materialien: {fehlt} | `msg.case_build.building_codes_without_set` | `raster`, `codes` | |
| 121 | {name}: {n} Zellen ohne Gebäude (Wand-, Dachcode) | `msg.case_build.building_material_outside_buildings` | `raster`, `cell_count` | |
| 150 | {name}: {n} Zellen ohne Gebäude (Begrünung) | `msg.case_build.greening_outside_buildings` | `raster`, `cell_count` | |
| 124 | {n} Zellen ohne Gebäude und ohne Material (Code 0) | `msg.case_build.cells_without_material` | `cell_count` | |
| 127 | Materialcodes nicht im Katalog {version}: {unbekannt} | `msg.case_build.material_codes_unknown` | `catalog_version`, `codes` | |
| 129 | Paket nennt Katalog {a}, geladen ist {b} | `msg.case_build.catalog_version_mismatch` | `package_version`, `loaded_version` | |
| 131 | herkunft enthält Werte außer 1, 2, 3 | `msg.case_build.provenance_values_invalid` | `allowed` = [1, 2, 3] | |
| 134 | veg_typ enthält Werte außer 0, 1, 2, 3 | `msg.case_build.vegetation_type_values_invalid` | `allowed` = [0, 1, 2, 3] | |
| 136 | Bestandszellen (veg_typ 3) ohne LAI (veg_lai) | `msg.case_build.stand_cells_without_lai` | – | |
| 138 | veg_lad negativ (Nachzügler) | `msg.case_build.lad_negative` | – | |
| 140 | {n} Vegetationszellen ohne Höhe | `msg.case_build.vegetation_cells_without_height` | `cell_count` | |
| 142 | {n} Vegetationszellen auf Gebäuden | `msg.case_build.vegetation_cells_on_buildings` | `cell_count` | |
| 148 | {name}: Anteile außerhalb 0–1 | `msg.case_build.greening_fraction_out_of_range` | `raster` | |
| 152 | gruen_dach_art: nur 1 (intensiv) oder 2 (extensiv) | `msg.case_build.green_roof_kind_invalid` | – | |
| 155 | PALM-Baum {i}: gattung, x, y nötig | `msg.case_build.palm_tree_fields_missing` | `tree_number` (neu: `fields`, die fehlenden) | |
| 158 | PALM-Baum {i}: Maße müssen > 0 sein | `msg.case_build.palm_tree_dimensions_not_positive` | `tree_number` | |
| 163 | Baum {i} ({x:.1f}, {y:.1f}): fehlende Angaben {fehlt} – wird nicht ergänzt | `msg.case_build.tree_incomplete` | `tree_number`, `x_m`, `y_m`, `fields` (Feldcodes `tree.height_m` usw., Anzeige über Schicht 4) | |
| 166 | Baum {i}: unplausible Maße (Höhe, Ansatz, Radius) | `msg.case_build.tree_dimensions_implausible` | `tree_number`, `height_m`, `crown_base_height_m`, `crown_radius_m` | |
| 168 | Baum {i}: Dichteklasse {dichte!r} unbekannt | `msg.case_build.tree_density_unknown` | `tree_number`, `density` | |

Z. 121 und 150 lauten gleich, prüfen aber Verschiedenes (Gebäudematerial gegen Begrünung): getrennte Codes (B8).
Z. 148 ist kein `msg.common.out_of_range`: Der Parameter ist ein Raster, kein Feld, und die Grenzen sind fest (B2).

## B. Raster des Standortpakets (`standort.lade_paket`, innere Funktion `raster`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 198 | {name}: Raster passt nicht zu Zellgröße {zelle_m} m und Drehung {drehung}° | `msg.case_build.raster_grid_mismatch` | `raster`, `cell_size_m`, `rotation_deg` | |
| 202 | {name}: CRS EPSG:{epsg}, Paket verlangt EPSG:{soll} | `msg.case_build.raster_crs_mismatch` | `raster`, `epsg`, `expected_epsg` | |
| 206 | {name}: Ursprung ({c}, {f}) weicht von {bezug} ({c}, {f}) ab; Raster wären gegeneinander verschoben | `msg.case_build.raster_origin_mismatch` | `raster`, `origin_x`, `origin_y`, `reference_raster`, `reference_origin_x`, `reference_origin_y` (Koordinaten im CRS des Pakets) | |
| 300 | nur Höhen über Grund (`hoehenbezug`) | kein Meldungstext: Wertcode `height_reference: "above_ground_only"` (Prüfbogen 1, E) | – | |

## C. Rechengitter (`domain.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 75 | Streckfaktor über 1,12 (PALM-Doku: Diskretisierungsfehler) | `msg.case_build.stretch_factor_too_large` | `max` = 1.12 (neu: `stretch_factor`) | |
| 89 | Höhenstufen PALM und PALM-meteo weichen ab (DRV0005) | `msg.case_build.vertical_levels_mismatch_palm_meteo` | – (`RuntimeError`, HTTP 500) | |
| 153 | Ausschnitt {[z0, z1, s0, s1]} außerhalb des Rasters {form} | `msg.case_build.subset_outside_raster` | `subset` (Zeilen und Spalten, 0-basiert wie Rasterindizes), `shape` | |

## D. PALM-Treiber und Bäume (`palm_treiber.py`, `palm_baum.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| treiber 398 | Standortpaket nicht verwendbar: + Befundliste | `msg.case_build.site_package_unusable` | `findings` (Liste von `{code, params}` aus A) | |
| treiber 79 | Fassadengrün EG/OG: {n} Zellen über 1 − Fensteranteil | `msg.case_build.facade_greening_exceeds_wall` | `floor` (`ground`, `upper`; Benennung und Codes wie Runde 8, `both` kommt im Einzelbefund nicht vor), `cell_count` | |
| treiber 90 | Dachgrün: {n} Zellen über 1 − Fensteranteil (Glasdach) | `msg.case_build.roof_greening_exceeds_roof` | `cell_count` | |
| treiber 481 | Begrünung nicht verwendbar: + Befundliste | `msg.case_build.greening_unusable` | `findings` (Liste aus Z. 79, 90) | |
| treiber 182 | Gründach auf Metalldach, aber kein Dachsatz mit unkritischer Außenschicht im Paket | `msg.case_build.green_roof_no_suitable_roof_set` | – | |
| treiber 195 | Gründach auf Dachsatz … Dachschichten unter Grün aus Satz … (Modellanpassung) | `msg.case_build.green_roof_substructure_replaced` | `set`, `set_name`, `cell_count`, `outer_conductance_w_m2k`, `conductance_max_w_m2k`, `replacement_set`, `replacement_name`, `replacement_conductance_w_m2k` | |
| treiber 597 | PALM begrenzt die Rauigkeit: … (Modellanpassung) | `msg.case_build.roughness_limited` | `vegetation_type`, `cell_count`, `z0_m`, `z0_palm_m`, `limit_m`, `dz_m` | |
| treiber 596 | Zusatz „(Wert bleibt gleich; PALM prüft mit >=)“, wenn z0 schon auf der Grenze liegt | `msg.case_build.roughness_limited_unchanged` (eigene Vorlage, da die Grammatik keine Bedingungen kennt) | `vegetation_type`, `cell_count`, `z0_m`, `z0_palm_m`, `limit_m`, `dz_m` | |
| treiber 249 | Bodensatz {code}: {n} Schichten, PALM verlangt {NZ_SOIL} | `msg.case_build.soil_set_layer_count` | `code`, `layer_count`, `required_count` | |
| treiber 280 | Gebäudesatz {code}: {n} Schichten, PALM verlangt {NZW} | `msg.case_build.building_set_layer_count` | `code`, `layer_count`, `required_count` | |
| treiber 291 | Gebäudesatz {code}: {n} Fensterschichten, PALM verlangt {NZW} | `msg.case_build.building_set_window_layer_count` | `code`, `layer_count`, `required_count` | |
| treiber 368 | pavement_type {t}: kein PALM-Belagaufbau in der Materialdatenbank | `msg.case_build.pavement_build_up_missing` | `pavement_type` | |
| treiber 376 | pavement_type {t}: Belagaufbau ohne Schichten | `msg.case_build.pavement_build_up_empty` | `pavement_type` | |
| baum 36 | palm_csd nicht gefunden unter {pfad} (KC_PALM_CSD setzen) | `msg.case_build.palm_csd_not_found` | `env_var` = `KC_PALM_CSD`; `path` nur Protokoll (`RuntimeError`, HTTP 500; Detailtiefe siehe unten) | |
| baum 70 | Gattung {g!r} nicht in palm_csd tree_defaults | `msg.case_build.genus_not_in_palm_csd` | `genus` | |
| baum 84–88 | „Maßnahme“, „Baumbibliothek (…)“, „palm_csd tree_defaults.csv“ | kein Meldungstext: Herkunft je Parameter `{source, reference}` (Prüfbogen 1, E) | – | |
| baum 105 | PALM-Baum bei ({x}, {y}) außerhalb des Gebiets | `msg.case_build.palm_tree_outside_domain` | `x_m`, `y_m` | |

**Detailtiefe bei `palm_csd_not_found` (HTTP 500):** Heute steht der vollständige lokale Pfad im 500-Text
(`server.py` Z. 344–346 gibt `str(e)` als `detail` zurück). Künftig: `path` erscheint **nirgends im HTTP-Payload**, weder in
`detail` noch in `message.text` noch in `message.params`; der Server entfernt den Parameter, bevor er antwortet. Der
Text nennt nur, dass palm_csd auf dem Server nicht eingerichtet ist, und die Variable `KC_PALM_CSD` (die Vorlage
verwendet `{path}` nicht). Nur das Serverprotokoll (`protokoll/web.jsonl`, Ereignis `fehler`) speichert Code und alle
Parameter, also auch den vollständigen lokalen Pfad. Dieselbe Regel gilt für jede Meldung mit Serverpfad: Solche
Parameter sind in der Meldungsdefinition als nur fürs Protokoll gekennzeichnet, und ein Test prüft, dass sie in keiner
HTTP-Antwort stehen. Ein `TypeError` oder anderer
Programmfehler auf einem Serverpfad bleibt interne Diagnose: im Protokoll mit Text, beim Aufrufer die allgemeine
500-Meldung.

**Name der Vegetationsklasse in Z. 597:** Heute steht ein deutscher Name aus der Tabelle des Fallbaus im Text
(`namen`, sonst „vegetation_type {t}“). In 1.1 trägt die Meldung nur `vegetation_type`; der Name kommt bei der Ausgabe
aus dem Modul (`value.vegetation_type.<n>`, Bogen der Beschriftungen); für eine Klasse ohne Schlüssel erscheint
der numerische Code. Beide Vorlagen (Z. 596, 597) haben denselben Parametervertrag (entschieden 22.11.).

## E. Modellexport, Referenzzustand (`referenzzustand.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 157 | Standort nicht auflösbar: + Befundliste | `msg.case_build.site_unresolvable` | `findings` (Liste aus A) | |
| 48 | {name}: nur endliche numerische Rasterwerte erlaubt | `msg.case_build.raster_values_not_finite` | `raster` | |
| 89 | Materialreferenz fehlt: {ident} | `msg.case_build.material_reference_missing` | `reference` | |
| 112 | {key}: Katalog und Materialbestand haben andere Modellzuordnungen | `msg.case_build.catalog_mapping_differs` | `material` | |
| 123 | {key}: Katalog und Materialbestand haben andere Parameterüberschreibungen | `msg.case_build.catalog_parameters_differ` | `material` | |
| 136 | Pflanzengattung fehlt im Materialbestand: {gattung} | `msg.case_build.genus_missing_in_material_db` | `genus` | |
| 28 | Kein JSON-Wert: {typ} | englisch im Code, kein Schlüssel (`TypeError`, Programmfehler) | – | |
| 178 | `laufbloecke_pruefstatus`: „Originalkonfigurationen; physikalische Vollständigkeit nicht geprüft“ | Wertcode `original_configurations_not_checked`, Anzeige `reference_state.run_blocks_status.<code>` | – | |
| 180–182 | `grenzen`: drei feste Sätze | Wertcodes `no_complete_run_state`, `no_downstream_adjustments`, `no_independent_validation`, Anzeige `reference_state.limitation.<code>` | – | |
| 124, 129 | `ursprung`: „Katalog“, „Paket“ (kurz, vom Inventar nicht erfasst) | Wertcodes `catalog`, `package` | – | |

**Prüfsumme:** Die Felder von Z. 178–182 und `ursprung` gehen in die Prüfsumme des Referenzzustands ein (`_kanonisch`).
Mit Codes wird die Prüfsumme sprachunabhängig; jeder Referenzzustand aus 1.0 bekommt dadurch aber eine andere Summe.
Im Datenordner liegt kein gespeicherter Referenzzustand (gesucht nach `laufbloecke_pruefstatus`), es ist also nichts
umzurechnen. Entschieden 22.11.: stabile Wertcodes in die Prüfsumme. Beim Umbau wird der Wechsel der kanonischen
Darstellung in `docs/referenz-exportpruefung.md` und im CHANGELOG von 1.1 dokumentiert: Ein Zustand aus 1.0 und derselbe
fachliche Zustand aus 1.1 können verschiedene Summen haben; die Summe belegt Gleichheit nur innerhalb einer Fassung.

## F. Materialbestand (`materialbestand.py`)

| Z. | Text heute | Behandlung | Parameter | OK? |
|---:|---|---|---|---|
| 116 | Kennungen in beiden Teilen: {doppelt[:5]} | `msg.case_build.material_db_ids_in_both_parts` (erreichbar über `laden()` im Fallbau) | `ids` (die ersten 5), `id_count` (neu, Gesamtzahl) | |
| 97, 99, 103 | Offener Teil: … (Aufteilen in offenen und lokalen Teil) | englisch im Code (nur `scripts/materialdatenbank_extrahieren.py`) | – | |
| 77 | `hinweis` im lokalen Teil („ENVI-met-Datenbankinhalte; nicht weitergeben …“) | Schicht 6: Hinweis der Datei, Sprachobjekt `{"de": …}` wie die übrigen Belegtexte | – | |

## G. Altbestand `palm_anpassungen` (Meldungsfeld aus Prüfbogen 1, E)

Neun Texte in acht Fällen, alle eindeutig einer Vorlage zugeordnet. Die Parameter kommen aus dem gespeicherten Kontext
desselben Falls, mit **einer Ausnahme:** `conductance_max_w_m2k` der Gründachvorlage steht nicht im Fall (heute die
Konstante `GRUEN_LEITWERT_MAX` = 100 im Code) und wird aus dem Alttext gelesen.

| Vorlage | Fälle, Texte | Quelle der Parameter |
|---|---|---|
| Z. 597 `roughness_limited` / `roughness_limited_unchanged` | 7 Fälle, je 1 Text, je 1 Eintrag | `puffer.treiber.rauigkeit_begrenzt[]` (`vegetation_type`, `name`, `zellen`, `z0_m`, `z0_palm_m`, `grenze_m`), `gitter.dz` aus dem Fall; die Vorlage folgt aus `z0_palm_m == z0_m` |
| Z. 195 `green_roof_substructure_replaced` | 1 Fall (`kc_liebig_ist_3`), 2 Texte, 2 Einträge (Dachsatz 7 und 9) | `puffer.treiber.paket_materialien.gruendach_unterbau[]`; Ausnahme `conductance_max_w_m2k` aus dem Text |

**Zuordnung Text → Eintrag:** nicht über die Reihenfolge, sondern über einen Schlüssel, der innerhalb des Falls
eindeutig sein muss.
- Rauigkeit: Der Alttext lautet `PALM begrenzt die Rauigkeit: {name} (vegetation_type {n}), …`. Die Klammer mit der
  Nummer steht immer dort; `{name}` ist der deutsche Klassenname oder, ohne Namen, ebenfalls `vegetation_type {n}`
  (Rückfall, Z. 585). Gelesen wird die Nummer aus der Klammer; der Name wird gegen den Namen im Eintrag geprüft, in
  beiden Formen. Eindeutig sein muss `vegetation_type` unter den Einträgen von `rauigkeit_begrenzt` des Falls.
- Gründach: Schlüssel ist der Dachsatzcode aus `Dachsatz {satz}`; eindeutig sein muss er unter den Einträgen von
  `gruendach_unterbau` des Falls. `kc_liebig_ist_3` hat zwei Einträge mit den Codes 7 und 9: eindeutig.
Passt ein Text zu keinem oder zu mehr als einem Eintrag, bleibt er `legacy_text`.

**Gegenprobe:** Aus den gespeicherten Werten wird der Alttext mit derselben Vorlage und denselben Formaten neu erzeugt,
die 1.0 verwendet hat (`palm_treiber.rauigkeit_text` bzw. `gruendach_text`: gespeicherte Werte unverändert über `str()`,
`dz` und `GRUEN_LEITWERT_MAX` mit `:g`). Stimmt der erzeugte Text zeichengenau mit dem gespeicherten überein, gilt die
Zuordnung; sonst bleibt der Text `legacy_text`. Für das Gründach wird `conductance_max_w_m2k` dabei aus dem Alttext
eingesetzt (Ausnahme oben).

Probe am Datenordner (22.11.2026, mit `rauigkeit_text` und `gruendach_text` aus `palm_treiber.py`): alle 9 Alttexte
zeichengenau neu erzeugt, keiner abweichend.

## Zusammenfassung

| | Anzahl |
|---|---:|
| Meldungscodes `msg.case_build.*` | 53 |
| davon mit neuen Parametern | 3 (Standort Z. 155 `fields`, Domain Z. 75 `stretch_factor`, Materialbestand Z. 116 `id_count`); Treiber Z. 79 macht EG/OG zum Parameter `floor` |
| Wertcodes statt Text (Höhenbezug, Herkunft, Referenzzustand, `ursprung`) | 4 Stellen |
| englisch im Code (Werkzeug, Programmfehler) | 4 |
| Schicht 6 | 1 |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Baumnummer ab 1 als `tree_number`; Rasterindizes bleiben 0-basiert.
2. Rauigkeit: zwei Vorlagen mit demselben Parametervertrag; Vegetationsname aus `value.vegetation_type.<n>`, sonst Code.
3. Referenzzustand: stabile Wertcodes in der Prüfsumme; Wechsel der kanonischen Darstellung dokumentieren; keine
   Bestandsmigration.
4. `materialbestand.aufteilen` englisch im Code (nur Entwicklerwerkzeug); Programmfehler auf Serverpfaden interne
   Diagnose, beim Aufrufer allgemeine 500-Meldung.
5. Fassadengrün: Parameter `floor` mit `ground`, `upper` (Runde 8).
6. Sammelmeldungen: Befunde einzeln in der gewählten Sprache gerendert, lesbar als Liste ausgegeben.
7. Detailtiefe: Lokale Pfade bleiben ausschließlich im Serverprotokoll. Die gesamte HTTP-Antwort bleibt frei davon.

## H. Wassertemperatur (`fall_bauen.py`, 05.12.2026)

Festlegung des Projektleiters 05.12.2026: nie stillschweigend PALMs Vorgabe 283 K (9,85 °C) für jeden Wasserkörper.
Reihenfolge: Eingabe im Assistenten bzw. `--wasser-temperatur`, Messreihe (Tagesmittel `wasser_c`), Meteo-Profil
`wasser_t`, Standortwert `wasser_t`, sonst Annahme nach meteorologischer Jahreszeit des Datums
(`klimacheck_core.antrieb.wasser_annahme`): Winter 4 °C, Frühjahr 9,85 °C (PALM-Vorgabe), Sommer 19 °C, Herbst
(19 − 9,85)/2 + 9,85 = 14,43 °C. Der Assistent zeigt das Feld „Wassertemperatur“ sichtbar und belegt es mit diesem
Wert vor (nicht bei Messreihen). Der Fallbericht hält Wert und Quelle fest (`bericht.wasser.quelle`: `vorgabe`,
`messreihe`, `meteo_profil`, `standort`, `annahme_<jahreszeit>`). Ableitung aus dem Wetterprofil (Stufe B) offen.

Kein neuer Meldungstext: Mit der Jahreszeitenannahme gibt es immer einen Wert; die frühere Abbruchmeldung
(fester deutscher Text in `fall_bauen.py`) entfällt.
