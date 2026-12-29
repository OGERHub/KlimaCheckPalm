"""Batch und Warteschlange: anlegen, einreihen, Ablauf mit Attrappen für fall_bauen, pmeteo und palmrun (ohne PALM).

  python3 -m unittest discover web/tests
"""
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import shlex
from contextlib import redirect_stderr
from unittest import mock
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "core"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from klimacheck_web.batch import Batches, lauf_block, schaetzung_min  # noqa: E402
from klimacheck_web import warteschlange as ws  # noqa: E402
from klimacheck_web.speicher import Konfig, Speicher  # noqa: E402
from test_web import BAUM, hof  # noqa: E402

# fall_bauen-Attrappe: wird statt python aufgerufen (erstes Argument = fall_bauen.py)
FALL_BAUEN = """#!/usr/bin/env python3
import json, sys
from pathlib import Path
a = sys.argv[2:]
w = lambda k: a[a.index(k) + 1]
rezeptdatei = Path(w("--rezept"))
import hashlib
if hashlib.sha256(rezeptdatei.read_bytes()).hexdigest() != w("--rezept-sha256"):
    print("Rezept verändert", file=sys.stderr); sys.exit(2)
r = json.loads(rezeptdatei.read_text())
job = Path(r["jobs"]) / r["fall"]
notiz = r["notizen"]
if notiz.get("szenario_name") == "kaputt":
    print("Fehler: absichtlich", file=sys.stderr); sys.exit(2)
f = {"fall": r["fall"], "modus": r["rechnung"]["modus"], "pmeteo_noetig": r["rechnung"]["modus"] == "les",
     "les_ortszeit": [r["rechnung"]["von"], r["rechnung"]["bis"]], "laufkennzeichnung": r["laufkennzeichnung"],
     "fallrezept": {"datei": str(rezeptdatei), "sha256": w("--rezept-sha256"), "version":1}, **notiz}
(job / (r["fall"] + "_fall.json")).write_text(json.dumps(f, indent=2))
(job / (r["fall"] + ".yaml")).write_text("x")
print("gebaut", r["fall"])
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
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"zeitzone": "Europe/Berlin", "name": "hof"}))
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
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "tests"))
        from test_palm_quelltext import arbeitsordner      # LES-Läufe brauchen die PALM-Quelltextkorrekturen
        arbeitsordner(r, konf="test", arbeit=r)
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

    def abarbeiten(self, faelle, env=None):
        """Läufe nacheinander im Testprozess, ohne Ressourcenprüfung (die prüft test_warteschlange_zulassung)."""
        with mock.patch.dict(os.environ, env or self.env):
            for f in faelle:
                ws.lauf(self.sp.k, f)

    def eintraege(self):
        return [{"szenario": "ist", "einstellungen": {"von": 12, "bis": 13, "puffer": 5.0}},
                {"szenario": "plan", "einstellungen": {"von": 12, "bis": 13, "puffer": 5.0, "transpiration": False}},
                {"szenario": "ist", "einstellungen": {"modus": "oberflaeche", "von": 9, "bis": 18}}]

    def test_anlegen_reserviert_und_friert_ein(self):
        st = self.bt.anlegen("vergleich1", "hof", self.eintraege())
        faelle = [e["fall"] for e in st["eintraege"]]
        self.assertEqual(len(set(faelle)), 3)
        self.assertEqual([e["status"]["zustand"] for e in st["eintraege"]], ["wartet"] * 3)   # anlegen = einreihen
        self.assertEqual([e["fall"] for e in ws.eintraege(self.sp.k)], faelle)
        self.assertEqual(self.sp.faelle("hof"), [])                          # noch nicht gebaut
        plan = self.r / "jobs" / faelle[1] / f"{faelle[1]}_szenario.json"
        self.assertEqual(len(json.loads(plan.read_text())["massnahmen"]), 1)  # Szenario eingefroren
        self.sp.massnahme("hof", "plan", dict(BAUM, x=1015.0))
        self.assertEqual(len(json.loads(plan.read_text())["massnahmen"]), 1)
        from klimacheck_core.meldungen import Meldung
        with self.assertRaises(Meldung) as m:                              # gleiche Parameter: kein zweiter Lauf
            self.bt.anlegen("vergleich2", "hof", self.eintraege()[:1])
        self.assertEqual(m.exception.code, "msg.run.same_run_exists")
        b2 = self.bt.anlegen("vergleich3", "hof", [{"szenario": "ist", "einstellungen": {"von": 11, "bis": 13, "puffer": 5.0}}])
        self.assertNotIn(b2["eintraege"][0]["fall"], faelle)
        self.assertFalse((self.r / "batches" / "vergleich1" / "starten.sh").exists())
        self.assertIn("--rezept-sha256", st["eintraege"][0]["befehl"])
        rezept = json.loads((self.r / "jobs" / faelle[1] / f"{faelle[1]}_rezept.json").read_text())
        self.assertFalse(rezept["rechnung"]["transpiration"])
        self.assertEqual(rezept["notizen"]["batch"], "vergleich1")
        self.assertFalse((self.r / "jobs" / faelle[1] / "INPUT").exists())
        self.assertGreater(st["schaetzung_min"], 2 * 60)
        self.assertEqual(sorted(b["name"] for b in self.bt.liste("hof")), ["vergleich1", "vergleich3"])

    def test_rezeptliste_ungebaute_zuerst_neueste_oben(self):
        """Prüfbericht C11c (creu 25.12.2026): Auswahlfeld „Gespeichertes Fallrezept“: nicht gebaute zuerst, darin das
        neueste oben, dann die gebauten ebenso (Zeitpunkt: Änderungszeit der Rezeptdatei)."""
        import os
        jobs = self.r / "jobs"
        for i, (fall, gebaut) in enumerate((("kc_a", True), ("kc_b", False), ("kc_c", True), ("kc_d", False))):
            (jobs / fall).mkdir(parents=True)
            p = jobs / fall / f"{fall}_rezept.json"
            p.write_text(json.dumps({"fall": fall, "projekt": {"kennung": "hof", "szenario": "ist"}}))
            os.utime(p, ns=(10**18 + i * 10**9, 10**18 + i * 10**9))      # kc_a älteste, kc_d neueste
            if gebaut:
                (jobs / fall / f"{fall}_fall.json").write_text("{}")
        self.assertEqual([(r["fall"], r["gebaut"]) for r in self.sp.fall_rezepte("hof")],
                         [("kc_d", False), ("kc_b", False), ("kc_c", True), ("kc_a", True)])
        html = (Path(__file__).resolve().parents[1] / "klimacheck_web" / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<table id="faelle"></table>\n  <p class="hint" id="rezeptreihenhinweis" data-i18n="ui.runs.unbuilt_recipes_first">', html)

    def test_sichtbares_rezept_und_bau_desselben_plans(self):
        v = self.sp.fall_vorbereiten("hof", "plan", von=11, bis=14, sonne_ab=None)
        d = self.sp.fall_rezept(v["fall"])
        self.assertFalse(d["gebaut"])
        self.assertEqual(self.sp.fall_rezepte("hof")[0]["fall"], v["fall"])
        self.assertEqual(self.sp.fall_rezepte("fremd"), [])
        pfad = Path(v["fallrezept"]["datei"])
        vorher = pfad.read_bytes()
        self.sp.massnahme("hof", "plan", dict(BAUM, x=1017.))
        with self.assertRaises(ValueError):
            self.sp.rezept_bauen(v["fall"], "0" * 64)
        f = self.sp.rezept_bauen(v["fall"], d["sha256"])
        self.assertEqual(f["les_ortszeit"], [11, 14])
        self.assertEqual(pfad.read_bytes(), vorher)
        self.assertTrue(self.sp.fall_rezept(v["fall"])["gebaut"])
        with self.assertRaises(ValueError):
            self.sp.rezept_bauen(v["fall"], d["sha256"])

    def test_rezept_bau_verweigert_geaenderte_quellen(self):
        v = self.sp.fall_vorbereiten("hof", "ist")
        p = self.r / "pakete" / "hof" / "paket.json"
        p.write_text('{"name":"verändert"}')
        with self.assertRaises(ValueError):
            self.sp.rezept_bauen(v["fall"], v["fallrezept"]["sha256"])
        self.assertFalse((v["job"] / f'{v["fall"]}_fall.json').exists())

    def test_rezept_doppelbau_und_batchsteuerung_geschuetzt(self):
        import fcntl
        v = self.sp.fall_vorbereiten("hof", "ist")
        with (v["job"] / ".web-fallbau.lock").open("a") as sperre:
            fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError,"bereits gebaut"):
                self.sp.rezept_bauen(v["fall"],v["fallrezept"]["sha256"])
        b = self.bt.anlegen("einmal", "hof", self.eintraege()[:1])
        e = b["eintraege"][0]
        with self.assertRaisesRegex(ValueError,"Batch"):
            self.sp.rezept_bauen(e["fall"],e["fallrezept"]["sha256"])

    def test_formularkopie_erhaelt_eingefrorenes_modell_und_original(self):
        v = self.sp.fall_vorbereiten("hof","plan")
        old = self.sp.fall_rezept(v["fall"])
        snapshot = {p.name:p.read_bytes() for p in v["job"].iterdir() if p.is_file()}
        self.sp.massnahme("hof","plan",dict(BAUM,x=1018.))
        werte = {**old["rezept"]["rechnung"],"von":10,"bis":12,"sonne_ab":None,"transpiration":False}
        d = self.sp.rezept_kopieren(v["fall"],old["sha256"],werte,zweck="GUI-Prüfung",tags=["neu"])
        self.assertNotEqual(d["fall"],v["fall"])
        self.assertEqual(d["rezept"]["rechnung"],werte)
        a,b = Path(old["rezept"]["eingaben"]["szenario"]),Path(d["rezept"]["eingaben"]["szenario"])
        self.assertEqual(a.read_bytes(),b.read_bytes())
        self.assertEqual(len(json.loads(b.read_text())["massnahmen"]),1)
        self.assertEqual(snapshot,{p.name:p.read_bytes() for p in v["job"].iterdir() if p.is_file()})
        with self.assertRaises(ValueError):
            self.sp.rezept_kopieren(v["fall"],"0"*64,werte)
        wetter = {**old["wetter"],"t_max":38.}
        neu = self.sp.rezept_kopieren(v["fall"],old["sha256"],werte,wetter_werte=wetter)
        self.assertEqual(neu["wetter"]["t_max"],38.)
        self.assertEqual(self.sp.fall_rezept(v["fall"])["wetter"],old["wetter"])
        # Umgebung höchstens wie im eingefrorenen Paket der Vorlage (Teil 4a-C Punkt 7, Speicher.kontext_pruefen);
        # das heutige Paket des Projekts wird dafür nicht gelesen
        from unittest.mock import patch
        from klimacheck_core.meldungen import Meldung
        with patch.object(self.sp, "paket_ordner", side_effect=AssertionError("heutiges Paket gelesen")), \
             self.assertRaises(Meldung) as e:
            self.sp.rezept_kopieren(v["fall"],old["sha256"],{**werte,"kontext":10.})   # Testpaket ohne Umgebung
        self.assertEqual(e.exception.code,"msg.case_recipe.context_too_large")

    def test_kennzeichnung_vorbereitung_batch_und_fall(self):
        e = self.eintraege()[:1]
        e[0].update(zweck="Referenzvergleich", tags=["neue-kategorie", "bäume"])
        d = self.bt.anlegen("tags", "hof", e)
        fall = d["eintraege"][0]["fall"]
        job = self.r / "jobs" / fall
        k = json.loads((job / f"{fall}_kennzeichnung.json").read_text())
        self.assertEqual(k["zweck"], "Referenzvergleich")
        self.assertEqual(k["tags"], ["neue-kategorie", "bäume"])
        self.assertEqual(k, d["eintraege"][0]["laufkennzeichnung"])
        e[0]["tags"].append("nachtraeglich")
        subprocess.run(d["eintraege"][0]["befehl"], check=True, capture_output=True)
        self.assertEqual(json.loads((job / f"{fall}_fall.json").read_text())["laufkennzeichnung"], k)
        v = self.sp.fall_vorbereiten("hof", "plan")
        self.assertEqual(v["laufkennzeichnung"]["tags"], ["bäume"])
        self.assertEqual(v["laufkennzeichnung"]["zweck"], "Maßnahmenvergleich")
        with self.assertRaises(ValueError):
            self.bt.anlegen("ungueltig", "hof", [{"tags": ["<script>"], "szenario": "ist"}])
        self.assertFalse((self.r / "batches" / "ungueltig").exists())

    def test_eingefrorene_ausfuehrung_und_rezept_hash(self):
        from klimacheck_web.batch import fall_konfig
        d = self.bt.anlegen("konfig", "hof", self.eintraege()[:1])
        e = d["eintraege"][0];job = self.r / "jobs" / e["fall"]
        self.sp.k.palmrun_optionen = "-c geaendert -X 99"
        fk = fall_konfig(self.sp.k, e["fall"], job, e["fallrezept"])
        self.assertEqual(fk.palmrun_optionen, "-c test -X 8")      # alter Fall ohne palm_prozesse behält seine Zahl
        fj = job / f'{e["fall"]}_fall.json'
        alt = fj.read_text() if fj.exists() else None
        fj.write_text(json.dumps({**(json.loads(alt) if alt else {}), "palm_prozesse": 4}))
        self.assertEqual(fall_konfig(self.sp.k, e["fall"], job, e["fallrezept"]).palmrun_optionen, "-c test -X 4")
        fj.write_text(json.dumps({**(json.loads(alt) if alt else {}), "palm_prozesse": 64}))   # nie größer als -X
        self.assertEqual(fall_konfig(self.sp.k, e["fall"], job, e["fallrezept"]).palmrun_optionen, "-c test -X 8")
        if alt is None:
            fj.unlink()
        else:
            fj.write_text(alt)
        p = Path(e["fallrezept"]["datei"])
        r = json.loads(p.read_text());r["rechnung"]["bis"] = 14;p.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError, "verändert"):
            fall_konfig(self.sp.k, e["fall"], job, e["fallrezept"])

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

    def test_feste_richtung_im_batch(self):
        """Punkt 4d (creu 24.12.2026): richtung_fest ist eine zulässige Batch-Einstellung und geht an
        fall_vorbereiten; ohne Messreihe wird sie dort abgelehnt, der Batch bleibt ungeschrieben."""
        from klimacheck_core.meldungen import Meldung
        with self.assertRaises(Meldung) as m:
            self.bt.anlegen("richtung", "hof", [{"szenario": "ist", "einstellungen": {"von": 12, "bis": 13,
                                                                                    "richtung_fest": 200}}])
        self.assertEqual(m.exception.code, "msg.forcing.case_direction_not_allowed")
        self.assertFalse((self.r / "batches" / "richtung").exists())
        self.assertEqual(list((self.r / "jobs").iterdir()), [])

    def test_ablauf(self):
        e = self.eintraege() + [{"szenario": "ist", "einstellungen": {"von": 14, "bis": 15}}]
        st = self.bt.anlegen("lauf", "hof", e)
        faelle = [x["fall"] for x in st["eintraege"]]
        env = dict(self.env, KC_TEST_ABSTURZ=faelle[3])
        self.abarbeiten(faelle, env)
        # je LES fünf Zeilen zu den PALM-Quelltextkorrekturen (Randkorrekturen, creu 25.12.2026): ganzes Protokoll lesen
        st = self.bt.status("lauf", log_zeilen=100)
        self.assertEqual([x["status"]["zustand"] for x in st["eintraege"]],
                         ["fertig", "fertig", "fertig", "abgebrochen"])
        self.assertTrue(st["beendet"])
        log = "\n".join(st["log_ende"])
        for teil in ("eingereiht (Batch lauf)", "Fall bauen", "pmeteo -c", "palmrun -r", "fertig",
                     "PALM hat abgebrochen (surface_layer_fluxes_mod.f90:817)"):
            self.assertIn(teil, log)
        self.assertFalse([z for z in log.splitlines() if faelle[2] in z and "pmeteo -c" in z])   # Oberfläche ohne pmeteo
        self.assertEqual(ws.eintraege(self.sp.k), [])                       # Warteschlange leer
        f = json.loads((self.r / "jobs" / faelle[1] / f"{faelle[1]}_fall.json").read_text())
        self.assertEqual((f["standort_id"], f["szenario_name"], f["batch"]), ("hof", "plan", "lauf"))
        self.assertEqual(len(self.sp.faelle("hof")), 4)
        self.assertEqual(self.sp.aktive_laeufe(), [])
        with self.assertRaises(ValueError):                                  # nichts mehr geplant
            self.bt.starten("lauf")

    def test_fallbau_fehler_haelt_nicht_an(self):
        self.sp.neues_szenario("hof", "kaputt")
        st = self.bt.anlegen("f", "hof", [{"szenario": "kaputt", "einstellungen": {"von": 12, "bis": 13}},
                                         {"szenario": "ist", "einstellungen": {"von": 12, "bis": 13}}])
        self.abarbeiten([x["fall"] for x in st["eintraege"]])
        z = [x["status"]["zustand"] for x in self.bt.status("f")["eintraege"]]
        self.assertEqual(z, ["abgebrochen", "fertig"])
        self.assertIn("konnte nicht gebaut werden", "\n".join(self.bt.status("f")["log_ende"]))

    def test_loeschen_nimmt_nur_geplante_zurueck(self):
        st = self.bt.anlegen("weg", "hof", self.eintraege())
        faelle = [x["fall"] for x in st["eintraege"]]
        job = self.r / "jobs" / faelle[0]                                   # einen „gebaut“ machen
        (job / f"{faelle[0]}_fall.json").write_text(json.dumps({"fall": faelle[0], "standort_id": "hof",
                                                                "les_ortszeit": [12, 13]}))
        d = self.bt.loeschen("weg")
        self.assertEqual(d["faelle_entfernt"], faelle[1:])
        self.assertTrue(job.exists())
        self.assertEqual(ws.eintraege(self.sp.k), [])                       # aus der Warteschlange genommen
        self.assertFalse((self.r / "batches" / "weg").exists())

    def test_einzelstart_skript(self):
        t = lauf_block("kc_a_1", Path("/j/kc_a_1"), Path("/p"), "-c x", Path("/v"), True)
        self.assertIn("exit 1", t)                                           # Einzelstart: pmeteo-Fehler beendet
        self.assertIn("touch /j/kc_a_1/FERTIG", t)
        self.assertNotIn("\nlog ", "\n" + t)                               # ohne Batchprotokoll
        self.assertEqual(schaetzung_min({"modus": "oberflaeche"}), 8.0)
        # LES und RANS ab 00:00 bis Sonnenuntergang (Projektleiter 22.12.2026): Köln 20. Juli 0–22 Uhr = 22 h
        from klimacheck_core import laufzeit
        # Versatz des Falls aus der Paketzeitzone (Ortszeit, creu 24.12.2026), keine Vorgabe 2 mehr
        sonne = {"sonne_ab": 1.5, "tag": "2026-07-20", "puffer": 2.0}
        self.assertEqual(schaetzung_min({**sonne, "modus": "les"}, 2), laufzeit.schaetzung_min(60.0 * 22, 2.0))
        self.assertEqual(schaetzung_min({**sonne, "modus": "rans"}, 2), laufzeit.schaetzung_min(60.0 * 22, 2.0))
        self.assertEqual(schaetzung_min({**sonne, "modus": "les"}), laufzeit.schaetzung_min(0.0, 2.0))
        self.assertEqual(schaetzung_min({**sonne, "modus": "les", "utc_versatz": 2}), laufzeit.schaetzung_min(0.0, 2.0))
        t = lauf_block("kc_a_1", Path("/j/kc_a_1"), Path("/p"), "-c x", Path("/v"), False, palmrun="/b/bin/palmrun")
        self.assertIn("/b/bin/palmrun -r kc_a_1", t)
        self.assertIn("export PATH=/b/bin:", t)
        self.assertIn("-m klimacheck_web.ablegen kc_a_1 --git) >> /j/kc_a_1/ablegen.log 2>&1 || true", t)

    def test_zuschnitt_nach_erfolg_vor_fertig_und_ablegen(self):
        """Phase 3b Punkt 4: Zuschnitt nur im Erfolgszweig, vor FERTIG/ablegen, nie bei GESICHERT oder Abbruch."""
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp) / "kc_z_1"
            job.mkdir()
            for modus in (None, "les"):
                if modus:
                    (job / "kc_z_1_fall.json").write_text(json.dumps({"modus": modus}), encoding="utf-8")
                for log in (None, "batch.log"):
                    with self.subTest(modus=modus, log=log):
                        t = lauf_block("kc_z_1", job, Path("/p"), "-c x", Path("/v"), False, log=log)
                        subprocess.run(["bash", "-n", "-c", t], check=True)          # gültige Shell
                        z = t.index("-m klimacheck_core.zuschnitt " + shlex.quote(str(job)))
                        self.assertLess(t.index("palmrun finished"), z)
                        self.assertLess(z, t.index(f"touch {shlex.quote(str(job))}/FERTIG"))
                        self.assertLess(z, t.index("-m klimacheck_web.ablegen"))
                        self.assertLess(z, t.index(f"else touch {shlex.quote(str(job))}/ABGEBROCHEN"))
                        self.assertEqual(t.count("klimacheck_core.zuschnitt"), 1)
                        self.assertIn("zuschnitt.log 2>&1 || ", t)
                        self.assertIn("Zuschnitt fehlgeschlagen" if log else "|| true; touch", t)
                        if modus == "les":                                       # GESICHERT-Zweig davor, ohne Zuschnitt
                            self.assertLess(t.index(f"touch {shlex.quote(str(job))}/GESICHERT"), z)

    def test_mpirun_ohne_netz_vor_dem_palm_start(self):
        """PALM ohne Netzwerkverbindung (creu 27.12.2026): Das Laufskript setzt OMPI_MCA_oob_tcp_if_include=lo vor
        dem PALM-Start, bei neuem Lauf und bei Weiterrechnen, in jedem Modus; ein gesetzter Wert bleibt. Ebenso
        PMIX_MCA_ptl_tcp_if_include=lo (Open MPI 5) und HWLOC_LIBXML=0 gegen den XML-Absturz in MPI_INIT unter Open MPI 5.0.7 (creu 27.12.2026)."""
        from klimacheck_core import laufzeit
        zeile = ('export OMPI_MCA_oob_tcp_if_include="${OMPI_MCA_oob_tcp_if_include:-lo}" '
                 'PMIX_MCA_ptl_tcp_if_include="${PMIX_MCA_ptl_tcp_if_include:-lo}" '
                 'PRTE_MCA_hwloc_default_binding_policy="${PRTE_MCA_hwloc_default_binding_policy:-none}" '
                 'HWLOC_LIBXML="${HWLOC_LIBXML:-0}"')
        self.assertEqual(laufzeit.mpi_ohne_netz(), zeile)
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp) / "kc_n_1"
            job.mkdir()
            for modus in (None, "oberflaeche", "rans", "les"):
                if modus:
                    (job / "kc_n_1_fall.json").write_text(json.dumps({"modus": modus}), encoding="utf-8")
                for pmeteo, fortsetzen in ((False, False), (True, False), (False, True)):
                    with self.subTest(modus=modus, pmeteo=pmeteo, fortsetzen=fortsetzen):
                        t = lauf_block("kc_n_1", job, Path("/p"), "-c x", Path("/v"), pmeteo,
                                       palmrun="/b/bin/palmrun", fortsetzen=fortsetzen)
                        self.assertEqual(t.count(zeile), 1)
                        start = t.index("klimacheck_web.palmteile") if modus == "les" else t.index("/b/bin/palmrun -r")
                        self.assertLess(t.index(zeile), start)
                        self.assertLess(t.index("export PATH=/b/bin:"), t.index(zeile))
            # ausgeführt: ohne Wert lo, ein gesetzter Wert gilt weiter
            (job / "kc_n_1_fall.json").write_text(json.dumps({"modus": "oberflaeche"}), encoding="utf-8")
            palmrun = job / "palmrun-test"
            palmrun.write_text('#!/usr/bin/env bash\necho "oob=$OMPI_MCA_oob_tcp_if_include pmix=$PMIX_MCA_ptl_tcp_if_include bind=$PRTE_MCA_hwloc_default_binding_policy xml=$HWLOC_LIBXML"\n')
            palmrun.chmod(0o700)
            skript = lauf_block("kc_n_1", job, job, "", job, False, palmrun=str(palmrun))
            env = {k: v for k, v in os.environ.items() if k not in ("OMPI_MCA_oob_tcp_if_include", "PMIX_MCA_ptl_tcp_if_include",
                                                          "PRTE_MCA_hwloc_default_binding_policy", "HWLOC_LIBXML")}
            for gesetzt, erwartet in (({}, "oob=lo pmix=lo bind=none xml=0"),
                                      ({"OMPI_MCA_oob_tcp_if_include": "enp3s0", "PMIX_MCA_ptl_tcp_if_include": "enp3s0",
                                        "PRTE_MCA_hwloc_default_binding_policy": "core", "HWLOC_LIBXML": "1"},
                                       "oob=enp3s0 pmix=enp3s0 bind=core xml=1")):
                subprocess.run(["bash", "-c", skript], env={**env, **gesetzt}, capture_output=True)
                self.assertIn(erwartet, (job / "palmrun.log").read_text(encoding="utf-8"))

    def test_startordner_je_lauf_und_aufraeumen(self):
        """Eigener Startordner je Lauf (creu 28.12.2026): palmrun startet aus <palm_arbeit>/start/<fall> mit Verweis auf
        die -c-Konfiguration; nach Erfolg wird er entfernt, bei Abbruch bleibt er; angezeigte Befehle ebenso."""
        from klimacheck_web.batch import lauf_befehle
        with tempfile.TemporaryDirectory() as tmp:
            arbeit = Path(tmp) / "palm"; arbeit.mkdir()
            (arbeit / ".palm.config.x").write_text("%base_directory /x\n")
            palmrun = Path(tmp) / "palmrun-test"
            palmrun.write_text('#!/usr/bin/env bash\necho "start=$(pwd)"; [ -f .palm.config.x ] && echo konfiguration; '
                               '[ -f "$KC_TEST_FEHLER" ] && exit 1; echo "palmrun finished"\n')
            palmrun.chmod(0o700)
            for fall in ("kc_a_1", "kc_b_1"):
                job = Path(tmp) / "jobs" / fall; job.mkdir(parents=True)
                (job / f"{fall}_fall.json").write_text(json.dumps({"modus": "oberflaeche"}), encoding="utf-8")
                skript = lauf_block(fall, job, arbeit, "-c x", job, False, palmrun=str(palmrun))
                subprocess.run(["bash", "-c", skript], capture_output=True, env={**os.environ, "KC_TEST_FEHLER": str(job / "f")})
                log = (job / "palmrun.log").read_text(encoding="utf-8")
                self.assertIn(f"start={arbeit / 'start' / fall}\nkonfiguration\n", log)
                self.assertTrue((job / "FERTIG").exists())
                self.assertFalse((arbeit / "start" / fall).exists())                 # nach Erfolg entfernt
                (job / "f").touch(); (job / "FERTIG").unlink()                       # zweiter Start: Abbruch
                subprocess.run(["bash", "-c", skript], capture_output=True, env={**os.environ, "KC_TEST_FEHLER": str(job / "f")})
                self.assertTrue((job / "ABGEBROCHEN").exists())
                self.assertTrue((arbeit / "start" / fall / ".palm.config.x").is_symlink())   # bei Abbruch bleibt er
                zeile = lauf_befehle(fall, job, arbeit, "-c x", job, False, palmrun=str(palmrun))[-1]
                r = subprocess.run(["bash", "-c", zeile], capture_output=True, text=True)
                self.assertIn(f"start={arbeit / 'start' / fall}\nkonfiguration\n", r.stdout)   # Selbststart ebenso
            self.assertTrue((arbeit / ".palm.config.x").is_file())

    def test_rans_abschluss_prueft_modellzeit_und_frische_windausgaben(self):
        from netCDF4 import Dataset
        from klimacheck_web.batch import rans_lauf_fertig

        fall = "kc_rans"
        job = self.sp.k.jobs / fall
        (job / "MONITORING").mkdir(parents=True)
        (job / "OUTPUT").mkdir()
        (job / f"{fall}_fall.json").write_text(json.dumps({"modus": "rans", "rans": {"end_time_s": 900}}))
        start = job / ".rans-laufstart"
        start.touch()
        rc = job / "MONITORING" / f"{fall}_rc.000"
        rc.write_text("1 10 000:00:00.56  0.0002D\n")
        self.assertFalse(rans_lauf_fertig(job, fall))
        rc.write_text("1 25000 000:15:00.02  0.0340D\n")
        self.assertFalse(rans_lauf_fertig(job, fall))
        for art, names in (("xy", ("u_xy", "v_xy")), ("pr", ("u", "v"))):
            datei = job / "OUTPUT" / f"{fall}_{art}.000.nc"
            with Dataset(datei, "w") as nc:
                nc.createDimension("time", 1)
                for name in names:
                    nc.createVariable(name, "f4", ("time",))[:] = [1]
        self.assertTrue(rans_lauf_fertig(job, fall))
        os.utime(datei, (1, 1))
        self.assertFalse(rans_lauf_fertig(job, fall))
        palmrun = job / "palmrun-test"
        palmrun.write_text("#!/usr/bin/env bash\nprintf '%s\\n' 'ID: PAC0318' 'palmrun finished'\n")
        palmrun.chmod(0o700)
        skript = lauf_block(fall, job, job, "", job, False, palmrun=str(palmrun))
        subprocess.run(["bash", "-c", skript], check=True, capture_output=True)
        self.assertTrue((job / "ABGEBROCHEN").exists())
        self.assertFalse((job / "FERTIG").exists())

    def test_ohne_palmrun_kein_start(self):
        self.sp.k.palmrun = ""
        with self.assertRaises(ValueError) as e:
            self.bt.anlegen("ohne", "hof", self.eintraege()[:1])
        self.assertIn("palmrun nicht gefunden", str(e.exception))

    def test_einzelstart_und_warteschutz(self):
        fall = "kc_hof_neu_1"
        job = self.r / "jobs" / fall
        job.mkdir()
        (job / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False}))
        self.assertEqual(self.sp.lauf_starten(fall)["zustand"], "wartet")
        with self.assertRaises(ValueError):                                  # nicht zweimal einreihen
            self.sp.lauf_starten(fall)
        with self.assertRaises(ValueError):                                  # wartend nicht löschen
            self.sp.fall_loeschen(fall)
        self.abarbeiten([fall])
        self.assertEqual(self.sp.lauf_status(fall)["zustand"], "fertig")
        self.assertEqual(ws.status(job)["zustand"], "done")
        with self.assertRaises(ValueError):                                  # fertig bleibt fertig
            self.sp.lauf_starten(fall)

    def test_neu_starten_verwirft_keine_sicherung(self):
        """Mit Sicherungsdaten lehnen Einzelstart, Admin-Start mit Ressourcenfreigabe und Batch einen Start von vorn
        ab; nur die ausdrückliche Bestätigung startet von vorn (creu 24.12.2026)."""
        from klimacheck_web import sprachmodul
        fall = "kc_gesichert_1"
        job = self.r / "jobs" / fall
        job.mkdir()
        (job / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False, "modus": "rans"}))
        (job / "RESTART").mkdir()
        (job / "RESTART" / f"{fall}_d3d.000").write_text("x")
        ws.status_setzen(job, zustand="saved", sicherung={"modellzeit_s": 10800.0, "endzeit_s": 79200.0})
        for override in (False, True):
            with self.subTest(override=override), self.assertRaises(ws.Meldung) as m:
                self.sp.lauf_starten(fall, ressourcen_override=override)
            self.assertEqual(m.exception.code, "msg.run.restart_discards_backup")
            self.assertEqual((m.exception.params["model_time"], m.exception.params["end_time"]), ("3:00", "22:00"))
            self.assertIsNone(ws.eintrag(self.sp.k, fall))
        de = sprachmodul.meldungstext(m.exception.code, m.exception.params, "de")
        en = sprachmodul.meldungstext(m.exception.code, m.exception.params, "en")
        self.assertIn("3:00 von 22:00 Modellstunden", de)
        self.assertIn("Ab Sicherung weiterrechnen", de)
        self.assertIn("3:00 of 22:00 model hours", en)
        self.assertIn("Continue from save point", en)
        self.assertTrue((job / "RESTART" / f"{fall}_d3d.000").exists())
        rolle, self.sp.k.rolle = self.sp.k.rolle, "web"           # getrennte Rolle: Ablehnung schon auf dem Webknoten
        try:
            with self.assertRaises(ws.Meldung) as m:
                self.sp.lauf_starten(fall)
            self.assertEqual(m.exception.code, "msg.run.restart_discards_backup")
        finally:
            self.sp.k.rolle = rolle
        self.assertEqual(self.sp.lauf_starten(fall, sicherung_verwerfen=True)["zustand"], "wartet")
        self.assertIs(ws.eintrag(self.sp.k, fall).get("sicherung_verwerfen"), True)   # palmteile löscht nur damit
        eintrag = [json.loads(z) for z in self.sp.k.protokoll.read_text().splitlines()][-1]
        self.assertEqual((eintrag["aktion"], eintrag["sicherung_verworfen"]), ("lauf_eingereiht", True))
        # Batch (ältere, nie gestartete Batches): ein geplanter Fall mit Sicherungsdaten wird nicht eingereiht
        alt = "kc_batchalt_1"
        (self.r / "jobs" / alt / "RESTART").mkdir(parents=True)
        (self.r / "jobs" / alt / "RESTART" / f"{alt}_d3d.000").write_text("x")
        (self.r / "jobs" / alt / "BATCH").write_text("altbatch")
        (self.r / "batches" / "altbatch").mkdir(parents=True)
        (self.r / "batches" / "altbatch" / "batch.json").write_text(json.dumps(
            {"name": "altbatch", "standort": "hof", "erstellt": "2026-12-01T00:00:00Z",
             "eintraege": [{"fall": alt, "befehl": ["true"]}]}))
        with self.assertRaises(ws.Meldung) as m:
            self.bt.starten("altbatch")
        self.assertEqual(m.exception.code, "msg.run.restart_discards_backup_time_unknown")
        self.assertIsNone(ws.eintrag(self.sp.k, alt))

    def test_start_und_weiterrechnen_tragen_palm_quelltext_nach(self):
        """Gebaute LES ohne USER_CODE-Datei bekommen die PALM-Quelltextkorrektur vor Start und Weiterrechnen, mit der
        Startkonfiguration (palmrun_optionen -c test); RANS bleibt unverändert, ein Fehler reiht nicht ein."""
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "tests"))
        from test_palm_quelltext import arbeitsordner
        from klimacheck_core import palm_quelltext as pq
        self.sp.k.palm_arbeit = arbeitsordner(self.r, konf="test")
        for fall, modus in (("kc_les_1", "les"), ("kc_rans_1", "rans"), ("kc_les_2", "les")):
            job = self.r / "jobs" / fall
            job.mkdir()
            (job / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False, "modus": modus}))
        self.sp.lauf_starten("kc_les_1")
        self.sp.lauf_starten("kc_rans_1")
        fj = json.loads((self.r / "jobs" / "kc_les_1" / "kc_les_1_fall.json").read_text())
        self.assertTrue((self.r / "jobs" / "kc_les_1" / "USER_CODE" / pq.DATEI).is_file())
        self.assertEqual((fj["palm_quelltext"][0]["palm_konfiguration"], fj["palm_quelltext"][0]["nachgetragen"]),
                         ("test", True))
        self.assertFalse((self.r / "jobs" / "kc_rans_1" / "USER_CODE").exists())
        # Weiterrechnen eines Altfalls ohne Datei
        job = self.r / "jobs" / "kc_les_2"
        (job / "RESTART").mkdir()
        (job / "RESTART" / "kc_les_2_d3d.000").write_text("x")
        ws.status_setzen(job, zustand="saved", sicherung={"modellzeit_s": 1800.0, "endzeit_s": 3600.0})
        self.sp.lauf_weiterrechnen("kc_les_2")
        self.assertTrue((job / "USER_CODE" / pq.DATEI).is_file())
        # Fehlende Quelle: Meldung, nicht eingereiht
        fall = "kc_les_3"
        (self.r / "jobs" / fall).mkdir()
        (self.r / "jobs" / fall / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False, "modus": "les"}))
        (self.sp.k.palm_arbeit / "MAKE_DEPOSITORY_test" / pq.DATEI).unlink()
        with self.assertRaises(ws.Meldung) as m:
            self.sp.lauf_starten(fall)
        self.assertEqual(m.exception.code, "msg.palm_source.source_missing")
        self.assertIsNone(ws.eintrag(self.sp.k, fall))

    def test_kommandozeile_einreihen_und_weiterrechnen(self):
        """warteschlange einreihen auf der Kommandozeile verwirft keine Sicherung ohne --sicherung-verwerfen;
        einreihen und weiterrechnen bekommen die PALM-Quelltextkorrekturen im Lauf vor dem Startskript (25.12.2026)."""
        import dataclasses
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "tests"))
        from test_palm_quelltext import arbeitsordner
        from klimacheck_core import palm_quelltext as pq
        self.sp.k.palm_arbeit = arbeitsordner(self.r, konf="test")
        konfig = self.r / "konfig.json"
        konfig.write_text(json.dumps(dataclasses.asdict(self.sp.k), default=str))
        fall = "kc_cli_1"
        job = self.r / "jobs" / fall
        job.mkdir()
        (job / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False, "modus": "les"}))
        (job / "RESTART").mkdir()
        (job / "RESTART" / f"{fall}_d3d.000").write_text("x")
        ws.status_setzen(job, zustand="saved", sicherung={"modellzeit_s": 16200.0, "endzeit_s": 79200.0})
        for sprache, text in (("de", "4:30 von 22:00 Modellstunden"), ("en", "4:30 of 22:00 model hours")):
            with self.subTest(sprache=sprache), redirect_stderr(io.StringIO()) as fehler:
                self.assertEqual(ws.main(["einreihen", fall, "--konfig", str(konfig), "--sprache", sprache]), 1)
            self.assertIn(text, fehler.getvalue())
            self.assertIsNone(ws.eintrag(self.sp.k, fall))
        # weiterrechnen reiht ein; der Lauf trägt beide Korrekturen nach, bevor PALM startet
        self.assertEqual(ws.main(["weiterrechnen", fall, "--konfig", str(konfig)]), 0)
        self.assertTrue(ws.eintrag(self.sp.k, fall)["fortsetzen"])
        self.abarbeiten([fall])
        for d in pq.DATEIEN:
            self.assertTrue((job / "USER_CODE" / d).is_file(), d)
        fj = json.loads((job / f"{fall}_fall.json").read_text())
        self.assertEqual([e["datei"] for e in fj["palm_quelltext"]], [f"USER_CODE/{k['datei']}" for k in pq.KORREKTUREN])
        log = [json.loads(z) for z in (ws.ordner(self.sp.k) / "protokoll.jsonl").read_text().splitlines()]
        self.assertEqual([z["params"]["file"] for z in log if z["code"] == "log.queue.palm_source_added"],
                         [f"USER_CODE/{k['datei']}" for k in pq.KORREKTUREN])
        # mit ausdrücklicher Bestätigung reiht einreihen von vorn ein
        fall2 = "kc_cli_2"
        job2 = self.r / "jobs" / fall2
        (job2 / "RESTART").mkdir(parents=True)
        (job2 / f"{fall2}_fall.json").write_text(json.dumps({"pmeteo_noetig": False, "modus": "rans"}))
        (job2 / "RESTART" / f"{fall2}_d3d.000").write_text("x")
        self.assertEqual(ws.main(["einreihen", fall2, "--konfig", str(konfig), "--sicherung-verwerfen"]), 0)
        self.assertIsNotNone(ws.eintrag(self.sp.k, fall2))
        # fehlt die Quelle, endet der Lauf mit Meldung vor PALM
        fall3 = "kc_cli_3"
        (self.r / "jobs" / fall3).mkdir()
        (self.r / "jobs" / fall3 / f"{fall3}_fall.json").write_text(json.dumps({"pmeteo_noetig": False, "modus": "les"}))
        (self.sp.k.palm_arbeit / "MAKE_DEPOSITORY_test" / pq.DATEI_ECKEN).unlink()
        self.assertEqual(ws.main(["einreihen", fall3, "--konfig", str(konfig)]), 0)
        self.abarbeiten([fall3])
        st = ws.status(self.r / "jobs" / fall3)
        self.assertEqual((st["zustand"], st["message"]["code"]), ("failed", "msg.palm_source.source_missing"))
        self.assertFalse((self.r / "jobs" / fall3 / "ausfuehren.sh").exists())

    def test_warteschlange_pid_ohne_startzeit_gilt_nicht_als_lebend(self):
        with mock.patch.object(ws.rs, "prozesskennung", return_value=None):
            self.assertFalse(ws.lebt({"pid": 78654, "pid_start": None}))

    def test_warteschlange_nimmt_gleichzeitigen_auftrag_nur_einmal_an(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event

        fall = "kc_gleichzeitig"
        (self.sp.k.jobs / fall).mkdir()
        zuerst_geprueft = Event()
        zweiter_aufgerufen = Event()
        nochmal_geprueft = Event()
        freigabe = Event()
        eintrag = ws.eintrag

        def nachsehen(k, fall):
            vorhandener = eintrag(k, fall)
            if zuerst_geprueft.is_set():
                nochmal_geprueft.set()
            else:
                zuerst_geprueft.set()
                if not freigabe.wait(5):
                    raise TimeoutError("Testfreigabe fehlt")
            return vorhandener

        def zweiter_aufruf():
            zweiter_aufgerufen.set()
            return ws.einreihen(self.sp.k, fall)

        with mock.patch.object(ws, "eintrag", side_effect=nachsehen), ThreadPoolExecutor(max_workers=2) as pool:
            erster = pool.submit(ws.einreihen, self.sp.k, fall)
            try:
                self.assertTrue(zuerst_geprueft.wait(2))
                zweiter = pool.submit(zweiter_aufruf)
                self.assertTrue(zweiter_aufgerufen.wait(2))
                self.assertFalse(nochmal_geprueft.wait(0.2))
            finally:
                freigabe.set()
            self.assertEqual(erster.result(timeout=2)["fall"], fall)
            with self.assertRaises(ValueError) as fehler:
                zweiter.result(timeout=2)
            self.assertEqual(fehler.exception.code, "msg.run.already_queued")
        self.assertEqual([e["fall"] for e in ws.eintraege(self.sp.k)], [fall])

    def test_kindprozess_erhaelt_datenpfade_aus_konfig_statt_geerbter_umgebung(self):
        fall='kc_konfig_ablage';job=self.sp.k.jobs/fall;job.mkdir(parents=True)
        prozess=mock.MagicMock();prozess.pid=987654
        e={'fall':fall,'sprache':'de'}
        with mock.patch.dict(os.environ, {'KC_DATEN':str(self.r/'falsche_daten'),
                                         'KC_PAKETE':str(self.r/'falsche_pakete')}), \
             mock.patch.object(ws.subprocess,'Popen',return_value=prozess) as start, \
             mock.patch.object(ws.rs,'prozesskennung',return_value='synthetisch'):
            try:
                ws._starten(self.sp.k,e,1,1,0)
                env=start.call_args.kwargs['env']
                for key,attr in (('KC_DATEN','daten'),('KC_PAKETE','pakete'),('KC_SZENARIEN','szenarien'),
                                 ('KC_PROTOKOLL','protokoll'),('KC_JOBS','jobs'),('KC_BATCHES','batches')):
                    self.assertEqual(env[key],str(getattr(self.sp.k,attr)))
                with mock.patch.dict(os.environ,env,clear=True):
                    ablage_konfig=Konfig(palmrun='/bin/true')
                self.assertEqual(ablage_konfig.daten,self.sp.k.daten)
                self.assertEqual(ablage_konfig.pakete,self.sp.k.pakete)
            finally:
                ws._KINDER.pop(prozess.pid,None)

    def test_warteschlange_sichert_pid_vor_erster_kindphase(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event

        fall = "kc_schneller_start"
        job = self.sp.k.jobs / fall
        job.mkdir()
        (job / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False}))
        ws.einreihen(self.sp.k, fall)
        starts = []
        kind_begonnen = Event()
        auftrag_gelesen = Event()
        eintrag = ws.eintrag
        fake_pid = 78654

        def nachsehen(k, fall):
            auftrag_gelesen.set()
            return eintrag(k, fall)

        def laufprozess():
            kind_begonnen.set()
            return ws.lauf(self.sp.k, fall)

        def popen(argv, **kwargs):
            prozess = mock.MagicMock()
            if "--konfig" in argv:
                starts.append(pool.submit(laufprozess))
                self.assertTrue(kind_begonnen.wait(2))
                self.assertFalse(auftrag_gelesen.wait(0.2))
                prozess.pid = fake_pid
            else:
                self.assertEqual(ws.status(job)["pid"], fake_pid)
                self.assertEqual(ws.status(job)["zustand"], "running")
                (job / "FERTIG").touch()
            return prozess

        with ThreadPoolExecutor(max_workers=1) as pool, \
             mock.patch.object(ws, "eintrag", side_effect=nachsehen), \
             mock.patch.object(ws.subprocess, "Popen", side_effect=popen), \
             mock.patch.object(ws.rs, "prozesskennung", return_value="test"), \
             mock.patch.object(ws.rs, "momentaufnahme", return_value={}), \
             mock.patch.object(ws.rs, "zulassung", return_value={"startbar": True, "ram_reserve": 0}):
            try:
                ws.durchgang(self.sp.k)
                self.assertEqual(starts[0].result(timeout=3), 0)
            finally:
                ws._KINDER.pop(fake_pid, None)
        self.assertEqual(ws.status(job)["zustand"], "done")

    def test_lauf_anhalten_und_fortsetzen(self):
        """Pausieren hält die ganze Sitzung an (SIGSTOP), Fortsetzen lässt sie weiterlaufen; die Reservierung
        bleibt bestehen, die Pausendauer wird gezählt (Festlegung 06.12.2026)."""
        import subprocess
        import time

        def zustand(pid):
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        job = self.r / "jobs" / "kc_pause_1"
        job.mkdir()
        p = subprocess.Popen(["sleep", "30"], start_new_session=True)
        self.addCleanup(p.kill)
        try:
            ws.status_setzen(job, zustand="running", pid=p.pid, pid_start=ws.rs.prozesskennung(p.pid), kerne=2)
            st = ws.anhalten(self.sp.k, "kc_pause_1", True)
            self.assertTrue(st["angehalten"])
            time.sleep(0.2)
            self.assertEqual(zustand(p.pid), "T")
            self.assertEqual(ws.anhalten(self.sp.k, "kc_pause_1", True)["angehalten"], st["angehalten"])  # idempotent
            st = ws.anhalten(self.sp.k, "kc_pause_1", False)
            self.assertIsNone(st["angehalten"])
            self.assertGreaterEqual(st["pausen_s"], 0.0)
            time.sleep(0.2)
            self.assertIn(zustand(p.pid), ("S", "R"))
            self.assertEqual(ws.status(job)["kerne"], 2)                 # Reservierung unverändert
        finally:
            p.kill()
            p.wait()
        with self.assertRaises(ws.Meldung):
            ws.anhalten(self.sp.k, "kc_pause_1", True)                     # läuft nicht mehr

    def test_sichern_und_ab_sicherung_weiterrechnen(self):
        """LES rechnet über palmteile; ein gesicherter oder abgebrochener Lauf mit Sicherung wird ab der Sicherung
        wieder eingereiht, ohne pmeteo (Festlegung 06.12.2026)."""
        st = self.bt.anlegen("teile", "hof", self.eintraege()[:1])
        fall = st["eintraege"][0]["fall"]
        job = self.r / "jobs" / fall
        with self.assertRaises(ws.Meldung):
            ws.sichern(self.sp.k, fall)                                  # wartet nur, läuft nicht
        self.abarbeiten([fall])
        self.assertTrue(ws.status(job)["teile"])                         # palmteile markiert den Lauf
        self.assertEqual(self.sp.lauf_status(fall)["zustand"], "fertig")
        self.assertIn("klimacheck_web.palmteile", (job / "ausfuehren.sh").read_text())
        self.assertIn("d3# restart", (job / "palmrun.log").read_text())
        self.assertNotIn("svf", (job / "palmrun.log").read_text())          # keine Sichtfaktordatei (28.12.2026)
        with self.assertRaises(ws.Meldung):
            ws.weiterrechnen(self.sp.k, fall)                            # fertig bleibt fertig
        (job / "FERTIG").unlink()
        ws.status_setzen(job, zustand="saved", sicherung={"modellzeit_s": 1800.0, "endzeit_s": 3600.0})
        with self.assertRaises(ws.Meldung):
            ws.weiterrechnen(self.sp.k, fall)                            # keine Restart-Daten
        (job / "RESTART").mkdir(exist_ok=True)
        (job / "RESTART" / f"{fall}_d3d.000").write_text("x")
        (job / "INPUT").mkdir(exist_ok=True)
        (job / "INPUT" / f"{fall}_p3d").write_text("initializing_actions = 'read_from_file',\nend_time = 3600.0,\n")
        self.assertEqual(self.sp.lauf_status(fall)["zustand"], "gesichert")
        self.assertEqual(self.sp.lauf_status(fall)["sicherung"]["modellzeit_s"], 1800.0)
        d = ws.weiterrechnen(self.sp.k, fall)
        self.assertTrue(d["fortsetzen"])
        (job / "pmeteo.log").unlink(missing_ok=True)
        self.abarbeiten([fall])
        self.assertEqual(self.sp.lauf_status(fall)["zustand"], "fertig")
        self.assertFalse((job / "pmeteo.log").exists())                  # Fortsetzung ohne pmeteo
        log = (job / "palmrun.log").read_text()
        self.assertIn("d3r restart", log)
        self.assertTrue((job / "INPUT" / f"{fall}_p3dr").exists())
        self.assertEqual(list((job / "RESTART").iterdir()), [])          # nach dem Ende gelöscht

    def test_sichern_nur_mit_sicherungspunkten(self):
        """Vor dem Restart-Einbau gestartete Läufe schreiben keine Restart-Daten; DO_STOP_NOW würde sie ohne
        Sicherung beenden. sichern() lehnt sie ab (06.12.2026: kc_humf_ist_1, kc_mof_sapflow_ist_2)."""
        import subprocess
        job = self.r / "jobs" / "kc_alt_1"
        job.mkdir()
        (job / "kc_alt_1_fall.json").write_text(json.dumps({"modus": "les"}))
        p = subprocess.Popen(["sleep", "30"], start_new_session=True)
        self.addCleanup(p.kill)
        ws.status_setzen(job, zustand="running", pid=p.pid, pid_start=ws.rs.prozesskennung(p.pid), kerne=2)
        with self.assertRaises(ws.Meldung) as m:
            ws.sichern(self.sp.k, "kc_alt_1")
        self.assertEqual(m.exception.code, "msg.run.save_not_possible")
        self.assertFalse((job / ".sichern").exists())
        self.assertIsNone(ws.status(job).get("sichern_angefordert"))
        ws.status_setzen(job, teile=True)
        self.assertTrue(ws.sichern(self.sp.k, "kc_alt_1")["sichern_angefordert"])
        self.assertTrue((job / ".sichern").exists())
        p.kill(); p.wait()

    def test_warteschlange_gibt_sprache_der_anfrage_an_den_lauf(self):
        """Logs in der Sprache der startenden Person (Festlegung 05.12.2026, Weg 1): einreihen merkt sich die
        Sprache der Webanfrage, _starten setzt KC_SPRACHE für Fallbau, Lauf und Ablage."""
        from klimacheck_web import sprachmodul
        job = self.r / "jobs" / "kc_sprache_1"
        job.mkdir()
        marke = sprachmodul.ANFRAGE.set("en")
        try:
            d = ws.einreihen(self.sp.k, "kc_sprache_1")
        finally:
            sprachmodul.ANFRAGE.reset(marke)
        self.assertEqual(d["sprache"], "en")
        umgebungen = []

        def popen(argv, **kwargs):
            umgebungen.append(kwargs.get("env") or {})
            prozess = mock.MagicMock()
            prozess.pid = 424242
            return prozess
        with mock.patch.object(ws.subprocess, "Popen", side_effect=popen), \
             mock.patch.object(ws.rs, "prozesskennung", return_value="test"):
            try:
                ws._starten(self.sp.k, d, 1, 0, 0)
            finally:
                ws._KINDER.pop(424242, None)
        self.assertEqual(umgebungen[0]["KC_SPRACHE"], "en")

    def test_warteschlange_zulassung_und_reihenfolge(self):
        faelle = []
        for n in (1, 2, 3):
            job = self.r / "jobs" / f"kc_w_{n}"
            job.mkdir()
            (job / f"kc_w_{n}_fall.json").write_text(json.dumps({"pmeteo_noetig": False}))
            ws.einreihen(self.sp.k, f"kc_w_{n}")
            faelle.append(f"kc_w_{n}")
        gestartet = []

        def starten(k, e, kerne, ram, reserve):
            gestartet.append(e["fall"])
            return {"id": e["fall"], "gruppe": 0, "kerne": kerne, "ram": ram, "reserve": reserve}

        warten = {"code": "msg.run.wait_cores", "params": {"cores_busy": 8, "cores": 8, "budget": 8}}
        antworten = iter([{"startbar": True, "reasons": [], "ram_reserve": 0},
                          {"startbar": False, "reasons": [warten], "ram_reserve": 0}])
        with mock.patch.object(ws.rs, "momentaufnahme", return_value={}), \
             mock.patch.object(ws.rs, "zulassung", side_effect=lambda *a: next(antworten)), \
             mock.patch.object(ws, "_starten", side_effect=starten):
            ws.durchgang(self.sp.k)
        self.assertEqual(gestartet, ["kc_w_1"])                              # strenge Reihenfolge
        self.assertEqual(ws.status(self.r / "jobs" / "kc_w_2")["reasons"], [warten])
        self.assertEqual(self.sp.lauf_status("kc_w_2")["zustand"], "wartet")
        ws.nach_vorn(self.sp.k, "kc_w_3")
        self.assertEqual([e["fall"] for e in ws.eintraege(self.sp.k)][:2], ["kc_w_3", "kc_w_1"])
        self.assertEqual(self.sp.lauf_abbrechen("kc_w_2")["zustand"], "abgebrochen")   # Knopf „Abbrechen“ (wartend)
        self.assertEqual(ws.status(self.r / "jobs" / "kc_w_2")["zustand"], "cancelled")
        self.assertEqual(self.sp.lauf_status("kc_w_2")["message"]["code"], "msg.run.removed_from_queue")
        with self.assertRaises(ValueError):
            self.sp.lauf_abbrechen("kc_w_2")                                 # weder wartend noch laufend
        from klimacheck_core.meldungen import Meldung
        zu_viel = Meldung("msg.run.cores_exceed_budget", "16 Kerne angefordert, Rechnerbudget nur 6", cores=16, budget=6)
        with mock.patch.object(ws.rs, "zulassung", side_effect=zu_viel), \
             mock.patch.object(ws.rs, "momentaufnahme", return_value={}):
            ws.durchgang(self.sp.k)                                          # unmögliche Anforderung: Grund, kein Hängen
        self.assertEqual(ws.status(self.r / "jobs" / "kc_w_3")["message"]["code"], "msg.run.cores_exceed_budget")

    def test_warteschlange_override_pause_und_position(self):
        k = self.sp.k
        for fall in ("pausiert", "normal", "manuell", "entfernt"):
            job = k.jobs / fall
            job.mkdir()
            if fall == "manuell":
                ws.einreihen(k, fall, bauen=["fallbau"])
                continue
            (job / f"{fall}_fall.json").write_text(json.dumps({"pmeteo_noetig": False}))
            self.sp.lauf_starten(fall)
        ws.pausieren(k, "pausiert", True)
        self.assertTrue(self.sp.lauf_status("pausiert")["pausiert"])
        ws.verschieben(k, "entfernt", vorn=True)
        self.assertEqual(ws.eintraege(k)[0]["fall"], "entfernt")
        ws.verschieben(k, "entfernt", vorn=False)
        self.assertEqual(ws.eintraege(k)[-1]["fall"], "entfernt")
        ws.entfernen(k, "entfernt")
        self.assertTrue((k.jobs / "entfernt" / "entfernt_fall.json").exists())

        self.sp.lauf_starten("manuell", ressourcen_override=True)
        ws.pausieren(k, "manuell", True)
        ws.pausieren(k, "manuell", False)
        self.assertFalse(ws.eintrag(k, "manuell").get("ressourcen_override"))
        for _ in range(2):
            self.sp.lauf_starten("manuell", ressourcen_override=True)
        self.assertEqual([e["fall"] for e in ws.eintraege(k)], ["pausiert", "normal", "manuell"])
        self.assertEqual(self.sp.lauf_status("manuell")["message"]["code"], "msg.run.override_pending")

        reservierung = {"id": "manuell", "gruppe": 1, "kerne": 8, "ram": ws.rs.GIB, "reserve": 0}
        def aufnahme(belegt, g, proc):
            self.assertEqual(belegt, [reservierung])
            return {"physische_kerne": 10, "belegte_kerne": 8, "ram_gesamt": 64 * ws.rs.GIB,
                    "ram_verfuegbar": ws.rs.GIB, "ram_offen_reserviert": ws.rs.GIB}
        with mock.patch.object(ws.rs, "momentaufnahme", side_effect=aufnahme) as messen, \
                mock.patch.object(ws, "_starten", return_value=reservierung) as starten:
            ws.durchgang(k)
        self.assertEqual(starten.call_count, 1)
        self.assertEqual(starten.call_args.args[1]["fall"], "manuell")
        self.assertEqual(starten.call_args.args[1]["bauen"], ["fallbau"])
        self.assertEqual(messen.call_count, 1)
        self.assertEqual([m["code"] for m in ws.status(k.jobs / "normal")["reasons"]],
                         ["msg.run.wait_cores", "msg.run.wait_ram"])
        self.assertEqual(self.sp.lauf_status("pausiert")["message"]["code"], "msg.run.queue_paused")


if __name__ == "__main__":
    unittest.main()
