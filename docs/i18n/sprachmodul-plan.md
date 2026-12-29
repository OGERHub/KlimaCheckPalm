# Sprachmodul: Bestandsaufnahme und Gliederung (Vorschlag)

Stand 22.11.2026. Bestandsaufnahme mit `python3 scripts/textliste.py` → `docs/i18n/textliste.csv` (erzeugt mit `scripts/textliste.py`, nicht versioniert) (Datei, Zeile,
Art, Text). Die Zahlen sind **erkannte Textstellen**, eine Schätzung (Umlaute oder häufige deutsche Wörter in
Zeichenketten): kurze Texte wie „OK“, „Ja“, „Aus“ können fehlen, Kennungen mitgezählt sein. Größenordnung und
Verteilung sind belastbar. Die Liste ist eine Fundstellenliste, noch kein Katalog: Schlüssel und Parameter vergibt
erst die Übernahme (siehe unten).

## Geltungsbereich der Internationalisierung

Festlegung des Projektleiters vom 01.12.2026. Die Nutzeroberfläche ist internationalisierbar. Alle von
KlimaCheck verfassten Bedientexte, Hinweise und Meldungen sollen über Sprachkataloge austauschbar sein.
Das gilt auch für Texte aus der API, wenn die Nutzeroberfläche sie anzeigt. Deutsch und Englisch sind die
vorhandenen Sprachfassungen. Weitere Sprachkataloge werden ohne Änderung am Oberflächencode eingebunden.
Das Admin-Interface darf vollständig englisch sein. Für Ausgaben ausschließlich für Kommandozeile,
Installation, Serverdienst oder Entwicklung ist die Anbindung an Sprachkataloge optional. Kennungen,
Dateinamen, nutzerverfasste Inhalte und technische Originaldateien werden als solche wiedergegeben.
Der Log-Reiter übersetzt erkennbare, von KlimaCheck verfasste Hinweise bei der Anzeige. Der Log-Download
liefert die gespeicherte Originaldatei. Neue englische Übersetzungen können maschinell erstellt und
für die redaktionelle Prüfung markiert werden.

Ergänzung 05.12.2026 (nach Veröffentlichung von 0.1.0, weil auch Lehrkräfte Logs lesen): Was KlimaCheck in Logs und
Projektdateien schreibt, entsteht in der Sprache der Person, die den Lauf oder Import startet; der Webserver gibt sie als
`KC_SPRACHE` an die gestarteten Prozesse weiter. Ausgaben der Kommandozeilenwerkzeuge werden ebenfalls umgestellt.
[Prüfbogen 12](sprachmodul-2l-logs.md)

Ergänzung 06.12.2026: Texte für Pausieren, Sicherungspunkte und Fortsetzen von Läufen.
[Prüfbogen 13](sprachmodul-2m-laufsteuerung.md)

### Oberfläche und Administration (08.12.2026)

Das Audit der Oberfläche erfasst Hauptseite, Fallformular, Kartenbedienung und Administration.
Die Texte des Audits sind in den deutschen und englischen Katalogen hinterlegt. Variable Werte
wie Projekte, Fallkennungen und Messstationen werden als Platzhalter in vollständige Texte eingesetzt.
Der Sprachwechsel aktualisiert auch dynamisch erzeugte Inhalte des offenen Assistenten,
Kartenbedienelemente, Profile, die Zugangsverwaltung, Pipeline, Neuigkeiten und Besuchsübersicht.
Der Profilkatalog wird in der gewählten Sprache geladen. Eingabewerte in offenen Formularen
werden beim Wechsel übernommen. Registrierungsfehler zu E-Mail-Adresse und Alias verwenden
Meldungscodes. Die englischen Katalogtexte können in der üblichen redaktionellen Prüfung abgenommen werden.

## Belegte offene Ausgaben am 01.12.2026

Die [Fundstellenliste](offene-texte.csv) nennt Datei, Zeile, Text, Quellausschnitt und Status. Die Zeilen
beziehen sich auf den Integrationsstand nach der Gitterkorrektur (`d133309`). Sie bleiben als Ausgangsbeleg
auch für erledigte Texte erhalten. Bei dynamischen Texten enthält der Quellausschnitt die eingesetzten
Variablen.

