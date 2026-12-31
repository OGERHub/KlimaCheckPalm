"""Zugangsmodell 3 gegen echte ASGI-Anfragen (künstliche Zugänge; braucht FastAPI)."""
import asyncio
import json
import os
import unittest
from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import benutzer, profile
from klimacheck_web import zugaenge as za


class Zugangsmodell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        hilfe.ProfilAPI.setUpClass()

    @classmethod
    def tearDownClass(cls):
        hilfe.ProfilAPI.tearDownClass()

    def setUp(self):
        self.h = hilfe.ProfilAPI('test_localhost_ist_kein_admin')
        self.h.setUp()
        self.addCleanup(self.h.tearDown)
        self.path = self.h.r / 'benutzer_profile.json'
        env = patch.dict(os.environ, {'KC_BENUTZER': str(self.path)})
        env.start()
        self.addCleanup(env.stop)
        self.h.schule()
        self.h.server._anmeldeversuche.clear()
        d = za.leer()
        for login, gast in (('eigner', False), ('gruppe', False), ('beob', True)):
            d['zugaenge'][login] = za.zugang_neu(login, login + '_passwort', 'unterricht', gast=gast)
        self.ids = {k: z['id'] for k, z in d['zugaenge'].items()}
        # Bisheriges Legacy-Projekt: ohne Leitung, mit allen geteilt; „beob“ ist Gast und Mitglied von „fremd“.
        d['projekte']['hof'] = {**za.projekt_neu(), 'geteilt_mit': 'alle', 'geteilte_laeufe': []}
        d['projekte']['fremd'] = za.projekt_neu('Fremd', self.ids['eigner'])
        d['projekte']['fremd']['mitglieder'].append(self.ids['beob'])
        self.path.write_text(json.dumps(za.pruefe(d)))

    def req(self, method, path, data=None, cookie=None, admin=False):
        if method == 'POST' and path == '/api/szenario' and isinstance(data, dict):
            data = {'typ': 'test', 'tags': ['synthetisch'], **data}
        if admin:
            cookie = profile.COOKIE + '=' + profile.admin_cookie() + ('; ' + cookie if cookie else '')
        return asyncio.run(hilfe.asgi_getaktet(self.h.server.app, method, path, data, cookie))

    def anmelden(self, login, passwort=None):
        schluessel = login + '_passwort' if passwort is None else passwort
        code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': login, 'schluessel': schluessel,
                                                                  'hinweise_gelesen': True})
        self.assertEqual(code, 200, antwort)
        wert = kopf[b'set-cookie'].decode().split(';')[0]
        self.assertTrue(wert.startswith(za.COOKIE + '='))
        return wert

    def teilen(self, geteilt):
        d = json.loads(self.path.read_text())
        d['projekte']['fremd']['geteilt_mit'] = geteilt
        self.path.write_text(json.dumps(d))

    def test_modellpaket_nur_fuer_projektleitung_und_admin(self):
        """Zugangsmodell 3: rolle() liefert leitung/mitglied/geteilt; exportieren darf nur die Leitung (und Admin)."""
        import io
        import zipfile
        d = json.loads(self.path.read_text())
        d['zugaenge']['leser'] = za.zugang_neu('leser', 'leser_passwort', 'unterricht')
        leser = d['zugaenge']['leser']['id']
        for z in d['zugaenge'].values():
            z['nutzervorlage'] = 'forschung'                   # trägt das Recht export; die Rolle entscheidet
        d['projekte']['fremd'].update(mitglieder=[self.ids['eigner'], self.ids['gruppe']], geteilt_mit=[leser])
        self.path.write_text(json.dumps(za.pruefe(d)))
        url = '/api/projekt/modellpaket?standort=fremd&szenario=ist'
        erwartet = {'eigner': 'leitung', 'gruppe': 'mitglied', 'leser': 'geteilt'}
        for login, rolle in erwartet.items():
            with self.subTest(rolle=rolle):
                sitzung = self.anmelden(login)
                self.assertEqual(self.req('GET', '/api/profil', cookie=sitzung)[2]['rollen']['fremd'], rolle)
                status, _, antwort = self.req('GET', url, cookie=sitzung)
                if rolle == 'leitung':
                    self.assertEqual(status, 200, antwort)
                    self.assertIn('PRUEFSUMMEN.sha256', zipfile.ZipFile(io.BytesIO(antwort)).namelist())
                else:
                    self.assertEqual(status, 403, antwort)
                    self.assertEqual(antwort['message']['code'], 'msg.access.model_package_lead_only')
        status, kopf, antwort = self.req('GET', url, admin=True)
        self.assertEqual(status, 200, antwort)
        self.assertEqual(kopf[b'content-type'], b'application/zip')
        self.assertIn('modell.nc', zipfile.ZipFile(io.BytesIO(antwort)).namelist())

    def test_admin_kann_eigenes_passwort_setzen(self):
        url = "/api/admin/zugaenge"
        alt, neu = 'Erstes!§9"', 'Zweites/?7'

        def aendern(aktion, **felder):
            revision = self.req("GET", url, admin=True)[2]["revision"]
            return self.req("POST", url, {
                "aktion": aktion, "revision": revision, "daten": {"login": "tester", **felder},
            }, cookie="kc_sprache2=en", admin=True)

        def anmelden(passwort):
            return self.req("POST", "/api/anmelden", {
                "login": "tester", "schluessel": passwort, "hinweise_gelesen": True,
            })

        status, _, antwort = aendern("zugang_anlegen", nutzervorlage="offen", passwort=alt)
        self.assertEqual(status, 200, antwort)
        self.assertNotIn("startpasswort", antwort)
        self.assertNotIn(alt, str(antwort))
        status, kopf, antwort = anmelden(alt)
        self.assertEqual(status, 200, antwort)
        sitzung = kopf[b"set-cookie"].decode().split(";")[0]
        vorher = self.path.read_bytes()
        status, _, antwort = aendern("passwort_neu", passwort="nurklein!")
        self.assertEqual(status, 400, antwort)
        self.assertEqual(antwort["message"]["code"], "msg.access.password_characters")
        self.assertIn("Include at least one", antwort["message"]["text"])
        self.assertEqual(self.path.read_bytes(), vorher)
        self.assertEqual(self.req("GET", "/api/profil", cookie=sitzung)[0], 200)

        status, _, antwort = aendern("passwort_neu", passwort=neu)
        self.assertEqual(status, 200, antwort)
        self.assertNotIn("startpasswort", antwort)
        self.assertNotIn(neu, self.path.read_text())
        self.assertNotIn(neu, self.h.sp.k.protokoll.read_text())
        self.assertEqual(self.req("GET", "/api/profil", cookie=sitzung)[0], 403)
        self.assertEqual(anmelden(alt)[0], 403)
        self.assertEqual(anmelden(neu)[0], 200)

    def test_palm_expertenmodus_je_zugang_und_entzug(self):
        d = json.loads(self.path.read_text())
        for z in d["zugaenge"].values():
            z["nutzervorlage"] = "forschung"
        d["projekte"]["hof"].update(projektleitung=self.ids["gruppe"], mitglieder=[self.ids["gruppe"]])   # beide leiten
        self.path.write_text(json.dumps(d))
        eigner, gruppe, beob = (self.anmelden(login) for login in ("eigner", "gruppe", "beob"))
        formular = "/api/fall/formular"
        admin_url = "/api/admin/zugaenge"

        def setzen(login, wert, erwartet=200, **felder):
            revision = self.req("GET", admin_url, admin=True)[2]["revision"]
            status, _, antwort = self.req("POST", admin_url, {
                "aktion": "zugang_aendern", "revision": revision,
                "daten": {"login": login, "rechte": {"palm_bearbeiten": wert}, **felder},
            }, admin=True)
            self.assertEqual(status, erwartet, antwort)
            return antwort

        def pruefe_anzeige(cookie, erlaubt, *, admin=False):
            for url in ("/api/profil", formular):
                status, _, antwort = self.req("GET", url, cookie=cookie, admin=admin)
                self.assertEqual(status, 200, antwort)
                self.assertIs(antwort["palm_bearbeiten"], erlaubt)

        def verweigert(url, q, cookie):
            status, _, antwort = self.req("POST", url, q, cookie=cookie + "; kc_sprache2=en")
            self.assertEqual(status, 403, antwort)
            self.assertEqual(antwort["message"]["code"], "msg.case_recipe.expert_access_required")

        pruefe_anzeige(eigner, False)
        vorher = self.req("GET", "/api/profil", cookie=eigner)[2]
        # alle Rechte einer Nutzervorlage, trotzdem kein Expertenmodus: palm_bearbeiten nur als Abweichung am Zugang
        self.assertEqual(set(self.h.d["profile"]["forschung"]["rechte"]), set(profile.RECHTE) - profile.NUR_AM_ZUGANG)
        pruefe_anzeige(None, True, admin=True)
        setzen("eigner", True)
        pruefe_anzeige(eigner, True)
        nachher = self.req("GET", "/api/profil", cookie=eigner)[2]
        self.assertNotEqual(nachher["revision"], vorher["revision"])
        self.assertEqual(set(nachher["profil"]["rechte"]) - set(vorher["profil"]["rechte"]), {"palm_bearbeiten"})
        self.assertEqual({**nachher["profil"], "rechte": None}, {**vorher["profil"], "rechte": None})
        pruefe_anzeige(gruppe, False)
        setzen("beob", True)                                        # Gast: nie
        pruefe_anzeige(beob, False)
        status, kopf, antwort = self.req("POST", "/api/admin/ansicht", {"login": "eigner"}, admin=True)
        self.assertEqual(status, 200, antwort)
        pruefe_anzeige(kopf[b"set-cookie"].decode().split(";")[0], False, admin=True)

        q = {"standort": "fremd", "szenario": "ist", "ablauf": "wissenschaft"}
        rechnungen = ({"modus": "rans"}, {"modus": "les", "palm": {"output_interval_s": 600}},
                      {"modus": "les", "palm": {"standard_case": "expert"}})
        rezepte = []
        for rechnung in rechnungen:
            with self.subTest(rechnung=rechnung):
                entwurf = {**q, "rechnung": rechnung}
                verweigert(formular, {**entwurf, "standort": "hof"}, gruppe)
                status, _, rezept = self.req("POST", formular, entwurf, cookie=eigner)
                self.assertEqual(status, 200, rezept)
                rezepte.append(rezept)

        standard = {**q, "rechnung": {"modus": "oberflaeche", "palm": {"standard_case": "school_lab"}}}
        status, _, normal = self.req("POST", formular, standard, cookie=eigner)
        self.assertEqual(status, 200, normal)
        status, _, antwort = self.req("POST", formular, {**standard, "standort": "hof"}, cookie=gruppe)
        self.assertEqual(status, 200, antwort)
        rans, _, experte = rezepte
        fall = experte["fall"]
        bau = {"fall": fall, "sha256": experte["sha256"]}
        batch = self.h.sp.k.batches / "altbatch"
        batch.mkdir(parents=True)
        (batch / "batch.json").write_text(json.dumps({
            "standort": "fremd", "eintraege": [{"fall": normal["fall"]}, {"fall": fall}],
        }))
        for batchfall in (normal["fall"], fall):
            (self.h.sp.k.jobs / batchfall / "BATCH").write_text("altbatch\n")

        # Schritt 2: Expertenmodus nur in Rollen mit Expertenmodus; die Datei bleibt bei Ablehnung unverändert.
        vorher = self.path.read_bytes()
        antwort = setzen("eigner", True, erwartet=400, nutzervorlage="unterricht")
        self.assertEqual(antwort["message"]["code"], "msg.access.expert_mode_role")
        self.assertEqual(self.path.read_bytes(), vorher)
        pruefe_anzeige(eigner, True)
        setzen("eigner", False, nutzervorlage="forschung")
        pruefe_anzeige(eigner, False)
        with patch.object(self.h.sp, "rezept_bauen", return_value={}) as bauen, \
                patch.object(self.h.sp, "lauf_starten", return_value={"zustand": "wartet"}) as starten, \
                patch.object(self.h.sp, "lauf_weiterrechnen") as fortsetzen, \
                patch.object(self.h.sp, "lauf_status", type(self.h.sp).lauf_status.__get__(self.h.sp)), \
                patch("klimacheck_web.batch.ws.einreihen") as einreihen:
            verweigert("/api/fall/ausfuehren", bau, eigner)
            verweigert("/api/lauf", {"fall": fall}, eigner)
            verweigert("/api/lauf/weiterrechnen", {"fall": fall}, eigner)
            verweigert("/api/batch/start", {"name": "altbatch"}, eigner)
            bauen.assert_not_called()
            starten.assert_not_called()
            fortsetzen.assert_not_called()
            einreihen.assert_not_called()
            self.assertEqual(self.req("GET", f"/api/fall/rezept?fall={fall}", cookie=eigner)[0], 200)
            self.assertEqual(self.req("POST", "/api/lauf", {"fall": normal["fall"]}, cookie=eigner)[0], 200)
            starten.assert_called_once_with(normal["fall"], sicherung_verwerfen=False)
            setzen("eigner", True)
            for rezept in (experte, rans):
                rezeptbau = {"fall": rezept["fall"], "sha256": rezept["sha256"]}
                status, _, antwort = self.req("POST", "/api/fall/ausfuehren", rezeptbau, cookie=eigner)
                self.assertEqual(status, 200, antwort)
                bauen.assert_called_with(rezept["fall"], rezept["sha256"])

        # Protokoll nur mit der nichtsprechenden Zugangskennung, ohne Login (Löschfristen 13.12.2026)
        kennung = json.loads(self.path.read_text())["zugaenge"]["eigner"]["id"]
        eintraege = [e for e in self.h.sp.protokoll_lesen() if e.get("aktion") == "zugaenge_geaendert"]
        self.assertFalse([e for e in eintraege if "login" in e])
        protokoll = [e["palm_bearbeiten"] for e in eintraege if e.get("zugang_id") == kennung]
        self.assertEqual(protokoll, [True, False, True])

    def test_kursvorbereitung_und_projektgebundene_leitung(self):
        self.teilen("alle")
        eigner, gruppe = self.anmelden("eigner"), self.anmelden("gruppe")
        api = "/api/unterricht"
        start = self.req("GET", api, admin=True)[2]
        q = {"id": "", "titel": "Mikroklima auf der Spur", "projekt": "fremd", "ablauf": "wissenschaft",
             "lernpfad": "mikroklima_messen_modellieren", "kartieren": True, "planen": True,
             "zugang": "gruppe", "leitung": "eigner", "revision": start["revision"]}
        status, _, befund = self.req("POST", api, {**q, "pruefen": True}, admin=True)
        self.assertEqual(status, 200, befund)
        self.assertEqual({h["aktion"] for h in befund["hinweise"]}, {"messen", "planen"})
        status, _, befund = self.req("POST", api, q, admin=True)
        self.assertEqual(status, 200, befund)
        self.assertTrue(befund["gespeichert"])
        q["id"] = befund["id"]
        self.assertRegex(q["id"], r"^kurs_[a-f0-9]{16}$")
        p = self.req("GET", "/api/profil", cookie=gruppe)[2]
        self.assertEqual((p["id"], p["lernpfad"]["projekt"]), (q["id"], "fremd"))
        self.assertEqual(self.req("GET", api, cookie=gruppe)[0], 403)
        status, _, laden = self.req("GET", api, cookie=eigner)
        self.assertEqual(status, 200, laden)
        self.assertEqual(list(laden["kurse"]), [q["id"]])
        self.assertFalse(laden["konten"])
        aenderung = {**q, "zugang": None, "leitung": None, "revision": laden["revision"]}
        self.assertEqual(self.req("POST", api, {**aenderung, "projekt": "hof"}, cookie=eigner)[0], 403)
        self.assertEqual(self.req("POST", api, {**aenderung, "id": "anderer_kurs"}, cookie=eigner)[0], 403)
        self.assertEqual(self.req("POST", api, {**aenderung, "zugang": "gruppe"}, cookie=eigner)[0], 403)
        status, _, befund = self.req("POST", api, {**aenderung, "titel": "Feldpraktikum",
                                                 "aktionen": {"fall": []}}, cookie=eigner)
        self.assertTrue(befund["gespeichert"], befund)
        self.assertEqual(status, 200)
        p = self.req("GET", "/api/profil", cookie=gruppe)[2]
        schritte = p["lernpfad"]["inhalt"]["schritte"]
        self.assertEqual(next(s for s in schritte if s["id"] == "fall")["aktionen"], [])
        self.assertEqual(self.req("GET", "/lernpfad-illustration/kursort", cookie=gruppe)[0], 200)
        self.assertEqual(self.req("GET", "/lernpfad-illustration/kurszeit?sprache=en", cookie=gruppe)[0], 200)
        from klimacheck_web import beobachtungen
        q_import = {"standort": "fremd", "dateiname": "uebung.csv", "csv": ",".join(beobachtungen.FELDER) +
                    "\nA,7,50,0,tsurf,degC,2026-06-27T11:00:00+02:00,0,22\n", "quelle": "Übung",
                    "lizenz": "frei", "methode": "synthetisch", "erfasst_am": "2026-06-27", "synthetisch": True}
        import_url = "/api/unterricht/beobachtungen"
        self.assertEqual(self.req("POST", import_url, q_import, cookie=gruppe)[0], 403)
        self.assertEqual(self.req("POST", import_url, {**q_import, "standort": "hof"}, cookie=eigner)[0], 403)
        self.assertEqual(self.req("POST", import_url, q_import, cookie=eigner)[0], 200)
        self.assertTrue(self.req("GET", "/api/beobachtungen?standort=fremd", cookie=gruppe)[2][0]["synthetisch"])
        self.assertEqual(self.req("GET", "/api/admin/pipeline", cookie=eigner)[0], 401)

    def test_anmeldeseite_und_falsches_passwort(self):
        code, _, seite = self.req('GET', '/anmelden')
        self.assertEqual(code, 200)
        seite = seite.decode() if isinstance(seite, bytes) else seite
        self.assertIn('autocomplete="username"', seite)
        self.assertIn('data-i18n="ui.login.password"', seite)
        status, _, katalog = self.req('GET', '/api/sprache/en')
        self.assertEqual(status, 200)
        self.assertEqual(katalog['texte']['ui.login.password'], 'Password')
        code, _, _ = self.req('POST', '/api/anmelden', {'login': 'gruppe', 'schluessel': 'falsch', 'hinweise_gelesen': True})
        self.assertEqual(code, 403)
        self.assertEqual(self.req('GET', '/api/standorte')[0], 403)                     # ohne Sitzung

    def test_anmeldefehler_ohne_offenlegung_des_logins(self):
        d = json.loads(self.path.read_text())
        d['zugaenge']['eigner']['aktiv'] = False
        d['zugaenge']['beob']['nutzervorlage'] = 'nicht_vorhanden'
        self.path.write_text(json.dumps(za.pruefe(d)))
        for sprache, text in (('de', 'Login oder Passwort falsch'), ('en', 'Incorrect login or password')):
            for login, passwort in (('gruppe', 'falsch'), ('unbekannt', 'falsch'),
                                    ('eigner', 'eigner_passwort'), ('beob', 'beob_passwort')):
                with self.subTest(sprache=sprache, login=login):
                    code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': login, 'schluessel': passwort},
                                                   cookie=f'kc_sprache2={sprache}')
                    self.assertEqual(code, 403)
                    self.assertNotIn(b'set-cookie', kopf)
                    self.assertEqual(antwort, {'detail': 'Login oder Passwort falsch',
                        'message': {'code': 'msg.access.login_failed', 'params': {}, 'text': text}})

    def test_startseite_ohne_sitzung_zeigt_anmeldung_modell_zwei(self):
        code, _, seite = self.req('GET', '/')
        seite = seite.decode() if isinstance(seite, bytes) else seite
        self.assertEqual(code, 403)
        self.assertIn('autocomplete="username"', seite)                                  # Login und Passwort
        self.assertNotIn('Zugangstoken', seite)                                          # nicht die Seite aus Modell 1
        # Selbstregistrierung entfiel mit Schritt C: ohne Sitzung gesperrt, für den Admin keine Route.
        self.assertEqual(self.req('POST', '/api/registrieren', {'email': 'a@b.de', 'alias': 'x',
                                                                'hinweise_gelesen': True})[0], 403)
        self.assertEqual(self.req('POST', '/api/registrieren', {'email': 'a@b.de', 'alias': 'x',
                                                                'hinweise_gelesen': True}, admin=True)[0], 404)

    def test_datenschutzhinweise_einmal_je_fassung(self):
        q = {'login': 'gruppe', 'schluessel': 'gruppe_passwort'}
        code, kopf, antwort = self.req('POST', '/api/anmelden', q)
        self.assertEqual((code, antwort.get('hinweise_noetig')), (409, True))   # erst nach geprüftem Passwort
        self.assertEqual(antwort['message']['code'], 'msg.access.privacy_notice_required')
        self.assertNotIn(b'set-cookie', kopf)
        self.assertEqual(self.req('POST', '/api/anmelden', {'login': 'gruppe', 'schluessel': 'falsch'})[0], 403)
        self.anmelden('gruppe')                                                    # mit Kästchen: gespeichert
        h = json.loads(self.path.read_text())['zugaenge']['gruppe']['hinweise']
        self.assertEqual(h['fassung'], benutzer.hinweise_fassung())
        code, kopf, _ = self.req('POST', '/api/anmelden', q)
        self.assertEqual(code, 200)                                                # danach ohne Kästchen
        self.assertIn(b'set-cookie', kopf)
        seite = self.req('GET', '/anmelden')[2]
        self.assertIn('<div id="hinweisblock" hidden>', seite.decode() if isinstance(seite, bytes) else seite)

    def test_englische_datenschutzhinweise_und_gemeinsame_bestaetigung(self):
        q = {'login': 'gruppe', 'schluessel': 'gruppe_passwort'}
        de = self.req('GET', '/datenschutz?sprache=de', cookie="kc_sprache2=en")
        en = self.req('GET', '/datenschutz', cookie="kc_sprache2=en")
        self.assertEqual(de[0], 200)
        self.assertEqual(en[0], 200)
        self.assertIn(b'<html lang="de">', de[2])
        self.assertIn(b'<html lang="en">', en[2])
        self.assertIn(b'The German version is authoritative.', en[2])
        self.assertIn(b'href="/datenschutz?sprache=de"', en[2])
        self.assertEqual(self.req('POST', '/api/anmelden',
                                  {**q, 'hinweise_gelesen': True}, cookie="kc_sprache2=en")[0], 200)
        self.assertEqual(self.req('POST', '/api/anmelden', q, cookie="kc_sprache2=de")[0], 200)

    def test_datenschutz_fuer_eigene_instanz(self):
        ordner = self.h.r / "datenschutz"
        ordner.mkdir()
        (ordner / "datenschutz.html").write_text("<p>Testbetreiber</p>")
        englisch = ordner / "datenschutz.en.html"
        with patch.dict(os.environ, {"KC_DATENSCHUTZ": str(ordner)}):
            self.assertEqual(self.req("GET", "/datenschutz?sprache=en")[2], b"<p>Testbetreiber</p>")
            alt = benutzer.hinweise_fassung()
            englisch.write_text("<p>Test provider</p>")
            self.assertEqual(self.req("GET", "/datenschutz?sprache=en")[2], b"<p>Test provider</p>")
            self.assertNotEqual(benutzer.hinweise_fassung(), alt)
            self.assertEqual(self.req("GET", "/datenschutz?sprache=de")[2], b"<p>Testbetreiber</p>")

    def test_sichtbarkeit_folgt_teilen(self):
        c = self.anmelden('gruppe')
        ids = lambda: {p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=c)[2]}  # noqa: E731
        self.assertEqual(ids(), {'hof': 'geteilt'})
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=c)[0], 403)
        self.teilen('alle')
        self.assertEqual(ids(), {'hof': 'geteilt', 'fremd': 'geteilt'})
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=c)[0], 200)
        code, _, a = self.req('POST', '/api/szenario', {'standort': 'fremd', 'name': 'meins'}, cookie=c)
        self.assertEqual(code, 403, a)                                                  # geteilt: nur lesend
        p = self.req('GET', '/api/profil', cookie=c)[2]
        self.assertEqual((p['modell'], 'zugang_loeschbar' in p, p['start']['projekt'], p['gast']), (3, False, 'fremd', False))
        self.teilen([self.ids['gruppe']])                                               # Auswahl statt alle
        self.assertEqual(ids(), {'hof': 'geteilt', 'fremd': 'geteilt'})
        e = self.anmelden('eigner')
        self.assertEqual({p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=e)[2]},
                         {'hof': 'geteilt', 'fremd': 'leitung'})

    def test_geteiltes_legacy_ohne_eigene_varianten(self):
        g = self.anmelden('gruppe')
        code, _, a = self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'idee'}, cookie=g)
        self.assertEqual((code, a['message']['code']), (403, 'msg.access.template_read_only'))
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof&szenario=ist', cookie=g)[0], 200)

    def test_gast_liest_nur(self):
        b = self.anmelden('beob')
        self.assertEqual({p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=b)[2]},
                         {'fremd': 'mitglied'})                                        # „alle“ gilt nicht für Gäste
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=b)[0], 200)
        code, _, antwort = self.req('POST', '/api/szenario', {'standort': 'fremd', 'name': 'x'},
                                     cookie=b + '; kc_sprache2=en')
        self.assertEqual(code, 403)
        self.assertEqual(antwort['detail'], 'Gastzugang: nur lesen')
        self.assertEqual(antwort['message'], {'code': 'msg.access.guest_read_only', 'params': {},
                                              'text': 'Guest accounts have read-only access.'})
        self.assertTrue(self.req('GET', '/api/profil', cookie=b)[2]['gast'])

    def test_projekt_aus_vorlage_kopieren(self):
        self.teilen('alle')
        g = self.anmelden('gruppe')
        code, _, a = self.req('POST', '/api/arbeitsraum', {'standort': 'fremd', 'titel': 'Gruppe Süd'}, cookie=g)
        self.assertEqual(code, 200, a)
        self.assertTrue(a['id'].startswith('gruppe_sued_'))
        bereiche = {p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=g)[2]}
        self.assertEqual(bereiche[a['id']], 'leitung')
        code, _, s = self.req('POST', '/api/szenario', {'standort': a['id'], 'name': 'v1'}, cookie=g)
        self.assertEqual(code, 200, s)
        p = json.loads(self.path.read_text())['projekte'][a['id']]
        self.assertEqual((p['kopie_von'], p['projektleitung'], p['mitglieder'], p['geteilt_mit'], p['titel']),
                         ('fremd', self.ids['gruppe'], [self.ids['gruppe']], [], 'Gruppe Süd'))
        code, _, z = self.req('GET', f"/api/zustand?standort={a['id']}&szenario=ist", cookie=g)
        self.assertFalse(z['szenario_bearbeitbar'])                                     # Kopie: Ist bleibt
        b = self.anmelden('beob')                                                       # Gast kopiert nicht
        self.assertEqual(self.req('POST', '/api/arbeitsraum', {'standort': 'fremd', 'titel': 'Gast'}, cookie=b)[0], 403)
        e = self.anmelden('eigner')                                                     # Mitglied des Originals: nein
        self.assertEqual(self.req('GET', f"/api/zustand?standort={a['id']}", cookie=e)[0], 403)

    def test_leerprojekt_ist_privat_und_kann_kartiert_werden(self):
        from klimacheck_web.speicher import lade_standort_datei

        g, e, b = (self.anmelden(login) for login in ('gruppe', 'eigner', 'beob'))
        self.h.sp.lader = lade_standort_datei
        daten = {'name': 'schule', 'titel': 'Schulhof', 'breite': 51.0, 'laenge': 9.0, 'breite_m': 30, 'laenge_m': 20}
        route = '/api/projekt/leer'
        self.assertEqual(self.req('POST', route, daten, cookie=b)[0], 403)
        code, _, fehler = self.req('POST', route, {**daten, 'laenge_m': 501}, cookie=g + '; kc_sprache2=en')
        self.assertEqual(code, 400, fehler)
        self.assertEqual(fehler['message']['code'], 'msg.project.blank_extent_invalid')
        self.assertEqual(self.req('POST', route, daten, cookie=g)[0], 200)
        self.assertEqual(self.req('POST', route, daten, cookie=g)[0], 400)
        bestand = json.loads(self.path.read_text())['projekte']['schule']
        self.assertEqual((bestand['projektleitung'], bestand['mitglieder'], bestand['geteilt_mit'], bestand['kopie_von']),
                         (self.ids['gruppe'], [self.ids['gruppe']], [], None))
        self.assertEqual(self.req('GET', '/api/zustand?standort=schule', cookie=e)[0], 403)
        code, _, z = self.req('POST', '/api/szenario', {'standort': 'schule', 'name': 'kartierung'}, cookie=g)
        self.assertEqual(code, 200, z)
        self.assertTrue(z['leerprojekt'])
        self.assertEqual((z['epsg'], z['zelle_m'], z['spalten'], z['zeilen']), (25832, 1, 30, 20))
        self.assertAlmostEqual(z['x0'] + 15, 500000, places=5)  # UTM-Mittelmeridian
        self.assertEqual(z['bodenparameter']['3'], {'soil_type': 2, 'vegetation_type': 3})
        self.assertEqual(z['herkunft'][0][0], 3)
        self.assertEqual(z['gebaeude_hoehe'][0][0], 0)
        self.assertEqual(z['baeume'], [])
        self.assertTrue(z['szenario_bearbeitbar'])
        with patch.object(self.h.server.plan, 'luftbild', return_value=(b'bild', 'he')) as luftbild:
            code, kopf, bild = self.req('GET', '/api/plan/luftbild?standort=schule', cookie=g)
        self.assertEqual((code, kopf[b'x-klimacheck-luftbild'], bild), (200, b'he', b'bild'))
        self.assertAlmostEqual(luftbild.call_args.args[0].x0, z['x0'])
        code, _, z = self.req('POST', '/api/massnahme', {'standort': 'schule', 'szenario': 'kartierung',
            'massnahme': {'typ': 'belag', 'material': 'pflaster',
                          'rechteck': [z['x0'] + 5, z['y0'] + 5, z['x0'] + 7, z['y0'] + 7]}}, cookie=g)
        self.assertEqual(code, 200, z)
        self.assertEqual(len(z['massnahmen']), 1)
        self.assertEqual(self.req('GET', '/api/zustand?standort=schule&szenario=ist', cookie=g)[2]['massnahmen'], [])
        # Neuer Speicher liest Paket und Kartierung erneut von Platte; die API verwendet danach diesen Stand.
        neu = type(self.h.sp)(self.h.sp.k)
        with patch.object(self.h.server, 'sp', neu):
            code, _, wieder = self.req('GET', '/api/zustand?standort=schule&szenario=kartierung', cookie=g)
            self.assertEqual(code, 200, wieder)
            self.assertEqual(wieder['massnahmen'], z['massnahmen'])
            for feld in ('boden_code', 'herkunft', 'gebaeude_hoehe', 'x0', 'y0', 'epsg'):
                self.assertEqual(wieder[feld], z[feld], feld)
            self.assertEqual(self.req('GET', '/api/zustand?standort=schule', cookie=e)[0], 403)

    def test_mitglied_entfernen_weist_die_naechste_anfrage_ab(self):
        self.h.sp.neues_szenario('fremd', 'west')
        konto = self.anmelden('gruppe')
        _, _, admin = self.req('GET', '/api/admin/zugaenge', admin=True)

        def aendern(aktion, **daten):
            nonlocal admin
            code, _, admin = self.req('POST', '/api/admin/zugaenge',
                                      {'aktion': aktion, 'daten': daten, 'revision': admin['revision']}, admin=True)
            self.assertEqual(code, 200, admin)

        def projektbereich():
            code, _, liste = self.req('GET', '/api/standorte', cookie=konto)
            self.assertEqual(code, 200, liste)
            return next((p['bereich'] for p in liste if p['id'] == 'fremd'), None)

        self.assertIsNone(projektbereich())
        aendern('mitglied_hinzufuegen', projekt='fremd', login='gruppe')
        self.assertEqual(admin['projekte']['fremd']['mitglieder'], ['eigner', 'beob', 'gruppe'])
        self.assertEqual(projektbereich(), 'mitglied')
        code, _, z = self.req('GET', '/api/zustand?standort=fremd&szenario=west', cookie=konto)
        self.assertEqual(code, 403, z)              # Schritt 4: fremde Variante ohne Freigabe nicht sichtbar
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=konto)[0], 200)
        aendern('mitglied_entfernen', projekt='fremd', login='gruppe')
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=west', cookie=konto)[0], 403)
        self.assertIsNone(projektbereich())
        # Leitung übertragen: die neue Leitung sieht und bearbeitet alles, die bisherige bleibt Mitglied
        aendern('projekt_setzen', projekt='fremd', projektleitung='gruppe')
        self.assertEqual(projektbereich(), 'leitung')
        code, _, z = self.req('POST', '/api/szenario', {'standort': 'fremd', 'name': 'neu'}, cookie=konto)
        self.assertEqual(code, 200, z)
        e = self.anmelden('eigner')
        self.assertEqual({p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=e)[2]}['fremd'], 'mitglied')

    def test_mitglied_mit_variantenauswahl_und_startprojekt(self):
        p = self.h.d['profile']['unterricht']
        p['rechte'] = list(dict.fromkeys([*p['rechte'], 'exportieren', 'importieren']))
        profile.Profile(self.h.pfad).speichern(self.h.d)
        sp = self.h.sp
        sp.projekt_anlegen('p17', 'fremd', 'Projekt 17')
        for sid in ('p17', 'fremd'):
            for name in ('x', 'y', 'z', 'geheim'):
                sp.neues_szenario(sid, name)
        konto = self.anmelden('gruppe')
        _, _, admin = self.req('GET', '/api/admin/zugaenge', admin=True)

        def aendern(aktion, daten, status=200):
            nonlocal admin
            code, _, r = self.req('POST', '/api/admin/zugaenge',
                                   {'aktion': aktion, 'daten': daten, 'revision': admin['revision']}, admin=True)
            self.assertEqual(code, status, r)
            if code == 200:
                admin = r
            return r

        # Übergangsauswahl wie nach der Umstellung (Schritt 4 ersetzt sie): Mitglied mit Variantenauswahl
        aendern('mitglied_hinzufuegen', {'projekt': 'p17', 'login': 'gruppe'})
        d = json.loads(self.path.read_text())
        d['projekte']['p17']['variantenauswahl'] = {self.ids['gruppe']: {'sichtbar': ['x', 'y', 'z'], 'bearbeitbar': ['z']}}
        self.path.write_text(json.dumps(za.pruefe(d)))
        admin = self.req('GET', '/api/admin/zugaenge', admin=True)[2]
        aendern('projekt_setzen', {'projekt': 'fremd', 'geteilt_mit': 'alle'})
        aendern('zugang_aendern', {'login': 'gruppe', 'startprojekt': 'p17'})
        self.assertEqual(admin['projekte']['p17']['variantenauswahl']['gruppe'],
                         {'sichtbar': ['x', 'y', 'z'], 'bearbeitbar': ['z']})
        profilstand = self.req('GET', '/api/profil', cookie=konto)[2]
        # Schritt 4: das Ist ist für Mitglieder immer sichtbar, die Auswahl gilt zusätzlich
        self.assertEqual(profilstand['start'], {'projekt': 'p17', 'szenario': 'ist', 'projekte': ['p17', 'fremd', 'hof']})
        self.assertIsNotNone(profilstand['leerprojekt'])
        self.assertEqual({p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=konto)[2]},
                         {'fremd': 'geteilt', 'p17': 'mitglied', 'hof': 'geteilt'})
        for name, erwartet in (('x', 200), ('y', 200), ('z', 200), ('ist', 200), ('geheim', 403)):
            code, _, r = self.req('GET', '/api/zustand?standort=p17&szenario=' + name, cookie=konto)
            self.assertEqual(code, erwartet, r)
            if code == 200:
                self.assertEqual(r['szenarien'], ['ist', 'x', 'y', 'z'])
                self.assertEqual(r['szenario_bearbeitbar'], name == 'z')
        for name, erwartet in (('x', 403), ('z', 200)):
            code, _, r = self.req('POST', '/api/szenario/beschreibung',
                                   {'standort': 'p17', 'szenario': name, 'beschreibung': 'Bearbeitet'}, cookie=konto)
            self.assertEqual(code, erwartet, r)
        belegen = {'standort': 'p17', 'szenario': 'z',
                   'massnahme': {'typ': 'belag', 'material': 'pflaster', 'rechteck': [1004, 2004, 1006, 2006]}}
        code, _, r = self.req('POST', '/api/massnahme', belegen, cookie=konto)
        self.assertEqual(code, 200, r)
        self.assertEqual(len(r['massnahmen']), 1)
        self.assertEqual(self.req('POST', '/api/massnahme', {**belegen, 'szenario': 'y'}, cookie=konto)[0], 403)
        code, kopf, r = self.req('POST', '/api/admin/ansicht', {'login': 'gruppe'}, admin=True)
        self.assertEqual(code, 200, r)
        vorschau = kopf[b'set-cookie'].decode().split(';')[0]
        code, _, r = self.req('GET', '/api/zustand?standort=p17&szenario=z', cookie=vorschau, admin=True)
        self.assertEqual(code, 200, r)
        self.assertFalse(r['szenario_bearbeitbar'])
        self.assertEqual(self.req('POST', '/api/massnahme', belegen, cookie=vorschau, admin=True)[0], 403)
        code, _, export = self.req('GET', '/api/szenario/export?standort=p17&szenario=z', cookie=konto)
        self.assertEqual(code, 200, export)
        neu = {'standort': 'p17', 'name': 'neu', 'typ': 'test', 'tags': ['synthetisch']}
        # Schritt 4: Kopie als eigene Variante ja, Import bleibt bei der Projektleitung
        code, _, r = self.req('POST', '/api/szenario/import', {**neu, 'inhalt': export}, cookie=konto)
        self.assertEqual((code, r['message']['code']), (403, 'msg.access.member_lead_only'), r)
        code, _, r = self.req('POST', '/api/szenario', {**neu, 'kopie_von': 'z'}, cookie=konto)
        self.assertEqual(code, 200, r)
        self.assertTrue(r['szenario_bearbeitbar'])
        self.assertEqual(json.loads(self.path.read_text())['szenarioeigentum']['p17/neu']['ersteller_id'], self.ids['gruppe'])
        self.assertEqual(self.req('POST', '/api/szenario', {**neu, 'name': 'neu2', 'kopie_von': 'geheim'},
                                  cookie=konto)[0], 403)                      # nur Kopien von Sichtbarem
        admin = self.req('GET', '/api/admin/zugaenge', admin=True)[2]       # neue Variante: neue Revision
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof', cookie=konto)[0], 200)      # geteilt
        aendern('zugang_aendern', {'login': 'gruppe', 'gast': True})
        self.assertFalse(self.req('GET', '/api/zustand?standort=p17&szenario=z', cookie=konto)[2]['szenario_bearbeitbar'])
        self.assertEqual(self.req('POST', '/api/massnahme', belegen, cookie=konto)[0], 403)
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof', cookie=konto)[0], 403)      # „alle“: ohne Gäste
        aendern('zugang_aendern', {'login': 'gruppe', 'gast': False})
        aendern('mitglied_entfernen', {'projekt': 'p17', 'login': 'gruppe'})
        self.assertEqual(self.req('GET', '/api/zustand?standort=p17&szenario=z', cookie=konto)[0], 403)
        self.assertEqual(self.req('GET', '/api/profil', cookie=konto)[2]['start']['projekt'], 'fremd')

    def test_gast_liest_fertige_laeufe_seiner_auswahl_und_geteilte_laeufe(self):
        sp = self.h.sp
        sp.projekt_anlegen('opendata', 'fremd', 'OpenData')
        sp.projekt_anlegen('intern', 'fremd', 'Intern')
        sp.neues_szenario('hof', 'privat')
        sp.neues_szenario('opendata', 'massnahme')

        def lauf(fall, standort, szenario, *, fertig=True):
            job = sp.k.jobs / fall
            job.mkdir(parents=True)
            (job / f'{fall}_fall.json').write_text(json.dumps({
                'fall': fall, 'standort_id': standort, 'szenario_name': szenario,
            }))
            if fertig:
                (job / 'FERTIG').touch()

        lauf('stamm', 'hof', 'ist')
        lauf('nicht_im_stamm', 'hof', 'ist')
        lauf('privat', 'hof', 'privat')
        lauf('fertig', 'opendata', 'massnahme')
        lauf('angefangen', 'opendata', 'massnahme', fertig=False)
        status, _, admin = self.req('GET', '/api/admin/zugaenge', admin=True)
        self.assertEqual(status, 200, admin)

        def aendern(aktion, **daten):
            nonlocal admin
            status, _, admin = self.req('POST', '/api/admin/zugaenge',
                                       dict(aktion=aktion, daten=daten, revision=admin['revision']), admin=True)
            self.assertEqual(status, 200, admin)

        passwort = 'Gast_Passwort7'
        aendern('zugang_anlegen', login='gast', nutzervorlage='offen', gast=True, passwort=passwort)
        aendern('projekt_setzen', projekt='intern', geteilt_mit='alle', projektleitung='eigner')
        for sid in ('hof', 'fremd', 'opendata'):
            aendern('mitglied_hinzufuegen', projekt=sid, login='gast')
        aendern('zugang_aendern', login='gast', startprojekt='opendata')
        d = json.loads(self.path.read_text())                     # Übergangsauswahl und geteilte Läufe wie nach der Umstellung
        gid = d['zugaenge']['gast']['id']
        d['projekte']['hof'].update(geteilte_laeufe=['stamm', 'privat'],
                                    variantenauswahl={gid: {'sichtbar': ['ist'], 'bearbeitbar': []}})
        d['projekte']['fremd']['variantenauswahl'] = {gid: {'sichtbar': ['ist'], 'bearbeitbar': []}}
        d['projekte']['opendata']['variantenauswahl'] = {gid: {'sichtbar': ['massnahme'], 'bearbeitbar': []}}
        self.path.write_text(json.dumps(za.pruefe(d)))
        with self.assertRaises(ValueError):                       # Gast leitet nicht
            za.verwalten(d, 'projekt_setzen', {'projekt': 'intern', 'projektleitung': 'gast'}, {})
        konto = self.anmelden('gast', passwort)
        status, _, profil = self.req('GET', '/api/profil', cookie=konto)
        self.assertEqual(status, 200, profil)
        self.assertEqual(set(profil['start']['projekte']), {'hof', 'fremd', 'opendata'})
        self.assertEqual(profil['start']['projekt'], 'opendata')
        self.assertEqual(profil['profil']['rechte'], [])
        self.assertEqual(profil['szenarien']['opendata']['bearbeitbar'], [])
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof&szenario=ist', cookie=konto)[0], 200)
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof&szenario=privat', cookie=konto)[0], 403)
        self.assertEqual(self.req('GET', '/api/zustand?standort=intern', cookie=konto)[0], 403)
        self.assertEqual(self.req('GET', '/api/admin/zugaenge', cookie=konto)[0], 401)
        with patch.object(self.h.server.ergebnisse, 'meta', return_value={'groessen': {}, 'zeiten': {}}) as meta:
            for fall, erwartet in (('stamm', 200), ('fertig', 200), ('nicht_im_stamm', 403),
                                    ('privat', 403), ('angefangen', 403)):
                status, _, antwort = self.req('GET', '/api/ergebnis/meta?fall=' + fall, cookie=konto)
                self.assertEqual(status, erwartet, (fall, antwort))
            self.assertEqual(meta.call_count, 2)

        for pfad, daten in (('/api/berechnen', {'standort': 'hof', 'szenario': 'ist'}),
                            ('/api/lauf', {'fall': 'stamm'}),
                            ('/api/szenario/beschreibung', {'standort': 'opendata', 'szenario': 'massnahme'}),
                            ('/api/lieferung/roh', {'fall': 'stamm'}),
                            ('/api/export', {'fall': 'stamm'})):
            self.assertEqual(self.req('POST', pfad, daten, cookie=konto)[0], 403, pfad)
        self.assertEqual(self.req('GET', '/api/lieferung?fall=stamm', cookie=konto)[0], 403)
        status, _, antwort = self.req('POST', '/api/ergebnis/reihe',
                                     {'fall': 'stamm', 'groesse': 'tsurf', 'orte': [{}] * 17}, cookie=konto)
        self.assertEqual((status, antwort['message']['code']), (403, 'msg.access.guest_series_limit'))
        with patch.object(self.h.server.GAST_AUSWERTUNGEN, 'acquire', return_value=False):
            status, _, antwort = self.req('GET', '/api/zustand?standort=hof', cookie=konto)
            self.assertEqual((status, antwort['message']['code']), (429, 'msg.access.guest_busy'))
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof', cookie=konto)[0], 200)
        _, _, admin = self.req('GET', '/api/admin/zugaenge', admin=True)
        aendern('zugang_aendern', login='gast', aktiv=False)
        self.assertEqual(self.req('GET', '/api/standorte', cookie=konto)[0], 403)

    def test_admin_verwaltung_und_ansicht(self):
        gruppe = self.anmelden('gruppe')
        code, _, profil = self.req('GET', '/api/profil', cookie=gruppe)
        self.assertEqual(code, 200, profil)
        self.assertEqual((profil['login'], profil['id']), ('gruppe', 'unterricht'))
        self.assertIsNone(self.req('GET', '/api/profil', admin=True)[2]['login'])
        code, _, d = self.req('GET', '/api/admin/zugaenge', admin=True)
        self.assertEqual(code, 200, d)
        self.assertTrue(all('passwort' not in z for z in d['zugaenge']))
        code, _, d2 = self.req('POST', '/api/admin/zugaenge', {'aktion': 'zugang_anlegen', 'revision': d['revision'],
                                                               'daten': {'nutzervorlage': 'unterricht', 'login': 'gruppe2'}}, admin=True)
        self.assertEqual(code, 200, d2)
        self.assertTrue(d2['startpasswort'])
        self.assertEqual(set(d2['staende']), {e['id'] for e in d2['katalog']})
        self.assertNotIn('bereiche', d2)
        code, _, konflikt = self.req('POST', '/api/admin/zugaenge',
                                      {'aktion': 'zugang_anlegen', 'revision': d['revision'],
                                       'daten': {'nutzervorlage': 'unterricht', 'login': 'gruppe3'}},
                                      admin=True, cookie='kc_sprache2=en')
        self.assertEqual(code, 409)
        self.assertEqual(konflikt['message'], {'code': 'msg.access.changed_reload', 'params': {},
                                               'text': 'The accounts have changed. Reload the overview.'})
        code, _, abgewiesen = self.req('GET', '/api/admin/zugaenge', cookie='kc_sprache2=en')
        self.assertEqual(code, 401)
        self.assertEqual(abgewiesen['message']['text'], 'Sign in as an administrator.')
        code, kopf, _ = self.req('POST', '/api/admin/ansicht', {'login': 'gruppe'}, admin=True)
        ansicht = kopf[b'set-cookie'].decode().split(';')[0]
        p = self.req('GET', '/api/profil', cookie=ansicht, admin=True)[2]
        self.assertEqual((p['admin'], p['ansicht_als'], p['login'], p['id']),
                         (False, 'gruppe', 'gruppe', 'unterricht'))
        code, _, antwort = self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'y'},
                                     cookie=ansicht + '; kc_sprache2=en', admin=True)
        self.assertEqual(code, 403)
        self.assertEqual(antwort['message']['code'], 'msg.access.admin_view_read_only')
        self.assertEqual(self.req('GET', '/api/admin/zugaenge', cookie=ansicht, admin=True)[0], 200)

    def test_verwaltungsfehler_in_beiden_sprachen_ohne_aenderung_der_zugangsdatei(self):
        pfad = '/api/admin/zugaenge'
        revision = self.req('GET', pfad, admin=True)[2]['revision']
        datei = self.path.read_bytes()
        faelle = (
            ('zugang_anlegen', {'login': '!', 'nutzervorlage': 'unterricht'}, 'login_name_invalid',
             {'min_length': 2, 'max_length': 40}, '2 to 40 characters'),
            ('zugang_aendern', {'login': 'gruppe', 'aktiv': 'ja'}, 'msg.common.boolean_required',
             {'field': 'access.active'}, 'Active'),
            ('zugang_aendern', {'login': 'gruppe', 'rechte': {'fliegen': True}}, 'rights_invalid', {},
             'known permissions'),
            ('mitglied_hinzufuegen', {'projekt': 'fremd', 'login': 'fehlt'}, 'admin_access_not_found',
             {'login': 'fehlt'}, 'Account fehlt was not found.'),
            ('zugang_entfernen', {'login': 'eigner'}, 'access_leads_projects',
             {'projects': ['fremd']}, 'Transfer the project lead first.'),
            ('projekt_setzen', {'projekt': 'fremd', 'projektleitung': 'beob'}, 'project_lead_guest', {}, 'cannot lead'),
            ('projekt_setzen', {'projekt': 'fremd', 'geteilt_mit': 'bereich'}, 'shared_with_invalid', {}, 'list of logins'),
            ('projekt_setzen', {'projekt': 'fremd', 'geteilt_mit': ['beob']}, 'shared_with_member', {}, 'already see'),
            ('mitglied_entfernen', {'projekt': 'fremd', 'login': 'eigner'}, 'member_is_lead', {}, 'remains a member'),
            ('zugang_aendern', {'login': 'gruppe', 'startprojekt': 'fremd'}, 'start_project_not_member',
             {'project_id': 'fremd'}, 'start project'),
            ('bereich_setzen', {'kennung': 'neu', 'name': 'Neu'}, 'admin_action_unknown', {'action': 'bereich_setzen'},
             'is unknown'),
            ('projekt_setzen', {'projekt': '../ungueltig'}, 'project_id_invalid', {}, 'The project ID is invalid.'),
        )
        for aktion, daten, schluessel, params, englisch in faelle:
            with self.subTest(aktion=aktion, schluessel=schluessel):
                q = {'aktion': aktion, 'revision': revision, 'daten': daten}
                de, en = (self.req('POST', pfad, q, admin=True, cookie=f'kc_sprache2={lang}')
                          for lang in ('de', 'en'))
                self.assertEqual((de[0], en[0]), (400, 400), (de[2], en[2]))
                self.assertEqual(de[2]['detail'], en[2]['detail'])
                code = schluessel if schluessel.startswith('msg.') else 'msg.access.' + schluessel
                for antwort in (de[2], en[2]):
                    self.assertEqual(antwort['message']['code'], code)
                    self.assertEqual(antwort['message']['params'], params)
                self.assertNotEqual(de[2]['message']['text'], en[2]['message']['text'])
                self.assertIn(englisch, en[2]['message']['text'])
        self.assertEqual(self.path.read_bytes(), datei)

    def test_dateifehler_zeigen_die_diagnose_nur_im_protokoll(self):
        datei = self.h.r / 'benutzer_history.json'
        datei.write_text('{"version": 0, "besuche": []}')
        d = json.loads(self.path.read_text())
        d['projekte']['fremd']['geteilt_mit'] = 'unbekannter_bereich'
        with patch.object(self.h.sp, 'protokolliere') as log:
            for lang, text in (('de', 'Die Besuchsdatei ist ungültig'), ('en', 'The visit history file is invalid')):
                code, _, antwort = self.req('GET', '/api/admin/praesenz', admin=True, cookie=f'kc_sprache2={lang}')
                self.assertEqual(code, 200)
                self.assertEqual(antwort['message']['code'], 'msg.access.history_file_invalid')
                self.assertEqual(antwort['message']['params'], {})
                self.assertIn(text, antwort['message']['text'])
                self.assertNotIn(str(datei), json.dumps(antwort))
            self.path.write_text(json.dumps(d))
            for lang, text in (('de', 'Die Zugangsdatei ist ungültig'), ('en', 'The account file is invalid')):
                code, _, antwort = self.req('GET', '/api/admin/zugaenge', admin=True, cookie=f'kc_sprache2={lang}')
                self.assertEqual(code, 400)
                self.assertEqual(antwort['message']['code'], 'msg.access.user_file_invalid')
                self.assertEqual(antwort['message']['params'], {})
                self.assertIn(text, antwort['message']['text'])
                self.assertNotIn('unbekannter_bereich', json.dumps(antwort))
            befunde = {aufruf.kwargs.get('code'): aufruf.kwargs['nur_protokoll']['diagnostic_detail']
                       for aufruf in log.call_args_list if 'nur_protokoll' in aufruf.kwargs}
        self.assertIn('version 1', befunde['msg.access.history_file_invalid'])
        self.assertIn('shared_with', befunde['msg.access.user_file_invalid'])
        self.assertEqual(datei.read_text(), '{"version": 0, "besuche": []}')


