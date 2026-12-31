"""Materialfarben gegen die Farbvorlage der Projektleitung vom 31.12.2026.

Führt die tatsächlichen JavaScript-Funktionen der Materialkarte aus. Canvas
und DOM werden aufgezeichnet; kein Nachweis des vollständigen Browserablaufs.
Es werden keine Standortdaten oder Dienste benötigt.
"""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

REPO = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js fehlt")
class Materialfarben(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = (REPO / "web/klimacheck_web/static/index.html").read_text()
        cls.js = "const assert=require('node:assert/strict');let Z=null;const K=" + json.dumps({
            "materialien": [{"code": int(c), "name": m["name"]} for c, m in json.loads(
                (REPO / "core/klimacheck_core/materialkatalog_v0_1.json").read_text())["materialien"].items()]
        }) + ";\n"
        cls.js += html[html.index("const FARBE="):html.index("const HERK=")]
        cls.js += html[html.index("const mname="):html.index("// Gedrehtes Gitter")]
        cls.zeichnen = html[html.index("function zeichnen(){"):html.index("$('ansicht').onchange=")]

    def node(self, pruefung, zusatz=""):
        r = subprocess.run([NODE], input=self.js + zusatz + pruefung,
                           text=True, capture_output=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_katalogfarben_aus_der_vorlage(self):
        self.node("""
          for(const [code,farbe] of [[4,'#555653'],[5,'#8C8F94'],[16,'#CACAC8'],
            [17,'#BDA6A2'],[9,'#859C79'],[3,'#C0CFA8'],[8,'#D3C9B4']])
            assert.equal(mfarbe(code),farbe,String(code));
        """)

    def test_paket_mit_bestehender_katalogzuordnung(self):
        self.node("""
          Z={paket_materialien:{}};
          Z.paket_materialien[999]={name:'Andere Bezeichnung',massnahmen_name:'granit_fahrbahn'};
          assert.equal(mfarbe(999),'#CACAC8','Katalogzuordnung im Paket');
        """)

    def test_keine_globale_bedeutung_der_liebig_codes(self):
        self.node("""
          Z={paket_materialien:{104:{name:'Künstliches Wasser',art:'water'}}};
          assert.equal(mfarbe(104),'rgb(102,172,228)');
          Z.paket_materialien[104].name='Asphaltstraße wäre hier falsch';
          assert.equal(mfarbe(104),'rgb(102,172,228)','Kein Teilwortvergleich');
          assert.equal(mfarbe(999),'#f0f','Unbekannter Code bleibt erkennbar');
        """)

    def test_weitere_katalogfarben_und_paketgrundfarben(self):
        self.node("""
          for(const [code,farbe] of [[7,'#e8d79a'],[11,'#5aa0d8'],[13,'#b5473a'],
            [14,'#3fae5a'],[15,'#c8743c'],[1,'#bdb4a6'],[6,'#c49a6c']])
            assert.equal(mfarbe(code),farbe);
          Z={paket_materialien:{200:{name:'Eigener Belag',art:'pavement'}}};
          assert.equal(mfarbe(200),'rgb(128,131,136)','Neue graue Basis, gleiche Helligkeitsstreuung');
          Z.paket_materialien[200]={name:'Eigene Vegetation',art:'vegetation',vegetation_type:3};
          assert.equal(mfarbe(200),'rgb(180,195,156)','Neue grüne Basis');
        """)

    def test_materialkarte_und_legende_verwenden_dieselben_farben(self):
        self.node("""
          Z={zeilen:1,spalten:3,boden_code:[[4,16,900]],gebaeude_hoehe:[[0,0,0]],baeume:[],
            paket_materialien:{900:{name:'Gras auf Lehm',massnahmen_name:'rasen',art:'vegetation'}}};
          const vorher=JSON.stringify(Z);zeichnen();
          assert.deepEqual(gemalt,['#555653','#CACAC8','#C0CFA8']);
          for(const farbe of gemalt)assert(elemente.legende.innerHTML.includes('background:'+farbe));
          assert.equal(JSON.stringify(Z),vorher,'Darstellung verändert keine Eingaben');
          gemalt.length=0;zeichnen();assert.deepEqual(gemalt,['#555653','#CACAC8','#C0CFA8']);
        """, """
          const gemalt=[],elemente={karte:{},ansicht:{value:'material'},legende:{}};
          const $=id=>elemente[id],ctx={fillRect(){gemalt.push(this.fillStyle)}};
          const px=()=>10,seitentext=(k,t)=>t,besc=String,planMalen=()=>{},quellkarteOffen=()=>false;
          const zug=null,domModus=null,poly=null,PLANBILD=null;
        """ + self.zeichnen)


if __name__ == "__main__":
    unittest.main()
