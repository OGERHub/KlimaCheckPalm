#!/usr/bin/env bash
# Nachtlauf: wartet auf die laufende Messreihe, rechnet die restlichen Fälle, wertet aus.
set -u
M="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "$(date -Is) Nachtlauf gestartet; warte auf laufende Messreihe ..."
while pgrep -f "messreihe/messreihe.sh" > /dev/null; do sleep 30; done
echo "$(date -Is) Messreihe beendet."
NUR="m_p8 m_e8 m_e16 m_x20 m_x8_w1 m_x8_w2 m_g8 m_g16 m_g24" bash "$M/messreihe.sh"
echo "$(date -Is) Durchsatztest"
bash "$M/durchsatz.sh"
echo "$(date -Is) Auswertung"
python3 "$M/auswerten.py" > "$M/ergebnisse/auswertung_konsole.txt" 2>&1
echo "$(date -Is) Nachtlauf fertig." | tee "$M/ergebnisse/NACHTLAUF_FERTIG"
