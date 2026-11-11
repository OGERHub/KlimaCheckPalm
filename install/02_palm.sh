#!/bin/bash
# PALM 25.10.1 (festgelegter Commit) holen, prüfen, bauen; Arbeitsordner mit Konfiguration
# gfortran_default anlegen und dort bauen. PALM (GPLv3) liegt außerhalb des Repositorys.
#   bash install/02_palm.sh                      # lädt das Archiv von gitlab.palm-model.org
#   bash install/02_palm.sh --archiv datei.tar.gz   # vorhandenes Archiv (z. B. von hal2 kopiert)
set -euo pipefail
source "$(dirname "$0")/lib.sh"
ARCHIV=""
[ "${1:-}" = "--archiv" ] && ARCHIV="$(readlink -f "$2")"
for w in gfortran mpif90 mpirun nf-config nc-config cmake make; do gibt "$w" || fehler "$w fehlt (install/01_systempakete.sh)"; done

# 1. Quelltext
if [ -d "$KC_PALM_SRC/packages/palm/model/src" ]; then
  log "PALM-Quelltext vorhanden: $KC_PALM_SRC"
else
  mkdir -p "$(dirname "$KC_PALM_SRC")"
  ziel="$(dirname "$KC_PALM_SRC")/palm_model_system-$PALM_COMMIT.tar.gz"
  if [ -n "$ARCHIV" ]; then lauf cp "$ARCHIV" "$ziel"
  elif [ ! -f "$ziel" ]; then lauf curl -fL --retry 3 -o "$ziel" "$PALM_URL"; fi
  ist="$(sha256sum "$ziel" | cut -d' ' -f1)"
  [ "$ist" = "$PALM_SHA256" ] || fehler "Prüfsumme des PALM-Archivs falsch: $ist (erwartet $PALM_SHA256)"
  log "Prüfsumme ok: $ist"
  lauf tar -xzf "$ziel" -C "$(dirname "$KC_PALM_SRC")"
  [ -d "$KC_PALM_SRC" ] || fehler "nach dem Entpacken fehlt $KC_PALM_SRC"
fi
[ "$(cat "$KC_PALM_SRC/VERSION")" = "25.10.1" ] || fehler "unerwartete PALM-Version $(cat "$KC_PALM_SRC/VERSION")"

# 2. Bauen (PALM-Installer; Rückfragen zu optionaler Software mit y beantworten)
if [ -x "$KC_PALM_BUILD/bin/palmrun" ] && [ -f "$KC_PALM_BUILD/.palm.config.default" ]; then
  log "PALM schon gebaut: $KC_PALM_BUILD"
else
  log "\$ bash install -p $KC_PALM_BUILD   (in $KC_PALM_SRC, dauert einige Minuten)"
  ( set +o pipefail; cd "$KC_PALM_SRC" && yes y | bash install -p "$KC_PALM_BUILD" ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "PALM-Installer fehlgeschlagen (siehe $KC_INSTALL_LOG)"
  [ -f "$KC_PALM_BUILD/.palm.config.default" ] || fehler "PALM-Installer schrieb keine .palm.config.default"
fi
export PATH="$KC_PALM_BUILD/bin:$PATH"

# 3. Arbeitsordner: Konfiguration aus der des Installers, nur die Pfade auf den Arbeitsordner
mkdir -p "$KC_JOBS" "$KC_PALM_ARBEIT/tmp"
cfg="$KC_PALM_ARBEIT/.palm.config.gfortran_default"
if [ -f "$cfg" ]; then
  log "Konfiguration vorhanden, unverändert: $cfg"
else
  sed -e "s#^%base_directory .*#%base_directory      $KC_PALM_ARBEIT#" \
      -e "s#^%base_data .*#%base_data           $KC_JOBS#" \
      -e "s#^%user_source_path .*#%user_source_path    $KC_JOBS/\$run_identifier/USER_CODE#" \
      -e "s#^%fast_io_catalog .*#%fast_io_catalog     $KC_PALM_ARBEIT/tmp#" \
      -e "s#^%restart_data_path .*#%restart_data_path   $KC_PALM_ARBEIT/tmp#" \
      -e "s#^%output_data_path .*#%output_data_path    $KC_JOBS#" \
      -e "s#^%local_jobcatalog .*#%local_jobcatalog    $KC_JOBS/\$run_identifier/LOG_FILES#" \
      "$KC_PALM_BUILD/.palm.config.default" > "$cfg"
  log "Konfiguration geschrieben: $cfg (Compileroptionen wie vom PALM-Installer)"
fi
[ -f "$KC_PALM_ARBEIT/.palm.iofiles" ] || [ ! -f "$KC_PALM_BUILD/.palm.iofiles" ] || lauf cp "$KC_PALM_BUILD/.palm.iofiles" "$KC_PALM_ARBEIT/"
if [ -d "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default" ]; then
  log "MAKE_DEPOSITORY_gfortran_default vorhanden"
else
  log "\$ cd $KC_PALM_ARBEIT && palmbuild -v -c gfortran_default"
  ( cd "$KC_PALM_ARBEIT" && palmbuild -v -c gfortran_default < /dev/null ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "palmbuild fehlgeschlagen (siehe $KC_INSTALL_LOG)"
fi
log "PALM bereit: palmrun = $KC_PALM_BUILD/bin/palmrun, Arbeitsordner $KC_PALM_ARBEIT"
