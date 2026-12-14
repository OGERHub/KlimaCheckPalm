# Liebigstraße – Parametrisierungsabgleich mit der Lieferung vom 08.12.2026

Prüfdatum 09.12.2026. Codebasis `e151441937eab510618cba88e8efccecbc5558c2`.
Die Zahlen dieses Berichts stammen aus den an diesem Datum tatsächlich
ausgeführten Datei- und Feldprüfungen, aus der ausdrücklich benannten PDF oder
sind als Vorschläge gekennzeichnet.

## Freigabe vom 09.12.2026

Die folgenden Festlegungen des Projektleiters ersetzen die offenen Vorschläge aus
dem ursprünglichen Abgleich. Der [Umsetzungsbericht](palm-liebig-umsetzung.md)
belegt den anschließenden Neubau separat.

| Kennung | Freigegebener Modellwert oder Arbeitsstand |
| --- | --- |
| A1 | Asphaltstraße 0,13 |
| A2 | Basaltpflaster 0,12 |
| A3 | Granitfahrbahn grau-rot-bunt 0,28 |
| A4 | Betonpflaster grau 0,30 |
| A5 | Betonbelag verschmutzt 0,25 |
| A6 | Betonpflaster hell 0,42 |
| A7 | Wassergebundene Decke 0,42 |
| A8 | Durchlässiges Parkplatzpflaster 0,25 |
| A9 | Granitpflaster Einzelsteine im Bestand 0,40 |
| A10 | Heller Schotter/Kies 0,50 |
| PDF zusätzlich | Granitparktasche rot 0,22 und versiegeltes Natursteinpflaster rot ebenfalls 0,22 |
| P1 | 14 Bestands-Prunus mit vorläufig je 1,60 m Stamm, bis einzeln erfasste Durchmesser vorliegen |
| P2 | Magnolia fid 2 mit vorläufig 0,35 m Stamm und korrigierter Gattung |
| P3 | Betula fid 7 mit vorläufig 0,50 m Stamm und korrigierter Gattung |
| P4 | Betula fid 7 mit LAI 3,00 aus der PALM-Vorgabe |
| P5 | Haspelstraße bleibt objektbezogen editierbar, konkrete fid-Auswahl und bestätigte Einzelmaße stehen aus |
| B1 | Asphalt 0,82 W/(m K) und 1.940.000 J/(m³ K) |
| B2 | Basalt 3,50 W/(m K) und 2.850.000 J/(m³ K) |
| B3 | Granit 2,80 W/(m K) und 2.600.000 J/(m³ K) |
| B4 | Beton 1,65 W/(m K) und 2.200.000 J/(m³ K) |
| B5 | Tragschicht als thermische Näherung für ungebundenes Mineralgemisch, 0,96 W/(m K) und 1.800.000 J/(m³ K) |
| B6 | Eigenständige hydraulische Erweiterung zurückgestellt |
| N1 | R_1 mit 0,054 m je Neupflanzung nach der gelieferten Pflanzgröße |
| N2 | R_2 mit den gelieferten Gattungsmedianen aus Anhang B |

Der Projektleiter ordnet die Albedos der Literatur zu. Für A7 nennt er VDI
3787 Blatt 2 sowie FLL-Empfehlungen und Stoffwerttabellen nach Zürcher/Künzel
bzw. VDI 6007. Für N1/N2 nennt er die Belegführung im Bericht und die
Baumparametrisierung im Modellbau. Diese Angaben dokumentieren die gelieferte
Belegzuordnung. Eine erneute Primärtextprüfung wurde nicht durchgeführt.

## 1. Ergebnis und Reichweite

Die gelieferten Parameter wurden mit dem aktuellen Modellprojekt
**KAM_Liebigstrasse**, den Varianten **r1 und r2**, sieben eingefrorenen
Bauberichten und vier verfügbaren PALM-Static-Drivern abgeglichen. Die zunächst
erstellte Vorprüfung ist durch diesen Ist-Abgleich ersetzt.

Die wesentlichen Abweichungen sind vorhanden und betreffen den Modellinhalt.

- Alle 18 Neupflanzungen besitzen in beiden Varianten noch keinen ausdrücklich
  gesetzten Stammdurchmesser. Die sieben von der PDF beanstandeten Werte
  entsprechen den registrierten Gattungsvorgaben.
- Magnolia fid 2 ist als **Default** angelegt, die Birke fid 7 als **Fagus**.
  Die vier gemeldeten Höhen-/Kronenabweichungen sind im Modell und in den
  eingefrorenen Bauberichten bestätigt. Die PDF rundet zwei dieser Werte.
- Alle 14 Bestands-Prunus haben in den eingefrorenen Berichten **1,60 m**
  Stammdurchmesser. Die Lieferung nennt für sie keinen Ersatzwert.
- Die zwölf in der PDF angegebenen bisherigen Albedos entsprechen den
  vorhandenen Definitionen. Zehn sind an den belegten Basisflächen auch im
  tatsächlichen Static Driver bestätigt. Die beiden neuen Granitbeläge sind
  in r1/r2 vorhanden und ergeben beim Nachspielen 0,22.
- **Alle sechs vorgeschlagenen Bodenprofile unterscheiden sich vom wirksamen
  bisherigen Aufbau.** Die neuen Granitbeläge nutzen bisher den generischen
  PALM-Pflasteraufbau bis 107 cm. Der Vorschlag verlangt eigene Deckmaterialien
  und einen Unterbau nur bis 53 cm.
- r1 und r2 haben bereits unterschiedliche Höhe, Krone und LAI der
  Neupflanzungen. Diese jeweils vorhandenen Werte bleiben beim vorgeschlagenen
  Umbau erhalten. Die Varianten sind kein Vergleich ausschließlich der
  Stammstärken.

Die Prüfung verändert keine Projektdateien und startet keine Modellrechnung.
Für r1/r2 liegt in den freigegebenen Beständen kein eingefrorener Rechenfall
vor. Ihre Maßnahmen wurden mit dem aktuellen Szenariocode im Arbeitsspeicher
nachgespielt. Dabei wurde **kein neuer Baumgeneratorlauf** ausgeführt.
Aussagen über die dort künftig erzeugten LAD-/BAD-Felder bleiben daher
Abnahmeanforderungen. Ebenso offen bleiben fachliche Auswahlen, für die die
PDF ausdrücklich Alternativen oder keine Sollwerte liefert.

## 2. Quellen und tatsächlich geprüfter Bestand

Eingang ist `PALM_Bestand_08122026.pdf`, zwei Seiten.
Urheberin laut Dateimetadaten Elisabeth Schick. Inhaltlicher Stand
**07.12.2026**, Dateimetadaten vom 08.12.2026.
SHA-256 `bd58e9199a6d5383575919547b152913bc066ca88e39eb59444b402608b05afb`.
Die als Literatur oder ENVI-met-Datenbank bezeichneten Vergleichswerte sind
Angaben dieser Lieferung. Ihre Primärbelege wurden hier nicht erneut geprüft.

Unter `<KC_DATEN>/projekte/liebig` wurden insbesondere gelesen

- `paket/paket.json`, `pflanzen.json`, `materialien.json`, die Paketraster und
  das Bau-/Herkunftsrezept,
- `varianten/r1.json` und `r2.json`,
- die aktuelle INX-Quelldatei und `eingaben/historie/liebig_cleanup.gpkg`,
- die vorhandenen eingefrorenen Fallbeschreibungen im Ergebnisarchiv.

Der Quellstand ist ein ENVI-met-Vorläufermodell. Das Paket dokumentiert weiterhin
die am 13.11.2026 akzeptierte Herkunftslücke. Die Geometrie wurde nicht aus
neuen amtlichen Daten aufgebaut. Sein Rezept vermerkt einen Teilneubau von
`materialien.json` und `bericht.json` am 21.11.2026, während Raster und Pflanzen
übernommen wurden. Ein regulärer vollständiger Neubau war darin noch als
nachzuholen vermerkt. Das ist bei einer neuen Herkunftskette zu berücksichtigen.

