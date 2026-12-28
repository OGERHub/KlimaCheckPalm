#!/bin/bash
# Erstellt und rechnet einen kleinen, synthetischen KlimaCheck-Fall.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
lade_umgebung
repo_pruefen
install_vorgaben
[ "$KC_ROLLE" = gesamt ] || fehler "Der Rauchtest benötigt die Rolle gesamt."
PY="$KC_VENV/bin/python"
export PYTHONPATH="$KC_REPO/core:$KC_REPO/web${PYTHONPATH:+:$PYTHONPATH}"
export PATH="$KC_PALM_BUILD/bin:$PATH"
mpi_ohne_netz           # palmrun startet mpirun auch ohne Netz (lib.sh, laufzeit.MPI_OHNE_NETZ)

projekt=klimacheck_testhof
if [ -f "$KC_DATEN/projekte/klimacheck_schulhof/paket/paket.json" ]; then
  projekt=klimacheck_schulhof
fi
paket="$KC_DATEN/projekte/$projekt/paket"
if [ ! -f "$paket/paket.json" ]; then
  "$PY" "$H/beispiel.py" --daten "$KC_DATEN"
fi

fall="kc_${projekt}_rauchtest_$(date -u +%Y%m%d%H%M%S)_$$"
job="$KC_JOBS/$fall"
"$PY" "$KC_REPO/validation/palm/les_tag/fall_bauen.py" --paket "$paket" --jobs "$KC_JOBS" \
  --fall "$fall" --modus oberflaeche --puffer 1 --von 12 --bis 13 --notiz "standort_id=$projekt"
# PALM-Fassung (creu 25.12.2026): mit KC_PALM_STUFE die Fassung dieser Stufe, sonst die konservative; vor dem Start
# prüfen, ob die CPU sie kann (Meldung statt SIGILL)
konf="$PALM_KONFIG"
if [ -n "${KC_PALM_STUFE:-}" ] && [ "$KC_PALM_STUFE" != konservativ ]; then konf="${PALM_KONFIG}_$KC_PALM_STUFE"; fi
"$PY" -m klimacheck_core.palm_stufe pruefen "$KC_PALM_ARBEIT" "$konf" || fehler "PALM-Fassung $konf passt nicht zu dieser CPU"
# eigener Startordner je Lauf (laufzeit.startordner, creu 28.12.2026): gleichzeitige palmrun-Starts teilen sich sonst
# ./filelist; klappt das Anlegen nicht, startet palmrun wie bisher aus KC_PALM_ARBEIT
start="$("$PY" "$KC_REPO/core/klimacheck_core/laufzeit.py" startordner "$KC_PALM_ARBEIT" "$fall" "-c $konf")" || start="$KC_PALM_ARBEIT"
cd "$start"
if ! palmrun -r "$fall" -c "$konf" -a 'd3#' -X "$KC_KERNE" -v -z < /dev/null > "$job/palmrun.log" 2>&1 ||
   ! grep -q 'palmrun finished' "$job/palmrun.log"; then
  touch "$job/ABGEBROCHEN"
  tail -n 25 "$job/palmrun.log" >&2
  fehler "Rauchtest $fall fehlgeschlagen: $job/palmrun.log"
fi
touch "$job/FERTIG"
cd "$KC_PALM_ARBEIT"
"$PY" "$KC_REPO/core/klimacheck_core/laufzeit.py" startordner-entfernen "$KC_PALM_ARBEIT" "$fall" || true
"$PY" -m klimacheck_web.ablegen "$fall"
test -f "$KC_DATEN/projekte/$projekt/ergebnisse/$fall/ablage.json"
printf 'Rauchtest abgeschlossen. Laufkennung: %s\n' "$fall"
