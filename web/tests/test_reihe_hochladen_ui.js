'use strict';
// Block C (S4, creu 24.12.2026), Falltabelle Zeile 12: Knopf „Reihe hochladen“ nur mit dem Recht wetter_bearbeiten
// oder in der Verwaltung, TRY-Teil nur in der Verwaltung, Upload als Binärkörper mit Angaben in der Abfrage;
// Periodenmerker als Knöpfe über den Monaten: Klick hebt die Tage hervor und wählt den ersten Tag, Anlegen und
// Löschen (mit Rückfrage) nur in der Verwaltung. Der Code wird aus index.html gelesen und mit Attrappen ausgeführt.
const assert=require('node:assert/strict');
const test=require('node:test');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function ausschnitt(anfangMarke,endeMarke){const a=html.indexOf(anfangMarke),e=html.indexOf(endeMarke,a);
 assert.ok(a>=0&&e>a,anfangMarke);return html.slice(a,e+endeMarke.length)}
const uploadCode=ausschnitt('// Reihe hochladen (DECISIONS W5',"$('reihehochladungabbrechen').onclick=()=>$('reihehochladung').close();");
const periodenCode=ausschnitt('// Periodenmerker (DECISIONS W4',"$('periodenabbrechen').onclick=");
const zeichnenCode=ausschnitt('function kalenderZeichnen(){',"kalenderZeichnen();rechenHinweis()})}");
const tagesgangCode=ausschnitt('async function tagesgangReihe(r){',"wind_max:Math.max(...w)});\n}");
// Tag des fest eingehängten Fallformulars (Auftrag „Ein Formular“ Teil 2, creu 25.12.2026): Lesen und Setzen wie im Code
const tagCode=ausschnitt("const wetterWert=()=>","bubbles:true}))}");

function eingabe(name,wert=''){return{name,value:wert,required:false,min:'',max:'',files:[],focus(){},
 get valueAsNumber(){return this.value===''?NaN:Number(this.value)}}}
function besc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;')}
function seitentext(_k,text,p={}){return text.replace(/\{(\w+)\}/g,(_,n)=>p[n])}

// Behälter, der die erzeugten Knöpfe aus innerHTML als Attrappen mit dataset und onclick bereitstellt
function behaelter(){const b={html:'',knoepfe:[],
 set innerHTML(h){this.html=h;this.knoepfe=[...h.matchAll(/<button type="button"([^>]*)>([^<]*)<\/button>/g)].map(([,attr,text])=>{
  const ds={},a={};for(const [,k,v] of attr.matchAll(/([\w-]+)="([^"]*)"/g)){a[k]=v;if(k.startsWith('data-'))ds[k.slice(5)]=v}
  return{dataset:ds,attr:a,text}})},
 get innerHTML(){return this.html},
 querySelectorAll(sel){const m=sel.match(/^\[data-(\w+)\]$/);return m?this.knoepfe.filter(k=>m[1] in k.dataset):[]}};
 return b}

