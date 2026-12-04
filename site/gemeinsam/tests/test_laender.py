"""Quellenrezepte der Länder: Aufbau, Nutzung durch die Adapter, QGIS-Projekte, Prüfwerkzeug.

Fremde Bezüge: Dienstadressen, Titel, Ebenen und Lizenzangaben stehen mit Beleg in
site/gemeinsam/laender/*.json (gelesen 2026-11-13)."""
import json
import re
import sys
import unittest
from pathlib import Path

HIER = Path(__file__).resolve().parent
SITE = HIER.parents[1]
sys.path.insert(0, str(HIER.parent / "scripts"))
import laender  # noqa: E402
import laender_pruefen as lp  # noqa: E402


class TestLaender(unittest.TestCase):
    def test_rezepte_vollstaendig(self):
        self.assertEqual(laender.verfuegbar(), ["he", "nrw"])
        for kz in laender.verfuegbar():
            r = laender.lade(kz)
            self.assertTrue((SITE.parent / r["adapter"]).exists(), r["adapter"])
            for name, q in r["quellen"].items():
                self.assertTrue(q["art"] is None or q.get("url", "").startswith("https://"), (kz, name))
                self.assertIn("gelesen", q["beleg"], (kz, name))

    def test_adapter_nutzen_rezept(self):
        src = (HIER.parent / "scripts")
        for datei in ("land_he.py", "land_nrw.py", "hessen_wfs.py", "nrw_lod2/nrw_tile_download.py"):
            t = (src / datei).read_text(encoding="utf-8")
            self.assertNotRegex(t, r"=\s*['\"]https://(inspire-hessen|www\.gds\.hessen|www\.wfs\.nrw|www\.opengeodata)", datei)
            self.assertIn("laender.", t, datei)

    def test_qgis_projekte_wie_rezept(self):
        standorte = sorted(SITE.glob("*/standort.json"))
        if not any(list(st.parent.glob("*.qgs")) for st in standorte):
            self.skipTest("Keine standortspezifischen QGIS-Projekte vorhanden")
        for st in standorte:
            kz = json.loads(st.read_text(encoding="utf-8"))["land"]
            dop = laender.quelle(kz, "dop")
            for qgs in st.parent.glob("*.qgs"):
                t = qgs.read_text(encoding="utf-8", errors="replace")
                self.assertIn(f"url={dop['url']}", t, qgs.name)
                self.assertEqual(sorted(set(re.findall(r"layers=([^&\"<]+)", t))), sorted(dop["ebenen"]), qgs.name)

    def test_pruefen_mit_nachgebauten_diensten(self):
        q = laender.lade("nrw")["quellen"]
        def holer(url):
            if url.endswith("index.json"):
                return 200, json.dumps({"datasets": [{"files": [{"name": "LoD2_32_353_5646_1_NW.gml"},
                                                                {"name": "dgm1_32_353_5646_1_nw_2024.tif"}]}]}).encode(), {}
            dienst = "WMS NW DOP" if "dop" in url else "WFS NW ALKIS Vereinfacht"
            return 200, (f"<Title>{dienst}</Title><Name>nw_dop_rgb</Name><Name>nw_dop_cir</Name>"
                         "ave:Nutzung Datenlizenz Deutschland – Zero (https://www.govdata.de/dl-de/zero-2-0)").encode(), {}
        for name in ("lod2", "alkis", "dop", "dgm1"):
            e = lp.pruefe_quelle(name, q[name], holer)
            self.assertTrue(e["ok"], (name, e["befunde"]))
        e = lp.pruefe_quelle("alkis", dict(q["alkis"], lizenz_merkmal="by-2-0"), holer)
        self.assertFalse(e["ok"])
        he = laender.lade("he")["quellen"]["dgm1"]
        wcs = lambda url: (200, ("<ows:Title>INSPIRE-WCS HE Höhenlage-Gitter-Coverage DGM1</ows:Title>"   # noqa: E731
                                 "<wcs:CoverageId>he_dgm1</wcs:CoverageId>"
                                 "Datenlizenz Deutschland – Zero – Version 2.0; URL: https://www.govdata.de/dl-de/zero-2-0"
                                 ).encode(), {})
        self.assertTrue(lp.pruefe_quelle("dgm1", he, wcs)["ok"])
        self.assertFalse(lp.pruefe_quelle("dgm1", dict(he, coverage="he_dgm5"), wcs)["ok"])
        self.assertIsNone(lp.pruefe_quelle("x", {"art": None, "titel": "t", "bemerkung": "b"}, holer)["ok"])

    def test_muster(self):
        self.assertTrue(lp.muster_regex("dgm1_32_{x}_{y}_1_nw_{jahr}.tif").match("dgm1_32_280_5652_1_nw_2022.tif"))
        self.assertFalse(lp.muster_regex("LoD2_32_{x}_{y}_1_NW.gml").match("LoD2_32_280_5652_1_NW.xml"))


if __name__ == "__main__":
    unittest.main()
