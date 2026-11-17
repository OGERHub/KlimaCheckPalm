/* Ausschließlich die ergänzte Nutzerzugangstabelle im Adminbereich. */
'use strict';
globalThis.KCBenutzer=(()=>{
 const el=id=>document.getElementById(id),klon=x=>JSON.parse(JSON.stringify(x));
 let gespeichert=null,revision=null,profile={},projekte=[],ladend=null;
 function meldung(text,fehler=false){el('nutzer_meldung').textContent=text;el('nutzer_meldung').className=fehler?'fehler':'hinweis'}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json();if(!r.ok)throw Error(d.detail||'Nutzerverwaltung nicht erreichbar');return d}
 async function aktion(fn){const buttons=[...el('nutzerverwaltung').querySelectorAll('button')];buttons.forEach(b=>b.disabled=true);
  try{await fn()}catch(e){meldung(e.message,true)}finally{buttons.forEach(b=>b.disabled=false)}}
 function optionen(select,wert){select.replaceChildren();for(const [id,p] of Object.entries(profile)){const o=document.createElement('option');o.value=id;o.textContent=p.titel+' ('+id+')';select.append(o)}
  if(wert&&!profile[wert]){const o=document.createElement('option');o.value=wert;o.textContent=wert+' – Profil fehlt';select.append(o)}if(wert)select.value=wert}
 async function profileAktualisieren(){try{const d=await anfrage('/api/admin/profile');profile=d.konfiguration.profile;
  for(const tr of el('nutzer_liste').children){optionen(tr._profil,tr._profil.value);projektWahlZeigen(tr);projektOptionen(tr,tr._projekt.value)}}catch(e){meldung(e.message,true)}}
 function projektOptionen(tr,wert){const s=tr._projekt;
  s.replaceChildren();const leer=document.createElement('option');leer.value='';leer.textContent='— Startprojekt —';s.append(leer);
  for(const id of tr._projekte){const p=projekte.find(p=>p.id===id),o=document.createElement('option');o.value=id;o.textContent=p?(p.name||id)+' ('+id+')':id+' – fehlt';s.append(o)}s.value=wert||''}
 function projektWahlZeigen(tr){const erlaubt=profile[tr._profil.value]?.unterricht?.projekte;
  const ids=new Set([...projekte.filter(p=>erlaubt==null||erlaubt.includes(p.id)).map(p=>p.id),...tr._projekte]);
  tr._projektbox.replaceChildren();tr._projektsumme.textContent=tr._projekte.size+' Projekte';
  for(const id of ids){const p=projekte.find(p=>p.id===id),l=document.createElement('label'),c=document.createElement('input');c.type='checkbox';c.value=id;c.dataset.projekt=id;c.checked=tr._projekte.has(id);
   l.append(c,document.createTextNode((p?.name||id)+(p&&erlaubt!=null&&!erlaubt.includes(id)?' – im Profil nicht freigegeben':!p?' – fehlt':'')));l.style.display='block';tr._projektbox.append(l);
   c.onchange=()=>{const vorher=tr._projekt.value,sz=tr._start.value;if(c.checked)tr._projekte.add(id);else tr._projekte.delete(id);
    const start=tr._projekte.has(vorher)?vorher:[...tr._projekte][0]||'';projektOptionen(tr,start);szenarioOptionen(tr,start===vorher?sz:'ist');tr._projektsumme.textContent=tr._projekte.size+' Projekte'}
  }}
 function szenarioOptionen(tr,wert){const s=tr._start,p=projekte.find(p=>p.id===tr._projekt.value);s.replaceChildren();
  const leer=document.createElement('option');leer.value='';leer.textContent='— Startszenario —';s.append(leer);
  for(const name of p?.szenarien||[]){const o=document.createElement('option');o.value=name;o.textContent=name;s.append(o)}
  if(wert&&![...s.options].some(o=>o.value===wert)){const o=document.createElement('option');o.value=wert;o.textContent=wert+' – fehlt';s.append(o)}s.value=wert||''}
 async function praesenzLaden(){try{const d=await anfrage('/api/admin/praesenz');el('nutzer_praesenz').replaceChildren();
  for(const k of d.kontakte){const tr=document.createElement('tr'),ps=k.projekte?.length?k.projekte:k.projekt?[k.projekt]:[];for(const text of [k.kennung,ps.join(', ')||'nicht zugeordnet',k.zuletzt_gesehen?new Date(k.zuletzt_gesehen).toLocaleString('de-DE'):'kein Kontakt gespeichert']){const td=document.createElement('td');td.textContent=text;tr.append(td)}el('nutzer_praesenz').append(tr)}
  el('nutzer_history').replaceChildren();for(const b of d.besuche||[]){const tr=document.createElement('tr');for(const text of [b.kennung,b.projekte.join(', '),new Date(b.beginn).toLocaleString('de-DE'),new Date(b.zuletzt_gesehen).toLocaleString('de-DE')]){const td=document.createElement('td');td.textContent=text;tr.append(td)}el('nutzer_history').append(tr)}
  el('nutzer_historydatei').textContent=d.datei||'';
  el('nutzer_praesenzstatus').textContent=d.fehler||'Stand: '+new Date().toLocaleString('de-DE');el('nutzer_praesenzstatus').className=d.fehler?'fehler':'hinweis'
 }catch(e){el('nutzer_praesenzstatus').textContent=e.message}}
 function stand(d){gespeichert=d.konfiguration;revision=d.revision;
  el('nutzer_modus').textContent=d.oeffentlich?'Öffentlicher Tokenzugang ist aktiv. Das zugewiesene Profil gilt je Nutzer. Das oben gewählte aktive Unterrichtsprofil bleibt die LAN-Vorgabe.':'LAN-Modus: Der bisherige Zugang bleibt unverändert. Individuelle Tokens gelten erst bei Serverstart mit KC_PUBLIC_MODE=1.'}
 async function speichern(d){const antwort=await anfrage('/api/admin/benutzer',{konfiguration:d,revision});stand(antwort);return antwort}
 function zeile(kennung,n,vorhanden){const tr=document.createElement('tr');tr.dataset.gespeichert=vorhanden?kennung:'';
  const k=document.createElement('input');k.value=kennung;k.placeholder='Person oder Gruppe';k.maxLength=200;k.readOnly=vorhanden;k.setAttribute('aria-label','E-Mail oder Kennung');
  const t=document.createElement('input');t.value=n.token;t.readOnly=true;t.size=24;t.setAttribute('aria-label','Zugangstoken');
  const p=document.createElement('select');optionen(p,n.profil);p.setAttribute('aria-label','Unterrichtsprofil');
  const projekt=document.createElement('select'),start=document.createElement('select');projekt.setAttribute('aria-label','Startprojekt');start.setAttribute('aria-label','Startszenario');
  const wahl=document.createElement('fieldset'),summe=document.createElement('legend'),box=document.createElement('div');wahl.append(summe,box);
  tr._kennung=k;tr._token=t;tr._profil=p;tr._projekt=projekt;tr._start=start;tr._projekte=new Set(n.projekte??(n.projekt?[n.projekt]:[]));tr._projektbox=box;tr._projektsumme=summe;
  projektWahlZeigen(tr);
  projektOptionen(tr,n.projekt);szenarioOptionen(tr,n.startszenario);
  p.onchange=()=>{projektWahlZeigen(tr);projektOptionen(tr,projekt.value)};
  projekt.onchange=()=>szenarioOptionen(tr,projekte.find(x=>x.id===projekt.value)?.szenarien.includes('ist')?'ist':'');
  for(const feld of [k,t,p,wahl,projekt,start]){const td=document.createElement('td');td.append(feld);tr.append(td)}
  const td=document.createElement('td');
  for(const [titel,fn] of [
   ['Kopieren',async()=>{await navigator.clipboard.writeText(t.value);meldung('Token kopiert. Nur an die betreffende Person oder Gruppe weitergeben.')}],
   ['Token neu generieren',async()=>{const neu=(await anfrage('/api/admin/benutzer/token',{})).token;
    if(tr.dataset.gespeichert){const d=klon(gespeichert);d.benutzer[tr.dataset.gespeichert].token=neu;await speichern(d);meldung('Neues Token gespeichert. Bisherige Nutzersitzungen sind gesperrt.')}else meldung('Token erzeugt. Der neue Zugang gilt erst nach „Nutzer speichern“.');t.value=neu}],
   ['Entfernen',async()=>{if(tr.dataset.gespeichert){const d=klon(gespeichert);delete d.benutzer[tr.dataset.gespeichert];await speichern(d)}tr.remove();meldung('Nutzer entfernt. Laufende Simulationen bleiben bestehen.')}]
  ]){const b=document.createElement('button');b.textContent=titel;b.onclick=()=>aktion(fn);td.append(b)}tr.append(td);el('nutzer_liste').append(tr);return tr}
 function anzeigen(){el('nutzer_liste').replaceChildren();for(const [k,n] of Object.entries(gespeichert.benutzer))zeile(k,n,true)}
 async function laden(){if(ladend)return ladend;ladend=(async()=>{try{
  const [d,p]=await Promise.all([anfrage('/api/admin/benutzer'),anfrage('/api/admin/profile')]);profile=p.konfiguration.profile;projekte=d.projekte||[];stand(d);anzeigen();
  el('nutzerverwaltung').hidden=false;meldung('Nutzer geladen. Zuordnungen mit „Nutzer speichern“ anwenden; Entfernen und Tokenwechsel wirken sofort.')
  await praesenzLaden();
 }catch(e){meldung(e.message,true)}finally{ladend=null}})();return ladend}
 el('nutzer_neu').onclick=()=>aktion(async()=>{if(!Object.keys(profile).length)throw Error('Zuerst ein Unterrichtsprofil speichern');
  const token=(await anfrage('/api/admin/benutzer/token',{})).token;const tr=zeile('',{token,profil:Object.keys(profile)[0]},false);tr._kennung.focus();meldung('Kennung und Profil wählen, dann „Nutzer speichern“.')});
 el('nutzer_speichern').onclick=()=>aktion(async()=>{const d={benutzer:{}};
  for(const tr of el('nutzer_liste').children){const k=tr._kennung.value.trim();if(!k)throw Error('Bitte für jeden Nutzer eine Kennung eingeben');if(Object.hasOwn(d.benutzer,k))throw Error('Kennung doppelt: '+k);
   Object.defineProperty(d.benutzer,k,{value:{token:tr._token.value,profil:tr._profil.value,sitzungsrevision:1,projekt:tr._projekt.value||null,startszenario:tr._start.value||null,projekte:[...tr._projekte]},enumerable:true,configurable:true,writable:true})}
  await speichern(d);anzeigen();meldung('Nutzer gespeichert. Die API verwendet ab sofort die aktuellen Zuordnungen.')});
 el('nutzer_laden').onclick=()=>aktion(laden);
 el('nutzer_praesenzladen').onclick=()=>aktion(praesenzLaden);
 anfrage('/api/admin/session').then(s=>{if(s.admin)return laden()}).catch(e=>meldung(e.message,true));
 return {laden,profileAktualisieren};
})();