Die 87 Modellbäume lassen sich jeweils eindeutig innerhalb von 0,75 m einem
Punkt der historischen GeoPackage-Ebene `plants3d_export` zuordnen. Der größte
gefundene Abstand beträgt 0,662 m. Die Quellkennung stimmt jeweils mit dem
Pflanzeneintrag überein. Das GeoPackage hat zusätzlich fid 13, `indet`, ohne
passenden Modellbaum. Sein nächster Modellbaum liegt 8,891 m entfernt.
Dieser Punkt wurde keinem anderen Baum zugeschrieben. Die Quelle hat damit
88 Punkte, das aktuelle Modell 87. Eine Ursache wird hier nicht unterstellt.

`est-altitude` und `est-diameter` sind die vorgefundenen Erfassungsfelder.
Ihre Bezeichnungen weisen auf geschätzte Größen hin. Der Abgleich belegt die
Abweichung gegenüber diesen Angaben, nicht deren unabhängige Vermessung.

### 2.1 Eingefrorene Fälle

| Fall | Baumzahl im Bericht | geprüfter Static Driver | Ergebnis |
| --- | ---: | --- | --- |
| `kc_liebig_ist_v0_2_0_3` | 87 | vorhanden, 480 × 216 Zellen | Bodenfelder entsprechen dem aktuellen Paket |
| `kc_liebig_ist_v0_2_0_1` | 87 | vorhanden, 480 × 216 Zellen | Static Driver bytegleich mit `_3` |
| `at_liebig_standard_12071706` | 87 | vorhanden, 360 × 240 Zellen | Bodenfelder im Projektgebiet entsprechen dem aktuellen Paket |
| `at_liebig_kliebig_sz1_standard_12071738` | 92 | vorhanden, 360 × 240 Zellen | Bodenfelder im Projektgebiet entsprechen dem aktuellen Paket, fünf zusätzliche Abies |
| `kc_liebig_ist_3` | 87 | im freigegebenen Ergebnisarchiv nicht vorhanden | Baumbericht geprüft |
| `kc_liebig_kliebig_sz1_2` | 92 | im freigegebenen Ergebnisarchiv nicht vorhanden | Baumbericht und vorhandener Paketstand geprüft, fünf zusätzliche Abies |
| `kc_liebig_kliebig_sz1_belag_ofl_1` | 87 | im freigegebenen Ergebnisarchiv nicht vorhanden | Baumbericht und vorhandener Paketstand geprüft |

Die vier Static Driver wurden unter Berücksichtigung von Puffer und
Zeilenorientierung auf das Projektgebiet zurückgeführt. Die Gebäude stimmen
zellgenau mit dem Paket überein. Anschließend wurden sämtliche Werte von
`albedo_pars`, `soil_pars`, `pavement_subsurface_pars`, `soil_type`,
`pavement_type` und `vegetation_type` verglichen. Es gab in diesen Vergleichen
keine Abweichungen innerhalb `rtol=10⁻⁶`, `atol=10⁻¹²`, einschließlich Füllwerten.
Die Paketstände der vier Fälle enthalten identische `pflanzen.json` und
`materialien.json` wie das heutige Projekt.

Auch Höhe, Krone, Stamm, LAI und Form aller 87 Basisbäume stimmen in sämtlichen
sieben Bauberichten mit der aus dem Paket und den registrierten Vorgaben
rekonstruierten Auflösung überein. Dieser Bericht ermittelt keinen aktuellen
Laufstatus und beurteilt keine Simulationsergebnisse.

Der zusätzlich freigegebene Ordner `<KC_DATEN>/jobs` existiert hier nicht.
Die lesbaren Rechenfälle liegen unter `<KC_DATEN>/0.2/jobs`. Andere
Rechenverzeichnisse wurden nicht als Ersatz durchsucht.

## 3. Bäume

### 3.1 Stammstärken sämtlicher 18 Neupflanzungen

Beide Varianten enthalten 210 Maßnahmen. Das Nachspielen ergibt jeweils
**105 PALM-Bäume = 87 Bestand + 18 Neupflanzungen** und keine verbleibenden
Parameterbäume. Alle 87 Bestandsbäume bleiben erhalten. Die mehrfachen
Pflanz- und Entfernungsmaßnahmen wurden in ihrer gespeicherten Reihenfolge
berücksichtigt. Einfach alle Pflanzmaßnahmen zu zählen würde 36 statt der
am Ende tatsächlich vorhandenen 18 Neupflanzungen ergeben.

Die abschließend wirksamen Pflanzmaßnahmen haben die nullbasierten Indizes
192 bis 209. Alle 18 haben in r1 und r2 keinen `stammdurchmesser`.

Einheit der folgenden Werte und Differenzen ist Meter. Δ bedeutet neuer
Stammwert minus bisheriger Wert laut PDF. Diese bisherigen Werte stimmen mit
der aktuellen registrierten Gattungsvorgabe überein. Bei den noch nicht
gebauten r1/r2-Fällen ist dies ein Nachweis des fehlenden Einzelwerts und des
registrierten Rückfalls. Ein neu ausgeführter externer `palm_csd`-Baubericht
liegt für diese Varianten nicht vor.

| Gattung | Anzahl | bisher laut PDF / registrierte Vorgabe | R1 neu | Δ R1 | R2 neu | Δ R2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Gleditsia | 6 | 0,600 | 0,054 | −0,546 | 0,197 | −0,403 |
| Tilia | 2 | 0,700 | 0,054 | −0,646 | 0,192 | −0,508 |
| Acer | 2 | 0,800 | 0,054 | −0,746 | 0,193 | −0,607 |
| Prunus | 2 | 1,600 | 0,054 | −1,546 | 0,175 | −1,425 |
| Liquidambar | 2 | 0,300 | 0,054 | −0,246 | 0,199 | −0,101 |
| Quercus | 2 | 0,400 | 0,054 | −0,346 | 0,279 | −0,121 |
| Fraxinus | 2 | 1,600 | 0,054 | −1,546 | 0,172 | −1,428 |

Die Umrechnung von 16–18 cm Stammumfang mit `Durchmesser = Umfang / π`
ergibt rechnerisch 0,050930–0,057296 m. Der Mittelpunkt von 17 cm entspricht
0,054113 m. Der gelieferte gerundete Wert 0,054 m ist damit rechnerisch
nachvollziehbar. Die Erfassungshöhe des Umfangs und die Herkunft/Berechnung
der Katastermediane für R2 sind in der PDF nicht belegt.

### 3.2 Höhe, Krone und LAI unverändert erhalten

Die PDF erklärt diese Größen für passend. Folgende tatsächlich gespeicherten
Werte müssen deshalb **innerhalb der jeweiligen Variante** erhalten bleiben.
Höhe und Kronendurchmesser sind in Metern angegeben.

| Gattung | Anzahl | r1 Höhe / Krone / LAI | r2 Höhe / Krone / LAI |
| --- | ---: | --- | --- |
| Gleditsia | 6 | 5 / 1,5 / 0,91 | 6,5 / 5 / 1,25 |
| Tilia | 2 | 5 / 1,5 / 2,55 | 8 / 5 / 3,30 |
| Acer | 2 | 5 / 1,5 / 2,19 | 8 / 5 / 2,66 |
| Prunus | 2 | 5 / 1,5 / 1,84 | 7 / 5 / 2,35 |
| Liquidambar | 2 | 5 / 1,5 / 1,53 | 8 / 3,5 / 2 |
| Quercus | 2 | 5 / 1,5 / 1,36 | 8,5 / 5,5 / 2,06 |
| Fraxinus | 2 | 5 / 1,5 / 0,91 | 8 / 5 / 1,21 |

Die vorhandenen Baumpositionen ebenfalls je Variante erhalten. Einige
korrespondierende Punkte unterscheiden sich um wenige Dezimeter und die
Reihenfolge der Gleditsia-Maßnahmen ist unterschiedlich. Eine Zuordnung
zwischen r1 und r2 allein über denselben Listenindex wäre falsch. Für den
Umbau genügt es, die eindeutig ermittelten jeweils letzten 18 Pflanzobjekte
innerhalb ihres eigenen Rezeptes zu korrigieren und die Identität danach
nachzuweisen.

### 3.3 Bestands-Prunus

