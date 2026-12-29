/* Regressionen: Statusabfragen lesen keine Ergebnisfelder; aktive Wechsel laden weiter. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),{execFileSync}=require('node:child_process');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function abschnitt(von,bis){const a=html.indexOf(von),b=html.indexOf(bis,a);assert(a>=0&&b>a);return html.slice(a,b)}
function zeile(von){const a=html.indexOf(von);assert(a>=0);return html.slice(a,html.indexOf('\n',a))}
function umgebung(aktiv='C'){
 const elemente=new Map(),timer=new Map(),zaehler={status:0,daten:0,meta:0,sv:0,vg:0,einzeln:0};let id=0;
 const $=k=>{if(!elemente.has(k))elemente.set(k,{value:k==='efall'?'A':k==='evergleich'?'B':k==='ansicht'?'material':'',max:'0',innerHTML:'',textContent:'',disabled:false,querySelectorAll:()=>[]});return elemente.get(k)};
 const liste=['A','B','C'].map(fall=>({fall,szenario_name:'ist',status:{zustand:fall===aktiv?'laeuft':'fertig'},h_max_m:19,les_ortszeit:[11,18]}));
 const m={groessen:{utci:'UTCI'},zeiten:{xy:[0,3600,7200]}};
 const c={$,URLSearchParams,besc:x=>String(x),KCProfil:{aktuell:()=>({admin:false})},Z:{standort:'hof',h_max_alle_szenarien:19},fallFormularEinhaengen:async()=>{},rezeptProjekt:'hof',rezeptAnzeigen:()=>{},rezepteLaden:async()=>{},faelle:[],belegt:[],logFall:null,metaCache:{A:m,B:m},hashZeit:null,verlinkterFall:null,REITER:'simulationen',vgAktiv:true,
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
 vm.runInContext(abschnitt('function sprachPfad(','async function meta('),c);
 vm.runInContext(abschnitt('function seitentext(','const gruppenTitel='),c);
 vm.runInContext(abschnitt('const ZUSTAND=','// ---------- Batch ----------'),c);
 vm.runInContext(abschnitt('function tagText(','function fallText('),c);   // Tag hinter dem Wetter (28.12.2026)
 vm.runInContext(abschnitt('function zeitAchseSetzen(','async function ergebnisseLaden('),c);
 return {c,$,timer,zaehler,m};
}
async function testen(){
 {
  const felder={efall:{value:'basis'},svb:{value:'szenario'},svbericht:{disabled:false}};
  const anfragen=[],meldungen=[],fenster={location:{},close(){this.geschlossen=true}};
  let darfErzeugen=true,berichtVorhanden=true;
  const c={$:id=>felder[id],URLSearchParams,KCSprache:{sprache:()=> 'en'},
   seitentext:(k,text)=>text,meldung:text=>meldungen.push(text),window:{open:()=>fenster},
   fetch:async (url,optionen)=>{
    anfragen.push({url,optionen});
    if(optionen?.method==='POST')return {ok:darfErzeugen,status:darfErzeugen?200:403};
    return {ok:berichtVorhanden,json:async()=>({message:{text:'No comparison report is available yet.'}})};
   }};
  vm.createContext(c);
  vm.runInContext(abschnitt('function sprachPfad(','async function meta('),c);
  vm.runInContext(abschnitt("$('svbericht').onclick=",'// Auswahllisten:'),c);
  const api='/api/lauf/vergleichsbericht';
  const ziel=api+'?fall=basis&vergleich=szenario&sprache=en';
  await felder.svbericht.onclick();
  assert.equal(anfragen[0].url,api+'?sprache=en');
  assert.deepEqual(JSON.parse(anfragen[0].optionen.body),{fall:'basis',vergleich:'szenario'});
  assert.equal(fenster.location.href,ziel);
  assert.equal(anfragen.length,1);

  darfErzeugen=false;
  fenster.location.href='';
  await felder.svbericht.onclick();
  assert.equal(anfragen.at(-1).url,ziel+'&datei=sha256');
  assert.equal(fenster.location.href,ziel);

  berichtVorhanden=false;
  await felder.svbericht.onclick();
  assert.equal(meldungen.at(-1),'No comparison report is available yet.');
  assert.equal(fenster.geschlossen,true);
  assert.equal(felder.svbericht.disabled,false);
 }
 {
  const requested=[],events={},saved=new Map([['kc_sprache2','zz']]);
  const element=(textContent,attribute)=>{
   const attr=new Map(Object.entries(attribute));
   return {textContent,hasAttribute:k=>attr.has(k),getAttribute:k=>attr.get(k)??null,setAttribute:(k,v)=>attr.set(k,v)};
  };
  const text=element('Anmelden',{'data-i18n':'ui.login.submit'});
  const intro=locale=>JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n',locale+'.json'),'utf8'))['ui.login.intro'];
  const einleitung=element(intro('de'),{'data-i18n':'ui.login.intro'});
  const input={...element('',{placeholder:'Kennung','data-i18n-placeholder':'ui.login.username'}),value:'Test'};
  let anmeldung=true;
  const document={readyState:'loading',documentElement:{},getElementById:()=>({hasAttribute:k=>anmeldung&&k==='data-sprachwahl-browser'}),
   addEventListener:(name,fn)=>(events[name]??=[]).push(fn),
   dispatchEvent:e=>events[e.type].forEach(fn=>fn(e)),
   querySelectorAll:q=>q==='[data-i18n]'?[text,einleitung]:q==='[data-i18n-placeholder]'?[input]:[],
   createElement:()=>({options:[],setAttribute(){},append(o){this.options.push(o)}})};
  const sprachen={de:'Deutsch',en:'English','pt-BR':'Português'};
  const de={'ui.login.submit':'Anmelden','ui.login.username':'Kennung','ui.login.intro':intro('de')};
  const c={document,navigator:{languages:['en-GB','de-DE']},
   localStorage:{getItem:k=>saved.get(k),setItem:(k,v)=>saved.set(k,v)},URLSearchParams,
   Option:class {constructor(text,value){Object.assign(this,{text,value})}},
   CustomEvent:class {constructor(type,init){Object.assign(this,{type,...init})}},
   fetch:async p=>{requested.push(p);const sprache=p.split('/').at(-1);if(!sprachen[sprache])return {status:404,ok:false};
    const texte=sprache==='pt-BR'?{...de,'ui.login.submit':'Entrar','ui.login.username':'Usuário'}
     :sprache==='en'?{...de,'ui.login.intro':intro('en')}:de;
    return {ok:true,json:async()=>({sprache,sprachen,texte})}}};
  vm.createContext(c);
  vm.runInContext(fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/sprache.js'),'utf8'),c);
  vm.runInContext(abschnitt('function sprachPfad(','async function meta('),c);
  assert.equal(await c.KCSprache.bereitstellen(),'de');
  assert.deepEqual(requested,['/api/sprache/zz','/api/sprache/de']);
  const select=c.KCSprache.auswahl();assert.deepEqual(select.options.map(o=>o.value),['de','en','pt-BR']);
  select.value='pt-BR';await select.onchange();
  assert.equal(document.documentElement.lang,'pt-BR');assert.match(document.cookie,/^kc_sprache2=pt-BR;/);
  assert.equal(saved.get('kc_sprache2'),'pt-BR');assert.equal(c.sprachPfad('/api/parameter'),'/api/parameter?sprache=pt-BR');
  assert.equal(text.textContent,'Entrar');assert.equal(input.getAttribute('placeholder'),'Usuário');assert.equal(input.value,'Test');
  assert.equal(await c.KCSprache.laden(),'pt-BR','gespeicherte Sprachwahl hat Vorrang');
  saved.clear();c.navigator.languages=['fr-FR','en-GB','de-DE'];
  assert.equal(await c.KCSprache.laden(),'en');
  c.KCSprache.anwenden();assert.equal(einleitung.textContent,intro('en'));
  saved.clear();c.navigator.languages=['de-CH','en-US'];
  assert.equal(await c.KCSprache.laden(),'de');
  saved.clear();c.navigator.languages=['fr-FR'];
  assert.equal(await c.KCSprache.laden(),'de');
  saved.clear();anmeldung=false;c.navigator.languages=['en-GB'];
  assert.equal(await c.KCSprache.laden(),'en','Browsersprache gilt ohne aktive Wahl auf jeder Seite (13.12.2026)');
 }
 {
  const catalog=locale=>JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n',locale+'.json'),'utf8'));
  let texte=catalog('de');
  const c={besc:String,KATALOG:null,$:()=>({value:'daten'}),diffAn:()=>false,
   KCSprache:{t:(k,p={})=>(texte[k]||k).replace(/\{(\w+)\}/g,(m,n)=>p[n]??m)}};
  vm.createContext(c);
  vm.runInContext(zeile('const UTCI_KLASSEN='),c);
  vm.runInContext(zeile('const istRohausgabe='),c);
  vm.runInContext(abschnitt('function farbe(','// Messpunkte als feines Fadenkreuz'),c);
  const g={fillRect(){}};
  const feld={g:'utci',titel:'UTCI (°C)',feld:[[25,26,32,38,46]]};
  assert.match(c.malFeld(g,feld,1).leg,/keine 20 %.*mäßig 20 %.*Mittel 33.4 °C/);
  texte=catalog('en');
  assert.match(c.malFeld(g,feld,1).leg,/no heat stress 20 %.*moderate heat stress 20 %.*extreme heat stress 20 %.*Mean 33.4 °C/);
  assert.match(c.malFeld(g,{...feld,feld:[[null]]},1).leg,/No values/);
 }
 {
  const en=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/en.json'),'utf8'));
  // Belagswerte wie GET /api/materialwerte: aus der Materialdatenbank (materialbestand.oberflaechen)
  const M=JSON.parse(execFileSync('python3',['-c','import json,sys;sys.path.insert(0,"core");from klimacheck_core import materialbestand as m;from klimacheck_core.standort import lade_katalog;print(json.dumps(m.oberflaechen(lade_katalog())))'],{cwd:path.join(__dirname,'../..'),encoding:'utf8'}));
  const optionen=[{value:'maßnahme',dataset:{i18nLabel:'ui.scenario.type_option.intervention'}}];
  const felder={sztyp:{value:'maßnahme',defaultValue:'maßnahme'},sztypen:{options:optionen},sztags:{value:'Eigener Tag, Versuch'}};
  const c={besc:String,MWERTE:M,K:{materialien:[]},Z:null,$:id=>felder[id],KCProfil:{aktuell:()=>({szenarioschutz:1})},
   KCSprache:{sprache:()=> 'en',t:(k,p={})=>(en[k]||k).replace(/\{(\w+)\}/g,(m,n)=>p[n]??m)}};
  vm.createContext(c);
  vm.runInContext(abschnitt('function seitentext(','const gruppenTitel='),c);
  assert.equal(c.seitentext('unbekannt','Zeit {time}',{time:0}),'Zeit 0');
  vm.runInContext(abschnitt('function szenarioTypenAnzeigen()',"$('szneu').onclick="),c);
  vm.runInContext(abschnitt('function materialEintrag(','function materialOptionen('),c);
  vm.runInContext(abschnitt('const materialname=','function erklaeren('),c);
  vm.runInContext(abschnitt('function farbe(','function divfarbe('),c);
  c.szenarioTypenAnzeigen();
  assert.equal(felder.sztyp.value,'intervention');
  assert.equal(c.szenarioKennzeichnung().typ,'maßnahme');
  assert.deepEqual(Array.from(c.szenarioKennzeichnung().tags),['Eigener Tag','Versuch']);
  assert.match(c.belagText(M.materialien.pflaster),/Thermal conductivity of the top layer: .* W\/\(m·K\)/);
  assert.match(c.belagGrafik('pflaster'),/PALM layers: thermal conductivity/);
  assert.match(c.belagGrafik('rasen'),/Field capacity \(moist\)/);
 }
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
  c.KCProfil={groesse:()=>true};c.document={body:{classList:{contains:()=>true}}};
  vm.runInContext(zeile('const istRohausgabe=')+zeile('const sichtbareGroessen='),c);
  const optionen=vm.runInContext("groessenGruppen(sichtbareGroessen(metaCache.f),'erg:')",c);
  assert(optionen.includes('label="Results · Air"'));
  assert(!optionen.includes('roh|'));
  assert(optionen.includes('value="erg:wind" title="'+en['quantity.wind.explanation']+'"'));
  sprache='de';
  await c.meta('f',true);
  assert.equal(anfragen[1],'/api/ergebnis/meta?fall=f');
 }
 {
  const panel=()=>({open:false,children:[],appendChild(e){this.children.push(e)},
   replaceChildren(){this.children=[]},lastElementChild:{appendChild(){},textContent:''},querySelector(){return null}});
  const felder={ezkarten:panel(),emittel:{checked:true},efall:{value:'A'},ezeit:{value:'1'},
   rohfelder:panel(),rohkarte:panel(),rohauswahl:{value:''},rohhinweis:{}},anfragen=[];
  const katalog={gruppen:['Luft','Energiebilanz'],groessen:{wind:{gruppe:'Luft'},wind_av:{gruppe:'Luft'},shf:{gruppe:'Energiebilanz'}}};
  const roh='roh|xy|unbekannt|0';
  const geraete={wind:'Wind',wind_av:'Wind, Mittel',shf:'Wärmestrom',utci:'UTCI',[roh]:'PALM'};
  let erweitert=false,luftErlaubt=true,rohErlaubt=true;
  const meta={groessen:geraete,experte:[roh],zeiten:{xy:[1800]},art:{[roh]:'xy'}};
  const c={$:k=>felder[k],besc:String,KK:['utci'],REITER:'einzeln',KATALOG:katalog,
   document:{createElement:panel,body:{classList:{contains:()=>erweitert}}},
   KCProfil:{groesse:g=>g===roh?rohErlaubt:luftErlaubt||!g.startsWith('wind')},
   metaCache:{A:meta,B:meta},zeitAchse:()=>[0,1800,3600],
   groesseFuer:k=>k,einzelZusatzKarte:()=>{},grossAuswahlSetzen:()=>{},tabelleFelder:new Map(),tabelleAuftrag:0,feldHolen:async(f,g,i,index)=>{
    anfragen.push(index===undefined?[f,g]:[f,g,index]);return {feld:[[1]]}}};
  vm.createContext(c);
  vm.runInContext(zeile('const istRohausgabe=')+zeile('const sichtbareGroessen='),c);
  vm.runInContext(abschnitt('function katalogEintrag(','function perzentil('),c);
  vm.runInContext(abschnitt('let einzelAuftrag=','function einzelZusatzKarte('),c);
  const gruppen=()=>felder.ezkarten.children;
  await c.einzelZusatzLaden();
  assert.match(gruppen()[0].innerHTML,/<summary>Luft<\/summary>/);
  assert.match(gruppen()[1].innerHTML,/<summary>Energiebilanz<\/summary>/);
  assert.equal(gruppen().length,2,'Standardgruppen enthalten Originalfelder');
  assert(!felder.rohfelder.hidden&&!felder.rohfelder.open,'Originalfelder sind im einfachen Modus separat und geschlossen');
  assert(felder.rohauswahl.innerHTML.includes(roh));
  assert(gruppen().every(g=>!g.open));
  assert.deepEqual(anfragen,[],'Geschlossene Gruppen fragen keine Felder ab');
  gruppen()[0].open=true;await gruppen()[0].ontoggle();
  assert.deepEqual(anfragen,[['A','wind_av']],'Nur die geöffnete Gruppe und nur den gewählten Zeitbezug laden');
  felder.efall.value='B';felder.emittel.checked=false;
  await c.einzelZusatzLaden();
  assert(gruppen()[0].open,'Gruppe nach Laufwechsel geschlossen');
  assert.deepEqual(anfragen,[['A','wind_av'],['B','wind']]);
  gruppen()[0].open=false;await gruppen()[0].ontoggle();
  await c.einzelZusatzLaden();
  assert.equal(anfragen.length,2,'Geschlossene Gruppe bei Aktualisierung erneut geladen');
  felder.rohfelder.open=true;await felder.rohfelder.ontoggle();
  assert.equal(anfragen.length,2,'Öffnen der Box ohne Auswahl hat ein Feld geladen');
  felder.rohauswahl.value=roh;await felder.rohauswahl.onchange();
  assert.deepEqual(anfragen.at(-1),['B',roh,0],'Originalfeld muss zur Uhrzeit und mit dem Index seiner Ausgabedatei geladen werden');
  felder.ezeit.value='2';await c.einzelZusatzLaden();
  assert.equal(anfragen.length,3,'Originalfeld ohne Ausgabe zur gewählten Uhrzeit geladen');
  assert(!felder.rohhinweis.hidden);
  luftErlaubt=false;rohErlaubt=false;erweitert=true;c.KATALOG=null;await c.einzelZusatzLaden();
  assert(felder.rohfelder.hidden,'Nicht freigegebene Originalfelder sind sichtbar');
  assert.equal(gruppen().length,1,'Luftgruppe ohne Profilfreigabe sichtbar');
  gruppen()[0].open=true;await gruppen()[0].ontoggle();
  assert.deepEqual(anfragen.slice(3),[['B','shf']],'Doppelte Hauptkarten oder gesperrte Werte geladen');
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
  assert($('faelle').innerHTML.includes('wartet in der Warteschlange'));
  assert($('belegt').textContent.includes('Arbeitsspeicher'));
  assert.equal(timer.size,1,'Auch ausschließlich wartende Fälle müssen weiter abgefragt werden');
 }
 {
  const breite={};const abl=new Map();
  const main={classList:{toggle(name,on){this[name]=on}},style:{set gridTemplateColumns(v){breite.spalten=v},removeProperty(){delete breite.spalten}}};
  const trenner=['1','2'].map(t=>({dataset:{t},classList:{toggle(name,on){this[name]=on}}}));
  let fokus=null;
  const element=()=>({className:'',focus(){fokus=this}});
  const spalten=Object.fromEntries(['links','mitte','rechts'].map(k=>[k,{
   kinder:[],classList:{toggle(name,wert){this[name]=wert}},
   prepend(...kinder){this.kinder.unshift(...kinder)},
   querySelector(s){return this.kinder.find(e=>'.'+e.className===s)},
  }]));
  const werkzeug={open:false};
  const c={innerWidth:1600,Z:null,KK:[],reiheZeichnen:()=>{},addEventListener:()=>{},
   $:()=>({closest:()=>werkzeug}),localStorage:{getItem:k=>abl.get(k),setItem:(k,v)=>abl.set(k,v)},
   document:{createElement:element,querySelector:s=>s==='main'?main:spalten[s.slice(1)],
    querySelectorAll:s=>s==='.klapp'?Object.values(spalten).map(c=>c.querySelector(s)):trenner}};
  vm.createContext(c);
  vm.runInContext(abschnitt('let FELDER=', '// ---------- Spaltenbreiten'),c);
  c.felderSetzen();
  assert(spalten.mitte.classList.zu,'Simulation startet eingeklappt');
  // Raster aus spaltenVorlage (seit 0c900f6, creu 27.12.2026); Spurbreiten je Kombination prüft test_fallrezept_ui.js
  const spuren=()=>(breite.spalten||'').match(/clamp\([^()]*\([^()]*\)\)|minmax\([^()]*\)|\d+px/g)||[];
  assert.deepEqual([spuren().length,spuren()[2],spuren()[3]],[5,'30px','0px'],'Raster für Karte und Ergebnisse nicht gesetzt: '+breite.spalten);
  assert(!trenner[0].classList.weg&&trenner[1].classList.weg,'Ein Trenner muss bei eingeklappter Mitte sichtbar sein');
  const griff=spalten.mitte.querySelector('.griff'),klapp=spalten.mitte.querySelector('.klapp');
  griff.onclick();
  assert.equal(spalten.mitte.classList.zu,false);
  assert(trenner.every(t=>!t.classList.weg)&&spuren()[2]!=='30px'&&spuren()[3]==='12px','Zwei Trenner bei geöffneter Mitte: '+breite.spalten);
  c.innerWidth=800;c.felderSetzen();
  assert.equal(breite.spalten,undefined,'Bis 820 px gilt das Raster aus dem Stylesheet');c.innerWidth=1600;c.felderSetzen();
  assert.equal(fokus,klapp);
  assert.equal(JSON.parse(abl.get('kc_felder_v2')).mitte,true);
  klapp.onclick();
  assert(spalten.mitte.classList.zu);
  assert.equal(fokus,griff);
  spalten.links.querySelector('.klapp').onclick();
  c.flaechenWerkzeugOeffnen('s_massnahmen');
  assert.equal(spalten.links.classList.zu,false,'Kartenaktion öffnet eine eingeklappte Untersuchungsfläche');
  assert(werkzeug.open,'Kartenaktion öffnet das zugehörige Werkzeug');
 }
 {// Spaltenbreiten ziehen (seit 0c900f6, creu 27.12.2026): Breite je Kombination offener Spalten (bl, bm, blZwei),
  // Ziehen, Pfeiltasten, Mindestbreite, Abbruch, Doppelklick; Raster und Mindestbreiten prüft test_fallrezept_ui.js
  const breite={},ereignisse={},abl=new Map([['kc_spalten',JSON.stringify({bl:320,bm:370})],
   ['kc_felder_v2',JSON.stringify({links:true,mitte:true,rechts:true})]]);
  const main={classList:{toggle(){}},style:{set gridTemplateColumns(v){breite.spalten=v},removeProperty(){delete breite.spalten}}};
  // Breite einer Spalte wie im Browser: gemerkte Breite aus clamp(…), feste px, sonst die Breite ohne Merkwert
  const spur=(i,vorgabe)=>{const s=((breite.spalten||'').match(/clamp\([^()]*\([^()]*\)\)|minmax\([^()]*\)|\d+px/g)||[])[i]||'';
   return s.startsWith('clamp')?parseFloat(s.split(',')[1]):/^\d+px$/.test(s)?parseFloat(s):vorgabe};
  const spalten=Object.fromEntries(['links','mitte','rechts'].map((k,i)=>[k,{kinder:[],classList:{toggle(n,w){this[n]=w}},
   prepend(...k){this.kinder.unshift(...k)},querySelector(s){return this.kinder.find(e=>'.'+e.className===s)},
   getBoundingClientRect:()=>({width:spur(i*2,[320,370,600][i])})}]));
  const trenner=['1','2'].map(t=>({dataset:{t},attr:{},classList:{add(){},remove(){},toggle(n,w){this[n]=w}},
   setAttribute(k,v){this.attr[k]=v},setPointerCapture(){},addEventListener:(k,f)=>ereignisse[t+k]=f}));
  const c={innerWidth:1600,Z:null,KK:[],felder:{},reiheZeichnen:()=>{},addEventListener:()=>{},$:()=>({closest:()=>({})}),
   localStorage:{getItem:k=>abl.get(k),setItem:(k,v)=>abl.set(k,v),removeItem:k=>abl.delete(k)},
   document:{createElement:()=>({className:'',focus(){}}),querySelector:s=>s==='main'?main:spalten[s.slice(1)],
    querySelectorAll:s=>s==='.klapp'?Object.values(spalten).map(x=>x.querySelector(s)).filter(Boolean):trenner}};
  vm.createContext(c);vm.runInContext(abschnitt('let FELDER=','// ---------- Rechnen ----------'),c);
  c.felderSetzen();
  const gemerkt=()=>JSON.parse(abl.get('kc_spalten')||'null');
  const ziehen=(t,von,bis,ende='pointerup')=>{ereignisse[t+'pointerdown']({button:0,clientX:von,pointerId:1});
   ereignisse[t+'pointermove']({clientX:bis});ereignisse[t+ende]()};
  const taste=(key,shiftKey)=>ereignisse['1keydown']({key,shiftKey,preventDefault(){}});
  assert.match(breite.spalten,/^clamp\(200px,320px,.* clamp\(240px,370px,/,'Gemerkte Breiten gelten beim Laden: '+breite.spalten);
  ziehen('1',320,370);
  assert.equal(spalten.links.getBoundingClientRect().width,370,'Kartenbreite folgt dem Ziehen nicht');
  ziehen('2',1200,1250);
  assert.deepEqual(gemerkt(),{bl:370,bm:420},'Die mittlere Simulationsspalte wird beim Ziehen nach rechts breiter');
  taste('ArrowRight',false);assert.equal(gemerkt().bl,386,'Pfeiltaste: 16 px');
  taste('ArrowLeft',true);assert.equal(gemerkt().bl,322,'Umschalt und Pfeiltaste: 64 px');
  ziehen('1',322,-1000);assert.equal(gemerkt().bl,200,'Nicht schmaler als die Mindestbreite');
  ziehen('1',200,370);
  vm.runInContext('FELDER.mitte=false;felderSetzen()',c);       // Karte und Ergebnisse: eigener Schlüssel blZwei
  ziehen('1',320,420);
  assert.deepEqual(gemerkt(),{bl:370,bm:420,blZwei:420},'Breite zwischen Karte und Ergebnissen lässt sich ändern');
  ziehen('2',1200,1300);
  assert.deepEqual(gemerkt(),{bl:370,bm:420,blZwei:420},'Eingeklappte Mitte: zweiter Trenner merkt keine Breite');
  ziehen('1',420,480,'pointercancel');
  assert.equal(gemerkt().blZwei,480,'Abgebrochener Ziehvorgang endet wie Loslassen und merkt die erreichte Breite');
  ereignisse['1dblclick']();
  assert.deepEqual(gemerkt(),{bl:370,bm:420},'Doppelklick setzt nur die aktuelle Ansicht zurück');
  vm.runInContext('FELDER.mitte=true;felderSetzen()',c);
  ereignisse['2dblclick']();ereignisse['1dblclick']();
  assert.equal(abl.has('kc_spalten'),false,'Ohne gemerkte Breite kein Eintrag');
 }
 {
  const panel={open:false},ablage=new Map([['kc_mp_gespeichert','[{"name":"P1","i":0,"j":1}]']]);
  // A6 (creu 28.12.2026): alte Einträge (i, j im Paketgitter) werden beim Laden in Weltkoordinaten umgerechnet
  const c={$:()=>panel,Z:{standort:'leer',zelle_m:2,zeilen:4,spalten:6},modellZuWelt:(u,v)=>[1000+u,2000+v],weltZuModell:(x,y)=>[x-1000,y-2000],
   localStorage:{getItem:k=>ablage.get(k),setItem:(k,v)=>ablage.set(k,v)}};
  vm.createContext(c);
  vm.runInContext(abschnitt('let messpunkte=', '// Fortschritt je Phase'),c);
  c.mpLaden();
  assert(!panel.open,'Tagesgang ohne Messpunkte ist beim Einstieg eingeklappt');
  c.mpHinzufuegen({name:'F1',i0:0,j0:0,i1:4,j1:4});
  assert(panel.open,'Erste Fläche öffnet den Tagesgang');
  panel.open=false;c.mpLaden();c.mpHinzufuegen({name:'P1',i:0,j:1});
  assert(!panel.open,'Aktualisierung oder weiterer Punkt öffnet einen bewusst geschlossenen Tagesgang');
  c.Z={standort:'gespeichert',zelle_m:2,zeilen:4,spalten:6};c.mpLaden();
  assert(panel.open,'Vorhandene Messpunkte öffnen den Tagesgang beim Standortwechsel');
  assert.deepEqual(JSON.parse(ablage.get('kc_mp_gespeichert')),[{name:'P1',x:1003,y:2007}],'alter Punkt in Weltkoordinaten');
  // N4: alte Fläche (i, j) und Fläche aus Teil 1 (Mitten der Eckzellen) werden zu Außenkanten
  ablage.set('kc_mp_alt',JSON.stringify([{name:'F1',i0:0,j0:0,i1:1,j1:2},{name:'F2',x0:1001,y0:2007,x1:1005,y1:2005}]));
  c.Z={standort:'alt',zelle_m:2,zeilen:4,spalten:6};c.mpLaden();
  assert.deepEqual(JSON.parse(ablage.get('kc_mp_alt')),[{name:'F1',kante:true,x0:1000,y0:2008,x1:1006,y1:2004},
   {name:'F2',kante:true,x0:1000,y0:2008,x1:1006,y1:2004}],'alte Flächen mit Außenkanten');
 }
 {
  // A6: Weltkoordinaten je Lauf in Zeile und Spalte; verfeinertes Gitter; außerhalb nicht verschoben
  const c={};vm.createContext(c);
  vm.runInContext(abschnitt('function grossZuWelt(','function koppelAnteil('),c);
  vm.runInContext(abschnitt('function feldBezug(','function mpSpeichern('),c);
  const fein={r:{x0:1000,y0:2000,dx_m:1,drehung_grad:0},ny:8,nx:12},grob={r:{x0:1000,y0:2000,dx_m:2,drehung_grad:0},ny:4,nx:6};
  assert.deepEqual({...c.mpZelle({name:'P1',x:1003.5,y:2006.5},fein)},{i:1,j:3});
  assert.deepEqual({...c.mpZelle({name:'P1',x:1003.5,y:2006.5},grob)},{i:0,j:1});
  assert.equal(c.mpZelle({name:'P2',x:990,y:2006},fein),null,'außerhalb: null, nicht an den Rand geschoben');
  assert.deepEqual({...c.mpZelle({name:'F1',x0:1000.5,y0:2007.5,x1:1002.5,y1:2005.5},fein)},{i0:0,j0:0,i1:2,j1:2});
  assert.deepEqual([...c.zelleZuWelt(1,3,fein)],[1003.5,2006.5]);
  // N4: Fläche 2 x 2 Zellen bei 1 m ergibt bei 0,5 m 4 x 4 Zellen und bei 1 m wieder dieselben 2 x 2, auch gedreht
  for(const dreh of [0,74]){
   const m1={r:{x0:1000,y0:2000,dx_m:1,drehung_grad:dreh},ny:4,nx:6},m05={r:{x0:1000,y0:2000,dx_m:.5,drehung_grad:dreh},ny:8,nx:12};
   const f=c.mpNeu(true,1,{i:0,j:0},{i:1,j:1},m1);assert.equal(f.kante,true);
   assert.deepEqual({...c.mpZelle(f,m05)},{i0:0,j0:0,i1:3,j1:3},'0,5 m: 4 x 4');
   assert.deepEqual({...c.mpZelle(f,m1)},{i0:0,j0:0,i1:1,j1:1},'1 m: 2 x 2')}
  // N4: Zellkante bei 74 Grad wie ergebnisse.orte_im_lauf (Python-Test mit demselben Punkt)
  const dreh={r:{x0:483210.4,y0:5627310.7,dx_m:1,drehung_grad:74},ny:8,nx:12};
  assert.deepEqual({...c.weltZuZelle(483213.5594224436,5627310.565650372,dreh)},{i:4,j:1});
 }
 {
  // A1 und A2 (creu 28.12.2026): Toleranz nur aus /api/groessen; der Zeitregler meint eine Uhrzeit, je Größe
  // die Ausgabe zu dieser Zeit; fehlt sie (Sonne um 6:30), keine Nachbarausgabe
  const felder={efall:{value:'A'},ezeit:{value:'2'}},anfragen=[];
  const m={groessen:{utci:'UTCI',sw_dir:'Sonne'},art:{utci:'xy',sw_dir:'3d'},zeiten:{xy:[0,3600,7200,10800],'3d':[0,7200,10800]}};
  const c={$:id=>felder[id],KATALOG:{vergleichstoleranz_s:936,zeitabstand_lauf_s:60},faelle:[{fall:'A',zeit_null_ortszeit:5.5,les_ortszeit:[5.5,9]},{fall:'C',zeit_null_ortszeit:12}],
   metaCache:{A:m},groesseFuer:()=> 'utci',seitentext:(k,d,w)=>w?d.replace(/\{(\w+)\}/g,(x,n)=>w[n]):d,
   api:async p=>{anfragen.push(p);return {}}};
  vm.createContext(c);
  vm.runInContext(zeile('function vergleichsToleranzH('),c);
  vm.runInContext(zeile('function laufAbstandH('),c);
  vm.runInContext(zeile('function uhr('),c);
  vm.runInContext(abschnitt('function nullzeit(','function naechsterZeitindex('),c);
  vm.runInContext(abschnitt('function zeitAchse(','function ausgabeArtText('),c);
  vm.runInContext(zeile('function vgIndex('),c);
  vm.runInContext(abschnitt('// Der Zeitregler meint','async function karteLaden('),c);
  assert.equal(c.vgIndex('A','utci',m,5.5+0.26),0);assert.equal(c.vgIndex('A','utci',m,5.5+0.27),-1);
  await c.feldHolen('A','utci',m);await c.feldHolen('A','sw_dir',m);
  assert.deepEqual([...anfragen.map(a=>a.split('zeit=')[1])],['2','1'],'7:30: UTCI Index 2, Sonne Index 1, beide 7:30 Uhr');
  felder.ezeit.value='1';
  await assert.rejects(c.feldHolen('A','sw_dir',m),/Keine Ausgabe um 06:30 Uhr/);
  await c.feldHolen('A','sw_dir',m,0);assert.equal(anfragen.at(-1).split('zeit=')[1],'0','ausdrücklicher Index bleibt');
  // N3: im Lauf höchstens 60 s; Regler 12:00, Größe erst ab 12:15: keine Ausgabe
  const mc={groessen:{utci:'UTCI',spaet:'Spät'},art:{utci:'xy',spaet:'3d'},zeiten:{xy:[0,900],'3d':[900,1800]}};
  felder.efall.value='C';felder.ezeit.value='0';c.metaCache.C=mc;
  await assert.rejects(c.feldHolen('C','spaet',mc),/Keine Ausgabe um 12:00 Uhr/);
  await c.feldHolen('C','utci',mc);assert.equal(anfragen.at(-1).split('zeit=')[1],'0');
  c.faelle.push({fall:'D',zeit_null_ortszeit:12.1});const md={groessen:{utci:'UTCI'},art:{utci:'xy'},zeiten:{xy:[0]}};
  await c.feldHolen('D','utci',md);assert.equal(anfragen.at(-1),'/api/ergebnis?fall=D&groesse=utci&zeit=0','anderer Lauf (12:06): Vergleichstoleranz');
  c.KATALOG=null;assert.equal(c.vgIndex('A','utci',m,5.5),-1,'ohne Toleranz aus dem Server kein Treffer');
 }
 {
  const events={},anfragen=[],updates=[],transforms=[],captured=[];
  const slider={value:'1',oninput(){updates.push(this.value)},onchange(){anfragen.push(this.value)}};
  const canvas={width:900,height:230,clientLeft:1,clientTop:1,clientWidth:450,clientHeight:115,
   getBoundingClientRect:()=>({left:100,top:200}),
   addEventListener:(k,fn)=>events[k]=fn,setPointerCapture:id=>captured.push(id),
   getContext:()=>({setTransform:(...v)=>transforms.push(v)})};
  const c={devicePixelRatio:3,metaCache:{a:{zeiten:{xy:[0,1800,7200,10800]}}},
   zeitAchse:m=>m.zeiten.xy,nullzeit:()=>9,$:()=>({value:'a'})};
  vm.createContext(c);
  vm.runInContext(abschnitt('function naechsterZeitindex(','// Startzeit der Anzeige:'),c);
  vm.runInContext(abschnitt('const MP_GRAFIK=','function reiheZeichnen('),c);
  vm.runInContext(abschnitt('function ganglinienZeitwahl(',"ganglinienZeitwahl($('mpgrafik')"),c);
  vm.runInContext("ganglinienZeitfeld={von:9,bis:12,links:48,rechts:876,oben:24,unten:202,fall:'a'}",c);
  c.ganglinienKontext(canvas);
  assert.deepEqual([canvas.width,canvas.height],[1350,345],'Canvas folgt CSS-Breite und Pixeldichte');
  assert.deepEqual(transforms[0],[1.5,0,0,1.5,0,0],'Logische Plotkoordinaten bleiben stabil');
  c.ganglinienZeitwahl(canvas,slider);
  const event=(anteil,id=1)=>({button:0,pointerId:id,clientX:101+(48+(876-48)*anteil)/2,clientY:240});
  events.pointerdown({...event(0),clientY:210});
  assert.equal(captured.length,0,'Klick außerhalb der Zeichenfläche');
  events.pointerdown(event(.15));
  events.pointermove(event(.66,2));assert.equal(slider.value,'1','Zweiter Zeiger greift in den Zug ein');
  events.pointermove(event(.66));assert.equal(slider.value,'2','Zeitschritt aus unregelmäßiger Ausgabeachse');
  events.pointermove(event(.99));assert.deepEqual(updates,['2','3']);
  assert.deepEqual(anfragen,[],'Beim Ziehen werden keine Karten geladen');
  events.pointerup(event(.99));assert.deepEqual(anfragen,['3'],'Ein Kartenabruf beim Loslassen');
  events.pointerdown(event(0));events.pointercancel(event(0));
  assert.equal(slider.value,'3','Abbruch stellt vorige Zeit wieder her');
  assert.deepEqual(anfragen,['3'],'Abbruch löst keine Anfrage aus');
  events.pointerdown(event(0));events.pointerup(event(0));
  assert.deepEqual(anfragen,['3','0'],'Ein Klick wechselt zur gewählten Ausgabe');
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
  const c={};vm.createContext(c);vm.runInContext(abschnitt('function seitentext(','const gruppenTitel='),c);
  vm.runInContext(abschnitt('function vergleichbarkeit(','function svListen('),c);
  const a={szenario_name:'ist',modus:'les',antrieb_name:'heisser_tag',antrieb:{wind:2},h_max_m:19};
  const b={...a,szenario_name:'entsiegelung'};
  assert.equal(c.vergleichbarkeit(a,b),'','Maßnahmenname allein ist kein Unterschied der Rechenbedingungen');
  assert.match(c.vergleichbarkeit(a,{...b,modus:'oberflaeche'}),/Verschiedener Modus/);
  assert.match(c.vergleichbarkeit(a,{...b,antrieb_name:'messreihe'}),/Verschiedenes Wetter/);
  assert.match(c.vergleichbarkeit(a,{...b,antrieb:{wind:3}}),/Verschiedenes Wetter/);
  assert.match(c.vergleichbarkeit(a,{...b,h_max_m:20}),/Verschiedenes Gitter/);
  const en=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/en.json'),'utf8'));
  c.KCSprache={t:key=>en[key]||key};
  assert.equal(c.vergleichbarkeit(a,{...b,modus:'oberflaeche'}).trim(),'Different modes (LES and surface mode).');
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
  vm.runInContext(abschnitt('function erstesSzenario(','async function laden('),c);
  vm.runInContext(zeile("$('standort').onchange="),c);$('standort').onchange();assert.equal(ziel,'ist');
  $('standort').value='p17';c.KCProfil.aktuell=()=>({admin:false,szenarien:{p17:{sichtbar:['x','z']}}});
  $('standort').onchange();assert.equal(ziel,'x','Öffnet ein freigegebenes Szenario, wenn Ist verborgen ist');
  vm.runInContext(zeile("$('szenario').onchange="),c);$('szenario').value='plan';$('szenario').onchange();assert.equal(ziel,'plan');
  vm.runInContext(abschnitt("$('efall').onchange=",'// ---------- Varianten gegen Basis ----------'),c);
  $('efall').onchange();$('emittel').onchange();$('ezeit').onchange();assert.equal(zaehler.daten,3);
  c.ergebnisseNeuLaden=()=>{};
  vm.runInContext(zeile("$('svb').onchange="),c);$('svb').onchange();$('svgruppen').onchange();assert.equal(zaehler.sv,2);
  vm.runInContext(zeile("$('vgzeigen').onclick="),c);$('vgbasis').onchange();assert.equal(zaehler.vg,1);
  vm.runInContext(abschnitt('function reiterSetzen(','// Vergleichsfall für Tagesgang:'),c);
  $('efallname').dataset={};const beschriftung=()=>[$('efallname').dataset.i18n,$('efallname').textContent];
  c.reiterSetzen('simulationen');assert.deepEqual(beschriftung(),['ui.results.control_simulation_a','Simulation A']);
  c.reiterSetzen('massnahmen');assert.deepEqual(beschriftung(),['ui.results.control_intervention','Maßnahme']);
  c.reiterSetzen('einzeln');assert.deepEqual(beschriftung(),['ui.results.control_simulation','Lauf']);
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
 // Prüfbericht C9 (creu 25.12.2026): schmaler Rand der Oberflächenrechnung in der Ergebnisangabe; ohne Angabe nichts
 {const c={besc:x=>String(x),seitentext:(k,t,w)=>t.replace(/\{(\w+)\}/g,(_,n)=>w?.[n]??'{'+n+'}')};vm.createContext(c);
  vm.runInContext(abschnitt('const PUFFERKARTE=','// Art des Wetters'),c);
  const t=c.pufferText({rand_angabe:{rasen_m:{west:10,sued:2,ost:10.5,nord:12},umgebung_m:{west:0,sued:30,ost:0,nord:0}}});
  assert.match(t,/Schmaler Rand, nötig für die Strahlung: Rasen West 10 m, Süd 2 m, Ost 10,5 m, Nord 12 m; Umgebung 0\/30\/0\/0 m/);
  assert.equal(c.pufferText({rand_angabe:null}),'');
  console.log('Ergebnis-UI: schmaler Rand in der Ergebnisangabe geprüft.')}
 console.log('Ergebnis-UI: Status ohne Datenreload, ein Timer, Fehlererhalt, aktive Wechsel und manuelles Aktualisieren geprüft.');
}
{// Gerechneter Tag hinter dem Wetter (creu 28.12.2026): Schreibweise der Sprache, fehlt er, nichts
 for(const [sprache,erwartet] of [['de','10.07.2045'],['en','10 Jul 2045']]){
  const c=vm.createContext({globalThis:{KCSprache:{sprache:()=>sprache}},besc:s=>String(s),seitentext:(k,d)=>d,Date});
  c.globalThis.KCSprache={sprache:()=>sprache};
  vm.runInContext(abschnitt('function tagText(','function fallText('),c);
  assert.equal(c.tagText('2045-07-10'),erwartet,sprache);
  assert.equal(c.tagText(undefined),'');assert.equal(c.tagText('kaputt'),'');
  assert.equal(c.wetterUndTag({antrieb_name:'reihe_try2045_somm_508068087732',lauftag:'2045-07-10'}),'reihe_try2045_somm_508068087732, '+erwartet);
  assert.equal(c.wetterUndTag({antrieb_name:'heisser_tag'}),'heisser_tag');           // alter Lauf ohne Tag
  assert.match(c.laufOption({fall:'kc_a',szenario_name:'ist',antrieb_name:'heisser_tag',lauftag:'2045-07-10'}),
   new RegExp('>ist · heisser_tag, '+erwartet.replace('.','\\.')+' \\[kc_a\\]<'));
  assert.match(c.laufOption({fall:'kc_alt',szenario_name:'ist'}),/>ist \[kc_alt\]</)}
 console.log('Ergebnis-UI: Tag hinter dem Wetter in de und en, alte Läufe ohne Tag geprüft.')}
testen().catch(e=>{console.error(e);process.exitCode=1});
