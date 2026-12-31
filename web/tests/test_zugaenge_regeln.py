"""Allgemeine Regeln der Nutzerverwaltung, aus den Modell-1-Tests (test_benutzer.NutzerAPI) übertragen (jetzt Modell 3).

Schritt C (DECISIONS 13.12.2026) entfernt Modell 1. Diese Regeln gelten unabhängig vom Zugangsmodell und bleiben
deshalb geprüft: eigene Arbeiten getrennt, Neuigkeiten nur veröffentlicht, Zugang entfernen ohne Datenverlust,
fremde Schreibversuche ändern nichts, Archiv ohne Datenverlust, Versionssicherung, Rücknahme bei Schreibfehler,
Cookie-Merkmale, fremde Fälle und Batches gesperrt, Präsenz und Besuche, Entzug ohne neue Anmeldung, Ursprungsprüfung.
Fixture aus test_zugaenge_web.Zugangsmodell: Zugänge eigner, gruppe, beob (Gast); eigner leitet fremd; hier leitet
gruppe das Projekt hof (nicht geteilt), damit beide getrennte eigene Arbeiten haben.
"""
import asyncio
import json
import unittest
from unittest.mock import patch

from web.tests import test_profile as hilfe
from web.tests import test_zugaenge_web
from klimacheck_web import benutzer, besuche, profile
from klimacheck_web import zugaenge as za

ZUSTAND = '/api/zustand?standort={}&szenario={}'