Im Paket stehen 14 Bestands-Prunus ohne expliziten Stammdurchmesser.
Alle sieben eingefrorenen Bauberichte bestätigen für sie 1,60 m.
Die zugeordneten Quell-fid sind
**5, 18, 19, 23, 25, 26, 30, 36, 38, 39, 42, 61, 67 und 88**.

Die Lieferung enthält keine Ersatzdurchmesser. Diese Position bleibt deshalb
fachlich offen. Vorgeschlagen wird eine objektbezogene Ergänzung aus einer
zugeordneten Erfassung. Die Werte 0,054 m oder 0,175 m der Neupflanzungen
sind für diese Bestandsbäume nicht automatisch geeignet.

### 3.4 Vier ausdrücklich genannte Bestandsbäume

Alle vier Objekte sind über Quell-fid, räumlichen Treffer und
PLANT3D-Kennung eindeutig identifiziert. Die folgenden bisherigen Werte sind
Paketwerte und in den eingefrorenen Berichten bestätigt.
Krone bezeichnet den Kronendurchmesser. Diese Bedeutung des Feldes
`est-diameter` ist vor der Übernahme als neue Erfassungsgrundlage abschließend
zu bestätigen.

| fid | Quellkennung | tatsächliche Gattung | Höhe bisher → geliefert | Δ Höhe m | Krone bisher → geliefert | Δ Krone m | zusätzliche Korrektur |
| --- | --- | --- | --- | ---: | --- | ---: | --- |
| 2 | `01SMDS` | Default | 5 → 9 | +4 | 3 → 10 | +7 | Explizit Magnolia zuordnen, nicht nur den Namen ändern |
| 85 | `0000C4` | Picea | 18 → 9 | −9 | 11 → 3 | −8 | Neue Maße nur an fid 85, andere Picea gesondert prüfen |
| 7 | `030450` | Fagus | 24,46530 → 19 | −5,46530 | 21,04004 → 12 | −9,04004 | Auf Betula ändern, gemeint ist Betula pendula |
| 33 | `010430` | Juglans | 4,75084 → 15 | +10,24916 | 2,77134 → 16 | +13,22866 | Neue Maße nur an fid 33 |

Die PDF-Angaben 24,5/21 und 4,8/2,8 sind gerundete Darstellungen.
Das ändert den Befund nicht, ist aber für eine exakte Änderungsliste relevant.
Magnolia ist zusätzlich zur Geometrie falsch als Default repräsentiert.

Die Gattungskorrekturen dürfen keine unbemerkten weiteren Änderungen
verursachen. Die eingefrorene Fagus-Auflösung hat Stamm 0,50 m, LAI 3,10 und
Form 1. Die registrierten Betula-Vorgaben enthalten Stamm 0,30 m und LAI 3,00.
Die PDF bestimmt dafür keine Sollwerte. Beim Umbau sind diese abhängigen
Größen ausdrücklich zu entscheiden oder als vorläufig erhaltene Werte zu
kennzeichnen. Entsprechendes gilt beim Wechsel von Default zu Magnolia
für fid 2. Explizite Höhe und Krone verhindern einen erneuten Rückfall auf
Gattungsgrößen.

### 3.5 Haspelstraße und weitere Geometrieabweichungen

Der Hinweis auf zu kleine Randkronen ist nicht durch die vier Einzelkorrekturen
erledigt. Die Prüfung umfasst deshalb zusätzlich alle 87 Bestandsbäume in
Anhang A. Gegenüber den gespeicherten Schätzfeldern weichen bei einer rein
beschreibenden Schwelle von 0,05 m **81 Höhen und 82 Kronendurchmesser** ab.
Diese Schwelle dient dem Vergleich und ist keine Messgenauigkeit.

Von 20 Robinia haben 17 kleinere Modellkronen als im Quellfeld, von
14 Prunus 12 und von 28 Default-Bäumen 23. Auffällig ist auch Picea fid 59
mit 18/11 m im Modell gegenüber 6/3 m in der Quelle. Diese Unterschiede
zeigen den Umfang der verwendeten Typisierung. Eine automatische Übernahme
aller Schätzwerte ist damit nicht beschlossen.

Die freigegebene Baumebene enthält keine eindeutige Straßenzuordnung. Welche
Teilmenge genau die PDF mit „Haspelstraßenbäume südlich der Kreuzung“ meint,
bleibt anhand einer räumlichen Abgrenzung zu bestätigen. Anhang A ermöglicht
die Auswahl über fid. Danach sind eine korrigierte Randbaumvariante und ein
Vergleich bei gleichem Wetter/Raster sinnvoll. Ein fehlender Einfluss auf
Schatten, Strahlung oder Strömung im Kreuzungsbereich wird hier nicht behauptet.

## 4. Albedo – sämtliche zwölf Positionen

Flächenzahlen sind belegte Zellen innerhalb des Pakets ohne Gebäude. Bei
1 m Zellgröße entspricht eine Zelle 1 m². r1 und r2 haben dieselben
Materialmasken. Die zehn Basiswerte sind auch in den Static Drivern bestätigt.
Die beiden neuen Granitwerte stammen aus dem Nachspielen von r1/r2 und dem
aktuellen Bodenfeldbau.

| Material | Code | Basisfläche m² | Fläche r1/r2 m² | bisherige Albedo | weitere Werte laut PDF | Befund und Vorschlag |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Asphaltstraße | 104 | 5965 | 4332 | 0,08 | DB 0,12 oder 0,10, Literatur 0,13 | Gegen 0,13 Δ +0,05. Auswahl laut PDF offen. 0,13 als Projektkandidat vorschlagen. |
| Basaltpflaster | 105 | 2082 | 7 | 0,30 | DB 0,20 oder 0,35, Literatur sehr dunkler Basalt 0,12 | Gegen 0,12 Δ −0,18. Dunklen Basalt örtlich bestätigen, 0,12 als Kandidaten vorsehen. |
| Granit Fahrbahn, grau-rot-bunt | 16 | 0 | 3033 | 0,22 | DB 0,35, Literatur 0,30 oder 0,28 | Gegen 0,28 Δ +0,06, gegen 0,30 +0,08. 0,28 als vorläufigen Arbeitskandidaten vorschlagen, Alternative 0,30 erhalten. |
| Granit Parktasche, rot | 17 | 0 | 456 | 0,22 | DB 0,35, Literatur 0,22 | Gelieferte Literaturangabe und Modell stimmen überein. 0,22 beibehalten. |
| Betonpflaster grau | 103 | 3644 | 3567 | 0,25 | DB 0,30 | Δ +0,05. Eine Vertauschung ist nicht nachgewiesen. Zuordnung prüfen, 0,30 als Alternative. |
| Betonbelag, verschmutzt | 102 | 3502 | 3502 | 0,35 | DB 0,25 | Δ −0,10. Gemeinsam mit Code 103 prüfen, 0,25 als Alternative. |
| Betonpflaster hell | 120 | 985 | 945 | 0,42 | DB 0,50 | Δ +0,08. Laut PDF offen und nachrangig, 0,42 vorläufig erhalten. |
| Wassergebundene Decke | 115 | 591 | 591 | 0,12 | DB 0,42 | Δ +0,30. Deutliche Differenz, 0,42 als zu belegenden Kandidaten vorsehen. |
| Durchlässiges Parkplatzpflaster | 111 | 438 | 438 | 0,25 | DB 0,30 | Δ +0,05. Laut PDF offen und nachrangig, 0,25 vorläufig erhalten. |
| Granitpflaster Einzelsteine Bestand | 113 | 360 | 360 | 0,40 | DB 0,35 | Δ −0,05. Laut PDF offen und nachrangig, 0,40 vorläufig erhalten. |
| Heller Schotter/Kies | 110 | 82 | 82 | 0,12 | DB 0,50 | Δ +0,38. Größte Albedodifferenz der Liste. 0,50 als zu belegenden Kandidaten vorsehen. |
| Natursteinpflaster rot, versiegelt | 106 | 59 | 59 | 0,37 | DB 0,45, Anpassung an rote Parktasche | Gelieferten Anpassungsvorschlag 0,22 vorsehen, Δ −0,15. |

