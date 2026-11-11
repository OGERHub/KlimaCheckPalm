#!/bin/bash
# LES-Abbruch eingrenzen: kc_legacyho_ist_les_4 (Start 12 Uhr, bricht im ersten LES-Schritt ab)
# gegen kc_tag_v1 (Start 12 Uhr, läuft). Je Lauf wird genau ein Unterschied zurückgenommen,
# end_time 300 s. Etwa 4 min je Lauf. Ergebnis: ~/dev/_palm_runs/isolieren.txt
set -u
J=~/dev/_palm_runs/JOBS; Q=$J/kc_legacyho_ist_les_4/INPUT/kc_legacyho_ist_les_4; V=$J/kc_tag_v1/INPUT/kc_tag_v1
neu() {  # neu <fall>: Kopie der Abbruch-Eingaben
  rm -rf $J/$1; mkdir -p $J/$1/INPUT
  for s in p3d static dynamic; do cp ${Q}_$s $J/$1/INPUT/${1}_$s; done
  sed -i 's/end_time            = [0-9.]*/end_time            = 300.0/' $J/$1/INPUT/${1}_p3d
}
neu kc_iso_static;  cp ${V}_static $J/kc_iso_static/INPUT/kc_iso_static_static              # Legacy-Static
neu kc_iso_latlon;  sed -i 's/longitude            = [0-9.]*, latitude = [0-9.]*/longitude            = 6.96, latitude = 50.94/' $J/kc_iso_latlon/INPUT/kc_iso_latlon_p3d
neu kc_iso_transp;  sed -i '/plant_canopy_transpiration/d' $J/kc_iso_transp/INPUT/kc_iso_transp_p3d
neu kc_iso_ausgabe; sed -i "s/, 'w_xy_av', 'q_xy_av'//; /'bio_mrt\*_xy_av', 'bio_utci\*_xy_av',/d" $J/kc_iso_ausgabe/INPUT/kc_iso_ausgabe_p3d
neu kc_iso_p3d;     sed 's/end_time            = 3600.0/end_time            = 300.0/' ${V}_p3d > $J/kc_iso_p3d/INPUT/kc_iso_p3d_p3d   # p3d von v1
cd ~/dev/_palm_runs
for f in kc_iso_static kc_iso_latlon kc_iso_transp kc_iso_ausgabe kc_iso_p3d; do
  palmrun -r $f -c gfortran_default -a "d3#" -X 8 -v -z < /dev/null > $f.log 2>&1
  printf '%-16s %s  %s\n' $f "$(grep -m1 -o 'palmrun finished\|palmrun crashed' $f.log)" "$(grep -m1 -o '[a-z_]*\.f90:[0-9]*' $f.log)"
done | tee ~/dev/_palm_runs/isolieren.txt
