# Sprachmodul, Schichten 2 und 5a: Meldungen (Prüfbogen 1)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Bestandsaufnahme mit `python3 scripts/meldungsliste.py --csv docs/i18n/meldungsliste.csv --daten "$KC_DATEN"`
→ [meldungsliste.csv](meldungsliste.csv) (Datei, Zeile, Funktion, Schicht, Gruppe, Verwendung, Vorlage, Platzhalter). Gelesen per AST aus `web/klimacheck_web/*.py` und `core/klimacheck_core/*.py`. Der Bogen legt
**die Form** fest und prüft sie an einer Datei (`fallrezept.py`, Abschnitt D). Die übrigen Dateien folgen in Bögen nach
Fachbereich mit derselben Form.

## A. Bestand

| Gruppe | Schicht 2 (Server) | Schicht 5a (Kern) | Behandlung |
|---|---:|---:|---|
| Meldung (`raise`, HTTP-Fehler, Hinweisliste) | 383 | 159 | **dieser Bogen**: `{code, params}` |
| Beschriftung, Notiz, fester Hinweistext (`dict`, Zuweisung, Rückgabe) | 109 | 36 | eigener Bogen (meist Beschriftungen der Oberfläche und Herkunftsangaben) |
| Konsole, Kommandozeile | 10 | 2 | Englisch direkt im Code (Regel Plan), nicht ins Modul |
| schon in Schicht 4 (`de.json`) | 19 | – | erledigt (Rechte, Werkzeuge) |
| Berichte und Exporte (`bericht.py`, `laufmappe.py`, `export.py`) | 98 | – | Schicht 3, eigener Bogen |

542 Meldungen, davon 522 verschiedene Vorlagen, 199 mit Platzhaltern.

**Erkennung:** erweiterte Heuristik. Texte allgemein über die Spracherkennung aus `textliste.py`; die Textargumente von
`raise X("…")` und `HTTPException(detail="…")` werden davon unabhängig vollständig erfasst, sobald sie Buchstaben
enthalten (auch kurze wie „Zu kurz“). Beim Umbau wird je Datei vollständig umgestellt; ein Test prüft danach, dass
dort kein `raise` mit festem Text mehr steht. Vorlagen behalten Umwandlung und Format (`{x!r}`, `{x:.2f}`); literale
Klammern sind verdoppelt (`{{code}}`) und gelten beim Abgleich mit dem Altbestand nicht als Platzhalter.

## B. Form (entschieden 22.11.2026)

1. **Schlüssel** `msg.<bereich>.<name>`. Maßgeblich ist der fachliche Vorgang, nicht die Datei: Eine Meldung zum
   Wetterantrieb steht unter `msg.forcing.*`, auch wenn sie aus `fallrezept.py` kommt (Tabelle C).
2. **`msg.common.*`** nur, wenn Bedeutung **und** Parametervertrag übereinstimmen. Beispiel `msg.common.out_of_range`
   mit `field`, `min`, `max`: überall eingeschlossene Grenzen in der Einheit des Feldes. Wo Grenzen etwas anderes
   bedeuten (ausgeschlossen, andere Einheit, abhängig von einem anderen Wert), eigener Code im Bereich.
3. **Ausnahme mit Code:** Klasse `Meldung(ValueError)` mit `code` und typisierten `params`; `str(e)` liefert vorerst
   den bisherigen deutschen Text. `Verboten` (403) und `Konflikt` (409) werden Unterklassen und behalten ihren Status.
4. **`KeinZugang` zusammenführen:** heute zwei Klassen (`benutzer.py` Z. 31, `zugaenge.py` Z. 253); `server.py` übersetzt
   die zweite in die erste (Z. 90–91). Nach der Zusammenführung prüft ein Test die verbleibenden Aufrufpfade (Zugangsmodell 1
   entfällt, [Prüfbogen 4](sprachmodul-2d-zugang.md)): `zugaenge.anmelden`, `zugaenge.aufloesen`, `server.zuordnung_v2`
   und die Modell-2-Stellen in `benutzer.py`. Der zuständige Handler antwortet weiterhin mit HTTP 403.
