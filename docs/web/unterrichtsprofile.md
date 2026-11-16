# Unterrichtsprofile und Adminzugang

Darstellung, Unterrichtsprofil und Berechtigung sind getrennt. Die Datei
`web/klimacheck_web/unterrichtsprofile.json` liefert die Vorgaben; die Adminseite
unter **Admin** in der Menüleiste bearbeitet dieselbe Struktur über Formulare.
Serverprüfung: `web/klimacheck_web/profile.py`, Anbindung: `server.py`.

## Aktivieren und pflegen

1. Auf dem Server `KC_ADMIN_PASSWORT` setzen, beispielsweise als exportierte
   Umgebungsvariable in der bereits verwendeten Umgebungsdatei. Es gibt kein
   Standardpasswort. Die Variable wird beim nächsten regulären Webserverstart
   übernommen; laufende PALM-Jobs sind vom Webserver unabhängig.
2. **Admin** öffnen und das Passwort eingeben. Die Anmeldung gilt acht Stunden
   im jeweiligen Browser. **Abmelden** beendet sie dort. Eine Passwortänderung
   macht bisherige Admin-Cookies nach Übernahme durch den Server ungültig.
3. Ein Profil bearbeiten oder kopieren. Eine neue Kennung ist optional; ohne
   Eingabe erzeugt der Kopierknopf einen freien Namen wie `unterricht_kopie`.
   Die Rückmeldung am Kopierbereich nennt den Namen und den noch nötigen
   Speicherschritt. Kopieren verändert nicht das aktive Profil. Werkzeuge,
   Materialien, Wetterlagen, Auswertungen und Projekte an-/abhaken. Bei den Bäumen
   die vorhandenen Vorlagen des vollständigen PALM-Katalogs und gespeicherte eigene
   Vorlagen ankreuzen; die Suche filtert die Liste. Die zugehörigen Baumwerkzeuge
   werden beim Ankreuzen mit freigegeben. Neue Parametersätze sind optional unter
   „Eigene Vorlage zusätzlich anlegen“ erreichbar. Die Rechte stehen separat.
   **Freie Baumparameter erlauben** macht die angehakten Vorlagen veränderbar,
   ohne weitere Bäume freizugeben. Ohne das Häkchen gelten ihre Werte fest.
   **Alle Baumvorlagen zulassen** öffnet ausdrücklich den gesamten Katalog samt
   freien Parametern. RiekeBaum und ChristBaum stehen am Ende der Listen.
   Repository-Vorlagen sind grün und mit „Bibliothekswerte“ gekennzeichnet,
   auch in den Baum-Auswahlboxen der normalen Oberfläche.
   Im einfachen Modus werden deutsche Namen aus `web/klimacheck_web/baumnamen.json`
   vorangestellt, beispielsweise „Lärche (Larix)“. Die botanische Kennung bleibt erhalten.
4. Oben das **aktive Unterrichtsprofil** wählen und **Speichern und anwenden**.
   Die API prüft folgende Anfragen sofort dagegen; andere Browser laden ihre
   Oberfläche spätestens nach dem nächsten Profilabruf neu (alle 20 Sekunden).

Adminrechte gelten auch beim Wechsel zur normalen Oberfläche, bis zur Abmeldung
oder bis das Cookie abläuft. Die Darstellung bleibt unabhängig davon wählbar.
Der aktive Profiltitel steht auch bei uneingeschränkter Auswahl in der Titelleiste.
Adminrechte lassen sämtliche Auswertungsgruppen zu. Die einfache Darstellung zeigt weiterhin
nur die drei bisherigen Kartenplätze unter „Ausgewählte Simulation“, soweit freigegeben;
weitere Kartenpanels erscheinen ausschließlich mit eingeschaltetem „Erweitert“.
Nach dem Speichern führt **Abmelden** direkt zurück zur normalen Oberfläche.
Zum Prüfen der Schüleransicht einen anderen Browser oder ein privates Fenster
verwenden. Der normale LAN-Schlüssel `KC_ZUGANG` verleiht keine Adminrechte;
auch localhost braucht für Adminaktionen das gesonderte Passwort.

## Datei und Bedeutung

Die bearbeitete Datei liegt unter `KC_PROFILE`, ohne Vorgabe unter
`$KC_DATEN/gemeinsam/unterrichtsprofile.json`. Solange sie fehlt, wird die
mitgelieferte Vorgabe gelesen. Erst Speichern legt die persönliche Datei an.
Eine vorhandene ungültige Datei sperrt normale Anfragen; sie führt nicht zum
Rückfall auf offene Rechte. Direkt vorgenommene Änderungen werden bei der
nächsten Anfrage gelesen. Eine beschädigte Datei muss direkt berichtigt werden.

