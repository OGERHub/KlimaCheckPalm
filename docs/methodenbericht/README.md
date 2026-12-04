# KlimaCheck 0.1.0 – Methodenbericht

Der Methodenbericht vom 4. Dezember 2026 liegt als deutsche [Markdown-Fassung](Bericht.de.md) und
[PDF](KlimaCheck-0.1.0-Methodenbericht.pdf) sowie als englische
[Markdown-Fassung](Bericht.md) und [PDF](KlimaCheck-0.1.0-Methods-Report.pdf) vor.
R2, R6 und R7 sind vor dem Release offen. R5 und R8 wurden vom Projektleiter am 04.12.2026 als abgeschlossen bestätigt. F1 bis F3 betreffen weitere
Forschung. Den Autorenbeiträgen folgt die
[Offenlegung der KI-Unterstützung](Bericht.md#ai-usage-disclosure). Ammoneit und
Reudenbach sind alphabetisch nach Nachnamen aufgeführt. R1, R3, R4, R5 und R8 sind
in der [Release-Checkliste](Bericht.md#for-the-first-release) abgehakt.

Beide PDFs enthalten die fachlichen Grundlagen, die Ergebnisprüfung,
das Unterrichtsbeispiel, die Einrichtung und die Nachrechnung als
Berichtstext. Anhang A enthält auch ein vollständiges importierbares
Markdown-Beispiel. Anhang D bündelt die Nutzerunterstützung direkt im Bericht.
Der Editorstand `7edaf67` wurde lokal im Adminbereich
abgenommen. Die Abnahme mit normalem Lernzugang wurde am 04.12.2026 bestätigt. Das veröffentlichte Beispielmaterial wird mit R7 zusammengestellt.

## Dateien zum Bericht

Bericht, Abbildungen und Auswerteskripte liegen in diesem Ordner. Numerische
Belegdaten und archivierte PALM-Läufe liegen außerhalb des Code-Repositories.

- Die maßgeblichen [Zitierdaten](../../CITATION.cff) enthalten Version, Autoren und reservierte DOI.
- `figures/` und `figures/de/` enthalten die drei Abbildungen auf Englisch und
  Deutsch.
- `evidence/steinmuehle-check.json` im Belegpaket enthält Fall-IDs,
  Quelldatei-Prüfsummen, Zeitauswahl, Flächenkennzahlen und den Vergleich
  beider vollständigen Static Driver.
- `evidence/steinmuehle-daytime.csv` enthält die Werte der Ganglinie.
- `scripts/` enthält die Auslese und den Abbildungsbau. Die PALM-Archive sind
  über die Fall-IDs und Prüfsummen referenziert.

## Berichtsfassungen und PDF-Bau

Grundlage ist die aktuelle Redaktion in `Bericht.de.md`, einschließlich neuerer
lokaler Änderungen. Die englische Fassung wird dagegen abgeglichen. Ihr
Kommentar `source-sha256` hält die Prüfsumme der dabei verwendeten deutschen
Quelle fest. Diesen Kommentar erst nach dem inhaltlichen Abgleich aktualisieren;
die Prüfsumme selbst prüft keine Übersetzungsqualität.

Aus der Repository-Wurzel beide PDFs gemeinsam bauen und anschließend prüfen:

```bash
python3 docs/methodenbericht/scripts/berichte_bauen.py
python3 docs/methodenbericht/scripts/berichte_bauen.py --check
```

Der Bau verwendet einen Schnappschuss beider Quellen und der Abbildungen. Hat
sich die deutsche Quelle seit dem Übersetzungsabgleich geändert, bricht er ab.
Erst nach zwei erfolgreichen PDF-Bauten und einer erneuten Prüfung auf
Quelländerungen übernimmt er die Ergebnisse. `PDF-Quellen.json` hält die
Prüfsummen von Quellen, Abbildungen und PDFs fest. Mit `--ziel ORDNER` bleiben
die Ausgaben im Repository unberührt.

## Zuordnung der Quellstände

Die folgenden kurzen Commit-Kennungen bezeichnen die intern erhaltenen
Entwicklungs- und Prüfstände. Der öffentliche Erststand erhält eine eigene
Git-Wurzel; diese historischen Kennungen sind dort keine abrufbaren Revisionen.
Die ausgegebenen Dateiprüfsummen und die archivierten Belege identifizieren die
jeweils geprüften Eingaben und Skripte. Für eine neue Nachrechnung kann der
aktuelle öffentliche Quellstand verwendet werden; der dabei tatsächlich
verwendete Commit wird im neu erzeugten Beleg aufgezeichnet.

## Reproduktion

Die folgende Befehlsfolge beginnt in diesem Ordner. Sie
verwendet den unveränderten Quellstand des Ergebnislesers
`86f1a1ae2069f345972d4e98c6c906279d09c162` und die im Belegpaket genannten
archivierten PALM-Jobs. Den Hash des Auswerteskripts schreibt das Skript in
den Beleg. Die Auslese
benötigt dieselben Python-Abhängigkeiten wie KlimaCheck. Für die Abbildungen
genügt ein Python mit NumPy und Matplotlib. Für das PDF werden Pandoc, XeLaTeX
und die DejaVu-Schriften verwendet. Die Ausgabe schreibt in einen neuen
Arbeitsordner.

```bash
arbeitsordner=$(mktemp -d)
NUMBA_CACHE_DIR="$arbeitsordner/numba" /pfad/zur/klimacheck-venv/bin/python -B \
  scripts/extract_evidence.py --repo /pfad/zu/klimacheck-public \
  --jobs /pfad/zu/archivierten/JOBS --evidence "$arbeitsordner/evidence" \
  --arrays "$arbeitsordner/felder.npz"
MPLCONFIGDIR="$arbeitsordner/matplotlib" python3 -B scripts/plot_figures.py \
  --evidence "$arbeitsordner/evidence" --arrays "$arbeitsordner/felder.npz" \
  --out "$arbeitsordner/figures" --language en
MPLCONFIGDIR="$arbeitsordner/matplotlib" python3 -B scripts/plot_figures.py \
  --evidence "$arbeitsordner/evidence" --arrays "$arbeitsordner/felder.npz" \
  --out "$arbeitsordner/figures/de" --language de
python3 scripts/berichte_bauen.py --ziel "$arbeitsordner"
```

Der Zeitstempel im JSON bezeichnet die Auslese. Die im JSON aufgeführten
Originaldateien werden lesend geöffnet. Es wird kein Modell gestartet.
Die neu erzeugten Abbildungen im Arbeitsordner dienen zum Abgleich. Der PDF-Bau
verwendet die im Repository gespeicherten Abbildungen; neue Fassungen werden
erst nach deren Prüfung dort übernommen.

## R4-Stichprobe

Das Prüfskript liest drei Zellen im Maßnahmengebiet zur Ausgabe um 15 Uhr
Ortszeit aus beiden Steinmühle-Fällen. Für UTCI verwendet es die Fortran-Routine
`calculate_utci_static` aus dem vorhandenen [PALM-Quellstand 25.10.1](../literatur/literatur.md#palm_source25101).
`gfortran` kompiliert nur diese Routine mit einem temporären Treiber. Danach
gleicht das Skript die Ergebnisse mit dem Karten-Handler und dem GeoTIFF ab.
Es kontrolliert die Modellzeit, die Lage der Pixel und die Rundung auf zwei
Nachkommastellen in der Karten-API.

Aus dem Hauptverzeichnis des Release-Repositories mit der KlimaCheck-venv:

```bash
python3 docs/methodenbericht/scripts/pruefe_r4.py \
  --jobs /pfad/zu/JOBS \
  --daten /pfad/zu/KC_DATEN \
  --palm-src /pfad/zum/PALM-Quellordner \
  --output /pfad/zu/einem/neuen/r4-pruefordner
```

Der Prüfungsordner enthält `r4-steinmuehle.json`, GeoTIFFs und
`browser-pruefung.html`. Die HTML-Datei führt im Browser mit den vorhandenen
KlimaCheck-Funktionen eine Zellablesung durch und zeigt `R4: PASS`, wenn
Koordinaten, Uhrzeit und angezeigter UTCI-Wert stimmen. Die geprüfte Ablesung
bleibt sichtbar. Optional prüft
`--browser /pfad/zu/chromium` die Seite automatisch und protokolliert die
Browserabweichung als Fehler. Der Test verwendet nur die Kartenablesung.
Der vollständige Browserablauf mit Server bleibt Teil der Installationsabnahme.

## Lernpaar

Die Unterrichtsvorlage „Wo verändert Rasen die Hitze?“ verwendet eine
verlustfrei komprimierte Auswahl aus den beiden archivierten Steinmühle-Läufen.
Das Paket übernimmt sechs gegebene Ausgabezeitpunkte und die Felder für Karten
und Tagesgang. `AUSWAHL.json` belegt die Originale, die Auswahl und die Hashes.
Auspacken, `sha256sum -c SHA256SUMS` ausführen und die enthaltenen Projekt- und
Jobordner in freie Zielpfade unter `KC_DATEN/projekte` und `KC_JOBS` kopieren.

Die Laufmetadaten verwenden für `quelle` und gegebenenfalls `szenario` Verweise
relativ zur Archivwurzel. `AUSWAHL.json` dokumentiert die Originalprüfsummen,
die Prüfsummen der portablen Fassungen und die geänderten Felder. Die Originale
und numerischen Eingaben bleiben unverändert. Die Pfade dienen der Zuordnung
innerhalb des Lernpakets; das Paket ist weiterhin eine Auswahl zur Auswertung,
kein vollständig neu startbarer PALM-Job.

Den Lernpfad in **Profile → Lernpfad zuordnen** dem Projekt
`opendata_steinmuehle` zuordnen. Als Ist und Maßnahme die beiden importierten
Läufe auswählen. Das Profil bei Bedarf unter **Einer Person oder Gruppe zuordnen**
dem vorhandenen Zugang zuordnen. Die Sichtbarkeit der Läufe folgt den
Projekt- und Szenariofreigaben. Der Bericht enthält die konkrete Unterrichtsaufgabe
und die Schritte zur Abnahme in Anhang A.
