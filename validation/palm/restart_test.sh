#!/usr/bin/env bash
# PALM-Restart prüfen, so kurz wie möglich: ein LES-Fall rechnet MINUTEN Minuten mit Restart-Ausgabe
# (palmrun -a "d3# restart svfout"), dann setzt ein Fortsetzungslauf aus den Restart-Daten weitere MINUTEN Minuten
# fort (-a "d3r restart svfin", Namelist <fall>_p3dr mit initializing_actions = 'read_restart_data').
# Gemessen werden Wandzeiten, Größe der Restart-Daten und die Ausgabedateien beider Teile (Zyklen .000/.001).
#
#   bash validation/palm/restart_test.sh [projekt]          # Vorgabe humf, 4 Prozesse, je 2 LES-Minuten
#   PALM_KONFIG=gfortran_default …   # PALM-Konfiguration (Vorgabe core/klimacheck_core/laufzeit.py: gfortran_parallel)
#   KERNE=8 MINUTEN=2 PUFFER=1 VORLAUF_H=1 bash validation/palm/restart_test.sh humf
#
# Oberflächenvorlauf nur VORLAUF_H Stunden (Vorgabe 1) und Ausgabe alle 60 s: Der Test prüft den Mechanismus,
# nicht die Physik. Grundlage im PALM-Quelltext: palm.f90 (Restart-Daten am Laufende bei write_binary),
# parin.f90 (kein erneuter Vorlauf bei read_restart_data), palmrun (write_binary bei Aktivierung "restart",
# svfout/svfin). Ergebnis: $KC_PALM_ARBEIT/RESTARTTEST/<fall>.txt. Rechnet neben anderen Läufen (nicht über die
# Warteschlange); KERNE klein halten, wenn gerade ein anderer Lauf rechnet.
set -euo pipefail
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"; [ -f "$U" ] && . "$U"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
P="${1:-humf}"; KERNE="${KERNE:-4}"; MINUTEN="${MINUTEN:-2}"; PUFFER="${PUFFER:-1}"; VORLAUF_H="${VORLAUF_H:-1}"
R="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}"; J="${KC_JOBS:-$R/JOBS}"
KONFIG="${PALM_KONFIG:-$(python3 "$REPO/core/klimacheck_core/laufzeit.py" palm-konfig)}"   # Vorgabe: laufzeit.PALM_KONFIG
PAKET="${PAKET:-${KC_DATEN:-$HOME/klimacheck_daten}/projekte/$P/paket}"
PY="${KC_VENV:-$REPO/.venv}/bin/python"; PM="${KC_PMETEO_VENV:-$HOME/dev/_palm_meteo/.venv}"
PALMRUN="${KC_PALMRUN:-$(command -v palmrun || echo "$HOME/dev/_palm_build/bin/palmrun")}"
[ -f "$PAKET/paket.json" ] || { echo "kein Paket $PAKET" >&2; exit 2; }
f="rt_${P}_$(date +%m%d%H%M)"
mkdir -p "$R/RESTARTTEST"; E="$R/RESTARTTEST/$f.txt"
pgrep -x palm >/dev/null && echo "Hinweis: es rechnet schon ein PALM-Lauf; der Test teilt sich die Kerne" | tee -a "$E"
echo "# Restart-Test $f: Paket $PAKET, $KERNE Prozesse, 2 × $MINUTEN LES-min, Vorlauf $VORLAUF_H h, $(date -u +%FT%TZ), Code $(git -C "$REPO" describe --always --dirty)" | tee -a "$E"
PARAM="$(mktemp)"; trap 'rm -f "$PARAM"' EXIT
printf '{"surface_spinup_h": %s, "output_interval_s": 60}\n' "$VORLAUF_H" > "$PARAM"
"$PY" "$REPO/validation/palm/les_tag/fall_bauen.py" --paket "$PAKET" --jobs "$J" --fall "$f" --puffer "$PUFFER" \
    --tag 2026-07-20 --von 12 --bis 13 --minuten "$MINUTEN" --ohne-winddamp --unvollstaendige-baeume-weglassen \
    --palm-parameter "$PARAM" ${WASSER:+--wasser-temperatur "$WASSER"} > "$J/$f.fallbau.log" 2>&1 \
    || { echo "Fallbau gescheitert: $J/$f.fallbau.log" | tee -a "$E"; exit 1; }
