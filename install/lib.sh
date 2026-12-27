# Gemeinsame Vorgaben und Hilfen für die Installationsskripte (wird mit "source" geladen).
# Alle Pfade lassen sich vorab per Umgebungsvariable ändern; geschrieben werden sie nach
# $KC_UMGEBUNG (Vorgabe ~/.config/klimacheck/umgebung.sh), das web/starten.sh und Batch lesen.

KC_UMGEBUNG="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
PALM_METEO_PATCHES=(palm_meteo_25.10.1_klimacheck.patch palm_meteo_lad_modellgitter.patch)
# Importtest der PALM-meteo-venv: numpy, cftime und netCDF4 müssen aus der venv selbst kommen (keine Systempakete).
PMETEO_IMPORTTEST='import sys, numpy, cftime, netCDF4, palmmeteo
fremd = [m.__name__ for m in (numpy, cftime, netCDF4) if not m.__file__.startswith(sys.prefix)]
sys.exit("aus Systempaketen: " + ", ".join(fremd) if fremd else 0)'

# Die lokale Datei liefert Vorgaben. Explizit gesetzte Installationsparameter haben Vorrang.
lade_umgebung() {
  [ ! -e "$KC_UMGEBUNG" ] && [ ! -L "$KC_UMGEBUNG" ] && return 0
  if [ ! -f "$KC_UMGEBUNG" ] || [ -L "$KC_UMGEBUNG" ]; then
    echo "Umgebungsdatei muss eine lokale reguläre Datei sein: $KC_UMGEBUNG" >&2
    return 1
  fi
  local -A vorgaben=()
  local var alte_daten
  for var in KC_REPO KC_ROLLE KC_DEV KC_PALM_SRC KC_PALM_BUILD KC_PALM_ARBEIT KC_JOBS \
             KC_PMETEO KC_PMETEO_VENV KC_PALM_CSD KC_DATEN KC_VENV KC_KERNE KC_KNOTENSCHLUESSEL \
             KC_PAKETE KC_SZENARIEN KC_BATCHES KC_PROTOKOLL KC_HOST KC_PORT \
             KC_BENUTZER KC_ABARBEITER KC_PALMRUN_OPTIONEN KC_NC_MPI_INC KC_NC_MPI_LIB \
             KC_NETCDFF_MPI KC_MAKE_J KC_DATENSCHUTZ KC_SITZUNG_SCHLUESSEL KC_SPRACHE \
             KC_PALM_STUFE KC_PALM_STUFE_BESTAETIGT KC_PALM_STUFE_VORGABE; do
    if [ -v "$var" ]; then vorgaben[$var]=${!var}; fi
  done
  unset KC_ROLLE KC_DATEN
  source "$KC_UMGEBUNG" || return 1
  if [ -n "${vorgaben[KC_ROLLE]:-}" ] && [ "${KC_ROLLE:-gesamt}" != "${vorgaben[KC_ROLLE]}" ]; then
    echo "Die Umgebungsdatei gehört zur Rolle ${KC_ROLLE:-gesamt}. Für die neue Rolle eine andere KC_UMGEBUNG wählen." >&2
    return 1
  fi
  alte_daten=${KC_DATEN:-}
  if [ "${vorgaben[KC_DATEN]:-$alte_daten}" != "$alte_daten" ]; then
    unset KC_PAKETE KC_SZENARIEN KC_BATCHES KC_PROTOKOLL
    if [ "${KC_ROLLE:-gesamt}" != gesamt ]; then unset KC_JOBS; fi
  fi
  for var in "${!vorgaben[@]}"; do export "$var=${vorgaben[$var]}"; done
}

# Schutz gegen ein fremdes Repository (Nachtrag B1, creu 23.12.2026): Jedes Skript unter install/, das $KC_REPO oder
# $KC_VENV nutzt, ruft dies vor install_vorgaben und vor jedem Schreiben auf oder nutzt nur das eigene Repository. Bricht ab, wenn KC_REPO (aus der Umgebungsdatei oder
# dem Aufruf) aufgelöst nicht das Repository ist, in dem das Skript liegt; ohne KC_REPO gilt dieses Repository.
repo_pruefen() {
  local eigen repo
  eigen="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
  repo="$(cd "${KC_REPO:-$eigen}" 2>/dev/null && pwd -P)" || repo="${KC_REPO:-$eigen}"
  [ "$repo" = "$eigen" ] && return 0
  echo "KC_REPO zeigt auf ein anderes Repository: $repo; dieses Skript liegt in $eigen." >&2
  echo "Umgebungsdatei (KC_UMGEBUNG): $KC_UMGEBUNG. Abbruch, nichts geschrieben." >&2
  echo "Für die Instanz auf 8011 KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh setzen." >&2
  return 2
}

