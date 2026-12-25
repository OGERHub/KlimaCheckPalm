/* Prüfbericht C11b (creu 25.12.2026): „Bearbeiten“ eines Rezepts, das den PALM-Expertenmodus braucht, merkt sich das
   Rezept, solange der Modus aus ist; schaltet der Nutzer ihn ein, öffnet sich dieses Rezept und kein leerer neuer Fall.
   Ein anderer ausdrücklicher Einstieg vergisst es. Ungespeicherte Eingaben verwirft KCFallformular.oeffnen nur nach seiner
   Rückfrage (dort geprüft, test_fallrezept_ui.js); hier zählt, mit welchem Rezept es aufgerufen wird. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function abschnitt(von,bis){const a=html.indexOf(von),b=html.indexOf(bis,a);assert(a>=0&&b>a,von);return html.slice(a,b)}
async function testen(){
 const elemente={palmexperte:{checked:false},palmexpertebox:{hidden:false},falleinstellen:{hidden:false},fallformularort:{},wetterwerkzeuge:{}};
 const aufrufe=[],meldungen=[];let aktiv=false;
 const c={$:id=>elemente[id]??null,meldung:(t)=>meldungen.push(t),seitentext:(k,t)=>k,confirm:()=>true,Event:class{constructor(t){this.type=t}},
  KCProfil:{aktuell:()=>({admin:false})},Z:{standort:'hof',szenario:'ist'},api:async()=>({}),post:async()=>({}),
  KCFallformular:{oeffnen:async a=>{aufrufe.push(a);return null}},istAdmin:()=>false,mitAusgabeListe:()=>[],ANTRIEBE:[],REIHEN:[],
  rezepteLaden:async()=>{},rezeptAnzeigen:()=>{},rechenHinweis:()=>{},wetterGeaendert:()=>{},wetterWerkzeugeAblegen:()=>{},reiheTagsSpeichern:null,
  spalteOeffnen:()=>{},simulationSeite:()=>{},fallAblauf:'unterricht',fallAblaufSetzen:()=>{},fallKartenAktion:()=>{}};
 vm.createContext(c);
 vm.runInContext(abschnitt('let expertenrezeptWartet=null;',"$('lernpfadstart').onclick="),c);
 vm.runInContext(abschnitt('function palmExperteAendern(){',"$('palmexperte').onchange="),c);
 c.palmExperteAktiv=()=>aktiv;
 const rezept={fall:'kc_alt',palm_freigabe:true};
 // Expertenmodus aus: Meldung, kein Formular, Rezept gemerkt
 await c.fallFormularOeffnen(rezept,false,false,'rechnung');
 assert.equal(aufrufe.length,0);assert.deepEqual(meldungen,['ui.palm.enable_advanced_remembered']);
 // Einschalten: dieses Rezept öffnet sich (mit Expertenansicht), kein leerer neuer Fall
 aktiv=true;elemente.palmexperte.checked=true;await c.palmExperteAendern();
 assert.deepEqual(meldungen,['ui.palm.enable_advanced_remembered']);assert.equal(aufrufe.length,1);assert.equal(aufrufe[0].vorlage,rezept);assert.equal(aufrufe[0].experte,true);assert.equal(aufrufe[0].startschritt,'rechnung');
 // gemerkt nur einmal: erneutes Umschalten öffnet wieder wie bisher einen neuen Fall
 await c.palmExperteAendern();assert.equal(aufrufe.length,2);assert.equal(aufrufe[1].vorlage,null);
 // anderer ausdrücklicher Einstieg vergisst das gemerkte Rezept
 aktiv=false;elemente.palmexperte.checked=false;await c.fallFormularOeffnen(rezept);assert.equal(aufrufe.length,2);
 await c.fallFormularOeffnen(null);assert.equal(aufrufe.length,3);
 aktiv=true;elemente.palmexperte.checked=true;await c.palmExperteAendern();assert.equal(aufrufe.at(-1).vorlage,null);
 // Projektwechsel: gemerktes Rezept eines anderen Projekts öffnet sich nicht
 aktiv=false;await c.fallFormularOeffnen(rezept);c.Z={standort:'anders',szenario:'ist'};aktiv=true;
 const n=aufrufe.length;await c.palmExperteAendern();assert.equal(aufrufe.length,n+1);assert.equal(aufrufe.at(-1).vorlage,null);
 console.log('Expertenrezept: Bearbeiten merkt sich das Rezept, Einschalten öffnet es');
}
testen().catch(e=>{console.error(e);process.exitCode=1});