5. **HTTP-Übergang:** `detail` bleibt vorerst der Text als String, damit bestehende Aufrufer (`.detail` in acht JS/HTML-
   Dateien) unverändert laufen. Zusätzlich das Feld `message: {code, params, text}`, `text` in der gewählten Sprache.
   `detail` entfällt erst, wenn alle unterstützten Aufrufer `message` lesen. Ist die eigene Oberfläche der einzige
   unterstützte Aufrufer, genügt deren Umstellung.
6. **Parameter typisiert:** Zahlen bleiben Zahlen, Listen bleiben Listen (heute `", ".join(...)` im Text), Dateinamen und
   Kennungen wörtlich. Feldcodes (z. B. `simulation.buffer_factor`) bleiben in `params`; erst bei der Ausgabe wird
   daraus der Feldtitel der gewählten Sprache (Schicht 4, `field.<…>.title`).
7. **Grenzwerte als Parameter**, wenn sie im Code als Zahl stehen (z. B. „1–80 Zeichen“ → `{max_length}`).
8. **Gleiche Bedeutung, ein Code:** abweichend formulierte Meldungen für denselben Fall zusammenlegen (in D markiert);
   verschiedene Fälle mit gleichem Text bekommen getrennte Codes.
9. **Neue Parameter** („neu:“ in D) gezielt, wo sie direkt bei der Korrektur helfen. Eine Liste fehlender Dateien nur,
   wenn die Prüfung tatsächlich alle fehlenden ermittelt.
10. **Protokoll:** `protokoll/web.jsonl` speichert künftig `code` und `params`. Alte Einträge bleiben unverändert
   (Datenschutz: nicht gelesen, nicht umgeschrieben).

## C. Bereiche (entschieden 22.11.2026)

| Bereich | Dateien | Meldungen |
|---|---|---:|
| `msg.access.*` | `benutzer.py`, `zugaenge.py`, `zugang.py`, `besuche.py`, Zugangsprüfungen in `server.py` | rund 110 |
| `msg.teaching_profile.*` | `profile.py` (ohne Rechte-Texte, die sind in Schicht 4) | 61 |
| `msg.project.*` | `speicher.py`, `ablegen.py`, `lieferung.py`, Projektteile von `server.py` | rund 60 |
| `msg.scenario.*` | `szenario.py`, `szenario_paket.py`, Szenarioteile von `server.py` | rund 35 |
| `msg.case_recipe.*` | `fallrezept.py`, `laufkennzeichnung.py` | rund 40 |
| `msg.case_build.*` | `standort.py`, `domain.py`, `palm_treiber.py`, `palm_baum.py`, `vegetation.py`, `referenzzustand.py`, `materialbestand.py` | rund 52 |
| `msg.forcing.*` | `antrieb.py`, Wetterteile von `fallrezept.py` und `speicher.py` | rund 12 |
| `msg.run.*` | `pipeline.py`, `ressourcen.py`, `laufnotiz.py`, `laufzeit.py` | rund 20 |
| `msg.batch.*` | `batch.py` | 10 |
| `msg.results.*` | `ergebnisse.py`, `schnitte.py`, `vorschau.py`, `komfort.py`, `referenzvergleich.py` | rund 36 |
| `msg.export.*` | `modellexport.py` | 15 |
| `msg.plan.*` | `plan.py` | 11 |
| `msg.news.*` | `neuigkeiten.py` | 9 |
| `msg.common.*` | gleichlautende Prüfungen aus allen Bereichen | – |

Zahlen aus dem ersten Lauf; gerundet, weil `server.py` (78) auf mehrere Bereiche verteilt wird; genau zählt der jeweilige Bogen.

