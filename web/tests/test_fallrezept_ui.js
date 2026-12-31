/* Rezeptauswahl, Ausführung und Lieferung eines Falls. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/../klimacheck_web/static/index.html','utf8');
const elements=new Map(),calls=[];
const $=k=>{if(!elements.has(k))elements.set(k,{value:'',disabled:false,replaceChildren(...options){this.options=options}});return elements.get(k)};
const plan={fall:'fall_a',sha256:'abc',gebaut:false,rezept:{projekt:{szenario:'ist'},rechnung:{tag:'2026-07-20',modus:'les',von:8,bis:18}}};
const texte=JSON.parse(fs.readFileSync(__dirname+'/../klimacheck_web/i18n/en.json','utf8'));
const c={$,URLSearchParams,location:{hash:''},Z:{standort:'hof',szenario:'ist'},Option:function(text,value){this.text=text;this.value=value},
 seitentext:(key,deutsch,werte={})=>(texte[key]??deutsch).replace(/\{(\w+)\}/g,(_,k)=>werte[k]),
 api:async()=>[{fall:'fall_a',szenario:'ist',gebaut:false},{fall:'fall_b',szenario:'ist',gebaut:true}],
 post:async(url,data)=>{calls.push({url,data});return {fall:'fall_a',les_ortszeit:[8,18]}},
 meldung:()=>{},faelleLaden:async()=>{},fallEinstellungen:()=>{throw Error('Bau darf Formularwerte nicht erneut lesen')},laufKennzeichnung:()=>({})};
vm.createContext(c);vm.runInContext(html.slice(html.indexOf('let rezeptPlan='),html.indexOf('const ZUSTAND=')),c);
vm.runInContext(html.match(/^function laufStatusHinweis\(st\).*$/m)[0],c);
(async()=>{
 $('rezeptwahllabel').hidden=true;   // wie im HTML: ohne Rezepte verborgen
 c.rezeptAnzeigen(null);assert($('rechnen').disabled);
 assert($('rezeptansicht').hidden&&$('modellexport').hidden&&$('rezeptstart').hidden,'Keine leeren Details oder unbrauchbaren Aktionen');
 await c.rezepteLaden('fall_a');assert.equal($('rezeptwahl').options.at(-1).text,'ist · fall_b (built)');
 c.rezeptAnzeigen(plan);assert(!$('rechnen').disabled);
 assert.equal($('rezeptdownload').href,'/api/fall/rezept/datei?fall=fall_a');
 assert.equal(JSON.parse($('rezeptinhalt').textContent).projekt.szenario,'ist');
 await c.rechne(true);
 assert.deepEqual(JSON.parse(JSON.stringify(calls[0])),{url:'/api/fall/ausfuehren',data:{fall:'fall_a',sha256:'abc',starten:false}});
 assert($('rechnen').disabled,'Gebauter Plan darf nicht noch einmal gebaut werden');
 assert(!$('modellexport').hidden,'Exporte erst beim gebauten Fall anbieten');
 plan.gebaut=false;plan.rezept.notizen={batch:'unterricht'};c.rezeptAnzeigen(plan);
 assert($('rechnen').disabled,'Batchplanung wird hier nur angezeigt');
 await c.rechne(false);assert.equal(calls.length,1,'Batchfall wird ausschließlich im Batch gebaut');
 c.Z.standort='anders';await c.rechne(false);assert.equal(calls.length,1,'Projektwechsel verwirft die ausführbare Auswahl');
 // Startknopf (creu 27.12.2026): sichtbar, sobald es Rezepte gibt; grau mit Grund
 c.Z.standort='hof';await c.rezepteLaden();c.rezeptAnzeigen(null);
 assert(!$('rezeptstart').hidden&&$('rechnen').disabled);assert.equal($('rezeptstartgrund').textContent,texte['ui.recipe.start_reason.none']);
 c.rezeptAnzeigen({...plan,gebaut:true,rezept:{...plan.rezept,notizen:{}}});
 assert(!$('rezeptstart').hidden&&$('rechnen').disabled);assert.equal($('rezeptstartgrund').textContent,texte['ui.recipe.start_reason.built']);
 c.rezeptAnzeigen({...plan,gebaut:false,rezept:{...plan.rezept,notizen:{batch:'b'}}});
 assert.equal($('rezeptstartgrund').textContent,texte['ui.recipe.start_reason.batch']);
 const frei={...plan,gebaut:false,rezept:{...plan.rezept,notizen:{}}};c.rezeptAnzeigen(frei);
 assert(!$('rechnen').disabled);assert.equal($('rezeptstartgrund').textContent,'');
 assert(!$('rezeptkopie').hidden&&!$('rezeptbearbeiten').hidden,'Kopie und Wiederholen nebeneinander');
 // Als Kopie bearbeiten: alle Werte des Rezepts, Wetter nach Namen, h_max bildet der Server neu
 c.ANTRIEBE=[{name:'heiss'}];c.REIHEN=[{id:'projekte/anders/r_protokoll.json',name:'r',projekt:'anders'},{id:'projekte/hof/r_protokoll.json',name:'r',projekt:'hof'}];
 const rk=(name,extra={})=>({fall:'kc_alt',rezept:{projekt:{kennung:'hof',szenario:'baum'},notizen:{antrieb_name:name},
  rechnung:{tag:'2026-07-20',modus:'les',von:8,bis:18,hmax:12,puffer:2,palm:{dz_m:2}},...extra}});
 assert.deepEqual(JSON.parse(JSON.stringify(c.kopieWerte(rk('heiss')))),{tag:'2026-07-20',modus:'les',von:8,bis:18,puffer:2,palm:{dz_m:2},
  standort:'hof',szenario:'baum',antrieb:'heiss',antrieb_reihe:null});
 assert.equal(c.kopieWerte(rk('reihe_r')).antrieb_reihe,'projekte/hof/r_protokoll.json','Reihe zuerst im eigenen Projekt');
 const weg=c.kopieWerte(rk('gibtsnicht'));assert.equal(weg.antrieb,null);assert.equal(weg.antrieb_reihe,null);
 console.log('Fallrezept-UI: Auswahl, Download, eingefrorener Bau, Projektwechsel, Startknopf mit Grund und Kopie geprüft');
})().catch(e=>{console.error(e);process.exitCode=1});

/* Lernpfad: gespeicherte Fälle bewusst auswählen, fehlende Daten niemals erfinden. */
(async()=>{
 const felder=new Map(),ereignisse=[],basis={fall:'ist_ofl',szenario_name:'ist',modus:'oberflaeche',standort_id:'hof',zellen:[30,20,40],gitter:{dz:1},h_max_m:5,puffer_faktor:2,antrieb:{t_max:30},antrieb_name:'heiss',les_ortszeit:[9,18],origin_utc:'2026-07-20 07:00:00',zeit_null_ortszeit:18};
 let bereit=[basis,{...basis,fall:'baum_ofl',szenario_name:'baum'}],sprache='de';
 const kontext={Z:{szenario:'meine_neue_skizze'},KCProfil:{aktuell:()=>({profil:{darstellung:{assistent:{lernmodus:true}}}})},
  mitAusgabeListe:()=>bereit,$:id=>{if(!felder.has(id))felder.set(id,{value:''});return felder.get(id)},
  ergebnisseLaden:async()=>{ereignisse.push('laden')},reiterSetzen:()=>{ereignisse.push('anzeigen')},meldung:()=>{},
  fallFormularOeffnen:async(...args)=>{ereignisse.push(args)},
  seitentext:(key,de,params={})=>(sprache==='en'?texte[key]:de).replace(/\{(\w+)\}/g,(_,name)=>params[name])};
 vm.createContext(kontext);vm.runInContext(html.slice(html.indexOf('async function fallKartenAktion('),html.indexOf('const lernprofilWunsch=')),kontext);
 const fehlt=await kontext.fallKartenAktion('vergleichen',{});assert.match(fehlt,/Noch kein Ist-/);assert.equal(ereignisse.length,0);
 sprache='en';assert.match(await kontext.fallKartenAktion('vergleichen',{}),/A baseline and intervention pair/);sprache='de';
 const text=await kontext.fallKartenAktion('vergleichen',{fall:'baum_ofl',basis:'ist_ofl'});
 assert.match(text,/baum_ofl gegenüber ist_ofl/);assert.equal(felder.get('efall').value,'baum_ofl');assert.equal(felder.get('vgbasis').value,'ist_ofl');assert.deepEqual(ereignisse,['laden','anzeigen']);
 for(const aenderung of [{modus:'les'},{zellen:[31,20,40]},{gitter:{dz:2}},{antrieb:{t_max:31}},{origin_utc:null},{standort_id:'fremd'}]){
  bereit=[basis,{...basis,fall:'baum_ofl',szenario_name:'baum',...aenderung}];
  await assert.rejects(kontext.fallKartenAktion('vergleichen',{fall:'baum_ofl',basis:'ist_ofl'}),/Rechenbedingungen/);
 }
 assert.equal(ereignisse.length,2,'Unpassende Paare dürfen keine Ergebnisabfrage auslösen');
 kontext.$('falleinstellen').hidden=true;
 await kontext.fallKartenAktion('planen');
 assert.equal(ereignisse.length,2,'Planung braucht die Freigabe am aktuellen Projekt');
 kontext.$('falleinstellen').hidden=false;
 await kontext.fallKartenAktion('planen');
 assert.deepEqual(ereignisse.at(-1),[null,false,false,'modell']);
 console.log('Lernpfad-UI: vorhandene Paare, fehlende Ergebnisse und unpassende Metadaten geprüft');
})().catch(e=>{console.error(e);process.exitCode=1});

/* Ein Vorschau-Link wird nur für Admins ausgewertet und gibt keine Fallplanung frei. */
(async()=>{
 const anfragen=[],dialoge=[];
 let admin=false;
 const profil={darstellung:{lernpfad:{id:'kurs',projekt:'hof'}}};
 const kontext={URLSearchParams,Z:{standort:'hof',szenario:'ist'},
  KCProfil:{aktuell:()=>({admin})},KCLernpfade:{text:s=>s,dialog:p=>p},
  KCFallformular:{lernpfadOeffnen:(ctx,cfg)=>{dialoge.push({ctx,cfg})}},
  api:async url=>{
   anfragen.push(url);
   if(url==='/api/admin/profile')return {konfiguration:{profile:{beispiel:profil}}};
   return {id:'kurs',projekt:'hof',inhalt:{titel:'Lernauftrag'}};
  },$:()=>({hidden:false}),meldung:e=>{throw Error(e)}};
 vm.createContext(kontext);
 const start=html.indexOf('function lernpfadVorschauOeffnen(');
 vm.runInContext(html.slice(start,html.indexOf("$('lernpfadstart').onclick=",start)),kontext);
 await kontext.lernpfadVorschauOeffnen('beispiel');
 assert.deepEqual(anfragen,[]);
 admin=true;
 await kontext.lernpfadVorschauOeffnen('beispiel');
 assert.deepEqual(anfragen,['/api/admin/profile','/api/admin/lernpfad?profil=beispiel']);
 assert.equal(dialoge[0].ctx.vorschau,true);
 assert.equal(dialoge[0].ctx.fallPlanenErlaubt(),false);
})().catch(e=>{console.error(e);process.exitCode=1});

/* The same bilingual source round-trips between the form and the Markdown editor. */
{
 const ctx=vm.createContext({});
 const root=__dirname+'/../klimacheck_web';
 vm.runInContext(fs.readFileSync(root+'/static/lernpfade.js','utf8'),ctx);
 const source=JSON.parse(fs.readFileSync(root+'/lernpfade.json','utf8')).schulhof_hitze;
 const {markdown,markdownLesen}=ctx.KCLernpfade;
 const graphics=['','mrt','oberflaeche','luft'];
 const format=markdown(source);
 const results=markdownLesen(format,source,graphics);
 assert.deepEqual(JSON.parse(JSON.stringify(results)),source);
 const forschung=JSON.parse(fs.readFileSync(root+'/lernpfade.json','utf8')).forschungsfrage;
 assert.match(markdown(forschung),/> Aktionen: planen/);
 assert.deepEqual(JSON.parse(JSON.stringify(markdownLesen(markdown(forschung),forschung,graphics))),forschung);
 assert.throws(()=>markdownLesen(format.replace('## ort: Place and question','## falsche_id: Place and question'),source,graphics),{code:'md_order'});
 assert.throws(()=>markdownLesen(format.replace('> Aktionen: vergleichen','> Aktionen: arbitrary'),source,graphics),{code:'md_action'});
 const alternative=format.replace('Untersucht eine Entsiegelung','**Untersucht** eine Entsiegelung');
 assert.match(markdownLesen(alternative,source,graphics).einleitung.de,/^\*\*Untersucht\*\*/);
 for(const lang of ['de','en']){
  const name=lang.toUpperCase();
  const draft=markdownLesen('# '+name+': Tabulaland\n\n## ort: Standorte\n> Aktionen: ansehen\n\nBeschreibe die Standorte.',source,graphics);
  assert.equal(draft.titel[lang],'Tabulaland');
  assert.equal(ctx.KCLernpfade.text(draft.titel),'Tabulaland');
  assert.deepEqual(Array.from(draft.schritte[0].aktionen),['ansehen']);
  assert.deepEqual(JSON.parse(JSON.stringify(markdownLesen(markdown(draft),draft,graphics))),JSON.parse(JSON.stringify(draft)));
 }
 console.log('Lernpfad-Markdown: Ein- und zweisprachiger Rundlauf und ungültige Zuordnungen geprüft.');
}

