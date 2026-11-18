/* Rezeptauswahl und Ausführung bleiben an denselben eingefrorenen Plan gebunden. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const html=fs.readFileSync(__dirname+'/../klimacheck_web/static/index.html','utf8');
const elements=new Map(),calls=[];
const $=k=>{if(!elements.has(k))elements.set(k,{value:'',disabled:false,replaceChildren(...options){this.options=options}});return elements.get(k)};
const plan={fall:'fall_a',sha256:'abc',gebaut:false,rezept:{projekt:{szenario:'ist'},rechnung:{tag:'2026-07-20',modus:'les',von:8,bis:18}}};
const c={$,Z:{standort:'hof',szenario:'ist'},Option:function(text,value){this.text=text;this.value=value},
 api:async()=>[{fall:'fall_a',szenario:'ist',gebaut:false}],post:async(url,data)=>{calls.push({url,data});return {fall:'fall_a',les_ortszeit:[8,18]}},
 meldung:()=>{},faelleLaden:async()=>{},fallEinstellungen:()=>{throw Error('Bau darf Formularwerte nicht erneut lesen')},laufKennzeichnung:()=>({})};
vm.createContext(c);vm.runInContext(html.slice(html.indexOf('let rezeptPlan='),html.indexOf('const ZUSTAND=')),c);
(async()=>{
 c.rezeptAnzeigen(null);assert($('rechnen').disabled);
 assert($('rezeptansicht').hidden&&$('modellexport').hidden&&$('rezeptstart').hidden,'Keine leeren Details oder unbrauchbaren Aktionen');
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
