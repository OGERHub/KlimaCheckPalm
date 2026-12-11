/* Auswahl aus Serverbestand und Darstellung negativer Bodentiefen mit dem echten Schnittmodul. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
class Element {
 constructor(tag='div'){this.tag=tag;this.children=[];this.style={};this.classList={toggle(){}};this._value='';this.open=true;this.checked=true;this.textContent='';this.listeners={};this.captured=new Set();}
 append(o){this.children.push(o)}
 replaceChildren(...os){this.children=os;this._value=''}
 get options(){return this.children.flatMap(c=>c.tag==='optgroup'?c.children:[c])}
 get value(){return this._value||this.options[0]?.value||''}
 set value(v){this._value=String(v)}
 addEventListener(name,fn,capture=false){(this.listeners[name]??=[]).push({fn,capture})}
 fire(name,props={}){const e={button:0,pointerId:1,clientX:200,clientY:90,...props,
  preventDefault(){this.prevented=true},stopImmediatePropagation(){this.stopped=true}};
  for(const {fn} of [...(this.listeners[name]||[])].sort((a,b)=>Number(b.capture)-Number(a.capture))){fn(e);if(e.stopped)break}return e}
 setPointerCapture(id){this.captured.add(id)}
 hasPointerCapture(id){return this.captured.has(id)}
 releasePointerCapture(id){this.captured.delete(id);this.fire('lostpointercapture',{pointerId:id})}
}
async function testen(){
 const elements=new Map(),el=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)};
 el('efall').value='f';el('schnittachse').value='y';
 const rects=[],requests=[],texte=[],lines=[];let probe;
 const ctx={fillRect:(x,y,w,h)=>rects.push({x,y,w,h,farbe:ctx.fillStyle}),strokeRect(){},fillText:(text,x,y)=>texte.push({text,x,y}),
  save(){},restore(){},beginPath(){},rect(){},clip(){},setLineDash(){},moveTo:(x,y)=>lines.push(['m',x,y]),lineTo:(x,y)=>lines.push(['l',x,y]),stroke(){}};
 el('schnittgrafik').getContext=()=>ctx;
 el('schnittgrafik').getBoundingClientRect=()=>({left:0,top:0,width:el('schnittgrafik').width,height:el('schnittgrafik').height});
 el('karte').getBoundingClientRect=()=>({left:100,top:40,right:500,bottom:240,width:400,height:200});
 const coords={x:[.5,1.5],y:[.5,1.5],z:[-2,-.4,-.05,-.005]};
 const quantities={t_soil:{titel:'Bodentemperatur',einheit:'°C',gruppe:'Boden',koordinaten:coords},
  e:{titel:'Turbulenzenergie',einheit:'m²/s²',gruppe:'Luft und Strömung',koordinaten:{...coords,z:[.5,1.5]}}};
 const doc=new Element();doc.getElementById=el;doc.createElement=tag=>new Element(tag);doc.body={classList:{contains:()=>true}};
 const c={document:doc,
  KCProfil:{auswahl:()=>true},REITER:'einzeln',faelle:[{fall:'f',modus:'les',status:{zustand:'fertig'}}],
  seitentext:(_key,deutsch)=>deutsch,sprachPfad:(p,q)=>p+'?'+new URLSearchParams(q),
  ortszeitJetzt:()=>9,nullzeit:()=>9,ausgabeArtText:m=>m?'Mittel':'Momentanwert',uhr:()=> '09:00',
  zeichnen(){},meldung(){},zoombar(){},Z:{zeilen:2,spalten:2,zelle_m:1,drehung_grad:23},werkzeug:'info',farbe:()=> '#fff',
  perzentil:(w,q)=>[...w].sort((a,b)=>a-b)[Math.round((w.length-1)*q)],
  KCKartenwerte:{ausblenden(){},binden(_c,p){probe=p},projiziert:p=>p},
  api:async url=>{requests.push(url);if(url.includes('/meta?'))return {groessen:quantities,hinweise:[],ausgabestufe:'standard'};
   const params=new URLSearchParams(url.split('?')[1]),g=params.get('groesse'),soil=g==='t_soil',normal=params.get('normal');
   const d={fall:'f',groesse:g,titel:quantities[g].titel,einheit:quantities[g].einheit,
    position_m:+params.get('position'),zeit_s:0,mittel:true,normal,horizontal:normal==='x'?'y':'x',vertikal:'z',dx_m:1,kern_form:[2,2],drehung_grad:23,
    h_m:coords.x,v_m:soil?coords.z:[.5,1.5],feld:soil?[[1,2],[3,4],[5,6],[7,8]]:[[1,2],[3,4]],
    hoehenbezug:soil?'Z ist negativ unter der örtlichen Bodenoberfläche':'Z über dem PALM-Modellnullpunkt'};
   if(params.get('vegetation')==='true')d.vegetation={volumen:[{groesse:'pcm_lad',titel:'Blattflächendichte',einheit:'m²/m³',
    h_m:coords.x,v_m:[.25,.75,2.5],dx_m:1,feld:[[0,2],[null,1],[-1,0]],zeit_s:0,mittel:false}],
    boden:{h_m:coords.x,z_m:[0,null],dx_m:1},hinweise:[]};
   return d;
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
 assert(el('schnittvegetation').disabled,'Bodenfelder erhalten keine Vegetationshöhe über Modellnull');
 el('schnittgroesse').value='e';await c.KCSchnitte.aktualisieren();
 assert(requests.at(-1).includes('groesse=e'));assert(!el('schnitthinweis').textContent.includes('Bodenoberfläche'));
 assert(requests.at(-1).includes('vegetation=true'));
 assert.equal(rects.filter(r=>r.farbe==='rgba(26,122,50,.12)').length,2,'Nur positive, endliche Pflanzenzellen werden dargestellt');
 assert(el('schnittvegetationshinweis').textContent.includes('Bodenbewuchs ohne Wuchshöhe'));
 assert(el('schnittvegetationshinweis').textContent.includes('Momentanwert'));
 // X=1.5, Z=.75 liegt im eigenen Pflanzengitter und hat LAD=1.
 const p=probe({clientX:60+1.5*220,clientY:15+(2-.75)*220});
 assert.equal(p.werte.find(v=>v.name==='Blattflächendichte').wert,1);
 el('schnittvegetation').checked=false;await el('schnittvegetation').onchange();
 assert(requests.at(-1).includes('vegetation=false'));assert.equal(el('schnittvegetationshinweis').textContent,'');
 const k=el('karte');let normaleKlicks=0;k.addEventListener('pointerdown',()=>normaleKlicks++);
 assert.equal(el('schnittposition').value,'1.5');
 const n=requests.length;
 assert(k.fire('pointerdown').stopped,'Linie übernimmt den Klick vor der bestehenden Kartenaktion');
 assert.equal(normaleKlicks,0);
 k.fire('pointermove',{clientY:235});
 assert.equal(el('schnittposition').value,'0.5');assert.equal(requests.length,n,'Beim Ziehen keine NetCDF-Abfragen');
 c.KCSchnitte.linie(ctx,10);assert.deepEqual(lines.at(-2),['m',0,15],'Linie folgt der Vorschau im Modellraster');
 k.fire('pointerup',{clientY:235});await new Promise(r=>setImmediate(r));
 assert.equal(requests.length,n+1);assert(requests.at(-1).includes('position=0.5'));assert(!k.hasPointerCapture(1));
 // Abbruch durch Escape und Pointer-Abbruch stellt die vorige Auswahl wieder her.
 k.fire('pointerdown',{clientY:190});k.fire('pointermove',{clientY:45});
 assert.equal(el('schnittposition').value,'1.5');doc.fire('keydown',{key:'Escape'});
 assert.equal(el('schnittposition').value,'0.5');assert.equal(requests.length,n+1);
 k.fire('pointerdown',{clientY:190});k.fire('pointermove',{clientY:45});k.fire('pointercancel');
 assert.equal(el('schnittposition').value,'0.5');assert.equal(requests.length,n+1);
 k.fire('pointerdown',{clientY:190});k.fire('pointermove',{clientY:45});await c.KCSchnitte.aktualisieren();
 assert.equal(el('schnittposition').value,'0.5');assert(!k.hasPointerCapture(1),'Aktualisierung während des Ziehens beendet den Zug sauber');
 for(const props of [{shiftKey:true},{ctrlKey:true},{button:2}])assert(!k.fire('pointerdown',{clientY:190,...props}).stopped);
 c.werkzeug='baum';assert(!k.fire('pointerdown',{clientY:190}).stopped);c.werkzeug='info';
 assert(!k.fire('pointerdown',{clientY:40}).stopped,'Klick fern der Linie bleibt Kartenklick');
 c.Z.drehung_grad=0;assert(!k.fire('pointerdown',{clientY:190}).stopped,'Abweichender Raumbezug sperrt Ziehen');c.Z.drehung_grad=23;
 // YZ: X aus CSS-Pixeln, unabhängig von Zoom, Scrolloffset und Canvas-Auflösung.
 el('schnittachse').value='x';await c.KCSchnitte.aktualisieren();
 assert(k.fire('pointerdown',{clientX:400}).stopped);
 k.fire('pointermove',{clientX:105});assert.equal(el('schnittposition').value,'0.5');
 k.fire('pointerup',{clientX:105});await new Promise(r=>setImmediate(r));
 assert(requests.at(-1).includes('normal=x'));assert(requests.at(-1).includes('position=0.5'));
 el('schnittdetails').open=false;await c.KCSchnitte.aktualisieren();
 assert(!k.fire('pointerdown',{clientX:200}).stopped);
 console.log('Schnitt-UI: Feldwahl, Bodentiefen, Vegetation auf eigenem Gitter, Ablesung, Ziehen beider Achsen, Abbruch und Werkzeugschutz geprüft.');
}
testen().catch(e=>{console.error(e);process.exitCode=1});
