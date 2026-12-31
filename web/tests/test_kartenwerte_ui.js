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
const dach=K.text(K.eingabezelle({...z,schattendach_unterkante:[[3.2,0,0]],schattendach_code:[[0,0,0]]},0,0,leser));
assert(dach.includes('base: 3.2 m')&&dach.includes('roof: default')&&dach.includes('t_material: Laubstreu auf Lehm'));
assert(K.text(K.eingabezelle({...z,kartenherkunft:[[4,2,3]]},0,0,leser)).includes('source: 4'));
assert(K.text(K.eingabezelle({...z,boden_typ:[[6,0,0]]},0,0,leser)).includes('soil_type: 6'));
assert(K.text(K.eingabezelle({...z,gelaende:[[1.25,2,null]],gelaende_ursprung_m_nhn:110},0,0,leser)).includes('terrain_nhn: 111.25 m'));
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
 const ank=html.indexOf('const OPEN_ABRUF_EBENEN'),ende=html.indexOf('// ---------- Plan als Zeichenvorlage',ank);
 c.quelltext=(key,wert,params={})=>wert.replace(/\{(\w+)\}/g,(_,name)=>params[name]);
 c.seitentext=c.quelltext;
 vm.runInContext(html.slice(ank,ende),c);
 assert.match(c.openDataKern({kern_m:[102,82],fallback_m2:42}),/102 × 82 m · 42 m²/);
 assert.match(c.openDataAbruf({ebene:'alkis_nutzung',status:'EMPTY',uebernommen:0}),/Keine Objekte geliefert/);
 assert.match(c.openDataAbruf({ebene:'alkis_nutzung',status:'FAILED',uebernommen:0}),/Abruf fehlgeschlagen/);
 assert.match(c.openDataAbruf({ebene:'loD2_nrw',status:'FAILED',grund:'TIMEOUT',uebernommen:0}),/LoD2.*Zeitüberschreitung/);
 assert.match(c.openDataAbruf({ebene:'osm',status:'NOT_RUN',uebernommen:0}),/OpenStreetMap.*Nicht abgerufen/);
 assert.equal(c.openDataFortschritt(null),'');
 assert.equal(c.openDataFortschritt({quelle:'download.example',bytes:0}),'');
 assert.equal(c.openDataFortschritt({quelle:'download.example',bytes:12_300_000}),'Letzte Antwort von download.example · 12,3 MB empfangen');
 assert.match(html,/<span[^>]+data-import-animation[^>]+hidden[^>]+aria-hidden="true"/);
 Object.assign(c,{faelle:[{fall:'f',dx_m:2}],Z:{zelle_m:1},istRohausgabe:g=>g.startsWith('roh|'),katalogEintrag:()=>({einheit:'°C'}),diffAn:()=>true,uhr:v=>String(v),nullzeit:()=>9});
 vm.runInContext(html.slice(a,b),c);
 const e={fall:'f',titel:'T',g:'ta',zeit_s:3600,feld:[[30,31],[32,null]],differenz:[[1,2],[3,null]]};
 const q=c.kartenProbe(e,{i:0,j:1});assert.equal(q.position.X,3);assert.equal(q.position.Y,3);assert.equal(q.werte[0].einheit,'K');assert.equal(q.werte[0].wert,2);
 assert(K.text(c.kartenProbe(e,{i:1,j:1})).includes('kein Wert'));
 const planStart=html.indexOf('async function planeLaden()'),planEnd=html.indexOf("$('planhoch').onchange",planStart);
 assert.match(html,/<button[^>]+id="luftbild"[^>]+aria-pressed="false"[^>]*>Luftbild<\/button>/);
 const overlaywahl=html.match(/<details id="overlaywahl">[\s\S]*?<\/details>/)?.[0];
 assert(overlaywahl?.includes('id="plan"')&&overlaywahl.includes('id="planknopf"'));
 assert(html.indexOf('id="luftbild"')<html.indexOf(overlaywahl),'Luftbild muss oberhalb der aufklappbaren Wahl stehen');
 const gebiet=html.slice(html.indexOf('<div class="links">'),html.indexOf('<div class="mitte panel'));
 assert(gebiet.includes('id="kartentitel"'));
 const kopfwerkzeuge=html.slice(html.indexOf('<div class="kopfwerkzeuge">'),html.indexOf('</header>'));
 for(const id of ['falleinstellen','lernpfadstart','stufe']){   // Stufenwahl statt PALM-Häkchen (Teil 4a-C)
  assert(kopfwerkzeuge.includes(`id="${id}"`),`${id} gehört in die Kopfwerkzeugzeile`);
  assert.equal(html.split(`id="${id}"`).length,2,`${id} muss eindeutig bleiben`);
 }
 assert(!kopfwerkzeuge.includes('id="lernvorschau"')&&!kopfwerkzeuge.includes('id="lernprofilbox"'));
 assert(gebiet.includes('id="schulhoflernpfad"'));
 assert(!overlaywahl.includes('id="schulhoflernpfad"'));
 assert(!gebiet.includes('id="lernpfadstart"'));
 const katalog=lang=>JSON.parse(fs.readFileSync(path.join(root,'../i18n',lang+'.json'),'utf8'));
 for(const lang of ['de','en']){
  const labels=katalog(lang),buttons=Array.from({length:4},()=>Object.assign(element(),{setAttribute(k,v){this[k]=v}}));
  const controls=[],deck={KCSprache:{t:key=>labels[key]??key},document:{addEventListener(){},
   createElement:()=>Object.assign(element(),{appendChild(){},append(...children){controls.push(...children)},
    querySelectorAll:()=>buttons,addEventListener(){}}),
   createTextNode:text=>({text})}};
  const testCanvas={id:'testkarte',dataset:{},getAttribute:()=>null,parentNode:{insertBefore(){}},addEventListener(){}};
  vm.createContext(deck);vm.runInContext(fs.readFileSync(path.join(root,'kartenfenster.js'),'utf8'),deck);
  deck.KCKartenfenster.zoombar(testCanvas);
  assert.equal(buttons[0]['aria-label'],lang==='en'?'Zoom out (Ctrl + mouse wheel)':'Verkleinern (Strg + Mausrad)');
  assert(controls.some(x=>x.textContent===(lang==='en'?'Values':'Werte')));
 }
 assert.equal(katalog('de')['ui.plan.choose_overlay'],'Overlay wählen');
 assert.equal(katalog('en')['ui.plan.choose_overlay'],'Choose overlay');
 assert.equal(katalog('en')['ui.plan.aerial'],'Aerial image');
 let dateiauswahl=false;
 const dom={standort:{value:'hof'},planlage:{hidden:true},zoomtext:{},plan:{value:''},planknopf:{style:{}},plandeck:{value:'.35'},planstatus:{},
  planhoch:{click(){dateiauswahl=true}},
  karte:{width:100,height:150,style:{}},luftbild:{setAttribute(k,v){this[k]=v},classList:{toggle(){}}}};
 const anfragen=[],zeichnung=[];
 let status=200;
 Object.assign(c,{Z:{standort:'hof'},PLANBILD:null,LUFTBILD_PLAN:':luftbild',$:key=>dom[key],
  seitentext:(_,v)=>v,besc:v=>v,api:async()=>({projekt:true,plaene:[{name:'p1',datei:'p1.tif'}]}),
  px:()=>8,clearTimeout,setTimeout,meldung:()=>{},zeichnen:()=>{},
  fetch:async url=>{anfragen.push(url);return {ok:status===200,status,blob:async()=>({}),headers:{get:()=> 'he'}}},
  Image:class{async decode(){}},URL:{createObjectURL:()=> 'blob:test',revokeObjectURL:()=>{}},
  ctx:{save(){},restore(){},drawImage(...args){zeichnung.push([this.globalAlpha,...args.slice(1)])}}});
 vm.runInContext(html.slice(planStart,planEnd),c);
 dom.planknopf.onclick();assert(dateiauswahl,'Plan hochladen muss die Dateiauswahl öffnen');
 const ladeStart=html.indexOf('async function laden(sz,'),ladeEnd=html.indexOf('\n}\n',ladeStart)+2;
 vm.runInContext(html.slice(ladeStart,ladeEnd),c);
 let plaeneFertig,gezeigt=false;
 Object.assign(c,{planStandort:null,ZOOM:1,kontextSchliessen:()=>{},zeigen:()=>{gezeigt=true},faelleLaden:async()=>{},api:async url=>{
  if(url.startsWith('/api/zustand'))return {standort:'hof',szenario:'ist',x0:0};
  assert(gezeigt,'Karte zeigen, bevor die Planliste geladen wird');
  return new Promise(resolve=>{plaeneFertig=resolve});
 }});
 const start=await Promise.race([c.laden('ist'),new Promise(resolve=>setImmediate(()=>resolve('blockiert')))]);
 assert.equal(start,undefined,'Planliste darf den Kartenstart nicht blockieren');assert(gezeigt&&plaeneFertig);
 assert.equal(anfragen.length,0,'Luftbild erst nach Klick abrufen');
 await dom.luftbild.onclick();
 assert.equal(anfragen.at(-1),'/api/plan/luftbild?standort=hof');
 assert.equal(dom.luftbild['aria-pressed'],'true');
 plaeneFertig({projekt:true,plaene:[{name:'p1',datei:'p1.tif'}]});await new Promise(setImmediate);
 assert(dom.plan.innerHTML.includes('p1'));
 c.planMalen();assert.deepEqual(zeichnung.at(-1),[.35,0,0,100,150]);
 c.planFein();assert.equal(anfragen.length,1);
 await dom.luftbild.onclick();assert.equal(c.PLANBILD,null);
 await dom.luftbild.onclick();assert.equal(anfragen.length,1,'Ausschnitt beim Wiedereinblenden wiederverwenden');
 c.Z={...c.Z,x0:1};c.planZuruecksetzen();status=404;await dom.luftbild.onclick();
 assert(dom.planstatus.textContent.includes('kein Luftbild'));assert.equal(c.PLANBILD,null);
 status=200;dom.plan.value='p1';await dom.plan.onchange();
 assert.equal(anfragen.at(-1),'/api/plan/bild?standort=hof&name=p1&p=8');

 const luftbildAnfragen=anfragen.length;
 await c.laden('ist',{zustand:{...c.Z,lage_synthetisch:true},luftbild:true});
 assert.equal(dom.luftbild.disabled,true);assert.equal(dom.planlage.hidden,false);
 assert.equal(dom.luftbild['aria-pressed'],'false');
 await dom.luftbild.onclick();
 assert.equal(anfragen.length,luftbildAnfragen,'Kein Abruf für den Modellhof, auch bei direktem Aufruf');
 dom.plan.value='p1';await dom.plan.onchange();
 assert.equal(anfragen.at(-1),'/api/plan/bild?standort=hof&name=p1&p=8');

 const leerStart=html.indexOf('function leerprojektDaten('),leerEnd=html.indexOf("$('leerprojektneu').onclick",leerStart);
 vm.runInContext(html.slice(leerStart,leerEnd),c);
 let werkzeug,anfragenBeimZeichnen;
 const aufrufe=[],eingabe={name:'schule',titel:'Schulhof',breite:'51,5',laenge:'9.25',breite_m:'100',laenge_m:'80'};
 const kartierung={standort:'schule',szenario:'kartierung',x0:5000,leerprojekt:true};
 Object.assign(c,{FormData:class{constructor(form){this.form=form}get(name){return this.form[name]}},
  STANDORTE:[],verlinkterFall:null,metaCache:{},standortListe:()=>{},
  post:async (url,d)=>{aufrufe.push([url,d]);return url==='/api/projekt/leer'?{id:'schule'}:kartierung},
  api:async url=>url==='/api/standorte'?[{id:'schule'}]:{projekt:true,plaene:[]},
  zeigen:()=>{anfragenBeimZeichnen=anfragen.length},flaechenWerkzeugOeffnen:id=>{werkzeug=id}});
 const daten=c.leerprojektDaten(eingabe);
 assert.deepEqual(JSON.parse(JSON.stringify(daten)),{...eingabe,kuerzel:'',breite:51.5,laenge:9.25,breite_m:100,laenge_m:80});   // leeres Kürzel: Vorschlag aus dem Titel
 const vorher=anfragen.length;
 await c.leerprojektOeffnen(daten);
 assert.equal(anfragenBeimZeichnen,vorher,'Die neue Karte ist vor dem Luftbild sichtbar');
 assert.equal(anfragen.at(-1),'/api/plan/luftbild?standort=schule');
 assert.equal(dom.luftbild.disabled,false);assert.equal(dom.planlage.hidden,true);
 assert.deepEqual(aufrufe.map(([url])=>url),['/api/projekt/leer','/api/szenario']);
 assert.equal(aufrufe[1][1].name,'kartierung');assert.equal(werkzeug,'s_massnahmen');

 const lernStart=html.indexOf("$('schulhoflernpfad').onclick"),lernEnd=html.indexOf('function palmExperteAktiv()',lernStart);
 let lernpfad;
 dom.schulhoflernpfad={};
 const kartieren=JSON.parse(fs.readFileSync(path.join(root,'../lernpfade.json'),'utf8')).schulhof_kartieren;
 vm.runInContext(fs.readFileSync(path.join(root,'lernpfade.js'),'utf8'),c);
 Object.assign(c,{api:async route=>{assert.equal(route,'/api/lernpfad/kartieren');return kartieren},
  KCProfil:{aktuell:()=>({})},KCFallformular:{lernpfadOeffnen:(ctx,cfg)=>{lernpfad=cfg}}});
 vm.runInContext(html.slice(lernStart,lernEnd),c);await dom.schulhoflernpfad.onclick();
 assert.equal(lernpfad.schritte.length,4);
 for(const lang of ['de','en']){
  const katalogTexte=katalog(lang);
  assert.equal(lernpfad.titel[lang],katalogTexte['ui.school_mapping.learning_path']);
  for(const s of lernpfad.schritte){
   assert.equal(s.titel[lang],katalogTexte['ui.school_mapping.'+s.baustein+'.title']);
   assert.equal(s.text[lang],katalogTexte['ui.school_mapping.'+s.baustein+'.task']);
   assert.equal(s.abschluss[lang],katalogTexte['ui.school_mapping.'+s.baustein+'.done']);
  }
 }
 const kartenelemente=Object.fromEntries(['karte','kartenumgebung','legende','umgebungzeigen','umgebungverlassen','umgebungshinweis',
  'zoomumgebung','zoomtext','infobox','kartebox','ansicht','werkzeughinweis','opendata_offene_belaege',
  'material','bodenprofil','form','formkreis','radiusfeld'].map(id=>[id,element()]));
 kartenelemente.form.value='rechteck';
 kartenelemente.bodenprofil.options=[{}];
 kartenelemente.bodenprofil.closest=()=>({});
 kartenelemente.kartebox.scrollTo=()=>{};
 const uebersicht={spalten:300,zeilen:280,zelle_m:1};
 const karte={
  $:id=>kartenelemente[id],Z:{standort:'hof',szenario:'test',spalten:100,kartenkontext:true},
  zeichnen:()=>{},mfarbe:()=>{},quelltext:c.quelltext,KCQuellkarte:{uebersicht:()=>{}},
  KCKartenwerte:{ausblenden:()=>{},bodenTyp:K.bodenTyp},KCProfil:{werkzeug:()=>true,baumfeld:()=>{}},
  document:{querySelectorAll:()=>[],addEventListener(){}},AbortController,URLSearchParams,werkzeugHinweis:()=>'',
  K:{materialien:[{name:'rasen',wasser:false},{name:'wasser',wasser:true}]},seitentext:(_,fallback)=>fallback,
  meldung:()=>{},
  api:async()=>uebersicht,
 };
 vm.createContext(karte);
 const funktionen=(von,bis)=>vm.runInContext(html.slice(html.indexOf(von),html.indexOf(bis,html.indexOf(von))),karte);
 vm.runInContext('let kontextSichtbar=false, kontextAnfrage=null, zug=null, poly=null, werkzeug, quellmaske=null, domModus=null;',karte);
 funktionen('function kontextSchliessen()','// ---------- Karte bearbeiten');
 funktionen("$('ansicht').onchange=",'function inMeter(');
 funktionen('function materialEintrag(','function materialOptionen(');
 funktionen('function bodenwerkzeugAktualisieren(','function werkzeugWahl(');
 funktionen('function werkzeugWahl(w)',"document.querySelectorAll('#werkzeuge button').forEach(b=>");
 funktionen('function domKreisFormular(','function domKreisAnleitung()');
 funktionen('function offeneBelaegeMalen(','function zeichnen()');
 karte.HERK={3:['#e08a2c']};
 const pinsel={punkte:[],save(){},restore(){},fillRect(...pixel){this.punkte.push(pixel)}};
 const belaege={zeilen:1,spalten:4,zelle_m:2,gebaeude_hoehe:[[0,0,9,0]],herkunft:[[3,3,3,2]]};
 assert.equal(karte.offeneBelaegeMalen(pinsel,belaege,6),8);
 assert.deepEqual(pinsel.punkte,[[0,0,6,6],[6,0,6,6]],'Nur offene Freiflächen erscheinen orange');
 pinsel.punkte=[];
 assert.equal(karte.offeneBelaegeMalen(pinsel,{...belaege,kartenherkunft:[[4,3,3,2]]},6),4);
 assert.deepEqual(pinsel.punkte,[[6,0,6,6]],'Zugewiesene Zellen sind nicht mehr offen');
 assert.equal(karte.offeneBelaegeMalen(pinsel,{...belaege,kartenherkunft:[[4,4,3,2]]},6),0);
 karte.BODENFARBEN={2:'#a6d379',4:'#83a3db'};
 const boden={...belaege,boden_code:[[7,7,0,9]],boden_typ:[[0,4,0,0]],unterbau_vorgabe:2,
  bodenparameter:{7:{pavement_type:4},9:{water_type:4}}};
 const zahlen=[];
 Object.assign(pinsel,{fillText:code=>zahlen.push(code),strokeText:()=>{}});
 assert.equal(karte.bodenprofileMalen(pinsel,boden,6,6),false);
 assert.deepEqual(zahlen,[]);
 pinsel.punkte=[];
 assert.equal(karte.bodenprofileMalen(pinsel,boden,20,20),true);
 assert.deepEqual(zahlen,['2','4'],'Gebäude und Wasser haben keine eingezeichnete Typnummer');
 assert.equal(pinsel.punkte.length,3,'Zwei Profilfarben und eine zusätzliche Bodentypmarkierung');
 // Die Markierung gilt auch für einen bereits im Paket gespeicherten Typ im Ist ohne Maßnahmen.
 pinsel.punkte=[];
 const basisboden={...boden,szenario:'ist',massnahmen:[],boden_typ:[[4,0,0,0]]};
 karte.bodenprofileMalen(pinsel,basisboden,20,20);
 const markierungen=pinsel.punkte.filter(([_x,_y,breite,hoehe])=>breite<20&&hoehe<20);
 assert.equal(markierungen.length,1);
 assert(markierungen[0][0]>0&&markierungen[0][0]<20,'Markierung gehört zur ersten Zelle mit gespeichertem Typ');
 karte.zoomSetzen=z=>{assert.equal(z,1);karte.kontextSchliessen()};
 const umgebungOeffnen=()=>kartenelemente.zoomumgebung.onclick();
 const kernSichtbar=()=>{
  assert.equal(kartenelemente.karte.hidden,false);
  assert.equal(kartenelemente.kartenumgebung.hidden,true);
  assert.equal(kartenelemente.umgebungzeigen.hidden,false);
  assert.equal(kartenelemente.umgebungverlassen.hidden,true);
 };
 await umgebungOeffnen();
 assert.equal(kartenelemente.karte.hidden,true);
 assert.equal(kartenelemente.umgebungverlassen.hidden,false);
 assert.match(kartenelemente.umgebungshinweis.textContent,/300 × 280 m/);
 kartenelemente.opendata_offene_belaege.onclick();kernSichtbar();
 assert.equal(kartenelemente.ansicht.value,'offene-belaege');
 await umgebungOeffnen();
 kartenelemente.ansicht.value='herkunft';kartenelemente.ansicht.onchange();kernSichtbar();
 await umgebungOeffnen();karte.werkzeugWahl('rechteck');kernSichtbar();
 kartenelemente.material.value='rasen';kartenelemente.bodenprofil.value='4';
 const feld={rechteck:[0,0,1,1]};
 assert.deepEqual(JSON.parse(JSON.stringify(karte.belagsMassnahme('belag',feld))),{typ:'belag',...feld,material:'rasen',boden_typ:4});
 assert.match(html,/<button[^>]+data-w="bodenprofil"[^>]*>Bodenprofil<\/button>/);
 karte.werkzeugWahl('bodenprofil');
 assert.equal(kartenelemente.ansicht.value,'bodenprofile');
 assert.equal(kartenelemente.formkreis.hidden,false);
 kartenelemente.form.value='kreis';kartenelemente.form.onchange();
 assert.equal(kartenelemente.radiusfeld.hidden,false);
 assert.equal(kartenelemente.bodenprofil.options[0].textContent,'Bodenprofil wählen');
 assert.deepEqual(JSON.parse(JSON.stringify(karte.belagsMassnahme('belag',feld))),{typ:'belag',...feld,boden_typ:4});
 karte.werkzeugWahl('abriss');
 assert.equal(kartenelemente.form.value,'rechteck');
 assert.equal(kartenelemente.formkreis.hidden,true);
 assert.equal(kartenelemente.radiusfeld.hidden,true);
 karte.werkzeugWahl('rechteck');kartenelemente.material.value='wasser';kartenelemente.material.onchange();
 assert.equal(kartenelemente.bodenprofil.disabled,true);
 assert.deepEqual(JSON.parse(JSON.stringify(karte.belagsMassnahme('belag',feld))),{typ:'belag',...feld,material:'wasser'});
 await umgebungOeffnen();kartenelemente.zoomumgebung.onclick();kernSichtbar();
 let antwort,signal;
 karte.api=(_url,opt)=>new Promise(resolve=>{antwort=resolve;signal=opt.signal});
 const ladenUmgebung=umgebungOeffnen();
 kartenelemente.ansicht.onchange();assert.equal(signal.aborted,true);
 antwort(uebersicht);await ladenUmgebung;kernSichtbar();
 console.log('Kartenwerte, Luftbild und Wechsel zwischen Umgebung und Auswertekern geprüft.');
})().catch(e=>{console.error(e);process.exitCode=1});
