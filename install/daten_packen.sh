#!/bin/bash
# Auf dem alten Rechner: Datenordner (KC_DATEN) in ein Archiv packen: Projekte, Gemeinsames,
# Altablage (Pakete, Szenarien), git-Verlauf und .gitignore (docs/ablage.md).
# Nicht dabei: PALM-Läufe (JOBS), Batches, Protokolle. Auf dem neuen Rechner in den Elternordner
# der gewünschten Wurzel entpacken und KC_DATEN dorthin setzen:
#   tar -xzf klimacheck_daten_<datum>.tar.gz -C <elternordner>
set -euo pipefail
source "$(dirname "$0")/lib.sh"
install_vorgaben
ziel="${1:-$PWD/klimacheck_daten_$(date +%Y-%m-%d).tar.gz}"
cd "$(dirname "$KC_DATEN")"
teile=()
for t in projekte gemeinsam pakete szenarien antriebe .git .gitignore; do [ -e "$(basename "$KC_DATEN")/$t" ] && teile+=("$(basename "$KC_DATEN")/$t"); done
[ ${#teile[@]} -gt 0 ] || fehler "nichts zu packen unter $KC_DATEN"
lauf tar -czf "$ziel" "${teile[@]}"
log "Archiv: $ziel ($(du -h "$ziel" | cut -f1)); auf dem neuen Rechner: tar -xzf $(basename "$ziel") -C $(dirname "$KC_DATEN")"
