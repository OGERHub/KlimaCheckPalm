'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/admin.html'),'utf8');
const code=html.match(/<script id="admin-tabs-script">([\s\S]*?)<\/script>/)[1];
const panels=new Map(),tabs=[],ereignisse=new Map();let fokus=null;
for(const name of ['simulationen','profile','nutzer','json','neuigkeiten']){
 const id='admin-panel-'+name;panels.set(id,{hidden:true});
 const attrs={'aria-controls':id,'aria-selected':'false'};
 tabs.push({dataset:{adminTab:name},tabIndex:-1,setAttribute:(k,v)=>attrs[k]=v,getAttribute:k=>attrs[k],focus:()=>fokus=name});
 assert(html.includes(`id="${id}" role="tabpanel" aria-labelledby="admin-tab-${name}"`));
}
const c={URLSearchParams,location:{hash:'#tab=profile'},
 document:{querySelectorAll:()=>tabs,getElementById:id=>panels.get(id)},
 history:{replaceState:(_,__,hash)=>c.location.hash=hash},addEventListener:(name,fn)=>ereignisse.set(name,fn),
 fetch:()=>{throw Error('Tabwechsel darf keine Anfrage auslösen')}};
vm.createContext(c);vm.runInContext(code,c);
function aktiv(name){for(const t of tabs){assert.equal(t.getAttribute('aria-selected'),String(t.dataset.adminTab===name));assert.equal(panels.get(t.getAttribute('aria-controls')).hidden,t.dataset.adminTab!==name);assert.equal(t.tabIndex,t.dataset.adminTab===name?0:-1)}}
aktiv('profile');tabs[0].onclick();aktiv('simulationen');assert.equal(c.location.hash,'#tab=simulationen');
tabs[2].onclick();aktiv('nutzer');tabs[1].onclick();aktiv('profile');
let verhindert=0;tabs[1].onkeydown({key:'End',preventDefault:()=>verhindert++});aktiv('neuigkeiten');assert.equal(fokus,'neuigkeiten');
tabs[4].onkeydown({key:'ArrowRight',preventDefault:()=>verhindert++});aktiv('simulationen');
tabs[0].onkeydown({key:'ArrowLeft',preventDefault:()=>verhindert++});aktiv('neuigkeiten');
tabs[3].onkeydown({key:'Home',preventDefault:()=>verhindert++});aktiv('simulationen');assert.equal(verhindert,4);
c.location.hash='#tab=unbekannt';ereignisse.get('hashchange')();aktiv('simulationen');
console.log('Admin-Tabs: Hashwahl, Mausklick, Tastatur, Fokus und eine sichtbare Seite geprüft.');

// Untertabs sind unabhängig und behalten dieselben Formular-/Panelelemente.
const subcode=html.match(/<script id="admin-subtabs-script">([\s\S]*?)<\/script>/)[1];
const subtabs=[],subpanels=new Map();
for(const m of html.matchAll(/<button id="(sub-[^"]+)"[^>]*data-subtab="([^"]+)" aria-controls="([^"]+)"/g)){
 const attrs={'aria-controls':m[3]};subpanels.set(m[3],{hidden:!m[1].endsWith('darstellung')&&!m[1].endsWith('zugaenge'),eingabe:'ungespeichert'});
 subtabs.push({id:m[1],dataset:{subtab:m[2]},setAttribute:(k,v)=>attrs[k]=v,getAttribute:k=>attrs[k],focus:()=>{},tabIndex:-1});
}
const sc={document:{querySelectorAll:()=>subtabs,getElementById:id=>subpanels.get(id)},fetch:()=>{throw Error('Untertabwechsel darf nicht laden')}};
vm.createContext(sc);vm.runInContext(subcode,sc);
const st=id=>subtabs.find(t=>t.id===id);
st('sub-profile-baeume').onclick();assert.equal(subpanels.get('subpanel-profile-baeume').hidden,false);assert.equal(subpanels.get('subpanel-profile-darstellung').hidden,true);
st('sub-nutzer-kontakt').onclick();assert.equal(subpanels.get('subpanel-profile-baeume').hidden,false);
st('sub-profile-baeume').onkeydown({key:'End',preventDefault:()=>{}});assert.equal(subpanels.get('subpanel-profile-assistent').hidden,false);
for(const p of subpanels.values())assert.equal(p.eingabe,'ungespeichert');
console.log('Untertabs: unabhängige Gruppen, Tastatur und unveränderte Eingaben geprüft.');

