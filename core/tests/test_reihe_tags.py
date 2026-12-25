"""Tags einer Zeitreihe (Auftrag „Ein Formular“ Teil 3 A, creu 25.12.2026): Regeln wie die Lauf-Tags, eigene Datei
<name>_tags.json neben dem Protokoll (Muster perioden.py), Protokoll bytegleich, leer entfernt die Datei."""
import json
import tempfile
import unittest
from pathlib import Path

from klimacheck_core import reihe_tags
from klimacheck_core.meldungen import Meldung


class ReiheTags(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.daten = Path(self._t.name)
        self.prot = self.daten / "projekte" / "p" / "klima" / "r" / "r_protokoll.json"
        self.prot.parent.mkdir(parents=True)
        self.prot.write_text('{"stunden": [], "gesamt": true}\n', encoding="utf-8")

    def tearDown(self):
        self._t.cleanup()

    def test_regeln_wie_lauf_tags(self):
        self.assertEqual(reihe_tags.pruefen(" Hitze, Dach  Station ,hitze,, "), ["hitze", "dach station"])
        self.assertEqual(reihe_tags.pruefen(["A", "b"]), ["a", "b"])
        self.assertEqual(reihe_tags.pruefen(""), [])
        for falsch, code in (("x" * 81, "run_label_text_length"), ("<b>", "run_label_text_invalid"),
                             (",".join(f"t{i}" for i in range(21)), "run_label_too_many_tags"), (5, "run_label_too_many_tags")):
            with self.subTest(falsch=str(falsch)[:20]), self.assertRaises(Meldung) as m:
                reihe_tags.pruefen(falsch)
            self.assertEqual(m.exception.code, "msg.case_recipe." + code)

    def test_setzen_lesen_loeschen_protokoll_bytegleich(self):
        vorher = self.prot.read_bytes()
        self.assertEqual(reihe_tags.lesen(self.prot), [])
        self.assertEqual(reihe_tags.setzen(self.prot, "Hitze, Dach", self.daten), ["hitze", "dach"])
        datei = self.prot.with_name("r_tags.json")
        self.assertEqual(reihe_tags.pfad(self.prot), datei)
        d = json.loads(datei.read_text(encoding="utf-8"))
        self.assertEqual((d["version"], d["tags"]), (1, ["hitze", "dach"]))
        self.assertEqual(reihe_tags.lesen(self.prot), ["hitze", "dach"])
        self.assertEqual(reihe_tags.setzen(self.prot, ["dach"], self.daten), ["dach"])
        self.assertEqual(reihe_tags.setzen(self.prot, "", self.daten), [])
        self.assertFalse(datei.exists())
        self.assertEqual(self.prot.read_bytes(), vorher)
        self.assertEqual(sorted(p.name for p in self.prot.parent.iterdir()), ["r_protokoll.json"])  # keine Zwischendatei

    def test_fehlerhafte_datei_und_pfade(self):
        self.prot.with_name("r_tags.json").write_text('{"version": 2, "tags": []}', encoding="utf-8")
        with self.assertRaises(Meldung) as m:
            reihe_tags.lesen(self.prot)
        self.assertEqual(m.exception.code, "msg.series_tags.file_invalid")
        with tempfile.TemporaryDirectory() as fremd, self.assertRaises(Meldung) as m:
            reihe_tags.setzen(self.prot, "a", Path(fremd))
        self.assertEqual(m.exception.code, "msg.forcing.series_path_outside_data")
        with self.assertRaises(Meldung) as m:
            reihe_tags.setzen(self.prot.with_name("x_protokoll.json"), "a", self.daten)
        self.assertEqual(m.exception.code, "msg.forcing.series_not_found")

    def test_notiz_hin_und_zurueck(self):
        self.assertEqual(reihe_tags.notiz(["hitze", "dach"]), "hitze, dach")
        self.assertEqual(reihe_tags.aus_notiz("hitze, dach"), ["hitze", "dach"])
        self.assertEqual(reihe_tags.aus_notiz(None), [])


if __name__ == "__main__":
    unittest.main()