Die Liste enthält direkte Browsertexte, Python-Ausgaben und Hilfeparameter sowie direkte Ausgaben von
Shellskripten. „Kein Nutzer-Webpfad belegt“ bezeichnet frühere Fundstellen, für die keine Anzeige in der Nutzeroberfläche belegt ist. Reine Kompatibilitätstexte von Meldungscodes, bereits belegte Sprachschlüssel,
projektbezogene Inhalte und Ausgabedaten gehören nicht in die Liste. Die geprüften literalen
`kcD`-Aufrufe hatten englische Katalogeinträge. Indirekt zusammengesetzte Texte und weitere
Ausgabewege sind gesondert nachzuverfolgen. Die neuen englischen Texte sind maschinell übersetzt und redaktionell noch zu prüfen.

## Bestand nach Schicht

| Schicht | erkannte Textstellen | Größte Dateien | Vorschlag |
|---|---:|---|---|
| 1 Oberfläche (HTML/JS) | 1057 | `static/index.html` 701, `admin.html` 111, `fallformular.js` 88 | Sprachmodul für die Nutzeroberfläche. Englisch genügt für das Admin-Interface. |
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
- Rückfall im aktuellen Stand: gewählte Sprache → Deutsch.
- Test je Sprachdatei: fehlende Schlüssel, doppelte Schlüssel, abweichende Platzhalter (etwa `{name}` in Deutsch,
  `{material}` in Englisch).
- Übernahme aus 1.0: `textliste.py` liefert Fundstellen; eine automatische Vorauswahl schlägt je Fundstelle Schlüssel und
  Parameter vor, die Zuordnung wird fachlich geprüft. Gleichlautende Texte bekommen getrennte Schlüssel, wenn der
  Kontext verschieden ist (Übersetzung kann abweichen). Danach wird Deutsch nur noch im Modul gepflegt; Englisch folgt
  mit fachlicher Durchsicht.
- Meldungen: Die Mustertabelle alter Text → Code gilt nur für den Altbestand (Adapter). Neue Meldungen entstehen
  direkt als `{code, params}`.

## Eine Sprache ergänzen

Eine zusätzliche JSON-Datei in `web/klimacheck_web/i18n/` erscheint beim nächsten Laden in der Sprachauswahl. Der Dateiname ist der Sprachcode, etwa `fr.json` oder `pt-BR.json`. `language.name` liefert den Namen in der Auswahlliste. Die vorhandenen DE-Schlüssel und Platzhalter gelten auch für die neue Sprache. Fehlende Schlüssel fallen auf Deutsch zurück. Ohne gespeicherte Wahl folgt die Anmeldung der ersten verfügbaren Browsersprache. Sie berücksichtigt Sprachvarianten wie `pt-BR` und versucht danach den jeweiligen Basiscode.

```json
{
  "language.name": "Français",
  "ui.common.language": "Langue",
  "ui.login.submit": "Se connecter"
}
```

