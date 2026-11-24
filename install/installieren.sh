#!/bin/bash
# KlimaCheck auf Debian/Ubuntu einrichten. Ohne Optionen am Terminal öffnet sich der Dialog.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"

hilfe() {
  cat <<'HILFE'
Aufruf: bash install/installieren.sh [--interaktiv] [--rolle web|rechner|gesamt]
                                     [--archiv DATEI] [--dienst nein|vorbereiten|starten]
Ohne Optionen am Terminal fragt der Installer nach Rolle und Pfaden.
Mit --rolle lässt er sich über Umgebungsvariablen steuern (siehe install/README.md).
--ja installiert fehlende Systempakete über apt. Mit --interaktiv bleibt der Dialog aktiv.
HILFE
}

dialog=0; rolle=""; dienst=""; archiv=""; apt=()
if [ "$#" -eq 0 ] && [ -t 0 ]; then dialog=1; fi
while [ "$#" -gt 0 ]; do
  case "$1" in
    --hilfe|-h|--help) hilfe; exit 0;;
    --interaktiv) dialog=1; shift;;
    --ja) apt=(--ja); shift;;
    --rolle|--archiv|--dienst)
      [ "$#" -ge 2 ] && [ -n "$2" ] && [[ "$2" != --* ]] || { hilfe >&2; exit 2; }
      case "$1" in --rolle) rolle=$2;; --archiv) archiv=$2;; --dienst) dienst=$2;; esac
      shift 2;;
    *) echo "Unbekannte Option: $1" >&2; hilfe >&2; exit 2;;
  esac
done

frage() {
  local name=$1 text=$2 standard=${3:-} antwort
  if [ -n "$standard" ]; then printf '%s [%s]: ' "$text" "$standard" >&2
  else printf '%s: ' "$text" >&2; fi
  IFS= read -r antwort || { echo "Einrichtung abgebrochen." >&2; exit 2; }
  printf -v "$name" '%s' "${antwort:-$standard}"
}

if [ -n "$rolle" ]; then export KC_ROLLE=$rolle; fi
lade_umgebung
if [ "$dialog" -eq 1 ] && [ -z "$rolle" ]; then
  frage rolle "Rolle (web, rechner oder gesamt)" "${KC_ROLLE:-web}"
  if [ -f "$KC_UMGEBUNG" ] && [ "$rolle" != "${KC_ROLLE:-gesamt}" ]; then
    echo "Die Umgebungsdatei gehört zur Rolle ${KC_ROLLE:-gesamt}. Für die neue Rolle eine andere KC_UMGEBUNG wählen." >&2
    exit 2
  fi
  export KC_ROLLE=$rolle
fi
case "${KC_ROLLE:-gesamt}" in
  web|rechner)
    if [ "$dialog" -eq 1 ]; then
      alte_daten=${KC_DATEN:-}
      frage KC_DATEN "Pfad der bereitgestellten gemeinsamen Datenablage" "${KC_DATEN:-$HOME/klimacheck_daten}"
      if [ -n "$alte_daten" ] && [ "$alte_daten" != "$KC_DATEN" ]; then
        unset KC_JOBS KC_BATCHES KC_PAKETE KC_SZENARIEN KC_PROTOKOLL
      fi
      frage KC_JOBS "Gemeinsamer PALM-Jobordner" "${KC_JOBS:-$KC_DATEN/JOBS}"
      frage KC_BATCHES "Gemeinsamer Ordner für Aufträge und Batches" "${KC_BATCHES:-$KC_DATEN/batches}"
      frage KC_KNOTENSCHLUESSEL "Lokale Knotenschlüsseldatei" "${KC_KNOTENSCHLUESSEL:-$(dirname "$KC_UMGEBUNG")/knoten.schluessel}"
      if [ "$KC_ROLLE" = rechner ]; then
        frage KC_PALM_ARBEIT "Lokaler PALM-Arbeitsordner" "${KC_PALM_ARBEIT:-${KC_DEV:-$HOME/dev}/_palm_runs}"
        frage KC_KERNE "Anzahl PALM-Prozesse" "${KC_KERNE:-$(python3 "$H/../core/klimacheck_core/laufzeit.py" kerne 2>/dev/null || echo 8)}"
      else
        frage KC_HOST "Adresse des Webdienstes" "${KC_HOST:-127.0.0.1}"
        frage KC_PORT "Port des Webdienstes" "${KC_PORT:-8008}"
        export KC_HOST KC_PORT
      fi
      [ -n "$archiv" ] || frage archiv "Pfad zum PALM-Archiv (leer für vorhandene Dateien oder Download)"
      [ -n "$dienst" ] || frage dienst "Benutzerdienst (nein, vorbereiten oder starten)" vorbereiten
    fi
    ;;
