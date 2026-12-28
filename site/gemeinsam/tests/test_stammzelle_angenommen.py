"""Stammzelle bei angenommenem Belag (creu 29.12.2026, A3): Beim Paketexport wird die Stammzelle eines Baums auf
dichtem, nur angenommenem Belag (herkunft 3) boden_offen; kartierter (1) und automatischer (2) Belag wird abgelehnt."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_standortpaket as tsp  # noqa: E402  (setzt Pfade, KC_SITE_ROOT und die Exportmodule)
from shapely.geometry import MultiPolygon, Point, box  # noqa: E402

X, Y = tsp.X, tsp.Y


def hilfe(test):
    """Synthetischer Standort aus test_standortpaket (Baum bei X+30, Y+20 auf basis_default)."""
    h = tsp.TestStandortpaket("test_vollstaendig_verwendbar")
    h.setUp()
    test.addCleanup(h.tearDown)
    return h


def zelle(x, y, x0, y0, ny):
    return ny - 1 - int((y - y0) // 1), int((x - x0) // 1)


class AngenommenerBelag(unittest.TestCase):
    def test_herkunft_3_wird_geoeffnet_und_genannt(self):
        h = hilfe(self)
        b = h.export()
        self.assertTrue(b["verwendbar"])
        self.assertEqual(b["erfassung_verstoesse"], [])
        self.assertEqual(len(b["stammzellen_geoeffnet"]), 1)
        e = b["stammzellen_geoeffnet"][0]
        self.assertEqual((e["belag_alt"], e["belag_neu"], e["belag_neu_code"]), ("pflaster_standard", "boden_offen", 12))
        s = tsp.lade_paket(h.root / "paket")
        ze, sp = zelle(X + 30, Y + 20, s.x0, s.y0, s.form[0])
        self.assertEqual((e["zeile"], e["spalte"]), (ze, sp))
        self.assertEqual(int((s.boden_code == 12).sum()), 1)                 # nur diese Zelle
        self.assertEqual(int(s.boden_code[ze, sp]), 12)
        self.assertEqual(int(s.herkunft[ze, sp]), 3)                          # herkunft bleibt
        kopf = json.loads((h.root / "paket" / "paket.json").read_text(encoding="utf-8"))
        vermerk = [q for q in kopf["quellen"] if "angenommenem Belag" in q["inhalt"]]
        self.assertEqual(len(vermerk), 1)
        self.assertEqual(vermerk[0]["baeume"][0]["x_m"], e["x_m"])

    def test_kartierter_asphalt_abgelehnt(self):
        h = hilfe(self)
        tsp.schreibe(h.gpkg, "baeume_edit", Point(X + 20, Y + 80), art="Acer", hoehe_m=8.0)   # in belag_edit Asphalt
        b = h.export()
        self.assertFalse(b["verwendbar"])
        self.assertEqual(len(b["erfassung_verstoesse"]), 1)
        self.assertIn("20", b["erfassung_verstoesse"][0])
        self.assertEqual(len(b["stammzellen_geoeffnet"]), 1)                 # nur der Baum auf herkunft 3

    def test_automatischer_asphalt_abgelehnt(self):
        h = hilfe(self)
        tsp.schreibe(h.gpkg, "belag_auto", MultiPolygon([box(X + 70, Y + 10, X + 90, Y + 30)]),
                     klasse="boden", material="asphalt", quelle="OSM surface=asphalt", pruefstatus="ungeprüft")
        tsp.schreibe(h.gpkg, "baeume_edit", Point(X + 80, Y + 20), art="Acer", hoehe_m=8.0)
        b = h.export()
        s = tsp.lade_paket(h.root / "paket")
        ze, sp = zelle(X + 80, Y + 20, s.x0, s.y0, s.form[0])
        self.assertEqual(int(s.herkunft[ze, sp]), 2)
        self.assertEqual(len(b["erfassung_verstoesse"]), 1)
        self.assertFalse(b["verwendbar"])
        self.assertNotEqual(int(s.boden_code[ze, sp]), 12)


if __name__ == "__main__":
    unittest.main()
