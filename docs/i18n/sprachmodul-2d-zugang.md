# Sprachmodul, Meldungen: Bereich `msg.access.*` (Prüfbogen 4)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), B; Regeln aus Prüfbogen 2 und 3 gelten weiter
(lokale Pfade nur im Protokoll, `permission_denied` und `admin_only`). Gelesen: `web/klimacheck_web/benutzer.py`,
`zugaenge.py`, `besuche.py`, `zugang.py` vollständig; aus `server.py` die Zugangsschicht (Z. 40–300, Middleware
Z. 366–455), Anmeldung, Abmeldung, Adminanmeldung und Admin-Ansicht (Z. 500–760, 800–915), Projekte als Kopie und
„Meine Arbeit“ (Z. 1050–1130).

## A. Grundsatzfrage: Zugangsmodell 1 in 1.1

KlimaCheck 1.0 kennt zwei Zugangsmodelle: Modell 1 mit Token je Person oder Gruppe (`benutzer.py`, Nutzerkonten,
Arbeitsräume, Selbstregistrierung) und Modell 2 mit Login und Passwort (`zugaenge.py`, Bereiche, Projekte als Kopie).
Der Code verzweigt an vielen Stellen über `benutzer.modell2(d)`. Die Nutzerdatei auf hal2 ist seit 21.11.2026 Modell 2.

**Vorschlag:** 1.1 kennt nur Modell 2. Modell 1 entfällt samt Seite, Prüfungen und Endpunkten; `zugaenge.migrieren`
und `scripts/zugaenge_migrieren.py` bleiben als Werkzeug für 1.0-Installationen mit Modell 1 (Meldungen englisch im
Code, Schicht 5b). Der geplante Zugangsantrag mit Mail-Benachrichtigung (1.1) wird neu gebaut und bekommt eigene Codes.

**Entschieden 22.11.:** Modell 2 ist das einzige reguläre Zugangsmodell in 1.1. Vor dem Ausbau von Modell 1 wird das
Migrationswerkzeug mit einer Modell-1-Beispieldatei getestet (synthetisch, keine echten Tokens): Konten,
Projekteigentum, Szenario- und Laufeigentum sowie Freigaben müssen korrekt übernommen werden. Die ursprüngliche
Nutzerdatei wird vor jeder Migration gesichert (das Skript legt heute schon eine Sicherung an). Nachgelesen:
`scripts/zugaenge_migrieren.py` und `zugaenge.migrieren` verwenden nur `zugaenge.py`, keinen Code aus `benutzer.py`;
sie laufen nach dem Ausbau weiter. `web/tests/test_zugaenge.py` prüft die Migration bereits mit einem Beispiel aus
Modell 1 (Projekteigentum, Bereiche, Freigabe `bereich`, Szenarioeigentum, Archiv); ergänzt werden die übrigen
Freigaben und Eigentumsfälle.

**LAN-Zugang (`KC_ZUGANG`) bleibt als eigener, optionaler Betriebsweg (entschieden 22.11.).** Die Lehrkraft richtet
die lokale Instanz für den Unterricht ein (`KC_PUBLIC_MODE=0`, `KC_ZUGANG` gesetzt) und gibt der Klasse den Schlüssel;
die Lernenden öffnen die LAN-Adresse und geben ihn einmal ein, ohne Einzelkonten.

| Frage | Regel für 1.1 |
|---|---|
| Wann ist der LAN-Zugang aktiv? | Wenn die Instanz ausdrücklich für den LAN-Unterricht eingerichtet und `KC_ZUGANG` gesetzt ist. Die Beschränkung auf das lokale Netz erfolgt über die Bereitstellung der Instanz. |
| Was darf die Klasse? | Das Unterrichtsprofil legt die verfügbaren Werkzeuge und Rechte fest. Für konkrete Projekte und Läufe gelten zusätzlich deren Freigabe- und Eigentumsregeln. |
| Wem gehört die Arbeit? | Es gibt keine individuelle Zuordnung; Ersteller ist der gemeinsame LAN-Zugang. Sollen Arbeiten persönlich gespeichert oder getrennt fortgesetzt werden, nutzen die Lernenden Modell-2-Zugänge. |
| Was entfällt aus Modell 1? | Personen- und Gruppentokens, tokenbasierte Arbeitsräume, alte Selbstregistrierung. Der LAN-Schlüssel bleibt mit eigener Anmeldeseite und eigenen Codes. |

