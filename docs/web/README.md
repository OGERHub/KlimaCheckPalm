# Webhilfe und Webdokumentation

Die Webdokumentation liegt unter `docs/web/<sprache>/`. Die deutschen Fassungen
unter `de/` liefern die Referenz für Übersetzungen. Übersetzungen verwenden
denselben Dateinamen im jeweiligen Sprachordner. Die Tabellen zeigen, welche
Dateien in die Oberfläche eingehen.

Für jede freigegebene Unterrichtssprache gilt derselbe Arbeitsablauf. Die geplante gemeinsame Dokumentstruktur
und die Abnahme stehen im [Sprachmodul-Plan](../i18n/sprachmodul-plan.md#unterricht-in-jeder-freigegebenen-sprache).

## Webhilfe

| Einstieg | Abschnitt | Deutsch | English |
| --- | --- | --- | --- |
| `/hilfe` | Kurzanleitung mit Arbeitsbeispiel | [Kurzanleitung](de/kurzanleitung.md) | [Quick guide](en/kurzanleitung.md) |
| `/hilfe` | Ausführliche Anleitung | [Anleitung](de/anleitung.md) | [User manual](en/anleitung.md) |
| `/hilfe#ordnung-halten` | Projekte, Freigaben und eigene Arbeiten | [Betriebsanleitung](de/betriebsanleitung.md) | [Your work, references and results](en/betriebsanleitung.md) |
| `/hilfe/admin` | Rezepte, API und Terminalbefehle | [Admin-Hilfe](de/adminhilfe.md) | [Admin help](en/adminhilfe.md) |
| `/hilfe/admin` | Netzbetrieb | [Netzbetrieb](de/netzbetrieb.md) | [Network operation](en/netzbetrieb.md) |

Die Hilfeseiten behalten beim Sprachwechsel ihren Abschnitt. Frühere Links
mit `/hilfe#admin-referenz`, `/hilfe#admin-rezepte` oder `/hilfe#netzbetrieb`
führen zum entsprechenden Abschnitt der Admin-Hilfe.

Die [Prüfung der Nutzerhilfe für 0.2](pruefung-nutzerhilfe-02.md) dokumentiert
den Abgleich mit Oberfläche und API und den Vorschlag für thematische Unterseiten.

## Eine Sprache ergänzen

1. Einen Sprachcode wählen, etwa `fr` oder `pt-BR`, und den
   [Sprachkatalog für die Weboberfläche ergänzen](../i18n/sprachmodul-plan.md#eine-sprache-ergänzen).
   Navigation, Feldhilfe und Größenbeschreibungen kommen aus diesem Katalog.
2. Für die Webhilfe `docs/web/<sprache>/` anlegen. Die oben aufgeführten Dateien aus `de/`
   mit denselben Dateinamen übersetzen. Querverweise auf verfügbare Fassungen
   derselben Sprache richten. Befehle, Pfade, Werte, Zeitbezüge und Aussagegrenzen
   mit der deutschen Referenz abgleichen. Fehlt eine Markdown-Datei in der neuen
   Sprache, erscheint der betreffende Abschnitt auf Deutsch.
   Für die eigene Seite `/datenschutz` die Übersetzung als `datenschutz.md` im selben
   Ordner ablegen und die maßgebliche deutsche Fassung verlinken.
3. Vom Repository-Stamm das HTML mit `python3 web/hilfe_bauen.py` erzeugen.
   Mit der neuen Sprache unter `/hilfe` und `/hilfe/admin` die Navigation, Abschnitte und Verweise
   öffnen. Die Dateien heißen `hilfe.<sprache>.html` und `hilfe_admin.<sprache>.html`. Deutsch
   verwendet `hilfe.html` und `hilfe_admin.html`.

## Webhilfe auf Deutsch und Englisch gemeinsam pflegen

Bei Änderungen beide Fassungen im selben Änderungssatz aktualisieren.
Nach dem fachlichen Abgleich mit `sha256sum docs/web/de/<datei>.md` die
Prüfsumme im Kommentar `<!-- source-sha256: … -->` der englischen Datei
aktualisieren. Der Hilfebau meldet fehlende englische Quellen und abweichende
Prüfsummen vor dem Schreiben. Textänderungen erfolgen in Markdown oder im
Katalog. Anschließend das HTML neu erzeugen.

Kurze Ablaufgrafiken stehen direkt in der jeweiligen Markdown-Fassung.
Ein Block mit dem Zaun `ablauf` enthält je Zeile `Titel | Erklärung`.
Die Reihenfolge der Schritte ist in beiden Sprachfassungen gleich.
Der Hilfebau erzeugt daraus eine zugängliche Liste mit verbundenen Karten.
Auf schmalen Bildschirmen stehen die Schritte untereinander. Die Druckansicht
blendet Navigation und Sprachwahl aus.

## Weitere Webdokumente

Diese Dateien liegen auf Deutsch vor. Für Übersetzungen gilt dieselbe Ordnerstruktur.

| Datei | Verwendung und Pflege |
| --- | --- |
| Impressum und Datenschutz | Der Hilfebau erzeugt die gesonderte Seite `/datenschutz` aus [Deutsch](de/datenschutz.md) und [English](en/datenschutz.md). Die deutsche Fassung ist maßgeblich. Beide Sprachen verwenden dieselbe Bestätigung bei der Anmeldung. Der Quellstand wird wie bei der Webhilfe abgeglichen. |
| [Datenschutz-Prüfvermerk](de/datenschutz-pruefvermerk.md) | Dokumentiert die rechtliche und technische Prüfung hinter den veröffentlichten Hinweisen. Bei Änderungen der dort bewerteten Betriebsweise mitprüfen. |
| [Unterrichtsprofile](de/unterrichtsprofile.md) | Referenz für die Konfiguration von Profilen, Lernpfaden und Rechten. Die Bedienungs- und Konfigurationsabschnitte sind für englischsprachige Lehrende und Administratoren relevant. |
| [Zugangsmodell 2](de/zugaenge.md) | Referenz für Konten, Projekteigentum, Bereiche und Freigaben; seit 13.12.2026 das einzige Zugangsmodell (Zugangsdatei mit `version: 2`, sonst kein Start). Bei Änderungen an diesem Modell aktualisieren. |
| [Arbeitsräume und Referenzen](de/arbeitsraeume-und-referenzen.md) | Historisch: persönliche Konten mit Registrierung und Arbeitsräumen im Zugangsmodell 1, entfallen am 13.12.2026. Nicht mehr nachführen; gültig ist [Zugangsmodell 2](de/zugaenge.md). |
| [Lauftypisierung](de/lauftypisierung.md) | Hält die umgesetzte Anzeige und den Entwurf für eine erweiterte Typisierung auseinander. Bei Umsetzung der Entwurfsteile die betroffenen Abschnitte nachführen. |