Die Quellen für Webhilfe und Datenschutzhinweise liegen unter `docs/web/<sprache>/`. Die Dateinamen und der Hilfebau
stehen in [Eine Sprache ergänzen](../web/README.md#eine-sprache-ergänzen). Die Erläuterungen auf der Werkzeugseite
haben einen eigenen Katalog unter `web/klimacheck_web/i18n/werkzeuge/<sprache>.json`. Befehle und Verweisziele
liest die Werkzeugseite aus [docs/werkzeuge.md](../werkzeuge.md).

Der QGIS-Analyseexport übernimmt die gewählte Sprache für die README. Einzelberichtspakete enthalten derzeit
DE- und EN-HTML. Für eine weitere Berichtssprache müssen Erzeugung, Manifestprüfung, Webabruf und Lieferung diese
Fassung gemeinsam unterstützen. [Berichtsvertrag](../../spec/run-report.md)

Die Sprachdateiprüfung läuft mit `python3 -m unittest web.tests.test_sprachmodul` aus dem Repository-Stamm in
der Projekt-venv. Für die Freigabe folgt die [Browserabnahme](#abnahme).

## Unterricht in jeder freigegebenen Sprache

Lehrkräfte und Lernende sollen sich in der gewählten Sprache anmelden, den vorgesehenen Unterrichtsablauf und die
Aufgaben verstehen, ein Szenario bearbeiten, Simulationen nach Profilrecht vorbereiten oder vorhandene Läufe
öffnen, Ergebnisse vergleichen und die zugehörige Hilfe, Berichte und Exporte verstehen können. Das gilt für Deutsch
und Englisch und später für jede weitere freigegebene Sprache, etwa vereinfachtes Chinesisch (`zh-Hans`).

Die Bereinigung der vorhandenen deutschen und englischen Fassungen hat Vorrang. Neue Texte können zuerst in
Deutsch oder Englisch entstehen. Die fachliche Aussage und die Verwendung am Aufrufort bestimmen den Abgleich.
Die [Draw.io-Übersicht](klimacheck-oberflaeche.drawio) zeigt die Bedienbereiche und die Wege von der Sprachwahl
zu Oberfläche, Meldungen, Hilfe, Werkzeugen, Berichten und Exporten.

### Zielstruktur für Übersetzungen

- Für jede Sprachfassung gelten derselbe Textschlüssel, derselbe Verwendungskontext und dieselben Platzhalter.
  Ein Glossar hält die Bedeutung der Fachbegriffe fest. Für eine zusätzliche Sprache dienen die fachlich
  geprüften vorhandenen Sprachfassungen als Übersetzungshilfe.
- Für die Webhilfe ist das Ziel eine Dokumentstruktur mit stabilen Kennungen für Überschriften, Absätze,
  Tabellen und Hinweise. Befehle, Dateinamen, Mengenwerte, Einheiten und Verweisziele kommen aus der gemeinsamen
  Quelle. Der Generator fügt je Sprache die Texte ein. Die übersetzten Artikel und die HTML-Hilfe entstehen
  aus derselben Gliederung.
- Der Abgleich bezieht sich auf den einzelnen Text und seine Bedeutung im jeweiligen Abschnitt. Die
  Übersetzung gehört zu einer Fassung des Ausgangstextes. Eine Änderung meldet die betroffenen
  Schlüssel mit alter und neuer Vorlage. Der Generator prüft fehlende Schlüssel und abweichende Platzhalter.
  Die fachliche Freigabe prüft Aussage, Kontext und Terminologie.
- Eine weitere Sprache ergänzt Übersetzungen, Sprachname und Formatregeln für die Anzeige. Der Ablauf,
  die Dokumentstruktur und die Zuordnung der Fachwerte gelten sprachunabhängig. Das Sprachkürzel wird
  einheitlich in Katalog, Dokumentation, Oberfläche und Ausgabe verwendet.

### Abnahme

Für jede freigegebene Unterrichtssprache wird derselbe Ablauf im Browser mit einem Unterrichtsprofil
durchgeführt. Er umfasst Anmeldehinweise, Lernpfad, Auswahlfelder, Feld- und Kartenhilfe, Maßnahmen,
Laufstatus, Ergebnisse und die zugehörige Bericht- und Exportbedienung. Bedienelemente, Text in
Illustrationen und Meldungen gehören zur Abnahme. Ein Rückfall auf Deutsch bei mitgelieferten Texten in diesem
Ablauf zeigt eine fehlende Übersetzung. Vor der Freigabe wird sie ergänzt. Titel und Beiträge von Nutzenden
sowie zitierte Quellen können in ihrer Originalsprache erscheinen.

Die Freigabe bezieht sich auf die für den Unterricht benötigten Inhalte. Interne Arbeitsstände und
Entscheidungsprotokolle können auf Deutsch geführt werden. Weiterführende Verweise nennen die Sprache
ihres Ziels, wenn sie von der gewählten Sprache abweicht.

Die Webhilfe verwendet derzeit vollständige Markdown-Dateien je Sprache und prüft den Quellstand je Datei.
Die gemeinsame Dokumentstruktur und der Abgleich je Text stehen aus. Der Projektleiter meldete am 01.12.2026 eine positive Browserabnahme.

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
