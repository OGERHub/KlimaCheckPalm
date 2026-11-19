# Gemeinsame Materialdatenbank

Extraktion: 2026-11-17T21:42:07.393372+00:00; Ausgangscommit `5064e5278840ac182ae3109a39686f7039d8ec3a`.

Dieser Stand fuehrt vorhandene Definitionen in einem Datenmodell zusammen. Herkunft bleibt je Eigenschaft erhalten. Modelltypen sind Zuordnungen; eine gleiche Bezeichnung behauptet keine physikalische Gleichheit. Die produktiven Adapter und die GUI lesen weiterhin ihre bisherigen Dateien.

Die vollstaendige maschinenlesbare Fassung steht in [materialdatenbank.json](../core/klimacheck_core/materialdatenbank.json); Struktur: [Schema](../spec/materialdatenbank.schema.json).

## Umfang

| Komponente | Zusaetzliche Eintraege | Tatsaechlicher Umfang |
| --- | ---: | --- |
| PALM/palm_csd | 503 | Alle LSM-/RTM-Typentabellen, Belag- und Gebaeudeschichten, Dachsubstrate, Bodenhydraulik, Wurzeln, Baum- und Profilvorgaben; keine Modellrechnung |
| ENVI-met und Projektlisten | 724 | Alle vorhandenen sechs Legacy-EDB-Klassen, 3D-Pflanzenmetadaten, alle sieben aktuellen Listen samt Varianten/Korrekturen; Klassenuebersetzung mit bestehendem Adapter |
| KlimaCheck-Katalog und Vegetationsregeln | 18 | Alle Katalogoberflaechen mit vollstaendiger PALM-Aufloesung und ausdruecklichen Projektueberschreibungen; vorhandene Reduktionsregeln |
| Eingefrorene Legacy-Verwendung | 23 | Urspruengliche MATERIAL/SPECIAL-Tupel und reduzierte Stoffparameter; kein Eingriff in Legacy |
| SOLWEIG | 35 | UMEP- und UMEP-processing-Referenzparameter sowie experimenteller Port; Materialwerte, homogene Waende, empirische Temperaturkoeffizienten und Baumvorgaben; keine lokale Installation an den geprueften Standardpfaden, feste GitHub-Commits gelesen |

## Gemeinsame Eintraege

Eigenschaften stehen in SI-Einheiten, soweit ihre Bedeutung geklaert ist. Quellparameter bleiben daneben mit Originaleinheit erhalten. `vorherige_angaben` dokumentiert abweichende Ausgangswerte; Auswahl der aktuellen Projektlisten erfolgt durch den vorhandenen ENVI-met-Leser. `schichten` beschreibt den Ausgangsaufbau; `adapter_aufgeloest` dessen vorhandene PALM-Reduktion. JSON-null bedeutet fehlend/unaufgeloest, nicht den Zahlenwert 0. Nicht positive thermische Platzhalter bleiben im Originalparameter erhalten, werden aber nicht als verwendbarer Stoffwert ausgegeben.

| Kategorie | Zahl |
| --- | ---: |
| aufbau | 239 |
| begruenung | 10 |
| boden | 64 |
| initialisierung | 1 |
| material | 384 |
| modellparameter | 14 |
| oberflaeche | 80 |
| optik | 42 |
| pflanze_1d | 39 |
| pflanze_3d | 423 |
| wasser | 7 |

## Aktuelle Katalogoberflaechen

Dies sind aufgeloeste Katalogvorgaben, keine Werte einer bereits gebauten realen Domain. Paketmaterialien, Pflanzenkombinationen und Laufanpassungen koennen sie ersetzen.

| Name | Albedo | Emissivitaet | z0 [m] | Aufbau/Boden |
| --- | ---: | ---: | ---: | --- |
| asphalt | 0.08 | 0.95 | 0.05 | palm:belagaufbau:2; palm:soil_pars:2 |
| beet | 0.19 | 0.95 | 0.1 | palm:soil_pars:2 |
| beton | 0.35 | 0.9 | 0.05 | palm:belagaufbau:3; palm:soil_pars:2 |
| boden_offen | 0.08 | 0.94 | 0.005 | palm:soil_pars:2 |
| gehoelz | 0.25 | 0.97 | 0.25 | palm:soil_pars:2 |
| granit_fahrbahn | 0.22 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| granit_parktasche | 0.22 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| kies | 0.12 | 0.92 | 0.05 | palm:belagaufbau:9; palm:soil_pars:2 |
| kultisol_offen | 0.08 | 0.94 | 0.005 | palm:soil_pars:2 |
| kunstrasen | 0.08 | 0.95 | 0.05 | palm:belagaufbau:14; palm:soil_pars:2 |
| pflaster | 0.25 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| pflaster_standard | 0.25 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| rasen | 0.25 | 0.95 | 0.03 | palm:soil_pars:2 |
| sand | 0.43 | 0.94 | 0.005 | palm:soil_pars:1 |
| tartan | 0.31 | 0.91 | 0.05 | palm:belagaufbau:13; palm:soil_pars:2 |
| tennenbelag | 0.33 | 0.91 | 0.05 | palm:belagaufbau:15; palm:soil_pars:2 |
| wasser | 0.06 | 0.95 | 0.001 |  |

## Konsistenz der aktuellen Nutzung

