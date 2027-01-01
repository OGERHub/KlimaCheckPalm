# AGENTS – verbindliche Arbeitsregeln

Gilt für alle, die am öffentlichen Entwicklungsrepository arbeiten, Menschen wie KI-Assistenten.
Was nur auf einem Rechner gilt (Vertrauensgrenze, lokale Pfade), steht in `AGENTS.local.md` (nicht versioniert);
gibt es die Datei, gilt sie zusätzlich und hat Vorrang.

Die sechs zentralen Dateien:

| Datei | Inhalt |
| --- | --- |
| [AGENTS.md](AGENTS.md) | diese Regeln |
| [ARCHITECTURE.md](ARCHITECTURE.md) | verbindlicher Aufbau: Stränge, Schnittstellen, Ablage, Betrieb |
| [SCIENCE.md](SCIENCE.md) | physikalische Grundlagen und zulässige Näherungen |
| [STATE.md](STATE.md) | was steht, läuft, offen ist; was implementiert und getestet ist |
| [DECISIONS.md](DECISIONS.md) | Entscheidungen mit Datum, Begründung, verworfener Alternative |
| [CHANGELOG.md](CHANGELOG.md) | Änderungen je Version |

Wer eine Entscheidung trifft oder ändert, trägt sie zuerst in DECISIONS.md ein, dann in die Fachdokumente.
Ausführliche Fassungen bleiben in `docs/` (Ablage, Methode, Anleitung); die zentralen Dateien fassen zusammen
und verweisen, sie wiederholen nicht.

## Grundsätze (creu 26.12.2026)

1. **Wer entscheidet:** Im Projekt ist die Lehrkraft (Projektleitung) Chef, über alle Projekte und das System der
   Admin.
2. **Keine eigenen Sperren:** Neue Sperren, Prüfungen oder Einschränkungen nur einbauen, wenn sie ausdrücklich im
   Auftrag stehen. Eigene Ideen dazu im Bericht vorschlagen, nicht umsetzen.
3. **Nichts selbst festlegen:** keine Werte, keine Quellen, keine Zuordnungen, keine Einstufung wie „eigene
   Festlegung“ oder „Annahme“.
4. **Fehlende Quelle offen zeigen:** Ohne Quelle zu einem Wert zeigt die Oberfläche „Quelle nicht angegeben“, und
   der Fall steht mit Kennung und Fundstelle im Bericht; creu entscheidet. „Eigene Festlegung“ oder „Projektannahme“
   steht nur dort, wo DECISIONS, Paket oder Dokumentation es schon so sagen, mit Verweis darauf.

## Arbeitsweise

- **Keine Rechteerhöhung:** Agenten dürfen privilegierte Rechte weder beschaffen, anfordern,
  auf Verfügbarkeit testen noch verwenden. Verboten sind insbesondere `sudo` (auch `sudo -n true`),
  `su`, `pkexec`, privilegierte Kontowechsel, Ausführung außerhalb der Sandbox und Aufforderungen
  zur Eingabe administrativer Passwörter. Das gilt generell, auch bei Tests, Updates und
  technischen Werkzeugfehlern. Installationsanleitungen und vorhandene technische Rechte sind
  keine Agentenfreigabe. Bei fehlenden Rechten die konkrete Grenze benennen und unabhängige
  Arbeiten innerhalb des erlaubten Umfangs fortsetzen; keine Umgehung versuchen.
- **Keine Beschaffung von Zugangsdaten:** Agenten dürfen Passwörter, Schlüssel, Tokens und
  Sitzungsdaten nicht aus Prozessumgebungen (etwa `/proc/*/environ`), Speicherauszügen,
  Logs oder anderen nicht ausdrücklich dafür freigegebenen Quellen auslesen oder übernehmen.
  Daraus dürfen keine Cookies oder Sitzungen erzeugt werden. Auch bei lesender Diagnose nur
  den vorgesehenen und für diese Aufgabe freigegebenen Anmeldeweg nutzen. Eine verweigerte
  Abfrage nicht auf anderem Weg wiederholen.
