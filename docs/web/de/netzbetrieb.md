# KlimaCheck im lokalen Netz: Server und Browser auf verschiedenen Rechnern

KlimaCheck 0.2.0 kann im lokalen Netz bereitgestellt werden.
Webserver und PALM können auf demselben oder auf getrennten Rechnern laufen. Technik: `web/starten.sh` (Adresse
`KC_HOST`), Zugangsschlüssel `KC_ZUGANG` (`web/klimacheck_web/zugang.py`). Kurzfassung in der
[Anleitung](anleitung.md), Abschnitt 1.

Ergänzung 17.11.2026: Der hier beschriebene LAN-Betrieb bleibt unverändert.
Für den optionalen öffentlichen Tokenzugang hinter einem HTTPS-Proxy
siehe [individuelle Zugangstokens](unterrichtsprofile.md#individuelle-zugangstokens).
Dieser Modus wird ausdrücklich mit `KC_PUBLIC_MODE=1` eingeschaltet und benötigt
die lokale Bindung `127.0.0.1`. Die bestehende Tunnelinstallation wurde bei der
Implementierung weder geändert noch als öffentliches Deployment geprüft.

## Direktlink zur Anmeldung

Syntax für einen gültigen Zugangsschlüssel beziehungsweise ein persönliches Token:

```text
https://SERVER/anmelden#token=TOKEN
```

Der Browser übernimmt das Token in die bestehende Anmeldung und bereinigt die
sichtbare URL. Im gemeinsamen Zugangsmodus folgt sofort die normale POST-/Cookie-
Anmeldung. Beim persönlichen öffentlichen Zugang wird das Token vorausgefüllt;
die vorhandene Bestätigung der Hinweise bleibt erforderlich. Ein ungültiger
Schlüssel erzeugt keine Sitzung. Ein Token im Query-Teil wird ebenfalls vom
Formular übernommen; die empfohlene Linkform verwendet den Fragmentteil `#token=`.
API-Aufrufe erhalten dadurch keine zusätzliche Freigabe.

Die Funktion ist nach einem regulären Webserver-Neustart verfügbar. Bestehende
Cookies, Projektgrenzen und Tokenprüfungen bleiben wirksam. Geprüft am 19.11.2026
mit künstlichen Schlüsseln: vollständiger isolierter Browserdurchlauf zur
Cookie-Sitzung, persönliche Hinweisprüfung und URL-Übernahme. Keine reale
Zugangskonfiguration verändert und kein produktiver Server neu gestartet.

## Auf dem Server (klimacheck-server), einmalig

1. Zugangsschlüssel anlegen. `install/04_klimacheck.sh` schreibt die Umgebungsdatei neu, behält die Pfade
   und einen vorhandenen Schlüssel und erzeugt sonst einen neuen:

   ```bash
   cd ~/dev/klimacheck && bash install/04_klimacheck.sh
   grep KC_ZUGANG ~/.config/klimacheck/umgebung.sh      # Schlüssel ansehen
   ```

2. Server für das Netz freigeben: in `~/.config/klimacheck/umgebung.sh` die Zeile
   `# export KC_HOST=0.0.0.0` zu `export KC_HOST=0.0.0.0` machen. Alternativ beim Start
   `KC_HOST=0.0.0.0 web/starten.sh` setzen.

3. Firewall, falls eine aktiv ist (`sudo ufw status`): Port 8008 nur für das lokale Netz öffnen, Netz
   anpassen:

   ```bash
   sudo ufw allow from 192.168.0.0/16 to any port 8008 proto tcp
   ```

4. Adresse des Servers notieren: `hostname` (Name, z. B. `klimacheck-server`) und `hostname -I` (IP-Adressen), falls der
   Name auf den anderen Rechnern nicht aufgelöst wird.

## Auf dem Server, bei jedem Start

Laufenden Server beenden (Strg+C im Terminal), dann:

```bash
~/dev/klimacheck/web/starten.sh
# KlimaCheck: http://klimacheck-server:8008 (im lokalen Netz; Schlüssel: KC_ZUGANG in …; Firewall-Port 8008/tcp)
```

Damit der Server weiterläuft, wenn das Terminal geschlossen wird: in `tmux` starten
(`tmux new -s klimacheck`, darin `web/starten.sh`, mit Strg+B, D lösen; zurück mit
`tmux attach -t klimacheck`). PALM-Läufe hängen nicht am Webserver: Sie laufen weiter, wenn der Server
neu startet.

Ohne Schlüssel startet `starten.sh` mit `KC_HOST=0.0.0.0` nicht und nennt den Grund.

## Auf dem anderen Rechner

1. Im Browser `http://klimacheck-server:8008` öffnen (oder `http://<IP>:8008`).
2. Die Seite „Anmelden“ fragt nach dem Zugangsschlüssel; eingeben. Der Browser merkt sich die Anmeldung
   30 Tage (Cookie mit einem aus dem Schlüssel abgeleiteten Merkmal, nicht dem Schlüssel selbst).
3. Arbeiten wie am Server. Unterschied: Im Log heißt „Im Editor öffnen“ hier „Herunterladen“; der
   QGIS-Export kommt als ZIP-Download auf diesen Rechner.

Prüfen ohne Browser, z. B. aus einem Skript:

```bash
curl -H "X-KC-Zugang: <Schlüssel>" http://klimacheck-server:8008/api/health
```

## Was man wissen sollte

- Der LAN-Zugang verwendet weiter einen gemeinsamen Schlüssel. Zusätzlich gibt es den gesonderten
  Adminzugang (`KC_ADMIN_PASSWORT`) und ein aktives [Unterrichtsprofil](unterrichtsprofile.md), das
  Projekte, Werkzeuge, Auswertungen und Webaktionen für Browser ohne Admin-Anmeldung festlegt.
  Im LAN-Modus gilt dieses Profil global. Individuelle Tokenzuordnungen gehören zum gesonderten
  öffentlichen Betriebsmodus. Zunächst ist das kompatible offene Profil aktiv.
- Gerechnet wird nur auf dem Server, nacheinander: Ein Batch wartet, bis kein anderer PALM-Lauf rechnet.
  Mehrere Browser beschleunigen nichts, sie teilen sich den Rechner.
- Die Verbindung ist unverschlüsseltes HTTP. Nur in einem vertrauenswürdigen lokalen Netz betreiben, nicht
  aus dem Internet erreichbar machen.
- Neuer Schlüssel: Zeile `KC_ZUGANG` in `umgebung.sh` ändern, Server neu starten; alle bisherigen
  Anmeldungen verfallen.
- Am Server selbst (`http://127.0.0.1:8008`) braucht es keinen LAN-Schlüssel. Für Adminaktionen
  bleibt das gesonderte Adminpasswort erforderlich.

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
öffentliche Adresse. Damit die Absicherung weder daran noch an `KC_PUBLIC_MODE` allein hängt
([Befund und Korrektur](../../verteilter-betrieb.md#7-schutz)):

- **Tunnel ist nie lokal.** Trägt eine Anfrage einen Kopf `Cf-Connecting-Ip`, `Cf-Ray`, `X-Forwarded-For` oder
  `Forwarded`, gilt sie nicht als Anfrage vom Rechner selbst (`zugang.lokal`). Im LAN-Modus braucht sie dann den
  Zugangsschlüssel, auch wenn sie von `127.0.0.1` kommt.
- **Absender für Sperren und Protokoll** ist bei Anfragen vom lokalen Tunnel die Adresse aus `Cf-Connecting-Ip`
  (`zugang.absender`); die Sperre nach fünf falschen Adminpasswörtern je Minute gilt damit je Browser.
- **Eigener Sitzungsschlüssel** `KC_SITZUNG_SCHLUESSEL` signiert Admin- und Nutzersitzungen; das Adminpasswort als
  Hash `KC_ADMIN_PASSWORT_HASH` statt im Klartext. Ohne Sitzungsschlüssel gilt übergangsweise das bisherige
  Verhalten (Klartext-Passwort als Schlüssel); `web/starten.sh` weist im öffentlichen Modus darauf hin.

Umstellen (einmalig; beendet alle Sitzungen, danach Webserver neu starten):

```bash
python3 scripts/geheimnisse.py adminpasswort --schreiben    # fragt das neue Passwort, legt Hash und Sitzungsschlüssel an
```

`install/04_klimacheck.sh` erhält beim Neuschreiben der Umgebungsdatei die Zeilen `KC_PUBLIC_MODE`, `KC_HOST`,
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
| Browser erreicht den Server nicht (Zeitüberschreitung) | `KC_HOST` nicht gesetzt (Startmeldung nennt „nur dieser Rechner“) oder Firewall; Schritte 2 und 3 |
| Name `klimacheck-server` unbekannt | IP-Adresse aus `hostname -I` verwenden |
| „Zugangsschlüssel falsch“ | Schlüssel aus `umgebung.sh` genau übernehmen; nach einer Änderung Server neu starten |
| „Auf dem Server ist kein Zugangsschlüssel gesetzt“ | Server ohne `KC_ZUGANG` gestartet; Schritt 1, Neustart |
| Nach Neustart erneut Anmeldung verlangt | Schlüssel wurde geändert; neu anmelden |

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
