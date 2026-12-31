# Installationslogik und Terminalverwaltung

Grundfassung: 10.12.2026; ergänzt um die geführte Netzeinrichtung am 11.12.2026
und die Parameterabfrage am 31.12.2026. Die damalige Codeprüfung beruhte auf
`50ebab7` und den Änderungen im
Arbeitszweig `feat/installationsassistent`. Der Aussagenabgleich gegen den
aktuellen Code wurde am 31.12.2026 auf Basis von `33ebfdd` fortgesetzt;
die datierten damaligen Testergebnisse unten bleiben historische Nachweise.
Dieser Bericht beschreibt den Repository-Stand. Er ist kein Nachweis einer ausgeführten Installation auf
dem Betriebsrechner. Auftrag und Abgrenzung stehen in [DECISIONS](../DECISIONS.md).

## Einstieg und Bedienung

Im gewählten KlimaCheck-Checkout als normaler Dienstbenutzer starten:

```bash
bash install/installieren.sh
```

Ohne Argumente am Terminal öffnet sich die textgrafische Oberfläche.
Ausdrücklicher Aufruf, eigene Konfiguration und Zeilenansicht:

```bash
bash install/installieren.sh --assistent --umgebung /absoluter/pfad/umgebung.sh
bash install/installieren.sh --assistent --text --umgebung /absoluter/pfad/umgebung.sh
```

Der Assistent benötigt Python 3 mit Standardbibliothek und Bash. Die grafische
Terminalansicht verwendet `curses`; `--text` verwendet nummerierte Menüs.
Pfeiltasten und Eingabetaste öffnen Menüpunkte, `q` oder Escape führt zurück.
Lange Pläne lassen sich mit Pfeiltasten und Bild auf/ab lesen.

1. **Rolle und Pfade einstellen:** Zuerst die richtige Umgebungsdatei wählen,
   dann Rolle, Datenablage, PALM-Pfade, Webadresse, Port und Abarbeiter prüfen.
   Die vorhandene Datei liefert Werte; `--setzen NAME=WERT` übersteuert sie.
   Weitere geerbte `KC_`-Pfadwerte werden nicht unbemerkt als Auswahl übernommen.
   Änderungen im Formular sind zunächst nur im Speicher.
2. **Vorhandene Dateien und Systempakete anzeigen:** Meldet vorhandene Pfade
   und liest den Debian-Paketstatus. Vorhandensein ist keine Funktionsprüfung.
3. **Installationsplan nur ansehen:** Zeigt alle wirksamen öffentlichen
   Einstellungen, Schritte, genaue Befehle, Wirkung und SHA-256 des Plans.
   Die Vorschau schreibt weder Konfiguration noch Journal.
4. **Geprüften Installationsplan ausführen:** Nach der Vorschau ausdrücklich
   `AUSFUEHREN` eingeben; auf Englisch `APPLY`. Ohne diese Eingabe wird nichts
   installiert. Fehlende Betriebssystempakete stoppen den Ablauf.
5. **Unterbrochenen Ablauf prüfen und fortsetzen:** Lädt die gespeicherte
   Auswahl, zeigt sie erneut und verlangt dieselbe ausdrückliche Bestätigung.
   Veränderte Installationsquellen oder Einstellungen sperren die Fortsetzung
   dieses Plans. Für die geänderte Auswahl einen neuen Ablauf beginnen.

Vor dem angebotenen Rauchtest wird die Konfiguration, die das bestehende
Rauchtestskript tatsächlich verwendet, gegen die gewählten Jobpfade geprüft.
Bei abgeleiteter Parallelumgebung mit anderen Jobpfaden kann diese Vorprüfung
den Rauchtest ablehnen; dann eine getrennte vollständige Testinstallation
verwenden. Der Assistent schreibt dafür keine Hauptkonfiguration um.

Einzelkomponenten, Prüfungen und Werkzeuge zeigen ebenfalls vor der Ausführung
ihren Plan. Eine vollständige Installation wird nicht beim Öffnen gestartet.
`q` während eines Installationsschritts merkt das Anhalten nach diesem Schritt
vor. Der aktuelle Compiler-, Paket- oder Prüfprozess läuft dabei zu Ende.

