#!/bin/bash
# Zweite KlimaCheck-Instanz auf demselben Rechner, z. B. Entwicklung neben dem Betrieb (Entscheidung J1, 07.12.2026):
# Umgebungsdatei aus der bestehenden ableiten, mit eigenem Jobordner, eigener Warteschlange, abgeleiteter
# PALM-Konfiguration, abgeschaltetem Hintergrund-Abarbeiter und korrektem KC_REPO.
# Standortpakete, Projekte ($KC_DATEN/projekte), Szenarien und Zugangsdaten bleiben gemeinsam; angepasst werden:
#   KC_REPO              dieses Repository
#   KC_JOBS              $KC_DATEN/<instanz>/jobs (damit der Betrieb weder neue Rezeptschlüssel noch zugeschnittene Ausgaben sieht)
#   KC_BATCHES           $KC_DATEN/<instanz>/batches (eigene Warteschlange daneben)
#   KC_ABARBEITER        0 (verhindert gleichzeitige PALM-Läufe auf E-Kernen und Konflikte mit pausierten Läufen des Betriebs)
#   KC_PALMRUN_OPTIONEN  -c <abgeleitete PALM-Konfiguration> (mit %base_data/%output_data_path auf KC_JOBS, falls
#                        $KC_PALM_ARBEIT/.palm.config.<PALM_KONFIG> vorliegt; sonst <PALM_KONFIG> aus laufzeit.py)
# Werte der Quelldatei werden nicht ausgegeben (sie enthält Zugangsschlüssel). Entfallene Variablen (KC_PUBLIC_MODE,
# KC_ZUGANG; install/konfiguration.py ENTFALLEN) werden nicht übernommen; die Ausgabe nennt Zeile und Name.
#
#   bash install/umgebung_ableiten.sh                       # ~/.config/klimacheck/umgebung.sh -> umgebung-0.2.sh
#   INSTANZ=0.2 QUELLE=… ZIEL=… bash install/umgebung_ableiten.sh
#   ERSETZEN=1 bash install/umgebung_ableiten.sh            # bestehende Zieldatei neu schreiben
#   STUFE=nativ bash install/umgebung_ableiten.sh           # Instanz mit der PALM-Fassung einer CPU-Stufe
#        (creu 25.12.2026): Basis <PALM_KONFIG>_<stufe> aus install/02b_palm_parallel.sh, Konfiguration
#        <PALM_KONFIG>_<stufe>_<instanz>; das Depository der Instanz verweist auf das der Stufe, die Metadaten
#        (MAKE_DEPOSITORY_<…>.stufe.json) gelten über den Verweis mit
# Start der Instanz:  KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh KC_PORT=<port> bash web/starten.sh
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

quelle, ziel, instanz, repo = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]).resolve()
sys.path[:0] = [str(repo / "core"), str(repo / "install")]
from klimacheck_core import laufzeit  # noqa: E402
import konfiguration as install_konfig  # noqa: E402

r = subprocess.run(
    ["bash", "-c",
     'set -a; . "$1" >/dev/null 2>&1; printf "%s\\0%s\\0%s" "${KC_DATEN:-}" "${KC_PALMRUN_OPTIONEN:-}" "${KC_PALM_ARBEIT:-}"',
     "_", str(quelle)],
    capture_output=True, text=True, check=True,
    # Nur die Quelldatei zählt: KC_* der aufrufenden Shell (z. B. KC_PALM_ARBEIT des Betriebs) nie erben
    env={k: v for k, v in os.environ.items() if not k.startswith("KC_")},
)
daten, optionen, palm_arbeit = r.stdout.split("\0")
if not daten or not Path(daten).is_absolute():
    sys.exit(f"{quelle}: KC_DATEN fehlt oder ist nicht absolut")
jobs = Path(daten) / instanz / "jobs"
batches = Path(daten) / instanz / "batches"
palm_tmp = Path(daten) / instanz / "palm_tmp"
if not re.fullmatch(r"[\w./-]+", str(jobs)) or not re.fullmatch(r"[\w./-]+", str(palm_tmp)):
    sys.exit(f"KC_JOBS/palm_tmp enthält für PALM unzulässige Zeichen: {jobs}")

stufe = os.environ.get("STUFE") or "konservativ"
if stufe not in ("konservativ", "v2", "v3", "v4", "nativ"):
    sys.exit(f"STUFE {stufe!r} unbekannt (konservativ, v2, v3, v4, nativ)")
basis_konf = laufzeit.PALM_KONFIG if stufe == "konservativ" else f"{laufzeit.PALM_KONFIG}_{stufe}"
if stufe != "konservativ" and palm_arbeit:
    dep = Path(palm_arbeit) / f"MAKE_DEPOSITORY_{basis_konf}"
    if dep.is_symlink() or not (dep / "palm").is_file() or not (Path(palm_arbeit) / f"{dep.name}.stufe.json").is_file():
        sys.exit(f"PALM-Stufe {stufe} ist nicht gebaut ({dep}); erst install/02b_palm_parallel.sh mit KC_PALM_STUFE")
