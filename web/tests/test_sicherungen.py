"""Sicherungen mit personenbezogenen Daten: feste Frist von 30 Tagen (Projektleiter 13.12.2026).

Kopien der Zugangsdatei, Profildatei, des Besuchsverlaufs, der Protokolle und der Umgebungsdatei liegen nur in
festen Sicherungsorten: dem Ordner `sicherungen/` neben der gesicherten Datei. Jede Sicherung ist ein Ordner
`<UTC-Zeit>-<anlass>/` mit den Kopien (gleiche Rechte) und `SHA256SUMS`. Der Löschlauf löscht dort Sicherungen,
die älter als 30 Tage sind; fremde Namen bleiben unberührt und werden gezählt. Die Betriebsskripte legen ihre
Sicherungen dort ab; `scripts/sicherung.py` sichert im Wartungsfenster und sammelt alte verstreute Kopien ein.
Nur künstliche Werte in temporären Ordnern.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from pathlib import Path

from web.tests import test_profile as hilfe
from klimacheck_web import besuche, loeschlauf, sicherungen

REPO = Path(__file__).resolve().parents[2]
JETZT = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class Ort(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)
        self.zugaenge = self.r / "benutzer_profile.json"
        self.zugaenge.write_text('{"zugaenge": {}}')
        self.zugaenge.chmod(0o600)
        self.history = self.r / "benutzer_history.json"
        self.history.write_text('{"besuche": []}')
        self.history.chmod(0o640)

    def test_frist_und_ort(self):
        self.assertEqual(sicherungen.FRIST_TAGE, 30)
        self.assertEqual(sicherungen.ort(self.zugaenge), self.r / "sicherungen")

    def test_sichern_mit_pruefsummen_und_rechten(self):
        ziel = sicherungen.sichern([self.zugaenge, self.history], "wartungsfenster", jetzt=JETZT)
        self.assertEqual(ziel, self.r / "sicherungen/20261213T120000Z-wartungsfenster")
        self.assertEqual(ziel.stat().st_mode & 0o777, 0o700)
        self.assertEqual(ziel.parent.stat().st_mode & 0o777, 0o700)
        for quelle in (self.zugaenge, self.history):
            kopie = ziel / quelle.name
            self.assertEqual(sha(kopie), sha(quelle))
            self.assertEqual(kopie.stat().st_mode & 0o777, quelle.stat().st_mode & 0o777)
        summen = dict(reversed(z.split("  ", 1)) for z in (ziel / "SHA256SUMS").read_text().splitlines())
        self.assertEqual(summen, {q.name: sha(q) for q in (self.zugaenge, self.history)})
        with self.assertRaises(FileExistsError):                          # nie überschreiben
            sicherungen.sichern([self.zugaenge], "wartungsfenster", jetzt=JETZT)

    def test_ungueltiger_anlass_und_doppelte_namen(self):
        for anlass in ("", "Wartung", "a/b", "../x"):
            with self.subTest(anlass=anlass), self.assertRaises(ValueError):
                sicherungen.sichern([self.zugaenge], anlass, jetzt=JETZT)
        zweite = self.r / "unter"
        zweite.mkdir()
        (zweite / self.zugaenge.name).write_text("{}")
        with self.assertRaises(ValueError):
            sicherungen.sichern([self.zugaenge, zweite / self.zugaenge.name], "x", ort=self.r / "sicherungen",
                                jetzt=JETZT)

    def test_aufraeumen_nach_30_tagen_nur_eigene_namen(self):
        ort = self.r / "sicherungen"
        alt = sicherungen.sichern([self.zugaenge], "alt", jetzt=JETZT - timedelta(days=31))
        grenze = sicherungen.sichern([self.zugaenge], "grenze", jetzt=JETZT - timedelta(days=29, hours=23))
        jung = sicherungen.sichern([self.zugaenge], "jung", jetzt=JETZT - timedelta(days=1))
        fremd = ort / "notizen.txt"
        fremd.write_text("bleibt")
        link = ort / "20200101T000000Z-link"
        link.symlink_to(self.r)                                           # Symlink: nie folgen, nie löschen
        r = sicherungen.aufraeumen(ort, jetzt=JETZT.timestamp())
        self.assertEqual(r, {"entfernt": 1, "fremd": 2})
        self.assertFalse(alt.exists())
        self.assertTrue(grenze.exists() and jung.exists() and fremd.exists() and link.is_symlink())
        self.assertTrue(self.zugaenge.exists())
        self.assertEqual(sicherungen.aufraeumen(self.r / "fehlt", jetzt=JETZT.timestamp()), {"entfernt": 0, "fremd": 0})

    def test_orte_aus_den_dateien(self):
        orte = sicherungen.orte([self.zugaenge, self.history, self.r / "gemeinsam/unterrichtsprofile.json", None])
        self.assertEqual(orte, [self.r / "sicherungen", self.r / "gemeinsam/sicherungen"])


class Einsammeln(unittest.TestCase):
    """Alte verstreute Kopien (.vor-*, .modell1-*, sicherung-*) in den Sicherungsort verschieben, mit Zeitstempel."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)
        self.dateien = {
            "umgebung.sh.vor-20261122-183603": datetime(2026, 11, 22, 18, 36, 3, tzinfo=timezone.utc),
            "umgebung-0.2.sh.vor-bereinigung-20261213T122013Z": datetime(2026, 12, 13, 12, 20, 13, tzinfo=timezone.utc),
            "benutzer_profile.json.modell1-20261121-230834": datetime(2026, 11, 21, 23, 8, 34, tzinfo=timezone.utc),
            "zugaenge_plan.json.vor-bereiche": None,                       # ohne Zeit im Namen: Änderungszeit
        }
        for name in self.dateien:
            (self.r / name).write_text(name)
            (self.r / name).chmod(0o600)
        os.utime(self.r / "zugaenge_plan.json.vor-bereiche", (JETZT.timestamp() - 5 * 86400,) * 2)
        d = self.r / "sicherung-testspuren-20261213T092159Z"
        d.mkdir(mode=0o700)
        (d / "PROTOKOLL.txt").write_text("x")
        (self.r / "benutzer_profile.json").write_text("{}")             # die Datei selbst bleibt
        (self.r / "umgebung.sh").write_text("")

    def test_trockenlauf_und_anwenden(self):
        plan = sicherungen.einsammeln(self.r, jetzt=JETZT.timestamp())
        self.assertEqual(sorted(q.name for q, _ in plan), sorted([*self.dateien, "sicherung-testspuren-20261213T092159Z"]))
        self.assertTrue(all(q.exists() for q, _ in plan))                 # Trockenlauf: nichts verschoben
        ziele = {q.name: z for q, z in plan}
        self.assertEqual(ziele["umgebung.sh.vor-20261122-183603"].parent.name, "20261122T183603Z-altbestand")
        self.assertEqual(ziele["sicherung-testspuren-20261213T092159Z"].parent.name, "20261213T092159Z-altbestand")
        self.assertEqual(ziele["zugaenge_plan.json.vor-bereiche"].parent.name,
                         (JETZT - timedelta(days=5)).strftime("%Y%m%dT%H%M%SZ") + "-altbestand")
        inhalte = {q.name: (q.read_text() if q.is_file() else None) for q, _ in plan}
        sicherungen.einsammeln(self.r, anwenden=True, jetzt=JETZT.timestamp())
        for name, ziel in ziele.items():
            self.assertFalse((self.r / name).exists(), name)
            self.assertTrue(ziel.exists(), ziel)
            if inhalte[name] is not None:
                self.assertEqual(ziel.read_text(), inhalte[name])
                self.assertEqual(ziel.stat().st_mode & 0o777, 0o600)
        self.assertTrue((self.r / "benutzer_profile.json").exists() and (self.r / "umgebung.sh").exists())
        self.assertEqual(sicherungen.einsammeln(self.r, jetzt=JETZT.timestamp()), [])   # zweiter Lauf: nichts
        r = sicherungen.aufraeumen(self.r / "sicherungen", jetzt=JETZT.timestamp())
        self.assertEqual(r["entfernt"], 0)                                 # alle jünger als 30 Tage
        r = sicherungen.aufraeumen(self.r / "sicherungen", jetzt=(JETZT + timedelta(days=22)).timestamp())
        self.assertEqual(r["entfernt"], 2)                                 # die vom 21. und 22.11.