„DB“ bezeichnet in dieser Tabelle ausschließlich die ENVI-met-Angabe in der
PDF. Sie ist kein neu geprüfter Messwert der örtlichen Oberfläche. Ebenso
sind 0,28 oder 0,30 für die Granitfahrbahn Alternativen, kein bereits
beschlossener Wert.

### 4.1 Zuordnungen und fachliche Grenzen

Die heutigen Betonwerte sind getrennt begründet. Code 103 verweist in der
Materialdatenbank auf eine PALM-Pflastersteinklasse, Code 102 auf eine
PALM-Betonklasse. Ein technischer Tausch der beiden Projektzuordnungen wurde
nicht gefunden. Ob diese Klassen den örtlichen Oberflächen entsprechen,
ist eine fachliche Frage. Ein einfaches Vertauschen der Zahlen würde den
PDF-Wert 0,30 für graues Pflaster zudem nicht herstellen.

Die Materialdatenbank weist den Basaltwert 0,30 als Klassenschätzung aus.
Der rote Natursteinwert 0,37 verweist auf Sandsteinproben. Die generischen
Kieswerte begründen ebenfalls keine örtliche helle Oberfläche. Die Lieferung
stellt diese Materialübertragungen zu Recht zur Prüfung, enthält aber nicht
alle dafür nötigen Primärbelege.

Die Codes 110, 111 und 115 sind im aktuellen Paket als `vegetation`
klassifiziert und enthalten natürliche Bodenparameter. Sie dürfen bei einer
reinen Albedokorrektur nicht nebenbei zu versiegelten `pavement`-Flächen
werden. Das betrifft insbesondere Wasserhaushalt und Verdunstungsbehandlung.
Die zwei neuen Granitbeläge und das Bestandspflaster bleiben getrennte
Materialien. Die in der PDF mehrfach genannte ENVI-met-ID `0200GS` darf diese
unterschiedlichen Flächen nicht versehentlich zusammenführen.

Seit 07.12.2026 ist die gemeinsame Materialdatenbank die führende Quelle der
Materialwerte, siehe [ADR 0006, Entscheidung 9](../adr/0006-palm-konfiguration-und-ausgabekatalog.md).
Die Lieferung begründet keine pauschale Rückkehr zu ENVI-met-DB-Werten.
Neue Projektwerte benötigen nachvollziehbare Belege oder eine ausdrückliche
Kennzeichnung als Projektannahme.

## 5. Bodenprofile – jede gelieferte Schichtfolge

### 5.1 Vorhandenes PALM-Gitter

| Schicht von oben | Bereich cm | Dicke cm | Ziel mit 7 cm Deckmaterial | Ziel mit 13 cm Deckmaterial |
| --- | --- | ---: | --- | --- |
| 1 | 0–1 | 1 | Deckmaterial | Deckmaterial |
| 2 | 1–3 | 2 | Deckmaterial | Deckmaterial |
| 3 | 3–7 | 4 | Deckmaterial | Deckmaterial |
| 4 | 7–13 | 6 | Tragschicht | Deckmaterial |
| 5 | 13–27 | 14 | Tragschicht | Tragschicht |
| 6 | 27–53 | 26 | Tragschicht | Tragschicht |
| 7 | 53–107 | 54 | Boden Typ 2 | Boden Typ 2 |
| 8 | 107–293 | 186 | Boden Typ 2 | Boden Typ 2 |

Die Grenztiefen stimmen exakt mit dem heutigen Materialbestand und dem
PALM-Feldbau überein. Die Klammerzahlen der PDF entsprechen der Anzahl der
Schichten. Eine Änderung des vertikalen Bodengitters ist nicht erforderlich.

### 5.2 Tatsächlich wirksamer Aufbau gegen Lieferung

Bei Code 103, 104, 105 und 113 ist die folgende bisherige Schichtfolge auch
in den vier verfügbaren Static Drivern bestätigt. Code 16 und 17 sind im
Nachspielen der beiden Varianten geprüft.

| Profil | bisher wirksam | Vorgabe aus der PDF | notwendige Änderung |
| --- | --- | --- | --- |
| Asphaltstraße, 104 | Asphalt in Schichten 1–5, 0–27 cm. Darunter natürlicher Boden. Keine gesonderte Tragschicht. | Asphalt 0–7 cm, Tragschicht 7–53 cm, Typ 2 darunter | Schichten 4–5 von Asphalt auf Tragschicht, Schicht 6 von Boden auf Tragschicht |
| Basaltpflaster, 105 | Basalt in Schichten 1–3, 0–7 cm. Darunter natürlicher Boden. | Basalt 0–7 cm, Tragschicht 7–53 cm, Typ 2 darunter | Deckschicht passt bereits. Schichten 4–6 auf Tragschicht |
| Granit Fahrbahn, 16 | Generischer PALM-Pflasteraufbau Typ 5, feste Schichten 1–7 bis 107 cm. Kein eigener Granitaufbau. | Granit 0–13 cm, Tragschicht 13–53 cm, Typ 2 darunter | Eigene Granitwerte in 1–4, Tragschicht in 5–6, natürliche Bodenschicht 7 wiederherstellen |
| Granit Parktasche, 17 | Derselbe generische Aufbau Typ 5 bis 107 cm wie Code 16 | Granit 0–7 cm, Tragschicht 7–53 cm, Typ 2 darunter | Granit in 1–3, Tragschicht in 4–6, natürliche Bodenschicht 7 wiederherstellen |
| Betonpflaster grau, 103 | Beton in Schichten 1–2 bis 3 cm. Schicht 3 bereits natürliches Bodenmaterial. | Beton 0–7 cm, Tragschicht 7–53 cm, Typ 2 darunter | Schicht 3 auf Beton, Schichten 4–6 auf Tragschicht |
| Granitpflaster Einzelsteine Bestand, 113 | Granit in 1–2. In Schicht 3 thermischer Mischwert. Darunter ab 7 cm natürlicher Boden. | Granit 0–7 cm, Tragschicht 7–53 cm, Typ 2 darunter | Schicht 3 auf reinen Granitwert, Schichten 4–6 auf Tragschicht |

Der bisherige Mischwert in Code 113, Schicht 3, ist
λ = 1,892957746 W/(m K) und ρc = 2.400.000 J/(m³ K).
Er stammt aus der Überlappungsreduktion des ENVI-met-Profils. Ein neuer Aufbau
muss den Zielwert für die ganze PALM-Schicht festlegen. Ein unverändert
wiederholter Import der alten Ausgangsliste würde die gewünschte Korrektur
nicht herstellen.

Die PDF enthält für die übrigen sechs Albedopositionen keinen neuen
Schichtaufbau. Deren Profile sollen bei dieser Umstellung erhalten bleiben.

### 5.3 Thermische Zahlen der bisherigen Profile

Zellwerte aus dem tatsächlich erzeugten Bodenfeldbau. λ in W/(m K),
ρc in Millionen J/(m³ K). „Boden“ bedeutet hier keine feste Belagslage.

| PALM-Schicht | Asphalt 104 λ / ρc | Basalt 105 λ / ρc | Beton grau 103 λ / ρc | Granit Bestand 113 λ / ρc | neuer Granit 16 und 17 bisher λ / ρc |
| --- | --- | --- | --- | --- | --- |
| 1 | 0,82 / 1,94 | 3,5 / 2,85 | 1,65 / 2,2 | 2,8 / 2,6 | 2,19 / 2,25 |
| 2 | 0,82 / 1,94 | 3,5 / 2,85 | 1,65 / 2,2 | 2,8 / 2,6 | 2,19 / 2,25 |
| 3 | 0,82 / 1,94 | 3,5 / 2,85 | Boden | 1,892958 / 2,4 | 2,19 / 2,25 |
| 4 | 0,82 / 1,94 | Boden | Boden | Boden | 2,19 / 2 |
| 5 | 0,82 / 1,94 | Boden | Boden | Boden | 2,1 / 2 |
| 6 | Boden | Boden | Boden | Boden | 0,4 / 1,4 |
| 7 | Boden | Boden | Boden | Boden | 0,4 / 1,4 |
| 8 | Boden | Boden | Boden | Boden | Boden |

