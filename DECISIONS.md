# DECISIONS – Entscheidungen

Index aller verbindlichen Entscheidungen, neueste zuerst. **Entschieden hat jeweils der Projektleiter**; Vorschläge
und Recherchen kamen auch von KI-Assistenten ([AGENTS.md](AGENTS.md)). Eine Zeile je Entscheidung: was gilt, warum,
was verworfen wurde, wo es ausführlich steht. Grundsatzentscheidungen haben eine Langfassung als ADR in
[docs/adr/](docs/adr/). Regel: Wer eine Entscheidung trifft oder ändert, trägt sie zuerst hier ein; eine geänderte
Entscheidung bleibt mit Verweis auf die neue stehen.

Gesammelt am 15.11.2026 aus Dokumentation, CHANGELOG und Commit-Nachrichten. Leere Felder: in den Quellen nicht
festgehalten. Alle Daten 2026.

## Architektur, Ablage, Betrieb

| Datum | Entscheidung | Begründung | Verworfen | Ausführlich |
| --- | --- | --- | --- | --- |
| 17.11. | Neue LES-Fälle speichern U/V/W, Θ und q samt Mittelwerten über die vollständige Rechendomain, einschließlich Puffer und voller Höhe; Schnittanzeige ohne 25-m-Grenze | ausdrückliche Entscheidung des Projektleiters: Bei den Kosten der Rechenzeit vollständige räumliche Felder für spätere Fragestellungen jenseits von UTCI und Schnittanzeige aufbewahren; ersetzt die Höhenbegrenzung vom 16.11.; bestehende Ausgabeintervalle und laufende Fälle unverändert | Volumenausgabe nur bis 25 m | [ADR 0004](docs/adr/0004-vollstaendige-3d-ausgabe.md) |
| 16.11. | Optionaler öffentlicher Tokenzugang (`KC_PUBLIC_MODE=1`): individuelle Kennung → vorhandenes Unterrichtsprofil, Pflege im Adminbereich; POST-Anmeldung, achtstündiger separater Nutzer-Cookie, aktuelle Zuordnung bei jeder Anfrage; LAN-Modus unverändert | schlanker Zugang für Personen oder Gruppen ohne Cloudflare Access, Datenbank oder neue Jobverwaltung; Entfernen und Tokenwechsel entziehen Sitzungen den Zugriff | Query-Tokens; Profilrechte allein aus einem Cookie; LAN-Zugang als Umgehung im öffentlichen Modus | [Unterrichtsprofile](docs/web/unterrichtsprofile.md) |
| 16.11. | Schnittauswahl oberhalb von Tagesgang und Karten, anfangs eingeklappt; geschlossener Bereich lädt keine Schnittfelder | Schnitte ohne Scrollen erreichbar, große Felder nur beim Betrachten laden | Schnittsteuerung unter allen Karten; verdeckte 3D-Abfragen bei geschlossenem Bereich | [Anleitung](docs/web/anleitung.md#räumliche-schnitte-erweitert) |
| 16.11. | Schnittpanel für abgeschlossene LES-Fälle: XY/XZ/YZ aus gespeicherten 3D-Feldern bis maximal Z = 25 m, X/Y ohne Ausdünnung; nur vorhandene Gitterpositionen auswählbar | nachträgliche Schnittwahl aus PALM-Ausgabe; 25 m ist die Höhenbegrenzung, kein horizontaler Abstand; bestehende und laufende Fälle bleiben unverändert | vollständige Domainhöhe; horizontale Schnitte nur alle 25 m; Live-Vorschau oder nachträgliche Änderung bestehender Fallausgaben | [Anleitung](docs/web/anleitung.md) |
| 16.11. | Breite Ansicht von links nach rechts: Hof, Ergebnisse, Steuerung; gespeicherte Breiten und Freigaben bleiben an ihre Bereiche gebunden | Steuerung am rechten Rand, Ergebnisse neben dem Hof; Trenner und Einklappfunktionen folgen der neuen Position | Steuerung zwischen Hof und Ergebnissen | [Anleitung](docs/web/anleitung.md) |
| 16.11. | Die Webanzeige verwendet für Vergleichsgrößen die vorhandene Backendfunktion `ergebnisse.entsprechung`; Metadaten geben deren Zuordnung weiter, abweichender Zeitbezug wird angezeigt | UTCI und Tₘᵣₜ bei LES-Mittel gegen Oberflächen-Momentanwert nicht vor der bestehenden API-Zuordnung ausblenden; dieselbe Regel für Karten und Tagesgang | zusätzliche Mittelwertregeln im Frontend; exakte Namensprüfung verwirft einen bereits unterstützten Vergleich | [Anleitung](docs/web/anleitung.md) |
| 16.11. | Ergebniskarten und Vergleichstabelle folgen der Reihenfolge der Gruppenwahl: Komfort, Strahlung, Oberfläche, Luft, Energiebilanz | Belastung und Strahlungswirkung vor Luftgrößen zeigen; Reihenfolge unabhängig von der Lieferung der Ergebnisgrößen | Kartenreihenfolge aus der Metadatenliste übernehmen | [Anleitung](docs/web/anleitung.md) |
| 16.11. | Unterschiedliche Maßnahmen-/Szenarionamen allein erzeugen keine Vergleichswarnung; Hinweise zu verschiedenem Modus, Antrieb und Gitter bleiben bestehen | Ist gegen Maßnahme ist der beabsichtigte Vergleich; der Name belegt keinen Unterschied der Modellphysik | allgemeine Warnung allein wegen anderer Szenariokennung | [Anleitung](docs/web/anleitung.md) |
| 16.11. | „Ausgewählte Simulation“ behält im einfachen Modus die drei bisherigen Kartenplätze; ausschließlich „Erweitert“ ergänzt weitere Karten nach den vorhandenen Kataloggruppen | Expertenauswertung auf derselben Seite, ohne die eingeschränkte Ansicht zu überladen; ausdrücklich zusätzlich zur Wiederherstellung beauftragt | zusätzliche Panels im einfachen Modus; neue Größen-, Mittelwert- oder Vergleichsregeln | [Anleitung](docs/web/anleitung.md) |
| 16.11. | Aktive Wechsel von Szenario, Simulation, Vergleich, Reiter und Uhrzeit laden Ergebnisse automatisch; periodische Statusabfragen aktualisieren nur Status und verfügbare Zeitpunkte; „Neu laden“ erneuert dieselbe Auswahl | große Ergebnisdaten beim Betrachten laufender Simulationen nicht fortwährend neu lesen | Statusabfrage lädt jedes Mal den vollständigen Vergleich; zusätzliche Klickpflicht bei aktiven Wechseln | [Anleitung](docs/web/anleitung.md) |
| 16.11. | Baumvorlagenauswahl und Anpassbarkeit ihrer Parameter getrennt speichern; freie Parameter erweitern die angehakte Auswahl nicht | ausgewählte Bäume im Unterricht anbieten und trotzdem verändern lassen | freie Parameter setzen die Vorlagenliste auf `null` und öffnen den ganzen Katalog | [Unterrichtsprofile](docs/web/unterrichtsprofile.md) |
| 15.11. | Darstellung, Unterrichtsprofil und Berechtigung getrennt; Profile als JSON, Pflege über passwortgeschützte Adminseite in der Menüleiste; Durchsetzung an der Web-API | einfache Pflege und frei gestaltbare Aufgaben ohne selbst freischaltbare Verwaltungsrechte; ohne aktive Einschränkung bestehende Aufrufe weiter zulassen | YAML, bloßes Ausblenden, umfassende Kontenverwaltung | [Unterrichtsprofile](docs/web/unterrichtsprofile.md) |
| 15.11. | Zentrale Dokumente AGENTS, ARCHITECTURE, SCIENCE, STATE, DECISIONS im Wurzelordner; Arbeits- und Softwarestand in STATE zusammengeführt; Rechnerbezogenes in `AGENTS.local.md` | eine Stelle je Frage | neue Dateien neben den alten | [AGENTS.md](AGENTS.md) |
| 15.11. | Standort und Projekt getrennt, schlank: Erbprojekte verweisen mit `"standort"`, kein Umzug | Schülergruppen am selben Hof mit eigenen Varianten und Ergebnissen | voller Umbau mit `standorte/` (Aufwand; später möglich) | [Ablage](docs/ablage.md#standort-und-projekt) |
| 15.11. | Meteorologie kuratiert beim Standort, im Projekt gespiegelt (Verweis), Änderungen als Fassung im Projekt, zurück nur durch Kuratieren | ortsgebunden, aber verbesserbar, ohne andere Projekte zu ändern | Kopie je Projekt; Projekte schreiben in den Standort | [Ablage](docs/ablage.md#standort-und-projekt) |
| 15.11. | Nur Linux; Windows mit WSL2 verworfen | Arbeitsrechner wird mit Linux neu aufgesetzt; ENVI-met läuft unter Wine | WSL2 | [install/README.md](install/README.md) |
| 15.11. | Pläne nur als Zeichenvorlage (georeferenziertes GeoTIFF), nie Teil des Modells; abgelegte Pläne werden nie überschrieben (neue Fassung `_2`) | Szenario-JSON bleibt die Referenz; Herkunft nachvollziehbar | Plan direkt ins Modell; Georeferenzieren im Browser (vorerst) | [Anleitung](docs/web/anleitung.md#plan-als-vorlage) |
| 15.11. | Raster und PALM-Ausgaben nie in git (auch nicht git-lfs); Ablage in drei Schichten; Ablegen nach jedem Lauf automatisch, Auswahl abgrenzbar (Fall, Batch, Projekt) | git bleibt schlank, Prüfsummen sichern die Daten; Ablegen von Hand macht keiner | Raster im Daten-git; Ablegen von Hand | [Ablage](docs/ablage.md) |
| 15.11. | Zugang von außen vorerst nicht lösen; Übergabe einfach (Herunterladen, später FTP o. ä.), die Logik aber umsetzen | Uni-Netz nur mit beiden Rechnern im VPN; SSH ins Uni-Netz für Nutzer zu schwer | Freigabe über das HRZ jetzt | [Netzbetrieb](docs/web/netzbetrieb.md) |
| 15.11. | Kein Rückweg von Ergebnissen nach QGIS; QGIS ist Zulieferer des Standortpakets | Herkunft bleibt im Paket | Ergebnisse in QGIS ändern und zurückspielen | [Auswertung](docs/auswertung-konzept.md) |
| 15.11. | ENVI-met-Arbeitsstände aus `docs/data` in den Datenordner verschoben | Daten nicht im Code-Repo | | [Ablage](docs/ablage.md) |
| 15.11. | Inkonsistente Fälle (alter Code, Schichtdicken-Fehler, Abbrüche) gelöscht, konsistente behalten; Steinmühle OpenData ohne Bäume rechnen | Übersicht; nur gültige Datensätze | alles aufheben | [Aufgaben](docs/todo-analyse.md) |
| 14.11. | Studien liegen in Datenordnern getrennt vom Code, mit eigenem git | wissenschaftlich versionierbar | Daten im Code-Repo | [Ablage](docs/ablage.md) |
| 14.11. | Offene Daten sind der Hauptweg zum Basismodell, ENVI-met der Sonderweg | übertragbar auf jeden Standort in HE und NRW | ENVI-met als Hauptweg | [Ablage](docs/ablage.md#zwei-wege-zum-basismodell) |
| 14.11. | Namen der Basismodelle: `KAM_` für ENVI-met-Vorläufer, `OpenData_` für offene Daten | Herkunft im Namen erkennbar | `steinmuehle_marburg` | [Ablage](docs/ablage.md) |
| 14.11. | Planung eines eigenen Kerns ruht (nicht aufgegeben) in `legacy/planung-eigener-kern`; Pilotimport und tote Versuchsskripte gelöscht | eine Baustelle; PALM trägt | eigenen Kern weiterplanen | [Aufgaben](docs/todo-analyse.md) |
| 13.11. | Herkunftslücke der Basismodelle Liebig und Steinmühle (ENVI-met-Vorläufer) hingenommen | Modelle waren in ENVI-met operationell | Nachkartierung | [Ablage](docs/ablage.md) |
| 11.11. | Eigene Weboberfläche statt palmrungui oder PALM-4U GUI | Bildungszweck mit Szenarien und Vergleich; Fraunhofer-Repositories am 11.11. nicht erreichbar | palmrungui, PALM-4U GUI | [Wiederverwendung](docs/palm/decisions.md) |
| 11.11. | Rechner hal2 mit 8 Prozessen auf den P-Kernen; Kernzahl nicht weiter untersuchen (Kerntest 14.11.: 16 nicht schneller) | schnellster Weg auf diesem Rechner | Optimierung der Kernzahl | [Methode 1](docs/palm/methode-les-tagesgang.md#1-fragestellung-und-rahmen) |
| 11.11. | Erst die Legacy-Testszene, Import echter Standorte danach | eine Baustelle nach der anderen | | [Methode 1](docs/palm/methode-les-tagesgang.md#1-fragestellung-und-rahmen) |
| 10.11. | PALM-basierte Physik hat Vorrang vor eigenem Kern | geprüfte Physik statt Eigenentwicklung | eigener Kern (ruht) | [ADR 0002](docs/adr/0002-palm-vorrang.md) |
| 10.11. | Neustart, v0.8 eingefroren | | Weiterbau von v0.8 | [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md) |

## Physik, Antrieb, Rechnung

| Datum | Entscheidung | Begründung | Verworfen | Ausführlich |
| --- | --- | --- | --- | --- |
| 15.11. | Gründach auf sehr leitfähigem Dach: Unterbau aus dem häufigsten gedämmten Dachsatz (Option B), sichtbar als Modellanpassung | PALM-Kopplung Grün–Dach instabil (SIGFPE, Bisektion) | Gründach dort weglassen (A); PALM patchen | [Methode 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| 15.11. | Rauigkeitsgrenze von PALM zulassen (`allow_roughness_limitation`), je Fall ausweisen | LSM0048 brach jeden OpenData-Fall ab; hohe Vegetation gehört in die Kronen | stille Begrenzung; z0 im Paket senken | [Methode 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| 15.11. | Bodenfeuchte 0,25 m³/m³ nur als Startwert aller LSM-Schichten, PALM-Standardprofil; kein Angleichen an ENVI-met | ENVI-met nutzt den Boden als Randbedingung, PALM hat ein gekoppeltes LSM; Wurzelraum und Kultisol fehlen ohnehin | ENVI-met-Bodenschichten als Wahrheit; gemessene Wäldchen-Feuchte | [Antrieb 2.4](docs/palm/antrieb-wege.md) |
| 15.11. | Oberflächenmodus: UTCI mit dem Profilwind; `wspeed_10m*`, `ta_2m*` und die anderen 2-m-Diagnosen sind dort nur Anfangsprofil und werden ausgeblendet | PALM rechnet im Vorlauf keine Luft | 2-m-Werte des Vorlaufs anzeigen | [Aufgaben](docs/todo-analyse.md) |
| 15.11. | ENVI-met-Vergleich nur mit der 5.x-Vorgabe (Wind 2 m/s); ältere Versionen nicht vergleichbar | Vorgaben im ENVI-guide 5.9.0 belegt | | [Belege](docs/palm/belege/) |
| 15.11. | Sonnensegel nicht als eigene Maßnahme | | Sonnensegel als Maßnahme (11.11. noch vorgesehen) | [Studien](docs/studien.md) |
| 14.11. | Puffer-Vorgabe Faktor 2 (ersetzt 5) | LES mit 2 stabil (`kb_d_r180_ist_les`, 459 LES-Minuten), schneller | Faktor 5 | [Anleitung](docs/web/anleitung.md) |
| 13.11. | PALM wird nicht gepatcht; Strahlung im Oberflächenmodus bleibt wolkenlos | Eingriff in PALM vermeiden; die LES nutzt die Messung | PALM-Patch für den Vorlauf | [Methode 4.5](docs/palm/methode-les-tagesgang.md#45-gemessener-antrieb-messreihe) |
| 13.11. | Burntest D zuerst nur als verkürzte Probe; über den Rest nach der Auswertung entscheiden | 26 Fälle ≈ 10 Tage Rechenzeit | volle Stufe D sofort | [Burntest](docs/palm/burntest.md) |
| 11.11. | LES-Tagesgang über Offline-Nesting (Randbedingung, kein Nudging, kein Large-Scale-Forcing), STG am Einlass | zyklisches Gebiet saugt eigene Abwärme an; fester Einstrom ohne Tagesgang | zyklische Ränder, fester Einstrom, RANS (Kosten) | [ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md) |
| 11.11. | Antrieb wie ENVI-met „Simple Forcing“: T, rH linear zwischen Min und Max, Wind konstant, wolkenlos; Werte des heißen Tags aus dem ENVI-met-Dialog | einfachste anerkannte Form („keep it simple“) | TRY-Tag direkt; 1D-Coriolis-Modell mit ug | [Methode 4](docs/palm/methode-les-tagesgang.md#4-antrieb), [Aufbau 8](docs/palm/sparsamer-aufbau-100m.md) |
| 11.11. | Vertikalprofil: Standardprofil (Mischungsschicht über festem Morgenprofil) | einfacher als eine Radiosonde | Radiosondenprofil | [Methode 4.3](docs/palm/methode-les-tagesgang.md#43-profile-am-rand-und-am-oberrand-stündlich) |
| 11.11. | Wind 2 m/s aus Süd (180°) | heiße Tage mit Wind aus SO bis SW realitätsnäher (fachliche Einschätzung, ohne Literaturbeleg) | Ost (90°) | [Methode 4.1](docs/palm/methode-les-tagesgang.md#41-eingaben-einstellbar) |
| 11.11. | Vorrang hat der relative Vergleich der Szenarien und die Laufzeit, nicht die absolute Güte; LES-Fenster = Sonnenhöhe über 30° | Bildungszweck; Rechenkosten | ganzer Tag | [Methode 11](docs/palm/methode-les-tagesgang.md#11-offen) |
| 11.11. | Domainhöhe ≥ 7,5 · h_max; Anker h_max = Maximum aller Szenarien eines Standorts | LES-Regel; gleiches Gitter für alle Szenarien | Oberrand 800–1500 m (Grenzschicht, Methodennotiz TRY) | [Methode 6](docs/palm/methode-les-tagesgang.md#6-domain) |
| 11.11. | Puffer aus homogenem Rasen, schrittweise erweitert, in der Oberfläche ausgeblendet; kein kleinster stabiler Faktor bestimmt | Gebäude nicht am Rand; der kleinste Faktor hängt von Konfiguration und Anströmung ab | Faktor optimieren | [Methode 6.3](docs/palm/methode-les-tagesgang.md#63-puffer) |
| 11.11. | Keine Rauschschwellen ohne Sensitivitätsläufe | ohne Streuung σ keine begründete Schwelle | feste Schwellen vorab | [Burntest](docs/palm/burntest.md) |
| 11.11. | Schattenkontext vereinfacht: Umgebungsring von Hand („Umgebung m“) statt automatisch | einfach, nachvollziehbar | automatische Bestimmung | [Schattenkontext](docs/palm/schattenkontext.md) |
| 11.11. | Gitter 1 m; luvseitiger Puffer zulässig | PALM kennt kein Mindest-dx; nur z0 ≤ 0,5 · z_mo | | [Aufbau 7](docs/palm/sparsamer-aufbau-100m.md) |

## ENVI-met-Import

| Datum | Entscheidung | Begründung | Verworfen | Ausführlich |
| --- | --- | --- | --- | --- |
| 14.11. | INX-Lagen in EPSG:32632 als 25832 mit unveränderten Zahlen; Meridiankonvergenz hingenommen | Transformation 1149: Nullverschiebung, Genauigkeit 1 m | volle Umprojektion | [Aufgaben](docs/todo-analyse.md) |
| 12.11. | Bodenhydraulik aus PALMs Bodenklassen (van Genuchten, Feldkapazität, Welkepunkt) | konsistent mit dem PALM-LSM | ENVI-met-Werte übernehmen | [Adapter](docs/envimet-adapter.md) |
| 12.11. | Säulenpflanzen und Begrünung über eine Zuordnungsliste (`pflanzen_zuordnung.csv`) | ENVI-met-Kennungen haben kein PALM-Gegenstück | | [Adapter](docs/envimet-adapter.md) |
| 12.11. | Unbelegter Boden als Gras; Liebig-Wände mit 20 % Fenster (`–`); Silberpappel als `–` | Lücken und Doppelvergabe in den Vorläufer-INX | | [Adapter](docs/envimet-adapter.md) |

Frühere Wiederverwendungsentscheidungen (10./11.11.2026, nicht fortgeschrieben):
[docs/palm/decisions.md](docs/palm/decisions.md).
