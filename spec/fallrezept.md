# Vorgelagertes Fallrezept, Versionen 1 und 2

`<fall>_rezept.json` ist die verbindliche Eingabe des Fallbaus. Es liegt vor dem
Lesen der Modellgeometrie und vor dem Schreiben von PALM-Eingaben vor. Das spätere
`<fall>_fall.json` dokumentiert abgeleitete Größen und verweist auf das Rezept.
`projekt.json` plant weiterhin Varianten × Klima × Rechenprofile; jeder daraus
vorbereitete Batchfall erhält dasselbe Fallrezept wie ein Web-Einzelfall.

Der Vertrag wird in `core/klimacheck_core/fallrezept.py` geprüft. Alle Felder der
folgenden Abschnitte sind ausdrücklich vorhanden, einschließlich `null` für
eine nicht gewählte Alternative oder eine benannte automatische Ableitung.
Unbekannte Felder, falsche Typen, ungültige Kombinationen und Versionen werden
vor dem Bau zurückgewiesen.

## Meldungen beim Arbeiten mit Rezepten

Beim Vorbereiten, Öffnen, Herunterladen, Kopieren oder Ausführen eines
Fallrezepts liefert die Web-API für fachliche Ablehnungen den Fehlercode,
typisierte Parameter und den Text in der gewählten Sprache unter `message`.
`detail` bleibt als deutscher Kompatibilitätstext erhalten. Bei einem
Dateifehler darf der Dateiname angezeigt werden. Serverpfade und die
technischen Details der JSON-Dekodierung stehen im Protokoll.
Die Feldnamen in einer Liste erwarteter JSON-Schlüssel entsprechen dem
gespeicherten Rezeptvertrag. [Meldungsregister](../docs/i18n/meldungscodes.csv)

## Felder

| Abschnitt | Inhalt |
| --- | --- |
| `version`, `fall`, `jobs` | Vertragsversion, Fallkennung, Jobwurzel |
| `projekt` | Projektkennung, Domain/Basismodell, Szenarioname |
| `eingaben` | Paket oder Legacy-Static, eingefrorenes Szenario, ideales Wetter oder Messreihe |
| `rechnung` | Sämtliche bisherigen Fallbauparameter mit aufgelösten Vorgaben, in Version 2 zusätzlich `palm` |
| `ausgabe` | ausdrücklich gewähltes Ausgabeprofil `standard-v1` der bisherigen Vorlagen |
| `ausfuehrung` | PALM-Arbeitsordner, palmrun und dessen Optionen, pmeteo-Umgebung; `null` bei reinem CLI-Fallbau ohne Startkonfiguration |
| `laufkennzeichnung` | Domain, Zweck, Tags und deren Herkunft |
| `notizen` | zusätzliche Textmetadaten, keine Überschreibung von Rechenparametern |
| `pruefsummen` | SHA-256 der verwendeten Eingabedateien, einschließlich Abwesenheit optionaler Paketdateien, und der Jahresdaten des Bodenstarts (HOSTRADA-Monate, für den Boden gelesene TRY- oder Messreihe; Projektleiter 22.12.2026) |