class TunnelSchutz(unittest.TestCase):
    """Anfragen über den Tunnel kommen von 127.0.0.1, gelten aber nie als lokal."""
    @classmethod
    def setUpClass(cls):
        hilfe.ProfilAPI.setUpClass()

    @classmethod
    def tearDownClass(cls):
        hilfe.ProfilAPI.tearDownClass()

    def setUp(self):
        self.h = hilfe.ProfilAPI('test_localhost_ist_kein_admin')
        self.h.setUp()
        self.addCleanup(self.h.tearDown)
        self.h.server._admin_versuche.clear()

    def req(self, method, path, data=None, headers=None):
        return asyncio.run(hilfe.asgi(self.h.server.app, method, path, data, None, headers))

    def test_ueber_tunnel_und_lokal_nur_mit_zugang(self):
        """Schritt A: kein Modus ohne Anmeldung, kein LAN-Schlüssel, auch nicht am Rechner selbst."""
        fern = {'Cf-Connecting-Ip': '203.0.113.7', 'Cookie': 'kc_sprache2=en'}
        with patch.dict(os.environ, {'KC_ZUGANG': 'geheim'}):
            for kopf in (None, fern, {**fern, 'X-KC-Zugang': 'geheim'}):
                code, _, antwort = self.req('GET', '/api/standorte', headers=kopf)
                self.assertEqual(code, 403, kopf)
                self.assertEqual(antwort['message']['code'], 'msg.access.login_required')

    def test_adminsperre_je_absender(self):
        a, b = {'Cf-Connecting-Ip': '203.0.113.7'}, {'Cf-Connecting-Ip': '198.51.100.9'}
        for _ in range(5):
            self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, a)[0], 401)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, a)[0], 429)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, b)[0], 401)


if __name__ == '__main__':
    unittest.main()
