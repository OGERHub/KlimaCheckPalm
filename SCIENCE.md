# SCIENCE – physikalische Grundlagen und zulässige Näherungen

[English](SCIENCE.en.md)

Normative Kurzfassung: was gerechnet wird, welche Näherungen gelten und wo sie begründet sind.
Ausführlich und mit Quellen: [Methode LES-Tagesgang](docs/palm/methode-les-tagesgang.md),
[Antrieb: Wege, Bedarf, Adapter](docs/palm/antrieb-wege.md), [Begrünung](docs/palm/begruenung.md),
[Auswertung](docs/auswertung-konzept.md). Entscheidungen: [DECISIONS.md](DECISIONS.md).

## Grundsätze

- **PALM löst Strömung, Energiebilanz und Strahlung.** KlimaCheck ergänzt eigene
  Berechnungen für Wetterantrieb, Initialisierung, Vegetationsabbildung und
  Auswertung. Dazu zählen Temperatur und Feuchte mit konsistentem Druckbezug,
  Bodenjahreswelle, HOSTRADA-Strahlung, Kronenabbildung, UTCI und Sonnenstunden.
  [Eigene Verfahren und Belege](docs/palm/eigene-physik.md) · [Meteodatenschnittstelle](docs/meteo-schnittstelle.md).
- **KlimaCheck korrigiert PALM je LES an fünf Stellen.** Drei betreffen
  Randwerte, eine die Vektorisierung und eine den Filter des synthetischen
  Turbulenzgenerators. Beschreibung, PALM-Fundstellen und Prüfnachweise stehen
  beim [GPL-Patch](docs/palm/palm-source-corrections.md).
