# validation – Fallbau, Prüfläufe und Validierung

Stand 14.11.2026, Version 0.9.0. Was hier liegt:

| Ordner | Inhalt | Doku |
|---|---|---|
| `palm/les_tag/` | Fallbau für PALM (`fall_bauen.py`), gemessene Strahlung in den dynamischen Treiber, Treiber- und NaN-Prüfung, Vergleichsauswertungen | [Methode](../docs/palm/methode-les-tagesgang.md) |
| `palm/burntest/` | Burntest A–D: Robustheit, Rauschen, Sensitivität, Modusvergleich | [Burntest](../docs/palm/burntest.md) |
| `palm/messreihe/` | Messreihe des Oberflächenmodus (Laufzeit, Skalierung, Streuung), Verlauf 10./11.11. | [Verlauf](../docs/palm/stand-und-naechste-schritte.md) |
| `palm/*.py` | Legacy-Hof als Standortpaket, synthetischer Schulhof, Treibervergleich, Karten, NetCDF-Leser, Schattenreichweite | [Werkzeuge](../docs/werkzeuge.md) |
| `ergebnisse/` | abgeschlossene Prüfberichte mit Datum | – |

Ein Vergleich gegen Messungen (Station Steinmühle, 27.06.2026) ist noch nicht gebaut
([Arbeitsstand](../docs/arbeitsstand.md)). Nichts hier ist eine Validierung.

## Prüfplan vom 10.11.2026 (Verlauf)

> Geschrieben für einen eigenen Modellkern vor der PALM-Entscheidung
> ([ADR 0002](../docs/adr/0002-palm-vorrang.md), [ADR 0003](../docs/adr/0003-les-tagesgang-offline-nesting.md)).
> Die Komponententests unten gelten nur noch, soweit KlimaCheck die Größe selbst rechnet (UTCI,
> Schatten, Antrieb); die empirischen Fälle bleiben Kandidaten für die Validierung der PALM-Kette.

### Zeitpunkt und Aussageumfang

Analytische und numerische Komponententests beginnen mit der jeweiligen
Implementierung. Sie benötigen keine vorherige Legacy-Abnahme. Eine vollständige
PALM-Installation gehört zu P0; andere Fremdmodelle sind keine Voraussetzung. Nur tatsächlich betroffene Komponenten
und deren abhängige Rechnungen werden durch einen Fehler blockiert.

1. Analytische Lösungen/Identitäten prüfen die Komponente unabhängig vom
   getesteten Code. Kleine definierte Szenen sind dafür zulässige Prüffälle.
2. Referenzberechnungen oder gezielt eingerichtete Originalroutinen prüfen die
   Verfahrensübertragung. Dies ist noch keine empirische Modellvalidierung.
3. Frühe technische Integration prüft den gesamten Daten-/Szenarioweg unter
   definierten Randbedingungen, zunächst auch mit vorgegebenen Temperaturen.
4. Gekoppelte numerische Tests prüfen Zeitschritt, Rückkopplungen und
   Energie-/Wasserabschluss des dynamischen Kerns.
5. Empirische Validierung beurteilt die vollständige Modellvorhersage erst
   unter geeigneten, nachvollziehbaren Randbedingungen.

Fehlende Abhängigkeiten oder Messdaten bedeuten „nicht ausgeführt“ für den
betroffenen Test; sie gelten nicht als Erfolg und sperren keine unabhängige
Arbeit. Energieabschluss und Fremdcode-Parität sind keine Messvalidierung.

### Sofortige Komponenten- und Integrationstests

