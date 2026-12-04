# KlimaCheck – Mikroklima verstehen, Räume klimaangepasst gestalten

KlimaCheck ist eine Webanwendung für nachvollziehbare Mikroklima-Szenarien in Schulhöfen
und Quartieren. Im Browser werden Varianten mit Bäumen, anderen Belägen oder veränderten
Gebäuden entworfen. KlimaCheck erzeugt die Eingaben für PALM, steuert die Läufe und stellt
Karten, Zeitreihen, Berichte und QGIS-Exporte bereit.

Der Oberflächenmodus verwendet vorgegebene Lufttemperatur und Wind. Die LES berechnet
zusätzlich die Strömung und den Tagesgang. Voraussetzungen für vergleichbare Aussagen
und Grenzen beschreibt [SCIENCE.md](SCIENCE.md).

![KlimaCheck-Oberfläche mit Untersuchungsgebiet und Ergebniskarten](docs/abbildungen/oberflaeche.png)

Die Aufnahme zeigt das Steinmühle-Fallpaar mit vorberechneten PALM-Ergebnissen:
links das Untersuchungsgebiet, rechts UTCI, mittlere Strahlungstemperatur und
Oberflächentemperatur. Die [Online-Demo](https://ogerhub.github.io/KlimaCheckPalm/) zeigt
sechs vorberechnete Zeitpunkte und erlaubt eine eigene Maßnahmen-Skizze.

## Installation und Benutzung

- [Installation auf Linux](install/README.md)
- [Webanleitung auf Deutsch](docs/web/de/anleitung.md) · [User manual in English](docs/web/en/anleitung.md)
- [Architektur](ARCHITECTURE.md) und [Standortpaket](spec/standortpaket.md)
- [Werkzeuge und Prüfungen](docs/werkzeuge.md)
- [Aktueller Stand der Release-Vorbereitung](STATE.md)

Datenablage, PALM-Arbeitsordner und lokale Zugangskonfiguration haben eigene Pfade.
Die Schnittstellen zwischen Projekt, Fall und Ausgabe stehen in
[der Ablagedokumentation](docs/ablage.md).

## Lizenz

Eigener Code steht unter [AGPL-3.0-or-later](LICENSE), eigene Dokumentation unter
[CC BY 4.0](LICENSE-DOKU). Die PALM-Abhängigkeiten werden über den [Installer](install/README.md)
bezogen. Die Patches behalten ihre angegebene GPL-Lizenz. Für Materialwerte und andere
Inhalte aus Drittquellen gelten die jeweiligen Herkunfts- und Lizenzangaben.

## Release und Zitierung

Dieses Repository enthält die Entwicklungsversion 0.1.0. Angaben zum Ausgangsstand
und zur Abnahme stehen in [STATE.md](STATE.md).

Der [Methodenbericht](docs/methodenbericht/README.md) beschreibt den Modell- und
Auswerteweg. Die [Zitierdaten](CITATION.cff) nennen die Autorinnen und Autoren der
Software in alphabetischer Reihenfolge.

## Entwicklung mit KI-Unterstützung

Rieke Ammoneit und Christoph Reudenbach haben die Entwicklung der vorliegenden
Fassung gemeinsam geleitet. Sie trafen die Entscheidungen über Konzeption,
wissenschaftlichen und didaktischen Entwurf, Softwarearchitektur und Umsetzung
und verantworten diesen Entwicklungsstand. Sie wählten die Kernliteratur,
setzten die fachlichen Schwerpunkte und die Fragen für weitere Recherchen und
beurteilten, welche Aussagen durch Quellen und Befunde gedeckt sind.

Generative KI hat umfangreiche Teile des Codes geschrieben und überarbeitet und
ergänzende Recherchen unterstützt. Zu den eingesetzten Werkzeugen gehörten
Claude, Codex, Gemini und Chat AI der GWDG über die Academic Cloud. Christoph
Reudenbach gab den Werkzeugen das gewünschte Verhalten, Randbedingungen und
Prüfkriterien vor und ließ unterschiedliche Modelle ihre Vorschläge und Befunde
gegenseitig prüfen. Viele Gegenprüfungen liefen in temporären Chats und wurden
nicht gespeichert. Der Ablauf lässt sich deshalb nur teilweise rekonstruieren.
[Offenlegung im Methodenbericht](docs/methodenbericht/Bericht.md#ai-usage-disclosure)
