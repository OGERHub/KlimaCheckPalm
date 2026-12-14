/* Adminbereich, Nutzerzugänge: Zugangsverwaltung (zugaenge.js) einblenden, dazu „Zuletzt gesehen“ und Besuchsverlauf.
   Die alte Nutzertabelle mit Zugangstokens (Modell 1) entfiel mit Schritt C der Nutzerverwaltung (13.12.2026). */
'use strict';
globalThis.KCBenutzer=(()=>{
 const el=id=>document.getElementById(id);
 function lokalisieren(key,deutsch,params){const k='ui.admin.'+key,t=globalThis.KCSprache?.t(k,params);return t===undefined||t===k?deutsch:t}
 const kontaktzeit=zeit=>new Date(zeit).toLocaleString(globalThis.KCSprache?.sprache?.()||'de-DE');
 let praesenz=null,praesenzZeit=null;
 let besuche=[],ladend=null;
 function meldung(text,fehler=false){el('nutzer_praesenzstatus').textContent=text;el('nutzer_praesenzstatus').className=fehler?'fehler':'hinweis'}
 async function anfrage(url){const r=await fetch(url,{cache:'no-store'});
  const d=await r.json();if(!r.ok)throw Error(d.message?.text||d.detail||lokalisieren('users_unreachable','Nutzerverwaltung nicht erreichbar'));return d}
 async function aktion(fn){const b=el('nutzer_praesenzladen');b.disabled=true;try{await fn()}catch(e){meldung(e.message,true)}finally{b.disabled=false}}
 async function praesenzLaden(){try{praesenz=await anfrage('/api/admin/praesenz');praesenzZeit=Date.now();praesenzZeigen()}
  catch(e){el('nutzer_praesenzstatus').textContent=e.message}}
 function praesenzZeigen(){const d=praesenz;el('nutzer_praesenz').replaceChildren();
  for(const k of d.kontakte){const tr=document.createElement('tr'),ps=k.projekte?.length?k.projekte:k.projekt?[k.projekt]:[];for(const text of [k.kennung,ps.join(', ')||lokalisieren('contact_unassigned','nicht zugeordnet'),k.zuletzt_gesehen?kontaktzeit(k.zuletzt_gesehen):lokalisieren('no_contact','kein Kontakt gespeichert')]){const td=document.createElement('td');td.textContent=text;tr.append(td)}el('nutzer_praesenz').append(tr)}
  besuche=d.besuche||[];const auswahl=el('verlauf_nutzer'),vorher=auswahl.value;auswahl.replaceChildren();
  const alle=document.createElement('option');alle.value='';alle.textContent=(globalThis.kcD??String)('Alle Nutzer');auswahl.append(alle);
  for(const kennung of [...new Set(besuche.map(b=>b.kennung))].sort((a,b)=>a.localeCompare(b,'de'))){const o=document.createElement('option');o.value=kennung;o.textContent=kennung;auswahl.append(o)}
  auswahl.value=[...auswahl.options].some(o=>o.value===vorher)?vorher:'';verlaufZeigen();
  el('nutzer_historydatei').textContent=d.datei||'';
  const zeit=kontaktzeit(praesenzZeit);
  el('nutzer_praesenzstatus').textContent=(d.message&&globalThis.KCSprache?.t(d.message.code,d.message.params))||d.message?.text||d.fehler||lokalisieren('contact_as_of','Stand: '+zeit,{time:zeit});el('nutzer_praesenzstatus').className=d.fehler?'fehler':'hinweis'
 }
 function verlaufZeigen(){const von=el('verlauf_von').value,bis=el('verlauf_bis').value,
  anfang=von?new Date(von).getTime():-Infinity,ende=bis?new Date(bis).getTime():Infinity,nutzer=el('verlauf_nutzer').value;
  el('nutzer_history').replaceChildren();if(anfang>ende){el('verlauf_filterstatus').textContent=(globalThis.kcD??String)('Von muss vor Bis liegen.');return}
  const sichtbar=besuche.filter(b=>(!nutzer||b.kennung===nutzer)&&new Date(b.beginn).getTime()<=ende&&new Date(b.zuletzt_gesehen).getTime()>=anfang);
  for(const b of sichtbar){const tr=document.createElement('tr');for(const text of [b.kennung,b.projekte.join(', '),kontaktzeit(b.beginn),kontaktzeit(b.zuletzt_gesehen)]){const td=document.createElement('td');td.textContent=text;tr.append(td)}el('nutzer_history').append(tr)}
  el('verlauf_filterstatus').textContent=lokalisieren('visits_shown',sichtbar.length+' von '+besuche.length+' Besuchen angezeigt.',{shown:sichtbar.length,total:besuche.length});
 }
 for(const id of ['verlauf_nutzer','verlauf_von','verlauf_bis'])el(id).onchange=verlaufZeigen;
 el('verlauf_zuruecksetzen').onclick=()=>{for(const id of ['verlauf_nutzer','verlauf_von','verlauf_bis'])el(id).value='';verlaufZeigen()};
 async function laden(){if(ladend)return ladend;ladend=(async()=>{try{
  el('nutzerverwaltung').hidden=false;await globalThis.KCZugaenge?.laden();await praesenzLaden();
 }catch(e){meldung(e.message,true)}finally{ladend=null}})();return ladend}
 async function profileAktualisieren(){await globalThis.KCZugaenge?.laden?.()}
 el('nutzer_praesenzladen').onclick=()=>aktion(praesenzLaden);
 anfrage('/api/admin/session').then(s=>{if(s.admin)return laden()}).catch(e=>meldung(e.message,true));
 document.addEventListener?.('kc-sprache',()=>{if(praesenz)praesenzZeigen()});
 return {laden,profileAktualisieren};
})();
