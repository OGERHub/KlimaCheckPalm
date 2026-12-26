/* Rolle und Nutzer im gemeinsamen Profileditor (Nutzerverwaltung Schritt 2, DECISIONS 14.12.2026).
   Ein Nutzer speichert nur Abweichungen von seiner Rolle: {profil:{bereich:{feld:wert}}, rechte:{recht:bool}}.
   Dieselben Felder und Regeln wie zugaenge.PROFILFELDER und zugaenge.wirksames_profil im Server. */
'use strict';
var KCZugangseditor=(()=>{
 // darstellung.modus wertet seit Teil 4a-C (D1) niemand mehr aus; der Editor zeigt und vergleicht es nicht
 const PROFILFELDER={darstellung:['wechsel','ablauf','assistent','kartentitel','lernpfad'],
  unterricht:['werkzeuge','materialien','baumvorlagen','wetter','auswertungen','baumparameter_frei'],
  rechnung:['profil','werte','veraenderbar']};
 const ENTFERNEN={$entfernen:true};
 const kopie=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x));
 const objekt=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 function gleich(a,b){
  if(objekt(a)&&objekt(b))return Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>k in b&&gleich(a[k],b[k]));
  if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every((v,i)=>gleich(v,b[i]));
  return a===b;
 }
 const entfernt=v=>objekt(v)&&gleich(v,ENTFERNEN);
 // Fehlende optionale Felder wirken wie ihr Standardwert; so erzeugt das Formular keine Scheinabweichungen.
 function wert(p,bereich,feld){
  if(bereich==='darstellung'&&feld==='ablauf'&&p.darstellung.ablauf==='wahl')return 'wissenschaft';   // gleiche Stufe Forschung
  if(feld in p[bereich])return p[bereich][feld];
  if(bereich==='darstellung'&&feld==='ablauf')return 'wissenschaft';
  if(bereich==='darstellung'&&feld==='kartentitel')return 'study_area';
  if(bereich==='unterricht'&&feld==='baumparameter_frei')return p.unterricht.baumvorlagen===null;
  return undefined;
 }
 function anwenden(rolle,abweichungen={}){
  const p=kopie(rolle);
  for(const [bereich,felder] of Object.entries(abweichungen.profil||{}))
   for(const [feld,v] of Object.entries(felder)){if(entfernt(v))delete p[bereich][feld];else p[bereich][feld]=kopie(v)}
  const rechte=abweichungen.rechte||{};
  if(Object.keys(rechte).length){const alle=new Set([...rolle.rechte,...Object.keys(rechte)]);
   p.rechte=[...alle].filter(r=>rechte[r]??rolle.rechte.includes(r))}
  return p;
 }
 function abweichungen(rolle,p){
  const profil={},rechte={};
  for(const [bereich,felder] of Object.entries(PROFILFELDER))for(const feld of felder){
   const r=wert(rolle,bereich,feld),w=wert(p,bereich,feld);
   if(gleich(r,w))continue;
   (profil[bereich]??={})[feld]=w===undefined?{...ENTFERNEN}:kopie(w);
  }
  const rolleRechte=new Set(rolle.rechte),eigene=new Set(p.rechte);
  for(const r of new Set([...rolleRechte,...eigene]))if(rolleRechte.has(r)!==eigene.has(r))rechte[r]=eigene.has(r);
  return {profil,rechte};
 }
 // Für den Server: alle Rechte mit ihrem wirksamen Wert, damit eine Zurücknahme auch gespeicherte Abweichungen löscht.
 const rechteVoll=(p,alle)=>Object.fromEntries(alle.map(r=>[r,p.rechte.includes(r)]));
 const anzahl=a=>Object.keys(a?.rechte||{}).length+Object.values(a?.profil||{}).reduce((n,f)=>n+Object.keys(f).length,0);
 // Markierung im Editor: Felder der Rolle grau, abweichende Felder hervorgehoben, je Feld „Abweichung zurücknehmen“.
 function markieren(felder,rolle,p,{zuruecknehmen,text}){
  const abw=abweichungen(rolle,p);
  for(const {pfad,ort} of felder){
   const e=ort();if(!e)continue;
   const [bereich,feld]=pfad.split('.'),weicht=bereich==='rechte'?Object.keys(abw.rechte).length>0:!!abw.profil[bereich]?.[feld];
   e.classList.toggle('feld-rolle',!weicht);e.classList.toggle('feld-abweichend',weicht);
   let knopf=[...e.children].find(k=>k.dataset?.zuruecknehmen===pfad);
   if(weicht&&!knopf){knopf=document.createElement('button');knopf.type='button';knopf.className='zuruecknehmen';
    knopf.dataset.zuruecknehmen=pfad;knopf.onclick=()=>zuruecknehmen(bereich,feld);e.append(knopf)}
   if(knopf){knopf.hidden=!weicht;knopf.textContent=text('revert_deviation','Abweichung zurücknehmen')}
  }
  return abw;
 }
 function entmarkieren(wurzel){
  wurzel.querySelectorAll('.feld-rolle,.feld-abweichend').forEach(e=>e.classList.remove('feld-rolle','feld-abweichend'));
  wurzel.querySelectorAll('[data-zuruecknehmen]').forEach(k=>k.remove());
 }
 // Rollenansicht (Abnahme 14.12.): Felder mit Rollenwert und „weicht ab bei“. Rechte ohne die Rechte, die es nur am
 // Zugang gibt; der PALM-Expertenmodus ist ein eigenes Feld.
 const NUR_AM_ZUGANG=['palm_bearbeiten'];
 const FELDER=[['rechte','Rechte'],['rechte.palm_bearbeiten','PALM-Expertenmodus'],
  ['darstellung.wechsel','Wechsel zu niedrigeren Stufen'],['darstellung.ablauf','Höchste Stufe'],
  ['darstellung.kartentitel','Kartentitel'],['darstellung.assistent','Simulationsassistent'],['darstellung.lernpfad','Lernpfad'],
  ['unterricht.werkzeuge','Werkzeuge'],['unterricht.materialien','Materialien'],['unterricht.baumvorlagen','Baumvorlagen'],
  ['unterricht.wetter','Wetterlagen'],['unterricht.auswertungen','Auswertungen'],['unterricht.baumparameter_frei','Freie Baumparameter'],
  ['rechnung.profil','Rechenprofil'],['rechnung.werte','Rechenwerte'],['rechnung.veraenderbar','Veränderbare Einstellungen']]
  .map(([pfad,de])=>({pfad,de,key:'role_field.'+pfad}));
 const rollenrechte=p=>p.rechte.filter(r=>!NUR_AM_ZUGANG.includes(r)).sort();
 function feldwert(p,pfad){
  if(pfad==='rechte')return rollenrechte(p);
  if(pfad==='rechte.palm_bearbeiten')return p.rechte.includes('palm_bearbeiten');
  const [b,f]=pfad.split('.');return wert(p,b,f);
 }
 const abweichendeFelder=(rolle,abw)=>{const p=anwenden(rolle,abw||{});
  return FELDER.filter(f=>!gleich(feldwert(rolle,f.pfad),feldwert(p,f.pfad))).map(f=>f.pfad)};
 const rechteDifferenz=(vorher,nachher)=>({hinzu:nachher.filter(r=>!vorher.includes(r)).sort(),weg:vorher.filter(r=>!nachher.includes(r)).sort()});
 // Rollenwert für einen Nutzer übernehmen: Daten für zugang_aendern und die Rechte, die hinzukommen oder wegfallen.
 function uebernahme(rolle,abw,pfad){
  const p=anwenden(rolle,abw||{}),neu=kopie(p);
  if(pfad==='rechte')neu.rechte=[...rollenrechte(rolle),...p.rechte.filter(r=>NUR_AM_ZUGANG.includes(r))];
  else if(pfad==='rechte.palm_bearbeiten')neu.rechte=p.rechte.filter(r=>r!=='palm_bearbeiten');
  else{const [b,f]=pfad.split('.');if(f in rolle[b])neu[b][f]=kopie(rolle[b][f]);else delete neu[b][f]}
  const daten={profil:abweichungen(rolle,neu).profil};
  if(pfad==='rechte'){const alle=new Set([...rolle.rechte,...p.rechte,...Object.keys(abw?.rechte||{})]);
   daten.rechte=Object.fromEntries([...alle].filter(r=>!NUR_AM_ZUGANG.includes(r)).map(r=>[r,neu.rechte.includes(r)]))}
  if(pfad==='rechte.palm_bearbeiten')daten.rechte={palm_bearbeiten:false};
  return {daten,rechte:rechteDifferenz(p.rechte,neu.rechte)};
 }
 // Beim Speichern einer Rolle: je geändertem Feld, bei wie vielen ihrer Nutzer sich der wirksame Wert ändert.
 function wirkung(alt,neu,abweichungsliste){
  return FELDER.filter(f=>!gleich(feldwert(alt,f.pfad),feldwert(neu,f.pfad))).map(f=>({pfad:f.pfad,von:abweichungsliste.length,
   wirkt:abweichungsliste.filter(a=>!gleich(feldwert(anwenden(alt,a||{}),f.pfad),feldwert(anwenden(neu,a||{}),f.pfad))).length}));
 }
 return {PROFILFELDER,FELDER,anwenden,abweichungen,rechteVoll,anzahl,markieren,entmarkieren,gleich,feldwert,abweichendeFelder,
  uebernahme,wirkung,rechteDifferenz};
})();
if(typeof module!=='undefined')module.exports=KCZugangseditor;
