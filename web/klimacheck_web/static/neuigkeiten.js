/* Veröffentlichte Hinweise: reine Textdarstellung, keine Lesestatistik am Server. */
'use strict';
globalThis.KCNeuigkeiten=(()=>{
 const $=id=>document.getElementById(id);let aktuell=null,dialog=null,revision=null,veroeffentlicht=null,gelesen=false,entwurfGespeichert=false;
 function text(key,deutsch,params){const k='ui.news.'+key,t=globalThis.KCSprache?.t(k,params);return t===undefined||t===k?deutsch:t}
 async function api(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();if(!r.ok)throw Error(d.message?.text||d.detail||text('unavailable','Neuigkeiten nicht erreichbar'));return d}
 function fenster(d,schliessen){
  const f=document.createElement('dialog');f.style.cssText='max-width:620px;width:calc(100% - 48px);border:1px solid #adc5c8;border-radius:10px;padding:24px;color:#20343b';
  f.setAttribute('aria-labelledby','neuigkeit-titel');
  const h=document.createElement('h2');h.id='neuigkeit-titel';h.textContent=d.titel;
  const p=document.createElement('p');p.style.whiteSpace='pre-wrap';p.textContent=d.text;f.append(h,p);
  if(d.link&&/^\/hilfe(?:#[a-z0-9_-]+)?$/.test(d.link)){const a=document.createElement('a');a.href=d.link;a.target='_blank';a.rel='noopener';a.textContent=(globalThis.kcD??String)('Zur Anleitung');f.append(a)}
  const b=document.createElement('button');b.type='button';b.textContent=schliessen?text('read_close','Gelesen · schließen'):text('close_preview','Vorschau schließen');b.style.marginLeft='12px';b.onclick=()=>f.close();f.append(b);
  f.addEventListener('close',()=>{schliessen?.();f.remove();if(dialog===f)dialog=null},{once:true});document.body.append(f);f.showModal();return f;
 }
 function oeffnen(){if(!aktuell||dialog?.open)return;dialog=fenster(aktuell,()=>{try{localStorage.setItem('kc_neuigkeit_gelesen',aktuell.id)}catch(e){}gelesen=true;hauptknopf()})}
 function hauptknopf(){const b=$('neuigkeiten_oeffnen');if(b&&aktuell)b.textContent=gelesen?text('news','Neuigkeiten'):text('unread','Neuigkeiten · neu')}
 async function starten(beschaeftigt=()=>false){
  try{aktuell=(await api('/api/neuigkeiten')).neuigkeit;if(!aktuell)return;const b=$('neuigkeiten_oeffnen');if(!b)return;b.hidden=false;b.onclick=oeffnen;
   try{gelesen=localStorage.getItem('kc_neuigkeit_gelesen')===aktuell.id}catch(e){}
   hauptknopf();if(!gelesen&&!document.querySelector('dialog[open]')&&!beschaeftigt())oeffnen();
  }catch(e){/* Ein Hinweisfehler blockiert weder Karte noch Simulation. */}
 }
 const felder=()=>({titel:$('news_titel').value,text:$('news_text').value,link:$('news_link').value});
 function statusZeigen(){const v=veroeffentlicht,zeit=v?new Date(v.zeit).toLocaleString(globalThis.KCSprache?.sprache?.()||'de-DE'):'';
  $('news_status').textContent=(v?text('published',`Veröffentlicht: ${v.titel} · ${zeit}`,{title:v.titel,time:zeit})
   :text('unpublished','Noch keine Nachricht veröffentlicht. Der Entwurf ist für Nutzende unsichtbar.'))
   +(entwurfGespeichert?' '+text('draft_saved','Entwurf gespeichert.'):'');
 }
 function zeigen(d,aktion){revision=d.revision;veroeffentlicht=d.konfiguration.veroeffentlicht;entwurfGespeichert=aktion==='entwurf';
  for(const [k,v]of Object.entries(d.konfiguration.entwurf))$('news_'+k).value=v;statusZeigen()}
 async function laden(){try{zeigen(await api('/api/admin/neuigkeiten'))}catch(e){$('news_status').textContent=e.message}}
 async function speichern(aktion){for(const e of document.querySelectorAll('[data-news-aktion]'))e.disabled=true;try{zeigen(await api('/api/admin/neuigkeiten',{entwurf:felder(),revision,aktion}),aktion)}catch(e){$('news_status').textContent=e.message}finally{for(const e of document.querySelectorAll('[data-news-aktion]'))e.disabled=false}}
 if($('news_titel')){
  $('news_laden').onclick=laden;$('news_vorschau').onclick=()=>{if(!document.querySelector('dialog[open]'))fenster(felder())};
  for(const b of document.querySelectorAll('[data-news-aktion]'))b.onclick=()=>speichern(b.dataset.newsAktion);
  api('/api/admin/session').then(s=>{if(s.admin)return laden()}).catch(()=>{});
 }
 document.addEventListener?.('kc-sprache',()=>{hauptknopf();if(revision!==null)statusZeigen()});
 return {starten,oeffnen,laden};
})();
