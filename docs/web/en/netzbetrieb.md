# KlimaCheck on a network: server and browser on separate computers

<!-- source-sha256: fd0f9c02675a0f701c79f893607d23c33d9a69c058997ec7fd75a7e55b5bb527 -->

KlimaCheck 0.3.0-rc listens on `127.0.0.1` only (`web/starten.sh`). Other computers reach the web server through an
HTTPS tunnel or proxy; in production this is the Cloudflare tunnel. Every request needs an
[account](../de/zugaenge.md) with username and password, or the admin sign-in, including on the server itself
([decision of 13 December 2026](../../../DECISIONS.md)). A short version is in the [user manual](anleitung.md), section 1.

## Removed on 13 December 2026

- the mode without sign-in and its switch `KC_PUBLIC_MODE`;
- the shared LAN key `KC_ZUGANG` with the `kc_zugang` cookie, the `X-KC-Zugang` header and the key page;
- any `KC_HOST` address other than `127.0.0.1`;
- access model 1 (tokens per person or group, self-registration, the direct link `/anmelden#token=…`,
  individual run grants).

If the environment contains `KC_PUBLIC_MODE` (whatever its value) or `KC_ZUGANG`, `web/starten.sh` stops. The message
names the file and line, in German and English, without the value. The installer also stops and no longer writes
these variables; `install/umgebung_ableiten.sh` does not copy them. To remove them:

```bash
python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung.sh             # lists the lines, changes nothing
python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung.sh --anwenden  # with backup and checksums
```

The script prints only line numbers and names, never values. The backup is stored in the backup location next to
the file as `sicherungen/<UTC time>-bereinigung/umgebung.sh` (section “Backups” below, kept for 30 days).

## On the server, at every start

