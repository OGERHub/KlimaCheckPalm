# KlimaCheck Web – Kurzanleitung

Stand 24.11.2026, Version 0.1.0. Ausführlich: [Anleitung](anleitung.md). Alle Skripte: [Werkzeuge](../../werkzeuge.md).

1. **Starten:** einmalig einrichten mit `bash install/installieren.sh` (neuer Rechner) bzw.
   `bash install/04_klimacheck.sh` (PALM schon da), siehe [Installation](../../../install/README.md);
   dann `web/starten.sh` und im Browser `http://127.0.0.1:8008`. Von einem anderen Rechner im LAN: `KC_HOST=0.0.0.0` setzen, `http://klimacheck-server:8008` mit dem
   Zugangsschlüssel `KC_ZUGANG` aus `~/.config/klimacheck/umgebung.sh` ([Anleitung](anleitung.md), Abschnitt 1).
2. In **Untersuchungsgebiet** oder **Schulhof** einen Standort wählen. Dort stehen die Projekte (`opendata_steinmuehle`, `liebig`, `steinmuehle`) und die
   Altablage (`legacy_hof`). Mit **+ Projekt** erstellst du ein Projekt am selben Standort ([Ablage](../../ablage.md)).
3. **Szenario** aufklappen, Namen (a–z, 0–9, _), Typ und Tags eingeben und **Anlegen** wählen. Der Ist-Zustand `ist` ist nicht
   bearbeitbar.
4. **Maßnahmen** aufklappen, Werkzeug wählen (Belag, Vegetation malen, Baum), Werte setzen, in die
   linke Karte klicken bzw. ziehen. Jede Maßnahme wird sofort gespeichert. **Info** und Klick zeigt,
   was an einer Stelle liegt. „Ansicht“ → **Schattenwurf** zeigt sofort den Schatten zur Uhrzeit
   (mit Abspielen), „Sonnenstunden“ die direkte Sonne über den Tag.
5. **Simulation planen** in der Mitte öffnen. Wetter wählen, **Fallrezept erstellen und prüfen** und **Mit diesem Rezept starten** wählen. Die Tabelle
   zeigt Fortschritt und Ortszeit; wie viele Simulationen gleichzeitig rechnen, hängt von Kernen und RAM des Rechners ab. Ein LES-Tag (9–18 Uhr)
   dauerte auf dem Messrechner (8 Kerne) etwa 5–6 h; andere Rechner messen sich mit dem Burntest selbst.
   **Mehrere Simulationen:** unter „Batch“ Szenarien ankreuzen, hinzufügen, **Batch anlegen**,
   damit sind die Fälle eingereiht. Der Webserver rechnet sie der Reihe nach; das Protokoll der
   Warteschlange zeigt jeden Befehl.
6. Rechts unter **Ergebnisse** einen Lauf wählen und den Zeitregler verschieben. Die Karten zeigen gefühlte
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
