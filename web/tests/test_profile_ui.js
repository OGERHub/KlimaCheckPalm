/* Reine UI-Entscheidungen mit denselben bekannten Fällen wie die API, ohne DOM-Paket. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const P=require('../klimacheck_web/static/profile.js');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/unterrichtsprofile.json'),'utf8'));
const hauptseite=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');

// Die Gattungsnamen folgen der gewählten Sprache; eigene Vorlagennamen bleiben erhalten.
{
 const kataloge=Object.fromEntries(['de','en'].map(code=>[code,
  JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n',code+'.json'),'utf8'))]));
 let sprache='de',stufe='einfach';
 const option=name=>({dataset:{gattung:'Acer',name},textContent:''});
 const gattung=option('Acer'),vorlage=option('Mein Baum am Eingang');
 const elemente={part:{options:[gattung]},baumvorlage:{options:[vorlage]}};
 const c=vm.createContext({document:{addEventListener(){},getElementById:id=>elemente[id],
  body:{classList:{contains:klasse=>klasse==='stufe-'+stufe}}},
  KCSprache:{t:key=>kataloge[sprache][key]??key}});
 vm.runInContext(fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/profile.js'),'utf8'),c);
 for(const [spracheNeu,stufeNeu,erwartet] of [
  ['de','einfach','Ahorn (Acer)'],['en','einfach','Maple (Acer)'],
  ['en','unterricht','Maple (Acer)'],['en','forschung','Acer'],['de','unterricht','Ahorn (Acer)']]){
  sprache=spracheNeu;stufe=stufeNeu;c.KCProfil.baumnamenSetzen();
  assert.equal(gattung.textContent,erwartet);
  assert.equal(vorlage.textContent,'Mein Baum am Eingang');
 }
 gattung.dataset.gattung=gattung.dataset.name='GattungOhneKatalogname';
 c.KCProfil.baumnamenSetzen();
 assert.equal(gattung.textContent,'GattungOhneKatalogname');
 console.log('Baumauswahl: Deutsch/Englisch, Stufenwechsel, eigene Vorlagennamen und fehlender Katalogname geprüft.');
}

async function hauptseiteStartet(){
 const elemente=new Map(),ereignisse=new Map(),abrufe=[],geladen=[],meldungen=[];
 const element=()=>({classList:{toggle(){},contains(){return false}},style:{},options:[],selectedOptions:[],children:[]});
 const $=id=>{if(!elemente.has(id))elemente.set(id,element());return elemente.get(id)};
 const apiDaten={
  '/api/katalog':{materialien:[{name:'rasen'}],dichten:['mittel']},
  '/api/groessen':{},'/api/parameter':{},'/api/materialwerte':{},'/api/gattungen':[],
  '/api/standorte':[{id:'hof'}],
 };
 let sprache='de';
 const kataloge=Object.fromEntries(['de','en'].map(code=>[code,
  JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n',code+'.json'),'utf8'))]));
 const uebersetzen=(key,params={},fallback=key)=>(kataloge[sprache][key]??fallback)
  .replace(/\{(\w+)\}/g,(m,n)=>params[n]??m);
 const kontext=vm.createContext({
  $,document:{body:element(),getElementById:$,querySelectorAll:()=>[],addEventListener:(name,fn)=>ereignisse.set(name,fn)},
  fetch:async(url,opt)=>{assert.equal(url,'/api/profil');assert.equal(opt.headers['X-KC-Besuch'],'neu');return {ok:true,json:async()=>({admin:true,profil:null,id:null,lernpfad:null})}},
  api:async url=>{abrufe.push(url);assert(Object.hasOwn(apiDaten,url));return apiDaten[url]},
  KCSprache:{t:uebersetzen,bereitstellen:async()=>{}},
  STANDORTE:[],HASH:new URLSearchParams(),sprachPfad:url=>url,seitentext:(key,text)=>uebersetzen(key,{},text),
  stufeSetzen(){},KCKartenwerte:{beschriften(){}},logBeschriften(){},rechenHinweis(){},spaltenBeschriften(){},
  szenarioTypenAnzeigen(){},materialAuswahl(){},bodenprofileAnzeigen(){},antriebeLaden:async()=>{},
  standortListe(){},startstandort:()=>apiDaten['/api/standorte'][0],erstesSzenario:()=> 'ist',
  laden:async sz=>geladen.push([$('standort').value,sz]),parameterHilfe(){},
  MutationObserver:class{observe(){}},setInterval(){},meldung:t=>meldungen.push(t),
 });
 $('part').addEventListener=()=>{};
 vm.runInContext(fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/profile.js'),'utf8'),kontext);
 vm.runInContext(hauptseite.match(/^const besc=.*$/m)[0]+'\n'+
  hauptseite.slice(hauptseite.indexOf('async function start(){'),hauptseite.indexOf('function erstesSzenario(')),kontext);
 await kontext.start();
 assert.deepEqual(meldungen,[]);
 assert.equal(abrufe.at(-1),'/api/standorte');
 assert.deepEqual(geladen,[['hof','ist']]);
 assert.equal($('adminlink').title,kataloge.de['ui.profile_ui.admin_signed_in']);
 assert.equal($('profilname').textContent,'Admin');
 const nachSprachwechsel=ereignisse.get('kc-sprache');
 sprache='en';nachSprachwechsel();
 assert.equal($('adminlink').title,kataloge.en['ui.profile_ui.admin_signed_in']);
 assert.equal($('profilname').textContent,'Admin');
 const profil=d.profile.unterricht,titel=profil.titel;
 const konto={login:'hofgruppe',alias:'Hofgruppe',profil};
 sprache='de';
 kontext.KCProfil._setzen(konto);nachSprachwechsel();
 assert.equal($('profilname').textContent,'Hofgruppe (hofgruppe) · Profil '+titel);
 kontext.KCProfil._setzen({...konto,ansicht_als:konto.login});nachSprachwechsel();
 assert.equal($('profilname').textContent,'Ansicht als Hofgruppe (hofgruppe) · Profil '+titel+' · nur lesend');
 sprache='en';nachSprachwechsel();
 assert.equal($('profilname').textContent,'Viewing as Hofgruppe (hofgruppe) · Profile '+titel+' · read-only');
 kontext.KCProfil._setzen({login:'gast',alias:'gast',gast:true,profil});nachSprachwechsel();
 assert.equal($('profilname').textContent,'gast · Profile '+titel+' · Guest (read-only)');
 kontext.KCProfil._setzen({profil});nachSprachwechsel();
 assert.equal($('profilname').textContent,'Shared access · Profile '+titel);
}

hauptseiteStartet().catch(e=>{console.error(e);process.exitCode=1});

for(const w of ['p3d','p3dweg']){
 const knopf=hauptseite.match(new RegExp(`<button data-w="${w}"[^>]*>`));
 assert(knopf&&!/class="[^"]*\badv\b/.test(knopf[0]),'PALM-Baumwerkzeug muss ohne Erweitert sichtbar sein');
}
P._setzen({szenarioschutz:1,profil:d.profile.offen,admin:false});
for(const w of ['p3d','p3dweg'])assert(P.werkzeug(w));
const ohnePalm={...d.profile.offen,unterricht:{...d.profile.offen.unterricht,werkzeuge:['baum']}};
P._setzen({szenarioschutz:1,profil:ohnePalm,admin:false});
for(const w of ['p3d','p3dweg'])assert(!P.werkzeug(w));
P._setzen({profil:d.profile.offen,admin:false});
assert.equal(P.werkzeug('neubau'),false,'Ohne bestätigte Schutzversion keine Änderung freischalten');
P._setzen({szenarioschutz:1,profil:d.profile.unterricht,admin:false,rechnung:{transpiration:true,puffer:2},stufen:['unterricht']});
assert.deepEqual(P.stufen(),['unterricht'],'Stufen kommen vom Server (Teil 4a-C)');
assert.equal(P.werkzeug('neubau'),true);
assert.equal(P.werkzeug('abriss'),true);
assert.equal(P.werkzeug('gaendern'),true);
assert.equal(P.werkzeug('vzelle'),false);
assert.equal(P.recht('laeufe_loeschen'),false);
// Vorlage unterricht seit Teil 4a-C wie sus: UTCI, MRT, Oberfläche und Schatten, keine PT (nur Oberflächengrößen)
assert.equal(P.groesse('bio_perct'),false);
assert.equal(P.groesse('bio_mrt_av'),true);
assert.equal(P.groesse('tsurf'),true);
assert.equal(P.groesse('roh|xy|theta'),false);
// feste Rechenwerte: frei() sperrt sie (einstellungen() entfällt, Teil 3 C; das Fallformular setzt die Werte)
assert.equal(P.frei('transpiration'),false);assert.equal(P.frei('puffer'),false);
// Ohne Sonderfall „offen“: Rechenwerte kommen vom Server, frei veränderbar bleiben sie trotzdem.
P._setzen({profil:d.profile.offen,admin:false,rechnung:{transpiration:true,puffer:2},stufen:['einfach','unterricht','forschung']});
assert.deepEqual(P.stufen(),['einfach','unterricht','forschung']);
assert.equal(P.frei('transpiration'),true);assert.equal(P.frei('puffer'),true);
// Admin ohne „Ansicht als“: kein Profil (Schritt B, „aktiv“ entfällt); alle Stufen stehen zur Wahl.
P._setzen({szenarioschutz:1,profil:null,admin:true,rechnung:{transpiration:true,puffer:2}});
assert.deepEqual(P.stufen(),['einfach','unterricht','forschung'],'Admin: alle Stufen');
assert.equal(P.kartentitel(),'study_area');
assert.equal(P.hatLernpfad(),false);
assert.equal(P.recht('laeufe_loeschen'),true);
assert.equal(P.werkzeug('vzelle'),true);
assert.equal(P.groesse('tsurf'),true);
assert.equal(P.frei('transpiration'),true);assert.equal(P.frei('puffer'),true);
console.log('Profil-UI: Darstellung, Auswahl, feste Werte und Admin geprüft.');
P._setzen({profil:d.profile.offen,admin:false,start:{projekt:'gruppe',szenario:'plan'}});
assert.deepEqual(P.startzuordnung(),{projekt:'gruppe',szenario:'plan'});
assert.equal(P.recht('projekte_verwalten'),false);
assert.equal(P.recht('szenarien_bearbeiten'),true);
P._setzen({profil:null,admin:true,start:{projekt:'gruppe',szenario:'plan'}});
assert.equal(P.startzuordnung(),null);
assert.equal(P.recht('projekte_verwalten'),true);

const sichtbarkeit=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/profile.js'),'utf8')
 .split('\n').find(z=>z.includes("elem('meinearbeit').hidden"));
for(const stand of [{}, {arbeitsuebersicht:false}, {arbeitsuebersicht:true}]){
 const taste={hidden:false};
 vm.runInNewContext(sichtbarkeit,{stand,elem:()=>taste});
 assert.equal(taste.hidden,stand.arbeitsuebersicht!==true);
}

// Stufenwahl (Teil 4a-C): nur erlaubte Stufen wählbar, ohne zweite Stufe kein Schalter
const stufenanzeige=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/profile.js'),'utf8')
 .split('\n').find(z=>z.includes("elem('stufebox')"));
for(const [stufen,versteckt] of [[['einfach'],true],[['einfach','unterricht'],false],[['einfach','unterricht','forschung'],false]]){
 const optionen=['einfach','unterricht','forschung'].map(value=>({value,hidden:false,disabled:false})),box={hidden:false};
 vm.runInNewContext(stufenanzeige,{stufen:()=>stufen,weg:(e,an)=>{e.hidden=an},elem:id=>id==='stufe'?{options:optionen}:box});
 assert.equal(box.hidden,versteckt);
 assert.deepEqual(optionen.filter(o=>!o.disabled).map(o=>o.value),stufen);
}

async function meineArbeit(lesenUndExportieren, alterServer=false){
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 const anfang=html.indexOf("$('meinearbeit').onclick=");
 const ende=html.indexOf("$('projektneu').onclick=",anfang);
 assert(anfang>=0&&ende>anfang);
 class Element{
  constructor(tag){this.tag=tag;this.children=[]}
  append(...kinder){this.children.push(...kinder)}
  setAttribute(){}
  addEventListener(){}
  showModal(){this.offen=true}
  alle(){return [this,...this.children.flatMap(k=>k instanceof Element?k.alle():[])]}
 }
 const knopf=new Element('button'),body=new Element('body');
 const fall={fall:'kc_eigen_ist_1',titel:'Hof · Ist · LES',stand:'fertig',rezept:true,ergebnis:true,ergebniszip:true};
 const api=async p=>{
  assert.equal(p,'/api/meine-arbeit');
  if(alterServer)throw Object.assign(Error('Not Found'),{status:404});
  return {raeume:[{id:'hof',name:'Mein Projekt',szenarien:['eigene_variante'],laeufe:[fall,{...fall,fall:'ohne_zip',ergebniszip:false}]}]};
 };
 vm.runInNewContext(html.slice(anfang,ende),{
  $:id=>{assert.equal(id,'meinearbeit');return knopf},
  document:{body,getElementById:()=>null,createElement:tag=>new Element(tag)},
  api,STANDORTE:[],KCProfil:{aktuell:()=>({}),recht:()=>lesenUndExportieren}
 });
 await knopf.onclick();
 assert.equal(body.children[0].offen,true);
 const elemente=body.alle();
 if(alterServer){
  assert(elemente.some(e=>e.textContent==='Die Arbeitsübersicht ist auf diesem Webserver noch nicht verfügbar.'));
  return;
 }
 assert(elemente.some(e=>e.textContent==='eigene_variante'));
 assert.equal(elemente.some(e=>e.textContent==='Zum Szenarioimport'),lesenUndExportieren);
 assert.equal(elemente.some(e=>e.textContent==='JSON exportieren'),lesenUndExportieren);
 assert.deepEqual(elemente.filter(e=>e.href).map(e=>e.href),
  lesenUndExportieren?['/api/lieferung/ergebnisse?fall=kc_eigen_ist_1']:[]);
}

(async()=>{
 await meineArbeit(true);await meineArbeit(false);await meineArbeit(true,true);
 console.log('Meine Arbeit: API-Verfügbarkeit, Rechte und vorhandene ZIP-Archive geprüft.');
 const aufrufe=[],ziele=[];
 global.fetch=async(url,optionen)=>{aufrufe.push([url,optionen.method]);return {ok:true}};
 global.location={assign:ziel=>ziele.push(ziel)};
 await P.abmelden();
 assert.deepEqual(aufrufe,[['/api/abmelden','POST']]);
 assert.deepEqual(ziele,['/anmelden']);
 assert.equal(P.zugangLoeschen,undefined,'Selbstlöschung entfiel mit Schritt C');
 global.fetch=async()=>({ok:false});
 await assert.rejects(()=>P.abmelden());
 assert.equal(ziele.length,1,'Bei Fehler keine Weiterleitung als vermeintlich abgemeldet');
 console.log('Profil-UI: Abmelden geprüft.');
 const originalIntervall=global.setInterval,abrufe=[];let kontakt;
 try{
  P._setzen({besuch:'abgelaufen',revision:'gleich',admin:false});
  global.MutationObserver=class{observe(){}};global.document={body:{}};
  global.setInterval=fn=>{kontakt=fn};
  global.fetch=async(url,opt)=>{abrufe.push(url+' '+opt.headers['X-KC-Besuch']);return {ok:true,json:async()=>({besuch:'neu',revision:'gleich',admin:false})}};
  global.location.reload=()=>{throw Error('Besuchswechsel darf keinen Reload auslösen')};
  P.beobachten();await kontakt();await kontakt();
  assert.deepEqual(abrufe,['/api/profil abgelaufen','/api/profil neu']);
 }finally{global.setInterval=originalIntervall}
 console.log('Profil-UI: Erneuerte Besuchskennung ohne neuen Timer übernommen.');
})().catch(e=>{console.error(e);process.exitCode=1});

{
 const js=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/profile.js'),'utf8');
 const sichtbarkeit=js.slice(js.indexOf(' function sichtbarkeit(){'),js.indexOf(' function anwenden(){'));
 const elemente=new Map();
 function elem(id){
  if(!elemente.has(id)){
   const klassen=new Set();
   elemente.set(id,{klassen,hidden:false,disabled:false,options:[],selectedOptions:[],children:[],style:{},closest:()=>null});
  }
  return elemente.get(id);
 }
 const rechte=new Set(['szenarien_bearbeiten','importieren','exportieren']);
 const c={elem,stand:{szenarioschutz:1,konto:true,profil:{darstellung:{wechsel:true}}},
  recht:r=>rechte.has(r),weg:(e,an)=>{if(e){if(an)e.klassen.add('profil-weg');else e.klassen.delete('profil-weg')}},
  document:{querySelectorAll:()=>[]},aktiv:()=>true,auswahl:()=>true,hatLernpfad:()=>false,stufen:()=>['einfach','unterricht']};
 vm.createContext(c);vm.runInContext(sichtbarkeit,c);
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 assert.match(html,/<div id="szneueinstellungen" hidden>/);
 const angelegt=()=>!elem('szneueinstellungen').hidden&&!elem('szneu').klassen.has('profil-weg');
 const bereich=auswahl=>{elem('standort').selectedOptions=[{dataset:{bereich:auswahl}}];c.sichtbarkeit()};
 c.sichtbarkeit();
 assert.equal(angelegt(),false,'Das geladene Profil allein schaltet das Formular noch nicht sichtbar');
 bereich('mitglied');
 // Schritt 4 (creu 26.12.2026): Mitglieder legen eigene Varianten an; Import bleibt bei der Projektleitung
 assert.equal(angelegt(),true);
 assert.equal(elem('szimport').klassen.has('profil-weg'),true);
 assert.equal(elem('szloeschen').klassen.has('profil-weg'),false);
 assert.equal(elem('szzuweisungshinweis').hidden,false);
 assert.equal(elem('szbeschreiben').klassen.has('profil-weg'),false);
 assert.equal(elem('szexport').klassen.has('profil-weg'),false);
 bereich('leitung');
 assert.equal(angelegt(),true);
 assert.equal(elem('szversionskopie').hidden,false);
 assert.equal(elem('szzuweisungshinweis').hidden,true);
 elem('szversionenladen').disabled=true;
 bereich('leitung');
 assert.equal(angelegt(),true);
 assert.equal(elem('szversionskopie').hidden,true);
 rechte.delete('szenarien_bearbeiten');
 bereich('leitung');
 assert.equal(angelegt(),false);
 assert.equal(elem('szneueinstellungen').hidden,false,'Name, Typ und Tags bleiben für den erlaubten Import sichtbar');
 bereich('mitglied');
 assert.equal(elem('szneueinstellungen').hidden,true,'Mitglied ohne szenarien_bearbeiten: kein Anlegen, kein Import');
 console.log('Szenario-UI: Anlegen und Versionskopie in geleiteten Projekten und als Mitglied geprüft.');
}
