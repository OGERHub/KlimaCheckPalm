# Fassaden- und Dachbegrünung

KlimaCheck bildet Fassaden- und Dachbegrünung als Maßnahmen ab. Die
Standortraster `gruen_eg`, `gruen_og`, `gruen_dach` und
`gruen_dach_art` werden in PALMs Flächenanteile und Angaben zum Gründachtyp
übersetzt. Die Komponentenprüfungen prüfen die Übernahme der Raster. Die
Methodennotiz zum Gründach auf einer Stahldeckung dokumentiert das konkrete
Fehlerbild und den ersetzten Unterbau.
[Maßnahmen](../../core/klimacheck_core/szenario.py) ·
[PALM-Treiber](../../core/klimacheck_core/palm_treiber.py) ·
[Komponententest](../../core/tests/test_begruenung.py) ·
[Nachweis Grün–Dach-Kopplung](methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang).

## Wie PALM Begrünung an Gebäuden liest

Quelle: lokaler Quelltext PALM 25.10.1 (`urban_surface_mod.f90`, Commit d0c15822).

- **Variable im statischen Treiber:** `building_fraction(building_surface_type, y, x)`
  (gelesen in `usm_init`, Zeile 2308–2310). Je Gebäudesäule (x, y) und je Flächenart ein Anteil.
- **Indizes** (Zeile 300–310):

  | Index | Flächenart | Index | Flächenart | Index | Flächenart |
  | --- | --- | --- | --- | --- | --- |
  | 0 | Wand Erdgeschoss | 3 | Fenster Erdgeschoss | 6 | Grün Erdgeschoss |
  | 1 | Wand Obergeschosse | 4 | Fenster Obergeschosse | 7 | Grün Obergeschosse |
  | 2 | Dach | 5 | Dachfenster | 8 | Gründach |

- **Summenbedingung:** Je Fläche müssen Wand + Grün + Fenster genau 1 ergeben, sonst bricht PALM
  ab (USM0011, Zeile 3011–3026). Ohne Wert (Füllwert) gelten die Vorgaben des Gebäudetyps.
- **Vorgaben je Gebäudetyp** (Zeile 6610–6627): Fensteranteil der Wände 0,18 (Typ 1, 4), 0,25
  (Typ 2, 5), 0,29 (Typ 3, 6), 0 (Typ 7); Grünanteil überall 0.
- **Art des Gründachs:** `building_general_pars`, Index 1 `green_type_roof` (Zeile 317; gelesen
  Zeile 2600–2601). Wert 2 = extensiv (LAI 2, Substrat bis 0,20 m), sonst intensiv (LAI 4,
  Substrat bis 0,80 m); Vorgabe aller Gebäudetypen 1 (Zeile 2104–2124 und 6634–6635).
- Die Fassadenbegrünung gilt in PALM für alle Wände einer Gebäudesäule, nicht je Himmelsrichtung.
- Wärmekapazität, Leitfähigkeit und Schichtdicke der Grünschicht stehen in eigenen Listen
  (`building_heat_capacity`, `building_heat_conductivity`, Index 6–8); ohne Angabe gelten die
  PALM-Vorgaben.

## Maßnahmen und Übersetzung

- **Fassadenbegrünung:** Grünanteile lassen sich für Erdgeschoss und
  Obergeschosse setzen. Die Fensteranteile kommen aus dem eigenen
  Gebäudesatz oder aus dem Gebäudetyp. PALM erhält Wand als Rest nach
  Abzug von Fenster und Grün. Überschreitet der gewünschte Grünanteil die
  verfügbare Fläche, begrenzt der Treiber ihn und meldet den Befund.
- **Dachbegrünung:** Der Treiber schränkt den Grünanteil auf die verfügbare
  Dachfläche ein und behält den Fensteranteil aus dem gewählten Dachsatz.
  Die Dachart bestimmt `green_type_roof`. Fallbau und Bericht nennen
  einen ersetzten Dachunterbau, sofern die dokumentierte thermische
  Kopplungsgrenze dies erfordert.

## Bodenwasser und Austausch mit PALM

PALM initialisiert den Wassergehalt der Gebäudebegrünung bei einem frischen
Start mit der Feldkapazität und rechnet den Feuchteaustausch der Vegetation.
Die Bewässerung oder Bodenfeuchte eines bestimmten realen Gründachs
lässt sich daraus nicht ableiten. PALMs hydraulische Vorgaben beziehen sich
je Prozess auf die erste Gebäudefläche. Gibt es ausschließlich extensive
Dächer und kein Fassadengrün, setzt KlimaCheck deshalb in allen
Gebäudezellen den extensiven Typ. Bei gemischten Fällen kennzeichnet der
Fallbau die Einschränkung im Bericht. Die Fassadenbegrünung verwendet in PALM
den LAI des intensiven Zweigs, wie in B8 dokumentiert.
[PALM 25.10.1](../literatur/literatur.md#palm_src_docs_25_10), urban_surface_mod.f90, Initialisierung der Grünflächen und Feuchteaustausch ·
[Physikalische Grenzen](../../SCIENCE.md#zulässige-näherungen).
