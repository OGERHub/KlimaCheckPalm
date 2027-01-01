"""Echte Satzprobe: lange Kennungen und Zellen, Querformat, Titelblatt mit Original-Logo."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from handbuch_modell import pandoc, wandern
from handbuch_renderer import druckmodell, pdf, pruefe_pdf

ROOT = Path(__file__).resolve().parents[2]
LANGER_TEXT = ('Dieser Tabelleninhalt muss vollständig über Seitengrenzen lesbar bleiben. ' * 350) + ' ENDEDERZELLE'
QUELLE = '''# Tabellenprüfung {#tabellenprüfung}

| Kennung | Inhalt |
| --- | --- |
| Eins | ''' + LANGER_TEXT + ''' |
| Zwei | NAECHSTEZEILE |

# Kompakter Vergleich {#vergleich}

| A | B | C | D | E | F |
| --- | --- | --- | --- | --- | --- |
| WertA | WertB | WertC | WertD | WertE | WertF |

# Kennungen {#kennungen}

`KC_DATEN/projekte/''' + ('sehr_lange_kennung_' * 25) + '''/ENDEDERKENNUNG`

https://example.invalid/''' + ('langerpfad' * 40) + '''/ENDEDERURL

`Sonderzeichen_#%{x}$&\\^~`.
'''


QUELLE += '\nKC_DATEN/projekte/<projekt>/eingaben\n\n```bash\necho '+('sehrlangebefehlskennung_'*40)+'ENDECODEBLOCK\n```\n'


QUELLE += '''
| A | B | C | D |
| --- | --- | --- | --- |
| Prüfwert | Oberflächenvegetation, | d0c15822d0c60a665445286b3036ac04eef7a3d6. | adminhilfe.md#projekt-kopie |
'''


class Druckmodell(unittest.TestCase):
    def test_tabelleninhalte_und_linkziele_bleiben_erhalten(self):
        a = pandoc(QUELLE)
        vorher = deepcopy(a)
        d, info = druckmodell(a)
        self.assertEqual(a, vorher)
        self.assertEqual(info['tabellen'], 3)
        self.assertEqual(info['tabellen_als_eintraege'], 1)
        self.assertEqual(info['tabellen_querformat'], 1)
        worte = [n['c'] for n in wandern(d) if n.get('t') == 'Str']
        for wort in ('ENDEDERZELLE', 'NAECHSTEZEILE', 'WertA', 'WertF'):
            self.assertIn(wort, worte)
        self.assertTrue(any(n.get('t') == 'RawInline' and '\\allowbreak' in n['c'][1] for n in wandern(d)))

    def test_wiederholte_spaltennamen_vervielfachen_keine_sprungziele(self):
        from handbuch_modell import anker_pruefen
        a = pandoc(QUELLE)
        tabelle = next(n for n in wandern(a) if n.get('t') == 'Table')
        cell = tabelle['c'][3][1][0][1][0]
        inline = cell[4][0]['c']
        cell[4][0]['c'] = [{'t':'Span','c':[['spaltenziel',[],[]],inline]}]
        d, _ = druckmodell(a)
        self.assertIn('spaltenziel', anker_pruefen(d))

    def test_leere_breite_tabelle_behaelt_ihre_spaltenueberschriften(self):
        header = '| ' + ' | '.join('Spalte'+str(i) for i in range(9)) + ' |'
        a = pandoc(header+'\n| '+' | '.join(['---']*9)+' |\n')
        d, _ = druckmodell(a)
        texte = [n['c'] for n in wandern(d) if n.get('t') == 'Str']
        for i in range(9):
            self.assertIn('Spalte'+str(i), texte)

    @unittest.skipUnless(shutil.which('xelatex') and importlib.util.find_spec('fitz'),
                         'Satzprobe benötigt XeLaTeX und PyMuPDF')
    def test_echter_pdf_satz_ohne_abschnitt_und_mit_titelblatt(self):
        import fitz
        with tempfile.TemporaryDirectory(prefix='kc-satzprobe-') as tmp:
            ordner = Path(tmp)
            arbeit = ordner/'satz'; arbeit.mkdir()
            a = pandoc(QUELLE)
            a['meta'] = {k:{'t':'MetaString','c':v} for k,v in {
                'title':'KlimaCheck · Testhandbuch', 'lang':'de', 'date':'2027-01-01',
                'subtitle':'Künstliche Satzprobe'}.items()}
            ziel = ordner/'probe.pdf'
            ergebnis = pdf(a, ziel, arbeit, logo=ROOT/'docs/logo/kc_logo.png')
            self.assertEqual(ergebnis['fehlende_zeichen'], [])
            self.assertEqual(ergebnis['overfull'], [])
            pruefe_pdf(ziel, ['tabellenprüfung','vergleich','kennungen'])
            with fitz.open(ziel) as d:
                text = '\n'.join(p.get_text() for p in d)
                for marker in ('ENDEDERZELLE','NAECHSTEZEILE','ENDEDERKENNUNG','ENDEDERURL','ENDECODEBLOCK','<projekt>'):
                    self.assertIn(marker, text.replace('\n',''))
                self.assertIn('Testhandbuch', d[0].get_text())
                self.assertTrue(d[0].get_images(), 'Titelblatt muss das Original-Logo enthalten')
                self.assertNotIn('ENDEDERZELLE', d[0].get_text())


if __name__ == '__main__':
    unittest.main()
