#!/bin/bash
# Prüft die eingerichtete Rolle. --rauchtest rechnet zusätzlich ein Beispiel (gesamt).
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
lade_umgebung
repo_pruefen
install_vorgaben
case "${1:-}" in ""|--installation) ;; --rauchtest)
  [ "$KC_ROLLE" = gesamt ] || { echo "--rauchtest benötigt die Rolle gesamt." >&2; exit 2; };;
  *) echo "Aufruf: $0 [--installation|--rauchtest]" >&2; exit 2;;
esac
n=0
ok()    { printf '  ok     %s\n' "$*" | tee -a "$KC_INSTALL_LOG"; }
fehlt() { printf '  FEHLT  %s\n' "$*" | tee -a "$KC_INSTALL_LOG"; n=$((n + 1)); }
pruef() {
  local titel=$1; shift
  local aus; aus=$(mktemp)
  if "$@" > "$aus" 2>&1; then ok "$titel"
  else
    fehlt "$titel"
    tail -n 15 "$aus" | sed 's/^/         | /'
    { echo "--- Ausgabe: $titel"; cat "$aus"; echo "---"; } >> "$KC_INSTALL_LOG"
  fi
  rm -f "$aus"
}
patch_pruefen() {
  patch -d "$KC_PMETEO" -p1 -R --dry-run -s < "$KC_REPO/install/patches/$1"
}

log "Prüfung KlimaCheck-Installation ($KC_ROLLE), Repository $KC_REPO ($(git -C "$KC_REPO" describe --always --dirty 2>/dev/null || true))"
log "$(system_text)"   # System und Stand aus install/systeme.txt; anderes System nur ein Hinweis (creu 26.12.2026)
pruef "Umgebungsdatei $KC_UMGEBUNG" test -f "$KC_UMGEBUNG"
for w in python3 git; do pruef "$w" command -v "$w"; done
if [ "$KC_ROLLE" != web ]; then
  for w in gfortran mpif90 mpirun nf-config cmake patch; do pruef "$w" command -v "$w"; done
  pruef "mindestens $KC_KERNE Kerne (nproc $(nproc))" test "$(nproc)" -ge "$KC_KERNE"
  pruef "PALM-Quelltext $PALM_VERSION ($KC_PALM_SRC)" grep -Fxq "$PALM_VERSION" "$KC_PALM_SRC/VERSION"
  pruef "palmrun im PATH" command -v palmrun
  cfg="$KC_PALM_ARBEIT/.palm.config.gfortran_default"
  pruef "PALM-Konfiguration $cfg" test -f "$cfg"
  if [ "$KC_ROLLE" = rechner ]; then
    pruef "Gemeinsame Jobpfade und lokaler PALM-Temporärordner" python3 "$H/konfiguration.py" palm-pruefen "$cfg"
  fi
  pruef "PALM gebaut (MAKE_DEPOSITORY_gfortran_default/palm)" test -x "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default/palm"
  if [ "$PALM_KONFIG" != gfortran_default ]; then
    cfg_p="$KC_PALM_ARBEIT/.palm.config.$PALM_KONFIG"
    pruef "PALM-Konfiguration $cfg_p (install/02b_palm_parallel.sh)" test -f "$cfg_p"
    if [ "$KC_ROLLE" = rechner ]; then
      pruef "Gemeinsame Jobpfade in $PALM_KONFIG" python3 "$H/konfiguration.py" palm-pruefen "$cfg_p"
    fi
    pruef "PALM gebaut (MAKE_DEPOSITORY_$PALM_KONFIG/palm)" test -x "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_$PALM_KONFIG/palm"
  fi
  # PALM-Fassung nach CPU-Stufe (creu 25.12.2026): eigene Konfiguration, eigenes Depository (kein Link), Metadaten,
  # und diese CPU kann die Stufe; ebenso die Konfiguration aus KC_PALMRUN_OPTIONEN
  stufe_py=(env PYTHONPATH="$H/../core" python3 -m klimacheck_core.palm_stufe)
  if [ -n "${KC_PALM_STUFE:-}" ] && [ "$KC_PALM_STUFE" != konservativ ]; then
    konf_s="${PALM_KONFIG}_$KC_PALM_STUFE"
    pruef "PALM-Konfiguration .palm.config.$konf_s" test -f "$KC_PALM_ARBEIT/.palm.config.$konf_s"
    pruef "Eigenes MAKE_DEPOSITORY_$konf_s (kein Link)" test ! -L "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_$konf_s"
    pruef "PALM gebaut (MAKE_DEPOSITORY_$konf_s/palm)" test -x "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_$konf_s/palm"
    pruef "Metadaten MAKE_DEPOSITORY_$konf_s.stufe.json" test -f "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_$konf_s.stufe.json"
    pruef "CPU kann PALM-Stufe $KC_PALM_STUFE" "${stufe_py[@]}" pruefen "$KC_PALM_ARBEIT" "$konf_s"
  fi
  konf_o="$(python3 -c 'import shlex,sys; t=shlex.split(sys.argv[1]); print(t[t.index("-c")+1] if "-c" in t[:-1] else "")' "${KC_PALMRUN_OPTIONEN:-}")"
  if [ -n "$konf_o" ]; then
    pruef "CPU kann die PALM-Fassung der Vorgabe ($konf_o)" "${stufe_py[@]}" pruefen "$KC_PALM_ARBEIT" "$konf_o"
  fi
  pruef "pmeteo in $KC_PMETEO_VENV" test -x "$KC_PMETEO_VENV/bin/pmeteo"
  pruef "PALM-meteo-Import (numpy, cftime, netCDF4 aus der venv)" "$KC_PMETEO_VENV/bin/python" -c "$PMETEO_IMPORTTEST"
  for name in "${PALM_METEO_PATCHES[@]}"; do
    pruef "PALM-meteo-Patch $name" patch_pruefen "$name"
  done
