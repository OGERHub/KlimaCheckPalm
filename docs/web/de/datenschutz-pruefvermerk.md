# Persönlicher Betrieb: Datenschutz-Prüfvermerk

Stand: 17. November 2026. Öffentliche Primärquellen wurden an diesem Datum gelesen.
Dies ist eine dokumentierte rechtliche und technische Einordnung, keine behördliche
Freigabe oder Garantie für jede Nutzung. Der [Datenschutztext](datenschutz.md) ist
darauf abgestimmt. Bestehende Lizenztexte und die laufende Installation bleiben unverändert.

## Betriebsmodell und Reichweite

Vorgabe des Betreibers: Dr. Christoph Reudenbach betreibt den Server eigenständig
außerhalb der Universität für Lehre, Forschung und Schulprojekte einschließlich
Jugend forscht. Er bestimmt Zwecke und Mittel des Angebots. Die berufliche
Kontaktanschrift ist kein Nachweis eines institutionellen Betriebs. Diese
Einordnung folgt der beschriebenen tatsächlichen Rolle, nicht allein einem Etikett
„privat“. Die EDSA-Leitlinien 07/2020, Randnummern 17–19, erläutern, dass bei einem
Organisationsangebot grundsätzlich die Organisation verantwortlich bleibt.
[Primärquelle](../../literatur/literatur.md#edpb_controller2021).

Persönlicher Betrieb bedeutet hier ein Angebot in eigener Verantwortung außerhalb
der Trägerschaft einer öffentlichen Stelle,
keine Ausnahme von der DSGVO für eine rein persönliche oder familiäre Tätigkeit.
Weder Serverstandort noch Open-Source-Lizenz ersetzen eine Rechtsgrundlage.

## Rechtsgrundlagen und dokumentierte Abwägung

Für den eigenständigen Betreiber kommt Art. 6 Abs. 1 lit. f DSGVO in Betracht.
Die EDSA-Leitlinien 1/2024, Version 2.0, Randnummern 6–9 und 28–29, verlangen
Interesse, Erforderlichkeit und Abwägung. Randnummern 92–97 gewichten die Interessen
von Kindern besonders. Folgende Bewertung ist die Übertragung auf KlimaCheck,
kein Ergebnis einer Behördenprüfung.
[Primärquelle](../../literatur/literatur.md#edpb_legitimate2026).

| Verarbeitung | Interesse und Erforderlichkeit | Schutz und Gegeninteressen | Ergebnis dieser Einordnung |
| --- | --- | --- | --- |
| Zugang, Token, Profil-/Projektzuordnung | Arbeitsbereiche zuverlässig bereitstellen und gegen fremde Zugriffe abgrenzen; dafür ist eine Kennung erforderlich, ein Klarname nicht | Gruppenalias möglich; signierte, zeitlich begrenzte Sitzung; serverseitige Projektgrenze; Selbstlöschung | Art. 6 Abs. 1 lit. f ist für den beschriebenen begrenzten Betrieb vertretbar; keine Rechtfertigung zusätzlicher Personenmerkmale |
| Technische Übertragung und Angriffsschutz einschließlich Cloudflare | Öffentlichen Dienst ausliefern und absichern | IP-/HTTP-Daten sind personenbezogen; begrenzter Zugriff und zweckbezogene Aufbewahrung erforderlich | Art. 6 Abs. 1 lit. f kommt in Betracht; dokumentierte Verträge und tatsächliche Datensparsamkeit bleiben erforderlich |
| Aktueller letzter Kontakt | Gruppenarbeit während Wartung und Entwicklung nicht unterbrechen | Kein Nachweis tatsächlicher Anwesenheit; nicht zur Benotung oder Leistungsüberwachung bestimmt | Enger Betriebszweck plausibel; Zweck und Umfang müssen für Nutzende sichtbar sein |
| Chronologische Besuchshistorie | Zeitlich begrenztes Indiz, dass Gruppenzugänge genutzt wurden; zusätzlich zur Betriebsabstimmung | Gruppenkennungen statt Klarnamen möglich; nur Adminzugriff; Löschung nach 90 Tagen ab letztem Kontakt eines Besuchs; keine fachliche Leistungsbewertung | Für diese begrenzten Zwecke vertretbare Einordnung nach Art. 6 Abs. 1 lit. f; kein Freibrief für personenbezogene Leistungsauswertung |
| Personenbezogene Begleitforschung | Lernwirkung oder KI-Nutzung untersuchen | Neuer Zweck, insbesondere bei Abhängigkeit und Minderjährigen | Nicht durch die Betriebsabwägung freigegeben; eigenes Studiendesign und eigene Rechtsgrundlage erforderlich |

Die Codebelege sind `benutzer.py` (Kennungen, Cookieprüfung und Selbstlöschung),
`server.py` (Projektgrenzen, Abmeldung und eigener Zugang), `besuche.py` (persistenter
Verlauf mit Bereinigung nach 90 Tagen bei Zugriff) und `static/index.html` (Browserablagen). Gemeint
ist jeweils `web/klimacheck_web/`. Die Abwägung behauptet nicht, alle erforderlichen
Begrenzungen seien bereits umgesetzt.

Für unbedingt erforderliche Sitzungscookies greift § 25 Abs. 2 Nr. 2 TDDDG.
Das rechtfertigt keine pauschale Befreiung aller Browserablagen und keine
Besuchshistorie. Eine Checkbox zur Kenntnisnahme ist möglich, aber keine notwendige
Cookie-Einwilligung und kein Ersatz für Rechtmäßigkeit.
[Primärquelle](../../literatur/literatur.md#tdddg2026).

## Schulen und Minderjährige: bundeslandübergreifende Einsatzregelung

Die folgende Rollenregelung verwendet DSGVO-Grundsätze; sie erklärt nicht ein
bestimmtes Landes-Schulrecht für bundesweit anwendbar. Die ergänzend geprüften
hessischen Behördenhinweise illustrieren die praktische Anwendung vor Ort.

1. Der Betreiber stellt die Beschreibung von Daten, Zwecken, Empfängern, Schutz und
   Löschung bereit. Schulische Gruppen erhalten möglichst nichtsprechende Kennungen;
   Namen, Geburtsdaten und persönliche Schüler-E-Mail-Adressen sind technisch nicht nötig.
2. Die Schule entscheidet und dokumentiert, unter welcher eigenen Rechtsgrundlage
   sie das Angebot einsetzen darf. Ein externer Server hebt ihre Verantwortung nicht
   auf. Der HBDI benennt diese Verantwortung ausdrücklich, Abschnitte 1–3.
   [Primärquelle](../../literatur/literatur.md#hbdi_schulpflichten).
3. Die Rollen folgen der tatsächlichen Tätigkeit: Bei Verarbeitung ausschließlich
   nach Weisung einer Schule ist Art. 28 DSGVO zu prüfen; bei eigenständigen Zwecken
   liegt nicht automatisch Auftragsverarbeitung vor. Gemeinsame Verantwortlichkeit
   setzt gemeinsam bestimmte Zwecke/Mittel voraus. Serverbetrieb allein entscheidet
   das nicht. [EDSA](../../literatur/literatur.md#edpb_controller2021),
   [schulischer Behördenhinweis](../../literatur/literatur.md#hmkb_verarbeitung).
4. Wo eine Einwilligung benötigt wird, müssen Freiwilligkeit, Information und
   Widerruf gesichert sein. Bei Minderjährigen sind die jeweils erforderliche
   Beteiligung der Sorgeberechtigten und die Einsichtsfähigkeit zu berücksichtigen.
   Eine Token-Checkbox der Gruppe kann das nicht für alle Mitglieder ersetzen.
   [Behördenhinweis](../../literatur/literatur.md#hmkb_einwilligung).
5. Eine allgemeine Altersabfrage oder ein pauschales Nutzungsverbot unter 16 wird
   aus dem vorhandenen Dienst nicht abgeleitet. Nutzung und Rechtsgrundlage sind
   konkret zu beurteilen; Art. 6 Abs. 1 lit. f muss gerade auch die Interessen der
   minderjährigen Teilnehmenden tragen.
6. Kennungen ohne Namen machen das gesamte Angebot nicht anonym: IP-Adressen und
   mögliche schulische Zuordnungstabellen bleiben zu berücksichtigen. Solche Tabellen
   sollen nicht an den Betreiber übermittelt werden. Keine Personenmerkmale in
   offenen Projektbeschreibungen oder Ergebnisdateien.

**Bewertung:** Persönlicher Betrieb ist möglich und bundesweit dokumentierbar.
Er ersetzt keine schulische Einsatzentscheidung und erlaubt keine pauschale
Freigabe von Unterrichts- oder Schülerforschung durch eine Loginbestätigung.

## Cloudflare: konkret geklärte Vertragslage

Das Self-Serve Subscription Agreement, Abschnitt 6.1, bezieht das DPA ein;
Abschnitt 2.6 behandelt auch kostenlose Dienste. Ein zusätzlicher individuell
ausgehandelter AV-Vertrag ist nach dieser Standardregelung nicht Voraussetzung.
[Vertragsquelle](../../literatur/literatur.md#cloudflare_selfserve2025).

Das DPA nennt Cloudflare, Inc. als Auftragsverarbeiter, Annex 1 mit Anschrift
101 Townsend Street, San Francisco, CA 94107, USA. Abschnitt 6.1 erfasst Verarbeitung
außerhalb des EWR. Abschnitt 6.4 nennt das Data Privacy Framework, 6.2 die
Standardvertragsklauseln für erfasste beschränkte Übermittlungen. Das ist keine
Zusage einer ausschließlichen EU-Verarbeitung.
[DPA](../../literatur/literatur.md#cloudflare_dpa).

Cloudflares DSGVO-FAQ, Frage zum Self-Service-Vertrag, bestätigt die Einbeziehung
dieser Übermittlungsmechanismen ohne zusätzliche Handlung dafür. Ihre
Datenschutzerklärung, Abschnitte 2, 6 und 11, behandelt Endnutzer-/Netzwerkdaten,
unterschiedliche Verantwortungsrollen und zweckabhängige Aufbewahrung.
[FAQ](../../literatur/literatur.md#cloudflare_gdprfaq),
[Datenschutzerklärung](../../literatur/literatur.md#cloudflare_privacy2025).

**Nicht eingesehen:** Kontoinhaber, historische Annahmeunterlagen, individuelle
Sondervereinbarungen, konkrete Log-Aufbewahrung und Lokalisierungseinstellungen.
Es wird weder ein fehlender Vertrag behauptet noch ein Kontovertrag stellvertretend
angenommen. Die Zertifizierung wurde aus den aktuellen Anbieterquellen entnommen,
nicht separat im DPF-Register verifiziert.

## Öffentliche Software und offene fachliche Arbeit

Im Repository gelten `LICENSE` (AGPL-3.0-or-later) und `LICENSE-DOKU` (CC BY 4.0),
wie in `README.md`, Abschnitt „Lizenz“, beschrieben. Diese Bedingungen werden nicht
durch eine Datenschutzerklärung geändert. Fremde Daten behalten ihre Lizenzen.

Öffentlich nachnutzbar sind Code, Tests mit künstlichen Daten, Vorlagen und diese
Betriebsbeschreibung. Jeder Nachnutzer setzt eigene Verantwortlichenangaben ein
und prüft seine tatsächlichen Dienstleister und Betriebsdaten. Eine fremde
Installation übernimmt keine rechtliche Freigabe durch Kopieren des Textes.

`benutzer_profile.json` und `benutzer_history.json` einschließlich ihrer temporären
Dateien sind in `.gitignore` ausgeschlossen. Der geprüfte aktuelle Git-Dateibaum
enthält unter diesen Namen keine Laufzeitdateien. Das ist keine vollständige
Prüfung aller Branches, Geheimnisse oder der Git-Historie. Es wurde nichts gepusht.

Zugangslöschung lässt fachliche Projektarbeit und deren offene Lizenzen bestehen.
Personenbezogene Daten werden dadurch nicht zu frei veröffentlichbaren Fachdaten;
ein Rechteverzicht wird nicht verlangt. Der vorhandene Lizenztext `LICENSE-DOKU`,
Abschnitt 2(b)(1), nimmt Datenschutz-/Persönlichkeitsrechte ausdrücklich aus.

## Noch tatsächlich zu erledigen

- Die Besuchshistorie wird nach 90 Tagen ab letztem Kontakt eines Besuchs bei der
  nächsten Profilabfrage oder Adminübersicht bereinigt, auch aus der Datei und nach
  Neustart. Ein separater Löschdienst ist nicht vorhanden. Die Selbstlöschung
  entfernt weiterhin nur den Zugang, wie beauftragt.
- Aufbewahrung der tatsächlichen Webserverprotokolle festlegen und umsetzen; fremde
  Fristen, etwa von Universitätswebseiten, gelten hier nicht automatisch.
- Vor konkretem Schuleinsatz die oben beschriebene Rollen-/Einsatzentscheidung
  treffen. Dafür ist kein neues Nutzerkonto mit Klarname erforderlich.

Die historische [DSK-Orientierungshilfe zu Lernplattformen](../../literatur/literatur.md#dsk_lernplattform2016)
(April 2016) wurde als
ältere Entwicklung gesichtet. Sie ist vor der DSGVO entstanden und wird hier nicht
als alleiniger Nachweis aktueller Rechtsgrundlagen verwendet. Der direkte
EUR-Lex-Volltextabruf der DSGVO und die dynamischen Hessenrecht-Seiten lieferten
in dieser Recherche eine JavaScript-Sperre; für die genannten Einordnungen wurden
die zugänglichen aktuellen EDSA-/Behördenquellen und das TDDDG verwendet.