install_vorgaben() {
  KC_REPO="${KC_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
  PALM_VERSION="25.10.1"
  PALM_COMMIT="d0c15822d0c60a665445286b3036ac04eef7a3d6"
  PALM_SHA256="f3e79509b76f9cd194fa5ab5e89db0cc79dd0f2f9e4c7ffa4cbaf5afefdff825"   # Archiv-Prüfsumme, 2026-11-11
  PALM_URL="https://gitlab.palm-model.org/releases/palm_model_system/-/archive/${PALM_COMMIT}/palm_model_system-${PALM_COMMIT}.tar.gz"
  # PALM-Übersetzung dieses Repositorys (core/klimacheck_core/laufzeit.py PALM_KONFIG; 0.2: gfortran_parallel aus
  # install/02b_palm_parallel.sh). Aus dem Repository dieser Skripte, nicht aus KC_REPO.
  PALM_KONFIG="$(python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/core/klimacheck_core/laufzeit.py" palm-konfig)"

  KC_DEV="${KC_DEV:-$HOME/dev}"
  KC_PALM_SRC="${KC_PALM_SRC:-$KC_DEV/_palm_src/palm_model_system-$PALM_COMMIT}"
  KC_PALM_BUILD="${KC_PALM_BUILD:-$KC_DEV/_palm_build}"
  KC_PALM_ARBEIT="${KC_PALM_ARBEIT:-$KC_DEV/_palm_runs}"
  KC_PMETEO="${KC_PMETEO:-$KC_DEV/_palm_meteo}"
  KC_PMETEO_VENV="${KC_PMETEO_VENV:-$KC_PMETEO/.venv}"
  KC_PALM_CSD="${KC_PALM_CSD:-$KC_PALM_SRC/packages/static_driver/palm_csd}"
  KC_DATEN="${KC_DATEN:-$HOME/klimacheck_daten}"          # Daten nicht unter dev/ (docs/ablage.md)
  KC_ROLLE="${KC_ROLLE:-gesamt}"
  case "$KC_ROLLE" in
    gesamt) KC_JOBS="${KC_JOBS:-$KC_PALM_ARBEIT/JOBS}" ;;
    web|rechner) KC_JOBS="${KC_JOBS:-$KC_DATEN/JOBS}" ;;
    *) echo "Ungültige Rolle: $KC_ROLLE (web, rechner oder gesamt)" >&2; return 2 ;;
  esac
  KC_PAKETE="${KC_PAKETE:-$KC_DATEN/pakete}"
  KC_SZENARIEN="${KC_SZENARIEN:-$KC_DATEN/szenarien}"
  KC_BATCHES="${KC_BATCHES:-$KC_DATEN/batches}"
  KC_PROTOKOLL="${KC_PROTOKOLL:-$KC_DATEN/protokoll/web.jsonl}"
  KC_KNOTENSCHLUESSEL="${KC_KNOTENSCHLUESSEL:-$(dirname "$KC_UMGEBUNG")/knoten.schluessel}"
  KC_BENUTZER="${KC_BENUTZER:-$HOME/.config/klimacheck/benutzer_profile.json}"
  KC_VENV="${KC_VENV:-$KC_REPO/.venv}"
  KC_HOST="${KC_HOST:-127.0.0.1}"
  KC_PORT="${KC_PORT:-8008}"
  KC_ABARBEITER="${KC_ABARBEITER:-1}"
  # Kerne: physische Leistungskerne (Hybrid: nur P-Kerne), Zweierpotenz, ohne Erkennung 8 (core/klimacheck_core/laufzeit.py).
  # Aus dem Repository dieser Skripte, nicht aus KC_REPO (Nachtrag B1, creu 23.12.2026), wie PALM_KONFIG.
  KC_KERNE="${KC_KERNE:-$(python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/core/klimacheck_core/laufzeit.py" kerne 2>/dev/null || echo 8)}"
  local log_ordner="$KC_DATEN/protokoll"
  if [ "$KC_ROLLE" != gesamt ]; then log_ordner="$(dirname "$KC_UMGEBUNG")/protokoll"; fi
  KC_INSTALL_LOG="${KC_INSTALL_LOG:-$log_ordner/install_$(date -u +%Y%m%dT%H%M%SZ).log}"
  export KC_REPO KC_ROLLE KC_DEV KC_PALM_SRC KC_PALM_BUILD KC_PALM_ARBEIT KC_JOBS \
         KC_PMETEO KC_PMETEO_VENV KC_PALM_CSD KC_DATEN KC_VENV KC_KERNE KC_UMGEBUNG \
         KC_INSTALL_LOG KC_PAKETE KC_SZENARIEN KC_BATCHES KC_PROTOKOLL KC_KNOTENSCHLUESSEL \
         KC_HOST KC_PORT KC_ABARBEITER KC_BENUTZER
}