- **Wetterantrieb, Initialisierung und Auswertegeometrie bleiben getrennt.**
- **Vergleiche brauchen übereinstimmende Gitter und passende Ausgabezeiten.**
  Der gemeinsame h_max ist die Ausgangsgröße für die Domainhöhe. Die
  Auswertung prüft den tatsächlichen Rasterbezug und paart lokale Ausgabezeiten.
  Für die Interpretation als Maßnahmenwirkung müssen auch Antrieb und
  Rechenprofil passen. [Vergleichsbericht](docs/auswertung-konzept.md#2-lauf--und-vergleichsbericht).
- **Physik nur so komplex, wie die Fragestellung es verlangt;** jede Näherung ist benannt, jede Modellanpassung je
  Fall sichtbar (`palm_anpassungen` in Fallangaben, Log, Bericht, Oberfläche).

## Zwei Rechenarten

| | LES-Tagesgang (Hauptweg) | Oberflächenmodus (schnell) |
| --- | --- | --- |
| Was | gebäudeauflösende LES mit Offline-Nesting (Dirichlet an Seiten und oben, synthetische Turbulenz am Einlass), Mischungsschicht-Antrieb nach ENVI-met „Simple Forcing“ ([ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md)) | PALM-Vorlauf: Oberflächen und Strahlung prognostisch, Luft und Wind vorgegeben, keine Strömung |
| Aussage | Modellwerte im Rahmen der Methode; örtliche Messgüte gesondert nachzuweisen | bedingte Modellwerte für Oberflächen, T_mrt und daraus berechneten UTCI bei vorgegebener Luft und vorgegebenem Wind; räumliche Unterschiede fast nur aus T_mrt und Oberflächentemperatur |
| 2-m-Diagnosen (`ta_2m`, `theta_2m`, `qv_2m`, `wspeed_10m`) | gültig | nur Anfangsprofil, in der Oberfläche ausgeblendet |
| Strahlung aus Messung | wirkt | wirkt nicht: PALM rechnet im Vorlauf bei `external` wolkenlos (hingenommen, DECISIONS 13.11.2026) |

RANS ist ein eigener verfügbarer Rechenmodus. Die Tabelle stellt LES und
Oberflächenmodus gegenüber. Rechenmodus, Einstellungen und Grenzen eines
konkreten Laufs stehen im [Fallrezept](spec/fallrezept.md) und im Laufbericht.

Ein absoluter numerischer Modellwert ist keine nachgewiesene Vorhersage einer
konkreten Messsituation. Im Oberflächenmodus müssen Wettervorgaben, wolkenlose
Strahlung und festgehaltene Bodenfeuchte bei der Interpretation genannt werden.
Auch Differenzen zwischen Varianten sind nicht allein durch ihre Bildung
empirisch abgesichert. Die Klarstellung ändert keine Rechnung oder Modellannahme.

## Zulässige Näherungen

| Näherung | Wirkung | Beleg |
| --- | --- | --- |
| Antrieb als Tagesgang aus Min/Max (T, rH), Wind konstant in 10 m, wolkenlos | idealer Strahlungstag ohne Advektion | [Methode 4](docs/palm/methode-les-tagesgang.md#4-antrieb) |
| Gemessener Antrieb von einer Station (Steinmühle, DWD 01639) auch für Liebig (3,4–3,9 km entfernt) | Näherung, im Antriebsrezept vermerkt | [Methode 4.5](docs/palm/methode-les-tagesgang.md#45-gemessener-antrieb-messreihe) |
| Bodenfeuchte 0,25 m³/m³ als Startwert in allen 8 LSM-Schichten (2,93 m), im Vorlauf fest, danach prognostisch; Standardprofil statt ENVI-met-Schichten | Vergleichbarkeit vor Standortgenauigkeit; gemessene Bodenfeuchte geht nicht ein | [Antrieb, Abschnitt 2.4](docs/palm/antrieb-wege.md) |
| Rauigkeit natürlicher Flächen auf 0,5 · z_mo begrenzt (PALM `allow_roughness_limitation`) | hohe Vegetation gehört in die Kronen (LAD), nicht in z0 | [Methode 9, LSM0048](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| Gründach auf sehr leitfähigem Dach (z. B. Stahl): Unterbau aus dem häufigsten gedämmten Dachsatz | vermeidet die instabile Kopplung Grün–Dach in PALM (SIGFPE) | [Methode 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| Hecken mit eigenem LAD in ganzen Schichten (Schichtmitte bis zur Höhe, mindestens eine), LAD · eingegebene / gerechnete Höhe | Blattflächenindex bleibt, Höhe rastet ein (creu 28.12.2026) | DECISIONS 28.12.2026 (B7) |
| Startfeuchte über der Sättigung: gerechnet mit der Sättigung des Bodentyps, wie PALM | Eingabe bleibt erlaubt, Hinweis im Fall | DECISIONS 28.12.2026 (B10), `land_surface_model_mod.f90` 3620 |
| Verschiedene Gründacharten oder Fassadengrün: PALM nimmt die Bodenwerte der Begrünung von der ersten Gebäudefläche je Prozess; nur extensive Dächer ohne Fassadengrün: extensiv für alle Gebäudezellen | Grenze von PALM, Hinweis in Bau und Laufbericht | DECISIONS 28.12.2026 (B3), `urban_surface_mod.f90` 2104–2173 |
| Fassadengrün rechnet mit Blattflächenindex 4 statt 1,5: PALM setzt für Wände ohne extensives Gründach den Zweig „intensives Gründach“ (LAI 4, Bodentyp 6) | bekannte Grenze von PALM, nicht geändert; Wirkung des Fassadengrüns eher überschätzt | creu 28.12.2026 (B8), `urban_surface_mod.f90` 2104–2119 |
| Stamm: palm_csd setzt die Stammflächendichte BAD = π r² unabhängig von Zellgröße und angeströmter Fläche; Beispiel 0,6 m Stamm bei 1 m Zelle: 0,28 statt 0,60 m²/m³ | bekannte Näherung, nicht geändert | creu 28.12.2026 (B9), `palm_csd/vegetation.py` 1024 |
| Puffer aus homogenem Rasen um den Hof, in der Oberfläche ausgeblendet | Gebäude nicht am Rand, Vorlauf für die Turbulenz | [Methode 6.3](docs/palm/methode-les-tagesgang.md#63-puffer) |
| UTCI rechnet KlimaCheck (`klimacheck_core.komfort`) aus PALM-Feldern in beiden Modi, in der Höhe der zur gewählten Zeit verwendeten Quelle (B18, creu 29.12.2026): geländefolgende Maske (Ebene − ½) · dz über Grund, sonst 2-m- und 10-m-Diagnosen, sonst die xy-Ebene nächst 1,5 m; 1,5 m nur bei 1 m Schichtdicke; PALM-BIO-Werte nur zum Vergleich; gefühlte Temperatur als PT, nicht PET | eine Formel für beide Rechenarten | `web/klimacheck_web/ergebnisse.py`, [Auswertung](docs/auswertung-konzept.md) |
| Koordinaten ENVI-met: EPSG:32632 als 25832 mit unveränderten Zahlen; Meridiankonvergenz hingenommen | kleine Lage- und Drehungsfehler; Lage Liebig manuell bestätigt, Stonemill aus offenen Daten (21.11.2026) | Git-Geschichte (früheres Adapter-Dokument), Aufgaben (internes Archiv) |
| Eigenes Bodenprofil aus einem einzelnen Bodenstoff (ohne eigene Schichten, mit vollständiger Hydraulik): gleichförmige Säule über alle 8 PALM-Bodenschichten; soil_type bleibt Pflicht (PALM DRV0023), seine hydraulischen Werte werden von den Schichtwerten überschrieben | Annahme, wie bisher bei den PALM-Bodenarten; keine Tiefenstruktur des Stoffs; vom Projektleiter freigegeben (13.12.2026) | DECISIONS 13.12.2026, `core/klimacheck_core/materialprofile.py` (`paketdefinition`) |
| Basismodelle Liebig und Steinmühle (ENVI-met) ohne Nachkartierung | bewusste Herkunftslücke | DECISIONS 13.11.2026 |

## Nicht zulässig

- Bedingte Modellwerte ohne Gütenachweis als validierte reale Hitzebelastung auszugeben
  oder im Oberflächenmodus eine lokal prognostizierte 2-m-Lufttemperatur zu behaupten.
- Differenzen zwischen Fällen mit verschiedenem Gitter, Antrieb oder Rechenprofil als Maßnahmenwirkung zu deuten
  (die Oberfläche warnt bei „Simulationen vergleichen“).
- Einen bestandenen Paritäts- oder Energietest als Validierung zu bezeichnen.
- Modellanpassungen still vorzunehmen: Jede steht in den Fallangaben und im Bericht.
