# AGENTS – verbindliche Arbeitsregeln

Gilt für alle, die am Repository arbeiten, Menschen wie KI-Assistenten. `CLAUDE.md` verweist hierher.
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

## Arbeitsweise

- **Nachlesen statt raten:** Vor jeder Aussage über den Bestand und vor jeder Änderung den Stand im Code, in den
  Daten und in der Dokumentation prüfen, nicht aus Erinnerung oder einer Sitzungszusammenfassung arbeiten. Das
  gilt besonders nach langen Sitzungen.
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
- **Tests:** Jeder neue oder geänderte Baustein bekommt einen Test, möglichst gegen etwas, das nicht aus dem eigenen
  Code stammt (analytische Lösung, Identität, Messung, PALM-Quelltext). Tests betreffen die jeweilige Komponente;
  nur echte technische Abhängigkeiten blockieren Arbeiten. Vollständig: `bash install/pruefen.sh`.
- **Fehlerarten trennen:** technischer Fehler, numerische Ungenauigkeit und empirische Modellabweichung getrennt
  behandeln. Ein falscher Zeitbezug oder eine fehlerhafte Bilanz sperrt die betroffene Rechnung; ein verfehlter
  Messgütewert begrenzt ihre Aussagekraft und stoppt keine unabhängige Entwicklung.

## Struktur und Daten

- `legacy/` ist eingefroren; `legacy/klimacheck-v0.8/app/core.py` behält den SHA-256 aus
  [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md). Legacy ist nur bei konkreten Übernahmen Referenz.
- PALM-, PALM-meteo- und palm_csd-Code (GPL-3.0) liegt außerhalb des Repositorys. Übernahmen nur mit Commit,
  Fundstelle und Lizenzprüfung; einzige Ausnahme ist der Patch in `install/patches/`.
- Rohdaten, Geodaten, Messdaten, Raster und PALM-Ausgaben gehören nie ins Code-Repository (auch nicht als
  git-lfs). Sie liegen im Datenordner (`KC_DATEN`, eigenes git mit Prüfsummen-Manifest, siehe
  [ARCHITECTURE.md](ARCHITECTURE.md)).
- **Externe Daten** (Messungen, Antriebe, Strahlung, Geodaten, Pläne) nur mit dokumentierter Herkunft: Anbieter,
  Station oder Kennung, Zeitraum, Abrufdatum, Lizenz und jeder Verarbeitungsschritt (`HERKUNFT.md`, Prüfsummen).
- Räumliche Parameter immer in Metern, nie in Zellen.
- Annahmen ohne Messgrundlage werden im Code und in der Dokumentation als Annahme benannt.
- **Unversionierte Dateien des Projektleiters** nicht anfassen und nicht committen: `docs/literatur/participation-*`,
  die Quell-.bib-Dateien in `docs/literatur/`, `docs/protokoll-*`, `docs/recherche-*`,
  `docs/entwicklung-und-ki-unterstuetzung.md`, `docs/quellcode-pruefbericht.md`, `validation/ergebnisse/*` ohne
  Freigabe.

## Zahlen und Quellen

- Zahlen in Dokumenten nur aus tatsächlich ausgeführten Läufen, mit Datum und Commit. Zielwerte und
  Benchmarkgrößen nur als ausdrücklich bezeichnete Vorgaben.
- Quellen und Links nur, wenn sie geprüft sind – keine DOIs oder URLs aus dem Gedächtnis. Jede zitierte Quelle
  steht in `docs/literatur/literatur.bib` und `literatur.md` (APA 7); Angaben ohne Primärbeleg sind dort als
  ZU PRUEFEN markiert. Zitate werden mit der Literatur verlinkt, aus der sie stammen.
- Ein bestandener Paritäts- oder Energietest ist keine Validierung und wird nie so bezeichnet.
- Für fremden Code die konkrete Lizenz und Nutzungsform prüfen; Herkunft, Quellstand und Lizenz dokumentieren.

## Sprache

Dokumentation, Commit-Nachrichten und Oberflächentexte auf Deutsch; Bezeichner im Code dürfen englisch sein.
Oberflächentexte für Nicht-Meteorologen verständlich (Parameterhilfe `web/klimacheck_web/parameter.json`).
