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
    def test_pipeline_nur_admin(self):
        with patch('klimacheck_web.pipeline.uebersicht',return_value={'offene_faelle':3,'faelle':[]}):
            self.assertEqual(self.api('GET','/api/admin/pipeline')[0],401)
            code,_,d=self.api('GET','/api/admin/pipeline',admin=True)
            self.assertEqual(code,200)
            self.assertEqual(d['offene_faelle'],3)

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
                                          "KC_BENUTZER": str(self.r / "benutzer_profile.json"),
                                          "KC_PALM_CSD": str(self.r / "kein_palm"), "KC_IMPRESSUM": str(self.r / "impressum.json")})
        self.env.start()
        # Betriebswerte aus ~/.config/klimacheck/umgebung.sh (in der Shell geladen) gelten im Test nicht;
        # patch.dict stellt sie beim Aufräumen wieder her
        for k in ("KC_ADMIN_PASSWORT_HASH", "KC_SITZUNG_SCHLUESSEL", "KC_ZUGANG", "KC_PUBLIC_MODE"):
            os.environ.pop(k, None)
        # Ein früher importierter Adapter hält KC_PALM_CSD bereits als Modulkonstante.
        # Daher die externe Ladegrenze selbst abschotten, nicht allein die Umgebung.
        extern = patch("klimacheck_core.palm_baum._vegetation", side_effect=RuntimeError("Kein externer Katalog im Test"))
        extern.start()
        self.addCleanup(extern.stop)
        self.d = json.loads(profile.VORLAGE.read_text())

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def api(self, method, url, d=None, admin=False, headers=None, content_type="application/json"):
        if method == "POST" and url in ("/api/szenario", "/api/szenario/import") and isinstance(d, dict):
            d = {"typ": "test", "tags": ["synthetisch"], **d}
        cookie = profile.COOKIE + "=" + profile.admin_cookie() if admin else None
        return asyncio.run(asgi(self.server.app, method, url, d, cookie, headers, content_type))

    def schule(self):
        self.d["aktiv"] = "unterricht"
        profile.Profile(self.pfad).speichern(self.d)
        return self.d["profile"]["unterricht"]

    def test_fallformular_rechenfehler_hat_code_wert_und_englischen_feldtitel(self):
        code, _, antwort = self.api("POST", "/api/fall/formular", {
            "standort": "hof", "szenario": "ist", "rechnung": {"puffer": 20},
        }, headers={"cookie": "kc_sprache=en"})
        self.assertEqual(code, 400)
        self.assertEqual(antwort["detail"], "puffer: außerhalb 0.25 bis 10")
        self.assertEqual(antwort["message"], {
            "code": "msg.common.out_of_range", "params": {"field": "simulation.buffer_factor", "min": 0.25, "max": 10},
            "text": "Buffer: outside the range from 0.25 to 10",
        })

    def job(self, name="alt", sid="hof", status="gebaut"):
        job = self.sp.k.jobs / name
        job.mkdir(parents=True)
        (job / f"{name}_fall.json").write_text(json.dumps({"fall": name, "standort_id": sid, "szenario_name": "ist",
                                                        "modus": "les", "les_ortszeit": [9, 18]}))
        self.sp.lauf_status = lambda *a, **kw: {"zustand": status}
        from klimacheck_web import benutzer
        benutzer.Benutzer(self.r / "benutzer_profile.json").lauf_registrieren(
            getattr(self, "akteur_fixture", {"id": "lan", "kennung": "Gemeinsamer LAN-Zugang", "admin": False}), name)
        return job

    def eigenes_szenario(self, sid, name):
        from klimacheck_web import benutzer
        self.sp.neues_szenario(sid, name)
        benutzer.Benutzer(self.r / "benutzer_profile.json").szenario_registrieren(
            {"id": "lan", "kennung": "Gemeinsamer LAN-Zugang", "admin": False}, sid, name, typ="test", tags=["synthetisch"])

    def test_localhost_ist_kein_admin(self):
        self.assertEqual(self.api("GET", "/admin")[0], 200)
        self.assertEqual(self.api("GET", "/api/admin/profile")[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/profile", {})[0], 401)
        self.assertEqual(self.api("GET", "/api/admin/profile", admin=True)[0], 200)

    def test_rezept_vor_bau_anzeigen_download_und_projektgrenze(self):
        code, _, d = self.api("POST", "/api/fall/vorbereiten", {"standort": "hof", "szenario": "ist"})
        self.assertEqual(code, 200, d)
        fall = d["fall"]
        self.assertFalse(d["gebaut"])
        self.assertFalse((self.sp.k.jobs / fall / "INPUT").exists())
        self.assertEqual(self.api("GET", f"/api/fall/rezept?fall={fall}")[2], d)
        code, headers, r = self.api("GET", f"/api/fall/rezept/datei?fall={fall}")
        self.assertEqual(code, 200)
        self.assertIn(b"attachment", headers[b"content-disposition"])
        self.assertEqual(r, d["rezept"])
        self.assertEqual(self.api("GET", "/api/fall/rezepte?standort=hof")[2][0]["fall"], fall)
        p = self.schule()
        p["unterricht"]["projekte"] = ["fremd"]
        profile.Profile(self.pfad).speichern(self.d)
        for url in (f"/api/fall/rezept?fall={fall}", f"/api/fall/rezept/datei?fall={fall}", "/api/fall/rezepte?standort=hof"):
            self.assertEqual(self.api("GET", url)[0], 403)
        with patch.object(self.sp, "rezept_bauen") as bauen:
            self.assertEqual(self.api("POST", "/api/fall/ausfuehren", {"fall": fall, "sha256": d["sha256"]})[0], 403)
            bauen.assert_not_called()

    def test_modellexport_aus_snapshot_ohne_aktuelles_projekt(self):
        from klimacheck_core.modellexport import domain_schreiben
        from klimacheck_core.standort import lade_katalog
        from klimacheck_core.ablage import sha256
        job = self.job()
        p = domain_schreiben(job / "alt_domain.nc", self.sp.standort("hof")[0], lade_katalog())
        f = json.loads((job / "alt_fall.json").read_text())
        f["domain_export"] = {"datei": p.name, "sha256": sha256(p)}
        (job / "alt_fall.json").write_text(json.dumps(f))
        with patch.object(self.sp, "standort", side_effect=AssertionError("Aktuelles Projekt darf nicht gelesen werden")):
            code, h, raw = self.api("POST", "/api/modell/export", {"fall": "alt", "art": "gpkg"})
        self.assertEqual(code, 200, raw)
        self.assertTrue(raw.startswith(b"SQLite format 3"))
        self.assertIn(b"attachment", h[b"content-disposition"])
        p.write_bytes("verändert".encode())
        self.assertEqual(self.api("POST", "/api/modell/export", {"fall": "alt", "art": "domain"})[0], 400)
        p = self.schule()
        p["rechte"] = [r for r in p["rechte"] if r != "exportieren"]
        profile.Profile(self.pfad).speichern(self.d)
        with patch("klimacheck_web.modellexport.schreiben") as schreiben:
            self.assertEqual(self.api("POST", "/api/modell/export", {"fall": "alt", "art": "gpkg"})[0], 403)
            schreiben.assert_not_called()

    def test_fallformular_speichert_und_prueft_feste_werte(self):
        p = self.schule()
        meta = self.api("GET","/api/fall/formular")[2]
        self.assertEqual(meta["veraenderbar"],[])
        body = dict(standort="hof",szenario="ist",rechnung=meta["vorgaben"],antrieb="heisser_tag")
        code,_,d = self.api("POST","/api/fall/formular",body)
        self.assertEqual(code,200,d)
        copie = dict(body,fall=d["fall"],sha256=d["sha256"],rechnung=d["rezept"]["rechnung"])
        code,_,neu = self.api("POST","/api/fall/formular",copie)
        self.assertEqual(code,200,neu)
        self.assertNotEqual(neu["fall"],d["fall"])
        for change in ({"puffer":3.},{"utc_versatz":3}):
            self.assertEqual(self.api("POST","/api/fall/formular",dict(copie,rechnung={**copie["rechnung"],**change}))[0],403)
        self.assertEqual(self.api("POST","/api/fall/formular",dict(copie,wetter=d["wetter"]))[0],403)
        p["unterricht"]["projekte"] = ["fremd"]
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.api("POST","/api/fall/formular",copie)[0],403)

    def test_formular_wetter_und_detailwerte_ohne_modellstart(self):
        meta = self.api("GET","/api/fall/formular")[2]
        body = dict(standort="hof",szenario="ist",rechnung={**meta["vorgaben"],"utc_versatz":1,"sonne_ab":None},antrieb="heisser_tag")
        code,_,d = self.api("POST","/api/fall/formular",body)
        self.assertEqual(code,200,d)
        self.assertEqual(d["rezept"]["rechnung"]["utc_versatz"],1)
        copie = dict(body,fall=d["fall"],sha256=d["sha256"],wetter={**d["wetter"],"t_max":39.})
        code,_,neu = self.api("POST","/api/fall/formular",copie)
        self.assertEqual(code,200,neu)
        self.assertEqual(neu["wetter"]["t_max"],39.)
        self.assertEqual(self.api("POST","/api/fall/formular",dict(copie,wetter={**d["wetter"],"rh_max":120.}))[0],400)
        self.assertFalse((self.sp.k.jobs/neu["fall"]/"INPUT").exists())

    def test_entdecken_profil_benoetigt_zugewiesenen_hof(self):
        self.d["aktiv"] = "entdecken"
        profile.Profile(self.pfad).speichern(self.d)
        meta = self.api("GET","/api/fall/formular")[2]
        q = dict(standort="hof",szenario="ist",rechnung=meta["vorgaben"],antrieb="heisser_tag",ablauf="wissenschaft")
        self.assertEqual(self.api("POST","/api/fall/formular",q)[0],403)
        self.d["profile"]["entdecken"]["unterricht"]["projekte"] = ["hof"]
        profile.Profile(self.pfad).speichern(self.d)
        code,_,d = self.api("POST","/api/fall/formular",q)
        self.assertEqual(code,200,d)
        self.assertEqual(d["rezept"]["notizen"]["arbeitsablauf"],"entdecken")
        self.assertEqual(d["rezept"]["rechnung"]["modus"],"oberflaeche")
        self.d["profile"]["entdecken"]["rechnung"]["veraenderbar"] = None
        profile.Profile(self.pfad).speichern(self.d)
        with patch.object(self.sp,"fall_vorbereiten") as bauen:
            self.assertEqual(self.api("POST","/api/fall",{"standort":"hof","szenario":"ist","modus":"les"})[0],403)
            self.assertEqual(self.api("POST","/api/fall/formular",dict(q,rechnung={**q["rechnung"],"modus":"les"}))[0],400)
            bauen.assert_not_called()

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

    def test_metadaten_liefern_bestehende_vergleichszuordnung(self):
        self.job()
        self.schule()
        m = {"groessen": {"utci": "UTCI", "bio_mrt": "MRT", "tsurf": "Oberfläche"}, "zeiten": {"xy": [0]}}
        vorher = copy.deepcopy(m)
        with patch.object(self.server.ergebnisse, "meta", return_value=m):
            code, _, d = self.api("GET", "/api/ergebnis/meta?fall=alt")
        self.assertEqual(code, 200)
        self.assertEqual(d["entsprechungen"]["utci_av"], "utci")
        self.assertEqual(d["entsprechungen"]["bio_mrt_av"], "bio_mrt")
        self.assertIsNone(d["entsprechungen"]["bio_perct"])
        self.assertIsNone(d["entsprechungen"]["bio_utci_av"])
        self.assertNotIn("tsurf", d["entsprechungen"])  # Nicht freigegebene Gruppe.
        self.assertEqual(m, vorher)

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
        self.eigenes_szenario("hof", "plan")
        m = dict(p["unterricht"]["baumvorlagen"][0]["massnahme"], x=1012.5, y=2003.5)
        q = {"standort": "hof", "szenario": "plan", "massnahme": m}
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 200)
        q["massnahme"] = dict(m, hoehe=100)
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 403)
        q["massnahme"] = {"typ": "belag", "material": "beton", "kreis": [1015, 2005, 1]}
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 403)
        self.sp.massnahme("hof", "plan", {"typ": "belag", "material": "beton", "kreis": [1015, 2005, 1]})
        self.assertEqual(self.api("POST", "/api/szenario", {"standort": "hof", "name": "kopie", "kopie_von": "plan"})[0], 403)

    def test_freie_parameter_behalten_die_vorlagenauswahl(self):
        p = self.schule()
        p["unterricht"]["baumparameter_frei"] = True
        profile.Profile(self.pfad).speichern(self.d)
        self.eigenes_szenario("hof", "plan")
        t = p["unterricht"]["baumvorlagen"][0]
        m = dict(t["massnahme"], x=1012.5, y=2003.5, hoehe=15, vorlage=t["id"])
        q = {"standort": "hof", "szenario": "plan", "massnahme": m}
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 200)
        self.assertEqual(self.sp.szenario("hof", "plan")["massnahmen"][0]["hoehe"], 15)
        q["massnahme"] = dict(m, vorlage="nicht_freigegeben")
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 403)
        p["unterricht"]["baumparameter_frei"] = False
        profile.Profile(self.pfad).speichern(self.d)
        q["massnahme"] = m
        self.assertEqual(self.api("POST", "/api/massnahme", q)[0], 403)

    def test_freie_palm_parameter_geben_keine_andere_gattung_frei(self):
        p = self.schule()
        p["unterricht"]["baumparameter_frei"] = True
        p["unterricht"]["werkzeuge"].append("palm_baum")
        p["unterricht"]["baumvorlagen"] = [{"id": "linde", "name": "Tilia",
            "massnahme": {"typ": "palm_baum", "gattung": "Tilia"}}]
        profile.pruefe(self.d)
        m = {"typ": "palm_baum", "gattung": "Tilia", "vorlage": "linde", "hoehe": 15, "lai": 4}
        profile.massnahmen_pruefen(p, [m])
        for anders in (dict(m, gattung="Larix"), dict(m, vorlage="fremd"), dict(m, unbekannt=1)):
            with self.subTest(m=anders), self.assertRaises(profile.Verboten):
                profile.massnahmen_pruefen(p, [anders])
        # Bestehende, unveränderte Vorlagen bleiben ohne neue Metadaten zulässig.
        profile.massnahmen_pruefen(p, [{"typ": "palm_baum", "gattung": "Tilia"}])

    def test_import_prueft_inhalt_trotz_freigabe(self):
        p = self.schule();p["rechte"].append("importieren");profile.Profile(self.pfad).speichern(self.d)
        m = {"typ": "vegetation_zellen", "art": "baum", "hoehe": 15, "kreis": [1010, 2010, 1]}
        q = {"standort": "hof", "name": "import", "inhalt": {"massnahmen": [m]}}
        self.assertEqual(self.api("POST", "/api/szenario/import", q)[0], 403)
        self.assertNotIn("import", self.sp.szenarien("hof"))

    def test_gebaeudegestaltung_bleibt_erlaubt(self):
        self.schule();self.eigenes_szenario("hof", "plan")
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

    def test_laufkennzeichnung_an_fall_und_batch_api(self):
        self.job("neu")
        for route, methode in (("/api/fall", "fall_bauen"), ("/api/berechnen", "berechnen")):
            with patch.object(self.sp, methode, return_value={"fall": "neu"}) as bauen:
                code, _, _ = self.api("POST", route, {"standort": "hof", "szenario": "ist",
                                                      "zweck": "Neue Frage", "tags": ["neues-tag"]}, admin=True)
                self.assertEqual(code, 200)
                self.assertEqual(bauen.call_args.kwargs["tags"], ["neues-tag"])
                self.assertEqual(bauen.call_args.kwargs["zweck"], "Neue Frage")
        with patch.object(self.server.bt, "anlegen", return_value={"eintraege": []}) as anlegen:
            code, _, _ = self.api("POST", "/api/batch", {"name": "neu", "standort": "hof", "eintraege": [
                {"szenario": "ist", "zweck": "Neue Frage", "tags": ["neues-tag"], "einstellungen": {}}]}, admin=True)
            self.assertEqual(code, 200)
            self.assertEqual(anlegen.call_args.args[2][0]["tags"], ["neues-tag"])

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
        self.eigenes_szenario("fremd", "plan")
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
        self.job('altbatch_fall')
        with patch.object(self.server.bt, "_lesen", return_value={"standort":"hof","eintraege":[{"fall":"altbatch_fall","szenario":"ist"}]}), patch.object(self.server.bt, "starten", return_value={"name": "altbatch"}) as starten:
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
        self.assertTrue(self.api("GET", "/api/admin/katalog", admin=True)[2]["profilvorlagen"]["bachelor_modellieren_2026"]["darstellung"]["assistent"]["lernmodus"])
        self.assertIn(b"Admin", self.api("GET", "/")[2])
        self.assertEqual(self.api("GET", "/profile.js")[0], 200)
        self.assertEqual(self.api("GET", "/kartenwerte.js")[0], 200)
        self.assertEqual(self.api("GET", "/kartenfenster.js")[0], 200)
        code, h, _ = self.api("POST", "/api/admin/abmelden", {}, admin=True)
        self.assertEqual(code, 200)
        self.assertIn(b"Max-Age=0", h[b"set-cookie"])

    def test_vollstaendiger_katalog_und_aufgeloeste_werte(self):
        werte={"typ":82,"hoehe":13,"kronendurchmesser":4,"lai":3.64,"form":1}
        with patch.object(self.sp,"gattungen",return_value=[{"typ":82,"gattung":"Tilia"},{"typ":1,"gattung":"Abies"}]), \
             patch("klimacheck_core.palm_baum.aufgeloest",return_value=(werte,{"lai":"Baumbibliothek"})):
            code,_,d=self.api("GET","/api/admin/katalog",admin=True)
            self.assertEqual(code,200)
            self.assertEqual([v["name"] for v in d["baumkatalog"]],["Abies","Tilia"])
            self.assertEqual(d["baumkatalog"][0]["werte"],werte)
            self.assertFalse(d["baumkatalog"][0]["bibliothek"])
            self.assertTrue(d["baumkatalog"][1]["bibliothek"])
            self.assertEqual(d["baumkatalog"][1]["massnahme"],{"typ":"palm_baum","gattung":"Tilia"})
            self.assertEqual(d["baumnamen"]["Larix"],"Lärche")
            self.assertEqual(self.api("GET","/api/gattungen")[2][0]["lai_sommer"],3.64)

    def test_katalogausfall_laesst_gespeicherte_vorlagen_erhalten(self):
        with patch.object(self.sp,"gattungen",side_effect=RuntimeError("Testkatalog fehlt")):
            code,_,d=self.api("GET","/api/admin/katalog",admin=True)
        self.assertEqual(code,200)
        self.assertEqual(d["baumkatalog"],[])
        self.assertIn("Testkatalog fehlt",d["baumhinweis"])
        self.assertIn("werkzeuge",d)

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
          const aktivVorher=D.aktiv,bachelor='bachelor_modellieren_2026';delete D.profile[bachelor];
          $('profilvorlage').value=bachelor;await $('vorlageuebernehmen').onclick();
          if(aktuell!==bachelor||D.aktiv!==aktivVorher||D.profile[bachelor].unterricht.projekte.length)throw Error('Vorlage verändert Aktivierung oder Projektfreigabe');
          D.profile[bachelor].titel='Eigener Kurstitel';await $('vorlageuebernehmen').onclick();
          if(D.profile[bachelor].titel!=='Eigener Kurstitel')throw Error('Vorlagenübernahme überschreibt bestehendes Profil');
          zeigen(aktivVorher);
          $('admin-tab-profile').click();
          if($('admin-panel-profile').hidden||!$('admin-panel-simulationen').hidden)throw Error('Profil-Tab nicht sichtbar');
          const titelVorTabwechsel=$('titel').value;$('titel').value='Ungespeicherte Tabprobe';
          $('admin-tab-simulationen').click();$('admin-tab-profile').click();
          if($('titel').value!=='Ungespeicherte Tabprobe')throw Error('Tabwechsel verliert Eingabe');
          $('titel').value=titelVorTabwechsel;
          $('sub-profile-baeume').click();
          if($('subpanel-profile-baeume').hidden||!$('subpanel-profile-darstellung').hidden)throw Error('Baum-Untertab nicht aktiv');
          $('baumalle').checked=true;$('sub-profile-rechnung').click();$('sub-profile-baeume').click();
          if(!$('baumalle').checked)throw Error('Untertabwechsel verliert Eingabe');
          D.profile.eigene=klon(D.profile.unterricht);
          D.profile.eigene.unterricht.baumvorlagen=['RiekeBaum','ChristBaum'].map((name,i)=>({id:'eigen_'+i,name,massnahme:{typ:'baum',hoehe:18+i,kronenansatz:3,kronenradius:4,dichte:'mittel'}}));
          $('profil').value='unterricht';$('profil').dispatchEvent(new Event('change'));
          const namen=[...$('baumkatalog').querySelectorAll('[data-baumwahl]')].map(c=>c._vorlage.name);
          if(namen.slice(-2).join(',')!=='ChristBaum,RiekeBaum')throw Error('Eigene benannte Bäume nicht am Ende');
          const abies=[...$('baumkatalog').querySelectorAll('[data-baumwahl]')].find(c=>c._vorlage.massnahme.gattung==='Tilia');
          if(!abies||abies.checked)throw Error('Baumkatalog nicht zur Auswahl vorhanden');abies.click();
          $('baumalle').click();
          if(abies.disabled)throw Error('Freie Parameter sperren die Baumauswahl');
          einsammeln();
          if(!D.profile.unterricht.unterricht.baumparameter_frei||D.profile.unterricht.unterricht.baumvorlagen.length!==2)throw Error('Freie Parameter haben die Auswahl erweitert');
          if(!abies.parentElement.textContent.includes('Bibliothekswerte'))throw Error('Bibliothekskennzeichnung fehlt');
          if(getComputedStyle(abies.parentElement.querySelector('b')).color!=='rgb(27, 107, 66)')throw Error('Bibliotheksfarbe fehlt');
          if(!$('wahl_werkzeuge').querySelector('[data-wert="palm_baum"]').checked)throw Error('Passendes Werkzeug nicht freigegeben');
          $('baumsuche').value='tILia';$('baumsuche').dispatchEvent(new Event('input'));
          if(abies.parentElement.hidden)throw Error('Katalogsuche findet Gattung nicht');
          $('baumsuche').value='';$('baumsuche').dispatchEvent(new Event('input'));
          $('neuekennung').value='klasse_test';$('kopieren').click();
          if(!D.profile.klasse_test||$('profil').value!=='klasse_test')throw Error('Kopierknopf hat kein Profil angelegt: '+$('meldung').textContent);
          $('speichern').click();
          let gespeichert=false;for(let i=0;i<50;i++){
            const stand=await api('/api/admin/profile');if(stand.konfiguration.profile.klasse_test){gespeichert=true;break}
            await new Promise(r=>setTimeout(r,20));
          }
          if(!gespeichert)throw Error('Profilkopie nicht gespeichert: '+$('meldung').textContent);
          await laden();if(!D.profile.klasse_test)throw Error('Profilkopie nach Neuladen verschwunden');
          if(!D.profile.klasse_test.unterricht.baumvorlagen.some(t=>t.massnahme.gattung==='Tilia'&&Object.keys(t.massnahme).length===2))throw Error('Auswahl nicht als vorhandene Gattung gespeichert');
          if(!D.profile.klasse_test.unterricht.baumvorlagen.some(t=>t.id==='laubbaum'))throw Error('Eigene Vorlage beim Speichern verloren');
          if(!D.profile.klasse_test.unterricht.baumparameter_frei)throw Error('Anpassbarkeit nicht gespeichert');
          $('profil').value='unterricht';$('profil').dispatchEvent(new Event('change'));
          if(!$('baumalle').checked||$('baumkatalogalle').checked||abies.disabled)throw Error('Auswahl und Anpassbarkeit nach Neuladen falsch');
          const aktivesProfil=D.aktiv;
          $('neuekennung').value='';$('kopieren').click();
          if(!D.profile.unterricht_kopie||$('profil').value!=='unterricht_kopie')throw Error('Kopieren ohne Kennung funktioniert nicht: '+$('meldung').textContent);
          if(D.aktiv!==aktivesProfil)throw Error('Kopieren hat das aktive Profil geändert');
          if(!$('kopiestatus').textContent.includes('Speichern'))throw Error('Speicherhinweis fehlt');
          $('profil').value='unterricht';$('profil').dispatchEvent(new Event('change'));$('kopieren').click();
          if(!D.profile.unterricht_kopie_2)throw Error('Freie Kennung bei wiederholtem Kopieren fehlt');
          $('profil').value='unterricht';$('profil').dispatchEvent(new Event('change'));
          $('baumalle').checked=false;
          $('wahl_werkzeuge').querySelector('[data-wert="gebaeude"]').checked=false;
          $('sub-profile-assistent').click();$('assistent-eigen').click();
          $('assistent-titel').value='Unser Schattenlabor';$('assistent-einleitung').value='Untersucht unseren Hof.';
          document.querySelector('[data-assistent-baustein="wetter"] input[type="checkbox"]').checked=false;
          document.querySelector('[data-assistent-titel="modell"]').value='Unser Hof';
          document.querySelector('[data-assistent-text="modell"]').value='Wo wäre ein Baum hilfreich?';
          document.querySelector('[data-assistent-grafik="modell"]').value='baum';
          document.querySelector('[data-assistent-feld="tag"]').value='Unser Messtag';
          document.querySelector('[data-assistent-feld="t_min"]').value='Wie kühl wird es?';
          document.querySelector('[data-assistent-baustein="rechnung"] button').click();
          document.querySelector('[data-assistent-baustein="rechnung"] button').click();
          $('aktiv').value='unterricht';einsammeln();
          const d=await api('/api/admin/profile',{konfiguration:D,revision});
          if(d.konfiguration.aktiv!=='unterricht'||d.konfiguration.profile.unterricht.unterricht.werkzeuge.includes('gebaeude'))throw Error('Formular nicht gespeichert');
          const a=d.konfiguration.profile.unterricht.darstellung.assistent;
          if(a.titel!=='Unser Schattenlabor'||a.schritte[1].baustein!=='rechnung'||a.schritte.some(s=>s.baustein==='wetter')||a.beschriftungen.tag!=='Unser Messtag')throw Error('Eigener Assistent nicht gespeichert');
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
          if(!$('part').options[0].textContent.startsWith('Lärche (Larix)'))throw Error('Deutscher Name fehlt');
          if(getComputedStyle($('profilname')).fontSize!==getComputedStyle(document.querySelector('.top h1')).fontSize||getComputedStyle($('profilname')).fontWeight!=='400')throw Error('Profiltypografie falsch');
          werkzeugWahl('p3d');
          if(!$('baumvorlage').selectedOptions[0].textContent.includes('Bibliothekswerte'))throw Error('Kennzeichnung in Auswahlbox fehlt');
          if(getComputedStyle($('baumvorlage')).color!=='rgb(27, 107, 66)')throw Error('Farbe in Auswahlbox fehlt');
          const palm=KCProfil.baum({typ:'palm_baum',x:1012,y:2003,gattung:'Default'});if(palm.gattung!=='Tilia'||Object.keys(palm).some(k=>k==='hoehe'||k==='lai'))throw Error('Katalogvorlage wurde durch eigene Parameter ersetzt');
          const stand=await api('/api/profil');stand.profil.unterricht.baumparameter_frei=true;KCProfil._setzen(stand);
          werkzeugWahl('p3d');
          if($('baumvorlage').options.length!==1||!$('part').closest('label').classList.contains('profil-weg'))throw Error('Freie Parameter öffnen weitere Gattungen');
          if(!document.querySelector('.werkzeugfeld[data-fuer="p3d"]').classList.contains('an'))throw Error('PALM-Parameter nicht bearbeitbar');
          $('ph').value='15';$('pk').value='6';$('pl').value='4';
          const angepasst=KCProfil.baum({typ:'palm_baum',x:1012,y:2003,gattung:'Larix',hoehe:+$('ph').value,kronendurchmesser:+$('pk').value,lai:+$('pl').value});
          if(angepasst.gattung!=='Tilia'||angepasst.hoehe!==15||angepasst.lai!==4)throw Error('PALM-Anpassung oder Vorlagenauswahl falsch');
          werkzeugWahl('baum');if($('bh').value!=='12')throw Error('Vorlagenwerte nicht vorbelegt');
          $('bh').value='16';const frei=KCProfil.baum({typ:'baum',x:1012,y:2003,hoehe:+$('bh').value,kronenansatz:+$('ba').value,kronenradius:+$('br').value,dichte:$('bd').value});
          if(frei.hoehe!==16||frei.vorlage!=='laubbaum')throw Error('Parameterbaum nicht anpassbar');
          stand.profil.unterricht.baumvorlagen.unshift({id:'rieke',name:'RiekeBaum',massnahme:{typ:'baum',hoehe:14,kronenansatz:3,kronenradius:4,dichte:'mittel'}});werkzeugWahl('baum');
          if($('baumvorlage').options[1].textContent!=='RiekeBaum')throw Error('Eigener Baum in Auswahl nicht am Ende');
          document.querySelector('[data-s="s_rechnen"]').click();await rezepteLaden();rezeptAuswahlAktualisieren();
          if(!$('rezeptauswahl').textContent.includes('Aktuelle Auswahl')||!$('rezeptauswahl').textContent.includes(Z.szenario))throw Error('Aktuelle Rezeptauswahl leer');
          if(getComputedStyle($('rezeptstart')).display!=='none'||!$('rezeptansicht').hidden||!$('modellexport').hidden)throw Error('Leere Rezeptaktionen sichtbar');
          await $('rezeptneu').onclick();
          if(!rezeptPlan||!$('rezeptinhalt').textContent.includes('rechnung')||$('rezeptansicht').hidden)throw Error('Rezept wurde nicht sichtbar erstellt: '+$('status').textContent);
          if(getComputedStyle($('rezeptstart')).display==='none'||$('rechnen').disabled)throw Error('Bauaktion nach Vorbereitung fehlt');
          if(!$('modellexport').hidden)throw Error('Ungebauter Fall bietet leere Exporte an');
          const fall=rezeptPlan.fall,hash=rezeptPlan.sha256;
          const download=await fetch($('rezeptdownload').href),inhalt=await download.json();
          if(!download.ok||inhalt.fall!==fall||inhalt.projekt.szenario!==Z.szenario)throw Error('Rezeptdownload enthält falschen Fall');
          $('rezeptwahl').value='';await $('rezeptwahl').onchange();
          if(rezeptPlan||!$('rezeptansicht').hidden)throw Error('Leere Auswahl zeigt alte Details');
          $('rezeptwahl').value=fall;await $('rezeptwahl').onchange();
          if(rezeptPlan?.sha256!==hash)throw Error('Gespeichertes Rezept nicht erneut auswählbar');
          const vorlage=rezeptPlan;await fallFormularOeffnen(vorlage);
          let ff=document.getElementById('fallformular');if(!ff?.open)throw Error('Fallformular nicht geöffnet: '+$('status').textContent);
          if(ff.matches(':modal')||!ff.classList.contains('ff-schwebend')||!ff.querySelector('#ff-minimieren'))throw Error('Normaler Assistent noch modal oder nicht verschiebbar');
          if(ff.querySelector('h2').textContent!=='Unser Schattenlabor'||!ff.querySelector('[data-fallfeld="tag"]').parentElement.textContent.includes('Unser Messtag'))throw Error('Eigene Beschriftungen fehlen');
          if(!ff.querySelector('[data-fallfeld="t_min"]').parentElement.textContent.includes('Wie kühl wird es? (°C)'))throw Error('Einheit bei eigener Beschriftung verloren');
          const abfolge=[...ff.querySelectorAll('[role="tab"]')].filter(b=>!b.hidden).map(b=>b.id);
          if(abfolge.join(',')!=='ff-tab-ueberblick,ff-tab-rechnung,ff-tab-modell,ff-tab-pruefen')throw Error('Eigene Schrittfolge nicht umgesetzt');
          if(!ff.querySelector('#ff-panel-modell').textContent.includes('Wo wäre ein Baum hilfreich?')||!ff.querySelector('#ff-panel-modell img[src="/groessen/baum.svg"]'))throw Error('Eigener Auftrag oder Grafik fehlt');
          if(ff.querySelectorAll('[role="tab"]').length!==5||ff.querySelectorAll('[data-ablauf]').length!==3)throw Error('Drei Einstiege oder Falltabs fehlen');
          ff.querySelector('[data-ablauf="wissenschaft"]').click();ff.querySelector('#ff-tab-rechnung').click();
          if(!ff.querySelector('[data-fallfeld="puffer"]').disabled||!ff.querySelector('[data-fallfeld="utc_versatz"]').disabled)throw Error('Wissenschaftsansicht hebt Profilgrenzen auf');
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-zweck').value='GUI-Fragestellung';
          ff.querySelector('#ff-tab-ueberblick').click();ff.querySelector('[data-ablauf="entdecken"]').click();
          if(!ff.querySelector('#ff-tab-wetter').hidden||!ff.querySelector('#ff-tab-rechnung').hidden||!ff.querySelector('#ff-szenario').disabled)throw Error('Entdecken zeigt zu viele Einstellungen');
          ff.querySelector('[data-ablauf="unterricht"]').click();if(ff.querySelector('#ff-tab-rechnung').hidden)throw Error('Unterrichtsweg nicht wiederhergestellt');
          ff.querySelector('#ff-tab-pruefen').click();if(ff.querySelector('#ff-zweck').value!=='GUI-Fragestellung')throw Error('Tabwechsel verliert Eingabe');
          ff.querySelector('#ff-speichern').click();
          for(let i=0;i<100&&document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          if(document.getElementById('fallformular'))throw Error('GUI-Speichern fehlgeschlagen: '+ff.querySelector('.ff-status').textContent);
          if(rezeptPlan.fall===vorlage.fall||rezeptPlan.rezept.laufkennzeichnung.zweck!=='GUI-Fragestellung')throw Error('GUI hat keine neue Fassung gespeichert');
          const unveraendert=await api('/api/fall/rezept?fall='+vorlage.fall);if(unveraendert.sha256!==vorlage.sha256)throw Error('Vorlage verändert');
          await fallKartenAktion('baum');if(Z.szenario==='ist'||werkzeug!=='baum')throw Error('Geführte Baumaktion legt keine eigene Idee an');
          document.querySelector('[data-s="s_rechnen"]').click();
          if(document.querySelector('[data-s="s_rechnen"]').textContent!=='Simulation')throw Error('Reiter nicht umbenannt');
          if($('reiter').firstElementChild!==$('falleinstellen'))throw Error('Assistent nicht als erster Reiter im Bedienfenster');
          if(!$('s_rechnen').contains($('s_protokoll'))||document.querySelector('#reiter [data-s="s_protokoll"]'))throw Error('Logs noch als Hauptreiter');
          if(!$('simulation-logs').classList.contains('profil-weg'))throw Error('Logs ohne Diagnosefreigabe sichtbar');
          await post('/api/admin/anmelden',{passwort:'nur_test'});KCProfil._setzen(await api('/api/profil'));KCProfil.anwenden();
          $('simulation-logs').click();if($('s_protokoll').hidden||!$('simulation-planung').hidden)throw Error('Log-Untertab nicht bedienbar');
          $('simulation-planen').click();if(!$('s_protokoll').hidden||$('simulation-planung').hidden)throw Error('Planung nach Logs nicht wiederhergestellt');
          await lernprofileLaden();if($('lernprofilbox').hidden)throw Error('Admin-Lernpfadvorschau fehlt');
          const vorVorschau=await api('/api/admin/profile'),profilVorVorschau=KCProfil.aktuell().profil;
          $('lernprofil').value='bachelor_modellieren_2026';await fallFormularOeffnen();
          const preview=document.getElementById('fallformular');if(preview.dataset.vorschau!=='true'||preview.matches(':modal')||!preview.querySelector('.ff-vorschauhinweis'))throw Error('Kursvorschau nicht schwebend oder nicht gekennzeichnet');
          preview.querySelector('nav button:nth-child(3)').click();if(preview.querySelector('#ff-aktion-baum')||preview.querySelector('#ff-aktion-rechteck'))throw Error('Vorschau erlaubt Kartenänderungen');
          if(KCProfil.aktuell().profil!==profilVorVorschau||(await api('/api/admin/profile')).revision!==vorVorschau.revision)throw Error('Vorschau verändert Profilkonfiguration');
          preview.querySelector('#ff-schliessen').click();$('lernprofil').value='';
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        kind_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          if(!Z)throw Error('Beispielhof fehlt');await faelleLaden(false);
          if(!document.body.classList.contains('kc-entdecken'))throw Error('Entdecken nicht vorbelegt');
          document.querySelector('[data-s="s_rechnen"]').click();$('falleinstellen').click();
          for(let i=0;i<100&&!document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          let einstieg=document.getElementById('fallformular');if(!einstieg?.open)throw Error('Entdecken öffnet kein eigenes Fenster');
          if(einstieg.querySelectorAll('[data-ablauf]').length!==1)throw Error('Profil bietet andere Abläufe an');
          if($('falleinstellen').textContent.includes('Klasse'))throw Error('Alterszusatz noch im Einstieg');
          einstieg.querySelector('#ff-aktion-baum').click();
          for(let i=0;i<100&&(Z.szenario==='ist'||werkzeug!=='baum'||einstieg.querySelector('#ff-szenario').value!==Z.szenario);i++)await new Promise(r=>setTimeout(r,20));
          if(Z.szenario==='ist'||werkzeug!=='baum')throw Error('Eigene Hofidee fehlt');
          if(document.getElementById('fallformular')!==einstieg||!einstieg.open||einstieg.querySelector('#ff-szenario').value!==Z.szenario)throw Error('Kartenaktion schließt Assistenten oder verliert neues Szenario');
          await fallFormularOeffnen();const ff=document.getElementById('fallformular');if(!ff?.open)throw Error('Idee nicht vorbereitbar');
          if(!ff.querySelector('#ff-tab-wetter').hidden||!ff.querySelector('#ff-tab-rechnung').hidden)throw Error('Rechentechnik bei Kindern sichtbar');
          if(ff.querySelector('[data-fallfeld="modus"] option[value="les"]')||document.querySelector('#modus option[value="les"]'))throw Error('LES in Entdecken vorhanden');
          if(!ff.querySelector('[data-fallfeld="tag"]').disabled||!ff.querySelector('#ff-szenario').disabled)throw Error('Lehrvorgaben nicht fest');
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-speichern').click();
          for(let i=0;i<100&&document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          if(document.getElementById('fallformular'))throw Error('Idee speichern: '+ff.querySelector('.ff-status').textContent);
          if(rezeptPlan?.rezept.notizen.arbeitsablauf!=='entdecken')throw Error('Falscher gespeicherter Ablauf');
          if(rezeptPlan.rezept.rechnung.modus!=='oberflaeche')throw Error('Entdecken speichert lange LES');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        kurs_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          if(!Z)throw Error('Beispielort fehlt');
          const profil=KCProfil.aktuell().profil;if(!profil.darstellung.assistent.lernmodus)throw Error('Kursprofil fehlt');
          await lernprofileLaden();if(!$('lernprofilbox').hidden)throw Error('Admin-Vorschau für normalen Kurszugang sichtbar');
          if(getComputedStyle($('falleinstellen')).display==='none')throw Error('Assistent für Lernzugang ohne Rechenrechte versteckt');$('falleinstellen').click();
          for(let i=0;i<100&&!document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));const ff=document.getElementById('fallformular');
          if(!ff?.open||!ff.dataset.lernpfad||ff.matches(':modal'))throw Error('Lernpfad nicht schwebend');
          if(ff.querySelectorAll('nav button').length!==5||ff.querySelector('#ff-speichern'))throw Error('Lernpfad zeigt Fallbau statt Aufträge');
          let klicks=0;const extern=document.createElement('button');extern.textContent='Karte bedienen';extern.onclick=()=>klicks++;document.body.append(extern);extern.click();
          if(klicks!==1||extern.inert||document.body.inert)throw Error('Hintergrund nicht bedienbar');
          const notiz=ff.querySelector('#ff-lernnotiz');notiz.value='Asphalt-Hotspot; LST ist keine Lufttemperatur';notiz.dispatchEvent(new Event('input'));
          ff.querySelector('#ff-erledigt').click();ff.querySelector('#ff-aktion-ansehen').click();
          if(document.getElementById('fallformular')!==ff||!ff.open)throw Error('Kartenaktion verliert Lernpfad');
          if(ff.querySelector('#ff-fortschritt').textContent!=='1 von 5 Aufträgen selbst geprüft')throw Error('Fortschritt fehlt');
          ff.querySelector('nav button:nth-child(3)').click();
          if(!ff.querySelector('#ff-aktion-baum')||!ff.querySelector('#ff-aktion-rechteck'))throw Error('Maßnahmenaktionen fehlen');
          ff.querySelector('#ff-aktion-baum').click();for(let i=0;i<100&&werkzeug!=='baum';i++)await new Promise(r=>setTimeout(r,20));
          if(werkzeug!=='baum'||!ff.open)throw Error('Digitalisieren verliert Orientierung');
          ff.querySelector('nav button:nth-child(4)').click();ff.querySelector('#ff-aktion-vergleichen').click();await new Promise(r=>setTimeout(r,10));
          if(!ff.querySelector('#ff-aktionshinweis').textContent.includes('Noch kein Ist-/Maßnahmenpaar'))throw Error('Fehlende Ergebnisse nicht ehrlich angezeigt');
          ff.querySelector('#ff-minimieren').click();if(!ff.querySelector('.ff-lerninhalt').hidden)throw Error('Verkleinern fehlt');
          await fallFormularOeffnen();if(document.getElementById('fallformular')!==ff||ff.querySelector('.ff-lerninhalt').hidden)throw Error('Erneuter Einstieg verliert Lernpfad');
          ff.querySelector('nav button').click();if(ff.querySelector('#ff-lernnotiz').value!==notiz.value||!ff.querySelector('#ff-erledigt').checked)throw Error('Notiz oder Fortschritt verloren');
          const kopf=ff.querySelector('.ff-kopf'),r=kopf.getBoundingClientRect();kopf.setPointerCapture=()=>{};
          kopf.dispatchEvent(new PointerEvent('pointerdown',{button:0,pointerId:1,clientX:r.x+5,clientY:r.y+5}));
          kopf.dispatchEvent(new PointerEvent('pointermove',{pointerId:1,clientX:r.x+25,clientY:r.y+25}));kopf.dispatchEvent(new PointerEvent('pointerup',{pointerId:1}));
          if(!ff.style.left)throw Error('Lernpfad nicht verschiebbar');
          let exporttext='';const erzeugen=URL.createObjectURL;URL.createObjectURL=b=>{b.text().then(t=>exporttext=t);return erzeugen(b)};
          ff.querySelector('#ff-lernnotiz-download').click();await new Promise(r=>setTimeout(r,20));
          if(!exporttext.includes(notiz.value)||!exporttext.includes('kein Simulations- oder Validierungsnachweis'))throw Error('Lernnotiz exportiert falschen Inhalt');
          ff.querySelector('#ff-schliessen').click();await fallFormularOeffnen();
          const neu=document.getElementById('fallformular');if(neu.querySelector('#ff-lernnotiz').value!==notiz.value)throw Error('Wiederöffnen verliert Notiz');
          const projekt=Z.standort;Z.standort='anderes_projekt';neu.querySelector('#ff-aktion-ansehen').click();await new Promise(r=>setTimeout(r,10));
          if(!neu.querySelector('#ff-aktionshinweis').textContent.includes('Projekt wurde gewechselt'))throw Error('Alte Aufgabe wirkt unbemerkt auf neues Projekt');Z.standort=projekt;
          const cfg=profil.darstellung.assistent,editor=KCFallformular.editor(document.createElement('div'),cfg),zurueck=editor.lesen();
          if(!zurueck.lernmodus||JSON.stringify(zurueck.schritte)!==JSON.stringify(cfg.schritte.map(s=>({baustein:s.baustein,titel:s.titel,text:s.text,grafik:s.grafik,abschluss:s.abschluss,aktionen:s.aktionen}))))throw Error('Admineditor verliert Kursaufträge');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        vorschau_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));if(!Z)throw Error('Vorschauort fehlt');
          await post('/api/admin/anmelden',{passwort:'nur_test'});KCProfil._setzen(await api('/api/profil'));KCProfil.anwenden();
          if(KCProfil.aktuell().profil.darstellung.assistent)throw Error('Prüfung braucht ein anderes zugewiesenes Profil');
          const vorher=await api('/api/admin/profile');fallWegeEinrichten();
          for(let i=0;i<100&&!document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          const ff=document.getElementById('fallformular');if(!ff?.open||ff.dataset.vorschau!=='true'||ff.matches(':modal'))throw Error('Direktlink öffnet kein schwebendes Vorschaufenster');
          if(document.getElementById('s_rechnen').classList.contains('weg'))throw Error('Vorschau öffnet nicht Simulation');
          if($('lernprofil').value!=='bachelor_modellieren_2026'||!ff.textContent.includes('Admin-Vorschau'))throw Error('Falscher Vorschaupfad');
          if((await api('/api/admin/profile')).revision!==vorher.revision)throw Error('Direktvorschau verändert Profile');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        # Testseiten nur auf dieser kurzlebigen, lokal gebundenen Instanz.
        async def admin_seite():
            return HTMLResponse((self.server.STATIC / "admin.html").read_text().replace("</body>", admin_test + "</body>"))
        async def main_seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", main_test + "</body>"))
        async def kind_seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", kind_test + "</body>"))
        async def kurs_seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", kurs_test + "</body>"))
        async def vorschau_seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", vorschau_test + "</body>"))
        self.server.app.add_api_route("/__test_admin", admin_seite)
        self.server.app.add_api_route("/__test_main", main_seite)
        self.server.app.add_api_route("/__test_entdecken", kind_seite)
        self.server.app.add_api_route("/__test_kurs", kurs_seite)
        self.server.app.add_api_route("/__test_vorschau", vorschau_seite)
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
            with patch.object(self.sp, "gattungen", return_value=[{"typ":82,"gattung":"Tilia","hoehe_m":12,"kronendurchmesser_m":3,"form":3,"lai_sommer":4,"projektwerte":True},{"typ":44,"gattung":"Larix","hoehe_m":12,"kronendurchmesser_m":3,"form":3,"lai_sommer":4,"projektwerte":False}]), \
                 patch("klimacheck_core.palm_baum.aufgeloest", return_value=({"typ":1,"hoehe":12,"kronendurchmesser":3,"lai":4,"form":3}, {"lai":"Testbibliothek"})):
                for seite in ("admin", "main", "entdecken", "kurs", "vorschau"):
                    if seite == "entdecken":
                        konfig = profile.Profile(self.pfad).lesen()
                        konfig["aktiv"] = "entdecken"
                        konfig["profile"]["entdecken"]["unterricht"]["projekte"] = ["hof"]
                        profile.Profile(self.pfad).speichern(konfig)
                    if seite == "kurs":
                        konfig = profile.Profile(self.pfad).lesen()
                        konfig["aktiv"] = "bachelor_modellieren_2026"
                        konfig["profile"][konfig["aktiv"]]["unterricht"]["projekte"] = ["hof"]
                        profile.Profile(self.pfad).speichern(konfig)
                    if seite == "vorschau":
                        konfig = profile.Profile(self.pfad).lesen()
                        konfig["aktiv"] = "offen"
                        profile.Profile(self.pfad).speichern(konfig)
                    r = subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
                                        "--disable-component-update", "--disable-sync", "--no-first-run", "--no-default-browser-check",
                                        f"--user-data-dir={self.r / ('chrome_' + seite)}", "--dump-dom", "--virtual-time-budget=5000",
                                        f"http://127.0.0.1:{port}/__test_{seite}"+("#lernprofil=bachelor_modellieren_2026" if seite=="vorschau" else "")], capture_output=True, text=True, timeout=25)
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
    def test_bachelorkurs_ohne_laufstart_und_ohne_projektfreigabe(self):
        d = profile.pruefe(json.loads(profile.VORLAGE.read_text()))
        p = d["profile"]["bachelor_modellieren_2026"]
        self.assertEqual(p["unterricht"]["projekte"], [])
        self.assertEqual(profile.rechenwerte(p)["modus"], "oberflaeche")
        self.assertEqual(p["rechnung"]["veraenderbar"], [])
        self.assertFalse(profile.hat(p, "rechnen"))
        self.assertFalse(profile.hat(p, "batch"))
        a = p["darstellung"]["assistent"]
        self.assertTrue(a["lernmodus"])
        self.assertEqual(len(a["schritte"]), 5)
        for s in a["schritte"]:
            self.assertTrue(s["abschluss"])
        for wert in ("true", 1, None):
            b = copy.deepcopy(a)
            b["lernmodus"] = wert
            with self.assertRaises(ValueError):profile.assistent_pruefen(b)
        for feld, wert in (("abschluss", ""), ("aktionen", ["starten"]), ("aktionen", None), ("aktionen", ["baum", "baum"])):
            b = copy.deepcopy(a)
            b["schritte"][0][feld] = wert
            with self.assertRaises(ValueError):profile.assistent_pruefen(b)

    def test_assistentenbaukasten_prueft_module_texte_und_beschriftungen(self):
        d=json.loads(profile.VORLAGE.read_text())
        a={"titel":"Unser Lernpfad","einleitung":"Aufgabe", "schritte":[{"baustein":k,"titel":k,"text":"","grafik":"baum"} for k in ("ueberblick","rechnung","modell","pruefen")],"beschriftungen":{"tag":"Messtag"}}
        d["profile"]["unterricht"]["darstellung"]["assistent"]=a
        profile.pruefe(d)
        for fehler in (dict(a,schritte=[]),dict(a,beschriftungen={"palmrun":"Start"}),dict(a,titel=""),dict(a,schritte=a["schritte"]+a["schritte"][:1])):
            d["profile"]["unterricht"]["darstellung"]["assistent"]=fehler
            with self.assertRaises(ValueError):profile.pruefe(d)

    def test_alte_profile_und_optionale_parameterfreigabe(self):
        d = json.loads(profile.VORLAGE.read_text())
        self.assertEqual(profile.pruefe(d), d)
        d["profile"]["offen"]["unterricht"]["baumparameter_frei"] = True
        self.assertTrue(profile.offen(profile.pruefe(d)["profile"]["offen"]))
        for ungueltig in (None, "true", 1):
            d["profile"]["offen"]["unterricht"]["baumparameter_frei"] = ungueltig
            with self.subTest(wert=ungueltig), self.assertRaises(ValueError):
                profile.pruefe(d)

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
