# Gemeinsame Vorgaben und Hilfen für die Installationsskripte (wird mit "source" geladen).
# Alle Pfade lassen sich vorab per Umgebungsvariable ändern; geschrieben werden sie nach
# $KC_UMGEBUNG (Vorgabe ~/.config/klimacheck/umgebung.sh), das web/starten.sh und Batch lesen.

KC_REPO="${KC_REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
PALM_COMMIT="d0c15822d0c60a665445286b3036ac04eef7a3d6"       # PALM 25.10.1
PALM_SHA256="f3e79509b76f9cd194fa5ab5e89db0cc79dd0f2f9e4c7ffa4cbaf5afefdff825"   # Archiv, gemessen auf hal2 2026-11-11
PALM_URL="https://gitlab.palm-model.org/releases/palm_model_system/-/archive/${PALM_COMMIT}/palm_model_system-${PALM_COMMIT}.tar.gz"

KC_DEV="${KC_DEV:-$HOME/dev}"
KC_PALM_SRC="${KC_PALM_SRC:-$KC_DEV/_palm_src/palm_model_system-$PALM_COMMIT}"
KC_PALM_BUILD="${KC_PALM_BUILD:-$KC_DEV/_palm_build}"
KC_PALM_ARBEIT="${KC_PALM_ARBEIT:-$KC_DEV/_palm_runs}"
KC_JOBS="${KC_JOBS:-$KC_PALM_ARBEIT/JOBS}"
KC_PMETEO="${KC_PMETEO:-$KC_DEV/_palm_meteo}"
KC_PMETEO_VENV="${KC_PMETEO_VENV:-$KC_PMETEO/.venv}"
KC_PALM_CSD="${KC_PALM_CSD:-$KC_PALM_SRC/packages/static_driver/palm_csd}"
KC_DATEN="${KC_DATEN:-$HOME/klimacheck_daten}"          # Daten nicht unter dev/ (docs/ablage.md)
KC_VENV="${KC_VENV:-$KC_REPO/.venv}"
# Kerne: physische Leistungskerne (Hybrid: nur P-Kerne), Zweierpotenz, ohne Erkennung 8 (core/klimacheck_core/laufzeit.py)
KC_KERNE="${KC_KERNE:-$(python3 "$KC_REPO/core/klimacheck_core/laufzeit.py" kerne 2>/dev/null || echo 8)}"
KC_UMGEBUNG="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
KC_INSTALL_LOG="${KC_INSTALL_LOG:-$KC_DATEN/protokoll/install_$(date -u +%Y%m%dT%H%M%SZ).log}"

mkdir -p "$(dirname "$KC_INSTALL_LOG")"

log() { printf '%s  %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" | tee -a "$KC_INSTALL_LOG"; }
fehler() { log "FEHLER: $*"; exit 1; }
# Befehl protokollieren und ausführen; Ausgabe ins Installationsprotokoll
lauf() { log "\$ $*"; "$@" >> "$KC_INSTALL_LOG" 2>&1 || fehler "Befehl fehlgeschlagen: $* (siehe $KC_INSTALL_LOG)"; }
gibt() { command -v "$1" > /dev/null 2>&1; }