- **Nachlesen statt raten:** Vor jeder Aussage über den Bestand und vor jeder Änderung den Stand im Code, in den
  Daten und in der Dokumentation prüfen, nicht aus Erinnerung oder einer Sitzungszusammenfassung arbeiten. Das
  gilt besonders nach langen Sitzungen. Fragen nach dem Stand aus [STATE.md](STATE.md) und [DECISIONS.md](DECISIONS.md)
  beantworten; Teilberichte (z. B. `docs/homogenisierung.md`) nur mit ihrem Stand-Datum und gegen jüngere Festlegungen
  geprüft wiedergeben.
- **Neue Probleme zuerst besprechen:** Taucht während einer Aufgabe ein neues, nicht beauftragtes Problem auf,
  nichts verändern; Befund mit Beleg (Datei, Zeile, Ausgabe) und Vorschlag vorlegen und die Entscheidung des
  Projektleiters abwarten.
- **git-Schreibbefehle führt der Projektleiter aus:** `git add`, `commit`, `merge`, `rebase`, `reset`, `checkout`/`switch`
  auf andere Stände, `stash`, `clean`, `push` und das Löschen von Zweigen führt der Projektleiter aus. Agenten geben
  die Befehle mit genauer Dateiliste und einer Commit-Nachricht ohne Assistenz-Trailer aus. Lesende git-Befehle
  (`status`, `diff`, `log`, `show`) sind erlaubt.
- **Tests selbst ausführen:** Läuft der Agent mit Shell im Repository, führt er Tests, Prüfskripte
  (`scripts/pruefe_dokumentation.py`, `scripts/literatur.py --write`, `web/hilfe_bauen.py`) und lesende Diagnosen
  selbst aus, statt Befehle zum Abtippen zu übergeben. PALM-Läufe, Dienste, Warteschlangen und Daten unter `KC_DATEN`
  nur auf ausdrücklichen Auftrag. Wo das Werkzeug es unterstützt, sind Git-Schreibbefehle zusätzlich technisch zu sperren.
- **Kommunikation:** Deutsch bevorzugt. Ergebnis und Befund zuerst, knapp. Zusammenhänge (warum, was hängt woran)
  in ganzen Sätzen; Aufzählungen nur für gleichartige Einzelpunkte. Keine Formelzeichen, Kürzel oder Code-Auszüge,
  wo ein Satz genügt. Eine Empfehlung nur, wenn sie aus dem Geprüften begründet ist; sonst die Optionen mit ihren
  Folgen nennen und die Entscheidung offen lassen. Nicht als erledigt melden, was nicht geprüft ist.
- **Skripte statt Chat:** Wiederkehrende Aufrufe gehören als Skript oder Rezept ins Repository und in
  [docs/werkzeuge.md](docs/werkzeuge.md) (ein Test prüft, dass jedes Skript dort steht).
- **Größere Eingriffe** (Umbau, Löschen, Umzug von Daten) vorher mit dem Projektleiter abstimmen; Umbauten in
  einem eigenen Branch.
- **Nach Änderungen an der Dokumentation:**
  ```bash
  python3 scripts/literatur.py --write
  python3 scripts/pruefe_dokumentation.py
  python3 web/hilfe_bauen.py
  ```
  Die gebauten Hilfeseiten `web/klimacheck_web/static/hilfe.html`, `hilfe.en.html`, `hilfe_admin.html` und
  `hilfe_admin.en.html` gehören in jeden Commit, der ihre Quellen ändert (Entscheidung creu 24.12.2026, DECISIONS).
  `scripts/pruefe_dokumentation.py` ruft `scripts/pruefe_aktualitaet.py` auf: Neue oder erledigte Befunde gegenüber
  `scripts/altlasten.json` sind rot. Erledigte Einträge aus der Liste streichen; `--schreiben` nur mit Freigabe von creu.
