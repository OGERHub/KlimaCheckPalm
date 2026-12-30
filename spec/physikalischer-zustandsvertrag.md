# Physikalischer Zustandsvertrag

Historischer Entwurf vom 10.11.2026 für eine physikalische Grundvariante.
Den implementierten PALM-Weg, seine Grenzen und die KlimaCheck-eigenen
Rechnungen beschreiben [SCIENCE](../SCIENCE.md) und die
[Verfahrensübersicht](../docs/palm/eigene-physik.md).

Der Entwurf beschreibt Eingänge, Zustände, Schließungen und Aussagegrenzen.
Die geplante Quellenauswahl behandelt P0.4 der
Umsetzungsfolge (`legacy/planung-eigener-kern/palm-prioritaet/umsetzungsfolge.md`, nur im privaten Repository) fest. Die hier gewählten
Verfahren sind begründete Kandidaten und werden dort mit den
PALM-USM/BSM-eigenen Zweigen verglichen. Externe Ersatzgrößen wie
`reference_exposed` beschreiben zugleich, was ein entkoppelter PALM-Baustein
statt des Atmosphärenkerns erhalten müsste. Die folgenden
Vereinfachungen sind Entscheidungen für KlimaCheck. Sie behaupten keine
unveränderte Übernahme eines vollständigen TEB-, PALM- oder SOLWEIG-Modells.
Material- und Standortparameter behalten ihre Quellen und Unsicherheiten.

## 1. Prognose, Randbedingungen und Aussagebereich

| Größe | Grundvariante | Zuständigkeit |
| --- | --- | --- |
| Schichttemperaturen `T_layer[face, layer]` in K | Prognostisch; Wärmespeicher je Boden-, Wand- und Dachaufbau | `conduction`, `model` |
| Außenseitige Oberflächentemperatur `T_surface[face]` in K | Diagnostische Lösung der Oberflächenbilanz; keine zusätzliche Wärmekapazität | `model` |
| Wasserfilm `W_film` und pflanzenverfügbarer Bodenspeicher `W_soil` in kg/m² | Prognostisch je geeigneter horizontaler Fläche | `water` |
| Kronen-Blatttemperatur `T_leaf` in K | Diagnostisch: in jedem Schritt gleich vorgegebener Hintergrundlufttemperatur | `vegetation` |
| Hintergrundluft `T_air`, spezifische Feuchte `q_air`, Druck | Vorgegebener meteorologischer Antrieb; kein prognostisches lokales Luftfeld | `forcing` |
| Wind | Vorgegebener Referenzwind mit Höhenbezug; deklarierte Übertragung gemäß Abschnitt 2 | `forcing`, `convection`, `comfort` |
| Innenraum-, Tiefen- und äußere Kontexttemperaturen | Vorgegebene Randbedingungen mit Zeitbezug | `initialization`, Laufkonfiguration |
| Strahlungsflüsse, H, LE, G, Tmrt, PET, UTCI | Aus dem akzeptierten Zustand und den Randbedingungen abgeleitet | jeweilige Komponenten |

Alle Varianten eines Vergleichs erhalten denselben meteorologischen Antrieb.
Verdunstung verändert in dieser Grundvariante den Wasser-/Energiehaushalt der
Flächen, aber kein lokales Lufttemperatur- oder Feuchtefeld. Baumpflanzungen
verändern die Strahlungsgeometrie und darüber Oberflächentemperaturen und
Komfort. Ihre lokale Luftabkühlung, Transpiration und Ventilationswirkung sind
damit noch nicht prognostiziert. Ausgaben und Szenariovergleiche nennen diese
Modellgrenze ausdrücklich; eine Komfortdifferenz ist keine Aussage über die
vollständige mikroklimatische Maßnahmenwirkung.

## 2. Konvektion: von der Wetterdatei zum Fluss

### Meteorologische und aerodynamische Eingänge