function umgebung({admin=false,recht=false,kal=null,standort='hof'}={}){
 const felder={};
 for(const n of ['art','csvdatei','name','anbieter','station','ort','lageart','breite','laenge','rechtswert','hochwert','epsg',
  'h_wind','h_t','h_rh','h_wasser','abruf','lizenz','bearbeitung','richtung','trydatei','tryabruf','zeitbezug','spaltenok'])felder[n]=eingabe(n);
 felder.spaltenok.checked=false;
 felder.art.value='csv';felder.lageart.value='wgs84';
 const teile=[{dataset:{teil:'csv'},hidden:false},{dataset:{teil:'try'},hidden:true}];
 const lagen=[{dataset:{hlage:'wgs84'},hidden:false,querySelectorAll:()=>[felder.breite,felder.laenge]},
  {dataset:{hlage:'projiziert'},hidden:true,querySelectorAll:()=>[felder.rechtswert,felder.hochwert,felder.epsg]}];
 const tryreihen=[{value:'2015_somm',checked:true},{value:'2045_somm',checked:true},{value:'2015_jahr',checked:false}];
 const knopf={disabled:false};
 const form={elements:{namedItem:n=>felder[n]},querySelector:()=>knopf,reset(){},
  querySelectorAll(sel){if(sel==='[data-teil]')return teile;if(sel==='[data-hlage]')return lagen;
   if(sel==='input[name="art"]')return [];if(sel==='input[name="tryreihe"]:checked')return tryreihen.filter(r=>r.checked);return []}};
 const pform={hidden:true,elements:{namedItem:n=>pfelder[n]},reset(){for(const f of Object.values(pfelder))f.value=''}};
 const pfelder={name:eingabe('name'),von:eingabe('von'),bis:eingabe('bis'),bemerkung:eingabe('bemerkung')};
 const tag=eingabe('ff-feld-tag');tag.ereignisse=[];tag.dispatchEvent=ev=>tag.ereignisse.push(ev.type+(ev.bubbles?':bubbles':''));tag.addEventListener=()=>{};
 const el={reihehochladen:{hidden:true},reihehochladungform:form,reihehochladungtrywahl:{hidden:false},
  reihehochladungfehler:{textContent:''},reihehochladung:{offen:false,showModal(){this.offen=true},close(){this.offen=false}},
  reihehochladungabbrechen:{},kalenderperioden:behaelter(),periodenform:pform,periodenfehler:{textContent:''},
  periodenabbrechen:{},kalender:{innerHTML:'',querySelectorAll:()=>[]},kalenderlegende:{innerHTML:''},'ff-feld-tag':tag,
  strahlungshinweis:{hidden:true,className:''},strahlungshinweistext:{textContent:''},strahlungshinweiszu:{},
  druckhinweis:{hidden:true},druckhinweistext:{textContent:''},druckhinweiszu:{},reihespalten:{hidden:true},
  reihespaltentext:{textContent:''},reihedruckvorab:{hidden:true}};
 const gesendet=[],geladen=[],posts=[],fragen=[];
 const ctx={$:id=>id==='periodeneu'?el.kalenderperioden.knoepfe.find(k=>k.attr.id==='periodeneu')||null:el[id],
  KCProfil:{recht:r=>r==='wetter_bearbeiten'&&recht,aktuell:()=>({admin})},Z:{standort},
  api:async(p,o)=>{gesendet.push([p,o]);return p.startsWith('/api/admin/try')?{reihen:['gemeinsam/klima/try/k/reihen/n/n_protokoll.json']}:{id:'projekte/hof/klima/x/x_protokoll.json',strahlung:ctx.strahlung??null,druck:ctx.druck??null}},
  TextDecoder,Uint8Array,
  post:async(p,b)=>{posts.push([p,b]);return{}},antriebeLaden:async w=>{geladen.push(w)},reiheWahl:()=>({id:'r'}),
  besc,seitentext,rechenHinweis(){},confirm:t=>{fragen.push(t);return ctx.zustimmen},zustimmen:true,
  Event:class{constructor(t,o={}){this.type=t;this.bubbles=!!o.bubbles}},URLSearchParams,kalenderLaden:async()=>{ctx.neuGeladen=(ctx.neuGeladen||0)+1}};
 vm.createContext(ctx);
 vm.runInContext("const KFARBE={TRY:'#c9c43a'};let KAL=null,PERIODE=null;"+tagCode+";"+uploadCode+periodenCode+"()=>{};"+zeichnenCode+
  ';this.reiheHochladenZeigen=reiheHochladenZeigen;this.kalenderZeichnen=kalenderZeichnen;'+
  'this.setzeKal=k=>{KAL=k};this.periode=()=>PERIODE;',ctx);
 if(kal)ctx.setzeKal(kal);
 return{ctx,el,felder,teile,lagen,gesendet,geladen,posts,fragen,tag,pfelder};
}

const KAL={gesamt:true,perioden:[{name:'Hitze',von:'2015-07-08',bis:'2015-07-10',bemerkung:'TRY2015'}],perioden_fehler:null,
 tage:['2015-07-07','2015-07-08','2015-07-09','2015-07-10','2015-07-11'].map(t=>({tag:t,nutzbar:true,quelle:'TRY',stunden:24,t_max:31,wind:2}))};

test('Elemente in index.html vorhanden',()=>{
 for(const id of ['reihehochladen','reihehochladung','reihehochladungform','reihehochladungtrywahl','reihehochladungfehler',
  'reihevorlage','kalenderperioden','periodenform','periodenfehler','periodenabbrechen'])assert.ok(html.includes(`id="${id}"`),id);
 assert.ok(html.includes('href="/api/messreihe/vorlage"'));
});

