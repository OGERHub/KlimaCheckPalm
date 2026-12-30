# Granit-Fahrbahn: geschätzte Albedo

Im aktuellen Katalog hat Granit-Fahrbahn (Code 16) die Albedo 0,28 als
Mittel aus G002 und G005. Granit-Parktasche (Code 17) verwendet 0,22 nach
G005. Die Materialdatenbank führt beide als literaturgestützte Projektwerte.
[Kotthaus et al. (2014)](../literatur/literatur.md#kotthaus2014).

## Historische Festlegung anhand der Fotos

Festlegung vom 17. November 2026 für das vom Projektleiter bereitgestellte Foto.
Die Referenzfläche beträgt laut Projektleiter 1 × 1 m. Sie bestimmt weder
Modellraster noch Schichtdicke. Der Ausschnitt zeigt ein Gemisch heller und dunkler
Steine mit dunklen Fugen; die Helligkeit des unkalibrierten Fotos ist keine
Breitband-Albedomessung.

- Katalogklasse `granit_fahrbahn`, Code 16; angezeigter Name „Granit-Fahrbahn“.
- Breitband-Albedo **0,22**, ausdrücklich eine Modellannahme für das Gemisch.
  Für einen Vergleich sind 0,18 und 0,28 mögliche alternative Annahmen, kein
  statistisch bestimmtes Unsicherheitsintervall.
- Basis ist die vorhandene PALM-Pflasterparametrisierung, `pavement_type=5`.
  Rauigkeit, Emissivität und thermische Schichten bleiben unverändert. Die im
  Repository hinterlegten Werte werden aus `pflaster` übernommen. Das ist eine
  dokumentierte Näherung, kein eigener PALM-Standardtyp „Granit“.
- Der bestehende Parameterweg schreibt `albedo_pars[0]=0.22` je belegter Zelle.
  Die Flächenklasse mittelt das Gemisch; einzelne Steine werden nicht aufgelöst.

Die [PALM-Typübersicht](../literatur/literatur.md#palm_pavement_types2510) unterscheidet
unter anderem `sett` (4), `paving_stones` (5) und `cobblestone` (6), aber keinen
eigenen Granittyp. Für Typ 5 liegt bereits ein vollständiger Parameterabzug im
Repository vor. Der externe lokale PALM-Quellbaum wurde für diese Ergänzung nicht
gelesen. Die online versuchten Rohquelltext- und HAL-Volltextabrufe waren nicht
zugänglich; daraus wurden keine neuen thermischen Kennwerte oder Messwerte übernommen.

Die GUI erhält die Klasse über den bestehenden Katalog, einschließlich
Admin-Materialauswahl. Eingeschränkte Unterrichtsprofile müssen den neuen Belag
wie bisher freigeben. Bestehende Profile, Projektflächen und Läufe werden nicht
automatisch geändert. Die sichtbare Kartenfarbe ist nur eine Darstellungshilfe.

## Granit-Parktasche

Für das zweite Foto wird die getrennte Klasse `granit_parktasche`, Code 17,
angezeigt als „Granit-Parktasche“, mit derselben geschätzten Albedo 0,22 angeboten.
Auch hier beträgt die Referenzfläche 1 × 1 m. Die unterschiedlichen Aufnahme- und
Beleuchtungsbedingungen erlauben keinen belastbaren Albedounterschied zur Fahrbahn.
Die übrigen Parameter bleiben ebenfalls beim vorhandenen PALM-Pflastertyp 5.
Die Trennung ermöglicht eine spätere unabhängige Anpassung anhand von Messwerten.