async function zugangsanzeige(){
 const en=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/en.json'),'utf8'));
 const werte=new Map(),aufrufe=[];
 let verwaltungsfehler=null;
 const element=()=>({checked:false,children:[],dataset:{},setAttribute(k,v){this[k]=v},append(...kinder){this.children.push(...kinder)},
  replaceChildren(...kinder){this.children=kinder},add(kind){this.children.push(kind)},querySelectorAll(){return []}});
 const feld=id=>{if(!werte.has(id))werte.set(id,element());return werte.get(id)};
 const daten={modell:2,revision:'test',bereiche:{haupt:{name:'Allgemein',obergruppe:null}},
  zugaenge:[{login:'eigner',profil:'offen',bereich:'haupt',nur_zugewiesen:true,startprojekt:'hof'}],
  profile:[{id:'offen',name:'offen'}],
  projekte:{hof:{eigentuemer:'eigner',bereich:'haupt',szenariofreigaben:{eigner:{sichtbar:['west'],bearbeitbar:['west']}}}},
  katalog:[{id:'hof',name:'Hof',szenarien:['ist','west']},{id:'park',name:'Park',szenarien:['ist']}],
  startauswahl:{eigner:['hof','park']},
  legacy:{stamm_szenarien:[],stamm_laeufe:[]},legacy_szenarien:[],legacy_laeufe:[]};
 const ctx={document:{createElement:element,getElementById:feld},Option:class {constructor(text,value){Object.assign(this,{text,value})}},
  KCSprache:{t:(k,params={})=>(en[k]||k).replace(/\{(\w+)\}/g,(m,n)=>params[n]??m)},
  fetch:async (url,options)=>{
   aufrufe.push({url,options});
   if(options.method==='POST'&&verwaltungsfehler)return {ok:false,json:async()=>verwaltungsfehler};
   if(options.method==='POST'){
    const a=JSON.parse(options.body);
    if(a.aktion==='zugang_aendern')Object.assign(daten.zugaenge[0],a.daten);
   }
   return {ok:true,json:async()=>url.endsWith('/session')?{}:daten}
  }};
 vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/zugaenge.js'),'utf8'),ctx);
 assert.equal(await ctx.KCZugaenge.laden(),true);
 const [konto]=feld('za_zugaenge').children;
 const [modus,start]=konto.children[1].children[0].children;
 const [,eigentumshinweis]=konto.children[6].children;
 assert.equal(modus['aria-label'],'Access mode');
 assert.equal(modus.value,'zugewiesen');
 assert.deepEqual(start.children.map(o=>o.value),['','hof']);
 assert.equal(eigentumshinweis.hidden,false);
 assert.equal(eigentumshinweis.textContent,'Creating scenarios in an owned project requires standard access.');

 const [projekt,panel]=feld('za_projekte').children;
 projekt.children.at(-1).children[1].onclick();
 const [zugang,freigabe]=panel.children[0].children[0].children;
 zugang.value='eigner';
 zugang.onchange();
 assert.match(freigabe.children[0].textContent,/“Assigned projects only” is active/);

 modus.value='standard';
 modus.onchange();
 assert.deepEqual(start.children.map(o=>o.value),['','hof','park']);
 assert.equal(start.value,'hof');
 assert.equal(eigentumshinweis.hidden,true);
 await konto.children.at(-1).children[0].onclick();
 const aenderung=JSON.parse(aufrufe.at(-1).options.body);
 assert.equal(aenderung.aktion,'zugang_aendern');
 assert.equal(aenderung.daten.nur_zugewiesen,false);
 assert.equal(aenderung.daten.startprojekt,'hof');
 const [,neuGezeichnet]=feld('za_projekte').children;
 assert.match(neuGezeichnet.children[0].children[0].children[1].children[0].textContent,/owner role applies/);
 assert.match(html,/<details class="za-zugriffshilfe">/);
 console.log('Zugangsverwaltung: Zugriffsmodus, Eigentumshinweis, Startprojekt und Speichern geprüft.');

 const [login,profil,bereich,observer,create]=feld('za_neu').children;
 assert.equal(login.placeholder,'new username, e.g. eschick');
 assert.equal(profil.children[0].text,'Open');assert.equal(profil.value,'offen');
 assert.equal(bereich.children[0].text,'General');assert.equal(bereich.value,'haupt');
 assert.equal(observer.children[0]['aria-label'],'Observer');assert.equal(create.textContent,'Create account');
 login.value='beispiel';await create.onclick();
 assert.deepEqual(JSON.parse(aufrufe.at(-1).options.body).daten,{login:'beispiel',profil:'offen',bereich:'haupt',beobachter:false});
 assert.equal(feld('za_meldung').textContent,'Account created.');
 verwaltungsfehler={detail:'Loginname ist vergeben',
  message:{code:'msg.access.login_name_taken',params:{login:'beispiel'},text:'The login name beispiel is already taken.'}};
 await create.onclick();
 assert.equal(feld('za_meldung').textContent,'The login name beispiel is already taken.');
 assert.equal(feld('za_meldung').className,'fehler');
}
zugangsanzeige().catch(e=>{console.error(e);process.exitCode=1});

{
 const katalog=lang=>JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/'+lang+'.json'),'utf8'));
 const eintraege=[];
 const div={dataset:{},querySelector:()=>({value:'baum'}),querySelectorAll:()=>[]};
 const context={document:{createElement:()=>div,getElementById:()=>({
  replaceChildren:()=>{eintraege.length=0},appendChild:b=>eintraege.push(b)
 })},baumsperre:()=>{},KCSprache:{t:()=>{}}};
 vm.createContext(context);
 vm.runInContext(html.slice(html.indexOf('const $=id'),html.indexOf('function melden'))
  +html.slice(html.indexOf('function baeumeZeigen'),html.indexOf('const baumschluessel')),context);
 for(const [lang,beschriftung] of [['de','mittel'],['en','medium']]){
  const texte=katalog(lang);
  context.KCSprache.t=k=>texte[k]??k;
  context.baeumeZeigen([{id:'baum_1',name:'Test',massnahme:{typ:'baum',dichte:'mittel'}}]);
  assert.match(eintraege[0].innerHTML,new RegExp('<option value="mittel" selected>'+beschriftung+'</option>'));
 }
 console.log('Admin-Baumeditor: Dichte in Deutsch und Englisch mit unverändertem Formularwert geprüft.');
}
