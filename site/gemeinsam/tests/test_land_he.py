"""Landesadapter Hessen am Standort Steinmühle: Konfiguration, Gebiet, Mitte, ALKIS-Featuretyp, Gebäudezeilen (offline)."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

GEMEINSAM = Path(__file__).resolve().parents[1]
SKRIPTE = GEMEINSAM / "scripts"
HIER = Path(__file__).resolve().parent / "standort_he"   # Prüfstandort: Kopie von standort.json und Hof aus
#   <KC_DATEN>/projekte/opendata_steinmuehle/eingaben (Stand 14.11.2026); die Daten selbst liegen im Datenordner


def _fehlt(*module):
    import importlib.util
    return [m for m in module if importlib.util.find_spec(m) is None]


GEO = _fehlt("fiona", "geopandas", "shapely", "pyproj", "requests")


class Konfig(unittest.TestCase):
    def _lauf(self, code):
        env = dict(os.environ, KC_SITE_ROOT=str(HIER))
        aus = subprocess.run([sys.executable, "-c", code], cwd=SKRIPTE, env=env, capture_output=True, text=True)
        self.assertEqual(aus.returncode, 0, aus.stderr)
        return json.loads(aus.stdout)

    def test_kc_site_root_lenkt_um(self):
        name, gpkg, hof, land = self._lauf(
            "import standort_konfig as k, json;"
            "print(json.dumps([k.KONFIG['name'], k.GPKG.name, k.HOF.name, k.KONFIG['land']]))")
        self.assertEqual((name, gpkg, hof, land),
                         ("OpenData_Steinmuehle", "steinmuehle_kartierung.gpkg", "hof_steinmuehle.geojson", "HE"))

    @unittest.skipIf(GEO, f"fehlt: {GEO}")
    def test_aoi_aus_hof_und_puffer(self):
        aoi = self._lauf("import import_referenzen as imp, json; print(json.dumps(list(imp.AOI)))")
        self.assertEqual(aoi, [482611.0, 5624035.0, 483212.0, 5624636.0])        # 600 m um die Mitte

    def test_ohne_umlenkung_helios(self):
        env = {k: v for k, v in os.environ.items() if k != "KC_SITE_ROOT"}
        aus = subprocess.run([sys.executable, "-c", "import standort_konfig as k; print(k.KONFIG['name'])"],
                             cwd=SKRIPTE, env=env, capture_output=True, text=True)
        self.assertEqual(aus.stdout.strip(), "heliosschule_koeln", aus.stderr)


class Gebiet(unittest.TestCase):
    """Importgebiet aus Hof, Puffer, Mitte und Fenster (standort_konfig.gebiet, ohne GIS-Pakete)."""
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SKRIPTE))
        import standort_konfig as k
        cls.gebiet = staticmethod(k.gebiet)
        cls.ring = [(482854, 5624331), (482954, 5624331), (482954, 5624431), (482854, 5624431), (482854, 5624331)]

    def test_nur_hof_wie_helios(self):
        self.assertEqual(self.gebiet(self.ring, 50.0), (482804.0, 5624281.0, 483004.0, 5624481.0))

    def test_fenster_um_mitte(self):
        g = self.gebiet(self.ring, 50.0, (482904.0, 5624381.0), 600)
        self.assertEqual(g, (482604.0, 5624081.0, 483204.0, 5624681.0))
        self.assertEqual((g[2] - g[0], g[3] - g[1]), (600.0, 600.0))

    def test_hof_ragt_heraus(self):                          # Mitte abseits: Hof + Puffer bleibt drin
        g = self.gebiet(self.ring, 50.0, (482700.0, 5624381.0), 200)
        self.assertEqual((g[0], g[2]), (482600.0, 483004.0))

    def test_ohne_mitte_hofmitte(self):
        self.assertEqual(self.gebiet(self.ring, 50.0, None, 600), (482604.0, 5624081.0, 483204.0, 5624681.0))

    def test_ohne_hof(self):
        self.assertEqual(self.gebiet(None, 50.0, (100000.0, 5600000.0), 100), (99950.0, 5599950.0, 100050.0, 5600050.0))
        with self.assertRaises(ValueError):
            self.gebiet(None, 50.0, None, 100)


class Mitte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SKRIPTE))
        import standort_mitte as m
        cls.setzen = staticmethod(m.standort_setzen)

    def _datei(self, tmp):
        d = Path(tmp) / "standort.json"
        d.write_text(json.dumps({"name": "x", "fenster_m": 600}))
        return d

    def test_mitte_und_fenster(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d = self._datei(tmp)
            neu = self.setzen(["--mitte", "482950", "5624400", "--fenster", "800", "--nur-osm"], d)
            self.assertEqual(neu, {"mitte_epsg25832": [482950.0, 5624400.0], "fenster_m": 800.0})
            self.assertEqual(json.loads(d.read_text())["name"], "x")
            self.assertEqual(self.setzen(["--nur-osm"], d), {})          # ohne Angabe unverändert

    def test_vertauscht_oder_ausserhalb(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d = self._datei(tmp)
            with self.assertRaises(SystemExit):
                self.setzen(["--mitte", "5624400", "482950"], d)
            with self.assertRaises(SystemExit):
                self.setzen(["--fenster", "10"], d)

    @unittest.skipIf(_fehlt("pyproj"), "pyproj fehlt")
    def test_breite_laenge(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            neu = self.setzen(["--mitte-ll", "50.77094", "8.75755"], self._datei(tmp))
            x, y = neu["mitte_epsg25832"]
            self.assertAlmostEqual(x, 482904, delta=30)
            self.assertAlmostEqual(y, 5624381, delta=30)


@unittest.skipIf(GEO, f"fehlt: {GEO}")
class Adapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Den Modulzustand des zuvor geladenen Teststandorts nach dem Test wiederherstellen.
        import importlib
        cls._alt = os.environ.get("KC_SITE_ROOT")
        konfig = sys.modules.get("standort_konfig")
        cls._vorheriger_standort = str(konfig.ROOT) if konfig else None
        os.environ["KC_SITE_ROOT"] = str(HIER)
        sys.path.insert(0, str(SKRIPTE))
        for name in ("standort_konfig", "import_referenzen", "land_he"):
            if name in sys.modules:
                importlib.reload(sys.modules[name])
        import land_he as a
        cls.a = a

    @classmethod
    def tearDownClass(cls):
        import importlib
        if cls._vorheriger_standort:
            os.environ["KC_SITE_ROOT"] = cls._vorheriger_standort
            for name in ("standort_konfig", "import_referenzen"):
                if name in sys.modules:
                    importlib.reload(sys.modules[name])
        if cls._alt is None:
            os.environ.pop("KC_SITE_ROOT", None)
        else:
            os.environ["KC_SITE_ROOT"] = cls._alt

    def test_nutzung_typ(self):
        cap = (b'<wfs:WFS_Capabilities xmlns:wfs="http://www.opengis.net/wfs/2.0"><wfs:FeatureTypeList>'
               b'<wfs:FeatureType><wfs:Name>ave:Flurstueck</wfs:Name></wfs:FeatureType>'
               b'<wfs:FeatureType><wfs:Name>ave:Nutzung</wfs:Name></wfs:FeatureType>'
               b'</wfs:FeatureTypeList></wfs:WFS_Capabilities>')
        self.assertEqual(self.a.nutzung_typ(cap), "ave:Nutzung")
        with self.assertRaises(ValueError):
            self.a.nutzung_typ(cap.replace(b"ave:Nutzung", b"ave:Gebaeude"))

    def test_cache_nur_fuer_gleiches_gebiet(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            self.assertFalse(self.a.cache_passt(raw, (0, 0, 1, 1)))
            (raw / "page_0001.gml").write_text("x")
            self.assertFalse(self.a.cache_passt(raw, (0, 0, 1, 1)))          # ohne Gebietsmarke
            (raw / "aoi.json").write_text(json.dumps([0, 0, 1, 1]))
            self.assertTrue(self.a.cache_passt(raw, (0, 0, 1, 1)))
            self.assertFalse(self.a.cache_passt(raw, (0, 0, 2, 2)))

    def test_gebaeude_zeilen(self):
        from pyproj import Transformer
        ll = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)
        ring = [ll.transform(x, y) for x, y in ((482890, 5624370), (482910, 5624370), (482910, 5624390),
                                                (482890, 5624390), (482890, 5624370))]
        fc = {"features": [{"id": "DEHE1", "geometry": {"type": "Polygon", "coordinates": [ring]},
                            "properties": {"measuredHeight": 12.5, "height_source": "INSPIRE_heightAboveGround"}}]}
        rows = self.a.gebaeude_zeilen(fc)
        self.assertEqual(len(rows), 1)
        g, p = rows[0]
        self.assertAlmostEqual(g.area, 400.0, delta=1.0)
        self.assertEqual(p["hoehe_m"], 12.5)


if __name__ == "__main__":
    unittest.main()