## D. Probe: `core/klimacheck_core/fallrezept.py` (37 Meldungen, nach Durchsicht 1)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 30 | {name}: Felder müssen vollständig {soll} sein | `msg.case_recipe.fields_incomplete` | `section` (Abschnitt: Fallrezept, rechnung, eingaben, projekt, ausfuehrung), `expected_fields` (Liste) | |
| 36 | Unbekannte Rechenparameter im Fallrezept | `msg.case_recipe.simulation_unknown_fields` | `fields` (neu, Liste der unbekannten Felder) | |
| 41 | {k}: wahr oder falsch erforderlich | `msg.common.boolean_required` | `field` | |
| 44 | {k}: ganze Zahl erforderlich | `msg.common.integer_required` | `field` | |
| 47 | {k}: endliche Zahl erforderlich | `msg.common.finite_number_required` | `field` | |
| 53 | tag: gültiges Datum JJJJ-MM-TT erforderlich | `msg.common.date_required` | `field` (= `simulation.date`) | |
| 55 | Modus oder Pufferstufe ungültig | `msg.case_recipe.mode_or_buffer_level_invalid` | – | |
| 57 | Zeitfenster oder UTC-Versatz ungültig | `msg.case_recipe.time_window_or_utc_offset_invalid` | – | |
| 62 | {k}: außerhalb {unten} bis {oben} | `msg.common.out_of_range` | `field`, `min`, `max` | |
| 64 | kontext: Zahl erforderlich | `msg.common.number_required` | `field` (= `simulation.context_m`) | |
| 66 | minuten: größer null und höchstens das gewählte Zeitfenster | `msg.case_recipe.les_minutes_invalid` | `max_duration_min` (Länge des Zeitfensters in Minuten, im Code berechnet; Grenzwert nach B7; nicht `max_min`, das mit `min`/`max` verwechselbar wäre) | |
| 68 | Ensemble und verkürzte LES nur im LES-Modus | `msg.case_recipe.ensemble_requires_les` | – | |
| 74 | Nichtleerer Dateipfad erforderlich | `msg.common.path_required` | – | |
| 84 | Nicht unterstützte Fallrezeptversion | `msg.case_recipe.version_unsupported` | `version` (neu, angegebene Version) | |
| 86 | Fallkennung: 1–80 Buchstaben, Ziffern oder Unterstriche | `msg.case_recipe.case_id_invalid` | `max_length` = 80 | |
| 92 | Genau eine Basis und genau ein Wetterantrieb erforderlich | `msg.case_recipe.base_and_forcing_required` | – | |
| 197 | Eindeutige Basis und Wetterantrieb erforderlich | `msg.case_recipe.base_and_forcing_required` (zusammengelegt mit Z. 92) | – | |
| 94 | Szenario nur mit Standortpaket | `msg.case_recipe.scenario_requires_site_package` | – | |
| 96 | Mindestwind nur mit Messreihe | `msg.forcing.wind_min_requires_series` (Bereich nach Vorgang, [Prüfbogen 3](sprachmodul-2c-rezept-antrieb.md), A) | – | |
| 99 | Projekt-/Domain-/Szenariokennung fehlt | `msg.case_recipe.project_ids_missing` | – | |
| 102 | Domain widerspricht der Laufkennzeichnung | `msg.case_recipe.domain_conflicts_run_label` | – | |
| 104 | Unbekanntes Ausgabeprofil | `msg.case_recipe.output_profile_unknown` | `output_profile` (neu, angegebenes Ausgabeprofil) | |
| 107 | Notizen: Textwerte mit gültigen Schlüsseln erforderlich | `msg.case_recipe.notes_invalid` | – | |
| 110 | {k} widerspricht der Projektzuordnung | `msg.case_recipe.conflicts_project_assignment` | `field` | |
| 119 | Ausführungsangaben müssen vollständig sein | `msg.case_recipe.execution_incomplete` | – | |
| 124 | Ungültige Eingabeprüfsummen | `msg.case_recipe.input_checksums_invalid` | – | |
| 150 | Erforderliche Eingabedatei fehlt | `msg.case_recipe.input_file_missing` | – (solange die Prüfung mit `any` beim ersten Fehlen abbricht; `files` als Liste erst, wenn sie alle fehlenden sammelt) | |
| 155 | Eingaben seit Rezeptvorbereitung verändert: + Liste | `msg.case_recipe.inputs_changed` | `inputs` (Liste; heute angehängt, vom Skript nicht als Platzhalter erkannt) | |
| 166 | Bereits eingefrorene Datei unterscheidet sich: {p} | `msg.case_recipe.frozen_file_differs` | `file_name` (Dateiname ohne Pfad); `path` nur Protokoll (`{p}` ist heute der volle Serverpfad) | |
| 236 | Eingefrorene Eingabe unterscheidet sich: {ziel} | `msg.case_recipe.frozen_file_differs` (zusammengelegt mit Z. 166) | `file_name`; `path` nur Protokoll | |
| 252 | Bereits eingefrorenes Fallrezept unterscheidet sich: {p} | `msg.case_recipe.frozen_recipe_differs` | `file_name`; `path` nur Protokoll | |
| 176 | Unbekannte Felder im idealen Wetter | `msg.forcing.ideal_day_unknown_fields` | `fields` (neu, Liste der unbekannten Felder) | |
| 178 | Wetterparameter müssen endliche Zahlen sein | `msg.forcing.values_not_finite` | – | |
| 201 | Ungültiges Szenario | `msg.case_recipe.scenario_invalid` | – | |
| 213 | {k}: JSON-Objekt erforderlich | `msg.common.object_required` | `field` | |
| 233 | Basis des Fallrezepts fehlt | `msg.case_recipe.base_missing` | – | |
| 261 | Fallrezept seit Vorbereitung verändert; neue Vorbereitung erforderlich | `msg.case_recipe.changed_since_preparation` | – | |

