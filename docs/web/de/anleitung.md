# KlimaCheck Web – Anleitung

Stand 05.12.2026, Version 0.2.0. Kurzfassung: [Kurzanleitung](kurzanleitung.md).
Technischer Stand und Tests: [Softwarestand](../../../STATE.md#software). Alle Skripte mit Aufruf: [Werkzeuge](../../werkzeuge.md).
Fachliche Begründung des LES-Aufbaus: [Methode LES-Tagesgang](../../palm/methode-les-tagesgang.md).

## 1. Zweck und Grenzen

KlimaCheck Web ist die Oberfläche für den Vergleich von Schulhof-Szenarien mit dem
Stadtklimamodell PALM ([Maronga et al. 2020](../../literatur/literatur.md#maronga2020)).
Ein Szenario ist der Ist-Zustand eines Standorts plus eine Liste von Maßnahmen (Beläge,
Vegetation). Aus jedem Szenario wird ein PALM-Fall gebaut und gerechnet; die Oberfläche
zeigt Ergebnisse und Differenzen im Hof.

Vorrang haben Laufzeit und der **relative** Vergleich von Szenarien, nicht die absolute
Güte einzelner Werte (Projektentscheidung 11.11.2026). Der Antrieb ist ein synthetischer
Strahlungstag, keine Messung. Ergebnisse sind nicht gegen Messungen geprüft.

## 2. Start

Einmalig einrichten: auf einem neuen Rechner `bash install/installieren.sh` (PALM, PALM-meteo,
venv, Prüfung), auf einem Rechner mit PALM `bash install/04_klimacheck.sh`
([Installation](../../../install/README.md)). Das legt `<repo>/.venv` mit allen Paketen an und schreibt
`~/.config/klimacheck/umgebung.sh` mit allen Pfaden; `web/starten.sh` liest diese Datei, damit
`palmrun` auch ohne geladene PALM-Umgebung gefunden wird. Dann:

```bash
~/dev/klimacheck/web/starten.sh        # http://127.0.0.1:8008
```

**Im lokalen Netz (Client-Server).** PALM und der Webserver laufen auf dem Rechenrechner, der
Browser auf einem beliebigen Rechner im LAN. In `~/.config/klimacheck/umgebung.sh` die Zeile
`# export KC_HOST=0.0.0.0` einkommentieren (oder `KC_HOST=0.0.0.0 web/starten.sh`), im Firewall
Port 8008/tcp für das lokale Netz öffnen (`sudo ufw allow from 192.168.0.0/16 to any port 8008 proto tcp`,
Netz anpassen) und im Browser `http://klimacheck-server:8008` aufrufen. Beim ersten Aufruf fragt die Seite nach dem
Zugangsschlüssel `KC_ZUGANG` aus derselben Datei (`install/04_klimacheck.sh` erzeugt ihn und behält einen
vorhandenen); danach merkt sich der Browser die Anmeldung 30 Tage. Am Server selbst
(`http://127.0.0.1:8008`) braucht es keinen Schlüssel. Ohne Schlüssel startet `starten.sh` mit einer
anderen Adresse als 127.0.0.1 nicht. Alle Nutzer teilen einen Schlüssel und sehen dieselben Projekte;
die Verbindung ist unverschlüsseltes HTTP, also nur für ein vertrauenswürdiges lokales Netz. Auf einem
anderen Rechner heißt „Im Editor öffnen“ im Log „Herunterladen“. Ein neuer Schlüssel: Zeile `KC_ZUGANG`
in `umgebung.sh` ändern und den Server neu starten; alte Anmeldungen verfallen damit. Schritt für Schritt: [Netzbetrieb](netzbetrieb.md).

`starten.sh` nutzt immer die Repo-venv, auch wenn eine andere venv aktiv ist. Ordner
(Umgebungsvariablen, Vorgaben):

| Variable | Vorgabe | Inhalt |
| --- | --- | --- |
| `KC_DATEN` | `~/klimacheck_daten` | Wurzel des Datenordners ([Ablage](../../ablage.md)); die Ordner darunter gelten, solange ihre eigene Variable nicht gesetzt ist |
| `KC_PAKETE` | `$KC_DATEN/pakete` | Standortpakete (Altablage; Projekte unter `$KC_DATEN/projekte/<id>/paket`) |
| `KC_SZENARIEN` | `$KC_DATEN/szenarien` | Szenarien je Standort (Altablage; Projekte: `varianten/`); Meteo-Profile in `$KC_DATEN/gemeinsam/klima/meteo` |
| `KC_JOBS` | `$KC_PALM_ARBEIT/JOBS` | PALM-Jobordner |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Arbeitsordner von `palmrun` (mit `tmp/`) |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | venv mit `pmeteo` |
| `KC_PALM_CSD` | `~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd` | Baumgenerator von PALM |
| `KC_PROTOKOLL` | `$KC_DATEN/protokoll/web.jsonl` | Aktionsprotokoll |
| `KC_HOST` | `127.0.0.1` | Adresse des Webservers; `0.0.0.0` macht ihn im lokalen Netz erreichbar |
| `KC_PORT` | `8008` | Port des Webservers |
| `KC_ZUGANG` | (von `install/04_klimacheck.sh`) | Zugangsschlüssel für Browser auf anderen Rechnern |
| `KC_IMPRESSUM` | `~/.config/klimacheck/impressum.json` | Name, Web und Kontakt für die Fußzeile |

Impressum: `web/starten.sh --name "…" --web "…" --kontakt "…"` schreibt die drei Angaben in
`KC_IMPRESSUM` und zeigt sie in der Fußzeile; fehlende Angaben bleiben, wie sie in der Datei
stehen. Mit „Erweitert“ erscheint oben „Werkzeuge“: alle Werkzeuge aus
[docs/werkzeuge.md](../../werkzeuge.md) und die Standort-Rezepte mit kopierbaren Aufrufen, filterbar.
Die Seite startet nichts.

## 3. Aufbau der Oberfläche

- Die Kopfzeile bietet **Fall planen** für den Simulationsassistenten und **Lernpfad öffnen** für einen zugewiesenen Lernpfad. Unter **Admin → Lernpfade** lässt sich ein gespeicherter Pfad in der **Lernpfad-Vorschau** öffnen. **Erweitert** steht in der Kopfzeile, sofern das Profil das Umschalten erlaubt.
- Links in **Untersuchungsgebiet** oder **Schulhof** wählst du Standort bzw. Projekt und Szenario. Mit **+ Projekt** legst du ein
  Projekt am selben Standort an ([Standort und Projekt](../../ablage.md#standort-und-projekt)).
  Klappe **Szenario** oder **Maßnahmen** auf. Die Karte bleibt dabei verfügbar. Über **Ansicht** kannst du
  auch Ergebnisgrößen des gewählten Laufs auf dieser Karte anzeigen.
- In der Mitte öffnet **Simulation planen** die Spalte für Wetter, Recheneinstellungen und Läufe. **Assistent** öffnet das Fallformular. **Logs** sind mit Diagnosefreigabe verfügbar. Beim Zuklappen bleiben die Eingaben erhalten. Meldungen stehen am unteren Seitenrand.
- Rechts in **Ergebnisse** wählst du Lauf, Mittelwerte, Skala und Uhrzeit.
  Darunter stehen **Ausgewählte Simulation**
  (Vorgabe; drei Karten: gefühlte Hitze UTCI, wahlweise PT, Strahlung auf den Körper T_mrt,
  Oberflächentemperatur), **Simulationen vergleichen** (A gegen B) und **Maßnahmen vergleichen** (jede Variante
  als Unterschied zur Basis); in allen dreien **Messpunkte und Tagesgang**, bei „Simulationen vergleichen“ direkt
  unter der Tabelle der Mittelwerte, vor den Karten. Jede Ergebniskarte lässt sich mit Strg + Mausrad oder den
  Knöpfen oben rechts (−, +, ⟲) vergrößern; verschoben wird mit den Rollbalken. **⤢** öffnet die Karte in
  einem eigenen Fenster über der Seite: am Kopf verschieben, an der unteren rechten Ecke größer ziehen,
  ✕ oder Esc holt sie zurück. Mehrere Fenster nebeneinander (z. B. A, B und A − B) zeigen beim Überfahren
  dieselbe Stelle mit einem Kreis in allen Karten gleicher Form. Zoom, Ausschnitt und offene Fenster bleiben
  erhalten, wenn ein Messpunkt gesetzt oder die Uhrzeit gewechselt wird.

**Darstellung und Freigaben.** „Erweitert“ betrifft die Detailanzeige, nicht die Berechtigung.
Im einfachen Modus entfallen lange Erklärungstexte und Tooltips; die i-Grafiken bleiben zugänglich.
Auch Neubau, Abriss und Gebäudeänderungen können dort freigegeben sein. „Erweitert“ zeigt zusätzliche
Rechenfelder und Diagnosen, soweit das aktive Unterrichtsprofil sie erlaubt. Ob die Detailanzeige
wechselbar ist, legt das Profil fest. Freigegebene Benutzerwahlen bleiben im Browser gespeichert.
Der Link **Admin** in der Menüleiste führt zur gesondert passwortgeschützten Profilpflege.
[Unterrichtsprofile und Adminzugang](unterrichtsprofile.md) erklärt Auswahl, Rechte und Konfiguration.
Ohne bewusst aktivierte Einschränkung gilt zunächst das offene Profil mit dem bisherigen Funktionsumfang;
vorhandene Recheneinstellungen werden dadurch nicht zurückgesetzt.

**Felder ein- und ausklappen.** Die Spalte **Simulation planen** ist beim ersten Öffnen der Seite eingeklappt.
Mit **einklappen** verkleinerst du eine Spalte auf einen
schmalen Griff mit ihrem Namen. Ein Klick darauf klappt sie wieder auf. Die übrigen Spalten nutzen dann die ganze Breite, etwa die Bearbeitungskarte allein zum Abzeichnen
eines Plans. Eine Spalte bleibt immer sichtbar. Ziehe die Trennlinie zwischen den Spalten, um ihre
Breite zu ändern. Das geht auch bei eingeklapptem „Simulation planen“, wenn Karte und Ergebnisse
nebeneinander stehen. Ein Doppelklick setzt die Breiten der aktuellen Ansicht zurück. Der Browser
speichert die Breiten für beide Ansichten getrennt.

**Zoomen in „Untersuchungsgebiet“.** **+** und **−** über der Karte oder Strg + Mausrad (um die Mausposition)
vergrößern bis 800 %, **Ganz** zeigt wieder das ganze Gebiet. Verschoben wird mit den Rollbalken oder dem
Mausrad. Ein Plan wird beim Hineinzoomen in feinerer Auflösung nachgeladen (bis 16 Pixel je Zelle).

## 4. Standorte

Ein Standort ist ein Standortpaket nach [spec/standortpaket.md](../../../spec/standortpaket.md).

- **Legacy-Hof** (`legacy_hof_v08`): der synthetische Hof aus `legacy/klimacheck-v0.8`,
  erzeugt mit `validation/palm/legacy_standort.py`. Er liefert dieselben PALM-Felder wie der
  Treiber der bisherigen Testläufe (`kc_tag_v1` und folgende); das prüft
  `validation/palm/test_legacy_standort.py`.
- **Heliosschule** (`helios`): aus dem Helios-Import (LoD2, OSM, ALKIS, Baumkataster) über
  `site/standort.sh <standortordner> export` ([site/README.md](../../../site/README.md)). Untersuchungsgebiet = Hof
  (`hof_heliosschule.geojson`) plus 50 m; dynamisches Gebiet = umschließendes Rechteck des Hofs.

Die Karte zeigt nur das dynamische Gebiet. Um es legt der Fallbau homogene Rasenpuffer;
sie sind ausgeblendet. **Ansicht** wechselt zwischen Material, Herkunft (1 geprüft oder
festgelegt, 2 automatisch, 3 Fallback) und Gebäudehöhe. Der Mauszeiger zeigt Koordinate
(EPSG:25832), Material, Vegetation und Herkunft.

### Standort aus offenen Daten anlegen

Wähle unter **Modellbau → OpenData importieren** Hessen oder
Nordrhein-Westfalen und gib den Mittelpunkt in WGS84-Koordinaten ein. Die Breite und Länge in Metern bestimmen den Auswertekern.
Nach dem Quellenabruf prüft KlimaCheck das Paket und öffnet die Importbasis des
neuen Projekts. Prüfe danach Gebäude, Bodenbeläge und die Herkunft der Daten.
Der Landesadapter übernimmt DGM1-Höhen für Kern und kartierten Rand. In der Kartenabfrage
erscheinen sie als **Geländehöhe über NHN**.

Unter **Modellbau → OpenData-Import** stehen die gerasterten Kernmaße, die Fläche mit
Standardbelag in der Basis und der Abrufstatus je Ebene. Ein Abruf ohne Treffer,
ein fehlgeschlagener Abruf und ein gelieferter Datensatz mit ungeklärter
Vollständigkeit werden getrennt angezeigt. **Offene Belagszuweisungen anzeigen**
hebt die Freiflächen mit Standardbelag im ausgewählten Szenario orange hervor.
Die Legende nennt ihre Fläche. Du kannst diese Ansicht auch direkt unter
**Ansicht → Offene Belagszuweisungen** wählen. Nach einer Zuweisung fällt die
betroffene Fläche aus dieser Ansicht heraus. Unter **Herkunft** erscheint sie als
**im Szenario festgelegt**. Die Angabe bezeichnet die Zuweisung im Modell.
[Quellen und Modellannahmen](../../opendata-abruf.md)

Öffne **Importierte Objekte**, um OSM- oder ALKIS-Flächen und Baumpunkte im
Auswertekern einzublenden. Wähle in einem bearbeitbaren Szenario eine Ebene und
dann ein Objekt auf der Karte oder in der Liste. Die Eingaben stehen direkt unter
dem ausgewählten Objekt. Wähle für Flächen **Belag** oder **Bodenprofil**. Eine
Belagszuweisung wirkt auf Freiflächen. Gebäude, 3D-Vegetation und die bisherige
Bodenzuweisung bleiben erhalten. Bei einer Wasserfläche setzt PALM keinen
Bodentyp. Eine eigene Zuweisung unter **Bodenprofil** ändert den Unterboden von
Landzellen gezielt. KlimaCheck speichert die Geometrie und die Quellenkennung.

Für Ausschnitte im Kölner Suchraum lädt der Import das amtliche Baumkataster als
optionale Quelle. Die städtisch betreuten Einzelbäume im Auswertekern erreichst du
unter **Importierte Objekte → Baumkataster**. Gelieferte Höhe, Kronendurchmesser
und Stammdurchmesser stehen für die Übernahme bereit. Bei einer passenden Gattung
ergänzen die KlimaCheck-Bibliothek und die PALM-Gattungstabelle fehlende Maße und
LAI. Bei unbekannter Gattung kannst du ein **Kronenmodell** mit Höhe,
Kronenansatz, Radius und Dichte erfassen. Du kannst auch eine fachlich passende
PALM-Gattung oder ausdrücklich **Default** wählen. Dann gelten deren Modellwerte
für die fehlenden Angaben. Bäume ohne Quellpunkt ergänzt du über **Maßnahmen**
oder eine eigene georeferenzierte Vorlage. Eine erneute Zuweisung desselben
Quellpunkts aktualisiert den Baum im Szenario.

Für einen Baum ohne Katasterpunkt wähle im bearbeitbaren Szenario **Modellbau →
PALM-Baum aus DOM kartieren**. Ziehe auf der Karte vom Stamm bis zum Kronenrand.
Die Vorschau zeigt die geschätzte Höhe aus Oberflächenhöhe minus Geländehöhe
und den gezeichneten Kronendurchmesser. Wähle die Gattung und speichere mit
**PALM-Baum übernehmen**. Bei Bedarf schalte das Luftbild als Zeichenvorlage ein.
Das Werkzeug erscheint, wenn das Standortpaket aus dem OpenData-Import ein
vollständiges DOM1-Raster enthält.

Der automatische Stand heißt **Importbasis**. Lege unter **Szenario** eine
bearbeitbare Kopie an und prüfe die automatischen Zuweisungen, offene Beläge,
Bodenprofile und Bäume. Die Anzeige nennt die verbleibende Fläche mit
Standardbelag. Wähle unter **Modellbau** die Schaltfläche **Als Ist-Zustand bestätigen**, wenn du diesen Modellstand
als Bestand akzeptierst. Danach kannst du ihn als Vorlage für Maßnahmen kopieren.
Nach Änderungen an seiner Kartierung braucht der neue Stand eine neue
Bestätigung. Der ZIP-Export führt Datum und Prüfsumme der jeweils gültigen
Bestätigung mit.

### Modellbau

Das Beispiel führt von einem OpenData-Standort zu einem bestätigten Modell des Bestands.
Im Bereich **Modellbau** führen die Karten im Ablaufdiagramm direkt zu den Standortdaten,
zur Kartierung, zur Prüfung des Bestands und zum Simulationsassistenten.
Beim Öffnen ist **Standortdaten** markiert. Jeder Klick markiert die gewählte Station.

```text
OpenData-Import                 Zusätzliches GeoPackage
       ↓                                  ↓
Importbasis                     Vorlage im Projekt
       ↓                                  │
Bearbeitbare Kopie → Objekt auswählen ←───┘
                           ↓
                Belag oder Bodenprofil zuweisen
                oder Baum übernehmen
                           ↓
                    Modell auf Karte prüfen
                           ↓
                 Als Ist-Zustand bestätigen
                           ↓
                    Simulation planen
```

1. **Mit der Importbasis beginnen.** Prüfe Gelände, Gebäude und automatisch
   zugewiesene Beläge. Lege unter **Szenario** eine bearbeitbare Kopie an,
   zum Beispiel `bestand`.
2. **Vorlage auf der Karte anzeigen.** Öffne **Importierte Objekte**. Wähle
   etwa **Baumkataster**, wenn der Grundimport diese Ebene geliefert hat. Mit
   **GeoPackage laden** kannst du eine eigene Quelle ergänzen. Nach dem Laden
   zeigt die Ebene ihre Geometrien und füllt vorhandene Modellwerte beim
   Auswählen vor. Ein Katasterpunkt zeigt jetzt den Stammstandort als Vorlage.
   Die Baumkrone entsteht bei der Übernahme ins Szenario.
3. **Einen Baum übernehmen.** Wähle den Punkt und prüfe die angebotenen Maße.
   Wähle **PALM-Baum übernehmen** bei einer passenden Gattung oder **Baum
   übernehmen** für das Kronenmodell mit Höhe, Kronenansatz, Radius und Dichte.
   Wechsle zur Ansicht **Material**, um den Kronenumriss zu prüfen. Unter
   **Maßnahmen dieses Szenarios** siehst du den gespeicherten Baum. Aus einem
   Flächenobjekt übernimmst du über **Belag zuweisen** das Oberflächenmaterial
   oder über **Bodenprofil zuweisen** den Unterboden. Die Ansichten **Herkunft**
   und **Bodenprofile** zeigen die Zuweisungen auf der Karte.
   Wähle am Objekt die Zuweisungsart und **Zuweisung aufheben**, um eine
   falsche Zuordnung zu entfernen. Die Quellgeometrie steht weiter als Vorlage bereit.
4. **Bestand sichern.** Prüfe unter **Offene Belagszuweisungen** die verbleibenden
   Standardbeläge. Wähle unter **Modellbau** die Schaltfläche **Als Ist-Zustand
   bestätigen**. Lade anschließend unter **Szenario** das **Modellpaket mit Ursprungsdaten** herunter.
   Für eine geplante Maßnahme kannst du den bestätigten Bestand kopieren.
5. **Simulation planen.** Wähle auf der Karte den Bestand oder die gewünschte
   Variante. Öffne unter **Modellbau → Simulation planen** den Schritt **Modell**
   im Simulationsassistenten. Dort siehst du das gewählte Szenario und bei
   OpenData seinen Bestätigungsstand. Wähle anschließend Wetter und
   Rechenparameter für das Fallrezept.

### Eigene Geodaten laden

Der automatische Abruf beschränkt sich auf ausgewählte, robuste öffentliche
Quellen. Weitere kommunale und projektspezifische Bestände kommen als eigene
Vorlagen hinzu. So kannst du die Grundkarte gezielt mit örtlich erhobenen Daten
verfeinern.

1. Öffne ein eigenes Projekt mit realer Kartenlage und wähle **Modellbau → Importierte Objekte → GeoPackage laden**.
   Wähle die georeferenzierte `.gpkg`-Datei. Bei einem ZIP-Download entpacke zuerst die Datei.
   Unter **Angaben zur Quelle** kannst du Anbieter, Datenstand und Lizenz festhalten.
2. KlimaCheck projiziert die Ebenen in die Standortkarte und schneidet sie auf den
   Auswertekern zu. Wähle die Ebene und dann den Baum oder die Fläche aus. Linien
   dienen als Zeichenvorlage. Bei fehlendem Koordinatenbezug oder fehlender
   Überdeckung nennt der Import die betroffene Ebene.
3. Ergänze die Modellwerte am ausgewählten Objekt und bestätige die Zuweisung dort.
   Für Flächen füllt KlimaCheck gültige Felder `boden_code` und `boden_typ` voraus.
   Baumebenen können mit `hoehe_m`, `kronenansatz_m`, `kronenradius_m` oder
   `kronendurchmesser_m` und `dichteklasse` vorbelegt sein. Eine zustande gekommene
   Zuweisung speichert die Quellenkennung mit der Maßnahme.

Die Differenz aus digitalem Oberflächenmodell und digitalem Geländemodell liefert
Objekthöhen über Grund. Prüfe Baumkronen mit Luftbild und Gebäudeumrissen. Bei
abweichenden Aufnahmezeitpunkten können sich Bäume verändert haben. Halte die
Herkunft der daraus abgeleiteten Höhe in der Vorlage fest.

Unter **Szenario → Modellpaket mit Ursprungsdaten herunterladen** erhältst du ein ZIP
mit dem bearbeiteten Modell als NetCDF, der Szenario-JSON, dem Basispaket und den
verfügbaren eigenen Ursprungsdaten einschließlich hochgeladener GeoPackages.
`PRUEFSUMMEN.sha256` enthält den SHA‑256-Wert jeder Datei im ZIP. Im entpackten
Ordner kannst du sie mit `sha256sum --check PRUEFSUMMEN.sha256` prüfen.

### Bezugsquellen für Geodaten

| Gebiet | Woher kommen die Daten? |
| --- | --- |
| **Hessen, Frankfurt am Main** | Baumstandorte mit Art, Höhe, Kronendurchmesser und Pflanzjahr. Das Datenportal bietet einen CSV-Download. Für die Karte kann der Anbieter einen georeferenzierten Export bereitstellen. [Baumkataster OP](https://offenedaten.frankfurt.de/dcat/dataset/de-he-frankfurtam-baumkataster_op.html) |
| **Hessen, Marburg** | Der Fachdienst Stadtgrün ist Ansprechpartner für einen Baumkatasterauszug zum Projektgebiet. [Fachdienst Stadtgrün](https://verwaltungsportal.hessen.de/behoerde?org_id=L100001_360250916) |
| **Hessen, Bad Nauheim** | Das städtische WebGIS zeigt einzelne Obstbäume auf kommunalen Streuobstwiesen. Die Stadt ist Ansprechpartner für einen Dateiauszug. [Streuobstwiesen in Bad Nauheim](https://www.bad-nauheim.de/streuobstwiesen) |
| **Hessen, Rhein-Main und Nidda** | Die öffentliche Karte zeigt Streuobstflächen und Obstarten. Der CSV-Export ist berechtigten Nutzenden zugänglich. Nidda führt kommunale Streuobstbestände im Streuobst-Konzept. [Kataster Rhein-Main](https://mapview.region-frankfurt.de/maps/resources/apps/streuobstkataster/info.html) · [Nidda](https://www.nidda.de/leben/infrastruktur/klima-umwelt-wasser/umwelt/streuobstwiesen/streuobst-konzept/) |
| **Hessen, weitere Gemeinden** | Das HLNUG bietet kartierte Biotope einschließlich erfasster Streuobstbestände als Shapefile an. Oberflächenhöhen gibt es bei der Landesvermessung. [HLBK und Download](https://www.hlnug.de/themen/naturschutz/lebensraeume-und-biotopkartierungen/biotopkartierungen/hessische-lebensraum-und-biotopkartierung-hlbk-ab-2014) · [Oberflächenmodelle](https://hvbg.hessen.de/landesvermessung/geotopographie/3d-daten/digitale-oberflaechenmodelle) |
| **NRW, Köln** | Amtlicher WFS mit städtisch betreuten Einzelbäumen. KlimaCheck fragt ihn für Ausschnitte im Kölner Quellgebiet optional ab. [Baumkataster Stadt Köln](https://www.govdata.de/suche/daten/baumkataster-stadt-koln?ids=71a1e8f4-59f9-446e-9c79-d894631e494f) |
| **NRW, Niederrhein und Schwalmtal** | Gemeinsamer WFS unter anderem für Viersen, Bedburg-Hau, Emmerich, Issum, Moers und Xanten. Schwalmtal führt öffentliche Obstbäume mit Stamm- und Kronendurchmesser gesondert. [Baum-WFS am Niederrhein](https://data.gov.de/suche/daten/baume-stadt-viersen) · [Obstbäume Schwalmtal](https://data.gov.de/suche/daten/obstbaume-schwalmtalbb28f) |
| **NRW, Dortmund und Münster** | Dortmund bietet mehrere Downloadformate für städtische Bäume. Münster dokumentiert den Datenzugang im Open-Data-Katalog. [Dortmund](https://open-data.dortmund.de/explore/dataset/baumkataster/export/) · [Münster](https://www.govdata.de/suche/daten/digitales-baumkataster-munster?ids=a563b9ee-8564-471e-8c6e-449706fbc69f&ids=f312c8de-1c08-436a-8ee0-b27d740b9fa6) |
| **NRW, Wuppertal, Remscheid und Solingen** | Fernerkundlich abgeleitete Baumkronen und Stammpositionen. Die Metadaten verlinken GeoPackage-Downloads. [Kronenumringe Wuppertal](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-wuppertal) · [Kronenumringe Remscheid und Solingen](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-remscheid-und-solingen) |
| **NRW, landesweit** | Die öffentliche Streuobstkarte zeigt Bestände als Flächen. Das normalisierte Oberflächenmodell bietet Objekthöhen als GeoTIFF-Kacheln. [Streuobstkarte](https://streuobst.naturschutzinformationen.nrw.de/streuobst/de/karte) · [nDOM50-Kacheln](https://www.opengeodata.nrw.de/produkte/geobasis/hm/ndom50_tiff/ndom50_tiff/) |

Wenn eine Quelle einen Kartendienst oder eine Karte anbietet, bitte den Anbieter
um einen GeoPackage-Export mit Koordinatenbezugssystem für das Projektgebiet.
Gib bei Baumdaten an, ob Baumhöhe, Kronendurchmesser und Kronenansatz im Export
enthalten sein sollen.

Mit dem Werkzeug **Bodenprofil** zeichnest du den Unterboden einer Fläche bei bestehendem
Belag. Beim Zeichnen eines neuen Belags kannst du das **PALM-Bodenprofil darunter** im selben
Schritt wählen. PALM 25.10.1 bietet die Standardtypen grob, mittel, mittelfein, fein, sehr fein
und organisch. Der gewählte Typ gilt für die hydraulischen Bodeneigenschaften über die gesamte
Bodentiefe. **Bodenvorgabe des Belags** nimmt eine frühere Typwahl zurück. Die Kartenabfrage zeigt
den wirksamen Bodentyp. Die Anfangswerte für Temperatur und Feuchte gehören zu den Falleinstellungen.

Das Werkzeug öffnet **Ansicht → Bodenprofile**. Die Ansicht zeigt die PALM-Klassen farbig über der
Oberfläche. Ein dunkles Quadrat kennzeichnet ausdrückliche Zuweisungen im Szenario. Beim Heranzoomen
erscheint die Typnummer in der Rasterzelle. Die Kartenabfrage zeigt den Typ auch in der Übersicht.

Mit **Umgebung** oder **−** bei 100 % siehst du das gesamte vorhandene
Standortpaket. Die Linie markiert den bearbeitbaren Auswertekern. **Zum Auswertekern**,
**+** und **Ganz** öffnen wieder die Kernkarte. Der Wechsel der Kartenansicht,
die Wahl eines Kartierwerkzeugs oder einer Ebene unter **Importierte Objekte**
führt ebenfalls zurück zur Kernkarte.

## 5. Szenarien

- **Anlegen:** Name (1–24 Zeichen a–z, 0–9, _) und „Kopie von“ wählen. `ist` ist der
  unveränderte Standort und nimmt keine Maßnahmen an.
- **Speichern:** automatisch nach jeder Maßnahme als JSON-Datei
  `KC_SZENARIEN/<standort>/<name>.json`. Eine Maßnahme wird vorher auf den Standort
  angewendet; ungültige Maßnahmen (Baum auf Gebäude, fehlende Maße, unbekanntes Material)
  werden abgelehnt und nicht gespeichert.
- **Zurücknehmen:** „Letzte Maßnahme zurücknehmen“ unter „Maßnahmen“ entfernt die letzte Maßnahme.
- **Export / Import:** Export lädt die Maßnahmenliste als JSON herunter. Import legt aus einer
  solchen Datei ein neues Szenario an (Name aus dem Namensfeld, sonst aus dem Dateinamen) und
  prüft vorher alle Maßnahmen gegen den Standort.
- **Löschen:** benennt die Datei in `.geloescht` um; nichts wird endgültig gelöscht.
- **Beschreibung und Lernziel:** Unter dem Szenario stehen zwei Felder: was die Variante ändert
  und was man an ihr sehen soll (z. B. „Schatten senkt die gefühlte Temperatur, die Lufttemperatur
  kaum“). „Speichern“ legt beides in der Szenariodatei ab; Export und Import nehmen es mit. Das
  Lernziel steht danach bei der Simulation in der Ergebnisansicht.

## 6. Maßnahmen und Vegetation

Lagen und Maße in Metern. Das Werkzeug **Info** zeigt per Klick Koordinate, Belag (mit PALM-Typ),
Gebäudehöhe, Herkunft, Zellvegetation und Bäume in der Nähe samt Herkunft ihrer Werte. Zu jedem
Werkzeug erscheinen nur seine Eingabefelder.

Beläge aus dem Materialkatalog, darunter neben Pflaster, Asphalt, Beton, Rasen, Sand, Kies, Wasser
auch **Tartan**, **Kunstrasen** und **Tenne** (PALM-Belagstypen 13, 14, 15: „tartan (sports)“,
„artifical turf (sports)“, „clay (sports)“ in `land_surface_model_mod.f90`; die zugehörigen
Oberflächenparameter sind die von PALM). Der Knopf **i** neben „Material“ erklärt den gewählten Belag mit den Werten, die PALM für ihn nimmt
(Albedo, Wärmeleitung, Wärmespeicher, LAI), vergleicht Albedo und Wärmeeindringzahl √(λ·ρc) als Balken mit den
anderen und zeigt bei versiegelten Belägen den Schichtaufbau bis 3 m; Sand hat statt PALMs dunkler Vorgabe für
offenen Boden den PALM-Albedotyp „desert, sandy“ (0,43, Katalogfeld `palm_pars`, Festlegung 14.11.2026); die Tabelle steht in
der Hilfe unter „Beläge erklärt“. Beläge ändern das Material der Zellen, deren Mittelpunkt in der
Fläche liegt; Gebäude bleiben unverändert. Geänderte Zellen erhalten die Herkunft 1
(festgelegt).

Unter den Werkzeugen steht eine Zeile **Erklärungen** mit Knöpfen **i** für Belag, Vegetation, Baum, PALM-Baum,
Begrünung und Gebäude; dieselben Knöpfe stehen bei den Eingabefeldern des jeweiligen Werkzeugs. Sie öffnen Text
und Schemazeichnung (Hilfe: „Größen und Gebäude erklärt“).

Vegetation gibt es in drei Stufen, die sich mischen lassen. Das Bearbeitungsformat ist von
PALM unabhängig; die Übersetzung in die PALM-Felder Blattflächendichte (LAD) und
Astflächendichte (BAD) macht allein `core/klimacheck_core/vegetation.py`.

| Stufe | Werkzeug | Eingaben | Übersetzung nach PALM |
| --- | --- | --- | --- |
| 1 einfach | Vegetation malen | Baumzellen, Hecke oder entfernen; Höhe; Pinselradius | Legacy-Regel: Baum LAD 1,0 m²/m³ von 40 % der Höhe bis zur Höhe, Hecke 2,0 m²/m³ vom Boden bis zur Höhe (Annahmen ohne Messgrundlage) |
| 2 mittel | Parameterbaum | Höhe, Kronenansatz, Kronenradius, Dichteklasse | Rotationsellipsoid, LAD aus der Dichteklasse des Materialkatalogs (Annahme) |
| 3 ernsthaft | PALM-Baum | Gattung; optional Höhe, Kronendurchmesser, LAI | Baumgenerator von palm_csd ([palm_csd](../../literatur/literatur.md#palm_csd_25_10)) |

**PALM-Baum.** PALM selbst kennt keine Baumobjekte; es liest LAD und BAD aus dem statischen
Treiber. Diese Felder erzeugt der zu PALM gehörende Generator palm_csd aus Einzelbaumdaten:
Höhe, Kronendurchmesser, Stammdurchmesser, Kronenform (Ellipsoid, Zylinder, Kegel,
umgekehrter Kegel, Paraboloid, umgekehrtes Paraboloid) und LAI
([Heldens et al. 2020](../../literatur/literatur.md#heldens2020)). Das vertikale LAD-Profil
folgt [Lalic und Mihailovic 2004](../../literatur/literatur.md#lalic2004), normiert auf den LAI;
für flächige Vegetation kennt palm_csd zusätzlich das Profil nach
[Markkanen et al. 2003](../../literatur/literatur.md#markkanen2003). Fehlende Werte kommen in
dieser Reihenfolge aus: Maßnahme, projekteigene Baumbibliothek
(Literaturwerte je Gattung in der Materialdatenbank `core/klimacheck_core/materialdatenbank.json`), Vorgabetabelle
von palm_csd (`tree_defaults.csv`; Kronendurchmesser, Höhe und Stammdurchmesser dort aus der
Berliner Baumstatistik, LAI, Kronenverhältnis und Profilparameter als „missing“ markiert).
Woher jeder Wert stammt, steht im Fallbericht (`palm_baeume`, Feld `herkunft`). palm_csd
wird zur Laufzeit aus der PALM-Installation geladen und ist nicht Teil des Repositorys
(GPLv3). Die aus ENVI-met importierten Pflanzendaten der Legacy-Version werden nicht
verwendet.

Bäume ohne vollständige Maße (z. B. aus dem Baumkataster ohne Kronenansatz) werden orange
gestrichelt gezeigt und nicht ergänzt. Der Fallbau bricht dann ab, außer „unvollständige
Bäume weglassen“ ist gesetzt; die weggelassenen Bäume stehen im Fallbericht.

### Gebäude: Neubau, Abriss, Gebäude ändern

- **Neubau:** Form wählen, dann ein Rechteck ziehen oder den Grundriss als **Polygon** klicken
  (Ecken nacheinander, Doppelklick schließt, Esc verwirft). Dazu Höhe in m, Gebäudetyp und, wenn das
  Standortpaket eigene Materialsätze hat (z. B. Steinmühle, Liebig aus ENVI-met), Wand- und
  Dachmaterial. Alle Zellen, deren Mittelpunkt in der Fläche liegt, werden Gebäude; Zellvegetation,
  Begrünung und Bäume mit Stamm in der Fläche entfallen (die Liste der Maßnahmen nennt sie).
- **Abriss:** Fläche ziehen oder klicken; Gebäudezellen darin werden Boden mit dem gewählten Belag.
- **Gebäude ändern:** Höhe, Gebäudetyp oder Material eintragen und auf ein Gebäude klicken; geändert
  wird das ganze zusammenhängende Gebäude (wie PALM es nummeriert). Leere Felder bleiben.
- **Gebäudetyp** ist der Gebäudetyp von PALM, `building_type` 1–6 (Wohn- oder Bürogebäude nach
  Baujahr, `urban_surface_mod.f90`); er legt Wandaufbau, Fensteranteil, Albedo und Innenraumwerte
  fest. Vorgabe des Katalogs ist 5 (Büro 1951–2000), Schulen passen am ehesten zu Büro.
- Ein Neubau oder Aufstocken über die bisherige höchste Oberkante erhöht h_max und damit das Gitter
  aller Simulationen des Standorts; ältere Fälle markiert die Tabelle dann mit „≠h_max“.
- **Belag** und **Bodenprofil** bieten unter **Form** Rechteck, Polygon und Kreis. Info zeigt bei Gebäuden Höhe,
  Typ und Material. Der Knopf **i** neben dem Gebäudetyp erklärt, was Höhe, Typ und Material bewirken.

### Fassaden- und Dachbegrünung

**Fassade begrünen** und **Dach begrünen**: über Gebäude ziehen (Rechteck), Anteil in Prozent,
bei der Fassade die Geschosse (alle, Erdgeschoss, Obergeschosse), beim Dach die Art (extensiv:
flach, LAI 2; intensiv: Dachgarten, LAI 4; Werte aus PALM). 0 % entfernt die Begrünung. Die Karte
zeigt Gründächer grün gefüllt und begrünte Fassaden mit grünem Rand; die Info nennt die Anteile.
Übersetzung nach PALM: `building_fraction` je Gebäudesäule, Wand + Fenster + Grün = 1, Fenster
nach Gebäudetyp, Fassadengrün höchstens 1 − Fensteranteil
([Begrünung](../../palm/begruenung.md)). In PALM gilt die Fassadenbegrünung für alle Wände der Säule.

### Schulhof am Luftbild kartieren

1. Klicke unter **Untersuchungsgebiet** auf **Leeres Projekt**. Gib eine Projektkennung, einen
   Titel und den Schulhofmittelpunkt in WGS84-Dezimalgrad ein. Der Breitengrad steht im ersten
   Koordinatenfeld, der Längengrad im zweiten. Komma und Punkt sind als Dezimalzeichen möglich.
2. Gib die volle Breite von West nach Ost und die volle Länge von Süd nach Nord in Metern ein.
   Die Standardausdehnung ist 100 × 100 m. Jede Seite kann 10 bis 500 m lang sein. KlimaCheck
   legt das 1-m-Raster symmetrisch um den Mittelpunkt.
3. Klicke auf **Projekt anlegen**. KlimaCheck öffnet das Szenario **kartierung** und lädt das
   amtliche Luftbild im Hintergrund. Die vorhandenen Dienste decken Hessen und NRW ab.
   **Luftbild** schaltet die Vorlage um. Mit **Deckkraft** siehst du Raster und Bild gleichzeitig.
4. Öffne **Maßnahmen**. Zeichne einen Gebäudegrundriss mit **Neubau**, befestigte Flächen mit
   **Belag** und erkennbare Bäume mit **Baum** oder **PALM-Baum**. Die Werkzeuge richten
   sich nach dem Profil. Dokumentiere die Herkunft oder Schätzung von Gebäudehöhen und Baummaßen.
5. Öffne unter **Modellbau** den **Lernpfad Schulhof**. Prüfe das Gebiet, die Bildquelle und die
   eingezeichneten Objekte. Unter **Lernnotiz herunterladen** sicherst du deine Beobachtungen.
   Die Kartierung kannst du zusätzlich unter **Szenario → Export** als JSON sichern.

Das Ausgangsraster verwendet ebenes Gelände und kurzen Rasen über mittlerem Boden als
Modellvorgaben. Flächen mit dieser Vorgabe sind als Fallback gekennzeichnet. Die
Luftbildquelle erscheint unter der Karte. Die Digitalisierungen werden im Szenario
gespeichert. Ein Projekt aus einem persönlichen Zugang gehört diesem Zugang und beginnt
mit **Freigabe → keine**.

### Plan als Vorlage

Ein georeferenzierter Plan (Pflanz-, Pflaster- oder Bebauungsplan) lässt sich unter die Bearbeitungskarte
legen und abzeichnen. Er ist **nur Zeichenvorlage**: In die Simulation gehen allein die Maßnahmen ein, die man
mit den Werkzeugen setzt und die in der Szenario-JSON stehen.

Für eine schnelle Kontrolle oder zum Nachdigitalisieren klicke oberhalb der Karte auf **Luftbild**
und stelle die **Deckkraft** ein. KlimaCheck lädt erst beim Klick im Hintergrund den aktuellen Ausschnitt über
die amtlichen Farbluftbilddienste für [Hessen](../../../site/gemeinsam/laender/he.json) und
[Nordrhein-Westfalen](../../../site/gemeinsam/laender/nrw.json) ab. Der Bildstand hängt vom Dienst
und vom Ort ab. Die Quelle steht unter der Karte. Ein weiterer Klick blendet das Bild aus.
Beim Abruf erhält der jeweilige Dienst die Koordinaten des Ausschnitts. KlimaCheck hält den Ausschnitt
bis zu einem Tag im Arbeitsspeicher und verwendet ihn beim erneuten Einblenden wieder.

Beim synthetischen Legacy-Hof und beim fiktiven Beispielschulhof zeigt die Karte den Hinweis
**Fiktiver Kartenbezug** und deaktiviert **Luftbild**. Die Lage dient als Bezug für das Modell.
Ein passender Modelllageplan lässt sich über **Overlay wählen** als GeoTIFF hochladen und anzeigen.

1. **Georeferenzieren in QGIS** (Layer › Georeferenzierer): Plan oder Foto laden, Passpunkte an eindeutige
   Stellen setzen (Gebäudeecken, Flurstücksgrenzen aus ALKIS, Bordsteinecken), Ziel-KBS des Standorts wählen
   (meist EPSG:25832), bei schräg fotografierten oder gefalteten Plänen Thin Plate Spline, Ausgabe GeoTIFF.
   Ein georeferenziertes PDF (GeoPDF) öffnet QGIS ohne Passpunkte; Exportieren › Speichern unter › GeoTIFF.
2. **Hochladen:** in „Untersuchungsgebiet“ **Overlay wählen** öffnen, **Plan hochladen** anklicken und das GeoTIFF wählen. Der Server prüft
   Koordinatensystem und Lage (der Plan muss das Gebiet wenigstens teilweise überdecken) und legt es mit
   Herkunft ab: `projekte/<p>/eingaben/planung/<name>.tif`, dazu `<name>.herkunft.json` (Originalname, Zeit,
   Prüfsumme, KBS, Überdeckung) und eine Zeile in `PRUEFSUMMEN.sha256`. Planverfasser und Planstand bitte in
   `HERKUNFT.md` desselben Ordners nachtragen; ins Daten-git trägt man den Plan selbst ein. Abgelegte Pläne
   werden nie überschrieben: Eine geänderte Datei unter belegtem Namen wird `<name>_2`, `_3` …, eine schon
   vorhandene (gleiche Prüfsumme) wird nicht noch einmal abgelegt.
3. **Anzeigen:** unter **Overlay wählen** einen **Gespeicherten Plan** auswählen und die **Deckkraft** einstellen. Mit **Keiner** blendest du den Plan aus. Der Server rechnet den Plan auf das (gedrehte)
   Modellgitter um, andere KBS werden umprojiziert. Bäume, PALM-Bäume und das gerade gezeichnete Polygon
   liegen darüber; in den Ergebnisansichten und bei Schatten wird der Plan nicht gezeigt.
4. **Abzeichnen** mit den vorhandenen Werkzeugen: PALM-Baum je Gattung per Klick, Belag als Polygon,
   Vegetation malen. Die Prüfung der Maßnahmen meldet wie immer, wenn ein Baum auf einem Gebäude landet.

Nur Standorte im Datenordner (`projekte/<p>/`) haben Pläne. Passpunkte im Browser setzen geht nicht; dafür
bleibt QGIS das Werkzeug.

### Schatten und Sonnenstunden

Schatten und Sonnenstunden kommen aus dem PALM-Lauf, nicht aus einer eigenen Rechnung der Oberfläche
(Festlegung 05.12.2026, [DECISIONS](../../../DECISIONS.md)). Sie stehen nach dem Lauf unter **Ergebnisse** als
**Direkte Sonnenstrahlung (W/m²)**, **Direkte Sonne (%)** und **Sonnenstunden (h)**; Herkunft und Grenzen in
der [Tabelle der Ergebnisgrößen](#laden-und-vergleichen). Dafür braucht der Fall die Ausgabe
`rtm_rad_inswdir_up`; Fallrezepte ab `8de62fd` schreiben sie.

## 7. Wetter (Meteo-Profil)

Der Antrieb folgt dem Konzept des Simple Forcing in ENVI-met: Lufttemperatur und relative
Feuchte laufen linear zwischen Minimum und Maximum zu festen Uhrzeiten, der Wind ist fest
(Umsetzung und Profilaufbau: [Methode, Abschnitt 4](../../palm/methode-les-tagesgang.md#4-antrieb)).
Über einem Standardmorgenprofil wächst eine Mischungsschicht, deren Höhe nach der
Paketmethode bestimmt wird ([Holzworth 1964](../../literatur/literatur.md#holzworth1964)); der
Wind folgt einem logarithmischen Profil durch 10 m mit der Rauigkeit z0.

| Feld | `heisser_tag` | Bedeutung |
| --- | --- | --- |
| Tmin, um h | 21 °C, 5 Uhr | Tagesminimum der Lufttemperatur, Ortszeit |
| Tmax, um h | 35 °C, 16 Uhr | Tagesmaximum |
| rH min, um h | 43 %, 16 Uhr | Minimum der relativen Feuchte |
| rH max, um h | 75 %, 4 Uhr | Maximum |
| Wind 10 m | 2 m/s | Windgeschwindigkeit in 10 m; 0 = windstill (LES dabei noch ungetestet, siehe unten) |
| aus ° | 180 | Herkunftsrichtung (180 = Süd, 90 = Ost; Festlegung 11.11.2026) |
| z0 | 0,1 m | Rauigkeitslänge für das Windprofil |
| Wasser °C | leer | Wassertemperatur der Wasserflächen; leer = Standortwert `wasser_t` des Basismodells, bei gemessenem Antrieb gilt das Tagesmittel der Messreihe, sonst die Annahme nach Jahreszeit (Winter 4, Frühjahr 9,85, Sommer 19, Herbst 14,43 °C). Der Simulationsassistent belegt das Feld „Wassertemperatur“ mit dieser Annahme vor; eigene Werte gehen vor. |

`heisser_tag` ist fest. Eigene Profile: Felder ändern, Namen eintragen, „Als Profil
speichern“ (Datei `$KC_DATEN/gemeinsam/klima/meteo/<name>.json`). Der Himmel ist immer wolkenlos
(Clear-Sky-Strahlung in PALM).

**Messreihen.** Unter „Wetter“ stehen in der Gruppe „Messreihen (gemessen)“ alle mit
`site/gemeinsam/scripts/antrieb_bauen.py` gebauten Reihen der Projekte (`<projekt>/klima/**/<name>_protokoll.json`,
ohne `.sicherung/`): gemessene Stundenwerte einer Station mit DWD-Strahlung und -Druck. Die Zeile darunter nennt
Zeitraum, Station, DWD-Station, ob die Strahlung gemessen ist, und die Herkunftsdatei (`HERKUNFT.md`). Mit einer
Messreihe entfallen die Felder des Idealtags; der Tag muss in der Reihe liegen und wird darauf begrenzt. „Tagesgang“
zeigt die gemessenen Werte des Tags (Temperatur, Feuchte, Globalstrahlung). Die Reihe wird beim Anlegen des Falls
in den Jobordner kopiert (eingefroren), für einzelne Läufe wie im Batch. Neue Messreihen entstehen nur auf der
Kommandozeile mit `antrieb_bauen.py`, weil dort Stationsexport, DWD-Abruf und Herkunftsangaben zusammenkommen
([Werkzeuge](../../werkzeuge.md)). Der Browser schickt nur die Kennung der Reihe (Pfad relativ zum Datenordner), der
Server nimmt nur gebaute Reihen an. Auch mit `reihe_bauen.py` aus einem Testreferenzjahr oder einer eigenen CSV
gebaute Reihen erscheinen hier.

**Kalender.** Bei einer Gesamtreihe (ein ganzes Testreferenzjahr, `reihe_bauen.py … --ganz`) zeigt „Kalender“ die
Monate: Farbe nach Herkunft (TRY olivgelb, Messung grün), grau = für einen Fall nicht nutzbar, fett rot = Tmax ab
30 °C. Ein Klick wählt den Tag. Der Fall nimmt nur diesen Tag mit Vortag und Folgetag und mittelt die feste
Richtung für PALM über diesen Tag ([Antrieb, 4.10](../../palm/antrieb-wege.md#410-gesamtreihe-und-kalender)).
**Mindestwind m/s** gilt nur für den Fall; die Reihe bleibt, wie sie ist.

**Schwacher Wind.** Die Zeile unter einer Messreihe sagt, in wie vielen Stunden der Wind auf den Mindestwind
angehoben wurde und welche feste Richtung PALM bekommt. Der Mindestwind (Vorgabe 2 m/s) macht den Tag windiger als
gemessen, an heißen, stillen Tagen oft in den meisten Stunden. Reihen ohne Anhebung entstehen mit
`reihe_bauen.py … --wind-min 0`, Idealtage mit „Wind 10 m“ = 0. Der Oberflächenmodus rechnet damit ohne
Weiteres; ob die LES mit Offline-Nesting bei Windstille stabil läuft, wird erst geprüft
([Antrieb, Abschnitt 4.9](../../palm/antrieb-wege.md#49-schwachwind-und-windstille)).

## 8. Simulation vorbereiten

**Fallrezept erstellen und prüfen** reserviert einen neuen Jobordner `KC_JOBS/<fall>`
und friert die Auswahl ein. Das vollständige Rezept lässt sich aufklappen und als
JSON herunterladen. **Nur Eingaben bauen** erzeugt daraus die Modelldateien;
**Mit diesem Rezept starten** baut sie und reiht den Fall in die Warteschlange ein ([Laufverwaltung](../../laufverwaltung.md)).
Bei belegtem Rechner wartet der Start auf freie Kerne und Arbeitsspeicher.
Fallnamen: `kc_<standort>_<szenario>[_ofl]_v<version>_<n>`, z. B. `kc_liebig_ist_ofl_v0_2_0_1`; ein bestehender Ordner wird nie
überschrieben.

- **Modus LES:** 24 h Vorlauf der Oberflächen (PALM-Spinup), danach Grobstruktursimulation
  der Strömung im LES-Fenster. Ränder über Offline-Nesting mit dynamischem Treiber aus
  PALM-meteo ([Kadasch et al. 2021](../../literatur/literatur.md#kadasch2021)), Turbulenz am
  Einströmrand aus dem synthetischen Turbulenzgenerator. Ergebnisse: Θ, Wind, Oberflächen und
  BIO (T_mrt, UTCI; [Fröhlich und Matzarakis 2020](../../literatur/literatur.md#froehlich2020palm)).
- **Modus Oberfläche:** nur der Vorlauf, er endet am Fensterende; Ausgabe je Ausgabeintervall
  (Vorgabe 1 h) während des Vorlaufs. Keine aufgelöste Strömung, kein dynamischer Treiber (kein pmeteo).
  Die Luft wird nur in den Zellen über Oberflächen vorgegeben, als Mittel + Amplitude ·
  cos(Zenitwinkel), um 1 h verzögert (PALM `time_integration_spinup.f90`); der Wind ist überall
  gleich. BIO rechnet PALM im Vorlauf nicht. T_mrt
  kommt aus dem Strahlungsmodell, das im Vorlauf läuft (`radiation_interaction` in
  `time_integration_spinup.f90`): 3D-Ausgabe `rtm_mrt` auf einer MRT-Ebene in Höhe der BIO-Zelle
  (1,1 m über Grund, wie `bio_init`). UTCI wird nachträglich berechnet: Polynom nach
  [Bröde et al. 2012](../../literatur/literatur.md#broede2012) über pythermalcomfort
  ([Tartarini und Schiavon 2020](../../literatur/literatur.md#tartarini2020)), mit der vorgegebenen
  Luft (unterste Höhe), dem Mischungsverhältnis, T_mrt und dem **10-m-Wind des Meteo-Profils**
  (fest). Weil Luft und Wind im Hof praktisch gleich sind, kommen die räumlichen Unterschiede fast
  nur aus T_mrt. Die Werte beschreiben die Modellbelastung unter der vorgegebenen
  Luft und dem vorgegebenen Wind; ihre Übereinstimmung mit einer realen Messsituation
  ist gesondert nachzuweisen. Auch Szenariodifferenzen sind nicht automatisch empirisch
  abgesichert. PALM-BIO in der LES rechnet den Wind dagegen aus dem lokalen Wind auf 10 m hoch;
  UTCI aus beiden Modi ist deshalb nicht direkt vergleichbar. Er ist schnell (Größenordnung Minuten) und eignet sich für Oberflächentemperaturen;
  er stellt den Austausch anders dar als die LES (siehe [Methode](../../palm/methode-les-tagesgang.md),
  Vergleich Oberflächenmodus gegen LES).
- **Fenster „Sonnenhöhe über 30°“** (Vorgabe): mit der Sonnenformel von PALM berechnet und auf
  volle Stunden gerundet; Köln, 20. Juli: 9–18 Uhr. Sonst gelten „von–bis“.
- **Puffer:** homogener Rasen um das dynamische Gebiet, stufenlos als Faktor · h_max (Schieber,
  1 bis 6): luv Faktor · h_max, lee das Doppelte, seitlich die Hälfte. **Vorgabe 2** (Festlegung
  14.11.2026): Mit Faktor 2 lief die LES stabil, unter anderem `kb_d_r180_ist_les` über 459
  LES-Minuten (12.–13.11.2026, [Burntest](../../palm/burntest.md)), und sie ist schneller als mit 5 (etwa
  1,6 statt 2,1 min Wandzeit je LES-Minute auf dem Legacy-Hof). Mit dem Standortpaket des
  Legacy-Hofs brach die LES mit Stufe 1 (luv 1, lee 1, seitlich 0,5) im ersten Schritt ab und lief
  mit Stufe 3 (= Faktor 5, `kc_legacyho_ist_les_5`, 11.11.2026); von dort stammt die frühere Vorgabe 5. Ein kleinster Faktor wird bewusst nicht
  bestimmt: Er hängt von der Modellkonfiguration und der Anströmrichtung ab. Der Puffer richtet
  sich nach der Windrichtung des Meteo-Profils (luv = Anströmseite); beim heißen Tag kommt der
  Wind aus Süden (180°, seit 11.11.2026; vorher Osten, 90°), also luv im Süden, lee im Norden.
  Südwest (225°) wäre ebenso realistisch, macht aber Süd und West zu Anströmseiten und das Gebiet
  in beiden Richtungen groß (etwa doppelte Laufzeit). Die Laufzeit wächst etwa mit der Fläche (Faktor 5: 328 × 176 statt 136 × 120
  Zellen bei Stufe 1).
- **h_max und Gitter:** h_max ist die höchste Oberkante (Gebäude, alle Vegetationsstufen)
  **über alle Szenarien des Standorts**; alle Fälle bekommen damit dasselbe Gitter. 1 m bis
  h_max + 5 m, darüber gestreckt bis 4 m, Gesamthöhe mindestens 7,5 · h_max
  ([Zheng et al. 2021](../../literatur/literatur.md#zheng2021les)). Kommt später eine höhere
  Maßnahme dazu, weichen ältere Fälle ab; die Falltabelle markiert sie mit „≠h_max“.
- **winddamp:** Dämpfung des Randwinds unter 7 m in PALM-meteo; im Hof ohne nachweisbare
  Wirkung, daher standardmäßig aus.
- **Umgebung m:** Ring echter Umgebung um den Hof (Nachbargebäude, Flächen), den PALM mitrechnet,
  damit er Schatten wirft und den Wind umlenkt; ausgewertet wird nur der Hof. Nur so weit, wie das
  Standortpaket reicht. Faustregel für Sonne über 30°: Ost und West bis 1,7 × Nachbarhöhe, Süd
  0,6 ×, Nord fast nichts ([Schattenkontext](../../palm/schattenkontext.md)). Größer = langsamer.
- **Transpiration:** Verdunstungskühlung der Baumkronen in PALM (`plant_canopy_transpiration`),
  standardmäßig an (externe Prüfung E7). Ausschalten nur zur Diagnose; die Kronen geben dann
  ihre aufgenommene Energie nur als fühlbare Wärme ab.

Im Jobordner liegen danach `INPUT/<fall>_static`, `INPUT/<fall>_p3d`, `<fall>.yaml`
(nur LES), `<fall>_kern.npy`, `<fall>_fall.json` (Zusammenfassung mit Meteo-Profil, Modus,
Gitter, Puffern, Vegetationsbericht), `<fall>_antrieb.json`, bei Szenarien
`<fall>_szenario.json` und `fall_bauen.log`.

### Standardfall und Ausgabeumfang

Unter **Rechenart** wählst du einen **Standardfall**. Er stellt Rechenart, Ausgabeumfang und
Ausgabeintervall passend zur Fragestellung ein ([ADR 0006](../../adr/0006-palm-konfiguration-und-ausgabekatalog.md)):

| Standardfall | Rechenart | Ausgabe | Wählbar | Besonderheit |
| --- | --- | --- | --- | --- |
| Schülerlabor | Oberfläche | minimal, stündlich | Unterricht, Forschung | keine |
| Klimaanpassung Stadt | LES, volle Physik | standard, stündlich | Unterricht, Forschung | Pflanzenmodell nur, wenn der Standort Kronen hat |
| Bestandsklima Wald | LES, volle Physik | standard, stündlich | Forschung | Bodenfeuchte als acht Schichtwerte im PALM-Expertenmodus (Pflicht); ohne Kronen bricht der Fallbau ab |
| Experte | frei | frei | Forschung | alle Einstellungen im PALM-Expertenmodus |

„Volle Physik“ heißt: Offline-Nesting mit Turbulenzgenerator, Strahlung mit Reflexionen,
Land- und Stadtoberfläche, Pflanzenmodell mit Transpiration und Biometeorologie; ohne
Wolkenphysik und Regen. Eigene Werte im PALM-Expertenmodus gehen den Vorgaben vor; nach dem Bau
stehen alle Werte im Fallrezept.

Der **Ausgabeumfang** (`output_level`) legt fest, was PALM speichert:
**minimal** (Oberflächenmodus und RANS) speichert Oberflächen, 2-m- und 10-m-Werte,
Strahlungstemperatur und Schatten. **standard** (LES) speichert zusätzlich Strömung und Thermik
in 3D, die volle Vegetation, Hitzegrößen, den Boden und jede Boden-, Dach- und Wandfläche über
das Oberflächenmodul. **all** (LES) speichert alles, was PALM mit der Modellkonfiguration ausgeben
kann, mit deutlich mehr Speicher. Ohne Kronen entfallen die Größen des Pflanzenmodells; das
steht im Bauprotokoll und im Einzelbericht. Der Einzelbericht nennt außerdem, dass PALM die
Transpiration der Kronen mit fester Bodenfeuchte rechnet ([Eigene Physik](../../palm/eigene-physik.md), Abschnitt 7).

### PALM-Parameter für Forschungsläufe

Wenn die Administration deinen Zugang freigegeben hat, setze oben **Erweitert**
und dann das Häkchen **PALM-Expertenmodus (experimentell)**.
Der Assistent öffnet die Recheneinstellungen. Admins sehen das Häkchen im eigenen Zugang.
Wähle zuerst die Rechenart. Die kleine **i**-Schaltfläche neben einer
Feldbeschriftung öffnet die Erklärung. Sie steht bei Wetter- und Rechenfeldern
sowie unter **PALM-Parameter im Detail** zur Verfügung.

**RANS (TKE-l, experimentell)** ist für kurze Strömungsversuche gedacht.
Die Rechnung verwendet konstante Anfangsprofile und periodische Seitenränder.
Wenn du die Dauer offenlässt, berechnet PALM 15 Minuten Strömung nach dem
Oberflächenvorlauf. Die Eingabeübersicht zeigt die verwendeten Werte.

Hier lassen sich Gitter, LES-Numerik, Vorlauf, Ausgabeabstände und ausgewählte
Parameter für Boden, Strahlung und Vegetation festlegen. Leere Felder verwenden
die Vorgabe des Fallbauers. Beim Speichern entsteht ein Fallrezept mit den
gewählten Werten. Der Oberflächenvorlauf wirkt auf Boden und Oberflächen.
Die atmosphärische Einlaufphase verschiebt die Ausgabe der LES. Mit **Nur Eingaben
bauen** erscheint am Rezept die Tabelle **Erzeugte PALM-Eingabewerte**.

## 9. Simulation starten und verfolgen

Die Tabelle „Simulationen dieses Standorts“ zeigt je Simulation Szenario, Bauzeit, Art, Status und
Aktionen, die neueste oben: **Starten** bzw. **Neu starten**, **Profile** (die stündlichen Randprofile von Θ, q und
Wind bis zum Modelloberrand, wie sie an PALM-meteo gehen, als Grafik oder Tabelle), **Log**
(erweitert), bei abgebrochenen Läufen **Warum?** (die Fehlerzeilen aus dem PALM-Log im
Statusfeld), bei abgelegten Läufen **Bericht** (der Laufbericht im neuen Browsertab: Steckbrief, Herkunft,
Szenario, Wetter, PALM-Anpassungen, Kennzahlen, Prüfsummen; unveränderlich) und **Notiz**: Zweck, Tags und freier
Text zum Lauf, jederzeit änderbar, z. B. „Vergleich altes/neues Paket“ oder „Duplikat, ignorieren“. Zweck, Tags und
die erste Textzeile stehen dann unter dem Lauf in der Tabelle und werden mit durchsucht. Die Notiz ist eine
Textdatei `<fall>_notiz.md` im Jobordner (mit jedem Editor lesbar), nach dem Ablegen auch `notiz.md` in den
Ergebnissen; sie liegt bewusst außerhalb der Prüfsummen von Bericht und `ablage.json`. Die beim Bau
festgehaltene Kennzeichnung (`<fall>_kennzeichnung.json`) bleibt unverändert. Der Fall kommt in die Warteschlange ([Laufverwaltung](../../laufverwaltung.md)); sobald Kerne und Arbeitsspeicher reichen, führt der Abarbeiter des Webservers `ausfuehren.sh` im Jobordner aus: im Modus LES zuerst `pmeteo` (dynamischer Treiber), dann `palmrun` mit so vielen Prozessen, wie der Rechner physische Leistungskerne hat (Hybrid-Prozessoren: nur P-Kerne, Zweierpotenz, höchstens `KC_KERNE`; z. B. 8 P-Kerne; `core/klimacheck_core/laufzeit.py`; gemessen 14.11.2026 auf der Steinmühle: 8 Prozesse 2,59, 16 Prozesse 2,66 min Wandzeit je LES-Minute, `validation/palm/kerne_test.sh`);
danach `FERTIG`. Der Lauf läuft weiter, wenn der Browser geschlossen wird.

- **palmrun:** Die Laufskripte (`ausfuehren.sh`) rufen `palmrun` mit vollem Pfad auf. Der Server sucht es beim
  Start in `KC_PALMRUN`, im `PATH` und unter `~/dev/_palm_build/bin`; `/api/health` zeigt den
  gefundenen Pfad. Fehlt es, verweigert die Oberfläche den Start mit Hinweis.
- **Parallel starten:** Weitere Simulationen dürfen gestartet werden. Sie kommen in dieselbe
  Warteschlange und rechnen der Reihe nach, sobald Kerne und Arbeitsspeicher reichen. **Abbrechen** in der
  Laufliste nimmt einen wartenden Lauf aus der Warteschlange oder beendet einen laufenden; bereits geschriebene
  Ausgaben bleiben erhalten. **Pausieren** legt einen laufenden Lauf schlafen, **Fortsetzen** lässt ihn
  weiterrechnen. Während der Pause bleiben Arbeitsspeicher und Reservierung belegt; es startet kein weiterer
  Lauf auf diesen Kernen. Die Restzeit wird nach dem Fortsetzen neu geschätzt; die in PALM gemessene Laufzeit
  enthält die Pause.
- **Sicherungspunkte:** LES-Läufe sichern ihren Stand jede Stunde (PALM-Restart). Bricht ein Lauf ab oder stürzt
  der Rechner ab, geht höchstens die letzte Stunde verloren: **Ab Sicherung weiterrechnen** reiht ihn ab der
  letzten Sicherung wieder ein. **Anhalten und sichern** beendet einen laufenden LES-Lauf nach einer Sicherung;
  anders als beim Pausieren werden Kerne und Arbeitsspeicher frei. Die Statusspalte zeigt, wie viele LES-Minuten
  die letzte Sicherung enthält. Nach dem Ende des Laufs werden die Sicherungsdaten gelöscht.
  [Laufverwaltung](../../laufverwaltung.md#sicherungspunkte-les-in-teilen)
- **Status:** gebaut, wartet in der Warteschlange (mit Grund), läuft (Phase Vorlauf oder LES mit ihrem eigenen Anteil, simulierte Ortszeit aus
  `RUN_CONTROL` und nach 5 min Beobachtung die Restzeit aus dem gemessenen Tempo; der Vorlauf kostet
  nur Minuten, die LES Stunden), fertig, gesichert, abgebrochen, Ausgabe vorhanden. Die Tabelle aktualisiert sich alle
  15 s.
- **Während des Laufs:** PALM schreibt die Ausgabe je Ausgabeintervall (Vorgabe 1 h Modellzeit); die Zeitpunkte erscheinen im
  Ergebnisteil nach und nach. Die Statusabfrage lädt keine Karten, Vergleiche oder Tagesgänge
  erneut und verschiebt die gewählte Uhrzeit nicht. Ein aktiver Wechsel von Simulation,
  Szenario, Vergleich, Reiter oder Uhrzeit lädt die passende Ansicht automatisch.
  **Neu laden** aktualisiert dieselbe Auswahl auf den inzwischen verfügbaren Ausgabestand.
- **Laufzeit (gemessen):** LES auf dem Legacy-Hof (136 × 120 × 56 Punkte) etwa 35 min je
  LES-Stunde plus 2 min Vorlauf auf einem unbelasteten 8-Kern-Testrechner; ein Tag 9–18 Uhr also etwa 5,5 h. Der
  Oberflächenmodus brauchte für 24 h Vorlauf 297 s.

### Ressourcenscheduler

Im Einzelrechnerbetrieb kommen Einzelstarts und Batchfälle in dieselbe Warteschlange (`KC_DATEN/warteschlange`).
Der Abarbeiter prüft reguläre Einträge der Reihe nach und überspringt pausierte Einträge.
Reicht die Zulassung für den ersten Eintrag nicht, warten auch alle späteren regulären Fälle.
Die Reservierung eines laufenden Falls steht
in dessen `status.json`. Ablauf, Zustände und Befehle: [Laufverwaltung](../../laufverwaltung.md).

Die Obergrenze ist die Zahl tatsächlich verfügbarer physischer Kerne minus zwei.
Hyperthreads zählen nicht doppelt. `KC_RECHNER_KERNE` kann diese Obergrenze
zusätzlich verkleinern. Die Anforderung je Fall folgt der Prozesszahl `-X`
aus `KC_PALMRUN_OPTIONEN`; zusätzliche OpenMP-/BLAS-Threads werden unterdrückt.

Für den Speicher zählt der vom Kernel aktuell gemeldete `MemAvailable`, kein
fiktives RAM-Kontingent. Mindestens 20 % dieses verfügbaren Speichers bleiben bei
der Zulassung frei. Bereits gesetzte Reserven werden während einer laufenden
Reservierungsperiode nicht schrittweise verkleinert. `KC_RAM_RESERVE_GIB` kann
zusätzlich eine höhere absolute Reserve verlangen. Der noch nicht belegte Teil
zugelassener Speicherbedarfe wird ebenfalls berücksichtigt; tatsächlich belegter
Speicher wird über PSS ohne Mehrfachzählung geteilter Seiten erfasst.

Für vorhandene Fallmetadaten schätzt ein offengelegter Blockansatz den Bedarf aus
Gitter einschließlich Halos, atmosphärischen und horizontalen Feldern, Oberflächen
und Prozesssockel. **Vorgaben ohne vollständiges PALM-Allokationsaudit:** 192
64-Bit-Volumenfelder, 256 horizontale Felder, 512 Werte je geschätzter Oberfläche,
128 MiB je Prozess und Faktor 1,5 als Zuschlag. Diese Zahlen sind Annahmen und
keine garantierte Speicherobergrenze. Ohne Gittermetadaten gilt zunächst
`KC_LAUF_RAM_GIB=16` GiB als ausdrücklich deklarierter Ersatzbedarf.

Während neuer Läufe wird die reale Verfügbarkeit weiter gelesen. Unterschreitet
sie die freizuhaltende Reserve, wird dies gemeldet und weitere Starts bleiben
gesperrt. Bereits laufende Simulationen werden nicht automatisch beendet oder
pausiert. Der Scheduler erzeugt keine systemd-Speichergrenzen und führt keine
absichtlichen Speicherabbrüche oder Lasttests durch. Die Zulassung kann bei
unterschätztem Bedarf oder zusätzlichem Speicherverbrauch anderer Programme
keine jederzeitige freie Reserve garantieren; die Blockschätzung ist kein Ersatz
für deren weitere fachliche Prüfung.

Bestehende Batchskripte und Prozesse bleiben unverändert. Neue Skripte entstehen
mit der aktualisierten Webserverversion. Am 18.11.2026 wurde ausschließlich der Webserver
neu gestartet; PALM-Prozessidentitäten blieben dabei erhalten.
Nur die Git-Einträge fertiger Ergebnisablagen werden kurz serialisiert.

### Fallrezept: Modellgestaltung und Rechnung verbinden

Die anklickbaren Einstiegskarten bieten **Forschung**, **Unterricht** und
**Entdecken** an, soweit das Lehrprofil die Wahl erlaubt. Sie erscheinen im Simulationsassistenten mit den vorhandenen Erklärgrafiken
und führen zu Karte, Maßnahmen und Vergleich. Auch Entdecken öffnet ein eigenes
Fenster; der Beispielhof und seine Aktionen sind dort erreichbar.
**Baum pflanzen** oder **Boden verändern** legt bei Bedarf eine eigene Variante
an. Ein Temperaturvergleich braucht tatsächlich berechnete Ergebnisse.

**Fall planen** in der oberen Werkzeugzeile öffnet die zentrale Fallseite mit Untertabs:
Überblick → Modell → Wetter → Rechnung → Prüfen. Projekt und Szenario, ideale
Wettertage oder Messreihen, Datum und Rechenparameter werden über Felder und
Auswahllisten eingestellt. Weitere Parameter stehen unter Details. Festgelegte
Werte sind sichtbar gesperrt. Bei Entdecken bleiben Wetter und Rechentechnik im
Hintergrund; die Lehrkraft gibt sie vor. **Weiter/Zurück** und die Tabs behalten
Eingaben. Vor dem Speichern erscheint eine verständliche Zusammenfassung.

Ein gespeichertes Rezept lässt sich über **Dieses Rezept im Assistenten bearbeiten**
öffnen und **als neues Rezept speichern**. Dabei bleiben eingefrorene Geometrie,
Quelldateien und das Originalrezept erhalten. Ideale Wetterwerte dürfen nur mit
entsprechender Freigabe geändert werden. Für einen anderen Tag/Mindestwind einer
eingefrorenen Messreihe einen neuen Fall aus der Reihe anlegen.

Einrichtung der drei Zielgruppen: [Unterrichtsprofile](unterrichtsprofile.md#drei-arbeitsabläufe).
Unter **Admin → Profile → Assistent** lassen sich die bestehenden Bausteine
zu einem eigenen Lernpfad ordnen und mit eigenen Überschriften, Texten, Grafiken
und Feldbeschriftungen versehen. [Anleitung](unterrichtsprofile.md#eigenen-lernpfad-zusammenstellen).
Oberflächenrechnung steht in der Auswahl vor LES. Entdecken bietet ausschließlich
Oberflächenrechnung an; bestehende Simulationen werden nicht verändert.

Die Oberfläche bündelt zwei Aufgaben: **Standort/Szenario** beschreibt das räumliche
Modell; **Simulation** wählt Wetter, Datum, Zeitfenster, Rechenart und Einstellungen.
Ein Szenario ist noch kein Rechenlauf. Aus dieser Auswahl entsteht vor dem Fallbau
`<fall>_rezept.json` als verbindlicher Übergabestand. Unterrichts- und Rechenprofile
sind Vorgaben für diese Auswahl; beim Bau wird nicht erneut ein inzwischen geändertes
Profil eingelesen. Der Fallbauer liest das vollständige Rezept.

**Simulation → Fallrezept erstellen und prüfen** zeigt das Rezept vor dem Modellbau.
Die **aktuelle Auswahl** zeigt bereits vorher Projekt/Szenario, Wetter, Datum,
Rechenfenster und räumliche Einstellungen. Sie ist eine Vorschau der Bedienelemente;
erst der Knopf friert daraus das verbindliche Rezept ein. Ohne gespeicherten Plan
erscheinen keine leeren Rezeptdetails oder Bauaktionen. Exporte werden erst für
einen gebauten Fall angeboten.
Das Dropdown öffnet frühere Rezepte desselben Projekts, der Link lädt die JSON-Datei
herunter. **Nur Eingaben bauen** und **Mit diesem Rezept starten** verwenden genau
das angezeigte Rezept einschließlich Prüfsumme. Änderungen oben im Formular
benötigen ein neues Rezept. In der Simulationstabelle öffnet **Rezept** den
gespeicherten Stand eines gebauten Falls; Altfälle ohne Rezept bleiben unverändert.
Batches erhalten ihr Rezept
bereits beim Anlegen, auch wenn der Fall erst später gebaut wird. Die Projektplanung
`projekt.json` erzeugt über denselben Batchweg diese Fallrezepte.
Für eine reine Rezeptvorbereitung ohne Modellbau gibt es den CLI-Aufruf
`--nur-rezept`; Aufrufe stehen bei den [Werkzeugen](../../werkzeuge.md#vorgelagertes-fallrezept).

Das Rezept umfasst vollständige Rechenparameter, Standort-/Szenariozuordnung,
Wetter-/Szenariokopien, Ausgabeprofil, Zweck/Tags und bei Web-/Batchvorbereitung die
PALM-Startkonfiguration. Basisraster bleiben am Datenort und werden per Prüfsumme
gebunden. Geänderte Quellen oder ein veränderter Rezepthash sperren den neuen Bau.
Ein schon gebauter Fall wird nicht überschrieben. Für andere Einstellungen einen
neuen Fall vorbereiten. Die nachträgliche `_fall.json` enthält abgeleitete Größen
und den Rezeptbezug; sie ist kein Ersatz für die vorgelagerte Steuerdatei.

In der Adminübersicht lassen sich Rezept und Bauprotokoll gemeinsam unter
**Metadaten** öffnen. Neue Ergebnisablagen übernehmen Rezept und Eingabekopien;
bestehende Ablagen werden nicht nachträglich verändert. Ein reines CLI-Rezept
kann ausdrücklich ohne PALM-Startkonfiguration vorbereitet werden und ist damit
nur für den Fallbau bestimmt. Vertrag: [Fallrezept](../../../spec/fallrezept.md).

### Domain, Materialien und vollständige Modelleingaben exportieren

Unter **Simulation** ein gespeichertes Rezept eines gebauten Falls auswählen und
**Domain und Modelleingaben herunterladen** öffnen:

- **Domain für QGIS (.gpkg)**: Datei in QGIS öffnen; `modellzellen` enthält alle
  Rasterattribute einschließlich Gebäudehöhe und Boden-/Wand-/Dachcodes.
  `domain`, `baeume` und `pflanzen` ergänzen Umriss und Punktobjekte. Die Tabelle
  `materialien` enthält vollständige Definitionen; ihre `referenz` lässt sich mit
  `boden_ref`, `wand_ref` oder `dach_ref` der Zellen verbinden.
- **Domain (.nc)**: gespeicherter Standort nach Maßnahmen, mit allen Rastern,
  Materialdefinitionen, Pflanzenparametern und Raumbezug.
- **Alle Modelleingaben (.nc)**: Fallrezept, Bauprotokoll, gesamte PALM-Eingaben und
  Meteo, als bytegetreue Originaldateien und zusätzlich lesbare NetCDF-Gruppen.
  Bei LES muss der dynamische Meteotreiber bereits erzeugt sein. Während der Fall
  läuft oder wartet, ist dieser Gesamtexport gesperrt; Domainexport bleibt möglich.

Die Domain entspricht dem Modellraster einschließlich gewählter Umgebung,
vor zusätzlichem PALM-Puffer und Fallanpassungen. Es sind Zellpolygone und
Gebäudehöhen, keine wiederhergestellten ursprünglichen CAD-Geometrien.
Altfälle ohne gespeicherten Domainzustand erhalten keine erfundene Rekonstruktion.
QGIS-Änderungen werden nicht automatisch in Fälle übernommen. Struktur und Grenzen:
[Modellexport](../../../spec/modellexport.md).

### Pipelineübersicht im Adminbereich

Die Adminseite hat die Tabs **Simulationen**, **Profile**, **Nutzerzugänge**,
**JSON** und **Neuigkeiten**. Ein Wechsel blendet vorhandene Bereiche um; ungespeicherte Eingaben
bleiben erhalten. Die Auswahl steht im URL-Fragment (`#tab=…`) und lässt sich
mit den Pfeiltasten sowie Pos1/Ende bedienen.

Nach Admin-Anmeldung zeigt **Simulationen · gesamte Pipeline** alle Projekte
gemeinsam: laufende und tatsächlich wartende Fälle, noch nicht gestartete Batches,
vorbereitete Einzelfälle und auf Wunsch abgeschlossene Fälle bzw. Eingabeartefakte.
**Läuft gerade** zeigt Phase, Fortschrittswert und Modellzeit, soweit PALM sie
liefert, sowie den Zeitstempel des letzten Fortschrittswerts. Die Prozentzahl
gilt für die angezeigte Phase. **Wartet oder ist als Nächstes vorgesehen**
unterscheidet Ressourcenwartezeit, offene Batches und Fälle, die erst gestartet
werden müssen. Die Batchposition bezeichnet den Platz in der gespeicherten Liste.
Eine garantierte globale Startreihenfolge gibt es bei der parallelen
Ressourcenzulassung nicht. **Übersicht aktualisieren** erfasst einen neuen Stand.

Im Einzelrechnerbetrieb stehen in dieser Liste **Pausieren**, **Fortsetzen**,
**An den Anfang**, **Ans Ende** und **Aus Warteschlange nehmen**. Für bereits
gebaute oder eingereihte Fälle gibt es **Ohne CPU-/RAM-Prüfung starten**. Die manuelle Freigabe
gilt für den ausgewählten Fall und wird protokolliert. [Laufverwaltung](../../laufverwaltung.md#ablauf-eines-laufs)

Fälle sind nach Domain gruppiert. Domainfarben und beschriftete Chips unterscheiden
Standorte und Inhalte. Die Filter **Domain**, **Zweck** und **Inhalt / Tags** wirken
gemeinsam mit der Archivauswahl auf die geladene Aufnahme, ohne neue Serverabfrage.
Neue Domains, Zwecke und Tags erscheinen automatisch. Farben sind aus der jeweiligen
Kennung bestimmt und bleiben beim Filtern stabil; mehrere Kategorien können dieselbe
Farbe haben. Farben stehen immer neben Text und bewerten keine Ergebnisqualität.

Unter **Simulation → Einordnung des Laufs** lassen sich ein freier Zweck und mehrere
kommagetrennte Tags angeben. Leer gelassene Felder werden aus Szenario,
Maßnahmentypen und Ensemble automatisch belegt. Eine Belagsänderung bedeutet dabei
nicht automatisch Entsiegelung. Beim Hinzufügen zum Batch wird die Eingabe je Eintrag
übernommen; beim Vorbereiten werden Domain (Basismodell des Projekts), Zweck, Tags
und Herkunft in `<fall>_kennzeichnung.json` eingefroren. Batch und späterer Fallbau
übernehmen dieselbe Kennzeichnung in `laufkennzeichnung`. Sie verändert keine
Rechenparameter. Die API akzeptiert `zweck` und `tags` am Fall bzw. Batcheintrag;
`null` bedeutet automatisch, eine leere Tagliste ausdrücklich keine Tags.
Der direkte Fallbau unterstützt `--zweck`, wiederholtes `--lauf-tag` oder alternativ
`--kennzeichnung` mit der eingefrorenen JSON-Datei.

Bei älteren Fällen ohne gespeicherte Einordnung steht **Für die Anzeige
automatisch zugeordnet**. Beim Anlegen automatisch gesetzte Angaben werden
davon unterschieden. Lesbare Lauftitel stehen über den technischen Kennungen.
Die Endnummern der Kennungen sind keine Nummern für Zufallsfolgen oder Versuchsvarianten.
**Laufdetails** gliedert Zuordnung, Modell und Wetter, Gitter und Ausgaben
sowie Ausführung und Herkunft. Roh-JSON ist getrennt aufklappbar.
**Zwei Läufe vergleichen** markiert Unterschiede und fehlende Angaben.
Gleiche Angaben sind kein Nachweis identischer Modelleingaben.
Gitter werden als Zellzahlen plus Zellweite in Metern gezeigt.
Bei noch nicht gebauten Fällen steht ausdrücklich, dass das endgültige Gitter erst
beim Fallbau entsteht; fehlende Angaben alter Metadaten werden ebenfalls benannt.
Es werden dafür keine Modellfelder geöffnet oder Gitter rechnerisch nachgebaut.

**Profile** gliedert die Bearbeitung in Darstellung, Auswahl, Bäume, Rechnung und
Rechte. **Nutzerzugänge** bietet die Untertabs Zugänge bearbeiten, Zuletzt gesehen
und Besuchsverlauf. Eine Suche plus Dropdown wählt den einzelnen Zugang; sein
Formular passt auch auf schmale Bildschirme. Wechsel und Suche bewahren
ungespeicherte Eingaben, gespeichert werden weiterhin alle Zugänge gemeinsam.
Der Besuchsverlauf lässt sich nach Nutzer/Gruppe und lokaler Von-/Bis-Uhrzeit
filtern. Angezeigt werden Besuche, die den Zeitraum überschneiden. Leere Grenzen
sind offen; **Filter zurücksetzen** hebt alle drei Filter auf. Filter wirken auf
die bereits geladene Aufnahme und ändern keine gespeicherten Besuche.

**Übersicht aktualisieren** liest ausschließlich Metadaten und Prozesszustände.
Verwaiste Prozessnummern werden nicht als laufende Batches gezählt.
Datenfehler bleiben sichtbar. Die Übersicht zeigt auch physische Kerne, die
Obergrenze nach Abzug von zwei Kernen, PALM-Prozesszahl sowie aktuell verfügbaren
RAM und dessen Mindestreserve. API: `GET /api/admin/pipeline`, nur mit gültiger
Admin-Anmeldung. Eine konkrete Bestandsaufnahme und ihre Grenzen stehen im
[Pipelinebericht](../../pipeline-pruefung.md).

### Batch: mehrere Simulationen planen

Für Vergleiche (Ist gegen mehrere Pläne, ein Plan unter mehreren Wetterlagen) stellt man im
Reiter „Simulation“ unter **Batch** eine Liste zusammen, statt jede Simulation einzeln zu starten.
Gedacht für alle, die die Parametrisierung (Szenario, Wetter, Fenster, Puffer, Transpiration)
verantworten, sich aber nicht mit Namelists, Treiberdateien und `palmrun` befassen wollen.

1. Szenarien ankreuzen, Einstellungen oben wählen, **Mit aktuellen Einstellungen hinzufügen**.
   Je Szenario entsteht ein Eintrag. Für Varianten die Einstellungen ändern und erneut hinzufügen.
2. Namen vergeben, **Batch anlegen**. Dabei werden die Fallnamen reserviert und Szenario und
   Wetterprofil je Fall eingefroren: spätere Änderungen in der Oberfläche ändern den Batch nicht.
   Gebaut wird noch nichts.

Anlegen heißt einreihen: Die Fälle stehen danach in der Warteschlange, ein eigener
Startschritt entfällt. Der Abarbeiter im Webserver rechnet sie der Reihe nach, mehrere
gleichzeitig, wenn Kerne und RAM reichen. Bricht ein Fall ab (Fallbau, pmeteo oder PALM),
folgt der nächste. Die Summe grober Einzelzeiten ist keine Vorhersage der Wandzeit.
Ältere, nie gestartete Batches reiht **Batch starten** ein.

Jeder Schritt mit vollständigem Befehl steht im **Protokoll der Warteschlange**
(`KC_DATEN/warteschlange/protokoll.jsonl`), ebenso Ende mit „fertig“ oder „abgebrochen“ und
dem Absturzort aus dem PALM-Log. Der Batchstatus zeigt die Zeilen seiner Fälle; ältere Batches
zeigen davor ihr `batch.log`. Nachsehen, herausnehmen, abbrechen, vorziehen ohne Oberfläche:
[Laufverwaltung](../../laufverwaltung.md). `batch.json` beschreibt den Batch maschinenlesbar. Dieselbe Datei kann man ohne Oberfläche schreiben und mit
`python3 -m klimacheck_web.batch anlegen datei.json` anlegen (Felder wie in der Oberfläche).

Die Fälle erscheinen in „Simulationen dieses Standorts“ mit Status, Profilen, Logs und Ergebnissen
wie Einzelläufe. **Löschen** eines Batchs entfernt den Batchordner und nie gebaute Fälle; gebaute
Simulationen bleiben. Die Laufzeitschätzung ist grob (Legacy-Hof auf 8 Kernen, etwa 2,1 min je
LES-Minute); größere Gebiete brauchen entsprechend länger.

## 10. Ergebnisse

Simulation wählen, Zeitregler schieben. **Laufende und abgebrochene Simulationen** zeigen eine Vorschau:
PALM schreibt die xy-Schnitte während des Laufs je Prozess in Binärdateien (`PLOT2D_XY_*`) und fügt
sie erst am Ende zu NetCDF zusammen; die Oberfläche setzt die Teilfelder selbst zusammen
(`web/klimacheck_web/vorschau.py`), je Ausgabeintervall ein Stand, ab der ersten Ausgabe der LES.
Die Vorschau kennt nur die festen xy-Ebenen (über höherem Gelände ohne Wert), nicht die
geländefolgende Maske. Ein abgebrochener Lauf lässt sich mit
`validation/palm/les_tag/ausgabe_retten.sh <fall>` vollständig als NetCDF retten. Rechts stehen drei
Karten nebeneinander in der mittleren Spalte; Erklärungen in einfachen Worten und die Angaben zur gewählten Simulation stehen links im Kasten **Zu den Ergebnissen**:


**Farbskala:** „Skala fest“ (Vorgabe) nimmt je Größe dieselbe Skala für alle Zeiten, Simulationen und
Standorte, damit Karten vergleichbar sind und ein Ausreißer (etwa kaltes Wasser) die übrigen Werte nicht
in einen Farbton staucht. Die Skalen stehen in `web/klimacheck_web/groessen.json` (Festlegung 14.11.2026,
vorläufig), Unterschiedskarten haben eine eigene. „Aus den Daten“ nimmt das 2.–98. Perzentil der
Karte. Die Legende nennt den Anteil der Zellen außerhalb der Skala.

**Drei Reiter** gliedern die Ergebnisse: „Ausgewählte Simulation“, „Simulationen vergleichen“ und
„Maßnahmen vergleichen“. Der gewählte Reiter steht im Link.

**Ausgewählte Simulation:** Oben stehen UTCI beziehungsweise PT, Tₘᵣₜ und
Oberflächentemperatur, soweit im Profil freigegeben. Darunter lassen sich Gruppen
wie „Luft“ oder „Energiebilanz“ aufklappen. Erst beim Aufklappen werden ihre Karten
geladen. Die Auswahl der Gruppen bleibt beim Wechsel von Uhrzeit oder Lauf erhalten.
„Mittel“ wählt je Größe zwischen Mittel über das Ausgabeintervall und Momentanwert, soweit vorhanden.
Unter **PALM-Originalfelder** können freigegebene Felder einzeln gewählt werden,
sobald der Lauf sie als NetCDF-Ausgabe bereitstellt. Die Karte verwendet die
gespeicherte Einheit und lädt nur das ausgewählte Feld zur eingestellten Uhrzeit.
Die **Ergebniskarte** oben rechts zeigt eine Größe groß und vollständig; die Auswahlliste enthält alle für Lauf und
Profil erlaubten Größen. Der Knopf **Groß** an einer kleinen Karte öffnet diese Größe dort. Mit **Karten koppeln**
zeigt ein Kreis in der Karte links und in der Ergebniskarte dieselbe Stelle, umgerechnet über die Lage.
**Werte an der Zelle** listet beim Überfahren das Modell an dieser Stelle und alle geladenen Ergebnisgrößen;
**Alle Größen laden** lädt die übrigen nach, **Kopieren** legt die Tabelle in die Zwischenablage. Die Panels der
rechten Spalte lassen sich am Griff ⠿ oder mit ↑/↓ umordnen; **Standardreihenfolge** stellt die Anordnung wieder
her. Die Karte des Untersuchungsgebiets links zeigt nur noch das Modell (Material, Schatten, Bodenprofile …).

### Werte in Karten und Schnitten ablesen

Der Schalter **Werte am Zeiger** bei den Hof-Kartenwerkzeugen und **Werte**
neben den Zoomknöpfen der Ergebnis-/Schnittkarten schaltet Tooltip und
Zeigermarkierung für alle Karten ein oder aus. Die Schalter sind synchron. Die Auswahl bleibt in diesem
Browser erhalten. Beim Zeichnen von Maßnahmen bleibt die schwebende Anzeige
auf der Hofkarte zusätzlich automatisch aus; mit dem Infowerkzeug ist sie
wieder verfügbar. **Rechtsklick** kopiert die Ablesung auch bei ausgeschalteter
Anzeige. Dabei werden weder Maßnahmen noch Messpunkte gesetzt.

Eingeschaltet erscheinen Position und Werte sofort neben dem Zeiger und unter
der Karte. Die Textkopie enthält Größe/Einheit, Fall und vorhandene Ausgabezeit.
Das gilt für Hof-/Schattenkarten, Einzel- und Zusatzkarten, Varianten-/
Simulationsvergleiche und alle Schnittachsen.

In der Materialkarte zeigt die Ablesung die Eingaben der Zelle im geöffneten Szenario.
Dazu gehören das Bodenmaterial mit seinen hinterlegten Angaben, Gelände, Datenherkunft
und gegebenenfalls Vegetation oder Gebäudedetails. Ein Klick mit dem Infowerkzeug hält
diese Angaben unter der Karte fest.

Die Ablesung unterscheidet **projizierte Ost-/Nordkoordinaten mit EPSG-Code**
von **Modell-X/Y** in Metern. Die Hofkarte verwendet den Raumbezug des aktuellen
Standorts. Ergebnis- und Schnittkarten verwenden den gespeicherten INPUT-Static
und die Kernmaske ihres Falls: Randpuffer und Gitterdrehung werden berücksichtigt.
Ein fehlender Fallraumbezug wird ausdrücklich genannt; die Koordinaten eines
anderen, aktuell geöffneten Standorts werden dafür nicht eingesetzt.

Rasterkarten zeigen Zellmitten; Modell-X läuft nach Modell-Ost, Modell-Y nach
Modell-Nord, der Ursprung liegt im Südwesten des ausgewerteten Kerns. Schnitte
nennen alle drei gespeicherten Koordinaten einschließlich der festen Schnittebene.
Z bezieht sich auf den PALM-Modellnullpunkt und hat hier keinen ausgewiesenen
geodätischen Höhenbezug. Es wird nicht zwischen Gitterpositionen interpoliert.

Fehlende Werte bleiben **kein Wert**; eine echte Null wird als 0 angezeigt.
Temperaturunterschiede stehen in K, absolute Temperaturen in °C bzw. der Einheit
der gewählten Größe. Die Kopie nennt bei Vergleichen die Richtung der Differenz.
Hover und Rechtsklick verwenden ausschließlich bereits geladene Daten und lösen
keine neue Feldabfrage aus. Falls die Zwischenablage im Browser gesperrt ist,
bleibt der Text unter der Karte zum Markieren und Kopieren stehen.

### Räumliche Schnitte (Erweitert)

Unter „Ausgewählte Simulation“ steht im Expertenmodus oberhalb von Tagesgang und Karten
der Bereich **Räumlicher Schnitt**. Er ist anfangs eingeklappt; ein Klick auf
die Überschrift öffnet Auswahl und Schnittgrafik. Geschlossen werden keine Schnittfelder geladen.
Es liest ausschließlich fertige LES-Fälle mit Abschlussmarker `FERTIG` und passenden 3D-Dateien.
Laufende, abgebrochene und Oberflächenläufe werden dafür nicht geöffnet. Bei älteren Fällen
ohne gespeichertes Luftvolumen nennt das Panel die fehlende Ausgabe; die bisherigen Karten bleiben verfügbar.
Graue Auswahlfelder werden durch einen konkreten Hinweis erklärt: fehlender Abschlussstatus,
Oberflächenmodus, nicht geladenes Schnittmodul oder ungeeignete beziehungsweise fehlende Daten.
Eine Datei mit Endung `_3d.nc` kann lediglich Bodentemperaturen enthalten; entscheidend sind die
tatsächlich gespeicherten Luftvolumenfelder in der gewählten Momentan- oder Mittelwertdatei.

- **Größe:** Potenzielle Temperatur Θ in °C, Feuchte q in g/kg sowie Windkomponenten U, V und W in m/s,
  soweit in der Datei vorhanden. U und V folgen den Modellachsen, bei gedrehten Gebieten nicht den
  geografischen Ost-/Nordrichtungen. Es wird kein Windbetrag oder Komfortindex daraus ergänzt.
- **Schnitt:** XY hält die Höhe Z fest, XZ die Position Y, YZ die Position X.
- **Position:** ausschließlich gespeicherte Koordinaten. X/Y beziehen sich auf den Kernursprung,
  Z auf den PALM-Modellnullpunkt. Z ist keine geländefolgende Höhe über Grund. Sämtliche gespeicherten
  nicht negativen Z-Positionen stehen zur Auswahl; es gibt keine feste Höhenbegrenzung.
- **Zeit und Mittel:** der bestehende Zeitregler und Mittelwertschalter gelten weiter.
  Fehlt eine gemittelte 3D-Datei, werden vorhandene Momentanwerte ausdrücklich als solche bezeichnet.
  Der Zeitabgleich verwendet das bereits für Ergebnisvergleiche geltende Fenster von 0,26 Stunden;
  der tatsächlich verwendete Zeitpunkt steht am Schnitt. Fehlende Zeitpunkte werden gemeldet.

Die Achsen verwenden die tatsächlichen Koordinaten und Höhenabstände. Farben verwenden das
2.–98. Perzentil des Schnitts; Grau bezeichnet fehlende Werte, etwa Gebäude oder Gelände.
Es gibt keine räumliche Interpolation. U/V/W bleiben auf den jeweils versetzten Originalgittern;
ihre auswählbaren Positionen können sich deshalb unterscheiden. Zellgrenzen zur Darstellung
liegen zwischen den gespeicherten Koordinaten; außerhalb der Daten wird nicht ergänzt.
Bei XZ/YZ erscheint im Hof eine gestrichelte Schnittlinie, sofern Zellweite, Rasterform und
Drehung mit dem aktuellen Standort übereinstimmen. Die Linie ersetzt keine Prüfung, ob sich
das Basismodell seit der Simulation verändert hat.

Aktive Änderungen laden den betreffenden Schnitt; die periodische Statusabfrage liest keine
3D-Felder nach. „Neu laden“ aktualisiert auch den Schnitt. Das Panel bleibt in der einfachen
Darstellung verborgen; die Profilfreigabe „Weitere PALM-Ausgaben“ gilt auch an der API.

**Ausgabe für neue LES-Fälle:** Der Fallbau ergänzt die vorhandene PALM-Volumenausgabe um
`u`, `v`, `w`, `theta`, `q` und deren Mittelwerte über die vollständige Rechendomain.
Es wird kein begrenzendes `nz_do3d` gesetzt: PALM schreibt standardmäßig alle Höhen
bis zum Index `nz + 1`. Das vollständige Rechengitter und die Physik bleiben unverändert.
Die Ausgaben behalten das Ausgabeintervall des Falls bei (Vorgabe 3600 s, bis 06.12.2026 1800 s); es werden keine
zusätzlichen Zeitschritte ausgegeben. Sie enthalten horizontal auch den PALM-Puffer;
die Schnittanzeige extrahiert weiterhin nur den Kern, nun über die volle gespeicherte Höhe.
Die Ausgabevorgabe wird mit `umfang: vollstaendige_rechendomain` und ohne künstliche
Höhenobergrenze in `schnittausgabe` der Fallzusammenfassung
festgehalten. Vorhandene Jobs, Namelists und Ergebnisse werden nicht nachträglich angepasst.
PALMs `data_output` und `nz_do3d`: [PALM 25.10, Namelists](../../literatur/literatur.md#PALMDevelopers25_10Documentation),
Abschnitte `data_output` und `nz_do3d` (Standard `nz + 1` am 17.11.2026 erneut geprüft).

**Begründung des Projektleiters:** Angesichts der Kosten der Rechenzeit sollen die
vollständigen räumlichen Felder erhalten bleiben. Spätere Fragestellungen können
über UTCI und die aktuelle Schnittanzeige hinausgehen; eine heutige Beschränkung
der Oberfläche soll dafür keine erneute Rechnung erzwingen. Die ausführliche,
vom Projektleiter vorgegebene Begründung steht in [ADR 0004](../../adr/0004-vollstaendige-3d-ausgabe.md).

**Prüfumfang:** synthetische NetCDF-Dateien mit analytischer räumlicher Verteilung prüfen
Orientierung, Kernbeschnitt, versetzte Gitter, ungleichmäßige Höhen, Einheiten, Füllwerte,
Mittelwerte, Zeitabgleich und die volle gespeicherte Höhe sowie unveränderte Quelldateien. API- und Browsertests
prüfen die Bedienung und Profilsperren. Ein PALM-Endlauf mit der ergänzten Ausgabe und ein
Abgleich gegen eine reale PALM-3D-Datei stehen noch aus.

### Laden und Vergleichen

Aktive Änderungen an Simulation, Vergleichspartner, Uhrzeit, Reiter und Darstellungsoptionen
laden die Ansicht automatisch. Zum Aktualisieren einer unveränderten Auswahl gibt es
**Neu laden**, bei „Ausgewählte Simulation“ oben bei der Simulationsauswahl. Die periodische Statusaktualisierung baut die
Ergebnisse nicht neu auf. Bei einer fehlgeschlagenen Statusabfrage bleibt die vorhandene
Auswahl erhalten. Lange Texte in geschlossenen Auswahllisten werden auf die Panelbreite begrenzt.
Fehlt in einem Vergleich die Ausgabe zur gewählten Uhrzeit, bleibt die Analyse- beziehungsweise
Variantenüberschrift mit einem Hinweis und dem letzten verfügbaren Zeitpunkt stehen. Bei einem
laufenden Fall heißt dies gegebenenfalls „noch nicht verfügbar“. Die Auswahl springt deshalb
nicht auf eine andere Uhrzeit; fehlende Zeitpunkte werden nicht als fehlende Größen behandelt.

**Simulationen vergleichen:** A ist die oben gewählte Simulation, B wird im Reiter gewählt (etwa LES gegen
Oberflächenmodus, zwei Wetterlagen, zwei Puffer). Für alle Größen des Katalogs (Gruppen ankreuzbar; „Mittel“
wählt Zeitmittel, wo es sie gibt) stehen je Zeile A, B und A − B zur gleichen Ortszeit, A und B mit derselben
Farbskala. Die Tabelle darüber nennt je Größe Mittel A, Mittel B, A − B mit 5.–95. Perzentil und bei UTCI den
Flächenanteil mit starker Wärmebelastung (ab 32 °C). Der Hinweis nennt, worin sich die Läufe außer den
Maßnahmen unterscheiden (Modus, Wetter, Gitter). Ein anderer Szenarioname allein löst keine Warnung aus:
Ist gegen Maßnahme ist der beabsichtigte Vergleich. Der Tagesgang zeigt in diesem Reiter B gestrichelt.
Warnungen erscheinen dunkelrot mit Warnsymbol; normale Angaben zu A, B und Uhrzeit bleiben ohne Warnformat.
Hat B keine Mittelwerte, verwendet die Anzeige die bereits vorhandene Backendzuordnung
zum entsprechenden Momentanwert, beispielsweise `utci_av` → `utci` und `bio_mrt_av` → `bio_mrt`.
Die B-Karte ist dann als „Momentanwert“ beschriftet; der Tagesgang nennt den abweichenden
Zeitbezug ebenfalls. Tatsächlich fehlende Größen wie PT im Oberflächenmodus werden nicht ersetzt.
Die Karten und Tabellenzeilen folgen der Gruppenwahl: Komfort, Strahlung, Oberfläche, Luft,
Energiebilanz. Dieselbe Reihenfolge gilt für die zusätzlichen Expertenkarten unter
„Ausgewählte Simulation“. Innerhalb einer Gruppe bleibt die bisherige Größenreihenfolge erhalten.

**Für QGIS exportieren** (Knopf oben): alle Größen der gewählten Simulation als GeoTIFF in EPSG des Standorts,
ein Band je Ausgabezeit (Bandname = Ortszeit), dazu je Raster eine QML-Datei mit der festen Farbskala (QGIS lädt
sie beim Hinzufügen der Ebene). Mit Vergleich des aktuellen Reiters (Basis bei „Maßnahmen vergleichen“, B bei
„Simulationen vergleichen“, „Vergleich mit Simulation“ bei „Eine Simulation“) zusätzlich `<größe>_minus_vergleich.tif`.
Messpunkte und Flächen kommen als `messpunkte.gpkg`, ihre Tagesgänge als `tagesgang.csv`; `LIESMICH.txt`
beschreibt den Inhalt. Der Export liegt unter `KC_DATEN/exporte/` und wird als ZIP heruntergeladen. Ohne
Oberfläche: `python3 -m klimacheck_web.export <fall> [--vergleich <fall>]` oder für ein ganzes Projekt
`site/projekt.sh <projekt> export` (Fälle nach `<projekt>/export/<fall>/`, Varianten gegen Basis nach
`<projekt>/export/<variante>_gegen_ist_<klima>_<rechnung>/`).

**Laufbericht** (Kommandozeile): `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>` schreibt einmalig
`<fall>_bericht.html` mit Inhaltsverzeichnis, Steckbrief, PALM-Anpassungen, **Eingaben und Herkunft** (Standortpaket
mit Herkunft, Warnungen und Korrekturen des Paketbaus; Wetter mit `HERKUNFT.md` der Messreihe), **Materialgrundlagen**
(Boden- und Gebäudesätze des Pakets im Stand des Laufs mit Herkunft und Werten; Katalogmaterialien der Maßnahmen mit
PALM-Werten), Szenario, Antrieb, Kennzahlen im Untersuchungsgebiet, **Ausgaben** (was in Ablage, Analysepaket und
Rohpaket liegt) und Prüfsummen, dazu JSON und `.sha256` (`web/klimacheck_web/laufmappe.py`). Der Stand des Pakets:
ab 22.11.2026 die Kopie `<fall>_paketstand/` aus dem Fallbau, sonst der Paketstand mit der Prüfsumme aus dem
Fallrezept, sonst der zur Bauzeit gültige (aktuelles Paket oder erste `.sicherung` danach); ohne Beleg steht
„nicht mehr belegbar“. Für ältere Läufe schreibt `… -m klimacheck_web.bericht <fall>|alle --fassung2` eine zweite
Fassung `<fall>_bericht_v2.*` daneben (die erste bleibt unverändert) und legt sie in die Ablage, falls der Lauf dort
schon liegt. Der Knopf „Bericht“ zeigt dann die zweite Fassung.
`… -m klimacheck_web.bericht <basislauf> --vergleich <szenariolauf>` schreibt den Vergleich **Basislauf − Szenariolauf**
(*Base run − Scenario run*) als `.de.html`, `.en.html`, `.json` und `.sha256` in `vergleich/` des Basislaufs; unter
**Simulationen vergleichen** erzeugt und öffnet der Knopf **Vergleichsbericht** denselben Bericht für A und B direkt im Browser.
Positive Temperaturdifferenzen bedeuten Abkühlung im Szenariolauf. Die Tabelle zeigt
beide Ortszeiten je Ausgabeindex. Vor dem Vergleich werden Rasterform, gespeichertes Koordinatensystem und affine Transformation des Auswertekerns geprüft. Bei fehlendem oder abweichendem Raumbezug wird kein Vergleichsbericht geschrieben. Fälle mit Szenario haben ab 0.9.25 den Ordner `<fall>_szenario_paket/` (GeoPackage und GeoTIFF
des Szenarios, [Auswertung](../../auswertung-konzept.md#1-szenario-paket-je-fall)).

**Maßnahmen vergleichen** (Varianten gegen Basis) ist die Hauptansicht für den Unterricht: Was
bringt jede Maßnahme? Der Bereich steht direkt unter der Auswahl und ist offen. Er zeigt eine Größe
für alle Varianten nebeneinander, je zwei in einer Reihe, jede als Unterschied Variante − Basis zur
Uhrzeit des Zeitreglers, alle mit derselben Skala (fest aus dem Katalog oder 98. Perzentil aller
gezeigten Karten); blau kühler, rot wärmer. Basis ist der Ist-Zustand mit Modus und Wetter der oben
gewählten Simulation. Vorgewählt sind alle Varianten mit gleichem Modus und gleichem Wetter, denn nur
dann zeigt der Unterschied allein die Maßnahme; andere lassen sich ankreuzen. Unter dem Namen steht
das Lernziel der Variante. Die Karten folgen Zeitregler, Größe und Auswahl; Varianten ohne Ausgabe
zu dieser Uhrzeit oder ohne die Größe werden genannt, nicht gezeigt.

**Vergleich mit Simulation** (Erweitert) ist etwas anderes: zwei beliebige Simulationen
gegenüberstellen, etwa LES gegen Oberflächenmodus, zwei Wetterlagen oder zwei Puffer. Ohne „Erweitert“
ist dieser Vergleich ausgeblendet und zurückgesetzt.

**Ansicht als Link:** Die Adresse im Browser enthält nach `#` die aktuelle Ansicht (Standort,
Szenario, Simulation, Vergleich, Zeigen, UTCI/PT, Skala, Mittel, Uhrzeit). „Link kopieren“ legt sie
in die Zwischenablage. Wer den Link öffnet, sieht dieselben Karten, sofern Standort und Simulation
auf diesem Rechner vorliegen; fehlt etwas, gilt die Vorgabe. Messpunkte gehören nicht zum Link.

**Energiebilanz der Oberfläche:** Im Tagesgang steht unter den Größen „Energiebilanz der Oberfläche“.
Sie zeigt am ersten Messpunkt Strahlungsbilanz, fühlbaren und latenten Wärmestrom und
Bodenwärmestrom über den Tag (PALM `rad_net*`, `shf*`, `qsws*`, `ghf*` in W/m², Vorzeichen wie PALM
sie ausgibt). Daran sieht man, warum eine Fläche heiß wird: wohin die eingestrahlte Energie geht.
Den Bodenwärmestrom gibt es nur auf natürlichen Flächen (Landoberflächenmodell), nicht auf Dächern
und Wänden; er wird ab 0.9.3 ausgegeben, ältere Läufe haben ihn nicht.

**Bodentemperatur nach Tiefe:** Im Tagesgang unter „Zusammen“. Sie zeigt unter dem ersten Messpunkt die
Temperatur im Boden bzw. Belag von der Oberfläche bis knapp 3 m (PALM-Bodenschichten, Schichtmitten
0,5 cm bis 2 m), je Ausgabezeit eine Linie, früh blau bis spät rot, schwarz die Uhrzeit des Zeitreglers,
gestrichelt der gewählte Vergleich. Die Tiefe ist im Wurzelmaßstab gezeichnet, damit die dünnen oberen
Schichten lesbar sind. Daran sieht man, wie weit die Tageswärme eindringt, etwa unter Tartan gegen
Rasen. Werte gibt es nur auf Flächen des Landoberflächenmodells (Boden, Rasen, Pflaster,
Sportbeläge), nicht auf Dächern, Wänden und Wasser. Quelle ist die 3D-Ausgabe `t_soil`
(`land_surface_model_mod.f90`, `lsm_data_output_3d`); Fälle ab 0.9.7 geben sie aus, in beiden Modi.
Wandtemperaturen nach Tiefe gibt PALM als vier eigene 3D-Felder je Richtung aus
(`usm_t_wall_0` bis `_3`, `urban_surface_mod.f90`); sie sind nicht eingeschaltet, weil sie die Ausgabe stark
vergrößern.
- **Gefühlte Hitze (UTCI)** in den Farben der UTCI-Wärmebelastungsklassen (keine unter 26 °C,
  mäßig ab 26 °C, stark ab 32 °C, sehr stark ab 38 °C, extrem ab 46 °C; Klassen nach
  [Bröde et al. 2012](../../literatur/literatur.md#broede2012)) mit dem Flächenanteil jeder Klasse.
  Wahlweise die gefühlte Temperatur PT aus PALM (nur LES). PET wird nicht berechnet.
- **Strahlung auf den Körper (T_mrt)** und **Oberflächentemperatur** mit Farbskala und Mittel.

Jede weitere Ausgabe (Θ, Wind, Flüsse, PALM-BIO-UTCI …) zeigt die linke Karte unter „Ansicht“ →
„Ergebnis der gewählten Simulation“, mit den Kronen als Umriss.

**Unterschied** (Erweitert): „Vergleich mit Simulation“ wählen und „Zeigen: Unterschied zum Vergleich“. Alle Karten und die
Tagesgänge zeigen dann Simulation − Vergleich zur gleichen Uhrzeit: blau niedriger, rot höher,
weiß kein Unterschied; die Legende nennt den mittleren Unterschied im Hof in Worten.

**Messpunkte:** Klick in eine Ergebniskarte setzt einen Messpunkt (P1, P2 …), Ziehen eine Fläche
(F1 …, Mittelwert der Zellen). Bis zu acht; sie bleiben für den Standort im Browser gespeichert und
gelten für jede Simulation. Unter **Tagesgang** siehst du den zeitlichen Verlauf für die gewählte
Größe. Das Feld ist ohne Messpunkte anfangs eingeklappt und öffnet sich beim ersten Punkt oder
beim Aufziehen einer ersten Fläche. Die Punkte sind in allen Ergebniskarten eingezeichnet. Gibt es einen Vergleich (B, die
Basis bzw. „Vergleich mit Simulation“), wählt man „A und B“ (Vergleich gestrichelt) oder „Unterschied A − B“; als Grafik oder
Tabelle. Im Diagramm zeigt die senkrechte Linie die gewählte Modellzeit. Ein Klick in die Grafik
oder Ziehen an der Linie wählt die nächste verfügbare Ausgabezeit. Beim Loslassen lädt KlimaCheck
die Karten für diese Zeit. „CSV“ lädt die Werte herunter. Läuft die
gewählte Simulation noch, wachsen die Tagesgänge mit jeder neuen Ausgabe (alle 15 s geprüft).

Beim Wechsel der Simulation springt der Zeitregler auf die Ausgabe nächst 15 Uhr Ortszeit.
„Mittelwerte“ wählt die Mittel über das Ausgabeintervall statt der Momentanwerte. Die Werte sind auf den Kern
(Hof) beschränkt.

| Größe | Quelle | Bemerkung |
| --- | --- | --- |
| Θ 1,5 m, Wind 1,5 m | gemittelte Ausgabe (Ausgabeintervall) | im Oberflächenmodus Momentanwerte |
| UTCI (Karte gefühlte Hitze) | von KlimaCheck nachberechnet ([Bröde et al. 2012](../../literatur/literatur.md#broede2012) über pythermalcomfort): LES aus Θ, q, T_mrt und euklidischem Wind in 1,5 m, auf 10 m umgerechnet | beide Modi gleich gerechnet; „Mittelwerte“ nur bei Läufen ab Version 0.4 |
| T_mrt, UTCI PALM-BIO, gefühlte Temperatur PT (nicht PET) | BIO-Ausgabe, Momentanwerte | nur LES; PALM-BIO bildet den Windbetrag aus der Summe der Komponentenbeträge (siehe [Bewertung der externen Prüfung](../../external-review-bewertung.md), E1), daher nur zum Vergleich |
| T_mrt (Oberflächenmodus) | Strahlungsmodell, `rtm_mrt` (3D-Ausgabe) | Momentanwert im Vorlauf; Dächer ohne Wert |
| UTCI (Oberflächenmodus) | nachberechnet aus Luftvorgabe, q, `rtm_mrt`, 10-m-Profilwind | bedingter Modellwert; Luft und Wind vorgegeben, Messgüte separat nachzuweisen; Dächer ohne Wert |
| Θ (Oberflächenmodus) | unterste xy-Höhe, im Vorlauf vorgegebene Luft | höhere Ebenen werden im Vorlauf nicht fortgeschrieben |
| T_mrt, UTCI PALM-BIO Mittel | BIO aus gemittelten Eingängen | nur LES, ruhiger als Momentanwerte |
| Direkte Sonnenstrahlung (W/m²) | Strahlungsmodell, `rtm_rad_inswdir_up` (3D-Ausgabe) | direkte Sonne auf Boden und Dächer in beiden Modi; 0 W/m² im Gebäudeschatten, Teilschatten unter Baumkronen (LAD); Fälle nach `8de62fd` |
| Direkte Sonne (%) | aus `rtm_rad_inswdir_up`, geteilt durch das unverschattete Gebietsmaximum desselben Zeitschritts | 0 % im vollen Schatten, 100 % auf unverschatteter waagerechter Fläche, nachts 0 % |
| Sonnenstunden (h) | aus `rtm_rad_inswdir_up` und PALM-Sonnenhöhe über das Lauffenster (höchstens 24 h) | Summe der Intervalle mit Sonnenhöhe ≥ 3° und DNI = Wert / sin(Sonnenhöhe) > 120 W/m² ([WMO](../../literatur/literatur.md#wmo_wmdr_sunshine); die 3°-Grenze ist eine Annahme); im Tagesgang an Messpunkten kumulativ. Gezählt wird der Momentanwert je Ausgabezeit mal Ausgabeintervall: Jeder Wechsel Sonne/Schatten ist um bis zu ein halbes Intervall unsicher. In der LES nur das Lauffenster (z. B. 9–18 Uhr), nicht der ganze Tag |

**Vergleich:** Differenz Fall − Vergleich zur **gleichen Ortszeit**, blau negativ, rot positiv.
Fehlt dem Vergleich das Zeitmittel (Oberflächenmodus), nehmen Karten und Tagesgang dort den
Momentanwert; fehlt die Größe ganz, zeigt der Tagesgang die Simulation ohne Vergleich und sagt es.
Die Oberfläche warnt, wenn Modus, Meteo-Profil oder h_max der beiden Fälle verschieden sind;
dann enthält die Differenz mehr als die Wirkung der Maßnahmen.

**Vorzeichen und Zeitpaare in Karte und Bericht sind verschieden.** Unter **Maßnahmen vergleichen** zeigen die Karten
Variante − Basis: Ist die Basis der Ausgangszustand, erscheint eine Abkühlung durch die
Maßnahme blau (negativ). Der Vergleichsbericht (`klimacheck_web.bericht … --vergleich` bzw. der Knopf **Vergleichsbericht**
unter **Simulationen vergleichen**, A − B) rechnet dagegen **Basislauf − Szenariolauf**;
dieselbe Abkühlung steht dort positiv. Karten paaren die Ausgaben
nach gleicher Ortszeit, der Bericht nach Ausgabeindex und nennt beide Ortszeiten. Bei Läufen mit gleichem
Ausgabeplan ergeben beide Wege dieselben Paare.

Turbulenz macht Momentanwerte einzelner Zellen unruhig. Zwei LES-Läufe derselben Szene
weichen schon voneinander ab (vorläufige Abschätzung aus einem Laufpaar in der Methode); eine
belastbare Schwelle, ab wann ein Zellunterschied echt ist, steht noch aus. Für Aussagen
Flächenmittel und die gemittelten Größen verwenden.

### Größen in der Ergebnisansicht

**Erklärung mit Grafik:** Der Knopf **i** neben „Ansicht“, neben der Größe im Tagesgang und bei
„Maßnahmen vergleichen“ sowie in den drei Kartentiteln öffnet ein Fenster: was die gewählte Größe ist,
wovon sie abhängt, mit einer Schemazeichnung (keine Modellergebnisse). Dieselben Texte stehen am Ende
dieser Hilfe unter „Größen erklärt“; Quelle ist `web/klimacheck_web/groessen.json` (`themen`), die
Grafiken liegen in `web/klimacheck_web/static/groessen/`.

Die Auswahllisten („Ansicht“ links, Größe im Tagesgang) sind nach Gruppen geordnet: Komfort,
Strahlung, Oberfläche, Luft und Energiebilanz. Zeigt der Mauszeiger
auf eine Größe, erklärt ein kurzer Text in einfachen Worten, was sie bedeutet; nach der Wahl steht er
im Tooltip der Liste. Gruppen, Einheiten, Skalen und Erklärungen stehen in
`web/klimacheck_web/groessen.json`.

Im Oberflächenmodus fehlt „Lufttemperatur 2 m“ (ab 0.9.25): PALMs 2-m- und 10-m-Diagnosen bleiben im Vorlauf auf
dem Anfangsprofil (siehe [Methode, Ausgabe](../../palm/methode-les-tagesgang.md)); in der Rohausgabe sind sie so
beschriftet.

Normal: T_mrt, UTCI, Wind, **Lufttemperatur 2 m** (PALM `ta_2m*`: Temperatur 2 m über der jeweiligen
Oberfläche, mit dem Druck dieser Höhe) und Oberflächentemperatur. Mit „Erweitert“ zusätzlich die
potentielle Temperatur Θ. **PALM-Originalfelder** zeigt einzelne Felder aus den
NetCDF-Ausgaben in ihrer gespeicherten Einheit. Die Bezeichnung nennt Lage und Zeitbezug:

| Zusatz | Bedeutung |
| --- | --- |
| „Ebene x m über dem tiefsten Punkt“ | waagerechter Schnitt in fester Höhe über dem tiefsten Punkt des Gebiets; über höherem Gelände liegt die Ebene im Boden und ist leer |
| „n. Gitterebene über Grund (geländefolgend)“ | Maskenausgabe der LES, folgt dem Gelände (1. Ebene = 0,5 m, 2. = 1,5 m bei 1 m Gitter) |
| „an der Oberfläche bzw. 2 m/10 m über Grund“ | PALM-Größen mit `*`: ein Wert je Säule, an der Oberfläche (z. B. `tsurf*`) oder als Diagnose 2 m bzw. 10 m über ihr |
| „Momentanwert“ | Wert genau zum Ausgabezeitpunkt (turbulent, unruhig) |
| „Mittel über das Ausgabeintervall“ | Mittel über das Ausgabeintervall vor dem Ausgabezeitpunkt (ruhiger, für Vergleiche besser) |

Wasserflächen haben die
Wassertemperatur des Falls (Messreihe, Meteo-Profil `wasser_t` oder Standortwert `wasser_t`; ohne Wert
bricht der Fallbau ab, statt PALMs 9,85 °C zu nehmen).

## 11. Logs und Protokoll

- **Protokoll:** Jede Änderung (Szenario angelegt, Maßnahme, zurückgenommen, importiert,
  gelöscht, Meteo-Profil, Fall gebaut mit Befehl, Lauf gestartet, fertig, abgebrochen) und
  jede abgelehnte Eingabe oder jeder Fehler wird als eine JSON-Zeile mit UTC-Zeit in
  `KC_PROTOKOLL` geschrieben. Die Oberfläche zeigt die letzten Einträge des Standorts.
- **Befehle:** Jeder Eintrag, hinter dem ein Kommandozeilenbefehl steht, trägt ihn im Feld `befehle`
  als kopierbare Zeile: Fallbau (`fall_bauen.py` mit allen Optionen), Lauf eingereiht (die
  Befehle des Laufs: `pmeteo`, Strahlung einfügen, `palmrun`), Batch angelegt (geplante Fallbauten)
  und eingereiht, Log im Editor (`xdg-open`). Mit „Erweitert“ steht der letzte Befehl
  unter der Statuszeile; der Reiter „Logs“ listet alle mit „kopieren“ (`/api/befehle`). Wer einen
  Schritt ohne Oberfläche wiederholen will, nimmt die Zeile von dort.
- **Lauf-Logs:** „Log“ in der Tabelle zeigt im Reiter „Logs“ die letzten 200 Zeilen von
  `palmrun.log`, `pmeteo.log`, `fall_bauen.log` oder `starten.log`. **Im Editor öffnen** oder ein
  Doppelklick auf den Text öffnet die ganze Datei im Standardeditor des Rechners (`xdg-open`; der
  Server läuft lokal). Bei von Hand gestarteten Läufen wird `KC_PALM_ARBEIT/<fall>.log` gezeigt.
  Was KlimaCheck selbst schreibt (Baulog, Ablage, Import-Log, `HERKUNFT.md` des OpenData-Imports), steht in der
  Sprache, in der der Lauf oder Import gestartet wurde. `palmrun.log` und `pmeteo.log` stammen von PALM und
  PALM-meteo und bleiben im Original.

## 12. Schaltflächen

| Bereich | Schaltfläche | Wirkung |
| --- | --- | --- |
| Untersuchungsgebiet | Standort, Szenario | Standortpaket bzw. Szenario laden (`ist` = Ist-Zustand) |
| Untersuchungsgebiet | + Projekt | neues Projekt am selben Standort mit eigenen Varianten und Ergebnissen sowie gemeinsamer Basis, Plänen und Klima |
| Kopf | Lernpfad | Zugewiesene Aufgabe öffnen |
| Kopf | Fall planen | Fallformular öffnen |
| Kopf | Erweitert | weitere Einstellungen ein- oder ausblenden |
| Jede Spalte | einklappen / Griff am Rand | Spalte an den Rand klappen bzw. wieder aufklappen |
| Kopf | Hilfe | diese Seite |
| Untersuchungsgebiet | Ansicht | Material, Herkunft oder Gebäudehöhe |
| Untersuchungsgebiet | +, −, Ganz (Strg + Mausrad) | Karte vergrößern, verkleinern, ganzes Gebiet |
| Ergebniskarten | −, +, ⟲, ⤢ | vergrößern, verkleinern, ganze Karte; ⤢ eigenes Fenster (verschieben, Größe ziehen, Esc schließt) |
| Untersuchungsgebiet | Luftbild, Deckkraft, Overlay wählen | Luftbild einblenden oder ein georeferenziertes GeoTIFF als Zeichenvorlage auswählen und hochladen |
| Szenario | Anlegen | neues Szenario als Kopie des gewählten |
| Szenario | Export / Import | Szenario als JSON herunterladen bzw. aus JSON anlegen (geprüft) |
| Szenario | Archivieren / Wiederherstellen | Variante in die Gruppe „Archiv“ verschieben oder zurückholen. Dateien und Ergebnisse bleiben erhalten. |
| Szenario | Beschreibung, Lernziel, Speichern | Text zur Variante in der Szenariodatei ablegen |
| Maßnahmen | Info | Klick zeigt Details der Stelle |
| Maßnahmen | Letzte Maßnahme zurücknehmen | Rückgängig (vorher im Reiter Szenario) |
| Maßnahmen | Belag / Bodenprofil | Unter **Form** Rechteck, Polygon oder Kreis wählen und die Fläche kartieren |
| Maßnahmen | Neubau, Abriss, Gebäude ändern | Gebäude zeichnen (Höhe, Typ, Material), abreißen, ganzes Gebäude ändern |
| Maßnahmen | Vegetation malen | Baumzellen, Hecke oder entfernen im Kreis (Stufe 1) |
| Maßnahmen | Baum / Baum entfernen | Ellipsoidbaum setzen bzw. nächsten entfernen (Stufe 2) |
| Maßnahmen | PALM-Baum / PALM-Baum entfernen | Baum einer Gattung über palm_csd (Stufe 3) |
| Simulation | Wetter, Tagesgang | Wetterprofil wählen, Tagesgang als Grafik |
| Simulation (erweitert) | Als Profil speichern | eigene Wetterwerte speichern |
| Simulation (erweitert) | Modus, Puffer, Fenster, Tag, winddamp, unvollständige Bäume | Einstellungen der Simulation |
| Simulation | Fallrezept erstellen und prüfen | Auswahl einfrieren, Rezept anzeigen und herunterladen |
| Simulation | Nur Eingaben bauen / Mit diesem Rezept starten | angezeigtes Rezept bauen; optional in die Warteschlange einreihen |
| Tabelle | Starten / Neu starten | vorbereitete oder abgebrochene Simulation starten |
| Ergebnisse | Herunterladen | abgelegte Ergebnisse als ZIP; Rohpaket (alle Lauf-Dateien) auf dem Server packen und als tar laden, mit Prüfsumme |
| Tabelle | Profile | Randprofile Θ, q, Wind je Stunde als Grafik oder Tabelle |
| Tabelle | Bericht | Laufbericht im neuen Tab (nur abgelegte Läufe) |
| Tabelle | Notiz | Zweck, Tags und Text zum Lauf nachträglich festhalten (`<fall>_notiz.md`) |
| Tabelle | Log (erweitert) / Warum? | Logs zeigen / Fehlerzeilen eines Abbruchs |
| Tabelle | Löschen | Simulation mit Eingaben, Ausgabe und Logs endgültig löschen (nach Rückfrage; nicht während des Laufs, nur von KlimaCheck gebaute Fälle) |
| Logs (erweitert) | Neu laden, Im Editor öffnen, Doppelklick | Log aktualisieren bzw. im Standardeditor öffnen |
| Ergebnis | Simulation, Mittelwerte, Zeit | Simulation und Uhrzeit wählen |
| Ergebnis | Maßnahmen vergleichen: Größe, Basis, Varianten, Neu laden | jede Variante als Unterschied zum Ist-Zustand nebeneinander |
| Ergebnis (erweitert) | Vergleich mit Simulation, Zeigen | zwei beliebige Simulationen; „Unterschied zum Vergleich“ zur gleichen Ortszeit |
| Ergebnis | i neben Auswahllisten und Kartentiteln | Erklärung der gewählten Größe mit Grafik |
| Ergebnis | Reiter Maßnahmen vergleichen, Simulationen vergleichen, Eine Simulation | Ansicht wählen |
| Ergebnis | Simulationen vergleichen: B, Gruppen, Neu laden | alle Größen A, B, A − B und Tabelle |
| Ergebnis | Für QGIS exportieren | GeoTIFF, QML, GeoPackage, CSV als ZIP und unter KC_DATEN/exporte |
| Ergebnis | Skala, Link kopieren | feste oder datenbasierte Farbskala; Link auf die aktuelle Ansicht |
| Maßnahmen | Fassade begrünen, Dach begrünen | Grünanteil an Wänden bzw. Dächern über Gebäude ziehen |
| Bearbeiten | Ansicht → Schattenwurf / Sonnenstunden, Uhr, Abspielen | Schatten des Bearbeitungsstands ohne Simulation |
| Simulation (erweitert) | Puffer (Schieber), Umgebung m, Transpiration | Puffer als Faktor · h_max; Verdunstung der Kronen an/aus |
| Spalten | Trennlinie ziehen, Doppelklick | Spaltenbreite ändern bzw. zurücksetzen |
| Ergebniskarten | Auswahl über der ersten Karte | UTCI (KlimaCheck) oder PT (PALM, nur LES) |
| Ergebniskarten | Klick / Ziehen in eine Karte | Messpunkt bzw. Fläche setzen |
| Bearbeiten | Ansicht → Ergebnis … | jede Ausgabegröße der gewählten Simulation in der linken Karte |
| Messpunkte | Größe, Ansicht, CSV, Alle entfernen, × | Tagesgang wählen, als Grafik/Tabelle, herunterladen, Punkte entfernen |

## 13. Bekannte Grenzen

- Sonnensegel fehlen als Maßnahme (Fassaden- und Dachbegrünung, Gebäude gibt es).
- Die Baumbibliothek enthält nur Werte mit Literaturquelle; fehlt ein Wert, gilt die palm_csd-Vorgabe.
- Keine Gruppensitzungen und keine Anmeldung; alle Nutzer teilen sich einen Zustand, der Server ist nur lokal
  erreichbar.
- Speicherbedarfe werden vor dem Start geschätzt; unerwartetes Wachstum anderer Programme kann die freie Reserve verringern.
  In diesem Fall werden keine weiteren Fälle zugelassen; bestehende Simulationen werden nicht automatisch beendet.
- Keine Prüfung gegen Messungen. Der Antrieb ist ein idealer Tag oder eine gemessene Reihe; TRY ist noch nicht
  als Antrieb eingebunden.
- Die Oberfläche bildet das Gitter nordorientiert ab; ein gedrehter Hof braucht das umschließende
  Rechteck.

## Literatur

Alle Angaben mit Prüfvermerk in [literatur.md](../../literatur/literatur.md):
[Maronga et al. 2020](../../literatur/literatur.md#maronga2020),
[Kadasch et al. 2021](../../literatur/literatur.md#kadasch2021),
[Fröhlich und Matzarakis 2020](../../literatur/literatur.md#froehlich2020palm),
[Zheng et al. 2021](../../literatur/literatur.md#zheng2021les),
[Holzworth 1964](../../literatur/literatur.md#holzworth1964),
[Bröde et al. 2012](../../literatur/literatur.md#broede2012),
[Heldens et al. 2020](../../literatur/literatur.md#heldens2020),
[Lalic und Mihailovic 2004](../../literatur/literatur.md#lalic2004),
[Markkanen et al. 2003](../../literatur/literatur.md#markkanen2003),
[palm_csd](../../literatur/literatur.md#palm_csd_25_10),
[PALM-Quelltext und -Dokumentation](../../literatur/literatur.md#palm_src_docs_25_10).
