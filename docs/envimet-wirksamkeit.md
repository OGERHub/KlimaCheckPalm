# Beispielrechnung: Materialwirksamkeit ENVI-met gegen PALM

Stand 12.11.2026. Vergleicht für die Bauteile des Liebig- und des Stonemill-Modells die
ursprünglichen ENVI-met-Werte („ENVI-met alt“), die korrigierten Werte mit freier Quelle
(„ENVI-met korrigiert“, jetzt auch in `<KC_DATEN>/gemeinsam/envimet/projectdatabase.edb`) und die PALM-Abbildung des
[ENVI-met-Adapters](envimet-adapter.md). Gerechnet mit
`site/gemeinsam/scripts/envimet_wirksamkeit.py`; Ergebnisse auch als
`<KC_DATEN>/gemeinsam/envimet/wirksamkeit/wirksamkeit_liebig.csv` und `…/wirksamkeit_stonemill.csv`.

## Verfahren

Periodischer Wärmedurchgang mit Schichtmatrizen für eine Periode von 24 h (Matrixverfahren wie in
DIN EN ISO 13786; eigene Umsetzung, nicht gegen eine Normrechnung geprüft).

- **Wände und Dächer:** U-Wert mit Rse = 0,04 und Rsi = 0,13 m²K/W (Dach 0,10; Dach, wenn die Kennung überwiegend als Dach verwendet wird);
  C = Σ ρ c d; Y außen = Admittanz der Außenoberfläche gegen konstante Raumluft;
  f = Dämpfung des Tagesgangs Luft–Luft (|Y₁₂|/U); Phase = Zeitverschiebung in h;
  ΔT = Schwankung der Außenoberflächentemperatur bei 300 W/m² Amplitude der absorbierten
  Strahlung und äußerem Wärmeübergang 25 W/(m²K). PALM erhält dieselben Schichten (innerste
  halbiert); analytisch ergibt das dieselben Werte, daher keine eigene PALM-Zeile.
- **Beläge:** Schichten bis 2 m Tiefe, Unterseite adiabat. ENVI-met mit seinen 19 Schichten, PALM
  mit 8 Schichten nach der Überlappungsregel des Adapters. Natürlicher Boden unter dem Belag ist in
  beiden Fällen gleich gesetzt (λ = 1,0 W/(m·K), ρc = 2,0 MJ/(m³·K), Annahme), weil beide Modelle
  ihn aus dem Wassergehalt berechnen. Belag = versiegelte Dicke; C 0–10 cm = Wärmekapazität der
  obersten 10 cm; Y = Admittanz der Oberfläche; ΔT wie oben.
- Gras- und Kiesflächen (natürliche Oberfläche) fehlen in der Belagstabelle.

## Liebig (`base-liebieg-1m_v6_try.inx`)

