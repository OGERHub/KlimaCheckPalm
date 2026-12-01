'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const script=fs.readFileSync(__dirname+'/../klimacheck_web/static/anmeldelink.js','utf8');
function pruefen(href,persoenlich=false){let submits=0,bereinigt=null;const feld={value:''},form={requestSubmit:()=>{submits++;assert(!bereinigt.includes('token='),'URL vor der Anmeldung bereinigen')}},m={textContent:''},h={checked:false,focus:()=>{}};
 const c={URL,URLSearchParams,location:{href},history:{replaceState:(s,t,url)=>{bereinigt=url}},document:{getElementById:id=>({s:feld,f:form,m,hinweise:persoenlich?h:null}[id])}};
 vm.createContext(c);vm.runInContext(script,c);return {submits,bereinigt,feld,h,m};}
for(const url of ['https://example.test/anmelden#token=testzugang','https://example.test/anmelden?token=testzugang']){const d=pruefen(url);assert.equal(d.feld.value,'testzugang');assert.equal(d.submits,1);assert.equal(d.bereinigt,'/anmelden')}
const p=pruefen('https://example.test/anmelden#token=persoenlich',true);assert.equal(p.submits,1,'Server fragt die Hinweise nach der Tokenprüfung ab');assert.equal(p.h.checked,false,'Kästchen nie vorbelegen');
const fremd=pruefen('https://example.test/anmelden?ansicht=hof#token=a%2Bb%26c&bereich=modell');assert.equal(fremd.feld.value,'a+b&c');assert.equal(fremd.bereinigt,'/anmelden?ansicht=hof#bereich=modell');
assert.equal(pruefen('https://example.test/anmelden').submits,0);
console.log('Anmeldelink: Fragment/Query, URL-Bereinigung, Zeichencodierung und unvorbelegte Bestätigung geprüft.');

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
