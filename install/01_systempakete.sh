#!/bin/bash
# Systempakete für PALM, PALM-meteo und KlimaCheck (Debian/Ubuntu, apt).
#   bash install/01_systempakete.sh          # zeigt den apt-Befehl und was fehlt
#   bash install/01_systempakete.sh --ja     # installiert mit sudo
# Andere Distributionen: dieselben Pakete unter den dortigen Namen installieren.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
PAKETE=(build-essential gfortran cmake make git curl patch
        openmpi-bin libopenmpi-dev
        libnetcdf-dev libnetcdff-dev netcdf-bin
        libfftw3-dev
        python3 python3-venv python3-pip python3-dev
        gdal-bin libgdal-dev)
log "Systempakete prüfen (dpkg)"
fehlt=()
for p in "${PAKETE[@]}"; do dpkg -s "$p" > /dev/null 2>&1 || fehlt+=("$p"); done
if [ ${#fehlt[@]} -eq 0 ]; then log "alle Systempakete vorhanden"; exit 0; fi
log "fehlend: ${fehlt[*]}"
befehl=(sudo apt-get install -y "${fehlt[@]}")
if [ "${1:-}" = "--ja" ]; then
  lauf sudo apt-get update
  lauf "${befehl[@]}"
else
  echo "Installieren mit:  ${befehl[*]}"
  echo "oder:              bash $0 --ja"
  exit 3
fi
