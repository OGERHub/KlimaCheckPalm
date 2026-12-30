# KlimaCheck 0.1.0 – Methodenbericht

Der separate [Methodenbericht zu 0.2.0](0.2.0/README.md) fasst das Release
vom 14.12.2026 auf Deutsch und Englisch zusammen.

Der Bericht gehört zum veröffentlichten Stand 0.1.0. Das beschriebene
Lernpaar enthält ausgewählte, bereits berechnete Ausgaben. Für die aktuelle
Kurszuordnung und die Zugänge gilt die [Anleitung zur Unterrichtsvorbereitung](../web/de/unterrichtsprofile.md#unterricht-vorbereiten).

Der Methodenbericht liegt als deutscher [Markdown-Entwurf](Bericht.de.md) und
[PDF](KlimaCheck-0.1.0-Methodenbericht-Entwurf.pdf) sowie als englischer
[Markdown-Entwurf](Bericht.md) und [PDF](KlimaCheck-0.1.0-Methods-Report-Draft.pdf) vor.
R2, R6 und R7 waren im Entwurf vor dem Release als offen markiert. R5 und R8
wurden am 04.12.2026 als abgeschlossen bestätigt. F1 bis F3 bezeichnen
die damaligen Forschungspunkte. Den Autorenbeiträgen folgt die
[Offenlegung der KI-Unterstützung](Bericht.md#ai-usage-disclosure). Ammoneit und
Reudenbach sind alphabetisch nach Nachnamen aufgeführt. R1, R3, R4, R5 und R8 sind
in der [Release-Checkliste](Bericht.md#for-the-first-release) abgehakt.

Beide PDFs enthalten die fachlichen Grundlagen, die Ergebnisprüfung,
das Unterrichtsbeispiel, die Einrichtung und die Nachrechnung als
Berichtstext. Anhang A enthält auch ein vollständiges importierbares
Markdown-Beispiel. Anhang D bündelt die Nutzerunterstützung direkt im Bericht.
Der Editorstand `7edaf67` wurde lokal im Adminbereich
abgenommen. Die Abnahme mit normalem Lernzugang wurde am 04.12.2026 bestätigt. R7 bezeichnet im Bericht die damalige Zusammenstellung des Beispielmaterials.

## Dateien zum Entwurf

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

Die abgelegten PDFs zu 0.1.0 und ihr Manifest dokumentieren den damaligen
Bau. Die beiden Markdown-Quellen mit den passenden Prüfsummen stehen im
Vorgänger von `d229d75`. Dieser Commit hat in beiden Markdown-Dateien die
Verweise auf Commit-Kennungen für die öffentliche Historie umgestellt.
Darum prüft `--check` den Quellbezug der Archiv-PDFs nur mit den
Markdown-Dateien des damaligen Baustands erfolgreich.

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

Den Lernpfad in **Profile → Lernpfad zuordnen** dem Projekt
`opendata_steinmuehle` zuordnen. Als Ist und Maßnahme die beiden importierten
Läufe auswählen. Das Profil bei Bedarf unter **Einer Person oder Gruppe zuordnen**
dem vorhandenen Zugang zuordnen. Die Sichtbarkeit der Läufe folgt den
Projekt- und Szenariofreigaben. Der Bericht enthält die konkrete Unterrichtsaufgabe
und die Schritte zur Abnahme in Anhang A.