| Bauteil | Anzahl | Variante | U [W/(m²K)] | C [kJ/(m²K)] | Y außen [W/(m²K)] | f | Phase [h] | ΔT [K] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `0000B2` | 3686 | ENVI-met alt | 0,84 | 439 | 5,58 | 0,13 | 14,2 | 10,3 |
| `0000B2` | 3686 | ENVI-met korrigiert | 0,77 | 609 | 6,26 | 0,06 | 18,0 | 10,1 |
| `0200G1` | 41 | ENVI-met alt | 5,88 | 56 | 8,43 | 0,99 | 0,6 | 9,1 |
| `0200G1` | 41 | ENVI-met korrigiert | 5,88 | 56 | 8,43 | 0,99 | 0,6 | 9,1 |
| `0200G2` | 16 | ENVI-met alt | 3,36 | 53 | 4,50 | 0,98 | 0,9 | 10,3 |
| `0200G2` | 16 | ENVI-met korrigiert | 3,26 | 53 | 4,37 | 0,98 | 1,0 | 10,3 |
| `0200ST` | 61 | ENVI-met alt | 5,84 | 202 | 16,43 | 0,91 | 1,6 | 8,4 |
| `0200ST` | 61 | ENVI-met korrigiert | 5,84 | 225 | 17,92 | 0,89 | 1,8 | 8,2 |
| `020ABD` | 69 | ENVI-met alt | 0,46 | 143 | 2,97 | 0,39 | 9,3 | 11,4 |
| `020ABD` | 69 | ENVI-met korrigiert | 0,28 | 95 | 1,17 | 0,51 | 7,0 | 11,8 |
| `020PVC` | 76 | ENVI-met alt | 0,45 | 140 | 2,63 | 0,37 | 9,5 | 11,4 |
| `020PVC` | 76 | ENVI-met korrigiert | 0,28 | 101 | 1,62 | 0,51 | 7,1 | 11,8 |
| `020RBS` | 22 | ENVI-met alt | 0,46 | 156 | 3,87 | 0,39 | 9,3 | 11,3 |
| `020RBS` | 22 | ENVI-met korrigiert | 0,29 | 121 | 3,06 | 0,51 | 7,1 | 11,7 |
| `020RCE` | 108 | ENVI-met alt | 0,46 | 135 | 2,40 | 0,39 | 9,2 | 11,4 |
| `020RCE` | 108 | ENVI-met korrigiert | 0,28 | 101 | 1,57 | 0,51 | 7,0 | 11,8 |
| `020RDS` | 23 | ENVI-met alt | 0,46 | 156 | 3,87 | 0,39 | 9,3 | 11,3 |
| `020RDS` | 23 | ENVI-met korrigiert | 0,29 | 121 | 3,06 | 0,51 | 7,1 | 11,7 |
| `020RFG` | 184 | ENVI-met alt | 0,46 | 143 | 2,97 | 0,39 | 9,3 | 11,4 |
| `020RFG` | 184 | ENVI-met korrigiert | 0,28 | 95 | 1,17 | 0,51 | 7,0 | 11,8 |
| `020RFW` | 184 | ENVI-met alt | 0,46 | 143 | 2,97 | 0,39 | 9,3 | 11,4 |
| `020RFW` | 184 | ENVI-met korrigiert | 0,28 | 95 | 1,17 | 0,51 | 7,0 | 11,8 |
| `020RRS` | 335 | ENVI-met alt | 0,46 | 156 | 3,87 | 0,39 | 9,3 | 11,3 |
| `020RRS` | 335 | ENVI-met korrigiert | 0,29 | 121 | 3,06 | 0,51 | 7,1 | 11,7 |
| `020RTD` | 808 | ENVI-met alt | 5,01 | 76 | 7,50 | 0,98 | 0,9 | 9,5 |
| `020RTD` | 808 | ENVI-met korrigiert | 5,26 | 84 | 8,17 | 0,98 | 1,0 | 9,3 |
| `020RTS` | 1433 | ENVI-met alt | 6,25 | 48 | 8,88 | 0,99 | 0,5 | 9,0 |
| `020RTS` | 1433 | ENVI-met korrigiert | 6,51 | 72 | 10,03 | 0,99 | 0,6 | 8,8 |
| `020RTT` | 326 | ENVI-met alt | 5,01 | 76 | 7,50 | 0,98 | 0,9 | 9,5 |
| `020RTT` | 326 | ENVI-met korrigiert | 5,26 | 84 | 8,17 | 0,98 | 1,0 | 9,3 |

