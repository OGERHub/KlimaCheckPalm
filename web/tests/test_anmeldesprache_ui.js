'use strict';
// Anmeldesprache (sprache.js). Der Direktlink #token= (anmeldelink.js) entfiel mit Schritt C (13.12.2026).
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
async function sprachwahl(browsersprachen, gespeichert, aufAnmeldeseite=true){
 const datei=__dirname+'/../klimacheck_web/static/sprache.js';
 const sprachen={de:'Deutsch',en:'English',fr:'Français','pt-BR':'Português (Brasil)'};
 const texte={de:'Anmelden',en:'Sign in',fr:'Se connecter','pt-BR':'Entrar'};
 const abrufe=[];
 const c={
  navigator:{languages:browsersprachen},localStorage:{getItem:()=>gespeichert,setItem:()=>{}},
  document:{readyState:'loading',getElementById:()=>({hasAttribute:()=>aufAnmeldeseite}),
   documentElement:{lang:''},addEventListener:()=>{}},
  fetch:async url=>{
   const code=url.split('/').pop();abrufe.push(code);
   if(!(code in sprachen))return {ok:false,status:404};
   return {ok:true,json:async()=>({sprache:code,sprachen,texte:{'ui.login.submit':texte[code]}})};
  }
 };
 vm.createContext(c);vm.runInContext(fs.readFileSync(datei,'utf8'),c);
 await c.KCSprache.bereitstellen();
 return {lang:c.document.documentElement.lang,text:c.KCSprache.t('ui.login.submit'),abrufe};
}
(async()=>{
 assert.deepEqual(await sprachwahl(['pt-br','en-US'],null),{lang:'pt-BR',text:'Entrar',abrufe:['de','pt-BR']});
 assert.deepEqual(await sprachwahl(['it-IT','fr-CA','en-US'],null),{lang:'fr',text:'Se connecter',abrufe:['de','fr']});
 assert.deepEqual(await sprachwahl(['pt-br'],'en'),{lang:'en',text:'Sign in',abrufe:['en']});
 assert.deepEqual(await sprachwahl(['fr'],null,false),{lang:'de',text:'Anmelden',abrufe:['de']});
 assert.deepEqual(await sprachwahl(['it-IT'],null),{lang:'de',text:'Anmelden',abrufe:['de']});
 console.log('Anmeldesprache: zusätzliche Kataloge, Sprachvariante, Rückfall und gespeicherte Wahl geprüft.');
})().catch(e=>{console.error(e);process.exitCode=1});
