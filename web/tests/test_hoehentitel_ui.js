/* B18 (creu 29.12.2026): Jede Ansicht nennt bei Θ und Wind die Höhe der zur gewählten Zeit verwendeten Quelle
   (Titel aus /api/ergebnis), nicht den Titel der letzten Ausgabezeit aus meta. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function abschnitt(von,bis){const a=html.indexOf(von),b=html.indexOf(bis,a+1);assert(a>=0&&b>a,von);return html.slice(a,b)}
const META='Wind 3 m (m/s)',ZEIT='Wind 1 m (m/s)',ZEIT_B='Wind 5 m (m/s)';
function umgebung(){
 const elemente=new Map();
 const element=()=>({value:'',checked:false,open:true,textContent:'',innerHTML:'',isConnected:true,style:{},dataset:{},
  classList:{toggle(){},add(){}},insertAdjacentHTML(){},appendChild(d){this.kinder=[...(this.kinder||[]),d]},
  querySelector(s){this.teile=this.teile||{};return this.teile[s]=this.teile[s]||{firstChild:{},textContent:'',style:{}}},
  querySelectorAll:()=>[],lastElementChild:{},getContext:()=>({fillRect(){}})});
 const $=k=>{if(!elemente.has(k))elemente.set(k,element());return elemente.get(k)};
 $('efall').value='A';$('svb').value='B';$('vgbasis').value='B';$('vggroesse').value='wind';$('ansicht').value='erg:wind';
 $('grossgroesse').value='wind';
 const m={groessen:{wind:META,utci:'UTCI (°C)'},art:{wind:'xy',utci:'xy'},zeiten:{xy:[0]}},werte=[];
 const c={$,console,besc:String,globalThis:{},metaCache:{A:m,B:m,V:m},meta:async()=>m,felder:{},KARTEN:{mitte:{c:'cm'}},
  faelle:[{fall:'A'},{fall:'B'},{fall:'V'}],seitentext:(k,d)=>d,uhr:String,ortszeitJetzt:()=>12,vgIndex:()=>0,
  laufAbstandH:()=>1,vergleichsToleranzH:()=>1,vergleichsgroesse:(x,g)=>g,vergleichbarkeit:()=>'',svGroessen:()=>['wind'],
  katalogEintrag:()=>null,istUtci:()=>false,ausgabeHinweis:()=>'',wartekarte:()=>'',ausgabeArtText:()=>'',erklaeren(){},
  quant:()=>1,mittel:()=>1,perzentil:()=>1,divfarbe:()=>'',farbe:()=>'',feldBezug:()=>null,malMesspunkte(){},mpSetzbar(){},
  zoombar(){},hashSchreiben(){},meldung:t=>{throw Error(t)},zeichnen(){},kartenZeichnen(){},grossZeichnen(){},einzelZusatzKarte(){},
  malKarte:(x,F,fn,e)=>werte.push(e),kartenWerte:(x,e)=>werte.push(e),REITER:'einzeln',UTCI_KLASSEN:[],
  tabellenFelder:()=>[],tabelleFelder:new Map(),sichtbareGroessen:x=>Object.entries(x.groessen),
  document:{createElement:element,querySelectorAll:()=>[{value:'V'}],querySelector:()=>({})},
  api:async p=>{const g=/groesse=(\w+)/.exec(p)[1],d={feld:[[1]],zeit_s:0};
   if(g==='wind')d.titel=ZEIT;if(p.includes('vergleich=')){d.differenz=[[1]];d.vergleich_titel=ZEIT_B}return d}};
 vm.createContext(c);
 vm.runInContext('let grossAuftrag=0,grossFeld=null,einzelFelder=[],tabelleAuftrag=0,vgAuftrag=0,svAuftrag=0,vgAktiv=true;',c);
 for(const [a,b] of [['async function feldHolen(','function farbe('],['async function einzelGruppeLaden(','function einzelZusatzKarte('],
  ['async function grossLaden(','function grossZeichnen('],["$('werteladen').onclick=",'// Panels der rechten Spalte'],
  ['async function vgZeigen(',"$('vgzeigen').onclick"],['async function svZeigen(',"$('svb').onchange"]])vm.runInContext(abschnitt(a,b),c);
 return{c,$,m,werte}}
(async()=>{
 const{c,$,m,werte}=umgebung();
 await vm.runInContext("karteLaden('mitte','A','wind',metaCache.A)",c);assert.equal(c.felder.mitte.titel,ZEIT);
 await vm.runInContext('linksLaden()',c);assert.equal(c.felder.links.titel,ZEIT,'linke Karte');
 await vm.runInContext('grossLaden()',c);assert.equal(vm.runInContext('grossFeld.titel',c),ZEIT,'große Karte');
 const gitter={appendChild(d){this.d=d}};c.gitter=gitter;
 await vm.runInContext("einzelGruppeLaden(gitter,[['wind',metaCache.A.groessen.wind,null]],'A',metaCache.A,()=>true)",c);
 assert.equal(gitter.d.querySelector('h3').firstChild.textContent,ZEIT,'Überschrift der Zusatzkarte');
 await $('werteladen').onclick();assert.equal(c.tabelleFelder.get('wind').titel,ZEIT,'Wertetabelle');
 assert.equal(c.tabelleFelder.get('utci').titel,m.groessen.utci,'andere Größen behalten den Titel aus meta');
 await vm.runInContext('vgZeigen()',c);assert.equal(werte.at(-1).titel,ZEIT,'Variantenvergleich');
 assert($('vghinweis').textContent.startsWith(ZEIT),'Hinweis im Variantenvergleich');
 werte.length=0;await vm.runInContext('svZeigen()',c);
 assert.deepEqual(werte.slice(0,2).map(e=>e.titel),[ZEIT,ZEIT_B],'Vergleich zweier Läufe: je Lauf die eigene Höhe');
 assert($('svkarten').kinder[0].innerHTML.includes(ZEIT_B),'andere Höhe von B sichtbar');
 assert(!JSON.stringify(werte).includes(META));
 console.log('Höhe im Titel: alle Ansichten nennen die Quelle der gewählten Zeit.');
})().catch(e=>{console.error(e);process.exit(1)});
