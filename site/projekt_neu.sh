#!/usr/bin/env bash
# Ein Projekt neu rechnen, unbeaufsichtigt: warten, bis kein PALM-Lauf läuft und die Warteschlange leer ist,
# dann Basismodell neu bauen, Manifest schreiben, alten Batch löschen, Fälle neu anlegen (= einreihen;
# der Abarbeiter des Webservers rechnet sie, docs/laufverwaltung.md).
#   nohup site/projekt_neu.sh <projekt> [--klima <name>] [--rechnung <name>] > /dev/null 2>&1 &
# Protokoll: $KC_PALM_ARBEIT/projekt_neu_<projekt>.log. Bricht beim ersten Fehler ab.
set -uo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HIER/.." && pwd)"
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
# shellcheck disable=SC1090
[ -f "$U" ] && . "$U"
P="${1:?Projekt angeben}"; shift
PY="${KC_VENV:-$REPO/.venv}/bin/python"
L="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}/projekt_neu_$P.log"
log() { echo "$(date '+%F %T') $*" >> "$L"; }
txt() { PYTHONPATH="$REPO/web" "$PY" -m klimacheck_web.sprachmodul "$@"; }   # Sprachmodul, KC_SPRACHE
lauf() { log "\$ $*"; "$@" >> "$L" 2>&1 || { log "$(txt cli.rerun.failed)"; exit 1; }; }
cd "$REPO" || exit 2
# Batchname wie projekt.py faelle: <batch>_<klima>_<rechnung>
NAME="$("$PY" -c "import json,sys; sys.path.insert(0,'site/gemeinsam/scripts'); import projekt
r = projekt.lies(sys.argv[1]); a = sys.argv[2:]
k = a[a.index('--klima')+1] if '--klima' in a else None; e = a[a.index('--rechnung')+1] if '--rechnung' in a else None
t = '_'.join(x for x in (k, e) if x); print(r['batch'] + ('_' + t if t else ''))" "$P" "$@")" || exit 2
log "$(txt cli.rerun.start "project=$P" "batch=$NAME" "pid=$$" "code=$(git -C "$REPO" describe --always --dirty --abbrev=12)")"
belegt() { pgrep -x palm > /dev/null && return 0
  compgen -G "$(dirname "${KC_BATCHES:-$KC_DATEN/batches}")/warteschlange/*.json" > /dev/null && return 0; return 1; }
while belegt; do sleep 300; done
log "$(txt cli.rerun.host_free)"
lauf site/projekt.sh "$P" basis
lauf "$PY" site/gemeinsam/scripts/daten_manifest.py schreiben "projekte/$P"
if [ -d "${KC_BATCHES:-$KC_DATEN/batches}/$NAME" ]; then
  log "\$ klimacheck_web.batch loeschen $NAME"
  (cd web && "$PY" -m klimacheck_web.batch loeschen "$NAME") >> "$L" 2>&1 || { log "$(txt cli.rerun.delete_failed)"; exit 1; }
fi
lauf site/projekt.sh "$P" faelle "$@"
log "$(txt cli.rerun.queued "batch=$NAME" "command=(cd web && $PY -m klimacheck_web.warteschlange protokoll)")"