fi
PY="$KC_VENV/bin/python"
export PYTHONPATH="$KC_REPO/core:$KC_REPO/web${PYTHONPATH:+:$PYTHONPATH}"
pruef "venv $KC_VENV mit allen Paketen" "$PY" -c 'import fastapi, uvicorn, netCDF4, rasterio, geopandas, fiona, pyproj, scipy, pythermalcomfort'
pruef "palm_csd-Baumkatalog ($KC_PALM_CSD)" "$PY" -c 'from klimacheck_core.palm_baum import gattungen; assert gattungen()'
if [ "$KC_ROLLE" != rechner ]; then        # wie web/starten.sh: Zugangsdatei im Zugangsmodell 3, sonst Meldung mit Umstellbefehl
  pruef "Zugangsdatei im Zugangsmodell 3 (${KC_BENUTZER:-Vorgabe})" "$PY" -B -c 'import sys; from klimacheck_web import benutzer; sys.exit(benutzer.startpruefung())'
  # wie web/starten.sh: ohne Adminpasswort-Hash und Sitzungsschlüssel kein Start (Werte werden nicht ausgegeben)
  pruef "Adminpasswort-Hash und Sitzungsschlüssel" "$PY" -B -c 'import sys; from klimacheck_web import profile; sys.exit(profile.geheimnispruefung())'
fi
if [ "$KC_ROLLE" != gesamt ]; then
  pruef "Gemeinsame Ablage und lokaler Knotenschlüssel" python3 "$H/konfiguration.py" daten
  if [ "$KC_ROLLE" = web ]; then
    pruef "Webanfrage GET /api/sprache/de" "$PY" "$H/konfiguration.py" web-pruefen
  else
    pruef "Rechendienst importierbar" "$PY" -m klimacheck_web.rechenknoten --help
  fi
else
  pruef "Projektordner ($KC_DATEN/projekte)" test -d "$KC_DATEN/projekte"
  pruef "Gemeinsamer Ordner ($KC_DATEN/gemeinsam)" test -d "$KC_DATEN/gemeinsam"
  if [ "${1:-}" != --installation ]; then
  for pj in "$KC_DATEN"/projekte/*/projekt.json; do
    [ -f "$pj" ] || continue
    pd=$(dirname "$pj")
    pruef "Projekt ${pd##*/}: Basismodell gebaut" test -f "$pd/paket/paket.json"
  done
  pruef "Prüfsummen des Datenordners (MANIFEST.sha256)" "$PY" "$KC_REPO/site/gemeinsam/scripts/daten_manifest.py" pruefen

  echo "Tests"
  cd "$KC_REPO"
  # Tests der Archivwerkzeuge (core/tests_archiv, site/gemeinsam/tests_archiv) gehören nicht zum regulären Lauf
  # (Nachauftrag H2 zum ENVI-met-Ausbau, 23.12.2026).
  for s in core/tests web/tests site/gemeinsam/tests install/tests; do
    pruef "Tests in $s" "$PY" -m unittest discover -s "$s"
  done
  for t in validation/palm/les_tag/test_fall_bauen.py validation/palm/burntest/test_burntest.py \
           validation/palm/les_tag/test_strahlung_einfuegen.py validation/palm/test_legacy_standort.py; do
    pruef "Tests in $t" "$PY" -m unittest "$t"
  done
  fi
fi
if [ "${1:-}" = "--rauchtest" ] && [ "$n" -eq 0 ]; then
  pruef "PALM-Lauf und Ergebnisbericht des Beispielprojekts" bash "$H/rauchtest.sh"
fi
log "Prüfung beendet: $n Punkte fehlen. Protokoll $KC_INSTALL_LOG"
exit $(( n > 0 ))
