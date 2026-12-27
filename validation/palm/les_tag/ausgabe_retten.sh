#!/usr/bin/env bash
# Ausgabe eines abgebrochenen PALM-Laufs retten. PALM schreibt die xy-Schnitte während des Laufs je
# Prozess in PLOT2D_XY_* (data_output_2d_on_each_pe, Vorgabe); erst palmrun fügt sie am Ende mit
# combine_plot_fields.x in die NetCDF-Dateien ein und kopiert sie nach JOBS/<fall>/OUTPUT
# (palmrun, Abschnitt „CALL OF combine_plot_fields“; .palm.iofiles). Nach einem Abbruch fehlt dieser
# Schritt. Das Skript holt ihn mit PALMs eigenem Programm im temporären Laufordner nach.
#
#   bash validation/palm/les_tag/ausgabe_retten.sh <fall> [<tmp-ordner>]
#
# Bricht ab, wenn der Laufordner in den letzten 5 min noch geschrieben wurde (Lauf aktiv?) oder wenn
# es in OUTPUT schon xy-Dateien gibt. Gerettet werden alle bis zum Abbruch vollständig geschriebenen
# Ausgabezeiten der xy-Schnitte und Mittel sowie Profile und Zeitreihen.
set -euo pipefail
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"; [ -f "$U" ] && . "$U"
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
eval "$(python3 "$REPO/core/klimacheck_core/laufzeit.py" mpi-ohne-netz)"   # mpirun ohne Netz (laufzeit.MPI_OHNE_NETZ)
F="${1:?Fallname angeben}"
R="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}"
J="${KC_JOBS:-$R/JOBS}/$F"
T="${2:-$(ls -dt "$R/tmp/$F".* 2>/dev/null | head -1)}"
[ -d "$T" ] || { echo "kein temporärer Laufordner $R/tmp/$F.*" >&2; exit 2; }
[ -d "$J" ] || { echo "kein Jobordner $J" >&2; exit 2; }
alter=$(( $(date +%s) - $(stat -c %Y "$T/RUN_CONTROL") ))
[ "$alter" -ge 300 ] || { echo "$T wurde vor $alter s geschrieben: läuft der Fall noch?" >&2; exit 2; }
ls "$J/OUTPUT/${F}"_xy*.nc >/dev/null 2>&1 && { echo "$J/OUTPUT hat schon xy-Dateien" >&2; exit 2; }
[ -x "$T/combine_plot_fields.x" ] || { echo "combine_plot_fields.x fehlt in $T" >&2; exit 2; }
echo "Fall $F, Laufordner $T (zuletzt vor $((alter / 60)) min geschrieben)"
cd "$T"
if command -v mpirun >/dev/null; then mpirun -n 1 ./combine_plot_fields.x; else ./combine_plot_fields.x; fi
mkdir -p "$J/OUTPUT"
for p in "DATA_2D_XY_NETCDF:_xy" "DATA_2D_XY_AV_NETCDF:_av_xy" "DATA_1D_PR_NETCDF:_pr" "DATA_1D_TS_NETCDF:_ts"; do
  q="${p%%:*}"; z="$J/OUTPUT/${F}${p##*:}.nc"
  [ -f "$q" ] && cp -n "$q" "$z" && echo "  $z"
done
printf 'Ausgabe gerettet %s aus %s (combine_plot_fields.x), Lauf abgebrochen\n' "$(date -u +%FT%TZ)" "$T" > "$J/AUSGABE_GERETTET"
echo "fertig; RUN_CONTROL zuletzt: $(tail -1 RUN_CONTROL | cut -c1-40)"
