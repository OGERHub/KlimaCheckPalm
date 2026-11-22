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