**Am Code geprüft, ob das einfach bleibt:** ja. Die LAN-Anmeldung nutzt nichts aus Modell 1.
- Anmeldung und Cookie: `zugang.py` (nur Standardbibliothek), `server.py` Z. 589–600.
- Rechte: aktives Unterrichtsprofil (`profile.pruefe_anfrage`), wie für alle Zugänge.
- Sichtbarkeit und Ersteller: Akteur `lan` (`server.py` Z. 427); `benutzer.freigaben` (Z. 442) ist modellunabhängig;
  `lauf_erlaubt` (`server.py` Z. 220–222) und `szenario_registrieren` (`benutzer.py` Z. 332) behandeln `lan` schon im
  Zweig von Modell 2.
- Anzupassen beim Ausbau sind nur Reste: Die Abfragen auf `arbeitsraeume` (`server.py` Z. 438, 446, 463; Modell-1-Feld,
  in Modell 2 leer) entfallen, ebenso der Modell-1-Zweig in `szenario_registrieren` (Z. 336–347); der LAN-Zweig bleibt unverändert.
  Ein Test meldet sich mit LAN-Schlüssel an, legt ein Szenario an und prüft Ersteller `lan` und Sichtbarkeit.

Folgende Stellen gehören nur zu Modell 1 und entfallen (keine Codes):

| Datei | Zeilen | Inhalt | Behandlung |
|---|---|---|---|
| `benutzer.py` | 50, 53 | Registrierungsdaten (E-Mail, Alias) der Selbstregistrierung | entfällt (Modell 1) |
| `benutzer.py` | 80–164 (27 Meldungen) | `pruefe`: Struktur der Nutzerdatei Modell 1 (Token, Konten, Arbeitsräume, Eigentum, Freigaben) | entfällt (Modell 1) |
| `benutzer.py` | 185, 249, 267, 283, 315, 365 | `_nur_modell1` und die damit gesperrten Funktionen | entfällt (Modell 1) |
| `benutzer.py` | 253, 270, 272, 275, 285, 288, 293, 418, 468, 512 | Selbstregistrierung, Arbeitsraum, Speichern der Nutzerliste, Tokensignatur, Tokenanmeldung, Auflösen | entfällt (Modell 1) |
| `benutzer.py` | 239 | `hinweise_bestaetigen` für Kennungen aus Modell 1 | entfällt (Modell 1) |
| `benutzer.py` | 515 | Anmeldeseite mit Tokenfeld (`SEITE`) | entfällt (Modell 1) |
| `zugaenge.py` | 482, 503, 513, 524 | `migrieren`: Meldungen des Migrationswerkzeugs; bleiben als englischer Text im Code (Werkzeug, Schicht 5b), keine Codes | englisch im Code (Werkzeug) |
| `server.py` | 69, 152–166, 173–178 | Kontenprüfung und Projektzuordnung von Modell 1, darunter Z. 158, 160 | entfällt (Modell 1) |
| `server.py` | 450, 509, 516, 616, 622, 880, 884, 900, 905, 911, 914, 1072, 1076, 1079, 1085 | Arbeitsräume, Registrierung, Selbstlöschen (Z. 616 „Kein individueller Tokenzugang im LAN-Modus“ verweist auf Modell 1), Einzelfreigabe von Läufen, alte Nutzerliste | entfällt (Modell 1) |

**Rückwirkung auf frühere Bögen (nachgetragen):**
- Prüfbogen 3, E: `server.py` Z. 158 („Gemeinsame Wetterprofile werden vom Admin gepflegt“) liegt in der Kontenprüfung
  von Modell 1; die Tabellenzeile ist gestrichen, ebenso das Beispiel zu Z. 160 (Standortpläne) im Fließtext. In Modell 2
  regelt `v2_anfrage_pruefen` diese Wege anders (Pläne: Z. 127, Eigentümer; Wetterprofile: Recht `edit_weather`).
  `msg.access.admin_only` bleibt reserviert und zählt nicht zu den aktiven Codes.
- Prüfbogen 1, B4: Der Test für `KeinZugang` bezieht sich auf die verbleibenden Aufrufpfade: `zugaenge.anmelden` und
  `zugaenge.aufloesen` (Anmeldung, Sitzung), `server.zuordnung_v2` (Z. 86, 94) und die Modell-2-Stellen in
  `benutzer.py` (Z. 216, 233, 335, 340). Jeder muss weiterhin HTTP 403 liefern.

