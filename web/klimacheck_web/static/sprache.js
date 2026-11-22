/* Oberflächensprache (Schicht 1): Auswahl, Katalog vom Server, Texte mit {platzhalter}.
   Rückfall Deutsch liefert der Server (/api/sprache/<code>). Gespeichert wird nur die Wahl im Browser. */
'use strict';
globalThis.KCSprache=(()=>{
 const SPRACHEN={de:'Deutsch',en:'English'},SCHLUESSEL='kc_sprache';let texte={},aktiv='de',bereit=null;
 function gewaehlt(){try{const s=localStorage.getItem(SCHLUESSEL);if(s in SPRACHEN)return s}catch(e){}return 'de'}
 async function laden(code=gewaehlt()){
  if(!(code in SPRACHEN))code='de';
  const r=await fetch('/api/sprache/'+code,{credentials:'same-origin'});if(!r.ok)throw Error('Sprachkatalog '+code+' nicht ladbar');
  texte=(await r.json()).texte;aktiv=code;document.documentElement.lang=code;return code}
 function bereitstellen(){return bereit||(bereit=laden().catch(e=>{bereit=null;throw e}))}
 async function setzen(code){try{localStorage.setItem(SCHLUESSEL,code)}catch(e){}bereit=laden(code);await bereit;
  document.dispatchEvent(new CustomEvent('kc-sprache',{detail:{sprache:code}}))}
 function t(key,params={}){const v=texte[key];if(v===undefined)return key;
  return v.replace(/\{\{|\}\}|\{([a-z][a-z0-9_]*)\}/g,(m,n)=>m==='{{'?'{':m==='}}'?'}':String(params[n]??m))}
 function auswahl(){const s=document.createElement('select');s.className='kc-sprache';s.setAttribute('aria-label','Sprache / Language');
  for(const [c,n] of Object.entries(SPRACHEN))s.append(new Option(n,c));s.value=aktiv;
  s.onchange=()=>setzen(s.value);document.addEventListener('kc-sprache',e=>{s.value=e.detail.sprache});return s}
 return {laden,bereitstellen,setzen,t,auswahl,sprache:()=>aktiv,sprachen:SPRACHEN};
})();
