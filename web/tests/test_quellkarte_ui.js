'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
require('../klimacheck_web/static/quellkarte.js');

const ring=(x0,y0,x1,y1)=>[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]];

test('wählt den nächsten importierten Stammpunkt ohne Rundung',()=>{
 const ebene={typ:'punkt',objekte:[{koordinaten:[100.23,200.58]},{koordinaten:[103.91,202.71]}]};
 assert.equal(KCQuellkarte.treffer(ebene,[103.95,202.6],3),1);
 assert.equal(KCQuellkarte.treffer(ebene,[98,190],3),-1);
 assert.deepEqual(ebene.objekte[1].koordinaten,[103.91,202.71]);
});

test('erkennt beide Teile eines Multipolygons und lässt das Loch aus',()=>{
 const ebene={typ:'flaeche',objekte:[{koordinaten:[[ring(0,0,10,10),ring(3,3,7,7)],[ring(12,0,16,6)]]}]};
 assert.equal(KCQuellkarte.treffer(ebene,[2,2],0),0);
 assert.equal(KCQuellkarte.treffer(ebene,[5,5],0),-1);
 assert.equal(KCQuellkarte.treffer(ebene,[14,4],0),0);
});

test('markiert den Kern im Kontext auch bei anderer Rasterauflösung',()=>{
 const rechtecke=[];
 const canvas={getContext:()=>({fillRect(){},strokeRect(...r){rechtecke.push(r)}})};
 KCQuellkarte.uebersicht(canvas,{zellen:Array.from({length:3},()=>Array(6).fill(1)),
  zeilen:150,spalten:300,kern:[50,100,100,200]},()=> '#fff');
 assert.deepEqual(rechtecke,[[4,2,4,2],[4,2,4,2]]);
});

test('gruppiert den Modellbau vor den Varianten und deaktiviert die Quellkarte beim Einklappen',()=>{
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 const modell=html.indexOf('<details id="modellbaureiter" name="flaechenwerkzeuge">');
 const szenario=html.indexOf('<div id="s_szenario"');
 const massnahmen=html.indexOf('<div id="s_massnahmen"');
 assert.ok(modell>=0&&modell<szenario&&szenario<massnahmen);
 for(const marke of ['id="opendataneu"','href="/hilfe#modellbau"','id="opendata_ergebnis"',
  'id="quellkarte"','id="kartierungbestaetigen"']){
  assert.ok(html.indexOf(marke)>modell&&html.indexOf(marke)<szenario,marke);
 }
 const feld={modellbaureiter:{open:true},quellkarte:{open:true},quellebene:{value:'baeume'}};
 const quelle={typ:'punkt',objekte:[]};
 const context=vm.createContext({$:id=>feld[id],quellenauswahl:{baeume:quelle}});
 const start=html.indexOf('function quellkarteOffen(){');
 vm.runInContext(html.slice(start,html.indexOf('function ausgewaehlt()',start)),context);
 assert.equal(context.quelleAktiv(),quelle);
 feld.modellbaureiter.open=false;
 assert.equal(context.quelleAktiv(),null);
});

test('markiert die gewählte Station unabhängig vom Modellstand und prüft das Planungsrecht',async()=>{
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 assert.match(html,/<button[^>]+data-modellschritt="import" aria-current="step"/);
 const start=html.indexOf('function modellflussMarkieren(');
 const marke=html.match(/^\$\('modellflussplanen'\).onclick=.*$/m)[0];
 const z={standort:'hof',szenario:'ist',opendata_import:{},massnahmen:[]};
 const aufrufe=[];
 const knoepfe=['import','kartieren','pruefen','planen'].map(s=>({dataset:{modellschritt:s},
  setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}}));
 const feld={modellflussplanen:{disabled:false},falleinstellen:{hidden:false},modellfluss:{querySelectorAll:()=>knoepfe}};
 const context=vm.createContext({Z:z,$:id=>feld[id],palmExperteAktiv:()=>false,
  fallFormularOeffnen:(...args)=>{aufrufe.push(args)}});
 vm.runInContext(html.slice(start,html.indexOf("$('modellbaureiter').addEventListener",start)),context);
 vm.runInContext(marke,context);
 context.modellflussMarkieren('pruefen');
 assert.deepEqual(knoepfe.filter(b=>b['aria-current']==='step').map(b=>b.dataset.modellschritt),['pruefen']);
 context.modellflussMarkieren('import');
 assert.deepEqual(knoepfe.filter(b=>b['aria-current']==='step').map(b=>b.dataset.modellschritt),['import']);
 await feld.modellflussplanen.onclick();
 feld.falleinstellen.hidden=true;
 await feld.modellflussplanen.onclick();
 assert.deepEqual(aufrufe,[[null,false,false,'modell']]);
});

