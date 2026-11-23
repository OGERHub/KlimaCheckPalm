# Sprachmodul: Bestandsaufnahme und Gliederung (Vorschlag)

Stand 22.11.2026. Bestandsaufnahme mit `python3 scripts/textliste.py` → [textliste.csv](textliste.csv) (Datei, Zeile,
Art, Text). Die Zahlen sind **erkannte Textstellen**, eine Schätzung (Umlaute oder häufige deutsche Wörter in
Zeichenketten): kurze Texte wie „OK“, „Ja“, „Aus“ können fehlen, Kennungen mitgezählt sein. Größenordnung und
Verteilung sind belastbar. Die Liste ist eine Fundstellenliste, noch kein Katalog: Schlüssel und Parameter vergibt
erst die Übernahme (siehe unten).

## Bestand nach Schicht

| Schicht | erkannte Textstellen | Größte Dateien | Vorschlag |
|---|---:|---|---|
| 1 Oberfläche (HTML/JS) | 1057 | `static/index.html` 701, `admin.html` 111, `fallformular.js` 88 | Sprachmodul |
| 2 Server: Meldungen und Texte | 612 | `server.py` 132, `profile.py` 82, `benutzer.py` 71, `speicher.py` 70 | Meldungscodes `{code, params}` + Sprachmodul |
| 3 Berichte und Exporte | 146 | `bericht.py` 57, `laufmappe.py` 56, `export.py` | Sprachmodul (Bericht als JSON + HTML je Sprache, ADR 0005) |
| 4 Wertelisten und Kataloge der Oberfläche (JSON) | 204 | `parameter.json` 113 (Feld-Erklärungen), `groessen.json` 48, `unterrichtsprofile.json` 15, `baumbibliothek.json`, `baumnamen.json`, `materialkatalog_v0_1.json` | feste Beschriftungen und Erklärungen ins Sprachmodul; Einheiten, Wertebereiche, Skalen und Einstellungen bleiben in den Fachdateien; von Lehrenden verfasste Texte im Unterrichtsprofil bleiben Sprachobjekte (Runde 7) |
| 5a Kern: Meldungen | 246 | `core/klimacheck_core/*.py` (Prüfungen, Fallbau) | Meldungscodes (erscheinen über den Server in der Oberfläche) |
| 5b Werkzeuge für Admin und Entwicklung | 924 | `scripts/materialdatenbank_extrahieren.py` 134, `site/gemeinsam/scripts/*`, `validation/*`, `install/*` | Englisch für neue und überarbeitete Ausgaben und Hilfetexte; erscheint eine Meldung regulär in der Oberfläche, wird sie Meldungscode |
| 6 Materialdatenbank: Belege und Hinweise | 2823 | `core/klimacheck_core/materialdatenbank.json` | Originalsprache erhalten: `{"de": …}` bzw. `{"en": …}`; strukturierte Quellenangaben in eigenen Feldern; feste Oberflächenlabels für Materialien ins Sprachmodul |
| 7 Hilfe und Datenschutz | 2 Dateien | erzeugt aus `docs/web/*.md` | `docs/web/<sprache>/`; deutsche Datenschutzfassung maßgeblich und so gekennzeichnet, Übersetzung mit demselben Versionsstand |

Ohne 5b, 6 und 7 bleiben rund **2300 Texte** für das deutsche Sprachmodul (Schichten 1–5a).

## Vorschlag Form

- Je Sprache eine Datei `i18n/de.json`, `i18n/en.json` (weitere Sprachen = weitere Datei, kein Code nötig, ADR 0005).
  Ablage: `web/klimacheck_web/i18n/`. Probe mit Schicht 4 seit 22.11.2026 (311 Schlüssel), Test `web/tests/test_sprachmodul.py`.
- Flache Schlüssel mit Bereich vorn: `ui.map.zoom_in`, `msg.scenario.material_unknown`, `report.limitations.soil_moisture_initial_fixed`,
  `quantity.utci.title`, `permission.run_simulations` (Codes aus den Runden 1–11 werden direkt Schlüssel).
