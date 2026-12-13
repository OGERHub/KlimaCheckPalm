"""Adminbereich Nutzerzugänge im Browser: Profilabruf ohne zusätzlichen Timer, „Zuletzt gesehen“ und Besuchsverlauf.

Die Tokenzugänge (Modell 1) samt ihrer Tests entfielen mit Schritt C (DECISIONS 13.12.2026); deren allgemeine Regeln
prüft test_zugaenge_regeln in Modell 2. Nur künstliche Daten.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class NutzerTabelle(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node fehlt')
    def test_bestehende_profilabfrage_ohne_zusaetzlichen_timer(self):
        web = Path(__file__).resolve().parents[1]
        js = r'''
        const assert=require('node:assert/strict'),P=require('./web/klimacheck_web/static/profile.js');
        let timer=[],nachladen=0,antwort={ok:true,status:200,json:async()=>({revision:'gleich',admin:false})};
        global.document={body:{}};global.MutationObserver=class{observe(){}};
        global.setInterval=(fn,ms)=>timer.push({fn,ms});
        global.location={href:'',reload:()=>nachladen++};
        const ohne=[];global.fetch=async(url,opt)=>{ohne.push([url,opt.headers]);return antwort};
        P._setzen({revision:'gleich',admin:false});P.beobachten();P.beobachten();
        (async()=>{assert.equal(timer.length,1);assert.equal(timer[0].ms,20000);
         await timer[0].fn();assert.equal(nachladen,0);assert.deepEqual(ohne,[['/api/profil',undefined]]);
         antwort={ok:true,status:200,json:async()=>({revision:'andere_zuordnung',admin:false})};
         await timer[0].fn();assert.equal(nachladen,1);
         antwort={ok:false,status:403};await timer[0].fn();assert.equal(location.href,'/anmelden');
         assert.equal(nachladen,1);
         P._setzen({revision:'gleich',admin:false,besuch:'bekannter_besuch'});
         const abrufe=[];global.fetch=async(url,opt)=>{abrufe.push([url,opt.headers&&opt.headers['X-KC-Besuch']]);return{ok:true,status:200,json:async()=>({revision:'gleich',admin:false})}};
         await timer[0].fn();assert.deepEqual(abrufe,[['/api/profil','bekannter_besuch']]);assert.equal(timer.length,1);assert.equal(nachladen,1)
        })().catch(e=>{console.error(e);process.exitCode=1});
        '''
        r = subprocess.run(['node', '-e', js], cwd=web.parent, capture_output=True, text=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)

    @unittest.skipUnless(shutil.which('google-chrome') or shutil.which('chromium'), 'Chrome/Chromium fehlt')
    def test_praesenz_und_besuchsverlauf_mit_filtern(self):
        web = Path(__file__).resolve().parents[1]
        code = (web/'klimacheck_web/static/benutzer.js').read_text()
        admin = (web/'klimacheck_web/static/admin.html').read_text()
        anfang = admin.index(' <section id="nutzerverwaltung"')
        ende = admin.index(' </div>\n <div id="admin-panel-json"', anfang)
        stub = r'''let praesenzen=0,zugaenge=0;
        globalThis.KCZugaenge={laden:async()=>{zugaenge++;return true}};
        globalThis.fetch=async(url,opt={})=>{let ok=true,status=200,d;
         if(url==='/api/admin/session')d={admin:true};
         else if(url==='/api/admin/praesenz'){praesenzen++;d={kontakte:[{kennung:'Gruppe 1',projekte:['gruppe','zweites'],zuletzt_gesehen:'2026-11-17T06:00:00+00:00'}],besuche:[{kennung:'Gruppe 1',projekte:['gruppe'],beginn:'2026-11-17T05:00:00+00:00',zuletzt_gesehen:'2026-11-17T06:00:00+00:00'},{kennung:'Gruppe 1',projekte:['gruppe'],beginn:'2026-11-16T05:00:00+00:00',zuletzt_gesehen:'2026-11-16T06:00:00+00:00'}]}}
         else{ok=false;status=404;d={detail:'unerwartet: '+url}}
         return{ok,status,json:async()=>d}};
        const warten=async f=>{for(let i=0;i<200;i++){if(f())return;await new Promise(r=>setTimeout(r,10))}throw Error('Zeitüberschreitung')};
        const klick=async id=>{document.getElementById(id).click();await warten(()=>!document.getElementById(id).disabled)};
        const pruefen=(b,t)=>{if(!b)throw Error(t)};
        async function pruefung(){await warten(()=>!document.getElementById('nutzerverwaltung').hidden&&praesenzen===1);
         pruefen(zugaenge===1,'Zugangsverwaltung nicht geladen');
         pruefen(!document.getElementById('nutzer_liste')&&!document.getElementById('nutzer_neu'),'Alte Nutzertabelle noch vorhanden');
         const kontakte=praesenzen;await klick('nutzer_praesenzladen');pruefen(praesenzen===kontakte+1,'Übersicht nicht manuell aktualisiert');
         pruefen(document.getElementById('nutzer_praesenz').textContent.includes('Gruppe 1'),'Kontaktübersicht fehlt');
         pruefen(document.getElementById('nutzer_history').children.length===2,'Mehrere gespeicherte Besuche fehlen');
         const von=document.getElementById('verlauf_von'),bis=document.getElementById('verlauf_bis'),nutzer=document.getElementById('verlauf_nutzer');
         nutzer.value='Gruppe 1';von.value='2026-11-17T00:00';von.onchange();pruefen(document.getElementById('nutzer_history').children.length===1,'Zeitfilter zeigt falsche Besuche');
         bis.value='2026-11-16T00:00';bis.onchange();pruefen(document.getElementById('verlauf_filterstatus').textContent.includes('Von muss'),'Ungültige Zeitspanne nicht erklärt');
         document.getElementById('verlauf_zuruecksetzen').click();pruefen(document.getElementById('nutzer_history').children.length===2&&nutzer.value==='','Filter nicht zurückgesetzt');
         bis.value='2026-11-16T23:59';bis.onchange();pruefen(document.getElementById('nutzer_history').children.length===1,'Bis-Filter zeigt falsche Besuche');
         document.getElementById('verlauf_zuruecksetzen').click();pruefen(praesenzen===kontakte+1,'Filter hat Server neu abgefragt');
        }'''
        html = '<!doctype html><html><body>'+admin[anfang:ende]+'<pre id="test"></pre><script>'+stub+'</script><script>'+code+'</script>'
        html += '<script>pruefung().then(()=>document.getElementById("test").textContent="BESTANDEN").catch(e=>document.getElementById("test").textContent="FEHLER: "+e.message)</script></body></html>'
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'test.html'; p.write_text(html)
            chrom = shutil.which('google-chrome') or shutil.which('chromium')
            r = subprocess.run([chrom, '--headless', "--lang=de-DE", "--accept-lang=de-DE", '--no-sandbox', '--disable-gpu', '--no-proxy-server',
                '--disable-background-networking', '--user-data-dir='+str(Path(tmp)/'browser'), '--virtual-time-budget=6000',
                '--dump-dom', p.as_uri()], capture_output=True, text=True, timeout=25)
            self.assertEqual(r.returncode, 0, r.stderr[-1000:])
            self.assertIn('<pre id="test">BESTANDEN</pre>', r.stdout, r.stdout[-4000:])


if __name__ == '__main__':
    unittest.main()
