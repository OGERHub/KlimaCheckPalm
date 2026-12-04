#!/bin/bash
# Burntest Stufe D. Ohne Angabe nur die verkürzte Probe (Wind 180°: LES Ist/Birken 11–14 Uhr,
# Oberfläche Ist/Birken/Tartan);
# mit --rest der Rest von Stufe D, aber nur wenn beide Probe-LES fertig sind (Entscheidung Projektleiter
# 13.11.2026: erst die Probe auswerten, der Rest belegt den Rechner etwa zehn Tage).
# Fertige Läufe überspringt burntest.py. Wartet, solange ein anderer Burntest läuft. Pfade aus der
# Umgebungsdatei (install/04_klimacheck.sh). Protokoll: $KC_PALM_ARBEIT/BURNTEST/logs/stufe_d*.log
#   nohup bash validation/palm/burntest/stufe_d.sh > /dev/null 2>&1 &          # Probe
#   nohup bash validation/palm/burntest/stufe_d.sh --rest > /dev/null 2>&1 &   # Rest, nach der Probe
set -u
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
# shellcheck disable=SC1090
[ -f "$U" ] && . "$U"
HIER="$(cd "$(dirname "$0")" && pwd)"
R="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}"
P="${KC_PYTHON:-$HIER/../../../.venv/bin/python}"
L="$R/BURNTEST/logs"
mkdir -p "$L"
PROBE=dk_r180_ist_les,dk_r180_birken3_les,d_r180_ist_ofl,d_r180_birken3_ofl,d_r180_tartan_sand_ofl
log() { echo "$(date '+%F %T') $*" | tee -a "$L/stufe_d.log"; }
cd "$HIER" || exit 1
while pgrep -f "burntest.py laufen" > /dev/null; do log "anderer Burntest läuft, warte 5 min"; sleep 300; done
CODE="$(git -C "$HIER" describe --always --dirty --abbrev=12)"
if [ "${1:-}" != "--rest" ]; then
  log "D-Probe startet (pid $$, Paket ${KC_PAKETE:-Vorgabe}/legacy_hof, Code $CODE)"
  "$P" burntest.py laufen --stufen D --nur "$PROBE" > "$L/stufe_d_probe.log" 2>&1
  log "D-Probe beendet; Rest erst nach Auswertung: stufe_d.sh --rest"
  exit 0
fi
for l in dk_r180_ist_les dk_r180_birken3_les; do
  grep -q '"status": "fertig"' "$R/BURNTEST/$l.json" 2> /dev/null || { log "Probe $l nicht fertig, Rest von Stufe D nicht gestartet"; exit 2; }
done
log "Rest von Stufe D startet (pid $$, Code $CODE)"
"$P" burntest.py laufen --stufen D > "$L/stufe_d_rest.log" 2>&1
log "Stufe D beendet"