| Belag | Zellen | Variante | Belag [cm] | C 0–10 cm [kJ/(m²K)] | Y [W/(m²K)] | ΔT [K] |
| --- | --- | --- | --- | --- | --- | --- |
| `0200BA` | 2082 | ENVI-met alt | 6 | 223 | 15,7 | 8,1 |
| `0200BA` | 2082 | ENVI-met korrigiert | 6 | 251 | 19,7 | 7,7 |
| `0200BA` | 2082 | PALM | 7 | 260 | 20,9 | 7,5 |
| `0200GS` | 373 | ENVI-met alt | 8 | 216 | 18,4 | 7,8 |
| `0200GS` | 373 | ENVI-met korrigiert | 8 | 232 | 17,9 | 7,9 |
| `0200GS` | 373 | PALM | 7 | 234 | 17,8 | 7,9 |
| `0200KG` | 18 | ENVI-met alt | 3 | 200 | 12,1 | 8,7 |
| `0200KG` | 18 | ENVI-met korrigiert | 3 | 193 | 12,0 | 8,7 |
| `0200KG` | 18 | PALM | 3 | 193 | 12,0 | 8,7 |
| `0200PG` | 3817 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0200PG` | 3817 | ENVI-met korrigiert | 4 | 208 | 14,1 | 8,4 |
| `0200PG` | 3817 | PALM | 3 | 206 | 13,6 | 8,5 |
| `0200PL` | 1047 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0200PL` | 1047 | ENVI-met korrigiert | 4 | 208 | 14,1 | 8,4 |
| `0200PL` | 1047 | PALM | 3 | 206 | 13,6 | 8,5 |
| `0200PP` | 29074 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0200PP` | 29074 | ENVI-met korrigiert | 4 | 208 | 14,1 | 8,4 |
| `0200PP` | 29074 | PALM | 3 | 206 | 13,6 | 8,5 |
| `0200ST` | 6104 | ENVI-met alt | 30 | 225 | 12,1 | 8,7 |
| `0200ST` | 6104 | ENVI-met korrigiert | 30 | 194 | 10,8 | 9,0 |
| `0200ST` | 6104 | PALM | 27 | 194 | 10,8 | 9,0 |
| `0200U3` | 61 | ENVI-met alt | 20 | 211 | 20,8 | 7,3 |
| `0200U3` | 61 | ENVI-met korrigiert | 20 | 228 | 17,7 | 8,0 |
| `0200U3` | 61 | PALM | 13 | 228 | 17,4 | 8,0 |
| `0200U7` | 50 | ENVI-met alt | 20 | 208 | 16,0 | 7,9 |
| `0200U7` | 50 | ENVI-met korrigiert | 20 | 220 | 16,5 | 7,8 |
| `0200U7` | 50 | PALM | 13 | 220 | 16,4 | 7,9 |
| `0200WD` | 45 | ENVI-met alt | 10 | 45 | 6,7 | 9,7 |
| `0200WD` | 45 | ENVI-met korrigiert | 10 | 85 | 2,6 | 11,2 |
| `0200WD` | 45 | PALM | 7 | 119 | 2,5 | 11,1 |

## Stonemill (`stonemill.inx` alt, `stonemill_korrigiert.inx` neu)

`000000` ist in ENVI-met die Vorgabewand „Default Wall – moderate insulation“ (1 cm Putz, 12 cm
Dämmung, 18 cm Beton), mit den alten Dämmwerten (λ 0,07, 400 kg/m³). Die neuen Schul-/Bürobauteile
`02KSWA` und `02KSDA` folgen dem Referenzgebäude für Nichtwohngebäude (siehe
[ENVI-met-Adapter](envimet-adapter.md#stonemill)).

| Bauteil | Anzahl | Variante | U [W/(m²K)] | C [kJ/(m²K)] | Y außen [W/(m²K)] | f | Phase [h] | ΔT [K] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `000000` | 70 | ENVI-met alt | 0,50 | 424 | 2,44 | 0,16 | 12,1 | 11,4 |
| `02KSDA` | 35 | ENVI-met korrigiert | 0,19 | 472 | 1,23 | 0,15 | 12,0 | 11,8 |
| `02KSWA` | 35 | ENVI-met korrigiert | 0,28 | 424 | 1,35 | 0,19 | 9,4 | 11,8 |

| Belag | Zellen | Variante | Belag [cm] | C 0–10 cm [kJ/(m²K)] | Y [W/(m²K)] | ΔT [K] |
| --- | --- | --- | --- | --- | --- | --- |
| `0200PG` | 2535 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0200PG` | 2535 | ENVI-met korrigiert | 4 | 208 | 14,1 | 8,4 |
| `0200PG` | 2535 | PALM | 3 | 206 | 13,6 | 8,5 |
| `0200PL` | 723 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0200PL` | 723 | ENVI-met korrigiert | 4 | 208 | 14,1 | 8,4 |
| `0200PL` | 723 | PALM | 3 | 206 | 13,6 | 8,5 |
| `0200PP` | 217 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0200PP` | 217 | ENVI-met korrigiert | 4 | 208 | 14,1 | 8,4 |
| `0200PP` | 217 | PALM | 3 | 206 | 13,6 | 8,5 |
| `0201GR` | 105 | ENVI-met alt | 6 | 223 | 15,7 | 8,1 |
| `0201KR` | 162 | ENVI-met alt | 10 | 45 | 6,7 | 9,7 |
| `0201KR` | 162 | ENVI-met korrigiert | 6 | 110 | 2,9 | 10,9 |
| `0201KR` | 162 | PALM | 7 | 94 | 2,6 | 11,1 |
| `0201TT` | 224 | ENVI-met alt | 4 | 203 | 13,8 | 8,4 |
| `0201TT` | 224 | ENVI-met korrigiert | 10 | 198 | 5,0 | 10,2 |
| `0201TT` | 224 | PALM | 7 | 199 | 5,2 | 10,1 |

