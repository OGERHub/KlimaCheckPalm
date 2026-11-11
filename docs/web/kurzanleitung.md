# KlimaCheck Web – Kurzanleitung

Stand 11.11.2026, Version 0.2. Ausführlich: [Anleitung](anleitung.md).

1. **Starten** (hal2, PALM-Umgebung geladen):
   `bash ~/dev/klimacheck/scripts/venv_anlegen.sh` (einmalig), dann
   `~/dev/klimacheck/web/starten.sh` und im Browser `http://127.0.0.1:8008`.
2. **Standort wählen** (oben links). Es gibt `legacy_hof_v08` (Legacy-Hof) und, nach dem
   Export, `helios`.
3. **Szenario anlegen:** Name eintragen (a–z, 0–9, _), „Kopie von“ wählen, **Anlegen**.
   Der Ist-Zustand heißt `ist` und ist nicht bearbeitbar.
4. **Maßnahmen setzen:** Werkzeug wählen und in die Karte klicken bzw. ziehen. Jede Maßnahme
   wird sofort gespeichert; **Letzte Maßnahme zurücknehmen** macht sie rückgängig.
5. **Meteo-Profil wählen:** `heisser_tag` (Tmin 21 °C, Tmax 35 °C, Wind 2 m/s aus Ost) oder ein
   eigenes Profil (Felder ändern, Namen eintragen, **Als Profil speichern**).
6. **Fall bauen:** Modus (LES oder Oberflächenmodus), Puffer Stufe 1, Fenster „Sonnenhöhe über
   30°“, dann **Fall bauen**. Das schreibt nur die Eingabedateien.
7. **Starten:** in der Falltabelle **Starten**. Es läuft immer nur ein PALM-Lauf; der Status zeigt
   Fortschritt und Ortszeit. Ein LES-Tag (9–18 Uhr) dauert auf hal2 etwa 5–6 h.
8. **Ergebnisse:** Fall und Größe wählen, Zeitregler schieben. Für Plan gegen Ist den Ist-Fall als
   **Vergleich** wählen (Differenz Fall − Vergleich zur gleichen Ortszeit).

Für einen fairen Vergleich müssen Ist und Plan denselben Modus, dasselbe Meteo-Profil und dasselbe
h_max haben; die Oberfläche warnt sonst.
