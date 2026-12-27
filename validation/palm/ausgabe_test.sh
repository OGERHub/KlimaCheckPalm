#!/usr/bin/env bash
# Welche PALM-Ausgaben nimmt PALM mit unserer LES-Konfiguration an, und wie groß werden sie? Kurzer LES-Fall
# (Vorgabe 2 LES-Minuten, Ausgabe alle 60 s) mit dem Ausgabekatalog core/klimacheck_core/palm_ausgabe.py
# (Stufe standard oder all). Weist PALM eine Größe ab, wird sie mit der PALM-Meldung notiert, entfernt und
# neu gestartet (ausgabe_test.py). Ergebnis: angenommene und abgelehnte Größen, Größe jeder Ausgabedatei und
# Speicher je Größe.
#
#   bash validation/palm/ausgabe_test.sh [projekt] [standard|all]      # Vorgabe humf standard, 4 Prozesse
#   SZENARIO=kliebig_sz1 KOMPRESSION=1 bash validation/palm/ausgabe_test.sh liebig standard
#   KERNE=4 MINUTEN=2 VORLAUF_H=1 bash validation/palm/ausgabe_test.sh humf all
#   PALM_KONFIG=... (Vorgabe: -c aus KC_PALMRUN_OPTIONEN, sonst laufzeit.PALM_KONFIG), NETCDF_FORMAT=0 oder 5/6
#   VON=1 BIS=2 bash validation/palm/ausgabe_test.sh steinmuehle standard   # LES-Fenster Ortszeit (Vorgabe 12–13);
#     nachts oder bei tiefer Sonne laufen Ausgabezweige mit Strahlung null, die mittags nicht erreicht werden
#
# Ergebnis: $KC_PALM_ARBEIT/AUSGABETEST/<fall>.txt. Rechnet neben anderen Läufen (nicht über die Warteschlange).
set -euo pipefail
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"; [ -f "$U" ] && . "$U"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
eval "$(python3 "$REPO/core/klimacheck_core/laufzeit.py" mpi-ohne-netz)"   # mpirun ohne Netz (laufzeit.MPI_OHNE_NETZ)
P="${1:-humf}"; AUSWAHL="${2:-standard}"; KERNE="${KERNE:-4}"; MINUTEN="${MINUTEN:-2}"; PUFFER="${PUFFER:-1}"
VORLAUF_H="${VORLAUF_H:-1}"; VON="${VON:-12}"; BIS="${BIS:-13}"
R="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}"; J="${KC_JOBS:-$R/JOBS}"
DATEN="${KC_DATEN:-$HOME/klimacheck_daten}"
PY="${KC_VENV:-$REPO/.venv}/bin/python"; PM="${KC_PMETEO_VENV:-$HOME/dev/_palm_meteo/.venv}"
PALMRUN="${KC_PALMRUN:-$(command -v palmrun || echo "$HOME/dev/_palm_build/bin/palmrun")}"
FALL_BAUEN="${FALL_BAUEN:-$REPO/validation/palm/les_tag/fall_bauen.py}"
AUSGABE_TEST_PY="${AUSGABE_TEST_PY:-$REPO/validation/palm/ausgabe_test.py}"

if [ -z "${PAKET:-}" ]; then
  PAKET="$DATEN/projekte/$P/paket"
  if [ ! -f "$PAKET/paket.json" ] && [ -f "$DATEN/projekte/$P/projekt.json" ]; then
    basis="$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1], encoding="utf-8")).get("standort") or "")' "$DATEN/projekte/$P/projekt.json")"
    [ -n "$basis" ] && PAKET="$DATEN/projekte/$basis/paket"
  fi
fi
[ -f "$PAKET/paket.json" ] || { echo "kein Paket $PAKET" >&2; exit 2; }

SZ_ARGS=(); SZ_TAG=""; SZ_NAME="ist"
if [ -n "${SZENARIO:-}" ] && [ "$SZENARIO" != "ist" ]; then
  if [ -f "$SZENARIO" ]; then
    SZ_PFAD="$SZENARIO"
  else
    SZ_PFAD="$DATEN/projekte/$P/varianten/${SZENARIO%.json}.json"
  fi
  [ -f "$SZ_PFAD" ] || { echo "kein Szenario $SZ_PFAD" >&2; exit 2; }
  SZ_NAME="$(basename "$SZ_PFAD" .json)"
  SZ_TAG="_$(printf '%s' "$SZ_NAME" | tr -cs 'A-Za-z0-9_' '_' | sed 's/^_//;s/_$//')"
  SZ_ARGS=(--szenario "$SZ_PFAD")
fi

if [ -z "${PALM_KONFIG:-}" ]; then
  PALM_KONFIG="$("$PY" - "${KC_PALMRUN_OPTIONEN:-}" "$REPO" <<'PY'
