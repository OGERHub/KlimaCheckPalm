# Webhilfe und Webdokumentation

Die Webdokumentation liegt unter `docs/web/<sprache>/`. Die deutschen Fassungen
unter `de/` liefern die Referenz für Übersetzungen. Übersetzungen verwenden
denselben Dateinamen im jeweiligen Sprachordner. Die Tabellen zeigen, welche
Dateien in die Oberfläche eingehen.

Für jede freigegebene Unterrichtssprache gilt derselbe Arbeitsablauf. Sprachkataloge, Dokumentstruktur
und Abnahme beschreibt [Sprache und Meldungen](../i18n/README.md).

## Webhilfe

| Abschnitt | Deutsch | English |
| --- | --- | --- |
| Kurzanleitung | [Kurzanleitung](de/kurzanleitung.md) | [Quick guide](en/kurzanleitung.md) |
| Ausführliche Anleitung | [Anleitung](de/anleitung.md) | [User manual](en/anleitung.md) |
| Eigene Arbeiten und Freigaben | [Betriebsanleitung](de/betriebsanleitung.md) | [Your work, references and results](en/betriebsanleitung.md) |
| Netzbetrieb | [Netzbetrieb](de/netzbetrieb.md) | [Network operation](en/netzbetrieb.md) |

## Eine Sprache ergänzen

1. Einen Sprachcode wählen, etwa `fr` oder `pt-BR`, und den
   [Sprachkatalog für die Weboberfläche ergänzen](../i18n/README.md).
   Navigation, Feldhilfe und Größenbeschreibungen kommen aus diesem Katalog.
2. Für die Webhilfe `docs/web/<sprache>/` anlegen. Die vier oben aufgeführten Dateien aus `de/`
   mit denselben Dateinamen übersetzen. Querverweise auf verfügbare Fassungen
   derselben Sprache richten. Befehle, Pfade, Werte, Zeitbezüge und Aussagegrenzen
   mit der deutschen Referenz abgleichen. Fehlt eine Markdown-Datei in der neuen
   Sprache, erscheint der betreffende Abschnitt auf Deutsch.
   Für die eigene Seite `/datenschutz` die Übersetzung als `datenschutz.md` im selben
   Ordner ablegen und die maßgebliche deutsche Fassung verlinken.
3. Vom Repository-Stamm das HTML mit `python3 web/hilfe_bauen.py` erzeugen.
   Mit der neuen Sprache unter `/hilfe` die Navigation, Abschnitte und Verweise
   öffnen. Der erzeugte Dateiname ist `hilfe.<sprache>.html`. Deutsch verwendet
   `hilfe.html`.

## Webhilfe auf Deutsch und Englisch gemeinsam pflegen

Bei Änderungen beide Fassungen im selben Änderungssatz aktualisieren.
Nach dem fachlichen Abgleich mit `sha256sum docs/web/de/<datei>.md` die
Prüfsumme im Kommentar `<!-- source-sha256: … -->` der englischen Datei
aktualisieren. Der Hilfebau meldet fehlende englische Quellen und abweichende
Prüfsummen vor dem Schreiben. Textänderungen erfolgen in Markdown oder im
Katalog. Anschließend das HTML neu erzeugen.

## Weitere Webdokumente

Diese Dateien liegen auf Deutsch vor. Für Übersetzungen gilt dieselbe Ordnerstruktur.

| Datei | Verwendung und Pflege |
| --- | --- |
| Impressum und Datenschutz | Der Hilfebau erzeugt neutrale Standardseiten auf [Deutsch](de/datenschutz.md) und [Englisch](en/datenschutz.md). Betreiber können über `KC_DATENSCHUTZ` eigene Seiten bereitstellen. Die ausgelieferten Sprachfassungen bestimmen die Fassung der Kenntnisnahme. |
| [Datenschutz-Prüfvermerk](de/datenschutz-pruefvermerk.md) | Historische Einordnung eines konkreten Betriebsmodells. Gilt für den dort beschriebenen Einsatz. |
| [Unterrichtsprofile](de/unterrichtsprofile.md) | Referenz für die Konfiguration von Profilen, Lernpfaden und Rechten. Die Bedienungs- und Konfigurationsabschnitte sind für englischsprachige Lehrende und Administratoren relevant. |
| [Zugangsmodell 2](de/zugaenge.md) | Referenz für Konten, Projekteigentum, Bereiche und Freigaben bei Nutzerdateien mit `version: 2`. Bei Änderungen an diesem Modell aktualisieren. |
| [Arbeitsräume und Referenzen](de/arbeitsraeume-und-referenzen.md) | Beschreibt persönliche Konten mit Registrierung und Arbeitsräumen im älteren Zugangsmodell. Hinweise bei Änderungen an diesem Modus prüfen und die Modellversion bei Verweisen angeben. |
| [Lauftypisierung](de/lauftypisierung.md) | Hält die umgesetzte Anzeige und den Entwurf für eine erweiterte Typisierung auseinander. Bei Umsetzung der Entwurfsteile die betroffenen Abschnitte nachführen. |
