"""Einzelbäume wie PALM: Adapter auf den Baumgenerator von palm_csd (PALM 25.10.1).

palm_csd (packages/static_driver/palm_csd, GPLv3, Leibniz Universität Hannover und
TU Berlin) erzeugt aus Höhe, Kronendurchmesser, Stammdurchmesser, Form, LAI und Gattung
die LAD- und BAD-Felder eines Baums (vegetation.CanopyGenerator.generate_tree und
add_tree_to_3d_fields). Fehlende Werte füllt palm_csd aus seiner Tabelle
data/tree_defaults.csv. Der Code wird zur Laufzeit aus der PALM-Installation geladen
(KC_PALM_CSD, Vorgabe ~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd)
und nicht in dieses Repository übernommen.

Reihenfolge je Parameter: Wert der Maßnahme > projekteigene Baumbibliothek (Literaturwerte in der
Materialdatenbank, pflanze:palm:<Gattung>, nur Eigenschaften mit Literaturbeleg) > palm_csd-Vorgabe. Die Herkunft
jedes Parameters wird mitgeführt.
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from . import materialbestand
from .meldungen import Laufzeitfehler, Meldung

import numpy as np

PALM_CSD = Path(os.environ.get(
    "KC_PALM_CSD", "~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd")).expanduser()
PARAMETER = ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form")
FORMEN = {1: "Kugel/Ellipsoid", 2: "Zylinder", 3: "Kegel", 4: "umgekehrter Kegel",
          5: "Paraboloid", 6: "umgekehrtes Paraboloid"}   # vegetation.Tree.shape in palm_csd


@lru_cache(maxsize=1)
def _vegetation():
    if not (PALM_CSD / "palm_csd" / "vegetation.py").exists():
        raise Laufzeitfehler("msg.case_build.palm_csd_not_found", "palm_csd nicht gefunden (KC_PALM_CSD setzen)",
                             env_var="KC_PALM_CSD", nur_protokoll={"path": str(PALM_CSD)})
    if str(PALM_CSD) not in sys.path:
        sys.path.insert(0, str(PALM_CSD))
    from palm_csd import vegetation  # noqa: E402  (GPLv3, außerhalb des Repos)
    return vegetation


def verfuegbar() -> bool:
    try:
        _vegetation()
        return True
    except Exception:
        return False


@lru_cache(maxsize=1)
def bibliothek() -> dict:
    """Baumbibliothek aus der Materialdatenbank: je Gattung die Parameter mit Literaturbeleg, dazu Art und Quelle
    (früher core/klimacheck_core/baumbibliothek.json; ADR 0006, Entscheidung 9)."""
    aus = {}
    for ident, r in materialbestand.eintraege().items():
        if not ident.startswith("pflanze:palm:"):
            continue
        werte, quellen = {}, []
        for k in PARAMETER:
            e = r["eigenschaften"].get(k) or {}
            lit = [b["literatur"] for b in e.get("belege", []) if b.get("literatur")]
            if lit:
                werte[k] = int(e["wert"]) if k == "form" else e["wert"]
                quellen += lit
        if werte:
            aus[r["name"]] = {**werte, "art": r.get("art"), "quelle": "; ".join(dict.fromkeys(quellen))}
    return {"gattungen": aus}


def gattungen() -> list[dict]:
    """palm_csd-Gattungen (Index = tree_type) mit Vorgaben, ergänzt um Projekteinträge."""
    eigen = bibliothek()["gattungen"]
    aus = []
    for i, t in enumerate(_vegetation().tree_defaults):
        aus.append({"typ": i, "gattung": t.species.strip(), "hoehe_m": t.height, "kronendurchmesser_m": t.crown_diameter,
                    "form": t.shape, "lai_sommer": t.lai_summer, "projektwerte": t.species.strip() in eigen})
    return aus


def _typ(gattung: str) -> int:
    for i, t in enumerate(_vegetation().tree_defaults):
        if t.species.strip().lower() == gattung.strip().lower():
            return i
    raise Meldung("msg.case_build.genus_not_in_palm_csd", f"Gattung {gattung!r} nicht in palm_csd tree_defaults", genus=gattung)


def aufgeloest(p: dict) -> tuple[dict, dict]:
    """Parameter eines PALM-Baums nach Vorrangregel und ihre Herkunft."""
    veg = _vegetation()
    typ = _typ(p.get("gattung", "Default"))
    ref = veg.tree_defaults[typ]
    eigen = bibliothek()["gattungen"].get(ref.species.strip(), {})
    palm = {"hoehe": ref.height, "kronendurchmesser": ref.crown_diameter, "stammdurchmesser": ref.trunk_diameter,
            "lai": ref.lai_summer, "form": ref.shape}
    quellobjekt = p.get("quellobjekt")
    quelle = quellobjekt.get("quelle") if isinstance(quellobjekt, dict) else None
    massfelder = quellobjekt.get("massfelder") if isinstance(quelle, str) else None
    werte, herkunft = {"typ": typ}, {}
    for k in PARAMETER:
        if p.get(k) is not None:
            werte[k] = p[k]
            herkunft[k] = quelle if isinstance(massfelder, list) and k in massfelder else "Maßnahme"
        elif eigen.get(k) is not None:
            werte[k], herkunft[k] = eigen[k], f"Baumbibliothek ({eigen.get('quelle', 'Quelle fehlt')})"
        else:
            werte[k], herkunft[k] = palm[k], "palm_csd tree_defaults.csv"
    return werte, herkunft


def lad_bad(baeume: list[dict], ny: int, nx: int, dz: float, zelle: float, x0: float, y0: float):
    """LAD und BAD [z, y, x] in PALM-Orientierung (Zeile 0 = Süden) aus palm_csd.

    Rückgabe (lad, bad, nz_benoetigt, berichte); Felder als float32, 0 = leer.
    """
    import numpy.ma as ma
    veg = _vegetation()
    gen = veg.CanopyGenerator(dz=dz, pixel_size=zelle)
    objekte, berichte = [], []
    for p in baeume:
        w, h = aufgeloest(p)
        i, j = int(np.floor((p["x"] - x0) / zelle)), int(np.floor((p["y"] - y0) / zelle))
        if not (0 <= i < nx and 0 <= j < ny):
            raise Meldung("msg.case_build.palm_tree_outside_domain", f"PALM-Baum bei ({p['x']}, {p['y']}) außerhalb des Gebiets", x_m=float(p["x"]), y_m=float(p["y"]))
        t = gen.generate_tree(i=i, j=j, type=w["typ"], shape=w["form"], height=w["hoehe"], lai=w["lai"],
                              crown_diameter=w["kronendurchmesser"], trunk_diameter=w["stammdurchmesser"])
        if t is None:
            berichte.append({"x": p["x"], "y": p["y"], "verworfen": "palm_csd: zu niedrig"})
            continue
        objekte.append(t)
        berichte.append({"x": p["x"], "y": p["y"], "gattung": veg.tree_defaults[w["typ"]].species.strip(),
                         "werte": {k: w[k] for k in PARAMETER}, "herkunft": h})
    if not objekte:
        return np.zeros((1, ny, nx), np.float32), np.zeros((1, ny, nx), np.float32), 1, berichte
    nz = max(int(t.height / dz) + 2 for t in objekte)
    lad = ma.masked_all((nz, ny, nx)); bad = ma.masked_all((nz, ny, nx))
    tid = ma.masked_all((nz, ny, nx), dtype=int); ttyp = ma.masked_all((nz, ny, nx), dtype=int)
    for t in objekte:
        gen.add_tree_to_3d_fields(t, lad, bad, tid, ttyp)
    return (ma.filled(lad, 0.0).astype(np.float32), ma.filled(bad, 0.0).astype(np.float32), nz, berichte)


def lad_flaeche(hoehe, lai, dz: float, zelle: float):
    """LAD [z, Zeile, Spalte] eines Bestands (Vegetationsfläche) mit dem palm_csd-Profil.

    palm_csd CanopyGenerator.process_patch (Markkanen et al. 2003, lad_alpha/lad_beta der
    palm_csd-Vorgaben): Höhe und LAI je Zelle, Profil von 0 bis zur Höhe. Zellen mit Höhe <= 0
    bleiben leer. Orientierung wie die Eingabe (spaltenweise Rechnung). Ebene k gilt für
    (k-1)·dz..k·dz wie die LAD-Achse des Treibers.
    """
    import numpy.ma as ma
    gen = _vegetation().CanopyGenerator(dz=dz, pixel_size=zelle)
    h = ma.masked_where(~(np.asarray(hoehe) > 0), np.asarray(hoehe, float))
    lai_m = ma.masked_where(h.mask, np.asarray(lai, float))
    typ = ma.masked_where(h.mask, np.ones(h.shape))
    lad, _, _ = gen.process_patch(h, typ, lai_m)
    return ma.filled(lad, 0.0).astype(np.float32)

