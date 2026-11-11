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
        sp.protokolliere("abgelehnt", meldung=str(e)[:500])
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        sp.protokolliere("fehler", meldung=str(e)[:2000])
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:                                   # Programmfehler: protokollieren, Text zeigen
        import traceback
        sp.protokolliere("fehler", meldung=f"{type(e).__name__}: {e}"[:500],
                         stelle=traceback.format_exc(limit=4)[-1500:])
        raise HTTPException(status_code=500, detail=f"Programmfehler {type(e).__name__}: {e}") from e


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


@app.get("/api/antriebe")
def antriebe():
    return _fehler(sp.antriebe)


class Antrieb(BaseModel):
    name: str
    werte: dict


@app.post("/api/antrieb")
def antrieb_speichern(q: Antrieb):
    return _fehler(lambda: sp.antrieb_speichern(q.name, q.werte))


@app.post("/api/antrieb/vorschau")
def antrieb_vorschau(q: Antrieb):
    """Stündlicher Tagesgang des Meteo-Profils (core.antrieb, linear wie ENVI-met Simple Forcing)."""
    def rechnen():
        from klimacheck_core.antrieb import SimpleForcing, stundenprofile
        f = SimpleForcing(**{k: float(v) if not k.startswith("h_") else int(v) for k, v in q.werte.items()})
        p = stundenprofile(f)
        k10 = int(np.argmin(abs(p["z"] - 10.0)))
        return {"stunde": list(range(24)), "t_c": [round(float(x), 2) for x in p["t"]],
                "rh": [round(float(x), 1) for x in p["rh"]], "zi_m": [round(float(x)) for x in p["zi"]],
                "q_gkg": [round(float(x) * 1000, 2) for x in p["qv"][:, 0]],
                "wind_10m": round(float(np.hypot(p["u"][0, k10], p["v"][0, k10])), 2)}
    return _fehler(rechnen)


@app.get("/api/szenario/export")
def szenario_export(standort: str, szenario: str):
    from fastapi.responses import JSONResponse
    d = _fehler(lambda: sp.szenario(standort, szenario))
    return JSONResponse(d, headers={"Content-Disposition": f'attachment; filename="{standort}_{szenario}.json"'})


class Import(BaseModel):
    standort: str
    name: str
    inhalt: dict


@app.post("/api/szenario/import")
def szenario_import(q: Import):
    return _fehler(lambda: (sp.szenario_import(q.standort, q.name, q.inhalt), sp.zustand(q.standort, q.name))[1])


@app.get("/api/protokoll")
def protokoll(n: int = 100, standort: str | None = None):
    return sp.protokoll_lesen(n, standort)


@app.get("/api/lauf/log")
def lauf_log(fall: str, datei: str = "palmrun.log", zeilen: int = 200):
    return _fehler(lambda: sp.lauf_log(fall, datei, zeilen))


@app.get("/api/belegt")
def belegt():
    return {"laeufe": sp.aktive_laeufe()}


@app.get("/hilfe")
def hilfe():
    return FileResponse(STATIC / "hilfe.html")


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
    modus: str = "les"
    antrieb: str | None = None


@app.post("/api/fall")
def fall_bauen(q: Fall):
    return _fehler(lambda: sp.fall_bauen(q.standort, q.szenario, q.stufe, q.von, q.bis, q.tag,
                                         q.winddamp, q.baeume_weglassen, q.sonne_ab, q.modus, q.antrieb))


@app.post("/api/berechnen")
def berechnen(q: Fall):
    return _fehler(lambda: sp.berechnen(q.standort, q.szenario, stufe=q.stufe, von=q.von, bis=q.bis, tag=q.tag,
                                        winddamp=q.winddamp, baeume_weglassen=q.baeume_weglassen, sonne_ab=q.sonne_ab,
                                        modus=q.modus, antrieb=q.antrieb))


@app.get("/api/fall/profile")
def fall_profile(fall: str):
    return _fehler(lambda: sp.fall_profile(fall))


class LogOeffnen(BaseModel):
    fall: str
    datei: str


@app.post("/api/lauf/log/oeffnen")
def log_oeffnen(q: LogOeffnen):
    return _fehler(lambda: sp.log_oeffnen(q.fall, q.datei))


@app.get("/api/faelle")
def faelle(standort: str | None = None):
    return _fehler(lambda: sp.faelle(standort))


@app.delete("/api/fall")
def fall_loeschen(fall: str):
    return _fehler(lambda: sp.fall_loeschen(fall))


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
            # gleiche Ortszeit statt gleichem Index (LES beginnt bei t = 0, Oberflächenmodus endet bei t = 0)
            import json as jsonmod
            def null(fn):
                fj = sp.k.jobs / fn / f"{fn}_fall.json"
                d = jsonmod.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
                return d.get("zeit_null_ortszeit", (d.get("les_ortszeit") or [0])[0])
            ortszeit = null(fall) + t / 3600.0
            mv = ergebnisse.meta(sp.k.jobs / sp._fall(vergleich), vergleich)
            zv = mv["zeiten"].get(mv["art"].get(groesse, "xy"), [])
            if not zv:
                raise ValueError(f"{vergleich}: keine Ausgabe für {groesse}")
            iv = int(np.argmin([abs(null(vergleich) + s / 3600.0 - ortszeit) for s in zv]))
            if abs(null(vergleich) + zv[iv] / 3600.0 - ortszeit) > 0.26:
                raise ValueError(f"{vergleich} hat keine Ausgabe um {ortszeit:.2f} Uhr Ortszeit")
            g, _ = ergebnisse.feld(sp.k.jobs / sp._fall(vergleich), vergleich, groesse, iv)
            if g.shape != f.shape:
                raise ValueError(f"Kern {f.shape} und {g.shape} verschieden: Fälle nicht vergleichbar")
            aus.update(vergleich=vergleich, differenz=_json(f - g))
        return aus
    return _fehler(lesen)