- **Grammatik der Sprachdateien** (festgelegt in `web/klimacheck_web/sprachmodul.py`, geprüft in
  `web/tests/test_sprachmodul.py`): flaches JSON-Objekt Schlüssel → Text; Text ist eine `format()`-Vorlage mit
  benannten Platzhaltern `{name}` (snake_case), ohne Umwandlung (`!r`) und ohne Formatangabe (`:.2f`); literale
  Klammern verdoppelt (`{{`, `}}`), in der Ausgabe einfach. `{x!r}` und `{x:.2f}` dürfen nur im Inventar
  (`meldungsliste.csv`) stehen, das alte Ausgabeformate wiedererkennen muss; typisierte Meldungsparameter folgen der
  Grammatik der Sprachdateien. Vollständig geführte Sprachdateien (`VOLLSTAENDIG`, `de` und `en`) haben exakt die
  deutsche Schlüsselmenge; andere dürfen Lücken haben, die der Test ausweist und die auf Deutsch zurückfallen.
- Platzhalter `{name}` für Parameter von Meldungen. Zahlen und Einheiten werden dort formatiert, wo der Text ausgegeben
  wird: im Browser von der Oberfläche, bei serverseitigem HTML, README und GeoTIFF-Titeln vom jeweiligen Export.
  JSON-Berichte behalten Codes und typisierte Parameter.
- Rückfall: gewählte Sprache → Deutsch. Englisch kommt als Zwischenstufe dazu, sobald es vollständig ist.
- Test je Sprachdatei: fehlende Schlüssel, doppelte Schlüssel, abweichende Platzhalter (etwa `{name}` in Deutsch,
  `{material}` in Englisch).
- Übernahme aus 1.0: `textliste.py` liefert Fundstellen; eine automatische Vorauswahl schlägt je Fundstelle Schlüssel und
  Parameter vor, die Zuordnung wird fachlich geprüft. Gleichlautende Texte bekommen getrennte Schlüssel, wenn der
  Kontext verschieden ist (Übersetzung kann abweichen). Danach wird Deutsch nur noch im Modul gepflegt; Englisch folgt
  mit fachlicher Durchsicht.
- Meldungen: Die Mustertabelle alter Text → Code gilt nur für den Altbestand (Adapter). Neue Meldungen entstehen
  direkt als `{code, params}`.

## Reihenfolge

1. Schicht 4 (Wertelisten): klein, Codes sind entschieden, schnelle Probe der Form.
2. Schichten 2 und 5a (Meldungen): Mustertabelle alter Text → Code (Regel Runde 9), wird auch vom Adapter gebraucht.
3. Schicht 3 ([Roadmap für Berichte und Exporte](roadmap-schicht-3.md)).
4. Schicht 1 (Oberfläche), der größte Block, Bereich für Bereich.

## Fragen (entschieden 22.11.2026, Antworten in der Tabelle oben)

1. **Werkzeuge für Admin und Entwicklung (Schicht 5b):** Ausgaben und Hilfetexte der Skripte einsprachig lassen
   (welche Sprache?) oder auch ins Sprachmodul? Vorschlag: einsprachig Englisch, weil Code und Codes englisch sind und
   die Werkzeuge nur Admins und Entwickler nutzen.
2. **Belege und Hinweise in der Materialdatenbank (Schicht 6):** Das sind Herkunftsangaben und Prüfnotizen, keine
   Oberflächentexte. Vorschlag: nicht übersetzen, als Freitext mit Sprachkennung `de` führen (Regel Runde 7).
3. **Hilfe und Datenschutz (Schicht 7):** Dokumentation je Sprache unter `docs/web/<sprache>/`. Beim Datenschutz ist die
   deutsche Fassung die maßgebliche; eine englische Fassung wäre eine Übersetzung mit Hinweis darauf. Einverstanden?
