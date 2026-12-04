# Referenzfälle für den PALM-Expertenmodus

Stand 04.12.2026. Dieser Plan ergänzt den [Expertenmodus](../web/de/anleitung.md#palm-parameter-für-forschungsläufe).
PALM, seine Testeingaben und die Referenzausgaben kommen aus dem festgelegten externen
Quellstand. KlimaCheck dokumentiert pro Referenzfall den PALM-Commit, die Herkunft und
Lizenz der Daten, die Prüfsummen, die Vergleichsgrößen und die Prüftoleranzen.

## Auswahl offizieller Fälle

| Fall | Fragestellung |
| --- | --- |
| `example_cbl` | Einfacher Einstieg in eine konvektive Grenzschicht mit nachvollziehbarer Geometrie, Erwärmung und Windprofilen. |
| `urban_environment` und bei Bedarf `urban_environment_restart` | Technische Prüfung der Stadtoberflächen und der in diesem Fall verwendeten Ausgaben. Die Restart-Variante prüft zusätzlich die Fortsetzung. |
| `rans_tkee` | Technische Referenz für PALMs TKE-ε-Weg. Der mitgelieferte Fall nutzt 10 m Gitterweite, eine 1D-Profilinitialisierung und einen festgelegten Anfangswert der Turbulenzenergie. |
| Ein geeigneter Fall aus der PALM-Evaluierung nach VDI 3783 Blatt 9 | Fachlicher Vergleich berechneter Windprofile mit unabhängigen Referenzdaten für Gebäudeumströmung. Die veröffentlichten PALM-Ergebnisse gehören zur Revision 4113. Für den heutigen Quellstand ist ein neuer Vergleich erforderlich. |

Die Namen der mitgelieferten Fälle sind im lokalen PALM-Quellstand
`d0c15822d0c60a665445286b3036ac04eef7a3d6` unter
`packages/palm/model/tests/cases` geprüft. Der historische Erfolg von
`urban_environment` steht im [Verlauf vom 11.11.2026](stand-und-naechste-schritte.md#erreicht).
Der Einstieg und die Testausführung stehen in der [PALM-Installationsdokumentation](../literatur/literatur.md#PALMDevelopers25_10GetStarted).
Die älteren Gebäudeumströmungen sind in der [PALM-Evaluierung](../literatur/literatur.md#PALMDevelopersEvaluationVDI) beschrieben.

## Reihenfolge der Integration

1. **Installation prüfen.** Ausgewählte Fälle zunächst mit `palmtest` gegen die
   mitgelieferten Referenzausgaben des festgelegten PALM-Quellstands ausführen. Das
   prüft die jeweilige PALM-Installation.
2. **Fallbau prüfen.** Einen KlimaCheck-Fall mit denselben fachlichen Eingaben
   aufbauen und die erzeugte Namelist, Treiber, Zeitachse und Ausgabegrößen
   gegen eine unabhängige Referenz prüfen. Ein direkter `palmtest`-Erfolg belegt
   diese Übersetzung durch KlimaCheck noch nicht.
3. **Im Web verfügbar machen.** Unter **Referenzfälle** die geprüften Konfigurationen
   mit Eingaben, Vergleichsgrößen und protokolliertem Ergebnis zeigen. Ein eigener
   Lauf aus einem Referenzfall erhält eine neue Fallkennung. Rechenstart, Rechte und
   Ressourcen bleiben Teil der vorhandenen Laufverwaltung.

## Eigener RANS-Rechenweg

PALM 25.10 bietet RANS mit `tke-l` und `tke-e` an. Beide unterscheiden sich
fachlich von den LES-Schließungen. Zu einer RANS-Konfiguration gehören
Turbulenzschließung, Initialisierung von Turbulenzgrößen, passende Randbedingungen,
Zeitschritt und Ausgabekriterien. Die Einstellungen des LES-Turbulenzgenerators
werden dafür gesondert behandelt. [PALM-Namelist-Referenz](../literatur/literatur.md#PALMDevelopers25_10Documentation)

Für den KlimaCheck-Durchstich wird zunächst das historische, lauffähige
`tke-l`-Fenster der synthetischen Hofszene herangezogen. Der dokumentierte
1-m-Vergleich vom 11.11.2026 zeigte einen stark diffusionsbegrenzten Zeitschritt.
Das damalige `tke-e`-Fenster erreichte die geplante Modellzeit nicht.
[Historischer Laufvergleich](stand-und-naechste-schritte.md#erste-serie-ausgewertet-11112026-0120)

Die Abnahme prüft erreichte Modellzeit, Stabilität der Zeitschritte und
Windprofile an festen Vergleichspunkten. Ein PALM-Start oder ein erzeugter
Ausgabeordner belegt keinen vollständigen Lauf. Für einen thermischen Tagesgang
müssen zusätzlich die Randfelder, die zeitliche Zuordnung von Strahlung und
Vorlauf sowie vergleichbare Ausgaben geprüft werden.
