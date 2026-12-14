/* Ergebniskarten: Zoom, schwebende Fenster und gemeinsamer Zeiger. Nur Darstellung, keine Datenabfragen.
   Zustand (Zoom, Ausschnitt, offenes Fenster) hängt an Canvas-Id + Titel und übersteht das Neuzeichnen,
   z. B. nach einem Messpunkt oder einem Zeitwechsel. */
'use strict';
globalThis.KCKartenfenster=(()=>{
 const ZUSTAND=new Map(),FENSTER=new Map(),ALLE=new Set();
 let ebene=1000,versatz=0;
 function text(name,de){
  const key='ui.map_window.'+name,wort=globalThis.KCSprache?.t(key);
  return wort&&wort!==key?wort:de}
 function beschriften(knopf,name,de){
  if(globalThis.KCSprache?.binden){
   for(const attr of ['title','aria-label'])KCSprache.binden(knopf,'ui.map_window.'+name,de,{},attr);
  }else{knopf.title=text(name,de);knopf.setAttribute('aria-label',knopf.title)}
 }
 function label(e,name,de,attr=null){
  if(globalThis.KCSprache?.binden)return KCSprache.binden(e,'ui.map_window.'+name,de,{},attr);
  if(attr)e.setAttribute(attr,text(name,de));else e.textContent=text(name,de);
  return e
 }
 const div=k=>{const e=document.createElement('div');if(k)e.className=k;return e};
 function titelVon(c,eltern=c.parentElement,v=c.previousElementSibling){let h=null,e=eltern;for(let n=0;e&&n<5&&!h;n++,e=e.parentElement)h=e.querySelector(':scope > h3');
  const kopf=h?(h.childNodes[0]?.textContent||h.textContent).trim():'',
   teil=v&&v.classList.contains('hint')?v.textContent.trim():'';
  return [kopf,teil].filter(Boolean).join(' · ')||c.getAttribute('aria-label')||c.id||text('map','Karte')}
 function oben(){let f=null;FENSTER.forEach(x=>{if(x.isConnected&&(!f||+x.style.zIndex>+f.style.zIndex))f=x});return f}
 document.addEventListener('keydown',ev=>{if(ev.key!=='Escape')return;const f=oben();if(f){ev.preventDefault();f._schliessen?.()}});
 document.addEventListener('kc-sprache',()=>FENSTER.forEach(f=>{
  if(!f.isConnected)return;
  const titel=f._titel?.();if(!titel)return;
  f.querySelector('.kfkopf span').textContent=titel;f.setAttribute('aria-label',titel);
 }));
 function einpassen(g,seite){const hmax=innerHeight-90,wmax=innerWidth-24,rand=46;let h=Math.min(hmax,760),w=(h-rand)/seite+10;
  if(w>wmax){w=wmax;h=(w-10)*seite+rand}g.w=Math.round(Math.max(260,w));g.h=Math.round(Math.max(220,h))}
 function fensterBauen(st,titel,seite){const f=div('kfenster');f.setAttribute('role','dialog');f.setAttribute('aria-label',titel);
  f.innerHTML='<div class="kfkopf"><span></span><span class="kfknoepfe"></span><button type="button" class="kfzu">✕</button></div><div class="kfrumpf"></div>';
  f.querySelector('.kfkopf span').textContent=titel;
  label(f.querySelector('.kfkopf'),'drag','Ziehen verschiebt, Doppelklick passt das Fenster an die Karte an','title');
  beschriften(f.querySelector('.kfzu'),'return','Zurück in die Seite (Esc)');
  if(!st.fenster){versatz=(versatz+28)%168;st.fenster={x:0,y:70+versatz,w:0,h:0};einpassen(st.fenster,seite);st.fenster.x=Math.max(8,innerWidth-st.fenster.w-24-versatz)}
  const g=st.fenster,lage=()=>{g.w=Math.min(g.w,innerWidth-8);g.h=Math.min(g.h,innerHeight-8);   // Kopf mit ✕ bleibt immer im Bild
   g.x=Math.max(0,Math.min(g.x,innerWidth-g.w-4));g.y=Math.max(0,Math.min(g.y,innerHeight-g.h-4));
   Object.assign(f.style,{left:g.x+'px',top:g.y+'px',width:g.w+'px',height:g.h+'px'})};
  lage();f.style.zIndex=++ebene;document.body.appendChild(f);
  f.addEventListener('pointerdown',()=>{f.style.zIndex=++ebene},true);
  const kopf=f.querySelector('.kfkopf');let start=null;
  kopf.addEventListener('pointerdown',ev=>{if(ev.target.closest('button,label'))return;start={x:ev.clientX-g.x,y:ev.clientY-g.y};kopf.setPointerCapture(ev.pointerId)});
  kopf.addEventListener('pointermove',ev=>{if(!start)return;g.x=ev.clientX-start.x;g.y=ev.clientY-start.y;lage()});
  kopf.addEventListener('pointerup',()=>{start=null});
  kopf.querySelector('.kfzu').onclick=()=>f._schliessen?.();
  kopf.addEventListener('dblclick',ev=>{if(ev.target.closest('button,label'))return;einpassen(g,f._seite||seite);lage();f._anpassen?.()});
  if(globalThis.ResizeObserver)new ResizeObserver(()=>{if(!f.isConnected)return;g.w=f.offsetWidth;g.h=f.offsetHeight;lage();f._anpassen?.()}).observe(f);
  return f}
 function zoombar(c){if(c.dataset.zoom)return;c.dataset.zoom='1';
  const eltern=c.parentElement,nachbar=c.previousElementSibling,kartentitel=()=>titelVon(c,eltern,nachbar);
  const titel=kartentitel(),key=(c.id||'karte')+'|'+titel,st=ZUSTAND.get(key)||{z:1,fx:.5,fy:.5,fenster:null,offen:false};ZUSTAND.set(key,st);
  const r=div('zoomrahmen'),box=div('zoombox'),k=div('zoomknoepfe');c.parentNode.insertBefore(r,c);box.appendChild(c);r.append(box,k);
  k.innerHTML='<button type="button">−</button><button type="button">+</button><button type="button">⟲</button><button type="button" class="kfauf">⤢</button>';
  // Kleine Ergebniskarten: „Groß“ öffnet die Größe (data-gross) in der großen Ergebniskarte (KCGrossOeffnen)
  const gross=document.createElement('button');gross.type='button';gross.className='kfgross';label(gross,'big_label','Groß');
  beschriften(gross,'big','In der großen Karte öffnen');k.appendChild(gross);
  gross.onclick=()=>globalThis.KCGrossOeffnen?.(c.dataset.gross);
  const grossSichtbar=()=>{gross.hidden=!c.dataset.gross||!globalThis.KCGrossOeffnen};grossSichtbar();
  if(globalThis.MutationObserver)new MutationObserver(grossSichtbar).observe(c,{attributes:true,attributeFilter:['data-gross']});
  const l=document.createElement('label'),w=document.createElement('input');w.type='checkbox';w.setAttribute('data-kartenwerte','');
  label(l,'values_hint','Werte am Zeiger in allen Karten ein-/ausschalten; Rechtsklick kopiert weiterhin','title');
  l.append(w,label(document.createElement('span'),'values','Werte'));k.appendChild(l);
  globalThis.KCKartenwerte?.schalter(w);
  const imFenster=()=>!!r.closest('.kfenster');
  const passend=()=>{if(!imFenster())return null;const a=(c.height||1)/(c.width||1);return Math.max(50,Math.min(box.clientWidth,box.clientHeight/a))};
  const anwenden=()=>{const b=passend();c.style.width=b?(b*st.z)+'px':(100*st.z)+'%'};
  const merken=()=>{const a=c.getBoundingClientRect(),b=box.getBoundingClientRect();if(!a.width||!a.height)return;
   st.fx=(b.left+box.clientWidth/2-a.left)/a.width;st.fy=(b.top+box.clientHeight/2-a.top)/a.height};
  const mitte=()=>{const a=c.getBoundingClientRect();box.scrollLeft=st.fx*a.width-box.clientWidth/2;box.scrollTop=st.fy*a.height-box.clientHeight/2};
  const setz=(nz,um)=>{const a=c.getBoundingClientRect(),b=box.getBoundingClientRect();
   const fx=um?(um[0]-a.left)/a.width:(box.scrollLeft+box.clientWidth/2)/a.width,fy=um?(um[1]-a.top)/a.height:(box.scrollTop+box.clientHeight/2)/a.height;
   const ax=um?um[0]-b.left:box.clientWidth/2,ay=um?um[1]-b.top:box.clientHeight/2;st.z=Math.max(1,Math.min(8,nz));anwenden();
   const n=c.getBoundingClientRect();box.scrollLeft=fx*n.width-ax;box.scrollTop=fy*n.height-ay;merken()};
  const [aus,ein,ganz,auf]=k.querySelectorAll('button');
  beschriften(aus,'zoom_out','Verkleinern (Strg + Mausrad)');
  beschriften(ein,'zoom_in','Vergrößern (Strg + Mausrad)');
  beschriften(ganz,'fit','Ganze Karte');
  beschriften(auf,'open','In eigenem Fenster: verschieben am Kopf, Größe an der Ecke ziehen; Esc schließt');
  aus.onclick=()=>setz(st.z/1.5);ein.onclick=()=>setz(st.z*1.5);ganz.onclick=()=>setz(1);
  box.addEventListener('wheel',ev=>{if(!ev.ctrlKey&&!imFenster())return;ev.preventDefault();setz(st.z*(ev.deltaY<0?1.5:1/1.5),[ev.clientX,ev.clientY])},{passive:false});
  box.addEventListener('scroll',merken,{passive:true});
  let zug=null;   // Ausschnitt ziehen: mittlere Maustaste oder Umschalt + linke Taste (linke Taste allein setzt Messpunkte)
  box.addEventListener('pointerdown',ev=>{if(!(ev.button===1||(ev.button===0&&ev.shiftKey)))return;ev.preventDefault();ev.stopPropagation();
   zug={x:ev.clientX,y:ev.clientY,l:box.scrollLeft,t:box.scrollTop};box.setPointerCapture(ev.pointerId);box.classList.add('kfzug')},true);
  box.addEventListener('pointermove',ev=>{if(!zug)return;box.scrollLeft=zug.l-(ev.clientX-zug.x);box.scrollTop=zug.t-(ev.clientY-zug.y)});
  const zugEnde=()=>{zug=null;box.classList.remove('kfzug')};box.addEventListener('pointerup',zugEnde);box.addEventListener('pointercancel',zugEnde);
  let platz=null;
  function oeffnen(){if(imFenster())return;let f=FENSTER.get(key);const seite=(c.height||1)/(c.width||1);if(!f||!f.isConnected){f=fensterBauen(st,kartentitel(),seite);FENSTER.set(key,f)}f._seite=seite;f._titel=kartentitel;
   f.querySelector('.kfknoepfe').replaceChildren(k);
   const rumpf=f.querySelector('.kfrumpf'),zeile=c._kartenwertZeile&&r.nextElementSibling===c._kartenwertZeile?c._kartenwertZeile:null;
   platz=div('kplatz');const zurueck=document.createElement('button');zurueck.type='button';
   label(zurueck,'restore','zurückholen');zurueck.onclick=schliessen;
   platz.append(label(document.createElement('span'),'detached','In eigenem Fenster'),' · ',zurueck);
   r.before(platz);rumpf.replaceChildren(r);if(zeile)rumpf.appendChild(zeile);
   st.offen=true;auf.hidden=true;f._schliessen=schliessen;f._anpassen=()=>{anwenden();mitte()};f.style.zIndex=++ebene;
   requestAnimationFrame(()=>{anwenden();mitte()})}
  function schliessen(){const f=FENSTER.get(key);st.offen=false;auf.hidden=false;
   if(platz&&platz.isConnected){const zeile=r.nextElementSibling===c._kartenwertZeile?c._kartenwertZeile:null;platz.replaceWith(r);if(zeile)r.after(zeile)}
   platz=null;r.appendChild(k);if(f){f.remove();FENSTER.delete(key)}anwenden();requestAnimationFrame(mitte)}
  auf.onclick=oeffnen;
  // gemeinsamer Zeiger: dieselbe Rasterstelle in allen anderen Karten mit gleichem Seitenverhältnis markieren
  const eintrag={c,box,marke:null};ALLE.add(eintrag);
  c.addEventListener('pointermove',ev=>zeigen(eintrag,ev));c.addEventListener('pointerleave',verbergen);
  if(st.offen)oeffnen();else if(st.z!==1){anwenden();requestAnimationFrame(mitte)}}
 function zeigen(von,ev){const a=von.c.getBoundingClientRect();if(!a.width)return;const fx=(ev.clientX-a.left)/a.width,fy=(ev.clientY-a.top)/a.height,
   seite=(von.c.height||1)/(von.c.width||1);
  ALLE.forEach(e=>{if(!e.c.isConnected){e.marke?.remove();ALLE.delete(e);return}
   if(e===von||Math.abs((e.c.height||1)/(e.c.width||1)-seite)>0.02*seite){if(e.marke)e.marke.hidden=true;return}
   if(!e.marke){e.marke=div('kzeiger');e.marke.setAttribute('aria-hidden','true');e.box.appendChild(e.marke)}
   e.marke.hidden=false;e.marke.style.left=(e.c.offsetLeft+fx*e.c.offsetWidth)+'px';e.marke.style.top=(e.c.offsetTop+fy*e.c.offsetHeight)+'px'})}
 function verbergen(){ALLE.forEach(e=>{if(e.marke)e.marke.hidden=true})}
 return {zoombar,titelVon};
})();
