# KlimaCheck 0.2.0

Veröffentlicht am 14.12.2026. Alle Versionen: Konzept-DOI
[10.5281/zenodo.24750414](https://doi.org/10.5281/zenodo.24750414). Vorgänger: 0.1.0
([10.5281/zenodo.24750415](https://doi.org/10.5281/zenodo.24750415)). Voraussetzung: PALM 25.10.1.
Lizenzen: Software AGPL-3.0-or-later, Dokumentation CC BY 4.0. Vollständige Liste der Änderungen:
[CHANGELOG](../CHANGELOG.md).

Der [Methodenbericht zu 0.2.0](methodenbericht/0.2.0/README.md) bündelt
Modellbau, Unterricht, Rechenweg und Reproduktion dieses Releases.

## Beschreibung (DE)

KlimaCheck ist eine Web-Anwendung für Schule, Lehre und Planung, mit der sich das Mikroklima von Schulhöfen,
Straßen und Plätzen mit dem Stadtklimamodell PALM untersuchen lässt: Standort aus amtlichen offenen Daten aufbauen,
Ist-Zustand kartieren, Maßnahmen als Varianten setzen (Belag, Bäume, Entsiegelung), rechnen und Ergebnisse
vergleichen. Version 0.2.0 erweitert 0.1.0 vor allem in vier Bereichen:

- **Nutzerverwaltung:** Jede Anfrage braucht einen Zugang mit Login und Passwort. Rollen (Werkzeuge und Rechte) mit
  Abweichungen je Nutzer ersetzen die früheren Unterrichtsprofile; Projekte haben eine Projektleitung, Mitglieder
  und eine Teilen-Einstellung (Zugangsmodell 3). Datenschutz: Speicherfristen werden automatisch eingehalten,
  keine Kennungen in URLs, Härtung des Betriebs hinter einem Tunnel.
- **Modellbau und offene Daten:** Standorte aus DGM1, DOM1, Luftbild und Baumkataster (Hessen, NRW, Köln) mit
  Abrufprotokoll; Kartierung am Luftbild, Ist-Bestätigung, Material- und Profileditor mit eigener Bibliothek,
  PALM-Bäume direkt auf der Karte.
- **Rechnen:** Standardfälle (Schülerlabor, Klimaanpassung Stadt), LES-Läufe in Teilen mit Sicherungspunkten,
  Pausieren und Fortsetzen, Warteschlange im Einzelrechnerbetrieb, Ausgabeumfang je Fall, Schatten und
  Sonnenstunden aus PALM, PALM-Expertenmodus je Zugang.
- **Auswertung und Sprache:** zweisprachige Lauf- und Vergleichsberichte (DE/EN) mit Herkunft und Prüfsummen,
  räumliche Schnitte über alle gespeicherten Felder, Oberfläche, Kommandozeile und Hilfen in Deutsch und Englisch,
  textgrafischer Installer für Web- und Rechenknoten.

Bestehende Installationen von 0.1.0 stellen ihre Zugangsdatei mit `scripts/mitgliedschaft_umstellen.py` um (Plan
mit Änderungsliste, dann Freigabe); neue Installationen beginnen im Zugangsmodell 3.

## Abstract (EN)

KlimaCheck is a web application for schools, teaching and planning that uses the urban climate model PALM to
study the microclimate of schoolyards, streets and squares: build a site from official open data, map the current
state, add measures as variants (surfaces, trees, unsealing), run simulations and compare results. Version 0.2.0
extends 0.1.0 in four areas: user management (mandatory accounts with login and password, roles with per-user
deviations, projects with a project lead, members and sharing, automatic retention periods and hardening for
operation behind a tunnel); model building from open data (DGM1, DOM1, aerial imagery and tree registers for
Hesse, North Rhine-Westphalia and Cologne, mapping on aerial imagery, a material and profile editor, PALM trees
placed on the map); simulation (standard cases, LES runs in restartable segments, pause and resume, a local
queue, configurable output, shading and sunshine duration from PALM, a per-account PALM expert mode); and
bilingual evaluation (German/English run and comparison reports with provenance and checksums, spatial sections
across all stored fields, bilingual interface, command line and help, and a text-based installer for web and
compute nodes). KlimaCheck 0.2.0 requires PALM 25.10.1.
