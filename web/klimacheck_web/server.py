"""KlimaCheck Web: Standort laden, Szenarien bearbeiten, PALM-Fall bauen/starten, Ergebnisse zeigen.

Aufbau nach legacy/klimacheck-v0.8/app/server.py (FastAPI, ein Prozess,
statisches HTML), aber mit Standortpaket, Szenarioverwaltung und PALM als
Rechenkern. Lokal starten:

  KC_PAKETE=... KC_SZENARIEN=... KC_JOBS=~/dev/_palm_runs/JOBS \\
  uvicorn klimacheck_web.server:app --app-dir web --port 8008
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import ergebnisse
from .speicher import Speicher

VERSION = "0.1.0"
app = FastAPI(title=f"KlimaCheck Web {VERSION}")
sp = Speicher()
STATIC = Path(__file__).parent / "static"


def _fehler(fn):
    try:
        return fn()
    except (ValueError, FileNotFoundError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


def _json(a: np.ndarray, nachkomma: int = 2):
    return [[None if not np.isfinite(v) else round(float(v), nachkomma) for v in zeile] for zeile in a]


@app.middleware("http")
async def kein_cache(request, call_next):
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.get("/")
def root():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"ok": True, "version": VERSION, "pakete": str(sp.k.pakete), "jobs": str(sp.k.jobs)}


@app.get("/api/katalog")
def katalog():
    k = sp.katalog
    return {"version": k["katalog_version"],
            "materialien": [{"code": int(c), "name": m["name"], "palm": m.get("palm_name")}
                            for c, m in k["materialien"].items()],
            "dichten": [d for d in k["kronendichte_lad_m2_m3"] if d != "hinweis"]}


@app.get("/api/gattungen")
def gattungen():
    """PALM-Baumgattungen (palm_csd tree_defaults) mit Vorgaben; Projektwerte markiert."""
    return _fehler(lambda: sorted(sp.gattungen(), key=lambda g: g["gattung"]))


@app.get("/api/standorte")
def standorte():
    return sp.standorte()


@app.get("/api/zustand")
def zustand(standort: str, szenario: str = "ist"):
    return _fehler(lambda: sp.zustand(standort, szenario))


class NeuesSzenario(BaseModel):
    standort: str
    name: str
    kopie_von: str = "ist"


@app.post("/api/szenario")
def szenario_neu(q: NeuesSzenario):
    return _fehler(lambda: (sp.neues_szenario(q.standort, q.name, q.kopie_von), sp.zustand(q.standort, q.name))[1])


@app.delete("/api/szenario")
def szenario_loeschen(standort: str, szenario: str):
    return _fehler(lambda: (sp.loesche_szenario(standort, szenario), sp.zustand(standort, "ist"))[1])


class Massnahme(BaseModel):
    standort: str
    szenario: str
    massnahme: dict


@app.post("/api/massnahme")
def massnahme(q: Massnahme):
    return _fehler(lambda: (sp.massnahme(q.standort, q.szenario, q.massnahme), sp.zustand(q.standort, q.szenario))[1])


class Ziel(BaseModel):
    standort: str
    szenario: str


@app.post("/api/rueckgaengig")
def rueckgaengig(q: Ziel):
    return _fehler(lambda: (sp.rueckgaengig(q.standort, q.szenario), sp.zustand(q.standort, q.szenario))[1])


class Fall(BaseModel):
    standort: str
    szenario: str
    stufe: int = 1
    von: int = 8
    bis: int = 18
    tag: str = "2026-07-20"
    winddamp: bool = True
    baeume_weglassen: bool = False
    sonne_ab: float | None = 30.0


@app.post("/api/fall")
def fall_bauen(q: Fall):
    return _fehler(lambda: sp.fall_bauen(q.standort, q.szenario, q.stufe, q.von, q.bis, q.tag,
                                         q.winddamp, q.baeume_weglassen, q.sonne_ab))


@app.get("/api/faelle")
def faelle(standort: str | None = None):
    return _fehler(lambda: sp.faelle(standort))


class Lauf(BaseModel):
    fall: str


@app.post("/api/lauf")
def lauf_starten(q: Lauf):
    return _fehler(lambda: sp.lauf_starten(q.fall))


@app.get("/api/lauf")
def lauf_status(fall: str):
    return _fehler(lambda: sp.lauf_status(fall))


@app.get("/api/ergebnis/meta")
def ergebnis_meta(fall: str):
    return _fehler(lambda: ergebnisse.meta(sp.k.jobs / sp._fall(fall), fall))


@app.get("/api/ergebnis")
def ergebnis(fall: str, groesse: str, zeit: int = -1, vergleich: str | None = None):
    def lesen():
        f, t = ergebnisse.feld(sp.k.jobs / sp._fall(fall), fall, groesse, zeit)
        aus = {"fall": fall, "groesse": groesse, "zeit_s": t, "feld": _json(f)}
        if vergleich:
            g, _ = ergebnisse.feld(sp.k.jobs / sp._fall(vergleich), vergleich, groesse, zeit)
            if g.shape != f.shape:
                raise ValueError(f"Kern {f.shape} und {g.shape} verschieden: Fälle nicht vergleichbar")
            aus.update(vergleich=vergleich, differenz=_json(f - g))
        return aus
    return _fehler(lesen)
