'use strict';
// Dialog „Standort und Stationslage zuordnen“ (Projektleiter 22.12.2026): sichtbar nur bei Reihen ohne Zuordnung,
// Knopf nur mit dem Recht wetter_bearbeiten; sendet Standort, Lage, Messhöhen und Angaben an POST /api/messreihe/zuordnen
// und lädt danach die Wetterauswahl neu. Der Code wird aus index.html gelesen und mit Attrappen ausgeführt.
const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
const anfang=html.indexOf('// Nachträgliche Zuordnung einer eigenen Messreihe');
const endeMarke="$('reihezuordnungabbrechen').onclick=()=>$('reihezuordnung').close();";
const ende=html.indexOf(endeMarke,anfang);
const code=html.slice(anfang,ende+endeMarke.length);

function eingabe(name,wert=''){return{name,value:wert,required:false,
 get valueAsNumber(){return this.value===''?NaN:Number(this.value)}}}

function umgebung({recht,reihe}){
 const felder={standort:eingabe('standort'),lageart:eingabe('lageart','wgs84'),breite:eingabe('breite'),laenge:eingabe('laenge'),
  rechtswert:eingabe('rechtswert'),hochwert:eingabe('hochwert'),epsg:eingabe('epsg','25832'),h_wind:eingabe('h_wind'),
  h_t:eingabe('h_t'),h_rh:eingabe('h_rh'),h_wasser:eingabe('h_wasser'),angaben:eingabe('angaben')};
 const zeilen=[{dataset:{lage:'wgs84'},hidden:false,querySelectorAll:()=>[felder.breite,felder.laenge]},
  {dataset:{lage:'projiziert'},hidden:true,querySelectorAll:()=>[felder.rechtswert,felder.hochwert,felder.epsg]}];
 const knopf={disabled:false};
 const form={elements:{namedItem:n=>felder[n]},querySelectorAll:()=>zeilen,querySelector:()=>knopf,
  reset(){for(const f of Object.values(felder))f.value=f.name==='lageart'?'wgs84':f.name==='epsg'?'25832':''}};
 const el={reihezuordnenzeile:{style:{display:''}},reihezuordnen:{hidden:false},reihezuordnungform:form,
  reihezuordnungname:{textContent:''},reihezuordnungfehler:{textContent:''},
  reihezuordnung:{offen:false,showModal(){this.offen=true},close(){this.offen=false}},reihezuordnungabbrechen:{}};
 const gesendet=[],geladen=[];
 const ctx={$:id=>el[id],KCProfil:{recht:r=>r==='wetter_bearbeiten'&&recht},reiheWahl:()=>reihe,
  post:async(p,b)=>{gesendet.push([p,b]);return{}},antriebeLaden:async w=>{geladen.push(w)}};
 vm.createContext(ctx);
 vm.runInContext(code+';this.reiheZuordnenZeigen=reiheZuordnenZeigen;',ctx);
 return{ctx,el,felder,zeilen,gesendet,geladen};
}

test('Dialogcode in index.html gefunden',()=>{
 assert.ok(anfang>=0&&ende>anfang);
 for(const id of ['reihezuordnenzeile','reihezuordnen','reihezuordnung','reihezuordnungform','reihezuordnungfehler'])
  assert.ok(html.includes(`id="${id}"`),id);
});

test('Zeile nur bei fehlender Zuordnung, Knopf nur mit wetter_bearbeiten',()=>{
 let u=umgebung({recht:true,reihe:{id:'r',zuordnung_fehlt:false}});
 u.ctx.reiheZuordnenZeigen();
 assert.equal(u.el.reihezuordnenzeile.style.display,'none');
 u=umgebung({recht:false,reihe:{id:'r',zuordnung_fehlt:true}});
 u.ctx.reiheZuordnenZeigen();
 assert.equal(u.el.reihezuordnenzeile.style.display,'flex');
 assert.equal(u.el.reihezuordnen.hidden,true);
 u=umgebung({recht:true,reihe:{id:'r',zuordnung_fehlt:true}});
 u.ctx.reiheZuordnenZeigen();
 assert.equal(u.el.reihezuordnen.hidden,false);
});