esac
install_vorgaben
dienst=${dienst:-nein}
case "$dienst" in nein|vorbereiten|starten) ;; *) echo "Ungültige Dienstauswahl: $dienst" >&2; exit 2;; esac
if [ "$KC_ROLLE" = gesamt ] && [ "$dienst" != nein ]; then
  echo "Die Dienstauswahl gilt für Web- und Rechenknoten." >&2; exit 2
fi
if [ "$KC_ROLLE" != gesamt ]; then
  python3 "$H/konfiguration.py" vorpruefen
  printf 'Rolle: %s\nDatenablage: %s\nJobordner: %s\nAufträge und Batches: %s\nLokale Umgebung: %s\nBenutzerdienst: %s\n' \
    "$KC_ROLLE" "$KC_DATEN" "$KC_JOBS" "$KC_BATCHES" "$KC_UMGEBUNG" "$dienst"
else
  printf 'Rolle: gesamt\nDatenablage: %s\nLokale Umgebung: %s\n' "$KC_DATEN" "$KC_UMGEBUNG"
fi
if [ "$dialog" -eq 1 ]; then
  frage bestaetigt "Einrichtung ausführen (j/N)" n
  case "$bestaetigt" in j|J|ja|Ja|JA) ;; *) echo "Einrichtung abgebrochen."; exit 0;; esac
fi

archiv_option=()
if [ -n "$archiv" ]; then archiv_option=(--archiv "$archiv"); fi
log "KlimaCheck-Installation: $KC_ROLLE, Repository $KC_REPO"
bash "$H/01_systempakete.sh" "${apt[@]}" || {
  [ "$?" -ne 3 ] || fehler "Systempakete fehlen (siehe oben), dann erneut starten"
  exit 1
}
if [ "$KC_ROLLE" = web ]; then
  bash "$H/02_palm.sh" --nur-csd "${archiv_option[@]}"
else
  bash "$H/02_palm.sh" "${archiv_option[@]}"
  bash "$H/03_palm_meteo.sh"
fi
bash "$H/04_klimacheck.sh"
if [ "$KC_ROLLE" = gesamt ]; then
  bash "$H/pruefen.sh" || log "Hinweis: Die vollständige Prüfung umfasst auch Bestandsdaten und den Burntest."
  log "Daten vom alten Rechner: dort install/daten_packen.sh, hier entpacken. Start: bash web/starten.sh"
else
  bash "$H/pruefen.sh"
  if [ "$dienst" != nein ]; then
    unit=$(python3 "$H/konfiguration.py" dienst)
    log "Benutzerdienst vorbereitet: $unit"
    if [ "$dienst" = starten ]; then
      lauf systemctl --user daemon-reload
      lauf systemctl --user enable --now "${unit##*/}"
      lauf systemctl --user is-active "${unit##*/}"
    fi
  fi
  log "Fertig. Im Vordergrund: bash install/knoten_starten.sh $KC_ROLLE (mit KC_UMGEBUNG=$KC_UMGEBUNG)"
  if [ "$KC_ROLLE" = web ]; then
    log "Zum Koppeln dieselbe Schlüsseldatei vertraulich auf den Rechenknoten übertragen: $KC_KNOTENSCHLUESSEL"
  fi
fi
