#!/usr/bin/env python3
"""PALM-Fall bauen (LES-Tagesgang oder Oberflächenmodus): Standortpaket oder Legacy-Treiber -> PALM-Job.

Vor jedem Modellbau wird <fall>_rezept.json als vollständige Eingabe eingefroren.
--nur-rezept bereitet ausschließlich diesen Stand vor; --rezept DATEI baut daraus.
Das spätere <fall>_fall.json ist Bauprotokoll mit Rezeptbezug (spec/fallrezept.md).

Normalerweise rufen Weboberfläche und Batch (web/klimacheck_web/batch.py) dieses Skript auf; der
vollständige Befehl steht im batch.log. Zwei Quellen für die Szene:

  --paket   Standortpaket (spec/standortpaket.md), meist <KC_DATEN>/projekte/<projekt>/paket
            (site/projekt.sh <projekt> basis). Das
            dynamische Gebiet (dynamik_ausdehnung) wird ausgeschnitten, mit
            core.domain.mit_puffer gepuffert und mit core.palm_treiber geschrieben.
  --quelle  statischer Treiber 100 x 100 m bei 1 m aus legacy/klimacheck-v0.8
            (schulhof_synthetisch.py --legacy); nur für die Läufe vom 10./11.11.2026
            (kc_tag_p1, kc_tag_v1/v2, Jobordner am 14.11.2026 gelöscht).

Antrieb: Meteo-Profil (--antrieb, sonst heißer Tag) oder gemessene Reihe (--antrieb-reihe, dazu
<fall>_strahlung.json für strahlung_einfuegen.py). Wasser braucht eine Temperatur (--wasser-temperatur,
Messreihe, Meteo-Profil wasser_t, Standortwert wasser_t im Paket, sonst Annahme nach Jahreszeit:
klimacheck_core.antrieb.wasser_annahme). Mindestwind bei --antrieb-reihe (DECISIONS W1 mit Ergänzung
F1–F3 vom 23.12.2026), wie in der Oberfläche genau einmal beim Anlegen des Rezepts: Wind = max(wind_gemessen,
wind_min) für alle Stunden der Reihe, immer aus wind_gemessen; wind_min aus --wind-min (0 bis 10 m/s, nur
Oberflächenrechnung und RANS) oder der Vorgabe der Rechenart (Oberfläche 0,5, RANS 2 m/s). LES rechnet immer mit
dem gemessenen Wind (leer oder 0; über 0 Meldung msg.case_recipe.wind_min_not_for_les). Die angehobene Reihe ist
die Kopie <fall>_antrieb_reihe.json (Kopf: wind_min, wind_min_herkunft, wind_angehoben), die Zahl steht im
Rezept; die Quelldatei bleibt unverändert. Mit --rezept liest der Fallbau nur diese Kopie und hebt nichts an.
fall.json antrieb_reihe nennt wind_min, wind_min_herkunft und wind_angehoben aus dem Kopf der Kopie.

In beiden Fällen: homogene Puffer (kurzer Rasen) nach Windrichtung, Punktzahl je
Richtung auf ein Vielfaches von 8, und in einen neuen PALM-Job-Ordner:

  INPUT/<fall>_static   gepufferter statischer Treiber
  INPUT/<fall>_p3d      Namelist (Offline-Nesting, STG, LSM/USM/PCM/RTM/BIO)
  <fall>.yaml           Konfiguration für PALM-meteo (synthetic)
  <fall>_kern.npy       Kernmaske (True = Hof), PALM-Orientierung (Zeile 0 = Süden)
  <fall>_paketstand/    Kopie der Textdateien des Standortpakets (paket, rezept, bericht, materialien, pflanzen)
  <fall>_fall.json      Zusammenfassung (Quelle, Puffer, Gitter, Treiberbericht)
  USER_CODE/            nur LES: synthetic_turbulence_generator_mod.f90 mit !GCC$ NOVECTOR und
                        nesting_offl_mod.f90 mit Eckpunkten des Randwinds
                        (klimacheck_core.palm_quelltext; braucht --palm-arbeit und --palmrun-optionen
                        oder die Startkonfiguration im Rezept, sonst palm_quelltext_offen in fall.json)

Aufruf (in einer Umgebung mit netCDF4 und pyproj, z. B. der PALM-meteo-venv;
für --paket zusätzlich rasterio und geopandas):
  python3 fall_bauen.py --paket <paketordner> --jobs ~/dev/_palm_runs/JOBS --fall kc_test --puffer 5 --sonne-ab 30
  python3 fall_bauen.py --paket <paketordner> --szenario plan.json --hmax 18 ... --fall kc_test_plan
  python3 fall_bauen.py --paket <paketordner> --modus oberflaeche ... --fall kc_test_ofl

Danach (nur LES):  pmeteo -c <jobs>/<fall>/<fall>.yaml   [strahlung_einfuegen.py bei Messreihe]
Dann:              palmrun -c gfortran_parallel -r <fall> -a "d3#" -X 8 -v -z
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from netCDF4 import Dataset
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core.antrieb import (ANTRIEB_FELDER, P0, SimpleForcing, reihe_als_simple, reihe_laden, wasser_annahme, wasser_tagesmittel,  # noqa: E402
                                     strahlung_reihe, synthetic_yaml, synthetic_yaml_reihe, theta_aus_t, vorlauf_luft,
                                     vorlauf_stunden, linearer_tagesgang, windprofil_namelist, wind_in_10m,
                                     antrieb_angabe, rechenbeginn, richtung_modellrahmen, lage_wgs84, strahlung_pruefen,
                                     richtung_grundsatz_pruefen)
from klimacheck_core.domain import SEITEN, puffer_gleichmaessig, puffer_stetig  # noqa: E402
from klimacheck_core.palm_treiber import gruendach_meldung, rauigkeit_meldung  # noqa: E402
from klimacheck_core.meldungen import Meldung, prozesszeile  # noqa: E402
from klimacheck_core.domain import (ausschneiden, h_max, mit_puffer, puffer_zellen,  # noqa: E402
                                    vertikales_gitter)

_WEB = str(Path(__file__).resolve().parents[3] / "web")


def T(schluessel: str, **params) -> str:
    """Ausgabe für fall_bauen.log über das Sprachmodul (cli.case_build.*): Sprache aus KC_SPRACHE, die der
    Webserver beim Start setzt (Sprache der startenden Person), sonst Deutsch."""
    if _WEB not in sys.path:
        sys.path.insert(0, _WEB)
    from klimacheck_web import sprachmodul
    return sprachmodul.text(schluessel, params, sprachmodul.kommandozeilensprache())


def _meldungstext(m: Meldung) -> str:
    if _WEB not in sys.path:
        sys.path.insert(0, _WEB)
    from klimacheck_web import sprachmodul
    return sprachmodul.meldungstext(m.code, m.params, sprachmodul.kommandozeilensprache())


def _rollen(rollen: dict) -> str:
    return ", ".join(T("cli.case_build.side_role", side=T(f"cli.case_build.side.{s}"), role=T(f"cli.case_build.role.{r}"))
                     for s, r in rollen.items())


# Pufferstufen in Vielfachen von h_max: (luv, lee, seite), Abschnitt 8.6 der Notiz. Nur noch für alte Rezepte mit
# stufe 1–3 und puffer None (Lesepfad, DECISIONS W3, creu 23.12.2026); neue Rezepte haben immer den Faktor.
STUFEN = {1: (1.0, 1.0, 0.5), 2: (2.0, 3.0, 1.0), 3: (5.0, 10.0, 2.5)}
RASEN = dict(vegetation_type=3, soil_type=2)          # wie Legacy-Zuordnung (short grass)
EPSG = 25832                                          # ETRS89 / UTM 32N (Köln), nur Verortung
# FFT-Rundung (PAC0203) ist abgeschaltet: Gemessen in kc_tag_p1 kostet der Primfaktor 17
# (ny = 119) rund 20 s von 1144 s (2 %); die Rundung auf 136 Punkte kostete 13 % mehr Zellen. Beim stetigen Puffer
# gilt zusätzlich die günstige FFT-Länge mit höchstens 6 % mehr Punkten je Achse (domain.fft_punkte,
# FFT_ZUSCHLAG_MAX, creu 24.12.2026); der stufige Puffer bleibt wie hier.
FFT_RUNDUNG = False
VIELFACHES = 8                                        # nx+1, ny+1, nz teilbar für 8 Kerne


# UTM Zone 32N: gleiche Projektion, verschiedene Ellipsoide. 25832 = ETRS89 (GRS80, Köln, Länderdaten),
# 32632 = WGS 84 (Georeferenz der ENVI-met-INX, z. B. Steinmühle ohne Lageeinpassung).
UTM32_INVERSE_ABPLATTUNG = {25832: 298.257222101, 32632: 298.257223563}


def crs_variable(nc: Dataset, epsg: int = EPSG) -> None:
    """Variable crs mit allen Attributen, die PALM liest (netcdf_data_input_mod.f90, Zeile 1004 ff.).

    Werte = Definition UTM Zone 32N auf GRS80 (EPSG:25832) bzw. WGS 84 (EPSG:32632). PALM-meteo
    verlangt die Variable.
    """
    if epsg not in UTM32_INVERSE_ABPLATTUNG:
        raise ValueError(f"crs-Attribute nur für EPSG:{sorted(UTM32_INVERSE_ABPLATTUNG)} hinterlegt, nicht für EPSG:{epsg}")
    c = nc.createVariable("crs", "i4")
    c.long_name = "coordinate reference system"
    c.epsg_code = f"EPSG:{epsg}"
    c.grid_mapping_name = "transverse_mercator"
    c.units = "m"
    c.false_easting = 500000.0
    c.false_northing = 0.0
    c.latitude_of_projection_origin = 0.0
    c.longitude_of_central_meridian = 9.0
    c.longitude_of_prime_meridian = 0.0
    c.scale_factor_at_central_meridian = 0.9996
    c.semi_major_axis = 6378137.0
    c.inverse_flattening = UTM32_INVERSE_ABPLATTUNG[epsg]


def puffer_static(quelle: str, ziel: str, richtung: float, luv: float, lee: float, seite: float,
                  stetig: dict | None = None, zellen: dict | None = None):
    """Statischen Treiber mit homogenen Puffern umgeben (Zellen = Meter / dx).

    stetig: Breiten je Seite aus dem Wind (domain.puffer_stetig, DECISIONS W3); zellen: schon bestimmte Zellen je Seite
    (FFT-Anpassung, domain.fft_zellen); sonst Luv/Lee/Seite nach richtung."""
    src = Dataset(quelle)
    dx = float(src["x"][1] - src["x"][0])
    ny0, nx0 = len(src["y"]), len(src["x"])
    if zellen is not None:
        n, rolle = dict(zellen), None
    elif stetig is None:
        n, rolle = puffer_zellen((ny0, nx0), dx, richtung, luv, lee, seite, VIELFACHES, FFT_RUNDUNG)
    else:
        from klimacheck_core.domain import puffer_zellen_stetig
        n = puffer_zellen_stetig((ny0, nx0), dx, stetig["breite_m"], stetig["A"], VIELFACHES, FFT_RUNDUNG)
        rolle = None
    # netCDF: y aufsteigend = Süd -> Nord, x aufsteigend = West -> Ost
    py, px = (n["sued"], n["nord"]), (n["west"], n["ost"])
    ny, nx = ny0 + sum(py), nx0 + sum(px)
    dst = Dataset(ziel, "w", format="NETCDF4")
    for a in src.ncattrs():
        dst.setncattr(a, src.getncattr(a))
    # Verortung nur für PALM-meteo (verlangt Variable crs); Lage = origin_lat/lon der Szene
    lat = float(getattr(src, "origin_lat", 50.94)); lon = float(getattr(src, "origin_lon", 6.96))
    ox, oy = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True).transform(lon, lat)
    dst.origin_x = float(ox) - n["west"] * dx
    dst.origin_y = float(oy) - n["sued"] * dx
    # origin_lat/lon an dieselbe neue Ecke wie origin_x/y (Projektleiter 22.12.2026, C2; nur Legacy-Pfad --quelle)
    lon_neu, lat_neu = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True).transform(dst.origin_x, dst.origin_y)
    dst.origin_lat, dst.origin_lon = float(lat_neu), float(lon_neu)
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
        crs_variable(dst)
    src.close(); dst.close()
    kern = np.zeros((ny, nx), bool); kern[py[0]:py[0] + ny0, px[0]:px[0] + nx0] = True
    # neue Ecke zurück, dieselben origin_lat/lon wie in der Datei (Nachauftrag 22.12.2026, K4): Namelist, fall.json
    # und Static stimmen überein
    return nx, ny, dx, kern, {"rollen": rolle, "zellen": n}, float(lat_neu), float(lon_neu)


def windregel_angabe(a, reihenkopf: dict | None) -> dict:
    """Angewandte Wind- und Pufferregel für fall.json, Laufmappe und Bericht (DECISIONS W2/W3, creu 23.12.2026).

    richtung_grund bei fester Richtung: idealtag, reihe_ohne_richtung, richtung_vorgegeben (--richtung), rechenart
    (Oberfläche, RANS), rezept_ohne_angabe (LES-Rezept mit fix/stufig: Rezepte vor W2/W3, ohne die Felder)."""
    grund = None
    if a.richtung_regel == "fix":
        if a.modus != "les":
            grund = "rechenart"
        elif a.puffer_regel == "stetig":
            herkunft = None if reihenkopf is None else reihenkopf.get("richtung_herkunft")
            grund = ("idealtag" if reihenkopf is None else "richtung_vorgegeben" if herkunft == "--richtung"
                     else "richtung_im_fall" if herkunft == "im Fall vorgegeben"
                     else "windstille" if reihenkopf.get("richtung") is None else "reihe_ohne_richtung")
        else:
            grund = "rezept_ohne_angabe"
    aus = {"richtung_regel": a.richtung_regel, "richtung_grund": grund, "puffer_regel": a.puffer_regel,
           "puffer_zusatz": None}
    if reihenkopf is not None and reihenkopf.get("richtung_fall_vermerk") is not None:
        aus["richtung_fall_vermerk"] = reihenkopf["richtung_fall_vermerk"]
    return aus


def hmax_static(pfad: str) -> float:
    d = Dataset(pfad)
    h = float(np.ma.filled(np.ma.max(d["buildings_2d"][:]), 0.0)) if "buildings_2d" in d.variables else 0.0
    if "buildings_3d" in d.variables:
        belegt = np.ma.filled(d["buildings_3d"][:], 0) == 1
        hat = np.flatnonzero(belegt.any(axis=(1, 2)))
        if hat.size:
            z = d["z"][:]
            h = max(h, float(z[hat[-1]]) + float(z[2] - z[1]) / 2)
    if "lad" in d.variables:
        lad = np.ma.filled(d["lad"][:], 0.0)
        hat = np.where((lad > 0).any(axis=(1, 2)))[0]
        if hat.size:
            h = max(h, float(d["zlad"][hat.max()]) + 0.5 * float(d["zlad"][1] - d["zlad"][0]))
    d.close()
    return h


def paket_laden(ordner: str, kontext_m: float = 0.0):
    """Standortpaket lesen und auf das dynamische Gebiet zuschneiden, erweitert um einen Ring
    echter Umgebung (kontext_m, nur so weit das Paket reicht). Rückgabe (Standort, Kopf, Ring)
    mit Ring = Zellen je Seite {nord, sued, west, ost}, die zur Umgebung und nicht zum Kern gehören."""
    from klimacheck_core.standort import lade_paket
    s = lade_paket(ordner)
    kopf = json.loads((Path(ordner) / "paket.json").read_text(encoding="utf-8"))
    ring = {"nord": 0, "sued": 0, "west": 0, "ost": 0}
    if "dynamik_ausdehnung" in kopf:
        z0, z1, s0, s1 = kopf["dynamik_ausdehnung"]
        k = int(round(kontext_m / s.zelle))
        ny, nx = s.form
        e = (max(0, z0 - k), min(ny, z1 + k), max(0, s0 - k), min(nx, s1 + k))
        ring = {"nord": z0 - e[0], "sued": e[1] - z1, "west": s0 - e[2], "ost": e[3] - s1}
        s = ausschneiden(s, *e)
    return s, kopf, ring


def referenz_puffer(puffer_m: dict | None, zellen: dict) -> dict:
    """Puffer eines gebauten Referenzfalls für paket_static und domain.mit_puffer (scripts/palm_liebig_bauen.py,
    scripts/palm_liebig_neuaufbau.py): mit puffer_m (stufiger Puffer) Luv/Lee/Seite in m wie bisher; ohne
    (stetiger Puffer, fall.json puffer_m null, DECISIONS W3) die Zellen je Seite des Referenzfalls (Parameter zellen)."""
    if puffer_m is not None:
        return dict(puffer_m)
    return {"luv": 0.0, "lee": 0.0, "seite": 0.0, "zellen": dict(zellen)}


def paket_static(s, ziel: str, richtung: float, luv: float, lee: float, seite: float,
                 origin_time: str, dz: float = 1.0, ring: dict | None = None, wasser_t: float | None = None,
                 wasser_quelle: str | None = None, stetig: dict | None = None, zellen: dict | None = None):
    """Standort puffern und als Static Driver schreiben (core.palm_treiber).

    stetig: Breiten je Seite aus dem Wind (domain.puffer_stetig, DECISIONS W3); zellen: schon bestimmte Zellen je
    Seite (Referenzfall mit stetigem Puffer, referenz_puffer); sonst Luv/Lee/Seite nach richtung."""
    from klimacheck_core.palm_treiber import pids_felder, schreibe_static
    from klimacheck_core.standort import lade_katalog
    katalog = lade_katalog()
    rasen = next(int(c) for c, m in katalog["materialien"].items() if m["name"] == "rasen")
    if stetig is not None and zellen is not None:
        raise ValueError("stetig oder zellen, nicht beides")
    if stetig is not None:
        from klimacheck_core.domain import puffer_zellen_stetig
        zellen = puffer_zellen_stetig(s.form, s.zelle, stetig["breite_m"], stetig["A"], VIELFACHES, FFT_RUNDUNG)
    sp, kern, info = mit_puffer(s, richtung, luv, lee, seite, rasen, vielfaches=VIELFACHES, fft=FFT_RUNDUNG,
                                zellen=zellen)
    if ring and any(ring.values()):                   # Umgebungsring gehört nicht zur Auswertung
        z, w = info["zellen"]["nord"], info["zellen"]["west"]
        ny0, nx0 = s.form
        innen = np.zeros_like(kern)
        innen[z + ring["nord"]: z + ny0 - ring["sued"], w + ring["west"]: w + nx0 - ring["ost"]] = True
        kern = kern & innen
        info["kontext_zellen"] = dict(ring)
    erg = pids_felder(sp, katalog, dz=dz)             # LAD auf dem dz des Modellgitters; streng
    from klimacheck_core.palm_treiber import rauigkeit_begrenzt
    namen = {}                                         # vegetation_type -> Beläge (Katalog und Paket)
    for m in katalog["materialien"].values():
        if "vegetation_type" in m["palm"]:
            namen.setdefault(m["palm"]["vegetation_type"], []).append(m["name"])
    for sz in ((sp.materialien or {}).get("boden") or {}).values():
        if sz.get("art") == "vegetation":
            namen.setdefault(sz.get("vegetation_type", 1), []).append(sz.get("name", "Paketbelag"))
    erg["bericht"]["rauigkeit_begrenzt"] = rauigkeit_begrenzt(
        erg["felder"], dz, {t: ", ".join(sorted(set(n))) for t, n in namen.items()})
    from klimacheck_core.palm_treiber import wasserzellen, wassertemperatur_setzen
    if wasserzellen(erg["felder"]):
        if wasser_t is None:                           # main setzt immer mindestens die Jahreszeitenannahme
            raise ValueError("Wassertemperatur fehlt")
        n = wassertemperatur_setzen(erg["felder"], wasser_t)
        erg["bericht"]["wasser"] = {"zellen": n, "temperatur_c": round(wasser_t, 2), "quelle": wasser_quelle}
    from klimacheck_core.standort import ecke_wgs84
    lat, lon = ecke_wgs84(sp)          # untere linke Ecke des gepufferten Gitters = origin_lat/lon = Namelist (Festlegung 3)
    erg["meta"].update(origin_lat=float(lat), origin_lon=float(lon))
    schreibe_static(ziel, erg, origin_time)
    with Dataset(ziel, "a") as nc:
        crs_variable(nc, sp.epsg)
    info["treiber"] = erg["bericht"]
    ny, nx = sp.form
    return nx, ny, sp.zelle, kern[::-1].copy(), info, float(lat), float(lon)


P3D = """&initialization_parameters
    nx = {nxm}, ny = {nym}, nz = {nz},
    dx = {dx}, dy = {dx}, dz = {dz},
    allow_roughness_limitation = .T.,
    dz_stretch_level = {lev}, dz_stretch_factor = {fak}, dz_max = {dzmax},
    fft_method           = 'fftw',
    humidity             = .T.,
    initializing_actions = 'read_from_file',
    origin_date_time     = '{origin} +00',
    turbulence_closure   = '1.5-order',
    rayleigh_damping_factor = 0.01,
    spinup_time          = 86400.0,
    spinup_pt_mean       = {pt_mean:.4f},
    spinup_pt_amplitude  = {pt_amp:.4f},
    data_output_during_spinup = .F.,
    topography           = 'read_from_file',
    longitude            = {lon}, latitude = {lat},
 /
 &runtime_parameters
    end_time            = {end_time:.1f},
    create_disturbances = .T.,
    dt_run_control      = 60.0,
    dt_dots             = 60.0,
    dt_data_output      = 3600.0,
    dt_data_output_av   = 3600.0, averaging_interval = 3600.0, dt_averaging_input = 10.0,
    dt_dopr             = 3600.0, averaging_interval_pr = 3600.0,
    data_output_pr      = '#u', '#v', 'w', '#theta', '#q', 'e',
    section_xy          = 1, 2,
    data_output         = 'u_xy', 'v_xy', 'w_xy', 'theta_xy', 'q_xy',
                          'theta_xy_av', 'u_xy_av', 'v_xy_av', 'w_xy_av', 'q_xy_av',
                          'tsurf*_xy', 'shf*_xy', 'qsws*_xy', 'rad_net*_xy', 'ghf*_xy',
                          'bio_mrt*_xy', 'bio_utci*_xy', 'bio_perct*_xy',
                          'bio_mrt*_xy_av', 'bio_utci*_xy_av',
                          'theta_2m*_xy', 'ta_2m*_xy', 'qv_2m*_xy', 'wspeed_10m*_xy',
                          'theta_2m*_xy_av', 'ta_2m*_xy_av', 'qv_2m*_xy_av', 'wspeed_10m*_xy_av',
                          'rtm_rad_inswdir_up', 't_soil',
    ! PALM-Schatten: direkte Sonne auf nach oben zeigende Flaechen (Boden, Daecher), W/m2, 3D-Ausgabe
    ! auf der Flaechenhoehe (radiation_model_mod.f90: radiation_check_data_output, directional,
    ! Suffix '_up' aus dirname; radiation_data_output_3d). Grundlage des PALM-Schattens im Web.
    ! Bodentemperatur nach Tiefe: 3D-Ausgabe 't_soil' auf den Bodenschichten (Gitter zs_3d = -zs, nur
    ! LSM-Flaechen, Fuellwert sonst; land_surface_model_mod.f90 Z. 5451-5470, data_output_3d.f90
    ! Z. 688-696, netcdf_interface_mod.f90 Z. 1558). Klein: 8 Schichten je Saeule.
    ! Luft ueber Gelaende: xy-Schnitte liegen auf festen Ebenen ueber dem tiefsten Punkt, ueber hoeherem
    ! Gelaende im Boden. Gelaendefolgend: Maske 1 = 1. und 2. Ebene ueber natuerlichem Gelaende
    ! (data_output_mask.f90 Z. 309-326, topography_mod.f90 Z. 1854; nur in der LES ausgegeben)
    ! und die 2-m/10-m-Diagnosen je Saeule (diagnostic_output_quantities_mod.f90).
    data_output_masks(1,:) = 'u', 'v', 'w', 'theta', 'q', 'u_av', 'v_av', 'w_av', 'theta_av', 'q_av',
    mask_k_over_surface(1,:) = 1, 2,
    dt_domask           = 3600.0,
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
    canopy_drag_coeff = 0.15,
    plant_canopy_transpiration = .T.,
 /
 &biometeorology_parameters
    thermal_comfort = .T.,
 /
