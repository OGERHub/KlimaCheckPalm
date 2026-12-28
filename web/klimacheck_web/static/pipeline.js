/* Adminübersicht und manuelle Verwaltung der lokalen Warteschlange. */
(()=>{'use strict';
 const el=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 function text(key,deutsch,params){const t=globalThis.KCSprache?.t(key,params);return t===undefined||t===key?deutsch:t}
 const uebersetzen=(key,deutsch,params)=>text('ui.pipeline.'+key,deutsch,params);
 const sprache=()=>globalThis.KCSprache?.sprache()||'de';
 const namen={laeuft:'Läuft',wartet:'Wartet in der Warteschlange',vorbereitung:'Wird vorbereitet',geplant:'Nicht eingereiht (älterer Batch)',vorbereitet:'Vorbereitet',fertig:'Fertig',abgebrochen:'Abgebrochen',job_fehlt:'Jobordner fehlt',eingabeartefakt:'Nur Eingabedateien vorhanden'};
 const farbe=key=>{let h=0;for(const c of key)h=(Math.imul(h,31)+c.codePointAt(0))|0;return 'farb-'+((h>>>0)%6)};
 const gib=n=>Number.isFinite(n)?(n/1024**3).toFixed(1)+' GiB':uebersetzen('unknown',"unbekannt");
 const globalFarbe=farbe;
 function domain(f){let key=f.laufkennzeichnung?.domain;if(!key||key==='ohne_projekt')key=f.standort;
  if(!key){const n=f.fall||'';key=n.startsWith('kc_opendata_steinmuehle_')?'opendata_steinmuehle':n.startsWith('kc_liebig_')?'liebig':n.startsWith('kc_steinmuehle_')?'steinmuehle':n.startsWith('kb_')||n.includes('legacy')?'legacy_hof':'ohne_projekt'}
  const bekannt={liebig:['Liebig','liebig',0],opendata_steinmuehle:['OpenData Steinmühle','opendata',1],steinmuehle:['Steinmühle','steinmuehle',2],legacy_hof:[uebersetzen('synthetic_legacy',"Synthetisch / Legacy"),'synthetisch',3]};
  const [name,farbe,sortierung]=bekannt[key]||[key==='ohne_projekt'?uebersetzen('unassigned_site',"Ohne Projektzuordnung"):key,null,4];
  return {key,name,klasse:farbe?'domain-'+farbe:globalFarbe(key),sortierung};
 }
 function inhalt(f){if(f.laufkennzeichnung){const key=f.laufkennzeichnung.tags[0]||'ohne-tag';return {key,name:key==='ohne-tag'?uebersetzen('no_tags',"Ohne Tags"):tagTitel(f,key),klasse:farbe('tag:'+key)}}const s=f.szenario||'',n=f.fall||'';
  let key=+f.ensemble>0?'streuung':s==='ist'?'ist':({dc_entsiegelung:'entsiegelung',dc_baeume:'baeume',dc_kombi:'kombi',dc_alle:'gesamt'})[s];
  if(!key)key=n.includes('referenz')||n.includes('_ref_')?'referenz':n.startsWith('kb_')?'pruefung':s?'variante':'pruefung';
  const namen={ist:uebersetzen('baseline',"Istzustand"),entsiegelung:uebersetzen('unsealing',"Entsiegelung"),baeume:uebersetzen('trees',"Bäume"),kombi:uebersetzen('trees_unsealing',"Bäume + Entsiegelung"),gesamt:uebersetzen('combined',"Gesamtvariante"),streuung:uebersetzen('ensemble',"LES-Streuung"),referenz:uebersetzen('reference',"Referenz"),pruefung:uebersetzen('test_case',"Technischer Prüffall"),variante:uebersetzen('other_variant',"Weitere Variante")};
  return {key,name:namen[key],klasse:'inhalt-'+key};
 }
 function inhalte(f){return f.laufkennzeichnung?f.laufkennzeichnung.tags.map(key=>({key,name:tagTitel(f,key),klasse:farbe('tag:'+key)})):[inhalt(f)]}
 function zweck(f){return f.laufkennzeichnung?.zweck||f.zweck||uebersetzen('no_purpose',"Ohne Zweckangabe")}
 const zweckTitel=f=>{
  const wert=zweck(f),key=zweckKeys[wert];
  return (f.laufkennzeichnung?.automatisch?.zweck&&key)?text('ui.simulation.purpose.'+key,wert):wert;
 };
 const zweckKeys={'Bezugsfall':'baseline','Referenzvergleich':'reference_comparison','Maßnahmenvergleich':'intervention_comparison','Streuungsanalyse':'spread_analysis'};
 const tagKeys={'istzustand':'baseline','bäume':'trees','beläge':'pavements','vegetation_zellen':'vegetation','dachbegrünung':'green_roof','fassadenbegrünung':'green_facade','les-streuung':'ensemble','gebäude':'buildings'};
 function tagTitel(f,tag){const key=tagKeys[tag];return f.laufkennzeichnung?.automatisch?.tags&&key?uebersetzen('tag.'+key,tag):tag}
 const offen=v=>v==null||v===''?uebersetzen('unspecified','Keine Angabe'):v;
 const titel=f=>f.titel||f.fall;
 const verfahren=f=>({les:'LES',oberflaeche:text('ui.runs.surface_mode','Oberflächenrechnung')})[f.modus]||null;
 const zeit=f=>f.zeitfenster?.join('–') ? uebersetzen('time_range',`${f.zeitfenster.join('–')} Uhr`,{range:f.zeitfenster.join('–')}) : f.sonne_ab!=null?uebersetzen('sun_window',`Sonnenhöhe über ${f.sonne_ab}°`,{elevation:f.sonne_ab}):null;
 const gitter=f=>f.gitter?.length?uebersetzen('grid_cells',`${f.gitter.join(' × ')} Zellen`,{dimensions:f.gitter.join(' × ')}):null;
 const zelle=f=>f.dx_m==null?null:f.dx_m+' m';
 const modell=f=>f.metadaten?.fall||{};
 const rezept=f=>f.metadaten?.fallrezept||{};
 const rechnung=f=>rezept(f).rechnung||f.metadaten?.batch_einstellungen||{};
 const batch=f=>(f.batchfolge||[]).map(b=>uebersetzen('batch_position',`${b.name} · Position ${b.position} von ${b.anzahl}`,{name:b.name,position:b.position,total:b.anzahl})+(b.pausiert?' · '+uebersetzen('paused',"pausiert"):''));
 function status(f){
  if(f.warteschlange?.pausiert)return uebersetzen('queue_paused','Pausiert');
  if(f.status==='vorbereitet'){
   if(f.gebaut===true)return uebersetzen('inputs_built','Modelleingaben gebaut');
   if(f.rezept_gespeichert===true)return uebersetzen('recipe_saved','Rezept gespeichert');
  }
  if(f.status==='abgebrochen'&&f.teilausgabe)return uebersetzen('partial_output','Abgebrochen · Teilausgabe vorhanden');
  if(f.status==='wartet'&&f.batchfolge?.length&&f.batchfolge.every(b=>b.pausiert||!b.aktiv))return uebersetzen('batch_paused','Batch pausiert');
  return Object.hasOwn(namen,f.status)?uebersetzen('status.'+f.status,namen[f.status]):uebersetzen('unknown_status','Status unbekannt');
 }

 const aktionen={
  override:['force_start','Ohne CPU-/RAM-Prüfung starten'],
  pausieren:['pause_run','Pausieren'],
  fortsetzen:['resume_run','Fortsetzen'],
  entfernen:['remove_run','Aus Warteschlange nehmen'],
  vorn:['move_to_front','An den Anfang'],
  hinten:['move_to_back','Ans Ende'],
 };
 function warteschlangenAktionen(f){
  if(!daten.warteschlange_verwaltbar)return '';
  const q=f.warteschlange;
  const p=q?[q.pausiert?'fortsetzen':'pausieren','vorn','hinten','entfernen']:[];
  if((q||f.gebaut&&f.status==='vorbereitet')&&!q?.ressourcen_override)p.unshift('override');
  if(!p.length)return '';
  const platz=q?uebersetzen('queue_position',`Position ${q.position} in der Warteschlange`,{position:q.position}):'';
  return `${platz?'<br><small>'+esc(platz)+'</small>':''}<div class="row">${p.map(aktion=>
   `<button type="button" data-pipeline-aktion="${aktion}" data-fall="${esc(f.fall)}">${esc(uebersetzen(...aktionen[aktion]))}</button>`).join('')}</div>`;
 }

 function wartegrund(hinweis){
  if(!hinweis)return hinweis;
  return hinweis.split('; ').map(teil=>{
   const m=/^Kerne: (\d+) belegt, (\d+) benötigt, Budget (\d+)$/.exec(teil);
   if(m)return text('msg.run.wait_cores',teil,{cores_busy:Number(m[1]),cores:Number(m[2]),budget:Number(m[3])});
   if(teil==='RAM: real verfügbarer Speicher reicht neben geschätztem Bedarf und freizuhaltender Reserve nicht')return text('msg.run.wait_ram',teil);
   return teil;
  }).join('; ');
 }
 function herkunft(f,feld){
  const k=f.laufkennzeichnung;
  if(!k)return uebersetzen('no_provenance',"Keine Herkunftsangabe");
  if(k.quelle==='abgeleitet')return uebersetzen('derived',"Für die Anzeige automatisch zugeordnet");
  if(k.automatisch?.[feld]===true)return uebersetzen('automatic',"Beim Anlegen automatisch gesetzt");
  if(k.automatisch?.[feld]===false)return uebersetzen('explicit',"Ausdrücklich angegeben");
  return uebersetzen('unrecorded_provenance',"Gespeichert · Herkunft nicht erfasst");
 }
 function modellzeit(stunden){
  if(!Number.isFinite(stunden))return null;
  const m=Math.round(stunden*60),tag=Math.floor(m/1440),min=((m%1440)+1440)%1440;
  const zeit=String(Math.floor(min/60)).padStart(2,'0')+':'+String(min%60).padStart(2,'0');
  const uhr=uebersetzen('time_range',`${zeit} Uhr`,{range:zeit}),nummer=(tag>0?'+':'')+tag;
  return uhr+(tag===-1?' '+uebersetzen('previous_day','am Vortag'):tag===0?'':' '+uebersetzen('day_offset',`(Tag ${nummer})`,{day:nummer}));
 }
 function fortschritt(f){
  const p=f.fortschritt;
  if(!p)return `<small>${esc(uebersetzen('progress_unavailable','Fortschritt noch nicht messbar'))}</small>`;
  const prozent=Number.isFinite(p.anteil)?Math.min(100,Math.max(0,Math.floor(p.anteil*100))):null;
  const ort=modellzeit(p.ortszeit_h),stand=new Date(p.stand_utc);
  const phase=p.phase==='Vorlauf'?uebersetzen('spin_up','Vorlauf'):p.phase==='Rechnung'?uebersetzen('computation','Rechnung'):p.phase;
  const zeitpunkt=Number.isFinite(+stand)?stand.toLocaleString(sprache()):null;
  const letzter=zeitpunkt?uebersetzen('last_progress',`Letzter Fortschrittswert ${zeitpunkt}`,{time:zeitpunkt}):uebersetzen('unknown_time','Zeitpunkt unbekannt');
  return `<div>${esc(phase)}${prozent==null?'':' · '+esc(uebersetzen('phase_progress',`${prozent} % der Phase`,{percent:prozent}))}
   ${prozent==null?'':`<progress max="100" value="${prozent}" aria-label="${esc(phase)}"></progress>`}
   <small>${ort?esc(uebersetzen('model_time',`Modellzeit: ${ort}`,{time:ort}))+' · ':''}${esc(letzter)}</small></div>`;
 }
 // Pufferart aus fall.json (creu 25.12.2026): gleichmäßig mit Breite je Seite, ältere Fälle ohne Angabe nach Wind
 // Puffer des gebauten Laufs (Teil 3 B, pufferangabe.angabe): Karte, Stufe, schmalste Seite, Risiko unter 1 h_max
 function pufferAngabe(f){const p=f.puffer_angabe;if(!p)return null;const s=p.schmalste_seite,de=sprache()!=='en',z=v=>v==null?'–':de?String(v).replace('.',','):String(v);
  const karte={literatur:['ui.case_form.buffer_card.literature.title','Nach Literatur'],verkleinert:['ui.case_form.buffer_card.reduced.title','Maximal verkleinert'],vorher:['ui.buffer_info.card.vorher','nach Wind (vor der Pufferwahl)']}[p.karte];
  const seite={west:'West',ost:'Ost',sued:'Süd',nord:'Nord'}[s.seite];
  return text('ui.buffer_info.summary','Puffer: {card}, Stufe {stage}, schmalste Seite {side} {m} m ({h} Haushöhen)',{card:text(...karte),stage:z(p.stufe),side:text('ui.buffer_info.side.'+s.seite,seite),m:z(Math.round(s.m*10)/10),h:z(s.haushoehen==null?null:Math.round(s.haushoehen*100)/100)})
   +(p.risiko?' ⚠ '+text('ui.buffer_info.risk','Risiko: Unter 1 Haushöhe kann der Rand den Wind verfälschen.'):'')}
 // Schmaler Rand der Oberflächenrechnung (fall.json rand_oberflaeche, Teil 4a-B, creu 25.12.2026): Rasen und Umgebung je Seite
 function randAngabe(m){const r=m.modus==='oberflaeche'&&m.rand_oberflaeche;if(!r||!r.rasen_m)return null;const de=sprache()!=='en',z=v=>v==null?'–':de?String(v).replace('.',','):String(v);
  const w={};for(const s of ['west','sued','ost','nord']){w[s]=z(Math.round(r.rasen_m[s]*10)/10);w[s+'_context']=z(Math.round((r.umgebung_m?.[s]??0)*10)/10)}
  return text('ui.edge_strip.summary','Schmaler Rand, nötig für die Strahlung: Rasen West {west} m, Süd {sued} m, Ost {ost} m, Nord {nord} m; Umgebung {west_context}/{sued_context}/{ost_context}/{nord_context} m',w)}
 function pufferart(m){if(!m.modus&&!m.pufferart)return null;
  if(m.pufferart!=='gleichmaessig')return m.modus==='les'?uebersetzen('buffer_type.wind',"nach Wind"):null;
  const s=m.windregel?.puffer_seiten||{},b=k=>s[k]?Math.round(s[k].breite_m):'–';
  return uebersetzen('buffer_type.uniform',"gleichmäßig, N = {factor}: Nord {nord} m, Ost {ost} m, Süd {sued} m, West {west} m",
   {factor:m.puffer_faktor,nord:b('nord'),ost:b('ost'),sued:b('sued'),west:b('west')})}
 // FFT-Anpassung aus fall.json (fft, creu 25.12.2026): Wahl, gewünschte und gerechnete Punktzahl; ältere Fälle ohne Angabe
 function fftAnpassung(m){const f=m.fft;if(!f||!f.achsen)return null;const a=f.achsen;
  return uebersetzen('fft_adjustment.value',"{choice}: Punkte x × y gewünscht {requested}, gerechnet {computed}",
   {choice:uebersetzen('fft_adjustment.'+f.anpassung,f.anpassung),requested:`${a.x.gewuenscht} × ${a.y.gewuenscht}`,computed:`${a.x.gerechnet} × ${a.y.gerechnet}`})}
 // Drucklöser aus fall.json (druckloeser, creu 28.12.2026): psolver und Prozesszahl des Baus; ältere Fälle ohne Angabe
 function druckloeser(m){const d=m.druckloeser;if(!d||!d.psolver)return null;
  return d.regel==='nach_prozessen'?uebersetzen('pressure_solver.by_processes',"{solver} (poisfft_sm ab {threshold} Prozessen; gebaut für {processes})",
   {solver:d.psolver,threshold:d.poisfft_sm_ab,processes:d.prozesse??'–'}):uebersetzen('pressure_solver.fixed',"{solver} (wie die Vorlage)",{solver:d.psolver})}
 function steckbrief(f){
  const r=rechnung(f),m=modell(f),ausgabe=rezept(f).ausgabe?.profil;
  return [
   [uebersetzen('project',"Projekt"),f.standort],[uebersetzen('scenario',"Szenario"),f.szenario==='ist'?text('ui.runs.baseline','Ist-Zustand'):f.szenario],
   [uebersetzen('mode',"Verfahren"),verfahren(f)],[uebersetzen('weather',"Wetter"),f.wetter],
   [uebersetzen('series_tags',"Tags der Reihe (eingefroren)"),f.reihe_tags?.length?f.reihe_tags.join(', '):null],
   [uebersetzen('date',"Simulationsdatum laut Rezept"),r.tag],[uebersetzen('time_window',"Modellzeitfenster"),zeit(f)],
   [uebersetzen('origin',"Startzeit des Modells in UTC"),m.origin_utc],
   [uebersetzen('les_duration',"LES-Dauer"),m.les_minuten!=null?uebersetzen("minutes","{count} Minuten",{count:m.les_minuten}):r.minuten!=null?uebersetzen("minutes","{count} Minuten",{count:r.minuten}):null],
   [uebersetzen('grid',"Rechengitter"),gitter(f)],[uebersetzen('cell_size',"Horizontale Zellweite"),zelle(f)],
   [uebersetzen('buffer_factor',"Pufferfaktor"),m.rand_oberflaeche||(m.modus==null&&r.modus==='oberflaeche'&&r.puffer===0)?null:m.puffer_faktor??r.puffer],
   [uebersetzen('edge_strip',"Rand"),randAngabe(m)],
   [uebersetzen('buffer_type',"Pufferart"),pufferart(m)],
   [uebersetzen('buffer_choice',"Puffer im Lauf"),pufferAngabe(f)],
   [uebersetzen('generator_note',"Turbulenzgenerator"),f.generator_korrektur_fehlt?text('ui.buffer_info.generator_missing','Ohne die Korrektur des Turbulenzgenerators gerechnet: Tagsüber brauchte der Generator einen großen Teil der Rechenzeit. Die Rechenzeit ist nicht mit neuen LES vergleichbar.'):null],
   [uebersetzen('boundary_correction_note',"Modellränder"),f.randkorrektur_fehlt?text('ui.buffer_info.boundary_correction_missing','Ohne die Korrekturen an den Modellrändern gerechnet: Der Wind am Westrand war verfälscht, wenn er von Westen einströmte. Die Feuchte am Südrand war falsch gesetzt; wie stark das wirkt, ist nicht beziffert. Werte nahe diesen Rändern nicht mit neuen LES vergleichen.'):null],
   [uebersetzen('fft_adjustment',"FFT-Anpassung"),fftAnpassung(m)],
   [uebersetzen('pressure_solver',"Drucklöser"),druckloeser(m)],
   [uebersetzen('random_sequence',"Zufallsfolge"),Number.isInteger(f.ensemble)?(f.ensemble===0?uebersetzen('default_sequence',"0 · Standard"):String(f.ensemble)):null],
   [uebersetzen('output_profile',"Ausgabeprofil"),typeof ausgabe==='string'?ausgabe:null],
   [uebersetzen('section_fields',"LES-Schnittfelder"),m.schnittausgabe?.felder?.join(', ')],
  ];
 }
 function detailgruppe(name,felder){return `<h4>${esc(name)}</h4><dl>${felder.map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(offen(v))}</dd>`).join('')}</dl>`}
 function metadaten(f){
  const b=batch(f),m=modell(f),k=f.laufkennzeichnung,details=steckbrief(f);
  return `<details><summary>${esc(uebersetzen('details',"Laufdetails"))}</summary>
   ${detailgruppe(uebersetzen('classification',"Zuordnung"),[...details.slice(0,2),[uebersetzen('purpose',"Zweck"),zweckTitel(f)],[uebersetzen('purpose_origin',"Herkunft des Zwecks"),herkunft(f,'zweck')],[uebersetzen('tags_origin',"Herkunft der Tags"),herkunft(f,'tags')],[uebersetzen('batch',"Batch"),b.join(', ')||f.batches.join(', ')]])}
   ${detailgruppe(uebersetzen('model_weather',"Modell und Wetter"),details.slice(2,9))}
   ${detailgruppe(uebersetzen('grid_outputs',"Gitter und Ausgaben"),[...details.slice(9),[uebersetzen('grid_stage',"Stand des Gitters"),f.gitter_hinweis]])}
   ${detailgruppe(uebersetzen('execution_provenance',"Ausführung und Herkunft"),[[uebersetzen('status_label',"Status"),status(f)],[uebersetzen('wait_reason',"Wartegrund"),wartegrund(f.wartegrund)],[uebersetzen('palm_processes',"PALM-Prozesse"),f.palm_pids.length||null],[uebersetzen('case_id',"Fallkennung"),f.fall],[uebersetzen('recipe_version',"Rezeptversion"),rezept(f).version],[uebersetzen('recipe_checksum',"Rezeptprüfsumme"),m.fallrezept?.sha256]])}
   <details><summary>${esc(uebersetzen('technical_data',"Technische Rohdaten (JSON)"))}</summary><pre>${esc(JSON.stringify({[uebersetzen("classification","Einordnung")]:k??null,...(f.metadaten||{})},null,2))}</pre></details></details>`;
 }
 function aktuell(faelle){
  const laufend=faelle.filter(f=>f.status==='laeuft'||f.status==='vorbereitung');
  const rang={wartet:0,geplant:1,vorbereitet:2};
  const naechste=faelle.filter(f=>Object.hasOwn(rang,f.status)).sort((a,b)=>rang[a.status]-rang[b.status]
   ||(a.warteschlange?.position??faelle.length+1)-(b.warteschlange?.position??faelle.length+1)
   ||(a.batchfolge?.[0]?.name||'').localeCompare(b.batchfolge?.[0]?.name||'','de')
   ||(a.batchfolge?.[0]?.position||0)-(b.batchfolge?.[0]?.position||0));
  const li=(f,info)=>`<li><strong>${esc(titel(f))}</strong><br><small class="fallkennung">${esc(f.fall)}</small><br>${info}</li>`;
  el('pipeline_laufend').innerHTML=laufend.map(f=>li(f,f.status==='laeuft'?fortschritt(f):esc(status(f)))).join('')||`<li>${esc(uebersetzen('no_running_cases','Keine laufenden Fälle.'))}</li>`;
  el('pipeline_naechste').innerHTML=naechste.map(f=>li(f,`<span>${esc(status(f))}</span>
   ${f.status==='vorbereitet'&&!f.batchfolge?.some(b=>b.aktiv)?`<br><small>${esc(uebersetzen('start_required','Start erforderlich'))}</small>`:''}
   ${f.wartegrund?'<br><small>'+esc(wartegrund(f.wartegrund))+'</small>':''}
   ${batch(f).length?'<br><small>'+esc(batch(f).join(' · '))+'</small>':''}
   ${warteschlangenAktionen(f)}`)).join('')||`<li>${esc(uebersetzen('no_queued_cases','Keine wartenden oder vorgesehenen Fälle.'))}</li>`;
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
   return `<tr class="${fehlt?'vergleich-offen':anders?'vergleich-anders':''}"><th scope="row">${esc(k)}</th><td>${esc(offen(x))}</td><td>${esc(offen(y))}</td><td>${esc(fehlt?uebersetzen('missing_value','Angabe fehlt'):anders?uebersetzen('different_value','Unterschied'):uebersetzen('same_value','Gleiche Angabe'))}</td></tr>`;
  });
  const ergebnis=unterschiede?uebersetzen('differences',`${unterschiede} Unterschiede in den angezeigten Angaben.`,{count:unterschiede}):
   uebersetzen('no_differences','Kein Unterschied in den beidseitig vorhandenen Angaben gefunden.');
  ziel.innerHTML=`<p>${esc(ergebnis)}
   ${esc(uebersetzen('comparison_limit',"Gleiche Anzeigenamen belegen keine identischen Modelleingaben."))}</p><table><thead><tr><th>${esc(uebersetzen('value_label',"Angabe"))}</th><th>${esc(a.fall)}</th><th>${esc(b.fall)}</th><th>${esc(uebersetzen('compare_label',"Vergleich"))}</th></tr></thead><tbody>${zeilen.join('')}</tbody></table>`;
 }
 function auswahl(id,werte,titel){const e=el(id),alt=e.value||'';
  e.innerHTML='<option value="">'+esc(titel)+'</option>'+[...werte].map(([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`).join('');
  e.value=werte.has(alt)?alt:'';
 }
 const chip=(typ,klasse,text)=>`<span class="pipeline-chip ${typ} ${klasse}">${esc(text)}</span>`;
 let daten=null,ladenummer=0;
 function zeigen(){if(!daten)return;const d=daten,r=d.ressourcen;
  const anz=s=>d.zaehler[s]||0;
  const wartend=anz('wartet')-d.faelle.filter(f=>f.warteschlange?.pausiert||f.warteschlange?.ressourcen_override).length;
  const stand=new Date(d.zeit_utc).toLocaleString(sprache());
  el('pipeline_status').textContent=uebersetzen('overview',`${d.offene_faelle} offene Fälle · ${anz('laeuft')} laufen · ${wartend} warten auf Ressourcen. Stand ${stand}.`,
   {open:d.offene_faelle,running:anz('laeuft'),waiting:wartend,timestamp:stand});
  aktuell(d.faelle);
  const vergleichsfaelle=new Map(d.faelle.map(f=>[f.fall,titel(f)+' ['+f.fall+']']));
  for(const id of ['pipeline_vergleich_a','pipeline_vergleich_b'])auswahl(id,vergleichsfaelle,uebersetzen('select_run','Lauf auswählen'));
  vergleichen();
  el('pipeline_ressourcen').textContent=uebersetzen('resources',`Physische Kerne: ${r.physische_kerne??uebersetzen('unknown','unbekannt')}. Alle Läufe zusammen dürfen bis ${r.kerne_budget??uebersetzen('unknown','unbekannt')} Kerne nutzen. Aktuell ${r.palm_prozesse} PALM-Prozesse. RAM jetzt verfügbar: ${gib(r.ram_verfuegbar_bytes)}; davon mindestens 20 % Reserve: ${gib(r.ram_mindestreserve_bytes)}.`,{physical:r.physische_kerne??uebersetzen('unknown','unbekannt'),single:r.kerne_einzellauf??uebersetzen('unknown','unbekannt'),budget:r.kerne_budget??uebersetzen('unknown','unbekannt'),processes:r.palm_prozesse,free_ram:gib(r.ram_verfuegbar_bytes),reserve:gib(r.ram_mindestreserve_bytes)});
  el('pipeline_fehler').textContent=d.fehler.join('\n');
  const basis=d.faelle.filter(f=>f.offen||el('pipeline_archiv').checked);
  const domains=new Map(basis.map(f=>{const g=domain(f);return [g.key,g]}));
  const geordnet=[...domains.values()].sort((a,b)=>a.sortierung-b.sortierung||a.name.localeCompare(b.name,'de'));
  auswahl('pipeline_domain',new Map(geordnet.map(g=>[g.key,g.name])),text('ui.admin.all_domains','Alle Domains'));
  auswahl('pipeline_inhalt',new Map(basis.flatMap(f=>inhalte(f).map(i=>[i.key,i.name]))),text('ui.admin.all_content','Alle Inhalte'));
  auswahl('pipeline_zweck',new Map(basis.map(f=>[zweck(f),zweckTitel(f)])),text('ui.admin.all_purposes','Alle Zwecke'));
  el('pipeline_legende').innerHTML=geordnet.map(g=>chip('domain-chip',g.klasse,g.name)).join('');
  const sichtbar=basis.filter(f=>(!el('pipeline_domain').value||domain(f).key===el('pipeline_domain').value)&&(!el('pipeline_inhalt').value||inhalte(f).some(i=>i.key===el('pipeline_inhalt').value))&&(!el('pipeline_zweck').value||zweck(f)===el('pipeline_zweck').value));
  sichtbar.sort((a,b)=>{const x=domain(a),y=domain(b);return x.sortierung-y.sortierung||x.name.localeCompare(y.name,'de')||
   ({laeuft:0,wartet:1,vorbereitung:2}[a.status]??3)-({laeuft:0,wartet:1,vorbereitung:2}[b.status]??3)||inhalt(a).name.localeCompare(inhalt(b).name,'de')||a.fall.localeCompare(b.fall,'de')});
  let letzteDomain=null;
  el('pipeline_faelle').innerHTML=sichtbar.map(f=>{
   const g=domain(f),i=inhalt(f),kopf=g.key!==letzteDomain?`<tr class="pipeline-domain ${g.klasse}"><td colspan="4">${esc(g.name)}</td></tr>`:'';letzteDomain=g.key;
   return kopf+`<tr class="pipeline-fall ${g.klasse}" data-domain="${esc(g.key)}" data-inhalt="${esc(i.key)}">
    <td><b>${esc(titel(f))}</b><br><small class="fallkennung">${esc(f.fall)}</small>${metadaten(f)}</td>
    <td>${esc(status(f))}${f.status==='laeuft'?fortschritt(f):''}${f.wartegrund?'<br><small>'+esc(wartegrund(f.wartegrund))+'</small>':''}
    ${f.bau_meldung?`<div style="white-space:pre-line">${esc(f.bau_meldung)}</div>`:''}
    ${f.palm_pids.length?'<br><small>'+esc(uebersetzen("palm_process_count","PALM-Prozesse: {count}",{count:f.palm_pids.length}))+'</small>':''}</td>
    <td>${esc(verfahren(f)||uebersetzen('unknown_mode',"Verfahren unbekannt"))}<br>${esc(f.wetter||uebersetzen('weather_unspecified',"Wetter nicht angegeben"))}
   ${zeit(f)?'<br>'+esc(uebersetzen('model_time',`Modellzeit: ${zeit(f)}`,{time:zeit(f)})):''}<br><small>${esc(gitter(f)||f.gitter_hinweis||uebersetzen('grid_unspecified','Gitterangabe fehlt'))}${zelle(f)?' · '+esc(uebersetzen('cell_width',`Zellweite ${zelle(f)}`,{width:zelle(f)})):''}</small></td>
    <td><b>${esc(zweckTitel(f))}</b><br><small>${esc(herkunft(f,'zweck'))}</small><br>${inhalte(f).map(i=>chip('inhalt-chip',i.klasse,i.name)).join('')}</td></tr>`;
  }).join('')||`<tr><td colspan="4">${esc(uebersetzen('no_matches','Keine Fälle für diese Auswahl.'))}</td></tr>`;
  el('pipeline_filterstatus').textContent=uebersetzen('filtered_cases',`${sichtbar.length} von ${basis.length} Fällen angezeigt. Domainfarben kennzeichnen den Standort; Inhaltsfarben kennzeichnen die Art des Falls.`,
   {shown:sichtbar.length,total:basis.length});
 }
 async function laden(){el('pipeline_laden').disabled=true;
  const nummer=++ladenummer,code=sprache();
  try{
   const url='/api/admin/pipeline'+(code!=='de'?'?sprache='+encodeURIComponent(code):'');
   const r=await fetch(url,{cache:'no-store'}),d=await r.json();
   if(nummer!==ladenummer)return;
   if(!r.ok)throw Error(globalThis.KCSprache?.meldung?.(d,'ui.pipeline.unavailable','Übersicht nicht verfügbar')||d.detail||'Übersicht nicht verfügbar');
   daten=d;zeigen()}
  catch(e){if(nummer===ladenummer)el('pipeline_fehler').textContent=e.message}
  finally{if(nummer===ladenummer)el('pipeline_laden').disabled=false}
 }
 el('pipeline_naechste').onclick=async ev=>{
  const knopf=ev.target.closest('button[data-pipeline-aktion]');
  if(!knopf||knopf.disabled)return;
  const {fall,pipelineAktion:aktion}=knopf.dataset;
  if(aktion==='override'&&!globalThis.confirm(uebersetzen('force_start_confirm',
   `„${fall}“ ohne CPU-/RAM-Prüfung starten? Der Rechner kann dabei überlastet werden.`,{run:fall})))return;
  knopf.disabled=true;
  try{
   const r=await fetch('/api/admin/warteschlange',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({fall,aktion})});
   const d=await r.json();
   if(!r.ok)throw Error(globalThis.KCSprache?.meldung?.(d,'ui.pipeline.queue_action_failed','Die Warteschlange konnte nicht geändert werden.')
    ||d.detail||uebersetzen('queue_action_failed','Die Warteschlange konnte nicht geändert werden.'));
   await laden();
  }catch(e){el('pipeline_fehler').textContent=e.message}
  finally{knopf.disabled=false}
 };
 el('pipeline_laden').onclick=laden;el('pipeline_archiv').onchange=zeigen;
 el('pipeline_domain').onchange=zeigen;el('pipeline_inhalt').onchange=zeigen;el('pipeline_zweck').onchange=zeigen;
 el('pipeline_vergleich_a').onchange=vergleichen;el('pipeline_vergleich_b').onchange=vergleichen;
 document.addEventListener?.('kc-sprache',()=>{if(ladenummer)return laden()});
 globalThis.KCPipeline={laden};
 if(!el('editor').hidden)laden();
})();
