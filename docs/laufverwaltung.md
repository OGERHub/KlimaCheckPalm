# Laufverwaltung: Warteschlange, Abarbeiter, Zustand

Stand 06.12.2026. Wie ein Simulationslauf vom Klick bis zum Ergebnis kommt, woher Pfade und Grenzen
stammen und wo man nachsieht. Code: [Warteschlange](../web/klimacheck_web/warteschlange.py),
[Batch](../web/klimacheck_web/batch.py), [Zulassung](../core/klimacheck_core/ressourcen.py).

Die Warteschlange auf dieser Seite gehört zum Einzelrechnerbetrieb (`KC_ROLLE=gesamt`). Bei getrenntem
Betrieb bearbeitet der Rechenknoten Fallbau und Einzelstarts aus Auftragsdateien. [Getrennter Betrieb](verteilter-betrieb.md)

## Woher die Pfade kommen

Alle Teile lesen dieselbe Umgebungsdatei `~/.config/klimacheck/umgebung.sh` (oder `KC_UMGEBUNG`).
Sie legt `KC_DATEN`, `KC_JOBS`, `KC_BATCHES` und weitere Pfade fest. Fehlt sie, gelten Vorgaben unter
`~/klimacheck_daten`, also ein anderer Datenordner als im Betrieb. Die Kommandozeile liest die Datei
selbst und meldet bei jedem Aufruf auf stderr die Quelle, die gesetzten Namen und den Ordner der
Warteschlange (`cli.env.loaded`, fehlt die Datei: `cli.env.missing`). Die
Kommandozeile behält Werte aus ihrer Prozessumgebung. `web/starten.sh` lädt
die Datei als Shell-Skript. Die Warteschlange liegt im Ordner `warteschlange`
neben `KC_BATCHES`, standardmäßig unter `KC_DATEN`.

```mermaid
flowchart LR
  U["umgebung.sh<br/>KC_DATEN, KC_JOBS, KC_BATCHES …"]
  U -->|"source in web/starten.sh"| S["Webserver :8008<br/>mit Abarbeiter (KC_ABARBEITER=1)"]
  U -->|"umgebung_laden()"| K["Kommandozeile<br/>klimacheck_web.warteschlange / .batch"]
  U -.->|"fehlt"| V["Vorgaben ~/klimacheck_daten<br/>(anderer Datenordner!)"]
```

## Ablauf eines Laufs

Jeder Lauf hat einen eigenen Jobordner `KC_JOBS/<fall>/`. Neue Läufe heißen `<kürzel>_<szenario>_<kennung>` (creu
29.12.2026, `speicher._kennung_vergeben`; Aufbau in [Ablage](ablage.md)). Ältere Läufe behalten ihre Namen. Die Parameter
eines Laufs stehen in `<fall>_kennung.txt` und am Anfang von `fall_bauen.log` und `lauf.log`; `palmrun.log` nennt die
Kennung bei jedem Teil.

```mermaid
flowchart TD
  O["Oberfläche: Starten; Kommandozeile: Batch anlegen"] --> E["einreihen()"]
  C["Kommandozeile: einreihen &lt;fall&gt;"] --> E
  E --> Q[("warteschlange neben KC_BATCHES<br/>&lt;nr&gt;_&lt;fall&gt;.json")]
  Q --> A["Abarbeiter alle 5 s:<br/>erster Eintrag zuerst"]
  A --> Z{"Zulassung<br/>physische Kerne, real verfügbarer RAM"}
  Z -->|"reicht nicht"| H["Hinweis in status.json<br/>spätere Einträge warten mit"]
  H --> A
  Z -->|"reicht"| L["Laufprozess (eigene Prozessgruppe)"]
  L --> B["Fall bauen (falls nötig)"] --> P["pmeteo (nur LES)"] --> R["palmrun<br/>LES in Teilen mit Sicherungspunkten"] --> ZS["Zuschnitt und Komprimierung<br/>nur nach Erfolg (zuschnitt.py)"] --> G["Ergebnisse ablegen"]
  L --> ST[("&lt;job&gt;/status.json")]
  L --> PR[("warteschlange/protokoll.jsonl")]
  G --> F[("FERTIG, GESICHERT oder ABGEBROCHEN<br/>für Ergebnisleser")]
```

**Kernregel** (creu 27.12.2026, ersetzt die Regel vom 18.11.; `ressourcen.zulassung`): Ein Lauf und auch mehrere
Läufe zusammen dürfen alle physischen Kerne nutzen. Physische Kerne sind die echten Rechenkerne ohne Hyperthreads.
Passt die Summe nicht, wartet ein weiterer Lauf (`msg.run.wait_cores`), bis Kerne frei sind. Abgelehnt wird ein Lauf nur, wenn er mehr Kerne verlangt,
als der Rechner hat (`msg.run.cores_exceed_budget`). Ein gesetztes `KC_RECHNER_KERNE` ist eine feste Obergrenze für
beides. Die RAM-Regeln bleiben, wie sie sind.

