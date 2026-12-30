# Vergleichsbericht

Der Aufruf `python -m klimacheck_web.bericht BASIS_LAUF --vergleich SZENARIO_LAUF`
legt die Rollen fest. Der Bericht rechnet **Basislauf − Szenariolauf**
(*Base run − Scenario run*). Positive Temperaturdifferenzen bedeuten niedrigere
Werte (Abkühlung) im Szenariolauf. Beide HTML-Sprachfassungen und das JSON
weisen die Läufe und die Rechenrichtung aus.

## Raumbezug

Karten-API und Vergleichsbericht prüfen dasselbe gespeicherte Kerngitter:
Rasterform, Koordinatenreferenzsystem und affine Rastertransformation müssen
übereinstimmen. Grundlage sind INPUT-Static und gespeicherte Kernmaske, nicht
der inzwischen veränderbare Projektstand. Fehlender oder abweichender Raumbezug
sperrt den Vergleichsbericht. Unterschiedliche Rechenpuffer sind zulässig, wenn
der ausgewertete Kern identisch ist.

## Zeit und Aussage

Der Bericht paart nach Ortszeit (seit 28.12.2026, `bericht.zeitpaare`): Ortszeit
einer Ausgabe ist `ortszeit_null_h + zeit_s/3600`, ohne Modulo 24, wie die Karte
in `server.ergebnis`. Ein Paar entsteht nur, wenn beide Ausgaben gegenseitig die
nächsten sind (bei Gleichstand die frühere) und höchstens
`ergebnisse.VERGLEICHSTOLERANZ_S` (936 s) auseinanderliegen; jede Ausgabe wird
höchstens einmal verwendet. Beispiel: Basis 12:00, 12:15, 12:30, 12:45 gegen
Szenario 12:15, 12:30, 12:45, 13:00 ergibt drei Paare mit Abstand 0; 12:00 und
13:00 bleiben ohne Partner. Die Differenzbänder des QGIS-Exports paaren mit
derselben Funktion. Jede Zeile trägt
beide Indizes (`index_a`, `index_b`) und beide Modellortszeiten. Ausgaben ohne
Partner bekommen keine Kennzahlen; der Bericht nennt ihre Zahl und Uhrzeiten je
Größe (JSON `unterschiede.ohne_partner`). Ohne ein einziges Paar steht ein Text
statt der Tabelle. Dieselbe Toleranz gilt für Karte, Tagesgang, Schnitte, QGIS-Export und die
Oberfläche (`/api/groessen`, Feld `vergleichstoleranz_s`).

Rechnen die Läufe verschiedene Tage (Ortsdatum der Modellzeit 0 aus
`origin_utc` und `ortszeit.utc_versatz` in `fall.json`, `ergebnisse.lauftag`),
nennen Karte, Tagesgang, Vergleichsbericht und QGIS-Export beide Tage
(Hinweis `day_differs`). Das ist nur ein Hinweis, keine Sperre; fehlt die
Angabe, entfällt er. Eine Aussage zur Maßnahmenwirkung setzt weiter
vergleichbare Rechenbedingungen voraus. Die interaktive Kartenansicht rechnet
A − B in der gewählten Reihenfolge.

## Ablage und Webabruf

Neue Berichte heißen `<basis>__<szenario>_vergleich.*` und liegen in `vergleich/`
des Basislaufs. Aus denselben JSON-Daten werden beide HTML-Sprachfassungen
(`.de.html`, `.en.html`), `.json` und `.sha256` gemeinsam erzeugt und nicht
überschrieben. Der Abruf sieht den Bericht ab Veröffentlichung des Manifests.
Nach einem Abbruch setzt ein erneuter Aufruf die Veröffentlichung fort.
Archivierte Berichte sowie ältere `*_ist_minus_soll.*`-Dateien
bleiben unverändert und weiter lesbar. Die JSON-Metadaten `comparison` nennen
`base_run`, `scenario_run`, `direction` (`base_minus_scenario`) und
`time_pairing` (`local_time`; Berichte vor dem 28.12.2026: `output_index`).

Unter **Simulationen vergleichen** lässt sich der Vergleichsbericht für A
(Basislauf) und B (Szenariolauf) bei Bedarf erzeugen (`POST /api/lauf/vergleichsbericht`)
und in der gewählten Oberflächensprache öffnen (`GET /api/lauf/vergleichsbericht`,
geprüft gegen die `.sha256`-Datei). Reine Lesezugänge (Beobachter, Gäste,
Admin-Ansicht als Zugang) öffnen vorhandene Vergleichsberichte ohne Schreibzugriff.

## Grenzen (28.12.2026)

Die Feuchteangabe je Lauf stammt aus `<fall>_fall.json`. Bevorzugt zeigt der
Bericht `boden.feuchte_gerechnet_m3m3` an. Das sind die Werte nach der
Begrenzung auf die Sättigung des dominanten Bodentyps für den Bodenstart.
Bei Begrenzung nennt der Bericht auch die eingegebenen Werte. Die
tatsächliche Begrenzung in PALM erfolgt je Fläche und Schicht.
Fehlt die Angabe im Fall, erscheint „nicht gespeichert“ (B19).
Ein eingegebenes Startprofil kann aus Messungen stammen. Die Herkunft
der eingegebenen Werte lässt sich aus dieser Berichtszeile nicht ablesen.
Hat einer der Läufe PALM-BIO-Ausgaben, nennt der Bericht deren fehlerhafte
Eingangswerte (`comparison_report.limit.palm_bio`, B21).
