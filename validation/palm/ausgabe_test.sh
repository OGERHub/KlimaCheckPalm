#!/usr/bin/env bash
# Welche PALM-Ausgaben nimmt PALM mit unserer LES-Konfiguration an, und wie groß werden sie? Kurzer LES-Fall
# (Vorgabe 2 LES-Minuten, Ausgabe alle 60 s) mit dem Ausgabekatalog core/klimacheck_core/palm_ausgabe.py
# (Stufe standard oder all). Weist PALM eine Größe ab, wird sie mit der PALM-Meldung notiert, entfernt und
# neu gestartet (ausgabe_test.py). Ergebnis: angenommene und abgelehnte Größen, Größe jeder Ausgabedatei und
# Speicher je Größe.
#
#   bash validation/palm/ausgabe_test.sh [projekt] [standard|all]      # Vorgabe humf standard, 4 Prozesse
#   KERNE=4 MINUTEN=2 VORLAUF_H=1 bash validation/palm/ausgabe_test.sh humf all
#   PALM_KONFIG=gfortran_parallel (Vorgabe; install/02b_palm_parallel.sh), NETCDF_FORMAT=0 (PALM-Vorgabe) oder 5/6
#   VON=1 BIS=2 bash validation/palm/ausgabe_test.sh steinmuehle standard   # LES-Fenster Ortszeit (Vorgabe 12–13);
#     nachts oder bei tiefer Sonne laufen Ausgabezweige mit Strahlung null, die mittags nicht erreicht werden
#
# Ergebnis: $KC_PALM_ARBEIT/AUSGABETEST/<fall>.txt. Rechnet neben anderen Läufen (nicht über die Warteschlange).
set -euo pipefail
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"; [ -f "$U" ] && . "$U"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
P="${1:-humf}"; AUSWAHL="${2:-standard}"; KERNE="${KERNE:-4}"; MINUTEN="${MINUTEN:-2}"; PUFFER="${PUFFER:-1}"
VORLAUF_H="${VORLAUF_H:-1}"; VON="${VON:-12}"; BIS="${BIS:-13}"
R="${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}"; J="${KC_JOBS:-$R/JOBS}"
PAKET="${PAKET:-${KC_DATEN:-$HOME/klimacheck_daten}/projekte/$P/paket}"
PY="${KC_VENV:-$REPO/.venv}/bin/python"; PM="${KC_PMETEO_VENV:-$HOME/dev/_palm_meteo/.venv}"
PALMRUN="${KC_PALMRUN:-$(command -v palmrun || echo "$HOME/dev/_palm_build/bin/palmrun")}"
[ -f "$PAKET/paket.json" ] || { echo "kein Paket $PAKET" >&2; exit 2; }
f="at_${P}_${AUSWAHL}_$(date +%m%d%H%M)"
mkdir -p "$R/AUSGABETEST"; E="$R/AUSGABETEST/$f.txt"
pgrep -x palm >/dev/null && echo "Hinweis: es rechnet schon ein PALM-Lauf; der Test teilt sich die Kerne" | tee -a "$E"
echo "# Ausgabetest $f: Auswahl $AUSWAHL, PALM ${PALM_KONFIG:-gfortran_parallel}, netcdf_data_format ${NETCDF_FORMAT:-PALM-Vorgabe}, Paket $PAKET, $KERNE Prozesse, $MINUTEN LES-min ab $VON Uhr Ortszeit, Vorlauf $VORLAUF_H h, $(date -u +%FT%TZ), Code $(git -C "$REPO" describe --always --dirty)" | tee -a "$E"
PARAM="$(mktemp)"; trap 'rm -f "$PARAM"' EXIT
printf '{"surface_spinup_h": %s, "output_interval_s": 60}\n' "$VORLAUF_H" > "$PARAM"
"$PY" "$REPO/validation/palm/les_tag/fall_bauen.py" --paket "$PAKET" --jobs "$J" --fall "$f" --puffer "$PUFFER" \
    --tag 2026-07-20 --von "$VON" --bis "$BIS" --minuten "$MINUTEN" --ohne-winddamp --unvollstaendige-baeume-weglassen \
    --palm-parameter "$PARAM" ${WASSER:+--wasser-temperatur "$WASSER"} > "$J/$f.fallbau.log" 2>&1 \
    || { echo "Fallbau gescheitert: $J/$f.fallbau.log" | tee -a "$E"; exit 1; }
( . "$PM/bin/activate" && pmeteo -c "$J/$f/$f.yaml" > "$J/$f/pmeteo.log" 2>&1 ) || { echo "pmeteo gescheitert: $J/$f/pmeteo.log" | tee -a "$E"; exit 1; }
"$PY" "$REPO/validation/palm/ausgabe_test.py" "$f" --job "$J/$f" --palm-arbeit "$R" --palmrun "$PALMRUN" \
    --kerne "$KERNE" --auswahl "$AUSWAHL" --intervall 60 --netcdf-format "${NETCDF_FORMAT:-0}" --konfig "${PALM_KONFIG:-gfortran_parallel}" | tee -a "$E"
echo "Ergebnis: $E"
