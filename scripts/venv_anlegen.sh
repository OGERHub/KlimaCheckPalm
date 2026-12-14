#!/bin/bash
# Eine venv für Strang 2: Helios-Import, Standortpaket-Export, fall_bauen.py --paket, Weboberfläche.
# Ort: <repo>/.venv (in .gitignore). PALM-meteo bleibt in seiner eigenen venv.
#   bash scripts/venv_anlegen.sh            # anlegen bzw. ergänzen
#   bash scripts/venv_anlegen.sh --test     # danach alle Tests ausführen
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
VENV="${KC_VENV:-$REPO/.venv}"
command -v python3 >/dev/null || { echo "python3 fehlt" >&2; exit 2; }
PRUEFUNG='import fiona, rasterio, geopandas, shapely, pyproj, netCDF4, fastapi, uvicorn, lxml, requests; print("venv vollständig:", __import__("sys").prefix)'
# Marke: Prüfsumme der Anforderungslisten. Stimmt sie und sind die Pakete importierbar, lädt ein erneuter Lauf nichts.
MARKE="$VENV/.klimacheck-anforderungen.sha256"
SUMME="$(cat "$REPO/site/gemeinsam/requirements.txt" "$REPO/web/requirements.txt" | sha256sum | cut -d' ' -f1)"
if [ -x "$VENV/bin/python" ] && [ "$(cat "$MARKE" 2>/dev/null)" = "$SUMME" ] && "$VENV/bin/python" -c "$PRUEFUNG" 2>/dev/null; then
  echo "venv vorhanden, übersprungen (Anforderungen unverändert)"
else
  [ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
  "$VENV/bin/python" -m pip install --upgrade pip
  "$VENV/bin/python" -m pip install -r "$REPO/site/gemeinsam/requirements.txt" \
                                    -r "$REPO/web/requirements.txt"
  "$VENV/bin/python" -c "$PRUEFUNG"
  printf '%s\n' "$SUMME" > "$MARKE"
fi
if [ "${1:-}" = "--test" ]; then
  cd "$REPO"
  "$VENV/bin/python" -m unittest discover -s core/tests
  "$VENV/bin/python" -m unittest discover -s web/tests
  "$VENV/bin/python" -m unittest validation/palm/les_tag/test_fall_bauen.py
  "$VENV/bin/python" -m unittest discover -s site/gemeinsam/tests
fi