import shlex, sys
from pathlib import Path
opt, repo = sys.argv[1], Path(sys.argv[2])
teile = shlex.split(opt) if opt else []
if "-c" in teile and teile.index("-c") + 1 < len(teile):
    print(teile[teile.index("-c") + 1])
else:
    sys.path.insert(0, str(repo / "core"))
    from klimacheck_core import laufzeit
    print(laufzeit.PALM_KONFIG)
PY
)"
fi

stempel="$(date +%m%d%H%M)"
stamm="at_${P}${SZ_TAG}_${AUSWAHL}"
f="${stamm:0:$((79 - ${#stempel}))}_${stempel}"
mkdir -p "$R/AUSGABETEST"; E="$R/AUSGABETEST/$f.txt"
pgrep -x palm >/dev/null && echo "Hinweis: es rechnet schon ein PALM-Lauf; der Test teilt sich die Kerne" | tee -a "$E"
echo "# Ausgabetest $f: Auswahl $AUSWAHL, Szenario $SZ_NAME, PALM $PALM_KONFIG, netcdf_data_format ${NETCDF_FORMAT:-PALM-Vorgabe}, Paket $PAKET, $KERNE Prozesse, $MINUTEN LES-min ab $VON Uhr Ortszeit, Vorlauf $VORLAUF_H h, $(date -u +%FT%TZ), Code $(git -C "$REPO" describe --always --dirty)" | tee -a "$E"
KTMP=""; PARAM="$(mktemp)"; trap 'rm -f "$PARAM"; [ -n "$KTMP" ] && rm -rf "$KTMP"' EXIT
printf '{"surface_spinup_h": %s, "output_interval_s": 60}\n' "$VORLAUF_H" > "$PARAM"
"$PY" "$FALL_BAUEN" --paket "$PAKET" --jobs "$J" --fall "$f" --puffer "$PUFFER" \
    --tag 2026-07-20 --von "$VON" --bis "$BIS" --minuten "$MINUTEN" --ohne-winddamp --unvollstaendige-baeume-weglassen \
    --palm-parameter "$PARAM" "${SZ_ARGS[@]}" ${WASSER:+--wasser-temperatur "$WASSER"} > "$J/$f.fallbau.log" 2>&1 \
    || { echo "Fallbau gescheitert: $J/$f.fallbau.log" | tee -a "$E"; exit 1; }
( . "$PM/bin/activate" && pmeteo -c "$J/$f/$f.yaml" > "$J/$f/pmeteo.log" 2>&1 ) || { echo "pmeteo gescheitert: $J/$f/pmeteo.log" | tee -a "$E"; exit 1; }
"$PY" "$AUSGABE_TEST_PY" "$f" --job "$J/$f" --palm-arbeit "$R" --palmrun "$PALMRUN" \
    --kerne "$KERNE" --auswahl "$AUSWAHL" --intervall 60 --netcdf-format "${NETCDF_FORMAT:-0}" --konfig "$PALM_KONFIG" | tee -a "$E"
if [ "${KOMPRESSION:-0}" = "1" ]; then
  if command -v nccopy >/dev/null 2>&1; then
    KTMP="$(mktemp -d)"
    {
      echo ""
      echo "Kompressionsmessung (nccopy -k nc7 -d 4 -s, nc7 = NetCDF-4 Klassik-Modell):"
      roh_sum=0; komp_sum=0; fehl=0
      for nc in "$J/$f/OUTPUT/${f}"_*.nc; do
        [ -f "$nc" ] || continue
        ziel="$KTMP/$(basename "$nc")"
        if nccopy -k nc7 -d 4 -s "$nc" "$ziel" 2>&1; then
          b_roh="$(stat -c %s "$nc")"; b_komp="$(stat -c %s "$ziel")"
          roh_sum=$((roh_sum + b_roh)); komp_sum=$((komp_sum + b_komp))
          "$PY" -c 'import sys; n,r,k=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); print(f"  {n}: {r/2**20:.1f} MiB -> {k/2**20:.1f} MiB ({100*k/r:.1f} %)")' "$(basename "$nc")" "$b_roh" "$b_komp"
        else
          echo "  nicht wandelbar: $(basename "$nc") (Meldung von nccopy darüber)"
          fehl=$((fehl + 1))
        fi
      done
      [ "$fehl" -gt 0 ] && echo "  $fehl Datei(en) nicht ins Klassik-Modell wandelbar; der Zuschnitt (NETCDF4_CLASSIC) scheitert an denselben Dateien"
      if [ "$roh_sum" -gt 0 ]; then
        "$PY" -c 'import sys; r,k=int(sys.argv[1]),int(sys.argv[2]); print(f"  gesamt: {r/2**20:.1f} MiB -> {k/2**20:.1f} MiB ({100*k/r:.1f} %)")' "$roh_sum" "$komp_sum"
      fi
    } | tee -a "$E"
  else
    echo "Kompressionsmessung übersprungen: nccopy nicht installiert (apt: netcdf-bin)" | tee -a "$E"
  fi
fi
echo "Ergebnis: $E"
