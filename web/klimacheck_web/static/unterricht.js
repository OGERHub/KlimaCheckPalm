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
 const aktionsnamen={ansehen:'view',baum:'tree',rechteck:'unseal',vergleichen:'compare',planen:'plan',messen:'measure'};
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
    input.onchange=()=>{if(action==='vergleichen')erledigen(()=>paarLaden($('basis').value,$('massnahme').value))};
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
  const brauchtPaar=Object.values(angehakteAktionen()).some(a=>a.includes('vergleichen'));
  $('paar').hidden=!brauchtPaar;
  for(const key of ['basis','massnahme']){
   $(key).required=brauchtPaar;optionen($(key),[]);
  }
  if(!brauchtPaar||!projekt)return;
  const faelle=await api('/api/faelle?'+new URLSearchParams({standort:projekt}));
  if(nr!==auswahlNr)return;
  const fertig=faelle.filter(f=>f.status.zustand==='fertig'&&f.modus==='oberflaeche');
  for(const [key,ist,frueher] of [['basis',true,basis],['massnahme',false,massnahme]]){
   optionen($(key),fertig.filter(f=>(f.szenario_name==='ist')===ist).map(f=>[f.fall,f.titel||f.fall]));
   if(frueher)$(key).value=frueher;
  }
 }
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
  await paarLaden(k?.bindung.basis,k?.bindung.massnahme);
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
    kartieren:$('kartieren').checked,planen:$('planen').checked,aktionen:angehakteAktionen(),revision:daten.revision,pruefen};
   if(daten.admin){q.zugang=$('zugang').value||null;q.leitung=$('leitung').value||null}
   const d=await api('/api/unterricht',q);
   $('hinweise').replaceChildren(...d.hinweise.map(h=>Object.assign(document.createElement('li'),{
    textContent:t('step_issue',{step:text(h.schritt),issue:t('issue_'+h.grund)})
   })));
   $('status').textContent=d.gespeichert?t('saved'):d.fehler?t('check_pair'):d.hinweise.length?t('check_notes'):t('check_ok');
   if(d.gespeichert)await laden(d.id);
  }finally{knoepfe.forEach(b=>b.disabled=false)}
 }
 $('auswahl').onchange=()=>erledigen(kursAnzeigen);
 $('projekt').onchange=()=>erledigen(()=>paarLaden());
 $('pfad').onchange=()=>erledigen(async()=>{aktionenZeigen();await paarLaden()});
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