Erforderlich sind `U_ref >= 0`, Windmesshöhe `z_u_ref`, Temperaturmesshöhe
`z_t_ref`, `T_air`, `q_air`, Druck sowie je Oberflächenklasse `z0m`, das
Verhältnis `z0m/z0h` und deren Herkunft. Messhöhen sind Pflichtmetadaten für
die betroffene Austauschrechnung; sie werden nicht aus einer Dateiendung geraten.
Materialrauigkeit und die aerodynamische Rauigkeit eines ganzen Stadtgebietes
sind getrennte Parameter.

Die erste ausführbare Windschließung heißt **`reference_exposed`**:

- `U_eff(face) = beta(face) * U_ref`, anfangs `beta = 1`. Dieser Wert beschreibt
  ausdrücklich eine ungeschützte Referenzanströmung, keine berechnete lokale
  Schluchtgeschwindigkeit. Abweichende Faktoren benötigen Herkunft oder die
  Kennzeichnung als Sensitivitätseingabe.
- Für horizontale Austauschrechnungen werden virtuelle, oberflächenbezogene
  Referenzhöhen `z_u = z_u_ref` und `z_t = z_t_ref` verwendet. Am Dach bedeutet
  dies denselben Antrieb in diesen Abständen über dem Dach. Es ist eine
  vereinfachte erzwungene Säule, keine aus der Gebäudehöhe gewonnene Messung.
- Die angrenzende Lufttemperatur ist für alle Flächen `T_adj = T_air`.
  Insbesondere wird der DOE-2-Eingang `t_can` durch diese vorgegebene Größe
  ersetzt. Eine Schluchtluftbilanz wird nicht stillschweigend unterstellt.

Damit ist der Basismodus auch ohne Strömungslöser ausführbar. Er liefert
keine Windabschattung durch neue Bäume oder Gebäude. Empirische Vergleiche
müssen die Eignung dieser Anströmungsannahme gesondert beurteilen.

Eine optionale **neutrale Höhenumrechnung** ist nur für einen ausdrücklich
als freie, horizontal homogene Anströmung ausgewiesenen Fall zulässig:

\[
U(z)=U(z_r)\frac{\ln[(z-d)/z_{0m,\mathrm{ref}}]}
                         {\ln[(z_r-d)/z_{0m,\mathrm{ref}}]}.
\]

`d`, `z0m_ref`, Ausgangs-/Zielhöhe und die Annahme neutraler Schichtung werden
gespeichert; beide Höhen müssen im gültigen Profilbereich oberhalb der
Verdrängungs-/Rauigkeitszone liegen. Die logarithmische Formel wird nicht
in eine Gebäudeschlucht extrapoliert. Dort bleiben deklarierte Faktoren oder
ein optionales diagnostisches Windfeld erforderlich. Die SLUrb-Schließung
für effektiven Schluchtwind einschließlich Turbulenz ist eine mögliche eigene
Variante; sie wird nicht durch das bloße Verwenden von `rah_doe2` mitübernommen.

### Horizontale Flächen: vollständige TEB-Austauschkette

