#!/bin/bash
# KlimaCheck-venv, Datenordner und lokale Umgebungsdatei einrichten.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
lade_umgebung
repo_pruefen
install_vorgaben
if [ "$KC_ROLLE" != gesamt ]; then
  python3 "$H/konfiguration.py" vorpruefen
fi
lauf bash "$KC_REPO/scripts/venv_anlegen.sh"
if [ "$KC_ROLLE" = gesamt ]; then
  mkdir -p "$KC_DATEN/projekte" "$KC_DATEN/gemeinsam/klima/meteo" \
           "$KC_PAKETE" "$KC_SZENARIEN" "$KC_BATCHES" "$KC_DATEN/protokoll"
else
  python3 "$H/konfiguration.py" ablage-anlegen
fi
[ -d "$KC_PALM_CSD" ] || log "Hinweis: palm_csd fehlt unter $KC_PALM_CSD (install/02_palm.sh)"
python3 "$H/konfiguration.py" umgebung
log "Umgebungsdatei geschrieben: $KC_UMGEBUNG"
