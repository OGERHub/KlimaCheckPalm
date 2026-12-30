'use strict';
// Anmeldesprache (sprache.js). Der Direktlink #token= (anmeldelink.js) entfiel mit Schritt C (13.12.2026).
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
// kc_sprache2 (13.12.2026): Cookie und lokale Ablage nur, wenn jemand die Sprache aktiv umstellt; sonst gilt die
// Browsersprache auf jeder Seite. Die alte lokale Ablage kc_sprache (früher auch ohne Umstellen gesetzt) hat keine
// Wirkung mehr und wird beim Laden entfernt; das alte Cookie löscht der Server.
async function sprachwahl(browsersprachen, gespeichert, aufAnmeldeseite=true, umstellen=null, alt=null){
 const datei=__dirname+'/../klimacheck_web/static/sprache.js';
 const sprachen={de:'Deutsch',en:'English',fr:'Français','pt-BR':'Português (Brasil)'};
 const texte={de:'Anmelden',en:'Sign in',fr:'Se connecter','pt-BR':'Entrar'};
 const abrufe=[],cookies=[],abgelegt=[],entfernt=[];
 const ablage=new Map([...(gespeichert?[['kc_sprache2',gespeichert]]:[]),...(alt?[['kc_sprache',alt]]:[])]);
 const c={
  navigator:{languages:browsersprachen},localStorage:{getItem:k=>ablage.get(k)??null,setItem:(k,v)=>{abgelegt.push([k,v]);ablage.set(k,v)},
   removeItem:k=>{entfernt.push(k);ablage.delete(k)}},
  CustomEvent:class{constructor(n,o){this.type=n;this.detail=o?.detail}},
  document:{readyState:'loading',getElementById:()=>({hasAttribute:()=>aufAnmeldeseite}),
   documentElement:{lang:''},addEventListener:()=>{},dispatchEvent:()=>{},
   set cookie(v){cookies.push(v)},get cookie(){return ''}},
  fetch:async url=>{
   const code=url.split('/').pop();abrufe.push(code);
   if(!(code in sprachen))return {ok:false,status:404};
   return {ok:true,json:async()=>({sprache:code,sprachen,texte:{'ui.login.submit':texte[code]}})};
  }
 };
 vm.createContext(c);vm.runInContext(fs.readFileSync(datei,'utf8'),c);
 await c.KCSprache.bereitstellen();
 const geladen={cookies:cookies.length,abgelegt:abgelegt.length};
 if(umstellen)await c.KCSprache.setzen(umstellen);
 const ergebnis={lang:c.document.documentElement.lang,text:c.KCSprache.t('ui.login.submit'),abrufe};
 if(alt)return {...ergebnis,entfernt,ablage:[...ablage]};
 if(umstellen)return {...ergebnis,geladen,cookies,abgelegt};
 assert.deepEqual(geladen,{cookies:0,abgelegt:0},'ohne Umstellen weder Cookie noch lokale Ablage');
 return ergebnis;
}
(async()=>{
 assert.deepEqual(await sprachwahl(['pt-br','en-US'],null),{lang:'pt-BR',text:'Entrar',abrufe:['de','pt-BR']});
 assert.deepEqual(await sprachwahl(['it-IT','fr-CA','en-US'],null),{lang:'fr',text:'Se connecter',abrufe:['de','fr']});
 assert.deepEqual(await sprachwahl(['pt-br'],'en'),{lang:'en',text:'Sign in',abrufe:['en']});
 // Browsersprache gilt jetzt auf jeder Seite, nicht nur auf der Anmeldeseite
 assert.deepEqual(await sprachwahl(['fr'],null,false),{lang:'fr',text:'Se connecter',abrufe:['de','fr']});
 // Aktives Umstellen setzt Cookie (1 Jahr) und lokale Ablage, vorher nichts
 const um=await sprachwahl(['de-DE'],null,false,'en');
 assert.equal(um.lang,'en');assert.deepEqual(um.geladen,{cookies:0,abgelegt:0});
 assert.deepEqual(um.cookies,['kc_sprache2=en;path=/;SameSite=Lax;max-age=31536000']);
 assert.deepEqual(um.abgelegt,[['kc_sprache2','en']]);
 // Alte lokale Ablage kc_sprache: ohne Wirkung (Browsersprache gilt) und beim Laden entfernt
 const alt=await sprachwahl(['fr'],null,false,null,'en');
 assert.equal(alt.lang,'fr');assert.deepEqual(alt.entfernt,['kc_sprache']);assert.deepEqual(alt.ablage,[]);
 assert.deepEqual(await sprachwahl(['it-IT'],null),{lang:'de',text:'Anmelden',abrufe:['de']});
 console.log('Anmeldesprache: zusätzliche Kataloge, Sprachvariante, Rückfall und gespeicherte Wahl geprüft.');
})().catch(e=>{console.error(e);process.exitCode=1});

// Die echte Anmeldeseite gibt das Mailziel erst nach einer ausdrücklichen Aktion frei.
{
 const seite=fs.readFileSync(__dirname+'/../klimacheck_web/benutzer.py','utf8');
 const adresse=['info','spatialmodeling.org'].join('@');
 assert(!seite.includes(adresse),'Empfänger nicht im Klartext im HTML-Quelltext');
 assert(!/<a[^>]+href=["']mailto:/i.test(seite),'kein fertiger Mail-Link für einfache Crawler');
 assert(/<button type="button" id="zuganganfragen" data-i18n="ui.login.request_access"/.test(seite));
 const skript=seite.match(/<script src="\/sprache\.js"><\/script><script>([\s\S]*?)<\/script>/)[1];
 const elemente=new Map(),location={href:'/anmelden'};
 const c={location,document:{getElementById:id=>{
  if(!elemente.has(id))elemente.set(id,{});
  return elemente.get(id);
 }}};
 vm.createContext(c);vm.runInContext(skript,c);
 assert.equal(location.href,'/anmelden','ohne Klick kein Öffnen des Mailprogramms');
 elemente.get('zuganganfragen').onclick();
 const ziel=new URL(location.href);
 assert.equal(ziel.protocol,'mailto:');
 assert.equal(ziel.pathname,adresse);
 assert.equal(ziel.searchParams.get('subject'),'klimacheck account anfrage');
 for(const sprache of ['de','en']){
  const texte=JSON.parse(fs.readFileSync(__dirname+'/../klimacheck_web/i18n/'+sprache+'.json','utf8'));
  assert(texte['ui.login.no_access']&&texte['ui.login.request_access']);
 }
 console.log('Zugangsanfrage: Empfänger erst beim Klick, richtiger Betreff und Texte in Deutsch und Englisch.');
}
