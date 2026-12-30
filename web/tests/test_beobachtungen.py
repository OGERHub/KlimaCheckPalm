from datetime import date
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
from netCDF4 import Dataset
from pyproj import Transformer

from klimacheck_core.meldungen import Meldung
from klimacheck_core.standort import Standort
from klimacheck_web import beobachtungen as b


class Beobachtungen(unittest.TestCase):
    def test_import_erhaelt_rohdaten_und_prueft_utc(self):
        roh = ",".join(b.FELDER) + "\nA,7,50,2,ta2m,degC,2026-06-27T11:00:00+02:00,1800,26.5\n"
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp)
            herkunft = {"quelle": "Übungsreihe", "synthetisch": True}
            erste = b.ablegen(pfad, roh, herkunft)
            self.assertEqual(b.ablegen(pfad, roh, herkunft), erste)
            self.assertEqual(b.katalog(pfad), [erste])
            gespeicherte_herkunft, zeilen = b.daten(pfad, erste["id"])
            self.assertEqual(zeilen[0]["time_utc"], "2026-06-27T09:00:00+00:00")
            self.assertTrue(gespeicherte_herkunft["synthetisch"])
            csv = pfad / erste["id"] / "beobachtungen.csv"
            self.assertEqual(csv.read_bytes(), roh.encode())
            csv.write_text(roh + "\n")
            with self.assertRaises(Meldung) as e:
                b.daten(pfad, erste["id"])
            self.assertEqual(e.exception.code, "msg.observations.checksum")
        for text in (roh.replace("+02:00", ""), roh + roh.splitlines()[1], roh.replace("26.5", "nan")):
            with self.assertRaises(Meldung):
                b.lesen(text)

    def test_beispiel_liegt_im_kerngitter(self):
        ort = Standort("humf_demo", 50, 7, 25832, 350000., 5600000., 1.,
                      np.zeros((3, 5)), np.ones((3, 5), int), np.ones((3, 5), int))
        werte = b.lesen(b.beispiel(ort, date(2026, 6, 27)))
        self.assertEqual({z["sensor"] for z in werte}, {"demo_1", "demo_2"})
        self.assertEqual(len({(z["lat_deg"], z["lon_deg"]) for z in werte}), 2)
        self.assertTrue(all(z["quantity"] == "tsurf" and z["interval_s"] == 0 for z in werte))

    def test_vergleich_prueft_drehung_utc_hoehe_und_mittelung(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            (job / "INPUT").mkdir()
            (job / "OUTPUT").mkdir()
            bau = {"modus": "les", "dx_m": 2, "drehung_grad": 30}
            (job / "fall_fall.json").write_text(json.dumps(bau))
            np.save(job / "fall_kern.npy", np.ones((2, 2), bool))
            with Dataset(job / "INPUT" / "fall_static", "w") as nc:
                nc.origin_x, nc.origin_y, nc.rotation_angle = 350000., 5600000., 30.
                nc.createVariable("crs", "i4").epsg_code = "EPSG:25832"
            with Dataset(job / "OUTPUT" / "fall_av_xy.000.nc", "w") as nc:
                for name, length in (("time", 1), ("zu", 1), ("y", 2), ("x", 2), ("limits", 2)):
                    nc.createDimension(name, length)
                t = nc.createVariable("time", "f8", ("time",))
                t.units = "seconds since 2026-06-27 08:00:00 +00:00"
                t.bounds = "interval"
                t[:] = 3600.
                nc.createVariable("interval", "f8", ("time", "limits"))[:] = [[1800., 3600.]]
                a = nc.createVariable("ta_2m*_xy", "f8", ("time", "zu", "y", "x"))
                a.units = "degree_Celsius"
                a[:] = [[[[20, 23], [27, 29]]]]
            winkel = math.pi / 6
            ost = 350000 + 3*math.cos(winkel) + math.sin(winkel)
            nord = 5600000 - 3*math.sin(winkel) + math.cos(winkel)
            lon, lat = Transformer.from_crs(25832, 4326, always_xy=True).transform(ost, nord)
            daten = dict(sensor="A", lon_deg=lon, lat_deg=lat, height_m=2., quantity="ta2m",
                         time_utc="2026-06-27T11:00:00+02:00", interval_s=1800, value=21.)
            result = b.vergleichen(job, "fall", bau, [daten, {**daten, "height_m": 1.5},
                                  {**daten, "interval_s": 0}, {**daten, "lon_deg": lon + 0.1}], "ta2m")
            self.assertEqual(result[0]["model"], 23.)
            self.assertEqual(result[0]["model_minus_observed"], 2.)
            self.assertEqual([z["reason"] for z in result], [None, "height", "time", "outside"])
            out = b.vergleichen(job, "fall", {**bau, "modus": "oberflaeche"}, [daten], "ta2m")
            self.assertEqual(out[0]["reason"], "quantity")
            spaeter = {**daten, "time_utc": "2026-06-27T09:00:11+00:00"}
            ohne = b.vergleichen(job, "fall", bau, [spaeter], "ta2m")[0]
            mit = b.vergleichen(job, "fall", bau, [spaeter], "ta2m", toleranz_s=12)[0]
            self.assertEqual(ohne["reason"], "time")
            self.assertEqual(mit["model_time_utc"], "2026-06-27T09:00:00+00:00")
            self.assertEqual(mit["time_offset_s"], -11)

            # Gleiche Uhrzeit und gleicher Bandindex, aber verschiedene Messdauern.
            with Dataset(job / "OUTPUT" / "fall_xy.000.nc", "w") as nc:
                for name, laenge in (("time", 1), ("zu", 1), ("y", 2), ("x", 2)):
                    nc.createDimension(name, laenge)
                t = nc.createVariable("time", "f8", ("time",))
                t.units = "seconds since 2026-06-27 08:00:00 +00:00"
                t[:] = 3600.
                a = nc.createVariable("ta_2m*_xy", "f8", ("time", "zu", "y", "x"))
                a.units = "degree_Celsius"
                a[:] = 27.
            punkt = {**daten, "interval_s": 0}
            paar = b.vergleichen(job, "fall", bau, [daten, punkt], "ta2m")
            self.assertEqual([r["model"] for r in paar], [23., 27.])
            self.assertEqual([r["time_offset_s"] for r in paar], [0., 0.])
            # Nutzerweg: CSV speichern, erneut einlesen und mit beiden Ausgaben vergleichen.
            roh = ",".join(b.FELDER) + "\n" + "".join(
                f"A,{lon!r},{lat!r},2,ta2m,degC,2026-06-27T11:00:00+02:00,{intervall},21\n"
                for intervall in (1800, 0))
            ordner = job / "messungen"
            herkunft = {"quelle": "Synthetische Messvergleichsprobe", "synthetisch": True}
            gespeichert = b.ablegen(ordner, roh, herkunft)
            self.assertEqual(b.ablegen(ordner, roh, herkunft), gespeichert)
            _, wieder = b.daten(ordner, b.katalog(ordner)[0]["id"])
            erneut = b.vergleichen(job, "fall", bau, wieder, "ta2m")
            self.assertEqual([r["model"] for r in erneut], [23., 27.])
            self.assertEqual([r["model_minus_observed"] for r in erneut], [2., 6.])
            self.assertEqual((ordner / gespeichert["id"] / "beobachtungen.csv").read_bytes(), roh.encode())
            # Die Mitteldatei enthält nur noch eine andere Größe.
            with Dataset(job / "OUTPUT" / "fall_av_xy.000.nc", "r+") as nc:
                nc.renameVariable("ta_2m*_xy", "theta_xy")
            paar = b.vergleichen(job, "fall", bau, [daten, punkt], "ta2m")
            self.assertIsNone(paar[0]["model"])
            self.assertEqual(paar[1]["model"], 27.)



if __name__ == "__main__":
    unittest.main()