### 5.4 Konkreter Stoffwertvorschlag und fehlende Festlegungen

Die PDF liefert Dicken und Materialnamen, aber keine neuen Wärmeleitfähigkeiten
oder Wärmekapazitäten. Für einen prüfbaren Umbauvorschlag lassen sich die
passenden bestehenden Stoffdefinitionen wiederverwenden.

| Stoff | vorhandene Datenbankdefinition | λ W/(m K) | ρc J/(m³ K) | Vorschlag |
| --- | --- | ---: | ---: | --- |
| Asphalt | `boden:asphalt_with_basalt` | 0,82 | 1.940.000 | Bestehende Werte erhalten, auf Deckschichten begrenzen |
| Basalt | `boden:basalt` | 3,50 | 2.850.000 | Bestehende Werte erhalten |
| Granit | `boden:granite` | 2,80 | 2.600.000 | Für die drei getrennten Granitprofile verwenden |
| Beton | `boden:cement_concrete` | 1,65 | 2.200.000 | Bestehenden passenden Betonwert erhalten, Eignung für örtliche Steine bestätigen |
| Tragschicht | `boden:mineral_concrete` | 0,96 | 1.800.000 | Vorhandene Näherung für ungebundenes Mineralgemisch als Kandidaten vorschlagen |

Insbesondere die Tragschicht bleibt eine **zu bestätigende Annahme**.
Die PDF legt weder deren Materialzusammensetzung noch Feuchte oder
Verdichtung fest. Die vorhandenen Literaturverweise in der Datenbank wurden
hier nicht durch eine neue Sichtung aller Primärquellen ersetzt.

Wird die Tragschicht wie in der erprobten Umsetzung als feste
`pavement_subsurface_pars`-Lage modelliert, erhält sie dort thermische Größen.
Ob dies die gewünschte hydraulische Behandlung einer ungebundenen
Tragschicht hinreichend abbildet, muss vor einer weitergehenden Aussage zum
Wasserhaushalt geklärt werden. Die Lieferung enthält hierfür keine
hydraulischen Zielwerte.

Ab 53 cm lautet das Ziel natürlicher PALM-Boden Typ 2. Für die bestehenden
Codes 103, 104, 105 und 113 entsprechen die letzten beiden natürlichen
Schichten bereits dessen registrierten Parametern. Bei den neuen Granitcodes
ist zwar `soil_type=2` gesetzt, aber Schicht 7 bisher noch eine feste
Pflasterlage. Die Typnummer allein belegt deshalb nicht die gewünschte
Unterbodengrenze.

Die explizite PALM-Typ-2-Zuordnung für die Zielschichten 7 und 8 lautet

| Parameter | Wert | Einheit |
| --- | ---: | --- |
| van-Genuchten α | 3,14 | 1/m |
| van-Genuchten l | −2,342 | 1 |
| van-Genuchten n | 1,28 | 1 |
| hydraulische Leitfähigkeit | 1,16 × 10⁻⁶ | m/s |
| gesättigter Wassergehalt | 0,439 | m³/m³ |
| Feldkapazität | 0,347 | m³/m³ |
| Welkepunkt | 0,151 | m³/m³ |
| Restwassergehalt | 0,010 | m³/m³ |

## 6. Umbauvorschlag mit vorhandenen technischen Möglichkeiten

### 6.1 Getrennter neuer Modellstand

Vorhandene Modelle und Ergebnisse erhalten. Einen neuen nachvollziehbaren
Datenstand für Basis, r1 und r2 anlegen. Die gelieferte PDF samt Prüfsumme,
die Änderungstabelle und ergänzende Quellen gehören in dessen Herkunft.
Fachlich ausgewählte neue Werte zuerst in `DECISIONS.md` festhalten.
Dieser Bericht selbst beschließt die offenen Kandidaten nicht.

Im neuen Basismodell die vier identifizierten Bäume korrigieren. Für die 14
Prunus und die noch räumlich abzugrenzenden Haspelstraßenbäume entweder
belegte Einzelwerte ergänzen oder die verbleibende Annahme ausdrücklich
kenntlich machen. Beide Planungsvarianten erhalten denselben korrigierten
Bestand. Die schon unterschiedlichen Neupflanzungsmaße bleiben je Variante
bestehen und bekommen die jeweils gelieferten Stammwerte.

### 6.2 Materialien gezielt im Projekt aufbauen

Albedo und Profilstruktur getrennt behandeln. Beschlossene neue Stoffwerte
und Albedoannahmen als eindeutige projektbezogene Definitionen in der
Materialdatenbank führen. Im kontrollierten Umbau die daraus aufgelösten Werte
mit ihren Belegen ins Paket übernehmen. Ein neuer Datenbankeintrag wird vom
bisherigen Fallbau nicht automatisch dem Projekt zugewiesen. Die Zuordnung
muss im Umbauschritt ausdrücklich erfolgen. Allgemeine Katalog- oder
Gattungsvorgaben bleiben für andere Projekte erhalten.

Bestehende Projektmaterialien 102–121 nur im neuen Datenstand gezielt verändern. Für die neuen
Granitmaterialien freie Projektcodes verwenden, beispielsweise **122 für
Fahrbahn und 123 für Parktasche**. Diese Codes sind im geprüften Paket frei.
Sie sind Vorschläge, keine bereits geänderten Daten.

Der aktuelle Paketprüfer **verweigert Projektmaterialien mit den Katalogcodes
16 und 17** wegen der Überschneidung. Einfach `materialien.boden["16"]` mit
einem eigenen Granitprofil zu ergänzen ist deshalb kein funktionierender
Umbauweg. Ein ausgeführter Gegenversuch bestätigt die Sperre. Eine
Arbeitskopie mit freiem Projektcode 122 hat die gewünschte Albedo 0,28 im
Bodenfeldbau korrekt übertragen.

Der bestehende Belagsmaßnahmencode löst Materialnamen über den allgemeinen
Katalog auf. Er kann die vorgeschlagenen freien Projektmaterialnamen noch
nicht einfach als Ersatz für `granit_fahrbahn` und `granit_parktasche`
ansprechen. Zwei konkrete Umsetzungswege sind möglich.

1. **Zuerst ohne Änderung des Rechenkerns.** Basis und beide Varianten mit
   ihren vorhandenen Rezepten auflösen. In einer neuen Paketfassung je
   Modellzustand die belegten Masken für Code 16 und 17 auf freie Projektcodes
   122 und 123 übertragen und die sechs neuen Profile vollständig speichern.
   Die aufgelösten Pakete sind danach die Eingaben neuer Fälle. Die alten
   Belagsmaßnahmen dürfen darauf nicht erneut angewendet werden, weil sie
   sonst wieder die Katalogcodes setzen. Originalrezepte und Zuordnung der
   Korrekturen bleiben als Herkunft erhalten.
2. **Für die weitere interaktive Bearbeitung.** Die Belagsauswahl und
   Namensauflösung um projektbezogene Materialien erweitern. Paketprüfung,
   Szenariomaßnahmen, Oberfläche, Export und Herkunft müssen dieselben
   Definitionen verwenden. Dabei i18n für neue sichtbare Materialnamen und
   Meldungen vorsehen. Dieser Weg erfordert einen gesonderten kleinen
   Softwareumbau und zugehörige Tests.

Für einen zeitnahen fachlichen Vergleich ist Weg 1 ausreichend. Wenn die
Modelle danach regelmäßig im Kartenfenster weiterbearbeitet werden sollen,
ist Weg 2 zweckmäßig. Ein vollständiger neuer Materialeditor oder eine
Änderung der PALM-Physik ist für die gelieferten Zielprofile nicht nötig.

### 6.3 Baumparameter und Kronenfelder

Das konkrete Liebigpaket enthält **keine vorab gespeicherten**
`kronen_lad`-/`kronen_bad`-Volumen. Es verwendet die 87 Einzelbäume. Die
Parametrisierung ist deshalb direkt an den Einzelbäumen und Maßnahmen
korrigierbar. Der in der Vorprüfung angesprochene Sonderfall gespeicherter
Kronenvolumen ist für dieses Paket nicht vorhanden.