test('Knopf nur mit wetter_bearbeiten oder in der Verwaltung',()=>{
 for(const [opts,versteckt] of [[{},true],[{recht:true},false],[{admin:true},false]]){
  const u=umgebung(opts);u.ctx.reiheHochladenZeigen();assert.equal(u.el.reihehochladen.hidden,versteckt,JSON.stringify(opts))}
});

test('TRY-Teil nur in der Verwaltung, Pflichtfelder je Art',()=>{
 let u=umgebung({recht:true});u.el.reihehochladen.onclick();
 assert.equal(u.el.reihehochladungtrywahl.hidden,true);assert.equal(u.el.reihehochladung.offen,true);
 assert.equal(u.felder.lizenz.required,true);assert.equal(u.felder.trydatei.required,false);assert.equal(u.felder.breite.required,true);
 u=umgebung({admin:true});u.el.reihehochladen.onclick();assert.equal(u.el.reihehochladungtrywahl.hidden,false);
 u.felder.art.value='try';u.ctx.reiheHochladenZeigen();
 vm.runInContext('reiheHochladungTeil()',u.ctx);
 assert.deepEqual(u.teile.map(t=>t.hidden),[true,false]);
 assert.equal(u.felder.trydatei.required,true);assert.equal(u.felder.lizenz.required,false);assert.equal(u.felder.breite.required,false);
});

test('CSV: Binärkörper, Angaben in der Abfrage, danach neue Reihe gewählt',async()=>{
 const u=umgebung({recht:true});u.el.reihehochladen.onclick();
 const datei={name:'export.csv'};u.felder.csvdatei.files=[datei];
 Object.assign(u.felder.name,{value:' schule_2026-06 '});u.felder.anbieter.value='Schule';u.felder.station.value='Ecowitt';
 u.felder.ort.value='Dach';u.felder.breite.value='50.8';u.felder.laenge.value='8.77';u.felder.h_wind.value='8';
 u.felder.abruf.value='2026-07-01';u.felder.lizenz.value='eigene';u.felder.bearbeitung.value='Export';
 await u.el.reihehochladungform.onsubmit({preventDefault(){}});
 const [p,o]=u.gesendet[0],q=new URL(p,'http://x').searchParams;
 assert.equal(new URL(p,'http://x').pathname,'/api/messreihe/hochladen');
 assert.equal(o.method,'POST');assert.equal(o.headers['Content-Type'],'application/octet-stream');assert.equal(o.body,datei);
 assert.equal(q.get('standort'),'hof');assert.equal(q.get('datei'),'export.csv');
 assert.deepEqual(JSON.parse(q.get('angaben')),{name:'schule_2026-06',anbieter:'Schule',station:'Ecowitt',ort:'Dach',
  lage:{breite:50.8,laenge:8.77},messhoehen_m:{wind:8},abruf:'2026-07-01',lizenz:'eigene',bearbeitung:'Export',richtung:null,
  zeitbezug:null,nicht_verwenden:null});
 assert.equal(u.el.reihehochladung.offen,false);assert.deepEqual(u.geladen,['reihe:projekte/hof/klima/x/x_protokoll.json']);
});

test('TRY: Verwaltungspfad mit gewählten Gesamtreihen; Fehler bleibt im Dialog',async()=>{
 const u=umgebung({admin:true});u.el.reihehochladen.onclick();u.felder.art.value='try';
 u.felder.trydatei.files=[{name:'TRY.zip'}];u.felder.tryabruf.value='2026-12-20';
 await u.el.reihehochladungform.onsubmit({preventDefault(){}});
 const q=new URL(u.gesendet[0][0],'http://x');
 assert.equal(q.pathname,'/api/admin/try/hochladen');assert.equal(q.searchParams.get('reihen'),'2015_somm,2045_somm');
 assert.deepEqual(u.geladen,['reihe:gemeinsam/klima/try/k/reihen/n/n_protokoll.json']);
 u.ctx.api=async()=>{throw new Error('Zeile 4: keine volle Stunde')};u.el.reihehochladen.onclick();
 await u.el.reihehochladungform.onsubmit({preventDefault(){}});
 assert.equal(u.el.reihehochladungfehler.textContent,'Zeile 4: keine volle Stunde');assert.equal(u.el.reihehochladung.offen,true);
});

