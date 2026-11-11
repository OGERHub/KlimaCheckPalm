#!/bin/bash
# Auf dem alten Rechner: Standortpakete, Szenarien und Wetterprofile in ein Archiv packen.
# Nicht dabei: PALM-Läufe (JOBS), Batches, Protokolle. Auf dem neuen Rechner:
#   tar -xzf klimacheck_daten_<datum>.tar.gz -C ~/dev
set -euo pipefail
source "$(dirname "$0")/lib.sh"
ziel="${1:-$PWD/klimacheck_daten_$(date +%Y-%m-%d).tar.gz}"
cd "$(dirname "$KC_DATEN")"
teile=()
for t in pakete szenarien antriebe; do [ -d "$(basename "$KC_DATEN")/$t" ] && teile+=("$(basename "$KC_DATEN")/$t"); done
[ ${#teile[@]} -gt 0 ] || fehler "nichts zu packen unter $KC_DATEN"
lauf tar -czf "$ziel" "${teile[@]}"
log "Archiv: $ziel ($(du -h "$ziel" | cut -f1)); auf dem neuen Rechner: tar -xzf $(basename "$ziel") -C $(dirname "$KC_DATEN")"
