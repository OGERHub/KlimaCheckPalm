/* Datenübergabe und reale Dialogbedienung mit synthetischem API-Vertrag. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const E=require('../klimacheck_web/static/materialeditor.js');
const vm=require('node:vm');
assert.equal(E.zahlenwert(''),null);
assert.equal(E.zahlenwert('0'),0);
assert.deepEqual(E.differenz({a:{b:1},c:2},{a:{b:3},c:2}),[{pfad:'a.b',vorher:1,nachher:3}]);
assert.deepEqual(E.differenz({a:0},{a:0}),[]);

/* Kleine DOM-Testdouble: prüft Ereignisse und Datenübergabe, kein Browserlayout. */
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.style={};this.attrs={};this._text='';this._value=''}
 append(...nodes){for(const n of nodes){n.parent=this;this.children.push(n)}}
 insertBefore(n,b){n.parent=this;this.children.splice(this.children.indexOf(b),0,n)}
 replaceChildren(...nodes){this.children=[];this.append(...nodes)}
 remove(){this.parent.children=this.parent.children.filter(c=>c!==this)}
 setAttribute(k,v){this.attrs[k]=v}
 addEventListener(){}
 showModal(){this.open=true}
 close(){this.open=false}
 get textContent(){return this._text+this.children.map(c=>c.textContent).join('')}
 set textContent(v){this._text=String(v);this.children=[]}
 get value(){return this._value}
 set value(v){this._value=String(v)}
 get disabled(){return !!this._disabled||!!this.parent?.disabled}
 set disabled(v){this._disabled=v}
 get options(){return this.querySelectorAll('option')}
 querySelector(s){return this.querySelectorAll(s)[0]||null}
 querySelectorAll(s){
  const m=s.match(/^([a-z]+)?(?:\[([a-z-]+)(?:="([^"]*)")?\])?$/);assert(m,'Unbekannter Testselektor '+s);
  const passt=e=>{if(m[1]&&e.tag!==m[1])return false;if(!m[2])return true;
   const k=m[2].replace(/^data-/,'').replace(/-([a-z])/g,(_,c)=>c.toUpperCase());
   return Object.hasOwn(e.dataset,k)&&(m[3]===undefined||String(e.dataset[k])===m[3])};
  const alle=e=>e.children.flatMap(n=>[n,...alle(n)]);return alle(this).filter(passt);
 }
}
async function dom(){
 const body=new Element('body'),posts=[],tools=[];
 const katalog=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../klimacheck_web/i18n/de.json'),'utf8'));
 const eig=(v,u)=>({wert:v,einheit:u,belege:[{quelle:'Künstliche Prüfwerte',zeile:1}],status:'Annahme'});
 let material={id:'material:test',name:'Prüfstoff',editor_typ:'material',eigenschaften:{waermeleitfaehigkeit:eig(0.8,'W/(m K)'),volumetrische_waermekapazitaet:eig(1200000,'J/(m3 K)')}};
 const profil={id:'profil:test',name:'Prüfprofil',editor_typ:'bodenprofil',eigenschaften:{},zuordnungen:{art:'vegetation',vegetation_type:1,soil_type:2},schichten:[]};
 const system=JSON.parse(JSON.stringify(material));let angepasst=false,version=0;
 let darfSchreiben=true,revision='system';
 const c=vm.createContext({document:{body,createElement:t=>new Element(t)},URLSearchParams,
  Option:function(t,v){const n=new Element('option');n.textContent=t;n.value=v;return n},confirm:()=>true,
  KCSprache:{sprache:()=> 'de',t:(k,p={})=>(katalog[k]||k).replace(/\{(\w+)\}/g,(_,n)=>p[n]??n)}});
 vm.runInContext(fs.readFileSync(path.resolve(__dirname,'../klimacheck_web/static/materialeditor.js'),'utf8'),c);
 const vorschau=r=>({zuweisbar:r.editor_typ==='bodenprofil',bereich:r.editor_typ==='material'?'material':'boden',befunde:[],definition:r.editor_typ==='material'?{lambda:r.eigenschaften.waermeleitfaehigkeit.wert,rho_c:1200000}:{art:'vegetation'}});
 const daten=(r,basis=false)=>({id:r.id,revision:angepasst&&!basis?revision:'system',schreibrevision:version?revision:null,
  arbeitsfassung:true,komponente:angepasst&&!basis?'nutzer':'system',basis_vorhanden:r.id===material.id,system_name:system.name,
  system_vorschau:vorschau(system),stand:{wurzel:r.id,eintraege:{[r.id]:r}},verwendungen:[],revisionen:[],
  vorschau:{zuweisbar:r.editor_typ==='bodenprofil',bereich:r.editor_typ==='material'?'material':'boden',befunde:[],definition:r.editor_typ==='material'?{lambda:r.eigenschaften.waermeleitfaehigkeit.wert,rho_c:1200000}:{art:'vegetation'}}});
 let belaglisten=0;
 const konfig={modell:()=>({standort:'hof',szenario:'plan',szenario_bearbeitbar:true}),hinweis(){},werkzeug:w=>tools.push(w),
  belaglisteAktualisieren:async()=>{belaglisten++},
  api:async u=>{const p=new URLSearchParams(u.split('?')[1]),basis=p.get('komponente')==='system';
   if(u.startsWith('/api/materialien/eintrag'))return daten(p.get('id')===profil.id?profil:basis?system:material,basis);
   let eintraege=[{id:material.id,name:material.name,typ:'material',komponente:angepasst&&!basis?'nutzer':'system',angepasst:angepasst&&!basis},
    {id:profil.id,name:profil.name,typ:'bodenprofil',komponente:'system'}];
   if(p.get('komponente')==='nutzer')eintraege=eintraege.filter(r=>r.komponente==='nutzer');
   return {schreiben:darfSchreiben,eintraege,felder:{lambda:['waermeleitfaehigkeit','W/(m K)'],rho_c:['volumetrische_waermekapazitaet','J/(m3 K)']},bodentiefen:[]}},
  post:async(u,q)=>{posts.push([u,q]);if(u==='/api/materialien'){
   angepasst=!q.zuruecksetzen;material=q.zuruecksetzen?JSON.parse(JSON.stringify(system)):q.eintrag;revision='entwurf:'+(++version);return daten(material)}return {vorschau:daten(q.eintrag).vorschau}}};
 const knopf=t=>body.querySelectorAll('button').find(b=>b.textContent===t);
 await c.KCMaterialeditor.oeffnen(konfig);
 const komponenten=body.querySelector('[data-materialkomponente]');komponenten.value='system';await komponenten.onchange();
 const liste=body.querySelector('[data-materialliste]');liste.value=material.id;await liste.onchange();
 assert.equal(knopf('Nutzerfassung speichern').disabled,true,'Systemkomponente ist schreibgeschützt');
 await knopf('Eigene Anpassung erstellen / bearbeiten').onclick();
 assert.equal(komponenten.value,'wirksam');assert.equal(knopf('Nutzerfassung speichern').disabled,false);
 const row=body.querySelector('tr[data-eigenschaft="waermeleitfaehigkeit"]');row.querySelector('[data-wert]').value='1.2';
 body.querySelectorAll('fieldset')[0].oninput();body.querySelector('textarea').value='Bedienprüfung';
 await knopf('Nutzerfassung speichern').onclick();
 const post=posts.find(p=>p[0]==='/api/materialien')[1];
 assert.equal(post.eintrag.eigenschaften.waermeleitfaehigkeit.wert,1.2);
 assert.equal(post.eintrag.id,system.id);assert.equal(post.elternrevision,null);
 assert.equal(post.begruendung,'Bedienprüfung');assert(!posts.some(p=>p[0]==='/api/massnahme'));
 assert.equal(belaglisten,1,'Belagliste nach dem Speichern neu laden');
 assert(body.textContent.includes('Grundlage: Prüfstoff'));assert(body.textContent.includes('Deine Änderungen gegenüber der Vorlage'));
 komponenten.value='nutzer';await komponenten.onchange();assert.equal(liste.children.length,1);
 liste.value=material.id;await liste.onchange();body.querySelector('textarea').value='Systembasis wiederherstellen';
 await knopf('Auf Systemvorlage zurücksetzen').onclick();assert.equal(komponenten.value,'wirksam');
 assert(posts.some(([u,q])=>q.zuruecksetzen===true));assert.equal(material.eigenschaften.waermeleitfaehigkeit.wert,.8);
 liste.value=profil.id;await liste.onchange();await knopf('Diese Fassung zuweisen').onclick();
 assert.deepEqual(tools,['bodenprofil']);assert.equal(c.KCMaterialeditor.bodenprofilBereit(),true);
 const m={typ:'belag',material:'rasen',boden_typ:3,unterboden_beibehalten:true};
 const zusatz=c.KCMaterialeditor.vorbereiten(m);
 assert.equal(zusatz.materialauswahl.bodenprofil.id,'profil:test');
 assert.equal(m.boden_profil,0);assert.equal(m.material,undefined);assert.equal(m.boden_typ,undefined);
 c.KCMaterialeditor.angewendet();darfSchreiben=false;await c.KCMaterialeditor.oeffnen(konfig);
 liste.value=material.id;await liste.onchange();assert.equal(knopf('Nutzerfassung speichern').disabled,true);
 console.log('Materialeditor: Systemschutz, Nutzeranpassung mit gleicher ID, Vorlagenvergleich, Rücknahme, Zuweisung und Leseschutz geprüft');
}

async function browser(){
 let chromium;try{({chromium}=require('playwright'))}catch(e){console.log('SKIP Browser: Playwright fehlt');return}
 const ausfuehrbar=['/usr/bin/google-chrome','/usr/bin/chromium'].find(p=>fs.existsSync(p));
 if(!ausfuehrbar){console.log('SKIP Browser: Chrome/Chromium fehlt');return}
 let b;
 try{b=await chromium.launch({executablePath:ausfuehrbar,headless:true,chromiumSandbox:true,args:['--disable-dev-shm-usage']})}
 catch(e){if(/Operation not permitted|No usable sandbox|Failed to move to new namespace|EPERM/.test(String(e))){console.log('SKIP Browser: Prozessstart in dieser Sandbox gesperrt');return}throw e}
 try{
  const page=await b.newPage();
  const fehler=[];page.on('pageerror',e=>fehler.push(e.message));
  await page.setContent('<!doctype html><html lang="de"><body></body></html>');
  await page.addScriptTag({path:path.resolve(__dirname,'../klimacheck_web/static/materialeditor.js')});
  const katalog=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../klimacheck_web/i18n/de.json'),'utf8'));
  await page.evaluate(async katalog=>{
   globalThis.KCSprache={t:(k,p={},fallback=k)=>(katalog[k]||fallback).replace(/\{(\w+)\}/g,(_,n)=>p[n]??n)};
   globalThis.confirm=()=>true;
   const eig=(v,u)=>({wert:v,einheit:u,belege:[{quelle:'Künstliche Prüfwerte',zeile:1}],status:'Annahme'});
   let r={id:'material:test',name:'Prüfstoff',editor_typ:'material',kategorie:'material',eigenschaften:{waermeleitfaehigkeit:eig(0.8,'W/(m K)'),volumetrische_waermekapazitaet:eig(1200000,'J/(m3 K)')}};
   globalThis.aktionen=[];globalThis.schreiben=true;
   let modell={standort:'hof',szenario:'plan',szenario_bearbeitbar:true};
   const vorschau=()=>({zuweisbar:false,bereich:'material',befunde:[],definition:{lambda:r.eigenschaften.waermeleitfaehigkeit.wert,rho_c:1200000}});
   const daten=()=>({id:r.id,revision:'entwurf:1',arbeitsfassung:true,stand:{wurzel:r.id,eintraege:{[r.id]:r}},vorschau:vorschau(),verwendungen:[],revisionen:[]});
   globalThis.editorKonfig={modell:()=>modell,hinweis:t=>aktionen.push(['hinweis',t]),werkzeug:w=>aktionen.push(['werkzeug',w]),zeigen:async a=>{modell=a},
    api:async url=>url.startsWith('/api/materialien/gebaeude')?{x:1,y:2,zellen:4,flaeche_m2:4,werte:{hoehe:[8],gebaeudetyp:[1],wand:[0],dach:[0]}}:
     url.startsWith('/api/materialien/eintrag')?daten():{schreiben,eintraege:[{id:r.id,name:r.name,typ:'material'}],felder:{lambda:['waermeleitfaehigkeit','W/(m K)'],rho_c:['volumetrische_waermekapazitaet','J/(m3 K)']},bodentiefen:[]},
    post:async(url,q)=>{aktionen.push([url,q]);if(url==='/api/massnahme')return modell;
     if(url==='/api/materialien'){r=q.eintrag;return daten()}
     return {vorschau:{...vorschau(),definition:{lambda:q.eintrag.eigenschaften.waermeleitfaehigkeit.wert,rho_c:1200000}}}}};
   await KCMaterialeditor.oeffnen(editorKonfig);
  },katalog);
  await page.getByLabel('Gemeinsame Bibliothek',{exact:true}).selectOption('material:test');
  await page.getByRole('heading',{name:'Eigenschaften',exact:true}).waitFor();
  await page.locator('[data-eigenschaft="waermeleitfaehigkeit"] [data-wert]').fill('1.2');
  await page.getByLabel('Begründung der Änderung / Annahme',{exact:true}).fill('Künstlicher Bediennachweis');
  await page.getByRole('button',{name:'Änderungen und PALM-Werte prüfen',exact:true}).click();
  assert((await page.locator('#materialeditor').innerText()).includes('0.8 → 1.2'));
  await page.getByRole('button',{name:'Nutzerfassung speichern',exact:true}).click();
  await page.getByText(katalog['ui.material_editor.saved']+' '+katalog['ui.material_editor.material_ready'],{exact:true}).waitFor();
  const speichern=await page.evaluate(()=>aktionen.find(a=>a[0]==='/api/materialien')[1]);
  assert.equal(speichern.eintrag.eigenschaften.waermeleitfaehigkeit.wert,1.2);
  assert.equal(speichern.begruendung,'Künstlicher Bediennachweis');
  assert.equal(await page.evaluate(()=>aktionen.some(a=>a[0]==='/api/massnahme')),false);
  await page.getByRole('button',{name:'Gebäude bearbeiten',exact:true}).click();
  await page.getByRole('button',{name:'Gebäude in der Karte auswählen',exact:true}).click();
  assert.equal(await page.evaluate(()=>KCMaterialeditor.wartet()),true);
  await page.evaluate(()=>KCMaterialeditor.kartenklick({x:1,y:2}));
  await page.getByLabel('Gebäudehöhe (m)',{exact:true}).fill('12');
  await page.getByRole('button',{name:'Änderung auf diese Gebäudegruppe anwenden',exact:true}).click();
  const a=await page.evaluate(()=>aktionen.find(a=>a[0]==='/api/massnahme')[1]);
  assert.equal(a.massnahme.hoehe,12);assert.equal(a.szenario,'plan');
  await page.evaluate(async()=>{globalThis.schreiben=false;await KCMaterialeditor.oeffnen(editorKonfig)});
  await page.getByLabel('Gemeinsame Bibliothek',{exact:true}).selectOption('material:test');
  assert.equal(await page.getByRole('button',{name:'Nutzerfassung speichern',exact:true}).isDisabled(),true);
  assert.deepEqual(fehler,[]);
  console.log('Materialeditor: Dialog, Werteübergabe, Speicherung, Gebäude und Leseschutz geprüft');
 }finally{await schliessen(b)}
}
// Debian-Playwright 1.38 wirft beim Aufräumen des Profilordners „rimraf: callback function required“ (nach dem Test).
async function schliessen(b){
 const weg=e=>{if(!/rimraf: callback function required/.test(String(e?.message)))throw e};
 process.on('uncaughtException',weg);try{await Promise.race([b.close(),new Promise(r=>setTimeout(r,5000))])}catch(e){weg(e)}
}
console.log('Materialeditor: Zahlenübergabe und Änderungsvergleich geprüft');
dom().catch(e=>{console.error(e);process.exitCode=1});
if(process.argv.includes('--browser'))browser().catch(e=>{console.error(e);process.exitCode=1});
