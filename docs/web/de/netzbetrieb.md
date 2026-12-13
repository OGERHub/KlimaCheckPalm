# KlimaCheck im Netz: Server und Browser auf verschiedenen Rechnern

KlimaCheck 0.2.0 lauscht nur auf `127.0.0.1` (`web/starten.sh`). Andere Rechner erreichen den Webserver über einen
HTTPS-Tunnel oder Proxy, im Betrieb über den Cloudflare-Tunnel. Jede Anfrage braucht einen
[Zugang](zugaenge.md) mit Login und Passwort oder die Admin-Anmeldung, auch am Rechner selbst
([Entscheidung 13.12.2026](../../../DECISIONS.md)). Kurzfassung in der [Anleitung](anleitung.md), Abschnitt 1.

## Entfallen seit 13.12.2026

- der Modus ohne Anmeldung und sein Schalter `KC_PUBLIC_MODE`;
- der gemeinsame LAN-Schlüssel `KC_ZUGANG` mit Cookie `kc_zugang`, Kopf `X-KC-Zugang` und Schlüsselseite;
- jede Adresse für `KC_HOST` außer `127.0.0.1`;
- das Zugangsmodell 1 (Tokens je Person oder Gruppe, Selbstregistrierung, Direktlink `/anmelden#token=…`,
  Einzelfreigabe von Läufen).

Enthält die Umgebung `KC_PUBLIC_MODE` (gleich welcher Wert) oder `KC_ZUGANG`, bricht `web/starten.sh` ab. Die
Meldung nennt Datei und Zeile, auf Deutsch und Englisch, ohne den Wert. Der Installer bricht ebenso ab und schreibt
die Variablen nicht mehr; `install/umgebung_ableiten.sh` übernimmt sie nicht. Entfernen:

```bash
python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung.sh             # zeigt die Zeilen, ändert nichts
python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung.sh --anwenden  # mit Sicherung und Prüfsummen
```

Das Skript nennt nur Zeilennummern und Namen, nie Werte; die Sicherung liegt daneben als
`umgebung.sh.vor-bereinigung-<UTC-Zeit>`.

## Auf dem Server, bei jedem Start

