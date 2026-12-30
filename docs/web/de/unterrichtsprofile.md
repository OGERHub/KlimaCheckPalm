# Unterrichtsprofile und Adminzugang

[English: course setup and permissions](../en/unterrichtsprofile.md)

Darstellung, Unterrichtsprofil und Berechtigung sind getrennt. Die Datei
`web/klimacheck_web/unterrichtsprofile.json` liefert die Vorgaben; die Adminseite
unter **Admin** in der Menüleiste bearbeitet dieselbe Struktur über Formulare.
Die Profilbearbeitung hat Untertabs für Darstellung, Auswahl, Bäume, Rechnung und
Rechte. Nutzerzugänge werden über eine Suche und ein Dropdown einzeln bearbeitet;
Kontaktübersicht und Besuchsverlauf sind eigene Untertabs. Der Verlauf bietet
Nutzer- und Zeitfilter (lokale Uhrzeit, überschneidende Besuche).
Tab- und Auswahlwechsel bewahren ungespeicherte Eingaben.
Serverprüfung: `web/klimacheck_web/profile.py`, Anbindung: `server.py`.

Angemeldet wird auf `/anmelden` mit Login und Passwort ([Zugänge](zugaenge.md)).
Der frühere Direktlink `/anmelden#token=…` ist mit dem Tokenmodell entfallen (13.12.2026).

## Unterricht vorbereiten

**Admin → Unterricht vorbereiten** bündelt Projekt, Stufe (Einfach, Unterricht oder Forschung), Lernpfad
und bestehende Zugänge. Lege ein Kursprofil an oder öffne einen vorhandenen Kurs.
Wähle die Vorlage **Mikroklima auf der Spur** und das Projekt **HumF**. Wenn
HumF im Katalog steht, setzt **HumF-Beispiel einrichten** beides voraus.
Für einen Versuch ohne eigene atmosphärische Rechnung kann die Gruppe
vorhandene Ergebnisse auswerten. Der Haken **Fälle planen und rechnen** gibt
die Fallplanung frei, soweit der Projektzugriff des Lernzugangs dies erlaubt.

Unter **Aktionen je Lernschritt** kannst du für diesen Kurs einzelne Knöpfe ausblenden.
**Lernschritte prüfen** nennt offene Voraussetzungen je Aktion, etwa eine fehlende
Baumvorlage, eine gesperrte Fallplanung oder fehlende Beobachtungen. Die Prüfung
berücksichtigt den bereits eingeräumten Projektzugang und prüft ein zugeordnetes
Laufpaar. Arbeitsaufträge bleiben redaktionell zu prüfen. Nach dem Speichern öffnet **Lernpfad-Vorschau** den Pfad im Admin-Modus.
**Ansicht als Lernzugang** öffnet die schreibgeschützte Sicht des zugewiesenen Kontos.
Lernende öffnen den Kurs mit ihrem eigenen Login über **Lernpfad öffnen**.

Die Kursleitung wird pro Kursprofil ausdrücklich ausgewählt.
Sie sieht **Unterricht vorbereiten** in der normalen Oberfläche und kann ihre
zugewiesenen Kurse pflegen. Sie kann weder das Kursprojekt wechseln noch
Zugänge zuweisen oder die vom Volladmin freigegebenen Werkzeuge und Rechenrechte
erweitern. Sie wählt Ist-Lauf und Plan-Lauf, die Werkzeuge der Schritte und unter **Texte je Schritt** eigene
Aufträge in Deutsch und Englisch; leer gelassen gilt das Original, **Original wiederherstellen** setzt einen Schritt
zurück. Beim Lernpfad **Schulhof planen** schaltet sie dazu **„Selbst ausprobieren“ anbieten** an oder aus. Die
Seite prüft beim Wählen sofort: Der Ist-Lauf muss aus dem Ist stammen, der Plan aus einer für das Projekt
freigegebenen Variante, und jeder Lernzugang muss Mitglied des Kursprojekts sein. Sonst nennt sie den Grund und
speichert nicht. Leitet sie das Kursprojekt, stellt sie unter **Höchste Höhen im Projekt** (eingeklappt) die höchste
Höhe für Bäume und für Gebäude ein und speichert sie mit **Höhen speichern** (`POST /api/unterricht/hoehen`; ohne
Einstellung je 30 m). Im Kurs übernimmt das Formular für Mitglieder alle Werte vom Ist-Lauf und zeigt sie gesperrt;
für Projektleitung und Admin gilt das nicht. Hinweise für den Unterricht: [Handreichung Schulhof planen](handreichung-schulhof.md). Beiden Rollen steht die Beobachtungsansicht offen. Die Kursleitung
kann Beobachtungen für die von ihr betreuten sichtbaren Kursprojekte importieren.

### Mikroklima auf der Spur