[`palm_baum.aufgeloest`](../../core/klimacheck_core/palm_baum.py) bevorzugt
explizite Einzelwerte vor belegten Bibliothekswerten und danach
`palm_csd`-Vorgaben. Der Stammdurchmesser wird als `trunk_diameter` an den
Generator übergeben. Er gehört deshalb an den jeweiligen Baum, nicht als
pauschaler neuer Wert in die gesamte Gattungstabelle.

Für neue Fälle müssen LAD und BAD mit den korrigierten Einzelwerten neu
gebaut werden. Die vorhandenen eingefrorenen Eingaben werden dadurch nicht
aktualisiert. Für die zwei Basisfälle `_1` und `_3` sind deren derzeitige
Static Driver einschließlich LAD/BAD bytegleich. Das ist ein belegter
Ausgangsstand, keine Aussage über den künftigen Einfluss der Stammkorrektur.

### 6.4 Prüfbare Abnahme vor längeren Rechnungen

1. Für jeden Zielbaum eine Änderungsliste mit Quell-fid beziehungsweise
   Variantenkennung und Maßnahmenindex führen. Alte/neue Gattung, Maße,
   Stamm, LAI, Form und Herkunft ausweisen.
2. Für alle 18 Neupflanzungen je Variante unveränderte Höhe, Krone, LAI und
   Position nachweisen. Die vollständige Reihenfolge der 210 Maßnahmen
   berücksichtigen. Keine Doppelbäume aus früheren Pflanzmaßnahmen behalten.
3. Vier Bestandsgeometrien und die zwei Gattungszuordnungen kontrollieren.
   Unbeabsichtigte Änderungen von LAI, Form oder Stamm bei der Umbenennung
   verhindern beziehungsweise ausdrücklich entscheiden.
4. Alle zwölf Albedopositionen zellweise prüfen. Die vier ausgetauschten
   thermischen Materialarten und die Tragschicht an allen sechs Profilen
   prüfen. Schichten 1–6 sind entsprechend dem jeweiligen Ziel belegt,
   Schichten 7–8 natürlicher Typ 2. Alle übrigen Profile und die Flächenarten
   der durchlässigen Materialien bleiben gleich.
5. Neu gebaute LAD-/BAD-Felder auf endliche, nicht negative Werte,
   Gebäudeüberschneidungen und räumlich passende Änderungen prüfen. Die
   Auswirkung der kleinen neuen Stämme auf das rasterisierte BAD untersuchen.
   Ein unverändertes Feld trotz geänderter Eingabe ist weder automatisch ein
   Fehler noch ein ausreichender Wirksamkeitsnachweis.
6. Gebäude, Raster, Drehung, Kern, Wetter, Modellparameter und
   Auswertezeitraum zwischen Vergleichsfällen gleich halten. Das bisherige
   gemeinsame `h_max` ist 25 m, die höchste Gebäudezelle 21 m. Nach
   Baumkorrekturen die gemeinsame Domain-/Pufferfestlegung erneut prüfen.
7. Zunächst einen kurzen PALM-Test mit den neuen Feldern durchführen.
   Anschließend Basis/r1/r2 unter denselben Randbedingungen ausreichend lang
   rechnen und auswerten. Weil r1/r2 verschiedene Kronen und LAI haben,
   Ergebnisse als Vergleich dieser vollständigen Modellzustände interpretieren.
   Für den isolierten Stammstärkeneffekt zusätzliche kontrollierte Paare mit
   ansonsten identischer Vegetation anlegen.

Eine technisch angenommene Eingabedatei oder ein erfolgreicher Kurzlauf ist
keine empirische Validierung. Die Haspelstraßenfrage benötigt zusätzlich den
räumlich eindeutig definierten Randbaumvergleich.

## 7. Ausgeführte Prüfungen und noch offene fachliche Eingaben

Am 09.12.2026 wurden auf der oben genannten Codebasis ausgeführt

- Zuordnung aller 87 Basisbäume zu den Erfassungsobjekten, mit getrenntem
  Nachweis des zusätzlichen Quellpunkts fid 13,
- Nachspielen sämtlicher 210 Maßnahmen je Variante im Arbeitsspeicher,
  Prüfung der erhaltenen 87 Bestands- und 18 neuen Bäume,
- Prüfung der vollständigen Basisbaumparameter in sieben eingefrorenen
  Bauberichten,
- zellweiser Vergleich der sechs genannten Bodenfelder in vier Static
  Drivern, einschließlich Pufferzuordnung und Gebäudeabgleich,
- synthetische Darstellung aller sechs Zielprofile mit dem bestehenden
  `pids_felder`-Pfad, Prüfung der Tiefengrenzen, Deck-/Traglagen und
  natürlichen Schichten darunter,
- Gegenprobe der unzulässigen Katalogcodeüberschneidung und erfolgreiche
  Übertragung einer eigenen Albedo mit freiem Projektcode.

Beim Nachspielen der Varianten wurden die für Entfernungstreffer benötigten
Baumgrößen aus der registrierten Materialdatenbank bereitgestellt. Beim
Bodenfeldbau wurde die Erzeugung neuer Baumfelder ausdrücklich ausgelassen.
Dadurch wurde kein Zugriff auf den externen `palm_csd`-Quellbaum benötigt.
Die Aussagen zu neuen Baumfeldern müssen beim tatsächlichen Neubau noch
geprüft werden.

Offen für die fachliche Festlegung bleiben

- Ersatz-Stammdurchmesser der 14 Bestands-Prunus,
- genaue Abgrenzung und Zielmaße der betroffenen Haspelstraßenbäume,
- Primärbelege und endgültige Auswahl der als offen bezeichneten Albedos,
- Herkunft und Berechnung der R2-Katastermediane,
- Stoffdefinition und gegebenenfalls hydraulische Bedeutung der Tragschicht,
- abhängige Stamm-/LAI-/Formparameter bei den beiden Gattungskorrekturen.

Für diese Punkte liefert die PDF keinen vollständigen eindeutigen Sollsatz.
Der Befund „nicht festgelegt“ ist daher ein Ergebnis des Abgleichs. Die
aufgelisteten technischen Modellabweichungen können unabhängig davon gezielt
vorbereitet und nach Auswahl der betreffenden Werte umgesetzt werden.

## Anhang A – vollständiger Bestandsbaumvergleich

Alle 87 Modellbäume. H und K in Metern, K als Kronendurchmesser. Links stehen
die gespeicherten Schätzfelder des GeoPackages, rechts die tatsächlichen
Paketwerte, die mit den eingefrorenen Berichten übereinstimmen. Stamm, LAI und Form sind
die eingefrorenen aufgelösten Werte. Form bezeichnet den PALM-Kronenformcode. Diese Tabelle zeigt auch außerhalb der vier
PDF-Beispiele bestehende Typisierungsabweichungen und ist keine pauschale
Anweisung, alle Quellschätzungen zu übernehmen.

