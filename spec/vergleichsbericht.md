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

Der Bericht paart nach Ausgabeindex und zeigt beide Modellortszeiten. Eine
Aussage zur Maßnahmenwirkung setzt übereinstimmende Ausgabezeiten und weitere
vergleichbare Rechenbedingungen voraus. Die interaktive Kartenansicht rechnet
A − B in der gewählten Reihenfolge und sucht die zeitlich nächstliegende
passende Ausgabe in Modellortszeit.

## Ablage und Webabruf

Neue Berichte heißen `<basis>__<szenario>_vergleich.*` und liegen in `vergleich/`
des Basislaufs. Aus denselben JSON-Daten werden beide HTML-Sprachfassungen
(`.de.html`, `.en.html`), `.json` und `.sha256` gemeinsam erzeugt und nicht
überschrieben. Der Abruf sieht den Bericht ab Veröffentlichung des Manifests.
Nach einem Abbruch setzt ein erneuter Aufruf die Veröffentlichung fort.
Archivierte Berichte sowie ältere `*_ist_minus_soll.*`-Dateien
bleiben unverändert und weiter lesbar. Die JSON-Metadaten `comparison` nennen
`base_run`, `scenario_run`, `direction` (`base_minus_scenario`) und
`time_pairing` (`output_index`).

Unter **Simulationen vergleichen** lässt sich der Vergleichsbericht für A
(Basislauf) und B (Szenariolauf) bei Bedarf erzeugen (`POST /api/lauf/vergleichsbericht`)
und in der gewählten Oberflächensprache öffnen (`GET /api/lauf/vergleichsbericht`,
geprüft gegen die `.sha256`-Datei). Reine Lesezugänge (Beobachter, Gäste,
Admin-Ansicht als Zugang) öffnen vorhandene Vergleichsberichte ohne Schreibzugriff.
