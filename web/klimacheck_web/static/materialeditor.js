/* Materialbestand bearbeiten, Revisionen vergleichen und ausdrücklich zuweisen. */
(function(root){
 'use strict';
 const TYPEN=['material','bodenprofil','oberflaeche','wandprofil','dachprofil'];
 const klonen=x=>JSON.parse(JSON.stringify(x));
 const wirksameWerte=p=>{const d=klonen(p||{});delete d.bibliothek;delete d.herkunft;delete d.name;return d};
 const text=(key,params={})=>root.KCSprache?.t('ui.material_editor.'+key,params,'ui.material_editor.'+key)??key;
 const zahlenwert=x=>x===''?null:Number(x);
 function differenz(a,b,pfad=''){
  if(JSON.stringify(a)===JSON.stringify(b))return [];
  if(a&&b&&typeof a==='object'&&typeof b==='object'&&!Array.isArray(a)&&!Array.isArray(b))
   return [...new Set([...Object.keys(a),...Object.keys(b)])].flatMap(k=>differenz(a[k],b[k],pfad?pfad+'.'+k:k));
  return [{pfad,vorher:a??null,nachher:b??null}];
 }
 const element=(tag,inhalt,klasse)=>{const e=document.createElement(tag);if(inhalt!=null)e.textContent=inhalt;if(klasse)e.className=klasse;return e};
 let konfig,dialog,info,eintraege=[],aktuell=null,entwurf=null,geb=null,wartet=false,pending=null,kategorie='',dirty=false,kontext=null;
 let form,auswahl,liste,filter,status,speicherstand,speichernKnopf,vorschauKnopf,kopierKnopf,schichten,werte,zuordnungen,pruefung,verwendung,revisionen,begruendung,name,typ,neuanlegen,uiSprache,komponentenwahl,komponente='wirksam';
 const parameter=()=>new URLSearchParams({standort:kontext.standort,szenario:kontext.szenario,komponente});
 const kontextGleich=()=>{const z=konfig.modell();return z?.standort===kontext?.standort&&z?.szenario===kontext?.szenario};
 const nachricht=e=>{status.textContent=e.message||String(e);status.setAttribute('role','alert')};
 const aktion=fn=>async()=>{try{await fn()}catch(e){nachricht(e)}};
 function knopf(key,fn){const b=element('button',text(key));b.type='button';b.onclick=aktion(fn);return b}
 // Gesperrte Schreibknöpfe zeigen ihren Grund sichtbar daneben (DECISIONS 13.12.: nichts still sperren)
 let nummer=0;
 function schreibknopf(key,fn){const b=knopf(key,fn),g=element('span',null,'hint'),w=element('span');
  g.dataset.sperrgrund='1';g.id='sperrgrund-'+(++nummer);g.hidden=true;g.style.cssText='margin-left:.4rem;color:#7a4b00';
  w.append(b,g);b.sperrgrund=g;b.huelle=w;return b}
 function sperren(b,grund){b.disabled=!!grund;b.title=grund||'';b.sperrgrund.textContent=grund||'';b.sperrgrund.hidden=!grund;
  if(grund)b.setAttribute('aria-describedby',b.sperrgrund.id);else b.removeAttribute('aria-describedby')}
 function schreibsperre(){if(info?.schreiben!==true)return text('locked.'+(info?.schreibgrund||'recht'));return komponente==='system'?text('locked.system'):''}
 const szenariosperre=()=>konfig.modell()?.szenario_bearbeitbar?'':text('locked.scenario');
 // Fehlende Pflichtangaben und abgelehntes Speichern: rot am betroffenen Feld, mit der Meldung dort
 let markiert=[];
 function fehlerLoeschen(nur){markiert=markiert.filter(([el,m])=>{if(nur&&el!==nur)return true;
  el.removeAttribute('aria-invalid');el.removeAttribute('aria-describedby');el.style.outline='';m.remove();return false})}
 function amFeld(el,meldung){if(!el)return;fehlerLoeschen(el);const m=element('span',meldung);m.dataset.feldfehler='1';m.id='feldfehler-'+(++nummer);
  m.setAttribute('role','alert');m.style.cssText='display:block;color:#b00020;font-weight:600';
  el.setAttribute('aria-invalid','true');el.setAttribute('aria-describedby',m.id);el.style.outline='2px solid #b00020';
  // hinter das Label (nicht hinein: die Meldung gehört zur Beschreibung, nicht zum Feldnamen)
  const ort=el===schichten?null:el.parentElement;if(!ort)schichten.append(m);else if(ort.tagName==='LABEL')ort.after(m);else ort.append(m);
  markiert.push([el,m])}
 const befundMeldung=code=>code==='missing:begruendung'?text('reason_required'):befundText(code);
 function befundFeld(code){
  const [art,k='']=code.split(':');
  if(k==='name')return name;if(k==='editor_typ')return typ;if(k==='begruendung')return begruendung;
  const z=zuordnungen.querySelector('[data-zuordnung="'+k+'"]');if(z)return z;
  const w=werte.querySelector('tr[data-eigenschaft="'+(info?.felder?.[k]?.[0]||k)+'"]');if(w)return w.querySelector('[data-wert]');
  if(['layers','depth','reference','cycle','order'].includes(art)||['hydraulics','dicke_m','soil_profile','soil_layer','schicht','schichten'].includes(k))
   return zuordnungen.querySelector('[data-bodenref]')||schichten;
  return null;
 }
 // Speicherstand des angezeigten Eintrags: gespeichert, geändert oder neu
 function standZeigen(){
  speicherstand.hidden=!entwurf||form.hidden;if(speicherstand.hidden)return;
  const z=!aktuell?'neu':dirty?'ungespeichert':'gespeichert';
  speicherstand.dataset.speicherstand=z;speicherstand.textContent=text({neu:'state.new',ungespeichert:'state.unsaved',gespeichert:'state.saved'}[z]);
  speicherstand.style.cssText='font-weight:600;padding:.2rem .5rem;border-radius:4px;display:inline-block;'+(z==='gespeichert'?'background:#e3f1e5;color:#1d5b2b':'background:#fff1d6;color:#7a4b00');
 }
 function feld(label,input){const l=element('label');l.append(element('span',label),input);return l}
 function selekt(optionen,wert){const s=element('select');for(const [v,t] of optionen)s.append(new Option(t,v));s.value=wert??'';return s}
 const FELDNAMEN={art:'surface_kind'};
 function beschriftung(k){const n=text('property.'+k);if(n!=='ui.material_editor.property.'+k&&n!=='property.'+k)return n;
  if(info?.felder?.[k]&&info.felder[k][0]!==k)return beschriftung(info.felder[k][0]);
  const f=FELDNAMEN[k]||k,t=text(f);return t==='ui.material_editor.'+f||t===f?k:t}
 // Nach Prüfung und Speichern: „Im Modell verwendbar: ja / nein, es fehlt: …“ (DECISIONS 13.12.)
 function verwendbarText(p){
  if(p.zuweisbar)return text('usable_yes');
  const fehlt=(p.befunde||[]).filter(b=>b.startsWith('missing:')).map(b=>beschriftung(b.slice(8)));
  const sonst=(p.befunde||[]).filter(b=>!b.startsWith('missing:')).map(befundText);
  return [fehlt.length?text('usable_missing',{fields:fehlt.join(', ')}):'',sonst.length?text('usable_invalid',{reasons:sonst.join('; ')}):'']
   .filter(Boolean).join(' ')||text('usable_invalid',{reasons:'?'});
 }
 // Beläge: Bodentyp mit der Katalogannahme vorbelegen, sichtbar und änderbar (Boden unter Belägen)
 let bodenVorbelegt=false;
 function bodenVorbelegen(){
  const z=entwurf.zuordnungen||={};
  if(entwurf.editor_typ==='oberflaeche'&&['pavement','vegetation'].includes(z.art)&&z.soil_type==null&&info?.unterbau_belag){
   z.soil_type=info.unterbau_belag.soil_type;bodenVorbelegt=true}
 }
 function daten(){return aktuell?.stand?.eintraege[aktuell.stand.wurzel]}
 function schreibbar(){return info?.schreiben===true&&komponente!=='system'}
 function revisionsRef(){return aktuell?{id:aktuell.id,revision:aktuell.revision,...(komponente==='system'?{komponente:'system'}:{})}:null}
 const materialRef=r=>r.id+(r.revision&&!r.arbeitsfassung?'@'+r.revision:'');
 function baue(){
  uiSprache=root.KCSprache?.sprache?.();
  dialog=element('dialog');dialog.id='materialeditor';dialog.setAttribute('aria-labelledby','materialeditor-titel');
  dialog.style.cssText='width:min(1240px,96vw);max-height:92vh;padding:1rem;border:1px solid #6c858b;border-radius:8px;overflow:auto';
  const kopf=element('div',null,'row');const h=element('h2',text('title'));h.id='materialeditor-titel';h.style.flex='1';
  kopf.append(h,knopf('close',()=>schliessen()));dialog.append(kopf);
  dialog.append(element('p',text('scope'),'hint'));
  const raster=element('div');raster.style.cssText='display:flex;flex-wrap:wrap;gap:1rem;align-items:flex-start';dialog.append(raster);
  const links=element('aside');links.style.cssText='flex:1 1 220px;min-width:200px';raster.append(links);
  komponentenwahl=selekt(['wirksam','system','nutzer'].map(k=>[k,text('component.'+k)]),komponente);
  komponentenwahl.dataset.materialkomponente='1';komponentenwahl.onchange=aktion(()=>sichtWechseln(komponentenwahl.value));
  links.append(feld(text('component'),komponentenwahl));
  filter=element('input');filter.type='search';filter.oninput=listen;
  auswahl=selekt([['',text('all')],...TYPEN.map(t=>[t,text('type.'+t)]),['gebaeude',text('buildings')]],'');
  auswahl.onchange=()=>{kategorie=auswahl.value;listen();if(kategorie==='gebaeude')gebaeudeForm()};
  links.append(feld(text('search'),filter),feld(text('category'),auswahl));
  liste=element('select');liste.dataset.materialliste='1';liste.size=14;liste.style.cssText='width:100%;margin-top:.5rem';liste.setAttribute('aria-label',text('library'));
  liste.onchange=aktion(async()=>{if(dirty&&!root.confirm(text('discard')))return;await laden(liste.value)});links.append(liste);
  neuanlegen=schreibknopf('new',()=>{if(!schreibbar())return;aktuell=null;begruendung.value='';entwurf={id:'entwurf',name:'',editor_typ:TYPEN.includes(kategorie)?kategorie:'material',kategorie:'material',eigenschaften:{},quellparameter:{},belege:[],schichten:[],zuordnungen:{}};bodenVorbelegt=false;dirty=true;anzeigen()});links.append(neuanlegen.huelle);
  links.append(knopf('buildings',gebaeudeForm));
  const rechts=element('section');rechts.style.cssText='flex:3 1 650px;min-width:0';raster.append(rechts);
  status=element('p');status.setAttribute('role','status');rechts.append(status);
  speicherstand=element('p');speicherstand.setAttribute('role','status');speicherstand.hidden=true;rechts.append(speicherstand);
  form=element('fieldset');form.style.minWidth='0';rechts.append(form);
  name=element('input');name.type='text';name.required=true;
  typ=selekt(TYPEN.map(t=>[t,text('type.'+t)]),'material');
  typ.onchange=()=>{sammeln();anzeigen()};
  form.append(feld(text('name'),name),feld(text('category'),typ));
  revisionen=element('div');rechts.insertBefore(revisionen,form);
  zuordnungen=element('div',null,'row');form.append(zuordnungen);
  werte=element('div');form.append(element('h3',text('properties')),werte);
  schichten=element('div');form.append(element('h3',text('layers')),schichten);
  const actions=element('div',null,'row');
  vorschauKnopf=schreibknopf('preview',vorschau);
  kopierKnopf=schreibknopf('copy',()=>{sammeln();entwurf.ursprung=entwurf.id;entwurf.kopiervorlage=revisionsRef();entwurf.id='entwurf';aktuell=null;dirty=true;anzeigen()});
  actions.append(vorschauKnopf.huelle,kopierKnopf.huelle);form.append(actions);
  begruendung=element('textarea');begruendung.rows=2;form.append(feld(text('reason'),begruendung));
  speichernKnopf=schreibknopf('save',speichern);form.append(speichernKnopf.huelle);
  form.oninput=e=>{dirty=true;if(e?.target)fehlerLoeschen(e.target);pruefung.replaceChildren(element('p',text('preview_required'),'hint'));standZeigen()};
  pruefung=element('section');rechts.append(pruefung);
  verwendung=element('section');rechts.append(verwendung);
  dialog.addEventListener('cancel',e=>{e.preventDefault();schliessen()});
  document.body.append(dialog);
 }
 function schliessen(){if(dirty&&!root.confirm(text('discard')))return;dialog.close();dirty=false}
 function listen(){
  liste.replaceChildren();const suchen=filter.value.toLocaleLowerCase();
  const namen=new Map();for(const r of eintraege)namen.set(r.name,(namen.get(r.name)||0)+1);
  for(const r of eintraege)if((!kategorie||r.typ===kategorie)&&(r.name+' '+r.id).toLocaleLowerCase().includes(suchen))
   liste.append(new Option(r.name+' · '+text(r.angepasst?'adapted':r.komponente==='nutzer'||r.eigen?'own':'system')+(namen.get(r.name)>1?' ['+r.id+']':''),r.id));
  if(aktuell)liste.value=aktuell.id;
 }
 async function sichtWechseln(wahl,id){
  if(dirty&&!root.confirm(text('discard'))){komponentenwahl.value=komponente;return}
  const vorher=komponente;komponente=wahl;komponentenwahl.value=wahl;
  try{info=await konfig.api('/api/materialien?'+parameter())}catch(e){komponente=vorher;komponentenwahl.value=vorher;throw e}
  eintraege=info.eintraege;aktuell=null;entwurf=null;dirty=false;listen();sperren(neuanlegen,schreibsperre());
  form.hidden=true;standZeigen();revisionen.replaceChildren();pruefung.replaceChildren();verwendung.replaceChildren();
  status.textContent=text(wahl==='nutzer'&&!eintraege.length?'no_custom_entries':'choose_entry');
  if(id&&eintraege.some(r=>r.id===id))await laden(id);
 }
 async function laden(id,revision){
  const p=parameter();p.set('id',id);if(revision)p.set('revision',revision);
  aktuell=await konfig.api('/api/materialien/eintrag?'+p);bodenVorbelegt=false;entwurf=klonen(daten());entwurf.editor_typ ||= eintraege.find(r=>r.id===id)?.typ||'material';dirty=false;begruendung.value='';anzeigen();
 }
 function eigenschaftsfelder(obj,ort,felder){
  const t=element('table');t.style.width='100%';
  const h=element('tr');for(const k of ['property','value','unit','source'])h.append(element('th',text(k)));t.append(h);
  for(const [paket,[eig,einheit]] of Object.entries(info.felder)){
   if(!felder.includes(paket))continue;
   const e=obj[eig]||{},tr=element('tr');tr.dataset.eigenschaft=eig;
   tr.append(element('td',beschriftung(eig)));
   const v=element('input');v.type='number';v.step='any';v.value=typeof e.wert==='number'?e.wert:'';v.dataset.wert='1';v.style.width='8em';
   const u=element('input');u.value=e.einheit||einheit;u.dataset.einheit='1';u.style.width='8em';u.readOnly=true;
   const q=element('input');q.type='text';q.dataset.quelle='1';q.value=(e.belege||[]).map(b=>b.quelle).join(' | ');q.style.width='100%';
   for(const input of [v,u,q]){const td=element('td');td.append(input);tr.append(td)}t.append(tr);
  }
  ort.append(t);
 }
 function eigenschaftenLesen(ort,vorher){
  const props=klonen(vorher||{});
  for(const tr of ort.querySelectorAll('tr[data-eigenschaft]')){
   const k=tr.dataset.eigenschaft,v=zahlenwert(tr.querySelector('[data-wert]').value),u=tr.querySelector('[data-einheit]').value,q=tr.querySelector('[data-quelle]').value.trim();
   if(v===null&&!Object.hasOwn(props,k))continue;
   const alt=props[k]||{};
   props[k]={...alt,wert:v,einheit:u,literaturpruefung:'in_diesem_Arbeitsschritt_nicht_unabhaengig_geprueft',
    status:v!==alt.wert?'eigene_Angabe':(alt.status||'eigene_Angabe'),
    belege:q===(alt.belege||[]).map(b=>b.quelle).join(' | ')?alt.belege:[{quelle:q,zeile:1}]};
  }
  return props;
 }
 function sammeln(){
  if(!entwurf)return;
  entwurf.name=name.value.trim();entwurf.editor_typ=typ.value;
  entwurf.kategorie=typ.value==='material'?'material':typ.value==='bodenprofil'?'boden':'aufbau';
  entwurf.eigenschaften=eigenschaftenLesen(werte,entwurf.eigenschaften);
  entwurf.zuordnungen ||= {};
  for(const e of zuordnungen.querySelectorAll('[data-zuordnung]')){
   const k=e.dataset.zuordnung;if(e.value==='')delete entwurf.zuordnungen[k];else entwurf.zuordnungen[k]=k==='art'?e.value:Number(e.value);
  }
  const boden=zuordnungen.querySelector('[data-bodenref]');
  if(boden){entwurf.referenzen ||= {};if(boden.value)entwurf.referenzen.bodenprofil=boden.value;else delete entwurf.referenzen.bodenprofil}
  const fv=zuordnungen.querySelector('[data-fenster-vorgabe]');
  if(fv){entwurf.paket_zusatz ||= {};entwurf.paket_zusatz.fenster_palm_vorgabe=fv.checked}
  const fenster=zuordnungen.querySelector('[data-fensterref]');
  if(fenster){entwurf.referenzen ||= {};if(fenster.value)entwurf.referenzen.fensterprofil=fenster.value;else delete entwurf.referenzen.fensterprofil}
  let oben=0;
  for(const row of schichten.querySelectorAll('[data-schicht]')){
   const i=Number(row.dataset.schicht),s=entwurf.schichten[i];
   s.index=i;s.oben_m=oben;s.dicke_m=zahlenwert(row.querySelector('[data-dicke]').value);oben+=s.dicke_m||0;
   s.material_ref=row.querySelector('[data-material]').value||null;
   const quelle=row.querySelector('[data-schichtquelle]').value.trim();
   if(quelle!==(s.belege||[]).map(b=>b.quelle).join(' | '))s.belege=[{quelle,zeile:1}];
   if(!s.material_ref)s.eigenschaften=eigenschaftenLesen(row,s.eigenschaften);
   else delete s.eigenschaften;
  }
 }
 function anzeigen(){
  form.hidden=false;form.disabled=!schreibbar();pruefung.replaceChildren();verwendung.replaceChildren();fehlerLoeschen();
  for(const b of [vorschauKnopf,kopierKnopf,speichernKnopf])sperren(b,schreibsperre());
  name.value=entwurf.name;typ.value=entwurf.editor_typ;status.textContent=komponente==='system'?text('system_note'):schreibbar()?text('editing_note'):schreibsperre();
  revisionen.replaceChildren();
  if(aktuell){
   revisionen.append(element('p',text(aktuell.komponente==='nutzer'?(aktuell.basis_vorhanden?'adapted':'own'):'system'),'hint'));
   if(aktuell.system_name)revisionen.append(element('p',text('basis',{name:aktuell.system_name}),'hint'));
   const details=element('details');details.append(element('summary',text('technical_details')),element('p',text('identity')+': '+aktuell.id));
   if(!aktuell.arbeitsfassung)details.append(element('p',text('revision')+': '+aktuell.revision));revisionen.append(details);
   if(komponente==='system'){const b=schreibknopf('customize',()=>sichtWechseln('wirksam',aktuell.id));
    sperren(b,info.schreiben?'':schreibsperre());revisionen.append(b.huelle)}
   if(aktuell.basis_vorhanden&&aktuell.komponente==='nutzer'){const b=schreibknopf('reset',zuruecksetzen);sperren(b,schreibsperre());revisionen.append(b.huelle)}
   if(aktuell.revisionen?.length){const s=selekt([['',text('current_copy')],...aktuell.revisionen.map(r=>[r.revision,r.nummer+' · '+r.zeit+' · '+r.begruendung])],aktuell.arbeitsfassung?'':aktuell.revision);
    s.onchange=aktion(()=>laden(aktuell.id,s.value||undefined));details.append(feld(text('history'),s));s.disabled=false}
  }
  zuordnungen.replaceChildren();
  if(['oberflaeche','bodenprofil'].includes(entwurf.editor_typ)){
   const art=selekt([['',text('choose')],['pavement',text('pavement')],['vegetation',text('vegetation')],['water',text('water')]],entwurf.zuordnungen?.art);
   art.dataset.zuordnung='art';art.onchange=()=>{sammeln();bodenVorbelegen();dirty=true;anzeigen()};zuordnungen.append(feld(text('surface_kind'),art));
   for(const k of ['pavement_type','vegetation_type','water_type','soil_type']){const i=element('input');i.type='number';i.min='1';i.step='1';i.value=entwurf.zuordnungen?.[k]??'';i.dataset.zuordnung=k;i.style.width='5em';
    if(k==='soil_type')i.oninput=()=>{bodenVorbelegt=false};zuordnungen.append(feld(text(k),i))}
   if(bodenVorbelegt&&entwurf.zuordnungen?.soil_type===info?.unterbau_belag?.soil_type)
    zuordnungen.append(element('p',text('soil_type_assumed',{value:info.unterbau_belag.soil_type}),'hint'));
  }
  if(entwurf.editor_typ==='oberflaeche'){
   const refs=selekt([['',text('choose')]],entwurf.referenzen?.bodenprofil);
   // Nicht verwendbare Bodenprofile bleiben sichtbar, ausgegraut mit Grund (nichts still ausblenden)
   for(const e of eintraege.filter(e=>e.typ==='bodenprofil')){
    const o=new Option(e.als_bodenprofil?e.name+' – '+befundText(e.als_bodenprofil):e.name,materialRef(e));
    if(e.als_bodenprofil){o.disabled=true;o.title=befundText(e.als_bodenprofil)}refs.append(o);
   }
   refs.value=entwurf.referenzen?.bodenprofil??'';
   refs.dataset.bodenref='1';refs.onchange=()=>{sammeln();if(refs.value){delete entwurf.referenzen.aufbau;entwurf.schichten=[]}dirty=true;anzeigen()};
   zuordnungen.append(feld(text('soil_profile_ref'),refs));
  }
  if(['wandprofil','dachprofil'].includes(entwurf.editor_typ)){
   const f=element('input');f.type='checkbox';f.checked=!!entwurf.paket_zusatz?.fenster_palm_vorgabe;f.dataset.fensterVorgabe='1';
   zuordnungen.append(feld(text('palm_windows'),f));
   const refs=selekt([['',text('window_like_wall')],...eintraege.filter(e=>e.typ==='wandprofil'&&e.id!==entwurf.id).map(e=>[materialRef(e),e.name])],entwurf.referenzen?.fensterprofil);
   refs.dataset.fensterref='1';refs.onchange=()=>{sammeln();if(refs.value)entwurf.paket_zusatz.fenster_palm_vorgabe=false;dirty=true;anzeigen()};
   zuordnungen.append(feld(text('window_profile'),refs));
  }
  const fs=entwurf.editor_typ==='material'?['lambda','rho_c','albedo','emissivity','z0']:
   ['wandprofil','dachprofil'].includes(entwurf.editor_typ)?['albedo','emissivity','z0','fenster','transmissivitaet']:
   entwurf.editor_typ==='bodenprofil'?Object.keys(info.felder).slice(8):['albedo','emissivity','z0','lai'];
  werte.replaceChildren();eigenschaftsfelder(entwurf.eigenschaften,werte,fs);
  const unbekannt=Object.entries(entwurf.eigenschaften).filter(([k])=>!fs.some(p=>info.felder[p][0]===k));
  if(unbekannt.length){const d=element('details');d.append(element('summary',text('other_values')),element('pre',JSON.stringify(Object.fromEntries(unbekannt),null,2)));werte.append(d)}
  schichten.replaceChildren();entwurf.schichten ||= [];
  const grafik=element('div');grafik.setAttribute('role','img');grafik.setAttribute('aria-label',text('layer_graph'));grafik.style.cssText='display:flex;flex-direction:column;max-width:500px;margin:.5rem 0';
  entwurf.schichten.forEach((s,i)=>{const g=element('div',(i+1)+' · '+(s.dicke_m??'?')+' m · '+(eintraege.find(e=>e.id===s.material_ref)?.name||text('inline')));g.style.cssText='padding:5px;border:1px solid #789;background:'+(i%2?'#e1ecea':'#f0f3f5');grafik.append(g)});
  schichten.append(grafik);
  entwurf.schichten.forEach((s,i)=>{
   const row=element('fieldset');row.dataset.schicht=i;row.style.minWidth='0';row.append(element('legend',text('layer',{number:i+1})));
   const d=element('input');d.type='number';d.min='0';d.step='any';d.value=s.dicke_m??'';d.dataset.dicke='1';d.style.width='7em';
   const optionen=[['',text('inline')],...eintraege.filter(e=>e.typ==='material'||e.id.startsWith('palm:soil_pars:')).map(e=>[materialRef(e),e.name])];
   if(s.material_ref&&!optionen.some(([v])=>v===s.material_ref))optionen.push([s.material_ref,s.material_ref]);
   const m=selekt(optionen,s.material_ref);m.dataset.material='1';m.onchange=()=>{sammeln();dirty=true;anzeigen()};
   row.append(feld(text('thickness'),d),feld(text('material'),m));
   const quelle=element('input');quelle.type='text';quelle.dataset.schichtquelle='1';quelle.value=(s.belege||[]).map(b=>b.quelle).join(' | ');row.append(feld(text('source'),quelle));
   if(!s.material_ref){const art=selekt([['pavement',text('thermal_layer')],['soil',text('soil_layer')]],s.art||'pavement');
    art.onchange=()=>{sammeln();s.art=art.value;dirty=true;anzeigen()};row.append(feld(text('layer_kind'),art));
    eigenschaftsfelder(s.eigenschaften||{},row,s.art==='soil'?Object.keys(info.felder).slice(8):['lambda','rho_c']);
   }else row.append(knopf('inline_copy',async()=>{
    sammeln();let e=aktuell?.stand.eintraege[s.material_ref];
    if(!e){const p=parameter(),[id,revision]=s.material_ref.split('@');p.set('id',id);if(revision)p.set('revision',revision);const a=await konfig.api('/api/materialien/eintrag?'+p);e=a.stand.eintraege[a.stand.wurzel]}
    s.eigenschaften=klonen(e.eigenschaften);s.art=Object.hasOwn(s.eigenschaften,'vg_alpha')?'soil':'pavement';s.material_ref=null;dirty=true;anzeigen();
   }));
   for(const [key,delta] of [['up',-1],['down',1]])row.append(knopf(key,()=>{sammeln();const j=i+delta;if(j<0||j>=entwurf.schichten.length)return;[entwurf.schichten[i],entwurf.schichten[j]]=[entwurf.schichten[j],entwurf.schichten[i]];dirty=true;anzeigen()}));
   row.append(knopf('remove',()=>{sammeln();entwurf.schichten.splice(i,1);dirty=true;anzeigen()}));schichten.append(row);
  });
  if(entwurf.editor_typ!=='material')schichten.append(knopf('add_layer',()=>{sammeln();const i=entwurf.schichten.length;
   entwurf.schichten.push({index:i,oben_m:0,dicke_m:['oberflaeche','bodenprofil'].includes(entwurf.editor_typ)?info.bodentiefen[i]?.[1]??null:null,material_ref:null,eigenschaften:{},belege:[]});dirty=true;anzeigen()}));
  // Schichtknöpfe sperrt das Formular mit; Grund als Titel (sichtbar steht er an Prüfen, Kopieren, Speichern)
  for(const b of form.querySelectorAll('button'))if(!b.sperrgrund)b.title=schreibbar()?'':schreibsperre();
  if(aktuell){zeigVorschau(aktuell.vorschau,aktuell.komponente==='nutzer'?aktuell.system_vorschau:null,'basis_changes','saved');verwendung.append(element('h3',text('uses')));
   for(const v of aktuell.verwendungen||[])verwendung.append(element('p',v.fehler?`${v.standort} / ${v.szenario}: ${v.fehler}`:`${v.standort} / ${v.szenario} · ${text('role.'+v.rolle)} · ${v.zellen} ${text('cells')}`));
   if(!aktuell.verwendungen?.length)verwendung.append(element('p',text('no_uses')));
  }
  standZeigen();
 }
 // bezug: 'saved' (gespeicherter Stand) oder 'inputs' (aktuelle, noch nicht gespeicherte Eingaben)
 function zeigVorschau(p,vorher,aenderungstitel='changes',bezug='inputs'){
  pruefung.replaceChildren(element('h3',text('effective')));
  const urteil=element('p',text('usable_for.'+bezug)+' '+(p.bereich==='material'?text('material_ready'):verwendbarText(p)));urteil.dataset.bezug=bezug;urteil.dataset.verwendbar=p.zuweisbar?'ja':'nein';
  pruefung.append(urteil);
  for(const a of p.albedotypen||[])pruefung.append(element('p',text('albedo_mapping',a)));
  if(p.definition){
   const t=element('table');
   for(const [k,v] of Object.entries(p.definition))if(typeof v!=='object'){
    const r=element('tr');r.append(element('th',info.felder[k]?beschriftung(info.felder[k][0]):text('definition.'+k)),element('td',String(v)));t.append(r)}
   pruefung.append(t);
   (p.definition.schichten||[]).forEach((s,i)=>{const a=element('p',text('layer',{number:i+1})+': '+Object.entries(s).map(([k,v])=>
    (info.felder[k]?beschriftung(info.felder[k][0]):k==='lambda_h'?beschriftung('waermeleitfaehigkeit'):text('definition.'+k))+' = '+v).join(' · '));pruefung.append(a)});
   const d=element('details'),pre=element('pre',JSON.stringify(p.definition,null,2));pre.style.cssText='white-space:pre-wrap;max-height:320px;overflow:auto';d.append(element('summary',text('raw_values')),pre);pruefung.append(d);
  }
  if(vorher){const d=differenz(wirksameWerte(vorher.definition),wirksameWerte(p.definition));pruefung.append(element('h4',text(aenderungstitel)));
   for(const z of d)pruefung.append(element('p',z.pfad+': '+JSON.stringify(z.vorher)+' → '+JSON.stringify(z.nachher)));
   if(!d.length)pruefung.append(element('p',text('unchanged')));
  }
  if(p.zuweisbar&&aktuell&&!dirty){const b=schreibknopf('assign',zuweisen);sperren(b,szenariosperre());pruefung.append(b.huelle)}
  // Feldmarken nur, wenn die Prüfung zu den angezeigten Eingaben gehört
  fehlerLoeschen();if(bezug==='inputs'||!dirty)for(const b of p.befunde||[])amFeld(befundFeld(b),befundMeldung(b));
 }
 function befundText(code){const key=code.split(':')[0];return text('issue.'+key)+': '+code.split(':').slice(1).map(beschriftung).join(' · ')}
 async function vorschau(){
  sammeln();if(!schreibbar())return;
  const a=await konfig.post('/api/materialien/vorschau',{eintrag:entwurf,...kontext});zeigVorschau(a.vorschau,aktuell?.vorschau);
 }
 async function speichern(){
  if(!schreibbar())return;sammeln();if(!kontextGleich())throw Error(text('context_changed'));
  const a=await konfig.post('/api/materialien/vorschau',{eintrag:entwurf,...kontext});zeigVorschau(a.vorschau,aktuell?.vorschau);
  if(!begruendung.value.trim()){amFeld(begruendung,text('reason_required'));throw Error(text('reason_required'))}
  if(!root.confirm(text('confirm_save')))return;
  const q={eintrag:entwurf,elternrevision:aktuell?.id===entwurf.id?(Object.hasOwn(aktuell,'schreibrevision')?aktuell.schreibrevision:aktuell.revision):null,begruendung:begruendung.value,...kontext};
  let d;try{d=await konfig.post('/api/materialien',q)}
  catch(e){const g=e.daten?.message?.params?.reason;if(g)amFeld(befundFeld(g),befundMeldung(g));throw e}
  dirty=false;begruendung.value='';
  info=await konfig.api('/api/materialien?'+parameter());eintraege=info.eintraege;listen();await laden(d.id);
  status.textContent=text('saved')+' '+(d.vorschau.bereich==='material'?text('material_ready'):verwendbarText(d.vorschau));
  status.dataset.verwendbar=d.vorschau.zuweisbar?'ja':'nein';
  void konfig.belaglisteAktualisieren?.();
 }
 async function zuruecksetzen(){
  if(!schreibbar()||!aktuell?.basis_vorhanden)return;if(!kontextGleich())throw Error(text('context_changed'));
  if(!begruendung.value.trim()){amFeld(begruendung,text('reason_required'));throw Error(text('reason_required'))}if(!root.confirm(text('confirm_reset')))return;
  const id=aktuell.id;await konfig.post('/api/materialien',{eintrag:{id},zuruecksetzen:true,
   elternrevision:aktuell.schreibrevision??aktuell.revision,begruendung:begruendung.value,...kontext});
  dirty=false;await sichtWechseln('wirksam',id);status.textContent=text('reset_done');
  void konfig.belaglisteAktualisieren?.();
 }
 function zuweisen(){
  if(!kontextGleich())throw Error(text('context_changed'));
  const z=konfig.modell();if(!z.szenario_bearbeitbar)throw Error(text('scenario_required'));
  const art=entwurf.editor_typ,rolle=art==='bodenprofil'?'bodenprofil':art==='wandprofil'?'wand':art==='dachprofil'?'dach':'material';
  pending={rolle,ref:revisionsRef(),kontext:{...kontext}};
  if(rolle==='wand'||rolle==='dach'){
  if(geb){dirty=false;gebaeudeForm();return}
   wartet=true;dirty=false;dialog.close();konfig.hinweis(text('click_building'));return;
  }
  dirty=false;dialog.close();konfig.werkzeug(rolle==='bodenprofil'?'bodenprofil':'rechteck');konfig.hinweis(text('draw_assignment'));
 }
 function gebaeudeForm(){
  form.hidden=true;standZeigen();pruefung.replaceChildren();verwendung.replaceChildren();status.textContent=text('building_scope');
  pruefung.append(knopf('pick_building',()=>{wartet=true;dialog.close();konfig.hinweis(text('click_building'))}));
  pruefung.append(knopf('draw_building',()=>{dialog.close();konfig.werkzeug('neubau')}),knopf('demolish',()=>{dialog.close();konfig.werkzeug('abriss')}));
  if(!geb)return;
  pruefung.append(element('p',text('building_selected',{cells:geb.zellen,area:geb.flaeche_m2})));
  const felder={};for(const k of ['hoehe','gebaeudetyp','wand','dach']){
   const i=element('input');i.type='number';i.step=k==='hoehe'?'any':'1';i.value=geb.werte[k].length===1?geb.werte[k][0]:'';i.placeholder=text('mixed');
   if(k==='wand'||k==='dach')i.readOnly=true;felder[k]=i;pruefung.append(feld(text('building.'+k),i));
  }
  if(pending&&['wand','dach'].includes(pending.rolle))pruefung.append(element('p',text('selected_profile')+': '+pending.ref.id));
  pruefung.append(element('p',text('window_note'),'hint'));
  const b=schreibknopf('apply_building',async()=>{
   if(!kontextGleich())throw Error(text('context_changed'));
   const m={typ:'gebaeude_aendern',x:geb.x,y:geb.y};
   for(const k of ['hoehe','gebaeudetyp'])if(felder[k].value!=='')m[k]=Number(felder[k].value);
   const materialauswahl=pending?{[pending.rolle]:pending.ref}:null;
   if(!root.confirm(text('confirm_assignment',{cells:geb.zellen})))return;
   const a=await konfig.post('/api/massnahme',{...kontext,massnahme:m,materialauswahl,gebaeude_vorher:geb.sha256});
   pending=null;await konfig.zeigen(a);dialog.close();konfig.hinweis(text('assigned'));
  });sperren(b,szenariosperre());pruefung.append(b.huelle);
 }
 async function oeffnen(c){
  if(dirty&&!root.confirm(text('discard')))return;dirty=false;
  konfig=c;const z=c.modell();kontext={standort:z.standort,szenario:z.szenario};geb=null;pending=null;wartet=false;
  if(dialog&&uiSprache!==root.KCSprache?.sprache?.()){dialog.remove();dialog=null}
  if(!dialog)baue();
  info=await konfig.api('/api/materialien?'+parameter());eintraege=info.eintraege;listen();
  sperren(neuanlegen,schreibsperre());
  form.hidden=true;standZeigen();pruefung.replaceChildren();status.textContent=text('choose_entry');dialog.showModal();
 }
 async function kartenklick(q){
  if(!wartet)return false;wartet=false;
  try{if(!kontextGleich())throw Error(text('context_changed'));
   const p=parameter();p.set('x',q.x);p.set('y',q.y);geb=await konfig.api('/api/materialien/gebaeude?'+p);
   gebaeudeForm();dialog.showModal();
  }catch(e){konfig.hinweis(e.message,true)}return true;
 }
 function vorbereiten(m){
  if(!pending)return {};
  if(!kontextGleich()){pending=null;throw Error(text('context_changed'))}
  const passend=pending.rolle==='material'?['belag','abriss'].includes(m.typ):pending.rolle==='bodenprofil'?m.typ==='belag':['gebaeude','gebaeude_aendern'].includes(m.typ);
  if(!passend)return {};
  if(pending.rolle==='bodenprofil'){delete m.material;delete m.boden_typ;delete m.unterboden_beibehalten;m.boden_profil=0}
  if(pending.rolle==='material')delete m.unterboden_beibehalten;
  return {materialauswahl:{[pending.rolle]:pending.ref}};
 }
 const API={oeffnen,kartenklick,vorbereiten,wartet:()=>wartet,
  bodenprofilBereit:()=>pending?.rolle==='bodenprofil'&&kontextGleich(),
  angewendet(){pending=null},differenz,zahlenwert,befundText,verwendbarText};
 root.KCMaterialeditor=API;
 if(typeof module!=='undefined')module.exports=API;
})(globalThis);
