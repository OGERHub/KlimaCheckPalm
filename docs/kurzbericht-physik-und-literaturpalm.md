# Kurzbericht – PALM-priorisierte Neuplanung der KlimaCheck-Physik

Stand 10.11.2026. Dokumentänderung und Entscheidungsgrundlage, **keine** durchgeführte Code-Entkopplung, Kompilierung, Simulation oder Validierung. Ausgangspunkt sind die vier gelieferten Plandokumente; die Originalbytes wurden unverändert nach `legacy-planung/` gesichert.

## Ergebnis der Neuplanung

1. **Physikpriorität korrigiert:** Explizite Gebäude/Boden/Kronen und 3D-Strahlung haben ihre primäre Referenz in PALM-USM/BSM + RTM + LSM, optional PCM und BIO, nicht in PALM-SLUrb. RANS/LES bleibt ein atmosphärischer Rechenzweig, keine eigenständige Offline-Physikbibliothek.
2. **Entkopplung ist Pflichtprüfung:** Ein fester PALM-Commit, ein vollständiger minimaler Referenzlauf, Quellcode-Datenflussanalyse und ein real lauffähiger reduzierter/Offline-Prototyp oder quellengenau dokumentierte Blocker stehen vor dem Neubau fachgleicher Physikroutinen. Für jede Funktion gilt Übernahme/Adapter/Refactoring/Ersatz separat. Ein generischer Satz 'PALM ist zu komplex' erfüllt den Nachweis nicht.
3. **Wesentliche physikalische Risikoachsen:** RTM-Setup und Sichtgeometrie; atmosphärische Turbulenz- und Windabhängigkeiten des Energieaustauschs; prognostische Materialtemperaturen und LW-Rückkopplung; Pflanzen-/Bodenwasser- und Blattkopplung; BIO-Eingangshöhen. Das 2026 publizierte PCM–LSM-Kopplungsvorhaben zeigt, dass die jeweilige PALM-Version und tatsächliche Implementierung entscheidend sind.
4. **Altplanung ohne Verlust bewahrt:** Standortpaket, QGIS-Import, Meteovertrag, Initialisierung, Empfänger, Szenarioversionen, Gruppenisolation, CLI/API/Web, Provenienz, automatische Tests/Benchmarks, Validierungsfälle und differenzierte Fehlerpolitik bleiben. SOLWEIG + URock + SpatialTC bleibt externes Referenzwerkzeug. v0.8 ist weiterhin eingefroren.
5. **Performance wird gemessen:** Normalfall 100 × 100 m, größerer Fall 300 × 200 m, beide 1 m; Tagesgang, Erstlauf, Wiederholung, Material- und Baumänderung. Initialisierung/RTM-Sichtfaktoren, Spin-up, Integration, RAM und Folgelatenz getrennt. Das Vorschlagsziel ≤ 10 Minuten pro Tageslauf ist keine Messung.

## Entscheidungsbaum

- **A Voll-PALM ausreichend schnell, passend und technisch betreibbar:** direkt als Simulationsbackend nutzbar; Kosten, Bedienung und Szenariowechsel trotzdem separat bewerten.
- **B Entkopplung nachgewiesen:** bevorzugt PALM-Routinen mit dokumentierten vorgegebenen meteorologischen Zuständen in einen reduzierten Kern überführen; divergierende Physik und Grenzen ausdrücklich testen.
- **C Nur Teilentkopplung tragfähig:** selektive Module/Algorithmen samt validierten Ergänzungen; jede Eigenimplementierung begründet und versioniert.
- **D Kein tragfähiger PALM-Übernahmepfad:** erst nach belegtem technischen, zeitlichen und fachlichen Vergleich ist ein schmaler Eigenkern überhaupt zur Entscheidung zu stellen.

Die Entwicklung nichtphysikalischer Funktionen wartet nicht auf diesen Entscheidungsbaum; ein vollständiger Ist-/Plan-Anspruch auf dynamische Physik dagegen schon.

## Neue Dokumentzuordnung

| Datei | Führende Aufgabe |
| --- | --- |
| `modell-und-implementierungsziel.md` | Ziele, physikalische Primärarchitektur, Pflicht-Entkopplung, Datenverträge und Entscheidungslogik |
| `umsetzungsfolge.md` | konkrete Prüf- und Implementierungsaufträge, Nachweise, parallele Tätigkeiten und Freigabegrenzen |
| `ausbauliste-physik.md` | Zuordnung der bisherigen 54 Baustein-IDs und Q1–Q5 zur PALM-basierten Übernahmeprüfung |
| `legacy-planung/*.md` | originale vier Dateien, ausdrücklich historische Planung, keine aktuellen Implementierungsaufträge |

## Literatur- und Implementierungsstand

Die bisher recherchierten PALM-, TEB-, SOLWEIG-, SpatialTC-, DWD-, Göteborg- und Urban-PLUMBER-Quellen bleiben als Recherchebasis erhalten; ihre Einzelfundstellen in den nicht gelieferten Repo-Dateien wurden hier **nicht** erneut verifiziert. Aktuell herangezogene PALM-Belege: https://docs.palm-model.com/ ; https://palm.muk.uni-hannover.de/trac/wiki/doc/tec ; https://gmd.copernicus.org/articles/19/4071/2026/ ; https://docs.palm-model.com/latest/Reference/LES_Model/Modules/Surface/SLUrb/ ; https://palm.muk.uni-hannover.de/trac/raw-attachment/wiki/conference/PMC26_boa_v01.pdf . Die Literatur nennt verfügbare Module, unterstützt aber **keine Behauptung einer bereits nutzbaren entkoppelten Modulkette**.

**Noch ausstehend und explizit nicht behauptet:** PALM-Version/Commit festgelegt; Codeabhängigkeiten geprüft; PALM-RANS-Minimallauf eingerichtet; Entkopplungs-Harness lauffähig; Benchmarks gemessen; Szenariodifferenzen oder empirische Modellgüte belegt. Sie sind verbindliche nächste technische Arbeitsergebnisse, nicht erledigte Arbeit.
