# Fassaden- und Dachbegrünung

Stand 11.11.2026. **Umgesetzt** als Maßnahmen `fassadengruen` und `dachgruen`
(`core/klimacheck_core/szenario.py`), Raster `gruen_eg`, `gruen_og`, `gruen_dach`,
`gruen_dach_art` im Standort und Übersetzung in `palm_treiber.begruenung`
(`building_fraction`, `building_general_pars`); Tests `core/tests/test_begruenung.py`. Noch kein
PALM-Lauf mit Begrünung.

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

## Vorgesehene Maßnahmen

- **Fassadenbegrünung:** Fläche (Rechteck oder Kreis) über Gebäudezellen, Anteil der Wand
  (0 bis 1 − Fensteranteil des Gebäudetyps), Geschosse (Erdgeschoss, Obergeschosse, beide).
  Übersetzung: Grün = Anteil, Fenster = Vorgabe des Typs, Wand = 1 − Grün − Fenster.
- **Dachbegrünung:** Fläche über Gebäudezellen, Anteil des Dachs, Art (extensiv, intensiv).
  Übersetzung: Index 8 = Anteil, Index 2 = 1 − Anteil, Index 5 = 0; `green_type_roof` aus der Art.

Im Standort kämen zwei optionale Raster dazu (`fassade_gruen`, `dach_gruen`, Anteil 0–1, dazu die
Geschosswahl und die Dachart), im Standortpaket als GeoTIFF. Die Bearbeitung bleibt von PALM
unabhängig; nur `palm_treiber.py` schreibt `building_fraction`.

## Offen

- Prüfen, ob PALM für die Grünflächen eine eigene Transpiration rechnet und welche Bodenfeuchte
  dabei gilt; sonst ist Begrünung nur eine andere Wärmekapazität und Albedo.
- Literaturwerte für den Anteil typischer Fassaden- und Dachbegrünung an Schulgebäuden.
