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
# Für den Löschlauf: Sicherungen der Umgebungsdatei liegen in sicherungen/ daneben (klimacheck_web/sicherungen.py)
export KC_UMGEBUNG="$U"
# Schritt A der Nutzerverwaltung (DECISIONS 13.12.2026): Jede Anfrage braucht einen Zugang; der Modus ohne Anmeldung
# und der LAN-Schlüssel entfallen. Ihre Variablen (ENTFALLEN in install/konfiguration.py) werden nicht geduldet:
# Abbruch mit Datei und Zeile, ohne den Wert zu nennen.
for v in KC_PUBLIC_MODE KC_ZUGANG; do
  n=""
  [ -f "$U" ] && n=$(grep -nE "^[[:space:]]*(export[[:space:]]+)?$v=" "$U" | cut -d: -f1 | paste -sd, -)
  if [ -n "$n" ]; then
    echo "Start abgebrochen: $U:$n setzt $v; die Variable entfällt (Anmeldung ist immer nötig). Zeile entfernen: python3 $REPO/scripts/umgebung_bereinigen.py $U --anwenden" >&2
    echo "Start aborted: $U:$n sets $v, which is no longer supported (sign-in is always required). Remove the line: python3 $REPO/scripts/umgebung_bereinigen.py $U --anwenden" >&2
    exit 2
  fi
  if [ -v "$v" ]; then
    echo "Start abgebrochen: $v ist in der Prozessumgebung gesetzt, nicht als Zeile in $U; die Variable entfällt. In der aufrufenden Shell: unset $v" >&2
    echo "Start aborted: $v is set in the process environment, not as a line in $U, and is no longer supported. In the calling shell: unset $v" >&2
    exit 2
  fi
done
# Nur dieser Rechner; andere Rechner erreichen den Server über einen HTTPS-Tunnel oder Proxy.
HOST=${KC_HOST:-127.0.0.1}
PORT=${KC_PORT:-8008}
if [ "$HOST" != 127.0.0.1 ]; then
  echo "Start abgebrochen: KC_HOST=$HOST ist nicht zulässig. Der Server lauscht nur auf 127.0.0.1; andere Rechner über HTTPS-Tunnel oder Proxy." >&2
  echo "Start aborted: KC_HOST=$HOST is not allowed. The server only listens on 127.0.0.1; other computers connect through an HTTPS tunnel or proxy." >&2
  exit 2
fi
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
# Schritt C der Nutzerverwaltung (DECISIONS 13.12.2026): Die Zugangsdatei (KC_BENUTZER) muss im Zugangsmodell 2
# vorliegen. Fehlt sie, ist sie im alten Modell 1 oder ungültig, bricht der Start mit Datei und Hinweis ab (DE/EN);
# kein stiller Rückfall. Der Installer legt sie bei der Ersteinrichtung leer an.
"$PY" -B -c 'import sys; from klimacheck_web import benutzer; sys.exit(benutzer.startpruefung())' || exit 2
# Schritt B (DECISIONS 13.12.2026): Die Unterrichtsprofildatei (KC_PROFILE, sonst KC_DATEN/gemeinsam/…) muss vorliegen
# und gültig sein, ohne den entfallenen Schlüssel „aktiv“; kein Rückfall auf die mitgelieferte Vorlage.
# scripts/profildatei_umstellen.py legt sie an oder entfernt „aktiv“; der Installer legt sie bei der Ersteinrichtung an.
"$PY" -B -c 'import sys; from klimacheck_web import profile; sys.exit(profile.startpruefung())' || exit 2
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
# Härtung 13.12.2026: Adminpasswort nur als Hash, Sitzungen nur mit eigenem Schlüssel (scripts/geheimnisse.py,
# docs/web/de/netzbetrieb.md). Fehlt einer oder ist ungültig, bricht der Start ab (DE/EN, ohne Werte); kein Rückfall
# auf ein Klartext-Adminpasswort.
if [ -n "${KC_ADMIN_PASSWORT_HASH:-}" ]; then export KC_ADMIN_PASSWORT_HASH; fi
if [ -n "${KC_SITZUNG_SCHLUESSEL:-}" ]; then export KC_SITZUNG_SCHLUESSEL; fi
"$PY" -B -c 'import sys; from klimacheck_web import profile; sys.exit(profile.geheimnispruefung())' || exit 2
# Zugriffsprotokoll als Sicherheitsspur: eigene Datei, 14 Tage, nicht im Journal (klimacheck_web/zugriffsprotokoll.py)
export KC_ZUGRIFFSPROTOKOLL=${KC_ZUGRIFFSPROTOKOLL:-$(dirname "$KC_PROTOKOLL")/zugriffe.log}
echo "KlimaCheck: http://127.0.0.1:$PORT (dieser Rechner; andere Rechner über HTTPS-Tunnel oder Proxy)" >&2
# Bei einem harten Absturz (z. B. in einer C-Bibliothek) den Python-Stack ausgeben statt still zu enden
export PYTHONFAULTHANDLER=1
# Abarbeiter der Warteschlange im Serverprozess (docs/laufverwaltung.md); KC_ABARBEITER=0 schaltet ihn ab
export KC_ABARBEITER=${KC_ABARBEITER:-1}
# Löschlauf beim Start und danach täglich: Fristen von Aktionsprotokoll, Besuchsverlauf, Zugriffsprotokoll
# (klimacheck_web/loeschlauf.py, Datenschutzhinweise); immer an, ohne Zutun des Admins.
export KC_LOESCHLAUF=1
exec "$PY" -m uvicorn klimacheck_web.server:app --app-dir . --host "$HOST" --port "$PORT"
