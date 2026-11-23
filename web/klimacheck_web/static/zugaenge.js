/* Adminbereich, Zugangsmodell 2 (docs/web/de/zugaenge.md): Zugänge, Projekte, Bereiche, Legacy-Stamm.
   Startpasswörter zeigt der Server nur in der Antwort der jeweiligen Aktion; sie werden nicht gespeichert. */
'use strict';
globalThis.KCZugaenge=(()=>{
 const el=id=>document.getElementById(id);
 let D=null;
 function text(key,deutsch,params){const k='ui.access_admin.'+key,t=globalThis.KCSprache?.t(k,params);return t===undefined||t===k?deutsch:t}

 const neu=(tag,attr={},...kinder)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(attr)){if(k==='text')e.textContent=v;else if(k in e)e[k]=v;else e.setAttribute(k,v)}e.append(...kinder);return e};
 const wahl=(liste,wert)=>{const s=neu('select');for(const [v,t] of liste)s.add(new Option(t,v));s.value=wert??'';return s};
 function meldung(text,fehler=false){el('za_meldung').textContent=text;el('za_meldung').className=fehler?'fehler':'hinweis'}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.message?.text||d.detail||text('unavailable',"Zugangsverwaltung nicht erreichbar"));return d}
 async function aktion(name,daten,erfolgstext){
  const knoepfe=[...el('zugaenge2').querySelectorAll('button')];knoepfe.forEach(b=>b.disabled=true);
  try{const d=await anfrage('/api/admin/zugaenge',{aktion:name,daten,revision:D.revision});D=d;zeigen();
   if(d.startpasswort){el('za_passwort').hidden=false;el('za_passwort_text').textContent=`${daten.login}: ${d.startpasswort}`;
    const r=[...el('za_zugaenge').children].find(r=>r.dataset.login===daten.login);
    if(r){r.querySelector('.za-ausgabe').replaceChildren(neu('span',{text:text('password_label'," Passwort: ")}),neu('code',{text:d.startpasswort}));r.scrollIntoView({block:'center'})}}
   meldung(erfolgstext||text('saved','Gespeichert.'))}
  catch(e){meldung(e.message,true)}finally{knoepfe.forEach(b=>b.disabled=false)}}
 const bereichName=(k,b)=>k==='haupt'&&b?.name==='Allgemein'?text('general_group','Allgemein'):b?.name||k;
 const bereiche=()=>Object.entries(D.bereiche).map(([k,b])=>[k,bereichName(k,b)+(b.obergruppe?' ('+bereichName(b.obergruppe,D.bereiche[b.obergruppe])+')':'')]);
 const profile=()=>D.profile.map(p=>[p.id,p.id==='offen'&&p.name==='offen'?text('open_profile','offen'):p.name]);
 const eigene=z=>Object.entries(D.projekte).filter(([,p])=>p.eigentuemer===z.login).map(([s])=>s);
 // Kompakte Zeile je Zugang; Passwort und Entfernen erst nach zweitem Klick (Bestätigung in der Zeile),
 // ein neues Passwort erscheint in derselben Zeile.
 const vorgemerkt=new Set();
 function bestaetigt(schluessel,knopf,text){if(vorgemerkt.has(schluessel)){vorgemerkt.delete(schluessel);return true}
  vorgemerkt.clear();vorgemerkt.add(schluessel);knopf.textContent=text;knopf.classList.add('za-bestaetigen');return false}
 function zugaengeZeigen(){
  const t=el('za_zugaenge');t.replaceChildren();
  for(const z of [...D.zugaenge].sort((a,b)=>a.login.localeCompare(b.login))){
   const profil=wahl(profile(),z.profil),bereich=wahl(bereiche(),z.bereich);
   const beob=neu('input',{type:'checkbox',checked:!!z.beobachter,'aria-label':text('observer_account',`Beobachter ${z.login}`,{login:z.login})}),aktiv=neu('input',{type:'checkbox',checked:z.aktiv!==false,'aria-label':text('active_account',`aktiv ${z.login}`,{login:z.login})});
   const ausgabe=neu('span',{className:'za-ausgabe'});
   const b=(text,fn,titel)=>{const k=neu('button',{type:'button',text,title:titel||''});k.onclick=()=>fn(k);return k};
   const zeile=neu('tr',{},
    neu('td',{title:'Alias: '+(z.alias||z.login)},neu('strong',{text:z.login})),
    neu('td',{},profil),neu('td',{},bereich),
    neu('td',{className:'za-mitte'},beob),neu('td',{className:'za-mitte'},aktiv),
    neu('td',{text:eigene(z).join(', ')||'–'}),
    neu('td',{className:'za-aktionen'},
     b(text('save',"Speichern"),()=>aktion('zugang_aendern',{login:z.login,profil:profil.value,bereich:bereich.value,beobachter:beob.checked,aktiv:aktiv.checked},text('account_saved',`Zugang ${z.login} gespeichert.`,{login:z.login}))),
     b(text('new_password',"Passwort neu"),k=>{if(bestaetigt('pw:'+z.login,k,text('confirm_password',`Wirklich für ${z.login}?`,{login:z.login})))aktion('passwort_neu',{login:z.login},text('password_reset',`Neues Passwort für ${z.login}; bisherige Sitzungen sind beendet.`,{login:z.login}))},
       text('new_password_hint',"Setzt ein neues Zufallspasswort; das bisherige gilt danach nicht mehr")),
     b(text('view_as',"Ansicht als"),()=>ansicht(z.login),text('view_as_hint',"Oberfläche in diesem Browser wie dieser Zugang sehen (nur lesend)")),
     b(text('remove',"Entfernen"),k=>{if(bestaetigt('rm:'+z.login,k,text('confirm_remove',`${z.login} wirklich entfernen?`,{login:z.login})))aktion('zugang_entfernen',{login:z.login},text('removed',`Zugang ${z.login} entfernt.`,{login:z.login}))}),
     ausgabe));
   zeile.dataset.login=z.login;t.append(zeile)
  }
  const login=neu('input',{placeholder:text('login_example',"neuer Login, z. B. eschick"),maxLength:40,size:22,'aria-label':text('login',"Login")}),profil=wahl(profile(),D.profile[0]?.id),bereich=wahl(bereiche(),'haupt'),beob=neu('input',{type:'checkbox','aria-label':text('observer',"Beobachter")});
  el('za_neu').replaceChildren(login,profil,bereich,neu('label',{},beob,' '+text('observer','Beobachter')),
   neu('button',{type:'button',text:text('create',"Zugang anlegen"),onclick:()=>aktion('zugang_anlegen',{login:login.value.trim(),profil:profil.value,bereich:bereich.value,beobachter:beob.checked},text('created',"Zugang angelegt."))}));
  const quelle=wahl(D.zugaenge.map(z=>[z.login,z.login]).sort(),''),klon=neu('input',{placeholder:text('clone_login',"neuer Login"),maxLength:40,size:16,'aria-label':text('clone_label',"Login des Klons")});
  el('za_klon').replaceChildren(neu('span',{text:text('clone_hint',"Klonen (Profil, Bereich, Beobachter; kein Eigentum): ")}),quelle,neu('span',{text:text('as'," als ")}),klon,
   neu('button',{type:'button',text:text('clone',"Klonen"),onclick:()=>aktion('zugang_klonen',{quelle:quelle.value,login:klon.value.trim()},text('cloned',`Klon ${klon.value.trim()} von ${quelle.value} angelegt.`,{login:klon.value.trim(),source:quelle.value}))}));
 }
 function projekteZeigen(){
  const t=el('za_projekte');t.replaceChildren();const logins=[['',text('admin_only',"— nur Admin —")],...D.zugaenge.map(z=>[z.login,z.login])];
  for(const k of D.katalog){const p=D.projekte[k.id]||{eigentuemer:null,bereich:'haupt',freigabe:'keine'};
   if(k.id===D.legacy.projekt){t.append(neu('tr',{},neu('td',{text:(k.name||k.id)+' ('+k.id+')'}),neu('td',{colSpan:4,text:text('legacy_visible',"Legacy: für alle sichtbar, Stamm unten")})));continue}
   const eig=wahl(logins,p.eigentuemer||''),ber=wahl(bereiche(),p.bereich||'haupt'),fr=wahl([['keine',text('access_none',"keine")],['bereich',text('access_group',"Bereich")],['alle',text('access_all',"alle")]],p.freigabe||'keine');
   const quelle=p.kopie_von?' · '+text('copied_from','Kopie von '+p.kopie_von,{project:p.kopie_von}):'';
   t.append(neu('tr',{},neu('td',{text:(k.name||k.id)+' ('+k.id+')'+quelle}),neu('td',{},eig),neu('td',{},ber),neu('td',{},fr),
    neu('td',{},neu('button',{type:'button',text:text('save',"Speichern"),onclick:()=>aktion('projekt_setzen',{projekt:k.id,eigentuemer:eig.value||null,bereich:ber.value,freigabe:fr.value},text('project_saved',`Projekt ${k.id} gespeichert.`,{project:k.id}))}))))}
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
 function ansichtZeigen(login){el('za_ansicht').hidden=!login;el('za_ansicht_text').textContent=login?text('viewing_as',`Die Oberfläche zeigt in diesem Browser die Sicht von ${login} (nur lesend).`,{login:login}):''}
 function zeigen(){zugaengeZeigen();projekteZeigen();bereicheZeigen();legacyZeigen()}
 async function laden(){try{D=await anfrage('/api/admin/zugaenge');if(D.modell!==2)return false;
   el('zugaenge2').hidden=false;zeigen();const s=await anfrage('/api/admin/session');ansichtZeigen(s.ansicht_als);meldung(text('loaded',"Zugänge geladen. Jede Aktion gilt sofort."));return true}
  catch(e){el('zugaenge2').hidden=false;meldung(e.message,true);return false}}
 el('za_ansicht_ende').onclick=async()=>{await anfrage('/api/admin/ansicht',{login:null});ansichtZeigen(null)};
 el('za_passwort_ok').onclick=()=>{el('za_passwort').hidden=true;el('za_passwort_text').textContent=''};
 return {laden};
})();
