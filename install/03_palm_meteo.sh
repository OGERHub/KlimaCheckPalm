#!/bin/bash
# PALM-meteo aus dem PALM-Quelltext kopieren, eigene venv anlegen (PALM-meteo-Skript setup),
# KlimaCheck-Korrekturen anwenden (install/patches, GPL-3.0-or-later).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
QUELLE="$KC_PALM_SRC/packages/dynamic_driver/palm_meteo"
PATCH="$KC_REPO/install/patches/palm_meteo_25.10.1_klimacheck.patch"
[ -d "$QUELLE" ] || fehler "PALM-meteo fehlt in $QUELLE (erst install/02_palm.sh)"
if [ -d "$KC_PMETEO/palmmeteo" ]; then
  log "PALM-meteo vorhanden: $KC_PMETEO"
else
  lauf cp -r "$QUELLE" "$KC_PMETEO"
fi
cd "$KC_PMETEO"
if patch -p1 -R --dry-run -s < "$PATCH" > /dev/null 2>&1; then
  log "KlimaCheck-Korrekturen schon angewendet"
else
  lauf patch -p1 -b -z .orig -i "$PATCH"
fi
[ -x "$KC_PMETEO_VENV/bin/python" ] || lauf sh ./setup
. "$KC_PMETEO_VENV/bin/activate"
command -v pmeteo > /dev/null && python3 -c "import palmmeteo" || { deactivate; fehler "pmeteo fehlt in der venv"; }
deactivate
log "PALM-meteo bereit: $KC_PMETEO_VENV/bin/pmeteo"
