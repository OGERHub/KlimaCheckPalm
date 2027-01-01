# Burntest: Robustheit, Rauschen, Sensitivität

Stand 14.11.2026. **Stufe A gerechnet (12.11.2026), noch nicht ausgewertet; B und C offen; D-Probe
abgebrochen (13.11.) und zurückgestellt.** Skripte unter
`validation/palm/burntest/` (`matrix.py`, `burntest.py`, `auswerten.py`), Tests
`validation/palm/burntest/test_burntest.py`.

## Wozu

KlimaCheck soll Szenarien gegeneinander vergleichen, nicht die absolute Physik treffen. Für
diesen Zweck sind drei Fragen offen:

1. **Robustheit:** Läuft die Vorgabe-Konfiguration (Puffer-Faktor 5) auch bei anderen
   Windrichtungen, Startzeiten und Maßnahmen durch? Der Absturz mit Puffer Stufe 1 kam im
   ersten LES-Zeitschritt ([methode-les-tagesgang.md](methode-les-tagesgang.md)). Die
   Begrünungsläufe sind zugleich die ersten PALM-Läufe mit `building_fraction`
   ([begruenung.md](begruenung.md)).
2. **Rauschen:** Eine LES ist turbulent. Zwei Läufe, die sich nur in der Zufallsfolge der
   Anfangsstörungen unterscheiden, liefern verschiedene Momentaufnahmen. Diese Streuung σ ist
   die Untergrenze dessen, was eine Differenzkarte zeigen kann. Ohne σ gibt es keine begründete
   Rauschschwelle (Projektentscheidung: keine Rauschschwellen ohne Sensitivitätsläufe).
3. **Sensitivität:** Bleibt der Szenariounterschied (Begrünung − Ist) in Vorzeichen, Muster und
   Größe erhalten, wenn Windrichtung, Transpiration oder Puffer anders gewählt werden? Wenn ja,
   ist der relative Vergleich belastbar, auch wenn die absoluten Werte von der Einstellung
   abhängen.

Die kleinste funktionierende Puffergröße wird bewusst nicht bestimmt; sie hängt von
Konfiguration und Anströmung ab (Projektentscheidung 11.11.2026). Der Burntest prüft nur, ob
die Vorgabe 5 trägt und ob 6 die Ergebnisse noch merklich ändert.

## Zufallsfolge

PALM stört das Anfangsfeld mit Zufallszahlen (`create_disturbances`). Der Parallel-Generator
setzt den Startwert je Gitterspalte aus der Lage und `ensemble_member_nr` zusammen
(`random_generator_parallel_mod.f90`, Zeile 129 und 177, PALM 25.10.1). Ein anderer Wert
ergibt andere Störungen bei sonst gleichem Lauf. `fall_bauen.py --ensemble N` (1–99) setzt ihn;
0 ist die PALM-Vorgabe. Auf derselben Zerlegung ist ein Lauf sonst reproduzierbar.

## Matrix

Basis wie die Web-Oberfläche: Legacy-Hof, Puffer-Faktor 5, Wind 180°, heißer Tag, Transpiration
an, kein Umgebungsring, LES 12–13 Uhr Ortszeit. Alle Läufe nutzen dasselbe h_max (Maximum über
die Burntest-Szenarien), damit Ist und Maßnahme dasselbe Gebiet haben.

| Stufe | Läufe | LES | Frage | Schätzung |
| --- | --- | --- | --- | --- |
| A | Wind 90/135/180/225/270°; Begrünung; Birke; ohne Transpiration; andere Zufallsfolge; Beginn 9 und 16 Uhr; Oberflächenmodus 9–18 Uhr | 10 min | stürzt etwas ab, bleiben die Werte im plausiblen Bereich | etwa 6 h |
| B | Ist mit Zufallsfolge 0, 1, 2; Birke; Begrünung | 60 min | σ je Zelle und im Flächenmittel; Szenariosignal gegen σ | etwa 11 h |
| C | Paare Ist/Begrünung mit Wind 135°, Wind 225°, ohne Transpiration, Puffer 6 | 60 min | bleibt Begrünung − Ist erhalten | etwa 18 h |

Szenarien (`matrix.SZENARIEN`): **baum** ist das Testszenario des Projektleiters (eine Birke);
**gruen** begrünt an allen Gebäuden die halbe Fassade (beide Geschosse) und das ganze Dach
extensiv. Der Umgebungsring (`--kontext`) fehlt, weil das Legacy-Paket nicht über den Hof
hinausreicht; er wird mit dem Steinmühle-Paket geprüft.