"""


P3D_PROFILE = """! {profilhinweis}
! Luft im Vorlauf: pt = spinup_pt_mean + spinup_pt_amplitude * cos(Zenitwinkel), um 1 h verzoegert,
! nur in den Zellen ueber Oberflaechen (time_integration_spinup.f90). BIO wird im Vorlauf nicht berechnet.
! Theta aus T mit surface_pressure (Bodendruck des Falls, derselbe Wert wie fuer q_surface).
! T_mrt kommt aus dem Strahlungsmodell (radiation_interaction laeuft im Vorlauf): 3D-Ausgabe rtm_mrt,
! eine MRT-Ebene auf Hoehe der BIO-Zelle (INT(1,099 m / dz), wie bio_init).
&initialization_parameters
    nx = {nxm}, ny = {nym}, nz = {nz},
    dx = {dx}, dy = {dx}, dz = {dz},
    allow_roughness_limitation = .T.,
    dz_stretch_level = {lev}, dz_stretch_factor = {fak}, dz_max = {dzmax},
    fft_method           = 'fftw',
    humidity             = .T.,
    initializing_actions = 'set_constant_profiles',
    pt_surface           = {pt_surface:.2f},
    surface_pressure     = {p_hpa:.2f},
    q_surface            = {q:.5f},
    ug_surface           = {ug:.3f}, vg_surface = {vg:.3f},
{windprofil}    origin_date_time     = '{origin} +00',
    turbulence_closure   = '{closure}',
    spinup_time          = {spinup_s:.1f},
    spinup_pt_mean       = {pt_mean:.4f},
    spinup_pt_amplitude  = {pt_amp:.4f},
    data_output_during_spinup = {spinup_output},
    topography           = 'read_from_file',
    longitude            = {lon}, latitude = {lat},
 /
 &runtime_parameters
    end_time            = {end_time:.1f},
{stoerungen}    dt_run_control      = {run_control:.1f},
    dt_dots             = 60.0,
    dt_data_output      = {ausgabe:.1f},
    dt_dopr             = {ausgabe:.1f}, averaging_interval_pr = {profilmittel:.1f},{profilabtastung}
    data_output_pr      = {profile},
    section_xy          = 1, 2,
    data_output         = 'theta_xy', 'q_xy', 'u_xy', 'v_xy',
                          'tsurf*_xy', 'shf*_xy', 'qsws*_xy', 'rad_net*_xy', 'ghf*_xy',
                          'theta_2m*_xy', 'ta_2m*_xy', 'qv_2m*_xy', 'wspeed_10m*_xy',
                          'rtm_mrt', 'rtm_rad_inswdir_up', 't_soil',
    ! rtm_rad_inswdir_up: direkte Sonne auf Boden und Daecher (W/m2) fuer den PALM-Schatten;
    ! nz_do3d reicht bis 3 Ebenen ueber die hoechste Oberflaeche einschliesslich Gelaende (nz_do3d in
    ! fall_bauen.py); PALM prueft das nicht und schreibt Oberflaechenwerte darueber ausserhalb des Felds.
    nz_do3d             = {nzdo3d},
 /
 &radiation_parameters
    radiation_scheme     = 'clear-sky',
    dt_radiation         = 60.0,
    surface_reflections  = .T.,
    localized_raytracing = .T.,
    nrefsteps            = 3,
    mrt_nlevels          = 1,
    mrt_minlevel         = {mrtlev},
    mrt_include_sw       = .T.,
 /
 &land_surface_parameters
    constant_roughness     = .T.,
    aero_resist_kray       = .T.,
    conserve_water_content = .T.,
    soil_temperature       = {soil_t},
    soil_moisture          = 0.25, 0.25, 0.25, 0.25, 0.25, 0.25, 0.25, 0.25,
    deep_soil_temperature  = {soil_rand},
 /
 &urban_surface_parameters
 /
 &plant_canopy_parameters
    canopy_mode       = 'read_from_file',
    canopy_drag_coeff = 0.15,
    plant_canopy_transpiration = .T.,
 /
