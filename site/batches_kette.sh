#!/usr/bin/env bash
# Batches in fester Reihenfolge nacheinander rechnen (docs/werkzeuge.md).
# Die Sperre KC_BATCHES/.rechner.lock sorgt nur dafür, dass immer nur ein Batch rechnet, nicht für die
# Reihenfolge, wenn mehrere warten. Diese Kette startet die genannten Batches einzeln und wartet jeweils
# auf das Ende; danach legt sie die Ergebnisse des Batches ab (klimacheck_web.ablegen --batch). Übersprungen wird, was schon beendet ist (ENDE) oder läuft bzw. lief (batch.pid).
#
#   site/batches_kette.sh <batch> [<batch> …]      # Namen wie in KC_BATCHES, Reihenfolge = Rechenreihenfolge
#   site/batches_kette.sh --trocken <batch> …       # nur zeigen
#   nohup site/batches_kette.sh <batch> … > $KC_BATCHES/kette_$(date +%H%M).out 2>&1 &
#
# Ein schon rechnender Batch hält die Sperre; der erste Batch der Kette wartet dann darauf.
set -uo pipefail
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
# shellcheck disable=SC1090
[ -f "$U" ] && . "$U"
B="${KC_BATCHES:-${KC_DATEN:?KC_DATEN nicht gesetzt}/batches}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WEB="$REPO/web"
PY="${KC_VENV:-$REPO/.venv}/bin/python"
TROCKEN=
[ "${1:-}" = "--trocken" ] && { TROCKEN=1; shift; }
[ $# -gt 0 ] || { sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
for n in "$@"; do [ -f "$B/$n/starten.sh" ] || { echo "kein Batch $B/$n" >&2; exit 2; }; done
for n in "$@"; do
  d="$B/$n"
  if [ -e "$d/ENDE" ]; then echo "$(date -u +%FT%TZ)  $n: schon beendet, übersprungen"; continue; fi
  if [ -e "$d/batch.pid" ]; then echo "$(date -u +%FT%TZ)  $n: läuft oder lief schon (batch.pid), übersprungen"; continue; fi
  echo "$(date -u +%FT%TZ)  $n: Start"
  [ -n "$TROCKEN" ] && continue
  bash "$d/starten.sh" > "$d/starten.out" 2>&1
  echo "$(date -u +%FT%TZ)  $n: Ende (rc $?)"
  # Ergebnisse der fertigen Fälle in den Datenordner (docs/ablage.md, Schicht 2); auch für Batches, deren
  # starten.sh das noch nicht selbst tut. Schon abgelegte Fälle bleiben unverändert.
  ( cd "$WEB" && "$PY" -m klimacheck_web.ablegen --batch "$n" --git ) >> "$d/ablegen.log" 2>&1 \
    && echo "$(date -u +%FT%TZ)  $n: Ergebnisse abgelegt" \
    || echo "$(date -u +%FT%TZ)  $n: Ablegen fehlgeschlagen, siehe $d/ablegen.log"
done
# Schlussrunde: auch übersprungene Batches (vorher gestartet, z. B. aus der Oberfläche) ablegen
[ -n "$TROCKEN" ] && exit 0
for n in "$@"; do
  ( cd "$WEB" && "$PY" -m klimacheck_web.ablegen --batch "$n" --git ) >> "$B/$n/ablegen.log" 2>&1 || true
done
echo "$(date -u +%FT%TZ)  Kette fertig, Ergebnisse abgelegt"