test('Merker: Klick hebt die Tage hervor und wählt den ersten Tag; ohne Verwaltung kein Anlegen und Löschen',()=>{
 const u=umgebung({kal:JSON.parse(JSON.stringify(KAL))});u.ctx.kalenderZeichnen();
 const box=u.el.kalenderperioden;
 assert.deepEqual(box.knoepfe.map(k=>k.text),['Hitze']);assert.equal(box.knoepfe[0].attr['aria-pressed'],'false');
 assert.ok(!box.html.includes('periodeweg')&&!box.html.includes('periodeneu'));
 box.knoepfe[0].onclick();
 assert.equal(u.tag.value,'2015-07-08');assert.deepEqual(u.tag.ereignisse,['change:bubbles']);assert.equal(u.ctx.periode(),'Hitze');
 assert.equal(u.el.kalenderperioden.knoepfe[0].attr['aria-pressed'],'true');
 const spans=[...u.el.kalender.innerHTML.matchAll(/data-tag="([^"]+)" class="([^"]*)"/g)].map(([,t,c])=>[t,c.includes('periode')]);
 assert.deepEqual(spans,[['2015-07-07',false],['2015-07-08',true],['2015-07-09',true],['2015-07-10',true],['2015-07-11',false]]);
 assert.ok(u.el.kalender.innerHTML.includes('data-tag="2015-07-08" class=" gewaehlt heiss periode"'));
});

test('Merker in der Verwaltung: Anlegen und Löschen mit Rückfrage; defekte Datei als Hinweis',async()=>{
 const u=umgebung({admin:true,kal:JSON.parse(JSON.stringify(KAL))});u.ctx.kalenderZeichnen();
 const box=u.el.kalenderperioden;
 assert.deepEqual(box.knoepfe.map(k=>k.text),['Hitze','×','Merker anlegen']);
 assert.equal(box.knoepfe[1].attr['aria-label'],'Merker Hitze löschen');
 u.ctx.zustimmen=false;await box.knoepfe[1].onclick();assert.deepEqual(u.posts,[]);
 assert.deepEqual(u.fragen,['Merker Hitze löschen? Die Reihe bleibt unverändert.']);
 u.ctx.zustimmen=true;await box.knoepfe[1].onclick();
 assert.deepEqual(JSON.parse(JSON.stringify(u.posts)),[['/api/admin/messreihe/periode/entfernen',{id:'r',name:'Hitze'}]]);
 box.knoepfe[2].onclick();
 assert.equal(u.el.periodenform.hidden,false);assert.equal(u.pfelder.von.min,'2015-07-07');assert.equal(u.pfelder.bis.max,'2015-07-11');
 Object.assign(u.pfelder.name,{value:' Spitze '});u.pfelder.von.value='2015-07-09';u.pfelder.bis.value='2015-07-10';
 await u.el.periodenform.onsubmit({preventDefault(){}});
 assert.deepEqual(JSON.parse(JSON.stringify(u.posts[1])),['/api/admin/messreihe/periode',{id:'r',name:'Spitze',von:'2015-07-09',bis:'2015-07-10',bemerkung:''}]);
 assert.equal(u.el.periodenform.hidden,true);
 u.ctx.post=async()=>{throw new Error('Name schon vergeben')};await u.el.periodenform.onsubmit({preventDefault(){}});
 assert.equal(u.el.periodenfehler.textContent,'Name schon vergeben');
 const v=umgebung({admin:true,kal:{...JSON.parse(JSON.stringify(KAL)),perioden:[],perioden_fehler:{code:'msg.series_period.file_invalid',text:'Merkerdatei unlesbar'}}});
 v.ctx.kalenderZeichnen();
 assert.ok(v.el.kalenderperioden.html.startsWith('<span class="warn">Merkerdatei unlesbar</span>'));
 assert.equal((v.el.kalender.innerHTML.match(/data-tag=/g)||[]).length,5);
});

