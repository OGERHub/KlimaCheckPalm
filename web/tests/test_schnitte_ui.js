/* Auswahl aus Serverbestand und Darstellung negativer Bodentiefen mit dem echten Schnittmodul. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
class Element {
 constructor(tag='div'){this.tag=tag;this.children=[];this.style={};this.classList={toggle(){}};this._value='';this.open=true;this.checked=true;this.textContent='';}
 append(o){this.children.push(o)}
 replaceChildren(...os){this.children=os;this._value=''}
 get options(){return this.children.flatMap(c=>c.tag==='optgroup'?c.children:[c])}
 get value(){return this._value||this.options[0]?.value||''}
 set value(v){this._value=String(v)}
}
async function testen(){
 const elements=new Map(),el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)};
 el('efall').value='f';el('schnittachse').value='y';
 const rects=[],requests=[],texte=[];
 const ctx={fillRect:(x,y,w,h)=>rects.push({x,y,w,h}),strokeRect(){},fillText:(text,x,y)=>texte.push({text,x,y})};
 el('schnittgrafik').getContext=()=>ctx;
 const coords={x:[.5,1.5],y:[.5,1.5],z:[-2,-.4,-.05,-.005]};
 const quantities={t_soil:{titel:'Bodentemperatur',einheit:'°C',gruppe:'Boden',koordinaten:coords},
  e:{titel:'Turbulenzenergie',einheit:'m²/s²',gruppe:'Luft und Strömung',koordinaten:{...coords,z:[.5,1.5]}}};
 const c={document:{getElementById:el,createElement:tag=>new Element(tag),body:{classList:{contains:()=>true}}},
  KCProfil:{auswahl:()=>true},REITER:'einzeln',faelle:[{fall:'f',modus:'les',status:{zustand:'fertig'}}],
  seitentext:(_key,deutsch)=>deutsch,sprachPfad:(p,q)=>p+'?'+new URLSearchParams(q),
  ortszeitJetzt:()=>9,nullzeit:()=>9,ausgabeArtText:m=>m?'Mittel':'Momentanwert',uhr:()=> '09:00',
  zeichnen(){},meldung(){},zoombar(){},Z:null,farbe:()=> '#fff',
  perzentil:(w,q)=>[...w].sort((a,b)=>a-b)[Math.round((w.length-1)*q)],
  KCKartenwerte:{ausblenden(){},binden(){}},
  api:async url=>{requests.push(url);if(url.includes('/meta?'))return {groessen:quantities,hinweise:[],ausgabestufe:'standard'};
   const g=new URLSearchParams(url.split('?')[1]).get('groesse'),soil=g==='t_soil';
   return {fall:'f',groesse:g,titel:quantities[g].titel,einheit:quantities[g].einheit,
    position_m:.5,zeit_s:0,mittel:true,normal:'y',horizontal:'x',vertikal:'z',dx_m:1,
    h_m:coords.x,v_m:soil?coords.z:[.5,1.5],feld:soil?[[1,2],[3,4],[5,6],[7,8]]:[[1,2],[3,4]],
    hoehenbezug:soil?'Z ist negativ unter der örtlichen Bodenoberfläche':'Z über dem PALM-Modellnullpunkt'};
  }};
 vm.createContext(c);vm.runInContext(fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/schnitte.js'),'utf8'),c);
 await c.KCSchnitte.aktualisieren();
 assert.deepEqual(el('schnittgroesse').options.map(o=>o.value),['t_soil','e']);
 assert.deepEqual(el('schnittgroesse').children.map(o=>o.label),['Boden','Luft und Strömung']);
 assert(el('schnitthinweis').textContent.includes('Bodenoberfläche'));
 assert(el('schnitthinweis').textContent.includes('2 gespeicherte Volumenfelder'));
 assert(texte.filter(t=>t.x===4&&Number.isFinite(Number(String(t.text).replace(',','.')))).every(t=>Number(String(t.text).replace(',','.'))<=0));
 assert.equal(rects.length,8);assert(rects.every(r=>r.w>0&&r.h>0&&Number.isFinite(r.y)),'Negative Tiefen müssen positive Rasterhöhen ergeben');
 assert(el('schnittgrafik').height>0);
 el('schnittgroesse').value='e';await c.KCSchnitte.aktualisieren();
 assert(requests.at(-1).includes('groesse=e'));assert(!el('schnitthinweis').textContent.includes('Bodenoberfläche'));
 console.log('Schnitt-UI: zusätzliche Felder, Gruppen, Auswahlwechsel und negative Bodentiefen geprüft.');
}
testen().catch(e=>{console.error(e);process.exitCode=1});
