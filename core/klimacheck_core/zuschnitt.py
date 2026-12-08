"""Nachbearbeitung fertiger PALM-Ausgaben: Kernschnitt, NetCDF4-classic-Komprimierung und Manifest (ADR 0006, Schritt 4).

Festlegungen (DECISIONS 07.12.2026):
- ``<fall>_kern.npy`` bleibt unverändert in der Form der vollen Rechendomain (damit ``raumbezug()`` über
  ``INPUT/<fall>_static`` und die Laufzeit-Vorschau ``PLOT2D_XY`` gültig bleiben).
- Waagerecht wird auf ``Auswertekern + max(1, floor(10 m / dx))`` Zellen zugeschnitten; die Koordinatenachsen
  (``x``/``xu``, ``y``/``yv``) behalten ihre Originalwerte in Metern ab Ursprung der Rechendomain.
- Senkrecht wird auf ``z_top_save = relief + 3 * h_max`` (standortweites ``h_max``, ``z = 0`` am tiefsten Punkt der
  Rechendomain) begrenzt, ausschließlich auf den Atmosphärenachsen ``zu_3d`` und ``zw_3d``. Boden- (``zs_3d``),
  Kronen- (``zlad``), Schnitt- (``zu_xy``, ``zw_xy``) und Maskenachsen bleiben ungeschnitten. Im Expertenmodus
  (``standard_case == 'expert'``) bleibt die volle Höhe erhalten, mit ``keep_full_domain`` im Forschungsfall die
  volle 3D-Domain.
- Vor dem Ersetzen der Rohdatei sichert das Manifest ``<fall>_ausgabe.json`` je Datei den Achsen-Ausschnitt, die
  SHA-256-Prüfsumme, je Ausgabezeit das Gebietsmaximum von ``rtm_rad_inswdir_up`` (Freiflächenbezug für ``direct_sun``)
  sowie kompakte Rand- und Puffer-Höhenprofile (Option R1: Mittel und Streuung von ``u, v, w, theta, q, e`` je Seite
  N/O/S/W an Außenrand ``2*dx``, Puffermitte und Kernrahmen).
- Geschrieben wird ``NETCDF4_CLASSIC`` mit ``zlib`` (Stufe 4, ``shuffle``) zeitschrittweise (geringer RAM-Bedarf);
  Zyklen (``.000.nc``, ``.001.nc``) bleiben einzeln erhalten, damit ``netCDF4.MFDataset`` weiter funktioniert.
  Rohdateien werden erst ersetzt, wenn die Rückleseprüfung der zugeschnittenen Datei bestanden ist.
- Flächenausgabe (``_surf``, ``_av_surf``, ``_topo_surf``), Profile (``_pr``) und Zeitreihen (``_ts``) werden nicht
  geschnitten, aber ebenso als ``NETCDF4_CLASSIC`` komprimiert (Übergabe Phase 3b Punkt 5, 07.12.2026): alle Dateien
  eines Laufs haben dasselbe Format, ``MFDataset`` arbeitet über alle Zyklen. Der Koordinatenfilter der Flächenausgabe
  folgt mit ihrem eigenen Leser (Iteration 3).

Aufruf:
  .venv/bin/python -m klimacheck_core.zuschnitt <jobordner> [--ziel-ordner <kopie>] [--volle-hoehe] [--volle-domain]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from .ablage import sha256

SCHEMA_VERSION = 1
RAHMEN_MAX_M = 10.0
HOEHE_FAKTOR = 3.0
ZLIB_STUFE = 4
RAND_VARIABLEN = ("u", "v", "w", "theta", "q", "e")
ATMOS_Z_ACHSEN = ("zu_3d", "zw_3d")
X_ACHSEN = ("x", "xu")
Y_ACHSEN = ("y", "yv")
NUR_WANDELN = ("surf", "av_surf", "topo_surf", "pr", "ts")   # ohne Schnitt, nur NETCDF4_CLASSIC + zlib


def manifest_pfad(job: Path, fall: str | None = None) -> Path:
    fall = fall or job.name
    return job / f"{fall}_ausgabe.json"


def manifest_laden(job: Path, fall: str | None = None) -> dict | None:
    p = manifest_pfad(job, fall)
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def kernmaske_fuer_datei(job: Path, fall: str, datei: Path, manifest: dict | None = None) -> np.ndarray:
    """2D-Kernmaske passend zum horizontalen Gitter von ``datei`` (über Manifest, sonst volle ``<fall>_kern.npy``)."""
    kern = np.load(job / f"{fall}_kern.npy", allow_pickle=False)
    m = manifest if manifest is not None else manifest_laden(job, fall)
    if not m:
        return kern
    rel = f"OUTPUT/{datei.name}"
    eintrag = (m.get("dateien") or {}).get(rel)
    if not eintrag:
        return kern
    aus = eintrag.get("ausschnitt") or {}
    ys, xs = aus.get("y"), aus.get("x")
    if not ys or not xs:
        return kern
    return kern[int(ys[0]):int(ys[1]), int(xs[0]):int(xs[1])]


def _datei_art(fall: str, name: str) -> tuple[str, str | None] | None:
    """Erkennt die Ausgabedateien samt Zyklus: Gitterdateien zum Schneiden (3D, XY, Masken) und NUR_WANDELN."""
    m = re.fullmatch(
        rf"{re.escape(fall)}_(av_3d|3d|av_xy|xy|av_masked(?:_M\d+)?|masked(?:_M\d+)?|av_surf|topo_surf|surf|pr|ts)"
        rf"(?:\.(\d{{3}}))?\.nc",
        name,
    )
    if not m:
        return None
    roh_art, zyklus = m.group(1), m.group(2)
    if roh_art.startswith("av_masked"):
        art = "av_masked"
    elif roh_art.startswith("masked"):
        art = "masked"
    else:
        art = roh_art
    return art, zyklus


def _fall_einstellungen(job: Path, fall: str) -> dict:
    fj_pfad = job / f"{fall}_fall.json"
    if not fj_pfad.is_file():
        raise FileNotFoundError(f"{fj_pfad} fehlt")
    fj = json.loads(fj_pfad.read_text(encoding="utf-8"))
    dx = float(fj["dx_m"])
    if not math.isfinite(dx) or dx <= 0:
        raise ValueError(f"Ungültige Gitterweite dx_m: {dx!r}")
    gitter = fj.get("gitter") or {}
    h_max = float(gitter.get("h_max", fj.get("h_max_m", 0.0)))
    relief = float(gitter.get("relief", 0.0))
    if not math.isfinite(h_max) or h_max < 0 or not math.isfinite(relief) or relief < 0:
        raise ValueError(f"Ungültige Höhenangaben h_max={h_max!r}, relief={relief!r}")

    palm_param = {}
    rezept_pfad = job / f"{fall}_rezept.json"
    if rezept_pfad.is_file():
        try:
            rz = json.loads(rezept_pfad.read_text(encoding="utf-8"))
            palm_param = (rz.get("rechnung") or {}).get("palm") or {}
        except (OSError, ValueError):
            palm_param = {}
    volle_domain = bool(palm_param.get("keep_full_domain"))
    volle_hoehe = volle_domain or palm_param.get("standard_case") == "expert"
    return {
        "dx_m": dx,
        "h_max_m": h_max,
        "relief_m": relief,
        "z_top_save_m": None if volle_hoehe else round(relief + HOEHE_FAKTOR * h_max, 6),
        "volle_hoehe": volle_hoehe,
        "volle_domain": volle_domain,
    }


def _horizontalfenster(kern: np.ndarray, dx_m: float, volle_domain: bool) -> dict:
    if kern.ndim != 2 or kern.dtype != np.bool_ or not kern.any():
        raise ValueError("Kernmaske muss ein nichtleeres zweidimensionales Bool-Array sein")
    ny, nx = kern.shape
    ys, xs = np.nonzero(kern)
    yk0, yk1 = int(ys.min()), int(ys.max()) + 1
    xk0, xk1 = int(xs.min()), int(xs.max()) + 1
    rahmen = max(1, int(math.floor(RAHMEN_MAX_M / dx_m)))
    if volle_domain:
        y0, y1, x0, x1 = 0, ny, 0, nx
    else:
        y0, y1 = max(0, yk0 - rahmen), min(ny, yk1 + rahmen)
        x0, x1 = max(0, xk0 - rahmen), min(nx, xk1 + rahmen)
    return {
        "domain_form": [ny, nx],
        "kern": {"y": [yk0, yk1], "x": [xk0, xk1]},
        "rahmen_zellen": rahmen,
        "rahmen_m": round(rahmen * dx_m, 6),
        "y": [y0, y1],
        "x": [x0, x1],
        "kern_im_ausschnitt": {"y": [yk0 - y0, yk1 - y0], "x": [xk0 - x0, xk1 - x0]},
    }


def _achsen_slices(nc, fenster: dict, z_top_save_m: float | None) -> tuple[dict[str, slice], dict]:
    ny_dom, nx_dom = fenster["domain_form"]
    y0, y1 = fenster["y"]
    x0, x1 = fenster["x"]
    volle = (y0, y1, x0, x1) == (0, ny_dom, 0, nx_dom) and z_top_save_m is None

    nz_save = None
    if z_top_save_m is not None:
        for zname in ATMOS_Z_ACHSEN:
            if zname in nc.variables:
                zwerte = np.asarray(nc.variables[zname][:], dtype=float)
                n = int(np.count_nonzero(zwerte <= z_top_save_m + 1e-6))
                nz_save = max(1, min(len(zwerte), n))
                break

    slices: dict[str, slice] = {}
    info: dict[str, list] = {}
    for dname, dim in nc.dimensions.items():
        dlen = len(dim)
        if dname in X_ACHSEN:
            hi = dlen if volle else min(dlen, x1 + (1 if dlen == nx_dom + 1 and x1 < dlen else 0))
            lo = 0 if volle else min(x0, hi)
            slices[dname] = slice(lo, hi)
            info[dname] = [lo, hi]
        elif dname in Y_ACHSEN:
            hi = dlen if volle else min(dlen, y1 + (1 if dlen == ny_dom + 1 and y1 < dlen else 0))
            lo = 0 if volle else min(y0, hi)
            slices[dname] = slice(lo, hi)
            info[dname] = [lo, hi]
        elif dname in ATMOS_Z_ACHSEN and nz_save is not None:
            hi = min(dlen, nz_save)
            slices[dname] = slice(0, hi)
            info[dname] = [0, hi]
        else:
            slices[dname] = slice(None)
    return slices, info


def _gueltige_zeitindizes(nc) -> list[int] | None:
    """Gültige Zeitschritt-Indizes einer NetCDF-Datei (filtert ungeschriebene _FillValue-Slots aus Parallel-NetCDF-4)."""
    if "time" not in nc.dimensions:
        return None
    nt = len(nc.dimensions["time"])
    if "time" not in nc.variables:
        return list(range(nt))
    roh = nc.variables["time"][:]
    daten = np.asarray(np.ma.getdata(roh), dtype=float)
    maske = np.asarray(np.ma.getmaskarray(roh), dtype=bool)
    return [i for i in range(nt) if not maske[i] and math.isfinite(float(daten[i])) and abs(float(daten[i])) < 1.0e30]


def _inswdir_max(nc, zeit_indizes: list[int] | None = None) -> list[float] | None:
    """Unverschattetes Gebietsmaximum von rtm_rad_inswdir_up je Ausgabezeit vor dem Wegschneiden des Puffers."""
    if "rtm_rad_inswdir_up" not in nc.variables:
        return None
    var = nc.variables["rtm_rad_inswdir_up"]
    if not var.dimensions or var.dimensions[0] != "time":
        return None
    indizes = range(var.shape[0]) if zeit_indizes is None else zeit_indizes
    maxima = []
    for k in indizes:
        a = np.ma.filled(var[k], np.nan).astype(float)
        gueltig = np.isfinite(a) & (a >= 0.0) & (a < 1e5)
        if gueltig.any():
            spalten = np.where(gueltig, a, -1.0).max(axis=0)
            maxima.append(round(float(np.max(spalten[spalten >= 0.0])), 4))
        else:
            maxima.append(0.0)
    return maxima


def _rand_zonen(fenster: dict, dx_m: float) -> dict[str, dict[str, tuple[slice, slice] | None]]:
    """Drei Diagnosezonen je Himmelsrichtung (Option R1): Außenrand (2*dx), Puffermitte, Kernrahmen."""
    ny, nx = fenster["domain_form"]
    yk0, yk1 = fenster["kern"]["y"]
    xk0, xk1 = fenster["kern"]["x"]
    y0, y1 = fenster["y"]
    x0, x1 = fenster["x"]
    b = max(1, min(2, int(round((2.0 * dx_m) / dx_m))))  # Breite = 2*dx, mindestens 1 Zelle

    def mitte_band(lo: int, hi: int, grenze: int) -> slice | None:
        spanne = hi - lo
        if spanne < 2 * b:
            return None
        c = lo + max(0, (spanne - b) // 2)
        return slice(c, min(grenze, c + b))

    m_sued = mitte_band(0, yk0, ny)
    m_nord = mitte_band(yk1, ny, ny)
    m_west = mitte_band(0, xk0, nx)
    m_ost = mitte_band(xk1, nx, nx)
    return {
        "south": {
            "aussenrand": (slice(0, min(b, ny)), slice(0, nx)),
            "puffermitte": (m_sued, slice(0, nx)) if m_sued else None,
            "kernrahmen": (slice(y0, yk0), slice(x0, x1)) if yk0 > y0 else None,
        },
        "north": {
            "aussenrand": (slice(max(0, ny - b), ny), slice(0, nx)),
            "puffermitte": (m_nord, slice(0, nx)) if m_nord else None,
            "kernrahmen": (slice(yk1, y1), slice(x0, x1)) if y1 > yk1 else None,
        },
        "west": {
            "aussenrand": (slice(0, ny), slice(0, min(b, nx))),
            "puffermitte": (slice(0, ny), m_west) if m_west else None,
            "kernrahmen": (slice(y0, y1), slice(x0, xk0)) if xk0 > x0 else None,
        },
        "east": {
            "aussenrand": (slice(0, ny), slice(max(0, nx - b), nx)),
            "puffermitte": (slice(0, ny), m_ost) if m_ost else None,
            "kernrahmen": (slice(y0, y1), slice(xk1, x1)) if x1 > xk1 else None,
        },
    }


def _rand_diagnose(nc, art: str, fenster: dict, dx_m: float, slices: dict[str, slice],
                   zeit_indizes: list[int] | None = None) -> dict | None:
    """Kompakte Rand- und Puffer-Höhenprofile (Option R1) für 3D-Volumendateien vor dem Löschen der Rohdatei."""
    if art not in ("3d", "av_3d"):
        return None
    if zeit_indizes is not None and not zeit_indizes:
        return None
    vorhanden = [v for v in RAND_VARIABLEN if v in nc.variables and len(nc.variables[v].dimensions) == 4
                 and nc.variables[v].dimensions[0] == "time"]
    if not vorhanden:
        return None
    zonen = _rand_zonen(fenster, dx_m)
    seiten_aus: dict[str, dict] = {s: {} for s in zonen}
    achsen_aus: dict[str, list[float]] = {}

    for vname in vorhanden:
        var = nc.variables[vname]
        _, zdim, ydim, xdim = var.dimensions
        z_sl = slices.get(zdim, slice(None))
        if zdim in nc.variables and zdim not in achsen_aus:
            achsen_aus[zdim] = [round(float(z), 3) for z in np.asarray(nc.variables[zdim][z_sl], dtype=float)]
        indizes = range(var.shape[0]) if zeit_indizes is None else zeit_indizes
        # Akkumulation über alle Ausgabezeiten und gültigen Zellen je Zone und Höhe (speichersparsam je Zeitschritt):
        acc: dict[tuple[str, str], list] = {}
        for seite, zdict in zonen.items():
            for zname, yx in zdict.items():
                if yx is not None:
                    acc[(seite, zname)] = [0, None, None]  # [count_array, sum_array, sumsq_array]
        for t in indizes:
            feld = np.ma.filled(var[t, z_sl, :, :], np.nan).astype(np.float64)
            feld[np.abs(feld) > 1e5] = np.nan
            for (seite, zname), zustand in acc.items():
                ysl, xsl = zonen[seite][zname]
                sub = feld[:, ysl, xsl].reshape(feld.shape[0], -1)
                ok = np.isfinite(sub)
                cnt = ok.sum(axis=1)
                vals = np.where(ok, sub, 0.0)
                s1 = vals.sum(axis=1)
                s2 = (vals * vals).sum(axis=1)
                if zustand[1] is None:
                    zustand[0], zustand[1], zustand[2] = cnt, s1, s2
                else:
                    zustand[0] = zustand[0] + cnt
                    zustand[1] = zustand[1] + s1
                    zustand[2] = zustand[2] + s2
        for seite, zdict in zonen.items():
            for zname, yx in zdict.items():
                if yx is None:
                    seiten_aus[seite].setdefault(zname, None)
                    continue
                cnt, s1, s2 = acc[(seite, zname)]
                with np.errstate(all="ignore"):
                    mittel = np.where(cnt > 0, s1 / cnt, np.nan)
                    varianz = np.where(cnt > 0, np.maximum(0.0, s2 / cnt - mittel * mittel), np.nan)
                    std = np.sqrt(varianz)
                seiten_aus[seite].setdefault(zname, {})[vname] = {
                    "z_achse": zdim,
                    "mittel": [round(float(x), 4) if np.isfinite(x) else None for x in mittel],
                    "std": [round(float(x), 4) if np.isfinite(x) else None for x in std],
                }

    return {
        "rolle": "boundary_and_buffer_diagnostics_not_core_result",
        "hinweis": "Rand- und Pufferdiagnose (Option R1), kein Modellergebnis des Auswertekerns; über alle Ausgabezeiten der Datei gemittelt",
        "rand_breite_m": round(2.0 * dx_m, 6),
        "z_achsen_m": achsen_aus,
        "seiten": seiten_aus,
    }


def _schreibe_und_pruefe(quelle: Path, ziel_tmp: Path, slices: dict[str, slice],
                         zeit_indizes: list[int] | None = None) -> None:
    """Schreibt die zugeschnittene NetCDF4-classic-Datei zeitschrittweise und prüft sie gegen die Quelle."""
    from netCDF4 import Dataset

    with Dataset(quelle, "r") as src, Dataset(ziel_tmp, "w", format="NETCDF4_CLASSIC") as dst:
        for attr in src.ncattrs():
            dst.setncattr(attr, src.getncattr(attr))
        dst.setncattr("klimacheck_cropped", "netcdf4_classic_zlib4")

        for dname, dim in src.dimensions.items():
            if dname == "time" or dim.isunlimited():
                dst.createDimension(dname, None)
            else:
                sl = slices.get(dname, slice(None))
                start, stop, _ = sl.indices(len(dim))
                dst.createDimension(dname, stop - start)

        for vname, svar in src.variables.items():
            hat_fill = "_FillValue" in svar.ncattrs()
            fill = svar.getncattr("_FillValue") if hat_fill else None
            komprimieren = svar.ndim >= 1 and np.issubdtype(svar.dtype, np.number)
            kwargs = {"zlib": True, "complevel": ZLIB_STUFE, "shuffle": True} if komprimieren else {}
            if hat_fill:
                kwargs["fill_value"] = fill
            dvar = dst.createVariable(vname, svar.datatype, svar.dimensions, **kwargs)
            dvar.set_auto_maskandscale(False)
            svar.set_auto_maskandscale(False)
            for attr in svar.ncattrs():
                if attr != "_FillValue":
                    dvar.setncattr(attr, svar.getncattr(attr))

            dim_slices = tuple(slices.get(d, slice(None)) for d in svar.dimensions)
            if svar.ndim == 0:
                dvar[...] = svar[...]
            elif svar.dimensions[0] == "time":
                rest = dim_slices[1:]
                indizes = list(range(svar.shape[0])) if zeit_indizes is None else zeit_indizes
                for out_t, src_t in enumerate(indizes):
                    dvar[(out_t,) + tuple(slice(None) for _ in rest)] = svar[(src_t,) + rest]
            else:
                dvar[...] = svar[dim_slices]

    # Verbindliche Rückleseprüfung vor jedem Löschen/Ersetzen der Rohdatei:
    with Dataset(quelle, "r") as src, Dataset(ziel_tmp, "r") as dst:
        if dst.data_model != "NETCDF4_CLASSIC":
            raise RuntimeError(f"{ziel_tmp.name}: unerwartetes Datenmodell {dst.data_model!r}")
        if set(dst.variables) != set(src.variables):
            raise RuntimeError(f"{ziel_tmp.name}: Variablenliste weicht von Quelle ab")
        for vname, svar in src.variables.items():
            svar.set_auto_maskandscale(False)
            dvar = dst.variables[vname]
            dvar.set_auto_maskandscale(False)
            dim_slices = tuple(slices.get(d, slice(None)) for d in svar.dimensions)
            erw_form = tuple(
                (len(zeit_indizes) if d == "time" and zeit_indizes is not None else len(range(*sl.indices(n))))
                for d, sl, n in zip(svar.dimensions, dim_slices, svar.shape)
            )
            if dvar.shape != erw_form:
                raise RuntimeError(f"{vname}: Form {dvar.shape} statt {erw_form}")
            if svar.ndim == 0 or not all(dvar.shape):
                continue
            if svar.dimensions[0] == "time":
                indizes = list(range(svar.shape[0])) if zeit_indizes is None else zeit_indizes
                for out_t in sorted({0, len(indizes) - 1}):
                    src_t = indizes[out_t]
                    a = np.asarray(svar[(src_t,) + dim_slices[1:]])
                    b = np.asarray(dvar[out_t])
                    if not np.array_equal(a, b, equal_nan=np.issubdtype(a.dtype, np.floating)):
                        raise RuntimeError(f"{vname}[{out_t}]: Werteabweichung nach Zuschnitt")
            else:
                a = np.asarray(svar[dim_slices])
                b = np.asarray(dvar[:])
                if not np.array_equal(a, b, equal_nan=np.issubdtype(a.dtype, np.floating)):
                    raise RuntimeError(f"{vname}: Koordinaten-/Werteabweichung nach Zuschnitt")


def zuschneiden(
    job: Path,
    fall: str | None = None,
    *,
    ziel_ordner: Path | None = None,
    volle_hoehe: bool | None = None,
    volle_domain: bool | None = None,
) -> dict:
    """Schneidet alle Gitterausgaben (3D, XY, Masken) eines fertigen Falls zu und schreibt ``<fall>_ausgabe.json``.

    Ist ``ziel_ordner`` gesetzt, bleiben die Originaldateien in ``job/OUTPUT`` unberührt und die zugeschnittenen
    Dateien samt Manifest entstehen in ``ziel_ordner`` (für Trockentests und Vorher/Nachher-Messungen).
    Ohne ``ziel_ordner`` wird jede Rohdatei erst dann atomar ersetzt, wenn ihre zugeschnittene Datei geprüft ist;
    das Manifest wird nach jeder Datei atomar fortgeschrieben.
    """
    from netCDF4 import Dataset

    job = Path(job).resolve()
    fall = fall or job.name
    einst = _fall_einstellungen(job, fall)
    if volle_domain is not None:
        einst["volle_domain"] = bool(volle_domain)
    if volle_hoehe is not None:
        einst["volle_hoehe"] = bool(volle_hoehe) or einst["volle_domain"]
    elif einst["volle_domain"]:
        einst["volle_hoehe"] = True
    z_top = None if einst["volle_hoehe"] else round(einst["relief_m"] + HOEHE_FAKTOR * einst["h_max_m"], 6)
    einst["z_top_save_m"] = z_top

    kern_pfad = job / f"{fall}_kern.npy"
    kern_sha_vorher = sha256(kern_pfad)
    kern = np.load(kern_pfad, allow_pickle=False)
    fenster = _horizontalfenster(kern, einst["dx_m"], einst["volle_domain"])

    out_src = job / "OUTPUT"
    if not out_src.is_dir():
        raise FileNotFoundError(f"{out_src} fehlt")
    ziel_basis = Path(ziel_ordner).resolve() if ziel_ordner else job
    out_dst = ziel_basis / "OUTPUT"
    out_dst.mkdir(parents=True, exist_ok=True)

    kandidaten = []
    for p in sorted(out_src.glob(f"{fall}_*.nc")):
        erkannt = _datei_art(fall, p.name)
        if erkannt is not None and p.is_file():
            kandidaten.append((p, *erkannt))

    vorhandenes = manifest_laden(ziel_basis, fall) or {}
    dateien_manifest: dict[str, dict] = dict(vorhandenes.get("dateien") or {})
    bytes_vorher_gesamt = 0
    bytes_nachher_gesamt = 0

    for quelle, art, zyklus in kandidaten:
        rel = f"OUTPUT/{quelle.name}"
        vorher_bytes = quelle.stat().st_size
        vorher_sha = sha256(quelle)
        # Bereits zugeschnittene Datei bei erneutem Aufruf nicht doppelt verarbeiten:
        alt = dateien_manifest.get(rel)
        if ziel_ordner is None and alt and alt.get("sha256") == vorher_sha:
            bytes_vorher_gesamt += int(alt.get("bytes_vorher", vorher_bytes))
            bytes_nachher_gesamt += vorher_bytes
            continue

        nur_wandeln = art in NUR_WANDELN
        with Dataset(quelle, "r") as nc:
            zeit_indizes = _gueltige_zeitindizes(nc)
            if "time" in nc.variables and zeit_indizes is not None:
                roh_zeiten = np.asarray(np.ma.getdata(nc.variables["time"][:]), dtype=float)
                zeiten = [float(roh_zeiten[i]) for i in zeit_indizes]
            else:
                zeiten = []
            if nur_wandeln:
                groessen = [n for n, v in nc.variables.items() if "time" in v.dimensions and n != "time"]
                slices, achsen_indizes, koordinaten_m, inswdir_max, rand = {}, {}, {}, None, None
            else:
                slices, achsen_indizes = _achsen_slices(nc, fenster, z_top if art in ("3d", "av_3d") else None)
                groessen = [n for n, v in nc.variables.items() if v.ndim >= 3 and "time" in v.dimensions]
                koordinaten_m = {
                    ax: [round(float(nc.variables[ax][slices[ax]][0]), 4),
                         round(float(nc.variables[ax][slices[ax]][-1]), 4)]
                    for ax in (*X_ACHSEN, *Y_ACHSEN, *ATMOS_Z_ACHSEN, "zs_3d", "zlad")
                    if ax in nc.variables and len(nc.variables[ax][slices.get(ax, slice(None))]) > 0
                }
                inswdir_max = _inswdir_max(nc, zeit_indizes)
                rand = None if einst["volle_domain"] else _rand_diagnose(
                    nc, art, fenster, einst["dx_m"], slices, zeit_indizes
                )

        ziel_datei = out_dst / quelle.name
        ziel_tmp = out_dst / f".{quelle.name}.zuschnitt.tmp"
        try:
            _schreibe_und_pruefe(quelle, ziel_tmp, slices, zeit_indizes)
            ziel_tmp.replace(ziel_datei)
        except Exception:
            ziel_tmp.unlink(missing_ok=True)
            raise

        nachher_bytes = ziel_datei.stat().st_size
        nachher_sha = sha256(ziel_datei)
        bytes_vorher_gesamt += vorher_bytes
        bytes_nachher_gesamt += nachher_bytes

        eintrag = {
            "art": art,
            "zyklus": zyklus,
            "zeitmittel": art.startswith("av_"),
            "format": "NETCDF4_CLASSIC",
            "komprimierung": {"zlib": True, "stufe": ZLIB_STUFE, "shuffle": True},
            "groessen": groessen,
            "zeiten_s": zeiten,
            "zugeschnitten": not nur_wandeln,
            "ausschnitt": None if nur_wandeln else {
                "x": achsen_indizes.get("x") or achsen_indizes.get("xu"),
                "y": achsen_indizes.get("y") or achsen_indizes.get("yv"),
                "achsen": achsen_indizes,
                "koordinaten_bereich_m": koordinaten_m,
                "kern_relativ": fenster["kern_im_ausschnitt"],
            },
            "hoehengrenze_m": z_top if art in ("3d", "av_3d") else None,
            "bytes_vorher": vorher_bytes,
            "bytes_nachher": nachher_bytes,
            "sha256_vorher": vorher_sha,
            "sha256": nachher_sha,
        }
        if inswdir_max is not None:
            eintrag["rtm_rad_inswdir_up_max_w_m2"] = inswdir_max
        if rand is not None:
            eintrag["rand_diagnose"] = rand
        dateien_manifest[rel] = eintrag

        manifest = {
            "schema_version": SCHEMA_VERSION,
            "fall": fall,
            "erstellt_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "dx_m": einst["dx_m"],
            "h_max_m": einst["h_max_m"],
            "relief_m": einst["relief_m"],
            "z_top_save_m": z_top,
            "volle_hoehe": einst["volle_hoehe"],
            "volle_domain": einst["volle_domain"],
            "kernmaske": {"pfad": f"{fall}_kern.npy", "sha256": kern_sha_vorher, "unveraendert": True},
            "fenster": fenster,
            "bytes_vorher_gesamt": bytes_vorher_gesamt,
            "bytes_nachher_gesamt": bytes_nachher_gesamt,
            "dateien": dict(sorted(dateien_manifest.items())),
        }
        mp = manifest_pfad(ziel_basis, fall)
        mp_tmp = mp.with_name(f".{mp.name}.tmp")
        mp_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        mp_tmp.replace(mp)

    if sha256(kern_pfad) != kern_sha_vorher:
        raise RuntimeError("Kernmaske wurde unerwartet verändert")

    if not kandidaten:
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "fall": fall,
            "erstellt_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "dx_m": einst["dx_m"],
            "h_max_m": einst["h_max_m"],
            "relief_m": einst["relief_m"],
            "z_top_save_m": z_top,
            "volle_hoehe": einst["volle_hoehe"],
            "volle_domain": einst["volle_domain"],
            "kernmaske": {"pfad": f"{fall}_kern.npy", "sha256": kern_sha_vorher, "unveraendert": True},
            "fenster": fenster,
            "bytes_vorher_gesamt": 0,
            "bytes_nachher_gesamt": 0,
            "dateien": dateien_manifest,
        }
        mp = manifest_pfad(ziel_basis, fall)
        mp_tmp = mp.with_name(f".{mp.name}.tmp")
        mp_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        mp_tmp.replace(mp)
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PALM-Ausgaben eines Falls auf Kern + Rahmen zuschneiden und komprimieren.")
    ap.add_argument("job", type=Path, help="Jobordner (<KC_JOBS>/<fall>)")
    ap.add_argument("--fall", help="Fallkennung (Vorgabe: Name des Jobordners)")
    ap.add_argument("--ziel-ordner", type=Path,
                    help="Zugeschnittene Dateien und Manifest in diesen Ordner schreiben (Original bleibt unberührt)")
    ap.add_argument("--volle-hoehe", action="store_true", help="Kein vertikaler Höhenschnitt (wie Expertenmodus)")
    ap.add_argument("--volle-domain", action="store_true", help="Volle Rechendomain behalten, nur komprimieren")
    a = ap.parse_args(argv)
    m = zuschneiden(
        a.job, a.fall, ziel_ordner=a.ziel_ordner,
        volle_hoehe=True if a.volle_hoehe else None,
        volle_domain=True if a.volle_domain else None,
    )
    vor, nach = m["bytes_vorher_gesamt"], m["bytes_nachher_gesamt"]
    anteil = (100.0 * nach / vor) if vor else 0.0
    print(f"{m['fall']}: {len(m['dateien'])} Dateien, {vor / 2**20:.1f} MiB -> {nach / 2**20:.1f} MiB ({anteil:.1f} %)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
