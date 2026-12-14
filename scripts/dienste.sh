#!/usr/bin/env bash
# Website, Tunnel und Watchdogs steuern. Modellrechnungen bleiben unabhängig.
set -euo pipefail
KC_DIENSTE_REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

hilfe() {
  cat <<'TEXT'
Aufruf: bash scripts/dienste.sh [--nutzer LOGIN] start|stop|neustart|status|einrichten

  start       Website, Cloudflare und vorhandene Watchdogs starten
  stop        Erst Watchdogs, dann Website und Cloudflare stoppen
  neustart    Gesamte Web-/Tunnel-Suite stoppen und wieder starten
  status      Dienstzustände und bisherigen Web-Hintergrundprozess anzeigen
  einrichten  Dienstdateien installieren und Suite auf die Dienste umstellen (sudo)

PALM-Simulationen und Batchrechnungen werden nicht beendet oder neu gestartet.
Vor der ersten Einrichtung externe Installationspfade gemäß AGENTS.local.md freigeben.
Ein sudo-Aufruf verwendet den ursprünglichen Nutzer. In einer Root-Shell ohne
SUDO_USER den Zielnutzer ausdrücklich angeben, z. B. --nutzer kcbetrieb einrichten.
TEXT
}

# Auch nach sudo müssen systemctl --user und Webprozesse zum normalen Login gehören.
KC_DIENSTE_ZIEL=""
if [[ "${1:-}" == --nutzer ]]; then
  if [[ $# -lt 3 || -z "$2" ]]; then hilfe >&2; exit 2; fi
  KC_DIENSTE_ZIEL="$2"
  shift 2
fi
case "${1:-}" in -h|--help|hilfe) hilfe; exit 0 ;; esac
if [[ "$(id -u)" == 0 ]]; then
  KC_DIENSTE_ZIEL="${KC_DIENSTE_ZIEL:-${SUDO_USER:-}}"
  if [[ -z "$KC_DIENSTE_ZIEL" || "$KC_DIENSTE_ZIEL" == root ]]; then
    echo 'Zielnutzer fehlt. Als normaler Nutzer ausführen oder z. B.: bash scripts/dienste.sh --nutzer kcbetrieb einrichten' >&2
    exit 2
  fi
  if ! KC_DIENSTE_UID="$(id -u "$KC_DIENSTE_ZIEL" 2>/dev/null)" || [[ "$KC_DIENSTE_UID" == 0 ]]; then
    echo 'Der Zielnutzer muss ein vorhandener normaler Login sein.' >&2
    exit 2
  fi
  exec runuser -u "$KC_DIENSTE_ZIEL" -- env \
    "XDG_RUNTIME_DIR=/run/user/$KC_DIENSTE_UID" \
    "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$KC_DIENSTE_UID/bus" \
    bash "$KC_DIENSTE_REPO/scripts/dienste.sh" "$@"
fi
KC_DIENSTE_NUTZER="$(id -un)"
if [[ -n "$KC_DIENSTE_ZIEL" && "$KC_DIENSTE_ZIEL" != "$KC_DIENSTE_NUTZER" ]]; then
  echo 'Einen anderen Nutzer bitte ausdrücklich über sudo und --nutzer auswählen.' >&2
  exit 2
fi

unit_da() {
  local kontext="$1" name="$2" zustand
  if [[ "$kontext" == user ]]; then
    zustand="$(systemctl --user show "$name" --property=LoadState --value 2>/dev/null || true)"
  else
    zustand="$(systemctl show "$name" --property=LoadState --value 2>/dev/null || true)"
  fi
  [[ "$zustand" == loaded ]]
}

web_hintergrund() {
  python3 - "$KC_DIENSTE_REPO" "$1" <<'PY'
from pathlib import Path
import os, signal, socket, subprocess, sys, time, urllib.request

repo, aktion = Path(sys.argv[1]), sys.argv[2]
def daten(p):
    try:
        if p.stat().st_uid != os.getuid(): return None
        a = [os.fsdecode(x) for x in (p/'cmdline').read_bytes().split(b'\0') if x]
        if 'klimacheck_web.server:app' not in a or '--port' not in a: return None
        if a[a.index('--port')+1] != '8008' or (p/'cwd').resolve() != repo/'web': return None
        s = (p/'stat').read_text().rsplit(')', 1)[1].split()
        return None if s[0] == 'Z' else (int(p.name), s[19])
    except (OSError, IndexError): return None
treffer = [d for p in Path('/proc').iterdir() if p.name.isdigit() and (d := daten(p))]
if len(treffer) > 1:
    raise SystemExit('Mehrere Webprozesse gefunden; bitte einzeln prüfen. Keine Änderung vorgenommen.')
if aktion == 'status':
    print('Webprozess: PID '+str(treffer[0][0]) if treffer else 'Kein eigener Web-Hintergrundprozess gefunden.')
elif aktion == 'vorhanden':
    raise SystemExit(0 if treffer else 1)
elif aktion == 'stop':
    for pid, start in treffer:
        p = Path('/proc')/str(pid)
        if daten(p) != (pid, start): raise SystemExit('Webprozess wurde inzwischen ersetzt; Stopp abgebrochen.')
        os.kill(pid, signal.SIGTERM)  # nur diese PID, niemals ihre Prozessgruppe
        for _ in range(100):
            if daten(p) is None: break
            time.sleep(.1)
        else: raise SystemExit('Webprozess beendet sich noch nicht; kein hartes Signal gesendet.')
        print('Web-Hintergrundprozess beendet.')
elif aktion == 'start':
    if treffer:
        print('Webserver läuft bereits (PID '+str(treffer[0][0])+').')
        raise SystemExit(0)
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(('127.0.0.1', 8008)) == 0:
            raise SystemExit('Port 8008 ist durch einen anderen Prozess belegt; kein Doppelstart.')
    ordner = Path.home()/'.local/state/klimacheck'
    ordner.mkdir(parents=True, exist_ok=True)
    log = ordner/'web.log'
    with log.open('ab') as f:
        kind = subprocess.Popen(['bash', str(repo/'web/starten.sh')], cwd=repo/'web',
            stdin=subprocess.DEVNULL, stdout=f, stderr=f, start_new_session=True)
    for _ in range(50):
        try:
            with urllib.request.urlopen('http://127.0.0.1:8008/api/admin/session', timeout=1) as r:
                if r.status == 200:
                    print('Webserver gestartet (PID '+str(kind.pid)+'). Protokoll: '+str(log))
                    break
        except OSError: pass
        if kind.poll() is not None: raise SystemExit('Webserverstart fehlgeschlagen. Protokoll: '+str(log))
        time.sleep(.2)
    else: raise SystemExit('Webserver antwortet noch nicht. Protokoll: '+str(log))
PY
}

watchdogs_stoppen() {
  if unit_da user klimacheck-web-watchdog.timer; then
    systemctl --user stop klimacheck-web-watchdog.timer klimacheck-web-watchdog.service
  fi
  if unit_da system klimacheck-tunnel-watchdog.timer; then
    sudo systemctl stop klimacheck-tunnel-watchdog.timer klimacheck-tunnel-watchdog.service
  fi
}

starten() {
  if unit_da user klimacheck-web.service; then
    if ! systemctl --user is-active --quiet klimacheck-web.service && web_hintergrund vorhanden; then
      echo 'Der alte Web-Hintergrundprozess läuft noch. Für die einmalige Übernahme »einrichten« oder »neustart« verwenden.' >&2
      return 1
    fi
    systemctl --user start klimacheck-web.service
  else
    web_hintergrund start
  fi
  sudo systemctl start cloudflared.service
  if unit_da user klimacheck-web-watchdog.timer; then
    systemctl --user start klimacheck-web-watchdog.timer
  else
    echo 'Web-Watchdog noch nicht eingerichtet.'
  fi
  if unit_da system klimacheck-tunnel-watchdog.timer; then
    sudo systemctl start klimacheck-tunnel-watchdog.timer
  else
    echo 'Tunnel-Watchdog noch nicht eingerichtet.'
  fi
}

stoppen() {
  watchdogs_stoppen
  if unit_da user klimacheck-web.service; then
    systemctl --user stop klimacheck-web.service
  fi
  web_hintergrund stop
  sudo systemctl stop cloudflared.service
}

status() {
  systemctl --no-pager --full status cloudflared.service || true
  for name in klimacheck-web.service klimacheck-web-watchdog.timer; do
    if unit_da user "$name"; then systemctl --user --no-pager status "$name" || true; fi
  done
  if unit_da system klimacheck-tunnel-watchdog.timer; then
    systemctl --no-pager status klimacheck-tunnel-watchdog.timer || true
  fi
  web_hintergrund status
}

einrichten() {
  sudo python3 -B "$KC_DIENSTE_REPO/install/watchdog_einrichten.py" --nutzer "$KC_DIENSTE_NUTZER" --installieren
  sudo systemctl daemon-reload
  systemctl --user daemon-reload
  sudo loginctl enable-linger "$KC_DIENSTE_NUTZER"
  systemctl --user enable klimacheck-web.service klimacheck-web-watchdog.timer
  sudo systemctl enable cloudflared.service klimacheck-tunnel-watchdog.timer
  stoppen
  starten
}

case "${1:-status}" in
  -h|--help|hilfe) hilfe ;;
  start) starten ;;
  stop) stoppen ;;
  neustart|restart) stoppen; starten ;;
  status) status ;;
  einrichten) einrichten ;;
  *) hilfe >&2; exit 2 ;;
esac
