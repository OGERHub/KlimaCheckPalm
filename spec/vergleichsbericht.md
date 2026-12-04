# Vergleichsbericht

Der Aufruf `python -m klimacheck_web.bericht FALL_IST --vergleich FALL_SOLL`
legt die Rollen fest. Der Bericht rechnet **Ist − Soll**. Positive
Temperaturdifferenzen bedeuten niedrigere Werte im Soll. HTML und JSON weisen
beide Fälle und die Rechenrichtung aus.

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

## Ablage

Neue Berichte heißen `<ist>__<soll>_ist_minus_soll.*` und liegen in `vergleich/`
des Ist-Laufs. HTML, JSON und SHA-256-Datei werden gemeinsam erzeugt und nicht
überschrieben. Archivierte Berichte bleiben unverändert. Die JSON-Metadaten
`comparison` nennen Ist- und Soll-Lauf, Rechenrichtung und Art der Zeitpaarung.