class Loeschlauf(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)
        self.history = self.r / "benutzer_history.json"
        self.history.write_text(json.dumps({"version": 1, "besuche": []}))
        self.addCleanup(loeschlauf.STATUS.clear)

    def lauf(self, orte):
        eintraege, stderr = [], io.StringIO()
        with redirect_stderr(stderr):
            loeschlauf.ausfuehren(protokoll=self.r / "web.jsonl", besuche_speicher=besuche.Besuche(),
                                  besuche_datei=self.history, zugriffsprotokoll=None, sicherungsorte=orte,
                                  schreiben=lambda aktion, **d: eintraege.append((aktion, d)), jetzt=JETZT.timestamp())
        return eintraege, stderr.getvalue()

    def test_loescht_alte_sicherungen_und_zaehlt(self):
        sicherungen.sichern([self.history], "alt", jetzt=JETZT - timedelta(days=40))
        sicherungen.sichern([self.history], "jung", jetzt=JETZT - timedelta(days=2))
        eintraege, fehler = self.lauf([self.r / "sicherungen", self.r / "anderswo/sicherungen"])
        self.assertEqual(fehler, "")
        [(aktion, d)] = eintraege
        self.assertEqual((aktion, d["sicherungen"], d["fehler"]), ("loeschlauf", 1, 0))
        self.assertEqual([p.name for p in (self.r / "sicherungen").iterdir()], ["20261211T120000Z-jung"])

    def test_fehler_im_sicherungsort_nicht_still(self):
        ort = self.r / "sicherungen"
        ort.write_text("keine Ordner")                                    # Ort ist eine Datei
        eintraege, fehler = self.lauf([ort])
        self.assertIn("sicherungen", fehler)
        self.assertEqual([f["teil"] for f in loeschlauf.STATUS["fehler"]], [str(ort)])
        self.assertEqual(eintraege[0][1]["fehler"], 1)


