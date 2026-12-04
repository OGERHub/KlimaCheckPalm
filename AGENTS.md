# Arbeitsregeln für KlimaCheck

Diese Regeln sind verbindlich für alle, die an KlimaCheck mitarbeiten. Sie gelten für Menschen
und KI-Werkzeuge. Der Abschnitt „Zusätzlich für KI-Assistenten“ konkretisiert deren Befugnisse.
Wenn `AGENTS.local.md` vorhanden ist, gilt sie für den jeweiligen Rechner zusätzlich und hat bei
lokalen Fragen Vorrang. Die Datei bleibt außerhalb der Versionsverwaltung.

## Orientierung

| Datei | Inhalt |
| --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Aufbau, Schnittstellen, Ablage und Betrieb |
| [SCIENCE.md](SCIENCE.md) | Modellphysik, Annahmen und Grenzen |
| [STATE.md](STATE.md) | Umgesetzter, geprüfter und offener Stand |
| [DECISIONS.md](DECISIONS.md) | Entscheidungen mit Datum und Begründung |
| [CHANGELOG.md](CHANGELOG.md) | Änderungen je Release |

## Arbeitsweise

- Prüfe den aktuellen Code, die relevanten Daten und die Dokumentation vor Änderungen und
  Aussagen über den Stand. Datiere ältere Befunde und gleiche sie mit neueren Entscheidungen ab.
- Stimme größere Umbauten, Löschungen und Datenumzüge mit den Projektverantwortlichen ab.
  Arbeite bei Umbauten in einem eigenen Branch. Halte beschlossene Änderungen zuerst in
  [DECISIONS.md](DECISIONS.md) fest. Verlinke ausführliche Dokumentation unter `docs/`.
- Dokumentiere wiederkehrende Aufrufe als Skript oder Rezept in [docs/werkzeuge.md](docs/werkzeuge.md).
  Ergänze für neue oder geänderte Bausteine gezielte Tests, möglichst mit einer unabhängigen
  Referenz wie einer analytischen Lösung, Messung oder dokumentierten PALM-Implementierung.
  Die vollständige Installationsprüfung steht in der [Installationsanleitung](install/README.md).
- Verwende für den Methodenbericht den jüngsten Commit der jeweiligen Quelldatei und
  berücksichtige neuere lokale Redaktionsänderungen. Die aktuelle deutsche Redaktion ist
  die Grundlage der englischen Fassung. Ersetze sie nicht durch ältere temporäre Entwürfe.
  Baue PDFs nur aus den abgeglichenen aktuellen Quellen und prüfe vor der Übernahme,
  dass sich diese während des Baus nicht geändert haben. Eindeutige Tippfehler dürfen korrigiert
  werden; formuliere die redigierten Berichtstexte ohne ausdrücklichen Auftrag nicht um.

### Sprache

- Dokumentation und Commit-Nachrichten können auf Deutsch oder Englisch verfasst werden.
  Die Nutzeroberfläche verwendet Sprachmodule mit deutscher und englischer Fassung. Das
  Admin-Interface darf englisch sein. Erläutere Fachparameter verständlich für fachfremde Nutzende.

### Daten, Quellen und wissenschaftliche Aussagen

- Halte Rohdaten, Geodaten, Messdaten, Raster und PALM-Ausgaben außerhalb des Code-Repositories.
  Verwende die getrennte Datenablage `KC_DATEN` und ihr Prüfsummen-Manifest. Dokumentiere für
  externe Daten Anbieter, Kennung, Zeitraum, Abrufdatum, Lizenz und Verarbeitung in `HERKUNFT.md`.
  [Ablage und Schnittstellen](ARCHITECTURE.md)
- PALM, PALM-meteo und palm_csd bleiben externe Abhängigkeiten. Dokumentiere bei Übernahmen
  den Quellstand, die Fundstelle und die Lizenz. Die vorgesehenen Patches liegen in `install/patches/`.
- Gib räumliche Parameter in Metern an. Kennzeichne Annahmen ohne Messgrundlage im Code und in
  der Dokumentation. Belege Ergebniszahlen mit tatsächlich ausgeführten Läufen, Datum und Commit.
  Kennzeichne Zielwerte und Benchmarkgrößen als Vorgaben.
- Unterscheide technische Fehler, numerische Ungenauigkeit und empirische Modellabweichungen.
  Falscher Zeitbezug und Bilanzfehler sperren die betroffene Rechnung. Messabweichungen begrenzen
  ihre Aussagekraft. Paritäts- und Energietests belegen die jeweils geprüfte Eigenschaft.
- Prüfe Quellen, URLs und DOIs. Führe zitierte Quellen in `docs/literatur/literatur.bib` und der
  erzeugten [Literaturliste](docs/literatur/literatur.md). Kennzeichne fehlende Primärbelege.

### Änderungen an der Dokumentation prüfen

```bash
python3 scripts/literatur.py --write
python3 scripts/pruefe_dokumentation.py
python3 web/hilfe_bauen.py
```

Vor dem Commit die erzeugten Dateien und Änderungen prüfen.

## Zusätzlich für KI-Assistenten

- Keine Rechteerhöhung, keine Prüfung auf privilegierte Rechte und keine Ausführung außerhalb der
  Sandbox. Das schließt `sudo`, `su`, `pkexec`, privilegierte Kontowechsel und Passwortabfragen ein.
  Installationsanleitungen richten sich an Betreiber und erteilen Agenten keine Rechtefreigabe.
- Verwende ausschließlich ausdrücklich freigegebene Anmeldewege. Lies keine Passwörter, Tokens,
  Schlüssel oder Sitzungsdaten aus Prozessumgebungen, Speicherabbildern, Logs oder anderen
  dafür nicht freigegebenen Quellen. Erzeuge daraus keine Sitzungen und umgehe keine Sperren.
- Belasse fremde unversionierte Arbeitsdateien außerhalb deiner Änderungen. Verwende für Tests
  und Modellläufe eigene Pfade. Änderungen an laufenden Diensten und aktiven Datenablagen
  brauchen eine ausdrückliche Freigabe.
- Dieses Repository führt seine gemeinsamen Regeln in `AGENTS.md`. Konfiguriere Werkzeuge,
  die diese Datei nicht automatisch laden, lokal so, dass sie vor der Arbeit gelesen wird.
