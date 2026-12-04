/* Rezeptauswahl und Ausführung bleiben an denselben eingefrorenen Plan gebunden. */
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
 console.log('Fallrezept-UI: Auswahl, Download, eingefrorener Bau und Projektwechsel geprüft');
})().catch(e=>{console.error(e);process.exitCode=1});

/* Lernpfad: gespeicherte Fälle bewusst auswählen, fehlende Daten niemals erfinden. */
(async()=>{
 const felder=new Map(),ereignisse=[],basis={fall:'ist_ofl',szenario_name:'ist',modus:'oberflaeche',standort_id:'hof',zellen:[30,20,40],gitter:{dz:1},h_max_m:5,puffer_faktor:2,antrieb:{t_max:30},antrieb_name:'heiss',les_ortszeit:[9,18],origin_utc:'2026-07-20 07:00:00',zeit_null_ortszeit:18};
 let bereit=[basis,{...basis,fall:'baum_ofl',szenario_name:'baum'}],sprache='de';
 const kontext={Z:{szenario:'meine_neue_skizze'},KCProfil:{aktuell:()=>({profil:{darstellung:{assistent:{lernmodus:true}}}})},
  mitAusgabeListe:()=>bereit,$:id=>{if(!felder.has(id))felder.set(id,{value:''});return felder.get(id)},
  ergebnisseLaden:async()=>{ereignisse.push('laden')},reiterSetzen:()=>{ereignisse.push('anzeigen')},meldung:()=>{},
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
 console.log('Lernpfad-UI: vorhandene Paare, fehlende Ergebnisse und unpassende Metadaten geprüft');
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

/* Hilfen sind an ihre Felder gebunden, auch bei sprach- und fallabhängigen Beschriftungen. */
{
 const root=__dirname+'/../klimacheck_web';
 const code=fs.readFileSync(root+'/static/fallformular.js','utf8');
 const kataloge={de:JSON.parse(fs.readFileSync(root+'/i18n/de.json','utf8')),en:texte};
 let sprache='en';
 function el(tag){
  return {tagName:tag.toUpperCase(),children:[],dataset:{},attrs:{},hidden:false,
   append(...kinder){this.children.push(...kinder)},replaceChildren(...kinder){this.children=kinder},
   add(option){this.append(option)},get options(){return this.children},
   addEventListener(){},setAttribute(key,wert){this.attrs[key]=wert}};
 }
 const ctx=vm.createContext({document:{createElement:el,createTextNode:text=>({textContent:text})},
  Option:function(text,value){this.textContent=text;this.value=value},
  KCSprache:{sprache:()=>sprache,t:(key,args={})=>
   (kataloge[sprache][key]??key).replace(/\{(\w+)\}/g,(_,name)=>args[name])}});
 vm.runInContext(code.replace('return {oeffnen,lernpfadOeffnen,karten,editor,',
  'return {feld,beschriften,palmFelder,rechenarten,oeffnen,lernpfadOeffnen,karten,editor,'),ctx);
 const formular=ctx.KCFallformular;
 const modi=(ablauf,erlaubt)=>Array.from(formular.rechenarten(ablauf,erlaubt),o=>o.value);
 assert.deepEqual(modi('wissenschaft',true),['oberflaeche','les','rans']);
 assert.deepEqual(modi('wissenschaft',false),['oberflaeche','les']);
 assert.deepEqual(modi('unterricht',true),['oberflaeche','les']);
 assert.deepEqual(modi('entdecken',true),['oberflaeche']);
 const panel=el('section');
 const model={palm_bearbeiten:true,palm_parameter:{
  dz_m:{gruppe:'grid',einheit:'m',min:.5,max:5,standard:1,typ:'number'},
  max_timestep_s:{gruppe:'atmosphere',einheit:'s',min:.01,max:20,standard:20,typ:'number',les:true}}};
 const felder=formular.palmFelder(panel,model,{});
 const box=panel.children[0],grid=box.children[2],atmos=box.children[3];
 const feld=grid.children[2].children[0],[label,info]=feld.children[0].children,hilfe=feld.children.at(-1);
 felder.aktualisieren('wissenschaft','oberflaeche');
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
 assert(!atmos.hidden);
 assert.equal(atmos.children[2].children[0].children.at(-1).children[0].textContent,
  texte['ui.palm.parameter_help.max_timestep_s']);
 const cfg={beschriftungen:{tag:'Unser Messtag'}},standard=el('section');
 const controls=Object.fromEntries(Object.entries(formular.felder).map(([key,schema])=>
  [key,formular.feld(standard,key,key==='tag'?[cfg.beschriftungen.tag,...schema.slice(1)]:schema,1,true)]));
 for (sprache of ['en','de']){
  formular.beschriften(controls,cfg);
  for(const [key,control] of Object.entries(controls)){
   const {inhalt,rahmen}=control.hilfe,[label,info]=rahmen.children[0].children;
   assert(control.input.disabled);assert(!info.disabled);assert.equal(label.htmlFor,control.input.id);
   assert.equal(info.attrs['aria-label'],kataloge[sprache]['ui.field_help.open'].replace('{field}',label.textContent));
   assert(inhalt.children.length>0&&inhalt.children.every(p=>p.textContent&&!/^(field|ui)\./.test(p.textContent)),key);
  }
  assert.equal(controls.tag.hilfe.rahmen.children[0].children[0].textContent,'Unser Messtag');
  assert.equal(controls.utc_versatz.hilfe.inhalt.children[0].textContent,kataloge[sprache]['ui.case_form.help.utc_offset_h']);
  assert.equal(controls.z0.hilfe.inhalt.children.at(-1).textContent,kataloge[sprache]['field.forcing.z0_m.text']);
 }
}