class Skripte(unittest.TestCase):
    """Betriebsskripte legen ihre Sicherungen im Sicherungsort ab, nicht mehr als .vor-* daneben."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)

    def aufruf(self, *args, eingabe=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        return subprocess.run([sys.executable, "-B", *map(str, args)], capture_output=True, text=True, env=env,
                              timeout=60, input=eingabe)

    def nur_im_sicherungsort(self, datei: Path, anlass: str, vorher: str):
        neben = [p.name for p in datei.parent.iterdir() if p.name.startswith(datei.name + ".")]
        self.assertEqual(neben, [])
        [ordner] = list((datei.parent / "sicherungen").iterdir())
        self.assertRegex(ordner.name, r"^\d{8}T\d{6}Z-" + anlass + "$")
        self.assertEqual(sha(ordner / datei.name), vorher)
        self.assertIn(f"{vorher}  {datei.name}", (ordner / "SHA256SUMS").read_text())

    def test_umgebung_bereinigen(self):
        datei = self.r / "umgebung.sh"
        datei.write_text("export KC_DATEN=/x\nexport KC_PUBLIC_MODE=1\n")
        datei.chmod(0o600)
        vorher = sha(datei)
        p = self.aufruf(REPO / "scripts/umgebung_bereinigen.py", datei, "--anwenden")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.nur_im_sicherungsort(datei, "bereinigung", vorher)

    def test_profildatei_umstellen(self):
        from klimacheck_web import profile
        datei = self.r / "gemeinsam/unterrichtsprofile.json"
        datei.parent.mkdir()
        d = json.loads(profile.VORLAGE.read_text())
        d["aktiv"] = next(iter(d["profile"]))
        datei.write_text(json.dumps(d))
        vorher = sha(datei)
        p = self.aufruf("-I", REPO / "scripts/profildatei_umstellen.py", datei, "--anwenden")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.nur_im_sicherungsort(datei, "umstellung", vorher)

    def test_geheimnisse(self):
        datei = self.r / "umgebung.sh"
        datei.write_text("export KC_DATEN=/x\n")
        datei.chmod(0o600)
        vorher = sha(datei)
        p = self.aufruf(REPO / "scripts/geheimnisse.py", "sitzungsschluessel", "--schreiben", "--umgebung", datei)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.nur_im_sicherungsort(datei, "geheimnisse", vorher)

    def test_kommandozeile_sichern_bestand_einsammeln(self):
        a, b = self.r / "benutzer_profile.json", self.r / "benutzer_history.json"
        a.write_text("{}")
        b.write_text("[]")
        (self.r / "umgebung.sh.vor-20261122-183603").write_text("alt")
        p = self.aufruf(REPO / "scripts/sicherung.py", "sichern", "--anlass", "wartungsfenster", a, b)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        [ordner] = list((self.r / "sicherungen").iterdir())
        self.assertIn(str(ordner), p.stdout)
        self.assertIn(sha(a), p.stdout)
        p = self.aufruf(REPO / "scripts/sicherung.py", "einsammeln", self.r)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("umgebung.sh.vor-20261122-183603", p.stdout)
        self.assertIn("--anwenden", p.stdout)
        self.assertTrue((self.r / "umgebung.sh.vor-20261122-183603").exists())
        p = self.aufruf(REPO / "scripts/sicherung.py", "einsammeln", self.r, "--anwenden")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertFalse((self.r / "umgebung.sh.vor-20261122-183603").exists())
        p = self.aufruf(REPO / "scripts/sicherung.py", "bestand", self.r / "sicherungen")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("20261122T183603Z-altbestand", p.stdout)
        self.assertIn("wartungsfenster", p.stdout)
        self.assertNotIn("alt\n", p.stdout)                               # keine Inhalte


class Datenschutzhinweise(unittest.TestCase):
    def test_zeile_sicherungen_mit_frist_und_neues_sprachcookie(self):
        for datei, zeile, frist, cookie in (("de", "| Sicherungen |", "| 30 Tage ab dem Anlegen |", "Ein\nfrüheres Cookie `kc_sprache`"),
                                            ("en", "| Backups |", "| 30 days from creation |", "An\nearlier cookie `kc_sprache`")):
            text = (REPO / f"docs/web/{datei}/datenschutz.md").read_text(encoding="utf-8")
            [z] = [z for z in text.splitlines() if z.startswith(zeile)]
            self.assertTrue(z.endswith(frist), z)
            self.assertIn("| `kc_sprache2` |", text)
            self.assertNotIn("| `kc_sprache` |", text)
            self.assertIn(cookie, text)


class Server(unittest.TestCase):
    setUpClass = classmethod(hilfe.ProfilAPI.setUpClass.__func__)
    tearDownClass = classmethod(hilfe.ProfilAPI.tearDownClass.__func__)
    setUp = hilfe.ProfilAPI.setUp
    tearDown = hilfe.ProfilAPI.tearDown

    def test_server_nennt_die_sicherungsorte_der_eigenen_dateien(self):
        orte = self.server.sicherungsorte()
        self.assertIn(self.r / "sicherungen", orte)                           # Zugangsdatei und Profildatei
        self.assertIn(self.sp.k.protokoll.parent / "sicherungen", orte)
        self.assertIn('export KC_UMGEBUNG="$U"', (REPO / "web/starten.sh").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