Im Betrieb startet der Nutzerdienst `klimacheck-web.service` den Webserver (Abschnitt
[Dienste](#dienste-und-erreichbarkeits-watchdog)). Von Hand:

```bash
~/dev/klimacheck/web/starten.sh
# KlimaCheck: http://127.0.0.1:8008 (dieser Rechner; andere Rechner über HTTPS-Tunnel oder Proxy)
```

Vor dem Start prüft `web/starten.sh` die Zugangsdatei (`KC_BENUTZER`, Vorgabe
`~/.config/klimacheck/benutzer_profile.json`). Fehlt sie, liegt sie noch im Modell 1 vor oder ist sie ungültig,
bricht der Start ab (Exit 2). Die Meldung nennt die Datei und einen Hinweis, auf Deutsch und Englisch, ohne Inhalte.
Einen stillen Rückfall auf eine leere Datei gibt es nicht. Die Ersteinrichtung (`bash install/04_klimacheck.sh`) legt
eine leere Zugangsdatei im Zugangsmodell 2 an; danach meldet sich der Admin an und legt Zugänge an.

Danach prüft `web/starten.sh` die Unterrichtsprofildatei (`KC_PROFILE`, Vorgabe
`$KC_DATEN/gemeinsam/unterrichtsprofile.json`). Fehlt sie, enthält sie noch den entfallenen Schlüssel `aktiv` oder
ist sie ungültig, bricht der Start ebenso ab (Exit 2, DE/EN). Die Ersteinrichtung legt sie aus der mitgelieferten
Vorlage an; `scripts/profildatei_umstellen.py` entfernt `aktiv` aus einer bestehenden Datei oder legt eine fehlende
an (Trockenlauf, mit `--anwenden` Sicherung und Prüfsummen).

PALM-Läufe hängen nicht am Webserver: Sie laufen weiter, wenn der Server neu startet.

## Von einem anderen Rechner

1. Im Browser die öffentliche HTTPS-Adresse des Tunnels öffnen.
2. Die Seite „Anmelden“ fragt nach Login und Passwort des Zugangs; der Admin meldet sich unter `/admin` an.
3. Arbeiten wie am Server. Unterschied: Im Log heißt „Im Editor öffnen“ hier „Herunterladen“; der
   QGIS-Export kommt als ZIP-Download auf diesen Rechner.

## Was man wissen sollte

- Zugänge legt der Admin an ([Zugänge](zugaenge.md)); was ein Zugang darf, bestimmt seine Nutzervorlage
  ([Unterrichtsprofile](unterrichtsprofile.md)) mit den Abweichungen am Zugang. Der Adminzugang ist davon getrennt.
- Gerechnet wird nur auf dem Server, nacheinander: Ein Batch wartet, bis kein anderer PALM-Lauf rechnet.
  Mehrere Browser beschleunigen nichts, sie teilen sich den Rechner.
- Auch am Server selbst (`http://127.0.0.1:8008`) ist die Anmeldung nötig. Für Adminaktionen bleibt das
  gesonderte Adminpasswort erforderlich.

## Betreiberangaben für die eigene Installation

Hinterlege die Hinweise für deinen Betrieb als HTML-Dateien in einem lokalen Ordner.
Setze `KC_DATENSCHUTZ` in der Umgebung des Webdienstes auf diesen Ordner.
`datenschutz.html` enthält die deutsche Fassung. Optional enthält
`datenschutz.en.html` die englische Fassung. Die Anmeldeseite und die Kenntnisnahme verwenden diese Dateien.
Weitere Betreiberangaben für die Oberfläche stehen in der JSON-Datei `KC_IMPRESSUM`.

```bash
export KC_DATENSCHUTZ="$HOME/.config/klimacheck/datenschutz"
```

## Schutz hinter dem Tunnel (21.11.2026)

Der Tunnel stellt die Anfragen über `127.0.0.1` zu. uvicorn setzt dann in der Voreinstellung die Absenderadresse
aus `X-Forwarded-For` (`proxy_headers`, `FORWARDED_ALLOW_IPS=127.0.0.1,::1`), die Anwendung sieht also schon die
öffentliche Adresse. Damit die Absicherung nicht daran allein hängt
([Befund und Korrektur](../../verteilter-betrieb.md#7-schutz)):

- **Tunnel ist nie lokal.** Trägt eine Anfrage einen Kopf `Cf-Connecting-Ip`, `Cf-Ray`, `X-Forwarded-For` oder
  `Forwarded`, gilt sie nicht als Anfrage vom Rechner selbst (`zugang.lokal`), etwa für „Im Editor öffnen“.
- **Absender für Sperren und Protokoll** ist bei Anfragen vom lokalen Tunnel die Adresse aus `Cf-Connecting-Ip`
  (`zugang.absender`); die Sperre nach fünf falschen Adminpasswörtern je Minute gilt damit je Browser.
- **Eigener Sitzungsschlüssel** `KC_SITZUNG_SCHLUESSEL` signiert Admin- und Nutzersitzungen; das Adminpasswort als
  Hash `KC_ADMIN_PASSWORT_HASH` statt im Klartext. Ohne Sitzungsschlüssel gilt übergangsweise das bisherige
  Verhalten (Klartext-Passwort als Schlüssel); `web/starten.sh` weist darauf hin.

Umstellen (einmalig; beendet alle Sitzungen, danach Webserver neu starten):

```bash
python3 scripts/geheimnisse.py adminpasswort --schreiben    # fragt das neue Passwort, legt Hash und Sitzungsschlüssel an
```

`install/04_klimacheck.sh` erhält beim Neuschreiben der Umgebungsdatei die Zeilen `KC_HOST`,
`KC_PORT`, `KC_ADMIN_PASSWORT(_HASH)` und `KC_SITZUNG_SCHLUESSEL` und legt einen Sitzungsschlüssel an, falls keiner da ist.

## Zugang von außen: Optionen (offen, nachrangig; Stand 15.11.2026)

Historischer Stand 15.11.2026, vor dem optionalen Tokenzugang: nicht entschieden, nicht umgesetzt.
Der inzwischen ergänzte Anwendungszugang ist oben verlinkt; die folgende Liste dokumentiert die damaligen Optionen.
Ein Uni-Rechner braucht feste Adresse und Firewall-Freigabe vom HRZ; ein
DSL-Anschluss zuhause braucht eine öffentliche IPv4 (oft nicht vorhanden: DS-Lite, Carrier-NAT), und beides
verlangt öffentlich HTTPS und Konten statt eines gemeinsamen Schlüssels über HTTP. Ohne Portfreigabe denkbar:

| Weg | Passt für |
| --- | --- |
| Mesh-VPN (WireGuard-basiert), App auf klimacheck-server und jedem Client | kleines festes Team; KlimaCheck unverändert |
| Tunnel von klimacheck-server zu einem gemieteten Server mit HTTPS und Anmeldung | breiter Zugang; braucht Konten in KlimaCheck |
| Tunnel-Dienst eines Anbieters | schnell; Verkehr über den Anbieter, Datenschutz prüfen |
| Ergebnisse (Schicht 2, [Ablage](../../ablage.md)) statisch spiegeln | nur Lesen und Herunterladen |
| Weboberfläche auf einer VM im Rechenzentrum, Rechnen auf klimacheck-server | Dauerbetrieb; wieder HRZ |

Vorschlag: Mesh-VPN für das Team plus statische Spiegelung; öffentlicher Zugang (Schulklassen) als eigenes
Vorhaben mit HTTPS, Konten, Rollen und Datenschutzkonzept.

## Wenn es nicht geht

| Beobachtung | Ursache, Abhilfe |
| --- | --- |
| Start bricht ab: „… setzt `KC_PUBLIC_MODE` (oder `KC_ZUGANG`); die Variable entfällt“ | Altzeile; mit `scripts/umgebung_bereinigen.py` entfernen (der Befehl steht in der Meldung) |
| Start bricht ab: „… ist in der Prozessumgebung gesetzt“ | in der aufrufenden Shell `unset KC_PUBLIC_MODE` bzw. `unset KC_ZUGANG` |
| Start bricht ab: „KC_HOST=… ist nicht zulässig“ | `KC_HOST` entfernen oder `127.0.0.1` setzen; andere Rechner über Tunnel oder Proxy |
| Anderer Rechner erreicht den Server nicht | Tunnel prüfen (`systemctl status cloudflared`, Watchdog unten) |
| Anmeldeseite statt Oberfläche, auch am Server | gewollt: Anmeldung mit Login und Passwort oder als Admin |

## Dienste und Erreichbarkeits-Watchdog

**Stand 19.11.2026:** Die Dienstimplementierung ist vorbereitet; unabhängige
Sicherheitsprüfung und tatsächliche Inbetriebnahme sind getrennte offene Arbeiten.
Die folgenden administrativen Befehle beschreiben die manuelle Betreiberaufgabe,
keine Freigabe für Agenten. Für Agenten gilt generell: keine Rechteerhöhung,
keine privilegierte Verfügbarkeitsprobe und keine Aufforderung zur Passworteingabe
([Arbeitsregeln](../../../AGENTS.md#arbeitsweise)).

### Gemeinsame Dienstbefehle

Im Repository als normaler Nutzer ausführen; das Skript fordert `sudo` nur für
die notwendigen Systemdienstaktionen an:

```bash
# Im KlimaCheck-Checkout
bash scripts/dienste.sh status
bash scripts/dienste.sh start
bash scripts/dienste.sh stop
bash scripts/dienste.sh neustart
```

`stop` hält zuerst beide Watchdogtimer und gegebenenfalls laufende Prüfungen an,
erst danach Website und Cloudflare. `neustart` führt diese Stoppreihenfolge aus
und startet Website, Tunnel und vorhandene Watchdogtimer wieder. Simulationen und
Batchrechnungen werden nicht angehalten. Vor der Diensteumstellung kann das
Skript den eindeutig zum Repository gehörenden eigenen Web-Hintergrundprozess
steuern; es verwendet keine Sammelbefehle wie `pkill` oder `killall`.
Noch nicht installierte Watchdogs werden ausdrücklich als fehlend gemeldet.

Nach Freigabe der unten genannten externen Installationspfade genügt einmalig:

```bash
bash scripts/dienste.sh einrichten
```

Auch ein Aufruf über `sudo` ist möglich: Das Skript wechselt für die
Nutzerdienststeuerung zum ursprünglichen `SUDO_USER` zurück und setzt dessen
Sitzungsbus. In einer Root-Shell ohne diese Herkunft den normalen Zielnutzer
ausdrücklich nennen:

```bash
bash scripts/dienste.sh --nutzer creu einrichten
```

`root` wird als Webnutzer weiterhin abgewiesen. Für einen anderen Rechner ist
`creu` durch dessen normalen Login zu ersetzen. Die nötigen administrativen
Aktionen fragen das Passwort im Terminal ab; es wird nicht im Skript gespeichert.

Das installiert die vorbereiteten Dienstdateien, aktiviert Weiterbetrieb nach
Abmeldung und Autostart, beendet gezielt den alten Webprozess und startet die
Suite unter Dienstverwaltung. Das verursacht einen kurzen Web-/Tunnelneustart.
Eine abweichende vorhandene Dienstdatei wird nicht überschrieben. Ist ein alter
Hintergrundwebserver bei bereits vorhandener, inaktiver Web-Unit noch aktiv,
verweigert `start` einen Doppelstart und verweist auf die einmalige Übernahme.

### Dienste im Einzelnen

Ein Hintergrundprozess ist noch kein verwalteter Dienst. Der bestehende
Cloudflare-Tunnel heißt `cloudflared.service` und läuft als Systemdienst.
`Restart=on-failure` startet einen beendeten fehlerhaften Prozess neu; ein lebender,
aber verbindungsloser Prozess löst das nicht aus. `WatchdogSec` allein genügt
ebenfalls nicht, denn dafür müsste der überwachte Dienst selbst passende
Lebenszeichen senden. Grundlage: [systemd-Dokumentation](../../literatur/literatur.md#systemd_service).

Die neuen Vorlagen ergänzen den Nutzerdienst `klimacheck-web.service` sowie
getrennte Watchdogs für Webserver und Tunnel. Sie sind erst nach Installation
und Aktivierung wirksam. Der Webdienst verwendet weiterhin `web/starten.sh` und
die vorhandene `~/.config/klimacheck/umgebung.sh`; kein neues Anmeldeverfahren.
`KillMode=process` stellt sicher, dass ein Webserverneustart nicht gleichzeitig
seine PALM-/Batchkinder beendet. Vor dem erstmaligen Start muss der bisherige
einzelne Webprozess auf Port 8008 gezielt beendet werden, sonst ist der Port belegt.

**Startsperre (seit 13.12.2026).** Vor jedem Start, auch vor einem Neustart durch den
Watchdog, prüft `scripts/betriebsstand_pruefen.py` den Betriebs-Worktree. Weicht eine
verfolgte Datei vom Commit ab, startet der Dienst nicht; das Journal nennt die Dateien
(`journalctl --user -u klimacheck-web`). Ungetrackte Dateien zählen nicht. Abhilfe:
Änderungen sichern (`git diff > Datei`), zurücksetzen, Dienst starten. Ein laufender
Dienst wird nicht angehalten; die Sperre greift beim nächsten Start.

Nach der Einrichtung steuern:

```bash
systemctl --user start klimacheck-web.service
systemctl --user status klimacheck-web --no-pager
systemctl --user restart klimacheck-web
journalctl --user -u klimacheck-web -f
systemctl status cloudflared --no-pager
sudo systemctl restart cloudflared
journalctl -u cloudflared -f
```

### Was geprüft und wiederhergestellt wird

Die betrieblichen Vorgaben sind eine Prüfung pro Minute, drei aufeinanderfolgende
gleichartige Fehler vor einer Aktion, mindestens 15 Minuten Abstand und höchstens
drei Neustartversuche innerhalb einer Stunde. Nach einer Messlücke von mehr als
drei Minuten beginnt die Fehlerfolge neu. Das sind Schutzvorgaben, keine empirisch
ermittelten Optimalwerte. Einzelne DNS-/HTTP-Prüfungen sind einschließlich des
Resolverprozesses auf fünf Sekunden begrenzt.

| Befund | Verhalten |
| --- | --- |
| Lokale API antwortet korrekt | Webprozess erreichbar; kein Neustart nur wegen hoher Last |
| Lokale API wiederholt ohne Antwort, Last nicht auffällig | Nur den Nutzerdienst `klimacheck-web` neu starten |
| Öffentliche API antwortet korrekt | Öffentlicher Pfad erreichbar, auch wenn einzelne Tunnelmetriken fehlen |
| Öffentliche API gestört, lokale API und unabhängiger Internetabruf funktionieren | Tunnel nach Fehlerfolge begrenzt neu starten |
| Internetabruf und öffentlicher Pfad gestört | Netz-/DNS-Störung protokollieren; keine Neustartschleife |
| Umleitung, 401/403/404/429 | Zugriffs-/Konfigurationsproblem protokollieren; Neustart behebt keine Sicherheitsregel |
| Hoher CPU-, Speicher- oder I/O-Druck | Überlastbefund protokollieren, automatische Wiederanlaufaktion zurückstellen |

Der Tunnelwächter läuft als Systemdienst mit root-eigener Kopie des Skripts unter
`/usr/local/libexec`; er startet ausschließlich `cloudflared.service` neu. Der
Webwächter läuft im Nutzerkontext und startet ausschließlich dessen Webdienst neu.
Keiner beendet Simulationen, startet Modellfälle, schaltet WLAN um oder startet
den Rechner neu. Schlägt eine Zustandsdatei fehl, wird keine Wiederanlaufgrenze
zurückgesetzt und keine automatische Aktion ausgeführt.

Die Messung enthält UTC-Zeit, Abstand zum vorherigen Check, Antwortzeiten und
HTTP-Status, aktive Tunnelverbindungen, Anfragezähler sowie Load, real verfügbaren
RAM und Linux-PSI für CPU/Speicher/I/O. Es werden keine Antwortkörper, Tokens,
Personenkennungen oder Modellfelder protokolliert. Erfolgte Anfragen werden als
Zählerdifferenz mitgeführt, damit fehlende Registrierungsnachrichten nicht mehr
als Beweis für einen vollständigen Ausfall behandelt werden. Die Cloudflare-
Metrikdefinition stammt aus der [Primärdokumentation](../../literatur/literatur.md#cloudflare_tunnel_observability).

PSI-Schutzvorgaben: CPU-Warteanteil mindestens 50 %, voller Speicherdruck mindestens
5 %, voller I/O-Druck mindestens 20 % oder weniger als 20 % des Gesamtrams real
verfügbar. Diese Annahmen verhindern übereilte Neustarts bei Lastspitzen. Sie
garantieren weder eine reaktionsschnelle Oberfläche noch freie Speicherbandbreite.

Die Wächter senden keine E-Mails oder Nachrichten. Die Messungen stehen im
Journal und der letzte Stand in einer begrenzten JSON-Zustandsdatei. Sie laufen
auf demselben Rechner: Ein vollständiger Rechner- oder Internetstillstand verlangt
für eine externe Alarmierung zusätzlich eine Prüfung von außerhalb.

```bash
systemctl list-timers klimacheck-tunnel-watchdog.timer
journalctl -u klimacheck-tunnel-watchdog.service -f
systemctl --user list-timers klimacheck-web-watchdog.timer
journalctl --user -u klimacheck-web-watchdog.service -f
```

### Einrichtung nach Freigabe

Zuerst ohne Eingriff vorbereiten und beobachten:

```bash
python3 -B install/watchdog_einrichten.py --nutzer creu --vorbereiten /tmp/kc-watchdog-paket
python3 -B scripts/netz_watchdog.py --rolle tunnel --zustand /tmp/kc-watchdog-probe.json
```

Das Vorbereitungspaket enthält sechs konkrete Dateien und ein SHA-256-Manifest.
Es überschreibt keine bestehenden Ziele. Die Installation benötigt eine konkrete
Freigabe für `/usr/local/libexec/klimacheck-netz-watchdog.py`, die beiden
`klimacheck-tunnel-watchdog`-Units unter `/etc/systemd/system/` und die drei
Web-/Watchdog-Units unter `~/.config/systemd/user/`. Zustände liegen anschließend
unter `/var/lib/klimacheck-watchdog/` und `~/.local/state/klimacheck-watchdog/`.

```bash
sudo python3 -B install/watchdog_einrichten.py --nutzer creu --installieren
sudo systemctl daemon-reload
systemctl --user daemon-reload
# Erst nach gezieltem Beenden des alten einzelnen Webprozesses:
systemctl --user enable --now klimacheck-web.service klimacheck-web-watchdog.timer
sudo systemctl enable --now klimacheck-tunnel-watchdog.timer
```

Der Installer aktiviert noch nichts und überschreibt keine abweichenden vorhandenen
Dienstdateien. Für Weiterbetrieb des Nutzerdienstes nach Abmeldung ist zusätzlich
ein bestehender Nutzer-Manager beziehungsweise ausdrücklich eingerichtetes
`loginctl enable-linger creu` erforderlich. Dies ist eine eigene Betriebsfreigabe.
Zum gezielten Pausieren der Automatik die jeweiligen Timer stoppen; die beiden
eigentlichen Dienste und PALM-Läufe bleiben dabei weiter aktiv.


### Vorlagen und bestehende Installationshinweise

Neutrale HTML-Vorlagen liegen unter
[install/vorlagen/datenschutz.html](../../../install/vorlagen/datenschutz.html) und
[install/vorlagen/datenschutz.en.html](../../../install/vorlagen/datenschutz.en.html).
Der Betreiber ergänzt seine Angaben in eigenen Dateien unter `KC_DATENSCHUTZ`.
Im internen Entwicklungsbestand bleiben die bisherigen installationsspezifischen
Hinweise erhalten; der Abgleich ersetzt sie nicht durch die neutralen Vorlagen.
Die Veröffentlichungskopie liefert die allgemeinen Hinweise aus.
