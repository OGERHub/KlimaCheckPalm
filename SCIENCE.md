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
- **Neue LES-Fälle erhalten sechs Korrekturen an PALM.** Sie betreffen
  drei Randwertbehandlungen, die Vektorisierung, den Filter des synthetischen
  Turbulenzgenerators und die Feuchtdiagnose in 2 m. Beschreibung, PALM-Fundstellen und Prüfnachweise stehen
  beim [GPL-Patch](docs/palm/palm-source-corrections.md).
- **Wetterantrieb, Initialisierung und Auswertegeometrie bleiben getrennt.**
- **Vergleiche brauchen übereinstimmende Gitter und passende Ausgabezeiten.**
  Der gemeinsame h_max ist die Ausgangsgröße für die Domainhöhe. Die
  Auswertung prüft den tatsächlichen Rasterbezug und paart lokale Ausgabezeiten.
  Für die Interpretation als Maßnahmenwirkung müssen auch Antrieb und
  Rechenprofil passen. [Vergleichsbericht](docs/auswertung-konzept.md#2-lauf--und-vergleichsbericht).
- **Physik nur so komplex, wie die Fragestellung es verlangt;** jede Näherung ist benannt, jede Modellanpassung je
  Fall sichtbar (`palm_anpassungen` in Fallangaben, Log, Bericht, Oberfläche).

<a id="zwei-rechenarten"></a>

## Rechenarten

| | LES-Tagesgang (Hauptweg) | Oberflächenmodus (schnell) |
| --- | --- | --- |
| Was | gebäudeauflösende LES mit Offline-Nesting (Dirichlet an Seiten und oben, synthetische Turbulenz am Einlass), Mischungsschicht-Antrieb aus dem Temperatur- und Feuchtetagesgang ([ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md)) | PALM-Vorlauf: Oberflächen und Strahlung prognostisch, Luft und Wind vorgegeben, keine Strömung |
| Aussage | Modellwerte im Rahmen der Methode; örtliche Messgüte gesondert nachzuweisen | bedingte Modellwerte für Oberflächen, T_mrt und daraus berechneten UTCI bei vorgegebener Luft und vorgegebenem Wind; räumliche Unterschiede fast nur aus T_mrt und Oberflächentemperatur |
| Bodennahe Diagnosen (`ta_2m`, `theta_2m`, `qv_2m`, `wspeed_10m`) | PALM-Diagnosen, soweit ausgegeben. Für den Interpolationszweig von `qv_2m` gilt die [Einschränkung bei Schichtabständen ungleich 1 m](docs/palm/eigene-physik.md#6-auswertung). | nur Anfangsprofil, in der Oberfläche ausgeblendet |
| Strahlung aus Messung | wirkt | wirkt nicht: PALM rechnet im Vorlauf bei `external` wolkenlos (hingenommen, DECISIONS 13.11.2026) |

Der experimentelle **RANS-Modus** verwendet `TKE-l`, periodische Seitenränder
und ein logarithmisches Windprofil zur Initialisierung. Nach dem Oberflächenvorlauf
folgt standardmäßig ein 15-minütiges Strömungsfenster. Der Fallbau schreibt
die Profile in die PALM-Namelist. [RANS-Rechenweg](docs/palm/experten-referenzfaelle.md#experimenteller-rans-rechenweg)
· [Fallrezept](spec/fallrezept.md).

Ein absoluter numerischer Modellwert ist keine nachgewiesene Vorhersage einer
konkreten Messsituation. Im Oberflächenmodus müssen Wettervorgaben, wolkenlose
Strahlung und festgehaltene Bodenfeuchte bei der Interpretation genannt werden.
Auch Differenzen zwischen Varianten sind nicht allein durch ihre Bildung
empirisch abgesichert. Die Klarstellung ändert keine Rechnung oder Modellannahme.

## Zulässige Näherungen

| Näherung | Wirkung | Beleg |
| --- | --- | --- |
| Undurchlässiges Schattendach als frei liegender PALM-Baukörper (Typ 7); Unterkante nach oben auf das vertikale Raster, numerischer Körper eine Rasterlage dick | Luft und Boden darunter bleiben; die Rasterdicke ist keine reale Materialdicke und belegt keine thermische Eignung für ein dünnes Tuch. | DECISIONS 31.12.2026, [Schattendach](docs/palm/schattendach.md) |
| Antrieb als Tagesgang aus Min/Max (T, rH), Wind konstant in 10 m, wolkenlos | idealer Strahlungstag ohne Advektion | [Methode 4](docs/palm/methode-les-tagesgang.md#4-antrieb) |
| Messantrieb für Liebig aus der Schulstation Steinmühle, ergänzt um DWD-Strahlung und -Druck. DWD 01639 ist die getrennte Strahlungsquelle, nicht die Schulstation. | Räumliche Übertragung und Quellenkombination als Näherung, im Antriebsrezept vermerkt. | [Methode 4.5](docs/palm/methode-les-tagesgang.md#45-gemessener-antrieb-messreihe), [eigene Messung](docs/palm/antrieb-wege.md#43-eigene-messung) |
| Die Bodenfeuchte startet standardmäßig bei 0,25 m³/m³ je LSM-Schicht (acht Schichten, insgesamt 2,93 m). Als Startprofil lassen sich eigene Werte je Schicht eingeben, auch aus Messungen abgeleitete Werte. Der Standardfall Wald verlangt ein eingegebenes Profil. | Die Feuchte ist im Vorlauf fest. In anschließender LES oder RANS entwickelt PALM die Bodenfeuchte weiter, wenn das gewählte Landoberflächenmodell dies vorsieht. | [Fallrezept](spec/fallrezept.md#palm-parameter-für-forschungsläufe), `standardfaelle.FAELLE` |
| Rauigkeit natürlicher Flächen auf 0,5 · z_mo begrenzt (PALM `allow_roughness_limitation`) | hohe Vegetation gehört in die Kronen (LAD), nicht in z0 | [Methode 9, LSM0048](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| Gründach auf sehr leitfähigem Dach (z. B. Stahl): Unterbau aus dem häufigsten geeigneten Dachsatz im Modellgebiet des Falls, mit Vorrang für gedämmte Sätze | vermeidet die instabile Kopplung Grün–Dach in PALM (SIGFPE) | [Methode 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| Hecken mit eigenem LAD in ganzen Schichten (Schichtmitte bis zur Höhe, mindestens eine), LAD · eingegebene / gerechnete Höhe | Blattflächenindex bleibt, Höhe rastet ein (creu 28.12.2026) | DECISIONS 28.12.2026 (B7) |
| Für die Wärmeleitung des Bodenstarts bildet KlimaCheck das Mittel der acht Startfeuchten nach Begrenzung auf die Sättigung des häufigsten Bodentyps im Static Driver einschließlich der Pufferflächen. | Namelist und PALM-meteo-Eingaben enthalten die eingegebenen Werte. PALM begrenzt beim Initialisieren je Vegetations- oder Belagsfläche und Schicht auf die dort wirksame Sättigung. | [Wärmeleitung für den Bodenstart](docs/palm/eigene-physik.md#wärmeleitung-für-den-bodenstart), DECISIONS 28.12.2026 (B10), PALM LSM0045 |
| Extensive Dächer zusammen mit intensiven Dächern oder Fassadengrün: PALM nimmt die Bodenwerte der Begrünung von der ersten Gebäudefläche je Prozess; nur extensive Dächer ohne Fassadengrün: extensiv für alle Gebäudezellen | Grenze von PALM, Hinweis in Bau und Laufbericht | DECISIONS 28.12.2026 (B3), `urban_surface_mod.f90` 2104–2173 |
| Für Fassadengrün verwendet PALM den Blattflächenindex der Begrünungsart der Gebäudesäule. Die intensive Vorgabe ergibt LAI 4 und 0,80 m Substrat. Die extensive Zuordnung ergibt LAI 2 und 0,20 m Substrat. | Die hydraulischen Substratwerte sind in PALM pro Prozess gemeinsam. Ohne explizite Vorgaben bestimmt sie die erste Gebäudefläche. | [Eigene Physik, Oberflächen und Materialien](docs/palm/eigene-physik.md#3-oberflächen-und-materialien), DECISIONS 28.12.2026 (B3, B8) |
| Stamm mit Durchmesser höchstens der Rasterweite: palm_csd setzt in der Stammzelle BAD = π r² ohne Normierung auf Zellgröße und angeströmte Fläche; Beispiel 0,6 m Stamm bei 1 m Zelle: 0,28 statt 0,60 m²/m³. Für dickere Stämme verwendet es einen eigenen Verteilungszweig. | bekannte Näherung, nicht geändert | creu 28.12.2026 (B9), `palm_csd/vegetation.py` 1015–1030 |
| Rasenpuffer um das untersuchte Gebiet. Neue Oberflächenfälle nutzen einen schmalen Rand. Je Seite zählen vorhandene Umgebung und Rasen zusammen mindestens 10 m. Außen liegen mindestens 2 m und zwei Zellen Rasen. | Abstand der Auswertefläche vom Modellrand. LES und RANS verwenden andere Pufferregeln, aufgezeichnet im Bauprotokoll. | `domain.rand_oberflaeche`, [Methode 6.3](docs/palm/methode-les-tagesgang.md#63-puffer) |
| UTCI rechnet KlimaCheck (`klimacheck_core.komfort`) aus PALM-Feldern in beiden Modi, in der Höhe der zur gewählten Zeit verwendeten Quelle (B18, creu 29.12.2026): geländefolgende Maske (Ebene − ½) · dz über Grund, sonst 2-m- und 10-m-Diagnosen, sonst die xy-Ebene nächst 1,5 m; 1,5 m nur bei 1 m Schichtdicke; PALM-BIO-Werte nur zum Vergleich; gefühlte Temperatur als PT, nicht PET | eine Formel für beide Rechenarten | `web/klimacheck_web/ergebnisse.py`, [Auswertung](docs/auswertung-konzept.md) |
| Eigenes Bodenprofil aus einem einzelnen Bodenstoff (ohne eigene Schichten, mit vollständiger Hydraulik): gleichförmige Säule über alle 8 PALM-Bodenschichten; soil_type bleibt Pflicht (PALM DRV0023), seine hydraulischen Werte werden von den Schichtwerten überschrieben | Annahme, wie bisher bei den PALM-Bodenarten; keine Tiefenstruktur des Stoffs; vom Projektleiter freigegeben (13.12.2026) | DECISIONS 13.12.2026, `core/klimacheck_core/materialprofile.py` (`paketdefinition`) |

## Nicht zulässig

- Bedingte Modellwerte ohne Gütenachweis als validierte reale Hitzebelastung auszugeben
  oder im Oberflächenmodus eine lokal prognostizierte 2-m-Lufttemperatur zu behaupten.
- Differenzen zwischen Fällen mit verschiedenem Gitter, Antrieb oder Rechenprofil als Maßnahmenwirkung zu deuten
  (die Oberfläche warnt bei „Simulationen vergleichen“).
- Einen bestandenen Paritäts- oder Energietest als Validierung zu bezeichnen.
- Modellanpassungen still vorzunehmen: Jede steht in den Fallangaben und im Bericht.
