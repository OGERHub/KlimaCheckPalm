#!/bin/bash
# KlimaCheck-venv anlegen und die Umgebungsdatei schreiben, die web/starten.sh, Batch und
# Burntest lesen. Auf einem schon eingerichteten Rechner (hal2) schreibt das nur die Datei.
set -euo pipefail
source "$(dirname "$0")/lib.sh"
lauf bash "$KC_REPO/scripts/venv_anlegen.sh"
mkdir -p "$KC_DATEN/projekte" "$KC_DATEN/gemeinsam/klima/meteo" "$KC_DATEN/pakete" "$KC_DATEN/szenarien" \
         "$KC_DATEN/batches" "$KC_DATEN/protokoll" "$(dirname "$KC_UMGEBUNG")"
[ -d "$KC_PALM_CSD" ] || log "Hinweis: palm_csd fehlt unter $KC_PALM_CSD (PALM-Bäume gehen erst nach install/02_palm.sh)"
# Zugangsschlüssel für Browser auf anderen Rechnern (Client-Server im LAN, web/starten.sh mit KC_HOST):
# einen vorhandenen behalten, sonst einen neuen erzeugen. Die Datei ist deshalb nur für den Besitzer lesbar.
ZUGANG=${KC_ZUGANG:-$(sed -n "s/^export KC_ZUGANG='\(.*\)'$/\1/p" "$KC_UMGEBUNG" 2>/dev/null || true)}
[ -n "$ZUGANG" ] || ZUGANG=$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')
# Von Hand gesetzte Betriebs- und Schlüsselzeilen bleiben erhalten (die Datei wird sonst neu geschrieben).
BEHALTEN=$(grep -E "^export (KC_PUBLIC_MODE|KC_HOST|KC_PORT|KC_ADMIN_PASSWORT|KC_ADMIN_PASSWORT_HASH|KC_SITZUNG_SCHLUESSEL|KC_SPRACHE)=" "$KC_UMGEBUNG" 2>/dev/null || true)
# Sprache der Kommandozeile und Shellprotokolle (de, en; docs/laufverwaltung.md); Oberfläche wählt selbst
grep -q "^export KC_SPRACHE=" <<<"$BEHALTEN" || BEHALTEN="$BEHALTEN"$'\n'"export KC_SPRACHE='${KC_SPRACHE:-de}'"
grep -q "^export KC_SITZUNG_SCHLUESSEL=" <<<"$BEHALTEN" || \
  BEHALTEN="$BEHALTEN"$'\n'"export KC_SITZUNG_SCHLUESSEL='$(python3 -c 'import secrets; print(secrets.token_urlsafe(36))')'"
umask 077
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
# Web im lokalen Netz: KC_HOST setzen (0.0.0.0 = alle Adressen), Browser dann mit diesem Schlüssel
export KC_ZUGANG='$ZUGANG'
# export KC_HOST=0.0.0.0
# Betrieb und Schlüssel (erhalten; Adminpasswort als Hash: python3 scripts/geheimnisse.py adminpasswort --schreiben)
$BEHALTEN
case ":\$PATH:" in *":$KC_PALM_BUILD/bin:"*) ;; *) export PATH='$KC_PALM_BUILD/bin':"\$PATH";; esac
EOF
chmod 600 "$KC_UMGEBUNG"
log "Umgebungsdatei geschrieben: $KC_UMGEBUNG (enthält den Zugangsschlüssel KC_ZUGANG)"
