#!/bin/bash
# Zweite KlimaCheck-Instanz auf demselben Rechner, z. B. 0.2 neben dem Betrieb 0.1 (Entscheidung 07.12.2026):
# Umgebungsdatei aus der bestehenden ableiten, mit eigener Warteschlange und eigener PALM-Konfiguration.
# Projekte, Pakete, Szenarien, Jobs und Zugangsdaten bleiben gemeinsam; nur zwei Einträge ändern sich:
#   KC_BATCHES           $KC_DATEN/<instanz>/batches; die Warteschlange liegt daneben (warteschlange.py: ordner()),
#                        damit hat die Instanz einen eigenen Abarbeiter (.abarbeiter.lock je Warteschlange)
#   KC_PALMRUN_OPTIONEN  wie in der Quelle, nur -c <PALM-Konfiguration dieses Repositorys>
#                        (core/klimacheck_core/laufzeit.py PALM_KONFIG); fehlt der Eintrag, die Vorgabe von dort
# Werte der Quelldatei werden nicht ausgegeben (sie enthält Zugangsschlüssel).
#
#   bash install/umgebung_ableiten.sh                       # ~/.config/klimacheck/umgebung.sh -> umgebung-0.2.sh
#   INSTANZ=0.2 QUELLE=… ZIEL=… bash install/umgebung_ableiten.sh
#   ERSETZEN=1 bash install/umgebung_ableiten.sh            # bestehende Zieldatei neu schreiben
# Start der Instanz:  KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh KC_PORT=8011 bash web/starten.sh
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
INSTANZ="${INSTANZ:-0.2}"
QUELLE="${QUELLE:-$HOME/.config/klimacheck/umgebung.sh}"
ZIEL="${ZIEL:-$HOME/.config/klimacheck/umgebung-$INSTANZ.sh}"
[[ "$INSTANZ" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "INSTANZ nur aus Buchstaben, Ziffern, Punkt, Strich" >&2; exit 2; }
[ -f "$QUELLE" ] && [ ! -L "$QUELLE" ] || { echo "Quelldatei fehlt oder ist keine reguläre Datei: $QUELLE" >&2; exit 2; }
[ "$(realpath "$QUELLE")" != "$(realpath -m "$ZIEL")" ] || { echo "Ziel und Quelle sind dieselbe Datei" >&2; exit 2; }
if [ -e "$ZIEL" ] && [ "${ERSETZEN:-0}" != 1 ]; then
  echo "Ziel besteht schon: $ZIEL (ERSETZEN=1 zum Neuschreiben)" >&2; exit 2
fi
python3 - "$QUELLE" "$ZIEL" "$INSTANZ" "$REPO" <<'EOF'
import os
import re
import shlex
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

quelle, ziel, instanz, repo = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
sys.path.insert(0, str(Path(repo) / "core"))
from klimacheck_core import laufzeit  # noqa: E402

r = subprocess.run(["bash", "-c", 'set -a; . "$1" >/dev/null 2>&1; printf "%s\\0%s" "${KC_DATEN:-}" "${KC_PALMRUN_OPTIONEN:-}"',
                    "_", str(quelle)], capture_output=True, text=True, check=True)
daten, optionen = r.stdout.split("\0")
if not daten or not Path(daten).is_absolute():
    sys.exit(f"{quelle}: KC_DATEN fehlt oder ist nicht absolut")
if optionen:
    teile = shlex.split(optionen)
    if "-c" not in teile or teile.index("-c") + 1 >= len(teile):
        sys.exit(f"{quelle}: KC_PALMRUN_OPTIONEN ohne -c")
    teile[teile.index("-c") + 1] = laufzeit.PALM_KONFIG
    optionen = shlex.join(teile)
else:
    optionen = laufzeit.palmrun_optionen()
neu = {"KC_BATCHES": str(Path(daten) / instanz / "batches"), "KC_PALMRUN_OPTIONEN": optionen}
zeilen, gesehen = [], set()
for z in quelle.read_text(encoding="utf-8").splitlines():
    m = re.match(r"^\s*(?:export\s+)?(KC_\w+)=", z)
    if m and m[1] in neu:
        if m[1] in gesehen:
            continue
        gesehen.add(m[1])
        z = f"export {m[1]}={shlex.quote(neu[m[1]])}"
    zeilen.append(z)
zeilen += [f"export {k}={shlex.quote(v)}" for k, v in neu.items() if k not in gesehen]
kopf = (f"# Abgeleitet von {quelle} durch install/umgebung_ableiten.sh am "
        f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}: Instanz {instanz}, eigene KC_BATCHES und "
        "KC_PALMRUN_OPTIONEN; Änderungen an der Quelldatei hier nachziehen (ERSETZEN=1)")
ziel.parent.mkdir(parents=True, exist_ok=True)
tmp = ziel.with_name(ziel.name + ".tmp")
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write(kopf + "\n" + "\n".join(zeilen).rstrip() + "\n")
os.chmod(tmp, 0o600)
tmp.replace(ziel)
Path(neu["KC_BATCHES"]).mkdir(parents=True, exist_ok=True)
print(f"geschrieben: {ziel} (Instanz {instanz})")
print(f"  KC_BATCHES          {neu['KC_BATCHES']}")
print(f"  Warteschlange       {Path(neu['KC_BATCHES']).parent / 'warteschlange'}")
print(f"  KC_PALMRUN_OPTIONEN {neu['KC_PALMRUN_OPTIONEN']}")
EOF
echo "Start: KC_UMGEBUNG=$ZIEL KC_PORT=8011 bash $REPO/web/starten.sh"