(async()=>{
 const labels={
  de:{'ui.probe.title':'Fall {case}','ui.probe.help':'Erklärung zu {field}'},
  en:{'ui.probe.title':'Case {case}','ui.probe.help':'Help for {field}'},
 };
 const knoten=()=>{const a=new Map();return {textContent:'',value:'Entwurf',
  setAttribute:(name,wert)=>a.set(name,wert),hasAttribute:name=>a.has(name),getAttribute:name=>a.get(name)}};
 const kopfwahl=html.match(/<span id="sprachwahl"[^>]*>/)[0];let neuladungen=0;
 const ort={firstChild:null,append(wahl){this.firstChild=wahl},hasAttribute:name=>kopfwahl.includes(name)};
 const e=knoten(),events=new Map(),document={
  documentElement:{},readyState:'loading',getElementById:id=>id==='sprachwahl'?ort:null,
  createElement:()=>({...knoten(),options:[],append(option){this.options.push(option)}}),
  addEventListener(name,fn){if(!events.has(name))events.set(name,new Set());events.get(name).add(fn)},
  dispatchEvent(event){for(const fn of events.get(event.type)||[])fn(event)},
  querySelectorAll:selector=>e.hasAttribute(selector.slice(1,-1))?[e]:[],
 };
 const ctx={document,CustomEvent:function(type){this.type=type},Option:function(text,value){this.textContent=text;this.value=value},
  location:{reload(){neuladungen++}},fetch:async(url)=>({
  ok:true,json:async()=>{const sprache=url.split('/').at(-1);return {sprache,sprachen:{de:'Deutsch',en:'English'},texte:labels[sprache]}}
 })};
 vm.createContext(ctx);
 vm.runInContext(fs.readFileSync(__dirname+'/../klimacheck_web/static/sprache.js','utf8'),ctx);
 await ctx.KCSprache.laden('de');
 ctx.KCSprache.binden(e,'ui.probe.title','Fall {case}',{case:'A'});
 ctx.KCSprache.binden(e,'ui.probe.help','Erklärung zu {field}',{field:'LES'},'title');
 assert.equal(e.textContent,'Fall A');
 document.dispatchEvent(new ctx.CustomEvent('DOMContentLoaded'));
 await new Promise(resolve=>setImmediate(resolve));
 assert(ort.firstChild,'Zentrale Sprachwahl wird vom tatsächlichen Sprachmodul erzeugt');
 ort.firstChild.value='en';await ort.firstChild.onchange();
 assert.equal(neuladungen,0,'Sprachwahl der Hauptseite verwirft offene Eingaben nicht durch Seitenneuladen');
 assert.equal(e.textContent,'Case A');
 assert.equal(e.getAttribute('title'),'Help for LES');
 assert.equal(e.value,'Entwurf');
})().catch(e=>{console.error(e);process.exitCode=1});