test('sendet Rechts-/Hochwert mit EPSG und Messhöhen, lädt danach neu',async()=>{
 const kennung='projekte/steinmuehle/klima/antrieb_2026-06/a_protokoll.json';
 const u=umgebung({recht:true,reihe:{id:kennung,name:'a',projekt:'steinmuehle',zuordnung_fehlt:true}});
 u.el.reihezuordnen.onclick();
 assert.equal(u.el.reihezuordnung.offen,true);
 assert.equal(u.felder.standort.value,'steinmuehle');
 u.felder.lageart.value='projiziert';u.felder.lageart.onchange();
 assert.equal(u.zeilen[0].hidden,true);assert.equal(u.zeilen[1].hidden,false);
 assert.equal(u.felder.rechtswert.required,true);assert.equal(u.felder.breite.required,false);
 Object.assign(u.felder.rechtswert,{value:'482950.78'});Object.assign(u.felder.hochwert,{value:'5624263.05'});
 u.felder.h_wind.value='8';u.felder.h_t.value='2';u.felder.angaben.value='HERKUNFT.md der Station';
 await u.el.reihezuordnungform.onsubmit({preventDefault(){}});
 assert.deepEqual(JSON.parse(JSON.stringify(u.gesendet)),[['/api/messreihe/zuordnen',{id:kennung,standort:'steinmuehle',
  lage:{rechtswert:482950.78,hochwert:5624263.05,epsg:25832},messhoehen_m:{wind:8,t:2},angaben:'HERKUNFT.md der Station'}]]);
 assert.deepEqual(u.geladen,['reihe:'+kennung]);
 assert.equal(u.el.reihezuordnung.offen,false);
});

test('Serverfehler bleibt im Dialog sichtbar',async()=>{
 const u=umgebung({recht:true,reihe:{id:'r',name:'r',projekt:'gemeinsam',zuordnung_fehlt:true}});
 u.ctx.post=async()=>{throw new Error('Messhöhe wind: Zahl über 0 bis 200 m')};
 u.el.reihezuordnen.onclick();
 assert.equal(u.felder.standort.value,'');
 u.felder.breite.value='50.8';u.felder.laenge.value='8.7';u.felder.h_wind.value='500';
 await u.el.reihezuordnungform.onsubmit({preventDefault(){}});
 assert.equal(u.el.reihezuordnungfehler.textContent,'Messhöhe wind: Zahl über 0 bis 200 m');
 assert.equal(u.el.reihezuordnung.offen,true);
});

test('Stationslage bleibt Herkunftsangabe; Eignung als Antrieb und zur Validierung ist getrennt',()=>{
 const a=html.indexOf('function reiheStationslage('),b=html.indexOf('function antriebFelder()',a);
 assert(a>=0&&b>a);
 for(const sprache of ['de','en',null]){
  const katalog=sprache?JSON.parse(fs.readFileSync(path.join(__dirname,`../klimacheck_web/i18n/${sprache}.json`),'utf8')):{};
  const ctx=vm.createContext({seitentext:(k,r,p={})=>(katalog[k]||r).replace(/\{(\w+)\}/g,(_,n)=>p[n])});
  vm.runInContext(html.slice(a,b),ctx);
  const wgs=ctx.reiheStationslage({station_lage:{breite:50.8,laenge:8.7}});
  assert(wgs.includes('50.8°')&&wgs.includes('8.7°')&&wgs.includes('WGS84'));
  assert(wgs.includes(sprache==='en'?'weather forcing':'Wetterantrieb'));
  assert(wgs.includes(sprache==='en'?'validation':'Validierung'));
  const proj=ctx.reiheStationslage({station_lage:{rechtswert:482950.78,hochwert:5624263.05,epsg:25832}});
  assert(proj.includes('482950.78 m')&&proj.includes('5624263.05 m')&&proj.includes('EPSG:25832'));
  assert.equal(ctx.reiheStationslage({}),'');
  assert.equal(ctx.reiheStationslage({station_lage:{}}),'');
 }
});
