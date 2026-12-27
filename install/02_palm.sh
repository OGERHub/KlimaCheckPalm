#!/bin/bash
# PALM 25.10.1 aus dem festgelegten Archiv vorbereiten. GPLv3, außerhalb des Repositorys.
# --nur-csd entpackt nur den vom Webknoten benötigten Baumgenerator.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
install_vorgaben
ARCHIV=""; nur_csd=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --nur-csd) nur_csd=1; shift;;
    --archiv) ARCHIV="$(realpath -e "${2:?Archivpfad fehlt}")"; shift 2;;
    *) fehler "Unbekannte Option: $1";;
  esac
done
if [ "$KC_ROLLE" = web ]; then nur_csd=1; fi
if [ "$nur_csd" -eq 0 ]; then
  for w in gfortran mpif90 mpirun nf-config nc-config cmake make; do
    gibt "$w" || fehler "$w fehlt (install/01_systempakete.sh)"
  done
fi

archiv_pruefen() {
  if [ -z "$ARCHIV" ]; then
    ARCHIV="$(dirname "$KC_PALM_SRC")/palm_model_system-$PALM_COMMIT.tar.gz"
    if [ ! -f "$ARCHIV" ]; then
      mkdir -p "$(dirname "$ARCHIV")"
      local temp
      temp=$(mktemp "$ARCHIV.XXXXXX")
      log "PALM-Archiv herunterladen"
      if ! curl -fL --retry 3 -o "$temp" "$PALM_URL" >> "$KC_INSTALL_LOG" 2>&1; then
        rm -f "$temp"
        fehler "PALM-Archiv konnte nicht geladen werden (siehe $KC_INSTALL_LOG)"
      fi
      if ! summe_pruefen "$temp"; then
        rm -f "$temp"
        fehler "Prüfsumme des geladenen PALM-Archivs falsch (erwartet $PALM_SHA256)"
      fi
      mv -f "$temp" "$ARCHIV"
    fi
  fi
  summe_pruefen "$ARCHIV" || fehler "Prüfsumme des PALM-Archivs falsch: $ARCHIV (erwartet $PALM_SHA256)"
  log "Prüfsumme des PALM-Archivs stimmt"
}

summe_pruefen() {
  local ist
  ist=$(sha256sum < "$1") && [ "${ist%% *}" = "$PALM_SHA256" ]
}

if [ "$nur_csd" -eq 1 ]; then
  if [ ! -f "$KC_PALM_CSD/palm_csd/vegetation.py" ]; then
    [ ! -e "$KC_PALM_CSD" ] || fehler "palm_csd-Ordner ist unvollständig: $KC_PALM_CSD (anderen KC_PALM_CSD-Pfad wählen)"
    archiv_pruefen
    mkdir -p "$(dirname "$KC_PALM_CSD")"
    temp_csd=$(mktemp -d "$(dirname "$KC_PALM_CSD")/.palm-csd.XXXXXX")
    trap 'rm -rf -- "$temp_csd"' EXIT
    lauf tar -xzf "$ARCHIV" -C "$temp_csd" --strip-components=4 \
      "palm_model_system-$PALM_COMMIT/packages/static_driver/palm_csd"
    [ -f "$temp_csd/palm_csd/vegetation.py" ] || fehler "Baumgenerator fehlt im PALM-Archiv"
    mv -nT "$temp_csd" "$KC_PALM_CSD"
  fi
  log "palm_csd bereit: $KC_PALM_CSD"
  exit 0
fi

# Vorhandenes PALM wird erkannt und nicht neu geladen oder übersetzt (Quelltextversion, Build, Bindung der
# Bibliotheken); "gebaut" hält fest, ob dieser Lauf etwas entpackt oder übersetzt hat.
gebaut=0
if [ -d "$KC_PALM_SRC/packages/palm/model/src" ]; then
  log "PALM-Quelltext vorhanden: $KC_PALM_SRC"
