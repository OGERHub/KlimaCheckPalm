'use strict';
// Ortszeit der Hauptseite wechselt mit der Sprache ohne neuen Seitenaufruf (creu 24.12.2026, Rest aus Stufe 1):
// Beim Ereignis kc-sprache holt ortszeitZeigen die Angabe neu (/api/ortszeit in der Sprache der Anfrage), Deutsch
// MEZ/MESZ, Englisch CET/CEST. Der Code wird aus index.html gelesen und mit Attrappen ausgeführt.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function stueck(anfang,ende){const a=html.indexOf(anfang),e=html.indexOf(ende,a);assert.ok(a>=0&&e>a,anfang);return html.slice(a,e+ende.length)}
const code=stueck('async function ortszeitZeigen(){',"document.addEventListener('kc-sprache',ortszeitZeigen);");

(async()=>{
 const el={},ereignisse={},abrufe=[];let sprache='de';
 const $=id=>el[id]||(el[id]={id,value:'',textContent:'',addEventListener:(n,f)=>{(el[id].ev||(el[id].ev={}))[n]=f}});
 $('tag').value='2026-07-20';
 const ctx={$,Z:{standort:'hof'},ORTSZEIT:null,URLSearchParams,
  seitentext:(k,d,p)=>d.replace('{local_time}',p.local_time),richtungBedarfPruefen:()=>{},
  api:async u=>{abrufe.push(u);return sprache==='en'?{utc_versatz:2,kuerzel:'CEST',anzeige:'CEST, UTC+2'}:{utc_versatz:2,kuerzel:'MESZ',anzeige:'MESZ, UTC+2'}},
  document:{addEventListener:(n,f)=>{(ereignisse[n]||(ereignisse[n]=[])).push(f)}}};
 vm.createContext(ctx);vm.runInContext(code.replace('async function ortszeitZeigen','globalThis.ortszeitZeigen=async function'),ctx);
 assert.equal((ereignisse['kc-sprache']||[]).length,1,'kc-sprache holt die Ortszeit neu');
 await ctx.ortszeitZeigen();
 assert.match($('ortszeittext').textContent,/MESZ, UTC\+2/);
 sprache='en';for(const f of ereignisse['kc-sprache'])await f();
 assert.match($('ortszeittext').textContent,/CEST, UTC\+2/);
 assert.equal(abrufe.length,2);
 console.log('Hauptseite: Ortszeit wechselt mit der Sprache (MESZ → CEST)');
})().catch(e=>{console.error(e);process.exit(1)});