| Feld | Bedeutung |
| --- | --- |
| `version` | Strukturversion, derzeit `1` |
| `aktiv` | Kennung des aktiven Profils |
| `profile` | Benannte Profile; Kennung mit a–z, 0–9, Unterstrich |
| `darstellung.modus` | `einfach` oder `ausfuehrlich` als Vorgabe |
| `darstellung.wechsel` | Ob Nutzende die Detailanzeige selbst wechseln dürfen |
| `unterricht.werkzeuge` | Maßnahmentypen des vorhandenen Szenariomoduls |
| `unterricht.materialien` | Erlaubte Bodenmaterialien aus dem vorhandenen Katalog |
| `unterricht.baumvorlagen` | Benannte Parameterbäume oder PALM-Bäume ohne Position; die Position wird auf der Karte gewählt |
| `unterricht.baumparameter_frei` | Optionales Boolean: Parameter der ausgewählten Vorlagen veränderbar; bei einer Liste ohne diesen Schlüssel gelten deren Werte fest |
| `unterricht.wetter` | Namen idealer Wetterprofile oder Kennungen vorhandener Messreihen |
| `unterricht.auswertungen` | Gruppen wie `utci`, `pt`, `mrt`, `ofl`, `luft`, `wind`, `bilanz`, `tiefe`, `weitere` |
| `unterricht.projekte` | Freigegebene Projekt-/Standortkennungen |
| `rechnung.profil` | Vorhandener Eintrag aus `site/gemeinsam/rechenprofile.json` |
| `rechnung.werte` | Abweichende Vorgaben, beispielsweise Tag oder Wetterkennung |
| `rechnung.veraenderbar` | Welche Rechenwerte Nutzende verändern dürfen |
| `rechte` | Explizit freigegebene Webaktionen |

Bei Auswahllisten heißt `null`: alle, einschließlich später hinzukommender
Einträge. `[]` heißt: keine. Bei `baumvorlagen` bedeutet `null` wie bisher alle
Bäume mit freien Parametern. Eine Liste legt die angebotenen Vorlagen fest;
`baumparameter_frei: true` erlaubt deren Anpassung. Bei PALM-Bäumen bleibt die
Gattung auf die ausgewählte Vorlage begrenzt; Höhe, Kronendurchmesser und LAI
sind über die bestehenden Felder veränderbar. Bei Parameterbäumen werden Höhe,
Kronenansatz, Kronenradius, Dichte und Art vorbelegt und bearbeitbar.
Die API akzeptiert Anpassungen nur mit Bezug auf eine freigegebene Vorlage;
unveränderte bisherige Maßnahmen bleiben auch ohne diesen Bezug zulässig.
Die vorhandene
Parameterprüfung bleibt bestehen. Im vollständigen Katalog sind Gattungen mit Eintrag in
`core/klimacheck_core/baumbibliothek.json` grün hervorgehoben; alle anderen Katalogeinträge
bleiben ebenfalls auswählbar. Die Anzeige nutzt die vorhandene
Parameterauflösung: Repository-Werte haben Vorrang, fehlende Parameter stammen aus
PALM. Gespeichert wird die Gattungsreferenz ohne erfundene oder zusätzlich festgeschriebene
Parameter. Bereits gespeicherte eigene Parametersätze bleiben unverändert auswählbar.
Ist der externe Katalog nicht verfügbar, nennt die Oberfläche dies ausdrücklich.
PALM-Gattungen werden wie bisher bei der
Anwendung gegen palm_csd aufgelöst. Ohne verfügbare Installation bleiben gespeicherte
Vorlagen und die übrige Profilpflege zugänglich. Bei mehreren wählbaren Wetterlagen `antrieb` und `antrieb_reihe` als
veränderbar freigeben. Das Startwetter ist im Formular separat wählbar; bei
Messreihen muss auch der vorgegebene Tag im verfügbaren Zeitraum liegen oder
die Tagwahl freigegeben werden. Wetter-, Projekt- und Profilkennungen sind keine Dateipfade.

Die Adminseite bietet zusätzlich JSON-Anzeige, Übernahme, Dateiimport und
Herunterladen. Änderungen werden vor dem Speichern auf Struktur und bekannte
Kennungen geprüft. Die Datei wird atomar ersetzt; eine zwischenzeitlich über
einen anderen Browser oder direkt vorgenommene Änderung verlangt erneutes Laden.

## Mitgelieferte Profile

