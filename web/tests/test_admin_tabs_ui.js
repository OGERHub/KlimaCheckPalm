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
