'use strict';
// Bodenstart auf der Hauptseite (Projektleiter 22.12.2026, B5): Rezeptknopf und Batch übergeben die Bodenquelle wie der
// Simulationsassistent. Messreihe: Vorauswahl nach Präferenz, Handwert mit tiefster Temperatur und Begründung;
// Idealtag: keine Wahl, boden_* null. Der Code wird aus index.html gelesen und mit Attrappen ausgeführt.
const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function stueck(anfang,ende){const a=html.indexOf(anfang),e=html.indexOf(ende,a);assert.ok(a>=0&&e>a,anfang);return html.slice(a,e+ende.length)}
const boden=stueck('// Bodenstart auf der Hauptseite','// Ende Bodenstart der Hauptseite');
const einstellungen=stueck('function fallEinstellungen(){',"\n return e}");
const richtungfest=stueck('function richtungFestWert(){','{}}');
const windmin=stueck('function windminWert(){','}');
const rezept=stueck("$('rezeptneu').onclick=","finally{$('rezeptneu').disabled=false}};");
const batch=stueck("$('batchdazu').onclick=","{count:sz.length}))};");

function umgebung({reihe,praeferenz=['try','hostrada','messung'],pufferart='wind'}){
 const el={};
 const $=id=>el[id]||(el[id]={id,value:'',checked:false,hidden:false,disabled:false});
 Object.assign($('puffer'),{value:'2'});Object.assign($('kontext'),{value:'0'});Object.assign($('von'),{value:'9'});
 Object.assign($('bis'),{value:'18'});Object.assign($('tag'),{value:'2026-06-27'});Object.assign($('modus'),{value:'les'});
 Object.assign($('antrieb'),{value:reihe?'reihe:'+reihe.id:'heisser_tag'});Object.assign($('bodenquelle'),{value:'hostrada'});
 const gesendet=[],eintraege=[],abrufe=[];
 const ctx={$,Z:{standort:'hof',szenario:'ist'},REIHEN:reihe?[reihe]:[],reiheWahl:()=>reihe||null,
  KCProfil:{einstellungen:e=>e},pufferartWert:()=>pufferart,fftWerte:()=>({}),laufKennzeichnung:()=>({zweck:null,tags:null}),meldung:()=>{},seitentext:(k,d)=>d,
  api:async p=>{abrufe.push(p);return {boden_praeferenz:praeferenz}},
  post:async(p,b)=>{gesendet.push([p,b]);return {fall:'kc_x'}},rezepteLaden:async()=>{},rezeptAnzeigen:()=>{},
  batchEintraege:eintraege,batchListe:()=>{},
  document:{querySelectorAll:()=>[{value:'ist'},{value:'plan'}]}};
 ctx.globalThis=ctx;
 vm.createContext(ctx);
 vm.runInContext([boden,windmin,richtungfest,einstellungen,rezept,batch].join('\n')+';this.bodenZeigen=bodenZeigen;this.fallEinstellungen=fallEinstellungen;',ctx);
 return {ctx,el:$,gesendet,eintraege,abrufe};
}
const warten=()=>new Promise(r=>setImmediate(r));

test('Messreihe: Vorauswahl nach Präferenz, Rezeptknopf übergibt die Bodenquelle',async()=>{
 const u=umgebung({reihe:{id:'projekte/hof/klima/a/a_protokoll.json'}});
 u.ctx.bodenZeigen();await warten();
 assert.deepEqual(u.abrufe,['/api/fall/formular']);
 assert.equal(u.el('bodenquelle').value,'try');            // erste Präferenz
 assert.equal(u.el('bodenwahl').hidden,false);
 assert.equal(u.el('bodenhand').hidden,true);
 assert.equal(u.el('bodenideal').hidden,true);
 await u.el('rezeptneu').onclick();
 const [pfad,body]=u.gesendet.pop();
 assert.equal(pfad,'/api/fall/vorbereiten');
 assert.deepEqual([body.antrieb_reihe,body.boden_quelle,body.boden_tief_c,body.boden_begruendung],
  ['projekte/hof/klima/a/a_protokoll.json','try',null,null]);
});

test('Handwert mit Begründung, eigene Wahl bleibt; Batch übergibt sie je Eintrag',async()=>{
 const u=umgebung({reihe:{id:'r'}});
 u.ctx.bodenZeigen();await warten();
 u.el('bodenquelle').value='handwert';u.el('bodenquelle').onchange();
 assert.equal(u.el('bodenhand').hidden,false);
 u.el('bodentief').value='9.5';u.el('bodengrund').value='  Erdsonde am Ort ';
 u.ctx.bodenZeigen();
 assert.equal(u.el('bodenquelle').value,'handwert');        // keine erneute Vorauswahl nach eigener Wahl
 u.el('batchdazu').onclick();
 assert.equal(u.eintraege.length,2);
 for(const e of u.eintraege)
  assert.deepEqual([e.einstellungen.boden_quelle,e.einstellungen.boden_tief_c,e.einstellungen.boden_begruendung],
   ['handwert',9.5,'Erdsonde am Ort']);
 assert.ok(!('standort' in u.eintraege[0].einstellungen));
 await u.el('rezeptneu').onclick();
 assert.equal(u.gesendet.pop()[1].boden_quelle,'handwert');
});

