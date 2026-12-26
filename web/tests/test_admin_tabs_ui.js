'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/admin.html'),'utf8');
const code=html.match(/<script id="admin-tabs-script">([\s\S]*?)<\/script>/)[1];
const panels=new Map(),tabs=[],ereignisse=new Map();let fokus=null;
for(const name of ['simulationen','lernpfade','profile','projekte','nutzer','json','neuigkeiten']){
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
const at=name=>tabs.find(t=>t.dataset.adminTab===name);
aktiv('profile');at('simulationen').onclick();aktiv('simulationen');assert.equal(c.location.hash,'#tab=simulationen');
at('nutzer').onclick();aktiv('nutzer');at('profile').onclick();aktiv('profile');
let verhindert=0;at('profile').onkeydown({key:'End',preventDefault:()=>verhindert++});aktiv('neuigkeiten');assert.equal(fokus,'neuigkeiten');
at('neuigkeiten').onkeydown({key:'ArrowRight',preventDefault:()=>verhindert++});aktiv('simulationen');
at('simulationen').onkeydown({key:'ArrowLeft',preventDefault:()=>verhindert++});aktiv('neuigkeiten');
at('json').onkeydown({key:'Home',preventDefault:()=>verhindert++});aktiv('simulationen');assert.equal(verhindert,4);
c.location.hash='#tab=lernpfade';ereignisse.get('hashchange')();aktiv('lernpfade');
c.location.hash='#tab=projekte';ereignisse.get('hashchange')();aktiv('projekte');
c.location.hash='#tab=unbekannt';ereignisse.get('hashchange')();aktiv('simulationen');
console.log('Admin-Tabs: Hashwahl, Mausklick, Tastatur, Fokus und eine sichtbare Seite geprüft.');

// Untertabs sind unabhängig und behalten dieselben Formular-/Panelelemente.
const subcode=html.match(/<script id="admin-subtabs-script">([\s\S]*?)<\/script>/)[1];
const subtabs=[],subpanels=new Map();
for(const m of html.matchAll(/<button id="(sub-[^"]+)"[^>]*data-subtab="([^"]+)" aria-controls="([^"]+)"/g)){
 const attrs={'aria-controls':m[3]};subpanels.set(m[3],{hidden:!m[1].endsWith('darstellung')&&!m[1].endsWith('zugaenge'),eingabe:'ungespeichert'});
 subtabs.push({id:m[1],dataset:{subtab:m[2]},setAttribute:(k,v)=>attrs[k]=v,getAttribute:k=>attrs[k],focus:()=>{},tabIndex:-1});
}
const subevents=[];
const sc={URLSearchParams,location:{hash:'#tab=profile&sub=lernpfad'},
 history:{replaceState:(_,__,hash)=>sc.location.hash=hash},addEventListener:(name,fn)=>subevents.push(fn),
 document:{querySelectorAll:()=>subtabs,getElementById:id=>subpanels.get(id)},fetch:()=>{throw Error('Untertabwechsel darf nicht laden')}};
vm.createContext(sc);vm.runInContext(subcode,sc);
const st=id=>subtabs.find(t=>t.id===id);
assert.equal(subpanels.get('subpanel-profile-lernpfad').hidden,false);
sc.location.hash='#tab=profile&sub=rechnung';subevents.forEach(fn=>fn());assert.equal(subpanels.get('subpanel-profile-rechnung').hidden,false);
st('sub-profile-baeume').onclick();assert.equal(subpanels.get('subpanel-profile-baeume').hidden,false);assert.equal(subpanels.get('subpanel-profile-darstellung').hidden,true);
st('sub-nutzer-kontakt').onclick();assert.equal(subpanels.get('subpanel-profile-baeume').hidden,false);
st('sub-profile-baeume').onkeydown({key:'End',preventDefault:()=>{}});assert.equal(subpanels.get('subpanel-profile-assistent').hidden,false);
for(const p of subpanels.values())assert.equal(p.eingabe,'ungespeichert');
console.log('Untertabs: unabhängige Gruppen, Tastatur und unveränderte Eingaben geprüft.');

