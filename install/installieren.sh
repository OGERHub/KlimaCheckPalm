#!/bin/bash
# KlimaCheck auf einem neuen Rechner einrichten (Debian/Ubuntu). Jeder Schritt lässt sich
# einzeln wiederholen; was schon da ist, bleibt unverändert. Protokoll unter
# $KC_DATEN/protokoll/install_<zeit>.log.
#   bash install/installieren.sh                         # alle Schritte, Systempakete nur anzeigen
#   bash install/installieren.sh --ja                    # Systempakete mit sudo installieren
#   bash install/installieren.sh --archiv palm.tar.gz    # PALM-Archiv nicht herunterladen
#   KC_KERNE=4 bash install/installieren.sh              # PALM-Läufe mit 4 statt 8 Prozessen
set -euo pipefail
H="$(dirname "$0")"
source "$H/lib.sh"
JA=""; ARCHIV=()
while [ $# -gt 0 ]; do case "$1" in --ja) JA=--ja;; --archiv) ARCHIV=(--archiv "$2"); shift;; *) fehler "unbekannt: $1";; esac; shift; done
log "KlimaCheck-Installation: Repository $KC_REPO, Arbeitsordner $KC_DEV, $KC_KERNE Kerne"
bash "$H/01_systempakete.sh" $JA || { [ $? -eq 3 ] && fehler "Systempakete fehlen (siehe oben), dann erneut starten"; exit 1; }
bash "$H/02_palm.sh" "${ARCHIV[@]}"
bash "$H/03_palm_meteo.sh"
bash "$H/04_klimacheck.sh"
bash "$H/pruefen.sh" || true
log "Fertig. Daten vom alten Rechner: install/daten_packen.sh dort, hier entpacken. Start: web/starten.sh"
