#!/bin/bash
# PALM-meteo aus dem PALM-Quelltext kopieren, eigene venv anlegen (PALM-meteo-Skript setup),
# KlimaCheck-Korrekturen anwenden (install/patches, GPL-3.0-or-later).
set -euo pipefail
source "$(dirname "$0")/lib.sh"
repo_pruefen
install_vorgaben
QUELLE="$KC_PALM_SRC/packages/dynamic_driver/palm_meteo"
PATCHDIR="$KC_REPO/install/patches"
[ -d "$QUELLE" ] || fehler "PALM-meteo fehlt in $QUELLE (erst install/02_palm.sh)"
if [ -d "$KC_PMETEO/palmmeteo" ]; then
  log "PALM-meteo vorhanden: $KC_PMETEO"
else
  mkdir -p "$KC_PMETEO"
  lauf cp -r "$QUELLE/." "$KC_PMETEO/"
fi
cd "$KC_PMETEO"
for name in "${PALM_METEO_PATCHES[@]}"; do
  patchdatei="$PATCHDIR/$name"
  if patch -p1 -R --dry-run -s < "$patchdatei" > /dev/null 2>&1; then
    log "PALM-meteo-Patch schon angewendet: $name"
  else
    lauf patch -p1 -b -z .orig -i "$patchdatei"
  fi
done
# Eigene venv ohne Systempakete (Installationstest 0.2.0-rc2): Das setup von PALM-meteo legt sie mit
# --system-site-packages an; dann lud NumPy 2.1 aus der venv das gegen NumPy 1.x gebaute cftime aus
# /usr/lib/python3/dist-packages (ImportError). numpy, cftime und netCDF4 kommen deshalb aus der venv selbst.
# KC_PMETEO_BASIS_PYTHON wählt den Interpreter für "python3 -m venv" (Vorgabe python3; Tests: Ersatzprogramm).
pmeteo_bereit() {
  [ -x "$KC_PMETEO_VENV/bin/pmeteo" ] && "$KC_PMETEO_VENV/bin/python" -c "$PMETEO_IMPORTTEST"
}
if ! pmeteo_bereit; then
  cfg="$KC_PMETEO_VENV/pyvenv.cfg"
  if [ -f "$cfg" ] && grep -Eq '^include-system-site-packages *= *true' "$cfg"; then
    log "PALM-meteo-venv nutzt Systempakete, wird neu angelegt: $KC_PMETEO_VENV"
    rm -rf -- "$KC_PMETEO_VENV"
  fi
  # Der Quelltext aus dem PALM-Archiv enthält keine git-Metadaten für setuptools-scm.
  export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PALMMETEO="0+palm$PALM_VERSION"
  [ -x "$KC_PMETEO_VENV/bin/python" ] || lauf "${KC_PMETEO_BASIS_PYTHON:-python3}" -m venv --prompt pmeteo "$KC_PMETEO_VENV"
  pip=("$KC_PMETEO_VENV/bin/python" -m pip install --timeout 120 --retries 10)
  lauf "${pip[@]}" -r requirements.txt numpy cftime netCDF4
  lauf "${pip[@]}" --editable .
fi
if ! pmeteo_bereit; then
  "$KC_PMETEO_VENV/bin/python" -c "$PMETEO_IMPORTTEST" >> "$KC_INSTALL_LOG" 2>&1 || true
  fehler "PALM-meteo-Importtest fehlgeschlagen in $KC_PMETEO_VENV (pmeteo, numpy, cftime, netCDF4; siehe $KC_INSTALL_LOG)"
fi
log "PALM-meteo bereit: $KC_PMETEO_VENV/bin/pmeteo"
