#!/usr/bin/env bash
# Ein Einstieg für Projekte im Datenordner (docs/ablage.md). Lädt die Umgebungsdatei
# (KC_DATEN, venv), damit nichts von Hand gesetzt werden muss, und ruft projekt.py.
#
#   site/projekt.sh                            # Projekte unter $KC_DATEN/projekte auflisten
#   site/projekt.sh <projekt>                  # Status: Basis, Varianten, Klima, Fälle, Vergleiche
#   site/projekt.sh <projekt> laden [--mitte X Y --fenster M]  # offene Daten laden, QGIS öffnen (Quelle download)
#   site/projekt.sh <projekt> hof              # Hofgrenze in campus_edit (Quelle download)
#   site/projekt.sh <projekt> basis            # Basismodell (Standortpaket) aus basis/standort.json bauen
#   site/projekt.sh <projekt> klima            # Antriebe aus den Messreihen-Rezepten bauen
#   site/projekt.sh <projekt> faelle           # Batch mit allen Fällen anlegen (startet nichts)
#   site/projekt.sh <projekt> faelle --rechnung oberflaeche_standard   # nur eine Rechnung, z. B. erst die kurzen
#   site/projekt.sh <projekt> faelle --klima messung_20260627         # nur eine Klimabedingung
#   site/projekt.sh <projekt> vergleich        # Vergleichspaare Variante gegen Basis
#   site/projekt.sh <projekt> export           # Fälle und Vergleiche als GeoTIFF/QML nach <projekt>/export (QGIS)
#   … jeweils mit --trocken: nur zeigen, was geschähe
set -uo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HIER/.." && pwd)"
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
# shellcheck disable=SC1090
[ -f "$U" ] && . "$U"
PY="${KC_VENV:-$REPO/.venv}/bin/python"
[ -x "$PY" ] || { echo "projekt.sh: venv fehlt ($PY): bash $REPO/scripts/venv_anlegen.sh" >&2; exit 2; }
if [ $# -eq 0 ]; then
  sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
  echo; echo "Projekte in ${KC_DATEN:-(KC_DATEN nicht gesetzt)}/projekte:"
  for p in "${KC_DATEN:-/nicht_gesetzt}"/projekte/*/projekt.json; do [ -f "$p" ] && echo "  $(basename "$(dirname "$p")")"; done
  exit 0
fi
cd "$REPO" || exit 2
exec "$PY" site/gemeinsam/scripts/projekt.py "$@"