Die folgenden Befunde beschreiben den historischen Quellen-/Nutzungsstand der ursprünglichen Extraktion. Spätere Korrekturen und ihr aktueller Prüfstatus stehen im [V2-Bericht](v2-bericht.md#offene-schritte-und-abnahmekriterien); alte Befunde werden hier nicht als neue Prüfung ausgegeben.

### N01: nachgewiesene_Inkonsistenz

Web-Materialabzug beschriftet Belagsschichten mit [0.01, 0.03, 0.07, 0.15, 0.3, 0.5, 1.25, 3.0] m; PALM verwendet [0.01, 0.03, 0.07, 0.13, 0.27, 0.53, 1.07, 2.93] m.

Beleg: [scripts/palm_materialwerte.py:25](../scripts/palm_materialwerte.py); `/home/creu/dev/_palm_src/palm_model_system-master/packages/palm/model/src/land_surface_model_mod.f90:213`; [web/klimacheck_web/static/index.html:1312](../web/klimacheck_web/static/index.html).

Konsequenz: Die Tiefenbeschriftung der Materialhilfe stimmt nicht mit dem Rechengitter ueberein. Die aktiven PALM-Eingabeschichtdicken werden hierdurch nicht geaendert; der neue Abzug verwendet die Originalwerte. Bestehende Anzeige nicht gepatcht.

### N02: nachgewiesene_Inkonsistenz

Der OpenData-Rasterizer hat eine eigene CODES-Tabelle ohne: tartan, kunstrasen, tennenbelag, granit_fahrbahn, granit_parktasche.

Beleg: [site/gemeinsam/scripts/modellkarte_aktualisieren.py:27](../site/gemeinsam/scripts/modellkarte_aktualisieren.py); [site/gemeinsam/scripts/modellkarte_aktualisieren.py:78](../site/gemeinsam/scripts/modellkarte_aktualisieren.py); [core/klimacheck_core/materialkatalog_v0_1.json:115](../core/klimacheck_core/materialkatalog_v0_1.json).

Konsequenz: Diese Namen sind im Katalog vorhanden, werden beim Nachkartieren ueber diesen Rasterizer aber als unbekannt gemeldet; der dokumentierte Standard bleibt dort bestehen. Die Web-Massnahmen verwenden den Katalog und sind ein anderer Weg. Keine Aussage ueber bereits gebaute konkrete Projekte.

### R01: dokumentierte_Modellreduktion

Legacy-Hof uebernimmt Materialnamen als PALM-Klassen, nicht die urspruenglichen thermischen Koeffizienten und Albedos.

Beleg: [validation/palm/legacy_standort.py:33](../validation/palm/legacy_standort.py); [legacy/klimacheck-v0.8/app/core.py:48](../legacy/klimacheck-v0.8/app/core.py).

Konsequenz: Die gleiche Hofgeometrie ist bisher kein Beleg fuer materialgleiche Legacy-/PALM-Rechnungen. Die Datenbank behaelt die Ausgangswerte und diese Zuordnung getrennt nachvollziehbar.

### R02: dokumentierte_Modellreduktion

Saeulenpflanzen nutzen im aktuellen PALM-Import abhaengig von KC_Klasse Pocock-LAI, konstante Hecken-LAD oder palm_csd-Profil. GREENING ersetzt ENVI-met-Substrat/Pflanze durch PALM-Gruendachvorgaben.

Beleg: [site/gemeinsam/scripts/envimet_parameter.py:566](../site/gemeinsam/scripts/envimet_parameter.py); [site/gemeinsam/scripts/envimet_parameter.py:633](../site/gemeinsam/scripts/envimet_parameter.py).

Konsequenz: Urspruengliche Blatt-/Wurzelprofile und Begruenungsstoffe sind fuer die gemeinsame Referenz erhalten; Modellgleichwertigkeit folgt aus dem bestehenden Import nicht.

### R03: dokumentierte_Modellreduktion

Bei flaechenhafter Pflanze bzw. Gehölz ersetzt der Standortadapter die Profil-Albedo durch die Vegetationsklasse; Albedo 0 wird bewusst als keine Vorgabe behandelt.

Beleg: [site/gemeinsam/scripts/envimet_standort.py:90](../site/gemeinsam/scripts/envimet_standort.py); [site/gemeinsam/scripts/envimet_standort.py:109](../site/gemeinsam/scripts/envimet_standort.py).

Konsequenz: Profilwerte allein beschreiben nicht die wirksame Zelloptik. Der spaetere Szenenresolver muss Profil/Pflanze gemeinsam auswerten und Nullwert-Semantik explizit erhalten.

Zahlenweiser Gegencheck: 42 hinterlegte Albedotypen und 18 Rauigkeitspaare stimmen mit den gelesenen PALM-Tabellen ueberein. Das ist ein Konsistenznachweis, keine Modellvalidierung.

## Noch offene Nachweise

- Keine Rechnung einer realen Domain und kein Vergleich mit Messungen ausgefuehrt. Bestehende Ergebnisdateien oder laufende Pipelines wurden nicht gelesen oder veraendert.
- Der Szenenresolver ist als Standortstufe 0.1 implementiert: Standort nach Massnahmen und verwendete Definitionen werden eingefroren. Ein vollstaendiger thermischer/meteorologischer Fallzustand und der reale Paket-/Resolver-Fallvergleich bleiben offen; aktueller Status in [V2-O01–O03/O08](v2-bericht.md#offene-schritte-und-abnahmekriterien).
- Beim ENVI-met-3D-Katalog sind skalare Geometrie-/Blatteigenschaften und Metadaten erhalten; die urspruenglichen Voxelmatrizen wurden nicht als neue Pflanzendarstellung uebernommen. PALM-Pflanzen bleiben parametrische Vorlagen mit sechs Formkennungen und versioniertem Generatorbezug.
- Unabhaengige Literaturpruefung aller urspruenglichen Datenbankangaben ist nicht Bestandteil dieser Extraktion. Die Literaturstatus der Projektlisten bleiben erhalten; nicht belegte Annahmen werden nicht aufgewertet.
- Keine automatische Gleichsetzung von Stoffen allein wegen gleicher Namen und keine Behauptung identischer Modellphysik. Effektive PALM-Schichtwerte und reduzierte Legacy-Speichertiefen bleiben entsprechend benannt.
- Wasser: PALM-Oberflaechenvorgaben und thermische Stoffkonstanten sind vorhanden, aber daraus wurde weder eine Wassertiefe noch ein unbelegtes 1D-Wassertemperaturprofil konstruiert.

## Wiederholen

Die Parameterlisten werden ueber den bestehenden Leser eingelesen; Reihenfolge und Korrekturbehandlung sind festgelegt. SOLWEIG wird nur mit `--hole-solweig` heruntergeladen, an den festgehaltenen Commits. Keine Installation und keine Ausfuehrung fremden Codes.

```bash
.venv/bin/python -B scripts/materialdatenbank_extrahieren.py \
  --palm /home/creu/dev/_palm_src/palm_model_system-master \
  --listen /datadisk/klimacheck_daten/gemeinsam/listen \
  --solweig-quellen /tmp/klimacheck-materialquellen --hole-solweig
```

Das Ausgangscommit bezeichnet den vorhandenen Repositorystand; der noch uncommittete Extraktor ist zusaetzlich mit seiner eigenen SHA-256 unter den Quellen erfasst.

## Auswahl und Nachweis

Die Herkunftsangaben belegen die Extraktion, nicht die empirische Guete der Werte. Literaturverweise aus Projektlisten sind uebernommen und nicht erneut anhand aller Volltexte geprueft. PALM-/SOLWEIG-Zahlen sind Modellvorgaben. Zahlen aus ENVI-met behalten den Datenbankstatus; ihre Weitergaberechte sind durch die Quelldatei nicht geklaert. Keine fremden Programmdateien wurden ins Repository kopiert.

## Adapterluecken der vollstaendigen Klassenprobe

Die Probe verwendet Anzahl 1 je Kennung und keine reale Domain. Damit wird keine Aussage ueber tatsaechlich betroffene Zellen oder Laeufe getroffen.

- PLANT/–: KC_Klasse fehlt (gras, halbnatuerlich, hecke_alt, hecke_neu, gehoelz) – betrifft PLANT/– (1 Zellen)
- PLANT3D/–: 2 Varianten in der Liste, aus der Kennung nicht eindeutig – betrifft PLANT3D/– (1 Bäume)

Zusaetzlich sind 5 Originalbloecke ohne Materialkennung unter `regeln.envimet_quellbloecke_ohne_kennung` erhalten. Sie sind keine referenzierbaren Materialdefinitionen und werden nicht still mit einer erfundenen ENVI-met-Kennung versehen.

## Verzeichnis aller Definitionen

| Kennung | Kategorie | Name | Eigenschaften | Ausgangsschichten |
| --- | --- | --- | ---: | ---: |
| `envimet:GREENING:–` | begruenung | LEGACY: green + mixed substrate | 5 | 3 |
| `envimet:GREENING:–` | begruenung | LEGACY: green + sandy loam substrate | 5 | 3 |
| `envimet:GREENING:–` | begruenung | LEGACY: green + mixed substrate | 5 | 3 |
| `envimet:GREENING:–` | begruenung | LEGACY: only green | 5 | 0 |
| `envimet:GREENING:–` | begruenung | LEGACY: green + sandy loam substrate | 5 | 3 |
| `envimet:GREENING:–` | begruenung | green + sandy substrate | 5 | 3 |
| `envimet:GREENING:–` | begruenung | green + sandy loam substrate | 5 | 3 |
| `envimet:GREENING:–` | begruenung | only green | 5 | 0 |
| `envimet:MATERIAL:000000` | material | Default Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Aluminium | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Brick: aerated | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Brick: reinforced | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: heavyweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: lightweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: hollow block | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: filled block | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: cast dense | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Copper | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: good insulation | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: no insulation | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: moderate insulation | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Heat protection glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Plexiglass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: foamed glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: clear float glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: glass brick surface | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Insulation | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Iron | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Masonry: heavyweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Air | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete, Photoactive | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Plaster | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: PVC | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Roofing: tile | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Roofing: terracotta | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Shading Plexiglass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Steel | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: lightweight and wet | 8 | 0 |
| `envimet:MATERIAL:010000` | material | LEGACY: Default Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Aluminium | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Brick: aerated | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Brick: reinforced | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: heavyweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: lightweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: hollow block | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: filled block | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: cast dense | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Copper | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: good insulation (Ferro-concrete, good insulation, plaster) | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: no insulation (brick, plaster) | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: moderate insulation (concrete, moderate insulation, plaster) | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Ferro-Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Heat protection glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Plexiglass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: foamed glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: clear float glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: glass brick surface | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Insulation | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Iron | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Masonry: heavyweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Air | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete, Photoactive | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Default Plaster | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: PVC | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Roofing: tile | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Roofing: terracotta | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Shading Plexiglass | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Steel | 8 | 0 |
| `envimet:MATERIAL:–` | material | LEGACY: Concrete: lightweight and wet | 8 | 0 |
| `envimet:MATERIAL:–` | material | Aluminium | 8 | 0 |
| `envimet:MATERIAL:–` | material | Brick: aerated | 8 | 0 |
| `envimet:MATERIAL:–` | material | Default Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | Brick: reinforced | 8 | 0 |
| `envimet:MATERIAL:–` | material | Bright Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | Default Brick: burned | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete: heavyweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete: lightweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete: hollow block | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete: filled block | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete: cast dense | 8 | 0 |
| `envimet:MATERIAL:–` | material | default concrete_eternit | 8 | 0 |
| `envimet:MATERIAL:–` | material | Default Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | Copper | 8 | 0 |
| `envimet:MATERIAL:–` | material | Dark Plaster | 8 | 0 |
| `envimet:MATERIAL:–` | material | Default Ferro-Concrete | 8 | 0 |
| `envimet:MATERIAL:–` | material | Heat protection glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | Plexiglass | 8 | 0 |
| `envimet:MATERIAL:–` | material | foamed glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | clear float glass | 8 | 0 |
| `envimet:MATERIAL:–` | material | glass brick surface | 8 | 0 |
| `envimet:MATERIAL:–` | material | Default Insulation | 8 | 0 |
| `envimet:MATERIAL:–` | material | Iron | 8 | 0 |
| `envimet:MATERIAL:–` | material | Masonry: heavyweight | 8 | 0 |
| `envimet:MATERIAL:–` | material | Air | 8 | 0 |
| `envimet:MATERIAL:–` | material | Default Plaster | 8 | 0 |
| `envimet:MATERIAL:–` | material | PVC | 8 | 0 |
| `envimet:MATERIAL:–` | material | Roofing: tile | 8 | 0 |
| `envimet:MATERIAL:–` | material | roofing_tile_dark | 8 | 0 |
| `envimet:MATERIAL:–` | material | Shading Plexiglass | 8 | 0 |
| `envimet:MATERIAL:–` | material | Steel | 8 | 0 |
| `envimet:MATERIAL:–` | material | roofing_tile_slate | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete: lightweight and wet | 8 | 0 |
| `envimet:MATERIAL:–` | material | Asphalt Bitumen_dark | 8 | 0 |
| `envimet:MATERIAL:–` | material | Naeherung: helles Stahlblech | 8 | 0 |
| `envimet:MATERIAL:–` | material | Naeherung: dunkel beschichtetes Stahlblech | 8 | 0 |
| `envimet:MATERIAL:–` | material | Naeherung: graue Flachdachbahn | 8 | 0 |
| `envimet:MATERIAL:–` | material | Naeherung: helle Flachdachbahn | 8 | 0 |
| `envimet:MATERIAL:–` | material | Naeherung: rohes Stahlblech | 8 | 0 |
| `envimet:MATERIAL:–` | material | Burned Brick to Glass ratio: 90 to 10 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete to Glass ratio: 90 to 10 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Insulation to Glass ratio: 90 to 10 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Plaster to Glass ratio: 90 to 10 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Roof Tile to Glass ratio: 90 to 10 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Burned Brick to Glass ratio: 70 to 30 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete to Glass ratio: 70 to 30 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Insulation to Glass ratio: 70 to 30 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Plaster to Glass ratio: 70 to 30 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Roof Tile to Glass ratio: 70 to 30 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Burned Brick to Glass ratio: 50 to 50 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Concrete to Glass ratio: 50 to 50 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Insulation to Glass ratio: 50 to 50 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Plaster to Glass ratio: 50 to 50 | 8 | 0 |
| `envimet:MATERIAL:–` | material | Roof Tile to Glass ratio: 50 to 50 | 8 | 0 |
| `envimet:MATERIAL:0PHOTO` | material | Photovoltaic | 8 | 0 |
| `envimet:PLANT3D:000003` | pflanze_3d | LEGACY: Robinia Pseudoacacia | 5 | 0 |
| `envimet:PLANT3D:000007` | pflanze_3d | LEGACY: Acer Platanoides | 5 | 0 |
| `envimet:PLANT3D:000040` | pflanze_3d | Pendunculate Oak (GALK) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Tilia Cordata | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Tilia Platyphyllos | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Gleditsia Triacanthos | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Acer Pseudoplatanus | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Acer Campestre | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Senegalia Greggii | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Albizia Julibrissin | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Acer Negundo | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Fagus Sylvatica | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Quercus Robur | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Carpinus Betulus | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Fraxinus Excelsior | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Ulmus × Hollandica | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Betula Pendula | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Platanus × Acerifolia | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Larix Decidua | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Pine | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Abies Alba | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Picea Abies | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Fraxinus | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Pine like Tree | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Ulmus Minor | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Jacaranda mimosifolia | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cercis Siliquastrum | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Koelreuteria paniculata | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Privet | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | DemoTree 10 Iterations | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Olea Europaea | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Populus Alba | 8 | 0 |
| `envimet:PLANT3D:–:variante:2` | pflanze_3d | Palm | 6 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Populus Nigra | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Pinus Pinea | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Tilia | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Palm Washingtonia | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Sophora Japonica | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Tamarix Gallica | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Citrus x Aurantium | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cypress | 5 | 0 |
| `envimet:PLANT3D:000140` | pflanze_3d | Wild Cherry Plena (GALK) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Tilia Alternative | 5 | 0 |
| `envimet:PLANT3D:010010` | pflanze_3d | Little Leaf Lime (young) | 8 | 0 |
| `envimet:PLANT3D:010020` | pflanze_3d | Field Maple (young) | 8 | 0 |
| `envimet:PLANT3D:010025` | pflanze_3d | Rowan (young) | 5 | 0 |
| `envimet:PLANT3D:010027` | pflanze_3d | Pine Tree (young) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Field Maple Elsrijk (young) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Field Maple Elegant (young) | 8 | 0 |
| `envimet:PLANT3D:010030` | pflanze_3d | Norway Maple (young) | 5 | 0 |
| `envimet:PLANT3D:010031` | pflanze_3d | Bluebell Tree (young) | 5 | 0 |
| `envimet:PLANT3D:010033` | pflanze_3d | Sycamore Maple (young) | 5 | 0 |
| `envimet:PLANT3D:010035` | pflanze_3d | Silver Maple (young) | 5 | 0 |
| `envimet:PLANT3D:010039` | pflanze_3d | Spaeth's Alder (young) | 5 | 0 |
| `envimet:PLANT3D:010040` | pflanze_3d | Pendunculate Oak (young) | 5 | 0 |
| `envimet:PLANT3D:010050` | pflanze_3d | Horse Chestnut (young) | 5 | 0 |
| `envimet:PLANT3D:010051` | pflanze_3d | Red-flowered Horse Chestnut (young) | 5 | 0 |
| `envimet:PLANT3D:010060` | pflanze_3d | London Plane Tree (young) | 5 | 0 |
| `envimet:PLANT3D:010070` | pflanze_3d | Hornbeam (young) | 8 | 0 |
| `envimet:PLANT3D:010080` | pflanze_3d | Common Ash (young) | 5 | 0 |
| `envimet:PLANT3D:010090` | pflanze_3d | Common Robinia (young) | 8 | 0 |
| `envimet:PLANT3D:010111` | pflanze_3d | Hanging Birch (young) | 5 | 0 |
| `envimet:PLANT3D:010130` | pflanze_3d | Swedish Whitebeam (young) | 5 | 0 |
| `envimet:PLANT3D:010140` | pflanze_3d | Wild Cherry Plena (young) | 8 | 0 |
| `envimet:PLANT3D:010150` | pflanze_3d | Ginkgo / Fan Leave Tree (young) | 5 | 0 |
| `envimet:PLANT3D:010160` | pflanze_3d | American Sweet Gum (young) | 5 | 0 |
| `envimet:PLANT3D:010190` | pflanze_3d | Tree Hazel (young) | 8 | 0 |
| `envimet:PLANT3D:010430` | pflanze_3d | Persian Walnut (young) | 8 | 0 |
| `envimet:PLANT3D:010440` | pflanze_3d | Common Beech (young) | 8 | 0 |
| `envimet:PLANT3D:010461` | pflanze_3d | Englisch Hawthorn Paul's Scarlett (young) | 5 | 0 |
| `envimet:PLANT3D:010641` | pflanze_3d | Indian Bean Tree (young) | 5 | 0 |
| `envimet:PLANT3D:010700` | pflanze_3d | Willow Tree (young) | 8 | 0 |
| `envimet:PLANT3D:010721` | pflanze_3d | Wild Fruit Tree (young) | 5 | 0 |
| `envimet:PLANT3D:010800` | pflanze_3d | Bird Cherry (young) | 5 | 0 |
| `envimet:PLANT3D:010900` | pflanze_3d | Thuja (young) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, small trunk, dense, large (25m) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, small trunk, dense, medium (15m) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, small trunk, dense, small (5m) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Conic, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Heart-shaped, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Cylindric, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Palm, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Palm, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Palm, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Palm, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Palm, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, medium trunk, dense, small (5m) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, small trunk, dense, medium (15m) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, small trunk, dense, small (5m) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | LEGACY: Spherical, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:020010` | pflanze_3d | Little Leaf Lime (middle) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Little Leaf Lime Rancho (middle) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Little Leaf Lime Greenspire (middle) | 5 | 0 |
| `envimet:PLANT3D:020020` | pflanze_3d | Field Maple (middle) | 8 | 0 |
| `envimet:PLANT3D:020025` | pflanze_3d | Rowan (middle) | 5 | 0 |
| `envimet:PLANT3D:020027` | pflanze_3d | Pine Tree (middle) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Field Maple Elsrijk (middle) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Field Maple Elegant (middle) | 5 | 0 |
| `envimet:PLANT3D:020030` | pflanze_3d | Norway Maple (middle) | 5 | 0 |
| `envimet:PLANT3D:020031` | pflanze_3d | Bluebell Tree (middle) | 5 | 0 |
| `envimet:PLANT3D:020032` | pflanze_3d | Sweet Chestnut/Maron (middle) | 8 | 0 |
| `envimet:PLANT3D:020033` | pflanze_3d | Sycamore Maple (middle) | 8 | 0 |
| `envimet:PLANT3D:020034` | pflanze_3d | Red Oak (middle) | 5 | 0 |
| `envimet:PLANT3D:020035` | pflanze_3d | Silver Maple (middle) | 5 | 0 |
| `envimet:PLANT3D:020037` | pflanze_3d | Tree of Heaven (middle) | 5 | 0 |
| `envimet:PLANT3D:020039` | pflanze_3d | Spaeth's Alder (middle) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Norway Maple Cleveland (middle) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Norway Maple Globosum (middle) | 8 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Norway Maple Olmsted (middle) | 5 | 0 |
| `envimet:PLANT3D:020040` | pflanze_3d | Pendunculate Oak (middle) | 5 | 0 |
| `envimet:PLANT3D:020041` | pflanze_3d | Hungarian Oak (middle) II | 5 | 0 |
| `envimet:PLANT3D:020050` | pflanze_3d | Horse Chestnut (middle) | 5 | 0 |
| `envimet:PLANT3D:020051` | pflanze_3d | Red-flowered Horse Chestnut (middle) | 5 | 0 |
| `envimet:PLANT3D:020060` | pflanze_3d | London Plane Tree (middle) | 5 | 0 |
| `envimet:PLANT3D:020070` | pflanze_3d | Hornbeam (middle) | 5 | 0 |
| `envimet:PLANT3D:020080` | pflanze_3d | Common Ash (middle) | 5 | 0 |
| `envimet:PLANT3D:020090` | pflanze_3d | Common Robinia (middle) | 8 | 0 |
| `envimet:PLANT3D:020100` | pflanze_3d | Apple Tree (middle) | 8 | 0 |
| `envimet:PLANT3D:020111` | pflanze_3d | Hanging Birch (middle) | 5 | 0 |
| `envimet:PLANT3D:020121` | pflanze_3d | Dutch Elm (middle) | 5 | 0 |
| `envimet:PLANT3D:020130` | pflanze_3d | Swedisch Whitebeam (middle) | 5 | 0 |
| `envimet:PLANT3D:020140` | pflanze_3d | Wild Cherry Plena (middle) | 8 | 0 |
| `envimet:PLANT3D:020150` | pflanze_3d | Ginkgo / Fan Leave Tree (middle) | 8 | 0 |
| `envimet:PLANT3D:020160` | pflanze_3d | American Sweet Gum (middle) | 5 | 0 |
| `envimet:PLANT3D:020170` | pflanze_3d | American Gelditschie / Leather Sleeve Tree (middle) | 8 | 0 |
| `envimet:PLANT3D:020180` | pflanze_3d | Flower-/ Manna-Ash (middle) | 5 | 0 |
| `envimet:PLANT3D:020190` | pflanze_3d | Tree Hazel (middle) | 5 | 0 |
| `envimet:PLANT3D:020200` | pflanze_3d | Quaking Aspen (middle) II | 5 | 0 |
| `envimet:PLANT3D:020210` | pflanze_3d | Silver Lime (middle) | 5 | 0 |
| `envimet:PLANT3D:020440` | pflanze_3d | Oak (middle) | 5 | 0 |
| `envimet:PLANT3D:020592` | pflanze_3d | Japanese Pagoda Tree (middle) | 5 | 0 |
| `envimet:PLANT3D:020600` | pflanze_3d | White Willow (middle) | 8 | 0 |
| `envimet:PLANT3D:020652` | pflanze_3d | Tulip Tree (middle) | 8 | 0 |
| `envimet:PLANT3D:020702` | pflanze_3d | Willow Tree (middle) | 5 | 0 |
| `envimet:PLANT3D:020810` | pflanze_3d | Bird Cherry Schloss Tiefurt (middle) | 5 | 0 |
| `envimet:PLANT3D:021041` | pflanze_3d | Hungarian Oak (middle) | 5 | 0 |
| `envimet:PLANT3D:021200` | pflanze_3d | Quaking Aspen (middle) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Conic, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Heart-shaped, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Populus alba (Silberpappel) | 2 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Cylindric, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, large trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, large trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, large trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, large trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, large trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, large trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, medium trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, medium trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, medium trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, medium trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, medium trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, medium trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, small trunk, dense, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, small trunk, dense, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, small trunk, dense, small (5m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, small trunk, sparse, large (25m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, small trunk, sparse, medium (15m) | 5 | 0 |
| `envimet:PLANT3D:–` | pflanze_3d | Spherical, small trunk, sparse, small (5m) | 5 | 0 |
| `envimet:PLANT3D:030010` | pflanze_3d | Little Leaf Lime (old) | 8 | 0 |
| `envimet:PLANT3D:030020` | pflanze_3d | Field Maple (old) | 8 | 0 |
| `envimet:PLANT3D:030030` | pflanze_3d | Norway Maple (old) | 5 | 0 |
| `envimet:PLANT3D:030032` | pflanze_3d | Sweet Chestnut/Maron (old) | 5 | 0 |
| `envimet:PLANT3D:030033` | pflanze_3d | Sycamore Maple (old) | 5 | 0 |
| `envimet:PLANT3D:030034` | pflanze_3d | Red Oak (old) | 5 | 0 |
| `envimet:PLANT3D:030035` | pflanze_3d | Silver Maple (old) | 5 | 0 |
| `envimet:PLANT3D:030037` | pflanze_3d | Tree of Heaven (old) | 5 | 0 |
| `envimet:PLANT3D:030039` | pflanze_3d | Spaeth's Alder (old) | 5 | 0 |
| `envimet:PLANT3D:030040` | pflanze_3d | Pendunculate Oak (old) | 8 | 0 |
| `envimet:PLANT3D:030051` | pflanze_3d | Red-flowered Horse Chestnut (old) | 5 | 0 |
| `envimet:PLANT3D:030052` | pflanze_3d | Horse Chestnut (old) | 5 | 0 |
| `envimet:PLANT3D:030060` | pflanze_3d | London Plane Tree (old) | 5 | 0 |
| `envimet:PLANT3D:030070` | pflanze_3d | Hornbeam (old) | 5 | 0 |
| `envimet:PLANT3D:030080` | pflanze_3d | Common Ash (old) | 5 | 0 |
| `envimet:PLANT3D:030090` | pflanze_3d | Common Robinia (old) | 5 | 0 |
| `envimet:PLANT3D:030111` | pflanze_3d | Hanging Birch (old) | 5 | 0 |
| `envimet:PLANT3D:030120` | pflanze_3d | Dutch Elm (old) | 5 | 0 |
| `envimet:PLANT3D:030140` | pflanze_3d | Wild Cherry Plena (old) | 5 | 0 |
| `envimet:PLANT3D:030150` | pflanze_3d | Ginkgo / Fan Leave Tree (old) | 5 | 0 |
| `envimet:PLANT3D:030170` | pflanze_3d | American Gleditschie / Leather Sleeve Tree (old) | 5 | 0 |
| `envimet:PLANT3D:030440` | pflanze_3d | Oak (old) | 5 | 0 |
| `envimet:PLANT3D:030450` | pflanze_3d | Beech (old) | 8 | 0 |
| `envimet:PLANT3D:030600` | pflanze_3d | White Willow (old) | 5 | 0 |
| `envimet:PLANT3D:040030` | pflanze_3d | Norway Maple (very old) | 5 | 0 |
| `envimet:PLANT3D:040112` | pflanze_3d | Hanging Birch 2 (very old) | 5 | 0 |
| `envimet:PLANT3D:042010` | pflanze_3d | Little Leaf Lime (very old) II | 5 | 0 |
| `envimet:PLANT3D:ED00NN` | pflanze_3d | Example Tree | 5 | 0 |
| `envimet:PLANT:000000` | pflanze_1d | LEGACY: Grass 50 cm aver. dense | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 20 m medium dense.,distinct crown layer | 11 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Grass 50 cm aver. dense | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Hedge dense, 2m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: luzerne 18cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 15 m medium dense, distinct crown layer | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 20 m very dense, free stem crown layer | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 15 m very dense, distinct crown layer | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 20 m very dense, distinct crown layer | 11 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: soja 90. soja 63cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 10 m medium dense, leafless base | 11 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Tree 10 m very dense, leafless base | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Grass 50 cm aver. dense | 10 | 0 |
| `envimet:PLANT:010000` | pflanze_1d | LEGACY: Funkia (Hosta) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Fern (Nephrolepis) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Funkia (Hosta) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Hedge dense, 2m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Hedge dense, 4m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Ivy (Hedera helix) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Luzerne 18cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Soja 63cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Grass 25 cm aver. dense | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | LEGACY: Grass 50 cm aver. dense | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Fern (Nephrolepis) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Funkia (Hosta) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Hedge dense, 1m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Hedge dense, 2m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Hedge dense, 4m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Ivy (Hedera helix) | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Luzerne 18cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Soja 63cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Naeherung: hohe Stauden / Graeser | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Naeherung: niedrige Stauden / Graeser | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Grass 25 cm aver. dense | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Grass 50 cm aver. dense | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Naeherung: lockeres Gras 25 cm | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Hedge light, 1m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Hedge light, 2m | 10 | 0 |
| `envimet:PLANT:–` | pflanze_1d | Hedge light, 4m | 10 | 0 |
| `envimet:PROFILE:000000` | aufbau | Default Sandy Loam | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Asphalt road with red coating | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Basalt Brick Road | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Granit shining | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Dark Granit Pavement | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Granit Pavement (single stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Brick road (yellow stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Brick road (red stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Loamy Soil | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Unsealed Soil (Loamy Soil) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: PhotocatTest | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Concrete Pavement Dark | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Concrete Pavement Gray | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Concrete Pavement Light | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Pavement (Concrete), used/ dirty | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Sandy Soil | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Asphalt Road | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Terre battue (Smashed brick) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Wet Concrete TEST | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Wood Planks | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Deep Water | 3 | 19 |
| `envimet:PROFILE:010000` | aufbau | LEGACY: Default Unsealed Soil (Sandy Loam) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Asphalt road with red coating | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Basalt Brick Road | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Darker Wood Planks | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Granit shining | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Dark Granit Pavement | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Granit Pavement (single stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Brick road (yellow stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Brick road (red stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Loamy Soil | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: PhotocatTest | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Concrete Pavement Dark | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Concrete Pavement Gray | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Concrete Pavement Light | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Pavement (Concrete), used/ dirty | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Sandy Soil | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Default Unsealed Soil (Sandy Loam) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Asphalt Road | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Terre battue (Smashed brick) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Wet Concrete TEST | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Wood Planks | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | LEGACY: Deep Water | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Asphalt road with red coating | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Basalt Brick Road | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Darker Wood Planks | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Granit shining | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Dark Granit Pavement | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Granit Pavement (single stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Brick road (yellow stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Brick road (red stones) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Naeherung: heller loser Schotter/Kies | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Loamy Soil | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Concrete Pavement Dark | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Naeherung: durchlaessiges Parkplatzpflaster | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Concrete Pavement Gray | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Concrete Pavement Light | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Pavement (Concrete), used/ dirty | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Sandy Soil | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Default Unsealed Soil (Sandy Loam) | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Asphalt Road | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | natural_stone_sealed_red | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | water_bound_surface_urban_squares | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | dark_basalt_gravel_urban_squares | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | concrete_pavement_gray_with_gravel | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Wood Planks | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Deep Water | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Gravel | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Kunstrasen | 3 | 19 |
| `envimet:PROFILE:–` | aufbau | Tartarn | 3 | 19 |
| `envimet:PROFILE:CELLAR` | aufbau | Default soil profile underneath a building | 3 | 19 |
| `envimet:SOIL:–` | boden | LEGACY: Asphalt (with Basalt) | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Asphalt (with Gravel) | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Basalt | 6 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Brick | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Smashed brick | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Mineral concrete wet | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Granite | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Loam | 10 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Loamy Sand | 10 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Clay Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Mineral Concrete | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Sand | 10 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Sandy Loam | 10 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Silt Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Sandy Clay | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Styrofoam | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Peat | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Silty Clay Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Clay | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Sandy Clay Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Wood Planks | 6 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Water | 5 | 0 |
| `envimet:SOIL:–` | boden | LEGACY: Cement Concrete | 6 | 0 |
| `envimet:SOIL:–` | boden | Asphalt (with Basalt) | 6 | 0 |
| `envimet:SOIL:–` | boden | Asphalt (with Gravel) | 5 | 0 |
| `envimet:SOIL:–` | boden | Basalt | 6 | 0 |
| `envimet:SOIL:–` | boden | Brick | 6 | 0 |
| `envimet:SOIL:–` | boden | Smashed brick | 5 | 0 |
| `envimet:SOIL:–` | boden | Mineral concrete wet | 5 | 0 |
| `envimet:SOIL:–` | boden | Granite | 6 | 0 |
| `envimet:SOIL:–` | boden | Naeherung: durchlaessiger Kies/Schotter | 10 | 0 |
| `envimet:SOIL:–` | boden | Loam | 10 | 0 |
| `envimet:SOIL:–` | boden | Loamy Sand | 10 | 0 |
| `envimet:SOIL:–` | boden | Clay Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | Mineral Concrete | 6 | 0 |
| `envimet:SOIL:–` | boden | Sand | 10 | 0 |
| `envimet:SOIL:–` | boden | Sandy Loam | 10 | 0 |
| `envimet:SOIL:–` | boden | Silt Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | Sandy Clay | 5 | 0 |
| `envimet:SOIL:–` | boden | Styrofoam | 6 | 0 |
| `envimet:SOIL:–` | boden | Peat | 5 | 0 |
| `envimet:SOIL:–` | boden | Silty Clay Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | Clay | 5 | 0 |
| `envimet:SOIL:–` | boden | Sandy Clay Loam | 5 | 0 |
| `envimet:SOIL:–` | boden | Naeherung: ungebundene mineralische Tragschicht | 10 | 0 |
| `envimet:SOIL:–` | boden | Wood Planks | 6 | 0 |
| `envimet:SOIL:–` | boden | Water | 6 | 0 |
| `envimet:SOIL:–` | boden | Cement Concrete | 6 | 0 |
| `envimet:SOIL:–` | boden | Elastikschicht Gummigranulat | 2 | 0 |
| `envimet:SOIL:–` | boden | Kunstrasen Fasern+Verfuellung | 2 | 0 |
| `envimet:SOIL:–` | boden | Tartan PU/EPDM | 2 | 0 |
| `envimet:WALL:000000` | aufbau | Default Wall - moderate insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Aluminium (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Brick wall (aerated) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Brick wall (burned) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Brick wall (reinforced) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete Wall (heavy) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete wall (light weight) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete wall (hollow block) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete wall (Filled block) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete Wall (cast dense) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete slab (hollow block, def | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Copper (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Passive wall - good insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Wall - no insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Wall - moderate insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Heat Protection Glass (one layer | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Plexiglass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Foamed Glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Clear Float glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Glass Bricks (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Heat protection glass (one air l | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Iron (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Default Wall - moderate insulati | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete Wall, Photoactive | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Roofing: Tile | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Roofing: Terracotta | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Shading Plexiglass | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Steel (one layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: PVC Sun Sail | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: WetRoof | 1 | 3 |
| `envimet:WALL:010000` | aufbau | LEGACY: Default Wall - moderate insulati | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Aluminium (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Brick wall (aerated) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Brick wall (burned) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Brick wall (reinforced) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete Wall (heavy) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete wall (light weight) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete wall (hollow block) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete wall (Filled block) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete Wall (cast dense) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Copper (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Passive wall - good insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Wall - no insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Wall - moderate insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Heat Protection Glass (one layer | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Plexiglass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Foamed Glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Clear Float glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Glass Bricks (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Heat protection glass (one air l | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Iron (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Default Wall - moderate insulati | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Concrete Wall, Photoactive | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Roofing: Tile | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Roofing: Terracotta | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Shading Plexiglass | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: Steel (one layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: PVC Sun Sail | 1 | 3 |
| `envimet:WALL:–` | aufbau | LEGACY: WetRoof | 1 | 3 |
| `envimet:WALL:–` | aufbau | Aluminium (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Brick wall (aerated) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Brick wall (burned) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Brick wall (reinforced) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Concrete Wall (heavy) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Concrete wall (light weight) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Concrete wall (hollow block) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Concrete wall (Filled block) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Concrete Wall (cast dense) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Copper (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Heat Protection Glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Plexiglass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Foamed Glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Clear Float glass (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Glass Bricks (one layered) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Heat protection glass (one air layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Iron (single layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | Default Wall - moderate insulation | 1 | 3 |
| `envimet:WALL:–` | aufbau | Photovoltaic Concrete Insulation Wall | 1 | 3 |
| `envimet:WALL:–` | aufbau | Roofing: Tile | 1 | 3 |
| `envimet:WALL:–` | aufbau | Shading Plexiglass | 1 | 3 |
| `envimet:WALL:–` | aufbau | Steel (one layer) | 1 | 3 |
| `envimet:WALL:–` | aufbau | PVC Sun Sail | 1 | 3 |
| `envimet:WALL:–` | aufbau | WetRoof | 1 | 3 |
| `envimet:WALL:–` | aufbau | insulated_roof_asphalt_bitumen_dark | 1 | 3 |
| `envimet:WALL:–` | aufbau | insulated_roof_pvc | 1 | 3 |
| `envimet:WALL:–` | aufbau | insulated_metal_roof_bright_steel | 1 | 3 |
| `envimet:WALL:–` | aufbau | insulated_roof_fibre_cement_eternit | 1 | 3 |
| `envimet:WALL:–` | aufbau | Naeherung: dunkles isoliertes Stahlblechdach | 1 | 3 |
| `envimet:WALL:–` | aufbau | Naeherung: isoliertes graues Flachdach | 1 | 3 |
| `envimet:WALL:–` | aufbau | Naeherung: isoliertes weisses Flachdach | 1 | 3 |
| `envimet:WALL:–` | aufbau | insulated_metal_roof_raw_steel | 1 | 3 |
| `envimet:WALL:–` | aufbau | roofing_tile_dark_5cm | 1 | 3 |
| `envimet:WALL:–` | aufbau | roofing_tile_slate_3cm | 1 | 3 |
| `envimet:WALL:–` | aufbau | roofing_tile_terracotta_5cm | 1 | 3 |
| `envimet:WALL:–` | aufbau | Backstein 20 % Fenster | 1 | 3 |
| `envimet:WALL:–` | aufbau | Schule/Buero Flachdach | 1 | 3 |
| `envimet:WALL:–` | aufbau | Schule/Buero Aussenwand WDVS | 1 | 3 |
| `klimacheck:laufvorgaben` | initialisierung | KlimaCheck Fallbau: Boden- und Kronenvorgaben | 0 | 0 |
| `klimacheck:oberflaeche:asphalt` | oberflaeche | asphalt | 5 | 0 |
| `klimacheck:oberflaeche:beet` | oberflaeche | beet | 15 | 0 |
| `klimacheck:oberflaeche:beton` | oberflaeche | beton | 5 | 0 |
| `klimacheck:oberflaeche:boden_offen` | oberflaeche | boden_offen | 15 | 0 |
| `klimacheck:oberflaeche:gehoelz` | oberflaeche | gehoelz | 15 | 0 |
| `klimacheck:oberflaeche:granit_fahrbahn` | oberflaeche | granit_fahrbahn | 5 | 0 |
| `klimacheck:oberflaeche:granit_parktasche` | oberflaeche | granit_parktasche | 5 | 0 |
| `klimacheck:oberflaeche:kies` | oberflaeche | kies | 5 | 0 |
| `klimacheck:oberflaeche:kultisol_offen` | oberflaeche | kultisol_offen | 15 | 0 |
| `klimacheck:oberflaeche:kunstrasen` | oberflaeche | kunstrasen | 5 | 0 |
| `klimacheck:oberflaeche:pflaster` | oberflaeche | pflaster | 5 | 0 |
| `klimacheck:oberflaeche:pflaster_standard` | oberflaeche | pflaster_standard | 5 | 0 |
| `klimacheck:oberflaeche:rasen` | oberflaeche | rasen | 15 | 0 |
| `klimacheck:oberflaeche:sand` | oberflaeche | sand | 15 | 0 |
| `klimacheck:oberflaeche:tartan` | oberflaeche | tartan | 5 | 0 |
| `klimacheck:oberflaeche:tennenbelag` | oberflaeche | tennenbelag | 5 | 0 |
| `klimacheck:oberflaeche:wasser` | oberflaeche | wasser | 8 | 0 |
| `legacy:oberflaeche:Asphalt` | oberflaeche | Asphalt | 7 | 0 |
| `legacy:oberflaeche:Offenpflaster` | oberflaeche | Offenpflaster | 7 | 0 |
| `legacy:oberflaeche:Pflaster` | oberflaeche | Pflaster | 7 | 0 |
| `legacy:oberflaeche:Rasen` | oberflaeche | Rasen | 7 | 0 |
| `legacy:oberflaeche:Sand` | oberflaeche | Sand | 7 | 0 |
| `legacy:oberflaeche:Sportbelag` | oberflaeche | Sportbelag | 7 | 0 |
| `legacy:oberflaeche:green-roof` | oberflaeche | green-roof | 7 | 0 |
| `legacy:oberflaeche:hedge` | oberflaeche | hedge | 7 | 0 |
| `legacy:oberflaeche:none` | oberflaeche | none | 7 | 0 |
| `legacy:oberflaeche:normal-roof` | oberflaeche | normal-roof | 7 | 0 |
| `legacy:oberflaeche:tree` | oberflaeche | tree | 7 | 0 |
| `legacy:reduziert:Beton` | material | Beton (reduziert) | 8 | 0 |
| `legacy:reduziert:Glas` | material | Glas (reduziert) | 8 | 0 |
| `legacy:reduziert:Lehm` | material | Lehm (reduziert) | 8 | 0 |
| `legacy:reduziert:Ziegel` | material | Ziegel (reduziert) | 8 | 0 |
| `legacy:reduzierter_aufbau:beton:0` | aufbau | Beton · ungedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:beton:1` | aufbau | Beton · gedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:glas:0` | aufbau | Glas · ungedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:glas:1` | aufbau | Glas · gedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:lehm:0` | aufbau | Lehm · ungedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:lehm:1` | aufbau | Lehm · gedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:ziegel:0` | aufbau | Ziegel · ungedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:ziegel:1` | aufbau | Ziegel · gedämmt | 10 | 1 |
| `palm:albedo_pars:1` | optik | PALM albedo_pars, Typ 1 | 4 | 0 |
| `palm:albedo_pars:10` | optik | PALM albedo_pars, Typ 10 | 4 | 0 |
| `palm:albedo_pars:11` | optik | PALM albedo_pars, Typ 11 | 4 | 0 |
| `palm:albedo_pars:12` | optik | PALM albedo_pars, Typ 12 | 4 | 0 |
| `palm:albedo_pars:13` | optik | PALM albedo_pars, Typ 13 | 4 | 0 |
| `palm:albedo_pars:14` | optik | PALM albedo_pars, Typ 14 | 4 | 0 |
| `palm:albedo_pars:15` | optik | PALM albedo_pars, Typ 15 | 4 | 0 |
| `palm:albedo_pars:16` | optik | PALM albedo_pars, Typ 16 | 4 | 0 |
| `palm:albedo_pars:17` | optik | PALM albedo_pars, Typ 17 | 4 | 0 |
| `palm:albedo_pars:18` | optik | PALM albedo_pars, Typ 18 | 4 | 0 |
| `palm:albedo_pars:19` | optik | PALM albedo_pars, Typ 19 | 4 | 0 |
| `palm:albedo_pars:2` | optik | PALM albedo_pars, Typ 2 | 4 | 0 |
| `palm:albedo_pars:20` | optik | PALM albedo_pars, Typ 20 | 4 | 0 |
| `palm:albedo_pars:21` | optik | PALM albedo_pars, Typ 21 | 4 | 0 |
| `palm:albedo_pars:22` | optik | PALM albedo_pars, Typ 22 | 4 | 0 |
| `palm:albedo_pars:23` | optik | PALM albedo_pars, Typ 23 | 4 | 0 |
| `palm:albedo_pars:24` | optik | PALM albedo_pars, Typ 24 | 4 | 0 |
| `palm:albedo_pars:25` | optik | PALM albedo_pars, Typ 25 | 4 | 0 |
| `palm:albedo_pars:26` | optik | PALM albedo_pars, Typ 26 | 4 | 0 |
| `palm:albedo_pars:27` | optik | PALM albedo_pars, Typ 27 | 4 | 0 |
| `palm:albedo_pars:28` | optik | PALM albedo_pars, Typ 28 | 4 | 0 |
| `palm:albedo_pars:29` | optik | PALM albedo_pars, Typ 29 | 4 | 0 |
| `palm:albedo_pars:3` | optik | PALM albedo_pars, Typ 3 | 4 | 0 |
| `palm:albedo_pars:30` | optik | PALM albedo_pars, Typ 30 | 4 | 0 |
| `palm:albedo_pars:31` | optik | PALM albedo_pars, Typ 31 | 4 | 0 |
| `palm:albedo_pars:32` | optik | PALM albedo_pars, Typ 32 | 4 | 0 |
| `palm:albedo_pars:33` | optik | PALM albedo_pars, Typ 33 | 4 | 0 |
| `palm:albedo_pars:34` | optik | PALM albedo_pars, Typ 34 | 4 | 0 |
| `palm:albedo_pars:35` | optik | PALM albedo_pars, Typ 35 | 4 | 0 |
| `palm:albedo_pars:36` | optik | PALM albedo_pars, Typ 36 | 4 | 0 |
| `palm:albedo_pars:37` | optik | PALM albedo_pars, Typ 37 | 4 | 0 |
| `palm:albedo_pars:38` | optik | PALM albedo_pars, Typ 38 | 4 | 0 |
| `palm:albedo_pars:39` | optik | PALM albedo_pars, Typ 39 | 4 | 0 |
| `palm:albedo_pars:4` | optik | PALM albedo_pars, Typ 4 | 4 | 0 |
| `palm:albedo_pars:40` | optik | PALM albedo_pars, Typ 40 | 4 | 0 |
| `palm:albedo_pars:41` | optik | PALM albedo_pars, Typ 41 | 4 | 0 |
| `palm:albedo_pars:42` | optik | PALM albedo_pars, Typ 42 | 4 | 0 |
| `palm:albedo_pars:5` | optik | PALM albedo_pars, Typ 5 | 4 | 0 |
| `palm:albedo_pars:6` | optik | PALM albedo_pars, Typ 6 | 4 | 0 |
| `palm:albedo_pars:7` | optik | PALM albedo_pars, Typ 7 | 4 | 0 |
| `palm:albedo_pars:8` | optik | PALM albedo_pars, Typ 8 | 4 | 0 |
| `palm:albedo_pars:9` | optik | PALM albedo_pars, Typ 9 | 4 | 0 |
| `palm:belagaufbau:1` | aufbau | PALM Belagaufbau Typ 1 | 0 | 8 |
| `palm:belagaufbau:10` | aufbau | PALM Belagaufbau Typ 10 | 0 | 8 |
| `palm:belagaufbau:11` | aufbau | PALM Belagaufbau Typ 11 | 0 | 8 |
| `palm:belagaufbau:12` | aufbau | PALM Belagaufbau Typ 12 | 0 | 8 |
| `palm:belagaufbau:13` | aufbau | PALM Belagaufbau Typ 13 | 0 | 8 |
| `palm:belagaufbau:14` | aufbau | PALM Belagaufbau Typ 14 | 0 | 8 |
| `palm:belagaufbau:15` | aufbau | PALM Belagaufbau Typ 15 | 0 | 8 |
| `palm:belagaufbau:2` | aufbau | PALM Belagaufbau Typ 2 | 0 | 8 |
| `palm:belagaufbau:3` | aufbau | PALM Belagaufbau Typ 3 | 0 | 8 |
| `palm:belagaufbau:4` | aufbau | PALM Belagaufbau Typ 4 | 0 | 8 |
| `palm:belagaufbau:5` | aufbau | PALM Belagaufbau Typ 5 | 0 | 8 |
| `palm:belagaufbau:6` | aufbau | PALM Belagaufbau Typ 6 | 0 | 8 |
| `palm:belagaufbau:7` | aufbau | PALM Belagaufbau Typ 7 | 0 | 8 |
| `palm:belagaufbau:8` | aufbau | PALM Belagaufbau Typ 8 | 0 | 8 |
| `palm:belagaufbau:9` | aufbau | PALM Belagaufbau Typ 9 | 0 | 8 |
| `palm:belagstoff:10:0` | material | Effektive PALM-Belagsschicht 10/0 | 2 | 0 |
| `palm:belagstoff:10:1` | material | Effektive PALM-Belagsschicht 10/1 | 2 | 0 |
| `palm:belagstoff:10:2` | material | Effektive PALM-Belagsschicht 10/2 | 2 | 0 |
| `palm:belagstoff:10:3` | material | Effektive PALM-Belagsschicht 10/3 | 2 | 0 |
| `palm:belagstoff:10:4` | material | Effektive PALM-Belagsschicht 10/4 | 2 | 0 |
| `palm:belagstoff:11:0` | material | Effektive PALM-Belagsschicht 11/0 | 2 | 0 |
| `palm:belagstoff:11:1` | material | Effektive PALM-Belagsschicht 11/1 | 2 | 0 |
| `palm:belagstoff:11:2` | material | Effektive PALM-Belagsschicht 11/2 | 2 | 0 |
| `palm:belagstoff:11:3` | material | Effektive PALM-Belagsschicht 11/3 | 2 | 0 |
| `palm:belagstoff:11:4` | material | Effektive PALM-Belagsschicht 11/4 | 2 | 0 |
| `palm:belagstoff:12:0` | material | Effektive PALM-Belagsschicht 12/0 | 2 | 0 |
| `palm:belagstoff:12:1` | material | Effektive PALM-Belagsschicht 12/1 | 2 | 0 |
| `palm:belagstoff:12:2` | material | Effektive PALM-Belagsschicht 12/2 | 2 | 0 |
| `palm:belagstoff:13:0` | material | Effektive PALM-Belagsschicht 13/0 | 2 | 0 |
| `palm:belagstoff:13:1` | material | Effektive PALM-Belagsschicht 13/1 | 2 | 0 |
| `palm:belagstoff:13:2` | material | Effektive PALM-Belagsschicht 13/2 | 2 | 0 |
| `palm:belagstoff:13:3` | material | Effektive PALM-Belagsschicht 13/3 | 2 | 0 |
| `palm:belagstoff:14:0` | material | Effektive PALM-Belagsschicht 14/0 | 2 | 0 |
| `palm:belagstoff:14:1` | material | Effektive PALM-Belagsschicht 14/1 | 2 | 0 |
| `palm:belagstoff:14:2` | material | Effektive PALM-Belagsschicht 14/2 | 2 | 0 |
| `palm:belagstoff:14:3` | material | Effektive PALM-Belagsschicht 14/3 | 2 | 0 |
| `palm:belagstoff:15:0` | material | Effektive PALM-Belagsschicht 15/0 | 2 | 0 |
| `palm:belagstoff:15:1` | material | Effektive PALM-Belagsschicht 15/1 | 2 | 0 |
| `palm:belagstoff:15:2` | material | Effektive PALM-Belagsschicht 15/2 | 2 | 0 |
| `palm:belagstoff:15:3` | material | Effektive PALM-Belagsschicht 15/3 | 2 | 0 |
| `palm:belagstoff:1:0` | material | Effektive PALM-Belagsschicht 1/0 | 2 | 0 |
| `palm:belagstoff:1:1` | material | Effektive PALM-Belagsschicht 1/1 | 2 | 0 |
| `palm:belagstoff:1:2` | material | Effektive PALM-Belagsschicht 1/2 | 2 | 0 |
| `palm:belagstoff:1:3` | material | Effektive PALM-Belagsschicht 1/3 | 2 | 0 |
| `palm:belagstoff:1:4` | material | Effektive PALM-Belagsschicht 1/4 | 2 | 0 |
| `palm:belagstoff:1:5` | material | Effektive PALM-Belagsschicht 1/5 | 2 | 0 |
| `palm:belagstoff:1:6` | material | Effektive PALM-Belagsschicht 1/6 | 2 | 0 |
| `palm:belagstoff:2:0` | material | Effektive PALM-Belagsschicht 2/0 | 2 | 0 |
| `palm:belagstoff:2:1` | material | Effektive PALM-Belagsschicht 2/1 | 2 | 0 |
| `palm:belagstoff:2:2` | material | Effektive PALM-Belagsschicht 2/2 | 2 | 0 |
| `palm:belagstoff:2:3` | material | Effektive PALM-Belagsschicht 2/3 | 2 | 0 |
| `palm:belagstoff:2:4` | material | Effektive PALM-Belagsschicht 2/4 | 2 | 0 |
| `palm:belagstoff:2:5` | material | Effektive PALM-Belagsschicht 2/5 | 2 | 0 |
| `palm:belagstoff:2:6` | material | Effektive PALM-Belagsschicht 2/6 | 2 | 0 |
| `palm:belagstoff:3:0` | material | Effektive PALM-Belagsschicht 3/0 | 2 | 0 |
| `palm:belagstoff:3:1` | material | Effektive PALM-Belagsschicht 3/1 | 2 | 0 |
| `palm:belagstoff:3:2` | material | Effektive PALM-Belagsschicht 3/2 | 2 | 0 |
| `palm:belagstoff:3:3` | material | Effektive PALM-Belagsschicht 3/3 | 2 | 0 |
| `palm:belagstoff:3:4` | material | Effektive PALM-Belagsschicht 3/4 | 2 | 0 |
| `palm:belagstoff:3:5` | material | Effektive PALM-Belagsschicht 3/5 | 2 | 0 |
| `palm:belagstoff:3:6` | material | Effektive PALM-Belagsschicht 3/6 | 2 | 0 |
| `palm:belagstoff:4:0` | material | Effektive PALM-Belagsschicht 4/0 | 2 | 0 |
| `palm:belagstoff:4:1` | material | Effektive PALM-Belagsschicht 4/1 | 2 | 0 |
| `palm:belagstoff:4:2` | material | Effektive PALM-Belagsschicht 4/2 | 2 | 0 |
| `palm:belagstoff:4:3` | material | Effektive PALM-Belagsschicht 4/3 | 2 | 0 |
| `palm:belagstoff:4:4` | material | Effektive PALM-Belagsschicht 4/4 | 2 | 0 |
| `palm:belagstoff:4:5` | material | Effektive PALM-Belagsschicht 4/5 | 2 | 0 |
| `palm:belagstoff:4:6` | material | Effektive PALM-Belagsschicht 4/6 | 2 | 0 |
| `palm:belagstoff:5:0` | material | Effektive PALM-Belagsschicht 5/0 | 2 | 0 |
| `palm:belagstoff:5:1` | material | Effektive PALM-Belagsschicht 5/1 | 2 | 0 |
| `palm:belagstoff:5:2` | material | Effektive PALM-Belagsschicht 5/2 | 2 | 0 |
| `palm:belagstoff:5:3` | material | Effektive PALM-Belagsschicht 5/3 | 2 | 0 |
| `palm:belagstoff:5:4` | material | Effektive PALM-Belagsschicht 5/4 | 2 | 0 |
| `palm:belagstoff:5:5` | material | Effektive PALM-Belagsschicht 5/5 | 2 | 0 |
| `palm:belagstoff:5:6` | material | Effektive PALM-Belagsschicht 5/6 | 2 | 0 |
| `palm:belagstoff:6:0` | material | Effektive PALM-Belagsschicht 6/0 | 2 | 0 |
| `palm:belagstoff:6:1` | material | Effektive PALM-Belagsschicht 6/1 | 2 | 0 |
| `palm:belagstoff:6:2` | material | Effektive PALM-Belagsschicht 6/2 | 2 | 0 |
| `palm:belagstoff:6:3` | material | Effektive PALM-Belagsschicht 6/3 | 2 | 0 |
| `palm:belagstoff:6:4` | material | Effektive PALM-Belagsschicht 6/4 | 2 | 0 |
| `palm:belagstoff:6:5` | material | Effektive PALM-Belagsschicht 6/5 | 2 | 0 |
| `palm:belagstoff:6:6` | material | Effektive PALM-Belagsschicht 6/6 | 2 | 0 |
| `palm:belagstoff:7:0` | material | Effektive PALM-Belagsschicht 7/0 | 2 | 0 |
| `palm:belagstoff:7:1` | material | Effektive PALM-Belagsschicht 7/1 | 2 | 0 |
| `palm:belagstoff:7:2` | material | Effektive PALM-Belagsschicht 7/2 | 2 | 0 |
| `palm:belagstoff:7:3` | material | Effektive PALM-Belagsschicht 7/3 | 2 | 0 |
| `palm:belagstoff:7:4` | material | Effektive PALM-Belagsschicht 7/4 | 2 | 0 |
| `palm:belagstoff:8:0` | material | Effektive PALM-Belagsschicht 8/0 | 2 | 0 |
| `palm:belagstoff:8:1` | material | Effektive PALM-Belagsschicht 8/1 | 2 | 0 |
| `palm:belagstoff:8:2` | material | Effektive PALM-Belagsschicht 8/2 | 2 | 0 |
| `palm:belagstoff:8:3` | material | Effektive PALM-Belagsschicht 8/3 | 2 | 0 |
| `palm:belagstoff:8:4` | material | Effektive PALM-Belagsschicht 8/4 | 2 | 0 |
| `palm:belagstoff:9:0` | material | Effektive PALM-Belagsschicht 9/0 | 2 | 0 |
| `palm:belagstoff:9:1` | material | Effektive PALM-Belagsschicht 9/1 | 2 | 0 |
| `palm:belagstoff:9:2` | material | Effektive PALM-Belagsschicht 9/2 | 2 | 0 |
| `palm:belagstoff:9:3` | material | Effektive PALM-Belagsschicht 9/3 | 2 | 0 |
| `palm:belagstoff:9:4` | material | Effektive PALM-Belagsschicht 9/4 | 2 | 0 |
| `palm:csd:wertebereiche` | modellparameter | palm_csd Wertebereiche und Vorgaben | 0 | 0 |
| `palm:gebaeudeaufbau:wall_agfl:1` | aufbau | PALM wall_agfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:2` | aufbau | PALM wall_agfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:3` | aufbau | PALM wall_agfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:4` | aufbau | PALM wall_agfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:5` | aufbau | PALM wall_agfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:6` | aufbau | PALM wall_agfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:7` | aufbau | PALM wall_agfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:1` | aufbau | PALM wall_gfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:2` | aufbau | PALM wall_gfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:3` | aufbau | PALM wall_gfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:4` | aufbau | PALM wall_gfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:5` | aufbau | PALM wall_gfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:6` | aufbau | PALM wall_gfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:7` | aufbau | PALM wall_gfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:1` | aufbau | PALM wall_roof, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:2` | aufbau | PALM wall_roof, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:3` | aufbau | PALM wall_roof, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:4` | aufbau | PALM wall_roof, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:5` | aufbau | PALM wall_roof, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:6` | aufbau | PALM wall_roof, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:7` | aufbau | PALM wall_roof, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:1` | aufbau | PALM win_agfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:2` | aufbau | PALM win_agfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:3` | aufbau | PALM win_agfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:4` | aufbau | PALM win_agfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:5` | aufbau | PALM win_agfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:6` | aufbau | PALM win_agfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:7` | aufbau | PALM win_agfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:1` | aufbau | PALM win_gfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:2` | aufbau | PALM win_gfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:3` | aufbau | PALM win_gfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:4` | aufbau | PALM win_gfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:5` | aufbau | PALM win_gfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:6` | aufbau | PALM win_gfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:7` | aufbau | PALM win_gfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:1` | aufbau | PALM win_roof, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:2` | aufbau | PALM win_roof, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:3` | aufbau | PALM win_roof, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:4` | aufbau | PALM win_roof, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:5` | aufbau | PALM win_roof, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:6` | aufbau | PALM win_roof, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:7` | aufbau | PALM win_roof, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudestoff:wall_agfl:1:0` | material | Effektiver PALM-Baustoff wall_agfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:1:1` | material | Effektiver PALM-Baustoff wall_agfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:1:2` | material | Effektiver PALM-Baustoff wall_agfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:1:3` | material | Effektiver PALM-Baustoff wall_agfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:0` | material | Effektiver PALM-Baustoff wall_agfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:1` | material | Effektiver PALM-Baustoff wall_agfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:2` | material | Effektiver PALM-Baustoff wall_agfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:3` | material | Effektiver PALM-Baustoff wall_agfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:0` | material | Effektiver PALM-Baustoff wall_agfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:1` | material | Effektiver PALM-Baustoff wall_agfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:2` | material | Effektiver PALM-Baustoff wall_agfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:3` | material | Effektiver PALM-Baustoff wall_agfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:0` | material | Effektiver PALM-Baustoff wall_agfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:1` | material | Effektiver PALM-Baustoff wall_agfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:2` | material | Effektiver PALM-Baustoff wall_agfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:3` | material | Effektiver PALM-Baustoff wall_agfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:0` | material | Effektiver PALM-Baustoff wall_agfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:1` | material | Effektiver PALM-Baustoff wall_agfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:2` | material | Effektiver PALM-Baustoff wall_agfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:3` | material | Effektiver PALM-Baustoff wall_agfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:0` | material | Effektiver PALM-Baustoff wall_agfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:1` | material | Effektiver PALM-Baustoff wall_agfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:2` | material | Effektiver PALM-Baustoff wall_agfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:3` | material | Effektiver PALM-Baustoff wall_agfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:0` | material | Effektiver PALM-Baustoff wall_agfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:1` | material | Effektiver PALM-Baustoff wall_agfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:2` | material | Effektiver PALM-Baustoff wall_agfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:3` | material | Effektiver PALM-Baustoff wall_agfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:0` | material | Effektiver PALM-Baustoff wall_gfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:1` | material | Effektiver PALM-Baustoff wall_gfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:2` | material | Effektiver PALM-Baustoff wall_gfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:3` | material | Effektiver PALM-Baustoff wall_gfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:0` | material | Effektiver PALM-Baustoff wall_gfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:1` | material | Effektiver PALM-Baustoff wall_gfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:2` | material | Effektiver PALM-Baustoff wall_gfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:3` | material | Effektiver PALM-Baustoff wall_gfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:0` | material | Effektiver PALM-Baustoff wall_gfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:1` | material | Effektiver PALM-Baustoff wall_gfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:2` | material | Effektiver PALM-Baustoff wall_gfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:3` | material | Effektiver PALM-Baustoff wall_gfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:0` | material | Effektiver PALM-Baustoff wall_gfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:1` | material | Effektiver PALM-Baustoff wall_gfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:2` | material | Effektiver PALM-Baustoff wall_gfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:3` | material | Effektiver PALM-Baustoff wall_gfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:0` | material | Effektiver PALM-Baustoff wall_gfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:1` | material | Effektiver PALM-Baustoff wall_gfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:2` | material | Effektiver PALM-Baustoff wall_gfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:3` | material | Effektiver PALM-Baustoff wall_gfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:0` | material | Effektiver PALM-Baustoff wall_gfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:1` | material | Effektiver PALM-Baustoff wall_gfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:2` | material | Effektiver PALM-Baustoff wall_gfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:3` | material | Effektiver PALM-Baustoff wall_gfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:0` | material | Effektiver PALM-Baustoff wall_gfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:1` | material | Effektiver PALM-Baustoff wall_gfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:2` | material | Effektiver PALM-Baustoff wall_gfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:3` | material | Effektiver PALM-Baustoff wall_gfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:0` | material | Effektiver PALM-Baustoff wall_roof/1/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:1` | material | Effektiver PALM-Baustoff wall_roof/1/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:2` | material | Effektiver PALM-Baustoff wall_roof/1/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:3` | material | Effektiver PALM-Baustoff wall_roof/1/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:0` | material | Effektiver PALM-Baustoff wall_roof/2/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:1` | material | Effektiver PALM-Baustoff wall_roof/2/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:2` | material | Effektiver PALM-Baustoff wall_roof/2/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:3` | material | Effektiver PALM-Baustoff wall_roof/2/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:0` | material | Effektiver PALM-Baustoff wall_roof/3/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:1` | material | Effektiver PALM-Baustoff wall_roof/3/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:2` | material | Effektiver PALM-Baustoff wall_roof/3/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:3` | material | Effektiver PALM-Baustoff wall_roof/3/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:0` | material | Effektiver PALM-Baustoff wall_roof/4/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:1` | material | Effektiver PALM-Baustoff wall_roof/4/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:2` | material | Effektiver PALM-Baustoff wall_roof/4/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:3` | material | Effektiver PALM-Baustoff wall_roof/4/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:0` | material | Effektiver PALM-Baustoff wall_roof/5/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:1` | material | Effektiver PALM-Baustoff wall_roof/5/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:2` | material | Effektiver PALM-Baustoff wall_roof/5/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:3` | material | Effektiver PALM-Baustoff wall_roof/5/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:0` | material | Effektiver PALM-Baustoff wall_roof/6/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:1` | material | Effektiver PALM-Baustoff wall_roof/6/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:2` | material | Effektiver PALM-Baustoff wall_roof/6/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:3` | material | Effektiver PALM-Baustoff wall_roof/6/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:0` | material | Effektiver PALM-Baustoff wall_roof/7/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:1` | material | Effektiver PALM-Baustoff wall_roof/7/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:2` | material | Effektiver PALM-Baustoff wall_roof/7/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:3` | material | Effektiver PALM-Baustoff wall_roof/7/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:0` | material | Effektiver PALM-Baustoff win_agfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:1` | material | Effektiver PALM-Baustoff win_agfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:2` | material | Effektiver PALM-Baustoff win_agfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:3` | material | Effektiver PALM-Baustoff win_agfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:0` | material | Effektiver PALM-Baustoff win_agfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:1` | material | Effektiver PALM-Baustoff win_agfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:2` | material | Effektiver PALM-Baustoff win_agfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:3` | material | Effektiver PALM-Baustoff win_agfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:0` | material | Effektiver PALM-Baustoff win_agfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:1` | material | Effektiver PALM-Baustoff win_agfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:2` | material | Effektiver PALM-Baustoff win_agfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:3` | material | Effektiver PALM-Baustoff win_agfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:0` | material | Effektiver PALM-Baustoff win_agfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:1` | material | Effektiver PALM-Baustoff win_agfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:2` | material | Effektiver PALM-Baustoff win_agfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:3` | material | Effektiver PALM-Baustoff win_agfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:0` | material | Effektiver PALM-Baustoff win_agfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:1` | material | Effektiver PALM-Baustoff win_agfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:2` | material | Effektiver PALM-Baustoff win_agfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:3` | material | Effektiver PALM-Baustoff win_agfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:0` | material | Effektiver PALM-Baustoff win_agfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:1` | material | Effektiver PALM-Baustoff win_agfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:2` | material | Effektiver PALM-Baustoff win_agfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:3` | material | Effektiver PALM-Baustoff win_agfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:0` | material | Effektiver PALM-Baustoff win_agfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:1` | material | Effektiver PALM-Baustoff win_agfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:2` | material | Effektiver PALM-Baustoff win_agfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:3` | material | Effektiver PALM-Baustoff win_agfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:0` | material | Effektiver PALM-Baustoff win_gfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:1` | material | Effektiver PALM-Baustoff win_gfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:2` | material | Effektiver PALM-Baustoff win_gfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:3` | material | Effektiver PALM-Baustoff win_gfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:0` | material | Effektiver PALM-Baustoff win_gfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:1` | material | Effektiver PALM-Baustoff win_gfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:2` | material | Effektiver PALM-Baustoff win_gfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:3` | material | Effektiver PALM-Baustoff win_gfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:0` | material | Effektiver PALM-Baustoff win_gfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:1` | material | Effektiver PALM-Baustoff win_gfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:2` | material | Effektiver PALM-Baustoff win_gfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:3` | material | Effektiver PALM-Baustoff win_gfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:0` | material | Effektiver PALM-Baustoff win_gfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:1` | material | Effektiver PALM-Baustoff win_gfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:2` | material | Effektiver PALM-Baustoff win_gfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:3` | material | Effektiver PALM-Baustoff win_gfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:0` | material | Effektiver PALM-Baustoff win_gfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:1` | material | Effektiver PALM-Baustoff win_gfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:2` | material | Effektiver PALM-Baustoff win_gfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:3` | material | Effektiver PALM-Baustoff win_gfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:0` | material | Effektiver PALM-Baustoff win_gfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:1` | material | Effektiver PALM-Baustoff win_gfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:2` | material | Effektiver PALM-Baustoff win_gfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:3` | material | Effektiver PALM-Baustoff win_gfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:0` | material | Effektiver PALM-Baustoff win_gfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:1` | material | Effektiver PALM-Baustoff win_gfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:2` | material | Effektiver PALM-Baustoff win_gfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:3` | material | Effektiver PALM-Baustoff win_gfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:0` | material | Effektiver PALM-Baustoff win_roof/1/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:1` | material | Effektiver PALM-Baustoff win_roof/1/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:2` | material | Effektiver PALM-Baustoff win_roof/1/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:3` | material | Effektiver PALM-Baustoff win_roof/1/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:0` | material | Effektiver PALM-Baustoff win_roof/2/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:1` | material | Effektiver PALM-Baustoff win_roof/2/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:2` | material | Effektiver PALM-Baustoff win_roof/2/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:3` | material | Effektiver PALM-Baustoff win_roof/2/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:0` | material | Effektiver PALM-Baustoff win_roof/3/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:1` | material | Effektiver PALM-Baustoff win_roof/3/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:2` | material | Effektiver PALM-Baustoff win_roof/3/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:3` | material | Effektiver PALM-Baustoff win_roof/3/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:0` | material | Effektiver PALM-Baustoff win_roof/4/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:1` | material | Effektiver PALM-Baustoff win_roof/4/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:2` | material | Effektiver PALM-Baustoff win_roof/4/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:3` | material | Effektiver PALM-Baustoff win_roof/4/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:0` | material | Effektiver PALM-Baustoff win_roof/5/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:1` | material | Effektiver PALM-Baustoff win_roof/5/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:2` | material | Effektiver PALM-Baustoff win_roof/5/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:3` | material | Effektiver PALM-Baustoff win_roof/5/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:0` | material | Effektiver PALM-Baustoff win_roof/6/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:1` | material | Effektiver PALM-Baustoff win_roof/6/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:2` | material | Effektiver PALM-Baustoff win_roof/6/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:3` | material | Effektiver PALM-Baustoff win_roof/6/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:0` | material | Effektiver PALM-Baustoff win_roof/7/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:1` | material | Effektiver PALM-Baustoff win_roof/7/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:2` | material | Effektiver PALM-Baustoff win_roof/7/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:3` | material | Effektiver PALM-Baustoff win_roof/7/3 | 2 | 0 |
| `palm:gebaeudetyp:1` | modellparameter | PALM Gebaeudetyp 1 | 0 | 0 |
| `palm:gebaeudetyp:2` | modellparameter | PALM Gebaeudetyp 2 | 0 | 0 |
| `palm:gebaeudetyp:3` | modellparameter | PALM Gebaeudetyp 3 | 0 | 0 |
| `palm:gebaeudetyp:4` | modellparameter | PALM Gebaeudetyp 4 | 0 | 0 |
| `palm:gebaeudetyp:5` | modellparameter | PALM Gebaeudetyp 5 | 0 | 0 |
| `palm:gebaeudetyp:6` | modellparameter | PALM Gebaeudetyp 6 | 0 | 0 |
| `palm:gebaeudetyp:7` | modellparameter | PALM Gebaeudetyp 7 | 0 | 0 |
| `palm:gruendach:extensiv` | begruenung | PALM Gruendach extensiv | 1 | 4 |
| `palm:gruendach:intensiv` | begruenung | PALM Gruendach intensiv | 1 | 4 |
| `palm:gruensubstrat:1` | boden | PALM USM Gruensubstrat 1 | 8 | 0 |
| `palm:gruensubstrat:2` | boden | PALM USM Gruensubstrat 2 | 8 | 0 |
| `palm:gruensubstrat:3` | boden | PALM USM Gruensubstrat 3 | 8 | 0 |
| `palm:gruensubstrat:4` | boden | PALM USM Gruensubstrat 4 | 8 | 0 |
| `palm:gruensubstrat:5` | boden | PALM USM Gruensubstrat 5 | 8 | 0 |
| `palm:gruensubstrat:6` | boden | PALM USM Gruensubstrat 6 | 8 | 0 |
| `palm:gruensubstrat:7` | boden | PALM USM Gruensubstrat 7 | 8 | 0 |
| `palm:konstanten:land_surface_model_mod` | modellparameter | PALM land_surface_model_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:konstanten:plant_canopy_model_mod` | modellparameter | PALM plant_canopy_model_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:konstanten:radiation_model_mod` | modellparameter | PALM radiation_model_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:konstanten:urban_surface_mod` | modellparameter | PALM urban_surface_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:pavement_pars:1` | oberflaeche | asphalt/concrete mix | 5 | 0 |
| `palm:pavement_pars:10` | oberflaeche | fine gravel | 5 | 0 |
| `palm:pavement_pars:11` | oberflaeche | pebblestone | 5 | 0 |
| `palm:pavement_pars:12` | oberflaeche | woodchips | 5 | 0 |
| `palm:pavement_pars:13` | oberflaeche | tartan (sports) | 5 | 0 |
| `palm:pavement_pars:14` | oberflaeche | artifical turf (sports) | 5 | 0 |
| `palm:pavement_pars:15` | oberflaeche | clay (sports) | 5 | 0 |
| `palm:pavement_pars:2` | oberflaeche | asphalt (asphalt concrete) | 5 | 0 |
| `palm:pavement_pars:3` | oberflaeche | concrete (Portland concrete) | 5 | 0 |
| `palm:pavement_pars:4` | oberflaeche | sett | 5 | 0 |
| `palm:pavement_pars:5` | oberflaeche | paving stones | 5 | 0 |
| `palm:pavement_pars:6` | oberflaeche | cobblestone | 5 | 0 |
| `palm:pavement_pars:7` | oberflaeche | metal | 5 | 0 |
| `palm:pavement_pars:8` | oberflaeche | wood | 5 | 0 |
| `palm:pavement_pars:9` | oberflaeche | gravel | 5 | 0 |
| `palm:soil_pars:1` | boden | coarse | 8 | 0 |
| `palm:soil_pars:2` | boden | medium | 8 | 0 |
| `palm:soil_pars:3` | boden | medium-fine | 8 | 0 |
| `palm:soil_pars:4` | boden | fine | 8 | 0 |
| `palm:soil_pars:5` | boden | very fine | 8 | 0 |
| `palm:soil_pars:6` | boden | organic | 8 | 0 |
| `palm:stoff:bodenmatrix` | material | Bodenmatrix, thermische PALM-Konstanten | 2 | 0 |
| `palm:stoff:wasser` | material | Wasser, thermische PALM-Konstanten | 2 | 0 |
| `palm:vegetation_pars:1` | oberflaeche | bare soil | 15 | 0 |
| `palm:vegetation_pars:10` | oberflaeche | tundra | 15 | 0 |
| `palm:vegetation_pars:11` | oberflaeche | irrigated crops | 15 | 0 |
| `palm:vegetation_pars:12` | oberflaeche | semidesert | 15 | 0 |
| `palm:vegetation_pars:13` | oberflaeche | ice caps and glaciers | 15 | 0 |
| `palm:vegetation_pars:14` | oberflaeche | bogs and marshes | 15 | 0 |
| `palm:vegetation_pars:15` | oberflaeche | evergreen shrubs | 15 | 0 |
| `palm:vegetation_pars:16` | oberflaeche | deciduous shrubs | 15 | 0 |
| `palm:vegetation_pars:17` | oberflaeche | mixed forest/woodland | 15 | 0 |
| `palm:vegetation_pars:18` | oberflaeche | interrupted forest | 15 | 0 |
| `palm:vegetation_pars:2` | oberflaeche | crops, mixed farming | 15 | 0 |
| `palm:vegetation_pars:3` | oberflaeche | short grass | 15 | 0 |
| `palm:vegetation_pars:4` | oberflaeche | evergreen needleleaf trees | 15 | 0 |
| `palm:vegetation_pars:5` | oberflaeche | deciduous needleleaf trees | 15 | 0 |
| `palm:vegetation_pars:6` | oberflaeche | evergreen broadleaf trees | 15 | 0 |
| `palm:vegetation_pars:7` | oberflaeche | deciduous broadleaf trees | 15 | 0 |
| `palm:vegetation_pars:8` | oberflaeche | tall grass | 15 | 0 |
| `palm:vegetation_pars:9` | oberflaeche | desert | 15 | 0 |
| `palm:water_pars:1` | wasser | lake | 8 | 0 |
| `palm:water_pars:2` | wasser | river | 8 | 0 |
| `palm:water_pars:3` | wasser | ocean | 8 | 0 |
| `palm:water_pars:4` | wasser | pond | 8 | 0 |
| `palm:water_pars:5` | wasser | fountain | 8 | 0 |
| `pflanze:palm:Abies` | pflanze_3d | Abies | 11 | 0 |
| `pflanze:palm:Acer` | pflanze_3d | Acer | 11 | 0 |
| `pflanze:palm:Aesculus` | pflanze_3d | Aesculus | 11 | 0 |
| `pflanze:palm:Ailanthus` | pflanze_3d | Ailanthus | 11 | 0 |
| `pflanze:palm:Alnus` | pflanze_3d | Alnus | 11 | 0 |
| `pflanze:palm:Amelanchier` | pflanze_3d | Amelanchier | 11 | 0 |
| `pflanze:palm:Betula` | pflanze_3d | Betula | 11 | 0 |
| `pflanze:palm:Buxus` | pflanze_3d | Buxus | 11 | 0 |
| `pflanze:palm:Calocedrus` | pflanze_3d | Calocedrus | 11 | 0 |
| `pflanze:palm:Caragana` | pflanze_3d | Caragana | 11 | 0 |
| `pflanze:palm:Carpinus` | pflanze_3d | Carpinus | 11 | 0 |
| `pflanze:palm:Carya` | pflanze_3d | Carya | 11 | 0 |
| `pflanze:palm:Castanea` | pflanze_3d | Castanea | 11 | 0 |
| `pflanze:palm:Catalpa` | pflanze_3d | Catalpa | 11 | 0 |
| `pflanze:palm:Cedrus` | pflanze_3d | Cedrus | 11 | 0 |
| `pflanze:palm:Celtis` | pflanze_3d | Celtis | 11 | 0 |
| `pflanze:palm:Cercidiphyllum` | pflanze_3d | Cercidiphyllum | 11 | 0 |
| `pflanze:palm:Cercis` | pflanze_3d | Cercis | 11 | 0 |
| `pflanze:palm:Chamaecyparis` | pflanze_3d | Chamaecyparis | 11 | 0 |
| `pflanze:palm:Cladrastis` | pflanze_3d | Cladrastis | 11 | 0 |
| `pflanze:palm:Cornus` | pflanze_3d | Cornus | 11 | 0 |
| `pflanze:palm:Corylus` | pflanze_3d | Corylus | 11 | 0 |
| `pflanze:palm:Cotinus` | pflanze_3d | Cotinus | 11 | 0 |
| `pflanze:palm:Crataegus` | pflanze_3d | Crataegus | 11 | 0 |
| `pflanze:palm:Cryptomeria` | pflanze_3d | Cryptomeria | 11 | 0 |
| `pflanze:palm:Cupressocyparis` | pflanze_3d | Cupressocyparis | 11 | 0 |
| `pflanze:palm:Cupressus` | pflanze_3d | Cupressus | 11 | 0 |
| `pflanze:palm:Cydonia` | pflanze_3d | Cydonia | 11 | 0 |
| `pflanze:palm:Davidia` | pflanze_3d | Davidia | 11 | 0 |
| `pflanze:palm:Default` | pflanze_3d | Default | 11 | 0 |
| `pflanze:palm:Elaeagnus` | pflanze_3d | Elaeagnus | 11 | 0 |
| `pflanze:palm:Euodia` | pflanze_3d | Euodia | 11 | 0 |
| `pflanze:palm:Euonymus` | pflanze_3d | Euonymus | 11 | 0 |
| `pflanze:palm:Fagus` | pflanze_3d | Fagus | 11 | 0 |
| `pflanze:palm:Fraxinus` | pflanze_3d | Fraxinus | 11 | 0 |
| `pflanze:palm:Ginkgo` | pflanze_3d | Ginkgo | 11 | 0 |
| `pflanze:palm:Gleditsia` | pflanze_3d | Gleditsia | 11 | 0 |
| `pflanze:palm:Gymnocladus` | pflanze_3d | Gymnocladus | 11 | 0 |
| `pflanze:palm:Hippophae` | pflanze_3d | Hippophae | 11 | 0 |
| `pflanze:palm:Ilex` | pflanze_3d | Ilex | 11 | 0 |
| `pflanze:palm:Juglans` | pflanze_3d | Juglans | 11 | 0 |
| `pflanze:palm:Juniperus` | pflanze_3d | Juniperus | 11 | 0 |
| `pflanze:palm:Koelreuteria` | pflanze_3d | Koelreuteria | 11 | 0 |
| `pflanze:palm:Laburnum` | pflanze_3d | Laburnum | 11 | 0 |
| `pflanze:palm:Larix` | pflanze_3d | Larix | 11 | 0 |
| `pflanze:palm:Ligustrum` | pflanze_3d | Ligustrum | 11 | 0 |
| `pflanze:palm:Liquidambar` | pflanze_3d | Liquidambar | 11 | 0 |
| `pflanze:palm:Liriodendron` | pflanze_3d | Liriodendron | 11 | 0 |
| `pflanze:palm:Lonicera` | pflanze_3d | Lonicera | 11 | 0 |
| `pflanze:palm:Magnolia` | pflanze_3d | Magnolia | 11 | 0 |
| `pflanze:palm:Malus` | pflanze_3d | Malus | 11 | 0 |
| `pflanze:palm:Metasequoia` | pflanze_3d | Metasequoia | 11 | 0 |
| `pflanze:palm:Morus` | pflanze_3d | Morus | 11 | 0 |
| `pflanze:palm:Ostrya` | pflanze_3d | Ostrya | 11 | 0 |
| `pflanze:palm:Parrotia` | pflanze_3d | Parrotia | 11 | 0 |
| `pflanze:palm:Paulownia` | pflanze_3d | Paulownia | 11 | 0 |
| `pflanze:palm:Phellodendron` | pflanze_3d | Phellodendron | 11 | 0 |
| `pflanze:palm:Picea` | pflanze_3d | Picea | 11 | 0 |
| `pflanze:palm:Pinus` | pflanze_3d | Pinus | 11 | 0 |
| `pflanze:palm:Platanus` | pflanze_3d | Platanus | 11 | 0 |
| `pflanze:palm:Populus` | pflanze_3d | Populus | 11 | 0 |
| `pflanze:palm:Prunus` | pflanze_3d | Prunus | 11 | 0 |
| `pflanze:palm:Pseudotsuga` | pflanze_3d | Pseudotsuga | 11 | 0 |
| `pflanze:palm:Ptelea` | pflanze_3d | Ptelea | 11 | 0 |
| `pflanze:palm:Pterocaria` | pflanze_3d | Pterocaria | 11 | 0 |
| `pflanze:palm:Pterocarya` | pflanze_3d | Pterocarya | 11 | 0 |
| `pflanze:palm:Pyrus` | pflanze_3d | Pyrus | 11 | 0 |
| `pflanze:palm:Quercus` | pflanze_3d | Quercus | 11 | 0 |
| `pflanze:palm:Rhamnus` | pflanze_3d | Rhamnus | 11 | 0 |
| `pflanze:palm:Rhus` | pflanze_3d | Rhus | 11 | 0 |
| `pflanze:palm:Robinia` | pflanze_3d | Robinia | 11 | 0 |
| `pflanze:palm:Salix` | pflanze_3d | Salix | 11 | 0 |
| `pflanze:palm:Sambucus` | pflanze_3d | Sambucus | 11 | 0 |
| `pflanze:palm:Sasa` | pflanze_3d | Sasa | 11 | 0 |
| `pflanze:palm:Sequoiadendron` | pflanze_3d | Sequoiadendron | 11 | 0 |
| `pflanze:palm:Sophora` | pflanze_3d | Sophora | 11 | 0 |
| `pflanze:palm:Sorbus` | pflanze_3d | Sorbus | 11 | 0 |
| `pflanze:palm:Syringa` | pflanze_3d | Syringa | 11 | 0 |
| `pflanze:palm:Tamarix` | pflanze_3d | Tamarix | 11 | 0 |
| `pflanze:palm:Taxodium` | pflanze_3d | Taxodium | 11 | 0 |
| `pflanze:palm:Taxus` | pflanze_3d | Taxus | 11 | 0 |
| `pflanze:palm:Thuja` | pflanze_3d | Thuja | 11 | 0 |
| `pflanze:palm:Tilia` | pflanze_3d | Tilia | 11 | 0 |
| `pflanze:palm:Tsuga` | pflanze_3d | Tsuga | 11 | 0 |
| `pflanze:palm:Ulmus` | pflanze_3d | Ulmus | 11 | 0 |
| `pflanze:palm:Zelkova` | pflanze_3d | Zelkova | 11 | 0 |
| `pflanze:palm:Zenobia` | pflanze_3d | Zenobia | 11 | 0 |
| `solweig:port:Bare_soil` | oberflaeche | Bare_soil | 10 | 0 |
| `solweig:port:Brick_wall` | material | Brick_wall | 11 | 0 |
| `solweig:port:Cobble_stone_2014a` | oberflaeche | Cobble_stone_2014a | 10 | 0 |
| `solweig:port:Concrete_wall` | material | Concrete_wall | 11 | 0 |
| `solweig:port:Dark_asphalt` | oberflaeche | Dark_asphalt | 10 | 0 |
| `solweig:port:Grass_unmanaged` | oberflaeche | Grass_unmanaged | 10 | 0 |
| `solweig:port:Roofs(buildings)` | oberflaeche | Roofs(buildings) | 10 | 0 |
| `solweig:port:Walls` | oberflaeche | Walls | 10 | 0 |
| `solweig:port:Water` | wasser | Water | 10 | 0 |
| `solweig:port:Wood_wall` | material | Wood_wall | 11 | 0 |
| `solweig:port:aufbau:Brick_wall` | aufbau | solweig homogener Wandaufbau Brick_wall | 0 | 1 |
| `solweig:port:aufbau:Concrete_wall` | aufbau | solweig homogener Wandaufbau Concrete_wall | 0 | 1 |
| `solweig:port:aufbau:Wood_wall` | aufbau | solweig homogener Wandaufbau Wood_wall | 0 | 1 |
| `solweig:port:globale_vorgaben` | modellparameter | solweig: globale Vorgaben | 0 | 0 |
| `solweig:processing:Bare_soil` | oberflaeche | Bare_soil | 10 | 0 |
| `solweig:processing:Brick_wall` | material | Brick_wall | 11 | 0 |
| `solweig:processing:Cobble_stone_2014a` | oberflaeche | Cobble_stone_2014a | 10 | 0 |
| `solweig:processing:Concrete_wall` | material | Concrete_wall | 11 | 0 |
| `solweig:processing:Dark_asphalt` | oberflaeche | Dark_asphalt | 10 | 0 |
| `solweig:processing:Grass_unmanaged` | oberflaeche | Grass_unmanaged | 10 | 0 |
| `solweig:processing:Roofs(buildings)` | oberflaeche | Roofs(buildings) | 10 | 0 |
| `solweig:processing:Walls` | oberflaeche | Walls | 10 | 0 |
| `solweig:processing:Water` | wasser | Water | 10 | 0 |
| `solweig:processing:Wood_wall` | material | Wood_wall | 11 | 0 |
| `solweig:processing:aufbau:Brick_wall` | aufbau | UMEP-processing homogener Wandaufbau Brick_wall | 0 | 1 |
| `solweig:processing:aufbau:Concrete_wall` | aufbau | UMEP-processing homogener Wandaufbau Concrete_wall | 0 | 1 |
| `solweig:processing:aufbau:Wood_wall` | aufbau | UMEP-processing homogener Wandaufbau Wood_wall | 0 | 1 |
| `solweig:processing:globale_vorgaben` | modellparameter | UMEP-processing: globale Vorgaben | 0 | 0 |
| `solweig:umep:0` | oberflaeche | Cobble_stone_2014a | 5 | 0 |
| `solweig:umep:1` | oberflaeche | Dark_asphalt | 5 | 0 |
| `solweig:umep:2` | oberflaeche | Roofs(buildings) | 5 | 0 |
| `solweig:umep:5` | oberflaeche | Grass_unmanaged | 5 | 0 |
| `solweig:umep:6` | oberflaeche | bare_soil | 5 | 0 |
| `solweig:umep:7` | oberflaeche | Water | 5 | 0 |
| `solweig:umep:99` | oberflaeche | Walls | 5 | 0 |

## Quellen

Jede Quelle besitzt SHA-256, Version, Pfad und Lizenzstatus in der JSON-Datei. XLSX-Verweise nennen Blatt und Zeile; Code und Text Zeilen; JSON zusaetzlich den Objektpfad.

| Quelle | Version | SHA-256 |
| --- | --- | --- |
| `palm:LICENSE` | 25.10.1 | `d65fb9e1be98b1c6799c8d4c3dd702828a0b8e895473c1e5e0f92b206acb50f0` |
| `palm:VERSION` | 25.10.1 | `cab0fab6fbdbcf33da9eb88b428b1a3d2da2de1f40685d9eff8fcd87a1334c82` |
| `palm:packages/palm/model/src/land_surface_model_mod.f90` | 25.10.1 | `d9970299f12dcd904d19bd4f897c0bda590160116aafa106e68d4db8ace3d435` |
| `palm:packages/palm/model/src/radiation_model_mod.f90` | 25.10.1 | `98fcab9bf5fc8d7360f3ef5e665d4a68d47a547869ef0d7f8d90def4263e9e2d` |
| `palm:packages/palm/model/src/urban_surface_mod.f90` | 25.10.1 | `f93fa456b2fa4036f29dfe855b36cf0966d142da51dd4b99b7a4b3fe249ffb6e` |
| `palm:packages/palm/model/src/plant_canopy_model_mod.f90` | 25.10.1 | `58111ccc3c26aa6a7e739294285aaecf391ce649dfd2524f22fe376acdb00d54` |
| `palm:packages/static_driver/palm_csd/palm_csd/data/tree_defaults.csv` | 25.10.1 | `3a980089ae3d8a74f89b8ca723e9a34eb5b08d68115d3d81969c126e3f754635` |
| `palm:packages/static_driver/palm_csd/palm_csd/data/value_defaults.csv` | 25.10.1 | `5ff1e5556fb70a32b7858a278530093678131821469f67c606d758ce23b7b968` |
| `repository:core/klimacheck_core/baumbibliothek.json` | Repository-/Dateistand | `e578b4ca9d27292cc62bed00a20ac7a876ed547db3190f03a8c5f139e2cd07ea` |
| `repository:legacy/klimacheck-v0.8/source/database_withAGs_species.edb` | Repository-/Dateistand | `f2dbfdeb2d02ab26af18d0540cd9229f91dc6a156dd23429d9ad909688b03b25` |
| `repository:legacy/klimacheck-v0.8/app/plant_library/catalog.json` | Repository-/Dateistand | `3b41a220cc6e78693c42062286ff62dc9e404ebdbe0a6f842b54dc0ed2851f10` |
| `projektlisten:ENVI_met_PALM_Material_Literaturmatrix.xlsx` | Repository-/Dateistand | `5f816e4b30bc3be58e6dbc52610b104385cf4b1eea92f8a14584c10b1e7f63b5` |
| `projektlisten:ENVI_met_Plants_Greenings_Quellenmatrix.xlsx` | Repository-/Dateistand | `faaa106d089b0cd74785b6c5bf12bda9f3fdc28259030d69a7802c0a29744fa8` |
| `projektlisten:vg_projektboeden.csv` | Repository-/Dateistand | `c4eab3933339aca55d8e72a5d3f2ec909fb7675d5ac52291728cba6cb0ccf720` |
| `projektlisten:pflanzen_zuordnung.csv` | Repository-/Dateistand | `68985e0e9f6fd4ad7d8ce75250f9f4d18dc5ef167743376e559545bc909d95aa` |
| `projektlisten:default_wand_000000.csv` | Repository-/Dateistand | `26632c1cdb29582572e0c85e224eb391b2bdf97855310709472b4f8df989cc5d` |
| `projektlisten:fenster_zuordnung.csv` | Repository-/Dateistand | `4fa987ac402b25e9cd8504cf60ca25464848ce1f2d73875fe0c6d1b77694019a` |
| `projektlisten:material_quellen.csv` | Repository-/Dateistand | `2f4cb8fb3c7cc09f7f2bf72331d8f807a1801f4ae389afa3902cc3dba3941038` |
| `repository:core/klimacheck_core/materialkatalog_v0_1.json` | Repository-/Dateistand | `5181369628da869f9d5239a0c9d30eb17647edfbeff6c6d9a0e00917ac1a4d56` |
| `repository:core/klimacheck_core/vegetation.py` | Repository-/Dateistand | `591cb7b139e73a0fd25f3c4d5185ec840533d0e0425612dd02419f7ab34e5bf6` |
| `repository:site/gemeinsam/scripts/envimet_parameter.py` | Repository-/Dateistand | `b89387424b1696a95122cc670987d0349255b65facfa14d0e7fcd8cdaec443cc` |
| `repository:core/klimacheck_core/palm_treiber.py` | Repository-/Dateistand | `54ce3d7455c032b713b70fb0075116f16d5f8bc5ca677c7ae23eca7d00ad81cc` |
| `repository:core/klimacheck_core/palm_baum.py` | Repository-/Dateistand | `a74cb974e9ef10d2130828b9dae50f2cc840bf112e61efe19a8d637cc5390453` |
| `repository:site/gemeinsam/scripts/envimet_standort.py` | Repository-/Dateistand | `1ec48eb6cfa00a4fe3abadd977ba77b9f377193d727b33eceb9e10c1ca06c624` |
| `repository:validation/palm/les_tag/fall_bauen.py` | Repository-/Dateistand | `69363db618ad44fccfc860246ab37f52e45fab742c764b8b7207ffb337a15989` |
| `repository:site/gemeinsam/scripts/modellkarte_aktualisieren.py` | Repository-/Dateistand | `f19761fbdfeb470193985c81bfae8ee3b1a6b2cf25fa24b53ead6306a0c43591` |
| `repository:validation/palm/legacy_standort.py` | Repository-/Dateistand | `16ebce0d03c16eed4f3242f4fc08d4fd1df2518d89623dd3d1d7a7baaf412ca7` |
| `repository:legacy/klimacheck-v0.8/app/core.py` | Repository-/Dateistand | `fa8ec01113de2f051009c7f4bc6269487e365f3cb14da338f8b1f319c26d515a` |
| `repository:legacy/klimacheck-v0.8/MATERIALPARAMETER.csv` | Repository-/Dateistand | `2fda1c8cfe4b500c4156605297ac3b75d03dc78f26fc2745d3fa5e9b843f2f69` |
| `repository:legacy/klimacheck-v0.8/app/reduced_materials.py` | Repository-/Dateistand | `34d545d5cefa2af3e30e049a39f5f0e1c57f3de59eab6ade6cd067658a868e87` |
| `repository:legacy/klimacheck-v0.8/app/envi_materials.py` | Repository-/Dateistand | `1cad61d4965e4a375ef67cf09381029022f904e2417ed345619f4f2821f5fba4` |
| `repository:legacy/klimacheck-v0.8/app/material_library/catalog.json` | Repository-/Dateistand | `d3cb6aac8827798aa16b3ec5a873ba04a79e78ad86a1cae183b027ea711325a0` |
| `repository:legacy/klimacheck-v0.8/app/envelope.py` | Repository-/Dateistand | `0ab6a873518324290f4e17293f6c9bfd6073c30996ebe303a4804ebab1562487` |
| `solweig_UMEP:LICENSE` | 0a4b7f97391ac1b9188ee49aa76f078bb3d389de | `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986` |
| `solweig_UMEP:SOLWEIG/landcoverclasses_2016a.txt` | 0a4b7f97391ac1b9188ee49aa76f078bb3d389de | `98ca44fe1f4dc9bea17898a880db496ddbc62ed340f5ea9b83768f0ed6187117` |
| `solweig_UMEP:SOLWEIG/solweig.py` | 0a4b7f97391ac1b9188ee49aa76f078bb3d389de | `d78c7a5b34217a700d1e8aff3eef6e6ff0d94b687f74273489347e9da241e9ce` |
| `solweig_UMEP:SOLWEIG/SOLWEIGpython/Tgmaps_v1.py` | 0a4b7f97391ac1b9188ee49aa76f078bb3d389de | `b330b7cd4dd56b1b51811adfceb90f756ce9c314442802b2ba493c71716f08da` |
| `solweig_UMEP-processing:LICENSE` | a7798db1698c29fa5ba667e082e7ad564c20e8e8 | `3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986` |
| `solweig_UMEP-processing:processor/parametersforsolweig.json` | a7798db1698c29fa5ba667e082e7ad564c20e8e8 | `d6c623b56d19b5f83b051c7c70a4a0dc7fd826f8bd806b0553e1536e8618cb98` |
| `solweig_solweig:LICENSE` | c76dacf48dcdac9decda1353348a68df4789482b | `8b1ba204bb69a0ade2bfcf65ef294a920f6bb361b317dba43c7ef29d96332b9b` |
| `solweig_solweig:CITATION.cff` | c76dacf48dcdac9decda1353348a68df4789482b | `bb1e1947b5a17bcca0c127dfc3f23dd9f192dc691b3466c921036e802963db97` |
| `solweig_solweig:pyproject.toml` | c76dacf48dcdac9decda1353348a68df4789482b | `aee7d303fea2c04ee6251b64dc06829d53288acb3acb5946c5a2e4a3ced895fb` |
| `solweig_solweig:pysrc/solweig/data/default_materials.json` | c76dacf48dcdac9decda1353348a68df4789482b | `d6b8ecf2ac576b10acac79f4070e2c55a5726655e65268039973cf903e02b23e` |
| `solweig_solweig:pysrc/solweig/models/materials.py` | c76dacf48dcdac9decda1353348a68df4789482b | `79f0351785113f23c4b574d78b577828eb43f32f6fa2382eabf7a4492b78df53` |
| `solweig_solweig:pysrc/solweig/constants.py` | c76dacf48dcdac9decda1353348a68df4789482b | `193b39920cbf949d80dd1d5e708134c17f0fbd00d120f8c7a6d8634f8e151574` |
| `solweig_solweig:pysrc/solweig/components/ground_scheme.py` | c76dacf48dcdac9decda1353348a68df4789482b | `ba82a43e22192839c707eda464d5495296af291820dc06cdb973bd4cc78add28` |
| `solweig_solweig:pysrc/solweig/components/ground.py` | c76dacf48dcdac9decda1353348a68df4789482b | `3a3264829e97293d7bb17a32dcef659e0821492fddefe13e0092a408b22ad05e` |
| `solweig_solweig:docs/physics/ground_temperature.md` | c76dacf48dcdac9decda1353348a68df4789482b | `d9cea21b0feedfd9549431b12559c4c657a29f479c952c364c8773dee1e0bba7` |
| `repository:scripts/palm_materialwerte.py` | Repository-/Dateistand | `36581aec8fe44cf4d06ce8c004e1c226ebc862c8dff1f6bafc5dda4216b2931f` |
| `repository:web/klimacheck_web/static/index.html` | Repository-/Dateistand | `0717ebd480cb8f0e93a836f61f039f73cac1fda094adbc1c75cbd014d63a7097` |
| `repository:scripts/materialdatenbank_extrahieren.py` | Repository-/Dateistand | `936bc527f25b20c10003eec4edf14a0a4c8cfa6dc25b96207f20cbadad317e15` |

Wissenschaftliche und Software-Referenzen: [PALM-Quellstand](literatur/literatur.md#palm_source25101), [UMEP-processing](literatur/literatur.md#umep_processing_source), [UMEP-Referenzklassen](literatur/literatur.md#umep_materialquelle2026), [experimenteller SOLWEIG-Port](literatur/literatur.md#solweig_port_materialquelle2026). Die Dateiquellen und Uebertragungen stehen eigenschaftsbezogen in der JSON-Datei.

## Aufbereitung und freigegebene Fixliste

Aufbereitung: 2026-11-18T07:43:22.297438+00:00; Modus `gespeicherter_Bestand`; Extraktor-SHA-256 `89bc2f5fc4f77c676f4a3369e665df79dbcffe13fde45ad53ab17d063e51417e`.

Bei einer Bestandsaufbereitung bleiben Datum, Commit und Quellenhashes der ursprünglichen Extraktion erhalten. Keine erneute Sichtung externer Quellen, keine neue Literaturrecherche, keine Modellvalidierung. Der Eingangsbestand ist über seine SHA-256 in `aufbereitung` belegt.

Wiederholen ohne externe Zugriffe:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B scripts/materialdatenbank_extrahieren.py --bestand core/klimacheck_core/materialdatenbank.json
```

- [x] Skalierung von hydro_lf aus der angegebenen Einheit, einschließlich gespeicherter Vorwerte; Rohwerte unverändert.
- [x] Materialreferenz und Schichtdicke getrennt belegt; Tiefenlage als Summe der vorherigen Dicken erklärt.
- [x] Zusätzliche Pflanzenvariante nur bei geklärter Einheit normalisiert; Varianten nicht automatisch ausgewählt.
- [x] Literaturprüfung je Eigenschaft und Rohparameter ausdrücklich als in diesem Arbeitsschritt nicht unabhängig durchgeführt gekennzeichnet; konkrete vorhandene Quellenangaben bleiben erhalten.
- [x] Gründe für Nullwerte und nicht normalisierte Rohparameter ausgewiesen; keine Ersatzwerte eingeführt.
- [x] Gezielte Regressionstests ergänzt; deren Ausführung und Ergebnis sind in STATE.md getrennt dokumentiert.
- [x] Datenbank und dieser Bericht aus demselben aufbereiteten Bestand erzeugt.

Prüfaufruf: `.venv/bin/python -B -m unittest discover -s core/tests -p test_materialdatenbank.py -v`; vollständige Schemaprüfung mit `jsonschema.Draft202012Validator`. Tatsächlich ausgeführte Prüfungen, Datum und Ergebnis stehen in STATE.md. Das Erzeugen dieses Berichts führt keine Tests aus und belegt keine empirische Material- oder Modellvalidierung.

### Tatsächlich korrigierte Einheitenwerte

| Eintrag | Vorher [falsch als m/s geführt] | Nachher [m/s] |
| --- | ---: | ---: |
| `envimet:SOIL:–` | 7 | 7e-06 |
| `envimet:SOIL:–` | 156.3 | 0.0001563 |
| `envimet:SOIL:–` | 176 | 0.000176 |
| `envimet:SOIL:–` | 34.1 | 3.41e-05 |
| `envimet:SOIL:–` | 250 | 0.00025 |
| `envimet:SOIL:–` | 7 | 7e-06 |
| `envimet:SOIL:–` | 156.3 | 0.0001563 |
| `envimet:SOIL:–` | 176 | 0.000176 |
| `envimet:SOIL:–` | 34.1 | 3.41e-05 |
| `envimet:SOIL:–` | 120 | 0.00011999999999999999 |

### Offene Literaturprüfung je Eigenschaft

Die folgenden Verweise sind ein Arbeitsregister, kein Nachweis fehlender Literatur überhaupt. Die Originalbelege wurden hier nicht unabhängig geprüft; ihre Zugänglichkeit wurde nicht erneut untersucht. Frühere Literaturstatus bleiben erhalten und werden damit weder bestätigt noch verworfen. Namen, Links und Fundstellen stehen je Eigenschaft unter `belege` (auch `originalquelle`, `literatur`, `literaturlink_ungeprueft`, `weitere_belege`). Für Rohparameter gilt dieselbe Kennzeichnung unmittelbar in der JSON-Datei.

| Eintrag | Betroffene normalisierte Eigenschaften | Angegebene Literaturstellen; ungeprüft |
| --- | --- | --- |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Systemdatenbank / database(2).edb |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:GREENING:–` | emissivitaet, albedo, lai, vegetationsschichtdicke, luftspalt | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:000000` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Rocks, Clays, Water and Salts – thermophysical properties (2013); https://www.mdpi.com/2076-3263/3/1/63; database(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: Ziegel, Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | waermeleitfaehigkeit, dichte | Johra (2021) Datensatz [johra2021]: brick (25 °C), Messung Aalborg [1] |
| `envimet:MATERIAL:–` | volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: brick (25 °C), Messung Aalborg [1]; Johra (2021) Datensatz [johra2021]: Ziegel, Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:010000` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Rocks, Clays, Water and Salts – thermophysical properties (2013); https://www.mdpi.com/2076-3263/3/1/63; database(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: heavy brick, Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | NUREG-1805 – Building material thermal properties; https://dgaconsulting.net/tools/building-material-thermal-properties/; database(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: cellular concrete 2, Quelle [10] CSTB RT 2012 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | FSRI – Fiber Cement Board Measured Data; https://materials.fsri.org/materialdetail/fiber-cement-board; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet | berechnet: Kapazität 1680 kJ/(m³·K) (fibre-cement sheet, compressed) [nathers_accurate] / 1800 kg/m³ |
| `envimet:MATERIAL:–` | waermeleitfaehigkeit, dichte | Fibre cement slates [seai_deap] |
| `envimet:MATERIAL:–` | volumetrische_waermekapazitaet | Fibre cement slates [seai_deap]; berechnet: Kapazität 1680 kJ/(m³·K) (fibre-cement sheet, compressed) [nathers_accurate] / 1800 kg/m³ |
| `envimet:MATERIAL:–` | absorption | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | transmission, albedo, emissivitaet | ENVI-met-Datenbank (database.edb), Default Concrete |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Rocks, Clays, Water and Salts – thermophysical properties (2013); https://www.mdpi.com/2076-3263/3/1/63; database(2).edb |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | PLEXIGLAS Massivplatten – Hersteller-EPD Röhm; https://www.plexiglas.de/files/plexiglas-content/pdf/sonstige-dokumente/EPD-Umwelterklaerung-PLEXIGLAS-Massivplatten.pdf; database(2).edb |
| `envimet:MATERIAL:–` | waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: PMMA, Quelle [4] ISO 12524:2000 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption | ASHRAE Handbook 2025, Chapter 26 – Material Properties; https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch26/F25_Ch26_si.aspx; database(2).edb |
| `envimet:MATERIAL:–` | transmission, albedo, emissivitaet | ENVI-met-Systemdatenbank (database.edb), Default Wall 000000 |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: rock wool 1, Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | transmission, albedo, emissivitaet | ENVI-met-Datenbank (database.edb), Default Plaster |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: plaster 1, Quelle [10] CSTB RT 2012 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ASHRAE Handbook 2025, Chapter 26 – Material Properties; https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch26/F25_Ch26_si.aspx; database(2).edb |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | waermeleitfaehigkeit, dichte | Clay tiles [seai_deap] |
| `envimet:MATERIAL:–` | volumetrische_waermekapazitaet | Clay tiles [seai_deap]; Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | waermeleitfaehigkeit, dichte | Clay tiles [seai_deap] |
| `envimet:MATERIAL:–` | volumetrische_waermekapazitaet | Clay tiles [seai_deap]; Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, waermeleitfaehigkeit | NUREG-1805 – Building material thermal properties; https://dgaconsulting.net/tools/building-material-thermal-properties/; database(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Thermal conductivity of rocks from Central/South Germany (2025); https://www.mdpi.com/2076-3263/15/1/19; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: slate, Quelle [4] ISO 12524:2000 |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, waermeleitfaehigkeit | Cool Roof Rating Council – Rated Roof Products Directory; https://coolroofs.org/directory/roof; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, waermeleitfaehigkeit | Cool Roof Rating Council – Rated Roof Products Directory; https://coolroofs.org/directory/roof; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet | Cool Roof Rating Council – Rated Roof Products Directory; https://coolroofs.org/directory/roof; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, waermeleitfaehigkeit | Cool Roof Rating Council – Rated Roof Products Directory; https://coolroofs.org/directory/roof; projectfiles/projectdatabase(2).edb |
| `envimet:MATERIAL:–` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:–` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:MATERIAL:0PHOTO` | absorption, transmission, albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:000003` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:000007` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:000040` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–:variante:2` | albedo, transmission, minimaler_blattwiderstand, hoehe, kronendurchmesser, tiefe | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:000140` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010010` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010020` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010025` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010027` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010030` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010031` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010033` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010035` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010039` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010040` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010050` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010051` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010060` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010070` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010080` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010090` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010111` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010130` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010140` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010150` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010160` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010190` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010430` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010440` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010461` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010641` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010700` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:010721` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010800` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:010900` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020010` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020020` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020025` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020027` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020030` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020031` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020032` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020033` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020034` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020035` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020037` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020039` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020040` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020041` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020050` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020051` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020060` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020070` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020080` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020090` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020100` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020111` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020121` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020130` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020140` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020150` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020160` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020170` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020180` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020190` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020200` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020210` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020440` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020592` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020600` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020652` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:020702` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:020810` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:021041` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:021200` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser | Kopie von PLANT3D/– Var. 1 (LEGACY: Populus Alba) aus database.edb, Projektdatenbank 12.11.2026 |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:–` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030010` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:030020` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:030030` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030032` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030033` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030034` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030035` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030037` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030039` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030040` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:030051` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030052` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030060` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030070` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030080` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030090` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030111` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030120` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030140` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030150` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030170` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030440` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:030450` | hoehe, kronendurchmesser, tiefe, albedo, transmission, minimaler_blattwiderstand, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT3D:030600` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:040030` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:040112` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:042010` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT3D:ED00NN` | hoehe, kronendurchmesser, tiefe, albedo, transmission | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:000000` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai | Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; mitteldicht: Median (P25 4,5 / Median 5,7 / P75 6,9) |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai | Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; dicht: 75. Perzentil (P25 4,5 / Median 5,7 / P75 6,9) |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai | Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; mitteldicht: Median (P25 4,5 / Median 5,7 / P75 6,9) |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:010000` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Projekt-/Userdatenbank / projectdatabase(2).edb |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Projekt-/Userdatenbank / projectdatabase(2).edb |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren, lai_profil_unskaliert | Projekt-/Userdatenbank / projectdatabase(2).edb |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PLANT:–` | albedo, emissivitaet, transmission, minimaler_blattwiderstand, hoehe, tiefe, lad, rad, saisonfaktoren | Systemdatenbank / database(2).edb |
| `envimet:PLANT:–` | lai_profil_unskaliert | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:000000` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:010000` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | PALM 25.10 – Static Driver Parameter; https://docs.palm-model.com/25.10/Reference/LES_Model/IO-Files/Drivers/static/; projectfiles/projectdatabase(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:PROFILE:–` | z0m, albedo, emissivitaet | PALM 25.10 – Static Driver Parameter; https://docs.palm-model.com/25.10/Reference/LES_Model/IO-Files/Drivers/static/; database(2).edb |
| `envimet:PROFILE:–` | z0m, emissivitaet | wie – (Projektdatenbank) |
| `envimet:PROFILE:–` | albedo | wie – (Projektdatenbank); Annahme heller Kies |
| `envimet:PROFILE:–` | z0m | Singh et al. (2024) – Systematic review synthetic grass; https://pmc.ncbi.nlm.nih.gov/articles/PMC11272752/; Vom Nutzer eingefügter XML-Paste (20.03.2026) |
| `envimet:PROFILE:–` | albedo | PALM 25.10.1 pavement_pars/albedo_pars, Kunstrasen (dort: Yaghoobian et al. 2009) [palm_source25101] |
| `envimet:PROFILE:–` | emissivitaet | PALM 25.10.1 pavement_pars/albedo_pars, Kunstrasen (dort: Gustin et al. 2018) [palm_source25101] |
| `envimet:PROFILE:–` | z0m | All Weather Running Track – Structure and materials (2010); https://www.jstage.jst.go.jp/article/gomu/83/5/83_5_125/_article/-char/ja/; Vom Nutzer eingefügter XML-Paste (20.03.2026) |
| `envimet:PROFILE:–` | albedo, emissivitaet | PALM 25.10.1 pavement_pars/albedo_pars, Tartan (dort: Heldens 2010) [palm_source25101] |
| `envimet:PROFILE:CELLAR` | z0m, albedo, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Rocks, Clays, Water and Salts – thermophysical properties (2013); https://www.mdpi.com/2076-3263/3/1/63; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: basalt, Quelle [4] ISO 12524:2000 (2850 kg/m³, 1000 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Wood buildings – material thermal characteristics (2021); https://pmc.ncbi.nlm.nih.gov/articles/PMC8068281/; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: pine wood 1, Quelle [2] IEA Annex 14 (450 kg/m³, 1880 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 (2200 kg/m³, 1000 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | PALM 25.10.1 pavement_subsurface_pars, pavement_type 2 Asphalt (dort: Masson et al. 2002) [palm_source25101] |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Thermal conductivity of rocks from Central/South Germany (2025); https://www.mdpi.com/2076-3263/15/1/19; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: basalt, Quelle [4] ISO 12524:2000 (2850 kg/m³, 1000 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: heavy brick, Quelle [2] IEA Annex 14 (2100 kg/m³, 840 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Rocks, Clays, Water and Salts – thermophysical properties (2013); https://www.mdpi.com/2076-3263/3/1/63; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: granite, Quelle [4] ISO 12524:2000 (2600 kg/m³, 1000 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb; = ns der Projektdatenbank |
| `envimet:SOIL:–` | feldkapazitaet, welkepunkt, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; θs und Ks bleiben aus der Projektdatenbank |
| `envimet:SOIL:–` | hydraulische_leitfaehigkeit | = hydro_lf der Projektdatenbank |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Naeherung ungebundenes Mineralgemisch: stone chippings 1800 kg/m³, 1000 J/(kg·K) [iesve_tabelle6] |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Carsel & Parrish (1988), Referenzwerte van Genuchten – reproduziert in WRR 2019; https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2021WR031600; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | NIST (2026) – Expanded polystyrene thermal conductivity; https://www.nist.gov/publications/standard-reference-materials-srm-1453a-expanded-polystyrene-board-thermal-conductivity; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: EPS 5, Quelle [2] IEA Annex 14 (30 kg/m³, 1470 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:SOIL:–` | wassergehalt_gesaettigt | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb; = ns der Projektdatenbank |
| `envimet:SOIL:–` | feldkapazitaet, welkepunkt, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; θs und Ks bleiben aus der Projektdatenbank |
| `envimet:SOIL:–` | hydraulische_leitfaehigkeit | = hydro_lf der Projektdatenbank |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; projectfiles/projectdatabase(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Wood buildings – material thermal characteristics (2021); https://pmc.ncbi.nlm.nih.gov/articles/PMC8068281/; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: pine wood 1, Quelle [2] IEA Annex 14 (450 kg/m³, 1880 J/(kg·K)) |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, volumetrische_waermekapazitaet, waermeleitfaehigkeit, hydraulische_leitfaehigkeit | PALM 25.10 – Static Driver Parameter; https://docs.palm-model.com/25.10/Reference/LES_Model/IO-Files/Drivers/static/; database(2).edb |
| `envimet:SOIL:–` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit | Urban Heat Island – Reflective and Permeable Pavements (2021); https://www.mdpi.com/2673-4109/2/2/26; database(2).edb |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 (2200 kg/m³, 1000 J/(kg·K)) |
| `envimet:SOIL:–` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: cellular rubber, Quelle [4] ISO 12524:2000 (270 kg/m³, 1400 J/(kg·K)); Naeherung |
| `envimet:SOIL:–` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | PALM 25.10.1 pavement_subsurface_pars, pavement_type 14 Kunstrasen (dort: Yaghoobian et al. 2009) [palm_source25101] |
| `envimet:SOIL:–` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | PALM 25.10.1 pavement_subsurface_pars, pavement_type 13 Tartan (dort: Heldens 2010) [palm_source25101] |
| `envimet:WALL:000000` | z0m | ENVI-met-Systemdatenbank (database.edb), Default Wall 000000 |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | ASHRAE Handbook 2025, Chapter 26 – Material Properties; https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch26/F25_Ch26_si.aspx; database(2).edb |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:010000` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | ASHRAE Handbook 2025, Chapter 26 – Material Properties; https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch26/F25_Ch26_si.aspx; database(2).edb |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | PALM 25.10 – building window and glass characteristics; https://docs.palm-model.com/25.10/Reference/LES_Model/IO-Files/Drivers/static/; database(2).edb |
| `envimet:WALL:–` | z0m | PALM 25.10 – building window and glass characteristics; https://docs.palm-model.com/25.10/Reference/LES_Model/IO-Files/Drivers/static/; database(2).edb |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | ASHRAE Handbook 2025, Chapter 26 – Material Properties; https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch26/F25_Ch26_si.aspx; database(2).edb |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | Review – Solar Reflectivity of Building Envelope Materials (2023); https://www.mdpi.com/2075-5309/13/11/2868; projectfiles/projectdatabase(2).edb |
| `envimet:WALL:–` | z0m | wie WALL – (ENVI-met-Systemdatenbank database.edb) |
| `envimet:WALL:–` | z0m | ENVI-met Default Wall 000000 |
| `envimet:WALL:–` | z0m | ENVI-met Default Wall 000000 |
| `klimacheck:oberflaeche:asphalt` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:beet` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:beton` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:boden_offen` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:gehoelz` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:granit_fahrbahn` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:granit_parktasche` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:kies` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:kultisol_offen` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:kunstrasen` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:pflaster` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:pflaster_standard` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:rasen` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:sand` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:tartan` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:tennenbelag` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:wasser` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Asphalt` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Offenpflaster` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Pflaster` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Rasen` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Sand` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Sportbelag` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:green-roof` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:hedge` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:none` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:normal-roof` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:tree` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:reduziert:Beton` | albedo, emissivitaet, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, volumetrische_waermekapazitaet | ENVI-met |
| `legacy:reduziert:Glas` | albedo, emissivitaet, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, volumetrische_waermekapazitaet | ENVI-met |
| `legacy:reduziert:Lehm` | albedo, emissivitaet, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, volumetrische_waermekapazitaet | Lehmbau-Regeln (optics estimated) |
| `legacy:reduziert:Ziegel` | albedo, emissivitaet, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, volumetrische_waermekapazitaet | ENVI-met |
| `legacy:reduzierter_aufbau:beton:0` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | ENVI-met database_withAGs_species.edb, MATERIAL – |
| `legacy:reduzierter_aufbau:beton:1` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | ENVI-met database_withAGs_species.edb, MATERIAL – |
| `legacy:reduzierter_aufbau:glas:0` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | ENVI-met database_withAGs_species.edb, MATERIAL – |
| `legacy:reduzierter_aufbau:glas:1` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | ENVI-met database_withAGs_species.edb, MATERIAL – |
| `legacy:reduzierter_aufbau:lehm:0` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | Lehmbau-Regeln: ρ=1600 kg/m³, λ=0.73 W/(m K), c=1000 J/(kg K); α=0.30, ε=0.93 als vorläufige Oberflächenannahmen |
| `legacy:reduzierter_aufbau:lehm:1` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | Lehmbau-Regeln: ρ=1600 kg/m³, λ=0.73 W/(m K), c=1000 J/(kg K); α=0.30, ε=0.93 als vorläufige Oberflächenannahmen |
| `legacy:reduzierter_aufbau:ziegel:0` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | ENVI-met database_withAGs_species.edb, MATERIAL – |
| `legacy:reduzierter_aufbau:ziegel:1` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | ENVI-met database_withAGs_species.edb, MATERIAL – |
| `palm:albedo_pars:1` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:10` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:11` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:12` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:13` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:14` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:15` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:16` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:17` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:18` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:19` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:2` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:20` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:21` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:22` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:23` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:24` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:25` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:26` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:27` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:28` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:29` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:3` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:30` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:31` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:32` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:33` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:34` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:35` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:36` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:37` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:38` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:39` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:4` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:40` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:41` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:42` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:5` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:6` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:7` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:8` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:9` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:12:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:12:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:12:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruendach:extensiv` | lai | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruendach:intensiv` | lai | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:1` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:2` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:3` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:4` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:5` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:6` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:7` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:1` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:10` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:11` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:12` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:13` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:14` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:15` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:2` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:3` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:4` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:5` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:6` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:7` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:8` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:9` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:1` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:2` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:3` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:4` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:5` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:6` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:stoff:bodenmatrix` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:stoff:wasser` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:1` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:10` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:11` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:12` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:13` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:14` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:15` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:16` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:17` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:18` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:2` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:3` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:4` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:5` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:6` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:7` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:8` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:9` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:1` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:2` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:3` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:4` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:5` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Abies` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Acer` | form, lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Acer platanoides), ausgewertet beim mittleren BHD 45.3 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform kugelig 44 %, eiförmig 38 % |
| `pflanze:palm:Acer` | kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Aesculus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ailanthus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Alnus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Amelanchier` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Betula` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Buxus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Calocedrus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Caragana` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Carpinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Carpinus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Carpinus betulus), ausgewertet beim mittleren BHD 41.1 cm aus Tab. 1 |
| `pflanze:palm:Carya` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Castanea` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Catalpa` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cedrus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Celtis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cercidiphyllum` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cercis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Chamaecyparis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cladrastis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cornus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Corylus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Corylus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Corylus colurna), ausgewertet beim mittleren BHD 39.3 cm aus Tab. 1 |
| `pflanze:palm:Cotinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Crataegus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cryptomeria` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cupressocyparis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cupressus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cydonia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Davidia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Default` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Elaeagnus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Euodia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Euonymus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Fagus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Fagus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Fagus sylvatica), ausgewertet beim mittleren BHD 65.7 cm aus Tab. 1 |
| `pflanze:palm:Fraxinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ginkgo` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Gleditsia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Gleditsia` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Gleditsia triacanthos), ausgewertet beim mittleren BHD 32.8 cm aus Tab. 1 |
| `pflanze:palm:Gymnocladus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Hippophae` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ilex` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Juglans` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Juniperus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Koelreuteria` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Laburnum` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Larix` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ligustrum` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Liquidambar` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Liriodendron` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Lonicera` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Magnolia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Malus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Metasequoia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Morus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ostrya` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Parrotia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Paulownia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Phellodendron` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Picea` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Platanus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Populus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Prunus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Prunus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Prunus avium), ausgewertet beim mittleren BHD 35.3 cm aus Tab. 1 |
| `pflanze:palm:Pseudotsuga` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ptelea` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pterocaria` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pterocarya` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pyrus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Quercus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Quercus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Quercus robur), ausgewertet beim mittleren BHD 54.6 cm aus Tab. 1 |
| `pflanze:palm:Rhamnus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Rhus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Robinia` | form, lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Robinia pseudoacacia), ausgewertet beim mittleren BHD 39.8 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform häufigste Klasse kugelig (38 %) |
| `pflanze:palm:Robinia` | kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Salix` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sambucus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sasa` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sequoiadendron` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sophora` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sorbus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Syringa` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Tamarix` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Taxodium` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Taxus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Thuja` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Tilia` | form, lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Tilia cordata), ausgewertet beim mittleren BHD 30.9 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform überwiegend eiförmig (83 %) |
| `pflanze:palm:Tilia` | kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Tsuga` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ulmus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Zelkova` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Zenobia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Bare_soil` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Brick_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet, wanddicke, TmaxLST, Ts_deg, Tstart, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Cobble_stone_2014a` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Concrete_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet, wanddicke, TmaxLST, Ts_deg, Tstart, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Dark_asphalt` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Grass_unmanaged` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Roofs(buildings)` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Walls` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Water` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Wood_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet, wanddicke, TmaxLST, Ts_deg, Tstart, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Bare_soil` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Brick_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, wanddicke, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Cobble_stone_2014a` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Concrete_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, wanddicke, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Dark_asphalt` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Grass_unmanaged` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Roofs(buildings)` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Walls` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Water` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Wood_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, wanddicke, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:0` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:1` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:2` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:5` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:6` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:7` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:99` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |

