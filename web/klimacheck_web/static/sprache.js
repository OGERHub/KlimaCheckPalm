/* Oberflächensprache (Schicht 1): Auswahl, Katalog vom Server, Texte mit {platzhalter}.
   Rückfall Deutsch liefert der Server (/api/sprache/<code>). Gespeichert wird nur die Wahl im Browser. */
'use strict';
globalThis.KCSprache=(()=>{
 const SPRACHEN={de:'Deutsch',en:'English'},SCHLUESSEL='kc_sprache';let texte={},quelle={},aktiv='de',bereit=null;
 function gewaehlt(){try{const s=localStorage.getItem(SCHLUESSEL);if(s in SPRACHEN)return s}catch(e){}return 'de'}
 async function laden(code=gewaehlt()){
  if(!(code in SPRACHEN))code='de';
  const r=await fetch('/api/sprache/'+code,{credentials:'same-origin'});if(!r.ok)throw Error('Sprachkatalog '+code+' nicht ladbar');
  const daten=await r.json();texte=daten.texte;quelle=Object.fromEntries(Object.entries(daten.laufzeit||{}).map(([k,v])=>[v,k]));aktiv=code;document.documentElement.lang=code;
  document.cookie='kc_sprache='+code+';path=/;SameSite=Lax;max-age=31536000';return code}   // für /hilfe
 function bereitstellen(){return bereit||(bereit=laden().catch(e=>{bereit=null;throw e}))}
 async function setzen(code){try{localStorage.setItem(SCHLUESSEL,code)}catch(e){}bereit=laden(code);await bereit;
  document.dispatchEvent(new CustomEvent('kc-sprache',{detail:{sprache:code}}))}
 function t(key,params={}){const v=texte[key];if(v===undefined)return key;
  return v.replace(/\{\{|\}\}|\{([a-z][a-z0-9_]*)\}/g,(m,n)=>m==='{{'?'{':m==='}}'?'}':String(params[n]??m))}
 function meldung(antwort,key,deutsch){const m=antwort.message;
  if(m&&typeof m.text==='string')return m.text;
  if(m&&texte[m.code]!==undefined)return t(m.code,m.params);
  if(typeof antwort.detail==='string'&&antwort.detail)return antwort.detail;
  return texte[key]===undefined?deutsch:t(key)}
 // Laufzeittexte der Skripte: kcD('deutscher Text') -> Text der gewählten Sprache (Schlüssel ui.js.*), sonst unverändert
 function d(text){const k=quelle[text];return k&&texte[k]!==undefined?texte[k]:text}
 globalThis.kcD=d;
 function auswahl(neuLaden=false){const s=document.createElement('select');s.className='kc-sprache';s.setAttribute('aria-label','Sprache / Language');
  for(const [c,n] of Object.entries(SPRACHEN))s.append(new Option(n,c));s.value=aktiv;
  s.onchange=()=>neuLaden?setzen(s.value).then(()=>location.reload()):setzen(s.value);document.addEventListener('kc-sprache',e=>{s.value=e.detail.sprache});return s}
 // Feste Seitentexte: data-i18n (Text) und data-i18n-title (Tooltip); der deutsche Text im HTML gilt ohne Katalog.
 function anwenden(wurzel=document){
  for(const e of wurzel.querySelectorAll('[data-i18n]')){if(!e.dataset.i18nDe)e.dataset.i18nDe=e.textContent;const v=texte[e.dataset.i18n];e.textContent=v??e.dataset.i18nDe}
  for(const e of wurzel.querySelectorAll('[data-i18n-title]')){if(!e.dataset.i18nTitleDe)e.dataset.i18nTitleDe=e.title;const v=texte[e.dataset.i18nTitle];e.title=v??e.dataset.i18nTitleDe}
  for(const e of wurzel.querySelectorAll('[data-i18n-placeholder]')){if(!e.dataset.i18nPlaceholderDe)e.dataset.i18nPlaceholderDe=e.placeholder;
   e.placeholder=texte[e.dataset.i18nPlaceholder]??e.dataset.i18nPlaceholderDe}}
 document.addEventListener('kc-sprache',()=>anwenden());
 // Zentrale Sprachwahl im Seitenkopf: <span id="sprachwahl"></span>
 function kopf(){const ort=document.getElementById('sprachwahl');bereitstellen().catch(()=>null).then(()=>{anwenden();
  if(ort&&!ort.firstChild)ort.append(auswahl(!ort.hasAttribute('data-sprachwahl-ohne-neuladen')))})}
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',kopf);else kopf();
 return {laden,bereitstellen,setzen,t,d,meldung,auswahl,anwenden,sprache:()=>aktiv,sprachen:SPRACHEN};
})();
