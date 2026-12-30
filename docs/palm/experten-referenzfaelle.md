# Referenzfälle für den PALM-Expertenmodus

[English](experten-referenzfaelle.en.md)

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

## Experimenteller RANS-Rechenweg

PALM 25.10 bietet RANS mit `tke-l` und `tke-e` an. Beide unterscheiden sich
fachlich von den LES-Schließungen. Zu einer RANS-Konfiguration gehören
Turbulenzschließung, Initialisierung von Turbulenzgrößen, passende Randbedingungen,
Zeitschritt und Ausgabekriterien. Die Einstellungen des LES-Turbulenzgenerators
werden dafür gesondert behandelt. [PALM-Namelist-Referenz](../literatur/literatur.md#PALMDevelopers25_10Documentation)

Der Hofversuch vom 11.11.2026 verwendete PALM 25.10.1, ein 1-m-Gitter,
`set_constant_profiles` und keine expliziten `e_init`- oder `e_min`-Werte.
Der `tke-e`-Lauf brach mit PALM-Code `PAC0318` nach 0,56 s Modellzeit ab.
Das Laufprotokoll nennt ein Diffusionslimit von 0,000216 s und ein
Advektionslimit von 0,136 s. Die Warnung `PAC0191` beim parallelen Zugriff auf
`DATA_TOPO_SURF` trat in beiden vollständigen Vergleichsläufen ebenfalls auf.
`tke-l` erreichte im damaligen Lauf 15 Minuten bei einem Zeitschritt um 0,03 s.
[Historischer Laufvergleich](stand-und-naechste-schritte.md#erste-serie-ausgewertet-11112026-0120)

Der offizielle `rans_tkee`-Fall verwendet 10 m Auflösung, 1D-Profile mit
prognostischer Dissipation, `e_init=0.1`, `e_min=0.001` und eine andere
Rand- und Oberflächenkonfiguration. Ein feines Gitter verschärft bei gleicher
Diffusivität das Diffusionslimit. PALM dokumentiert außerdem, dass `e_init`
sehr kleine anfängliche Zeitschritte bei `tke-e` vermeiden kann. Der Vergleich
stützt die Erklärung über Gitter und Turbulenzinitialisierung. Welcher Faktor
im Hofversuch dominiert, bleibt ohne kontrollierte Vergleichsläufe offen.
[PALM-Namelist-Referenz](../literatur/literatur.md#PALMDevelopers25_10Documentation)

KlimaCheck bietet im Forschungsablauf **RANS (TKE-l, experimentell)**.
Der Fallbau übernimmt den Standort und schreibt die Anfangsprofile sowie
die Einstellung für PALM-Strahlung bei wolkenlosem Himmel in die Namelist.
Die Seitenränder bleiben nach PALM-Vorgabe periodisch. Das logarithmische
Anfangsprofil verwendet die Bezugshöhe des Antriebs. Bei einer Messreihe
beruht es auf dem Mittel der Windgeschwindigkeit über den ganzen Ortstag.
Der auf 10 m bezogene Wind bestimmt die geostrophischen Komponenten. Das
Druckmittel der Messreihe umfasst den Vorlauf und das gewählte Zeitfenster.
Dieses Fenster legt auch den Rechenbeginn fest. PALM entwickelt die Strömung
aus den Anfangsprofilen ohne stündlichen dynamischen Treiber. Die Vorgabe
sind 24 Stunden Oberflächenvorlauf und anschließend 15 Minuten Strömung.
Die eingestellte Laufdauer steht im Fallrezept und im Bauprotokoll.
[Fallrezept](../../spec/fallrezept.md)

KlimaCheck stellt die Laufkontrolle auf jeden Integrationsschritt. Windkarten
und momentane Windprofile erhalten standardmäßig ein Ausgabeintervall von
fünf Minuten. Beim Abschluss prüft KlimaCheck die erreichte Modellzeit im
Laufprotokoll und sucht Windkarten und Windprofile mit aktuellen
Dateizeitstempeln, den erforderlichen Variablen und mindestens einem
Zeiteintrag. Zeit und Werte der NetCDF-Daten selbst bleiben dabei ungeprüft.

Die Karten verwenden die berechneten Windkomponenten. Die mittlere
Strahlungstemperatur ist über die Ausgabe des Strahlungsmodells verfügbar.
Die RANS-Standardausgabe enthält keine BIO-Strahlungstemperatur für UTCI.
Die UTCI-Berechnung des Oberflächenmodus mit vorgegebenem Wind ist bei RANS
deaktiviert. Ein vollständiger RANS-Referenzlauf über diesen KlimaCheck-
Rechenweg und der Vergleich seiner Windprofile und Zeitschritte stehen aus.