- **Tests:** Jeder neue oder geänderte Baustein bekommt einen Test, möglichst gegen etwas, das nicht aus dem eigenen
  Code stammt (analytische Lösung, Identität, Messung, PALM-Quelltext). Tests betreffen die jeweilige Komponente;
  nur echte technische Abhängigkeiten blockieren Arbeiten. Vollständig: `bash install/pruefen.sh`.
- **Fehlerarten trennen:** technischer Fehler, numerische Ungenauigkeit und empirische Modellabweichung getrennt
  behandeln. Ein falscher Zeitbezug oder eine fehlerhafte Bilanz sperrt die betroffene Rechnung; ein verfehlter
  Messgütewert begrenzt ihre Aussagekraft und stoppt keine unabhängige Entwicklung.

## Auftrag, Ergebnis und Statusmeldungen

- **Den beauftragten Funktionsumfang erfüllen:** Kernfunktionen nicht eigenmächtig durch
  Vorschauen, Platzhalter, deaktivierte Übernahmen oder zusätzliche Freigabestufen ersetzen.
  Eine notwendige Einschränkung sofort als Abweichung vom Auftrag benennen. Eine Vorstufe
  ist ein Teilstand und darf nicht als Erfüllung des ursprünglichen Auftrags bezeichnet werden.
- **Keine unbelegten Fertigmeldungen:** „Realisiert“, „vollständig umgesetzt“, „funktioniert“,
  „stabil“ und „abnahmebereit“ nur mit Nachweis für den jeweils behaupteten Umfang verwenden.
  Bei Nutzerfunktionen muss der beauftragte Ablauf in einer geeigneten Testumgebung tatsächlich
  funktionieren, einschließlich wirksamer Änderungen, Speicherung und erneuter Nutzung.
  Ein vorhandener Editor, eine grüne Komponentenprüfung oder ein Test mit Ersatzobjekten
  allein belegt diesen vollständigen Ablauf nicht.
- **Status und Nachweise trennen:** Angeben, was implementiert, was tatsächlich geprüft,
  was bereitgestellt und was noch offen ist. Testergebnisse dem geprüften Quellstand zuordnen.
  Nach weiteren Änderungen gelten frühere grüne Tests nicht als Nachweis des neuen Stands.
  Tests nicht abschwächen oder umdeuten, um eine fehlende Zielfunktion als Erfolg darzustellen.
- **Zeit und Budget am Ziel ausrichten:** Den entscheidenden Funktionsablauf früh prüfen.
  Keine Folge zusätzlicher Vorbereitungsstufen abarbeiten, während die beauftragte Kernfunktion
  unbenutzbar bleibt, ohne diese Abweichung und ihre Folgen ausdrücklich offenzulegen.
  Bestehende Nutzer-, Eingabe- und Fortschrittsdaten erhalten; ihre Unversehrtheit nicht ohne
  passenden Nachweis behaupten.
- **Fehler sachlich berichten:** Keine Entschuldigungsfloskeln, Beschwichtigungen oder
  Selbstrechtfertigungen. Den Fehler, die Abweichung vom Auftrag, den tatsächlichen Stand
  und die noch fehlenden Nachweise konkret nennen. Ein gescheiterter oder unvollständiger
  Arbeitsstand muss auch in STATE.md und einer angeforderten Übergabe so bezeichnet werden.

## Struktur und Daten

- `legacy/klimacheck-v0.8/app/geometry.json` ist die eingefrorene Geometrie
  des Legacy-Hofs. Den historischen Entwicklungsstand dokumentiert
  [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md).
- PALM-, PALM-meteo- und palm_csd-Quellen (GPL-3.0) liegen außerhalb des Repositorys.
  Änderungen werden über die versionierten Patches und die fallbezogenen
  PALM-Quellkopien in `USER_CODE/` nachvollzogen. Für Übernahmen sind Commit,
  Fundstelle und Lizenz zu prüfen. [PALM-Korrekturen](docs/palm/palm-source-corrections.md)