### Fehlende Werte und Normalisierungslücken

| Eintrag | Feld | Konkreter Grund |
| --- | --- | --- |
| `envimet:PLANT3D:–:variante:2` | Originalfeld LAD-Profile | Quellfeld enthält kein numerisches 1D-Profil; keine Voxelkrone daraus ableiten. |
| `envimet:PLANT3D:–:variante:2` | Originalfeld RAD-Profile | Quelleinheit 'relativ oder m²/m³*' ist für rad nicht eindeutig nach m2/m3 übersetzbar. |
| `envimet:PLANT3D:–:variante:2` | Originalfeld Season-Profile | Quelleinheit 'nicht in Quelle benannt' ist für saisonfaktoren nicht eindeutig nach 1 übersetzbar. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter. |
| `envimet:SOIL:–` | volumetrische_waermekapazitaet | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `envimet:SOIL:–` | waermeleitfaehigkeit | Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert. |
| `klimacheck:laufvorgaben` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:belagaufbau:1` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:10` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:11` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:12` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:13` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:14` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:15` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:2` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:3` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:4` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:5` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:6` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:7` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:8` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:9` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:csd:wertebereiche` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:1` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:2` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:3` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:4` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:5` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:6` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:7` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:land_surface_model_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:plant_canopy_model_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:radiation_model_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:urban_surface_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `solweig:port:Bare_soil` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Bare_soil` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Bare_soil` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Brick_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Cobble_stone_2014a` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Cobble_stone_2014a` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Cobble_stone_2014a` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Concrete_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Dark_asphalt` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Dark_asphalt` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Dark_asphalt` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Grass_unmanaged` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Grass_unmanaged` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Grass_unmanaged` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Roofs(buildings)` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Roofs(buildings)` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Roofs(buildings)` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Walls` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Walls` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Walls` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Water` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Water` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Water` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Wood_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:aufbau:Brick_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:port:aufbau:Concrete_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:port:aufbau:Wood_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:port:globale_vorgaben` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `solweig:processing:Bare_soil` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Bare_soil` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Brick_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Cobble_stone_2014a` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Cobble_stone_2014a` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Concrete_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Dark_asphalt` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Dark_asphalt` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Grass_unmanaged` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Grass_unmanaged` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Roofs(buildings)` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Roofs(buildings)` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Walls` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Walls` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Water` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Water` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Wood_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:aufbau:Brick_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:processing:aufbau:Concrete_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:processing:aufbau:Wood_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:processing:globale_vorgaben` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
