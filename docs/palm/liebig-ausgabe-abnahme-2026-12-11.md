# Liebig: Ausgabe und Schnittanzeige am 11.12.2026

Prüfstand: Basiscommit `1174a2b` mit den uncommittierten Änderungen an
Schnittanzeige und Datenpfadweitergabe. Geprüfter Lauf:
`kc_liebig_ist_v0_2_0_3`, Projekt `liebig`, Szenario `ist`.

## Tatsächlich vorhandene Ergebnisse

Der Lauf hat Status `done` und den Abschlussmarker `FERTIG`. Die letzte
gespeicherte Volumenausgabe liegt bei Modellzeit 32400,187 s, entsprechend
dem regulären Ende um 18 Uhr mit dem letzten Modellzeitschritt.
Die Endzeitkorrektur ist damit im echten Fortsetzungslauf wirksam; der
frühere Abbruch mit `MSN0005` ist beim letzten Abschnitt nicht erneut eingetreten.

Die eingefrorenen Fallangaben nennen Ausgabestufe **`standard`**,
146 `data_output`-Einträge und 37 angeforderte Flächengrößen.
Das Fallrezept enthält `standard-v1` und keine Anforderung von `all`.
Volumen-, Horizontal-, Masken-, Flächen-, Profil- und Zeitreihendateien
sind im Jobordner vorhanden. Der Zuschnitt meldet 201 verarbeitete Dateien,
44647,4 MiB vor und 5091,3 MiB nach Zuschnitt und Komprimierung.

`standard` und `all` sind verschiedene Anforderungen an PALM. Eine
Anzeigeerweiterung kann gespeicherte Felder erschließen, aber keine
nicht angeforderten Richtungs- oder Wandschichtfelder nachträglich erzeugen.

## Ursache der alten Fünferauswahl und Korrektur

`schnitte.py` beschränkte Metadaten und Extraktion auf `theta`, `q`, `u`,
`v` und `w`. Der Ausgabekatalog des Fallbaus war bereits erweitert;
der Schnittleser war es nicht. Am selben abgeschlossenen Lauf liefert
der unveränderte Leser aus `1174a2b` fünf Größen, der korrigierte Leser 41.

Die Auswahl kommt jetzt aus allen gespeicherten numerischen Volumenfeldern
mit Zeit- und X/Y/Z-Koordinaten. Für diesen Lauf sind 39 gemittelte Felder
und zwei nur momentan gespeicherte Felder (`pcm_lad`, `pcm_bad`) verfügbar.
Die Anzeige gruppiert Luft/Strömung, Boden, Pflanzen, Strahlung und
Gebäudeflächen im Raster. Weitere Namen bleiben als PALM-Größen mit
gespeicherter Einheit zugänglich; es gibt keine neue feste Auswahlliste.

Bodenfelder verwenden ihre negativen, absteigend gespeicherten Tiefen
unter der örtlichen Bodenoberfläche; die Werte werden beim Sortieren der
Achse mitgeführt. Pflanzenfelder behalten `zpc_3d`. U/V/W bleiben auf
ihren versetzten Gittern. Bekannte Temperaturfelder werden von K nach °C,
q von kg/kg nach g/kg umgerechnet. Andere Einheiten bleiben erhalten.
Null-Kelvin-Leerstellen der Boden- und MRT-Ausgabe werden ausgeblendet;
ein allgemeiner Grenzwert, der beispielsweise gültige Druckwerte entfernen
könnte, wird nicht verwendet.

## Tatsächlich ausgeführte Prüfungen

Die abschließende Auswahl umfasst 107 bestandene Tests, davon drei
ASGI-Tests mit der unten bezeichneten Ersatz-Ausführung ohne Thread-Pool.

- Alle 41 Felder des echten, zugeschnittenen Falls als XZ-Schnitt zum
  letzten Ausgabezeitpunkt gelesen und unabhängig direkt aus NetCDF an
  denselben gespeicherten Positionen nachgerechnet. Kein abweichender
  gültiger Wert nach den ausdrücklich genannten Einheitenumrechnungen.
