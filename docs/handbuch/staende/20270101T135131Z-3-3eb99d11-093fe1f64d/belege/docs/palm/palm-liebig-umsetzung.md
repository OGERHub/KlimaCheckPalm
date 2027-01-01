---
title: "Palm_Liebig – Korrektur der drei PALM-Modellszenarien"
subtitle: "Erweiterung der Lieferung PALM-Bestand Liebigstraße vom 08.12.2026"
date: "09.12.2026"
lang: de-DE
geometry: margin=24mm
fontsize: 10pt
---

## Auftrag und Lieferstand

Die gelieferten Parameter für Boden, Oberflächen und Pflanzen wurden in
**IST**, **R_1** und **R_2** umgesetzt. Die drei
Szenarien gehören zum neuen Projekt `palm_liebig` mit einem eigenen
Standortpaket. Das Ausgangsprojekt KAM_Liebigstrasse und seine Fälle bleiben
erhalten. Die Lieferung umfasst Modelldaten und PALM-Static-Driver.
Wetterdaten, Laufrezepte und Simulationsergebnisse sind nicht Teil dieser
Lieferung.

Grundlage ist die zweitseitige Datei `PALM_Bestand_08122026.pdf` von
Elisabeth Schick, fachlicher Stand 07.12.2026. SHA-256 der Lieferung:

```text
bd58e9199a6d5383575919547b152913bc066ca88e39eb59444b402608b05afb
```

Der [Parameterabgleich](liebig-parameterabgleich-2026-12-09.md) enthält
die ursprüngliche Bestandsaufnahme, die vollständige Freigabeliste,
alle 87 Quellzuordnungen und beide Listen der Neupflanzungen. Der Bau
verwendet das bestehende PALM-Paket, beide PALM-Szenariodateien, das
GeoPackage für die fid-Zuordnung, die PDF-Lieferung und das Gitter aus
`kc_liebig_ist_v0_2_0_1`. Das GeoPackage und die PDF werden im
Datenprojekt mit Prüfsummen abgelegt. Für die PDF und die historische
Projektgeometrie enthalten die gelieferten Unterlagen keine Lizenzangabe.

## Oberflächen und Boden

Die Codes der ursprünglichen Granitmaßnahmen werden im neuen Projekt
über die vorhandenen Namen `granit_fahrbahn` und `granit_parktasche` auf
die Projektcodes 122 und 123 aufgelöst. Die Reihenfolge und Geometrie der
Belagsmaßnahmen sind aus den jeweiligen Originalvarianten übernommen.
Die Flächenzahlen beziehen sich auf das Kernraster ohne Gebäude.
Ein Zellmaß entspricht 1 m². R_1 und R_2 haben identische Belagsmasken.

| Freigabe | Belag | Code alt → neu | Albedo alt → neu | IST / R_1 / R_2 in m² |
| --- | --- | ---: | ---: | ---: |
| A1 | Asphaltstraße | 104 | 0,08 → 0,13 | 5965 / 4332 / 4332 |
| A2 | Basaltpflaster | 105 | 0,30 → 0,12 | 2082 / 7 / 7 |
| A3 | Granitfahrbahn grau-rot-bunt | 16 → 122 | 0,22 → 0,28 | 0 / 3033 / 3033 |
| A4 | Betonpflaster grau | 103 | 0,25 → 0,30 | 3644 / 3567 / 3567 |
| A5 | Betonbelag verschmutzt | 102 | 0,35 → 0,25 | 3502 / 3502 / 3502 |
| A6 | Betonpflaster hell | 120 | 0,42 → 0,42 | 985 / 945 / 945 |
| A7 | Wassergebundene Decke | 115 | 0,12 → 0,42 | 591 / 591 / 591 |
| A8 | Durchlässiges Parkplatzpflaster | 111 | 0,25 → 0,25 | 438 / 438 / 438 |
| A9 | Granitpflaster Einzelsteine | 113 | 0,40 → 0,40 | 360 / 360 / 360 |
| A10 | Heller Schotter/Kies | 110 | 0,12 → 0,50 | 82 / 82 / 82 |
| PDF | Granitparktasche rot | 17 → 123 | 0,22 → 0,22 | 0 / 456 / 456 |
| PDF | Natursteinpflaster rot, versiegelt | 106 | 0,37 → 0,22 | 59 / 59 / 59 |

Die durchlässigen Codes 110, 111 und 115 behalten die Flächenart
`vegetation` und ihre natürlichen Bodenparameter. Für die zwei
neuen Granitmaterialien übernimmt der Static Driver Typ 5
(`paving stones`) mit den expliziten Granitschichten des Projekts.

