# KlimaCheck im lokalen Netz: Server und Browser auf verschiedenen Rechnern

Stand 14.11.2026, Version 0.9.18. Webserver und PALM laufen auf dem Rechenrechner (hal2); bedient wird
im Browser eines beliebigen anderen Rechners im selben Netz. Technik: `web/starten.sh` (Adresse
`KC_HOST`), Zugangsschlüssel `KC_ZUGANG` (`web/klimacheck_web/zugang.py`). Kurzfassung in der
[Anleitung](anleitung.md), Abschnitt 1.

Ergänzung 17.11.2026: Der hier beschriebene LAN-Betrieb bleibt unverändert.
Für den optionalen öffentlichen Tokenzugang hinter dem vorhandenen HTTPS-Tunnel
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

## Auf dem Server (hal2), einmalig

1. Zugangsschlüssel anlegen. `install/04_klimacheck.sh` schreibt die Umgebungsdatei neu, behält die Pfade
   und einen vorhandenen Schlüssel und erzeugt sonst einen neuen:

   ```bash
   cd ~/dev/klimacheck && bash install/04_klimacheck.sh
   grep KC_ZUGANG ~/.config/klimacheck/umgebung.sh      # Schlüssel ansehen
   ```

2. Server für das Netz freigeben: in `~/.config/klimacheck/umgebung.sh` die Zeile
   `# export KC_HOST=0.0.0.0` zu `export KC_HOST=0.0.0.0` machen. Ein erneuter Lauf von
   `install/04_klimacheck.sh` setzt sie wieder auf den Kommentar zurück; dann wiederholen oder beim Start
   `KC_HOST=0.0.0.0 web/starten.sh` schreiben.

3. Firewall, falls eine aktiv ist (`sudo ufw status`): Port 8008 nur für das lokale Netz öffnen, Netz
   anpassen:

   ```bash
   sudo ufw allow from 192.168.0.0/16 to any port 8008 proto tcp
   ```

4. Adresse des Servers notieren: `hostname` (Name, z. B. `hal2`) und `hostname -I` (IP-Adressen), falls der
   Name auf den anderen Rechnern nicht aufgelöst wird.

## Auf dem Server, bei jedem Start

Laufenden Server beenden (Strg+C im Terminal), dann:

```bash
~/dev/klimacheck/web/starten.sh
# KlimaCheck: http://hal2:8008 (im lokalen Netz; Schlüssel: KC_ZUGANG in …; Firewall-Port 8008/tcp)
```

Damit der Server weiterläuft, wenn das Terminal geschlossen wird: in `tmux` starten
(`tmux new -s klimacheck`, darin `web/starten.sh`, mit Strg+B, D lösen; zurück mit
`tmux attach -t klimacheck`). PALM-Läufe hängen nicht am Webserver: Sie laufen weiter, wenn der Server
neu startet.

Ohne Schlüssel startet `starten.sh` mit `KC_HOST=0.0.0.0` nicht und nennt den Grund.

## Auf dem anderen Rechner

1. Im Browser `http://hal2:8008` öffnen (oder `http://<IP>:8008`).
2. Die Seite „Anmelden“ fragt nach dem Zugangsschlüssel; eingeben. Der Browser merkt sich die Anmeldung
   30 Tage (Cookie mit einem aus dem Schlüssel abgeleiteten Merkmal, nicht dem Schlüssel selbst).
3. Arbeiten wie am Server. Unterschied: Im Log heißt „Im Editor öffnen“ hier „Herunterladen“; der
   QGIS-Export kommt als ZIP-Download auf diesen Rechner.

Prüfen ohne Browser, z. B. aus einem Skript:

```bash
curl -H "X-KC-Zugang: <Schlüssel>" http://hal2:8008/api/health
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

## Uni-Netz über VPN (Befund 15.11.2026)

hal2 hängt im WLAN (`wlo1`, 192.168.8.x) und über das VPN der Universität im Uni-Netz (`tun0`, 137.248.x; die
Adresse kann mit jeder VPN-Verbindung wechseln, `ip -4 addr show tun0`). Das Uni-Netz lässt Verbindungen zu einem
VPN-Client nur zu, wenn auch der aufrufende Rechner im VPN ist. Rechner ohne VPN erreichen hal2 nicht, auch
wenn der Server auf `0.0.0.0` lauscht und auf hal2 keine Firewall aktiv ist. Also:

- im selben WLAN: `http://<wlo1-Adresse>:8008`;
- aus dem Uni-Netz: beide Rechner im VPN, dann `http://<tun0-Adresse>:8008`;
- Dauerbetrieb für andere: feste Adresse für hal2 im Institutsnetz (Frage an das HRZ), keine Portweiterleitung
  (unverschlüsseltes HTTP mit gemeinsamem Schlüssel).

Ohne aktive Firewall (`sudo ufw status`: inactive) erreicht jeder den Server, der hal2 erreicht. Für längeren
Betrieb ufw einschalten und Port 8008 nur für die gewollten Netze öffnen (vorher `sudo ufw allow ssh`, falls
hal2 per ssh bedient wird).

## Zugang von außen: Optionen (offen, nachrangig; Stand 15.11.2026)

Historischer Stand 15.11.2026, vor dem optionalen Tokenzugang: nicht entschieden, nicht umgesetzt.
Der inzwischen ergänzte Anwendungszugang ist oben verlinkt; die folgende Liste dokumentiert die damaligen Optionen.
Ein Uni-Rechner braucht feste Adresse und Firewall-Freigabe vom HRZ; ein
DSL-Anschluss zuhause braucht eine öffentliche IPv4 (oft nicht vorhanden: DS-Lite, Carrier-NAT), und beides
verlangt öffentlich HTTPS und Konten statt eines gemeinsamen Schlüssels über HTTP. Ohne Portfreigabe denkbar:

| Weg | Passt für |
| --- | --- |
| Mesh-VPN (WireGuard-basiert), App auf hal2 und jedem Client | kleines festes Team; KlimaCheck unverändert |
| Tunnel von hal2 zu einem gemieteten Server mit HTTPS und Anmeldung | breiter Zugang; braucht Konten in KlimaCheck |
| Tunnel-Dienst eines Anbieters | schnell; Verkehr über den Anbieter, Datenschutz prüfen |
| Ergebnisse (Schicht 2, [Ablage](../ablage.md)) statisch spiegeln | nur Lesen und Herunterladen |
| Weboberfläche auf einer VM im Rechenzentrum, Rechnen auf hal2 | Dauerbetrieb; wieder HRZ |

Vorschlag: Mesh-VPN für das Team plus statische Spiegelung; öffentlicher Zugang (Schulklassen) als eigenes
Vorhaben mit HTTPS, Konten, Rollen und Datenschutzkonzept.

## Wenn es nicht geht

| Beobachtung | Ursache, Abhilfe |
| --- | --- |
| Browser erreicht den Server nicht (Zeitüberschreitung) | `KC_HOST` nicht gesetzt (Startmeldung nennt „nur dieser Rechner“) oder Firewall; Schritte 2 und 3 |
| Name `hal2` unbekannt | IP-Adresse aus `hostname -I` verwenden |
| „Zugangsschlüssel falsch“ | Schlüssel aus `umgebung.sh` genau übernehmen; nach einer Änderung Server neu starten |
| „Auf dem Server ist kein Zugangsschlüssel gesetzt“ | Server ohne `KC_ZUGANG` gestartet; Schritt 1, Neustart |
| Nach Neustart erneut Anmeldung verlangt | Schlüssel wurde geändert; neu anmelden |
