# Zugangsmodell 2: Zugänge, Projekte, Bereiche

Stand: 21.11.2026. Die Regeln stehen im Modul `web/klimacheck_web/zugaenge.py` (ohne Web-Abhängigkeiten,
`web/tests/test_zugaenge.py`). Der Server wählt das Modell nach der Nutzerdatei: Steht dort `"version": 2`,
gelten Login und Passwort und die Regeln unten (`web/tests/test_zugaenge_web.py`); sonst weiter das
Tokenmodell aus [Unterrichtsprofile](unterrichtsprofile.md). Selbstregistrierung, Arbeitsräume alter Art,
Szenariolisten je Zugang und Einzelfreigaben von Läufen gibt es im Modell 2 nicht mehr.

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

## Anmeldung

Login und Passwort auf `/anmelden`. Die Sitzung (Cookie `kc_zugang2`, 30 Tage) ist mit dem Adminpasswort und dem
Passwort-Hash des Zugangs signiert: ein neues Passwort oder „aktiv“ aus beendet alle Sitzungen dieses Zugangs.
Höchstens zehn Fehlversuche je Adresse und Minute.
Die Kenntnisnahme der [Datenschutzhinweise](datenschutz.md#kenntnisnahme-bei-der-anmeldung) wird einmal je Fassung
gespeichert (Feld `hinweise` am Zugang: Prüfsumme der Seite, Datum). Das Kästchen erscheint erst nach richtigem
Login und Passwort (Antwort 409) und nur, solange die aktuelle Fassung nicht bestätigt ist; ein falsches Passwort
verrät davon nichts.

## Verwaltung

Admin → Nutzerzugänge zeigt im Modell 2 vier Tabellen: Zugänge (Alias, Profil, Bereich, Beobachter, aktiv;
Passwort neu, Klonen, Ansicht als, Entfernen), Projekte (Eigentümer, Bereich, Freigabe), Bereiche (mit
Obergruppe) und den Legacy-Stamm. Jede Aktion gilt sofort. Startpasswörter erscheinen nur in der Antwort der
Aktion und werden nicht gespeichert.

- **Ansicht als Zugang**: Der Admin sieht die Oberfläche in diesem Browser wie der Zugang, nur lesend; „Ansicht
  beenden“ im Adminbereich oder Abmelden hebt das auf.
- **Zugang klonen**: übernimmt Profil, Bereich und Beobachter, bekommt einen neuen Login und ein
  Startpasswort, aber kein Eigentum.
- **Neues Projekt** (Oberfläche: Meine Arbeit → „Als eigenes Projekt kopieren“): Kopie eines sichtbaren Ist
  (Vorlage, Legacy oder eigenes Projekt). Das neue Projekt teilt Basismodell, Pläne und Klima des Standorts;
  Varianten und Läufe sind eigen. Ein leeres Projekt (Open-Data-Import, Digitalisieren) ist noch offen.

## Umstellung

`scripts/zugaenge_migrieren.py` liest die bisherige Nutzerdatei und einen privaten Plan
(`~/.config/klimacheck/zugaenge_plan.json`, chmod 600, weil alte Schlüssel E-Mail-Adressen sein können)
mit Logins, Eigentümern, Bereichen, Freigaben, Legacy-Stamm, zu verschiebenden Szenarien und zu
archivierenden Läufen. Ohne `--schreiben` zeigt es je Zugang die sichtbaren Projekte und Läufe vorher
und nachher; mit `--schreiben` sichert es die alte Datei, legt Zielprojekte an, verschiebt
Szenariodateien samt Verlauf und gibt Startpasswörter einmal aus.

### Umstellung des laufenden Servers

Vollständige Reihenfolge mit Prüfungen: [Arbeitsstand, Referenzstand 21.11.2026](../../../STATE.md#referenzstand-21112026-zugangsmodell-2). Die Nutzerdatei darf erst umgestellt werden, wenn der Server mit diesem Stand läuft; der alte Server kann
die neue Datei nicht lesen. Auf hal2:

```bash
cd ~/dev/klimacheck-1.0 && source ~/.config/klimacheck/umgebung.sh
$KC_PYTHON -m unittest web.tests.test_zugaenge web.tests.test_zugaenge_web web.tests.test_benutzer web.tests.test_web
# Server beenden, dann:
$KC_PYTHON scripts/zugaenge_migrieren.py --alt ~/.config/klimacheck/benutzer_profile.json \
    --plan ~/.config/klimacheck/zugaenge_plan.json --schreiben      # Startpasswörter der Klone notieren
web/starten.sh
```

Zurück: Sicherung `benutzer_profile.json.modell1-<Zeitstempel>` zurückkopieren und den alten Stand starten.
