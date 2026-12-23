#!/bin/bash
# Eingerichteten Web- oder Rechenknoten mit lokaler Umgebungsdatei starten.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
rolle=${1:-}
case "$rolle" in web|rechner) shift;; *) echo "Aufruf: $0 web|rechner [--einmal]" >&2; exit 2;; esac
[ -f "$KC_UMGEBUNG" ] || { echo "Umgebungsdatei fehlt: $KC_UMGEBUNG" >&2; exit 2; }
export KC_ROLLE="$rolle"
lade_umgebung
repo_pruefen          # vor install_vorgaben und dem Start (KC_VENV, Nachtrag B1, creu 23.12.2026)
install_vorgaben
python3 "$H/konfiguration.py" daten
if [ "$rolle" = web ]; then
  exec bash "$H/../web/starten.sh" "$@"
fi
unset KC_BENUTZER KC_ADMIN_PASSWORT KC_ADMIN_PASSWORT_HASH KC_SITZUNG_SCHLUESSEL
cd "$H/.."
export PYTHONPATH="$PWD/core:$PWD/web${PYTHONPATH:+:$PYTHONPATH}"
exec "$KC_VENV/bin/python" -m klimacheck_web.rechenknoten "$@"
