# KlimaCheck auf einem anderen Rechner einrichten

Die Installationsskripte unterstützen KlimaCheck auf einem Einzelrechner oder getrennt als Web- und
Rechenknoten. Unterstützt sind Debian 13 und Ubuntu 24.04 LTS ([Unterstützte Systeme](#unterstützte-systeme)).

## Textgrafischer Installationsassistent

`bash install/installieren.sh` öffnet ohne Optionen am Terminal die Verwaltung
für Einzelrechner, Web- und Rechenknoten. Zuerst die **Umgebungsdatei** wählen,
dann Rolle, Pfade, Port und Abarbeiter prüfen. **Installationsplan nur ansehen**
zeigt Wirkung und Befehle ohne Änderungen. Die Ausführung verlangt die Eingabe
`AUSFUEHREN`; fehlende Systempakete stoppen den Ablauf. Der Assistent verwendet
keine Rechteerhöhung.

Vor dem Plan einer vollständigen Installation fragt der Assistent die
wichtigsten Einstellungen mit den geladenen Werten als Vorgabe ab:
Rolle, Datenordner, Job- und Batchordner sowie je nach Rolle PALM-Arbeitsordner,
Prozesszahl, Webport, Abarbeiter und Knotenschlüsseldatei. Dazu kommen ein
optionales PALM-Archiv und die vorhandene Dienstauswahl. Unter **Rolle und
Pfade einstellen → Wichtigste Einstellungen mit Vorgaben abfragen** lässt
sich diese Folge auch gesondert öffnen. Weitere Pfade bleiben einzeln einstellbar.

**Der Datenordner ist frei wählbar.** Ohne gespeicherte oder ausdrücklich
gesetzte Angabe gilt `~/klimacheck_daten`; eine eigene Festplatte oder ein
Verzeichnis namens `/datadisk` ist nicht erforderlich. Mit Enter bleibt der
jeweils angezeigte Wert erhalten. Neue abhängige Ablagepfade folgen der
gewählten Datenwurzel, ausdrücklich eingestellte Pfade bleiben sichtbar.
Eigene Pfade absolut eingeben. Die Abfrage selbst verschiebt keine vorhandenen Daten. Der klassische
Dialog `--interaktiv` fragt die Grundeinstellungen jetzt auch für die
Rolle `gesamt` ab; `--rolle` ohne `--interaktiv` bleibt die steuerbare
Kommandozeile ohne Fragen.

### Essential settings (English)

Before showing the plan for a full installation, the assistant asks for
the role, data directory, job and batch directories and, depending on the
role, the PALM working directory, process count, web port, worker and node
key file. It also asks for an optional PALM archive and the existing service
selection. Loaded values are shown as defaults; press Enter to keep them.
The guided sequence is also available under **Configure role and paths**.
Additional paths can still be edited individually.

The data directory is freely selectable. The existing default is
`~/klimacheck_daten`; `/datadisk` and a separate disk are optional. Derived
storage paths follow the selected root, while explicit settings remain
visible. Enter custom paths as absolute paths. Answering the questions does not move existing data. The classic
`--interaktiv` dialogue now also covers the single-machine role `gesamt`;
`--rolle` without `--interaktiv` keeps the non-interactive interface.

```bash
bash install/installieren.sh --assistent --umgebung /absoluter/pfad/umgebung.sh
bash install/installieren.sh --assistent --text --umgebung /absoluter/pfad/umgebung.sh
python3 install/assistent.py --umgebung /absoluter/pfad/umgebung.sh --plan
```

Das Menü bietet Bestandsanzeige, Einzelkomponenten, Wiederaufnahme, getrennte
Installations-/Datenprüfungen sowie die ausdrückliche Verwaltung des zugeordneten
Benutzerdienstes. Die Dienstdatei wird vor Start, Stopp und Neustart gegen die
gewählte Umgebung geprüft. Ein Merge startet den Python-Webserver nicht neu;
den passenden Dienst nach der Komponentenprüfung ausdrücklich neu starten.

Der bisherige Frage-Antwort-Dialog bleibt mit `--interaktiv` verfügbar, die
klassische Kommandozeile mit `--rolle`. Systempakete, Datenfreigaben und Tunnel
sind Betreiberaufgaben. Vollständiges Inventar, Änderungen, Protokolle,
Wiederaufnahme und Grenzen: [Installationsanalyse](../docs/installationsanalyse.md).

## Gemeinsame Ablage und optionale SSH-Vertrauensstellung

Nach Wahl der lokalen Rolle `web` oder `rechner` führt **Gemeinsame Ablage
angeleitet einrichten** durch Speicherort, Server, Freigabepfad, erlaubte
Clientadressen, Konten und Dateirechte. Der Dialog erzeugt konkrete manuelle
Server-/Clientschritte einschließlich dauerhafter Einbindung. Er installiert
keine Systemdienste und verändert keine Systemdateien.

Anschließend auf beiden Knoten den identischen Ablageplan speichern und die
Gegenprobe ausführen: Web vorbereitet → Rechner antwortet → Web bestätigt →
Rechner prüft. Eine falsche NFS-Einbindung wird abgewiesen. Der hinterlegte
Plan gilt auch für die zusätzlichen Prüfungen bei getrennten Installations-
und Knotenstartaufrufen. Bestehende Installationen ohne Plan behalten ihre
bisherigen Verzeichnisprüfungen.

**Optionale SSH-Vertrauensstellung einrichten** leitet die Schlüsselanmeldung
und den SHA-256-Abgleich des öffentlichen Hostschlüssels an. Beide
Anmelderichtungen werden auf dem jeweiligen Knoten eingerichtet und getestet.
SSH-Anmeldung allein schützt keinen daneben laufenden NFS-Verkehr. NFS ist
für das vertrauenswürdige interne Netz vorgesehen; externer Zugriff benötigt
einen ausdrücklich festgelegten gesicherten Transport.

Vollständige Bedienfolge und Grenzen: [Netzeinrichtung](../docs/installations-netz.md).

## Unterstützte Systeme

KlimaCheck unterstützt Debian 13 und Ubuntu 24.04 LTS auf x86-64, gleichwertig nebeneinander. Eines davon
wird nicht empfohlen.

| System | Compiler | Python | Stand | Letzter vollständiger Durchlauf |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | in Prüfung | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | in Prüfung | – |

**Geprüft** steht nur nach einer vollständigen Installation mit `bash install/pruefen.sh --installation` und
`bash install/rauchtest.sh`, mit dem Datum dieses Durchlaufs; sonst steht **in Prüfung**. Compiler und Python sind
die Pakete der Distribution. Die Tabelle folgt der Liste `install/systeme.txt`. `installieren.sh` und `pruefen.sh`
lesen `/etc/os-release` und zeigen System und Stand aus dieser Liste. Auf einem anderen System zeigen sie nur einen
Hinweis; die Einrichtung läuft weiter.

**Systempakete:** Ohne `--ja` prüft der klassische Installer die Pakete und
gibt bei fehlenden Paketen den Installationsbefehl aus; der Assistent verwendet
ebenfalls diesen Prüfmodus. Nur der ausdrücklich gewählte klassische Aufruf
mit `--ja` ruft `sudo apt-get` auf. Die Systemverwaltung stellt die benötigten
Pakete und Berechtigungen bereit. Die Installation beschafft keine Rechte.

**Rechnen ohne Netz:** Eine Rechnung braucht weder Internet noch Netzwerkverbindung; das Laufskript setzt dafür
`OMPI_MCA_oob_tcp_if_include=lo`, wenn nichts anderes gesetzt ist ([Rechnen ohne Netz](../docs/laufverwaltung.md#rechnen-ohne-netz)).
Geprüft mit Open MPI 4.1.6. Für Open MPI 5 (Debian 13) setzt es zusätzlich `PMIX_MCA_ptl_tcp_if_include=lo`, sonst
bricht ein Lauf beim Ende ab, wenn das Netz währenddessen ausgeht, und `PRTE_MCA_hwloc_default_binding_policy=none`,
damit zwei Läufe nicht auf denselben Kernen liegen. Test bei getrenntem Netz (NetworkManager):

```bash
nmcli networking off; sleep 3; OMPI_MCA_oob_tcp_if_include=lo mpirun -n 2 hostname; nmcli networking on
```

Startet `mpirun` und gibt zweimal den Rechnernamen aus, geht der Start ohne Netz.

### Supported systems (English)

KlimaCheck supports Debian 13 and Ubuntu 24.04 LTS on x86-64, side by side and on equal terms; neither is
recommended over the other. The status column uses the same entries as the German table: **geprüft** (tested) only
after a complete installation with `bash install/pruefen.sh --installation` and `bash install/rauchtest.sh`, with
the date of that run; otherwise **in Prüfung** (being tested).

| System | Compiler | Python | Status | Last complete run |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | in Prüfung | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | in Prüfung | – |

The table follows `install/systeme.txt`. `installieren.sh` and `pruefen.sh` read `/etc/os-release` and show system
and status from that list; on any other system they only show a note and the setup continues.
Without `--ja`, the classic installer checks packages and prints the command
for missing ones; the assistant also uses this check mode. Only an explicit
classic invocation with `--ja` calls `sudo apt-get`. The system administrator
provides the required packages and permissions; setup does not obtain privileges.

Computing without a network: a run needs neither the internet nor a network connection; the run script sets
`OMPI_MCA_oob_tcp_if_include=lo` unless something else is set
([Computing without a network](../docs/laufverwaltung.en.md#computing-without-a-network)). Tested with Open MPI 4.1.6.
For Open MPI 5 (Debian 13) it also sets `PMIX_MCA_ptl_tcp_if_include=lo`; otherwise a run fails at its end if the
network goes off meanwhile. It also sets `PRTE_MCA_hwloc_default_binding_policy=none`
so concurrent runs are not bound to the same cores. Test with the network switched off (NetworkManager); if `mpirun` prints the host
name twice, starting without a network works:

```bash
nmcli networking off; sleep 3; OMPI_MCA_oob_tcp_if_include=lo mpirun -n 2 hostname; nmcli networking on
```

## Getrennter Betrieb

Auf jedem Knoten im jeweiligen KlimaCheck-Checkout den Assistenten starten.
Für die folgende klassische Fragefolge `--interaktiv` ergänzen.

```bash
bash install/installieren.sh
```

1. **Gemeinsame Ablage angeleitet einrichten** öffnen und die angezeigten Server-/Clientschritte auf beiden Rechnern durchführen. Für `KC_DATEN`, `KC_JOBS` und
   `KC_BATCHES` dieselben absoluten, aufgelösten Pfade wählen. Standardmäßig liegen die Jobs in
   `KC_DATEN/JOBS` und Aufträge und Batches in `KC_DATEN/batches`. Beide Dienstbenutzer brauchen
   Lese- und Schreibzugriff. Bei NFS müssen Benutzer- und Gruppenkennung zusammenpassen.
2. **Webknoten einrichten.** `web` wählen und die Pfade bestätigen. Der Installer prüft die Systempakete,
   richtet die Python-Umgebung ein und verwendet für den PALM-Baumkatalog `palm_csd` aus dem geprüften
   PALM-Archiv oder aus der vorhandenen lokalen Installation (`KC_PALM_CSD`). Der Webdienst bindet
   standardmäßig an `127.0.0.1:8008`. Die Nutzerdatenbank liegt lokal auf dem Webknoten.
3. **Koppeln.** Die auf dem Webknoten erzeugte Schlüsseldatei vertraulich auf den Rechenknoten kopieren.
   Die Vorgabe auf jedem Rechner ist `knoten.schluessel` neben der lokalen `umgebung.sh`. Beide Dateien
   brauchen den gleichen Inhalt. Die lokale Kopie muss dem Dienstbenutzer gehören und Modus `600` haben.
4. **Rechenknoten einrichten.** `rechner` wählen und dieselben Ablagepfade angeben. Der Installer prüft
   die lokale Schlüsseldatei und richtet PALM und PALM-meteo ein. Er stellt die PALM-Pfade auf den
   gemeinsamen Jobordner und den lokalen Arbeits- und Temporärordner ein. Bei einer vorhandenen
   PALM-Konfiguration sichert er die ursprüngliche Datei als `.palm.config.gfortran_default.vor-knoten`.
5. **Dienst wählen.** `vorbereiten` schreibt die systemd-Benutzereinheit, `starten` aktiviert und startet
   sie über `systemctl --user`. `nein` richtet nur die Installation ein. Die Einheiten heißen
   `klimacheck-web.service` und `klimacheck-rechenknoten.service`. Der Benutzer-Dienstmanager muss
   verfügbar sein. Ob er schon beim Systemstart läuft, hängt von der Rechnerkonfiguration ab.
   Laufende Dienste übernehmen geänderte Einstellungen beim nächsten Neustart. Vor einem Wechsel
   der gemeinsamen Pfade laufende Aufträge abschließen lassen und beide Dienste beenden.

Der Installer prüft die Debian-/Ubuntu-Pakete der gewählten Rolle. Fehlende Pakete können mit dem
ausgegebenen apt-Befehl oder mit `bash install/installieren.sh --interaktiv --ja` eingerichtet werden.
Auf dem Rechenknoten gehören dazu Compiler, CMake, Make, MPI, NetCDF-C und -Fortran, FFTW, GDAL und
Python. PALM-meteo und KlimaCheck erhalten eigene Python-Umgebungen. Vorhandene lokale Einstellungen und der
Knotenschlüssel werden bei gleicher Rolle wiederverwendet. Für eine zweite Rolle im selben Benutzerkonto
eine eigene Datei über `KC_UMGEBUNG` wählen. Lokale PALM-, Python- und Dienstkonfiguration gehören
außerhalb der gemeinsamen Ablage. Bei einem Ausfall der Freigabe prüft der Startbefehl die erwarteten
Verzeichnisse erneut. Welche Freigabe unter dem gemeinsamen Pfad eingehängt ist, stellt der Betrieb sicher.

Ohne Dialog lassen sich Pfade vorgeben und die Rolle explizit auswählen.

```bash
KC_DATEN=/srv/klimacheck_daten bash install/installieren.sh --rolle web --dienst vorbereiten
KC_DATEN=/srv/klimacheck_daten bash install/installieren.sh --rolle rechner --dienst vorbereiten
bash install/pruefen.sh
```

`--archiv DATEI` verwendet ein lokales PALM-Archiv. Ohne Dienst im Vordergrund mit
`bash install/knoten_starten.sh web` oder `bash install/knoten_starten.sh rechner` starten. Bei einer
abweichenden Umgebungsdatei `KC_UMGEBUNG` auch vor diesen Aufrufen und vor `install/pruefen.sh` setzen.
Die Webprüfung ruft den deutschen Sprachkatalog in der Webanwendung ab und prüft HTTP-Status und Inhalt.
Für einen einzelnen Abfragetakt des Rechenknotens `--einmal` anhängen. Dieser Aufruf kann einen wartenden
Auftrag übernehmen.

[Verteilter Betrieb](../docs/verteilter-betrieb.md#erster-durchstich-einzelstart)

### Abnahme auf zwei Rechnern

1. Auf beiden Rechnern denselben KlimaCheck-Arbeitsstand verwenden und eine gemeinsame **Testablage**
   mit einem bekannten, kleinen Standortpaket unter demselben absoluten Pfad bereitstellen. Vom einen
   Rechner eine Testdatei anlegen und vom anderen lesen. Auf beiden als jeweiliger Dienstbenutzer
   Lese- und Schreibzugriff prüfen.
2. Den Installer zuerst als `web` und nach der Schlüsselübertragung als `rechner` ausführen. Für eine
   Neuinstallationsprüfung frische lokale Arbeitsordner (`KC_DEV`), eine frische KlimaCheck-venv
   (`KC_VENV`) und bei bestehenden Installationen eine eigene Umgebungsdatei (`KC_UMGEBUNG`) nutzen.
   Der Aufruf `bash install/installieren.sh --interaktiv --ja` umfasst die Einrichtung fehlender
   Systempakete. Die lokale Schlüsseldatei aus dem vom Webinstaller genannten Pfad vertraulich in
   die lokale Konfiguration des Rechenknotens kopieren. Modus `600` setzen. Im Dialog für diesen Test
   `Benutzerdienst: nein` wählen. Auf beiden Rechnern muss `bash install/pruefen.sh` mit Rückgabewert 0 enden.
3. Auf dem Webknoten `bash install/knoten_starten.sh web` starten. Mit den Standardwerten muss
   `curl -fsS http://127.0.0.1:8008/api/sprache/de` auf dem Webknoten den Sprachkatalog liefern.
   Wenn der Browser auf einem anderen Rechner läuft, dort `ssh -N -L 18008:127.0.0.1:8008 BENUTZER@WEBKNOTEN`
   ausführen und `http://127.0.0.1:18008` öffnen.
4. Im Browser beim kleinen Teststandort und der Variante **Ist** ein neues Rezept im **Oberflächenmodus**
   speichern und **Mit diesem Rezept starten** wählen. Der Rechenknoten bleibt zunächst aus. Der Auftrag
   muss unter `$KC_BATCHES/.auftraege/neu/` liegen und die Oberfläche zeigt, dass der Rechenknoten sich
   noch nicht meldet. Dann auf dem Rechenknoten `bash install/knoten_starten.sh rechner` starten.
   In `.auftraege/knoten/` muss eine aktuelle Herzschlagdatei erscheinen. Der wartende Auftrag soll
   selbstständig übernommen und der Fall gebaut und gerechnet werden.
5. Nach dem Lauf muss der Browser die Ergebnisansicht für diesen Fall laden. Im gemeinsamen Jobordner
   `$KC_JOBS/<fall>` müssen `FERTIG`, `palmrun.log` und NetCDF-Ausgaben in `OUTPUT/` vorliegen. Im
   Auftragsspeicher muss die Auftragsdatei unter `.auftraege/fertig/` liegen. Bei einem Abbruch zuerst
   `.auftraege/fehler/` sowie `fall_bauen.log`, `starten.log` und `palmrun.log` im Jobordner prüfen.
6. Anschließend einen bekannten **LES-Fall** mit derselben Vorgehensweise rechnen. Für die Abnahme von
   PALM-meteo zusätzlich prüfen, dass `pmeteo.log` und `INPUT/<fall>_dynamic` entstanden sind und der
   Lauf mit Ergebnis abschließt. Der Oberflächenmodus verwendet den dynamischen Treiber nicht.

Bei eigener Umgebungsdatei `KC_UMGEBUNG` für Installation, Prüfung und Start im jeweiligen Terminal
exportieren. Wer den Betrieb als Benutzerdienste abnimmt, beendet nach dem ersten Durchlauf die
Vordergrundprozesse, wählt im Installer auf den Testknoten `starten` und prüft den Dienststatus mit
`systemctl --user is-active klimacheck-web.service` auf dem Webknoten bzw. mit
`systemctl --user is-active klimacheck-rechenknoten.service` auf dem Rechenknoten. Danach einen neuen
Auftrag über den Browser starten und bis zum sichtbaren Ergebnis verfolgen.

## Erstinstallation auf einem Einzelrechner

Im lokalen KlimaCheck-Checkout ausführen. Für einen unabhängigen Test eigene
Daten-, PALM-Arbeits- und Konfigurationspfade verwenden. Die Anleitung zum
getrennten Betrieb steht oben.

```bash
bash install/installieren.sh --rolle gesamt --ja
bash install/pruefen.sh --installation
bash install/rauchtest.sh
bash web/starten.sh
```

Nach der KlimaCheck-Einrichtung und vor der Abschlussprüfung fragt der Installer
ein noch fehlendes Adminpasswort ab (mindestens 12 Zeichen, zweimal) und legt dafür
`KC_ADMIN_PASSWORT_HASH` und einen Sitzungsschlüssel in der Umgebungsdatei an. Ein vorhandener Hash bleibt; für
eine unbeaufsichtigte Installation kann ein fertiger Hash in `KC_ADMIN_PASSWORT_HASH` übergeben werden.
„Installation geprüft“ meldet er nur, wenn alle Schritte gelaufen sind und `pruefen.sh --installation` nichts
vermisst. Vorhandenes PALM (Quelltext, `MAKE_DEPOSITORY_gfortran_default` und `_gfortran_parallel`, paralleles
netcdf-fortran) erkennt er an Version und Build-Prüfung (`ldd`) und meldet „PALM vorhanden, übersprungen“. Ein
zweiter Lauf kann diese Bausteine überspringen, wenn die vorhandenen Artefakte
ihre jeweiligen Prüfungen bestehen. Die KlimaCheck-venv wird nur übersprungen,
wenn Anforderungs-Prüfsumme und Importprüfung passen. PALM-meteo prüft seine
Patches und seine getrennte Python-Umgebung weiterhin.

Der Rauchtest legt bei Bedarf den synthetischen **KlimaCheck-Testhof** an und
rechnet darin einen PALM-Fall im Oberflächenmodus. Er legt den Ergebnisbericht
in der Datenablage ab und gibt die Laufkennung aus. Im Browser auf
`http://127.0.0.1:8008` den Lauf unter **Ergebnisse** öffnen und Karte und
Bericht prüfen. Für einen Test neben einer laufenden Instanz eine eigene `KC_UMGEBUNG` mit
eigenen `KC_DATEN`, `KC_PALM_ARBEIT`, `KC_JOBS` und `KC_BENUTZER` verwenden.
Für den Test-Webserver dort einen anderen Port setzen, beispielsweise `KC_PORT=18008`.

Das aus KlimaCheck v0.8 abgeleitete Projekt **KlimaCheck-Schulhof** ist eine
zweite Option. Wenn es in der Datenablage installiert ist, verwendet der
Rauchtest dieses Projekt. Aus einem vorhandenen Paket lässt es sich separat
anlegen. Den Platzhalter durch den Pfad zum bisherigen Paketordner ersetzen.

```bash
"$KC_VENV/bin/python" install/beispiel.py --quelle /pfad/zum/legacy_hof
```

Vor diesem Aufruf die zum Ziel gehörende Umgebungsdatei laden. Das separat erhältliche Projektarchiv kann direkt unter
`$KC_DATEN/projekte/` entpackt werden. Die Kopie hat die Projektkennung `klimacheck_schulhof`, erhält die Raster des bisherigen
Pakets und dokumentiert ihre Herkunft. [Früheres Lehrangebot](https://github.com/OGERHub/KlimaCheck-Schulhof)

### Vorhandene Installation und Daten übernehmen

Am bisherigen Rechner die passende Umgebungsdatei selbst laden, damit
`KC_DATEN` gesetzt ist; `daten_packen.sh` lädt sie nicht selbst. Dann
`bash install/daten_packen.sh /absoluter/pfad/zum/archiv.tar.gz` aufrufen und
das Archiv am neuen Rechner im Elternordner des gewünschten `KC_DATEN`
entpacken. Pfade im Installer für die bestehende Datenablage setzen.
Das Archiv umfasst die vorhandenen Teilbäume `projekte`, `gemeinsam`,
`pakete`, `szenarien`, `antriebe`, `.git` und `.gitignore`. Externe Ablagen,
Jobs, Batches, Warteschlangen, Instanzordner und Protokolle werden damit
nicht vollständig gesichert. Die Aufnahme erfolgt ohne Konsistenzsperre;
für eine zusammengehörige Sicherung den Schreibbetrieb vorher geordnet anhalten.

`daten_umziehen.sh` ist ein getrenntes manuelles Werkzeug. Es verschiebt
die Datenwurzel und ruft anschließend die KlimaCheck-Einrichtung auf.
Es prüft eine ältere Warteschlange und Batch-PIDs unter der bisherigen
Standardablage, nicht vollständig die heutigen Aufträge oder frei gewählte
Batchpfade. Es ist deshalb keine vollständige Prüfung auf laufende Arbeit.
Die Standardableitungen für Pakete, Szenarien, Batches und Protokoll werden
neu gesetzt; andere gespeicherte Pfade, insbesondere ein eigener Jobpfad,
müssen nach dem Umzug geprüft werden. Der Umzug ändert die Daten tatsächlich
und ist kein Vorschau- oder Archivaufruf.

Wenn das geprüfte PALM-Archiv lokal vorliegt, kann der Installer es mit
`--archiv DATEI` verwenden. Der Quellstand und seine Prüfsumme sind festgelegt.

#### Umzug per rsync vom alten zum neuen Rechner

Statt des Archivs lassen sich die Daten auch mit `rsync` holen (creu 27.12.2026). Die Befehle laufen auf dem neuen
Rechner, nachdem der Installer dort durchgelaufen ist und seine Umgebung geladen wurde.
`ALT` ist der Zugang zum alten Rechner, `ALTE_DATEN` sein `KC_DATEN`,
`ALTE_JOBS` sein Jobordner (`KC_JOBS`) und `ALTE_BENUTZERDATEI` seine Zugangsdatei.
`KC_DATEN`, `KC_JOBS` und `KC_BENUTZER` stehen in der Umgebung des neuen Rechners.

```bash
ALT=benutzer@alter-rechner
ALTE_DATEN=/pfad/zur/alten/datenablage
ALTE_JOBS=/pfad/zum/alten/jobordner
ALTE_BENUTZERDATEI=/absoluter/pfad/zur/alten/benutzer_profile.json
# Projekte und gemeinsame Daten, ohne die Sicherungen
rsync -a "$ALT:$ALTE_DATEN/projekte/" "$KC_DATEN/projekte/"
rsync -a --exclude=/sicherungen/ "$ALT:$ALTE_DATEN/gemeinsam/" "$KC_DATEN/gemeinsam/"
# Zugangsdatei (KC_BENUTZER)
rsync -a "$ALT:$ALTE_BENUTZERDATEI" "$KC_BENUTZER"
# ausgewählte Läufe, ohne Sicherungsdaten
rsync -a --exclude=RESTART/ "$ALT:$ALTE_JOBS/FALL" "$ALT:$ALTE_JOBS/FALL_*" "$KC_JOBS/"
```

Nicht kopiert werden die Instanzordner (etwa `0.2`), `warteschlange`, `batches`, `protokoll` und
`gemeinsam/sicherungen`; sie gehören zum Betrieb des alten Rechners. `FALL` steht für die Kennung eines Laufs; die
Dateien mit dieser Kennung am Anfang gehören dazu. Ohne `RESTART/` lässt sich ein übernommener Lauf nicht
weiterrechnen, nur ansehen oder neu starten.

Die Befehle kopieren ausdrücklich nur Projekte, den ausgewählten gemeinsamen
Bestand, die angegebene Zugangsdatei und ausgewählte Jobs. Sie sind kein
Ersatz für alle Inhalte des Datenarchivs; etwa eigenständige Altablagen,
Antriebsordner und Daten-Git werden hier nicht zusätzlich übernommen.

- `~/.config/klimacheck/umgebung.sh` **nicht** kopieren: Sie beschreibt Pfade, PALM-Fassung und Kernzahl des alten
  Rechners. Der Installer schreibt sie am neuen Rechner neu.
- Der alte Rechner bleibt bis zum Wechsel gültig. Was dort nach dem Kopieren entsteht, fehlt am neuen Rechner.
- Ein Fall behält die Kernzahl aus seinem Rezept. Auf einem Rechner mit mehr Kernen rechnet ein übernommener Fall
  also mit der alten Zahl.

#### Moving to a new machine with rsync (English)

Instead of the archive, the data can be fetched with `rsync` (creu 27.12.2026). Run the commands on the new machine
after the installer has finished there. `ALT` is the login to the old machine, `ALTE_DATEN` its `KC_DATEN`,
`ALTE_JOBS` its job folder (`KC_JOBS`) and `ALTE_BENUTZERDATEI` its account file;
`KC_DATEN`, `KC_JOBS` and `KC_BENUTZER` come from the environment of the new machine. The
commands are the same as in the German block above:

```bash
ALT=user@old-machine
ALTE_DATEN=/path/to/old/data
ALTE_JOBS=/path/to/old/jobs
ALTE_BENUTZERDATEI=/absolute/path/to/old/benutzer_profile.json
# projects and shared data, without the backups
rsync -a "$ALT:$ALTE_DATEN/projekte/" "$KC_DATEN/projekte/"
rsync -a --exclude=/sicherungen/ "$ALT:$ALTE_DATEN/gemeinsam/" "$KC_DATEN/gemeinsam/"
# access file (KC_BENUTZER)
rsync -a "$ALT:$ALTE_BENUTZERDATEI" "$KC_BENUTZER"
# selected runs, without restart data
rsync -a --exclude=RESTART/ "$ALT:$ALTE_JOBS/FALL" "$ALT:$ALTE_JOBS/FALL_*" "$KC_JOBS/"
```

Do not copy the instance folders (such as `0.2`), `warteschlange`, `batches`, `protokoll` and
`gemeinsam/sicherungen`; they belong to the operation of the old machine. `FALL` is the identifier of a run; the
files starting with this identifier belong to it. Without `RESTART/` a copied run cannot be continued, only viewed or
started again.

The commands copy only projects, the selected shared data, the explicitly
chosen account file and selected jobs. They do not replace the full data
archive; separate legacy storage, forcing directories and the data Git
history are not additionally included here. Load the new machine's environment
first and set the old paths explicitly; neither data directory must be `/datadisk`.
Before running `daten_packen.sh`, load the old environment yourself; that
script does not load it. It archives the present projects, shared data,
package/scenario/forcing storage and data Git files, with no consistency lock.
The separate `daten_umziehen.sh` really moves data. Its checks cover older
queue and batch locations, not all current or customised work queues, and
custom job paths are not automatically rewritten.

- Do **not** copy `~/.config/klimacheck/umgebung.sh`: it describes paths, PALM build and core count of the old
  machine. The installer writes it anew on the new machine.
- The old machine stays valid until the switch. Anything created there after copying is missing on the new machine.
- A case keeps the core count from its recipe. On a machine with more cores, a copied case therefore runs with the
  old number.

## Compileroptionen von PALM

Eine neue `.palm.config.gfortran_default` übernimmt die Compileroptionen aus PALMs Testbau-Vorlage (PALM 25.10.1,
`packages/palm/model/tests/builds/gfortran_default/build_config.yml`), wie auf dem bisherigen Arbeitsrechner:

- `%compiler_options`: `options.default`, also `-cpp -O3 -ffpe-trap=invalid,zero,overflow -fimplicit-none -g
  -fbacktrace` mit allen Warnoptionen (`-Wall -Wextra -pedantic -Wno-…`) und `-ffree-line-length-none`;
- `%compiler_options_rrtmg`: `rrtmg_options.default`, also `-cpp -O3 -ffpe-trap=invalid,zero,overflow -g -fbacktrace`.

PALMs eigener Installer schreibt in `.palm.config.default` stattdessen `-Ofast`. Das entfällt in beiden Zeilen; die
Include-Pfade (`-I …`) des Rechners bleiben. Mit `-ffpe-trap` bricht PALM bei einer ungültigen Rechenoperation
(Division durch null, Überlauf, ungültiger Wert) ab, statt weiterzurechnen. **`-Werror` entfällt**: Es macht aus
jeder Warnung beim Übersetzen einen Fehler; neuere GCC-Fassungen können neue Warnungen melden, und Warnungen ändern
das Ergebnis nicht. Die Optionen stehen an einer Stelle (`PALM_COMPILEROPTIONEN` in `install/konfiguration.py`); das
Installationsprotokoll nennt sie. Ebenfalls wie auf dem Arbeitsrechner:

- `%cpp_options` erhält `-D__netcdf4` und `-D__netcdf4_parallel`, falls sie fehlen; die übrigen Angaben bleiben.
  Ohne `__netcdf4_parallel` bricht PALM ab, sobald die Flächenausgabe nach NetCDF schreibt (Meldung `SDO0004`);
  jede LES von KlimaCheck fordert diese Ausgabe an.
- In `%linker_options` und `%linker_options_rrtmg` entfällt `-Ofast`; die Bibliotheken bleiben. Mit `-Ofast` bindet
  gcc beim Linken `crtfastmath.o` ein, das sehr kleine Zahlen auf null setzt.

`%c_compiler_options` bleibt. `02b_palm_parallel.sh` und die CPU-Stufen leiten davon ab.
Die Compileroptionen einer vorhandenen Konfiguration werden nicht umgestellt;
der Rechenknoten kann ihre Ablagepfade mit Sicherung anpassen.

## PALM-Übersetzung nach CPU-Stufe

Vorgabe bleibt die konservative Übersetzung: gfortran ohne `-march`, also mit seiner Vorgabe
`-march=x86-64 -mtune=generic`. Der Befehlssatz bleibt auf der x86-64-Basis;
passende Laufzeitbibliotheken bleiben erforderlich. Zusätzlich kann `02b_palm_parallel.sh` eine
Fassung für die CPU bauen (`core/klimacheck_core/palm_stufe.py`, creu 25.12.2026):

| Stufe | Compileroption | Braucht |
| --- | --- | --- |
| `konservativ` | keine (gfortran-Vorgabe) | jede x86-64-CPU |
| `v2` | `-march=x86-64-v2` | SSE4.2, POPCNT |
| `v3` | `-march=x86-64-v3` | AVX2, FMA |
| `v4` | `-march=x86-64-v4` | AVX-512 |
| `nativ` | `-march=native` | alle Befehle der CPU, auf der übersetzt wird |

- **Abfrage.** Vor dem Setzen der Compileroptionen liest das Skript `/proc/cpuinfo` und fragt gfortran ab. Angeboten
  wird nur, was alle Kerne können (bei Hybrid-CPUs mit P- und E-Kernen die Schnittmenge) und wofür ein Probeprogramm
  mit den Optionen übersetzt und läuft. `nativ` entfällt, wenn Kerne verschiedene Merkmale haben. Nur die Abfrage:
  `PYTHONPATH=core python3 -m klimacheck_core.palm_stufe abfragen`.
- **Bestätigung.** Am Terminal fragt das Skript nach der Stufe. Vor einer optimierten Stufe nennt es CPU, Optionen und
  Folgen: Die Fassung läuft auf älteren CPUs nicht, Ergebnisse weichen in den letzten Stellen ab, die Vektorisierung
  kann neue Abbrüche auslösen. Bestätigt wird mit dem Namen der Stufe. Ohne Terminal, ohne Antwort oder bei
  unbekannter CPU bleibt es konservativ. Unbeaufsichtigt:
  `bash install/installieren.sh --rolle gesamt --palm-stufe nativ --palm-stufe-bestaetigt` oder
  `KC_PALM_STUFE=nativ KC_PALM_STUFE_BESTAETIGT=1 bash install/02b_palm_parallel.sh`. Im Assistenten:
  **Konfiguration → PALM-Übersetzung nach CPU**.
- **Eigene Fassung.** Die Stufe bekommt `.palm.config.gfortran_parallel_<stufe>` (die Optionen hängen an
  `%compiler_options` und `%compiler_options_rrtmg`) und ein eigenes `MAKE_DEPOSITORY_gfortran_parallel_<stufe>`,
  nie einen Link. Daneben liegt `MAKE_DEPOSITORY_gfortran_parallel_<stufe>.stufe.json` mit CPU, Stufe, Optionen und
  Compilerversion. Die konservative Konfiguration und ihr Depository bleiben unverändert.
- **Vorgabe.** Konservativ bleibt die Vorgabe, bis die Stufe zusätzlich bestätigt ist: `--palm-stufe-vorgabe` oder
  `KC_PALM_STUFE_VORGABE=1`; dann schreibt `04_klimacheck.sh` `KC_PALMRUN_OPTIONEN` mit
  `-c gfortran_parallel_<stufe>`. Zurück ohne Neuübersetzung: `KC_PALM_STUFE_VORGABE=0 bash install/04_klimacheck.sh`.
- **Vor jedem Start** (Warteschlange, Rechenknoten, Rauchtest) prüft KlimaCheck, ob die CPU die Stufe kann; sonst
  kommt die Meldung `msg.palm_level.cpu_unsupported` statt eines Abbruchs mit SIGILL. Eine Sicherung lässt sich nur
  mit derselben Fassung fortsetzen (`msg.palm_level.backup_other_build`). `fall.json` (`palm_fassung`) und der Bericht
  nennen Konfiguration, Stufe und Optionen. `pruefen.sh` prüft die Fassung der Stufe und die der Vorgabe,
  `rauchtest.sh` rechnet mit `KC_PALM_STUFE` die Fassung der Stufe, `umgebung_ableiten.sh` mit `STUFE=<stufe>` eine
  Instanz auf ihr. Die PALM-Quelltextkorrektur je LES liest die Quelle aus dem Depository der jeweiligen Konfiguration.

### PALM compiler options (English)

A new `.palm.config.gfortran_default` takes its compiler options from PALM's test build template (PALM 25.10.1,
`packages/palm/model/tests/builds/gfortran_default/build_config.yml`), as on the previous work computer:
`%compiler_options` from `options.default` (`-cpp -O3 -ffpe-trap=invalid,zero,overflow -fimplicit-none -g
-fbacktrace`, all warning options and `-ffree-line-length-none`), `%compiler_options_rrtmg` from
`rrtmg_options.default` (`-cpp -O3 -ffpe-trap=invalid,zero,overflow -g -fbacktrace`). PALM's own `-Ofast` is dropped
in both lines; the computer's include paths stay. With `-ffpe-trap`, PALM stops at an invalid floating-point
operation instead of computing on. **`-Werror` is dropped**: it turns every compiler warning into an error; newer GCC
versions can report new warnings, and warnings do not change the result. The options are kept in one place
(`PALM_COMPILEROPTIONEN` in `install/konfiguration.py`) and named in the installation log. Also as on the work
computer: `%cpp_options` gets `-D__netcdf4` and `-D__netcdf4_parallel` if they are missing (without
`__netcdf4_parallel`, PALM stops as soon as the surface output writes to NetCDF, message `SDO0004`; every KlimaCheck
LES requests this output), and `-Ofast` is dropped from `%linker_options` and `%linker_options_rrtmg` (with
`-Ofast`, gcc links `crtfastmath.o`, which sets very small numbers to zero); the libraries stay.
`%c_compiler_options` stays. An existing configuration keeps its compiler options;
the compute-node setup can adjust its storage paths after saving a backup.

### PALM compilation by CPU level (English)

The conservative compilation remains the default: gfortran without `-march`, that is its default
`-march=x86-64 -mtune=generic`. Its instruction set remains at the x86-64 baseline;
compatible runtime libraries are still required. In addition, `02b_palm_parallel.sh` can build a
version for the CPU (`core/klimacheck_core/palm_stufe.py`): `v2` (`-march=x86-64-v2`, SSE4.2, POPCNT), `v3`
(`-march=x86-64-v3`, AVX2, FMA), `v4` (`-march=x86-64-v4`, AVX-512) or `nativ` (`-march=native`).

- **Query.** Before the compiler options are set, the script reads `/proc/cpuinfo` and queries gfortran. Only levels
  that all cores support (on hybrid CPUs the intersection of P and E cores) and for which a test program compiles and
  runs are offered. `nativ` is not offered when cores have different features.
- **Confirmation.** At a terminal the script asks for the level. Before an optimised level it names the CPU, the
  options and the consequences: the build does not run on older CPUs, results differ in the last digits, and
  vectorisation can cause new aborts. You confirm by typing the name of the level. Without a terminal, without an
  answer or with an unknown CPU the compilation stays conservative. Unattended:
  `bash install/installieren.sh --rolle gesamt --palm-stufe nativ --palm-stufe-bestaetigt`. In the assistant:
  **Configuration → PALM compilation by CPU**.
- **Own build.** The level gets `.palm.config.gfortran_parallel_<level>` and its own
  `MAKE_DEPOSITORY_gfortran_parallel_<level>`, never a link, with `MAKE_DEPOSITORY_gfortran_parallel_<level>.stufe.json`
  (CPU, level, options, compiler version) next to it. The conservative configuration stays unchanged.
- **Default.** Conservative remains the default until the level is confirmed again with `--palm-stufe-vorgabe` or
  `KC_PALM_STUFE_VORGABE=1`. Switch back without recompiling: `KC_PALM_STUFE_VORGABE=0 bash install/04_klimacheck.sh`.
- **Before every start** KlimaCheck checks that the CPU supports the level and reports `msg.palm_level.cpu_unsupported`
  instead of aborting with SIGILL. A save point can only be continued with the same build. `fall.json`
  (`palm_fassung`) and the report name configuration, level and options.

## Schritte

| Skript | Was | Ergebnis |
| --- | --- | --- |
| `01_systempakete.sh` | Rollenabhängige apt-Pakete prüfen, mit `--ja` installieren (sudo) | Python mit venv, auf Rechen- und Einzelknoten zusätzlich Compiler, MPI, NetCDF (seriell und parallel: `libnetcdf-mpi-dev`, `libhdf5-mpi-dev`), FFTW, CMake und GDAL |
| `02_palm.sh` | PALM-Archiv des festgelegten Commits holen, SHA-256 prüfen, mit dem PALM-Installer bauen und `palmbuild -c gfortran_default` ausführen. `--nur-csd` entpackt den Baumgenerator für den Webknoten. Vorhandenen Quelltext und Build mit bestandener `ldd`-Prüfung überspringt er („PALM vorhanden, übersprungen“). | Quelltext, `palmrun` und lokale PALM-Konfiguration oder `palm_csd` |
| `02b_palm_parallel.sh` | Ab 0.2, von `installieren.sh` nach `02_palm.sh` aufgerufen: netcdf-fortran gegen paralleles NetCDF-C (`libnetcdf-mpi-dev`, `libhdf5-mpi-dev`) bauen, paralleles Schreiben prüfen, `.palm.config.gfortran_parallel` ableiten und `palmbuild -c gfortran_parallel`. Für die PALM-Flächenausgabe; Läufe, `pruefen.sh` und Rauchtest nutzen diese Konfiguration (`core/klimacheck_core/laufzeit.py`). Danach auf Wunsch eine zusätzliche Fassung nach CPU-Stufe (Abschnitt oben). | `~/dev/_palm_libs/netcdf-fortran-4.5.4-mpi`, `MAKE_DEPOSITORY_gfortran_parallel/palm`, optional `MAKE_DEPOSITORY_gfortran_parallel_<stufe>/palm` |
| `03_palm_meteo.sh` | Fehlendes PALM-meteo aus dem PALM-Quelltext kopieren, beide KlimaCheck-Patches prüfen/anwenden, Importtest. Bei nötiger Einrichtung eigene venv (numpy, cftime, netCDF4 darin; pip mit Timeout 120 s, 10 Wiederholungen); eine vorhandene venv mit Systempaketen wird nur bei gescheitertem Importtest neu angelegt. | `~/dev/_palm_meteo/.venv/bin/pmeteo` |
| `04_klimacheck.sh` | KlimaCheck-venv (`scripts/venv_anlegen.sh`), Datenordner, Umgebungsdatei (`KC_HOST=127.0.0.1`; bricht ab, solange `KC_PUBLIC_MODE` oder `KC_ZUGANG` darin stehen) | `<repo>/.venv`, `~/.config/klimacheck/umgebung.sh` |
| `pruefen.sh` | Werkzeuge und Datenpfade der eingerichteten Rolle prüfen; nach jedem Update des Repositorys ausführen, weil neue PALM-meteo-Patches erst `03_palm_meteo.sh` anwendet (fehlende meldet auch der Webserver beim Start und in der Admin-Pipeline). Bei `gesamt` ohne `--installation` zusätzlich Datenmanifest und Tests. `--installation` prüft Komponenten und Grundordner auch bei einer leeren Datenablage. `--rauchtest` rechnet ein Beispiel und erzeugt den Bericht. | Liste ok/FEHLT, Rückgabewert 0 nur ohne Fehlendes |
| `daten_umziehen.sh` | Datenordner tatsächlich verschieben und die Umgebung neu schreiben; prüft ältere Warteschlangen-/Batchpfade, keine vollständige heutige Arbeitsprüfung. Eigene Jobpfade gesondert prüfen. | `bash install/daten_umziehen.sh <ziel>` |
| `daten_packen.sh` | auf dem alten Rechner: Datenordner packen (Projekte, Gemeinsames, Altablage, git-Verlauf) | `klimacheck_daten_<datum>.tar.gz` |
| `umgebung_ableiten.sh` | Zweite Instanz auf demselben Rechner (Entwicklung neben dem Betrieb): eigene Umgebungsdatei mit eigener Warteschlange und eigenem Abarbeiter (`KC_BATCHES` unter `$KC_DATEN/<instanz>/`) und der PALM-Konfiguration dieses Repositorys in `KC_PALMRUN_OPTIONEN`; Projekte, Szenarien und Zugang bleiben gemeinsam; Jobs und Batches sind getrennt und `KC_ABARBEITER=0`. Ohne eigene Datei teilen sich beide Instanzen Warteschlange und Abarbeiter, dann startet der zuerst gestartete Server auch die Fälle der anderen. | `~/.config/klimacheck/umgebung-0.2.sh`; Start mit `KC_UMGEBUNG=… KC_PORT=18008 bash web/starten.sh` |

Die vollständige Einrichtung endet mit `pruefen.sh --installation`. Der Gesamttest
mit Datenmanifest bleibt separat `bash install/pruefen.sh`; ein leerer neuer
Datenordner hat noch kein solches Manifest. Die Einrichtung ist wiederholbar. Das UTC-Protokoll `install_<zeit>.log` liegt bei getrenntem Betrieb
in `protokoll/` neben der Umgebungsdatei und bei `gesamt` unter `$KC_DATEN/protokoll/`.

## Pfade

Vorgaben über Umgebungsvariablen vor dem Aufruf änderbar (`install/lib.sh`):
`KC_DEV` (`~/dev`), `KC_PALM_SRC`, `KC_PALM_BUILD`, `KC_PALM_ARBEIT` (`~/dev/_palm_runs`),
`KC_PMETEO`, `KC_DATEN` (`~/klimacheck_daten`; Wurzel des Datenordners, frei wählbar; [Ablage](../docs/ablage.md)), `KC_VENV`, `KC_KERNE` (aus physischen Leistungskernen abgeleitete Zweierpotenz, bei fehlender Erkennung 8; höchste Zahl der
PALM-Prozesse je Lauf; kleine Gebiete rechnen mit weniger, [Laufverwaltung](../docs/laufverwaltung.md)). `04_klimacheck.sh` schreibt sie nach `~/.config/klimacheck/umgebung.sh`
(`KC_UMGEBUNG`); `web/starten.sh` liest diese Datei, damit gelten sie auch für Batchläufe.
Für Burntest und Hand-Starts vorher `source ~/.config/klimacheck/umgebung.sh`.

`KC_REPO` muss das Repository sein, in dem das Skript liegt: `installieren.sh`, `knoten_starten.sh`, `rauchtest.sh`,
`pruefen.sh`, `03_palm_meteo.sh`, `04_klimacheck.sh` und `daten_umziehen.sh` brechen sonst vor jedem Schreiben ab und nennen beide Pfade und die
Umgebungsdatei (`repo_pruefen` in `install/lib.sh`, creu 23.12.2026). Für eine zweite Instanz die eigene
Umgebungsdatei wählen (`KC_UMGEBUNG=…`, `umgebung_ableiten.sh`).

`KC_KERNE` ist standardmäßig die auf eine Zweierpotenz abgerundete Anzahl
physischer Leistungskerne. Die Gebietszerlegung muss zur Gittergröße passen.
Bei einer abweichenden PALM-Compilerkonfiguration können Laufzeiten und
das Verhalten bei Gleitkommafehlern abweichen.

## Herkunft und Lizenz

- **PALM 25.10.1**, Commit `d0c15822d0c60a665445286b3036ac04eef7a3d6`, GPL-3.0
  ([Quellstand](../docs/literatur/literatur.md#palm_source25101)). Das Archiv lädt `02_palm.sh` über
  die Archivfunktion des GitLab-Servers; die Adresse folgt dem Muster von GitLab und ist nicht
  einzeln geprüft. Sie ist abgesichert durch die SHA-256-Prüfsumme des geprüften
  Archivs. Stimmt die Summe nicht, bricht das Skript ab.
- **PALM-meteo** liegt im PALM-Quelltext (`packages/dynamic_driver/palm_meteo`), GPL-3.0-or-later.
  Die Installation verwendet `patches/palm_meteo_25.10.1_klimacheck.patch`
  für die beiden Grundkorrekturen und `patches/palm_meteo_lad_modellgitter.patch`
  für den dokumentierten Kronenhöhenbezug
  ([Methode](../docs/palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge),
  [Kronenvolumen](../spec/standortpaket.md#aufgeloeste-kronenvolumen)).
  Beide Patches stehen unter GPL-3.0-or-later. Die vollständigen PALM-Quellen
  liegen außerhalb des Repositorys; weitere fallbezogene Anpassungen und
  ihr GPL-Bezug sind bei den [PALM-Quelltextkorrekturen](../docs/palm/palm-source-corrections.md) dokumentiert.