„neu“ heißt: Der Wert liegt an der Stelle im Code vor, steht heute aber nicht im Text (B9). `out_of_range` in Z. 62:
Die Grenzen sind eingeschlossen (`unten <= wert <= oben`) und in der Einheit des Feldes; damit passt der gemeinsame
Vertrag (B2).

Beim Öffnen einer gespeicherten Datei können der Dateizugriff und die JSON-Dekodierung bereits vor der
Feldprüfung fehlschlagen. Der Dateiname bezeichnet die Rezeptdatei und enthält keinen Serverpfad.

| Datei | Zeilen | Meldung | Schlüssel | Parameter |
|---|---|---|---|---|
| `fallrezept.py` | 331 | Gespeicherte Rezeptdatei fehlt | `msg.case_recipe.recipe_file_missing` | `file_name` |
| `fallrezept.py` | 323 | Gespeicherte Rezeptdatei enthält ungültiges JSON | `msg.case_recipe.recipe_file_unreadable` | `file_name`; `diagnostic_detail` nur Protokoll |

## E. Altbestand: gespeicherte Texte aus Schicht 2 und 5a

Übersicht über alle JSON-Dateien des Datenordners außer Protokoll, Zugangsdaten und Materialdatenbank (Schicht 6).
Nur Zählungen und Pfade, keine Werte. Pfade von Laufdateien zusammengefasst (`*_bericht.json` usw.).

**Regel Altbestand:** Meldungen werden nur an den Meldungsfeldern migriert (unten, `MIGRATION` im Skript), und nur
gegen die Vorlagen ihres Erzeugers. In `params` kommen nur Werte, die sich aus dem Originaltext oder dem gespeicherten
Kontext zuverlässig ableiten lassen. **Innerhalb dieser Meldungsfelder** bleibt ein Text als
`{"code": "legacy_text", "text": {"de": …}}` erhalten, wenn kein eindeutiges Muster passt oder Pflichtparameter
fehlen. Alle anderen gespeicherten Stellen folgen ihrer eigenen Regel in der Tabelle unten (Code, Herkunftsangabe,
Freitext, Schicht 3); `legacy_text` gilt dort nur, wo die Tabelle es nennt. In den Meldungsfeldern zählt das Skript
jeden Text, auch wenn die Spracherkennung ihn nicht als deutsch erkennt (Regressionstest
`web/tests/test_sprachmodul.py`, Klasse `Meldungsliste`).

Stand der Meldungsfelder (Lauf 22.11.2026): `*_fall.json` `palm_anpassungen[]` 9 von 9 Texten eindeutig
(`palm_treiber.py` Z. 195: 2, Z. 597: 7); `ablage.json` `hinweis` 25 von 25 eindeutig (`ablegen.py` Z. 119). Keine
mehrdeutigen, keine ohne Vorlage. Für `palm_anpassungen` liegen die Parameter zusätzlich strukturiert im selben Fall:
`puffer.treiber.rauigkeit_begrenzt[]` (7 Fälle) und `puffer.treiber.paket_materialien.gruendach_unterbau[]` (1 Fall),
`dz` im Fall; die Migration nimmt die Werte von dort und prüft sie gegen den Text.

