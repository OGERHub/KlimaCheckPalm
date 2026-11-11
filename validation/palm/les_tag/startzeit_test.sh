#!/bin/bash
# Absturzdiagnose: kurze LES-Läufe (35 min) auf dem Legacy-Hof mit Beginn 9, 10, 11 Uhr nacheinander,
# dazu 9 Uhr mit winddamp (kc_tag_p1 lief ab 8 Uhr mit winddamp durch, alle Abbrüche waren ohne).
# Je Lauf etwa 20 min Rechenzeit. Ergebnis: welche Startzeit stürzt ab (SIGFPE), und wo.
set -u
cd ~/dev/_palm_meteo && . .venv/bin/activate
for h in 9 10 11 9wd; do
  f=kc_start${h}; s=${h%wd}; wd=--ohne-winddamp; [ "$h" = 9wd ] && wd=
  python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
    --quelle ~/dev/_palm_runs/JOBS/kc_les_0721/INPUT/kc_les_0721_static \
    --jobs ~/dev/_palm_runs/JOBS --fall $f --stufe 1 --von $s --bis $((s+1)) $wd || exit 1
  sed -i 's/end_time            = 3600.0/end_time            = 2100.0/' ~/dev/_palm_runs/JOBS/$f/INPUT/${f}_p3d
  pmeteo -c ~/dev/_palm_runs/JOBS/$f/$f.yaml > ~/dev/_palm_runs/$f.pmeteo.log 2>&1
done
deactivate
cd ~/dev/_palm_runs
for h in 9 10 11 9wd; do
  f=kc_start${h}
  palmrun -c gfortran_default -r $f -a "d3#" -X 8 -v -z < /dev/null > $f.log 2>&1
  printf '%s: ' $f; grep -m1 -o "palmrun finished\|palmrun crashed" $f.log; grep -m2 "\.f90:[0-9]*" $f.log | sed 's#.*/##'
  ~/dev/_palm_meteo/.venv/bin/python ~/dev/klimacheck/validation/palm/les_tag/treiber_pruefen.py JOBS/$f/INPUT/${f}_dynamic | grep -v "nicht endlich        0" | head -20
done | tee ~/dev/_palm_runs/startzeit_test.txt
