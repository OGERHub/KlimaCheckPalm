#!/usr/bin/env bash
# Drei Läufe gleichzeitig, je 8 Prozesse auf getrennten Kerngruppen:
# m_d1 auf den 8 P-Kernen, m_d2 und m_d3 auf je 8 E-Kernen.
set -u
M="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; R="$(dirname "$M")"; cd "$R"
export PATH="$HOME/dev/_palm_build/bin:$PATH"
python3 "$M/faelle.py" > /dev/null || exit 1
PLIST=$(lscpu -p=CPU,CORE | grep -v '^#' | awk -F, '{n[$2]++; if(!($2 in f)) f[$2]=$1} END{for(c in n) if(n[c]==2) print f[c]}' | sort -n | paste -sd,)
ELIST=$(lscpu -p=CPU,CORE | grep -v '^#' | awk -F, '{n[$2]++; f[$2]=$1} END{for(c in n) if(n[c]==1) print f[c]}' | sort -n | paste -sd,)
E1=$(echo "$ELIST" | tr , '\n' | head -8 | paste -sd,); E2=$(echo "$ELIST" | tr , '\n' | tail -8 | paste -sd,)
declare -A SET=([D1]="$PLIST" [D2]="$E1" [D3]="$E2")
for g in D1 D2 D3; do
  sed "s|^%execute_command .*|%execute_command         mpirun --cpu-set ${SET[$g]} --bind-to hwthread -n {{mpi_tasks}} ./palm|" \
    .palm.config.gfortran_default > .palm.config.gfortran_$g
  [ -d MAKE_DEPOSITORY_gfortran_$g ] || cp -r MAKE_DEPOSITORY_gfortran_default MAKE_DEPOSITORY_gfortran_$g
done
echo "Durchsatz: D1=$PLIST D2=$E1 D3=$E2" | tee -a "$M/ergebnisse/system.txt"
[ -f "$M/ergebnisse/laeufe.tsv" ] || echo -e "fall\tprozesse\tkerne\taktivierung\tstart\tende\twand_s\tstatus" > "$M/ergebnisse/laeufe.tsv"
t0=$(date +%s); s0=$(date -Is)
for i in 1 2 3; do
  id=m_d$i; cp "$M/static_1m" "JOBS/$id/INPUT/${id}_static"; rm -rf "JOBS/$id/MONITORING" "JOBS/$id/OUTPUT"
  ( a=$(date +%s); palmrun -c "gfortran_D$i" -r "$id" -a "d3#" -X 8 -B -v -z < /dev/null > "$M/ergebnisse/${id}.log" 2>&1
    b=$(date +%s)
    if grep -q "palmrun finished" "$M/ergebnisse/${id}.log" && ! grep -q "palmrun crashed" "$M/ergebnisse/${id}.log"; then st=ok; else st=fehler; fi
    echo -e "$id\t8\tD$i\td3# (gleichzeitig)\t$s0\t$(date -Is)\t$((b-a))\t$st" >> "$M/ergebnisse/laeufe.tsv" ) &
  sleep 2
done
( sleep 90; { echo "== Durchsatz Kernbelegung nach 90 s"; ps -eLo pid,psr,pcpu,comm | awk '$4=="palm"'; } >> "$M/ergebnisse/kerne.txt" ) &
wait
echo "Durchsatz: alle drei fertig nach $(( $(date +%s) - t0 )) s" | tee -a "$M/ergebnisse/system.txt"
