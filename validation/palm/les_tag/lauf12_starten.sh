#!/bin/bash
# Lauf 1: kc_ofl_v1 (Oberflaechenmodus-Referenz zu kc_tag_v1, Fall liegt fertig in JOBS)
# Lauf 2: kc_tag_v1_ow (wie kc_tag_v1, ohne winddamp)
set -e
cd ~/dev/_palm_meteo && . .venv/bin/activate
python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
  --quelle ~/dev/_palm_runs/JOBS/kc_les_0721/INPUT/kc_les_0721_static \
  --jobs ~/dev/_palm_runs/JOBS --fall kc_tag_v1_ow --stufe 1 --von 12 --bis 13 --ohne-winddamp
pmeteo -c ~/dev/_palm_runs/JOBS/kc_tag_v1_ow/kc_tag_v1_ow.yaml > ~/dev/_palm_runs/kc_tag_v1_ow.pmeteo.log 2>&1
deactivate
cd ~/dev/_palm_runs
palmrun -c gfortran_default -r kc_ofl_v1 -a "d3#" -X 8 -v -z < /dev/null > kc_ofl_v1.log 2>&1
palmrun -c gfortran_default -r kc_tag_v1_ow -a "d3#" -X 8 -v -z < /dev/null > kc_tag_v1_ow.log 2>&1
touch ~/dev/_palm_runs/LAUF12_FERTIG
