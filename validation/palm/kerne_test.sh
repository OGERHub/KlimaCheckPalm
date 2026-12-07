#!/usr/bin/env bash
# Wie viele PALM-Prozesse lohnen sich für ein Gebiet dieser Größe? Derselbe kurze LES-Fall nacheinander
# mit verschiedenen Prozesszahlen; gemessen werden Wandzeit, Vorlauf und LES je Minute (CPU-Protokoll
# MONITORING/<fall>_cpu, ausgewertet wie im Burntest: burntest.cpu_datei).
#
#   bash validation/palm/kerne_test.sh [projekt]                 # Vorgabe steinmuehle, 8 und 16 Prozesse
#   KERNE="8 16 24" MINUTEN=5 PUFFER=2 bash validation/palm/kerne_test.sh steinmuehle
#   PALM_KONFIG=gfortran_default …   # PALM-Konfiguration (Vorgabe core/klimacheck_core/laufzeit.py: gfortran_parallel)
#
# Vorher das Basismodell bauen (site/projekt.sh <projekt> basis); Wasser braucht wasser_t im Paket oder
# WASSER=<°C>. LES-Fenster 12–13 Uhr Ortszeit (kleiner Zeitschritt um Mittag), heißer Tag, Puffer-Faktor PUFFER (Vorgabe 2),
# davon MINUTEN Minuten gerechnet. Ergebnis: $KC_PALM_ARBEIT/KERNTEST/<projekt>_<zeit>.txt.
# Wartet nicht: bricht ab, wenn schon ein PALM-Lauf rechnet.
set -euo pipefail
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"; [ -f "$U" ] && . "$U"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
P="${1:-steinmuehle}"; KERNE="${KERNE:-8 16}"; MINUTEN="${MINUTEN:-5}"; PUFFER="${PUFFER:-2}"
R="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}"; J="${KC_JOBS:-$R/JOBS}"
KONFIG="${PALM_KONFIG:-$(python3 "$REPO/core/klimacheck_core/laufzeit.py" palm-konfig)}"   # Vorgabe: laufzeit.PALM_KONFIG
PAKET="${KC_DATEN:-$HOME/klimacheck_daten}/projekte/$P/paket"
PY="${KC_VENV:-$REPO/.venv}/bin/python"; PM="${KC_PMETEO_VENV:-$HOME/dev/_palm_meteo/.venv}"
[ -f "$PAKET/paket.json" ] || { echo "kein Paket $PAKET (site/projekt.sh $P basis)" >&2; exit 2; }
pgrep -x palm >/dev/null && { echo "es rechnet schon ein PALM-Lauf" >&2; exit 2; }
mkdir -p "$R/KERNTEST"; E="$R/KERNTEST/${P}_$(date +%Y%m%d-%H%M).txt"
echo "# Kerntest $P, Puffer $PUFFER, $MINUTEN LES-min ab 12 Uhr, $(date -u +%FT%TZ), Code $(git -C "$REPO" describe --always --dirty), $(lscpu | grep 'Model name' | sed 's/ \+/ /g')" | tee "$E"
for n in $KERNE; do
  f="kt_${P}_x${n}_$(date +%H%M)"
  echo "== $n Prozesse: $f" | tee -a "$E"
  "$PY" "$REPO/validation/palm/les_tag/fall_bauen.py" --paket "$PAKET" --jobs "$J" --fall "$f" --puffer "$PUFFER" \
      --tag 2026-07-20 --von 12 --bis 13 --minuten "$MINUTEN" --ohne-winddamp --unvollstaendige-baeume-weglassen \
      ${WASSER:+--wasser-temperatur "$WASSER"} > "$J/$f.fallbau.log" 2>&1 || { echo "Fallbau gescheitert: $J/$f.fallbau.log" | tee -a "$E"; continue; }
  ( . "$PM/bin/activate" && pmeteo -c "$J/$f/$f.yaml" > "$J/$f/pmeteo.log" 2>&1 ) || { echo "pmeteo gescheitert" | tee -a "$E"; continue; }
  a=$(date +%s)
  ( cd "$R" && palmrun -r "$f" -c "$KONFIG" -a "d3#" -X "$n" -v -z < /dev/null > "$J/$f/palmrun.log" 2>&1 ) || true
  w=$(( $(date +%s) - a ))
  "$PY" - "$REPO" "$J/$f" "$f" "$n" "$w" "$MINUTEN" <<'PYEND' | tee -a "$E"
import sys
from pathlib import Path
repo, job, fall = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
n, wand, minuten = int(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
sys.path.insert(0, str(repo / "validation" / "palm" / "burntest"))
import burntest                                           # cpu_datei: CPU-Protokoll wie im Burntest
cpu = sorted((job / "MONITORING").glob(f"{fall}_cpu*"))
d = burntest.cpu_datei(cpu[-1].read_text(errors="replace")) if cpu else {}
fertig = (job / "OUTPUT").exists() and any((job / "OUTPUT").glob(f"{fall}_xy*.nc"))
les = wand - d.get("cpu_vorlauf_s", 0.0) - d.get("cpu_init_s", 0.0)
print(f"  Prozesse {n}: {'fertig' if fertig else 'ABGEBROCHEN (palmrun.log)'}; Wandzeit {wand / 60:.1f} min, "
      f"Vorlauf {d.get('cpu_vorlauf_s', float('nan')) / 60:.1f} min, LES {les / 60:.1f} min = "
      f"{les / 60 / minuten:.2f} min je LES-min, Gitter {d.get('gitterpunkte')}, Schritte {d.get('zeitschritte')}")
PYEND
done
echo "Ergebnis: $E"