## Rollen und gemeinsamer Ablauf

`install/ablauf.py` enthält die Schrittfolge für beide Oberflächen:

| Rolle | Schritte vor der Abschlussprüfung |
| --- | --- |
| `gesamt` | Systempaketprüfung → PALM → paralleles NetCDF/PALM → PALM-meteo → KlimaCheck und Umgebung → fehlendes Adminpasswort einrichten |
| `web` | Pfad-/Rollenvorprüfung → Systempaketprüfung → palm_csd → KlimaCheck und Umgebung → fehlendes Adminpasswort einrichten |
| `rechner` | Pfad-/Rollenvorprüfung → Systempaketprüfung → PALM → paralleles NetCDF/PALM → PALM-meteo → KlimaCheck und Umgebung |

Alle Rollen enden mit `install/pruefen.sh --installation`. Optional folgen
Dienstdatei, Neuladen des Benutzer-Dienstmanagers, Aktivieren/Starten und
Statusprüfung. Vorgabe ist **keine Dienstaktion**. `enable --now` startet einen
noch inaktiven Dienst; ein bereits laufender Dienst wird damit nicht neu gestartet.
Ein Neustart ist eine eigene ausdrücklich zu wählende Aktion.

Der klassische Aufruf mit `--rolle`, `--archiv`, `--dienst` und der bisherige
Frage-Antwort-Dialog mit `--interaktiv` bleiben verfügbar. Der Übergang des
Schrittplans an Bash ist NUL-getrennt; Argumente werden als Array ausgeführt.
Es gibt kein `eval` für Plantexte. Die klassischen Optionen zur Paketinstallation
bleiben im bisherigen Skript, sind aber über den Assistenten nicht erreichbar.

## Bestandsaufnahme der Bausteine

| Datei | Aufgabe und Wirkung |
| --- | --- |
| `install/installieren.sh` | Einstieg; Terminalassistent ohne Argumente, ansonsten klassische Schnittstelle und gemeinsamer Schrittplan |
| `install/lib.sh` | Gemeinsame Pfadvorgaben, Rollen, Paketliste, Laden der ausgewählten Shellkonfiguration und Installationsprotokoll |
| `install/01_systempakete.sh` | Debian-Paketstatus je Rolle; Assistent ruft ausschließlich den Prüfmodus auf |
| `install/02_palm.sh` | Vorhandene PALM-Installation verwenden oder festgelegtes Archiv prüfen/entpacken; serielles PALM bauen bzw. nur palm_csd bereitstellen |
| `install/02b_palm_parallel.sh` | NetCDF-Fortran gegen paralleles NetCDF-C, MPI-Schreibprobe, parallele PALM-Konfiguration und Kompilat |
| `install/03_palm_meteo.sh` | PALM-meteo übernehmen, beide Repository-Patches prüfen/anwenden und eigene Python-Umgebung einrichten |
| `scripts/venv_anlegen.sh` | KlimaCheck-Python-Umgebung samt Anforderungen aus Web und Standortwerkzeugen; verwendet Paketinstallation und kann Pakete aktualisieren |
| `install/04_klimacheck.sh` | Python-Umgebung aufrufen, fehlende Ablageordner anlegen, lokale Umgebung schreiben |
| `install/konfiguration.py` | Pfad-, Rollen- und Schlüsselprüfung, Umgebung schreiben, PALM-Pfade anpassen, Benutzerdienst vorbereiten und seine Zuordnung prüfen |
| `install/pruefen.sh` | Installierte Komponenten prüfen; ohne Zusatzoption bei `gesamt` außerdem Projekte, Datenmanifest und Tests |
| `install/rauchtest.sh`, `install/beispiel.py` | Beispielprojekt und echter PALM-Lauf mit Ergebnisbericht; ausdrücklich getrennte Aktionen |
| `install/knoten_starten.sh`, `web/starten.sh` | Umgebung laden und den ausgewählten Knoten/Webserver starten; Betrieb und Hintergrund-Abarbeiter |
| `install/umgebung_ableiten.sh` | Weitere Umgebung, eigene Jobs/Batches und abgeleitete PALM-Konfiguration; Projekte, Szenarien und Anmeldedaten bleiben gemeinsam |
| `install/daten_packen.sh` | Archiv von Projekten, gemeinsamem Bestand, Altablage und Daten-Git; keine vollständige Betriebssicherung |
| `install/daten_umziehen.sh` | Verschiebt die Datenwurzel und schreibt die Umgebung neu; eigener manueller Eingriff, nicht im Assistenten ausgeführt |
| `scripts/geheimnisse.py` | Optionales Setzen des KlimaCheck-Adminpassworts bzw. Erneuern des Sitzungsschlüssels; ausschließlich nach eigener Bestätigung |
| `install/watchdog_einrichten.py` | Assistent erlaubt ausschließlich das Vorbereiten eines Pakets in einem neuen Ordner |
| `scripts/dienste.sh` | Bestehende kombinierte Verwaltung von Web, Tunnel und Watchdogs mit Systemaktionen; wird vom Assistenten nicht aufgerufen |
| `install/systemd/*.in` | Vorlagen für Benutzer- und Systemdienste; Assistent schreibt ausschließlich die ausgewählte Benutzereinheit bzw. ein unaktiviertes Watchdog-Paket |
| `install/assistent.py`, `install/assistent_ui.py` | Auswahl, Vorschau, Fingerabdruck, Bestandsanzeige, Journal, Sperre und Terminalbedienung |