Die fünf Schritte verbinden Frage, Sensorprotokoll, Fallrezept, Vergleich und
Erklärung. Als Übung produziert **Messung und Modell → Beispielreihe übernehmen**
eine ausdrücklich synthetische Reihe an zwei freien Modellzellen des gewählten
Projekts. Für den Ist-Fall wird ein Lauf mit passendem Datum und Zeitfenster
gebaut oder bereitgestellt. Mit demselben Ablauf untersucht die Gruppe anschließend
die Praktikumsdaten. Der Vergleich mit synthetischen Daten demonstriert die
Arbeitsweise.

**Beobachtungen importieren** nutzt UTF-8-CSV mit der Kopfzeile
`sensor,lon_deg,lat_deg,height_m,quantity,unit,time,interval_s,value`.
Koordinaten stehen in WGS84, die Höhe in Metern über Grund und die Einheit
als `degC`. `tsurf` bezeichnet Oberflächentemperatur. Dafür steht `height_m`
auf null und die Herkunft beschreibt die Zieloberfläche. `ta2m` bezeichnet
Lufttemperatur; ein Modellvergleich ist für zwei Meter über Grund möglich.
`time` ist ein ISO-Zeitstempel mit Offset, bei Mittelwerten das Ende des
Fensters. `interval_s` ist dessen Dauer in Sekunden. Verwende für die regulären
LES-Ausgaben 3600 für Stundenmittel oder 1800 für Halbstundenmittel, passend
zum Messfenster. Null steht für eine Momentaufnahme. Liegen beide Ausgaben
vor, bestimmt die Dauer jeder Messung, aus welcher Datei der Wert stammt.
Sensorposition und Messhöhe bleiben je Sensor-ID gleich. Roh-CSV, Quelle,
Nutzungsfreigabe, Erhalt und Aufbereitung stehen mit SHA‑256 unter
`KC_DATEN/projekte/<projekt>/beobachtungen/<kennung>/`.