Die Schätzung rechnet je Puffer (`core/klimacheck_core/laufzeit.py`, gemeinsam mit dem Batch der Weboberfläche, 8 Kerne): Puffer 5 etwa
2,1 min Wandzeit je LES-Minute (`kc_legacyho_ist_les_5`, 328 × 176 Zellen), Puffer 2 etwa 1,6
(`kb_d_r180_ist_les`, 459 LES-Minuten in rund 741 min). Dazu kommen 8 min fest je Lauf.
`burntest.py plan` ersetzt die Werte durch den Median der schon gemessenen Läufe desselben
Puffers, aber nur aus LES-Fenstern ab 60 min: die 10-min-Läufe der Stufe A enthalten den
LES-Anlauf und lägen mit 3,5 zu hoch.

## Stufe D: Modusvergleich für die Didaktik

Frage (Projektleiter, 12.11.2026): Lässt sich für den Unterricht begründet nur der
Oberflächenmodus einsetzen? Er rechnet einen Tag in Minuten, die LES braucht Stunden.
Entscheidend ist, was bis 16 Uhr passiert; kühle Zuströmung und warme Abendluft kann nur die LES
zeigen.

| Teil | Festlegung |
| --- | --- |
| Szenarien | `ist`; `birken3`: drei Birken, 10 m, im Hof (356723,2 / 5645208,8), auf der Ostwiese (356746,2 / 5645165,8), am Südrand des Parkplatzes (356757,2 / 5645195,8); `tartan_sand`: Defaultbäume der Westwiese entfernt, dort Tartan 35 × 23 m, Sandplatz 17 × 21 m auf der Ostwiese |
| Anströmung | 180°, 225°, 270°, 90° (S, SW, W, O) |
| Zeit | 05–16 Uhr Ortszeit, also ab vor Sonnenaufgang (20. Juli, etwa 05:35 Uhr) |
| Modus | jeder Lauf als LES und im Oberflächenmodus |
| Rauschen | Ist bei 180° als LES mit zwei weiteren Zufallsfolgen (`d_r180_ist_les_e1`, `_e2`); Abweichungen zwischen den Modi zählen erst, wenn sie über dieser Streuung liegen |
| Puffer | 2 wie die LES der Web-Oberfläche (`kc_legacyho_les_scen_0_1`: 143 × 215 Zellen, 70,6 s Wandzeit je LES-Minute) |
| Auswertung | Differenzkarten Maßnahme − Ist in beiden Modi: räumliche Korrelation, ΔUTCI je Fläche, Rangfolge der Maßnahmen, Übereinstimmung der UTCI-Klassen; Zeitachsen beider Modi vorher abgleichen |

26 Läufe, davon 14 LES. Geschätzt rund 13 h je LES-Lauf, für 225° mehr (größeres Gitter); zusammen
etwa 8 Tage. Die Stufen B und C (Puffer 5, 12–13 Uhr) beantworten dieselben Fragen in einer Einstellung,
die für den Modusvergleich nicht gebraucht wird; Stufe D ersetzt sie dafür. Erst ein Probepaar mit Wind aus Süd, dann der Rest.

## Ablauf

Auf dem Rechenrechner mit der KlimaCheck-venv (`scripts/venv_anlegen.sh`); `pmeteo` nimmt das Skript
aus der PALM-meteo-venv (`KC_PMETEO_VENV`), `palmrun` aus dem `PATH`:

```bash
cd ~/dev/klimacheck/validation/palm/burntest
~/dev/klimacheck/.venv/bin/python burntest.py plan
nohup ~/dev/klimacheck/.venv/bin/python burntest.py laufen --stufen A > ~/dev/_palm_runs/burntest_A.log 2>&1 &
~/dev/klimacheck/.venv/bin/python burntest.py status
~/dev/klimacheck/.venv/bin/python auswerten.py
```

Stufe D: erst nur die verkürzte Probe (Wind 180°; LES Ist und Birken `dk_r180_*_les` von 11 bis
14 Uhr, Auswertung 12–14 Uhr, je rund 5 h; drei Oberflächenläufe; zusammen rund 10 h). Über den Rest
(26 Fälle, davon 14 LES, rund zehn Tage) wird nach ihrer Auswertung entschieden (Projektleiter
13.11.2026). `--rest` startet ihn, wenn beide Probe-LES fertig sind. Das Skript wartet, solange ein
anderer Burntest läuft, und schreibt nach `$KC_PALM_ARBEIT/BURNTEST/logs/stufe_d*.log`:

