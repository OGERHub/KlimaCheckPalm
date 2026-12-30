# Schattenkontext: wie weit muss die Umgebung ins Modell?

Stand 11.11.2026, zur externen Prüfung E4. **Umgesetzt in vereinfachter Form (Entscheidung
11.11.2026):** Die Umgebung wird nicht automatisch bestimmt. Beim Fallbau gibt man selbst einen
Ring „Umgebung“ an (`fall_bauen.py --kontext`, ab Stufe Unterricht im Fallformular unter „Rechnung“). In diesem
Ring rechnet PALM mit den Gebäuden und Flächen des Standortpakets, soweit der kartierte Rand reicht.
Für die Auswertung zählt der Hofkern. Neue [Browserimporte](../opendata-abruf.md) legen 100 m
Umgebung je Seite an. Wie viel davon in die Rechnung eingeht, bestimmt „Umgebung m“. Die
Tabelle unten dient als Faustregel für die Wahl; die automatische Bestimmung (Vorschlag unten)
bleibt zurückgestellt.

**Geltungsbereich (Stand 22.12.2026):** Tabelle und Faustregel wurden für das frühere Auswertefenster
„Sonnenhöhe über 30°“ gerechnet (Stand 11.11.2026). Der Ring wird weiter von Hand gewählt (DECISIONS
11.11.); Schatten und Sonnenstunden kommen aus der PALM-Ausgabe (DECISIONS 05.12.). Bei tiefer Sonne
fehlen Schatten von Gebäuden außerhalb des Rings (siehe Problem: bei 5° Sonnenhöhe 11,4 H).

## Problem

`fall_bauen.py` schneidet das Paket auf den Kern (`dynamik_ausdehnung`) und den gewählten
Umgebungsring zu. Je nach Rechenart kommt außen ein homogener Rasenpuffer hinzu.
Gebäude außerhalb des Ausschnitts werfen keinen Schatten auf den Hof. Das Gebiet so groß zu
machen, wie Gebäude überhaupt Schatten werfen können, ist nicht machbar: Bei 5° Sonnenhöhe ist
ein Schatten 11,4-mal so lang wie das Gebäude hoch, ein 20-m-Bau reicht 230 m weit.

## Ansatz: die Reichweite folgt aus dem Auswertefenster

Ausgewertet wurde nur bei Sonnenhöhe über 30° (LES-Fenster bis 21.12.2026). Ein Gebäude der Höhe H im Abstand d
in Richtung der Sonne beschattet den Hof nur, wenn d ≤ H / tan(Sonnenhöhe). Zerlegt nach
Himmelsrichtungen, für Köln (50,94° N, 6,96° O), Sonnenstand in 5-min-Schritten
(`validation/palm/schattenreichweite.py`):

| Tag | Fenster (MESZ) | Ost | Süd | West | Nord | bei H = 20 m: Ost / Süd / West |
| --- | --- | --- | --- | --- | --- | --- |
| 21.6. | 8,9–18,3 h | 1,68 H | 0,52 H | 1,72 H | 0,02 H | 34 / 10 / 34 m |
| 20.7. | 9,2–18,1 h | 1,70 H | 0,58 H | 1,69 H | 0 | 34 / 12 / 34 m |
| 1.9. | 10,1–16,9 h | 1,55 H | 0,91 H | 1,50 H | 0 | 31 / 18 / 30 m |

Für diese drei Tage und das damalige Zeitfenster erreicht die Nordkomponente am 21. Juni rund 0,02 H.
An den anderen beiden Tagen bleibt sie null.
Ost und West erreichen rund das 1,7-Fache der Nachbarhöhe, Süd je nach Tag 0,52 bis 0,91 H.
Bei tieferer Sonne können die erforderlichen Entfernungen deutlich größer sein.

## Vorschlag

1. **Reichweite je Seite** in `core` berechnen (`schattenreichweite(breite, laenge, tag,
   mindest_hoehe)`, Faktoren je Himmelsrichtung) mit dem Sonnenstand aus `antrieb.py`.
2. **Dynamisches Gebiet = Hof + Schattenring:** je Seite die Reichweite für die höchsten Gebäude
   in diesem Ring (iterativ, bis der Ring stabil ist). Die Gebäude im Ring bleiben echte Gebäude.
3. **Rasenpuffer außen** bleibt für die Strömung (Einströmrand ohne Gebäude), wie heute in
   Vielfachen von h_max.
4. **Bericht:** Fläche des Ringes, höchste Kontextgebäude je Seite, zusätzliche Laufzeit.

## Kosten

Die Laufzeit wächst etwa mit der Grundfläche. Legacy-Hof 100 × 100 m mit 20-m-Nachbarn: Ost/West
je +34 m, Süd +12 m, dazu der heutige Puffer. Statt 136 × 120 etwa 188 × 132 Zellen, also rund
+50 % Laufzeit. Der Helios-Ausschnitt (Hof + 50 m) deckt im Osten und Westen Nachbarn bis etwa
29 m Höhe ab, wenn ihre Gebäude im Paket bleiben statt beschnitten zu werden.

## Grenzen

- Morgens vor dem Fenster sind die Schatten lang. Die Oberflächen kommen deshalb mit einer
  Wärmegeschichte ins Fenster, die den fernen Kontext nicht kennt. Im Vorlauf rechnet PALM die
  Oberflächen über 24 h; diese Abweichung wird hier nicht quantifiziert.
- Gelände (Höhenzüge) ist nicht berücksichtigt.
- Die Sonnenformel ist eine Näherung; die externe Prüfung fand für `antrieb.sonnenhoehe` bis
  1,1° Abweichung gegenüber NREL-SPA. Für die Reichweite ist das bei 30° unter 5 % (1,66 H bis 1,81 H statt 1,73 H).
