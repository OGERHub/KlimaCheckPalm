# KlimaCheck Web – Kurzanleitung

Stand 15.11.2026, Version 0.9.21. Ausführlich: [Anleitung](anleitung.md). Alle Skripte: [Werkzeuge](../werkzeuge.md).

1. **Starten:** einmalig einrichten mit `bash install/installieren.sh` (neuer Rechner) bzw.
   `bash install/04_klimacheck.sh` (PALM schon da), siehe [Installation](../../install/README.md);
   dann `web/starten.sh` und im Browser `http://127.0.0.1:8008`. Von einem anderen Rechner im LAN: `KC_HOST=0.0.0.0` setzen, `http://hal2:8008` mit dem
   Zugangsschlüssel `KC_ZUGANG` aus `~/.config/klimacheck/umgebung.sh` ([Anleitung](anleitung.md), Abschnitt 1).
2. **Standort** oben wählen: die Projekte (`opendata_steinmuehle`, `liebig`, `steinmuehle`) und die
   Altablage (`legacy_hof`); ein Projekt entsteht mit `site/projekt.sh` ([Ablage](../ablage.md)).
3. **Reiter „Szenario“:** Namen eintragen (a–z, 0–9, _), **Anlegen**. Der Ist-Zustand `ist` ist nicht
   bearbeitbar.
4. **Reiter „Maßnahmen“:** Werkzeug wählen (Belag, Vegetation malen, Baum), Werte setzen, in die
   linke Karte klicken bzw. ziehen. Jede Maßnahme wird sofort gespeichert. **Info** und Klick zeigt,
   was an einer Stelle liegt. „Ansicht“ → **Schattenwurf** zeigt sofort den Schatten zur Uhrzeit
   (mit Abspielen), „Sonnenstunden“ die direkte Sonne über den Tag.
5. **Reiter „Rechnen“:** Wetter wählen (Vorgabe heißer Tag) und **Simulation starten**. Die Tabelle
   zeigt Fortschritt und Ortszeit; es läuft immer nur eine Simulation. Ein LES-Tag (9–18 Uhr)
   dauerte auf hal2 (8 Kerne) etwa 5–6 h; andere Rechner messen sich mit dem Burntest selbst.
   **Mehrere Simulationen:** unter „Batch“ Szenarien ankreuzen, hinzufügen, **Batch anlegen**,
   **Batch starten**. Das Startskript läuft auch ohne Oberfläche; `batch.log` zeigt jeden Befehl.
6. **Ergebnis** (rechts): Simulation wählen, Zeitregler schieben. Die Karten zeigen gefühlte
   Hitze (UTCI-Klassen), Strahlung auf den Körper (T_mrt), Oberflächentemperatur und Lufttemperatur in
   2 m; mit „Erweitert“ stehen alle Ausgabegrößen von PALM zur Wahl. **Maßnahmen vergleichen**
   (gleich unter der Auswahl) zeigt jede gerechnete Variante als Unterschied zum Ist-Zustand, alle
   mit derselben Farbskala: Das ist die Hauptansicht im Unterricht. Zwei beliebige Simulationen
   (etwa LES gegen Oberflächenmodus) stellt der Reiter **Simulationen vergleichen** mit allen Größen
   und einer Tabelle gegenüber; **Eine Simulation** zeigt die Karten einzeln. **Für QGIS exportieren**
   schreibt GeoTIFF mit Farbskala, Messpunkte und Tagesgänge. Im Reiter „Eine Simulation“ setzt ein
   Klick in eine Karte einen **Messpunkt**, Ziehen eine Fläche; darunter erscheint der Tagesgang. Weitere
   Ausgaben links unter „Ansicht“.
7. **Erweitert** (oben) blendet Wetterfelder, Modus (LES oder Oberflächenmodus), Puffer, Fenster,
   PALM-Bäume, Logs und Protokoll ein.

Ist und Plan sind nur dann fair vergleichbar, wenn Modus, Wetter und h_max gleich sind; die
Oberfläche warnt sonst.