/* Hilfen sind an ihre Felder gebunden, auch bei sprach- und fallabhängigen Beschriftungen. */
{
 const root=__dirname+'/../klimacheck_web';
 const code=fs.readFileSync(root+'/static/fallformular.js','utf8');
 const kataloge={de:JSON.parse(fs.readFileSync(root+'/i18n/de.json','utf8')),en:texte};
 let sprache='en';
 function el(tag){
  const ereignisse={};
  const einfuegen=(parent,kinder)=>{
   for(const kind of kinder)kind.parentElement=parent;
   return kinder;
  };
  const klassen=new Set();
  return {tagName:tag.toUpperCase(),children:[],dataset:{},attrs:{},classList:{add(k){klassen.add(k)},remove(k){klassen.delete(k)},toggle(k,an){if(an)klassen.add(k);else klassen.delete(k)},contains:k=>klassen.has(k)},hidden:false,isConnected:true,
   append(...kinder){this.children.push(...einfuegen(this,kinder.map(k=>typeof k==='string'?{textContent:k}:k)))},
   after(...kinder){const p=this.parentElement;p.children.splice(p.children.indexOf(this)+1,0,...einfuegen(p,kinder))},
   prepend(...kinder){this.children.unshift(...einfuegen(this,kinder))},
   replaceChildren(...kinder){this.children=einfuegen(this,kinder)},
   add(option){this.append(option)},get options(){return this.children},
   get selectedOptions(){return this.children.filter(option=>option.value===this.value)},
   get firstChild(){return this.textNode??(this.textNode={textContent:this.textContent})},
   setCustomValidity(){},checkValidity(){return true},
   show(){this.open=true},close(){this.open=false},focus(){},getContext(){return {fillRect(){}}},remove(){
    const parent=this.parentElement;parent.children=parent.children.filter(kind=>kind!==this);
    this.isConnected=false;
   },
   click(){this.onclick?.()},addEventListener(key,fn){ereignisse[key]=fn},
   dispatchEvent(event){ereignisse[event.type]?.(event)},
   setAttribute(key,wert){this.attrs[key]=wert},removeAttribute(key){delete this.attrs[key]},
   querySelectorAll(selector){
    const passt=selector.startsWith('#')?kind=>kind.id===selector.slice(1):
     selector==='[data-ablauf]'?kind=>kind.dataset?.ablauf!==undefined:
     selector==='[data-wegtext]'?kind=>kind.dataset?.wegtext!==undefined:
     kind=>kind.tagName===selector.toUpperCase();
    return this.children.flatMap(kind=>[...(passt(kind)?[kind]:[]),...(kind.querySelectorAll?.(selector)??[])]);
   },
   querySelector(selector){return this.querySelectorAll(selector)[0]??null}};
 }
 const body=el('body');
 const seitenEvents=new Map();
 const document={body,createElement:el,createTextNode:text=>({textContent:text}),
  addEventListener(key,fn){if(!seitenEvents.has(key))seitenEvents.set(key,new Set());seitenEvents.get(key).add(fn)},
  removeEventListener(key,fn){seitenEvents.get(key)?.delete(fn)},
  getElementById:id=>body.querySelector('#'+id)};
 // Vorschau der Pufferkarten verzögert: Zeitgeber hier gesammelt und im Test von Hand ausgelöst
 const zeitgeber=[];let sprachwaehler=0;
 const ctx=vm.createContext({document,setTimeout:fn=>zeitgeber.push(fn),clearTimeout:()=>{},Event:function(type){this.type=type},Option:function(text,value){this.textContent=text;this.value=value},
  KCSprache:{sprache:()=>sprache,auswahl:()=>{sprachwaehler++;return el('select')},bereitstellen:async()=>{},t:(key,args={})=>
   (kataloge[sprache][key]??key).replace(/\{(\w+)\}/g,(_,name)=>args[name])}});
 vm.runInContext(code.replace('return {oeffnen,entfernen,lernpfadOeffnen,editor,',
  'return {feld,beschriften,palmFelder,rechenarten,oeffnen,entfernen,lernpfadOeffnen,editor,'),ctx);
 const formular=ctx.KCFallformular;
 const modi=(ablauf,erlaubt)=>Array.from(formular.rechenarten(ablauf,erlaubt),o=>o.value);
 assert.deepEqual(modi('wissenschaft',true),['oberflaeche','les','rans']);
 assert.deepEqual(modi('wissenschaft',false),['oberflaeche','les']);
 assert.deepEqual(modi('unterricht',true),['oberflaeche']);   // LES nur in Forschung (Teil 4a-C)
 assert.deepEqual(modi('entdecken',true),['oberflaeche']);
 const panel=el('section');
 const model={palm_bearbeiten:true,standardfaelle:{"school_lab":{"modus":"oberflaeche","ablaeufe":["unterricht","wissenschaft"],"palm":{"output_level":"minimal","output_interval_s":3600},"pflicht":[]},"urban_adaptation":{"modus":"les","ablaeufe":["unterricht","wissenschaft"],"palm":{"output_level":"standard","output_interval_s":3600},"pflicht":[]},"forest_stand":{"modus":"les","ablaeufe":["wissenschaft"],"palm":{"output_level":"standard","output_interval_s":3600},"pflicht":["soil_moisture"]},"expert":{"modus":null,"ablaeufe":["wissenschaft"],"palm":{},"pflicht":[]}},palm_parameter:{
  dz_m:{gruppe:'grid',einheit:'m',min:.5,max:5,standard:1,typ:'number'},
  max_timestep_s:{gruppe:'atmosphere',einheit:'s',min:.01,max:20,standard:20,typ:'number',les:true}}};
 const felder=formular.palmFelder(panel,model,{});
 const box=panel.children[0],grid=box.children[2],atmos=box.children[3];
 // jede PALM-Gruppe ein eigener zugeklappter Bereich mit Kopfzeile (creu 26.12.2026)
 assert.equal(grid.tagName,'DETAILS');assert(!grid.open&&!box.open);assert.equal(grid.children[0].tagName,'SUMMARY');
 const feld=grid.children[1].children[0],[label,info]=feld.children[0].children,hilfe=feld.children.at(-1);
 felder.aktualisieren('wissenschaft','oberflaeche');
 assert.equal(felder.druckloeser(),null,'Drucklöser nur bei LES');
 assert(!grid.hidden && atmos.hidden);
 assert.equal(label.htmlFor,feld.children[1].id);
 assert.equal(info.type,'button');assert.equal(info.textContent,'i');
 assert.equal(info.attrs['aria-label'],texte['ui.field_help.open'].replace('{field}',texte['ui.palm.parameter.dz_m']+' (m)'));
 assert.equal(info.attrs['aria-controls'],hilfe.id);
 assert(hilfe.hidden);info.onclick();assert(!hilfe.hidden);assert.equal(info.attrs['aria-expanded'],'true');
 assert.equal(hilfe.children[0].textContent,texte['ui.palm.parameter_help.dz_m']);
 assert.equal(hilfe.children[1].textContent,'Input range 0.5 to 5 m');
 info.onclick();assert(hilfe.hidden);assert.equal(info.attrs['aria-expanded'],'false');
 felder.aktualisieren('wissenschaft','les');
 assert.equal(felder.druckloeser(),'nach_prozessen','Drucklöser: Vorgabe automatisch');
 for(sprache of ['de','en']){
  felder.aktualisieren('wissenschaft','les');
  const dl=panel.querySelector('#ff-palm-druckloeser');
  assert.equal(dl.options[0].textContent,sprache==='de'?'automatisch (nach Prozesszahl)':'automatic (by process count)');
  assert.equal(felder.druckloeser(),'nach_prozessen','Sprachwechsel erhält die automatische Auswahlregel');
 }
 sprache='en';felder.aktualisieren('wissenschaft','les');
 assert(!atmos.hidden);
 assert.equal(atmos.children[1].children[0].children.at(-1).children[0].textContent,
  texte['ui.palm.parameter_help.max_timestep_s']);
 {/* canopy_drag: eigene Bereichs- und Vorgabezeile, 0 wird im Browser abgelehnt (PALM PCM0004). */
  const flaeche=el('section');
  const drag=formular.palmFelder(flaeche,{palm_bearbeiten:true,palm_parameter:{
   canopy_drag:{gruppe:'surface',einheit:'',min:0,max:2,standard:.15,typ:'number'}}},{});
  const rahmen=flaeche.children[0].children[2].children[1].children[0],eingabe=rahmen.children[1];
  for(const [s,bereich,vorgabe] of [['de','Eingabebereich > 0 bis 2','Vorgabe: 0,15–0,20 (eingesetzt wird 0,15)'],
   ['en','Input range > 0 to 2','Default: 0.15–0.20 (0.15 is used)']]){
   sprache=s;drag.aktualisieren('wissenschaft','les');
   assert.equal(rahmen.children[2].textContent,vorgabe);
   assert.equal(rahmen.children.at(-1).children[1].textContent,bereich);
  }
  sprache='en';
  for(const wert of ['0','0.0'])
   {eingabe.value=wert;assert.throws(()=>drag.lesen(),{message:'Input range > 0 to 2'})}
  for(const wert of [.15,2]){eingabe.value=String(wert);assert.equal(drag.lesen().canopy_drag,wert)}
  assert.equal(eingabe.min,0);
 }
 // Wassertemperatur nur im Wetter (DECISIONS 21.12., Entscheidungen 2 und 6), Bereich wie der Server (0–40 °C)
 assert(!('wasser_temperatur' in formular.felder));
 assert.equal(JSON.stringify(formular.felder.wasser_t.slice(1,4)),'["optional",0,40]');
 const cfg={beschriftungen:{tag:'Unser Messtag'}},standard=el('section');
 const controls=Object.fromEntries(Object.entries(formular.felder).map(([key,schema])=>
  [key,formular.feld(standard,key,key==='tag'?[cfg.beschriftungen.tag,...schema.slice(1)]:schema,1,true)]));
 for (sprache of ['en','de']){
  formular.beschriften(controls,cfg);
  for(const [key,control] of Object.entries(controls)){
   const {inhalt,rahmen}=control.hilfe,[label,info]=rahmen.children[0].children;
   assert(control.input.disabled);assert(!info.disabled);assert.equal(label.htmlFor,control.input.id);
   assert.equal(info.attrs['aria-label'],kataloge[sprache]['ui.field_help.open'].replace('{field}',label.textContent));
   assert(inhalt.children.length>0&&inhalt.children.every(p=>{const t=p.tagName==='IMG'?p.alt:p.textContent;return t&&!/^(field|ui|figure)\./.test(t)}),key);
  }
  assert.equal(controls.tag.hilfe.rahmen.children[0].children[0].textContent,'Unser Messtag');
  // Windstille ohne Richtung (W2, creu 24.12.2026): leeres Richtungsfeld = null, nicht 0; Platzhalter statt Zahl
  controls.richtung.setzen(null);assert.equal(controls.richtung.input.value,'');assert.equal(controls.richtung.lesen(),null);
  assert(['de','en'].map(l=>kataloge[l]['ui.forcing.calm_no_direction']).includes(controls.richtung.input.placeholder??controls.richtung.input.attrs.placeholder));   // Sprache der Erzeugung; Wechsel über data-i18n-placeholder (sprache.js binden)
  controls.richtung.setzen(200);assert.equal(controls.richtung.lesen(),200);
  assert.equal(controls.utc_versatz,undefined);       // kein Eingabefeld (Ortszeit, creu 24.12.2026)
  assert.equal(controls.z0.hilfe.inhalt.children.at(-1).textContent,kataloge[sprache]['field.forcing.z0_m.text']);
 }

 /* Vorlaufbeginn und Bodenmonat wie im Fallbau (Projektleiter 22.12.2026, B4): Rechenbeginn − Vorlaufdauer mit
    Startzeit und UTC-Versatz; Monat in MEZ. Werte gegen antrieb.rechenbeginn/les_fenster (Python) gerechnet. */
 {
  const vb=formular.vorlaufBeginn,bm=formular.bodenMonat;
  // LES 02.03.2026 ab 00 Uhr MESZ (UTC+2), 24 h: Rechenbeginn 01.03. 22 UTC, Vorlauf ab 28.02. 22 UTC = 23 Uhr MEZ → Februar
  assert.equal(vb({tag:'2026-03-02',modus:'les',von:0,bis:18,sonne_ab:null,utc_versatz:2}).toISOString(),'2026-02-28T22:00:00.000Z');
  assert.equal(bm({tag:'2026-03-02',modus:'les',von:0,bis:18,sonne_ab:null,utc_versatz:2}),2);
  // mit Sonnenfenster beginnt die LES ebenfalls um 00 Uhr Ortszeit (rechenbeginn: 2026-03-01 22:00 UTC)
  assert.equal(bm({tag:'2026-03-02',modus:'les',von:9,bis:18,sonne_ab:1.5,utc_versatz:2,breite:50.8,laenge:8.77}),2);
  // 48 h Vorlauf über einen Monatswechsel: LES 02.07. 9 Uhr MESZ → 07 UTC − 48 h = 30.06. 07 UTC → Juni (vorher: Juli)
  assert.equal(vb({tag:'2026-07-02',modus:'les',von:9,bis:18,sonne_ab:null,utc_versatz:2,vorlauf_h:48}).toISOString(),'2026-06-30T07:00:00.000Z');
  assert.equal(bm({tag:'2026-07-02',modus:'les',von:9,bis:18,sonne_ab:null,utc_versatz:2,vorlauf_h:48}),6);
  assert.equal(bm({tag:'2026-07-02',modus:'les',von:9,bis:18,sonne_ab:null,utc_versatz:2,vorlauf_h:24}),7);
  // Oberflächenmodus mit Sonnenfenster: Ende = aufgerundeter Sonnenuntergang (Python les_fenster 50,8/8,77, 01.07.2026:
  // 22 Uhr Ortszeit), Rechenbeginn 01.07. 20 UTC, Vorlauf ab 30.06. 20 UTC → Juni
  assert.equal(vb({tag:'2026-07-01',modus:'oberflaeche',von:9,bis:18,sonne_ab:1.5,utc_versatz:2,breite:50.8,laenge:8.77}).toISOString(),'2026-06-30T20:00:00.000Z');
  // Winter (UTC+1, 01.12.2026): Python les_fenster Ende 17 Uhr → Rechenbeginn 01.12. 16 UTC, Vorlauf ab 30.11. 16 UTC
  assert.equal(vb({tag:'2026-12-01',modus:'oberflaeche',von:9,bis:18,sonne_ab:1.5,utc_versatz:1,breite:50.8,laenge:8.77}).toISOString(),'2026-11-30T16:00:00.000Z');
  assert.equal(bm({tag:'2026-12-01',modus:'oberflaeche',von:9,bis:18,sonne_ab:1.5,utc_versatz:1,breite:50.8,laenge:8.77}),11);
  // ohne Gebietsmitte kein Vorschlag im Oberflächenmodus mit Sonnenfenster; ohne Datum ebenso
  assert.equal(bm({tag:'2026-07-01',modus:'oberflaeche',von:9,bis:18,sonne_ab:1.5,utc_versatz:2}),null);
  assert.equal(bm({tag:'',modus:'les',von:9,bis:18,sonne_ab:null,utc_versatz:2}),null);
  assert.equal(bm({tag:'2026-07-02',modus:'les',von:9,bis:18,sonne_ab:null}),null);   // ohne Serverwert kein Monat
  // Idealtag im Winter mit dem Serverwert UTC+1 (MEZ): Beginn 9 Uhr Ortszeit = 8 Uhr UTC
  assert.equal(vb({tag:'2026-01-15',modus:'les',von:9,bis:18,sonne_ab:null,utc_versatz:1,vorlauf_h:0}).toISOString(),'2026-01-15T08:00:00.000Z');
  assert.equal(kataloge.de['ui.case_form.soil_source.summer_winter'],'(Sommer/Winter)');
  assert.equal(kataloge.en['ui.case_form.soil_source.summer_winter'],'(summer/winter)');
  console.log('Fallformular: Vorlaufbeginn und Bodenmonat wie im Fallbau');
 }

 /* Öffnen und Speichern durchlaufen denselben Assistenten wie die Oberfläche. */
 (async()=>{
  const requests=[];
  // Stufe oben (Teil 4a-C): stufe() statt Erweitert und Kacheln
  let stufe='unterricht';
  const optionen={ablauf:'wissenschaft',stufe:()=>stufe,werte:{standort:'hof',szenario:'ist',modus:'les',
   antrieb:'heute',tag:'2026-07-20',sonne_ab:null,von:8,bis:18,puffer:null,ensemble:3,winddamp:true,minuten:null},
   modell:{szenarien:['ist']},antriebe:[{name:'heute'}],messreihen:[],
   api:async url=>String(url).startsWith('/api/ortszeit')?(sprache==='en'?{utc_versatz:2,kuerzel:'CEST',anzeige:'CEST, UTC+2',umstellungstag:false}:{utc_versatz:2,kuerzel:'MESZ',anzeige:'MESZ, UTC+2',umstellungstag:false}):({...model,rechnen:true,veraenderbar:Object.keys(formular.felder),vorgaben:{vorlauf_verfahren:null},
    mindestwind_vorgabe:{les:0,oberflaeche:0.5,rans:2},
    // wie fallrezept.PUFFERKARTEN und standardfaelle.AUSGABE_ABSTAND_FREI_S (Prüfung in web/tests/test_fallformular_server.py)
    pufferkarten:{literatur:{pufferart:'wind',stufen:[1,1.5,2,2.5,3,4,5,6],vorgabe:2},verkleinert:{pufferart:'gleichmaessig',stufen:[.25,.5,.75,1,1.25,1.5,1.75,2],vorgabe:1}},
    ausgabe_abstaende_s:[3600,1800],ausgabe_abstand_frei:true,boden_praeferenz:['hostrada','try','messung'],boden_vorschlaege:{'7':{monat:7,potsdam:{wert_c:15.93,quelle:'heissler2021, Tab. B-9, S. 193'},
     glocke2025:{werte_c:{bare_soil:{sommer:21.665,winter:12.501}},tiefe_m:2}}}}),
   post:async(path,daten)=>{requests.push({path,daten});return {}},gespeichert:async()=>{}};
  const kopfwerkzeuge=html.slice(html.indexOf('<div class="kopfwerkzeuge">'),html.indexOf('</header>'));
  assert.match(kopfwerkzeuge,/<select id="stufe" data-ihilfe="1">/);   // nur das feste i, parameterHilfe übergeht das Feld
  {const box=kopfwerkzeuge.match(/<label[^>]*id="stufebox"[\s\S]*?<\/label>/)[0];assert.equal((box.match(/class="ibtn/g)||[]).length,1)}
  {// festes i mit data-erkl="?id" und Eintrag in parameter.json: parameterHilfe darf kein zweites anhängen
   const felder=JSON.parse(fs.readFileSync(__dirname+'/../klimacheck_web/parameter.json','utf8')).felder;let n=0;
   for(const id of Object.keys(felder)){if(!html.includes(`data-erkl="?${id}"`))continue;
    const tag=html.match(new RegExp(`<[^>]*id="${id}"[^>]*>`));if(tag){n++;assert.match(tag[0],/data-ihilfe="1"/,id)}}
   assert.equal(n,3)}
  assert(!kopfwerkzeuge.includes('palmexperte'));
  const einfach=await formular.oeffnen(optionen);
  assert.equal(einfach.querySelector('#ff-sprache'),null,'Die Sprachwahl gehört in den Seitenkopf');
  assert.equal(sprachwaehler,0,'Das eingebettete Formular erzeugt keinen weiteren Sprachwähler');
  assert.match(html.slice(html.indexOf('<header'),html.indexOf('</header>')),/<span id="sprachwahl" data-sprachwahl-ohne-neuladen><\/span>/,
   'Zentrale Sprachwahl bleibt vorhanden');
  assert(einfach.querySelector('#ff-palm-expertenmodus').hidden);
  assert.deepEqual(Array.from(einfach.querySelector('#ff-feld-modus').options,o=>o.value),['oberflaeche']);
  assert.deepEqual(Array.from(einfach.querySelector('#ff-standardfall').options,o=>o.value),['','school_lab']);
  einfach.remove();
  let karte={standort:'hof',szenario:'bestand',opendata_import:{},szenarien:['ist','bestand','variante'],
   bestaetigte_kartierungen:['bestand'],kartierung_bestaetigt:{zeit:'2026-12-05'},gebaeude_hoehe:[[0]],zeilen:1,spalten:1};
  const handoff={...optionen,startschritt:'modell',modell:karte,modellAktuell:()=>karte,
   werte:{...optionen.werte,szenario:'bestand'}};
  const ausModellbau=await formular.oeffnen(handoff);
  const auswahl=ausModellbau.querySelector('#ff-szenario'),stand=ausModellbau.querySelector('#ff-modellstand');
  assert.equal(auswahl.value,'bestand');
  assert(!ausModellbau.querySelector('#ff-panel-modell').hidden);
  assert.equal(stand.textContent,kataloge.de['ui.case_form.model_confirmed']);
  const vorschau=ausModellbau.querySelector('canvas');
  assert(!vorschau.hidden);
  auswahl.value='ist';auswahl.dispatchEvent({type:'change'});
  assert.equal(stand.textContent,kataloge.de['ui.case_form.model_import_basis']);
  assert(vorschau.hidden);
  auswahl.value='bestand';auswahl.dispatchEvent({type:'change'});
  ausModellbau.querySelector('#ff-tab-wetter').click();
  karte={...karte,bestaetigte_kartierungen:[],kartierung_bestaetigt:null};
  assert.equal(await formular.oeffnen(handoff),ausModellbau);
  assert(!ausModellbau.querySelector('#ff-panel-modell').hidden);
  assert.equal(stand.textContent,kataloge.de['ui.case_form.model_scenario']);
  assert.equal(requests.length,0,'Die Übergabe startet und speichert keinen Fall');
  ausModellbau.remove();
  stufe='forschung';
  const ohneFreigabe=await formular.oeffnen({...optionen,
   api:async()=>({...await optionen.api(),palm_bearbeiten:false})});
  assert(ohneFreigabe.querySelector('#ff-palm-expertenmodus').hidden);
  assert.deepEqual(Array.from(ohneFreigabe.querySelector('#ff-feld-modus').options,o=>o.value),['oberflaeche','les']);
  assert.deepEqual(Array.from(ohneFreigabe.querySelector('#ff-standardfall').options,o=>o.value),['','school_lab','urban_adaptation']);
  ohneFreigabe.remove();
  const dialog=await formular.oeffnen({...optionen,experte:true});
  assert.equal(dialog.querySelector('#ff-titel').textContent,kataloge.de['ui.palm.title']);
  // Fest eingehängt (Auftrag „Ein Formular“ Teil 2): Abschnitt statt Fenster, ohne Schließen und Verkleinern
  assert.equal(dialog.tagName,'SECTION');assert(dialog.isConnected);assert(!dialog.querySelector('#ff-schliessen')&&!dialog.querySelector('#ff-minimieren'));
  assert(!dialog.querySelector('#ff-panel-rechnung').hidden);
  assert(dialog.querySelector('#ff-palm-expertenmodus').open);
  const modus=dialog.querySelector('#ff-feld-modus');
  assert.deepEqual(Array.from(modus.options,o=>o.value),['oberflaeche','les','rans']);
  assert.deepEqual(Array.from(dialog.querySelector('#ff-standardfall').options,o=>o.value),['','school_lab','urban_adaptation','forest_stand','expert']);
  assert.equal(modus.value,'les');modus.value='rans';modus.dispatchEvent({type:'change'});
  assert(dialog.querySelector('#ff-feld-ensemble').parentElement.hidden);
  // Stufenwechsel oben: dasselbe Formular, Unterricht nur Oberfläche und kein PALM-Abschnitt (Teil 4a-C)
  const weg=name=>{stufe={entdecken:'einfach',unterricht:'unterricht',wissenschaft:'forschung'}[name];dialog.dispatchEvent({type:'kc-stufe'})};
  weg('unterricht');assert.deepEqual(Array.from(modus.options,o=>o.value),['oberflaeche']);
  assert.equal(modus.value,'oberflaeche');assert.equal(dialog.dataset.ablauf,'unterricht');
  assert(dialog.querySelector('#ff-palm-expertenmodus').hidden);
  weg('entdecken');assert(!dialog.querySelector('#ff-fest').hidden);assert(!dialog.querySelector('#ff-szenario').disabled);
  // Datum im Text der Sprache der Oberfläche (creu 26.12.2026): de TT.MM.JJJJ, kein ISO-Datum
  const festText=dialog.querySelector('#ff-fest').textContent;
  assert.match(festText,/Tag \d{2}\.\d{2}\.\d{4}/,festText);assert.doesNotMatch(festText,/\d{4}-\d{2}-\d{2}/,festText);
  weg('wissenschaft');assert(dialog.querySelector('#ff-fest').hidden);
  assert(!dialog.querySelector('#ff-palm-expertenmodus').hidden);
  modus.value='rans';modus.dispatchEvent({type:'change'});
  dialog.querySelector('#ff-tab-pruefen').click();
  dialog.querySelector('#ff-zweck').value='Eigener Entwurf';
  const wetterwerte=dialog.querySelector('#ff-panel-wetter').querySelector('details');
  wetterwerte.open=false;
  await new Promise(r=>setTimeout(r,0));
  assert.match(dialog.querySelector('#ff-ortszeit').textContent,/MESZ, UTC\+2/);
  sprache='en';
  for(const fn of seitenEvents.get('kc-sprache'))fn();
  await new Promise(r=>setTimeout(r,0));
  assert.equal(dialog.querySelector('#ff-sprache'),null,'Sprachwechsel legt keinen zweiten Sprachwähler an');
  // Ortszeit wechselt mit der Sprache ohne neuen Seitenaufruf (creu 24.12.2026)
  assert.match(dialog.querySelector('#ff-ortszeit').textContent,/CEST, UTC\+2/);
  assert.equal(dialog.querySelector('#ff-zweck').value,'Eigener Entwurf');
  assert.equal(modus.value,'rans');
  assert.equal(wetterwerte.open,false);
  assert(dialog.querySelector('#ff-panel-pruefen').querySelectorAll('p').some(p=>p.textContent==='Weather: heute'));
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.length,1);
  assert.equal(requests[0].path,'/api/fall/formular');
  assert.equal(requests[0].daten.ablauf,'wissenschaft');
  assert.equal(requests[0].daten.rechnung.modus,'rans');
  assert.equal(requests[0].daten.rechnung.ensemble,0);
  // Ortszeit (creu 24.12.2026): kein Feld, kein Wert im Rezeptentwurf; angezeigt wird der Serverwert zum Tag
  assert(!('utc_versatz' in requests[0].daten.rechnung));assert(!('richtung_fest' in requests[0].daten));
  assert(!dialog.querySelector('#ff-feld-utc_versatz'));
  // Zeichnung in der aufgeklappten Feldhilfe (creu 24.12.2026): Rechenart → rechenarten, Alternativtext in der Sprache
  const bildModus=dialog.querySelector('#ff-feld-modus-hilfe').querySelector('img');
  assert.match(bildModus.src,/\/groessen\/rechenarten\.svg/);assert.ok(bildModus.alt);
  assert.match(dialog.querySelector('#ff-feld-puffer-hilfe').querySelector('img').src,/\/groessen\/puffer\.svg/);
  assert.match(dialog.querySelector('#ff-ortszeit').textContent,/CEST, UTC\+2/);
  /* Pufferstufe entfällt als Eingabe (DECISIONS W3, Nachtrag B1, creu 23.12.2026; Falltabelle Zeile 26): keine
     Auswahl „Pufferstufe“, kein Kästchen „Pufferstufe verwenden“; der Faktor ist Pflicht (Vorgabe 2,0 vom Server),
     leer = null (Meldung des Servers); ein Wechsel der Rechenart behält den Faktor. */
  assert(!('stufe' in formular.felder));
  assert.equal(JSON.stringify(formular.felder.puffer.slice(1)),'["number",0.25,10]');
  assert(!dialog.querySelector('#ff-feld-stufe'));
  const pf=dialog.querySelector('#ff-feld-puffer');
  assert.equal(pf.type,'number');assert.equal(pf.required,true);assert.equal(pf.disabled,false);
  assert(!pf.parentElement.querySelectorAll('input').some(x=>x.type==='checkbox'));
  assert(!('stufe' in requests[0].daten.rechnung));
  // Start als LES: die Karte „Nach Literatur“ setzt ihre Vorgabe 2 (Pufferkarten, creu 25.12.2026); leer bleibt der Faktor
  // nur außerhalb von LES (dann null, Meldung des Servers)
  assert.equal(requests[0].daten.rechnung.puffer,2);
  pf.value='3.5';
  // Oberfläche: Faktor 0 = schmaler Rand (Teil 4a-B, creu 25.12.2026), Rand statt Pufferfeld; zurück gilt der Faktor wieder
  for(const [m,w] of [['oberflaeche','0'],['les','3.5'],['rans','3.5'],['oberflaeche','0'],['rans','3.5']]){
   modus.value=m;modus.dispatchEvent({type:'change'});assert.equal(pf.value,w,m);
   assert.equal(dialog.querySelector('#ff-rand-oberflaeche').hidden,m!=='oberflaeche',m)}
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.pop().daten.rechnung.puffer,3.5);
  console.log('Fallformular: keine Pufferstufe, Faktor Pflicht und bleibt beim Wechsel der Rechenart');
  /* Pufferkarten (Auftrag „Ein Formular“ Teil 1 Punkt 1, creu 25.12.2026): nur LES, im Schritt Rechnung; „Nach Literatur“ =
     pufferart wind mit Stufen 1 bis 6 (Vorgabe 2), „Maximal verkleinert“ = gleichmäßig 0,25 bis 2 in 0,25 (Vorgabe 1);
     neue LES: winddamp bei beiden Karten ein, kein eigener Schalter; ein Faktor aus der Oberflächenrechnung bleibt als
     eigene Stufe stehen; Oberfläche und RANS: Faktorfeld nach heutiger Regel und pufferart „wind“. */
  const art=dialog.querySelector('#ff-feld-pufferart'),wd=dialog.querySelector('#ff-feld-winddamp');
  const pw=dialog.querySelector('#ff-pufferwahl'),kA=dialog.querySelector('#ff-karte-literatur'),kB=dialog.querySelector('#ff-karte-verkleinert');
  const sA=dialog.querySelector('#ff-stufe-literatur'),sB=dialog.querySelector('#ff-stufe-verkleinert');
  modus.value='rans';modus.dispatchEvent({type:'change'});assert(pw.hidden);assert(art.parentElement.hidden);assert(!pf.parentElement.hidden);
  modus.value='les';modus.dispatchEvent({type:'change'});
  assert(!pw.hidden);assert(art.parentElement.hidden);assert(pf.parentElement.hidden);assert(wd.parentElement.hidden);
  assert.equal(dialog.querySelector('#ff-panel-rechnung').children.indexOf(pw),dialog.querySelector('#ff-panel-rechnung').children.indexOf(modus.parentElement.parentElement)+1);
  assert.deepEqual(Array.from(sA.options,o=>+o.value),[1,1.5,2,2.5,3,3.5,4,5,6]);   // 3,5 aus der Oberflächenrechnung bleibt
  assert.match(sA.options[5].textContent,/own value/);
  assert.deepEqual(Array.from(sB.options,o=>+o.value),[.25,.5,.75,1,1.25,1.5,1.75,2]);
  assert.deepEqual([kA.checked,sA.value,sB.value],[true,'3.5','1']);
  const hilfeA=dialog.querySelector('#ff-karte-literatur-hilfe'),hilfeB=dialog.querySelector('#ff-karte-verkleinert-hilfe');
  const infoA=kA.parentElement.querySelector('button'),infoB=kB.parentElement.querySelector('button');
  assert(hilfeA.hidden&&hilfeB.hidden,'Ausführliche Kartenerklärungen sind zunächst eingeklappt');
  for(const [id,key] of [['literatur','literature'],['verkleinert','reduced']]){
   const kurz=dialog.querySelector('#ff-kartentext-'+id).textContent;
   assert.equal(kurz,kataloge.en['ui.case_form.buffer_card.'+key+'.short']);
   assert.equal(kurz.split(/[.!?](?:\s|$)/).filter(s=>s.trim()).length,1,'Je Karte genau ein Erklärungssatz');
  }
  infoA.onclick();assert(!hilfeA.hidden);assert.equal(infoA.attrs['aria-expanded'],'true');
  infoA.onclick();assert(hilfeA.hidden);assert.equal(infoA.attrs['aria-expanded'],'false');
  infoB.onclick();assert(!hilfeB.hidden);assert.equal(hilfeB.children[0].textContent,kataloge.en['ui.case_form.buffer_card.reduced.text']);
  infoB.onclick();assert(hilfeB.hidden);
  for(sprache of ['de','en']){
   for(const fn of seitenEvents.get('kc-sprache'))fn();
   await new Promise(resolve=>setTimeout(resolve,0));
   assert.equal(dialog.querySelector('#ff-kartentext-literatur').textContent,kataloge[sprache]['ui.case_form.buffer_card.literature.short']);
   assert.equal(dialog.querySelector('#ff-kartentext-verkleinert').textContent,kataloge[sprache]['ui.case_form.buffer_card.reduced.short']);
   assert(hilfeA.hidden&&hilfeB.hidden,'Sprachwechsel hält die Erklärungen eingeklappt');
   infoB.onclick();assert.equal(hilfeB.children[0].textContent,kataloge[sprache]['ui.case_form.buffer_card.reduced.text']);infoB.onclick();
  }
  kB.checked=true;kB.dispatchEvent({type:'change'});sB.value='0.5';sB.dispatchEvent({type:'change'});
  assert.equal(dialog.querySelector('#ff-kartenzusatz-verkleinert').textContent,kataloge.en['ui.case_form.buffer_card.reduced.test_0_5']);
  assert.equal(dialog.querySelector('#ff-kartenzusatz-verkleinert').parentElement,hilfeB);
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  let gesendet=requests.pop().daten.rechnung;
  assert.deepEqual([gesendet.pufferart,gesendet.winddamp,gesendet.puffer,gesendet.fft_unten],['gleichmaessig',true,0.5,null]);
  kA.checked=true;kA.dispatchEvent({type:'change'});
  assert.match(hilfeA.children[0].textContent,/factor 3\.5 is 70 %/);
  // Korrektur creu 25.12.2026: „aus Zeitgründen … % davon“ nur unter Faktor 5; 5 = volle Breite, 6 = breiter (eigene Texte)
  const kartentextA=w=>{sA.value=w;sA.dispatchEvent({type:'change'});assert.equal(dialog.querySelector('#ff-kartentext-literatur').textContent,kataloge.en['ui.case_form.buffer_card.literature.short']);return hilfeA.children[0].textContent};
  assert.equal(kartentextA('2'),kataloge.en['ui.case_form.buffer_card.literature.text'].replace('{factor}','2').replace('{percent}','40'));
  assert.match(kartentextA('2'),/To save time/);
  assert.equal(kartentextA('5'),kataloge.en['ui.case_form.buffer_card.literature.text_full']);
  assert.doesNotMatch(kartentextA('5'),/To save time|%/);
  assert.equal(kartentextA('6'),kataloge.en['ui.case_form.buffer_card.literature.text_wider'].replace('{factor}','6').replace('{percent}','120'));
  assert.doesNotMatch(kartentextA('6'),/To save time/);
  kartentextA('3.5');
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  gesendet=requests.pop().daten.rechnung;
  assert.deepEqual([gesendet.pufferart,gesendet.winddamp,gesendet.puffer],['wind',true,3.5]);   // neue LES: winddamp ein
  assert.equal(dialog.querySelector('#ff-puffer-winddamp').textContent,kataloge.en['ui.case_form.buffer_card.winddamp_on']);
  modus.value='oberflaeche';modus.dispatchEvent({type:'change'});
  assert.deepEqual([art.value,pf.value,pw.hidden],['wind','0',true]);   // Oberfläche: schmaler Rand (Teil 4a-B)
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  gesendet=requests.pop().daten.rechnung;
  assert.deepEqual([gesendet.pufferart,gesendet.puffer],['wind',0]);
  modus.value='rans';modus.dispatchEvent({type:'change'});                   // Stand für die folgenden Prüfungen
  assert.equal(kataloge.en['field.simulation.buffer_type.title'],'Buffer type');
  console.log('Fallformular: Pufferkarten nur bei LES, verkleinert mit winddamp ein, Faktor bleibt beim Wechsel');
  /* Vorlauf-Luft (DECISIONS 21.12., S0-4; Projektleiter 21.12.2026): leere Auswahl = Vorgabe nach Antriebsart
     (null im Rezept), Text der Vorgabe wechselt mit dem Wetter (Messreihe wettergang, Idealtag extreme);
     Optionen über die Katalogschlüssel (der Prüfrahmen beschriftet gebundene Optionen nicht neu). */
  const vorlauf=dialog.querySelector('#ff-feld-vorlauf_verfahren');
  assert.deepEqual(Array.from(vorlauf.options,o=>o.value),['','extreme','wettergang']);
  assert.deepEqual(Array.from(vorlauf.options.slice(1),o=>o.textContent),
   [kataloge.de['ui.case_form.spinup_air.extreme'],kataloge.de['ui.case_form.spinup_air.weather_course']]);
  assert.equal(vorlauf.value,'');
  assert.equal(requests[0].daten.rechnung.vorlauf_verfahren,null);
  const wetter=dialog.querySelector('#ff-wetter'),vorgabeText=()=>vorlauf.options[0].textContent;
  assert.equal(vorgabeText(),kataloge.en['ui.case_form.spinup_air.default_ideal']);
  wetter.value='reihe:r1';wetter.dispatchEvent({type:'change'});
  assert.equal(vorgabeText(),kataloge.en['ui.case_form.spinup_air.default_series']);
  wetter.value='heute';wetter.dispatchEvent({type:'change'});
  assert.equal(vorgabeText(),kataloge.en['ui.case_form.spinup_air.default_ideal']);
  vorlauf.value='extreme';await dialog.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.pop().daten.rechnung.vorlauf_verfahren,'extreme');   // eigene Wahl bleibt erhalten
  vorlauf.value='';
  /* Bodenquelle (DECISIONS S0-5, Projektleiter 22.12.2026): beim Idealtag leer (null im Rezept) und gesperrt
     (Potsdam automatisch); bei Messreihen Vorauswahl nach Präferenz; Handwert mit tiefster Temperatur, Begründung und Vorschlägen für den Monat des
     Vorlaufbeginns (Tag 20.07. → Vorlauf ab 19.07. → Juli). */
  const bq=dialog.querySelector('#ff-feld-boden_quelle'),tief=dialog.querySelector('#ff-feld-boden_tief_c'),
   grund=dialog.querySelector('#ff-feld-boden_begruendung'),vorschlag=dialog.querySelector('#ff-boden-vorschlag');
  assert.deepEqual(Array.from(bq.options,o=>o.value),['','hostrada','try','messung','handwert']);
  assert.equal(requests[0].daten.rechnung.boden_quelle,null);
  assert.equal(requests[0].daten.rechnung.boden_tief_c,null);
  assert.equal(bq.disabled,true);
  wetter.value='reihe:r1';wetter.dispatchEvent({type:'change'});
  assert.equal(bq.disabled,false);
  assert.equal(bq.value,'hostrada');                      // Vorauswahl nach Präferenz nur im Formular
  assert.equal(vorschlag.textContent,'');
  bq.value='handwert';bq.dispatchEvent({type:'change'});
  assert.match(vorschlag.textContent,/15\.93/);
  assert.match(vorschlag.textContent,/bare_soil 21\.665\/12\.501/);
  tief.value='9';grund.value=' Erdsonde am Ort ';
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  const boden=requests.pop().daten.rechnung;
  assert.deepEqual([boden.boden_quelle,boden.boden_tief_c,boden.boden_begruendung],['handwert',9,'Erdsonde am Ort']);
  wetter.value='heute';wetter.dispatchEvent({type:'change'});
  assert.equal(bq.disabled,true);
  assert.deepEqual([bq.value,tief.value,grund.value],['','','']);
  /* Mindestwind (DECISIONS W1): nur bei Messreihen als Frage sichtbar; leer = Vorgabe der Rechenart (null im
     Rezept), der Hinweis nennt den Wert der gewählten Rechenart (LES 0, Oberfläche 0,5, RANS 2 m/s). */
  const wm=dialog.querySelector('#ff-feld-wind_min'),wmText=dialog.querySelector('#ff-windmin-vorgabe');
  assert.equal(wm.parentElement.hidden,true);
  assert.equal(wmText.textContent,'');
  wetter.value='reihe:r1';wetter.dispatchEvent({type:'change'});
  assert.equal(wm.parentElement.hidden,false);
  assert.equal(wm.disabled,true);                                          // Vorgabe angekreuzt
  assert.equal(wmText.textContent,kataloge.en['ui.display.wind_matches'].replace('{speed}','2'));
  const modusfeld=dialog.querySelector('#ff-feld-modus');
  /* Ergänzung F2 (23.12.2026): bei LES ausgeblendet, gesendeter Wert null (LES rechnet mit dem gemessenen Wind). */
  modusfeld.value='les';modusfeld.dispatchEvent({type:'change'});
  assert.equal(wm.parentElement.hidden,true);
  assert.equal(wmText.textContent,'');
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.pop().daten.rechnung.wind_min,null);
  modusfeld.value='oberflaeche';modusfeld.dispatchEvent({type:'change'});
  assert.equal(wm.parentElement.hidden,false);
  assert.equal(wmText.textContent,kataloge.en['ui.display.wind_matches'].replace('{speed}','0.5'));
  const wmAuto=wm.parentElement.children.find(k=>k.children?.some(x=>x.type==='checkbox')).children.find(x=>x.type==='checkbox');
  wmAuto.checked=false;wmAuto.onchange();wm.value='2';
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.pop().daten.rechnung.wind_min,2);                // Oberfläche: eigener Wert
  modusfeld.value='les';modusfeld.dispatchEvent({type:'change'});
  assert.equal(wm.parentElement.hidden,true);
  await dialog.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.pop().daten.rechnung.wind_min,null);             // nach Wechsel auf LES geleert
  modusfeld.value='rans';modusfeld.dispatchEvent({type:'change'});
  wetter.value='heute';wetter.dispatchEvent({type:'change'});
  assert.equal(wm.parentElement.hidden,true);
  /* Korrekturauftrag S1 (Punkt 3): ein vom Unterrichtsprofil gesperrter wind_min wird bei LES nicht geleert,
     sondern unverändert gesendet (wie profile.js); bei veränderbarem Feld weiter null. */
  for(const [frei,erwartet] of [[false,0],[true,null]]){
   const gesperrt=await formular.oeffnen({...optionen,werte:{...optionen.werte,wind_min:0},
    api:async()=>({...(await optionen.api()),veraenderbar:Object.keys(formular.felder).filter(k=>frei||k!=='wind_min')})});
   const w=gesperrt.querySelector('#ff-wetter');
   w.value='reihe:r1';w.dispatchEvent({type:'change'});
   const m=gesperrt.querySelector('#ff-feld-modus');m.value='les';m.dispatchEvent({type:'change'});
   assert.equal(gesperrt.querySelector('#ff-feld-wind_min').parentElement.hidden,true);
   gesperrt.querySelector('#ff-tab-pruefen').click();
   const anzahl=requests.length;
   await gesperrt.querySelector('form').onsubmit({preventDefault(){}});
   assert.equal(requests.length,anzahl+1);
   assert.equal(requests.pop().daten.rechnung.wind_min,erwartet,`frei=${frei}`);
   gesperrt.remove();
  }
  /* Feste Richtung des Falls (Grundsatz W2, creu 24.12.2026): genau dann sichtbar und Pflicht, wenn der Server für
     die gewählte Reihe Bedarf meldet (/api/messreihe/richtung_bedarf); dann im Body richtung_fest, sonst nichts. */
  for(const bedarf of [true,false]){
   const abrufe=[];
   const rf=await formular.oeffnen({...optionen,api:async url=>{abrufe.push(String(url));
    return String(url).startsWith('/api/messreihe/richtung_bedarf')?{benoetigt:bedarf}:optionen.api(url)}});
   const w=rf.querySelector('#ff-wetter');w.value='reihe:r1';w.dispatchEvent({type:'change'});
   await new Promise(r=>setTimeout(r,0));
   assert(abrufe.some(u=>u.startsWith('/api/messreihe/richtung_bedarf?id=r1&standort=hof&tag=2026-07-20')),abrufe.join(' '));
   const feld=rf.querySelector('#ff-feld-richtung_fest');
   assert.equal(feld.parentElement.hidden,!bedarf);assert.equal(feld.required,bedarf);
   if(bedarf)feld.value='200';
   rf.querySelector('#ff-tab-pruefen').click();
   await rf.querySelector('form').onsubmit({preventDefault(){}});
   const gesendet=requests.pop().daten;
   assert.equal(gesendet.richtung_fest,bedarf?200:undefined);assert(!('richtung_fest' in gesendet.rechnung));
   rf.remove();
  }
  /* Standardfall: im Unterricht nur das Schülerlabor (die Stadt rechnet LES, nur in Forschung, Teil 4a-C), setzt die
     Rechenart, nur standard_case im Rezept. */
  stufe='unterricht';
  const schule=await formular.oeffnen({...optionen,ablauf:'unterricht'});
  assert.equal(schule.querySelector('#ff-aktion-ansehen').textContent,'View study area');
  const wahl=schule.querySelector('#ff-standardfall');
  assert.deepEqual(Array.from(wahl.options,o=>o.value),['','school_lab']);
  for(sprache of ['de','en']){
   for(const fn of seitenEvents.get('kc-sprache'))fn();
   await new Promise(resolve=>setImmediate(resolve));
   const text=wahl.parentElement.children.at(-1).children[0].textContent;
   assert(text.includes(sprache==='de'?'beim Speichern':'when it is saved'),text);
   assert(text.includes(sprache==='de'?'Erzeugte PALM-Eingabewerte':'Generated PALM inputs'),text);
   assert.deepEqual(Array.from(wahl.options,o=>o.value),['','school_lab'],'Sprachwechsel erhält die Standardfallauswahl');
  }
  wahl.value='school_lab';wahl.dispatchEvent({type:'change'});
  assert.equal(schule.querySelector('#ff-feld-modus').value,'oberflaeche');
  schule.querySelector('#ff-tab-pruefen').click();
  assert.match(schule.querySelector('#ff-pruefen-zeit').textContent,/24 h (?:spin-up|bis)/);
  await schule.querySelector('form').onsubmit({preventDefault(){}});
  assert.equal(requests.length,2);
  assert.deepEqual(JSON.parse(JSON.stringify(requests[1].daten.rechnung.palm)),{standard_case:'school_lab'});
  assert.equal(requests[1].daten.rechnung.modus,'oberflaeche');
  console.log('Fallformular: Standardfall im Unterricht gewählt und gespeichert');
  stufe='forschung';
  /* Rezept bearbeiten (Auftrag „Ein Formular“ Teil 1 Punkte 1, 4, 5 und 7, creu 25.12.2026): ein Faktor außerhalb der
     Stufen und winddamp aus bleiben stehen, fft_unten geht unverändert mit (fehlte bis 25.12. in FELDER und lesen()),
     der Abstand der Ausgaben steht bei LES in den Grundeinstellungen (mit palm_bearbeiten in Minuten frei, ohne das
     Recht 60 oder 30 Minuten), Prüfen zeigt beim Sonnenfenster die Stunden des Servers statt von–bis. */
  const vorlage={fall:'kc_alt',sha256:'s1',palm_freigabe:false,wetter:null,
   rezept:{projekt:{kennung:'hof',szenario:'ist',domain:'d'},eingaben:{antrieb_reihe:null},laufkennzeichnung:{zweck:null,tags:null},notizen:{},
    rechnung:{tag:'2015-07-10',modus:'les',von:9,bis:18,sonne_ab:1.5,puffer:2.25,pufferart:'wind',winddamp:false,kontext:0,transpiration:true,
     baeume_weglassen:true,fft_anpassung:'kleiner',fft_unten:{x:1},ensemble:0,minuten:null,hmax:null,wind_min:null,vorlauf_verfahren:null,
     boden_quelle:null,boden_tief_c:null,boden_begruendung:null,palm:{output_interval_s:1800}}}};
  const fensterAbruf=[];
  const vorlageApi=frei=>async url=>{const u=String(url);
   if(u.startsWith('/api/ortszeit')&&u.includes('modus=')){fensterAbruf.push(u);return {utc_versatz:2,kuerzel:'CEST',anzeige:'CEST, UTC+2',umstellungstag:false,rechenfenster:{von:0,bis:22,sonnenfenster:true,dauer_s:79200}}}
   const m=await optionen.api(url);return u.startsWith('/api/fall/formular')?{...m,palm_bearbeiten:frei}:m};
  for(const frei of [true,false]){
   const be=await formular.oeffnen({...optionen,ablauf:'wissenschaft',vorlage,api:vorlageApi(frei)});
   const sA=be.querySelector('#ff-stufe-literatur');
   assert.equal(sA.value,'2.25');assert.match(sA.options.find(o=>o.value==='2.25').textContent,/from the template/);
   assert.equal(be.querySelector('#ff-puffer-winddamp').textContent,kataloge.en['ui.case_form.buffer_card.winddamp_off_template']);
   const ab=be.querySelector('#ff-ausgabeabstand');assert(!ab.parentElement.hidden);
   if(frei){assert.equal(ab.type,'number');assert.equal(ab.value,'30')}
   else{assert.deepEqual(Array.from(ab.options,o=>o.value),['','1800']);assert.equal(ab.value,'1800')}
   be.querySelector('#ff-tab-pruefen').click();await new Promise(r=>setImmediate(r));
   assert(fensterAbruf.at(-1).includes('modus=les')&&fensterAbruf.at(-1).includes('sonne_ab=1.5'),fensterAbruf.at(-1));
   const zeit=be.querySelector('#ff-pruefen-zeit').textContent;
   assert.match(zeit,/0–22/);assert.doesNotMatch(zeit,/9–18/);
   await be.querySelector('form').onsubmit({preventDefault(){}});
   const g=requests.pop().daten;
   assert.equal(g.fall,'kc_alt');
   assert.deepEqual(JSON.parse(JSON.stringify([g.rechnung.puffer,g.rechnung.pufferart,g.rechnung.winddamp,g.rechnung.fft_anpassung,g.rechnung.fft_unten,g.rechnung.palm])),
    [2.25,'wind',false,'kleiner',{x:1},{output_interval_s:1800}]);
   be.remove();
  }
  /* Knopf „Mit größerem Puffer neu anlegen“ (Korrektur creu 25.12.2026): nächste Stufe, fft_unten der Vorlage geht nicht
     mit, sonst verkleinert „Weiter nach unten“ den größeren Puffer wieder; „Rezept bearbeiten“ (oben) behält es. */
  {const gr=await formular.oeffnen({...optionen,ablauf:'wissenschaft',vorlage,pufferStufe:2.5,api:vorlageApi(false)});
   assert.equal(gr.querySelector('#ff-stufe-literatur').value,'2.5');
   gr.querySelector('#ff-tab-pruefen').click();await new Promise(r=>setImmediate(r));
   await gr.querySelector('form').onsubmit({preventDefault(){}});
   const g=requests.pop().daten;
   assert.deepEqual(JSON.parse(JSON.stringify([g.fall,g.rechnung.puffer,g.rechnung.fft_anpassung,g.rechnung.fft_unten])),['kc_alt',2.5,'kleiner',null]);
   gr.remove();}
  console.log('Fallformular: Vorlage behält Faktor, winddamp und fft_unten; Abstand der Ausgaben; Stunden im Prüfen-Schritt');
  /* Fest eingehängt (Auftrag „Ein Formular“ Teil 2, creu 25.12.2026): im Ort der Hauptseite, ohne Schließen; bleibt
     nach dem Speichern stehen; Szenariowechsel der Hauptseite verwirft keine Eingaben; ein anderes Projekt verwirft
     geänderte Eingaben nur nach Rückfrage (bei Ablehnung keine zweite Frage für dasselbe Ziel beim automatischen
     Einhängen); neue Fälle mit dem Wetter des Servers; „Neuer Fall“ bei einer Vorlage; neue Wetterliste der Hauptseite;
     Werkzeuge der Hauptseite im Schritt Wetter; Lernpfad-Fenster mit eigener id daneben. */
  {const ort=el('div');document.body.append(ort);
   let karteZ={standort:'hof',szenario:'ist',szenarien:['ist','plan']};
   const fragen=[];let antwort=false,neuGerufen=0,wetterMeldungen=0;
   const anhang=el('div');anhang.id='wetterwerkzeuge';
   const fest={...optionen,ort,werte:{standort:'hof',szenario:'ist'},modell:karteZ,modellAktuell:()=>karteZ,still:true,
    bestaetigen:async t=>{fragen.push(t);return antwort},wetterAnhang:anhang,wetterGeaendert:()=>{wetterMeldungen++},
    antriebe:[{name:'heute'},{name:'heisser_tag'}],messreihen:[],
    api:async url=>String(url).startsWith('/api/fall/formular')?{...await optionen.api(url),wetter_vorgabe:{antrieb:'heisser_tag',antrieb_reihe:null}}:optionen.api(url)};
   const f1=await formular.oeffnen(fest);
   assert.equal(f1.parentElement,ort);assert.equal(f1.tagName,'SECTION');assert(!f1.querySelector('#ff-schliessen')&&!f1.querySelector('#ff-neuerfall'));
   assert.equal(f1.querySelector('#ff-wetter').value,'heisser_tag');                       // Entscheidung (9): Wetter vom Server
   assert.equal(f1.querySelector('#ff-panel-wetter').children.includes(anhang),true);assert(wetterMeldungen>=1);
   // Speichern: bleibt stehen, nicht mehr geändert
   f1.querySelector('form').dispatchEvent({type:'input'});assert.equal(f1.dataset.geaendert,'true');
   f1.querySelector('#ff-tab-pruefen').click();await new Promise(r=>setImmediate(r));
   await f1.querySelector('form').onsubmit({preventDefault(){}});
   assert.equal(requests.pop().daten.antrieb,'heisser_tag');
   assert(f1.isConnected);assert.equal(f1.dataset.geaendert,'false');assert.equal(ort.children.includes(f1),true);
   // Prüfbericht C3 (creu 25.12.2026): Eingabe während des Speicherns bleibt ungespeichert; ohne neue Eingabe sauber
   {const laufend=f1.querySelector('form').onsubmit({preventDefault(){}});
    f1.querySelector('form').dispatchEvent({type:'input'});await laufend;requests.pop();
    assert.equal(f1.dataset.geaendert,'true');
    await f1.querySelector('form').onsubmit({preventDefault(){}});requests.pop();assert.equal(f1.dataset.geaendert,'false');
    console.log('Fallformular: Eingabe während des Speicherns bleibt ungespeichert')}
   // Szenariowechsel der Hauptseite: dasselbe Formular, Eingabe bleibt
   const kf=f1.querySelector('#ff-feld-kontext');kf.value='35';f1.querySelector('form').dispatchEvent({type:'input'});
   karteZ={...karteZ,szenario:'plan'};
   assert.equal(await formular.oeffnen(fest),f1);
   assert.equal(f1.querySelector('#ff-szenario').value,'plan');assert.equal(kf.value,'35');assert.equal(fragen.length,0);
   // Neue Wetterliste der Hauptseite: neue Option gewählt
   f1.dispatchEvent({type:'kc-wetterliste',detail:{antriebe:[{name:'heute'},{name:'heisser_tag'},{name:'eigen'}],wahl:'eigen'}});
   assert.equal(f1.querySelector('#ff-wetter').value,'eigen');
   // Anderes Projekt mit geänderten Eingaben: Rückfrage; abgelehnt → bleibt, zweites automatisches Einhängen fragt nicht
   const anderes={...fest,werte:{standort:'fremd',szenario:'ist'}};
   assert.equal(await formular.oeffnen(anderes),f1);assert.equal(fragen.length,1);assert.match(fragen[0],/hof/);
   assert.equal(await formular.oeffnen(anderes),f1);assert.equal(fragen.length,1);
   assert.equal(f1.querySelector('.ff-status')?.textContent??f1.querySelector('form').children.find(k=>k.attrs?.role==='status').textContent,
    kataloge[sprache]['ui.case_form.other_project'].replace('{project}','hof'));
   // Ausdrücklicher Einstieg (nicht still): erneut fragen; zugestimmt → neues Formular für das andere Projekt
   antwort=true;const f2=await formular.oeffnen({...anderes,still:false});
   assert.notEqual(f2,f1);assert.equal(fragen.length,2);assert.equal(f1.isConnected,false);assert.equal(f2.dataset.projekt,'fremd');
   // Ohne Änderungen kein Fragen; Vorlage zeigt „Neuer Fall“
   const be=await formular.oeffnen({...fest,vorlage,neuerFall:()=>{neuGerufen++}});
   assert.equal(fragen.length,2);assert.equal(be.querySelector('#ff-panel-wetter').children.includes(anhang),false);
   const nf=be.querySelector('#ff-neuerfall');assert.equal(nf.textContent,kataloge[sprache]['ui.case_form.new_case']);nf.click();assert.equal(neuGerufen,1);
   // Lernpfad-Fenster daneben: eigene id, das Formular bleibt
   const lp=formular.lernpfadOeffnen({werte:{standort:'hof',szenario:'ist'},aktuell:()=>({standort:'hof',szenario:'ist'})},{titel:'Kurs',einleitung:'',schritte:[{baustein:'ueberblick',titel:'Start',text:''}],beschriftungen:{}});
   assert.equal(lp.id,'lernpfadfenster');assert.equal(document.getElementById('fallformular'),be);assert(lp.querySelector('#ff-lp-titel'));
   lp.remove();be.remove();ort.remove();}
  console.log('Fallformular: fest eingehängt, bleibt nach dem Speichern, Szenario ohne Verlust, Rückfrage beim Projektwechsel, Neuer Fall, Lernpfad getrennt');
  /* Ein Formular Teil 3 A und C (creu 25.12.2026): Tags der Reihe vorn in der Auswahl, ohne Tag wie bisher; nur die
     Verwaltung ändert sie (ctx.reiheTagsSpeichern), alle anderen sehen sie; Enter speichert nur die Tags. Im festen
     Profil (pufferart nicht veränderbar) ist keine Pufferkarte anwählbar, auch die gewählte nicht. */
  {assert.equal(formular.reiheName({name:'dach',tags:[]}),'dach');assert.equal(formular.reiheName({name:'dach'}),'dach');
   assert.equal(formular.reiheName({name:'dach',tags:['hitze','schule']}),'hitze, schule · dach');
   const reihen=()=>[{id:'r1',name:'dach',tags:['hitze'],tage:['2026-07-20'],station:'S',zuordnung_fehlt:false},
    {id:'r2',name:'hof2',tags:[],tage:['2026-07-20'],station:'S',zuordnung_fehlt:true}];
   const gespeichert=[];
   for(const admin of [false,true]){
    const f=await formular.oeffnen({...optionen,messreihen:reihen(),
     reiheTagsSpeichern:admin?async(id,tags)=>{gespeichert.push([id,tags]);return {id,tags:tags.split(',').map(t=>t.trim().toLowerCase()).filter(Boolean)}}:null});
    const w=f.querySelector('#ff-wetter'),box=f.querySelector('#ff-reihetags');
    assert.deepEqual(Array.from(w.options.slice(-2),o=>o.textContent),
     ['hitze · dach','hof2 – '+kataloge[sprache]['ui.case_form.series_assignment_missing']]);
    assert(box.hidden);w.value='reihe:r1';w.onchange();assert(!box.hidden);
    if(!admin){assert(!f.querySelector('#ff-reihe-tags'));
     assert.equal(box.children[0].textContent,kataloge[sprache]['ui.case_form.series_tags.show'].replace('{tags}','hitze'))}
    else{const input=f.querySelector('#ff-reihe-tags');assert.equal(input.value,'hitze');
     input.value='Hitze, Dach';let verhindert=false;const n=requests.length;input.dispatchEvent({type:'keydown',key:'Enter',preventDefault(){verhindert=true}});
     await new Promise(r=>setImmediate(r));
     assert(verhindert);assert.deepEqual(gespeichert,[['r1','Hitze, Dach']]);assert.equal(requests.length,n);   // kein Fall gespeichert
     assert.equal(w.options.find(o=>o.value==='reihe:r1').textContent,'hitze, dach · dach');
     assert.equal(input.value,'hitze, dach')}
    f.remove()}
   // Zuordnungsweg: echte Wetterauswahl und tatsächliche Sichtbarkeitsfunktion hängen zusammen.
   {let f=null,reihen=[{id:'alt',name:'Alt-Reihe',tage:['2026-07-20'],station:'Umgebung',zuordnung_fehlt:true}];
    const zeile={style:{}},knopf={},zuordnung=vm.createContext({$:id=>id==='reihezuordnenzeile'?zeile:knopf,
     KCProfil:{recht:()=>true},reiheWahl:()=>reihen.find(r=>'reihe:'+r.id===f?.querySelector('#ff-wetter')?.value)});
    const a=html.indexOf('function reiheZuordnenZeigen()'),b=html.indexOf('function reiheLageart()',a);
    vm.runInContext(html.slice(a,b),zuordnung);
    f=await formular.oeffnen({...optionen,messreihen:reihen,wetterGeaendert:()=>zuordnung.reiheZuordnenZeigen()});
    const w=f.querySelector('#ff-wetter');
    assert(!w.options.find(o=>o.value==='reihe:alt').disabled,'Auswahl zur Zuordnung bleibt erreichbar');
    w.value='reihe:alt';w.onchange();
    assert.equal(zeile.style.display,'flex');assert.equal(knopf.hidden,false);
    const zweck=f.querySelector('#ff-zweck');zweck.value='Antrieb aus der Umgebung';
    const n=requests.length;
    await f.querySelector('form').onsubmit({preventDefault(){}});
    assert.equal(requests.length,n,'Vor der Zuordnung wird kein Fallrezept gesendet');
    assert.equal(f.querySelectorAll('p').find(p=>p.className==='ff-status').textContent,kataloge[sprache]['ui.case_form.series_assignment_required']);
    // Nach erfolgreichem Zuordnen lädt die Hauptseite die Liste und sendet dieses tatsächliche Ereignis.
    reihen=[{...reihen[0],zuordnung_fehlt:false,standort:'hof'}];
    f.dispatchEvent({type:'kc-wetterliste',detail:{messreihen:reihen,wahl:'reihe:alt'}});
    assert.equal(w.value,'reihe:alt');assert.equal(zeile.style.display,'none');
    assert.equal(f.querySelectorAll('p').find(p=>p.className==='ff-status').textContent,'','Zuordnungshinweis nach erfolgreichem Neuladen entfernt');
    assert.equal(zweck.value,'Antrieb aus der Umgebung','Wetterliste erhält sonstige Falleingaben');
    f.querySelector('#ff-tab-pruefen').click();await new Promise(r=>setImmediate(r));
    await f.querySelector('form').onsubmit({preventDefault(){}});
    assert.equal(requests.length,n+1);
    assert.equal(requests.at(-1).daten.antrieb_reihe,'alt');
    assert.equal(requests.at(-1).daten.zweck,'Antrieb aus der Umgebung');
    f.remove();}
   console.log('Fallformular: Zuordnungsreihe auswählbar, Dialog erreichbar, Speichern erst nach Neuladen der Zuordnung');
   // Prüfbericht C6 (creu 25.12.2026): ändert die Wetterwahl das Datum, wird die Ortszeit zum neuen Tag neu bestimmt,
   // auch über kc-wetterliste
   {const tage=[];
    const f=await formular.oeffnen({...optionen,messreihen:[{id:'r3',name:'winter',tags:[],tage:['2015-01-10','2015-01-12'],station:'S',zuordnung_fehlt:false}],
     api:async url=>{const u=String(url);if(u.startsWith('/api/ortszeit')&&!u.includes('modus='))tage.push(new URLSearchParams(u.split('?')[1]).get('tag'));return optionen.api(url)}});
    const w=f.querySelector('#ff-wetter'),tag=f.querySelector('#ff-feld-tag');
    w.value='reihe:r3';w.onchange();await new Promise(r=>setImmediate(r));
    assert.equal(tag.value,'2015-01-12');assert.equal(tage.at(-1),'2015-01-12');
    f.dispatchEvent({type:'kc-wetterliste',detail:{messreihen:[{id:'r3',name:'winter',tags:[],tage:['2015-01-10','2015-01-12'],station:'S',zuordnung_fehlt:false},
     {id:'r4',name:'sommer',tags:[],tage:['2016-08-01'],station:'S',zuordnung_fehlt:false}],wahl:'reihe:r4'}});
    await new Promise(r=>setImmediate(r));
    assert.equal(tag.value,'2016-08-01');assert.equal(tage.at(-1),'2016-08-01');
    f.remove();console.log('Fallformular: Datum aus der Wetterwahl bestimmt die Ortszeit neu')}
   // Bodenquelle folgt dem Wetter (creu 27.12.2026): TRY-Reihe „try“, HOSTRADA-Reihe „hostrada“, eigene Reihe nach
   // Präferenz; eine selbst gewählte Bodenquelle bleibt beim Wetterwechsel
   {const reihe=(id,art)=>({id,name:id,tags:[],tage:['2015-07-10'],station:'S',zuordnung_fehlt:false,quelle_art:art});
    const f=await formular.oeffnen({...optionen,neu:true,werte:{...optionen.werte,modus:'oberflaeche',antrieb:null,antrieb_reihe:'t1'},
     messreihen:[reihe('t1','TRY'),reihe('h1','HOSTRADA'),reihe('e1','Station')]});
    const w=f.querySelector('#ff-wetter'),bq=f.querySelector('#ff-feld-boden_quelle');
    assert.equal(w.value,'reihe:t1');assert.equal(bq.value,'try');
    w.value='reihe:h1';w.dispatchEvent({type:'change'});assert.equal(bq.value,'hostrada');
    w.value='reihe:e1';w.dispatchEvent({type:'change'});assert.equal(bq.value,'hostrada');   // eigene Reihe: Präferenz
    w.value='reihe:t1';w.dispatchEvent({type:'change'});assert.equal(bq.value,'try');
    bq.value='messung';bq.dispatchEvent({type:'change'});
    w.value='reihe:h1';w.dispatchEvent({type:'change'});assert.equal(bq.value,'messung','selbst gewählt bleibt');
    f.remove();console.log('Fallformular: Bodenquelle folgt dem Wetter, bis sie selbst gewählt ist')}
   // Als Kopie bearbeiten (creu 27.12.2026): neuer Fall mit den Werten des Rezepts, alles änderbar; fehlendes
   // Szenario und Wetter: Hinweis und freie Wahl
   {const text=k=>texte[k];
    const f=await formular.oeffnen({...optionen,neu:true,kopie:{fall:'kc_alt',wetter:'verschwunden'},zweck:'Vergleich',tags:['hitze'],
     werte:{...optionen.werte,szenario:'weg',antrieb:null,antrieb_reihe:null,modus:'oberflaeche',tag:'2026-07-21',von:9,bis:17}});
    const alle=n=>[n.textContent||'',...(n.children||[]).flatMap(alle)];
    const modell=alle(f.querySelector('#ff-panel-modell')).join(' '),wetterText=alle(f.querySelector('#ff-panel-wetter')).join(' ');
    assert(modell.includes(text('ui.case_form.copy_current_state').replace('{case}','kc_alt')));
    assert(modell.includes(text('ui.case_form.copy_scenario_missing').replace('{scenario}','weg')));
    assert(wetterText.includes(text('ui.case_form.copy_weather_missing').replace('{weather}','verschwunden')));
    const sz=f.querySelector('#ff-szenario'),w=f.querySelector('#ff-wetter');
    assert.equal(sz.value,'ist');assert(!sz.disabled);assert.equal(w.value,'heute');   // Wetter frei wählbar, soweit das Profil antrieb freigibt
    assert.equal(f.querySelector('#ff-feld-tag').value,'2026-07-21');
    assert.equal(f.querySelector('#ff-zweck').value,'Vergleich');assert.equal(f.querySelector('#ff-tags').value,'hitze');
    assert.equal(f.dataset.vorlage,'','kein eingefrorenes Rezept');
    f.remove();console.log('Fallformular: Kopie eines Rezepts frei bearbeitbar, fehlendes Szenario und Wetter mit Hinweis')}
   // Prüfbericht C10 (creu 25.12.2026): Umgebung ab der Stufe Unterricht (Klasse ab-unterricht, 4a-C), Umgebung je Seite aus
   // dem Paket, höchstens die schmalste Seite; Paket ohne Umgebung: Feld aus mit einem Satz
   {const f=await formular.oeffnen({...optionen,modell:{...optionen.modell,umgebung_m:{west:30,sued:30,ost:30,nord:20}}});
    const k=f.querySelector('#ff-feld-kontext'),r=f.querySelector('#ff-feld-kontext-rahmen')||k.parentElement;
    assert(r.classList.contains('ab-unterricht'));assert.equal(k.max,'20');assert.equal(k.disabled,false);
    assert.equal(f.querySelector('#ff-umgebung-info').textContent,kataloge[sprache]['ui.case_form.context.available']
     .replace('{west}','30').replace('{sued}','30').replace('{ost}','30').replace('{nord}','20').replace('{max}','20'));
    f.remove();
    const g=await formular.oeffnen({...optionen,modell:{...optionen.modell,umgebung_m:{west:0,sued:0,ost:0,nord:0}}});
    const k2=g.querySelector('#ff-feld-kontext');assert.equal(k2.disabled,true);
    assert.equal(g.querySelector('#ff-umgebung-info').textContent,kataloge[sprache]['ui.case_form.context.none']);
    g.remove();console.log('Fallformular: Umgebung ab Unterricht, höchstens im Paket vorhanden')}
   const vorher=requests.length;
   const festProfil=await formular.oeffnen({...optionen,werte:{...optionen.werte,winddamp:false},api:async url=>{const m=await optionen.api(url);
    return String(url).startsWith('/api/fall/formular')?{...m,veraenderbar:Object.keys(formular.felder).filter(k=>!['pufferart','puffer','modus','winddamp'].includes(k))}:m}});
   const kA=festProfil.querySelector('#ff-karte-literatur'),kB=festProfil.querySelector('#ff-karte-verkleinert');
   // Teil 4a A2: winddamp aus einem festen Profil heißt „aus dem Profil“, nicht „aus der Vorlage“
   assert.equal(festProfil.querySelector('#ff-puffer-winddamp').textContent,kataloge[sprache]['ui.case_form.buffer_card.winddamp_off_profile']);
   assert.deepEqual([kA.checked,kA.disabled,kB.checked,kB.disabled],[true,true,false,true]);
   assert(festProfil.querySelector('#ff-stufe-literatur').disabled);
   assert.equal(requests.length,vorher);festProfil.remove();}
  console.log('Fallformular: Tags der Reihe vorn in der Auswahl, nur die Verwaltung ändert sie; festes Profil ohne anwählbare Pufferkarte');
  /* Wettlauf (Teil 3, aus Teil 2; creu 25.12.2026): oeffnen und entfernen nacheinander, mit verzögerter Antwort von
     /api/fall/formular. Höchstens ein #fallformular; der letzte ausdrückliche Einstieg gilt, ein automatisches
     Einhängen verdrängt ihn nicht; überholte Aufbauten hängen nichts ein; nach einem Fehler kein Rest, die
     Wetterwerkzeuge zurück in der Ablage, der nächste Aufruf funktioniert. */
  {const ort=el('div'),ablage=el('div');document.body.append(ort,ablage);const anhang=el('div');anhang.id='wetterwerkzeuge';ablage.append(anhang);
   let projekt='hof',warten=[],fehlerBeimLaden=false;
   const api=url=>String(url).startsWith('/api/fall/formular')?new Promise((ok,nein)=>warten.push(()=>fehlerBeimLaden?nein(Error('Testausfall')):optionen.api(url).then(ok)))
    :optionen.api(url);
   const freigeben=async()=>{for(let i=0;i<20;i++){await new Promise(r=>setImmediate(r));const w=warten;warten=[];w.forEach(f=>f())}};
   const basis={...optionen,stufe:undefined,api,ort,wetterAnhang:anhang,vorAustausch:()=>ablage.append(anhang),aktuell:()=>({standort:projekt,szenario:'ist'}),bestaetigen:async()=>true};
   const formulare=()=>ort.children.filter(k=>k.id==='fallformular');
   const wissenschaft=f=>f.dataset.ablauf==='wissenschaft';
   // 1. Expertenmodus während des automatischen Einhängens: ein Formular, das des Expertenmodus
   const still1=formular.oeffnen({...basis,still:true,werte:{standort:'hof',szenario:'ist'}});
   const experte=formular.oeffnen({...basis,experte:true,werte:{standort:'hof',szenario:'ist'}});
   await freigeben();const [r1,r2]=await Promise.all([still1,experte]);
   assert.equal(formulare().length,1);assert.equal(r2,formulare()[0]);assert(wissenschaft(r2));assert.equal(r1,null);   // überholt: baut nichts
   assert.equal(anhang.parentElement,r2.querySelector('#ff-panel-wetter'));
   // ein späteres automatisches Einhängen desselben Projekts behält es
   const still2=formular.oeffnen({...basis,still:true,werte:{standort:'hof',szenario:'plan'}});await freigeben();
   assert.equal(await still2,r2);assert.equal(formulare().length,1);assert(wissenschaft(r2));
   // 2. Schneller Projektwechsel: hof wird überholt, nur fremd wird eingehängt
   const aufHof=formular.oeffnen({...basis,still:true,neu:true,werte:{standort:'zweit',szenario:'ist'}});
   projekt='fremd';const aufFremd=formular.oeffnen({...basis,still:true,werte:{standort:'fremd',szenario:'ist'}});
   await freigeben();await Promise.all([aufHof,aufFremd]);
   assert.equal(formulare().length,1);assert.equal(formulare()[0].dataset.projekt,'fremd');
   assert.equal(anhang.parentElement,formulare()[0].querySelector('#ff-panel-wetter'));
   // 3. Rezept bearbeiten während des Einhängens: die Vorlage bleibt, auch gegen ein späteres automatisches Einhängen
   projekt='hof';
   const still3=formular.oeffnen({...basis,still:true,werte:{standort:'hof',szenario:'ist'}});
   const bearbeiten=formular.oeffnen({...basis,vorlage,werte:{standort:'hof',szenario:'ist'}});
   const still4=formular.oeffnen({...basis,still:true,werte:{standort:'hof',szenario:'ist'}});
   await freigeben();await Promise.all([still3,bearbeiten,still4]);
   assert.equal(formulare().length,1);assert.equal(formulare()[0].dataset.vorlage,'kc_alt');
   // entfernen und oeffnen nacheinander: kein Formular übrig, Werkzeuge in der Ablage
   const weg=formular.entfernen({...basis,still:true});assert.equal(await weg,true);
   assert.equal(formulare().length,0);assert.equal(anhang.parentElement,ablage);
   // 4. Fehler beim Laden: kein Rest, Werkzeuge in der Ablage, der nächste Aufruf funktioniert
   fehlerBeimLaden=true;const kaputt=formular.oeffnen({...basis,werte:{standort:'hof',szenario:'ist'}});await freigeben();
   await assert.rejects(kaputt,/Testausfall/);assert.equal(formulare().length,0);assert.equal(anhang.parentElement,ablage);
   fehlerBeimLaden=false;const wieder=formular.oeffnen({...basis,werte:{standort:'hof',szenario:'ist'}});await freigeben();
   assert.equal(formulare().length,1);assert.equal(await wieder,formulare()[0]);
   formulare()[0].remove();ort.remove();ablage.remove();}
  console.log('Fallformular: nacheinander, höchstens ein Formular, letzter ausdrücklicher Einstieg gilt, Fehler ohne Rest');
  /* Teil 4a A1 (creu 25.12.2026): Beim Sonnenfenster wirken von und bis nicht und sind ausgeblendet; beim festen
     Uhrzeitfenster sichtbar; Umschalten über das Kästchen „Festes Uhrzeitfenster“ und eine Vorlage mit Sonnenfenster. */
  {const f=await formular.oeffnen({...optionen,werte:{...optionen.werte,sonne_ab:null}});
   const von=f.querySelector('#ff-feld-von'),bis=f.querySelector('#ff-feld-bis'),sonne=f.querySelector('#ff-feld-sonne_ab');
   const rahmen=x=>x.parentElement;
   assert.deepEqual([rahmen(von).hidden,rahmen(bis).hidden],[false,false]);
   const auto=rahmen(sonne).querySelectorAll('input').find(x=>x.type==='checkbox');
   auto.checked=false;auto.onchange();auto.dispatchEvent({type:'change'});
   assert.deepEqual([rahmen(von).hidden,rahmen(bis).hidden],[true,true]);
   auto.checked=true;auto.onchange();auto.dispatchEvent({type:'change'});
   assert.deepEqual([rahmen(von).hidden,rahmen(bis).hidden],[false,false]);f.remove();
   const v=await formular.oeffnen({...optionen,vorlage});   // Vorlage mit sonne_ab 1.5
   assert.deepEqual([rahmen(v.querySelector('#ff-feld-von')).hidden,rahmen(v.querySelector('#ff-feld-bis')).hidden],[true,true]);v.remove()}
  console.log('Fallformular: von und bis beim Sonnenfenster ausgeblendet');
  /* Korrektur C1 (creu 26.12.2026): Kurs eines Mitglieds. Der Basislauf weicht von allen Vorgaben ab; Formular zeigt
     seine Werte gesperrt, das Wetter des Basislaufs, einen Satz warum, in Einfach den Text mit diesen Werten. */
  {const kursbasis={fall:'kc_basis',reihe:false,wetter_name:'kurswetter',
    rechnung:{tag:'2026-06-15',von:10,bis:16,modus:'oberflaeche',puffer:3,kontext:20,wind_min:1.5}};
   const abrufe=[];
   const kursApi=async url=>{const u=String(url);abrufe.push(u);const m=await optionen.api(url);return u.startsWith('/api/fall/formular')?{...m,kursbasis}:m};
   for(const ablauf of ['unterricht','entdecken']){
    stufe=ablauf==='entdecken'?'einfach':'unterricht';
    const f=await formular.oeffnen({...optionen,ablauf,api:kursApi,antriebe:[{name:'heute'},{name:'kurswetter'}],
     werte:{standort:'hof',szenario:'ist'}});
    assert(abrufe.some(u=>u==='/api/fall/formular?standort=hof'),abrufe.join(' '));
    for(const [k,v] of [['tag','2026-06-15'],['von','10'],['bis','16']]){const x=f.querySelector('#ff-feld-'+k);
     assert.equal(String(x.value),v,k);assert.equal(x.disabled,true,k+' gesperrt')}
    const w=f.querySelector('#ff-wetter');assert.equal(w.value,'kurswetter');assert.equal(w.disabled,true);
    assert.deepEqual(Array.from(w.options,o=>o.value),['kurswetter']);
    assert.match(f.querySelector('#ff-kursbasis').textContent,/Ist-Lauf|baseline run/);
    if(ablauf==='entdecken'){const t=f.querySelector('#ff-fest').textContent;assert.match(t,/10/);assert.match(t,/16/);assert.match(t,/kurswetter/)}
    f.remove()}
   // ohne Kurs (Leitung, Admin): keine Sperre, kein Satz
   stufe='unterricht';
   const frei=await formular.oeffnen({...optionen,ablauf:'unterricht'});
   assert.equal(frei.querySelector('#ff-kursbasis'),null);assert.equal(frei.querySelector('#ff-feld-tag').disabled,false);frei.remove()}
  console.log('Fallformular: im Kurs Werte des Basislaufs gesperrt angezeigt');
 })().catch(e=>{console.error(e);process.exitCode=1});
}