| Gespeicherte Stelle | Erzeuger | Vorkommen | Vorschlag | OK? |
|---|---|---:|---|---|
| `*_fall.json` `palm_anpassungen[]` (auch Kopie im Bericht) | `palm_treiber.py` | 9 Fälle | Muster → Code (`msg.case_build.*`), Parameter aus dem Text | |
| `*_fall.json` `puffer.treiber.palm_baeume[].herkunft.<parameter>` | `palm_baum.py` Z. 84–88 | rund 1000 | **Herkunftsangabe je Parameter**, kein Meldungstext (entschieden 22.11.): `provenance.<quantity> = {"source", "reference"}` (Feldname aus Runde 1). `source`: `intervention` (heute „Maßnahme“: Wert aus der Maßnahme des Szenarios; Wert aus Runde 1, „Maßnahme ≠ Messung“), `tree_library` („Baumbibliothek (…)“), `palm_csd_tree_defaults` („palm_csd tree_defaults.csv“; Wert aus Runde 1), `measurement` für gemessene Werte (abgeglichen 22.11.2026). `reference`: Messbeleg, Literatur- bzw. Bibliothekseintrag (heute der Klammertext) oder PALM-Version mit Tabellenkennung. Die Anzeige übersetzt die Herkunftsart. | |
| `*_fall.json` `kern_orientierung` | `validation/palm/les_tag/fall_bauen.py` Z. 728 | 48 | fester Satz → Code `raster_orientation: "palm_row0_south_col0_west"`; Anzeige über das Modul | |
| `ablage.json` `hinweis` | `ablegen.py` | 25 | Muster → Code | |
| `paket.json` `hoehenbezug` | `standort.py` Z. 300, `standortpaket_exportieren.py` Z. 209 | 11 | Wert → Code (`height_reference: "above_ground_only"`), Text aus dem Modul | |
| `paket.json` `quellen[].inhalt`, `quellen[].hinweis` | `site/gemeinsam/scripts/standort_bauen.py` Z. 124 ff. | 35 | Inhalt → Code je Quelle; `hinweis` Freitext mit Sprachkennung | |
| `paket.json`/`rezept.json` `wasser_t_quelle` | Standortrezept (Eingabe) | 10 | Freitext mit Sprachkennung (Runde 2: Herkunftsangabe) | |
| `*.herkunft.json` `verwendung` (Pläne) | `plan.py` Z. 210 | 3 | Wert → Code (`usage: "drawing_template_only"`) | |
| `batch.json` `eintraege[].laufkennzeichnung.zweck` | `laufkennzeichnung.py` (automatischer Zweck) | 2 | ist schon Code (Runde 4: `purpose`); automatischer Text → Code | |
| `bericht.json` (Standortpaket) `warnungen[]` | ENVI-met-Import (`site/gemeinsam/scripts/envimet_*.py`) | 154 | **`legacy_text`**: ENVI-met verlässt den Betrieb, es entstehen keine neuen; kein Muster nötig | |
| `*_bericht*.json` `grenzen[]`, `kennzahlen.*.text`, `mappe.paketstand.beleg`, `palm_parin` | `bericht.py`, `laufmappe.py` | rund 300 | Schicht 3 (eigener Bogen) | |
| `projekt.json` `titel`, `batch.json` `notiz`, `rezept.json` `herkunft_hinweis` | Eingabe | – | Freitext, bleibt (Treffer bei `titel` ist Zufall) | |

Die Mustertabelle für den Adapter umfasst damit nur `palm_anpassungen` und `ablage.hinweis`; der Rest wird als Code
oder Herkunftsangabe neu geschrieben oder bleibt Freitext bzw. `legacy_text`.

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Form B mit HTTP-Übergang über das Zusatzfeld `message`; `detail` bleibt vorerst String.
2. Bereiche nach fachlichem Vorgang; `msg.common.*` nur bei gleicher Bedeutung und gleichem Parametervertrag.
3. „neu“-Parameter gezielt (Version, unbekannte Felder, Ausgabeprofil); Dateiliste nur bei vollständiger Prüfung.
4. Altbestand: Meldungen nur an den Meldungsfeldern migrieren; dort `legacy_text`, wenn kein eindeutiges Muster passt
   oder Pflichtparameter fehlen. Übrige gespeicherte Stellen nach ihrer Regel in E.
6. `detail` entfällt erst, wenn alle unterstützten Aufrufer `message` lesen.
5. Herkunft der Baumparameter strukturiert je Parameter (`source`, `reference`).
