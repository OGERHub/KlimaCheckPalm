/* Teil 4a-C Punkt 4 (creu 25.12.2026): „Bearbeiten“ eines Rezepts mit PALM-Parametern öffnet sich mit dem Recht
   palm_bearbeiten und erlaubter Stufe Forschung direkt in Forschung mit aufgeklapptem Abschnitt (experte); ohne Recht
   eine Meldung und kein Formular. Das gemerkte Rezept aus Prüfbericht C11b entfällt. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function abschnitt(von,bis){const a=html.indexOf(von),b=html.indexOf(bis,a);assert(a>=0&&b>a,von);return html.slice(a,b)}
async function testen(){
 const elemente={falleinstellen:{hidden:false},fallformularort:{},wetterwerkzeuge:{}};
 const aufrufe=[],meldungen=[],gesetzt=[];let stand={admin:false,palm_bearbeiten:false},stufen=['einfach','unterricht'],stufe='unterricht';
 const c={$:id=>elemente[id]??null,meldung:(t)=>meldungen.push(t),seitentext:(k,t)=>k,confirm:()=>true,Event:class{constructor(t){this.type=t}},
  KCProfil:{aktuell:()=>stand,stufen:()=>stufen},Z:{standort:'hof',szenario:'ist'},api:async()=>({}),post:async()=>({}),
  KCFallformular:{oeffnen:async a=>{aufrufe.push(a);return null}},istAdmin:()=>false,mitAusgabeListe:()=>[],ANTRIEBE:[],REIHEN:[],
  rezepteLaden:async()=>{},rezeptAnzeigen:()=>{},rechenHinweis:()=>{},wetterGeaendert:()=>{},wetterWerkzeugeAblegen:()=>{},reiheTagsSpeichern:null,
  spalteOeffnen:()=>{},simulationSeite:()=>{},fallAblauf:'unterricht',fallAblaufSetzen:()=>{},fallKartenAktion:()=>{},
  stufeSetzen:s=>{gesetzt.push(s);stufe=s},stufeAktuell:()=>stufe};
 vm.createContext(c);
 vm.runInContext(abschnitt('async function fallFormularOeffnen(',"$('lernpfadstart').onclick="),c);
 vm.runInContext(abschnitt('function palmExperteAktiv(){',"$('falleinstellen').onclick="),c);
 assert(!html.includes('expertenrezeptWartet'),'gemerktes Rezept aus C11b entfällt');
 const rezept={fall:'kc_alt',palm_freigabe:true};
 // ohne Recht: Meldung, kein Formular, keine Stufe gesetzt
 await c.fallFormularOeffnen(rezept,false,false,'rechnung');
 assert.equal(aufrufe.length,0);assert.deepEqual(meldungen,['ui.palm.recipe_needs_expert']);assert.deepEqual(gesetzt,[]);
 // Recht ohne erlaubte Forschung: ebenso
 stand={admin:false,palm_bearbeiten:true};
 await c.fallFormularOeffnen(rezept);assert.equal(aufrufe.length,0);assert.equal(meldungen.length,2);
 // mit Forschung und Recht: Stufe Forschung, das Rezept öffnet sich mit aufgeklapptem Abschnitt
 stufen=['einfach','unterricht','forschung'];
 await c.fallFormularOeffnen(rezept,false,false,'rechnung');
 assert.deepEqual(gesetzt,['forschung']);assert.equal(aufrufe.length,1);assert.equal(aufrufe[0].vorlage,rezept);
 assert.equal(aufrufe[0].experte,true);assert.equal(aufrufe[0].startschritt,'rechnung');assert.equal(aufrufe[0].stufe(),'forschung');
 // ein Rezept ohne PALM-Werte öffnet sich in jeder Stufe ohne Meldung
 stand={admin:false,palm_bearbeiten:false};stufe='unterricht';
 await c.fallFormularOeffnen({fall:'kc_ofl',palm_freigabe:false});
 assert.equal(aufrufe.length,2);assert.equal(meldungen.length,2);assert.equal(aufrufe[1].experte,false);
 console.log('Expertenrezept: mit Recht direkt in Forschung, ohne Recht eine Meldung');
}
testen().catch(e=>{console.error(e);process.exitCode=1});