/* Spaltenbreiten (creu 27.12.2026): bei 1000, 1280 und 1920 px in jeder Kombination aus zwei oder drei offenen Spalten
   ein Trenner zwischen offenen Spalten, Mindestbreiten ohne waagerechten Rollbalken, auch mit großen gemerkten Breiten. */
{
 const c=vm.createContext({});
 vm.runInContext("const SPALTEN=['links','mitte','rechts'];"+html.slice(html.indexOf('const SPALTEN_MIN='),html.indexOf('function felderSetzen(){')),c);
 const {spaltenVorlage,SPALTEN_MIN}=vm.runInContext('({spaltenVorlage,SPALTEN_MIN})',c);
 // Spurbreiten ohne Browser: px fest, clamp(a,w,calc(100% - r)) aufgelöst, minmax(a,…) mit der Untergrenze
 const spuren=(vorlage,inhalt)=>vorlage.match(/clamp\([^()]*\([^()]*\)\)|minmax\([^()]*\)|\d+px/g).map(t=>{
  const z=t.match(/\d+(\.\d+)?/g).map(Number);
  return t.startsWith('clamp')?Math.max(z[0],Math.min(z[1],inhalt-z[3])):t.startsWith('minmax')?z[0]:z[0]});
 const kombis=[{links:1,mitte:1,rechts:1},{links:1,mitte:1,rechts:0},{links:0,mitte:1,rechts:1},{links:1,mitte:0,rechts:1}];
 for(const breite of [1000,1280,1920])for(const f of kombis)for(const gemerkt of [{},{bl:5000,bm:5000,blZwei:5000,bl_lm:5000,bm_mr:5000}]){
  const felder=Object.fromEntries(Object.entries(f).map(([k,v])=>[k,!!v])),v=spaltenVorlage(felder,gemerkt),offen=Object.values(f).filter(Boolean).length;
  const t=spuren(v.vorlage,breite-24);
  assert.equal(t.length,5,v.vorlage);
  assert.equal(v.trenner.filter(Boolean).length,offen-1,'ein Trenner zwischen je zwei offenen Spalten: '+JSON.stringify(f));
  assert.deepEqual([t[1],t[3]],Array.from(v.trenner,x=>x?12:0));
  ['links','mitte','rechts'].forEach((k,i)=>assert(felder[k]?t[i*2]>=SPALTEN_MIN[k]:t[i*2]===30,k+' sichtbar'));
  assert(t.reduce((a,b)=>a+b,0)+16+24<=breite,'kein waagerechter Rollbalken bei '+breite+' px: '+v.vorlage);
  assert(v.min<=821,'Mindestbreiten passen ab 821 px');
 }
 // je Kombination eigener Schlüssel; die bisherigen Schlüssel bl, bm und blZwei gelten weiter
 assert.deepEqual(Array.from(spaltenVorlage({links:true,mitte:true,rechts:true},{}).schluessel),['bl','bm']);
 assert.deepEqual(Array.from(spaltenVorlage({links:true,mitte:false,rechts:true},{}).schluessel),['blZwei',null]);
 assert.match(spaltenVorlage({links:true,mitte:true,rechts:true},{bl:400}).vorlage,/^clamp\(200px,400px,/);
 // Tastatur und Doppelklick: Trenner fokussierbar, Pfeiltasten und Zurücksetzen im Code verdrahtet
 const block=html.slice(html.indexOf('// ---------- Spaltenbreiten (ziehbar'),html.indexOf('})();',html.indexOf('// ---------- Spaltenbreiten (ziehbar')));
 assert(block.includes("tr.tabIndex=0")&&block.includes("'separator'")&&block.includes('ArrowLeft')&&block.includes('dblclick'));
 console.log('Spaltenbreiten: alle Kombinationen bei 1000, 1280 und 1920 px mit Trenner und ohne Rollbalken');
}

// Lieferstatus bis zum sichtbaren Download-Dialog: die ganze Prüfsumme bleibt kopierbar.
(async()=>{
 const hash='0123456789abcdef'.repeat(4),fall='hof_ist';
 for(const sprache of ['de','en']){
  const katalog=JSON.parse(fs.readFileSync(__dirname+'/../klimacheck_web/i18n/'+sprache+'.json','utf8'));
  let dialog;
  const d={document:{getElementById:()=>null,createElement:()=>({style:{},setAttribute(){},querySelector:()=>({})}),
    body:{appendChild:b=>{dialog=b}}},$ :()=>({value:fall}),URLSearchParams,
   besc:s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'),
   seitentext:(key,fallback,p={})=>(katalog[key]??fallback).replace(/\{(\w+)\}/g,(_,k)=>p[k]),
   api:async url=>{assert.equal(url,'/api/lieferung?fall='+fall);return {
    ergebnisse:{vorhanden:false,ordner:'ergebnisse/'+fall},
    rohpaket:{fertig:true,datei:fall+'_roh.tar',bytes:1024,sha256:hash,befehl:'lauf_paket.py packen'}}}};
  vm.createContext(d);
  vm.runInContext(html.slice(html.indexOf('const groesseText='),html.indexOf("$('lieferknopf').onclick=lieferungZeigen;")),d);
  await d.lieferungZeigen();
  assert(dialog.innerHTML.includes(hash),'vollständige Prüfsumme in '+sprache);
  assert(dialog.innerHTML.includes('/api/lieferung/roh?fall='+fall),'Download bleibt nutzbar');
  assert(!dialog.innerHTML.includes(hash.slice(0,12)+'…'),'keine verkürzte Prüfsumme');
 }
 console.log('Lieferung: vollständige TAR-Prüfsumme und Download-Link in Deutsch und Englisch');
})().catch(e=>{console.error(e);process.exitCode=1});
