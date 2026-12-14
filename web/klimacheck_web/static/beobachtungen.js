'use strict';

(async()=>{
 const $=id=>document.getElementById('obs-'+id);
 const t=(key,p)=>KCSprache.t('ui.observations.'+key,p);
 const parameter=new URLSearchParams(location.search);
 async function api(url, body){
  const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});
  const d=await r.json();
  if(!r.ok)throw Error(KCSprache.meldung(d,'ui.observations.failed',t('failed')));
  return d;
 }
 async function erledigen(element,fn){
  const taste=element?.querySelector('button');
  if(taste)taste.disabled=true;
  $('status').className='';$('status').textContent='';
  try{await fn()}
  catch(e){$('status').className='fehler';$('status').textContent=e.message}
  finally{if(taste)taste.disabled=false}
 }
 function optionen(feld,daten){
  feld.replaceChildren(new Option(t('select'),''));
  for(const [id,titel] of daten)feld.append(new Option(titel,id));
 }
 const standort=()=>$('projekt').value;
 let standNr=0, profil;
 function beispiel(){
  const url='/api/beobachtungen/beispiel?'+new URLSearchParams({standort:standort(),tag:$('tag').value});
  $('beispiel').hidden=!standort()||!$('tag').value;
  $('beispiel').href=url;
  $('demo').hidden=$('beispiel').hidden||!(profil?.admin||profil?.kursprojekte?.includes(standort()));
 }
 async function laden(){
  beispiel();$('import').hidden=!(profil?.admin||profil?.kursprojekte?.includes(standort()));$('ergebnis').hidden=true;$('herkunft').textContent='';
  const nr=++standNr;
  optionen($('reihe'),[]);optionen($('fall'),[]);
  if(!standort())return;
  const q=new URLSearchParams({standort:standort()});
  const [reihen,faelle]=await Promise.all([api('/api/beobachtungen?'+q),api('/api/faelle?'+q)]);
  if(nr!==standNr)return;
  optionen($('reihe'),reihen.map(r=>[r.id,`${r.dateiname} · ${r.synthetisch?t('synthetic'):r.quelle}`]));
  optionen($('fall'),faelle.filter(f=>f.status.zustand==='fertig').map(f=>[f.fall,f.titel||f.fall]));
 }
 $('projekt').onchange=()=>erledigen(null,laden);
 $('tag').onchange=beispiel;
 $('demo').onclick=()=>erledigen(null,async()=>{
  const projekt=standort(), tag=$('tag').value;
  $('demo').disabled=true;
  try{
   const csv=await fetch($('beispiel').href);
   if(!csv.ok){const d=await csv.json();throw Error(KCSprache.meldung(d,'ui.observations.failed',t('failed')))}
   const d=await api('/api/unterricht/beobachtungen',{
    standort:projekt,dateiname:'synthetisch-'+tag+'.csv',csv:await csv.text(),quelle:t('example_download'),
    lizenz:t('example_license'),methode:t('example_method'),erfasst_am:new Date().toISOString().slice(0,10),synthetisch:true
   });
   if(projekt!==standort())return;
   await laden();$('reihe').value=d.id;$('status').textContent=t('imported',{count:d.zeilen});
  }finally{$('demo').disabled=false}
 });
 $('import-form').onsubmit=e=>{
  e.preventDefault();
  const datei=$('datei').files[0];
  const ziel=standort();
  if(!datei||!ziel)return;
  erledigen(e.currentTarget,async()=>{
   if(datei.size>2*1024*1024)throw Error(KCSprache.t('msg.observations.file_size'));
   const d=await api('/api/unterricht/beobachtungen',{
    standort:ziel,dateiname:datei.name,csv:await datei.text(),quelle:$('quelle').value,lizenz:$('lizenz').value,
    methode:$('methode').value,erfasst_am:$('erfasst').value,synthetisch:$('synthetisch').checked
   });
   if(ziel!==standort())return;
   await laden();$('reihe').value=d.id;$('status').textContent=t('imported',{count:d.zeilen});
  });
 };
 $('vergleich').onsubmit=e=>{
  e.preventDefault();
  const ziel=standort(), nr=standNr;
  erledigen(e.currentTarget,async()=>{
   const q=new URLSearchParams({standort:ziel,reihe:$('reihe').value,fall:$('fall').value,groesse:$('groesse').value,toleranz_s:$('toleranz').value});
   $('ergebnis').hidden=true;$('herkunft').textContent='';
   const d=await api('/api/beobachtungen/vergleich?'+q);
   if(nr!==standNr)return;
   $('herkunft').textContent=[d.quelle.synthetisch?t('synthetic'):null,d.quelle.quelle,d.quelle.lizenz,d.quelle.methode].filter(Boolean).join(' · ');
   const spalten=['sensor','position','height','time','model_time','offset','interval','observed','model','delta','reason'];
   $('spalten').replaceChildren(...spalten.map(k=>Object.assign(document.createElement('th'),{scope:'col',textContent:t(k)})));
   const aus=document.createDocumentFragment();
   let passend=0;
   for(const z of d.werte){
    const tr=document.createElement('tr');
    if(z.model!==null)passend++;
    const werte=[z.sensor,`${z.lat_deg.toFixed(6)}, ${z.lon_deg.toFixed(6)}`,z.height_m,z.time_utc,z.model_time_utc,z.time_offset_s,z.interval_s,z.value,
                 z.model,z.model_minus_observed,z.reason?t('reason_'+z.reason):''];
    for(const v of werte)tr.append(Object.assign(document.createElement('td'),{textContent:v??'–'}));
    aus.append(tr);
   }
   $('werte').replaceChildren(aus);$('ergebnis').hidden=!d.werte.length;
   $('status').textContent=t('matches',{matches:passend,total:d.werte.length});
  });
 };
 await KCSprache.bereitstellen();
 await erledigen(null,async()=>{
  const [orte,p]=await Promise.all([api('/api/standorte'),api('/api/profil')]);
  optionen($('projekt'),orte.map(o=>[o.id,o.name||o.id]));
  $('projekt').value=orte.some(o=>o.id===parameter.get('standort'))?parameter.get('standort'):orte[0]?.id||'';
  profil=p;
  $('erfasst').value=new Date().toISOString().slice(0,10);
  await laden();
 });
})();
