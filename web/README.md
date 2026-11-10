# web – Ist-/Plan-Oberfläche und Gruppensitzungen

Im Aufbau. Der technische Vorschlag bleibt FastAPI mit statischem
HTML/JavaScript. Szenarioverwaltung, Ergebniszuordnung und Gruppenisolation
können parallel zum frühen Kernaufbau entstehen; sie warten nicht auf eine
vollständige empirische Modellvalidierung.

Ab Stufe 2 der [ROADMAP](../ROADMAP.md) (P3/P4 der [Umsetzungsfolge](../docs/umsetzungsfolge.md)) ist ein technischer Ist-/Plan-Durchlauf
mit definierten Temperaturen und Referenzwind vorgesehen. In Stufe 5 wird er
mit der dynamisch gekoppelten Simulation verbunden. Vorgegebene Randzustände
und numerische/empirische Prüfergebnisse bleiben für die Nutzung erkennbar.

Kernfunktionen: Standort laden, Baum-/Belags-/Fassadenmaßnahme setzen,
Ist und Plan vergleichen (Oberfläche, Tmrt, PET/UTCI), Datenherkunft anzeigen
und je Gruppe einen getrennten Zustand führen. URock ist eine optionale
Windquelle und keine Voraussetzung für Komfortkarten.

Tests betreffen Szenariokennungen, unveränderten Ausgangszustand, richtige
Cache-/Ergebniszuordnung und unabhängige Gruppen. Physikalische Komponenten-
und Kopplungstests liegen beim Modellkern; ihre automatischen Berichte werden
für die jeweils betroffenen Ergebnisse übernommen.
