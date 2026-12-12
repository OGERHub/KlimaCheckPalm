/* Darstellung und Auswahl der vom Server durchgesetzten Unterrichtsprofile. */
'use strict';
var KCProfil = (() => {
 let stand=null, beobachter=null,bibliothek=new Set(),namen=new Map();
 const elem=id=>document.getElementById(id);
 function textKey(name,deutsch,params){
  const key='ui.profile_ui.'+name,wert=globalThis.KCSprache?.t(key,params);
  return wert&&wert!==key?wert:deutsch.replace(/\{([a-z_]+)\}/g,(m,n)=>params?.[n]??m);
 }
 const werkzeuge={rechteck:'belag',bodenprofil:'belag',vzelle:'vegetation_zellen',baum:'baum',entfernen:'baum_entfernen',p3d:'palm_baum',p3dweg:'palm_baum_entfernen',fassade:'fassadengruen',dach:'dachgruen',neubau:'gebaeude',abriss:'abriss',gaendern:'gebaeude_aendern'};
 const gruppe=g=>({utci:'utci',bio_utci:'utci',bio_perct:'pt',bio_mrt:'mrt',sw_dir:'schatten',direct_sun:'schatten',sun_hours:'schatten',tsurf:'ofl',ta2m:'luft',ta_2m:'luft',wind:'wind',bilanz:'bilanz',tiefe:'tiefe',rad_net:'bilanz',shf:'bilanz',qsws:'bilanz',ghf:'bilanz'}[g.replace(/_av$/,'')]||'weitere');
 const aktiv=()=>stand&&!stand.admin;
 const auswahl=(feld,w)=>!aktiv()||stand.profil.unterricht[feld]===null||stand.profil.unterricht[feld].includes(w);
 const startzuordnung=()=>stand&&!stand.admin?stand.start||null:null;
 const recht=r=>!(startzuordnung()&&r==='projekte_verwalten')&&(!aktiv()||stand.profil.rechte.includes(r));
 const frei=k=>!aktiv()||stand.offen||stand.profil.rechnung.veraenderbar===null||stand.profil.rechnung.veraenderbar.includes(k);
 function weg(el,an){if(el)el.classList.toggle('profil-weg',!!an)}
 function darstellung(wunsch){if(!stand)return false;const d=stand.profil.darstellung;return (stand.admin||d.wechsel)&&wunsch!==null?wunsch:d.modus==='ausfuehrlich'}
 function kartentitel(){const d=stand?.profil.darstellung;return d?.kartentitel??(d?.ablauf==='entdecken'?'schoolyard':'study_area')}
 function hatLernpfad(){return !!stand?.lernpfad||stand?.profil.darstellung.assistent?.lernmodus===true}
 function werkzeug(w){return w==='info'||(stand?.szenarioschutz===1&&recht('szenarien_bearbeiten')&&auswahl('werkzeuge',werkzeuge[w]))}
 function groesse(g){return auswahl('auswertungen',gruppe(g))}
 function baum(m){
  if(!aktiv()||!['baum','palm_baum'].includes(m.typ)||stand.profil.unterricht.baumvorlagen===null)return m;
  const id=elem('baumvorlage').value,t=stand.profil.unterricht.baumvorlagen.find(t=>t.id===id&&t.massnahme.typ===m.typ);
  if(!t)throw Error(textKey('tree_required',"Eine freigegebene Baumvorlage wählen."));
  if(stand.profil.unterricht.baumparameter_frei){
   const basis={...t.massnahme},felder=m.typ==='baum'?['hoehe','kronenansatz','kronenradius','dichte','art']:['hoehe','kronendurchmesser','lai'];
   for(const k of felder){delete basis[k];if(m[k]!==undefined)basis[k]=m[k]}
   return {...basis,x:m.x,y:m.y,vorlage:t.id};
  }
  return {...t.massnahme,x:m.x,y:m.y,vorlage:t.id};
 }
 function baumfeld(w){
  const t=aktiv()?stand.profil.unterricht.baumvorlagen:null,typ=werkzeuge[w],an=t!==null&&['baum','palm_baum'].includes(typ);
  weg(elem('baumvorlagenbox'),!an);
  weg(elem('part').closest('label'),an&&typ==='palm_baum');
  if(!an)return;
  const s=elem('baumvorlage'),alt=s.value;s.replaceChildren();
  const hinten=v=>/^(rieke|christ?)baum\b/i.test(v.name);
  t.filter(t=>t.massnahme.typ===typ).sort((a,b)=>Number(hinten(a))-Number(hinten(b))).forEach(t=>{const o=document.createElement('option');o.value=t.id;const latein=t.massnahme.gattung;o.dataset.name=t.name;if(latein)o.dataset.gattung=latein;o.textContent=t.name;if(bibliothek.has(latein)){o.dataset.bibliothek='1';o.style.color='#1b6b42'}s.appendChild(o)});
  if([...s.options].some(o=>o.value===alt))s.value=alt;
  const frei=!!stand.profil.unterricht.baumparameter_frei;
  const vorbelegen=()=>{bibliotheksfarbe(s);if(!frei)return;const m=t.find(v=>v.id===s.value)?.massnahme||{};
   const felder=typ==='baum'?{bh:'hoehe',ba:'kronenansatz',br:'kronenradius',bd:'dichte',bart:'art'}:{ph:'hoehe',pk:'kronendurchmesser',pl:'lai'};
   Object.entries(felder).forEach(([id,k])=>{elem(id).value=m[k]??''});
  };
  baumnamenSetzen();vorbelegen();s.onchange=vorbelegen;
  document.querySelectorAll('.werkzeugfeld').forEach(f=>{if(f.dataset.fuer===w)f.classList.toggle('an',frei)});
 }
 function bibliotheksfarbe(s){s.style.color=s.selectedOptions[0]?.dataset.bibliothek==='1'?'#1b6b42':''}
 function baumnamenSetzen(){if(typeof document==='undefined')return;const einfach=!document.body.classList.contains('erweitert');
  for(const id of ['part','baumvorlage'])for(const o of elem(id).options){if(!o.dataset.gattung)continue;
   const latein=o.dataset.gattung,key='species.'+latein+'.name',lokal=globalThis.KCSprache?.t(key);
   const name=lokal&&lokal!==key?lokal:namen.get(latein);
   let anzeige=o.dataset.name;
   if(einfach&&name&&anzeige===latein)anzeige=latein==='Default'||name===latein?name:name+' ('+latein+')';
   o.textContent=anzeige+(o.dataset.zusatz||'')+(o.dataset.bibliothek==='1'?' · '+textKey('library_values',"Bibliothekswerte"):'')}
 }
 function baumkatalog(g){bibliothek=new Set(g.filter(v=>v.projektwerte).map(v=>v.gattung));namen=new Map(g.map(v=>[v.gattung,v.bezeichnung??v.deutsch]));baumnamenSetzen();const s=elem('part');bibliotheksfarbe(s);s.addEventListener('change',()=>bibliotheksfarbe(s))}
 function einstellungen(b){
  if(!aktiv()||stand.offen)return b;
  const aus={...b};Object.entries(stand.rechnung).forEach(([k,v])=>{if(!frei(k))aus[k]=v});return aus;
 }
 function rechenfelder(){
  if(!aktiv()||stand.offen)return;
  const ids={puffer:'puffer',transpiration:'transpiration',kontext:'kontext',von:'von',bis:'bis',tag:'tag',modus:'modus',winddamp:'winddamp',baeume_weglassen:'weglassen',sonne_ab:'sonneab'};
  Object.entries(ids).forEach(([k,id])=>{const e=elem(id),v=stand.rechnung[k];if(!e)return;
   if(e.type==='checkbox')e.checked=!!v;else if(v!==null)e.value=v;e.disabled=!frei(k)});
  elem('sonnefenster').checked=stand.rechnung.sonne_ab!==null;elem('sonnefenster').disabled=!frei('sonne_ab');
  const a=stand.rechnung.antrieb_reihe?'reihe:'+stand.rechnung.antrieb_reihe:stand.rechnung.antrieb;
  if([...elem('antrieb').options].some(o=>o.value===a))elem('antrieb').value=a;
  if(typeof antriebFelder==='function')antriebFelder();
  if(!frei('tag'))elem('tag').value=stand.rechnung.tag;
  elem('antrieb').disabled=!frei('antrieb')&&!frei('antrieb_reihe');
  elem('windmin').disabled=!frei('wind_min');
 }
 function kurztexte(){
  const lang=document.body.classList.contains('erweitert');
  document.querySelectorAll('[title],[data-langtitel]').forEach(e=>{
   if(lang){if(e.dataset.langtitel&&!e.hasAttribute('title'))e.title=e.dataset.langtitel}
   else if(e.title&&e.title.length>65){e.dataset.langtitel=e.title;e.removeAttribute('title')}
  });
 }
 function sichtbarkeit(){
  if(!stand)return;
  if(elem('leerprojektneu'))elem('leerprojektneu').hidden=!stand.leerprojekt;
  if(elem('opendataneu'))elem('opendataneu').hidden=!stand.opendata_import;
  const sicher=stand.szenarioschutz===1;if(elem('schutzversion'))elem('schutzversion').hidden=sicher;
  if(!sicher)for(const id of ['szneu','szimport','szbeschreiben','szloeschen','zurueck','rechnen','nurbauen','rezeptneu','rezeptbau','bdstart']){if(elem(id))elem(id).disabled=true}
  document.querySelectorAll('#werkzeuge [data-w]').forEach(e=>weg(e,!werkzeug(e.dataset.w)));
  const zuordnung={projektneu:'projekte_verwalten',szneu:'szenarien_bearbeiten',zurueck:'szenarien_bearbeiten',szbeschreiben:'szenarien_bearbeiten',szloeschen:'szenarien_bearbeiten',szexport:'exportieren',szimport:'importieren',qgisexport:'exportieren',lieferknopf:'exportieren',rechnen:'rechnen',nurbauen:'rechnen',rezeptneu:'rechnen',batchbox:'batch',antriebspeichern:'wetter_bearbeiten',planknopf:'plaene_hochladen',vektorupload:'plaene_hochladen',modellpaketexport:'exportieren'};
  const projektwahl=elem('standort').selectedOptions[0];
  const bereich=projektwahl?.dataset.bereich;
  const referenz=stand.konto&&(bereich==='referenz'||!!stand.beobachter||!!stand.ansicht_als);   // Zugangsmodell 2: nur lesend
  const zugewiesen=bereich==='zugewiesen';
  const referenzAktionen=['szneu','szimport','batchbox','rechnen','nurbauen','rezeptneu','vektorupload','modellpaketexport'];
  Object.entries(zuordnung).forEach(([id,r])=>{
   const e=elem(id),gemeinsam=stand.konto&&['antriebspeichern','planknopf'].includes(id)&&!(id==='planknopf'&&stand.modell===2&&bereich==='meine_arbeit'&&!referenz);
   weg(e&&e.tagName==='INPUT'&&e.type==='file'?e.parentElement:e,!recht(r)||gemeinsam
       ||((referenz||zugewiesen)&&referenzAktionen.includes(id))||(zugewiesen&&id==='szloeschen'));
  });
  weg(elem('antriebname'),stand.konto);
  const neuesSzenario=!!projektwahl&&sicher&&!referenz&&!zugewiesen;
  const kopieAnlegen=neuesSzenario&&recht('szenarien_bearbeiten');
  if(elem('szneueinstellungen'))elem('szneueinstellungen').hidden=!kopieAnlegen&&!(neuesSzenario&&recht('importieren'));
  if(elem('szversionskopie'))elem('szversionskopie').hidden=!kopieAnlegen||elem('szversionenladen').disabled;
  if(elem('szzuweisungshinweis'))elem('szzuweisungshinweis').hidden=!zugewiesen;
  if(elem('referenzhinweis'))elem('referenzhinweis').hidden=!(referenz&&!zugewiesen&&!stand.nur_zugewiesen&&recht('szenarien_bearbeiten'));
  document.querySelectorAll('[data-loeschen]').forEach(e=>weg(e,!recht('laeufe_loeschen')));
  document.querySelectorAll('[data-start],[data-archiv],[data-notiz]').forEach(e=>weg(e,zugewiesen||(e.hasAttribute('data-start')&&!recht('rechnen'))));
  weg(elem('modellexport'),!recht('exportieren'));
  const fallPlanen=!referenz&&!zugewiesen&&recht('rechnen');
  if(elem('falleinstellen'))elem('falleinstellen').hidden=!fallPlanen;
  if(elem('modellflussplanen'))elem('modellflussplanen').disabled=!projektwahl||!fallPlanen;
  if(elem('palmexpertebox')){
   elem('palmexpertebox').hidden=!stand.palm_bearbeiten||!fallPlanen;
   if(elem('palmexpertebox').hidden)elem('palmexperte').checked=false;
  }
  if(elem('lernpfadstart'))elem('lernpfadstart').hidden=!hatLernpfad();
  if(elem('kursleitunglink'))elem('kursleitunglink').hidden=!stand.kursprojekte?.length;
  weg(elem('rezeptbearbeiten'),referenz||zugewiesen||!recht('rechnen'));
  document.querySelectorAll('[data-profil],[data-log],[data-grund],[data-simseite="s_protokoll"],a[href="/werkzeuge"]').forEach(e=>weg(e,!recht('diagnose')));
  weg(elem('befehlbox'),!recht('diagnose'));
  if(aktiv()){
   const wechsel=stand.profil.darstellung.wechsel;weg(elem('erweitert').closest('label'),!wechsel);elem('erweitert').disabled=!wechsel;
   document.querySelectorAll('#antriebfelder input').forEach(e=>e.disabled=!recht('wetter_bearbeiten'));
  }
  const mo={utci:'utci',pt:'pt'};[...elem('k1art').options].forEach(o=>o.disabled=!auswahl('auswertungen',mo[o.value]));
  if(elem('k1art').selectedOptions[0]?.disabled)elem('k1art').value=[...elem('k1art').options].find(o=>!o.disabled)?.value||'';
  weg(elem('ergebniskarte_utci'),!auswahl('auswertungen','utci')&&!auswahl('auswertungen','pt'));
  weg(elem('ergebniskarte_mrt'),!auswahl('auswertungen','mrt'));weg(elem('ergebniskarte_ofl'),!auswahl('auswertungen','ofl'));
  const gitter=elem('einzelkarten'),n=[...gitter.children].filter(e=>!e.classList.contains('profil-weg')).length;
  gitter.style.gridTemplateColumns=`repeat(${Math.max(1,n)},minmax(0,1fr))`;
 }
 function identitaetZeigen(){
  const anzeige=elem('profilname');
  if(!stand||!anzeige)return;
  const profil=stand.profil.titel;
  if(stand.admin){
   anzeige.textContent=textKey('identity_admin','Admin · Standardprofil {profile}',{profile:profil});
   return;
  }
  const login=stand.login||stand.ansicht_als,alias=stand.alias;
  const name=alias&&login&&alias!==login?`${alias} (${login})`:alias||login;
  const werte={account:name||textKey('shared_access','Gemeinsamer Zugang'),profile:profil};
  if(stand.ansicht_als){
   anzeige.textContent=textKey('identity_preview','Ansicht als {account} · Profil {profile} · nur lesend',werte);
   return;
  }
  anzeige.textContent=stand.beobachter
   ?textKey('identity_observer','{account} · Profil {profile} · {role}',{...werte,role:seitentext('ui.access_admin.observer','Beobachter')})
   :textKey('identity','{account} · Profil {profile}',werte);
 }
 // Die Materialauswahl des Profils schränkt nur Katalog- und Paketmaterialien ein; eigene liefert der Server nur mit Recht.
 function materialErlaubt(o){return !!o.dataset?.bibliothek||auswahl('materialien',o.dataset?.profilMaterial||o.value)}
 function anwenden(){
  if(!stand)return;
  identitaetZeigen();
  if(elem('meinearbeit'))elem('meinearbeit').hidden=stand.arbeitsuebersicht!==true;
  if(stand.konto&&elem('logeditor')){
   elem('logeditor').textContent=(globalThis.kcD??String)('Herunterladen');elem('logeditor').title=(globalThis.kcD??String)('Ganzes Log herunterladen');
   elem('logtext').title=(globalThis.kcD??String)('Doppelklick: herunterladen');
  }
  elem('adminlink').title=stand.admin?textKey('admin_signed_in',"Admin angemeldet"):textKey('admin_panel',"Profilverwaltung");
  if(elem('zugangloeschen'))elem('zugangloeschen').hidden=!stand.zugang_loeschbar;
  const s=elem('material'),alt=s.value;[...s.options].forEach(o=>{if(!materialErlaubt(o))o.remove()});
  if([...s.options].some(o=>o.value===alt))s.value=alt;
  sichtbarkeit();kurztexte();baumnamenSetzen();
 }
 async function abmelden(){
  const r=await fetch('/api/abmelden',{method:'POST',cache:'no-store'});
  if(!r.ok)throw Error(textKey('sign_out_failed',"Abmeldung fehlgeschlagen. Bitte erneut versuchen."));
  location.assign('/anmelden');
 }
 async function zugangLoeschen(){
  const r=await fetch('/api/zugang',{method:'DELETE',cache:'no-store'});
  if(!r.ok)throw Error(textKey('account_delete_failed',"Zugang konnte nicht gelöscht werden. Bitte erneut versuchen."));
  location.assign('/anmelden');
 }
 async function laden(){const r=await fetch('/api/profil?besuch=neu',{cache:'no-store'}),d=await r.json();if(!r.ok)throw Error(d.detail||textKey('profile_unreadable',"Unterrichtsprofil nicht lesbar"));stand=d;return d}
 function beobachten(){
  if(beobachter)return;
  beobachter=new MutationObserver(()=>{sichtbarkeit();kurztexte()});
  beobachter.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['title']});
  setInterval(async()=>{try{const r=await fetch('/api/profil'+(stand.besuch?'?besuch='+encodeURIComponent(stand.besuch):''),{cache:'no-store'});if(r.status===403){location.href='/anmelden';return}if(!r.ok)return;const d=await r.json();stand.besuch=d.besuch;if(d.revision!==stand.revision||d.admin!==stand.admin)location.reload()}catch(e){}},20000);
 }
 if(typeof document!=='undefined')document.addEventListener('kc-sprache',()=>{
  identitaetZeigen();
  const link=elem('adminlink');if(link)link.title=stand?.admin?textKey('admin_signed_in','Admin angemeldet'):textKey('admin_panel','Profilverwaltung');
  if(elem('part')&&elem('baumvorlage'))baumnamenSetzen();
 });
 return {laden,abmelden,zugangLoeschen,anwenden,beobachten,darstellung,kartentitel,hatLernpfad,startzuordnung,werkzeug,groesse,baum,baumfeld,einstellungen,rechenfelder,kurztexte,baumkatalog,baumnamenSetzen,aktuell:()=>stand,
         // Reine Funktionen auch ohne Browser prüfbar.
         gruppe,auswahl,recht,materialErlaubt,_setzen:d=>{stand=d}};
})();
if(typeof module!=='undefined')module.exports=KCProfil;
