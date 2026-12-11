# Geführte Einrichtung von gemeinsamer Ablage und SSH

Stand 11.12.2026, Arbeitsstand auf Basis `f6770c2`. Auftrag: Die gemeinsame
Ablage gehört zur Installationsführung. Systemänderungen dürfen dabei manuell
erfolgen. Im vertrauenswürdigen internen Netz ist NFS akzeptiert und SSH
optional; beim Verlassen dieses Netzes ist eine geprüfte SSH-Vertrauensstellung
sinnvoll. [Entscheidung](../DECISIONS.md)

## Einstieg

Auf jedem beteiligten Knoten im jeweiligen Checkout starten:

```bash
bash install/installieren.sh
```

Alternativ `--assistent --text` für nummerierte Menüs verwenden. Zuerst unter
**Rolle und Pfade einstellen** die lokale Rolle `web` oder `rechner` und die
zugehörige Umgebungsdatei auswählen. Danach gibt es zwei eigene Einstiege:

- **Gemeinsame Ablage angeleitet einrichten**
- **Optionale SSH-Vertrauensstellung einrichten**

Beide Dialoge zeigen Einstellungen und Anweisungen. Sie installieren keine
Systempakete, starten keinen NFS-/SSH-Server, verändern keine Firewall und
schreiben nichts nach `/etc`. Prüfdateien, eigene Clientprofile und
Verbindungstests entstehen erst nach ausdrücklicher Ausführungsbestätigung.
Vorhandene Modelle werden nicht umgebaut oder verschoben.

## Gemeinsame Ablage vorbereiten

Unter **Speicherrechner, Freigabe und Pfade erfassen** auswählen:

| Angabe | Bedeutung |
| --- | --- |
| Speicherort | Webknoten, Rechenknoten oder eigener Speicherrechner/NAS; keine automatische Auswahl |
| Freigabetechnik | NFS einrichten oder eine bereits vorhandene Freigabe verwenden |
| Server und Exportpfad | Adresse und der auf Clients sichtbare Freigabepfad |
| Erlaubte Clients | Einzelne IP-Adressen; keine pauschale Netz- oder Internetfreigabe |
| Dienstkonten, UID und GID | Vorgesehene Konten und numerische Zuordnung auf beiden Knoten |
| `KC_DATEN`, `KC_JOBS`, `KC_BATCHES`, `KC_PAKETE`, `KC_SZENARIEN` | Auf beiden Knoten identische absolute, aufgelöste gemeinsame Pfade |