- **offen**: bisheriger Funktionsumfang und bisherige API-Vorgaben. Dies ist
  zunächst aktiv, damit vorhandene Aufrufe und vorbereitete Jobs weiterarbeiten.
  Die neue Profilverwaltung selbst verlangt auch hier das Adminpasswort.
- **unterricht**: kurze Darstellung ohne selbst freischaltbaren Detailmodus;
  Beläge, Parameterbaum mit Vorlage, Baum entfernen, Begrünung, Neubau, Abriss und
  Gebäude ändern. UTCI, PT und Tₘᵣₜ; idealer heißer Tag und festes LES-Rechenprofil.
  Szenarien bearbeiten und Simulationen starten sind freigegeben; Verwaltung,
  Import, Export, Batch, Diagnose und Löschen von Läufen zunächst gesperrt.

PT ist die bereits implementierte gefühlte Temperatur aus PALM-BIO, nicht PET.
Im einfachen Modus bleiben die vorhandenen i-Grafiken und die Hilfe zugänglich;
lange Erklärungstexte und lange Tooltips werden zurückgenommen. Ein einfacher
Modus bedeutet keine Änderung der Modellphysik und ist selbst keine Berechtigung.

## Durchsetzung und Kompatibilität

Die Web-API prüft Rechte, Projekte, Maßnahmentypen, Bodenmaterialien,
Baumvorlagen samt Parameterfreigabe, Wetter und Auswertungsgruppen. Import und Kopieren werden
ebenfalls geprüft. Vor der Vorbereitung einer Simulation wird die ganze
Maßnahmenliste gegen das aktive Profil geprüft. Versteckte oder manipulierte
Browserfelder erlauben keine Abweichung von festgelegten Rechenwerten.

Für neu über ein eingeschränktes Webprofil vorbereitete Fälle entsteht zusätzlich
`<fall>_webprofil.json` im neuen Jobordner. Vor einem späteren Einzel- oder
Batchstart prüft die API die eingefrorenen Einstellungen und Maßnahmen erneut.
Altfälle ohne diesen Nachweis bleiben durch Admin oder im offenen Modus startbar;
ein eingeschränktes Profil erlaubt ihren Start nicht ungeprüft. Bereits gestartete
Jobs und Batchskripte laufen mit ihren eingefrorenen Eingaben weiter. Eine
Profiländerung stoppt oder verändert sie nicht.

Vorhandene Fall-, Szenario-, Ergebnis- und Batchformate, PALM-Namelists,
Rechenprofil-Datei, CLI-Werkzeuge und Startskripte werden nicht geändert. Die
Profilprüfung betrifft Anfragen an die Weboberfläche; vertrauenswürdige lokale
Kommandozeilenwerkzeuge erhalten keine neue Rechteverwaltung. Das Exportrecht
erlaubt die vorhandenen vollständigen Datenexporte und Downloads, keine neu
beschnittenen Ausgabeformate.

Dies ist eine gemeinsame Profilvorgabe für Browser ohne Admin-Anmeldung, keine
Kontenverwaltung oder Zuordnung einzelner Schüler zu getrennten Gruppenrechten.
Es gibt keine neuen Rechenkontingente oder Mengenlimits. Der bestehende Schutz
des Ist-Zustands und die bisherigen Parameterprüfungen gelten weiter.

## Prüfung

`web/tests/test_profile.py` prüft die echte ASGI-API mit künstlichen Standorten
und Jobs: Adminschutz auch auf localhost, Anmeldung und Ablauf, Rechte und
Auswahllisten, Import/Kopieren, Rechenvorgaben, vorbereitete Batchfälle und
Kompatibilität alter Aufrufe und unveränderter Jobdateien. Wenn Chrome/Chromium
vorhanden ist, prüft derselbe Test den Editor und die einfache Oberfläche auf
einer eigenen kurzlebigen lokalen Testinstanz. Es wird kein PALM gestartet.

`node web/tests/test_profile_ui.js` prüft zusätzlich die reinen
Darstellungs- und Auswahlentscheidungen. Diese Prüfungen sind keine neue
physikalische Validierung und kein Nachweis anhand echter laufender Jobs.

`web/tests/test_ergebnis_ui.py` prüft zusätzlich die Ergebnisoberfläche im Browser mit
künstlichen Feldern: Adminzugriff trotz eingeschränktem Profil, UTCI/PT/Tₘᵣₜ, beide Vergleiche,
fehlende und später verfügbare Ausgabezeitpunkte, aktive Wechsel, manuelles Neuladen und
Statusabfragen ohne Kartenreload. Die Zusatzkarten sind im Expertenmodus verfügbar und
im einfachen beziehungsweise gesperrten Modus verborgen. Kein Test startet PALM.