"""

def namelist_liste(werte, n: int, je_zeile: int = 10) -> str:
    """Fortran-Namelistwerte mit n Nachkommastellen, je_zeile Werte pro Zeile (Folgezeilen eingerückt)."""
    teile = [f"{w:.{n}f}" for w in werte]
    zeilen = [", ".join(teile[i:i + je_zeile]) for i in range(0, len(teile), je_zeile)]
    return (",\n" + " " * 27).join(zeilen)


def windprofil_text(f: SimpleForcing, rechenachse: bool = False) -> tuple[str, dict]:
    """u_profile, v_profile, uv_heights für Oberflächenmodus und RANS (DECISIONS S0-6) und die Fallangabe.
    rechenachse: Oberflächenmodus, Richtung ohne Wirkung (antrieb.wind_komponenten, Ergänzung zu W2, 28.12.2026)."""
    w = windprofil_namelist(f, rechenachse)
    text = "".join(f"    {name:<20} = {namelist_liste(w[k], n)},\n"
                   for name, k, n in (("uv_heights", "z", 1), ("u_profile", "u", 4), ("v_profile", "v", 4)))
    return text, {"form": "logarithmisch wie antrieb._profile (0 unter z0, log bis z_log_max, darueber konstant)",
                  "z0_m": f.z0, "z_log_max_m": f.z_log_max, "wind_10m": round(wind_in_10m(f), 4),
                  "wind_bezugshoehe_m": f.wind_hoehe_m, "wind_in_bezugshoehe": f.wind_10m, "richtung": f.richtung,
                  "uv_heights_m": w["z"], "u_profile": [round(x, 4) for x in w["u"]],
                  "v_profile": [round(x, 4) for x in w["v"]],
                  "hinweis": "PALM warnt PAC0060 (Coriolis an und Profile vorgegeben), kein Abbruch"}


def ortszeit_angabe(paket, tag, utc_versatz: int) -> dict:
    """Ortszeit des Falls für fall.json (creu 24.12.2026): Zeitzone des Pakets, Versatz des Rezepts, Kürzel und
    Vermerk am Umstellungstag. Gebaute ältere Rezepte behalten ihren Wert; weicht er von der Zone ab, steht das hier
    als Vermerk (kein Abbruch). Ohne Paket: nur der angegebene Versatz."""
    from klimacheck_core import ortszeit
    if not paket:
        return {"zeitzone": None, "utc_versatz": utc_versatz, "herkunft": "angegeben (ohne Standortpaket)"}
    try:
        zone = ortszeit.zeitzone_aus_paket(paket)
    except Meldung:
        return {"zeitzone": None, "utc_versatz": utc_versatz, "herkunft": "Rezept (Paket ohne Zeitzone)"}
    o = ortszeit.angabe(zone, tag)
    # sprachunabhängig (creu 24.12.2026, C2): Kürzel der Zeitzonendatenbank (CET, CEST), Anzeige ohne Landessprache;
    # die Oberfläche bildet MEZ/MESZ oder CET/CEST mit ortszeit.text(…, sprache)
    aus = {"zeitzone": zone, "utc_versatz": utc_versatz, "kuerzel": o["kuerzel"], "anzeige": ortszeit.text(o, None),
           "regel": o["regel"], "umstellungstag": o["umstellungstag"]}
    if o["umstellungstag"]:
        aus["vermerk"] = (f"Umstellungstag: Versatz um 0 Uhr UTC{o['versatz_tagesbeginn']:+g}, um 24 Uhr "
                          f"UTC{o['versatz_tagesende']:+g}; der Fall rechnet mit dem Versatz um 12 Uhr")
    if o["utc_versatz"] != utc_versatz:
        aus["abweichung"] = f"Rezept UTC{utc_versatz:+d}, Zeitzone am Lauftag UTC{o['utc_versatz']:+d} (älteres Rezept)"
    return aus


def druck_fuellung(kopf: dict, zeiten: list) -> dict:
    """Gefüllter oder angenommener Druck in den gemittelten Stunden (Punkt 2, creu 24.12.2026): p_hpa_herkunft je
    Stunde (reihen_import._druck_fuellen; „angenommen“ auch bei Stationsreihen ohne Druck). Ältere Protokolle ohne
    Kennzeichnung, aber mit druck_hpa im Kopf: Stunden mit genau diesem Wert gelten als angenommen. Ohne betroffene
    Stunde {} (quelle bleibt „messreihe_mittel“), sonst quelle „messreihe_mittel_gefuellt“ oder, wenn alle Stunden
    angenommen sind, „messreihe_annahme“, mit Anzahl gefüllter und angenommener Stunden."""
    gesucht = {z.isoformat() for z in zeiten}
    st = [s for s in kopf["stunden"] if s.get("utc") in gesucht]
    alt = kopf.get("druck_hpa")
    herk = [s.get("p_hpa_herkunft") or ("angenommen" if alt is not None and s.get("p_hpa") == alt else None) for s in st]
    gefuellt = sum(h in ("interpoliert", "randwert") for h in herk)
    angenommen = sum(h == "angenommen" for h in herk)
    if not gefuellt and not angenommen:
        return {}
    return {"quelle": "messreihe_annahme" if angenommen == len(st) else "messreihe_mittel_gefuellt",
            "stunden": len(st), "stunden_gefuellt": gefuellt, "stunden_angenommen": angenommen}


def strahlung_begrenzung(kopf: dict, zuordnung: dict | None, lat: float, lon: float, strahlung: dict | None) -> dict:
    """{"strahlung_begrenzt": …} für fall.json, nur wenn antrieb.reihe_laden den Rechenwert in Stunden begrenzt hat, die
    antrieb.strahlung_reihe an PALM übergibt (ab Rechenbeginn; der Vorlauf rechnet clear-sky; nur LES mit externer
    Strahlung, Oberfläche und RANS rechnen clear-sky, strahlung ist dort None; Abschlusskorrektur creu 24.12.2026). Korrektur und Nachtrag creu 24.12.2026; Zahlen wie beim Upload (antrieb.strahlung_pruefen).
    Einstufung mit der Stationslage, ohne sie (TRY, HOSTRADA) mit der Lage des Falls (origin_lat/lon)."""
    if strahlung is None:
        return {}
    t0 = datetime.fromisoformat(strahlung["origin_utc"])
    uebergeben = {(t0 + timedelta(seconds=s)).isoformat() for s in strahlung["time_rad"]}
    st = [s for s in kopf["stunden"] if s["utc"] in uebergeben]
    if not st or "sw_global" not in st[0]:
        return {}
    station = lage_wgs84((zuordnung or {}).get("station_lage"))
    p = strahlung_pruefen([s["utc"] for s in st], [s["sw_global"] for s in st], [s["sw_dif"] for s in st],
                          station or (lat, lon))
    if not p["begrenzt"]:
        return {}
    return {"strahlung_begrenzt": {**p, "lage": "station" if station else "fall"}}


def reihe_zuordnung(reihe_pfad, fall_zelle: dict | None, mit_paket: bool = False) -> dict:
    """Zelle und Standort der Antriebsreihe gegen die Zelle des Falls (Projektleiter 22.12.2026, Festlegung 6).

    Eigene Messreihen brauchen Standort, Stationslage und Zelle (Protokoll standort, station_lage, zelle_3034); sonst
    Abbruch.
    TRY-Reihen tragen ihre Zelle im Dateikopf (quelle.kopf), HOSTRADA-Reihen zelle_3034; weicht sie von der Zelle des
    Falls ab, bricht der Bau ab (nur die eigene Zelle). Mit Paket (mit_paket) bricht der Bau auch ab, wenn die Zelle
    einer TRY- oder HOSTRADA-Reihe oder die Zelle des Falls unbekannt ist; der Legacy-Pfad ohne Paket (--quelle)
    bleibt unverändert (Nachauftrag 22.12.2026, K1). Bei eigenen Reihen muss die Zelle aus station_lage
    (standort.zelle_aus_lage) gleich zelle_3034 im Protokoll sein (K2). „standortfremd“ nur bei eigenen Messreihen: Zelle der Reihe
    ungleich der Zelle des Falls (gleicher Ort = gleiche 1-km-Zelle, etwa opendata_steinmuehle und Steinmühle); bei
    TRY und HOSTRADA None (Projektleiter 22.12.2026).
    """
    from klimacheck_core.meldungen import Meldung
    d = json.loads(Path(reihe_pfad).read_text(encoding="utf-8"))
    q = d.get("quelle") or {}
    art = q.get("art") or ("Station" if d.get("dwd") is not None else "Messung")
    zelle = d.get("zelle_3034")
    if zelle is None and art == "TRY":
        kopf = {m.group(1): int(float(m.group(2))) for z in q.get("kopf", [])
                for m in [re.match(r"\s*(Rechtswert|Hochwert)\s*:\s*([0-9.]+)", z)] if m}
        if {"Rechtswert", "Hochwert"} <= set(kopf):
            zelle = {"rechtswert": kopf["Rechtswert"], "hochwert": kopf["Hochwert"]}
    eigen = art not in ("TRY", "HOSTRADA")
    name = Path(reihe_pfad).stem.removesuffix("_protokoll")
    # Stationslage ist für eigene Messreihen Pflicht, neben Zelle und Standort (Projektleiter 22.12.2026, A2)
    if eigen and not (zelle and d.get("standort") and isinstance(d.get("station_lage"), dict)):
        raise Meldung("msg.forcing.series_location_required",
                      "Messreihe ohne Standort und Stationslage: vor der Verwendung zuordnen "
                      "(reihe_bauen.py zuordnen oder Oberfläche)", series=name)
    if eigen:                             # Lage und gespeicherte Zelle müssen zusammenpassen (Nachauftrag, K2)
        from klimacheck_core.standort import zelle_aus_lage
        aus_lage = zelle_aus_lage(d["station_lage"])       # {} oder ungültig: Meldung station_location_*
        if aus_lage != zelle:
            raise Meldung("msg.forcing.series_location_cell_mismatch",
                          f"Messreihe {name}: Stationslage liegt in Zelle {aus_lage}, das Protokoll nennt {zelle}; "
                          "neu zuordnen", series=name)
    if mit_paket and fall_zelle is None:  # Nachauftrag 22.12.2026, K1
        raise Meldung("msg.forcing.case_cell_unknown", "Zelle des Falls aus dem Paket unbekannt", series=name)
    if mit_paket and not eigen and zelle is None:
        raise Meldung("msg.forcing.series_cell_unknown",
                      f"{art}-Reihe {name} ohne Zelle (TRY: Rechts-/Hochwert im Dateikopf, HOSTRADA: zelle_3034)",
                      series=name, art=art)
    # TRY und HOSTRADA nur aus der eigenen Zelle des Falls (Projektleiter 22.12.2026, A1)
    if not eigen and zelle is not None and fall_zelle is not None and zelle != fall_zelle:
        raise Meldung("msg.forcing.series_cell_mismatch",
                      f"{art}-Reihe {name} gehört zu einer anderen 1-km-Zelle als der Fall: "
                      "TRY und HOSTRADA nur aus der eigenen Zelle", series=name, art=art)
    # „standortfremd“ nur für eigene Messreihen (Projektleiter 22.12.2026)
    fremd = None if not eigen or zelle is None or fall_zelle is None else zelle != fall_zelle
    return {"art": art, "standort_der_reihe": d.get("standort"), "zelle_der_reihe": zelle, "zelle_des_falls": fall_zelle,
            "station_lage": d.get("station_lage"), "messhoehen_m": d.get("messhoehen_m"),
            "standortfremd": fremd, "kennzeichnung": "standortfremd" if fremd else None}


def boden_anfang(a, reihe, ziel: str, vorlauf_beginn_utc: datetime, mit_rand: bool, zelle: dict | None,
                 vorlauf_zeiten=None, vorlauf_t=None) -> dict:
    """Anfangszustand des Bodens (DECISIONS S0-5): Jahreswelle der gewählten Bodenquelle, Handwert oder beim Idealtag
    Potsdam (Projektleiter 22.12.2026, Festlegung 7)."""
    from klimacheck_core import ablage, boden
    from klimacheck_core.meldungen import Meldung
    from klimacheck_core.palm_parameter import BODENTIEFEN_M
    quelle, herkunft = getattr(a, "boden_quelle", None), "rezept"
    jahr = hand = None
    if reihe is None:
        if quelle is not None:
            raise Meldung("msg.case_build.soil_source_ideal_day", "Idealtag: Bodenstart automatisch aus dem "
                          "Potsdam-Monatsmittel; keine Bodenquelle wählen")
    else:
        if quelle is None:                       # Vorauswahl nur im Formular (Projektleiter 22.12.2026)
            raise Meldung("msg.case_build.soil_source_required",
                          "Bodenquelle fehlt: hostrada, try, messung oder handwert angeben (außer beim Idealtag)")
        if quelle == "handwert":
            t24 = [float(t) for t in (vorlauf_t or [])[:24]]
            if len(t24) != 24:
                raise ValueError("Handwert: 24 Stundenwerte der Vorlauf-Luft fehlen")
            hand = {"t_tief_c": a.boden_tief_c, "t_oben_c": sum(t24) / 24.0, "begruendung": a.boden_begruendung,
                    "t_oben_herkunft": f"Mittel der ersten 24 Stundenwerte der Lufttemperatur im Anpassungsfenster, {vorlauf_zeiten[0]:%Y-%m-%d %H:%M} "
                                       f"bis {vorlauf_zeiten[23]:%Y-%m-%d %H:%M} UTC"}
        else:
            jahr = boden.jahresreihe(quelle, a.antrieb_reihe, ablage.wurzel(), zelle, vorlauf_beginn_utc)
    feuchte = a.palm.get("soil_moisture", [0.25] * len(BODENTIEFEN_M))
    aus = boden.anfangszustand(vorlauf_beginn_utc, boden.bodentyp(ziel), feuchte, jahr, mit_rand, hand)
    aus["bodenquelle_herkunft"] = herkunft if reihe is not None else "idealtag"
    ueberschrieben = [k for k in ("soil_temperature_c", "deep_soil_temperature_c", "soil_moisture") if k in a.palm]
    if ueberschrieben:
        aus["experteneinstellung_hat_vorrang"] = ueberschrieben
    if "deep_soil_temperature_c" in a.palm and not mit_rand:
        aus["hinweis_les"] = "deep_soil_temperature_c wirkt in der LES nicht (Rand = unterste Schicht)"
    return aus


def hat_krone(static: str) -> bool:
    """True, wenn der Static Driver irgendwo LAD > 0 hat."""
    with Dataset(static) as d:
        if "lad" not in d.variables:
            return False
        return bool((np.ma.filled(d["lad"][:], 0.0) > 0).any())


def pcm_anpassen(p3d_pfad: Path, static: str) -> bool:
    """Ohne Krone den Block &plant_canopy_parameters entfernen.

    PALM bricht sonst mit PCM0013 ab (pcm_init: PCM eingeschaltet, aber LAD überall 0;
    plant_canopy_model_mod.f90, Prüfung von MAXVAL(lad_s)). Gibt zurück, ob PCM aktiv bleibt.
    """
    if hat_krone(static):
        return True
    import re
    t = p3d_pfad.read_text()
    t = re.sub(r" &plant_canopy_parameters\n.*?\n /\n", "", t, flags=re.S)
    p3d_pfad.write_text(t)
    return False


def mrt_ebene(dz: float) -> int:
    """MRT-Ebene wie bio_init in PALM: Zelle, die 1,1 m über Grund enthält."""
    return int(1.099 / dz)


def nz_do3d(oberkante_m: float, gitter: dict) -> int:
    """3D-Ausgabe bis 3 Ebenen über die höchste Oberfläche (Objekthöhe + Gelände, m über tiefstem Punkt).

    Index aus dem tatsächlichen Gitter zu (auch im gestreckten Bereich), 1-basiert wie PALM.
    PALM prüft nz_do3d nicht gegen die Topografie (check_parameters.f90: nur Vorgabe nzt+1);
    radiation_data_output_3d schreibt Oberflächengrößen (z. B. rtm_rad_inswdir_up) nach
    local_pf(..., surfl(iz)) ohne Bereichsprüfung. Lag ein Dach über nz_do3d, beschädigte das den
    Speicher (Absturz kc_humf_import_check_hof_ofl_4, 05.12.2026: Relief fehlte in der Obergrenze).
    """
    zu = np.asarray(gitter["zu"], dtype=float)
    k = int(np.searchsorted(zu, oberkante_m, side="right")) + 1   # erste Ebene über der Oberkante
    return int(min(gitter["nz"], k + 3))


def les_schnittausgabe(p3d: str, gitter: dict) -> tuple[str, dict]:
    """Luftvolumen über die volle LES-Rechendomain für spätere Schnitte speichern.

    Kein nz_do3d setzen: PALM 25.10 schreibt standardmäßig bis nz+1.
    Bestehende XY-/Masken-Ausgaben, Gitter und Ausgabeintervalle bleiben gleich.
    """
    felder = ("u", "v", "w", "theta", "q")
    neu = "'t_soil', " + ", ".join(f"'{g}'" for g in (*felder, *(g + "_av" for g in felder))) + ","
    if p3d.count("'t_soil',") != 1 or re.search(r"^\s*nz_do3d\s*=", p3d, re.MULTILINE):
        raise ValueError("LES-Ausgabetemplate für die Schnittausgabe nicht eindeutig")
    p3d = p3d.replace("'t_soil',", neu, 1)
    return p3d, {"umfang": "vollstaendige_rechendomain", "obergrenze_m": None,
                 "hoehenbezug": "PALM-Modell-Z", "nz_do3d": int(gitter["nz"]) + 1,
                 "felder": list(felder), "mittelwerte": True}


def wasser_aus_antrieb(pfad: str | None) -> float | None:
    """Wassertemperatur (°C) aus einer Antriebsdatei (Feld wasser_t in werte oder oben), sonst None."""
    if not pfad:
        return None
    d = json.loads(Path(pfad).read_text(encoding="utf-8"))
    w = d.get("werte", {}).get("wasser_t", d.get("wasser_t"))
    return None if w is None else float(w)


def antrieb_laden(pfad: str | None) -> SimpleForcing:
    """SimpleForcing aus JSON (nur die einstellbaren Felder); ohne Datei: Vorgabe heißer Tag."""
    if not pfad:
        return SimpleForcing()
    d = json.loads(Path(pfad).read_text(encoding="utf-8"))
    d = {k: v for k, v in d.get("werte", d).items() if k != "wasser_t"}   # wasser_t: wasser_aus_antrieb
    fremd = set(d) - set(ANTRIEB_FELDER)
    if fremd:
        raise ValueError(f"Unbekannte Antriebsfelder {sorted(fremd)}; erlaubt {ANTRIEB_FELDER}")
    return SimpleForcing(**d)


def palm_konfig_argumente(ap) -> None:
    """palmrun-Konfiguration für die PALM-Quelltextkorrektur, wenn das Rezept keine Startkonfiguration hat
    (Kommandozeile, getrennter Rechenknoten)."""
    ap.add_argument("--palm-arbeit", help=T("cli.case_build.help.palm_work"))
    ap.add_argument("--palmrun-optionen", help=T("cli.case_build.help.palmrun_options"))


def palm_konfig_lesen(ap, a):
    if (a.palm_arbeit is None) != (a.palmrun_optionen is None):
        ap.error(T("cli.case_build.help.err_palm_config"))
    return (a.palm_arbeit, a.palmrun_optionen) if a.palm_arbeit is not None else None


def palm_quelltext_anwenden(job: Path, konfig) -> tuple[list, str | None]:
    """(Nachweise, offen). Ohne bekannte Konfiguration oder ohne palmrun-Konfigurationsdatei (PALM hier nicht
    installiert, Tests) folgt die Korrektur vor dem Start (speicher, rechenknoten); fall.json nennt den Grund.
    Ist die Konfiguration da, gilt jede Abweichung als Meldung (Fundstelle, Quelle, %user_source_path)."""
    from klimacheck_core import palm_quelltext
    if konfig is None:
        return [], "konfiguration_unbekannt"
    arbeit, optionen = konfig
    if not palm_quelltext.konfigdatei(arbeit, optionen).is_file():
        return [], "konfiguration_fehlt"
    return palm_quelltext.alle_anwenden(job, arbeit, optionen), None


def _entwurf(argv):
    ap = argparse.ArgumentParser(description=T("cli.case_build.help.description"))
    q = ap.add_mutually_exclusive_group(required=True)
    q.add_argument("--quelle", help=T("cli.case_build.help.source"))
    q.add_argument("--paket", help=T("cli.case_build.help.package"))
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--fall", required=True, help=T("cli.case_build.help.case"))
    ap.add_argument("--puffer", type=float, help=T("cli.case_build.help.buffer"))
    ap.add_argument("--pufferart", choices=("wind", "gleichmaessig"), help=T("cli.case_build.help.buffer_type"))
    ap.add_argument("--fft-anpassung", choices=("kleiner", "groesser", "keine"),
                    help=T("cli.case_build.help.fft_adjustment"))

    def _unten(wert):
        try:
            x, y = (int(t) for t in wert.split(","))
        except ValueError:
            raise argparse.ArgumentTypeError(T("cli.case_build.help.fft_steps_down")) from None
        return {"x": x, "y": y}
    ap.add_argument("--fft-unten", type=_unten, metavar="X,Y", help=T("cli.case_build.help.fft_steps_down"))
    ap.add_argument("--kontext", type=float, default=0.0,
                    help=T("cli.case_build.help.context"))
    ap.add_argument("--ohne-transpiration", action="store_true",
                    help=T("cli.case_build.help.no_transpiration"))
    ap.add_argument("--hmax", type=float, help=T("cli.case_build.help.hmax"))
    ap.add_argument("--tag", default="2026-07-20")
    ap.add_argument("--von", type=int, default=8, help=T("cli.case_build.help.start"))
    ap.add_argument("--bis", type=int, default=18, help=T("cli.case_build.help.end"))
    ap.add_argument("--utc-versatz", type=int, default=None, help=T("cli.case_build.help.utc_offset"))
    ap.add_argument("--sonne-ab", type=float, metavar="GRAD",
                    help=T("cli.case_build.help.sun_above"))
    ap.add_argument("--ohne-winddamp", action="store_true")
    ap.add_argument("--vorlauf-verfahren", choices=("extreme", "wettergang"), default=None,
                    help=T("cli.case_build.help.spinup_air_method"))
    ap.add_argument("--boden-quelle", choices=("hostrada", "try", "messung", "handwert"), default=None,
                    help=T("cli.case_build.help.soil_source"))
    ap.add_argument("--boden-tief-c", type=float, metavar="GRAD_C", help=T("cli.case_build.help.soil_deep_c"))
    ap.add_argument("--boden-begruendung", metavar="TEXT", help=T("cli.case_build.help.soil_reason"))
    ap.add_argument("--modus", choices=("les", "oberflaeche", "rans"), default="les",
                    help=T("cli.case_build.help.mode"))
    ap.add_argument("--antrieb", help=T("cli.case_build.help.forcing"))
    ap.add_argument("--wasser-temperatur", type=float, metavar="GRAD_C",
                    help=T("cli.case_build.help.water"))
    ap.add_argument("--antrieb-reihe", metavar="PROTOKOLL",
                    help=T("cli.case_build.help.forcing_series"))
    ap.add_argument("--wind-min", type=float, metavar="M_S", help=T("cli.case_build.help.wind_min"))
    ap.add_argument("--richtung-fall", type=float, metavar="GRAD", help=T("cli.case_build.help.case_direction"))
    ap.add_argument("--szenario", help=T("cli.case_build.help.scenario"))
    ap.add_argument("--zweck", help=T("cli.case_build.help.purpose"))
    ap.add_argument("--lauf-tag", action="append", help=T("cli.case_build.help.tag"))
    ap.add_argument("--kennzeichnung", help=T("cli.case_build.help.labels"))
    ap.add_argument("--notiz", action="append", default=[], metavar="SCHLUESSEL=WERT",
                    help=T("cli.case_build.help.note"))
    ap.add_argument("--ensemble", type=int, default=0, metavar="N",
                    help=T("cli.case_build.help.ensemble"))
    ap.add_argument("--minuten", type=float, metavar="M",
                    help=T("cli.case_build.help.minutes"))
    ap.add_argument("--unvollstaendige-baeume-weglassen", action="store_true",
                    help=T("cli.case_build.help.skip_trees"))
    ap.add_argument("--nur-rezept", action="store_true", help=T("cli.case_build.help.recipe_only"))
    ap.add_argument("--palm-parameter", type=Path, help=T("cli.case_build.help.palm_parameters"))
    palm_konfig_argumente(ap)
    ap.epilog = T("cli.case_build.help.epilog")
    from klimacheck_core.fallrezept import VORGABEN
    ap.set_defaults(**{k: v for k, v in VORGABEN.items() if k in {x.dest for x in ap._actions}})
    # Direktaufruf ohne Rezept: festes Zeitfenster wie bisher (DECISIONS 21.12., Entscheidung 1). Puffer nur über
    # den Faktor, Vorgabe 2,0 wie auf allen Wegen; --stufe entfällt (argparse-Fehler), Wind- und Pufferregel
    # bestimmt fallrezept.vorbereiten wie für die Oberfläche (DECISIONS W2/W3, creu 23.12.2026).
    ap.set_defaults(von=8, sonne_ab=None)
    a = ap.parse_args(argv)
    palm_konfig_lesen(ap, a)
    if a.szenario and not a.paket:
        ap.error(T("cli.case_build.help.err_scenario"))
    notizen = {}
    for n in a.notiz:
        k, gleich, v = n.partition("=")
        if not gleich or not re.fullmatch(r"[a-z_][a-z0-9_]{0,40}", k):
            ap.error(T("cli.case_build.help.err_note", value=repr(n)))
        notizen[k] = v
    from klimacheck_core.fallrezept import cli_werte
    try:
        if a.palm_parameter is not None:
            a.palm_parameter = json.loads(a.palm_parameter.read_text(encoding="utf-8"))
        cli_werte(a)
    except (OSError, ValueError) as e:
        ap.error(str(e))
    if a.antrieb and a.antrieb_reihe:
        ap.error(T("cli.case_build.help.err_forcing"))

    from klimacheck_core.laufkennzeichnung import erstellen, lesen, pruefen
    pruefen(a.zweck, a.lauf_tag)
    if a.kennzeichnung and (a.zweck is not None or a.lauf_tag is not None):
        ap.error(T("cli.case_build.help.err_labels"))
    kennzeichnung = lesen(json.loads(Path(a.kennzeichnung).read_text(encoding="utf-8"))) if a.kennzeichnung else None
    return a, notizen, kennzeichnung


def reihenkopie_mit_mindestwind(pfad, werte: dict, paket=None, feste_richtung=None) -> dict:
    """Reihenkopie im Direktaufruf ohne --rezept wie im Webweg: fallrezept.reihenkopie (Punkt 6, creu 24.12.2026;
    DECISIONS W1 F1/F2, W2). Mindestwind nach Rechenart als Zahl in werte["wind_min"]; Gesamtreihe → derselbe
    Tagesausschnitt wie in der Oberfläche (Vorlaufdauer, UTC-Versatz aus der Paketzeitzone, Dezember davor beim
    TRY), Richtung des Lauftags bzw. --richtung-fall, bei LES Richtung je Stunde. Reihen ohne gesamt: die ganze
    Reihe mit dem Mindestwind. Die Quelldatei bleibt unverändert."""
    from klimacheck_core import fallrezept
    quelle = fallrezept._pfad(str(pfad), Path.cwd())
    _roh, prot = fallrezept.eingabe_json_lesen(quelle, "antrieb_reihe")
    aus, werte["wind_min"], _herkunft = fallrezept.reihenkopie(prot, werte, paket=paket, feste_richtung=feste_richtung)
    aus["ausschnitt_quelle"] = str(quelle)          # wie speicher.fall_vorbereiten: Boden liest die volle Reihe
    return aus


def bau_reste_entfernen(job: Path, fall: str) -> list[str]:
    """Reste eines abgebrochenen Baus dieses Falls vor dem neuen Bauversuch entfernen (creu 27.12.2026).

    Nur ohne <fall>_fall.json, also nie bei einem fertig gebauten Fall; nur die Ausgaben dieses Baus (Liste oben im
    Modulkopf), nicht das Rezept und seine eingefrorenen Eingaben. Sonst meldete jeder weitere Versuch nur „Exportziel
    bereits vorhanden“ (modellexport.neue_datei für <fall>_domain.nc) statt des eigentlichen Fehlers."""
    import shutil
    if (job / f"{fall}_fall.json").exists():
        return []
    entfernt = []
    for p in (job / f"{fall}_domain.nc", job / "INPUT" / f"{fall}_static", job / "INPUT" / f"{fall}_p3d",
              job / f"{fall}.yaml", job / f"{fall}_kern.npy", job / f"{fall}_paketstand"):
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p)
        elif p.exists() or p.is_symlink():
            p.unlink()
        else:
            continue
        entfernt.append(p.name)
    return entfernt


def main(argv=None) -> dict:
    from klimacheck_core import fallrezept, palm_ausgabe, palm_parameter, standardfaelle
    raw = list(sys.argv[1:] if argv is None else argv)
    if any(x.split("=", 1)[0] == "--rezept" for x in raw):
        ap = argparse.ArgumentParser(description=T("cli.case_build.help.description_recipe"))
        ap.add_argument("--rezept", required=True)
        ap.add_argument("--rezept-sha256")
        ap.add_argument("--nur-rezept", action="store_true")
        palm_konfig_argumente(ap)
        q = ap.parse_args(raw)
        palm_konfig = palm_konfig_lesen(ap, q)
        rezept = fallrezept.laden(q.rezept, erwartet=q.rezept_sha256)
        nur_rezept = q.nur_rezept
    else:
        a, notizen, kennzeichnung = _entwurf(raw)
        palm_konfig = (a.palm_arbeit, a.palmrun_optionen) if a.palm_arbeit is not None else None
        werte = fallrezept.cli_werte(a)
        if not a.nur_rezept and (Path(a.jobs).expanduser() / a.fall / f"{a.fall}_fall.json").exists():
            raise ValueError("Fall bereits gebaut; neue Fallkennung verwenden")
        if kennzeichnung is None:
            from klimacheck_core.laufkennzeichnung import erstellen
            sz = json.loads(Path(a.szenario).read_text()) if a.szenario else {}
            domain = notizen.get("standort_id", Path(a.paket).name if a.paket else "legacy_static")
            kennzeichnung = erstellen(domain, zweck=a.zweck, tags=a.lauf_tag,
                szenario=notizen.get("szenario_name", sz.get("name", "ist")), ensemble=a.ensemble,
                typen=[m["typ"] for m in sz.get("massnahmen", [])])
        if a.richtung_fall is not None and not a.antrieb_reihe:
            raise Meldung("msg.forcing.case_direction_not_allowed", "--richtung-fall nur mit --antrieb-reihe",
                          field="forcing.case_direction_deg")
        reihe_inhalt = (reihenkopie_mit_mindestwind(a.antrieb_reihe, werte, a.paket, a.richtung_fall)
                        if a.antrieb_reihe else None)
        rezept = fallrezept.vorbereiten(fall=a.fall, jobs=a.jobs,
            eingaben={k: getattr(a, k) for k in fallrezept.EINGABEN}, werte=werte,
            notizen=notizen, kennzeichnung=kennzeichnung, antrieb_reihe_inhalt=reihe_inhalt)
        nur_rezept = a.nur_rezept
    if not nur_rezept and (Path(rezept["jobs"]) / rezept["fall"] / f"{rezept['fall']}_fall.json").exists():
        raise ValueError("Fall bereits gebaut; neue Fallkennung verwenden")
    rezeptpfad = fallrezept.speichern(rezept)
    rezeptinfo = dict(datei=str(rezeptpfad), sha256=fallrezept.sha256(rezeptpfad), version=rezept["version"])
    if nur_rezept:
        print(T("cli.case_build.recipe_written", path=str(rezeptpfad)))
        return dict(fall=rezept["fall"], fallrezept=rezeptinfo)
    a = fallrezept.argumente(rezept)
    notizen, kennzeichnung = rezept["notizen"], rezept["laufkennzeichnung"]
    # PALM-Quelltextkorrektur je LES-Fall (DECISIONS, creu 24.12.2026) vor dem eigentlichen Bau: eine Meldung bricht
    # früh ab. Die Startkonfiguration des Rezepts gilt vor --palm-arbeit/--palmrun-optionen.
    if rezept.get("ausfuehrung"):
        palm_konfig = (rezept["ausfuehrung"]["palm_arbeit"], rezept["ausfuehrung"]["palmrun_optionen"])
    quelltext, quelltext_offen = ([], None) if a.modus != "les" else \
        palm_quelltext_anwenden(Path(a.jobs).expanduser() / a.fall, palm_konfig)
    sz = {}
    f = antrieb_laden(a.antrieb)                          # Vorgabe heißer Tag
    tag = datetime.fromisoformat(a.tag)
    reihe = None
    # Lage und Zelle des Falls aus der Georeferenz des Pakets (Projektleiter 22.12.2026, Festlegung 3)
    fall_zelle = None
    if a.paket:
        from klimacheck_core.standort import lage_aus_paket
        fall_zelle = lage_aus_paket(a.paket)["zelle_3034"]
    zuordnung = mindestwind = reihenkopf = None
    if a.antrieb_reihe:                                   # gemessener Antrieb: Kennwerte des Ortstags
        zuordnung = reihe_zuordnung(a.antrieb_reihe, fall_zelle, mit_paket=bool(a.paket))   # Festlegung 6, K1, K2
        reihe = reihe_laden(a.antrieb_reihe)               # nur die Reihenkopie des Rezepts, nichts anheben (F1)
        kopf = json.loads(Path(a.antrieb_reihe).read_text(encoding="utf-8"))
        mindestwind = {k: kopf.get(k) for k in ("wind_min", "wind_min_herkunft", "wind_angehoben")}
        reihenkopf = kopf
        f = reihe_als_simple(reihe, tag.date(), a.utc_versatz)
    if a.palm:
        from dataclasses import replace
        f = replace(f, **{intern: a.palm[key] for key, intern in palm_parameter.ANTRIEB.items() if key in a.palm})
    fenster = None
    if a.sonne_ab is not None:
        if a.paket:                                   # Gebietsmitte aus der Georeferenz (Festlegung 3, 22.12.2026)
            from klimacheck_core.standort import lage_aus_paket
            lage0 = lage_aus_paket(a.paket)
            lat0, lon0 = lage0["breite"], lage0["laenge"]
        else:
            with Dataset(a.quelle) as src:
                lat0 = float(getattr(src, "origin_lat", 50.94)); lon0 = float(getattr(src, "origin_lon", 6.96))
        # LES und RANS beginnen um 00:00 Ortszeit des Lauftags, Ende Sonnenuntergang (Projektleiter 22.12.2026,
        # ersetzt den Beginn aus S0-9). Der Oberflächenmodus ist reiner Vorlauf von 24 h bis zum Fensterende; einen
        # Fensterbeginn verwendet er nicht (Rechenbeginn unten, palm_parameter.ausgabe).
        a.von, a.bis, b0, b1, _b = rechenbeginn(tag, a.modus, a.von, a.bis, a.sonne_ab, a.utc_versatz, lat0, lon0)
        if a.modus == "oberflaeche":
            fenster = {"sonne_ab_grad": a.sonne_ab, "ende_exakt_ortszeit_h": round(b1, 3), "ende": a.bis}
        else:
            fenster = {"sonne_ab_grad": a.sonne_ab, "exakt_ortszeit_h": [round(b0, 3), round(b1, 3)],
                       "gerundet": [a.von, a.bis], "beginn": "mitternacht"}
    origin = (tag + timedelta(hours=a.von - a.utc_versatz)).strftime("%Y-%m-%d %H:%M:%S")   # Datumsübertrag
    # Rechenbeginn (origin_date_time): Oberflächenmodus am Fensterende, sonst am Fensteranfang.
    beginn_utc = rechenbeginn(tag, a.modus, a.von, a.bis, None, a.utc_versatz)[4]     # wie fallrezept (B6)
    # Vorlaufdauer: Vorgabe 24 h in allen Rechenarten, auch RANS (DECISIONS 21.12., S0-8), Experteneinstellung
    # surface_spinup_h hat Vorrang. Anpassungsfenster der Vorlauf-Luft: beginn − max(24 h, Vorlaufdauer) … beginn,
    # beide Enden eingeschlossen (S0-4).
    spinup_h = a.palm.get("surface_spinup_h", 24)
    vorlauf_zeiten = vorlauf_stunden(beginn_utc, spinup_h)
    # Bodendruck des Falls (DECISIONS 21.12., S0-2): Idealtag 1000 hPa, Messreihe gemessenes Mittel über den
    # Vorlauf und das Rechenfenster (LES und RANS; RANS seit Projektleiter 22.12.2026, vorher nur der Vorlauf);
    # der Oberflächenmodus hat kein Rechenfenster und mittelt nur die Vorlaufstunden. Derselbe Wert geht in Θ, q (alle
    # Rechenarten), p_surf bzw. surface_pressure.
    from dataclasses import replace as _druck_setzen
    if reihe is not None:
        druck_zeiten = vorlauf_zeiten + [beginn_utc + timedelta(hours=h)
                                         for h in range(1, (a.bis - a.von) + 1 if a.modus in ("les", "rans") else 1)]
        f = _druck_setzen(f, p_boden=float(np.mean([reihe.p[reihe.index(z)] for z in druck_zeiten])))
        druck = {"quelle": "messreihe_mittel", "stunden_utc": [druck_zeiten[0].isoformat(), druck_zeiten[-1].isoformat()],
                 **druck_fuellung(reihenkopf, druck_zeiten)}
    else:
        f = _druck_setzen(f, p_boden=P0)
        druck = {"quelle": "idealtag_1000hpa", "stunden_utc": None}
    # q mit p_boden in allen Rechenarten, bei LES mit Messreihe seit Block A, 23.12.2026 (antrieb.reihenprofile,
    # q_druck="fall"); ältere fall.json ohne druck.q rechneten q bei LES mit Messreihe mit dem Druck je Stunde
    druck.update(p_boden_pa=round(f.p_boden, 2), theta="Θ = T·(1000 hPa/p)^(R/c_p), R/c_p = 287/1005 (PALM)",
                 q="p_boden", uebergabe="palm_meteo p_surf" if a.modus == "les" else "namelist surface_pressure")
    if a.paket:
        szene, kopf, ring = paket_laden(a.paket, a.kontext)
        basis = szene                          # anwenden() gibt einen neuen Standort zurück
        sz_bericht = None
        if a.szenario:
            from klimacheck_core.standort import lade_katalog
            from klimacheck_core.szenario import anwenden
            sz = json.loads(Path(a.szenario).read_text(encoding="utf-8"))
            szene, sz_bericht = anwenden(szene, sz["massnahmen"], lade_katalog())
        # A9 (creu 28.12.2026): dieselben Erfassungsregeln; alte Verstöße als Einschränkung, kein Abbruch
        from klimacheck_core.standort import erfassungsbefunde, lade_katalog as _lk
        _v, _h = erfassungsbefunde(szene, _lk())
        erfassung_befunde = [m.objekt() for _, m in _v]
        weg = [b for b in szene.baeume if None in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte)]
        if weg and a.unvollstaendige_baeume_weglassen:
            szene.baeume = [b for b in szene.baeume if b not in weg]
        faktor = a.palm.get("horizontal_refinement", 1)
        if faktor != 1:
            from klimacheck_core.domain import horizontal_verfeinern
            szene = horizontal_verfeinern(szene, faktor)
            if a.szenario:
                basis = horizontal_verfeinern(basis, faktor)
            ring = {seite: zellen * faktor for seite, zellen in ring.items()}
        hm_szene = h_max([szene], dz=a.palm.get("dz_m", 1.0))
        if szene.drehung_grad and f.richtung is not None:   # gedrehtes Gitter (z. B. ENVI-met): Wind im Modellrahmen
            from dataclasses import replace as _ersetze
            richtung_geo = f.richtung
            f = _ersetze(f, richtung=(f.richtung - szene.drehung_grad) % 360.0)
            print(T("cli.case_build.grid_rotated", angle=f"{szene.drehung_grad:g}", direction_geo=f"{richtung_geo:g}",
                    direction_model=f"{f.richtung:g}"))
    else:
        hm_szene = hmax_static(a.quelle)
    hm = max(a.hmax or 0.0, hm_szene)
    relief = 0.0                                          # Gelände im Paket (Steinmühle 0–5 m): Gitter darüber
    if a.paket and szene.gelaende is not None and np.isfinite(szene.gelaende).any():
        relief = float(np.nanmax(szene.gelaende) - np.nanmin(szene.gelaende))
    gitterwerte = {intern: a.palm[key] for key, intern in palm_parameter.GITTER.items() if key in a.palm}
    if gitterwerte and a.modus == "les":
        # PALM-meteo verlangt drei freie Ebenen über der höchsten aufgelösten Oberfläche.
        gitterwerte["fein_puffer"] = max(gitterwerte.get("fein_puffer", 5), 3 * gitterwerte.get("dz", 1))
    gitter = vertikales_gitter(hm, nz_vielfaches=VIELFACHES, relief=relief, **gitterwerte)
    dauer_s = a.minuten * 60 if a.minuten else (a.bis - a.von) * 3600
    if a.modus != "oberflaeche" and dauer_s > (a.bis - a.von) * 3600:
        raise Meldung("msg.case_recipe.les_minutes_invalid", "Rechendauer überschreitet das tatsächliche Antriebsfenster",
                      max_duration_min=(a.bis - a.von) * 60)
    if a.palm:
        palm_parameter.ausgabe(a.palm, a.modus, dauer_s)
    if a.palm.get("rayleigh_height_m", 0) >= gitter["zu"][-1]:
        raise Meldung("msg.case_recipe.palm_parameter_invalid", "Rayleigh-Dämpfung beginnt oberhalb der Rechendomain",
                      parameter="rayleigh_height_m")
    # Schmaler Rand der Oberflächenrechnung (creu 25.12.2026, Teil 4a-B): puffer 0 bei modus oberflaeche, kein
    # Windpuffer; die Zellen je Seite bestimmt domain.rand_oberflaeche nach dem Laden des Gebiets (unten)
    rand = fallrezept.schmaler_rand({"modus": a.modus, "puffer": a.puffer})
    faktoren = (0.0, 0.0, 0.0) if rand else (a.puffer, 2 * a.puffer, a.puffer / 2) if a.puffer else STUFEN[a.stufe]
    if a.puffer is not None and not rand and not 0.25 <= a.puffer <= 10:
        raise SystemExit(T("cli.case_build.help.err_buffer"))
    luv, lee, seite = (k * hm for k in faktoren)
    # Wind- und Pufferregel (DECISIONS W2/W3, creu 23.12.2026): richtung_regel „var“ = Richtung je Stunde aus der
    # Reihenkopie (richtung_fall, im Modellrahmen je Stunde − drehung_grad), puffer_regel „stetig“ = Breiten je Seite
    # aus Wind und Richtung der Stunden, die PALM als Randwert erhält; windstill: Rückfall auf „stufig“.
    drehung = szene.drehung_grad if a.paket else 0.0
    von_utc = tag + timedelta(hours=a.von - a.utc_versatz)
    richtung_stunden = None
    if a.richtung_regel == "var":
        if reihe is None or reihe.richtung_fall is None:
            raise Meldung("msg.case_recipe.wind_rule_series_without_hourly_direction",
                          "Richtung je Stunde ohne richtung_fall in der Reihenkopie",
                          field="simulation.direction_rule", value="var")
        richtung_stunden = richtung_modellrahmen(reihe.richtung_fall, drehung)
    # Grundsatz W2 (creu 24.12.2026): keine Stunde mit Rechenwind über 0 ohne Richtung, für alle Wege vor dem Bau.
    # Ergänzung (creu 28.12.2026): im Oberflächenmodus mit aufgehobenen Richtungen wirkt die Richtung nicht; der Fall
    # läuft mit der Stärke auf der Rechenachse u (antrieb.RICHTUNG_OHNE_WIRKUNG_OFL).
    from klimacheck_core.antrieb import RICHTUNG_OHNE_WIRKUNG_OFL
    rechenachse = (a.modus == "oberflaeche" and f.richtung is None and reihenkopf is not None
                   and reihenkopf.get("richtung_herkunft") == RICHTUNG_OHNE_WIRKUNG_OFL)
    if not rechenachse:
        richtung_grundsatz_pruefen(reihe.wind if reihe is not None else [f.wind_10m], f.richtung,
                                   richtung_stunden if a.richtung_regel == "var" else None)
    windregel = windregel_angabe(a, reihenkopf)
    stetig = None
    pufferart = getattr(a, "pufferart", "wind") or "wind"
    if pufferart == "gleichmaessig":
        # Pufferart „gleichmäßig“ (creu 25.12.2026): N × h_max auf allen Seiten, unabhängig vom Wind
        stetig = puffer_gleichmaessig(a.puffer, hm)
        windregel.update(pufferart="gleichmaessig", puffer_faktor=float(a.puffer))
    elif a.puffer_regel == "stetig":
        if reihe is not None:
            i0 = reihe.index(von_utc)
            reihe.index(von_utc + timedelta(hours=a.bis - a.von))
            stunden = [(float(reihe.wind[i]), float(richtung_stunden[i]) if richtung_stunden is not None else f.richtung)
                       for i in range(i0, i0 + (a.bis - a.von) + 1)]
        else:
            stunden = [(f.wind_10m, f.richtung)]
        stetig = puffer_stetig(stunden, a.puffer, hm)
        if stetig is None:
            windregel.update(puffer_regel="stufig", puffer_zusatz="windstill")
    if f.richtung is None and pufferart != "gleichmaessig" and not rand:
        # Windstille ohne Richtung (creu 24.12.2026): kein Luv und Lee; jede Seite erhält die größte Stufenbreite
        # (Lee, 2 × Faktor × h_max), der Rundungsrest geht je zur Hälfte auf beide Seiten (domain._seiten(None))
        luv = seite = lee
        windregel["puffer_zusatz"] = "windstill_ohne_richtung"
    # FFT-Anpassung (Nachtrag „LES schneller“, creu 25.12.2026, nur LES, beide Pufferarten): ausgehend vom gewünschten
    # Puffer je Seite jede ganze Punktzahl je Achse, günstige FFT-Länge nach domain.fft_zellen. Ohne Angabe (alte
    # Rezepte) bleibt alles wie bisher (VIELFACHES, FFT_ZUSCHLAG_MAX).
    fft_art = getattr(a, "fft_anpassung", None) if a.modus == "les" else None
    fft_zell, fft_angabe, _rollen0 = None, None, None
    if fft_art is not None:
        from klimacheck_core.domain import fft_zellen, FFT_HINWEIS_ABWEICHUNG
        if a.paket:
            form0, zelle0 = szene.form, szene.zelle
        else:
            with Dataset(a.quelle) as _src:
                form0, zelle0 = (len(_src["y"]), len(_src["x"])), float(_src["x"][1] - _src["x"][0])
        if stetig is not None:
            gewuenscht = {k: int(round(stetig["breite_m"][k] / zelle0)) for k in SEITEN}
        else:
            gewuenscht, _rollen0 = puffer_zellen(form0, zelle0, f.richtung, luv, lee, seite, 1, False)
        try:
            fft_zell, fft_achsen = fft_zellen(form0, gewuenscht, fft_art, getattr(a, "fft_unten", None))
        except ValueError:
            raise Meldung("msg.case_build.fft_buffer_negative",
                          "FFT-Anpassung: ein Puffer würde kleiner als null; weniger Größen nach unten wählen",
                          field="simulation.fft_steps_down") from None
        hinweise = [{"achse": k, "abweichung": v["abweichung"]} for k, v in fft_achsen.items()
                    if abs(v["abweichung"]) > FFT_HINWEIS_ABWEICHUNG]
        fft_angabe = {"anpassung": fft_art, "unten": getattr(a, "fft_unten", None), "gewuenscht_zellen": gewuenscht,
                      "zellen": fft_zell, "achsen": fft_achsen, "hinweis_abweichung_ueber": FFT_HINWEIS_ABWEICHUNG,
                      "hinweise": hinweise,
                      "regel": "jede ganze Punktzahl je Achse; FFT-Länge Punkte − 1 günstig nach domain.fft_guenstig; "
                               "Unterschied gleichmäßig auf beide Seiten, ungerader Rest Ost bzw. Nord"}
    rand_angabe = None
    if rand:
        from klimacheck_core.domain import RAND_ABSTAND_M, RAND_RASEN_MIN_M, rand_oberflaeche
        if a.paket:
            form0, zelle0, umgebung = szene.form, szene.zelle, ring
        else:
            with Dataset(a.quelle) as _src:
                form0, zelle0 = (len(_src["y"]), len(_src["x"])), float(_src["x"][1] - _src["x"][0])
            umgebung = None
        rand_angabe = rand_oberflaeche(form0, zelle0, umgebung, VIELFACHES)
        rand_angabe.update(abstand_m=RAND_ABSTAND_M, rasen_min_m=RAND_RASEN_MIN_M,
                           regel="Rasen je Seite = max(2 m, 10 m − Umgebung), volle Zellen, mindestens 2; "
                                 "Zusatzzellen für Zerlegung und gerade Punktzahl in den Rasen")
        fft_zell = rand_angabe["zellen"]
    job = Path(a.jobs).expanduser() / a.fall
    bau_reste_entfernen(job, a.fall)
    (job / "INPUT").mkdir(parents=True, exist_ok=True)
    domain_export = None
    if a.paket:
        from klimacheck_core.modellexport import domain_schreiben
        from klimacheck_core.standort import lade_katalog
        domain_datei = domain_schreiben(job / f"{a.fall}_domain.nc", szene, lade_katalog(),
            metadaten=dict(fallrezept=rezept, umgebungsring_zellen=ring,
                           hinweis="Nach Maßnahmen und expliziter Baumauswahl, vor PALM-Fallanpassungen"))
        domain_export = dict(datei=domain_datei.name, sha256=fallrezept.sha256(domain_datei))
    ziel = str(job / "INPUT" / f"{a.fall}_static")
    if a.paket:
        wasser, quelle = a.wasser_temperatur, "vorgabe"
        if wasser is None and reihe is not None:
            wasser, quelle = wasser_tagesmittel(reihe, tag.date(), a.utc_versatz), "messreihe"
        if wasser is None:
            wasser, quelle = wasser_aus_antrieb(a.antrieb), "meteo_profil"
        if wasser is None and kopf.get("wasser_t") is not None:   # Standortwert (Standortrezept wasser_t)
            wasser, quelle = float(kopf["wasser_t"]), "standort"
        if wasser is None:                        # Annahme nach Jahreszeit statt stiller PALM-Vorgabe
            wasser, jahreszeit = wasser_annahme(tag.month)
            quelle = f"annahme_{jahreszeit}"
        nx, ny, dx, kern, info, lat, lon = paket_static(szene, ziel, f.richtung, luv, lee, seite,
                                                        origin + " +00", dz=gitter["dz"], ring=ring,
                                                        wasser_t=wasser, wasser_quelle=quelle if wasser is not None else None,
                                                        stetig=stetig if fft_zell is None else None, zellen=fft_zell)
    else:
        nx, ny, dx, kern, info, lat, lon = puffer_static(a.quelle, ziel, f.richtung, luv, lee, seite,
                                                         stetig=stetig if fft_zell is None else None, zellen=fft_zell)
    if fft_zell is not None and stetig is None and not rand:   # stufiger Puffer mit FFT-Anpassung: Rollen der Wunschbreite
        info["rollen"] = _rollen0
    if pufferart == "gleichmaessig":
        windregel["puffer_seiten"] = {k: {"breite_m": round(stetig["breite_m"][k], 6), "zellen": info["zellen"][k]}
                                      for k in SEITEN}
        windregel["puffer_formel"] = "N · h_max auf allen Seiten; Rest einer Achse je zur Hälfte"
    elif stetig is not None:
        windregel["puffer_seiten"] = {k: {"breite_m": round(stetig["breite_m"][k], 6), "zellen": info["zellen"][k],
                                          "E": stetig["E"][k], "A": stetig["A"][k]} for k in SEITEN}
        windregel["puffer_B"] = round(stetig["B"], 6)
        windregel["puffer_formel"] = "h_max · max(F·E, 2·F·A, F/2); Rest einer Achse zur Seite mit größerem A"
    np.save(job / f"{a.fall}_kern.npy", kern)
    if a.paket:                                # Paketstand (Text) für Bericht und Herkunft; Raster bleiben im Paket
        import shutil
        stand = job / f"{a.fall}_paketstand"
        stand.mkdir(exist_ok=True)
        for n in ("paket.json", "rezept.json", "bericht.json", "materialien.json", "pflanzen.json"):
            if (Path(a.paket) / n).is_file():
                shutil.copy2(Path(a.paket) / n, stand / n)
    sz_paket = None
    if a.paket and a.szenario:                 # GIS-Fassung des Szenarios; Fehler bricht den Fall nie ab
        try:
            from klimacheck_core.standort import lade_katalog
            from klimacheck_core.szenario_paket import schreiben as paket_schreiben
            m = paket_schreiben(job / f"{a.fall}_szenario_paket", a.fall, Path(a.szenario), sz["massnahmen"],
                                basis, szene, ring, lade_katalog(), gitter["dz"])
            sz_paket = {"ordner": f"{a.fall}_szenario_paket", "szenario_sha256": m["szenario_sha256"]}
            print(T("cli.case_build.scenario_package", path=str(job / (a.fall + '_szenario_paket'))))
        except Exception as e:                 # noqa: BLE001 – Paket ist Beigabe, kein Teil des Laufs
            sz_paket = {"fehler": f"{type(e).__name__}: {e}"}
            print(T("cli.case_build.scenario_package_failed", error=sz_paket['fehler']))
    proj_epsg = szene.epsg if a.paket else EPSG          # wie die Variable crs im statischen Treiber
    # Vorlauf-Luft (DECISIONS 21.12., S0-4): das Fenster vor Rechenbeginn, Messreihe deren Stunden, Idealtag der
    # lineare Tagesgang; Kennwerte in Θ für die PALM-Formel mit der Lage aus der Namelist.
    if reihe is not None:
        vorlauf_t = [float(reihe.t[reihe.index(z)]) for z in vorlauf_zeiten]
    else:
        tagesgang = linearer_tagesgang(f.t_min, f.h_t_min, f.t_max, f.h_t_max)
        vorlauf_t = [float(tagesgang[(z + timedelta(hours=a.utc_versatz)).hour]) for z in vorlauf_zeiten]
    # Verfahren: Rezeptwert, sonst Vorgabe der Antriebsart (Messreihe wettergang, Idealtag extreme; S0-4).
    verfahren, verfahren_herkunft = fallrezept.vorlauf_verfahren(getattr(a, "vorlauf_verfahren", None), reihe is not None)
    vorlauf = vorlauf_luft(vorlauf_zeiten, vorlauf_t, f.p_boden, beginn_utc, float(lat), float(lon),
                           verfahren, a.utc_versatz)
    vorlauf["quelle"] = "messreihe" if reihe is not None else "idealtag_linear"
    vorlauf["verfahren_herkunft"] = verfahren_herkunft
    # Boden zum Vorlaufbeginn (DECISIONS S0-5, Projektleiter 22.12.2026); ersetzt Tagesmittel und Treibermittel.
    boden = boden_anfang(a, reihe, ziel, beginn_utc - timedelta(hours=spinup_h), mit_rand=a.modus != "les",
                         zelle=fall_zelle, vorlauf_zeiten=vorlauf_zeiten, vorlauf_t=vorlauf_t)

    if a.modus != "les":
        import math
        from klimacheck_core.antrieb import mischungsverhaeltnis
        rans = a.modus == "rans"
        t_tag = linearer_tagesgang(f.t_min, f.h_t_min, f.t_max, f.h_t_max)
        rh_tag = linearer_tagesgang(f.rh_min, f.h_rh_min, f.rh_max, f.h_rh_max)
        q = float(np.mean(mischungsverhaeltnis(t_tag, rh_tag, f.p_boden)))       # Tagesmittel
        from klimacheck_core.antrieb import wind_komponenten
        ug, vg = (float(x) for x in wind_komponenten(wind_in_10m(f), f.richtung, rechenachse))
        origin_profil = origin if rans else (tag + timedelta(hours=a.bis - a.utc_versatz)).strftime("%Y-%m-%d %H:%M:%S")
        pt_surface = float(theta_aus_t((f.t_max + f.t_min) / 2, f.p_boden))   # Θ des Tagesmittels
        windprofil, wind_angabe = windprofil_text(f, rechenachse)             # DECISIONS S0-6
        intervall, mittel, _ = palm_parameter.ausgabe(a.palm, a.modus, dauer_s)
        p3d = P3D_PROFILE.format(
            profilhinweis=("RANS tke-l: konstante Anfangsprofile, periodische Seitenraender, kein dynamischer Treiber."
                           if rans else "Oberflaechenmodus: nur Vorlauf, kein dynamischer Treiber."),
            closure="tke-l" if rans else "1.5-order", spinup_s=spinup_h * 3600,
            spinup_output=".F." if rans else ".T.", end_time=dauer_s if rans else 0,
            stoerungen="    create_disturbances = .F.,\n" if rans else "",
            run_control=0 if rans else 60,
            ausgabe=intervall, profilmittel=0 if rans else mittel,
            # Oberfläche: flow_statistics nicht in jedem Schritt (palm_parameter.profil_abtastung, creu 28.12.2026)
            profilabtastung="" if rans or not mittel else
            f"\n    dt_averaging_input_pr = {palm_parameter.profil_abtastung(mittel):.1f},",
            profile="'#u', '#v', '#theta', '#q', 'e'" if rans else "'#theta', '#q'",
            nxm=nx - 1, nym=ny - 1, nz=gitter["nz"], dx=dx, dz=gitter["dz"],
            lev=gitter["dz_stretch_level"], fak=gitter["dz_stretch_factor"],
            dzmax=gitter["dz_max"], origin=origin_profil, pt_surface=pt_surface, p_hpa=f.p_boden / 100.0,
            pt_mean=vorlauf["spinup_pt_mean_k"], pt_amp=vorlauf["spinup_pt_amplitude_k"], q=q,
            ug=ug, vg=vg,
            soil_t=namelist_liste(boden["schichten_k"], 2, 8), soil_rand=f"{boden['rand_k']:.2f}",
            windprofil=windprofil, lon=lon, lat=lat,
            mrtlev=mrt_ebene(gitter["dz"]), nzdo3d=nz_do3d(hm + relief, gitter),
        )
        p3d = palm_parameter.namelist(p3d, a.palm, a.modus, dauer_s)
        (job / "INPUT" / f"{a.fall}_p3d").write_text(p3d)
    elif reihe is not None:
        yaml = synthetic_yaml_reihe(reihe, f, a.fall, str(Path(a.jobs).expanduser()), von_utc, a.bis - a.von,
                                    gitter=gitter, winddamp=not a.ohne_winddamp, boden=a.palm,
                                    boden_t_k=boden["schichten_k"], richtung=richtung_stunden)
        yaml = yaml.replace("domain:\n", f"domain:\n    proj_palm: 'EPSG:{proj_epsg}'\n", 1)
        (job / f"{a.fall}.yaml").write_text(yaml)
    else:
        yaml = synthetic_yaml(f, a.fall, str(Path(a.jobs).expanduser()), tag, a.von, a.bis,
                              gitter=gitter, utc_versatz=a.utc_versatz, winddamp=not a.ohne_winddamp, boden=a.palm,
                              boden_t_k=boden["schichten_k"])
        yaml = yaml.replace("domain:\n", f"domain:\n    proj_palm: 'EPSG:{proj_epsg}'\n", 1)
        (job / f"{a.fall}.yaml").write_text(yaml)

    prozesse = None
    if palm_konfig is not None:                # Kernzahl nach Gebietsgröße (laufzeit.kerne_fuer_gebiet, creu 28.12.2026)
        from klimacheck_core import laufzeit, ressourcen
        try:
            hoechstens = ressourcen.kernanforderung(palm_konfig[1])
        except Meldung:                            # ohne gültiges -X kein Feld; der Start meldet es wie bisher
            hoechstens = None
        if hoechstens is not None:
            prozesse = laufzeit.kerne_fuer_gebiet(nx, ny, hoechstens)
    # Drucklöser (creu 28.12.2026, nur neue LES-Rezepte): nach der Prozesszahl dieses Baus, ausdrücklich in der Namelist
    if a.modus == "les":                       # ausdrücklich poisfft_sm unter 4 Prozessen: verweigert (creu 29.12.2026)
        fallrezept.druckloeser_prozesse_pruefen(getattr(a, "druckloeser", None), prozesse)
    psolver = fallrezept.druckloeser_waehlen(getattr(a, "druckloeser", None), prozesse) if a.modus == "les" else None
    p3d = None if a.modus != "les" else P3D.format(nxm=nx - 1, nym=ny - 1, nz=gitter["nz"], dx=dx, dz=gitter["dz"],
                     lev=gitter["dz_stretch_level"], fak=gitter["dz_stretch_factor"],
                     dzmax=gitter["dz_max"], origin=origin,
                     pt_mean=vorlauf["spinup_pt_mean_k"], pt_amp=vorlauf["spinup_pt_amplitude_k"],
                     lon=lon, lat=lat,
                     end_time=a.minuten * 60.0 if a.minuten else (a.bis - a.von) * 3600.0)
    schnittausgabe = None
    if p3d:
        p3d, schnittausgabe = les_schnittausgabe(p3d, gitter)
    if p3d and a.minuten and a.minuten * 60.0 < 3600.0:       # kurze Läufe: Ausgabe und Mittel am Ende
        dt = f"{a.minuten * 60.0:.1f}"
        for alt_z, neu_z in (("dt_data_output      = 3600.0", f"dt_data_output      = {dt}"),
                             ("dt_domask           = 3600.0", f"dt_domask           = {dt}"),
                             ("dt_data_output_av   = 3600.0, averaging_interval = 3600.0",
                              f"dt_data_output_av   = {dt}, averaging_interval = {dt}"),
                             ("dt_dopr             = 3600.0, averaging_interval_pr = 3600.0",
                              f"dt_dopr             = {dt}, averaging_interval_pr = {dt}")):
            assert alt_z in p3d, alt_z
            p3d = p3d.replace(alt_z, neu_z)
    strahlung = None
    if p3d and reihe is not None and reihe.sw is not None:     # gemessene Strahlung ab Startzeitpunkt
        strahlung = strahlung_reihe(reihe, tag + timedelta(hours=a.von - a.utc_versatz), a.bis - a.von)
        (job / f"{a.fall}_strahlung.json").write_text(json.dumps(strahlung, indent=1) + "\n", encoding="utf-8")
        alt_z = "    radiation_scheme     = 'clear-sky',\n"
        assert p3d.count(alt_z) == 1, "radiation_scheme in P3D"
        p3d = p3d.replace(alt_z, "    radiation_scheme     = 'external',      ! Vorlauf rechnet PALM clear-sky\n")
    if p3d and psolver is not None:
        p3d = p3d.replace("    fft_method           = 'fftw',\n",
                          f"    fft_method           = 'fftw',\n    psolver              = '{psolver}',\n", 1)
    if p3d and a.ensemble:
        p3d = p3d.replace("    humidity             = .T.,\n",
                          f"    humidity             = .T.,\n    ensemble_member_nr   = {a.ensemble},\n", 1)
    # Ausgabe nach Stufe (ADR 0006): LES ersetzt data_output durch die aufgelöste Auswahl; Oberfläche und RANS
    # schreiben die Stufe minimal schon mit P3D_PROFILE.
    kronen = hat_krone(ziel)
    standardfall = standardfaelle.bericht(a.palm)
    if standardfall and standardfall["kronen_pflicht"] and not kronen:      # Wald ohne Kronen: kein Bestandsklima
        raise Meldung("msg.case_build.standard_case_requires_canopy",
                      f"Standardfall {standardfall['code']} braucht Kronen; der statische Treiber enthält keine",
                      standard_case=standardfall["code"])
    ausgabe_auswahl, ausgabe_bericht = palm_ausgabe.aufloesen(a.palm.get("output_level"), a.modus, pflanzen=kronen)
    if p3d:
        p3d = palm_parameter.namelist(p3d, a.palm, a.modus, dauer_s)
        m = re.search(r"^\s*dt_data_output\s*=\s*([0-9.]+)", p3d, re.M)
        p3d = palm_ausgabe.p3d_setzen(p3d, ausgabe_auswahl, float(m.group(1)))
        (job / "INPUT" / f"{a.fall}_p3d").write_text(p3d)
    pcm = pcm_anpassen(job / "INPUT" / f"{a.fall}_p3d", ziel)
    if a.ohne_transpiration:
        pf = job / "INPUT" / f"{a.fall}_p3d"
        pf.write_text(pf.read_text().replace("    plant_canopy_transpiration = .T.,\n", ""))

    treiber = info.get("treiber") or {}
    anpassungen = [rauigkeit_meldung(b, gitter["dz"]) for b in treiber.get("rauigkeit_begrenzt", [])]
    anpassungen.extend(gruendach_meldung(b) for b in (treiber.get("paket_materialien") or {}).get("gruendach_unterbau", []))
    # Prüfbefunde Teil 2 (creu 28.12.2026): Hinweise in Oberfläche und Fall (B3, B7, B10)
    from klimacheck_core.meldungen import Meldung as _M
    for b in (erfassung_befunde if a.paket else []):            # A9: alte Erfassungsverstöße, kein Abbruch
        anpassungen.append(_M(b["code"], b["code"], **b.get("params", {})))
    schattendaecher = treiber.get("schattendaecher") or {}
    for dach in schattendaecher.get("hoehen", []):
        anpassungen.append(_M("msg.case_build.shade_roof_layers", "Schattendach auf dem vertikalen Modellraster",
                              entered_m=dach["unterkante_eingabe_m"], lower_m=dach["unterkante_modell_m"],
                              upper_m=dach["oberkante_modell_m"], cell_count=dach["zellen"]))
    if schattendaecher.get("palm_vorgabe_zellen"):
        anpassungen.append(_M("msg.case_build.shade_roof_bridge_default", "Schattendach mit PALM-Brückenvorgaben",
                              cell_count=schattendaecher["palm_vorgabe_zellen"]))
    if treiber.get("gruendach_bodenwerte") == "erste_flaeche":
        anpassungen.append(_M("msg.case_build.green_roof_soil_first_surface",
                              "PALM nimmt die Bodenwerte der Begrünung von der ersten Gebäudefläche je Prozess"))
    for hh in treiber.get("hecken_hoehen") or []:
        if hh["hoehe_gerechnet_m"] != hh["hoehe_m"]:
            anpassungen.append(_M("msg.case_build.hedge_height_layers",
                                  f"Hecke {hh['hoehe_m']} m gerechnet als {hh['hoehe_gerechnet_m']} m",
                                  height_m=hh["hoehe_m"], computed_height_m=hh["hoehe_gerechnet_m"], cell_count=hh["zellen"]))
    if boden.get("feuchte_begrenzt"):
        anpassungen.append(_M("msg.case_build.soil_moisture_capped", "Startfeuchte auf die Sättigung begrenzt",
                              entered=max(boden["feuchte_m3m3"]), saturation=boden["feuchte_saettigung_m3m3"],
                              soil_type=boden["bodentyp"]))
    zusammen = {
        "fallrezept": rezeptinfo,
        "laufkennzeichnung": kennzeichnung,
        "fall": a.fall, "quelle": a.quelle or a.paket, "art": "paket" if a.paket else "legacy_static",
        "standort": kopf.get("name") if a.paket else None,
        "szenario": a.szenario, "szenario_bericht": sz_bericht if a.paket else None,
        "szenario_paket": sz_paket,
        "domain_export": domain_export,
        "baeume_weggelassen": ([(b.x, b.y, b.herkunft) for b in weg]
                               if a.paket and a.unvollstaendige_baeume_weglassen else []),
        "h_max_m": hm, "h_max_szene_m": hm_szene, "stufe": a.stufe, "puffer_faktor": a.puffer, "pufferart": pufferart,
        "kontext_m": a.kontext, "kontext_zellen": ring if a.paket else None,
        "pcm_aktiv": pcm, "transpiration": pcm and not a.ohne_transpiration,
        "puffer_m": None if stetig is not None or rand else {"luv": luv, "lee": lee, "seite": seite}, "puffer": info,
        "rand_oberflaeche": rand_angabe,
        "windregel": windregel,
        "zellen": [nx, ny, gitter["nz"]], "dx_m": dx,
        "gitter": {k: float(v) for k, v in gitter.items() if k != "zu"},
        "les_ortszeit": [a.von, a.bis], "les_fenster_sonne": fenster,
        "origin_utc": origin_profil if a.modus != "les" else origin, "winddamp": a.modus != "rans" and not a.ohne_winddamp,
        "kern_orientierung": "PALM: Zeile 0 = Süden, Spalte 0 = Westen",
        "modus": a.modus, "pmeteo_noetig": a.modus == "les",
        "schnittausgabe": schnittausgabe,
        "ausgabe": ausgabe_bericht,
        "standardfall": standardfall,
        "ensemble": a.ensemble, "les_minuten": a.minuten,
        "oberflaechenvorlauf_s": spinup_h * 3600,
        "zeit_null_ortszeit": a.bis if a.modus == "oberflaeche" else a.von,
        "antrieb": {**{k: getattr(f, k) for k in (*ANTRIEB_FELDER, *palm_parameter.ANTRIEB.values(), "p_boden")},
                    # wind_10m = Wind in 10 m (bei anderer Bezugshöhe aus dem Log-Profil), wind_in_bezugshoehe = Rechenwert
                    # in wind_hoehe_m; antrieb.antrieb_aus_fall baut daraus den gerechneten Antrieb (Projektleiter
                    # 22.12.2026, B7); fehlt die Messhöhe in der Reihe, ist 10 m eine vermerkte Annahme (A3)
                    **antrieb_angabe(f),
                    "wind_hoehe_herkunft": ("Antriebswerte ohne Messreihe" if reihe is None else
                                            "Annahme 10 m: Windmesshöhe fehlt in der Messreihe (messhoehen_m.wind)"
                                            if reihe.wind_hoehe_annahme else "Messreihe, messhoehen_m.wind")},
        "druck": druck, "vorlauf_luft": vorlauf, "boden": boden,
        **({"erfassung_befunde": erfassung_befunde} if a.paket and erfassung_befunde else {}),
        "windprofil": wind_angabe if a.modus != "les" else None,
        "antrieb_zuordnung": zuordnung, "zelle_3034": fall_zelle,
        "antrieb_reihe": None if reihe is None else {
            "datei": a.antrieb_reihe, "standortfremd": zuordnung["standortfremd"] if zuordnung else None, "sha256": __import__("hashlib").sha256(Path(a.antrieb_reihe).read_bytes()).hexdigest(),
            "von_utc": reihe.zeiten[0].isoformat(), "bis_utc": reihe.zeiten[-1].isoformat(), **mindestwind,
            **strahlung_begrenzung(reihenkopf, zuordnung, lat, lon, strahlung),
            "strahlung": ("extern ab Startzeitpunkt, Vorlauf clear-sky" if strahlung else
                          "nicht verwendet (PALM clear-sky)" if reihe.sw is not None
                          else "keine in der Reihe, clear-sky")},
        "strahlung_noetig": strahlung is not None,
        "drehung_grad": szene.drehung_grad if a.paket else 0.0,
        "richtung_geografisch": (None if f.richtung is None
                                 else (f.richtung + (szene.drehung_grad if a.paket else 0.0)) % 360.0),
        "richtung_herkunft": None if reihenkopf is None else reihenkopf.get("richtung_herkunft"),
        "richtung_tag_vermerk": None if reihenkopf is None else reihenkopf.get("richtung_tag_vermerk"),
        "ortszeit": ortszeit_angabe(a.paket, tag, a.utc_versatz),
        "origin_lat": lat, "origin_lon": lon,
        "palm_anpassungen": [anpassung.objekt() for anpassung in anpassungen],
        # Nachweis der PALM-Quelltextkorrektur (USER_CODE); offen: Grund, warum sie erst vor dem Start folgt
        "palm_quelltext": quelltext,
        **({"palm_quelltext_offen": quelltext_offen} if quelltext_offen else {}),
    }
    if a.modus == "rans":
        zusammen["rans"] = {"closure": "tke-l", "end_time_s": dauer_s,
                            "forcing": "constant_profiles_periodic",
                            "wind": "log_profile_u_profile_v_profile, ug_vg_10m"}
    p3d_datei = job / "INPUT" / f"{a.fall}_p3d"
    yaml_datei = job / f"{a.fall}.yaml"
    zusammen["palm_parameter"] = {
        "eingestellt": a.palm,
        "eingabewerte": palm_parameter.eingabeuebersicht(
            zusammen, p3d_datei.read_text(encoding="utf-8"), yaml if a.modus == "les" else None),
        "namelist_sha256": fallrezept.sha256(p3d_datei),
        "palm_meteo_sha256": fallrezept.sha256(yaml_datei) if a.modus == "les" else None,
    }
    if prozesse is not None:
        zusammen["palm_prozesse"] = prozesse
    if psolver is not None:                    # nur neue LES-Rezepte; alte bauen bytegleich
        zusammen["druckloeser"] = {"psolver": psolver, "regel": a.druckloeser, "prozesse": prozesse,
                                   "poisfft_sm_ab": fallrezept.DRUCKLOESER_SM_AB}
    if "code_stand" in notizen:               # nur neue Rezepte (Laufkennung, creu 29.12.2026); alte bauen bytegleich
        from klimacheck_core.laufkennung import code_stand
        zusammen["code_stand_bau"] = code_stand()
    fremd = set(notizen) & set(zusammen)
    if fremd:
        raise ValueError(f"--notiz überschreibt Felder {sorted(fremd)}")
    zusammen.update(notizen)
    fallrezept.eingaben_pruefen(rezept)  # Auch Änderungen während des Baus nicht als konsistent protokollieren.
    if fft_angabe is not None:                 # nur neue Rezepte mit FFT-Anpassung (alte bauen bytegleich)
        zusammen["fft"] = fft_angabe
    datei = job / f"{a.fall}_fall.json"
    with TemporaryDirectory(dir=job, prefix=".fallbau-") as tmp:
        entwurf = Path(tmp) / datei.name
        entwurf.write_text(json.dumps(zusammen, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        entwurf.replace(datei)

    print(T("cli.case_build.case_in", case_id=a.fall, path=str(job)))
    for anpassung in anpassungen:
        print(T("cli.case_build.model_adjustment", text=_meldungstext(anpassung)))
    for n in quelltext:
        print(T("cli.case_build.palm_source", file=n["datei"], reason=T(f"report.sheet.model_adjustment.reason.{n['grund']}")))
    if quelltext_offen:
        print(T("cli.case_build.palm_source_open", reason=T(f"cli.case_build.palm_source_open.{quelltext_offen}")))
    if pufferart == "gleichmaessig":
        print(T("cli.case_build.buffer_uniform", h_max=f"{hm:.1f}", factor=f"{a.puffer:g}",
                **{s: f"{stetig['breite_m'][s]:.0f}" for s in SEITEN}))
    elif rand:
        print(T("cli.case_build.narrow_edge", **{s: f"{rand_angabe['rasen_m'][s]:g}" for s in SEITEN},
                **{f"{s}_context": f"{rand_angabe['umgebung_m'][s]:g}" for s in SEITEN}))
    elif stetig is not None:
        print(T("cli.case_build.buffer_continuous", h_max=f"{hm:.1f}",
                **{s: f"{stetig['breite_m'][s]:.0f}" for s in SEITEN}))
    else:
        print(T("cli.case_build.buffer", h_max=f"{hm:.1f}", windward=f"{luv:.0f}", leeward=f"{lee:.0f}", side=f"{seite:.0f}",
                roles=_rollen(info["rollen"])))
    if fft_angabe is not None:
        for k, v in fft_angabe["achsen"].items():
            print(T("cli.case_build.fft_axis", axis=k, adjustment=T(f"cli.case_build.fft.{fft_art}"),
                    requested=v["gewuenscht"], computed=v["gerechnet"], length=v["laenge"],
                    factors="·".join(str(p) for p in v["faktoren"]) or "1"))
        for h in fft_angabe["hinweise"]:
            print(T("cli.case_build.fft_large_deviation", axis=h["achse"], percent=f"{100 * h['abweichung']:+.1f}"))
    if pufferart == "gleichmaessig" and a.puffer < fallrezept.GLEICHMAESSIG_WARNUNG_N:
        print(T("cli.case_build.uniform_buffer_small", factor=f"{a.puffer:g}"))
    gittertext = T("cli.case_build.grid", nx=nx, ny=ny, nz=gitter["nz"], fine_to=gitter["fein_bis"],
                   top=f"{gitter['oberrand']:.1f}")
    if gitter.get("relief"):
        gittertext += T("cli.case_build.grid_relief", relief=f"{gitter['relief']:.1f}")
    print(gittertext)
    if a.modus == "oberflaeche":
        print(T("cli.case_build.surface_mode", hours=f"{spinup_h:g}", hour=a.bis))
    else:
        print(T("cli.case_build.les_window", mode=a.modus.upper(), start=a.von, end=a.bis, origin=str(origin), hours=f"{spinup_h:g}"))
    return zusammen


if __name__ == "__main__":
    try:
        main()
    except Meldung as fehler:
        print(_meldungstext(fehler), file=sys.stderr)    # lesbar in der Sprache des Laufs
        print(prozesszeile(fehler), file=sys.stderr)
        sys.exit(1)