else
  gebaut=1
  archiv_pruefen
  mkdir -p "$KC_PALM_SRC"
  lauf tar -xzf "$ARCHIV" -C "$KC_PALM_SRC" --strip-components=1
fi
[ "$(cat "$KC_PALM_SRC/VERSION")" = "$PALM_VERSION" ] || fehler "unerwartete PALM-Version in $KC_PALM_SRC/VERSION"

cfg="$KC_PALM_ARBEIT/.palm.config.gfortran_default"
if [ -x "$KC_PALM_BUILD/bin/palmrun" ] && [ -x "$KC_PALM_BUILD/bin/palmbuild" ] &&
   { [ -f "$KC_PALM_BUILD/.palm.config.default" ] || [ -f "$cfg" ]; }; then
  log "PALM schon gebaut: $KC_PALM_BUILD"
else
  gebaut=1
  log "\$ bash install -p $KC_PALM_BUILD   (in $KC_PALM_SRC, dauert einige Minuten)"
  # CMake 4 verlangt bei den alten Projektdateien von PALM 25.10.1 eine Mindest-Policy.
  ( set +o pipefail; cd "$KC_PALM_SRC" && yes y | CMAKE_POLICY_VERSION_MINIMUM=3.5 bash install -p "$KC_PALM_BUILD" ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "PALM-Installer fehlgeschlagen (siehe $KC_INSTALL_LOG)"
  [ -f "$KC_PALM_BUILD/.palm.config.default" ] || fehler "PALM-Installer schrieb keine .palm.config.default"
fi
export PATH="$KC_PALM_BUILD/bin:$PATH"

mkdir -p "$KC_JOBS" "$KC_PALM_ARBEIT/tmp"
if [ -f "$cfg" ] && [ "$KC_ROLLE" = gesamt ]; then
  log "Konfiguration vorhanden: $cfg"
else
  # neue Datei: Compileroptionen nach install/konfiguration.py (PALM_COMPILEROPTIONEN), ohne -Werror; die verwendeten
  # Optionen stehen im Installationsprotokoll (creu 26.12.2026)
  lauf python3 "$H/konfiguration.py" palm-schreiben "$cfg" "$KC_PALM_BUILD/.palm.config.default" --compileroptionen
fi
[ -f "$KC_PALM_ARBEIT/.palm.iofiles" ] || [ ! -f "$KC_PALM_BUILD/.palm.iofiles" ] || lauf cp "$KC_PALM_BUILD/.palm.iofiles" "$KC_PALM_ARBEIT/"
if [ -x "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default/palm" ]; then
  log "MAKE_DEPOSITORY_gfortran_default vorhanden"
else
  gebaut=1
  log "\$ cd $KC_PALM_ARBEIT && palmbuild -v -c gfortran_default"
  ( cd "$KC_PALM_ARBEIT" && palmbuild -v -c gfortran_default < /dev/null ) >> "$KC_INSTALL_LOG" 2>&1 \
    || fehler "palmbuild fehlgeschlagen (siehe $KC_INSTALL_LOG)"
fi
[ -x "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default/palm" ] || fehler "palmbuild hat kein ausführbares PALM erzeugt"
# Build-Prüfung: alle gebundenen Bibliotheken auffindbar (rrtmg/rrtmg.so ist relativ und wird erst im Lauf aufgelöst)
! ldd "$KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default/palm" 2>&1 | grep -v "^\s*rrtmg/" | grep -q "not found" \
  || fehler "PALM (gfortran_default) findet Bibliotheken nicht: ldd $KC_PALM_ARBEIT/MAKE_DEPOSITORY_gfortran_default/palm"
if [ "$gebaut" -eq 0 ]; then
  log "PALM vorhanden, übersprungen: Quelltext $PALM_VERSION, Build $KC_PALM_BUILD, MAKE_DEPOSITORY_gfortran_default geprüft"
fi
log "PALM bereit: palmrun = $KC_PALM_BUILD/bin/palmrun, Arbeitsordner $KC_PALM_ARBEIT"