## B. Anmeldung und Sitzung

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| server 565, 561; zugaenge 282, 284 | Login oder Passwort falsch | `msg.access.login_failed` | – | |
| server 556 | Zu viele Versuche. Bitte eine Minute warten. | `msg.access.too_many_attempts` | `wait_s` = 60 | |
| server 744 | Bitte eine Minute warten (Adminanmeldung) | `msg.access.too_many_attempts` (zusammengelegt mit Z. 556) | `wait_s` = 60 | |
| server 747 | Adminpasswort falsch | `msg.access.admin_password_wrong` | – | |
| server 748 | KC_ADMIN_PASSWORT ist auf dem Server noch nicht gesetzt | `msg.access.admin_password_not_set` | `env_var` = `KC_ADMIN_PASSWORT_HASH` (Klartext-Übergang endet in 1.1) | |
| zugaenge 259 | Server ohne Adminpasswort: keine Sitzungen | `msg.access.session_key_missing` | `env_var` = `KC_SITZUNG_SCHLUESSEL` (Klartext-Übergang endet in 1.1) | |
| zugaenge 304 | Anmeldung erforderlich | `msg.access.login_required` | – | |
| server 86 | Zugang der Ansicht gibt es nicht mehr | `msg.access.view_access_gone` | – | |
| server 94 | Dem Zugang ist kein vorhandenes Unterrichtsprofil zugeordnet | `msg.access.no_teaching_profile` | – | |
| server 594 | Zugangsschlüssel falsch (LAN) | `msg.access.lan_key_wrong` | – | |
| server 595 | Auf dem Server ist kein Zugangsschlüssel (KC_ZUGANG) gesetzt | `msg.access.lan_key_not_set` | `env_var` = `KC_ZUGANG` | |
| server 618 | Zugänge verwaltet die Administration; bitte dort melden | `msg.access.managed_by_admin` | – | |
| benutzer 38 | KC_PUBLIC_MODE muss 0 oder 1 sein | `msg.access.public_mode_invalid` | `env_var` = `KC_PUBLIC_MODE`, `allowed` = [0, 1] | |
| benutzer 233 | Zugang nicht gefunden (Hinweise bestätigen) | `msg.access.access_not_found` | – (ohne Parameter) | |
| server 569 | Datenschutzhinweise nach erfolgreicher Zugangskontrolle geändert | `msg.access.privacy_notice_changed` | – | |
| server 570 | Datenschutzhinweise nach erfolgreicher Zugangskontrolle erstmals bestätigen | `msg.access.privacy_notice_required` | – | |
| server 582 | Zugangstoken ungültig oder kein gültiges Profil zugeordnet | `msg.access.legacy_token_rejected` | – | Nur im bestehenden Modell-1-Kompatibilitätspfad |

**Gleiche Antwort bei jedem Anmeldefehler:** Unbekanntes Login, falsches Passwort, inaktiver Zugang und Zugang ohne
Profil ergeben heute denselben Text (`zugaenge.py` Z. 278–284, `server.py` Z. 561–565). Das bleibt so: ein Code, keine
Parameter, damit die Antwort nicht verrät, ob ein Login existiert. Der interne Grund (z. B. „kein Profil“) steht
höchstens im Protokoll.

