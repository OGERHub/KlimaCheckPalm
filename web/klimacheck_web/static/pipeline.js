/* Adminübersicht: ausschließlich GET, bewusst ohne periodischen Timer. */
(()=>{'use strict';
 const el=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const namen={laeuft:'läuft',wartet:'wartet',vorbereitung:'wird vorbereitet',geplant:'Batch noch nicht gestartet',vorbereitet:'vorbereitet',fertig:'fertig',abgebrochen:'abgebrochen',job_fehlt:'Jobordner fehlt',eingabeartefakt:'nur Eingabeartefakt'};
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
 function metadaten(f){const k=f.laufkennzeichnung,quelle=k?.quelle||'abgeleitet';
  const daten={Einordnung:k||{quelle:'abgeleitet'},Gitterhinweis:f.gitter_hinweis||'Keine Gitterangabe hinterlegt',
   Zellen:f.gitter||null,Zellweite_m:f.dx_m??null,Status:f.status,Projekt:f.standort||null,Szenario:f.szenario||null,
   Wetter:f.wetter||null,Zeitfenster:f.zeitfenster||null,Batches:f.batches,PALM_Prozesse:f.palm_pids,...(f.metadaten||{})};
  return `<details><summary>Metadaten</summary><p class="hinweis">Einordnung: ${esc(quelle)}. ${esc(f.gitter_hinweis||'')}</p><pre>${esc(JSON.stringify(daten,null,2))}</pre></details>`;
 }
 function auswahl(id,werte,titel){const e=el(id),alt=e.value||'';
  e.innerHTML='<option value="">'+esc(titel)+'</option>'+[...werte].map(([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`).join('');
  e.value=werte.has(alt)?alt:'';
 }
 const chip=(typ,klasse,text)=>`<span class="pipeline-chip ${typ} ${klasse}">${esc(text)}</span>`;
 let daten=null;
 function zeigen(){if(!daten)return;const d=daten,r=d.ressourcen;
  const anz=s=>d.zaehler[s]||0;
  el('pipeline_status').textContent=`${d.offene_faelle} offene Fälle: ${anz('laeuft')} laufen, ${anz('wartet')} warten, ${anz('vorbereitung')} in Vorbereitung, ${anz('geplant')} geplant, ${anz('vorbereitet')} vorbereitet. Stand ${new Date(d.zeit_utc).toLocaleString('de-DE')}.`;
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
   const zeit=f.zeitfenster?f.zeitfenster.join('–')+' Uhr':f.sonne_ab!=null?'Sonnenhöhe über '+f.sonne_ab+'°':'Zeitfenster noch offen';
   return kopf+`<tr class="pipeline-fall ${g.klasse}" data-domain="${esc(g.key)}" data-inhalt="${esc(i.key)}"><td><b>${esc(f.fall)}</b><br>${chip('domain-chip',g.klasse,g.name)}<br>${esc(f.szenario||'–')}<br><small>${esc(f.batches.join(', '))}</small>${metadaten(f)}</td><td>${esc(namen[f.status]||f.status)}<br>${esc(f.modus||'–')} · ${esc(f.wetter||'Wetter noch offen')}<br>${esc(zeit)}${f.gitter?'<br>Gitter '+esc(f.gitter.join(' × '))+' Zellen'+(f.dx_m!=null?'<br>Zellweite '+esc(f.dx_m)+' m':''):'<br><small>'+esc(f.gitter_hinweis||'Gitterangabe fehlt')+'</small>'}${f.palm_pids.length?'<br>'+f.palm_pids.length+' PALM-Prozesse':''}</td><td>${inhalte(f).map(i=>chip('inhalt-chip',i.klasse,i.name)).join('')}<br>${esc(zweck(f))}<br><small>Einordnung: ${esc(f.laufkennzeichnung?.quelle||'abgeleitet')}</small>${Object.keys(f.massnahmentypen).length?'<br><small>'+esc(Object.entries(f.massnahmentypen).map(([k,v])=>v+' × '+k).join(', '))+'</small>':''}</td><td>${esc(f.empfehlung_referenz)}<br><small>${esc(f.beleg)}</small></td></tr>`;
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
 globalThis.KCPipeline={laden};
 if(!el('editor').hidden)laden();
})();
