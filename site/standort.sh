#!/usr/bin/env bash
# Ein Einstieg für alle Standorte. Der Standortordner enthält nur Daten und Konfiguration
# (standort.json, Hof-GeoJSON, QGIS-Projekt, data/, inputs/); die Skripte liegen in
# site/gemeinsam/scripts. "land" in standort.json wählt den Landesadapter (land_nrw.py, land_he.py).
#
#   site/standort.sh <standortordner> info
#   site/standort.sh <standortordner> laden  [--mitte X Y | --mitte-ll B L] [--fenster M] [--kein-qgis] [Adapteroptionen]
#   site/standort.sh <standortordner> hof                      # Hof-GeoJSON in campus_edit schreiben
#   site/standort.sh <standortordner> export [Exportoptionen]  # Standortpaket; Vorgaben siehe unten
#   site/standort.sh <standortordner> modellkarte              # Materialkarte neu berechnen
#
# export ohne Angaben: --ziel $KC_PAKETE/<name> --kern-ebene campus_edit --rand 100
set -uo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HIER/.." && pwd)"
SKRIPTE="$HIER/gemeinsam/scripts"
fehler() { echo "standort.sh: $*" >&2; exit 2; }
[ $# -ge 2 ] || { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
ORT="$(cd "$1" 2>/dev/null && pwd)" || fehler "Standortordner $1 nicht gefunden"
AKTION="$2"; shift 2
[ -f "$ORT/standort.json" ] || fehler "$ORT/standort.json fehlt"
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"; [ -f "$U" ] && . "$U"
PY="${KC_VENV:-$REPO/.venv}/bin/python"
feld() { python3 -c "import json,sys; d=json.load(open(sys.argv[1],encoding='utf-8')); v=d.get(sys.argv[2]); print('' if v is None else v)" "$ORT/standort.json" "$1"; }
LAND="$(feld land)"; NAME="$(feld name)"
PROJ="$(feld qgis_projekt)"; [ -n "$PROJ" ] && PROJ="$ORT/$PROJ" || PROJ="$(ls "$ORT"/*.qgz "$ORT"/*.qgs 2>/dev/null | head -1)"
ADAPTER="$SKRIPTE/land_$(printf '%s' "$LAND" | tr '[:upper:]' '[:lower:]').py"
export KC_SITE_ROOT="$ORT"

case "$AKTION" in
  info)
    echo "Standort  $NAME ($ORT)"
    echo "Land      $LAND -> $( [ -f "$ADAPTER" ] && echo "$ADAPTER" || echo "kein Adapter (vorhanden: $(ls "$SKRIPTE"/land_*.py | xargs -n1 basename | tr '\n' ' '))")"
    echo "Mitte     $(feld mitte_epsg25832)  Fenster $(feld fenster_m) m  Hof $(feld hof) + $(feld puffer_m) m"
    echo "QGIS      $PROJ"
    exit 0;;
esac

case "$AKTION" in laden|hof|export|modellkarte) ;; *) fehler "unbekannte Aktion $AKTION (info, laden, hof, export, modellkarte)";; esac
[ -x "$PY" ] || bash "$REPO/scripts/venv_anlegen.sh" || exit 2
"$PY" -c 'import fiona, geopandas, rasterio, lxml' 2>/dev/null || "$PY" -m pip install -r "$HIER/gemeinsam/requirements.txt" || exit 2

case "$AKTION" in
  laden)
    [ -f "$ADAPTER" ] || fehler "kein Landesadapter für land=\"$LAND\" ($ADAPTER)"
    QGIS=1; ARGS=()
    for a in "$@"; do if [ "$a" = "--kein-qgis" ]; then QGIS=0; else ARGS+=("$a"); fi; done
    printf '\nKlimaCheck %s (%s): Landesadapter %s\n' "$NAME" "$LAND" "$(basename "$ADAPTER")"
    "$PY" "$ADAPTER" "${ARGS[@]}"; status=$?
    [ $status -eq 0 ] || printf '\nWARNUNG: ein zwingender Datenabruf ist gescheitert (Code %s), siehe %s/data/autoimport_status.json\n' "$status" "$ORT" >&2
    if [ $QGIS -eq 1 ] && [ -n "$PROJ" ] && command -v qgis >/dev/null; then
      # QGIS bringt sein eigenes Python mit: venv und PYTHONPATH nicht vererben
      SAUBER_PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '/\.venv/' -e "${VIRTUAL_ENV:-/nie}" | paste -sd:)
      (cd "$ORT" && env -u PYTHONPATH -u PYTHONHOME -u VIRTUAL_ENV PATH="$SAUBER_PATH" qgis "$PROJ")
    elif [ $QGIS -eq 1 ]; then echo "QGIS nicht im PATH; Projekt von Hand öffnen: $PROJ"; fi
    exit $status;;
  hof)         exec "$PY" "$SKRIPTE/hof_eintragen.py" "$@";;
  modellkarte) exec "$PY" "$SKRIPTE/modellkarte_aktualisieren.py" "$@";;
  export)
    ARGS=("$@"); s=" $* "
    case "$s" in *" --ziel "*) ;; *) ARGS+=(--ziel "${KC_PAKETE:-${KC_DATEN:-$HOME/klimacheck_daten}/pakete}/$NAME");; esac
    case "$s" in *" --kern "*|*" --kern-ebene "*|*" --ausschnitt "*) ;; *)
      ARGS+=(--kern-ebene campus_edit); case "$s" in *" --rand "*) ;; *) ARGS+=(--rand 100);; esac;; esac
    echo "Export: standortpaket_exportieren.py ${ARGS[*]}"
    exec "$PY" "$SKRIPTE/standortpaket_exportieren.py" "${ARGS[@]}";;
  *) fehler "unbekannte Aktion $AKTION (info, laden, hof, export, modellkarte)";;
esac