```bash
cd ~/dev/klimacheck
nohup bash validation/palm/burntest/stufe_d.sh > /dev/null 2>&1 &          # Probe
nohup bash validation/palm/burntest/stufe_d.sh --rest > /dev/null 2>&1 &   # Rest, nach der Probe
```

Abbrechen: `kill -TERM -- -<PGID>` mit der Prozessgruppe des Skripts (`ps -o pid,pgid,args -u $USER --forest`);
das beendet auch `burntest.py`, `palmrun` und PALM. Den unterbrochenen Fall baut der nächste Aufruf neu.

- Fertige und abgebrochene Läufe werden übersprungen (`--neu` wiederholt sie); ein unterbrochener
  Lauf wird beim nächsten Aufruf neu gebaut.
- Läuft schon ein Lauf der [Warteschlange](../laufverwaltung.md) oder ein anderer PALM-Lauf, wartet das
  Skript. Umgekehrt zählt die Warteschlange einen Burntest erst über dessen `palm`-Prozesse; während
  Fallbau und pmeteo des Burntests kann sie einen Lauf zulassen. Burntests daher bei leerer
  Warteschlange starten.
- Die Fälle heißen `kb_<modell>_<id>`, z. B. `kb_legacy_hof_d_r180_ist_les` (bis 13.11.2026 `kb_<id>`; die
  Auswertung nimmt den Namen aus dem Ergebnis-JSON), und erscheinen in der Fallliste der Web-Oberfläche; dort lassen sie
  sich ansehen und löschen.
- Ergebnisse: `~/dev/_palm_runs/BURNTEST/<id>.json` (Code-Stand `code` als `git describe --dirty`, Paket, Status, Absturzort, PALM-Meldungen,
  Wandzeiten, CPU-Zeiten, Zeitschritte), `bericht.md`, `bericht.json`, `rauschen.npz` (σ-Karten
  je Größe für spätere Differenzkarten).

## Auswertung

Kern = Originalhof ohne Puffer. Je Lauf das letzte Mittel (Stufe B und C 12:30–13:00 Uhr,
Stufe A die ganzen 10 min; `fall_bauen.py` setzt bei `--minuten` unter 30 Ausgabe- und
Mittelungsintervall auf die Laufdauer). Größen: Θ und Wind in 1,5 m, T_mrt und UTCI aus PALM-BIO,
Oberflächentemperatur am Ende.

- **A:** Status, Absturzort, Meldungen, Wandzeit, Wertebereich (Θ 273–330 K, Wind ≤ 20 m/s,
  UTCI −50 bis 60 °C, T_mrt −30 bis 90 °C, Oberfläche 250–360 K). Die Bereiche fangen nur grobe
  Fehler (NaN, Einheiten), sie sind keine Güteschwelle.
- **B:** σ je Zelle als Stichproben-Standardabweichung über die drei Ist-Läufe, dazu σ des
  Flächenmittels. Ein Szenariounterschied je Zelle gilt als deutlich, wenn
  |Δ| > 2·√2·σ (Unterschied zweier unabhängiger Läufe, bei Normalverteilung etwa 95 %).
  Signal/Rauschen = mittleres |Δ| / (√2 · mittleres σ); bei reinem Rauschen √(2/π) ≈ 0,8, deutlich darüber heißt Signal.
- **C:** Änderung des Ist-Kernmittels gegen die Basis in Vielfachen von σ; für Begrünung − Ist
  das Verhältnis der Mittel zur Basis, die räumliche Korrelation der Differenzkarten und der
  Anteil gleicher Vorzeichen in den Zellen mit deutlichem Basisunterschied.

## Grenzen

- Drei Ensembleläufe geben σ je Zelle nur grob (zwei Freiheitsgrade); das Flächenmittel von σ
  ist belastbarer. Reicht das nicht, `matrix._b` um weitere Zufallsfolgen erweitern.
- 60 min LES mit 30 min Einlauf und 30 min Mittel ist kurz. Das Rauschen eines ganzen Tagesgangs
  mit stündlichen Mitteln ist damit nicht gemessen, nur das einer Stunde zur Mittagszeit.
- Der Windbetrag wird aus den gemittelten Komponenten berechnet (Betrag des mittleren Vektors),
  nicht als Mittel der Beträge.
- Nur ein Standort (Legacy-Hof, ein Gebäude). Für die Steinmühle wiederholen, sobald ihr Paket
  steht.
