"""Batch: anlegen, Skript, Ablauf mit Attrappen für fall_bauen, pmeteo und palmrun (ohne PALM).

  python3 -m unittest discover web/tests
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "core"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from klimacheck_web.batch import Batches, lauf_block, schaetzung_min  # noqa: E402
from klimacheck_web.speicher import Konfig, Speicher  # noqa: E402
from test_web import BAUM, hof  # noqa: E402

# fall_bauen-Attrappe: wird statt python aufgerufen (erstes Argument = fall_bauen.py)
FALL_BAUEN = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
a = sys.argv[2:]
w = lambda k: a[a.index(k) + 1]
job = Path(w("--jobs")) / w("--fall")
notiz = dict(n.split("=", 1) for n in [a[i + 1] for i, x in enumerate(a) if x == "--notiz"])
if notiz.get("szenario_name") == "kaputt":
    print("Fehler: absichtlich", file=sys.stderr); sys.exit(2)
f = {"fall": w("--fall"), "modus": w("--modus"), "pmeteo_noetig": w("--modus") == "les",
     "les_ortszeit": [int(w("--von")), int(w("--bis"))], **notiz}
(job / (w("--fall") + "_fall.json")).write_text(json.dumps(f, indent=2))
(job / (w("--fall") + ".yaml")).write_text("x")
print("gebaut", w("--fall"))
"""
PALMRUN = """#!/bin/bash
fall=$2
echo "palmrun $*"
case "$fall" in *ofl*) echo " --> palmrun finished";;
  *) if [ -n "${KC_TEST_ABSTURZ:-}" ] && [[ "$fall" == *"$KC_TEST_ABSTURZ"* ]]; then
       echo "at /x/surface_layer_fluxes_mod.f90:817"; echo "+++ palmrun crashed"
     else echo " --> palmrun finished"; fi;;
esac
"""


def ausfuehrbar(p: Path, text: str) -> str:
    p.write_text(text)
    p.chmod(p.stat().st_mode | stat.S_IXUSR)
    return str(p)


