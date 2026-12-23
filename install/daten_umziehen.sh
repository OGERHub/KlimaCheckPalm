#!/bin/bash
# Datenordner (KC_DATEN, docs/ablage.md) an einen neuen Ort verschieben und die Umgebungsdatei
# (install/04_klimacheck.sh) mit dem neuen KC_DATEN neu schreiben. Vorher die Weboberfläche beenden.
#   bash install/daten_umziehen.sh /pfad/zu/klimacheck_daten [alter_ordner]
# Alter Ort: zweites Argument, sonst KC_DATEN bzw. der Elternordner von KC_PAKETE aus der
# Umgebungsdatei. Bricht ab, wenn die Warteschlange nicht leer ist (docs/laufverwaltung.md), ein
# älterer Batch läuft (batch.pid mit lebendem Prozess) oder das Ziel schon existiert. mv über Dateisysteme kopiert und löscht die Quelle erst nach vollständiger Kopie.
set -euo pipefail
ziel="${1:?Ziel angeben, z. B. /pfad/zu/klimacheck_daten}"
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
# shellcheck disable=SC1090
[ -f "$U" ] && . "$U"
alt="${2:-${KC_DATEN:-${KC_PAKETE:+$(dirname "$KC_PAKETE")}}}"
[ -n "$alt" ] && [ -d "$alt" ] || { echo "alter Datenordner unbekannt ($alt); als zweites Argument angeben" >&2; exit 2; }
alt="$(realpath "$alt")"; ziel="$(realpath -m "$ziel")"
[ "$alt" != "$ziel" ] || { echo "Datenordner liegt schon in $ziel"; exit 0; }
[ ! -e "$ziel" ] || { echo "Ziel existiert schon: $ziel" >&2; exit 2; }
if compgen -G "$alt/warteschlange/*.json" > /dev/null; then
  echo "Warteschlange nicht leer ($alt/warteschlange); erst abarbeiten oder Einträge entfernen" >&2; exit 2
fi
for p in "$alt"/batches/*/batch.pid; do
  [ -f "$p" ] && kill -0 "$(cat "$p")" 2> /dev/null && { echo "Batch läuft ($p); erst danach umziehen" >&2; exit 2; }
done
export KC_DATEN="$ziel" KC_INSTALL_LOG="${TMPDIR:-/tmp}/klimacheck_umzug_$(date -u +%Y%m%dT%H%M%SZ).log"
unset KC_PAKETE KC_SZENARIEN KC_BATCHES KC_PROTOKOLL
source "$(dirname "$0")/lib.sh"
repo_pruefen
install_vorgaben
log "Umzug Datenordner: $alt -> $ziel"
mkdir -p "$(dirname "$ziel")"
lauf mv "$alt" "$ziel"
lauf bash "$KC_REPO/install/04_klimacheck.sh"
mkdir -p "$ziel/protokoll" && cp "$KC_INSTALL_LOG" "$ziel/protokoll/"
log "fertig. Neu laden: source $KC_UMGEBUNG; Weboberfläche neu starten: web/starten.sh"
