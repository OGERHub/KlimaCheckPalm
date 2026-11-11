#!/bin/bash
# Diagnose LES-Abbruch (SIGFPE in calc_ol im ersten Schritt): derselbe Fall mit einem PALM ohne
# Gleitkomma-Fallen (-ffpe-trap) und ohne -Werror, Konfiguration ~/dev/_palm_runs/.palm.config.gfortran_prod.
# Fall kc_fpetest = Kopie von kc_legacyho_ist_les_3 (10 Uhr Start), end_time 1800 s.
# Ergebnis: läuft er durch, und sind die Ausgaben endlich (nan_pruefen.py)?
set -u
cd ~/dev/_palm_runs
palmbuild -c gfortran_prod -v > fpe_build.log 2>&1 || { echo "palmbuild fehlgeschlagen, siehe fpe_build.log"; exit 1; }
palmrun -r kc_fpetest -c gfortran_prod -a "d3#" -X 8 -v -z < /dev/null > kc_fpetest.log 2>&1
grep -m1 -o "palmrun finished\|palmrun crashed" kc_fpetest.log
for f in JOBS/kc_fpetest/OUTPUT/kc_fpetest_xy*.nc JOBS/kc_fpetest/OUTPUT/kc_fpetest_av_xy*.nc; do
  [ -f "$f" ] && ~/dev/_palm_meteo/.venv/bin/python ~/dev/klimacheck/validation/palm/les_tag/nan_pruefen.py "$f"
done 2>&1 | tee fpe_test.txt