test('Idealtag: keine Wahl, boden_* null in Rezept und Batch',async()=>{
 const u=umgebung({reihe:null});
 u.ctx.bodenZeigen();await warten();
 assert.deepEqual(u.abrufe,[]);
 assert.equal(u.el('bodenwahl').hidden,true);
 assert.equal(u.el('bodenquelle').disabled,true);
 assert.equal(u.el('bodenideal').hidden,false);
 await u.el('rezeptneu').onclick();
 const body=u.gesendet.pop()[1];
 assert.deepEqual([body.boden_quelle,body.boden_tief_c,body.boden_begruendung],[null,null,null]);
 u.el('batchdazu').onclick();
 assert.equal(u.eintraege[0].einstellungen.boden_quelle,null);
});

test('Mindestwind (DECISIONS W1): leer = Vorgabe der Rechenart (null), sonst die Zahl; Idealtag ohne',async()=>{
 const u=umgebung({reihe:{id:'r'}});
 u.ctx.bodenZeigen();await warten();
 await u.el('rezeptneu').onclick();
 assert.equal(u.gesendet.pop()[1].wind_min,null);
 u.el('modus').value='oberflaeche';u.el('windmin').value='0.5';
 await u.el('rezeptneu').onclick();
 assert.equal(u.gesendet.pop()[1].wind_min,0.5);
 u.el('modus').value='les';                                              // Ergänzung F2: LES liefert null
 await u.el('rezeptneu').onclick();
 assert.equal(u.gesendet.pop()[1].wind_min,null);
 const i=umgebung({reihe:null});i.el('windmin').value='1';
 await i.el('rezeptneu').onclick();
 assert.equal(i.gesendet.pop()[1].wind_min,null);
 const text=stueck('function windminText(){',"}\n$('windmin')");
 const ctx={$:u.el,MINDESTWIND:{les:0,oberflaeche:0.5,rans:2},reiheWahl:()=>({id:'r'}),seitentext:(k,d,w)=>d.replace('{speed}',w.speed)};
 vm.createContext(ctx);vm.runInContext([stueck('function windminWert(){',"}\n"),text,'this.windminText=windminText;'].join('\n'),ctx);
 u.el('windminzeile').style={display:'none'};
 u.el('windmin').value='';u.el('modus').value='oberflaeche';ctx.windminText();
 assert.equal(u.el('windmintext').textContent,'Vorgabe der Rechenart: 0.5 m/s');
 assert.equal(u.el('windmin').placeholder,0.5);
 assert.equal(u.el('windminzeile').style.display,'flex');
 u.el('windmin').value='3';u.el('modus').value='rans';ctx.windminText();
 assert.equal(u.el('windmintext').textContent,'eigener Wert; Vorgabe der Rechenart 2 m/s');
 u.el('modus').value='les';ctx.windminText();                            // Ergänzung F2: Zeile bei LES verborgen
 assert.equal(u.el('windminzeile').style.display,'none');
 assert.match(html,/\$\('modus'\)\.addEventListener\('change',windminText\)/);  // sofort beim Wechsel der Rechenart
});

test('Bedienelemente in index.html vorhanden',()=>{
 for(const id of ['bodenzeile','bodenwahl','bodenquelle','bodenhand','bodentief','bodengrund','bodenideal'])
  assert.ok(html.includes(`id="${id}"`),id);
 assert.match(html,/const r=reiheWahl\(\);reiheZuordnenZeigen\(\);bodenZeigen\(\);/);
});

test('Funktionen des Bodenblocks und bodenstartWerte auf der Seite nur einmal definiert',()=>{
 // Eine zweite globale Funktion gleichen Namens überschreibt die frühere still (Fall: bodenWerte der Belagshilfe)
 const namen=[...(boden).matchAll(/function\s+([A-Za-z_$][\w$]*)\s*\(/g)].map(m=>m[1]);
 for(const n of [...new Set([...namen,'bodenstartWerte'])])
  assert.equal(html.split(new RegExp(`function\\s+${n.replace(/\$/g,'\\$')}\\s*\\(`)).length-1,1,n);
});

// Feste Richtung des Falls (Grundsatz W2, creu 24.12.2026): nur aus der sichtbaren Zeile, sonst kein Feld
test('Feste Richtung nur aus der sichtbaren Zeile in den Einstellungen',()=>{
 const u=umgebung({reihe:{id:'projekte/hof/klima/a/a_protokoll.json'}});
 Object.assign(u.el('richtungfestzeile'),{hidden:true});Object.assign(u.el('richtungfest'),{value:'200'});
 assert.equal('richtung_fest' in u.ctx.fallEinstellungen(),false);
 u.el('richtungfestzeile').hidden=false;
 assert.equal(u.ctx.fallEinstellungen().richtung_fest,200);
 u.el('richtungfest').value='';assert.equal('richtung_fest' in u.ctx.fallEinstellungen(),false);
});

test('Pufferart gleichmäßig: Einstellungen mit winddamp ein (creu 25.12.2026)',()=>{
 const u=umgebung({reihe:null,pufferart:'gleichmaessig'});
 u.el('winddamp').checked=false;
 const e=u.ctx.fallEinstellungen();
 assert.deepEqual([e.pufferart,e.winddamp],['gleichmaessig',true]);
 const w=umgebung({reihe:null}).ctx.fallEinstellungen();
 assert.deepEqual([w.pufferart,w.winddamp],['wind',false]);
});