| Freigabe | Stoff | $\lambda$ in W/(m K) | $\rho_c$ in J/(m³ K) |
| --- | --- | ---: | ---: |
| B1 | Asphalt | 0,82 | 1.940.000 |
| B2 | Basalt | 3,50 | 2.850.000 |
| B3 | Granit | 2,80 | 2.600.000 |
| B4 | Beton | 1,65 | 2.200.000 |
| B5 | Ungebundenes Mineralgemisch, thermische Näherung | 0,96 | 1.800.000 |

| Profil | Decklage | Tragschicht B5 | Natürlicher Boden |
| --- | --- | --- | --- |
| 104 Asphaltstraße | B1, 0–7 cm | 7–53 cm | Typ 2 ab 53 cm |
| 105 Basaltpflaster | B2, 0–7 cm | 7–53 cm | Typ 2 ab 53 cm |
| 122 Granitfahrbahn | B3, 0–13 cm | 13–53 cm | Typ 2 ab 53 cm |
| 123 Granitparktasche | B3, 0–7 cm | 7–53 cm | Typ 2 ab 53 cm |
| 103 Betonpflaster grau | B4, 0–7 cm | 7–53 cm | Typ 2 ab 53 cm |
| 113 Granitpflaster Einzelsteine | B3, 0–7 cm | 7–53 cm | Typ 2 ab 53 cm |

Die acht vorhandenen Schichtgrenzen liegen bei 0, 1, 3, 7, 13, 27,
53, 107 und 293 cm. In den ersten sechs Schichten stehen pro Profil
die thermischen Werte in `pavement_subsurface_pars`. In den beiden
tieferen Schichten stehen Typ 2 und seine natürlichen Parameter in
`soil_pars`. **B6** bleibt auf die freigegebene thermische Behandlung
beschränkt. Für eine eigenständige hydraulische Behandlung fehlen
bereitgestellte Zielwerte.

Der Projektleiter ordnet A1–A10 der Literatur zu. Für **A7** nennt er VDI
3787 Blatt 2, FLL-Empfehlungen und Stoffwerttabellen nach Zürcher/Künzel
bzw. VDI 6007. Für **N1** und **N2** verweist er auf die Belegführung im
Bericht sowie PALM bzw. die Baumparametrisierung im Modellbau. Diese
Zuordnungen stammen aus der Freigabe. Die Primärtexte wurden für
diesen Umbau nicht erneut geprüft.

## Pflanzen

| fid | Gattung alt → neu | Höhe alt → neu (m) | Krone alt → neu (m) | Stamm und LAI |
| --- | --- | ---: | ---: | --- |
| 2 | Default → Magnolia | 5 → 9 | 3 → 10 | P2: Stamm vorläufig 0,35 m, LAI 3,00 |
| 85 | Picea | 18 → 9 | 11 → 3 | Stamm 0,90 m, LAI 3,00 |
| 7 | Fagus → Betula | 24,46530 → 19 | 21,04004 → 12 | P3: Stamm vorläufig 0,50 m, P4: LAI 3,10 → PALM-Vorgabe 3,00 |
| 33 | Juglans | 4,75084 → 15 | 2,77134 → 16 | Stamm 0,50 m, LAI 3,00 |

- **P1.** Für die Bestands-Prunus mit fid 5, 18, 19, 23, 25, 26, 30, 36, 38,
  39, 42, 61, 67 und 88 ist der bisherige Durchmesser von 1,60 m explizit
  und vorläufig eingetragen. Zuordenbare Ersatzmaße fehlen.
- **P5.** Für die Haspelstraße fehlen die bestätigte fid-Auswahl und
  Einzelmaße. Alle Bestandsbäume sind in den drei Szenarien einzeln
  hinterlegt. In R_1 und R_2 lassen sich die bestehenden Randkronen
  nach der Erfassung gezielt anpassen. IST bleibt die geschützte Referenz.
- **Quellprüfung.** Alle 87 Modellbäume waren innerhalb der im
  Ausgangsabgleich benutzten 0,75 m eindeutig zuzuordnen. Der zusätzliche
  Quellpunkt fid 13 bleibt als nicht zugeordnet dokumentiert.
  Der bereits vorhandene Baum fid 73 steht rasterbedingt auf einer
  Gebäudezelle. Seine Bestandskoordinate ist in allen drei Szenarien
  identisch. Der Static Driver enthält dort und an allen weiteren
  Gebäudezellen unterhalb der Gebäudeoberkante weder LAD noch BAD.