Der Plan wird auf beiden Knoten mit denselben Angaben gebraucht. Er enthält
keine Anmeldeschlüssel und kann dafür zwischen den Knoten übertragen werden.
Sein lokaler Name ist `<umgebung.sh>.ablage.json` neben der jeweiligen
Umgebungsdatei. Die ausdrücklich gespeicherten Ablagepfade werden beim
Wiederöffnen ausgewählt; explizite Kommandozeilenwerte haben Vorrang. Bei
einer noch nicht installierten Umgebung die lokale Rolle weiterhin zuerst
auswählen. Das eigentliche `umgebung.sh` und seine Zugangsdaten dafür
nicht kopieren. Der Ablageplan ist vom privaten KlimaCheck-Knotenschlüssel
getrennt; dessen Kopplung bleibt wie in der
[Installationsanleitung](../install/README.md#getrennter-betrieb) vorgesehen.

**Server-/Clientanleitung anzeigen** erzeugt die Schritte aus diesen Angaben:

1. Vertrauenswürdiges Netz und tatsächlichen Speicherort festlegen.
2. Konten, numerische IDs und Dateirechte auf beiden Knoten abgleichen. Bereits
   belegte IDs oder bestehende Dateibesitzer nicht pauschal ändern.
3. Auf einem Linux-Speicherrechner die NFS-Servereinrichtung durch die
   Systemverwaltung vornehmen. Der Dialog zeigt eine konkrete Exportzeile
   mit den gewählten Clientadressen. Bei einem NAS dessen Freigabeverwaltung
   benutzen; die Linux-Exportzeile ist dort kein Installationsbefehl.
4. Auf den entfernten Clients den Clientzugang und die dauerhafte Einbindung
   vorbereiten. Der Dialog zeigt die konkrete fstab-Zeile. Vor dem Einbinden
   darf der Einhängepunkt keinen vorhandenen lokalen Datenbestand überdecken.
   Auf dem Speicherrechner selbst wird seine lokale Ablage nicht nochmals
   über sich selbst eingehängt.
5. Quelle und Dateisystem mit `findmnt` prüfen, anschließend fehlende
   Anwendungsordner als Dienstkonto anlegen. Der Dialog zeigt die Pfade.
6. Den Plan mit **Ablageplan speichern und Pfade übernehmen** bestätigen und
   die folgende Gegenprobe auf beiden Knoten durchführen.
7. Dauerhafte Einbindung und Startreihenfolge der Benutzerdienste prüfen.

Bei **vorhandener Freigabe** gibt der Dialog keine neue NFS-Mountkonfiguration
vor. Ihre Einrichtung bleibt erhalten; Zugriff und Gegenprobe werden geprüft.
Für die vorgeschlagene Linux-NFS-Einrichtung muss der Exportpfad die lokale
Datenwurzel sein. Abweichende NAS-Namensräume werden über den vom NAS
angegebenen Clientpfad erfasst.

## Gegenprobe zwischen den Knoten

Die gemeinsame Ablage und die Anwendungspfade müssen bereits existieren.
Unter **Lokale Einbindung und Zugriff prüfen** zeigt der Assistent die
Einbindung aller konfigurierten Ablagen. Bei NFS-Clients müssen Dateisystemtyp
und Quelle zur erfassten Freigabe passen. Ein gewöhnlicher lokaler Ordner
wird dafür abgewiesen. Auf dem gewählten Speicherrechner ist seine lokale
Ablage erlaubt.

Unter **Gegenprobe mit dem anderen Knoten** diese Reihenfolge einhalten:

1. **Web: neue Gegenprobe vorbereiten.** Der Assistent erzeugt eine zufällige
   Prüfkennung und eigene Dateien unter
   `<ablage>/.klimacheck-einrichtung/<kennung>/`. Auch Umbenennen innerhalb der
   Ablage wird ausgeführt. Die Kennung für den Gegenknoten notieren.
2. **Rechner: auf Gegenprobe antworten.** Dort die Kennung eingeben. Der
   Rechenknoten liest die Web-Prüfdateien, vergleicht den Ablageplan und
   schreibt eine Antwort.
3. **Web: Antwort prüfen und bestätigen.** Der Webknoten muss die Antwort
   des Rechenknotens lesen können und bestätigt sie auf der Ablage.
4. **Rechner: Bestätigung prüfen.** Die Bestätigung muss auf dem Rechenknoten
   ankommen. Erst dieser Schritt schließt seinen lokalen Ablauf ab.

Eine fremde Kennung, ein anderer Ablageplan, fehlende Partnerdateien oder eine
falsche NFS-Quelle führen zum Abbruch. Alte Prüfdateien werden nicht
überschrieben. Bei einer teilweise fehlgeschlagenen Probe eine neue Kennung
beginnen. Die Prüfdateien bleiben als kleine Nachweise liegen; der Assistent
löscht dafür keine Verzeichnisse rekursiv.

Der lokale Ablaufstand steht unter `<umgebung.sh>.ablage-pruefung.json`.
Bei einem hinterlegten Ablageplan prüfen die getrennten Installationsschritte
und `install/knoten_starten.sh` die Pfadzuordnung, Einbindung und gespeicherte
Gegenprobe erneut. Ein abweichender Plan oder eine verschwundene NFS-Einbindung
sperrt diese Aufrufe. Bestehende klassische Installationen ohne Ablageplan
behalten ihre bisherigen Verzeichnisprüfungen. Direkte Starts über andere
Werkzeuge durchlaufen diese zusätzliche Grenze nicht automatisch.

Die Gegenprobe ist ein Nachweis zum Prüfzeitpunkt. Sie ist keine
Authentifizierung, kein Schutz gegen bösartige Teilnehmer im selben Netz und
kein vollständiger Test aller PALM-Dateisystemoperationen. Es entsteht kein
zusätzlicher Überwachungsdienst.

## Optionale gegenseitige SSH-Vertrauensstellung

Jeder Knoten richtet seine eigene Anmelderichtung ein. Die Schlüssel bleiben
jeweils lokal. Unter **Zielkonto, Schlüsselpfad und Hostprüfung erfassen**
werden Zielalias, Zielhost, SSH-Port, normales Zielkonto, Pfad des eigenen
Anmeldeschlüssels, öffentlicher Ed25519-Hostschlüssel des Ziels und dessen
unabhängig bestätigter SHA-256-Fingerabdruck angegeben.

Der öffentliche Hostschlüssel und sein Fingerabdruck werden auf der
Zielkonsole oder über einen schon vertrauenswürdigen Weg beschafft. Der Dialog
zeigt dafür den Kontrollbefehl. Es werden keine privaten Hostschlüssel
benötigt. Ein bloß aus dem Netz gelesener, nicht abgeglichener Schlüssel wird
nicht als Vertrauensgrundlage verwendet.

**Geprüftes Clientprofil vorbereiten** vergleicht den eingegebenen öffentlichen
Hostschlüssel mit dem erwarteten SHA-256-Fingerabdruck. Nur bei Übereinstimmung
entstehen neben der Umgebungsdatei im Ordner `ssh-klimacheck/`:

- `<alias>.config`: eigenes Clientprofil mit Schlüsselanmeldung ohne
  Passwortdialog und strenger Hostprüfung;
- `<alias>.known_hosts`: genau der geprüfte öffentliche Ed25519-Hostschlüssel.

Abweichende vorhandene Dateien werden nicht überschrieben. Allgemeine
`~/.ssh/config`, vorhandene `known_hosts`, private Schlüssel und
`authorized_keys` verändert der Assistent nicht. Der öffentliche
Anmeldeschlüssel wird nach Anleitung manuell auf dem Ziel autorisiert. Einen
passphrasengeschützten Anmeldeschlüssel bei Bedarf im eigenen SSH-Agenten
entsperren; der Assistent entfernt keine Passphrase.

**Schlüsselanmeldung ausdrücklich testen** verbindet mit diesem Profil und
führt auf dem Ziel nur `true` aus. Der Test besitzt ein Zeitlimit und fragt
keine Passwörter ab. Er beweist ausschließlich diese Anmelderichtung. Für
gegenseitige automatische Anmeldung Einrichtung und Test auf dem anderen
Knoten mit dessen eigenem Schlüssel wiederholen.

Die Anleitung zeigt außerdem ein TCP-Tunnelmuster mit ausdrücklich zu
ersetzenden lokalen und entfernten Ports. Sie startet diesen Tunnel nicht.
SSH-Vertrauen allein verschlüsselt keine parallel laufenden NFS-Verbindungen.
Ein sicherer Ablagezugang über ein fremdes Netz ist eine gesondert
festzulegende Transportverbindung; NFS wird nicht ins Internet veröffentlicht.

## Prüfung der Implementierung

Die Tests verwenden temporäre Verzeichnisse, synthetische öffentliche
Hostschlüssel, Ersatzbefehle für Mountauskunft und SSH sowie die vorhandenen
Installer-Testprogramme. Der SHA-256-Fingerabdruck wird zusätzlich mit
`ssh-keygen` an einem ausschließlich öffentlichen Testschlüssel verglichen.
Keine echte Netzwerkfreigabe oder SSH-Verbindung wird dafür eingerichtet:

```bash
PYTHONPATH=web:core .venv/bin/python -m unittest install.tests.test_netz_einrichtung install.tests.test_assistent install.tests.test_installer install.tests.test_umgebung_ableiten web.tests.test_sprachmodul web.tests.test_werkzeuge
```

Eine Abnahme auf zwei tatsächlich verbundenen Rechnern steht aus. Die Tests
belegen weder eine eingerichtete Freigabe noch einen laufenden Tunnel.

Prüfstand 11.12.2026 auf Basis `f6770c2` mit uncommittierten Änderungen:
93 Tests des oben genannten Aufrufs bestanden. Nach Korrektur der
IPv6-Exportzeile lief die Netzkomponente erneut erfolgreich. Shellsyntax
und `git diff --check` bestanden. Die Werkzeugvollständigkeit wurde in einem
isolierten Dateibaum der versionierten Repositorypfade plus der neuen Dateien
geprüft und bestand. Der unveränderte ungefilterte Werkzeuglistentest zählt
in dieser Arbeitsumgebung zusätzliche unversionierte Arbeitskopien mit und
schlägt deshalb fehl. Diese Verzeichnisse wurden nicht bereinigt oder verändert.
