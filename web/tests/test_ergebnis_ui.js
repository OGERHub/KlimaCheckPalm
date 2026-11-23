/* Regressionen: Statusabfragen lesen keine Ergebnisfelder; aktive Wechsel laden weiter. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function abschnitt(von,bis){const a=html.indexOf(von),b=html.indexOf(bis,a);assert(a>=0&&b>a);return html.slice(a,b)}
function zeile(von){const a=html.indexOf(von);assert(a>=0);return html.slice(a,html.indexOf('\n',a))}
function umgebung(aktiv='C'){
 const elemente=new Map(),timer=new Map(),zaehler={status:0,daten:0,meta:0,sv:0,vg:0,einzeln:0};let id=0;
 const $=k=>{if(!elemente.has(k))elemente.set(k,{value:k==='efall'?'A':k==='evergleich'?'B':k==='ansicht'?'material':'',max:'0',innerHTML:'',textContent:'',disabled:false,querySelectorAll:()=>[]});return elemente.get(k)};
 const liste=['A','B','C'].map(fall=>({fall,szenario_name:'ist',status:{zustand:fall===aktiv?'laeuft':'fertig'},h_max_m:19,les_ortszeit:[11,18]}));
 const m={groessen:{utci:'UTCI'},zeiten:{xy:[0,3600,7200]}};
 const c={$,besc:x=>String(x),KCProfil:{aktuell:()=>({admin:false})},Z:{standort:'hof',h_max_alle_szenarien:19},rezeptAuswahlAktualisieren:()=>{},rezeptProjekt:'hof',rezeptAnzeigen:()=>{},rezepteLaden:async()=>{},faelle:[],belegt:[],logFall:null,metaCache:{A:m,B:m},hashZeit:null,verlinkterFall:null,REITER:'simulationen',vgAktiv:true,
  fallWegeEinrichten:()=>{},document:{body:{classList:{toggle:()=>{}}},querySelectorAll:()=>[]},
  api:async p=>{if(p.startsWith('/api/faelle')){zaehler.status++;if(c.fehler)throw Error('Testausfall');return liste}return {laeufe:[]}},
  anpassungMarke:()=>'',laufText:()=>'',hashAnwenden:()=>{},hashSchreiben:()=>{},ergebnisLeer:()=>{},meldung:()=>{},logLaden:()=>{},
  ergebnisseLaden:async()=>{zaehler.daten++},
  meta:async(f,neu)=>{zaehler.meta++;c.metaCache[f]=m;return m},
  zeitAchse:m=>m.zeiten.xy,zeitText:()=>{},standardIndex:()=>1,vgListen:()=>{},svListen:()=>{},reiheLaden:()=>{},
  svZeigen:()=>zaehler.sv++,vgZeigen:()=>zaehler.vg++,alleNeu:()=>zaehler.einzeln++,einzelZusatzLaden:()=>{},einzelAuftrag:0,zeichnen:()=>{},
  KCSchnitte:undefined, // Bereits laufender Server ohne die neue Modulroute bleibt bedienbar.
  setTimeout:(fn,ms)=>{timer.set(++id,{fn,ms});return id},clearTimeout:n=>timer.delete(n)};
 vm.createContext(c);
 vm.runInContext(abschnitt('const ZUSTAND=','// ---------- Batch ----------'),c);
 vm.runInContext(abschnitt('function zeitAchseSetzen(','async function ergebnisseLaden('),c);
 return {c,$,timer,zaehler,m};
}
async function testen(){
 {
  const en=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/en.json'),'utf8'));
  let sprache='en';const anfragen=[];
  const c={URLSearchParams,metaCache:{},KATALOG:{gruppen:['Luft'],gruppen_titel:{Luft:'Air'},groessen:{wind:{gruppe:'Luft',erklaerung:en['quantity.wind.explanation']}}},
   besc:String,KCSprache:{sprache:()=>sprache,t:(k,p={})=>(en[k]||k).replace(/\{(\w+)\}/g,(m,n)=>p[n]??m)},
   api:async p=>{anfragen.push(p);return{groessen:{wind:'Wind (m/s)','roh|xy|unbekannt|0':'unbekannt'}}}};
  vm.createContext(c);
  vm.runInContext(abschnitt('function sprachPfad(','function groesseFuer('),c);
  vm.runInContext(abschnitt('function katalogEintrag(','function perzentil('),c);
  const m=await c.meta('f');
  assert.equal(anfragen[0],'/api/ergebnis/meta?fall=f&sprache=en');
  assert.equal(c.sprachPfad('/api/groessen'),'/api/groessen?sprache=en');
  const optionen=c.groessenGruppen(Object.entries(m.groessen),'erg:');
  assert(optionen.includes('label="Results · Air"'));
  assert(optionen.includes('label="Results · Raw output"'));
  assert(optionen.includes('value="erg:wind" title="'+en['quantity.wind.explanation']+'"'));
  sprache='de';
  await c.meta('f',true);
  assert.equal(anfragen[1],'/api/ergebnis/meta?fall=f');
 }
 {
  const {c,$}=umgebung();c.verlinkterFall='alter_test';const bestand={fall:'alter_test',szenario_name:'test',status:{zustand:'fertig'},les_ortszeit:[9,18]};
  c.api=async p=>p==='/api/faelle'?[bestand]:p.startsWith('/api/faelle?')?[]:{laeufe:[]};
  await c.faelleLaden(false);assert($('efall').innerHTML.includes('alter_test'),'Altfall-Direktlink fehlt in Ergebnissen');
  await c.faelleLaden(false);assert($('efall').innerHTML.includes('alter_test'),'Altfall verschwindet bei Statusaktualisierung');
 }
 {
  const {c,$,timer}=umgebung();
  const liste=[['neu','gebaut'],['wartend','wartet']].map(([fall,zustand])=>({fall,status:{zustand},szenario_name:'ist',h_max_m:19,les_ortszeit:[11,18]}));
  c.api=async p=>p.startsWith('/api/faelle')?liste:{laeufe:['bestehender_lauf']};
  await c.faelleLaden(false);
  assert($('faelle').innerHTML.includes('data-start="neu"'),'Ein anderer Lauf darf die Startanfrage nicht pauschal sperren');
  assert(!$('faelle').innerHTML.includes('data-loeschen="wartend"'),'Wartende Fälle bleiben geschützt');
  assert($('faelle').innerHTML.includes('wartet auf Kerne / Arbeitsspeicher'));
  assert($('belegt').textContent.includes('Arbeitsspeicher'));
  assert.equal(timer.size,1,'Auch ausschließlich wartende Fälle müssen weiter abgefragt werden');
 }
 {
  const werte={},ereignisse={},ablage=new Map([['kc_spalten',JSON.stringify({bl:320,bm:370})]]);
  const haupt={style:{setProperty:(k,v)=>werte[k]=v,removeProperty:k=>delete werte[k]}};
  const L={getBoundingClientRect:()=>({width:parseFloat(werte['--bl'])||320})},M={getBoundingClientRect:()=>({width:parseFloat(werte['--bm'])||370})};
  const trenner=['1','2'].map(t=>({dataset:{t},classList:{add:()=>{},remove:()=>{}},setPointerCapture:()=>{},addEventListener:(k,f)=>ereignisse[t+k]=f}));
  const c={document:{querySelector:s=>s==='main'?haupt:s==='.links'?L:M,querySelectorAll:()=>trenner},
   localStorage:{getItem:k=>ablage.get(k),setItem:(k,v)=>ablage.set(k,v),removeItem:k=>ablage.delete(k)},KK:[],reiheZeichnen:()=>{}};
  vm.createContext(c);vm.runInContext(abschnitt("(()=>{const m=document.querySelector('main'),L=",'// ---------- Rechnen ----------'),c);
  assert.equal(werte['--bm'],'370px','Gespeicherte Steuerungsbreite bleibt am Bereich');
  ereignisse['1pointerdown']({clientX:320,pointerId:1});ereignisse['1pointermove']({clientX:370});
  assert.equal(werte['--bl'],'370px');ereignisse['1pointerup']();
  ereignisse['2pointerdown']({clientX:1200,pointerId:2});ereignisse['2pointermove']({clientX:1150});
  assert.equal(werte['--bm'],'420px','Rechte Steuerung wird beim Ziehen nach links breiter');ereignisse['2pointerup']();
  assert.equal(JSON.parse(ablage.get('kc_spalten')).bm,420);
  ereignisse['2dblclick']();assert.equal(werte['--bm'],undefined);assert.equal(ablage.has('kc_spalten'),false);
 }
 {
  const c={};vm.createContext(c);vm.runInContext(abschnitt('function vergleichsgroesse(','async function fehltImVergleich('),c);
  const m={groessen:{utci:'UTCI',bio_mrt:'MRT'},entsprechungen:{utci_av:'utci',bio_mrt_av:'bio_mrt',bio_perct:null}};
  assert.equal(c.vergleichsgroesse(m,'utci_av'),'utci');assert.equal(c.vergleichsgroesse(m,'bio_mrt_av'),'bio_mrt');
  assert.equal(c.vergleichsgroesse(m,'bio_perct'),null);assert.equal(c.vergleichsgroesse(m,'bio_utci_av'),null);
  assert.equal(c.vergleichsgroesse({groessen:m.groessen},'utci_av'),null,'Frontend erfindet keine eigene Mittelwertzuordnung');
 }
 {
  const katalog=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/groessen.json'),'utf8'));
  let mittel=true,gruppen=['Komfort','Strahlung','Oberfläche','Luft','Energiebilanz'];
  const c={KATALOG:katalog,$:()=>({checked:mittel}),sichtbareGroessen:m=>Object.entries(m.groessen),
   katalogEintrag:g=>katalog.groessen[g],document:{querySelectorAll:()=>gruppen.map(value=>({value}))}};
  vm.createContext(c);vm.runInContext(abschnitt('function svGroessen(','const quant='),c);
  const m={groessen:{wind:'Wind',rad_net:'Bilanz',ta2m:'Luft',tsurf:'Oberfläche',bio_mrt:'Strahlung',bio_mrt_av:'Strahlung Mittel',bio_perct:'PT',utci:'UTCI',utci_av:'UTCI Mittel'}};
  const erwartet=['bio_perct','utci_av','bio_mrt_av','tsurf','wind','ta2m','rad_net'];
  assert.deepEqual(Array.from(c.svGroessen(m)),erwartet,'Karten folgen den Gruppen, innerhalb der Gruppe bleibt die bisherige Reihenfolge');
  assert.deepEqual(Array.from(c.svGroessen(m,'ezgruppen')),erwartet,'Zusatzkarten verwenden dieselbe Gruppenreihenfolge');
  mittel=false;
  assert.deepEqual(Array.from(c.svGroessen(m)),['bio_perct','utci','bio_mrt','tsurf','wind','ta2m','rad_net'],'Sortieren verändert die Momentanwertauswahl nicht');
  gruppen=['Strahlung','Oberfläche'];
  assert.deepEqual(Array.from(c.svGroessen(m)),['bio_mrt','tsurf'],'Abgewählte Gruppen bleiben ausgeschlossen');
 }
 {
  const c={};vm.createContext(c);vm.runInContext(abschnitt('function vergleichbarkeit(','function svListen('),c);
  const a={szenario_name:'ist',modus:'les',antrieb_name:'heisser_tag',antrieb:{wind:2},h_max_m:19};
  const b={...a,szenario_name:'entsiegelung'};
  assert.equal(c.vergleichbarkeit(a,b),'','Maßnahmenname allein ist kein Unterschied der Rechenbedingungen');
  assert.match(c.vergleichbarkeit(a,{...b,modus:'oberflaeche'}),/Verschiedener Modus/);
  assert.match(c.vergleichbarkeit(a,{...b,antrieb_name:'messreihe'}),/Verschiedenes Wetter/);
  assert.match(c.vergleichbarkeit(a,{...b,antrieb:{wind:3}}),/Verschiedenes Wetter/);
  assert.match(c.vergleichbarkeit(a,{...b,h_max_m:20}),/Verschiedenes Gitter/);
 }
 {
  const {c,timer,zaehler}=umgebung();
  await c.faelleLaden();assert.equal(zaehler.daten,1,'Erster expliziter Aufruf lädt die Ansicht');
  for(let i=0;i<3;i++){assert.equal(timer.size,1);const [id,t]=timer.entries().next().value;timer.delete(id);assert.equal(t.ms,15000);await t.fn()}
  assert.equal(zaehler.status,4);assert.equal(zaehler.daten,1,'Status-Timer darf keine Vergleichsdaten laden');
  assert.equal(zaehler.meta,0,'Anderer laufender Fall erfordert kein Nachlesen fertiger A/B-Metadaten');
  await Promise.all([c.faelleLaden(false),c.faelleLaden(false)]);
  assert.equal(zaehler.status,5,'Gleichzeitige Statusabfragen werden zusammengefasst');assert.equal(timer.size,1,'Nur ein Folgetimer');
 }
 {
  const {c,zaehler}=umgebung('B');
  await c.faelleLaden(false);
  assert.equal(zaehler.daten,0);assert.equal(zaehler.meta,0);
  assert.equal(c.metaCache.B,undefined,'Laufenden Vergleichspartner beim nächsten aktiven Wechsel frisch lesen');
  assert.notEqual(c.metaCache.A,undefined,'Fertiger angezeigter Fall bleibt im Cache');
 }
 {
  const {c,$,zaehler}=umgebung('A');
  await c.faelleLaden();$('ezeit').max='1';$('ezeit').value='1';await c.faelleLaden(false);
  assert.equal(zaehler.meta,1,'Neue Ausgabezeitpunkte des gewählten laufenden Falls abfragen');
  assert.equal(zaehler.daten,1,'Auch der gewählte laufende Fall darf nicht automatisch neue Karten laden');
  assert.equal(+$('ezeit').max,2);assert.equal(+$('ezeit').value,1,'Status verschiebt die gewählte Uhrzeit nicht');
  const tabelle=$('faelle').innerHTML,auswahl=$('efall').innerHTML;
  c.fehler=true;await c.faelleLaden(false);
  assert.equal($('faelle').innerHTML,tabelle);assert.equal($('efall').innerHTML,auswahl);assert.equal($('efall').value,'A');
 }
 {
  const {c,zaehler}=umgebung('A');let release,gestartet;
  const wartet=new Promise(r=>{gestartet=r});
  c.meta=()=>{gestartet();return new Promise(r=>{release=()=>r({zeiten:{xy:[0]}})})};
  const status=c.faelleLaden(false);await wartet;
  const aktiv=c.faelleLaden(true);release();await Promise.all([status,aktiv]);
  assert.equal(zaehler.status,1);assert.equal(zaehler.daten,1,'Aktiver Wechsel während Statusabfrage darf nicht verloren gehen');
 }
 {
  const {c,$,zaehler}=umgebung();let ziel;
  c.laden=sz=>{ziel=sz};
  vm.runInContext(zeile("$('standort').onchange="),c);$('standort').onchange();assert.equal(ziel,'ist');
  vm.runInContext(zeile("$('szenario').onchange="),c);$('szenario').value='plan';$('szenario').onchange();assert.equal(ziel,'plan');
  vm.runInContext(abschnitt("$('efall').onchange=",'// ---------- Varianten gegen Basis ----------'),c);
  $('efall').onchange();$('emittel').onchange();$('ezeit').onchange();assert.equal(zaehler.daten,3);
  c.ergebnisseNeuLaden=()=>{};
  vm.runInContext(zeile("$('svb').onchange="),c);$('svb').onchange();$('svgruppen').onchange();assert.equal(zaehler.sv,2);
  vm.runInContext(zeile("$('vgzeigen').onclick="),c);$('vgbasis').onchange();assert.equal(zaehler.vg,1);
  vm.runInContext(abschnitt('function reiterSetzen(','// Vergleichsfall für Tagesgang:'),c);
  c.reiterSetzen('simulationen');c.reiterSetzen('massnahmen');c.reiterSetzen('einzeln');
  assert.equal(zaehler.sv,3);assert.equal(zaehler.vg,2);assert.equal(zaehler.einzeln,1,'Reiterwechsel lädt weiterhin automatisch');
 }
 {
  const {c,$,zaehler}=umgebung();c.reiheSchluessel='alte-zeitreihe';
  $('svb').value='B';$('vgbasis').value='B';
  let fertig;c.ergebnisseLaden=async()=>{zaehler.daten++;return new Promise(r=>{fertig=r})};
  vm.runInContext(abschnitt('let ergebnisLadung=','function fallText('),c);
  const a=c.ergebnisseNeuLaden(),b=c.ergebnisseNeuLaden();
  assert.strictEqual(a,b);assert.equal(zaehler.daten,1);assert.equal(c.metaCache.A,undefined);assert.equal(c.metaCache.B,undefined);
  assert.equal(c.reiheSchluessel,'');assert.equal($('ergebnisneu').disabled,true);
  fertig();await a;assert.equal($('ergebnisneu').disabled,false);assert.equal($('svladen').disabled,false);
 }
 console.log('Ergebnis-UI: Status ohne Datenreload, ein Timer, Fehlererhalt, aktive Wechsel und manuelles Aktualisieren geprüft.');
}
testen().catch(e=>{console.error(e);process.exitCode=1});