`MASC95` bestimmt hier ausschließlich `z0h = z0m / (z0m/z0h)`.
Der Widerstand folgt aus der zusammengehörigen Kette `SURFACE_RI` →
`SURFACE_CD` → `SURFACE_AERO_COND`, einschließlich `WIND_THRESHOLD`, im
[festgelegten TEB-Quellstand](../docs/literatur/codefundstellen.md#t-a).
`PVMOD = U_eff`, `PUREF = z_u`, `PZREF = z_t`, `PTG = T_surface`,
`PTA = T_adj`, `PZ0 = z0m`. Exnerfunktionen werden aus den jeweiligen Drücken
gebildet; der Luftdruck am virtuellen Temperaturniveau wird bei Bedarf
hydrostatisch aus dem Oberflächendruck und `z_t` bestimmt und als Näherung geführt.

Für die erste Variante wird die Feuchteauftriebsdifferenz vernachlässigt:
`PQS = PQA = q_air`. Das ist eine deklarierte Stabilitätsnäherung, keine
Behauptung gesättigter Oberflächenluft. Eine feuchte Stabilitätsvariante muss
ihre Oberflächenfeuchte konsistent aus dem realisierten Wasserfluss ableiten.
Unterschiedliche Referenzhöhen gehen in die Richardson-Zahl ein; die
Stabilitätsfunktionen und deren Begrenzungen stammen aus den benannten Routinen.

Gewählt wird zunächst der dortige `WIND_THRESHOLD`-Zweig `LALDTHRES = false`:
`U_used = max(U_eff, 0.1 * min(10, z_u))` in m/s bei Höhen in m. Diese
Regularisierung wird mit ihren Eingängen ausgegeben und im Schwachwindtest
geprüft; sie ist kein gemessener Turbulenzwert. Ungültige Höhen/Rauigkeiten
werden vor Aufruf gemeldet. Quelleninterne Begrenzungen sind zu protokollieren.

Aus der Routine: `r_aH = PRA = 1/PAC` in s/m,
`h = rho_air * cp_air / r_aH`, `H = h * (T_surface - T_adj)` in W/m².
Im neutralen Grenzfall dient
`r_aH = ln(z_u/z0m) * ln(z_t/z0h) / (kappa² * U_used)` als unabhängige Prüfung.
Richardson-Zahl, Widerstand und H werden bei geänderter Temperatur neu berechnet.

### Fassaden: DOE-2-Routine aus PALM-SLUrb

Die erste Variante verwendet `rah_doe2` aus dem
[versionierten PALM-Code](../docs/literatur/codefundstellen.md#p-s), mit
`t_air = T_adj`, `t_surf = T_surface` und `u_eff = U_eff` aus der oben
deklarierten Schließung. Die Routine mittelt Wind-/Leeseite; die Grundvariante
liefert deshalb keine richtungsabhängige lokale Fassadenanströmung.
Der Code berechnet in W/(m² K):

\[
h_n=1.31|T_s-T_a|^{0.33333},\qquad
h_s=\tfrac12\left[\sqrt{h_n^2+(2.86U_\mathrm{eff}^{0.617})^2}
+\sqrt{h_n^2+(2.38U_\mathrm{eff}^{0.89})^2}\right].
\]

Für glatte Fenster gilt `h = h_s`, für die dortige raue Wandklasse
`h = h_n + 1.52*(h_s-h_n)`. Materialzuordnung und Gültigkeitsbereich der
Klasse werden dokumentiert. `r_aH = rho_air*cp_air/h`; bei `h = 0` gilt
`r_aH = inf`, `H = 0`. Damit wird ein Nullfluss nicht durch Division durch
null verfälscht. Falls Widerstandsgrenzen aktiviert werden, gehören ihre
Werte und Auswirkungen in den Bericht. Die Formel ist auf diesen Codezweig
bezogen; Publikationsfassung und andere PALM-Varianten bleiben unterscheidbar.

**Prüfung in Stufe 3:** Ein-/Ausgangstabellen gegen Originalroutinen bei
identischen Eingängen; neutral/stabil/instabil, verschiedene Messhöhen,
Nullwind und Vorzeichenwechsel der Temperaturdifferenz. Zusätzlich
`reference_exposed` und explizite Faktoränderungen getrennt prüfen. Parität
der Austauschformel belegt noch nicht die lokale Windschließung.

## 3. Thermischer Kronenzustand

Im technischen Durchlauf sind frei vorgegebene Blatttemperaturen zulässig.
Im dynamischen Basismodell gilt verbindlich **`T_leaf(t) = T_air(t)`** für
alle Kronen; Kelvin und dokumentierte Blatt-Emissivität gehen in die
langwellige Rechnung ein. `T_leaf` ist kein prognostischer Speicher.

Diese Annahme ist mit einer eigenen Energiebuchung verbunden: Die nach
SW/LW-Verrechnung verbleibende Nettoabsorption der Krone wird als Austausch
`Q_leaf_boundary` mit einem vorgeschriebenen thermischen Reservoir ausgewiesen.
Sie darf weder als zusätzliche Bodenenergie noch als berechnete Transpiration
oder fühlbare Luftheizung erscheinen. Strahlungsabschluss schließt die Kronen
ein; eine geschlossene prognostische Blatt-/Luftenergiebilanz wird nicht behauptet.

Vor Maßnahmenaussagen wird Tmrt zusätzlich mit expliziten Abweichungen von
`T_leaf = T_air` geprüft; verwendete Temperaturabweichungen sind
Sensitivitätseingaben, keine behaupteten Messbereiche. Eine spätere Blattbilanz
ersetzt diese Randbedingung samt Reservoirbuchung und legt H, LE, Blattfläche
und gegebenenfalls Blattwärmekapazität zusammen fest. Sie ist keine Voraussetzung
der ersten dynamischen Grundvariante. Vorlagen:
[SOLWEIG-Langwelle](../docs/literatur/literatur.md#wallenberg2023lw),
[PALM-Vegetation](../docs/literatur/codefundstellen.md#p-v).

## 4. Wärmespeicherung und untere Randbedingungen

KlimaCheck verwendet in der Grundvariante zellzentrierte finite Volumen mit
einer **speicherlosen äußeren Grenzfläche**. Jede Schicht besitzt genau einmal
`C_j = c_vol,j * dz_j` in J/(m² K). Bei positivem Leitungsfluss nach innen gilt:

\[
0=R_n(T_s)-H(T_s)-LE(T_s,W)-G_{1/2},\qquad
G_{1/2}=\frac{T_s-T_1}{\Delta z_1/(2\lambda_1)},
\]
\[
C_j\frac{T_j^{n+1}-T_j^n}{\Delta t}
=G_{j-1/2}^{n+1}-G_{j+1/2}^{n+1},\qquad
G_{j+1/2}=\frac{T_j-T_{j+1}}
{\Delta z_j/(2\lambda_j)+\Delta z_{j+1}/(2\lambda_{j+1})}.
\]

`R_n` ist absorbierte Nettostrahlung; H und LE sind nach außen positiv.
Fenstertransmission ist zuvor als Innenraumexport aus der Absorption entfernt.
Es gibt **kein zusätzliches C0** an der Grenzfläche und keinen zweiten
Speicherterm für die oberste Schicht. Die konkrete Diskretisierung ist eine
KlimaCheck-Entscheidung, kein als identisch behaupteter PALM-SLUrb-Transfer.
Die 1D-Säulen tauschen seitlich keine Wärme aus.

- **Boden:** Vorgegebene Temperatur `T_deep(t)` am unteren Rand der Säule.
  Letzte halbe Schichtdicke geht in den Randwiderstand ein. Gesamttiefe,
  Anfangsprofil und Herkunft der Tiefentemperatur werden angegeben; ihre
  Eignung wird durch Tiefen-/Vorlaufsensitivität geprüft. Kein universeller
  Tiefenwert aus der momentanen Lufttemperatur.
- **Wand und Dach:** Vorgegebene Innenlufttemperatur `T_room(t)` mit innerem
  Übergangskoeffizienten `h_in`. Der Randfluss aus der letzten Schicht ist
  `(T_last-T_room)/(dz_last/(2*lambda_last)+1/h_in)`. Beide Eingänge gehören
  zum Bauteil-/Laufvertrag; Innenlasten und Raumtemperatur sind keine Prognosen.
- **Isolierte Tests:** Eine explizit adiabatische Rückseite ist eine eigene
  Randbedingung; sie darf eine fehlende Standortangabe nicht still ersetzen.

Anfangsprofile werden als gemessen oder als deklarierte Annahme übernommen.
Reale vorangehende Wetterdaten sind der bevorzugte Vorlauf. Fehlen sie, werden
angenommene Profile und gegebenenfalls wiederholte Antriebsperioden samt
Abbruchkriterium ausgewiesen; numerisch periodisches Einschwingen ist keine
Rekonstruktion der realen Vorgeschichte. Kein pauschaler einzelner Vortag.
Ist/Plan verwenden dieselbe Initialisierungsregel und geeignete eigene Profile
für veränderte Schichtaufbauten; der Einfluss der Initialisierung wird geprüft.

## 5. Wasservertrag und Verdunstung

Die erste Hydrologie ist ein begrenztes Speichermodell, kein Richards-Löser.
`W_film` beschreibt Wasser auf horizontalen Oberflächen. `W_soil` beschreibt
auf durchlässigen Flächen den pflanzenverfügbaren Vorrat oberhalb eines
deklarierten nicht verfügbaren Restwassers. Kapazitäten, Anfangswerte,
Infiltrationsgrenze, Feldkapazitäts-/Stressschwelle, Entwässerungszeit und
minimaler Verdunstungswiderstand gehören je
Material mit Herkunft in die Eingabe. kg/m² entsprechen mm Wasser.

In einem Versuchsschritt werden vom **akzeptierten** Zustand aus zuerst
Niederschlag/Bewässerung dem Film zugeführt. Auf durchlässigen Flächen gilt
`F = min(W_film, f_infil_max*dt, W_soil_max-W_soil)` als Transfer in den
Bodenspeicher. Anschließend wird Filmwasser oberhalb seiner Kapazität als
Abfluss gebucht. Die Grundvariante erhält keinen seitlichen Zufluss aus
Nachbarzellen; abfließendes Wasser verlässt das betrachtete Flächensystem.

Für jeden Versuchszustand wird die Flächenzeit im Intervall zwischen nassem
Film und nach dessen Austrocknung verbleibender Zeit aufgeteilt. Nasse
Oberflächen verdunsten mit `r_s=0`; danach verdunsten durchlässige Flächen
mit ihrem ausgewiesenen `r_s(W_soil)`, versiegelte Flächen nicht weiter.
Diese Aufteilung verhindert zwei unvermindert addierte Verdunstungsflüsse
derselben Oberfläche. Niedrige Vegetation wird als solche effektive
Oberflächen-/Widerstandsklasse behandelt; keine zusätzliche Kronenquelle.

Der positive potentielle Massenfluss ist
`E_pot = rho_air * max(q_sat(T_surface,p)-q_air, 0)/(r_aq+r_s)`;
zunächst wird `r_aq = r_aH` als Gleichheit der turbulenten Wärme-/Dampfübertragung
gesetzt. Tatsächliches E wird in jedem Teilintervall durch dessen verfügbaren
Speicher begrenzt. `LE = L_v*E` verwendet exakt dieselbe Wassermenge wie die
Speicherentnahme. Die erste einfache Stressfunktion ist
`r_s = r_s_min/min(1, W_soil/W_stress)` für `W_soil>0`, sonst unendlich.
Schwelle und Mindestwiderstand sind ausgewiesene Materialeingaben; diese
einfache Funktion ist eine KlimaCheck-Näherung, keine unverändert übernommene
ISBA-/PALM-Hydrologie. Fehlende Werte dürfen nicht durch unbegrenztes Wasser
ersetzt werden. Für eine trockene Referenzvariante gilt explizit E=0.

Untersättigte Oberflächen bei `q_sat(T_surface)<q_air` erhalten einen negativen
Wasserfluss (Tau) in den Film, mit entsprechend negativem LE; Überlauf wird
gebucht. Die Grundvariante ist auf frostfreie Flüssigwasserfälle begrenzt.
Nur Wasser oberhalb der Feldkapazität wird nach der Verdunstung entwässert:
`W_excess=max(W_soil-W_field_capacity,0)`,
`D=min(W_excess, W_excess*dt/tau_drain)`. Die Feldkapazität bezieht sich auf
denselben Speicherursprung oberhalb des nicht verfügbaren Restwassers.
Entsiegelung aktiviert diese Parameter
und Speicher ausdrücklich. Standardfassaden und trockene Dächer haben E=0;
bewässerte Fassaden/Gründächer benötigen eine eigene deklarierte Variante.

Je Fläche muss nach Annahme des Schritts gelten:
`Delta(W_film+W_soil) = P + I + Tau - E_positiv - Abfluss - Drainage`,
mit allen Größen als Intervallmassen. Filmüberlauf nach Tau wird ebenfalls
berücksichtigt. Thermische Parameter sind in der ersten Variante je Material
fest; eine spätere Feuchteabhängigkeit darf nicht ohne konsistente
Speicherenthalpie in die Wärmegleichung eingesetzt werden. Wärmeeintrag durch
flüssigen Niederschlag/Abfluss wird zunächst vernachlässigt und als Modellgrenze
benannt. Vorlagen: [ISBA](../docs/literatur/literatur.md#noilhan1989),
[SUEWS](../docs/literatur/literatur.md#jarvi2011),
[PALM-LSM](../docs/literatur/codefundstellen.md#p-l).

## 6. Gemeinsam iteriertes Gleichungssystem

Rückwärts-Euler verwendet einen gemeinsamen Schritt `dt`. Unbekannt sind
sämtliche äußeren `T_surface`, Schichttemperaturen und die Film-/Boden-Endspeicher.
Die Oberflächenbilanzen, Schichtgleichungen und Wasserabschlussgleichungen aus
Abschnitt 4/5 werden zusammen erfüllt. Ein tridiagonaler Leitungslöser kann die
inneren Schichten bei gegebenen Grenztemperaturen eliminieren; das ändert die
Zustandsdefinition nicht.

Jede äußere Iteration startet vom selben Zustand `X_n` und berechnet neu:
LW-Emission/Reflexion aus aktuellen Temperaturen, Stabilität/Widerstände und H,
Sättigungsfeuchte, Speicherbegrenzungen und LE sowie Leitung/Randflüsse.
SW kann bei unveränderten optischen Eingängen im Schritt wiederverwendet werden.
`T_leaf = T_air` und vorgeschriebene Kontexttemperaturen sind Randwerte.
Erst nach Konvergenz wird `X_n` durch den Versuchszustand ersetzt.

Die Laufkonfiguration nennt maximale Iterationszahl, Temperaturänderungsgrenze,
absolute und relative Residualtoleranzen in K, W/m² und kg/m².
Ein lokales Energieresiduum wird durch
`max(1 W/m², Summe der Beträge seiner Fluss- und Speicherterme)` skaliert;
Wasser entsprechend durch `max(1 kg/m², Anfangsvorrat + positive Zuflüsse)`.
Lokale Residuen müssen die konfigurierten absoluten/relativen Kriterien erfüllen;
eine verschwindende Gebietssumme allein reicht wegen möglicher Fehlerkompensation
nicht. Flächengewichtete Gesamtbilanzen kommen zusätzlich hinzu. Die Grenzwerte
werden vor dem Prüflauf festgelegt und im Bericht gespeichert.

Bei Erreichen des Iterationslimits wird der Schritt verworfen; bei aktivierter
Unterteilung wird das Intervall vom Zustand `X_n` mit kleineren Schritten
wiederholt. Antriebsintegrale müssen dabei erhalten bleiben. Ohne erfolgreiche
Wiederholung endet die betroffene Simulation mit Fehlerstatus. Tests prüfen
zusätzlich Verfeinerung von dt und Schichten sowie Anfangszustandssensitivität.

## 7. Dynamisches Gebiet, geometrischer Kontext und Strahlungsreichweite

- **Dynamisches Gebiet `D`:** Explizite Maske der Flächen mit prognostischen
  Material-/Wasserzuständen. Die Schulhofgröße bestimmt nicht den Geometrieimport.
- **Geometrischer Kontext `G`:** Eingelesene Gebäude, Bäume und Gelände,
  einschließlich Objekten außerhalb von D. Sie werfen Schatten und nehmen an
  Sicht-/Reflexionsbeziehungen teil. Kontextflächen außerhalb von D erhalten
  vorgeschriebene Temperaturzeitreihen oder die explizite Näherung `T_context=T_air`.
  Ihre Nettoenergie wird als Randreservoir gebucht, nicht als gelöster Wärmespeicher.
- **Strahlungsreichweite:** Aus Sonnenständen, relevanten Hindernishöhen,
  Horizontabdeckung und Konvergenz von Schatten/Sichtfaktoren bestimmen. Auf
  ebenem Grund liefert `R=DeltaH/tan(h_min)` eine direkte Schattenabschätzung,
  keine allgemeine Reichweitengrenze für diffuse Strahlung oder Langwelle.
  Niedrige Sonne und hoher Außenbestand können größeren Kontext erfordern.

Kontextumfang, kleinste ausgewertete Sonnenhöhe und abgeschnittene Richtungen
werden berichtet. Vergrößerung von G bei festem D muss Schatten, Tmrt und
relevante Flüsse innerhalb vorher festgelegter Toleranzen stabilisieren.
Fehlende Kontextdaten sind eine ausgewiesene Einschränkung. Austretende
Strahlen unterscheiden Himmel und äußeren Boden/Horizont; ein nach unten
gerichteter Austritt wird nicht als kalter Himmel behandelt. Die Randtemperatur
des Fernfeldbodens ist eine explizite Eingabe/Näherung mit Sensitivitätsprüfung.

### Cache-Vertrag

| Wiederverwendbare Größe | Abhängigkeiten / Neuberechnung |
| --- | --- |
| Flächen, Strahlwege, geometrische Sichtfaktoren | Geometrie, Raster, Kontext, Empfänger, Richtungsdiskretisierung; bleiben bei reinem Temperaturwechsel erhalten |
| Kronentransmission, optische Gewichte, Reflexionsoperator | Zusätzlich LAD, Clumping, Extinktion, Albedo, Emissivität; Material-/Laubänderung betrifft diese Größen, nicht zwingend die Strahlwege |
| Direkte Sonnenabschattung | Zusätzlich Sonnenrichtung; gleiche Geometrie allein erlaubt kein Wiederverwenden anderer Sonnenstände |
| Aktuelle LW-Emission, Radiosity und absorbierte Flüsse | Aktuelle Oberflächen-/Blatt-/Kontexttemperaturen und Einstrahlung; bei Temperaturiteration neu auswerten |

Jeder Eintrag erhält einen Schlüssel aus seinen tatsächlichen Eingängen und
Versionen. Ein konstanter Sichtfaktor ist kein konstanter Strahlungsfluss.
Optische Operatoren dürfen bei festen Eingängen erhalten bleiben, ihre neuen
Quellvektoren und Lösungen nicht ungeprüft. Szenariotests vergleichen alle
Wiederverwendungen mit einer vollständigen Neuberechnung.

## 8. Komfortwind und externe Temperaturvergleiche

PET erhält den vorgegebenen oder ausdrücklich abgeleiteten Wind an der
Auswertehöhe. UTCI erhält in der standardisierten Grundauswertung den
meteorologischen **10-m-Referenzwind**, mit gültigem Höhenbezug und
[Gültigkeitsprüfung](../docs/literatur/literatur.md#broede_utci_testdata).
Ein optionales lokales Windraster wird nicht allein durch ein Potenzprofil zu
einer gesicherten lokalen 10-m-Größe. Eine solche Ersatzrechnung wird separat
benannt und darf nicht unmarkiert mit der Grundauswertung vermischt werden.

Landsat 8/9 erfasst TIRS-Thermalbänder mit etwa 100 m und liefert sie auf 30 m
resampelt ([USGS](../docs/literatur/literatur.md#usgs_landsat_bands)). Das liefert
keine unabhängigen thermischen 30-m-Details eines 100 × 100-m-Schulhofs.
Landsat ist deshalb nur ein bedingter Vergleich für größere hinreichend homogene
Flächen oder großräumige Plausibilität. Überflugzeit, Qualitätsmasken,
Emissivität, Beobachtungsrichtung und Mischpixel sind zu berücksichtigen;
Temperaturen nicht blind arithmetisch über verschiedene Materialien mitteln.
Lokale zeitlich passende Oberflächentemperaturmessungen bleiben die geeignete
Referenz für einzelne Beläge und Maßnahmen. Landsat ersetzt sie nicht.
