#!/bin/bash
# PALM-meteo aus dem PALM-Quelltext kopieren, eigene venv anlegen (PALM-meteo-Skript setup),
# KlimaCheck-Korrekturen anwenden (install/patches, GPL-3.0-or-later).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
QUELLE="$KC_PALM_SRC/packages/dynamic_driver/palm_meteo"
PATCHDIR="$KC_REPO/install/patches"
[ -d "$QUELLE" ] || fehler "PALM-meteo fehlt in $QUELLE (erst install/02_palm.sh)"
if [ -d "$KC_PMETEO/palmmeteo" ]; then
  log "PALM-meteo vorhanden: $KC_PMETEO"
else
  lauf cp -r "$QUELLE" "$KC_PMETEO"
fi
cd "$KC_PMETEO"
for name in palm_meteo_25.10.1_klimacheck.patch palm_meteo_lad_modellgitter.patch; do
  patchdatei="$PATCHDIR/$name"
  if patch -p1 -R --dry-run -s < "$patchdatei" > /dev/null 2>&1; then
    log "PALM-meteo-Patch schon angewendet: $name"
  else
    lauf patch -p1 -b -z .orig -i "$patchdatei"
  fi
done
[ -x "$KC_PMETEO_VENV/bin/python" ] || lauf sh ./setup
. "$KC_PMETEO_VENV/bin/activate"
command -v pmeteo > /dev/null && python3 -c "import palmmeteo" || { deactivate; fehler "pmeteo fehlt in der venv"; }
deactivate
log "PALM-meteo bereit: $KC_PMETEO_VENV/bin/pmeteo"
