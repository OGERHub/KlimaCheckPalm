/* Ausschließlich die ergänzte Nutzerzugangstabelle im Adminbereich. */
'use strict';
globalThis.KCBenutzer=(()=>{
 const el=id=>document.getElementById(id),klon=x=>JSON.parse(JSON.stringify(x));
 let gespeichert=null,revision=null,profile={},ladend=null;
 function meldung(text,fehler=false){el('nutzer_meldung').textContent=text;el('nutzer_meldung').className=fehler?'fehler':'hinweis'}
 async function anfrage(url,body){const r=await fetch(url,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const d=await r.json();if(!r.ok)throw Error(d.detail||'Nutzerverwaltung nicht erreichbar');return d}
 async function aktion(fn){const buttons=[...el('nutzerverwaltung').querySelectorAll('button')];buttons.forEach(b=>b.disabled=true);
  try{await fn()}catch(e){meldung(e.message,true)}finally{buttons.forEach(b=>b.disabled=false)}}
 function optionen(select,wert){select.replaceChildren();for(const [id,p] of Object.entries(profile)){const o=document.createElement('option');o.value=id;o.textContent=p.titel+' ('+id+')';select.append(o)}
  if(wert&&!profile[wert]){const o=document.createElement('option');o.value=wert;o.textContent=wert+' – Profil fehlt';select.append(o)}if(wert)select.value=wert}
 async function profileAktualisieren(){try{const d=await anfrage('/api/admin/profile');profile=d.konfiguration.profile;
  el('nutzer_liste').querySelectorAll('select').forEach(s=>optionen(s,s.value))}catch(e){meldung(e.message,true)}}
 function stand(d){gespeichert=d.konfiguration;revision=d.revision;
  el('nutzer_modus').textContent=d.oeffentlich?'Öffentlicher Tokenzugang ist aktiv. Das zugewiesene Profil gilt je Nutzer. Das oben gewählte aktive Unterrichtsprofil bleibt die LAN-Vorgabe.':'LAN-Modus: Der bisherige Zugang bleibt unverändert. Individuelle Tokens gelten erst bei Serverstart mit KC_PUBLIC_MODE=1.'}
 async function speichern(d){const antwort=await anfrage('/api/admin/benutzer',{konfiguration:d,revision});stand(antwort);return antwort}
 function zeile(kennung,n,vorhanden){const tr=document.createElement('tr');tr.dataset.gespeichert=vorhanden?kennung:'';
  const k=document.createElement('input');k.value=kennung;k.placeholder='Person oder Gruppe';k.maxLength=200;k.readOnly=vorhanden;k.setAttribute('aria-label','E-Mail oder Kennung');
  const t=document.createElement('input');t.value=n.token;t.readOnly=true;t.size=24;t.setAttribute('aria-label','Zugangstoken');
  const p=document.createElement('select');optionen(p,n.profil);p.setAttribute('aria-label','Unterrichtsprofil');
  tr._kennung=k;tr._token=t;tr._profil=p;
  for(const feld of [k,t,p]){const td=document.createElement('td');td.append(feld);tr.append(td)}
  const td=document.createElement('td');
  for(const [titel,fn] of [
   ['Kopieren',async()=>{await navigator.clipboard.writeText(t.value);meldung('Token kopiert. Nur an die betreffende Person oder Gruppe weitergeben.')}],
   ['Token neu generieren',async()=>{const neu=(await anfrage('/api/admin/benutzer/token',{})).token;
    if(tr.dataset.gespeichert){const d=klon(gespeichert);d.benutzer[tr.dataset.gespeichert].token=neu;await speichern(d);meldung('Neues Token gespeichert. Bisherige Nutzersitzungen sind gesperrt.')}else meldung('Token erzeugt. Der neue Zugang gilt erst nach „Nutzer speichern“.');t.value=neu}],
   ['Entfernen',async()=>{if(tr.dataset.gespeichert){const d=klon(gespeichert);delete d.benutzer[tr.dataset.gespeichert];await speichern(d)}tr.remove();meldung('Nutzer entfernt. Laufende Simulationen bleiben bestehen.')}]
  ]){const b=document.createElement('button');b.textContent=titel;b.onclick=()=>aktion(fn);td.append(b)}tr.append(td);el('nutzer_liste').append(tr);return tr}
 function anzeigen(){el('nutzer_liste').replaceChildren();for(const [k,n] of Object.entries(gespeichert.benutzer))zeile(k,n,true)}
 async function laden(){if(ladend)return ladend;ladend=(async()=>{try{
  const [d,p]=await Promise.all([anfrage('/api/admin/benutzer'),anfrage('/api/admin/profile')]);profile=p.konfiguration.profile;stand(d);anzeigen();
  el('nutzerverwaltung').hidden=false;meldung('Nutzer geladen. Zuordnungen mit „Nutzer speichern“ anwenden; Entfernen und Tokenwechsel wirken sofort.')
 }catch(e){meldung(e.message,true)}finally{ladend=null}})();return ladend}
 el('nutzer_neu').onclick=()=>aktion(async()=>{if(!Object.keys(profile).length)throw Error('Zuerst ein Unterrichtsprofil speichern');
  const token=(await anfrage('/api/admin/benutzer/token',{})).token;const tr=zeile('',{token,profil:Object.keys(profile)[0]},false);tr._kennung.focus();meldung('Kennung und Profil wählen, dann „Nutzer speichern“.')});
 el('nutzer_speichern').onclick=()=>aktion(async()=>{const d={benutzer:{}};
  for(const tr of el('nutzer_liste').children){const k=tr._kennung.value.trim();if(!k)throw Error('Bitte für jeden Nutzer eine Kennung eingeben');if(Object.hasOwn(d.benutzer,k))throw Error('Kennung doppelt: '+k);
   Object.defineProperty(d.benutzer,k,{value:{token:tr._token.value,profil:tr._profil.value,sitzungsrevision:1},enumerable:true,configurable:true,writable:true})}
  await speichern(d);anzeigen();meldung('Nutzer gespeichert. Die API verwendet ab sofort die aktuellen Zuordnungen.')});
 el('nutzer_laden').onclick=()=>aktion(laden);
 anfrage('/api/admin/session').then(s=>{if(s.admin)return laden()}).catch(e=>meldung(e.message,true));
 return {laden,profileAktualisieren};
})();