- Analytische künstliche Felder für Luft-, Pflanzen- und absteigendes
  Bodengitter; alle drei Schnittebenen, versetzte Komponenten, unbekannte
  Variablennamen, Druckwerte über 100000 Pa und Mittelwert-/Momentanwahl.
- Das echte JavaScript-Schnittmodul mit DOM-Testdouble geprüft:
  zusätzliche Größen, Gruppierung, Auswahlwechsel und negative Bodentiefen.
- API- und Profiltests als ASGI-Anfragen mit synchroner Endpunktausführung
  im Testprozess (`KC_TEST_OHNE_THREADS=1`). Der reguläre Thread-Pool-Test
  lief in dieser Umgebung in das bereits bekannte AnyIO-Zeitlimit.
  Diese Ersatzprüfung ist keine Abnahme des laufenden Webservers.

Prüfaufruf für Komponenten, Sprache und die ausdrücklich gekennzeichnete
ASGI-Ersatzprüfung:

```bash
KC_TEST_OHNE_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:scripts \
  .venv/bin/python -B -m unittest web.tests.test_schnitte web.tests.test_batch \
  web.tests.test_palmteile web.tests.test_pipeline \
  web.tests.test_ergebnisse_zuschnitt web.tests.test_sprachmodul \
  web.tests.test_werkzeuge
```

Der zusätzliche bestehende Node-Gesamttest `test_ergebnis_ui.js` scheitert
hier beim Start seines Python-Unterprozesses mit `EPERM`; er wird nicht als
bestanden gezählt. Der neue Schnitt-UI-Test läuft ohne diesen Unterprozess.
Die Browserbedienung der erweiterten Auswahl ist noch zu prüfen.

## Zweiter Befund: Abschlussablage

`ablegen.log` meldet eine Ablage unter der Benutzer-Standardwurzel statt
unter der konfigurierten Datenwurzel und den Analysefehler
`Standort 'liebig' unbekannt`. Beim Abarbeiterstart über `--konfig` waren
die Pfade zwar im Laufprozess bekannt, aber nicht vollständig an dessen
Unterprozesse weitergegeben worden.

Die Korrektur setzt Datenwurzel, Paket-, Szenarien- und Protokollpfade in
der Kindprozessumgebung aus der effektiven Konfiguration. Ein eigener
Test gibt absichtlich falsche geerbte Pfade vor und prüft sowohl die
gestartete Umgebung als auch die daraus wiederhergestellte Ablagekonfiguration.

Die erneute korrekte Ablage und Prüfung der Berichtspakete steht aus.
Sie kann nach Übernahme der Korrektur aus dem bestehenden Job erneut
erzeugt werden. Dafür im normalen Betreiberterminal Daten- und Jobwurzel
explizit auf die tatsächlich verwendeten Ordner setzen und die bestehende
Ablagefunktion aufrufen:

```bash
KC_DATEN="$datenwurzel" KC_PAKETE="$datenwurzel/pakete" \
  KC_SZENARIEN="$datenwurzel/szenarien" KC_JOBS="$jobwurzel" \
  PYTHONPATH=core:web .venv/bin/python -B -m klimacheck_web.ablegen \
  kc_liebig_ist_v0_2_0_3 --git
```

`datenwurzel` bezeichnet die konfigurierte Datenwurzel mit dem Projekt
`liebig`, `jobwurzel` den Elternordner des vorhandenen Jobs. Die
Fehlablage in der anderen Wurzel wird dabei nicht gelöscht.

Es wurden keine vorhandenen Lauf- oder Archivdateien durch diese Diagnose
verändert. Flächenausgaben, Profile und Zeitreihen sind eigene Datenformen;
die Erweiterung des Volumenschnitts ersetzt keinen eigenen Flächenleser.
Die Diagnose ist keine empirische Validierung und keine vollständige
Abnahme sämtlicher Ergebniswege.
