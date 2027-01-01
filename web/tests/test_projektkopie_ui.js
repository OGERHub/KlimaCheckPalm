'use strict';
// Tatsächliche Klick-/Uploadhandler mit DOM-Attrappen; Dateitransfer und Speicherung prüft test_projektkopie.py.
const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
const start=html.indexOf("$('projektkopieexport').onclick=");
const ende=html.indexOf("$('leerprojektneu').onclick=",start);
assert.ok(start>0&&ende>start);
const code=html.slice(start,ende);
function umgebung(fehler=false){
 const controls={projektkopieexport:{},projektkopieimport:{},standort:{value:'quelle'}};
 const datei={name:'schule_projektkopie.zip',inhalt:'ZIP'};
 const form={elements:{name:{value:' meine_kopie '},titel:{value:' Mein Modell '},datei:{files:[datei]}}};
 const status={},start={},cancel={};
 const dialog={open:false,querySelector:s=>s==='form'?form:s==='[role=status]'?status:s==='[type=submit]'?start:cancel,
  addEventListener(){},showModal(){this.open=true},close(){this.open=false}};
 const anfragen=[],geladen=[];
 const kontext={URLSearchParams,Z:{standort:'schule',szenario:'dach'},$:id=>controls[id],
  document:{createElement:()=>dialog,body:{appendChild(){}}},besc:String,
  seitentext:(_k,de,p={})=>de.replace(/\{(\w+)\}/g,(_,n)=>p[n]),
  window:{location:{assign:url=>anfragen.push({download:url})}},
  api:async(url,opt)=>{anfragen.push({url,opt});if(fehler)throw Error('Datei unlesbar');return url==='/api/standorte'?[{id:'meine_kopie'}]:{id:'meine_kopie'}},
  KCProfil:{laden:async()=>geladen.push('profil'),anwenden:()=>geladen.push('rechte')},
  standortListe:()=>geladen.push('liste'),laden:async sz=>geladen.push(sz),meldung:t=>geladen.push(t)};
 vm.createContext(kontext);vm.runInContext(code,kontext);
 return{controls,datei,form,status,start,dialog,anfragen,geladen};
}
test('Download umfasst das gewählte Projekt unabhängig vom gerade gewählten Szenario',()=>{
 const u=umgebung();u.controls.projektkopieexport.onclick();
 assert.equal(u.anfragen[0].download,'/api/projekt/kopie?standort=schule');
});
test('ZIP wird hochgeladen und die neu eingeladene Projektkopie geöffnet',async()=>{
 const u=umgebung();u.controls.projektkopieimport.onclick();assert.equal(u.dialog.open,true);
 await u.form.onsubmit({preventDefault(){}});
 assert.equal(u.anfragen[0].url,'/api/projekt/import?name=meine_kopie&titel=Mein+Modell');
 assert.equal(u.anfragen[0].opt.method,'POST');
 assert.equal(u.anfragen[0].opt.headers['Content-Type'],'application/zip');
 assert.equal(u.anfragen[0].opt.body,u.datei);
 assert.equal(u.controls.standort.value,'meine_kopie');assert.equal(u.dialog.open,false);
 assert.ok(u.geladen.includes('profil'));assert.ok(u.geladen.includes('ist'));assert.ok(u.geladen.includes('rechte'));
});
test('Ein Importfehler bleibt sichtbar und die Datei kann erneut eingeladen werden',async()=>{
 const u=umgebung(true);u.controls.projektkopieimport.onclick();await u.form.onsubmit({preventDefault(){}});
 assert.equal(u.dialog.open,true);assert.equal(u.status.textContent,'Datei unlesbar');
 assert.equal(u.start.disabled,false);assert.equal(u.controls.standort.value,'quelle');
});
