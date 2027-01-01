# Sprachmodul, Durchlauf 1: Wertelisten und Kataloge (Schicht 4)

Stand 22.11.2026. Erzeugt aus den Quelldateien (Texte wörtlich). Spalte „bleibt in der Fachdatei“ nennt, was nicht ins
Sprachmodul wandert. Schlüssel nach [Sprachmodul-Plan](sprachmodul-plan.md); Codes aus den Runden 1–11. Spalte „OK?“ wie gehabt.

**Einordnung 31.12.2026:** Diese Tabellen bewahren den damaligen Wortlaut.
Insbesondere die winddamp-Zeile mit „Randwind“ und „Vorgabe aus“ beschreibt
keinen heutigen Stand. winddamp dämpft den Startwind der LES. Neue Webfälle
haben es bei beiden Pufferkarten eingeschaltet, beim gleichmäßigen Puffer
ist es immer ein. Maßgeblich sind die [aktuelle Anleitung, Abschnitt 8](../web/de/anleitung.md#8-simulation-vorbereiten)
und `fallrezept.PUFFERKARTEN`; der historische Einzelvergleich belegt keine
allgemeine Wirkungslosigkeit.

**Grundsatz Einheiten:** Die Titel enthalten heute die Einheit („Lufttemperatur 2 m (°C)“). In 1.1 steht der Titel ohne
Einheit im Sprachmodul; die Einheit kommt aus dem Feld `unit` der Größe und wird bei der Ausgabe angehängt.

## A. Größen (`ergebnisse.py` `GROESSEN`, `groessen.json`)

Einheiten in Fachdatei und Exportmetadaten als CF-Code (Runde 10): `degC`, `m s-1`, `W m-2`. Die Anzeige leitet daraus das
Zeichen ab (`degC` → „°C“, `m s-1` → „m/s“, `W m-2` → „W/m²“) und hängt es an den einheitenfreien Titel an, wo es gebraucht
wird (Karte, Legende, Bericht, Export). Höhenangaben gehören zum Titel („Lufttemperatur 2 m“).

| Code | Titel heute | Schlüssel Titel = Text | Schlüssel Erklärung | bleibt in der Fachdatei | OK? |
|---|---|---|---|---|---|
| `ta2m` | Lufttemperatur 2 m (°C) | `quantity.ta2m.title` = „Lufttemperatur 2 m“ | `quantity.ta2m.explanation` | Ausgabeart `av`, Muster, `unit` `degC`, `scale` [15, 40], `difference_range` 3 | |
| `theta` | Θ 1,5 m (°C) | `quantity.theta.title` = „Θ 1,5 m“ | `quantity.theta.explanation` | Ausgabeart `av`, Muster, `unit` `degC`, `scale` [15, 40], `difference_range` 3 | |
| `wind` | Wind 1,5 m (m/s) | `quantity.wind.title` = „Wind 1,5 m“ | `quantity.wind.explanation` | Ausgabeart `av`, Muster, `unit` `m s-1`, `scale` [0, 5], `difference_range` 2 | |
| `bio_mrt` | T_mrt (°C) | `quantity.bio_mrt.title` = „T_mrt“ | `quantity.bio_mrt.explanation` | Ausgabeart `xy`, Muster, `unit` `degC`, `scale` [20, 80], `difference_range` 20 | |
| `utci` | UTCI (°C) | `quantity.utci.title` = „UTCI“ | `quantity.utci.explanation` | Ausgabeart `xy`, Muster, `unit` `degC`, `scale` [9, 46], `difference_range` 5 | |
| `utci_av` | UTCI, Mittel (°C) | `quantity.utci_av.title` = „UTCI, Mittel“ | `quantity.utci_av.explanation` | Ausgabeart `av`, Muster, `unit` `degC`, `scale` [9, 46], `difference_range` 5 | |
| `bio_utci` | UTCI PALM-BIO (°C) | `quantity.bio_utci.title` = „UTCI PALM-BIO“ | `quantity.bio_utci.explanation` | Ausgabeart `xy`, Muster, `unit` `degC`, `scale` [9, 46], `difference_range` 5 | |
| `bio_perct` | Gefühlte Temperatur PT (°C) | `quantity.bio_perct.title` = „Gefühlte Temperatur PT“ | `quantity.bio_perct.explanation` | Ausgabeart `xy`, Muster, `unit` `degC`, `scale` [15, 50], `difference_range` 5 | |
| `bio_mrt_av` | T_mrt, Mittel (°C) | `quantity.bio_mrt_av.title` = „T_mrt, Mittel“ | `quantity.bio_mrt_av.explanation` | Ausgabeart `av`, Muster, `unit` `degC`, `scale` [20, 80], `difference_range` 20 | |
| `bio_utci_av` | UTCI PALM-BIO, Mittel (°C) | `quantity.bio_utci_av.title` = „UTCI PALM-BIO, Mittel“ | `quantity.bio_utci_av.explanation` | Ausgabeart `av`, Muster, `unit` `degC`, `scale` [9, 46], `difference_range` 5 | |
| `tsurf` | Oberflächentemperatur (°C) | `quantity.tsurf.title` = „Oberflächentemperatur“ | `quantity.tsurf.explanation` | Ausgabeart `xy`, Muster, `unit` `degC`, `scale` [15, 65], `difference_range` 15 | |
| `rad_net` | Strahlungsbilanz (W/m²) | `quantity.rad_net.title` = „Strahlungsbilanz“ | `quantity.rad_net.explanation` | Ausgabeart `xy`, Muster, `unit` `W m-2`, `scale` [-150, 750], `difference_range` 200 | |
| `shf` | Fühlbarer Wärmestrom (W/m²) | `quantity.shf.title` = „Fühlbarer Wärmestrom“ | `quantity.shf.explanation` | Ausgabeart `xy`, Muster, `unit` `W m-2`, `scale` [-100, 400], `difference_range` 100 | |
| `qsws` | Latenter Wärmestrom (W/m²) | `quantity.qsws.title` = „Latenter Wärmestrom“ | `quantity.qsws.explanation` | Ausgabeart `xy`, Muster, `unit` `W m-2`, `scale` [-50, 400], `difference_range` 100 | |
| `ghf` | Bodenwärmestrom (W/m²) | `quantity.ghf.title` = „Bodenwärmestrom“ | `quantity.ghf.explanation` | Ausgabeart `xy`, Muster, `unit` `W m-2`, `scale` [-150, 250], `difference_range` 100 | |

Erklärungen wörtlich (`groessen.json` `erklaerung`):

- `quantity.ta2m.explanation`: Lufttemperatur 2 m über der Oberfläche, wie eine Wetterstation sie misst. Unterscheidet sich im Hof oft nur um wenige Zehntel Grad.
- `quantity.theta.explanation`: Lufttemperatur in 1,5 m (potentielle Temperatur, bei Hofhöhen praktisch gleich der gemessenen Temperatur).
- `quantity.wind.explanation`: Windgeschwindigkeit in Kopfhöhe. Mehr Wind kühlt Menschen, Gebäude und Bäume bremsen ihn.
- `quantity.bio_mrt.explanation`: Wie stark Sonne und warme Wände und Böden einen Menschen aufheizen, als Temperatur ausgedrückt. In der Sonne oft 20–30 °C über der Luft, im Schatten nahe der Luft.
- `quantity.utci.explanation`: Wie belastend die Hitze für Menschen ist: Luft, Sonne, warme Flächen, Wind und Feuchte zusammen, als Temperatur ausgedrückt. Ab 26 °C beginnt Hitzestress.
- `quantity.utci_av.explanation`: Wie belastend die Hitze für Menschen ist: Luft, Sonne, warme Flächen, Wind und Feuchte zusammen, als Temperatur ausgedrückt. Ab 26 °C beginnt Hitzestress. 30-Minuten-Mittel, ruhiger als der Momentanwert.
- `quantity.bio_utci.explanation`: Wie belastend die Hitze für Menschen ist: Luft, Sonne, warme Flächen, Wind und Feuchte zusammen, als Temperatur ausgedrückt. Ab 26 °C beginnt Hitzestress. Von PALM berechnet (Wind etwas anders gebildet als bei KlimaCheck).
- `quantity.bio_perct.explanation`: Gefühlte Temperatur nach dem Klima-Michel-Modell (PALM). Ähnlich wie UTCI, andere Rechenweise; nur in LES-Läufen.
- `quantity.bio_mrt_av.explanation`: Wie stark Sonne und warme Wände und Böden einen Menschen aufheizen, als Temperatur ausgedrückt. In der Sonne oft 20–30 °C über der Luft, im Schatten nahe der Luft. 30-Minuten-Mittel, ruhiger als der Momentanwert.
- `quantity.bio_utci_av.explanation`: Wie belastend die Hitze für Menschen ist: Luft, Sonne, warme Flächen, Wind und Feuchte zusammen, als Temperatur ausgedrückt. Ab 26 °C beginnt Hitzestress. 30-Minuten-Mittel, ruhiger als der Momentanwert. Von PALM berechnet (Wind etwas anders gebildet als bei KlimaCheck).
- `quantity.tsurf.explanation`: Temperatur der Oberfläche selbst (Boden, Weg, Dach). Fühlt man beim Anfassen oder Barfußgehen; heiße Flächen wärmen die Luft und strahlen abends nach.
- `quantity.rad_net.explanation`: Strahlungsbilanz: wie viel Energie aus Sonne und Himmel die Oberfläche netto aufnimmt. Diese Energie geht dann in Luft, Verdunstung oder Boden.
- `quantity.shf.explanation`: Fühlbarer Wärmestrom: Energie, mit der die Oberfläche die Luft direkt erwärmt. Hoch über trockenen, heißen Belägen.
- `quantity.qsws.explanation`: Latenter Wärmestrom: Energie, die in Verdunstung geht und dadurch kühlt. Hoch über Rasen, Beeten und Bäumen mit Wasser.
- `quantity.ghf.explanation`: Bodenwärmestrom: Energie, die tagsüber in den Boden geht und abends wieder herauskommt. Nur für natürliche Flächen, nicht für Dächer und Wände.

**Größengruppen** (`groessen.json` `gruppe`, fünf Schlüssel; die Fachdatei speichert den Code, die Oberfläche zeigt den Text):

| Code | Schlüssel = Text heute | Größen | OK? |
|---|---|---|---|
| `comfort` | `quantity_group.comfort` = „Komfort“ | `utci`, `utci_av`, `bio_utci`, `bio_utci_av`, `bio_perct` | |
| `air` | `quantity_group.air` = „Luft“ | `theta`, `ta2m`, `wind` | |
| `surface` | `quantity_group.surface` = „Oberfläche“ | `tsurf` | |
| `radiation` | `quantity_group.radiation` = „Strahlung“ | `bio_mrt`, `bio_mrt_av` | |
| `energy_balance` | `quantity_group.energy_balance` = „Energiebilanz“ | `rad_net`, `shf`, `qsws`, `ghf` | |

**Titelvarianten** (`ergebnisse.py` Zeile 270–285). Acht Schlüssel; Anzeige = Titel + Einheit + Zusatz.

**Reihenfolge ist Teil der Regel.** Der Code prüft in dieser Folge, eine spätere Regel überschreibt eine frühere:
1. Grundzusatz nach Ausgabeart: `3d`, sonst `ofl`, sonst „Momentanwert“, wenn die Ausgabeart von der Vorgabe der Größe abweicht.
2. UTCI aus der LES-Ausgabe ersetzt den Zusatz.
3. Vorgegebener 10-m-Wind ersetzt Titel **und** Zusatz.
4. Θ in `xy` ersetzt Titel **und** Zusatz.

Dadurch kann „Momentanwert“ den Sondertitel für Wind oder Θ nicht verdrängen; ohne vorgegebenen 10-m-Wind bleibt
beim Wind in `xy` „Wind 1,5 m – Momentanwert“ (Wind hat als Vorgabe `av`). Das Sprachmodul übernimmt diese Folge
unverändert; ein Test prüft je Zeile das Ergebnis.

| Folge | Auslösebedingung | Titel | Zusatz-Schlüssel = Text heute | Ergebnis heute | OK? |
|---|---|---|---|---|---|
| 1 | Ausgabeart `3d` (Oberflächenmodus: T_mrt aus dem Strahlungsmodell, Vorlauf) | Titel der Größe | `quantity.variant.radiation_model_spinup` = „Strahlungsmodell, Vorlauf“ | „T_mrt (°C) – Strahlungsmodell, Vorlauf“ | |
| 1 | Ausgabeart `ofl` (UTCI im Oberflächenmodus) | Titel der Größe | `quantity.variant.surface_mode_prescribed_air` = „Modellwert, Luft und Wind vorgegeben“ | „UTCI (°C) – Modellwert, Luft und Wind vorgegeben“ | |
| 1 | Ausgabeart weicht von der Vorgabe ab (z. B. `xy` statt `av`) | Titel der Größe | `quantity.variant.instantaneous` = „Momentanwert“ | „Lufttemperatur 2 m (°C) – Momentanwert“ | |
| 2 | `utci`, `utci_av` mit Ausgabeart `xy` oder `av` (LES) | Titel der Größe | `quantity.variant.recomputed_from_les` = „nachberechnet aus der LES-Ausgabe“ | „UTCI (°C) – nachberechnet aus der LES-Ausgabe“ | |
| 3 | `wind` mit Ausgabeart `xy` und vorgegebenem 10-m-Wind (`_ofl_wind`, Oberflächenmodus) | **Sondertitel** `quantity.wind.title_prescribed` = „Wind“ (ersetzt „Wind 1,5 m“) | `quantity.variant.prescribed_10m_wind` = „vorgegeben: 10-m-Wind des Meteo-Profils, im Vorlauf nicht berechnet“ | „Wind (m/s) – vorgegeben: …“ | |
| 4 | `theta` mit Ausgabeart `xy` (Oberflächenmodus) | **Sondertitel** `quantity.theta.title_lowest_level` = „Θ unterste Höhe“ (ersetzt „Θ 1,5 m“) | `quantity.variant.prescribed_air` = „im Vorlauf vorgegebene Luft“ | „Θ unterste Höhe (°C) – im Vorlauf vorgegebene Luft“ | |

## B. Feld-Erklärungen (`parameter.json`, 44 Felder)

Links der tatsächliche 1.0-Schlüssel (Eingabekennung der Oberfläche), rechts der 1.1-Zielschlüssel, gebildet aus Werkzeug
bzw. Bereich und dem Code aus den Runden 1–8. Je Zielschlüssel drei Texte: `.title`, `.short`, `.text`. `quelle` bleibt
in der Fachdatei als Doku-Anker. Volltexte wörtlich.

| 1.0 | 1.1-Zielschlüssel | Titel | Kurz | Text | OK? |
|---|---|---|---|---|---|
| `radius` | `field.pavement.circle_radius_m` | Radius (Belag) | Radius des Kreises in Metern, in dem der Belag gesetzt wird. | Alle Zellen, deren Mittelpunkt im Kreis liegt, bekommen das gewählte Material. Gebäude bleiben unverändert; geänderte Zellen gelten als festgelegt (Herkunft 1). | |
| `vart` | `field.paint_vegetation.vegetation_kind` | Vegetation: Art | Baumzellen, Hecke oder Vegetation entfernen (Stufe 1, einfach). | Stufe 1 malt Vegetation zellweise. Baumzellen: Blattflächendichte 1,0 m²/m³ von 40 % der Höhe bis zur Höhe; Hecke: 2,0 m²/m³ vom Boden bis zur Höhe. Beide Werte sind Annahmen ohne Messgrundlage (Legacy-Regel). | **Übernahme:** beide LAD-Werte als unbelegte Altannahme kennzeichnen (`status: approximation`, `evidence_required: true`, wie Materialdatenbank); Hilfetext neu fassen, sobald die eigenen, literaturgestützten Heckenprofile greifen. |
| `vh` | `field.paint_vegetation.height_m` | Vegetation: Höhe | Höhe der gemalten Vegetation in Metern. | Oberkante der Baumzellen bzw. der Hecke. Eine Höhe über der bisher höchsten Oberkante des Standorts erhöht h_max und damit das Gitter aller Simulationen des Standorts. | |
| `vradius` | `field.paint_vegetation.circle_radius_m` | Vegetation: Pinselradius | Pinselradius in Metern. | Größe des Kreises, in dem ein Klick Vegetation malt oder entfernt. | |
| `bh` | `field.tree.height_m` | Baum: Höhe | Gesamthöhe des Baums in Metern. | Stufe 2 (Parameterbaum): Die Krone ist ein Rotationsellipsoid zwischen Kronenansatz und Gesamthöhe. | |
| `ba` | `field.tree.crown_base_height_m` | Baum: Kronenansatz | Höhe der Kronenunterkante in Metern. | Unter dem Kronenansatz ist nur der Stamm; die Krone reicht vom Kronenansatz bis zur Gesamthöhe. | |
| `br` | `field.tree.crown_radius_m` | Baum: Kronenradius | Waagerechter Radius der Krone in Metern. | Halbe Kronenbreite des Ellipsoids. Die Krone darf über benachbarte Zellen reichen. | |
| `bart` | `field.tree.density` | Baum: Dichte | Dichteklasse der Krone (licht, mittel, dicht). | Die Klasse legt die Blattflächendichte der Krone fest (Werte im Materialkatalog, Annahme). Dichtere Kronen werfen mehr Schatten und verdunsten mehr. | |
| `gruengeschoss` | `field.green_facade.floor` | Fassadengrün: Geschosse | Welche Geschosse begrünt werden: alle, Erdgeschoss oder Obergeschosse. | PALM unterscheidet Erdgeschoss und Obergeschosse; die Begrünung gilt für alle Wände der gewählten Ebene einer Gebäudesäule. Grün plus Fenster plus Wand ergeben 1, der Grünanteil ist höchstens 1 − Fensteranteil. | |
| `dachart` | `field.green_roof.green_roof_kind` | Gründach: Art | Extensives (flach, LAI 2) oder intensives Gründach (Dachgarten, LAI 4). | Werte aus PALM (urban_surface_mod.f90): extensiv mit 20 cm Substrat, intensiv mit 80 cm. Auf Metalldächern ersetzt KlimaCheck die Dachschichten unter dem Grün (sichtbare Modellanpassung). | |
| `ph` | `field.palm_tree.height_m` | PALM-Baum: Höhe | Baumhöhe in Metern; leer = Vorgabe der Gattung. | Stufe 3 (PALM-Baum über palm_csd). Fehlende Werte kommen aus der Maßnahme, der Baumbibliothek (nur Werte mit Literaturquelle) oder der Vorgabetabelle von palm_csd; die Herkunft steht im Fallbericht. | |
| `pk` | `field.palm_tree.crown_diameter_m` | PALM-Baum: Kronendurchmesser | Kronendurchmesser in Metern; leer = Vorgabe der Gattung. | Wie Höhe: Maßnahme, Baumbibliothek, sonst palm_csd-Vorgabe (Berliner Baumstatistik). | |
| `pl` | `field.palm_tree.lai` | PALM-Baum: LAI | Blattflächenindex (LAI) der Krone; leer = Vorgabe. | Blattfläche je Grundfläche in m²/m². Das vertikale Profil der Blattflächendichte folgt Lalic und Mihailovic (2004), normiert auf den LAI. | |
| `windmin` | `field.simulation.wind_min_ms` | Mindestwind | Mindestwind dieses Falls in m/s (nur mit Messreihe); die Reihe selbst bleibt unverändert. | Stunden mit schwächerem gemessenem Wind werden auf diesen Wert angehoben. Vorgabe 2 m/s; das macht stille Tage windiger als gemessen. 0 lässt den Wind, wie er ist; ob die LES mit Offline-Nesting bei Windstille stabil läuft, wird noch geprüft. | |
| `modus` | `field.simulation.mode` | Modus | LES: aufgelöste Strömung (Stunden). Oberfläche: nur Vorlauf der Oberflächen (Minuten). | LES rechnet 24 h Vorlauf der Oberflächen, danach die Strömung im LES-Fenster mit Rändern aus PALM-meteo. Der Oberflächenmodus rechnet nur den Vorlauf: Luft und Wind sind vorgegeben, nur Strahlung und Oberflächen werden gerechnet. Oberflächentemperatur, Strahlungstemperatur und gefühlte Hitze gelten für diese Bedingungen; ihre Übereinstimmung mit Messungen ist gesondert zu prüfen. Änderungen der örtlichen Luft und des Windes werden dabei nicht berechnet. | |
| `puffer` | `field.simulation.buffer_factor` | Puffer | Homogener Rasen um das Gebiet, als Vielfaches der höchsten Oberkante (Vorgabe 2). | Luvseitig Faktor · h_max, leeseitig das Doppelte, seitlich die Hälfte. Mit Faktor 2 lief die LES stabil und schneller als mit 5. Die Laufzeit wächst etwa mit der Fläche. | |
| `kontext` | `field.simulation.context_m` | Umgebung | Ring echter Umgebung um den Hof in Metern, der mitgerechnet wird. | Nachbargebäude und -flächen werfen Schatten und lenken den Wind; ausgewertet wird nur der Hof. Faustregel bei Sonne über 30°: Ost und West bis 1,7 × Nachbarhöhe, Süd 0,6 ×, Nord fast nichts. Größer heißt langsamer. | |
| `sonnefenster` | `field.simulation.sun_window_enabled` | Fenster nach Sonnenhöhe | LES-Fenster aus der Sonnenhöhe statt fester Uhrzeiten. | Das Fenster umfasst die Stunden, in denen die Sonne höher steht als der angegebene Winkel (PALM-Formel), auf volle Stunden gerundet. Köln, 20. Juli, 30°: 9–18 Uhr. | |
| `sonneab` | `field.simulation.sun_elevation_min_deg` | Mindest-Sonnenhöhe | Mindest-Sonnenhöhe in Grad für das LES-Fenster (Vorgabe 30). | Unter dieser Sonnenhöhe wird keine LES gerechnet; die Oberflächen laufen im Vorlauf trotzdem den ganzen Tag. | |
| `von` | `field.simulation.start_local_h` | Fenster von | Beginn des LES-Fensters (Ortszeit), wenn nicht nach Sonnenhöhe. | Ganze Stunde Ortszeit. Jede LES-Stunde kostet Stunden Rechenzeit. | |
| `bis` | `field.simulation.end_local_h` | Fenster bis | Ende des LES-Fensters (Ortszeit), wenn nicht nach Sonnenhöhe. | Ganze Stunde Ortszeit; im Oberflächenmodus endet hier der Vorlauf. | |
| `tag` | `field.simulation.date` | Tag | Datum des gerechneten Tags (Sonnenstand); bei Messreihen der Tag aus der Reihe. | Bestimmt den Sonnenstand. Mit einer Messreihe muss der Tag in der Reihe liegen; bei einer Gesamtreihe wählt der Kalender den Tag. | |
| `winddamp` | `field.simulation.winddamp` | winddamp | Dämpfung des Randwinds unter 7 m in PALM-meteo; Vorgabe aus. | Im Hof ohne nachweisbare Wirkung, daher standardmäßig aus. | |
| `transpiration` | `field.simulation.transpiration_enabled` | Transpiration | Verdunstungskühlung der Baumkronen; Vorgabe an. | PALM plant_canopy_transpiration. Ausschalten nur zur Diagnose: Die Kronen geben dann ihre aufgenommene Energie nur als fühlbare Wärme ab. | |
| `weglassen` | `field.simulation.skip_incomplete_trees` | Unvollständige Bäume weglassen | Bäume mit fehlenden Maßen auslassen statt abzubrechen. | Bäume ohne vollständige Maße (z. B. aus dem Baumkataster ohne Kronenansatz) werden nicht ergänzt. Ohne diese Option bricht der Fallbau ab; mit ihr stehen die ausgelassenen Bäume im Fallbericht. | |
| `batchname` | `field.batch.batch_id` | Batchname | Name des Batchs (a–z, 0–9, _). | Beim Anlegen werden Fallnamen reserviert und Szenario und Wetter je Fall eingefroren; spätere Änderungen in der Oberfläche ändern den Batch nicht. | |
| `emittel` | `field.results.averages_enabled` | Mittelwerte | 30-Minuten-Mittel statt Momentanwerte zeigen. | Momentanwerte einzelner Zellen sind durch Turbulenz unruhig; für Aussagen Flächenmittel und gemittelte Größen verwenden. | |
| `eskala` | `field.results.scale_mode` | Farbskala | Feste Farbskala je Größe oder aus den Daten (2.–98. Perzentil). | Die feste Skala macht Karten über Zeiten, Simulationen und Standorte vergleichbar; die Legende nennt den Anteil der Zellen außerhalb. | |
| `szbeschreibung` | `field.scenario.description` | Beschreibung | Was die Variante ändert. | Wird mit dem Szenario gespeichert und exportiert. | |
| `szfokus` | `field.scenario.focus` | Lernziel | Was man an der Variante sehen soll (Lernziel). | Steht bei der Simulation in der Ergebnisansicht, z. B. „Schatten senkt die gefühlte Temperatur, die Lufttemperatur kaum“. | |
| `af_t_min` | `field.forcing.t_min_c` | Tmin | Tagesminimum der Lufttemperatur in °C. | Temperatur und Feuchte werden stündlich linear zwischen Minimum und Maximum interpoliert: vom Minimum steigend bis zur Uhrzeit des Maximums, danach fallend bis zum nächsten Minimum, über Mitternacht fortlaufend. Die beiden Uhrzeiten müssen verschieden sein. | Text neu gefasst 22.11.2026 (auch in `parameter.json`); Herkunft in `docs/palm/antrieb-wege.md`. |
| `af_h_t_min` | `field.forcing.t_min_time_h` | Uhrzeit Tmin | Uhrzeit (Ortszeit) des Temperaturminimums. | Typisch kurz vor Sonnenaufgang (Vorgabe 5 Uhr). | |
| `af_t_max` | `field.forcing.t_max_c` | Tmax | Tagesmaximum der Lufttemperatur in °C. | Zusammen mit dem Minimum der Tagesgang; darüber wächst eine Mischungsschicht (Paketmethode nach Holzworth 1964). | |
| `af_h_t_max` | `field.forcing.t_max_time_h` | Uhrzeit Tmax | Uhrzeit (Ortszeit) des Temperaturmaximums. | Typisch am Nachmittag (Vorgabe 16 Uhr). | |
| `af_rh_min` | `field.forcing.rh_min_pct` | rH min | Minimum der relativen Feuchte in %. | Fällt meist mit dem Temperaturmaximum zusammen. | |
| `af_h_rh_min` | `field.forcing.rh_min_time_h` | Uhrzeit rH min | Uhrzeit des Feuchteminimums. | Ortszeit, ganze Stunde. | |
| `af_rh_max` | `field.forcing.rh_max_pct` | rH max | Maximum der relativen Feuchte in %. | Fällt meist mit dem Temperaturminimum zusammen. | |
| `af_h_rh_max` | `field.forcing.rh_max_time_h` | Uhrzeit rH max | Uhrzeit des Feuchtemaximums. | Ortszeit, ganze Stunde. | |
| `af_wind_10m` | `field.forcing.wind_10m_ms` | Wind 10 m | Windgeschwindigkeit in 10 m Höhe in m/s; 0 = windstill. | Fester Wind für den ganzen Tag, logarithmisches Profil durch 10 m mit der Rauigkeit z0. Im Oberflächenmodus geht er in die UTCI ein; bei 0 ist die LES noch ungetestet. | |
| `af_richtung` | `field.forcing.wind_direction_deg` | Windrichtung | Herkunftsrichtung des Winds in Grad (180 = Süd, 90 = Ost). | Bestimmt auch, wo der Puffer luvseitig liegt. | |
| `af_z0` | `field.forcing.z0_m` | Rauigkeitslänge z0 | Rauigkeitslänge der Umgebung in m für das Windprofil (Vorgabe 0,1). | Bestimmt die Form des Windprofils, mit dem KlimaCheck den Antrieb für PALM-meteo baut: u(z) = u10 · ln(z/z0) / ln(10 m/z0) (`core/klimacheck_core/antrieb.py`, `_profile`). Größeres z0 heißt stärkere Scherung in Bodennähe bei gleichem 10-m-Wind. Die Flächen im Modell haben ihre eigene Rauigkeit aus Belag und Gebäuden; z0 hier beschreibt die Umgebung, aus der der Wind kommt. | |
| `af_wasser_t` | `field.forcing.water_temperature_c` | Wassertemperatur | Wassertemperatur der Wasserflächen in °C; leer = Standortwert. | Ohne Wert bricht der Fallbau ab, statt PALMs 9,85 °C zu nehmen. Bei gemessenem Antrieb gilt das Tagesmittel der Messreihe. | |
| `plan` | `field.plan.file` | Plan als Vorlage | Georeferenzierter Plan unter der Karte, nur zum Abzeichnen; nicht Teil des Modells. | Zeigt einen georeferenzierten Plan (GeoTIFF aus projekte/<p>/eingaben/planung/) unter Bäumen und Maßnahmen, umgerechnet auf das gedrehte Modellgitter des Standorts. Maßnahmen setzt man darauf mit den Werkzeugen; sie landen wie immer in der Szenario-JSON. Der Plan selbst geht nie in eine Simulation ein. Georeferenzieren in QGIS (Layer › Georeferenzierer, Passpunkte an Gebäudeecken oder Flurstücksgrenzen aus ALKIS, Ausgabe GeoTIFF mit Ziel-KBS des Standorts, z. B. EPSG:25832). Andere KBS rechnet der Server um. | |
| `plandeck` | `field.plan.opacity` | Deckkraft des Plans | Wie stark der Plan die Eingabekarte überdeckt (0,1 bis 1). | Bei 1 verdeckt der Plan Belag und Gebäude ganz, bei kleinen Werten scheint die Eingabekarte durch. Bäume, PALM-Bäume und das gerade gezeichnete Polygon liegen immer darüber. | |

## C. Rechte, Werkzeuge, Auswertungen (`profile.py`)

| Gruppe | Code 1.0 → 1.1 | Text heute | Schlüssel | OK? |
|---|---|---|---|---|
| Recht | `szenarien_bearbeiten` → `edit_scenarios` | Szenarien anlegen, gestalten und zurücknehmen | `permission.edit_scenarios` | |
| Recht | `szenarien_loeschen` → `delete_scenarios` | Szenarien löschen | `permission.delete_scenarios` | |
| Recht | `importieren` → `import` | Szenarien importieren | `permission.import` | |
| Recht | `exportieren` → `export` | Export und Herunterladen | `permission.export` | |
| Recht | `rechnen` → `run_simulations` | Simulationen vorbereiten und starten | `permission.run_simulations` | |
| Recht | `batch` → `manage_batches` | Batches anlegen, starten und löschen | `permission.manage_batches` | |
| Recht | `projekte_verwalten` → `manage_projects` | Projekte anlegen | `permission.manage_projects` | |
| Recht | `wetter_bearbeiten` → `edit_weather` | Wetterparameter bearbeiten und Profile speichern | `permission.edit_weather` | |
| Recht | `plaene_hochladen` → `upload_plans` | Pläne hochladen | `permission.upload_plans` | |
| Recht | `laeufe_loeschen` → `delete_runs` | Simulationen löschen | `permission.delete_runs` | |
| Recht | `diagnose` → `diagnostics` | Logs, Befehle und Randprofile ansehen | `permission.diagnostics` | |
| Werkzeug | `belag` → `pavement` | Beläge | `tool.pavement` | |
| Werkzeug | `vegetation_zellen` → `paint_vegetation` | Vegetation malen | `tool.paint_vegetation` | |
| Werkzeug | `baum` → `tree` | Baum | `tool.tree` | |
| Werkzeug | `baum_entfernen` → `remove_tree` | Baum entfernen | `tool.remove_tree` | |
| Werkzeug | `palm_baum` → `palm_tree` | PALM-Baum | `tool.palm_tree` | |
| Werkzeug | `palm_baum_entfernen` → `remove_palm_tree` | PALM-Baum entfernen | `tool.remove_palm_tree` | |
| Werkzeug | `fassadengruen` → `green_facade` | Fassade begrünen | `tool.green_facade` | |
| Werkzeug | `dachgruen` → `green_roof` | Dach begrünen | `tool.green_roof` | |
| Werkzeug | `gebaeude` → `new_building` | Neubau | `tool.new_building` | |
| Werkzeug | `abriss` → `demolition` | Abriss | `tool.demolition` | |
| Werkzeug | `gebaeude_aendern` → `modify_building` | Gebäude ändern | `tool.modify_building` | |
| Auswertung | `utci` → `utci` | UTCI | `evaluation.utci` | |
| Auswertung | `pt` → `pt` | PT (nicht PET) | `evaluation.pt` | |
| Auswertung | `mrt` → `mrt` | Tₘᵣₜ | `evaluation.mrt` | |
| Auswertung | `ofl` → `surface_temperature` | Oberflächentemperatur | `evaluation.surface_temperature` | |
| Auswertung | `luft` → `air_temperature` | Lufttemperatur | `evaluation.air_temperature` | |
| Auswertung | `wind` → `wind` | Wind | `evaluation.wind` | |
| Auswertung | `bilanz` → `energy_balance` | Energiebilanz | `evaluation.energy_balance` | |
| Auswertung | `tiefe` → `soil_temperature_profile` | Bodentemperatur nach Tiefe | `evaluation.soil_temperature_profile` | |
| Auswertung | `schatten` → `shade_sun_hours` | Schattenwurf und Sonnenstunden | `evaluation.shade_sun_hours` | |
| Auswertung | `weitere` → `other_palm_output` | Weitere PALM-Ausgaben | `evaluation.other_palm_output` | |

## D. Baumnamen (`baumnamen.json`, 87 Einträge)

Schlüssel `species.<Gattung>.name` (Gattung = `palm_csd_default_species`, lateinisch, Runde 1). Das Sprachmodul liefert
den landesüblichen Namen; die Anzeige ergänzt die Gattung aus dem Katalog: „Ahorn (Acer)“, „Maple (Acer)“
(entschieden 22.11.). `Default` ist der Standardbaum und bekommt keinen botanischen Zusatz.

**`Pterocaria` und `Pterocarya`:** zwei Zeilen in palm_csd `tree_defaults.csv` (Zeile 78, 79) mit **verschiedenen**
Parametern (Kronendurchmesser 10,0 gegen 11,5 m, Höhe 12,0 gegen 14,5 m, letzte Spalte 0,50 gegen 1,60). Nicht
zusammenführen; beide Kennungen bleiben (fremdes Format). Beide heißen heute „Flügelnuss“; durch die angehängte Gattung
sind sie in der Anzeige unterscheidbar. `Pterocaria` ist vermutlich ein Schreibfehler in palm_csd selbst (Hinweis an PALM möglich).

| Gattung | Deutsch heute | Schlüssel | OK? |
|---|---|---|---|
| *Default* | Standardbaum | `species.Default.name` | |
| *Abies* | Tanne | `species.Abies.name` | |
| *Acer* | Ahorn | `species.Acer.name` | |
| *Aesculus* | Rosskastanie | `species.Aesculus.name` | |
| *Ailanthus* | Götterbaum | `species.Ailanthus.name` | |
| *Alnus* | Erle | `species.Alnus.name` | |
| *Amelanchier* | Felsenbirne | `species.Amelanchier.name` | |
| *Betula* | Birke | `species.Betula.name` | |
| *Buxus* | Buchsbaum | `species.Buxus.name` | |
| *Calocedrus* | Weihrauchzeder | `species.Calocedrus.name` | |
| *Caragana* | Erbsenstrauch | `species.Caragana.name` | |
| *Carpinus* | Hainbuche | `species.Carpinus.name` | |
| *Carya* | Hickory | `species.Carya.name` | |
| *Castanea* | Esskastanie | `species.Castanea.name` | |
| *Catalpa* | Trompetenbaum | `species.Catalpa.name` | |
| *Cedrus* | Zeder | `species.Cedrus.name` | |
| *Celtis* | Zürgelbaum | `species.Celtis.name` | |
| *Cercidiphyllum* | Kuchenbaum | `species.Cercidiphyllum.name` | |
| *Cercis* | Judasbaum | `species.Cercis.name` | |
| *Chamaecyparis* | Scheinzypresse | `species.Chamaecyparis.name` | |
| *Cladrastis* | Gelbholz | `species.Cladrastis.name` | |
| *Cornus* | Hartriegel | `species.Cornus.name` | |
| *Corylus* | Hasel | `species.Corylus.name` | |
| *Cotinus* | Perückenstrauch | `species.Cotinus.name` | |
| *Crataegus* | Weißdorn | `species.Crataegus.name` | |
| *Cryptomeria* | Sicheltanne | `species.Cryptomeria.name` | |
| *Cupressocyparis* | Leyland-Zypresse | `species.Cupressocyparis.name` | |
| *Cupressus* | Zypresse | `species.Cupressus.name` | |
| *Cydonia* | Quitte | `species.Cydonia.name` | |
| *Davidia* | Taschentuchbaum | `species.Davidia.name` | |
| *Elaeagnus* | Ölweide | `species.Elaeagnus.name` | |
| *Euodia* | Stinkesche | `species.Euodia.name` | |
| *Euonymus* | Spindelstrauch | `species.Euonymus.name` | |
| *Fagus* | Buche | `species.Fagus.name` | |
| *Fraxinus* | Esche | `species.Fraxinus.name` | |
| *Ginkgo* | Ginkgo | `species.Ginkgo.name` | |
| *Gleditsia* | Gleditschie | `species.Gleditsia.name` | |
| *Gymnocladus* | Geweihbaum | `species.Gymnocladus.name` | |
| *Hippophae* | Sanddorn | `species.Hippophae.name` | |
| *Ilex* | Stechpalme | `species.Ilex.name` | |
| *Juglans* | Walnuss | `species.Juglans.name` | |
| *Juniperus* | Wacholder | `species.Juniperus.name` | |
| *Koelreuteria* | Blasenbaum | `species.Koelreuteria.name` | |
| *Laburnum* | Goldregen | `species.Laburnum.name` | |
| *Larix* | Lärche | `species.Larix.name` | |
| *Ligustrum* | Liguster | `species.Ligustrum.name` | |
| *Liquidambar* | Amberbaum | `species.Liquidambar.name` | |
| *Liriodendron* | Tulpenbaum | `species.Liriodendron.name` | |
| *Lonicera* | Heckenkirsche | `species.Lonicera.name` | |
| *Magnolia* | Magnolie | `species.Magnolia.name` | |
| *Malus* | Apfel | `species.Malus.name` | |
| *Metasequoia* | Urweltmammutbaum | `species.Metasequoia.name` | |
| *Morus* | Maulbeerbaum | `species.Morus.name` | |
| *Ostrya* | Hopfenbuche | `species.Ostrya.name` | |
| *Parrotia* | Eisenholzbaum | `species.Parrotia.name` | |
| *Paulownia* | Blauglockenbaum | `species.Paulownia.name` | |
| *Phellodendron* | Korkbaum | `species.Phellodendron.name` | |
| *Picea* | Fichte | `species.Picea.name` | |
| *Pinus* | Kiefer | `species.Pinus.name` | |
| *Platanus* | Platane | `species.Platanus.name` | |
| *Populus* | Pappel | `species.Populus.name` | |
| *Prunus* | Kirsche / Pflaume | `species.Prunus.name` | |
| *Pseudotsuga* | Douglasie | `species.Pseudotsuga.name` | |
| *Ptelea* | Kleeulme | `species.Ptelea.name` | |
| *Pterocaria* | Flügelnuss | `species.Pterocaria.name` | |
| *Pterocarya* | Flügelnuss | `species.Pterocarya.name` | |
| *Pyrus* | Birne | `species.Pyrus.name` | |
| *Quercus* | Eiche | `species.Quercus.name` | |
| *Rhamnus* | Kreuzdorn | `species.Rhamnus.name` | |
| *Rhus* | Sumach | `species.Rhus.name` | |
| *Robinia* | Robinie | `species.Robinia.name` | |
| *Salix* | Weide | `species.Salix.name` | |
| *Sambucus* | Holunder | `species.Sambucus.name` | |
| *Sasa* | Bambus | `species.Sasa.name` | |
| *Sequoiadendron* | Riesenmammutbaum | `species.Sequoiadendron.name` | |
| *Sophora* | Schnurbaum | `species.Sophora.name` | |
| *Sorbus* | Eberesche / Mehlbeere | `species.Sorbus.name` | |
| *Syringa* | Flieder | `species.Syringa.name` | |
| *Tamarix* | Tamariske | `species.Tamarix.name` | |
| *Taxodium* | Sumpfzypresse | `species.Taxodium.name` | |
| *Taxus* | Eibe | `species.Taxus.name` | |
| *Thuja* | Lebensbaum | `species.Thuja.name` | |
| *Tilia* | Linde | `species.Tilia.name` | |
| *Tsuga* | Hemlocktanne | `species.Tsuga.name` | |
| *Ulmus* | Ulme | `species.Ulmus.name` | |
| *Zelkova* | Zelkove | `species.Zelkova.name` | |
| *Zenobia* | Zenobie | `species.Zenobia.name` | |

## E. Materialbezeichnungen (`static/index.html`, `MNAME`)

Schlüssel = Wurzelkennung aus Runde 6: `material.<id>.label`.

| Katalogname 1.0 | Wurzelkennung | Text heute | Schlüssel | OK? |
|---|---|---|---|---|
| `granit_parktasche` | `own:surface:granite_parking_bay` | Granit-Parktasche | `material.own:surface:granite_parking_bay.label` | |
| `granit_fahrbahn` | `own:surface:granite_roadway` | Granit-Fahrbahn | `material.own:surface:granite_roadway.label` | |
| `pflaster_standard` | `own:surface:default_paving` | Pflaster (Standard) | `material.own:surface:default_paving.label` | |
| `kultisol_offen` | `own:surface:bare_cultivated_soil` | offener Boden (Kultisol) | `material.own:surface:bare_cultivated_soil.label` | |
| `rasen` | `own:surface:lawn` | Rasen | `material.own:surface:lawn.label` | |
| `asphalt` | `own:surface:asphalt` | Asphalt | `material.own:surface:asphalt.label` | |
| `beton` | `own:surface:concrete` | Beton | `material.own:surface:concrete.label` | |
| `pflaster` | `own:surface:paving` | Pflaster | `material.own:surface:paving.label` | |
| `sand` | `own:surface:sand` | Sand | `material.own:surface:sand.label` | |
| `kies` | `own:surface:gravel` | Kies | `material.own:surface:gravel.label` | |
| `beet` | `own:surface:planting_bed` | Beet | `material.own:surface:planting_bed.label` | |
| `gehoelz` | `own:surface:shrubs` | Gehölz | `material.own:surface:shrubs.label` | |
| `wasser` | `own:surface:water` | Wasser | `material.own:surface:water.label` | |
| `boden_offen` | `own:surface:bare_soil` | offener Boden | `material.own:surface:bare_soil.label` | |
| `tartan` | `own:surface:tartan` | Tartan | `material.own:surface:tartan.label` | |
| `kunstrasen` | `own:surface:artificial_turf` | Kunstrasen | `material.own:surface:artificial_turf.label` | |
| `tennenbelag` | `own:surface:clay_court` | Tenne | `material.own:surface:clay_court.label` | |

## F. Nicht ins Sprachmodul

- `hinweis` in `materialkatalog_v0_1.json`, `baumbibliothek.json`, `materialien_palm.json`: ausformulierte Notizen für
  Entwicklung und Nachweis, keine Oberflächentexte; Freitext mit Sprachkennung (Schicht 6).
- `quelle` je nach Typ: Literaturkennungen (`literatur.bib`), Doku-Anker, Dateien mit Zeilenangabe (z. B. „PALM 25.10.1:
  land_surface_model_mod.f90 … Z. 511“) und URLs sind **Referenzen** und bleiben unverändert, ohne Sprachkennung. Nur
  ausformulierte Erläuterungen darin bekommen eine Sprachkennung; wo beides gemischt ist, beim Umbau in `reference` und
  `note` trennen.
- `groessen.json` `hinweis`, `parameter.json` `hinweis`: Dateibeschreibungen, wandern in die Doku.
- Assistent-Bausteine, -Grafiken, -Aktionen (`ASSISTENT_*` in `profile.py`): Beschriftungen stehen in der Oberfläche
  (`fallformular.js`, `profile.js`); kommen mit Schicht 1.

## Fragen (entschieden 22.11.2026)

1. **Baumnamen:** landesüblicher Name je Sprache, Gattung aus dem Katalog angehängt („Ahorn (Acer)“, „Maple (Acer)“).
2. **Titel ohne Einheit:** ja; Einheit als CF-Code in `unit`, Anzeigezeichen daraus abgeleitet und bei Bedarf angehängt.
