#!/bin/bash
# Vergleichslauf Puffer Stufe 1 gegen Stufe 2, LES 12-13 Uhr Ortszeit, nacheinander auf 8 Kernen.
set -e
cd ~/dev/_palm_meteo && . .venv/bin/activate
for s in 1 2; do
  f=kc_tag_v$s
  python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
    --quelle ~/dev/_palm_runs/JOBS/kc_les_0721/INPUT/kc_les_0721_static \
    --jobs ~/dev/_palm_runs/JOBS --fall $f --stufe $s --von 12 --bis 13
  pmeteo -c ~/dev/_palm_runs/JOBS/$f/$f.yaml > ~/dev/_palm_runs/$f.pmeteo.log 2>&1
done
deactivate
cd ~/dev/_palm_runs
for s in 1 2; do
  f=kc_tag_v$s
  palmrun -c gfortran_default -r $f -a "d3#" -X 8 -v -z < /dev/null > $f.log 2>&1
done
touch ~/dev/_palm_runs/VERGLEICH_FERTIG
