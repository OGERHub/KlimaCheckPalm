"""Standorte, Szenarien und PALM-Fälle für die Weboberfläche (ohne Web-Abhängigkeiten).

Ablage (Pfade über Umgebungsvariablen, siehe Konfig):

  KC_PAKETE/<standort>/paket.json ...      Standortpakete (spec/standortpaket.md)
  KC_SZENARIEN/<standort>/<szenario>.json   {"name", "basis", "erstellt", "massnahmen": [...]}
  KC_JOBS/<fall>/                           PALM-Jobordner aus validation/palm/les_tag/fall_bauen.py

Das Szenario "ist" ist der unveränderte Standort und wird nicht gespeichert.
h_max wird über alle Szenarien eines Standorts bestimmt und an den Fallbau
übergeben (gleiches Gitter für alle Szenarien, Projektentscheidung 8.4).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.domain import ausschneiden, h_max  # noqa: E402
from klimacheck_core.standort import lade_katalog, pruefe  # noqa: E402
from klimacheck_core.szenario import anwenden, pruefe_massnahme  # noqa: E402

FALL_BAUEN = REPO / "validation" / "palm" / "les_tag" / "fall_bauen.py"
NAME = re.compile(r"^[a-z0-9_]{1,24}$")


def _pfad(v: str, standard: str) -> Path:
    return Path(os.environ.get(v, standard)).expanduser()


@dataclass
class Konfig:
    pakete: Path = field(default_factory=lambda: _pfad("KC_PAKETE", "~/dev/klimacheck_daten/pakete"))
    szenarien: Path = field(default_factory=lambda: _pfad("KC_SZENARIEN", "~/dev/klimacheck_daten/szenarien"))
    jobs: Path = field(default_factory=lambda: _pfad("KC_JOBS", "~/dev/_palm_runs/JOBS"))
    palm_arbeit: Path = field(default_factory=lambda: _pfad("KC_PALM_ARBEIT", "~/dev/_palm_runs"))
    pmeteo_venv: Path = field(default_factory=lambda: _pfad("KC_PMETEO_VENV", "~/dev/_palm_meteo/.venv"))
    palmrun_optionen: str = field(default_factory=lambda: os.environ.get(
        "KC_PALMRUN_OPTIONEN", '-c gfortran_default -a "d3#" -X 8 -v -z'))
    python: str = field(default_factory=lambda: os.environ.get("KC_PYTHON", sys.executable))


def lade_standort_datei(ordner: Path):
    """Standortpaket lesen (rasterio/geopandas) und auf dynamik_ausdehnung zuschneiden."""
    from klimacheck_core.standort import lade_paket
    s = lade_paket(ordner)
    kopf = json.loads((ordner / "paket.json").read_text(encoding="utf-8"))
    if "dynamik_ausdehnung" in kopf:
        s = ausschneiden(s, *kopf["dynamik_ausdehnung"])
    return s, kopf


class Speicher:
    def __init__(self, konfig: Konfig | None = None, lader=lade_standort_datei):
        self.k = konfig or Konfig()
        self.lader = lader
        self.katalog = lade_katalog()
        self._cache: dict[str, tuple] = {}
        self._sperre = threading.Lock()
        self._prozesse: dict[str, subprocess.Popen] = {}

    def bibliothek(self):
        from klimacheck_core.vegetation import Pflanzenbibliothek
        if not hasattr(self, "_bib"):
            self._bib = Pflanzenbibliothek()
        return self._bib

    # Standorte -----------------------------------------------------------
    def standorte(self) -> list[dict]:
        aus = []
        for p in sorted(self.k.pakete.glob("*/paket.json")):
            kopf = json.loads(p.read_text(encoding="utf-8"))
            aus.append({"id": p.parent.name, "name": kopf.get("name"), "zellen": [kopf["spalten"], kopf["zeilen"]],
                        "dynamik_ausdehnung": kopf.get("dynamik_ausdehnung"), "erstellt": kopf.get("erstellt")})
        return aus

    def _sid(self, sid: str) -> str:
        if not sid or "/" in sid or sid.startswith(".") or not (self.k.pakete / sid / "paket.json").exists():
            raise ValueError(f"Standort {sid!r} unbekannt")
        return sid

    def standort(self, sid: str):
        self._sid(sid)
        if sid not in self._cache:
            self._cache[sid] = self.lader(self.k.pakete / sid)
        return self._cache[sid]

    # Szenarien -----------------------------------------------------------
    def _sz_datei(self, sid: str, name: str) -> Path:
        self._sid(sid)
        if not NAME.match(name):
            raise ValueError("Szenarioname: 1–24 Zeichen a–z, 0–9, _")
        return self.k.szenarien / sid / f"{name}.json"

    def szenarien(self, sid: str) -> list[str]:
        self._sid(sid)
        return ["ist"] + sorted(p.stem for p in (self.k.szenarien / sid).glob("*.json"))

    def szenario(self, sid: str, name: str) -> dict:
        if name == "ist":
            return {"name": "ist", "basis": sid, "massnahmen": []}
        d = self._sz_datei(sid, name)
        if not d.exists():
            raise ValueError(f"Szenario {name!r} gibt es nicht")
        return json.loads(d.read_text(encoding="utf-8"))

    def _speichern(self, sid: str, sz: dict) -> None:
        d = self._sz_datei(sid, sz["name"])
        d.parent.mkdir(parents=True, exist_ok=True)
        tmp = d.with_suffix(".tmp")
        tmp.write_text(json.dumps(sz, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(d)

    def neues_szenario(self, sid: str, name: str, kopie_von: str = "ist") -> dict:
        with self._sperre:
            if name == "ist" or self._sz_datei(sid, name).exists():
                raise ValueError(f"Szenario {name!r} existiert bereits")
            alt = self.szenario(sid, kopie_von)
            sz = {"name": name, "basis": sid, "kopie_von": kopie_von,
                  "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "massnahmen": list(alt["massnahmen"])}
            self._speichern(sid, sz)
            return sz

    def loesche_szenario(self, sid: str, name: str) -> None:
        if name == "ist":
            raise ValueError("Ist-Zustand kann nicht gelöscht werden")
        d = self._sz_datei(sid, name)
        d.rename(d.with_suffix(".geloescht"))            # nichts endgültig löschen

    def massnahme(self, sid: str, name: str, m: dict) -> dict:
        if name == "ist":
            raise ValueError("Maßnahmen nur in einem Szenario, nicht im Ist-Zustand")
        pruefe_massnahme(m, self.katalog)
        with self._sperre:
            sz = self.szenario(sid, name)
            neu = sz["massnahmen"] + [m]
            anwenden(self.standort(sid)[0], neu, self.katalog)     # wirft bei Fehler, nichts gespeichert
            sz["massnahmen"] = neu
            self._speichern(sid, sz)
        return sz

    def rueckgaengig(self, sid: str, name: str) -> dict:
        with self._sperre:
            sz = self.szenario(sid, name)
            if not sz["massnahmen"]:
                raise ValueError("Keine Maßnahme zum Zurücknehmen")
            sz["massnahmen"].pop()
            self._speichern(sid, sz)
        return sz

    def angewendet(self, sid: str, name: str):
        s, _ = self.standort(sid)
        return anwenden(s, self.szenario(sid, name)["massnahmen"], self.katalog)

    def hmax(self, sid: str) -> float:
        return h_max([self.angewendet(sid, n)[0] for n in self.szenarien(sid)])

    def zustand(self, sid: str, name: str) -> dict:
        s, kopf = self.standort(sid)
        a, bericht = self.angewendet(sid, name)
        return {
            "standort": sid, "szenario": name, "szenarien": self.szenarien(sid),
            "zelle_m": a.zelle, "x0": a.x0, "y0": a.y0, "zeilen": a.form[0], "spalten": a.form[1],
            "gebaeude_hoehe": np.round(a.gebaeude_hoehe, 1).tolist(),
            "boden_code": a.boden_code.astype(int).tolist(),
            "herkunft": a.herkunft.astype(int).tolist(),
            "baeume": [dict(vars(b), vollstaendig=None not in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte))
                       for b in a.baeume],
            "veg_typ": None if a.veg_typ is None else a.veg_typ.astype(int).tolist(),
            "veg_hoehe": None if a.veg_hoehe is None else np.round(a.veg_hoehe, 1).tolist(),
            "pflanzen": [dict(p, breite_m=self.bibliothek().art(p["art"])[0]["width_m"] * p.get("skalierung", 1.0),
                              name=self.bibliothek().art(p["art"])[0]["name"]) for p in a.pflanzen],
            "massnahmen": self.szenario(sid, name)["massnahmen"], "bericht": bericht,
            "befunde": pruefe(a, self.katalog), "h_max_alle_szenarien": self.hmax(sid),
            "quellen": kopf.get("quellen", []),
        }

    # PALM-Fälle ----------------------------------------------------------
    def faelle(self, sid: str | None = None) -> list[dict]:
        aus = []
        for p in sorted(self.k.jobs.glob("*/*_fall.json")):
            f = json.loads(p.read_text(encoding="utf-8"))
            if sid and f.get("standort_id") != sid:
                continue
            f["status"] = self.lauf_status(p.parent.name)
            aus.append(f)
        return aus

    def _freier_fall(self, sid: str, name: str) -> str:
        kurz = re.sub(r"[^a-z0-9]", "", sid.lower())[:8] or "ort"
        n = 1
        while (self.k.jobs / f"kc_{kurz}_{name}_{n}").exists():
            n += 1
        return f"kc_{kurz}_{name}_{n}"

    def fall_bauen(self, sid: str, name: str, stufe: int = 1, von: int = 8, bis: int = 18,
                   tag: str = "2026-07-20", winddamp: bool = True, baeume_weglassen: bool = False,
                   sonne_ab: float | None = None) -> dict:
        if sonne_ab is None and not (0 <= von < bis <= 24):
            raise ValueError("LES-Fenster: 0 <= von < bis <= 24 Uhr")
        fall = self._freier_fall(sid, name)
        job = self.k.jobs / fall
        job.mkdir(parents=True)
        cmd = [self.k.python, str(FALL_BAUEN), "--paket", str(self.k.pakete / sid),
               "--jobs", str(self.k.jobs), "--fall", fall, "--stufe", str(stufe),
               "--hmax", f"{self.hmax(sid):.2f}", "--von", str(von), "--bis", str(bis), "--tag", tag]
        if name != "ist":
            sz_datei = job / f"{fall}_szenario.json"
            sz_datei.write_text(json.dumps(self.szenario(sid, name), ensure_ascii=False, indent=2), encoding="utf-8")
            cmd += ["--szenario", str(sz_datei)]
        if sonne_ab is not None:
            cmd += ["--sonne-ab", str(sonne_ab)]
        if not winddamp:
            cmd.append("--ohne-winddamp")
        if baeume_weglassen:
            cmd.append("--unvollstaendige-baeume-weglassen")
        r = subprocess.run(cmd, capture_output=True, text=True)
        (job / "fall_bauen.log").write_text(r.stdout + r.stderr, encoding="utf-8")
        if r.returncode:
            raise RuntimeError(f"fall_bauen fehlgeschlagen:\n{r.stderr[-2000:]}")
        fj = job / f"{fall}_fall.json"
        f = json.loads(fj.read_text(encoding="utf-8"))
        f.update(standort_id=sid, szenario_name=name)
        fj.write_text(json.dumps(f, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return f

    def _fall(self, fall: str) -> str:
        if not re.match(r"^[A-Za-z0-9_]{1,64}$", fall or "") or not (self.k.jobs / fall).is_dir():
            raise ValueError(f"Fall {fall!r} unbekannt")
        return fall

    def lauf_starten(self, fall: str) -> dict:
        job = self.k.jobs / self._fall(fall)
        if not (job / f"{fall}_fall.json").exists():
            raise ValueError(f"Fall {fall!r} nicht gebaut")
        if self.lauf_status(fall)["zustand"] in ("laeuft", "fertig"):
            raise ValueError(f"Fall {fall!r} läuft bereits oder ist fertig")
        skript = job / "starten.sh"
        skript.write_text(
            "#!/bin/bash\nset -e\n"
            f". '{self.k.pmeteo_venv}/bin/activate'\n"
            f"pmeteo -c '{job}/{fall}.yaml' > '{job}/pmeteo.log' 2>&1\n"
            "deactivate\n"
            f"cd '{self.k.palm_arbeit}'\n"
            f"palmrun -r {fall} {self.k.palmrun_optionen} < /dev/null > '{job}/palmrun.log' 2>&1\n"
            f"touch '{job}/FERTIG'\n", encoding="utf-8")
        p = subprocess.Popen(["bash", str(skript)], stdout=open(job / "starten.log", "w"),
                             stderr=subprocess.STDOUT, start_new_session=True)
        self._prozesse[fall] = p
        (job / "starten.pid").write_text(str(p.pid))
        return self.lauf_status(fall)

    def lauf_status(self, fall: str) -> dict:
        job = self.k.jobs / self._fall(fall)
        if (job / "FERTIG").exists():
            return {"zustand": "fertig"}
        p = self._prozesse.get(fall)
        if p is not None and p.poll() is None:
            zustand = "laeuft"
        elif (job / "starten.pid").exists():
            pid = int((job / "starten.pid").read_text())
            zustand = "laeuft" if Path(f"/proc/{pid}").exists() else "abgebrochen"
        elif list((job / "OUTPUT").glob(f"{fall}_xy*.nc")):
            return {"zustand": "ausgabe_vorhanden"}
        else:
            return {"zustand": "gebaut" if (job / f"{fall}_fall.json").exists() else "unbekannt"}
        log = job / "palmrun.log"
        if not log.exists():
            log = job / "pmeteo.log"
        ende = log.read_text(errors="replace").splitlines()[-5:] if log.exists() else []
        return {"zustand": zustand, "log": ende}
