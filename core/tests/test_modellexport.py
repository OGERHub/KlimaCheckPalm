"""Export gegen analytische Zellgeometrie, Originalbytes und Materialzuordnung."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

import numpy as np
from netCDF4 import Dataset

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/"core"))
sys.path.insert(0,str(Path(__file__).parent))
from klimacheck_core import modellexport as ex
from klimacheck_core.standort import Baum, lade_katalog
from referenz_prueffaelle import paket


class Modellexport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.s = paket(drehung=90.)
        self.s.baeume = [Baum(1001.,2002.,8.,2.,1.,"mittel")]
        self.s.gelaende = np.arange(20,dtype="float32").reshape(4,5)
        self.k = lade_katalog()
        self.nc = ex.domain_schreiben(self.r/"domain.nc",self.s,self.k,metadaten={"test":"ä"})

    def test_netcdf_alle_felder_datentypen_und_georeferenz(self):
        s,k,m = ex.domain_laden(self.nc)
        self.assertEqual((k,m),(self.k,{"test":"ä"}))
        for name,value in vars(self.s).items():
            if isinstance(value,np.ndarray):
                np.testing.assert_array_equal(value,getattr(s,name))
                self.assertEqual(value.dtype,getattr(s,name).dtype)
            else:
                self.assertEqual(value,getattr(s,name))
        with Dataset(self.nc) as src:
            # 90°: Modell-Ost zeigt nach Süden, Modell-Nord nach Osten.
            self.assertAlmostEqual(float(src["ost"][0,0]),1003.5)
            self.assertAlmostEqual(float(src["nord"][0,0]),1999.5)
            self.assertEqual(src["domain/gebaeude_hoehe"].units,"m_ueber_Grund")
        with self.assertRaises(FileExistsError):
            ex.domain_schreiben(self.nc,self.s,self.k)

    def test_gpkg_zellen_und_materialverknuepfung(self):
        import fiona
        from shapely.geometry import shape
        p = ex.domain_gpkg(self.r/"domain.gpkg",self.nc)
        self.assertTrue({"modellzellen","domain","baeume","pflanzen","materialien","metadaten"} <= set(fiona.listlayers(p)))
        with fiona.open(p,layer="modellzellen") as src:
            self.assertEqual(len(src),20)
            first = next(iter(src))
            self.assertEqual(first["properties"]["wand_ref"],"paket:gebaeude:1")
            self.assertEqual(first["properties"]["dach_ref"],"paket:gebaeude:1")
            self.assertAlmostEqual(shape(first["geometry"]).area,1.)
            self.assertEqual(tuple(shape(first["geometry"]).bounds),(1003.,1999.,1004.,2000.))
            self.assertEqual(src.crs.to_epsg(),32632)
        with sqlite3.connect(p) as db:
            raw = db.execute("SELECT definition_json FROM materialien WHERE referenz='paket:gebaeude:2'").fetchone()[0]
            self.assertEqual(json.loads(raw),self.s.materialien["gebaeude"]["2"])
        with fiona.open(p,layer="domain") as src:
            self.assertAlmostEqual(shape(next(iter(src))["geometry"]).area,20.)

    def job(self,modus="les"):
        job = self.r/"fall"; inp = job/"INPUT"; inp.mkdir(parents=True)
        (job/"fall_rezept.json").write_text('{"test":"ä"}')
        (job/"fall_fall.json").write_text(json.dumps({"modus":modus}))
        (job/"fall_strahlung.json").write_text('{"rad_sw_in":[1,2]}')
        (inp/"fall_p3d").write_bytes(b"&initialization_parameters\n/\n")
        (job/"fall_domain.nc").write_bytes(self.nc.read_bytes())
        if modus=="les":                               # PALM-Quelltextkorrektur gehört ins Vollarchiv (creu 24.12.2026)
            (job/"USER_CODE").mkdir()
            (job/"USER_CODE"/"synthetic_turbulence_generator_mod.f90").write_bytes(b"    !GCC$ NOVECTOR\n")
        for name in ("static","dynamic"):
            with Dataset(inp/f"fall_{name}","w",format="NETCDF3_64BIT_OFFSET" if name=="static" else "NETCDF4") as out:
                out.createDimension("time",None)
                out.createDimension("x",3)
                v = out.createVariable("packed","i2",("time","x"),fill_value=-99)
                v.scale_factor = .01;v.add_offset = 250.;v.units = "K"
                v.set_auto_maskandscale(False);v[:]=np.array([[1,2,-99],[3,4,5]],dtype="int16")
                out.createVariable("scalar","f8")[()] = 2.
        return job

    def test_vollarchiv_bytegetreu_und_native_gruppen(self):
        job = self.job()
        sources = {p.relative_to(job).as_posix():p.read_bytes() for p in job.rglob("*") if p.is_file()}
        p = ex.eingaben_schreiben(self.r/"alle.nc",job,"fall")
        with Dataset(p) as out:
            manifest = json.loads(out.manifest_json)
            self.assertEqual({r["pfad"] for r in manifest},set(sources))
            self.assertIn("USER_CODE/synthetic_turbulence_generator_mod.f90",{r["pfad"] for r in manifest})
            for group in out.groups["dateien"].groups.values():
                raw = group["inhalt"][:].tobytes()
                self.assertEqual(raw,sources[group.pfad])
                self.assertEqual(hashlib.sha256(raw).hexdigest(),group.sha256)
            group = out["modell/dynamic"]
            self.assertTrue(group.dimensions["time"].isunlimited())
            v = group["packed"];v.set_auto_maskandscale(False)
            np.testing.assert_array_equal(v[:],[[1,2,-99],[3,4,5]])
            self.assertEqual(v.units,"K")
            self.assertEqual(v._FillValue,-99)
            self.assertEqual(v.scale_factor,.01)
            self.assertEqual(out["modell/domain/domain/gelaende"].grid_mapping,"/modell/domain/crs")
        self.assertEqual(sources,{p.relative_to(job).as_posix():p.read_bytes() for p in job.rglob("*") if p.is_file()})

    def test_les_ohne_meteotreiber_ist_unvollstaendig(self):
        job = self.job()
        (job/"INPUT/fall_dynamic").unlink()
        with self.assertRaisesRegex(ValueError,"Meteotreiber"):
            ex.eingaben_schreiben(self.r/"alle.nc",job,"fall")
        self.assertFalse((self.r/"alle.nc").exists())

    def test_kopierbloecke_bleiben_begrenzt(self):
        form = (3,80,120,150)
        count = 0
        for block in ex._bloecke(form,8):
            n = np.prod([s.stop-s.start for s in block])
            self.assertLessEqual(n*8,ex.BLOCK)
            count += n
        self.assertEqual(count,np.prod(form))


if __name__ == "__main__":
    unittest.main()
