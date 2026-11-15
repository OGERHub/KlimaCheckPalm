"""Unterrichtsprofile gegen echte ASGI-Anfragen; Daten und Jobs ausschließlich künstlich.

Kein PALM-Aufruf, keine laufende Serverinstanz, keine fremden Projektverzeichnisse.
"""
import asyncio
import copy
import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
from klimacheck_web import profile
from klimacheck_web.speicher import Konfig, Speicher
from klimacheck_core.standort import Standort


def speicher(r):
    k = Konfig(pakete=r / "pakete", szenarien=r / "szenarien", jobs=r / "jobs", palm_arbeit=r,
               pmeteo_venv=r / "kein_pmeteo", palmrun_optionen="-X 1", python=sys.executable,
               protokoll=r / "web.jsonl", batches=r / "batches", daten=r, palmrun="/bin/true")
    def laden(_):
        return Standort("hof", 50, 7, 25832, 1000, 2000, 1, np.zeros((20, 30)),
                        np.full((20, 30), 4), np.full((20, 30), 3)), {"name": "Hof"}
    for sid in ("hof", "fremd"):
        p = k.pakete / sid / "paket.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"name": sid, "spalten": 30, "zeilen": 20}))
    s = Speicher(k, lader=laden)
    s.aktive_laeufe = lambda *a, **kw: []
    s.lauf_status = lambda *a, **kw: {"zustand": "gebaut"}
    return s


async def asgi(app, methode, url, daten=None, cookie=None, headers=None, content_type="application/json"):
    u = urlsplit(url)
    body = json.dumps(daten).encode() if daten is not None else b""
    h = [(b"host", b"testserver")]
    if daten is not None and content_type is not None:
        h.append((b"content-type", content_type.encode()))
    if cookie:
        h.append((b"cookie", cookie.encode()))
    h += [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
             "http_version": "1.1", "method": methode, "scheme": "http", "path": u.path,
             "raw_path": u.path.encode(), "query_string": u.query.encode(), "headers": h,
             "client": ("127.0.0.1", 12345), "server": ("testserver", 80), "root_path": ""}
    gesendet, fertig, aus = False, asyncio.Event(), []
    async def receive():
        nonlocal gesendet
        if not gesendet:
            gesendet = True
            return {"type": "http.request", "body": body, "more_body": False}
        await fertig.wait()
        return {"type": "http.disconnect"}
    async def send(m):
        aus.append(m)
        if m["type"] == "http.response.body" and not m.get("more_body", False):
            fertig.set()
    await asyncio.wait_for(app(scope, receive, send), 5)
    start = next(m for m in aus if m["type"] == "http.response.start")
    text = b"".join(m.get("body", b"") for m in aus if m["type"] == "http.response.body")
    try:
        antwort = json.loads(text)
    except (ValueError, UnicodeError):
        antwort = text
    return start["status"], dict(start["headers"]), antwort


class ProfilAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import fastapi  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("FastAPI fehlt; Repo-venv verwenden")
        cls.start_tmp = tempfile.TemporaryDirectory()
        sp = speicher(Path(cls.start_tmp.name))
        with patch("klimacheck_web.speicher.Speicher", return_value=sp):
            cls.server = importlib.import_module("klimacheck_web.server")

    @classmethod
    def tearDownClass(cls):
        cls.start_tmp.cleanup()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        self.sp = speicher(self.r)
        self.server.sp = self.sp
        self.server.bt = self.server.Batches(self.sp, self.sp.k.batches)
        self.server._admin_versuche.clear()
        self.pfad = self.r / "profile.json"
        self.env = patch.dict(os.environ, {"KC_PROFILE": str(self.pfad), "KC_ADMIN_PASSWORT": "nur_test",
                                          "KC_PALM_CSD": str(self.r / "kein_palm"), "KC_IMPRESSUM": str(self.r / "impressum.json")})
        self.env.start()
        self.d = json.loads(profile.VORLAGE.read_text())

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def api(self, method, url, d=None, admin=False, headers=None, content_type="application/json"):
        cookie = profile.COOKIE + "=" + profile.admin_cookie() if admin else None
        return asyncio.run(asgi(self.server.app, method, url, d, cookie, headers, content_type))

    def schule(self):
        self.d["aktiv"] = "unterricht"
        profile.Profile(self.pfad).speichern(self.d)
        return self.d["profile"]["unterricht"]

    def job(self, name="alt", sid="hof", status="gebaut"):
        job = self.sp.k.jobs / name
        job.mkdir(parents=True)
        (job / f"{name}_fall.json").write_text(json.dumps({"fall": name, "standort_id": sid, "szenario_name": "ist",
                                                        "modus": "les", "les_ortszeit": [9, 18]}))
        self.sp.lauf_status = lambda *a, **kw: {"zustand": status}
        return job

    def test_localhost_ist_kein_admin(self):
        self.assertEqual(self.api("GET", "/admin")[0], 200)
        self.assertEqual(self.api("GET", "/api/admin/profile")[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/profile", {})[0], 401)
        self.assertEqual(self.api("GET", "/api/admin/profile", admin=True)[0], 200)

    def test_passwort_cookie_ablauf_rotation_und_csrf(self):
        code, h, _ = self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"})
        self.assertEqual(code, 200)
        self.assertIn(b"HttpOnly", h[b"set-cookie"])
        self.assertIn(b"SameSite=strict", h[b"set-cookie"])
        c = profile.admin_cookie()
        self.assertTrue(profile.ist_admin(c))
        with patch("klimacheck_web.profile.time.time", return_value=10**12):
            self.assertFalse(profile.ist_admin(c))
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "anderes"}):
            self.assertFalse(profile.ist_admin(c))
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"},
                                  headers={"Origin": "http://fremd"})[0], 403)

    def test_fehlversuche_und_kein_standardpasswort(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": ""}):
            self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": ""})[0], 401)
        for _ in range(4):
            self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "falsch"})[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"})[0], 429)

    def test_speichern_kopieren_neuladen_und_konflikt(self):
        _, _, d = self.api("GET", "/api/admin/profile", admin=True)
        self.d["profile"]["klasse_10"] = copy.deepcopy(self.d["profile"]["unterricht"])
        self.d["aktiv"] = "klasse_10"
        q = {"konfiguration": self.d, "revision": d["revision"]}
        self.assertEqual(self.api("POST", "/api/admin/profile", q, admin=True)[0], 200)
        self.assertEqual(json.loads(self.pfad.read_text())["aktiv"], "klasse_10")
        self.assertEqual(self.api("POST", "/api/admin/profile", q, admin=True)[0], 409)
        self.assertEqual(self.api("GET", "/api/profil")[2]["id"], "klasse_10")

    def test_ungueltige_konfiguration_oeffnet_nicht(self):
        self.pfad.write_text('{"kaputt": true}')
        self.assertEqual(self.api("GET", "/api/standorte")[0], 400)
        self.assertEqual(self.api("POST", "/api/projekt", {"name": "x", "standort": "hof"})[0], 400)
        self.assertEqual(self.api("GET", "/admin")[0], 200)

    def test_offener_modus_bewahrt_fall_defaults_und_altstart(self):
        self.assertEqual(self.api("POST", "/api/szenario", [])[0], 422)
        job = self.job()
        vorher = {p.name: p.read_bytes() for p in job.iterdir()}
        with patch.object(self.sp, "lauf_starten", return_value={"zustand": "laeuft"}) as starten:
            self.assertEqual(self.api("POST", "/api/lauf", {"fall": "alt"})[0], 200)
            starten.assert_called_once_with("alt")
        with patch.object(self.sp, "fall_bauen", return_value={"fall": "neu"}) as bauen:
            self.assertEqual(self.api("POST", "/api/fall", {"standort": "hof", "szenario": "ist"})[0], 200)
            kw = bauen.call_args.kwargs
            self.assertEqual((kw["stufe"], kw["von"], kw["winddamp"], kw["baeume_weglassen"]), (1, 8, True, False))
        self.assertEqual(vorher, {p.name: p.read_bytes() for p in job.iterdir()})

    def test_laufende_simulation_und_ergebnisse_bleiben_lesbar(self):
        job = self.job(status="laeuft")
        vorher = {p.name: p.read_bytes() for p in job.iterdir()}
        self.schule()
        self.assertEqual(self.api("GET", "/api/faelle?standort=hof")[2][0]["status"]["zustand"], "laeuft")
        m = {"groessen": {"utci": "UTCI", "bio_perct": "PT", "bio_mrt": "MRT", "tsurf": "Oberfläche"}, "zeiten": {"xy": [0]}}
        with patch.object(self.server.ergebnisse, "meta", return_value=m):
            self.assertEqual(set(self.api("GET", "/api/ergebnis/meta?fall=alt")[2]["groessen"]), {"utci", "bio_perct", "bio_mrt"})
            self.assertEqual(set(m["groessen"]), {"utci", "bio_perct", "bio_mrt", "tsurf"})  # Cache unverändert
        with patch.object(self.server.ergebnisse, "feld", return_value=(np.ones((2, 3)), 0)):
            self.assertEqual(self.api("GET", "/api/ergebnis?fall=alt&groesse=utci")[0], 200)
        self.assertEqual(vorher, {p.name: p.read_bytes() for p in job.iterdir()})

    def test_adminaktionen_und_direkte_api_sind_gesperrt(self):
        self.schule()
        for method, pfad, d in (("POST", "/api/projekt", {"name": "neu", "standort": "hof"}),
                                ("POST", "/api/batch", {}), ("POST", "/api/antrieb", {}),
                                ("DELETE", "/api/fall?fall=alt", None), ("GET", "/api/befehle", None),
                                ("POST", "/api/szenario/import", {})):
            with self.subTest(pfad=pfad):
                self.assertEqual(self.api(method, pfad, d)[0], 403)
        self.assertFalse((self.r / "projekte/neu").exists())

    def test_baumvorlage_material_und_kopie(self):
        p = self.schule()
        self.sp.neues_szenario("hof", "plan")
        m = dict(p["unterricht"]["baumvorlagen"][0]["massnahme"], x=1012.5, y=2003.5)
        q = {"standort": "hof", "szenario": "plan", "massnahme": m}
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 200)
        q["massnahme"] = dict(m, hoehe=100)
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 403)
        q["massnahme"] = {"typ": "belag", "material": "beton", "kreis": [1015, 2005, 1]}
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 403)
        self.sp.massnahme("hof", "plan", {"typ": "belag", "material": "beton", "kreis": [1015, 2005, 1]})
        self.assertEqual(self.api("POST", "/api/szenario", {"standort": "hof", "name": "kopie", "kopie_von": "plan"})[0], 403)

    def test_import_prueft_inhalt_trotz_freigabe(self):
        p = self.schule();p["rechte"].append("importieren");profile.Profile(self.pfad).speichern(self.d)
        m = {"typ": "vegetation_zellen", "art": "baum", "hoehe": 15, "kreis": [1010, 2010, 1]}
        q = {"standort": "hof", "name": "import", "inhalt": {"massnahmen": [m]}}
        self.assertEqual(self.api("POST", "/api/szenario/import", q)[0], 403)
        self.assertNotIn("import", self.sp.szenarien("hof"))

    def test_gebaeudegestaltung_bleibt_erlaubt(self):
        self.schule();self.sp.neues_szenario("hof", "plan")
        for m in ({"typ": "gebaeude", "rechteck": [1010, 2000, 1012, 2002], "hoehe": 10},
                  {"typ": "gebaeude_aendern", "x": 1010.5, "y": 2000.5, "hoehe": 15},
                  {"typ": "abriss", "rechteck": [1010, 2000, 1012, 2002], "material": "rasen"}):
            with self.subTest(typ=m["typ"]):
                self.assertEqual(self.api("POST", "/api/massnahme", {"standort": "hof", "szenario": "plan", "massnahme": m})[0], 200)

    def test_festgelegte_rechnung_vor_nebenwirkung(self):
        self.schule()
        with patch.object(self.sp, "fall_bauen", return_value={"fall": "neu"}) as bauen:
            code = self.api("POST", "/api/fall", {"standort": "hof", "szenario": "ist", "transpiration": False})[0]
            self.assertEqual(code, 403);bauen.assert_not_called()
        self.job("neu")
        with patch.object(self.sp, "fall_bauen", return_value={"fall": "neu"}) as bauen:
            self.assertEqual(self.api("POST", "/api/fall", {"standort": "hof", "szenario": "ist"})[0], 200)
            self.assertEqual(bauen.call_args.kwargs["puffer"], 2)
            self.assertTrue(bauen.call_args.kwargs["transpiration"])
        self.assertTrue((self.sp.k.jobs / "neu/neu_webprofil.json").exists())

    def test_projekte_und_rohauswertungen_nicht_umgehbar(self):
        p = self.schule();p["unterricht"]["projekte"] = ["hof"];profile.Profile(self.pfad).speichern(self.d)
        self.job("fremder", "fremd")
        self.assertEqual([s["id"] for s in self.api("GET", "/api/standorte")[2]], ["hof"])
        self.assertEqual(self.api("GET", "/api/zustand?standort=fremd")[0], 403)
        self.assertEqual(self.api("GET", "/api/lauf?fall=fremder")[0], 403)
        self.job()
        self.assertEqual(self.api("GET", "/api/ergebnis?fall=alt&groesse=roh%7Cxy%7Ctheta")[0], 403)

    def test_json_ohne_content_type_umgeht_keine_profilpruefung(self):
        p = self.schule();p["unterricht"]["projekte"] = ["hof"];profile.Profile(self.pfad).speichern(self.d)
        self.sp.neues_szenario("fremd", "plan")
        for typ in ("application/vnd.klimacheck+json", None):
            for pfad, d in (("/api/rueckgaengig", {"standort": "fremd", "szenario": "plan"}),
                            ("/api/szenario/beschreibung", {"standort": "fremd", "szenario": "plan", "beschreibung": "unerlaubt"})):
                with self.subTest(pfad=pfad, content_type=typ):
                    self.assertEqual(self.api("POST", pfad, d, content_type=typ)[0], 403)
        self.job()
        with patch.object(self.server, "_reihe", return_value={}) as rechnen:
            self.assertEqual(self.api("POST", "/api/ergebnis/reihe", {"fall": "alt", "groesse": "tsurf", "orte": []}, content_type=None)[0], 403)
            rechnen.assert_not_called()

    def test_vorbereitete_altfaelle_nur_admin_oder_offen(self):
        self.job();self.schule()
        with patch.object(self.sp, "lauf_starten", return_value={"zustand": "laeuft"}) as starten:
            self.assertEqual(self.api("POST", "/api/lauf", {"fall": "alt"})[0], 403)
            starten.assert_not_called()
            self.assertEqual(self.api("POST", "/api/lauf", {"fall": "alt"}, admin=True)[0], 200)

    def test_batch_altstart_im_offenen_modus_unveraendert(self):
        with patch.object(self.server.bt, "starten", return_value={"name": "altbatch"}) as starten:
            self.assertEqual(self.api("POST", "/api/batch/start", {"name": "altbatch"})[0], 200)
            starten.assert_called_once_with("altbatch")

    def test_batch_vorbereitung_start_und_spaetere_profilsperre(self):
        p = self.schule();p["rechte"].append("batch");profile.Profile(self.pfad).speichern(self.d)
        # Echte Vorbereitung und Skripterzeugung, aber weder Fallbau noch Start des Skripts.
        q = {"name": "testbatch", "standort": "hof", "eintraege": [{"szenario": "ist", "einstellungen": {}}]}
        code, _, d = self.api("POST", "/api/batch", q)
        self.assertEqual(code, 200, d)
        fall = d["eintraege"][0]["fall"]
        meta = self.sp.k.jobs / fall / f"{fall}_webprofil.json"
        self.assertTrue(meta.exists())
        with patch.object(self.server.bt, "starten", return_value={"name": "testbatch"}) as starten:
            self.assertEqual(self.api("POST", "/api/batch/start", {"name": "testbatch"})[0], 200)
            starten.assert_called_once()
            # Ein nachträglich geänderter Parameter macht den früher vorbereiteten Job nicht automatisch zulässig.
            p["rechnung"]["werte"]["puffer"] = 3
            profile.Profile(self.pfad).speichern(self.d)
            starten.reset_mock()
            self.assertEqual(self.api("POST", "/api/batch/start", {"name": "testbatch"})[0], 403)
            starten.assert_not_called()

    def test_wettervorschau_nur_freigegebene_werte(self):
        self.schule()
        werte = self.sp.antrieb("heisser_tag")["werte"]
        self.assertEqual(self.api("POST", "/api/antrieb/vorschau", {"name": "vorschau", "werte": werte})[0], 200)
        self.assertEqual(self.api("POST", "/api/antrieb/vorschau", {"name": "vorschau", "werte": dict(werte, t_max=55)})[0], 403)

    def test_schatten_und_bilanz_sind_eigene_auswertungsfreigaben(self):
        p = self.schule()
        self.assertEqual(self.api("GET", "/api/schatten?standort=hof")[0], 403)
        p["unterricht"]["auswertungen"].extend(["schatten", "bilanz"])
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.api("GET", "/api/schatten?standort=hof")[0], 200)
        self.assertTrue(profile.groesse_erlaubt(p, "shf"))
        self.assertFalse(profile.groesse_erlaubt(p, "roh|xy|theta"))

    def test_admin_katalog_abmelden_und_statische_seiten(self):
        self.assertEqual(self.api("GET", "/api/admin/katalog")[0], 401)
        self.assertIn("les_standard", self.api("GET", "/api/admin/katalog", admin=True)[2]["rechenprofile"])
        self.assertIn(b"Admin", self.api("GET", "/")[2])
        self.assertEqual(self.api("GET", "/profile.js")[0], 200)
        code, h, _ = self.api("POST", "/api/admin/abmelden", {}, admin=True)
        self.assertEqual(code, 200)
        self.assertIn(b"Max-Age=0", h[b"set-cookie"])

    def test_browser_editor_und_einfache_oberflaeche(self):
        import shutil
        import socket
        import subprocess
        import threading
        import time
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        if not chrome:
            self.skipTest("Chrome/Chromium fehlt")
        import uvicorn
        from fastapi.responses import HTMLResponse
        admin_test = """<script>(async()=>{try{
          await api('/api/admin/anmelden',{passwort:'nur_test'});await laden();
          $('profil').value='unterricht';$('profil').dispatchEvent(new Event('change'));
          $('wahl_werkzeuge').querySelector('[data-wert="gebaeude"]').checked=false;
          $('aktiv').value='unterricht';einsammeln();
          const d=await api('/api/admin/profile',{konfiguration:D,revision});
          if(d.konfiguration.aktiv!=='unterricht'||d.konfiguration.profile.unterricht.unterricht.werkzeuge.includes('gebaeude'))throw Error('Formular nicht gespeichert');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        main_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          if(!Z)throw Error('Standort nicht geladen: '+document.getElementById('status').textContent);
          if(!$('erweitert').disabled)throw Error('Detailschalter nicht gesperrt');
          if(!document.querySelector('[data-w="neubau"]').classList.contains('profil-weg'))throw Error('Gesperrtes Werkzeug sichtbar');
          if(document.querySelector('[data-w="abriss"]').classList.contains('profil-weg'))throw Error('Abriss unerwartet gesperrt');
          if(!$('karte_ofl').parentElement.classList.contains('profil-weg'))throw Error('Oberfläche sichtbar');
          werkzeugWahl('baum');if($('baumvorlage').options.length!==1)throw Error('Baumvorlage fehlt');
          const b=KCProfil.baum({typ:'baum',x:1012,y:2003,hoehe:99});if(b.hoehe!==12)throw Error('Baumvorlage nicht übernommen');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        # Testseiten nur auf dieser kurzlebigen, lokal gebundenen Instanz.
        async def admin_seite():
            return HTMLResponse((self.server.STATIC / "admin.html").read_text().replace("</body>", admin_test + "</body>"))
        async def main_seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", main_test + "</body>"))
        self.server.app.add_api_route("/__test_admin", admin_seite)
        self.server.app.add_api_route("/__test_main", main_seite)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(self.server.app, log_level="error", access_log=False, lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:break
                time.sleep(0.02)
            self.assertTrue(server.started)
            with patch.object(self.sp, "gattungen", return_value=[]):
                for seite in ("admin", "main"):
                    r = subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
                                        "--disable-component-update", "--disable-sync", "--no-first-run", "--no-default-browser-check",
                                        f"--user-data-dir={self.r / ('chrome_' + seite)}", "--dump-dom", "--virtual-time-budget=5000",
                                        f"http://127.0.0.1:{port}/__test_{seite}"], capture_output=True, text=True, timeout=25)
                    self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                    import re
                    marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                    self.assertIsNotNone(marke, r.stdout[-1500:])
                    self.assertEqual(marke[1], "PASS", seite)
        finally:
            server.should_exit = True
            thread.join(timeout=3)
            sock.close()


class Schema(unittest.TestCase):
    def test_unbekannte_und_nan_werte_ablehnen(self):
        d = json.loads(profile.VORLAGE.read_text())
        profile.pruefe(d)
        d["profile"]["unterricht"]["rechte"].append("admin")
        with self.assertRaises(ValueError):profile.pruefe(d)
        d = json.loads(profile.VORLAGE.read_text())
        d["profile"]["unterricht"]["rechnung"]["werte"]["puffer"] = float("nan")
        with self.assertRaises(ValueError):profile.pruefe(d)


if __name__ == "__main__":
    unittest.main()