**Kernzahl nach Gebietsgröße** (creu 28.12.2026; `laufzeit.kerne_fuer_gebiet`): Der Fallbau trägt in
`<fall>_fall.json` das Feld `palm_prozesse` ein. Das ist die größte Zweierpotenz bis zur Zahl bei `-X`, bei der
jeder Prozess mindestens `PUNKTE_JE_PROZESS` = 4000 Gitterpunkte (nx · ny) behält, mindestens 1. Der Wert ist ein
Startwert aus einer Nachrechnung der Aufteilung, nicht aus der Literatur; eine Messung folgt. Der Start ersetzt
nur die Zahl bei `-X` (`batch.prozesse_fuer_fall`, nie größer); Warteschlange, Batch und Rechenknoten reservieren
diese Zahl. Fälle ohne das Feld rechnen wie bisher, auch beim Fortsetzen. Grund: Bei zu kleinen Teilgebieten bricht
PALM beim Schreiben der Sichtfaktoren ab ([Known platform issues](palm/palm-source-corrections.md#known-platform-issues)).
Die Gittervorschau im Fallformular nennt Gebiet und Kernzahl.

**Drucklöser** (creu 28.12.2026; `fallrezept.druckloeser_waehlen`): Neue LES-Rezepte tragen `druckloeser` =
`nach_prozessen`. Der Fallbau schreibt `psolver = 'poisfft_sm'` in die Namelist, wenn `palm_prozesse` mindestens 8
ist, sonst `'poisfft'`; ohne bekannte Prozesszahl `'poisfft'`. Löser, Regel und Prozesszahl stehen in
`<fall>_fall.json` unter `druckloeser`. `npex` und `npey` bleiben ungesetzt; PALM wählt die Aufteilung selbst.
Oberfläche, RANS, alte Rezepte, gebaute Fälle und Fortsetzungen bleiben, wie sie sind. Die Kopie eines alten
LES-Rezepts erhält ausdrücklich `poisfft` (`fallrezept.druckloeser_kopie`). Im PALM-Expertenmodus (`palm_bearbeiten`,
Stufe Forschung) ist der Löser wählbar (creu 29.12.2026): automatisch, `poisfft` oder `poisfft_sm`; ohne Expertenmodus
lehnt der Server eine andere Angabe als die Vorgabe oder den Löser der Vorlage ab (`profile.druckloeser_recht`).
Ausdrücklich `poisfft_sm` verweigern Formular (Kernzahl der Gittervorschau) und Bau unter 4 Prozessen oder ohne
bekannte Prozesszahl (`fallrezept.druckloeser_prozesse_pruefen`, `msg.case_recipe.pressure_solver_too_few_processes`).
Startet ein Fall mit `poisfft_sm` mit
weniger Prozessen, als der Bau annahm (`batch.prozesse_fuer_fall`), bleibt der Löser: Mit 4 Prozessen rechnet PALM,
unter 4 bricht es ab (PAC0231), ebenso, wenn die Prozesse je Knoten kein Vielfaches von 4 sind (PAC0306).

Mehrere Läufe rechnen gleichzeitig, wenn Kerne und RAM für alle reichen. Auf hal2 (Kernbudget 24) passen
zwei Läufe mit `-X 8` (bei kleinem Gebiet mit weniger Prozessen, siehe oben), sofern der RAM reicht; auf hal reicht es für einen. Die PALM-Prozesse eines Laufs zählen
über seine Sitzung zum Lauf, auch wenn mpirun sie in eigene Prozessgruppen setzt. Die Grenzen je Rechner kommen aus
`KC_RECHNER_KERNE`, `KC_LAUF_RAM_GIB` und `KC_RAM_RESERVE_GIB`.

Unter **Admin → Simulationen → Wartet oder ist als Nächstes vorgesehen** lassen sich Einträge der
lokalen Warteschlange pausieren, fortsetzen, an Anfang oder Ende setzen und entfernen. Pausierte
Einträge behalten ihre Position. Der Abarbeiter überspringt sie und prüft den nächsten Eintrag.
**Aus Warteschlange nehmen** beendet den Auftrag. Der Fall und seine Eingabedateien bleiben verfügbar.

Mit **Ohne CPU-/RAM-Prüfung starten** kann die Administration einen bereits gebauten oder
eingereihten Fall für den nächsten Durchgang des Abarbeiters freigeben. Solche Freigaben kommen vor der regulären
Warteschlange und stehen im Protokoll. Der gestartete Fall zählt bei der Zulassung weiterer Fälle
mit seinem geschätzten Ressourcenbedarf. Pausieren nimmt eine noch vorgemerkte Freigabe zurück.

## Zustände in status.json

```mermaid
stateDiagram-v2
  [*] --> queued: einreihen
  queued --> building: zugelassen
  queued --> cancelled: entfernen
  building --> running: gebaut
  building --> failed: Fallbau fehlgeschlagen
  running --> done: palmrun finished
  running --> failed: PALM oder pmeteo abgebrochen
  building --> cancelled: abbrechen
  running --> cancelled: abbrechen
  running --> running: anhalten / fortsetzen
  running --> saved: sichern
  saved --> queued: weiterrechnen
  failed --> queued: weiterrechnen (mit Sicherung)
  cancelled --> queued: weiterrechnen (mit Sicherung)
```

Angehalten (06.12.2026): `anhalten` schickt `SIGSTOP` an alle Prozesse der Sitzung des Laufs (Laufprozess, palmrun,
mpirun, PALM-Ränge), `fortsetzen` `SIGCONT`. Der Zustand bleibt `running` mit `angehalten` (Zeitpunkt) und
`pausen_s` (Summe der Pausen). Kerne und Arbeitsspeicher bleiben reserviert. Die Wanduhr-Grenze von PALM (`check_for_restart.f90`,
`local_tremain.f90`) zählt die Pause mit, liegt bei interaktiven Läufen aber bei 10 000 000 s (palmrun: `cputime`);
`abbrechen` beendet auch angehaltene Läufe.

Die Oberfläche zeigt `queued` als „wartet“, `building` als „wird vorbereitet“, `running` als „läuft“,
`done` als „fertig“, `saved` als „gesichert“, `failed` und `cancelled` als „abgebrochen“.

## Sicherungspunkte: LES in Teilen

Festlegung 06.12.2026: Ein Lauf, der nach Tagen verloren geht, darf nicht passieren. LES-Läufe rechnen deshalb über
[palmteile](../web/klimacheck_web/palmteile.py) in Teilen. Oberflächen- und RANS-Läufe bleiben ein Stück.

```mermaid
flowchart LR
  T0["Teil 0<br/>palmrun -a 'd3# restart'"] --> W{"60 min Wandzeit<br/>oder sichern"}
  W -->|"DO_STOP_NOW im Arbeitsordner"| S[("RESTART/&lt;fall&gt;_d3d.NNN<br/>nur die jüngste bleibt")]
  S --> T1["Teil n<br/>palmrun -a 'd3r restart'<br/>INPUT/&lt;fall&gt;_p3dr"]
  T1 --> W
  T0 --> E["end_time erreicht"]
  T1 --> E
  E --> D["Restart-Daten und alte Sichtfaktordateien löschen, FERTIG"]
```

- Jeder LES-Teil schreibt Restart-Daten (`restart`). Die Sichtfaktoren berechnet jeder Teil selbst; kein Teil
  bekommt `svfout` oder `svfin`, auch wenn alte Dateien unter `SVF/` liegen (creu 28.12.2026, `palmteile.aktivierung`).
  Grund: `radiation_presimulate_solar_pos` zählt die Sonnenstände bis `end_time`. Teil 0 hat das volle `end_time`,
  die Fortsetzungsteile ein gekürztes (`_p3dr`); die Zahl weicht je nach Tag ab, und das Lesen der Sichtfaktordatei
  bricht dann mit `RAD0058` (`ndsidir`) ab (`kc_palm_liebig_ist_ist_v0_2_0_5`, Teil 1; nachgerechnet für Marburg,
  21 h Lauf, Mai bis September: 126 von 153 Tagen betroffen). Weil PALM 25.10.1 laufende RTM-Mittelungssummen nicht in Restart-Dateien
  speichert, liegen Sicherungspunkte immer an Vorlauf- und Ausgabeslot-Grenzen (`average_count_3d == 0`,
  Präzisierung 08.12.2026): Teil 0 lässt `INPUT/<fall>_p3d` unverändert und sichert direkt nach Vorlaufende
  (`DO_STOP_NOW` während des Vorlaufs, ohne `CONTINUE_RUN`).
- Jeder Fortsetzungsteil liest die jüngste Sicherung (`d3r`). `INPUT/<fall>_p3dr`
  setzt `initializing_actions = 'read_restart_data'` und begrenzt `end_time` auf das nächste Ziel-Vielfache des
  Ausgabeintervalls (`dt_data_output_av`, bei schnellen Gebieten mehrere Slots bis `KC_SICHERUNG_MIN` Minuten
  Wandzeit, Vorgabe 60); einen zweiten Vorlauf gibt es nicht (`parin.f90`). Auch `sichern` beendet erst den
  laufenden Ausgabeslot.
- Die ursprüngliche Laufendzeit aus `_p3d` ist für jede erzeugte Fortsetzungs-Namelist die Obergrenze
  (Korrektur 11.12.2026). Der Rundungsaufschlag von höchstens 1 ms bleibt an Zwischenständen erhalten,
  darf aber weder rechnerisch noch beim Formatieren von `end_time` über das reguläre Ende hinausführen.
  Am regulären Ende bleibt der ursprüngliche Zahlenwert unverändert. Damit bleibt beispielsweise
  18:00 Uhr die Endzeit; der dynamische Wetterantrieb muss nicht künstlich verlängert werden.
  Der Liebig-Lauf `kc_liebig_ist_v0_2_0_3` scheiterte zuvor vor dem letzten Abschnitt mit PALM `MSN0005`,
  weil `_p3dr` 32400,001 s verlangte, während `_p3d` und der dynamische Antrieb bei 32400 s endeten.
  Dies ist ein technischer Fehler der Zeitsteuerung, keine empirische Modellabweichung.
- Gemessen am [Restart-Test](../validation/palm/restart_test.sh) vom 06.12.2026 (HumF 144×224×72, 4 Prozesse):
  Fortsetzung nahtlos (Ausgabe 60/120 s, dann 180/240 s), gleicher Zeitschritt (635 bzw. 632 Schritte je 2 min),
  Initialisierung 1 s statt 6,5 s, palmrun rund 5 s. Eine Sicherung sind 225 MiB; für MOF (320×328×128) grob
  1,3 GiB. Eine Sicherung je Stunde kostet damit unter 1 % Rechenzeit.
  Dieser Kurztest verwendet einen eigenen Startweg mit `svfout`/`svfin` und verlängert die Endzeit für
  die Fortsetzung. Er belegt den damaligen Restartmechanismus, nicht den heutigen automatischen Mehrteilablauf.
- Behalten wird nur die jüngste Sicherung; die ältere wird erst gelöscht, wenn die neue vollständig geschrieben
  ist. Nach dem Ende des Laufs werden Restart-Daten und alte Sichtfaktordateien unter `SVF/` gelöscht. Nach Abbruch, Absturz oder
  `sichern` bleibt die letzte Sicherung.
- Nach Übernahme der Endzeitkorrektur kann ein wegen dieses Überlaufs abgebrochener Lauf mit
  **Ab Sicherung weiterrechnen** fortgesetzt werden. Dabei wird `_p3dr` aus der ursprünglichen
  Namelist neu erzeugt; ursprüngliche Laufdauer, Wetterantrieb und Basismodell bleiben unverändert.
- `sichern` (Oberfläche: „Anhalten und sichern“) beendet einen laufenden LES-Lauf nach der nächsten Sicherung;
  anders als `anhalten` werden Kerne und Arbeitsspeicher frei. `weiterrechnen` („Ab Sicherung weiterrechnen“)
  reiht ihn ab der letzten Sicherung wieder ein, ohne pmeteo; das geht auch nach Abbruch oder Absturz.
  `sichern` gilt nur für Läufe, die über `palmteile` gestartet wurden (`teile: true` in `status.json`). Ältere Läufe
  schreiben keine Restart-Daten; `DO_STOP_NOW` würde sie ohne Sicherung beenden.
- Die Restzeitschätzung beginnt neu, sobald sich `angehalten` oder `pausen_s` ändert, damit Pausen nicht ins
  beobachtete Tempo eingehen.
- Restart-Daten von PALM 25.10 sind an die Prozesszahl gebunden (`restart_data_format = 'mpi_shared_memory'`);
  die Fortsetzung läuft mit den eingefrorenen palmrun-Optionen des Falls.
- Jeder Teil schreibt eigene Ausgabedateien (`<fall>_3d.000.nc`, `.001.nc` …). Nach dem Lauf entfernt `zuschnitt.py`
  ungeschriebene Zeitslots paralleler NetCDF-4-Dateien und komprimiert auf `NETCDF4_CLASSIC`; die Leser setzen die
  Zyklen entlang der Zeitachse zusammen (`ergebnisse.Dataset`). Die Vorschau eines laufenden
  Laufs zeigt nur den laufenden Teil.
- Der Ergebnisleser setzt klassische, native `NETCDF4`- und gemischte Ausgabezyklen gemeinsam
  zusammen und lässt ungeschriebene Zeitslots aus. Das Gitter der angeforderten Datei ist der Bezug
  für die zugehörige Kernmaske. Bereits zugeschnittene und volle Gitter werden über ihre gespeicherten
  Koordinaten zugeordnet; weggeschnittene Zellen bleiben ohne Wert. Der Leser interpoliert nicht und
  verändert keine Dateien. Beim Sonnenanteil bleibt der gesicherte Freiflächenbezug zugeschnittener
  Zyklen erhalten; für unveränderte Zyklen wird er aus deren Ausgabe gelesen.
- Schlägt die Nachbearbeitung fehl, protokolliert das Laufskript den Fehler, lässt die betroffenen
  Rohdateien erhalten und setzt nach erfolgreicher PALM-Rechnung dennoch `FERTIG` (`batch.lauf_block`).
  Gültige native oder teilweise gewandelte Ausgaben bleiben gemeinsam lesbar; die fehlgeschlagene
  Nachbearbeitung selbst ist damit nicht erledigt. Die Korrektur betrifft die nachgelagerte
  Auswertung, nicht die berechneten PALM-Werte.
- Läufe über den Rechenknoten (getrennter Betrieb) rechnen ebenfalls in Teilen; Sichern und Weiterrechnen gibt
  es dort noch nicht.
- **Start von vorn bei vorhandener Sicherung** (creu 24.12.2026): Ist der Start von vorn erlaubt, räumt
  `palmteile._altlasten_bereinigen` Sicherung, Ausgaben und `MONITORING` weg. `SVF/` bleibt erhalten. Hat ein
  Fall Sicherungsdaten (`palmteile.sicherungen`), lehnt `speicher.sicherung_pruefen` jeden Start von vorn
  ab, außer der Aufruf setzt `sicherung_verwerfen` (`POST /api/lauf`, Admin-Start `override`). Die Meldung nennt die
  gesicherte Modellzeit aus `status.json` (`msg.run.restart_discards_backup`, ohne Zeitangabe
  `msg.run.restart_discards_backup_time_unknown`) und verweist auf „Ab Sicherung weiterrechnen“. Das gilt auch
  für `batch starten` und im getrennten Betrieb schon auf dem Webknoten. Die Oberfläche fragt vor „Neu starten“ nach
  und nennt, was verloren geht. `warteschlange einreihen <fall>` prüft dasselbe (`--sicherung-verwerfen`). Auch
  `palmteile` selbst bricht einen Start von vorn bei vorhandener Sicherung ab und löscht nichts, außer mit
  `--sicherung-verwerfen`; die Warteschlange setzt den Schalter nur, wenn das Verwerfen bestätigt wurde
  (Eintrag `sicherung_verwerfen`, 29.12.2026).

## Wiederaufnahme nach einem Rechnerneustart

Neue LES-Läufe vermerken die Linux-Bootkennung in `status.json`. Nach einem
Rechnerneustart reiht die Warteschlange einen vorher aktiven Lauf mit
quittierter Sicherung automatisch als Fortsetzung ein. Ein Neustart nur des
Webservers löst diese Automatik nicht aus; lebende Laufprozesse bleiben bestehen.
Bewusst angehaltene, zum Sichern vorgemerkte, gesicherte, abgebrochene und
fertige Läufe werden nicht automatisch gestartet. Es gelten weiterhin die
Startkonfiguration und die Ressourcenverwaltung des vorhandenen Eintrags.

Nach einem erfolgreichen PALM-Teil wird `.sicherung.json` dauerhaft im
Jobordner geschrieben, bevor der vorige Sicherungspunkt gelöscht wird. Der
Beleg bindet Restart-Dateiname, Größe, Modellzeit und abgeschlossene Ausgabe-
und Monitoringzyklen. Bei der Fortsetzung zählt dieser Stand; ein späterer
RUN_CONTROL-Eintrag einer unterbrochenen Rechnung darf ihn nicht vorverlegen.
Unquittierte Folgezyklen bleiben unter `.unterbrochen/<Kennung>/` erhalten
und werden aus den regulären Leserpfaden genommen. Nach PALM-Rechenende
überbrückt `.palm_fertig.json` die Zeit bis zum Abschluss der Nachbearbeitung;
bei einem Stromausfall in dieser Phase wird PALM nicht erneut gerechnet.

Die dauerhaften Belege werden erst vom neuen Laufprozess geschrieben. Bereits
mit älterem Code laufende Rechnungen erhalten diese Funktion nicht allein durch
einen Webneustart. Sie können regulär gesichert und anschließend mit dem neuen
Code fortgesetzt werden. Alte Sicherungen bleiben manuell verwendbar; ohne
quittierten Beleg gibt es keine automatische Fortsetzung.

Der getrennte [Kurztest](../validation/palm/wiederanlauf_test.py) verwendet
PALMs installiertes `example_cbl`, unverändertes Gitter und unveränderte
physikalische Einstellungen. Nur die Zeitsteuerung wird für eine Sicherung
nach 60 Modellsekunden und ein Ende nach 120 Modellsekunden gekürzt. Ein
MPI-Prozess, eigene Quell-/Buildkopien und eigene Daten unter `/tmp` sowie
Port 8011 verhindern Eingriffe in laufende Standortrechnungen. Zwischen den
PALM-Teilen beendet der Test nur seine Prozesse hart, ändert die Bootkennung
nur im eigenen Teststatus und startet seine Webinstanz erneut. Das simuliert
den Wiederanlauf; es ist kein Nachweis eines tatsächlichen Stromausfalls.

```bash
"${KC_VENV:-$HOME/dev/klimacheck/.venv}/bin/python" validation/palm/wiederanlauf_test.py
```

Vor dem PALM-Start prüft eine kleine C-MPI-Probe die für Restart-Daten
benötigte Fensteroperation. Nach einem Fehler der Standardauswahl wird
`osc=pt2pt` versucht. Nur eine erfolgreiche Variante wird in die eigene
Testumgebung übernommen; die Ergebnisse stehen in `mpi_probe.json`.
Das verändert keine produktiven MPI-Einstellungen. Der Test verwendet
seine fallbezogene Übersetzung für die Fortsetzungsteile weiter (`-V`).
Der erste Stoppmerker wird einmalig über PALMs `IC:`-Befehl vor dem
Modellstart gesetzt, damit auch der sehr kurze Referenzfall einen
Zwischenhalt erreicht. Endet er ohne die Unterbrechungsphase vollständig,
meldet der Test sofort einen Fehler. Fehler und Abbruch stehen in `test.json`.

`--vorbereiten` erstellt ausschließlich den Testbestand. Den aktuellen
Prüfstatus und verbleibende technische Grenzen führt [STATE.md](../STATE.md).
Die Testkopie übernimmt die installierte `.palm.iofiles`; der Restart-Pfad
zeigt auf ihre eigenen Jobs. Mit `--wiederholen <Testordner>` lässt sich ein
vorhandener Testbestand erneut verwenden. Der vorige Job und Testbericht
bleiben unter `fehlversuche/` erhalten, die vorhandene Übersetzung wird
weiterverwendet. Einen noch lebenden Testjob ersetzt das Werkzeug nicht.

Der echte Test bestand auf hal2 am 01.01.2027 auf Basis von `004de50` plus
Arbeitsstand: Sicherung tatsächlich bei 80 Modellsekunden, nach hartem
Testprozessabbruch und simulierter neuer Bootkennung automatische Fortsetzung
bis 120 Sekunden mit `done` und `FERTIG`. Bericht:
`/tmp/kc-wiederanlauf-3cqqyfyr/test.json`. Die 60 Sekunden sind die Zielgrenze;
der tatsächlich erreichte Sicherungszeitpunkt hängt von den Zeitschritten ab.
Ein physischer Stromausfall und die Einrichtung auf Ada bleiben ungeprüft.

## PALM-Quelltextkorrektur je LES

Befund vom 24.12.2026 (Projektleiter): PALM 25.10.1 brach in der LES `kc_palm_liebig_ist_ist_v0_2_0_1` beim Start von
Teil 7 (Modellzeit 3:00) mit SIGFPE ab, in `synthetic_turbulence_generator_mod.f90` Zeile 2383, dritte Schleife von
`calc_coeff_matrix`. Die Wurzel steht dort im Zweig `IF ( a33(k) > 10E-6_wp )`. GCC 13.3 vektorisiert die Schleife mit
`-O3` und rechnet die Wurzel vor der Abfrage; bei negativem `a33` löst `-ffpe-trap=invalid` aus, obwohl das Ergebnis
verworfen würde. Negativ wird `a33` bei bestimmten Windrichtungen im Modellgitter. Einzelheiten:
[Methode, Abschnitt 8](palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge); PALM-Fundstelle PALM 25.10.1, Commit
`d0c15822` ([PALM-Quelltext und -Doku](literatur/literatur.md#palm_src_docs_25_10)).

Zweiter Befund vom 25.12.2026 (Projektleiter): `nesting_offl_bc` in `nesting_offl_mod.f90` setzt u und v nicht an den
Eckpunkten außerhalb des Gebiets; dort bleibt der Startwind stehen. Folge: künstliche Scherung an den Ecken, wachsende
SGS-TKE und ein kleinerer Zeitschritt ([Methode, Abschnitt 8](palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge)).
Seitdem gilt die Korrektur für zwei Dateien; jede wird für sich nachgetragen, wenn sie fehlt.

Dritter Befund vom 25.12.2026 (Projektleiter): Der Turbulenzgenerator am Einströmrand (`stg_generate_seed_yz` und
`stg_generate_seed_xz` in `synthetic_turbulence_generator_mod.f90`) summiert je Randpunkt über ein Rechteck in
Wirbelgröße. Tagsüber sind die Wirbel groß: Im Rechentest R1 (14 Uhr) brauchte der Generator 0,80 s je Zeitschritt,
um Mitternacht 0,03 s. Der Filter ist je Höhe trennbar. Die Korrektur summiert erst über die Höhe, dann waagerecht;
das ergibt dasselbe bis auf Rundung. Sie steht in derselben Datei wie die a33-Korrektur, beide wirken zusammen. Ein
Fall, dessen `USER_CODE` die Datei schon hat, behält sie unverändert, auch beim Weiterrechnen. Fehlt dazu der Nachweis in
`fall.json`, prüft `palm_quelltext.nachtragen` den Inhalt (Prüfbericht C7, 25.12.2026): Enthält die Datei alle
Korrekturen, kommt der Nachweis dazu (`zustand` „vorhanden“); fehlt eine, meldet der Start
`msg.palm_source.user_code_mismatch` und nichts wird überschrieben. Ältere LES ohne die Randkorrekturen rechnen so nicht
still weiter; sie werden neu angelegt. Alle Korrekturen auf Englisch mit Patch:
[PALM source corrections](palm/palm-source-corrections.md).

Korrektur: `core/klimacheck_core/palm_quelltext.py` liest die Datei aus `MAKE_DEPOSITORY_<konf>` der palmrun-Konfiguration
(`-c` in den palmrun-Optionen, im PALM-Arbeitsordner `KC_PALM_ARBEIT`), setzt genau eine Zeile `!GCC$ NOVECTOR` vor
`DO  k = nzb+1, nzt+1` mit `a33(k) = r33(k) - a31(k)**2 - a32(k)**2` und schreibt das Ergebnis nach
`<job>/USER_CODE/`. Für `nesting_offl_mod.f90` setzt sie den Block „!-- KlimaCheck: update the corner ghost points“ vor
„!-- Finally, set second time level.“ in `nesting_offl_bc`. In `synthetic_turbulence_generator_mod.f90` stellt sie
zusätzlich die vier Seed-Schleifen um (Marke „!--    KlimaCheck: the filter is separable“, je Routine ein Hilfsfeld
`seed_z`); genau vier Fundstellen, sonst Meldung `msg.palm_source.location_count`. Hinzu kommt seit dem 30.12.2026
`diagnostic_output_quantities_mod.f90` mit der korrigierten linearen Interpolation der 2-m-Feuchte.
palmrun übersetzt die drei fallbezogenen Dateien über
`%user_source_path` mit. Das
installierte PALM bleibt unverändert.
`fall.json` `palm_quelltext` belegt je Korrektur Datei, Grund, palmrun-Konfiguration und SHA-256 der Quelle und der korrigierten
Datei; der Bericht zeigt das unter „Modellanpassungen“. „Alle Modelleingaben“ enthält `USER_CODE`.
Bei einer später fortgesetzten LES wird die ergänzte Quellkopie für die
neuen Ausgaben verwendet. Früher gespeicherte Felder bleiben dadurch unverändert.

| Weg | Wann | Konfiguration |
|---|---|---|
| Web (Einzelrechner), Batch, `projekt.py` | Fallbau (`fall_bauen.py --rezept`) | Startkonfiguration des Rezepts (`ausfuehrung`) |
| Getrennter Betrieb | Fallbau auf dem Rechenknoten; vor dem Start (`rechenknoten`) | Konfiguration des Rechenknotens (`--palm-arbeit`, `--palmrun-optionen`) |
| Kommandozeile `fall_bauen.py` | Fallbau, nur mit `--palm-arbeit` und `--palmrun-optionen` | wie angegeben |
| Start und „Ab Sicherung weiterrechnen“ in der Oberfläche | vor dem Einreihen, für gebaute LES ohne die Datei | Startkonfiguration des Falls |

Eine schon korrigierte Quelle oder Zieldatei gilt als erledigt. Fehlt die Fundstelle oder steht sie mehrfach, fehlt die
Quelle oder zeigt `%user_source_path` nicht auf `<job>/USER_CODE`, bricht der Weg mit Meldung ab
(`msg.palm_source.*`). Ist die palmrun-Konfiguration beim Bau unbekannt oder fehlt ihre Datei (kein PALM an diesem
Ort, Tests), baut der Fall weiter und `fall.json` nennt den Grund in `palm_quelltext_offen`; die Korrektur folgt vor
dem Start. Auch `warteschlange einreihen` und `warteschlange weiterrechnen` auf der Kommandozeile tragen fehlende
Dateien vor dem Startskript nach (seit 25.12.2026); `einreihen` verlangt bei vorhandener Sicherung
`--sicherung-verwerfen`. Von Hand: `PYTHONPATH=../core $PY -m klimacheck_core.palm_quelltext <job> --palm-arbeit <KC_PALM_ARBEIT> --optionen "<KC_PALMRUN_OPTIONEN>"`.
RANS und Oberfläche bleiben unverändert. Begründung: [DECISIONS](../DECISIONS.md).

## Rechnen ohne Netz

Eine Rechnung braucht weder Internet noch eine Netzwerkverbindung. Open MPI 4.1 sucht beim Start von `mpirun` eine
Netzwerkschnittstelle und lässt die interne Schnittstelle `lo` von sich aus nicht gelten; ohne Netz bricht der Start
ab („No network interfaces were found for out-of-band communications“). Eine LES startet PALM je Teil neu und wäre
davon bei jedem Teil betroffen. Das Laufskript setzt deshalb vor dem PALM-Start
`OMPI_MCA_oob_tcp_if_include=lo`, falls der Wert noch nicht gesetzt ist; ein schon gesetzter Wert gilt weiter
(`core/klimacheck_core/laufzeit.py`, `MPI_OHNE_NETZ`; `web/klimacheck_web/batch.py`, `lauf_block`). Das gilt für LES,
RANS, Oberflächenrechnung, Batch und Weiterrechnen. Geprüft mit Open MPI 4.1.6 (creu 27.12.2026). Unter Open MPI 5
(Debian 13) halten die PALM-Prozesse ihre PMIx-Verbindung zu `prterun` sonst über die Netzwerkkarte, und ein Lauf
bricht beim Ende ab, wenn das Netz währenddessen ausgeht; deshalb setzt das Laufskript zusätzlich
`PMIX_MCA_ptl_tcp_if_include=lo` (`MPI_PMIX_OHNE_NETZ`, creu 27.12.2026). Ein Lauf, der vor dieser Änderung gestartet wurde, behält sein Laufskript bis zum
Weiterrechnen. Der Ruhezustand des Rechners hält eine Rechnung an.

## PALM-Fassung prüfen

PALM kann neben der konservativen Fassung in einer schnelleren Fassung für die CPU übersetzt sein
([Installation](../install/README.md#palm-übersetzung-nach-cpu-stufe)). Welche Fassung ein Lauf nutzt, folgt aus
`-c <konfiguration>` in den palmrun-Optionen; die Angaben dazu stehen in
`MAKE_DEPOSITORY_<konfiguration>.stufe.json` (fehlt die Datei: konservativ). Vor jedem Start prüft
`palm_stufe.vor_start` in der Warteschlange und auf dem Rechenknoten, schon vor dem Einreihen auch Start und
„Ab Sicherung weiterrechnen“ in der Oberfläche:

- Kann die CPU dieses Rechners die Stufe nicht, kommt `msg.palm_level.cpu_unsupported`, und der Lauf startet nicht.
- Eine Sicherung wird nur mit derselben Stufe und denselben Optionen fortgesetzt, sonst `msg.palm_level.backup_other_build`.
  Ältere Fälle ohne Angabe gelten als konservativ.
- Beim Start von vorn steht die Fassung danach in `fall.json` unter `palm_fassung`; der Bericht nennt sie in
  „PALM-Fassung“.

Von Hand: `PYTHONPATH=../core $PY -m klimacheck_core.palm_stufe pruefen <KC_PALM_ARBEIT> <konfiguration>`.

## Programmstand von Webserver und Warteschlange

Seit 29.12.2026 (`web/klimacheck_web/programmstand.py`). Der Abarbeiter schreibt beim Übernehmen der Sperre
`warteschlange/abarbeiter.json` mit PID, Startkennung, Checkout, Programmstand (Prüfsumme der Python- und JSON-Quellen
in `core/klimacheck_core`, `web/klimacheck_web` ohne `static/`, `validation/palm/les_tag`; dazu `git describe`) und
Startzeit. Alle 5 Minuten vergleicht er seinen Stand mit den Dateien und meldet eine Änderung einmal im Protokoll
(`log.queue.old_code`). Der Webserver hält seinen Stand beim Start fest; `GET /api/admin/programmstand` vergleicht
beide mit den Dateien. Admins sehen in der Laufverwaltung einen Hinweis: „Webserver neu starten“, oder bei einer
getrennt gestarteten Warteschlange, die die Sperre hält, „Prozess (PID) beenden, dann Webserver neu starten“. Es wird
nichts angehalten oder neu gestartet. Laufende Läufe sind eigene Prozesse und rechnen bei einem Neustart des
Webservers mit ihrem Startstand weiter; der neue Abarbeiter übernimmt sie über `status.json`.

## Meldungen und Protokoll

Die Datenwurzel sowie Paket-, Szenarien-, Job-, Batch- und Protokollpfade werden beim Start eines
Laufprozesses aus dessen effektiver Konfiguration in die Umgebung übernommen. Das gilt auch für
den Abarbeiterstart mit `--konfig`: Nachgelagerte Berichts- und Ablageprozesse dürfen nicht auf
einen anderen Benutzer-Standardordner zurückfallen, wenn die Pfade nur in der Konfigurationsdatei stehen.


Gründe stehen in `status.json` nie als Text, sondern als Meldungscode mit Parametern: Wartegründe in
`reasons`, Abbruchgründe in `message` (Codes `msg.run.*`, Prüfbogen
[9](i18n/sprachmodul-2i-warteschlange.md)). Das Protokoll `warteschlange/protokoll.jsonl` enthält je Zeile
`{zeit, fall, code, params}` mit Schlüsseln `log.queue.*`. Oberfläche, Batchstatus und Kommandozeile
setzen den Text erst beim Lesen über das Sprachmodul ein, deutsch oder englisch (`--sprache en`).
Ältere Batches behalten ihr `batch.log`; es wird im Batchstatus vor dem neuen Protokoll gezeigt.

## Nachsehen und eingreifen

In `web/`, mit `$PY = ~/dev/klimacheck/.venv/bin/python`. Die Befehle der Warteschlange nehmen `--sprache de|en`.
Englische Fassung dieser Seite: [Run management](laufverwaltung.en.md).

| Frage | Befehl |
|---|---|
| Was wartet oder läuft? | `$PY -m klimacheck_web.warteschlange liste` |
| Was ist passiert? | `$PY -m klimacheck_web.warteschlange protokoll [<fall>] [-n 50]` |
| Zustand eines Laufs | `cat $KC_JOBS/<fall>/status.json` |
| Fall herausnehmen, abbrechen, vorziehen | `$PY -m klimacheck_web.warteschlange entfernen\|abbrechen\|vorn <fall>` |
| Laufenden Lauf schlafen legen, fortsetzen | `$PY -m klimacheck_web.warteschlange anhalten\|fortsetzen <fall>` |
| LES nach einer Sicherung beenden (Kerne frei) | `$PY -m klimacheck_web.warteschlange sichern <fall>` |
| Ab der letzten Sicherung weiterrechnen | `$PY -m klimacheck_web.warteschlange weiterrechnen <fall>` |
| PALM-Quelltextkorrektur einer gebauten LES nachtragen | `PYTHONPATH=../core $PY -m klimacheck_core.palm_quelltext $KC_JOBS/<fall> --palm-arbeit $KC_PALM_ARBEIT --optionen "$KC_PALMRUN_OPTIONEN"` |
| Letzte Sicherung eines Laufs | `ls -l $KC_JOBS/<fall>/RESTART/`, Feld `sicherung` in `status.json` |
| Ohne Webserver abarbeiten | `$PY -m klimacheck_web.warteschlange abarbeiten` |
| Batch anlegen (heißt: einreihen) | `$PY -m klimacheck_web.batch anlegen batch.json` |
| Älteren, nie gestarteten Batch einreihen | `$PY -m klimacheck_web.batch starten <name>` |