async function zugangsanzeige(){
 const en=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/en.json'),'utf8'));
 const werte=new Map(),aufrufe=[],ereignisse=new Map();
 let verwaltungsfehler=null,texte=en;
 const nachfahren=e=>(e.children||[]).flatMap(kind=>[kind,...nachfahren(kind)]);
 const element=(tag='div')=>({tagName:tag.toUpperCase(),children:[],dataset:{},classList:{add(){}},
  ...(tag==='input'?{checked:false,value:''}:tag==='details'?{open:false}:{}),
  focus(){this.focused=true},setAttribute(k,v){this[k]=v},append(...kinder){this.children.push(...kinder)},
  replaceChildren(...kinder){this.children=kinder},add(kind){this.children.push(kind)},
  querySelectorAll(selector){const tags=selector.toUpperCase().split(',');return nachfahren(this).filter(e=>tags.includes(e.tagName))}});
 const feld=id=>{if(!werte.has(id))werte.set(id,element());return werte.get(id)};
 feld('zugaenge2').append(...['za_nutzer','za_neu','za_detail'].map(feld));
 feld('projektverwaltung').append(...['pv_projekte','pv_bearbeiten'].map(feld));
 feld('za_detail').append(feld('za_detailkopf'),feld('nutzer_speichern'));
 // Regressionstest Schritt 2: Kennung und Titel verschieden; angezeigt wird „Titel (Kennung)“, gespeichert die Kennung.
 const daten={modell:3,revision:'test',
  zugaenge:[{login:'eigner',nutzervorlage:'offen',abweichungen:{profil:{darstellung:{modus:'ausfuehrlich'}}},gast:false,startprojekt:'hof'},
   {login:'zweit',nutzervorlage:'sus',abweichungen:{},gast:true}],
  profile:[{id:'offen',titel:'KAM-Liebig',expertenmodus:true,stufe:'forschung',nutzer:1,abweichend:1},{id:'sus',titel:'Schülerinnen und Schüler',expertenmodus:false,stufe:'einfach',nutzer:1,abweichend:0}],
  projekte:{hof:{titel:'Hof',projektleitung:'eigner',mitglieder:['eigner'],geteilt_mit:[],variantenauswahl:{},kopie_von:null,ist_bestaetigt:null}},
  katalog:[{id:'hof',name:'Hof',szenarien:['ist','west']},{id:'park',name:'Park',szenarien:['ist']}],
  staende:{hof:[{name:'ist',ersteller:null,kopie_von:null},{name:'west',ersteller:'eigner',kopie_von:'ist'}],park:[{name:'ist',ersteller:null,kopie_von:null}]},
  startauswahl:{eigner:['hof','park'],zweit:[]}};
 const ctx={document:{createElement:element,getElementById:feld,addEventListener:(name,fn)=>ereignisse.set(name,fn)},
  Option:class {constructor(text,value){Object.assign(this,{text,value})}},
  KCSprache:{t:(k,params={})=>(texte[k]||k).replace(/\{(\w+)\}/g,(m,n)=>params[n]??m)},
  fetch:async (url,options)=>{
   aufrufe.push({url,options});
   if(options.method==='POST'&&verwaltungsfehler)return {ok:false,json:async()=>verwaltungsfehler};
   if(options.method==='POST'){
    const a=JSON.parse(options.body);
    if(a.aktion==='zugang_aendern'){const {rechte,profil,...rest}=a.daten;Object.assign(daten.zugaenge[0],rest);
     if(rechte)daten.zugaenge[0].abweichungen={rechte:Object.fromEntries(Object.entries(rechte).filter(([,v])=>v))};}  // wie der Server: nur Abweichungen
   }
   return {ok:true,json:async()=>url.endsWith('/session')?{}:daten}
  }};
 vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/zugaenge.js'),'utf8'),ctx);
 assert.equal(await ctx.KCZugaenge.laden(),true);
 assert.equal(feld('projektverwaltung').hidden,false);
 const [zeile]=feld('za_nutzer').children;
 assert.equal(zeile.children[2].textContent,'KAM-Liebig (offen)');
 assert.equal(zeile.children[3].textContent,'1');                 // Zahl der Abweichungen
 assert.equal(feld('za_detail').hidden,true);
 zeile.children[0].children[0].onclick();                         // Nutzer wählen
 assert.equal(feld('za_detail').hidden,false);
 const kopf=()=>feld('za_detailkopf').children;
 const [rolle,alias,start]=kopf()[1].children.map(l=>l.children[1]);
 assert.deepEqual(rolle.children.map(o=>[o.value,o.text]),[['offen','KAM-Liebig (offen)'],['sus','Schülerinnen und Schüler (sus)']]);
 assert.equal(rolle.value,'offen');assert.equal(alias.value,'eigner');
 // Startprojekt: Wahl unter Mitglieds- und geteilten Projekten, ohne „Automatisch“
 assert.equal(start['aria-label'],'Start project');
 assert.deepEqual(start.children.map(o=>o.value),['hof','park']);assert.equal(start.value,'hof');
 assert.equal(kopf()[2].children[0].textContent,'Member of: Hof (hof) · lead');
 const [gastLabel,,forschGruppe,expertGruppe]=kopf()[3].children;const gast=gastLabel.children[0],forschung=forschGruppe.children[0].children[0],experte=expertGruppe.children[0].children[0];
 // i-Knöpfe neben Forschung und Expertenmodus: Text eingeklappt, ein Klick klappt ihn auf und wieder zu (creu 26.12.2026)
 for(const [gruppe,schluessel,anfang] of [[forschGruppe,'research_info','This account may also run LES'],[expertGruppe,'palm_expert_info','This account may run RANS']]){
  const [,knopf,erkl]=gruppe.children;assert.equal(knopf.className,'ibtn');assert.equal(knopf.getAttribute?.('data-erkl')??knopf['data-erkl'],schluessel);
  assert.equal(erkl.hidden,true);assert.ok(erkl.textContent.startsWith(anfang),erkl.textContent);
  knopf.onclick();assert.equal(erkl.hidden,false);knopf.onclick();assert.equal(erkl.hidden,true);
 }
 // Forschung freigeben: in einer Rolle mit Forschung gesetzt und gesperrt (Teil 4a-C)
 assert.equal(forschung['aria-label'],'Release Research for eigner');assert.equal(forschung.checked,true);assert.equal(forschung.disabled,true);
 assert.equal(gast['aria-label'],'Guest setting for eigner');assert.equal(gast.checked,false);
 assert.equal(experte.checked,false);assert.equal(experte.disabled,false);
 assert.equal(experte['aria-label'],'PALM expert mode for eigner');
 // Expertenmodus nur in Rollen mit Expertenmodus
 rolle.value='sus';rolle.onchange();assert.equal(experte.disabled,true);assert.equal(experte.checked,false);
 assert.equal(forschung.disabled,false);assert.equal(forschung.checked,false);
 forschung.checked=true;forschung.onchange();assert.equal(experte.disabled,true);   // sus hat keinen Expertenmodus
 forschung.checked=false;forschung.onchange();
 rolle.value='offen';rolle.onchange();assert.equal(experte.disabled,false);
 start.value='park';experte.checked=true;
 await feld('nutzer_speichern').onclick();
 const aenderung=JSON.parse(aufrufe.at(-1).options.body);
 assert.equal(aenderung.aktion,'zugang_aendern');
 assert.equal(aenderung.daten.nutzervorlage,'offen');
 assert.equal(aenderung.daten.startprojekt,'park');
 assert.equal(aenderung.daten.gast,false);
 for(const alt of ['bereich','beobachter','nur_zugewiesen','alias'])assert.equal(alt in aenderung.daten,false,alt);
 assert.deepEqual(aenderung.daten.rechte,{palm_bearbeiten:true});
 assert.equal('forschung' in aenderung.daten,false);   // Rolle mit Forschung: Häkchen gesperrt, nichts mitgeschickt
 assert.equal(feld('za_nutzer').children.find(z=>z.dataset.login==='eigner').children[5].textContent,'✓');
 // Rolle ohne Forschung: unbedientes Häkchen wird nicht mitgeschickt, bedientes schon
 // Rolle ohne Forschung: unbedientes Häkchen wird nicht mitgeschickt, bedientes schon (nach dem Speichern neu aufgebaut)
 const letzteDaten=()=>aufrufe.filter(a=>a.options?.body).map(a=>JSON.parse(a.options.body)).filter(b=>b.aktion==='zugang_aendern').at(-1).daten;
 const neuGeholt=()=>{const [r]=kopf()[1].children.map(l=>l.children[1]);const f=kopf()[3].children[2].children[0].children[0];return [r,f]};
 let [rolle2,forschung2]=neuGeholt();rolle2.value='sus';rolle2.onchange();
 await feld('nutzer_speichern').onclick();assert.equal(letzteDaten().nutzervorlage,'sus');assert.equal('forschung' in letzteDaten(),false);
 [rolle2,forschung2]=neuGeholt();rolle2.value='sus';rolle2.onchange();forschung2.checked=true;forschung2.onchange();
 await feld('nutzer_speichern').onclick();assert.equal(letzteDaten().forschung,true,JSON.stringify(letzteDaten()));
 assert.equal(feld('za_detail').hidden,false);                    // Auswahl bleibt nach dem Speichern
 assert.doesNotMatch(html,/za-zugriffshilfe|id="za_klon"|id="za_zugaenge"|id="neuekennung"|id="profilvorlage"|id="kopieren"|id="za_projekte"|id="za_bereiche"|id="za_legacy"/);
 console.log('Nutzerverwaltung: Titel (Kennung), Auswahl, Expertenmodus je Rolle, Gast, Mitglied in, Startprojekt und Speichern geprüft.');

 // Reiter Projekte: Tabelle nach Skizze, Bearbeiten mit Leitung, Mitgliedern, Teilen und Ständen
 const projektzeilen=()=>feld('pv_projekte').children;
 assert.deepEqual(projektzeilen().map(z=>z.dataset.projekt),['hof','park']);
 assert.deepEqual(projektzeilen()[0].children.slice(1).map(z=>z.textContent),['eigner','1','1','–']);
 assert.equal(projektzeilen()[1].children[1].textContent,'— admin only —');
 assert.equal(feld('pv_bearbeiten').hidden,true);
 projektzeilen()[0].children[0].children[0].onclick();
 const pv=()=>feld('pv_bearbeiten').children;
 assert.equal(feld('pv_bearbeiten').hidden,false);
 assert.equal(pv()[0].textContent,'Edit project: Hof (hof)');
 const [titelLabel,leitungLabel]=pv()[1].children;const titel=titelLabel.children[1],leitung=leitungLabel.children[1];
 assert.equal(titel.value,'Hof');
 assert.deepEqual(leitung.children.map(o=>o.value),['','eigner']);     // Gäste leiten nicht
 // Höchste Höhen eingeklappt (creu 26.12.2026): ohne Wert je 30 m, gehen mit dem Speichern mit
 const hoehen=pv()[2];assert.equal(hoehen.tagName.toLowerCase(),'details');assert(!hoehen.open,'eingeklappt');
 const [hBaumLabel,hGebLabel]=hoehen.children[1].children;
 assert.deepEqual([hBaumLabel.children[1].value,hGebLabel.children[1].value].map(String),['30','30']);
 const mitgliedWahl=pv()[4].children[0];
 assert.deepEqual(mitgliedWahl.children.map(o=>o.value),['','zweit']);
 const mitgliedZeile=pv()[5].children[1].children[0];
 assert.equal(mitgliedZeile.dataset.mitglied,'eigner');assert.equal(mitgliedZeile.children[3].children[0].disabled,true);   // Leitung bleibt
 const teilen=pv()[8].children[0];
 assert.deepEqual(teilen.children.map(o=>o.value),['keine','alle','auswahl']);assert.equal(teilen.value,'keine');
 assert.deepEqual(pv()[12].children.map(li=>li.textContent),['ist','↳ west · eigner']);
 teilen.value='alle';hGebLabel.children[1].value='25';
 await pv()[13].children[0].onclick();
 assert.deepEqual(JSON.parse(aufrufe.at(-1).options.body),{aktion:'projekt_setzen',revision:'test',
  daten:{projekt:'hof',titel:'Hof',projektleitung:'eigner',geteilt_mit:'alle',hoehen_max:{baum:30,gebaeude:25}}});
 const neuesMitglied=pv()[4].children[0];neuesMitglied.value='zweit';await neuesMitglied.onchange();
 assert.deepEqual(JSON.parse(aufrufe.at(-1).options.body).daten,{projekt:'hof',login:'zweit'});
 assert.equal(JSON.parse(aufrufe.at(-1).options.body).aktion,'mitglied_hinzufuegen');
 console.log('Reiter Projekte: Tabelle, Leitung ohne Gäste, Mitglieder, Teilen und Variantenbaum geprüft.');

 const [login,profil,guest,passwort,wiederholung,create]=feld('za_neu').children;
 assert.equal(login.placeholder,'new username, e.g. mmuster');
 assert.equal(profil.children[0].text,'KAM-Liebig (offen)');assert.equal(profil.value,'offen');
 assert.equal(guest.children[1],' Guest (read-only)');assert.equal(create.textContent,'Create account');
 assert.equal(passwort.type,'password');assert.equal(wiederholung.type,'password');
 assert.equal(wiederholung['aria-label'],'Repeat password');
 const vorPasswort=aufrufe.length;
 passwort.value='Eigenes§7';
 await create.onclick();
 assert.equal(aufrufe.length,vorPasswort);
 assert.equal(feld('za_meldung').textContent,'The two passwords do not match.');
 assert.equal(wiederholung.focused,true);
 passwort.value='';
 login.value='beispiel';await create.onclick();
 assert.deepEqual(JSON.parse(aufrufe.at(-1).options.body).daten,{login:'beispiel',nutzervorlage:'offen',gast:false});
 assert.equal(feld('za_meldung').textContent,'Account created.');
 verwaltungsfehler={detail:'Loginname ist vergeben',
  message:{code:'msg.access.login_name_taken',params:{login:'beispiel'},text:'The login name beispiel is already taken.'}};
 await create.onclick();
 assert.equal(feld('za_meldung').textContent,'The login name beispiel is already taken.');
 assert.equal(feld('za_meldung').className,'fehler');
 verwaltungsfehler=null;
 passwort.value=wiederholung.value='Eigenes§7';
 await create.onclick();
 assert.equal(JSON.parse(aufrufe.at(-1).options.body).daten.passwort,'Eigenes§7');

 const kontoaktionen=()=>kopf()[4].children;
 const [,wechsel]=kontoaktionen();
 const [,neu,bestaetigung,setzen]=wechsel.children;
 const vorWechsel=aufrufe.length;
 neu.value='Anderes#9';bestaetigung.value='Anderes#8';
 await setzen.onclick();
 assert.equal(aufrufe.length,vorWechsel);
 bestaetigung.value=neu.value;
 await setzen.onclick();
 const reset=JSON.parse(aufrufe.at(-1).options.body);
 assert.equal(reset.aktion,'passwort_neu');
 assert.deepEqual(reset.daten,{login:'eigner',passwort:'Anderes#9'});
 assert.equal(feld('za_passwort').hidden,true);

 // Sprachwechsel: offene Eingaben bleiben (Nutzer und Projekt)
 const [,offen,,entfernen]=kontoaktionen();
 offen.open=true;offen.children[1].value='Eigenes§7';
 pv()[8].children[0].value='auswahl';
 entfernen.onclick();
 const vorWechselDerSprache=aufrufe.length;
 texte=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/de.json'),'utf8'));
 ereignisse.get('kc-sprache')();
 const [,offenDanach,,entfernenDanach]=kontoaktionen();
 assert.equal(offenDanach.children[0].textContent,'Passwort neu');
 assert.equal(offenDanach.open,true);
 assert.equal(offenDanach.children[1].value,'Eigenes§7');
 assert.equal(pv()[0].textContent,'Projekt bearbeiten: Hof (hof)');
 assert.equal(pv()[8].children[0].value,'auswahl');
 entfernenDanach.onclick();
 assert.equal(aufrufe.length,vorWechselDerSprache);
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

async function lernpfadBibliothek(){
 const rootPath=path.join(__dirname,'../klimacheck_web');
 const catalogs=Object.fromEntries(['de','en'].map(lang=>[lang,
  JSON.parse(fs.readFileSync(path.join(rootPath,'i18n',lang+'.json'),'utf8'))]));
 const templates=JSON.parse(fs.readFileSync(path.join(rootPath,'lernpfade.json'),'utf8'));
 class Element{
  constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.textContent='';this.value=''}
  append(...nodes){this.children.push(...nodes)}
  replaceChildren(...nodes){this.children=nodes}
  setAttribute(name,value){this[name]=value}
  setSelectionRange(start,end){this.selectionStart=start;this.selectionEnd=end}
  setRangeText(value,start,end,mode){
   this.value=this.value.slice(0,start)+value+this.value.slice(end);
   this.setSelectionRange(mode==='select'?start:start+value.length,start+value.length);
  }
  click(){return this.onclick?.()}
  focus(){}
  scrollIntoView(){}
  get lastElementChild(){return this.children.at(-1)}
  querySelector(tag){return collect(this,n=>n.tag===tag&&n!==this)[0]}
 }
 function collect(node, predicate){
  return [node,...(node.children||[]).flatMap(n=>collect(n,predicate))].filter(predicate);
 }
 const root=new Element('div');
 const button=text=>collect(root,n=>n.tag==='button'&&n.textContent===text)[0];
 const elem=(tag,text)=>collect(root,n=>n.tag===tag&&n.textContent===text)[0];
 const field=text=>elem('label',text).children[0];
 let locale='de',download,saved;
 const ctx={URLSearchParams,location:{hash:''},Blob,URL:{createObjectURL(b){download=b;return 'blob:test'},revokeObjectURL(){}},
  setTimeout:()=>{},document:{createElement:tag=>new Element(tag),createTextNode:text=>({textContent:text})},
  Option:class{constructor(text,value){Object.assign(this,{textContent:text,value})}},
  KCSprache:{sprache:()=>locale,t:(key,params={})=>(catalogs[locale][key]||key).replace(/\{(\w+)\}/g,(_,name)=>params[name])}};
 vm.createContext(ctx);
 vm.runInContext(fs.readFileSync(path.join(rootPath,'static','lernpfade.js'),'utf8'),ctx);
 const graphics=['',...new Set(Object.values(templates).flatMap(template=>template.schritte.map(step=>step.grafik)).filter(Boolean))];
 const library=ctx.KCLernpfade.bibliothek(root,{templates,graphics,custom:{},speichern:async(id,contents)=>{
  saved=contents;return {[id]:contents};
 }});

 const defaultTemplate=field('Vorlage auswählen ');
 assert.equal(defaultTemplate.value,'hotspot');
 const preview=collect(root,n=>n.className==='lp-template-preview')[0];
 const previewImages=collect(preview,n=>n.tag==='img');
 assert.equal(previewImages.length,5);
 assert.equal(previewImages[0].src,'/groessen/oberflaeche.svg?sprache=de');
 assert(fs.existsSync(path.join(rootPath,'static',previewImages[0].src.split('?')[0])));
 assert.equal(collect(preview,n=>n.tag==='details')[0].open,true);
 button('Vorlage als Markdown laden').click();
 assert.match(await download.text(),/^> Grafik: oberflaeche$/m);
 button('Als neuen Pfad kopieren').click();
 assert.equal(field('Titel des Pfads (Name in der Bibliothek)').value,templates.hotspot.titel.de);
 const extras=collect(root,n=>n.className==='lp-extras')[0];
 assert.equal(collect(extras,n=>n.tag==='img')[0].src,previewImages[0].src);
 locale='en';library.spracheWechseln();
 assert.equal(collect(root,n=>n.tag==='img')[0].src,'/groessen/oberflaeche.svg?sprache=en');
 locale='de';library.spracheWechseln();
 const chooser=field('Vorlage auswählen ');
 chooser.value='forschungsfrage';chooser.onchange();
 assert(elem('h4',templates.forschungsfrage.titel.de));
 assert(elem('summary',templates.forschungsfrage.schritte[0].titel.de));
 button('Vorlage als Markdown laden').click();
 assert.match(await download.text(),/^# DE:/);
 button('Leer beginnen').click();
 assert.equal(field('Titel des Pfads (Name in der Bibliothek)').value,'');
 const edit=(label,value)=>{const input=field(label);input.value=value;input.oninput()};
 edit('Titel des Pfads (Name in der Bibliothek)','Tabulaland');
 button('Schritt hinzufügen').click();
 assert(elem('summary','2. Unbenannter Schritt'));
 const titles=collect(root,n=>n.tag==='label'&&n.textContent==='Titel des Schritts');
 titles[1].children[0].value='Standorte sammeln';
 titles[1].children[0].oninput();
 assert(elem('summary','2. Standorte sammeln'));
 assert.equal(field('Inhalt oder Auftrag').rows,7);

 elem('summary','i');
 button('Gültige Beispieldatei laden').click();
 const example=await download.text();
 const importer=collect(root,n=>n.tag==='input'&&n.accept==='.md,.qmd')[0];
 importer.files=[{size:example.length,text:async()=>example}];
 await importer.onchange();
 assert.equal(field('Titel des Pfads (Name in der Bibliothek)').value,'Orte erkunden');
 button('Markdown').click();
 assert(elem('p',catalogs.de['ui.learning.editor.markdown_title_hint']));
 let input=collect(root,n=>n.tag==='textarea'&&n['aria-label']==='Markdown-Text des Pfads')[0];
 const start=input.value.indexOf('Beschreibe einen');
 assert(start>=0);
 input.setSelectionRange(start,start+'Beschreibe'.length);
 button('Kursiv').click();
 assert.match(input.value,/\*Beschreibe\*/);
 assert(collect(root,n=>n.className==='lp-md-heading').some(n=>n.textContent.startsWith('# DE:')));
 locale='en';library.spracheWechseln();
 input=collect(root,n=>n.tag==='textarea'&&n['aria-label']==='Path Markdown')[0];
 assert.match(input.value,/\*Beschreibe\*/);
 assert(button('Save path'));
 input.value=input.value.replace('# DE: Orte erkunden','# DE: Orte im Quartier');
 input.oninput();
 await button('Save path').click();
 assert.equal(saved.titel.de,'Orte im Quartier');
 assert.match(saved.schritte[0].auftrag.de,/\*Beschreibe\*/);
 assert(field('Open a saved path ').children.some(option=>option.textContent==='Orte im Quartier'));
 button('Guided form').click();
 assert.equal(field('Path title (name in the library)').value,'Orte im Quartier');
 console.log('Lernpfad-Editor: Vorlagenvorschau, Import, Schritttitel, Formatierung, Sprachwechsel mit Entwurf und Speichern geprüft.');
}
lernpfadBibliothek().catch(e=>{console.error(e);process.exitCode=1});

async function projektarchiv(){
 const ids=new Map();
 class Element{
  constructor(tag){this.tag=tag;this.children=[]}
  append(...children){this.children.push(...children)}
  replaceChildren(...children){this.children=children}
  setAttribute(){}
  focus(){}
  querySelectorAll(){return element('projektarchiv-aktiv').children.concat(element('projektarchiv-abgelegt').children)
   .flatMap(row=>row.children.filter(n=>n.tag==='button'))}
 }
 const element=id=>{
  if(!ids.has(id))ids.set(id,new Element(id));
  return ids.get(id);
 };
 const rows=[{id:'hof',name:'Hof',archiviert:false},{id:'gruppe',name:'Gruppe',standort:'hof',archiviert:false}];
 const calls=[];
 const ctx=vm.createContext({$:element,document:{createElement:tag=>new Element(tag)},
  adminText:(_,fallback,args={})=>fallback.replace(/\{(\w+)\}/g,(_,name)=>args[name]),
  api:async(url,data)=>{
   assert.equal(url,'/api/admin/projektarchiv');
   if(data){calls.push({...data});rows.find(p=>p.id===data.projekt).archiviert=data.archiviert}
   return rows.map(p=>({...p}));
  }});
 vm.runInContext(html.slice(html.indexOf('function projektarchivZeigen('),html.indexOf('function lernpfadZuordnung(')),ctx);
 await element('projektarchiv-aktualisieren').onclick();
 const active=element('projektarchiv-aktiv'),archive=element('projektarchiv-abgelegt');
 assert.equal(active.children.length,2);
 assert.match(active.children[0].children[0].children[1].textContent,/Aktive Projekte.+1/);
 const button=li=>li.children.find(n=>n.tag==='button');
 await button(active.children[0]).onclick();
 assert.deepEqual(calls,[{projekt:'hof',archiviert:true}]);
 assert.equal(active.children[0].children[0].children[0].textContent,'Gruppe (gruppe)');
 assert.equal(archive.children.length,1);
 assert.equal(button(archive.children[0]).textContent,'Wiederherstellen');
 await button(archive.children[0]).onclick();
 assert.deepEqual(calls.at(-1),{projekt:'hof',archiviert:false});
 assert.equal(active.children.length,2);
 assert.equal(element('projektarchiv-details').hidden,true);
 console.log('Projektarchiv: Listen, Archivieren und Wiederherstellen geprüft.');
}
projektarchiv().catch(e=>{console.error(e);process.exitCode=1});

{
 const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
 const standort={value:'hof'};
 const ctx=vm.createContext({$:()=>standort,besc:String,seitentext:(_,fallback)=>fallback,
  KCProfil:{aktuell:()=>({}),startzuordnung:()=>null},
  STANDORTE:[{id:'hof',archiviert:true},{id:'gruppe',standort:'hof',archiviert:false}]});
 vm.runInContext(html.slice(html.indexOf('function startstandort('),html.indexOf('function erbText(')),ctx);
 ctx.standortListe();
 assert.match(standort.innerHTML,/value="gruppe".*label="Archiv".*value="hof"/);
 assert.equal(ctx.startstandort('hof',null).id,'gruppe');
 assert.equal(ctx.startstandort('gruppe','hof').id,'hof');
 ctx.STANDORTE[1].archiviert=true;
 assert.equal(ctx.startstandort('gruppe',null),undefined);
 console.log('Standortauswahl: aktives Erbprojekt, Archivgruppe und Direktlink geprüft.');
}
