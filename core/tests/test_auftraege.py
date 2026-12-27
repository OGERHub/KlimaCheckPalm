"""Aufträge, Übernahme, Status und Herzschlag (docs/verteilter-betrieb.md, Abschnitt 3)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import auftraege as a  # noqa: E402

S = b"k" * 64


class Auftraege(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Path(self.tmp.name) / "auftraege"

    def tearDown(self):
        self.tmp.cleanup()

    def test_signatur(self):
        d = a.signieren({"art": "lauf", "daten": {"fall": "x"}, "erstellt": 1000}, S)
        self.assertEqual(a.pruefen(d, S, jetzt=1001)["art"], "lauf")
        for falsch in ({**d, "daten": {"fall": "y"}}, {**d, "art": "rm"}, {k: v for k, v in d.items() if k != "signatur"}):
            with self.assertRaises(a.Ungueltig):
                a.pruefen(falsch, S, jetzt=1001)
        with self.assertRaises(a.Ungueltig):
            a.pruefen(d, b"x" * 64, jetzt=1001)                   # anderer Schlüssel
        with self.assertRaises(a.Ungueltig):
            a.pruefen(d, S, jetzt=1000 + a.MAX_ALTER_S + 1)       # zu alt

    def test_ablauf_und_wettlauf(self):
        a.ablegen(self.w, "paket_bauen", {"projekt": "p1"}, S, erteiler="id1", jetzt=1000)
        p2 = a.ablegen(self.w, "lauf", {"fall": "f"}, S, erteiler="id1", jetzt=1001)
        pfad, d = a.uebernehmen(self.w, "gross", S, jetzt=1002)
        self.assertEqual(d["art"], "paket_bauen")                 # ältester zuerst
        self.assertIsNone(a.uebernehmen(self.w, "klein", S, arten=("paket_bauen",), jetzt=1002))
        self.assertTrue(p2.exists())                              # passende Art fehlt: bleibt in neu/
        self.assertEqual(a.auftrag_status(self.w, d["kennung"]), {"stand": "laeuft", "knoten": "gross"})
        ziel = a.abschliessen(self.w, pfad, {"projekt": "p1"}, ok=True, knoten="gross", jetzt=1003)
        self.assertFalse(pfad.exists())
        self.assertTrue(json.loads(ziel.read_text())["ergebnis"]["ok"])
        self.assertEqual(a.auftrag_status(self.w, d["kennung"])["stand"], "fertig")
        # zwei Knoten greifen gleichzeitig zu: nur einer bekommt den Auftrag
        q, _ = a.uebernehmen(self.w, "gross", S, jetzt=1004)
        self.assertIsNone(a.uebernehmen(self.w, "zweiter", S, jetzt=1004))

    def test_unsigniert_landet_in_fehler(self):
        a.anlegen(self.w)
        (self.w / "neu" / "000000001000_lauf_fremd.json").write_text(json.dumps({"art": "lauf", "erstellt": 1000}))
        self.assertIsNone(a.uebernehmen(self.w, "gross", S, jetzt=1001))
        f = list((self.w / "fehler").glob("*.json"))
        self.assertEqual(len(f), 1)
        self.assertIn("Signatur", json.loads(f[0].read_text())["ergebnis"]["fehler"])

    def test_unlesbarer_auftrag_und_wiederholung(self):
        a.anlegen(self.w)
        (self.w / "neu" / "00.json").write_text("kein JSON")
        p = a.ablegen(self.w, "lauf", {"fall": "f"}, S, erteiler="id", jetzt=1000)
        original = p.read_bytes()
        ziel, d = a.uebernehmen(self.w, "gross", S, jetzt=1001)
        self.assertTrue((self.w / "fehler" / "00.json").is_file())
        a.abschliessen(self.w, ziel, {}, ok=True, knoten="gross")
        p.write_bytes(original)
        self.assertIsNone(a.uebernehmen(self.w, "gross", S, jetzt=1001))
        self.assertEqual(a.auftrag_status(self.w, d["kennung"])["stand"], "fertig")

    def test_status_und_knoten(self):
        job = Path(self.tmp.name) / "job"
        job.mkdir()
        a.status_schreiben(job, phase="palm", knoten="gross", jetzt=1000, fortschritt=0.5)
        self.assertFalse(a.status_lesen(job, jetzt=1100)["veraltet"])
        self.assertTrue(a.status_lesen(job, jetzt=1000 + a.HERZSCHLAG_S + 1)["veraltet"])
        a.status_schreiben(job, phase="fertig", knoten="gross", jetzt=1000)
        self.assertFalse(a.status_lesen(job, jetzt=99999)["veraltet"])
        a.herzschlag(self.w, "gross", kerne=16, ram_gib=64, kerne_je_lauf=8, jetzt=1000)
        a.herzschlag(self.w, "klein", kerne=4, ram_gib=16, kerne_je_lauf=2, arten=("paket_bauen",), jetzt=1000)
        k = a.knoten_lesen(self.w, jetzt=1100)
        self.assertTrue(a.passt(k, 8, "lauf"))
        self.assertTrue(a.passt(k, 16, "lauf"))                  # Einzellauf darf alle Kerne nutzen (creu 27.12.2026)
        self.assertFalse(a.passt(k, 17, "lauf"))
        self.assertFalse(a.passt(a.knoten_lesen(self.w, jetzt=1000 + a.HERZSCHLAG_S + 1), 2, "paket_bauen"))

    def test_schluessel(self):
        p = Path(self.tmp.name) / "cfg" / "knoten.schluessel"
        s = a.schluessel_erzeugen(p)
        self.assertEqual(a.schluessel_laden(p), s)
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
