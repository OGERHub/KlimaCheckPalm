#!/bin/bash
# Eine venv für Strang 2: Helios-Import, Standortpaket-Export, fall_bauen.py --paket, Weboberfläche.
# Ort: <repo>/.venv (in .gitignore). PALM-meteo bleibt in seiner eigenen venv.
#   bash scripts/venv_anlegen.sh            # anlegen bzw. ergänzen
#   bash scripts/venv_anlegen.sh --test     # danach alle Tests ausführen
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
VENV="${KC_VENV:-$REPO/.venv}"
command -v python3 >/dev/null || { echo "python3 fehlt" >&2; exit 2; }
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install --upgrade pip
"$VENV/bin/python" -m pip install -r "$REPO/site/helios-autoimport/requirements.txt" \
                                  -r "$REPO/web/requirements.txt"
"$VENV/bin/python" -c 'import fiona, rasterio, geopandas, shapely, pyproj, netCDF4, fastapi, uvicorn, lxml, requests; print("venv vollständig:", __import__("sys").prefix)'
if [ "${1:-}" = "--test" ]; then
  cd "$REPO"
  "$VENV/bin/python" -m unittest discover -s core/tests
  "$VENV/bin/python" -m unittest discover -s web/tests
  "$VENV/bin/python" -m unittest validation/palm/les_tag/test_fall_bauen.py
  (cd site/helios-autoimport && "$VENV/bin/python" -m unittest discover -s tests)
fi
