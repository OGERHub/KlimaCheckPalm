/* Ergebniskarten: Zoom, schwebende Fenster und gemeinsamer Zeiger. Nur Darstellung, keine Datenabfragen.
   Zustand (Zoom, Ausschnitt, offenes Fenster) hängt an Canvas-Id + Titel und übersteht das Neuzeichnen,
   z. B. nach einem Messpunkt oder einem Zeitwechsel. */
'use strict';
globalThis.KCKartenfenster=(()=>{
 const ZUSTAND=new Map(),FENSTER=new Map(),ALLE=new Set();
 let ebene=1000,versatz=0;
 const div=k=>{const e=document.createElement('div');if(k)e.className=k;return e};
 function titelVon(c){let h=null,e=c.parentElement;for(let n=0;e&&n<5&&!h;n++,e=e.parentElement)h=e.querySelector(':scope > h3');
  const kopf=h?(h.childNodes[0]?.textContent||h.textContent).trim():'',v=c.previousElementSibling,
   teil=v&&v.classList.contains('hint')?v.textContent.trim():'';
  return [kopf,teil].filter(Boolean).join(' · ')||c.getAttribute('aria-label')||c.id||'Karte'}
 function oben(){let f=null;FENSTER.forEach(x=>{if(x.isConnected&&(!f||+x.style.zIndex>+f.style.zIndex))f=x});return f}
 document.addEventListener('keydown',ev=>{if(ev.key!=='Escape')return;const f=oben();if(f){ev.preventDefault();f._schliessen?.()}});
 function fensterBauen(st,titel){const f=div('kfenster');f.setAttribute('role','dialog');f.setAttribute('aria-label',titel);
  f.innerHTML='<div class="kfkopf"><span></span><button type="button" title="Zurück in die Seite (Esc)">✕</button></div><div class="kfrumpf"></div>';
  f.querySelector('.kfkopf span').textContent=titel;
  if(!st.fenster){versatz=(versatz+28)%168;st.fenster={x:Math.max(8,innerWidth-Math.min(760,innerWidth-24)-24-versatz),y:70+versatz,
   w:Math.min(760,innerWidth-24),h:Math.min(680,innerHeight-90)}}
  const g=st.fenster,lage=()=>{g.x=Math.max(0,Math.min(g.x,innerWidth-80));g.y=Math.max(0,Math.min(g.y,innerHeight-40));
   Object.assign(f.style,{left:g.x+'px',top:g.y+'px',width:g.w+'px',height:g.h+'px'})};
  lage();f.style.zIndex=++ebene;document.body.appendChild(f);
  f.addEventListener('pointerdown',()=>{f.style.zIndex=++ebene},true);
  const kopf=f.querySelector('.kfkopf');let start=null;
  kopf.addEventListener('pointerdown',ev=>{if(ev.target.closest('button'))return;start={x:ev.clientX-g.x,y:ev.clientY-g.y};kopf.setPointerCapture(ev.pointerId)});
  kopf.addEventListener('pointermove',ev=>{if(!start)return;g.x=ev.clientX-start.x;g.y=ev.clientY-start.y;lage()});
  kopf.addEventListener('pointerup',()=>{start=null});
  kopf.querySelector('button').onclick=()=>f._schliessen?.();
  if(globalThis.ResizeObserver)new ResizeObserver(()=>{if(!f.isConnected)return;g.w=f.offsetWidth;g.h=f.offsetHeight;f._anpassen?.()}).observe(f);
  return f}
 function zoombar(c){if(c.dataset.zoom)return;c.dataset.zoom='1';
  const titel=titelVon(c),key=(c.id||'karte')+'|'+titel,st=ZUSTAND.get(key)||{z:1,fx:.5,fy:.5,fenster:null,offen:false};ZUSTAND.set(key,st);
  const r=div('zoomrahmen'),box=div('zoombox'),k=div('zoomknoepfe');c.parentNode.insertBefore(r,c);box.appendChild(c);r.append(box,k);
  k.innerHTML='<button type="button" title="Verkleinern (Strg + Mausrad)">−</button><button type="button" title="Vergrößern (Strg + Mausrad)">+</button><button type="button" title="Ganze Karte">⟲</button><button type="button" class="kfauf" title="In eigenem Fenster: verschieben am Kopf, Größe an der Ecke ziehen; Esc schließt">⤢</button>';
  const l=document.createElement('label'),w=document.createElement('input');w.type='checkbox';w.setAttribute('data-kartenwerte','');
  l.title='Werte am Zeiger in allen Karten ein-/ausschalten; Rechtsklick kopiert weiterhin';l.append(w,document.createTextNode('Werte'));k.appendChild(l);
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
  const [aus,ein,ganz,auf]=k.querySelectorAll('button');aus.onclick=()=>setz(st.z/1.5);ein.onclick=()=>setz(st.z*1.5);ganz.onclick=()=>setz(1);
  box.addEventListener('wheel',ev=>{if(!ev.ctrlKey)return;ev.preventDefault();setz(st.z*(ev.deltaY<0?1.5:1/1.5),[ev.clientX,ev.clientY])},{passive:false});
  box.addEventListener('scroll',merken,{passive:true});
  let platz=null;
  function oeffnen(){if(imFenster())return;let f=FENSTER.get(key);if(!f||!f.isConnected){f=fensterBauen(st,titel);FENSTER.set(key,f)}
   const rumpf=f.querySelector('.kfrumpf'),zeile=c._kartenwertZeile&&r.nextElementSibling===c._kartenwertZeile?c._kartenwertZeile:null;
   platz=div('kplatz');platz.innerHTML='In eigenem Fenster · <button type="button">zurückholen</button>';platz.querySelector('button').onclick=schliessen;
   r.before(platz);rumpf.replaceChildren(r);if(zeile)rumpf.appendChild(zeile);
   st.offen=true;auf.hidden=true;f._schliessen=schliessen;f._anpassen=()=>{anwenden();mitte()};f.style.zIndex=++ebene;
   requestAnimationFrame(()=>{anwenden();mitte()})}
  function schliessen(){const f=FENSTER.get(key);st.offen=false;auf.hidden=false;
   if(platz&&platz.isConnected){const zeile=r.nextElementSibling===c._kartenwertZeile?c._kartenwertZeile:null;platz.replaceWith(r);if(zeile)r.after(zeile)}
   platz=null;if(f){f.remove();FENSTER.delete(key)}anwenden();requestAnimationFrame(mitte)}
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
