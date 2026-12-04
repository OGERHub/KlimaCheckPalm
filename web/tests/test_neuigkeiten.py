"""Redaktionelle Veröffentlichung mit künstlicher Datei, ohne Webserver/Modelle."""
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import neuigkeiten, profile


class NewsSpeicher(unittest.TestCase):
    def test_entwurf_veroeffentlichung_konflikt_und_ruecknahme(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = neuigkeiten.Neuigkeiten(Path(tmp) / 'news.json')
            d = s.lesen()
            self.assertIsNone(d['veroeffentlicht'])
            d = s.speichern(d['entwurf'], profile.revision(d), 'veroeffentlichen')
            veroeffentlicht = d['veroeffentlicht'].copy()
            inhalt = {**d['entwurf'], 'text': 'Neuer Entwurf'}
            alt = profile.revision(d)
            d = s.speichern(inhalt, alt, 'entwurf')
            self.assertEqual(d['veroeffentlicht'], veroeffentlicht)
            with self.assertRaises(profile.Konflikt):
                s.speichern(inhalt, alt, 'veroeffentlichen')
            vorher = s.datei.read_bytes()
            with patch.object(neuigkeiten.os, 'replace', side_effect=OSError('Platte voll')):
                with self.assertRaises(OSError):
                    s.speichern(inhalt, profile.revision(d), 'veroeffentlichen')
            self.assertEqual(s.datei.read_bytes(), vorher)
            self.assertEqual([p.name for p in s.datei.parent.iterdir()], ['news.json'])
            d = s.speichern(inhalt, profile.revision(d), 'veroeffentlichen')
            self.assertNotEqual(d['veroeffentlicht']['id'], veroeffentlicht['id'])
            self.assertEqual(s.datei.stat().st_mode & 0o777, 0o600)
            d = s.speichern(inhalt, profile.revision(d), 'zurueckziehen')
            self.assertIsNone(d['veroeffentlicht'])

    def test_keine_fremden_links_oder_unbegrenzten_eingaben(self):
        gut = {'titel': 'Hinweis', 'text': 'Text', 'link': '/hilfe#betrieb'}
        self.assertEqual(neuigkeiten.entwurf(gut), gut)
        for k, v in [('link', 'javascript:alert(1)'), ('link', '//example.org'),
                     ('titel', ' '), ('text', 'x' * 12001)]:
            with self.subTest(k=k, v=v[:40]), self.assertRaises(ValueError):
                neuigkeiten.entwurf({**gut, k: v})