| Gattung | Anzahl je Variante | R_1–Stamm N1 (m) | R_2–Stamm N2 (m) |
| --- | ---: | ---: | ---: |
| Gleditsia | 6 | 0,054 | 0,197 |
| Tilia | 2 | 0,054 | 0,192 |
| Acer | 2 | 0,054 | 0,193 |
| Prunus | 2 | 0,054 | 0,175 |
| Liquidambar | 2 | 0,054 | 0,199 |
| Quercus | 2 | 0,054 | 0,279 |
| Fraxinus | 2 | 0,054 | 0,172 |

Von den 210 Originalmaßnahmen jeder Variante wurden die Belagsflächen
in Originalreihenfolge übernommen. Die Pflanz- und Entfernungsschritte
wurden zuerst vollständig nachgespielt. Das neue Szenario enthält die
87 Bestandsbäume und die 18 wirksamen Neupflanzungen mit den
Originalindizes 192–209. Die zwischenzeitlich entfernten Bäume sind im
Änderungsnachweis erkennbar. Höhe, Krone, LAI, Position und Form der
Neupflanzungen wurden aus dem jeweiligen Szenario übernommen. Gleiche
Maßnahmenindizes sind keine variantenübergreifende Baumkennung.

Die Kartenoberfläche zeigt bei den Bestandsbaum-Maßnahmen die fid.
In R_1 und R_2 öffnet mit Schreibrecht **Szenario → Maßnahmen dieses Szenarios →
PALM-Baum bearbeiten** die Gattung, Höhe, Kronendurchmesser,
Stammdurchmesser, LAI und Form. Die Änderung ersetzt den betreffenden
Eintrag an seiner bisherigen Position in der Maßnahmenliste. Für die
drei Szenarien liegen die Bäume als Einzelobjekte vor. Die gespeicherten
Static Driver dokumentieren den jeweiligen Bauzeitpunkt.

## Bau und Prüfungen

Der Bau am 09.12.2026 lief auf `1f67471` mit den lokalen Änderungen
dieser Korrektur. Das Datenprojekt protokolliert dazu die SHA-256 der
verwendeten Bauskripte, der Freigabedatei, der Liefer-PDF, der
Eingaben sowie von `palm_csd/vegetation.py` und `tree_defaults.csv`.
Die aufgezeichneten Referenzmaße blieben bei 162 × 329 Kernzellen
und 216 × 480 gepufferten Zellen von je 1 m. Das gemeinsame vertikale
Fallgitter hat 88 Ebenen, 1 m Ausgangsschritt und 25 m maximale
Gebäude- oder Kronenhöhe.

| Szenario | Einzelbäume im Static-Baubericht | Positive LAD-Werte | Positive BAD-Werte |
| --- | ---: | ---: | ---: |
| IST | 87 | 17.562 | 16.928 |
| R_1 | 105 | 17.598 | 17.034 |
| R_2 | 105 | 18.824 | 18.574 |

Die Domains wurden nach dem Schreiben wieder eingelesen. Für die Static
Driver wurden Albedo, Flächenarten, die sechs thermischen Schichtfolgen,
Typ-2-Unterboden, Gebäude, Gelände, Kernmaske sowie endliche und
nichtnegative Kronenfelder geprüft. Die Unterschiede der LAD-/BAD-Felder
zwischen R_1 und R_2 enthalten auch Unterschiede in Höhe, Krone und
LAI. Aus diesem Vergleich lässt sich der isolierte Effekt der
Stammdurchmesser nicht bestimmen.

### Bekannte Abweichungen der eingefrorenen Läufe (DECISIONS 21.12., S0-7)