| Fall | Zu prüfender Inhalt |
| --- | --- |
| Datenvertrag und Minimalstandort | Gültige Prüfpakete; CRS, Raster, Höhen, Materialcodes und Herkunft; gezielte Ablehnung inkonsistenter Eingaben; anschließend echter Standortexport. |
| Wetter-/Zeitbezug | Rohzeilen, Intervallenergie/Fluss, Einheiten, Fehlwerte, Nacht und Zeitwechsel; unabhängige Sonnenstandsreferenzen mit expliziter Refraktion. Initialisierung und Auswertegeometrie gesondert testen. |
| Geometrie | Analytische DDA-/Prismenschnitte, Flächenbilanz, freie Ebene und Schlucht; Kanten-/Achsenfälle und Rasterkonvergenz. |
| Kronen | Beer-Lambert-Säule, Blattflächenerhaltung, Kronenansatz sowie identische Wirkung von Bestand und Maßnahme. Dynamische Grundvariante: T_leaf=Ta und korrekt gebuchte Nettoenergie des Kronenreservoirs; Tmrt-Sensitivität gegen vorgegebene Blattabweichungen. Niedrige Vegetation über Material-/Wasserbaustein prüfen. |
| Strahlung und Empfänger | SW/LW, Reziprozität, Randexport, schwarzer/isothermer Hohlraum; Orientierung von Boden/Fassade und Körpergewichtung der Person ausdrücklich unterscheiden. |
| Wiederverwendung | Cache-Ausgabe gegen vollständige Neuberechnung bei unverändertem Lauf, Material-/LAD-Wechsel, anderer Auswertehöhe und verändertem Hindernis. |
| Technischer Ist-/Plan-Lauf | Einlesen bis Szenariodifferenz mit deklarierten Temperaturen und Referenzwind; noch keine Behauptung dynamischer Prognosegüte. |
| Wärmeleitung | Periodenlösung, asymmetrische Mehrschichten und Zeitschrittkonvergenz; oberste Kapazität genau einmal; halbe Randzellen und Boden-/Innenrandwiderstände. |
| Konvektion | Vollständige TEB-Kette und versionierte DOE-2-Routine bei identischen Eingängen prüfen; Messhöhen, neutrale Widerstandsidentität, Stabilität, Nullwind und Temperaturvorzeichen. Windübertragung getrennt von Formelparität bewerten; unabhängig von der Wasserbilanz entwickeln. |
| Wasser/Verdunstung | Film-/Bodenspeicher, Infiltration, Abfluss/Drainage und Tau; Übergang nass/trocken ohne doppelte Verdunstung, Entsiegelung aktiviert deklarierte Speicher; keine mehrfachen Entnahmen in Kopplungsiterationen. |
| Dynamische Kopplung | Gemeinsame Zeitintervalle, Anfangszustände, Temperatur-Rückwirkung auf Langwelle/H/LE, Iterationsresiduen und geschlossene Energie-/Wasserfälle. |
| Komfort | Echte Indexrechner, unabhängige [UTCI-Testwerte](../docs/literatur/literatur.md#broede_utci_testdata), passende PET-Referenzparameter und Gültigkeitsgrenzen. Vorgegebener Referenzwind genügt; URock ist optional. |
| Szenarien und Gruppen | Änderungen, Ergebniszuordnung und getrennte Zustände; parallel zum Physikaufbau implementierbar. |
| Gebiet und Außenkontext | Dynamisches Gebiet festhalten und Geometriekontext vergrößern; Schatten/Sichtfaktoren/Tmrt vergleichen. Kontexttemperaturen und Randreservoir prüfen; Temperaturwechsel erhält Sichtfaktoren, ändert aber LW-Flüsse. |

### Frühe Leistungsprüfung

Ab ausführbarer Geometrie/Strahlung Benchmarks für **100 × 100 m** und
**300 × 200 m**, jeweils **1 m Auflösung**, automatisch ausführen.
Szenengeometrie, Kronen-/Flächendichte, Richtungsauflösung, Auswertegeometrie,
Hardware und Threadzahl festlegen. Geometrieaufbau, Sichtbeziehungen,
Strahlungsschritt und Spitzen-Arbeitsspeicher getrennt messen. Kalten Erstlauf,
Wiederholung, Materialwechsel und Geometrieeingriff vergleichen. Korrektheit
gegen Neuberechnung bleibt Bestandteil des Benchmarks.

Nach Einbau der Dynamik Zeitintegrationskosten und vollständige Standortläufe
ergänzen; die Unterrichtslaufzeit auf der definierten Helios-Szene prüfen.
Die Gebietsmaße und Laufzeitziele sind Vorgaben, keine gemessenen Ergebnisse.
Es gibt keine globale Benchmark-Freigabe als Voraussetzung unabhängiger Module.

### Empirische Modellvalidierung bei geeigneten Randbedingungen

| Fall | Sachgerechter Einsatz und Grenzen |
| --- | --- |
| Göteborg: Kronenhuset, Gustav Adolfs torg, GVC | Vollständige Tmrt-Prognose mit passendem Wetter, Geometrie, Vegetation und thermischen Oberflächenzuständen. Die [Mess-CSVs](../docs/literatur/pruefnotiz-goeteborg.md) sind verfügbar. Isolierte Strahlungstests mit vorgegebenen Temperaturen sind Komponentenprüfungen und ersetzen diesen Nachweis nicht. Zeitkorrektur und Aufbereitung nachvollziehen. |
| DWD/Lindenberg-Bodentemperatur | Gekoppelte Bodenphysik mit passender Oberflächenenergiebilanz, Bodenart, Feuchte, Anfangs-/Tiefenrandwerten und Antrieb; mehrere Tiefen, Tagesgang, Bias/RMSE. Kein allgemeiner Belag-/Fassadennachweis. |
| Cabauw | Bei passender Gras-/Boden-/Wasserrepräsentation geeignete Flüsse und Zustände prüfen. Andernfalls nur den ausdrücklich abgegrenzten Parameterisierungsfall auswerten. [Messaufbau](../docs/literatur/literatur.md#knmi_tr384) und Qualitätsflags beachten. |
| Urban-PLUMBER | [Fluss-Fußabdruck und Landbedeckung](../docs/literatur/literatur.md#lipson2022) müssen zur modellierten Bezugsfläche passen. Ohne diesen Bezug keine pauschale Schulhofvalidierung; nur begrenzte Parameterisierungsprüfungen. |
| Steinmühle gegen ENVI-met | Modellvergleich mit gleichen Eingaben und benannten Annahmen; kein Ersatz für unabhängige Messungen. |
| Helios gegen Landsat | Nur bedingter Vergleich größerer homogener Flächen bzw. großräumige Plausibilisierung. TIRS 8/9: etwa 100 m nativ, auf 30 m resampelt ([USGS](../docs/literatur/literatur.md#usgs_landsat_bands)); keine räumlich differenzierte Maßnahmenvalidierung eines 100 × 100-m-Schulhofs. Überflugzeit, Qualitätsmasken, Emissivität und Mischpixel beachten. Lokale Oberflächentemperaturmessungen sind hierfür die passende Referenz. |

Bias, Fehlerbetrag, zeitlicher Verlauf und Wetter-/Schattenklassen berichten.
Zielwerte der ROADMAP gelten für die vorher bezeichneten passenden Fälle.
Ein verfehlter empirischer Zielwert begrenzt die belastbaren Modellaussagen
und kann Verbesserungen begründen; unabhängige Entwicklungsarbeiten bleiben
möglich. Ein einzelner Korrelations- oder Bowen-Wert reicht nicht aus.

### Automatische Prüfprotokolle

Ein gemeinsamer Berichtslauf unter `validation/` soll Tests und Benchmarks
aufrufen und einmalig die Laufmetadaten erfassen. Er erzeugt unter
`ergebnisse/<lauf_id>/` einen maschinenlesbaren Bericht und daraus eine lesbare
Kurzfassung. Zu speichern sind Datum, Commit/Arbeitsbaum, Quell-/Datenprüfsummen,
Paket-/Referenzversionen, Szenario-/Parameterstand, Befehle, Kriterien,
beobachtete Werte, Abweichungen, Status und Ressourcenmessungen. Prüfresultate
werden ihren Komponenten und Rechnungen zugeordnet; kein manuell wiederholtes
Protokoll je Paket. Dieser Berichtslauf ist noch zu implementieren.

Die Berichte trennen:

- **Technische Fehler:** etwa falsche Zeit, Einheit oder Georeferenzierung;
  betroffene Rechnung nicht freigeben.
- **Numerische Ungenauigkeit:** Residuen/Konvergenz und Energie-/Wasserabschluss
  quantitativ bewerten; fehlerhafte Bilanzen verhindern die Freigabe der
  betroffenen Rechnung, tolerierte Restfehler werden ausgewiesen.
- **Empirische Modellabweichung:** Güte und Geltungsbereich der belastbaren
  Aussagen begrenzen; kein automatischer projektweiter Entwicklungsstopp.

Daten und Fremdmodelle werden bedarfsgerecht eingerichtet. Herkunft,
Nutzungsbedingungen, Messaufbau, Einheiten, Zeit-/Höhenbezug und tatsächlich
unabhängige Zielgrößen gehören zum jeweiligen Fall. Aus Messwerten übernommene
Eingaben dürfen nicht als unabhängige Prognose derselben Größe ausgegeben werden.
Legacy wird nur bei einer konkreten Übernahme als Referenz herangezogen und
bleibt unverändert.
