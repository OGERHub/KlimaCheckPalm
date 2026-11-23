# KlimaCheck on a local network: server and browser on separate computers

<!-- source-sha256: 933c17d40ed7d178b78c9d2f4d9addacec5dde1fd874d0f3f6ed90e42d6b0520 -->

Status as of 14 November 2026, version 0.9.18. The web server and PALM run on the
compute host (hal2). Use any other computer on the same network to open the
browser interface. The server address is set with `KC_HOST` for `web/starten.sh`.
The access key is `KC_ZUGANG` (`web/klimacheck_web/zugang.py`). See also the
[startup section of the manual](anleitung.md#2-getting-started).

Update from 17 November 2026: The LAN setup described here still applies.
For optional public token access behind the existing HTTPS tunnel, see
[individual access tokens](../de/unterrichtsprofile.md#individuelle-zugangstokens).
This mode must be enabled explicitly with `KC_PUBLIC_MODE=1` and requires
binding to `127.0.0.1`. Implementation left the existing tunnel installation
intact. The public deployment has yet to be checked.

## Direct sign-in link

Use the following format with a valid access key or personal token.

```text
https://SERVER/anmelden#token=TOKEN
```

The browser passes the token to the existing sign-in form and cleans the visible
URL. In shared access mode the ordinary POST and cookie sign-in follows
immediately. With public personal access the token is prefilled. The existing
notice still requires confirmation. An invalid key creates no session. The form
also accepts a token in the query string. Prefer the `#token=` fragment for links.
This grants no additional API access.

The feature becomes available after a regular web server restart. Existing
cookies, project boundaries and token checks still apply. The check on
19 November 2026 used dummy credentials in an isolated browser to go through
cookie sign-in, acknowledgement of the personal access notice and transfer from
the URL. It did not change any real access configuration or restart the production
server.

## On the server (hal2), once

1. Create the access key. `install/04_klimacheck.sh` rewrites the environment
   file, preserves the paths and any existing key, and generates a key if needed.

   ```bash
   cd ~/dev/klimacheck && bash install/04_klimacheck.sh
   grep KC_ZUGANG ~/.config/klimacheck/umgebung.sh      # show the key
   ```

2. Make the server accessible on the network. In
   `~/.config/klimacheck/umgebung.sh`, change `# export KC_HOST=0.0.0.0` to
   `export KC_HOST=0.0.0.0`. Rerunning `install/04_klimacheck.sh` comments it
   out again. Repeat the edit or start with `KC_HOST=0.0.0.0 web/starten.sh`.

3. If a firewall is active (`sudo ufw status`), allow port 8008 from the local
   network only. Adjust the subnet to match your network.

   ```bash
   sudo ufw allow from 192.168.0.0/16 to any port 8008 proto tcp
   ```

4. Note the server address. Use `hostname` to get the name, for example `hal2`,
   and `hostname -I` for IP addresses if the other computers cannot resolve it.

## On the server, at every start

Stop the running server with Ctrl+C in the terminal, then run:

```bash
~/dev/klimacheck/web/starten.sh
# KlimaCheck: http://hal2:8008 (LAN; key: KC_ZUGANG in …; firewall port 8008/tcp)
```

To keep the server running after closing the terminal, start it in `tmux`.
Run `tmux new -s klimacheck`, then `web/starten.sh`. Detach with Ctrl+B, D and
return with `tmux attach -t klimacheck`. PALM runs are independent of the web
server and keep running during a web server restart.

With `KC_HOST=0.0.0.0` and no key, `starten.sh` exits and explains why.

## On the other computer

1. Open `http://hal2:8008` or `http://<IP>:8008` in a browser.
2. Enter the access key on the **Sign in** page. The browser remembers the
   sign-in for 30 days. The cookie contains a value derived from the key.
3. Use the interface as on the server. In the logs, **Download** takes the place
   of **Open in editor**. The QGIS export downloads to this computer as a ZIP.

To check without a browser, for example from a script:

```bash
curl -H "X-KC-Zugang: <Schlüssel>" http://hal2:8008/api/health
```

## What to know

- LAN access uses a shared key. The separate administrator login
  (`KC_ADMIN_PASSWORT`) and active [teaching profile](../de/unterrichtsprofile.md)
  determine administrative access and the projects, tools, analyses and actions
  available to browsers outside an administrator session. In LAN mode the profile
  applies globally. Individual token assignments are part of the separate public
  mode. Initially the compatible open profile is active.
- In the sequential setup described here, all computation takes place on the
  server, one run at a time. A batch waits until no other PALM simulation is
  running. Multiple browsers share the same host and do not speed up runs.
- The connection uses unencrypted HTTP. Run it only in a trusted local network
  and keep it inaccessible from the internet.
- To change the key, edit the `KC_ZUGANG` line in `umgebung.sh` and restart the
  server. All previous sign-ins expire.
- On the server itself (`http://127.0.0.1:8008`), no LAN key is needed. Admin
  actions still require the separate admin password.

## University network over VPN (finding from 15 November 2026)

hal2 is connected to Wi-Fi (`wlo1`, 192.168.8.x) and to the university network
through its VPN (`tun0`, 137.248.x). The address can change on each VPN
connection. Check with `ip -4 addr show tun0`. The university network allows
connections to a VPN client only from a computer also on the VPN. A computer
outside the VPN cannot reach hal2 through that network even when the server
listens on `0.0.0.0` and hal2 has no active firewall.

- On the same Wi-Fi, use `http://<wlo1-Adresse>:8008`.
- From the university network, connect both computers to the VPN and use
  `http://<tun0-Adresse>:8008`.
- For ongoing access by others, ask university IT for a fixed address on the
  institute network. Avoid port forwarding because the connection is unencrypted
  HTTP with a shared key.

With the firewall inactive (`sudo ufw status` shows inactive), anyone who can
reach hal2 can reach the server. For longer operation, enable ufw and allow port
8008 from the intended networks only. If hal2 is administered over SSH, allow
SSH first with `sudo ufw allow ssh`.

## Protection behind the tunnel (21 November 2026)

The tunnel delivers requests through `127.0.0.1`. By default, uvicorn uses the
sender address from `X-Forwarded-For` (`proxy_headers`,
`FORWARDED_ALLOW_IPS=127.0.0.1,::1`), so the app already sees the public address.
The following protections apply independently of this behaviour and of
`KC_PUBLIC_MODE`. See the [finding and correction](../../verteilter-betrieb.md#7-schutz).

- **Tunnel requests are treated as remote.** A request with a `Cf-Connecting-Ip`,
  `Cf-Ray`, `X-Forwarded-For` or `Forwarded` header is treated as originating
  outside the host (`zugang.lokal`). In LAN mode it requires the access key even
  if it arrives from `127.0.0.1`.
- **Sender address for restrictions and logs:** Requests from the local tunnel use
  `Cf-Connecting-Ip` (`zugang.absender`). The limit after five incorrect admin
  passwords per minute is thus applied per browser.
- **Dedicated session key:** `KC_SITZUNG_SCHLUESSEL` signs administrator and user
  sessions. The administrator password is stored as `KC_ADMIN_PASSWORT_HASH`.
  While no session key is configured, the legacy behaviour uses the plaintext
  password as the key. `web/starten.sh` reports this in public mode.

For the one-time switch, run the command below and restart the web server
afterwards. This ends all sessions.

```bash
python3 scripts/geheimnisse.py adminpasswort --schreiben    # asks for a new password and creates its hash and a session key
```

When rewriting the environment file, `install/04_klimacheck.sh` keeps the
`KC_PUBLIC_MODE`, `KC_HOST`, `KC_PORT`, `KC_ADMIN_PASSWORT(_HASH)` and
`KC_SITZUNG_SCHLUESSEL` lines. It creates a session key if one is missing.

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
| WireGuard-based mesh VPN, app on hal2 and each client | Small stable team, with KlimaCheck as deployed |
| Tunnel from hal2 to a rented server with HTTPS and sign-in | Broader access, requires accounts in KlimaCheck |
| Provider-operated tunnel service | Quick setup. Traffic passes through the provider, so review data protection |
| Static mirror of results (layer 2, [Data storage](../../ablage.md)) | Read and download access |
| Web interface on a data centre VM, computation on hal2 | Ongoing operation, involving university IT |

The proposal was a mesh VPN for the team and a static results mirror, with
public access for school classes as a separate project with HTTPS, accounts,
roles and a data protection plan.

## Troubleshooting

| Symptom | Cause and remedy |
| --- | --- |
| Browser times out reaching the server | `KC_HOST` is unset (the startup message says “this computer only”) or the firewall blocks it. See steps 2 and 3 |
| Host name `hal2` is unknown | Use the IP address from `hostname -I` |
| “Incorrect access key” | Copy the exact key from `umgebung.sh`. Restart the server after a change |
| “No access key configured on the server” | The server was started without `KC_ZUGANG`. See step 1 and restart |
| Sign-in requested again after restart | The key changed. Sign in again |

## Services and availability watchdog

**Status on 19 November 2026:** The service implementation has been prepared.
Independent security review and deployment remain separate open tasks.
The administrative commands below document the operator's manual work. Agents
may not escalate privileges, test privileged access or ask for passwords.
See the [working rules](../../../AGENTS.md#arbeitsweise) and the
[work continuation notes](../../arbeitsfortsetzung.md) for the incident and open
diagnosis of the thread stall.

### Common service commands

Run these in the repository as a regular user. The script requests `sudo` only
for required system service actions.

```bash
cd /home/creu/dev/klimacheck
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
bash scripts/dienste.sh --nutzer creu einrichten
```

The script rejects `root` as the web user. On another machine substitute the
regular login for `creu`. The required administrative actions prompt for a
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

After setup, use these commands to manage the services:

```bash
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
| Public API responds correctly | Public route reachable even if some tunnel metrics are missing |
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
python3 -B install/watchdog_einrichten.py --nutzer creu --vorbereiten /tmp/kc-watchdog-paket
python3 -B scripts/netz_watchdog.py --rolle tunnel --zustand /tmp/kc-watchdog-probe.json
```

The package contains six specific files and a SHA-256 manifest. It preserves
existing destinations. Installation needs explicit approval for
`/usr/local/libexec/klimacheck-netz-watchdog.py`, the two
`klimacheck-tunnel-watchdog` units in `/etc/systemd/system/` and the three
web and watchdog units in `~/.config/systemd/user/`. The state files will
be in `/var/lib/klimacheck-watchdog/` and `~/.local/state/klimacheck-watchdog/`.

```bash
sudo python3 -B install/watchdog_einrichten.py --nutzer creu --installieren
sudo systemctl daemon-reload
systemctl --user daemon-reload
# Only after stopping the specific old web process:
systemctl --user enable --now klimacheck-web.service klimacheck-web-watchdog.timer
sudo systemctl enable --now klimacheck-tunnel-watchdog.timer
```

The installer leaves activation to the operator and preserves existing service
files with different contents. For the user service to keep running after
sign-out, an existing user manager or an explicitly configured
`loginctl enable-linger creu` is also required. This requires separate
operational approval. To pause automatic recovery, stop the relevant timers.
The two main services and PALM runs stay active.
