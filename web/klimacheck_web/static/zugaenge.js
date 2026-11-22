/* Adminbereich, Zugangsmodell 2 (docs/web/zugaenge.md): Zugänge, Projekte, Bereiche, Legacy-Stamm.
   Startpasswörter zeigt der Server nur in der Antwort der jeweiligen Aktion; sie werden nicht gespeichert. */
'use strict';
globalThis.KCZugaenge=(()=>{
 const el=id=>document.getElementById(id);
 let D=null;
 const neu=(tag,attr={},...kinder)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(attr)){if(k==='text')e.textContent=v;else if(k in e)e[k]=v;else e.setAttribute(k,v)}e.append(...kinder);return e};
 const wahl=(liste,wert)=>{const s=neu('select');for(const [v,t] of liste)s.add(new Option(t,v));s.value=wert??'';return s};
 function meldung(text,fehler=false){el('za_meldung').textContent=text;el('za_meldung').className=fehler?'fehler':'hinweis'}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.detail||'Zugangsverwaltung nicht erreichbar');return d}
 async function aktion(name,daten,text){
  const knoepfe=[...el('zugaenge2').querySelectorAll('button')];knoepfe.forEach(b=>b.disabled=true);
  try{const d=await anfrage('/api/admin/zugaenge',{aktion:name,daten,revision:D.revision});D=d;zeigen();
   if(d.startpasswort){el('za_passwort').hidden=false;el('za_passwort_text').textContent=`${daten.login}: ${d.startpasswort}`;
    const r=[...el('za_zugaenge').children].find(r=>r.dataset.login===daten.login);
    if(r){r.querySelector('.za-ausgabe').replaceChildren(neu('span',{text:' Passwort: '}),neu('code',{text:d.startpasswort}));r.scrollIntoView({block:'center'})}}
   meldung(text||'Gespeichert.')}
  catch(e){meldung(e.message,true)}finally{knoepfe.forEach(b=>b.disabled=false)}}
 const bereiche=()=>Object.entries(D.bereiche).map(([k,b])=>[k,b.name+(b.obergruppe?' ('+(D.bereiche[b.obergruppe]?.name||b.obergruppe)+')':'')]);
 const profile=()=>D.profile.map(p=>[p.id,p.name]);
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
   const beob=neu('input',{type:'checkbox',checked:!!z.beobachter,'aria-label':'Beobachter '+z.login}),aktiv=neu('input',{type:'checkbox',checked:z.aktiv!==false,'aria-label':'aktiv '+z.login});
   const ausgabe=neu('span',{className:'za-ausgabe'});
   const b=(text,fn,titel)=>{const k=neu('button',{type:'button',text,title:titel||''});k.onclick=()=>fn(k);return k};
   const zeile=neu('tr',{},
    neu('td',{title:'Alias: '+(z.alias||z.login)},neu('strong',{text:z.login})),
    neu('td',{},profil),neu('td',{},bereich),
    neu('td',{className:'za-mitte'},beob),neu('td',{className:'za-mitte'},aktiv),
    neu('td',{text:eigene(z).join(', ')||'–'}),
    neu('td',{className:'za-aktionen'},
     b('Speichern',()=>aktion('zugang_aendern',{login:z.login,profil:profil.value,bereich:bereich.value,beobachter:beob.checked,aktiv:aktiv.checked},`Zugang ${z.login} gespeichert.`)),
     b('Passwort neu',k=>{if(bestaetigt('pw:'+z.login,k,`Wirklich für ${z.login}?`))aktion('passwort_neu',{login:z.login},`Neues Passwort für ${z.login}; bisherige Sitzungen sind beendet.`)},
       'Setzt ein neues Zufallspasswort; das bisherige gilt danach nicht mehr'),
     b('Ansicht als',()=>ansicht(z.login),'Oberfläche in diesem Browser wie dieser Zugang sehen (nur lesend)'),
     b('Entfernen',k=>{if(bestaetigt('rm:'+z.login,k,`${z.login} wirklich entfernen?`))aktion('zugang_entfernen',{login:z.login},`Zugang ${z.login} entfernt.`)}),
     ausgabe));
   zeile.dataset.login=z.login;t.append(zeile)
  }
  const login=neu('input',{placeholder:'neuer Login, z. B. eschick',maxLength:40,size:22,'aria-label':'Login'}),profil=wahl(profile(),D.profile[0]?.id),bereich=wahl(bereiche(),'haupt'),beob=neu('input',{type:'checkbox','aria-label':'Beobachter'});
  el('za_neu').replaceChildren(login,profil,bereich,neu('label',{},beob,' Beobachter'),
   neu('button',{type:'button',text:'Zugang anlegen',onclick:()=>aktion('zugang_anlegen',{login:login.value.trim(),profil:profil.value,bereich:bereich.value,beobachter:beob.checked},'Zugang angelegt.')}));
  const quelle=wahl(D.zugaenge.map(z=>[z.login,z.login]).sort(),''),klon=neu('input',{placeholder:'neuer Login',maxLength:40,size:16,'aria-label':'Login des Klons'});
  el('za_klon').replaceChildren(neu('span',{text:'Klonen (Profil, Bereich, Beobachter; kein Eigentum): '}),quelle,neu('span',{text:' als '}),klon,
   neu('button',{type:'button',text:'Klonen',onclick:()=>aktion('zugang_klonen',{quelle:quelle.value,login:klon.value.trim()},`Klon ${klon.value.trim()} von ${quelle.value} angelegt.`)}));
 }
 function projekteZeigen(){
  const t=el('za_projekte');t.replaceChildren();const logins=[['','— nur Admin —'],...D.zugaenge.map(z=>[z.login,z.login])];
  for(const k of D.katalog){const p=D.projekte[k.id]||{eigentuemer:null,bereich:'haupt',freigabe:'keine'};
   if(k.id===D.legacy.projekt){t.append(neu('tr',{},neu('td',{text:(k.name||k.id)+' ('+k.id+')'}),neu('td',{colSpan:4,text:'Legacy: für alle sichtbar, Stamm unten'})));continue}
   const eig=wahl(logins,p.eigentuemer||''),ber=wahl(bereiche(),p.bereich||'haupt'),fr=wahl([['keine','keine'],['bereich','Bereich'],['alle','alle']],p.freigabe||'keine');
   t.append(neu('tr',{},neu('td',{text:(k.name||k.id)+' ('+k.id+')'+(p.kopie_von?' · Kopie von '+p.kopie_von:'')}),neu('td',{},eig),neu('td',{},ber),neu('td',{},fr),
    neu('td',{},neu('button',{type:'button',text:'Speichern',onclick:()=>aktion('projekt_setzen',{projekt:k.id,eigentuemer:eig.value||null,bereich:ber.value,freigabe:fr.value},`Projekt ${k.id} gespeichert.`)}))))}
 }
 function bereicheZeigen(){
  const t=el('za_bereiche');t.replaceChildren();
  for(const [k,b] of Object.entries(D.bereiche)){
   const name=neu('input',{value:b.name,maxLength:80,'aria-label':'Name '+k}),og=wahl([['','—'],...Object.entries(D.bereiche).filter(([x])=>x!==k).map(([x,e])=>[x,e.name])],b.obergruppe||'');
   t.append(neu('tr',{},neu('td',{text:k}),neu('td',{},name),neu('td',{},og),neu('td',{},
    neu('button',{type:'button',text:'Speichern',onclick:()=>aktion('bereich_setzen',{kennung:k,name:name.value,obergruppe:og.value||null},`Bereich ${k} gespeichert.`)}),
    k==='haupt'?'':neu('button',{type:'button',text:'Entfernen',onclick:()=>aktion('bereich_entfernen',{kennung:k},`Bereich ${k} entfernt.`)}))))}
  const k=neu('input',{placeholder:'kennung',maxLength:40,'aria-label':'Kennung'}),name=neu('input',{placeholder:'Name',maxLength:80,'aria-label':'Name'}),og=wahl([['','— Obergruppe —'],...Object.entries(D.bereiche).map(([x,e])=>[x,e.name])],'');
  el('za_bereich_neu').replaceChildren(k,name,og,neu('button',{type:'button',text:'Bereich anlegen',onclick:()=>aktion('bereich_setzen',{kennung:k.value.trim(),name:name.value.trim(),obergruppe:og.value||null},'Bereich angelegt.')}))
 }
 function legacyZeigen(){
  const box=el('za_legacy');box.replaceChildren();const sz=new Set(D.legacy.stamm_szenarien),lf=new Set(D.legacy.stamm_laeufe);
  const liste=(titel,namen,gewaehlt,art)=>neu('fieldset',{},neu('legend',{text:titel}),...[...new Set([...namen,...gewaehlt])].map(n=>neu('label',{style:'display:block'},
   neu('input',{type:'checkbox',value:n,checked:gewaehlt.has(n),disabled:art==='sz'&&n==='ist'}),' '+n+(namen.includes(n)?'':' (noch nicht vorhanden)'))));
  const a=liste('Stamm-Szenarien',D.legacy_szenarien,sz,'sz'),b=liste('Stamm-Läufe',D.legacy_laeufe,lf,'lf');
  box.append(a,b,neu('button',{type:'button',text:'Legacy-Stamm speichern',onclick:()=>aktion('legacy_setzen',{
   stamm_szenarien:[...a.querySelectorAll('input:checked')].map(c=>c.value),stamm_laeufe:[...b.querySelectorAll('input:checked')].map(c=>c.value)},'Legacy-Stamm gespeichert.')}))
 }
 async function ansicht(login){try{await anfrage('/api/admin/ansicht',{login});open('/','_blank','noopener');ansichtZeigen(login)}catch(e){meldung(e.message,true)}}
 function ansichtZeigen(login){el('za_ansicht').hidden=!login;el('za_ansicht_text').textContent=login?`Die Oberfläche zeigt in diesem Browser die Sicht von ${login} (nur lesend).`:''}
 function zeigen(){zugaengeZeigen();projekteZeigen();bereicheZeigen();legacyZeigen()}
 async function laden(){try{D=await anfrage('/api/admin/zugaenge');if(D.modell!==2)return false;
   el('zugaenge2').hidden=false;zeigen();const s=await anfrage('/api/admin/session');ansichtZeigen(s.ansicht_als);meldung((globalThis.kcD??String)('Zugänge geladen. Jede Aktion gilt sofort.'));return true}
  catch(e){el('zugaenge2').hidden=false;meldung(e.message,true);return false}}
 el('za_ansicht_ende').onclick=async()=>{await anfrage('/api/admin/ansicht',{login:null});ansichtZeigen(null)};
 el('za_passwort_ok').onclick=()=>{el('za_passwort').hidden=true;el('za_passwort_text').textContent=''};
 return {laden};
})();