Die bisherigen Rechenvorgaben stehen in `fallrezept.VORGABEN`. Zeitangaben
sind Ortszeit mit ausdrücklichem UTC-Versatz. Räumliche Werte sind Meter,
Pufferfaktoren ausdrücklich Vielfache von h_max. Bei `hmax=null` gilt die höchste
Oberkante der gewählten Szene. Ein gesetzter Höhenanker dient als Untergrenze.
Die Web-Fallvorbereitung trägt bei fehlendem Festwert einen Projektanker ein.
Der Beginn der vertikalen Gitterstreckung liegt bei mindestens 20 m. Der
Fallbau berücksichtigt dabei die tatsächlich gewählte Oberkante, das Relief
des zugeschnittenen Pakets und den feinen Puffer.
[Vertikales Gitter](../docs/palm/methode-les-tagesgang.md#62-vertikales-gitter)

`sonne_ab=null` verwendet `von` und `bis`. Sonst bestimmt
die letzte Minute mit Sonnenhöhe über der Schwelle das Fensterende, auf
eine volle Ortsstunde aufgerundet (Vorgabe 1,5°, DECISIONS 21.12., S0-9).
Bei LES und RANS beginnt das Antriebsfenster um 00:00 Ortszeit
(Projektleiter, 22.12.2026). Eine
eingestellte kürzere Rechendauer kann den Lauf früher beenden. Im
Oberflächenmodus endet der Vorlauf an der berechneten Endstunde.
`wasser_temperatur=null` übernimmt
die vorhandene Wetter-/Messreihenregel; erforderliche fehlende Werte bleiben
ein Fehler. `wind_min` ist der Mindestwind des Falls in m/s (0 bis 10, DECISIONS W1), nur mit
Messreihe und nur bei Oberflächenmodus und RANS; `null` gilt die Vorgabe der Rechenart: Oberflächenmodus
0,5 m/s, RANS 2 m/s (`fallrezept.MINDESTWIND_VORGABE`). Neue LES-Fälle rechnen immer mit dem gemessenen Wind:
`null` und 0 zulässig (gespeichert wird 0), über 0 lehnen die Fallanlage und der Direktaufruf ab
(`fallrezept.mindestwind_les_pruefen`, Ergänzung F2 vom 23.12.2026). Angewandt wird je Stunde
`max(wind_gemessen, wind_min)` genau einmal beim Anlegen des Rezepts, in der Oberfläche wie im Direktaufruf von
`fall_bauen.py` (`antrieb.mindestwind_anwenden`, F1): Die Reihenkopie im Jobordner trägt danach `wind`,
`wind_min`, `wind_min_herkunft` und `wind_angehoben`, das Rezept die Zahl; der Fallbauer liest nur diese Kopie.
Vorhandene Rezepte, auch LES mit `wind_min` über 0, bleiben lesbar und baubar (F3). Der Idealtag bleibt
unverändert (`wind_min` dort ein Fehler).

`vorlauf_verfahren` wählt, wie die Vorlauf-Luft von PALM (`spinup_pt_mean`,
`spinup_pt_amplitude`) an die Vorlaufwerte angepasst wird. Das
Anpassungsfenster endet bei Modellzeit null. Seine Länge ist die auf volle
Stunden aufgerundete Vorlaufdauer, mindestens 24 Stunden. Beide
Endpunkte zählen mit. `extreme`
trifft Tmin und Tmax genau, `wettergang` gleicht die Stundenwerte
nach kleinsten Quadraten an (DECISIONS 21.12., S0-4). Vorgabe `null`: nach Antriebsart,
Messreihe (`eingaben.antrieb_reihe`) `wettergang`, Idealtag `extreme`
(`fallrezept.VORLAUF_VORGABE`); der Fallbau löst sie auf und hält
`vorlauf_luft.verfahren_herkunft` (`rezept` oder `vorgabe_antriebsart`) fest. Die Vorlaufdauer ist in
allen Rechenarten 24 h, einstellbar über `palm.surface_spinup_h` (S0-8). Das Feld kam nach dem
ersten Rezeptvertrag hinzu. Bei älteren Rezepten ergänzt der Leser Vorgaben
für die fehlenden Rechenfelder aus `fallrezept.NACHGETRAGEN`. Fehlt
`vorlauf_verfahren`, gilt `null` und damit die Vorgabe der Antriebsart.
Datei und Prüfsumme bleiben erhalten. Die Strukturprüfung weist unbekannte
Felder und fehlende Pflichtfelder zurück.

`druckloeser` (nur LES, creu 28.12.2026): `nach_prozessen` ist die Vorgabe neuer LES-Rezepte
(`fallrezept.vorbereiten`); der Fallbau setzt `psolver = 'poisfft_sm'` ab 8 Prozessen (`palm_prozesse`), sonst
`'poisfft'`, und hält das Ergebnis in `<fall>_fall.json` unter `druckloeser` fest. `poisfft` erhalten Kopien alter
LES-Rezepte (`fallrezept.druckloeser_kopie`); Kopie und Kurspfad übernehmen sonst den Wert der Vorlage. Oberfläche
und RANS tragen `null`. Das Feld kam nach dem ersten Rezeptvertrag hinzu (`fallrezept.NACHGETRAGEN`): Gespeicherte
Rezepte ohne das Feld erhalten beim Lesen `null`, bauen ohne `psolver`-Zeile, also mit der PALM-Vorgabe `poisfft`;
Datei und Prüfsumme bleiben unverändert.

### PALM-Parameter für Forschungsläufe

`rechnung.palm` enthält geprüfte Abweichungen von den Vorgaben aus
`core/klimacheck_core/palm_parameter.py`. Der Fallbauer verwendet dasselbe Objekt
für die Namelist, die vertikalen Modellstufen und die PALM-meteo-Eingaben.
Ein Rezept ohne dieses Objekt hat Version 1. Beim Kopieren und Bauen bestehender
Version-1-Rezepte bleiben deren Dateien und Prüfsummen erhalten.

| Gruppe | Einstellbare Werte |
| --- | --- |
| Gitter | Horizontale Zellteilung auf Standortpaketen, `dz`, Streckung, feiner Bereich und Domainhöhe |
| Atmosphäre und Numerik (LES) | Temperaturgradient oberhalb der Mischungsschicht, obere Grenze des logarithmischen Windprofils, LES-Turbulenzschließung, Anregungsstörungen, Rayleigh-Dämpfung und maximaler Zeitschritt |
| Zeit und Ausgabe | Oberflächenvorlauf, atmosphärische Einlaufphase, Ausgabeintervall, Mittelungsfenster Ausgabeumfang `output_level` und Standardfall `standard_case` (`school_lab`, `urban_adaptation`, `forest_stand` mit Pflicht `soil_moisture` und Kronen, `expert`; die Vorgaben des Standardfalls stehen danach ausdrücklich in den Parametern; Ausgabestufen `minimal` für Oberfläche und RANS, `standard` oder `all` für die LES; Vorgabe je Rechenart; Stufen nach [ADR 0006](../docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)) |
| Strahlung, Boden und Vegetation | Strahlungsintervall und Reflexionen, Anfangstemperatur und Feuchte in acht Bodenschichten, tiefe Bodentemperatur und Kronenwiderstand |

Die optionale horizontale Zellteilung übernimmt die Daten der ursprünglichen
Zelle flächentreu in ihre Unterzellen. Sie erhöht die Rechenauflösung. Die räumliche
Information des Standortpakets bestimmt weiterhin die aufgelöste Eingabegeometrie.
Unterschiedliche Rechengitter bleiben durch die Prüfung vor Karten- und
Berichtsvergleichen erkennbar. `rechnung.modus=rans` verwendet experimentell
`TKE-l` mit vorgegebenen Anfangsprofilen und periodischen Seitenrändern. Die
horizontalen Windkomponenten erhalten ein logarithmisches Höhenprofil. Die
Vorgabe von 15 Minuten wird im Rezept gespeichert. Die Rechenart steht im
Forschungsablauf zur Verfügung. [Annahmen und Referenzfälle](../docs/palm/experten-referenzfaelle.md)

Der Oberflächenvorlauf zählt bis Modellzeit null. Die atmosphärische Einlaufphase
beginnt danach und verschiebt den Beginn der LES-Ausgaben. Der Fallbauer prüft
Ausgabe- und Mittelungsintervalle gegen das tatsächliche Zeitfenster. KlimaCheck
bestimmt die Starttemperatur an den Mittelpunkten der acht PALM-Bodenschichten.
Im Oberflächenmodus und in RANS gehen die Schichtwerte in die Namelist, bei LES
in die PALM-meteo-Eingaben. In beiden Übergabewegen stehen auch die acht
Startfeuchten. Details zur PALM-Zeitsteuerung und den
Bodenschichten stehen in der [Namelist-Referenz](../docs/literatur/literatur.md#PALMDevelopers25_10Documentation).

Das Bauprotokoll nennt die gespeicherten Abweichungen und die Prüfsummen der
erzeugten Namelist und, in der LES, der PALM-meteo-Konfiguration. Der Laufbericht
zeigt die im Rezept eingestellten Forschungsparameter.

JSON-Eingaben werden vor dem Bau neben dem Rezept eingefroren. Basisraster
werden nicht kopiert oder in das Code-Repository aufgenommen: ihre Dateien
werden blockweise gehasht, nicht als Modellfelder geladen. Änderungen oder neu
hinzugekommene optionale Eingaben sperren den betroffenen neuen Bau. Eine
Prüfsumme ersetzt keine Quellen-/Lizenzdokumentation und keine Modellvalidierung.

Ein bereits vorhandenes eingefrorenes Rezept oder eine Eingabekopie wird nicht
mit anderem Inhalt überschrieben. Neue Web-/Batchbefehle binden zusätzlich den
Rezepthash. Ein geändertes Rezept verlangt eine neue Vorbereitung. Altfälle und
alte Startskripte werden nicht umgeschrieben; alte CLI-Argumente sind weiterhin
ein Eingang, der vor dem Bau in den gemeinsamen Vertrag übersetzt wird.

Aufrufe und Beispiele: [Werkzeuge](../docs/werkzeuge.md#vorgelagertes-fallrezept).

In der Weboberfläche entstehen neue Rezepte nur im fest eingehängten Fallformular unter
**Simulation planen** (**Fallrezept speichern**, `POST /api/fall/formular`); `POST /api/fall/vorbereiten`
entfällt seit dem 25.12.2026. Das Rezept wird angezeigt und als JSON zum Herunterladen angeboten; PALM-Eingabedateien
entstehen erst mit **Nur Eingaben bauen** oder **Mit diesem Rezept starten**.
Beide Aktionen verwenden ausschließlich das ausgewählte Rezept samt Hash.
Änderungen im Formular erfordern ein neues Rezept. Das Dropdown enthält
auch frühere Pläne desselben Projekts; gebaute Fälle haben zusätzlich einen
Rezeptknopf in der Simulationstabelle. Altfälle ohne Rezept werden nicht
nachträglich rekonstruiert. Projekt- und Unterrichtsrechte gelten auf allen Wegen.
Batchrezepte sind hier lesbar; ihr Bau/Start bleibt im Batch. Gleichzeitige
Web-Bauaufträge für denselben Fall werden durch eine Dateisperre zurückgewiesen.

## Fallformular und geführte Abläufe

**Simulation → Assistent** öffnet die fallbezogene Nutzer-GUI.
Der Simulationsassistent ist ein geführter Arbeitsweg für neue und gespeicherte
Fälle. Sein kleiner Einstiegsbutton liegt im Untertab Planen; Logs sind ein
eigener Untertab desselben Hauptreiters. Alle drei Varianten öffnen ein Fenster.
Die Tabs Überblick, Modell, Wetter, Rechnung und Prüfen bewahren Eingaben beim
Wechsel. Menschlich lesbare Felder, Einheiten, Auswahllisten und ausdrücklich
benannte automatische Ableitungen ersetzen die JSON-Handbearbeitung. Technische
Pfade, Ausgabeprofil und Prüfsummen verwaltet die Anwendung. Das Standard-
Ausgabeprofil bleibt fest; zusätzliche Ausgabeprofile werden nicht vorgetäuscht.

**Unverändert wiederholen** verwendet die gespeicherten
Rechenparameter und eingefrorenen Eingaben als Vorlage. **Als neues Rezept
speichern** erzeugt einen neuen Fall; vorhandene Rezepte und Ergebnisse bleiben
unverändert. Auch Batchrezepte können so eine eigenständige Kopie liefern.
Eine aktuelle Projektansicht wird dabei nicht als historische Geometrie ausgegeben.
Eigene ideale Wetterwerte benötigen das entsprechende Profilrecht. Datum und
Mindestwind einer bereits eingefrorenen Messreihe sind fest; ein anderer Ausschnitt
benötigt einen neuen Fall aus der verfügbaren Reihe. Gültige Quellprüfsummen sind
auch für eine Kopie erforderlich.

Die Abläufe Forschung, Unterricht und Entdecken verwenden denselben Vertrag.
Der gewählte Ablauf steht als `notizen.arbeitsablauf` im neuen Rezept. Die Abläufe
verwenden dieselben Modellbausteine und Berechtigungsprüfungen. Entdecken ist auf
Oberflächenrechnung ohne LES/Ensemble begrenzt; bestehende Rezepte bleiben unverändert.
Im Lehrprofil sind
feste Rechenwerte und die angebotenen Projekt-/Wetter-/Werkzeugauswahlen weiterhin
verbindlich. Browseranzeige und API prüfen diese Grenzen getrennt.

Ein eigener Lehrpfad liegt optional im Lehrprofil unter `darstellung.assistent`.
Er kombiniert die vorhandenen Formularmodule, eigene Texte/Grafiken und
Feldbeschriftungen. Der Rezeptvertrag und die technischen Parameternamen bleiben
dabei unverändert. [Baukasten-Anleitung](../docs/web/de/unterrichtsprofile.md#eigenen-lernpfad-zusammenstellen).