Beim Vergleich werden die Koordinaten ins gespeicherte Kerngitter projiziert.
Die NetCDF-Zeitachse bestimmt die absolute Modellzeit. Innerhalb der gewählten
Zeittoleranz wird der nächstgelegene Ausgabezeitpunkt mit derselben
Mittelungsdauer verwendet. Bei einer mittleren Ausgabe vergleicht der Leser
die Enden der Intervalle. Der Modellwert stammt aus der Zelle, in die die
Sensorposition fällt. Die Tabelle zeigt beide Zeitstempel, ihren Abstand,
Beobachtung und Modellwert sowie Modell minus Beobachtung. Die Feldgrößen sind
Oberflächentemperatur und die 2-m-Lufttemperatur einer LES. PALM bezieht die
2-m-Höhe auf die jeweils nach oben gerichtete Modelloberfläche. Prüfe für
die Interpretation daher auch die Zieloberfläche an der Sensorposition.
Die Beobachtungen sind ein eigener Datenbestand. Gemessene Wetterreihen für den
[Modellantrieb](anleitung.md#7-wetter-meteo-profil) werden weiterhin beim Wetter gewählt.

Die Standortzeichnung zeigt schematisch, wie die Messorte A und B vom
Lageplan eines erfundenen Campus ins PALM-Gitter übertragen werden. Die
Farben kennzeichnen Flächen und Schatten. Die Zeichnung wurde mit dem
eingebauten ImageGen erstellt. Die drei Fachdiagramme zeigen Sensorbezug,
UTC-Umrechnung und einen synthetischen Vergleich. Sie sind mit
[dem Diagrammskript](../../../scripts/lernpfad_mikroklima_bilder.py) reproduzierbar.

<details><summary>Bildprompt der Standortzeichnung</summary>

> Scientific-educational diagram as a replacement for the referenced fictional campus illustration in a bilingual school microclimate learning path and a software README. Wide landscape 3:2, clean flat technical cartography, matte near-white background, large high-contrast shapes. Two side-by-side panels. Left: a simple campus plan with one neutral gray rectangular building along the top, warm light ochre paved courtyard below to the left, light green lawn with one round green tree crown below to the right, dark muted green patch at tree indicating shade. Mark exactly two circular, bold, contrasting A and B observation markers, centered on the pavement and beside the tree under the crown, respectively. Right: repeat the exact same top-down orientation and layout as a regular open square PALM model grid. Render building, pavement, grass and tree footprint as clearly gridded shapes in the same colors and repeated positions. Put A and B in the corresponding grid cells. A single prominent dark teal left-to-right arrow in the white gutter shows the transition from site to model. The only headline on the right is 'PALM', and the only other text anywhere is A and B once per panel. Every marker goes on an outdoor patch, never in the building. Equal panel sizes, generous margins. Strong readability on mobile, no decorative apparatus, naturalistic rendering, numerical values, heatmap, logos, simulation output or claims about a real location. The referenced image only establishes the same two environmental conditions, sunny paved ground and shade beside a tree.

</details>

## Eigenen Lernpfad zusammenstellen

Unter [**Admin → Lernpfade**](#eigenständige-lernpfade) eigene Inhalte anlegen,
bearbeiten oder importieren. **Profile → Lernpfad zuordnen** verbindet einen
gespeicherten Pfad mit einem Projekt und bei Bedarf mit einem Laufpaar.

Unter **Profile → Simulationsassistent** lässt sich die Abfolge der
Rechenformulare und deren Beschriftung anpassen. Verfügbare Materialien,
Bäume, Wetterlagen und Rechenrechte werden im Profil festgelegt.

Unter **Darstellung → Kartentitel** stehen **Untersuchungsgebiet** und **Schulhof** zur Wahl.
Die Einstellung heißt in der Profildatei `darstellung.kartentitel` und verwendet `study_area` oder `schoolyard`.

Technische Ablage: optional `darstellung.assistent` mit `titel`, `einleitung`,
`schritte` (Baustein, Titel, Text, Grafik) und `beschriftungen`. Bestehende Profile
ohne diesen Block verwenden den Standardassistenten.

### Schwebender Lernpfad für den Bachelor-Kurs

Die Profilvorlage **`bachelor_modellieren_2026`** verbindet die vorhandene
Satelliten-LST-Auswertung mit physikalischer Oberflächenmodellierung in einer
Kurssitzung: Hotspot und Frage → Prozesshypothese → eine Maßnahme → Befund oder
Prognose → Urteil und Grenzen. Der Oberflächenmodus gibt Luft und Wind vor;
aus ihm wird keine berechnete Luftabkühlung abgeleitet. LES bleibt außerhalb
dieses Kurspfads. Didaktische Grundlagen und Modellgrenzen: [SCIENCE](../../../SCIENCE.md).

Für einen neuen Pfad lassen sich je Schritt ein Arbeitsauftrag, ein
**Erwartetes Ergebnis** und Kartenaktionen erfassen. Im Bachelor-Kurs sind
alle fünf Denk- und Dokumentationsschritte vorgesehen.
Das Fenster ist nicht modal:
am Kopf verschieben, verkleinern und über **Lernpfad öffnen** in der Kopfzeile fortsetzen. Die Karte
bleibt bedienbar. Notizen, aktuelle Position und eigene Häkchen bleiben beim
Schrittwechsel und Wiederöffnen innerhalb derselben geöffneten Seite erhalten.
Sie werden weder serverseitig gespeichert noch nach dem Neuladen wiederhergestellt.
**Lernnotiz herunterladen** sichert Aufträge, Notizen, Selbstprüfung und letzte
Kartenhinweise lokal als Text. Häkchen sind keine fachliche Bewertung.

Der normale Rezeptassistent (das Fallformular) steht dagegen fest unter **Simulation planen** und hat kein
Schließen. Seine Kartenaktionen halten die Eingaben; eine neu angelegte Szenariokopie wird in der Auswahl
übernommen. Der erneute Klick auf **Fall planen** erhält die laufende Bearbeitung. Lernpfad und Fallformular
haben getrennte Fenster und stören sich nicht.

**Als Admin testen.** Unter **Admin → Lernpfade → Lernpfad-Vorschau** ein Profil
mit gespeichertem Lernpfad auswählen und **Vorschau öffnen** anklicken. Im Profileditor
führt auch **Lernpfad zuordnen → Vorschau öffnen** dorthin. Die schreibgeschützte
Vorschau verwendet das gespeicherte Profil und die zugeordnete Projektkarte.
Lernende öffnen den Pfad über **Lernpfad öffnen** mit ihrem eigenen Zugang.

Der Vergleichsschritt bietet ausschließlich abgeschlossene Oberflächenfälle
des gewählten Projekts als Ist-/Maßnahmenauswahl an. Modus, Gittergröße, Antrieb
und Zeitbezug werden vor dem Öffnen verglichen; die vorhandene Ergebnisansicht
bleibt für weitere Hinweise zuständig. Neu gezeichnete Ideen werden nicht als
berechnete Variante ausgegeben. Fehlt ein Paar, wird die Erwartung ausdrücklich
als noch ungeprüfte Prognose dokumentiert. Kein Lernpfadknopf startet ein Modell.

Über **Admin → Profile → Mitgelieferte Profilvorlage** lässt sich der Kurs
als neues Profil übernehmen. Ein vorhandenes Profil derselben Kennung wird
nicht überschrieben. Erst **Speichern** schreibt den Entwurf.

Die mitgelieferte Profilvorlage hat zunächst **keine Projektfreigabe und keine
Rechenrechte** und legt keine Nutzergruppe an. Zuerst einen vorhandenen Marburger Fall zuordnen, anschließend
das Profil den gewünschten Zugängen zuweisen. Ein eigenes Gruppenprojekt und
Kopien von Ergebnissen sind davon getrennte Einrichtungsschritte.

Technisch ergänzt der optionale Schalter `darstellung.assistent.lernmodus`
die vorhandenen Text-/Grafikmodule um `abschluss` und `aktionen` je Schritt.
Alte Profile funktionieren unverändert. **Vor Installation eines solchen Profils
eine Webinstanz mit der neuen Profilprüfung laden**; ältere laufende Prozesse
kennen die zusätzlichen Schlüssel nicht. Die versionierte Vorlage allein
ändert keine bestehende lokale Profildatei.

## Aktivieren und pflegen

### Drei Stufen

Unter **Profile → Darstellung → Höchste Stufe** legt die Lehrkraft die höchste Stufe fest; mit **Wechsel zu
niedrigeren Stufen** dürfen Nutzende eine niedrigere Stufe wählen und wieder zurück. Höhere Stufen enthalten die
niedrigeren. Gespeichert ist die Stufe in `darstellung.ablauf` (entdecken = Einfach, unterricht = Unterricht,
wissenschaft = Forschung; ein alter Wert `wahl` gilt als Forschung).

| Stufe | Bedienung | Vorbereitung durch Lehrkraft / Administration |
| --- | --- | --- |
| Forschung | vollständiges Fallformular mit LES; Modell, Wetter, Rechnung und Ausgabe prüfen | geeignete Projekte/Daten und freigegebene Parameter festlegen |
| Unterricht | nur Oberflächenrechnung; Tag, Wetter, Umgebung, Reihen, OpenData und Materialien nach Rechten; Untersuchungsgebiet ansehen, Maßnahmen erproben und Ist/Plan vergleichen | Profil kopieren, Fragestellung, Vorlagen, Wetter und veränderbare Parameter auswählen |
| Einfach | nur Oberflächenrechnung; Gebiet, Szenario und Gestaltungswerkzeuge, alles andere fest mit kurzem Text | genau einen Beispielhof/Projektzugang zuweisen, wenige Werkzeuge und Materialien freigeben, Wetter und Rechnung festlegen |

Kurse behalten ihren Wechsel; ein Kurs mit einer Stufe zeigt kein Auswahlfeld.

Die mitgelieferte Konfiguration enthält zusätzlich die Muster `wissenschaft`
und `entdecken`. Bestehende lokale Profil-Dateien werden nicht automatisch
überschrieben: dort ein vorhandenes Profil kopieren und den Ablauf einstellen.
Die Entdecken-Vorlage hat anfangs **keine Projektfreigabe** und kann erst nach
Zuweisung eines Beispielhofs verwendet werden. Für diese Vorlage nur Belag/Baum,
wenige Materialien und feste Baumparameter freigeben; technische Rechte wie
Diagnose, Projekte verwalten und Wetter bearbeiten weglassen. Vor dem Unterricht
Ausgangsfall und gewünschte Vergleichsfälle vorbereiten. Neue Ideen brauchen
zunächst eine Rechnung; die Oberfläche erzeugt keine fiktiven Temperaturergebnisse.

Die Rechenartauswahl nennt **Oberflächenrechnung zuerst, LES danach**. Einfach und Unterricht
verwenden ausschließlich die Oberflächenrechnung: LES wird in den Auswahlen
entfernt und auch an der API zurückgewiesen. Für dieses Lehrprofil wird die
wirksame Rechenart auf Oberflächenrechnung und die Ensemblekennung auf null
gesetzt. Vorhandene Fälle und laufende Prozesse werden nicht umgestellt.

Die Workflowkarten verwenden die vorhandenen Erklärgrafiken; Aktionen führen zur
bestehenden Hofkarte und Ergebnisanzeige. Beim ersten Eingriff in den Ist-Zustand
entsteht eine eigene Variante `meine_idee…`, der Ausgangshof bleibt erhalten.
Präsentationswechsel schaltet keine Rechte frei. Ein festgelegter Ablauf wird
im Formular beibehalten; API-Prüfungen gelten auch für manipulierte Aufrufe.

Ein Profil für den Forschungsablauf kann frei einstellbare Rechenwerte und das
Rechenrecht anbieten. RANS, die Auswahl „Experte“ und PALM-Detaileinstellungen setzen zusätzlich
die [PALM-Expertenfreigabe am einzelnen Zugang](zugaenge.md#verwaltung) voraus.

### Zugang einrichten

1. Auf dem Server das Adminpasswort als Hash hinterlegen:
   `python3 scripts/geheimnisse.py adminpasswort --schreiben` fragt das Passwort
   und trägt `KC_ADMIN_PASSWORT_HASH` sowie, falls noch keiner da ist,
   `KC_SITZUNG_SCHLUESSEL` in die Umgebungsdatei ein. Es gibt kein
   Standardpasswort und kein Klartextpasswort; ohne beide Werte startet der
   Webserver nicht. Sie werden beim nächsten regulären Webserverstart
   übernommen; laufende PALM-Jobs sind vom Webserver unabhängig.
2. **Admin** öffnen und das Passwort eingeben. Die Anmeldung gilt acht Stunden
   im jeweiligen Browser. **Abmelden** beendet sie dort. Eine Passwortänderung
   macht bisherige Admin-Cookies nach Übernahme durch den Server ungültig.
3. Im Tab **Profile** ein Profil bearbeiten oder kopieren. Eine neue Kennung ist optional; ohne
   Eingabe erzeugt der Kopierknopf einen freien Namen wie `unterricht_kopie`.
   Die Rückmeldung am Kopierbereich nennt den Namen und den noch nötigen
   Speicherschritt. Werkzeuge,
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
4. Oben **Speichern** wählen. Die API prüft folgende Anfragen sofort dagegen;
   angemeldete Browser laden ihre Oberfläche spätestens nach dem nächsten
   Profilabruf neu (alle 20 Sekunden). Welches Profil gilt, bestimmt die
   Nutzervorlage des Zugangs ([Zugänge](zugaenge.md)). Ein „aktives
   Unterrichtsprofil“ gibt es seit 13.12.2026 nicht mehr: Seit jede Anfrage
   einen Zugang braucht, galt es nur noch für den Admin.

Adminrechte gelten auch beim Wechsel zur normalen Oberfläche, bis zur Abmeldung
oder bis das Cookie abläuft. Der Admin arbeitet dort ohne Unterrichtsprofil:
Die Titelleiste zeigt „Admin“, alle drei Stufen sind wählbar
(ohne frühere Wahl Forschung, `profile.stufe`), die Rechenwerte sind die Vorgaben des Servers. Wie ein Zugang die
Oberfläche sieht, zeigt **Ansicht als** in der Zugangsverwaltung.
Adminrechte lassen sämtliche Auswertungsgruppen zu. Die einfache Darstellung zeigt weiterhin
nur die drei bisherigen Kartenplätze unter „Ausgewählte Simulation“, soweit freigegeben;
weitere Kartenpanels erscheinen nur in der Stufe Forschung.
Nach dem Speichern führt **Abmelden** direkt zurück zur normalen Oberfläche.
Zum Prüfen der Schüleransicht einen anderen Browser oder ein privates Fenster
verwenden. Ein Zugang verleiht keine Adminrechte;
auch localhost braucht für Adminaktionen das gesonderte Passwort.

## Datei und Bedeutung

Die bearbeitete Datei liegt unter `KC_PROFILE`, ohne Vorgabe unter
`$KC_DATEN/gemeinsam/unterrichtsprofile.json`. Der Installer legt sie bei der
Ersteinrichtung aus der mitgelieferten Vorlage an. Fehlt sie, enthält sie noch
den entfallenen Schlüssel `aktiv` oder ist sie ungültig, bricht `web/starten.sh`
mit Datei und Hinweis ab (deutsch und englisch). Zur Laufzeit gilt dasselbe als
Sperre: kein Rückfall auf die Vorlage oder auf offene Rechte.
`scripts/profildatei_umstellen.py` entfernt `aktiv` aus einer bestehenden Datei
(erst Trockenlauf, mit `--anwenden` Sicherung und Prüfsummen) oder legt eine
fehlende Datei aus der Vorlage an. Direkt vorgenommene Änderungen werden bei der
nächsten Anfrage gelesen. Eine beschädigte Datei muss direkt berichtigt werden.

| Feld | Bedeutung |
| --- | --- |
| `version` | Strukturversion, derzeit `1` |
| `profile` | Benannte Profile; Kennung mit a–z, 0–9, Unterstrich |
| `darstellung.ablauf` | Höchste Stufe: `entdecken` (Einfach), `unterricht`, `wissenschaft` (Forschung) |
| `darstellung.wechsel` | Ob Nutzende zu niedrigeren Stufen wechseln dürfen |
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
Parameterprüfung bleibt bestehen. Im vollständigen Katalog sind Gattungen mit Literaturwerten in der
Materialdatenbank (`core/klimacheck_core/materialdatenbank.json`) grün hervorgehoben; alle anderen Katalogeinträge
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

- **offen**: alle Rechte und keine Auswahlbeschränkung. Seit 12.12.2026 ist es ein
  gewöhnliches Profil ohne Sonderbehandlung: Anfragen durchlaufen dieselbe Prüfung wie
  bei jedem Profil, neue Fälle erhalten die Rechenvorgaben des Profils, und vorbereitete
  Altfälle ohne Webprofil startet nur der Admin. Die Profilverwaltung verlangt das Adminpasswort.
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
Maßnahmenliste gegen das Profil des Zugangs geprüft. Versteckte oder manipulierte
Browserfelder erlauben keine Abweichung von festgelegten Rechenwerten.

Jeder schreibende Weg der API ist an ein Recht gebunden; Wege ohne Recht sind gesperrt.
Ausnahmen sind nur Anmeldung, lesende Auswertungen, Adminwege und die Kursleitung, die ihre
Kurse selbst prüft. Eine Laufnotiz verlangt das Recht „Simulationen vorbereiten und starten“
und zusätzlich Schreibzugriff auf den Lauf; wer einen Lauf nur sehen darf, schreibt keine Notiz.

Für neu über ein Webprofil vorbereitete Fälle entsteht zusätzlich
`<fall>_webprofil.json` im neuen Jobordner. Vor einem späteren Einzel- oder
Batchstart prüft die API die eingefrorenen Einstellungen und Maßnahmen erneut.
Altfälle ohne diesen Nachweis startet nur der Admin; kein Profil erlaubt ihren Start ungeprüft. Bereits gestartete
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

## Zugänge, Sitzung und Präsenz

Zugänge mit Login und Passwort legt der Admin unter **Nutzerzugänge** an; Rolle, Projektleitung,
Mitgliedschaft und Teilen beschreibt
[Zugänge](zugaenge.md). Das frühere Tokenmodell (Modell 1) mit Personen- und
Gruppentokens, Selbstregistrierung, alter Nutzertabelle und Selbstlöschung ist am
13.12.2026 entfallen. Einen Zugang entfernt nur der Admin; Projekte, Szenarien,
Ergebnisse, Besuchshistorie und laufende Simulationen bleiben dabei erhalten.

### Abmelden und Zugang wechseln

In der Kopfleiste beendet **Abmelden / Zugang wechseln** die Zugangssitzung dieses
Browsers und öffnet `/anmelden`. Zugangs-, Admin- und Ansichtscookie sowie die früheren
Cookies `kc_nutzer` (Tokenmodell) und `kc_zugang` (LAN-Schlüssel) werden gelöscht, damit
kein parallel vorhandener Adminzugang die Anmeldung umgeht.
Auch bei einer inzwischen ungültigen Nutzerzuordnung ist die Abmeldung erreichbar.
Der vorhandene Schutz gegen schreibende Anfragen fremder Ursprünge gilt weiter.
Andere Browser bleiben angemeldet; Passwörter bleiben unverändert. Projekte,
Besuchshistorie und laufende Simulationen bleiben erhalten. Eine Ausnahme für den
Server selbst gibt es nicht mehr (13.12.2026).

[Impressum und Datenschutz](datenschutz.md) sind vor der Anmeldung unter
`/datenschutz` erreichbar. Der Betreiber hinterlegt die sprachspezifischen Hinweise
für seine Instanz ([Konfiguration](netzbetrieb.md#betreiberangaben-für-die-eigene-installation)).
Das Backend verlangt bei der ersten Anmeldung je Fassung `hinweise_gelesen: true`.
Besuchseinträge werden nach 90 Tagen ab letztem Kontakt bei Zugriff bereinigt.
Die Aufbewahrung technischer Serverprotokolle hängt vom Betrieb ab.

Seit 13.12.2026 braucht jede Anfrage einen Zugang; der Modus ohne Anmeldung
(`KC_PUBLIC_MODE=0`) und der LAN-Schlüssel sind entfallen, der Schalter `KC_PUBLIC_MODE`
ebenso ([Netzbetrieb](netzbetrieb.md#entfallen-seit-13122026)). Der Webserver lauscht
nur auf `127.0.0.1`, der Zugang von außen läuft über den HTTPS-Tunnel. Der Tunnel selbst und seine Zugangsdaten werden weder
ausgelesen noch geändert. KlimaCheck benötigt keine Cloudflare-Anmeldung.
Die tatsächliche Tunnelkonfiguration und ein öffentlicher Ende-zu-Ende-Test sind
damit nicht geprüft.

Vor dem Start prüft `web/starten.sh` die Zugangsdatei (`KC_BENUTZER`, standardmäßig
`~/.config/klimacheck/benutzer_profile.json`): Fehlt sie oder liegt sie noch im Modell 1 oder 2
vor, bricht der Start mit Datei und Hinweis ab ([Netzbetrieb](netzbetrieb.md#auf-dem-server-bei-jedem-start)).
Zur Laufzeit gilt dasselbe als Sperre: Ohne lesbare Zugangsdatei im Zugangsmodell 3
erhält jede geschützte Anfrage HTTP 403, nur die Admin-Anmeldung bleibt erreichbar.

### Zuletzt gesehen

Im Adminbereich unter **Nutzerzugänge → Zuletzt gesehen** stehen Login, eigene
Projekte und letzter erfolgreicher Profilabruf. **Übersicht aktualisieren**
liest den aktuellen Stand; die Adminübersicht erhält keinen periodischen Timer.
Die normalen Browser fragen ihr Profil bereits alle 20 Sekunden ab. Diese bestehende
Anfrage aktualisiert den Zeitstempel, ohne weitere Ergebnisdaten zu laden.

Die Übersicht dient der Abstimmung von Entwicklungsarbeiten. Sie zeigt keine
gesicherte durchgehende Verbindung: geschlossene oder pausierte Browser senden
keinen zuverlässigen Abmeldehinweis. Es gibt keine Anzeige einzelner Arbeitsschritte,
IP-Adressen oder Browsermerkmale. Mehrere Browser mit demselben Gruppenzugang erscheinen
als ein Login.

Die Übersicht **Besuchsverlauf** bleibt über Webserverneustarts erhalten. Ein Besuch
beginnt beim Öffnen oder Neuladen der Oberfläche, auch mit einem noch gültigen
Anmelde-Cookie. Die bestehende Profilabfrage aktualisiert den letzten Kontakt
dieses Besuchs; sie erzeugt keine neue Besuchszeile und ändert weder Profilrevision
noch Ergebnisdaten. Mehrere offene Fenster können getrennte Besuche derselben
Kennung darstellen. Entfernte Zugänge verschwinden aus der aktuellen Kontaktübersicht;
ihre vergangenen Besuche bleiben in der Historie erhalten.

Gespeichert werden ausschließlich eine technische Besuchskennung, der Login,
die beim Öffnen freigegebenen Projekte, Beginn und letzter Kontakt. Die separate Datei
`benutzer_history.json` liegt neben der unter `KC_BENUTZER` gewählten Zugangsdatei,
standardmäßig unter `~/.config/klimacheck/benutzer_history.json`. Sie enthält keine
Passwörter, wird atomar mit Dateirechten 0600 gespeichert und
ist zusätzlich in `.gitignore` ausgeschlossen. Die Anwendungsdaten und die
Profilkonfiguration werden dafür nicht geändert. Bei Profilabfragen und beim
Öffnen der Adminübersicht werden Besuche nach 90 Tagen ab ihrem jeweiligen letzten
Kontakt aus Arbeitsspeicher und Datei entfernt. Das gilt auch nach einem Neustart;
ohne Zugriff gibt es keinen separaten Löschdienst. Der Verlauf ist ein begrenztes
Nutzungsindiz für Gruppenzugänge, kein Beleg fachlicher Arbeitsleistung.

Die Datei wird erst beim ersten Kontakt angelegt; das Öffnen der Adminübersicht
allein legt sie nicht an. Eine defekte vorhandene History-Datei wird nicht
überschrieben. Lese- oder Schreibfehler werden im Adminbereich angezeigt;
Nutzende können weiterarbeiten, ihre aktuellen Kontakte bleiben dann zunächst
im Arbeitsspeicher. Bei einem Lesefehler ist nach Korrektur der Datei ein regulärer
Webserverneustart nötig. Besuche aus der Zeit vor Einführung der Historie können
nicht nachträglich rekonstruiert werden.

## Prüfung

`web/tests/test_zugaenge_web.py` und `web/tests/test_zugaenge_regeln.py` prüfen
Anmeldung, Cookie-Merkmale, Trennung von Admin und Zugang, getrennte eigene Arbeiten,
fremde Schreibversuche ohne Änderung, Freigabe und Entzug ohne neue Anmeldung, Archiv
ohne Datenverlust, Versionssicherung, Rücknahme bei Schreibfehlern, Entfernen eines
Zugangs sowie „Zuletzt gesehen“ und Besuchsverlauf. `web/tests/test_ohne_modell1.py`
prüft Startabbruch und Laufzeitsperre bei fehlender oder alter Zugangsdatei und das
Fehlen der entfallenen Routen. `web/tests/test_benutzer.py` prüft im Browser die
Profilabfrage ohne zusätzlichen Timer sowie Kontaktübersicht und Verlaufsfilter.
`web/tests/test_besuche.py` prüft die unabhängige History-Datei, Schreibfehler,
defekte Dateien und die Erhaltung vergangener Besuche nach Entfernen eines Zugangs.
Kein Test verwendet den echten Tunnel oder startet PALM.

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
Statusabfragen ohne Kartenreload. Die Zusatzkarten sind in der Stufe Forschung verfügbar und
in den anderen Stufen beziehungsweise im gesperrten Modus verborgen. Kein Test startet PALM.

## Eigenständige Lernpfade

**Admin → Lernpfade** verwaltet die wiederverwendbaren Lerninhalte. Hier
lässt sich ein neuer Pfad anlegen, aus einer Vorlage erzeugen oder
importieren, bevor ein Profil oder ein Projekt ausgewählt wird. Vorlagen
für Erkundung, Beteiligung und Forschung liefern eine ausfüllbare Struktur.
Pro Schritt werden Titel, Inhalt oder Auftrag und der optionale Beleg gepflegt.
Für einen neuen Pfad reicht Deutsch oder Englisch. Eine Übersetzung kann später ergänzt werden.
Schritte können hinzugefügt, verschoben und entfernt werden. Die Texte werden
vom Rechenformular getrennt verwaltet.

Mit der optionalen Aktion **Fall planen** führt ein Lernschritt in den
Simulationsassistenten. Teilnehmende mit Planungsrecht können dort ein Fallrezept
vorbereiten. Über **Lernpfad öffnen** kehren sie zu ihrem bisherigen Schritt zurück.

Unter **Profile → Lernpfad zuordnen** den gespeicherten Pfad und das Projekt wählen. Für einen
Vergleich dazu Ist- und Maßnahmenlauf wählen. Der Editor meldet das Ergebnis
der Paarprüfung. Erst das Speichern übernimmt die Zuordnung.
**Einer Person oder Gruppe zuordnen** weist das gespeicherte Profil einem bereits
vorhandenen Einzel- oder Gruppenzugang zu. Leitung, Mitgliedschaft und
Teilen der Projekte gelten wie bisher. Die Vorschau verändert die Karte nicht.
Für die Abnahme den Pfad zusätzlich mit einem Lernzugang ausführen.

Vorhandene Profile mit eingebettetem Lernpfad können weiterverwendet werden.
Bei einer neuen Zuordnung hat der eigenständige Pfad Vorrang. „Schulhof
kartieren“ und die beiden Unterrichtsvorlagen kommen aus demselben
Vorlagenbestand. Die Entsiegelungsaktion setzt verfügbaren Rasen voraus.

### Inhalte im Formular oder als Markdown

Unter **Lernpfade** wählt **Gespeicherten Pfad öffnen** einen vorhandenen
Pfad aus. **Leer beginnen**, **Vorlagen ansehen** und **Datei importieren**
öffnen unterschiedliche Einstiege für neue Pfade. Unter **Vorlagen ansehen**
lassen sich Einleitung und Schritte prüfen, bevor die Vorlage als neuer Pfad
kopiert oder als Markdown-Datei heruntergeladen wird. „Vom Hotspot zur
Maßnahme“ ist vorausgewählt. Sein erster bebilderter Schritt öffnet sich
in der Vorschau. Die Bilder der weiteren Schritte erscheinen beim Aufklappen.

Die mitgelieferten Vorlagen liegen in
[`web/klimacheck_web/lernpfade.json`](../../../web/klimacheck_web/lernpfade.json).
Eine Kopie ist ein eigener Pfad. **Pfad speichern** legt ihn unter `lernpfade`
in der mit `KC_PROFILE` gewählten Profildatei ab.

Im **Geführten Formular** die Inhaltssprache wählen, den **Titel des Pfads**
eingeben und pro Schritt mindestens Titel und Inhalt schreiben. Der
Pfadtitel erscheint nach dem Speichern als Name in der Bibliothek. Ein erwartetes
Ergebnis, Bilder und Kartenaktionen lassen sich bei Bedarf ergänzen. Die
Schritte zeigen ihre Titel und lassen sich umsortieren.

Im **Markdown**-Editor lassen sich alle Schritte auf einmal bearbeiten.
Die Formatierleiste fügt Fett- und Kursivschrift, Listen und Links ein.
Überschriften, Formatierungen und Links werden im Quelltext farbig markiert.
Die Hilfe am Datei-Import zeigt die Struktur und bietet eine gültige
Beispieldatei zum Download. Der Pfad beginnt mit `# DE: Titel` oder
`# EN: Title`, ein Schritt mit `## kennung: Schritttitel`. Bei einer
Übersetzung stimmen Kennungen und Reihenfolge der Schritte überein.
`### Beleg` beziehungsweise `### Evidence` kennzeichnet bei Bedarf das
erwartete Arbeitsprodukt. Bilder im portierten Markdown verweisen auf
die Bildablage der jeweiligen Installation.

Eigene PNG- und JPEG-Dateien können als Schrittgrafik hochgeladen werden.
Im Markdown-Editor setzt der Upload an der Cursorposition eine Bildreferenz
ein. Den Alternativtext dort konkretisieren. Beim Upload wird das Bild als
PNG ohne Quellmetadaten im Datenordner abgelegt. Das Profil muss dem Zugang
zugewiesen sein und das Lernprojekt erreichbar sein, damit sein Kursbild
angezeigt wird.

Der **Simulationsassistent** steuert die Schrittabfolge der Fallrezeptmaske.
Die neue Lehrinhaltsverwaltung ändert weder Rechenvorgaben noch Zugangsrechte.
Beim Zuweisen eines Profils prüft **Einer Person oder Gruppe zuordnen** die
Sichtbarkeit des Kursprojekts und der beiden Läufe für den ausgewählten
Zugang. **Ansicht als gewählter Zugang** öffnet die schreibgeschützte Nutzersicht.
