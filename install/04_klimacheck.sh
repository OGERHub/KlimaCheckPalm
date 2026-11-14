#!/bin/bash
# KlimaCheck-venv anlegen und die Umgebungsdatei schreiben, die web/starten.sh, Batch und
# Burntest lesen. Auf einem schon eingerichteten Rechner (hal2) schreibt das nur die Datei.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
lauf bash "$KC_REPO/scripts/venv_anlegen.sh"
mkdir -p "$KC_DATEN/projekte" "$KC_DATEN/gemeinsam/klima/meteo" "$KC_DATEN/pakete" "$KC_DATEN/szenarien" \
         "$KC_DATEN/batches" "$KC_DATEN/protokoll" "$(dirname "$KC_UMGEBUNG")"
[ -d "$KC_PALM_CSD" ] || log "Hinweis: palm_csd fehlt unter $KC_PALM_CSD (PALM-Bäume gehen erst nach install/02_palm.sh)"
cat > "$KC_UMGEBUNG" <<EOF
# KlimaCheck-Umgebung, geschrieben von install/04_klimacheck.sh am $(date -u +%Y-%m-%dT%H:%M:%SZ)
# Gelesen von web/starten.sh; für Burntest und Hand-Starts vorher "source" ausführen.
export KC_REPO='$KC_REPO'
export KC_VENV='$KC_VENV'
export KC_PYTHON='$KC_VENV/bin/python'
export KC_PALM_SRC='$KC_PALM_SRC'
export KC_PALM_CSD='$KC_PALM_CSD'
export KC_PALM_ARBEIT='$KC_PALM_ARBEIT'
export KC_JOBS='$KC_JOBS'
export KC_PMETEO_VENV='$KC_PMETEO_VENV'
export KC_DATEN='$KC_DATEN'
export KC_PAKETE='$KC_DATEN/pakete'
export KC_SZENARIEN='$KC_DATEN/szenarien'
export KC_BATCHES='$KC_DATEN/batches'
export KC_PROTOKOLL='$KC_DATEN/protokoll/web.jsonl'
export KC_PALMRUN_OPTIONEN='-c gfortran_default -a "d3#" -X $KC_KERNE -v -z'
case ":\$PATH:" in *":$KC_PALM_BUILD/bin:"*) ;; *) export PATH='$KC_PALM_BUILD/bin':"\$PATH";; esac
EOF
log "Umgebungsdatei geschrieben: $KC_UMGEBUNG"
