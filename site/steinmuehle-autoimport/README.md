# KlimaCheck – Steinmühle Marburg · QGIS + automatischer Datenimport (Hessen-Adapter)

**Umgezogen am 14.11.2026:** Standortordner und Paket sind jetzt das Projekt `opendata_steinmuehle`
im Datenordner (`<KC_DATEN>/projekte/opendata_steinmuehle/eingaben`, [Ablage](../../docs/ablage.md)).
Statt `site/standort.sh site/steinmuehle-autoimport …` gilt `site/projekt.sh opendata_steinmuehle
laden | hof | modellkarte | basis`. Dieser Text beschreibt den Adapter und bleibt als Referenz; die
Befehle unten sind auf den Projektläufer umgestellt.

Standortordner (nur Daten und Konfiguration). Daten laden, in QGIS nachkartieren, als
Standortpaket exportieren, alles über `site/standort.sh` ([site/README.md](../README.md)).
Hessen-spezifisch ist nur der Landesadapter `site/gemeinsam/scripts/land_he.py` (`"land": "HE"`).

```bash
site/projekt.sh opendata_steinmuehle laden                                        # wie zuletzt gespeichert
site/projekt.sh opendata_steinmuehle laden --mitte 482911.9 5624335.3 --fenster 600  # Mitte EPSG:25832
site/projekt.sh opendata_steinmuehle laden --mitte-ll <Breite> <Länge>              # oder WGS84
site/projekt.sh opendata_steinmuehle basis                                                # Standortpaket
```

## Importgebiet und Hof

Zwei getrennte Gebiete:

- **Importgebiet:** Quadrat mit der Kantenlänge `--fenster` (Vorgabe 600 m) um die Mitte `--mitte`
  bzw. `--mitte-ll` (Koordinate, keine Adresse), erweitert, falls der Hof samt 50 m Puffer
  herausragt. Gebäude, OSM und ALKIS werden für dieses Gebiet geholt; es liefert auch die Umgebung,
  die PALM als Schattenwerfer mitrechnen kann (`--kontext`). Mitte und Fenster werden in
  `standort.json` gespeichert und als Punkt „Standortmitte“ im QGIS-Projekt gezeigt. Ändert sich
  das Gebiet, holt das Skript die Gebäude neu (die zwischengespeicherten WFS-Seiten tragen ihr
  Gebiet in `inputs/hessen_wfs/aoi.json`).
- **Hof:** das Rechengebiet (`hof_steinmuehle.geojson`, beim Export `--kern-ebene campus_edit`).

## Quellen und Abweichungen zu NRW

| Inhalt | Hessen (hier) | NRW (Helios) |
| --- | --- | --- |
| Gebäude LoD2 | INSPIRE-WFS `bu-core3d:Building` (HVBG), INSPIRE-GML; Ausgabe nur EPSG:7423/4326 mit Achsenfolge Breite, Länge; kein Paging; Dach/Wand nur geometrisch geschätzt | CityGML-Kachel mit `RoofSurface`/`WallSurface` |
| ALKIS Nutzung | WFS HE ALKIS Vereinfacht, `https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs`; Featuretyp aus GetCapabilities | `wfs_nw_alkis_vereinfacht`, `ave:Nutzung` |
| Bäume | nur OSM `natural=tree`; kein offenes Baumkataster Marburg gefunden | Kölner Baumkataster (historischer Spiegel) + OSM |
| Luftbild (QGIS) | WMS HE DOP, `https://www.gds-srv.hessen.de/cgi-bin/lika-services/ogc-free-images.ows`, Ebenen `he_dop_rgb`, `he_dop_cir` | WMS NW DOP |
| Lizenz Geobasis | ALKIS und DOP: Nutzung ohne Einschränkung oder Bedingung, kostenfrei (§ 24 HVGG); LoD2-WFS: dl-de/zero-2-0 (je aus den Capabilities, gelesen 13.11.2026) | dl-de/zero-2-0 |

Adressen, Lizenzen und Belege stehen im Quellenrezept
[site/gemeinsam/laender/he.json](../gemeinsam/laender/he.json); Prüfung mit `laender_pruefen.py`.

Der Hessen-WFS lieferte am 28.10.2026 bei Anfrage in EPSG:25832 nur Nullkoordinaten; deshalb
fragt `site/gemeinsam/scripts/hessen_wfs.py` (aus dem Pilotimport) in EPSG:7423, prüft die Koordinaten und lehnt
Nullgeometrien ab (`site/pilotimport-he-nrw/BEFUND_HESSEN_ORIGINALDATEI.md`, im git-Verlauf vor Commit `e38e93b`). Der Pilotlauf
v0.1.6 hat so 78 Gebäude gelesen. Rohseiten bleiben in `inputs/hessen_wfs/`.

**Geklärt am 13.11.2026** aus den Capabilities: Der Luftbild-WMS heißt `ogc-free-images.ows`;
die Ebenen `he_dop_rgb` und `he_dop_cir` des QGIS-Projekts gibt es (daneben `he_dop20_rgb`,
`he_dop20_cir`). Der WFS HE ALKIS Vereinfacht führt `ave:Nutzung`. Welcher Featuretyp beim Lauf
genommen wurde, steht weiter in `data/autoimport_status.json`.

## Hof

`hof_steinmuehle.geojson` ist **provisorisch**: 100 × 100 m (Rechengebiet, dazu 50 m Puffer) um die
vom Projektleiter bestimmte Mitte.
Bitte wie bei Helios die echte Hofgrenze in QGIS messen und die Datei ersetzen; danach Import wiederholen und
`hof_eintragen.py` ausführen:

```bash
site/projekt.sh opendata_steinmuehle hof
site/projekt.sh opendata_steinmuehle basis            # Export mit kern_ebene campus_edit, rand 100 (Rezept)
```

Das QGIS-Projekt ist eine Kopie des Helios-Projekts mit Hessen-Luftbild; beim ersten Öffnen
auf das Untersuchungsgebiet zoomen. Das Gelände (DGM) wird noch nicht übernommen; der Export
setzt wie bei Helios nur Höhen über Grund.
