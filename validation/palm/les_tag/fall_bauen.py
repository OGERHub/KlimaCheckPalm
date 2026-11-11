#!/usr/bin/env python3
"""Ersten LES-Tagesfall auf der eingefrorenen Legacy-Szene bauen.

Nimmt den statischen Treiber der bisherigen Läufe (100 x 100 m bei 1 m, aus
legacy/klimacheck-v0.8 über schulhof_synthetisch.py --legacy), legt homogene
Puffer (kurzer Rasen) nach Windrichtung an und schreibt in einen neuen
PALM-Job-Ordner:

  INPUT/<fall>_static   gepufferter statischer Treiber
  INPUT/<fall>_p3d      Namelist (Offline-Nesting, STG, LSM/USM/PCM/RTM/BIO)
  <fall>.yaml           Konfiguration für PALM-meteo (synthetic)
  <fall>_kern.npy       Kernmaske (True = Originalhof) für Auswertung und GUI

Aufruf (in einer Umgebung mit netCDF4, z. B. der PALM-meteo-venv):
  python3 fall_bauen.py --quelle ~/dev/_palm_runs/JOBS/kc_les_0721/INPUT/kc_les_0721_static \
                        --jobs ~/dev/_palm_runs/JOBS --fall kc_tag_p1 --stufe 1

Danach:  pmeteo -c <jobs>/<fall>/<fall>.yaml
         palmrun -c gfortran_default -r <fall> -a "d3#" -X 8 -v -z
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core.antrieb import SimpleForcing, synthetic_yaml  # noqa: E402
from klimacheck_core.domain import _seiten, vertikales_gitter  # noqa: E402

# Pufferstufen in Vielfachen von h_max: (luv, lee, seite), Abschnitt 8.6 der Notiz
STUFEN = {1: (1.0, 1.0, 0.5), 2: (2.0, 3.0, 1.0), 3: (5.0, 10.0, 2.5)}
RASEN = dict(vegetation_type=3, soil_type=2)          # wie Legacy-Zuordnung (short grass)
EPSG = 25832                                          # ETRS89 / UTM 32N (Köln), nur Verortung
# FFT-Rundung (PAC0203) ist abgeschaltet: Gemessen in kc_tag_p1 kostet der Primfaktor 17
# (ny = 119) rund 20 s von 1144 s (2 %); die Rundung auf 136 Punkte kostete 13 % mehr Zellen.
FFT_RUNDUNG = False
VIELFACHES = 8                                        # nx+1, ny+1, nz teilbar für 8 Kerne


def fft_guenstig(n: int) -> bool:
    """True, wenn n nur aus 2, 3, 5, 7 und höchstens je einmal 11 und 13 besteht (PALM-Doku PAC0203)."""
    for p in (2, 3, 5, 7):
        while n % p == 0:
            n //= p
    for p in (11, 13):
        if n % p == 0:
            n //= p
    return n == 1


def puffer_static(quelle: str, ziel: str, richtung: float, luv: float, lee: float, seite: float):
    """Statischen Treiber mit homogenen Puffern umgeben (Zellen = Meter / dx)."""
    src = Dataset(quelle)
    dx = float(src["x"][1] - src["x"][0])
    rolle = _seiten(richtung)
    m = {"luv": luv, "lee": lee, "seite": seite}
    n = {k: int(round(m[r] / dx)) for k, r in rolle.items()}
    ny0, nx0 = len(src["y"]), len(src["x"])
    # Gesamtzahl je Richtung auf ein Vielfaches von VIELFACHES aufrunden (Zerlegung auf 8 Kerne);
    # Rest auf die Lee-Seite, sonst auf die Seitenpuffer verteilen
    # und so, dass die FFT-Länge (bei nicht-zyklischen Rändern Punktzahl - 1, fft_xy_mod.f90)
    # nur die Primfaktoren 2, 3, 5, 7 und höchstens je einmal 11 und 13 enthält (PAC0203)
    for a, b, n0 in (("west", "ost", nx0), ("sued", "nord", ny0)):
        gesamt = n0 + n[a] + n[b]
        punkte = gesamt
        while punkte % VIELFACHES or (FFT_RUNDUNG and not fft_guenstig(punkte - 1)):
            punkte += 1
        rest = punkte - gesamt
        if rolle[a] == "lee" or rolle[b] == "lee":
            n[a if rolle[a] == "lee" else b] += rest
        else:
            n[a] += rest // 2; n[b] += rest - rest // 2
    # netCDF: y aufsteigend = Süd -> Nord, x aufsteigend = West -> Ost
    py, px = (n["sued"], n["nord"]), (n["west"], n["ost"])
    ny, nx = ny0 + sum(py), nx0 + sum(px)
    dst = Dataset(ziel, "w", format="NETCDF4")
    for a in src.ncattrs():
        dst.setncattr(a, src.getncattr(a))
    # Verortung nur für PALM-meteo (verlangt Variable crs); Lage = origin_lat/lon der Szene
    from pyproj import Transformer
    lat = float(getattr(src, "origin_lat", 50.94)); lon = float(getattr(src, "origin_lon", 6.96))
    ox, oy = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True).transform(lon, lat)
    dst.origin_x = float(ox) - n["west"] * dx
    dst.origin_y = float(oy) - n["sued"] * dx
    for d, dim in src.dimensions.items():
        dst.createDimension(d, {"x": nx, "y": ny}.get(d, len(dim)))
    for name, v in src.variables.items():
        fill = getattr(v, "_FillValue", None)
        w = dst.createVariable(name, v.dtype, v.dimensions, fill_value=fill)
        for a in v.ncattrs():
            if a != "_FillValue":
                w.setncattr(a, v.getncattr(a))
        if name == "x":
            w[:] = (np.arange(nx) + 0.5) * dx; continue
        if name == "y":
            w[:] = (np.arange(ny) + 0.5) * dx; continue
        daten = v[:]
        if v.dimensions[-2:] != ("y", "x"):
            w[:] = daten; continue
        pad = [(0, 0)] * (daten.ndim - 2) + [py, px]
        if name == "zt":
            wert = 0.0
        elif name in RASEN:
            wert = RASEN[name]
        elif name == "surface_fraction":
            roh = np.ma.filled(daten, fill)
            neu = np.pad(roh, pad, constant_values=0.0)
            kern = np.zeros((ny, nx), bool); kern[py[0]:py[0] + ny0, px[0]:px[0] + nx0] = True
            neu[0][~kern] = 1.0                          # Vegetation
            w[:] = neu; continue
        else:
            wert = fill
        w[:] = np.pad(np.ma.filled(daten, fill), pad, constant_values=wert)
    if "crs" not in src.variables:
        c = dst.createVariable("crs", "i4")
        # Alle Attribute, die PALM liest (netcdf_data_input_mod.f90, Zeile 1004 ff.);
        # Werte = Definition UTM Zone 32N auf GRS80 (EPSG:25832)
        c.long_name = "coordinate reference system"
        c.epsg_code = f"EPSG:{EPSG}"
        c.grid_mapping_name = "transverse_mercator"
        c.units = "m"
        c.false_easting = 500000.0
        c.false_northing = 0.0
        c.latitude_of_projection_origin = 0.0
        c.longitude_of_central_meridian = 9.0
        c.longitude_of_prime_meridian = 0.0
        c.scale_factor_at_central_meridian = 0.9996
        c.semi_major_axis = 6378137.0
        c.inverse_flattening = 298.257222101
    src.close(); dst.close()
    kern = np.zeros((ny, nx), bool); kern[py[0]:py[0] + ny0, px[0]:px[0] + nx0] = True
    return nx, ny, dx, kern, {"rollen": rolle, "zellen": n}


def hmax_static(pfad: str) -> float:
    d = Dataset(pfad)
    h = float(np.ma.max(d["buildings_2d"][:])) if "buildings_2d" in d.variables else 0.0
    if "lad" in d.variables:
        lad = np.ma.filled(d["lad"][:], 0.0)
        hat = np.where((lad > 0).any(axis=(1, 2)))[0]
        if hat.size:
            h = max(h, float(d["zlad"][hat.max()]) + 0.5 * float(d["zlad"][1] - d["zlad"][0]))
    d.close()
    return h


P3D = """&initialization_parameters
    nx = {nxm}, ny = {nym}, nz = {nz},
    dx = {dx}, dy = {dx}, dz = {dz},
    dz_stretch_level = {lev}, dz_stretch_factor = {fak}, dz_max = {dzmax},
    fft_method           = 'fftw',
    humidity             = .T.,
    initializing_actions = 'read_from_file',
    origin_date_time     = '{origin} +00',
    turbulence_closure   = '1.5-order',
    rayleigh_damping_factor = 0.01,
    spinup_time          = 86400.0,
    spinup_pt_mean       = {pt_mean:.2f},
    spinup_pt_amplitude  = {pt_amp:.2f},
    data_output_during_spinup = .F.,
    topography           = 'read_from_file',
    longitude            = {lon}, latitude = {lat},
 /
 &runtime_parameters
    end_time            = {end_time:.1f},
    create_disturbances = .T.,
    dt_run_control      = 60.0,
    dt_dots             = 60.0,
    dt_data_output      = 1800.0,
    dt_data_output_av   = 1800.0, averaging_interval = 1800.0, dt_averaging_input = 10.0,
    dt_dopr             = 1800.0, averaging_interval_pr = 1800.0,
    data_output_pr      = '#u', '#v', 'w', '#theta', '#q', 'e',
    section_xy          = 1, 2,
    data_output         = 'u_xy', 'v_xy', 'w_xy', 'theta_xy', 'q_xy',
                          'theta_xy_av', 'u_xy_av', 'v_xy_av',
                          'tsurf*_xy', 'shf*_xy', 'qsws*_xy', 'rad_net*_xy',
                          'bio_mrt*_xy', 'bio_utci*_xy', 'bio_perct*_xy',
                          'bio_mrt*_xy_av', 'bio_utci*_xy_av',
 /
 &nesting_offl_parameters
 /
 &stg_par
 /
 &radiation_parameters
    radiation_scheme     = 'clear-sky',
    dt_radiation         = 60.0,
    surface_reflections  = .T.,
    localized_raytracing = .T.,
    nrefsteps            = 3,
 /
 &land_surface_parameters
    constant_roughness     = .T.,
    aero_resist_kray       = .T.,
    conserve_water_content = .T.,
 /
 &urban_surface_parameters
 /
 &plant_canopy_parameters
    canopy_mode       = 'read_from_file',
    canopy_drag_coeff = 0.3,
 /
 &biometeorology_parameters
    thermal_comfort = .T.,
 /
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quelle", required=True)
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--fall", default="kc_tag_p1")
    ap.add_argument("--stufe", type=int, default=1, choices=sorted(STUFEN))
    ap.add_argument("--tag", default="2026-07-20")
    ap.add_argument("--von", type=int, default=8, help="LES-Beginn, Ortszeit")
    ap.add_argument("--bis", type=int, default=18, help="LES-Ende, Ortszeit")
    ap.add_argument("--utc-versatz", type=int, default=2, help="MESZ = 2")
    ap.add_argument("--ohne-winddamp", action="store_true")
    a = ap.parse_args()

    f = SimpleForcing()                                   # Vorgabe heißer Tag
    hm = hmax_static(a.quelle)
    gitter = vertikales_gitter(hm, nz_vielfaches=VIELFACHES)
    luv, lee, seite = (k * hm for k in STUFEN[a.stufe])
    job = Path(a.jobs).expanduser() / a.fall
    (job / "INPUT").mkdir(parents=True, exist_ok=True)
    nx, ny, dx, kern, info = puffer_static(a.quelle, str(job / "INPUT" / f"{a.fall}_static"),
                                           f.richtung, luv, lee, seite)
    np.save(job / f"{a.fall}_kern.npy", kern)

    tag = datetime.fromisoformat(a.tag)
    yaml = synthetic_yaml(f, a.fall, str(Path(a.jobs).expanduser()), tag, a.von, a.bis,
                          gitter=gitter, utc_versatz=a.utc_versatz, winddamp=not a.ohne_winddamp)
    yaml = yaml.replace("domain:\n", f"domain:\n    proj_palm: 'EPSG:{EPSG}'\n", 1)
    (job / f"{a.fall}.yaml").write_text(yaml)

    src = Dataset(a.quelle)
    lon = float(getattr(src, "origin_lon", 6.96)); lat = float(getattr(src, "origin_lat", 50.94))
    src.close()
    origin = (tag.replace(hour=a.von - a.utc_versatz)).strftime("%Y-%m-%d %H:%M:%S")
    p3d = P3D.format(nxm=nx - 1, nym=ny - 1, nz=gitter["nz"], dx=dx, dz=gitter["dz"],
                     lev=gitter["dz_stretch_level"], fak=gitter["dz_stretch_factor"],
                     dzmax=gitter["dz_max"], origin=origin,
                     pt_mean=(f.t_min + f.t_max) / 2 + 273.15, pt_amp=(f.t_max - f.t_min) / 2,
                     lon=lon, lat=lat, end_time=(a.bis - a.von) * 3600.0)
    (job / "INPUT" / f"{a.fall}_p3d").write_text(p3d)

    print(f"Fall {a.fall} in {job}")
    print(f"  h_max {hm:.1f} m; Puffer luv/lee/seite {luv:.0f}/{lee:.0f}/{seite:.0f} m {info['rollen']}")
    print(f"  Gitter {nx} x {ny} x {gitter['nz']}, fein bis {gitter['fein_bis']} m, Oberrand {gitter['oberrand']:.1f} m")
    print(f"  LES {a.von}-{a.bis} Uhr Ortszeit, origin {origin} UTC, Spinup 24 h")


if __name__ == "__main__":
    main()
