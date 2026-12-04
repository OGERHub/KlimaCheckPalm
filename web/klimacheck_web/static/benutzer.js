/* Ausschließlich die ergänzte Nutzerzugangstabelle im Adminbereich. */
'use strict';
globalThis.KCBenutzer=(()=>{
 const el=id=>document.getElementById(id),klon=x=>JSON.parse(JSON.stringify(x));
 function lokalisieren(key,deutsch,params){const k='ui.admin.'+key,t=globalThis.KCSprache?.t(k,params);return t===undefined||t===k?deutsch:t}
 const kontaktzeit=zeit=>new Date(zeit).toLocaleString(globalThis.KCSprache?.sprache?.()||'de-DE');
 let gespeichert=null,revision=null,profile={},projekte=[],ladend=null,aktiv=null,nummer=0,besuche=[],szenariofreigaben=false,standardfreigaben={};
 function meldung(text,fehler=false){el('nutzer_meldung').textContent=text;el('nutzer_meldung').className=fehler?'fehler':'hinweis'}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json();if(!r.ok)throw Error(d.message?.text||d.detail||lokalisieren('users_unreachable','Nutzerverwaltung nicht erreichbar'));return d}
 async function aktion(fn){const buttons=[...el('nutzerverwaltung').querySelectorAll('button')];buttons.forEach(b=>b.disabled=true);
  try{await fn()}catch(e){meldung(e.message,true)}finally{buttons.forEach(b=>b.disabled=false)}}
 function optionen(select,wert){select.replaceChildren();for(const [id,p] of Object.entries(profile)){const o=document.createElement('option');o.value=id;o.textContent=p.titel+' ('+id+')';select.append(o)}
  if(wert&&!profile[wert]){const o=document.createElement('option');o.value=wert;o.textContent=wert+' – Profil fehlt';select.append(o)}if(wert)select.value=wert}
 async function profileAktualisieren(){try{const d=await anfrage('/api/admin/profile');profile=d.konfiguration.profile;
  for(const tr of el('nutzer_liste').children){optionen(tr._profil,tr._profil.value);projektWahlZeigen(tr);projektOptionen(tr,tr._projekt.value)}}catch(e){meldung(e.message,true)}}
 function projektOptionen(tr,wert){const s=tr._projekt;
  s.replaceChildren();const leer=document.createElement('option');leer.value='';leer.textContent=(globalThis.kcD??String)('— Startprojekt —');s.append(leer);
  for(const id of tr._projekte){const p=projekte.find(p=>p.id===id),o=document.createElement('option');o.value=id;o.textContent=p?(p.name||id)+' ('+id+')':id+' – fehlt';s.append(o)}s.value=wert||''}
 function projektWahlZeigen(tr){const erlaubt=profile[tr._profil.value]?.unterricht?.projekte;
  const ids=new Set([...projekte.filter(p=>erlaubt==null||erlaubt.includes(p.id)).map(p=>p.id),...tr._projekte]);
  tr._projektbox.replaceChildren();tr._projektsumme.textContent=tr._projekte.size+' Projekte';
  for(const id of ids){const p=projekte.find(p=>p.id===id),l=document.createElement('label'),c=document.createElement('input');c.type='checkbox';c.value=id;c.dataset.projekt=id;c.checked=tr._projekte.has(id);
   const block=document.createElement('div');block.className='nutzer-projekt';l.append(c,document.createTextNode((p?.name||id)+(p&&erlaubt!=null&&!erlaubt.includes(id)?' – im Profil nicht freigegeben':!p?' – fehlt':'')));l.style.display='block';block.append(l);tr._projektbox.append(block);
   const details=szenarioWahlZeigen(tr,id,p);details.hidden=!c.checked;block.append(details);
   c.onchange=()=>{const vorher=tr._projekt.value,sz=tr._start.value;if(c.checked)tr._projekte.add(id);else tr._projekte.delete(id);
    const start=tr._projekte.has(vorher)?vorher:[...tr._projekte][0]||'';projektOptionen(tr,start);szenarioOptionen(tr,start===vorher?sz:'ist');tr._projektsumme.textContent=tr._projekte.size+' Projekte';details.hidden=!c.checked}
  }}
 function standard(tr,id){const p=projekte.find(p=>p.id===id);return tr._standard[id]||{sichtbar:(p?.szenarien||[]).filter(n=>n==='ist'||!p?.eigentum?.[n]),bearbeitbar:[]}}
 function sichtbare(tr,id){return (tr._szenarien[id]||standard(tr,id)).sichtbar}
 function szenarioWahlZeigen(tr,id,p){const details=document.createElement('details'),summe=document.createElement('summary');details.dataset.projektSzenarien=id;details.append(summe);
  if(!szenariofreigaben){summe.textContent=(globalThis.kcD??String)('Szenariofreigaben');const text=document.createElement('p');text.textContent=(globalThis.kcD??String)('Die Szenarioauswahl benötigt den aktualisierten Webserver.');details.append(text);return details}
  const label=document.createElement('label'),alle=document.createElement('input');alle.type='checkbox';alle.dataset.szAlle=id;alle.checked=!tr._szenarien[id];label.append(alle,document.createTextNode(' Standard: eigene Arbeiten und geschützter Altbestand'));details.append(label);
  const table=document.createElement('table');table.className='nutzer-szenarien';const kopf=document.createElement('tr');for(const text of ['Szenario','Erstellt von','Sichtbar','Bearbeitbar']){const th=document.createElement('th');th.textContent=text;kopf.append(th)}table.append(kopf);details.append(table);
  const namen=[...new Set([...(p?.szenarien||[]),...(tr._szenarien[id]?.sichtbar||[])])],zeilen=[];
  function aktualisieren(){const g=tr._szenarien[id]||standard(tr,id);summe.textContent=g.sichtbar.length+' sichtbar · '+g.bearbeitbar.length+' bearbeitbar';for(const z of zeilen){z.s.checked=g.sichtbar.includes(z.name);z.b.checked=z.name!=='ist'&&g.bearbeitbar.includes(z.name);z.s.disabled=false;z.b.disabled=z.name==='ist'}
   if(tr._projekt.value===id){const vorher=tr._start.value,ok=sichtbare(tr,id);szenarioOptionen(tr,ok.includes(vorher)?vorher:ok.includes('ist')?'ist':ok[0]||'')}}
  function merken(){alle.checked=false;tr._szenarien[id]={sichtbar:zeilen.filter(z=>z.s.checked).map(z=>z.name),bearbeitbar:zeilen.filter(z=>z.name!=='ist'&&z.b.checked).map(z=>z.name)};aktualisieren()}
  for(const name of namen){const row=document.createElement('tr'),titel=document.createElement('td'),ersteller=document.createElement('td'),s=document.createElement('input'),b=document.createElement('input'),e=p?.eigentum?.[name],eigen=name!=='ist'&&!!tr._zugangsId&&e?.ersteller_id===tr._zugangsId;ersteller.textContent=name==='ist'?'Ist – geschützt':e?.ersteller||'Altbestand – geschützt';titel.textContent=name+(p&&!p.szenarien.includes(name)?' – fehlt':'');s.type=b.type='checkbox';s.dataset.szSichtbar=b.dataset.szBearbeitbar=name;s.setAttribute('aria-label',name+' sichtbar');b.setAttribute('aria-label',name+' bearbeitbar');row.append(titel,ersteller);for(const input of [s,b]){const td=document.createElement('td');td.append(input);row.append(td)}table.append(row);zeilen.push({name,s,b,eigen});s.onchange=()=>{if(!s.checked)b.checked=false;merken()};b.onchange=()=>{if(b.checked)s.checked=true;merken()}}
  alle.onchange=()=>{if(alle.checked)delete tr._szenarien[id];else tr._szenarien[id]=klon(standard(tr,id));aktualisieren()};aktualisieren();return details;
 }
 function szenarioOptionen(tr,wert){const s=tr._start,p=projekte.find(p=>p.id===tr._projekt.value);s.replaceChildren();
  const leer=document.createElement('option');leer.value='';leer.textContent=(globalThis.kcD??String)('— Startszenario —');s.append(leer);
  for(const name of sichtbare(tr,tr._projekt.value)){const o=document.createElement('option');o.value=name;o.textContent=name;s.append(o)}
  if(wert&&!(p?.szenarien||[]).includes(wert)){const o=document.createElement('option');o.value=wert;o.textContent=wert+' – fehlt';s.append(o)}s.value=[...s.options].some(o=>o.value===wert)?wert:sichtbare(tr,tr._projekt.value)[0]||''}
 async function praesenzLaden(){try{const d=await anfrage('/api/admin/praesenz');el('nutzer_praesenz').replaceChildren();
  for(const k of d.kontakte){const tr=document.createElement('tr'),ps=k.projekte?.length?k.projekte:k.projekt?[k.projekt]:[];for(const text of [k.kennung,ps.join(', ')||lokalisieren('contact_unassigned','nicht zugeordnet'),k.zuletzt_gesehen?kontaktzeit(k.zuletzt_gesehen):lokalisieren('no_contact','kein Kontakt gespeichert')]){const td=document.createElement('td');td.textContent=text;tr.append(td)}el('nutzer_praesenz').append(tr)}
  besuche=d.besuche||[];const auswahl=el('verlauf_nutzer'),vorher=auswahl.value;auswahl.replaceChildren();
  const alle=document.createElement('option');alle.value='';alle.textContent=(globalThis.kcD??String)('Alle Nutzer');auswahl.append(alle);
  for(const kennung of [...new Set(besuche.map(b=>b.kennung))].sort((a,b)=>a.localeCompare(b,'de'))){const o=document.createElement('option');o.value=kennung;o.textContent=kennung;auswahl.append(o)}
  auswahl.value=[...auswahl.options].some(o=>o.value===vorher)?vorher:'';verlaufZeigen();
  el('nutzer_historydatei').textContent=d.datei||'';
  const zeit=kontaktzeit(Date.now());
  el('nutzer_praesenzstatus').textContent=d.message?.text||d.fehler||lokalisieren('contact_as_of','Stand: '+zeit,{time:zeit});el('nutzer_praesenzstatus').className=d.fehler?'fehler':'hinweis'
 }catch(e){el('nutzer_praesenzstatus').textContent=e.message}}
 function verlaufZeigen(){const von=el('verlauf_von').value,bis=el('verlauf_bis').value,
  anfang=von?new Date(von).getTime():-Infinity,ende=bis?new Date(bis).getTime():Infinity,nutzer=el('verlauf_nutzer').value;
  el('nutzer_history').replaceChildren();if(anfang>ende){el('verlauf_filterstatus').textContent=(globalThis.kcD??String)('Von muss vor Bis liegen.');return}
  const sichtbar=besuche.filter(b=>(!nutzer||b.kennung===nutzer)&&new Date(b.beginn).getTime()<=ende&&new Date(b.zuletzt_gesehen).getTime()>=anfang);
  for(const b of sichtbar){const tr=document.createElement('tr');for(const text of [b.kennung,b.projekte.join(', '),kontaktzeit(b.beginn),kontaktzeit(b.zuletzt_gesehen)]){const td=document.createElement('td');td.textContent=text;tr.append(td)}el('nutzer_history').append(tr)}
  el('verlauf_filterstatus').textContent=lokalisieren('visits_shown',sichtbar.length+' von '+besuche.length+' Besuchen angezeigt.',{shown:sichtbar.length,total:besuche.length});
 }
 for(const id of ['verlauf_nutzer','verlauf_von','verlauf_bis'])el(id).onchange=verlaufZeigen;
 el('verlauf_zuruecksetzen').onclick=()=>{for(const id of ['verlauf_nutzer','verlauf_von','verlauf_bis'])el(id).value='';verlaufZeigen()};
 function stand(d){gespeichert=d.konfiguration;revision=d.revision;
  el('nutzer_modus').textContent=d.oeffentlich?'Öffentlicher Tokenzugang ist aktiv. Das zugewiesene Profil gilt je Nutzer. Das oben gewählte aktive Unterrichtsprofil bleibt die LAN-Vorgabe.':'LAN-Modus: Der bisherige Zugang bleibt unverändert. Individuelle Tokens gelten erst bei Serverstart mit KC_PUBLIC_MODE=1.'}
 async function speichern(d){const antwort=await anfrage('/api/admin/benutzer',{konfiguration:d,revision});stand(antwort);return antwort}
 function nutzerAuswahl(wahl=aktiv){const liste=[...el('nutzer_liste').children],suche=el('nutzer_suche').value.trim().toLocaleLowerCase('de');
  const treffer=liste.filter(tr=>!suche||[tr._kennung.value,tr._konto?.alias.value,tr._konto?.email].join(' ').toLocaleLowerCase('de').includes(suche));
  if(!treffer.includes(wahl))wahl=treffer[0];aktiv=wahl;
  const select=el('nutzer_auswahl');select.replaceChildren();for(const tr of treffer){const o=document.createElement('option');o.value=tr.id;o.textContent=tr._konto?(tr._konto.alias.value+(tr._konto.freigegeben.checked?'':' · Anfrage offen')):tr._kennung.value||'Neuer Zugang';select.append(o)}
  select.disabled=!treffer.length;if(wahl)select.value=wahl.id;else{const o=document.createElement('option');o.textContent=liste.length?'Kein passender Zugang':'Noch keine Zugänge';select.append(o)}
  for(const tr of liste)tr.hidden=tr!==wahl;
 }
 el('nutzer_suche').oninput=()=>nutzerAuswahl();
 el('nutzer_auswahl').onchange=()=>nutzerAuswahl([...el('nutzer_liste').children].find(tr=>tr.id===el('nutzer_auswahl').value));
 function zeile(kennung,n,vorhanden){const tr=document.createElement('div');tr.id='nutzer-formular-'+(++nummer);tr.className='nutzer-formular';tr.setAttribute('role','group');tr.setAttribute('aria-label','Zugang bearbeiten');tr.dataset.gespeichert=vorhanden?kennung:'';
  const k=document.createElement('input');k.value=kennung;k.placeholder=(globalThis.kcD??String)('Person oder Gruppe');k.maxLength=200;k.readOnly=vorhanden;k.setAttribute('aria-label','E-Mail oder Kennung');
  const t=document.createElement('input');t.value=n.token;t.readOnly=true;t.size=24;t.setAttribute('aria-label','Zugangstoken');
  const p=document.createElement('select');optionen(p,n.profil);p.setAttribute('aria-label','Unterrichtsprofil');
  const projekt=document.createElement('select'),start=document.createElement('select');projekt.setAttribute('aria-label','Startprojekt');start.setAttribute('aria-label','Startszenario');
  const wahl=document.createElement('fieldset'),summe=document.createElement('legend'),box=document.createElement('div');wahl.append(summe,box);wahl.className='nutzer-projekte';
  tr._kennung=k;tr._token=t;tr._profil=p;tr._projekt=projekt;tr._start=start;tr._projekte=new Set(n.projekte??(n.projekt?[n.projekt]:[]));tr._szenarien=klon(n.szenarien||{});tr._standard=klon(standardfreigaben[kennung]||{});tr._zugangsId=n.zugangs_id;tr._projektbox=box;tr._projektsumme=summe;
  projektWahlZeigen(tr);
  projektOptionen(tr,n.projekt);szenarioOptionen(tr,n.startszenario);
  p.onchange=()=>{projektWahlZeigen(tr);projektOptionen(tr,projekt.value)};
  projekt.onchange=()=>szenarioOptionen(tr,projekte.find(x=>x.id===projekt.value)?.szenarien.includes('ist')?'ist':'');
  let felder=[['E-Mail / Kennung',k],['Zugangstoken',t],['Unterrichtsprofil',p],['Startprojekt',projekt],['Startszenario',start]];
  if(n.konto){
   const email=document.createElement('input'),alias=document.createElement('input'),freigegeben=document.createElement('input');
   email.value=n.konto.email;email.readOnly=true;alias.value=n.konto.alias;alias.maxLength=60;
   freigegeben.type='checkbox';freigegeben.checked=n.konto.freigegeben;
   tr._konto={email:n.konto.email,alias,freigegeben};alias.oninput=freigegeben.onchange=()=>nutzerAuswahl(tr);
   felder=[['Registrierungsadresse (privat)',email],['Arbeitsalias',alias],['Unterrichtsprofil',p],['Konto freigeben',freigegeben],['Zugangstoken',t]];
  }
  for(const [name,feld] of felder){const l=document.createElement('label');l.className='nutzer-feld';l.append(document.createTextNode(name),feld);tr.append(l)}
  if(!n.konto)tr.append(wahl);const td=document.createElement('div');td.className='nutzer-aktionen';
  for(const [titel,fn] of [
   ['Kopieren',async()=>{await navigator.clipboard.writeText(t.value);meldung((globalThis.kcD??String)('Token kopiert. Nur an die betreffende Person oder Gruppe weitergeben.'))}],
   ['Token neu generieren',async()=>{const neu=(await anfrage('/api/admin/benutzer/token',{})).token;
    if(tr.dataset.gespeichert){const d=klon(gespeichert);d.benutzer[tr.dataset.gespeichert].token=neu;await speichern(d);meldung((globalThis.kcD??String)('Neues Token gespeichert. Bisherige Nutzersitzungen sind gesperrt.'))}else meldung((globalThis.kcD??String)('Token erzeugt. Der neue Zugang gilt erst nach „Nutzer speichern“.'));t.value=neu}],
   ['Entfernen',async()=>{if(tr.dataset.gespeichert){const d=klon(gespeichert);delete d.benutzer[tr.dataset.gespeichert];await speichern(d)}tr.remove();nutzerAuswahl();meldung((globalThis.kcD??String)('Nutzer entfernt. Laufende Simulationen bleiben bestehen.'))}]
  ]){const b=document.createElement('button');b.textContent=titel;b.onclick=()=>aktion(fn);td.append(b)}tr.append(td);el('nutzer_liste').append(tr);k.oninput=()=>{el('nutzer_suche').value='';nutzerAuswahl(tr)};return tr}
 function anzeigen(){const kennung=aktiv?._kennung.value;el('nutzer_liste').replaceChildren();for(const [k,n] of Object.entries(gespeichert.benutzer))zeile(k,n,true);nutzerAuswahl([...el('nutzer_liste').children].find(tr=>tr._kennung.value===kennung));
  const box=el('nutzer_referenzen');if(!box)return;box.replaceChildren();
  for(const p of projekte.filter(p=>!p.standort&&!gespeichert.arbeitsraeume?.[p.id])){
   const l=document.createElement('label'),c=document.createElement('input');c.type='checkbox';c.value=p.id;
   c.checked=(gespeichert.referenzen||[]).includes(p.id);l.append(c,document.createTextNode(p.name||p.id));box.append(l)
  }
 }
 async function laden(){if(ladend)return ladend;ladend=(async()=>{try{
  const [d,p]=await Promise.all([anfrage('/api/admin/benutzer'),anfrage('/api/admin/profile')]);profile=p.konfiguration.profile;
  if(d.modell===2){el('nutzer_alt').hidden=true;el('nutzerverwaltung').hidden=false;await globalThis.KCZugaenge?.laden();await praesenzLaden();return}projekte=d.projekte||[];standardfreigaben=d.standardfreigaben||{};szenariofreigaben=d.szenariofreigaben===true;stand(d);anzeigen();
  el('nutzerverwaltung').hidden=false;meldung((globalThis.kcD??String)('Nutzer geladen. Zuordnungen mit „Nutzer speichern“ anwenden; Entfernen und Tokenwechsel wirken sofort.'))
  await praesenzLaden();
 }catch(e){meldung(e.message,true)}finally{ladend=null}})();return ladend}
 el('nutzer_neu').onclick=()=>aktion(async()=>{if(!Object.keys(profile).length)throw Error('Zuerst ein Unterrichtsprofil speichern');
  const token=(await anfrage('/api/admin/benutzer/token',{})).token;const tr=zeile('',{token,profil:Object.keys(profile)[0]},false);el('nutzer_suche').value='';nutzerAuswahl(tr);tr._kennung.focus();meldung((globalThis.kcD??String)('Kennung und Profil wählen, dann „Nutzer speichern“.'))});
 el('nutzer_speichern').onclick=()=>aktion(async()=>{const d=klon(gespeichert);d.benutzer={};
  const referenzen=el('nutzer_referenzen');if(referenzen)d.referenzen=[...referenzen.querySelectorAll('input:checked')].map(e=>e.value);
  for(const tr of el('nutzer_liste').children){const k=tr._kennung.value.trim();if(!k)throw Error('Bitte für jeden Nutzer eine Kennung eingeben');if(Object.hasOwn(d.benutzer,k))throw Error('Kennung doppelt: '+k);
   const grenzen=Object.fromEntries(Object.entries(tr._szenarien).filter(([id])=>tr._projekte.has(id)));
   const wert=tr._konto?{...gespeichert.benutzer[k],profil:tr._profil.value,konto:{email:tr._konto.email,alias:tr._konto.alias.value.trim(),freigegeben:tr._konto.freigegeben.checked}}
    :{token:tr._token.value,profil:tr._profil.value,sitzungsrevision:1,projekt:tr._projekt.value||null,startszenario:tr._start.value||null,projekte:[...tr._projekte],...(Object.keys(grenzen).length?{szenarien:grenzen}:{})};
   Object.defineProperty(d.benutzer,k,{value:wert,enumerable:true,configurable:true,writable:true})}
  await speichern(d);anzeigen();meldung((globalThis.kcD??String)('Nutzer gespeichert. Die API verwendet ab sofort die aktuellen Zuordnungen.'))});
 el('nutzer_laden').onclick=()=>aktion(laden);
 el('nutzer_praesenzladen').onclick=()=>aktion(praesenzLaden);
 anfrage('/api/admin/session').then(s=>{if(s.admin)return laden()}).catch(e=>meldung(e.message,true));
 return {laden,profileAktualisieren};
})();
