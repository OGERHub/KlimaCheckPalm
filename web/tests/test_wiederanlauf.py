"""Wiederanlauf ausschließlich in temporären Job- und Warteschlangenordnern.

Komponentenprüfung, kein PALM- oder Stromausfallnachweis: Bootkennungen,
Dateischreibvorgänge und Warteschlange sind echt; der Ressourcenstand und
das Starten einer Rechnung werden für die Zustandsprüfungen ersetzt.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(REPO / "web"))

from klimacheck_core import ressourcen as rs
from klimacheck_web import palmteile as pt
from klimacheck_web import warteschlange as ws
from klimacheck_web import wiederanlauf as wa


class Wiederanlauf(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.k = SimpleNamespace(batches=self.r / "batches", jobs=self.r / "jobs")
        self.fall = "klein"
        self.job = self.k.jobs / self.fall
        for art in ("RESTART", "OUTPUT", "MONITORING"):
            (self.job / art).mkdir(parents=True)
        self.cp = self.job / "RESTART/klein_d3d.000"
        self.cp.write_bytes(b"vollstaendig")
        (self.job / "OUTPUT/klein_xy.000.nc").write_bytes(b"vollstaendige Ausgabe")
        (self.job / "MONITORING/klein_rc.000").write_text("Sicherung bei 60 s\n")
        self.stand = dict(datei=self.cp.name, modellzeit_s=60.0, endzeit_s=120.0, teil=0)
        wa.speichern(self.job, self.fall, self.stand)
        self.proc = self.r / "proc"
        boot = self.proc / "sys/kernel/random/boot_id"
        boot.parent.mkdir(parents=True)
        boot.write_text("boot-nachher\n")

    def einreihen(self, **felder):
        ws.einreihen(self.k, self.fall)
        ws.status_setzen(self.job, zustand="running", teile=True, systemstart="boot-vorher",
                         sicherung=self.stand, **felder)

    def durchgang(self, startbar=True):
        grenzen = SimpleNamespace(ram_lauf=1, ram_reserve=0)
        with mock.patch.object(ws, "_bedarf", return_value=(1, grenzen)), \
             mock.patch.object(rs, "momentaufnahme"), \
             mock.patch.object(rs, "zulassung", return_value={"startbar": startbar, "reasons": [], "ram_reserve": 0}), \
             mock.patch.object(ws, "_starten", return_value={"id": self.fall}) as starten:
            ws.durchgang(self.k, self.proc)
        return starten

    def test_linux_bootkennung_aus_getrennter_proc_wurzel(self):
        self.assertEqual(wa.systemstart(self.proc), "boot-nachher")
        self.assertIsNone(wa.systemstart(self.r / "fehlt"))

    def test_vollstaendige_sicherung_ueberlebt_neue_leserinstanz(self):
        self.assertEqual(wa.lesen(self.job, self.fall)["modellzeit_s"], 60.0)
        self.cp.write_bytes(b"abgeschnitten")
        self.assertIsNone(wa.lesen(self.job, self.fall))

    def test_unvollstaendiger_folgezyklus_wird_erhalten_und_nicht_verwendet(self):
        (self.job / "OUTPUT/notizen.txt").write_text("bleibt am Platz")
        for art, name in (("RESTART", "klein_d3d.001"), ("OUTPUT", "klein_xy.001.nc"),
                          ("MONITORING", "klein_rc.001")):
            (self.job / art / name).write_bytes(b"unvollstaendig")
        self.assertEqual(wa.vorbereiten(self.job, self.fall)["datei"], self.cp.name)
        self.assertEqual(self.cp.read_bytes(), b"vollstaendig")
        self.assertTrue((self.job / "OUTPUT/klein_xy.000.nc").exists())
        gerettet = list((self.job / ".unterbrochen").glob("*/*/*"))
        self.assertEqual(len(gerettet), 3)
        self.assertTrue(all(p.read_bytes() == b"unvollstaendig" for p in gerettet))
        self.assertEqual(len(list((self.job / "RESTART").iterdir())), 1)
        self.assertEqual((self.job / "OUTPUT/notizen.txt").read_text(), "bleibt am Platz")
        wa.vorbereiten(self.job, self.fall)
        self.assertEqual(len(list((self.job / ".unterbrochen").glob("*/*/*"))), 3)

    def test_defekter_beleg_veraendert_keine_dateien(self):
        (self.job / wa.DATEI).write_text("{abgebrochen")
        with self.assertRaises(ValueError):
            wa.vorbereiten(self.job, self.fall)
        self.assertEqual(self.cp.read_bytes(), b"vollstaendig")

    def test_sicherung_erst_quittieren_dann_alte_entfernen(self):
        alter_beleg = (self.job / wa.DATEI).read_bytes()
        neu = self.job / "RESTART/klein_d3d.001"
        neu.write_bytes(b"neue Sicherung")
        with mock.patch.object(wa.os, "fsync", side_effect=OSError("Datentraeger nicht bereit")):
            with self.assertRaises(OSError):
                wa.speichern(self.job, self.fall, dict(self.stand, datei=neu.name, teil=1))
        self.assertEqual((self.job / wa.DATEI).read_bytes(), alter_beleg)
        self.assertTrue(self.cp.exists())

    def test_leere_folgesicherung_ersetzt_keinen_gueltigen_beleg(self):
        neu = self.job / "RESTART/klein_d3d.001"
        neu.touch()
        with self.assertRaises(ValueError):
            wa.speichern(self.job, self.fall, dict(self.stand, datei=neu.name, teil=1))
        self.assertEqual(wa.lesen(self.job, self.fall)["datei"], self.cp.name)

    def test_fortsetzung_plant_ab_sicherung_statt_letztem_run_control(self):
        (self.job / "INPUT").mkdir()
        (self.job / "INPUT/klein_p3d").write_text(
            "initializing_actions = 'read_from_file',\nend_time = 300.0,\ndt_data_output_av = 60.0,\n")
        with mock.patch.object(pt, "modellzeit_s", return_value=240.0), \
             mock.patch.object(pt.subprocess, "Popen", side_effect=RuntimeError("Teststopp nach Planung")):
            with self.assertRaisesRegex(RuntimeError, "Teststopp nach Planung"):
                pt.rechnen(self.fall, self.job, self.r, "kein_palmrun", "", fortsetzen=True)
        t = (self.job / "INPUT/klein_p3dr").read_text()
        self.assertIn("end_time = 120.0,", t)
        self.assertNotIn("end_time = 300.0,", t)

    def test_ausgabe_synchronisieren_vor_palm_endmerker(self):
        (self.job / "OUTPUT/klein_xy.001.nc").write_bytes(b"letzte Ausgabe")
        with mock.patch.object(wa.os, "fsync", side_effect=OSError("Datentraeger nicht bereit")):
            with self.assertRaises(OSError):
                pt.aufraeumen_ende(self.job, self.fall)
        self.assertIsNone(wa.palm_fertig(self.job, self.fall))
        self.assertEqual(self.cp.read_bytes(), b"vollstaendig")

    def test_neustart_reiht_einmal_mit_fortsetzung_ein(self):
        self.einreihen()
        vorher = ws.eintrag(self.k, self.fall)["_datei"]
        starten = self.durchgang()
        self.assertEqual(starten.call_count, 1)
        self.assertTrue(starten.call_args.args[1]["fortsetzen"])
        self.assertEqual(ws.eintrag(self.k, self.fall)["_datei"], vorher)
        self.assertEqual(ws.status(self.job)["zustand"], "queued")
        self.assertEqual(ws.status(self.job)["sicherung"]["modellzeit_s"], 60.0)
        protokoll = [json.loads(z) for z in (ws.ordner(self.k) / "protokoll.jsonl").read_text().splitlines()]
        self.assertEqual(sum(e["code"] == "log.queue.boot_resume" for e in protokoll), 1)

    def test_ressourcenmangel_laesst_lauf_warten(self):
        self.einreihen()
        self.assertFalse(self.durchgang(startbar=False).called)
        self.assertTrue(ws.eintrag(self.k, self.fall)["fortsetzen"])
        self.assertEqual(ws.status(self.job)["zustand"], "queued")

    def test_webneustart_im_selben_boot_startet_toten_lauf_nicht_neu(self):
        self.einreihen()
        ws.status_setzen(self.job, systemstart="boot-nachher")
        self.assertFalse(self.durchgang().called)
        self.assertEqual(ws.status(self.job)["zustand"], "failed")

    def test_lebender_prozess_bei_webneustart_bleibt_unveraendert(self):
        self.einreihen(pid=os.getpid(), pid_start=rs.prozesskennung(os.getpid()), kerne=1, ram=1, reserve=0)
        ws.status_setzen(self.job, systemstart=wa.systemstart())
        self.assertFalse(self.durchgang().called)
        self.assertEqual(ws.status(self.job)["zustand"], "running")

    def test_absichtlicher_stopp_oder_unvollstaendige_sicherung_kein_neustart(self):
        for feld in ("angehalten", "sichern_angefordert", "pausiert", "keine_sicherung", "saved", "done", "cancelled"):
            with self.subTest(feld=feld):
                for e in ws.eintraege(self.k):
                    e["_datei"].unlink()
                ws.status_setzen(self.job, zustand="failed", pid=None, pid_start=None,
                                 angehalten=None, sichern_angefordert=None)
                self.einreihen()
                if feld in ("angehalten", "sichern_angefordert"):
                    ws.status_setzen(self.job, **{feld: "bewusst angehalten"})
                elif feld == "pausiert":
                    e = ws.eintrag(self.k, self.fall)
                    ws._atomar(e["_datei"], {"fall": self.fall, "pausiert": True})
                elif feld == "keine_sicherung":
                    (self.job / wa.DATEI).unlink()
                else:
                    ws.status_setzen(self.job, zustand=feld)
                self.assertFalse(self.durchgang().called)
                if not (self.job / wa.DATEI).exists():
                    wa.speichern(self.job, self.fall, self.stand)

    def test_pid_wiederverwendung_nach_boot_gilt_nicht_als_lebend(self):
        st = dict(pid=os.getpid(), pid_start=rs.prozesskennung(os.getpid()), systemstart="anderer-boot")
        self.assertFalse(ws.lebt(st))

    def test_palm_fertig_vor_nachbearbeitung_wieder_aufnehmen(self):
        self.einreihen()
        pt.aufraeumen_ende(self.job, self.fall)
        self.assertFalse(self.cp.exists())
        self.assertTrue(wa.palm_fertig(self.job, self.fall))
        self.assertTrue(self.durchgang().called)
        self.assertTrue(ws.eintrag(self.k, self.fall)["fortsetzen"])
        with mock.patch.object(pt.subprocess, "Popen") as prozess:
            self.assertEqual(pt.rechnen(self.fall, self.job, self.r, "kein_palmrun", "", fortsetzen=True), 0)
        self.assertFalse(prozess.called)


if __name__ == "__main__":
    unittest.main()