## Böden: Feldkapazität und Welkepunkt

Pflanzenverfügbares Wasser (FK − WP) je Meter Boden. ENVI-met-Werte aus der Materialliste,
PALM-Werte aus `soil_pars` der zugeordneten Klasse
([PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101)).

| Boden | ENVI-met FK / WP | ENVI-met [mm/m] | PALM-Klasse | PALM FK / WP | PALM [mm/m] |
| --- | --- | --- | --- | --- | --- |
| Sand `0200SD` | 0,135 / 0,070 | 65 | 1 coarse | 0,244 / 0,059 | 185 |
| lehmiger Sand `0200LS` | 0,150 / 0,075 | 75 | 1 coarse | 0,244 / 0,059 | 185 |
| sandiger Lehm `0200SL` | 0,195 / 0,114 | 81 | 2 medium | 0,347 / 0,151 | 196 |
| Lehm `0200LE` | 0,240 / 0,155 | 85 | 2 medium | 0,347 / 0,151 | 196 |
| Kies `0200GV` | 0,080 / 0,030 | 50 | 1 coarse | 0,244 / 0,059 | 185 |
| Tragschicht `0200UF` | 0,100 / 0,040 | 60 | 1 coarse | 0,244 / 0,059 | 185 |

## Befund

- **Wände:** Die Korrektur verändert vor allem Wärmedurchgang und Speicher, kaum die
  Oberflächenschwankung. Ziegelwand `0000B2`: U 0,84 → 0,77, Speicher 439 → 609 kJ/(m²K),
  Phase 14 → 18 h. Gedämmte Flachdächer: U 0,46 → 0,28 durch die Dämmung (λ 0,07 → 0,036), die
  Außenoberfläche schwingt um 0,4 K stärker.
- **Beläge:** Die Baustoffkorrekturen ändern die Oberflächenschwankung um höchstens 0,7 K; deutlich
  sind Holz (`0200WD`: λ 0,9 → 0,12, ΔT +1,5 K) sowie Tartan und Kunstrasen (+1,7 und +1,2 K). Die
  PALM-Schichtung verkürzt dünne Beläge (4 → 3 cm, 20 → 13 cm), die Oberflächenwerte bleiben
  dabei innerhalb von 0,2 K.
- **Böden:** In dieser Zuordnung hält PALM mehr pflanzenverfügbares Wasser als ENVI-met
  (185–196 statt 50–85 mm je Meter), weil PALMs Feldkapazität bei −10 kPa auf den eigenen
  Retentionskurven liegt.
