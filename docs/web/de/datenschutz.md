# Impressum und Datenschutzhinweise für KlimaCheck

Stand: 19. November 2026.

Diese Hinweise betreffen das eigenständig persönlich betriebene KlimaCheck-Angebot
für Lehre, Forschung und Schulprojekte.

## Anbieter, inhaltlich Verantwortlicher und Datenschutzkontakt

Dr. Christoph Reudenbach

Dienstliche Kontaktanschrift: Fachbereich Geographie, Philipps-Universität Marburg,
GI-Labor & UAV. Anbieter dieser persönlichen Betriebsvariante ist der oben
genannte Verantwortliche; die berufliche Zugehörigkeit benennt keine institutionelle
Trägerschaft des Dienstes.

Deutschhausstraße 10, 35032 Marburg, Deutschland

E-Mail: reudenbach@geo.uni-marburg.de

## Zweck des Angebots

KlimaCheck dient der Lehre, Forschung und Schulprojekten, einschließlich Jugend
forscht. Mit der Anwendung können Beteiligte räumliche Maßnahmen entwerfen,
mikroklimatische Simulationen durchführen und Ergebnisse vergleichen.

Die Zugangsdatenverwaltung ermöglicht die Zuordnung von Personen oder Gruppen zu
freigegebenen Projekten und Unterrichtsprofilen. Die Besuchsübersicht unterstützt
die Abstimmung von Betreuung und Entwicklungsarbeiten, damit laufende Gruppenarbeit
nicht unbeabsichtigt beeinträchtigt wird. Der auf 90 Tage begrenzte Besuchsverlauf
dient außerdem als Indiz dafür, dass ein Gruppenzugang genutzt wurde. Er belegt
keine fachliche Arbeitsleistung und wird nicht als Leistungsbewertung verstanden.
Eine zusätzliche wissenschaftliche
Untersuchung des Nutzungsverhaltens ist damit nicht automatisch vereinbart.

## Rechtsgrundlage

