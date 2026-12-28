#!/usr/bin/env python3
"""Randvergleich der Oberflächenrechnung am legacy_hof (Teil 4a-B, creu 25.12.2026).

Zwei Oberflächenrechnungen, die sich nur im Rand unterscheiden:
  A  heutiger Windpuffer, Faktor 2 (fallrezept.vorbereiten mit oberflaeche_windpuffer=True),
  B  schmaler Rand nach der neuen Regel (domain.rand_oberflaeche: Rasen = max(2 m, 10 m − Umgebung) je Seite).
Sonst gleich: Projekt legacy_hof, Szenario ist, Tag, Wetter (Meteo-Profil), Sonnenfenster, alle übrigen Vorgaben.
Angelegt werden nur Fallrezepte (Speicher.fall_vorbereiten); gebaut und gestartet wird nichts, das macht creu.

  Trockenlauf (Standard, schreibt nichts in die Datenablage):
    PYTHONPATH=core:web python scripts/legacy_hof_randvergleich.py
  Anlegen (nach Freigabe durch creu und die leitende Sitzung):
    PYTHONPATH=core:web python scripts/legacy_hof_randvergleich.py --anlegen
  Auswertung nach beiden Läufen:
    PYTHONPATH=core:web python scripts/legacy_hof_randvergleich.py --auswerten FALL_A FALL_B [--json DATEI]

Der Trockenlauf legt beide Rezepte in einer leeren Kopie der Jobablage an (temporärer Ordner, am Ende gelöscht), mit
denselben Fallnummern wie in der echten Ablage, und gibt die vollständige Änderungsliste aus: neue Ordner und
Dateien mit Größe und SHA-256 sowie die Rechenwerte, in denen sich A und B unterscheiden. Die echte Jobablage wird nur
gelesen (freie Fallnummer).

Auswertung: Rechenzeit (MONITORING/<fall>_cpu.000, bericht.rechenzeit_s), Gitterpunkte, und je Größe (mittlere
Strahlungstemperatur rtm_mrt, UTCI, Oberflächentemperatur tsurf) der Unterschied B − A nach Abstand zum Rand der
ausgewerteten Fläche (Kern): 0 bis 5 m, 5 bis 10 m, 10 bis 20 m, innen (ab 20 m); über alle gemeinsamen
Ausgabezeiten: mittlerer Unterschied, mittlerer Betrag, größter Betrag, Zellen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in ("core", "web", "validation/palm/les_tag"):
    if str(REPO / _p) not in sys.path:
        sys.path.insert(0, str(REPO / _p))

PROJEKT = "legacy_hof"
SZENARIO = "ist"
PUFFER_ALT = 2.0
BAENDER_M = ((0.0, 5.0), (5.0, 10.0), (10.0, 20.0), (20.0, float("inf")))
GROESSEN = ("mrt", "utci", "tsurf")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def werte(tag: str | None, antrieb: str | None) -> dict:
    """Gemeinsame Einstellungen beider Rezepte (Vorgaben des Fallrezepts, Rechenart Oberfläche)."""
    from klimacheck_core.fallrezept import VORGABEN
    w = {"modus": "oberflaeche", "tag": tag or VORGABEN["tag"]}
    if antrieb:
        w["antrieb"] = antrieb
    return w


def anlegen(sp, w: dict) -> list[dict]:
    """Beide Rezepte über Speicher.fall_vorbereiten; A mit Windpuffer 2, B mit schmalem Rand."""
    aus = []
    for name, kw in (("A_windpuffer_2", {"puffer": PUFFER_ALT, "oberflaeche_windpuffer": True}),
                     ("B_schmaler_rand", {})):
        v = sp.fall_vorbereiten(PROJEKT, SZENARIO, **w, **kw,
                                notizen={"titel": f"Randvergleich {name}", "randvergleich": name})
        aus.append({"rolle": name, "fall": v["fall"], "rezept": v["fallrezept"]["datei"],
                    "sha256": v["fallrezept"]["sha256"]})
    return aus


def trockenlauf(w: dict) -> dict:
    """Beide Rezepte in einer leeren Kopie der Jobablage; Änderungsliste und Unterschiede der Rechenwerte."""
    from klimacheck_core import fallrezept
    from klimacheck_web.speicher import Konfig, Speicher
    echt = Konfig()
    with tempfile.TemporaryDirectory(prefix="kc_randvergleich_") as tmp:
        jobs = Path(tmp) / "jobs"
        jobs.mkdir()
        # alte (kc_<projekt>_<szenario>_ofl_<fassung>_<n>) und neue Namen mit Wetter und Tag (creu 28.12.2026)
        stamm = f"kc_{PROJEKT}_{SZENARIO}_ofl_"
        platzhalter = [p.name for p in echt.jobs.glob(stamm + "*") if p.is_dir()] if echt.jobs.is_dir() else []
        for n in platzhalter:                           # gleiche Fallnummern wie in der echten Ablage
            (jobs / n).mkdir()
        sp = Speicher(replace(echt, jobs=jobs, protokoll=Path(tmp) / "web.jsonl", batches=Path(tmp) / "batches"))
        faelle = anlegen(sp, w)
        dateien = []
        for p in sorted(jobs.rglob("*")):
            rel = p.relative_to(jobs)
            if rel.parts[0] in platzhalter:
                continue
            dateien.append({"pfad": str(echt.jobs / rel), "art": "ordner" if p.is_dir() else "datei",
                            **({} if p.is_dir() else {"bytes": p.stat().st_size, "sha256": _sha(p)})})
        rz = [fallrezept.laden(Path(f["rezept"]), quellen_pruefen=False)["rechnung"] for f in faelle]
        unterschiede = {k: [rz[0].get(k), rz[1].get(k)] for k in sorted(set(rz[0]) | set(rz[1]))
                        if rz[0].get(k) != rz[1].get(k)}
        for f in faelle:
            f["rezept"] = str(echt.jobs / Path(f["rezept"]).relative_to(jobs))
        andere = [p for p in Path(tmp).iterdir() if p.name != "jobs"]
        return {"jobablage": str(echt.jobs), "faelle": faelle, "neue_eintraege": dateien,
                "unterschiede_rechnung": unterschiede, "sonst_geschrieben": [p.name for p in andere],
                "hinweis": "Trockenlauf: nichts in der Datenablage geschrieben; Prüfsummen der Rezepte enthalten den "
                           "Zeitpunkt des Anlegens und ändern sich beim echten Anlegen."}


def _mrt(job: Path, fall: str, zeit: int) -> np.ndarray:
    from klimacheck_web import ergebnisse as e
    d = e._datei(job, fall, "3d")
    kern = e._kern(job, fall, d)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with e.Dataset(d) as nc:
        a = e.mrt_spalten(np.ma.filled(nc["rtm_mrt"][zeit], np.nan).astype(float))
    f = a[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx) - 273.15
    return f[::-1].copy()


def _feld(job: Path, fall: str, groesse: str, zeit: int) -> np.ndarray:
    from klimacheck_web import ergebnisse as e
    return _mrt(job, fall, zeit) if groesse == "mrt" else e.feld(job, fall, groesse, zeit)[0]


def randabstand(form: tuple[int, int], zelle: float) -> np.ndarray:
    """Abstand jeder Zellmitte zum Rand der ausgewerteten Fläche in m."""
    ny, nx = form
    j, i = np.mgrid[0:ny, 0:nx]
    return (np.minimum.reduce([i, j, nx - 1 - i, ny - 1 - j]) + 0.5) * zelle


def auswerten(jobs: Path, a: str, b: str) -> dict:
    from klimacheck_web import ergebnisse as e
    from klimacheck_web.bericht import rechenzeit_s
    aus = {"faelle": {"A": a, "B": b}, "laeufe": {}, "groessen": {}}
    for rolle, fall in (("A", a), ("B", b)):
        job = jobs / fall
        fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        cpu = job / "MONITORING" / f"{fall}_cpu.000"
        aus["laeufe"][rolle] = {"zellen": fj.get("zellen"), "puffer_zellen": (fj.get("puffer") or {}).get("zellen"),
                                "rand_oberflaeche": fj.get("rand_oberflaeche"),
                                "rechenzeit_s": rechenzeit_s(cpu.read_text(encoding="utf-8", errors="replace"))
                                if cpu.is_file() else None}
    za = e.meta(jobs / a, a)["zeiten"].get("3d") or []
    zb = e.meta(jobs / b, b)["zeiten"].get("3d") or []
    gemeinsam = [(ia, zb.index(t)) for ia, t in enumerate(za) if t in zb]
    aus["zeiten_s"] = [za[ia] for ia, _ in gemeinsam]
    for g in GROESSEN:
        summen = {k: [] for k in range(len(BAENDER_M))}
        for ia, ib in gemeinsam:
            fa, fb = _feld(jobs / a, a, g, ia), _feld(jobs / b, b, g, ib)
            if fa.shape != fb.shape:
                raise SystemExit(f"Kern verschieden: {fa.shape} gegenüber {fb.shape}")
            d = randabstand(fa.shape, float(json.loads((jobs / a / f"{a}_fall.json").read_text())["dx_m"]))
            diff = fb - fa
            for k, (u, o) in enumerate(BAENDER_M):
                m = (d >= u) & (d < o) & np.isfinite(diff)
                summen[k].append(diff[m])
        aus["groessen"][g] = {}
        for k, (u, o) in enumerate(BAENDER_M):
            v = np.concatenate(summen[k]) if summen[k] else np.array([])
            band = f"{u:g}-{o:g} m" if np.isfinite(o) else f"innen ab {u:g} m"
            aus["groessen"][g][band] = ({"zellen_mal_zeiten": int(v.size), "mittel": float(v.mean()),
                                         "mittel_betrag": float(np.abs(v).mean()), "max_betrag": float(np.abs(v).max())}
                                        if v.size else {"zellen_mal_zeiten": 0})
    return aus


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", help="Lauftag JJJJ-MM-TT (Vorgabe des Fallrezepts)")
    ap.add_argument("--antrieb", help="Meteo-Profil (Vorgabe des Speichers)")
    ap.add_argument("--anlegen", action="store_true", help="Rezepte wirklich anlegen (nur nach Freigabe)")
    ap.add_argument("--auswerten", nargs=2, metavar=("FALL_A", "FALL_B"), help="zwei gerechnete Läufe auswerten")
    ap.add_argument("--json", type=Path, help="Ergebnis zusätzlich als JSON-Datei")
    a = ap.parse_args(argv)
    if a.auswerten:
        from klimacheck_web.speicher import Konfig
        erg = auswerten(Konfig().jobs, *a.auswerten)
    elif a.anlegen:
        from klimacheck_web.speicher import Speicher
        erg = {"angelegt": anlegen(Speicher(), werte(a.tag, a.antrieb))}
    else:
        erg = trockenlauf(werte(a.tag, a.antrieb))
    text = json.dumps(erg, ensure_ascii=False, indent=1, default=str)
    print(text)
    if a.json:
        a.json.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
