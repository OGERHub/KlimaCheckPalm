# ADR 0003 – LES-Tagesgang über Offline-Nesting mit vereinfachtem Antrieb

**Datum:** 2026-11-11 · **Status:** angenommen · **Ergänzt:** [ADR 0002](0002-palm-vorrang.md)

## Kontext

Ein Schulhof bei schwacher Anströmung soll über den Tag mit LES gerechnet
werden: Aufenthaltszeiten bis 18 Uhr, Maßnahmen wie Bäume und Sonnensegel,
plausible Absolutwerte. Das Gebiet ist 100 × 100 m groß.

- **Zyklische Ränder** rechnen auf dieser Größe einen „unendlichen Schulhof“
  ohne Zuluft.
- **Ein fester Einstrom** hat keinen Tagesgang.
- **Nudging und Large-Scale-Forcing** sind vorerst ausgeschlossen.

## Entscheidung

1. **Ränder:** Offline-Nesting über einen dynamischen Treiber mit
   synthetischem Turbulenzgenerator. Die Ränder sind dann an allen Seiten und
   oben Dirichlet-Ränder. Das gilt als Randbedingung, nicht als Forcing.
2. **Antrieb wie ENVI-met Simple Forcing:**
   - Tmin und Tmax sowie rH min und rH max mit Uhrzeit, linear dazwischen,
     einstellbar. Vorgabe ist ein heißer Tag: 21–35 °C, 43–75 %.
   - Wind 2 m/s in 10 m, wolkenlos.
   - Profile: Mischungsschicht über einem Standard-Morgenprofil, z_i nach der
     Parcel-Methode.
   - Werkzeug: PALM-meteo `synthetic`.
3. **Domain:**
   - Höhe ≥ 7,5 · h_max (LES-Richtlinie).
   - 1 m Gitter bis h_max + 5 m, darüber Streckung um 8 % bis 4 m.
   - h_max ist das Maximum aller Szenarien eines Standorts.
   - Homogene Puffer luv, lee und seitlich, schrittweise auf Stabilität über
     den Tag getestet, in der GUI ausgeblendet.
   - Stufe 1 (1/1/0,5 · h_max) bleibt, wenn sie stabil ist. Ein
     Vergleichslauf mit Stufe 2 ist Pflicht.
4. **Testreihenfolge:** zuerst die eingefrorene Legacy-Szene, danach echte
   Standortdaten.

## Folgen

- Zwei Fehler in PALM-meteo wurden lokal behoben. Patches liegen außerhalb
  des Repos, die Meldung an die Entwickler ist vorbereitet.
- Die konvektive Turbulenz ist am Einlass nicht entwickelt und wird durch den
  tiefen Oberrand gedämpft. Das ist in jedem Bericht als Grenze zu nennen.
- Die Laufzeit eines LES-Tages ist deutlich höher als im Oberflächenmodus und
  muss noch gemessen werden.

Begründung, Quellen und Codestellen: [Methode LES-Tagesgang](../palm/methode-les-tagesgang.md).
