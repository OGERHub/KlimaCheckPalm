# ADR 0002 – PALM-basierte Physik hat Vorrang

**Datum:** 2026-11-10 · **Status:** angenommen · **Ändert:** [ADR 0001](0001-neustart-und-einfrieren-v08.md), Punkte 2, 3 und 5

## Kontext

ADR 0001 sah vor, den standortfähigen Kern neu zu bauen und die Verfahren aus
v0.6b–v0.8 neu zu schreiben. Die Code-Prüfungen vom 10.11.2026
([Prüfnotiz offene Verfahren](../literatur/pruefnotiz-offene-verfahren.md),
[Codefundstellen](../literatur/codefundstellen.md)) zeigen, dass PALM
(USM/BSM, RTM, LSM, PCM, BIO) die benötigte Oberflächen-, Strahlungs- und
Komfortphysik für gebäudeauflösende Gitter offen implementiert. Ob diese
Module ohne vollständige atmosphärische Simulation betrieben werden können,
ist nicht belegt.

## Entscheidung

1. PALM-basierte Physik hat Vorrang. Vor einer eigenen Implementierung eines
   Fachbausteins steht eine dokumentierte Wiederverwendungsentscheidung
   (P0.4 der [Umsetzungsfolge](../../legacy/planung-eigener-kern/palm-prioritaet/umsetzungsfolge.md)): direkt nutzbar, mit
   Adapter, mit begrenztem Refactoring, nicht sinnvoll entkoppelbar oder unklar.
2. Eigene Implementierungen sind nur bei begründetem Bedarf zulässig. Das ersetzt
   ADR 0001 Punkt 2 („wird neu gebaut“) und Punkt 3 („werden neu geschrieben“).
   Verfahren aus v0.6b–v0.8 und die Entscheidungen im
   [Zustandsvertrag](../../spec/physikalischer-zustandsvertrag.md) bleiben
   Kandidaten dieser Prüfung.
3. Präzisierung zu ADR 0001 Punkt 5: KlimaCheck schreibt keinen eigenen
   Strömungslöser. Vollständiges PALM-RANS/-LES wird als Referenz und mögliche
   Rechenoption gemessen; ein reduzierter Kern darf ohne aktiven geprüften
   Strömungszweig keine lokalen Ta- oder Windänderungen ausgeben.
4. Unverändert gelten ADR 0001 Punkt 1 (v0.8 eingefroren) und Punkt 4
   (Trennung von Strang A und B über `spec/`).

## Folgen

- Die Planung vor dieser Entscheidung liegt unverändert in
  [legacy/planung-eigener-kern/vor-palm-prioritaet/](../../legacy/planung-eigener-kern/vor-palm-prioritaet/README.md).
- P0 (PALM-Bestandsaufnahme und Entkopplungsprüfung am Quellcode) ist die erste
  Physikaufgabe; Datenvertrag, Standortweg und Oberfläche laufen parallel.
- PALM ist GPLv3. Für jede Übernahme sind Commit, Fundstelle und die Grenze
  zwischen Adapter und abgeleitetem Programm zu dokumentieren.