## C. Rechte und Sichtbarkeit bei Anfragen

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| server 112 | Dieser Zugang sieht alles, ändert aber nichts | `msg.access.observer_read_only` | – | |
| server 113 | Admin-Ansicht als Zugang: nur lesend | `msg.access.admin_view_read_only` | – | |
| server 118 | Protokolle bitte herunterladen | `msg.access.logs_download_only` | – | |
| server 127 | Standortpläne pflegt der Eigentümer des Projekts | `msg.access.owner_only` | `resource` = `site_plans` (Beschriftung `resource.*`) | |
| server 129 | Vorlage ist schreibgeschützt. Zuerst als eigenes Projekt kopieren (Meine Arbeit). | `msg.access.template_read_only` | – | |
| server 185 | Dieser Zugang ist auf seine zugewiesenen Projekte begrenzt | `msg.access.project_not_assigned` | – | |
| server 192 | Batch gehört nicht zum zugewiesenen Projekt | `msg.access.batch_not_assigned` | – | |
| server 264 | Szenario ist für diesen Zugang schreibgeschützt; zuerst eine Kopie anlegen | `msg.access.scenario_read_only` | – | |
| server 265 | Szenario ist für diesen Zugang nicht sichtbar | `msg.access.scenario_not_visible` | – | |
| server 275 | Frühere Szenarioversionen sind nur für den Ersteller und Admins zugänglich | `msg.access.scenario_versions_creator_only` | – | |
| zugaenge 409 | Sichtbarkeit, Bearbeitbarkeit und Ist-Schutz einer gezielten Freigabe prüfen | `msg.access.scenario_grant_invalid` | – | |
| server 942 | Die Freigabe enthält unbekannte Szenarien | `msg.access.scenario_grant_unknown` | `scenarios` | |
| server 282 | Dieser Modelllauf ist privat oder nur lesend freigegeben | `msg.access.run_not_permitted` | – | |
| server 287 | Batch enthält nicht freigegebene Modellläufe | `msg.access.batch_runs_not_permitted` | – | |
| server 1124 | Persönlicher Zugang oder Gruppenzugang erforderlich | `msg.access.user_access_required` | – | |
| server 1759 | Im Editor öffnen geht nur am Server selbst; hier: herunterladen | `msg.access.editor_local_only` | – | |
| server 1816 | Endgültiges Löschen nur durch Admin mit genauer Fallkennung; sonst archivieren | `msg.access.delete_run_admin_only` | – | |
| server 412, 444 | JSON-Objekt erwartet (Antwort ohne `HTTPException`, vom Inventar nicht erfasst) | `msg.common.json_object_expected` | – (Status bleibt wie heute 400 bzw. 422; ein Code kann mit beiden Statuswerten ausgegeben werden) | |

Die Middleware liefert auch für den bisherigen Admin- und LAN-Anmeldehinweis
und für die Ablehnung eines fremden Ursprungs dieselbe strukturierte Antwort.
Die jeweiligen Zugangsprüfungen und HTTP-Status bleiben erhalten.

| Datei | Zeilen | Meldung | Schlüssel | Parameter |
|---|---|---|---|---|
| `server.py` | 409 | Admin-Anmeldung erforderlich (401) | `msg.access.admin_login_required` | – |
| `server.py` | 414 | Fremder Ursprung nicht erlaubt (403) | `msg.access.origin_rejected` | – |
| `server.py` | 514 | LAN-Schlüssel fehlt oder ist falsch (401) | `msg.access.lan_login_required` | – |

## D. Zugangsverwaltung durch den Admin (`zugaenge.verwalten`, `pruefe`; `benutzer.verwalten`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| zugaenge 47 | Passwort: 8 bis 200 Zeichen | `msg.access.password_length` | `min_length` = 8, `max_length` = 200 | |
| zugaenge 83 | Loginname: Kleinbuchstaben, Ziffern, _ . -; 2 bis 40 Zeichen | `msg.access.login_name_invalid` | `min_length` = 2, `max_length` = 40 | |
| zugaenge 234, 372 | Loginname ist vergeben | `msg.access.login_name_taken` | `login` (neu) | |
| zugaenge 361 | Zugang {login} gibt es nicht | `msg.access.admin_access_not_found` | `login` (vom Admin eingegeben; eigener Code, weil `access_not_found` parameterlos ist) | |
| server 841 | Zugang gibt es nicht (Admin-Ansicht) | `msg.access.admin_access_not_found` | `login` (neu) | |
| zugaenge 366 | Profil {pid} gibt es nicht | `msg.access.teaching_profile_not_found` | `profile_id` (Runde 11) | |
| zugaenge 388 | {feld}: wahr oder falsch | `msg.common.boolean_required` (Prüfbogen 1) | `field` (`access.observer`, `access.active`) | |
| zugaenge 393 | Alias: 1–60 Zeichen, keine E-Mail-Adresse, kein HTML | `msg.access.alias_invalid` | `max_length` = 60 | |
| zugaenge 403 | Zugang besitzt Projekte: zuerst Eigentum übertragen | `msg.access.access_owns_projects` | (neu: `projects`) | |
| zugaenge 412 | Projektkennung ungültig | `msg.access.project_id_invalid` | – | |
| zugaenge 342 | Projektkennung ist vergeben | `msg.access.project_id_taken` | `project_id` (neu) | |
| server 1112 | Projektkennung nicht frei. Bitte erneut versuchen. | `msg.access.project_id_generation_failed` | – (andere Lage als Z. 342: zufällige Kennung nach 20 Versuchen) | |
| zugaenge 422 | Bereichskennung: a–z, 0–9, _ | `msg.access.area_id_invalid` | – | |
| zugaenge 425 | Bereichsname: 1–80 Zeichen | `msg.access.area_name_length` | `max_length` = 80 | |
| zugaenge 430 | Obergruppe ergäbe einen Kreis | `msg.access.area_parent_cycle` | – | |
| zugaenge 436 | Der Bereich Allgemein bleibt | `msg.access.main_area_fixed` | – | |
| zugaenge 439 | Bereich ist noch zugeordnet | `msg.access.area_in_use` | – | |
| zugaenge 445 | {feld}: Liste von Kennungen | `msg.access.id_list_required` | `field` | |
| zugaenge 448 | Das Legacy-Ist gehört immer zum Stamm | `msg.access.legacy_baseline_fixed` | – | |
| zugaenge 450, server 816 | Unbekannte Aktion | `msg.access.admin_action_unknown` | `action` | |
| benutzer 203 | Die Zugangsverwaltung braucht das Zugangsmodell 2 (scripts/zugaenge_migrieren.py) | `msg.access.user_file_invalid` (Modell 1 ist ausgebaut; eine Datei ohne `version: 2` ist ungültig, siehe unten) | –; `diagnostic_detail` nur Protokoll | |
| benutzer 205 | Zugänge wurden inzwischen geändert; bitte neu laden | `msg.access.changed_reload` (`Konflikt`, 409) | – | |
| zugaenge 407, benutzer 326 | „Ehemaliger Zugang“ (Ersteller nach Löschen) | Wertcode `former_access`, Anzeige `value.creator.former_access` | – | |
| benutzer 368, 389 | „Altbestand – Ersteller nicht erfasst“ | Wertcode `legacy_unknown`, Anzeige `value.creator.legacy_unknown` | – | |

