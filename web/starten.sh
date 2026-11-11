#!/bin/bash
# KlimaCheck Web lokal starten (Pfade siehe web/README.md).
# Nutzt die aktive venv, sonst die Repo-venv (scripts/venv_anlegen.sh) bzw. KC_VENV.
cd "$(dirname "$0")"
if [ -z "$VIRTUAL_ENV" ]; then
  V="${KC_VENV:-../.venv}"
  [ -x "$V/bin/python" ] || { echo "venv fehlt: bash scripts/venv_anlegen.sh" >&2; exit 2; }
  . "$V/bin/activate"
fi
python -c 'import fastapi, uvicorn, netCDF4, rasterio, geopandas, pyproj' || {
  echo "In der venv fehlen Pakete: pip install -r requirements.txt" >&2; exit 2; }
export KC_PAKETE=${KC_PAKETE:-$HOME/dev/klimacheck_daten/pakete}
export KC_SZENARIEN=${KC_SZENARIEN:-$HOME/dev/klimacheck_daten/szenarien}
export KC_JOBS=${KC_JOBS:-$HOME/dev/_palm_runs/JOBS}
export KC_PALM_ARBEIT=${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}
exec python -m uvicorn klimacheck_web.server:app --app-dir . --host 127.0.0.1 --port ${KC_PORT:-8008}
