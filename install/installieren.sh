#!/bin/bash
# KlimaCheck auf Debian/Ubuntu einrichten. Ohne Optionen am Terminal öffnet sich der Dialog.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"
source "$H/lib.sh"
system_text >&2       # System und Stand aus install/systeme.txt; anderes System nur ein Hinweis (creu 26.12.2026)

hilfe() {
  cat <<'HILFE'
Aufruf: bash install/installieren.sh [--interaktiv] [--rolle web|rechner|gesamt]
                                     [--archiv DATEI] [--dienst nein|vorbereiten|starten]
                                     [--palm-stufe STUFE --palm-stufe-bestaetigt [--palm-stufe-vorgabe]]
Ohne Optionen am Terminal öffnet sich der textgrafische Installationsassistent.
--assistent [Optionen] startet ihn ausdrücklich; --text wählt die Zeilenansicht.
--interaktiv verwendet weiterhin den bisherigen Frage-Antwort-Dialog.
Mit --rolle lässt er sich über Umgebungsvariablen steuern (siehe install/README.md).
--ja installiert fehlende Systempakete über apt. Mit --interaktiv bleibt der Dialog aktiv.
--palm-stufe baut zusätzlich PALM nach CPU-Stufe (v2, v3, v4, nativ), nur mit --palm-stufe-bestaetigt; ohne die
Option fragt install/02b_palm_parallel.sh am Terminal, ohne Terminal bleibt es konservativ. --palm-stufe-vorgabe
macht die gebaute Stufe zur Vorgabe (KC_PALMRUN_OPTIONEN -c gfortran_parallel_<stufe>); siehe install/README.md.
HILFE
}

if { [ "$#" -eq 0 ] && [ -t 0 ]; } || [ "${1:-}" = --assistent ]; then
  if [ "${1:-}" = --assistent ]; then shift; fi
  exec python3 "$H/assistent.py" "$@"
fi

dialog=0; rolle=""; dienst=""; archiv=""; apt=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --hilfe|-h|--help) hilfe; exit 0;;
    --interaktiv) dialog=1; shift;;
    --ja) apt=(--ja); shift;;
    --palm-stufe-bestaetigt) export KC_PALM_STUFE_BESTAETIGT=1; shift;;
    --palm-stufe-vorgabe) export KC_PALM_STUFE_VORGABE=1; shift;;
    --palm-stufe)
      [ "$#" -ge 2 ] && [ -n "$2" ] && [[ "$2" != --* ]] || { hilfe >&2; exit 2; }
      export KC_PALM_STUFE=$2; shift 2;;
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
repo_pruefen          # vor jedem Schreiben und jedem Teilschritt (Nachtrag B1, creu 23.12.2026)
if [ "$dialog" -eq 1 ] && [ -z "$rolle" ]; then
  frage rolle "Rolle (gesamt, web oder rechner)" "${KC_ROLLE:-gesamt}"
  if [ -f "$KC_UMGEBUNG" ] && [ "$rolle" != "${KC_ROLLE:-gesamt}" ]; then
    echo "Die Umgebungsdatei gehört zur Rolle ${KC_ROLLE:-gesamt}. Für die neue Rolle eine andere KC_UMGEBUNG wählen." >&2
    exit 2
  fi
  export KC_ROLLE=$rolle
fi
case "${KC_ROLLE:-gesamt}" in
  gesamt)
    if [ "$dialog" -eq 1 ]; then
      alte_daten=${KC_DATEN:-}
      frage KC_DATEN "Datenordner (frei wählbar)" "${KC_DATEN:-$HOME/klimacheck_daten}"
      if [ -n "$alte_daten" ] && [ "$alte_daten" != "$KC_DATEN" ]; then
        unset KC_BATCHES KC_PAKETE KC_SZENARIEN KC_PROTOKOLL
      fi
      frage KC_PALM_ARBEIT "Lokaler PALM-Arbeitsordner" "${KC_PALM_ARBEIT:-${KC_DEV:-$HOME/dev}/_palm_runs}"
      frage KC_JOBS "PALM-Jobordner" "${KC_JOBS:-$KC_PALM_ARBEIT/JOBS}"
      frage KC_KERNE "Anzahl PALM-Prozesse" "${KC_KERNE:-$(python3 "$H/../core/klimacheck_core/laufzeit.py" kerne 2>/dev/null || echo 8)}"
      frage KC_PORT "Port des Webdienstes" "${KC_PORT:-8008}"
      frage KC_ABARBEITER "Aufträge auf diesem Rechner abarbeiten (1 ja, 0 nein)" "${KC_ABARBEITER:-1}"
      [ -n "$archiv" ] || frage archiv "Pfad zum PALM-Archiv (leer für vorhandene Dateien oder Download)"
      [ -n "$dienst" ] || frage dienst "Benutzerdienst (nein, vorbereiten oder starten)" nein
    fi
    ;;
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
        KC_HOST=127.0.0.1          # nur dieser Rechner; andere Rechner über HTTPS-Tunnel oder Proxy (Schritt A)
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

