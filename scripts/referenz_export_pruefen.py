#!/usr/bin/env python3
"""Kleine synthetische Export-/Transportprüfung; kein PALM-/pmeteo-Modellstart.

Alle Geometrie-/Wetterwerte sind künstliche Prüfvorgaben, keine Standortmessung.
Schreibt ausschließlich in einen neuen Zielordner außerhalb des Repositorys.
"""
from __future__ import annotations

from dataclasses import fields
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(REPO / "validation/palm/les_tag"))


def szene(kante_m=50):
    from klimacheck_core.standort import Baum, Standort, modell_zu_welt
    if isinstance(kante_m, bool) or not isinstance(kante_m, int) or not 8 <= kante_m <= 50:
        raise ValueError("Synthetische Kantenlänge: ganze Meter zwischen 8 und 50")
    n = kante_m
    geb = np.zeros((n,n),dtype="float32")
    geb[n//5:n//2,n//5:n//2] = 8.
    boden = np.full((n,n),4,dtype="int32")
    boden[:,n//2:] = 3
    boden[geb>0] = 0
    s = Standort("synthetische_exportreferenz",50.9,6.9,25832,350000.,5640000.,1.,geb,
                 boden,np.full((n,n),2,dtype="uint8"),drehung_grad=90.)
    s.gelaende = np.repeat((np.arange(n,dtype="float32")*.02)[:,None],n,axis=1)
    s.veg_typ = np.zeros((n,n),dtype="uint8")
    s.veg_typ[-2:,:2] = 2
    s.veg_hoehe = np.where(s.veg_typ==2,2.,0.).astype("float32")
    s.veg_lad = np.where(s.veg_typ==2,1.5,0.).astype("float32")
    s.gruen_dach = np.where(geb>0,.3,0.).astype("float32")
    x,y = modell_zu_welt(s,.7*n,.7*n)
    s.baeume = [Baum(float(x),float(y),6.,2.,1.,"mittel","synthetische Prüfvorgabe")]
    return s


def durchlauf(ziel, kante_m=50):
    import fiona
    from netCDF4 import Dataset
    from shapely.geometry import shape
    import fall_bauen
    from klimacheck_core import modellexport as ex
    from klimacheck_core.ablage import sha256
    from klimacheck_core.palm_treiber import pids_felder
    from klimacheck_core.referenzvergleich import palm_parallel, vergleiche_felder
    from klimacheck_core.referenzzustand import aufloesen
    from klimacheck_core.standort import lade_katalog, schreibe_paket
    ziel = Path(ziel).resolve()
    if ziel.is_relative_to(REPO):
        raise ValueError("Prüfdateien gehören außerhalb des Code-Repositorys")
    s = szene(kante_m)
    ziel.mkdir(parents=True,exist_ok=False)
    katalog = lade_katalog()
    db = json.loads((REPO/"core/klimacheck_core/materialdatenbank.json").read_text())
    fall = "synthetisch_export"
    # Die Ladegrenze selbst sperren, auch wenn KC_PALM_CSD aus der Umgebung stammt.
    with patch("klimacheck_core.palm_baum._vegetation",side_effect=RuntimeError("Externe Pflanzenvorlagen im Referenzrezept gesperrt")):
        schreibe_paket(s,ziel/"paket")
        f = fall_bauen.main(["--paket",str(ziel/"paket"),"--jobs",str(ziel/"jobs"),"--fall",fall,
                            "--modus","oberflaeche","--von","8","--bis","10","--zweck","Technischer Exportvergleich"])
        job = ziel/"jobs"/fall
        domain = job/f"{fall}_domain.nc"
        original = {p.relative_to(job).as_posix():sha256(p) for p in job.rglob("*") if p.is_file()}
        kopie,k,_ = ex.domain_laden(domain)
        raster = {fld.name:getattr(kopie,fld.name) for fld in fields(kopie) if isinstance(getattr(kopie,fld.name),np.ndarray)}
        referenz = aufloesen(kopie,k,db)
        parallel = palm_parallel(kopie,referenz,dz=1.)
        # Der NetCDF-Rundlauf wird zusätzlich gegen die ursprüngliche Vorgabe geprüft.
        transport = vergleiche_felder(pids_felder(s,katalog,dz=1.)["felder"],pids_felder(kopie,k,dz=1.)["felder"])
        gpkg = ex.domain_gpkg(ziel/"domain.gpkg",domain)
        wieder = {name:np.zeros_like(a) for name,a in raster.items()}
        max_pos, area, count, positions = 0.,0.,0,set()
        with fiona.open(gpkg,layer="modellzellen") as src:
            for feature in src:
                p = feature["properties"]
                i,j = p["zeile"],p["spalte"]
                positions.add((i,j));count += 1
                geo = shape(feature["geometry"])
                area += geo.area
                # Analytische 90°-Geometrie, unabhängig von der Exporttransform-Funktion.
                expected_x, expected_y = s.x0+(kante_m-i-.5),s.y0-(j+.5)
                max_pos = max(max_pos,abs(geo.centroid.x-expected_x),abs(geo.centroid.y-expected_y))
                for name in wieder:
                    wieder[name][i,j] = p[name]
        gis = vergleiche_felder(raster,wieder)
        archive = ex.eingaben_schreiben(ziel/"modelleingaben.nc",job,fall)
        bytes_ok = True
        with Dataset(archive) as nc:
            manifest = json.loads(nc.manifest_json)
            for group in nc.groups["dateien"].groups.values():
                h = hashlib.sha256()
                v = group["inhalt"]
                for offset in range(0,len(v),ex.BLOCK):
                    h.update(v[offset:offset+ex.BLOCK].tobytes())
                bytes_ok = bytes_ok and h.hexdigest()==original[group.pfad]==group.sha256
            with Dataset(job/"INPUT"/f"{fall}_static") as static:
                native = vergleiche_felder({name:v[:] for name,v in static.variables.items()},
                                          {name:v[:] for name,v in nc["modell/static"].variables.items()})
        unveraendert = original=={p.relative_to(job).as_posix():sha256(p) for p in job.rglob("*") if p.is_file()}
    tests = [parallel,transport,gis,native]
    bestanden = all(r["abweichend"]==r["fehlt"]==0 for r in tests) and bytes_ok and unveraendert and \
                 count==len(positions)==kante_m**2 and abs(area-kante_m**2)<1e-8 and max_pos<1e-8
    code = ["scripts/referenz_export_pruefen.py","core/klimacheck_core/modellexport.py",
            "core/klimacheck_core/referenzvergleich.py","core/klimacheck_core/referenzzustand.py",
            "core/klimacheck_core/palm_treiber.py","core/klimacheck_core/materialdatenbank.json",
            "validation/palm/les_tag/fall_bauen.py"]
    report = dict(datum_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        codebasis_commit=subprocess.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip(),
        code_dateien_sha256={name:sha256(REPO/name) for name in code},
        bestanden=bool(bestanden),domain_m=[kante_m,kante_m],modellstart=False,
        vorgaben="Vollständig synthetische Geometrie und Wettervorgabe; keine Messwerte",
        referenzadapter=parallel,netcdf_transport=transport,gpkg_raster=gis,archiv_static=native,
        gpkg_geometrie=dict(zellen=count,eindeutige_zellen=len(positions),flaeche_m2=area,max_positionsfehler_m=max_pos),
        archiv=dict(dateien=len(manifest),originalbytes_geprueft=bytes_ok,quellen_unveraendert=unveraendert),
        fall_domain_sha256=f["domain_export"]["sha256"],
        dateien={p.name:sha256(p) for p in (gpkg,archive)},
        grenze="Transport-/Exportparität mit demselben vorhandenen PALM-Adapter; keine unabhängige physikalische Validierung, kein LES-/pmeteo-Lauf und kein realer Standortvergleich")
    (ziel/"bericht.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ziel",required=True,type=Path)
    parser.add_argument("--kante-m",default=50,type=int)
    args = parser.parse_args()
    report = durchlauf(args.ziel,args.kante_m)
    print(f"{'Bestanden' if report['bestanden'] else 'FEHLER'}: {args.ziel}/bericht.json; kein Modellstart")
    return 0 if report["bestanden"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