test('Strahlung nach dem Upload: groß deutlich und bleibend, minimal kurz, sonst nichts; Reihe in jedem Fall gewählt',async()=>{
 const basis={stunden:120,negativ:0,begrenzt:0,diffus_ueber_global:0,max_differenz_w_m2:null,einstufung:'bsrn_stundenwerte',
  minimal:0,gross:0,gross_max_differenz_w_m2:null,gross_zeiten_utc:[],gross_weitere:0};
 async function hochladen(s){const u=umgebung({recht:true});u.ctx.strahlung=s;u.el.reihehochladen.onclick();
  u.felder.csvdatei.files=[{name:'export.csv'}];await u.el.reihehochladungform.onsubmit({preventDefault(){}});return u}
 let u=await hochladen({...basis});
 assert.equal(u.el.strahlungshinweis.hidden,true);assert.deepEqual(u.geladen,['reihe:projekte/hof/klima/x/x_protokoll.json']);
 u=await hochladen({...basis,negativ:2,minimal:3,diffus_ueber_global:3,begrenzt:4});
 assert.equal(u.el.strahlungshinweis.hidden,false);assert.equal(u.el.strahlungshinweis.className,'hint');
 assert.equal(u.el.strahlungshinweistext.textContent,'Strahlung: 3 kleine Abweichungen, 2 negative Werte; gerechnet wird mit begrenzten Werten.');
 const zeiten=Array.from({length:10},(_,i)=>`2026-06-26T${String(i).padStart(2,'0')}:00:00`);
 u=await hochladen({...basis,negativ:1,minimal:2,gross:12,diffus_ueber_global:14,gross_max_differenz_w_m2:100.5,gross_zeiten_utc:zeiten,gross_weitere:2});
 assert.equal(u.el.strahlungshinweis.className,'warn');assert.equal(u.el.strahlungshinweis.hidden,false);
 const txt=u.el.strahlungshinweistext.textContent;
 assert.ok(txt.startsWith('Strahlung: 12 Stunden mit diffus deutlich über global (größte Differenz 100,5 W/m², UTC 2026-06-26T00:00:00,'),txt);
 assert.ok(txt.includes('2026-06-26T09:00:00 und 2 weitere); 2 minimal, 1 negative Werte.'),txt);
 assert.deepEqual(u.geladen,['reihe:projekte/hof/klima/x/x_protokoll.json']);
 u.el.reihehochladen.onclick();assert.equal(u.el.strahlungshinweis.hidden,false);   // bleibt bis zum Schließen
 u.el.strahlungshinweiszu.onclick();assert.equal(u.el.strahlungshinweis.hidden,true);
 u=await hochladen({...basis,einstufung:'ohne_lage',minimal:null,gross:null,diffus_ueber_global:4,max_differenz_w_m2:30});
 assert.equal(u.el.strahlungshinweis.className,'hint');assert.ok(u.el.strahlungshinweistext.textContent.startsWith('Strahlung: 4 kleine'));
 assert.ok(html.includes('id="strahlungshinweis"')&&html.includes('id="strahlungshinweiszu"'));
});

// Korrekturen nach externer Prüfung (creu 24.12.2026), Punkte 1 bis 3: Kopf vorab lesen, unbekannte Spalten nur mit
// Bestätigung und genau dieser Liste, fehlender Druck vorab genannt, Zeitbezug in den Angaben, Druckhinweis danach.
function csvDatei(text,kodierung='utf-8'){const b=kodierung==='utf-8'?new TextEncoder().encode(text):Uint8Array.from([...text].map(c=>c.charCodeAt(0)));
 return{name:'export.csv',slice:()=>({arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)})}}