Die Läufe `kc_liebig_*_v0_2_0_x` wurden vor der Umstellung vom 21.12.2026
gebaut und bleiben unverändert. Welche Befunde sie enthalten (B1, A, B3, C),
mit welchem Vorlauf und welchem Fenster sie gerechnet wurden, steht zusammen
mit dem OpenData-Fallpaar 0.1.0 in
[Antriebswege, Abschnitt 2.5](antrieb-wege.md#25-bekannte-abweichungen-der-läufe-vor-s0).

## Reproduktion des Datenprojekts

Das Skript schreibt ausschließlich in ein neues Ziel mit dem Namen
`palm_liebig`. `KC_PALM_CSD` verweist auf den freigegebenen
installierten Baumgenerator. Den Referenzfall als JSON und die
Liefer-PDF als Dateien übergeben.

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B scripts/palm_liebig_bauen.py \
  --quelle "$KC_DATEN/projekte/liebig" \
  --pdf "$liefer_pdf" \
  --referenz-fall "$referenz_fall_json" \
  --ziel "$arbeitsordner/projekte/palm_liebig"
(cd "$arbeitsordner/projekte/palm_liebig" && sha256sum --quiet -c MANIFEST.sha256)
```

Das Projekt enthält `paket/`, die drei Szenariodateien in `varianten/`
und je Szenario in `domains/` die aufgelöste
`*_domain.nc`, den `*_static` und die `*_kern.npy`. `aenderungen.json`
führt alte und neue Parameter, Formen, Quellkennungen und
Originalmaßnahmenindizes. `bauprotokoll.json` hält Eingangs-,
Programm- und Feldprüfsummen. `HERKUNFT.md` und `MANIFEST.sha256`
gehören zur Übergabe. Nach späteren Bearbeitungen beschreiben die
abgelegten Treiber und das ursprüngliche Manifest weiter die
ausgelieferte Revision.

PDF aus dieser Markdown-Quelle im Repository bauen.

```bash
pandoc docs/palm/palm-liebig-umsetzung.md --pdf-engine=xelatex \
  -o docs/palm/palm-liebig-umsetzung.pdf
```

## In den laufenden main-Betrieb übernehmen

Die folgenden Befehle führt der Projektleiter aus. Die Codebasis und
die Datenablage werden getrennt übernommen. Zuerst muss die
Betriebswarteschlange laut Betriebsübergabe (internes Archiv)
für die geplante Dienstunterbrechung geprüft sein. Wenn die laufende
Instanz noch auf 0.1 steht, gelten zusätzlich die dort dokumentierten
Schritte zur Betriebsumstellung. Ein Fast-Forward ändert die
Dienstkonfiguration nicht.

```bash
entwicklung="$HOME/dev/klimacheck"
betrieb="$HOME/dev/klimacheck-main"
lieferung="/tmp/palm-liebig-abgabe/projekte/palm_liebig"

(
  set -e
  cd "$entwicklung"
  test "$(git branch --show-current)" = feat/palm-konfiguration
  git diff --cached --quiet
  git add -- DECISIONS.md docs/werkzeuge.md \
    docs/palm/liebig-parameterabgleich-2026-12-09.md \
    docs/palm/palm-liebig-freigabe.json \
    docs/palm/palm-liebig-umsetzung.md docs/palm/palm-liebig-umsetzung.pdf \
    scripts/palm_liebig_bauen.py core/klimacheck_core/szenario.py \
    core/tests/test_szenario.py web/klimacheck_web/server.py \
    web/klimacheck_web/speicher.py web/klimacheck_web/static/index.html \
    web/klimacheck_web/i18n/{de,en}.json web/tests/test_web.py
  git diff --cached --check
  git diff --cached --stat
  git commit -m "PALM-Modellszenarien für die Liebigstraße korrigieren"
)
```

```bash
(
  set -e
  cd "$betrieb"
  test "$(git branch --show-current)" = main
  test -z "$(git status --porcelain --untracked-files=no)"
  git fetch "$entwicklung" refs/heads/feat/palm-konfiguration
  git merge --ff-only FETCH_HEAD
)
```

Im folgenden Block muss `KC_DATEN` auf die Datenwurzel der laufenden
Instanz zeigen. Der Ordner wird erst nach der Prüfsummenkontrolle in
die Projektliste übernommen.

```bash
(
  set -eu
  cd "$lieferung"
  sha256sum --quiet -c MANIFEST.sha256
  ziel="$KC_DATEN/projekte/palm_liebig"
  test ! -e "$ziel"
  test ! -L "$ziel"
  stufe="$(mktemp -d "$KC_DATEN/projekte/.palm_liebig.XXXXXX")"
  rsync -a ./ "$stufe/palm_liebig/"
  (cd "$stufe/palm_liebig" && sha256sum --quiet -c MANIFEST.sha256)
  mv -T --no-clobber "$stufe/palm_liebig" "$ziel"
  test ! -e "$stufe/palm_liebig"
  rmdir "$stufe"
  systemctl --user restart klimacheck-web.service
  systemctl --user is-active klimacheck-web.service
)
```

Danach als Admin `Palm_Liebig` öffnen und `ist`, `r_1` und `r_2` laden.
Schreibrechte für R_1 und R_2 erhalten Zugänge als Projektleitung oder als Mitglied mit
bearbeitbarer Variantenauswahl. [Zugangsverwaltung](../web/de/zugaenge.md)
