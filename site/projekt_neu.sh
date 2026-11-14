#!/usr/bin/env bash
# Ein Projekt neu rechnen, unbeaufsichtigt: warten, bis kein PALM-Lauf und kein Batch mehr läuft,
# dann Basismodell neu bauen, Manifest schreiben, alten Batch löschen, Fälle neu anlegen und starten.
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
lauf() { log "\$ $*"; "$@" >> "$L" 2>&1 || { log "FEHLER, abgebrochen"; exit 1; }; }
cd "$REPO" || exit 2
# Batchname wie projekt.py faelle: <batch>_<klima>_<rechnung>
NAME="$("$PY" -c "import json,sys; sys.path.insert(0,'site/gemeinsam/scripts'); import projekt
r = projekt.lies(sys.argv[1]); a = sys.argv[2:]
k = a[a.index('--klima')+1] if '--klima' in a else None; e = a[a.index('--rechnung')+1] if '--rechnung' in a else None
t = '_'.join(x for x in (k, e) if x); print(r['batch'] + ('_' + t if t else ''))" "$P" "$@")" || exit 2
log "Start: Projekt $P, Batch $NAME, pid $$, Code $(git -C "$REPO" describe --always --dirty --abbrev=12)"
belegt() { pgrep -x palm > /dev/null && return 0
  for b in "${KC_BATCHES:-$KC_DATEN/batches}"/*/batch.pid; do
    [ -f "$b" ] && [ ! -f "$(dirname "$b")/ENDE" ] && kill -0 "$(cat "$b")" 2> /dev/null && return 0; done; return 1; }
while belegt; do sleep 300; done
log "Rechner frei"
lauf site/projekt.sh "$P" basis
lauf "$PY" site/gemeinsam/scripts/daten_manifest.py schreiben "projekte/$P"
if [ -d "${KC_BATCHES:-$KC_DATEN/batches}/$NAME" ]; then
  log "\$ klimacheck_web.batch loeschen $NAME"
  (cd web && "$PY" -m klimacheck_web.batch loeschen "$NAME") >> "$L" 2>&1 || { log "FEHLER beim Löschen"; exit 1; }
fi
lauf site/projekt.sh "$P" faelle "$@"
B="${KC_BATCHES:-$KC_DATEN/batches}/$NAME"
log "\$ nohup bash $B/starten.sh"
nohup bash "$B/starten.sh" > "$B/starten.out" 2>&1 &
log "Batch gestartet (pid $!); Verlauf: $B/batch.log"
