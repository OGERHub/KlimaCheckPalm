"""Ortszeit eines Falls aus der Zeitzone des Standortpakets (Punkt 7, Entscheidung creu 24.12.2026).

Versatz um 12 Uhr Ortszeit des Lauftags; Umstellungstage mit Vermerk; gleiche Angabe von außen angenommen,
abweichende abgelehnt; Paket ohne oder mit ungültiger Zone: Meldung; ohne Paket ist der Versatz Pflicht."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from klimacheck_core import ortszeit
from klimacheck_core.meldungen import Meldung


class Ortszeit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.wurzel = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def paket(self, name, inhalt):
        p = self.wurzel / name
        p.mkdir()
        if inhalt is not None:
            (p / "paket.json").write_text(json.dumps(inhalt), encoding="utf-8")
        return p

    def code(self, f, *args, **kw):
        with self.assertRaises(Meldung) as m:
            f(*args, **kw)
        return m.exception.code

    def test_sommer_winter_und_anzeige(self):
        p = self.paket("hof", {"zeitzone": "Europe/Berlin"})
        sommer = ortszeit.versatz_fuer_fall(p, date(2026, 7, 20))
        winter = ortszeit.versatz_fuer_fall(p, date(2026, 1, 15))
        # Kürzel sprachunabhängig aus der Zeitzonendatenbank, Anzeige je Sprache (creu 24.12.2026, C2)
        self.assertEqual((sommer["utc_versatz"], sommer["kuerzel"], sommer["umstellungstag"]), (2, "CEST", False))
        self.assertEqual((winter["utc_versatz"], winter["kuerzel"], winter["umstellungstag"]), (1, "CET", False))
        self.assertEqual((ortszeit.text(sommer), ortszeit.text(winter)), ("MESZ, UTC+2", "MEZ, UTC+1"))
        self.assertEqual((ortszeit.text(sommer, "de"), ortszeit.text(winter, "de")), ("MESZ, UTC+2", "MEZ, UTC+1"))
        self.assertEqual((ortszeit.text(sommer, "en"), ortszeit.text(winter, "en")), ("CEST, UTC+2", "CET, UTC+1"))
        self.assertEqual(ortszeit.text(sommer, None), "CEST, UTC+2")
        self.assertEqual(ortszeit.text({"utc_versatz": 2, "kuerzel": None}, "en"), "UTC+2")
        # TRY 2045: heutige Umstellungsregeln (Annahme, Doku)
        self.assertEqual(ortszeit.versatz_fuer_fall(p, date(2045, 7, 10))["utc_versatz"], 2)

    def test_beide_umstellungstage(self):
        p = self.paket("hof", {"zeitzone": "Europe/Berlin"})
        for tag, beginn, ende, v in ((date(2026, 3, 29), 1, 2, 2), (date(2026, 10, 25), 2, 1, 1)):
            a = ortszeit.versatz_fuer_fall(p, tag)
            self.assertEqual((a["utc_versatz"], a["umstellungstag"], a["versatz_tagesbeginn"], a["versatz_tagesende"]),
                             (v, True, beginn, ende), tag)
        self.assertFalse(ortszeit.versatz_fuer_fall(p, date(2026, 3, 28))["umstellungstag"])

    def test_angabe_von_aussen(self):
        p = self.paket("hof", {"zeitzone": "Europe/Berlin"})
        self.assertEqual(ortszeit.versatz_fuer_fall(p, date(2026, 7, 20), 2)["utc_versatz"], 2)     # gleich: angenommen
        self.assertEqual(self.code(ortszeit.versatz_fuer_fall, p, date(2026, 7, 20), 1),
                         "msg.local_time.utc_offset_differs")
        self.assertEqual(self.code(ortszeit.versatz_fuer_fall, p, date(2026, 1, 15), 2),
                         "msg.local_time.utc_offset_differs")

    def test_paket_ohne_oder_mit_ungueltiger_zone(self):
        for name, inhalt in (("ohne", {"name": "x"}), ("leer", {"zeitzone": " "}), ("keine_datei", None)):
            self.assertEqual(self.code(ortszeit.versatz_fuer_fall, self.paket(name, inhalt), date(2026, 7, 20)),
                             "msg.local_time.time_zone_missing", name)
        self.assertEqual(self.code(ortszeit.versatz_fuer_fall, self.paket("falsch", {"zeitzone": "Europe/Marburg"}),
                                   date(2026, 7, 20)), "msg.local_time.time_zone_invalid")

    def test_zweites_paket_mit_anderer_zone(self):
        ny = self.paket("ny", {"zeitzone": "America/New_York"})
        a = ortszeit.versatz_fuer_fall(ny, date(2026, 7, 20))
        self.assertEqual((a["utc_versatz"], a["zeitzone"]), (-4, "America/New_York"))
        self.assertEqual(ortszeit.versatz_fuer_fall(ny, date(2026, 1, 15))["utc_versatz"], -5)
        self.assertEqual(ortszeit.versatz_fuer_fall(self.paket("hof", {"zeitzone": "Europe/Berlin"}),
                                                    date(2026, 7, 20))["utc_versatz"], 2)
        # keine ganze Stunde (Kathmandu UTC+5:45): Meldung statt gerundetem Wert
        self.assertEqual(self.code(ortszeit.versatz_fuer_fall, self.paket("np", {"zeitzone": "Asia/Kathmandu"}),
                                   date(2026, 7, 20)), "msg.local_time.utc_offset_not_whole_hours")

    def test_ohne_paket_ist_der_versatz_pflicht(self):
        self.assertEqual(self.code(ortszeit.versatz_fuer_fall, None, date(2026, 7, 20)),
                         "msg.local_time.utc_offset_required")
        self.assertEqual(ortszeit.versatz_fuer_fall(None, date(2026, 7, 20), 3)["utc_versatz"], 3)


if __name__ == "__main__":
    unittest.main()
