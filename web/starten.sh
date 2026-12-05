#!/bin/bash
# KlimaCheck Web lokal starten (Pfade siehe web/README.md).
# Nutzt immer die Repo-venv (scripts/venv_anlegen.sh) bzw. KC_VENV, nicht eine gerade aktive
# andere venv (z. B. die von PALM-meteo).
cd "$(dirname "$0")"
# Impressum/Copyright für die Fußzeile: web/starten.sh --name "…" --web "…" --kontakt "…"
# schreibt bzw. ergänzt die JSON-Datei (KC_IMPRESSUM, Vorgabe ~/.config/klimacheck/impressum.json);
# --impressum DATEI nimmt eine andere Datei. Ohne Angaben bleibt die Datei, wie sie ist.
IMP_NAME= IMP_WEB= IMP_KONTAKT= IMP_SETZEN=
while [ $# -gt 0 ]; do
  case "$1" in
    --name) IMP_NAME=$2; IMP_SETZEN=1; shift 2;;
    --web) IMP_WEB=$2; IMP_SETZEN=1; shift 2;;
    --kontakt) IMP_KONTAKT=$2; IMP_SETZEN=1; shift 2;;
    --impressum) export KC_IMPRESSUM=$2; shift 2;;
    *) echo "unbekannte Option: $1 (erlaubt: --name, --web, --kontakt, --impressum)" >&2; exit 2;;
  esac
done
export KC_IMPRESSUM=${KC_IMPRESSUM:-$HOME/.config/klimacheck/impressum.json}
REPO="$(cd .. && pwd)"
# Pfade und PATH (palmrun) aus der Umgebungsdatei von install/04_klimacheck.sh, falls vorhanden
U="${KC_UMGEBUNG:-$HOME/.config/klimacheck/umgebung.sh}"
[ -f "$U" ] && . "$U"
export KC_ROLLE=${KC_ROLLE:-gesamt}
if [ "$KC_ROLLE" != web ]; then
  command -v palmrun > /dev/null || echo "Hinweis: palmrun nicht im PATH; Simulationen starten so nicht (install/README.md)" >&2
fi
export PYTHONPATH="$REPO/core:$REPO/web${PYTHONPATH:+:$PYTHONPATH}"
V="${KC_VENV:-$REPO/.venv}"
PY="$V/bin/python"
[ -x "$PY" ] || { echo "venv fehlt: bash $REPO/scripts/venv_anlegen.sh" >&2; exit 2; }
"$PY" -c 'import fastapi, uvicorn, netCDF4, rasterio, geopandas, pyproj, scipy, pydantic, pythermalcomfort' || {
  echo "In $V fehlen Pakete: bash $REPO/scripts/venv_anlegen.sh" >&2; exit 2; }
export KC_DATEN=${KC_DATEN:-$HOME/klimacheck_daten}          # Vorgabe wie core/klimacheck_core/ablage.py
export KC_PAKETE=${KC_PAKETE:-$KC_DATEN/pakete}
export KC_SZENARIEN=${KC_SZENARIEN:-$KC_DATEN/szenarien}
export KC_PALM_ARBEIT=${KC_PALM_ARBEIT:-$HOME/dev/_palm_runs}
export KC_JOBS=${KC_JOBS:-$KC_PALM_ARBEIT/JOBS}               # wie core/klimacheck_core/ablage.py: jobs()
export KC_PYTHON="$PY"
export KC_BATCHES=${KC_BATCHES:-$KC_DATEN/batches}
export KC_PROTOKOLL=${KC_PROTOKOLL:-$KC_DATEN/protokoll/web.jsonl}
if [ -n "$IMP_SETZEN" ]; then
  IMP_NAME="$IMP_NAME" IMP_WEB="$IMP_WEB" IMP_KONTAKT="$IMP_KONTAKT" "$PY" - <<'PYEOF' || exit 2
import json, os
from pathlib import Path
p = Path(os.environ["KC_IMPRESSUM"]).expanduser()
d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
for k in ("name", "web", "kontakt"):
    v = os.environ.get("IMP_" + k.upper())
    if v:
        d[k] = v
p.parent.mkdir(parents=True, exist_ok=True)
p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("Impressum:", p, d)
PYEOF
fi
# Client-Server im lokalen Netz: KC_HOST=0.0.0.0 (oder die LAN-Adresse) macht den Server für Browser auf
# anderen Rechnern erreichbar; die brauchen dann den Zugangsschlüssel KC_ZUGANG (klimacheck_web/zugang.py).
# Vorgabe 127.0.0.1: nur dieser Rechner.
HOST=${KC_HOST:-127.0.0.1}
PORT=${KC_PORT:-8008}
export KC_PUBLIC_MODE=${KC_PUBLIC_MODE:-0}
case "$KC_PUBLIC_MODE" in
  0) ;;
  1) [ "$HOST" = 127.0.0.1 ] || { echo "KC_PUBLIC_MODE=1 benötigt KC_HOST=127.0.0.1 (HTTPS-Zugang über den vorhandenen Tunnel)." >&2; exit 2; };;
  *) echo "KC_PUBLIC_MODE muss 0 oder 1 sein." >&2; exit 2;;
esac
# Sitzungen: eigener Schlüssel statt Adminpasswort (scripts/geheimnisse.py, docs/web/de/netzbetrieb.md)
if [ -n "${KC_SITZUNG_SCHLUESSEL:-}" ]; then
  [ ${#KC_SITZUNG_SCHLUESSEL} -ge 32 ] || { echo "KC_SITZUNG_SCHLUESSEL zu kurz: python3 scripts/geheimnisse.py sitzungsschluessel --schreiben" >&2; exit 2; }
  export KC_SITZUNG_SCHLUESSEL
elif [ -n "${KC_ADMIN_PASSWORT_HASH:-}" ]; then
  echo "KC_ADMIN_PASSWORT_HASH ohne KC_SITZUNG_SCHLUESSEL: python3 scripts/geheimnisse.py sitzungsschluessel --schreiben" >&2; exit 2
elif [ "$KC_PUBLIC_MODE" = 1 ]; then
  echo "Hinweis: Sitzungen werden noch mit dem Adminpasswort signiert; besser: python3 scripts/geheimnisse.py adminpasswort --schreiben" >&2
fi
case "$HOST" in
  127.0.0.1|localhost|::1) echo "KlimaCheck: http://127.0.0.1:$PORT (nur dieser Rechner)" >&2;;
  *) [ -n "${KC_ZUGANG:-}" ] || { echo "KC_HOST=$HOST ohne Zugangsschlüssel: KC_ZUGANG in $U setzen (bash install/04_klimacheck.sh erzeugt einen)" >&2; exit 2; }
     export KC_ZUGANG
     echo "KlimaCheck: http://$(hostname):$PORT (im lokalen Netz; Schlüssel: KC_ZUGANG in $U; Firewall-Port $PORT/tcp)" >&2;;
esac
# Bei einem harten Absturz (z. B. in einer C-Bibliothek) den Python-Stack ausgeben statt still zu enden
export PYTHONFAULTHANDLER=1
# Abarbeiter der Warteschlange im Serverprozess (docs/laufverwaltung.md); KC_ABARBEITER=0 schaltet ihn ab
export KC_ABARBEITER=${KC_ABARBEITER:-1}
exec "$PY" -m uvicorn klimacheck_web.server:app --app-dir . --host "$HOST" --port "$PORT"
