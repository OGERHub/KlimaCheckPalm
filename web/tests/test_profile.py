"""Unterrichtsprofile gegen echte ASGI-Anfragen; Daten und Jobs ausschließlich künstlich.

Kein PALM-Aufruf, keine laufende Serverinstanz, keine fremden Projektverzeichnisse.
"""
import asyncio
import copy
import hashlib
import importlib
import html
import json
import os
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZipFile

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
from klimacheck_web import profile
from klimacheck_web.speicher import Konfig, Speicher
from klimacheck_web import warteschlange as ws
from klimacheck_web.batch import fall_konfig
from klimacheck_core.meldungen import Meldung
from klimacheck_core.ressourcen import prozesskennung
from klimacheck_core.standort import Standort

# Härtung 13.12.2026: kein Klartext-Adminpasswort mehr; Tests melden sich mit „nur_test“ gegen diesen Hash an.
from klimacheck_web import zugaenge as _za  # noqa: E402
ADMIN_HASH = _za.passwort_hash("nur_test")
STARTGEHEIMNISSE = {"KC_ADMIN_PASSWORT_HASH": ADMIN_HASH, "KC_SITZUNG_SCHLUESSEL": "t" * 40}


def _formularrechnung(r):
    """Rechnung einer Vorlage, wie das Formular sie sendet: ohne die serverseitige Wind-/Pufferregel (W2/W3) und
    ohne die entfallene Pufferstufe (W3, Nachtrag B1, creu 23.12.2026)."""
    return {k: v for k, v in r.items() if k not in ("stufe", "richtung_regel", "puffer_regel")}


def speicher(r):
    k = Konfig(pakete=r / "pakete", szenarien=r / "szenarien", jobs=r / "jobs", palm_arbeit=r,
               pmeteo_venv=r / "kein_pmeteo", palmrun_optionen="-X 1", python=sys.executable,
               protokoll=r / "web.jsonl", batches=r / "batches", daten=r, palmrun="/bin/true")
    def laden(_):
        from web.tests.test_web import HOF_STAMMSTELLEN, stammzellen_oeffnen
        return stammzellen_oeffnen(Standort("hof", 50, 7, 25832, 1000, 2000, 1, np.zeros((20, 30)),
                                            np.full((20, 30), 4), np.full((20, 30), 3)), HOF_STAMMSTELLEN), {"name": "Hof"}
    for sid in ("hof", "fremd"):
        p = k.pakete / sid / "paket.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"name": sid, "spalten": 30, "zeilen": 20, "zeitzone": "Europe/Berlin"}))
    s = Speicher(k, lader=laden)
    s.aktive_laeufe = lambda *a, **kw: []
    s.lauf_status = lambda *a, **kw: {"zustand": "gebaut"}
    return s


async def asgi(app, methode, url, daten=None, cookie=None, headers=None, content_type="application/json"):
    u = urlsplit(url)
    body = daten if isinstance(daten, bytes) else (json.dumps(daten).encode() if daten is not None else b"")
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


async def asgi_getaktet(app, methode, url, daten=None, cookie=None, headers=None,
                      content_type="application/json"):
    """ASGI-Test mit echten Threads und unverändertem Zeitlimit aus asgi().

    In der eingeschränkten Testumgebung wird die Rückgabe eines Threads ohne weitere
    Ereignisse nicht rechtzeitig zugestellt. Der kurze Takt hält nur die Testschleife
    aktiv; kein Endpunkt, Threadaufruf oder Middleware-Schritt wird ersetzt.
    """
    aufgabe = asyncio.create_task(asgi(app, methode, url, daten, cookie, headers, content_type))
    try:
        while not aufgabe.done():
            await asyncio.sleep(0.02)
        return await aufgabe
    finally:
        if not aufgabe.done():
            aufgabe.cancel()
            try:
                await aufgabe
            except asyncio.CancelledError:
                pass



# POST /api/fall/vorbereiten entfällt (Auftrag „Ein Formular“ Teil 2, creu 25.12.2026): dieselben Werte gehen als
# Rechnung an POST /api/fall/formular; Projekt, Wetter und Kennzeichnung stehen dort oben
_OBEN = ("standort", "szenario", "antrieb", "antrieb_reihe", "zweck", "tags", "richtung_fest")


def formular_koerper(werte, ablauf="wissenschaft"):
    return {**{k: v for k, v in werte.items() if k in _OBEN},
            "rechnung": {k: v for k, v in werte.items() if k not in _OBEN}, "ablauf": ablauf}

