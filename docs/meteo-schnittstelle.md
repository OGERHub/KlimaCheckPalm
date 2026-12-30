# Meteodatenschnittstelle

[English](meteo-schnittstelle.en.md)

## Reihen übernehmen

Eigene Wetterreihen werden als CSV im Wetterbereich hochgeladen. Die
Pflichtspalten sind zeit_utc, t_c, rh und wind. Optional sind Windrichtung
(richtung), Druck (p_hpa), Wassertemperatur (wasser_c) und die gemeinsame
Gruppe Global-, Diffus- und Langwellenstrahlung (sw_global, sw_dif, lw).
Die Zeitwerte müssen in UTC auf ganzen Stunden stehen, lückenlos und
aufsteigend sein. Zum Upload gehören Anbieter, Station, Stationslage,
Abrufdatum, Lizenz, Bearbeitung und Zeitbezug. Messhöhen und eine feste
Windrichtung können mitgegeben werden. Roh-CSV und Herkunft liegen getrennt
von der verarbeiteten Reihe. Import und Speicherung laufen über
reihen_import.py, server.py und speicher.py.

TRY wird als DAT oder ZIP übernommen. HOSTRADA wird aus dem lokalen Spiegel
gebaut. Beide Rasterwege nutzen die Zelle des Falls. Messreihen mit einer
räumlich getrennten Station führen deren Lage als Herkunft mit.
[Antriebswege](palm/antrieb-wege.md) · [Datenablage](ablage.md).

Der Server führt CSV-Vorlage und Upload über die Wetter-API. Der Parser
prüft Kopfzeile, Einheit, Zeitfenster und Metadaten. Der Speicher schreibt
Rohdatei und verarbeitete Reihe in das Projekt. Die Fallplanung arbeitet mit
der gebundenen Reihenkopie. Der Beobachtungsimport eines Unterrichtskurses
hat einen eigenen Sensor- und Zeitvertrag.
[CSV-Parser](../core/klimacheck_core/reihen_import.py)
· [Wetter- und Kurs-API](../web/klimacheck_web/server.py)
· [Speicherung](../web/klimacheck_web/speicher.py)
· [Beobachtungsimport](web/de/unterrichtsprofile.md#mikroklima-auf-der-spur).

## Zeit- und Höhenbezug

Bei einem Stundenmittel vor oder nach dem angegebenen Zeitstempel bilden
die benachbarten Mittel den Wert zur vollen Stunde. Bei stunde_davor
stehen die beiden Mittel in den Zeilen h und h+1, bei stunde_danach in h−1
und h. Bei mittel_um bleiben die Werte erhalten. Windrichtungen werden
aus Richtungsvektoren mit der jeweiligen Windgeschwindigkeit als Gewicht
ermittelt. Stunden ohne Nachbarwert am Reihenrand entfallen. Die gespeicherten Reihen verwenden
MEZ als feste Modellzeit. Der Fall bestimmt seine Ortszeit über Standort
und Datum. Drucklücken werden interpoliert, an den Rändern gilt der nächste
Wert. Ohne Druckwerte wird die dokumentierte Vorgabe 1000 hPa verwendet.

Stündliche Richtungen gelangen bei LES in den Modellrahmen. Lücken zwischen
bekannten Richtungen werden über den kürzesten Kreisbogen gefüllt.
Die Windmesshöhe bestimmt den Bezug für das vertikale Windprofil. Die Rohdatei
bewahrt die angegebenen Geschwindigkeiten. Die verarbeitete Reihe enthält
die auf volle Stunden bezogenen Werte. Erst die Fallkopie wendet im
Oberflächenmodus und in RANS den Mindestwind an.

## Strahlung und Boden

Die Originalwerte bleiben erhalten. Für die Rechnung ist die Globalstrahlung
mindestens null, die Diffusstrahlung liegt zwischen null und Globalstrahlung.
Der CSV-Import prüft die Strahlungsgrößen anhand der dokumentierten
BSRN-Grenzen. Reihenstrahlung geht nur in der LES ab Rechenbeginn an PALM.
Der Vorlauf sowie die Oberflächen- und RANS-Rechnungen verwenden den
wolkenlosen Ansatz. [Eigene Verfahren und Belege](palm/eigene-physik.md).

HOSTRADA liefert Stundenwerte. Die Globalstrahlung zur vollen Stunde ist
das Mittel aus rsds dieser und der folgenden Stunde. Der Direktanteil aus
der TRY derselben Zelle ist die Summe der Direktstrahlung geteilt durch
die Summe der Globalstrahlung. Standardmäßig gruppiert KlimaCheck nach
Bewölkung und Sonnenhöhe. Für die tabellierte Auflösung nach Bewölkung
allein steht die Option `n` zur Verfügung.
Die Gegenstrahlung wird aus Lufttemperatur, Taupunkt und Wolkenanteil nach
den in Flerchinger et al. wiedergegebenen Beziehungen bestimmt. Der Fall
wählt die Quelle für den Bodenanfangszustand gesondert.
[HOSTRADA](palm/antrieb-wege.md#8-hostrada-aus-dem-lokalen-spiegel) · [Flerchinger et al. (2009)](literatur/literatur.md#flerchinger2009) · [Implementierung](../core/klimacheck_core/hostrada.py).
