---
title: "KlimaCheck 0.1.0"
subtitle: "Mikroklima verstehen, Räume klimaangepasst gestalten"
date: "Methodenbericht · Entwurf zur Freigabe"
lang: de-DE
documentclass: article
papersize: a4
fontsize: 11pt
geometry: "margin=22mm,top=20mm,bottom=20mm"
mainfont: "DejaVu Serif"
sansfont: "DejaVu Sans"
monofont: "DejaVu Sans Mono"
colorlinks: true
linkcolor: teal
urlcolor: teal
links-as-notes: false
header-includes:
  - \usepackage{fancyhdr}
  - \setlength{\textfloatsep}{12pt plus 2pt minus 2pt}
  - \setlength{\intextsep}{10pt plus 2pt minus 2pt}
  - \usepackage{ragged2e}
  - \usepackage{needspace}
  - \usepackage{fvextra}
  - \AtBeginDocument{\RaggedRight\fvset{breaklines=true,breakanywhere=true}}
  - \setlength{\emergencystretch}{2em}
  - \widowpenalty=10000
  - \clubpenalty=10000
  - \pagestyle{fancy}
  - \fancyhf{}
  - \fancyhead[L]{\small\sffamily KlimaCheck 0.1.0}
  - \fancyhead[R]{\small\sffamily Methodenbericht · Entwurf}
  - \fancyfoot[R]{\small\thepage}
  - \setlength{\headheight}{15pt}
output:
  pdf_document:
    latex_engine: xelatex
    keep_tex: true
---

