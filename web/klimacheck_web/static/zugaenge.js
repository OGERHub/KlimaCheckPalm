/* Adminbereich, Zugangsmodell 3 (docs/web/de/zugaenge.md): Nutzer mit Rolle und Abweichungen (Reiter Nutzer), Projekte mit
   Projektleitung, Mitgliedern und Teilen (Reiter Projekte).
   Startpasswörter zeigt der Server nur in der Antwort der jeweiligen Aktion; sie werden nicht gespeichert. */
'use strict';
globalThis.KCZugaenge=(()=>{
 const el=id=>document.getElementById(id);
 let D=null,ansichtLogin=null;
 function text(key,deutsch,params){const k='ui.access_admin.'+key,t=globalThis.KCSprache?.t(k,params);return t===undefined||t===k?deutsch:t}

 const neu=(tag,attr={},...kinder)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(attr)){if(k==='text')e.textContent=v;else if(k in e)e[k]=v;else e.setAttribute(k,v)}e.append(...kinder);return e};
 // i-Knopf der Adminseite: data-erkl nennt den Text (ui.access_admin.<data-erkl>), er steht eingeklappt hinter dem Knopf.
 const iKnopf=(attr,deutsch)=>{const erkl=neu('span',{className:'za-erkl',hidden:true,text:text(attr['data-erkl'],deutsch)});
  const knopf=neu('button',{type:'button',className:'ibtn',text:'i',title:text('explain','Erklärung'),'aria-expanded':'false',...attr});
  knopf.onclick=()=>{erkl.hidden=!erkl.hidden;knopf.setAttribute('aria-expanded',String(!erkl.hidden))};return [knopf,erkl]};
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
 function meldung(text,fehler=false){for(const id of ['za_meldung','pv_meldung']){const m=el(id);if(m){m.textContent=text;m.className=fehler?'fehler':'hinweis'}}}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.message?.text||d.detail||text('unavailable',"Zugangsverwaltung nicht erreichbar"));return d}
 async function aktion(name,daten,erfolgstext,editorNeu=false){
  const knoepfe=[...el('zugaenge2').querySelectorAll('button'),...(el('projektverwaltung')?.querySelectorAll('button')||[])];knoepfe.forEach(b=>b.disabled=true);
  try{const d=await anfrage('/api/admin/zugaenge',{aktion:name,daten,revision:D.revision});D=d;zeigen();
   el('za_passwort').hidden=true;el('za_passwort_text').textContent='';
   if(d.startpasswort){el('za_passwort').hidden=false;el('za_passwort_text').textContent=`${daten.login}: ${d.startpasswort}`;
    if(ausgabe&&auswahl===daten.login)ausgabe.replaceChildren(neu('span',{text:text('password_label'," Passwort: ")}),neu('code',{text:d.startpasswort}))}
   if(editorNeu)editorZeigen();
   editor()?.rollenleiste?.();
   meldung(erfolgstext||text('saved','Gespeichert.'))}
  catch(e){meldung(e.message,true)}finally{knoepfe.forEach(b=>b.disabled=false)}}
 // Rollen als „Titel (Kennung)“; gespeichert wird immer die Kennung (Schritt 2, Regressionstest KAM-Liebig).
 const rollenname=id=>{const r=D.profile.find(p=>p.id===id);return r?`${r.titel} (${r.id})`:id};
 const profile=()=>D.profile.map(p=>[p.id,rollenname(p.id)]);
 const projektname=sid=>{const k=D.katalog.find(e=>e.id===sid);return k?`${k.name||sid} (${sid})`:sid};
 // „Mitglied in“: Projekte, in denen der Zugang Mitglied ist; die Leitung ist gekennzeichnet.
 const mitgliedIn=z=>Object.entries(D.projekte).filter(([,p])=>p.mitglieder.includes(z.login))
  .map(([sid,p])=>projektname(sid)+(p.projektleitung===z.login?' · '+text('lead_short','Leitung'):''));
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
  const login=neu('input',{placeholder:text('login_example',"neuer Login, z. B. mmuster"),maxLength:40,size:22,'aria-label':text('login',"Login")}),profil=wahl(profile(),D.profile[0]?.id);
  profil.setAttribute('aria-label',text('role','Rolle'));
  const gast=neu('input',{type:'checkbox'});
  const passwort=passwortEingabe();
  el('za_neu').replaceChildren(login,profil,
   neu('label',{},gast,' '+text('guest','Gast (nur lesen)')),...passwort.felder,
   neu('button',{type:'button',text:text('create',"Zugang anlegen"),onclick:()=>{
    const daten=passwort.daten();
    if(daten)return aktion('zugang_anlegen',{...daten,
     login:login.value.trim(),nutzervorlage:profil.value,gast:gast.checked},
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
  const rolle=wahl(profile(),z.nutzervorlage);
  rolle.setAttribute('aria-label',text('role','Rolle'));
  const alias=neu('input',{value:z.alias||z.login,maxLength:60,size:18,'aria-label':text('alias','Alias')});
  const gast=neu('input',{type:'checkbox',checked:!!z.gast,'aria-label':text('guest_account',`Gast ${z.login}`,{login:z.login})}),aktiv=neu('input',{type:'checkbox',checked:z.aktiv!==false,'aria-label':text('active_account',`aktiv ${z.login}`,{login:z.login})});
  const experte=neu('input',{type:'checkbox',checked:z.abweichungen?.rechte?.palm_bearbeiten===true,'aria-label':text('palm_expert_account',`PALM-Expertenmodus für ${z.login}`,{login:z.login})}),experteHilfe=iKnopf({'data-erkl':'palm_expert_info'},'Dieser Zugang darf RANS rechnen und PALM-Werte direkt ändern. Das geht nur mit freigegebener Forschung. Falsche Werte können Läufe abbrechen lassen.');
  // Forschung freigeben (Teil 4a-C Punkt 6): setzt am Zugang die höchste Stufe Forschung und freie Rechenwerte und nimmt
  // sie ebenso zurück (zugaenge.forschung_setzen). Hat die Rolle schon Forschung, ist das Häkchen gesetzt und gesperrt.
  const abwAblauf=z.abweichungen?.profil?.darstellung?.ablauf;
  const forschung=neu('input',{type:'checkbox',checked:['wissenschaft','wahl'].includes(abwAblauf),'aria-label':text('research_account',`Forschung freigeben für ${z.login}`,{login:z.login})}),forschungHilfe=iKnopf({'data-erkl':'research_info'},'Dieser Zugang darf auch LES rechnen und alle Recheneinstellungen ändern. Eine LES belegt den Rechner oft viele Stunden. Nimmst du die Freigabe zurück, bleiben vorhandene Ergebnisse sichtbar.');
  const rolleForschung=()=>D.profile.find(p=>p.id===rolle.value)?.stufe==='forschung';
  const forschungSetzen=()=>{const fest=rolleForschung();forschung.disabled=fest;if(fest)forschung.checked=true;
   else if(!['wissenschaft','wahl'].includes(abwAblauf)&&forschung.dataset.geaendert!=='1')forschung.checked=false;
   forschung.title=fest?text('research_role','Die Rolle hat bereits die Stufe Forschung'):''};
  forschung.onchange=()=>{forschung.dataset.geaendert='1';experteSetzen()};
  // Expertenmodus: nur der Admin vergibt ihn, nur in Rollen mit Expertenmodus und nur mit Forschung (4a-C C3).
  const experteSetzen=()=>{const erlaubt=!!D.profile.find(p=>p.id===rolle.value)?.expertenmodus&&forschung.checked;experte.disabled=!erlaubt;
   if(!erlaubt)experte.checked=false;experte.title=erlaubt?'':text('expert_research_only','Nur in Rollen mit Expertenmodus und mit Forschung')};
  forschungSetzen();experteSetzen();
  rolle.onchange=()=>{forschungSetzen();experteSetzen();editor()?.nutzerRolle?.(rolle.value)};
  // Startprojekt: eine Wahl unter den Mitglieds- und geteilten Projekten (ohne „Automatisch“).
  const startliste=(D.startauswahl?.[z.login]||[]);
  const start=neu('select',{'aria-label':text('start_project','Startprojekt'),disabled:!startliste.length});
  start.replaceChildren(...(startliste.length?startliste.map(sid=>new Option(projektname(sid),sid)):[new Option(text('no_projects','– kein Projekt –'),'')]));
  start.value=startliste.includes(z.startprojekt)?z.startprojekt:(startliste[0]||'');
  const mitglied=mitgliedIn(z);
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
   const daten={login:z.login,nutzervorlage:rolle.value,aktiv:aktiv.checked,gast:gast.checked,startprojekt:start.value||null,
    rechte:{...(abw?.rechte||{}),palm_bearbeiten:experte.checked}};
   if(abw)daten.profil=abw.profil;
   // nur, wenn das Häkchen bedient wurde (creu 26.12.2026); nach profil: setzt oder nimmt die Forschungsfelder
   if(!forschung.disabled&&forschung.dataset.geaendert==='1')daten.forschung=forschung.checked;
   if(alias.value.trim()!==(z.alias||z.login))daten.alias=alias.value.trim();
   return aktion('zugang_aendern',daten,text('account_saved',`Zugang ${z.login} gespeichert.`,{login:z.login}),true);
  };
  el('nutzer_speichern').onclick=()=>speichern();
  box.append(
   neu('h4',{text:text('user_heading',`Nutzer ${z.login}`,{login:z.login})}),
   neu('div',{className:'za-zeile'},feld(text('role','Rolle'),rolle),feld(text('alias','Alias'),alias),feld(text('start_project','Startprojekt'),start)),
   neu('div',{className:'za-zeile'},neu('span',{className:'za-mitglied-in',text:text('member_of','Mitglied in: {projects}',{projects:mitglied.join(', ')||'–'})})),
   neu('div',{className:'za-zeile'},neu('label',{},gast,' '+text('guest','Gast (nur lesen)')),neu('label',{},aktiv,' '+text('active','aktiv')),
    neu('span',{className:'za-mit-hilfe'},neu('label',{},forschung,' '+text('research','Forschung freigeben')),...forschungHilfe),
    neu('span',{className:'za-mit-hilfe'},neu('label',{},experte,' '+text('palm_expert','PALM-Expertenmodus')),...experteHilfe)),
   neu('div',{className:'za-zeile za-aktionen'},
    b(text('save_user',"Nutzer speichern"),speichern),passwortwechsel,
    b(text('view_as',"Ansicht als"),()=>ansicht(z.login),text('view_as_hint',"Oberfläche in diesem Browser wie dieser Zugang sehen (nur lesend)")),
    b(text('remove',"Entfernen"),k=>{if(bestaetigt('rm:'+z.login,k,text('confirm_remove',`${z.login} wirklich entfernen?`,{login:z.login})))aktion('zugang_entfernen',{login:z.login},text('removed',`Zugang ${z.login} entfernt.`,{login:z.login}))}),
    ausgabe));
 }
 // ---------------------------------------------------------------- Reiter Projekte (Mitgliedschaft)
 let projektwahl=null;
 const istText=p=>{const b=p?.ist_bestaetigt;return b?`${b.datum||''}${b.sha?' · '+String(b.sha).slice(0,4)+'…':''}`:'–'};
 const projektliste=()=>{const ids=D.katalog.map(k=>k.id);return [...ids,...Object.keys(D.projekte).filter(s=>!ids.includes(s)).sort()]};
 function projekteZeigen(){
  const t=el('pv_projekte');if(!t)return;t.replaceChildren();
  const liste=projektliste();
  if(projektwahl&&!liste.includes(projektwahl))projektwahl=null;
  for(const sid of liste){
   const p=D.projekte[sid],k=D.katalog.find(e=>e.id===sid);
   const knopf=neu('button',{type:'button',text:projektname(sid),'aria-pressed':String(sid===projektwahl),
    title:text('select_project',`Projekt ${sid} bearbeiten`,{project:sid})});
   knopf.onclick=()=>{projektwahl=sid;projekteZeigen()};
   const zeile=neu('tr',{className:sid===projektwahl?'gewaehlt':''},
    neu('td',{},knopf,k?'':neu('small',{text:' '+text('not_in_catalog','(kein Katalogprojekt)')})),
    neu('td',{text:p?.projektleitung||text('admin_only','— nur Admin —')}),
    neu('td',{className:'za-mitte',text:String(p?.mitglieder.length||0)}),
    neu('td',{className:'za-mitte',text:String(k?.szenarien.filter(n=>n!=='ist').length??0)}),
    neu('td',{text:istText(p)}));
   zeile.dataset.projekt=sid;t.append(zeile);
  }
  projektZeigen();
 }
 function projektZeigen(){
  const box=el('pv_bearbeiten');if(!box)return;box.replaceChildren();box.hidden=!projektwahl;
  if(!projektwahl)return;
  const sid=projektwahl,p=D.projekte[sid]||{titel:'',projektleitung:null,mitglieder:[],geteilt_mit:[],variantenauswahl:{}};
  const k=D.katalog.find(e=>e.id===sid);
  const konto=l=>D.zugaenge.find(z=>z.login===l);
  const titel=neu('input',{value:p.titel||k?.name||'',maxLength:100,size:30,'aria-label':text('project_title','Titel')});
  const leitung=wahl([['',text('admin_only','— nur Admin —')],...D.zugaenge.filter(z=>!z.gast||z.login===p.projektleitung)
   .sort((a,b)=>a.login.localeCompare(b.login)).map(z=>[z.login,z.login])],p.projektleitung||'');
  leitung.setAttribute('aria-label',text('project_lead','Projektleitung'));
  // Mitglieder: Nutzer, Rolle, entfernen; die Leitung bleibt Mitglied.
  const auswahlText=l=>{const a=p.variantenauswahl?.[l];if(!a)return text('variants_all','alle Varianten');
   return text('variants_selection','{visible}; bearbeitbar: {editable}',{visible:a.sichtbar.join(', ')||'–',editable:a.bearbeitbar.join(', ')||'–'})};
  const zeilen=p.mitglieder.slice().sort().map(l=>{const z=konto(l);
   const weg=neu('button',{type:'button',text:'×',title:text('remove_member',`${l} aus dem Projekt entfernen`,{login:l}),
    'aria-label':text('remove_member',`${l} aus dem Projekt entfernen`,{login:l}),disabled:l===p.projektleitung});
   weg.onclick=()=>aktion('mitglied_entfernen',{projekt:sid,login:l},text('member_removed',`${l} ist nicht mehr Mitglied von ${sid}.`,{login:l,project:sid}));
   const tr=neu('tr',{},neu('td',{text:l+(l===p.projektleitung?' · '+text('lead_short','Leitung'):'')+(z?.gast?' · '+text('guest_short','Gast'):'')}),
    neu('td',{text:z?rollenname(z.nutzervorlage):'–'}),neu('td',{className:'hint',text:l===p.projektleitung?text('variants_all','alle Varianten'):auswahlText(l)}),neu('td',{},weg));
   tr.dataset.mitglied=l;return tr});
  const kandidaten=D.zugaenge.filter(z=>!p.mitglieder.includes(z.login)).sort((a,b)=>a.login.localeCompare(b.login));
  const neuesMitglied=wahl([['',text('add_member_choose','+ Mitglied …')],...kandidaten.map(z=>[z.login,z.login+(z.gast?' · '+text('guest_short','Gast'):'')])],'');
  neuesMitglied.setAttribute('aria-label',text('add_member','Mitglied hinzufügen'));
  neuesMitglied.onchange=()=>{if(neuesMitglied.value)aktion('mitglied_hinzufuegen',{projekt:sid,login:neuesMitglied.value},
   text('member_added',`${neuesMitglied.value} ist Mitglied von ${sid}.`,{login:neuesMitglied.value,project:sid}))};
  // Teilen: niemand, alle (ohne Gäste) oder eine Auswahl von Zugängen; Geteilte sehen nur das Ist.
  const g=p.geteilt_mit;
  const teilen=wahl([['keine',text('share_none','niemand')],['alle',text('share_all','alle (ohne Gäste)')],['auswahl',text('share_selection','Auswahl')]],
   g==='alle'?'alle':g?.length?'auswahl':'keine');
  teilen.setAttribute('aria-label',text('share','Teilen'));
  const teilListe=neu('div',{className:'za-zeile'});
  const teilKandidaten=D.zugaenge.filter(z=>!p.mitglieder.includes(z.login)).sort((a,b)=>a.login.localeCompare(b.login));
  const haken=teilKandidaten.map(z=>{const c=neu('input',{type:'checkbox',value:z.login,checked:Array.isArray(g)&&g.includes(z.login)});
   return {c,label:neu('label',{},c,' '+z.login)}});
  teilListe.append(...haken.map(h=>h.label));
  const teilenZeigen=()=>{teilListe.hidden=teilen.value!=='auswahl'};teilen.onchange=teilenZeigen;teilenZeigen();
  // Stände: nur Anzeige (Bearbeitung in Schritt 4).
  const staende=D.staende?.[sid]||[];
  const kinder=new Map();for(const v of staende){const vater=v.name==='ist'?null:(staende.some(x=>x.name===v.kopie_von)?v.kopie_von:'ist');
   if(!kinder.has(vater))kinder.set(vater,[]);kinder.get(vater).push(v)}
  const baum=(vater,tiefe)=>(kinder.get(vater)||[]).flatMap(v=>[neu('li',{style:`margin-left:${tiefe*1.2}em`,
   text:(tiefe?'↳ ':'')+v.name+(v.ersteller?' · '+v.ersteller:'')}),...baum(v.name,tiefe+1)]);
  // Höchsthöhen für Bäume und Gebäude (creu 26.12.2026): fehlt der Wert, gilt 30 m; eingeklappt
  const hoehe=(k,wert)=>neu('input',{type:'number',min:1,max:300,step:0.5,value:p.hoehen_max?.[k]??30,size:6,'aria-label':wert}),hoehenHilfe=iKnopf({'data-erkl':'heights_hint'},'Gilt für Mitglieder in Einfach und Unterricht und für Zugänge mit höchster Stufe Einfach. Vorhandenes bleibt.');
  const hBaum=hoehe('baum',text('height_tree','Bäume höchstens (m)')),hGeb=hoehe('gebaeude',text('height_building','Gebäude höchstens (m)'));
  const hoehenBox=neu('details',{},neu('summary',{text:text('heights','Höchste Höhen')}),
   neu('div',{className:'za-zeile'},neu('label',{},neu('span',{text:text('height_tree','Bäume höchstens (m)')+' '}),hBaum),
    neu('label',{},neu('span',{text:text('height_building','Gebäude höchstens (m)')+' '}),hGeb),...hoehenHilfe));
  const istZeile=neu('p',{},neu('b',{text:text('state_ist','Ist')}),' · '+(p.ist_bestaetigt?text('confirmed','bestätigt {date}',{date:istText(p)}):text('not_confirmed','nicht bestätigt')));
  const speichern=neu('button',{type:'button',className:'haupt',text:text('save','Speichern'),onclick:()=>{
   const geteilt=teilen.value==='alle'?'alle':teilen.value==='auswahl'?haken.filter(h=>h.c.checked).map(h=>h.c.value):[];
   if(![hBaum,hGeb].every(f=>f.reportValidity?.()!==false))return;
   aktion('projekt_setzen',{projekt:sid,titel:titel.value.trim(),projektleitung:leitung.value||null,geteilt_mit:geteilt,
    hoehen_max:{baum:Number(hBaum.value),gebaeude:Number(hGeb.value)}},
    text('project_saved',`Projekt ${sid} gespeichert.`,{project:sid}))}});
  box.append(neu('h3',{text:text('edit_project','Projekt bearbeiten: {project}',{project:projektname(sid)})}),
   neu('div',{className:'za-zeile'},neu('label',{},neu('span',{text:text('project_title','Titel')+' '}),titel),
    neu('label',{},neu('span',{text:text('project_lead','Projektleitung')+' '}),leitung)),hoehenBox,
   neu('h4',{text:text('members','Mitglieder')}),
   neu('div',{className:'za-zeile'},neuesMitglied),
   neu('table',{id:'pv_mitglieder'},neu('thead',{},neu('tr',{},...[text('user','Nutzer'),text('role','Rolle'),text('variants_transition','Varianten (Übergang)'),''].map(x=>neu('th',{scope:'col',text:x})))),
    neu('tbody',{},...zeilen)),
   neu('h4',{text:text('share','Teilen')}),
   neu('p',{className:'hinweis',text:text('share_hint','Geteilte sind keine Mitglieder: Sie sehen nur das Ist und können es als eigenes Projekt kopieren.')}),
   neu('div',{className:'za-zeile'},teilen),teilListe,
   neu('h4',{text:text('states','Stände (nur Anzeige; Bearbeitung in Schritt 4)')}),istZeile,
   neu('ul',{className:'pv-baum'},...baum(null,0)),
   neu('div',{className:'za-zeile za-aktionen'},speichern));
 }
 // Dialog „+ Neues Projekt …“: Titel, Kennung, Kürzel, Ist-Quelle, Projektleitung.
 function neuesProjektDialog(){
  const d=el('pv_dialog');if(!d)return;
  const quelle=el('pv_neu_quelle'),leitung=el('pv_neu_leitung');
  quelle.replaceChildren(...D.katalog.map(k=>new Option(projektname(k.id),k.id)));
  leitung.replaceChildren(new Option(text('admin_only','— nur Admin —'),''),...D.zugaenge.filter(z=>!z.gast).map(z=>new Option(z.login,z.login)));
  el('pv_neu_titel').value='';el('pv_neu_kennung').value='';el('pv_neu_kuerzel')&&(el('pv_neu_kuerzel').value='');el('pv_dialog_fehler').textContent='';
  d.showModal?.();d.open=true;
 }
 async function neuesProjektAnlegen(){
  const kennung=el('pv_neu_kennung').value.trim(),titel=el('pv_neu_titel').value.trim(),fehler=el('pv_dialog_fehler');
  // höchstens 24 Zeichen wie beim Server (speicher.NAME; vorher hier 40, der Server lehnte ab 25 ab)
  if(!/^[a-z0-9_]{1,24}$/.test(kennung)){fehler.textContent=text('project_id_rule','Kennung: a–z, 0–9, _ (höchstens 24 Zeichen)');return}
  if(!titel){fehler.textContent=text('project_title_required','Titel fehlt');return}
  try{await anfrage('/api/projekt',{name:kennung,standort:el('pv_neu_quelle').value,titel,kuerzel:el('pv_neu_kuerzel')?.value.trim()||''})}
  catch(e){fehler.textContent=e.message;return}
  el('pv_dialog').close?.();el('pv_dialog').open=false;
  D=await anfrage('/api/admin/zugaenge');projektwahl=kennung;
  await aktion('projekt_setzen',{projekt:kennung,titel,projektleitung:el('pv_neu_leitung').value||null},
   text('project_created',`Projekt ${kennung} angelegt.`,{project:kennung}));
 }
 // i-Knöpfe der Verwaltung aus parameter.json (seite „verwaltung“, 29.12.2026). /hilfeknopf.js braucht eine Anmeldung
 // (wie /kartenwerte.js), die Admin-Seite lädt ihre Skripte aber davor; daher erst nach dem Laden der Zugänge einbinden.
 function hilfeknoepfe(){const los=()=>globalThis.KCHilfeknopf.laden({seite:'verwaltung'}).catch(()=>{});
  if(globalThis.KCHilfeknopf)return void los();if(document.getElementById('kc-hilfeknopf-skript'))return;
  const s=document.createElement('script');s.id='kc-hilfeknopf-skript';s.src='/hilfeknopf.js';s.onload=los;document.head.append(s)}
 if(el('pv_neu')){el('pv_neu').onclick=neuesProjektDialog;el('pv_dialog_anlegen').onclick=neuesProjektAnlegen;
  el('pv_dialog_abbrechen').onclick=()=>{el('pv_dialog').close?.();el('pv_dialog').open=false}}
 async function ansicht(login){try{await anfrage('/api/admin/ansicht',{login});open('/','_blank','noopener');ansichtZeigen(login)}catch(e){meldung(e.message,true)}}
 function ansichtZeigen(login){ansichtLogin=login;el('za_ansicht').hidden=!login;el('za_ansicht_text').textContent=login?text('viewing_as',`Die Oberfläche zeigt in diesem Browser die Sicht von ${login} (nur lesend).`,{login:login}):''}
 function zeigen(){zugaengeZeigen();projekteZeigen()}
 async function laden(){try{D=await anfrage('/api/admin/zugaenge');
   el('zugaenge2').hidden=false;if(el('projektverwaltung'))el('projektverwaltung').hidden=false;zeigen();editor()?.rollenleiste?.();const s=await anfrage('/api/admin/session');ansichtZeigen(s.ansicht_als);hilfeknoepfe();meldung(text('loaded',"Zugänge geladen. Jede Aktion gilt sofort."));return true}
  catch(e){el('zugaenge2').hidden=false;meldung(e.message,true);return false}}
 el('za_ansicht_ende').onclick=async()=>{await anfrage('/api/admin/ansicht',{login:null});ansichtZeigen(null)};
 el('za_passwort_ok').onclick=()=>{el('za_passwort').hidden=true;el('za_passwort_text').textContent=''};
 document.addEventListener?.('kc-sprache',()=>{
  if(!D)return;
  const felder=()=>[...el('zugaenge2').querySelectorAll('input,select,textarea,details'),...(el('projektverwaltung')?.querySelectorAll('input,select,textarea,details')||[])].filter(e=>!e.closest?.('#profileditor'));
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
 return {laden,rollen:()=>D?.profile||[],zugaenge:()=>D?.zugaenge||[],uebernehmen,neuZeichnen:()=>{if(D)zugaengeZeigen()},
  projektWaehlen:sid=>{projektwahl=sid;if(D)projekteZeigen()}};
})();