| fid | Erfassungsbezeichnung | Modellgattung | H Erfassung → Modell | K Erfassung → Modell | Stamm Modell m | LAI Modell | Form |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| 1 | black_locust_robinia_peseudoacacia | Robinia | 11 → 14,03491 | 10 → 10,78291 | 0,5 | 3,84 | 1 |
| 2 | magnolia | Default | 9 → 5 | 10 → 3 | 0,35 | 3 | 1 |
| 3 | hazel_corylus_colurna | Corylus | 7 → 10,13217 | 7 → 5,62835 | 0,4 | 3,05 | 1 |
| 4 | lilac_syringa | Default | 4 → 5 | 4 → 3 | 0,35 | 3 | 1 |
| 5 | cherry_prunus_avium | Prunus | 5 → 7,37641 | 5 → 3,52162 | 1,6 | 2,72 | 1 |
| 6 | douglas_fir_pseudotsuga | Default | 25 → 25 | 13 → 11 | 0,35 | 3 | 3 |
| 7 | beech_petula_pendula | Fagus | 19 → 24,4653 | 12 → 21,04004 | 0,5 | 3,1 | 1 |
| 8 | yew_taxus_baccata | Default | 11 → 15 | 7 → 7 | 0,35 | 3 | 3 |
| 9 | yew_taxus_baccata | Default | 11 → 15 | 6 → 7 | 0,35 | 3 | 3 |
| 10 | maple_acer_campestre | Acer | 12 → 10,81628 | 10 → 5,43172 | 0,8 | 3,03 | 1 |
| 11 | hazel_corylus_colurna | Corylus | 10 → 10,13217 | 10 → 5,62835 | 0,4 | 3,05 | 1 |
| 12 | hazel_corylus_colurna | Corylus | 11 → 10,13217 | 6 → 5,62835 | 0,4 | 3,05 | 1 |
| 14 | indet | Default | 15 → 15 | 11 → 11 | 0,35 | 3 | 1 |
| 15 | linden_tilia_cordata | Tilia | 17 → 18,52453 | 10 → 12,06763 | 0,7 | 3,64 | 1 |
| 16 | linden_tilia_cordata | Tilia | 18 → 18,52453 | 8 → 12,06763 | 0,7 | 3,64 | 1 |
| 17 | linden_tilia_cordata | Tilia | 13 → 11,36818 | 7 → 7,00349 | 0,7 | 3,64 | 1 |
| 18 | cherry_prunus_avium | Prunus | 10 → 12,47453 | 7 → 7,95687 | 1,6 | 2,72 | 1 |
| 19 | cherry_prunus_avium | Prunus | 8 → 7,37641 | 7 → 3,52162 | 1,6 | 2,72 | 1 |
| 20 | black_locust_robinia_pseudoacacia | Robinia | 7 → 7,31262 | 7 → 2,81474 | 0,5 | 3,84 | 1 |
| 21 | black_locust_robinia_pseudoacacia | Robinia | 7 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 22 | marple_acer_spec | Acer | 13 → 10,81628 | 12 → 5,43172 | 0,8 | 3,03 | 1 |
| 23 | cherry_prunus_avium | Prunus | 11 → 12,47453 | 9 → 7,95687 | 1,6 | 2,72 | 1 |
| 24 | indet | Default | 8 → 5 | 7 → 3 | 0,35 | 3 | 1 |
| 25 | cherry_prunus_avium | Prunus | 13 → 12,47453 | 7 → 7,95687 | 1,6 | 2,72 | 1 |
| 26 | cherry_prunus_avium | Prunus | 8 → 7,37641 | 4 → 3,52162 | 1,6 | 2,72 | 1 |
| 27 | hazel_corylus_avellana | Default | 5 → 5 | 5 → 3 | 0,35 | 3 | 1 |
| 28 | apple_malus_domestica | Malus | 5 → 8,13775 | 5 → 7,1273 | 0,3 | 3 | 1 |
| 29 | hazel_corylus_colurna | Corylus | 7 → 10,13217 | 5 → 5,62835 | 0,4 | 3,05 | 1 |
| 30 | cherry_prunus_avium | Prunus | 6 → 7,37641 | 5 → 3,52162 | 1,6 | 2,72 | 1 |
| 31 | indet | Default | 7 → 5 | 7 → 3 | 0,35 | 3 | 1 |
| 32 | indet | Default | 6 → 5 | 8 → 3 | 0,35 | 3 | 1 |
| 33 | walnut_juglans_regia | Juglans | 15 → 4,75084 | 16 → 2,77134 | 0,5 | 3 | 1 |
| 34 | indet | Default | 14 → 15 | 12 → 11 | 0,35 | 3 | 1 |
| 35 | indet_abies_picea | Picea | 18 → 18 | 4 → 11 | 0,9 | 3 | 3 |
| 36 | prunus_spec | Prunus | 6 → 7,37641 | 5 → 3,52162 | 1,6 | 2,72 | 1 |
| 37 | conifer | Default | 8 → 5 | 3 → 3 | 0,35 | 3 | 3 |
| 38 | cherry_prunus_avium | Prunus | 7 → 7,37641 | 8 → 3,52162 | 1,6 | 2,72 | 1 |
| 39 | cherry_prunus_avium | Prunus | 9 → 7,37641 | 6 → 3,52162 | 1,6 | 2,72 | 1 |
| 40 | lilac_syringa_vulgaris | Default | 5 → 5 | 5 → 3 | 0,35 | 3 | 1 |
| 41 | yew_taxus_baccata | Default | 9 → 5 | 7 → 3 | 0,35 | 3 | 3 |
| 42 | laurel_prunus_laurocerasus | Prunus | 8 → 7,37641 | 6 → 3,52162 | 1,6 | 2,72 | 1 |
| 43 | black_locust_robinia_pseudoacacia | Robinia | 10 → 7,31262 | 9 → 2,81474 | 0,5 | 3,84 | 1 |
| 44 | black_locust_robinia_pseudoacacia | Robinia | 6 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 45 | black_locust_robinia_pseudoacacia | Robinia | 5 → 7,31262 | 4 → 2,81474 | 0,5 | 3,84 | 1 |
| 46 | black_locust_robinia_pseudoacacia | Robinia | 6 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 47 | black_locust_robinia_pseudoacacia | Robinia | 8 → 7,31262 | 10 → 2,81474 | 0,5 | 3,84 | 1 |
| 48 | black_locust_robinia_pseudoaca | Robinia | 5 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 49 | black_locust_robinia_pseudoacacia | Robinia | 7 → 7,31262 | 7 → 2,81474 | 0,5 | 3,84 | 1 |
| 50 | black_locust_robinia_pseudoacacia | Robinia | 7 → 7,31262 | 7 → 2,81474 | 0,5 | 3,84 | 1 |
| 51 | black_locust_robinia_pseudoacacia | Robinia | 8 → 7,31262 | 7 → 2,81474 | 0,5 | 3,84 | 1 |
| 52 | black_locust_robinia_pseudoacacia | Robinia | 6 → 7,31262 | 6 → 2,81474 | 0,5 | 3,84 | 1 |
| 53 | black_locust_robinia_pseudoacacia | Robinia | 6 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 54 | black_locust_robinia_pseudoacacia | Robinia | 5 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 55 | black_locust_robinia_pseudoacacia | Robinia | 4 → 7,31262 | 2 → 2,81474 | 0,5 | 3,84 | 1 |
| 56 | black_locust_robinia_pseudoacacia | Robinia | 6 → 7,31262 | 5 → 2,81474 | 0,5 | 3,84 | 1 |
| 57 | lilac_syringa_vulgaris | Default | 7 → 5 | 5 → 3 | 0,35 | 3 | 1 |
| 58 | black_locust_robinia_pseudoacacia | Robinia | 6 → 7,31262 | 3 → 2,81474 | 0,5 | 3,84 | 1 |
| 59 | indet_picea_abies | Picea | 6 → 18 | 3 → 11 | 0,9 | 3 | 3 |
| 60 | yew_taxus_baccata | Default | 7 → 5 | 5 → 3 | 0,35 | 3 | 3 |
| 61 | cherry_prunus_avium | Prunus | 6 → 7,37641 | 5 → 3,52162 | 1,6 | 2,72 | 1 |
| 62 | yew_taxus_baccata | Default | 6 → 5 | 4 → 3 | 0,35 | 3 | 3 |
| 63 | indet_abies | Default | 9 → 5 | 7 → 3 | 0,35 | 3 | 3 |
| 64 | black_locust_robinia_peseudoacacia | Robinia | 4 → 7,31262 | 3 → 2,81474 | 0,5 | 3,84 | 1 |
| 65 | black_locust_robinia_peseudoacacia | Robinia | 2 → 7,31262 | 2 → 2,81474 | 0,5 | 3,84 | 1 |
| 66 | salix_spec | Salix | 10 → 13,51618 | 9 → 10,15749 | 1,1 | 3 | 1 |
| 67 | cherry_prunus_avium | Prunus | 9 → 7,37641 | 5 → 3,52162 | 1,6 | 2,72 | 1 |
| 68 | salix_spec | Salix | 10 → 13,51618 | 7 → 10,15749 | 1,1 | 3 | 1 |
| 69 | willow_salix_spec | Salix | 10 → 13,51618 | 8 → 10,15749 | 1,1 | 3 | 1 |
| 70 | indet | Default | 10 → 5 | 8 → 3 | 0,35 | 3 | 1 |
| 71 | buxus_sempervirens | Default | 4 → 5 | 4 → 3 | 0,35 | 3 | 1 |
| 72 | buxus_sempervirens | Default | 4 → 5 | 4 → 3 | 0,35 | 3 | 1 |
| 73 | buxus_sempervirens | Default | 4 → 5 | 4 → 3 | 0,35 | 3 | 1 |
| 74 | buxus_sempervirens | Default | 4 → 5 | 4 → 3 | 0,35 | 3 | 1 |
| 75 | ficus_carica | Default | 5 → 5 | 5 → 3 | 0,35 | 3 | 1 |
| 76 | pear_pyrus_communis | Malus | 5 → 8,13775 | 6 → 7,1273 | 0,3 | 3 | 1 |
| 77 | apple_malus_domestica | Malus | 5 → 8,13775 | 4 → 7,1273 | 0,3 | 3 | 1 |
| 78 | apple_malus_domestica | Malus | 6 → 8,13775 | 6 → 7,1273 | 0,3 | 3 | 1 |
| 79 | conifer | Default | 4 → 5 | 3 → 3 | 0,35 | 3 | 3 |
| 80 | apple_malus_domestica | Malus | 5 → 8,13775 | 4 → 7,1273 | 0,3 | 3 | 1 |
| 81 | apple_malus_domestica | Malus | 5 → 8,13775 | 4 → 7,1273 | 0,3 | 3 | 1 |
| 82 | apple_malus_domestica | Malus | 5 → 8,13775 | 5 → 7,1273 | 0,3 | 3 | 1 |
| 83 | sambucus_nigra | Default | 6 → 5 | 5 → 3 | 0,35 | 3 | 1 |
| 84 | indet | Default | 6 → 5 | 6 → 3 | 0,35 | 3 | 1 |
| 85 | picea_abies | Picea | 9 → 18 | 3 → 11 | 0,9 | 3 | 3 |
| 86 | salix_matsudana | Salix | 6 → 6,36396 | 4 → 4,34513 | 1,1 | 3 | 1 |
| 87 | indet | Default | 6 → 5 | 4 → 3 | 0,35 | 3 | 1 |
| 88 | peach_prunus_persica | Prunus | 7 → 7,37641 | 4 → 3,52162 | 1,6 | 2,72 | 1 |

