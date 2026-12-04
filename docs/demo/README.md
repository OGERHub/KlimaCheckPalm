# Online-Demo zur Steinmühle

Die Seite zeigt beide PALM-Oberflächenläufe des Steinmühle-Lernpaars für sechs
(Modell-)Ortszeiten. Die Differenz ist Ist minus Soll. Die getrennte Skizzenansicht
zeichnet Rasenrechtecke und Bäume unmittelbar im Browser. Die Skizze dient der
Planung und wird beim Neuladen zurückgesetzt. Die Kartenbereiche sind orthogonal
und entsprechen dem gemeinsamen, in Metern verorteten Auswertekern.

## Bereitstellung

Die fertige Seite liegt auf `gh-pages` im Stammverzeichnis. In den Einstellungen
des GitHub-Repositorys unter **Pages → Build and deployment** die Quelle
**Deploy from a branch**, den Branch **gh-pages** und den Ordner **/ (root)**
auswählen, dann speichern.

## Abbildungen aktualisieren

Das portable Lernpaket bleibt in der Datenablage. Die folgende Folge schreibt
in einen neuen Arbeitsordner. Der erste Python-Aufruf nutzt die KlimaCheck-venv,
der zweite ein Python mit NumPy und Matplotlib. Die Seitendateien liegen hier.

```bash
kc_demo_ordner=$(mktemp -d)
mkdir "$kc_demo_ordner/pages"
.venv/bin/python -B scripts/demo_daten.py --lernpaar /pfad/zum/Lernpaar.zip \
  --ziel "$kc_demo_ordner/felder"
MPLCONFIGDIR="$kc_demo_ordner/matplotlib" python3 scripts/demo_bilder.py \
  --daten "$kc_demo_ordner/felder" --ziel "$kc_demo_ordner/pages/karten"
cp docs/demo/index.html docs/demo/demo.css docs/demo/demo.js "$kc_demo_ordner/pages/"
cp LICENSE LICENSE-DOKU "$kc_demo_ordner/pages/"
touch "$kc_demo_ordner/pages/.nojekyll"
node docs/demo/demo.test.cjs "$kc_demo_ordner/pages"
```

Der Export prüft das Archivmanifest, die gemeinsamen Raster und die Modellortszeit.
Das Auslesen ist mit dem SHA-256 des Lernpaars, dem Quellcommit und dem
Skripthash in `daten.js` verknüpft. `HERKUNFT.md` nennt die Datenquellen. Die
Pages-Ausgabe enthält eingefärbte Abbildungen für die Visualisierung. Für genaue
Werte und Nachrechnungen sind die numerischen Daten im Lernpaar vorgesehen.