test('zeigt die Zuweisung und das Aufheben passend zum bearbeitbaren Objekt und zur Zuweisungsart',()=>{
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 const start=html.indexOf('function quellzuweisungsart(){');
 assert.ok(start>=0);
 const code=html.slice(start,html.indexOf("$('quellkarte').addEventListener",start));
 const felder=Object.fromEntries(['zoomumgebung','quellkarte','vektorupload','quellebene','quellobjekt','quellzuweisen',
  'quellmodus','quellformular','quellaufheben']
  .map(id=>[id,{dataset:{}}]));
 felder.quellmodus.value='rechteck';
 const Z={standort:'hof',szenario:'ist',szenario_bearbeitbar:false,importquellen:true};
 let typ='flaeche';
 let massnahmen=[];
 const context=vm.createContext({Z,$:id=>felder[id],quellstandort:'hof',quellszenario:'ist',quellwartet:false,
  quelleZuruecksetzen(){},quelleAktiv:()=>({typ,objekte:[{kennung:'a'}]}),quelltext:(_key,de)=>de,ausgewaehlt:()=>0,
  quellmassnahmen:()=>massnahmen,
  quelleBearbeitbar:()=>Z.szenario_bearbeitbar});
 const aktualisieren=()=>vm.runInContext('quellkarteAktualisieren()',context);
 vm.runInContext(code,context);
 aktualisieren();
 assert.equal(felder.quellzuweisen.textContent,'Belag zuweisen');
 assert.equal(felder.quellzuweisen.disabled,true);
 assert.equal(felder.quellformular.hidden,true);
 Z.szenario='garten';Z.szenario_bearbeitbar=true;
 aktualisieren();
 assert.equal(felder.quellzuweisen.disabled,false);
 assert.equal(felder.quellformular.hidden,false);
 assert.equal(felder.quellaufheben.hidden,true);
 massnahmen=[{typ:'belag',material:'sand'}];
 aktualisieren();
 assert.equal(felder.quellaufheben.hidden,false);
 felder.quellmodus.value='bodenprofil';
 aktualisieren();
 assert.equal(felder.quellzuweisen.textContent,'Bodenprofil zuweisen');
 assert.equal(felder.quellaufheben.hidden,true);
 massnahmen=[{typ:'belag',boden_typ:0}];
 aktualisieren();
 assert.equal(felder.quellaufheben.hidden,false);
 typ='punkt';
 felder.quellmodus.value='p3d';
 aktualisieren();
 assert.equal(felder.quellzuweisen.dataset.i18n,'ui.opendata.apply_palm_tree');
});

test('übernimmt einen DOM-Baum erst nach Vorschau und Bestätigung',async()=>{
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 const start=html.indexOf('function domKreisErlaubt(){');
 const felder=Object.fromEntries(['dombaumstart','domkreisfeld','domkreishinweis','domkreisuebernehmen',
  'domkreisabbrechen','ansicht','quellkarte','dommanuellhoehe','dommanuellkrone','werkzeughinweis'].map(id=>[id,{}]));
 felder.ansicht.value='material';
 const Z={standort:'hof',szenario:'garten',szenario_bearbeitbar:true,dom_baumhoehen:true};
 const gespeichert=[];
 const context=vm.createContext({Z,$:id=>felder[id],domModus:null,zug:null,URLSearchParams,rund:x=>x,
  seitentext:(_key,de)=>de,KCProfil:{aktuell:()=>({admin:true,profil:{unterricht:{}}}),werkzeug:()=>true},
  flaechenWerkzeugOeffnen(){},werkzeugWahl(){},zeichnen(){},
  api:async url=>{
   assert.match(url,/x=5&y=7&radius_m=5$/);
   return {hoehe:13,kronendurchmesser:10};
  },
  palmBaumMassnahme:(x,y)=>({typ:'palm_baum',x,y,gattung:'Tilia'}),
  setze:async (m,optionen)=>{gespeichert.push([m,optionen]);return true}
 });
 vm.runInContext(html.slice(start,html.indexOf('function eingabeProbe(q){',start)),context);
 felder.dombaumstart.onclick();
 assert.equal(felder.domkreisfeld.hidden,false);
 await context.domKreisVorschau({ma:[5,7]},{x:8,y:11});
 assert.equal(gespeichert.length,0);
 assert.equal(felder.domkreisuebernehmen.disabled,false);
 await felder.domkreisuebernehmen.onclick();
 assert.equal(gespeichert[0][0].hoehe,13);
 assert.equal(gespeichert[0][0].kronendurchmesser,10);
 assert.equal(gespeichert[0][1].dom_radius_m,5);
 assert.equal(felder.domkreisuebernehmen.disabled,true);
 Z.szenario='andere_variante';
 context.domKreisAktualisieren();
 assert.equal(felder.domkreisfeld.hidden,true);
});
