#!/bin/bash
# PALM-meteo aus dem PALM-Quelltext kopieren, eigene venv anlegen (PALM-meteo-Skript setup),
# KlimaCheck-Korrekturen anwenden (install/patches, GPL-3.0-or-later).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
install_vorgaben
QUELLE="$KC_PALM_SRC/packages/dynamic_driver/palm_meteo"
PATCH="$KC_REPO/install/patches/palm_meteo_25.10.1_klimacheck.patch"
[ -d "$QUELLE" ] || fehler "PALM-meteo fehlt in $QUELLE (erst install/02_palm.sh)"
if [ -d "$KC_PMETEO/palmmeteo" ]; then
  log "PALM-meteo vorhanden: $KC_PMETEO"
else
  mkdir -p "$KC_PMETEO"
  lauf cp -r "$QUELLE/." "$KC_PMETEO/"
fi
cd "$KC_PMETEO"
if patch -p1 -R --dry-run -s < "$PATCH" > /dev/null 2>&1; then
  log "KlimaCheck-Korrekturen schon angewendet"
else
  lauf patch -p1 -b -z .orig -i "$PATCH"
fi
pmeteo_bereit() {
  [ -x "$KC_PMETEO_VENV/bin/pmeteo" ] && "$KC_PMETEO_VENV/bin/python" -c 'import palmmeteo'
}
if ! pmeteo_bereit; then
  # Der Quelltext aus dem PALM-Archiv enthält keine git-Metadaten für setuptools-scm.
  export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PALMMETEO="0+palm$PALM_VERSION"
  if [ "$KC_PMETEO_VENV" = "$KC_PMETEO/.venv" ]; then
    # Der PALM-meteo-Installer fragt am Ende nach seinen Integrationstests.
    printf 'n\n' | lauf sh ./setup
  else
    [ -x "$KC_PMETEO_VENV/bin/python" ] || lauf python3 -m venv --system-site-packages "$KC_PMETEO_VENV"
    lauf "$KC_PMETEO_VENV/bin/python" -m pip install --editable .
  fi
fi
pmeteo_bereit || fehler "pmeteo fehlt in $KC_PMETEO_VENV"
log "PALM-meteo bereit: $KC_PMETEO_VENV/bin/pmeteo"