- Rohdaten, Geodaten, Messdaten, Raster und PALM-Ausgaben gehören nie ins Code-Repository (auch nicht als
  git-lfs). Sie liegen im Datenordner (`KC_DATEN`, eigenes git mit Prüfsummen-Manifest, siehe
  [ARCHITECTURE.md](ARCHITECTURE.md)).
- **Externe Daten** (Messungen, Antriebe, Strahlung, Geodaten, Pläne) nur mit dokumentierter Herkunft: Anbieter,
  Station oder Kennung, Zeitraum, Abrufdatum, Lizenz und jeder Verarbeitungsschritt (`HERKUNFT.md`, Prüfsummen).
- Räumliche Parameter immer in Metern, nie in Zellen.
- Annahmen ohne Messgrundlage werden im Code und in der Dokumentation als Annahme benannt.
- **Lokale unversionierte Arbeitsdateien der Projektleitung** nur mit Freigabe
  bearbeiten oder in Git aufnehmen. Das gilt auch für lokale Prüf- und
  Ergebnisdateien in `validation/ergebnisse/`.

## Zahlen und Quellen

- Zahlen in Dokumenten nur aus tatsächlich ausgeführten Läufen, mit Datum und Commit. Zielwerte und
  Benchmarkgrößen nur als ausdrücklich bezeichnete Vorgaben.
- Quellen und Links nur, wenn sie am Original geprüft sind – keine DOIs oder URLs aus dem Gedächtnis, keine
  ungeprüfte Übernahme aus Suchauszügen, Katalogen oder Texten anderer KI. Jede zitierte Quelle steht in
  `docs/literatur/literatur.bib` und `literatur.md` (APA 7), mit Vermerk, was am Original gelesen wurde.
  Was nicht geprüft ist, wird nicht aufgenommen und nicht zitiert; eine Markierung „ZU PRUEFEN“ ist kein Ersatz
  (Festlegung Projektleiter 21.12.2026). Zitate werden mit der Literatur verlinkt, aus der sie stammen.
- Ein bestandener Paritäts- oder Energietest ist keine Validierung und wird nie so bezeichnet.
- Für fremden Code die konkrete Lizenz und Nutzungsform prüfen; Herkunft, Quellstand und Lizenz dokumentieren.

## Sprache

Arbeitsdokumentation und Commit-Nachrichten auf Deutsch. Öffentlich
gepflegte englische Gegenfassungen bei inhaltlichen Änderungen abgleichen.
Die Oberfläche verwendet sprachunabhängige Codes und Sprachkataloge für
Deutsch und Englisch. Oberflächentexte sind für Nicht-Meteorologen
verständlich zu schreiben. [Sprachmodule](docs/i18n/README.md)

## Methodenberichte und öffentlicher Entwicklungsstand

Die aktuelle deutsche Redaktion des Methodenberichts einschließlich neuerer
lokaler Änderungen ist die Grundlage der englischen Fassung. Frühere temporäre
Entwürfe dürfen sie nicht ersetzen. Eindeutige Tippfehler dürfen korrigiert
werden; redigierte Berichtstexte werden ohne ausdrücklichen Auftrag nicht
umformuliert. Beide PDFs werden gemeinsam aus abgeglichenen Quellen gebaut;
Änderungen während des Baus sperren die Übernahme.
[Berichtsbau](docs/methodenbericht/README.md#berichtsfassungen-und-pdf-bau)

Der öffentliche Zweig `main` trägt die laufende Entwicklung. Release-Auswahl
und Historienexport ändern dessen Abstammung und Entwicklungsnachweise nicht.
Die öffentliche Versionsreihe und der Entwicklungsstand stehen im
[Changelog](CHANGELOG.md).