PALM-Quellstand, Archivprüfsumme, NetCDF-Version und PALM-meteo-Patches werden
nicht durch diesen Assistenten neu festgelegt. Die vorhandenen
Komponentenskripte bleiben maßgeblich; deren Herkunft und Lizenzen stehen in
[Installation](../install/README.md#herkunft-und-lizenz).

## Pfade und Konfiguration

`KC_UMGEBUNG` ist die lokale Konfiguration, `KC_REPO` das aktuelle Checkout.
`KC_DATEN` enthält den fachlichen Datenbestand. `KC_PAKETE`, `KC_SZENARIEN`,
`KC_BATCHES` und `KC_PROTOKOLL` werden ohne eigene Vorgabe daraus abgeleitet.
Vor dem Plan einer vollständigen Installation fragt der Assistent die
wichtigsten Werte geführt ab; derselbe Dialog ist unter der Konfiguration
erreichbar. Der Datenordner ist frei wählbar, mit der bestehenden Vorgabe
`~/klimacheck_daten`. Der klassische Dialog berücksichtigt jetzt ebenfalls
die Rolle `gesamt`, einschließlich Daten-/Jobpfad, Prozesszahl, Port und
Abarbeiter. Der [Installationsleitfaden](../install/README.md) enthält die
deutsche und englische Beschreibung dieser Abfrage.
Bei Änderung der Datenwurzel werden solche abgeleiteten alten Dateivorgaben
verworfen; ausdrücklich eingegebene Pfade bleiben sichtbar erhalten. Das
ändert Pfadzuweisungen und verschiebt keine Daten.

Bei `gesamt` liegt `KC_JOBS` standardmäßig im PALM-Arbeitsordner, bei getrennten
Knoten unter `KC_DATEN/JOBS`. Beide getrennten Knoten benötigen dieselben
aufgelösten gemeinsamen Pfade. Datenfreigabe und Dateirechte stellt der
Betreiber anhand des geführten Ablagedialogs bereit. Rechenknoten brauchen vor der Einrichtung die lokale
Kopie des auf dem Webknoten erzeugten Knotenschlüssels. Der Assistent kopiert
keine Schlüssel zwischen Rechnern.

Die Vorschau liest bekannte öffentliche Zuweisungen mit einem Parser.
Shellausdrücke werden nicht ausgeführt. Nicht auswertbare öffentliche Werte
müssen ausdrücklich angegeben werden. Geheimniswerte erscheinen weder im
Plan noch im Journal. Erst nach Ausführungsbestätigung laden die vorhandenen
Komponentenskripte die gewählte Konfiguration als Shellskript. Deshalb nur
selbst geprüfte, vertrauenswürdige Umgebungsdateien auswählen.

Ein Rollenwechsel in derselben vorhandenen Datei wird abgelehnt. Für einen
separaten Installationstest neue Daten-, PALM-, Python- und Konfigurationspfade
verwenden. Eine **Parallelkonfiguration** ist dagegen kein isolierter Test:
Sie teilt den fachlichen Bestand und trennt nur Jobs und Batches. Der
Abarbeiter ist dort abgeschaltet; vor einem manuellen Webstart einen eigenen
Port wählen. Der Assistent verweigert bereits vorhandene Instanzordner und
abgeleitete PALM-Konfigurationsnamen.

## Journal, Wiederaufnahme und Sicherung

Das Journal liegt unter `installation/` neben der ausgewählten Umgebungsdatei.
Sein Dateiname enthält deren Namen und einen Pfad-Hash. Es enthält öffentliche
Auswahlwerte, Quellprüfsummen, Schrittstände, UTC-Zeitpunkte, Rückgabewerte
und Protokollpfade. Journal, Ausgabeprotokoll und Konfigurationssicherung sind
nur für den ausführenden Benutzer lesbar. Eine vorhandene Umgebungsdatei wird
vor einem schreibenden Schritt gesichert. Diese Sicherung enthält wie das
Original Zugangsdaten und gehört nicht ins Repository. Auch ein Plan mit nur
lesenden Schritten erzeugt bei Ausführung ein Journal und Ausgabeprotokoll.

Eine Dateisperre verhindert gleichzeitige Abläufe derselben Konfiguration.
Der ausgeführte Kindprozess hält die Sperre auch bei unerwartetem Ende des
Assistenten. Die Sperre gilt nicht als globale Wartungskoordination:
unterschiedliche Konfigurationen können gemeinsame PALM-Installationen oder
Daten benutzen; solche Wartungsschritte nacheinander durchführen.

Bei Wiederaufnahme werden Leseprüfungen erneut ausgeführt. Fertige
Installationsbausteine werden nur bei unveränderten Dateimetadaten der
zugehörigen Artefakte übersprungen; ab dem ersten erneut nötigen schreibenden
Schritt werden die folgenden Schritte wieder ausgeführt. Das ist eine
technische Fortsetzung, keine fachliche Validierung oder vollständige
Integritätsprüfung aller installierten Pakete. Die Abschlussprüfung bleibt
verbindlich.

Ein abgebrochener Schritt kann bereits Dateien geschrieben haben. Der
Assistent führt keinen automatischen Rollback aus. Archive und andere neue
Ziele werden nicht überschrieben; bei einem unvollständigen Ziel einen neuen
Pfad wählen oder den alten Bestand manuell prüfen.

## Dienste und Übernahme eines Codeupdates

Die Benutzer-Einheiten heißen `klimacheck-web.service` für `gesamt`/`web` und
`klimacheck-rechenknoten.service` für `rechner`. Es sind keine automatisch
mehrfach benannten Instanzdienste. Vor einer einzelnen Dienstaktion wird die
Datei mit der Vorlage für die gewählte Umgebung und dieses Repository
verglichen. Bei Abweichung erfolgt kein Start, Stopp oder Neustart. Auch
bereits installierte systemd-Drop-ins und globale Einstellungen sind eigene
Betreiberkonfiguration; die Dateiprüfung ersetzt deren Prüfung nicht.

**Vorbereiten** schreibt die Datei und startet keinen Dienst. Fremde,
abweichende Einheiten werden abgelehnt. Von diesem Installer verwaltete
Einheiten dürfen beim ausdrücklich gewählten Vorbereiten für dieselbe
Umgebungsdatei aktualisiert werden. Die Übernahme eines Dienstnamens von einer
anderen Umgebung wird auch bei verwalteten Dateien abgelehnt.
Die Vorlagen verwenden `KillMode=process`, damit Dienstneustarts PALM-Kinder
nicht mitsignalisieren. Das ist keine Garantie für konfliktfreien Neustart
während aktiver Auftragsbearbeitung.

Ein Merge aktualisiert Dateien, nicht den laufenden Python-Prozess. Nach einem
geprüften Merge im Zielcheckout:

1. Zur laufenden Instanz gehörende Umgebungsdatei auswählen.
2. Bei geänderten Anforderungen **Python-Pakete aktualisieren**, bei neuen
   PALM-meteo-Patches **PALM-meteo einrichten** ausführen.
3. **Installierte Komponenten prüfen** ausführen.
4. Die zugehörige Dienstdatei prüfen bzw. ausdrücklich vorbereiten, dann
   **Benutzerdienst ausdrücklich neu starten** wählen. Laufende Aufträge vor
   Wartung berücksichtigen.
5. Browser neu laden und die geänderte Funktion prüfen.

Der Assistent führt kein `git pull`, Merge, Checkout oder Zurücksetzen durch.
Die NFS-/Ablageeinrichtung und die optionale SSH-Vertrauensstellung werden
seit der Ergänzung vom 11.12. als eigene Dialoge angeleitet und geprüft.
Systempakete, tatsächliche Einbindungen, SSH-Server, Benutzer-Dienstmanager
und Watchdog-Aktivierung führt die Systemverwaltung manuell aus.
[Netzeinrichtung](installations-netz.md)

## Festgestellte und behobene Inkonsistenzen

| Befund | Änderung |
| --- | --- |
| Frische Einzelrechnerinstallation wurde wie ein vorhandener geprüfter Datenbestand behandelt: Manifest und alle Tests waren Teil des Installationsabschlusses. | `--installation` prüft Komponenten und Grundordner; Datenmanifest, Projektprüfung und Gesamttests bleiben ohne diese Option erhalten. |
| Erneutes Umgebungsschreiben erzeugte die PALM-Aufrufoptionen neu und verlor abgeleitete Konfigurationsnamen. | Explizit gesetzte bzw. geladene `KC_PALMRUN_OPTIONEN` bleiben erhalten. Bei bewusst geänderter Kernzahl die sichtbaren Optionen ebenfalls prüfen. |
| Explizite Abarbeiter- und MPI-Bauparameter konnten beim Laden der Datei übersteuert werden. | Diese öffentlichen Parameter stehen jetzt in der Vorrangliste von `lib.sh`; der Abarbeiter wird in der Webumgebung gespeichert. |
| Systempaketliste und Installationsreihenfolge mussten sonst für einen zweiten Einstieg dupliziert werden. | Gemeinsame Paketfunktion und gemeinsamer Schrittplan. |
| Der klassische Installer bot Dienstvorbereitung nur für getrennte Knoten. | Die vorhandene Einzelrechner-Webvorlage ist auch über die ausdrückliche Dienstvorbereitung erreichbar. |
| Ein Dienstname allein identifiziert keine Haupt- oder Testumgebung. | Zusätzliche Prüfung der Dienstdatei vor einzelnen Dienstaktionen. |
| Die Beschreibungen der Parallelableitung stimmten nicht überall mit eigenen Jobs überein. | Dokumentation berichtigt: Projekte/Szenarien gemeinsam, Jobs/Batches getrennt, Abarbeiter aus. |

Das manuelle Umzugsskript prüft die ältere Warteschlange und Batch-PIDs,
aber nicht vollständig die heutigen `.auftraege` und frei konfigurierten
Batchablagen. Es ist deshalb **keine automatische Verwaltungsaktion**.
Datenarchive sind Momentaufnahmen ohne Konsistenzsperre gegen laufende
Modelländerungen; für konsistente Sicherungen Schreibbetrieb vorher geordnet
anhalten. Eine neue Parallelkonfiguration übernimmt Anmeldedaten; bei Bedarf
anschließend ausdrücklich trennen. Keine dieser Feststellungen bedeutet,
dass hier produktive Daten geändert wurden.

## Reproduzierbare Prüfung und Grenzen

Die Komponententests verwenden temporäre Pfade und Ersatzprogramme für apt,
PALM, Paketinstallation und Dienstverwaltung. Es werden keine echten Dienste
umgestellt und keine vorhandenen Modelle verändert:

```bash
PYTHONPATH=web:core .venv/bin/python -m unittest install.tests.test_assistent install.tests.test_installer install.tests.test_umgebung_ableiten
PYTHONPATH=web:core .venv/bin/python -m unittest web.tests.test_sprachmodul web.tests.test_werkzeuge
```

Nichtinteraktive Vorschau und Wiederholung verwenden dieselbe Plansteuerung:

```bash
python3 install/assistent.py --umgebung /absoluter/pfad/umgebung.sh --plan --json > /tmp/klimacheck-installationsplan.json
python3 install/assistent.py --aus-plan /tmp/klimacheck-installationsplan.json --plan
```

Erst nach Prüfung darf der Betreiber denselben Plan mit `--ausfuehren` und
`--bestaetigen PLAN_SHA256` starten; für Fortsetzung zusätzlich `--fortsetzen`.
Befehle aus einer importierten JSON-Datei werden nicht ausgeführt, sondern aus
Rolle, Aktion und aktuellem Repository neu aufgebaut. Der Fingerabdruck bindet
öffentliche Einstellungen und Installationsquellen, keine Zugangsdaten und
keinen vollständigen externen Daten- oder Paketbestand.

Prüfstand 10.12.2026, Basiscommit `50ebab7` mit uncommittierten Änderungen:
Die oben aufgeführten Tests liefen zusammen erfolgreich durch (75 Tests),
einschließlich einer Oberfläche in einem Pseudoterminal. Shellsyntax und `git diff --check` bestanden ebenfalls. Literaturabgleich,
lokale Dokumentationsverweise und der Bau beider Hilfe-Sprachfassungen sind
geprüft.

### Aussagenabgleich am 31.12.2026

Leitfaden und Analyse sind gegen den Code auf Basis von `33ebfdd` plus
Arbeitsbaum abgeglichen: Einstieg, Rollenfolge, Pfadvorgaben, Komponenten,
Compiler, Wiederaufnahme, Archiv, Umzug und Dienstübernahme. Die oben
datierten Testergebnisse bleiben damalige Angaben; sie sind keine neue
Systemabnahme. Die deutschen und englischen Abschnitte des Leitfadens sind
inhaltlich abgeglichen.

Die PALM-Compileroptionen entsprechen exakt den beiden `default`-Listen
der originalen Testbauvorlage aus PALM 25.10.1 ohne `-Werror`. Eine vorhandene
Konfiguration behält ihre Compileroptionen; der Rechenknoten kann ihre
Ablagepfade anpassen. Beide PALM-meteo-Patches werden auch bei vorhandener
Installation geprüft. Ein übersprungener Bau belegt die vorhandenen
Artefaktprüfungen, keine vollständige inhaltliche Neubauprüfung.

Drei neue Tests in `install/tests/test_installer.py` führen das Archivieren
und Verschieben tatsächlich an temporären Dateien aus. Sie prüfen den
Archivumfang, unveränderte Testbytes, die neu abgeleiteten Ablagepfade, den
erhaltenen alten Jobpfad und den Abbruch bei belegter älterer Warteschlange.
Der anschließende Einrichtungsschritt ist dabei ein Ersatzprogramm. Das ist
keine Migration produktiver Daten oder Prüfung aller heutigen Aufträge.

Die aktuelle Auswahl bestand mit 177 Tests: Assistent, Installer, Ableitung,
Altzeilen, Zugangsdatei, Neuinstallation, Netzdialog, Compileroptionen,
Systemliste, CPU-Stufen, Sprachmodul, Hilfebau und Werkzeugliste. Die fünf
Neuinstallationsprüfungen enthalten den tatsächlichen isolierten Nutzerablauf
mit echten Endpunkten und Threads; der Startskripttest verwendet weiterhin
einen Ersatzserver. `test_betriebsstand` gehört nicht zu dieser Auswahl,
weil seine temporären Git-Schreibbefehle der Projektleitung vorbehalten sind.

Eine echte Neuinstallation, Verteilung auf zwei Rechner und ein PALM-Rauchtest
sind gesonderte Abnahmen nach [Installationsanleitung](../install/README.md).
Sie wurden im Rahmen dieses Abgleichs nicht ausgeführt. Auch die Auslieferung
im laufenden Dienst und die Browserabnahme sind hier nicht geprüft.
