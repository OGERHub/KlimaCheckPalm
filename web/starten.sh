#!/bin/bash
# KlimaCheck Web lokal starten (Pfade siehe web/README.md).
# Nutzt immer die Repo-venv (scripts/venv_anlegen.sh) bzw. KC_VENV, nicht eine gerade aktive
# andere venv (z. B. die von PALM-meteo).
cd "$(dirname "$0")"
REPO="$(cd .. && pwd)"
V="${KC_VENV:-$REPO/.venv}"
PY="$V/bin/python"
[ -x "$PY" ] || { echo "venv fehlt: bash $REPO/scripts/venv_anlegen.sh" >&2; exit 2; }
"$PY" -c 'import fastapi, uvicorn, netCDF4, rasterio, geopandas, pyproj, scipy, pydantic, pythermalcomfort' || {
  echo "In $V fehlen Pakete: bash $REPO/scripts/venv_anlegen.sh" >&2; exit 2; }
export KC_PAKETE=${KC_PAKETE:-$HOME/dev/klimacheck_daten/pakete}
export KC_SZENARIEN=${KC_SZENARIEN:-$HOME/dev/klimacheck_daten/szenarien}
export KC_JOBS=${KC_JOBS:-$HOME/dev/_palm_runs/JOBS}
export KC_PALM_ARBEIT=${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}
export KC_PYTHON="$PY"
exec "$PY" -m uvicorn klimacheck_web.server:app --app-dir . --host 127.0.0.1 --port ${KC_PORT:-8008}
