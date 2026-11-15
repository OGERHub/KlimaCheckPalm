#!/bin/bash
# Prüft eine KlimaCheck-Installation, ohne etwas zu ändern. Jede Zeile ok / FEHLT / Hinweis.
#   bash install/pruefen.sh              # Werkzeuge, Pfade, Pakete, Tests
#   bash install/pruefen.sh --rauchtest  # zusätzlich ein PALM-Lauf im Oberflächenmodus (etwa 10 min,
#                                        # Burntest a_ofl, wird immer neu gerechnet, braucht das Paket
#                                        # legacy_hof)
set -uo pipefail
source "$(dirname "$0")/lib.sh"
[ -f "$KC_UMGEBUNG" ] && source "$KC_UMGEBUNG"
n=0
ok()    { printf '  ok     %s\n' "$*" | tee -a "$KC_INSTALL_LOG"; }
fehlt() { printf '  FEHLT  %s\n' "$*" | tee -a "$KC_INSTALL_LOG"; n=$((n + 1)); }
# Bei Fehlschlag die letzten Zeilen der Ausgabe zeigen und die ganze Ausgabe ins Protokoll schreiben
pruef() {
  local aus; aus=$(mktemp)
  if eval "$2" > "$aus" 2>&1; then ok "$1"
  else
    fehlt "$1${3:+ – $3}"
    tail -n 15 "$aus" | sed 's/^/         | /'
    { echo "--- Ausgabe: $1"; cat "$aus"; echo "---"; } >> "$KC_INSTALL_LOG"
  fi
  rm -f "$aus"
}
log "Prüfung KlimaCheck-Installation, Repository $KC_REPO ($(git -C "$KC_REPO" describe --always --dirty 2>/dev/null))"
echo "Werkzeuge"
for w in gfortran mpif90 mpirun nf-config cmake git patch; do pruef "$w" "command -v $w" "install/01_systempakete.sh"; done
pruef "mindestens $KC_KERNE Kerne (nproc $(nproc))" "test $(nproc) -ge $KC_KERNE" "KC_KERNE kleiner setzen und install/04_klimacheck.sh wiederholen"
echo "PALM"
pruef "Quelltext 25.10.1 ($KC_PALM_SRC)" "grep -qx 25.10.1 '$KC_PALM_SRC/VERSION'" "install/02_palm.sh"
pruef "palmrun im PATH" "command -v palmrun" "source $KC_UMGEBUNG"
pruef "Konfiguration $KC_PALM_ARBEIT/.palm.config.gfortran_default" "test -f '$KC_PALM_ARBEIT/.palm.config.gfortran_default'" "install/02_palm.sh"
pruef "gebaut (MAKE_DEPOSITORY_gfortran_default)" "test -d '$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default'" "install/02_palm.sh"
pruef "palm_csd ($KC_PALM_CSD)" "test -f '$KC_PALM_CSD/palm_csd.py'"
echo "PALM-meteo"
pruef "pmeteo in $KC_PMETEO_VENV" "test -x '$KC_PMETEO_VENV/bin/pmeteo' || test -x '$KC_PMETEO_VENV/bin/python'" "install/03_palm_meteo.sh"
pruef "KlimaCheck-Korrekturen angewendet" "cd '$KC_PMETEO' && patch -p1 -R --dry-run -s < '$KC_REPO/install/patches/palm_meteo_25.10.1_klimacheck.patch'" "install/03_palm_meteo.sh"
echo "KlimaCheck"
pruef "Umgebungsdatei $KC_UMGEBUNG" "test -f '$KC_UMGEBUNG'" "install/04_klimacheck.sh"
pruef "venv $KC_VENV mit allen Paketen" "'$KC_VENV/bin/python' -c 'import fastapi, uvicorn, netCDF4, rasterio, geopandas, fiona, pyproj, scipy, pythermalcomfort'" "scripts/venv_anlegen.sh"
pruef "Datenordner $KC_DATEN mit projekte/ und gemeinsam/" "test -d '$KC_DATEN/projekte' && test -d '$KC_DATEN/gemeinsam'" "install/04_klimacheck.sh oder install/daten_umziehen.sh"
pruef "Burntest-Paket legacy_hof (${KC_PAKETE:-$KC_DATEN/pakete})" "test -f '${KC_PAKETE:-$KC_DATEN/pakete}/legacy_hof/paket.json'" "install/daten_packen.sh auf dem alten Rechner"
for pj in "$KC_DATEN"/projekte/*/projekt.json; do
  [ -f "$pj" ] || continue
  pd=$(dirname "$pj"); pn=$(basename "$pd")
  pruef "Projekt $pn: Basismodell gebaut" "test -f '$pd/paket/paket.json'" "site/projekt.sh $pn basis"
done
pruef "Prüfsummen des Datenordners (MANIFEST.sha256)" "KC_DATEN='$KC_DATEN' '$KC_VENV/bin/python' '$KC_REPO/site/gemeinsam/scripts/daten_manifest.py' pruefen" \
      "Ausgabe von daten_manifest.py pruefen lesen; nach gewolltem Neubau daten_manifest.py schreiben"
echo "Tests"
cd "$KC_REPO"
for t in "-m unittest discover -s core/tests" "-m unittest discover -s web/tests" \
         "-m unittest validation/palm/les_tag/test_fall_bauen.py" "-m unittest validation/palm/burntest/test_burntest.py" \
         "-m unittest validation/palm/les_tag/test_strahlung_einfuegen.py" "-m unittest validation/palm/test_legacy_standort.py" \
         "-m unittest discover -s site/gemeinsam/tests"; do
  pruef "python $t" "'$KC_VENV/bin/python' $t"
done
if [ "${1:-}" = "--rauchtest" ]; then
  echo "Rauchtest (PALM im Oberflächenmodus, Burntest a_ofl)"
  pruef "PALM-Lauf a_ofl fertig" "'$KC_VENV/bin/python' validation/palm/burntest/burntest.py laufen --nur a_ofl --neu && grep -q '\"status\": \"fertig\"' '$KC_PALM_ARBEIT/BURNTEST/a_ofl.json'" \
        "siehe $KC_PALM_ARBEIT/JOBS/kb_legacy_hof_a_ofl/palmrun.log"
fi
log "Prüfung beendet: $n Punkte fehlen. Protokoll $KC_INSTALL_LOG"
exit $(( n > 0 ))
