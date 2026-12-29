"""Rechteprüfung über echtes HTTP (Teil 4a-C Punkt 9, creu 25.12.2026; Schritt 4 in test_5, Teil 4b-1 Punkt 10).

Ein Testserver läuft als eigener Prozess (rechte_http_server.py) auf einem freien Port mit erfundenen Daten und
Zugängen: SuS, Lehrkraft, Lehrkraft mit Forschung, Lehrkraft mit Forschung und PALM, Forschung, Gast und Admin. Je
Zugang gehen erlaubte und verbotene Anfragen an alle Wege mit Rechenart (Formular neu und Kopie, Bauen, Einreihen,
Weiterrechnen, /api/fall, /api/berechnen, Batch und Batchstart), dazu Upload, gemeinsames Wetterprofil, fremde Läufe
und eine zurückgenommene Forschungsfreigabe. „verboten“ heißt 401 oder 403; alles andere hat die Rechteprüfung
passiert (auch 4xx der Eingabeprüfung). Prozess und Ordner werden danach entfernt. Mit KC_RECHTE_TABELLE=<Datei>
schreibt der Test die Tabelle Rolle × Anfrage als Markdown.
"""
import http.client
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from web.tests import test_zugaenge_web  # noqa: F401  (Suchpfad wie die übrigen Webtests)
from klimacheck_web import profile  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402
from web.tests.test_profile import STARTGEHEIMNISSE  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PASSWORT = "Startpasswort!9"
# Login → (Rolle, Forschung freigeben, PALM, Gast)
ZUGAENGE = {"sus": ("sus", False, False, False), "lehrkraft": ("lehrkraft", False, False, False),
            "lehrkraft_f": ("lehrkraft", True, False, False), "lehrkraft_fp": ("lehrkraft", True, True, False),
            "forschung": ("forschung", False, False, False), "gast": ("lehrkraft", False, False, True)}
NAMEN = {"sus": "SuS", "lehrkraft": "Lehrkraft", "lehrkraft_f": "Lehrkraft mit Forschung",
         "lehrkraft_fp": "Lehrkraft mit Forschung und PALM", "forschung": "Forschung", "gast": "Gast", "admin": "Admin"}
# Schritt 4 (Teil 4b-1 Punkt 10, creu 26.12.2026): Projekt klasse (Leitung k_leitung; Mitglieder Gruppe A und B in
# Einfach, eine Lehrkraft), Projekt vorlage (Leitung k_leitung, geteilt mit k_geteilt und dem Gast k_gast), k_aussen
# ohne Bezug. Login → (Rolle, Gast)
ZUGAENGE_4B = {"k_leitung": ("lehrkraft", False), "k_gruppe_a": ("sus", False), "k_gruppe_b": ("sus", False),
               "k_lehrkraft": ("lehrkraft", False), "k_geteilt": ("sus", False), "k_gast": ("sus", True),
               "k_aussen": ("sus", False), "k_gast_m": ("sus", True)}
NAMEN_4B = {"k_gruppe_a": "Gruppe A (Einfach)", "k_gruppe_b": "Gruppe B (Einfach)", "k_lehrkraft": "Lehrkraft als Mitglied",
            "k_leitung": "Projektleitung", "k_geteilt": "Geteilter Zugang", "k_gast": "Gast (geteilt)",
            "k_gast_m": "Gast als Mitglied", "k_aussen": "Außenstehend"}


class Antwort:
    def __init__(self, code, kopf, text):
        self.code, self.kopf, self.text = code, kopf, text

    def json(self):
        try:
            return json.loads(self.text)
        except ValueError:
            return {}

    @property
    def erlaubt(self):
        return self.code not in (401, 403)

    @property
    def meldung(self):
        d = self.json()
        m = d.get("message") if isinstance(d, dict) else None
        return m.get("code") if isinstance(m, dict) else ""


class RechteHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import uvicorn  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("uvicorn fehlt; Repo-venv verwenden")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.r = Path(cls.tmp.name)
        (cls.r / "profile.json").write_bytes(profile.VORLAGE.read_bytes())
        vorlagen = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]
        d = za.leer()
        for i, (login, (rolle, forschung, palm, gast)) in enumerate(ZUGAENGE.items()):
            z = za.zugang_neu(login, PASSWORT, rolle, gast=gast)
            z["id"] = f"{i + 1:032x}"
            d["zugaenge"][login] = z
            if forschung:
                za.forschung_setzen(z, vorlagen[rolle], True)
            if palm:
                za.rechte_abweichen(z, vorlagen[rolle], {"palm_bearbeiten": True})
        ids = [z["id"] for z in d["zugaenge"].values()]
        leitung = d["zugaenge"]["forschung"]["id"]
        # hof leitet der Forschungszugang, alle anderen sind Mitglieder (sehen seine Läufe); fremd sieht nur er.
        # Jeder andere Zugang leitet sein eigenes Projekt p_<login>: Rezepte und Läufe nur als Projektleitung.
        d["projekte"]["hof"] = {**za.projekt_neu("Hof", leitung), "mitglieder": [leitung] + [i for i in ids if i != leitung]}
        d["projekte"]["fremd"] = za.projekt_neu("Fremd", leitung)
        for login, z in d["zugaenge"].items():
            if login != "forschung":
                d["projekte"]["p_" + login] = za.projekt_neu("Eigen " + login, z["id"])
        for i, (login, (rolle, gast)) in enumerate(ZUGAENGE_4B.items()):
            z = za.zugang_neu(login, PASSWORT, rolle, gast=gast)
            z["id"] = f"{i + 101:032x}"
            d["zugaenge"][login] = z
        k = {login: d["zugaenge"][login]["id"] for login in ZUGAENGE_4B}
        d["projekte"]["klasse"] = {**za.projekt_neu("Klasse", k["k_leitung"]),
                                   "mitglieder": [k["k_leitung"], k["k_gruppe_a"], k["k_gruppe_b"], k["k_lehrkraft"],
                                                  k["k_gast_m"]]}
        d["projekte"]["vorlage"] = {**za.projekt_neu("Vorlage", k["k_leitung"]),
                                    "geteilt_mit": [k["k_geteilt"], k["k_gast"]]}
        (cls.r / "benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            cls.port = s.getsockname()[1]
        env = {k: v for k, v in os.environ.items()
               if k not in ("KC_ADMIN_PASSWORT", "KC_ZUGANG", "KC_PUBLIC_MODE", "KC_ZUGRIFFSPROTOKOLL")}
        env.update(STARTGEHEIMNISSE, KC_PROFILE=str(cls.r / "profile.json"), KC_BENUTZER=str(cls.r / "benutzer_profile.json"),
                   KC_PALM_CSD=str(cls.r / "kein_palm"), KC_IMPRESSUM=str(cls.r / "impressum.json"),
                   KC_TEST_PROJEKTE=",".join(["p_" + l for l in ZUGAENGE if l != "forschung"] + ["klasse", "vorlage"]),
                   KC_TEST_UMGEBUNG="p_lehrkraft",
                   PYTHONPATH=os.pathsep.join(str(REPO / p) for p in ("core", "web", "")), TMPDIR=str(cls.r))
        cls.prozess = subprocess.Popen([sys.executable, "-B", str(Path(__file__).with_name("rechte_http_server.py")),
                                        str(cls.r / "daten"), str(cls.port)], env=env,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(300):
            if cls.prozess.poll() is not None:
                raise RuntimeError("Testserver beendet: " + cls.prozess.stderr.read().decode()[-2000:])
            try:
                with socket.create_connection(("127.0.0.1", cls.port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            cls.aufraeumen()
            raise RuntimeError("Testserver startet nicht")
        cls.cookies = {}
        for login in [*ZUGAENGE, *ZUGAENGE_4B]:
            a = cls.anfrage("POST", "/api/anmelden", {"login": login, "schluessel": PASSWORT, "hinweise_gelesen": True})
            assert a.code == 200, (login, a.code, a.text[:300])
            cls.cookies[login] = a.kopf["set-cookie"].split(";")[0]
        a = cls.anfrage("POST", "/api/admin/anmelden", {"passwort": "nur_test"})
        assert a.code == 200, a.text[:300]
        cls.cookies["admin"] = a.kopf["set-cookie"].split(";")[0]
        cls.tabelle = {}
        cls.tabelle_4b = {}

    @classmethod
    def aufraeumen(cls):
        if getattr(cls, "prozess", None) and cls.prozess.poll() is None:
            cls.prozess.terminate()
            try:
                cls.prozess.wait(10)
            except subprocess.TimeoutExpired:
                cls.prozess.kill()
                cls.prozess.wait(5)
        if getattr(cls, "prozess", None):
            cls.prozess.stderr.close()
        cls.tmp.cleanup()

    @classmethod
    def tearDownClass(cls):
        datei = os.environ.get("KC_RECHTE_TABELLE")
        if datei and cls.tabelle:
            spalten = list(NAMEN)
            zeilen = ["| Anfrage | " + " | ".join(NAMEN[s] for s in spalten) + " |", "|---" * (len(spalten) + 1) + "|"]
            for anfrage, werte in cls.tabelle.items():
                zeilen.append(f"| {anfrage} | " + " | ".join(werte.get(s, "") for s in spalten) + " |")
            if cls.tabelle_4b:
                spalten = list(NAMEN_4B)
                zeilen += ["", "| Anfrage (Schritt 4) | " + " | ".join(NAMEN_4B[s] for s in spalten) + " |",
                           "|---" * (len(spalten) + 1) + "|"]
                for anfrage, werte in cls.tabelle_4b.items():
                    zeilen.append(f"| {anfrage} | " + " | ".join(werte.get(s, "") for s in spalten) + " |")
            Path(datei).write_text("\n".join(zeilen) + "\n", encoding="utf-8")
        cls.aufraeumen()

    @classmethod
    def anfrage(cls, methode, pfad, daten=None, wer=None, roh=None):
        c = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=60)
        kopf = {"Host": f"127.0.0.1:{cls.port}"}
        body = None
        if roh is not None:                                       # Binärkörper (Upload)
            body = roh
            kopf["Content-Type"] = "application/octet-stream"
        elif daten is not None:
            body = json.dumps(daten).encode()
            kopf["Content-Type"] = "application/json"
        if wer:
            kopf["Cookie"] = cls.cookies[wer]
        c.request(methode, pfad, body=body, headers=kopf)
        r = c.getresponse()
        a = Antwort(r.status, {k.lower(): v for k, v in r.getheaders()}, r.read().decode("utf-8", "replace"))
        c.close()
        return a

    def pruefen(self, name, wer, methode, pfad, daten, erlaubt):
        a = self.anfrage(methode, pfad, daten, wer)
        tabelle = self.tabelle_4b if wer in NAMEN_4B else self.tabelle
        tabelle.setdefault(name, {})[wer] = ("erlaubt" if a.erlaubt else "verboten") + f" ({a.code})"
        with self.subTest(anfrage=name, zugang=wer):
            self.assertEqual(a.erlaubt, erlaubt, f"{name} als {wer}: {a.code} {a.text[:300]}")
        return a

    @classmethod
    def recht(cls, wer, r):
        """Recht aus der Rolle (Vorlage); Gast liest nur, der Admin darf alles."""
        if wer == "admin":
            return True
        rolle, _, _, gast = ZUGAENGE[wer]
        return not gast and r in json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"][rolle]["rechte"]

    def vorgaben(self, wer):
        a = self.anfrage("GET", "/api/fall/formular", wer=wer)
        self.assertEqual(a.code, 200, (wer, a.text[:300]))
        return a.json()["vorgaben"]

    @staticmethod
    def projekt(wer):
        """Eigenes Projekt des Zugangs (Forschung und Admin: hof)."""
        return "p_" + wer if wer in ZUGAENGE and wer != "forschung" else "hof"

    def rezept(self, wer, modus, standort=None, palm=None):
        r = {**self.vorgaben(wer), "modus": modus}
        if palm:
            r["palm"] = palm
        return {"standort": standort or self.projekt(wer), "szenario": "ist", "rechnung": r, "antrieb": "heisser_tag"}

    def test_1_rechenart_auf_allen_wegen(self):
        forschend = {"lehrkraft_f", "lehrkraft_fp", "forschung", "admin"}
        experte = {"lehrkraft_fp", "admin"}
        schreibt = [w for w in NAMEN if w != "gast"]
        # LES-Rezept des Forschungszugangs in hof (alle anderen sind dort Mitglieder) und eines in fremd
        les = self.anfrage("POST", "/api/fall/formular", self.rezept("forschung", "les"), "forschung")
        self.assertEqual(les.code, 200, les.text[:500])
        les = les.json()
        fremd = self.anfrage("POST", "/api/fall/formular", self.rezept("forschung", "les", "fremd"), "forschung")
        self.assertEqual(fremd.code, 200, fremd.text[:500])
        fremd = fremd.json()
        for wer in NAMEN:
            self.pruefen("Formular neu, Oberfläche", wer, "POST", "/api/fall/formular",
                         self.rezept(wer, "oberflaeche"), wer in schreibt)
            neu = self.pruefen("Formular neu, LES", wer, "POST", "/api/fall/formular", self.rezept(wer, "les"),
                               wer in forschend)
            self.pruefen("Formular neu, RANS", wer, "POST", "/api/fall/formular", self.rezept(wer, "rans"),
                         wer in experte)
            self.pruefen("Formular neu, LES mit PALM-Parameter", wer, "POST", "/api/fall/formular",
                         self.rezept(wer, "les", palm={"canopy_drag": 0.18}), wer in experte)
            if neu.code == 200:                                  # eigenes LES-Rezept bauen, einreihen, weiterrechnen
                eigen = neu.json()
                for name, pfad, daten in (("eigenes LES-Rezept bauen", "/api/fall/ausfuehren",
                                           {"fall": eigen["fall"], "sha256": eigen["sha256"]}),
                                          ("eigenes LES-Rezept einreihen", "/api/lauf", {"fall": eigen["fall"]}),
                                          ("eigenes LES-Rezept weiterrechnen", "/api/lauf/weiterrechnen", {"fall": eigen["fall"]})):
                    self.pruefen(name, wer, "POST", pfad, daten, True)
                type(self).eigene_les = {**getattr(type(self), "eigene_les", {}), wer: eigen}
            # Rezept der Forschung in hof: für Mitglieder nur lesbar (Projektregel), für Forschung und Admin erlaubt
            leitet_hof = wer in ("forschung", "admin")
            kopie = self.pruefen("Kopie des LES-Rezepts der Forschung als Oberfläche", wer, "POST", "/api/fall/formular",
                                 {**self.rezept(wer, "oberflaeche", "hof"), "fall": les["fall"], "sha256": les["sha256"]},
                                 leitet_hof)
            if not leitet_hof:
                # Mitglieder rechnen das Ist in jeder Stufe (creu 26.12.2026); das Rezept der Forschung ist aber privat
                self.assertIn(kopie.meldung, ("msg.access.run_not_permitted", "msg.access.guest_read_only"),
                              kopie.text[:200])
            self.pruefen("LES-Rezept der Forschung bauen", wer, "POST", "/api/fall/ausfuehren",
                         {"fall": les["fall"], "sha256": les["sha256"]}, leitet_hof)
            self.pruefen("LES-Rezept der Forschung einreihen", wer, "POST", "/api/lauf", {"fall": les["fall"]}, leitet_hof)
            self.pruefen("LES-Rezept der Forschung weiterrechnen", wer, "POST", "/api/lauf/weiterrechnen",
                         {"fall": les["fall"]}, leitet_hof)
            # ungebautes Rezept eines anderen ist privat (zugaenge.lauf_sichtbar)
            self.pruefen("LES-Rezept der Forschung ansehen", wer, "GET", "/api/fall/rezept?fall=" + les["fall"], None,
                         leitet_hof)
            alt = {"standort": self.projekt(wer), "szenario": "ist", "modus": "les"}
            self.pruefen("alter Weg /api/fall, LES", wer, "POST", "/api/fall", alt, wer in forschend)
            self.pruefen("alter Weg /api/berechnen, LES", wer, "POST", "/api/berechnen", alt, wer in forschend)
            self.pruefen("alter Weg /api/fall, Oberfläche", wer, "POST", "/api/fall", {**alt, "modus": "oberflaeche"},
                         wer in schreibt)
            self.pruefen("Batch mit LES anlegen", wer, "POST", "/api/batch",
                         {"name": "les_" + wer, "standort": self.projekt(wer),
                          # eigenes Ensemble-Mitglied: dasselbe LES-Ist legen die alten Wege oben schon an, und gleiche
                          # Parameter ergeben keinen zweiten Lauf (Laufkennung, creu 29.12.2026)
                          "eintraege": [{"szenario": "ist", "einstellungen": {"modus": "les", "ensemble": 1}}]},
                         wer in forschend and self.recht(wer, "batch"))
            self.pruefen("gemeinsames Wetterprofil speichern", wer, "POST", "/api/antrieb",
                         {"name": "probe_" + wer, "werte": {}}, wer == "admin")
            self.pruefen("Lauf in fremdem Projekt einreihen", wer, "POST", "/api/lauf", {"fall": fremd["fall"]},
                         wer in ("forschung", "admin"))
            self.pruefen("Lauf in fremdem Projekt ansehen", wer, "GET", "/api/fall/rezept?fall=" + fremd["fall"], None,
                         wer in ("forschung", "admin"))
        for wer in NAMEN:
            self.pruefen("LES-Batch der Forschung starten", wer, "POST", "/api/batch/start", {"name": "les_forschung"},
                         wer in ("forschung", "admin"))

    def test_2_upload(self):
        # Messreihe hochladen braucht wetter_bearbeiten (profile.WEGRECHTE); die leere Anfrage scheitert danach
        for wer in NAMEN:
            self.pruefen("Messreihe hochladen", wer, "POST", "/api/messreihe/hochladen", {},
                         self.recht(wer, "wetter_bearbeiten"))

    def test_4_lehrkraft_mit_messreihe_und_umgebung(self):
        """creu 26.12.2026: Lehrkraft lädt eine gültige kleine Messreihe hoch, legt daraus ein Oberflächenrezept mit
        einem Tag der Reihe an und baut es; dazu ein Oberflächenrezept mit Umgebung aus einem Paket mit Umgebung."""
        from urllib.parse import quote, urlencode
        from web.tests.test_reihen_import import angaben, csv_text
        wer, sid = "lehrkraft", "p_lehrkraft"
        q = urlencode({"standort": sid, "datei": "export.csv", "angaben": json.dumps(angaben(name="lk_reihe"))})
        a = self.anfrage("POST", "/api/messreihe/hochladen?" + q, wer=wer, roh=csv_text().encode())
        self.tabelle.setdefault("gültige Messreihe hochladen", {})[wer] = f"erlaubt ({a.code})" if a.erlaubt else f"verboten ({a.code})"
        self.assertEqual(a.code, 200, a.text[:500])
        kennung = a.json()["id"]
        liste = self.anfrage("GET", "/api/messreihen?standort=" + quote(sid), wer=wer).json()
        reihe = next(x for x in liste if x["id"] == kennung)
        tag = reihe["tage"][0]
        rezept = self.rezept(wer, "oberflaeche")
        rezept.update(antrieb=None, antrieb_reihe=kennung)
        rezept["rechnung"]["tag"] = tag
        rezept["rechnung"].update(boden_quelle="handwert", boden_tief_c=12.0, boden_begruendung="Mittel der Region")
        a = self.pruefen("Oberflächenrezept aus eigener Messreihe anlegen", wer, "POST", "/api/fall/formular", rezept, True)
        self.assertEqual(a.code, 200, a.text[:500])
        fall = a.json()
        gespeichert = self.anfrage("GET", "/api/fall/rezept?fall=" + fall["fall"], wer=wer)
        self.assertEqual(gespeichert.code, 200, gespeichert.text[:300])
        self.assertIn(tag, gespeichert.text)
        self.assertIn("lk_reihe", gespeichert.text)
        a = self.pruefen("Oberflächenrezept aus eigener Messreihe bauen", wer, "POST", "/api/fall/ausfuehren",
                         {"fall": fall["fall"], "sha256": fall["sha256"]}, True)
        self.assertEqual(a.code, 200, a.text[:500])
        rezept = self.rezept(wer, "oberflaeche")
        rezept["rechnung"]["kontext"] = 5
        a = self.pruefen("Oberflächenrezept mit Umgebung anlegen", wer, "POST", "/api/fall/formular", rezept, True)
        self.assertEqual(a.code, 200, a.text[:500])
        fall = a.json()
        a = self.pruefen("Oberflächenrezept mit Umgebung bauen", wer, "POST", "/api/fall/ausfuehren",
                         {"fall": fall["fall"], "sha256": fall["sha256"]}, True)
        self.assertEqual(a.code, 200, a.text[:500])
        rezept["rechnung"]["kontext"] = 6                                    # mehr als das Paket hat: abgelehnt
        a = self.anfrage("POST", "/api/fall/formular", rezept, wer)
        self.assertEqual(a.meldung, "msg.case_recipe.context_too_large", a.text[:300])

    def test_5_varianten_freigabe_und_ein_lauf(self):
        """Schritt 4: eigene Varianten, Freigabe, Kopie, Ist nur für die Leitung, ein Lauf in Einfach, Entzug."""
        import threading
        z = "/api/zustand?standort={}&szenario={}"
        mass = {"typ": "belag", "material": "rasen", "rechteck": [1002, 2002, 1004, 2004]}
        alle = list(NAMEN_4B)

        def anlegen(wer, name, kopie_von="ist", erlaubt=True, standort="klasse", zeile=None):
            return self.pruefen(zeile or f"Variante anlegen (Kopie von {kopie_von})", wer, "POST", "/api/szenario",
                                {"standort": standort, "name": name, "kopie_von": kopie_von, "typ": "unterricht",
                                 "tags": ["klasse"]}, erlaubt)

        for wer in alle:
            erlaubt = wer in ("k_gruppe_a", "k_gruppe_b", "k_lehrkraft", "k_leitung")
            anlegen(wer, "v_" + wer[2:], erlaubt=erlaubt)
        for wer in alle:                             # Gruppe A sieht B nicht; Leitung sieht alles
            self.pruefen("Variante von Gruppe B ansehen (privat)", wer, "GET", z.format("klasse", "v_gruppe_b"), None,
                         wer in ("k_gruppe_b", "k_leitung"))
            self.pruefen("Ist von klasse ansehen", wer, "GET", z.format("klasse", "ist"), None,
                         wer in ("k_gruppe_a", "k_gruppe_b", "k_lehrkraft", "k_leitung", "k_gast_m"))
            self.pruefen("Ist von vorlage ansehen (geteilt)", wer, "GET", z.format("vorlage", "ist"), None,
                         wer in ("k_geteilt", "k_gast", "k_leitung"))
        # Gruppen ändern nie fremde Varianten; die Leitung ist im Projekt Chef (creu 26.12.2026)
        for wer in alle:
            self.pruefen("Maßnahme in Variante von B", wer, "POST", "/api/massnahme",
                         {"standort": "klasse", "szenario": "v_gruppe_b", "massnahme": mass},
                         wer in ("k_gruppe_b", "k_leitung"))
        for wer in alle:
            if wer != "k_gruppe_b":
                self.pruefen("Variante von B freigeben (nicht Ersteller)", wer, "POST", "/api/szenario/freigabe",
                             {"standort": "klasse", "szenario": "v_gruppe_b", "freigegeben": True}, wer == "k_leitung")
        self.pruefen("Variante von B zurücknehmen (Leitung)", "k_leitung", "POST", "/api/szenario/freigabe",
                     {"standort": "klasse", "szenario": "v_gruppe_b", "freigegeben": False}, True)
        self.pruefen("eigene Variante freigeben", "k_gruppe_b", "POST", "/api/szenario/freigabe",
                     {"standort": "klasse", "szenario": "v_gruppe_b", "freigegeben": True}, True)
        for wer in alle:
            a = self.pruefen("freigegebene Variante von B ansehen", wer, "GET", z.format("klasse", "v_gruppe_b"), None,
                             wer in ("k_gruppe_a", "k_gruppe_b", "k_lehrkraft", "k_leitung", "k_gast_m"))
            if a.code == 200:
                self.assertEqual(a.json()["szenario_bearbeitbar"], wer in ("k_gruppe_b", "k_leitung"), wer)
            self.pruefen("Maßnahme in freigegebener Variante von B", wer, "POST", "/api/massnahme",
                         {"standort": "klasse", "szenario": "v_gruppe_b", "massnahme": mass},
                         wer in ("k_gruppe_b", "k_leitung"))
        a = anlegen("k_gruppe_a", "kopie_von_b", "v_gruppe_b", zeile="freigegebene Variante von B kopieren")
        self.assertTrue(a.json()["szenario_bearbeitbar"])
        self.assertTrue(a.json()["szenario_organisation"]["kopie_von_b"]["eigen"])
        self.pruefen("Maßnahme in eigener Kopie", "k_gruppe_a", "POST", "/api/massnahme",
                     {"standort": "klasse", "szenario": "kopie_von_b", "massnahme": mass}, True)
        anlegen("k_leitung", "kopie_leitung", "v_gruppe_a", zeile="Leitung kopiert Variante von A")
        self.pruefen("Freigabe zurücknehmen", "k_gruppe_b", "POST", "/api/szenario/freigabe",
                     {"standort": "klasse", "szenario": "v_gruppe_b", "freigegeben": False}, True)
        self.pruefen("nach Rücknahme: Variante von B ansehen", "k_gruppe_a", "GET", z.format("klasse", "v_gruppe_b"),
                     None, False)
        self.pruefen("nach Rücknahme: eigene Kopie ansehen", "k_gruppe_a", "GET", z.format("klasse", "kopie_von_b"),
                     None, True)
        for wer in alle:                             # Ist ändert nur die Leitung (klasse ist nicht geteilt)
            # nur die Leitung kommt durch die Rechteprüfung; das Ist selbst nimmt keine Maßnahmen (400)
            a = self.pruefen("Maßnahme im Ist von klasse (Ist ohne Maßnahmen: 400)", wer, "POST", "/api/massnahme",
                             {"standort": "klasse", "szenario": "ist", "massnahme": mass}, wer == "k_leitung")
            if wer == "k_leitung":
                self.assertEqual(a.meldung, "msg.scenario.baseline_no_interventions", a.text[:300])
            # die Leitung ändert das Ist auch, wenn es geteilt ist (creu 26.12.2026); Maßnahmen nimmt es nicht (400)
            a = self.pruefen("Maßnahme im Ist von vorlage (geteilt)", wer, "POST", "/api/massnahme",
                             {"standort": "vorlage", "szenario": "ist", "massnahme": mass}, wer == "k_leitung")
            if wer == "k_leitung":
                self.assertEqual(a.meldung, "msg.scenario.baseline_no_interventions", a.text[:300])
        for wer, erlaubt in (("k_leitung", True), ("k_gruppe_b", False)):
            for archiviert in (True, False):
                self.pruefen("Variante von A archivieren" + ("" if archiviert else " (zurück)"), wer, "POST",
                             "/api/szenario/archiv", {"standort": "klasse", "szenario": "v_gruppe_a",
                                                      "archiviert": archiviert}, erlaubt)
        # Rechnen: eigene Varianten und das Ist, in jeder Stufe (creu 26.12.2026); Namen ohne Login
        rezepte, angelegt = {}, {}
        for wer in alle:
            for sz in ("v_" + wer[2:], "ist", "v_gruppe_b"):
                r = {**self.rezept(wer, "oberflaeche", "klasse"), "szenario": sz}
                if sz == "v_" + wer[2:] and wer not in ("k_gruppe_a", "k_gruppe_b", "k_lehrkraft", "k_leitung"):
                    continue
                eigen = sz == "v_" + wer[2:]
                erlaubt = (wer in ("k_gruppe_a", "k_gruppe_b", "k_lehrkraft", "k_leitung") and eigen) \
                    or (sz == "ist" and wer in ("k_gruppe_a", "k_gruppe_b", "k_lehrkraft", "k_leitung")) \
                    or (sz == "v_gruppe_b" and wer == "k_leitung")
                name = "Rezept für " + ("eigene Variante" if eigen else "das Ist" if sz == "ist" else "Variante von B")
                a = self.pruefen(name, wer, "POST", "/api/fall/formular", r, erlaubt)
                if erlaubt and a.code == 400:
                    # dieselben Parameter wie ein schon angelegtes Rezept (etwa das Ist einer anderen Gruppe): kein
                    # zweiter Lauf, die Meldung nennt den vorhandenen (Laufkennung, creu 29.12.2026)
                    self.assertEqual(a.meldung, "msg.run.same_run_exists", a.text[:300])
                    self.assertIn(a.json()["message"]["params"]["case_id"], angelegt.get(sz, []), a.text[:300])
                elif erlaubt:
                    self.assertEqual(a.code, 200, a.text[:300])
                    self.assertNotIn(wer, a.json()["fall"], "Fallname ohne Login")
                    rezepte.setdefault(wer, []).append(a.json())
                    angelegt.setdefault(sz, []).append(a.json()["fall"])
        # Ein zweiter Lauf braucht andere Parameter (Laufkennung, creu 29.12.2026); in Einfach ist das eine zweite
        # eigene Variante
        anlegen("k_gruppe_a", "v_gruppe_a2", zeile="zweite eigene Variante anlegen")
        a1, a2 = rezepte["k_gruppe_a"][0], self.anfrage("POST", "/api/fall/formular",
                                                         {**self.rezept("k_gruppe_a", "oberflaeche", "klasse"),
                                                          "szenario": "v_gruppe_a2"}, "k_gruppe_a").json()
        self.assertEqual(a1["rezept"]["projekt"]["szenario"], "v_gruppe_a", a1["fall"])
        self.pruefen("eigenes Rezept bauen und einreihen", "k_gruppe_a", "POST", "/api/fall/ausfuehren",
                     {"fall": a1["fall"], "sha256": a1["sha256"], "starten": True}, True)
        self.assertEqual(self.anfrage("GET", "/api/lauf?fall=" + a1["fall"], wer="k_gruppe_a").json()["zustand"], "wartet")
        a = self.anfrage("POST", "/api/lauf", {"fall": a2["fall"]}, "k_gruppe_a")
        self.tabelle_4b.setdefault("zweiter Lauf in Einfach, solange einer wartet", {})["k_gruppe_a"] = f"abgewiesen ({a.code})"
        self.assertEqual((a.code, a.meldung), (409, "msg.run.one_run_simple_waiting"), a.text[:300])
        # in Einfach ohne Laufkennung (4b-2 Korrektur C)
        self.assertNotIn(a1["fall"], a.json()["message"]["text"])
        self.assertIn("Warteschlange", a.json()["message"]["text"])
        # zweiter Klick auf „Meine Idee berechnen“: abgewiesen vor dem Anlegen, kein Jobordner bleibt (4b-1b Punkt 3)
        jobs = sorted(p.name for p in (self.r / "daten/jobs").iterdir())
        a = self.anfrage("POST", "/api/fall/formular", {**self.rezept("k_gruppe_a", "oberflaeche", "klasse"),
                                                        "szenario": "v_gruppe_a"}, "k_gruppe_a")
        self.tabelle_4b.setdefault("neues Rezept in Einfach, solange einer wartet", {})["k_gruppe_a"] = f"abgewiesen ({a.code})"
        self.assertEqual((a.code, a.meldung), (409, "msg.run.one_run_simple_waiting"), a.text[:300])
        self.assertEqual(sorted(p.name for p in (self.r / "daten/jobs").iterdir()), jobs)
        self.pruefen("fremden Lauf abbrechen", "k_gruppe_b", "POST", "/api/lauf/abbrechen", {"fall": a1["fall"]}, False)
        (self.r / "daten/jobs" / a1["fall"] / "FERTIG").write_text("")
        self.pruefen("zweiter Lauf, nachdem der erste fertig ist", "k_gruppe_a", "POST", "/api/lauf",
                     {"fall": a2["fall"]}, True)
        # Projektleitung ist im Projekt Chef (creu 26.12.2026): fremde Läufe archivieren, frühere Versionen fremder
        # Varianten laden; Gruppen nicht
        for wer, erlaubt in (("k_gruppe_b", False), ("k_leitung", True)):
            for archiviert in (True, False):
                self.pruefen("Lauf von A archivieren" + ("" if archiviert else " (zurück)"), wer, "POST",
                             "/api/fall/archiv", {"fall": a1["fall"], "archiviert": archiviert}, erlaubt)
            self.pruefen("frühere Versionen der Variante von A", wer, "GET",
                         "/api/szenario/versionen?standort=klasse&szenario=v_gruppe_a", None, erlaubt)
        # zwei gleichzeitige Anfragen: genau eine kommt durch (Sperre je Zugang)
        # zwei Läufe mit verschiedenen Parametern: das Rezept der Variante von oben und eines einer zweiten Variante
        anlegen("k_gruppe_b", "v_gruppe_b2", zeile="zweite eigene Variante anlegen")
        b = [next(r for r in rezepte["k_gruppe_b"] if r["rezept"]["projekt"]["szenario"] == "v_gruppe_b"),
             self.anfrage("POST", "/api/fall/formular", {**self.rezept("k_gruppe_b", "oberflaeche", "klasse"),
                                                         "szenario": "v_gruppe_b2"}, "k_gruppe_b").json()]
        for f in b:
            (self.r / "daten/jobs" / f["fall"] / "TEST_LANGSAM").write_text("")
        codes = []
        faden = [threading.Thread(target=lambda f=f: codes.append(self.anfrage("POST", "/api/lauf", {"fall": f["fall"]},
                                                                               "k_gruppe_b").code)) for f in b]
        for t in faden:
            t.start()
        for t in faden:
            t.join(30)
        self.tabelle_4b.setdefault("zwei gleichzeitige Läufe in Einfach", {})["k_gruppe_b"] = ", ".join(map(str, sorted(codes)))
        self.assertEqual(sorted(codes), [200, 409])
        lk = rezepte["k_lehrkraft"]                   # Unterricht: keine Grenze von einem Lauf
        # Das Ist der Lehrkraft ist dasselbe wie das der Gruppen (Laufkennung, 29.12.2026): zweiter Lauf aus einer
        # zweiten eigenen Variante
        anlegen("k_lehrkraft", "v_lehrkraft2", zeile="zweite eigene Variante anlegen")
        a = self.anfrage("POST", "/api/fall/formular", {**self.rezept("k_lehrkraft", "oberflaeche", "klasse"),
                                                        "szenario": "v_lehrkraft2"}, "k_lehrkraft")
        self.assertEqual(a.code, 200, a.text[:300])
        lk = [*lk, a.json()]
        self.assertGreaterEqual(len(lk), 2, [r["fall"] for r in lk])     # sonst prüft die Schleife keine Grenze
        for f in lk:
            self.pruefen("Lehrkraft (Unterricht) reiht mehrere eigene Läufe ein", "k_lehrkraft", "POST", "/api/lauf",
                         {"fall": f["fall"]}, True)
        # Mitglied entfernen: die nächste Anfrage wird abgewiesen
        rev = self.anfrage("GET", "/api/admin/zugaenge", wer="admin").json()["revision"]
        a = self.anfrage("POST", "/api/admin/zugaenge", {"aktion": "mitglied_entfernen", "revision": rev,
                                                         "daten": {"projekt": "klasse", "login": "k_gruppe_a"}}, "admin")
        self.assertEqual(a.code, 200, a.text[:300])
        self.pruefen("nach Entfernen: eigene Variante ansehen", "k_gruppe_a", "GET", z.format("klasse", "v_gruppe_a"),
                     None, False)
        self.pruefen("nach Entfernen: Variante anlegen", "k_gruppe_a", "POST", "/api/szenario",
                     {"standort": "klasse", "name": "noch_eine", "kopie_von": "ist", "typ": "unterricht",
                      "tags": ["klasse"]}, False)

    def test_6_lernpfad_vergleich(self):
        """Neue Route des Lernpfads „Schulhof planen“ (4b-2 Punkt 9): nur lesend, nur angemeldet; ein fremder oder
        unbekannter Lauf ergibt missing_pair und verrät nichts über den Lauf."""
        url = "/api/lernpfad/vergleich?fall=kc_attrappe_alt&gegen=kc_gibt_es_nicht"
        a = self.anfrage("GET", url)
        self.tabelle_4b.setdefault("Lernpfad: eigenen Lauf vergleichen (ohne Anmeldung)", {})["k_aussen"] = f"verboten ({a.code})"
        self.assertIn(a.code, (401, 403), a.text[:300])
        for wer in NAMEN_4B:
            # die Middleware weist Läufe außerhalb der eigenen Projekte vorher ab (403), sonst missing_pair
            a = self.anfrage("GET", url, wer=wer)
            self.tabelle_4b.setdefault("Lernpfad: fremden Lauf vergleichen", {})[wer] = f"ohne Auskunft ({a.code})"
            # die Attrappe kc_attrappe_alt ist für Gruppen, die das Ist rechnen, ein eigener Lauf ohne lesbare
            # Zuordnung (Mitglieder rechnen das Ist seit 26.12.2026): auch dann keine Auskunft (403)
            self.assertTrue(a.json() == {"fehler": "missing_pair", "frueher": False}
                            or (a.code == 403 and a.meldung in ("msg.teaching_profile.run_project_not_selected",
                                                                 "msg.project.run_assignment_unknown")),
                            (wer, a.code, a.text[:300]))
        for methode in ("POST", "PUT", "DELETE"):
            self.assertIn(self.anfrage(methode, url, {}, "k_gruppe_b").code, (403, 405), methode)   # nur GET

    def test_3_forschung_zuruecknehmen(self):
        eigen = getattr(type(self), "eigene_les", {}).get("lehrkraft_fp")
        self.assertIsNotNone(eigen, "test_1 legt das LES-Rezept der Lehrkraft mit Forschung und PALM an")
        a = self.anfrage("POST", "/api/admin/zugaenge",
                         {"aktion": "zugang_aendern", "daten": {"login": "lehrkraft_fp", "forschung": False},
                          "revision": self.anfrage("GET", "/api/admin/zugaenge", wer="admin").json()["revision"]}, "admin")
        self.assertEqual(a.code, 200, a.text[:300])
        profil = self.anfrage("GET", "/api/profil", wer="lehrkraft_fp").json()
        self.assertEqual(profil["stufe"], "unterricht")
        self.assertFalse(profil.get("palm_bearbeiten"))
        wer = "lehrkraft_fp"
        a = self.pruefen("Forschung zurückgenommen: Formular neu, LES", wer, "POST", "/api/fall/formular",
                         self.rezept(wer, "les"), False)
        # die Rechenart ist in Unterricht fest (setting_fixed) und LES nur in Forschung (les_research_only)
        self.assertIn(a.meldung, ("msg.teaching_profile.setting_fixed", "msg.case_recipe.les_research_only"))
        self.pruefen("Forschung zurückgenommen: Formular neu, Oberfläche", wer, "POST", "/api/fall/formular",
                     self.rezept(wer, "oberflaeche"), True)
        for name, pfad, daten in (("Forschung zurückgenommen: eigenes LES-Rezept bauen", "/api/fall/ausfuehren",
                                   {"fall": eigen["fall"], "sha256": eigen["sha256"]}),
                                  ("Forschung zurückgenommen: eigenes LES-Rezept einreihen", "/api/lauf", {"fall": eigen["fall"]}),
                                  ("Forschung zurückgenommen: eigenes LES-Rezept weiterrechnen", "/api/lauf/weiterrechnen",
                                   {"fall": eigen["fall"]})):
            a = self.pruefen(name, wer, "POST", pfad, daten, False)
            # zuerst greift der eingefrorene Profilstand des Rezepts (profile.start_pruefen), sonst die Rechenart
            self.assertIn(a.meldung, ("msg.teaching_profile.setting_fixed", "msg.case_recipe.les_research_only"), a.text[:200])
        self.pruefen("Forschung zurückgenommen: eigenes LES-Rezept ansehen", wer, "GET",
                     "/api/fall/rezept?fall=" + eigen["fall"], None, True)


if __name__ == "__main__":
    unittest.main()
