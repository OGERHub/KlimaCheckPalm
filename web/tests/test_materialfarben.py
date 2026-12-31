"""Basisfarben und separate Kontrastansicht (Projektleitung 31.12.2026).

Führt die tatsächlichen JavaScript-Funktionen der Materialkarte aus. Canvas
und DOM werden aufgezeichnet; kein Nachweis des vollständigen Browserablaufs.
Es werden keine Standortdaten oder Dienste benötigt.
"""
import json
from pathlib import Path
import re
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
        ansicht = re.search(r'<option value="([^"]+)" data-i18n="ui.map.material_contrast">', html)[1]
        cls.js += "const KONTRASTANSICHT=" + json.dumps(ansicht) + ";\n"
        cls.zeichnen = html[html.index("function zeichnen(){"):html.index("$('ansicht').onchange=")]
        cls.kontext = html[html.index("async function kontextZeigen(){"):html.index("$('zoomumgebung').onclick=")]
        cls.dombaum = html[html.index("$('dombaumstart').onclick="):html.index("$('domkreisabbrechen').onclick=")]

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

    def test_paketgrundfarben_fuer_wasser_und_offenen_boden(self):
        self.node("""
          const rgb=()=>mfarbe(200).match(/\\d+/g).map(Number);
          Z={paket_materialien:{200:{name:'Prüfwasser',art:'water'}}};
          let [r,g,b]=rgb();assert(b>g&&g>r,'Blau dominiert bei Wasser');
          Z.paket_materialien[200]={name:'Prüfboden',art:'vegetation',vegetation_type:1};
          [r,g,b]=rgb();assert(r>g&&g>b,'Braun für offenen Boden');
        """)

    def test_kontrast_trennt_gleiche_basisfarben_und_bleibt_beim_szenariowechsel_stabil(self):
        self.node("""
          Z={paket_materialien:{102:{name:'Prüfpflaster A',art:'pavement'},
                               109:{name:'Prüfpflaster B',art:'pavement'}}};
          assert.equal(mfarbe(102),mfarbe(109),'Reproduktion der bisherigen Farbkollision');
          assert.notEqual(mfarbe(102,true),mfarbe(109,true),'Kontrast trennt die Codes');
          const vorher=mfarbe(102,true);
          Z={szenario:'andere-variante',paket_materialien:{102:{name:'Andere Bezeichnung',art:'pavement'},
                                                       900:{name:'Zusätzliches Material',art:'pavement'}}};
          assert.equal(mfarbe(102,true),vorher,'Neue Materialien und Namen färben nichts um');
          const farben=Array.from({length:500},(_,i)=>mfarbe(i+1,true));
          assert.equal(new Set(farben).size,500,'Keine Wiederholung nach sieben Materialcodes');
          assert.equal(mfarbe(4),'#555653','Basisansicht bleibt erhalten');
        """)

    def test_umgebungsuebersicht_uebernimmt_die_gewaehlte_palette(self):
        self.node("""
          (async()=>{
            Z={standort:'probe',kartenkontext:true,spalten:1};
            $('ansicht').value=KONTRASTANSICHT;await kontextZeigen();
            assert.deepEqual(farben,['hsl(190.031,70%,65%)','hsl(40.124,70%,65%)']);
            assert.equal(kontextSichtbar,true);
            kontextSichtbar=false;$('ansicht').value='material';await kontextZeigen();
            assert.deepEqual(farben,['#555653','#CACAC8']);
          })().catch(e=>{console.error(e);process.exitCode=1});
        """, """
          const elemente={},$=id=>elemente[id]??=( {style:{},scrollTo(){}} );
          let farben,kontextAnfrage=null,kontextSichtbar=false,zug=null,poly=null;
          const quelltext=(k,t)=>t,api=async()=>({spalten:2,zeilen:1,zelle_m:1});
          const KCKartenwerte={ausblenden(){}},KCQuellkarte={uebersicht(c,d,f){farben=[f(4),f(16)]}};
        """ + self.kontext)

    def test_dom_kartierwerkzeug_behaelt_die_kontrastansicht(self):
        self.node("""
          Z={standort:'probe',szenario:'plan'};
          $('ansicht').value=KONTRASTANSICHT;elemente.dombaumstart.onclick();
          assert.equal(elemente.ansicht.value,KONTRASTANSICHT);
          assert.equal(domModus.standort,'probe');
        """, """
          const elemente={},$=id=>elemente[id]??=( {value:'',onchange(){}} );
          let domModus=null;
          const domKreisErlaubt=()=>true,flaechenWerkzeugOeffnen=()=>{},werkzeugWahl=()=>{};
          const domKreisFormular=()=>{},domKreisAnleitung=()=>{};
        """ + self.dombaum)

    def test_materialkarte_und_legende_verwenden_dieselben_farben(self):
        self.node("""
          Z={zeilen:1,spalten:3,boden_code:[[4,16,900]],gebaeude_hoehe:[[0,0,0]],baeume:[],
            paket_materialien:{900:{name:'Gras auf Lehm',massnahmen_name:'rasen',art:'vegetation'}}};
          const vorher=JSON.stringify(Z);
          for(const ansicht of ['material',KONTRASTANSICHT,'material']){
            elemente.ansicht.value=ansicht;gemalt.length=0;zeichnen();
            const soll=ansicht===KONTRASTANSICHT
              ?['hsl(190.031,70%,65%)','hsl(40.124,70%,65%)','hsl(276.988,70%,45%)']
              :['#555653','#CACAC8','#C0CFA8'];
            assert.deepEqual(gemalt,soll);
            for(const farbe of gemalt)assert(elemente.legende.innerHTML.includes('background:'+farbe));
            assert.equal(JSON.stringify(Z),vorher,'Darstellung verändert keine Eingaben');
          }
        """, """
          const gemalt=[],elemente={karte:{},ansicht:{value:'material'},legende:{}};
          const $=id=>elemente[id],ctx={fillRect(){gemalt.push(this.fillStyle)}};
          const px=()=>10,seitentext=(k,t)=>t,besc=String,planMalen=()=>{},quellkarteOffen=()=>false;
          const zug=null,domModus=null,poly=null,PLANBILD=null;
        """ + self.zeichnen)


if __name__ == "__main__":
    unittest.main()