systempakete() {
  PAKETE=(git curl python3 python3-venv python3-pip)
  if [ "$KC_ROLLE" != web ]; then
    PAKETE+=(build-essential gfortran cmake make patch openmpi-bin libopenmpi-dev
             libnetcdf-dev libnetcdff-dev netcdf-bin libfftw3-dev python3-dev gdal-bin libgdal-dev
             libnetcdf-mpi-dev libhdf5-mpi-dev)
  fi
}

log() {
  mkdir -p "$(dirname "$KC_INSTALL_LOG")" || return 1
  printf '%s  %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$KC_INSTALL_LOG"
}
fehler() { log "FEHLER: $*"; exit 1; }
# Befehl protokollieren und ausführen; Ausgabe ins Installationsprotokoll
lauf() { log "\$ $*"; "$@" >> "$KC_INSTALL_LOG" 2>&1 || fehler "Befehl fehlgeschlagen: $* (siehe $KC_INSTALL_LOG)"; }
gibt() { command -v "$1" > /dev/null 2>&1; }

# mpirun ohne Netzwerkverbindung: Einstellung aus core/klimacheck_core/laufzeit.py (MPI_OHNE_NETZ, mit Begründung);
# ein schon gesetzter Wert gilt weiter (creu 27.12.2026)
mpi_ohne_netz() {
  eval "$(python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/core/klimacheck_core/laufzeit.py" mpi-ohne-netz)"
}

# System aus /etc/os-release (KC_OS_RELEASE für Tests) mit Stand aus install/systeme.txt (creu 26.12.2026). Ein
# anderes System bekommt nur einen Hinweis, keine Sperre.
system_text() {
  local datei="${KC_OS_RELEASE:-/etc/os-release}" liste id="" ver="" name="" bekannt=""
  local s_id s_ver s_name s_cc s_py s_stand s_datum
  liste="$(dirname "${BASH_SOURCE[0]}")/systeme.txt"
  if [ -r "$datei" ]; then
    id=$(sed -n 's/^ID=//p' "$datei" | tr -d '"' | head -n 1)
    ver=$(sed -n 's/^VERSION_ID=//p' "$datei" | tr -d '"' | head -n 1)
    name=$(sed -n 's/^PRETTY_NAME=//p' "$datei" | tr -d '"' | head -n 1)
  fi
  while IFS='|' read -r s_id s_ver s_name s_cc s_py s_stand s_datum; do
    case "$s_id" in ''|\#*) continue;; esac
    if [ "$s_id" = "$id" ] && [ "$s_ver" = "$ver" ]; then
      if [ "$s_datum" = "–" ]; then
        echo "System: $s_name ($s_cc, $s_py), Stand: $s_stand"
      else
        echo "System: $s_name ($s_cc, $s_py), Stand: $s_stand, letzter vollständiger Durchlauf $s_datum"
      fi
      return 0
    fi
    bekannt="${bekannt:+$bekannt, }$s_name"
  done < "$liste"
  echo "Hinweis: ${name:-${id:-unbekanntes System}} steht nicht in der Liste der unterstützten Systeme ($bekannt;" \
       "install/systeme.txt). Die Einrichtung läuft weiter, ist auf diesem System aber nicht geprüft."
}