**Rieke Ammoneit** · Institut für Geographiedidaktik, Universität zu Köln · [ORCID](https://orcid.org/0000-0003-1016-8336)\
**Christoph Reudenbach** · Fachbereich Geographie, Philipps-Universität Marburg · [ORCID](https://orcid.org/0000-0002-7476-3663)

## Zusammenfassung

KlimaCheck verbindet geographische Modellieraufgaben mit dem Mikroklimamodell PALM. Technisch werden ein Standortpaket das die notwendigen Modelldaten enthält, dokumentierte Maßnahmen und Wettervorgaben zu einem PALM-Simulationsaufruf verbunden. Karten, Tagesgänge, Modelloriginalfelder und exportierbare Berichte machen nachvollziehbar, welche Eingaben und Ausgaben der Simulation zugrunde liegen. KlimaCheck skaliert. Dieselbe lokale Installation von KlimaCheck kann Schulaufgaben im Browser bereitstellen und Forschungsarbeiten mit größeren Simulationsgebieten, turbulenzauflösender Rechnung und Fallserien unterstützen. Wiederverwendbare und editierbare Lern- und Anwendungspfade strukturieren und begleiten die Erkundungen, den Unterricht, Beteiligungsprozesse und Forschung.

Am Marburger Standort OpenData-Steinmühle wurden zwei archivierte Oberflächenläufe untersucht. Bei gleichem Wetterprofil und Gitter wurden auf 1.400 m² Pflasterzellen durch Rasen ersetzt. Die mittlere Oberflächentemperatur dieser Zellen lag gegen 15 Uhr Modellortszeit um 9,41 K unter dem Ist-Zustand, im gesamten Auswertekern um 0,14 K. Die mittlere Strahlungstemperatur und der UTCI änderten sich auf der Maßnahmenfläche um 2,15 K beziehungsweise 0,55 K. Der Bericht belegt die Änderungen in den PALM-Eingaben, weist Zeit- und Raumbezug der Auswertung aus und dokumentiert unabhängige Kontrollen. Die Werte beschreiben dieses Modellpaar unter vorgegebenem Wetter.

## Beiträge der Autorinnen und Autoren

Rieke Ammoneit und Christoph Reudenbach haben die Entwicklung gemeinsam konzipiert und umgesetzt. Sie haben Entwurf und Entscheidung zu verantworten. Die gesamte Konzeption, das wissenschaftliche und didaktische Design, die Konzeption der Softwarearchitektur und die Art der Realisierung ist von beiden Autoren in dieser Fassung zu verantworten. Ammoneit leitete den didaktischen Entwurf, Reudenbach den Arbeitsablauf der Mikroklimamodellierung. Beide wählten die Kernliteratur, setzten die fachlichen Schwerpunkte und die Fragen für weitere Recherchen und beurteilten, welche Aussagen die Quellen und Befunde tragen. Die Namen stehen alphabetisch.

## Offenlegung der KI-Unterstützung

Generative KI kam umfangreich zum Einsatz, darunter Anthropic Claude, OpenAI Codex, Google Gemini und Modelle über Chat AI der GWDG in der Academic Cloud. Einzelne Modellversionen und deren Anteil an einzelnen Arbeitsschritten sind über Protokolle fragmentiert dokumentiert. Die diversen KI-Werkzeuge erzeugten und überarbeiteten wesentliche Teile des Codes und halfen bei Fehlersuche, Tests, ergänzender Literaturrecherche, Dokumentation und Berichtsentwurf sowie bei Auswerte- und Abbildungsskripten.

Christoph Reudenbach formulierte Verhalten, Randbedingungen und Abnahmekriterien, ließ Modelle Vorschläge und Befunde wechselseitig prüfen und entschied über die Übernahme und steuerte die KI-Nutzung. Gegenprüfungen liefen in temporären Chats verschiedener KI-Instanzen und Anbieter. Die technischen Nachweise für diesen Bericht stehen in Abschnitt 5.

\tableofcontents

# 1. Zweck und didaktischer Entwurf

## 1.1 Modellieren als geographische Kern-Tätigkeit

Eine Frage wie „Wo würde ein zusätzlicher Baum am Nachmittag die Hitzebelastung mindern?“ enthält mehrere Entscheidungen. Was gilt als Hitzebelastung? Wo halten sich Menschen auf? Welche Tageszeit und Wetterlage sind für die Frage relevant? Welche Größen können aus dem Modell gelesen werden? KlimaCheck macht diese Prozesse und Entscheidungen am Untersuchungsraum sichtbar, da Nutzer*innen ihre Maßnahme(n) gestalten und editieren und in faktisch Echtzeit die Ergebnisse visualisieren und auswerten können. Ausgehend von einem Ist-Zustand ist ein Szenario die begründete oder explorative Änderung dieser Ausgangslage. Die Ergebnisse sind oft komplex. Sie werden erst im Zusammenhang mit der Maßnahme, dem Wetter, dem gewählten Modell und der Nutzung des Raumes verständlich.

Der didaktische Entwurf knüpft an das Modell geographischer Modellierkompetenz von [Ammoneit et al. (2019)](https://doi.org/10.1553/gw-unterricht156s19) an. Räumliche Zusammenhänge zu modellieren umfasst die begründete Auswahl von Merkmalen, das Arbeiten mit räumlichen Modellen und die Beurteilung ihrer Aussagekraft. Die Arbeit von [Ammoneit et al. (2024)](https://doi.org/10.1080/03098265.2023.2250991) zeigt die Bedeutung, computerbasiertes Modellieren in der geographischen Hochschullehre einzusetzen, und zeigt die komplexe Herausforderung räumlich wirksames Prozessverständnis zu erlangen. Zur Minimierung von technischen Zugangsschwellen leistet eine konfigurierbare graphische Nutzerschnittstelle (Web-GUI) in KlimaCheck den Zugang zur Modellierungssoftware, und ermöglicht den Lernenden die Frage, die räumliche Abgrenzung, die Prozesshypothese und die Auswertung selbst zu entwickeln. Die Lernwirksamkeit von KlimaCheck ist eine zu untersuchende offene Frage.

## 1.2 Anwendungspfade in der Software

KlimaCheck bezeichnet einen wiederverwendbaren Ablauf in der Oberfläche als **Lernpfad**. Ein solcher Anwendungspfad bündelt eine Einleitung oder Fragestellung mit einer geordneten Folge von Schritten. Jeder Schritt hat einen Titel und einen erläuternden Text oder Auftrag. Ein erwartetes Arbeitsprodukt, ein Bild und Kartenaktionen können hinzukommen. Ein Schritt kann etwa einen Ort erläutern, eine Beobachtung anleiten oder den Vergleich vorhandener Ergebnisse aufrufen. Neben typischen Standardfällen können konkrete Fragestellung und Arbeitsaufträge selbst erzeugt und publiziert werden. Hierfür gibt es einen grundlegenden Produktionspfad und Unterstützungswerkzeuge.

Die Vorlagen greifen verschiedene Einsatzweisen auf. **Erkundung** ordnet Beobachtungen zu einem Ort. **Beteiligung** hält Ausgangslage, Perspektiven und Beiträge fest. **Forschung** gliedert eine Untersuchung nach Fragestellung, Annahmen, Daten, Vorgehen, Befund und Grenzen. Lehrkräfte können Kompetenzziele und erwartete Arbeitsprodukte verändern, ergänzen oder löschen. In Beteiligungsprozessen kann derselbe Aufbau zum Sammeln begründeter Ortsbezüge genutzt werden. In einer Forschungsarbeit kann er eine Auswertung anleiten und auf die verwendeten Daten und Annahmen hinweisen. Diese Beispiele skizzieren lediglich die Möglichkeiten des Lernpfadsoftwaremoduls. Hier ausgearbeitet ist das Beispiel einer Mikroklima Studie an der Steinmühle / Marburg.

**Erstellen und wiederverwenden.** In der Bibliothek lassen sich vorhandene Lernpfade öffnen, neue Lernwege beginnen, Vorlagen mit ihren Schritten und Bildern ansehen oder  kopieren sowie strukturierte MD- und QMD-Dateien als fertige externe Lernumgebungen importieren. Die illustrierte Vorlage **Vom Hotspot zur Maßnahme** ist in der Vorlagenauswahl vorausgewählt. Das geführte Formular bearbeitet jeweils eine Sprachfassung. Der Markdown-Editor zeigt den Pfad als zusammenhängenden Text, hebt die Syntax farbig hervor und bietet Schaltflächen für Fett- und Kursivschrift, Listen und Links. Schritte lassen sich umsortieren. Eigene PNG- und JPEG-Bilder können einem Schritt zugewiesen oder in dessen Text eingebettet werden. Der Pfadtitel ist der Name in der Bibliothek. Vorlagen können als Markdown-Dateien heruntergeladen werden.

**Sprache.** Oberflächensprache und Inhaltssprache sind getrennt. Das Sprachmodul stellt Beschriftungen, Hilfen und Meldungen des Editors auf Deutsch und Englisch bereit. Die Verfassenden können mit einer Fassung beginnen und die andere später im selben Pfad ergänzen. Beide Fassungen teilen die Schrittfolge, Bilder und Kartenaktionen. Beim Lesen erscheint der Text in der gewählten Sprache, soweit vorhanden. Bei leeren Feldern verwendet die Oberfläche die vorhandene Fassung. Der Wechsel der Oberflächensprache erhält den geöffneten Entwurf.

**Zuordnen und durchführen.** Ein Pfad kann ohne Projekt und Lernzugang gespeichert werden. Über ein Profil erhält er später einen konkreten Standort und bei Bedarf ein geprüftes Ist-/Maßnahmenpaar. Berechtigungen für Projekt, Szenarien und Werkzeuge gelten auch im Pfad. Für einen Ergebnisvergleich prüft der Server die Sichtbarkeit beider abgeschlossenen Oberflächenläufe und deren Gitter, Raumbezug, Antrieb und Zeitreferenz. Im schwebenden Fenster bleiben Aufgaben und Notizen beim Kartenarbeiten erreichbar. Notizen lassen sich als Text herunterladen und bleiben bis zum Neuladen in der geöffneten Seite. Häkchen dienen der eigenen Fortschrittskontrolle. Der Simulationsassistent konfiguriert die Rechenfälle in der getrennten Simulationsplanung.

## 1.3 Vom Hotspot zur begrenzten Aussage

Der bebilderte Hochschulpfad verbindet eine satellitengestützte Beobachtung der Oberflächentemperatur mit einer Prozesshypothese und einer modellierten Variante. Er führt über fünf Arbeitsschritte:

1. **Hotspot und Frage.** Ort, Temperaturgröße und Zeitpunkt angeben und eine räumlich prüfbare Frage formulieren.
2. **Prozesshypothese.** Erwartete Wirkung und Mechanismus benennen, etwa veränderte Einstrahlung durch einen Baum oder eine andere Oberflächenenergiebilanz nach Entsiegelung.
3. **Eine Maßnahme.** Die Variante räumlich abgrenzen und erläutern, welche Merkmale des Ist-Zustands geändert werden.
4. **Befund oder Prognose.** Für ein vorhandenes Laufpaar Größe, Auswertezone und Zeit ausweisen. Bei fehlenden Ergebnissen die Erwartung als Prognose festhalten.
5. **Urteil und Grenze.** Den Befund auf die Eingangsfrage beziehen und angeben, welche Schlussfolgerung eine weitere Rechnung oder Messung erfordert.

Die kürzere Steinmühle-Aufgabe und die Vorbereitung für eine Lerngruppe stehen in Anhang A. Am 2. Dezember 2026 wurde der Editorstand `7edaf67` durch automatisierte Prüfungen zu Vorlage, Import, Formatierung, Sprachwechsel und Speichern abgesichert. Im lokalen Adminbrowser wurde der Arbeitsablauf bis zum Speichern unter eigenem Pfadtitel bestätigt. Der Projektleiter hat den Durchlauf mit einem normalen Lernzugang auf Deutsch und Englisch am 04.12.2026 als abgeschlossen bestätigt. Die Frage, wie gut Lernende Modellannahmen und Befunde begründen, erfordert eine eigene didaktische Untersuchung.

# 2. Modellierungsansatz

## 2.1 Zwei Rechenwege für unterschiedliche Fragen

PALM berechnet die Physik. KlimaCheck bereitet die Eingaben auf, steuert die Läufe und leitet Auswertegrößen aus den gespeicherten Feldern ab. Die öffentliche Installation bezieht PALM 25.10.1 in der Quellrevision `d0c15822`. Zur Modellphysik und zu räumlichen Eingaben siehe [Maronga et al. (2020)](https://doi.org/10.5194/gmd-13-1335-2020) und [Heldens et al. (2020)](https://doi.org/10.5194/gmd-13-5833-2020).

**Rechenweg**

- **Oberflächenmodus.** PALM-Vorlauf mit Ausgaben während des Vorlaufs. Die Rechnung endet, bevor die zeitabhängige Atmosphäre integriert wird.
- **Large-Eddy-Simulation (LES).** Nach dem Oberflächenvorlauf wird die zeitabhängige Strömung unter den gesetzten Anfangs- und Randbedingungen aufgelöst.

**Atmosphäre**

- **Oberflächenmodus.** Luftzustand und Wind sind vorgegeben. Der Vorlauf nutzt in dieser Konfiguration wolkenlose Strahlung.
- **Large-Eddy-Simulation (LES).** PALM-meteo erzeugt den dynamischen Treiber. Offline-Nesting liefert die Randwerte an Seiten und Oberrand, synthetische Turbulenz dient dem Einlass.

**Geeignete Fragen**

- **Oberflächenmodus.** Muster von Oberflächentemperatur, Strahlungsumgebung und Hitzebelastung unter gemeinsam vorgegebenen atmosphärischen Bedingungen.
- **Large-Eddy-Simulation (LES).** Fragen nach lokaler Strömung und dem gekoppelten Austausch von Wärme und Feuchte bei hinreichend begründetem Gitter, Antrieb und Zeitfenster.


Ein Idealtag ist ein kontrolliertes Modellangebot mit gesetzten Temperatur- und Feuchteparametern, Ort, Datum und Windprofil. Für LES können auch vorbereitete Stationszeitreihen oder Testreferenzjahre in das Antriebsformat überführt werden. Eine Punktmessreihe allein liefert keine räumlichen Randprofile. Diese werden unter dokumentierten Annahmen aufgebaut. Die Strahlungsoption des LES-Treibers und die Clear-Sky-Bedingung im Vorlauf werden gesondert behandelt. Ein Praxisbeispiel wie ein Schulhofvergleich sollte deutlich angeben, welcher Weg verwendet wurde.

## 2.2 Auswertekern, Umgebung und Gitter

Der **Auswertekern** umfasst die Zellen, für die Karten und Kennzahlen ausgewertet werden. Der Fall kann real kartierte Umgebung aufnehmen. Ein Gebäude außerhalb des Kerns kann die Besonnung oder Strömung im Kern beeinflussen. Weiter außen ergänzt der Fallbau, wo konfiguriert, einen modellierten Randpuffer. Die Umgebung und der Puffer erfüllen unterschiedliche Aufgaben und werden in der Auswertung vom Kern getrennt. Das gemeinsame Gitter eines Szenariopaars soll auch unterschiedliche Gebäudehöhen der Varianten aufnehmen können. Für quantitative Vergleiche müssen Kernmaske, Zellgröße, Orientierung, Projektion und Rasterlage zusammenpassen.

Die LES ist empfindlich gegenüber dem gewählten Ausschnitt, der Behandlung des Einlasses und der Höhe des Rechengebiets. Ein kleines Gebiet mit synthetischem Einlass steht für die untersuchte lokale Konfiguration. Die Entwicklung der großräumigen Grenzschicht bleibt eine Randannahme. Für einen konkreten Standort sind Puffer, Kontext und zeitliche Mittelung fachlich zu begründen.

## 2.3 Temperatur- und Komfortgrößen

- Die **Oberflächentemperatur** beschreibt die modellierte Oberfläche. Der verwendete Speicherwert `tsurf*_xy` wird von Kelvin in Grad Celsius umgerechnet.
- Die **mittlere Strahlungstemperatur** $T_{\mathrm{mrt}}$ beschreibt die auf den Menschen wirkende Strahlungsumgebung. Im archivierten Oberflächenmodus stammt sie aus der 3D-Ausgabe `rtm_mrt`. KlimaCheck nimmt je Rastersäule den größten gültigen Wert im gespeicherten Strahlungsgitter und erhält die Maske leerer Säulen.
- Der **Universal Thermal Climate Index (UTCI)** verbindet Lufttemperatur, Feuchte, Wind in 10 m und $T_{\mathrm{mrt}}$. KlimaCheck berechnet ihn mit pythermalcomfort nach [Bröde et al. (2012)](https://doi.org/10.1007/s00484-011-0454-1) und [Tartarini & Schiavon (2020)](https://doi.org/10.1016/j.softx.2020.100578). Im Oberflächenmodus werden der Luftzustand aus den gespeicherten vorgegebenen Feldern und der Wind aus dem Antriebsprofil mit $T_{\mathrm{mrt}}$ verknüpft. Bei LES nimmt der Ergebnisleser Luft und Wind zuerst aus der geländefolgenden Maskenausgabe in 1,5 m über Grund, ohne Maske aus den 2-m- und 10-m-Diagnosen und sonst aus den gespeicherten Schnittebenen. Wind aus Maske und Schnittebenen wird auf 10 m umgerechnet. $T_{\mathrm{mrt}}$ stammt in der LES aus der BIO-Ausgabe.

Zeitlich gemittelte Eingänge in den UTCI und das Mittel der bereits berechneten UTCI-Momentanwerte sind verschiedene Auswertungen. Für wissenschaftliche Arbeiten gehören Eingangsgrößen, Höhenbezug, Ausgabeart und Mittelungsfenster zum Befund.

# 3. Vom Standort zum nachprüfbaren Ergebnis

![Arbeitsablauf vom Standortpaket zum Ergebnis. Das vorbereitete Szenario und der gespeicherte Fall machen die Verbindung zwischen Zeichnung, PALM-Eingabe und Ergebnis prüfbar.](figures/de/workflow.pdf){width=100%}

## 3.1 Standortpaket, Szenario und Fall

Das **Standortpaket** bündelt Georeferenz, Zellgröße, Geländehöhen, Gebäudemerkmale, Boden- und Vegetationsklassen und, soweit vorhanden, lokal definierte Materialien. Es hält automatische Ableitungen, manuell kartierte Merkmale und Standardzuordnungen auseinander. Materialcodes sind Verweise auf einen Katalog oder einen Paketsatz. Der PALM-Adapter übersetzt die bereitgestellten Merkmale in Baustoff-, Oberflächen-, Boden- und Vegetationsparameter. Die tatsächlich verwendeten Felder stehen im gespeicherten statischen Treiber.

Ein **Szenario** hält Maßnahmen und ihre Ausführungsreihenfolge fest, etwa ein Polygon mit neuem Bodenbelag, einen Baum oder eine Dachbegrünung. Der **Fall** verbindet das Szenario mit Wetter, Vorlauf, Raumbezug, Gitter und Ausgabeprofil. Die Spezifikation des Fallrezepts unterscheidet Bezeichnungen und Notizen von rechenwirksamen Eingängen. Vorbereitete Eingabedateien, darunter der Static Driver, die Namelist und bei LES der dynamische Treiber, erlauben die spätere Prüfung unabhängig von weiteren Änderungen am Projekt. Ältere Fälle können weniger Herkunftsangaben besitzen. Eine Kopie aus dem Bauzeitpunkt, ein bestätigter Dateihash und eine spätere Zuordnung nach Datum werden im Laufbericht unterschiedlich ausgewiesen.

## 3.2 Karte, Vergleich, Bericht und Export

Eine Kartenablesung verbindet Rasterwert, Ausgabezeit und Zellposition. Unter **Ergebnisse** sind die abgeleiteten Karten nach Themen wie Komfort, Luft und Energiebilanz gruppiert. Die Karten einer Gruppe werden beim Öffnen geladen. **PALM-Originalfelder** stehen in einer eigenen Auswahl am Lauf. Die Namen der Originalfelder geben Variable, Einheit, Ebene und Zeitbezug an, soweit diese vorliegen. Eine gekennzeichnete Vorschau aus einem laufenden Fall kann weniger Felder enthalten als der abgeschlossene Lauf.

Der **Tagesgang** zeigt gespeicherte Zeitpunkte für einen Messpunkt oder das Mittel einer gewählten Fläche. Ein Klick in die Ganglinie oder das Ziehen der Zeitmarke wählt die nächstliegende gespeicherte Ausgabe. Beim Loslassen lädt die Oberfläche die Karten für diese Zeit. Tagesgang und räumlicher Schnitt lassen sich separat öffnen. Wenn die Simulationsplanung eingeklappt ist, bleibt der Trenner zwischen Untersuchungsgebiet und Ergebnissen verstellbar.

Die **Vergleichskarte** prüft Form, Koordinatenreferenz und affine Rastertransformation und sucht für den gewählten Zeitpunkt die zeitlich nächstliegende Ausgabe in Modellortszeit. Die Reihenfolge der beiden Kartenläufe legt das Vorzeichen fest. Der **Vergleichsbericht** verwendet die Rollen **Ist − Soll**, paart nach Ausgabeindex und legt die beiden Modellortszeiten offen. Auch der Bericht prüft vor der Subtraktion Rasterform, gespeichertes Koordinatenreferenzsystem und affine Rastertransformation des Auswertekerns. Fehlt der Raumbezug oder stimmt er nicht überein, wird kein Vergleichsbericht geschrieben. Die Steinmühle-Auswertung in Abschnitt 4 prüft vor der Subtraktion identische gespeicherte Zeitachsen.

Der **Einzelbericht** rendert Deutsch und Englisch aus einem validierten JSON-Bericht. Je Kennzahl hält er Datei und Variable, Zeitbezug, gültige Kernzellen sowie den belegten Höhen- und Mittelungsbezug fest. Eine Laufmappe dokumentiert zusätzlich verfügbare Eingaben, Materialgrundlagen, Wetter und Ausgaben samt Prüfsummen. GeoTIFF eignet sich zur GIS-Auswertung von Rasterergebnissen. Der Modelleingabeexport stellt bei unterstützten Fällen den vorbereiteten Standortzustand als NetCDF und GeoPackage sowie die ursprünglichen vorbereiteten Eingabedateien in einem separaten NetCDF-Eingabearchiv bereit.

# 4. Fallbeispiel OpenData-Steinmühle

## 4.1 Standort und gepaartes Experiment

Der Standort repräsentiert die Steinmühle in Marburg. Gebäudegrundrisse und -höhen stammen aus hessischen LoD2-Daten des HVBG. OpenStreetMap lieferte unter anderem Vorschläge zur Oberflächenzuordnung, die in QGIS aufbereitet und ergänzt wurden. Für unkartierte Flächen bleibt eine Standardzuordnung. Das ist bei der Interpretation einzelner Flächen zu berücksichtigen. Der Versuchsaufbau ersetzt im Soll ein rechteckiges Pflasterfeld durch Rasen.

**Wetter.** Profil `heiss37_r180`, Temperaturparameter 21 und 37 °C, relative Feuchteparameter 43 und 75 %, Wind mit 2 m/s in 10 m aus Süden. Diese Werte beschreiben die Profileingaben.

**PALM-Namelist.** Bytegleich. 24 h Vorlauf, `end_time = 0`, wolkenlose Strahlung, Ausgabe im Vorlauf im nominalen Takt von 30 Minuten. Bodenfeuchte als Modellvorgabe 0,25 m³/m³ in allen Bodenschichten.

**Rechengitter.** 336 × 400 × 56 Zellen, horizontal 1 m. Vertikal zunächst 1 m, Streckung ab 21 m, Modellobergrenze rund 131 m laut Fallprotokoll.

**Auswertekern.** 299 × 305 m, identische Kernmaske und affine Lage, EPSG:25832. Modellnord entspricht im Beispiel Gitternord.

**Maßnahme.** 40 × 35 m beziehungsweise 1.400 Zellen. Südwestecke 482895 m Ost, 5624322 m Nord.


Beide Läufe wurden am 15. November 2026 abgeschlossen.

- **Ist** `kc_opendata_steinmuehle_ist_ofl_3`
- **Soll** `kc_opendata_steinmuehle_dc_entsiegelung_ofl_3`

Beim erneuten Abgleich am 2. Dezember 2026 gegen den Ergebnisleser aus `86f1a1a` wurden 17 Variablen der beiden vollständigen statischen Treiber verglichen. `pavement_type` und `vegetation_type` ändern sich je in 1.400 Zellen, `surface_fraction` in 2.800 Werten, je zwei Flächenanteile in denselben Zellen. Außerhalb der Maßnahmenfläche ändern sich keine Variablenwerte. Die SHA-256-Summen der Treiber und der Ergebnisdateien stehen in `steinmuehle-check.json`. Die exakte Arbeitskopie beim historischen Fallbau ist aus den Metadaten nicht ermittelbar. Dem Bau unmittelbar vorausgehende Reflog-Stände `6878687` und `4f6321f` enthalten denselben Fallbaucode. `86401d5` ist für den späteren Bericht und die Ablage belegt.

## 4.2 Zeit- und Stichprobenauswahl

Der betrachtete Zeitpunkt ist die gespeicherte Ausgabe am nächsten zu 15:00 Uhr Modellortszeit am modellierten 20. Juli 2026. Sie hat in beiden Fällen den nullbasierten Index 41. Die NetCDF-Achse beginnt mit der Referenz 16:00 UTC. Der gespeicherte Achsenwert −10796,404 s entspricht rund 13:00:03 UTC beziehungsweise 15:00:03 Modellortszeit. Negative Zeiten sind hier Ausgaben vor dem Ende des Vorlaufs. Simulationsdatum, Achsenreferenz und Zeitpunkt der Durchführung sind getrennte Angaben.

Das Vorzeichen aller Auswertungen in diesem Kapitel ist **Ist − Soll**. Für eine Größe werden pro Zone dieselben Zellen mit gültigen Werten in beiden Fällen verwendet. Für den Tagesgang bleibt die Schnittmenge der gültigen Maßnahmenzellen auch über die Zeit fest. Alle 1.400 Zellen waren in den 19 ausgewerteten Tagesausgaben gültig. So kann weder eine wechselnde räumliche Stichprobe noch ein unterschiedlicher Ausgabezeitpunkt die Kurven auseinanderziehen.

![Oberflächentemperatur am gemeinsamen Zeitpunkt nächst 15:00 Uhr Modellortszeit. Die Ist- und Soll-Karte haben dieselbe Farbskala. Der Rahmen markiert die Maßnahmenfläche. Positive Differenzen bedeuten niedrigere Werte im Soll. Geodatenquellen HVBG Hessen und © OpenStreetMap-Mitwirkende, [ODbL-Hinweise](https://www.openstreetmap.org/copyright).](figures/de/surface-comparison.pdf){width=100%}

## 4.3 Ergebnisse und Einordnung

| Größe | Gültige Zellen im Kern | Ist / Soll auf der Maßnahme (°C) | Δ Maßnahme (K) | Δ Kern (K) |
|:-------------------------|--------------:|:--------------------------|------------:|-----------:|
| Oberflächentemperatur | 91.195 | 46,65 / 37,24 | +9,41 | +0,14 |
| Mittlere Strahlungstemperatur | 81.895 | 77,84 / 75,70 | +2,15 | +0,05 |
| UTCI | 81.895 | 46,28 / 45,73 | +0,55 | +0,01 |

Die Maßnahme umfasst 1,54 % des Kerns. Auf den 89.795 Oberflächenzellen außerhalb des Rechtecks beträgt die mittlere Oberflächendifferenz am ausgewählten Zeitpunkt rund 0,00010 K. Das zeigt, warum die starke Änderung im Rechteck im Kernmittel weitgehend verschwindet. Innerhalb des Rechtecks liegt die mittlere Strahlungsdifferenz zwischen Ist und Soll bei 2,15 K. Die mittleren 90 % der zellweisen Differenzen liegen dort zwischen 1,42 und 2,50 K. Die Streuung beschreibt die räumliche Variation der Modellwerte. Sie ist kein Konfidenzintervall. Die kleinere UTCI-Differenz ist im Rahmen der gemeinsamen Luft- und Windvorgaben zu lesen.

![Tagesgang der mittleren Oberflächentemperatur auf denselben 1.400 Maßnahmenzellen. Jeder Punkt entspricht einer gespeicherten Ausgabe. Die senkrechte Linie markiert die Karte gegen 15 Uhr.](figures/de/daytime-cycle.pdf){width=100%}

Die mittlere Oberflächendifferenz steigt von 2,42 K gegen 09:00 Uhr auf 9,75 K in der Ausgabe gegen 16:30 Uhr, dem höchsten Wert der 19 ausgewerteten Zeitpunkte. Um 18:00 Uhr beträgt sie 9,41 K. Die Ganglinie bezieht sich auf den modellierten Tagesverlauf auf der Maßnahmenfläche. Aus diesem Paar lässt sich weder die Änderung der lokalen Lufttemperatur noch der Windwirkung ableiten. Für andere Wetterlagen, Flächenarten und Geometrien wäre das Experiment mit entsprechend gepaarten Eingaben zu wiederholen.

# 5. Prüfbelege und Grenzen

## 5.1 Auswertung und Export des Fallpaars

**Eingabevergleich.** Wetterdateien, Namelists und Kernmasken paarweise bytegleich. Vollständiger Vergleich der Variablenwerte beider statischen Treiber auf die Maßnahme begrenzt.

**Oberflächentemperatur.** Direktes Auslesen der NetCDF-Werte, Umrechnen von Kelvin und Drehen der Zeilenorientierung stimmt für beide Fälle und alle 19 ausgewerteten Tagesausgaben exakt mit dem Ergebnisleser überein, einschließlich fehlender Zellen.

**Strahlungstemperatur.** Direktes Auslesen und Reduzieren von `rtm_mrt` ergibt am gewählten Zeitpunkt in beiden Fällen dasselbe Feld wie der Ergebnisleser.

**UTCI und GeoTIFF.** Je drei Zellen pro Fall gegen die separat kompilierte PALM-Routine `calculate_utci_static` geprüft. Größte Abweichung unter 0,017 K. Die GeoTIFF-Werte stimmen mit den ungerundeten KlimaCheck-Werten bis auf 0,000002 K überein. Die Karten-API liefert dieselben Werte auf zwei Dezimalstellen gerundet. Prüfung vom 2. Dezember 2026, Codebasis `63e9ef2`.

**Browser.** Lokale Browser-Prüfseite mit dem tatsächlichen KlimaCheck-Kartenleser bestand die Einzellenprüfung. Sichtbar waren 45,57 °C UTCI am Soll-Zeitpunkt gegen 15:00 Uhr bei 482914,5 m Ost und 5624339,5 m Nord.


Die UTCI-Prüfung vergleicht Rechenverfahren an ausgewählten gleichen Eingängen. Sie misst damit weder die Vorhersagegüte des PALM-Strahlungsfelds noch die Repräsentativität der vorgegebenen Luft. Dateihashes sichern die Zuordnung der Belege zu dieser Auswertung. Die Browserprüfung des Kartenlesers deckt einen engeren Umfang ab als die Abnahme von Installation, Webserver und gesamtem Ergebnisablauf.

## 5.2 Weitere technische Untersuchungen

**Transport vorbereiteter Eingaben.** Im synthetischen Exportvergleich vom 18. November 2026 blieb ein 50 × 50 m großes, um 90° gedrehtes Gitter bei der Rücklesung erhalten. Die 2.500 Zellgeometrien stimmten mit der analytischen Lage überein. Sieben gespeicherte vorbereitete Dateien hatten nach der Extraktion dieselben SHA-256-Summen. Codebasis `cc51895` mit ergänzten Exportfunktionen, die im damaligen Protokoll durch Datei-Hashes identifiziert werden. Der Test prüfte Geometrie, Feldwerte und Dateitransport. Ein weiterer synthetischer Test am 2. Dezember auf `d56b017` prüfte NetCDF und GeoPackage in der Release-Kopie.

**Puffersensitivität einer frühen LES.** Am 11. November 2026 wurden zwei Pufferkonfigurationen (`kc_tag_v1`, `kc_tag_v2`) bei gleichem Antrieb und 100 × 100 m großem Schulhofkern verglichen. Die drei Puffermaße wurden von 15/21/10 m auf 30/44/15 m vergrößert. Die mittleren absoluten Zellabweichungen im Kern blieben unter den vorab gesetzten Schwellen für diese Szene. Das 95. Perzentil lag bei einzelnen Größen darüber. Das Ergebnis illustriert den Unterschied zwischen einer stabilen zusammengefassten Aussage und der Empfindlichkeit einzelner Zellen. Bericht und Daten wurden in `cf8c976` dokumentiert.

| Größe | Mittlere absolute Abweichung | 95. Perzentil | Vorgabe für den Mittelwert |
|---|---:|---:|---:|
| Potenzielle Temperatur | 0,076 K | 0,256 K | 0,2 K |
| Windgeschwindigkeit | 0,074 m/s | 0,178 m/s | 0,1 m/s |
| Mittlere Strahlungstemperatur | 0,26 K | 0,64 K | 1,0 K |
| UTCI | 0,78 K | 2,06 K | 1,0 K |

Potenzielle Temperatur und Wind wurden für 12:30–13:00 Uhr in 1,5 m Höhe gemittelt. Die Strahlungs- und Komfortgrößen sind Momentanwerte der damaligen PALM-BIO-Ausgabe um 13 Uhr. Daraus folgt keine allgemeine Schwelle für neue Szenarien. Ein früher Modusvergleich am selben Hof (`kc_ofl_v1`, `kc_tag_v1`, dokumentiert am 11. November in `6611f44`) ergab gegen 13 Uhr eine im Kern um 3,49 K höhere mittlere Oberflächentemperatur in der LES. Antriebskurve, aufgelöster Austausch und Laufphase wirkten gemeinsam. Der Befund zeigt die Empfindlichkeit gegenüber der Rechenkonfiguration.

## 5.3 Wissenschaftliche Weiterarbeit

Für eine belastbare LES-Szenarienstudie wären ein gepaartes Ist/Soll-Experiment, dokumentierte Wiederholungen mit veränderter Zufallsfolge und vorab festgelegte Auswertungszonen und Zeitfenster zu ergänzen. Ein Vergleich mit Messungen benötigt passende Höhen, Standorte, Zeitbasis und Wetterbedingungen. Technische Parität, numerische Sensitivität und empirische Modellgüte sind getrennte Nachweise. Ein eigenständiger wissenschaftlicher Artikel ist vorgesehen und soll zunächst als Preprint erscheinen. Der vorliegende Methodenbericht begleitet die Softwarefreigabe und dokumentiert die vorhandenen Methoden und Belege.

# 6. Verteilung, Betrieb und Skalierung

## 6.1 Installation ohne HPC-Zugang

Der Zugang zur Software ist als **selbst betreibbare Browseranwendung** angelegt. Eine Einrichtung kann auf einem einzelnen Debian- oder Ubuntu-Rechner erfolgen. Im Modus `gesamt` laufen Webserver, Warteschlange und PALM auf demselben Rechner. Der Installer richtet die Python-Umgebung ein und bezieht den festgelegten PALM-Quellstand mit MPI, NetCDF, FFTW und weiteren erforderlichen Systembibliotheken. PALM und seine Arbeitsdateien liegen in eigenen Verzeichnissen. Das Installationspaket umfasst den Quellcode, eine Anleitung, kleine synthetische Beispiele und eine Prüfprozedur. Ein HPC-Konto, eine zentrale Recheninfrastruktur oder ein externer Simulationsdienst sind für diesen Weg keine Voraussetzung. Die Einrichtung setzt einen passenden Linux-Rechner und die zur Installation der Abhängigkeiten erforderlichen Rechte voraus.

Für Schulen kann eine Lehrkraft oder die lokale IT die Anwendung auf einem Rechner bereitstellen. Lernende arbeiten im Browser auf den freigegebenen Projekten. Vorberechnete Karten und Tagesgänge stehen für Unterricht ohne Wartezeit auf einen Modelllauf zur Verfügung. Ein kleiner Oberflächenfall ermöglicht zusätzlich eine eigene Rechnung. Laufzeit und Speicherbedarf hängen vom Standort, von der Gitterweite und den angeforderten Ausgaben ab. Der Projektleiter hat die Abnahme auf einem zweiten Rechner am 04.12.2026 als abgeschlossen bestätigt.

## 6.2 Was mit Forschungsfragen mitskaliert

**Ein Unterrichtsfall.** Kleine synthetische Szene, freigegebene Werkzeuge und vorberechnetes Paar oder eigener Oberflächenlauf. Der Schulhof-Rauchtest ist auf dem vorhandenen Einzelrechner abgeschlossen.

**Fallserie für Abschlussarbeit oder Forschung.** Gleiches Fallrezept über Web und Kommandozeile, lokale Warteschlange, Batch-Läufe und Export nach QGIS oder NetCDF. Kerne und verfügbarer Speicher begrenzen parallele Starts. Ein Ressourcenplan ist eine Zulassungsabschätzung.

**Höherer Rechen- oder Speicherbedarf.** PALM mit passender MPI-Zerlegung auf einem stärkeren Linux-Rechner. Webknoten und Rechenknoten können über eine separate gemeinsame Datenablage gekoppelt werden. Getrennter Fallbau und Einzelstart sind implementiert. Die Installationsanleitung beschreibt deren Abnahme. Batches und Auftragsabbruch sind für den getrennten Betrieb noch offen.


Auf einem Einzelrechner können mehrere Fälle gleichzeitig laufen, wenn die konfigurierte Prozesszahl, die verfügbaren physischen Kerne und der gemessene freie Arbeitsspeicher es zulassen. Der Status dokumentiert Warten, Fallbau, Rechnen und Abschluss. Für einen größeren Forschungsfall kann der Modellrechner gewechselt werden. Webanwendung und Rechenknoten tauschen Fallaufträge und Ergebnisse über dieselbe strukturierte Ablage aus. Der Rechenknoten baut und rechnet lokal. Die Nutzerverwaltung bleibt auf dem Webknoten. Das trennt Unterrichts- oder Ergebniszugriff von der Rechenlast. Mehr Gitterzellen, zusätzliche Strahlungsgeometrie, ein längeres LES-Fenster und häufigere 3D-Ausgaben haben unterschiedliche Kosten. Eine feste Beschleunigung oder Kapazitätsgrenze lässt sich aus den vorliegenden Läufen nicht ableiten.

## 6.3 Gemessene Beispiele und Abnahme

Am 10. November 2026 benötigte der frühe Oberflächenfall `kc_hof100` mit einer synthetischen 100 × 100 m großen Hofszene bei 1 m Gitterweite und zwei MPI-Prozessen laut PALM-Messdatei 401,8 s CPU-Zeit für Initialisierung und 24 h Modellzeit. Der Messbericht nennt PALM 25.10.1 und den damaligen Stand `3f59d7a`. Die PALM-CPU-Zeit ist hier keine Ende-zu-Ende-Wandzeit einschließlich Einrichten, Webzugriff und Export. Der Messwert dient der Größenordnung für diesen frühen Test.

Am 2. Dezember 2026 lief der isolierte Schulhof-Rauchtest auf hal2 mit acht MPI-Prozessen auf Basis von `d9666a4` und dem eingespielten Release-Patch. Er legte NetCDF-Ergebnisse und eine prüfsummengestützte Laufmappe mit deutscher und englischer HTML-Fassung ab. Die Laufkennung lautete

`kc_klimacheck_schulhof_rauchtest_20261202115634_2035195`.

Der Webtest am selben Datum für `dfadbde` erfasste 317 Fälle, davon 310 bestanden und sieben übersprungen. Dazu zählen übersprungene Browser- und HTTP-Tests. Die Installations- und Lernzugangsabnahme wurden vom Projektleiter am 04.12.2026 als abgeschlossen bestätigt. Die offenen Grenzen des getrennten Betriebs bleiben in der Installationsanleitung dokumentiert.

# 7. Verfügbarkeit und Zitation

Der Softwaretitel lautet **KlimaCheck – Mikroklima verstehen, Räume klimaangepasst gestalten**. Für die Softwareversion 0.1.0 ist bei Zenodo die DOI `10.5281/zenodo.24750415` reserviert. Der Datensatz wird mit der Freigabe registriert. Ziel für das öffentliche Quellrepository ist `OGERHub/KlimaCheckPalm`. Der abschließende Tag, der öffentliche Verweis auf das Beispiel und die Prüfsumme des endgültigen Pakets werden bei der Freigabe ergänzt.

Der geplante Datensatz enthält Quellstand, beide Fassungen dieses Berichts, ausgewählte Prüfbelege mit Herkunftsangaben und das synthetische Schulhof-Beispiel. Die großen PALM-Originalausgaben und Standorteingaben sind in der Auswertung über Fallkennungen und Hashes belegt. Eigener Code steht unter AGPL-3.0-or-later und eigene Dokumentation unter CC BY 4.0. Hinweise zu Drittinhalten und deren Lizenzen liegen den jeweiligen Teilen bei.

## Literatur

Ammoneit, R., Reudenbach, C., Turek, A., Nauß, T., & Peter, C. (2019). Geographische Modellierkompetenz – Modellierung von Raum konzeptualisieren. *GW-Unterricht*, (156), 19–29. [DOI](https://doi.org/10.1553/gw-unterricht156s19)

Ammoneit, R., Reudenbach, C., & Peter, C. (2024). Developing geographic computer modeling competencies in higher education. *Journal of Geography in Higher Education, 48*(3), 345–367. [DOI](https://doi.org/10.1080/03098265.2023.2250991)

Bröde, P., Fiala, D., Błażejczyk, K., Holmér, I., Jendritzky, G., Kampmann, B., Tinz, B., & Havenith, G. (2012). Deriving the operational procedure for the Universal Thermal Climate Index (UTCI). *International Journal of Biometeorology, 56*, 481–494. [DOI](https://doi.org/10.1007/s00484-011-0454-1)

Heldens, W., Burmeister, C., Kanani-Sühring, F., Maronga, B., Pavlik, D., Sühring, M., Zeidler, J., & Esch, T. (2020). Geospatial input data for the PALM model system 6.0: Model requirements, data sources and processing. *Geoscientific Model Development, 13*, 5833–5873. [DOI](https://doi.org/10.5194/gmd-13-5833-2020)

Maronga, B., Banzhaf, S., Burmeister, C., Esch, T., Forkel, R., Fröhlich, D., Fuka, V., Gehrke, K. F., Geletič, J., Giersch, S., Gronemeier, T., Groß, G., Heldens, W., Hellsten, A., Hoffmann, F., Inagaki, A., Kanani-Sühring, F., Ketelsen, K., … Raasch, S. (2020). Overview of the PALM model system 6.0. *Geoscientific Model Development, 13*, 1335–1372. [DOI](https://doi.org/10.5194/gmd-13-1335-2020)

Tartarini, F., & Schiavon, S. (2020). pythermalcomfort: A Python package for thermal comfort research. *SoftwareX, 12*, 100578. [DOI](https://doi.org/10.1016/j.softx.2020.100578)

# Anhang A – Unterricht und Einrichtung

## A.1 Unterrichtsbeispiel mit vorberechneten Ergebnissen

**Leitfrage.** Wie verändert sich die Oberflächentemperatur innerhalb und außerhalb einer entsiegelten Stelle? Lernende formulieren zunächst eine Erwartung und begründen sie mit der Aufnahme und Abgabe von Energie an der Oberfläche. Sie vergleichen dann zwei gespeicherte Fälle zur gleichen Ortszeit und notieren für je eine Stelle innerhalb und außerhalb der Maßnahme den Wert und seine Einheit. Als Arbeitsbeleg unterscheiden sie beobachtete Eingaben, eingesetzte Modellannahmen und rechnerische Ergebnisse.

**Material und Auswertung.** Die Lehrkraft stellt die Karte von OpenData-Steinmühle und die in Abschnitt 4 beschriebene Variante bereit. Die sechs im Lernpaket enthaltenen Ausgaben liegen ungefähr zwischen 09:00 und 18:00 Uhr. Der gemeinsame Zeitpunkt gegen 15:00 Uhr eignet sich zum Abgleich mit der Karte im Bericht. Eine Auswertung ist nachvollziehbar, wenn Ort, Zeit, Ergebnisgröße und Vorzeichen angegeben sind. Eine Begründung soll darlegen, welche Aussage über die Oberfläche möglich ist und welche weitere Beobachtung für eine Aussage über die Lufttemperatur gebraucht wird.

**Vertiefung.** Im Hochschulpfad wird eine satellitengestützte Beobachtung mit einer Prozesshypothese verbunden. Wer einen anderen Ort als im Satellitenbild verwendet, begründet die Übertragung als Analogie. Die Modellrechnung verwendet eigene Geometrie, Materialparameter und vorgegebenes Wetter. Beobachtung und Simulation lassen sich nur unter dokumentierten Bedingungen vergleichen.

## A.2 Vorlage, Projekt, Fallpaar und Lerngruppe

1. Unter **Lernpfade** mit **Leer beginnen** einen Pfad anlegen, unter **Vorlagen ansehen** eine Vorlage prüfen und kopieren oder unter **Datei importieren** eine MD- oder QMD-Datei einlesen. Inhalte im **Geführten Formular** oder im Markdown-Editor bearbeiten. Eine Fassung auf Deutsch oder Englisch reicht zum Speichern des Pfads. Ein Arbeitsbeleg ist optional. Eigene PNG- oder JPEG-Bilder können einem Schritt zugeordnet oder mit Alternativtext in Einleitung und Aufgaben eingebettet werden.
2. Unter **Profile → Lernpfad zuordnen** den gespeicherten Pfad und das Projekt wählen. Wenn der Pfad Simulationen vergleicht, bei **Ist-Lauf** und **Maßnahmenlauf** das passende Laufpaar auswählen. Das eingeschlossene Fallpaar muss im selben Projekt abgeschlossen und hinsichtlich Gitter, Raumbezug, Antrieb und Zeitreferenz vergleichbar sein. Vor dem Speichern zeigt der Editor das Ergebnis der Paarprüfung. Technische Dateien und Berechnungseinstellungen bleiben in der Fallablage.
3. Das Profil speichern. Unter **Einer Person oder Gruppe zuordnen** den vorhandenen Zugang laden und dem Profil zuordnen. Die Übersicht in dieser Ansicht prüft die tatsächliche Sichtbarkeit des Projekts und der Läufe für den gewählten Zugang. Die Profilzuordnung erteilt keine zusätzlichen Projekt- oder Szenariofreigaben.
4. Eine Vorschau des gespeicherten Pfads öffnen. **Ansicht als gewählter Zugang** hilft bei der Vorbereitung. Für die Abnahme einen normalen Lernzugang verwenden. In beiden Sprachen den Ort aufrufen, das festgelegte Fallpaar öffnen, einen Wert ablesen und die Lernnotiz herunterladen. Ein Unterrichtspfad kann ohne Rechenrechte verwendet werden.
5. Die geführte Aktion **Fläche entsiegeln** setzt voraus, dass das Profil das Belagswerkzeug und das Material Rasen zulässt. Wenn die Voraussetzung fehlt, wird die Aktion nicht angeboten. Die Karte und der gespeicherte Vergleich bleiben verwendbar.

## A.3 Markdown-Beispiel zum Import

Der folgende Text ist ein vollständiger, deutschsprachiger Beispielpfad. Als UTF-8-Datei mit der Endung `.md` speichern und unter **Datei importieren** öffnen. Der Pfad kann sofort in der Bibliothek gespeichert werden. Für die Vergleichsaktion das in A.2 genannte Steinmühle-Paar zuordnen. In einer zweiten Sprachfassung stehen dieselben Schrittkennungen in derselben Reihenfolge. Inhalt, Formulierungen und der Pfadtitel können übersetzt werden.

```markdown
# DE: Steinmühle – Pflaster und Rasen vergleichen

Wie ändert sich die Oberflächentemperatur durch Entsiegelung?

## beobachten: Ort und Erwartung

> Grafik: oberflaeche
> Aktionen: ansehen

Verorte die Maßnahmenfläche. Begründe, wo du eine Änderung erwartest.

### Beleg

Eine markierte Stelle und ein Satz zum erwarteten Mechanismus.

## vergleichen: Zwei Fälle zum selben Zeitpunkt ablesen

> Aktionen: vergleichen

Wähle gegen 15 Uhr je einen Punkt innerhalb und außerhalb der Maßnahme.
Notiere für beide Punkte die Oberflächentemperatur in Ist und Soll.

### Beleg

Punkt, Modellortszeit, Temperatur und Einheit für jede Ablesung.

## einordnen: Aussage und Grenze formulieren

Formuliere, wo sich die Oberfläche abkühlt. Welche Daten oder Rechnungen
wären nötig, um eine Aussage über die Lufttemperatur zu begründen?

### Beleg

Ein Satz zum Modellbefund und ein Satz zu seiner Reichweite.
```

Die Kennungen wie `beobachten` verbinden die Sprachfassungen eines Schritts. `### Beleg` ist optional. `> Grafik:` ergänzt eine mitgelieferte Abbildung. `> Aktionen:` bietet die angegebenen Kartenaktionen an, soweit Projekt und Berechtigungen sie zulassen. Hochgeladene Bilder liegen in der jeweiligen Installation. Beim Umzug eines Pfads über Markdown müssen diese Bilder am Ziel erneut hochgeladen und im Pfad eingefügt werden. Mitgelieferte Grafiken wie `oberflaeche` sind im Quellpaket enthalten.

# Anhang B – Installation und Prüfung

## B.1 Einzelrechner

Für eine neue Debian- oder Ubuntu-Installation im Wurzelverzeichnis des Quellbaums ausführen:

```bash
bash install/installieren.sh --rolle gesamt --ja
bash install/pruefen.sh --rauchtest
bash web/starten.sh
```

Der Installer richtet eine eigene Python-Umgebung ein, lädt die festgelegte PALM-Version, erstellt die Kompilierumgebung und schreibt die lokale Betriebsdatei. Die Prüfprozedur kontrolliert die Installation und kann einen kleinen synthetischen Oberflächenfall ausführen. Nach einem erfolgreichen Lauf liefert sie die Laufkennung. Im Browser unter **Ergebnisse** diesen Lauf wählen und dieselbe Ausgabe in Karte und Bericht identifizieren. Für eine unabhängige Prüfung die Ausgabe von Installation, vollständigem Rauchtest und Browserablauf mit dem getesteten Git-Stand festhalten.

Das Lernpaar wird als separates Archiv verteilt. Den Ordner `Daten/projekte` aus dem Archiv in `KC_DATEN/projekte` und die zwei Laufordner aus `JOBS` in `KC_JOBS` übernehmen. Vor dem Kopieren im entpackten Verzeichnis `sha256sum -c SHA256SUMS` ausführen. Vorhandene Projekte und Laufordner dürfen dabei nicht überschrieben werden. Das Archiv enthält die Raster und Metadaten für den Kartenbezug sowie eine Teilausgabe der archivierten Simulationen. Es enthält keine vollständigen Rechenausgaben für einen erneuten PALM-Start.

## B.2 Getrennte Installation

Web- und Rechenknoten verwenden dieselbe freigegebene Datenablage mit denselben absoluten Pfaden für Projekt-, Job- und Batchdaten. Auf dem Webknoten die Rolle `web`, auf dem anderen Rechner die Rolle `rechner` installieren. Der gemeinsame Knotenschlüssel wird als lokale Datei auf beiden Rechnern gehalten und bleibt außerhalb der Ablage. Das Web schreibt Fallaufträge. Die Rechenrolle übernimmt, baut und rechnet den Fall in lokalen Arbeitsverzeichnissen, veröffentlicht den Status und legt die Ergebnisse ab. In der Testinstallation einen einzelnen kleinen Fall mit zunächst getrennt gestartetem Rechenprozess bis zur Webkarte verfolgen. Eine LES-Abnahme prüft zusätzlich den dynamischen Treiber und das PALM-meteo-Protokoll. Versionsstände, Systempakete und die getesteten Betriebsrollen gehören ins Abnahmeprotokoll.

# Anhang C – Daten und Nachvollziehbarkeit

**Was zu einem Fall gehört.** Der Standort beschreibt Raster, Raumbezug, Materialien und Herkunft. Die Szenariodatei hält die Maßnahme fest. Der gebaute Lauf enthält Fallparameter, Wetter, Kernmaske, statischen Treiber und PALM-Namelist. Bei einer LES gehört der dynamische Treiber dazu. Die Dateien unter `OUTPUT` enthalten die abgelegten Modellwerte. Das Rechenmodell und die Rastersubtraktion bilden unterschiedliche Prüfschritte.

**Wie die Zahlen nachgerechnet werden.** Beide archivierten Fälle lesen. Kernmasken und Zeitachsen vergleichen. Oberflächentemperatur aus Kelvin umrechnen und die Speicherung mit Modellnord oben ausrichten. Aus `rtm_mrt` die gültigen Säulenwerte ableiten. Für jede Größe nur die Schnittmenge gültiger Zellen verwenden. Ist minus Soll zellweise berechnen und auf Maßnahmenfläche und Kern getrennt zusammenfassen. Die im Beleg gespeicherte Ganglinie berechnet die Zeitreihe über denselben Stichprobenmasken. Ausgewählte UTCI-Werte gegen die PALM-Referenz und den GeoTIFF-Rücklesewert prüfen.

**Welche Belege mitgeliefert werden.** Der JSON-Beleg nennt Laufkennungen, SHA-256-Summen, Zeitbasis, Zellzahlen und Auswertungsstatistik. Die CSV-Datei enthält die Werte der Ganglinie. Die GeoTIFFs und die lokale Browser-Prüfseite belegen ausgewählte Ergebniswerte. Im Lernpaket dokumentiert `AUSWAHL.json` die aus den Originalen übernommenen Zeiten und Variablen sowie die Prüfsummen der Teilausgaben. Die vollständigen Ursprungsarchive bleiben für eine erneute Vollauswertung erforderlich. Code, Dokumentation und Standortquellen behalten ihre jeweiligen Lizenzhinweise.

## C.1 Ergebnisprüfung ausführen

Die R4-Stichprobe verwendet die archivierten Jobs, die zugehörigen Standortdaten und den PALM-Quellstand 25.10.1. Den Aufruf aus dem Quellverzeichnis mit aktivierter KlimaCheck-Python-Umgebung ausführen. `gfortran` kompiliert die UTCI-Referenzroutine. Der Pfad unter `--output` ist ein eigener Prüfungsordner.

```bash
python3 docs/methodenbericht/scripts/pruefe_r4.py \
  --jobs /path/to/archived/JOBS \
  --daten /path/to/KC_DATEN \
  --palm-src /path/to/PALM \
  --output /path/to/new/r4-output
```

Der Prüfungsordner enthält `r4-steinmuehle.json`, GeoTIFFs und `browser-pruefung.html`. Die HTML-Datei lokal öffnen. Sie zeigt an einer festgelegten Zelle die geprüfte Zeit, Position und UTCI-Ablesung. Das Lernarchiv aus Anhang B liefert eine ausgewählte Teilmenge für die Lehrübung. Für die Vollauswertung in Abschnitt 4 werden die vollständigen Ausgangsarchive verwendet.

\newpage

# Anhang D – Nutzerunterstützung

Über **Hilfe** in der Kopfzeile öffnet sich die Webhilfe mit Kurzanleitung, Bedienanleitung und Erklärungen zu den Schaltflächen. Die **i**-Schaltflächen neben Karten und Einstellungen erklären direkt am Arbeitsort, welche Größe angezeigt wird oder was die Einstellung bewirkt. Über die Sprachwahl lässt sich die Oberfläche samt Hilfe auf Deutsch oder Englisch anzeigen.

## D.1 Hilfe beim Arbeiten

- **Eine Aufgabe finden.** Öffne den zugewiesenen **Lernpfad** in **Untersuchungsgebiet** unter der Standort- und Szenarioauswahl. Wenn er fehlt, lass von der Lehrkraft oder Projektbetreuung prüfen, ob du den vorgesehenen Zugang verwendest. Die Einrichtung für Lehrende steht in Anhang A.
- **Eine Schaltfläche fehlt oder ist gesperrt.** Prüfe zuerst, welches Projekt und Szenario ausgewählt sind. Für Änderungen brauchst du ein bearbeitbares Szenario. Bei einem zugewiesenen Projekt kann die Projektbetreuung die Freigabe prüfen. **Erweitert** blendet zusätzliche Bedienelemente ein. Die Bearbeitungsrechte richten sich weiterhin nach dem Zugang.
- **Eine Karte bleibt leer oder zeigt „kein Wert“.** Prüfe den ausgewählten Lauf, die Uhrzeit und die Größe. Bei laufenden Simulationen kann eine Vorschau weniger Felder enthalten. „Kein Wert“ bedeutet, dass für die abgefragte Zelle in dieser Ansicht kein gültiger Wert vorliegt. Ergebnisansichten und Zeitbezug erläutert Abschnitt 3.2.
- **Eine Meldung beim Speichern oder Rechnen einordnen.** Lies die Meldung am unteren Seitenrand. Wenn du Unterstützung brauchst, gib Projekt, Szenario, gegebenenfalls Laufkennung und den Wortlaut der Meldung weiter. Personen mit Diagnosefreigabe können unter **Simulation planen → Logs** den betroffenen Lauf prüfen. Hinweise zur Installation und den Prüfabläufen stehen in den Anhängen B und C.

# Aufgaben bis zur Freigabe

- [x] **R1 – Autorenschaft.** Beiträge und alphabetische Reihenfolge bestätigt.
- [ ] **R2 – Öffentliche Verweise.** Quellstand, Spezifikationen und veröffentlichtes Beispiel verlinken.
- [x] **R3 – Herkunft der archivierten Läufe.** Fallkennungen, Prüfsummen und die verbleibende Grenze der Build-Zuordnung dokumentiert.
- [x] **R4 – Ergebnisprüfung.** NetCDF-Auslese, UTCI-Referenz, GeoTIFF und Browserablesung nachgewiesen.
- [x] **R5 – Installationsabnahme.** Vom Projektleiter am 04.12.2026 als abgeschlossen bestätigt.
- [ ] **R6 – Zitation.** Versions-DOI ist reserviert. Finalen Stand taggen, Zitationsmetadaten vervollständigen und Datensatz veröffentlichen.
- [ ] **R7 – Archiv.** Beide finalen PDFs, Quellstand, Beispiel, Belege und zugehörige Lizenzhinweise zum abgenommenen Paket zusammenstellen.
- [x] **R8 – Abnahme mit Lernzugang.** Vom Projektleiter am 04.12.2026 als abgeschlossen bestätigt.

## Fragen für die weitere Forschung

- **F1 · LES-Wiederholbarkeit.** Paarstudie und Wiederholungen zur Einordnung der Turbulenzvariabilität planen und auswerten.
- **F2 · Empirische Modellgüte.** Messungen mit passendem Zeit- und Höhenbezug gegen Modellwerte vergleichen.
- **F3 · Didaktische Wirkung.** Arbeitsprodukte oder Lernprozesse mit vorab dokumentierten Kriterien erfassen. Die technische Abnahme eines Lernpfads ist ein eigener Nachweis.
