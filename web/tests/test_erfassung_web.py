"""Saubere Erfassung (creu 28.12.2026): jeder Speicherweg prüft dieselben Regeln, nur neue Verstöße werden abgelehnt,
alte Szenarien laden weiter; Anzeige der Laubzellen wie im Fallbau."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_web import BAUM, hof  # noqa: E402
from klimacheck_core import palm_baum  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web.speicher import Konfig, Speicher  # noqa: E402

AUF_ASPHALT = dict(BAUM, x=1025.5, y=2010.5)          # Hof: Asphalt außer an den geöffneten Stammzellen
MIT_CSD = (palm_baum.PALM_CSD / "palm_csd" / "vegetation.py").exists()


class Speicherwege(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        r = Path(t.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"zeitzone": "Europe/Berlin", "name": "hof"}))
        self.kopf = {"name": "hof", "quellen": []}
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", daten=r),
                           lader=lambda _o=None: (hof()[0], self.kopf))

    def abgelehnt(self, f, code="msg.site.tree_stem_on_sealed_surface"):
        with self.assertRaises(Meldung) as m:
            f()
        self.assertEqual(m.exception.code, "msg.site.capture_rejected")
        self.assertEqual([b["code"] for b in m.exception.params["findings"]], [code])
        return m.exception

    def alt_speichern(self, name, massnahmen):
        """Szenario wie vor dem 28.12.2026 gespeichert (ohne Prüfung)."""
        self.sp._speichern("hof", {"name": name, "basis": "hof", "massnahmen": massnahmen})

    def test_massnahme(self):
        self.sp.neues_szenario("hof", "plan")
        fehler = self.abgelehnt(lambda: self.sp.massnahme("hof", "plan", AUF_ASPHALT))
        self.assertIn("1025.5", str(fehler))
        self.assertEqual(self.sp.szenario("hof", "plan")["massnahmen"], [])
        self.sp.massnahme("hof", "plan", BAUM)                           # geöffnete Stammzelle
        erg = self.sp.massnahme("hof", "plan", {"typ": "belag", "material": "beton", "kreis": [1012.5, 2003.5, 2]})
        self.assertEqual(erg["erfassung"]["stammzellen_behalten"], 1)
        self.assertEqual(self.sp.szenario("hof", "plan")["massnahmen"][-1]["stammzellen"], "behalten")
        with self.assertRaises(Meldung) as m:                            # am Boden im Gebäude: wie bisher
            self.sp.massnahme("hof", "plan", dict(BAUM, x=1001.5, y=2018.5))
        self.assertEqual(m.exception.code, "msg.scenario.tree_on_building")

    def test_import_und_kopie(self):
        self.abgelehnt(lambda: self.sp.szenario_import("hof", "von_datei", {"name": "x", "massnahmen": [AUF_ASPHALT]}))
        self.assertNotIn("von_datei", self.sp.szenarien("hof"))
        self.sp.szenario_import("hof", "gut", {"name": "x", "massnahmen": [BAUM]})
        self.alt_speichern("alt", [AUF_ASPHALT])                          # alter Verstoß
        self.assertEqual(len(self.sp.zustand("hof", "alt")["baeume"]), 2)  # lädt weiter
        self.sp.szenario_import("hof", "kopie", self.sp.szenario("hof", "alt"), kopie_von="alt", vorlagenversion="v")
        self.sp.massnahme("hof", "alt", BAUM)                              # andere Eingabe bleibt möglich

    def test_rueckgaengig(self):
        oeffnen = {"typ": "belag", "material": "rasen", "kreis": [1025.5, 2010.5, 0.4]}
        self.alt_speichern("plan", [AUF_ASPHALT, oeffnen])
        self.abgelehnt(lambda: self.sp.rueckgaengig("hof", "plan"))
        self.assertEqual(len(self.sp.szenario("hof", "plan")["massnahmen"]), 2)

    def test_kartierung_bestaetigen(self):
        self.kopf = {"name": "hof", "quellen": [], "opendata_import": {"kern_m": [30, 20]}}
        self.alt_speichern("kartierung", [AUF_ASPHALT])
        self.abgelehnt(lambda: self.sp.kartierung_bestaetigen("hof", "kartierung"))
        self.alt_speichern("gut", [BAUM])
        self.sp.kartierung_bestaetigen("hof", "gut")

    @unittest.skipUnless(MIT_CSD, "palm_csd fehlt (KC_PALM_CSD)")
    def test_zustand_laub_wie_fallbau(self):
        from klimacheck_core.standort import lade_katalog
        from klimacheck_core.vegetation import lad_bad_feld
        self.sp.neues_szenario("hof", "plan")
        self.sp.massnahme("hof", "plan", dict(BAUM, x=1015.5, y=2012.5, kronenradius=4.0))
        z = self.sp.zustand("hof", "plan")
        a = self.sp.angewendet("hof", "plan")[0]
        _, lad, bad, _ = lad_bad_feld(a, lade_katalog(), a.zelle)
        np.testing.assert_array_equal(np.array(z["laub"]), ((lad > 0) | (bad > 0)).any(axis=0).astype(int))
        self.assertTrue(all(b["gerechnet"]["oberkante_gerechnet_m"] > 0 for b in z["baeume"]))
        self.assertIn("befunde", z)


if __name__ == "__main__":
    unittest.main()