test('Kopf vorab: unbekannte Spalten mit Bestätigung, fehlender Druck, Excel-Kopf in Windows-1252',async()=>{
 const u=umgebung({recht:true});u.el.reihehochladen.onclick();
 u.felder.csvdatei.files=[csvDatei('Zeit_UTC ;T_C;rh;wind;Böe;Batterie\r\n27.06.2026 12:00;18,4;60;1,2;3;4\r\n','cp1252')];
 await u.felder.csvdatei.onchange();
 assert.equal(u.el.reihespalten.hidden,false);assert.equal(u.felder.spaltenok.required,true);
 assert.ok(u.el.reihespaltentext.textContent.startsWith('Unbekannte Spalten: böe, batterie. Gültig sind zeit_utc,'),u.el.reihespaltentext.textContent);
 assert.equal(u.el.reihedruckvorab.hidden,false);                         // p_hpa fehlt: Annahme 1000 hPa
 u.felder.zeitbezug.value='stunde_davor';u.felder.spaltenok.checked=true;
 await u.el.reihehochladungform.onsubmit({preventDefault(){}});
 const a=JSON.parse(new URL(u.gesendet[0][0],'http://x').searchParams.get('angaben'));
 assert.deepEqual([a.zeitbezug,a.nicht_verwenden],['stunde_davor',['böe','batterie']]);
 const v=umgebung({recht:true});v.el.reihehochladen.onclick();
 v.felder.csvdatei.files=[csvDatei('zeit_utc,t_c,rh,wind,p_hpa\n')];await v.felder.csvdatei.onchange();
 assert.equal(v.el.reihespalten.hidden,true);assert.equal(v.felder.spaltenok.required,false);assert.equal(v.el.reihedruckvorab.hidden,true);
 v.felder.zeitbezug.value='mittel_um';await v.el.reihehochladungform.onsubmit({preventDefault(){}});
 assert.equal(JSON.parse(new URL(v.gesendet[0][0],'http://x').searchParams.get('angaben')).nicht_verwenden,null);
 assert.ok(html.includes('name="zeitbezug" value="mittel_um"')&&!/name="zeitbezug" value="[a-z_]+" checked/.test(html));   // ohne Vorauswahl
});
test('Druck nach dem Upload: angenommen oder gefüllt als Hinweis, gemessen ohne Hinweis',async()=>{
 async function hochladen(d){const u=umgebung({recht:true});u.ctx.druck=d;u.el.reihehochladen.onclick();
  u.felder.csvdatei.files=[{name:'export.csv'}];await u.el.reihehochladungform.onsubmit({preventDefault(){}});return u}
 let u=await hochladen({spalte:false,interpoliert:0,randwert:0,angenommen:120,laengste_luecke_h:120});
 assert.equal(u.el.druckhinweis.hidden,false);assert.equal(u.el.druckhinweistext.textContent,'Druck: Die CSV hat keinen Luftdruck; angenommen werden 1000 hPa in allen 120 Stunden.');
 u=await hochladen({spalte:true,interpoliert:59,randwert:1,angenommen:0,laengste_luecke_h:1});
 assert.ok(u.el.druckhinweistext.textContent.startsWith('Druck: 60 Stunden ohne Messwert gefüllt'));
 u.el.druckhinweiszu.onclick();assert.equal(u.el.druckhinweis.hidden,true);
 u=await hochladen({spalte:true,interpoliert:0,randwert:0,angenommen:0,laengste_luecke_h:0});assert.equal(u.el.druckhinweis.hidden,true);
});

test('Tagesgang nennt Reihenwind und MEZ in beiden Sprachen und im Rückfalltext',async()=>{
 const daten={stunde:[0,1,2],t_c:[29.5,18,18.5],rh:[60,65,70],sw_global:[0,0,0],wind:[0,0.5,1.5]};
 const original=JSON.stringify(daten);
 for(const [sprache,anfang,windtext] of [
  ['de','Reihe am 2026-06-28 (MEZ, UTC+1)','Wind der Reihe 0–1.5 m/s; ein Mindestwind des Falls ist hier nicht eingerechnet.'],
  ['en','Series on 2026-06-28 (CET, UTC+1)',"series wind: 0–1.5 m/s; a case's minimum wind setting is not included here."],
  [null,'Reihe am 2026-06-28 (MEZ, UTC+1)','Wind der Reihe 0–1.5 m/s; ein Mindestwind des Falls ist hier nicht eingerechnet.']]){
  const katalog=sprache?JSON.parse(fs.readFileSync(path.join(__dirname,`../klimacheck_web/i18n/${sprache}.json`),'utf8')):{};
  const info={textContent:''},anfragen=[];
  const g=Object.fromEntries(['clearRect','fillRect','beginPath','moveTo','lineTo','stroke','fillText'].map(k=>[k,()=>{}]));
  const ctx={$:id=>id==='tagesganginfo'?info:{width:600,height:200,getContext:()=>g},tagWert:()=> '2026-06-28',
   api:async url=>{anfragen.push(url);return daten},seitentext:(k,r,p)=>seitentext(k,katalog[k]||r,p)};
  vm.createContext(ctx);vm.runInContext(tagesgangCode+';this.vorschau=tagesgangReihe;',ctx);
  await ctx.vorschau({id:'projekte/hof/klima/test/test_protokoll.json'});
  assert.deepEqual(anfragen,['/api/messreihe/tag?id=projekte%2Fhof%2Fklima%2Ftest%2Ftest_protokoll.json&tag=2026-06-28']);
  assert(info.textContent.startsWith(anfang),info.textContent);
  assert(info.textContent.endsWith(windtext),info.textContent);
  assert(!info.textContent.includes('undefined'),info.textContent);
  assert.equal(JSON.stringify(daten),original,'Die Vorschau verändert die Reihenwerte nicht');
 }
});