ziel_konf = basis_konf
palm_cfg_geschrieben = None
if palm_arbeit:
    arbeit = Path(palm_arbeit)
    vorlage_cfg = arbeit / f".palm.config.{basis_konf}"
    if vorlage_cfg.is_file():
        suffix = re.sub(r"[^A-Za-z0-9_]", "_", instanz)
        ziel_konf = f"{basis_konf}_{suffix}"
        ziel_cfg = arbeit / f".palm.config.{ziel_konf}"
        alt_env = {k: os.environ.get(k) for k in ("KC_JOBS", "KC_PALM_ARBEIT")}
        try:
            os.environ["KC_JOBS"] = str(jobs)
            os.environ["KC_PALM_ARBEIT"] = str(arbeit)
            # Immer frisch aus vorlage_cfg ableiten (keine .vor-knoten-Kopie der abgeleiteten Datei):
            ziel_cfg.unlink(missing_ok=True)
            install_konfig.palm_konfiguration("palm-schreiben", ziel_cfg, vorlage=vorlage_cfg, fast_io=palm_tmp)
        finally:
            for k, v in alt_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        # Übersetztes PALM-Kompilat wiederverwenden, ohne erneut palmbuild auszuführen:
        make_basis = arbeit / f"MAKE_DEPOSITORY_{basis_konf}"
        make_ziel = arbeit / f"MAKE_DEPOSITORY_{ziel_konf}"
        if make_basis.is_dir():
            if make_ziel.is_symlink():
                make_ziel.unlink()
            if not make_ziel.exists():
                make_ziel.symlink_to(make_basis.name)
        palm_cfg_geschrieben = ziel_cfg

if optionen:
    teile = shlex.split(optionen)
    if "-c" not in teile or teile.index("-c") + 1 >= len(teile):
        sys.exit(f"{quelle}: KC_PALMRUN_OPTIONEN ohne -c")
    teile[teile.index("-c") + 1] = ziel_konf
    optionen = shlex.join(teile)
else:
    teile = shlex.split(laufzeit.palmrun_optionen())
    teile[teile.index("-c") + 1] = ziel_konf
    optionen = shlex.join(teile)

neu = {
    "KC_REPO": str(repo),
    "KC_JOBS": str(jobs),
    "KC_BATCHES": str(batches),
    "KC_ABARBEITER": "0",
    "KC_PALMRUN_OPTIONEN": optionen,
}
zeilen, gesehen, ausgelassen = [], set(), []
for n, z in enumerate(quelle.read_text(encoding="utf-8").splitlines(), 1):
    m = re.match(r"^\s*(?:export\s+)?(KC_\w+)=", z)
    if m and m[1] in install_konfig.ENTFALLEN:      # Schritt A: entfallen, nie übernehmen (ohne Wert melden)
        ausgelassen.append(f"{quelle}:{n} ({m[1]})")
        continue
    if m and m[1] in neu:
        if m[1] in gesehen:
            continue
        gesehen.add(m[1])
        z = f"export {m[1]}={shlex.quote(neu[m[1]])}"
    zeilen.append(z)
zeilen += [f"export {k}={shlex.quote(v)}" for k, v in neu.items() if k not in gesehen]
kopf = (f"# Abgeleitet von {quelle} durch install/umgebung_ableiten.sh am "
        f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}: Instanz {instanz} (J1: eigene KC_JOBS, KC_BATCHES, "
        "KC_PALMRUN_OPTIONEN, KC_REPO und KC_ABARBEITER=0); Änderungen an der Quelldatei hier nachziehen (ERSETZEN=1)")
ziel.parent.mkdir(parents=True, exist_ok=True)
tmp = ziel.with_name(ziel.name + ".tmp")
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write(kopf + "\n" + "\n".join(zeilen).rstrip() + "\n")
os.chmod(tmp, 0o600)
tmp.replace(ziel)
jobs.mkdir(parents=True, exist_ok=True)
batches.mkdir(parents=True, exist_ok=True)
print(f"geschrieben: {ziel} (Instanz {instanz})")
print(f"  KC_REPO             {neu['KC_REPO']}")
print(f"  KC_JOBS             {neu['KC_JOBS']}")
print(f"  KC_BATCHES          {neu['KC_BATCHES']}")
print(f"  Warteschlange       {batches.parent / 'warteschlange'}")
print(f"  KC_ABARBEITER       {neu['KC_ABARBEITER']}")
print(f"  KC_PALMRUN_OPTIONEN {neu['KC_PALMRUN_OPTIONEN']}")
if palm_cfg_geschrieben:
    print(f"  PALM-Konfiguration  {palm_cfg_geschrieben}")
for stelle in ausgelassen:
    print(f"  nicht übernommen (entfallen): {stelle}")
EOF
echo "Start: KC_UMGEBUNG=$ZIEL KC_PORT=<port> bash $REPO/web/starten.sh"