**Struktur der Nutzerdatei** (`zugaenge.pruefe`, Z. 92–128, 13 Meldungen): Diese Prüfung läuft beim Laden der Datei
und beim Speichern jeder Admin-Aktion; ein Treffer heißt, dass die Datei von Hand falsch bearbeitet wurde oder ein
Programmfehler vorliegt. Entschieden 22.11.: ein Code `msg.access.user_file_invalid`; der englische Diagnosetext (Stelle,
Schlüssel) steht intern als `diagnostic_detail` und nur im Serverprotokoll. Das HTTP-Feld `detail` bleibt der für
Aufrufer bestimmte Meldungstext. Die 13 Sätze werden nicht einzeln übersetzt; `benutzer.py` Z. 203 geht darin auf.

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| zugaenge 92–128, benutzer 203 | 13 Strukturprüfungen der Nutzerdatei | `msg.access.user_file_invalid` | –; `diagnostic_detail` nur Protokoll | |

## E. Projekte und Szenarien anlegen

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| server 1099 | Titel: 1–100 Zeichen ohne Steuerzeichen | `msg.access.project_title_invalid` | `max_length` = 100 | |
| server 1101, benutzer 216 | Diese Vorlage ist für den Zugang nicht freigegeben | `msg.access.template_not_permitted` | – | |
| benutzer 335 | Neue Szenarien nur im eigenen Projekt oder in Legacy | `msg.access.scenario_create_own_project_only` | – | |
| benutzer 340 | Zugang oder Projektzuordnung inzwischen geändert | `msg.access.assignment_changed` | – | |
| benutzer 349 | Für dieses Szenario ist bereits ein Ersteller erfasst | `msg.access.scenario_creator_exists` | – | |
| benutzer 438 | Für neue Szenarien sind Typ und mindestens ein Tag erforderlich | `msg.access.scenario_type_and_tag_required` | – | |
| benutzer 375 | Ungültige Archivaktion | `msg.access.archive_action_invalid` | – | |
| benutzer 385 | Läufe des Legacy-Stamms bleiben in der Übersicht | `msg.access.legacy_runs_not_archivable` | – | |
| benutzer 387 | Nur eigene Arbeiten können archiviert werden | `msg.access.archive_own_only` | – | |

## F. Besuchsübersicht (`besuche.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 25–37 | History: … erwartet (5 Strukturprüfungen) | `msg.access.history_file_invalid` | `diagnostic_detail` nur Protokoll (englisch wie in D) | |
| 56 | History konnte nicht gelesen werden: {e}. Aktuelle Kontakte bleiben nur im Arbeitsspeicher. | `msg.access.history_read_failed` | `error` nur Protokoll (kann Pfade enthalten) | |
| 79 | History konnte nicht gespeichert werden: {e}. Aktuelle Kontakte bleiben nur im Arbeitsspeicher. | `msg.access.history_write_failed` | `error` nur Protokoll (kann Pfade enthalten) | |

