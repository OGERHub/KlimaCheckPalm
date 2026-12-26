/* Räumliche Schnitte fertiger LES-Ausgaben; kein Livezugriff und keine Interpolation. */
'use strict';
var KCSchnitte=(()=>{
 const el=id=>document.getElementById(id),metadaten=new Map(),positionen={};
 let auftrag=0,daten=null,schluessel='',ladend=null,letzteWahl='',linienzug=null,alterCursor=null;
 const text=(key,deutsch,params)=>seitentext('ui.sections.'+key,deutsch,params);
 const fmt=v=>Number(v.toFixed(3)).toLocaleString(globalThis.KCSprache?.sprache()||'de-DE'),normal=()=>el('schnittachse').value;
 function leeren(){zugAbbrechen();cursorZurueck();KCKartenwerte.ausblenden();el('schnittwerte').textContent='';el('schnittgrafik').oncontextmenu=null;el('schnittgrafik').onpointermove=null;auftrag++;daten=null;schluessel='';ladend=null;el('schnittgrafik').style.display='none';el('schnittlegende').textContent='';el('schnittvegetationshinweis').textContent=''}
 function cacheLeeren(){metadaten.clear();leeren()}
 function sperren(text){['schnittgroesse','schnittachse','schnittposition','schnittvegetation'].forEach(id=>el(id).disabled=true);el('schnitthinweis').textContent=text}
 async function aktualisieren(){const nr=++auftrag,panel=el('schnittpanel');
  zugAbbrechen();cursorZurueck();
  panel.classList.toggle('profil-weg',!KCProfil.auswahl('auswertungen','weitere'));
  if(REITER!=='einzeln'||!document.body.classList.contains('stufe-forschung')||!KCProfil.auswahl('auswertungen','weitere')){leeren();return}
  if(!el('schnittdetails').open){leeren();return}
  const fall=el('efall').value,f=faelle.find(f=>f.fall===fall);
  if(!f){leeren();sperren(text('select_run','Keine Simulation mit Ausgabe ausgewählt.'));zeichnen();return}
  if((f.modus||'les')!=='les'){leeren();sperren(text('surface_mode',`${fall}: Oberflächenmodus – kein räumlich berechnetes Luftvolumen.`,{case_id:fall}));zeichnen();return}
  if(f.status.zustand!=='fertig'){const code=f.status.zustand,status=seitentext('ui.runs.state.'+code,ZUSTAND[code]||code);
   leeren();sperren(text('unfinished',`${fall}: Status „${status}“. Die Schnittanzeige benötigt den Abschlussstatus „fertig“.`,{case_id:fall,status}));zeichnen();return}
  const mittel=el('emittel').checked,mkey=sprachPfad('/api/ergebnis/schnitte/meta',{fall,mittel});
  if(!metadaten.has(mkey))metadaten.set(mkey,api(mkey).catch(e=>({groessen:{},hinweise:[e.message]})));
  const m=await metadaten.get(mkey);if(nr!==auftrag)return;
  const gs=Object.keys(m.groessen),gsel=el('schnittgroesse'),alt=gsel.value;
  const gruppen=new Map();
  gs.forEach(g=>{const q=m.groessen[g],name=q.gruppe||'',gruppe=gruppen.get(name)||document.createElement('optgroup');
   if(!gruppen.has(name)){gruppe.label=name;gruppen.set(name,gruppe)}
   const o=document.createElement('option');o.value=g;o.textContent=q.titel+' ('+q.einheit+')';gruppe.append(o)});
  gsel.replaceChildren(...gruppen.values());
  if(gs.includes(alt))gsel.value=alt;
  const hinweise=m.hinweise||m.fehler||[];
  if(!gs.length){leeren();sperren(fall+': '+(hinweise.join('; ')||text('no_quantity','Keine freigegebene räumliche Luftgröße in der Ausgabe.')));zeichnen();return}
  ['schnittgroesse','schnittachse','schnittposition'].forEach(id=>el(id).disabled=false);
  const g=gsel.value,a=normal(),c=m.groessen[g].koordinaten[a],p=el('schnittposition'),wahl=fall+'|'+g+'|'+a;
  el('schnittvegetation').disabled=a==='z'||m.groessen[g].koordinaten.z.at(-1)<=0;
  if(wahl===letzteWahl&&p.value!=='')positionen[wahl]=+p.value;
  p.replaceChildren(...c.map(v=>{const o=document.createElement('option');o.value=String(v);o.textContent=fmt(v)+' m';return o}));
  if(c.includes(positionen[wahl]))p.value=String(positionen[wahl]);
  else p.value=String(a==='z'?c.reduce((b,v)=>Math.abs(v-1.5)<Math.abs(b-1.5)?v:b,c[0]):c[Math.floor(c.length/2)]);
  letzteWahl=wahl;el('schnittpositionsname').textContent=a.toUpperCase()+' = ';
  const h=ortszeitJetzt();if(h===null){leeren();el('schnitthinweis').textContent=(globalThis.kcD??String)('Keine Ausgabezeit gewählt.');zeichnen();return}
  const key=sprachPfad('/api/ergebnis/schnitt',{fall,groesse:g,normal:a,position:p.value,zeit_s:(h-nullzeit(fall))*3600,mittel,
   vegetation:el('schnittvegetation').checked&&!el('schnittvegetation').disabled});
  try{
   if(key!==schluessel){daten=null;el('schnittgrafik').style.display='none';el('schnittlegende').textContent='';el('schnitthinweis').textContent=(globalThis.kcD??String)('Schnitt laden …');
    schluessel=key;ladend=api(key)}
   const d=await ladend;if(nr!==auftrag)return;daten=d;zeichnenSchnitt();zeichnen();
   const axis=a.toUpperCase(),position=fmt(d.position_m),ausgabe=ausgabeArtText(d.mittel),zeit=uhr(nullzeit(fall)+d.zeit_s/3600);
   const height_reference=d.hoehenbezug||m.hoehenbezug||text('height_reference','Z über dem PALM-Modellnullpunkt');
   const bestand=m.ausgabestufe?text('available',`${gs.length} gespeicherte Volumenfelder · Ausgabestufe ${m.ausgabestufe}`,
    {count:gs.length,level:m.ausgabestufe}):'';
   el('schnitthinweis').textContent=text('caption_reference',`${axis} = ${position} m · ${ausgabe} · ${zeit} Uhr · ${height_reference}. X/Y folgen den Modellachsen.`,
    {axis,position,output_kind:ausgabe,time:zeit,height_reference})+(bestand?' '+bestand+'.':'')+(hinweise.length?' '+hinweise.join('; '):'');
  }catch(e){if(nr!==auftrag)return;leeren();el('schnitthinweis').textContent=e.message;zeichnen()}
 }
 function grenzen(c,achse,dx){const minimum=achse==='z'&&c[0]<0?-Infinity:0;
  if(c.length===1)return [Math.max(minimum,c[0]-dx/2),c[0]+dx/2];
  const b=[Math.max(minimum,c[0]-(c[1]-c[0])/2)];for(let i=1;i<c.length;i++)b.push((c[i-1]+c[i])/2);
  const oben=c[c.length-1]+(c[c.length-1]-c[c.length-2])/2;
  b.push(achse==='z'&&c.at(-1)<0?Math.min(0,oben):oben);return b}
 function zeichnenSchnitt(){if(!daten)return;const d=daten,c=el('schnittgrafik'),g=c.getContext('2d'),L=60,R=18,O=15,U=40;
  const hx=grenzen(d.h_m,d.horizontal,d.dx_m),vy=grenzen(d.v_m,d.vertikal,d.dx_m),breite=hx.at(-1)-hx[0],hoehe=vy.at(-1)-vy[0],f=Math.min(800/breite,440/hoehe);
  c.width=Math.ceil(breite*f)+L+R;c.height=Math.ceil(hoehe*f)+O+U;c.style.display='block';
  const X=x=>L+(x-hx[0])*f,Y=y=>O+(vy.at(-1)-y)*f,w=d.feld.flat().filter(v=>v!==null&&isFinite(v)),lo=perzentil(w,.02),hi0=perzentil(w,.98),hi=hi0>lo?hi0:lo+1;
  for(let i=0;i<d.feld.length;i++)for(let j=0;j<d.feld[i].length;j++){const v=d.feld[i][j];g.fillStyle=v===null||!isFinite(v)?'#777':farbe((v-lo)/(hi-lo));g.fillRect(X(hx[j]),Y(vy[i+1]),(hx[j+1]-hx[j])*f+.5,(vy[i+1]-vy[i])*f+.5)}
  vegetationZeichnen(g,d,X,Y,f,[L,O,breite*f,hoehe*f]);
  g.fillStyle='#415c64';g.font='12px system-ui';g.strokeStyle='#9fb3b6';g.strokeRect(L,O,breite*f,hoehe*f);
  for(let i=0;i<=4;i++){const x=hx[0]+breite*i/4,y=vy[0]+hoehe*i/4;g.fillText(fmt(x),X(x)-12,c.height-22);g.fillText(fmt(y),4,Y(y)+4)}
  g.fillText(d.horizontal.toUpperCase()+' (m)',c.width-65,c.height-5);g.fillText(d.vertikal.toUpperCase()+' (m)',4,12);
  el('schnittlegende').textContent=w.length?text('scale',`Skala aus den Daten (2.–98. Perzentil): ${fmt(lo)} … ${fmt(hi)} ${d.einheit}. Grau: Gebäude, Gelände oder kein Wert.`,
   {lower:fmt(lo),upper:fmt(hi),unit:d.einheit}):text('no_values','Keine gültigen Werte in dieser Ebene.');
  zoombar(c);KCKartenwerte.binden(c,e=>{if(daten!==d)return null;
   const r=c.getBoundingClientRect(),x=(e.clientX-r.left)*c.width/r.width,y=(e.clientY-r.top)*c.height/r.height,
    xx=hx[0]+(x-L)/f,yy=vy.at(-1)-(y-O)/f;
   const j=hx.findIndex((v,k)=>k<hx.length-1&&xx>=v&&xx<hx[k+1]),i=vy.findIndex((v,k)=>k<vy.length-1&&yy>=v&&yy<vy[k+1]);
   if(i<0||j<0)return null;
   const zeit=uhr(nullzeit(d.fall)+d.zeit_s/3600),ausgabe=ausgabeArtText(d.mittel);
   const werte=[{name:d.titel,wert:d.feld[i][j],einheit:d.einheit}];
   for(const v of d.vegetation?.volumen||[]){const wert=vegetationswert(v,xx,yy);if(wert!==null)werte.push({name:v.titel,wert,einheit:v.einheit})}
   return KCKartenwerte.projiziert({titel:d.titel,position:{[d.normal.toUpperCase()]:d.position_m,[d.horizontal.toUpperCase()]:d.h_m[j],[d.vertikal.toUpperCase()]:d.v_m[i]},
    kontext:text('point',`Fall ${d.fall} · ${ausgabe} · ${zeit} Uhr`,{case_id:d.fall,output_kind:ausgabe,time:zeit}),
    bezug:text('point_reference_dynamic','Gespeicherte Gitterposition · X/Y: Modellachsen · '+d.hoehenbezug,
     {height_reference:d.hoehenbezug||text('height_reference','Z über dem PALM-Modellnullpunkt')}),werte},d.raumbezug);
  },el('schnittwerte'),meldung);
 }
 function vegetationswert(v,x,z){const hx=grenzen(v.h_m,'x',v.dx_m),vz=grenzen(v.v_m,'z',v.dx_m),
  j=hx.findIndex((a,k)=>k<hx.length-1&&x>=a&&x<hx[k+1]),i=vz.findIndex((a,k)=>k<vz.length-1&&z>=a&&z<vz[k+1]);
  const wert=v.feld[i]?.[j];return Number.isFinite(wert)&&wert>0?wert:null}
 function vegetationZeichnen(g,d,X,Y,f,rahmen){
  const hinweis=el('schnittvegetationshinweis'),veg=d.vegetation;hinweis.textContent='';if(!veg)return;
  g.save();g.beginPath();g.rect(...rahmen);g.clip();
  for(const v of veg.volumen){const hx=grenzen(v.h_m,'x',v.dx_m),vz=grenzen(v.v_m,'z',v.dx_m),blatt=v.groesse==='pcm_lad';
   g.fillStyle=blatt?'rgba(26,122,50,.12)':'rgba(119,74,25,.08)';g.strokeStyle=blatt?'#176b2d':'#774a19';g.lineWidth=1;g.setLineDash(blatt?[]:[3,3]);
   const da=(i,j)=>Number.isFinite(v.feld[i]?.[j])&&v.feld[i][j]>0;
   for(let i=0;i<v.feld.length;i++)for(let j=0;j<v.feld[i].length;j++){if(!da(i,j))continue;
    const x=X(hx[j]),y=Y(vz[i+1]),w=(hx[j+1]-hx[j])*f,h=(vz[i+1]-vz[i])*f;
    g.fillRect(x,y,w,h);g.beginPath();
    if(!da(i,j-1)){g.moveTo(x,y);g.lineTo(x,y+h)}if(!da(i,j+1)){g.moveTo(x+w,y);g.lineTo(x+w,y+h)}
    if(!da(i+1,j)){g.moveTo(x,y);g.lineTo(x+w,y)}if(!da(i-1,j)){g.moveTo(x,y+h);g.lineTo(x+w,y+h)}
    if(w>8&&h>8){g.moveTo(x,y+h);g.lineTo(x+w,y)}g.stroke();
   }
  }
  if(veg.boden){const b=veg.boden;g.strokeStyle='#248138';g.lineWidth=3;g.setLineDash([]);g.beginPath();
   b.z_m.forEach((z,j)=>{if(z===null||!Number.isFinite(z))return;g.moveTo(X(b.h_m[j]-b.dx_m/2),Y(z));g.lineTo(X(b.h_m[j]+b.dx_m/2),Y(z))});g.stroke()}
  g.restore();
  hinweis.textContent=text('vegetation_legend','Grün: Blattflächen · Braun: Astflächen · grüne Geländelinie: Bodenbewuchs ohne Wuchshöhe.');
  const zeiten=veg.volumen.map(v=>v.titel+': '+ausgabeArtText(v.mittel)+' '+uhr(nullzeit(d.fall)+v.zeit_s/3600));
  if(zeiten.length)hinweis.textContent+=' '+zeiten.join(' · ')+'.';
  if(veg.hinweise.length)hinweis.textContent+=' '+text('vegetation_missing','Vegetationsdaten teilweise nicht verfügbar; fehlende Bestandteile werden nicht ergänzt.');
 }
 function linieSichtbar(){return daten&&el('schnittdetails').open&&REITER==='einzeln'&&document.body.classList.contains('stufe-forschung')&&KCProfil.auswahl('auswertungen','weitere')&&daten.fall===el('efall').value&&daten.normal!=='z'&&Z&&
  daten.kern_form[0]===Z.zeilen&&daten.kern_form[1]===Z.spalten&&daten.dx_m===Z.zelle_m&&Math.abs(daten.drehung_grad-(Z.drehung_grad||0))<=1e-6}
 function linie(g,p){if(!linieSichtbar())return;
  const pos=linienzug?.position??daten.position_m,x=pos/Z.zelle_m*p,y=(Z.zeilen-pos/Z.zelle_m)*p;
  g.save();g.strokeStyle='#096eae';g.lineWidth=3;g.setLineDash([8,5]);g.beginPath();
  if(daten.normal==='x'){g.moveTo(x,0);g.lineTo(x,Z.zeilen*p)}else{g.moveTo(0,y);g.lineTo(Z.spalten*p,y)}g.stroke();g.restore();
 }
 function cursorZurueck(){if(alterCursor!==null){el('karte').style.cursor=alterCursor;alterCursor=null}}
 function zugAbbrechen(){if(!linienzug)return;const z=linienzug;linienzug=null;el('schnittposition').value=z.vorher;
  const k=el('karte');if(k.hasPointerCapture(z.id))k.releasePointerCapture(z.id);cursorZurueck()}
 function bedienbar(){return linieSichtbar()&&werkzeug==='info'&&!globalThis.KCMaterialeditor?.wartet()&&
  !(typeof quelleAktiv==='function'&&quelleAktiv())&&!(typeof zug!=='undefined'&&zug)&&!(typeof poly!=='undefined'&&poly)}
 function zeigerPosition(e){const r=el('karte').getBoundingClientRect();return daten.normal==='x'?
  (e.clientX-r.left)/r.width*Z.spalten*Z.zelle_m:(1-(e.clientY-r.top)/r.height)*Z.zeilen*Z.zelle_m}
 function trifft(e){if(!bedienbar()||e.shiftKey||e.ctrlKey||e.altKey||e.metaKey)return false;
  const r=el('karte').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)return false;
  const skala=daten.normal==='x'?r.width/(Z.spalten*Z.zelle_m):r.height/(Z.zeilen*Z.zelle_m);
  return Math.abs(zeigerPosition(e)-daten.position_m)*skala<=8}
 const karte=el('karte');
 karte.addEventListener('pointerdown',e=>{if(e.button!==0||!trifft(e))return;
  e.preventDefault();e.stopImmediatePropagation();KCKartenwerte.ausblenden();
  linienzug={id:e.pointerId,vorher:el('schnittposition').value,position:daten.position_m};karte.setPointerCapture(e.pointerId);
 },true);
 karte.addEventListener('pointermove',e=>{
  if(linienzug){if(e.pointerId!==linienzug.id)return;e.preventDefault();e.stopImmediatePropagation();
   const c=Array.from(el('schnittposition').options,o=>+o.value),p=zeigerPosition(e);
   linienzug.position=c.reduce((a,b)=>Math.abs(b-p)<Math.abs(a-p)?b:a,c[0]);el('schnittposition').value=String(linienzug.position);zeichnen();return}
  if(trifft(e)){if(alterCursor===null)alterCursor=karte.style.cursor;karte.style.cursor=daten.normal==='x'?'ew-resize':'ns-resize';KCKartenwerte.ausblenden();e.stopImmediatePropagation()}
  else cursorZurueck();
 },true);
 karte.addEventListener('pointerup',e=>{if(!linienzug||e.pointerId!==linienzug.id)return;e.preventDefault();e.stopImmediatePropagation();
  const z=linienzug;linienzug=null;if(karte.hasPointerCapture(e.pointerId))karte.releasePointerCapture(e.pointerId);cursorZurueck();
  if(String(z.position)!==z.vorher)void aktualisieren();else zeichnen();
 },true);
 for(const name of ['pointercancel','lostpointercapture'])karte.addEventListener(name,e=>{if(linienzug&&e.pointerId===linienzug.id){zugAbbrechen();zeichnen()}},true);
 karte.addEventListener('pointerleave',()=>{if(!linienzug)cursorZurueck()});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&linienzug){e.preventDefault();zugAbbrechen();zeichnen()}});
 ['schnittgroesse','schnittachse','schnittposition'].forEach(id=>el(id).onchange=aktualisieren);
 el('schnittvegetation').onchange=aktualisieren;
 el('schnittdetails').ontoggle=()=>{if(el('schnittdetails').open)return aktualisieren();leeren();zeichnen()};
 return {aktualisieren,cacheLeeren,leeren,zeichnen:zeichnenSchnitt,linie};
})();
