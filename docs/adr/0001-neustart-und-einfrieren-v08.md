# ADR 0001 – Neustart des Kerns, v0.8 wird eingefroren

**Datum:** 2026-11-10 · **Status:** angenommen; Punkte 2, 3 und 5 geändert durch [ADR 0002](0002-palm-vorrang.md)

## Kontext

KlimaCheck v0.8 besteht aus dem nach NetLogo 1.6 portierten Patchkern (`core.py`,
seit v0.2.2 per SHA-256 und Paritätstest eingefroren) und experimentellen
Ergänzungen: 3D-Strahlung mit Radiosity, LAD-Kronen, reduzierte Bauteilthermik,
Tmrt, PET und UTCI.

Die Ausbauliste Physik vom 2026-11-10 zeigt, dass fast jeder Schritt zu einem
standortfähigen Modell den Patchkern berühren müsste: synthetischer Tag statt
Sonnenbahn und Wetter, Bodenbilanz mit Ratenbegrenzern, Luft als Patch-Relaxation,
räumliche Parameter in Patcheinheiten. Zudem rechnen alte und neue Strahlung
nebeneinander (Befund Q1), und die Bestandsvegetation fehlt in der 3D-Rechnung (Q2).

## Entscheidung

1. v0.8 wird unverändert unter `legacy/klimacheck-v0.8` eingefroren (Kern-SHA-256
   `fa8ec01113de2f051009c7f4bc6269487e365f3cb14da338f8b1f319c26d515a`).
   Der NetLogo-Paritätstest bleibt dort als Regressionstest erhalten.
2. Der standortfähige Kern wird neu gebaut, mit derselben Prozesskette
   (Antrieb → Strahlung → Oberfläche → Luft → Mensch) und den Ersatzbausteinen
   der Ausbauliste.
3. Übernommen werden Verfahren, nicht Code-Stände: Die 3D-Strahlung, die Radiosity
   und die Tmrt-Rechnung von v0.6b–v0.8 sind die Vorlage für den neuen Kern; sie
   werden neu geschrieben, damit sie auf variablen Rastern und parallel laufen.
4. Strang A (Physik) und Strang B (Standortdaten) bleiben getrennt; die einzige
   Schnittstelle ist das Standortpaket (`spec/`).
5. Kein Strömungslöser. Physik nur so komplex, wie die Prüfkriterien es verlangen.

## Folgen

- Der historische Hitzelastindex und die alte Tmrt-Näherung gibt es nur noch im
  Legacy-Modus.
- Bis zur ersten Abnahme des neuen Kerns läuft der Unterricht mit v0.8 und den
  dort dokumentierten Grenzen.
- Neue Physik wird erst mit einer Prüfung gegen etwas aufgenommen, das nicht aus
  dem eigenen Code stammt (analytische Lösung oder Messung).
