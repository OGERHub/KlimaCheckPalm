/* Koordinaten/Nullwerte/Zoom und Clipboardgrenzen ohne Browser oder Modelldaten. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.join(__dirname,'../klimacheck_web/static'),elemente=[];let kopie='',fallback=false,auswahl;
const element=()=>({hidden:false,textContent:'',style:{},offsetWidth:220,offsetHeight:100,classList:{add:()=>{}},
 setAttribute:()=>{},select(){auswahl=this.value},remove:()=>{},focus:()=>{}});
const c={innerWidth:800,innerHeight:600,navigator:{clipboard:{writeText:async t=>{kopie=t}}},
 document:{createElement:element,body:{appendChild:e=>elemente.push(e)},activeElement:null,execCommand:name=>{assert.equal(name,'copy');kopie=auswahl;return fallback}}};
vm.createContext(c);vm.runInContext(fs.readFileSync(path.join(root,'kartenwerte.js'),'utf8'),c);
const K=c.KCKartenwerte,rect={left:100,top:50,width:400,height:200},canvas={getBoundingClientRect:()=>rect},zeile=element(),ev={clientX:400,clientY:75};
assert.equal(K.raster(ev,canvas,2,4).i,0);assert.equal(K.raster(ev,canvas,2,4).j,3);
assert.equal(K.raster({clientX:500,clientY:75},canvas,2,4),null,'Rechter Rand wird nicht auf letzte Zelle geklemmt');
rect.width=800;assert.equal(K.raster(ev,canvas,2,4).j,1,'CSS-Zoom muss Rasterposition erhalten');rect.width=400;
const p={titel:'Temperatur',position:{X:1.5,Y:3.5,Z:26},kontext:'Fall f · 15 Uhr',werte:[{name:'T',wert:0,einheit:'°C'},{name:'Lücke',wert:null,einheit:'K'}]};
K.binden(canvas,e=>K.raster(e,canvas,2,4)?p:null,zeile);
canvas.onpointermove(ev);assert.equal(elemente[0].hidden,false);assert(elemente[0].textContent.includes('T: 0 °C'));assert(elemente[0].textContent.includes('Lücke: kein Wert'));
assert(zeile.textContent.includes('Z = 26 m'));canvas.onpointerleave();assert(elemente[0].hidden&&elemente[1].hidden);
const z={standort:'mof',szenario:'ist',epsg:25832,x0:477738,y0:5632086,drehung_grad:0,zelle_m:1,zeilen:1,spalten:3,
 boden_code:[[102,3,0]],bodenparameter:{102:{soil_type:2,albedo:.08,z0:.005}},gelaende:[[261,262,null]],
 gebaeude_hoehe:[[0,0,9]],wand_code:[[0,0,10]],gebaeude_materialien:{10:'Lehmwand'},veg_typ:[[3,0,0]],
 veg_hoehe:[[15,0,0]],veg_lai:[[2.6,0,0]],herkunft:[[1,2,3]]};
const leser={text:key=>key.split('.').at(-1),material:code=>({102:'Laubstreu auf Lehm',3:'Wiese'}[code]),
 herkunft:code=>String(code),gebaeudetyp:code=>code};
const streu=K.text(K.eingabezelle(z,0,0,leser));
for(const zeile of ['t_material: Laubstreu auf Lehm','soil_type: 2','albedo: 0.08','z0: 0.005 m',
 'terrain: 261 m','vegetation: stand','vegetation_height: 15 m','veg_lai: 2.6 m²/m²'])assert(streu.includes(zeile),zeile);
const wiese=K.text(K.eingabezelle(z,0,1,leser));
assert(wiese.includes('t_material: Wiese')&&!wiese.includes('veg_lai:')&&!wiese.includes('soil_type:'));
assert(K.text(K.eingabezelle(z,0,2,leser)).includes('wall: Lehmwand'));
assert.equal(K.eingabezelle(z,0,3,leser),null);
(async()=>{let blockiert=false;await canvas.oncontextmenu({...ev,preventDefault:()=>blockiert=true});assert(blockiert);assert(kopie.includes('Fall f')&&kopie.includes('X = 1.5 m'));
 K.setzen(false);canvas.onpointermove(ev);assert(elemente[0].hidden&&elemente[1].hidden,'Abschalten muss Anzeige verbergen');
 await canvas.oncontextmenu({...ev,preventDefault:()=>{}});assert(kopie.includes('Z = 26 m'),'Kopieren bleibt ausgeschaltet möglich');
 K.setzen(true);canvas.onpointermove(ev);assert.equal(elemente[0].hidden,false);
 const proj=K.projiziert({position:{X:2.5,Y:1.5,Z:26},bezug:'Modell'}, {epsg:25832,x0:1001,y0:1999,drehung_grad:90});
 assert.equal(proj.position.Ost,1002.5);assert.equal(proj.position.Nord,1996.5);assert(proj.bezug.includes('EPSG:25832'));
 assert(K.projiziert({position:{X:1,Y:2},bezug:'Modell'},null).bezug.includes('nicht verfügbar'));
 const alt=kopie;await canvas.oncontextmenu({clientX:0,clientY:0,preventDefault:()=>{throw Error('Außerhalb Browsermenü behalten')}});assert.equal(kopie,alt);
 c.navigator.clipboard.writeText=async()=>{throw Error('keine sichere Browserumgebung')};fallback=true;await K.kopieren('LAN-Kopie');assert.equal(kopie,'LAN-Kopie');
 fallback=false;await assert.rejects(K.kopieren('gesperrt'),/Zwischenablage/);
 // Ergebnisfelder: analytische Zellmitten, Norden oben, Differenz in K und Null erhalten.
 const html=fs.readFileSync(path.join(root,'index.html'),'utf8'),a=html.indexOf('function kartenProbe('),b=html.indexOf('function zelle(',a);
 Object.assign(c,{faelle:[{fall:'f',dx_m:2}],Z:{zelle_m:1},katalogEintrag:()=>({einheit:'°C'}),diffAn:()=>true,uhr:v=>String(v),nullzeit:()=>9});
 vm.runInContext(html.slice(a,b),c);
 const e={fall:'f',titel:'T',g:'ta',zeit_s:3600,feld:[[30,31],[32,null]],differenz:[[1,2],[3,null]]};
 const q=c.kartenProbe(e,{i:0,j:1});assert.equal(q.position.X,3);assert.equal(q.position.Y,3);assert.equal(q.werte[0].einheit,'K');assert.equal(q.werte[0].wert,2);
 assert(K.text(c.kartenProbe(e,{i:1,j:1})).includes('kein Wert'));
 console.log('Kartenwerte: Zoom, Zellmitten, Null/0, Einheiten, Clipboard/LAN-Fallback und Browsermenü geprüft.');
})().catch(e=>{console.error(e);process.exitCode=1});
