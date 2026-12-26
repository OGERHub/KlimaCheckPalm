"""Nutzerverwaltung Schritt 1a: Wegtabelle, Profil „offen“ ohne Sonderbehandlung, Laufnotiz in Modell 2.

Die Ausnahmen der Wegtabelle stehen hier unabhängig vom Servercode, damit ein neuer schreibender Weg ohne Recht
auffällt, statt still durch eine Ausnahme im Code zu rutschen. Nur synthetische Bestände.
"""
import json
import os
import unittest
from unittest.mock import MagicMock, patch

from fastapi.routing import APIRoute

from web.tests import test_profile as hilfe
from klimacheck_web import profile
from klimacheck_web import zugaenge as za

SCHREIBEND = {"POST", "PUT", "PATCH", "DELETE"}
# Anmeldung und Sitzung: vor jeder Profilprüfung (server.py, Menge ``offen`` in der Middleware).
ANMELDEWEGE = {("POST", "/api/registrieren"), ("POST", "/api/anmelden"), ("POST", "/api/abmelden"),
               ("DELETE", "/api/zugang")}
# Lesende Auswertungen mit JSON-Körper.
LESEND = {("POST", "/api/antrieb/vorschau"), ("POST", "/api/fall/fft_vorschau"), ("POST", "/api/ergebnis/reihe"), ("POST", "/api/ergebnis/bilanz"),
          ("POST", "/api/ergebnis/tiefe"), ("POST", "/api/lauf/vergleichsbericht")}
# Kursleitung prüft der Endpunkt für die konkrete Profil- bzw. Projektkennung.
EIGENE_PRUEFUNG = {("POST", "/api/unterricht"), ("POST", "/api/unterricht/beobachtungen"),
                   ("POST", "/api/unterricht/hoehen")}   # Projektleitung oder Admin (server._leitet), creu 26.12.2026


def schreibende_wege(app):
    return {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods & SCHREIBEND}


class Wegtabelle(unittest.TestCase):
    def setUp(self):
        from klimacheck_web import server
        self.wege = schreibende_wege(server.app)

    def test_jeder_schreibende_weg_hat_ein_recht_oder_eine_benannte_ausnahme(self):
        offen = {w for w in self.wege if not w[1].startswith("/api/admin/")}
        offen -= ANMELDEWEGE | LESEND | EIGENE_PRUEFUNG
        tabelle = {w for w in profile.WEGRECHTE if w[0] in SCHREIBEND}
        self.assertEqual(sorted(offen - tabelle), [], "schreibender Weg ohne Recht")
        self.assertEqual(sorted(tabelle - offen), [], "Tabelleneintrag ohne Weg oder als Ausnahme geführt")
        self.assertEqual(sorted(set(profile.WEGRECHTE.values()) - set(profile.RECHTE)), [])

    def test_laufnotiz_verlangt_rechnen(self):
        self.assertEqual(profile.WEGRECHTE[("POST", "/api/lauf/notiz")], "rechnen")


class OffenesProfil(unittest.TestCase):
    """Nachweis: Wer bisher das Profil „offen“ hatte, behält jeden heutigen Weg über ein Recht."""

    def setUp(self):
        from klimacheck_web import server
        self.wege = schreibende_wege(server.app)
        self.p = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["offen"]

    def test_offen_ist_keine_sonderbehandlung_mehr(self):
        self.assertFalse(hasattr(profile, "offen"))

    def test_jedes_recht_der_wegtabelle_ist_im_profil_offen(self):
        fehlt = sorted({r for r in profile.WEGRECHTE.values() if not profile.hat(self.p, r)})
        self.assertEqual(fehlt, [])

    def test_rechtepruefung_weist_keinen_weg_ab(self):
        """Kein Weg scheitert an der Rechteprüfung. Ohne Anfragekörper weist die nachgelagerte Fachprüfung
        (z. B. leere Maßnahme) teils ab oder bricht ab; das betrifft die Eingabe, nicht das Recht."""
        sp, bt = MagicMock(), MagicMock()
        rechtecodes = {"msg.access.permission_denied", "msg.teaching_profile.action_not_permitted"}
        for m, pfad in sorted(self.wege):
            if pfad.startswith("/api/admin/") or (m, pfad) in ANMELDEWEGE:
                continue
            with self.subTest(methode=m, pfad=pfad):
                try:
                    profile.pruefe_anfrage(sp, bt, self.p, m, pfad, {}, {})
                except profile.Verboten as e:
                    self.assertNotIn(getattr(e, "code", None), rechtecodes, f"{m} {pfad}: {e}")
                except (KeyError, TypeError, AttributeError, ValueError):
                    pass


