/* i-Knöpfe aus parameter.json für alle Seiten (Phase A, creu 29.12.2026): eine Quelle (parameter.json, Texte über
   text_key in de und en, Feld „seite“), ein Mechanismus. Ein Element bekommt seinen Knopf über seine id oder, wenn es
   aus einer Vorlage entsteht, über data-hilfe="<schlüssel>" (data-param ist in der Verwaltung schon belegt). Später entstehende Elemente (Dialoge, Tabellen) erfasst
   ein MutationObserver. Der Knopf öffnet die Erklärung als Feld direkt unter sich, sichtbar auch in modalen Dialogen,
   mit „Mehr in der Hilfe“ (/hilfe bzw. /hilfe/admin, Abschnitt par_<schlüssel>, gebaut von web/hilfe_bauen.py).
   Eine Seite kann ein eigenes Erklärfenster übergeben (Hauptseite: Bilder zu Feldern); in Dialogen gilt immer das Feld. */
'use strict';
globalThis.KCHilfeknopf=(()=>{
 let katalog={},seite='hauptseite',oeffnen=null,beobachter=null;
 const T=(k,d,p)=>{const v=globalThis.KCSprache?.t?.(k,p);return v&&v!==k?v:String(d).replace(/\{([a-z_]+)\}/g,(m,n)=>p?.[n]??m)};
 const sprache=()=>globalThis.KCSprache?.sprache?.()||'de';
 function stil(){if(document.getElementById('kc-hilfeknopf-stil'))return;const s=document.createElement('style');s.id='kc-hilfeknopf-stil';
  s.textContent='.kc-ibtn{border-radius:50%;width:22px;height:22px;min-height:22px;padding:0;font:italic 700 13px Georgia,serif;color:#173b46;background:#e7f0f1;border:1px solid #9fb3b6;margin-left:3px;vertical-align:middle;cursor:pointer}'
   +'.kc-hilfefeld{display:block;max-width:34rem;margin:.3rem 0;padding:.45rem .6rem;border:1px solid #c9d7d9;border-radius:.4rem;background:#f6fafa;font-size:.85rem;font-weight:400;line-height:1.4;white-space:normal}'
   +'.kc-hilfefeld b{display:block}.kc-hilfefeld p{margin:.2rem 0}';
  (document.head||document.documentElement).append(s)}
 function hilfeLink(id,p){return (p.seite==='verwaltung'?'/hilfe/admin':'/hilfe')+'?sprache='+encodeURIComponent(sprache())+'#par_'+encodeURIComponent(id)}
 function feld(b,id,p){
  const alt=b.nextElementSibling;if(alt&&alt.classList.contains('kc-hilfefeld')){alt.remove();b.setAttribute('aria-expanded','false');return}
  const box=document.createElement('span');box.className='kc-hilfefeld';box.setAttribute('role','note');
  const h=document.createElement('b'),t=document.createElement('span'),a=document.createElement('a');h.textContent=p.titel;t.textContent=' '+(p.text||p.kurz||'');
  a.href=hilfeLink(id,p);a.target='_blank';a.rel='noopener';a.textContent=T('ui.field_help.more','Mehr in der Hilfe');
  box.append(h,t,document.createElement('br'),a);b.insertAdjacentElement('afterend',box);b.setAttribute('aria-expanded','true')}
 function knopf(el,id,p){
  if(el.dataset.ihilfe)return;el.dataset.ihilfe='1';if(!el.title&&p.kurz)el.title=p.kurz;
  const b=document.createElement('button');b.type='button';b.className='ibtn ip kc-ibtn';b.textContent='i';b.dataset.hilfeknopf=id;
  b.title=T('ui.field_help.open','{field}: Erklärung',{field:p.titel});b.setAttribute('aria-label',b.title);b.setAttribute('aria-expanded','false');
  b.onclick=e=>{e.preventDefault();e.stopPropagation();if(oeffnen&&!b.closest('dialog'))oeffnen(id,p);else feld(b,id,p)};
  el.insertAdjacentElement('afterend',b)}
 function anbringen(wurzel=document){
  for(const [id,p] of Object.entries(katalog)){
   if((p.seite||'hauptseite')!==seite)continue;
   const wahl=`#${CSS.escape(id)},[data-hilfe="${CSS.escape(id)}"]`;
   if(wurzel.matches?.(wahl))knopf(wurzel,id,p);
   wurzel.querySelectorAll?.(wahl).forEach(el=>knopf(el,id,p));
  }}
 function setzen(felder,optionen={}){
  katalog=felder||{};seite=optionen.seite||seite;oeffnen=optionen.oeffnen||null;stil();anbringen(document);
  if(!beobachter&&typeof MutationObserver==='function'&&document.body){
   beobachter=new MutationObserver(liste=>{for(const m of liste)for(const n of m.addedNodes)if(n.nodeType===1&&!n.classList?.contains('kc-hilfefeld'))anbringen(n)});
   beobachter.observe(document.body,{childList:true,subtree:true})}}
 async function laden(optionen={}){
  const r=await fetch('/api/parameter?sprache='+encodeURIComponent(sprache()),{cache:'no-store'});
  if(!r.ok)return;const d=await r.json();setzen(d.felder,optionen)}
 return {setzen,laden,anbringen,feld,hilfeLink};
})();
