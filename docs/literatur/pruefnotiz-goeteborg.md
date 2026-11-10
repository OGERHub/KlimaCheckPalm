# Prüfnotiz: Göteborg-Messdaten für SOLWEIG

Geprüft am 10.11.2026. KlimaCheck-Ausgangsstand:
`6075e9350a8b8a60ccb1e27ca7fcd02861730ced`.
Die Prüfung erfolgte direkt über die GitHub-Dateiliste, CSV-Inhalte und den
Prüfcode. Es wurde kein Modelllauf durchgeführt und kein Messdatensatz in
dieses Repository übernommen.

**Befund:** Die Aussage „Göteborg-Messreihen nicht öffentlich gefunden“ ist
durch konkrete Fundstellen überholt. Im öffentlichen Repository
`UMEP-dev/solweig`, geprüfter Commit
`c31c5758236078b6b5f7bc9a931e2fce264bfc88`, liegen aufbereitete Messdateien
für alle drei vorgesehenen Standorte. Das ist durch geöffnete CSV-Dateien
belegt, nicht nur durch die Beschreibung eines Tutorials oder Demos.

| Standort | Geöffnete Messdatei, auf den geprüften Commit festgelegt |
| --- | --- |
| Kronenhuset | [tests/validation/kronenhuset/measurements_kr.csv](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/tests/validation/kronenhuset/measurements_kr.csv) |
| Gustav Adolfs torg | [tests/validation/gustav_adolfs/measurements_ga.csv](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/tests/validation/gustav_adolfs/measurements_ga.csv) |
| GVC | [tests/validation/gvc/measurements_gvc.csv](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/tests/validation/gvc/measurements_gvc.csv) |

Die CSV-Kopfzeilen enthalten Tmrt, Sstr und kurz- sowie langwellige Flüsse
aus sechs Richtungen. Kronenhuset und Gustav Adolfs führen zusätzlich Ta
und RH. Die Dateiliste enthält je Standort auch Geometrie, Landbedeckung,
Wetterdateien und einen Messpunkt als `poi.geojson`; die Rasterinhalte wurden
hier nicht einzeln geöffnet. Die Prüfskripte lesen die Mess-CSVs ausdrücklich
als Beobachtungen ein. Der
[Validierungsbericht des Projekts](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/VALIDATION.md)
ordnet Kronenhuset und Gustav Adolfs Lindberg et al. (2008), GVC Lindberg und
Grimmond (2011) zu. Diese Zuordnung stammt aus dem Projekt; eine Rückverfolgung
bis zu den ursprünglichen Instrumenten-Rohdateien wurde hier nicht durchgeführt.

**Was noch zu prüfen ist:**

- Herkunft und Aufbereitung der CSV-Werte, Messunsicherheit und anwendbare
  Nutzungsbedingungen der Mess- und Geodaten. Die geprüfte Repository-Lizenz
  ist GPL-3.0; eine gesonderte Datenlizenz wurde in dieser Prüfung nicht belegt.
- Der Zeitbezug: Das Projekt verschiebt in
  [met_clock.py](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/tests/validation/met_clock.py)
  die vorbereiteten Wetterzeitstempel um eine Stunde. Diese Behandlung muss
  anhand der Messmetadaten nachvollzogen werden, bevor KlimaCheck sie übernimmt.
- Trennung von Antrieb und Prüfgröße: Wenn dieselbe gemessene Strahlung den
  Antrieb liefert, ist deren Wiedergabe allein kein unabhängiger Modellnachweis.
- Die Eignung der geplanten Grenzwerte. Öffentliche Dateien belegen noch nicht,
  dass der neue Kern die geforderte Genauigkeit erreicht. Veröffentlichte
  SOLWEIG-Ergebnisse wurden hier nicht nachgerechnet.

**Folge für die Planung:** Göteborg als konkret verfügbaren Prüfkandidaten
weiterführen. Als nächste Aufgabe Datenherkunft, Zeitbezug und Vergleichsaufbau
prüfen; eine Autorenanfrage oder Ersatzsuche ist nicht schon wegen angeblich
fehlender öffentlicher Dateien erforderlich.

Quellen: `umep_solweig_validation` sowie `lindberg2008` und `lindberg2011` in
[literatur.bib](literatur.bib) und [Literaturübersicht](literatur.md).