class BatchStartOhneName(unittest.TestCase):
    """Ein Batch-Start ohne Namen darf die Anfrageprüfung nicht abbrechen; abweisen soll ihn das Datenmodell (422)."""

    def test_rechtepruefung_ohne_namen(self):
        p = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["wissenschaft"]
        bt = MagicMock()
        self.assertIsNone(profile.pruefe_anfrage(MagicMock(), bt, p, "POST", "/api/batch/start", {}, {}))
        bt._lesen.assert_not_called()

    def test_ohne_rechnen_bleibt_abgewiesen(self):
        p = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["wissenschaft"]
        p["rechte"] = [r for r in p["rechte"] if r != "rechnen"]
        with self.assertRaises(profile.Verboten) as e:
            profile.pruefe_anfrage(MagicMock(), MagicMock(), p, "POST", "/api/batch/start", {}, {})
        self.assertEqual(e.exception.code, "msg.access.permission_denied")


class AltfallStart(unittest.TestCase):
    """Auch ein Profil ohne jede Einschränkung startet vorbereitete Altfälle ohne Webprofil nicht mehr; nur der Admin."""

    def test_altfall_ohne_webprofil_nur_admin(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        p = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["offen"]
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "altfall").mkdir()
            sp = SimpleNamespace(k=SimpleNamespace(jobs=Path(tmp)), _fall=lambda f: f)
            profile.start_pruefen(sp, None, "altfall")                      # Admin
            with self.assertRaises(profile.Verboten) as e:
                profile.start_pruefen(sp, p, "altfall")
            self.assertEqual(e.exception.code, "msg.teaching_profile.legacy_case_start_restricted")


