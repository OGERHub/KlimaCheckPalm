# STATE – Stand der Umsetzung

## Formaler Stand 0.3 RC (01.01.2027)

Der aktuelle Stand heißt **0.3 RC**, technisch `0.3.0-rc` (Festlegung der
Projektleitung). Programm, Oberflächentitel, aktuelle deutsche und englische
Anleitung, Changelog und Zitiermetadaten sind darauf abgeglichen. Der RC ändert
den dokumentierten Funktions- und Prüfstand nicht. Die folgenden Abschnitte
halten die vorherigen Arbeitsstände fest.

Alle vier Handbücher sind mit `0.3.0-rc` und dem KlimaCheck-Logo auf den
Titelblättern neu gebaut. README und `docs/handbuch/aktuell` verweisen auf
`20270101T151448Z-4-c65f27a2-0ad89cd235`. Basis ist Commit `8deab82` plus
die RC-Nachführung. Band 1 hat 85/82 Seiten, Band 2 hat 371/365 Seiten (DE/EN).
Der volle Bau mit `--streng-sprache` bestand: keine Sprachrückfälle oder fehlenden
Druckzeichen, keine Seiteninhalte außerhalb der physischen Seitengrenzen;
Inhaltsverzeichnis und interne Sprungziele sind geprüft. Die bekannte kleine
Satzwarnung von 0,65079 Punkt in Band 2 DE bleibt im Protokoll sichtbar.
Versionskennung und Logo wurden in allen vier tatsächlichen PDF-Titelblättern
geprüft. Die Manifestprüfung bestand unmittelbar nach dem Bau für alle 225
gebundenen Ausgabedateien.

48 Tests zu Versionsgleichheit, PALM-kompatibler Versionskennung, Fallnamen
und Sprachmodulen bestanden mit getrenntem temporären Datenverzeichnis.
Protokolle: `/tmp/klimacheck-version-03rc-tests.log` und
`/tmp/klimacheck-handbuch-03rc-20270101.log`.
Bestehende PALM-Fälle und vorherige Buchgenerationen behalten ihre Kennungen.
Nach dem Bau wurden nur README-Ausgabelinks, dieser Status und das Quellenregister
zur Publikation nachgeführt; der eingefrorene Quellsnapshot bleibt nachvollziehbar.
Die Änderung ist lokaler Arbeitsstand, noch nicht committet oder auf Ada
bereitgestellt. Eine vollständige fachliche und redaktionelle Abnahme bleibt offen.

Die abschließende Dokumentationsprüfung bleibt wegen der Buchsnapshot-Verweise
rot: 6.828 Befunde in vier Generationen sowie acht A5-Meldungen zu den neuen,
noch nicht in Git aufgenommenen Buchdateien. Außerhalb dieser Generationsverweise
kamen keine weiteren Meldungen hinzu. Protokoll:
`/tmp/klimacheck-dokumentation-03rc-20270101.log`.

## PDF-Tabellensatz und Logo-Titelblatt geprüft (01.01.2027)

Alle vier PDFs sind mit korrigiertem Tabellensatz und eigenem Titelblatt mit dem
Original-Logo `docs/logo/kc_logo.png` neu gebaut. Aktuelle Generation:
`20270101T144618Z-3-e22e5278-05ce4f9c41`, Basiscommit `502af35` plus
Arbeitsstand dieser Satzkorrektur. README und `docs/handbuch/aktuell` zeigen auf
diese Ausgabe. Band 1 hat 85/82 Seiten (DE/EN), Band 2 hat 371/365 Seiten.
Die folgenden Abschnitte halten die vorherigen Arbeitsstände fest.

Lange Kennungen, Dateipfade, URLs und Befehlszeilen können umbrechen. Kompakte
Tabellen bleiben Tabellen; passende breite Tabellen stehen im Querformat.
Textreiche Tabellen erscheinen mit den ursprünglichen Spaltennamen als
seitenübergreifende Einträge. Zellen, Werte und Quellen werden nicht gekürzt;
die Markdown-Fassungen behalten ihre Tabellenstruktur. Das Titelblatt nennt
Band, Produktversion, Quellstand und Datum. Logo und Schriften sind im Manifest
mit Prüfsummen gebunden; alle tatsächlich verwendeten PDF-Schriften sind eingebettet.

Der volle Bau mit `--streng-sprache` bestand für alle vier Bücher einschließlich
PDF-Seitengrenzen, Inhaltsverzeichnis, benannter Sprungziele mit Umlauten und
interner Verweise. Keine Seite hat Text außerhalb ihrer physischen Grenzen;
keine Druckzeichen fehlen, keine Sprachrückfälle. Drei Druckprotokolle sind
frei von Überlaufwarnungen. Band 2 DE meldet noch einen Absatz mit 0,65079 Punkt
Mehrbreite bei einer Literaturkennungsfolge; er liegt vollständig innerhalb
der Seite. Diese kleine Satzwarnung bleibt im Manifest und Druckprotokoll sichtbar.
Titelblatt und Tabellenbeispiel wurden zusätzlich als gerenderte Seiten angesehen.
Das ist eine technische Satzprüfung, keine vollständige redaktionelle oder
wissenschaftliche Abnahme.

Sieben tatsächlich ausgeführte Komponenten-/Satztests bestanden, darunter eine
mehrseitige echte PDF-Zelle mit Endmarke, lange Kennungen und URLs, Sonderzeichen,
Querformat, erhaltene Spaltensprungziele sowie das Titelblatt mit Original-Logo.
Die künstliche Satzprobe hat keine Überlaufwarnungen oder fehlenden Druckzeichen.
Protokolle: `/tmp/klimacheck-pdf-satzprobe-tests.log` und
`/tmp/klimacheck-handbuch-pdf-layout-final-20270101.log`.
Die Manifestprüfung bestand unmittelbar nach dem Bau für alle 225 gebundenen
Ausgabedateien. Anschließend wurden nur README-Ausgabelinks, dieser Status und
das Quellenregister zur Publikation nachgeführt; der eingefrorene Quellsnapshot
im Manifest bleibt der tatsächliche Baustand. Der Arbeitsstand ist noch nicht
committet oder auf Ada bereitgestellt.

Die abschließende Dokumentationsprüfung bleibt rot: 5.117 Verweisbefunde in
den drei Buchgenerationen und acht A5-Meldungen zu den noch nicht in Git
aufgenommenen neuen Buchdateien. Außerhalb dieser Generationsverweise kamen
keine weiteren Meldungen hinzu. Diese Verweisprüfung ist vom bestandenen
PDF-Satznachweis zu unterscheiden. Die neue Generation muss vollständig in
den nächsten Commit aufgenommen werden. Protokoll:
`/tmp/klimacheck-pdf-dokumentation-20270101.log`.

## Handbücher nachgeführt (01.01.2027)

Beide Bände sind in Deutsch und Englisch als Markdown und PDF neu ausgegeben:
Generation `20270101T135131Z-3-3eb99d11-093fe1f64d`, Basiscommit `41b39f3` plus
Arbeitsstand der kompakten Projektaktionen und Dokumentationsnachführung.
Band 1 enthält die Projektkopie und ihre Feldhilfen; Band 2 zusätzlich den
vollständigen Falltransfer per `scp`, Sicherungsbelege und den Wiederanlauf.
Die README verlinkt auf die tatsächlichen acht Buchdateien dieser Generation;
`docs/handbuch/aktuell` verweist auf sie. Die vorherige Generation bleibt erhalten.

Der Bau mit `--streng-sprache --pruefung-spaeter` meldet keine Sprachrückfälle.
Die PDFs haben 91/85 Seiten in Band 1 (DE/EN) und 380/361 Seiten in Band 2.
Alle mit `pdffonts` ermittelten Schriften sind eingebettet; die vier
Druckprotokolle melden keine fehlenden Zeichen. Die Manifestprüfung bestand
unmittelbar nach dem Bau für alle 224 prüfsummengebundenen Ausgabedateien.
Quell- und Ausgabehashes, Zitate, Grafiken, Schriftdateien und Satzwarnungen
stehen im Generationsmanifest. Die vollständige PDF-/Layoutabnahme bleibt
entsprechend dem Auftrag zurückgestellt.

Der erneute Bau berücksichtigte die versionierten Links auf frühere Buchausgaben
als commitgebundene GitHub-Belege außerhalb des Quellsnapshots. Drei Regressionstests
prüfen diesen Weg sowie die unveränderte Ablehnung sonstiger fehlender Verweise.
Zusammen mit den Sprachprüfungen bestanden 44 Tests. Die drei Klick-/Uploadtests
und die bestehende Profil-UI-Prüfung bestanden ebenfalls. Protokolle:
`/tmp/klimacheck-handbuch-nachfuehrung-20270101.log` und
`/tmp/klimacheck-kompakte-projektaktionen-tests.log`.

Nach der Ausgabe wurden README-Ausgabelinks, dieser Status und das Quellenregister
für die weitere Pflege nachgeführt. Die Generation dokumentiert den davor
konsistent eingefrorenen Quellsnapshot; diese nachträgliche Publikationsmetadatenpflege
ist keine erneute Inhaltsänderung der ausgegebenen Bücher. Der Commit der
Projektkopie ist inzwischen lokal als `41b39f3` vorhanden. Die hier nachgeführten
Kopfzeilen-, Dokumentations- und Buchänderungen sind noch nicht committet oder
auf Ada bereitgestellt. Eine interaktive Browserabnahme des schmalen Layouts
wurde nicht durchgeführt.

Die abschließende Dokumentationsprüfung meldet 3.406 Verweisbefunde innerhalb
der beiden Handbuchgenerationen und acht A5-Meldungen zu den neuen, noch nicht
in Git aufgenommenen README-Buchzielen. Der folgende Commit muss die neue
Generation vollständig aufnehmen. Die Verweisbefunde der Buchsnapshots und die
vollständige PDF-Abnahme bleiben offen. Prüfprotokoll:
`/tmp/klimacheck-dokumentation-handbuch-20270101.log`.

## Kompakte Projektaktionen und Dokumentationsnachführung (01.01.2027)

Standort und Szenario stehen in der Auswahl gemeinsam; die Projektaktionen
folgen als eigene kompakte Reihe mit „+ Projekt“, „Leer“ und „Import“ (EN:
„+ Project“, „Blank“, „Import“). Die Reihe und die Auswahlfelder können getrennt
umbrechen. Die Feldhilfen stehen neben den Auswahllisten. Vollständige Namen
bleiben als Tooltip und zugängliche Beschriftung sowie in den Dialogen erhalten.
Anleitung, Adminhilfe und README sind zweisprachig nachgeführt. Der oben
dokumentierte Handbuchbau enthält diese Quellen. Die kompakten Projektaktionen
sind noch Arbeitsstand; die Projektkopie selbst ist in `41b39f3` committet.

## Projektkopie mit Basismodell und allen Szenarien (01.01.2027)

Im Arbeitsstand auf Basis von `4c49c5d` sind ZIP-Download und Binär-Upload einer
Projektkopie ergänzt. Die Oberfläche bietet **Projektkopie herunterladen** unter
Szenario und **Import** in der Projektreihe unter der Standort-/Szenarioauswahl.
Der Dialog heißt weiterhin **Projektkopie einladen**. Der Import legt
ein neues privates Projekt mit eigenem Basispaket und allen aktuellen Varianten
an. Vorhandene Modelldomains werden nicht verglichen oder wiederverwendet.
Ein lokales `ist.json` erhält auch einen bisher über eine Kartierungsvariante
dargestellten Ist-Zustand. Eigene Eingaben und Herkunft bleiben bei der Kopie;
Quellen einer geteilten Basis werden nach den vorhandenen Exportrechten übernommen.
Simulationen, Ergebnisse, Wetter-/Rechenrezepte und Quellkonten sind ausgeschlossen.
Der einladende Zugang leitet die neue Kopie. Bestehende Projekte werden nicht
überschrieben. [Bedienung](docs/web/de/anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien),
[Format und Ablage](docs/ablage.md#projektkopie-zwischen-installationen).

Geprüft am 01.01.2027 mit echten ASGI-Anfragen und tatsächlichen Dateien in zwei
getrennten temporären Datenordnern: Projekt anlegen, Varianten einschließlich
Schattendach speichern, ZIP herunterladen, unter einem anderen Zugang auf der
Zielinstallation einladen, Ist und sämtliche Szenarien öffnen, Beschreibung
ändern, mit einer neuen Speicherinstanz erneut laden und wieder exportieren.
Auch bei einer bereits vorhandenen gleichen Basis verwendet die Kopie ihr eigenes
Paket; das Quellprojekt und das bestehende Zielprojekt bleiben im Test unverändert.
Ein weiterer Test erhält den kartierten Ist einer geteilten Basis einschließlich
separater Quelldatei. Fehlerfälle prüfen fremde ZIP-Pfade, unlesbares ZIP, bereits
vergebene Kennung und bestehende Zugangsrechte.

Alle 100 Tests der abschließenden Auswahl aus `test_projektkopie`, der Klasse
`Zugangsmodell`, `Wegtabelle`, `OffenesProfil`, `test_sprachmodul`, `test_werkzeuge`
und `test_opendata` bestanden. Protokoll:
`/tmp/klimacheck-projektkopie-abschluss-tests.log`. Die drei JavaScript-Tests der
Klick-/Uploadhandler mit DOM-Attrappen, die bestehende Profil-UI-Prüfung und die
Syntaxprüfung des Inline-JavaScripts bestanden ebenfalls. Nach Ergänzung der
beiden Feldhilfen im Importdialog wurden die Projektkopie-,
Sprach- und Werkzeugtests erneut ausgeführt; das Protokoll liegt unter
`/tmp/klimacheck-projektkopie-feldhilfe-tests.log`. Eine echte interaktive
Browsersitzung wurde nicht durchgeführt. Beide Sprachfassungen der Nutzer- und
Adminhilfe sind aus abgeglichenen Quellen neu gebaut.

Ein breiterer vorheriger Lauf mit 111 Tests hatte sieben Zeitüberschreitungen
nach jeweils fünf Sekunden in nicht getakteten ASGI-Testaufrufen (`TunnelSchutz`
und `LaufnotizModellZwei`); diese Tests wurden nicht verändert oder abgeschwächt.
Zwei dort ebenfalls gemeldete unterschiedliche Hilfeanker wurden angeglichen;
die Sprachprüfungen sind im abschließenden Lauf grün. Der breitere Lauf ist damit
nicht als vollständig bestanden belegt. Protokoll des Zwischenstands:
`/tmp/klimacheck-projektkopie-tests.log`. Es wurden keine PALM-Läufe, produktiven
Projekte oder Dienste gestartet, verändert oder übertragen. Noch kein Commit
und keine Bereitstellung auf Ada durch den Agenten.

## Ada: Dienste eingerichtet; Bootnachweis offen (01.01.2027)

Die von der Projektleitung übermittelte Statusausgabe auf Ada vom 01.01.2027,
13:21 CET, zeigt auf `main` / `4c49c5d` den aktivierten und gestarteten
`klimacheck-web.service` mit `/home/creu/dev/klimacheck/.venv`, den aktivierten
Cloudflare-Dienst und beide aktivierten Watchdogtimer. Das ist der Nachweis der
Diensteinrichtung und ihres Starts laut Terminalausgabe der Projektleitung.
Ein tatsächlicher Rechnerneustart oder Stromausfall mit selbsttätigem Hochfahren
und Wiederaufnahme produktiver Läufe ist damit nicht nachgewiesen. Die Projektkopie ist hier inzwischen als `41b39f3` committet; eine
Bereitstellung dieses Funktionsstands auf Ada ist nicht belegt.

## PALM-Wiederanlauf im getrennten Kurztest bestanden (01.01.2027)

Die Projektleitung führte den echten PALM-/HTTP-Test auf hal2 aus, auf Basis
von `004de50` plus Arbeitsstand. Der Bericht
`/tmp/kc-wiederanlauf-3cqqyfyr/test.json` meldet `bestanden`. Nach hartem Abbruch
der eigenen Testprozesse zwischen PALM-Teilen und simulierter neuer Bootkennung
reihte die echte Warteschlange den Fall genau einmal erneut ein. PALM setzte
ab der quittierten Sicherung bei 80 Modellsekunden bis 120 Modellsekunden fort;
der Fall erreichte `done` und `FERTIG` (01.01.2027, 11:49:46 UTC).
Die RUN_CONTROL-Dateien belegen die Abschnitte 0–20, 20–80 und 80–120 Sekunden.
Die MPI-Fensterprobe bestand mit `pt2pt`. Die angestrebte Sicherung nach einer
Modellminute lag wegen der Zeitschrittgrenze tatsächlich bei 80 Sekunden.

Das belegt den Ablauf mit echtem PALM, echter Warteschlange und getrenntem
Webserver auf Port 8011. Ein physischer Stromausfall, Rechnerneustart und die
Einrichtung auf Ada wurden damit nicht geprüft oder ausgeführt. Schon mit altem
Code laufende Rechnungen erhalten die neuen Sicherungsbelege nicht nachträglich.
Details und Aufruf: [Laufverwaltung](docs/laufverwaltung.md#wiederaufnahme-nach-einem-rechnerneustart).

Der vollständige Falltransfer per `scp -rp` ist in den Adminwerkzeugen und der
[Adminhilfe](docs/web/de/adminhilfe.md#vollständigen-fertigen-fall-per-scp-kopieren)
zweisprachig dokumentiert, einschließlich Rezepten, Projektzuordnung und getrennt
liegenden Datenbeständen. Die Übertragung des Liebig-Falls nach Ada und dessen
Anzeige dort sind hier nicht als ausgeführt nachgewiesen.

Am 01.01.2027 bestanden auf diesem Arbeitsstand alle 75 Tests aus
`validation.palm.test_wiederanlauf_test`, `web.tests.test_wiederanlauf`,
`web.tests.test_palmteile`, `web.tests.test_batch` und `web.tests.test_werkzeuge`.
Die neu gebauten Adminhilfen enthalten Anleitung und Liebig-Beispiel in beiden
Sprachen; der Werkzeugverweis führt auf ihren vorhandenen Terminalanker.
Die Literaturprüfung ist synchron. Die vollständige Dokumentationsprüfung bleibt
wegen 1.695 Verweismeldungen ausschließlich im unveränderten Bestand unter
`docs/handbuch/` rot; diese Befunde wurden nicht bearbeitet. Protokoll:
`/tmp/klimacheck-falltransfer-dokumentation-20270101.log`.

Die nachfolgenden vier Abschnitte dokumentieren frühere fehlgeschlagene Versuche
und damalige Zwischenstände; der oben genannte Lauf ersetzt deren offenen
PALM-Wiederanlaufnachweis.

## Echte Restart-Datei geschrieben; Testpfade angeglichen (01.01.2027)

Im echten Test unter `/tmp/kc-wiederanlauf-3cqqyfyr` funktionierten der
erste Stoppmerker und das Schreiben der Restart-Daten. PALM endete normal.
Die Testkopie hatte jedoch die installierte `.palm.iofiles` nicht übernommen
und `restart_data_path` auf den temporären Arbeitskatalog gesetzt. Dadurch
lag die 6.381.600 Byte große Datei unter `palm/tmp/<fall>/RESTART`, während
der Controller unter `jobs/<fall>/RESTART` suchte und den Lauf als Fehler
beendete. Der Wiederanlauf ist deshalb weiterhin nicht bestanden.

Die Testvorbereitung kopiert jetzt auch die installierte `.palm.iofiles`
und setzt den Restart-Pfad auf die eigenen Jobs. Unter
`/tmp/kc-wiederanlauf-tbh0194y` wurde die Zielauflösung der tatsächlichen
I/O-Datei geprüft. Eine Kopie der echten Restart-Datei wurde im aufgelösten
Verzeichnis vom Controller erkannt und dauerhaft quittiert; die Modellzeit
20 Sekunden wurde aus dem tatsächlichen RUN_CONTROL gelesen. Das ist eine
Pfad-/Dateiprüfung, keine echte PALM-Fortsetzung.

Mit `--wiederholen <Testordner>` kann der vorhandene Test erneut ausgeführt
werden. Der vorige Job einschließlich Ausgaben und Bericht bleibt unter
`fehlversuche/` erhalten; Eingaben und fallbezogene Quellen werden für den
neuen Versuch kopiert, die vorhandene Übersetzung bleibt bestehen. Ein
lebender Testjob wird nicht ersetzt. Die Korrektur des I/O-Pfads wird auch
auf den wiederverwendeten Testbestand angewandt. Die 22 direkt betroffenen
Komponententests bestanden. Die eigentliche automatische Fortsetzung muss
im normalen Terminal erneut geprüft werden; auf Ada wurde nichts umgestellt.

## PALM-Minimalfall fertig; Unterbrechungsphase noch nicht nachgewiesen (01.01.2027)

Im echten Test der Projektleitung unter `/tmp/kc-wiederanlauf-9is3vmep`
bestand die MPI-Fensterprobe mit `pt2pt`. Der Anfangslauf endete regulär
mit `FERTIG` und Zustand `done`; RUN_CONTROL enthält die Modellzeit
120 Sekunden. Laut Status dauerte Vorbereitung/Übersetzung und Lauf
von 11:19:42 bis 11:20:26 UTC insgesamt 44 Sekunden.

Die eigentliche Rechnung war schneller als das normale PALM-Polling.
Der Test erreichte deshalb keinen Zwischenhalt und wartete anschließend
unnötig auf die Unterbrechungsphase. Das war ein weiterer Fehler der
Teststeuerung, kein bestandener Wiederanlauftest.

Die Testkonfiguration setzt den ersten `DO_STOP_NOW` nun einmalig bereits
über PALMs `IC:`-Befehl vor dem Modellstart. Ein echter Shelltest prüft,
dass der Merker im Laufverzeichnis nur beim ersten Aufruf entsteht.
Ein vollständig beendeter Anfangslauf ohne erreichte Unterbrechungsphase
wird sofort als Testfehler gemeldet. Fehler und manueller Abbruch werden
auch in `test.json` vermerkt. Die 20 direkt betroffenen Komponententests
bestanden nach dieser Korrektur. Der neue Ablauf mit Sicherung,
hartem Testprozessabbruch und automatischer Fortsetzung bleibt bis zum
erneuten echten Lauf ungeprüft. Die früher offen gebliebene MPI-Probe
und der PALM-Anfangslauf sind durch den oben genannten echten Lauf belegt.

## PALM-Kurztest: Restart-Ausgabe scheitert an MPI (01.01.2027)

Der erneute echte Kurztest der Projektleitung unter
`/tmp/kc-wiederanlauf-dh5gfg3l` übersetzte PALM und erreichte Initialisierung
und Zeitschritte. Beim Schreiben der ersten Restart-Datei brach er mit
`MPI_Win_create: MPI_ERR_WIN` ab. Es gibt damit weiterhin keinen erfolgreichen
echten Wiederanlaufnachweis. Der zuvor fehlende RRTMG-Pfad trat nicht mehr auf.

Das Testwerkzeug prüft jetzt vor dem Web-/PALM-Start die benötigte
MPI-Fensteroperation mit einem winzigen eigenen C-MPI-Programm. Nach einem
Fehler der Standardauswahl versucht es `osc=pt2pt`; nur eine Variante mit
erfolgreicher Probe wird ausschließlich in die Testumgebung übernommen.
Die Versuche stehen unter `mpi_probe.json` im jeweiligen Testordner.
Open MPI 4.1.6 und die Verfügbarkeit von `pt2pt` wurden lokal aus
`mpirun --version` und `ompi_info` ermittelt. Daraus allein folgt noch nicht,
dass die Variante den tatsächlichen Fehler behebt.

Der C-Probecode wurde unter `/tmp/kc-mpi-probe-quelle-u74e9xd7` erfolgreich
übersetzt. Die 18 Vorbereitungs-/Wiederanlauf-Komponententests bestanden;
die Tests der Komponentenauswahl ersetzen die MPI-Prozesse und belegen keine
echte erfolgreiche MPI-Fensteroperation. Diese Operation und der vollständige
PALM-Wiederanlauf bleiben wegen der Socket-Sperre der Agenten-Sandbox hier
ungeprüft. Der erneute echte Kurztest muss im normalen Terminal erfolgen.
Produktive MPI-Einstellungen und Rechnungen wurden nicht umgestellt.

## Wiederanlauf ergänzt; echter PALM-/HTTP-Nachweis blockiert (01.01.2027)

Nachtrag zum echten, von der Projektleitung gestarteten Kurztest unter
`/tmp/kc-wiederanlauf-qns2k4aj`: Der Anfangslauf scheiterte vor PALM an
der fehlenden Bibliothekskopie `quellen/../lib/rrtmg/src/Makefile`.
Das war ein Fehler der Testvorbereitung. Sie kopiert jetzt auch das
benachbarte RRTMG-Verzeichnis in den getrennten PALM-Bestand. Ein
Regressionstest prüft diese relative Abhängigkeit. Die Testteile verwenden
dieselbe fallbezogene Übersetzung weiter, statt sie für jeden Teil erneut
zu erstellen (`palmrun -V`, ausschließlich im Kurztest).

Nach dieser Korrektur wurde unter `/tmp/kc-wiederanlauf-vo1bdyae` der echte
Übersetzungsschritt mit den drei fallbezogenen Fortran-Dateien auf einem
Compilerprozess ausgeführt: `palmbuild` endete mit Rückgabe 0 und erzeugte
das PALM-Programm. Protokoll und Ergebnis stehen dort unter
`uebersetzen_mit_usercode.log` und `uebersetzungspruefung.json`. Der
Vorbereitungs-Regressionstest bestand. Das belegt die Übersetzung, noch
nicht den PALM-Modellstart oder die Wiederaufnahme. Der vollständige
Kurztest muss außerhalb der Agenten-Sandbox erneut ausgeführt werden.

Auf Basis von `004de50` plus Arbeitsstand sind Bootkennung und automatische
Wiedereinreihung zuvor aktiver LES-Läufe nach einem Rechnerneustart ergänzt.
Der normale Fortsetzungsweg mit der gespeicherten Startkonfiguration bleibt
erhalten. Webneustarts, bewusstes Anhalten/Sichern und abgeschlossene oder
abgebrochene Läufe lösen keinen automatischen Neustart aus. Neue dauerhafte
Sicherungsbelege werden vor dem Entfernen der Vorgängersicherung geschrieben;
unvollständige Folgezyklen bleiben getrennt unter `.unterbrochen` erhalten.
Ein PALM-Endmerker ermöglicht das Fortsetzen noch offener Nachbearbeitung.
Bereits mit älterem Code laufende Prozesse schreiben diese Belege nicht;
ein Webneustart allein rüstet sie nicht nach. Einzelheiten und Grenzen:
[Laufverwaltung](docs/laufverwaltung.md#wiederaufnahme-nach-einem-rechnerneustart).

Am 01.01.2027 bestanden vor der RRTMG-Korrektur 68 Tests aus `test_wiederanlauf`, `test_palmteile`,
`test_batch`, `test_werkzeuge` und der Kurztestvorbereitung auf diesem
damaligen Arbeitsstand, darunter 16 direkte Vorbereitungs-/Wiederanlauftests.
Nach der RRTMG-Korrektur und der Wiederverwendung der Übersetzung bestanden
diese 16 Tests erneut. Diese Prüfungen
verwenden temporäre Daten und für die Zustandsprüfungen teilweise ersetzte
Ressourcen-/Startfunktionen. Sie sind kein echter PALM-Wiederanlaufnachweis.

Der neue [Kurztest](validation/palm/wiederanlauf_test.py) bereitet PALMs
installiertes `example_cbl` vor: ein MPI-Prozess, Sicherung nach 60 und Ende
nach 120 Modellsekunden, eigener Webserver auf Port 8011, sämtliche
schreibbaren Quell-, Build-, Job- und Datenpfade in einem neuen `/tmp`-Ordner.
Die Vorbereitung mit tatsächlicher PALM-Vorlage und eigener Quellkopie
wurde unter `/tmp/kc-wiederanlauf-vwlavycz` ausgeführt. Dort wurden auch
die echten PALM-Quelltextkorrekturen sowie die Start- und Fortsetzungs-
Fassungsermittlung ohne Modellstart erfolgreich aufgerufen. Die Testvorlage
stammt aus dem gebundenen PALM-Quellstand `d0c15822` (GPL-3.0); Pfad und
SHA-256 stehen im Testmanifest.

Der Socketstart auf 8011 scheitert in der Agenten-Sandbox bereits mit
`PermissionError: Operation not permitted`. Ein getrennter nativer
PALM-Startversuch unter `/tmp/kc-wiederanlauf-250xog1w` erreichte `mpirun`,
scheiterte aber ebenfalls an der Socket-Sperre: Open MPI/PMIx meldete
`socket() failed with errno=1` und konnte den Listener nicht starten.
Bei diesem Versuch verweigerte die Sandbox auch PALMs Schreibversuche
im ursprünglichen Quellordner. Das Testrezept wurde deshalb auf eine
eigene Quellkopie umgestellt; die korrigierte Vorbereitung ist geprüft,
der native Lauf danach nicht. Es wurde keine Rechteerhöhung versucht.

Offen sind der tatsächliche PALM-Anfangslauf, der harte Testprozessabbruch,
die automatische echte Fortsetzung über die neue Webinstanz auf 8011
und ein späterer Test nach einem realen Rechnerneustart. Der Arbeitsstand
ist nicht auf Ada bereitgestellt, nicht committet und nicht als vollständig
funktionsgeprüft oder abnahmebereit bezeichnet. Es wurden weder produktive
Dienste neu gestartet noch vorhandene Standortszenarien gerechnet.

Literaturabgleich und Hilfebau wurden ausgeführt; die gebauten Hilfeseiten
blieben unverändert. Die vollständige Dokumentationsprüfung ist nicht
bestanden: Sie meldet unter anderem fehlende Anker und Ziele im unveränderten
Handbuchsnapshot unter `docs/handbuch/staende/`. Dieser separate Befund
wurde nicht durch Änderungen am Snapshot oder durch Prüfausnahmen behoben.
Die neun in diesem Auftrag neu hinzugefügten lokalen Markdown-Verweise
wurden mit den Ankerregeln des vorhandenen Prüfskripts gezielt geprüft;
sie hatten keine Befunde. `git diff --check` bestand. Ein vollständiger
Installationsprüflauf und eine Bereitstellung auf Ada bleiben offen.

## README-Handbuchlinks und Git-Übergabe vorbereitet (31.12.2026)

Die README verlinkt beide Bände in beiden Sprachen als PDF und Markdown
direkt auf die ausgegebene Generation sowie auf die Pflegeanleitung. Die
zusätzlichen Prüfungen bleiben ausdrücklich offen. Das Quellenregister wird
an die geänderte README angeglichen; die Bücher selbst werden dafür nicht
neu gebaut und behalten ihren dokumentierten Quellsnapshot.
Die zehn neuen lokalen Handbuchziele sind vorhanden; `git diff --check`
bestand. Weitere Prüfungen wurden entsprechend der Vorgabe nicht wiederholt.

Der lokale Zweig `main` steht bei `24b4aec`, der gespeicherte Vergleichsstand
`origin/main` bei `baeb6ea`; dazwischen liegen die beiden Commits `9e45476`
und `24b4aec`. Der Live-Abgleich mit `git ls-remote origin refs/heads/main`
scheiterte an der Namensauflösung von `github.com`; GitHub-API und Webansicht
waren über das Webwerkzeug ebenfalls nicht erreichbar. Ein aktueller
Gleichstand mit GitHub ist daher nicht nachgewiesen. Git-Schreibbefehle,
Push und eine Bereitstellung auf Ada wurden nicht ausgeführt.

## Handbücher ausgegeben; ergänzende Prüfungen vertagt (31.12.2026)

Beide Bände sind in Deutsch und Englisch als Markdown und PDF unter
`docs/handbuch/aktuell/` ausgegeben. Generation:
`20261231T193726Z-2-d48cb251-d95c8a01d3`, Basiscommit `24b4aec` plus
Handbuch-Arbeitsstand. Der tatsächlich ausgeführte Bau mit
`--streng-sprache --pruefung-spaeter` umfasst M01–M38 und meldet keine
Sprachrückfälle. Die PDFs haben 89/85 Seiten für Band 1 (DE/EN) und
377/357 Seiten für Band 2. Die Schriften sind eingebettet; die vier
Druckprotokolle melden keine fehlenden Zeichen. Quell- und Ausgabehashes,
Literatur, Belege und Satzwarnungen stehen im Generationsmanifest.

Die Projektleitung hat die sofortige Ausgabe beauftragt und zusätzliche
Prüfrunden ausdrücklich auf den nächsten Zyklus verschoben. Offen bleiben
Komponenten-/Fehlerfalltests des neuen Bauwerkzeugs, vollständige PDF- und
Layoutabnahme, Nachprüfung der fünf Reviewpunkte sowie der abschließende
Literatur-/Dokumentations-/Hilfelauf und die Werkzeugregistrierung. Die
technische PDF-Abnahme ist im Manifest ausdrücklich als ausstehend vermerkt.
Die Bedienhinweise stehen unter `docs/handbuch/README.md` und `.en.md`.
Diese Status- und Pflegehinweise wurden nach der Ausgabe ergänzt; die
Generation dokumentiert ihren davor eingefrorenen Quellsnapshot.

Ada verwendet laut Projektleitung dasselbe öffentliche Repository. Eine
Bereitstellung auf Ada wurde hier nicht ausgeführt. Die Liebig-Rechnung
`kc_palm_liebig_v2_liebig_2027_plan_try2015_sommer_20150710_v0_2_0_1`
im Projekt `palm_liebig_v2` meldete bei der lesenden Bestandsaufnahme noch
`running`; Daten, Dienste und Warteschlangen wurden nicht verändert.

## Schattendach implementiert; Eingabebau geprüft, Browsernachweis offen (31.12.2026)

Die beauftragte und in DECISIONS festgelegte Schattendachmaßnahme ist im
Arbeitsbaum ergänzt: Rechteck, Polygon und Kreis mit Unterkante über Grund,
vorhandenem Paket-Dachaufbau oder ausdrücklich bezeichneten PALM-
Brückenvorgaben. Unterkante 0 entfernt das Dach. Gebäudezellen werden
ausgelassen; ein anschließender Neubau ersetzt das Dach. Boden und
Luftraum darunter bleiben in der exportierten Geometrie erhalten. Karte,
Zellablesung und Erklärungsknöpfe enthalten deutsche und englische Texte.

Paket-, Domain- und GeoPackage-Speicherung, Ausschnitt, Verfeinerung und
Puffer führen die neuen Raster mit. Der PALM-Adapter ergänzt bei vorhandenen
Dächern `buildings_3d` mit Typ 7. Ohne Schattendach bleibt der 2D-Export
erhalten. Eingegebene und auf das vertikale Raster abgebildete Unterkante,
Oberkante und Brückenvorgaben stehen im Bauprotokoll und in den regulären
Modellanpassungshinweisen. Eine Rasterlage ist die numerische Körperdicke,
keine reale Materialdicke. Der Höhenleser berücksichtigt jetzt auch reine
Schattendachtreiber ohne gewöhnliche Gebäude. Methode, Paketvertrag,
SCIENCE und Nutzerhilfe sind abgeglichen. Einzelheiten:
[Schattendach](docs/palm/schattendach.md), [English](docs/palm/schattendach.en.md).

Auf Basis von `baeb6ea` plus diesem Arbeitsstand bestanden am 31.12.2026
im [Prüfrezept 16](docs/werkzeuge.md#16-schattendach-prüfen) 245 Python-Tests
und die drei JavaScript-Prüfprogramme für Schattendach, Kartenwerte und
Profile. Der neue API-Test speichert über den tatsächlichen Endpunkt,
lädt mit einer neuen Speicherinstanz und dem echten Paketleser, erstellt
ein Fallrezept, baut dessen PALM-Eingaben ohne Start, prüft die geschriebenen
NetCDF-Felder und den eingefrorenen Domainstand, lädt das Rezept erneut
und entfernt das Dach. Geometrieprüfungen vergleichen die Schichtbelegung
mit analytischen Erwartungen und dem gelesenen PALM-Schnittstellenvertrag;
Paket-/GeoPackage-Prüfungen lesen die tatsächlich geschriebenen Dateien.
Verwendet wurden die bestehende venv unter `~/dev/klimacheck/.venv`,
Quellpfade dieses Checkouts und ausschließlich temporäre Testdatenpfade.
Meldungscodeprüfung ohne Befunde und Dokumentationsprüfung einschließlich
Aktualitätsprüfung bestanden; Literaturabgleich und Hilfebau wurden
ausgeführt. Beide Nutzerhilfen sind neu gebaut, die Adminhilfen unverändert.
Der Einzelkennungsabgleich der fehlenden historischen Legacy-Ausbauliste
wird weiterhin mit Hinweis übersprungen.

Der zusätzlich angelegte echte Browsertest scheitert hier bereits beim
Anlegen des lokalen Testsockets mit `PermissionError: Operation not
permitted`; die Browserbedienung ist daher nicht nachgewiesen. Dieser
Fehler wurde weder übersprungen noch durch Rechteerhöhung umgangen.
Ein PALM-Lauf, eine wissenschaftliche Validierung und die vollständige
Installationsprüfung `install/pruefen.sh` wurden in diesem Auftrag nicht
ausgeführt. Die Browserabnahme und der Modelllauf bleiben offen. Der
Arbeitsstand ist nicht im laufenden Dienst bereitgestellt und nicht
committet; produktive Daten, Dienste und Warteschlangen wurden nicht geändert.

## Handbuch-Review geprüft und README auf drei PALM-Quelldateien nachgezogen (31.12.2026)

Der erneute Konzeptreview unter
`out/handbuch-analyse-2026-12-31/review_handbuchbau_aktuell.md` ist gegen das
lokale Konzept und die referenzierten Quelldateien im Repository geprüft. Die
fünf Befunde (Sprachfilter bei gemischten Quellen, Datenvertrag für externe
Bereichsadressierung samt bewusstem Ausschluss, strukturierter
Literatursammelweg für Materialtabellen, einheitliche Generationsstruktur
beim Erstbau und fehlende Grafikvorstufe für die vier Laufverwaltungsabläufe)
sind am Bestand bestätigt.

Die Projektleitung hat die drei daraus folgenden Entscheidungen getroffen
(DECISIONS): Die vier Abläufe aus `docs/laufverwaltung.md` werden für das
Handbuch redaktionell als Draw.io-/SVG-Paare geführt, gleichzeitige
Handbuchbauten auf dasselbe Ziel erhalten im Konzept eine Dateisperre, und
`README.md` ist in Deutsch und Englisch von zwei auf drei korrigierte
PALM-Quelldateien je LES-Fall nachgezogen. Die lokalen Konzeptdateien unter
`out/handbuch-analyse-2026-12-31/` und ein Handbuchsammler wurden in diesem
Schritt noch nicht geändert beziehungsweise implementiert.

## Fachabgleich 0.3: Rest Anleitung 8–13, OpenData und Startwind (31.12.2026)

Der beauftragte beschreibende Abgleich ist in der festgelegten Reihenfolge
nachgeführt: restliche Rechenarten, Antrieb, Initialisierung, Puffer und Gitter
in Anleitung 8; Laufstart, Warteschlange, Fortsetzung, Ressourcen und Batch in
9; Ergebnisse, Vergleiche, Schnitte und Exporte in 10; Protokolle,
Schaltflächen, Problemlösung und Grenzen in 11–13. Deutsch und Englisch sind
abgeglichen. Frühere Teilnachweise bleiben ihrem damaligen Stand zugeordnet.

Die Texte unterscheiden RANS-Anfangsprofile und periodische Ränder vom LES-
Antrieb, das geplante Sonnenfenster von der tatsächlichen RANS-Dauer und die
Bodenquellenwahl von einer pauschalen HOSTRADA-Vorauswahl. KlimaCheck-UTCI
verwendet dasselbe Verfahren mit unterschiedlichen Eingangsfeldern;
PALM-BIO bleibt eine eigene Vergleichsgröße. Die drei PALM-Quellkopien,
Pause gegenüber Sichern, voller QGIS-Exportumfang, volle gespeicherte
Rechendomain und Log-Download sind präzisiert. Fehlende frühere Ausgaben
werden durch eine neue Auswahl nicht ergänzt.

Nach ausdrücklicher Freigabe prüft der zuvor fehlgeschlagene Berichtstest
jetzt die vorhandene **Startwind-Dämpfung** in beiden Sprachen und im
Vergleichsbericht vollständig. Der zugehörige Codekommentar ist berichtigt;
Rechenregeln und Parameter sind unverändert. Die Hilfe hebt die Kopplung
von „Maximal verkleinert“ an eingeschaltetes winddamp hervor. Die historische
Sprach-Werteliste vom 22.11.2026 hat eine entsprechende Einordnung erhalten.

Die zusätzliche Nachfrage ist gegen Kartenabbildung, Rezept, Kennung und
Ergebnisaufbereitung geprüft: „Maximal verkleinert · 1“ entspricht
„gleichmäßig, Faktor 1“ mit winddamp. Bei sonst gleichen gespeicherten
Eingaben und gleichem Softwarestand ist die Laufkennung gleich. Ein neuer
Komponententest prüft diese Gleichheit, die Parameteranzeige sowie Karte,
Stufe und tatsächliche Seitenbreite im Ergebnis. Die mögliche FFT-Anpassung
bleibt von der gewünschten Breite unterschieden; „nach Wind, Faktor 1“ ist
eine andere Rechenwahl. Das Kennungsverfahren ist unverändert.

Der OpenData-Bericht ist für den vorhandenen Funktionsumfang beschreibend
abgeglichen. Webimport, Raster-/Gebäudeleser, Vorlagen, DOM und Bodenprofile
sind mit den jüngeren Teilnachweisen zusammengeführt. Fünf am Original
gelesene Quellen zu amtlichen Bodendaten stehen mit Prüfvermerk in der
Literatur. Eine automatische Übernahme amtlicher Bodenprofile oder deren
Übersetzung auf PALM ist weiterhin nicht implementiert. Die historischen
Live-Zahlen wurden nicht aus produktiven Daten neu berechnet. Der Bericht
benennt ihre Zeitbezüge und die weiterhin offenen Live-/Browsernachweise.

Auf Basis von `b5f4d0e` plus diesem Arbeitsstand bestanden im abschließenden
[Prüfrezept 15](docs/werkzeuge.md#15-hilfeabschnitte-8-bis-13-und-opendata-prüfen)
419 ausgewählte Python-Tests (370 gemeinsam, danach 14, 14, 14 und 7
Landes-/Paketprüfungen) sowie die vier JavaScript-Komponentenprogramme für
Laufknöpfe, Schnitte, Kartenwerte und Fallformular. Verwendet wurden die
bestehende venv unter `~/dev/klimacheck/.venv`, Quellpfade dieses Checkouts
und temporäre Daten-, Job-, Protokoll- und Cachepfade. Warteschlangen- und
Restarttests verwenden Ersatzprogramme für PALM und seine Werkzeuge.
Diese Nachweise sind keine wissenschaftliche Validierung.

Die separate frühere Browserauswahl `web.tests.test_ergebnis_ui` scheiterte
hier an nicht erlaubten Sockets, Chrome-Start beziehungsweise benötigten
Unterprozessen. Sie hat keinen erfolgreichen Browsernachweis geliefert.
Der im selben ersten Prüflauf gefundene veraltete Startwind-Test ist nach
Freigabe korrigiert und im obigen Abschlusslauf bestanden; die
Browsergrenze wurde nicht umgangen.

Literaturabgleich, Dokumentationsprüfung einschließlich Aktualitätsprüfung
und Hilfebau bestanden. Die Dokumentationsprüfung meldet weiterhin, dass
der Einzelkennungsabgleich einer fehlenden historischen Legacy-Ausbauliste
übersprungen wird; daraus folgt kein Nachweis dieser Liste. Beide Nutzerhilfen sind
neu gebaut; Adminhilfen und Datenschutzseiten sind unverändert. Die
Fortschreibung des Handbuchkonzepts liegt lokal unter
`out/handbuch-analyse-2026-12-31/analyse_handbuchbau.md`; sie ordnet die
korrigierten Quellen den Bänden zu und bewahrt die alten Registerzahlen als
datierte Bestandsaufnahme. Ein Handbuchsammler oder Buchbau ist damit
nicht implementiert.

Änderungen liegen im Arbeitsbaum und sind nicht im laufenden Dienst
bereitgestellt. Neue PALM-Läufe, produktive Warteschlangen- oder Datenaktionen
wurden nicht ausgeführt. Offen bleiben die bezeichneten Browser-/Live-
Abnahmen, die wissenschaftlichen Nachweise und die Umsetzung des
konzipierten Handbuchbaus; ältere offene Restpunkte anderer Fachdateien
werden durch diesen Umfang nicht pauschal geschlossen.

## Fachabgleich 0.3: Fallvorbereitung, Standardfälle und Eingabewerte (31.12.2026)

Der Einstieg von Anleitung 8 sowie die Abschnitte zu Standardfällen,
Ausgabeumfang und PALM-Expertenparametern sind in Deutsch und Englisch
gegen Formular, Rezeptvertrag und Fallbau abgeglichen. Die Hilfe benennt
den mit Prüfsummen gebundenen Eingabestand, Wetterprofil beziehungsweise
Reihenausschnitt und den Eingabe-/Softwarebezug der Laufkennung.
Standardfälle mit zusätzlichen Pflichtangaben sind mit ihrer vorhandenen
Expertenfreigabe beschrieben; die freien LES-Ausgabeabstände bleiben von
eigenem Ausgabeumfang und Mittelungsfenster unterschieden.

Die Texte trennen die beim Speichern aufgelösten Standardfallvorgaben vom
zusätzlichen Ergebnis des Eingabebaus. Der neue Test speichert über die
Formular-API das Schülerlabor, baut dessen Eingaben ohne Start und lädt
den Fall über die Rezept-API mit einem neuen Speicher. Das Rezept enthält
vor dem Bau bereits die Standardfallvorgaben; der Bau ergänzt getrennt
die Eingabeübersicht. Rezeptdatei und Prüfsumme bleiben erhalten. Die
ausgelesene Vorlaufdauer wird gegen die tatsächlich geschriebene Namelist
geprüft, nicht gegen einen zweiten Aufruf derselben Ableitungsfunktion.

Die automatische Löserwahl heißt in beiden Sprachen und im deutschen
Rückfalltext „nach Prozesszahl“. Die Hilfe nennt die bestehende Auswahlregel
und die dokumentierte Löser-/Prozessangabe, ohne einen gemessenen schnellsten
Löser oder gleiche numerische Ergebnisse zu versprechen. Rechenregel,
Schwellen, Parameterkatalog, Laufkennung und Rechte wurden nicht geändert.

Auf Basis von `a707a19` plus diesem Arbeitsstand bestanden 92 ausgewählte
Python-Tests und das JavaScript-Komponentenprogramm des Fallformulars.
Geprüft sind auch bestehende Rechte für Standardfälle und Expertenparameter,
freie Ausgabeabstände, RANS sowie Laufkennung und Löserwahl. Die neuen
Oberflächenzusicherungen prüfen tatsächliche Beschriftungen und Hilfetexte
in Deutsch und Englisch mit erhaltener Auswahl beim Sprachwechsel.
Der Aufruf mit temporären Daten-, Job-, Protokoll- und Cachepfaden steht im
[Prüfrezept](docs/werkzeuge.md#14-fallvorbereitung-standardfälle-und-erzeugte-eingaben-prüfen).
Verwendet wurde die bestehende venv unter `~/dev/klimacheck/.venv`, mit
Quellpfaden dieses öffentlichen Checkouts.

Literaturabgleich, Dokumentationsprüfung einschließlich Aktualitätsprüfung
und Hilfebau bestanden. Beide Nutzerhilfen sind neu gebaut; Adminhilfen
und Datenschutzseiten sind unverändert.

Dies ist ein Teilabgleich von Anleitung 8. Die übrigen Aussagen zu
Rechenarten, Antrieb, Initialisierung, Puffer und Gitter behalten ihre
jeweiligen bisherigen Nachweise und offenen Rest; der gesamte Abschnitt
ist damit nicht als abgeschlossen bezeichnet. Anleitung 9–13,
OpenData-Gesamtabgleich und Handbuchbau bleiben offen beziehungsweise
zurückgestellt. Änderungen stehen im Arbeitsbaum; eine neue Browserprüfung
oder Bereitstellung im laufenden Dienst ist nicht nachgewiesen. Dienste,
Warteschlangen und PALM wurden nicht gestartet.

## Messreihen: Zuordnungsweg und Stationsbezug (31.12.2026)

Nach Freigabe durch die Projektleitung ist eine eigene Reihe mit fehlender
Zuordnung im Fallformular zur Bearbeitung auswählbar. Der Zuordnungsknopf
ist damit erreichbar. Ein Speicherversuch führt bis zur erfolgten
Zuordnung mit Erklärung zum Wetterschritt zurück. Nach dem Neuladen
bleiben die Reihe und die übrigen Falleingaben erhalten, der Hinweis
verschwindet und das Formular lässt sich speichern. Die vorhandene
Prüfung im Fallbau bleibt erhalten. Die Reihenliste erkennt jetzt auch
den Fall fehlender Stationskoordinaten bei bereits vorhandener
Standortkennung und Zelle entsprechend der Pflichtangabe im Fallbau.

Die Herkunftsangaben zeigen gespeicherte Stationskoordinaten in der
vorliegenden Koordinatenform. Oberfläche, Anleitung DE/EN,
Meteodatenschnittstelle DE/EN und Antriebswege unterscheiden die Eignung
als Wetterantrieb von der Eignung als örtliche Vergleichsmessung zur
Validierung. Die vorhandene Kennzeichnung „standortfremd“ vergleicht
weiterhin 1-km-Zellen. Gleiche Zelle bedeutet keine bestätigte Messung
direkt am Untersuchungsort; eine andere Zelle sperrt eigene Reihen als
Antrieb nicht. Es gibt keine neue Entfernungsgrenze und keine automatisch
vergebene Validierungseignung.

Der neue API-Test ergänzt eine künstliche Alt-Reihe über den tatsächlichen
Zuordnungsendpunkt, liest die Metadaten mit einem neuen Speicher, speichert
ein Fallrezept über die Formular-API und baut dessen PALM-Eingaben über
die Ausführungs-API ohne Start. Die Stationslage liegt in einer anderen
Zelle: Der Bau gelingt mit Kennzeichnung „standortfremd“. Erneutes Laden
liest das gespeicherte Rezept; Stundenwerte bleiben erhalten und die
hochgeladene Roh-CSV wird byteweise verglichen. Die Komponentenprüfung
verbindet die tatsächliche Wetterauswahl mit der tatsächlichen Anzeige
des Zuordnungsknopfs und prüft das Speichern vor und nach dem
Zuordnungsereignis, einschließlich erhaltener Falleingaben.

Auf `04c553b` plus diesem Arbeitsstand bestanden 132 ausgewählte
Python-Tests und die neun CLI-Prüfungen von `reihe_bauen.py`, zusammen
141. Die Auswahl enthält bestehende Rechteprüfungen, die Erkennung
fehlender Stationsangaben und den Fallbau mit gleicher beziehungsweise
anderer Zelle. Die drei JavaScript-Komponentenprogramme für Fallformular,
Zuordnungsdialog und Upload/Vorschau bestanden ebenfalls. Der wiederholbare
Aufruf mit temporären Betriebspfaden steht im erweiterten
[Prüfrezept](docs/werkzeuge.md#13-wetterhilfe-und-zeitreihenvorschau-prüfen).
Die neuen Tests wurden gegen die tatsächlichen Rückgabeformen und
Statusknoten berichtigt, ohne bestehende Zusicherungen zu entfernen.

Eine Browserprobe mit Playwright und eingeschalteter Chromium-Sandbox
brach in der installierten Playwright-Umgebung mit
`AssertionError: rimraf: callback function required` ab. Deshalb gibt es
keinen neuen Browsernachweis und keine Aussage zur Bereitstellung im
laufenden Dienst. Die Installation wurde nicht verändert. Dienste,
Warteschlangen und PALM wurden nicht gestartet; alle Testdaten sind
künstlich und liegen in temporären Ordnern. Der gesamte Wetterblock ist
inzwischen mit `a707a19` committet; eine Bereitstellung ist nicht nachgewiesen.

## Fachabgleich 0.3: Wetterhilfe und Zeitreihenvorschau (31.12.2026, Teilstand)

Dieser Abschnitt dokumentiert den geprüften Teilstand vor der anschließend
freigegebenen Funktionskorrektur; deren Stand und Nachweise stehen oben.

Anleitung 7 ist in Deutsch und Englisch weiter gegen Wetterauswahl,
Reihen-Import, Kalender, Speicherung und Fallübergabe abgeglichen.
Präzisiert sind gemeinsame Wetterauswahl, Modellzeit MEZ gegenüber der
Ortszeit des Falls, fehlende Druckwerte, notwendige CSV-Werte und
Strahlungsspalten, Tagesausschnitt und Windrichtungen. Die Feldhilfe nennt
auch den vorhandenen Sonderfall sich aufhebender Windrichtungen im
Oberflächenmodus. Rechenwege, Werte und Rechte wurden nicht geändert.

Die Tagesvorschau bezeichnet ihren Wind jetzt als Reihenwind und nennt
MEZ (UTC+1). Sie zeigt weiterhin die gespeicherten Werte, ohne den
Mindestwind eines späteren Falls einzurechnen. Deutsch, Englisch und
deutscher Rückfalltext sind angeglichen. Der neue Speichertest lädt eine
künstliche CSV hoch, baut einen Oberflächenfall mit höherem Mindestwind
und liest die Tagesvorschau und den Kalender mit einem neuen Speicher.
Die Vorschau behält den Ausgangswind und die Modellzeit; die Fallkopie
trägt den angehobenen Wind und die Sommerortszeit. Hochgeladene CSV und
Reihenprotokoll werden byteweise verglichen.

Auf Basis von `04c553b` plus diesem Arbeitsstand bestanden 120 ausgewählte
Python-Tests und neun weitere Prüfungen von `reihe_bauen.py`, insgesamt
129. Die Auswahl prüft auch den Upload über echte Serverendpunkte,
Projekt- und Profilrechte, Herkunft, Periodenmerker und Tags. Das
[Prüfrezept](docs/werkzeuge.md#13-wetterhilfe-und-zeitreihenvorschau-prüfen)
verwendet temporäre Betriebs- und Cachepfade sowie die vorhandene venv
unter `~/dev/klimacheck/.venv`, mit Quellpfaden dieses öffentlichen Checkouts.

Die drei JavaScript-Komponentenprogramme für Upload/Vorschau,
Zuordnungsdialog und Fallformular bestanden. Literaturabgleich,
Dokumentationsprüfung einschließlich Aktualitätsprüfung und Hilfebau
bestanden ebenfalls. Beide Nutzerhilfen sind neu gebaut; Adminhilfen
und Datenschutzseiten sind unverändert. Ein direkter JSON-Vergleich
mit `04c553b` bestätigt ausschließlich drei Erklärtextänderungen je
Sprachkatalog und den zugehörigen Text im Parameterkatalog.

Die zusätzliche Uploadprobe ohne Testschleifentakt wurde nach 45 Sekunden
ohne Ergebnis beendet. Mit demselben kurzen Takt wie in der vorhandenen
ASGI-Testhilfe bestand derselbe Aufruf; alle 22 Reihen-Importtests sind in
der Abschlussauswahl enthalten. Endpunkte, Threads, Binärkörper und das
bisherige innere Zeitlimit bleiben erhalten. Die erste neue Speicherprobe
fragte den Ortszeitversatz am falschen Metadatenpfad ab; die Zusicherung
liest jetzt `ortszeit.utc_versatz`. Eine Sprachprüfung fand zudem die noch
abweichende Feldhilfe; Parameterkatalog und beide Sprachfassungen wurden
angeglichen, die Prüfung besteht ohne geänderte Zusicherungen.

**Damals offener Bedienbefund:** `fallformular.js:607` deaktivierte Reihen ohne
Zuordnung in der Wetterauswahl und wechselte von einer solchen Auswahl
wieder zu einer freigegebenen Option. `index.html:2228–2230` zeigte den
Zuordnungsknopf dagegen nur für die gewählte Reihe ohne Zuordnung.
Damit widerspricht der beschriebene Einstieg in den Zuordnungsdialog
der Auswahlsteuerung. Die bisherigen getrennten Komponentenprüfungen
belegen diesen zusammenhängenden Bedienweg nicht. Der Befund wurde mit
dem Vorschlag vorgelegt, die Auswahl zur Zuordnung zu ermöglichen und
die vorhandene Prüfung beim Anlegen eines Falls beizubehalten.
Die Projektleitung hat die Funktionskorrektur inzwischen freigegeben;
sie und der betroffene Hilfeabsatz sind im Abschnitt darüber nachgeführt.
Dieser frühere Teilstand war kein Abschluss des Wetterkapitels.

Der Arbeitsstand ist nicht committet oder im laufenden Dienst geprüft.
Es gab keinen neuen Browserlauf; Dienste, Warteschlangen, PALM und
produktive Datenordner wurden nicht gestartet oder verändert.
OpenData-Gesamtabgleich, Handbuchbau und übrige Teile von Anleitung 8–13
bleiben zurückgestellt beziehungsweise offen.

## Fachabgleich 0.3: allgemeine Standortdarstellung und Bodenprofile (31.12.2026)

Die allgemeinen Standortangaben sowie die Absätze zu Materialfarben,
Bodenprofilen und Umgebungsübersicht in Anleitung 4 sind in Deutsch und
Englisch gegen Darstellung, Szenariokern, Speicherung und PALM-Feldbau
abgeglichen. Die Farbbeschreibung umfasst auch Wasserblau und Braun
für offene Böden in eigenen Paketmaterialien. Die Bodenhilfe benennt
den Erhalt gesetzter Standardtypen beim Belagwechsel, die Ablösung
eigener Profile durch einen Standardtyp und die Rückkehr zur Belagsvorgabe.
Die Umgebungsübersicht setzt gespeicherte Kontextdaten voraus und wird
von der bearbeitbaren Kernkarte unterschieden.

Die Legende für das dunkle Quadrat in der Bodenansicht lautet jetzt
„Bodentyp ausdrücklich gesetzt“, einschließlich Englisch und deutschem
Rückfalltext. Die Darstellung prüft den gespeicherten Standardbodentyp;
sie unterscheidet dessen Herkunft aus Standortpaket und Szenario nicht.
Die bisherige Beschriftung „im Szenario festgelegt“ war deshalb zu eng.
Kennzeichnungen, Farben, Materialwerte, Speicher- und Rechenlogik sowie
Rechte und Werkzeugfreigaben sind unverändert.

Ein neuer Test schreibt ein synthetisches Standortpaket mit eigenem
Bodenprofil. Er speichert einen Standardbodentyp im Szenario, liest mit
neuen Speichern erneut und prüft dessen PALM-Feld, den Erhalt beim
Belagwechsel und die Rückkehr zur Belagsvorgabe. Die Originaldateien des
synthetischen Pakets werden byteweise verglichen. Ein weiterer Test
prüft Wasserblau und Braun in der Materialdarstellung; die Kartenprüfung
prüft die Bodentypmarkierung zusätzlich im Ist ohne Szenariomaßnahmen.

Die Auswahl auf Basis von `01289de` plus diesen Änderungen bestand mit
109 Python-Tests und drei JavaScript-Komponentenprogrammen. Der Aufruf
mit temporären Daten-, Job-, Protokoll- und Cachepfaden steht im
[Prüfrezept](docs/werkzeuge.md#12-standortdarstellung-und-bodenprofile-prüfen).
Verwendet wurde die bestehende KlimaCheck-venv unter
`~/dev/klimacheck/.venv`, mit Quellpfaden dieses öffentlichen Checkouts.
Beim ersten Probelauf verwendete der neue Speichertest noch den
voreingestellten Protokollpfad außerhalb seiner Testablage; die
Schreibversuche wurden als nur lesbar verweigert. Der Test setzt seinen
Protokollpfad inzwischen ausdrücklich in die temporäre Ablage, die
gesamte Auswahl lief danach mit temporären Betriebspfaden.

Nach dem Netzausfall am 31.12.2026 wurde dieselbe Auswahl auf `01289de`
plus diesem Arbeitsstand erneut ausgeführt: Alle 109 Python-Tests und
die drei JavaScript-Komponentenprogramme bestanden mit temporären
Betriebspfaden erneut.

Literaturabgleich, Dokumentationsprüfung einschließlich Aktualitätsprüfung
und Hilfebau bestanden. Beide Nutzerhilfen sind neu gebaut; Adminhilfen
und Datenschutzseiten sind unverändert. Ein direkter Vergleich mit
`01289de` bestätigt, dass die Anwendungsänderung nur die Bodenlegende in
beiden Sprachkatalogen und deren deutschen Rückfalltext betrifft. Die
zurückgestellten Unterabschnitte von Anleitung 4 sind unverändert.

Dies ist ein Teilabgleich von Anleitung 4. Die Unterabschnitte zum
OpenData-Import, Modellbau, eigenen Geodaten und externen Bezugsquellen
behalten ihre bisherigen Teilnachweise und offenen Rest; kein Abschluss
des gesamten Kapitels. Abschnitt 7 sowie übrige Teile von 8–13 bleiben
offen. OpenData-Gesamtabgleich und Handbuchbau bleiben zurückgestellt.
Der Block ist inzwischen mit `04c553b` committet; eine neue Browserprüfung oder
Bereitstellung im laufenden Dienst ist nicht nachgewiesen. Dienste,
Warteschlangen und PALM-Läufe wurden nicht gestartet.

## Fachabgleich 0.3: Kartierung, Planvorlagen und Schatten (31.12.2026)

Die bisher als Rest von Anleitung 6 geführten Abschnitte zu Kartierung,
Planvorlagen und Schatten sind in Deutsch und Englisch beschreibend gegen
Oberfläche, Speicherung, Rechteprüfung und Ergebnisleser abgeglichen.
Der englische Lernpfadeinstieg nennt jetzt Modellbau. Der Luftbildtext
unterscheidet das automatische Einschalten beim Leerprojekt vom späteren
Umschalten und beschreibt den flüchtigen Bildcache. Planrechte,
gemeinsame Ablage am Basisstandort, synthetische Modellstandorte,
Überdeckungsstichprobe und Rasterablage außerhalb von Git sind präzisiert.
Die veraltete Schattenansicht entfällt aus der Beschreibung.

Der Schattenabschnitt trennt PALM-Strahlung und die daraus abgeleiteten
Prozentwerte und Sonnenstunden. Kartensumme und fortlaufender Tagesgang
sind unterschieden. Größenbeschreibung und Sprachkataloge bezeichnen die
bereits dokumentierte WMO-Rechengrenze nicht länger als eigene Annahme.
Rechenwege, Schwellen, Parameterwerte, Speicherung und Zugriffsregeln
wurden nicht geändert.

Ein neuer Test prüft einen gespeicherten WGS84-Plan auf einem gedrehten
UTM-Modellgitter gegen eine räumlich konstante Farbfläche, einschließlich
unveränderter Originaldatei. Der bestehende Leerprojekt-API-Test lädt die
gespeicherte Kartierung mit einem neuen Speicher erneut und prüft wirksame
Raster, Maßnahmen und weiterhin private Sichtbarkeit. Der Sonnenstundentest
prüft zusätzlich die Kartensumme bei Auswahl der ersten Ausgabe.

Auf Basis von `612b343` plus diesen Änderungen bestanden 94 ausgewählte
Python-Tests und die drei JavaScript-Komponentenprogramme für eigene
Beläge, Fallformular und Hilfeknopf. Die Auswahl steht als
[Prüfrezept](docs/werkzeuge.md#11-materialabschluss-und-anleitung-6-prüfen)
in der Werkzeugübersicht. Verwendet wurde die bestehende KlimaCheck-venv unter
`~/dev/klimacheck/.venv`, mit Quellpfaden dieses öffentlichen Checkouts
und einem beschreibbaren Numba-Cache unter `/tmp`, wie im vorhandenen
[Prüfrezept](docs/werkzeuge.md#8-gezielte-prüfung-der-befundbereinigung).
Der erste Aufruf mit Systempython scheiterte an dessen älterem Pydantic;
der anschließende erweiterte Lauf ohne eigenen Numba-Cache an der nur
lesbaren externen Python-Umgebung. Die Testbedingungen wurden berichtigt,
Tests und Zusicherungen blieben erhalten.

Literaturabgleich, Dokumentationsprüfung einschließlich Aktualitätsprüfung
und Hilfebau bestanden. Beide Nutzerhilfen sind neu gebaut; Adminhilfen
und Datenschutzseiten bleiben unverändert. Der direkte Vergleich des
Größenkatalogs mit `612b343` bestätigt unveränderte numerische Einträge;
in beiden Sprachkatalogen ist jeweils nur der Sonnenstunden-Erklärtext geändert.

Der Block ist inzwischen mit `01289de` committet; seine Bereitstellung
im laufenden Dienst ist nicht nachgewiesen. Es gab keinen neuen Browserlauf, keine
QGIS-Bedienprüfung und keinen Liveabruf eines Luftbilddienstes. Die von
der Projektleitung bestätigten bisherigen Browserprüfungen bleiben davon
getrennt. Keine Dienste, Warteschlangen, PALM-Läufe oder produktiven
Datenordner wurden angefasst.

Der bisher benannte Rest von Abschnitt 6 ist damit beschreibend bearbeitet.
Für die weitere Hilfe- und Handbuchvorbereitung bleiben Abschnitt 4 und 7
sowie übrige Teile von 8–13 neben ihren bisherigen Nachweisen offen.
OpenData und Handbuchbau bleiben zurückgestellt; der lokale Konzeptreview
wurde hier nicht geändert oder erneut inhaltlich geprüft.

## Abschluss Materialhinweise und kurze Pufferkarten (31.12.2026)

Die Pufferkarten zeigen je einen Erklärungssatz. Vollständige Erläuterungen
und stufenabhängige Testhinweise stehen im vorhandenen i-Feld der jeweiligen
Kartenüberschrift. Die gewählte Stufe und die Sprache aktualisieren diese
Texte weiter; Öffnen und Schließen ist geprüft. Risikowarnung und berechnete
Maße bleiben sichtbar. Faktoren, Vorgaben und Rechenübergabe sind unverändert.

Der Materialvorspann von Anleitung 6 und die zugehörigen Erklärtexte sind in
Deutsch und Englisch abgeglichen. Beläge können Oberflächenwasser verdunsten;
die Feuchtevorbelegung ist von eigenen Rezeptwerten und der Sättigungsgrenze
getrennt. Bodentemperaturen folgen der Bodenquelle oder eigenen Vorgaben.
Kennwerte werden nicht mehr pauschal als Temperatur- oder Verdunstungsvorhersage
beschrieben. Katalogwerte und eigene Modellwerte sowie die tatsächliche
Schichttiefe der Katalogdarstellung sind unterschieden. Kein Rechenweg oder
Parameterwert wurde geändert.

Die Projektleitung bestätigt am 31.12.2026, dass sie die vollständige
Browserbedienung nach jedem gelieferten Schritt prüft und die Ergebnisse
bislang positiv sind. Frühere pauschale Angaben zu einer offenen
Browserabnahme sind damit für diese bereits gelieferten Stände nachgeführt.
Die anschließenden Änderungen dieses laufenden Blocks sind davon zeitlich
getrennt. Agentenseitige Sandboxgrenzen sind keine fehlende Browserabnahme
durch die Projektleitung.

Die Text-/Pufferänderungen wurden während der Arbeit von der Projektleitung
mit `f29549b` committet. Die ergänzten Tests, Anleitung, gebauten Nutzerhilfen
und die damalige Statusnachführung sind inzwischen mit `612b343` committet.
Die frühere Angabe, diese Abschlussdateien seien noch nicht committet,
ist damit überholt. Auf Basis von `f29549b` plus Abschlussänderungen bestanden
55 gezielte Python-Tests und drei JavaScript-Komponentenprogramme. Die neuen
Zusicherungen prüfen die tatsächlichen Materialerklärungen in beiden Sprachen,
kurze Karten, erhaltene vollständige Hilfen und unveränderte Rechenwerte.
Die Commitkennung des vorigen Oberflächenblocks lautet `c2087f9`; die zuvor
irrtümlich vorangestellte Null ist in STATE berichtigt.

Die erneute Abschlussprüfung auf `612b343` am 31.12.2026 bestand mit
57 Python-Tests und den drei JavaScript-Komponentenprogrammen für eigene
Beläge, Fallformular und Hilfeknopf. Der anschließende Fachabgleich und
dessen neuer Quellstand sind im Abschnitt darüber getrennt beschrieben.

Kartierung, Planvorlagen und Schatten blieben nach diesem Materialabschluss
als nächster Teil von Abschnitt 6 offen; ihre anschließende Bearbeitung
steht im Abschnitt darüber. Abschnitt 4 und 7 sowie übrige Teile von 8–13
bleiben neben ihren bisherigen Nachweisen offen. OpenData und Handbuchbau
bleiben zurückgestellt. Keine Dienste, Warteschlangen, PALM-Läufe oder
produktiven Datenordner wurden angefasst.

## Oberfläche und Fachabgleich 0.3: Kopfzeile und Gebäudehilfe (31.12.2026)

Der zusätzliche Sprachwähler im eingebetteten Simulationsassistenten ist auf
Auftrag der Projektleitung entfernt. Die zentrale Wahl im Seitenkopf bleibt;
auf der Hauptseite nutzt sie die bestehende Option ohne Seitenneuladen.
Das bestehende Sprachwechselereignis aktualisiert den Assistenten weiter.
Der Komponententest prüft die fehlende zweite Auswahl und erhält dabei eigene
Eingaben, Rechenart und den geöffneten Zustand der geprüften Bereiche.
Der tatsächliche zentrale Auswahlhandler ist im Sprachmodultest mitgeprüft.

Reguläre Knöpfe und Auswahllisten der Hauptseite verwenden gemeinsame
Grundstile; die Sprachwahl nutzt dieselben Vorgaben mit Rückfallwerten auf
anderen Seiten. Die Kopfzeile gruppiert Hilfe/Werkzeuge/Neuigkeiten,
Verwaltung und Sprache/Zugang. Die zweite Zeile enthält Arbeitsaktionen
mit Meine Arbeit, Fallplanung, Unterricht und Lernpfad sowie die Anzeigegruppe
mit Stufe und Hilfeknöpfen. Bestehende Ziele, Kennungen und Freigabemerkmale
sind erhalten; die Gruppen sind auf Deutsch und Englisch beschriftet.

Der Gebäudeabschnitt der Anleitung 6 ist beschreibend gegen Materialeditor,
Szenariospeicher und PALM-Treiber abgeglichen, einschließlich Deutsch/Englisch.
Er unterscheidet Bibliotheksänderungen im Ist von Modellzuweisungen im Szenario,
Wasseroberflächen von Bodenaufbauten, kantenzusammenhängende Gebäudegruppen von
Eckberührungen sowie Aufstocken von Neubau auf freiem Boden. Dachgrün und
Dachbäume bleiben auf bereits bebauten Zellen erhalten. Gitteränderungen hängen
auch vom Anker und festen Vorgaben ab; gebaute Fälle behalten ihr Gitter.
Werkzeughinweise, Themenhilfe und der entsprechende Editorvertrag sind nachgeführt.
Rechenlogik, Parameterwerte, Speicherung und Zugriffsprüfungen sind unverändert.

Auf Basis von `06a536a` plus Arbeitsbaum bestanden 147 ausgewählte Python-Tests
und fünf JavaScript-Komponentenprogramme. Drei neue Strukturtests prüfen die
Kopfgruppen und erhaltene Aktionen. Zwei weitere neue Tests prüfen eine
Wasserzuweisung ohne Bodenprofil mit erneutem Laden und PALM-Feldbau sowie
die Änderung einer Gebäudegruppe über Höhenwechsel, aber ohne Diagonalverbindung.
Vier zusätzliche Zusicherungen prüfen erhaltenes Dachgrün und relative Baumhöhe.
Die API-Prüfungen liefen mit echten Threads und künstlichen Daten; kein PALM-Lauf.

Die Browser-Sichtprüfung scheiterte beim normalen Firefox-Start an
`unshare(CLONE_NEWPID): EPERM`; keine Abschaltung der Sandbox. Das zusätzliche
Ergebnis-Komponentenprogramm ist beim Aufruf von Python durch Node mit
`spawnSync python3 EPERM` blockiert und zählt nicht zu den fünf bestandenen
Programmen. Beide Nutzerhilfen sind neu gebaut; Adminhilfen unverändert.
Die Projektleitung hat die bisherigen Browserprüfungen inzwischen positiv
bestätigt; die genannte Sandboxgrenze betrifft die agentenseitige Automatisierung.

Die Anleitung bleibt insgesamt offen: In Abschnitt 6 fehlen der einleitende
Belags-/Materialteil, Kartieren, Planvorlage und Schatten neben den vorhandenen
Teilnachweisen; außerdem Abschnitt 4 und 7 sowie übrige Teile von 8–13.
OpenData bleibt zurückgestellt. Der Block ist mit `e2c876f` (Gebäude-/Wassertests)
und `c2087f9` (Oberfläche und Gebäudehilfe) committet.

## Fachabgleich 0.3: Vegetationsdarstellungen und Baumangaben (31.12.2026)

Der Vegetationsteil von Abschnitt 6 der Anleitung ist in Deutsch und Englisch
gegen Adapter, Baumgenerator, Erfassungsregeln, Fallbau und Kartendarstellung
abgeglichen. Zellvegetation, Parameterbaum und PALM-Baum sind von den
Bedienungsstufen getrennt; die tatsächliche Werkzeugfreigabe bleibt beim Profil.
Zellvegetation, flächiger Bestand und Parameterbäume erzeugen nur Blattflächen.
Die Hilfe nennt den Aufruf von palm_csd und den getrennten Eingabeweg für
aufgelöste Kronenvolumen. Heckenwerte werden nur bei neuen oder in der Höhe
geänderten Zellen neu bestimmt; unvollständige Parameterbäume werden von
PALM-Bäumen mit ergänzten Vorgabewerten unterschieden.

Feld- und Themenhilfe, Werkzeughinweise, zugängliche Grafiktitel, Paketvertrag
und Adapterkommentar sind entsprechend nachgeführt. Sprachschlüssel bleiben
erhalten. Rechenlogik, Parameterwerte, Speicherung und Zugriffsregeln sind
unverändert. Zwei neue Tests prüfen fehlende Astflächen bei Zellvegetation und
Parameterbäumen sowie die Überlagerung mit echten palm_csd-Bäumen: punktweises
Maximum der Blattflächen, unveränderte Astflächen des PALM-Baums.

Auf Basis von `b07a11d` plus Arbeitsbaum bestanden 122 ausgewählte Tests und
das JavaScript-Komponentenprogramm für die Profiloberfläche. Beide Nutzerhilfen
sind neu gebaut; beide Adminhilfen blieben unverändert. Kein PALM-Lauf und
keine vollständige Browser- oder Betriebsabnahme wurden durchgeführt.

Kein vollständiger Abschluss der Anleitung oder von Abschnitt 6: Dort bleiben
der einleitende Belags-/Materialteil, Gebäude, Kartieren, Planvorlage und
Schatten neben den bisherigen Teilnachweisen zu prüfen. Außerdem bleiben
Abschnitt 4 und 7 sowie die übrigen Teile von 8–13 offen; OpenData ist
zurückgestellt. Der Block ist mit `683d303` (Tests/Kommentar) und `06a536a`
(Hilfe) committet. Auslieferung im laufenden Dienst nicht geprüft.

## Fachabgleich 0.3: Szenarien, Kopien und höchste Stufe (31.12.2026)

Abschnitt 5 der ausführlichen Anleitung ist im heutigen beschreibenden
Umfang gegen Speicher, Rollenregeln und Oberfläche abgeglichen, einschließlich
Deutsch und Englisch. Eigene, freigegebene und ausdrücklich zugeordnete
Varianten sind unterschieden. Bearbeiten, Rechnen, Freigeben, Importieren,
Versionen und Löschen haben ihre jeweils nötigen Rechte. Die Anleitung
verspricht keine allgemeine Ist-Bearbeitung mit den Maßnahmenwerkzeugen;
der Ist-Materialeditor hat einen eigenen Zugangsweg.

Kopien halten die Maßnahmen ihrer Vorlage zum Kopierzeitpunkt fest. Spätere
Vorlagenänderungen werden nicht automatisch übernommen. Gemeinsame Paketbasis
und eingefrorene Eingaben gebauter Fälle sind davon getrennt. Der vorhandene
Ist-Hinweis nennt diese Unterschiede genauer. Die Beschränkung auf eine
eigene wartende oder laufende Rechnung und die Höchstwerte richten sich
nach der höchsten erlaubten Stufe, nicht nach der gewählten Ansicht. Die
Gitterankerbeschreibung nennt den größeren Projektwert und die Grenze bei
bereits höheren Szenen. Rechenwege, Werte und Zugriffsprüfungen sind unverändert.

Die gezielte Auswahl mit 116 Tests bestand auf Basis von `31b8c8f` plus
Arbeitsbaum. Ein zusätzlicher Test kopiert eine echte gespeicherte Variante,
ändert die Vorlage, öffnet den Speicher erneut und prüft unveränderte Bytes
sowie die tatsächlich unterschiedlichen Baumstände. Die JavaScript-Prüfungen
für Profiloberfläche und Fallformular bestanden ebenfalls. Beide Nutzerhilfen
sind neu gebaut; keine PALM-Rechnung oder Browserabnahme.

Die zusätzliche globale Sprachwahl im Fallformular besteht seit `93846dd`
vom 22.11.2026, die Kopfwahl seit `a68ffb0` vom 23.11.; die Frage dazu ist
am Code und Verlauf beantwortet. Beide schalten dieselbe Oberflächensprache.
Eine Entfernung war in diesem damaligen Block nicht beauftragt und wurde dort
nicht vorgenommen; der spätere Auftrag und seine Umsetzung stehen oben. Der
überarbeitete Handbuchentwurf ist separat mit gerenderten SVGs nachgeprüft;
sechs konkrete Restpunkte sind im lokalen Review festgehalten. Konzept und
Diagramme wurden nicht geändert, ein Sammler wurde nicht gebaut.

Die Anleitung hat weiterhin keinen vollständigen Dateiabschluss. Offen bleiben
Abschnitt 4 und 6–7 sowie die übrigen Teile von 8–13 neben ihren bisherigen
Teilnachweisen; der OpenData-Gesamtabgleich ist zurückgestellt. Dieser Block
ist mit `6ac8c8f` (Kopiernachweis) und `b07a11d` (Szenarienhilfe) committet;
die Auslieferung im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: Einstieg, Hilfeknöpfe und Kartenbedienung (31.12.2026)

Die Abschnitte 1–3 der ausführlichen Anleitung sind im heutigen beschreibenden
Umfang gegen Oberfläche, Rechteprüfung und vorhandene Fachbelege abgeglichen,
einschließlich der englischen Gegenfassung. Einstiegsknopf, Sichtbarkeit der
i-Knöpfe, sprachabhängige Baumnamen, Expertenfreigabe und Diagnosezugang sind
präzisiert. Der Kartenzeiger überträgt relative Bildpositionen bei passendem
Seitenverhältnis; er prüft keine geografische Ortsgleichheit. Fensterzustand,
Standardanordnung und Speicherung der Spaltenbreiten sind genauer beschrieben.
Der ungültige Software-Sprunganker entfällt; der englische Methodeneinstieg
führt zur vorhandenen englischen Fassung.

Drei Stufentexte je Sprachkatalog, ihre zwei deutschen Rückfalltexte und die
Parameterhilfe nennen Rechnen mit festen Vorgaben in Einfach und die gesonderte
Expertenfreigabe für eigene PALM-Parameter und experimentelles RANS. Die
Bedienung, Zugriffsregeln, Rechenwege und Parameterwerte sind unverändert.
Zwei überholte Quellkommentare zur Sprache und Stufenwahl sind berichtigt.
Der beauftragte kritische Review des Handbuchkonzepts ist separat abgelegt;
Konzeptdateien, Diagramme und Handbuchbau sind unverändert. Die Projektleitung
priorisiert die bestehende fachliche Bereinigung vor dem neuen Buchbau.

Die Abschlussauswahl bestand auf Basis von `955044c` plus Arbeitsbaum mit
126 Tests. Drei JavaScript-Komponentenprogramme bestanden ebenfalls. Ein
neuer Fall im Profiltest prüft tatsächliche Baumbeschriftungen in Deutsch
und Englisch, Stufenwechsel, eigene Vorlagennamen und fehlende Katalognamen.
Eine gesonderte Probe führt die unveränderten Zeigerfunktionen an künstlichen
Canvas-Geometrien aus; sie belegt die relative Übertragung und das Ausblenden,
keine geografische Zuordnung oder Browserabnahme. Beide Nutzerhilfen sind neu
gebaut; beide Adminhilfen blieben unverändert.

Kein vollständiger Dateiabschluss der Anleitung: Die übrigen Abschnitte 4–7,
weitere Teile von 8–9 und 10–13 behalten ihren einzeln erfassten Rest neben
vorhandenen Teilnachweisen. Vollständige Browser-, System- und Betriebsabnahme
bleiben offen; OpenData ist zurückgestellt. Baumnamentest und Kommentare
sind mit `16ca7bb`, Einstiegshilfe und Stufenhinweise mit `31b8c8f` committet;
die Auslieferung im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: Kurzanleitung, Stufen und Sichtbarkeit (31.12.2026)

Die Kurzanleitung ist in Deutsch und Englisch im heutigen beschreibenden
Umfang vollständig am Code und an den vorhandenen Belegen abgeglichen.
Sie unterscheidet die Anlage einer Idee in Einfach von der Szenariokopie
ab Unterricht und den direkten Rechenauftrag von Speichern und Starten.
Sichtbarkeit, Rechenrechte, Vergleichsrichtung und profilabhängiger Export
sind präzisiert. Anleitung und Kurzanleitung ordnen den bisherigen
Einschwingrichtwert als nicht für jeden Fall nachgewiesene Grenze ein.

Die ausführliche Anleitung nennt in beiden Sprachen den gesonderten
experimentellen RANS-Zugang. Zwei Oberflächenhinweise zur Sichtbarkeit
berücksichtigen Administration und ausdrücklich zugeordnete Mitglieder,
auch nach Rücknahme einer Freigabe. Die englische LES-Methode verwendet
für beide Pufferkarten die tatsächlichen Beschriftungen des Sprachkatalogs.
Zugriffsregeln, Rechenwege, Fallvorgaben und Materialwerte sind unverändert.

Auf Basis von `0121ee8` plus Arbeitsbaum bestanden 125 ausgewählte Tests und
getrennt eine weitere Sprachprüfung der Nachrichtenfunktion. Drei
JavaScript-Komponentenprüfungen bestanden ebenfalls. Ein neuer Test führt
Anmeldung, gespeicherte Freigabe und Rücknahme mit künstlichen Zugängen,
echten Endpunkten und Threads aus; die Test-Szenariodatei bleibt bytegleich.
Die anfangs beobachteten ASGI-Zeitlimits sind durch Verwendung der bereits
vorhandenen getakteten Testhilfe in den betroffenen Testaufrufen behoben.
Die Fünf-Sekunden-Frist und sämtliche bisherigen Zusicherungen bleiben
bestehen. Beide Nutzerhilfen sind neu gebaut.

Der Dateiabschluss betrifft die Kurzanleitung DE/EN. Die ausführliche
Anleitung ist in den benannten Abschnitten zusätzlich geprüft; ihr übriger
Rest und der der LES-Methode bleiben je Datei erfasst. Eine vollständige
Browser-, System- oder Betriebsabnahme ist das nicht. Tests und Testhilfe
sind mit `7fb2b58`, Bedienkorrekturen mit `955044c` committet; die
Auslieferung im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: Puffer, Startwind und historische Versuche (31.12.2026)

Die LES-Methode und ihre englische Gegenfassung unterscheiden die heutigen
Pufferkarten von den alten Stufenversuchen. Der Seitenabstand ist als
Projektwahl von den Literaturangaben für Luv und Lee getrennt. Kaltstart
und zulässiger Restart sind präzisiert. RANS, Sonnensegel, alte Importpläne,
Paketfassungen und damalige offene Punkte sind mit ihrem historischen Stand
eingeordnet. Die alte Tageslaufzeit ist ausdrücklich eine Hochrechnung.
Im Puffervergleich sind die vorhandenen Zahlen als mittlere absolute
Zellabweichungen bezeichnet; die Zahlen und die Ergebnis-JSON bleiben gleich.

Bedienhinweise, Parameterhilfe, Sprachkataloge und Formularbeschriftungen
nennen die Dämpfung des Startwinds statt eine Dämpfung des Randwinds.
Neue LES im Formular haben sie bei beiden Pufferkarten ein; gespeicherte
Vorlagen und feste Profile behalten ihren Wert, soweit die Pufferart ihn
zulässt. Ein neuer Test führt den unveränderten Klassenkörper des gebundenen
PALM-meteo-Plugins mit künstlichen Feldern aus. Er prüft horizontale Abstände,
alle drei versetzten Windkomponenten und unveränderte Randwertfelder.
Die Dämpfungsrechnung und die Fallvorgaben sind unverändert.

Auf Basis von `b0bf3af` plus Arbeitsbaum bestanden 268 Tests; drei Fortran-
prüfungen sind ohne gewählte palmrun-Konfiguration übersprungen. Die
JavaScript-Komponentenprüfung des Fallformulars bestand ebenfalls,
einschließlich neuer Fälle, Vorlagen und fester Profile. Das ist keine
Browserabnahme oder PALM-Rechnung. Beide Nutzerhilfen sind neu gebaut.

Der zusätzliche Abgleich betrifft die benannten Methoden- und Hilfeabschnitte.
Weitere historische Laufzahlen, STG-/Werkzeugdetails und die übrigen
Bedienabschnitte behalten ihren Rest je Datei; kein vollständiger Abschluss
der LES-Methode oder der Bedienhilfen. Mit `0121ee8` committet; die Auslieferung
im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: Grundlagen und weitere LES-Aussagen (31.12.2026)

SCIENCE ist in Deutsch und Englisch vollständig im Umfang der Kurzfassung
gegen Rechenwege, vorhandene Fachbelege und PALM-Original abgeglichen.
Schulstation und DWD-Strahlungsquelle sind getrennt. Die Stammformel gilt
nur bis zur horizontalen Rasterweite; dickere Stämme haben einen eigenen
Verteilungszweig. Sechs PALM-Korrekturen sind auf neue LES-Fälle bezogen.
Ein neuer Test prüft die tatsächlichen Stammwerte beider Zweige und zweier
Rasterweiten mit palm_csd. Rechenroutinen und Materialparameter sind unverändert.

Die LES-Methode unterscheidet in beiden Sprachen den gemeinsamen Falldruck,
stündliche Messwerte und Windrichtungen, Ortszeit und feste MEZ-Reihenachse,
Strahlung im Vorlauf und in der LES sowie Rasterecke und geografische Lage.
Die beiden PALM-meteo-Patches und die spätere Feuchtekorrektur sind ergänzt.
Die pauschale synthetische Verortung der frühen Versuche gilt nicht für
heutige Standortpakete. Ein überholter Hilfetext zur Fassadenbegrünung ist
DE/EN berichtigt: Der Blattflächenindex folgt der Zuordnung, intensiv 4,
extensiv 2. Der Dokumentationstest prüft jetzt beide Zweige; die früher
pauschale Wirkungseinstufung entfällt.

Die gemeinsame Abschlussauswahl auf Basis von `33ebfdd` plus Arbeitsbaum
umfasste 464 Tests: 461 bestanden, drei Fortranprüfungen sind ohne
ausgewählte palmrun-Konfiguration übersprungen. Sie enthält die 177
Installations-/Sprachprüfungen und 51 Komfort-, Zeit-, Höhen- und
Ergebnistests einschließlich der berichtigten Dokumentationserwartung.
Nicht ausgewählt sind Git-schreibende Betriebsstandtests und eine
historische Gegenprobe mit festem produktivem Datenpfad. Das sind
technische Nachweise, keine neue empirische Validierung oder PALM-Rechnung.

Der Dateiabschluss betrifft SCIENCE DE/EN. Für die LES-Methode sind die
benannten Abschnitte zusätzlich geprüft; insbesondere historische Lauf-
und Puffertabellen, weitere STG-/Werkzeugdetails sowie die übrigen Aussagen
der Abschnitte 9–14 behalten ihren einzeln erfassten Rest. Die übrigen
Fachseiten und Bedienhilfen für 0.3 folgen; OpenData ist zurückgestellt.
Mit `b0bf3af` committet; die Auslieferung im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: Installation, Compiler, Datenumzug und Betrieb (31.12.2026)

Installationsleitfaden und Analysebericht sind in ihrem heutigen
beschreibenden Umfang gegen die Skripte und vorhandenen Nachweise
abgeglichen. Rollenfolge und Passwortabfrage, Paketprüfung, Wiederholung,
Python-Umgebungen, Datenarchive, Umzug, Compiler und Dienstübernahme sind
präzisiert; die englischen Gegenabschnitte im Leitfaden sind nachgeführt.
Die Compileroptionen stimmen bis auf das bewusst entfernte -Werror mit
der originalen PALM-Testbauvorlage überein. Beide PALM-meteo-Patches sind
benannt. Historische Testergebnisse bleiben datierte damalige Angaben.

Drei neue Tests führen Archiv und Umzug an temporären Dateien aus. Sie
prüfen den tatsächlichen Archivumfang, unveränderte Testbytes, die
Pfadableitungen und die ältere Warteschlangenprüfung; die anschließende
Einrichtung ist ein Ersatzprogramm. Die ausgewählten 177 Installations-,
CPU-, Sprach-, Hilfe- und Werkzeugtests bestanden auf Basis von `33ebfdd`
plus Arbeitsbaum. Testfälle mit temporären Git-Schreibbefehlen sind in
dieser Auswahl ausdrücklich nicht enthalten.

Der Dokumentationsabgleich der beiden Dateien ist abgeschlossen. Offen
bleiben die reale Neuinstallation auf den unterstützten Systemen, die
Zwei-Rechner-Abnahme und die übrigen Betriebs-/Browsernachweise. Das
Umzugsskript erhält dadurch keine zusätzliche Arbeitsprüfung oder neue
Pfadbehandlung: Die vorhandenen Grenzen sind ausdrücklich beschrieben.
Keine Dienste, produktiven Daten oder PALM-Läufe geändert. Mit `d253f56`
committet; die Auslieferung im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: GeoPackage-Vorlagen und Modellpaket (31.12.2026)

Der OpenData-Bericht und die deutschen/englischen Bedienhinweise nennen
die tatsächliche Attributübernahme: bekannte Katalogoberfläche mit passender
Referenz und PALM-Bodentyp sind getrennt. Paketgebundene Materialkennungen
werden nicht einer gleich nummerierten Katalogoberfläche zugeordnet.
Die unterstützten Baumfelder, unveränderte Originaldateien und der erste
Herkunftsbeleg bei identischen Dateibytes sind präzisiert. Das Modellpaket
bindet tatsächliche Archivbytes und übernimmt keine überholte Kartierungs-
bestätigung nach einer Katalogänderung. Die Dateiaufbereitung ist von einer
pauschalen Bytegleichheit des gesamten lokalen Basispakets unterschieden.

Drei neue Tests prüfen diese Fälle mit tatsächlichen GeoPackage-Dateien,
gespeicherten Vorlagen und ZIP-Export. Alle 22 OpenData-Tests bestanden;
zusammen mit den fünf Neuinstallationsprüfungen waren es 27 Tests. Die
gemeinsame Auswahl bestand auf Basis von `0113495` plus Arbeitsbaum mit
199 Tests. Beide Nutzerhilfen sind neu gebaut. Import-, Zuordnungs- und
Rechenlogik sowie Materialwerte sind unverändert.

Der neue Abgleich betrifft die bezeichneten Vorlagen-/Exportabschnitte.
Amtliche Bodendaten, übrige Bodenprofil-/DOM-Kartierungsdetails und die
historischen Live-Befunde bleiben gesondert offen. Kein vollständiger
Dateiabschluss, keine neue Live-Dienstprüfung und keine Browserabnahme.
Mit `33ebfdd` committet; die Auslieferung im laufenden Dienst ist nicht geprüft.

## Installation: isolierte Nutzerkette und Testzeitlimit (31.12.2026)

Das dokumentierte Zeitlimit ist für die Neuinstallationsprüfung eingegrenzt:
Schon eine ausgeführte leere AnyIO-Threadfunktion liefert hier ohne weitere
Ereignisse ihr Ergebnis nicht rechtzeitig an die Testschleife. Die neue
getaktete Variante der vorhandenen ASGI-Testhilfe ermöglicht den bisherigen
Nutzerablauf mit echten Endpunkten, Threads, Middleware und Zugangsprüfung.
Die ursprünglichen Zusicherungen und das Fünf-Sekunden-Zeitlimit bleiben
erhalten. Der synchrone Endpunkt ist mit tatsächlichem Threadwechsel geprüft;
ein hängender Endpunkt wird weiterhin abgebrochen.

Alle fünf Neuinstallations-/Testhilfeprüfungen bestanden auf Basis von
`0113495` plus Arbeitsbaum, einschließlich der zuvor gescheiterten Kette:
leere Zugangs-/Profildateien, Projektanlage, Leitung, Mitgliedschaft,
Anmeldung, Ist-Zustand und eigene Szenarien. Die zusätzliche Prüfung des
Startskripts verwendet weiterhin einen Ersatzserver. Ein neu angelegtes
Zugangsdokument hat unverändert Version 3; allein die veraltete Meldung
Modell 2 ist in Deutsch und Englisch berichtigt und mit echten Dateien geprüft.
Die gemeinsame Auswahl mit OpenData, Installation, Paket, Rasterdarstellung,
Hilfe, Sprache und Werkzeugliste bestand mit 199 Tests.

Servercode, Zugangsprüfung und Rechenwege sind unverändert.
Keine reale Betriebssysteminstallation, Browserabnahme oder PALM-Rechnung
behauptet. Diese umfassenderen Nachweise und die Auslieferung im laufenden
Dienst bleiben offen. Der neue Testnachweis ist mit `0b9b4f9` committet.

## Installation: wichtige Einstellungen geführt abfragen (31.12.2026)

Vor dem Plan einer vollständigen Installation fragt der Assistent die
wichtigsten Werte mit den geladenen Einstellungen als Vorgaben ab. Die
Folge ist auch im Konfigurationsmenü erreichbar. Im klassischen Dialog
werden jetzt ebenfalls für gesamt Daten-, PALM-Arbeits- und Jobordner,
Prozesszahl, Port und Abarbeiter abgefragt. Für eine neue Umgebung folgt
die Rolle der gemeinsamen Vorgabe gesamt. Die Datenwurzel ist frei wählbar;
ohne Vorgabe gilt weiterhin ~/klimacheck_daten. Die bestehenden Bestätigungen
und der ausführbare Schrittplan bleiben erhalten; die Abfrage verschiebt
keine Daten. Leitfaden und neue Oberflächentexte sind DE/EN abgeglichen.

Vier neue Tests prüfen Vorgaben, rollenabhängige Fragen, Abbruch sowie freie
Pfade mit Leerzeichen, Speicherung durch den echten KlimaCheck-Schritt und
erneutes Laden. Die gemeinsame Auswahl zu Installation, Paketvertrag,
OpenData, Hilfe und Sprache bestand auf Basis von `7ae2db7` plus Arbeitsbaum
mit 169 Tests. Downloads, PALM-Bau und Dienste sind in den Dialogtests durch
isolierte Ersatzprogramme abgegrenzt; keine reale Neuinstallation behauptet.

Die damalige getrennte Neuinstallationsprüfung bestand mit einem von zwei
Tests: Der Startskript-Aufruf mit Ersatzserver bestand; die Nutzerkette
endete bei der ersten Anfrage an /api/standorte im 5-s-ASGI-Zeitlimit.
Den inzwischen bestandenen Nutzerablauf und seine Grenzen beschreibt der
neuere Testnachweis oben. Der Test entfernt geerbte KC-Variablen vor seinem
Kindprozess; die außen gesetzte Thread-Testoption allein wirkte dort nicht.
Keine Anmeldung, Middleware, Dienste oder laufenden Rechnungen geändert.
Mit `0113495` committet; keine Auslieferung im laufenden Dienst geprüft.

## Fachabgleich 0.3: Kopfdaten, Kartenraster und OpenData-Abschluss (31.12.2026)

Der Standortvertrag führt alle 19 Schemafelder mit ihrem tatsächlichen Leser
auf und trennt Kopfangaben, GeoTIFF-Georeferenz, Laden und fachliche Prüfung.
Der gemeinsame Schreiber, optionale Raster und das Entfernen alter eigener
Dateien sind beschrieben. Gebäudehöhenraster bestimmen die Form; PALM liest
seinen geografischen Ursprung aus der Rasterlage. Der OpenData-Bericht nennt
die bestehenden Abschlussregeln einschließlich ausschließlich OK für DGM1,
eines optionalen DOM-Ausfalls und der Herkunft ungeprüfter Vollständigkeit.
Indexjahr, Rasterabdeckung und erneuter SHA-256-Abgleich sind präzisiert.

Drei neue Paketprüfungen und eine neue OpenData-Prüfung bestanden mit der
gezielten Auswahl von 26 Tests auf Basis von `7ae2db7` plus Arbeitsbaum.
Alle 14 Paketexporttests und 28 Landesadaptertests bestanden. Geprüft sind
auch Registrierung, erneutes Laden und PALM-Treibererzeugung bei fehlendem
DOM und vollständigem DGM sowie der Raster-Rundlauf der optionalen Felder.
Das unveränderte Kopfdaten-Schema und ein tatsächlich geschriebenes Paket
sind strukturell geprüft. Der Schemaaufruf im Systempython hat keinen
eingerichteten Datumsformatprüfer; daraus wird kein Datumsnachweis abgeleitet.
Leser, Exporter, Schema und Rechenparameter bleiben unverändert.

Mit `7a115b8` committet. Der Standortvertrag bleibt hinsichtlich historischer
Rollen, Verweise und Schlussabschnitt gesondert offen. Beim OpenData-Bericht
bleiben die übrigen Kartierungs-, Boden- und Vorlagenabschnitte sowie die
historischen Live-Befunde gesondert zu prüfen. Keine neuen Live-Abrufe,
Standortdatenänderungen oder PALM-Läufe; der Gesamtabgleich bleibt offen.

## Fachabgleich 0.3: aufgelöste Kronenvolumen (31.12.2026)

Der Standortvertrag trennt Georeferenzprüfung beim Laden und fachliche
Volumenprüfung. Bereits eine gesetzte NoData-Kennung ist unzulässig;
der Treiber prüft außerdem passende Bänder, nichtnegative endliche Dichten
und Gebäudekollisionen. Die Bandmitten liegen über lokalem Gelände, der
PALM-Adapter ergänzt die leere Bodenebene und verschiebt Dichten oberhalb
eines Gebäudes um dessen belegte Modellschichten. Die Eingabe einer Hecken-
LAD wird von ihrer Verteilung auf ganze Höhenschichten unterschieden.

Vier neue Tests prüfen ungültige Dichten, NoData/CRS/Ursprung, eine
Gebäudekollision und ein zulässiges Volumen oberhalb eines Gebäudes.
Alle zehn Kronenvolumentests bestanden, einschließlich Paket-/Domain-
Speichern und erneutem Laden, Fallrezept-Prüfsummen, Geländebezug und
fehlendem lad_vertical_reference im erzeugten Static Driver. Die gemeinsame
Auswahl beider neuen Blöcke bestand mit 167 Tests auf Basis von `45e9fbc`
plus Arbeitsbaum. Bestehende Prüfregeln und Rechenwege sind unverändert.
Keine Standortdaten oder laufenden Rechnungen geändert.

Der neue Nachweis betrifft die benannten Vertragsabschnitte; übrige Teile
des Standortvertrags bleiben mit ihrem Rest in der Arbeitsliste erfasst.
Mit `7ae2db7` committet; die Auslieferung im laufenden Dienst ist nicht geprüft.

## Fachabgleich 0.3: Import- und Erfassungsregeln (31.12.2026)

Standortvertrag und OpenData-Beschreibung unterscheiden jetzt die beiden
Gebäudeimporte: Hessen verwendet eine eigene Höhenangabe oder die z-Spanne
der eigenen Flächen; NRW eine eigene Höhenangabe oder die Differenz aus
eigenem Dach und Boden. Gebäudeteile erben keine Elternhöhe. Getrennte
Objekte garantieren keine überschneidungsfreien zweidimensionalen Projektionen.
Der QGIS-Export schreibt Erfassungsbefunde mit nicht verwendbarem Status;
der Browserimport prüft vor der Projektanlage. Der bestehende Baumvergleich
behandelt geänderte Maße als neue Eingabe, eine reine Herkunftsänderung nicht.

Vier neue Prüfungen sichern diese Angaben: beide Gebäudeformate mit
angegebener, geometrisch abgeleiteter und fehlender Teilhöhe, den tatsächlichen
QGIS-Bericht samt unveränderten PALM-Feldern und den Bestandsvergleich.
Der OSM-Test umfasst zusätzlich einen offenen Weg mit area=yes und einen
geschlossenen Weg mit area=no. Alle sieben Importregeltests, 14 Paketexport-
und 17 Erfassungstests bestanden. In der gemeinsamen Auswahl des gesamten
Arbeitsstands einschließlich Kronenvolumen bestanden auf Basis von `45e9fbc`
plus Arbeitsbaum 167 Tests. Deutsch und Englisch der Bedienhinweise sind
abgeglichen; beide Nutzerhilfen sind neu gebaut.

Geändert sind Dokumentation und Tests, keine Import-, Erfassungs- oder
Rechenlogik. Der neue Abgleich schließt die benannten Vertragsabschnitte
ab, nicht den übrigen Standortvertrag oder den gesamten OpenData-Bericht.
Mit `552ee06` committet; die Auslieferung im laufenden Dienst ist nicht geprüft.

## Materialkarte: zusätzliche Kontrastansicht (31.12.2026)

Unter Ansicht steht „Material – Kontrast“ neben den bisherigen Basisfarben.
Der Materialcode bestimmt Farbton und Helligkeit. Unterschiedliche
Paketmaterialien sind damit nicht mehr auf sieben wiederkehrende
Helligkeitsstufen beschränkt; weitere Materialien oder andere Szenarien
ändern vorhandene Kontrastfarben nicht. Karte, Legende und Umgebungsübersicht
verwenden denselben Ablauf. Das DOM-Kartierwerkzeug behält die gewählte
Kontrastansicht. Die Zuordnung ist Darstellung, keine Stoffklassifikation.

Acht JavaScript-Komponentenprüfungen bestehen, einschließlich tatsächlicher
Zeichenfunktion, Ansichtswechsel, Legende und Anwendungscallbacks. Die
gemeinsame Auswahl auf Basis von `6f35573` plus Arbeitsbaum bestand mit
205 Tests. Für 23 vorhandene Liebig-Materialdefinitionen liegen 23
unterschiedliche Kontrastfarben und ein lokaler Farbvergleich vor.
Der vollständige Browserablauf ist nicht nachgewiesen: Chrome bricht in
dieser Umgebung mit „setsockopt: Operation not permitted“ ab; Rechte oder
Sandbox-Einstellungen wurden dafür nicht geändert. Die Funktion ist
implementiert und komponentengeprüft, mit `45e9fbc` committet. Die Auslieferung
im laufenden Dienst ist nicht geprüft.
Modellparameter und laufende Rechnungen bleiben unberührt.

## Historischer Teilbericht: Geltungsbereich klargestellt (31.12.2026)

docs/homogenisierung.md kennzeichnet die datierten Befunde und damaligen
offenen Schritte ausdrücklich als historischen Bericht. Alte Angaben zu
Neuberechnungen begründen keine aktuellen Aufgaben für archivierte Pakete.
Der frühere Registerstatus HG-K04 wird vom heute bestätigten Quellenstand
unterschieden. Historische Mess-, Paket- und Laufzahlen wurden weder neu
bestätigt noch geändert; alte Freigabeangaben gelten als damalige Angaben.
Die aktuellen Aufgaben und Nachweise stehen in STATE und der Arbeitsliste.
Der Abgleich dieses Teilberichts umfasst die Einordnung und die genannten
Statusaussagen, keinen vollständigen Neuabgleich aller historischen Zahlen.
Diese Textkorrektur ist mit `49b5105` committet; ihre Auslieferung im laufenden
Dienst ist nicht geprüft.

## Fachabgleich 0.3: Materialregister und übrige Regeln (31.12.2026)

Die Datei docs/materialdatenbank.md ist in ihrem heutigen
Dokumentationsumfang gegen Daten, Code und die bestätigten Quellen
abgeglichen. Alle 644 Definitionen, 2.988 Eigenschaften mit ihren
Belegtexten, 21 Quellenstände und die vollständige Lückentabelle stimmen
mit dem gespeicherten Bestand überein. Die Lückentabelle unterscheidet
41 fehlende Zahlen aus SOLWEIG-Referenzständen von 38 Definitionen ohne
eigene Stoffeigenschaften. Eine leere historische Umrechnungsliste und
das nicht mehr vorhandene Adapterfeld werden ausdrücklich eingeordnet.

Quellenrangfolge und Kennungsfamilien sind keine automatische Quellenwahl
im Fallbau. Die tatsächliche Nutzerpriorität und die Bindung gespeicherter
Zuweisungen sind geprüft und in Deutsch und Englisch präzisiert. Tartan,
Kunstrasen und die Laubstreu-Näherung sind bis zu den PALM-Feldern verfolgt.
Der MOF-Quellcode 12 ist vom gespeicherten Materialcode 102 unterschieden.
42 Albedotypen und 18 Rauigkeitspaare stimmen mit den Originaltabellen
von PALM 25.10.1 überein; die Originalhashes entsprechen den Quellenbelegen.

Auf Basis von `6f35573` plus Arbeitsbaum bestanden 202 Tests, darunter
sieben neue Prüfungen. Die fünf früher im Rasterizer fehlenden Materialien
sind zusätzlich an einem künstlichen Standort von der Kartierung über
Export und erneutes Laden bis zum PALM-Treiber geprüft. Die vollständige
Materialdatenbank besteht das unveränderte Schema 0.2 mit Draft 2020-12.
Die Datenbank, der Katalog, der Editor, der Resolver und der PALM-Treiber
sind unverändert; materialbestand.py hat allein einen präzisierten
Modulkommentar. Keine Standortdaten oder laufenden Rechnungen geändert.

Der Dateiabschluss betrifft den Dokumentationsabgleich, keine neue
empirische Modellvalidierung. Der Gesamtabgleich für 0.3 bleibt offen;
die übrigen Dateien behalten ihren einzeln erfassten Rest. Dieser neue
Block ist mit `de78d3f` committet; seine Auslieferung im laufenden Dienst ist
nicht geprüft.

## Fachabgleich 0.3: weitere Materialregeln (31.12.2026)

Außenwand-WDVS, Bitumenbahnen, Gebäude-Rauigkeit, Pocock-Beziehungen und
Baum-LAI sind gegen Materialbelege und die tatsächlichen Leser und Treiber
verfolgt. Der stationäre Wandwiderstand und die Wärmekapazitätsidentität
der drei Bitumendefinitionen sind nachgerechnet. Die Rauigkeitsvorgaben
aller sieben Gebäudetypen und die Wärmeübergangsformulierung sind am
PALM-Original gelesen; dessen Prüfsumme stimmt mit dem gespeicherten Beleg.

Die Beschreibung präzisiert drei Grenzen: Die hinterlegten Grasbeziehungen
werden nicht bei jeder Fläche automatisch angewandt; der Szenarioeditor
berechnet neue oder in der Höhe geänderte Hecken nur bei vorhandenem
eigenem LAD-Feld neu; der Gattungs-LAI von PALM-Bäumen wird nicht aus einem
geänderten Stammdurchmesser erneut abgeleitet. Das alte Heckenbeispiel zur
Vorzeichenprüfung wird vom tatsächlich begrenzten Wert unterschieden.
Deutsch und Englisch in der Verfahrensübersicht sind abgeglichen.

Sieben neue Tests sichern die Regeln und die tatsächliche Treiberübergabe.
Auf Basis von `65479cf` plus Arbeitsbaum bestanden gemeinsam mit den
Material-, Vegetations-, Karten-, Hilfe- und Sprachprüfungen 171 Tests.
Der ausführbare Inhalt von materialbestand.py ist unverändert; sein
Modulkommentar nennt das entfernte Extraktionswerkzeug nicht mehr als
verfügbar. Zwei dadurch erledigte historische Kommentar-Fundstellen sind
aus der Altlastenliste entfernt, keine neuen eingetragen. Datenbank,
Rechenparameter, Formeln und PALM-Läufe wurden nicht geändert. Dieser
Teilstand ist mit `6f35573` committet; eine Bereitstellung ist noch nicht
belegt. Den damaligen Rest der Materialdokumentation ordnet der neuere
Dateiabschluss oben ein.

## Materialkarte: Basisfarben aus der Liebig-Legende (31.12.2026)

Sieben Katalogoberflächen und die graue bzw. grüne Basisfarbe für
Paketoberflächen sind an die bereitgestellte Farbvorlage angepasst.
Vorhandene Katalogzuordnungen eines Paketmaterials werden weiterverwendet;
es gibt keine neue Liste einzelner Paketnamen oder eine globale Zuordnung
der Liebig-Bodencodes. Ein Farbtabelleneditor ist nach dem Nachtrag der
Projektleitung nicht vorrangig und hier nicht implementiert.

Fünf JavaScript-Prüfungen über unittest prüfen die vorgegebenen HEX-Werte,
Paketzuordnung, andere Bedeutungen gleicher Codes, übrige Farben sowie die
tatsächliche Zeichenfunktion und ihre Legende mit aufgezeichnetem Canvas/DOM.
Ein vollständiger Browserablauf ist damit nicht belegt; ein zusätzlicher
Playwright-Versuch scheiterte am lokalen Werkzeug mit „rimraf: callback
function required“. Keine Änderung von Modellparametern oder Standortdaten,
kein Dienstneustart. Mit `c03640a` committet; eine Bereitstellung ist noch
nicht belegt.

## Fachabgleich 0.3: Schattenkontext und Planungswerkzeug (31.12.2026)

Die Schattenkontextseite und die neue englische Fassung trennen die
historische Planungstabelle vom aktuellen PALM-Fallbau. Das lesende
Planungswerkzeug verwendet eine eigene Sonnenstandsnäherung mit
Zeitgleichung; der PALM-kompatible Antrieb lässt sie weg. Der alte
Gittervergleich ist als geometrisches Rechenbeispiel eingeordnet und
belegt keine Laufzeitzunahme. Die Angabe zur SPA-Abweichung nennt jetzt
den im ursprünglichen Prüfbericht belegten Tagesbezug.

Ein tatsächlicher Werkzeugfehler ist korrigiert: Ohne Sonnenstand oberhalb
der Mindesthöhe griff die Kommandozeile auf das fehlende Zeitfenster zu
und brach mit TypeError ab. Sie meldet jetzt den gültigen Leerfall und
beendet sich erfolgreich. Fünf neue Tests prüfen analytische Geometrie,
Mindesthöhe, historische Tabelle und den echten Kommandozeilenaufruf.
Die ausführbare Struktur der Funktionen sonne und reichweite stimmt mit
`a2f9ac6` überein; für alle drei Tabellentage ist die Kommandozeilenausgabe
vor und nach der Änderung exakt gleich. Es wurde kein PALM-Lauf gestartet.
Die gemeinsame Auswahl bestand mit 147 Tests; zusätzlich bestanden drei
Fensteroptikprüfungen. Die Material-, Paket- und Schattenblöcke sind mit
`b65dd07`, `2b9d003` und `65479cf` getrennt committet; eine Bereitstellung
ist noch nicht belegt. Der fachliche Gesamtabgleich für 0.3 ist weiterhin offen.

## Fachabgleich 0.3: Paketvertrag und Bodenprofile (31.12.2026)

Der Standortvertrag nennt jetzt die tatsächlich gelesenen Dateien:
Gebäude kommen aus den Rastern, Parameterbäume optional aus ihrem
GeoPackage. Eine nichtleere eigene Bodenschichtliste benötigt acht
Schichten; ohne Liste gelten die Vorgaben des wirksamen PALM-Basistyps.
Der verwendete Gebietsausschnitt ist rechteckig, ohne Angabe gilt das
ganze Raster. Der Fallbau kann einen vorhandenen Umgebungsring übernehmen;
dieser gehört zur berechneten Domain und wird aus der Kernauswertung
ausgeschlossen. Die früher entworfene freie Dynamikmaske wird nicht gelesen.
Die modellneutralen Zusatzrollen sind ausdrücklich als historischer
Entwurf eingeordnet. Das Kopfdaten-Schema hat nur eine präzisierte
Beschreibung erhalten; seine Validierungsregeln sind unverändert.

Vier neue Tests prüfen Minimalpaket, vollständigen Treiber-Rundlauf,
fehlende/leere und ungültige Schichtlisten sowie Karte und Fallgebiet
mit Umgebungsring. Mit bestehenden Treiber- und PALM-Baumprüfungen bestanden
auf Basis von `a2f9ac6` plus Arbeitsbaum 40 Tests. Schema und tatsächlich geschriebene
Kopfdaten sind zusätzlich mit jsonschema im Systempython geprüft;
dieses Prüfmodul fehlt in der Anwendungsvenv. Die Bodenklassenangaben
sind gegen PALM gelesen und die Retentionswerte nachgerechnet. Die
Beschreibung der Belagunterkante nennt jetzt die letzte vollständig
angegebene Schicht. Produktionscode und Rechenparameter bleiben unverändert.
Der Dateiabschluss umfasst die genannten Vertragsteile; übrige
Import-, Vegetations- und historische Aussagen bleiben separat erfasst.

## Fachabgleich 0.3: Materialtabellen und Quellenstatus (30.12.2026)

Das vollständige Definitionsverzeichnis der Materialdokumentation stimmt
mit allen 644 Datensätzen überein; Namen, Kategorien sowie Eigenschafts-
und Schichtzahlen sind abgeglichen. Die Kategorietabelle und die optischen
Werte aller 17 Katalogoberflächen stimmen ebenfalls. Die Quellentabelle
hatte allein für die Bibliografie eine veraltete Prüfsumme; diese ist aus
dem unverändert passenden Quellenbeleg der Datenbank berichtigt.
Vier neue Tests sichern diese Tabellen gegen die gespeicherte Datenbank ab.
Ein weiterer Test verfolgt beide Granitalbedos bis in die PALM-Eingabefelder
bei unverändertem Pflaster- und Unterbodentyp. Insgesamt bestanden auf Basis
von `a2f9ac6` plus diesen Änderungen 39 Materialprüfungen.

Die Projektleitung bestätigt die bereitgestellten und geprüften Fachquellen
als Grundlage des Abgleichs. Die Dokumentation trennt diesen Quellenstand
vom historischen Vermerk über die damalige Bestandsaufbereitung.
Ein fehlender Volltext im öffentlichen Arbeitsbereich ist kein neuer
Quellenmangel. Datenbankwerte, Quellenzuordnungen und Rechenparameter sind
unverändert. Die übrigen Methodenabschnitte der Materialdokumentation
werden gesondert abgeglichen; Tabellenkonsistenz ist keine Modellvalidierung.
Die Korrekturen sind mit `b65dd07` committet; eine Bereitstellung ist noch
nicht belegt.

## Fachabgleich 0.3: Fassaden- und Dachbegrünung (30.12.2026)

Die vollständige Begrünungsbeschreibung ist gegen die Maßnahmen, den
Fallbau, den PALM-Treiber und das unveränderte PALM-Original abgeglichen.
Die frühere Beschreibung einer automatischen Kürzung zu großer Grünanteile
ist berichtigt: Der reguläre Fallbau lehnt sie ab; nur der Diagnoseaufruf
liefert intern begrenzte Anteile zurück. Fassadengrün verwendet den
Begrünungstyp derselben Gebäudesäule, auch bei extensiver Dachzuordnung.
Der Hinweis auf gemeinsame hydraulische Standardwerte wird bei extensiven
Dächern zusammen mit intensiven Dächern oder Fassadengrün ausgegeben.

Die deutsche und neue englische Detailseite stimmen in allen Zahlen und
Codebezeichnern überein. Beide Anleitungen und der englische Wissenschaftseinstieg
sind an diesen Stellen abgeglichen. Der geprüfte lokale PALM-Quelltext hat
dieselbe Prüfsumme wie der Quellenbeleg in der Materialdatenbank. Auf Basis
von `04441ee` plus diesen Änderungen bestanden 14 gezielte Begrünungsprüfungen
(davon vier neu) und 51 Hilfe-/Sprachtests. Produktionscode, Rechenformeln,
Parameter und Standortpakete wurden in diesem Abgleich nicht geändert.

Die Arbeitsliste unter `out/dokumentationsaudit-2026-12-30/` hält den Umfang
und Rest je Datei fest. Die Detailseiten sind in voller Länge abgeglichen;
bei Anleitung, Wissenschaftseinstieg, Fallbau und Treiber umfasst der neue
Nachweis nur den beschriebenen Begrünungsweg. Der übrige fachliche
Gesamtabgleich für 0.3 läuft weiter. Die Textkorrekturen sind mit
`a2f9ac6` committet; eine Bereitstellung dieses späteren Stands ist noch nicht
dokumentiert.

## Ist-Flächen der PALM-Steinmühle: eingespielt und sichtgeprüft (30.12.2026)

Das Einspielwerkzeug `scripts/steinmuehle_ist_flaechen.py` setzt den Auftrag
zur markierten Ist-Karte um: Flächen 1/2 erhalten Sandoberflächen auf
zusammen 292 m² bei erhaltenem Lehm-Unterboden. Flächen 3/4/5 ergänzen
52/192/108 m² Gebäudegrundfläche; die Anschlusswerte ergeben 7/6/4 m Höhe
sowie die vorhandenen Wand- und Dachzuweisungen. Es werden keine neuen
Gebäudeparameter festgelegt. Die Herkunft nennt Karte und Auftrag der
Projektleitung, die Übernahme sichert ersetzte Dateien und führt das
Projektmanifest nach. Eine Wiederholung übernimmt die Korrektur nicht doppelt.

Auf Basis von `2f843a2` plus Einspielwerkzeug bestanden 15 gezielte Tests,
darunter sieben neue Tests zu Speichern und erneutem Laden, PALM-Feldern,
Unterboden, Rücknahme nach Schreibfehler und erneutem Zugriff durch denselben
Webspeicher. Zusätzlich wurde die vollständige Übernahme an einer Kopie
des vorhandenen Standortpakets geprüft: alle fünf Flächen nach dem Laden
und in den PALM-Eingabefeldern korrekt, Sand-Unterboden unverändert,
Gebäudeteile mit derselben Gebäude-ID und denselben Parametern wie der
Anschluss. Die Originaldateien sind durch Prüfsummen als unverändert belegt.

Die Projektleitung hat das Werkzeug aus `04441ee` am 30.12.2026 ausgeführt;
die Sicherung heißt `steinmuehle_ist_flaechen_20261230T212308.156669Z`.
Der anschließende Public-Neustart um 22:23 Uhr MEZ bestand die Git-Startprüfung.
Die Projektleitung bestätigt die korrigierte Darstellung in der Ist-Karte.
Ein neuer Fallbau oder PALM-Lauf war nicht Teil dieser Korrektur.
Aufruf und Test sind in [Werkzeuge](docs/werkzeuge.md#2-standortdaten) verlinkt.

## Fachabgleich: Rechenwirkung und Materialherkunft (30.12.2026)

Der bisherige Betriebs-Checkout `b58c707` und Public auf `51897ac` sind für
die geänderten Kernmodule und den Fallbau verglichen. Rechenwirksam sind
die 20-m-Untergrenze des Streckungsbeginns, die fallbezogene Korrektur der
2-m-Feuchtdiagnose und die freigegebene Ersatzschicht schmaler Parameterkronen.
Der HOSTRADA-Zuschnitt stellt zusätzlich die erste benötigte Vorlaufstunde
bereit. Die Bodenformeln und die Formeln des Wetterantriebs sind gegenüber
diesem Betriebsstand unverändert; dort wurden Kommentare präzisiert.
Die Teilsteuerung ist unverändert. Eine vor einer späteren Fortsetzung
ergänzte Feuchtdiagnose-Quellkopie betrifft deren neue Ausgaben, nicht einen
bereits laufenden PALM-Prozess.

Der Methodenabschnitt zum Boden-Handwert nennt jetzt in Deutsch und Englisch
die ersten 24 Stundenwerte des Anpassungsfensters. Die deutsche Seite der
PALM-Quelltextkorrekturen ist vollständig ins Deutsche übertragen und gegen
die englische Gegenfassung abgeglichen; Codebezeichner, Tabellenzahlen und
bisherige Sprungmarken bleiben erhalten. Die gezielte Prüfung auf `51897ac`
umfasste 67 Tests zu Gitter, Quelltextkorrekturen und Bodenstart: 64 bestanden,
drei wurden wegen fehlender Voraussetzungen übersprungen. Eine neue
PALM-Rechnung oder eine Änderung vorhandener Laufdaten erfolgte nicht.

Die Herkunftsanzeige ist mit `2f843a2` bereinigt. Die unbrauchbaren
Zuordnungslisten und die darauf beruhende Quellenrekonstruktion sind entfernt.
Gespeicherte Literaturherkünfte, eigene Materialkennungen und Zahlenwerte
bleiben erhalten. Die gezielte Prüfung umfasst acht neue Regressionstests;
zusammen mit Materialdatenbank, Bericht und Webspeicher bestanden 67 Tests.
Zusätzlich sind alle 54 Materialsätze der drei vorhandenen Standortpakete
vor und nach der Bereinigung in Deutsch und Englisch gleich. Ihre
Datei-Prüfsummen sind unverändert. Der Quellstand ist im bestätigten
Public-Neustart enthalten. Eine vollständige Browserprüfung der Herkunftsanzeige
ist dadurch nicht belegt.

## Aktuelle Einordnung für 0.3 (31.12.2026)

Abgeglichen mit dem Git-Verlauf bis `a707a19`; der anschließende Teilabgleich
der Fallvorbereitung und Eingabewerte steht im Arbeitsbaum. Die Projektleitung bestätigt
die bisherigen Browserprüfungen als positiv; ältere gegenteilige Statusangaben
unten dokumentieren den damaligen Nachweisstand. Die Projektleitung hat den
Public-Webserver am 30.12.2026 neu gestartet; die Git-Startprüfung war erfolgreich.
Die Ist-Karte der Steinmühle wurde anschließend bestätigt. Das belegt die
Bereitstellung des Quellstands und diese Sichtprüfung; weitere Browserabläufe
sind damit nicht pauschal abgenommen. Die Einzelprüfungen unten beziehen sich
auf ihre jeweils genannten Quellstände.

| Änderungssatz | Implementierung und Commit | Nachweis und offener Rest |
| --- | --- | --- |
| Frühere Befundbereinigung | Korrekturen in `6acb4ff` enthalten | Gezielte Tests unten dokumentiert; vollständige Installations- und Betriebsprüfung offen |
| Englische LES-Methode, Abschnitte 11–14 | Ergänzung in `c9af704` enthalten | Gegen aktuelle deutsche Vorlage abgeglichen; kein Abschluss des gesamten Dokumentationsbestands |
| Maskierte E-Mail-Zugangsanfrage | Ergänzung in `625d31c`, Empfängerwechsel in `6b1a9af` enthalten | Klickpfad und Sprachmodul geprüft; Quellstand im bestätigten Public-Neustart enthalten |
| Kontaktadresse für Webmailer | Anzeige und Kopierfunktion in `5d7b83d` enthalten | Klickpfade und Sprachmodul geprüft; Quellstand bereitgestellt, vollständige Browserabnahme offen |
| Rechenwirkung und PALM-Dokumentation | Abgleich und DE/EN-Korrekturen in `6f6dc1b` enthalten | Gezielt 64 Tests bestanden, drei übersprungen; kein fachlicher Gesamtabschluss |
| Materialherkunft | Bereinigung in `2f843a2` enthalten | 67 Herkunfts-/Material-/Berichts-/Speichertests und 25 Materialeditor-Tests bestanden; Quellstand bereitgestellt |
| Ist-Flächen PALM-Steinmühle | Werkzeug in `04441ee` enthalten; durch Projektleitung eingespielt | 15 gezielte Tests, Paketkopie und PALM-Feldbau geprüft; Ist-Karte im Betrieb bestätigt |
| Fachabgleich Begrünung | Korrekturen und englische Detailseite in `a2f9ac6` enthalten | 14 Begrünungs- und 51 Hilfe-/Sprachtests bestanden; spätere Bereitstellung noch nicht dokumentiert |
| Fachabgleich Materialtabellen | Korrekturen und Quellenklärung in `b65dd07` enthalten | 39 Materialprüfungen bestanden; Bereitstellung noch nicht belegt |
| Fachabgleich Standortvertrag | Präzisierungen in `2b9d003` enthalten | 40 Paket-/Treiber-/Baumprüfungen und separate Schema-Prüfung bestanden; Bereitstellung noch nicht belegt |
| Fachabgleich Schattenkontext | Dokumentation und Werkzeugkorrektur in `65479cf` enthalten | Fünf neue Schattenprüfungen bestanden; gemeinsame Auswahl damals 147 Tests; Bereitstellung noch nicht belegt |
| Basisfarben Materialkarte | Änderung in `c03640a` enthalten | Fünf JavaScript-Prüfungen mit aufgezeichnetem Canvas/DOM bestanden; vollständiger Browserablauf und Bereitstellung noch nicht belegt |
| Weitere Materialregeln | Abgleich und sieben neue Tests in `6f35573` enthalten | Gemeinsame Auswahl damals 171 Tests bestanden; Bereitstellung noch nicht belegt |
| Dateiabschluss Materialbericht | Abgleich in `de78d3f` enthalten | 202 Tests, Schema und Originaltabellenvergleich bestanden; Auslieferung nicht geprüft |
| Historischer Homogenisierungsbericht | Einordnung in `49b5105` enthalten | Dokumentation formal geprüft; übrige historische Zahlen nicht neu abgeglichen |
| Kontrastansicht Materialkarte | Ergänzung in `45e9fbc` enthalten | Acht JavaScript-Komponentenprüfungen, gemeinsame Auswahl damals 205 Tests; vollständiger Browsernachweis und Auslieferung nicht geprüft |
| Import- und Erfassungsregeln | Abgleich in `552ee06` enthalten | Vier neue Tests; gemeinsam mit Kronenvolumen 167 Tests bestanden; benannte Vertragsabschnitte geprüft, übriger Dateiabschluss und Auslieferung offen |
| Aufgelöste Kronenvolumen | Abgleich in `7ae2db7` enthalten | Vier neue Tests; alle zehn Kronenvolumentests und gemeinsame Auswahl von 167 Tests bestanden; bestehende Prüfregeln und Rechenwege unverändert, Auslieferung nicht geprüft |
| Kopfdaten, Kartenraster und OpenData-Abschluss | Abgleich in `7a115b8` enthalten | Vier neue Tests; 26 gezielte, 14 Export- und 28 Landesadaptertests bestanden; benannter Teilumfang geprüft, Gesamtabgleich offen |
| Geführte Installationsparameter | Ergänzung in `0113495` enthalten | Vier neue Tests; gemeinsame Auswahl damals 169 Tests bestanden; Neuinstallations-Webnachweis siehe aktuellen Abschnitt, Auslieferung nicht geprüft |
| Isolierter Neuinstallationsnachweis | Testhilfe und Textkorrektur in `0b9b4f9` enthalten | Alle fünf Tests bestanden, echte Threads und erhaltene Frist belegt; keine Systeminstallation oder Browserabnahme |
| GeoPackage-Vorlagen und Modellpaket | Präzisierungen in `33ebfdd` enthalten | Drei neue Tests, alle 22 OpenData-Tests und gemeinsame Auswahl von 199 Tests bestanden; Auslieferung nicht geprüft |
| Installationsleitfaden und Analyse | Abgleich und drei neue Tests in `d253f56` enthalten | 177 ausgewählte Tests und Compilervergleich am PALM-Original bestanden; reale System-/Betriebsabnahme bleibt offen |
| Grundlagen und weitere LES-Aussagen | SCIENCE DE/EN, Methodenabschnitte und Hilfetext in `b0bf3af` enthalten | Abschlussauswahl mit 461 bestandenen und drei übersprungenen Tests; übrige Methoden-/Bedienabschnitte offen |
| Puffer, Startwind und historische Versuche | Methoden- und Hilfekorrekturen sowie Original-Plugintest in `0121ee8` enthalten | 268 Tests bestanden, drei übersprungen; Fallformular-Komponentenprüfung bestanden; übriger Dateiabschluss und Auslieferung offen |
| Kurzanleitung, Stufen und Sichtbarkeit | Tests in `7fb2b58`, beschreibender Dateiabschluss der Kurzanleitung DE/EN und weitere Bedienkorrekturen in `955044c` | 125 Tests und zusätzliche Sprachprüfung bestanden, drei JavaScript-Komponentenprüfungen bestanden; übrige Anleitungsteile, Browserabnahme und Auslieferung offen |
| Einstieg, Hilfeknöpfe und Kartenbedienung | Baumnamentest in `16ca7bb`, beschreibender Abgleich der Anleitung 1–3 DE/EN und Stufentexte in `31b8c8f` | 126 Tests und drei JavaScript-Komponentenprogramme bestanden; Kartenzeiger separat geprüft; übrige Anleitungsteile und Browser-/Betriebsabnahme offen |
| Szenarien, Kopien und höchste Stufe | Kopiernachweis in `6ac8c8f`, beschreibender Abgleich der Anleitung 5 DE/EN und Ist-Hinweis in `b07a11d` | 116 Tests sowie Profil-/Formular-Komponentenprüfung bestanden; übrige Anleitungsteile und Browser-/Betriebsabnahme offen |
| Vegetationsdarstellungen und Baumangaben | Tests/Kommentar in `683d303`, Teilabgleich der Anleitung 6 DE/EN und Feld-/Themenhilfe in `06a536a` | 122 ausgewählte Tests und Profil-Komponentenprogramm bestanden; übriger Abschnitt 6, übrige Anleitung und Browser-/Betriebsabnahme offen |
| Kopfzeile, Bedienelemente und Gebäudehilfe | Gebäude-/Wassertests in `e2c876f`, Formular-Sprachwahl, Kopfzeile, Grundstile und Gebäudehilfe in `c2087f9` | 147 Tests und fünf JavaScript-Komponentenprogramme bestanden; Browser und zusätzliches Ergebnisprogramm mit EPERM blockiert; übriger Abschnitt 6 und Auslieferung offen |
| Materialhinweise und kurze Pufferkarten | Text-/Pufferänderungen in `f29549b`; zusätzliche Tests, Anleitung und damalige Statusnachführung in `612b343` | Damals 55 Tests und drei JavaScript-Komponentenprogramme bestanden; auf `612b343` erneut 57 Tests und dieselben drei Programme bestanden; bisherige Browserbedienung von der Projektleitung positiv bestätigt |
| Kartierung, Planvorlagen und Schatten | Beschreibender Abgleich DE/EN, Sonnenstunden-Erklärtext und zusätzliche Testzusicherungen in `01289de` | 94 ausgewählte Python-Tests und drei JavaScript-Komponentenprogramme bestanden; gespeicherte Kartierung erneut geladen, Planumprojektion und Sonnenstundensumme geprüft; kein neuer Browser-/QGIS-/Live-Luftbildnachweis, übrige Anleitung und Bereitstellung offen |
| Allgemeine Standortdarstellung und Bodenprofile | Teilabgleich Anleitung 4 DE/EN, präzisierte Bodenlegende und zusätzliche Tests in `04c553b` | 109 Python-Tests und drei JavaScript-Komponentenprogramme bestanden; Paket-/Szenariorundlauf bis PALM-Felder und Bodentypmarkierung geprüft; übrige Unterabschnitte von 4, Wetterkapitel und spätere Anleitungsteile bleiben offen, Bereitstellung nicht nachgewiesen |
| Wetterhilfe, Zeitreihenvorschau und Zuordnungsweg | Anleitung 7 DE/EN, Vorschau-/Feldtexte, Stationslage und freigegebene Funktionskorrektur in `a707a19` | 141 Python-Tests und drei JavaScript-Komponentenprogramme bestanden; Zuordnung über API, Neuladen, Rezept und Fallbau einer standortfremden eigenen Reihe geprüft; Browserprobe an Playwright-Fehler gescheitert, Bereitstellung im Dienst nicht nachgewiesen |
| Fallvorbereitung, Standardfälle und Eingabewerte | Teilabgleich Anleitung 8 DE/EN, präzisierte Standardfall-/Lösertexte und zusätzlicher API-Rundlauf auf Basis von `a707a19` im Arbeitsbaum | 92 Python-Tests und Fallformular-Komponentenprogramm bestanden; unveränderte Rezeptdatei und getrennte PALM-Eingabeübersicht nach Bau und Neuladen geprüft; übriger Abschnitt 8, spätere Kapitel und Bereitstellung offen |
| Fachabgleich Fortsetzung und Ausgabezyklen | Dokumentation und Leserkommentar in `15c9f9b` korrigiert | 22 damalige Tests und synthetische Ausgabeprobe bestanden; damaliger Restfall T-FORT-01 siehe Korrektur unten |
| Korrektur T-FORT-01 | Zyklusleser und Sonnenbezug in `a6765e3` korrigiert | Acht neue Regressionstests bestanden; HTTP-Tests mit dokumentierter Testbedingung bestanden; Quellstand im bestätigten Public-Neustart enthalten; vollständige Browserabnahme des Lesers offen |

Der Lesefehler **T-FORT-01** ist in `a6765e3` korrigiert und mit
synthetischen Ausgabezyklen geprüft; Umfang und Grenzen stehen unten.
Die Projektleitung bestätigt den funktionierenden Betrieb der Mehrteilläufe
einschließlich Restart. Bereits dokumentiert ist auch eine erfolgreich
abgeschlossene Fortsetzung am 11.12.2026
([Laufnachweis](docs/palm/liebig-ausgabe-abnahme-2026-12-11.md#tatsächlich-vorhandene-ergebnisse)).
Die Leserkorrektur ändert die Teilsteuerung nicht und erfordert keinen neuen
PALM-Lauf als Voraussetzung. Die gesonderte Prüfung interner Mittelungszustände
und eines Absturzes mitten im Teil wurde in diesem Fachabgleich nicht durchgeführt;
das ist kein nachgewiesener Betriebsfehler. Die vollständige Browserprüfung
bleibt ein eigener Nachweis. Die vier ASGI-Zeitlimits sind unten als bekannte
Grenze dieser Testumgebung eingeordnet.

Der fachliche Gesamtabgleich für 0.3 läuft weiter. Die Arbeitsliste führt
Prüfbereich und offenen Rest je Datei; unbekannter Rest ist kein Abschluss.
Vorgezogen sind auf Auftrag der Projektleitung Installation und übrige
Fachdokumentation; der verbleibende OpenData-Abgleich ist zurückgestellt.
Die früher genannte Zahl von 234 Dateien mit Teilnachweisen bezeichnet keine
Zahl vollständig geprüfter Dateien. Ältere datierte Abschnitte dieser Datei
beschreiben ihren damaligen Stand; die vorliegende Übersicht ordnet die
zuletzt bearbeiteten Änderungssätze ein.

## Korrektur T-FORT-01: Ausgabezyklen (30.12.2026)

Der Ergebnisleser setzt native, klassische und gemischte NetCDF-Zyklen
zusammen. Ungeschriebene Zeitslots werden nach der Regel des Zuschnitts
ausgelassen. Bereits zugeschnittene und volle Gitter werden über die
gespeicherten Koordinaten auf das Gitter der angeforderten Datei bezogen;
fehlende Zellen bleiben maskiert. Beim Sonnenanteil werden gesicherte
Freiflächenbezüge zugeschnittener Teile mit direkt gelesenen Bezügen der
unveränderten Teile verbunden. Ausgabedateien, PALM-Rechnung, Endstatus
und Nachbearbeitung bleiben unverändert.

Acht neue Regressionstests auf Basis von `15c9f9b` plus Leserkorrektur
bestanden am 30.12.2026. Sie reproduzierten den ursprünglichen Formatfehler
zunächst mit echten synthetischen NetCDF-Dateien. Die Korrektur ist für
Karten, Zeitgrenzen, 3D-Schnitte einschließlich versetztem Windgitter und
abgeschnittenen Höhen sowie einen gespeicherten und erneut eingelesenen
Laufbericht mit Momentan- und Mittelwerten geprüft. Der teilweise
abgeschlossene Zuschnitt wird durch einen gezielt ausgelösten Schreibfehler
hergestellt. Prüfsummen belegen unveränderte Eingabedateien beim Lesen.
Das [Prüfrezept](docs/werkzeuge.md#9-ausgabezyklen-nach-fehlgeschlagener-formatwandlung-prüfen)
führt die neuen und bestehenden Komponenten- und HTTP-Prüfungen zusammen.
Die erste Prüfung ohne die dokumentierte Threadpool-Testoption umfasste 108 Tests:
104 bestanden, vier HTTP-Tests aus `test_schnitte.SchnittAPI` endeten
am ASGI-Zeitlimit. Die unveränderte Thread-Sperre ist mitgeprüft.
Dieselben vier Zeitlimits treten in einer getrennten Gegenprobe auch mit
dem unveränderten Ergebnisleser aus `15c9f9b` auf.
Die frühere Dokumentation hatte dieselbe Grenze des lokalen AnyIO-Threadpools
bereits eingeordnet
([Testbedingung vom 11.12.](docs/palm/liebig-ausgabe-abnahme-2026-12-11.md#tatsächlich-ausgeführte-prüfungen)).
Am 30.12.2026 bestanden die vier betroffenen Tests erneut mit der vorhandenen
Option `KC_TEST_OHNE_THREADS=1`. Sie führt die Endpunkte ausschließlich im
Testprozess synchron aus. Auch die gesamte Auswahl von 108 Tests bestand
anschließend auf `353087f` mit dieser Testoption. Die Anfragen laufen innerhalb des Testprozesses;
eine externe API oder Internetverbindung ist dafür nicht beteiligt.
Die Zeitgrenze von fünf Sekunden stammt aus der ASGI-Testhilfe. Aus diesen
Zeitlimits ist kein Fehler des laufenden Webservers nachgewiesen. Eine
vollständige Browserabnahme wird durch die Ersatz-Ausführung nicht belegt.

Die Programmkorrektur ist mit `a6765e3` committet und im bestätigten
Public-Neustart enthalten. Die vollständige Browserabnahme des Lesers bleibt offen.
Die Leserkorrektur wurde mit synthetischen Ausgaben geprüft; eine zusätzliche
PALM-Rechnung war dafür nicht erforderlich. Die Ursache einer fehlgeschlagenen Nachbearbeitung wird
durch den robusteren Leser nicht behoben.

## Fachabgleich 0.3: Fortsetzung und Ausgabezyklen (30.12.2026)

Start, Sichern und Weiterrechnen sind vom Webaufruf bis zur Teilsteuerung
und Ausgabeübernahme am Quellstand `c9af704` verfolgt. 22 gezielte Tests
bestanden; eine zusätzliche synthetische Gegenprobe prüft leere Anfangs-
und zwei beschriebene Folgezyklen bis zum Kartenleser mit vorgegebenen
linearen Feldern. Die Laufverwaltung in Deutsch und Englisch erläutert
jetzt die Formatvoraussetzung und den begrenzten Nachweis des historischen
Restart-Kurztests. Der fehlende englische Absatz zur Endzeitgrenze ist ergänzt.
Die Dokumentationskorrekturen sind mit `15c9f9b` committet.

Damals festgestellter Programmfehler **T-FORT-01**: Nach fehlgeschlagener
Formatwandlung konnte eine erfolgreiche PALM-Rechnung als fertig markiert
sein, obwohl mehrere native NetCDF4-Zyklen nicht gemeinsam lesbar waren.
Ein tatsächlich betroffener Lauf wurde nicht nachgewiesen. Dieser erste
Fachabgleich korrigierte nur die Dokumentation und den falschen Format-Docstring.
Die anschließende Programmkorrektur und ihre Nachweise stehen oben.
Interne Mittelungszustände wurden in diesem Abgleich nicht gesondert geprüft;
der funktionierende Restart-Betrieb ist oben eingeordnet. Die vollständige
Browserabnahme bleibt offen. Der Restumfang wird
in der Arbeitsliste je Datei ausdrücklich nachgeführt.

## Zugangsanfrage auf der Anmeldeseite (30.12.2026)

Für Webmailer ist mit `5d7b83d` zusätzlich „Webmailer: Adresse anzeigen“
ergänzt. Die Adresse wird erst beim Öffnen angezeigt, der Betreff steht
daneben. Ein Kopierknopf übernimmt die Adresse; bei fehlender oder
verweigerter Zwischenablage wird sie zum manuellen Kopieren markiert.
Der Node-Test prüft diese Wege und den unveränderten Mailprogramm-Aufruf.
Die Ergänzung ist im bestätigten Public-Neustart enthalten; eine vollständige
Browserabnahme dieser Bedienwege ist noch nicht dokumentiert.

Die Anmeldeseite bietet eine E-Mail-Anfrage mit dem vorgegebenen Betreff.
Der Empfänger wird erst beim Klick zusammengesetzt und an das Mailprogramm
übergeben. Die Adresse steht nicht im Klartext der Seite und nicht als
fertiger Mail-Link im HTML. Ein Bot mit JavaScript-Ausführung kann sie
weiterhin ermitteln. Die Zugangsdaten vergibt die Projektleitung.
Der Klickpfad und die Sprachwahl sind im Node-Test geprüft; 41 Tests des
Sprachmoduls bestanden auf Basis von `c9af704` plus Arbeitsbaum.
Die Änderung ist mit `625d31c` committet und im bestätigten Public-Neustart enthalten.
Der anschließend beauftragte Wechsel auf die neue Kontaktadresse ist mit
`6b1a9af` committet; der Node-Test prüft den neuen Empfänger und den
unveränderten Betreff. Die Maskierung bleibt erhalten.

## Englische LES-Methode, Abschnitte 11–14 (30.12.2026)

Die ausstehenden Abschnitte der [englischen LES-Methode](docs/palm/methode-les-tagesgang.en.md#11-open-points)
sind aus der aktuellen deutschen Fassung ergänzt: offene Punkte und datierte
Vergleichsläufe, Stand der Quellenprüfung, Vorgaben nach S0 und Literaturstand
zu Vorlauf, LES-Beginn und Einschwingen. Zahlen, Formeln, Quellverweise und
Aussagegrenzen wurden gegen die deutsche Vorlage abgeglichen. Die deutsche
Quelle und die vorhandenen englischen Abschnitte 1–10 bleiben unverändert.
Der Übersetzungsnachtrag ist mit `c9af704` getrennt vom vorherigen
Bereinigungsstand committet.

## Nachprüfung des Einzelabgleichs am 30.12.2026

In `6acb4ff` enthalten: HOSTRADA-Zuschnitt mit Vorlauf für Mitternacht im Sommer,
Parameterbäume mit schmaler Krone, Sonnenstunden und QGIS-Bandbezug,
Laufbericht bei lückenhafter Maskenausgabe, UTCI und Messvergleich.
Ergänzt sind die Kennzeichnung des Bodenfeuchte-Referenzprofils, der
Fehlerstatus bei fehlenden Rohpaketdateien und die vollständige TAR-Prüfsumme
im Download-Dialog. Die gezielte Prüfung auf Basis von `386a859` plus
Arbeitsbaum bestand am 30.12.2026 mit 254 Testausführungen, einschließlich
Speicherung und erneutem Einlesen einer Messreihe mit Mittel- und
Momentanwert am selben Termin. Das wiederverwendbare
[Prüfrezept](docs/werkzeuge.md#8-gezielte-prüfung-der-befundbereinigung)
nennt den Umfang. Literaturabgleich, Dokumentationsprüfung und Hilfebau
sind ausgeführt. Eine Installations- oder Betriebsabnahme ist das nicht.

Von 19 zusätzlich ausgeführten Oberflächentestdateien bestanden 18;
`test_ergebnis_ui.js` scheitert in der Sandbox beim synchronen Start
eines Python-Unterprozesses mit `EPERM`. Der bei den Python-Tests
auftretende `TypeError` ist dem externen `palm_csd`-Logformatter zugeordnet:
Er formatiert Rasterio-Argumente zweimal. Die gezielten Tests enden
trotz dieser Fremdlogger-Meldungen mit `OK`; der Fremdcode bleibt unverändert.
Getrennt bestanden außerdem 139 Tests der Datenwerkzeuge (einer davon
übersprungen) und 102 Fallbau- und Strahlungstests. Das Gesamtskript
`install/pruefen.sh` wurde mit isolierten Datenpfaden ausgeführt: Der
Kern-Testblock bestand, der Web-Testblock wurde ohne Abschluss abgebrochen.
Eine vollständige grüne Web-Gesamtprüfung liegt deshalb nicht vor.
Bei der getrennten Installationsprüfung trat außerdem im
Neuinstallationsablauf ein ASGI-Zeitlimit auf (`test_neuinstallation.py`,
`test_neuinstallation_startet_und_erstes_projekt_mit_mitglied`).
Der damalige Neuinstallationsbefund ist im aktuellen Testnachweis oben
eingegrenzt und der isolierte Nutzerablauf inzwischen bestanden; Anmeldung
und Middleware wurden dafür nicht geändert. Die abweichende README-Systemtabelle ist
angeglichen, ihr eigener Testblock besteht.
Die Änderungen sind mit `6acb4ff` committet und im bestätigten Public-Neustart enthalten.
Die oben genannte vollständige Installations- und Webprüfung bleibt offen.

Für Nr. 15 ergibt die Prüfung der KlimaCheck-Treiber keine doppelt
angerechnete Dachhöhe. Die externe Höhenwahl in PALM-meteo und die
Strahlungsbilanz in der Dämmerung bleiben ohne Laufnachweis.

## Fachabgleich der öffentlichen Dokumentation am 30.12.2026

Für die Entwicklung von 0.3 wurden auf Basis von `993c4cf` Formeln, Wetterübergabe, Unterrichtsrechte
und Teile der Betriebs- und Reproduktionsdokumentation weiter abgeglichen.
Der Einzelabgleich des gesamten Bestands läuft. Die Methoden-PDFs zu 0.1.0
entsprechen den im Manifest verzeichneten Dateien. Die öffentlichen
Markdown-Quellen enthalten seit `d229d75` umgestellte Commit-Kennungen.
Für einen Bau aus diesen Quellen muss der gemeinsame Quellstand der beiden
Berichtsfassungen nachgeführt werden. [Berichtsbau](docs/methodenbericht/README.md#berichtsfassungen-und-pdf-bau)

## Stand der Veröffentlichung am 29.12.2026

0.1.0 und 0.2.0 sind auf Zenodo veröffentlicht und laut Rückmeldung bereinigt.
Main in OGERHub/KlimaCheckPalm trägt die weitere Entwicklung. Die frühere
private Historie ist Archiv. Die nächste Version ist 0.3 (bestätigt am 30.12.2026).
[Changelog](CHANGELOG.md) · [Release-Notiz 0.2.0](docs/release-0.2.0.md)

Für den Ausgangsstand d229d75 der öffentlichen History sind 846 bestandene
Tests, die Filterprüfung und die Prüfung des vollständigen Bundles belegt.
Die datierten Abschnitte unten beschreiben ihre jeweiligen Stände.

Der aktuelle fachliche Einstieg führt über [SCIENCE](SCIENCE.md), die
[Wetteranbindung](docs/meteo-schnittstelle.md), die [PALM-Korrekturen](docs/palm/palm-source-corrections.md)
und die [Unterrichtsprofile](docs/web/de/unterrichtsprofile.md).

## Stand 28.12.2026, neuer Rechner (Debian 13, Open MPI 5.0.7)

**Erledigt:**
- MPI-Start (`laufzeit.mpi_ohne_netz`, jeweils nur ohne gesetzten Wert): `HWLOC_LIBXML=0` (sonst SIGFPE in
  `MPI_INIT`), `PMIX_MCA_ptl_tcp_if_include=lo` (PMIx sonst über die Netzwerkkarte),
  `PRTE_MCA_hwloc_default_binding_policy=none` (sonst jeder Lauf auf den ersten Kernen).
- Mehrere Läufe zusammen dürfen alle physischen Kerne nutzen (`ressourcen.summenbudget`).
- Kernzahl nach Gebietsgröße: `palm_prozesse` in `<fall>_fall.json`, `PUNKTE_JE_PROZESS` = 4000
  (`laufzeit.kerne_fuer_gebiet`, `batch.prozesse_fuer_fall`).
- `%restart_data_path` im Fallordner (`KC_JOBS`, `install/konfiguration.py`); auf diesem Rechner von creu von Hand
  berichtigt.
- Fallformular: „Als Kopie bearbeiten“ und „Unverändert wiederholen“, Bodenquelle folgt dem Wetter, abgebrochener
  Bau räumt seine Reste, Startknopf mit Grund, Spaltenbreiten.
- Fortsetzungsteile ohne Sichtfaktordatei: jeder LES-Teil berechnet die Sichtfaktoren selbst
  (`palmteile.aktivierung`), weil `svfin` in Fortsetzungsteilen mit `RAD0058` abbrach
  (`kc_palm_liebig_ist_ist_v0_2_0_5`, Teil 1).
- Stufenwahl im Kopf und zwei Felder beim Hochladen von Messreihen mit nur einem i-Knopf.
- Vergleiche, Zeit und Ort (Prüfbefunde Teil 1, A1 bis A10): Vergleichsbericht paart nach Ortszeit statt
  Listenposition, eine Toleranz für Karte, Tagesgang, Schnitte, Export und Oberfläche; Zeitregler wählt je Größe die
  Ausgabe zur Uhrzeit; Hinweis bei verschiedenen gerechneten Tagen; QGIS-Export nur mit gespeichertem Raumbezug (auch
  verfeinertes Gitter) und festem Versatz des Laufs; Messpunkte in Weltkoordinaten; Windrichtungsmittel ohne Richtung,
  wenn sich die Vektoren aufheben; Steckbrief mit geografischer Windrichtung und aufgelösten Katalogkennungen;
  Laufbericht nennt die Methode nach derselben Maskenregel wie die Karte. Nachbesserung N1 bis N7: gegenseitig
  nächste Ausgaben als Paar, dieselbe Paarung im Export, 60 s im selben Lauf, Flächen mit Außenkanten, gedrehte
  Fläche außerhalb des Laufs, aufgehobene Winde nicht als Windstille, „UTC+x“ im Export-Begleittext.
- Prüfbefunde Teil 2 (B1 bis B7, B10, B20): Laub über Dächern an der richtigen Höhe, Kronenformen 2 bis 6 an der
  gerechneten Höhe, überlappende PALM-Bäume als Maximum, Gelände bei `kronen_lad.tif` genau einmal, extensives
  Gründach mit extensivem Boden, geänderte Hecken mit LAD nach Pocock, Heckenhöhe mit gleichem Blattflächenindex,
  Startfeuchte höchstens Sättigung, Prüfung der Fensteroptik. **Neue Läufe sind mit Läufen vor dieser Korrektur
  (28.12.2026) nicht vergleichbar**, wenn sie Laub über Dächern, PALM-Bäume der Formen 2 bis 6, überlappende
  PALM-Bäume, `kronen_lad.tif` mit Gelände, extensive Gründächer, geänderte oder eigene Hecken oder eine Startfeuchte
  über der Sättigung enthalten. Gespeicherte Fälle und Berichte bleiben unverändert.

- Nachbesserung (creu 29.12.2026): Stammzelle bei angenommenem Belag im Paketexport geöffnet (A3 ergänzt), damit
  Open-Data-Importe mit Bäumen auf basis_default wieder Projekte anlegen (seit 62ebade scheiterten sie; die vier
  Tests in test_standortpaket wieder grün); B18-Titel je gewählter Zeit über maske_zeitindex; SCIENCE UTCI-Höhe.
- Erfassung abschließen und Prüfbefunde Teil 3 (creu 28.12.2026): C1 bis C4 und B8 bis B19, B21, B23 (B22 entfällt).
  Paketskripte mit gemeinsamem Ersetzen (`scripts/paket_ersetzen.py`), Merkmal für das Parkplatzpflaster
  (`scripts/stammzelle_merkmal_setzen.py`, Plan 1 → 0 Verstöße, Treiberfelder von Ist und beiden Plänen gleich),
  Kronenfläche nur aus Baumkronen, Hinweis bei nicht berechneten Kronen; Importe (Innenhöfe, BuildingParts, OSM-Wege)
  nur für neue Importe; Feuchte, Windbenennung, Höhe, Bodenfeuchte und PALM-BIO-Kennzeichnung in Karte, Bericht und
  Export. Neue Ergebnistitel nennen bei dz ≠ 1 m eine andere Höhe als „1,5 m“; die Werte selbst sind unverändert
  außer UTCI-Zellen mit relativer Feuchte über 100 % (vorher leer, jetzt wie PALM mit 100 %).

- Saubere Erfassung (creu 28.12.2026, A1 bis A11): gemeinsame Prüfung im Kern für alle Speicherwege, Dachbäume,
  beschnittene Kronen in der Karte, Fallbau mit Einschränkung statt Abbruch; Treiberfelder aller Projekte (Ist und
  Szenarien) vor und nach der Änderung gleich. Lesende Liste aller Verstöße: `scripts/erfassung_pruefen.py`.

**Offen:**
- Saubere Erfassung, Teil B: `scripts/stammzellen_oeffnen.py` für palm_steinmuehle_ist (3 Bäume auf Asphalt,
  Boden 105 „offener Lehm“) und `scripts/stammzelle_merkmal_setzen.py` für palm_liebig_v2 (Material 111) führt creu
  auf hal2 aus; palm_liebig_ist bleibt ohne Merkmal; liebig, palm_liebig_ist und
  steinmuehle bleiben unbereinigt; Szenarien in humf, opendata_steinmuehle, liebig (kliebig_sz1) und steinmuehle
  (baum_alein) mit Bäumen auf dichtem Belag nur aufgeführt. A6 für gespeicherte Belagsmaßnahmen: offene Frage.
- Eine LES über mehrere Teile und eine LES mit Netzausfall sind auf diesem Rechner noch nicht nachgewiesen; Debian 13
  bleibt bis dahin „in Prüfung“.
- Messung zu `PUNKTE_JE_PROZESS` (Startwert aus einer Nachrechnung, nicht gemessen).
- Der Rauchtest rechnet noch keine LES.
- Rolle rechner: `palmteile.sicherungen` sucht in `KC_JOBS/<fall>`, die Sicherung liegt dort weiter unter
  `fast_io` (palmrun bindet einzelne Eingabedateien mit `ln` ohne Kopierersatz ein).
- „Weiter überspringt Wetter“ im Fallformular ließ sich nicht nachstellen.

## Stand 14.12.2026 (Übergabe, Funktionsstopp für Release 0.2.0)

**Erledigt:** Betriebsumstellung 8008 auf den Nachfolger von `053d858`; Watchdogs neu; Liebig-Neuaufbau;
Nutzerverwaltung Rollen (Schritt 2) und Mitgliedschaft (3a/3b) in 0.2 (Instanz 8011, Zugangskopie im Modell 3,
Browser-Abnahme 3b bestanden).

**Offen:**
- Betrieb 8008 hat noch die Zugangsdatei im Modell 2 und die alte Profildatei. Vor jedem Merge nach `main` braucht
  er ein Wartungsfenster mit Rollen-Zusammenlegung (`scripts/rollen_zusammenlegen.py`) und
  Mitgliedschaftsumstellung (`scripts/mitgliedschaft_umstellen.py`); das Runbook ist noch zu schreiben. Ohne
  Umstellung bricht der Start mit diesem Stand ab (Zugangsmodell 3).
- PALM ohne Netz (creu 27.12.2026): Laufskript, Probe, Rauchtest und Ausgabetest setzen
  `OMPI_MCA_oob_tcp_if_include=lo`, wenn kein Wert gesetzt ist (`laufzeit.MPI_OHNE_NETZ`). Die laufende LES
  `kc_palm_liebig_ist_ist_v0_2_0_4` hat noch ihr altes Laufskript; die Einstellung gilt für sie erst beim
  Weiterrechnen. Entschieden (creu 27.12.2026): Von den Mess- und Testskripten bekommt nur
  `validation/palm/les_tag/ausgabe_retten.sh` die Einstellung (über `laufzeit.py mpi-ohne-netz`); die übrigen
  bleiben unverändert. Protokoll und Anzeige der Laufbefehle (`batch.lauf_befehle`) bleiben ohne die Zeile.
- Compileroptionen (creu 26.12.2026): Neue Installationen bauen PALM mit den Optionen des Arbeitsrechners ohne
  `-Werror` (`install/konfiguration.py`, `PALM_COMPILEROPTIONEN`), dazu `-D__netcdf4 -D__netcdf4_parallel` in
  `%cpp_options` und ohne `-Ofast` in den Linkerzeilen (Nachtrag 26.12.); noch an keiner echten Neuinstallation
  übersetzt.
- Unterstützte Systeme (creu 26.12.2026): Debian 13 und Ubuntu 24.04 LTS stehen in `install/systeme.txt` beide auf
  „in Prüfung“. Debian 13: creu installiert als Nächstes. Ubuntu 24.04: kein Beleg für einen vollständigen Durchlauf
  mit `pruefen.sh --installation` und `rauchtest.sh` gefunden (siehe Bericht); creu entscheidet. Nach einem
  vollständigen Durchlauf Stand und Datum in `install/systeme.txt` und in den beiden Tabellen setzen.
- Nutzerverwaltung Schritte 4–6 im neuen Jahr (Auftrag (internes Archiv)).
- Cloudflare Access für `/admin`.
- Drop-in `60-klimacheck-main.conf` entfernen.
- Der Funktionsstopp gehörte zur Release-Vorbereitung. 0.2.0 ist seit dem 14.12.2026 veröffentlicht.
- Ensemble-Werkzeug (Projektleiter 21.12.2026, Entscheidungen (4) und (10) in DECISIONS.md): schlanke Rezeptserie
  aus einem eingefrorenen LES-Rezept, je Zufallsfolge (`ensemble`, PALM `ensemble_member_nr`) ein neues Fallrezept
  über `rezept_kopieren`; jedes wird einzeln geprüft, gebaut und gestartet. In Woche 4 des Umbaus, falls Puffer
  bleibt, sonst nach dem Schuleinsatz. Bis dahin von Hand über „Rezept im Assistenten bearbeiten“ →
  Streuungsvariante ändern → „Als neues Rezept speichern“. Streuungsansicht: eigene, spätere Entscheidung.
  Literatur zur Ensemblegröße: `keskinen2025`.
- Eigene Patches (creu 25.12.2026). PALM: die fünf Korrekturen werden nicht an die Entwickler gemeldet, sondern im
  Repo offen dokumentiert: [PALM source corrections](docs/palm/palm-source-corrections.md) mit Patch
  `install/patches/palm_25.10.1_klimacheck.patch` (DECISIONS 25.12.2026). Offen bleiben d) PALM-meteo stündlicher
  Antrieb und Gitterstreckung, e) PALM-meteo Kronenhöhe: GitHub PALM-tools/palmmeteo (bisheriger Issue-Entwurf in
  `_palm_runs/patches`, nicht eingereicht); vorher prüfen, ob die aktuelle Version den Patch noch braucht. Belege
  aufheben: `kc_palm_liebig_ist_ist_v0_2_0_1` (INPUT, MONITORING, `palmrun.log`, 3D-Ausgaben der Teile 6 bis 8) und
  `kc_palm_liebig_ist_ist_v0_2_0_3` (INPUT, OUTPUT, MONITORING, USER_CODE; Jobordner unverändert lassen).
- Erledigt 29.12.2026 (Prüfbericht C1): `klimacheck_web.palmteile` ohne `--fortsetzen` löscht eine vorhandene
  Sicherung nur noch mit `--sicherung-verwerfen`; eingespielt auf 8008 und ADA erst, wenn dort keine LES rechnet.
- Wenn keine LES rechnet (creu 25.12.2026, zurückgestellt): mehrere Logzeilen je korrigierter Datei
  zusammenfassen. Die Laufzeitschätzung im Batch bleibt, der Serverteil des Batch entfällt ohnehin.
- Vorhandene Dateien in `USER_CODE` ohne Nachweis prüft `palm_quelltext.nachtragen` seit Prüfbericht C7 (25.12.2026):
  passen sie zu allen Korrekturen, kommt der Nachweis dazu; sonst Meldung `msg.palm_source.user_code_mismatch`, nichts
  wird überschrieben. Ältere LES ohne die Randkorrekturen bleiben so beim Weiterrechnen stehen (gelesen 25.12.2026):
  `kc_palm_liebig_ist_ist_v0_2_0_1`, `_v0_2_0_3`, `kc_test_lesschnell_t1` bis `t3`, `kc_test_rz_r1` bis `r7`.
  Solche Fälle neu anlegen; `kc_palm_liebig_ist_ist_v0_2_0_3` bleibt Beleg und wird nicht fortgesetzt.
- Erledigt 29.12.2026: Webserver und Warteschlange mit altem Programmstand werden erkannt und Admins gemeldet
  (`programmstand.py`, [Laufverwaltung](docs/laufverwaltung.md)); am 25.12.2026 war daran
  `kc_palm_liebig_ist_ist_v0_2_0_3` beim ersten Start abgebrochen. Eingespielt wird mit Phase B.

## Umbau Wind, Richtung, Puffer, Import (geplant, vor Woche 1b)

Entscheidungen W1–W7 vom 21.12. in [DECISIONS.md](DECISIONS.md). Kommt vor Woche 1b des Umbaus
Simulationssteuerung (W7). Bestandsaufnahme 21.12. (nur gelesen); Größen sind Schätzungen.

| Stufe | Inhalt | Stellen | Größe (Schätzung) |
| --- | --- | --- | --- |
| S0 | Initialisierung: S0-1 bis S0-9 umgesetzt (Teil 1 mit Nachbesserungen 1–3c, Teil 2 Boden S0-5 und Wind im Oberflächenmodus S0-6, S0-2 und S0-3 nachgezogen in Block A 23.12.2026); offen nur S0-10 (Einschwingzeit, Teil 3) | DECISIONS S0-1 bis S0-10 | – |
| S1 | **Erledigt 23.12.2026 (creu):** Mindestwind aus der Reihe lösen: Reihen nur mit gemessenem Wind, Mindestwind je Fall und Rechenart (LES 0, Oberfläche 0,5, RANS 2); vier TRY-Gesamtreihen neu erzeugt (Datenauftrag 23.12.2026), Auszüge nach `archiv/reihen-0.1`; Meldung für entfallene Reihen (W6). Ergänzt 23.12.2026 (creu, Nachträge 1 und 2): Direktaufruf `fall_bauen.py --antrieb-reihe` wie die Oberfläche, Mindestwind einmal beim Anlegen des Rezepts in der Reihenkopie (`--wind-min`), Laufmappe findet archivierte Quellreihen; LES rechnet immer mit dem gemessenen Wind (Mindestwind nur Oberfläche 0,5 und RANS 2 m/s; Rezeptkopie auf LES mit angehobenem Wind abgelehnt; DECISIONS W1, F1–F3). Stellen vom 21.12. (heute verschoben): | `reihe_bauen.py:248`, `station_antrieb.py:105`, `antrieb.py:148–182`, `speicher.py:1292–1306`, `fallrezept.py:140–141`, `fallformular.js:14`, `index.html:437–438`, `:2008`, `:2020–2021`, `:2167`, `ergebnisse.py:184–203`, `komfort.py:41` | mittel |
| S2 | **Erledigt (Block B1 23.12.2026, Grundsatz 24.12.2026, creu):** Stündliche Richtung bei LES mit Messreihe (W2), Lücken interpoliert; Grundsatz „kein Wind über 0 ohne Richtung“ mit Prüfung im Kern vor dem Bau (`antrieb.richtung_grundsatz_pruefen`), feste Richtung im Fall nur bei Bedarf (`fallrezept.richtung_bedarf`), Windstille ohne Richtung baubar (DECISIONS W2). Ursprünglich: Stündliche Richtung nach dem Vorlauf; feste Richtung mit Vermerk für Reihen ohne Messung | `antrieb.py:89–102` (`_profile`), `:170–174`, `:254–262` (`reihenprofile`), `fall_bauen.py:633–636` (gedrehtes Gitter) | mittel bis groß |
| S3 | **Regel erledigt (Block B1 23.12.2026, creu):** Puffer je Seite nach Ein- und Abstrom bei LES (`domain.puffer_stetig`, W3); die Hauptseite nennt bei LES statt Breiten, dass sie sich je Seite aus dem Wind der Rechenstunden ergeben und nach dem Bau im Fall stehen (24.12.2026). **Offen (Block B2):** Gittergröße und Aufwand vor dem Bau anzeigen. Ursprünglich: Puffer aus den Einströmrichtungen des Fensters; Gittergröße und Aufwand je Faktor vor dem Bau anzeigen | `domain.py:100–106`, `:120–144`, `:189` (`mit_puffer`), `fall_bauen.py:660`, `:690`; heute keine Gitterabschätzung vor dem Bau (`ressourcen.py:86` braucht das gebaute Gitter) | mittel |
| S4 | **Erledigt 24.12.2026 (creu, Block C):** Web-Import CSV und TRY mit Herkunftsformular; Periodenmerker in eigener Datei `<name>_perioden.json` neben der Gesamtreihe (Protokoll bytegleich, Rezepte mit Bodenquelle `try` bleiben baubar) und Wahl im Kalender; Rechenregeln in `klimacheck_core.reihen_import`, Merker in `klimacheck_core.perioden` (DECISIONS W4, W5). Stellen vom 21.12. (heute verschoben): | `reihe_bauen.py:87–135`, `:238–243`, `try_holen.py:182`, `server.py:2595–2607` (nur lesende Reihen-Endpunkte), Upload-Muster `server.py:1790–1803` | groß |
| S5 | Wind im Oberflächenmodus einstellbar; UTCI-Varianten nachträglich | `fall_bauen.py:737`, `ergebnisse.py:189–203`, `:526`, `komfort.py:41–66` | klein bis mittel |

### Stand der Entscheidungen vom 21. bis 23.12.2026 (geprüft 23.12.2026, creu)

Reihenfolge der Blöcke A bis F festgelegt von creu am 23.12.2026; sie ersetzt die Reihenfolge im Wochenplan unten.
Zwischen B und C liegen die TRY-Läufe 2015 und 2045 auf 8011. Jeder Auftrag schreibt diese Tabelle fort.

| Entscheidung | Status | Beleg | Block |
| --- | --- | --- | --- |
| Simulationssteuerung (1), (2), (6) | umgesetzt | f247347 | – |
| S0-1, S0-4, S0-8, S0-9, RANS-Beginn 00:00 | umgesetzt | 8798e24, 521f62b, f01a0f5 | – |
| S0-2 | umgesetzt | 8798e24; q bei LES mit Messreihe: antrieb.reihenprofile, Block A | A |
| S0-3 | umgesetzt | 8798e24; 2-m-Diagnosen: ergebnisse._utci_les und _vorschau_feld, Block A | A |
| S0-5, Datenbezug (7) | umgesetzt | b7dd1d4, boden.py | – |
| S0-6 | umgesetzt | b7dd1d4, antrieb.windprofil_namelist (geprüft 23.12.2026: eingeführt in b7dd1d4; 521f62b hat S0-6 nur festgelegt) | – |
| S0-7 | umgesetzt im Code; Stand unter KC_DATEN nicht geprüft | 8798e24: ergebnisse.bodendruck (ohne druck: Θ − 0,0098·z), report_data.collect (built_before_pressure_theta_correction), fallrezept.NACHGETRAGEN (vorlauf_verfahren), docs/palm/antrieb-wege.md 2.5 | – |
| S0-10 | offen | kein Code | E |
| Datenbezug (1) bis (6), (8) | umgesetzt laut Commit | b7dd1d4 | – |
| les_rauschen_e1/e2 entfallen | umgesetzt | 521f62b | – |
| ENVI-met-Ausbau | umgesetzt | d60009c | – |
| W1 mit F1 bis F3 | umgesetzt | a0e5d20, 007a9b3 | – |
| W4 Gesamtreihen und Auszüge | umgesetzt | a0e5d20, DECISIONS W4 | – |
| W4 Periodenmerker | umgesetzt | Block C: klimacheck_core.perioden, speicher.messreihe_periode_anlegen/_entfernen, server /api/admin/messreihe/periode, reihe_bauen.py periode, index.html periodenZeichnen | C |
| W6 | umgesetzt | a0e5d20, 007a9b3 | – |
| W2 mit Ergänzung 23.12. | umgesetzt | Block B1: fallrezept richtung_regel, fallrezept.wind_regeln (alle Wege einschließlich Direktaufruf), fallrezept.von_aussen_ablehnen, antrieb.richtung_fall_anwenden, antrieb.richtung_modellrahmen, antrieb.synthetic_yaml_reihe, fall_bauen.windregel_angabe, report_data.wind_rule, ergebnisse.pruefe_vergleichsgitter | B |
| W3 mit Ergänzung 23.12. | umgesetzt; Pufferstufe als Eingabe entfernt, einzige Stellschraube der Faktor (Vorgabe 2,0), alte Rezepte mit Stufe baubar; Anzeige vor dem Bau offen (Block B2) | Block B1: fallrezept puffer_regel, fallrezept.VORGABEN stufe None, domain.puffer_stetig, domain.puffer_zellen_stetig, domain.mit_puffer (zellen), fall_bauen.paket_static (stetig, zellen) und puffer_static, fall_bauen.referenz_puffer, profile.altschnappschuss, fall_ableiten.ableiten über fallrezept.vorbereiten (--puffer) | B |
| W5 | umgesetzt | Block C: klimacheck_core.reihen_import, speicher.messreihe_hochladen und try_hochladen, server /api/messreihe/hochladen und /api/admin/try/hochladen, profile.WEGRECHTE, index.html reihehochladung | C |
| W5, W2, W1 Korrekturen nach externer Prüfung (24.12.2026) | umgesetzt | Block C: reihen_import.csv_lesen, _druck_fuellen, _zeitbezug_umrechnen, richtung_pruefen, try_hochladen (Bestandsprüfung, Rücknahme); antrieb.richtung_des_falls, richtung_grundsatz_pruefen, wind_komponenten; fallrezept.reihenkopie, richtung_bedarf; fall_bauen.druck_fuellung, ortszeit_angabe, --richtung-fall | C |
| Ortszeit (24.12.2026) | umgesetzt | Block C: klimacheck_core.ortszeit, fallrezept.vorbereiten, server /api/ortszeit, fallformular.js ortszeitZeigen (die Anzeige der Hauptseite entfällt mit Teil 2 „Ein Formular“) | C |
| Simulationssteuerung (3), (7), (8) | Oberfläche umgesetzt 25.12.2026 (`#batchbox` entfernt); offen, solange eine LES rechnet: server.py /api/batch*, batch.py, Ordner der Warteschlange, projekt.py faelle, Recht `batch` | server.py /api/batch, projekt.py faelle, warteschlange.py ordner | D |
| Simulationssteuerung (5) | umgesetzt 25.12.2026 (Teil 2 „Ein Formular“) | fallformular.js oeffnen, entfernen; index.html fallFormularEinhaengen; POST /api/fall/vorbereiten entfernt | D |
| Simulationssteuerung (9) | umgesetzt 25.12.2026 | server.py fallformular wetter_vorgabe; fallformular.js wetterListe | D |
| Simulationssteuerung (4), (10) Ensemble | offen | kein Code | D, falls Puffer bleibt; sonst nach dem Schuleinsatz |
| Dokumentations-Update vollständig, Abnahme 8011, Wartungsfenster 8008 | offen | – | F |

Wochenplan (Vorschlag 21.12., Freigabe offen; S2 und S3 in Woche 3 (Projektleiter 21.12.2026)), fünf Wochenbudgets bis zur Abnahme:

| Woche | Inhalt | Vor dem Schuleinsatz |
| --- | --- | --- |
| 1 | S1 und Neuaufbau der vier TRY-Gesamtreihen (nur auf ausdrücklichen Datenauftrag), Meldung W6 – erledigt 23.12.2026 | zwingend |
| 2 | S4 (Import CSV/TRY, Periodenmerker) | zwingend (W5) |
| 3 | S2 und S3 gemeinsam (wechselnde Richtung braucht Puffer auf allen Einströmseiten) | zwingend, wenn Schulfälle Reihen mit gemessener Richtung nutzen; mit Idealtag nicht |
| 4 | Woche 1b gekürzt: Batch entfernen und Formular in „Simulation planen“ einhängen | zwingend nach (5); Batch-Entfernen verschiebbar |
| 5 | Abnahme auf 8011 | zwingend |
| danach | S5; Einstiege umstellen und Expertenabschnitt (bisher Woche 3); Hilfe vollständig (bisher Woche 4); Ensemble (E) | nein |

## Umbau Simulationssteuerung (geplant 21.12.2026)

Ziel: alle Einstellungen in „Simulation planen“ an einer Stelle, indem das bestehende Formular
(`KCFallformular.oeffnen`) dort eingehängt wird; Hauptseitenfelder, `#rezeptneu` und die Batch-Planung entfallen.
Entscheidungen (1)–(9) vom 21.12. in [DECISIONS.md](DECISIONS.md). Abnahme vor dem Schuleinsatz in Woche 5.
Reihenfolge geändert 21.12. (W7): Der Umbau Wind, Richtung, Puffer, Import kommt vor Woche 1b; Wochenplan
im Abschnitt darüber.

Regeln:
- Der Betrieb 8008 bekommt nur abgeschlossene, auf 8011 abgenommene Stufen (eigenes Wartungsfenster).
- Jede Stufe endet mit Tests, Browserprüfung und Commit.
- Woche 5 bleibt Abnahme ohne neue Funktionen.
- Alles wird zuerst auf 8011 gebaut.
- Fälle unter KC_DATEN werden erst beim Merge im Wartungsfenster neu gebaut, weil 8008 und 8011 KC_DATEN teilen;
  einzige Ausnahme bisher: Nachbesserung 3 Punkt 8 (Rauschprofile aus `opendata_steinmuehle/projekt.json`).
- Neubau nach S0: OpenData-Fallpaar des Methodenberichts, Steinmühle in beiden Varianten; Idealtage bleiben
  (Projektleiter 21.12.2026).

| Stufe | Inhalt | Lauffähig, weil | Größe |
| --- | --- | --- | --- |
| Woche 1 | Vorgaben nach Entscheidung (1) in `VORGABEN` und `Fall`, Kern-Tests nachziehen; `wasser_temperatur` aus dem Formular, `wasser_t` in die Wetterfelder des Formulars (Schlüssel bleibt im Schema, (6)); Batch aus Oberfläche, `/api/batch*`, Pipeline und Projekt-CLI entfernen ((3), (7)), Recht `batch` wirkungslos ((8)); Warteschlange vom Batch-Ordner lösen | alter Dialog und Hauptseite arbeiten weiter | mittel |
| Woche 2 | Formular in „Simulation planen“ einhängen (eigene Einhängefunktion statt `schweben()`, getrennte id vom Lernpfad-Fenster, kein Schließen, bleibt nach dem Speichern stehen); Startwerte vom Server einschließlich Wettervorgabe; Hauptseitenfelder, `fallEinstellungen()` und `#rezeptneu` entfernen; Rechenhinweis, Vorschau, Kalender und Wetterauswahl an das Formular koppeln; Wetterprofil-Verwaltung bleibt; Tests anpassen | ein Speicherweg statt zwei | groß |
| Woche 3 | Einstiege umstellen (Fall planen, Modellfluss, Lernpfad-Aktion „planen“, Rezept bearbeiten mit „Neuer Fall“); Expertenmodus als Abschnitt im Formular; Unterricht, Entdecken und Profilschritte im Browser prüfen | alle Einstiege landen im selben Formular | mittel |
| Woche 4 | Hilfe DE/EN (Formular und Batch), `web/hilfe_bauen.py`, restliche Tests; Archivierung der Batch-Einträge unter `<KC_DATEN>/batches` nur auf ausdrücklichen Auftrag; falls Puffer bleibt: Ensemble-Rezeptserie (Entscheidung (10)) | Dokumentation passt zum Stand; die Rezeptserie nutzt nur `rezept_kopieren` und den vorhandenen Lauf | mittel (+ klein) |
| Woche 5 | Abnahme vor dem Schuleinsatz: Browser-Durchgang aller Wege und Profile auf 8011 | keine neuen Funktionen | klein |
| E (nach dem Schuleinsatz, falls nicht in Woche 4) | Ensemble-Rezeptserie nach Entscheidung (10): Feld „Zufallsfolgen von … bis …“ und Knopf „Ensemble-Rezepte anlegen“ am eingefrorenen Rezept, Endpunkt über `rezept_kopieren`, Test; Streuungsansicht nicht enthalten | jedes Ensemble-Rezept ist ein gewöhnlicher Fall; Warteschlange und Ausführung unverändert | klein |

Stand 25.12.2026, Auftrag „Ein Formular“ (creu; ersetzt den Auftrag „Pufferwahl in der Oberfläche“):
- Teil 1 (Fallformular vollständig) umgesetzt: Pufferkarten nur LES, Knopf „Mit größerem Puffer neu anlegen“,
  Gittervorschau im Formular mit den PALM-Gitterwerten, `fft_unten` im Formular, Abstand der Ausgaben ohne
  Expertenmodus (Server prüft), Expertenabschnitt im selben Formular, Modellzeit beim Sonnenfenster aus dem Kern.
  Korrekturen zu Teil 1 (Kartentext nach Faktor 2, 5, 6; Pufferknopf ohne `fft_unten`) mit Teil 2 umgesetzt.
- Teil 2 umgesetzt: Formular fest in „Simulation planen“ (eigene id, getrennt vom Lernpfad-Fenster `lernpfadfenster`,
  kein Schließen, bleibt nach dem Speichern, Rückfrage vor dem Verwerfen), eine Wetter- und Tageswahl mit den
  Wetterwerkzeugen im Schritt Wetter, Startwerte und Wetter vom Server, alle Einstiege im selben Formular.
  Entfernt: Rechenfelder der Hauptseite, `fallEinstellungen()`, `#rezeptneu`, `POST /api/fall/vorbereiten`,
  `#batchbox`. Offen, solange die LES rechnet: `/api/batch*`, `batch.py`, Ordner der Warteschlange, Projekt-CLI.
  Nachtrag mit Teil 2: Wetterwahl bei freiem Profil und Admin wieder wählbar (Server nimmt `antrieb` und
  `antrieb_reihe` in `veraenderbar` auf); „Hof“ in Oberfläche, Anleitung und Hilfe durch Untersuchungsgebiet
  und Karte ersetzt; Kacheln der Arbeitsabläufe kompakt. Offen zur Entscheidung: feste Windrichtung des Falls
  (`richtung_fest`) ist auch im festen Profil eingebbar (Pflicht nach W2 bei Reihe ohne Richtung).
- Teil 3 umgesetzt: Tags für Zeitreihen (`<name>_tags.json` neben dem Protokoll, nur die Verwaltung ändert sie,
  alle sehen sie, beim Anlegen als `notizen.reihe_tags` eingefroren, Anzeige in Laufliste und Bericht); Karte,
  Stufe und schmalste Seite in Ergebnissen, Laufliste und Bericht, Hinweis `buffer_differs` beim Vergleich;
  Hinweis zur fehlenden Generatorkorrektur nur bei gerechneten LES ohne sie; Kleinigkeiten (CSS-Rest,
  `KCProfil.einstellungen()`, „Unser Beispielgebiet“, gesperrte Pufferkarte im festen Profil, Formular bei
  360 px ohne Überlauf). `richtung_fest` bleibt im festen Profil eingebbar (creu 25.12.2026). Mit behoben: der
  Wettlauf aus Teil 2 (zwei Formulare beim Expertenmodus während des Einhängens); `oeffnen` und `entfernen` laufen
  nacheinander.
  Offen: keine Befehlszeile für Tags.
- Teil 4 (Stufen und Lernpfade, creu 25.12.2026) in Schritten 4a-A, 4a-B, 4a-C, 4b. 4a-A umgesetzt: von/bis beim
  Sonnenfenster ausgeblendet, Laufliste mit den gerechneten Stunden auch vor dem Bau, winddamp „aus dem Profil“ und
  Vergleichswarnung bei verschiedenem winddamp zweier LES, Ergebniskarten bei 360 px ohne Überlauf. Festes Profil
  Unterricht rechnet LES weiter mit winddamp aus (Profilwert); mit 4a-C rechnen Unterricht und Einfach nur Oberfläche.
  4a-B umgesetzt: Oberflächenrechnung mit schmalem Rand statt Windpuffer (Rasen = max(2 m, 10 m − Umgebung) je Seite,
  `domain.rand_oberflaeche`), kein Pufferfeld, Breiten in `fall.json`, Laufliste und Bericht, Vergleichsmeldung
  „Ist-Lauf neu rechnen“. Skript `scripts/legacy_hof_randvergleich.py` (Windpuffer 2 gegen schmalen Rand) nur im
  Trockenlauf; das Skript ist freigegeben, creu legt die Fälle nach der LES an und rechnet sie. Umgebung bei
  OpenData-Projekten: in den erweiterten Einstellungen (Prüfbericht C10, kein Angebot beim Anlegen); seit 4a-C ab der
  Stufe Unterricht. Offen: 4b (Lernpfade).
- Prüfbericht C und D umgesetzt (creu 25.12.2026): h_max der FFT-Vorschau wie im Fallbau; ungültige FFT-Variante
  einzeln mit Grund; Eingaben während des Speicherns bleiben ungespeichert markiert; Compiler beim Weiterrechnen
  verglichen; Zheng et al. 2021 berichtigt (2,5 H ist die Breite der Straßenschlucht); Ortszeit nach Tageswechsel aus
  der Wetterwahl; Nachweis für vorhandene korrigierte Dateien; Texte der Randkorrektur; schmaler Rand in den
  Ergebnissen; Feld Umgebung in den erweiterten Einstellungen; Rezepte mit Mittelung gleich Ausgabeabstand ohne
  Expertenfreigabe, gemerktes Rezept beim Einschalten des Expertenmodus, nicht gebaute Rezepte oben. PALM-Korrekturen
  offen dokumentiert (Teil D).
- 4a-C umgesetzt (creu 25.12.2026): Stufen Einfach, Unterricht, Forschung statt „Erweitert“, Kacheln und
  PALM-Häkchen; eine Serverregel auf allen Wegen (`profile.rechenart_pruefen`); Rollenvorlagen umgestellt;
  „Forschung freigeben“ je Zugang; `POST /api/antrieb` nur Admin; `rezept_kopieren` prüft die Umgebung. Umstellung
  bestehender Profile und Zugänge mit `scripts/stufen_umstellen.py`: noch nicht ausgeführt, nur Trockenlauf in Tests
  (creu entscheidet). Rechteprüfung über echtes HTTP erledigt (`web/tests/test_rechte_http.py`: eigener Prozess,
  freier Port, Testdaten, erfundene Zugänge). Browserprüfung je Stufe bei 1280 und 360 px
  (`test_profile.test_browser_stufen_bei_1280_und_360_px`).
- 4b-1 umgesetzt (Auftrag Schritt 4), Nutzerverwaltung Schritt 4: Mitglieder legen eigene Varianten an, bearbeiten,
  archivieren und rechnen sie und rechnen das Ist in jeder Stufe, ohne es zu ändern; Freigabe einer Variante für das
  Projekt (Ersteller oder Leitung); in Einfach ein Lauf je Zugang; „Meine Idee berechnen“ in Einfach mit Stand in
  einfachen Worten, beim Ist „Ist berechnen“. Umstellung bestehender Zugangsdateien mit
  `scripts/varianten_umstellen.py` (Liste, mit `--anwenden` Sicherung und Umstellung ohne SHA-Freigabe): noch nicht
  ausgeführt (creu entscheidet).
- Projektleitung ist Chef (creu 26.12.2026, AGENTS.md Grundsätze): im eigenen Projekt bei Varianten und Läufen wie
  der Admin, auch das Ist (geteilt oder als Kopie); höchste Stufe Einfach ändert das Ist nie. Ändert die Leitung das
  Ist, sagt die Seite einmal, dass Läufe auf dem früheren Ist beruhen. Rolle `lehrkraft` mit `plaene_hochladen`
  (vorhandene Rollendateien unverändert). Höchste Höhen je Projekt für Bäume und Gebäude (Vorgabe je 30 m), Prüfung
  beim Setzen und Ändern für Mitglieder in Einfach und Unterricht und Zugänge mit höchster Stufe Einfach; Anker der
  Oberfläche in Einfach und Unterricht ohne festes h_max der größere Wert. Tests `web/tests/test_hoehen.py`,
  `test_rechte_http`, Browserprüfung der Kursseite `web/tests/test_kursseite_browser.py`. Offen aus
  Schritt 4: Stand als neues Ist bestätigen (Mitglieder), delegierte Verwaltung (Schritt 5), Grenzen je Rolle.
- 4b-1b umgesetzt (creu 26.12.2026): Einfach ohne „Rezept“, „Fall“ und „LES“; „Neue Idee“ mit freiem Namen; kein
  Restrezept bei einem wartenden Lauf; Gäste als Mitglied sehen nur Ist, Freigegebenes und eine vorhandene Auswahl
  (in `varianten_umstellen.py` aufgenommen); Stand eines eigenen Laufs nach dem Neuladen. Browserprüfung des ganzen
  Wegs mit SuS-Zugang bei 1280 und 360 px (`web/tests/test_einfach_weg_browser.py`, Attrappe statt PALM).
- 4b-2 umgesetzt (Auftrag 26.12.2026): Lernpfad „Schulhof planen“ in Einfach, neun Schritte in de und en, Pflichtteil
  1 bis 6 vorgerechnet, „Selbst ausprobieren“ 7 bis 9 freiwillig und je Kurs abschaltbar. Im Kursprojekt übernimmt das
  Formular für Mitglieder Tag, Wetter samt Reihe, Rand, Umgebung, Bodenquelle, h_max-Anker und alle Rechenwerte aus
  dem Rezept des Basislaufs und zeigt sie gesperrt (`speicher.rezept_vom_basislauf`, `server._kursbasis_werte`); für
  Leitung und Admin nicht. Keine Sperre von `/api/fall` und `/api/berechnen` mehr. Eine zu hohe Idee wird bei älteren
  Basisläufen vor dem Anlegen abgewiesen. Vergleich mit dem neuesten fertigen Lauf der Idee. Kursleitung stellt
  Läufe, Werkzeuge, Texte je Schritt, „Selbst ausprobieren“ und die Höchsthöhen ein; ungeeignete Läufe und
  Lernzugänge ohne Mitgliedschaft werden mit Grund abgewiesen. Notizen in sessionStorage unter Zugang, Kurs, Projekt
  und Pfad; sie bleiben bei geänderten Kurstexten. In Einfach zeigt der Pfad „Ist“ und den Namen des Plans. Handreichung `docs/web/de/handreichung-schulhof.md` (en). Varianten nicht mehr in der
  Profilrevision: neue, freigegebene oder zurückgenommene Varianten erscheinen ohne Neuladen. Lange Einstellungen im
  Fallformular zugeklappt, mit Zahl der geänderten Werte. Browserprüfungen `web/tests/test_schulhof_browser.py` und
  `test_profile.test_browser_bereiche_zugeklappt_bei_1280_und_360_px`.
- Pakete ohne ENVI-met (creu 26.12.2026): Anzeige sofort über `core/klimacheck_core/materialherkunft.anzeige` (Zustand
  und API, Materialeditor, Laufmappe, neue Berichte, Modellpaket-Export); nur KAM-Pakete zeigen ENVI-met. Ohne Quelle
  steht „Quelle nicht angegeben“; creu entscheidet. Nach dem Nachtrag vom 26.12. (Albedo und Emissivität einzeln,
  Albedo-Freigaben vom 09.12., LAI nach Pocock, ganz Fenster ohne Optik) hat palm_liebig_ist keinen Satz ohne Quelle
  mehr; Boden 105 nennt die Albedo weiter mit dem Text des Pakets (Projektannahme, Freigabe A2). `scripts/paket_envimet_bereinigen.py` für `palm_liebig_ist` und `mof_sapflow` ist
  nicht ausgeführt; creu wendet es an, wenn die LES `kc_palm_liebig_ist_ist_v0_2_0_4` fertig und abgelegt ist.
  Nachweis: statische Treiber aus altem und bereinigtem Paket gleich (39 bzw. 19 Variablen, Werte und Attribute).
- Offen aus 4b-2: Kurs anlegen durch Lehrkräfte (heute legt die Administration Kurs, Projekt, Kursleitung und
  Zugänge an). Rechenzeiten der Oberflächenrechnung für die Handreichung und für „Selbst ausprobieren“ fehlen noch.
- Offen vor 8008 (Prüfbericht, creu 25.12.2026): JS-Tests mit einfachem DOM.

Risiken aus der Bestandsaufnahme:

| Nr. | Risiko | Fundstelle | Entscheidung bzw. Stufe |
| --- | --- | --- | --- |
| 9 | Gespeicherte Rezepte brauchen alle Schlüssel von `VORGABEN` | `core/klimacheck_core/fallrezept.py:44–48`, `:127` | Entscheidung (6); Woche 1 |
| 10 | Lernpfad-Fenster und Formular teilen die id `fallformular` und entfernen sich gegenseitig | `web/klimacheck_web/static/fallformular.js:120`, `:185`, `:333`, `:336` | Woche 2 |
| 11 | Ort der Warteschlange hängt am Batch-Ordner; dort liegen Betriebsdateien | `web/klimacheck_web/warteschlange.py:65`, `site/gemeinsam/scripts/daten_manifest.py:31` | Woche 1; archiviert werden nur `*/batch.json` (Woche 4) |
| 12 | Projekt-CLI legt Batches an | `site/gemeinsam/scripts/projekt.py:38`, `:385–411` | Entscheidung (7); Woche 1 |
| 13 | Recht `batch` in Profilen und Profildateien | `web/klimacheck_web/profile.py:50`, `:657–658`, `:683` | Entscheidung (8); Woche 1 |

## Nutzerverwaltung Schritt 3b: Zugangsmodell 3 in Server und Oberfläche (14.12.2026, Arbeitsstand)

Nicht committet, nicht angewendet. Server, Verwaltung und Oberfläche lesen nur noch Modell 3 (`zugaenge.py`);
`mitgliedschaft.py` ist das Umstellmodul mit den Modell-2-Regeln für den Vergleich. Admin → **Projekte** nach Skizze
(Tabelle, Dialog Neues Projekt, Leitung, Mitglieder, Teilen, Stände als Anzeige), Reiter Nutzer mit „Mitglied in“,
Gast-Häkchen, Startprojekt ohne „Automatisch“. Start, Bereitschaftsprüfung und Ersteinrichtung auf Modell 3,
Modell 2 bricht mit Umstellbefehl ab; Installationstest `install/tests/test_neuinstallation.py`. Umstellskript:
Läufe im Vergleich (`--jobs`), vier Einträge ohne Katalogprojekt und Daten entfallen. Offen: Freigabe der neuen
Änderungsliste, Anwenden auf die 0.2-Kopie und Neustart von 8011, Browser-Abnahme; Betrieb in eigenem
Wartungsfenster.

## Nutzerverwaltung Schritt 3a: Mitgliedschaft (14.12.2026, Arbeitsstand)

Nur gelesen, nichts angewendet, nicht committet: Zugangsmodell 3 in `web/klimacheck_web/mitgliedschaft.py` (Format,
Umstellung, Sicht vorher/nachher), `scripts/mitgliedschaft_umstellen.py` (Trockenlauf mit Änderungsliste und
Freigabe; Anwenden erst ab 3b), `web/tests/test_mitgliedschaft.py`. 0.2: 12 Zugänge, 11 mit gleicher Sicht,
ein Zugang sieht durch die neue Projektleitung von `humf` mehr. Offen: Freigabe der Änderungsliste, Entscheidung über die
vier Projekteinträge ohne Katalogprojekt, Schritt 3b (Plan (internes Archiv)).

## Nutzerverwaltung Schritt 2: Rollen und Nutzer (14.12.2026, Arbeitsstand)

Umgesetzt, nicht committet (Projektleiter 14.12., [DECISIONS](DECISIONS.md)); nur in 0.2:
- Reiter **Rollen** (Rollenleiste mit „Titel (Kennung)“, Neue Rolle aus Vorlage, Kopieren, Entfernen nur ohne
  Nutzer, Hinweis „wirkt bei“) und **Nutzer** (Tabelle, Detail mit Rolle, Zugang, Expertenmodus; derselbe Editor
  im Nutzermodus mit grauen Rollenfeldern, markierten Abweichungen und „Abweichung zurücknehmen“):
  `static/admin.html`, `static/zugaenge.js`, neu `static/zugangseditor.js`.
- Server: `profile.titel_pruefen`, Rollenmerkmal `expertenmodus`, `zugaenge.profil_abweichen`/`PROFILFELDER`,
  Aktion `zugang_aendern` mit `profil`, Endpunkt liefert `titel` und Nutzerzahlen je Rolle.
- Tests: `web/tests/test_rollen.py`, `web/tests/test_rollen_zusammenlegen.py`, Chrome-Test in
  `test_profile.ProfilAPI.test_browser_editor_und_einfache_oberflaeche`, `test_admin_tabs_ui.js`.
- Committet (`91b2fdf`, `796ec19`). Nachtrag 14.12.: kein stiller Rechtezuwachs bei der Zusammenlegung
  (bisherige Rechte als Abweichung), Wechsel der Rechnungsvorgabe je Zugang in der Änderungsliste, Sicherung in
  `sicherungen/`, Expertenmodus-Schalter nur in der Vorlage Forschung; `kurs_5a518bda87b44a14` entfällt.
- Zusammenlegung auf die 0.2-Kopien angewendet (Freigabe `d964bd30…`, Sicherung
  `sicherungen/20261214T071416Z-rollen-zusammenlegen`), 8011 neu gestartet.
- Browser-Abnahme 14.12. nicht bestanden (Rollenansicht unverständlich). Umbau: Rollenübersicht als Tabelle
  (Titel (Kennung), Nutzer, davon abweichend), Dialog **+ Neue Rolle …** (Vorlage, Titel, Kennung), je Feld
  Rollenwert und „weicht ab bei N Nutzern“ mit **Zeigen** und **Rollenwert übernehmen** (je Nutzer, für alle;
  Bestätigung nennt hinzukommende und wegfallende Rechte), Wirkungsmeldung je Feld beim Speichern, Spalte
  „Abweichungen (Felder)“ im Reiter Nutzer. Browsertest
  `test_profile.ProfilAPI.test_browser_rollenansicht_abweichungen_und_uebernahme`.
- Offen: erneute Browser-Abnahme auf 8011.

## Eigene Materialien im Werkzeug Belag (13.12.2026, Arbeitsstand)

Zweig `fix/eigene-materialien-belag` auf Basis `767ffbc` (`main`), davor `8dc6dc3` (Cherry-pick von `e1efa46`,
Bestandsfehler seit `0fca640`). Maßnahmen → Belag und Abriss zeigen eine Gruppe
„Eigene Materialien“ (DE/EN) mit den zuweisbaren eigenen Oberflächen, je Kennung einmal mit dem zuletzt gespeicherten
Stand (`GET /api/materialien/belaege`, `Materialeditor.nutzerbelaege`). Die Wahl geht als `materialauswahl` an
`POST /api/massnahme`; die Anfrageprüfung lässt sie mit `materialien_bearbeiten` trotz Materialauswahl zu
(`profile.bibliothek_erlaubt`), Katalogmaterialien bleiben eingeschränkt. Nach Speichern oder Rücksetzen im
Materialeditor lädt die Liste neu.
Browserabnahme 12./13.12. auf 8012 nicht bestanden: Ein neuer Belag mit Gründachsubstrat als Bodenprofil fehlte ohne
Hinweis. Ursachen: Die Prüfung verlangte vom Bodenprofil einen eigenen Vegetationstyp (31 von 37 Profilen unbrauchbar,
auch für „Diese Fassung zuweisen“), und die Liste ging nicht zuweisbare Einträge still über. Korrektur (DECISIONS
13.12.): Bodenprofil liefert nur Schichten, einzelner Bodenstoff mit vollständiger Hydraulik als gleichförmige
Säule (Annahme); nichts wird still ausgeblendet (ausgegraut mit Grund, Voraussetzungen genannt, „Im Modell
verwendbar“ im Editor); PALM-Bodentyp bei Belägen mit 2 vorbelegt.
Browserabnahme des Kerns am 13.12. bestanden (testzugang1: unvollständiger Belag ausgegraut mit Grund, nach dem
Ergänzen wählbar, Zuweisung per Rechteck), Commit `f9df08a`; Annahme der gleichförmigen Säule freigegeben.
Zweiter Commit (Befunde der Abnahme, DECISIONS 13.12.): gesperrte Schreibknöpfe im Materialeditor mit sichtbarem
Grund (`schreibgrund`), Anzeige „Gespeichert / Nicht gespeichert“, Bezug von „Im Modell verwendbar“, Feldfehler rot
am Feld. Geprüft am 13.12. (künstliche Daten, ohne `KC_*`): Ende-zu-Ende im Headless-Chrome
(`test_belag_nutzerweg_browser.py`: anmelden, Szenario, Belag mit zufällig gewähltem angebotenem Bodenprofil neu
anlegen, unvollständiger Belag mit roter Feldmarke, Werkzeug Belag, zuweisen; Zugang ohne Materialrecht sieht den
Sperrgrund an „Neu anlegen“), dazu `test_materialeditor_ui.js` mit `--browser`. „Eigene Materialien“ zeigt alle
Nutzerfassungen der gemeinsamen Bibliothek, nicht nur die des Zugangs (Eigentum folgt mit Schritt 7 der
Nutzerverwaltung).
Im Betrieb seit dem Wartungsfenster 13.12.: `main` per Fast-Forward auf `d7b7f9a`, Dienst gestartet 10:25:19, HTTP 200;
Gruppe „Eigene Materialien“ sichtbar, Testspuren entfernt (testzugang1 wird abgewiesen), in `feat/nutzerverwaltung`
übernommen. 0.2 startet künftig mit `umgebung-0.2.sh` (eigene Zugangsdatei), nicht mit der Betriebsumgebung. Gesperrte Knöpfe außerhalb des Materialeditors (Rückgängig,
Szenario löschen, Versionen laden, Rechnen, Bauen u. a.) nennen ihren Grund noch nicht; nicht Teil dieses Auftrags.

**Auftrag Schritt 6, Bedienung des Materialeditors (eigener Auftrag im Materialstrang, nicht umgesetzt):**
1. Speichern als ein Klick ohne Bestätigungsfenster; die Begründung ist der bewusste Schritt.
2. Zuweisen nur an einer Stelle, im Werkzeug Belag. „Diese Fassung zuweisen“ / „Assign this copy“ entfällt oder wird
   zu „Im Belag-Werkzeug verwenden“ (öffnet das Werkzeug mit vorausgewähltem Material); zwei Zuweisungswege für
   dasselbe wären zwei Wahrheiten.
3. Hauptaktion „Speichern“, abgesetzt „Als neues Material anlegen …“ mit Pflicht zu einem neuen Namen.
4. Eigenes Material aus einer Systemvorlage anlegen.
5. Systemvorlagen als Baum mit Suche statt langer flacher Liste mit vielen „LEGACY: …“-Einträgen.

## Offene Punkte aus der Belag-Abnahme (13.12.2026, nicht umgesetzt)

**Szenarioname: freier Anzeigename, Kennung automatisch (Vorschlag).** Heute gilt für Szenario- und Projektnamen
`^[a-z0-9_]{1,24}$` (`web/klimacheck_web/speicher.py:45`, für Szenarien in `_sz_datei`), eingeführt mit `1287efa`
(11.11.2026), ohne Eintrag in DECISIONS. Der Name ist zugleich Dateiname (`KC_SZENARIEN/<projekt>/<name>.json`) und
Teil der Laufkennung `kc_<modell>_<name>…`; PALM erlaubt für `run_identifier` höchstens 80 Zeichen
(`speicher.py:1230–1242`). Vorschlag: frei wählbarer, änderbarer Anzeigename; Kennung für Datei und Lauf automatisch,
kurz und unveränderlich. Das hilft auch dem anonymisierten Archiv (Auftrag Nutzerverwaltung, Schritt 5a).

**Schritt „Fehler am Feld überall“.** Der Materialeditor markiert Fehler seit `3a12167` rot am Feld; die übrigen
Formulare melden sie nur oben, unten oder in der Fußzeile (Codesuche nach den Fehlerausgaben, nicht jedes Formular im
Browser geprüft):

| Formular | Wo Fehler heute erscheinen |
| --- | --- |
| Hauptseite (Szenario anlegen `#szname`, Projekt und Leerprojekt anlegen, Maßnahmen, Rezept und Antrieb, Batch, Szenario beschreiben) | nur in der Fußzeile `#status` (`index.html`, `meldung()`; 45 Stellen `meldung(e.message…)`) |
| Anmeldung, Registrierung | Zeile unter dem Formular (`#m`, `#regmeldung` in `benutzer.py`) |
| Zugangsverwaltung (`zugaenge.js`), Profil und Benutzer (`benutzer.js`) | Fußzeile über `meldung()` |
| Lernpfad-Editor (`lernpfade.js`) | eigene Status- und Ergebniszeilen |
| Neuigkeiten, Freigaben, Pipeline, Beobachtungen | eigene Statuszeile im Dialog |
| Fallformular (`fallformular.js`) | Zahlenbereiche am Feld (`setCustomValidity`), Serverfehler in der Statuszeile |
| Schulhof-Kartierung (`unterricht.js`) | Browserprüfung am Feld (`reportValidity`), sonst Statuszeile |
| Materialeditor | am Feld (seit `3a12167`) |

Gesperrte Knöpfe außerhalb des Materialeditors (Rückgängig, Szenario löschen, Versionen laden, Rechnen, Bauen u. a.)
nennen ihren Grund ebenfalls noch nicht.

**Agentenwerkzeuge dürfen nicht in den Betriebs-Worktree schreiben (Befund Wartungsfenster 13.12.).** Im
Betriebs-Worktree lagen nicht committete Änderungen an 8 Dateien (Ursache laut Projektleiter: eine am 04.12. dort
gestartete Codex-Sitzung, per `codex resume` immer wieder mit Schreibrecht fortgesetzt; beendet 13.12.), identisch mit dem Code der fremden Belagsarbeit vom
12.12.; vom Projektleiter gesichert (`~/dev/sicherung/betrieb-zwischenfix-20261213.patch`) und zurückgesetzt. Der
Betrieb lief damit auf einem Stand, den kein Commit beschreibt. Vorschlag zur technischen Absicherung, vom stärksten
Schutz an:
1. **Eigenes Systemkonto für den Betrieb.** Betriebs-Worktree, Dienst und Betriebsdaten gehören einem Konto ohne
   Agenten (etwa `klimacheck`); das Arbeitskonto, unter dem Agenten laufen, hat dort nur Leserechte. Die Übernahme neuer
   Stände (Fast-Forward) macht der Projektleiter als dieses Konto. Einrichtung braucht Root und gehört dem
   Projektleiter.
2. **Schreibschutz ohne Kontowechsel:** den Betriebs-Worktree schreibgeschützt einbinden (Bind-Mount `ro`) und nur
   für das Wartungsfenster beschreibbar machen; ebenfalls Root.
3. **Startsperre bei verändertem Stand:** umgesetzt 13.12. (DECISIONS): `ExecStartPre` mit
   `scripts/betriebsstand_pruefen.py` in `klimacheck-web.service`; der Watchdog startet über denselben Dienst neu.
   Geprüft mit `install/tests/test_betriebsstand.py` (künstliche Repositorys). Im Betrieb wirksam erst nach Übernahme
   nach `main` und Austausch der Nutzerdienstdatei. Verhindert keinen Schreibzugriff, macht ihn vor dem nächsten
   Start sichtbar.
4. **Agentenkonfiguration:** Schreibverbote für den Pfad in den Einstellungen jedes Agentenwerkzeugs (Claude Code:
   `permissions.deny` für `Edit`/`Write` auf `~/dev/klimacheck-main/**`; Codex: Pfad nicht unter den beschreibbaren
   Wurzeln) und die Grenze in `AGENTS.local.md` ausdrücklich nennen. Ergänzt 1–3; allein nicht sicher, weil
   Shell-Befehle die Werkzeugregeln umgehen können.
Empfehlung: 1 oder 2, dazu 3 und 4.
Im Betrieb seit 13.12. auf `main` `053d858` aktiv (Journal „Betriebsstand sauber … 053d858“, HTTP 200); Sicherung der
alten Dienstdatei `klimacheck-web.service.vor-startsperre`.

**Drop-in `60-klimacheck-main.conf` überflüssig (lesend geprüft 13.12., nichts geändert).** Die alte Grundfassung von
`~/.config/systemd/user/klimacheck-web.service` zeigte auf den nicht mehr vorhandenen Ordner `~/dev/klimacheck-1.1`;
wirksam war nur das Drop-in (`klimacheck-web.service.d/60-klimacheck-main.conf`, 1.12.) mit `WorkingDirectory` und
`ExecStart` auf `~/dev/klimacheck-main`. Seit dem Tausch setzt die Grundfassung dieselben Werte;
`systemctl --user show` ergibt mit Drop-in dieselbe `WorkingDirectory`, dasselbe `ExecStart` (gleicher Pfad, nur ohne
Anführungszeichen) und das `ExecStartPre` der Grundfassung, das das Drop-in nicht anfasst. Das Drop-in ist damit
wirkungslos, aber nicht harmlos: Zeigt eine künftige Grundfassung auf einen anderen Worktree, startet das Drop-in
weiter `klimacheck-main`, während die Startsperre den Worktree der Grundfassung prüft. `install/konfiguration.py`
(`dienst_pruefen`) vergleicht nur die Grundfassung und sieht das Drop-in nicht. Vorschlag: Drop-in entfernen
(`daemon-reload`, Neustart im Wartungsfenster); Verweis im Auftrag (Abschnitt Betriebsumstellung) dann nachziehen.

**Belagliste langsam (Messung 13.12., nicht umgesetzt).** `GET /api/materialien/belaege` braucht etwa 0,43 s
Serverzeit, `GET /api/materialien` etwa 0,11 s (in der Testumgebung, im Prozess ohne Netz, 641 Einträge, davon
37 Bodenprofile und 6 eigene Beläge; Median aus 25 Aufrufen; `72e81f6` 0,46 s, `d7b7f9a` 0,43 s; vor `72e81f6` gab es
den Aufruf nicht). Beim Öffnen von Maßnahmen → Belag kommt er zur Netzzeit hinzu. Offen: untersuchen, wohin die Zeit
geht (Profil des Aufrufs), und ob eine Zwischenspeicherung der Zuweisbarkeitsprüfung je Materialstand (Revision der
Bibliothek) hilft.

**Prüfungen nach einem Wartungsfenster.** Statische Dateien wie `/materialeditor.js` liefert der Server nur nach
Anmeldung aus (`web/klimacheck_web/server.py:476`, Liste der offenen Pfade); ein `curl` ohne Sitzung zählt deshalb 0.
Code-Prüfungen künftig über die Datei im Worktree (`grep -c … ~/dev/klimacheck-main/web/klimacheck_web/static/…`) oder
über einen Pfad ohne Anmeldepflicht.

## Härtung Zugang und Protokoll (13.12.2026, Arbeitsstand)

Umgesetzt, nicht committet (Projektleiter 13.12., [DECISIONS](DECISIONS.md)):
- `/kartenwerte.js` nicht mehr ohne Anmeldung; FastAPI-Dokumentation (`/docs`, `/redoc`, `/openapi.json`) aus;
  `/api/admin/session` ohne `eingerichtet`. Tests: `web/tests/test_haertung.py`.
- Adminpasswort nur als Hash (`KC_ADMIN_PASSWORT_HASH`), Sitzungen nur mit `KC_SITZUNG_SCHLUESSEL` (≥ 32 Zeichen);
  kein Rückfall auf ein Klartextpasswort. Fehlt einer oder ist ungültig, bricht `web/starten.sh` ab (DE/EN, nur
  der Name). `scripts/umgebung_bereitschaft.py` meldet beide als ok/nicht ok, ohne Werte. Eine Neuinstallation
  startet erst nach `scripts/geheimnisse.py adminpasswort --schreiben` (Installer-Werkzeug „adminpasswort“).
- Watchdog prüft öffentlich `/api/sprache/de` (Anfang des Katalogs, gzip, höchstens 4 KiB gelesen) statt
  `/api/admin/session`; lokal bleibt `/api/admin/session`. Vorbereitung einer Cloudflare-Access-Regel vor `/admin`
  und `/api/admin/*`, die der Projektleiter selbst einrichtet ([Anleitung](docs/web/de/netzbetrieb.md#adminbereich-hinter-cloudflare-access)).
  Wirksam erst nach Neuinstallation des Watchdogs (`install/watchdog_einrichten.py`).
- Zugriffsprotokoll als Sicherheitsspur in eigener Datei `KC_ZUGRIFFSPROTOKOLL` (Vorgabe `zugriffe.log` neben
  `KC_PROTOKOLL`), tägliche Rotation, 14 Tage, nicht mehr im Journal; in den Datenschutzhinweisen DE/EN mit Zweck
  und Frist (neue Prüfsumme, also erneute Kenntnisnahme). Admin-Anmeldungen (`admin_angemeldet`) und je Minute ein
  Sammeleintrag `anmeldeversuche` (Fehlversuche, Sperren, 429) in `KC_PROTOKOLL`, ohne Adresse und Login.

Datenschutzhinweise DE/EN überarbeitet (Projektleiter 13.12., vor der Betriebsumstellung, Freigabe des DE-Texts
ausstehend): Zweck mit Beteiligungsprojekten; keine Verweise auf den Prüfvermerk mehr; Datenkategorien mit
Speicherdauer, Cookies mit Name, Zweck und Dauer, Empfänger Cloudflare; keine internen Felder.
- **Löschlauf** (`klimacheck_web/loeschlauf.py`, Tests `web/tests/test_loeschlauf.py` mit künstlich gealterten
  Einträgen): beim Start und täglich, nur im Betrieb (`KC_LOESCHLAUF=1` aus `web/starten.sh`). Einträge mit Login im
  Aktionsprotokoll (Anmeldungen, Kenntnisnahmen, Meldungen mit Login) 90 Tage nach der letzten Anmeldung des
  Zugangs; Besuchsverlauf 90 Tage auch ohne Aufruf; Zugriffsprotokoll 14 Tage. Eintrag `loeschlauf` nur mit
  Anzahlen; Fehler im Journal und in der Admin-Übersicht (`/api/admin/praesenz`, `msg.cleanup.failed`). Das
  Aktionsprotokoll wird unter Dateisperre ausgetauscht; `Speicher.protokolliere` sperrt ebenso und öffnet neu,
  wenn die Datei ausgetauscht wurde. Anmeldungen und Kenntnisnahmen tragen Zugangskennung und Login, Admin-Änderungen
  am Expertenrecht nur noch die Kennung.
- **Sprachcookie `kc_sprache2`** nur nach aktivem Umstellen (`sprache.js`, `merken`); sonst Browsersprache, im
  Browser auf jeder Seite und im Server über `Accept-Language` (`server._browsersprache`). Nacharbeit (Muster
  `kc_nutzer` → `kc_zugang2`): das alte, auch ohne Umstellen gesetzte `kc_sprache` wirkt nicht mehr; der Server
  löscht es bei der nächsten Anfrage (`server.alte_cookies_loeschen`, auch bei Abweisungen), `sprache.js` entfernt
  die alte lokale Ablage. Tests `web/tests/test_sprachcookie.py`, `web/tests/test_anmeldesprache_ui.js`.
- **Sicherungen mit personenbezogenen Daten: 30 Tage** (Nacharbeit 13.12.). Nur in `sicherungen/` neben der
  gesicherten Datei, je Sicherung `<UTC-Zeit>-<anlass>/` mit `SHA256SUMS` (`klimacheck_web/sicherungen.py`); der
  Löschlauf löscht sie nach 30 Tagen (Orte aus Zugangs-, Profil-, Protokoll-, Zugriffsprotokoll- und
  Umgebungsdatei; `starten.sh` exportiert `KC_UMGEBUNG`). `geheimnisse.py`, `umgebung_bereinigen.py`,
  `profildatei_umstellen.py` und der Installationsassistent sichern dorthin; `scripts/sicherung.py` sichert im
  Wartungsfenster, zeigt den Bestand (ohne Inhalte) und sammelt alte Kopien ein. Datenschutzhinweise DE/EN mit
  Zeile „Sicherungen“. Runbook im Auftrag: Schritt 3 (Sicherung, erster Löschlauf mit Zählung, erwartet 0),
  Schritt 9 (Rückweg in 30 Tagen), Schritt 10 (alte Kopien einsammeln). Bestand 13.12. (nur Namen, Größen, Daten):
  in `~/.config/klimacheck/` 7 Kopien `*.vor-*`/`*.modell1-*` (Zugangsdateien, Profildatei, Umgebungsdateien,
  Zugangsplan, 21.11.–13.12.) und der Ordner `sicherung-testspuren-20261213T092159Z/` (Zugangsdatei, Protokoll);
  sonst keine Kopien mit Logins in den KlimaCheck-Orten.
- **Prüfvermerk intern:** `docs/intern/datenschutz-pruefvermerk.md` (verschoben), nachgeführt. Ausschlussliste
  `docs/veroeffentlichung-ausschluss.txt`; `scripts/pruefe_dokumentation.py` meldet Verweise aus veröffentlichten
  Dateien auf Ausgeschlossenes (Test `core/tests/test_veroeffentlichung.py`).
- Vormerkungen im Auftrag (internes Archiv):
  Lebenszyklus der Zugänge mit Benachrichtigung und Pflicht-Admin-Adresse, Mailversand (hal2 hat keinen),
  Cloudflare Access in den Hinweisen erst nach Einrichtung, getrennte Admin-Konten als späteres Thema.

Befund Journal hal2 (lesend 13.12.2026): `/etc/systemd/journald.conf.d/size.conf` setzt `SystemMaxUse=25M` und
`SystemMaxFileSize=2M`, eine Zeitgrenze (`MaxRetentionSec`) gibt es nicht; die Frist ergibt sich aus der Größe,
ältester Eintrag heute 09:35. `ForwardToSyslog=yes` greift nicht: rsyslog ist inaktiv, `/var/log/syslog` gibt es
nicht. Zugriffszeilen vor der Umstellung liegen also nur im Journal und fallen derzeit binnen eines Tages heraus.

Beleg Journal (Nacharbeit 13.12.2026, nur Zählungen): Der Betrieb läuft noch mit `053d858` (vor der Umstellung).
Seit dem Dienststart 11:25:48 schrieb `klimacheck-web.service` 2554 Zeilen, davon 2539 uvicorn-Zugriffszeilen mit
Absenderadresse; Logins: keine (eine Zugriffszeile auf den Pfad `/anmelden`, ohne Query); keine Tracebacks. Der
Watchdog (1947 Zeilen) schreibt nur Zustand und Last, ohne Adressen und Logins. cloudflared (102 Zeilen) nennt nur
127.0.0.1 und Cloudflare-Edge-Adressen (`2606:4700:…`), keine Absenderadressen und keine Logins, aber bei
Fehlschlägen die Ziel-URL mit der pseudonymen Besuchskennung `besuch=` (16 Zeilen, nur bei Dienstneustarts; behoben
in der Nacharbeit Besuchskennung, siehe unten). Für den
neuen Code belegt `web/tests/test_journal.py`, dass der über `web/starten.sh` gestartete Server mit Anfragen über
`X-Forwarded-For`, Anmeldungen, Fehlversuchen und unbekannten Pfaden weder Absenderadresse noch Login noch
Zugriffszeilen ausgibt; alle Zugriffe stehen nur im Zugriffsprotokoll. Wirksam mit der Betriebsumstellung. Eine
Zeitgrenze im systemweiten journald hat der Projektleiter gesetzt (`MaxRetentionSec=14day` in
`/etc/systemd/journald.conf.d/klimacheck-frist.conf`, gelesen 13.12.2026 ohne sudo).

Nacharbeit Besuchskennung (13.12.2026): `profile.js` schickte die Besuchskennung alle 20 s als `?besuch=` an
`/api/profil`; das Zugriffsprotokoll schrieb den Pfad mit Query, also Kennung neben IP-Adresse, und cloudflared nennt
bei Fehlschlägen die Ziel-URL. Suche über `static/*.js`, `*.html` und `server.py`: außerdem der Login in
`GET /api/admin/lernpfad/zugang?profil=…&login=…` (Lernpfad-Editor); sonst nur Auswahlwerte (Standort, Fall,
Szenario, Anzahl), keine Kennungen, Tokens oder Logins. Umgestellt: Besuchskennung als Kopfzeile `X-KC-Besuch`, die
Query wirkt nicht mehr; Lernpfadprüfung als `POST` mit Rumpf; das Zugriffsprotokoll schreibt grundsätzlich nur den
Pfad ohne Query. Datenschutzhinweise: „aufgerufener Pfad ohne Parameter“. Die Bereitschaftsprüfung meldet eine
fehlende journald-Zeitgrenze als Hinweis. Tests `test_haertung` (Zugriffsprotokoll, Suche über die Oberfläche),
`test_zugaenge_regeln`, `test_journal` (echter Prozess: kein Login, kein `?` im Zugriffsprotokoll), `test_benutzer`,
`test_profile_ui.js`, `install/tests/test_umgebung_altzeilen.py`.

Befund (Projektleiter, 13.12.2026): Die Prüfung im Journal des Betriebs ergab heute 4925 Anfragen, davon 1273 von
127.0.0.1. Über den Tunnel kommen echte Absenderadressen an, die Bremse zählt je Besucher. Kein Handlungsbedarf bei
der Zählung.

## Nutzerverwaltung Schritt C: Modell 1 und Selbstregistrierung entfallen (13.12.2026, Arbeitsstand)

Umgesetzt, nicht committet (Entscheidungen Projektleiter 13.12., [DECISIONS](DECISIONS.md)):
- Zugangsdatei (`KC_BENUTZER`) nur noch im Zugangsmodell 2. Fehlt sie, liegt sie im Modell 1 vor oder ist sie
  ungültig, bricht `web/starten.sh` mit Datei und Hinweis ab (DE/EN, Exit 2, `benutzer.startpruefung`); kein stiller
  Rückfall auf ein leeres Modell 2 (wie bei `KC_PROFILE`). Zur Laufzeit gilt dasselbe als Sperre für alle außer
  dem Admin. Der Installer legt bei der Ersteinrichtung ausdrücklich eine leere Modell-2-Datei an (0600, nur wenn
  keine vorhanden ist; `konfiguration.zugangsdatei_anlegen`).
- Zugangsdateien von Betrieb und 0.2 vorher lesend über das Feld `version` geprüft: beide Modell 2. Danach
  `scripts/zugaenge_migrieren.py` entfernt (im Stand `fb9106e` abrufbar).
- Entfallen: Tokenanmeldung, Selbstregistrierung (`/api/registrieren`), alte Nutzertabelle
  (`/api/admin/benutzer`, `/token`), Sammelfreigabe von Läufen (`/api/admin/freigaben`, `freigaben.js`),
  Selbstlöschung (`DELETE /api/zugang` antwortet 403 `msg.access.managed_by_admin`), Direktlink `#token=`
  (`anmeldelink.js`, Doku), Akteur „lan“, Modell-1-Zweige in `server.py`/`benutzer.py`, verwaiste Sprachschlüssel
  (u. a. `ui.login.lan_key_*`, `ui.admin.user.*`, `ui.sharing.*`, `cli.migrate.*`).
- Die Anmeldebremse (10 Fehlversuche je Absender und Minute) gilt für jede Anmeldung.
- Allgemeine Regeln der Modell-1-Tests nach Modell 2 übertragen (`web/tests/test_zugaenge_regeln.py`), danach die
  Modell-1-Tests entfernt; `test_benutzer.py` prüft nur noch Profilabfrage sowie Präsenz und Verlauf im Browser.
  Schritt C selbst: `web/tests/test_ohne_modell1.py`, Installer: `install/tests/test_zugangsdatei.py`.
- Datenschutzhinweise an Modell 2 angepasst; die Prüfsumme der Hinweise ändert sich, deshalb fragt KlimaCheck jeden
  Zugang einmal neu nach der Kenntnisnahme.

Später, eigener Schritt: dynamisch zusammengesetzte Sprachschlüssel-Familien (etwa `ui.admin.` + Endung in
`admin.html`/`benutzer.js`, `cli.<werkzeug>.` in den CLI-Skripten, `figure.*` aus `static/groessen/*.svg`,
`resource.*`) ausdrücklich anmelden, dann ein Test auf verwaiste Schlüssel. Der Bericht vom 13.12. ergab ohne
Anmeldung 190 Meldungen, meist Fehlmeldungen; erst mit angemeldeten Familien ist ein Test zuverlässig.

## Historische Release-Vorbereitung 0.2.0 (Stand 13.12.2026)

**0.1.0, wie veröffentlicht (Angaben Projektleiter 13.12.):** Versions-DOI `10.5281/zenodo.24750415`, Konzept-DOI
`10.5281/zenodo.24750414`; Creators in dieser Reihenfolge Ammoneit, Reudenbach; Dateien `KlimaCheck-0.1.0-Zenodo.zip`
und `KlimaCheck-0.1.0-Zenodo.zip.sha256`; Bezüge „identisch mit“ GitHub-Release `v0.1.0` und „setzt voraus“ PALM
25.10.1; Lizenzen AGPL-3.0-or-later und CC BY 4.0.

**Befund (lesend, 13.12.):** Ein Skript, das das 0.1.0-Archiv baut, gibt es in diesem Repository nicht, auch nicht im
Zweig `archiv/public-release-bereinigung` (`a07dad1`) und nicht im git-Verlauf aller Zweige (Suche nach
`Zenodo.zip`, `zenodo` in `*.sh`/`*.py`). Das Archiv entstand laut Abgleich (internes Archiv) aus der
Veröffentlichungskopie `klimacheck-public` (`d6917b5`), außerhalb dieses Repositorys; dort nicht gelesen (keine
Freigabe). Ein Tag `v0.1.0` fehlt hier (vorhanden: `v0.8-frozen`, `v0.9.*`, `v1.0.0`, `v1.0.0-pre1`, historische
Nummern); das GitHub-Release `v0.1.0` liegt im öffentlichen Repository `OGERHub/KlimaCheckPalm`, `origin` dieses
Repositorys ist das Entwicklungsrepository. PALM 25.10.1 = `install/lib.sh` (`PALM_COMMIT d0c15822…`), passt.

**Befund in `klimacheck-public` (lesend, Freigabe Projektleiter 13.12.; nichts geschrieben):** Auch dort gibt es
kein Bauskript. Das Archiv entstand am 04.12.2026 in einer Agentensitzung aus Einmalbefehlen in `/tmp`
(Sitzungsprotokoll `codex-session-01a23db8-…md` im Wurzelordner von `klimacheck-public`, um Zeile 44065); die
Arbeitsordner (`/tmp/klimacheck-r7-*`, `/tmp/klimacheck-pages-*`) und das dort erzeugte `github-release.sh` sind
nicht erhalten. Der Ablauf war:
- **Veröffentlichungskopie:** `klimacheck-public` (ohne Remote, `main` `d6917b5` plus uncommittete Bereinigung) ist
  das interne Arbeitsrepository. Für `OGERHub/KlimaCheckPalm` wurde ein geprüfter Dateibaum mit **neuer Git-Wurzel**
  in einem temporären Klon angelegt (interne Verläufe und Archivzweige werden nicht veröffentlicht; DECISIONS dort
  „Finalisierung von 0.1.0“), der Commit `020dd78` (datierte Methodenberichte) nach `main` gepusht, darauf Tag
  `v0.1.0` und GitHub-Release mit `Release-Notiz.md` und den beiden Dateien als Assets (zuvor mit simulierter
  `gh`-CLI geprüft: Tag-Zuordnung, Upload, Download-Vergleich).
- **Archiv:** Aufbau in einem Stage-Ordner, im ZIP unter dem Präfix `KlimaCheck-0.1.0/`, 33 Dateien, 31 MiB:
  `Software/KlimaCheck-0.1.0-Quellcode.tar.gz` (`git archive --format=tar.gz --prefix=KlimaCheck-0.1.0/` des
  veröffentlichten Commits; der Commit steht im tar-Kopf und wurde geprüft), `Methodenberichte/` (beide PDFs und
  `PDF-Quellen.json`, Prüfsummen gegen das Manifest), `Beispiele/` (vorberechnetes Steinmühle-Lernpaar, synthetischer
  Testhof), `Belege/` (ausgewählte Prüfbelege), `Online-Demo/`, `README.md` (Archivbeschreibung mit Commit) und
  `SHA256SUMS` über alle Dateien. Danach ZIP-Prüfung (`testzip`, jede Prüfsumme aus `SHA256SUMS` gegen den
  ZIP-Inhalt, keine Entwurfs-PDFs) und `KlimaCheck-0.1.0-Zenodo.zip.sha256` im Format von `sha256sum`.
- **Bausteine, die es als Skript gibt:** `docs/methodenbericht/scripts/berichte_bauen.py` (PDFs),
  `docs/methodenbericht/scripts/lernpaar_packen.py` (portables Lernpaar) — beide auch hier; `scripts/demo_daten.py`
  (Online-Demo) nur in `klimacheck-public`. Die Methodenberichte liegen hier noch als Entwurfs-PDFs vor.
- Folgerung für 0.2.0: Den Archivbau diesmal als versioniertes Skript anlegen (Stage, `SHA256SUMS`, ZIP, `.sha256`,
  Prüfungen wie oben), damit er wiederholbar ist; Entscheidung des Projektleiters, ob Beispiele, Belege und
  Online-Demo wieder hineingehören und ob die Methodenberichte für 0.2.0 neu gebaut und datiert werden.

**`CITATION.cff` (vorhanden):** passt zu Titel, Version 0.1.0, Versions-DOI, Reihenfolge und ORCID der beiden Autoren,
AGPL-3.0-or-later und `repository-code` `OGERHub/KlimaCheckPalm`. Es fehlen gegenüber dem Zenodo-Eintrag: CC BY 4.0
(nur eine Lizenz eingetragen; CFF erlaubt eine Liste), die Konzept-DOI (unter `identifiers`), `date-released` und der
Bezug auf PALM 25.10.1 (`references`). Für 0.2.0 sind `version`, `doi` und `date-released` zu ändern.

**Ablauf 0.2.0 (alle git-, GitHub- und Zenodo-Schritte führt der Projektleiter aus):**
1. Inhalt festlegen: Stand von `main` nach Abschluss der Nutzerverwaltung, volle Suite grün,
   `scripts/pruefe_dokumentation.py` ohne Befund; `CHANGELOG.md` Abschnitt 0.2.0 von „in Entwicklung“ auf
   „veröffentlicht“ mit Datum; `version.py` steht schon auf 0.2.0.
2. `CITATION.cff` im Release-Schritt nachführen (Projektleiter 13.12.: nicht vorher): `version: "0.2.0"`, `date-released`, `license` als Liste (AGPL-3.0-or-later,
   CC-BY-4.0), `identifiers` mit Konzept-DOI `10.5281/zenodo.24750414`, `references` auf PALM 25.10.1. Die neue
   Versions-DOI erst eintragen, wenn Zenodo sie reserviert hat (Schritt 5), dann in `CITATION.cff`, `README.md` und
   CHANGELOG.
3. Veröffentlichungskopie: geprüften Dateibaum für `OGERHub/KlimaCheckPalm` zusammenstellen (ohne interne
   Unterlagen, Sitzungsprotokolle, Archivzweige; Prüfung auf Rechnerpfade und Zugangsdaten wie für 0.1.0). **Nicht
   hinein** gehört alles aus `docs/veroeffentlichung-ausschluss.txt` (derzeit `docs/intern/` mit dem
   Datenschutz-Prüfvermerk); `scripts/pruefe_dokumentation.py` muss ohne Befund sein, dann verweist keine
   veröffentlichte Datei dorthin. Der Prüfvermerk liegt heute noch veröffentlicht unter
   `docs/web/de/datenschutz-pruefvermerk.md` in `main` von `OGERHub/KlimaCheckPalm` (`020dd78`, verlinkt aus
   `docs/web/README.md`), im 0.1.0-Archiv auf Zenodo (unveränderlich) und in `klimacheck-public` (versioniert,
   verlinkt aus `docs/web/README.md`; zusätzlich erwähnt im unversionierten `report.md`). Im Commit für 0.2.0
   entfernen; er bleibt im Verlauf von `020dd78` sichtbar:

   ```bash
   git clone https://github.com/OGERHub/KlimaCheckPalm.git ~/dev/KlimaCheckPalm-0.2.0
   cd ~/dev/KlimaCheckPalm-0.2.0
   git rm docs/web/de/datenschutz-pruefvermerk.md
   sed -i '/de\/datenschutz-pruefvermerk\.md/d' docs/web/README.md
   git diff docs/web/README.md                                    # Sichtprüfung: sed löscht ganze Zeilen
   git add docs/web/README.md
   grep -rn "datenschutz-pruefvermerk" --exclude-dir=.git .     # erwartet: keine Ausgabe
   ```

   Danach den übrigen 0.2.0-Stand darüberlegen und zusammen committen (Schritt 3/4). In `klimacheck-public`:

   ```bash
   cd ~/dev/klimacheck-public
   git rm docs/web/de/datenschutz-pruefvermerk.md
   sed -i '/de\/datenschutz-pruefvermerk\.md/d' docs/web/README.md
   git diff docs/web/README.md                                    # Sichtprüfung: sed löscht ganze Zeilen
   git add docs/web/README.md
   ```

   `sed` löscht jede ganze Zeile, die den Pfad enthält. Steht der Verweis in einer Zeile mit anderem Inhalt (etwa
   einer Aufzählung über mehrere Dateien), fehlt nach dem Befehl auch dieser Inhalt; deshalb vor dem `git add` das
   `git diff` lesen und die Zeile gegebenenfalls von Hand wiederherstellen. Anders als
   0.1.0 (neue Wurzel) setzt 0.2.0 auf dem veröffentlichten Verlauf auf: ein neuer Commit auf `main` des öffentlichen
   Repositorys über `020dd78`, nicht ein zweiter Neuanfang. Ob dafür wieder `klimacheck-public` als Zwischenstand
   dient, entscheidet der Projektleiter.
4. Tag `v0.2.0` auf diesem Commit im öffentlichen Repository, GitHub-Release `v0.2.0` mit Release-Notiz und den beiden
   Archivdateien als Assets (wie 0.1.0).
5. Zenodo: im 0.1.0-Eintrag **New version** wählen (gleiche Konzept-DOI), dort **Reserve DOI** für die neue
   Versions-DOI; Archiv `KlimaCheck-0.2.0-Zenodo.zip` im Aufbau von 0.1.0 bauen (Quellcode per `git archive` des
   Tags als `Software/KlimaCheck-0.2.0-Quellcode.tar.gz`, Methodenberichte, gegebenenfalls Beispiele, Belege, Demo,
   `README.md`, `SHA256SUMS`; Präfix `KlimaCheck-0.2.0/`) und `sha256sum KlimaCheck-0.2.0-Zenodo.zip >
   KlimaCheck-0.2.0-Zenodo.zip.sha256`. Die alten Dateien aus der neuen
   Version entfernen, die beiden neuen hochladen.
6. Zu ändernde Felder: Version `0.2.0`; Publication date; Bezug „identisch mit“ auf das GitHub-Release `v0.2.0`
   (statt `v0.1.0`); Beschreibung/Notes mit den Änderungen aus CHANGELOG 0.2.0 (Nutzerverwaltung: nur Zugänge mit
   Login, Zugangsmodell 2, kein aktives Profil). Unverändert prüfen: Creators Ammoneit, Reudenbach (Reihenfolge), beide
   Lizenzen, „setzt voraus“ PALM 25.10.1 (nur ändern, falls 0.2.0 eine andere PALM-Version voraussetzt).
7. Vor **Publish**: Prüfsumme der hochgeladenen Datei mit der `.sha256` vergleichen, Vorschau prüfen. Danach die
   reservierte DOI in `CITATION.cff`, `README.md` und CHANGELOG committen (Schritt 2).

## Nutzerverwaltung Schritt 2: eigene Profildatei für 0.2 (13.12.2026, Arbeitsstand)

Erster Punkt umgesetzt (Projektleiter, 13.12.): `umgebung-0.2.sh` setzt `KC_PROFILE` auf
`~/.config/klimacheck/unterrichtsprofile.entwicklung-0.2.json`, eine Kopie der gemeinsamen Profildatei (Prüfsummen
beim Anlegen gleich); 0.2 läuft damit auf 8011. Alle Lese- und Schreibwege gehen über `server.profil_speicher()`.
Nachweis in künstlicher Umgebung: `ProfilAPI.test_kc_profile_eigene_kopie_gemeinsame_datei_unberuehrt`
(`web/tests/test_profile.py`): gelesen wird die Kopie (`datei` in `GET /api/admin/profile`), eine gespeicherte
Profiländerung steht nur in der Kopie, die gemeinsame Datei bleibt Byte für Byte gleich. Ab jetzt laufen Profile von
Betrieb und 0.2 auseinander.
Erledigt mit Schritt B (13.12.): Eine fehlende Profildatei bricht den Start ab, ebenso eine mit `aktiv`; kein
Rückfall auf die eingebaute Vorlage mehr. Offen bleibt: `umgebung_ableiten.sh` mit `ERSETZEN=1`
verliert `KC_PROFILE` wie `KC_BENUTZER` (Auftrag, Abschnitt Betriebsumstellung).
Reihenfolge (Projektleiter 13.12.): Startsperre (erledigt, `053d858`), dann Schritt A „Modus ohne Anmeldung und
LAN-Schlüssel entfallen“ (umgesetzt und committet 13.12., DECISIONS; 0.2 umgestellt: Umgebungsdatei bereinigt, Start auf
127.0.0.1:8011, Prüfungen 403/200/403; Betrieb mit seiner Umstellung, vorher `scripts/umgebung_bereitschaft.py`,
Auftrag Nutzerverwaltung, Betriebsumstellung Schritt 6), dann Schritt C „Modell 1 und Selbstregistrierung entfallen“
(committet 13.12., `b0c0b23`), dann Schritt B „`aktiv` entfällt“ (umgesetzt 13.12., nicht committet, DECISIONS): Admin
ohne „Ansicht als“ erhält in `/api/profil` `profil`, `id`, `lernpfad` als `null` und `profile.RECHNUNG`, Oberfläche
einfach mit Umschalter, Titelleiste „Admin“; Profildatei ohne `aktiv`, fehlend oder mit `aktiv` Startabbruch
(`profile.startpruefung`); `scripts/profildatei_umstellen.py`; Installer `konfiguration.profildatei_anlegen`. Tests:
`web/tests/test_ohne_aktiv.py`. Für 0.2: Kopie unter `KC_PROFILE` mit dem Skript umstellen; für den Betrieb ein
weiterer Umstellungsschritt (Auftrag, Betriebsumstellung).

**Sicherheitsdurchgang nach A und C (Auftrag Projektleiter 13.12., nur lesend, Bericht):**
1. Welche Pfade über den Tunnel ohne Anmeldung erreichbar sind (offene Pfade der Middleware, statische Dateien,
   Sprachdateien, Anmelde- und Datenschutzseiten), mit Begründung je Pfad.
2. Schutz der Admin-Anmeldung: Versuchsbremse (Anzahl, Zeitfenster, Schlüssel der Zählung über `zugang.absender`),
   Cookie (Flags, Signatur, Schlüssel `KC_SITZUNG_SCHLUESSEL`), Sitzungsdauer und Widerruf.
3. Anfrageprotokoll: ob Anmeldeversuche von außen sichtbar sind, nur Zählungen und Zeiträume, keine Adressen oder
   Logins.
4. Ob eine zusätzliche Sperre der Adminpfade auf Cloudflare-Seite (etwa Access-Regel für `/admin`, `/api/admin/*`)
   sinnvoll ist, mit Folgen für Bedienung und Watchdog.

## Nutzerverwaltung Schritt 1: Nutzervorlage plus Abweichungen (12.12.2026, Arbeitsstand)

Arbeitsstand auf `feat/nutzerverwaltung` über `422141c`. Ein Zugang verweist mit `nutzervorlage` auf
ein Profil und trägt `abweichungen` (in Schritt 1 nur Rechte als `{Recht: true/false}`); `zugaenge.zuordnung` bildet
daraus das wirksame Profil. `profil` und `palm_experte` am Zugang entfallen, die Datei im alten Format gilt als
ungültig. Der Expertenmodus ist das Recht `palm_bearbeiten`, nur als Abweichung am Zugang; vergeben kann es nur, wer
es hat. Migration und Prüforakel: `scripts/zugaenge_nutzervorlage.py`.
Geprüft am 12.12.: `web/tests/test_nutzervorlage.py` (19 Tests, nur synthetische Bestände); alle Suiten grün in
einem Klon mit nur Schritt 1. Orakel gegen die Entwicklungskopie der Zugangsdatei mit den Profilen der Umgebung 0.2
(nur gelesen): 12 Zugänge, wirksame Rechte und übrige Felder überall gleich, eine Abweichung `palm_bearbeiten`.
Offen: Betriebsumstellung nach Auftrag (internes Archiv).
Offen, ohne Umsetzung: Betrieb und 0.2 teilen `KC_DATEN/gemeinsam/unterrichtsprofile.json`. Ist diese Datei ungültig
(etwa durch ein Recht, das der Betriebscode nicht kennt), meldet `Profile.lesen` `msg.teaching_profile.file_invalid`;
Zugänge in Modell 2 lesen die Profile bei jeder Anfrage, der Betrieb ist dann für alle Zugänge gesperrt. Schritt 1
schreibt kein solches Recht in Vorlagen (`profile.NUR_AM_ZUGANG`, Test in `web/tests/test_nutzervorlage.py`).

## Nutzerverwaltung Schritt 1a: Profil „offen“ ohne Sonderbehandlung (12.12.2026, Arbeitsstand)

Committet als `422141c` auf `feat/nutzerverwaltung`. Abnahme laut Projektleiter über Tests, keine
Browser-Abnahme im LAN-Betrieb.
Implementiert: `profile.offen` und die Abkürzung in `start_pruefen` entfallen. Jede Anfrage eines Zugangs läuft mit
dem echten Profil durch dieselbe Prüfung, nur der Admin ohne Profil. Die Wegtabelle ist die Modulkonstante
`profile.WEGRECHTE`. Die Laufnotiz verlangt `rechnen`; für Konten in Modell 2 ist das eine Fehlerbehebung, denn sie war
dort mangels Tabelleneintrag gesperrt. Altfälle ohne Webprofil startet nur der Admin. Die Oberfläche erhält kein Feld
`offen` mehr. Ein Batch-Start ohne Namen bricht die Anfrageprüfung nicht mehr ab (vorher Serverfehler, jetzt 422 durch
das Datenmodell); ohne Sonderfall „offen“ hätte das jeden Zugang getroffen.
Geprüft am 12.12. auf diesem Arbeitsstand: `web/tests/test_rechtetabelle.py` (13 Tests); sechs bestehende Tests auf das
entschiedene Verhalten umgestellt (Altfall- und Batch-Altstart nur Admin, Rechenwerte des Profils statt
Speichervorgaben, kein `profile.offen`). Gesamtsuite grün: `web/tests` 469, `core/tests` 257, `site/gemeinsam/tests` 146,
`install/tests` 47, die vier Validierungstests, alle zwölf JS-Tests.

Vorher, als eigener Commit `e1efa46`: sechs seit `0fca640` rote Tests behoben. Lernpfade mit Aktionen öffneten nicht
(`fallformular.js`, seit `6919cd1`); `speicher.zustand` las den Paketkopf zweimal (seit `c69a3f5`); drei Testaufbauten
an geänderte Abläufe angepasst. Am Commit selbst (Klon) Gesamtsuite grün.
Betriebsumstellung siehe Auftrag (internes Archiv).

## Materialbearbeitung für Nutzer freigeben (11.12.2026)

Arbeitsstand auf Basis `cda9e84`: Das separate Profilrecht `materialien_bearbeiten`
(„Eigene Materialien und Profile bearbeiten“) ist unter Administration → Profile → Rechte
zuweisbar. Der Editor nutzt die Nutzerendpunkte statt der Adminpfade. Vorschau, Speichern
und Rücksetzen prüfen das Recht sowie Projekt-/Szenariozugriff; Beobachter bleiben lesend.
Die Originaldatenbank bleibt auch für Admins im Webeditor schreibgeschützt.
Bestehende Betriebsfreigaben wurden nicht geändert; das neue Recht muss dort zugewiesen werden.

## Materialeditor: Systembasis und Nutzerfassungen (11.12.2026)

Arbeitsstand auf Basis `55a6f89`: Die Bibliothek trennt aktuelle Materialien,
Systemvorlagen und eigene Materialien/Anpassungen. Dieselbe stabile ID verbindet
Vorlage und Anpassung; die Nutzerdefinition hat vollständig Vorrang. Namen allein
sind keine Referenz. Eine ausdrücklich neue Kopie erhält eine unabhängige ID.
Vorlagenbezug und „Deine Änderungen gegenüber der Vorlage“ erklären den Unterschied
als Wertevergleich. Systemvorlagen bleiben auch für Admins im Webeditor schreibgeschützt.
Fachliche Systemkorrekturen verlangen eine begründete, quellenbelegte Adminpflege im
versionierten Bestand. Die originale Materialdatenbank ist unverändert gegenüber `55a6f89`.

Speichern ersetzt genau eine `entwurf.json` je Kennung mit Bearbeitungszähler, Zeit,
Autor und Begründung. Es erzeugt keine Hashrevision je Bearbeitung. Alte Hashrevisionen
bleiben lesbar. Neue Materialzuweisungen enthalten die vollständigen gewählten Werte
ohne Revisionshash; der Kern bildet die Prüfsumme beim Auflösen und der Fallbau hält sie
im eingefrorenen Simulationsfall fest. Flüchtige Vorschauprüfsummen sind keine gespeicherten
Bibliotheksrevisionen. Zurücksetzen stellt die aktuelle Systembasis wieder her und bewahrt
den Schreibschutz gegen veraltete Browserstände. Vorhandene Zuweisungen bleiben unverändert.

Geprüft mit künstlichen Standorten: Vorrang bei gleicher ID, unveränderte Originaldatei,
55 Bearbeitungen mit nur einer Arbeitsdatei, Rücknahme, alte Hashstände, unabhängige Kopien,
veraltete Bearbeitungsstände, API-Rechte und Profilübersetzung bis zum PALM-Static.
Der Node-DOM-Test prüft Systemschutz, Nutzerbearbeitung, Vorlagenvergleich und Rücknahme.
API-Prüfungen laufen hier mit ausdrücklich synchroner Endpunktausführung
(`KC_TEST_OHNE_THREADS=1`); eine Browserabnahme im laufenden Server steht aus.
Keine produktiven Materialdaten, Simulationsdateien oder Dienste verändert.
[Vertrag und Bedienung](spec/materialeditor.md)

## Schnittlinie bedienen und Vegetation einordnen (11.12.2026)

Arbeitsstand auf Basis `93aec59`: Vertikale Schnittlinien können im Info-Werkzeug
auf der Modellkarte verschoben werden. Die Auswahl rastet auf gespeicherten Positionen
ein; erst beim Loslassen lädt der neue Schnitt. Escape, Zeigerabbruch und eine zwischenzeitliche
Aktualisierung stellen die vorige Position wieder her. Kartenverschieben und aktive
Objekt-/Maßnahmenwerkzeuge behalten ihre Bedienung.

Eine zuschaltbare Überlagerung zeichnet positive gespeicherte Blatt- und Astflächen auf
ihrem eigenen Gitter. Bodenbewuchs kommt als Geländelinie aus dem eingefrorenen INPUT-Static;
eine Wuchshöhe wird daraus nicht angenommen. Zeit und Mittelungsart werden getrennt ausgewiesen.
Fehlende Vegetationsdaten ergänzen keine künstlichen Kronen und sperren das Ergebnisfeld nicht.

Lesender Rohdatenabgleich am 11.12.2026 mit `kc_liebig_ist_v0_2_0_3`: XZ bei Y = 164,5 m
und YZ bei X = 45,5 m stimmen für Blatt-/Astflächen und Bodenbewuchs mit direkt gelesenen
NetCDF-Daten überein. Dabei wurden die Koordinaten der zugeschnittenen Dateien berücksichtigt.
Komponenten-, API- und Node-Bedientests prüfen Rasterzuordnung, fehlende Daten, beide Zugrichtungen,
Abbruch und Werkzeugschutz. Die API-Tests verwenden hier weiterhin die ausdrücklich synchrone
Endpunktausführung (`KC_TEST_OHNE_THREADS=1`). Die neue Bedienung ist noch nicht im laufenden
Browser abgenommen. Keine Dienste oder Simulationsdaten verändert.
[Bedienung und Grenzen](docs/web/de/anleitung.md#räumliche-schnitte-forschung)

## Gespeicherte Ausgaben im Schnitt erschließen (11.12.2026)

Arbeitsstand auf Basis `2f56330`: `kc_liebig_ist_v0_2_0_3` ist mit
`FERTIG` und Status `done` abgeschlossen. Das eingefrorene Rezept fordert
Ausgabestufe `standard`, nicht `all`. Die bisherige Schnittauswahl zeigte
trotz erweiterter Ausgabe nur fünf fest codierte Luftgrößen.

Die neue Auswahl erschließt alle 41 gespeicherten Volumenfelder dieses
Laufs, davon 39 als Mittelwerte und Blatt-/Astflächen als Momentanwerte.
Alle 41 Schnitte wurden unabhängig gegen direkt gelesene NetCDF-Werte
verglichen, ohne Abweichung. Boden-, Pflanzen- und Strahlungsfelder behalten
ihre Gitter und Mittelungsart. Feldzahl und tatsächliche Ausgabestufe werden
angezeigt. Das erschließt keine im alten Rezept nicht angeforderten `all`-Felder.

107 Komponenten-, Sprach-, Werkzeug- und API-Tests bestanden; die drei
API-Tests liefen mit ausdrücklich synchroner Endpunktausführung im
Testprozess. Die reguläre AnyIO-Prüfung stößt hier weiter auf ein Zeitlimit.

Zusätzlich korrigiert: Laufprozesse übernehmen die Datenpfade aus ihrer
effektiven Konfiguration. Die bisherige Abschlussablage fiel beim Start
über `--konfig` auf die Benutzer-Standardwurzel zurück; im Ablageprotokoll
scheiterte die Analyse am dort unbekannten Standort. Die erneute Ablage
in der richtigen Datenwurzel steht aus. Die Volumendaten sind im Jobordner
vorhanden. Die Aktivierung der Anzeige im laufenden Server und die
Browserabnahme der erweiterten Auswahl stehen ebenfalls aus.
[Prüfbericht und Grenzen](docs/palm/liebig-ausgabe-abnahme-2026-12-11.md)

## T_mrt-Struktur im Liebig-Lauf geprüft (11.12.2026)

Lesende Diagnose mit `2f56330`: Die kantigen niedrigen T_mrt-Werte um
15:00 Uhr in `kc_liebig_ist_v0_2_0_3` sind bereits in PALMs Rohdaten
vorhanden; Web-Leser und Rohfeld sind exakt gleich. Im auffälligen
Ausschnitt stehen im eingefrorenen Eingabemodell kantige Heckenstreifen
mit 2 und 4 m Höhe. Die niedrigen T_mrt-Werte gehen mit verminderter
kurzwelliger Strahlung einher, nicht mit einer gleich großen Abkühlung
der Luft. Realitätsnähe der Heckenparameter und Einfluss der
Strahlungsdiskretisierung bleiben fachlich zu prüfen. Der Lauf verwendet
`liebig/ist` vom 07.12., nicht den später korrigierten Stand
`palm_liebig_ist`. Keine Änderung der Rechnung und keine empirische
Validierung. [Befund und Beispielwerte](docs/palm/liebig-mrt-struktur-2026-12-11.md)

## LES-Fortsetzung: reguläre Endzeit einhalten (11.12.2026)

Prüfstand auf Basis `ce655af` mit Korrektur im Arbeitsbaum: Der Lauf
`kc_liebig_ist_v0_2_0_3` brach vor dem letzten Abschnitt mit PALM `MSN0005` ab.
Sein reguläres Ende ist 18:00 Uhr, entsprechend 32400 s seit 9:00 Uhr.
Der dynamische Antrieb reicht bis 32400 s; die erzeugte Fortsetzungs-Namelist
verlangte durch den Rundungsaufschlag 32400,001 s. Die Sicherung
`kc_liebig_ist_v0_2_0_3_d3d.017` bei 30600,18 s blieb nach dem Abbruch erhalten.
Zum Zeitpunkt der Abbruchdiagnose war der Lauf nicht vollständig abgenommen.

Der zentrale Namelist-Schreiber begrenzt jetzt jede Fortsetzung auf die
ursprüngliche Endzeit und erhält dabei ihren ursprünglichen Zahlenwert.
Auch ein Überlauf beim Formatieren wird verhindert. Zwischenstände behalten
den nötigen Rundungsaufschlag. Der neue Test reproduziert den Fehler ohne
Korrektur und besteht mit ihr; insgesamt 39 Tests zur Teilrechnung,
Batch-/Warteschlangensteuerung und Pipeline bestanden. Kein erneuter
PALM-Lauf und keine Änderung der vorhandenen Laufdaten durch diese Prüfung.
Die Fortsetzung ist inzwischen erfolgreich abgeschlossen; PALM hat die
Sicherung danach regulär aufgeräumt. Die vollständige Ergebnisabnahme
einschließlich korrekter Ablage bleibt offen, siehe den aktuellen Stand oben.
[Ursache und Fortsetzung](docs/laufverwaltung.md#sicherungspunkte-les-in-teilen)

Der Projektleiter meldet weitgehend funktionierende Browserbedienung;
Farbunterschiede beim Editieren sind teilweise schwer erkennbar. Diese
Rückmeldung ersetzt keine gesonderte Abnahme des Materialeditors.

## Zusammenführung Palm_Liebig (11.12.2026)

Implementiert in `1985a99`, bereits in `main`: R_1 und R_2 sind
Maßnahmenszenarien im bestehenden Projekt `palm_liebig_ist`. Die lesende
Nachprüfung am 11.12.2026 mit diesem Commit bestätigt die vollständige
Datenübernahme: beide Szenariodateien, Projektliste und Manifest entsprechen
der geprüften Lieferung. Basispakete, die bisherigen Bearbeitungsszenarien
und 14 Historienstände sind gemäß ihren ursprünglichen Prüfsummen erhalten.

Beide Szenarien reproduzieren die jeweiligen eigenständigen Modellpakete
in allen verglichenen Standortfeldern außer dem Anzeigenamen exakt.
86 Komponenten- und Installationstests bestanden. Das ist eine technische
Paritätsprüfung, keine empirische Validierung und kein PALM-Rechenlauf.
[Prüfbericht und Bedienung](docs/palm/palm-liebig-zusammenfuehrung-2026-12-11.md)

## Geführte Ablage- und SSH-Einrichtung (11.12.2026)

Mit `853eccc` auf Basis `dee800a` committiert und in `main`: eigener Dialog für den
Ablageplan und konkrete manuelle Server-/Clientschritte, Prüfung der
NFS-Quelle sowie Gegenprobe Web → Rechner → Web → Rechner. Ein hinterlegter
Plan ergänzt die Prüfungen bei getrennten Installations- und Knotenstarts.
Optionale SSH-Vertrauensstellung mit SHA-256-Abgleich des öffentlichen
Hostschlüssels, eigenen Clientprofilen und ausdrücklich gestartetem
Anmeldetest. Jede Anmelderichtung wird gesondert eingerichtet.
[Bedienfolge und Grenzen](docs/installations-netz.md)

Keine produktive Ablage oder Systemkonfiguration verändert; keine privaten
Schlüssel gelesen und keine echte SSH-Verbindung aufgebaut. Prüfstand
11.12.2026 auf Basis `dee800a` mit uncommittierten Änderungen: 93 ausgewählte
Installations-, Netz-, Sprach- und Werkzeugtests bestanden; nach Korrektur der
IPv6-Exportzeile die Netzkomponente nochmals bestanden. Werkzeugvollständigkeit
im isolierten Repositorybestand bestanden. Der ungefilterte Werkzeuglistentest
zählt hier zusätzliche unversionierte Arbeitskopien mit und scheitert daran;
diese Verzeichnisse wurden nicht verändert. Die echte Zweirechnerabnahme
bleibt offen.

## Installationsverwaltung (10.12.2026)

Mit `dee800a` implementiert und in `main`: eine Terminalverwaltung mit
Planvorschau, expliziter Ausführung, Journal, Sperre und Wiederaufnahme
implementiert. Sie nutzt mit dem klassischen Installer einen gemeinsamen
Schrittplan. Komponentenprüfung ist vom Datenmanifest und Gesamttest getrennt;
abgeleitete PALM-Optionen bleiben beim Umgebungsschreiben erhalten.
Benutzerdienste werden vor Einzelaktionen der ausgewählten Umgebung zugeordnet.
Analyse, Bedienung und Grenzen: [Installationsanalyse](docs/installationsanalyse.md).

Die ursprüngliche Prüfung erfolgte auf Basis `50ebab7` mit damals noch
uncommittierten Änderungen. Die Prüfung
verwendet künstliche Pfade und Ersatzprogramme. Keine echte Installation,
Dienstumstellung oder PALM-Rechnung und keine Bearbeitung produktiver Modelle.
Prüfstand 10.12.2026, Basiscommit `50ebab7` mit uncommittierten Änderungen:
75 Installations-, Ableitungs-, Sprach- und Werkzeugtests bestanden,
einschließlich Öffnen/Beenden der Oberfläche in einem Pseudoterminal.
Dies ersetzt keine Neuinstallations- oder Betriebsabnahme.

## Material- und Profileditor (10.12.2026)

Im Modellbau ist **Materialien, Profile und Gebäude** implementiert:
gemeinsame Bibliothek, eigene unveränderliche Revisionen, Quellen je
Eigenschaft, Materialreferenzen und Schichten, Vorschau und explizite
Szenariozuweisung. Bodenprofile erhalten den Belag; Wand-/Dachprofile und
Gebäudehöhe/-typ werden über die bestehenden Maßnahmen bearbeitet.
Referenzierte Stoffrevisionen und zugewiesene Werte bleiben eingefroren.
Bibliotheksschreiben benötigt Adminrechte; die bestehenden Projekt-,
Szenario- und Unterrichtsrechte gelten für Zuweisungen weiter.
Vertrag, Bedienung und Prüfkommandos: [Materialeditor](spec/materialeditor.md).

Die Komponententests verwenden künstliche Standorte. Reguläre ASGI-Aufrufe
liefen in dieser Arbeitsumgebung in ein Zeitlimit; die zusätzliche Prüfung
mit synchronen Handlern im Testprozess ist getrennt ausgewiesen. Chrome
scheitert hier beim Start mit `setsockopt: Operation not permitted`;
die Browserabnahme bleibt offen. Kein produktiver Datenbestand wurde
bearbeitet und kein Dienst umgestellt.

Prüfstand 10.12.2026, Basiscommit `c69a3f5` mit den uncommittierten
Editoränderungen: 42 betroffene Kernprüfungen und 12 Editor-/API-Prüfungen
bestanden; letztere mit `KC_TEST_OHNE_THREADS=1`. JavaScript-Syntax,
DOM-Testdouble für Editorbedienung und bestehende Profil-UI-Prüfungen
bestanden. Das ist keine Browserabnahme und kein PALM-Rechenlauf.

## Belagsauswahl im Modell (09.12.2026, Arbeitsstand)

Die Webauswahl führt zusätzlich zum Systemkatalog sämtliche Bodensätze des
geladenen Standortpakets auf: Oberflächen mit Bodenprofil und einfache
Flächenvegetation. Das Infofenster zeigt deren gespeicherte Parameter und
Schichten. Neue Maßnahmen unterscheiden `paket:<Code>` und `katalog:<Code>`;
vorhandene Maßnahmen mit Materialnamen bleiben lesbar. Keine Änderung der
Materialwerte oder Import weiterer Datenbankeinträge. Dieser Arbeitsstand ist
auf Anweisung des Projektleiters ohne weiteren Testlauf abgeschlossen und
nicht als geprüft freigegeben. Einzelheiten:
[Standortpaket](spec/standortpaket.md).

## PALM-Konfiguration und Ausgabekatalog (06.12.2026)

Zweig `feat/palm-konfiguration` nach [ADR 0006](docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md); Inventar
[Wo KlimaCheck selbst Physik macht](docs/palm/eigene-physik.md); `canopy_drag_coeff` 0,15.
Übergabe mit Parallelbetrieb 0.1/0.2, PALM-Befunden und revidiertem Umsetzungsplan:
Übergabe PALM-Konfiguration (internes Archiv).

Erledigt (06./07.12.2026): PALM-Katalog `core/klimacheck_core/palm_katalog.json` aus der PALM-Dokumentationsdatenbank
(`scripts/palm_katalog_erzeugen.py`); Ausgabestufen minimal, standard, all mit Beleg je Größe
(`palm_ausgabe.py`), im Fallbau aufgelöst (`output_level`, Auslassungen im Bauprotokoll); Ausgabeintervall
Vorgabe 1 h; Standardfälle `school_lab`, `urban_adaptation`, `forest_stand`, `expert`
(`standardfaelle.py`), wählbar im Simulationsassistenten; Einzelbericht mit Grenzen zum Pflanzenmodell.

Ausgabetest Steinmühle mit Bäumen (07.12.2026, `gfortran_parallel`): standard und all laufen durch, nachdem
`wdir`/`wdir_10m*` (SIGFPE) und `usm_t_green_<d>` (SIGSEGV) entfernt sind; all läuft auch nachts (1 Uhr) und abends
(21 Uhr) durch; Messwerte in ADR 0006.

0.2 auf `gfortran_parallel` (DECISIONS 07.12.): Vorgabe zentral in `laufzeit.PALM_KONFIG` (`speicher.py`,
`install/konfiguration.py`, `web/README.md`, `restart_test.sh`, `kerne_test.sh`, `burntest.py`); eigene Umgebung
für die Entwicklung neben dem Betrieb mit `install/umgebung_ableiten.sh` (eigene Warteschlange, eigener Jobordner mit abgeleiteter
`.palm.config`, `KC_REPO` auf das 0.2-Repository und `KC_ABARBEITER=0` im Parallelbetrieb). Installer: `02b_palm_parallel.sh`
in `installieren.sh`, MPI-NetCDF-Pakete in `01_systempakete.sh`, `pruefen.sh` und `rauchtest.sh` mit der
Konfiguration aus `laufzeit.py` (`PALM_KONFIG` in `install/lib.sh`). Fehlende PALM-meteo-Patches meldet der
Webserver beim Start und in der Admin-Pipeline (`installationsstand.py`; `palm_meteo_lad_modellgitter.patch` fehlte
vom 25.11. bis 07.12.). Neustart-Test mit `gfortran_parallel` (HumF, 2 × 2 LES-min, 07.12.): beide Teile fertig,
Oberflächenausgabe in beiden Zyklen (`_surf.000.nc` 60–120 s, `_surf.001.nc` 180–240 s).

Meldung an die PALM-Entwickler (noch nicht geschrieben): `usm_t_green` steht in `varlist1` und `varlist2`
(`urban_surface_mod.f90` Z. 1395, 1402), `usm_t_green_<d>` endet mit ungesetztem `iwl` in SIGSEGV; `wdir`/
`wdir_10m*` rufen `atan2(0,0)` auf, mit `-O3`, libmvec und `-ffpe-trap=invalid` SIGFPE.

Materialdatenbank als einzige Quelle der Materialwerte (Schritt 3, 07.12.2026): umgesetzt, siehe ADR 0006
Entscheidung 9; `baumbibliothek.json`, `materialien_palm.json`, `scripts/palm_materialwerte.py` und der lokale
ENVI-met-Teil entfallen.

Danach nach dem revidierten Plan (07.12., Primärtest Liebig, MOF sekundär):
- **Phase 1 (erledigt, `97db13a`):** Blocker in `report_sheet.py`, Zeitbezug der Flächenausgabe (`averaging_interval_surf`, `skip_time_dosurf`, `skip_time_dosurf_av`), Auslassung leerer Kronenstrahlung ohne Bäume, `forest_stand`-Filter im Assistenten, `umgebung_ableiten.sh` nach J1 und Gesamttestlauf über alle 25 Module in `web/tests` (397 Tests bestanden).
- **Phase 2 (erledigt):** `ausgabe_test.sh` mit `SZENARIO=...`, J1-`PALM_KONFIG` und `KOMPRESSION=1` (`nccopy -k nc7`); Liebig Ist und `kliebig_sz1` nehmen alle 146 Ausgabeeinträge an; Zuschnitt an echter Ausgabe 4,0 → 0,51 GiB (13,1 %).
- **Phase 3a (erledigt):** Eigenständiges Modul `core/klimacheck_core/zuschnitt.py` mit `core/tests/test_zuschnitt.py` (Horizontal-/Höhenschnitt `relief + 3 * h_max`, `zs_3d`/`zlad` ungeschnitten, NetCDF4-classic `zlib=4`, Manifest `<fall>_ausgabe.json` mit R1-Rand-/Pufferprofilen und `rtm_rad_inswdir_up`-Gebietsmaximum bei unveränderter `<fall>_kern.npy`, Hilfsfunktion `kernmaske_fuer_datei`).
- **Phase 3b (erledigt 07.12.):** `keep_full_domain` (Forschungsschalter, nur im Expertenmodus); Leser `ergebnisse.py`, `report_data.py`, `einzelbericht_nachrechnen.py` mit Kernausschnitt je Datei, `direct_sun` mit Domainmaximum aus dem Manifest; `schnitte.py`, `export.py`, `bericht.py` ohne Änderung; Flächen-, Profil- und Zeitreihendateien nur komprimiert; Zuschnitt in `batch.lauf_block` vor `FERTIG`/`ablegen`, Manifest in der Ablage. Tests: `core/tests` 237, `web/tests` 400 bestanden.
- **Stand 07.12., 19 Uhr:** Liebig Ist `kc_liebig_ist_v0_2_0_1` rechnet in der 0.2-Instanz; Umstellung des Betriebs auf 0.2 (Fast-Forward von `main`) nach dessen Prüfung beschlossen; Reihenfolge und offene Aufgaben in der Übergabe (internes Archiv), Abschnitt „Einstieg“.
- **PALM-Expertenmodus:** Die Freigabe je Zugang ist in Modell 2 implementiert. Die Web-API prüft sie bei Vorbereitung, Bau und Einreihen von Expertenrezepten. Bestehende Zugänge brauchen keine Migration. Die gewünschten Freigaben sind bei der Umstellung im Betrieb zu setzen. [Zugangsverwaltung](docs/web/de/zugaenge.md#verwaltung)
- **Offen:** Phase 4 (Liebig Ist und Szenario mit 0.2 vollständig rechnen, zuschneiden, ablegen, Berichte DE/EN, `einzelbericht_nachrechnen.py`, `lauf_paket.py pruefen`, Karten, Schnitte, QGIS-Export, Vergleichsbericht); Rohformat der parallelen Ausgabe mit `ncdump -k` bestätigen; Iteration 3 (Koordinatenfilter und eigener Leser der Flächenausgabe), Windrichtung aus `u_av`/`v_av`; Phase 5 (Oberfläche, `output_interval_s` außerhalb Expertenmodus, Tickliste, eigene Namelists, VAPOR, Restpunkte).

Offene Aufgaben Ergebnisanzeige (Befund HumF, `kc_humf_ist_1`, 06.12.2026; Gebäude in Modell und Rechnung
zellgenau gleich, 2771 Zellen):

1. **„Karten koppeln“ gleicht Maßstab und Ausschnitt nicht an:** Modellkarte 8 px/m mit 100 m, Ergebniskarte
   etwa 9,8 px/m, unten und rechts abgeschnitten; der Vergleich täuscht verschobene Gebäude vor.
2. **Vorschau-Beschriftung:** Der Zusatz „xy-Schnitt, über höherem Gelände ohne Wert“ hängt an jeder
   Vorschaugröße, auch an der UTCI, die geländefolgend aus `ta_2m*`, `qv_2m*`, `wspeed_10m*`, `bio_mrt*` rechnet
   (`web/klimacheck_web/ergebnisse.py`, `_vorschau_meta`, `_vorschau_feld`).
3. **`theta_xy` über Gelände:** Die feste Schnittebene liegt bei HumF (Relief 4,1 m im Kern) in 4512 Zellen
   außerhalb von Gebäuden im Boden; die Expertengröße Lufttemperatur der Vorschau hat dort keine Werte.
   Geländefolgend wäre `ta_2m*` oder die Maske.

## Zweisprachiger Vergleichsbericht (06.12.2026)

Auf `feat/vergleichsbericht-i18n` erzeugt die Kommandozeile den Bericht
**Basislauf − Szenariolauf** auf Deutsch und Englisch aus denselben JSON-Daten.
Unter **Simulationen vergleichen** öffnet die Schaltfläche **Vergleichsbericht**
den Bericht für A und B in der gewählten Oberflächensprache. Lesezugänge können
vorhandene Berichte öffnen. Der Abruf prüft das Manifest, ältere Berichte bleiben
lesbar. Der Bericht paarte nach Ausgabeindex; seit 28.12.2026 paart er nach Ortszeit
(höchstens 936 s Abstand, ohne Partner keine Kennzahlen) und nennt verschiedene
gerechnete Tage als Hinweis.
[Vergleichsbericht](spec/vergleichsbericht.md)

## Unterricht und Beobachtungen (05.12.2026)

Seit dem Zweig `unterricht-mikroklima` (in `main`) bündelt **Unterricht vorbereiten** Projekt,
Arbeitsablauf, Lernpfad und Kurszugänge. Der Lernpfad **Mikroklima auf der Spur**
führt am Beispiel HumF vom Sensorprotokoll über das Fallrezept zum Vergleich.
Der CSV-Import ist projektgebunden. Vergleichbare Temperaturwerte werden an
gespeicherten Modellzellen und auf der NetCDF-UTC-Zeitachse gegenübergestellt.
[Unterrichtsprofile](docs/web/de/unterrichtsprofile.md#unterricht-vorbereiten)

## OpenData und fachliche Vergleichsprüfungen (05.12.2026)

Arbeitsfassung auf Basis `fa12c05` vor den SoftwareX-Referenzläufen. Der OpenData-Import
unterscheidet leere, fehlgeschlagene, unvollständige und in der Vollständigkeit
unbelegte Quellenantworten. Gerasterte Kernmaße, Abrufstatus und Modellvorgaben
erscheinen im Projektbeleg. In der Herkunftskarte sind Szenariozuweisungen von
der Herkunft der Basis unterscheidbar. Die Ansicht für offene Belagszuweisungen
zeigt die Freiflächen mit Standardbelag im gewählten Szenario und ihre Fläche.
Tagesgangvergleiche prüfen das gespeicherte
Raster. Externe Strahlung wird vor Änderungen am Dynamic Driver auf denselben
UTC-Ursprung geprüft. Der Steinmühle-Import in Hessen war auf der Testinstanz
im Browser erfolgreich. Die Rückkehr aus der Umgebung in die Kernkarte hat
der Projektleiter ebenso wie die Ansicht für offene Belagszuweisungen bestätigt.
Beim Kartieren sind die sechs PALM-Standardbodentypen unabhängig vom Belag setzbar.
Der Projektleiter bestätigte die Auswahl im Browser. Sie steht jetzt auch als eigenes
Kartierwerkzeug zur Verfügung und öffnet die Bodentypenkarte mit Typfarben,
Szenariomarkierung und Typnummern bei ausreichendem Zoom. Beim ersten NRW-Test
lief das frühere Gesamtzeitlimit im LoD2-Schritt ab. Die neue Stillstandsüberwachung
verwendet Fortschrittsmeldungen zu übertragenen Bytes und Verarbeitungsschritten.
Der spätere NRW-Live-Import mit Stillstandsüberwachung war erfolgreich. Beide Landesadapter
können jetzt DGM1 für den Kern samt Rand übernehmen. Der NHN-Bezug ist bis zum Static Driver
mit geprüften Testdaten nachgewiesen. Der NRW-Browserimport `helios2` enthielt DGM1 und
den NHN-Bezug im Paket. Für HumF bestätigte die Prüfung am 05.12.2026 auf
DGM-Codebasis `21f6d05` die Abrufprüfsummen und den NHN-Bezug bis zum temporär
erzeugten Static Driver. Die hessische DGM1-Live-Abnahme steht aus.
Neue OpenData-Projekte können zusätzlich DOM1 übernehmen. In einem bearbeitbaren
Szenario schätzt der gezeichnete Kronenkreis die Höhe eines PALM-Baums über DGM1
außerhalb von LoD2-Gebäuden. Die Live-Abnahme der DOM1-Dienste steht aus.
[Methode und Quellen](docs/opendata-abruf.md#baumhöhe-aus-dem-kronenkreis)
Der NRW-Adapter fragt im Kölner Suchraum optional das amtliche Baumkataster ab.
Beim Live-Import `helios2` lag das Abruffenster südlich des vom Dienst gemeldeten Gebiets.
Die Quelle antwortete mit null Treffern. Der Beleg unterscheidet solche Ausschnitte jetzt als
„Außerhalb des Quellgebiets“. Der NRW-Live-Import `helios3` übernahm am 05.12.2026
38 Kölner Baumpunkte, davon zwei im Auswertekern.
Amtliche Bodenkarten haben noch keinen Importpfad. BFD50/BFD5L für Hessen und BK50 für NRW
sind im Abrufbericht mit den Anforderungen an eine Weiterverarbeitung erfasst. [Abrufvertrag und Abnahme](docs/opendata-abruf.md)

Eigene GeoPackages lassen sich ins Kartenfenster laden. Die Originaldatei wird mit
Herkunft abgelegt. Die zugeschnittenen Punkt-, Linien- und Flächenebenen erscheinen im
Auswertekern. Vorhandene Modellattribute können die Szenariozuweisung vorbelegen.
Der Modellpaketexport bündelt Szenario, NetCDF, Basispaket und Ursprungsdateien mit
einem SHA‑256-Manifest. [GeoPackage und Modellpaket](docs/opendata-abruf.md#geopackage-im-kartenfenster)

Die Objektzuweisung steht bei der gewählten Fläche oder dem Baumpunkt. Für
Belagszuweisungen sind Gebäude, 3D-Vegetation und Unterboden geschützt. Vorhandene
Kölner Baummaße sind für die Zuweisung verfügbar. Die geschützte Importbasis steht
unter `ist`. Eine bearbeitbare Erstkartierung kann als Ist-Zustand bestätigt und
als Vorlage für Maßnahmen kopiert werden. Der Bestätigungsstand wird im ZIP
mitgeführt. GeoPackage, Belag, Bodenprofil, PALM-Baum, Bestätigung und ZIP wurden
gemeinsam mit einer Kopie von `helios3` bis zum lesbaren Static Driver und zur
Prüfsummenkontrolle getestet. Die gemeinsame Browserabnahme steht aus.
[Kartierter Ist-Zustand](docs/opendata-abruf.md#kartierter-ist-zustand)

**Modellbau** steht vor **Szenario** und **Maßnahmen** und bündelt Import,
Objektzuweisung, Ist-Bestätigung und das Tutorial. Beim Aufheben einer Zuweisung
berechnet KlimaCheck das Szenario aus den übrigen Maßnahmen und sichert den
vorherigen Stand als Version. [Modellbau](docs/web/de/anleitung.md#modellbau)
Das Ablaufdiagramm führt von den Standortdaten über die Kartierung und Prüfung
des Bestands in den Modellschritt des Simulationsassistenten. Der Assistent
übernimmt das gewählte Szenario und zeigt bei OpenData seinen Bestätigungsstand.

## Abgleich mit der öffentlichen Fassung (04.12.2026)

Die erste öffentliche Produktversion **0.1.0 ist veröffentlicht**; auf `main`
läuft die Entwicklung von **0.2.0**. Am 04.12.2026 wurden auf Basis `main` (`4cefcd0`) gezielt die
zusätzlichen Funktionen der öffentlichen Fassung `d6917b5` einschließlich
der lokalen Sprachprüfung und Berichtsredaktion abgeglichen; ältere interne Versionsbezeichnungen bleiben in den
datierten Abschnitten unten als Entwicklungsverlauf erhalten.

Die Git-Abstammung, Legacy-Dateien, Architekturentscheidungen, Migrationsinventare
und historischen Prüfnachweise bleiben erhalten. Die Release-Bereinigung wird
nicht pauschal in den Entwicklungsbestand übernommen. Aktuelle Sprachprüfungen
lesen ihre Eingaben direkt aus Code und Katalogen.

Neu gegenüber `4cefcd0` sind insbesondere Projektarchivierung ohne Datenlöschung,
sprachabhängige Betreiberhinweise, ein unabhängig erzeugtes Installationsbeispiel
mit Rauchtest sowie beide Methodenberichte mit geprüftem PDF-Bau. Räumliche
Vergleichsprüfung und Lernpfad-Editor waren bereits in `main` enthalten.

Der Projektleiter hat R5 (Installation auf einem zweiten Rechner) und R8
(Lernzugang in Deutsch und Englisch) am 04.12.2026 bestätigt; 0.1.0 ist veröffentlicht.
Das ersetzt keine Abnahme des getrennten Zwei-Knoten-Betriebs. R7 (Archiv) bleibt offen.

Die historische Betriebsbeschreibung unten ist keine Aussage darüber, ob dieser
Branch bereits auf einem laufenden Dienst eingesetzt wird.

Prüfung des Abgleichs: 587 Python-Tests und acht JavaScript-Tests bestanden,
acht übersprungen; 118 HTTP-/Browsertests und vier unveränderte Betriebstests
hier nicht ausgeführt. Modellkern und Legacy-Dateien bleiben bytegleich zur
Entwicklungsbasis. Umfang, Herkunft und Grenzen stehen im
Abgleichsbericht (internes Archiv).

## Bisher dokumentierter Entwicklungs- und Betriebsstand


Aktueller Stand oben (0.1.0 veröffentlicht, `main` auf 0.2.0 in Entwicklung). Die datierten Abschnitte unten dokumentieren den früheren internen Entwicklungsverlauf (`1.0`/`1.1`). Einzige Stelle für das, was steht, läuft und offen
ist, und für das, was im Repository implementiert ist. Reihenfolge der offenen Punkte nach Absprache mit dem
Projektleiter; Einzelaufgaben in docs/todo-analyse.md (internes Archiv). Regeln: [AGENTS.md](AGENTS.md),
Architektur: [ARCHITECTURE.md](ARCHITECTURE.md), Physik: [SCIENCE.md](SCIENCE.md), Entscheidungen:
[DECISIONS.md](DECISIONS.md). Zusammengeführt am 15.11.2026 aus `docs/arbeitsstand.md` und
`docs/softwarestand.md` (beide jetzt Verweise). Planung eines eigenen Kerns (ruht, nicht aufgegeben):
`legacy/planung-eigener-kern/README.md` (nur im privaten Repository).

## Festlegung 22.11.2026: 1.0 einfrieren, 1.1 mit Trennung von Codes und Sprache

[ADR 0005](docs/adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md). Bis zum Tag `v1.0.0-pre1` nur noch:

1. Branch `kartenfenster` (Kartenfenster, Messpunkte, Bericht mit Laufmappe, Notiz) und Datenschutzbestätigung je
   Fassung testen, committen, nach `main`.
2. KAM-Neuläufe als neue Fälle (Steinmühle Oberfläche und LES mit Messreihe; Liebig `ist` LES `heiss37_still`;
   `kliebig_sz1` LES `heisser_tag`); dabei den Belag-Unterbau-Fix im echten Lauf bestätigen.
3. Berichte nachziehen (`klimacheck_web.ablegen` für fertige Läufe ohne Bericht, `bericht alle --fassung2`).
4. STATE und Aufgabenliste (internes Archiv) auf den echten Stand.
5. Alle Tests grün (Web aus dem Repo-Wurzelordner, Core, UI), dann Tag und Pflegezweig `release/1.0.x`.

Trennung Web/Rechenknoten und Leerprojekt sind Teil von 1.1. Der Branch `betrieb/web-rechenknoten` verbindet Fallbau und Einzelstart mit der dateibasierten Ausführung und Statusmeldung eines Rechenknotens. Der interaktive Installer richtet die Rollen, die gemeinsame Ablagekonfiguration und die Benutzerdienste ein. Die Abnahme auf zwei Rechnern steht aus. [Getrennter Einzelstart](docs/verteilter-betrieb.md#erster-durchstich-einzelstart) · [Installer](install/README.md#getrennter-betrieb) 1.1 im selben Repository mit getrennten Sprachmodulen für Deutsch und Englisch. Der Projektname lautet KlimaCheck. [ADR 0005](docs/adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md)

## OpenData-Webimport und PALM-Forschungsparameter (04.12.2026)

- **OpenData-Import in der Weboberfläche.** Untersuchungsgebiet, Mittelpunkt, Größe
  und Bundesland sind im Web auswählbar. Der Hintergrundimport nutzt die vorhandenen
  Landesadapter für Hessen und NRW. Nach erfolgreicher Prüfung wird ein Standortpaket
  mit Herkunft und Prüfsummen im Projektkatalog sichtbar. Der Paketbau mit vorhandenen
  Steinmühle-Geodaten, der Rasterimport und die Paketprüfsummen wurden geprüft.
  Am 04.12.2026 gelang auf `89d9801` der Live-Import für den Kölner Testausschnitt
  mit LoD2, OSM und ALKIS. Die Paketprüfsummen wurden geprüft. Der Live-Abruf in
  Hessen und die übrige Betriebsabnahme stehen aus.
  [Standortaufbau](site/README.md)
- **Nachkartierung und Umgebung.** Im Entwicklungszweig lassen sich importierte Baumpositionen
  und OSM-/ALKIS-Flächen in der Standortkarte auswählen und im Szenario belegen. Die
  Übersicht zeigt den vorhandenen Rand des Standortpakets um den Auswertekern.
  [Webanleitung](docs/web/de/anleitung.md#standort-aus-offenen-daten-anlegen)
  Die Browserabnahme der Nachkartierung wurde am 04.12.2026 bestätigt.
- **PALM-Parameter für Forschungsläufe.** Das Webformular speichert geprüfte
  Parameter für Gitter, LES-Numerik, Vorlauf, Ausgabe, Strahlung, Boden und
  Kronenwiderstand in Fallrezeptversion 2. Der Testfall erzeugte einen
  PALM-meteo-Treiber mit acht geprüften Bodenfeuchtewerten. Ein kompletter
  PALM-Lauf mit Forschungsparametern steht aus. Der Abgleich mit den PALM-Prüfungen
  PAC0106 bis PAC0108 sichert das Profilmittel bei kürzeren Ausgabeintervallen und
  den Abtastschritt bei kurzen LES-Mittelungsfenstern. Im Entwicklungszweig gibt
  es RANS (`tke-l`, experimentell) mit konstanten Anfangsprofilen und periodischen
  Seitenrändern. Ein PALM-Endlauf über den neuen Rechenweg steht aus.
  In der oberen Werkzeugzeile stehen Fallplanung und Lernpfade nebeneinander.
  Mit **Erweitert** und gültiger Expertenfreigabe erscheint dort auch das Häkchen für den experimentellen PALM-Expertenmodus. Nach dem Eingabebau zeigt das Rezept
  Gitter-, Zeit-, Atmosphären- und Bodenwerte mit ihrer Quelle.
  Die Rechenart steht vor der Parameterauswahl. Kleine Info-Schaltflächen öffnen
  die Erklärungen zu normalen Rechen- und Wetterfeldern und zu Expertenparametern.
  Die Auswahl der offiziellen
  PALM-Referenzen und die getrennte RANS-Abnahme sind dokumentiert.
  [Referenzfälle und RANS](docs/palm/experten-referenzfaelle.md)
  [Fallrezept](spec/fallrezept.md)

Die lokale Prüfung umfasste 102 reguläre Komponententests und zwei JavaScript-Tests.
Die erweiterte Auswahl mit 188 Tests lief hier mit direkter Ausführung der
AnyIO-Worker im Testprozess und ohne Browsertest. Im regulären Testlauf hängt
der AnyIO-Threadstart. Die Sandbox verhindert die Namensauflösung der Geodatenserver
und die lokale MPI-Initialisierung.

## Laufverwaltung 1.1: Warteschlange statt Startskripte (01.12.2026)

Die Admin-Pipeline verwaltet im Einzelrechnerbetrieb wartende Einträge projektübergreifend.
Sie kann pausieren, fortsetzen, umsortieren und Einträge entfernen. Für gebaute oder eingereihte Fälle
kann die Administration einen Start ohne CPU-/RAM-Zulassung vormerken. [Laufverwaltung](docs/laufverwaltung.md#ablauf-eines-laufs)

Seit dem 01.12.2026 läuft `klimacheck-web.service` mit dem
Merge `78fc84a` (vorheriger Dienststand `85bfbf5`). Im Einzelrechnerbetrieb kommen Einzelstarts und Batchfälle in die lokale Warteschlange. Im
getrennten Betrieb bearbeitet der Rechenknoten Aufträge für Fallbau und Einzelstart.

Am 01.12. um 19:15 Uhr MEZ wurde `kc_mof_sapflow_ist_ofl_1` fertig und mit Berichtspaket v4 und
Analyseexport abgelegt. `kc_mof_sapflow_ist_ofl_2` wurde zuvor über die Laufliste abgebrochen. Der MOF-LES
`kc_mof_sapflow_ist_1` lief beim Wechsel des Webservers weiter. Rechenabschluss und Ablage stehen bei ihm aus.

Auf `78fc84a` bestanden am 01.12. die isolierten API-Prüfungen für Anmeldung, Laufübersicht und Berichtsabruf
in Deutsch und Englisch sowie der Node-Test zur Ergebnisoberfläche. Die Betriebsabnahme auf zwei Rechnern steht aus. [Laufverwaltung](docs/laufverwaltung.md) ·
[Getrennter Betrieb](docs/verteilter-betrieb.md) · Historische Übergabe (internes Archiv)

Gleichzeitiges Einreihen und die Übergabe der Prozessdaten beim Start sind durch eine Dateisperre
und gezielte Wiederholungstests abgesichert.

## Einzelbericht 1.1 (Schicht 3)

Die Karten-API prüft vor Zellendifferenzen die gespeicherten Kerngitter. Der API-Test mit synthetischen
NetCDF-Ausgaben prüft gleich liegende, versetzte und gedrehte Gitter sowie abweichende oder fehlende
Raumbezüge. In den Karten wählen Nutzende die Läufe interaktiv.

Schemaversion 4 ergänzt die Laufmappe. Deutsch und Englisch entstehen beim Ablegen aus demselben JSON mit Paketstand, Wetterherkunft, Materialien und Ausgaben. Die vorhandenen Referenzläufe `kc_liebig_ist_3` und `kc_steinmuehle_ist_ofl_3` wurden erneut als Berichtspakete erzeugt und anhand ihrer Manifeste geprüft. [Laufmappe im Berichtsvertrag](spec/run-report.md#laufmappe) · [Referenzläufe](docs/i18n/roadmap-schicht-3.md#folge-ticket--laufmappe)

Stand 23.11.2026, Branch `i18n/einzelbericht`. Schemaversion 3: Oberflächentemperatur, mittlere Strahlungstemperatur, LES-Lufttemperatur 2 m, Θ, Wind und UTCI. Θ, Wind und UTCI laufen über denselben Leser wie die Ergebniskarte (`ergebnisse.feld`) und belegen Herleitung, Eingangsgrößen mit SHA-256 und Zeitachse. Abgenommen mit `kc_liebig_ist_3` (LES) und `kc_steinmuehle_ist_ofl_3` (Oberflächenmodus): unabhängige Nachrechnung aus den NetCDF-Rohdaten ohne Abweichung, DE und EN mit gleichen Zahlen. UTCI ist nicht unabhängig nachgerechnet. [Berichtsvertrag](spec/run-report.md) · Nachrechnung `scripts/einzelbericht_nachrechnen.py`

Beim Ablegen eines fertigen Einzel- oder Batchlaufs entsteht das geprüfte Paket aus JSON, DE-HTML, EN-HTML und Manifest. Webabruf und Ergebnis-ZIP lesen das Paket in der Ablage. Bei einem Berichtsfehler kann die Ablage wiederholt werden. Altberichte bleiben über ihre vorhandenen Pfade abrufbar. [Ablage und Webabruf](spec/run-report.md#bericht-beim-ablegen)

Der QGIS-Analyseexport erzeugt zweisprachige GeoTIFF-Titel, sprachneutrale Bandnamen und eine README in der Oberflächensprache. Messpunkte und Zeitreihen haben englische Datei- und Feldnamen. Mit den beiden Referenzläufen wurden die Raster und der Messpunkt-Layer in QGIS geladen. Die Rechenrichtungen und Zeitzuordnungen sind je Ausgabe dokumentiert. QGIS-Abnahme (internes Archiv) · [Roadmap](docs/i18n/roadmap-schicht-3.md)

## Oberflächensprache 1.1 (Schicht 1)

Stand 08.12.2026 im Zweig `feat/i18n-ui-admin`: Die Textstellen aus dem Audit für Hauptseite,
Fallformular und Administration verwenden die Sprachkataloge. Der Sprachwechsel aktualisiert
offene Assistenten und die dynamischen Admin-Ansichten. [Umfang und Prüfung](docs/i18n/sprachmodul-plan.md#oberfläche-und-administration-08122026)

Stand 23.11.2026 auf `76adfe7` mit lokalen Änderungen. Die Sprachwahl listet die verfügbaren Katalogdateien. Eine weitere Katalogdatei ergänzt die Sprachwahl und die sprachabhängigen Web-API-Abfragen. Fehlende Texte in zusätzlichen Sprachen verwenden den deutschen Katalog. [Sprachdatei ergänzen](docs/i18n/sprachmodul-plan.md#eine-sprache-ergänzen)

DE und EN sind angebunden für den Seitenkopf, markierte Hauptseitentexte und Tooltips, die Anmeldung, das Fallformular und die Feldhilfe. Typvorschläge für Szenarien, Kartenlegenden, der Messpunkt-Leerzustand, die Materialeigenschaften mit Diagrammen und die Laufübersicht beziehen ihre Anzeigetexte aus den Sprachdateien. Der mitgelieferte Lernpfad „Vom Hotspot zur Maßnahme“ verwendet sie für Aufgaben, Abschlusskriterien und Grafikbeschriftungen. In der Verwaltung kommen unter anderem Laufdetails, Ressourcenübersicht, Formulare des zweiten Zugangsmodells und Erklärung zum JSON-Editor hinzu. Die Werkzeugseite übersetzt ihre Bedienelemente. In der Hilfe folgen Navigation und Feldhilfe dem Katalog.

Die nach der Browser-Sichtprüfung bearbeiteten Ausgaben umfassen Vergleichstabellen und Kartenlegenden, Status und Beschriftungen räumlicher Schnitte, Hinweise der Maßnahmenwerkzeuge, Download- und Exportdialoge, den gespeicherten Rezeptstand, Besuchszeiten und die Veröffentlichungsanzeige der Neuigkeiten. Fachtexte zu Größen und Maßnahmen stehen in den Sprachdateien. Die i-Fenster laden sie über `/api/groessen`. Der Hilfegenerator verwendet sie ebenfalls und bindet die SVG-Grafiken mit Sprachwahl ein. In der zweiten Kopfzeile erscheint der Lernpfad bei entsprechender Profilzuweisung. Standort, Projekt, Szenario und Maßnahmen stehen bei der Karte. Das Profil wählt „Untersuchungsgebiet“ oder „Schulhof“. „Simulation planen“ öffnet die mittlere Spalte mit dem Assistenten für das Fallformular. Das Impressum mit Betreiberangaben steht in der Fußzeile.

Am 01.12.2026 wurden belegte direkte Beschriftungen und Meldungen in Kartenfenster, Lernpfad, Wetter- und Ergebnisansicht, Dialogen, Szenarioverwaltung und Laufansicht übertragen. Die von KlimaCheck verfassten Texte der Nutzeroberfläche sollen über Sprachkataloge austauschbar sein. Deutsch und Englisch sind die vorhandenen Fassungen. Englisch genügt für das Admin-Interface. Die Browserabnahme war laut Rückmeldung des Projektleiters am 01.12.2026 positiv. Die automatische Auswahl einer zusätzlichen Katalogsprache bei der Anmeldung wurde anschließend mit einem automatisierten Oberflächentest geprüft. Danach folgen die Prüfung der Installationsroutine und die Abnahme auf einem zweiten Rechner. [Geltungsbereich](docs/i18n/sprachmodul-plan.md#geltungsbereich-der-internationalisierung) · [Fundstellenliste](docs/i18n/offene-texte.csv)

Die Nutzerhilfe unter `/hilfe` führt vom Einstieg bis zur Ergebnisauswertung. Unter `/hilfe/admin` stehen Admin-Rezepte, API-Referenz, Terminalbefehle und Netzbetrieb. Beide Hilfen werden aus den deutschen und englischen Quellen in `docs/web/` gebaut und verwenden gemeinsame Abschnittsanker für den Sprachwechsel. [Pflege der Webhilfe](docs/web/README.md)

Am 08.12.2026 auf Basis von `3415964` wurden Nutzertexte und eingeblendete
Feld- und Größenhilfen gegen die aktuelle Konten-, Projekt-, Rezept- und
Ergebnislogik abgeglichen. Die DE-/EN-Fassungen erklären getrennte Archive,
die weitere Berücksichtigung archivierter Szenarien in h_max, den tatsächlichen
Ausgabezuschnitt und die Auswertewege für UTCI. Die Hilfe enthält ein
Arbeitsbeispiel, Gruppenarbeit, Wettervergleiche und lokalisierte Ablaufgrafiken.
Der Hilfebau erzeugt auch für Unterabschnitte erreichbare Links.
Prüfregister und Testgrenzen (internes Archiv)


Die Werkzeugseite lädt Gruppen und Zwecktexte auf Deutsch und Englisch. Aufrufe und Verweisziele kommen aus `docs/werkzeuge.md`. Die Seite `/datenschutz` berücksichtigt die Sprachwahl. Englisch ist eine Übersetzung der maßgeblichen deutschen Fassung, mit derselben Bestätigung beim Anmelden.

Projektanlage, Fallrezept-Vorschau, einige Batchstatus, Logbedienung und zusätzliche Kartenbeschriftungen verwenden die Sprachkataloge. Die [Draw.io-Übersicht](docs/i18n/klimacheck-oberflaeche.drawio) zeigt diese Bereiche und die Anbindungen der Ausgaben.

Szenarioänderungen, Planimporte, Wetter- und Ergebnisprüfungen sowie die Unterrichtsprofilprüfung verwenden Deutsch und Englisch aus den Katalogen. Alle registrierten Meldungen haben deutsche und englische Texte. Die zuletzt ergänzten Pfade betreffen unter anderem Ressourcenplanung, Neuigkeiten und Modelleingabeexport. Eigene Texte des Lehrprofils und verfasste Neuigkeiten erscheinen in ihrer Originalsprache. [Meldungsregister](docs/i18n/meldungscodes.csv)

Anmeldung, Zugangsverwaltung, Freigaben und Besuchsübersicht verwenden die Sprachkataloge. Geprüft sind unter anderem gleichlautende Anmeldefehler, der Schutz der Zugangsdatei bei abgelehnten Admin-Aktionen, Leserechte, die LAN-Anmeldung und die Trennung zwischen sichtbarer Meldung und Serverdiagnose. [Zugangsverwaltung und Abnahme](docs/i18n/sprachmodul-2d-zugang.md#umsetzung-und-abnahme)

Meldungen zu Laufstart, Berichtsabruf, Logs, Archivierung und Lieferung verwenden in den geprüften Fehlerfällen die registrierten Codes und Parameter. Für das Anlegen, Öffnen, Starten und Löschen eines Batches gelten dieselben Meldungsverträge. Die API liefert den Sprachtext nach Auswahl und hält den Kompatibilitätstext in `detail`. [Meldungsverträge](docs/i18n/sprachmodul-2g-lauf-batch.md)

Die Fallrezeptmeldungen einschließlich Struktur, Laufkennzeichnung, Wetterwerten und Rezeptdateien verwenden das Sprachmodul. Vorbereiten, Anzeigen, Download, Kopieren und Ausführen sind mit Fehlerfällen in Deutsch und Englisch geprüft. Der gespeicherte Rezeptvertrag bleibt auf Version 1. [Rezeptvertrag](spec/fallrezept.md#meldungen-beim-arbeiten-mit-rezepten) · [API-Abnahme](docs/i18n/transferpruefung.md#dateiprüfung-für-fallrezepte)

Die Fallbaumeldungen verwenden die vereinbarten Codes und Parameter. Einzelstart, Batch und Pipeline zeigen die lokalisierten Befunde aus dem Bauprozess. Daten zur Fehlersuche bleiben im Bauprotokoll. Neue Modellanpassungen sind als Code und Parameter gespeichert. Vorhandene Texte sind bei eindeutigem Nachweis lesend zuordenbar. [Fallbau und Abnahme](docs/i18n/sprachmodul-2b-fallbau.md#umsetzung-und-abnahme)

Für die Weiterarbeit:

- Die [Fachprüfung des Sprachtransfers](docs/i18n/transferpruefung.md) hält Katalogkorrekturen, fehlende Übersetzungen und die noch deutsch ausgegebenen Arbeitsabläufe fest.
- Die DE- und EN-Kataloge haben dieselben Schlüssel und Platzhalter. Die durchgehende Abdeckung der sichtbaren Ausgaben wird je Bereich geprüft. Anmeldung, Rechenparameterprüfung und [Dateiprüfung für Fallrezepte](docs/i18n/transferpruefung.md#dateiprüfung-für-fallrezepte) liefern strukturierte Meldungen.
- Englische Fachbegriffe folgen den Festlegungen der Prüfbögen in `docs/i18n/` (u. a. Maßnahme = intervention, Aufbau = construction profile, Lernziel = learning objective, Zweck = purpose, Unterrichtsprofil = teaching profile). Vor neuen Übersetzungen die Bögen durchsuchen und Bedeutung, Einheiten und Einschränkungen gegen die deutsche Quelle prüfen.
- Muster, Schritte und Restliste: [Schicht 1: Stand und Muster](docs/i18n/i18n-todo.md#schicht-1-stand-und-muster-zum-weitermachen). Werkzeug `scripts/seitentexte.py` (`markieren`, `skript`, `fehlend`, `uebernehmen`).
- Lokaler Testserver mit eigenem Port über `KC_PORT=<port> bash web/starten.sh` aus dem Arbeitsordner; teilt er Daten und Zugänge mit einer laufenden Instanz, dort beim Testen keine gültigen Rezepte überschreiben.
- Tests: `.venv/bin/python -m unittest web.tests.test_sprachmodul web.tests.test_web web.tests.test_run_report`.

## Referenzstand 21.11.2026: Zugangsmodell 2

**Umgesetzt in der Nacht 21./22.11.2026 im späteren Pflegezweig 1.0.** Der Webserver lief zu diesem Zeitpunkt als Nutzerdienst
`klimacheck-web.service` aus `~/dev/klimacheck-1.0` (venv weiter `~/dev/klimacheck/.venv`), mit Zugangsmodell 2,
Adminpasswort als Hash und eigenem Sitzungsschlüssel. Alle Nebenzweige sind in `main`. Datenordner
committet (TRY-Reihen nur mit Prüfsumme). Strahlungslauf `kc_legacy_hof_ist_strahlung` gebaut.
Abweichungen beim Umstellen: Das Migrationsskript gab das Startpasswort des Klons nicht aus (behoben); fünf
versehentliche Passwortrücksetzungen für einen Schulzugang in der alten Tabelle (Passwörter neu gesetzt; Tabelle mit
Bestätigung, `scripts/zugang_passwort.py`).

In 1.1 können Admins unter **Projekte** einzelne Szenarien sichtbar und ausgewählte Szenarien
bearbeitbar freigeben. Ein Zugang kann genau auf seine zugewiesenen Projekte begrenzt werden
und eines davon als Startprojekt verwenden. Im Standardzugriff hat die Eigentümerrolle seit dem 01.12. Vorrang vor gezielten Szenariofreigaben im eigenen Projekt. Der Kontomodus **Nur zugewiesene Projekte** beschränkt auch dort auf die gezielt freigegebenen Szenarien. [Projektfreigaben](docs/web/de/zugaenge.md#gezielte-projekt--und-szenariofreigaben)

Enthalten: Zugangsmodell 2 im Server ([Zugangsmodell 2](docs/web/de/zugaenge.md)), Adminbereich Zugänge,
Kopfzeile ohne Feldknöpfe, Materialdatenbank offen/lokal, Wand-z0 und Fenster nach PALM-Vorgabe,
`scripts/fall_ableiten.py`. Geprüft in der VM: `test_zugaenge` (16), alle UI-Skripte; **nicht geprüft**:
Servertests mit FastAPI (`test_zugaenge_web`, `test_benutzer`, `test_web`), daher Schritt 3.

Privater Plan: `~/.config/klimacheck/zugaenge_plan.json` (Logins der Lehrkräfte, ein Schulzugang mit Gruppenklon,
Beobachterzugänge und ein Kurszugang in `lehre_uni` mit Projekt `liebig_kurs2026`; Namen nur in der privaten
Datei; Bereiche `lehre_uni`, `lehre_schule` mit `steinmuehle`; Legacy-Stamm `kc_legacy_hof_ist_3`
und `kc_legacy_hof_ist_strahlung`; 15 Altläufe archiviert). Trockenlauf vom 21.11. siehe Schritt 4.

### Umstellung in dieser Reihenfolge (Nacht 21./22.11.; erledigt, Protokoll)

1. **Vor dem Neustart** laufende PALM-Läufe und Batches prüfen (Admin → Simulationen, `ls $KC_BATCHES`):
   ein Neustart beendet sie. Die KAM- und Liebig-Läufe bleiben fachlich wie sie sind.
2. Rechner neu starten. Dann `cd ~/dev/klimacheck-1.0 && source ~/.config/klimacheck/umgebung.sh`;
   `git log --oneline -1` muss `7e5e263` (oder später auf `main`) zeigen.
3. Tests: `$KC_PYTHON -m unittest web.tests.test_zugaenge web.tests.test_zugaenge_web web.tests.test_zugang_tunnel web.tests.test_benutzer web.tests.test_web`.
   Bei Fehlern hier anhalten; der alte Stand bleibt startbar.
4. Trockenlauf: `$KC_PYTHON scripts/zugaenge_migrieren.py --alt ~/.config/klimacheck/benutzer_profile.json --plan ~/.config/klimacheck/zugaenge_plan.json`.
   Erwartet: Projekte und Läufe je Zugang wie im privaten Plan; Verschieben `kurs2026_1` nach `liebig_kurs2026`.
5. Umstellen: derselbe Aufruf mit `--schreiben`. **Startpasswort des Gruppenklons notieren**
   (erscheint nur einmal). Die übrigen Zugänge melden sich mit Login und ihrem bisherigen Token als Passwort an.
6. In `~/.config/klimacheck/umgebung.sh` `KC_REPO="$HOME/dev/klimacheck-1.0"` setzen (Installations- und
   Prüfskripte); `KC_VENV` bleibt.
7. Schlüssel umstellen: `$KC_PYTHON scripts/geheimnisse.py adminpasswort --schreiben` (neues Adminpasswort als
   Hash, eigener Sitzungsschlüssel; [Schutz hinter dem Tunnel](docs/web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026)).
   Danach `source ~/.config/klimacheck/umgebung.sh`. Server starten: `~/dev/klimacheck-1.0/web/starten.sh`.
8. Sichtprüfung: Anmeldung als Lehrkraft (Liebig eigen, Legacy), als Gruppenklon (beide Steinmühle-Projekte
   nur lesend, „Als eigenes Projekt kopieren“), Admin → Nutzerzugänge → „Ansicht als“ Beobachter (nur Legacy).
9. Strahlungslauf zum Legacy-Stamm: `$KC_PYTHON scripts/fall_ableiten.py --von kc_legacy_hof_ist_3 --fall kc_legacy_hof_ist_strahlung --modus oberflaeche`,
   dann rechnen.
10. Datenordner committen (`KC_DATEN`, Materialwerte und Pakete vom 21.11.), `main` pushen.

Zurück: Sicherung `benutzer_profile.json.modell1-<Zeitstempel>` zurückkopieren, Szenario `kurs2026_1` samt
`.verlauf` nach `projekte/liebig/varianten/` zurück, `KC_REPO` zurück, alten Server aus `~/dev/klimacheck` starten.

### Danach, in dieser Reihenfolge

Die beiden folgenden Punkte gehören seit 22.11. zu 1.1 ([ADR 0005](docs/adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md)).

1. **Webserver und Rechenknoten trennen** (vordringlich nach Ausfall des Hauptservers, 21.11.):
   Fallbau und Einzelstart mit dem Installer auf zwei Rechnern abnehmen. [Verteilter Betrieb](docs/verteilter-betrieb.md)
2. **Leerprojekt mit amtlichem Luftbild** in 1.1. Mittelpunkt in WGS84 und Ausdehnung in Metern ergeben ein
   rechteckiges 1-m-Raster mit Rasen-Fallback. Beim Anlegen öffnet KlimaCheck die Variante `kartierung`
   und lädt das amtliche Luftbild für Hessen oder NRW im Hintergrund. Lernpfad und Hilfe stehen auf Deutsch
   und Englisch bereit. Adresssuche und manuelle Ausrichtung eines ungeoreferenzierten Bildes sind
   weitere Ausbauschritte. [Verteilter Betrieb, Abschnitt 9](docs/verteilter-betrieb.md#9-leerprojekt-erste-anwendung)

## Fortsetzung ab 19.11.2026

Der Stand für 1.0.0 bündelt den Branch `simulationsassistent` und die danach
ergänzten Funktionen für Laufübersicht, Nutzerkonten und Laptop-Transport.
Die produktive Aktivierung ist ein eigener Arbeitsschritt. Historische
Testberichte gelten für den jeweils dokumentierten Stand und Prüfumfang.

| Arbeit | Stand und nächster konkreter Schritt |
| --- | --- |
| Laufanzeigen | Lesbare Titel in Adminpipeline, Simulation und Ergebniswahl. Adminpipeline mit Phasenfortschritt aus lebendem PALM-Arbeitsordner, Wartegrund, Batchposition, Laufdetails und Vergleich. Sicherheitsrelevante Live-Aktivierung ist getrennt. Offen ist die vorgelagerte Eingabe von Serientitel, Fragestellung und Bezugslauf. [Lauftypisierung](docs/web/de/lauftypisierung.md) |
| Nutzerverwaltung | Abgelöst durch das Zugangsmodell 2, umgestellt 21./22.11. nach der Checkliste [oben](#referenzstand-21112026-zugangsmodell-2); Registrierung, Arbeitsräume alter Art und Einzelfreigaben entfallen. Datenschutzbestätigung einmal je Fassung (22.11.). [Zugangsmodell 2](docs/web/de/zugaenge.md) |
| Thread-Aussetzer | Ursache offen. Der Hauptthread hat inzwischen wieder geantwortet; andere Antwortläufe bleiben unterbrochen. Statuswechsel sind kein Ursachenbeleg. Diagnose und Beleglücken: Arbeitsfortsetzung (internes Archiv). |
| Dienstbetrieb | Skripte und Vorlagen vorbereitet; unabhängige Sicherheitsprüfung offen. Zuerst Rechtepfade, Dateieigentum, Nutzerwechsel und feste Neustartziele lesend prüfen. Keine Installation oder Aktivierung durch Agenten; generelles [Verbot der Rechteerhöhung](AGENTS.md#arbeitsweise). |
| Webimplementierung | Assistent, Freigaben, Versionierung, Ergebniskatalog und Neuigkeiten im Arbeitsstand. Vorhandene isolierte Nachweise sind unten aufgeführt; der aktuelle Backendstand im laufenden Dienst ist nicht bestätigt. Nächster Schritt ist die gezielte Prüfung dieser Nutzerabläufe ohne produktiven Neustart. |
| Übertrag ENVI-met → PALM | Festgelegt und umgesetzt 21.11.; Abnahmetests nachgeschoben (Projektleiter 21.11.): nur PALM- und Literaturwerte, ENVI-met lokal, KAM-Pakete neu gebaut; Herkunftsprüfung 0 ungeklärte Werte. KAM-Läufe werden neu gerechnet (22.11., „Läuft“); Datenordner committet (21.11.). Lage beider Modelle bestätigt (21.11.). [Homogenisierungsbericht, Übertrag](docs/homogenisierung.md#übertrag-envi-met--palm-stand-21112026) |
| Referenzzustand | Eigener Strang für einen späteren zweiten Rechenweg, keine Bedingung für die Rechenbasis: Standortstufe und synthetischer Transportvergleich umgesetzt, realer Paket-/Resolver-Fallvergleich (O08) offen. [Offene Schritte](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien) |
| Fachliche Lücken | Pflanzenprofile/Varianten und Originalbelege offen; eigenschaftsweise unabhängig bearbeitbar. [O06/O07](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien). |
| Weitere Rechenkerne | Legacy-Fortführung, reduzierter PALM-Weg und SOLWEIG bleiben Optionen; keine Auswahl oder neue Implementierung beschlossen. Erst Prozesse, Reduktionen und Vergleichsfälle festlegen. [O09](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien). |

Dies ist die aktuelle Fortsetzungsfolge. Die allgemeine Studien-/Ausbauliste weiter
unten bleibt als eigener Arbeitsvorrat erhalten. Threaddiagnose und fehlende
externe Datenfreigaben sperren keine davon technisch unabhängige Repo-Arbeit.
Ausführliche Herkunft und Abgrenzung: Arbeitsfortsetzung (internes Archiv).

Prüfung dieser Konsolidierung am 19.11.2026 auf `6f78eb1` plus Arbeitsstand:
Whitespaceprüfung bestanden, Parameter-JSON und lokale Verweise der neuen
Übergabe statisch geprüft. Python-Test, Literatur-/Dokumentationsprüfung und
Hilfegenerator scheiterten vor Ausführung an `bwrap … Operation not permitted`.
Betroffene Hilfetexte direkt synchronisiert; reguläre Generator-/Testläufe
bleiben nachzuholen. Kein frischer Gesamttest, keine Dienstaktion und keine
Behebung der Threadursache behauptet. Prüfumfang (internes Archiv).

Adminerweiterung 18.11.2026: Laufzweck und Tags werden bei neuen Fällen/Batchfällen
eingefroren, Kategorien dynamisch angezeigt; Bestandseinordnung bleibt abgeleitet.
Metadaten je Fall aufklappbar, Rasterherkunft ausdrücklich angezeigt. Profile mit
Untertabs, einzelne Nutzerformulare über Suchdropdown; Besuchsverlauf mit Nutzer-
und Zeitfiltern. Komponenten- und Browserprüfungen mit künstlichen Eingaben,
keine Simulationen gestartet. Einzelheiten: [Anleitung](docs/web/de/anleitung.md#pipelineübersicht-im-adminbereich).

Kartenablesung 18.11.2026: sofort sichtbare Koordinaten und Werte für XY/XZ/YZ,
Hof-/Schattenkarten, Einzel-/Zusatz- und Vergleichskarten. Abschaltbar mit
Browserpersistenz, auf der Hofkarte beim Digitalisieren automatisch unterdrückt.
Projizierte Ost-/Nordkoordinaten samt EPSG zusätzlich zu Modell-X/Y aus dem
gespeicherten Fall-Static und der Kernmaske, einschließlich Drehung. Rechtsklick kopiert
Text ohne Maßnahme oder Messpunkt; Clipboardfallback für LAN-Browser. Node- und
Browserprüfungen mit synthetischen Feldern sowie analytische Schnittprüfungen.
Die Oberfläche lädt beim Ablesen keine Modelldaten nach.

## Steht

Watchdog-Ergänzung 19.11.2026, Ausgangscommit `6f78eb1` plus Arbeitsstand:
getrennte Web-/Tunnelprüfungen, zeitgleiches Lastbild, begrenzte Wiederanlaufpolitik
und eigene Webdienstvorlage vorbereitet. Neun isolierte Tests bestanden;
System-/Nutzer-Unitvorlagen mit lokalem systemd geprüft. Ein produktiver
Beobachtungsabruf ohne Aktionsbefugnis erfolgreich, keine neuen Dienste installiert
oder aktiviert. Dauerhafte Aktivierung und Umstellung des bisherigen Webprozesses
auf den Nutzerdienst stehen noch aus. [Bedienung](docs/web/de/netzbetrieb.md#dienste-und-erreichbarkeits-watchdog).

Gemeinsame Suite-Bedienung, ebenfalls 19.11.2026 auf `6f78eb1` plus Arbeitsstand:
`scripts/dienste.sh` für Start/Stopp/Neustart/Status und ausdrückliche Einrichtung.
Acht Tests gegen Kommandoattrappen; keine realen Dienstaktionen in diesen Tests.
Stoppreihenfolge, Erkennung eines noch aktiven alten Webprozesses sowie korrekte
Nutzerzuordnung bei sudo-/Root-Aufruf gesichert. Zusammen mit den neun Watchdogtests
17 Prüfungen bestanden; Aktivierung weiterhin separat.

Ergänzung 19.11.2026, Branch `simulationsassistent`, uncommittierter Stand:
private Erstellerzuordnung, getrennte Szenariosichtbarkeit/Bearbeitbarkeit,
Pflichttyp/-tags bei neuen Szenarien, bytegetreue Versionen und Wiederherstellung
als neue Kopie. Archivorganisation statt normaler Löschen-Aktionen, Schutz fertiger
Läufe, ausdrückliche Adminfreigabe gemeinsamer Szenariobearbeitung sowie
Ergebniskatalog mit Direktlinks und Sammelfreigabe. Altbestand einschließlich
Teil-/Testläufen bleibt innerhalb zulässiger Projekte lesend erreichbar.
Assistent erster Reiter im
Bedienfenster; In-App-Neuigkeiten mit Entwurf/Vorschau/Veröffentlichung und lokaler
Lesemarkierung ergänzt. 130 synthetische Python-Komponenten-/API-/Browserprüfungen
und gezielte Node-Prüfungen bestanden; kein Modellstart und kein Neustart des
produktiven Webservers durch diese Arbeiten. Die Aktivierung des aktuellen Backends
im laufenden Dienst ist damit nicht bestätigt. [Betriebsanleitung](docs/web/de/betriebsanleitung.md).

| Bereich | Stand | Einstieg |
|---|---|---|
| Adminnavigation und Fallkennzeichnung | 18.11.2026, Basis `898715f` plus uncommittierter Arbeitsstand: Tabs Simulationen/Profile/Nutzerzugänge/JSON mit Tastaturbedienung und erhaltener Formulareingabe; Fälle nach Domain gruppiert und mit Domain-/Inhaltsfarben samt Textlabels versehen. Kombinierte Domain-, Inhalts- und Archivfilter ohne zusätzliche Serverabfrage. Node-Bedienungstests sowie isolierte Browserprüfungen für Profil- und Nutzerbearbeitung bestanden; keine Simulationen oder Warteschlangen verändert | [Adminübersicht](docs/web/de/anleitung.md#pipelineübersicht-im-adminbereich) |
| Pipeline und vereinfachte Ressourcenplanung | 18.11.2026, Basis `898715f` plus uncommittierter Branch `scheduler-ressourcen`: rein lesende Aufnahme mit neun offenen Fällen (einer laufend, zwei wartend, vier geplant, zwei vorbereitet); Adminübersicht mit Zweck, Einordnung, Archivfilter und realen RAM-/CPU-Werten ergänzt. Gezielte Berechnungs-, Pipeline-, Berechtigungs-, Start-/Ablage- und Frontendtests bestanden. Adminübersicht im Webserver aktiviert und per authentifizierter API geprüft; ausschließlich Webserver neu gestartet, dieselben acht PALM-PIDs und Startzeiten davor/danach bestätigt. Keine Modellstarts. Nach Nutzerkorrektur keine systemd-/OOM-Beendigung mehr, keine Live-Abbruchtests. Speicherschätzung mit ausdrücklich angenommenen Feldzahlen bleibt eine Planung, keine garantierte PALM-Allokationsobergrenze | [Aufnahme und Empfehlungen](docs/pipeline-pruefung.md), [Betriebsregeln](docs/web/de/anleitung.md#ressourcenscheduler) |
| Technischer Referenzausschnitt bis 50 × 50 m | Werkzeug für gittertreue mittige Ausschnitte vorhandener Standortpakete oder der synthetischen Legacy-Szene; erhält Materialangaben und Drehung, schreibt ausschließlich neue externe Pakete mit Herkunft und Prüfsummen. Am 18.11.2026 auf Basis `898715f` mit dem ergänzten, uncommittierten Werkzeug: acht Ausschnitttests und zwei Werkzeugverzeichnis-Tests bestanden; Legacy-Ausschnitt erzeugt, Transportvergleich seiner 13 Felder ohne Abweichung. Kein Modellstart; realer Liebig-Ausschnitt und Laufzeitmessung offen. Dokumentationsprüfung weiterhin mit den drei bekannten Fehlzielen | [Werkzeug und Grenzen](docs/werkzeuge.md#referenzausschnitt-bis-50--50-m) |
| HG-Abschluss des ersten Folgeabschnitts | 18.11.2026: 37 Material-, Referenz- und Static-Vergleichstests gemeinsam bestanden, externe palm_csd-Importe und _palm_src-Dateizugriffe dabei gesperrt. Vollständiges Materialschema, Syntax und aktueller Extraktorhash geprüft; Literaturansicht synchron. Dokumentationsprüfung weiterhin mit denselben drei bekannten Fehlzielen. O01/O02 als begrenzte Standortstufe, synthetischer Teil O03 sowie N01/N02 umgesetzt; O08 nur Archivvergleich abgeschlossen. Reale Paket-/Resolver-Fallparität, fachliche Profil-/Literaturfragen und späterer Modellanschluss bleiben offen | [Commits und Aufgabenstatus](docs/homogenisierung.md) |
| HG: realer Liebig-Archivvergleich | 18.11.2026: drei freigegebene INPUT-Static-Driver mit je 40 Feldern lesend verglichen. ist_2_u4 → ist_3: 31 gleich, 9 unterschiedliche Parameterbelegungen (erst Füllwerte, dann explizite Gebäudewerte). ist_3 → Maßnahmenfall: 32 gleich, 8 abweichend; origin_time zusätzlich 3 h verschieden. Ein synthetischer NetCDF-Test und zwölf Referenztests bestanden. Kein Nachweis einer Resolveränderung, keine Ergebnis-/Prozessprüfung; Paket-/Resolver-Fallparität mangels zusätzlicher Freigaben noch offen | Prüfbericht (internes Archiv), [Einordnung](docs/homogenisierung.md#ergänzung-tatsächlich-gelesene-liebig-static-driver) |
| HG-N02: Rasterizer-Katalog | 18.11.2026: eigene unvollständige CODES-Tabelle durch Laden des verbindlichen Kernkatalogs ersetzt. Zwei isolierte Tests prüfen alle 17 Namen, unveränderte Codes 1–12 und neue Codes 13–17. Rasterizer nicht gestartet, keine Projektdaten verändert; Extraktor prüft die berechnete Zuordnung statisch ohne Modulimport | [HG-O05](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien), `core/tests/test_materialcodes.py` |
| HG-N01: Materialhilfe | 18.11.2026: 29 falsche Tiefenbeschriftungen im Parameterabzug berichtigt; Generatorgrenzen entsprechen kumulierten PALM-Standarddicken bis 2,93 m. Sämtliche übrigen Cachewerte vor/nach Korrektur gleich. Zwei gezielte Tests bestanden; Modelleingaben nicht verändert. Alter Quellenbefund wird als historischer Ausgangsstand gekennzeichnet | [HG-O04](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien), `core/tests/test_materialhilfe.py` |
| HG-Testisolierung | 18.11.2026: HG-T01 korrigiert. Der frühere Import eines vorhandenen Testmoduls löste über dessen Dekorator eine nicht freigegebene externe palm_csd-Verfügbarkeitsprüfung aus; Umfang externer Dateilesen dabei nicht protokolliert. Referenztests verwenden jetzt isolierte synthetische Prüffälle; erneute Prüfung unter ausdrücklicher Sperre externer palm_csd-Importe und Dateizugriffe | [HG-Prüfkorrektur](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien), `core/tests/referenz_prueffaelle.py` |
| HG-Parallelvergleich | 18.11.2026: Resolver und Feldvergleich zusammen zwölf Tests bestanden; Unterschiede in Feldnamen, Form, Datentyp, Maske und einzelnen Werten nachgewiesen erkannt. Zwei synthetische Bestandsszenen exakt transportiert. Vergleich mit demselben Adapter, keine unabhängige Modellvalidierung. Drei reale Liebig-INPUT-Static-Driver ausschließlich inventarisiert (312 × 384, zt 0–4 m); der spätere paarweise Archivvergleich ist gesondert dokumentiert. Reale Paket-/Resolver-Fallparität bleibt offen | `core/klimacheck_core/referenzvergleich.py`, `scripts/referenz_vergleichen.py`, [HG-O03/O08](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien) |
| HG-Resolver: Standortstufe | 18.11.2026: zusätzliche API `referenzzustand.aufloesen`; alle Standortfelder, Rasterbytes und Metadaten unveränderlich eingefroren, Kennung inhaltsabhängig, verwendete Materialdefinitionen rekursiv referenziert, Katalog-/Datenbankwidersprüche abgewiesen. Acht gezielte Tests; keine produktive Einbindung. Laufblöcke als Originalkonfigurationen/gegebenenfalls offen, keine behauptete thermische Vollständigkeit | [Vertrag](spec/referenzzustand.md), `core/klimacheck_core/referenzzustand.py`, [HG-O02](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien) |
| Referenzvertrag 0.1 | 18.11.2026: O01 gegen Standort-Datenklasse, Maßnahmenfolge, Treiberreihenfolge, Baumvorrang und nachgelagerte Fallanpassungen abgeglichen. Erste Stufe ist der unveränderliche Standort nach Maßnahmen; Antrieb, thermischer Zustand und Auswertegeometrie bleiben getrennt und gegebenenfalls offen. Keine produktive Umstellung | [Vertrag](spec/referenzzustand.md), [HG-Aufgaben](docs/homogenisierung.md#offene-schritte-und-abnahmekriterien) |
| Homogenisierungsbericht und Laufbezug | Fortgeschrieben 21.11.2026 (Übertrag ENVI-met → PALM, O06/O07/O10 für die Rechenbasis erledigt). 18.11.2026, Ausgangscommit `5c67c66`: Korrekturen HG-K01–K07 und offene Schritte HG-O01–O10 mit Abnahmekriterien erfasst. 17 Katalogoberflächen × Albedo/Emissivität/z0 gegen bisherigen Webabzug geprüft: 51 Werte gleich, maximale Differenz 0. Produktive Modellpfade im Fix-Commit unverändert. Kein Nachweis gleicher Ergebnisse eines konkreten Laufs; reale Eingaben werden separat geprüft | [Homogenisierungsbericht](docs/homogenisierung.md) |
| Abschlussprüfung Materialbestand | 18.11.2026: Syntax (AST), Einrückung (`tabnanny`) und Whitespace geprüft; 20 gezielte Materialdatenbanktests bestanden; vollständige Schema-0.2-Prüfung bestanden. Ruff, Flake8, Pyflakes und Pylint sind nicht installiert; kein solcher Lintlauf behauptet. Literaturansicht synchron (319 Einträge). Dokumentationsprüfung meldet drei bestehende fehlende Ziele: Liebigstrasse_Literatur.bib, KlimaCheck_Entwicklungsgang.png und KlimaCheck_Wendepunkte.png; diese aufgabenfremden Dateien wurden nicht ergänzt. Webhilfe ausschließlich im Speicher mit bestehendem Generator geprüft; produktive GUI-Dateien nicht geschrieben | [Fixliste und Bericht](docs/materialdatenbank.md#aufbereitung-und-freigegebene-fixliste) |
| Materialbestand: sieben freigegebene Korrekturen | 17.11.2026, Arbeitsstand auf `0ee8f98`: Schema 0.2 aus dem gespeicherten Bestand aufbereitet; keine externen Quelldateien erneut gelesen. Zehn hydraulische Vorwerte berichtigt, aktuelle Projektwerte erhalten; getrennte ENVI-met-Schichtbelege und Tiefenableitung; zweite Pflanzenvariante mit sechs normalisierten Eigenschaften, drei ungeklärten Profilfeldern und unveränderter Auswahlwarnung. Nullwertgründe und offener Literaturprüfstatus eigenschaftsbezogen dokumentiert. 20 gezielte Tests bestanden; vollständige Draft-2020-12-Schema-Prüfung mit System-Python bestanden (`jsonschema` fehlt in der Projekt-venv). Keine Modelle oder produktiven GUI-Wege verändert | [Fixliste, Einzelkorrekturen und offene Belege](docs/materialdatenbank.md#aufbereitung-und-freigegebene-fixliste) |
| Datenablage | Projekte unter `KC_DATEN` (außerhalb des Code-Repositorys), eigenes git-Repository mit Prüfsummen-Manifest für große Dateien | [Ablage](docs/ablage.md), `install/daten_umziehen.sh`, `daten_manifest.py` |
| Gemeinsamer Materialbestand | Seit 21.11. auf `main`, getrennt in offenen Teil (PALM, Literatur) und lokalen ENVI-met-Teil; von den Modellpfaden nicht geladen (die Pakete lesen die Parameterlisten). Extraktion am 17.11.2026, Ausgangscommit `0ee8f98`: 1.303 Definitionen aus 51 Quelldateien; Materialien, Aufbauten, Boden/Wasser, Begrünung, 1D-Pflanzenprofile und 3D-Pflanzenparameter. Projektlisten und Korrekturen mit vorhandenen Lesern, PALM 25.10.1/palm_csd und feste UMEP-/SOLWEIG-Quellstände. Herkunft je Eigenschaft, Varianten, Reduktionen und zwei Nutzungsinkonsistenzen dokumentiert. 111 Core-Tests bestanden; 40 ENVI-met-Tests bestanden, 1 mangels matplotlib übersprungen; vollständige JSON-Schema-Prüfung bestanden und Legacy-Hash unverändert. Kein realer Modelllauf, keine Umstellung produktiver Eingaben, erste Resolver-Standortstufe später ergänzt; vollständiger Laufzustand offen | [Materialdatenbank und Befunde](docs/materialdatenbank.md), `scripts/materialdatenbank_extrahieren.py`, `spec/materialdatenbank.schema.json` |
| Projekte | Hauptweg offene Daten: `opendata_steinmuehle` (mit dem Projektläufer gebaut 14.11.2026: 499 × 505 Zellen, 74 Gebäude, keine Befunde). Sonderweg ENVI-met: `liebig`, `steinmuehle` (Vorläufer-Skript, bewusste Herkunftslücke, Pakete bitgleich neu gebaut). Klima: idealer Tag und gemessener 27.06.2026 | `site/projekt.sh <projekt> [laden\|hof\|basis\|klima\|faelle\|vergleich]`, [Ablage](docs/ablage.md) |
| Ideale Klimabedingung | Meteo-Profile (Tagesgang aus Min/Max) | Weboberfläche, `gemeinsam/klima/meteo/` |
| Gemessener Antrieb | Stationsexport Technikerschule Steinmühle plus DWD 01639 (Strahlung, Druck) mit Herkunft; FOX, SIMX, Messreihe für PALM | `antrieb_bauen.py`, [Methode 4.5](docs/palm/methode-les-tagesgang.md) |
| Länderrezepte | Hessen und NRW (WFS, WMS, WCS, Kachelverzeichnisse), Lizenzen live geprüft | `site/gemeinsam/laender/`, `laender_pruefen.py` |
| Weboberfläche | Projektablage vor Altablage; im Erweitert-Modus alle ausgeführten Kommandozeilenbefehle (Statuszeile, Reiter „Logs“, `/api/befehle`); georeferenzierter Plan (GeoTIFF) als Zeichenvorlage in „Hof bearbeiten“, Zoom, Spalten an den Rand klappen, Herunterladen je Fall (Ergebnisse, Rohpaket), Wurzel- und Erbprojekte | `web/starten.sh`, [Anleitung](docs/web/de/anleitung.md), [Plan als Vorlage](docs/web/de/anleitung.md#plan-als-vorlage) |
| Räumliche Schnitte (Branch) | XY/XZ/YZ aus 3D-NetCDF, nur fertige LES und Expertenmodus; neue LES speichern Luftvolumen über die vollständige Rechendomain, Anzeige über die volle gespeicherte Höhe und native X/Y-Auflösung im Kern. Analytische künstliche Felder, API und Browser geprüft; echter PALM-Endlauf und reale Ergebnisdatei mit dieser Ausgabe noch ungeprüft | `web/klimacheck_web/schnitte.py`, [Anleitung](docs/web/de/anleitung.md#räumliche-schnitte-forschung) |
| Unterrichtsprofile (Branch) | Darstellung, fachliche Auswahl und Webrechte getrennt; JSON und Adminformular mit eigenem Passwort; zunächst offener Modus für bestehende Aufrufe. API- und isolierte Browsertests mit künstlichen Daten; keine Umstellung der laufenden Installation vorgenommen | [Unterrichtsprofile](docs/web/de/unterrichtsprofile.md) |
| Individueller Tokenzugang (Branch) | Optional mit `KC_PUBLIC_MODE=1`: Person/Gruppe zu Profil, einem oder mehreren Projekten sowie Startprojekt und Startszenario; weitere Projekte öffnen mit Ist-Zustand, Szenarien gemäß Profil. Zusätzliche Projektgrenze auch bei offenen Profilen an der API. Adminübersicht „Zuletzt gesehen“ und separat persistierter Besuchsverlauf aus bestehender Profilabfrage. LAN-Modus bleibt Standard. Künstliche ASGI- und Browserprüfungen; keine Inbetriebnahme am Tunnel | [Tokenzugang](docs/web/de/zugaenge.md#zugangsdatei-und-modell-1) |
| Standort und Projekt | Erbprojekte (`"standort"` in `projekt.json`) nutzen Basismodell, Pläne und kuratiertes Klima eines Standorts; Varianten, Fälle, Ergebnisse eigen; **+ Projekt** in der Oberfläche | [Ablage](docs/ablage.md#standort-und-projekt) |
| Fallnamen | Modellkennung im Namen: `kc_<standort>_…`, `kb_legacy_hof_…`; höchstens 80 Zeichen (PALM) | |
| Burntest | Stufe A gerechnet (12 Fälle, Jobordner `kb_a_*`), noch nicht ausgewertet; Ergebnisse tragen Code-Stand und Paket | [Burntest](docs/palm/burntest.md) |
| Koordinaten | alle Pakete in EPSG:25832 (ENVI-met-Lagen in 32632 werden umgestellt) | Git-Geschichte (früheres Adapter-Dokument) |
| Lizenz | Code AGPL-3.0-or-later, Doku CC BY 4.0 | [README](README.md#versionen-und-lizenz--releases-and-licence) |
| Ergebnisse je Fall | Szenario-Paket (GIS-Fassung), Lauf- und Vergleichsbericht (einmalig, Prüfsummen), Ablage in drei Schichten: Ergebnisse nach `projekte/<p>/ergebnisse/<fall>/` nach jedem Lauf, Rohausgabe auf dem Server, Rohpaket mit Prüfung | [Ablage, Überblick](docs/ablage.md#überblick-eingabe-fall-ausgabe), [Werkzeuge](docs/werkzeuge.md) |
| Modellanpassungen | sichtbar je Fall (`palm_anpassungen`, Log, Bericht, Oberfläche): Rauigkeitsgrenze (LSM0048), Gründach-Unterbau auf Metalldächern | [Methode §9](docs/palm/methode-les-tagesgang.md) |
| Konsistente Datensätze (15.11.) | OpenData Steinmühle Oberflächenmodus: `ist`, `dc_entsiegelung`, `dc_baeume`, `dc_kombi`, `dc_alle` (heiss37_r180); KAM Steinmühle `ist_1`/`ist_ofl_1` (gemessener 27.06., Schichtdicken-Fehler, siehe Offen); Legacy-Hof Burntest A `kb_a_*` (Konzeptprobe) | `_palm_runs/JOBS`, Aufgaben (internes Archiv) |

## Läuft

Stand 01.12.2026: `kc_mof_sapflow_ist_1` läuft im PALM-Vorlauf. Die aktuellen Betriebsnachweise stehen in der
[Laufverwaltung 1.1](#laufverwaltung-11-warteschlange-statt-startskripte-01122026).

Historischer Jobstand vom 22.11.2026 um etwa 10 Uhr:

- LES `kc_steinmuehle_ist_2` (KAM Steinmühle, Messreihe `reihe_steinmuehle_hitze_20260626-27`, 27.06., 9–18 Uhr),
  gebaut 22.11., 07:27 Ortszeit.
- Vorgesehen als Batch `kam_liebig_neu_20261122` (Kommandozeile, `klimacheck_web.batch`): Liebig `ist` LES
  `heiss37_still` 12–15 Uhr und `kliebig_sz1` LES `heisser_tag` 9–18 Uhr; der Ressourcenplaner reiht sie hinter die
  laufende LES.
- Fertig 22.11.: `kc_steinmuehle_ist_ofl_3` (Oberflächenmodus, Messreihe). Berichte nachgezogen: `kc_liebig_ist_3`
  und `kc_opendata_steinmuehle_ist_4` abgelegt, ältere fertige Läufe mit zweiter Berichtsfassung.

Historisch, 15.11.2026: LES `kc_opendata_steinmuehle_ist_4` (inzwischen fertig), danach die Kette
`batches_kette.sh` mit dem OpenData-LES-Satz; Liebig-LES-Probe `kc_liebig_ist_3` (inzwischen fertig).

Prüfung des ganzen Repositoriums auf Aufgaben und Unstimmigkeiten: todo-analyse.md (internes Archiv).
Ideen für den Ergebnisexplorer aus CityTherm: [bewertung-citytherm.md](docs/bewertung-citytherm.md).

## Merkzettel: bewusst hingenommene Einschränkungen

- **Strahlung im Oberflächenmodus** (Entscheidung Projektleiter 13.11.2026: PALM wird nicht gepatcht,
  die Einschränkung gilt). PALM 25.10.1 rechnet im Vorlauf bei `external` immer wolkenlos
  (`radiation_model_mod.f90`, Zeile 1641–1646 und 3398–3403). Gemessene Strahlung wirkt deshalb nur in
  der LES; im Oberflächenmodus wirken von einer Messung nur die Tageskennwerte. `projekt.py`
  kennzeichnet solche Fälle im Status mit `*`. Wieder aufnehmen, wenn eine PALM-Version die Strahlung
  im Vorlauf liest: [Radović et al. (2026)](docs/literatur/literatur.md#radovic2026) rechnen mit PALM 25.04
  den Vorlauf mit WRF-Strahlung; ob 25.04 anders ist oder angepasst war, ist ungeklärt.
- Herkunftslücke der Basismodelle Liebigstraße und Steinmühle (Vorläufer-Skript, keine
  Nachkartierung; Entscheidung 13.11.2026).

## Offen, in dieser Reihenfolge

**Studien und Burntest F:** Konzept, Läufe und Aufrufe in [Studien](docs/studien.md) (Steinmühle Jugend forscht,
Liebigstraße Plan gegen Realität, Methodenfall für den Softwareartikel). Zielzeitschrift ist SoftwareX (Festlegung 05.12.2026, [DECISIONS](DECISIONS.md));
die Publikationsstrategie (internes Archiv) mit JORS-Metapaper ist darin überholt; der Demonstrationsfall rechnet seit 14.11.2026
auf `opendata_steinmuehle` (Szenarien `dc_*` angelegt, Läufe offen).

Nach [ADR 0005](docs/adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md) kommen neue Funktionen (Punkte 1–5 und die
Liste darunter, soweit Funktionen) in 1.1; in 1.0 nur noch Fehlerbehebungen.

0. **Liebigstraße stabil rechnen** (erledigt: LES `kc_liebig_ist_3` fertig, 18.11.), danach
   **Doku, Prüfung und Parameterhilfe aufräumen**, bevor neue Studien starten: Parameter der Weboberfläche mit
   Mouseover und Hilfetext für Nicht-Meteorologen. Meteodaten (Meteolage, ERA5-Land, Stationen) offline
   vorbereiten, noch nicht integrieren. Einzelpunkte: Aufgaben (internes Archiv), Abschnitt 1.
   Weiter vom Hauptweg: Gelände (DGM1) in den Download-Weg, Helios als Projekt; Burntest A mit `auswerten.py`
   auswerten.

1. **Projekt-Reiter** in der Weboberfläche: Übersicht und Schritte aus `projekt.py`, je Knopf der
   `site/projekt.sh`-Befehl.
2. **Liebig-Fälle:** Maßnahmen für `liebig_rad` festlegen (bisher keine, Vergleich ergäbe null),
   Fälle anlegen, wenn die Pipeline frei ist.
3. **Auswertung Stufe D** in `auswerten.py` (bisher nur A–C): Differenzkarten Maßnahme − Ist in beiden
   Modi, Rangfolge, UTCI-Klassen; danach Entscheidung über den Rest von Stufe D.
4. **Klimabedingungen erweitern** (Analyse und Reihenfolge der Adapter: [Antrieb: Wege, Bedarf, Adapter](docs/palm/antrieb-wege.md)): TRY als Antrieb (FOX-Leser), CMIP-artige Szenarien (Recherche
   offen), weitere Strahlungsquellen (DWD stündlich mit Zeitbezug WOZ, LSA SAF, CAMS, ERA5).
5. **Arbeitsablauf je Studie:** neues Projekt aus Mitte, Ausdehnung und Klima (Schritt 1),
   Download und QGIS mit dem Projektordner verbinden (Schritt 2), Export nach QGIS (Schritt 5).

Weiter offen, ohne feste Reihenfolge:

- Literatur: `literatur.bib` ist seit 14.11.2026 die Gesamtreferenz (299 Einträge). 60 Einträge aus
  `PALM_SOLWEIG_ENVI-met_Literatur.bib`, `palm-seed.bib`, `envimet.bib`, `seedreferences.bib` und
  `participation_references.bib` sind übernommen und als „ZU PRUEFEN“ vermerkt; ein ChatGPT-Verlauf aus
  `envimet.bib` ist nicht übernommen. Bereinigt am 22.12.2026 (Projektleiter, Prüfbericht vom 21./22.12.):
  67 nirgends verwendete Einträge sowie `maleki2014` und `franke2007cost` entfernt, 4 neue geprüfte Einträge
  (`woo2026james`, `woo2025atmosphere`, `nazarian2025urbantales`, `nelson2017pof`); kein Eintrag in
  `literatur.bib` trägt mehr den Prüfvermerk, `scripts/bib_zusammenfuehren.py` schreibt Importe nur noch in
  eine Arbeitsdatei. Den Partizipationsbericht (`participation-review.md`,
  `participation-artikel.md`) analysieren wir erst nach Version 1.0.

- Stationsdaten Steinmühle: Lage (Ost 482950,78 / Nord 5624263,05 m, EPSG:25832) und Messhöhen (Wind 8 m,
  t/rh 2 m) dokumentiert ([Antriebswege 8.3](docs/palm/antrieb-wege.md#83-eigene-messreihen)); offen nur
  Abrufdatum und Lizenz. Liebig liegt 3,4–3,9 km von der Station.
- ENVI-met `windDir` bei gedrehtem Modell (geografisch oder Modellrahmen) ungeklärt; betrifft nur
  die SIMX, PALM rechnet die Richtung selbst um.
- Lage Liebig vom Projektleiter manuell bestätigt, Stonemill aus denselben offenen Daten wie OpenData Steinmühle,
  Drehung aus ENVI-met (21.11.); Meridiankonvergenz bewusst hingenommen (todo-analyse (internes Archiv));
  Mineralgemisch `–` genähert (früheres Adapter-Dokument, „Offen“).
- Rauschschwellen für Ist gegen Plan (Burntest B, C), Laufzeit eines vollen Tages, zeitlich
  gemittelte T_mrt und UTCI, Sonnensegel als Maßnahme ([Methode](docs/palm/methode-les-tagesgang.md),
  Abschnitt 11).
- Altablage `legacy_hof` und Helios in Projekte überführen (`opendata_steinmuehle` erledigt 14.11.). Arbeitsstände aus
  `docs/data` am 15.11. in den Datenordner verschoben ([Ablage](docs/ablage.md)).
- KAM Steinmühle mit korrigierten Schichtdicken neu rechnen: läuft als KAM-Neuläufe (22.11., oben „Läuft“).
- Literaturprüfung PALM–ENVI-met-Vergleiche (Übertragung von Materialien und Begrünung, Modellanpassungen).
- Zugang von außen und Netzbetrieb mit mehreren Nutzern ([Netzbetrieb](docs/web/de/netzbetrieb.md)).
- Verwaiste Sprachschlüssel: Familien dynamischer Schlüssel anmelden, dann Test (Abschnitt Schritt C oben).
- PALM-meteo-Issue-Entwurf: zusammengeführt mit „Eigene Patches melden“ oben (25.12.2026).


# Software

## Software 1. Bausteine im Repository

| Bereich | Aktuelle Aufgabe | Einstieg |
|---|---|---|
| core/ | Wetterprofile, Bodenstart, Stoffwerte und Schichten, Vegetation, Gitter, Fallrezept, PALM-Korrekturen und Komfortgrößen | [Module](core/README.md), [SCIENCE](SCIENCE.md) |
| site/ | Standortpakete aus offenen Geodaten, meteorologische Reihen aus TRY, Messdaten und HOSTRADA, Projektwerkzeuge und Rohpakete | [Standortbau](site/README.md), [Wetter](docs/meteo-schnittstelle.md), [Werkzeuge](docs/werkzeuge.md) |
| validation/palm/les_tag/ | gemeinsamer Fallbau für LES, Oberflächenmodus und RANS, mit eingefrorenen Eingaben und fallbezogenen Treibern | [LES-Methode](docs/palm/methode-les-tagesgang.md), [Fallrezept](spec/fallrezept.md) |
| web/ | Kartierung, Szenarien und Antrieb, Fallplanung und Ergebnisse, Lernpfade, Unterrichtsvorbereitung, Nutzer- und Projektverwaltung | [Weboberfläche](web/README.md), [Rollen und Unterricht](docs/web/de/unterrichtsprofile.md) |
| install/ | Installation für Einzelrechner und getrennte Knoten, Softwarestände und PALM-meteo-Patches | [Installation](install/README.md) |
| scripts/ | Werkzeuge für Betrieb, Datenpflege und Dokumentationsprüfungen | [Werkzeugverzeichnis](docs/werkzeuge.md) |
| validation/ | Prüfskripte und datierte Nachweise mit ihrem jeweiligen Quellstand | [Prüfbereiche](validation/README.md), [Burntest](docs/palm/burntest.md) |

## Software 2. Tests

Für den veröffentlichten Ausgangsstand gilt der Nachweis im Abschnitt „Stand der Veröffentlichung“ oben.
Die folgenden Zahlen dokumentieren den historischen Prüfstand.

Gezählt am 15.11.2026 in einer Umgebung nur mit numpy (übersprungen = braucht Zusatzpakete):

| Suite | Tests | ohne Zusatzpakete |
|---|---|---|
| `core/tests` | 91 | 85 bestanden, 6 übersprungen |
| `web/tests` | 69 | 52 bestanden, 17 übersprungen (netCDF4, rasterio, fastapi) |
| `site/gemeinsam/tests` | 114 | 106 bestanden, 8 übersprungen |
| `validation/palm/burntest` | 14 | 13 bestanden, 1 übersprungen |
| `validation/palm/les_tag/test_fall_bauen.py`, `test_strahlung_einfuegen.py`, `validation/palm/test_legacy_standort.py` | – | brauchen netCDF4, pyproj |

Die vollständige Prüfung im Einzelrechnerbetrieb läuft mit der Repo-venv über `bash install/pruefen.sh`.
Für Web- und Rechenknoten prüft der Befehl die jeweilige Installation und die gemeinsame Ablage.

## Software 3. Programme außerhalb des Repositoriums

| Programm | Version | Ort (Vorgabe) | Eingriffe |
|---|---|---|---|
| PALM | 25.10.1, Commit `d0c15822` | `~/dev/_palm_src`, Build `~/dev/_palm_build`, Läufe `KC_PALM_ARBEIT` (`~/dev/_palm_runs`) | installierte Quellen unverändert; bei neuen LES-Fallbauten sechs Quelltextkorrekturen in `<job>/USER_CODE/` (v am Westrand, q_p am Südrand, Eckpunkte von u und v, a33 ohne Vektorisierung, getrennter Filter der Zufallsfelder, lineare 2-m-Feuchtdiagnose; [PALM-Quelltextkorrekturen](docs/palm/palm-source-corrections.md)); Build mit `CMAKE_POLICY_VERSION_MINIMUM=3.5` (CMake 4) |
| PALM-meteo | aus PALM 25.10.1 (`packages/dynamic_driver/palm_meteo`) | `~/dev/_palm_meteo` mit `.venv` | `install/patches/palm_meteo_25.10.1_klimacheck.patch` (Zeitreihen mit mehr als zwei Zeitpunkten, Streckung wie PALM) und `install/patches/palm_meteo_lad_modellgitter.patch` (Höhenbezug aufgelöster Kronen) |
| palm_csd | aus PALM 25.10.1 | `KC_PALM_CSD` | keine; zur Laufzeit geladen |

Bereits gebaute Fälle behalten ihren protokollierten Quellstand. Das am
31.12.2026 auf Rückfrage gelesene Bauprotokoll des Liebig-2027-Planfalls
weist fünf Korrekturen und die Konfiguration `gfortran_parallel` aus.
Die Versionsprüfung änderte weder Fallquellen noch den laufenden Prozess.

Die Einrichtung verwendet `install/02_palm.sh` und `install/03_palm_meteo.sh`. Auf dem Webknoten
richtet der Installer nur `palm_csd` aus der PALM-Software ein. PALM und PALM-meteo (GPLv3) liegen
außerhalb des Repositorys. [Installationsanleitung](install/README.md#getrennter-betrieb) · [ADR 0002](docs/adr/0002-palm-vorrang.md)

## Software 4. Wie ein Fall entsteht

Standortpaket, Szenario und Wetter bilden die Eingaben. Web, Batch und CLI
binden den Eingabestand in einem Fallrezept. Der Fallbauer erzeugt daraus
Static Driver, Namelist und Fallangaben. Für die LES folgen PALM-meteo, der
Dynamic Driver und bei Bedarf die externe Strahlung. Prozesszahl und
Drucklöser ergeben sich aus dem jeweiligen Fall und der Rechenumgebung.
Abgelegte Ergebnisse, Bericht und Ausgaben führen auf den eingefrorenen
Eingabestand zurück. [Fallrezept](spec/fallrezept.md) · [Laufverwaltung](docs/laufverwaltung.md)
· [Reproduktionspakete](docs/ablage.md#pakete-zum-auswerten-und-nachrechnen).

## Direktlink-Anmeldung

Entfallen mit Schritt C (13.12.2026): `/anmelden#token=…` gehörte zum Tokenmodell. Als Option für Schritt 5 des
Auftrags Nutzerverwaltung (internes Archiv) vorgemerkt: bequeme Gruppenanmeldung ohne Passwort in
der URL.

## Vorgelagertes Fallrezept

Assistenten-Einstieg am 19.11.2026 korrigiert: auch die normalen Formulare
schwebend und verschiebbar; Kartenaktionen behalten die Bearbeitung und
übernehmen die neue Szenariokopie. Admins können gespeicherte Lernpfade
unabhängig vom zugewiesenen Profil als schreibgeschützte Vorschau unter
Simulation oder aus dem Profileditor öffnen. Isolierte Browserprüfung bestätigt
Nichtmodalität, Eingabeerhalt, unveränderte Profilkonfiguration und fehlende
Änderungsaktionen in der Vorschau. Keine aktive Zuordnung oder laufende
Simulation verändert. Die lokale Kursseite wurde im freigegebenen Checkout
`~/edu/gisma-courses/geo-mar-mod-2026` ergänzt; zwölf HTML-Seiten gebaut,
neun Seiten durch Themenblöcke/Untertabs gegliedert. Pandoc-Vergleich bestätigt
unveränderte bestehende Texte und Codebeispiele; vorhandene lokale Kursarbeit
beibehalten. Alle lokalen Links und Anker der zwölf HTML-Seiten geprüft;
Browserprüfung für Untertabs und verlinkte Unterkapitel einschließlich schmaler
PALM-Ansicht bestanden. 40 KlimaCheck-Komponenten-/API-/Strukturprüfungen samt
Browserablauf bestanden; Direktvorschau aus einem anderen aktiven Profil geprüft.

Bachelor-Lernpfad am 19.11.2026 ergänzt: fünf Schritte vom Satelliten-Hotspot
zur physikalischen Oberflächenmodellierung, verschiebbares nicht modales Fenster,
Notizen und Selbstprüfung mit lokalem Textexport. Admin-Baukasten unterstützt
Abschlusskriterien und Kartenaktionen; mitgelieferte Profilvorlagen lassen sich
ohne Überschreiben bestehender Profile und ohne Aktivierungswechsel übernehmen.
Profilvorlage `bachelor_modellieren_2026`
ohne Projekt-/Rechenfreigabe; keine Aktivierung, Gruppe oder Datenkopie eingerichtet.
40 Profil-/API-/Strukturprüfungen einschließlich isolierter Browserprüfung
bestanden. Rein lesende Fallaufnahme: OpenData-Steinmühle hat fünf als fertig
markierte Oberflächenfälle; Ist, Bäume und Entsiegelung stimmen in den geprüften
Gitter-/Wetter-/Zeitmetadaten überein. Ergebnisse nicht fachlich ausgewertet,
keine Simulation gestartet und kein Webserver neu gestartet.
Literatur und Webhilfe aktualisiert; Dokumentationsprüfung weiterhin mit den
drei bekannten fehlenden Zielen. Die angeforderte Quarto-Kursseite samt drei
eigenen SVG-Schemata wurde lokal ohne Renderwarnungen geprüft; Übertragung ins
Kursrepository zunächst durch HTTP 403 des GitHub-Connectors verhindert.

Lehrpfad-Baukasten im Profil-Untertab Assistent ergänzt: vorhandene Schritte
auswählen/ordnen, Titel, Aufgaben, Erklärtexte, bestehende Grafiken und
Feldbeschriftungen anpassen. Bestehende Profile ohne Anpassung bleiben verwendbar.
Browsertest führt eine eigene Konfiguration vom Adminformular bis zur Nutzeransicht
durch und prüft den Erhalt von Einheiten. LES ist zweite Auswahl; Entdecken
entfernt LES und begrenzt neue Vorbereitungen serverseitig auf Oberflächenrechnung.
Manipulierte LES-Anfragen werden auch bei freien Rechenparametern abgewiesen.

Fallbezogener Simulationsassistent ergänzt (18.11.2026, Arbeitsstand): Überblick, Modell,
Wetter, Rechnung, Prüfen mit Eingabeerhalt; neue Fälle und unveränderte Vorlagen
als neue Fassung speichern. Drei klickbare Abläufe mit vorhandenen Grafiken:
Forschung, Unterricht und Entdecken. Einstieg als kleiner Button unter Simulation,
Logs als Untertab; Entdecken öffnet ebenfalls ein eigenes geführtes Fenster.
Admin kann einen Ablauf festlegen;
die Entdecken-Vorlage benötigt vor Verwendung eine Projektzuweisung. Browsertests
prüfen alle Einstiege, feste Felder, Vorlagenbearbeitung, eigene Hofvariante und
den separaten Entdecken-Weg. API-/Kopiertests prüfen Parameter-/Projektgrenzen,
Wetterrechte und unveränderte Eingaben. Keine echten Modellläufe, keine Änderung
lokaler Profil-Dateien oder laufender Web-/PALM-Prozesse.

Technischer 50 × 50-m-Exportvergleich am 18.11.2026 bestanden, ohne Modellstart;
Eingabequellen unverändert. Reproduzierbares Rezept und tatsächliche Befunde:
[Exportprüfung](docs/referenz-exportpruefung.md). Leere Rezept-/Exportbereiche
werden ausgeblendet; Batchrezepte bleiben hier lesend, doppelte Web-Bauaufträge
für denselben Fall sind gesperrt.
Die aktuelle Auswahl wird vor dem Speichern verständlich zusammengefasst.
Isolierter Browsertest prüft Erstellen, gefüllte Anzeige, JSON-Download und erneute
Auswahl sowie tatsächliches Ausblenden leerer Aktionen. Die weitere Kern-Roadmap
(Legacy weiterführen, PALM reduzieren, SOLWEIG) wurde ausdrücklich noch nicht begonnen.

Domain-/Materialexport ergänzt: neue Paketfälle speichern `<fall>_domain.nc`
vor PALM-Anpassungen und binden dessen Hash im Bauprotokoll. Rechnen bietet
GeoPackage, Domain-NetCDF und vollständiges NetCDF-Eingabearchiv an. Lesbare
NetCDF-Gruppen plus bytegetreue Originaldateien; LES ohne Dynamic unvollständig,
Gesamtexport während laufender/wartender Fälle gesperrt. Synthetischer Paketfallbau,
Rundlauf aller Raster/Materialien, analytischer 90°-Raumbezug, Originalbytes,
NetCDF-Packwerte und API-Rechte geprüft (18.11.2026, Arbeitsstand). Keine Prüfung
mit realen Standortdateien und kein echter PALM-Lauf. [Vertrag](spec/modellexport.md).

Sichtbarer Zugang ergänzt: Rechnen erstellt zunächst einen Plan, zeigt das
vollständige Rezept und bietet JSON-Download sowie ein Dropdown gespeicherter
Rezepte. Erst die anschließende Aktion baut genau diesen Plan samt Hash.
Gebauter Fall und reine Planung bleiben unterscheidbar; Projekt-/Profilrechte
gelten auch für Anzeige, Download und Bau. Synthetische API-/Batchtests und
Node-Oberflächentests am 18.11.2026 im Arbeitsstand geprüft; kein Modellstart.

Umgesetzt am 18.11.2026 im Arbeitsstand: `core/klimacheck_core/fallrezept.py`
prüft und vervollständigt den gemeinsamen Vertrag aus [spec/fallrezept.md](spec/fallrezept.md).
Web-Einzelfälle und Batches erhalten vor dem Modellbau `<fall>_rezept.json`.
Die vorgelagerte `projekt.json` des [Projektläufers](site/gemeinsam/scripts/projekt.py)
plant weiterhin Varianten × Klima × Rechenprofile; dessen Batchvorbereitung
verwendet denselben Vertrag. Direkte CLI-Argumente werden zuerst in ein Rezept
übersetzt. `--nur-rezept` erzeugt ausschließlich die Vorbereitung;
`--rezept DATEI` baut daraus, ohne zusätzliche Parameterüberschreibung.

Das Rezept enthält Projekt/Domain/Szenario, alle Recheneinstellungen einschließlich
expliziter automatischer Ableitungsregeln, eingefrorenes Wetter und Szenario,
Ausgabeprofil, Zweck/Tags und gegebenenfalls die PALM-Startkonfiguration.
Eingabeprüfsummen erkennen geänderte Basisdateien und hinzugefügte optionale
Paketdateien. Neue Batchbefehle binden außerdem den Rezepthash; Einzelstarts
verwenden die gespeicherte Startkonfiguration. Reiner CLI-Fallbau ohne diese
Konfiguration startet keine Simulation. Bereits gebaute Fälle werden vom neuen
Fallbau nicht überschrieben, alte Startskripte und Fälle nicht umgeschrieben.

Das nachträgliche `_fall.json` bleibt Bauprotokoll und verweist auf das Rezept
samt Hash. Die rein lesende Adminübersicht zeigt Rezepte auch vor dem Fallbau;
die Ergebnisablage übernimmt Rezept und eingefrorene Eingaben. Vertrags-,
CLI-, Web-, Batch- und Ablagetests mit künstlichen Eingaben; keine echten
Simulationen oder Speicherlasttests gestartet.

Der kleine synthetische technische Referenz-/Exportvergleich wurde am 18.11.2026
ausgeführt; Nachweis und Grenzen stehen in der [Exportprüfung](docs/referenz-exportpruefung.md).
Offen bleiben reale Standort-/Resolver-Fallparität und physikalische Ergebnisvergleiche.
Eine gemeinsame Steuerdatei und bestandene Transporttests belegen diese nicht.

Testabschottung 18.11.2026: Ein bestehender Profil-Katalogtest importierte
unerwartet externes `palm_csd`, weil dessen Pfad bereits als Modulkonstante
vorlag. Die Testfixture sperrt jetzt die externe Ladefunktion selbst;
Katalogtests verwenden ausdrücklich gesetzte Attrappen. Kein Modelllauf wurde
dabei gestartet.

Betriebsprüfung 18.11.2026, Arbeitsstand auf Basis von
`898715f3e8a1353eff91ac7be50469abc1876b91` (Erweiterungen noch uncommittet):
Nur den Webserver für die Adminerweiterung neu gestartet, Admin-API erreichbar
und ohne gemeldete Metadatenfehler. Unmittelbar davor/danach alle acht
PALM-Prozessidentitäten einschließlich Startzeiten unverändert;
laufender Fall `kc_opendata_steinmuehle_ist_5`.
