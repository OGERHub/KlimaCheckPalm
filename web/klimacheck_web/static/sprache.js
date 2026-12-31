/* Oberflächensprache (Schicht 1): Auswahl, Katalog vom Server, Texte mit {platzhalter}.
   Rückfall Deutsch liefert der Server (/api/sprache/<code>). Ohne aktive Wahl gilt die Browsersprache; gespeichert
   (Cookie kc_sprache2 und lokale Ablage) wird nur eine aktive Umstellung. Die alte lokale Ablage kc_sprache entstand
   früher auch ohne Umstellen; sie hat keine Wirkung mehr und wird entfernt (das alte Cookie löscht der Server). */
'use strict';
globalThis.KCSprache=(()=>{
 const SCHLUESSEL='kc_sprache2',ALT='kc_sprache',RUECKFALL='de';let texte={},quelle={},sprachen={},aktiv=RUECKFALL,bereit=null;
 function gespeichert(){
  try{if(localStorage.getItem(ALT)!==null)localStorage.removeItem(ALT)}catch(e){}
  try{return localStorage.getItem(SCHLUESSEL)}catch(e){return null}
 }
 function browsersprache(verfuegbar){
  const navigator=globalThis.navigator,bevorzugt=navigator?.languages?.length?navigator.languages:[navigator?.language];
  const codes=new Map(Object.keys(verfuegbar).map(code=>[code.toLowerCase(),code]));
  for(const tag of bevorzugt){
   if(!tag)continue;
   const code=tag.toLowerCase(),passend=codes.get(code)??codes.get(code.split('-')[0]);
   if(passend)return passend;
  }
  return RUECKFALL;
 }
 async function laden(code=gespeichert()){
  const optionen={credentials:'same-origin',cache:'no-store'};
  const abruf=sprache=>fetch('/api/sprache/'+encodeURIComponent(sprache),optionen);
  let r=await abruf(code||RUECKFALL);
  if(r.status===404&&code&&code!==RUECKFALL)r=await abruf(RUECKFALL);
  if(!r.ok)throw Error('Sprachkatalog '+(code||RUECKFALL)+' nicht ladbar');
  let daten=await r.json();
  if(!code){   // ohne aktive Wahl gilt die Browsersprache, auf jeder Seite
   const wahl=browsersprache(daten.sprachen);
   if(wahl!==daten.sprache){
    const lokal=await abruf(wahl);
    if(lokal.ok)daten=await lokal.json();
   }
  }
  texte=daten.texte;sprachen=daten.sprachen;aktiv=daten.sprache;
  quelle=Object.fromEntries(Object.entries(daten.laufzeit||{}).map(([k,v])=>[v,k]));document.documentElement.lang=aktiv;
  return aktiv}
 // kc_sprache2 (Cookie, 1 Jahr, und lokale Ablage) nur, wenn jemand die Sprache aktiv umstellt (Datenschutzhinweise).
 function merken(){
  try{localStorage.setItem(SCHLUESSEL,aktiv)}catch(e){}
  document.cookie=SCHLUESSEL+'='+aktiv+';path=/;SameSite=Lax;max-age=31536000'}
 function bereitstellen(){return bereit||(bereit=laden().catch(e=>{bereit=null;throw e}))}
 async function setzen(code){bereit=laden(code).catch(e=>{bereit=null;throw e});await bereit;merken();
  document.dispatchEvent(new CustomEvent('kc-sprache',{detail:{sprache:aktiv}}))}
 const format=(wert,params={})=>wert.replace(/\{\{|\}\}|\{([a-z][a-z0-9_]*)\}/g,(m,n)=>m==='{{'?'{':m==='}}'?'}':String(params[n]??m));
 function t(key,params={}){return texte[key]===undefined?key:format(texte[key],params)}
 function meldung(antwort,key,deutsch){const m=antwort.message;
  if(m&&typeof m.text==='string')return m.text;
  if(m&&texte[m.code]!==undefined)return t(m.code,m.params);
  if(typeof antwort.detail==='string'&&antwort.detail)return antwort.detail;
  return texte[key]===undefined?deutsch:t(key)}
 // Laufzeittexte der Skripte: kcD('deutscher Text') -> Text der gewählten Sprache (Schlüssel ui.js.*), sonst unverändert
 function d(text){const k=quelle[text];return k&&texte[k]!==undefined?texte[k]:text}
 globalThis.kcD=d;
 if(document.head){const stil=document.createElement('style');stil.textContent=`
  select.kc-sprache{font:inherit;font-size:var(--kc-control-font,.86rem);font-weight:500;line-height:1.35;color:#20434e;background:var(--kc-control-background,#f1f6f6);
   min-height:var(--kc-control-height,34px);max-inline-size:12rem;border:1px solid var(--kc-control-border,#bdcfd1);border-radius:var(--kc-control-radius,6px);padding:5px 9px;cursor:pointer}
  select.kc-sprache:hover{background:#e0ebec}
  select.kc-sprache:focus-visible{outline:2px solid #2a6f80;outline-offset:2px}
 `;document.head.append(stil)}
 function auswahl(neuLaden=false){const s=document.createElement('select');s.className='kc-sprache';
  function aktualisieren(){s.value=aktiv;s.setAttribute('aria-label',texte['ui.common.language']||'Sprache / Language')}
  for(const [c,n] of Object.entries(sprachen))s.append(new Option(n,c));aktualisieren();
  s.onchange=async()=>{try{await setzen(s.value);if(neuLaden)location.reload()}catch(e){s.value=aktiv}};
  document.addEventListener('kc-sprache',aktualisieren);return s}
 // Die gleichen Attribute können auch beim Erzeugen von Knoten gesetzt werden.
 const parameter=new WeakMap();
 function uebersetzen(e,attr){
  const marke='data-i18n'+(attr?'-'+attr:''),rueckfall=marke+'-de';
  if(!e.hasAttribute(rueckfall))e.setAttribute(rueckfall,attr?e.getAttribute(attr)??'':e.textContent);
  const v=format(texte[e.getAttribute(marke)]??e.getAttribute(rueckfall),parameter.get(e)?.[marke]);
  if(attr)e.setAttribute(attr,v);else e.textContent=v;
 }
 function binden(e,key,deutsch,params={},attr=null){
  const marke='data-i18n'+(attr?'-'+attr:'');
  e.setAttribute(marke,key);e.setAttribute(marke+'-de',deutsch);
  const werte=parameter.get(e)??{};werte[marke]=params;parameter.set(e,werte);
  uebersetzen(e,attr);
  return e;
 }
 function anwenden(wurzel=document){
  for(const e of wurzel.querySelectorAll('[data-i18n]'))uebersetzen(e,null);
  for(const attribut of ['title','placeholder','aria-label','alt','label']){
   for(const e of wurzel.querySelectorAll('[data-i18n-'+attribut+']'))uebersetzen(e,attribut);
  }}
 document.addEventListener('kc-sprache',()=>anwenden());
 // Zentrale Sprachwahl im Seitenkopf: <span id="sprachwahl"></span>
 function kopf(){const ort=document.getElementById('sprachwahl');bereitstellen().catch(()=>null).then(()=>{anwenden();
  if(ort&&!ort.firstChild)ort.append(auswahl(!ort.hasAttribute('data-sprachwahl-ohne-neuladen')))})}
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',kopf);else kopf();
 return {laden,bereitstellen,setzen,t,d,meldung,auswahl,anwenden,binden,sprache:()=>aktiv,get sprachen(){return sprachen}};
})();