# Datenordner gleich zu Beginn anlegen, vor Systempaketen und PALM-Bau (creu 27.12.2026): Fehlt das Schreibrecht, soll
# die Einrichtung nicht erst nach dem Bau scheitern. Nur Rolle gesamt; web und rechner nutzen die bereitgestellte Ablage.
if [ "$KC_ROLLE" = gesamt ] && { ! mkdir -p "$KC_DATEN" 2>/dev/null || [ ! -w "$KC_DATEN" ]; }; then
  {
    echo "Der Datenordner $KC_DATEN lässt sich nicht anlegen oder ist nicht beschreibbar."
    echo "Bitte mit Administratorrechten anlegen und dann die Einrichtung erneut starten:"
    printf '  sudo mkdir -p %q\n' "$KC_DATEN"
    printf '  sudo chown %q %q\n' "$(id -un):$(id -gn)" "$KC_DATEN"
  } >&2
  exit 1
fi

# Der Assistent und die klassische Schnittstelle verwenden denselben Schrittplan.
plan_datei=$(mktemp)
trap 'rm -f "$plan_datei"' EXIT
plan_optionen=(--rolle "$KC_ROLLE" --dienst "$dienst")
if [ -n "$archiv" ]; then plan_optionen+=(--archiv "$archiv"); fi
if [ "${#apt[@]}" -gt 0 ]; then plan_optionen+=(--systempakete-installieren); fi
python3 "$H/ablauf.py" "${plan_optionen[@]}" > "$plan_datei"
log "KlimaCheck-Installation: $KC_ROLLE, Repository $KC_REPO"
# Den Plan über Deskriptor 3 lesen: Schritte (z. B. mpirun in 02b) lesen sonst die Standardeingabe und verbrauchen den
# Rest des Plans; die Schleife endete dann ohne Fehler nach dem PALM-Teil (Installationstest 0.2.0-rc1).
# ablauf.py schließt den Plan mit dem Eintrag "ende"; ohne ihn oder ohne erfolgreiche Prüfung gilt nichts als geprüft.
vollstaendig=0; geprueft=0
while IFS= read -r -u 3 -d '' schritt && IFS= read -r -u 3 -d '' anzahl; do
  befehl=()
  for ((i=0; i<anzahl; i++)); do
    IFS= read -r -u 3 -d '' argument
    befehl+=("$argument")
  done
  if [ "$schritt" = ende ]; then vollstaendig=1; continue; fi
  if "${befehl[@]}"; then
    if [ "$schritt" = dienst ]; then log "Benutzerdienst vorbereitet"; fi
    if [ "$schritt" = pruefung ]; then geprueft=1; fi
  else
    rc=$?
    if [ "$schritt" = systempakete ] && [ "$rc" -eq 3 ]; then
      fehler "Systempakete fehlen (siehe oben), dann erneut starten"
    fi
    exit "$rc"
  fi
done 3< "$plan_datei"
[ "$vollstaendig" -eq 1 ] && [ "$geprueft" -eq 1 ] \
  || fehler "Installationsplan nicht vollständig ausgeführt; nichts als geprüft melden (Protokoll $KC_INSTALL_LOG)"
if [ "$KC_ROLLE" = gesamt ]; then
  log "Installation geprüft. Gesamttest: bash install/pruefen.sh; Rechentest: bash install/rauchtest.sh"
  log "Start: bash web/starten.sh; bestehende Daten umziehen: siehe install/README.md."
else
  log "Fertig. Im Vordergrund: bash install/knoten_starten.sh $KC_ROLLE (mit KC_UMGEBUNG=$KC_UMGEBUNG)"
  if [ "$KC_ROLLE" = web ]; then
    log "Zum Koppeln dieselbe Schlüsseldatei vertraulich auf den Rechenknoten übertragen: $KC_KNOTENSCHLUESSEL"
  fi
fi
