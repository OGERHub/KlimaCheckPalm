'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
// Kleines DOM für unabhängige Ereignis-/Textprüfung; kein HTML-Parser und keine Modelle.
class Element{
 constructor(tag='div'){this.tagName=tag;this.children=[];this.value='';this.textContent='';this.hidden=false;this.style={};this.dataset={};this.events={};this.disabled=false}
 append(...e){this.children.push(...e)} replaceChildren(...e){this.children=e}
 setAttribute(k,v){this[k]=v} addEventListener(k,f){this.events[k]=f}
 showModal(){this.open=true} close(){this.open=false;this.events.close?.()}
 remove(){this.removed=true}
}
const source=f=>fs.readFileSync(path.join(__dirname,'../klimacheck_web/static',f),'utf8');
async function tick(){await new Promise(r=>setImmediate(r))}
(async()=>{
 const b=new Element('button'),body=new Element('body'),storage=new Map(),calls=[];
 let news={id:'eins',titel:'<img src=x onerror=alert(1)>',text:'Text\nzweite Zeile',link:'/hilfe#betrieb'},busy=false;
 const c={document:{getElementById:id=>id==='neuigkeiten_oeffnen'?b:null,createElement:t=>new Element(t),body,querySelector:()=>busy?{}:null},localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},
  fetch:async(url,opt)=>{calls.push([url,opt]);return{ok:true,json:async()=>({neuigkeit:news})}}};
 vm.createContext(c);vm.runInContext(source('neuigkeiten.js'),c);
 await c.KCNeuigkeiten.starten();assert.equal(body.children.length,1);const f=body.children[0];assert(f.open);
 assert.equal(f.children[0].textContent,news.titel);assert.equal(f.children[1].textContent,news.text);
 assert.equal(f.children[0].children.length,0,'Titel wird ausschließlich als Text eingefügt');f.close();
 assert.equal(storage.get('kc_neuigkeit_gelesen'),'eins');await c.KCNeuigkeiten.starten();assert.equal(body.children.length,1);
 b.onclick();assert.equal(body.children.length,2,'Gelesener Hinweis bleibt erreichbar');body.children[1].close();
 news={...news,id:'zwei'};busy=true;await c.KCNeuigkeiten.starten();assert.equal(body.children.length,2);assert.equal(b.textContent,'Neuigkeiten · neu');
 busy=false;await c.KCNeuigkeiten.starten(()=>true);assert.equal(body.children.length,2,'Zeichenarbeit bleibt ungestört');
 await c.KCNeuigkeiten.starten();assert.equal(body.children.length,3);assert(calls.every(([u,o])=>u==='/api/neuigkeiten'&&!o.method),'Keine Lesestatistik oder Veröffentlichung vom Nutzer');
 console.log('Neuigkeiten: Textschutz, einmaliges Anzeigen, Wiederöffnen und ungestörte Zeichenarbeit geprüft.');

 const ids=['freigaben_projekt','freigaben_ansicht','freigaben_suche','freigaben_liste','freigaben_teilen','freigaben_entziehen','freigaben_status','freigaben','freigaben_laden','freigaben_alle'];
 const elements=Object.fromEntries(ids.map(id=>[id,new Element()]));elements.freigaben_ansicht.value='offen';
 const daten=[{fall:'eins',projekt:'hof',szenario:'ist',ersteller:'A',typ:'referenz',tags:['baum'],freigegeben:false},{fall:'zwei',projekt:'anders',szenario:'ist',ersteller:'B',typ:'unterricht',tags:[],freigegeben:false}];
 let fail=false;const writes=[];
 const g={URLSearchParams,document:{getElementById:id=>elements[id],createElement:t=>new Element(t)},Option:class extends Element{constructor(t,v){super('option');this.textContent=t;this.value=v}},
  fetch:async(url,o={})=>{if(url==='/api/admin/session')return{ok:true,json:async()=>({admin:false})};if(o.method){writes.push(JSON.parse(o.body));if(fail)return{ok:false,json:async()=>({detail:'Konflikt'})}}
   return{ok:true,json:async()=>({faelle:daten})}}};
 vm.createContext(g);vm.runInContext(source('freigaben.js'),g);await tick();assert.equal(elements.freigaben_liste.children.length,0,'Ohne Admin keine Freigabeliste laden');
 await g.KCFreigaben.laden();assert.equal(elements.freigaben_liste.children.length,2);
 elements.freigaben_alle.checked=true;elements.freigaben_alle.onchange();
 elements.freigaben_projekt.value='hof';elements.freigaben_projekt.oninput();assert(elements.freigaben_teilen.disabled,'Filter verwirft versteckte Auswahl');
 elements.freigaben_alle.checked=true;elements.freigaben_alle.onchange();elements.freigaben_teilen.onclick();await tick();
 assert.deepEqual(writes[0],{faelle:['eins'],freigegeben:true});
 elements.freigaben_projekt.value='hof';elements.freigaben_projekt.oninput();elements.freigaben_alle.checked=true;elements.freigaben_alle.onchange();fail=true;
 elements.freigaben_entziehen.onclick();await tick();assert.equal(writes[1].freigegeben,false);assert.equal(elements.freigaben_status.textContent,'Konflikt');
 console.log('Freigabeeingang: ausschließlich sichtbare Auswahl, Freigabe, Rücknahme und Fehlermeldung geprüft.');
})().catch(e=>{console.error(e);process.exitCode=1});