class ProfilAPI(unittest.TestCase):
    def test_schattendach_speichern_neu_laden_und_fall_bauen(self):
        from netCDF4 import Dataset
        from klimacheck_core.modellexport import domain_laden
        from klimacheck_core.standort import lade_paket, schreibe_paket

        standort, _ = self.sp.standort('hof')
        schreibe_paket(standort, self.sp.paket_ordner('hof'))
        code, _, d = self.api('POST', '/api/szenario', {'standort': 'hof', 'name': 'dach'}, admin=True)
        self.assertEqual(code, 200, d)
        ziel = {'standort': 'hof', 'szenario': 'dach'}
        m = {'typ': 'schattendach', 'rechteck': [1002, 2002, 1006, 2006], 'unterkante': 3.2, 'dach': 0}
        code, _, d = self.api('POST', '/api/massnahme', {**ziel, 'massnahme': m}, admin=True)
        self.assertEqual(code, 200, d)
        self.assertEqual(np.count_nonzero(d['schattendach_unterkante']), 16)
        np.testing.assert_array_equal(d['boden_code'], standort.boden_code)
        # Neue Speicherinstanz mit tatsächlichem Paketlader: keine vorberechnete Szene übernehmen.
        self.sp = Speicher(self.sp.k, lader=lambda p: (lade_paket(p), json.loads((p/'paket.json').read_text())))
        self.server.sp = self.sp
        code, _, erneut = self.api('GET', '/api/zustand?standort=hof&szenario=dach', admin=True)
        self.assertEqual(code, 200, erneut)
        self.assertEqual(erneut['massnahmen'][0]['unterkante'], 3.2)
        self.assertEqual(erneut['schattendach_unterkante'], d['schattendach_unterkante'])
        code, _, plan = self.api('POST', '/api/fall/formular', {
            **ziel, 'ablauf': 'wissenschaft', 'rechnung': {'modus': 'oberflaeche', 'palm': {'dz_m': 2}}}, admin=True)
        self.assertEqual(code, 200, plan)
        code, _, bau = self.api('POST', '/api/fall/ausfuehren', {
            'fall': plan['fall'], 'sha256': plan['sha256'], 'starten': False}, admin=True)
        self.assertEqual(code, 200, bau)
        job = self.sp.k.jobs / plan['fall']
        protokoll = json.loads((job/f"{plan['fall']}_fall.json").read_text())
        hinweise = {m['code']: m['params'] for m in protokoll['palm_anpassungen']}
        self.assertEqual(hinweise['msg.case_build.shade_roof_layers'], {
            'entered_m': 3.2, 'lower_m': 4., 'upper_m': 6., 'cell_count': 16})
        self.assertEqual(hinweise['msg.case_build.shade_roof_bridge_default']['cell_count'], 16)
        with Dataset(job/'INPUT'/f"{plan['fall']}_static") as nc:
            typ = np.ma.filled(nc['building_type'][:], 0)
            dach = typ == 7
            self.assertEqual(int(dach.sum()), 16)
            volumen = np.ma.filled(nc['buildings_3d'][:], 0)
            self.assertTrue(np.all(volumen[:3, dach] == 0))
            self.assertTrue(np.all(volumen[3, dach] == 1))
            self.assertTrue(np.all(nc['pavement_type'][:][dach] == 2))
            self.assertEqual(nc['z'][3] + 1, 6)
        szene, _, _ = domain_laden(job/f"{plan['fall']}_domain.nc")
        self.assertEqual(int((szene.schattendach_unterkante > 0).sum()), 16)
        code, _, rezept = self.api('GET', f"/api/fall/rezept?fall={plan['fall']}", admin=True)
        self.assertEqual(code, 200, rezept)
        self.assertEqual(rezept['sha256'], plan['sha256'])
        code, _, entfernt = self.api('POST', '/api/massnahme', {
            **ziel, 'massnahme': {**m, 'unterkante': 0}}, admin=True)
        self.assertEqual(code, 200, entfernt)
        self.assertEqual(np.count_nonzero(entfernt['schattendach_unterkante']), 0)

    def test_dom_kronenkreis_vorschau_und_uebernahme(self):
        import rasterio
        from rasterio.transform import from_origin
        from klimacheck_core.dom_baum import RASTER

        basis_laden = self.sp.lader
        p = self.sp.paket_ordner("hof") / RASTER
        with rasterio.open(p, "w", driver="GTiff", width=30, height=20, count=1,
                           dtype="float32", crs="EPSG:25832", transform=from_origin(1000, 2020, 1, 1)) as r:
            r.write(np.full((20, 30), 12, dtype="float32"), 1)
        sha = hashlib.sha256(p.read_bytes()).hexdigest()

        def laden(ordner):
            standort, kopf = basis_laden(ordner)
            if ordner == p.parent:
                kopf["dom_baumhoehen"] = {"sha256": sha}
            return standort, kopf

        self.sp.lader = laden
        code, _, d = self.api("POST", "/api/szenario", {"standort": "hof", "name": "kartierung"}, admin=True)
        self.assertEqual(code, 200, d)
        ziel = {"standort": "hof", "szenario": "kartierung"}
        url = "/api/projekt/domkronenkreis?standort=hof&szenario=kartierung&x=1015&y=2010&radius_m=3"
        code, _, vorschau = self.api("GET", url, admin=True)
        self.assertEqual(code, 200, vorschau)
        self.assertEqual((vorschau["hoehe"], vorschau["kronendurchmesser"]), (12, 6))
        self.assertEqual(self.sp.szenario("hof", "kartierung")["massnahmen"], [])
        m = {"typ": "palm_baum", "gattung": "Default", "x": 1015, "y": 2010,
             "hoehe": 12, "kronendurchmesser": 6}
        werte = {"typ": 1, "hoehe": 12, "kronendurchmesser": 6, "lai": 4, "form": 3}
        with (patch("klimacheck_core.palm_baum.aufgeloest", return_value=(werte, {})) as katalog,
              patch("klimacheck_web.speicher.aufgeloest", katalog)):
            code, _, d = self.api("POST", "/api/massnahme", {**ziel, "dom_radius_m": 3,
                                   "massnahme": {**m, "hoehe": 10}}, admin=True)
            self.assertEqual(code, 400, d)
            self.assertEqual(self.sp.szenario("hof", "kartierung")["massnahmen"], [])
            code, _, d = self.api("POST", "/api/massnahme", {**ziel, "dom_radius_m": 3, "massnahme": m}, admin=True)
            self.assertEqual(code, 200, d)
            self.assertTrue(d["dom_baumhoehen"])
            self.assertEqual(d["massnahmen"][0]["dom_kronenkreis"], vorschau)
            self.assertEqual(d["pflanzen"][0]["werte"]["hoehe"], 12)
            self.assertEqual(d["pflanzen"][0]["werte"]["kronendurchmesser"], 6)
            self.assertEqual(self.api("POST", "/api/rueckgaengig", ziel, admin=True)[2]["pflanzen"], [])

    def test_kc_profile_eigene_kopie_gemeinsame_datei_unberuehrt(self):
        """Nutzerverwaltung Schritt 2, erster Punkt: 0.2 liest über KC_PROFILE eine eigene Kopie; eine
        Profiländerung schreibt nur in die Kopie, die gemeinsame Datei des Betriebs bleibt Byte für Byte gleich."""
        gemeinsam = self.sp.k.daten / "gemeinsam/unterrichtsprofile.json"
        gemeinsam.parent.mkdir(parents=True, exist_ok=True)
        profile.Profile(gemeinsam).speichern(self.d)
        self.pfad.write_bytes(gemeinsam.read_bytes())                  # Kopie wie in umgebung-0.2.sh
        vorher = hashlib.sha256(gemeinsam.read_bytes()).hexdigest()
        self.assertEqual(self.server.profil_speicher().datei, self.pfad)
        code, _, d = self.api("GET", "/api/admin/profile", admin=True)
        self.assertEqual((code, d["datei"]), (200, str(self.pfad)), d)
        k = d["konfiguration"]
        k["profile"]["unterricht"]["titel"] = "Nur in der Kopie"
        code, _, antwort = self.api("POST", "/api/admin/profile", {"konfiguration": k, "revision": d["revision"]},
                                    admin=True)
        self.assertEqual(code, 200, antwort)
        self.assertEqual(json.loads(self.pfad.read_text())["profile"]["unterricht"]["titel"], "Nur in der Kopie")
        self.assertEqual(hashlib.sha256(gemeinsam.read_bytes()).hexdigest(), vorher)
        self.assertEqual(sorted(p.name for p in gemeinsam.parent.iterdir()), ["unterrichtsprofile.json"])
        with patch.dict(os.environ):                                      # ohne KC_PROFILE: gemeinsame Datei
            del os.environ["KC_PROFILE"]
            self.assertEqual(self.server.profil_speicher().datei, gemeinsam)
            self.assertNotEqual(self.server.profil_speicher().lesen()["profile"]["unterricht"]["titel"],
                                "Nur in der Kopie")

    def test_pipeline_nur_admin(self):
        with patch('klimacheck_web.pipeline.uebersicht',return_value={'offene_faelle':3,'faelle':[]}) as daten:
            self.assertEqual(self.api('GET','/api/admin/pipeline')[0],401)
            code,_,d=self.api('GET','/api/admin/pipeline?sprache=en',admin=True)
            self.assertEqual(code,200)
            self.assertEqual(d['offene_faelle'],3)
            daten.assert_called_once_with(self.sp.k, sprache="en", protokolliere=self.sp.protokolliere)

    def test_admin_warteschlange_override_und_aenderungen(self):
        job = self.job("startkandidat")
        # LES: vor dem Start die PALM-Quelltextkorrektur; Attrappe des PALM-Arbeitsordners statt installiertem PALM
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core" / "tests"))
        from test_palm_quelltext import arbeitsordner
        from klimacheck_core.palm_quelltext import konfigname
        self.sp.k.palm_arbeit = arbeitsordner(self.r, konf=konfigname(self.sp.k.palmrun_optionen))
        del self.sp.lauf_status
        url = "/api/admin/warteschlange"
        def aktion(name, admin=True):
            return self.api("POST", url, {"fall": job.name, "aktion": name}, admin=admin)

        self.assertEqual(aktion("override", admin=False)[0], 401)
        self.assertIsNone(ws.eintrag(self.sp.k, job.name))
        code, _, status = aktion("override")
        self.assertEqual((code, status["zustand"]), (200, "wartet"))
        self.assertEqual(status["message"]["code"], "msg.run.override_pending")
        self.assertEqual(aktion("pausieren")[2]["pausiert"], True)
        self.assertEqual(aktion("fortsetzen")[2]["pausiert"], False)
        self.assertEqual(aktion("hinten")[0], 200)
        self.assertEqual(aktion("vorn")[0], 200)
        self.assertEqual(aktion("entfernen")[2]["message"]["code"], "msg.run.removed_from_queue")
        self.assertIsNone(ws.eintrag(self.sp.k, job.name))
        self.assertTrue((job / f"{job.name}_fall.json").is_file())
        (job / "FERTIG").touch()
        self.assertEqual(aktion("override")[2]["message"]["code"], "msg.case_recipe.run_finished_unchanged")

    def test_laufuebersicht_und_lernpfadgrafik_englisch(self):
        self.job("oberflaeche")
        job = self.sp.k.jobs / "oberflaeche" / "oberflaeche_fall.json"
        data = json.loads(job.read_text())
        job.write_text(json.dumps({**data, "modus": "oberflaeche"}))
        original = job.read_bytes()
        for locale, titel in (("de", "hof · Ist-Zustand · Oberflächenrechnung"),
                              ("en", "hof · Baseline · Surface simulation")):
            status, _, laeufe = self.api("GET", f"/api/faelle?standort=hof&sprache={locale}", admin=True)
            self.assertEqual(status, 200)
            self.assertEqual(laeufe[0]["titel"], titel)
            self.assertEqual(laeufe[0]["modus"], "oberflaeche")
        self.assertEqual(job.read_bytes(), original)
        status, headers, svg = self.api("GET", "/groessen/oberflaeche.svg?sprache=en")
        self.assertEqual(status, 200)
        self.assertIn(b"image/svg+xml", headers[b"content-type"])
        self.assertIn(b"Evaporation cools", svg)
        self.assertNotIn(b"Verdunstung", svg)

    def test_laufbericht_web_sprachwahl_manifest_und_altbericht(self):
        from klimacheck_web import run_report
        from web.tests.test_run_report import SingleRunReport

        fixture = SingleRunReport("test_bundle_round_trip_and_sources")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.prepare(mode="oberflaeche")
        job = self.job("demo", status="fertig")
        import shutil
        for file in fixture.job.iterdir():
            if file.is_dir():
                shutil.copytree(file, job / file.name)
            elif file.name == "demo_fall.json":
                data = json.loads(file.read_text())
                (job / file.name).write_text(json.dumps({**data, "standort_id": "hof"}))
            else:
                shutil.copyfile(file, job / file.name)
        archiv = self.sp.k.daten / "ergebnisse" / "demo"
        archiv.mkdir(parents=True)
        old = archiv / "demo_bericht_v2.html"
        old.write_bytes(b"<h1>Archivierter Bericht</h1>")
        archivmanifest = archiv / "ablage.json"
        original_hash = hashlib.sha256(old.read_bytes()).hexdigest()
        archivmanifest.write_text(json.dumps({"dateien": {old.name: original_hash}}))
        original_manifest = archivmanifest.read_bytes()
        url = "/api/lauf/bericht?fall=demo"
        delivery_url = "/api/lieferung/ergebnisse?fall=demo"
        with patch.dict(os.environ, {"KC_REPORTS": str(fixture.output)}):
            status, headers, html = self.api("GET", url, admin=True, headers={"cookie": "kc_sprache2=en"})
            self.assertEqual((status, headers[b"content-language"], html), (200, b"de", old.read_bytes()))
            self.assertEqual(self.api("GET", "/api/lauf/notiz?fall=demo", admin=True)[2]["bericht_sprachen"], ["de"])
            status, _, zip_data = self.api("GET", delivery_url, admin=True)
            self.assertEqual(status, 200)
            with ZipFile(BytesIO(zip_data)) as zip_file:
                self.assertEqual(set(zip_file.namelist()), {"demo/ablage.json", f"demo/{old.name}"})
            bundle = run_report.create_report(job, "demo", fixture.output)
            files = run_report.verify_report_files(bundle)
            for lang in ("de", "en"):
                status, headers, html = self.api("GET", f"{url}&sprache={lang}", admin=True)
                self.assertEqual((status, headers[b"content-language"]), (200, lang.encode()))
                self.assertEqual(html, files[f"{lang}.html"].read_bytes())
            status, headers, html = self.api("GET", url, admin=True, headers={"cookie": "kc_sprache2=en"})
            self.assertEqual((status, headers[b"content-language"], html),
                             (200, b"en", files["en.html"].read_bytes()))
            for ext in ("json", "sha256"):
                status, _, payload = self.api("GET", f"{url}&datei={ext}", admin=True)
                self.assertEqual(status, 200)
                self.assertEqual(payload, json.loads(files[ext].read_text()) if ext == "json" else files[ext].read_bytes())
            runs = self.api("GET", "/api/faelle?standort=hof", admin=True)[2]
            self.assertIn(["de", "en"], [run["bericht_sprachen"] for run in runs if run["fall"] == "demo"])
            stand = self.api("GET", "/api/lieferung?fall=demo", admin=True)[2]
            self.assertEqual(stand["ergebnisse"]["einzelbericht"], bundle.name)
            status, _, zip_data = self.api("GET", delivery_url, admin=True)
            self.assertEqual(status, 200)
            with ZipFile(BytesIO(zip_data)) as zip_file:
                prefix = f"demo/berichte/{bundle.name}"
                self.assertEqual(zip_file.read("demo/ablage.json"), original_manifest)
                self.assertEqual(hashlib.sha256(zip_file.read(f"demo/{old.name}")).hexdigest(), original_hash)
                self.assertEqual(set(zip_file.namelist()),
                                 {"demo/ablage.json", f"demo/{old.name}", *(f"{prefix}/{p.name}" for p in files.values())})
                for path in files.values():
                    self.assertEqual(zip_file.read(f"{prefix}/{path.name}"), path.read_bytes())
                for zeile in zip_file.read(f"{prefix}/{files['sha256'].name}").decode("ascii").splitlines():
                    digest, name = zeile.split("  ")
                    self.assertEqual(hashlib.sha256(zip_file.read(f"{prefix}/{name}")).hexdigest(), digest)
            self.assertEqual(old.read_bytes(), b"<h1>Archivierter Bericht</h1>")
            self.assertEqual(archivmanifest.read_bytes(), original_manifest)
            files["en.html"].write_bytes(b"beschaedigt")
            status, _, antwort = self.api("GET", delivery_url, admin=True)
            self.assertEqual(status, 400)
            self.assertIn("Prüfsummen", antwort["detail"])
            self.assertEqual(archivmanifest.read_bytes(), original_manifest)

    def test_nicht_vorhandener_laufbericht_hat_sprachmeldung(self):
        self.job("unfertig")
        expected = "Zu unfertig gibt es noch keinen Bericht; er entsteht beim Ablegen nach dem Lauf"
        for lang, visible in (("de", "Zu unfertig gibt es noch keinen Bericht."),
                              ("en", "A report for unfertig is not available yet.")):
            status, _, payload = self.api("GET", "/api/lauf/bericht?fall=unfertig", headers={"cookie": f"kc_sprache2={lang}"})
            self.assertEqual(status, 400)
            self.assertEqual(payload["detail"], expected)
            self.assertEqual(payload["message"]["code"], "msg.run.report_not_yet_created")
            self.assertEqual(payload["message"]["params"], {"case_id": "unfertig"})
            self.assertTrue(payload["message"]["text"].startswith(visible))

    def test_vergleichsbericht_zweisprachig_und_rechte(self):
        import numpy as np
        from netCDF4 import Dataset

        for name, kelvin in (("basis", 303.0), ("variante", 300.5)):
            j = self.job(name)
            kopf = j / f"{name}_fall.json"
            kopf.write_text(json.dumps({**json.loads(kopf.read_text()), "dx_m": 1.0, "modus": "les", "zeit_null_ortszeit": 9}))
            np.save(j / f"{name}_kern.npy", np.ones((2, 3), bool))
            (j / "INPUT").mkdir(exist_ok=True)
            (j / "OUTPUT").mkdir(exist_ok=True)
            with Dataset(j / "INPUT" / f"{name}_static", "w") as nc:
                nc.origin_x, nc.origin_y, nc.rotation_angle = 350000.0, 5630000.0, 0.0
                nc.createVariable("crs", "i4").epsg_code = "EPSG:25832"
            with Dataset(j / "OUTPUT" / f"{name}_xy.000.nc", "w") as nc:
                for dim, n in (("time", 1), ("y", 2), ("x", 3)):
                    nc.createDimension(dim, n)
                nc.createVariable("time", "f8", ("time",))[:] = [3600.0]
                v = nc.createVariable("tsurf*_xy", "f4", ("time", "y", "x"))
                v.units = "K"
                v[:] = kelvin

        url = "/api/lauf/vergleichsbericht?fall=basis&vergleich=variante"
        for lang, anfang in (("de", "Für basis und variante liegt noch kein Vergleichsbericht vor."),
                             ("en", "No comparison report is available yet for basis and variante.")):
            status, _, payload = self.api("GET", url, headers={"cookie": f"kc_sprache2={lang}"})
            self.assertEqual(status, 400)
            self.assertEqual(payload["message"]["code"], "msg.run.comparison_report_not_yet_created")
            self.assertTrue(payload["message"]["text"].startswith(anfang))

        p = self.schule()
        p["rechte"] = []
        profile.Profile(self.pfad).speichern(self.d)
        status, _, _ = self.api("POST", "/api/lauf/vergleichsbericht", {"fall": "basis", "vergleich": "variante"})
        self.assertEqual(status, 403)

        p["rechte"] = ["rechnen"]
        profile.Profile(self.pfad).speichern(self.d)
        status, _, antwort = self.api("POST", "/api/lauf/vergleichsbericht", {"fall": "basis", "vergleich": "variante"})
        self.assertEqual(status, 200, antwort)
        self.assertEqual(antwort["sprachen"], ["de", "en"])
        datei_de = self.sp.k.jobs / "basis/vergleich/basis__variante_vergleich.de.html"
        vorher_bytes = datei_de.read_bytes()
        status2, _, _ = self.api("POST", "/api/lauf/vergleichsbericht", {"fall": "basis", "vergleich": "variante"})
        self.assertEqual(status2, 200)
        self.assertEqual(datei_de.read_bytes(), vorher_bytes)

        p["rechte"] = []
        profile.Profile(self.pfad).speichern(self.d)
        for lang, titel in (("de", b"Vergleichsbericht Basislauf"), ("en", b"Comparison report Base run")):
            status, headers, html = self.api("GET", url, headers={"cookie": f"kc_sprache2={lang}"})
            self.assertEqual((status, headers[b"content-language"]), (200, lang.encode()))
            self.assertIn(titel, html)
        status, _, daten = self.api("GET", url + "&datei=json")
        self.assertEqual(status, 200)
        self.assertEqual(daten["comparison"]["direction"], "base_minus_scenario")
        self.assertAlmostEqual(daten["unterschiede"]["tsurf"][0]["d_mittel"], 2.5)

    def test_fallbaufachfehler_vom_echten_bauprozess_in_einzel_und_batch(self):
        from klimacheck_core.standort import schreibe_paket
        from klimacheck_web import pipeline

        self.sp.lauf_status = Speicher.lauf_status.__get__(self.sp)
        standort, _ = self.sp.standort("hof")
        standort.gebaeude_hoehe[2, 2] = 4
        standort.boden_code[2, 2] = 3
        standort.boden_code[2, 3] = 0
        schreibe_paket(standort, self.sp.paket_ordner("hof"))
        basis = {"standort": "hof", "szenario": "ist", "modus": "oberflaeche"}
        befunde = [
            {"code": "msg.case_build.building_cells_with_ground_material", "params": {"cell_count": 1}},
            {"code": "msg.case_build.cells_without_material", "params": {"cell_count": 1}},
        ]

        def pruefen(meldung, sprache):
            self.assertEqual(meldung["code"], "msg.case_build.site_package_unusable")
            self.assertEqual(meldung["params"], {"findings": befunde})
            zeilen = meldung["text"].splitlines()
            self.assertEqual(len(zeilen), 3, zeilen)
            self.assertIn("1 building cells" if sprache == "en" else "1 Gebäudezellen", zeilen[1])
            self.assertIn("no material code" if sprache == "en" else "keinen Materialcode", zeilen[2])
            self.assertNotIn(str(self.r), json.dumps(meldung))

        # ein Rezept für beide Sprachen: dieselben Parameter ergeben keinen zweiten Lauf (Laufkennung, 29.12.2026)
        status, _, v = self.api("POST", "/api/fall/formular", formular_koerper(basis), admin=True)
        self.assertEqual(status, 200, v)
        for sprache in ("de", "en"):
            cookie = f"{profile.COOKIE}={profile.admin_cookie()}; kc_sprache2={sprache}"
            status, _, antwort = self.api("POST", "/api/fall/ausfuehren",
                                           {"fall": v["fall"], "sha256": v["sha256"]},
                                           headers={"cookie": cookie})
            self.assertEqual(status, 400, antwort)
            pruefen(antwort["message"], sprache)
            self.assertIn("Standortpaket nicht verwendbar:", antwort["detail"])
            job = self.sp.k.jobs / v["fall"]
            self.assertFalse((job / "FERTIG").exists())
            self.assertFalse((job / f'{v["fall"]}_fall.json').exists())
        d = self.server.bt.anlegen("baufehler", "hof", [{"szenario": "ist", "einstellungen": {"modus": "oberflaeche",
                                                                                         "transpiration": False}}])
        e, = d["eintraege"]
        self.assertEqual(ws.lauf(self.sp.k, e["fall"]), 1)      # Laufprozess der Warteschlange
        job = self.sp.k.jobs / e["fall"]
        self.assertTrue((job / "ABGEBROCHEN").is_file())
        self.assertIn("KLIMACHECK_MELDUNG ", (job / "fall_bauen.log").read_text())
        for sprache in ("de", "en"):
            cookie = f"{profile.COOKIE}={profile.admin_cookie()}; kc_sprache2={sprache}"
            status, _, batch = self.api("GET", "/api/batch?name=baufehler", headers={"cookie": cookie})
            self.assertEqual(status, 200, batch)
            bau = batch["eintraege"][0]["status"]
            self.assertEqual(bau["zustand"], "abgebrochen")
            self.assertEqual(bau["log"], [])
            pruefen(bau["message"], sprache)
            u = pipeline.uebersicht(self.sp.k, proc=self.r / "kein_proc", sprache=sprache)
            zeile = next(f for f in u["faelle"] if f["fall"] == e["fall"])
            self.assertEqual(zeile["bau_meldung"], bau["message"]["text"])

    def test_fallbau_laufzeitdiagnose_bleibt_im_protokoll(self):
        import subprocess
        from klimacheck_core.meldungen import Laufzeitfehler, prozesszeile

        status, _, v = self.api("POST", "/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist"}), admin=True)
        self.assertEqual(status, 200, v)
        intern = str(self.r / "interner_palm_pfad")
        fehler = Laufzeitfehler("msg.case_build.palm_csd_not_found", "palm_csd nicht gefunden",
                               env_var="KC_PALM_CSD", nur_protokoll={"path": intern})
        with patch("klimacheck_web.speicher.subprocess.run",
                   return_value=subprocess.CompletedProcess([], 1, "", prozesszeile(fehler))), \
                patch.object(self.sp, "protokolliere") as protokoll:
            status, _, antwort = self.api("POST", "/api/fall/ausfuehren",
                                           {"fall": v["fall"], "sha256": v["sha256"]},
                                           headers={"cookie": f"{profile.COOKIE}={profile.admin_cookie()}; kc_sprache2=en"})
        self.assertEqual(status, 500, antwort)
        self.assertIn("unavailable", antwort["message"]["text"])
        self.assertEqual(antwort["message"]["params"], {"env_var": "KC_PALM_CSD"})
        self.assertNotIn(intern, json.dumps(antwort))
        protokoll.assert_any_call("fehler", code=fehler.code, params=fehler.params, nur_protokoll={"path": intern})

    def test_getrennter_einzelstart_ueber_api(self):
        from dataclasses import replace
        from starlette.requests import Request
        from klimacheck_core import auftraege, fallrezept
        from klimacheck_web.rechenknoten import Laufauftraege

        self.sp.k.rolle = "web"
        self.sp.k.daten = self.r / "daten"
        self.sp.k.knotenschluessel = self.r / "testkonfig" / "knoten.schluessel"
        schluessel = auftraege.schluessel_erzeugen(self.sp.k.knotenschluessel)
        self.sp.lauf_status = Speicher.lauf_status.__get__(self.sp)
        fall = "kc_hof_ist_ofl_1"
        job = self.sp.k.jobs / fall
        rezept = fallrezept.vorbereiten(fall=fall, jobs=self.sp.k.jobs,
                                        eingaben={"paket": self.sp.k.pakete / "hof"},
                                        werte={"modus": "oberflaeche"})
        rezept_sha = fallrezept.sha256(fallrezept.speichern(rezept))
        bau = job / f"{fall}_fall.json"
        original = json.dumps({"fall": fall, "standort_id": "hof", "szenario": "ist",
                               "fallrezept": {"sha256": rezept_sha}})
        bau.write_text(original)
        (job / "starten.sh").write_text("exit 99")
        request = Request({"type": "http", "headers": [(b"cookie", b"kc_sprache2=en")]})
        auswahl = self.server.Lauf(fall=fall)
        with patch("klimacheck_web.speicher.subprocess.Popen") as web_start:
            antwort = self.server.lauf_starten(auswahl, request)
            self.assertEqual(antwort["zustand"], "wartet")
            self.assertEqual(antwort["message"]["code"], "msg.run.node_unreachable")
            self.assertIn("compute node", antwort["hinweis"])
            wiederholt = self.server.lauf_starten(auswahl, request)
            self.assertEqual(antwort["auftrag"], wiederholt["auftrag"])
            web_start.assert_not_called()

        rechner = Speicher(replace(self.sp.k, rolle="rechner", palmrun="/bin/true"))
        auftrag = Laufauftraege(rechner.k)
        self.assertEqual(len(auftraege.wartend(auftrag.wurzel)), 1)
        self.assertEqual(ws.eintraege(self.sp.k), [])
        with patch.dict(os.environ, {"KC_ABARBEITER": "1"}), patch.object(ws, "im_hintergrund") as lokal:
            self.server.abarbeiter_starten()
            lokal.assert_not_called()
        for aktion in (lambda: self.sp.lauf_abbrechen(fall),
                       lambda: self.server.bt.anlegen("knoten", "hof", [{"szenario": "ist"}])):
            with self.assertRaises(Meldung) as fehler:
                aktion()
            self.assertEqual(fehler.exception.code, "msg.run.not_available_in_web_role")
        self.assertFalse((self.sp.k.batches / "knoten").exists())
        with patch.object(auftrag, "_herzschlag"), patch("klimacheck_web.rechenknoten.subprocess.Popen") as start:
            bau.write_text(original + "\n")
            self.assertTrue(auftrag.einmal(rechner, "testknoten", schluessel))
            start.assert_not_called()
            fehler = self.server.lauf_status(fall, request)
            self.assertEqual(fehler["message"]["code"], "msg.run.node_execution_failed")
            bau.write_text(original)
            self.assertEqual(self.server.lauf_starten(auswahl, request)["zustand"], "wartet")

            def rechnen():
                (job / "FERTIG").touch()
                return 0

            prozess = start.return_value.__enter__.return_value
            prozess.poll.side_effect = rechnen
            prozess.returncode = 0
            self.assertTrue(auftrag.einmal(rechner, "testknoten", schluessel))
            argv = start.call_args.args[0]
            self.assertEqual(argv[-3:-1], ["bash", "-c"])
            self.assertIn("/bin/true -r " + fall, argv[-1])
            self.assertNotIn("starten.sh", argv[-1])
        ergebnis = self.server.lauf_status(fall, request)
        self.assertEqual(ergebnis["zustand"], "fertig")
        self.assertEqual((job / "starten.sh").read_text(), "exit 99")

    def test_getrennter_fallbau_prueft_eingaben_und_liefert_bauprotokoll(self):
        from dataclasses import replace
        from starlette.requests import Request
        from klimacheck_core import auftraege, fallrezept
        from klimacheck_web.rechenknoten import Laufauftraege

        self.sp.k.rolle = "web"
        self.sp.k.daten = self.r / "daten"
        self.sp.k.knotenschluessel = self.r / "testkonfig" / "knoten.schluessel"
        schluessel = auftraege.schluessel_erzeugen(self.sp.k.knotenschluessel)
        self.sp.lauf_status = Speicher.lauf_status.__get__(self.sp)
        fall = "kc_hof_ist_ofl_1"
        job = self.sp.k.jobs / fall
        paket = self.sp.k.pakete / "hof"
        rezept = fallrezept.vorbereiten(fall=fall, jobs=self.sp.k.jobs, eingaben={"paket": paket},
                                       werte={"modus": "oberflaeche"})
        sha = fallrezept.sha256(fallrezept.speichern(rezept))
        request = Request({"type": "http", "headers": [(b"cookie", b"kc_sprache2=en")]})
        q = self.server.RezeptBau(fall=fall, sha256=sha, starten=True)
        rechner = Speicher(replace(self.sp.k, rolle="rechner", palmrun="/bin/true"))
        worker = Laufauftraege(rechner.k)
        with patch("klimacheck_web.speicher.subprocess.Popen") as prozess, patch.object(worker, "_herzschlag"):
            f = self.server.rezept_ausfuehren(q, request)
            self.assertTrue(f["ausstehend"])
            self.assertEqual(f["status"]["zustand"], "wartet")
            prozess.assert_not_called()
            paketdatei = paket / "paket.json"
            original = paketdatei.read_bytes()
            paketdatei.write_bytes(original + b" ")
            self.assertTrue(worker.einmal(rechner, "knoten", schluessel))
            st = self.server.lauf_status(fall, request, bau=True)
            self.assertEqual(st["zustand"], "abgebrochen")
            self.assertEqual(st["message"]["code"], "msg.case_recipe.inputs_changed")
            self.assertEqual(st["message"]["params"], {"inputs": ["paket.json"]})
            prozess.assert_not_called()

            paketdatei.write_bytes(original)
            self.assertTrue(self.server.rezept_ausfuehren(q, request)["ausstehend"])
            bau = {"fall": fall, "fallrezept": {"sha256": sha}, "les_ortszeit": [8, 10]}
            gestartete_befehle = []

            def popen(cmd, **_):
                from unittest.mock import MagicMock
                gestartete_befehle.append(cmd)
                if "--rezept-sha256" in cmd:
                    (job / f"{fall}_fall.json").write_text(json.dumps(bau))
                else:
                    (job / "FERTIG").touch()
                p = MagicMock()
                p.__enter__.return_value = p
                p.poll.return_value = p.returncode = 0
                return p

            prozess.side_effect = popen
            self.assertTrue(worker.einmal(rechner, "knoten", schluessel))
            self.assertEqual(len(gestartete_befehle), 2)
            self.assertIn(sha, gestartete_befehle[0])
            # Rezept vom Webknoten ohne Startkonfiguration: PALM-Quelltextkorrektur mit der Konfiguration des Rechners
            i = gestartete_befehle[0].index("--palm-arbeit")
            self.assertEqual(gestartete_befehle[0][i:i + 4], ["--palm-arbeit", str(rechner.k.palm_arbeit),
                                                             "--palmrun-optionen", rechner.k.palmrun_optionen])
            self.assertEqual(gestartete_befehle[1][-3:-1], ["bash", "-c"])
            st = self.server.lauf_status(fall, request, bau=True)
            self.assertEqual(st["zustand"], "fertig")
            self.assertEqual(st["bau"]["les_ortszeit"], [8, 10])

    def test_nutzeransicht_lokalisiert_randprofile_und_speicherhinweis(self):
        from dataclasses import asdict
        from klimacheck_core.antrieb import SimpleForcing
        from klimacheck_core.ressourcen import SPEICHERHINWEIS

        job = self.job("climate")
        fall = job / "climate_fall.json"
        meta = {**json.loads(fall.read_text()), "antrieb": asdict(SimpleForcing())}
        log = job / "starten.log"
        original = SPEICHERHINWEIS + "\nPALM solver output\n"
        log.write_text(original, encoding="utf-8")
        for modus, de, en in (("les", "Zeiten Ortszeit", "Times are local"),
                              ("oberflaeche", "Oberflächenmodus:", "Surface mode:")):
            fall.write_text(json.dumps({**meta, "modus": modus}), encoding="utf-8")
            for sprache, anfang in (("de", de), ("en", en)):
                status, _, daten = self.api("GET", f"/api/fall/profile?fall=climate&sprache={sprache}", admin=True)
                self.assertEqual(status, 200, daten)
                self.assertTrue(daten["hinweis"].startswith(anfang), daten["hinweis"])
        for sprache, anfang in (("de", "Speicherhinweis:"), ("en", "Available memory fell below the reserve.")):
            status, _, daten = self.api(
                "GET", f"/api/lauf/log?fall=climate&datei=starten.log&sprache={sprache}", admin=True)
            self.assertEqual(status, 200, daten)
            self.assertTrue(daten["zeilen"][0].startswith(anfang), daten["zeilen"])
            self.assertEqual(daten["zeilen"][1:], ["PALM solver output"])
        self.assertEqual(log.read_text(encoding="utf-8"), original)

    def test_randprofile_verwenden_messstunden_und_gebaute_namelist(self):
        job = self.job("messung")
        (job / "INPUT").mkdir()
        namelist = "&initialization_parameters\n    spinup_time = 43200,\n /\n"
        (job / "INPUT/messung_p3d").write_text(namelist, encoding="utf-8")
        (job / "messung_antrieb_reihe.json").write_text(json.dumps({
            "richtung": 180, "stunden": [
                {"utc": f"2026-07-20T{h:02d}:00:00", "t_c": t, "rh": 65, "wind": 2, "p_hpa": 1000}
                for h, t in ((6, 12), (7, 17), (8, 29))
            ],
        }))
        meta = job / "messung_fall.json"
        meta.write_text(json.dumps({**json.loads(meta.read_text()), "les_ortszeit": [9, 10],
            "origin_utc": "2026-07-20 07:00:00", "antrieb": {"gamma": 0.008}, "antrieb_reihe": {"sha256": "test"}}))
        code, _, daten = self.api("GET", "/api/fall/profile?fall=messung", admin=True)
        self.assertEqual(code, 200, daten)
        self.assertEqual(daten["stunden"], [9, 10])
        self.assertEqual(daten["t2m_c"], [17, 29])
        self.assertEqual(daten["namelist"], namelist)

    def test_laufzeitmeldungen_aus_start_log_und_lieferung(self):
        running = self.job("laufend")
        finished = self.job("fertig")
        (finished / "FERTIG").touch()
        bare = self.job("roh")
        (bare / "roh_fall.json").unlink()
        (running / "laufend_bericht.json").write_text("{}")
        self.sp.lauf_status = lambda fall: {"zustand": "laeuft" if fall == "laufend" else "gebaut"}
        self.sp.k.palmrun = ""
        ready = self.job("bereit")
        gesichert = self.job("gesichert")                     # Sicherungsdaten: Neustart nur mit Bestätigung
        (gesichert / "RESTART").mkdir()
        (gesichert / "RESTART" / "gesichert_d3d.000").write_text("x")
        self.sp.lauf_status = lambda fall: {"zustand": "laeuft" if fall == "laufend" else "gebaut"}
        cases = [
            ("POST", "/api/lauf", {"fall": "gesichert"}, 400, "msg.run.restart_discards_backup_time_unknown",
             {"case_id": "gesichert"}),
            ("POST", "/api/lauf", {"fall": "gesichert", "sicherung_verwerfen": True}, 400, "msg.run.palmrun_not_found",
             {"env_var": "KC_PALMRUN"}),
            ("POST", "/api/lauf", {"fall": "unbekannt"}, 400, "msg.run.case_unknown", {"case_id": "unbekannt"}),
            ("POST", "/api/lauf", {"fall": "roh"}, 400, "msg.run.case_not_built", {"case_id": "roh"}),
            ("POST", "/api/lauf", {"fall": "laufend"}, 400, "msg.run.case_running_or_done", {"case_id": "laufend"}),
            ("POST", "/api/lauf", {"fall": "fertig"}, 400, "msg.case_recipe.run_finished_unchanged", {}),
            ("POST", "/api/lauf", {"fall": "bereit"}, 400, "msg.run.palmrun_not_found", {"env_var": "KC_PALMRUN"}),
            ("POST", "/api/fall/archiv", {"fall": "laufend"}, 400, "msg.run.archive_while_running", {}),
            ("GET", "/api/lauf/log/datei?fall=fertig&datei=starten.log", None, 404, "msg.run.log_not_yet_written",
             {"log_file": "starten.log"}),
            ("POST", "/api/lauf/log/oeffnen", {"fall": "fertig", "datei": "starten.log"}, 400,
             "msg.run.log_not_yet_written", {"log_file": "starten.log"}),
            ("GET", "/api/lauf/log/datei?fall=fertig&datei=anderes.log", None, 400, "msg.common.value_not_allowed",
             {"field": "log_file", "value": "anderes.log", "allowed": list(self.sp.LOGDATEIEN)}),
            ("GET", "/api/lieferung/ergebnisse?fall=fertig", None, 400, "msg.run.not_yet_archived",
             {"case_id": "fertig", "command": "python -m klimacheck_web.ablegen fertig"}),
            ("POST", "/api/lieferung/roh", {"fall": "fertig"}, 400, "msg.run.report_missing",
             {"case_id": "fertig", "command": "python -m klimacheck_web.bericht fertig"}),
            ("POST", "/api/lieferung/roh", {"fall": "laufend"}, 400, "msg.run.case_still_running",
             {"case_id": "laufend"}),
            ("GET", "/api/lieferung/roh?fall=fertig", None, 400, "msg.run.raw_package_not_ready",
             {"case_id": "fertig"}),
            ("DELETE", "/api/fall?fall=roh&bestaetigung=roh", None, 400, "msg.run.delete_not_klimacheck_case",
             {"case_id": "roh"}),
            ("DELETE", "/api/fall?fall=laufend&bestaetigung=laufend", None, 400, "msg.run.delete_while_running",
             {"case_id": "laufend"}),
        ]
        for method, url, params, status, key, values in cases:
            with self.subTest(method=method, url=url, key=key):
                try_de, try_en = [
                    self.api(method, url, params, headers={
                        "cookie": f"{profile.COOKIE}={profile.admin_cookie()}; kc_sprache2={lang}",
                    })
                    for lang in ("de", "en")
                ]
                for actual, _, data in (try_de, try_en):
                    self.assertEqual(actual, status, data)
                    self.assertEqual(data["message"]["code"], key)
                    self.assertEqual(data["message"]["params"], values)
                self.assertEqual(try_de[2]["detail"], try_en[2]["detail"])
                self.assertNotEqual(try_de[2]["message"]["text"], try_en[2]["message"]["text"])
        self.assertTrue((finished / "FERTIG").is_file())
        self.assertTrue(running.is_dir())
        self.assertFalse((ready / "starten.sh").exists())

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
        self.server._anmeldeversuche.clear()
        # Sammeleinträge je Test, ohne Zeitgeber (kein Schreiben in das Protokoll eines späteren Tests)
        self.server.anmeldungen = self.server.anmeldestatistik.Sammler(
            lambda aktion, **d: self.server.sp.protokolliere(aktion, **d), zeitgeber=False)
        self.pfad = self.r / "profile.json"
        self.env = patch.dict(os.environ, {"KC_PROFILE": str(self.pfad), **STARTGEHEIMNISSE,
                                          "KC_BENUTZER": str(self.r / "benutzer_profile.json"),
                                          "KC_PALM_CSD": str(self.r / "kein_palm"), "KC_IMPRESSUM": str(self.r / "impressum.json")})
        self.env.start()
        # Betriebswerte aus ~/.config/klimacheck/umgebung.sh (in der Shell geladen) gelten im Test nicht;
        # patch.dict stellt sie beim Aufräumen wieder her
        for k in ("KC_ADMIN_PASSWORT", "KC_ZUGANG", "KC_PUBLIC_MODE", "KC_ZUGRIFFSPROTOKOLL"):
            os.environ.pop(k, None)
        # Ein früher importierter Adapter hält KC_PALM_CSD bereits als Modulkonstante.
        # Daher die externe Ladegrenze selbst abschotten, nicht allein die Umgebung.
        extern = patch("klimacheck_core.palm_baum._vegetation", side_effect=RuntimeError("Kein externer Katalog im Test"))
        extern.start()
        self.addCleanup(extern.stop)
        self.d = json.loads(profile.VORLAGE.read_text())
        # Schritt B: Ohne Profildatei startet der Server nicht mehr (kein Rückfall auf die Vorlage); der Installer
        # legt sie an, hier wie dort aus der mitgelieferten Vorlage.
        self.pfad.write_bytes(profile.VORLAGE.read_bytes())
        # Schritt C: Die Zugangsdatei muss im Zugangsmodell 2 vorliegen (der Installer legt sie leer an).
        from klimacheck_web import zugaenge as za
        self._leere_zugangsdatei = json.dumps(za.leer()).encode()
        (self.r / "benutzer_profile.json").write_bytes(self._leere_zugangsdatei)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    TESTZUGANG = "testzugang"
    testvorlage = "offen"         # Nutzervorlage des Testzugangs (Schritt B: das „aktive Profil“ entfällt)

    def zugang_cookie(self):
        """Cookie eines Testzugangs im Zugangsmodell (Schritt A: jede Anfrage braucht einen Zugang).

        Die Nutzervorlage ist `self.testvorlage` (Vorgabe „offen“, ein Test kann sie umsetzen); der Zugang leitet genau die Projekte, die die Projektauswahl dieses Profils erlaubt
        (ohne Auswahl: alle Standorte), sieht dort also alle Szenarien wie vorher. Enthält die Zugangsdatei den
        Testzugang nicht (ein Test hat eine eigene geschrieben), geht kein Testcookie mit.
        """
        from klimacheck_web import benutzer as bn, zugaenge as za
        datei = self.r / "benutzer_profile.json"
        try:
            konfig = json.loads((self.pfad if self.pfad.exists() else profile.VORLAGE).read_text())
            vorlage = self.testvorlage
            auswahl = konfig["profile"][vorlage]["unterricht"]["projekte"]
        except (ValueError, KeyError, TypeError):           # absichtlich kaputte Profildatei: niemand kann sich
            return getattr(self, "_testzugang_cookie", None)   # anmelden; ein bestehendes Cookie geht weiter mit
        alle = [e["id"] for e in self.sp.standorte()]
        projekte = alle if auswahl is None else [sid for sid in alle if sid in auswahl]
        schluessel = (vorlage, tuple(projekte))
        if datei.exists() and datei.read_bytes() != getattr(self, "_leere_zugangsdatei", None):
            d = json.loads(datei.read_text())
            if not bn.aktuelles_modell(d) or self.TESTZUGANG not in d.get("zugaenge", {}):
                return None
            if getattr(self, "_testzugang_schluessel", None) == schluessel:
                return self._testzugang_cookie
        else:                                               # leere Zugangsdatei aus setUp
            d = za.leer()
            d["zugaenge"][self.TESTZUGANG] = za.zugang_neu(self.TESTZUGANG, "testzugang_passwort", vorlage)
        z = d["zugaenge"][self.TESTZUGANG]
        z["nutzervorlage"] = vorlage
        for sid in alle:
            if sid in projekte:
                d["projekte"].setdefault(sid, za.projekt_neu("", z["id"]))
            elif d["projekte"].get(sid, {}).get("projektleitung") == z["id"]:
                del d["projekte"][sid]
        datei.write_text(json.dumps(za.pruefe(d)))
        self.server._anmeldeversuche.clear()
        code, kopf, antwort = asyncio.run(asgi_getaktet(self.server.app, "POST", "/api/anmelden", {
            "login": self.TESTZUGANG, "schluessel": "testzugang_passwort", "hinweise_gelesen": True}))
        if code != 200:
            raise AssertionError(f"Testzugang nicht anmeldbar: {code} {antwort}")
        self._testzugang_schluessel = schluessel
        self._testzugang_cookie = kopf[b"set-cookie"].decode().split(";")[0]
        return self._testzugang_cookie

    def browser_angemeldet(self, angemeldet=None):
        """Schritt A: jede Seite braucht einen Zugang. Chrome --dump-dom kann vorher keinen Cookie setzen; der Server
        erhält den Cookie des Testzugangs so, als hätte sich der Browser angemeldet. Eine Admin-Anmeldung im Browser
        geht weiter vor (die Middleware prüft den Admin zuerst). `angemeldet["cookie"]` lässt sich je Seite neu setzen."""
        if angemeldet is None:
            angemeldet = {"cookie": self.zugang_cookie()}
        ohne_cookie = self.server.nutzerprofil

        def mit_testzugang(request):
            if angemeldet.get("cookie"):
                name, wert = angemeldet["cookie"].split("=", 1)
                request._cookies = {**request.cookies, name: wert}
            return ohne_cookie(request)
        return patch.object(self.server, "nutzerprofil", mit_testzugang)

    def zugang_akteur(self):
        """Akteur des Testzugangs für Lauf- und Szenarioeigentum; ohne Testzugang (eigene Zugangsdatei eines Tests)
        der Admin."""
        if self.zugang_cookie() is None:
            return {"id": "admin", "kennung": "Admin", "admin": True}
        z = json.loads((self.r / "benutzer_profile.json").read_text())["zugaenge"][self.TESTZUGANG]
        return {"id": z["id"], "kennung": self.TESTZUGANG, "admin": False}

    def api(self, method, url, d=None, admin=False, headers=None, content_type="application/json"):
        if method == "POST" and url in ("/api/szenario", "/api/szenario/import") and isinstance(d, dict):
            d = {"typ": "test", "tags": ["synthetisch"], **d}
        if admin:
            cookie = profile.COOKIE + "=" + profile.admin_cookie()
        elif urlsplit(url).path.startswith(("/api/admin/", "/admin")):
            cookie = None                                   # Adminpfade ohne Anmeldung prüfen, wie bisher
        else:
            cookie = self.zugang_cookie()
        return asyncio.run(asgi_getaktet(self.server.app, method, url, d, cookie, headers, content_type))

    def schule(self):
        self.testvorlage = "unterricht"
        profile.Profile(self.pfad).speichern(self.d)
        return self.d["profile"]["unterricht"]

    def test_palm_forschungsparameter_aus_webformular(self):
        self.testvorlage = "offen"
        profile.Profile(self.pfad).speichern(self.d)
        for url in ("/api/profil", "/api/fall/formular"):
            code, _, meta = self.api("GET", url)
            self.assertEqual(code, 200, meta)
            self.assertFalse(meta["palm_bearbeiten"])
        code, _, meta = self.api("GET", "/api/fall/formular", admin=True)
        self.assertEqual(code, 200, meta)
        self.assertTrue(meta["palm_bearbeiten"])
        self.assertIn("soil_moisture", meta["palm_parameter"])
        self.assertEqual(meta["boden_vorschlaege"]["6"]["potsdam"]["wert_c"], 13.55)      # heissler2021 Tab. B-9
        self.assertEqual(meta["boden_vorschlaege"]["1"]["glocke2025"]["tiefe_m"], 2.0)
        q = {"standort": "hof", "szenario": "ist", "ablauf": "wissenschaft",
             "rechnung": {"modus": "les", "palm": {"output_interval_s": 600, "atmosphere_spinup_min": 20}}}
        code, _, bericht = self.api("POST", "/api/fall/formular", q)
        self.assertEqual(code, 403, bericht)
        code, _, bericht = self.api("POST", "/api/fall/formular", q, admin=True)
        self.assertEqual(code, 200, bericht)
        self.assertEqual(bericht["rezept"]["version"], 2)
        self.assertEqual(bericht["rezept"]["rechnung"]["palm"], q["rechnung"]["palm"])
        self.assertFalse(bericht["gebaut"])
        self.assertEqual(len(list(self.sp.k.jobs.glob("*/INPUT"))), 0)
        fall = bericht["fall"]
        werte = {"grid": {"dz_m": {"wert": 2, "einheit": "m", "quelle": "namelist"}}}
        job = self.sp.k.jobs / fall
        (job / f"{fall}_fall.json").write_text(json.dumps({"palm_parameter": {"eingabewerte": werte}}))
        code, _, rezept = self.api("GET", f"/api/fall/rezept?fall={fall}", admin=True)
        self.assertEqual(code, 200, rezept)
        self.assertEqual(rezept["palm_eingaben"], werte)

    def test_ausgabeabstand_ohne_expertenfreigabe(self):
        """Abstand der Ausgaben (Auftrag „Ein Formular“ Teil 1 Punkt 5, creu 25.12.2026; ADR 0006 Punkt 4): bei LES 60 oder
        30 Minuten ohne palm_bearbeiten, in Forschung und Unterricht, auch zu einem Standardfall; jeder andere Wert, ein
        eigenes Mittelungsfenster und andere Rechenarten brauchen weiter die Freigabe. Gespeicherte Rezepte mit 30 Minuten
        brauchen zum Bearbeiten keine Freigabe (palm_freigabe). Ein Profil mit festen Rechenwerten lehnt jeden PALM-Wert ab
        und sperrt das Feld im Formular (ausgabe_abstand_frei)."""
        from klimacheck_core.fallrezept import PUFFERKARTEN
        from klimacheck_core.standardfaelle import AUSGABE_ABSTAND_FREI_S
        self.testvorlage = "offen"
        profile.Profile(self.pfad).speichern(self.d)
        code, _, meta = self.api("GET", "/api/fall/formular")
        self.assertEqual(code, 200, meta)
        self.assertFalse(meta["palm_bearbeiten"])
        self.assertTrue(meta["ausgabe_abstand_frei"])
        self.assertEqual(meta["ausgabe_abstaende_s"], list(AUSGABE_ABSTAND_FREI_S))
        self.assertEqual(meta["pufferkarten"], json.loads(json.dumps(PUFFERKARTEN)))
        # dieselben Werte stehen im Prüfrahmen des Formulartests (web/tests/test_fallrezept_ui.js)
        js = (Path(__file__).parent / "test_fallrezept_ui.js").read_text(encoding="utf-8")
        self.assertIn("pufferkarten:{literatur:{pufferart:'wind',stufen:[1,1.5,2,2.5,3,4,5,6],vorgabe:2},"
                      "verkleinert:{pufferart:'gleichmaessig',stufen:[.25,.5,.75,1,1.25,1.5,1.75,2],vorgabe:1}}", js)
        self.assertEqual([list(PUFFERKARTEN[k]["stufen"]) for k in ("literatur", "verkleinert")],
                         [[1, 1.5, 2, 2.5, 3, 4, 5, 6], [.25, .5, .75, 1, 1.25, 1.5, 1.75, 2]])
        q = {"standort": "hof", "szenario": "ist"}
        for ablauf in ("wissenschaft", "unterricht"):
            for palm in ({"output_interval_s": 1800}, {"output_interval_s": 3600},
                         {"standard_case": "urban_adaptation", "output_interval_s": 1800}):
                with self.subTest(ablauf=ablauf, palm=palm):
                    code, _, b = self.api("POST", "/api/fall/formular",
                                          {**q, "ablauf": ablauf, "rechnung": {"modus": "les", "palm": palm}})
                    if ablauf == "unterricht":     # freier Ausgabeabstand nur noch in Forschung (Teil 4a-C D4)
                        self.assertEqual((code, b["message"]["code"]), (403, "msg.case_recipe.expert_access_required"))
                        continue
                    self.assertEqual(code, 200, b)
                    code, _, rz = self.api("GET", f"/api/fall/rezept?fall={b['fall']}", admin=True)
                    self.assertFalse(rz["palm_freigabe"])
                    self.assertEqual(rz["rezept"]["rechnung"]["palm"]["output_interval_s"], palm["output_interval_s"])
            for rechnung in ({"modus": "les", "palm": {"output_interval_s": 600}},
                             {"modus": "les", "palm": {"output_interval_s": 1800, "averaging_interval_s": 900}},
                             {"modus": "oberflaeche", "palm": {"output_interval_s": 1800}}):
                with self.subTest(ablauf=ablauf, rechnung=rechnung):
                    code, _, b = self.api("POST", "/api/fall/formular", {**q, "ablauf": ablauf, "rechnung": rechnung})
                    self.assertEqual(code, 403, b)
        self.d["profile"]["offen"]["rechnung"]["veraenderbar"] = list(Speicher.EINSTELLUNGEN)
        profile.Profile(self.pfad).speichern(self.d)
        code, _, meta = self.api("GET", "/api/fall/formular")
        self.assertFalse(meta["ausgabe_abstand_frei"])
        code, _, b = self.api("POST", "/api/fall/formular",
                              {**q, "ablauf": "wissenschaft", "rechnung": {"modus": "les", "palm": {"output_interval_s": 1800}}})
        self.assertEqual((code, b["message"]["code"]), (403, "msg.teaching_profile.setting_fixed"), b)

    def test_rezept_mit_mittelung_gleich_abstand_ohne_expertenmodus(self):
        """Prüfbericht C11a (creu 25.12.2026): Das Rezept von kc_palm_liebig_ist_ist_v0_2_0_3 (Ausgabe und Mittelung
        1800 s) lässt sich ohne Expertenmodus öffnen (palm_freigabe aus) und als neues Rezept speichern; ein
        abweichendes Mittelungsfenster braucht weiter die Freigabe. Geprüft mit einer Kopie des Rezepts (nur gelesen)."""
        import shutil
        from klimacheck_core import fallrezept
        echt = Path("/datadisk/klimacheck_daten/0.2/jobs/kc_palm_liebig_ist_ist_v0_2_0_3/"
                    "kc_palm_liebig_ist_ist_v0_2_0_3_rezept.json")
        if not echt.is_file():
            self.skipTest("Rezept von kc_palm_liebig_ist_ist_v0_2_0_3 fehlt auf diesem Rechner")
        kopie = self.r / "rezept_kopie.json"
        shutil.copyfile(echt, kopie)
        palm = fallrezept.rezept_json_lesen(kopie)["rechnung"]["palm"]
        self.assertEqual(palm, {"output_interval_s": 1800, "averaging_interval_s": 1800})
        self.testvorlage = "offen"
        profile.Profile(self.pfad).speichern(self.d)
        q = {"standort": "hof", "szenario": "ist"}
        b = self.sp.fall_vorbereiten("hof", "ist", modus="les", rechenwerte={"palm": palm})   # wie vom Admin angelegt
        self.assertEqual(self.sp.fall_rezept(b["fall"])["rezept"]["rechnung"]["palm"], palm)
        code, _, meta = self.api("GET", "/api/fall/formular")
        self.assertEqual(code, 200, meta)
        self.assertFalse(meta["palm_bearbeiten"])                                       # ohne Expertenmodus
        code, _, rz = self.api("GET", f"/api/fall/rezept?fall={b['fall']}")
        self.assertEqual(code, 200, rz)
        self.assertFalse(rz["palm_freigabe"])                                            # öffnen ohne Freigabe
        code, _, neu = self.api("POST", "/api/fall/formular", dict(
            q, ablauf="wissenschaft", fall=b["fall"], sha256=rz["sha256"],
            rechnung={**_formularrechnung(rz["rezept"]["rechnung"]),       # sonst derselbe Lauf (Laufkennung, 29.12.2026)
                      "transpiration": not rz["rezept"]["rechnung"]["transpiration"]}))
        self.assertEqual(code, 200, neu)                                              # als neues Rezept gespeichert
        self.assertEqual(neu["rezept"]["rechnung"]["palm"], palm)
        # in der Ansicht Unterricht gilt der freie Ausgabeabstand nicht (Teil 4a-C D4)
        code, _, b3 = self.api("POST", "/api/fall/formular", dict(
            q, ablauf="unterricht", fall=b["fall"], sha256=rz["sha256"],
            rechnung=_formularrechnung(rz["rezept"]["rechnung"])))
        self.assertEqual((code, b3["message"]["code"]), (403, "msg.case_recipe.expert_access_required"))
        code, _, b2 = self.api("POST", "/api/fall/formular", dict(
            q, ablauf="wissenschaft", fall=b["fall"], sha256=rz["sha256"],
            rechnung={**_formularrechnung(rz["rezept"]["rechnung"]),
                      "palm": {"output_interval_s": 1800, "averaging_interval_s": 900}}))
        self.assertEqual(code, 403, b2)                                                 # eigenes Mittelungsfenster

    def test_standardfall_im_unterricht(self):
        """Ein Standardfall allein ist im Unterricht wählbar; der Wald und weitere Parameter nur in der Forschung."""
        self.schule()
        code, _, meta = self.api("GET", "/api/fall/formular", admin=True)
        self.assertEqual(meta["standardfaelle"]["forest_stand"]["ablaeufe"], ["wissenschaft"])
        q = {"standort": "hof", "szenario": "ist", "ablauf": "unterricht",
             "rechnung": {"modus": "oberflaeche", "palm": {"standard_case": "school_lab"}}}
        wald = {**q, "rechnung": {"modus": "les", "palm": {"standard_case": "forest_stand", "soil_moisture": [0.3] * 8}}}
        # Teil 4a-C D4: der Server prüft die höchste erlaubte Stufe, nicht die gewählte Ansicht. Der Admin darf den Wald
        # auch aus der Ansicht Unterricht speichern; die Unterrichtsrolle nicht (LES nur in Forschung). Vor den
        # Admin-Anfragen, die die Testzugangsdatei ändern.
        self.assertEqual(self.api("POST", "/api/fall/formular", wald)[2]["message"]["code"],
                         "msg.case_recipe.les_research_only")
        code, _, bericht = self.api("POST", "/api/fall/formular", q, admin=True)
        self.assertEqual(code, 200, bericht)
        self.assertEqual(bericht["rezept"]["rechnung"]["palm"],
                         {"standard_case": "school_lab", "output_level": "minimal", "output_interval_s": 3600})
        self.assertEqual(self.api("POST", "/api/fall/formular", wald, admin=True)[0], 200)
        # aus der Ansicht Forschung als eigenes Ensemble-Mitglied, sonst derselbe Lauf (Laufkennung, 29.12.2026)
        self.assertEqual(self.api("POST", "/api/fall/formular", {**wald, "ablauf": "wissenschaft",
                                  "rechnung": {**wald["rechnung"], "ensemble": 1}}, admin=True)[0], 200)

    def test_standardfall_rezept_und_erzeugte_eingaben_nach_neuladen(self):
        """Gespeichertes Rezept bleibt beim Bau erhalten; erzeugte PALM-Werte kommen getrennt hinzu."""
        from klimacheck_core.standort import schreibe_paket

        self.schule()
        standort, _ = self.sp.standort("hof")
        schreibe_paket(standort, self.sp.paket_ordner("hof"))
        q = {"standort": "hof", "szenario": "ist", "ablauf": "unterricht",
             "rechnung": {"modus": "oberflaeche", "palm": {"standard_case": "school_lab"}}}
        code, _, plan = self.api("POST", "/api/fall/formular", q, admin=True)
        self.assertEqual(code, 200, plan)
        fall = plan["fall"]
        rezeptdatei = self.sp.k.jobs / fall / f"{fall}_rezept.json"
        original = rezeptdatei.read_bytes()
        self.assertFalse(plan["gebaut"])
        self.assertIsNone(plan["palm_eingaben"])
        self.assertEqual(plan["rezept"]["rechnung"]["palm"], {
            "standard_case": "school_lab", "output_level": "minimal", "output_interval_s": 3600})
        self.assertNotIn("surface_spinup_h", plan["rezept"]["rechnung"]["palm"])

        code, _, bau = self.api("POST", "/api/fall/ausfuehren", {
            "fall": fall, "sha256": plan["sha256"], "starten": False}, admin=True)
        self.assertEqual(code, 200, bau)
        self.assertEqual(bau["ausgabe"]["stufe"], "minimal")
        self.assertEqual(rezeptdatei.read_bytes(), original)
        self.server.sp = Speicher(self.sp.k, lader=self.sp.lader)
        code, _, neu = self.api("GET", "/api/fall/rezept?fall=" + fall, admin=True)
        self.assertEqual(code, 200, neu)
        self.assertTrue(neu["gebaut"])
        self.assertEqual(neu["rezept"], plan["rezept"])
        self.assertEqual(neu["sha256"], plan["sha256"])
        zeit = neu["palm_eingaben"]["time"]
        self.assertEqual((zeit["surface_spinup_h"]["wert"], zeit["surface_spinup_h"]["quelle"]), (24, "namelist"))
        self.assertEqual(zeit["output_interval_s"]["wert"], 3600)
        self.assertEqual(zeit["output_level"]["wert"], "minimal")
        namelist = (self.sp.k.jobs / fall / "INPUT" / f"{fall}_p3d").read_text()
        self.assertRegex(namelist, r"spinup_time\s*=\s*86400(?:\.0)?[,\s]")
        self.assertEqual(rezeptdatei.read_bytes(), original)

    def test_rans_nur_aus_forschungsformular_und_bau_desselben_rezepts(self):
        from klimacheck_core.standort import schreibe_paket

        self.schule()
        standort, _ = self.sp.standort("hof")
        schreibe_paket(standort, self.sp.paket_ordner("hof"))
        q = {"standort": "hof", "szenario": "ist", "ablauf": "wissenschaft",
             "rechnung": {"modus": "rans", "von": 12, "bis": 13}}
        # Unterrichtsrolle: Stufe Forschung nicht erlaubt; als gewählte Ansicht abgelehnt, ohne Angabe die Rechenart
        self.assertEqual(self.api("POST", "/api/fall/formular", q)[2]["message"]["code"], "msg.case_recipe.level_not_allowed")
        self.assertEqual(self.api("POST", "/api/fall/formular", {**q, "ablauf": "unterricht"})[2]["message"]["code"],
                         "msg.case_recipe.les_research_only")
        code, _, bericht = self.api("POST", "/api/fall/formular", q, admin=True)
        self.assertEqual(code, 200, bericht)
        self.assertEqual(bericht["rezept"]["rechnung"]["modus"], "rans")
        self.assertEqual(bericht["rezept"]["rechnung"]["minuten"], 15)
        bau = self.sp.rezept_bauen(bericht["fall"], bericht["sha256"])
        self.assertEqual(bau["modus"], "rans")
        self.assertFalse(bau["pmeteo_noetig"])

    def test_opendata_web_erfordert_projektverwaltung(self):
        self.schule()
        q = dict(name="opendata_test", titel="OpenData", breite=50.81, laenge=8.77,
                 breite_m=100, laenge_m=80, land="HE")
        with patch.object(self.server.open_importe, "starten", return_value="auftrag") as starten:
            code, _, bericht = self.api("POST", "/api/projekt/opendata", q)
            self.assertEqual(code, 403, bericht)
            starten.assert_not_called()
            code, _, bericht = self.api("POST", "/api/projekt/opendata", q, admin=True)
            self.assertEqual((code, bericht), (202, {"auftrag": "auftrag"}))
            starten.assert_called_once()

    def test_fallformular_rechenfehler_hat_code_wert_und_englischen_feldtitel(self):
        code, _, antwort = self.api("POST", "/api/fall/formular", {
            "standort": "hof", "szenario": "ist", "rechnung": {"puffer": 20},
        }, headers={"cookie": "kc_sprache2=en"})
        self.assertEqual(code, 400)
        self.assertEqual(antwort["detail"], "puffer: außerhalb 0.25 bis 10")
        self.assertEqual(antwort["message"], {
            "code": "msg.common.out_of_range", "params": {"field": "simulation.buffer_factor", "min": 0.25, "max": 10},
            "text": "Buffer: outside the range from 0.25 to 10",
        })

    def test_zusaetzliche_sprache_im_katalog_und_api_ohne_serveraenderung(self):
        from klimacheck_web import sprachmodul

        kataloge = self.r / "sprachen"
        kataloge.mkdir()
        (kataloge / "de.json").write_text(json.dumps(sprachmodul.laden("de")), encoding="utf-8")
        with patch.object(sprachmodul, "ORDNER", kataloge):
            self.assertEqual(self.api("GET", "/api/sprache/fr")[0], 404)
            (kataloge / "fr.json").write_text(json.dumps({
                "language.name": "Français", "ui.login.submit": "Se connecter",
                "field.simulation.buffer_factor.title": "Zone tampon",
                "msg.common.out_of_range": "{field} : hors de l’intervalle {min} à {max}",
            }), encoding="utf-8")
            code, _, ausgabe = self.api("GET", "/api/sprache/fr")
            self.assertEqual(code, 200)
            self.assertEqual(ausgabe["sprachen"], {"de": "Deutsch", "fr": "Français"})
            self.assertEqual(ausgabe["texte"]["ui.login.submit"], "Se connecter")
            self.assertEqual(ausgabe["texte"]["ui.header.help"], "Hilfe")
            code, _, felder = self.api("GET", "/api/parameter?sprache=fr")
            self.assertEqual(code, 200)
            self.assertEqual(felder["felder"]["puffer"]["titel"], "Zone tampon")
            self.assertEqual(self.api("GET", "/api/parameter?sprache=zz")[0], 422)
            code, _, antwort = self.api("POST", "/api/fall/formular", {
                "standort": "hof", "szenario": "ist", "rechnung": {"puffer": 20},
            }, headers={"cookie": "kc_sprache2=fr"})
            self.assertEqual(code, 400)
            self.assertEqual(antwort["message"]["text"], "Zone tampon : hors de l’intervalle 0.25 à 10")

    def job(self, name="alt", sid="hof", status="gebaut"):
        job = self.sp.k.jobs / name
        job.mkdir(parents=True)
        (job / f"{name}_fall.json").write_text(json.dumps({"fall": name, "standort_id": sid, "szenario_name": "ist",
                                                        "modus": "les", "les_ortszeit": [9, 18]}))
        self.sp.lauf_status = lambda *a, **kw: {"zustand": status}
        from klimacheck_web import benutzer
        benutzer.Benutzer(self.r / "benutzer_profile.json").lauf_registrieren(
            getattr(self, "akteur_fixture", None) or self.zugang_akteur(), name)
        return job

    def eigenes_szenario(self, sid, name):
        from klimacheck_web import benutzer
        self.sp.neues_szenario(sid, name)
        # Eigentum des Testzugangs auch in Projekten, in denen er heute nichts anlegen dürfte (früher angelegt,
        # Projekt inzwischen entzogen): genau diese Lage prüfen die Tests mit fremden Projekten.
        with patch.object(benutzer.za, "szenario_anlegen_erlaubt", return_value=True):
            benutzer.Benutzer(self.r / "benutzer_profile.json").szenario_registrieren(
                self.zugang_akteur(), sid, name, typ="test", tags=["synthetisch"])

    def test_localhost_ist_kein_admin(self):
        self.assertEqual(self.api("GET", "/admin")[0], 200)
        self.assertEqual(self.api("GET", "/api/admin/profile")[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/profile", {})[0], 401)
        self.assertEqual(self.api("GET", "/api/admin/profile", admin=True)[0], 200)

    def test_luftbild_route_verwendet_standortgitter(self):
        from klimacheck_core.meldungen import Meldung
        from klimacheck_web import plan

        route = next(r for r in self.server.app.routes if r.path == "/api/plan/luftbild" and "GET" in r.methods)
        with patch.object(plan, "luftbild", return_value=(b"PNG", "he")) as abruf:
            self.assertFalse(self.sp.zustand("hof", "ist")["lage_synthetisch"])
            antwort = route.endpoint("hof")
            self.assertEqual((antwort.status_code, antwort.body), (200, b"PNG"))
            self.assertEqual(antwort.headers["x-klimacheck-luftbild"], "he")
            self.assertEqual(antwort.media_type, "image/png")
            self.assertEqual(abruf.call_args.args[0].x0, 1000)
            with self.assertRaises(Meldung) as fehler:
                route.endpoint("unbekannt")
            self.assertEqual(fehler.exception.code, "msg.project.project_unknown")
            abruf.assert_called_once()
        for fehler, status in ((plan.KeinLuftbild, 404), (plan.LuftbildNichtErreichbar, 502)):
            with patch.object(plan, "luftbild", side_effect=fehler):
                self.assertEqual(route.endpoint("hof").status_code, status)

    def test_luftbild_route_ueberspringt_fiktive_standorte_und_kopien(self):
        from klimacheck_web import plan

        self.sp.projekt_anlegen("kopie", "hof")
        altes_paket = {"name": "KlimaCheck-Schulhof", "quellen": [
            {"quelle": "legacy/klimacheck-v0.8/app/geometry.json (synthetischer Hof, kein realer Standort)"}]}
        lader = self.sp.lader
        for kopf in ({"lage_synthetisch": True}, altes_paket,
                     {"name": "Testhof", "quellen": [
                         {"quelle": "Synthetische Geometrie aus `validation/palm/schulhof_synthetisch.py`."}]}):
            with self.subTest(kopf=kopf), patch.object(
                    self.sp, "lader", side_effect=lambda pfad: (lader(pfad)[0], kopf)), patch.object(plan, "luftbild") as abruf:
                self.sp._cache.clear()
                for sid in ("hof", "kopie"):
                    self.assertTrue(self.sp.zustand(sid, "ist")["lage_synthetisch"])
                    self.assertEqual(self.server.plan_luftbild(sid).status_code, 404)
                abruf.assert_not_called()

    def test_lageplan_der_fiktiven_altablage(self):
        from klimacheck_web import plan

        self.sp.neues_szenario("hof", "altvariante")
        self.sp.projekt_anlegen("kopie", "hof")
        ort, _ = self.sp.standort("hof")
        self.assertFalse(self.server.plan_liste("hof")["projekt"])
        with patch.object(self.sp, "standort", return_value=(ort, {"lage_synthetisch": True})):
            ablage = self.r / "gemeinsam" / "standortplaene" / "hof"
            self.assertEqual(self.server._plan_ordner("hof"), ablage)
            self.assertEqual(self.server._plan_ordner("kopie"), ablage)
            plan.ordner(ablage).mkdir(parents=True)
            lageplan = plan.ordner(ablage) / "lageplan.tif"
            lageplan.touch()
            eintraege = self.server.plan_liste("kopie")
            self.assertTrue(eintraege["projekt"])
            self.assertEqual([p["name"] for p in eintraege["plaene"]], ["lageplan"])
            with patch.object(plan, "bild", return_value=b"PNG") as rendern:
                self.assertEqual(self.server.plan_bild("hof", "lageplan").body, b"PNG")
                rendern.assert_called_once_with(ort, lageplan, None)
        self.assertFalse((self.r / "projekte" / "hof").exists())
        self.assertIn("altvariante", self.sp.szenarien("hof"))

    def test_szenario_und_plan_meldungen_in_de_und_en(self):
        # Projektordner zuerst: danach liegen Szenarien unter projekte/hof/varianten (speicher._varianten).
        (self.r / "projekte" / "hof").mkdir(parents=True)
        self.sp.neues_szenario("hof", "variante")
        pfad = self.sp._sz_datei("hof", "variante")
        original = pfad.read_bytes()
        cookie = f"{profile.COOKIE}={profile.admin_cookie()}; kc_sprache2="
        szenario = {"standort": "hof", "szenario": "variante"}
        for method, url, data, status, code, params, deutsch, englisch in (
            ("POST", "/api/szenario", {"standort": "hof", "name": "Variante A"}, 400,
             "scenario.scenario_name_invalid", {"max_length": 24}, "Szenarioname", "scenario name"),
            ("POST", "/api/massnahme", {**szenario, "massnahme": {"typ": "abriss", "kreis": [1, 1, 1]}}, 400,
             "scenario.intervention_area_one_of", {"intervention_kind": "demolition",
              "allowed": ["rectangle", "quadrilateral", "polygon"]}, "Rechteck", "rectangle"),
            ("POST", "/api/massnahme", {**szenario, "massnahme": {"typ": "gebaeude", "rechteck": [1, 1, 2, 2],
                                                                "hoehe": 9, "gebaeudetyp": 7}}, 400,
             "common.out_of_range", {"field": "building.palm_building_type", "min": 1, "max": 6},
             "PALM-Gebäudetyp", "PALM building type"),
            ("DELETE", "/api/szenario?standort=hof&szenario=variante", None, 403,
             "scenario.delete_archives_instead", {}, "archiviert", "archived"),
            ("GET", "/api/plan/bild?standort=hof&name=fehlt", None, 400,
             "plan.plan_not_found", {"plan_name": "fehlt"}, "wurde nicht gefunden", "was not found"),
        ):
            with self.subTest(code=code):
                details = []
                for locale, text in (("de", deutsch), ("en", englisch)):
                    result, _, response = self.api(method, url, data, headers={"cookie": cookie + locale})
                    self.assertEqual(result, status, response)
                    self.assertEqual(response["message"]["code"], f"msg.{code}")
                    self.assertEqual(response["message"]["params"], params)
                    self.assertIn(text, response["message"]["text"])
                    details.append(response["detail"])
                self.assertEqual(*details)
        self.assertEqual(pfad.read_bytes(), original)

    def test_profil_und_wettermeldungen_mit_stabilem_status(self):
        revision = profile.revision(self.d)
        falsch = copy.deepcopy(self.d)
        falsch["profile"]["offen"]["titel"] = ""
        profil = {"konfiguration": falsch, "revision": revision}
        cookie = f"{profile.COOKIE}={profile.admin_cookie()}; kc_sprache2="
        for locale in ("de", "en"):
            header = {"cookie": cookie + locale}
            for daten, code, params in (
                (profil, "title_length", {"profile_id": "offen", "max_length": 200}),
                ({**profil, "konfiguration": {}}, "save_request_invalid", {}),
                ({**profil, "konfiguration": self.d, "revision": "veraltet"}, "changed_reload", {}),
            ):
                status, _, r = self.api("POST", "/api/admin/profile", daten, headers=header)
                self.assertEqual(status, 409 if code == "changed_reload" else 400, r)
                self.assertEqual(r["message"]["code"], f"msg.teaching_profile.{code}")
                self.assertEqual(r["message"]["params"], params)
            status, _, r = self.api("POST", "/api/antrieb", {"name": "Ungültig", "werte": {}}, headers=header)
            self.assertEqual(status, 400, r)
            self.assertEqual(r["message"]["code"], "msg.forcing.profile_name_invalid")
            self.assertEqual(r["message"]["params"], {"max_length": 24, "reserved_name": "hot_day"})
            erwartet = "Profilname" if locale == "de" else "profile name"
            self.assertIn(erwartet, r["message"]["text"])
        self.assertEqual(self.pfad.read_bytes(), profile.VORLAGE.read_bytes())    # abgelehnt: Datei unverändert

    def test_rezept_vor_bau_anzeigen_download_und_projektgrenze(self):
        code, _, d = self.api("POST", "/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist"}))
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

    def test_gespeichertes_rezept_strukturmeldungen_de_und_en(self):
        from klimacheck_core import fallrezept

        status, _, d = self.api("POST", "/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist"}))
        self.assertEqual(status, 200, d)
        fall = d["fall"]
        job = self.sp.k.jobs / fall
        datei = job / f"{fall}_rezept.json"
        wetter = Path(d["rezept"]["eingaben"]["antrieb"])
        original = wetter.read_bytes()
        faelle = (
            (lambda r: r["rechnung"].pop("winddamp"), "fields_incomplete",
             {"section": "simulation", "expected_fields": sorted(fallrezept.VORGABEN)},
             "Recheneinstellungen", "Simulation settings"),
            (lambda r: r.update(version=99), "version_unsupported", {"version": 99},
             "Fallrezeptversion 99", "Case recipe version 99"),
            (lambda r: r.update(fall="ungültig"), "case_id_invalid", {"max_length": 80},
             "Fallkennung", "case ID"),
            (lambda r: r["eingaben"].update(paket=None), "base_and_forcing_required", {},
             "eine Modellbasis", "one model base"),
            (lambda r: r["eingaben"].update(paket=None, quelle="static.nc", szenario="variante.json"),
             "scenario_requires_site_package", {}, "Standortpaket", "site package"),
            (lambda r: r["projekt"].update(kennung=""), "project_ids_missing", {},
             "Projekt-, Domain- und Szenariokennung", "project, domain and scenario IDs"),
            (lambda r: r["laufkennzeichnung"].update(domain="fremd"), "domain_conflicts_run_label", {},
             "Domain in der Laufkennzeichnung", "domain in the run label"),
            (lambda r: r.update(ausgabe={"profil": "unbekannt"}), "output_profile_unknown",
             {"output_profile": "unbekannt"}, "Ausgabeprofil unbekannt", "Output profile unbekannt"),
            (lambda r: r["notizen"].update(standort_id=3), "notes_invalid", {},
             "Zusatzangaben", "annotations"),
            (lambda r: r["notizen"].update(standort_id="fremd"), "conflicts_project_assignment",
             {"field": "annotations.site_id"}, "Standortkennung", "Site ID"),
            (lambda r: r["ausfuehrung"].update(palmrun=""), "execution_incomplete", {},
             "Angaben zur Ausführung", "execution settings"),
            (lambda r: r["pruefsummen"].update({"quelle.nc": "abc"}), "input_checksums_invalid", {},
             "Prüfsummen", "input checksums"),
            (lambda r: r["laufkennzeichnung"].pop("tags"), "run_label_incomplete", {},
             "Zweck oder die Tagliste", "purpose or tag list"),
            (lambda r: r["laufkennzeichnung"].update(version=9), "run_label_invalid", {},
             "Laufkennzeichnung ist ungültig", "run label is invalid"),
        )
        for aendern, code, params, deutsch, englisch in faelle:
            with self.subTest(code=code):
                rezept = copy.deepcopy(d["rezept"])
                aendern(rezept)
                datei.write_text(json.dumps(rezept), encoding="utf-8")
                gespeichert = datei.read_bytes()
                details = []
                for sprache, text in (("de", deutsch), ("en", englisch)):
                    status, _, antwort = self.api("GET", f"/api/fall/rezept?fall={fall}",
                                                   headers={"cookie": f"kc_sprache2={sprache}"})
                    self.assertEqual(status, 400, antwort)
                    meldung = antwort["message"]
                    self.assertEqual((meldung["code"], meldung["params"]), (f"msg.case_recipe.{code}", params))
                    self.assertIn(text, meldung["text"])
                    self.assertNotIn(str(self.r), json.dumps(antwort))
                    details.append(antwort["detail"])
                self.assertIsInstance(details[0], str)
                self.assertEqual(*details)
                self.assertEqual(datei.read_bytes(), gespeichert)
                self.assertEqual(wetter.read_bytes(), original)

    def test_rezeptdatei_fehlend_oder_unlesbar_auf_allen_rezeptwegen(self):
        status, _, d = self.api("POST", "/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist"}))
        self.assertEqual(status, 200, d)
        fall = d["fall"]
        job = self.sp.k.jobs / fall
        datei = job / f"{fall}_rezept.json"
        wetter = Path(d["rezept"]["eingaben"]["antrieb"])
        original = wetter.read_bytes()
        for roh, code, deutsch, englisch in (
            (None, "recipe_file_missing", "fehlt", "was not found"),
            (b'{"version":', "recipe_file_unreadable", "ungültiges JSON", "invalid JSON"),
        ):
            if roh is None:
                datei.unlink()
            else:
                datei.write_bytes(roh)
            for methode, url, daten in (
                ("GET", f"/api/fall/rezept?fall={fall}", None),
                ("GET", f"/api/fall/rezept/datei?fall={fall}", None),
                ("POST", "/api/fall/ausfuehren", {"fall": fall, "sha256": d["sha256"]}),
                ("POST", "/api/fall/formular", {"fall": fall, "sha256": d["sha256"], "standort": "hof",
                                                "szenario": "ist", "rechnung": {}}),
            ):
                for sprache, text in (("de", deutsch), ("en", englisch)):
                    with self.subTest(code=code, url=url, sprache=sprache):
                        with patch.object(self.sp, "protokolliere") as protokoll:
                            status, _, antwort = self.api(methode, url, daten,
                                                           headers={"cookie": f"kc_sprache2={sprache}"})
                        self.assertEqual(status, 400, antwort)
                        meldung = antwort["message"]
                        params = {"file_name": datei.name}
                        self.assertEqual((meldung["code"], meldung["params"]), (f"msg.case_recipe.{code}", params))
                        self.assertIn(text, meldung["text"])
                        self.assertNotIn(str(self.r), json.dumps(antwort))
                        daten_im_log = protokoll.call_args.kwargs
                        self.assertEqual("nur_protokoll" in daten_im_log, roh is not None)
            self.assertEqual(wetter.read_bytes(), original)
            self.assertFalse((job / "INPUT").exists())
            self.assertEqual(set(self.sp.k.jobs.iterdir()), {job})
            self.assertEqual(datei.read_bytes() if datei.is_file() else None, roh)

    def test_rezeptformular_kennzeichnung_und_wetter_de_und_en(self):
        basis = {"standort": "hof", "szenario": "ist", "rechnung": {}}
        faelle = (
            ({"zweck": "x" * 81}, "case_recipe.run_label_text_length", {"field": "purpose", "max_length": 80},
             "Zweck", "Purpose"),
            ({"tags": ["<tag>"]}, "case_recipe.run_label_text_invalid", {"field": "tag"}, "Steuerzeichen", "control characters"),
            ({"tags": ["tag"] * 21}, "case_recipe.run_label_too_many_tags", {"max_count": 20}, "20 Einträge", "20 entries"),
            ({"wetter": {"anderes_feld": 1}}, "forcing.ideal_day_unknown_fields", {"fields": ["anderes_feld"]},
             "unbekannte Felder", "unknown fields"),
            ({"wetter": {"wind_10m": " stark "}}, "forcing.values_not_finite", {}, "endliche Zahlen", "finite numbers"),
        )
        for payload, code, params, deutsch, englisch in faelle:
            with self.subTest(code=code):
                for sprache, text in (("de", deutsch), ("en", englisch)):
                    status, _, antwort = self.api("POST", "/api/fall/formular", {**basis, **payload},
                                                   headers={"cookie": f"kc_sprache2={sprache}"})
                    self.assertEqual(status, 400, antwort)
                    meldung = antwort["message"]
                    self.assertEqual((meldung["code"], meldung["params"]), (f"msg.{code}", params))
                    self.assertIn(text, meldung["text"])
        self.assertFalse(any(self.sp.k.jobs.glob("*")))

    def test_rezept_kopieren_verweigert_geaenderte_eingaben(self):
        basis = {"standort": "hof", "szenario": "ist", "rechnung": {}}
        status, _, d = self.api("POST", "/api/fall/formular", basis)
        self.assertEqual(status, 200, d)
        fall = d["fall"]
        job = self.sp.k.jobs / fall
        wetter = Path(d["rezept"]["eingaben"]["antrieb"])
        wetter.write_bytes(wetter.read_bytes() + b"\n")
        vorher = {p.name: p.read_bytes() for p in job.iterdir() if p.is_file()}
        daten = {**basis, "fall": fall, "sha256": d["sha256"]}
        for sprache, text in (("de", f"Eingaben seit Rezeptvorbereitung verändert: {wetter.name}"),
                              ("en", f"Input files have changed since the recipe was prepared: {wetter.name}")):
            status, _, antwort = self.api("POST", "/api/fall/formular", daten,
                                           headers={"cookie": f"kc_sprache2={sprache}"})
            self._pruefe_rezept_dateimeldung(status, antwort, "inputs_changed", {"inputs": [wetter.name]},
                                           f"Eingaben seit Rezeptvorbereitung verändert: {wetter.name}", text)
        self.assertEqual(set(self.sp.k.jobs.iterdir()), {job})
        self.assertEqual({p.name: p.read_bytes() for p in job.iterdir() if p.is_file()}, vorher)

    def test_rezept_meldet_ungueltiges_szenario_de_und_en(self):
        from klimacheck_core import fallrezept

        kaputt = self.r / "variante.json"
        kaputt.write_text('{"massnahmen": 42}', encoding="utf-8")
        vorbereiten = fallrezept.vorbereiten

        def mit_szenario(**kwargs):
            return vorbereiten(**{**kwargs, "eingaben": {**kwargs["eingaben"], "szenario": kaputt}})

        for sprache, text in (("de", "Das Szenario im Fallrezept ist ungültig."),
                              ("en", "The scenario in the case recipe is invalid.")):
            with patch.object(fallrezept, "vorbereiten", side_effect=mit_szenario):
                status, _, antwort = self.api("POST", "/api/fall/formular",
                                               formular_koerper({"standort": "hof", "szenario": "ist"}),
                                               headers={"cookie": f"kc_sprache2={sprache}"})
            self._pruefe_rezept_dateimeldung(status, antwort, "scenario_invalid", {}, "Ungültiges Szenario", text)

    def _pruefe_rezept_dateimeldung(self, status, antwort, code, params, detail, text):
        self.assertEqual(status, 400, antwort)
        self.assertEqual(antwort["detail"], detail)
        self.assertEqual(antwort["message"], {"code": f"msg.case_recipe.{code}", "params": params, "text": text})
        self.assertNotIn(str(self.r), json.dumps(antwort))

    def test_rezept_dateifehler_beim_ausfuehren(self):
        # je Fall ein eigenes Ensemble-Mitglied: gleiche Parameter ergäben denselben Lauf (Laufkennung, 29.12.2026)
        faelle = [(s, u) for s in ("de", "en") for u in ("eingabe_fehlt", "eingaben_veraendert", "rezept_veraendert")]
        for nr, (sprache, ursache) in enumerate(faelle):
                with self.subTest(sprache=sprache, ursache=ursache):
                    status, _, d = self.api("POST", "/api/fall/formular",
                                            formular_koerper({"standort": "hof", "szenario": "ist", "ensemble": nr}))
                    self.assertEqual(status, 200, d)
                    wetter = Path(d["rezept"]["eingaben"]["antrieb"])
                    if ursache == "eingabe_fehlt":
                        wetter.unlink()
                        code, params = "input_file_missing", {}
                        detail = de = "Erforderliche Eingabedatei fehlt"
                        en = "A required input file is missing"
                        http, _, meldung = self.api("GET", f"/api/fall/rezept?fall={d['fall']}",
                                                   headers={"cookie": f"kc_sprache2={sprache}"})
                        self._pruefe_rezept_dateimeldung(http, meldung, code, params, detail, en if sprache == "en" else de)
                    elif ursache == "eingaben_veraendert":
                        paket = Path(d["rezept"]["eingaben"]["paket"]) / "paket.json"
                        for datei in (wetter, paket):
                            datei.write_bytes(datei.read_bytes() + b"\n")
                        dateinamen = [wetter.name, paket.name]
                        liste = ", ".join(dateinamen)
                        code, params = "inputs_changed", {"inputs": dateinamen}
                        detail = de = f"Eingaben seit Rezeptvorbereitung verändert: {liste}"
                        en = f"Input files have changed since the recipe was prepared: {liste}"
                    else:
                        rezept = wetter.with_name(f"{d['fall']}_rezept.json")
                        rezept.write_bytes(rezept.read_bytes() + b"\n")
                        code, params = "changed_since_preparation", {}
                        detail = "Fallrezept seit Vorbereitung verändert; neue Vorbereitung erforderlich"
                        de = "Das Fallrezept wurde seit der Vorbereitung verändert. Bitte erneut vorbereiten."
                        en = "The case recipe has changed since it was prepared. Prepare it again."
                    with patch("klimacheck_web.speicher.subprocess.run") as bau:
                        status, _, antwort = self.api("POST", "/api/fall/ausfuehren", {"fall": d["fall"], "sha256": d["sha256"]},
                                                      headers={"cookie": f"kc_sprache2={sprache}"})
                        bau.assert_not_called()
                    self._pruefe_rezept_dateimeldung(status, antwort, code, params, detail, en if sprache == "en" else de)

    def test_rezept_dateifehler_beim_vorbereiten(self):
        from copy import deepcopy
        from klimacheck_core import fallrezept as fr

        neues_wetter = self.r / "wetter_neu.json"
        neues_wetter.write_text('{"werte": {"wind_10m": 9}}', encoding="utf-8")
        vorbereiten, speichern = fr.vorbereiten, fr.speichern
        for sprache in ("de", "en"):
            for ursache in ("basis_fehlt", "eingabe_eingefroren", "rezept_eingefroren"):
                with self.subTest(sprache=sprache, ursache=ursache):
                    bestand = []

                    def mit_eingabefehler(**kwargs):
                        eingaben = kwargs["eingaben"].copy()
                        if ursache == "basis_fehlt":
                            eingaben["paket"] = str(self.r / "fehlende_basis")
                        elif ursache == "eingabe_eingefroren":
                            wetter = Path(eingaben["antrieb"])
                            bestand.append((wetter, wetter.read_bytes()))
                            eingaben["antrieb"] = str(neues_wetter)
                        return vorbereiten(**{**kwargs, "eingaben": eingaben})

                    def mit_rezeptkonflikt(d):
                        if ursache == "rezept_eingefroren":
                            alt = deepcopy(d)
                            alt["rechnung"]["von"] -= 1
                            p = speichern(alt)
                            bestand.append((p, p.read_bytes()))
                        return speichern(d)

                    with patch.object(fr, "vorbereiten", side_effect=mit_eingabefehler), \
                            patch.object(fr, "speichern", side_effect=mit_rezeptkonflikt), \
                            patch.object(self.sp, "protokolliere") as protokoll:
                        status, _, antwort = self.api("POST", "/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist"}),
                                                      headers={"cookie": f"kc_sprache2={sprache}"})
                    protokolldaten = {}
                    if ursache == "basis_fehlt":
                        code, params = "base_missing", {}
                        detail = de = "Basis des Fallrezepts fehlt"
                        en = "The base input for the case recipe is missing"
                    else:
                        (p, vorher), = bestand
                        params = {"file_name": p.name}
                        protokolldaten["nur_protokoll"] = {"path": str(p)}
                        self.assertEqual(p.read_bytes(), vorher)
                        if ursache == "eingabe_eingefroren":
                            code = "frozen_file_differs"
                            detail = f"Eingefrorene Eingabe unterscheidet sich: {p.name}"
                            de = f"Bereits eingefrorene Eingabedatei unterscheidet sich: {p.name}"
                            en = f"A frozen input file differs from the new input: {p.name}"
                        else:
                            code = "frozen_recipe_differs"
                            detail = de = f"Bereits eingefrorenes Fallrezept unterscheidet sich: {p.name}"
                            en = f"The frozen case recipe differs from the new recipe: {p.name}"
                    self._pruefe_rezept_dateimeldung(status, antwort, code, params, detail, en if sprache == "en" else de)
                    protokoll.assert_any_call("abgelehnt", code=f"msg.case_recipe.{code}", params=params, **protokolldaten)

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
        for sprache, text in (("de", "Der gespeicherte Domainzustand wurde verändert"),
                              ("en", "The saved domain state has changed")):
            code, _, antwort = self.api("POST", "/api/modell/export", {"fall": "alt", "art": "domain"},
                                         headers={"cookie": f"kc_sprache2={sprache}"})
            self.assertEqual(code, 400)
            self.assertEqual(antwort["detail"], "Gespeicherter Domainzustand verändert; Export gesperrt")
            self.assertEqual(antwort["message"]["code"], "msg.export.domain_changed")
            self.assertEqual(antwort["message"]["params"], {})
            self.assertIn(text, antwort["message"]["text"])
        p = self.schule()
        p["rechte"] = [r for r in p["rechte"] if r != "exportieren"]
        profile.Profile(self.pfad).speichern(self.d)
        with patch("klimacheck_web.modellexport.schreiben") as schreiben:
            self.assertEqual(self.api("POST", "/api/modell/export", {"fall": "alt", "art": "gpkg"})[0], 403)
            schreiben.assert_not_called()

    def test_wartegruende_und_startfehler_ueber_api(self):
        from klimacheck_core.meldungen import Meldung, prozesszeile
        from klimacheck_core.ressourcen import GIB, WAITING, Grenzen, wartemarker, zulassung

        job = self.job()
        pfad = "/api/lauf?fall=alt"
        del self.sp.lauf_status  # Die Job-Fixture ersetzt die Diagnose durch einen festen Status.
        (job / "starten.pid").write_text("4242")
        wartemarker(job / WAITING, {"reasons": [], "message": {
            "code": "msg.run.waiting_for_check", "params": {}}})
        with patch("klimacheck_core.ressourcen.prozesskennung", return_value="lebend"):
            for sprache, text in (("de", "Warte auf Ressourcenprüfung."), ("en", "Waiting for the resource check.")):
                code, _, status = self.api("GET", pfad, headers={"cookie": f"kc_sprache2={sprache}"})
                self.assertEqual(code, 200)
                self.assertEqual(status["hinweis"], text)
                self.assertEqual(status["message"]["text"], text)
            bild = {"physische_kerne": 8, "belegte_kerne": 5, "ram_gesamt": 64*GIB,
                    "ram_verfuegbar": 16*GIB, "ram_offen_reserviert": 0}
            info = zulassung(bild, Grenzen(), 4)   # 5+4 > 8 Kerne (ohne Abzug, creu 27.12.2026)
            wartemarker(job / WAITING, {"reasons": info["reasons"]})
            for sprache, text in (("de", "belegt"), ("en", "in use")):
                code, _, status = self.api("GET", pfad, headers={"cookie": f"kc_sprache2={sprache}"})
                self.assertEqual((code, status["zustand"]), (200, "wartet"))
                self.assertEqual([m["code"] for m in status["reasons"]],
                                 ["msg.run.wait_cores", "msg.run.wait_ram"])
                self.assertEqual(status["reasons"][0]["params"], {"cores_busy": 5, "cores": 4, "budget": 8})
                self.assertIn(text, status["reasons"][0]["text"])
        (job / WAITING).unlink()
        (job / "ABGEBROCHEN").touch()
        (job / "starten.log").write_text(prozesszeile(Meldung(
            "msg.run.cores_exceed_budget", "Anforderung überschreitet Budget", cores=8, budget=6)))
        code, _, status = self.api("GET", pfad, headers={"cookie": "kc_sprache2=en"})
        self.assertEqual((code, status["zustand"]), (200, "abgebrochen"))
        self.assertEqual(status["message"], {"code": "msg.run.cores_exceed_budget",
            "params": {"cores": 8, "budget": 6}, "text": "This run requires 8 cores. The machine allows at most 6."})

    def test_neuigkeiten_meldungen_und_ausgangsentwurf_in_beiden_sprachen(self):
        pfad = "/api/admin/neuigkeiten"
        admin_cookie = f"{profile.COOKIE}={profile.admin_cookie()}"

        def aufruf(methode, sprache, daten=None):
            return asyncio.run(asgi_getaktet(self.server.app, methode, pfad, daten,
                                    f"{admin_cookie}; kc_sprache2={sprache}"))

        de, en = (aufruf("GET", sprache)[2] for sprache in ("de", "en"))
        self.assertEqual(de["revision"], en["revision"])
        self.assertEqual(en["konfiguration"]["entwurf"]["titel"], "Your scenarios and protected references")
        entwurf = {"titel": "Hinweis", "text": "Mit Bäumen", "link": ""}
        basis = {"entwurf": entwurf, "revision": de["revision"], "aktion": "entwurf"}
        for daten, code, schluessel, params, englisch in (
            ({**basis, "entwurf": {**entwurf, "titel": 3}}, 400, "msg.common.text_required",
             {"field": "news.title"}, "Announcement title must be text."),
            ({**basis, "entwurf": {**entwurf, "link": "/fremd"}}, 400, "msg.news.help_link_invalid",
             {}, "The help link must point to /hilfe"),
            ({**basis, "revision": "veraltet"}, 409, "msg.news.changed_reload",
             {}, "The announcements have changed."),
        ):
            vorher = aufruf("POST", "de", daten)
            status, _, antwort = aufruf("POST", "en", daten)
            self.assertEqual((vorher[0], status), (code, code))
            self.assertEqual(vorher[2]["detail"], antwort["detail"])
            self.assertEqual(antwort["message"]["code"], schluessel)
            self.assertEqual(antwort["message"]["params"], params)
            self.assertIn(englisch, antwort["message"]["text"])
        self.assertFalse(self.server.neuigkeiten_speicher().datei.exists())
        self.assertEqual(aufruf("POST", "en", basis)[0], 200)
        self.assertEqual(aufruf("GET", "en")[2]["konfiguration"]["entwurf"], entwurf)

    def test_vorgaben_einheitlich_und_wassertemperatur_nur_im_wetter(self):
        # DECISIONS 21.12., Entscheidungen 1, 2 und 6; sonne_ab 1,5 nach S0-9 (ersetzt 30)
        from klimacheck_core.fallrezept import VORGABEN
        meta = self.api("GET", "/api/fall/formular", admin=True)[2]
        # vorlauf_verfahren None = Vorgabe nach Antriebsart (Projektleiter 21.12.2026, S0-4)
        for k, v in dict(von=9, winddamp=False, baeume_weglassen=True, sonne_ab=1.5, puffer=2.0,
                         vorlauf_verfahren=None).items():
            with self.subTest(feld=k):
                # winddamp im Fall-Modell None = Vorgabe der Pufferart (gleichmäßig ein, sonst aus; creu 25.12.2026)
                fall = None if k == "winddamp" else v
                self.assertEqual((VORGABEN[k], profile.RECHNUNG[k], self.server.Fall.model_fields[k].default,
                                  meta["vorgaben"][k]), (v, v, fall, v))
        # Formular (Wert beim Abwählen der Automatik) und Rechenprofile mit derselben Sonnenschwelle
        static = Path(__file__).resolve().parents[1] / "klimacheck_web" / "static"
        self.assertIn("key==='sonne_ab'?'1.5'", (static / "fallformular.js").read_text(encoding="utf-8"))
        js = (static / "fallformular.js").read_text(encoding="utf-8")
        from klimacheck_core.fallrezept import VORLAUF_VORGABE
        self.assertEqual(VORLAUF_VORGABE, {"messreihe": "wettergang", "idealtag": "extreme"})
        self.assertIn("ui.case_form.spinup_air.default_series','Vorgabe für Messreihen: Wettergang angleichen'", js)
        self.assertIn("ui.case_form.spinup_air.default_ideal','Vorgabe für Idealtage: Extreme treffen'", js)
        # die Hauptseite hat kein eigenes Sonnenfeld mehr (Auftrag „Ein Formular“ Teil 2, creu 25.12.2026)
        self.assertNotIn('id="sonneab"', (static / "index.html").read_text(encoding="utf-8"))
        rp = json.loads((profile.REPO / "site/gemeinsam/rechenprofile.json").read_text(encoding="utf-8"))
        self.assertEqual({k: v["sonne_ab"] for k, v in rp.items() if isinstance(v, dict) and v.get("sonne_ab") is not None},
                         dict.fromkeys(("oberflaeche_standard", "les_standard", "les_gleichmaessig"), 1.5))
        # Rauschprofile entfallen (Projektleiter 22.12.2026): Rauschen in die Ensemble-Rezeptserie (STATE.md)
        self.assertFalse({"les_rauschen_e1", "les_rauschen_e2"} & set(rp))
        # Vorlaufdauer: eine Vorgabe 24 h für alle Rechenarten (S0-8), keine Sonderzahl für RANS im Formular
        from klimacheck_core.palm_parameter import FELDER
        self.assertEqual(FELDER["surface_spinup_h"]["standard"], 24)
        self.assertNotIn("modell==='rans'?6", (static / "fallformular.js").read_text(encoding="utf-8"))
        self.assertIsNone(VORGABEN["wasser_temperatur"])
        self.assertNotIn("wasser_annahme_c", meta)
        schritte = [{"baustein": b, "titel": b, "text": "", "grafik": ""} for b in ("ueberblick", "pruefen")]
        profile.assistent_pruefen({"titel": "T", "einleitung": "", "schritte": schritte,
                                   "beschriftungen": {"wasser_t": "Teichtemperatur"}})
        with self.assertRaises(profile.Strukturfehler):
            profile.assistent_pruefen({"titel": "T", "einleitung": "", "schritte": schritte,
                                       "beschriftungen": {"wasser_temperatur_x": "Unbekannt"}})

    def _gesamtreihe(self, kopf=None, wind=0.3):
        """TRY-Gesamtreihe unter gemeinsam/klima (nur gemessener Wind, sofern kopf nichts anderes setzt)."""
        import datetime as dt
        k = self.r / "gemeinsam" / "klima" / "try" / "z" / "reihen" / "ganz"
        k.mkdir(parents=True, exist_ok=True)
        t0 = dt.datetime(2015, 7, 1, 1)
        st = [{"modellzeit": (t0 + dt.timedelta(hours=h)).isoformat(), "utc": (t0 + dt.timedelta(hours=h - 1)).isoformat(),
               "t_c": 20.0, "rh": 60.0, "wind_gemessen": wind, "wind": wind, "richtung_gemessen": 90.0, "p_hpa": 1000.0}
              for h in range(10 * 24)]
        (k / "ganz_protokoll.json").write_text(json.dumps({"quelle": {"art": "TRY"}, "station": "TRY x", "gesamt": True,
            "richtung": 180.0, "tage": [f"2015-07-{d:02d}" for d in range(3, 10)], "stunden": st, **(kopf or {})}))
        (k / "HERKUNFT.md").write_text("TRY x")
        return "gemeinsam/klima/try/z/reihen/ganz/ganz_protokoll.json"

    def test_altes_profil_mit_utc_versatz_bleibt_lesbar(self):
        """Punkt 7 (creu 24.12.2026): ein Lehrprofil, das utc_versatz als Vorgabe und als veränderbar nennt, bleibt
        lesbar; der Eintrag gilt nicht mehr (kein Feld, keine Vorgabe), den Versatz bestimmt die Paketzeitzone."""
        from klimacheck_web.speicher import Speicher
        p = self.d["profile"]["offen"]
        p["rechnung"]["werte"] = {**(p["rechnung"].get("werte") or {}), "utc_versatz": 1}
        p["rechnung"]["veraenderbar"] = list(Speicher.EINSTELLUNGEN) + ["utc_versatz"]
        self.pfad.write_text(json.dumps(self.d, ensure_ascii=False), encoding="utf-8")   # Datei wie früher gespeichert
        code, _, meta = self.api("GET", "/api/fall/formular")
        self.assertEqual(code, 200, meta)
        self.assertNotIn("utc_versatz", meta["vorgaben"])
        self.assertNotIn("utc_versatz", meta["veraenderbar"])
        body = dict(standort="hof", szenario="ist", antrieb="heisser_tag",
                    rechnung={**meta["vorgaben"], "tag": "2026-07-20", "sonne_ab": None})
        code, _, d = self.api("POST", "/api/fall/formular", body)
        self.assertEqual(code, 200, d)
        self.assertEqual(d["rezept"]["rechnung"]["utc_versatz"], 2)        # Zone, nicht der alte Profilwert 1

    def test_kopie_mit_vorgabe_mindestwind_bei_festem_profilwert(self):
        """Korrekturauftrag S1 (Punkt 2): wind_min im Profil fest auf null; das Rezept hält die aufgelöste Vorgabe als
        Zahl. Unveränderte Kopie: 200, Zahl der Vorlage, Reihenkopie bytegleich; geänderter Mindestwind und Vorlage
        mit eigenem Wert („rezept“) weiter abgelehnt."""
        from klimacheck_web.speicher import Speicher
        kennung = self._gesamtreihe()
        p = self.d["profile"]["offen"]
        p["rechnung"]["veraenderbar"] = [k for k in Speicher.EINSTELLUNGEN if k != "wind_min"]
        profile.Profile(self.pfad).speichern(self.d)
        meta = self.api("GET", "/api/fall/formular")[2]
        self.assertNotIn("wind_min", meta["veraenderbar"])
        for modus, zahl in (("les", 0.0), ("oberflaeche", 0.5)):
            with self.subTest(modus=modus):
                body = dict(standort="hof", szenario="ist", antrieb=None, antrieb_reihe=kennung,
                            rechnung={**meta["vorgaben"], "modus": modus, "tag": "2015-07-05", "wind_min": None,
                                      "boden_quelle": "hostrada"})
                code, _, d = self.api("POST", "/api/fall/formular", body)
                self.assertEqual(code, 200, d)
                self.assertEqual(d["rezept"]["rechnung"]["wind_min"], zahl)
                kopie = self.sp.k.jobs / d["fall"] / f"{d['fall']}_antrieb_reihe.json"
                # Kopie mit anderer Transpiration: gleiche Parameter ergäben denselben Lauf (Laufkennung, 29.12.2026)
                copie = dict(body, fall=d["fall"], sha256=d["sha256"],
                             rechnung={**_formularrechnung(d["rezept"]["rechnung"]),
                                       "transpiration": not d["rezept"]["rechnung"]["transpiration"]})
                code, _, neu = self.api("POST", "/api/fall/formular", copie)
                self.assertEqual(code, 200, neu)
                self.assertEqual(neu["rezept"]["rechnung"]["wind_min"], zahl)
                neu_kopie = self.sp.k.jobs / neu["fall"] / f"{neu['fall']}_antrieb_reihe.json"
                self.assertEqual(neu_kopie.read_bytes(), kopie.read_bytes())
                webprofil = json.loads((self.sp.k.jobs / neu["fall"] / f"{neu['fall']}_webprofil.json").read_text())
                self.assertIsNone(webprofil["einstellungen"]["wind_min"])
                code, _, r = self.api("POST", "/api/fall/formular",
                                      dict(copie, rechnung={**copie["rechnung"], "wind_min": zahl + 1.0}))
                self.assertEqual(code, 403, r)                                  # geänderter Mindestwind
        # Vorlage mit eigenem Mindestwind (Herkunft „rezept“), angelegt ohne Profil
        v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=str(self.r / kennung),
                                     modus="oberflaeche", wind_min=1.0, boden_quelle="hostrada")
        rz = self.sp.fall_rezept(v["fall"])
        code, _, r = self.api("POST", "/api/fall/formular", dict(standort="hof", szenario="ist", fall=v["fall"],
                              sha256=rz["sha256"], rechnung=_formularrechnung(rz["rezept"]["rechnung"])))
        self.assertEqual((code, r["message"]["code"]), (403, "msg.teaching_profile.setting_fixed"), r)

    def _profil_wind_min_fest(self, wert):
        from klimacheck_web.speicher import Speicher
        p = self.d["profile"]["offen"]
        p["rechnung"]["veraenderbar"] = [k for k in Speicher.EINSTELLUNGEN if k != "wind_min"]
        p["rechnung"]["werte"] = {**p["rechnung"]["werte"], "wind_min": wert}
        profile.Profile(self.pfad).speichern(self.d)

    def _vorlage(self, kennung, modus, wind_min=None, **rechnung):
        meta = self.api("GET", "/api/fall/formular")[2]
        body = dict(standort="hof", szenario="ist", antrieb=None, antrieb_reihe=kennung,
                    rechnung={**meta["vorgaben"], "modus": modus, "tag": "2015-07-05", "wind_min": wind_min,
                              "boden_quelle": "hostrada", **rechnung})
        code, _, d = self.api("POST", "/api/fall/formular", body)
        self.assertEqual(code, 200, d)
        return body, d

    def _jobs(self):
        return sorted(x.name for x in self.sp.k.jobs.iterdir())

    # Korrektur 2 zu S1 (Punkt 1): fester Profilwert w zählt nur, wenn mindestwind(w, Rechenart der Kopie) die Zahl
    # der Kopie ergibt; die Reihenkopie wird für die Prüfung nicht gelesen. Messwind durchgehend 0,1 m/s.
    def _kopie(self, body, d, **rechnung):
        # Die Kopie ändert die Transpiration (sofern nicht angegeben): mit denselben Parametern gäbe es keinen
        # zweiten Lauf (Laufkennung, creu 29.12.2026); auf Mindestwind und Reihenkopie wirkt sie nicht.
        anders = {"transpiration": not d["rezept"]["rechnung"]["transpiration"]}
        return self.api("POST", "/api/fall/formular", dict(body, fall=d["fall"], sha256=d["sha256"],
                        rechnung={**_formularrechnung(d["rezept"]["rechnung"]), **anders, **rechnung}))

    def _webprofil(self, fall):
        return json.loads((self.sp.k.jobs / fall / f"{fall}_webprofil.json").read_text())["einstellungen"]

    def test_kopie_mindestwind_a_unveraendert_fest_null(self):
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        for modus, zahl in (("les", 0.0), ("oberflaeche", 0.5)):
            with self.subTest(modus=modus):
                body, d = self._vorlage(kennung, modus)
                self.assertEqual(d["rezept"]["rechnung"]["wind_min"], zahl)
                # ganz unverändert: derselbe Lauf, kein neuer Jobordner (Laufkennung, 29.12.2026)
                vorher = self._jobs()
                code, _, r = self._kopie(body, d, transpiration=d["rezept"]["rechnung"]["transpiration"])
                self.assertEqual((code, r["message"]["code"], r["message"]["params"]),
                                 (400, "msg.run.same_run_exists", {"case_id": d["fall"]}), r)
                self.assertEqual(self._jobs(), vorher)
                code, _, neu = self._kopie(body, d)
                self.assertEqual(code, 200, neu)
                self.assertEqual(neu["rezept"]["rechnung"]["wind_min"], zahl)
                alt_k = self.sp.k.jobs / d["fall"] / f"{d['fall']}_antrieb_reihe.json"
                neu_k = self.sp.k.jobs / neu["fall"] / f"{neu['fall']}_antrieb_reihe.json"
                self.assertEqual(neu_k.read_bytes(), alt_k.read_bytes())
                self.assertIsNone(self._webprofil(neu["fall"])["wind_min"])

    def test_kopie_mindestwind_b_les_auf_oberflaeche_fest_null(self):
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        body, d = self._vorlage(kennung, "les")
        vorher = self._jobs()
        code, _, r = self._kopie(body, d, modus="oberflaeche")
        self.assertEqual((code, r["message"]["code"]), (403, "msg.teaching_profile.setting_fixed"), r)
        self.assertEqual(self._jobs(), vorher)

    def test_kopie_mindestwind_c_vorlage_les_danach_fest_0(self):
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        body, d = self._vorlage(kennung, "les")
        self.assertEqual(d["rezept"]["rechnung"]["wind_min"], 0.0)
        self._profil_wind_min_fest(0)
        code, _, neu = self._kopie(body, d)
        self.assertEqual(code, 200, neu)
        self.assertEqual(self._webprofil(neu["fall"])["wind_min"], 0)

    def test_kopie_mindestwind_d_eigener_oder_geaenderter_wert_fest_null(self):
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=str(self.r / kennung),
                                     modus="oberflaeche", wind_min=1.0, boden_quelle="hostrada")
        rz = self.sp.fall_rezept(v["fall"])
        code, _, r = self.api("POST", "/api/fall/formular", dict(standort="hof", szenario="ist", fall=v["fall"],
                              sha256=rz["sha256"], rechnung=_formularrechnung(rz["rezept"]["rechnung"])))
        self.assertEqual((code, r["message"]["code"]), (403, "msg.teaching_profile.setting_fixed"), r)
        body, d = self._vorlage(kennung, "oberflaeche")
        code, _, r = self._kopie(body, d, wind_min=0.7)
        self.assertEqual((code, r["message"]["code"]), (403, "msg.teaching_profile.setting_fixed"), r)

    def test_windregel_b1_von_aussen_und_kopie_unter_festem_profil(self):
        """Block B1 mit Nachtrag (DECISIONS W2/W3, creu 23.12.2026), Falltabelle Zeilen 13, 16, 24, 25 und 27:
        Pufferstufe und richtung_regel/puffer_regel weder Vorgabe noch veränderbar; von außen auf allen Wegen
        (Formular neu und Kopie, Formular mit Teilwerten, Hauptseite; mit und ohne Unterrichtsprofil) dieselbe Meldung mit
        demselben Statuscode; neues Rezept ohne Faktor: Meldung. Kopien unter festem Unterrichtsprofil bestimmen die
        Regel selbst, die Profilprüfung bleibt."""
        gesperrt = {"stufe", "richtung_regel", "puffer_regel"}
        for admin in (False, True):
            meta = self.api("GET", "/api/fall/formular", admin=admin)[2]
            self.assertFalse(gesperrt & set(meta["vorgaben"]), meta["vorgaben"])
            self.assertFalse(gesperrt & set(meta["veraenderbar"]))
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        body, d = self._vorlage(kennung, "les")
        self.assertEqual((d["rezept"]["rechnung"]["richtung_regel"], d["rezept"]["rechnung"]["puffer_regel"],
                          d["rezept"]["rechnung"]["stufe"]), ("var", "stetig", None))
        vorher = self._jobs()
        for feld, wert, erwartet in (("richtung_regel", "var", "msg.case_recipe.wind_rule_not_settable"),
                                     ("puffer_regel", "stetig", "msg.case_recipe.wind_rule_not_settable"),
                                     ("richtung_regel", "fix", "msg.case_recipe.wind_rule_not_settable"),
                                     ("stufe", 1, "msg.case_recipe.buffer_level_not_settable"),
                                     ("stufe", 3, "msg.case_recipe.buffer_level_not_settable"),
                                     ("stufe", None, "msg.case_recipe.buffer_level_not_settable"),
                                     ("puffer", None, "msg.case_recipe.buffer_factor_required")):
            with self.subTest(feld=feld, wert=wert):
                for weg, (code, _, r) in (
                        ("formular", self.api("POST", "/api/fall/formular", dict(body, rechnung={**body["rechnung"], feld: wert}))),
                        ("kopie", self._kopie(body, d, **{feld: wert})),
                        ("formular_teilwerte", self.api("POST", "/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist", feld: wert}))),
                        ("hauptseite", self.api("POST", "/api/fall", {"standort": "hof", "szenario": "ist", feld: wert})),
                        ("formular_admin", self.api("POST", "/api/fall/formular",
                                                    formular_koerper({"standort": "hof", "szenario": "ist", feld: wert}), admin=True)),
                        ("hauptseite_admin", self.api("POST", "/api/fall", {"standort": "hof", "szenario": "ist", feld: wert},
                                                      admin=True))):
                    self.assertEqual((weg, code, r["message"]["code"]), (weg, 400, erwartet), r)
        self.assertEqual(self._jobs(), vorher)
        code, _, neu = self._kopie(body, d)                                   # LES → LES unter festem Profil
        self.assertEqual(code, 200, neu)
        self.assertEqual(neu["rezept"]["rechnung"]["richtung_regel"], "var")
        code, _, r = self._kopie(body, d, modus="oberflaeche")                # Profilprüfung unverändert
        self.assertEqual((code, r["message"]["code"]), (403, "msg.teaching_profile.setting_fixed"), r)
        self._profil_wind_min_fest(0.5)                                       # fester Profilwert ≠ 0
        body, d = self._vorlage(kennung, "oberflaeche", wind_min=0.5)
        code, _, neu = self._kopie(body, d)
        self.assertEqual(code, 200, neu)
        self.assertEqual((neu["rezept"]["rechnung"]["richtung_regel"], neu["rezept"]["rechnung"]["puffer_regel"]),
                         ("fix", "stufig"))

    def test_40_gesperrte_felder_mit_falschem_datentyp(self):
        """Falltabelle Zeile 40 (Vierter Nachtrag B1, Mangel M2, creu 23.12.2026): stufe, richtung_regel und
        puffer_regel mit falschem Datentyp ergeben auf allen Wegen (Formular mit Teilwerten, Hauptseite, Formular, Batch; mit
        und ohne Profil) 400 mit der Fachmeldung, keine Typmeldung der Anfrageprüfung; kein neuer Jobordner."""
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        body, d = self._vorlage(kennung, "les")
        vorher = self._jobs()
        for feld, wert, erwartet in (("stufe", "abc", "msg.case_recipe.buffer_level_not_settable"),
                                     ("richtung_regel", 3, "msg.case_recipe.wind_rule_not_settable"),
                                     ("puffer_regel", {}, "msg.case_recipe.wind_rule_not_settable")):
            for admin in (False, True):
                with self.subTest(feld=feld, admin=admin):
                    fall = {"standort": "hof", "szenario": "ist", feld: wert}
                    for weg, (code, _, r) in (
                            ("formular_teilwerte", self.api("POST", "/api/fall/formular", formular_koerper(fall), admin=admin)),
                            ("hauptseite", self.api("POST", "/api/fall", fall, admin=admin)),
                            ("formular", self.api("POST", "/api/fall/formular",
                                                  dict(body, rechnung={**body["rechnung"], feld: wert}), admin=admin)),
                            ("batch", self.api("POST", "/api/batch", {"name": f"b40_{feld}", "standort": "hof",
                                               "eintraege": [{"szenario": "ist", "einstellungen": {feld: wert}}]},
                                               admin=admin))):
                        self.assertEqual((weg, code, (r.get("message") or {}).get("code")), (weg, 400, erwartet), r)
        self.assertEqual(self._jobs(), vorher)
        self.assertFalse((self.sp.k.batches / "b40_stufe").exists())

    def test_kopie_mit_beschaedigter_reihenkopie(self):
        """Korrektur 2 zu S1 (Punkt 1 e): Reihenkopie durch [] ersetzt oder gelöscht: Meldung der Eingabeprüfung,
        kein interner Fehler, kein neuer Jobordner."""
        kennung = self._gesamtreihe(wind=0.1)
        self._profil_wind_min_fest(None)
        for art, code_erwartet in (("leer", "msg.case_recipe.inputs_changed"), ("fehlt", "msg.case_recipe.input_file_missing")):
            with self.subTest(art=art):
                # je Art eine eigene Vorlage (Transpiration), sonst derselbe Lauf (Laufkennung, 29.12.2026)
                body, d = self._vorlage(kennung, "oberflaeche", transpiration=art == "leer")
                kopie = self.sp.k.jobs / d["fall"] / f"{d['fall']}_antrieb_reihe.json"
                if art == "leer":
                    kopie.write_text("[]")
                else:
                    kopie.unlink()
                vorher = self._jobs()
                code, _, r = self.api("POST", "/api/fall/formular", dict(body, fall=d["fall"], sha256=d["sha256"],
                                      rechnung=_formularrechnung(d["rezept"]["rechnung"])))
                self.assertEqual((code, r.get("message", {}).get("code")), (400, code_erwartet), r)
                self.assertEqual(self._jobs(), vorher)

    def test_entfallene_reihe_auf_den_webwegen(self):
        """Korrekturauftrag S1 (Punkt 4, DECISIONS W6): eine mit dem Schnitt 0.2 entfallene Kennung meldet auf
        /api/fall/formular (Teilwerte und volle Vorgaben) und /api/batch series_removed_0_2; unbekannte Kennungen und
        solche mit „..“ weiter series_not_found."""
        alt = "projekte/liebig/klima/try2015_hitze/try2015_hitze_protokoll.json"
        meta = self.api("GET", "/api/fall/formular")[2]
        anfragen = lambda k: (                                                     # noqa: E731
            ("/api/fall/formular", formular_koerper({"standort": "hof", "szenario": "ist", "antrieb_reihe": k, "tag": "2015-07-10",
                                       "boden_quelle": "hostrada"})),
            ("/api/fall/formular", dict(standort="hof", szenario="ist", antrieb=None, antrieb_reihe=k,
                                        rechnung={**meta["vorgaben"], "tag": "2015-07-10", "boden_quelle": "hostrada"})),
            ("/api/batch", {"name": "w6", "standort": "hof", "eintraege": [
                {"szenario": "ist", "einstellungen": {"antrieb_reihe": k, "tag": "2015-07-10", "boden_quelle": "hostrada"}}]}))
        for kennung, code in ((alt, "msg.forcing.series_removed_0_2"),
                              ("projekte/hof/klima/gibtsnicht/gibtsnicht_protokoll.json", "msg.forcing.series_not_found"),
                              ("projekte/hof/klima/../../liebig/klima/try2015_hitze/try2015_hitze_protokoll.json",
                               "msg.forcing.series_not_found")):
            for url, body in anfragen(kennung):
                with self.subTest(kennung=kennung, url=url):
                    status, _, r = self.api("POST", url, body)
                    self.assertEqual((status, r["message"]["code"]), (400, code), r)
                    if code == "msg.forcing.series_removed_0_2":
                        self.assertEqual(r["message"]["params"]["series"], alt)
        self.assertEqual(list(self.sp.k.jobs.glob("*")) if self.sp.k.jobs.exists() else [], [])

    def test_fallformular_speichert_und_prueft_feste_werte(self):
        p = self.schule()
        meta = self.api("GET","/api/fall/formular")[2]
        self.assertEqual(meta["veraenderbar"],[])
        body = dict(standort="hof",szenario="ist",rechnung=meta["vorgaben"],antrieb="heisser_tag")
        code,_,d = self.api("POST","/api/fall/formular",body)
        self.assertEqual(code,200,d)
        copie = dict(body,fall=d["fall"],sha256=d["sha256"],rechnung=_formularrechnung(d["rezept"]["rechnung"]))
        # die festen Werte bestehen die Prüfung; dieselben Parameter sind derselbe Lauf, kein neuer Jobordner
        # (Laufkennung, creu 29.12.2026)
        vorher = sorted(x.name for x in self.sp.k.jobs.iterdir())
        code,_,neu = self.api("POST","/api/fall/formular",copie)
        self.assertEqual((code,neu["message"]["code"],neu["message"]["params"]),
                         (400,"msg.run.same_run_exists",{"case_id":d["fall"]}),neu)
        self.assertEqual(sorted(x.name for x in self.sp.k.jobs.iterdir()),vorher)
        # Oberfläche hat keinen Pufferfaktor (4a-B); eine andere feste Einstellung wird abgelehnt
        self.assertEqual(self.api("POST","/api/fall/formular",dict(copie,rechnung={**copie["rechnung"],
                         "transpiration":not copie["rechnung"]["transpiration"]}))[0],403)
        # utc_versatz ist keine Profileinstellung, sondern bestimmt (Ortszeit, creu 24.12.2026): gleicher Wert gilt,
        # ein abweichender wird abgelehnt, auch unter festem Profil
        self.assertNotIn("utc_versatz", meta["vorgaben"])
        code,_,f = self.api("POST","/api/fall/formular",dict(copie,rechnung={**copie["rechnung"],"utc_versatz":3}))
        self.assertEqual((code,f["message"]["code"]),(400,"msg.local_time.utc_offset_differs"))
        self.assertEqual(self.api("POST","/api/fall/formular",dict(copie,wetter=d["wetter"]))[0],403)
        p["unterricht"]["projekte"] = ["fremd"]
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.api("POST","/api/fall/formular",copie)[0],403)

    def test_kopie_erbt_wassertemperatur_der_vorlage_bei_fester_rechnung(self):
        # DECISIONS 21.12., Entscheidung 6: Kopien erben wasser_temperatur; neue Fälle ohne Vorlage setzen ihn nie.
        self.schule()
        meta = self.api("GET","/api/fall/formular")[2]
        body = dict(standort="hof",szenario="ist",rechnung=meta["vorgaben"],antrieb="heisser_tag")
        code,_,d = self.api("POST","/api/fall/formular",body)
        self.assertEqual(code,200,d)
        alt = self.sp.rezept_kopieren(d["fall"],d["sha256"],{**d["rezept"]["rechnung"],"wasser_temperatur":12.5})
        self.assertEqual(alt["rezept"]["rechnung"]["wasser_temperatur"],12.5)
        rechnung = {k:v for k,v in _formularrechnung(alt["rezept"]["rechnung"]).items() if k != "wasser_temperatur"}
        # Die Kopie erbt 12,5 °C und hat damit dieselben Parameter wie alt: derselbe Lauf (Laufkennung, 29.12.2026).
        # Ohne Erben wäre die Kennung eine andere und die Kopie ein neuer Lauf.
        code,_,neu = self.api("POST","/api/fall/formular",dict(body,fall=alt["fall"],sha256=alt["sha256"],rechnung=rechnung))
        self.assertEqual((code,neu["message"]["code"],neu["message"]["params"]),
                         (400,"msg.run.same_run_exists",{"case_id":alt["fall"]}),neu)
        with self.assertRaises(Meldung) as m:
            self.sp.rezept_kopieren(alt["fall"],alt["sha256"],rechnung)
        self.assertEqual((m.exception.code,m.exception.params),("msg.run.same_run_exists",{"case_id":alt["fall"]}))

    def test_wetter_veraenderbar_aus_echter_serverantwort(self):
        """Nachtrag zu Teil 2 (creu 25.12.2026): antrieb und antrieb_reihe stehen nicht in fallrezept.VORGABEN; bei
        Admin, freiem Profil und Expertenmodus sind sie trotzdem veränderbar, sonst sperrt das Formular die
        Wetterwahl. Feste Profile nennen nur, was sie freigeben; ist nur eines frei, steht nur dieses in der Liste.
        Geprüft an der Antwort von GET /api/fall/formular, VORGABEN bleibt unverändert."""
        from klimacheck_core.fallrezept import VORGABEN
        self.assertFalse({"antrieb", "antrieb_reihe"} & set(VORGABEN))
        wetter = {"antrieb", "antrieb_reihe"}
        faelle = []
        code, _, meta = self.api("GET", "/api/fall/formular", admin=True)
        faelle.append(("admin", code, meta, wetter))
        self.testvorlage = "offen"
        profile.Profile(self.pfad).speichern(self.d)
        code, _, meta = self.api("GET", "/api/fall/formular")
        faelle.append(("frei", code, meta, wetter))
        self.testvorlage = "forschung"                         # Expertenmodus nur als Abweichung am Zugang
        profile.Profile(self.pfad).speichern(self.d)
        self.zugang_cookie()
        from klimacheck_web import zugaenge as za
        datei = self.r / "benutzer_profile.json"
        z = json.loads(datei.read_text())
        z["zugaenge"][self.TESTZUGANG]["abweichungen"] = {"rechte": {"palm_bearbeiten": True}}
        datei.write_text(json.dumps(za.pruefe(z)))
        self._testzugang_schluessel = None
        code, _, meta = self.api("GET", "/api/fall/formular")
        self.assertTrue(meta["palm_bearbeiten"], meta)
        faelle.append(("experte", code, meta, wetter))
        self.testvorlage = "unterricht"
        profile.Profile(self.pfad).speichern(self.d)
        code, _, meta = self.api("GET", "/api/fall/formular")
        faelle.append(("fest", code, meta, set()))
        self.d["profile"]["unterricht"]["rechnung"]["veraenderbar"] = ["antrieb_reihe", "tag"]
        profile.Profile(self.pfad).speichern(self.d)
        code, _, meta = self.api("GET", "/api/fall/formular")
        faelle.append(("nur_reihe", code, meta, {"antrieb_reihe"}))
        for name, code, meta, erwartet in faelle:
            with self.subTest(zugang=name):
                self.assertEqual(code, 200, meta)
                self.assertEqual(wetter & set(meta["veraenderbar"]), erwartet)
                if name in ("admin", "frei", "experte"):              # alle Rechenfelder der Vorgaben bleiben frei
                    self.assertTrue(set(meta["vorgaben"]) <= set(meta["veraenderbar"]),
                                    set(meta["vorgaben"]) - set(meta["veraenderbar"]))

    def test_vorbereiten_entfaellt_und_wettervorgabe_vom_server(self):
        """Auftrag „Ein Formular“ Teil 2 (creu 25.12.2026): POST /api/fall/vorbereiten gibt es nicht mehr, auch
        nicht in der Rechtetabelle; neue Fälle entstehen über /api/fall/formular. Das Formular erhält das Wetter
        eines neuen Falls vom Server (Entscheidung (9)): ohne Profil profile.RECHNUNG, mit Profil dessen Werte."""
        jobs = lambda: sorted(self.sp.k.jobs.glob("*")) if self.sp.k.jobs.exists() else []  # noqa: E731
        vorher = jobs()
        for admin in (False, True):
            code, _, _ = self.api("POST", "/api/fall/vorbereiten", {"standort": "hof", "szenario": "ist"}, admin=admin)
            # ohne Verwaltung lehnt die Rechteprüfung unbekannte Wege ab (403), in der Verwaltung fehlt der Weg (404/405)
            self.assertIn(code, (404, 405) if admin else (403, 404, 405))
        self.assertNotIn(("POST", "/api/fall/vorbereiten"), profile.WEGRECHTE)
        meta = self.api("GET", "/api/fall/formular", admin=True)[2]
        self.assertEqual(meta["wetter_vorgabe"], {"antrieb": profile.RECHNUNG["antrieb"],
                                                   "antrieb_reihe": profile.RECHNUNG["antrieb_reihe"]})
        self.assertEqual(jobs(), vorher)

    def test_neues_rezept_mit_wassertemperatur_abgelehnt(self):
        meta = self.api("GET","/api/fall/formular",admin=True)[2]
        rechnung = {**meta["vorgaben"],"wasser_temperatur":12.5}
        for url,q in (("/api/fall/formular",dict(standort="hof",szenario="ist",rechnung=rechnung,antrieb="heisser_tag")),
                      ("/api/fall",dict(standort="hof",szenario="ist",antrieb="heisser_tag",wasser_temperatur=12.5))):
            with self.subTest(url=url):
                code,_,d = self.api("POST",url,q,admin=True)
                self.assertEqual((code,d["message"]["code"]),(400,"msg.case_recipe.water_temperature_weather_only"))

    def test_formular_wetter_und_detailwerte_ohne_modellstart(self):
        meta = self.api("GET","/api/fall/formular")[2]
        # Ortszeit (creu 24.12.2026): am 20.07. bestimmt die Zeitzone UTC+2; 1 wird abgelehnt, ohne Angabe gilt 2
        body = dict(standort="hof",szenario="ist",rechnung={**meta["vorgaben"],"utc_versatz":1,"sonne_ab":None},antrieb="heisser_tag")
        code,_,d = self.api("POST","/api/fall/formular",body)
        self.assertEqual((code,d["message"]["code"]),(400,"msg.local_time.utc_offset_differs"),d)
        body["rechnung"] = {k:v for k,v in body["rechnung"].items() if k != "utc_versatz"}
        code,_,d = self.api("POST","/api/fall/formular",body)
        self.assertEqual(code,200,d)
        self.assertEqual(d["rezept"]["rechnung"]["utc_versatz"],2)
        copie = dict(body,fall=d["fall"],sha256=d["sha256"],wetter={**d["wetter"],"t_max":39.})
        code,_,neu = self.api("POST","/api/fall/formular",copie)
        self.assertEqual(code,200,neu)
        self.assertEqual(neu["wetter"]["t_max"],39.)
        self.assertEqual(self.api("POST","/api/fall/formular",dict(copie,wetter={**d["wetter"],"rh_max":120.}))[0],400)
        self.assertFalse((self.sp.k.jobs/neu["fall"]/"INPUT").exists())

    def test_entdecken_profil_benoetigt_zugewiesenen_hof(self):
        self.testvorlage = "entdecken"
        profile.Profile(self.pfad).speichern(self.d)
        meta = self.api("GET","/api/fall/formular")[2]
        q = dict(standort="hof",szenario="ist",rechnung=meta["vorgaben"],antrieb="heisser_tag",ablauf="wissenschaft")
        self.assertEqual(self.api("POST","/api/fall/formular",q)[0],403)
        self.d["profile"]["entdecken"]["unterricht"]["projekte"] = ["hof"]
        profile.Profile(self.pfad).speichern(self.d)
        # höhere als die erlaubte Stufe wird abgelehnt (Teil 4a-C D4); ohne Angabe gilt die höchste erlaubte (Einfach)
        self.assertEqual(self.api("POST","/api/fall/formular",q)[2]["message"]["code"],"msg.case_recipe.level_not_allowed")
        del q["ablauf"]
        code,_,d = self.api("POST","/api/fall/formular",q)
        self.assertEqual(code,200,d)
        self.assertEqual(d["rezept"]["notizen"]["arbeitsablauf"],"entdecken")
        self.assertEqual(d["rezept"]["rechnung"]["modus"],"oberflaeche")
        self.d["profile"]["entdecken"]["rechnung"]["veraenderbar"] = None
        profile.Profile(self.pfad).speichern(self.d)
        with patch.object(self.sp,"fall_vorbereiten") as bauen:
            self.assertEqual(self.api("POST","/api/fall",{"standort":"hof","szenario":"ist","modus":"les"})[0],403)
            # LES nur in der Stufe Forschung (Teil 4a-C D4), vor der Prüfung des Ablaufs Entdecken
            self.assertEqual(self.api("POST","/api/fall/formular",dict(q,rechnung={**q["rechnung"],"modus":"les"}))[0],403)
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
        with patch.dict(os.environ, {"KC_SITZUNG_SCHLUESSEL": "u" * 40}):   # neuer Schlüssel beendet Sitzungen
            self.assertFalse(profile.ist_admin(c))
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"},
                                  headers={"Origin": "http://fremd"})[0], 403)

    def test_fehlversuche_und_kein_standardpasswort(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT_HASH": ""}):
            self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": ""})[0], 401)
        for _ in range(4):
            self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "falsch"})[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"})[0], 429)

    def test_speichern_kopieren_neuladen_und_konflikt(self):
        _, _, d = self.api("GET", "/api/admin/profile", admin=True)
        self.d["profile"]["klasse_10"] = copy.deepcopy(self.d["profile"]["unterricht"])
        self.d["profile"]["klasse_10"]["titel"] = "Klasse 10"            # doppelte Titel weist der Server ab
        q = {"konfiguration": self.d, "revision": d["revision"]}
        self.assertEqual(self.api("POST", "/api/admin/profile", q, admin=True)[0], 200)
        self.assertIn("klasse_10", json.loads(self.pfad.read_text())["profile"])
        self.assertEqual(self.api("POST", "/api/admin/profile", q, admin=True)[0], 409)
        self.testvorlage = "klasse_10"                      # Zugang mit der neuen Nutzervorlage
        self.assertEqual(self.api("GET", "/api/profil")[2]["id"], "klasse_10")

    def test_ungueltige_konfiguration_oeffnet_nicht(self):
        self.zugang_cookie()                                   # angemeldet, bevor die Profildatei kaputtgeht
        self.pfad.write_text('{"kaputt": true}')
        for methode, url, d in (("GET", "/api/standorte", None), ("POST", "/api/projekt", {"name": "x", "standort": "hof"})):
            code, _, antwort = self.api(methode, url, d)
            self.assertEqual(code, 403, antwort)              # Schritt A: Zugang braucht ein lesbares Profil
            self.assertEqual(antwort["message"]["code"], "msg.teaching_profile.file_invalid")
        self.assertEqual(self.api("GET", "/admin")[0], 200)

    def test_profil_offen_ohne_sonderbehandlung_nutzt_rechenwerte_des_profils(self):
        # Schritt 1a (DECISIONS 12.12.): auch das Profil „offen“ durchläuft die volle Anfrageprüfung.
        self.assertEqual(self.api("POST", "/api/szenario", [])[0], 400)
        job = self.job()
        vorher = {p.name: p.read_bytes() for p in job.iterdir()}
        with patch.object(self.sp, "lauf_starten", return_value={"zustand": "laeuft"}) as starten:
            status, _, antwort = self.api("POST", "/api/lauf", {"fall": "alt"})
            self.assertEqual(status, 403, antwort)
            self.assertEqual(antwort["message"]["code"], "msg.teaching_profile.legacy_case_start_restricted")
            starten.assert_not_called()
            self.assertEqual(self.api("POST", "/api/lauf", {"fall": "alt"}, admin=True)[0], 200)
            starten.assert_called_once_with("alt", sicherung_verwerfen=False)
        def bauen_neu(*a, **kw):
            (self.sp.k.jobs / "neu").mkdir()
            return {"fall": "neu"}
        with patch.object(self.sp, "fall_bauen", side_effect=bauen_neu) as bauen:
            self.assertEqual(self.api("POST", "/api/fall", {"standort": "hof", "szenario": "ist"})[0], 200)
            kw = bauen.call_args.kwargs
            # Vorher (ohne Profil) Speichervorgaben 1, 8, True, False; jetzt wie bei Konten die Rechenwerte des Profils.
            soll = profile.rechenwerte(self.d["profile"]["offen"])
            self.assertEqual({k: kw[k] for k in ("puffer", "von", "winddamp", "baeume_weglassen")},
                             {k: soll[k] for k in ("puffer", "von", "winddamp", "baeume_weglassen")})
            self.assertNotIn("stufe", kw)                  # Pufferstufe entfällt als Eingabe (W3, 23.12.2026)
        # Wie bei jedem Profil erhält der neue Fall seine Projektbindung.
        self.assertEqual(json.loads((self.sp.k.jobs / "neu" / "neu_webprofil.json").read_text())["standort_id"], "hof")
        self.assertEqual(vorher, {p.name: p.read_bytes() for p in job.iterdir()})

    def test_laufende_simulation_und_ergebnisse_bleiben_lesbar(self):
        job = self.job(status="laeuft")
        vorher = {p.name: p.read_bytes() for p in job.iterdir()}
        p = self.schule(); p["unterricht"]["auswertungen"] = ["utci", "pt", "mrt"]; profile.Profile(self.pfad).speichern(self.d)   # Auswahl vor 4a-C
        self.assertEqual(self.api("GET", "/api/faelle?standort=hof")[2][0]["status"]["zustand"], "laeuft")
        m = {"groessen": {"utci": "UTCI", "bio_perct": "PT", "bio_mrt": "MRT", "tsurf": "Oberfläche"}, "zeiten": {"xy": [0]}}
        with patch.object(self.server.ergebnisse, "meta", return_value=m):
            self.assertEqual(set(self.api("GET", "/api/ergebnis/meta?fall=alt")[2]["groessen"]), {"utci", "bio_perct", "bio_mrt"})
            self.assertEqual(set(m["groessen"]), {"utci", "bio_perct", "bio_mrt", "tsurf"})  # Cache unverändert
        with patch.object(self.server.ergebnisse, "feld", return_value=(np.ones((2, 3)), 0)):
            self.assertEqual(self.api("GET", "/api/ergebnis?fall=alt&groesse=utci")[0], 200)
        self.assertEqual(vorher, {p.name: p.read_bytes() for p in job.iterdir()})

    def test_kartenvergleich_prueft_gespeichertes_kerngitter(self):
        from netCDF4 import Dataset

        fall_a, fall_b = "kc_hof_ist_a", "kc_hof_plan_b"
        for fall, kelvin in ((fall_a, 303.0), (fall_b, 299.0)):
            job = self.job(fall, status="fertig")
            (job / "OUTPUT").mkdir()
            (job / "INPUT").mkdir()
            kern = np.zeros((4, 5), dtype=bool)
            kern[1:3, 1:4] = True
            np.save(job / f"{fall}_kern.npy", kern)
            meta = job / f"{fall}_fall.json"
            meta.write_text(json.dumps({**json.loads(meta.read_text()), "dx_m": 1.0}))
            with Dataset(job / "OUTPUT" / f"{fall}_xy.000.nc", "w") as nc:
                for name, length in (("time", 1), ("y", 4), ("x", 5)):
                    nc.createDimension(name, length)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0]
                nc.createVariable("tsurf*_xy", "f4", ("time", "y", "x"))[:] = kelvin

        def static(fall, *, x0=350000.0, angle=0.0, epsg=25832):
            static_path = self.sp.k.jobs / fall / "INPUT" / f"{fall}_static"
            with Dataset(static_path, "w") as nc:
                nc.origin_x = x0
                nc.origin_y = 5630000.0
                nc.rotation_angle = angle
                nc.createVariable("crs", "i4").epsg_code = f"EPSG:{epsg}"
            return static_path

        static(fall_a)
        pfad = f"/api/ergebnis?fall={fall_a}&groesse=tsurf&vergleich={fall_b}"
        static(fall_b)
        code, _, antwort = self.api("GET", pfad, admin=True)
        self.assertEqual(code, 200, antwort)
        self.assertEqual(antwort["differenz"], [[4.0] * 3] * 2)
        for koordinaten in ({"x0": 350001.0}, {"angle": 90.0}, {"epsg": 25833}):
            with self.subTest(koordinaten=koordinaten):
                static(fall_b, **koordinaten)
                code, _, antwort = self.api("GET", pfad, admin=True, headers={"cookie": "kc_sprache2=en"})
                self.assertEqual(code, 400, antwort)
                self.assertNotIn("differenz", antwort)
                self.assertEqual(antwort["message"]["code"], "msg.results.comparison_grid_mismatch")
        static(fall_b).unlink()
        code, _, antwort = self.api("GET", pfad, admin=True)
        self.assertEqual(code, 400, antwort)
        self.assertEqual(antwort["message"]["code"], "msg.results.georeference_unavailable")
        einzelpfad = f"/api/ergebnis?fall={fall_b}&groesse=tsurf"
        self.assertEqual(self.api("GET", einzelpfad, admin=True)[0], 200)

    def test_metadaten_liefern_bestehende_vergleichszuordnung(self):
        self.job()
        p = self.schule(); p["unterricht"]["auswertungen"] = ["utci", "pt", "mrt"]; profile.Profile(self.pfad).speichern(self.d)   # Auswahl vor 4a-C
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
        self.job("alt")                                     # vorhandener Fall: für Zugänge zählt dann das Recht
        for method, pfad, d in (("POST", "/api/projekt", {"name": "neu", "standort": "hof"}),
                                ("POST", "/api/batch", {}), ("POST", "/api/antrieb", {}),
                                ("DELETE", "/api/fall?fall=alt", None), ("GET", "/api/befehle", None),
                                ("POST", "/api/szenario/import", {})):
            with self.subTest(pfad=pfad):
                self.assertEqual(self.api(method, pfad, d)[0], 403)
        self.assertFalse((self.r / "projekte/neu").exists())

    def test_messreihe_zuordnen_mit_recht_wetter_bearbeiten(self):
        """Dialog „Standort und Stationslage zuordnen“ (Projektleiter 22.12.2026): POST /api/messreihe/zuordnen mit
        dem Recht wetter_bearbeiten (Profil wissenschaft), ohne dieses Recht 403; Prüfung im Server. Korrektur
        22.12.2026 (C4): auch das Quellprojekt der Reihe muss der Zugang bearbeiten dürfen; Reihen aus einem fremden
        Projekt und unter gemeinsam/ werden abgelehnt (403), ohne das Protokoll zu ändern."""
        st = [{"modellzeit": f"2026-06-27T{h:02d}:00:00", "t_c": 20.0, "rh": 50.0, "wind": 2.0} for h in range(24)]

        def reihe(*ordner):
            k = self.r.joinpath(*ordner, "antrieb_x")
            k.mkdir(parents=True)
            (k / "reihe_protokoll.json").write_text(json.dumps({"station": "/x/st", "tage": ["2026-06-27"], "stunden": st}))
            (k / "HERKUNFT.md").write_text("x")
            return k / "reihe_protokoll.json", "/".join((*ordner, "antrieb_x", "reihe_protokoll.json"))
        eigen, kennung = reihe("projekte", "hof", "klima")
        fremd, fremd_id = reihe("projekte", "neu", "klima")
        gemeinsam, gemeinsam_id = reihe("gemeinsam", "klima")
        q = {"id": kennung, "standort": "hof", "angaben": "HERKUNFT.md der Station",                  # zugewiesenes Projekt
             "lage": {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832}, "messhoehen_m": {"wind": 8}}
        self.assertEqual(profile.WEGRECHTE[("POST", "/api/messreihe/zuordnen")], "wetter_bearbeiten")
        self.schule()                                       # Unterricht: ohne wetter_bearbeiten
        status, _, r = self.api("POST", "/api/messreihe/zuordnen", q)
        self.assertEqual(status, 403, r)
        self.assertNotIn("zelle_3034", json.loads(eigen.read_text()))
        self.testvorlage = "wissenschaft"
        profile.Profile(self.pfad).speichern(self.d)
        status, _, r = self.api("POST", "/api/messreihe/zuordnen", {**q, "messhoehen_m": {"wind": 500}})
        self.assertEqual((status, r["message"]["code"]), (400, "msg.forcing.measurement_height_invalid"))
        for falsch in ({"rechtswert": None, "hochwert": 5624263.05, "epsg": 25832},
                       {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": "25832"},
                       {"breite": None, "laenge": 8.7}):
            status, _, r = self.api("POST", "/api/messreihe/zuordnen", {**q, "lage": falsch})
            self.assertEqual((status, r["message"]["code"]), (400, "msg.forcing.station_location_invalid"), falsch)
        for id_, code in ((fremd_id, "msg.access.project_not_assigned"),
                          (gemeinsam_id, "msg.access.series_project_not_editable")):
            status, _, r = self.api("POST", "/api/messreihe/zuordnen", {**q, "id": id_})
            self.assertEqual((status, r["message"]["code"]), (403, code), id_)
        for p in (fremd, gemeinsam):
            self.assertNotIn("zelle_3034", json.loads(p.read_text()))
        # Nachauftrag 22.12.2026 (K6): Link unter projekte/hof/klima auf eine Reihe in projekte/neu/klima → Projekt des
        # Ziels (neu) zählt, 403, Protokoll unverändert
        link = self.r / "projekte" / "hof" / "klima" / "link_y"
        link.symlink_to(fremd.parent, target_is_directory=True)
        vorher = fremd.read_bytes()
        status, _, r = self.api("POST", "/api/messreihe/zuordnen",
                                {**q, "id": "projekte/hof/klima/link_y/reihe_protokoll.json"})
        self.assertEqual((status, r["message"]["code"]), (403, "msg.access.project_not_assigned"))
        self.assertEqual(fremd.read_bytes(), vorher)
        link.unlink()
        status, _, r = self.api("POST", "/api/messreihe/zuordnen", q)
        self.assertEqual(status, 200, r)
        self.assertEqual(r["zelle_3034"], {"rechtswert": 3915500, "hochwert": 2668500})
        status, _, m = self.api("GET", "/api/messreihen")
        self.assertFalse(next(x for x in m if x["id"] == kennung)["zuordnung_fehlt"])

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
        p["unterricht"]["auswertungen"] = ["utci", "pt", "mrt"]; profile.Profile(self.pfad).speichern(self.d)   # Auswahl vor 4a-C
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

    def test_vorbereitete_altfaelle_nur_admin(self):
        self.job();self.schule()
        with patch.object(self.sp, "lauf_starten", return_value={"zustand": "laeuft"}) as starten:
            self.assertEqual(self.api("POST", "/api/lauf", {"fall": "alt"})[0], 403)
            starten.assert_not_called()
            self.assertEqual(self.api("POST", "/api/lauf", {"fall": "alt"}, admin=True)[0], 200)

    def test_batch_altstart_nur_admin(self):
        self.job('altbatch_fall')
        with patch.object(self.server.bt, "_lesen", return_value={"standort":"hof","eintraege":[{"fall":"altbatch_fall","szenario":"ist"}]}), patch.object(self.server.bt, "starten", return_value={"name": "altbatch"}) as starten:
            status, _, antwort = self.api("POST", "/api/batch/start", {"name": "altbatch"})
            self.assertEqual(status, 403, antwort)
            self.assertEqual(antwort["message"]["code"], "msg.teaching_profile.legacy_case_start_restricted")
            starten.assert_not_called()
            self.assertEqual(self.api("POST", "/api/batch/start", {"name": "altbatch"}, admin=True)[0], 200)
            starten.assert_called_once()
            self.assertEqual(starten.call_args.args, ("altbatch",))
            starten.call_args.kwargs["fall_pruefen"]("altbatch_fall")

    def test_batchmeldungen_auf_deutsch_und_englisch(self):
        from klimacheck_core import fallrezept

        eintrag = {"szenario": "ist", "einstellungen": {}}
        q = {"name": "batchmeldung", "standort": "hof", "eintraege": [eintrag]}

        def pruefen(methode, url, daten, code, params, *, admin=True):
            details = []
            for sprache in ("de", "en"):
                cookie = f"{profile.COOKIE}={profile.admin_cookie()}; " if admin else ""
                status, _, antwort = self.api(methode, url, daten, headers={"cookie": cookie + f"kc_sprache2={sprache}"})
                self.assertEqual(status, 400, antwort)
                self.assertEqual(antwort["message"]["code"], code)
                self.assertEqual(antwort["message"]["params"], params)
                details.append((antwort["detail"], antwort["message"]["text"]))
            self.assertEqual(details[0][0], details[1][0])
            self.assertNotEqual(details[0][1], details[1][1])

        pruefen("GET", "/api/batch?name=fehlt", None, "msg.batch.batch_unknown", {"batch_id": "fehlt"}, admin=False)
        pruefen("POST", "/api/batch", {**q, "name": "ungültig"}, "msg.batch.batch_name_invalid", {"max_length": 32})
        pruefen("POST", "/api/batch", {**q, "eintraege": []}, "msg.batch.no_entries", {})
        pruefen("POST", "/api/batch", {**q, "eintraege": [eintrag] * 41},
                "msg.batch.too_many_entries", {"max_count": 40})
        pruefen("POST", "/api/batch", {**q, "eintraege": [{**eintrag, "einstellungen": {"unbekannt": 7}}]},
                "msg.batch.settings_unknown", {"settings": ["unbekannt"]})
        status, _, batch = self.api("POST", "/api/batch", q, admin=True)
        self.assertEqual(status, 200, batch)
        pruefen("POST", "/api/batch", q, "msg.batch.batch_exists", {"batch_id": q["name"]})
        name = q["name"]
        fall = batch["eintraege"][0]["fall"]
        # Anlegen heißt einreihen; ein zweiter Start findet nichts Geplantes.
        pruefen("POST", "/api/batch/start", {"name": name}, "msg.batch.nothing_planned", {"batch_id": name})
        # Das Fallrezept wird beim Lauf geprüft (fall_konfig), nicht mehr beim Batchstart.
        job = self.sp.k.jobs / fall
        rezept = job / f"{fall}_rezept.json"
        original = rezept.read_bytes()
        info = batch["eintraege"][0]["fallrezept"]
        for feld, wert, meldung in (("fall", "anderer_job", "case_recipe_other_job"),
                                    ("ausfuehrung", None, "case_recipe_no_start_config")):
            daten = json.loads(original)
            daten[feld] = wert
            rezept.write_text(json.dumps(daten))
            with self.assertRaises(Meldung) as m:
                fall_konfig(self.sp.k, fall, job, {**info, "sha256": fallrezept.sha256(rezept)})
            self.assertEqual(m.exception.code, f"msg.batch.{meldung}")
        rezept.unlink()
        with self.assertRaises(Meldung) as m:
            fall_konfig(self.sp.k, fall, job, info)
        self.assertEqual(m.exception.code, "msg.batch.case_recipe_missing")
        rezept.write_bytes(original)
        # Ein rechnender Fall sperrt das Löschen des Batches.
        ws.status_setzen(job, zustand="running", pid=os.getpid(), pid_start=prozesskennung(os.getpid()))
        with patch.object(self.sp, "lauf_status", Speicher.lauf_status.__get__(self.sp)):   # Fixture: fester Status
            pruefen("DELETE", f"/api/batch?name={name}", None, "msg.batch.delete_while_running", {"batch_id": name})
        ws.status_setzen(job, zustand="queued", pid=None, pid_start=None)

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
            p["rechnung"]["werte"]["von"] = profile.rechenwerte(p)["von"] + 1   # Oberfläche: kein Pufferfaktor (4a-B)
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
        p = self.schule(); p["unterricht"]["auswertungen"] = ["utci", "pt", "mrt"]; profile.Profile(self.pfad).speichern(self.d)   # Auswahl vor 4a-C
        self.assertFalse(profile.groesse_erlaubt(p, "direct_sun"))
        self.assertFalse(profile.groesse_erlaubt(p, "sun_hours"))
        self.assertFalse(profile.groesse_erlaubt(p, "shf"))
        p["unterricht"]["auswertungen"].extend(["schatten", "bilanz"])
        profile.Profile(self.pfad).speichern(self.d)
        self.assertTrue(profile.groesse_erlaubt(p, "sw_dir"))
        self.assertTrue(profile.groesse_erlaubt(p, "direct_sun"))
        self.assertTrue(profile.groesse_erlaubt(p, "sun_hours"))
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

    def test_browser_stufen_bei_1280_und_360_px(self):
        """Teil 4a-C Punkt 10: je Stufe Einfach, Unterricht und Forschung bei 1280 und 360 px; Stufenwahl oben,
        Formular folgt der Stufe, kein waagerechter Überlauf. Rolle offen (alle drei Stufen)."""
        import re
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
        test = """<script>(async()=>{try{
          const ok=(v,m)=>{if(!v)throw Error(m)};
          for(let i=0;i<150&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          ok(Z,'Standort nicht geladen');
          ok(!$('stufebox').classList.contains('profil-weg')&&getComputedStyle($('stufebox')).display!=='none','Stufenwahl fehlt');
          ok([...$('stufe').options].filter(o=>!o.disabled).length===3,'nicht alle drei Stufen wählbar');
          ok(localStorage.getItem('kc_stufe')===null,'Startstufe ohne Bedienung gemerkt');
          simulationSeite('simulation-planung');
          for(let i=0;i<150&&!document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          const ff=document.getElementById('fallformular');ok(ff,'Fallformular fehlt');
          const ueberlauf=()=>document.documentElement.scrollWidth>window.innerWidth+1;
          const sichtbar=e=>e&&getComputedStyle(e).display!=='none'&&!e.hidden;
          const modi=()=>[...ff.querySelector('#ff-feld-modus').options].map(o=>o.value).join(',');
          const werkzeuge=document.querySelector('a[href="/werkzeuge"]');
          const befunde=[];
          for(const s of ['einfach','unterricht','forschung']){
            $('stufe').value=s;$('stufe').dispatchEvent(new Event('change'));
            await new Promise(r=>setTimeout(r,100));
            ok(document.body.classList.contains('stufe-'+s)&&stufeAktuell()===s,'Stufe nicht gesetzt: '+s);
            ok(ff.dataset.ablauf==={einfach:'entdecken',unterricht:'unterricht',forschung:'wissenschaft'}[s],'Formular folgt der Stufe nicht: '+s);
            if(ueberlauf())befunde.push(s+': Überlauf '+document.documentElement.scrollWidth+' > '+window.innerWidth);
            if(s==='einfach'){ok(sichtbar(ff.querySelector('#ff-fest'))&&ff.querySelector('#ff-tab-wetter').hidden&&ff.querySelector('#ff-tab-rechnung').hidden,'Einfach zeigt Einstellungen');
              ok(!ff.querySelector('#ff-szenario').disabled,'Szenario in Einfach gesperrt')}
            if(s==='unterricht'){ok(!ff.querySelector('#ff-fest').checkVisibility?.()&&!ff.querySelector('#ff-tab-wetter').hidden,'Unterricht ohne Wetter');
              ok(modi()==='oberflaeche','Unterricht bietet '+modi())}
            if(s==='forschung')ok(modi().split(',').includes('les'),'Forschung ohne LES: '+modi());
            ok(sichtbar(werkzeuge)===(s==='forschung'),'Werkzeuge-Link in '+s);
            ok(sichtbar($('schnittpanel'))===(s==='forschung')||!$('efall').value,'Schnitte in '+s);
          }
          ok(!befunde.length,befunde.join('; '));
          ok(localStorage.getItem('kc_stufe')==='forschung','Bedienung des Schalters nicht gemerkt');
          stufeSetzen('einfach');ok(localStorage.getItem('kc_stufe')==='forschung','automatisches Setzen überschreibt die Wahl');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""

        async def seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", test + "</body>"))
        self.server.app.add_api_route("/__test_stufen", seite)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(self.server.app, log_level="error", access_log=False, lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.02)
            self.assertTrue(server.started)
            with self.browser_angemeldet(), patch.object(self.sp, "gattungen", return_value=[]):
                for breite, hoehe in ((1280, 900), (360, 800)):
                    with self.subTest(breite=breite):
                        r = subprocess.run([chrome, "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox",
                                            "--disable-gpu", "--disable-background-networking", "--disable-component-update",
                                            "--disable-sync", "--no-first-run", "--no-default-browser-check",
                                            f"--user-data-dir={self.r / f'chrome_stufen_{breite}'}", f"--window-size={breite},{hoehe}",
                                            "--dump-dom", "--virtual-time-budget=8000", f"http://127.0.0.1:{port}/__test_stufen"],
                                           capture_output=True, text=True, timeout=40)
                        self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                        marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                        self.assertIsNotNone(marke, r.stdout[-1500:])
                        self.assertEqual(html.unescape(marke[1]), "PASS", breite)
        finally:
            server.should_exit = True
            thread.join(timeout=3)
            sock.close()

    def test_browser_bereiche_zugeklappt_bei_1280_und_360_px(self):
        """Lange Einstellungen eingeklappt (creu 26.12.2026): in Forschung ist jeder Bereich zu, Rechenart, Standardfall,
        Tag, Sonnenfenster und Mindestwind bleiben offen; was der Nutzer öffnet, bleibt nach einem Stufenwechsel offen;
        die Kopfzeile zählt geänderte Werte; ein ungültiger Wert öffnet seinen Bereich samt übergeordnetem und erhält den
        Fokus; gesendete Werte sind mit und ohne Aufklappen gleich. Korrektur C6: ein frisches Formular zeigt keine
        Änderung, ein geladenes Rezept mit abweichender Streuungsvariante „1 geändert“. Je 1280 und 360 px."""
        import re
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
        test = """<script>(async()=>{try{
          const ok=(v,m)=>{if(!v){document.body.dataset.test='FEHLER: '+m;throw Error(m)}};
          const pause=ms=>new Promise(r=>setTimeout(r,ms));
          // die Meldeblase von reportValidity hält im Kopflos-Browser die virtuelle Zeit an; gezählt wird der Aufruf
          let gemeldet=null;HTMLInputElement.prototype.reportValidity=function(){gemeldet=this;return this.checkValidity()};
          // Warnung beim Öffnen des PALM-Expertenmodus (bleibt, einmal je Sitzung) ohne blockierenden Dialog
          let gewarnt=0;window.confirm=()=>{gewarnt++;return true};
          const gesendet=[],fetchAlt=window.fetch;
          // Speichern nur mitschreiben, nicht ausführen (kein Rezept, kein Bau)
          window.fetch=(u,o)=>{if(String(u).includes('/api/fall/formular')&&o?.body){gesendet.push(JSON.parse(o.body));return Promise.resolve(new Response(JSON.stringify({detail:'Testende'}),{status:400,headers:{'content-type':'application/json'}}))}return fetchAlt(u,o)};
          for(let i=0;i<150&&!Z;i++)await pause(30);
          ok(Z,'Standort nicht geladen');
          simulationSeite('simulation-planung');
          for(let i=0;i<150&&!document.getElementById('fallformular');i++)await pause(20);
          const ff=document.getElementById('fallformular');ok(ff,'Fallformular fehlt');
          const stufe=async s=>{$('stufe').value=s;$('stufe').dispatchEvent(new Event('change'));await pause(100)};
          await stufe('forschung');ok(ff.dataset.ablauf==='wissenschaft','nicht in Forschung');
          const alle=()=>[...ff.querySelectorAll('details')];
          ok(alle().length>=4,'zu wenige Bereiche: '+alle().length);
          // Korrektur C6: ein frisches Formular zeigt keine geänderten Werte
          const zahlen=f=>[...f.querySelectorAll('.ff-geaendert')].map(x=>x.textContent).filter(Boolean);
          ok(!zahlen(ff).length,'frisches Formular zeigt Änderungen: '+zahlen(ff).join(', '));
          ok(alle().every(x=>!x.open),'in Forschung offen: '+alle().filter(x=>x.open).map(x=>x.id||x.querySelector('summary').textContent).join(', '));
          const offen=e=>!!e&&!e.closest('details:not([open])');
          for(const id of ['ff-feld-modus','ff-standardfall','ff-feld-tag','ff-feld-sonne_ab','ff-feld-wind_min'])ok(offen(ff.querySelector('#'+id)),'nicht offen sichtbar: '+id);
          const weitere=ff.querySelector('#ff-weitere'),wetter=ff.querySelector('#ff-wetterwerte');ok(weitere&&wetter,'Bereiche fehlen');
          ok(weitere.querySelectorAll('.ff-untergruppe').length>=2,'keine Gruppen in Weitere Recheneinstellungen');
          // Bedienung über die Tastatur: die Kopfzeile ist ein summary und damit fokussierbar
          ff.querySelector('#ff-tab-rechnung').click();const kopf=weitere.querySelector('summary');kopf.focus();ok(document.activeElement===kopf,'Kopfzeile nicht fokussierbar');
          ok(kopf.querySelector('b')&&kopf.querySelector('.hint'),'Kopfzeile ohne Titel und Hinweis: '+kopf.outerHTML);
          // geöffnet bleibt geöffnet, auch über einen Stufenwechsel
          weitere.open=true;await stufe('unterricht');await stufe('forschung');
          ok(weitere.open&&!wetter.open,'Stufenwechsel ändert offen/zu');
          // Zahl der geänderten Werte
          const ens=ff.querySelector('#ff-feld-ensemble'),gruppe=ens.closest('details'),vorher=ens.value;
          ok(gruppe!==weitere,'Streuungsvariante nicht in einer Gruppe');
          ens.value='3';ens.dispatchEvent(new Event('input',{bubbles:true}));await pause(10);
          ok(gruppe.querySelector('summary').textContent.includes('1 geändert')&&kopf.textContent.includes('1 geändert'),'Zahl fehlt: '+kopf.textContent);
          ens.value=vorher;ens.dispatchEvent(new Event('input',{bubbles:true}));await pause(10);
          ok(!kopf.textContent.includes('geändert'),'Zahl bleibt stehen: '+kopf.textContent);
          // ungültiger Wert in einem zugeklappten Bereich öffnet ihn samt übergeordnetem und fokussiert das Feld
          ens.value='500';weitere.open=false;gruppe.open=false;
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-speichern').click();await pause(50);
          ok(weitere.open&&gruppe.open&&document.activeElement===ens&&gemeldet===ens,'ungültiges Feld nicht gezeigt');
          ok(ff.querySelector('.ff-status').textContent.trim(),'kein sichtbarer Grund');
          ok(!gesendet.length,'ungültig gesendet');
          ens.value=vorher;ens.dispatchEvent(new Event('input',{bubbles:true}));
          // gleiche Werte mit und ohne Aufklappen
          for(const x of alle())x.open=false;
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-speichern').click();
          for(let i=0;i<100&&gesendet.length<1;i++)await pause(30);
          for(let i=0;i<100&&ff.querySelector('#ff-speichern').disabled;i++)await pause(30);
          for(const x of alle())x.open=true;
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-speichern').click();
          for(let i=0;i<100&&gesendet.length<2;i++)await pause(30);
          const palmBox=ff.querySelector('#ff-palm-expertenmodus');ok(gewarnt===(palmBox&&!palmBox.hidden?1:0),'Warnung zum Expertenmodus: '+gewarnt+' '+palmBox?.hidden+' '+Object.keys(sessionStorage));
          ok(gesendet.length===2,'nicht gesendet: '+gesendet.length+' · '+ff.querySelector('.ff-status').textContent);
          ok(JSON.stringify(gesendet[0])===JSON.stringify(gesendet[1]),'Werte verschieden');
          ok(document.documentElement.scrollWidth<=window.innerWidth+1,'Überlauf '+document.documentElement.scrollWidth);
          // Korrektur C6: ein geladenes Rezept mit einem abweichenden Wert zeigt „1 geändert“ an seinem Bereich
          const vorlage={fall:'kc_test_c6',sha256:'s',palm_freigabe:false,wetter:null,
           rezept:{projekt:{kennung:Z.standort,szenario:'ist',domain:'d'},eingaben:{antrieb_reihe:null},
            laufkennzeichnung:{zweck:null,tags:null},notizen:{},rechnung:{modus:'les',ensemble:3}}};
          await fallFormularOeffnen(vorlage,false,true);
          let rf=null;for(let i=0;i<150;i++){rf=document.getElementById('fallformular');if(rf?.dataset.vorlage==='kc_test_c6')break;await pause(20)}
          ok(rf?.dataset.vorlage==='kc_test_c6','Rezept nicht geladen');
          const rens=rf.querySelector('#ff-feld-ensemble');ok(String(rens.value)==='3','Wert des Rezepts fehlt: '+rens.value);
          ok(rens.closest('details').querySelector('summary').textContent.includes('1 geändert'),'Zahl am Bereich fehlt: '+zahlen(rf).join(', '));
          ok(rf.querySelector('#ff-weitere summary').textContent.includes('1 geändert'),'Zahl in Weitere fehlt: '+zahlen(rf).join(', '));
          document.body.dataset.test='PASS';
        }catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""

        async def seite():
            return HTMLResponse((self.server.STATIC / "index.html").read_text().replace("</body>", test + "</body>"))
        self.server.app.add_api_route("/__test_bereiche", seite)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(self.server.app, log_level="error", access_log=False, lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.02)
            self.assertTrue(server.started)
            with self.browser_angemeldet(), patch.object(self.sp, "gattungen", return_value=[]):
                for breite, hoehe in ((1280, 900), (360, 800)):
                    with self.subTest(breite=breite):
                        r = subprocess.run([chrome, "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox",
                                            "--disable-gpu", "--disable-background-networking", "--disable-component-update",
                                            "--disable-sync", "--no-first-run", "--no-default-browser-check",
                                            f"--user-data-dir={self.r / f'chrome_bereiche_{breite}'}", f"--window-size={breite},{hoehe}",
                                            "--dump-dom", "--virtual-time-budget=15000", f"http://127.0.0.1:{port}/__test_bereiche"],
                                           capture_output=True, text=True, timeout=60)
                        self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                        marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                        self.assertIsNotNone(marke, r.stdout[-1500:])
                        self.assertEqual(html.unescape(marke[1]), "PASS", breite)
        finally:
            server.should_exit = True
            thread.join(timeout=3)
            sock.close()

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
          const vorher=aktuell;
          if($('rolle'))throw Error('Rollenauswahlfeld noch vorhanden');
          $('rolleneu').click();if(!$('rollendialog').open)throw Error('Dialog Neue Rolle nicht offen');
          if([...$('rollenvorlage').options].map(o=>o.value).join()!=='primarstufe,beteiligung,sus,lehrkraft,forschung')throw Error('Rollenvorlagen fehlen');
          $('rollenvorlage').value='sus';$('rollenvorlage').dispatchEvent(new Event('change'));
          if($('neu_kennung').value!=='sus_2'||$('neu_titel').value!=='Schülerinnen und Schüler 2')throw Error('Dialog nicht vorbelegt: '+$('neu_kennung').value);
          $('rollendialog_anlegen').click();if($('rollendialog').open)throw Error('Dialog bleibt offen: '+$('rollendialog_fehler').textContent);
          if(aktuell!=='sus_2'||D.profile.sus_2.titel!=='Schülerinnen und Schüler 2'||'aktiv' in D)throw Error('Neue Rolle aus Vorlage: Kennung oder Titel falsch: '+aktuell);
          if(D.profile.sus.titel!=='Schülerinnen und Schüler')throw Error('Vorlage überschreibt bestehende Rolle');
          if($('rollenkennung').textContent!=='sus_2'||$('rollen_tabelle').querySelector('[data-rolle="sus_2"] button')?.textContent!=='Schülerinnen und Schüler 2 (sus_2)')throw Error('Rollentabelle ohne Titel (Kennung)');
          delete D.profile.sus_2;zeigen(vorher);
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
          D.profile.eigene=klon(D.profile.unterricht);D.profile.eigene.titel='Eigene Bäume';
          D.profile.eigene.unterricht.baumvorlagen=['RiekeBaum','ChristBaum'].map((name,i)=>({id:'eigen_'+i,name,massnahme:{typ:'baum',hoehe:18+i,kronenansatz:3,kronenradius:4,dichte:'mittel'}}));
          $('rollen_tabelle').querySelector('[data-rolle="unterricht"] button').click();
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
          $('rollekopieren').click();
          if(!D.profile.unterricht_kopie||aktuell!=='unterricht_kopie')throw Error('Kopierknopf hat kein Profil angelegt: '+$('meldung').textContent);
          if(D.profile.unterricht_kopie.titel!=='Schulhof gestalten (Kopie)')throw Error('Kopie ohne eigenen Titel');
          if(!$('rollenstatus').textContent.includes('Speichern'))throw Error('Speicherhinweis fehlt');
          $('speichern').click();
          let gespeichert=false;for(let i=0;i<50;i++){
            const stand=await api('/api/admin/profile');if(stand.konfiguration.profile.unterricht_kopie){gespeichert=true;break}
            await new Promise(r=>setTimeout(r,20));
          }
          if(!gespeichert)throw Error('Profilkopie nicht gespeichert: '+$('meldung').textContent);
          await laden();if(!D.profile.unterricht_kopie)throw Error('Profilkopie nach Neuladen verschwunden');
          if(!D.profile.unterricht_kopie.unterricht.baumvorlagen.some(t=>t.massnahme.gattung==='Tilia'&&Object.keys(t.massnahme).length===2))throw Error('Auswahl nicht als vorhandene Gattung gespeichert');
          if(!D.profile.unterricht_kopie.unterricht.baumvorlagen.some(t=>t.id==='laubbaum'))throw Error('Eigene Vorlage beim Speichern verloren');
          if(!D.profile.unterricht_kopie.unterricht.baumparameter_frei)throw Error('Anpassbarkeit nicht gespeichert');
          $('rollen_tabelle').querySelector('[data-rolle="unterricht"] button').click();
          if(!$('baumalle').checked||$('baumkatalogalle').checked||abies.disabled)throw Error('Auswahl und Anpassbarkeit nach Neuladen falsch');
          $('rollekopieren').click();
          if(!D.profile.unterricht_kopie_2||aktuell!=='unterricht_kopie_2')throw Error('Freie Kennung bei wiederholtem Kopieren fehlt: '+$('meldung').textContent);
          if(D.profile.unterricht_kopie_2.titel!=='Schulhof gestalten (Kopie) 2')throw Error('Kopie erzeugt doppelten Titel');
          if('aktiv' in D)throw Error('Kopieren setzt aktiv');
          // Doppelter Titel (andere Schreibweise, Leerzeichen) wird vor dem Speichern abgewiesen
          $('titel').value='  schulhof   GESTALTEN ';$('rollekopieren').click();
          if(D.profile.unterricht_kopie_3||!$('rollenstatus').textContent.includes('schon vergeben'))throw Error('Doppelter Titel beim Kopieren nicht abgewiesen');
          $('titel').value='Schulhof gestalten (Kopie) 2';
          $('rollen_tabelle').querySelector('[data-rolle="unterricht"] button').click();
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
          einsammeln();
          const d=await api('/api/admin/profile',{konfiguration:D,revision});
          if('aktiv' in d.konfiguration||d.konfiguration.profile.unterricht.unterricht.werkzeuge.includes('gebaeude'))throw Error('Formular nicht gespeichert');
          const a=d.konfiguration.profile.unterricht.darstellung.assistent;
          if(a.titel!=='Unser Schattenlabor'||a.schritte[1].baustein!=='rechnung'||a.schritte.some(s=>s.baustein==='wetter')||a.beschriftungen.tag!=='Unser Messtag')throw Error('Eigener Assistent nicht gespeichert');
          // Schritt 2: Nutzer im gemeinsamen Editor; gespeichert werden nur Abweichungen, die Rolle bleibt bytegleich.
          const warte=async(fn,was)=>{for(let i=0;i<100;i++){if(await fn())return;await new Promise(r=>setTimeout(r,30))}throw Error(was)};
          await warte(()=>KCZugaenge.rollen().length&&$('za_nutzer').querySelector('button'),'Nutzertabelle nicht geladen');
          $('admin-tab-nutzer').click();
          const zeile=$('za_nutzer').querySelector('tr'),login=zeile.dataset.login;
          if(zeile.children[2].textContent!=='Offener Arbeitsmodus (bisheriger Funktionsumfang) (offen)')throw Error('Rolle nicht als Titel (Kennung): '+zeile.children[2].textContent);
          zeile.querySelector('button').click();
          if($('profileditor').parentNode!==$('nutzer_editorplatz')||$('za_detail').hidden)throw Error('Editor nicht beim Nutzer');
          const rolleVorher=JSON.stringify((await api('/api/admin/profile')).konfiguration.profile.offen);
          if(!$('wechsel').closest('label').classList.contains('feld-rolle'))throw Error('Rollenfeld nicht grau');
          // darstellung.modus zeigt der Editor seit Teil 4a-C (D1) nicht mehr; geprüft am Kartentitel
          $('kartentitel').value='schoolyard';$('kartentitel').dispatchEvent(new Event('change',{bubbles:true}));
          await warte(()=>$('kartentitel').closest('label').classList.contains('feld-abweichend'),'Abweichung nicht markiert');
          $('nutzer_speichern').click();
          const zugang=async()=>(await api('/api/admin/zugaenge')).zugaenge.find(z=>z.login===login);
          await warte(async()=>(await zugang()).abweichungen.profil?.darstellung?.kartentitel==='schoolyard','Abweichung nicht gespeichert: '+$('za_meldung').textContent);
          if(JSON.stringify((await api('/api/admin/profile')).konfiguration.profile.offen)!==rolleVorher)throw Error('Nutzer speichern ändert die Rolle');
          await warte(()=>$('za_nutzer').querySelector('tr').children[3].textContent==='Kartentitel','Abweichende Felder fehlen: '+$('za_nutzer').querySelector('tr').children[3].textContent);
          await warte(()=>$('kartentitel').closest('label').querySelector('[data-zuruecknehmen]'),'Zurücknehmen fehlt nach dem Speichern');
          $('kartentitel').closest('label').querySelector('[data-zuruecknehmen]').click();
          if($('kartentitel').value!=='study_area')throw Error('Zurücknehmen setzt den Rollenwert nicht: '+$('kartentitel').value);
          $('nutzer_speichern').click();
          await warte(async()=>!(await zugang()).abweichungen.profil,'Zurückgenommene Abweichung bleibt gespeichert');
          $('admin-tab-profile').click();
          if($('profileditor').parentNode===$('nutzer_editorplatz')||document.querySelector('.feld-abweichend,.feld-rolle'))throw Error('Rollenreiter zeigt den Nutzermodus');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        main_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          if(!Z)throw Error('Standort nicht geladen: '+document.getElementById('status').textContent);
          // Teil 4a-C: Profil mit nur einer Stufe zeigt keine Stufenwahl; eine höhere Stufe lässt sich nicht setzen
          if(!$('stufebox').classList.contains('profil-weg')||stufeAktuell()!=='unterricht')throw Error('Stufenwahl nicht gesperrt: '+stufeAktuell());
          stufeSetzen('forschung');if(stufeAktuell()!=='unterricht')throw Error('Nicht erlaubte Stufe gesetzt');
          if(!document.querySelector('[data-w="neubau"]').classList.contains('profil-weg'))throw Error('Gesperrtes Werkzeug sichtbar');
          if(document.querySelector('[data-w="abriss"]').classList.contains('profil-weg'))throw Error('Abriss unerwartet gesperrt');
          if($('karte_ofl').parentElement.classList.contains('profil-weg'))throw Error('Oberfläche fehlt (seit 4a-C freigegeben)');
          werkzeugWahl('baum');if($('baumvorlage').options.length!==1)throw Error('Baumvorlage fehlt');
          const b=KCProfil.baum({typ:'baum',x:1012,y:2003,hoehe:99});if(b.hoehe!==12)throw Error('Baumvorlage nicht übernommen');
          if(!$('part').options[0].textContent.startsWith('Lärche (Larix)'))throw Error('Deutscher Name fehlt');
          if(parseFloat(getComputedStyle($('profilname')).fontSize)>=parseFloat(getComputedStyle(document.querySelector('.top h1')).fontSize)||getComputedStyle($('profilname')).fontWeight!=='400')throw Error('Profiltypografie falsch');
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
          simulationSeite('simulation-planung');await rezepteLaden();
          // Fallformular fest eingehängt (Auftrag „Ein Formular“ Teil 2): ohne Schließen, einziger Weg zu neuen Fällen
          for(let i=0;i<100&&!document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          let fest=document.getElementById('fallformular');
          if(!fest||fest.parentElement!==$('fallformularort')||fest.tagName!=='SECTION'||fest.querySelector('#ff-schliessen')||fest.querySelector('#ff-minimieren'))throw Error('Fallformular nicht fest eingehängt');
          if($('rezeptneu')||$('batchbox')||$('modus')||$('antrieb')||$('tag'))throw Error('Alte Rechenfelder, Rezeptknopf oder Batch noch auf der Hauptseite');
          if(getComputedStyle($('rezeptstart')).display!=='none'||!$('rezeptansicht').hidden||!$('modellexport').hidden)throw Error('Leere Rezeptaktionen sichtbar');
          fest.querySelector('#ff-tab-pruefen').click();fest.querySelector('#ff-speichern').click();
          for(let i=0;i<150&&!rezeptPlan;i++)await new Promise(r=>setTimeout(r,20));
          if(!rezeptPlan)throw Error('Speichern im festen Formular: '+fest.querySelector('.ff-status').textContent+' ungültig: '+[...fest.querySelectorAll('input,select')].filter(e=>!e.checkValidity()).map(e=>e.id+'='+e.value+' '+e.validationMessage).join('; ')+' Speichern sichtbar: '+!!fest.querySelector('#ff-speichern')?.offsetParent);
          if(document.getElementById('fallformular')!==fest||fest.dataset.geaendert!=='false')throw Error('Formular bleibt nach dem Speichern nicht stehen: '+fest.querySelector('.ff-status').textContent);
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
          let ff=document.getElementById('fallformular');if(!ff?.isConnected||ff===fest)throw Error('Fallformular nicht geöffnet: '+$('status').textContent);
          if(ff.parentElement!==$('fallformularort')||ff.classList.contains('ff-schwebend')||ff.querySelector('#ff-minimieren')||!ff.querySelector('#ff-neuerfall'))throw Error('Vorlage nicht fest eingehängt oder ohne „Neuer Fall“');
          if(ff.querySelector('h2').textContent!=='Unser Schattenlabor'||!ff.querySelector('[data-fallfeld="tag"]').parentElement.textContent.includes('Unser Messtag'))throw Error('Eigene Beschriftungen fehlen');
          if(!ff.querySelector('[data-fallfeld="t_min"]').parentElement.textContent.includes('Wie kühl wird es? (°C)'))throw Error('Einheit bei eigener Beschriftung verloren');
          const abfolge=[...ff.querySelectorAll('[role="tab"]')].filter(b=>!b.hidden).map(b=>b.id);
          if(abfolge.join(',')!=='ff-tab-ueberblick,ff-tab-rechnung,ff-tab-modell,ff-tab-pruefen')throw Error('Eigene Schrittfolge nicht umgesetzt');
          if(!ff.querySelector('#ff-panel-modell').textContent.includes('Wo wäre ein Baum hilfreich?')||!ff.querySelector('#ff-panel-modell img[src="/groessen/baum.svg"]'))throw Error('Eigener Auftrag oder Grafik fehlt');
          if(ff.querySelectorAll('[role="tab"]').length!==5||ff.querySelectorAll('[data-ablauf]').length!==0)throw Error('Falltabs fehlen oder Einstiegskacheln noch da');
          if(ff.dataset.ablauf!=='unterricht'||[...ff.querySelector('#ff-feld-modus').options].some(o=>o.value!=='oberflaeche'))throw Error('Unterricht bietet mehr als die Oberflächenrechnung');
          ff.querySelector('#ff-tab-rechnung').click();
          if(!ff.querySelector('[data-fallfeld="kontext"]').disabled)throw Error('Unterricht hebt Profilgrenzen auf');
          if(ff.querySelector('[data-fallfeld="utc_versatz"]'))throw Error('Ortszeit ist kein Eingabefeld');
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-zweck').value='GUI-Fragestellung';
          ff.querySelector('#ff-tab-ueberblick').click();
          ff.querySelector('#ff-tab-pruefen').click();if(ff.querySelector('#ff-zweck').value!=='GUI-Fragestellung')throw Error('Tabwechsel verliert Eingabe');
          ff.querySelector('#ff-speichern').click();
          for(let i=0;i<150&&rezeptPlan.fall===vorlage.fall;i++)await new Promise(r=>setTimeout(r,20));
          if(document.getElementById('fallformular')!==ff||!ff.querySelector('.ff-status').textContent.includes('Das Formular bleibt stehen'))throw Error('GUI-Speichern fehlgeschlagen oder Formular weg: '+ff.querySelector('.ff-status').textContent);
          if(rezeptPlan.fall===vorlage.fall||rezeptPlan.rezept.laufkennzeichnung.zweck!=='GUI-Fragestellung')throw Error('GUI hat keine neue Fassung gespeichert');
          const unveraendert=await api('/api/fall/rezept?fall='+vorlage.fall);if(unveraendert.sha256!==vorlage.sha256)throw Error('Vorlage verändert');
          await fallKartenAktion('baum');if(Z.szenario==='ist'||werkzeug!=='baum')throw Error('Geführte Baumaktion legt keine eigene Idee an');
          if(!['falleinstellen','lernpfadstart','stufe'].every(id=>$(id).closest('.kopfwerkzeuge')))
            throw Error('Fallplanung, Lernpfade und Stufenwahl gehören in die obere Werkzeugzeile');
          if(!$('schulhoflernpfad').closest('#modellbaureiter')||$('lernprofilbox'))throw Error('Schulhof-Lernpfad oder Admin-Vorschau falsch eingeordnet');
          if(!['standort','projektneu','szenario','s_szenario','s_massnahmen','karte'].every(id=>$(id).closest('.links')))
            throw Error('Auswahl, Szenarien und Maßnahmen gehören zur Untersuchungsfläche');
          if(!$('s_massnahmen').closest('details').open)throw Error('Geführte Kartenaktion zeigt das Werkzeug nicht');
          if(!$('s_rechnen').closest('.mitte')||!$('s_rechnen').contains($('s_protokoll')))throw Error('Planung und Logs fehlen in der mittleren Spalte');
          document.querySelector('.mitte .klapp').click();
          if(!document.querySelector('.mitte').classList.contains('zu'))throw Error('Simulation lässt sich nicht einklappen');
          document.querySelector('.mitte .griff').click();
          if(document.querySelector('.mitte').classList.contains('zu'))throw Error('Simulation lässt sich nicht erneut öffnen');
          if(!$('simulation-logs').classList.contains('profil-weg'))throw Error('Logs ohne Diagnosefreigabe sichtbar');
          await post('/api/admin/anmelden',{passwort:'nur_test'});KCProfil._setzen(await api('/api/profil'));KCProfil.anwenden();
          $('simulation-logs').click();if($('s_protokoll').hidden||!$('simulation-planung').hidden)throw Error('Log-Untertab nicht bedienbar');
          $('simulation-planen').click();if(!$('s_protokoll').hidden||$('simulation-planung').hidden)throw Error('Planung nach Logs nicht wiederhergestellt');
          const vorVorschau=await api('/api/admin/profile'),profilVorVorschau=KCProfil.aktuell().profil;
          await lernpfadVorschauOeffnen('bachelor_modellieren_2026');
          const preview=document.getElementById('lernpfadfenster');if(!document.getElementById('fallformular'))throw Error('Lernpfad verdrängt das Fallformular');if(preview.dataset.vorschau!=='true'||preview.matches(':modal')||!preview.querySelector('.ff-vorschauhinweis'))throw Error('Kursvorschau nicht schwebend oder nicht gekennzeichnet');
          preview.querySelector('nav button:nth-child(3)').click();if(preview.querySelector('#ff-lp-aktion-baum')||preview.querySelector('#ff-lp-aktion-rechteck'))throw Error('Vorschau erlaubt Kartenänderungen');
          if(KCProfil.aktuell().profil!==profilVorVorschau||(await api('/api/admin/profile')).revision!==vorVorschau.revision)throw Error('Vorschau verändert Profilkonfiguration');
          preview.querySelector('#ff-schliessen').click();
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        kind_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          if(!Z)throw Error('Beispielhof fehlt');await faelleLaden(false);
          if(!document.body.classList.contains('kc-entdecken'))throw Error('Entdecken nicht vorbelegt');
          $('falleinstellen').click();
          for(let i=0;i<100&&!document.getElementById('fallformular');i++)await new Promise(r=>setTimeout(r,20));
          let einstieg=document.getElementById('fallformular');if(!einstieg?.isConnected||einstieg.parentElement!==$('fallformularort'))throw Error('Entdecken zeigt kein Fallformular');
          if(einstieg.querySelectorAll('[data-ablauf]').length||einstieg.dataset.ablauf!=='entdecken'||stufeAktuell()!=='einfach')throw Error('Profil bietet andere Abläufe an');
          if(einstieg.querySelector('#ff-fest').hidden)throw Error('Feste Werte in Einfach nicht als kurzer Text');
          if($('falleinstellen').textContent.includes('Klasse'))throw Error('Alterszusatz noch im Einstieg');
          einstieg.querySelector('#ff-aktion-baum').click();
          for(let i=0;i<100&&(Z.szenario==='ist'||werkzeug!=='baum'||einstieg.querySelector('#ff-szenario').value!==Z.szenario);i++)await new Promise(r=>setTimeout(r,20));
          if(Z.szenario==='ist'||werkzeug!=='baum')throw Error('Eigene Hofidee fehlt');
          if(document.getElementById('fallformular')!==einstieg||!einstieg.isConnected||einstieg.querySelector('#ff-szenario').value!==Z.szenario)throw Error('Kartenaktion schließt Assistenten oder verliert neues Szenario');
          await fallFormularOeffnen();const ff=document.getElementById('fallformular');if(ff!==einstieg)throw Error('Idee nicht vorbereitbar oder Eingaben verworfen');
          if(!ff.querySelector('#ff-tab-wetter').hidden||!ff.querySelector('#ff-tab-rechnung').hidden)throw Error('Rechentechnik bei Kindern sichtbar');
          if(ff.querySelector('[data-fallfeld="modus"] option[value="les"]')||document.querySelector('#modus option[value="les"]'))throw Error('LES in Entdecken vorhanden');
          // Teil 4a-C C6: in Einfach ist das Szenario wählbar, Tag und Wetter bleiben fest
          if(!ff.querySelector('[data-fallfeld="tag"]').disabled||ff.querySelector('#ff-szenario').disabled)throw Error('Lehrvorgaben nicht fest oder Szenario gesperrt');
          ff.querySelector('#ff-tab-pruefen').click();ff.querySelector('#ff-speichern').click();
          for(let i=0;i<150&&!rezeptPlan;i++)await new Promise(r=>setTimeout(r,20));
          if(!rezeptPlan||document.getElementById('fallformular')!==ff)throw Error('Idee speichern: '+ff.querySelector('.ff-status').textContent);
          if(rezeptPlan?.rezept.notizen.arbeitsablauf!=='entdecken')throw Error('Falscher gespeicherter Ablauf');
          if(rezeptPlan.rezept.rechnung.modus!=='oberflaeche')throw Error('Entdecken speichert lange LES');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        kurs_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));
          if(!Z)throw Error('Beispielort fehlt');
          const profil=KCProfil.aktuell().profil;if(!profil.darstellung.assistent.lernmodus)throw Error('Kursprofil fehlt');
          await lernpfadVorschauOeffnen('bachelor_modellieren_2026');
          if(document.getElementById('lernpfadfenster'))throw Error('Admin-Vorschau für normalen Kurszugang geöffnet');
          if($('lernpfadstart').hidden)throw Error('Lernpfad für Zugang ohne Rechenrechte versteckt');$('lernpfadstart').click();
          for(let i=0;i<100&&!document.getElementById('lernpfadfenster');i++)await new Promise(r=>setTimeout(r,20));const ff=document.getElementById('lernpfadfenster');
          if(!ff?.open||!ff.dataset.lernpfad||ff.matches(':modal'))throw Error('Lernpfad nicht schwebend');
          if(ff.querySelectorAll('nav button').length!==5||ff.querySelector('#ff-speichern'))throw Error('Lernpfad zeigt Fallbau statt Aufträge');
          let klicks=0;const extern=document.createElement('button');extern.textContent='Karte bedienen';extern.onclick=()=>klicks++;document.body.append(extern);extern.click();
          if(klicks!==1||extern.inert||document.body.inert)throw Error('Hintergrund nicht bedienbar');
          const notiz=ff.querySelector('#ff-lernnotiz');notiz.value='Asphalt-Hotspot; LST ist keine Lufttemperatur';notiz.dispatchEvent(new Event('input'));
          ff.querySelector('#ff-erledigt').click();ff.querySelector('#ff-lp-aktion-ansehen').click();
          if(document.getElementById('lernpfadfenster')!==ff||!ff.open)throw Error('Kartenaktion verliert Lernpfad');
          if(ff.querySelector('#ff-fortschritt').textContent!=='1 von 5 Aufträgen selbst geprüft')throw Error('Fortschritt fehlt');
          ff.querySelector('nav button:nth-child(3)').click();
          if(!ff.querySelector('#ff-lp-aktion-baum')||!ff.querySelector('#ff-lp-aktion-rechteck'))throw Error('Maßnahmenaktionen fehlen');
          ff.querySelector('#ff-lp-aktion-baum').click();for(let i=0;i<100&&werkzeug!=='baum';i++)await new Promise(r=>setTimeout(r,20));
          if(werkzeug!=='baum'||!ff.open)throw Error('Digitalisieren verliert Orientierung');
          ff.querySelector('nav button:nth-child(4)').click();ff.querySelector('#ff-lp-aktion-vergleichen').click();await new Promise(r=>setTimeout(r,10));
          if(!ff.querySelector('#ff-aktionshinweis').textContent.includes('Noch kein Ist-/Maßnahmenpaar'))throw Error('Fehlende Ergebnisse nicht ehrlich angezeigt');
          ff.querySelector('#ff-minimieren').click();if(!ff.querySelector('.ff-lerninhalt').hidden)throw Error('Verkleinern fehlt');
          await fallFormularOeffnen(null,true);if(document.getElementById('lernpfadfenster')!==ff||ff.querySelector('.ff-lerninhalt').hidden)throw Error('Erneuter Einstieg verliert Lernpfad');
          ff.querySelector('nav button').click();if(ff.querySelector('#ff-lernnotiz').value!==notiz.value||!ff.querySelector('#ff-erledigt').checked)throw Error('Notiz oder Fortschritt verloren');
          const kopf=ff.querySelector('.ff-kopf'),r=kopf.getBoundingClientRect();kopf.setPointerCapture=()=>{};
          kopf.dispatchEvent(new PointerEvent('pointerdown',{button:0,pointerId:1,clientX:r.x+5,clientY:r.y+5}));
          kopf.dispatchEvent(new PointerEvent('pointermove',{pointerId:1,clientX:r.x+25,clientY:r.y+25}));kopf.dispatchEvent(new PointerEvent('pointerup',{pointerId:1}));
          if(!ff.style.left)throw Error('Lernpfad nicht verschiebbar');
          let exporttext='';const erzeugen=URL.createObjectURL;URL.createObjectURL=b=>{b.text().then(t=>exporttext=t);return erzeugen(b)};
          ff.querySelector('#ff-lernnotiz-download').click();await new Promise(r=>setTimeout(r,20));
          if(!exporttext.includes(notiz.value)||!exporttext.includes('kein Simulations- oder Validierungsnachweis'))throw Error('Lernnotiz exportiert falschen Inhalt');
          ff.querySelector('#ff-schliessen').click();await fallFormularOeffnen(null,true);
          const neu=document.getElementById('lernpfadfenster');if(neu.querySelector('#ff-lernnotiz').value!==notiz.value)throw Error('Wiederöffnen verliert Notiz');
          const projekt=Z.standort;Z.standort='anderes_projekt';neu.querySelector('#ff-lp-aktion-ansehen').click();await new Promise(r=>setTimeout(r,10));
          if(!neu.querySelector('#ff-aktionshinweis').textContent.includes('Projekt wurde gewechselt'))throw Error('Alte Aufgabe wirkt unbemerkt auf neues Projekt');Z.standort=projekt;
          const cfg=profil.darstellung.assistent,editor=KCFallformular.editor(document.createElement('div'),cfg),zurueck=editor.lesen();
          if(!zurueck.lernmodus||JSON.stringify(zurueck.schritte)!==JSON.stringify(cfg.schritte.map(s=>({baustein:s.baustein,titel:s.titel,text:s.text,grafik:s.grafik,abschluss:s.abschluss,aktionen:s.aktionen}))))throw Error('Admineditor verliert Kursaufträge');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        vorschau_test = """<script>(async()=>{try{
          for(let i=0;i<100&&!Z;i++)await new Promise(r=>setTimeout(r,30));if(!Z)throw Error('Vorschauort fehlt');
          await post('/api/admin/anmelden',{passwort:'nur_test'});KCProfil._setzen(await api('/api/profil'));KCProfil.anwenden();
          if(KCProfil.aktuell().profil!==null)throw Error('Admin ohne Ansicht hat ein Profil');
          const vorher=await api('/api/admin/profile');fallWegeEinrichten();
          for(let i=0;i<100&&!document.getElementById('lernpfadfenster');i++)await new Promise(r=>setTimeout(r,20));
          const ff=document.getElementById('lernpfadfenster');if(!ff?.open||ff.dataset.vorschau!=='true'||ff.matches(':modal'))throw Error('Direktlink öffnet kein schwebendes Vorschaufenster');
          if(!document.querySelector('.mitte').classList.contains('zu'))throw Error('Vorschau öffnet zusätzlich Simulation');
          if(!ff.textContent.includes('bachelor_modellieren_2026')||!ff.textContent.includes('Admin-Vorschau'))throw Error('Falscher Vorschaupfad');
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
            angemeldet = {}
            with self.browser_angemeldet(angemeldet), \
                 patch.object(self.sp, "gattungen", return_value=[{"typ":82,"gattung":"Tilia","hoehe_m":12,"kronendurchmesser_m":3,"form":3,"lai_sommer":4,"projektwerte":True},{"typ":44,"gattung":"Larix","hoehe_m":12,"kronendurchmesser_m":3,"form":3,"lai_sommer":4,"projektwerte":False}]), \
                 patch("klimacheck_core.palm_baum.aufgeloest", return_value=({"typ":1,"hoehe":12,"kronendurchmesser":3,"lai":4,"form":3}, {"lai":"Testbibliothek"})):
                for seite in ("admin", "main", "entdecken", "kurs", "vorschau"):
                    angemeldet.clear()
                    if seite == "main":                       # früher: von der Admin-Seite als aktiv gespeichert
                        self.testvorlage = "unterricht"
                    if seite == "entdecken":
                        konfig = profile.Profile(self.pfad).lesen()
                        self.testvorlage = "entdecken"
                        konfig["profile"]["entdecken"]["unterricht"]["projekte"] = ["hof"]
                        profile.Profile(self.pfad).speichern(konfig)
                    if seite == "kurs":
                        konfig = profile.Profile(self.pfad).lesen()
                        self.testvorlage = "bachelor_modellieren_2026"
                        konfig["profile"][self.testvorlage]["unterricht"]["projekte"] = ["hof"]
                        profile.Profile(self.pfad).speichern(konfig)
                    if seite == "vorschau":
                        konfig = profile.Profile(self.pfad).lesen()
                        self.testvorlage = "offen"
                        profile.Profile(self.pfad).speichern(konfig)
                    angemeldet["cookie"] = self.zugang_cookie()      # auch die Admin-Testseite selbst braucht einen Zugang
                    r = subprocess.run([chrome, "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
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


    def test_browser_rollenansicht_abweichungen_und_uebernahme(self):
        """Abnahme 14.12.2026: Rollenübersicht als Tabelle, Dialog „Neue Rolle“, je Feld „weicht ab bei“, Rollenwert
        übernehmen mit Rechteanzeige vor dem Bestätigen, Wirkung beim Speichern; Rechte vorher/nachher in der Datei."""
        import re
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
        from klimacheck_web import zugaenge as za
        self.zugang_cookie()
        datei = self.r / "benutzer_profile.json"
        d = json.loads(datei.read_text())
        abw = {"nutzer_a": {"rechte": {"rechnen": False}, "profil": {"darstellung": {"ablauf": "unterricht"}}},
               "nutzer_b": {"profil": {"darstellung": {"ablauf": "unterricht"}}},
               "nutzer_c": {"profil": {"darstellung": {"kartentitel": "schoolyard"}}}}   # modus zählt seit 4a-C nicht
        for login, a in abw.items():
            d["zugaenge"][login] = za.zugang_neu(login, "startpasswort_" + login, "forschung")
            d["zugaenge"][login]["abweichungen"] = a
        datei.write_text(json.dumps(za.pruefe(d)))
        forschung = profile.Profile(self.pfad).lesen()["profile"]["forschung"]
        rechte = lambda z: set(za.wirksames_profil(forschung, z["abweichungen"])["rechte"])
        vorher = {k: rechte(z) for k, z in json.loads(datei.read_text())["zugaenge"].items() if k in abw}
        self.assertNotIn("rechnen", vorher["nutzer_a"])
        test = """<script>(async()=>{try{
          const warte=async(fn,was)=>{for(let i=0;i<150;i++){if(await fn())return;await new Promise(r=>setTimeout(r,30))}throw Error(typeof was==='function'?was():was)};
          await api('/api/admin/anmelden',{passwort:'nur_test'});await laden();
          await warte(()=>KCZugaenge.zugaenge().length===4&&$('rollen_tabelle').querySelector('[data-rolle="forschung"]')?.children[1].textContent==='3','Übersicht ohne Nutzerzahlen');
          const zeile=id=>$('rollen_tabelle').querySelector('[data-rolle="'+id+'"]'),feld=p=>$('rollenfelder').querySelector('[data-feld="'+p+'"]');
          const zellen=id=>[...zeile(id).children].map(c=>c.textContent).join('|');
          if($('rolle')||$('rollenvorlage').closest('#rollebearbeiten'))throw Error('Alte Auswahlfelder in der Bearbeitungsleiste');
          if(zellen('forschung')!=='Forschung (forschung)|3|3')throw Error('Übersicht: '+zellen('forschung'));
          zeile('forschung').querySelector('button').click();
          if(aktuell!=='forschung'||!zeile('forschung').classList.contains('gewaehlt')||$('rollenkopf').textContent!=='Forschung (forschung)')throw Error('Zeile öffnet die Rolle nicht');
          const n=D.profile.forschung.rechte.filter(r=>r!=='palm_bearbeiten').length;
          if(feld('rechte').children[1].textContent!==n+' Rechte'||!feld('rechte').children[2].textContent.startsWith('1 Nutzern'))throw Error('Feld Rechte: '+feld('rechte').textContent);
          if(!feld('darstellung.ablauf').children[2].textContent.startsWith('2 Nutzern')||feld('darstellung.ablauf').children[1].textContent!=='wissenschaft')throw Error('Feld Ablauf: '+feld('darstellung.ablauf').textContent);
          if(feld('darstellung.wechsel').children[2].textContent!=='–')throw Error('Feld ohne Abweichung zeigt Nutzer');
          // Rechte einzeln übernehmen: vor dem Bestätigen stehen die hinzukommenden Rechte da
          feld('rechte').querySelector('button').click();
          const liste=()=>$('rollenfelder').querySelector('[data-nutzer-feld="rechte"]');
          const a=liste().querySelector('[data-login="nutzer_a"]');if(!a||!a.children[1].textContent.startsWith('−'))throw Error('Nutzerwert fehlt: '+liste().textContent);
          a.querySelector('button').click();
          const box=$('rollenfelder').querySelector('[data-bestaetigung="rechte"]');
          if(!box||!box.textContent.includes('nutzer_a: Rechte kommen hinzu: '+(K.rechte.rechnen||'rechnen')))throw Error('Bestätigung ohne Rechte: '+box?.textContent);
          if((await api('/api/admin/zugaenge')).zugaenge.find(z=>z.login==='nutzer_a').abweichungen.rechte?.rechnen!==false)throw Error('Vor dem Bestätigen geändert');
          box.querySelector('button.haupt').click();
          await warte(()=>feld('rechte').children[2].textContent==='–',()=>'Rechte nicht übernommen: '+$('meldung').textContent);
          // Für alle übernehmen (Ablauf, ohne Rechteänderung)
          feld('darstellung.ablauf').querySelector('button').click();
          [...$('rollenfelder').querySelectorAll('[data-nutzer-feld="darstellung.ablauf"] > td > button')].at(-1).click();
          const alle=$('rollenfelder').querySelector('[data-bestaetigung="darstellung.ablauf"]');
          if(!alle||alle.querySelectorAll('li').length!==2||!alle.textContent.includes('Die Rechte ändern sich nicht.'))throw Error('Bestätigung für alle: '+alle?.textContent);
          alle.querySelector('button.haupt').click();
          await warte(()=>feld('darstellung.ablauf').children[2].textContent==='–'&&zellen('forschung')==='Forschung (forschung)|3|1',()=>'Für alle nicht übernommen: '+zellen('forschung'));
          // Neue Rolle über den Dialog: doppelter Titel und ungültige Kennung werden abgewiesen
          $('rolleneu').click();if(!$('rollendialog').open)throw Error('Dialog fehlt');
          $('rollenvorlage').value='lehrkraft';$('rollenvorlage').dispatchEvent(new Event('change'));
          $('neu_titel').value=' forschung ';$('rollendialog_anlegen').click();
          if(!$('rollendialog').open||!$('rollendialog_fehler').textContent.includes('schon vergeben'))throw Error('Doppelter Titel nicht abgewiesen');
          $('neu_titel').value='Lehrkraft Physik';$('neu_kennung').value='Lehrkraft-Physik';$('rollendialog_anlegen').click();
          if(!$('rollendialog').open||!$('rollendialog_fehler').textContent.includes('Kleinbuchstaben'))throw Error('Ungültige Kennung nicht abgewiesen');
          $('neu_kennung').value='lehrkraft_physik';$('rollendialog_anlegen').click();
          if($('rollendialog').open||aktuell!=='lehrkraft_physik'||zellen('lehrkraft_physik')!=='Lehrkraft Physik (lehrkraft_physik)|0|0')throw Error('Neue Rolle fehlt: '+$('rollendialog_fehler').textContent);
          // Speichern meldet, wo die Änderung wirkt
          zeile('forschung').querySelector('button').click();
          $('ablauf').value='unterricht';$('ablauf').dispatchEvent(new Event('change',{bubbles:true}));
          await warte(()=>!$('rollenfelder_hinweis').hidden,'Hinweis auf ungespeicherte Änderungen fehlt');
          $('speichern').click();
          await warte(()=>$('rollenwirkung').textContent,'Keine Wirkungsmeldung');
          if($('rollenwirkung').textContent!=='Forschung (forschung): Höchste Stufe wirkt sofort bei 3 von 3 Nutzern.')throw Error('Wirkung: '+$('rollenwirkung').textContent);
          // Reiter Nutzer: abweichende Felder mit Namen
          $('admin-tab-nutzer').click();
          const nz=l=>$('za_nutzer').querySelector('[data-login="'+l+'"]').children[3].textContent;
          await warte(()=>nz('nutzer_c')==='Kartentitel'&&nz('nutzer_a')==='–',()=>'Spalte Abweichungen: '+nz('nutzer_c')+' / '+nz('nutzer_a'));
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""
        async def seite():
            return HTMLResponse((self.server.STATIC / "admin.html").read_text().replace("</body>", test + "</body>"))
        self.server.app.add_api_route("/__test_rollen", seite)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(self.server.app, log_level="error", access_log=False, lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.02)
            self.assertTrue(server.started)
            with self.browser_angemeldet():
                r = subprocess.run([chrome, "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox", "--disable-gpu",
                                    "--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-first-run",
                                    "--no-default-browser-check", f"--user-data-dir={self.r / 'chrome_rollen'}", "--dump-dom",
                                    "--virtual-time-budget=10000", f"http://127.0.0.1:{port}/__test_rollen"],
                                   capture_output=True, text=True, timeout=40)
            self.assertEqual(r.returncode, 0, r.stderr[-1000:])
            marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
            self.assertIsNotNone(marke, r.stdout[-1500:])
            self.assertEqual(marke[1], "PASS")
        finally:
            server.should_exit = True
            thread.join(timeout=3)
            sock.close()
        # Rechte vorher/nachher in der Datei: nutzer_a hat jetzt die Rollenrechte, b und c unverändert
        nachher_d = json.loads(datei.read_text())["zugaenge"]
        konfig = profile.Profile(self.pfad).lesen()
        self.assertEqual(rechte(nachher_d["nutzer_a"]), set(forschung["rechte"]))
        self.assertEqual(vorher["nutzer_a"] | {"rechnen"}, set(forschung["rechte"]))
        for login in ("nutzer_b", "nutzer_c"):
            self.assertEqual(rechte(nachher_d[login]), vorher[login])
        self.assertEqual({k: z["abweichungen"] for k, z in nachher_d.items() if k in abw},
                         {"nutzer_a": {}, "nutzer_b": {}, "nutzer_c": abw["nutzer_c"]})
        self.assertEqual(konfig["profile"]["forschung"]["darstellung"]["ablauf"], "unterricht")
        self.assertEqual(konfig["profile"]["lehrkraft_physik"]["titel"], "Lehrkraft Physik")


    def test_browser_projektansicht_und_nutzerreiter(self):
        """Schritt 3b: Projekttabelle nach Skizze, Dialog „+ Neues Projekt …“ (Leitung ohne Gäste), Mitglied hinzufügen
        und entfernen, Teilen mit Auswahl; Reiter Nutzer mit „Mitglied in“, Gast-Häkchen und Startprojekt ohne
        „Automatisch“. Ergebnis in der Zugangsdatei geprüft."""
        import re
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
        from klimacheck_web import zugaenge as za
        self.zugang_cookie()
        datei = self.r / "benutzer_profile.json"
        d = json.loads(datei.read_text())
        for login, gast in (("leiterin", False), ("mitarbeit", False), ("gastkonto", True)):
            d["zugaenge"][login] = za.zugang_neu(login, "startpasswort_" + login, self.testvorlage, gast=gast)
        datei.write_text(json.dumps(za.pruefe(d)))
        quelle = self.sp.standorte()[0]["id"]
        test = """<script>(async()=>{try{
          const warte=async(fn,was)=>{for(let i=0;i<150;i++){if(await fn())return;await new Promise(r=>setTimeout(r,30))}throw Error(typeof was==='function'?was():was)};
          await api('/api/admin/anmelden',{passwort:'nur_test'});await laden();
          $('admin-tab-projekte').click();
          const zeile=sid=>$('pv_projekte').querySelector('[data-projekt="'+sid+'"]');
          const zellen=sid=>[...zeile(sid).children].slice(1).map(c=>c.textContent).join('|');
          await warte(()=>zeile('QUELLE'),'Projekttabelle fehlt');
          if(!zellen('QUELLE').startsWith('TESTZUGANG|1|'))throw Error('Zeile: '+zellen('QUELLE'));
          const kopf=[...$('projektverwaltung').querySelectorAll('thead th')].map(t=>t.textContent).join('|');
          if(!kopf.startsWith('Projekt (Kennung)|Projektleitung|Mitglieder|Varianten|Ist bestätigt'))throw Error('Kopf: '+kopf);
          // Neues Projekt: Leitung ohne Gäste, ungültige Kennung abgewiesen
          $('pv_neu').click();if(!$('pv_dialog').open)throw Error('Dialog fehlt');
          const leitungen=[...$('pv_neu_leitung').options].map(o=>o.value);
          if(leitungen.includes('gastkonto')||!leitungen.includes('leiterin'))throw Error('Leitungswahl: '+leitungen);
          $('pv_neu_titel').value='Kursprojekt';$('pv_neu_kennung').value='Kurs-1';$('pv_neu_quelle').value='QUELLE';
          $('pv_dialog_anlegen').click();
          await warte(()=>$('pv_dialog_fehler').textContent,'Ungültige Kennung nicht abgewiesen');
          $('pv_neu_kennung').value='kurs1';$('pv_neu_leitung').value='leiterin';$('pv_dialog_anlegen').click();
          await warte(()=>zeile('kurs1')&&zellen('kurs1').startsWith('leiterin|1|'),()=>'Neues Projekt fehlt: '+$('pv_dialog_fehler').textContent+$('pv_meldung').textContent);
          if(!zeile('kurs1').classList.contains('gewaehlt')||!$('pv_bearbeiten').textContent.includes('Kursprojekt (kurs1)'))throw Error('Neues Projekt nicht geöffnet');
          // Mitglieder hinzufügen und entfernen; die Leitung bleibt
          const box=()=>$('pv_bearbeiten'),mitglied=l=>$('pv_mitglieder')?.querySelector('[data-mitglied="'+l+'"]');
          const plus=()=>box().querySelector('select[aria-label="Mitglied hinzufügen"]');
          for(const l of ['mitarbeit','gastkonto']){plus().value=l;plus().dispatchEvent(new Event('change'));await warte(()=>mitglied(l),'Mitglied '+l+' fehlt')}
          if(!mitglied('leiterin').querySelector('button').disabled)throw Error('Leitung lässt sich entfernen');
          if(!mitglied('gastkonto').children[0].textContent.includes('Gast'))throw Error('Gast nicht gekennzeichnet');
          mitglied('gastkonto').querySelector('button').click();
          await warte(()=>!mitglied('gastkonto')&&zellen('kurs1').startsWith('leiterin|2|'),()=>'Entfernen: '+zellen('kurs1'));
          // Teilen mit einer Auswahl
          const teilen=box().querySelector('select[aria-label="Teilen"]');teilen.value='auswahl';teilen.dispatchEvent(new Event('change'));
          const haken=box().querySelector('input[type=checkbox][value="TESTZUGANG"]');if(!haken||haken.closest('[hidden]'))throw Error('Auswahl fehlt');
          if(box().querySelector('input[type=checkbox][value="mitarbeit"]'))throw Error('Mitglied zum Teilen angeboten');
          haken.checked=true;box().querySelector('button.haupt').click();
          await warte(async()=>(await api('/api/admin/zugaenge')).projekte.kurs1.geteilt_mit.join()==='TESTZUGANG','Teilen nicht gespeichert');
          // Reiter Nutzer: Mitglied in, Startprojekt ohne „Automatisch“, Gast
          $('admin-tab-nutzer').click();
          $('za_nutzer').querySelector('[data-login="mitarbeit"]').children[0].querySelector('button').click();
          const k=$('za_detailkopf');
          await warte(()=>k.querySelector('.za-mitglied-in'),'Detail fehlt');
          if(!k.querySelector('.za-mitglied-in').textContent.includes('Kursprojekt (kurs1)'))throw Error('Mitglied in: '+k.querySelector('.za-mitglied-in').textContent);
          const start=k.querySelector('select[aria-label="Startprojekt"]'),opt=[...start.options].map(o=>o.value);
          if(opt.join()!=='kurs1'||[...start.options].some(o=>/Automatisch/.test(o.text)))throw Error('Startprojekt: '+opt);
          const gast=k.querySelector('input[aria-label="Gast mitarbeit"]')||[...k.querySelectorAll('input[type=checkbox]')][0];
          gast.checked=true;start.value='kurs1';$('nutzer_speichern').click();
          await warte(async()=>{const z=(await api('/api/admin/zugaenge')).zugaenge.find(z=>z.login==='mitarbeit');return z.gast===true&&z.startprojekt==='kurs1'},'Nutzer nicht gespeichert');
          if($('zugaenge2').querySelector('#za_projekte,#za_bereiche,#za_legacy'))throw Error('Alte Abschnitte im Reiter Nutzer');
          document.body.dataset.test='PASS';
        }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>""".replace("QUELLE", quelle).replace("TESTZUGANG", self.TESTZUGANG)
        async def seite():
            return HTMLResponse((self.server.STATIC / "admin.html").read_text().replace("</body>", test + "</body>"))
        self.server.app.add_api_route("/__test_projekte", seite)
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(self.server.app, log_level="error", access_log=False, lifespan="off"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.02)
            self.assertTrue(server.started)
            with self.browser_angemeldet():
                r = subprocess.run([chrome, "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox", "--disable-gpu",
                                    "--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-first-run",
                                    "--no-default-browser-check", f"--user-data-dir={self.r / 'chrome_projekte'}", "--dump-dom",
                                    "--virtual-time-budget=15000", f"http://127.0.0.1:{port}/__test_projekte"],
                                   capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr[-1000:])
            marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
            self.assertIsNotNone(marke, r.stdout[-1500:])
            self.assertEqual(marke[1], "PASS")
        finally:
            server.should_exit = True
            thread.join(timeout=3)
            sock.close()
        d = json.loads(datei.read_text())
        ids = {login: z["id"] for login, z in d["zugaenge"].items()}
        p = d["projekte"]["kurs1"]
        self.assertEqual((p["titel"], p["projektleitung"], p["mitglieder"], p["geteilt_mit"]),
                         ("Kursprojekt", ids["leiterin"], [ids["leiterin"], ids["mitarbeit"]], [ids[self.TESTZUGANG]]))
        self.assertEqual((d["zugaenge"]["mitarbeit"]["gast"], d["zugaenge"]["mitarbeit"]["startprojekt"]), (True, "kurs1"))
        self.assertFalse(d["zugaenge"]["gastkonto"].get("startprojekt"))



class Schema(unittest.TestCase):
    def test_pufferart_vorgabe_sperre_und_winddamp(self):
        """Pufferart (creu 25.12.2026): Profilwert und Sperre wie jede Recheneinstellung; gleichmäßig nur bei LES,
        winddamp dabei immer ein, eine abweichende Angabe wird abgelehnt."""
        from klimacheck_core.meldungen import Meldung
        d = profile.pruefe(json.loads(profile.VORLAGE.read_text()))
        p = copy.deepcopy(d["profile"]["bachelor_modellieren_2026"])
        self.assertEqual(profile.rechenwerte(p)["pufferart"], "wind")
        p["rechnung"]["werte"] = {**p["rechnung"]["werte"], "pufferart": "gleichmaessig"}   # Oberfläche: abgelehnt
        with self.assertRaises(Meldung) as e:
            profile.pruefe({**d, "profile": {**d["profile"], "bachelor_modellieren_2026": p}})
        self.assertEqual(e.exception.code, "msg.case_recipe.buffer_type_les_only")
        p["rechnung"]["werte"].update(modus="les", puffer=2.0)
        p["rechnung"]["veraenderbar"] = ["tag"]
        p["darstellung"]["ablauf"] = "wissenschaft"           # LES nur in der Stufe Forschung (Teil 4a-C)
        self.assertTrue(profile.einstellungen(p, {"tag": "2026-07-01"})["winddamp"])
        self.assertTrue(profile.einstellungen(p, {"winddamp": True})["winddamp"])
        with self.assertRaises(Meldung) as e:
            profile.einstellungen(p, {"winddamp": False})
        self.assertEqual(e.exception.code, "msg.case_recipe.uniform_buffer_requires_winddamp")
        with self.assertRaises(profile.Verbotenmeldung) as e:                     # Sperre der Pufferart
            profile.einstellungen(p, {"pufferart": "wind"})
        self.assertEqual(e.exception.code, "msg.teaching_profile.setting_fixed")
        p["rechnung"]["veraenderbar"] = None
        self.assertEqual(profile.einstellungen(p, {"pufferart": "wind"})["pufferart"], "wind")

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
        self.assertIs(profile.pruefe(d)["profile"]["offen"]["unterricht"]["baumparameter_frei"], True)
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

    def test_profildatei_ohne_pufferstufe_und_windregel(self):
        """Nachtrag B1 (creu 23.12.2026), Zeilen 24 und 27: Profildateien mit stufe oder richtung_regel/puffer_regel
        in werte oder veraenderbar mit derselben Meldung wie auf den anderen Wegen; die Vorlage hat keine Stufe."""
        self.assertNotIn("stufe", profile.RECHNUNG)
        for k, code in (("stufe", "msg.case_recipe.buffer_level_not_settable"),
                        ("richtung_regel", "msg.case_recipe.wind_rule_not_settable")):
            for ort in ("werte", "veraenderbar"):
                d = json.loads(profile.VORLAGE.read_text())
                r = d["profile"]["unterricht"]["rechnung"]
                if ort == "werte":
                    r["werte"][k] = 1 if k == "stufe" else "var"
                else:
                    r["veraenderbar"] = [*(r["veraenderbar"] or []), k]
                with self.subTest(feld=k, ort=ort), self.assertRaises(Meldung) as e:
                    profile.pruefe(d)
                self.assertEqual(e.exception.code, code)


if __name__ == "__main__":
    unittest.main()
