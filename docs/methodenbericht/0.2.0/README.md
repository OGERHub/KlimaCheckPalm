# Methodenbericht zu KlimaCheck 0.2.0

Redaktionelle Zusammenfassung des Releases vom 14.12.2026 auf Basis der
Release-Dokumentation im öffentlichen Commit `cf19aa0`.

- Deutsch. [PDF](KlimaCheck-0.2.0-Methodenbericht.pdf) · [Markdown](Bericht.de.md)
- English. [PDF](KlimaCheck-0.2.0-Methods-Report.pdf) · [Markdown](Bericht.md)

Beide Fassungen erläutern die Arbeit mit einem Standortpaket, den Rechenweg
mit PALM, den Lernpfad und die Nachrechnung aus gebündelten Eingaben.
Ein synthetisches Unterrichtsbeispiel illustriert die Schritte. Die
technischen Belege benennen den jeweiligen Prüfstand.

## PDF-Bau

Mit Pandoc, XeLaTeX und DejaVu-Schriften aus diesem Verzeichnis bauen.
`Bericht.md` führt im Kommentar `source-sha256` die Prüfsumme der
abgeglichenen deutschen Quelle. Die [Dateiliste mit Prüfsummen](SHA256SUMS)
identifiziert beide Markdown- und PDF-Dateien der abgelegten Fassung.

```bash
pandoc Bericht.de.md --pdf-engine=xelatex -o KlimaCheck-0.2.0-Methodenbericht.pdf
pandoc Bericht.md --pdf-engine=xelatex -o KlimaCheck-0.2.0-Methods-Report.pdf
```

Zur [Release-Notiz von 0.2.0](../../release-0.2.0.md) und zum
[Methodenbericht von 0.1.0](../README.md).
