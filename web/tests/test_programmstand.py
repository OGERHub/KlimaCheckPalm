"""Programmstand von Webserver und Warteschlange (Phase A Punkt 3, creu 29.12.2026): erkennen und melden, nichts
anhalten oder neu starten."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))
from klimacheck_core.ressourcen import prozesskennung  # noqa: E402
from klimacheck_web import programmstand as ps  # noqa: E402
from klimacheck_web import warteschlange as ws  # noqa: E402


def checkout(wurzel: Path) -> Path:
    for rel, inhalt in (("core/klimacheck_core/a.py", "x = 1\n"), ("web/klimacheck_web/b.json", "{}\n"),
                        ("web/klimacheck_web/static/seite.json", "{}\n"), ("web/klimacheck_web/test_c.py", "\n"),
                        ("validation/palm/les_tag/fall_bauen.py", "\n")):
        (wurzel / rel).parent.mkdir(parents=True, exist_ok=True)
        (wurzel / rel).write_text(inhalt)
    return wurzel


class Programmstand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        self.c = checkout(self.r / "checkout")
        self.q = self.r / "warteschlange"
        self.q.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_pruefsumme_nur_quellen(self):
        summe, n = ps.pruefsumme(self.c)
        self.assertEqual(n, 3)                                   # ohne static/ und test_*
        (self.c / "web/klimacheck_web/static/seite.json").write_text('{"neu": 1}\n')
        (self.c / "web/klimacheck_web/test_c.py").write_text("y = 2\n")
        self.assertEqual(ps.pruefsumme(self.c)[0], summe)
        (self.c / "core/klimacheck_core/a.py").write_text("x = 2\n")
        self.assertNotEqual(ps.pruefsumme(self.c)[0], summe)

    def test_server_und_abarbeiter_im_selben_prozess(self):
        server = ps.stand(self.c)
        (self.q / ps.DATEI).write_text(json.dumps({"pid": os.getpid(), "pid_start": prozesskennung(os.getpid()),
                                                   **server}))
        d = ps.lage(server, self.q)
        self.assertEqual((d["hinweise"], d["getrennt"]), ([], False))
        (self.c / "core/klimacheck_core/a.py").write_text("x = 3\n")
        d = ps.lage(server, self.q)
        self.assertEqual([h["art"] for h in d["hinweise"]], ["server_old"])    # ein Neustart genügt

    def test_getrennter_abarbeiter_mit_altem_stand(self):
        alt = ps.stand(self.c)
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            (self.q / ps.DATEI).write_text(json.dumps({"pid": p.pid, "pid_start": prozesskennung(p.pid), **alt}))
            (self.c / "core/klimacheck_core/a.py").write_text("x = 4\n")
            server = ps.stand(self.c)                           # Server nach der Änderung neu gestartet
            d = ps.lage(server, self.q)
            self.assertTrue(d["getrennt"])
            self.assertEqual([(h["art"], h["pid"]) for h in d["hinweise"]], [("queue_old", p.pid)])
        finally:
            p.kill(); p.wait()
        self.assertEqual(ps.lage(server, self.q)["hinweise"], [])  # Prozess beendet: kein Abarbeiter mehr
        self.assertIsNone(ps.abarbeiter_lesen(self.q))

    def test_abarbeiter_schreibt_stand_und_meldet_geaenderte_dateien_einmal(self):
        k = SimpleNamespace(batches=self.r / "daten" / "batches")
        stop = threading.Event()
        with mock.patch.object(ws, "durchgang", lambda k: None), mock.patch.object(ws, "STAND_PRUEFEN_S", 0.0):
            t = threading.Thread(target=ws.abarbeiten, args=(k, 0.01, stop, self.c))
            t.start()
            try:
                datei = ws.ordner(k) / ps.DATEI
                for _ in range(200):
                    if datei.is_file():
                        break
                    time.sleep(0.01)
                a = json.loads(datei.read_text())
                self.assertEqual((a["pid"], a["checkout"]), (os.getpid(), str(self.c)))
                self.assertFalse(ws.abarbeiten(k, 0.01, threading.Event(), self.c))   # zweiter bekommt keine Sperre
                (self.c / "core/klimacheck_core/a.py").write_text("x = 5\n")
                prot = ws.ordner(k) / "protokoll.jsonl"
                for _ in range(300):
                    if prot.is_file() and "log.queue.old_code" in prot.read_text():
                        break
                    time.sleep(0.01)
                time.sleep(0.1)
            finally:
                stop.set(); t.join(5)
        codes = [json.loads(z)["code"] for z in prot.read_text().splitlines()]
        self.assertEqual(codes.count("log.queue.old_code"), 1)
        self.assertIn("veraltet_seit", json.loads(datei.read_text()))
        e = next(json.loads(z) for z in prot.read_text().splitlines() if "old_code" in z)
        for s in ("de", "en"):
            self.assertIn(str(self.c), ws.protokolltext(e, s))


if __name__ == "__main__":
    unittest.main()