## Anhang B – Einzelobjekte der Neupflanzungen

Maßnahmenindex nullbasiert. Die Gattungen werden innerhalb der jeweiligen
Variante zugeordnet. Die unterschiedliche Reihenfolge verhindert die
Übertragung einer Baumidentität zwischen Varianten allein nach Tabellenzeile.
Alle hier aufgeführten Objekte sind nach dem Nachspielen genau einmal
vorhanden. Der einzutragende neue Stammwert stammt aus der gelieferten PDF.

| Variante | Maßnahmenindex | Gattung | Höhe m | Krone m | LAI | Stamm einzutragen m |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| r1 | 192 | Tilia | 5 | 1,5 | 2,55 | 0,054 |
| r1 | 193 | Tilia | 5 | 1,5 | 2,55 | 0,054 |
| r1 | 194 | Gleditsia | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 195 | Gleditsia | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 196 | Gleditsia | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 197 | Gleditsia | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 198 | Gleditsia | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 199 | Gleditsia | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 200 | Fraxinus | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 201 | Fraxinus | 5 | 1,5 | 0,91 | 0,054 |
| r1 | 202 | Liquidambar | 5 | 1,5 | 1,53 | 0,054 |
| r1 | 203 | Liquidambar | 5 | 1,5 | 1,53 | 0,054 |
| r1 | 204 | Quercus | 5 | 1,5 | 1,36 | 0,054 |
| r1 | 205 | Quercus | 5 | 1,5 | 1,36 | 0,054 |
| r1 | 206 | Acer | 5 | 1,5 | 2,19 | 0,054 |
| r1 | 207 | Acer | 5 | 1,5 | 2,19 | 0,054 |
| r1 | 208 | Prunus | 5 | 1,5 | 1,84 | 0,054 |
| r1 | 209 | Prunus | 5 | 1,5 | 1,84 | 0,054 |
| r2 | 192 | Tilia | 8 | 5 | 3,3 | 0,192 |
| r2 | 193 | Tilia | 8 | 5 | 3,3 | 0,192 |
| r2 | 194 | Gleditsia | 6,5 | 5 | 1,25 | 0,197 |
| r2 | 195 | Gleditsia | 6,5 | 5 | 1,25 | 0,197 |
| r2 | 196 | Gleditsia | 6,5 | 5 | 1,25 | 0,197 |
| r2 | 197 | Gleditsia | 6,5 | 5 | 1,25 | 0,197 |
| r2 | 198 | Gleditsia | 6,5 | 5 | 1,25 | 0,197 |
| r2 | 199 | Gleditsia | 6,5 | 5 | 1,25 | 0,197 |
| r2 | 200 | Fraxinus | 8 | 5 | 1,21 | 0,172 |
| r2 | 201 | Fraxinus | 8 | 5 | 1,21 | 0,172 |
| r2 | 202 | Liquidambar | 8 | 3,5 | 2 | 0,199 |
| r2 | 203 | Liquidambar | 8 | 3,5 | 2 | 0,199 |
| r2 | 204 | Quercus | 8,5 | 5,5 | 2,06 | 0,279 |
| r2 | 205 | Quercus | 8,5 | 5,5 | 2,06 | 0,279 |
| r2 | 206 | Acer | 8 | 5 | 2,66 | 0,193 |
| r2 | 207 | Acer | 8 | 5 | 2,66 | 0,193 |
| r2 | 208 | Prunus | 7 | 5 | 2,35 | 0,175 |
| r2 | 209 | Prunus | 7 | 5 | 2,35 | 0,175 |

## Anhang C – Prüfsummen der maßgeblichen Eingaben

Relative Projektpfade beziehen sich auf das Liebig-Datenprojekt, `jobs/` auf
den freigegebenen 0.2-Jobbestand. Die Eingangsdateien wurden nach der Prüfung
nochmals auf unveränderte Prüfsummen kontrolliert.

| Datei | SHA-256 |
| --- | --- |
| `paket/paket.json` | `bba661c81263ef605e1c639a4db349254aa51f6004ee8d8e547b9cbded1adce0` |
| `paket/pflanzen.json` | `28dd1b4f3fd35966c7460f29e65bf1346765489b96fcc39c680ff4ca25220a21` |
| `paket/materialien.json` | `b9ec489e2b6dfaa9e77b4b39416a48d678237d3f20dbc3919d14b3b84cc5c94e` |
| `paket/boden_code.tif` | `8fc37bebd310b1c130e462440e6ad3495ec749bc373fcc3c3d46232b4129ece3` |
| `varianten/r1.json` | `f50e575305ade959a8eff51cd7b3660f95beecbfe1685666c08372a6b845615b` |
| `varianten/r2.json` | `9738389fa7ad04e99cc7f9c33db4682c031a91244bd52e8cbeab6db7c50c91de` |
| `eingaben/base-liebieg-1m_v6_try_korrigiert.inx` | `cc8a1e017e6d0ab5661efc41b4de288c06930dc22d962dcaa1a7df71aba8a985` |
| `eingaben/historie/liebig_cleanup.gpkg` | `0db0bf21f873f97977a06dfa929c21b180c0e267433ca6e3bc14118f7ac70714` |
| `jobs/at_liebig_kliebig_sz1_standard_12071738/static` | `1b8a8b68fff10902bb6a40a221d21116f8b74eb81e2e20a0cd5d4ed242dc7f46` |
| `jobs/at_liebig_standard_12071706/static` | `756dbcac04402fdfdc01042cc3c6a0f3534d3e7e9495230730cca4ec928eaac4` |
| `jobs/kc_liebig_ist_v0_2_0_1/static` | `92e788223a4ffa68d9c93461ba5dfba1027ed79efa8411a398c1e4699a7124dd` |
| `jobs/kc_liebig_ist_v0_2_0_3/static` | `92e788223a4ffa68d9c93461ba5dfba1027ed79efa8411a398c1e4699a7124dd` |