class Zugangsregeln(unittest.TestCase):
    # Hilfen der Basis übernehmen, nicht erben: deren Tests laufen in test_zugaenge_web.
    setUpClass = classmethod(test_zugaenge_web.Zugangsmodell.setUpClass.__func__)
    tearDownClass = classmethod(test_zugaenge_web.Zugangsmodell.tearDownClass.__func__)
    req = test_zugaenge_web.Zugangsmodell.req
    anmelden = test_zugaenge_web.Zugangsmodell.anmelden
    teilen = test_zugaenge_web.Zugangsmodell.teilen

    def setUp(self):
        test_zugaenge_web.Zugangsmodell.setUp(self)
        d = json.loads(self.path.read_text())
        d['projekte']['hof'] = za.projekt_neu('Hof', self.ids['gruppe'])
        self.path.write_text(json.dumps(za.pruefe(d)))
        kontakte = patch.object(self.h.server, 'kontakte', besuche.Besuche())
        kontakte.start()
        self.addCleanup(kontakte.stop)
        self.store = benutzer.Benutzer(self.path)

    def akteur(self, login):
        return {'id': self.ids[login], 'kennung': login, 'admin': False}

    def verwalten(self, aktion, **daten):
        revision = self.req('GET', '/api/admin/zugaenge', admin=True)[2]['revision']
        return self.req('POST', '/api/admin/zugaenge', {'aktion': aktion, 'revision': revision, 'daten': daten},
                        admin=True)

    def szenario(self, cookie, standort, name, **extra):
        code, _, antwort = self.req('POST', '/api/szenario', {'standort': standort, 'name': name, **extra}, cookie=cookie)
        self.assertEqual(code, 200, antwort)
        return antwort

    # ------------------------------------------------------------------ eigene Arbeiten und Fremdzugriff

    def test_meine_arbeit_zeigt_jedem_zugang_nur_eigene_arbeiten(self):
        g, e = self.anmelden('gruppe'), self.anmelden('eigner')
        self.assertIs(self.req('GET', '/api/profil', cookie=g)[2]['arbeitsuebersicht'], True)
        self.szenario(g, 'hof', 'eigene_variante')

        def szenarien(cookie):
            raeume = self.req('GET', '/api/meine-arbeit', cookie=cookie)[2]['raeume']
            return {r['id']: r['szenarien'] for r in raeume}.get('hof', [])
        self.assertEqual(szenarien(g), ['eigene_variante'])
        self.assertEqual(szenarien(e), [])

    def test_fremde_schreibversuche_aendern_nichts_bis_zur_freigabe(self):
        e, g = self.anmelden('eigner'), self.anmelden('gruppe')
        self.assertTrue(self.szenario(e, 'fremd', 'mein_modell')['szenario_bearbeitbar'])
        datei = self.h.sp._sz_datei('fremd', 'mein_modell')
        original = datei.read_bytes()
        self.assertNotIn(self.ids['eigner'].encode(), original, 'Private Erstellerkennung gehört nicht in die Geometrie')
        self.assertEqual(self.req('GET', ZUSTAND.format('fremd', 'mein_modell'), cookie=g)[0], 403)
        schreiben = [
            ('POST', '/api/szenario/beschreibung', {'standort': 'fremd', 'szenario': 'mein_modell',
                                                    'beschreibung': 'kaputt', 'fokus': ''}),
            ('POST', '/api/rueckgaengig', {'standort': 'fremd', 'szenario': 'mein_modell'}),
            ('POST', '/api/massnahme', {'standort': 'fremd', 'szenario': 'mein_modell', 'massnahme': {
                'typ': 'belag', 'material': 'rasen', 'rechteck': [1000, 2000, 1002, 2002]}}),
            ('DELETE', '/api/szenario?standort=fremd&szenario=mein_modell', None)]

        def alle_gesperrt():
            for methode, url, daten in schreiben:
                self.assertEqual(self.req(methode, url, daten, cookie=g)[0], 403, url)
            self.assertEqual(datei.read_bytes(), original)
        alle_gesperrt()
        # Nur der Admin vergibt Mitgliedschaften; ein Zugang kann die Zugangsdatei nicht schreiben.
        vorher = self.path.read_bytes()
        revision = self.req('GET', '/api/admin/zugaenge', admin=True)[2]['revision']
        self.assertEqual(self.req('POST', '/api/admin/zugaenge', {
            'aktion': 'mitglied_hinzufuegen', 'revision': revision,
            'daten': {'projekt': 'fremd', 'login': 'gruppe'}}, cookie=g)[0], 401)
        self.assertEqual(self.path.read_bytes(), vorher)
        # Mitglied ohne Variantenauswahl (Schritt 4): fremde Variante erst nach der Freigabe lesen, schreiben nie;
        # die Rechte gelten ohne neue Anmeldung.
        code, _, antwort = self.verwalten('mitglied_hinzufuegen', projekt='fremd', login='gruppe')
        self.assertEqual(code, 200, antwort)
        self.assertEqual(self.req('GET', ZUSTAND.format('fremd', 'mein_modell'), cookie=g)[0], 403)
        self.assertEqual(self.req('POST', '/api/szenario/freigabe', {'standort': 'fremd', 'szenario': 'mein_modell',
                                                                    'freigegeben': True}, cookie=g)[0], 403)
        self.assertEqual(self.req('POST', '/api/szenario/freigabe', {'standort': 'fremd', 'szenario': 'mein_modell',
                                                                    'freigegeben': True}, cookie=e)[0], 200)
        code, _, z = self.req('GET', ZUSTAND.format('fremd', 'mein_modell'), cookie=g)
        self.assertEqual(code, 200, z)
        self.assertFalse(z['szenario_bearbeitbar'])
        alle_gesperrt()
        d = json.loads(self.path.read_text())                     # Übergangsauswahl wie nach der Umstellung
        d['projekte']['fremd']['variantenauswahl'] = {self.ids['gruppe']: {'sichtbar': ['ist', 'mein_modell'],
                                                                          'bearbeitbar': ['mein_modell']}}
        self.path.write_text(json.dumps(za.pruefe(d)))
        self.assertEqual(self.req('POST', '/api/szenario/beschreibung', {
            'standort': 'fremd', 'szenario': 'mein_modell', 'beschreibung': 'Gemeinsam bearbeitet', 'fokus': ''},
            cookie=g)[0], 200)
        self.assertEqual(self.store.lesen()['szenarioeigentum']['fremd/mein_modell']['ersteller_id'], self.ids['eigner'])
        # Entzug wirkt sofort, ohne neue Anmeldung.
        self.assertEqual(self.verwalten('mitglied_entfernen', projekt='fremd', login='gruppe')[0], 200)
        self.assertEqual(self.req('POST', '/api/rueckgaengig', {'standort': 'fremd', 'szenario': 'mein_modell'},
                                  cookie=g)[0], 403)
        self.assertEqual(self.req('GET', ZUSTAND.format('fremd', 'mein_modell'), cookie=g)[0], 403)

    def test_fremde_faelle_und_batches_gesperrt(self):
        g = self.anmelden('gruppe')
        self.h.akteur_fixture = self.akteur('eigner')
        self.h.job('fremder_fall', sid='fremd')
        self.h.job('alt', sid='hof')
        for methode, url, daten in [('GET', '/api/lauf?fall=fremder_fall', None),
                                    ('POST', '/api/lauf', {'fall': 'fremder_fall'}),
                                    ('GET', '/api/ergebnis?fall=fremder_fall&groesse=utci', None),
                                    ('GET', '/api/ergebnis?fall=alt&vergleich=fremder_fall', None)]:
            self.assertEqual(self.req(methode, url, daten, cookie=g)[0], 403, url)
        with patch.object(self.h.server.bt, '_lesen', return_value={'standort': 'fremd'}):
            self.assertEqual(self.req('GET', '/api/batch?name=andere', cookie=g)[0], 403)

    def test_gleichzeitige_zugaenge_mit_getrennten_projekten(self):
        e, g = self.anmelden('eigner'), self.anmelden('gruppe')
        bereiche = lambda c: {p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=c)[2]}
        self.assertEqual(bereiche(e), {'fremd': 'leitung'})
        self.assertEqual(bereiche(g), {'hof': 'leitung'})
        self.h.akteur_fixture = self.akteur('eigner')
        self.h.job('eigener_lauf', sid='fremd')
        self.assertEqual(self.req('GET', '/api/lauf?fall=eigener_lauf', cookie=e)[0], 200)
        self.assertEqual(self.req('GET', '/api/lauf?fall=eigener_lauf', cookie=g)[0], 403)
        self.assertEqual(self.req('GET', ZUSTAND.format('fremd', 'ist'), cookie=g)[0], 403)
        self.assertEqual(self.req('GET', ZUSTAND.format('fremd', 'ist'), cookie=e)[0], 200)

    # ------------------------------------------------------------------ Verwaltung

    def test_neuigkeiten_nur_veroeffentlicht_und_nur_admin_schreibt(self):
        g = self.anmelden('gruppe')
        self.assertEqual(self.req('GET', '/api/neuigkeiten')[0], 403)
        self.assertIsNone(self.req('GET', '/api/neuigkeiten', cookie=g)[2]['neuigkeit'])
        d = self.req('GET', '/api/admin/neuigkeiten', admin=True)[2]
        body = {'entwurf': d['konfiguration']['entwurf'], 'revision': d['revision'], 'aktion': 'veroeffentlichen'}
        self.assertEqual(self.req('POST', '/api/admin/neuigkeiten', body, cookie=g)[0], 401)
        code, _, neu = self.req('POST', '/api/admin/neuigkeiten', body, admin=True)
        self.assertEqual(code, 200, neu)
        self.assertEqual(self.req('POST', '/api/admin/neuigkeiten', body, admin=True)[0], 409)
        n = self.req('GET', '/api/neuigkeiten', cookie=g)[2]
        self.assertEqual(set(n), {'neuigkeit'})
        self.assertEqual(n['neuigkeit'], neu['konfiguration']['veroeffentlicht'])

    def test_zugang_entfernen_ersetzt_erstellernamen_aber_keine_arbeit(self):
        g, e = self.anmelden('gruppe'), self.anmelden('eigner')
        self.szenario(g, 'hof', 'bleibt')
        datei = self.h.sp._sz_datei('hof', 'bleibt')
        vorher = datei.read_bytes()
        self.h.akteur_fixture = self.akteur('gruppe')
        (self.h.job('fertig') / 'FERTIG').touch()
        # Wer Projekte leitet, wird nicht entfernt: erst die Projektleitung übertragen.
        dvor = self.path.read_bytes()
        code, _, antwort = self.verwalten('zugang_entfernen', login='eigner')
        self.assertEqual(code, 400, antwort)
        self.assertEqual(antwort['message']['code'], 'msg.access.access_leads_projects')
        self.assertEqual(self.path.read_bytes(), dvor)
        self.assertEqual(self.verwalten('projekt_setzen', projekt='hof', projektleitung=None)[0], 200)
        self.assertEqual(self.verwalten('zugang_entfernen', login='gruppe')[0], 200)
        self.assertEqual(self.store.lesen()['projekte']['hof']['mitglieder'], [])
        d = self.store.lesen()
        for eintrag in (d['szenarioeigentum']['hof/bleibt'], d['laufordnung']['fertig']):
            self.assertEqual(eintrag['ersteller'], 'former_access')
            self.assertEqual(eintrag['ersteller_id'], self.ids['gruppe'])
        self.assertEqual(datei.read_bytes(), vorher)
        self.assertEqual(self.req('GET', '/api/profil', cookie=g)[0], 403)              # Sitzung sofort ungültig
        self.assertEqual(self.req('GET', ZUSTAND.format('hof', 'bleibt'), cookie=e)[0], 403)

    def test_profilwechsel_und_sperre_ohne_neue_anmeldung(self):
        g = self.anmelden('gruppe')
        vorher = self.req('GET', '/api/profil', cookie=g)[2]
        self.assertEqual(self.verwalten('zugang_aendern', login='gruppe', nutzervorlage='offen')[0], 200)
        nachher = self.req('GET', '/api/profil', cookie=g)[2]
        self.assertNotEqual(vorher['revision'], nachher['revision'])
        self.assertEqual(nachher['profil']['titel'], self.h.d['profile']['offen']['titel'])
        self.assertNotEqual(vorher['profil']['titel'], nachher['profil']['titel'])
        self.assertEqual(self.verwalten('zugang_aendern', login='gruppe', aktiv=False)[0], 200)
        self.assertEqual(self.req('GET', '/api/profil', cookie=g)[0], 403)
        self.assertEqual(self.req('POST', '/api/anmelden', {'login': 'gruppe', 'schluessel': 'gruppe_passwort',
                                                             'hinweise_gelesen': True})[0], 403)

    # ------------------------------------------------------------------ Läufe und Szenarien ohne Datenverlust

    def test_archiv_ohne_datenverlust_und_kein_loeschen_von_laeufen(self):
        g, e = self.anmelden('gruppe'), self.anmelden('eigner')
        self.h.akteur_fixture = self.akteur('gruppe')
        job = self.h.job('kostbarer_lauf', status='gebaut')
        (job / 'FERTIG').write_text('fertig')
        (job / 'kostbare_daten.bin').write_bytes(b'originale synthetische Modelldaten')
        vorher = {p.name: p.read_bytes() for p in job.iterdir() if p.is_file()}
        self.assertEqual(self.req('GET', '/api/lauf?fall=kostbarer_lauf', cookie=e)[0], 403)
        self.assertEqual(self.req('POST', '/api/fall/archiv', {'fall': 'kostbarer_lauf'}, cookie=e)[0], 403)
        for kw in ({'cookie': g}, {'admin': True}):
            self.assertEqual(self.req('DELETE', '/api/fall?fall=kostbarer_lauf', **kw)[0], 403)
        self.assertEqual(self.req('POST', '/api/fall/archiv', {'fall': 'kostbarer_lauf'}, cookie=g)[0], 200)
        self.assertTrue(self.store.lesen()['laufordnung']['kostbarer_lauf']['archiviert'])
        self.assertEqual(self.req('GET', '/api/lauf?fall=kostbarer_lauf', cookie=g)[0], 200)
        self.assertEqual(vorher, {p.name: p.read_bytes() for p in job.iterdir() if p.is_file()})

    def test_versionssicherung_pflichttags_und_wiederherstellung_als_kopie(self):
        g, e = self.anmelden('gruppe'), self.anmelden('eigner')
        self.szenario(g, 'hof', 'arbeit')
        pfad = self.h.sp._sz_datei('hof', 'arbeit')
        alt = pfad.read_bytes()
        self.assertEqual(self.req('POST', '/api/szenario/beschreibung', {
            'standort': 'hof', 'szenario': 'arbeit', 'beschreibung': 'neue Beschreibung', 'fokus': 'Frage'},
            cookie=g)[0], 200)
        code, _, v = self.req('GET', '/api/szenario/versionen?standort=hof&szenario=arbeit', cookie=g)
        self.assertEqual(code, 200, v)
        self.assertEqual(v['gesamt'], 1)
        version = v['versionen'][0]['id']
        sicherung = pfad.parent / '.verlauf' / 'arbeit' / (version + '.json')
        self.assertEqual(sicherung.read_bytes(), alt)
        rest = self.szenario(g, 'hof', 'wiederhergestellt', kopie_von='arbeit', version=version)
        self.assertNotIn('neue Beschreibung', json.dumps(rest))
        self.assertIn('neue Beschreibung', pfad.read_text())
        original = pfad.read_bytes()
        with patch('os.link', side_effect=OSError('Sicherung nicht möglich')):
            self.assertEqual(self.req('POST', '/api/szenario/beschreibung', {
                'standort': 'hof', 'szenario': 'arbeit', 'beschreibung': 'verloren', 'fokus': ''}, cookie=g)[0], 500)
        self.assertEqual(pfad.read_bytes(), original)
        for daten in ({'standort': 'hof', 'name': 'ohne_metadaten'},
                      {'standort': 'hof', 'name': 'ohne_tags', 'typ': 'test', 'tags': []}):
            code, _, _ = asyncio.run(hilfe.asgi_getaktet(self.h.server.app, 'POST', '/api/szenario', daten, g))
            self.assertIn(code, (400, 422))
            self.assertFalse(self.h.sp._sz_datei('hof', daten['name']).exists())
        self.assertEqual(self.req('GET', '/api/szenario/versionen?standort=hof&szenario=arbeit', cookie=e)[0], 403)
        sicherung.write_text('{}')
        self.assertEqual(self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'kaputte_kopie',
                                                            'kopie_von': 'arbeit', 'version': version}, cookie=g)[0], 400)
        self.assertFalse(self.h.sp._sz_datei('hof', 'kaputte_kopie').exists())

    def test_ruecknahme_bei_schreibfehler_der_zugangsdatei(self):
        g = self.anmelden('gruppe')
        vorher = self.path.read_bytes()
        with patch.object(benutzer.Benutzer, '_schreiben', side_effect=OSError('Zugangsdatei nicht schreibbar')):
            self.assertEqual(self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'abgebrochen'}, cookie=g)[0], 500)
        self.assertFalse(self.h.sp._sz_datei('hof', 'abgebrochen').exists())
        self.assertEqual(self.path.read_bytes(), vorher)
        self.szenario(g, 'hof', 'dauerhaft')
        # Neues Passwort und neue Anmeldung: die Erstellerkennung bleibt, die Arbeit bleibt bearbeitbar.
        self.assertEqual(self.verwalten('passwort_neu', login='gruppe', passwort='Neues!Pass9')[0], 200)
        self.assertEqual(self.store.lesen()['szenarioeigentum']['hof/dauerhaft']['ersteller_id'], self.ids['gruppe'])
        neu = self.anmelden('gruppe', 'Neues!Pass9')
        self.assertTrue(self.req('GET', ZUSTAND.format('hof', 'dauerhaft'), cookie=neu)[2]['szenario_bearbeitbar'])

    # ------------------------------------------------------------------ Sitzung, Präsenz, Ursprung

    def test_cookie_merkmale_und_abmelden_nur_vom_eigenen_ursprung(self):
        code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': 'gruppe', 'schluessel': 'gruppe_passwort',
                                                                  'hinweise_gelesen': True})
        self.assertEqual(code, 200, antwort)
        cookie = kopf[b'set-cookie'].decode()
        for merkmal in ('HttpOnly', 'Secure', 'Path=/', f'Max-Age={za.GUELTIG_S}'):
            self.assertIn(merkmal, cookie)
        self.assertIn('samesite=lax', cookie.lower())
        vorher = self.path.read_bytes()
        code, _, _ = asyncio.run(hilfe.asgi_getaktet(self.h.server.app, 'POST', '/api/abmelden', None,
                                            cookie.split(';')[0], {'Origin': 'https://fremd.example'}))
        self.assertEqual(code, 403)
        self.assertEqual(self.req('POST', '/api/abmelden')[0], 200)
        self.assertEqual(self.path.read_bytes(), vorher)

    def test_lernpfadpruefung_nimmt_den_login_nur_im_rumpf(self):
        """Nacharbeit 13.12.2026: kein Login in der URL; die Prüfung ist ein POST mit JSON-Rumpf."""
        profil = next(iter(self.h.server.profil_speicher().lesen()['profile']))
        self.assertEqual(self.req('GET', f'/api/admin/lernpfad/zugang?profil={profil}&login=gruppe', admin=True)[0], 405)
        code, _, antwort = self.req('POST', '/api/admin/lernpfad/zugang', {'profil': profil, 'login': 'gruppe'}, admin=True)
        self.assertEqual(code, 200, antwort)
        self.assertIn('fehler', antwort)
        self.assertEqual(self.req('POST', '/api/admin/lernpfad/zugang', {'profil': profil, 'login': 'unbekannt'},
                                  admin=True)[0], 404)
        self.assertEqual(self.req('POST', '/api/admin/lernpfad/zugang', {'profil': profil, 'login': 'gruppe'})[0], 401)

    def test_zuletzt_gesehen_und_besuche_nur_fuer_den_admin(self):
        g = self.anmelden('gruppe')
        vorher = self.path.read_bytes()
        kontakte = lambda: {k['kennung']: k for k in self.req('GET', '/api/admin/praesenz', admin=True)[2]['kontakte']}
        self.assertIsNone(kontakte()['gruppe']['zuletzt_gesehen'])
        self.assertEqual(self.req('GET', '/api/admin/praesenz', cookie=g)[0], 401)
        besuch = lambda wert: asyncio.run(hilfe.asgi_getaktet(self.h.server.app, 'GET', '/api/profil', None, g,
                                                     {'X-KC-Besuch': wert}))[2]
        a = besuch('neu')
        b = besuch(a['besuch'])                                                     # Heartbeat
        q = self.req('GET', '/api/profil?besuch=neu', cookie=g)[2]                  # Query wirkt nicht mehr
        self.assertEqual(q['besuch'], a['besuch'])
        c = besuch('neu')                                                           # neu geöffnet
        self.assertEqual(a['besuch'], b['besuch'])
        self.assertNotEqual(a['besuch'], c['besuch'])
        self.assertEqual(a['revision'], c['revision'])
        self.assertIsNotNone(kontakte()['gruppe']['zuletzt_gesehen'])
        self.assertIsNone(kontakte()['eigner']['zuletzt_gesehen'])
        self.assertEqual(kontakte()['eigner']['projekte'], ['fremd'])
        verlauf = self.req('GET', '/api/admin/praesenz', admin=True)[2]['besuche']
        self.assertEqual(len(verlauf), 2)
        self.assertEqual(verlauf[0]['id'], c['besuch'])
        self.assertEqual(self.path.read_bytes(), vorher)                            # getrennt persistiert
        self.h.server.kontakte = besuche.Besuche()
        self.assertEqual(len(self.req('GET', '/api/admin/praesenz', admin=True)[2]['besuche']), 2)
        self.assertEqual(self.verwalten('projekt_setzen', projekt='hof', projektleitung=None)[0], 200)
        self.assertEqual(self.verwalten('zugang_entfernen', login='gruppe')[0], 200)
        self.assertNotIn('gruppe', kontakte())
        self.assertTrue(self.req('GET', '/api/admin/praesenz', admin=True)[2]['besuche'])


if __name__ == '__main__':
    unittest.main()
