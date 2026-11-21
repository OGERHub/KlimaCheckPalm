# Zugangsmodell 2: Zugänge, Projekte, Bereiche

Stand: Entwurf vom 21.11.2026 im Zweig `zugaenge-v2`. Die Regeln sind im Modul
`web/klimacheck_web/zugaenge.py` umgesetzt und getestet (`web/tests/test_zugaenge.py`), der Server nutzt sie
noch nicht. Bis zur Umstellung gilt das Tokenmodell aus [Unterrichtsprofile](unterrichtsprofile.md).

## Begriffe

- **Zugang**: Login und Passwort (scrypt-Hash, kein Klartext). Ein Zugang kann eine Person oder eine Gruppe
  sein; Gruppen teilen ihr Passwort selbst. Login für Personen: erster Buchstabe des Vornamens und
  Nachname, klein geschrieben (`eschick`). Jeder Zugang hat ein **Profil** (nur Fähigkeiten: Assistent,
  Lernpfad, Rechnen …), einen **Bereich** und optional den Schalter **Beobachter**.
- **Projekt**: hat genau einen Eigentümer-Zugang (oder keinen: dann nur Admin), einen Bereich und eine
  **Freigabe** seines Ist-Zustands: `keine`, `bereich` oder `alle`.
- **Bereich**: Gruppe von Zugängen und Projekten mit optionaler Obergruppe (z. B. `steinmuehle` unter
  `lehre_schule`; `lehre_uni`). Das Feld ist für spätere Unteradmins je Bereich vorgesehen.
- **Legacy** (`legacy_hof`): sehen alle. Der **Stamm** (Ist und ausgewählte Läufe) ist schreibgeschützt;
  alles, was ein Zugang davon ableitet, gehört nur ihm.

## Wer sieht was

| Rolle im Projekt | Szenarien | Läufe | Bearbeiten |
| --- | --- | --- | --- |
| Eigentümer | alle | alle | alles; das Ist nur, solange es nicht freigegeben und keine Kopie ist |
| Legacy | Stamm und eigene | Stammläufe und eigene | nur eigene Ableitungen |
| Vorlage (Ist freigegeben für alle oder für den eigenen Bereich) | Ist | fertige Ist-Läufe | nichts; kopieren in ein eigenes Projekt |
| Beobachter | alle | alle | nichts |
| sonst | – | – | – |

Läufe, die ein Zugang selbst gestartet hat, sieht er immer. Admin ist ein eigener Login mit „Ansicht als
Zugang X“.

## Verwaltung

- **Zugang klonen**: übernimmt Profil, Bereich und Beobachter, bekommt einen neuen Login und ein
  Startpasswort, aber kein Eigentum.
- **Neues Projekt**: Kopie eines freigegebenen Ist-Zustands oder ein leeres Projekt (Platzhalter für
  Open-Data-Import oder Digitalisieren).

## Umstellung

`scripts/zugaenge_migrieren.py` liest die bisherige Nutzerdatei und einen privaten Plan
(`~/.config/klimacheck/zugaenge_plan.json`, chmod 600, weil alte Schlüssel E-Mail-Adressen sein können)
mit Logins, Eigentümern, Bereichen, Freigaben, Legacy-Stamm, zu verschiebenden Szenarien und zu
archivierenden Läufen. Ohne `--schreiben` zeigt es je Zugang die sichtbaren Projekte und Läufe vorher
und nachher; mit `--schreiben` sichert es die alte Datei, legt Zielprojekte an, verschiebt
Szenariodateien samt Verlauf und gibt Startpasswörter einmal aus.