In production the user service `klimacheck-web.service` starts the web server (see
[services](#services-and-availability-watchdog)). By hand:

```bash
~/dev/klimacheck/web/starten.sh
# KlimaCheck: http://127.0.0.1:8008 (this computer; other computers through an HTTPS tunnel or proxy)
```

Before starting, `web/starten.sh` checks the account file (`KC_BENUTZER`, default
`~/.config/klimacheck/benutzer_profile.json`). If it is missing, still uses model 1 or is invalid, the start stops
(exit 2). The message names the file and gives a hint, in German and English, without any contents. There is no
silent fallback to an empty file. The initial setup (`bash install/04_klimacheck.sh`) creates an empty account file
in access model 3; the admin then signs in and creates accounts and projects. A file in model 2 stops
the start with the conversion command.

Next, `web/starten.sh` checks the teaching profile file (`KC_PROFILE`, default
`$KC_DATEN/gemeinsam/unterrichtsprofile.json`). If it is missing, still contains the removed key `aktiv` or is
invalid, the start also stops (exit 2, German and English). The initial setup creates it from the bundled template;
`scripts/profildatei_umstellen.py` removes `aktiv` from an existing file or creates a missing one (dry run first;
with `--anwenden` it makes a backup and prints checksums).

PALM runs do not depend on the web server; they continue when the server restarts.

## From another computer

1. Open the public HTTPS address of the tunnel in the browser.
2. The “Sign in” page asks for the account's username and password; the admin signs in at `/admin`.
3. Work as on the server. Differences: in the log, “Open in editor” becomes “Download”, and the
   QGIS export arrives as a ZIP download on this computer.

## What to know

- The admin creates accounts ([accounts](../de/zugaenge.md)); what an account may do is set by its user template
  ([teaching profiles](../de/unterrichtsprofile.md)) and the account's own adjustments. Admin access is separate.
- Computation runs only on the server. All starts and batch cases share one queue; several cases compute at the
  same time when cores and memory suffice, otherwise they wait in their order. More browsers do not speed anything
  up; they share the machine.
- Sign-in is required on the server itself as well (`http://127.0.0.1:8008`). Admin actions still need the
  separate admin password.

## Provider details for your installation

Place the notices for your operation in a local directory and set
`KC_DATENSCHUTZ` in the web service environment to that directory.
Create `datenschutz.html` for German and optionally `datenschutz.en.html` for English.
The sign-in notice and its acknowledgement use these files.
Other provider details for the interface are taken from the JSON file `KC_IMPRESSUM`.

```bash
export KC_DATENSCHUTZ="$HOME/.config/klimacheck/datenschutz"
```

## Protection behind the tunnel (21 November 2026)

The tunnel delivers requests through `127.0.0.1`. By default, uvicorn uses the
sender address from `X-Forwarded-For` (`proxy_headers`,
`FORWARDED_ALLOW_IPS=127.0.0.1,::1`), so the app already sees the public address.
The following protections do not rely on this behaviour alone. See the [finding and correction](../../verteilter-betrieb.md#7-schutz).

- **Tunnel requests are treated as remote.** A request with a `Cf-Connecting-Ip`,
  `Cf-Ray`, `X-Forwarded-For` or `Forwarded` header is treated as originating
  outside the host (`zugang.lokal`), for example for “Open in editor”.
- **Sender address for restrictions and logs:** Requests from the local tunnel use
  `Cf-Connecting-Ip` (`zugang.absender`). The limit after five incorrect admin
  passwords per minute is thus applied per browser.
- **Dedicated session key:** `KC_SITZUNG_SCHLUESSEL` (at least 32 characters)
  signs administrator and user sessions. The administrator password is only
  stored as a hash in `KC_ADMIN_PASSWORT_HASH`. Both have been required since
  13 December 2026. If either is missing or invalid, `web/starten.sh` aborts
  with a message that names only the variable. A plain-text
  `KC_ADMIN_PASSWORT` is no longer accepted, not even as a session key.
  `scripts/umgebung_bereitschaft.py` reports both as “ok” or “nicht ok”
  without showing values.
- **No API documentation:** `/docs`, `/redoc` and `/openapi.json` do not exist,
  not even for signed-in users.
- **Sign-in attempts in the action log:** Every minute, one summary entry
  `anmeldeversuche` in `KC_PROTOKOLL` counts failed administrator and account
  sign-ins, new lockouts and rejected requests (429). Administrator sign-ins
  are recorded as `admin_angemeldet`. Neither includes the address or login.
- **Access log** (security trail): uvicorn writes the time (UTC), sender
  address, method, path without query and status to `KC_ZUGRIFFSPROTOKOLL` instead of the
  journal. The default is `zugriffe.log` next to `KC_PROTOKOLL` (mode 0600).
  The file is rotated daily at midnight UTC and kept for 14 days. Rotation and
  each start delete older files. The global journal retention is unchanged;
  access lines from before the switch remain in the journal until its
  retention removes them.
- **No identifiers in URLs:** The visit identifier is sent to `/api/profil` as
  the header `X-KC-Besuch`; the administration's learning path check takes the
  login in the body (`POST /api/admin/lernpfad/zugang`). No identifier therefore
  appears in the access log or in the tunnel's journal, which names the target
  URL when a request fails.
- **System journal with a time limit (system setting):** Otherwise journald
  limits retention by size only. A limit of 14 days covers lines from
  cloudflared, the watchdog and start-up messages. Set it once with root rights:
  ```bash
  sudo install -d -m 0755 /etc/systemd/journald.conf.d
  printf '[Journal]\nMaxRetentionSec=14day\n' | sudo tee /etc/systemd/journald.conf.d/klimacheck-frist.conf
  sudo systemctl restart systemd-journald
  ```
  Check without root:
  `systemd-analyze cat-config systemd/journald.conf | grep MaxRetentionSec`. If
  the limit is missing, `scripts/umgebung_bereitschaft.py` reports a note
  without failing the check.
- **Clean-up run:** At start-up and then daily, the server enforces all
  retention periods without any action by the administrator
  (`klimacheck_web/loeschlauf.py`, `KC_LOESCHLAUF=1` from `web/starten.sh`):
  entries with a login in the action log 90 days after the account's last
  sign-in, visit history 90 days, access log 14 days. Each run writes one
  `loeschlauf` entry to `KC_PROTOKOLL` with counts only. A failure appears in
  the journal and in the administration overview (account management, visits).
  To count in advance without changing anything:
  `PYTHONPATH=web python3 -B -m klimacheck_web.loeschlauf zaehlen <KC_PROTOKOLL>`.
- **Backups:** Copies of the account file, visit history, profile file, logs
  and environment file are kept only in the folder `sicherungen/` next to the
  file concerned, one folder `<UTC time>-<occasion>/` per backup with
  `SHA256SUMS` (`klimacheck_web/sicherungen.py`). The clean-up run deletes them
  30 days after creation, so a rollback from a backup is possible for 30 days.
  The operating scripts (`geheimnisse.py`, `umgebung_bereinigen.py`,
  `profildatei_umstellen.py`, installation assistant) back up there; in a
  maintenance window use
  `python3 scripts/sicherung.py sichern --anlass wartungsfenster <files>`. Older
  copies next to the files (`*.vor-*`, `*.modell1-*`, `sicherung-*/`) are moved
  there with the time from their name by
  `python3 scripts/sicherung.py einsammeln <folder>` (first without, then with
  `--anwenden`); `… bestand <location>` shows age and size, never contents.

For the one-time switch to a hash and key, run the command below and restart
the web server afterwards. This ends all sessions.

```bash
python3 scripts/geheimnisse.py adminpasswort --schreiben    # asks for a new password and creates its hash and a session key
```

When rewriting the environment file, `install/04_klimacheck.sh` keeps the
`KC_HOST`, `KC_PORT`, `KC_ADMIN_PASSWORT(_HASH)` and
`KC_SITZUNG_SCHLUESSEL` lines. It creates a session key if one is missing.

### Administration behind Cloudflare Access

Optionally, the administration area can also be locked in front of the
application. Only people who authenticate with Cloudflare Access can then reach
`/admin` and `/api/admin/*`. The administrator password remains a second step.
Since 13 December 2026 the watchdog checks the public route through
`/api/sprache/de`, so it needs no exception. The local check through
`127.0.0.1` does not pass through Cloudflare.

1. First install the new watchdog (`install/watchdog_einrichten.py`, see
   [Setup after approval](#setup-after-approval)). The old one still checks
   `/api/admin/session` publicly and would treat the tunnel as failing once the
   rule is active.
2. In the Cloudflare dashboard under Zero Trust, Access, Applications, create a
   “Self-hosted” application for the domain `palm.spatialmodeling.org` with the
   two paths `admin` and `api/admin/*`. Use one application for both paths, so
   that the administration page can also make its API calls after sign-in.
3. Add a policy with the action “Allow” and the administrators’ email addresses
   as the condition. A one-time PIN by email is sufficient as the sign-in method.
4. Check in a private browser window and with:

   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' https://palm.spatialmodeling.org/api/admin/session   # 302 or 403: Access is active
   curl -s -o /dev/null -w '%{http_code}\n' https://palm.spatialmodeling.org/api/sprache/de      # 200: application and watchdog path open
   ```

   The user interface and `/anmelden` remain reachable without Access. Then
   confirm that the watchdog journal
   (`journalctl -u klimacheck-tunnel-watchdog.service`) shows no 401/403 finding
   for a few minutes.

To revert, delete the Access application in the dashboard. Nothing changes in
KlimaCheck.

## External access: options (open, lower priority, as of 15 November 2026)

This section records options considered on 15 November 2026, before optional
token access. At that time they were undecided and unimplemented. The later
application-level access is linked above. A university computer needs a fixed
address and firewall clearance from university IT. Home DSL needs a public IPv4
address, which is often unavailable with DS-Lite or carrier NAT. For public
operation both require HTTPS and dedicated accounts. Options without port
forwarding were:

| Approach | Suitable for |
| --- | --- |
| WireGuard-based mesh VPN, app on klimacheck-server and each client | Small stable team, with KlimaCheck as deployed |
| Tunnel from klimacheck-server to a rented server with HTTPS and sign-in | Broader access, requires accounts in KlimaCheck |
| Provider-operated tunnel service | Quick setup. Traffic passes through the provider, so review data protection |
| Static mirror of results (layer 2, [Data storage](../../ablage.md)) | Read and download access |
| Web interface on a data centre VM, computation on klimacheck-server | Ongoing operation, involving university IT |

The proposal was a mesh VPN for the team and a static results mirror, with
public access for school classes as a separate project with HTTPS, accounts,
roles and a data protection plan.

## Troubleshooting

| Symptom | Cause and remedy |
| --- | --- |
| Start stops: “… sets `KC_PUBLIC_MODE` (or `KC_ZUGANG`), which is no longer supported” | Obsolete line; remove it with `scripts/umgebung_bereinigen.py` (the message contains the command) |
| Start stops: “… is set in the process environment” | Run `unset KC_PUBLIC_MODE` or `unset KC_ZUGANG` in the calling shell |
| Start stops: “KC_HOST=… is not allowed” | Remove `KC_HOST` or set `127.0.0.1`; other computers connect through a tunnel or proxy |
| Another computer cannot reach the server | Check the tunnel (`systemctl status cloudflared`, watchdog below) |
| Sign-in page instead of the interface, even on the server | Intended: sign in with username and password or as admin |

## Services and availability watchdog

**Status on 19 November 2026:** The service implementation has been prepared.
Independent security review and deployment remain separate open tasks.
The administrative commands below document the operator's manual work. Agents
may not escalate privileges, test privileged access or ask for passwords.
See the [working rules](../../../AGENTS.md#arbeitsweise).

### Common service commands

Run these in the repository as a regular user. The script requests `sudo` only
for required system service actions.

```bash
# In the KlimaCheck checkout
bash scripts/dienste.sh status
bash scripts/dienste.sh start
bash scripts/dienste.sh stop
bash scripts/dienste.sh neustart
```

`stop` first stops both watchdog timers and any checks in progress, then the
website and Cloudflare. `neustart` follows that order before starting the website,
tunnel and existing watchdog timers again. Simulations and batches keep running.
Before migrating to services, the script can control the standalone background
web process that belongs to this repository. It avoids broad process commands
such as `pkill` and `killall`. It explicitly reports watchdogs that are missing.

Once the external installation paths below have been approved, run this once:

```bash
bash scripts/dienste.sh einrichten
```

The script can also be invoked with `sudo`. It switches back to the original
`SUDO_USER` and sets that user's session bus to manage user services. In a root
shell without that context, explicitly name the regular account:

```bash
bash scripts/dienste.sh --nutzer kcbetrieb einrichten
```

The script rejects `root` as the web user. On another machine substitute the
regular login for `kcbetrieb`. The required administrative actions prompt for a
password in the terminal. The script does not store it.

Setup installs the prepared service files, enables continued operation after
sign-out and automatic startup, stops the individual old web process and starts
the suite under service management. This briefly restarts the web server and
tunnel. Existing service files with different contents are preserved. If the old
background web server is still running while a web unit exists but is inactive,
`start` refuses to start a second server and directs the operator to the one-time
migration.

### Individual services

A background process can run outside service management. The existing
Cloudflare tunnel is the system service `cloudflared.service`.
`Restart=on-failure` restarts a process that has exited with a failure. It does
not detect an active process that has lost its connection. `WatchdogSec` alone
also requires the monitored service to send suitable heartbeats. See the
[systemd documentation](../../literatur/literatur.md#systemd_service).

The new templates add the `klimacheck-web.service` user service and separate
watchdogs for the web server and tunnel. These only take effect after
installation and activation. The web service still uses `web/starten.sh` and
the existing `~/.config/klimacheck/umgebung.sh`, with the same sign-in process.
`KillMode=process` lets PALM and batch child processes continue during a web
server restart. Before the first start, stop the specific old web process on
port 8008 to free the port.

**Start lock (since 13 December 2026).** Before every start, including a restart
by the watchdog, `scripts/betriebsstand_pruefen.py` checks the production
worktree. If a tracked file differs from the commit, the service does not start
and the journal lists the files (`journalctl --user -u klimacheck-web`). Untracked
files do not count. To resolve it, save the changes (`git diff > file`), reset
them and start the service. A running service is not stopped; the lock applies
at the next start.

After setup, use these commands to manage the services:

```bash
systemctl --user start klimacheck-web.service
systemctl --user status klimacheck-web --no-pager
systemctl --user restart klimacheck-web
journalctl --user -u klimacheck-web -f
systemctl status cloudflared --no-pager
sudo systemctl restart cloudflared
journalctl -u cloudflared -f
```

### Checks and recovery

Operational settings call for one check per minute, three consecutive errors of
the same type before acting, a minimum interval of 15 minutes between actions
and at most three restart attempts in an hour. A measurement gap of more than
three minutes resets the error sequence. These settings are safeguards rather
than empirically optimised thresholds. Each DNS or HTTP check has a five-second
limit, including its resolver process.

| Finding | Behaviour |
| --- | --- |
| Local API responds correctly | Web process reachable. High load alone does not trigger a restart |
| Local API repeatedly unresponsive, no unusual load | Restart only the `klimacheck-web` user service |
| Public API responds correctly (`/api/sprache/de`, start of the language catalogue) | Public route reachable even if some tunnel metrics are missing |
| Public API fails, local API and independent internet check work | Apply the limited tunnel restart policy after consecutive errors |
| Internet check and public route fail | Log a network or DNS failure and avoid restart loops |
| Redirect, 401/403/404/429 | Log an access or configuration problem. A restart cannot change a security rule |
| High CPU, memory or I/O pressure | Log overload and defer automatic recovery |

The tunnel watchdog runs as a system service with a root-owned copy of the
script under `/usr/local/libexec`. It can restart only `cloudflared.service`.
The web watchdog runs as the user and can restart only that user's web service.
Both leave simulations, case startup, Wi-Fi and computer startup alone. A failed
state file results in no automatic action, and the restart limits stay in force.

Measurements include UTC time, time since the previous check, response times and
HTTP status, active tunnel connections, request counts, load, available RAM and
Linux PSI for CPU, memory and I/O. Response bodies, tokens, personal identifiers
and model fields are excluded from the logs. Request count differences show
actual traffic so that missing registration messages alone are insufficient
evidence of a complete outage. See the [Cloudflare documentation](../../literatur/literatur.md#cloudflare_tunnel_observability)
for the tunnel metrics.

The PSI safeguards use CPU waiting time of at least 50%, full memory pressure
of at least 5%, full I/O pressure of at least 20%, or actually available RAM
below 20% of total RAM. These assumptions avoid hasty restarts during load
spikes. Interface responsiveness and memory bandwidth can still be affected.

The watchdogs send no emails or other messages. Measurements are in the journal,
and the latest state is in a bounded JSON file. The watchdogs run on the same
computer. External alerting for a total host or internet outage requires a
separate outside check.

```bash
systemctl list-timers klimacheck-tunnel-watchdog.timer
journalctl -u klimacheck-tunnel-watchdog.service -f
systemctl --user list-timers klimacheck-web-watchdog.timer
journalctl --user -u klimacheck-web-watchdog.service -f
```

### Setup after approval

First prepare the package and observe without changing services:

```bash
python3 -B install/watchdog_einrichten.py --nutzer kcbetrieb --vorbereiten /tmp/kc-watchdog-paket
python3 -B scripts/netz_watchdog.py --rolle tunnel --zustand /tmp/kc-watchdog-probe.json
```

The package contains six specific files and a SHA-256 manifest. It preserves
existing destinations. Installation needs explicit approval for
`/usr/local/libexec/klimacheck-netz-watchdog.py`, the two
`klimacheck-tunnel-watchdog` units in `/etc/systemd/system/` and the three
web and watchdog units in `~/.config/systemd/user/`. The state files will
be in `/var/lib/klimacheck-watchdog/` and `~/.local/state/klimacheck-watchdog/`.

```bash
sudo python3 -B install/watchdog_einrichten.py --nutzer kcbetrieb --installieren
sudo systemctl daemon-reload
systemctl --user daemon-reload
# Only after stopping the specific old web process:
systemctl --user enable --now klimacheck-web.service klimacheck-web-watchdog.timer
sudo systemctl enable --now klimacheck-tunnel-watchdog.timer
```

The installer leaves activation to the operator and preserves existing service
files with different contents. For the user service to keep running after
sign-out, an existing user manager or an explicitly configured
`loginctl enable-linger kcbetrieb` is also required. This requires separate
operational approval. To pause automatic recovery, stop the relevant timers.
The two main services and PALM runs stay active.


### Templates and existing installation notices

Neutral HTML templates are provided in
[install/vorlagen/datenschutz.html](../../../install/vorlagen/datenschutz.html) and
[install/vorlagen/datenschutz.en.html](../../../install/vorlagen/datenschutz.en.html).
The operator completes their details in separate files under `KC_DATENSCHUTZ`.
The internal development repository retains its existing installation notices;
the reconciliation does not replace them with neutral templates. The public
copy supplies the general notices.
