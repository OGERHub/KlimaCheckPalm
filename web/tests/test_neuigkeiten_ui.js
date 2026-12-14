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

})().catch(e=>{console.error(e);process.exitCode=1});