( . "$PM/bin/activate" && pmeteo -c "$J/$f/$f.yaml" > "$J/$f/pmeteo.log" 2>&1 ) || { echo "pmeteo gescheitert: $J/$f/pmeteo.log" | tee -a "$E"; exit 1; }

# Teil 1: Anfangslauf mit Restart-Ausgabe
a=$(date +%s)
( cd "$R" && "$PALMRUN" -r "$f" -c "$KONFIG" -a "d3# restart svfout" -X "$KERNE" -v -z < /dev/null > "$J/$f/palmrun_1.log" 2>&1 ) || true
w1=$(( $(date +%s) - a ))
grep -q "palmrun finished" "$J/$f/palmrun_1.log" || { echo "Teil 1 nicht fertig: $J/$f/palmrun_1.log" | tee -a "$E"; exit 1; }

# Namelist der Fortsetzung: aus Restart-Daten lesen, Ende um MINUTEN verschoben
"$PY" - "$J/$f/INPUT/${f}_p3d" "$J/$f/INPUT/${f}_p3dr" "$MINUTEN" <<'PYEND'
import re, sys
from pathlib import Path
quelle, ziel, minuten = Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3])
t = quelle.read_text(encoding="utf-8")
t, n1 = re.subn(r"initializing_actions\s*=\s*'[^']*'", "initializing_actions = 'read_restart_data'", t)
m = re.search(r"end_time\s*=\s*([0-9.]+)", t)
t, n2 = re.subn(r"end_time\s*=\s*[0-9.]+", f"end_time = {float(m.group(1)) + minuten * 60:.1f}", t, count=1)
if (n1, n2) != (1, 1):
    raise SystemExit(f"p3d nicht eindeutig: initializing_actions {n1}, end_time {n2}")
ziel.write_text(t, encoding="utf-8")
PYEND

# Teil 2: Fortsetzung aus den Restart-Daten
a=$(date +%s)
( cd "$R" && "$PALMRUN" -r "$f" -c "$KONFIG" -a "d3r restart svfin" -X "$KERNE" -v -z < /dev/null > "$J/$f/palmrun_2.log" 2>&1 ) || true
w2=$(( $(date +%s) - a ))
ok2=$(grep -c "palmrun finished" "$J/$f/palmrun_2.log" || true)

"$PY" - "$J/$f" "$f" "$w1" "$w2" "$ok2" <<'PYEND' | tee -a "$E"
import sys
from pathlib import Path
from netCDF4 import Dataset
job, fall, w1, w2, ok2 = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
groesse = lambda p: sum(x.stat().st_size for x in p.rglob("*") if x.is_file()) if p.exists() else 0
print(f"Teil 1 (Anfang): fertig, Wandzeit {w1 / 60:.1f} min")
print(f"Teil 2 (Fortsetzung): {'fertig' if ok2 else 'NICHT fertig (palmrun_2.log)'}, Wandzeit {w2 / 60:.1f} min")
print(f"Restart-Daten {job / 'RESTART'}: {groesse(job / 'RESTART') / 2**30:.2f} GiB; SVF {groesse(job / 'SVF') / 2**20:.0f} MiB")
for d in sorted((job / "OUTPUT").glob(f"{fall}_*.nc")):
    try:
        with Dataset(d) as nc:
            t = nc["time"][:] if "time" in nc.variables else []
            zeit = f"{len(t)} Zeiten {float(t[0]):.0f} … {float(t[-1]):.0f} s" if len(t) else "ohne Zeitachse"
    except Exception as e:                                   # noqa: BLE001
        zeit = f"nicht lesbar ({type(e).__name__})"
    print(f"  {d.name}: {d.stat().st_size / 2**20:.1f} MiB, {zeit}")
PYEND
echo "Ergebnis: $E"