## G. Seiten

`benutzer.py` Z. 547 (`SEITE_V2`, Anmeldeseite Modell 2) und `zugang.py` Z. 77 (`SEITE`, LAN-Schlüssel) sind HTML mit
festem Text: Schicht 1 (Oberfläche), eigener Bogen.

## Zusammenfassung

| | Anzahl |
|---|---:|
| Stellen nur Modell 1, entfallen | 71 (`benutzer.py` 47, `server.py` 24) |
| Codes `msg.access.*` (B–F) | 63, davon 2 nur für den LAN-Zugang (`lan_key_wrong`, `lan_key_not_set`). Die Bestätigung der Datenschutzhinweise hat zwei Codes. `legacy_token_rejected` gilt für den Kompatibilitätspfad von Modell 1. |
| reserviert, nicht aktiv | `msg.access.admin_only` |
| `msg.common.*` | 2 Codes an 3 Aufrufstellen (`boolean_required`; `json_object_expected` zweimal) |
| Wertcodes statt Text (Ersteller) | 2 |
| Strukturprüfungen gebündelt (Nutzerdatei, History) | 18 Stellen → 2 Codes |
| Schicht 1 (Seiten) | 2 (`SEITE_V2`, LAN-Seite) |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Modell 2 einziges reguläres Zugangsmodell; Modell 1 aus dem Betrieb entfernt. Migrationswerkzeug bleibt (englische
   Meldungen), Test mit Modell-1-Beispieldatei vor dem Ausbau, Sicherung der Ausgangsdatei.
2. Strukturprüfungen gebündelt: `user_file_invalid`, `history_file_invalid`; englisches `diagnostic_detail` nur im
   Serverprotokoll; HTTP-`detail` bleibt Meldungstext.
3. Klartext-Übergang endet in 1.1: `KC_ADMIN_PASSWORT_HASH` und `KC_SITZUNG_SCHLUESSEL` werden getrennt vorausgesetzt;
   vor der Umstellung prüft ein Schritt die Konfiguration, damit bestehende Installationen ihren Adminzugang behalten
   (`scripts/geheimnisse.py` richtet beide ein). Meldungen nennen die tatsächlich fehlende Variable.
4. `json_object_expected`: ein Code, Statuswerte 400 und 422 bleiben; eine Vereinheitlichung wäre eine eigene, zu
   dokumentierende Änderung am HTTP-Vertrag.
5. Anmeldefehler: ein parameterloser `login_failed` für alle vier Fälle; Text, Code und Status gleich.
6. `access_not_found` parameterlos; Admin-Aufrufe mit eingegebenem Login: `admin_access_not_found` mit `login`.

7. LAN-Zugang bleibt als optionaler gemeinsamer Schlüssel für den Unterricht im lokalen Netz (Regeln in A); Rechte aus
   dem Unterrichtsprofil, keine individuelle Zuordnung. Am Code geprüft: keine Abhängigkeit von Modell 1.

## Umsetzung und Abnahme

Stand 23.11.2026 auf `22e6615` mit lokalen Änderungen. Alle im Meldungsregister erfassten Zugangscodes haben
deutsche und englische Texte. Die Zugangsverwaltung und die Besuchsübersicht zeigen den lokalisierten
API-Text. Die API führt den deutschen Kompatibilitätstext in `detail` weiter. Bei einer ungültigen
Zugangs- oder Besuchsdatei enthält die Antwort eine allgemeine Meldung. Die Diagnose steht im Serverprotokoll.

Die API-Prüfung mit synthetischen Zugängen deckt vier gleich beantwortete Anmeldefehler in beiden Sprachen,
Datenschutzhinweise, revisionsgeschützte Admin-Aktionen, Freigaben, die Leserechte für Beobachter und
die Admin-Ansicht sowie den LAN-Zugang einschließlich eines Szenarios mit Ersteller `lan` ab.
Der JavaScript-Test prüft, dass die Verwaltung beim Anlegen eines Zugangs den englischen Meldungstext anzeigt.
Modell 1 und die bisherigen Konfigurationswege bleiben während dieses Sprachtransfers für Bestandsinstallationen verfügbar.
