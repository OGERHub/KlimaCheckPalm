#!/bin/bash
# KlimaCheck Web lokal starten (Pfade siehe web/README.md)
cd "$(dirname "$0")"
VENV=${KC_WEB_VENV:-$HOME/dev/_kc_web_venv}
. "$VENV/bin/activate"
export KC_PAKETE=${KC_PAKETE:-$HOME/dev/klimacheck_daten/pakete}
export KC_SZENARIEN=${KC_SZENARIEN:-$HOME/dev/klimacheck_daten/szenarien}
export KC_JOBS=${KC_JOBS:-$HOME/dev/_palm_runs/JOBS}
export KC_PALM_ARBEIT=${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}
exec uvicorn klimacheck_web.server:app --app-dir . --host 127.0.0.1 --port ${KC_PORT:-8008}