Für den erforderlichen Zugang, die Projektzuordnung und den sicheren technischen
Betrieb einschließlich Übertragung ist Art. 6 Abs. 1 lit. f DSGVO vorgesehen.
Berechtigte Interessen sind die zuverlässige Bereitstellung der angeforderten
Arbeitsbereiche, die Abwehr unberechtigter Zugriffe und die Ermöglichung gemeinsamer
Modellierungsarbeit. Die auf diesen begrenzten Betrieb bezogene
[Interessenabwägung](datenschutz-pruefvermerk.md#rechtsgrundlagen-und-dokumentierte-abwägung)
berücksichtigt Gruppenkennungen, eingeschränkte Zugriffe und die Interessen
minderjähriger Teilnehmender. Sie begründet keine unbegrenzte Besuchshistorie.

Für das unbedingt erforderliche Sitzungscookie greift § 25 Abs. 2 Nr. 2 TDDDG.
Eine zusätzliche Cookie-Einwilligung wird dafür nicht benötigt. Das betrifft nicht
automatisch alle Anzeigeeinstellungen oder die serverseitige Besuchshistorie.
Eine Kenntnisnahme dieser Hinweise erlaubt keine beliebige weitere Datennutzung.

## Nutzung in Schulen und durch Minderjährige

Die Schule oder Gruppe kann einen bestehenden Gruppenzugang mit einer
nichtsprechenden Kennung verwenden. Dieser Zugang benötigt keine persönliche
E-Mail-Adresse. Das ist wegen
technischer Zugriffsdaten keine Zusage vollständiger Anonymität. In fachlichen
Projekttexten sollen keine personenbezogenen Schülerangaben eingetragen werden.

Die Schule bleibt für ihre eigene Entscheidung über den Einsatz und dessen
Rechtsgrundlage verantwortlich. Ein externer persönlicher Server hebt das nicht
auf. Soweit Einwilligungen erforderlich sind, sind deren Freiwilligkeit und die
erforderliche Beteiligung der Sorgeberechtigten gesondert sicherzustellen. Ein
Häkchen bei der Anmeldung ersetzt dies nicht. Eine Verarbeitung auf Weisung
einer Schule oder eine gemeinsam bestimmte Datenverarbeitung ist vor ihrem Einsatz
entsprechend zu regeln. Die [Einsatzregelung](datenschutz-pruefvermerk.md#schulen-und-minderjährige-bundeslandübergreifende-einsatzregelung)
erläutert diese Rollen bundeslandübergreifend.

## Zugang und Sitzung

Gespeichert werden eine vom Administrator vergebene Kennung, das Zugangstoken,
Profil- und Projektzuordnungen sowie das Startszenario. Eine Kennung kann eine
Person oder eine ganze Gruppe bezeichnen. Das Token ist vertraulich zu behandeln.

Die Anmeldung für ein persönliches Konto erfordert einen Alias und eine
E-Mail-Adresse für die administrative Prüfung des Antrags. Im Zugangsregister
werden außerdem die Freigabe, das Profil und eine dauerhafte, nichtsprechende
Kontokennung gespeichert. Die Adresse bleibt in der Zugangsverwaltung. In der
Arbeitsoberfläche und als Erstellername wird der Alias verwendet. KlimaCheck
versendet bei der Registrierung keine E-Mail. Die Verwaltung prüft den Antrag
und übergibt den Zugangsschlüssel gesondert.

Für neue Szenarien und Modellläufe werden zusätzlich eine dauerhafte,
nichtsprechende Erstellerkennung, die Zugangsanzeige, der Erstellzeitpunkt sowie
Archiv-/Freigabeangaben im privaten Zugangsregister gespeichert. Szenarien erhalten
Typ und Tags zur Organisation. Neue Arbeiten sind zunächst nur dem eigenen Zugang
und Admins zugänglich; Freigaben werden ausdrücklich verwaltet. Gruppen mit einem
gemeinsamen Zugang werden nicht in einzelne Personen unterschieden. Frühere
Szenariostände bleiben als lokale Sicherung mit Prüfsumme beim Projekt erhalten;
diese Historie ist nur Ersteller und Admins zugänglich.

Nach der Anmeldung speichert der Browser das signierte Cookie `kc_nutzer`. Es
enthält die Kennung, die Sitzungsrevision und den Ablaufzeitpunkt, nicht das
Zugangstoken. Die Gültigkeit beträgt höchstens acht Stunden. Im öffentlichen
HTTPS-Betrieb wird es mit Secure, HttpOnly und SameSite=Lax gesetzt. Für die
Admin-Anmeldung gibt es ein getrenntes Cookie; der alternative LAN-Betrieb nutzt
ein eigenes Zugangscookie mit bis zu 30 Tagen Gültigkeit.

**Abmelden / Zugang wechseln** entfernt die drei KlimaCheck-Zugangscookies dieses
Browsers. Andere Browser und das Zugangstoken bleiben davon unberührt. Die
Sitzungscookies dienen der Zugangskontrolle; die Anwendung setzt sie nicht für Werbung.

## Besuchshistorie und technische Protokolle

Beim Öffnen oder Neuladen der Oberfläche entsteht ein Besuchseintrag mit zufälliger
Besuchskennung, Personen-/Gruppenkennung, freigegebenen Projekten, Beginn und letztem
Kontakt. Die vorhandene Profilabfrage aktualisiert den letzten Kontakt. Diese
Historie bleibt über Serverneustarts erhalten und ist nur im Adminbereich einsehbar.
Sie speichert selbst keine IP-Adressen, Browsermerkmale oder einzelnen
Bearbeitungsschritte. Ein letzter Kontakt beweist keine fortdauernde Anwesenheit.

Davon getrennt protokolliert die Anwendung fachliche Aktionen und Fehler, etwa
Szenarioänderungen, Fallbau und Simulationsstarts. Der Webserver kann technische
Zugriffe mit IP-Adresse, angeforderter URL, HTTP-Methode und Antwortstatus
protokollieren. Deshalb bedeutet der Verzicht auf IP-Adressen in der
Besuchshistorie nicht, dass im Gesamtsystem keine IP-Adressen verarbeitet werden.

## Lokale Browserablagen

Die Oberfläche speichert unter anderem Anzeigeeinstellungen, Spaltenaufteilung und
projektbezogene Messpunkte im Local Storage des Browsers. Diese Einträge werden
durch die Abmeldung oder Zugangslöschung nicht automatisch entfernt. Sie lassen
sich über das Löschen der Website-Daten im Browser entfernen. Der Zugriff auf
Serverprojekte wird weiterhin serverseitig geprüft. Für redaktionelle Neuigkeiten
speichert der Browser nach dem Schließen ausschließlich die Kennung der zuletzt
gelesenen Veröffentlichung (`kc_neuigkeit_gelesen`). Diese Kennung wird nicht an
den Server gesendet. Es gibt keine serverseitige Lesestatistik und keinen
automatischen E-Mail-Versand. Der Hinweis ist je Browser wieder über „Neuigkeiten“
erreichbar; Löschen der Website-Daten entfernt die lokale Lesemarkierung.

## Cloudflare-Tunnel

Der öffentliche Zugang führt über Cloudflare, Inc., 101 Townsend Street,
San Francisco, CA 94107, USA, zum lokal betriebenen Server. Verarbeitet werden
insbesondere IP-Adressen, Routing- und HTTP-Anfragedaten.

Die Self-Service-Bedingungen, Abschnitt 6.1, beziehen den Auftragsverarbeitungszusatz
(Data Processing Addendum, DPA) ein; Abschnitt 2.6 erfasst auch kostenlose Dienste.
Nach dieser Standardregelung ist kein gesondert ausgehandelter Einzelvertrag nötig.
Die konkrete Kontoinhaberschaft und etwaige Sondervereinbarungen wurden nicht
eingesehen.

Verarbeitung außerhalb des Europäischen Wirtschaftsraums ist möglich. Das DPA,
Abschnitt 6, nennt das EU-US Data Privacy Framework und für erfasste beschränkte
Übermittlungen EU-Standardvertragsklauseln. Eine ausschließliche Verarbeitung in
Deutschland oder der EU wird nicht zugesagt. Es handelt sich um veröffentlichte
Anbieterzusagen, nicht um eine eigene Prüfung von Cloudflares interner Verarbeitung.

Die Datenschutzerklärung des Anbieters behandelt auch eigene Verarbeitungen von
Netzwerkdaten und zweckabhängige Aufbewahrung. Daraus ergibt sich keine einheitliche
Frist für alle eingesetzten Dienste. Tatsächliche Log-Aufbewahrungseinstellungen
wurden nicht eingesehen. Die geprüften Dokumente sind im
[Prüfvermerk](datenschutz-pruefvermerk.md#cloudflare-konkret-geklärte-vertragslage) verlinkt.

## Eigenen Zugang beenden; Projektdaten bleiben erhalten

Nutzende können nach Bestätigung **ihren eigenen Personen-/Gruppenzugang löschen**.
Dabei wird ausschließlich dessen Eintrag in der Zugangsverwaltung entfernt. Das
Token funktioniert danach nicht mehr; bereits vorhandene Sitzungen dieses Zugangs
werden bei der nächsten Anfrage abgewiesen. Bei Gruppentokens gilt das für die
gesamte Gruppe. Andere Personen-/Gruppenzugänge bleiben bestehen.

Im privaten Erstellerregister wird die Zugangsanzeige durch „Ehemaliger Zugang“
ersetzt. Die nichtsprechende Herkunftskennung bleibt zur Zuordnung der erhaltenen
Arbeit bestehen. Dies löscht keine frei eingegebenen Namen in fachlichen Texten;
solche Angaben sollten dort nicht eingetragen werden.

**Projekte, Szenarien und Simulationsergebnisse werden dadurch nicht gelöscht.**
Laufende Simulationen laufen weiter. Die Projektdaten sollen als offene fachliche
Arbeit erhalten bleiben; ihre jeweils geltenden offenen Lizenzen werden durch das
Löschen eines Zugangs nicht widerrufen. Das Löschen veröffentlicht keine zuvor
nicht veröffentlichten Daten. Rechte an fremden Daten bleiben unberührt. In
Projekttexte sollten keine vertraulichen oder personenbezogenen Angaben eingetragen
werden, die für die fachliche Arbeit nicht erforderlich sind.

Die Zugangslöschung löscht keine Besuchshistorie und keine technischen Protokolle.
Besuchseinträge werden unabhängig davon nach 90 Tagen ab ihrem jeweiligen letzten
Kontakt entfernt. Die Bereinigung erfolgt bei der nächsten Profilabfrage oder
beim nächsten Öffnen der Adminübersicht, auch nach einem Serverneustart. Ohne
solche Zugriffe gibt es keinen gesonderten zeitgesteuerten Löschdienst. Für technische
Serverprotokolle ist die Aufbewahrung gesondert zu bestimmen. Die Zugangslöschung
ersetzt nicht die Ausübung von Datenschutzrechten gegenüber dem Verantwortlichen.

## Rechte und Beschwerde

Du kannst dich wegen Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung
oder eines Widerspruchs an den oben genannten Verantwortlichen wenden. Welche Rechte
im konkreten Fall bestehen, richtet sich nach der jeweiligen Rechtsgrundlage und
den gesetzlichen Voraussetzungen. Insbesondere kannst du nach Art. 21 DSGVO aus
Gründen deiner besonderen Situation einer Verarbeitung aufgrund berechtigter
Interessen widersprechen. Eine gegebenenfalls separat erteilte Einwilligung in eine
zusätzliche Studie kann für die Zukunft widerrufen werden.

Beschwerden können an den Hessischen Beauftragten für Datenschutz und
Informationsfreiheit gerichtet werden: Wilhelmstraße 7, 65185 Wiesbaden,
E-Mail poststelle@datenschutz.hessen.de.

## Kenntnisnahme bei der Anmeldung

Bei der ersten Anmeldung (mit Login und Passwort oder mit Token) bestätigst du, dass du
diese Hinweise zur Kenntnis genommen hast. Gespeichert werden dazu nur Datum und Fassung
dieser Hinweise (eine Prüfsumme der Seite) bei deinem Zugang, damit nicht bei jeder
Anmeldung erneut gefragt wird. Ändern sich die Hinweise, fragt KlimaCheck einmal neu.
Das ist keine pauschale Einwilligung und kein Verzicht auf Datenschutzrechte.
Die Bestätigung ersetzt keine gegebenenfalls erforderliche schulische Zustimmung
oder Beteiligung der Sorgeberechtigten.

## Lizenzen

Der Quellcode von KlimaCheck steht unter AGPL-3.0-or-later, die Dokumentation unter
CC BY 4.0. Für Projekt- und Fremddaten gelten ihre jeweiligen Lizenzen. Eine offene
Lizenz erlaubt nicht automatisch die Veröffentlichung personenbezogener Daten.
