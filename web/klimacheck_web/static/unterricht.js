'use strict';

(async()=>{
 const $=id=>document.getElementById('kurs-'+id);
 const t=(key,p)=>KCSprache.t('ui.course.'+key,p);
 const parameter=new URLSearchParams(location.search);
 const form=$('form');
 let daten, auswahlNr=0;
 const text=wert=>wert?.[KCSprache.sprache()]||wert?.de||wert?.en||'';
 async function api(url, body){
  const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});
  const d=await r.json();
  if(!r.ok)throw Error(KCSprache.meldung(d,'ui.course.failed',t('failed')));
  return d;
 }
 async function erledigen(fn){
  $('status').className='';$('status').textContent='';
  try{await fn()}
  catch(e){$('status').className='fehler';$('status').textContent=e.message}
 }
 function optionen(feld,daten,leer=t('choose')){
  feld.replaceChildren(new Option(leer,''));
  for(const [id,titel] of daten)feld.append(new Option(titel,id));
 }
 const aktionsnamen={ansehen:'view',baum:'tree',rechteck:'unseal',vergleichen:'compare',planen:'plan',messen:'measure',
  ist_zeigen:'show_baseline',plan_zeigen:'show_plan',idee:'idea',berechnen:'compute_idea',idee_ist:'idea_vs_baseline',idee_plan:'idea_vs_plan'};
 const PAARAKTIONEN=['vergleichen','ist_zeigen','plan_zeigen','idee_ist','idee_plan'];
 // Kurstexte je Schritt (4b-2 Punkt 5): Auftrag und Beleg in de und en, leer = Original, je Schritt zurücksetzbar
 function texteZeigen(texte={}){
  $('texte').replaceChildren();
  for(const s of daten.schritte[$('pfad').value]||[]){
   const box=document.createElement('details');box.dataset.schritt=s.id;
   box.append(Object.assign(document.createElement('summary'),{textContent:text(s.titel)}));
   for(const feld of ['auftrag','beleg'])for(const sprache of ['de','en']){
    const l=document.createElement('label'),info=Object.assign(document.createElement('button'),{type:'button',textContent:'i'});
    info.className='ibtn';const f=Object.assign(document.createElement('textarea'),{rows:feld==='auftrag'?4:2,
     maxLength:feld==='auftrag'?2000:1000,placeholder:s[feld]?.[sprache]||'',value:texte[s.id]?.[feld]?.[sprache]||''});
    f.dataset.feld=feld;f.dataset.sprache=sprache;
    // i-Knopf: Erklärung eingeklappt hinter dem Knopf
    const hilfe=Object.assign(document.createElement('small'),{className:'hint',hidden:true,textContent:t('texts_hint')});
    info.setAttribute('aria-label',t('texts_info'));info.setAttribute('aria-expanded','false');
    info.onclick=()=>{hilfe.hidden=!hilfe.hidden;info.setAttribute('aria-expanded',String(!hilfe.hidden))};
    l.append(document.createTextNode(t(feld==='auftrag'?'text_task':'text_evidence')+' · '+sprache.toUpperCase()+' '),info,f,hilfe);box.append(l);
   }
   const zurueck=Object.assign(document.createElement('button'),{type:'button',textContent:t('text_reset')});
   zurueck.onclick=()=>box.querySelectorAll('textarea').forEach(f=>{f.value=''});box.append(zurueck);
   if(Object.keys(texte[s.id]||{}).length)box.open=true;
   $('texte').append(box);
  }
 }
 function kurstexte(){
  const aus={};
  for(const f of $('texte').querySelectorAll('textarea'))if(f.value.trim()){
   const id=f.closest('[data-schritt]').dataset.schritt;((aus[id]??={})[f.dataset.feld]??={})[f.dataset.sprache]=f.value.trim()}
  return aus;
 }
 function angehakteAktionen(){
  return Object.fromEntries([...$('aktionen').querySelectorAll('[data-schritt]')].map(f=>
   [f.dataset.schritt,[...f.querySelectorAll('input:checked')].map(i=>i.value)]));
 }
 function aktionenZeigen(auswahl={}){
  $('aktionen').replaceChildren();
  for(const s of daten.schritte[$('pfad').value]||[]){
   if(!s.aktionen.length)continue;
   const box=document.createElement('fieldset');
   box.dataset.schritt=s.id;
   box.append(Object.assign(document.createElement('legend'),{textContent:text(s.titel)}));
   for(const action of s.aktionen){
    const l=Object.assign(document.createElement('label'),{className:'wahl'});
    const input=Object.assign(document.createElement('input'),{
     type:'checkbox',value:action,checked:(auswahl[s.id]??s.aktionen).includes(action)
    });
    input.onchange=()=>{if(PAARAKTIONEN.includes(action))erledigen(()=>paarLaden($('basis').value,$('massnahme').value))};
    l.append(input,document.createTextNode(KCSprache.t('ui.learning.action.'+aktionsnamen[action])));
    box.append(l);
   }
   $('aktionen').append(box);
  }
 }
 async function paarLaden(basis='',massnahme=''){
  const nr=++auswahlNr;
  const projekt=$('projekt').value;
  $('beobachtungen').hidden=!projekt;
  $('beobachtungen').href='/beobachtungen?'+new URLSearchParams({standort:projekt});
  const brauchtPaar=Object.values(angehakteAktionen()).some(a=>a.some(x=>PAARAKTIONEN.includes(x)));
  $('paar').hidden=!brauchtPaar;
  for(const key of ['basis','massnahme']){
   $(key).required=brauchtPaar;optionen($(key),[]);
  }
  if(!brauchtPaar||!projekt)return;
  const faelle=await api('/api/faelle?'+new URLSearchParams({standort:projekt}));
  if(nr!==auswahlNr)return;
  const fertig=faelle.filter(f=>f.status.zustand==='fertig'&&f.modus==='oberflaeche');
  istHoehen=Object.fromEntries(fertig.map(f=>[f.fall,f.h_max_m]));
  for(const [key,ist,frueher] of [['basis',true,basis],['massnahme',false,massnahme]]){
   optionen($(key),fertig.filter(f=>(f.szenario_name==='ist')===ist).map(f=>[f.fall,f.titel||f.fall]));
   if(frueher)$(key).value=frueher;
  }
  basisHoeheZeigen();
 }
 // Ist-Lauf niedriger gebaut als die Höchsthöhen des Projekts (creu 26.12.2026): nur ein Hinweis, Speichern geht.
 // Höhere Ideen ergeben ein anderes Gitter (h_max) und lassen sich mit diesem Ist-Lauf nicht vergleichen.
 let istHoehen={};
 function basisHoeheZeigen(){
  const h=daten.hoehen?.[$('projekt').value],lauf=istHoehen[$('basis').value],p=$('basis-hoehe');
  const grenze=h?Math.max(h.baum,h.gebaeude):null;
  p.hidden=$('paar').hidden||lauf==null||grenze==null||!(lauf<grenze-0.05);
  if(!p.hidden)p.textContent=t('baseline_lower_than_heights',{run:zahl(lauf),max:zahl(grenze)});
 }
 const zahl=v=>KCSprache.sprache?.()==='en'?String(Math.round(v*10)/10):String(Math.round(v*10)/10).replace('.',',');
 function vorschauAktualisieren(){
  const z=daten.konten[$('zugang').value];
  $('vorschau').hidden=!daten.admin||!z||z.profil!==$('auswahl').value;
 }
 async function kursAnzeigen(){
  const id=$('auswahl').value,k=daten.kurse[id];
  $('lernvorschau').hidden=!daten.admin||!k;
  if(k)$('lernvorschau').href='/#lernprofil='+encodeURIComponent(id);
  $('titel').value=k?.titel||'';
  optionen($('projekt'),Object.entries(daten.projekte));
  $('projekt').value=k?.bindung.projekt||(parameter.get('projekt')||'');
  $('projekt').disabled=!daten.admin;
  $('pfad').value=k?.bindung.id||parameter.get('lernpfad')||'';
  $('ablauf').value=k?.ablauf||(parameter.has('lernpfad')?'wissenschaft':'unterricht');
  $('kartieren').checked=k?.kartieren??true;$('planen').checked=k?.planen??true;
  $('kartieren').disabled=$('planen').disabled=!daten.admin;
  $('leitung').value=k?.leitung||'';
  $('zugang').value=Object.entries(daten.konten).find(([,z])=>id&&z.profil===id)?.[0]||'';
  vorschauAktualisieren();
  aktionenZeigen(k?.bindung.aktionen);
  texteZeigen(k?.bindung.texte);
  $('ausprobieren-zeile').hidden=!daten.freiwillig?.[$('pfad').value];$('ausprobieren').checked=k?.bindung.ausprobieren??true;
  hoehenZeigen();
  await paarLaden(k?.bindung.basis,k?.bindung.massnahme);
 }
 // Höchsthöhen des gewählten Projekts (creu 26.12.2026): nur für Projektleitung und Admin, eigener Knopf
 function hoehenZeigen(){
  const h=daten.hoehen?.[$('projekt').value];
  $('hoehen-box').hidden=!h;
  if(h){$('hoehe-baum').value=h.baum;$('hoehe-gebaeude').value=h.gebaeude}
 }
 async function hoehenSpeichern(){
  for(const id of ['hoehe-baum','hoehe-gebaeude'])if(!$(id).reportValidity())return;
  const d=await api('/api/unterricht/hoehen',{projekt:$('projekt').value,baum:Number($('hoehe-baum').value),
   gebaeude:Number($('hoehe-gebaeude').value)});
  daten.hoehen[$('projekt').value]=d.hoehen;hoehenZeigen();basisHoeheZeigen();
  $('status').textContent=t('heights_saved');
 }
 async function laden(aktiv=''){
  daten=await api('/api/unterricht');
  $('admin').hidden=!daten.admin;
  $('beispiel').hidden=!daten.admin||!daten.projekte.humf||parameter.get('lernpfad')==='mikroklima_messen_modellieren';
  $('zugaenge').hidden=!daten.admin;
  optionen($('auswahl'),Object.entries(daten.kurse).map(([id,k])=>[id,k.titel]),daten.admin?t('new'):t('choose'));
  $('auswahl').value=aktiv||(!daten.admin?Object.keys(daten.kurse)[0]:'')||'';
  optionen($('pfad'),Object.entries(daten.pfade).map(([id,titel])=>[id,text(titel)]));
  const nutzer=Object.entries(daten.konten).map(([login,z])=>[login,`${z.alias} · ${login}`]);
  optionen($('leitung'),nutzer,t('none'));
  optionen($('zugang'),nutzer,t('none'));
  await kursAnzeigen();
  form.hidden=false;
 }
 async function speichern(pruefen){
  if(!form.reportValidity()||[...form.querySelectorAll('button')].some(b=>b.disabled))return;
  const knoepfe=[...form.querySelectorAll('button:not([hidden])')];
  knoepfe.forEach(b=>b.disabled=true);
  try{
   const q={id:$('auswahl').value,titel:$('titel').value,projekt:$('projekt').value,ablauf:$('ablauf').value,
    lernpfad:$('pfad').value,basis:$('paar').hidden?null:$('basis').value||null,
    massnahme:$('paar').hidden?null:$('massnahme').value||null,
    kartieren:$('kartieren').checked,planen:$('planen').checked,aktionen:angehakteAktionen(),revision:daten.revision,pruefen,
    texte:kurstexte(),...($('ausprobieren-zeile').hidden?{}:{ausprobieren:$('ausprobieren').checked})};
   if(daten.admin){q.zugang=$('zugang').value||null;q.leitung=$('leitung').value||null}
   const d=await api('/api/unterricht',q);
   $('hinweise').replaceChildren(...d.hinweise.map(h=>Object.assign(document.createElement('li'),{
    textContent:t('step_issue',{step:text(h.schritt),issue:t('issue_'+h.grund)})
   })));
   // ungeeignete Läufe sofort mit Grund (4b-2 Punkt 5); nicht gespeichert
   if(d.fehler)$('status').className='fehler';
   $('status').textContent=d.gespeichert?t('saved'):d.fehler?t('check_pair')+' '+KCSprache.t('ui.course.issue_'+d.fehler):d.hinweise.length?t('check_notes'):t('check_ok');
   if(d.gespeichert)await laden(d.id);
  }finally{knoepfe.forEach(b=>b.disabled=false)}
 }
 $('auswahl').onchange=()=>erledigen(kursAnzeigen);
 $('projekt').onchange=()=>erledigen(()=>{hoehenZeigen();return paarLaden()});
 $('hoehen-speichern').onclick=()=>erledigen(hoehenSpeichern);
 $('pfad').onchange=()=>erledigen(async()=>{aktionenZeigen();texteZeigen();$('ausprobieren-zeile').hidden=!daten.freiwillig?.[$('pfad').value];await paarLaden()});
 // i-Knöpfe der Seite: Erklärung eingeklappt dahinter
 for(const b of document.querySelectorAll('.ibtn[aria-controls]'))b.onclick=()=>{const h=document.getElementById(b.getAttribute('aria-controls'));h.hidden=!h.hidden;b.setAttribute('aria-expanded',String(!h.hidden))};
 // Läufe und Lernzugang sofort prüfen (4b-2 Punkt 5): Gründe erscheinen ohne Speichern
 $('basis').addEventListener('change',basisHoeheZeigen);
 for(const id of ['basis','massnahme','zugang'])$(id).addEventListener('change',()=>{if($('pfad').value&&$('projekt').value)erledigen(()=>speichern(true))});
 $('zugang').onchange=vorschauAktualisieren;
 $('pruefen').onclick=()=>erledigen(()=>speichern(true));
 form.onsubmit=e=>{e.preventDefault();erledigen(()=>speichern(false))};
 $('vorschau').onclick=()=>erledigen(async()=>{
  await api('/api/admin/ansicht',{login:$('zugang').value});
  location.assign('/');
 });
 await KCSprache.bereitstellen();
 await erledigen(()=>laden());
})();
