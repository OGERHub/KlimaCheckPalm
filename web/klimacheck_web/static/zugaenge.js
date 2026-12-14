/* Adminbereich, Zugangsmodell 2 (docs/web/de/zugaenge.md): Nutzer mit Rolle und Abweichungen, Projekte, Bereiche, Legacy-Stamm.
   Startpasswörter zeigt der Server nur in der Antwort der jeweiligen Aktion; sie werden nicht gespeichert. */
'use strict';
globalThis.KCZugaenge=(()=>{
 const el=id=>document.getElementById(id);
 let D=null,ansichtLogin=null;
 function text(key,deutsch,params){const k='ui.access_admin.'+key,t=globalThis.KCSprache?.t(k,params);return t===undefined||t===k?deutsch:t}

 const neu=(tag,attr={},...kinder)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(attr)){if(k==='text')e.textContent=v;else if(k in e)e[k]=v;else e.setAttribute(k,v)}e.append(...kinder);return e};
 const wahl=(liste,wert)=>{const s=neu('select');for(const [v,t] of liste)s.add(new Option(t,v));s.value=wert??'';return s};
 function passwortEingabe(){
  const feld=(label,titel)=>neu('input',{type:'password',autocomplete:'new-password',minLength:8,maxLength:200,
   value:'',placeholder:label,'aria-label':label,title:titel||''});
  const passwort=feld(text('own_password','Eigenes Passwort (optional)'),
   text('password_optional_hint','Beide Felder leer lassen für ein Zufallspasswort'));
  const wiederholung=feld(text('repeat_password','Passwort wiederholen'));
  return {felder:[passwort,wiederholung],daten(){
   if(passwort.value!==wiederholung.value){
    meldung(text('password_mismatch','Die beiden Passwörter stimmen nicht überein.'),true);
    wiederholung.focus();
    return null;
   }
   return passwort.value?{passwort:passwort.value}:{};
  }};
 }
 function meldung(text,fehler=false){el('za_meldung').textContent=text;el('za_meldung').className=fehler?'fehler':'hinweis'}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.message?.text||d.detail||text('unavailable',"Zugangsverwaltung nicht erreichbar"));return d}
 async function aktion(name,daten,erfolgstext,editorNeu=false){
  const knoepfe=[...el('zugaenge2').querySelectorAll('button')];knoepfe.forEach(b=>b.disabled=true);
  try{const d=await anfrage('/api/admin/zugaenge',{aktion:name,daten,revision:D.revision});D=d;zeigen();
   el('za_passwort').hidden=true;el('za_passwort_text').textContent='';
   if(d.startpasswort){el('za_passwort').hidden=false;el('za_passwort_text').textContent=`${daten.login}: ${d.startpasswort}`;
    if(ausgabe&&auswahl===daten.login)ausgabe.replaceChildren(neu('span',{text:text('password_label'," Passwort: ")}),neu('code',{text:d.startpasswort}))}
   if(editorNeu)editorZeigen();
   editor()?.rollenleiste?.();
   meldung(erfolgstext||text('saved','Gespeichert.'))}
  catch(e){meldung(e.message,true)}finally{knoepfe.forEach(b=>b.disabled=false)}}
 const bereichName=(k,b)=>k==='haupt'&&b?.name==='Allgemein'?text('general_group','Allgemein'):b?.name||k;
 const bereiche=()=>Object.entries(D.bereiche).map(([k,b])=>[k,bereichName(k,b)+(b.obergruppe?' ('+bereichName(b.obergruppe,D.bereiche[b.obergruppe])+')':'')]);
 // Rollen als „Titel (Kennung)“; gespeichert wird immer die Kennung (Schritt 2, Regressionstest KAM-Liebig).
 const rollenname=id=>{const r=D.profile.find(p=>p.id===id);return r?`${r.titel} (${r.id})`:id};
 const profile=()=>D.profile.map(p=>[p.id,rollenname(p.id)]);
 const eigene=z=>Object.entries(D.projekte).filter(([,p])=>p.eigentuemer===z.login).map(([s])=>s);
 const lesekonten=p=>Object.keys(p?.szenariofreigaben||{});
 const anzahl=a=>Object.keys(a?.rechte||{}).length+Object.values(a?.profil||{}).reduce((n,f)=>n+Object.keys(f).length,0);
 const editor=()=>globalThis.KCProfileditor;
 let auswahl=null,ausgabe=null;
 // Ein erzeugtes Passwort und die Bestätigung zum Entfernen erscheinen beim gewählten Nutzer.
 const vorgemerkt=new Set();
 function bestaetigt(schluessel,knopf,text){if(vorgemerkt.has(schluessel)){vorgemerkt.delete(schluessel);return true}
  vorgemerkt.clear();vorgemerkt.add(schluessel);knopf.textContent=text;knopf.classList.add('za-bestaetigen');return false}
 // Spalte „Abweichungen“: die Felder, in denen der Nutzer von seiner Rolle abweicht (gespeicherter Stand der Rolle).
 function abweichungstext(z){
  const rolle=editor()?.rolle?.(z.nutzervorlage),E=globalThis.KCZugangseditor;
  if(!rolle||!E)return anzahl(z.abweichungen)?String(anzahl(z.abweichungen)):'–';
  return E.abweichendeFelder(rolle,z.abweichungen).map(f=>editor().feldname(f)).join(', ')||'–';
 }
 // Rollenansicht: Rollenwert für mehrere Nutzer übernehmen, nacheinander mit der jeweils neuen Revision.
 async function uebernehmen(liste){
  try{for(const {login,daten} of liste)D=await anfrage('/api/admin/zugaenge',{aktion:'zugang_aendern',daten:{login,...daten},revision:D.revision})}
  finally{zeigen();if(auswahl&&liste.some(x=>x.login===auswahl))editorZeigenSpaeter=true}
 }
 let editorZeigenSpaeter=false;
 function zugaengeZeigen(){
  const t=el('za_nutzer');t.replaceChildren();
  const konten=[...D.zugaenge].sort((a,b)=>a.login.localeCompare(b.login));
  if(auswahl&&!konten.some(z=>z.login===auswahl))auswahl=null;
  const ja=b=>b?'✓':'–';
  for(const z of konten){
   const knopf=neu('button',{type:'button',text:z.login,'aria-pressed':String(z.login===auswahl),
    title:text('select_user',`Nutzer ${z.login} bearbeiten`,{login:z.login})});
   knopf.onclick=()=>waehlen(z.login);
   const zeile=neu('tr',{className:z.login===auswahl?'za-gewaehlt':''},
    neu('td',{},knopf),neu('td',{text:z.alias||z.login}),neu('td',{text:rollenname(z.nutzervorlage)}),
    neu('td',{className:'za-abweichungen',text:abweichungstext(z)}),
    neu('td',{className:'za-mitte',text:ja(z.aktiv!==false)}),
    neu('td',{className:'za-mitte',text:ja(z.abweichungen?.rechte?.palm_bearbeiten===true)}));
   zeile.dataset.login=z.login;t.append(zeile)
  }
  neuZeigen();detailZeigen();
 }
 function neuZeigen(){
  const login=neu('input',{placeholder:text('login_example',"neuer Login, z. B. mmuster"),maxLength:40,size:22,'aria-label':text('login',"Login")}),profil=wahl(profile(),D.profile[0]?.id),bereich=wahl(bereiche(),'haupt'),beob=neu('input',{type:'checkbox','aria-label':text('observer',"Beobachter")});
  profil.setAttribute('aria-label',text('role','Rolle'));
  const gast=neu('input',{type:'checkbox'});
  const passwort=passwortEingabe();
  el('za_neu').replaceChildren(login,profil,bereich,neu('label',{},beob,' '+text('observer','Beobachter')),
   neu('label',{},gast,' '+text('guest','Gast (nur lesen)')),...passwort.felder,
   neu('button',{type:'button',text:text('create',"Zugang anlegen"),onclick:()=>{
    const daten=passwort.daten();
    if(daten)return aktion('zugang_anlegen',{...daten,
     login:login.value.trim(),nutzervorlage:profil.value,bereich:bereich.value,beobachter:beob.checked,gast:gast.checked},
     text('created',"Zugang angelegt."));
   }}));
 }
 function editorZeigen(){
  const z=D.zugaenge.find(z=>z.login===auswahl),ed=editor();
  if(!z||!ed?.bereit?.())return;
  const rolle=ed.rollen()[z.nutzervorlage];
  if(!rolle){meldung(text('role_missing',`Die Rolle ${z.nutzervorlage} fehlt in der Profildatei.`,{role:z.nutzervorlage}),true);return}
  try{ed.nutzerZeigen(z.login,z.nutzervorlage,globalThis.KCZugangseditor.anwenden(rolle,z.abweichungen))}catch(e){meldung(e.message,true)}
 }
 function waehlen(login){auswahl=login;vorgemerkt.clear();zugaengeZeigen();editorZeigen()}
 function detailZeigen(){
  const box=el('za_detailkopf');box.replaceChildren();el('za_detail').hidden=!auswahl;ausgabe=null;
  if(!auswahl){editor()?.rolleModus?.();return}
  const z=D.zugaenge.find(z=>z.login===auswahl);
  const b=(text,fn,titel)=>{const k=neu('button',{type:'button',text,title:titel||''});k.onclick=()=>fn(k);return k};
  const feld=(beschriftung,e)=>neu('label',{},neu('span',{text:beschriftung+' '}),e);
  const rolle=wahl(profile(),z.nutzervorlage),bereich=wahl(bereiche(),z.bereich);
  rolle.setAttribute('aria-label',text('role','Rolle'));bereich.setAttribute('aria-label',text('group','Bereich'));
  const alias=neu('input',{value:z.alias||z.login,maxLength:60,size:18,'aria-label':text('alias','Alias')});
  const beob=neu('input',{type:'checkbox',checked:!!z.beobachter,'aria-label':text('observer_account',`Beobachter ${z.login}`,{login:z.login})}),aktiv=neu('input',{type:'checkbox',checked:z.aktiv!==false,'aria-label':text('active_account',`aktiv ${z.login}`,{login:z.login})});
  const experte=neu('input',{type:'checkbox',checked:z.abweichungen?.rechte?.palm_bearbeiten===true,
   'aria-label':text('palm_expert_account',`PALM-Expertenmodus für ${z.login}`,{login:z.login})});
  // Expertenmodus: nur der Admin vergibt ihn, und nur in Rollen mit Expertenmodus (Forschung).
  const experteSetzen=()=>{const erlaubt=!!D.profile.find(p=>p.id===rolle.value)?.expertenmodus;experte.disabled=!erlaubt;
   if(!erlaubt)experte.checked=false;experte.title=erlaubt?'':text('expert_role_only','Nur in Rollen mit Expertenmodus (Forschung)')};
  experteSetzen();
  rolle.onchange=()=>{experteSetzen();editor()?.nutzerRolle?.(rolle.value)};
  const modus=wahl([
   ['standard',text('standard_access','Standardzugriff')],
   ['zugewiesen',text('assigned_only','Nur zugewiesene Projekte')],
   ['gast',text('guest','Gast (nur lesen)')],
  ],z.gast?'gast':z.nur_zugewiesen?'zugewiesen':'standard');
  modus.setAttribute('aria-label',text('access_mode','Zugriffsmodus'));
  const nurZugewiesene=()=>modus.value!=='standard';
  const projekte=eigene(z);
  const eigentumshinweis=neu('small',{className:'za-zugriffsstatus',role:'status',
   text:text('owner_scope_notice','Zum Anlegen im eigenen Projekt ist Standardzugriff nötig.')});
  const start=neu('select',{'aria-label':text('start_project','Startprojekt')});
  function startauswahl(wert){
   const standard=new Set(D.startauswahl?.[z.login]||[]);
   const liste=D.katalog.filter(p=>nurZugewiesene()
     ?lesekonten(D.projekte[p.id]).includes(z.login)||(modus.value==='gast'&&p.id===D.legacy.projekt)
     :standard.has(p.id));
   start.replaceChildren(new Option(text('start_auto','Automatisch'),''),...liste.map(p=>new Option(p.name,p.id)));
   start.value=liste.some(p=>p.id===wert)?wert:'';
  }
  startauswahl(z.startprojekt);
  const hinweisSetzen=()=>{eigentumshinweis.hidden=!projekte.length||!nurZugewiesene()};
  hinweisSetzen();
  modus.onchange=()=>{startauswahl(start.value);hinweisSetzen()};
  ausgabe=neu('span',{className:'za-ausgabe'});
  const passwort=passwortEingabe();
  const passwortwechsel=neu('details',{},
   neu('summary',{text:text('new_password',"Passwort neu")}),...passwort.felder,
   b(text('set_password','Passwort setzen'),
    ()=>{
     const daten=passwort.daten();
     if(daten)return aktion('passwort_neu',{login:z.login,...daten},
      text('password_reset',`Neues Passwort für ${z.login}; bisherige Sitzungen sind beendet.`,{login:z.login}));
    },
    text('new_password_hint','Das bisherige Passwort gilt nach dem Speichern nicht mehr')));
  // Speichern schreibt Rolle, Zugangsfelder und die Abweichungen des Nutzers, nie die Rolle selbst.
  const speichern=()=>{
   const abw=editor()?.nutzerLesen?.();
   const daten={login:z.login,nutzervorlage:rolle.value,bereich:bereich.value,beobachter:beob.checked,aktiv:aktiv.checked,
    nur_zugewiesen:modus.value==='zugewiesen',gast:modus.value==='gast',startprojekt:start.value||null,
    rechte:{...(abw?.rechte||{}),palm_bearbeiten:experte.checked}};
   if(abw)daten.profil=abw.profil;
   if(alias.value.trim()!==(z.alias||z.login))daten.alias=alias.value.trim();
   return aktion('zugang_aendern',daten,text('account_saved',`Zugang ${z.login} gespeichert.`,{login:z.login}),true);
  };
  el('nutzer_speichern').onclick=()=>speichern();
  box.append(
   neu('h4',{text:text('user_heading',`Nutzer ${z.login}`,{login:z.login})}),
   neu('div',{className:'za-zeile'},feld(text('role','Rolle'),rolle),feld(text('alias','Alias'),alias),feld(text('group','Bereich'),bereich)),
   neu('div',{className:'za-zeile'},neu('div',{className:'za-projektzugriff'},modus,start),eigentumshinweis,
    neu('span',{text:text('own_projects_list','Eigene Projekte: {projects}',{projects:projekte.join(', ')||'–'})})),
   neu('div',{className:'za-zeile'},neu('label',{},beob,' '+text('observer','Beobachter')),neu('label',{},aktiv,' '+text('active','aktiv')),
    neu('label',{},experte,' '+text('palm_expert','PALM-Expertenmodus'))),
   neu('div',{className:'za-zeile za-aktionen'},
    b(text('save_user',"Nutzer speichern"),speichern),passwortwechsel,
    b(text('view_as',"Ansicht als"),()=>ansicht(z.login),text('view_as_hint',"Oberfläche in diesem Browser wie dieser Zugang sehen (nur lesend)")),
    b(text('remove',"Entfernen"),k=>{if(bestaetigt('rm:'+z.login,k,text('confirm_remove',`${z.login} wirklich entfernen?`,{login:z.login})))aktion('zugang_entfernen',{login:z.login},text('removed',`Zugang ${z.login} entfernt.`,{login:z.login}))}),
    ausgabe));
 }
 const offeneFreigaben=new Set(),freigabeZugang=new Map();
 function projektfreigaben(k,p){
  const box=neu('div',{className:'za-freigaben'});
  const konten=[...D.zugaenge].sort((a,b)=>a.login.localeCompare(b.login));
  const login=wahl([['',text('select_account','Zugang wählen')],...konten.map(z=>[z.login,z.login])],freigabeZugang.get(k.id)||'');
  const felder=neu('div');
  login.setAttribute('aria-label',text('select_account','Zugang wählen'));
  box.append(login,felder);
  function zeichnen(){
   felder.replaceChildren();
   freigabeZugang.set(k.id,login.value);
   const konto=konten.find(z=>z.login===login.value);
   if(!konto)return;
   if(p.eigentuemer===konto.login){
    const hinweis=konto.nur_zugewiesen
     ?text('owner_assigned_notice','Für dieses eigene Projekt gilt die Szenariofreigabe, solange „Nur zugewiesene Projekte“ aktiv ist.')
     :text('owner_standard_notice','Für dieses eigene Projekt gilt im Standardzugriff die Eigentümerrolle.');
    felder.append(neu('p',{className:'hinweis',text:hinweis}));
   }
   const freigaben=p.szenariofreigaben||{};
   const g=Object.hasOwn(freigaben,login.value)?freigaben[login.value]:{sichtbar:[],bearbeitbar:[]};
   const zeilen=(k.szenarien||[]).map(name=>{
    const sichtbar=neu('input',{type:'checkbox',checked:g.sichtbar.includes(name),'aria-label':text('scenario_visible',`${name} sichtbar`,{scenario:name})});
    const edit=neu('input',{type:'checkbox',checked:g.bearbeitbar.includes(name),disabled:konto.gast||name==='ist'||!sichtbar.checked,
     'aria-label':text('scenario_editable',`${name} bearbeitbar`,{scenario:name})});
    sichtbar.onchange=()=>{if(!sichtbar.checked)edit.checked=false;edit.disabled=konto.gast||name==='ist'||!sichtbar.checked};
    return {name,sichtbar,edit,tr:neu('tr',{},neu('th',{scope:'row',text:name}),neu('td',{},sichtbar),neu('td',{},edit))};
   });
   felder.append(neu('table',{},neu('thead',{},neu('tr',{},...[
    text('scenario','Szenario'),text('visible','Sichtbar'),text('editable','Bearbeitbar'),
   ].map(label=>neu('th',{scope:'col',text:label})))),neu('tbody',{},...zeilen.map(z=>z.tr))));
   if(konto.gast)
    felder.append(neu('p',{className:'hinweis',text:text('guest_sharing','Ein Gast kann freigegebene Szenarien nur lesen.')}));
   else if(konto.beobachter)
    felder.append(neu('p',{className:'hinweis',text:text('assignment_observer','Für diesen Zugang ist der Beobachterstatus aktiv. Er kann freigegebene Szenarien lesen.')}));
   felder.append(neu('button',{type:'button',text:text('save_sharing','Szenariofreigaben speichern'),onclick:()=>aktion('projekt_szenarien_setzen',
    {projekt:k.id,login:login.value,sichtbar:zeilen.filter(z=>z.sichtbar.checked).map(z=>z.name),bearbeitbar:zeilen.filter(z=>z.edit.checked).map(z=>z.name)},
    text('project_saved',`Projekt ${k.id} gespeichert.`,{project:k.id}))}));
  }
  login.onchange=zeichnen;zeichnen();
  return box;
 }
 function projekteZeigen(){
  const t=el('za_projekte');t.replaceChildren();const logins=[['',text('admin_only',"— nur Admin —")],...D.zugaenge.map(z=>[z.login,z.login])];
  for(const k of D.katalog){const p=D.projekte[k.id]||{eigentuemer:null,bereich:'haupt',freigabe:'keine'};
   if(k.id===D.legacy.projekt){t.append(neu('tr',{},neu('td',{text:(k.name||k.id)+' ('+k.id+')'}),neu('td',{colSpan:4,text:text('legacy_visible',"Legacy: für alle sichtbar, Stamm unten")})));continue}
   const eig=wahl(logins,p.eigentuemer||''),ber=wahl(bereiche(),p.bereich||'haupt'),fr=wahl([['keine',text('access_none',"keine")],['bereich',text('access_group',"Bereich")],['alle',text('access_all',"alle")]],p.freigabe||'keine');
   const quelle=p.kopie_von?' · '+text('copied_from','Kopie von '+p.kopie_von,{project:p.kopie_von}):'';
   const panel=neu('tr',{id:'za-freigabe-'+k.id,hidden:!offeneFreigaben.has(k.id)});
   const anzahl=lesekonten(p).length;
   const knopf=neu('button',{type:'button',text:text('scenario_sharing','Szenariofreigaben')+(anzahl?` (${anzahl})`:''),
    'aria-controls':panel.id,'aria-expanded':String(!panel.hidden)});
   const inhalt=neu('td',{colSpan:5});
   const zeigen=()=>{if(!inhalt.firstChild)inhalt.append(projektfreigaben(k,p))};
   knopf.onclick=()=>{panel.hidden=!panel.hidden;knopf.setAttribute('aria-expanded',String(!panel.hidden));
    if(panel.hidden)offeneFreigaben.delete(k.id);else{offeneFreigaben.add(k.id);zeigen()}};
   if(!panel.hidden)zeigen();panel.append(inhalt);
   t.append(neu('tr',{},neu('td',{text:(k.name||k.id)+' ('+k.id+')'+quelle}),neu('td',{},eig),neu('td',{},ber),neu('td',{},fr),
    neu('td',{},neu('button',{type:'button',text:text('save',"Speichern"),onclick:()=>aktion('projekt_setzen',{projekt:k.id,eigentuemer:eig.value||null,bereich:ber.value,freigabe:fr.value},text('project_saved',`Projekt ${k.id} gespeichert.`,{project:k.id}))}),knopf)),panel)}
 }
 function bereicheZeigen(){
  const t=el('za_bereiche');t.replaceChildren();
  for(const [k,b] of Object.entries(D.bereiche)){
   const name=neu('input',{value:b.name,maxLength:80,'aria-label':text('group_name_for','Name für '+k,{group:k})}),og=wahl([['','—'],...Object.entries(D.bereiche).filter(([x])=>x!==k).map(([x,e])=>[x,bereichName(x,e)])],b.obergruppe||'');
   t.append(neu('tr',{},neu('td',{text:k}),neu('td',{},name),neu('td',{},og),neu('td',{},
    neu('button',{type:'button',text:text('save',"Speichern"),onclick:()=>aktion('bereich_setzen',{kennung:k,name:name.value,obergruppe:og.value||null},text('group_saved',`Bereich ${k} gespeichert.`,{group:k}))}),
    k==='haupt'?'':neu('button',{type:'button',text:text('remove',"Entfernen"),onclick:()=>aktion('bereich_entfernen',{kennung:k},text('group_removed',`Bereich ${k} entfernt.`,{group:k}))}))))}
  const k=neu('input',{placeholder:text('group_id_example',"kennung"),maxLength:40,'aria-label':text('group_id',"Kennung")}),name=neu('input',{placeholder:text('group_name',"Name"),maxLength:80,'aria-label':text('group_name',"Name")}),og=wahl([['',text('parent_group',"— Obergruppe —")],...Object.entries(D.bereiche).map(([x,e])=>[x,bereichName(x,e)])],'');
  el('za_bereich_neu').replaceChildren(k,name,og,neu('button',{type:'button',text:text('create_group',"Bereich anlegen"),onclick:()=>aktion('bereich_setzen',{kennung:k.value.trim(),name:name.value.trim(),obergruppe:og.value||null},text('group_created',"Bereich angelegt."))}))
 }
 function legacyZeigen(){
  const box=el('za_legacy');box.replaceChildren();const sz=new Set(D.legacy.stamm_szenarien),lf=new Set(D.legacy.stamm_laeufe);
  const liste=(titel,namen,gewaehlt,art)=>neu('fieldset',{},neu('legend',{text:titel}),...[...new Set([...namen,...gewaehlt])].map(n=>neu('label',{style:'display:block'},
   neu('input',{type:'checkbox',value:n,checked:gewaehlt.has(n),disabled:art==='sz'&&n==='ist'}),' '+n+(namen.includes(n)?'':text('pending_item'," (noch nicht vorhanden)")))));
  const a=liste(text('base_scenarios',"Stamm-Szenarien"),D.legacy_szenarien,sz,'sz'),b=liste(text('base_runs',"Stamm-Läufe"),D.legacy_laeufe,lf,'lf');
  box.append(a,b,neu('button',{type:'button',text:text('save_legacy',"Legacy-Stamm speichern"),onclick:()=>aktion('legacy_setzen',{
   stamm_szenarien:[...a.querySelectorAll('input:checked')].map(c=>c.value),stamm_laeufe:[...b.querySelectorAll('input:checked')].map(c=>c.value)},text('legacy_saved',"Legacy-Stamm gespeichert."))}))
 }
 async function ansicht(login){try{await anfrage('/api/admin/ansicht',{login});open('/','_blank','noopener');ansichtZeigen(login)}catch(e){meldung(e.message,true)}}
 function ansichtZeigen(login){ansichtLogin=login;el('za_ansicht').hidden=!login;el('za_ansicht_text').textContent=login?text('viewing_as',`Die Oberfläche zeigt in diesem Browser die Sicht von ${login} (nur lesend).`,{login:login}):''}
 function zeigen(){zugaengeZeigen();projekteZeigen();bereicheZeigen();legacyZeigen()}
 async function laden(){try{D=await anfrage('/api/admin/zugaenge');
   el('zugaenge2').hidden=false;zeigen();editor()?.rollenleiste?.();const s=await anfrage('/api/admin/session');ansichtZeigen(s.ansicht_als);meldung(text('loaded',"Zugänge geladen. Jede Aktion gilt sofort."));return true}
  catch(e){el('zugaenge2').hidden=false;meldung(e.message,true);return false}}
 el('za_ansicht_ende').onclick=async()=>{await anfrage('/api/admin/ansicht',{login:null});ansichtZeigen(null)};
 el('za_passwort_ok').onclick=()=>{el('za_passwort').hidden=true;el('za_passwort_text').textContent=''};
 document.addEventListener?.('kc-sprache',()=>{
  if(D?.modell!==2)return;
  const felder=()=>[...el('zugaenge2').querySelectorAll('input,select,textarea,details')].filter(e=>!e.closest?.('#profileditor'));
  const entwurf=felder().map(e=>({value:e.value,checked:e.checked,open:e.open}));
  vorgemerkt.clear();
  zeigen();ansichtZeigen(ansichtLogin);
  for(const [i,e] of felder().entries()){
   const alt=entwurf[i];if(!alt)continue;
   if(alt.value!==undefined&&e.value!==alt.value){e.value=alt.value;if(e.tagName==='SELECT')e.onchange?.()}
   if(alt.checked!==undefined&&e.checked!==alt.checked){e.checked=alt.checked;e.onchange?.()}
   if(alt.open!==undefined)e.open=alt.open;
  }
 });
 // Rückkehr in den Reiter Nutzer: Der gemeinsame Editor zeigt wieder den gewählten Nutzer samt offener Eingaben.
 document.addEventListener?.('kc-admin-tab',e=>{if(e.detail!=='nutzer'||!auswahl)return;
  if(editorZeigenSpaeter||!editor()?.nutzerWiederherstellen?.(auswahl)){editorZeigenSpaeter=false;editorZeigen()}});
 return {laden,rollen:()=>D?.profile||[],zugaenge:()=>D?.zugaenge||[],uebernehmen,neuZeichnen:()=>{if(D)zugaengeZeigen()}};
})();
