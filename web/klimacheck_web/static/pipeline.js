/* Adminübersicht: ausschließlich GET, bewusst ohne periodischen Timer. */
(()=>{'use strict';
 const el=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const namen={laeuft:'Läuft',wartet:'Wartet auf Ressourcen',vorbereitung:'Wird vorbereitet',geplant:'Batch noch nicht gestartet',batch_offen:'Im aktiven Batch vorgesehen',vorbereitet:'Vorbereitet',fertig:'Fertig',abgebrochen:'Abgebrochen',job_fehlt:'Jobordner fehlt',eingabeartefakt:'Nur Eingabedateien vorhanden'};
 const farbe=key=>{let h=0;for(const c of key)h=(Math.imul(h,31)+c.codePointAt(0))|0;return 'farb-'+((h>>>0)%6)};
 const gib=n=>Number.isFinite(n)?(n/1024**3).toFixed(1)+' GiB':'unbekannt';
 const globalFarbe=farbe;
 function domain(f){let key=f.laufkennzeichnung?.domain;if(!key||key==='ohne_projekt')key=f.standort;
  if(!key){const n=f.fall||'';key=n.startsWith('kc_opendata_steinmuehle_')?'opendata_steinmuehle':n.startsWith('kc_liebig_')?'liebig':n.startsWith('kc_steinmuehle_')?'steinmuehle':n.startsWith('kb_')||n.includes('legacy')?'legacy_hof':'ohne_projekt'}
  const bekannt={liebig:['Liebig','liebig',0],opendata_steinmuehle:['OpenData Steinmühle','opendata',1],steinmuehle:['Steinmühle','steinmuehle',2],legacy_hof:['Synthetisch / Legacy','synthetisch',3]};
  const [name,farbe,sortierung]=bekannt[key]||[key==='ohne_projekt'?'Ohne Projektzuordnung':key,null,4];
  return {key,name,klasse:farbe?'domain-'+farbe:globalFarbe(key),sortierung};
 }
 function inhalt(f){if(f.laufkennzeichnung){const key=f.laufkennzeichnung.tags[0]||'ohne-tag';return {key,name:key==='ohne-tag'?'Ohne Tags':key,klasse:farbe('tag:'+key)}}const s=f.szenario||'',n=f.fall||'';
  let key=+f.ensemble>0?'streuung':s==='ist'?'ist':({dc_entsiegelung:'entsiegelung',dc_baeume:'baeume',dc_kombi:'kombi',dc_alle:'gesamt'})[s];
  if(!key)key=n.includes('referenz')||n.includes('_ref_')?'referenz':n.startsWith('kb_')?'pruefung':s?'variante':'pruefung';
  const namen={ist:'Istzustand',entsiegelung:'Entsiegelung',baeume:'Bäume',kombi:'Bäume + Entsiegelung',gesamt:'Gesamtvariante',streuung:'LES-Streuung',referenz:'Referenz',pruefung:'Technischer Prüffall',variante:'Weitere Variante'};
  return {key,name:namen[key],klasse:'inhalt-'+key};
 }
 function inhalte(f){return f.laufkennzeichnung?f.laufkennzeichnung.tags.map(key=>({key,name:key,klasse:farbe('tag:'+key)})):[inhalt(f)]}
 function zweck(f){return f.laufkennzeichnung?.zweck||f.zweck||'Ohne Zweckangabe'}
 const offen=v=>v==null||v===''?'Keine Angabe':v;
 const titel=f=>f.titel||f.fall;
 const verfahren=f=>({les:'LES',oberflaeche:'Oberflächenrechnung'})[f.modus]||null;
 const zeit=f=>f.zeitfenster?.join('–') ? f.zeitfenster.join('–')+' Uhr' : f.sonne_ab!=null?'Sonnenhöhe über '+f.sonne_ab+'°':null;
 const gitter=f=>f.gitter?.length?f.gitter.join(' × ')+' Zellen':null;
 const zelle=f=>f.dx_m==null?null:f.dx_m+' m';
 const modell=f=>f.metadaten?.fall||{};
 const rezept=f=>f.metadaten?.fallrezept||{};
 const rechnung=f=>rezept(f).rechnung||f.metadaten?.batch_einstellungen||{};
 const batch=f=>(f.batchfolge||[]).map(b=>b.name+' · Position '+b.position+' von '+b.anzahl+(b.pausiert?' · pausiert':''));
 function status(f){
  if(f.status==='vorbereitet'){
   if(f.gebaut===true)return 'Modelleingaben gebaut';
   if(f.rezept_gespeichert===true)return 'Rezept gespeichert';
  }
  if(f.status==='abgebrochen'&&f.teilausgabe)return 'Abgebrochen · Teilausgabe vorhanden';
  if(f.status==='batch_offen'&&f.batchfolge?.length&&f.batchfolge.every(b=>b.pausiert||!b.aktiv))return 'Batch pausiert';
  return namen[f.status]||'Status unbekannt';
 }
 function herkunft(f,feld){
  const k=f.laufkennzeichnung;
  if(!k)return 'Keine Herkunftsangabe';
  if(k.quelle==='abgeleitet')return 'Für die Anzeige automatisch zugeordnet';
  if(k.automatisch?.[feld]===true)return 'Beim Anlegen automatisch gesetzt';
  if(k.automatisch?.[feld]===false)return 'Ausdrücklich angegeben';
  return 'Gespeichert · Herkunft nicht erfasst';
 }
 function modellzeit(stunden){
  if(!Number.isFinite(stunden))return null;
  const m=Math.round(stunden*60),tag=Math.floor(m/1440),min=((m%1440)+1440)%1440;
  return String(Math.floor(min/60)).padStart(2,'0')+':'+String(min%60).padStart(2,'0')+' Uhr'
   +(tag===-1?' am Vortag':tag===0?'':' (Tag '+(tag>0?'+':'')+tag+')');
 }
 function fortschritt(f){
  const p=f.fortschritt;
  if(!p)return '<small>Fortschritt noch nicht messbar</small>';
  const prozent=Number.isFinite(p.anteil)?Math.min(100,Math.max(0,Math.floor(p.anteil*100))):null;
  const ort=modellzeit(p.ortszeit_h),stand=new Date(p.stand_utc);
  return `<div>${esc(p.phase)}${prozent==null?'':' · '+prozent+' % der Phase'}
   ${prozent==null?'':`<progress max="100" value="${prozent}" aria-label="${esc(p.phase)}"></progress>`}
   <small>${ort?'Modellzeit '+esc(ort)+' · ':''}${Number.isFinite(+stand)?'Letzter Fortschrittswert '+esc(stand.toLocaleString('de-DE')):'Zeitpunkt unbekannt'}</small></div>`;
 }
 function steckbrief(f){
  const r=rechnung(f),m=modell(f),ausgabe=rezept(f).ausgabe?.profil;
  return [
   ['Projekt',f.standort],['Szenario',f.szenario==='ist'?'Ist-Zustand':f.szenario],
   ['Verfahren',verfahren(f)],['Wetter',f.wetter],
   ['Simulationsdatum laut Rezept',r.tag],['Modellzeitfenster',zeit(f)],
   ['Startzeit des Modells in UTC',m.origin_utc],
   ['LES-Dauer',m.les_minuten!=null?m.les_minuten+' Minuten':r.minuten!=null?r.minuten+' Minuten':null],
   ['Rechengitter',gitter(f)],['Horizontale Zellweite',zelle(f)],
   ['Pufferfaktor',m.puffer_faktor??r.puffer],
   ['Zufallsfolge',Number.isInteger(f.ensemble)?(f.ensemble===0?'0 · Standard':String(f.ensemble)):null],
   ['Ausgabeprofil',typeof ausgabe==='string'?ausgabe:null],
   ['LES-Schnittfelder',m.schnittausgabe?.felder?.join(', ')],
  ];
 }
 function detailgruppe(name,felder){return `<h4>${esc(name)}</h4><dl>${felder.map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(offen(v))}</dd>`).join('')}</dl>`}
 function metadaten(f){
  const b=batch(f),m=modell(f),k=f.laufkennzeichnung,details=steckbrief(f);
  return `<details><summary>Laufdetails</summary>
   ${detailgruppe('Zuordnung',[...details.slice(0,2),['Zweck',zweck(f)],['Herkunft des Zwecks',herkunft(f,'zweck')],['Herkunft der Tags',herkunft(f,'tags')],['Batch',b.join(', ')||f.batches.join(', ')]])}
   ${detailgruppe('Modell und Wetter',details.slice(2,8))}
   ${detailgruppe('Gitter und Ausgaben',[...details.slice(8),['Stand des Gitters',f.gitter_hinweis]])}
   ${detailgruppe('Ausführung und Herkunft',[['Status',status(f)],['Wartegrund',f.wartegrund],['PALM-Prozesse',f.palm_pids.length||null],['Fallkennung',f.fall],['Rezeptversion',rezept(f).version],['Rezeptprüfsumme',m.fallrezept?.sha256]])}
   <details><summary>Technische Rohdaten (JSON)</summary><pre>${esc(JSON.stringify({Einordnung:k??null,...(f.metadaten||{})},null,2))}</pre></details></details>`;
 }
 function aktuell(faelle){
  const laufend=faelle.filter(f=>f.status==='laeuft'||f.status==='vorbereitung');
  const rang={wartet:0,batch_offen:1,geplant:2,vorbereitet:3};
  const naechste=faelle.filter(f=>Object.hasOwn(rang,f.status)).sort((a,b)=>rang[a.status]-rang[b.status]
   ||(a.batchfolge?.[0]?.name||'').localeCompare(b.batchfolge?.[0]?.name||'','de')
   ||(a.batchfolge?.[0]?.position||0)-(b.batchfolge?.[0]?.position||0));
  const li=(f,info)=>`<li><strong>${esc(titel(f))}</strong><br><small class="fallkennung">${esc(f.fall)}</small><br>${info}</li>`;
  el('pipeline_laufend').innerHTML=laufend.map(f=>li(f,f.status==='laeuft'?fortschritt(f):esc(status(f)))).join('')||'<li>Keine laufenden Fälle.</li>';
  el('pipeline_naechste').innerHTML=naechste.map(f=>li(f,`<span>${esc(status(f))}</span>
   ${f.status==='vorbereitet'&&!f.batchfolge?.some(b=>b.aktiv)?'<br><small>Start erforderlich</small>':''}
   ${f.wartegrund?'<br><small>'+esc(f.wartegrund)+'</small>':''}
   ${batch(f).length?'<br><small>'+esc(batch(f).join(' · '))+'</small>':''}`)).join('')||'<li>Keine wartenden oder vorgesehenen Fälle.</li>';
 }
 function vergleichen(){
  const a=daten.faelle.find(f=>f.fall===el('pipeline_vergleich_a').value),b=daten.faelle.find(f=>f.fall===el('pipeline_vergleich_b').value);
  const ziel=el('pipeline_vergleich');
  if(!a||!b||a===b){ziel.textContent=(globalThis.kcD??String)('Zwei verschiedene Läufe auswählen.');return}
  const links=steckbrief(a),rechts=steckbrief(b);
  let unterschiede=0;
  const zeilen=links.map(([k,x],i)=>{
   const y=rechts[i][1],fehlt=x==null||x===''||y==null||y==='',anders=!fehlt&&String(x)!==String(y);
   if(anders)unterschiede++;
   return `<tr class="${fehlt?'vergleich-offen':anders?'vergleich-anders':''}"><th scope="row">${esc(k)}</th><td>${esc(offen(x))}</td><td>${esc(offen(y))}</td><td>${fehlt?'Angabe fehlt':anders?'Unterschied':'Gleiche Angabe'}</td></tr>`;
  });
  ziel.innerHTML=`<p>${unterschiede?unterschiede+' Unterschiede in den angezeigten Angaben.':'Kein Unterschied in den beidseitig vorhandenen Angaben gefunden.'}
   Gleiche Anzeigenamen belegen keine identischen Modelleingaben.</p><table><thead><tr><th>Angabe</th><th>${esc(a.fall)}</th><th>${esc(b.fall)}</th><th>Vergleich</th></tr></thead><tbody>${zeilen.join('')}</tbody></table>`;
 }
 function auswahl(id,werte,titel){const e=el(id),alt=e.value||'';
  e.innerHTML='<option value="">'+esc(titel)+'</option>'+[...werte].map(([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`).join('');
  e.value=werte.has(alt)?alt:'';
 }
 const chip=(typ,klasse,text)=>`<span class="pipeline-chip ${typ} ${klasse}">${esc(text)}</span>`;
 let daten=null;
 function zeigen(){if(!daten)return;const d=daten,r=d.ressourcen;
  const anz=s=>d.zaehler[s]||0;
  el('pipeline_status').textContent=`${d.offene_faelle} offene Fälle · ${anz('laeuft')} laufen · ${anz('wartet')} warten auf Ressourcen. Stand ${new Date(d.zeit_utc).toLocaleString('de-DE')}.`;
  aktuell(d.faelle);
  const vergleichsfaelle=new Map(d.faelle.map(f=>[f.fall,titel(f)+' ['+f.fall+']']));
  for(const id of ['pipeline_vergleich_a','pipeline_vergleich_b'])auswahl(id,vergleichsfaelle,'Lauf auswählen');
  vergleichen();
  el('pipeline_ressourcen').textContent=`Physische Kerne: ${r.physische_kerne??'unbekannt'}, Budget nach Abzug von zwei Kernen: ${r.kerne_budget??'unbekannt'}. Aktuell ${r.palm_prozesse} PALM-Prozesse. RAM jetzt verfügbar: ${gib(r.ram_verfuegbar_bytes)}; davon mindestens 20 % Reserve: ${gib(r.ram_mindestreserve_bytes)}.`;
  el('pipeline_fehler').textContent=d.fehler.join('\n');
  const basis=d.faelle.filter(f=>f.offen||el('pipeline_archiv').checked);
  const domains=new Map(basis.map(f=>{const g=domain(f);return [g.key,g]}));
  const geordnet=[...domains.values()].sort((a,b)=>a.sortierung-b.sortierung||a.name.localeCompare(b.name,'de'));
  auswahl('pipeline_domain',new Map(geordnet.map(g=>[g.key,g.name])),'Alle Domains');
  auswahl('pipeline_inhalt',new Map(basis.flatMap(f=>inhalte(f).map(i=>[i.key,i.name]))),'Alle Inhalte');
  auswahl('pipeline_zweck',new Map(basis.map(f=>[zweck(f),zweck(f)])),'Alle Zwecke');
  el('pipeline_legende').innerHTML=geordnet.map(g=>chip('domain-chip',g.klasse,g.name)).join('');
  const sichtbar=basis.filter(f=>(!el('pipeline_domain').value||domain(f).key===el('pipeline_domain').value)&&(!el('pipeline_inhalt').value||inhalte(f).some(i=>i.key===el('pipeline_inhalt').value))&&(!el('pipeline_zweck').value||zweck(f)===el('pipeline_zweck').value));
  sichtbar.sort((a,b)=>{const x=domain(a),y=domain(b);return x.sortierung-y.sortierung||x.name.localeCompare(y.name,'de')||
   ({laeuft:0,wartet:1,vorbereitung:2}[a.status]??3)-({laeuft:0,wartet:1,vorbereitung:2}[b.status]??3)||inhalt(a).name.localeCompare(inhalt(b).name,'de')||a.fall.localeCompare(b.fall,'de')});
  let letzteDomain=null;
  el('pipeline_faelle').innerHTML=sichtbar.map(f=>{
   const g=domain(f),i=inhalt(f),kopf=g.key!==letzteDomain?`<tr class="pipeline-domain ${g.klasse}"><td colspan="4">${esc(g.name)}</td></tr>`:'';letzteDomain=g.key;
   return kopf+`<tr class="pipeline-fall ${g.klasse}" data-domain="${esc(g.key)}" data-inhalt="${esc(i.key)}">
    <td><b>${esc(titel(f))}</b><br><small class="fallkennung">${esc(f.fall)}</small>${metadaten(f)}</td>
    <td>${esc(status(f))}${f.status==='laeuft'?fortschritt(f):''}${f.wartegrund?'<br><small>'+esc(f.wartegrund)+'</small>':''}
    ${f.palm_pids.length?'<br><small>'+f.palm_pids.length+' PALM-Prozesse</small>':''}</td>
    <td>${esc(verfahren(f)||'Verfahren unbekannt')}<br>${esc(f.wetter||'Wetter nicht angegeben')}
    ${zeit(f)?'<br>Modellzeit: '+esc(zeit(f)):''}<br><small>${esc(gitter(f)||f.gitter_hinweis||'Gitterangabe fehlt')}${zelle(f)?' · Zellweite '+esc(zelle(f)):''}</small></td>
    <td><b>${esc(zweck(f))}</b><br><small>${esc(herkunft(f,'zweck'))}</small><br>${inhalte(f).map(i=>chip('inhalt-chip',i.klasse,i.name)).join('')}</td></tr>`;
  }).join('')||'<tr><td colspan="4">Keine Fälle für diese Auswahl.</td></tr>';
  el('pipeline_filterstatus').textContent=`${sichtbar.length} von ${basis.length} Fällen angezeigt. Domainfarben kennzeichnen den Standort; Inhaltsfarben kennzeichnen die Art des Falls.`;
 }
 async function laden(){el('pipeline_laden').disabled=true;
  try{const r=await fetch('/api/admin/pipeline',{cache:'no-store'}),d=await r.json();if(!r.ok)throw Error(d.detail||'Übersicht nicht verfügbar');daten=d;zeigen()}
  catch(e){el('pipeline_fehler').textContent=e.message}
  finally{el('pipeline_laden').disabled=false}
 }
 el('pipeline_laden').onclick=laden;el('pipeline_archiv').onchange=zeigen;
 el('pipeline_domain').onchange=zeigen;el('pipeline_inhalt').onchange=zeigen;el('pipeline_zweck').onchange=zeigen;
 el('pipeline_vergleich_a').onchange=vergleichen;el('pipeline_vergleich_b').onchange=vergleichen;
 globalThis.KCPipeline={laden};
 if(!el('editor').hidden)laden();
})();