class LaufnotizModellZwei(unittest.TestCase):
    """Fehlerbehebung: Die Laufnotiz war für Zugänge in Modell 2 ohne Tabelleneintrag gesperrt."""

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
        ohne = json.loads(json.dumps(self.h.d['profile']['unterricht']))
        ohne['titel'] = 'Ohne Rechnen'
        ohne['rechte'] = [r for r in ohne['rechte'] if r != 'rechnen']
        self.h.d['profile']['ohne_rechnen'] = ohne
        self.h.schule()
        self.h.server._anmeldeversuche.clear()
        d = za.leer()
        for login, gast in (('eigner', False), ('gruppe', False), ('beob', True)):
            d['zugaenge'][login] = za.zugang_neu(login, login + '_passwort', 'unterricht', gast=gast)
        ids = {k: z['id'] for k, z in d['zugaenge'].items()}
        d['projekte']['hof'] = {**za.projekt_neu('Hof', ids['gruppe']), 'geteilt_mit': [ids['eigner']],
                                'geteilte_laeufe': ['fremdlauf']}
        d['projekte']['fremd'] = za.projekt_neu('Fremd', ids['eigner'])
        d['projekte']['fremd']['mitglieder'].append(ids['beob'])
        for fall, standort, ersteller in (('eigenlauf', 'fremd', 'eigner'), ('fremdlauf', 'hof', 'eigner'),
                                          ('gruppenlauf', 'hof', 'gruppe')):
            job = self.h.sp.k.jobs / fall
            job.mkdir(parents=True)
            (job / f'{fall}_fall.json').write_text(json.dumps({'fall': fall, 'standort_id': standort,
                                                               'szenario_name': 'ist'}))
            (job / 'FERTIG').touch()
            d['laufordnung'][fall] = {'ersteller_id': ids[ersteller], 'ersteller': ersteller, 'erstellt': za.jetzt()}
        self.path.write_text(json.dumps(za.pruefe(d)))

    def anmelden(self, login):
        code, kopf, antwort = self.notiz_req('POST', '/api/anmelden', {'login': login, 'schluessel': login + '_passwort',
                                                                       'hinweise_gelesen': True})
        self.assertEqual(code, 200, antwort)
        return kopf[b'set-cookie'].decode().split(';')[0]

    def notiz_req(self, method, path, data=None, cookie=None):
        import asyncio
        return asyncio.run(hilfe.asgi(self.h.server.app, method, path, data, cookie))

    def notiz(self, cookie, fall):
        return self.notiz_req('POST', '/api/lauf/notiz', {'fall': fall, 'text': 'Beobachtung', 'zweck': '', 'tags': []},
                              cookie + '; kc_sprache2=en')

    def test_rechnen_und_schreibbarer_lauf(self):
        code, _, antwort = self.notiz(self.anmelden('eigner'), 'eigenlauf')
        self.assertEqual(code, 200, antwort)
        self.assertIn('Beobachtung', json.dumps(antwort))
        code, _, antwort = self.notiz(self.anmelden('gruppe'), 'gruppenlauf')
        self.assertEqual(code, 200, antwort)

    def test_ohne_rechnen_abgewiesen(self):
        d = json.loads(self.path.read_text())
        d['zugaenge']['eigner']['nutzervorlage'] = 'ohne_rechnen'
        self.path.write_text(json.dumps(d))
        code, _, antwort = self.notiz(self.anmelden('eigner'), 'eigenlauf')
        self.assertEqual(code, 403, antwort)
        self.assertEqual(antwort['message']['code'], 'msg.access.permission_denied')
        self.assertEqual(antwort['message']['params']['permission'], 'run_simulations')

    def test_laufzugriffspruefung_bleibt_wirksam(self):
        # Die Projektleitung ist im Projekt Chef (creu 26.12.2026): sie schreibt auch an fremden und geteilten Läufen.
        code, _, antwort = self.notiz(self.anmelden('gruppe'), 'fremdlauf')
        self.assertEqual(code, 200, antwort)
        # Ein Mitglied an einem Lauf der Leitung: abgewiesen, schon weil die Laufnotiz bei der Leitung bleibt
        # (member_lead_only, 4b-1). Den Laufzugriff fremder Läufe prüft test_rechte_http (test_5) über echtes HTTP.
        d = json.loads(self.path.read_text())
        d['zugaenge']['zweit'] = za.zugang_neu('zweit', 'zweit_passwort', 'unterricht')
        d['projekte']['hof']['mitglieder'].append(d['zugaenge']['zweit']['id'])
        self.path.write_text(json.dumps(za.pruefe(d)))
        code, _, antwort = self.notiz(self.anmelden('zweit'), 'gruppenlauf')
        self.assertEqual(code, 403, antwort)
        self.assertEqual(antwort['message']['code'], 'msg.access.member_lead_only')

    def test_loeschen_durch_die_projektleitung(self):
        """Projektleitung ist Chef (creu 26.12.2026): DELETE /api/fall auch für die Leitung an Läufen ihres Projekts,
        mit derselben Bestätigung wie beim Admin (genaue Fallkennung); ein Mitglied und fremde Projekte nicht."""
        d = json.loads(self.path.read_text())
        d['zugaenge']['gruppe']['nutzervorlage'] = 'lehrkraft'                 # Recht laeufe_loeschen
        d['zugaenge']['zweit'] = za.zugang_neu('zweit', 'zweit_passwort', 'lehrkraft')
        d['projekte']['hof']['mitglieder'].append(d['zugaenge']['zweit']['id'])
        self.path.write_text(json.dumps(za.pruefe(d)))
        leitung, mitglied = self.anmelden('gruppe'), self.anmelden('zweit')
        loeschen = lambda c, fall, b: self.notiz_req('DELETE', f'/api/fall?fall={fall}&bestaetigung={b}', None, c)  # noqa: E731
        code, _, antwort = loeschen(leitung, 'fremdlauf', '')
        self.assertEqual((code, antwort['message']['code']), (403, 'msg.access.delete_run_admin_only'), antwort)
        code, _, antwort = loeschen(mitglied, 'gruppenlauf', 'gruppenlauf')
        self.assertEqual(code, 403, antwort)
        self.assertTrue((self.h.sp.k.jobs / 'gruppenlauf').exists())
        code, _, antwort = loeschen(leitung, 'eigenlauf', 'eigenlauf')        # Projekt fremd: nicht ihres
        self.assertEqual(code, 403, antwort)
        self.assertTrue((self.h.sp.k.jobs / 'eigenlauf').exists())
        code, _, antwort = loeschen(leitung, 'fremdlauf', 'fremdlauf')        # Lauf eines anderen in ihrem Projekt
        self.assertEqual(code, 200, antwort)
        self.assertFalse((self.h.sp.k.jobs / 'fremdlauf').exists())

    def test_batchstart_ohne_namen_422_statt_abbruch(self):
        d = json.loads(self.path.read_text())
        d['zugaenge']['eigner']['nutzervorlage'] = 'wissenschaft'
        self.path.write_text(json.dumps(d))
        code, _, antwort = self.notiz_req('POST', '/api/batch/start', {}, self.anmelden('eigner'))
        self.assertEqual(code, 422, antwort)

    def test_nur_sehen_reicht_nicht(self):
        # Notizen von Zugängen, die einen Lauf nur sehen: zurückgestellt (partizipativer Bereich).
        code, _, antwort = self.notiz(self.anmelden('beob'), 'eigenlauf')
        self.assertEqual(code, 403, antwort)
        self.assertEqual(antwort['message']['code'], 'msg.access.guest_read_only')


if __name__ == '__main__':
    unittest.main()
