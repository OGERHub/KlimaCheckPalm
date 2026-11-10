#!/usr/bin/env bash
# PALM-Messreihe für KlimaCheck: alle Fälle aus faelle.tsv nacheinander rechnen.
# Aufruf: bash ~/dev/_palm_runs/messreihe/messreihe.sh   (aus beliebigem Ordner)
set -u
M="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
R="$(dirname "$M")"
GEN="$HOME/dev/klimacheck/validation/palm/schulhof_synthetisch.py"
GEO="$HOME/dev/klimacheck/legacy/klimacheck-v0.8/app/geometry.json"
export PATH="$HOME/dev/_palm_build/bin:$PATH"
cd "$R"
python3 "$M/faelle.py" > "$M/faelle.tsv" || exit 1
mkdir -p "$M/ergebnisse"
{ date -Is; uname -a; lscpu; free -g; nproc; } >> "$M/ergebnisse/system.txt" 2>&1
# Treiber einmal je Gitterweite erzeugen
python3 "$GEN" "$M/static_1m" --legacy "$GEO" --dx 1.0 || exit 1
python3 "$GEN" "$M/static_2m" --legacy "$GEO" --dx 2.0 || exit 1
[ -f "$M/static_g" ] || python3 "$GEN" "$M/static_g" --legacy "$GEO" --lx 300 --ly 200 --dx 1.0 || exit 1
# Kerngruppen aus der Topologie: Kerne mit zwei Threads = P (erster Thread), mit einem = E
PLIST=$(lscpu -p=CPU,CORE | grep -v '^#' | awk -F, '{n[$2]++; if(!($2 in f)) f[$2]=$1} END{for(c in n) if(n[c]==2) print f[c]}' | sort -n | paste -sd,)
ELIST=$(lscpu -p=CPU,CORE | grep -v '^#' | awk -F, '{n[$2]++; f[$2]=$1} END{for(c in n) if(n[c]==1) print f[c]}' | sort -n | paste -sd,)
echo "P-Kerne (je erster Thread): $PLIST" | tee -a "$M/ergebnisse/system.txt"
echo "E-Kerne: $ELIST" | tee -a "$M/ergebnisse/system.txt"
# Konfigurationen mit fester Kernbindung durch mpirun (taskset wird von mpirun übergangen)
for g in P E; do
  liste=$([ $g = P ] && echo "$PLIST" || echo "$ELIST")
  sed "s|^%execute_command .*|%execute_command         mpirun --cpu-set $liste --bind-to hwthread -n {{mpi_tasks}} ./palm|" \
    .palm.config.gfortran_default > .palm.config.gfortran_$g
  [ -d MAKE_DEPOSITORY_gfortran_$g ] || cp -r MAKE_DEPOSITORY_gfortran_default MAKE_DEPOSITORY_gfortran_$g
done
[ -f "$M/ergebnisse/laeufe.tsv" ] || echo -e "fall\tprozesse\tkerne\taktivierung\tstart\tende\twand_s\tstatus" > "$M/ergebnisse/laeufe.tsv"
while IFS=$'\t' read -r -u 3 id X akt treiber svfvon kerne; do
  [ "$svfvon" = "-" ] && svfvon=""; [ "$kerne" = "-" ] && kerne=""
  [ -n "${NUR:-}" ] && [[ " $NUR " != *" $id "* ]] && continue
  cp "$M/static_$treiber" "JOBS/$id/INPUT/${id}_static"
  if [ -n "$svfvon" ]; then
    mkdir -p "JOBS/$id/SVF"
    src=$(ls "JOBS/$svfvon/SVF/${svfvon}_svf"* 2>/dev/null | head -1)
    if [ -z "$src" ]; then echo "$id: keine SVF-Datei von $svfvon"; continue; fi
    for f in JOBS/$svfvon/SVF/${svfvon}_svf*; do cp -r "$f" "JOBS/$id/SVF/${f##*/${svfvon}}"; done
    for f in JOBS/$id/SVF/_svf*; do mv "$f" "JOBS/$id/SVF/${id}${f##*/}"; done
  fi
  rm -rf "JOBS/$id/MONITORING" "JOBS/$id/OUTPUT"
  { echo "== $id vor Start"; date -Is; uptime; ps -eo pid,ni,pcpu,comm --sort=-pcpu | head -6; } >> "$M/ergebnisse/last.txt"
  t0=$(date +%s); s0=$(date -Is)
  echo "=== $(date +%H:%M:%S) $id mit $X Prozessen ($akt)"
  cfg=gfortran_default; [ -n "$kerne" ] && cfg=gfortran_$kerne
  ( sleep 60; { echo "== $id Kernbelegung nach 60 s (PSR = logische CPU)"; ps -eLo pid,psr,pcpu,comm | awk '$4=="palm"'; } >> "$M/ergebnisse/kerne.txt" ) &
  palmrun -c "$cfg" -r "$id" -a "$akt" -X "$X" -B -v -z < /dev/null > "$M/ergebnisse/${id}.log" 2>&1
  rc=$?; t1=$(date +%s)
  { echo "== $id nach Ende"; uptime; } >> "$M/ergebnisse/last.txt"
  if grep -q "palmrun finished" "$M/ergebnisse/${id}.log" && ! grep -q "palmrun crashed" "$M/ergebnisse/${id}.log"; then st=ok; else st=fehler; fi
  echo -e "$id\t$X\t${kerne:-alle}\t$akt\t$s0\t$(date -Is)\t$((t1-t0))\t$st" >> "$M/ergebnisse/laeufe.tsv"
  echo "    $st nach $((t1-t0)) s"
done 3< "$M/faelle.tsv"
echo "Fertig. Auswertung: python3 $M/auswerten.py"