class Batch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"name": "hof"}))
        werkzeug = r / "bin"; werkzeug.mkdir()
        venv = r / "venv" / "bin"; venv.mkdir(parents=True)
        ausfuehrbar(venv / "pmeteo", "#!/bin/bash\necho pmeteo \"$@\"\n")
        (venv / "activate").write_text(f'export PATH="{venv}:$PATH"\ndeactivate() {{ :; }}\n')
        ausfuehrbar(werkzeug / "palmrun", PALMRUN)
        k = Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r,
                   pmeteo_venv=r / "venv", python=ausfuehrbar(r / "fall_bauen_attrappe", FALL_BAUEN),
                   palmrun_optionen="-c test -X 8", protokoll=r / "web.jsonl", batches=r / "batches", daten=r,
                   palmrun=str(werkzeug / "palmrun"))
        (r / "jobs").mkdir()
        self.sp = Speicher(k, lader=hof)
        self.bt = Batches(self.sp, k.batches)
        self.sp.neues_szenario("hof", "plan")
        self.sp.massnahme("hof", "plan", BAUM)
        self.env = dict(os.environ)            # palmrun steht mit vollem Pfad im Skript, nicht im PATH
        # Ablegen am Batch-Ende ruft python -m klimacheck_web.ablegen: nur in den Testordner, nie in echte Daten
        self.env.update(KC_DATEN=str(r), KC_JOBS=str(r / "jobs"), KC_BATCHES=str(r / "batches"))
        # Das Startskript wartet, solange ein echter PALM-Prozess läuft (pgrep -x palm). Der Test darf vom
        # Rechner nicht abhängen: ein pgrep, das nie etwas findet, steht vorn im PATH.
        ruhe = r / "ruhe"; ruhe.mkdir()
        ausfuehrbar(ruhe / "pgrep", "#!/bin/bash\nexit 1\n")
        self.env["PATH"] = f"{ruhe}:{self.env.get('PATH', '')}"

    def tearDown(self):
        self.tmp.cleanup()

    def eintraege(self):
        return [{"szenario": "ist", "einstellungen": {"von": 12, "bis": 13, "puffer": 5.0}},
                {"szenario": "plan", "einstellungen": {"von": 12, "bis": 13, "puffer": 5.0, "transpiration": False}},
                {"szenario": "ist", "einstellungen": {"modus": "oberflaeche", "von": 9, "bis": 18}}]

    def test_anlegen_reserviert_und_friert_ein(self):
        st = self.bt.anlegen("vergleich1", "hof", self.eintraege())
        faelle = [e["fall"] for e in st["eintraege"]]
        self.assertEqual(len(set(faelle)), 3)
        self.assertEqual([e["status"]["zustand"] for e in st["eintraege"]], ["geplant"] * 3)
        self.assertEqual(self.sp.faelle("hof"), [])                          # noch nicht gebaut
        plan = self.r / "jobs" / faelle[1] / f"{faelle[1]}_szenario.json"
        self.assertEqual(len(json.loads(plan.read_text())["massnahmen"]), 1)  # Szenario eingefroren
        self.sp.massnahme("hof", "plan", dict(BAUM, x=1015.0))
        self.assertEqual(len(json.loads(plan.read_text())["massnahmen"]), 1)
        b2 = self.bt.anlegen("vergleich2", "hof", self.eintraege()[:1])    # neue Namen, keine Kollision
        self.assertNotIn(b2["eintraege"][0]["fall"], faelle)
        skript = st["skript_text"]
        for teil in ("--ohne-transpiration", "--notiz batch=vergleich1", "palmrun -r", "pmeteo -c",
                     "kill -TERM", "nohup bash"):
            self.assertIn(teil, skript)
        self.assertEqual(subprocess.run(["bash", "-n", st["skript"]]).returncode, 0)   # Syntax
        self.assertGreater(st["schaetzung_min"], 2 * 60)
        self.assertEqual(sorted(b["name"] for b in self.bt.liste("hof")), ["vergleich1", "vergleich2"])

    def test_pruefung_vor_anlegen(self):
        with self.assertRaises(ValueError):
            self.bt.anlegen("x", "hof", [{"szenario": "gibtsnicht", "einstellungen": {}}])
        with self.assertRaises(ValueError):
            self.bt.anlegen("x", "hof", [{"szenario": "ist", "einstellungen": {"namelist": 1}}])
        with self.assertRaises(ValueError):
            self.bt.anlegen("X Y", "hof", self.eintraege())
        with self.assertRaises(ValueError):                                  # ungültiges Fenster: nichts bleibt
            self.bt.anlegen("x", "hof", [self.eintraege()[0], {"szenario": "ist", "einstellungen": {"von": 18, "bis": 9, "sonne_ab": None}}])
        self.assertFalse((self.r / "batches" / "x").exists())
        self.assertEqual(list((self.r / "jobs").iterdir()), [])
        self.bt.anlegen("x", "hof", self.eintraege()[:1])
        with self.assertRaises(ValueError):
            self.bt.anlegen("x", "hof", self.eintraege()[:1])

    def test_ablauf(self):
        e = self.eintraege() + [{"szenario": "ist", "einstellungen": {"von": 14, "bis": 15}}]
        st = self.bt.anlegen("lauf", "hof", e)
        faelle = [x["fall"] for x in st["eintraege"]]
        env = dict(self.env, KC_TEST_ABSTURZ=faelle[3])
        r = subprocess.run(["bash", st["skript"]], env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        st = self.bt.status("lauf")
        self.assertEqual([x["status"]["zustand"] for x in st["eintraege"]],
                         ["fertig", "fertig", "fertig", "abgebrochen"])
        self.assertTrue(st["beendet"])
        log = "\n".join(st["log_ende"])
        for teil in ("BATCH START lauf", "Fall bauen", "pmeteo -c", "palmrun -r", "fertig",
                     "abgebrochen: surface_layer_fluxes_mod.f90:817", "Ergebnisse ablegen", "BATCH ENDE"):
            self.assertIn(teil, log)
        self.assertNotIn(f"{faelle[2]}: pmeteo", log)                        # Oberflächenmodus ohne pmeteo
        f = json.loads((self.r / "jobs" / faelle[1] / f"{faelle[1]}_fall.json").read_text())
        self.assertEqual((f["standort_id"], f["szenario_name"], f["batch"]), ("hof", "plan", "lauf"))
        self.assertEqual(len(self.sp.faelle("hof")), 4)
        self.assertEqual(self.sp.aktive_laeufe(), [])
        with self.assertRaises(ValueError):                                  # kein zweiter Durchgang
            self.bt.starten("lauf")

    def test_fallbau_fehler_haelt_nicht_an(self):
        self.sp.neues_szenario("hof", "kaputt")
        st = self.bt.anlegen("f", "hof", [{"szenario": "kaputt", "einstellungen": {"von": 12, "bis": 13}},
                                         {"szenario": "ist", "einstellungen": {"von": 12, "bis": 13}}])
        subprocess.run(["bash", st["skript"]], env=self.env, capture_output=True, timeout=60)
        z = [x["status"]["zustand"] for x in self.bt.status("f")["eintraege"]]
        self.assertEqual(z, ["abgebrochen", "fertig"])
        self.assertIn("Fallbau fehlgeschlagen", "\n".join(self.bt.status("f")["log_ende"]))

    def test_loeschen_nimmt_nur_geplante_zurueck(self):
        st = self.bt.anlegen("weg", "hof", self.eintraege())
        faelle = [x["fall"] for x in st["eintraege"]]
        job = self.r / "jobs" / faelle[0]                                   # einen „gebaut“ machen
        (job / f"{faelle[0]}_fall.json").write_text(json.dumps({"fall": faelle[0], "standort_id": "hof",
                                                                "les_ortszeit": [12, 13]}))
        d = self.bt.loeschen("weg")
        self.assertEqual(d["faelle_entfernt"], faelle[1:])
        self.assertTrue(job.exists())
        self.assertFalse((self.r / "batches" / "weg").exists())

    def test_einzelstart_skript(self):
        t = lauf_block("kc_a_1", Path("/j/kc_a_1"), Path("/p"), "-c x", Path("/v"), True)
        self.assertIn("exit 1", t)                                           # Einzelstart: pmeteo-Fehler beendet
        self.assertIn("touch /j/kc_a_1/FERTIG", t)
        self.assertNotIn("\nlog ", "\n" + t)                               # ohne Batchprotokoll
        self.assertEqual(schaetzung_min({"modus": "oberflaeche"}), 8.0)
        t = lauf_block("kc_a_1", Path("/j/kc_a_1"), Path("/p"), "-c x", Path("/v"), False, palmrun="/b/bin/palmrun")
        self.assertIn("/b/bin/palmrun -r kc_a_1", t)
        self.assertIn("export PATH=/b/bin:", t)
        self.assertIn("-m klimacheck_web.ablegen kc_a_1 --git) >> /j/kc_a_1/ablegen.log 2>&1 || true", t)

    def test_ohne_palmrun_kein_start(self):
        self.sp.k.palmrun = ""
        with self.assertRaises(ValueError) as e:
            self.bt.anlegen("ohne", "hof", self.eintraege()[:1])
        self.assertIn("palmrun nicht gefunden", str(e.exception))


if __name__ == "__main__":
    unittest.main()
