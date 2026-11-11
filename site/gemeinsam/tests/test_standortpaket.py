"""Export Helios-Kartierung -> Standortpaket, offline mit synthetischen Ebenen."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import importlib.util as _iu
_FEHLT = [m for m in ("fiona", "rasterio", "geopandas") if _iu.find_spec(m) is None]
if _FEHLT:
    raise unittest.SkipTest(f"braucht {_FEHLT} (auf dem Rechenrechner mit der Repo-venv ausführen)")
import fiona
import numpy as np
from shapely.geometry import MultiPolygon, Point, box, mapping

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE / "scripts"))
sys.path.insert(0, str(REPO / "core"))
import gpkg_anlegen  # noqa: E402
import modellkarte_aktualisieren as mk  # noqa: E402
import standortpaket_exportieren as ex  # noqa: E402
import hof_eintragen  # noqa: E402
from klimacheck_core import palm_treiber  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket  # noqa: E402

X, Y = mk.AOI[:2]


def schreibe(gpkg, ebene, geom, **props):
    with fiona.open(gpkg, "a", layer=ebene) as db:
        felder = db.schema["properties"]
        db.write({"geometry": mapping(geom), "properties": {k: props.get(k) for k in felder}})


class TestStandortpaket(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.gpkg = gpkg_anlegen.anlegen(self.root / "data" / "helios_kartierung.gpkg")
        self.orig = (mk.GPKG, mk.OUT)
        mk.GPKG, mk.OUT = self.gpkg, self.gpkg.parent
        schreibe(self.gpkg, "gebauede_amtlich", MultiPolygon([box(X + 40, Y + 40, X + 60, Y + 60)]),
                 objekt_id="G1", quelle="Geobasis NRW LoD2 CityGML", hoehe_m=10.0)
        schreibe(self.gpkg, "belag_edit", MultiPolygon([box(X + 10, Y + 70, X + 30, Y + 90)]),
                 klasse="boden", material="asphalt", quelle="MANUELL", pruefstatus="geprüft")
        schreibe(self.gpkg, "kronen_edit", MultiPolygon([Point(X + 30, Y + 20).buffer(4)]),
                 typ="Laubbaum", hoehe_m=12.0, unterkante_m=3.0, lad_profil="mittel")
        schreibe(self.gpkg, "baeume_edit", Point(X + 30, Y + 20), art="Tilia", hoehe_m=12.0)

    def tearDown(self):
        mk.GPKG, mk.OUT = self.orig
        self.tmp.cleanup()

    def export(self, **kw):
        mk.effective_and_report()
        return ex.exportieren(self.gpkg, self.root / "paket", ausschnitt=(X + 0.3, Y + 0.3, X + 100, Y + 100),
                              kern=(X + 20, Y + 20, X + 80, Y + 80), **kw)

    def test_vollstaendig_verwendbar(self):
        b = self.export()
        self.assertEqual(b["befunde_pruefe"], [])
        self.assertTrue(b["verwendbar"])
        s = lade_paket(self.root / "paket")
        self.assertEqual(s.form, (100, 100))
        self.assertAlmostEqual(s.x0, X)
        self.assertAlmostEqual(s.y0, Y)
        geb = s.gebaeude_hoehe > 0
        self.assertEqual(int(geb.sum()), 400)
        self.assertTrue(np.all(s.gebaeude_hoehe[geb] == 10))
        self.assertTrue(np.all(s.boden_code[geb] == 0))
        self.assertTrue(np.all(s.herkunft[geb] == 2))
        asphalt = s.boden_code == 4
        self.assertEqual(int(asphalt.sum()), 400)
        self.assertTrue(np.all(s.herkunft[asphalt] == 1))
        self.assertTrue(np.all(s.herkunft[s.boden_code == 1] == 3))
        self.assertEqual(len(s.baeume), 1)
        baum = s.baeume[0]
        self.assertAlmostEqual(baum.kronenradius, 4.0, delta=0.05)
        self.assertEqual((baum.hoehe, baum.kronenansatz, baum.dichte), (12.0, 3.0, "mittel"))
        self.assertIn("baeume_edit", baum.herkunft)
        kopf = json.loads((self.root / "paket" / "paket.json").read_text(encoding="utf-8"))
        self.assertEqual(kopf["dynamik_ausdehnung"], [20, 80, 20, 80])
        self.assertEqual(kopf["epsg"], 25832)
        erg = palm_treiber.pids_felder(s, lade_katalog())
        self.assertEqual(erg["bericht"]["baeume_verwendet"], 1)
        self.assertEqual(erg["bericht"]["gebaeude_anzahl"], 1)

    def test_fehlendes_wird_gemeldet_nicht_ergaenzt(self):
        schreibe(self.gpkg, "gebauede_amtlich", MultiPolygon([box(X + 70, Y + 40, X + 80, Y + 50)]),
                 objekt_id="G2", quelle="Geobasis NRW LoD2 CityGML", hoehe_m=None)
        schreibe(self.gpkg, "baeume_edit", Point(X + 85, Y + 85), art="Acer", hoehe_m=9.0, krone_m=6.0)
        b = self.export()
        self.assertFalse(b["verwendbar"])
        self.assertEqual(b["gebaeude_ohne_hoehe"], ["G2"])
        self.assertEqual(b["zellen_ohne_gebaeude_und_material"], 100)
        self.assertEqual(b["baeume_unvollstaendig"], 1)
        text = " ".join(b["befunde_pruefe"])
        self.assertIn("ohne Gebäude und ohne Material", text)
        self.assertIn("fehlende Angaben", text)
        s = lade_paket(self.root / "paket")
        acer = [t for t in s.baeume if abs(t.x - (X + 85)) < 1e-6][0]
        self.assertAlmostEqual(acer.kronenradius, 3.0)
        self.assertIsNone(acer.kronenansatz)
        self.assertIsNone(acer.dichte)

    def test_referenzbaeume_nur_auf_wunsch(self):
        schreibe(self.gpkg, "stadtbaeume", Point(X + 60, Y + 80), objekt_id="S1", hoehe_m=15.0, krone_m=8.0)
        self.assertEqual(self.export()["baeume"], 1)
        self.assertEqual(self.export(referenzbaeume=True)["baeume"], 2)

    def test_kern_aus_ebene_mit_rand(self):
        schreibe(self.gpkg, "campus_edit", MultiPolygon([box(X + 20.2, Y + 20.2, X + 79.6, Y + 79.6)]), name="Hof")
        ziel = self.root / "paket2"
        rc = ex.main(["--gpkg", str(self.gpkg), "--ziel", str(ziel), "--kern-ebene", "campus_edit", "--rand", "10"])
        self.assertEqual(rc, 0)
        kopf = json.loads((ziel / "paket.json").read_text(encoding="utf-8"))
        self.assertEqual((kopf["spalten"], kopf["zeilen"]), (80, 80))      # Kern 20..80 eingerastet, ±10 m
        self.assertEqual(kopf["dynamik_ausdehnung"], [10, 70, 10, 70])

    def test_hof_heliosschule(self):
        for _ in range(2):                                                   # wiederholbar, ein Objekt
            info = hof_eintragen.eintragen(self.gpkg)
        with fiona.open(self.gpkg, layer="campus_edit") as db:
            self.assertEqual(len(db), 1)
        self.assertAlmostEqual(info["flaeche_m2"], 13410.4, delta=0.5)        # Gaußsche Flächenformel der 4 Ecken
        ziel = self.root / "paket_hof"
        self.assertEqual(ex.main(["--gpkg", str(self.gpkg), "--ziel", str(ziel), "--kern-ebene", "campus_edit"]), 0)
        kopf = json.loads((ziel / "paket.json").read_text(encoding="utf-8"))
        # Gebiet = Hof ± 50 m, auf ganze Meter: Ursprung (353240, 5646086), 254 x 277 m.
        # Spalten floor(50,54)=50 .. ceil(203,93)=204, Zeilen von Süden floor(50,05)=50 .. ceil(226,05)=227
        self.assertEqual(mk.AOI, (353240.0, 5646086.0, 353494.0, 5646363.0))
        self.assertEqual((kopf["spalten"], kopf["zeilen"]), (254, 277))
        self.assertEqual(kopf["dynamik_ausdehnung"], [277 - 227, 277 - 50, 50, 204])

    def test_gebiet_aktualisieren(self):
        alt = self.root / "alt.gpkg"
        gpkg_anlegen.anlegen(alt, aoi=(353178.21, 5646128.84, 353778.21, 5646728.84))
        self.assertTrue(gpkg_anlegen.gebiet_aktualisieren(alt))
        self.assertFalse(gpkg_anlegen.gebiet_aktualisieren(alt))
        for ebene in ("gebietsgrenze", "basis_default"):
            with fiona.open(alt, layer=ebene) as db:
                f = list(db)
            self.assertEqual(len(f), 1)
            from shapely.geometry import shape
            self.assertEqual(tuple(round(v, 3) for v in shape(f[0]["geometry"]).bounds), mk.AOI)
        self.assertEqual(f[0]["properties"]["material"], "pflaster_standard")

    def test_gpkg_wird_nicht_ueberschrieben(self):
        with self.assertRaises(FileExistsError):
            gpkg_anlegen.anlegen(self.gpkg)

    def test_ausschnitt_ausserhalb(self):
        with self.assertRaises(ValueError):
            ex.gitter(mk.AOI, (X - 10, Y, X + 50, Y + 50))


if __name__ == "__main__":
    unittest.main()
