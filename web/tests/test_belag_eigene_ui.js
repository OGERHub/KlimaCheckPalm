/* Eigene Materialien im Werkzeug Maßnahmen → Belag: Auswahlliste und Übergabe, ohne DOM-Paket, künstliche Daten. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');

const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
const teil=(von,bis)=>{const a=html.indexOf(von),b=html.indexOf(bis,a);assert(a>=0&&b>a,von);return html.slice(a,b)};
const kataloge=Object.fromEntries(['de','en'].map(code=>[code,
 JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n',code+'.json'),'utf8'))]));

function element(){
 return {dataset:{},children:[],value:'',selectedIndex:-1,hidden:false,textContent:'',
  replaceChildren(...k){this.children=k},append(...k){this.children.push(...k)}};
}

function umgebung(){
 const felder=new Map(),abrufe=[],posts=[],antworten=[];
 const k={sprache:'de'};
 const kontext=vm.createContext({
  $:id=>{if(!felder.has(id))felder.set(id,element());return felder.get(id)},
  document:{createElement:()=>element()},
  Option:function(text,value){this.text=text;this.value=value;this.dataset={}},
  belagSprache:(key,deutsch)=>kataloge[k.sprache]['ui.material.'+key]??deutsch,
  KCMaterialeditor:{befundText:b=>'Befund '+b,vorbereiten:()=>({}),angewendet(){}},
  api:async url=>{abrufe.push(url);return antworten.shift()},
  post:async(url,q)=>{posts.push([url,q]);return kontext.Z},
  KCProfil:{anwenden(){},baum:m=>m},meldung(){},zeigen(){},bodenwerkzeugAktualisieren(){},
  quellmaske:null,werkzeug:'rechteck',URLSearchParams,
 });
 vm.runInContext('var K,Z;\n'+teil('function materialEintrag(','// ---------- Start ----------')+'\n'+
  teil('async function setze(','function baumMassnahme('),kontext);
 kontext.K={materialien:[{code:3,name:'rasen'},{code:13,name:'tartan'}]};
 kontext.Z={standort:'hof',szenario:'plan',szenario_bearbeitbar:true,paket_materialien:{}};
 return {kontext,felder,abrufe,posts,antworten,k};
}

(async()=>{
 const u=umgebung(),c=u.kontext;
 const eigen={id:'eigen:1',name:'Künstlicher Teich',revision:'entwurf:2',art:'water',zuweisbar:true,befunde:[],definition:{art:'water',albedo:.07}};
 const halb={id:'eigen:2',name:'Halbfertig',revision:'entwurf:1',art:'pavement',zuweisbar:false,befunde:['missing:pavement_type'],definition:null};
 u.antworten.push({eintraege:[eigen,halb],voraussetzung:null});
 await c.eigeneBelaegeLaden();
 assert.deepEqual(u.abrufe,['/api/materialien/belaege?standort=hof&szenario=plan']);
 const gruppen=u.felder.get('material').children;
 assert.deepEqual(gruppen.map(g=>g.dataset.quelle),['system_selection','user_selection']);
 const eigene=gruppen[1];
 assert.equal(eigene.label,kataloge.de['ui.material.user_selection']);
 assert.equal(eigene.children.length,2);
 // Nicht zuweisbar: sichtbar, ausgegraut, Grund im Text und als Titel, nicht als Material verwendbar
 const grau=eigene.children[1];
 assert.equal(grau.value,'bibliothek:eigen:2');assert.equal(grau.disabled,true);
 assert.equal(grau.text,'Halbfertig – Befund missing:pavement_type');assert.equal(grau.title,'Befund missing:pavement_type');
 assert.equal(c.materialEintrag('bibliothek:eigen:2'),null);
 const hinweis=u.felder.get('eigenehinweis');
 assert.equal(hinweis.hidden,false);assert.equal(hinweis.textContent,kataloge.de['ui.material.user_incomplete']);
 assert.equal(eigene.children[0].value,'bibliothek:eigen:1');
 assert.equal(eigene.children[0].text,'Künstlicher Teich');
 assert.equal(eigene.children[0].dataset.bibliothek,'1');
 assert.equal(eigene.children[0].dataset.profilMaterial,undefined,'Materialauswahl des Profils gilt nur für den Katalog');
 const e=c.materialEintrag('bibliothek:eigen:1');
 assert.equal(e.wasser,true);assert.equal(e.kennung,'bibliothek:eigen:1');
 assert.deepEqual({...e.referenz},{id:'eigen:1',revision:'entwurf:2'});

 // Übergabe: eigenes Material als Bibliotheksauswahl, Katalog unverändert
 await c.setze({typ:'belag',rechteck:[1,2,3,4],material:'bibliothek:eigen:1',unterboden_beibehalten:true});
 assert.deepEqual(JSON.parse(JSON.stringify(u.posts[0])),['/api/massnahme',{standort:'hof',szenario:'plan',
  massnahme:{typ:'belag',rechteck:[1,2,3,4]},materialauswahl:{material:{id:'eigen:1',revision:'entwurf:2'}}}]);
 await c.setze({typ:'belag',rechteck:[1,2,3,4],material:'katalog:3'});
 assert.deepEqual(JSON.parse(JSON.stringify(u.posts[1][1])),{standort:'hof',szenario:'plan',
  massnahme:{typ:'belag',rechteck:[1,2,3,4],material:'katalog:3'}});

 // Englisch
 u.k.sprache='en';c.materialAuswahl();
 assert.equal(u.felder.get('material').children[1].label,kataloge.en['ui.material.user_selection']);
 assert.notEqual(kataloge.en['ui.material.user_selection'],kataloge.de['ui.material.user_selection']);

 // Liste gehört zu Standort und Szenario
 c.Z={...c.Z,szenario:'anders'};
 assert(!c.materialOptionen().some(m=>m.gruppe==='user_selection'));
 u.k.sprache='de';
 // Nicht bearbeitbares Szenario: keine Anfrage, keine eigenen Materialien, aber ein benannter Grund
 c.Z={...c.Z,szenario:'ist',szenario_bearbeitbar:false};
 await c.eigeneBelaegeLaden();
 assert.equal(u.abrufe.length,1);
 assert(!c.materialOptionen().some(m=>m.gruppe==='user_selection'));
 assert.equal(u.felder.get('eigenehinweis').textContent,kataloge.de['ui.material.user_unavailable.ist']);
 // Fehlende Voraussetzung vom Server: Hinweis statt stiller Leere, in beiden Sprachen
 c.Z={...c.Z,szenario:'plan',szenario_bearbeitbar:true};
 for(const grund of ['projekt','szenario','recht_szenarien','werkzeug','recht_materialien']){
  u.antworten.push({eintraege:[],voraussetzung:grund});await c.eigeneBelaegeLaden();
  assert.equal(u.felder.get('eigenehinweis').textContent,kataloge.de['ui.material.user_unavailable.'+grund],grund);
  assert.equal(u.felder.get('eigenehinweis').dataset.voraussetzung,grund);
  assert.equal(vm.runInContext('EIGENE_VORAUSSETZUNG',c)[grund],kataloge.de['ui.material.user_unavailable.'+grund],'Rückfalltext = Katalog '+grund);
  assert.notEqual(kataloge.en['ui.material.user_unavailable.'+grund],undefined);
 }
 u.k.sprache='en';c.materialAuswahl();
 assert.equal(u.felder.get('eigenehinweis').textContent,kataloge.en['ui.material.user_unavailable.recht_materialien']);
 u.k.sprache='de';

 // Profilfilter: Materialauswahl schränkt nur Katalog und Paket ein
 const P=require('../klimacheck_web/static/profile.js');
 P._setzen({admin:false,profil:{rechte:[],unterricht:{materialien:['rasen']}}});
 assert.equal(P.materialErlaubt({dataset:{bibliothek:'1'},value:'bibliothek:eigen:1'}),true);
 assert.equal(P.materialErlaubt({dataset:{profilMaterial:'rasen'},value:'katalog:3'}),true);
 assert.equal(P.materialErlaubt({dataset:{profilMaterial:'tartan'},value:'katalog:13'}),false);
 console.log('test_belag_eigene_ui: ok');
})().catch(e=>{console.error(e);process.exit(1)});
