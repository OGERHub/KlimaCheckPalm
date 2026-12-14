"""Automatischer Löschlauf (Projektleiter 13.12.2026), mit künstlich gealterten Einträgen.

Fristen: Einträge mit Login im Aktionsprotokoll (Anmeldungen, Kenntnisnahmen) 90 Tage nach der letzten Anmeldung des
Zugangs; fachliche Aktionen bleiben (ohne Login, höchstens mit der nichtsprechenden Zugangskennung). Besuchsverlauf
90 Tage ab letztem Kontakt, auch ohne Aufruf der Anwendung. Zugriffsprotokoll 14 Tage. Je Lauf ein Eintrag
`loeschlauf` nur mit Anzahlen; Fehler im Journal (stderr) und in der Admin-Übersicht, nicht still.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import threading
import time
import unittest

from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import besuche, loeschlauf, zugriffsprotokoll

REPO = Path(__file__).resolve().parents[2]

TAG = 86400
JETZT = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def zeit(tage_her: float) -> str:
    return (JETZT - timedelta(days=tage_her)).isoformat(timespec="seconds")


def zeilen(datei: Path) -> list[dict]:
    return [json.loads(z) for z in datei.read_text(encoding="utf-8").splitlines() if z.strip()]


class Aktionsprotokoll(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.datei = Path(t.name) / "web.jsonl"

    def schreiben(self, eintraege, roh=()):
        text = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in eintraege) + "".join(roh)
        self.datei.write_text(text, encoding="utf-8")
        os.chmod(self.datei, 0o640)

    def test_login_eintraege_folgen_der_letzten_anmeldung_des_zugangs(self):
        self.schreiben([
            # Zugang A: zuletzt vor 100 Tagen angemeldet -> alle seine Login-Einträge fallen
            {"zeit": zeit(200), "aktion": "hinweise_bestaetigt", "zugang_id": "id-a", "login": "anna", "fassung": "x"},
            {"zeit": zeit(200), "aktion": "angemeldet", "zugang_id": "id-a", "login": "anna"},
            {"zeit": zeit(100), "aktion": "angemeldet", "zugang_id": "id-a", "login": "anna"},
            # Zugang B: alte Einträge, aber vor 10 Tagen wieder angemeldet -> alles bleibt
            {"zeit": zeit(300), "aktion": "angemeldet", "zugang_id": "id-b", "login": "berta"},
            {"zeit": zeit(300), "aktion": "hinweise_bestaetigt", "zugang_id": "id-b", "login": "berta", "fassung": "x"},
            {"zeit": zeit(10), "aktion": "angemeldet", "zugang_id": "id-b", "login": "berta"},
            # Altformat ohne Kennung (bis 13.12.2026): Login unter "zugang"; Kenntnisnahme nur mit zugang_id
            {"zeit": zeit(120), "aktion": "angemeldet", "zugang": "carla"},
            {"zeit": zeit(120), "aktion": "hinweise_bestaetigt", "zugang_id": "id-c", "fassung": "x"},
            {"zeit": zeit(5), "aktion": "angemeldet", "zugang": "dora"},
            # Admin-Änderung mit Login (Altformat) -> Login-Eintrag; neue Form nur mit Kennung -> fachlich
            {"zeit": zeit(400), "aktion": "zugaenge_geaendert", "art": "zugang_aendern", "login": "emil", "palm_bearbeiten": True},
            {"zeit": zeit(400), "aktion": "zugaenge_geaendert", "art": "zugang_aendern", "zugang_id": "id-e", "palm_bearbeiten": True},
            # abgelehnte Admin-Anfrage mit Login in den Meldungsangaben -> Login-Eintrag
            {"zeit": zeit(200), "aktion": "abgelehnt", "code": "msg.access.admin_access_not_found", "params": {"login": "fritz"}},
            {"zeit": zeit(200), "aktion": "abgelehnt", "code": "msg.access.admin_access_not_found", "params": {"login": "berta"}},
            # fachliche Aktionen bleiben, gleich wie alt
            {"zeit": zeit(900), "aktion": "szenario_angelegt", "standort": "hof", "szenario": "a"},
            {"zeit": zeit(900), "aktion": "admin_angemeldet"},
            {"zeit": zeit(900), "aktion": "anmeldeversuche", "von": zeit(900), "bis": zeit(900), "zugang_fehlversuche": 3},
        ], roh=["keine json-zeile\n"])
        n = loeschlauf.aktionsprotokoll_bereinigen(self.datei, jetzt=JETZT.timestamp())
        rest = self.datei.read_text(encoding="utf-8")
        self.assertNotIn("anna", rest)
        self.assertNotIn("carla", rest)
        self.assertNotIn("id-c", rest)
        self.assertNotIn("emil", rest)
        self.assertNotIn("fritz", rest)
        self.assertEqual(rest.count("berta"), 4)
        self.assertIn("dora", rest)
        self.assertIn("id-e", rest)
        self.assertIn("szenario_angelegt", rest)
        self.assertIn("admin_angemeldet", rest)
        self.assertIn("keine json-zeile", rest)              # Unlesbares bleibt (nichts still verlieren)
        self.assertEqual(n, {"entfernt": 7, "unlesbar": 1})
        self.assertEqual(os.stat(self.datei).st_mode & 0o777, 0o640)

    def test_zaehlen_aendert_nichts_und_stimmt_mit_dem_lauf_ueberein(self):
        """Vorab zählen fürs Wartungsfenster: gleiche Anzahl wie der echte Lauf, Datei unverändert, nur Zahlen."""
        self.datei.write_text("".join(json.dumps(e) + "\n" for e in (
            {"zeit": zeit(200), "aktion": "angemeldet", "zugang": "anna"},
            {"zeit": zeit(150), "aktion": "hinweise_bestaetigt", "login": "anna"},
            {"zeit": zeit(10), "aktion": "angemeldet", "zugang_id": "k2", "login": "bert"},
            {"zeit": zeit(300), "aktion": "massnahme", "standort": "p"})) + "kaputt\n")
        vorher = self.datei.read_bytes()
        gezaehlt = loeschlauf.aktionsprotokoll_bereinigen(self.datei, JETZT.timestamp(), zaehlen=True)
        self.assertEqual(self.datei.read_bytes(), vorher)
        self.assertEqual(gezaehlt, {"entfernt": 2, "unlesbar": 1})
        p = subprocess.run([sys.executable, "-B", "-m", "klimacheck_web.loeschlauf", "zaehlen", str(self.datei)],
                           capture_output=True, text=True, timeout=30, cwd=REPO / "web",
                           env={**{k: v for k, v in os.environ.items() if not k.startswith("KC_")},
                                "PYTHONPATH": str(REPO / "web")})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("anna", p.stdout + p.stderr)
        self.assertRegex(p.stdout, r"Einträge mit Login, die der erste Löschlauf löscht: \d+")
        self.assertEqual(self.datei.read_bytes(), vorher)
        self.assertEqual(loeschlauf.aktionsprotokoll_bereinigen(self.datei, JETZT.timestamp()), gezaehlt)

    def test_fehlende_datei_ist_kein_fehler(self):
        self.assertEqual(loeschlauf.aktionsprotokoll_bereinigen(self.datei, jetzt=JETZT.timestamp()),
                         {"entfernt": 0, "unlesbar": 0})
        self.assertFalse(self.datei.exists())

    def test_gleichzeitiges_schreiben_geht_nicht_verloren(self):
        from klimacheck_web.speicher import Speicher
        self.schreiben([{"zeit": zeit(200), "aktion": "angemeldet", "zugang_id": "id-a", "login": "anna"}] * 2000)
        k = type("K", (), {"protokoll": self.datei})()
        sp = Speicher.__new__(Speicher)
        sp.k = k
        sp._sperre_log = threading.Lock()
        stopp = threading.Event()

        def schreiber():
            i = 0
            while not stopp.is_set() or i < 50:
                sp.protokolliere("szenario_angelegt", nr=i)
                i += 1
            schreiber.anzahl = i
        t = threading.Thread(target=schreiber)
        t.start()
        for _ in range(5):
            loeschlauf.aktionsprotokoll_bereinigen(self.datei, jetzt=JETZT.timestamp())
        stopp.set()
        t.join()
        nummern = [e["nr"] for e in zeilen(self.datei) if e["aktion"] == "szenario_angelegt"]
        self.assertEqual(nummern, list(range(schreiber.anzahl)))


class Besuchsverlauf(unittest.TestCase):
    def test_bereinigt_ohne_aufruf_und_zaehlt(self):
        with tempfile.TemporaryDirectory() as t:
            datei = Path(t) / "benutzer_history.json"
            alt = (datetime.now(timezone.utc) - timedelta(days=91)).isoformat()
            neu = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
            datei.write_text(json.dumps({"version": 1, "besuche": [
                {"id": "a" * 32, "kennung": "anna", "projekte": [], "beginn": alt, "zuletzt_gesehen": alt},
                {"id": "b" * 32, "kennung": "berta", "projekte": [], "beginn": neu, "zuletzt_gesehen": neu}]}))
            b = besuche.Besuche()
            self.assertEqual(b.bereinigen(datei), 1)
            self.assertNotIn("anna", datei.read_text())
            self.assertEqual(b.bereinigen(datei), 0)

    def test_defekte_datei_meldet_fehler(self):
        with tempfile.TemporaryDirectory() as t:
            datei = Path(t) / "benutzer_history.json"
            datei.write_text("{kaputt")
            with self.assertRaises(Exception):
                besuche.Besuche().bereinigen(datei)
            self.assertEqual(datei.read_text(), "{kaputt")


class Zugriffsprotokoll(unittest.TestCase):
    def test_rotierte_dateien_ueber_14_tage(self):
        with tempfile.TemporaryDirectory() as t:
            ordner = Path(t)
            datei = ordner / "zugriffe.log"
            datei.write_text("aktuell\n")
            for tage in (3, 13, 15, 40):
                p = ordner / f"zugriffe.log.2026-11-{tage:02d}"
                p.write_text("x\n")
                alt = time.time() - tage * TAG
                os.utime(p, (alt, alt))
            self.assertEqual(zugriffsprotokoll.aufraeumen(datei), 2)
            self.assertEqual(sorted(p.name for p in ordner.iterdir()),
                             ["zugriffe.log", "zugriffe.log.2026-11-03", "zugriffe.log.2026-11-13"])


class Lauf(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)
        self.protokoll = self.r / "web.jsonl"
        self.history = self.r / "benutzer_history.json"
        self.zugriffe = self.r / "zugriffe.log"
        self.protokoll.write_text(json.dumps({"zeit": zeit(400), "aktion": "angemeldet", "zugang_id": "i", "login": "anna"}) + "\n")
        alt = (datetime.now(timezone.utc) - timedelta(days=100)).isoformat()
        self.history.write_text(json.dumps({"version": 1, "besuche": [
            {"id": "a" * 32, "kennung": "anna", "projekte": [], "beginn": alt, "zuletzt_gesehen": alt}]}))
        self.zugriffe.write_text("")
        p = self.r / "zugriffe.log.2026-10-01"
        p.write_text("203.0.113.9 GET /\n")
        os.utime(p, (time.time() - 30 * TAG,) * 2)
        self.addCleanup(loeschlauf.STATUS.clear)

    def ausfuehren(self, **extra):
        eintraege = []
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            ergebnis = loeschlauf.ausfuehren(
                protokoll=self.protokoll, besuche_speicher=besuche.Besuche(), besuche_datei=self.history,
                zugriffsprotokoll=self.zugriffe, schreiben=lambda aktion, **d: eintraege.append((aktion, d)), **extra)
        return ergebnis, eintraege, stderr.getvalue()

    def test_ein_lauf_raeumt_alles_und_schreibt_nur_anzahlen(self):
        ergebnis, eintraege, fehler = self.ausfuehren(jetzt=JETZT.timestamp())
        self.assertEqual(fehler, "")
        self.assertEqual(eintraege, [("loeschlauf", {"aktionsprotokoll": 1, "aktionsprotokoll_unlesbar": 0,
                                                     "besuche": 1, "zugriffsprotokolle": 1, "sicherungen": 0,
                                                     "fehler": 0})])
        self.assertEqual(ergebnis["fehler"], [])
        self.assertNotIn("anna", self.protokoll.read_text() + self.history.read_text())
        self.assertFalse((self.r / "zugriffe.log.2026-10-01").exists())
        self.assertEqual(loeschlauf.STATUS["fehler"], [])
        self.assertIn("zuletzt", loeschlauf.STATUS)

    def test_fehler_im_journal_und_status_nicht_still(self):
        self.history.write_text("{kaputt")
        ergebnis, eintraege, fehler = self.ausfuehren(jetzt=JETZT.timestamp())
        self.assertIn("benutzer_history.json", fehler)          # Journal: stderr
        self.assertEqual([f["teil"] for f in loeschlauf.STATUS["fehler"]], ["benutzer_history.json"])
        self.assertEqual(eintraege[0][1]["fehler"], 1)
        self.assertEqual(eintraege[0][1]["aktionsprotokoll"], 1)   # die übrigen Teile laufen trotzdem
        self.assertNotIn("anna", json.dumps(eintraege))

    def test_zeitplan_beim_start_und_taeglich(self):
        laeufe = []
        z = loeschlauf.Zeitplan(lambda: laeufe.append(1), abstand_s=0.05)
        z.starten()
        time.sleep(0.2)
        z.anhalten()
        self.assertGreaterEqual(len(laeufe), 2)
        self.assertEqual(loeschlauf.ABSTAND_S, 24 * 3600)


class Server(unittest.TestCase):
    """Server-Anbindung: Admin-Übersicht zeigt Fehler; Anmeldungen und Kenntnisnahmen tragen Kennung und Login."""
    setUpClass = classmethod(hilfe.ProfilAPI.setUpClass.__func__)
    tearDownClass = classmethod(hilfe.ProfilAPI.tearDownClass.__func__)
    setUp = hilfe.ProfilAPI.setUp
    tearDown = hilfe.ProfilAPI.tearDown
    api = hilfe.ProfilAPI.api
    zugang_cookie = hilfe.ProfilAPI.zugang_cookie
    TESTZUGANG = hilfe.ProfilAPI.TESTZUGANG
    testvorlage = hilfe.ProfilAPI.testvorlage

    def test_admin_uebersicht_zeigt_fehler_des_loeschlaufs(self):
        self.addCleanup(loeschlauf.STATUS.clear)
        status, _, d = self.api("GET", "/api/admin/praesenz", admin=True)
        self.assertEqual(status, 200)
        self.assertIsNone(d["message"])
        loeschlauf.STATUS.update({"zuletzt": "2026-12-13T12:00:00+00:00",
                                  "fehler": [{"teil": "web.jsonl", "meldung": "Permission denied"}]})
        for sprache, wort in (("de", "Löschlauf"), ("en", "clean-up")):
            status, _, d = self.api("GET", "/api/admin/praesenz", admin=True, headers={"cookie": f"kc_sprache2={sprache}"})
            self.assertEqual(status, 200)
            self.assertEqual(d["message"]["code"], "msg.cleanup.failed")
            self.assertIn("web.jsonl", d["message"]["text"])
            self.assertIn(wort, d["message"]["text"])
            self.assertTrue(d["fehler"])
            self.assertEqual(d["loeschlauf"]["fehler"][0]["teil"], "web.jsonl")

    def test_anmeldung_und_kenntnisnahme_mit_kennung_und_login(self):
        self.zugang_cookie()
        eintraege = zeilen(self.sp.k.protokoll)
        kennung = json.loads((self.r / "benutzer_profile.json").read_text())["zugaenge"][self.TESTZUGANG]["id"]
        for aktion in ("angemeldet", "hinweise_bestaetigt"):
            [e] = [e for e in eintraege if e["aktion"] == aktion]
            self.assertEqual((e["zugang_id"], e["login"]), (kennung, self.TESTZUGANG), aktion)
            self.assertNotIn("zugang", e)

    def test_loeschlauf_nur_im_betrieb(self):
        self.assertFalse(loeschlauf.im_betrieb())
        with patch.dict(os.environ, {"KC_LOESCHLAUF": "1"}):
            self.assertTrue(loeschlauf.im_betrieb())
        self.assertIn('export KC_LOESCHLAUF=1', (REPO / "web/starten.sh").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
