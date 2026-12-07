#!/usr/bin/env python3
"""Burntest: Matrix kurzer PALM-Läufe für Robustheit, Rauschen und Sensitivität.

Läuft auf dem Rechenrechner mit der KlimaCheck-venv (fall_bauen.py, Auswertung); pmeteo kommt
aus der PALM-meteo-venv. Läufe nacheinander auf 8 Kernen.
Fertige Läufe werden übersprungen; ein Abbruch des Skripts verliert nur den laufenden Lauf.

  python3 burntest.py plan [--stufen AB]
  python3 burntest.py laufen --stufen A            # etwa 6 h
  python3 burntest.py laufen --stufen B            # etwa 11 h
  python3 burntest.py laufen --stufen C            # etwa 18 h, braucht B
  python3 burntest.py laufen --nur a_r090,a_r270
  python3 burntest.py status
  python3 auswerten.py                             # Bericht nach BURNTEST/bericht.md

Belegt ein Lauf der Warteschlange oder ein anderer PALM-Lauf den Rechner, wartet das Skript. Jeder
Burntest-Lauf legt in seinem Fallordner starten.pid an. Die Warteschlange liest diese Datei nicht; sie
zählt den Burntest erst über dessen palm-Prozesse (Zulassung, docs/laufverwaltung.md). Während Fallbau
und pmeteo des Burntests kann sie also einen Lauf zulassen. Die Fälle heißen kb_<modell>_<id> (bis 13.11.2026 kb_<id>) und erscheinen in der Fallliste der
Web-Oberfläche.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import matrix as mx  # noqa: E402  (setzt auch den Pfad zu core/)
from klimacheck_core import ablage, laufzeit  # noqa: E402

FALL_BAUEN = HIER.parent / "les_tag" / "fall_bauen.py"
HOME = Path.home()
REPO = HIER.parents[2]


def _env(name: str, vorgabe: Path) -> Path:
    return Path(os.environ.get(name, str(vorgabe))).expanduser()


# Vorgaben wie die Web-Oberfläche (Umgebungsvariablen KC_*, siehe install/README.md)
VORGABE = {
    "paket": ablage.unter("KC_PAKETE", "pakete") / "legacy_hof",          # Datenwurzel: ablage.py
    "runs": ablage.laeufe(),
    "venv": _env("KC_PMETEO_VENV", HOME / "dev/_palm_meteo/.venv"),
    "python": _env("KC_PYTHON", REPO / ".venv/bin/python"),
}


def code_stand() -> str:
    """Commit des Repos, mit -dirty bei ungesicherten Änderungen; im Ergebnis jedes Laufs."""
    aus = subprocess.run(["git", "-C", str(REPO), "describe", "--always", "--dirty", "--abbrev=12"],
                         capture_output=True, text=True)
    return aus.stdout.strip() or "unbekannt"


def jetzt() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pid_lebt(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def belegt(jobs: Path, eigene: int) -> list[str]:
    """Andere PALM-Läufe: Läufe der Warteschlange (JOBS/*/status.json, docs/laufverwaltung.md), ältere
    starten.pid und palm-Prozesse."""
    wer = []
    for sf in jobs.glob("*/status.json"):
        try:
            st = json.loads(sf.read_text())
        except (ValueError, OSError):
            continue
        if st.get("zustand") in ("building", "running") and st.get("pid") and pid_lebt(st["pid"]):
            wer.append(sf.parent.name)
    for pf in jobs.glob("*/starten.pid"):
        try:
            pid = int(pf.read_text().strip() or 0)
        except (ValueError, OSError):
            continue
        if pid and pid != eigene and pid_lebt(pid):
            wer.append(pf.parent.name)
    aus = subprocess.run(["pgrep", "-x", "palm"], capture_output=True, text=True)
    if aus.stdout.strip() and not wer:
        wer.append("palm-Prozess")
    return wer


# --- Auswertung des palmrun-Protokolls ------------------------------------------------------

def protokoll(text: str) -> dict:
    """Status, Absturzort und Warnungs-IDs aus palmrun.log."""
    if "palmrun finished" in text:
        status = "fertig"
    elif "palmrun crashed" in text:
        status = "abgebrochen"
    else:
        status = "unklar"
    ort = None
    m = re.search(r"Program received signal (\w+)", text)
    signal = m.group(1) if m else None
    for z in text.splitlines():
        t = re.search(r"([A-Za-z0-9_]+\.f90):(\d+)", z)
        if t and "MAKE_DEPO" not in t.group(1):
            ort = f"{t.group(1)}:{t.group(2)}"
            break
    warn = sorted(set(re.findall(r"ID:\s+([A-Z]{3}\d{4})", text)))
    return {"status": status, "signal": signal, "ort": ort, "meldungen": warn}


def cpu_datei(text: str) -> dict:
    """Gesamtzeit, Zeitschritte, Vorlauf aus MONITORING/<fall>_cpu.*."""
    d = {}
    m = re.search(r"gridpoints \(x/y/z\):\s+(\d+)\s*\*\s*(\d+)\s*\*\s*(\d+)", text)
    if m:
        d["gitterpunkte"] = [int(v) for v in m.groups()]
    m = re.search(r"nr of timesteps:\s+(\d+)", text)
    if m:
        d["zeitschritte"] = int(m.group(1))
    for name, schluessel in (("total", "cpu_gesamt_s"), ("surface model spinup", "cpu_vorlauf_s"),
                             ("initialisation", "cpu_init_s")):
        m = re.search(rf"^{re.escape(name)}\s+([\d.]+)", text, re.M)
        if m:
            d[schluessel] = float(m.group(1))
    return d


# --- ein Lauf ------------------------------------------------------------------------------

class Burntest:
    def __init__(self, paket: Path, runs: Path, venv: Path, hmax: float | None, palmrun: str, python: Path):
        if paket.name != mx.MODELL:
            raise SystemExit(f"Die Matrix gilt für das Paket {mx.MODELL} (Koordinaten der Szenarien), nicht {paket.name}")
        self.paket, self.runs, self.venv, self.hmax, self.palmrun = paket, runs, venv, hmax, palmrun
        self.jobs = runs / "JOBS"
        self.bt = runs / "BURNTEST"
        for d in (self.bt, self.bt / "eingaben", self.bt / "logs"):
            d.mkdir(parents=True, exist_ok=True)
        self.py = str(python)              # fall_bauen.py braucht die KlimaCheck-venv (rasterio, netCDF4)

    def ergebnis_pfad(self, l: mx.Lauf) -> Path:
        return self.bt / f"{l.id}.json"

    def eingaben(self, l: mx.Lauf) -> tuple[str, str]:
        sz = self.bt / "eingaben" / f"szenario_{l.szenario}.json"
        sz.write_text(json.dumps({"name": l.szenario, "basis": self.paket.name, "burntest": True,
                                  "massnahmen": mx.SZENARIEN[l.szenario]}, ensure_ascii=False, indent=1))
        an = self.bt / "eingaben" / f"antrieb_{l.id}.json"
        an.write_text(json.dumps(l.antrieb()))
        return str(an), str(sz)

    def hmax_bestimmen(self) -> float:
        """h_max über alle Burntest-Szenarien (gleiches Gebiet für jeden Vergleich)."""
        if self.hmax is not None:
            return self.hmax
        werte = []
        with tempfile.TemporaryDirectory() as tmp:
            for name in mx.SZENARIEN:
                l = mx.Lauf(f"hmax_{name}", "-", "h_max", szenario=name)
                an, sz = self.eingaben(l)
                aus = subprocess.run([self.py, str(FALL_BAUEN), *l.argumente(str(self.paket), tmp, an, sz, None)],
                                     capture_output=True, text=True)
                if aus.returncode:
                    raise RuntimeError(f"Fallbau für h_max ({name}) fehlgeschlagen:\n{aus.stderr[-2000:]}")
                f = json.loads((Path(tmp) / l.fall / f"{l.fall}_fall.json").read_text())
                werte.append(float(f["h_max_szene_m"]))
        self.hmax = max(werte)
        print(f"h_max über {list(mx.SZENARIEN)}: {self.hmax:g} m", flush=True)
        return self.hmax

    def laufen(self, l: mx.Lauf, neu: bool = False, trocken: bool = False) -> dict:
        ep = self.ergebnis_pfad(l)
        if ep.exists() and not neu:
            alt = json.loads(ep.read_text())
            if alt.get("status") in ("fertig", "abgebrochen", "bau_fehler"):
                print(f"{l.id}: schon {alt['status']}, übersprungen", flush=True)
                return alt
        an, sz = self.eingaben(l)
        args = [self.py, str(FALL_BAUEN), *l.argumente(str(self.paket), str(self.jobs), an, sz, self.hmax_bestimmen())]
        job = self.jobs / l.fall
        if trocken:
            print(" ".join(args)); return {}
        while (wer := belegt(self.jobs, os.getpid())):
            print(f"{l.id}: Rechner belegt ({', '.join(wer)}), warte 60 s", flush=True)
            time.sleep(60)
        erg = {"lauf": l.als_dict(), "start_utc": jetzt(), "hmax_m": self.hmax, "code": code_stand(),
               "paket": str(self.paket)}
        if job.exists():                                 # Reste eines unterbrochenen Laufs, nur kb_*
            assert job.name.startswith("kb_"), job
            shutil.rmtree(job)
        t0 = time.monotonic()
        bau = subprocess.run(args, capture_output=True, text=True)
        (self.bt / "logs" / f"{l.id}.bauen.log").write_text(bau.stdout + bau.stderr)
        if bau.returncode:
            erg.update(status="bau_fehler", fehler=bau.stderr[-3000:])
            ep.write_text(json.dumps(erg, ensure_ascii=False, indent=1)); return erg
        (job / "starten.pid").write_text(str(os.getpid()))
        fall = json.loads((job / f"{l.fall}_fall.json").read_text())
        erg["zellen"] = fall["zellen"]; erg["puffer_m"] = fall["puffer_m"]
        t1 = time.monotonic()
        if fall.get("pmeteo_noetig"):
            with open(job / "pmeteo.log", "w") as log:
                pm = subprocess.run([str(self.venv / "bin" / "pmeteo"), "-c", str(job / f"{l.fall}.yaml")],
                                    stdout=log, stderr=subprocess.STDOUT)
            if pm.returncode:
                (job / "ABGEBROCHEN").touch()
                erg.update(status="pmeteo_fehler", wand_pmeteo_s=time.monotonic() - t1)
                ep.write_text(json.dumps(erg, ensure_ascii=False, indent=1)); return erg
        t2 = time.monotonic()
        with open(job / "palmrun.log", "w") as log:
            subprocess.run([self.palmrun, "-r", l.fall, "-c", laufzeit.PALM_KONFIG, "-a", "d3#", "-X", "8", "-v", "-z"],
                           cwd=self.runs, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        t3 = time.monotonic()
        erg.update(protokoll((job / "palmrun.log").read_text(errors="replace")))
        # Marker wie im Batchlauf: FERTIG nur bei „palmrun finished“, sonst ABGEBROCHEN
        # (die Weboberfläche wertet FERTIG als abgeschlossen, Prüfbericht 14.11.2026, E3).
        (job / ("FERTIG" if erg["status"] == "fertig" else "ABGEBROCHEN")).touch()
        cpu = sorted((job / "MONITORING").glob(f"{l.fall}_cpu*"))
        if cpu:
            erg.update(cpu_datei(cpu[-1].read_text(errors="replace")))
        erg.update(ende_utc=jetzt(), wand_bau_s=round(t1 - t0, 1), wand_pmeteo_s=round(t2 - t1, 1),
                   wand_palm_s=round(t3 - t2, 1), wand_gesamt_s=round(t3 - t0, 1))
        if l.modus == "les" and l.minuten and erg["status"] == "fertig" and "cpu_vorlauf_s" in erg:
            les_s = erg["wand_palm_s"] - erg["cpu_vorlauf_s"] - erg.get("cpu_init_s", 0.0)
            erg["wand_je_les_min"] = round(les_s / 60.0 / l.minuten, 3)
        ep.write_text(json.dumps(erg, ensure_ascii=False, indent=1))
        print(f"{l.id}: {erg['status']} nach {erg['wand_gesamt_s'] / 60:.0f} min"
              + (f" ({erg['signal']} in {erg['ort']})" if erg["status"] != "fertig" else ""), flush=True)
        return erg


def gemessen(bt: Path) -> dict:
    """Median der gemessenen Wandzeit je LES-Minute je Puffer, nur aus LES-Fenstern ab 60 min
    (kurze Läufe enthalten den LES-Anlauf und überschätzen lange Fenster, Stufe A: Median 3,5)."""
    werte: dict[float, list] = {}
    for f in bt.glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        v, lauf = d.get("wand_je_les_min"), d.get("lauf", {})
        if v and (lauf.get("minuten") or 0) >= 60:
            werte.setdefault(float(lauf.get("puffer", 0)), []).append(v)
    return {p: statistics.median(w) for p, w in werte.items()}


def status_text(bt: Path) -> str:
    zeilen = []
    for l in mx.matrix():
        f = bt / f"{l.id}.json"
        if not f.exists():
            zeilen.append(f"{l.stufe}  {l.id:<16} offen"); continue
        e = json.loads(f.read_text())
        t = f"{e.get('wand_gesamt_s', 0) / 60:.0f} min" if e.get("wand_gesamt_s") else ""
        zus = f"  {e.get('signal') or ''} {e.get('ort') or ''}".rstrip() if e.get("status") != "fertig" else ""
        zeilen.append(f"{l.stufe}  {l.id:<16} {e.get('status', '?'):<12} {t:>8}  Zellen {e.get('zellen', '')}{zus}")
    return "\n".join(zeilen)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("befehl", choices=("plan", "laufen", "status"))
    ap.add_argument("--stufen", default="ABC")
    ap.add_argument("--nur", help="Komma-Liste von Lauf-IDs")
    ap.add_argument("--paket", type=Path, default=VORGABE["paket"])
    ap.add_argument("--runs", type=Path, default=VORGABE["runs"], help="Ordner mit JOBS/ und .palm.config")
    ap.add_argument("--venv", type=Path, default=VORGABE["venv"], help="PALM-meteo-Umgebung (nur für pmeteo)")
    ap.add_argument("--python", type=Path, default=VORGABE["python"],
                    help="Python der KlimaCheck-venv für fall_bauen.py (Vorgabe KC_PYTHON bzw. <repo>/.venv)")
    ap.add_argument("--hmax", type=float, help="h_max [m]; sonst Maximum über die Burntest-Szenarien")
    ap.add_argument("--palmrun", default=shutil.which("palmrun") or "palmrun")
    ap.add_argument("--neu", action="store_true", help="auch fertige Läufe wiederholen")
    ap.add_argument("--trocken", action="store_true", help="nur Befehle zeigen")
    a = ap.parse_args(argv)
    laeufe = mx.auswahl(a.stufen, a.nur.split(",") if a.nur else None)
    bt = a.runs / "BURNTEST"
    if a.befehl == "plan":
        print(mx.plan_text(laeufe, gemessen(bt) if bt.exists() else None)); return
    if a.befehl == "status":
        print(status_text(bt)); return
    if "C" in a.stufen.upper() and not a.trocken:
        fehlt = [i for i in ("b_ist_e0", "b_gruen") if not (bt / f"{i}.json").exists()]
        if fehlt and not set(a.stufen.upper()) >= {"B"}:
            print(f"Hinweis: Stufe C vergleicht mit {fehlt}; erst Stufe B rechnen.", flush=True)
    b = Burntest(a.paket, a.runs, a.venv, a.hmax, a.palmrun, a.python)
    print(mx.plan_text(laeufe, gemessen(bt)), flush=True)
    for l in laeufe:
        b.laufen(l, neu=a.neu, trocken=a.trocken)
    print(status_text(bt))


if __name__ == "__main__":
    main()
