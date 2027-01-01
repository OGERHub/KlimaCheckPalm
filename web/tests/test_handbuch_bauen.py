"""Handbuchbau: veröffentlichte Ausgaben bleiben außerhalb des Quellsnapshots."""
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import handbuch_bauen as buch


class PublizierteVerweise(unittest.TestCase):
    def aufloesen(self, pfad, tracked):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            katalog = root / 'web/klimacheck_web/i18n/de.json'
            katalog.parent.mkdir(parents=True)
            katalog.write_text('{}')
            generation = root / 'generation'
            generation.mkdir()
            ast = buch.pandoc('[Download](' + pfad + ')')
            for n in buch.wandern(ast['blocks']):
                if n.get('t') == 'Link':
                    n['_quelle'] = 'README.md'
            b = {'band2.de': {'lang':'de', 'blocks':ast['blocks'], 'map':{}, 'bibkeys':[]}}
            m = {}
            buch.verweise(root, generation, {'quellen':[]}, b, m,
                          'https://example.invalid/repo/blob/commit/', tracked)
            links = [n for n in buch.wandern(b['band2.de']['ast']) if n.get('t') == 'Link']
            return links, m

    def test_versionierte_buchausgabe_ohne_pdf_kopie(self):
        pfad = 'docs/handbuch/staende/alte-generation/band1.de.pdf'
        links, m = self.aufloesen(pfad, {pfad})
        self.assertEqual(links[0]['c'][-1][0], 'https://example.invalid/repo/blob/commit/' + pfad)
        self.assertEqual(m['belege'], [])
        self.assertEqual(m['verweise'][0]['klasse'], 'L7')

    def test_unbekannte_buchausgabe_wird_nicht_als_beleg_ausgegeben(self):
        with self.assertRaisesRegex(ValueError, 'Lokaler Verweis fehlt'):
            self.aufloesen('docs/handbuch/staende/erfunden/band1.de.pdf', set())

    def test_andere_fehlende_datei_bleibt_fehler_auch_wenn_versioniert(self):
        with self.assertRaisesRegex(ValueError, 'Lokaler Verweis fehlt'):
            self.aufloesen('docs/fehlend.md', {'docs/fehlend.md'})


if __name__ == '__main__':
    unittest.main()
