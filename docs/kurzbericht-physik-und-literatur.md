# Kurzbericht – PALM-priorisierte Neuplanung der KlimaCheck-Physik

> **Verlauf vom 10.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](arbeitsstand.md); was implementiert ist: [Softwarestand](softwarestand.md).

Stand 10.11.2026. Dokumentänderung und Entscheidungsgrundlage, **keine** durchgeführte Code-Entkopplung, Kompilierung, Simulation oder Validierung. Ausgangspunkt sind die vier gelieferten Plandokumente; die Originalbytes wurden unverändert nach [legacy_planung/](legacy_planung/) gesichert (byteweise gegen Commit `6e902fe` verglichen).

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
| `legacy_planung/*.md` | originale vier Dateien, ausdrücklich historische Planung, keine aktuellen Implementierungsaufträge |

## Literatur- und Implementierungsstand

Die bisher recherchierten PALM-, TEB-, SOLWEIG-, SpatialTC-, DWD-, Göteborg- und Urban-PLUMBER-Quellen bleiben als Recherchebasis erhalten und stehen in [literatur.bib/literatur.md](literatur/literatur.md); ihre Prüfstände dokumentieren die [Codefundstellen](literatur/codefundstellen.md) und die Prüfnotizen. Belege: [Maronga et al. 2020 (PALM 6.0)](literatur/literatur.md#maronga2020); [Resler et al. 2017 (USM)](literatur/literatur.md#resler2017); [Krč et al. 2021 (RTM/PCM)](literatur/literatur.md#kurc2021); [Gehrke et al. 2021 (LSM)](literatur/literatur.md#gehrke2021); [Fröhlich & Matzarakis 2020 (BIO)](literatur/literatur.md#froehlich2020palm); [Karttunen et al. 2025 (SLUrb, nicht gebäudeauflösend)](literatur/literatur.md#karttunen2025slurb); [Krč et al. 2026 (PALM-meteo; „offline“ bezeichnet dort Antriebsdateien für das vollständige Modell)](literatur/literatur.md#krc2026meteo); [PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101). Online-Dokumentation und Konferenzabstract: [PALM-Dokumentation](literatur/literatur.md#palm_docs); [technische Dokumentation](literatur/literatur.md#palm_trac_tec); [SLUrb-Dokumentation](literatur/literatur.md#palm_slurb_docs); [PMC26-Abstracts zur PCM/LSM-Kopplung](literatur/literatur.md#pmc26_abstracts) (Inhalte dieser vier Seiten **ZU PRÜFEN**). Die Literatur nennt verfügbare Module, unterstützt aber **keine Behauptung einer bereits nutzbaren entkoppelten Modulkette**.

**Erledigt (Codelektüre, kein Lauf):** PALM-Commit `d0c15822` (25.10.1) festgelegt; Codeabhängigkeiten im [Audit](palm/audit.md) erfasst.

**Noch ausstehend und explizit nicht behauptet:** PALM-RANS-Minimallauf eingerichtet; Entkopplungs-Harness lauffähig; Benchmarks gemessen; Szenariodifferenzen oder empirische Modellgüte belegt. Sie sind verbindliche nächste technische Arbeitsergebnisse, nicht erledigte Arbeit.
