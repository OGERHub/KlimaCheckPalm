/* Fallbezogene Formulare: drei geführte Ansichten, gemeinsamer Rezeptvertrag. */
'use strict';
globalThis.KCFallformular=(()=>{
 const WEGE={wissenschaft:{titel:'Forschung',bild:'bilanz',text:'Modell, Antrieb und Rechenparameter vollständig prüfen.'},
  unterricht:{titel:'Unterricht',bild:'mrt',text:'Schritt für Schritt ein Untersuchungsgebiet erkunden und Varianten vergleichen.'},
  entdecken:{titel:'Entdecken',bild:'baum',text:'Unser Beispielgebiet: Bäume, Boden und Schatten entdecken.'}};
 // Vorlaufbeginn wie fall_bauen.py (antrieb.rechenbeginn, Projektleiter 22.12.2026, B4): Rechenbeginn = Lauftag +
 // (Oberflächenmodus: Fensterende, sonst Fensteranfang) − UTC-Versatz; mit Sonnenfenster beginnen LES und RANS um
 // 00:00 Ortszeit, der Oberflächenmodus endet zur aufgerundeten Stunde des Sonnenuntergangs (Sonne über sonne_ab,
 // Formel wie PALM ohne Zeitgleichung, antrieb.sonnenhoehe); Vorlaufbeginn = Rechenbeginn − Vorlaufdauer.
 function sonnenhoehe(breite,laenge,doy,sek){const r=Math.PI/180,d2=2*Math.PI/365,dekl=Math.asin(Math.sin(23.45*r)*Math.sin(d2*doy-d2*81)),
  h=2*Math.PI*(sek/86400)+laenge*r-Math.PI,cz=Math.sin(breite*r)*Math.sin(dekl)+Math.cos(breite*r)*Math.cos(dekl)*Math.cos(h);
  return Math.asin(Math.max(-1,Math.min(1,cz)))/r}
 function sonnenEnde(breite,laenge,tag,min,utc){const t0=Date.UTC(+tag.slice(0,4),+tag.slice(5,7)-1,+tag.slice(8,10)),
  doy=Math.round((t0-Date.UTC(+tag.slice(0,4),0,1))/864e5)+1;let ende=null;
  for(let i=0;i<=1440;i++){const s=i/60;if(sonnenhoehe(breite,laenge,doy,(((s-utc)%24)+24)%24*3600)>min)ende=s}return ende}
 function vorlaufBeginn({tag,modus,von,bis,sonne_ab,utc_versatz,vorlauf_h=24,breite=null,laenge=null}){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(tag||'')||utc_versatz==null)return null;   // Versatz vom Server (/api/ortszeit)
  if(sonne_ab!=null){if(modus==='oberflaeche'){if(breite==null||laenge==null)return null;const e=sonnenEnde(breite,laenge,tag,sonne_ab,utc_versatz);if(e==null)return null;bis=Math.ceil(e)}
   else von=0}
  const t0=Date.UTC(+tag.slice(0,4),+tag.slice(5,7)-1,+tag.slice(8,10));
  return new Date(t0+((modus==='oberflaeche'?bis:von)-utc_versatz-vorlauf_h)*36e5)}
 // Monat des Vorlaufbeginns in MEZ (UTC+1), wie boden.anfangszustand
 function bodenMonat(werte){const b=vorlaufBeginn(werte);return b?new Date(b.getTime()+36e5).getUTCMonth()+1:null}
 const FELDER={
  tag:['Datum','date'],modus:['Rechenart','select',{oberflaeche:'Oberflächenrechnung – Luft vorgeben',les:'LES – Luftströmung berechnen'}],
  sonne_ab:['Sonnenfenster ab Höhe (°)','optional',0,90,'Festes Uhrzeitfenster'],von:['Beginn (Ortszeit, h)','integer',0,23],bis:['Ende (Ortszeit, h)','integer',1,24],
  // Pufferfaktor Pflicht, Vorgabe 2,0; die Pufferstufe entfällt als Eingabe (DECISIONS W3, creu 23.12.2026)
  puffer:['Zusätzlicher Rand (× Gebäudehöhe)','number',.25,10],
  // Pufferart (creu 25.12.2026): nur LES; gleichmäßig = N · h_max auf allen Seiten (N 0,25–6 in 0,25), winddamp immer ein
  pufferart:['Pufferart','select',{wind:'nach Wind',gleichmaessig:'gleichmäßig'}],
  // FFT-Anpassung (creu 25.12.2026): nur LES; leer = null = Vorgabe „kleiner“ bei LES (fallrezept.vorbereiten)
  fft_anpassung:['FFT-Anpassung','select',{'':'Vorgabe (kleiner)',kleiner:'kleiner',groesser:'größer',keine:'keine'}],kontext:['Umgebung um das Untersuchungsgebiet (m)','number',0,300],
  transpiration:['Verdunstung der Bäume berücksichtigen','bool'],baeume_weglassen:['Bäume ohne vollständige Maße weglassen','bool'],
  winddamp:['Startwind dämpfen','bool'],ensemble:['Streuungsvariante (0 = Standard)','integer',0,99],
  // utc_versatz: kein Eingabefeld (creu 24.12.2026); der Server bestimmt ihn aus der Zeitzone des Pakets, das Formular zeigt ihn
  hmax:['Gebäudehöhenanker (m)','optional',0,null,'Aus Modell bestimmen'],
  minuten:['Dauer der Strömungsrechnung (min)','optional',.01,null,'Vorgabe verwenden'],wind_min:['Mindestwind des Falls (m/s)','optional',0,10,'Vorgabe der Rechenart'],
  // Vorlauf-Luft (DECISIONS 21.12., S0-4): Serverprüfung fallrezept.rechnung, Werte wie fallrezept.VORLAUF_VERFAHREN;
  // leer = null = Vorgabe nach Antriebsart (fallrezept.VORLAUF_VORGABE), Text wechselt mit dem gewählten Wetter
  vorlauf_verfahren:['Vorlauf-Luft','select',{'':'Vorgabe nach Antriebsart',extreme:'Extreme treffen',wettergang:'Wettergang angleichen'}],
  // Bodenquelle (DECISIONS S0-5, Projektleiter 22.12.2026): Serverprüfung fallrezept.rechnung, Werte wie fallrezept.BODEN_QUELLEN;
  // Pflicht bei Messreihen; Vorauswahl nach Präferenz nur hier im Formular (meta.boden_praeferenz, Projektleiter 22.12.2026);
  // leer = null nur beim Idealtag (Potsdam automatisch, Feld gesperrt).
  boden_quelle:['Bodenstart aus','select',{'':'Beim Idealtag automatisch (Potsdam)',hostrada:'HOSTRADA (Lufttemperatur der Zelle, 12 Monate)',try:'Testreferenzjahr (TRY)',messung:'Messreihe, fehlende Monate aus HOSTRADA',handwert:'Handwert der tiefsten Temperatur'}],
  boden_tief_c:['Tiefste Bodentemperatur (°C)','optional',-30,40,'Kein Handwert'],boden_begruendung:['Begründung des Handwerts','text']};
 const WETTER={t_min:['Tiefste Lufttemperatur (°C)','number'],h_t_min:['Uhrzeit der tiefsten Temperatur (h)','integer',0,23],t_max:['Höchste Lufttemperatur (°C)','number'],h_t_max:['Uhrzeit der höchsten Temperatur (h)','integer',0,23],
  rh_min:['Geringste Luftfeuchte (%)','number',0,100],h_rh_min:['Uhrzeit geringster Feuchte (h)','integer',0,23],rh_max:['Höchste Luftfeuchte (%)','number',0,100],h_rh_max:['Uhrzeit höchster Feuchte (h)','integer',0,23],
  wind_10m:['Wind in 10 m (m/s)','number',0],richtung:['Wind aus Richtung (°)','number',0,360],z0:['Rauigkeitslänge (m)','number',.00001],
  // Wassertemperatur nur im Wetter (DECISIONS 21.12., Entscheidungen 2 und 6); Bereich wie speicher.py rezept_wetter_pruefen
  wasser_t:['Wassertemperatur (°C)','optional',0,40,'Aus Standort oder Jahreszeit bestimmen']};
 // Schicht 1: Feldtexte aus dem Sprachkatalog (field.<gruppe>.<feld>.title/short/text); Einheit und Feldcode bleiben gleich.
 // Weitere Felder: Eintrag hier ergänzen und Schlüssel in de.json und en.json anlegen (Test web.tests.test_sprachmodul).
 const KATALOG={tag:['field.simulation.date',''],modus:['field.simulation.mode',''],sonne_ab:['field.simulation.sun_elevation_min_deg','°'],
  von:['field.simulation.start_local_h','h'],bis:['field.simulation.end_local_h','h'],puffer:['field.simulation.buffer_factor','× h_max'],pufferart:['field.simulation.buffer_type',''],
  fft_anpassung:['field.simulation.fft_adjustment',''],kontext:['field.simulation.context_m','m'],transpiration:['field.simulation.transpiration_enabled',''],baeume_weglassen:['field.simulation.skip_incomplete_trees',''],
  winddamp:['field.simulation.winddamp',''],wind_min:['field.simulation.wind_min_ms','m/s'],wasser_t:['field.forcing.water_temperature_c','°C'],
  t_min:['field.forcing.t_min_c','°C'],h_t_min:['field.forcing.t_min_time_h','h'],t_max:['field.forcing.t_max_c','°C'],h_t_max:['field.forcing.t_max_time_h','h'],
  rh_min:['field.forcing.rh_min_pct','%'],h_rh_min:['field.forcing.rh_min_time_h','h'],rh_max:['field.forcing.rh_max_pct','%'],h_rh_max:['field.forcing.rh_max_time_h','h'],
  wind_10m:['field.forcing.wind_10m_ms','m/s'],richtung:['field.forcing.wind_direction_deg','°'],z0:['field.forcing.z0_m','m']};
 const ZUSATZHILFEN={ensemble:['ensemble',''],richtung_fest:['case_direction_deg','°'],
  hmax:['h_max_m','m'],minuten:['les_duration_min','min'],vorlauf_verfahren:['spinup_air_method',''],
  boden_tief_c:['soil_deep_temperature_c','°C'],boden_begruendung:['soil_reason','']};
 KATALOG.boden_quelle=['field.simulation.soil_source',''];   // ein Text für Hauptseite und Fallformular (creu 24.12.2026)
 // Zeichnung in der aufgeklappten Feldhilfe (creu 24.12.2026), dieselbe Zuordnung wie parameter.json „bild“
 const BILDER={modus:'rechenarten',tag:'reihe',sonne_ab:'ablauf',von:'ablauf',bis:'ablauf',puffer:'puffer',boden_quelle:'bodenstart'};
 const BODEN_TEXTE={'':'ui.case_form.soil_source.default',hostrada:'ui.case_form.soil_source.hostrada',try:'ui.case_form.soil_source.try',
  messung:'ui.case_form.soil_source.measurement',handwert:'ui.case_form.soil_source.hand_value'};
 const VORLAUF_TEXTE={'':'ui.case_form.spinup_air.default_ideal',extreme:'ui.case_form.spinup_air.extreme',wettergang:'ui.case_form.spinup_air.weather_course'};
 // Vorgabe je Antriebsart wie fallrezept.VORLAUF_VORGABE: Messreihe wettergang, Idealtag extreme
 const VORLAUF_VORGABE={reihe:['ui.case_form.spinup_air.default_series','Vorgabe für Messreihen: Wettergang angleichen'],
  ideal:['ui.case_form.spinup_air.default_ideal','Vorgabe für Idealtage: Extreme treffen']};
 const T=(key,params)=>globalThis.KCSprache?KCSprache.t(key,params):key;
 const U=(key,deutsch,params={})=>{const v=T(key,params);return v===key?deutsch.replace(/\{([a-z_]+)\}/g,(m,n)=>String(params[n]??m)):v};   // Katalogtext, ohne Katalog der deutsche Text
 function sprachwechsel(dialog,fn){const neu=()=>{if(!dialog.isConnected)return document.removeEventListener('kc-sprache',neu);fn()};document.addEventListener('kc-sprache',neu)}
 const SCHRITTE={ueberblick:['ui.case_form.step.overview','Überblick'],modell:['ui.case_form.step.model','Modell'],wetter:['ui.case_form.step.weather','Wetter'],
  rechnung:['ui.case_form.step.computation','Rechnung'],pruefen:['ui.case_form.step.review','Prüfen']};
 const WEGTEXTE={wissenschaft:['ui.case_form.path.research.title','ui.case_form.path.research.text'],unterricht:['ui.case_form.path.teaching.title','ui.case_form.path.teaching.text'],
  entdecken:['ui.case_form.path.discover.title','ui.case_form.path.discover.text']};
 const wegTitel=id=>U(WEGTEXTE[id][0],WEGE[id].titel),wegText=id=>U(WEGTEXTE[id][1],WEGE[id].text);
 const schrittTitel=s=>SCHRITTE[s.baustein]&&s.titel===SCHRITTE[s.baustein][1]?U(...SCHRITTE[s.baustein]):s.titel;   // eigene Titel des Lehrprofils bleiben
 function beschriften(controls,cfg){
  for(const [key,c] of Object.entries(controls)){
   const [basis,einheit]=KATALOG[key]||ZUSATZHILFEN[key];
   const titelKey=KATALOG[key]?basis+'.title':'ui.field_title.simulation.'+basis;
   const titel=T(titelKey);
   const name=cfg.beschriftungen[key]||titel===titelKey?c.titel:titel+(einheit?' ('+einheit+')':'');
   const kurz=KATALOG[key]?T(basis+'.short'):'';
   const lang=T(KATALOG[key]?basis+'.text':'ui.case_form.help.'+basis);
   c.hilfe.beschriften(name,kurz?[kurz,lang]:[lang],BILDER[key]);
   c.input.dataset.feldtitel=name;
  }
 }
 function feldpruefung(controls){for(const [key,[basis]] of Object.entries(KATALOG)){const i=controls[key]?.input;if(!i||i.type!=='number')continue;
  i.setCustomValidity('');if(!i.disabled&&!i.checkValidity())i.setCustomValidity(T(i.step==='1'?'validation.integer_range':'validation.number_range',
   {field:i.dataset.feldtitel||key,min:i.min===''?'−∞':i.min,max:i.max===''?'∞':i.max}))}}
 // Aufklappbare Bereiche (creu 26.12.2026): Kopfzeile wie die Ergebniskarten mit fettem Titel und kurzem Hinweis,
 // dazu die Zahl der Werte, die von der Vorgabe abweichen. Alle starten zugeklappt; auf und zu bestimmt der Nutzer.
 function bereichKopf(summary,titel,hinweis){const zahl=el('span',undefined,'ff-geaendert');titel.classList.add('ff-bereichtitel');
  summary.classList.add('ff-bereichkopf');summary.append(titel);if(hinweis){hinweis.classList.add('hint');summary.append(' ',hinweis)}summary.append(' ',zahl);
  return n=>{zahl.textContent=n?U('ui.case_form.changed_count','{count} geändert',{count:n}):''}}
 const gleicheWerte=(a,b)=>String(a===''||a===undefined?null:a)===String(b===''||b===undefined?null:b);
 function el(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
 function lokalisieren(e,key,deutsch,params={},attr=null){
  if(globalThis.KCSprache?.binden)return KCSprache.binden(e,key,deutsch,params,attr);
  if(attr)e.setAttribute(attr,U(key,deutsch,params));else e.textContent=U(key,deutsch,params);
  return e
 }
 const F=(tag,key,deutsch,params)=>lokalisieren(el(tag),'ui.case_form.'+key,deutsch,params);
 function knopf(text,fn){const b=el('button',text);b.type='button';b.onclick=fn;return b}
 function feldRahmen(input,id,titel){
  const rahmen=el('div',undefined,'ff-feld'),kopf=el('div',undefined,'ff-feldkopf');
  const label=el('label',titel),hilfe=el('div',undefined,'ff-feldhilfe');
  const info=knopf('i',()=>{
   hilfe.hidden=!hilfe.hidden;
   info.setAttribute('aria-expanded',String(!hilfe.hidden));
  });
  info.className='ibtn';input.id=id;label.htmlFor=id;hilfe.id=id+'-hilfe';hilfe.hidden=true;
  info.setAttribute('aria-controls',hilfe.id);info.setAttribute('aria-expanded','false');
  kopf.append(label,info);rahmen.append(kopf);
  return {rahmen,inhalt:hilfe,beschriften(name,texte,zeichnung){
   label.textContent=name;
   const zugang=U('ui.field_help.open','{field}: Erklärung',{field:name});
   info.setAttribute('aria-label',zugang);info.title=zugang;
   hilfe.replaceChildren(...texte.filter(Boolean).map(text=>el('p',text)));
   if(zeichnung){const im=bild(zeichnung);im.alt=U('figure.'+zeichnung+'.label_1',name);im.className='ff-feldbild';hilfe.append(im)}
  }};
 }
 // Name einer Messreihe in Auswahllisten: Tags vorn, die technische Kennung dahinter; ohne Tag wie bisher (Teil 3 A)
 function reiheName(a){return (a.tags?.length?a.tags.join(', ')+' · ':'')+a.name}
 // Tag JJJJ-MM-TT in der Sprache der Oberfläche (de 20.07.2026); anderes unverändert (creu 26.12.2026)
 function datumAnzeige(tag){const m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(String(tag||''));if(!m)return tag||'–';
  return new Intl.DateTimeFormat(globalThis.KCSprache?.sprache?.()||'de',{day:'2-digit',month:'2-digit',year:'numeric',timeZone:'UTC'})
   .format(new Date(Date.UTC(+m[1],+m[2]-1,+m[3])))}
 function bild(name){const im=el('img'),sprache=globalThis.KCSprache?.sprache?.();
  im.src='/groessen/'+name+'.svg'+(sprache&&sprache!=='de'?'?sprache='+encodeURIComponent(sprache):'');im.alt='';im.loading='lazy';return im}
 function feld(ziel,key,schema,value,gesperrt=false){const [titel,art,lo,hi,automatik]=schema;
  const input=el(art==='select'?'select':'input');input.dataset.fallfeld=key;
  const hilfe=feldRahmen(input,'ff-feld-'+key,titel),l=hilfe.rahmen;
  if(art==='select'){for(const [v,t] of Object.entries(lo)){
   const option=new Option(t,v);
   if(key==='vorlauf_verfahren')lokalisieren(option,VORLAUF_TEXTE[v],v?t:VORLAUF_VORGABE.ideal[1]);
   if(key==='boden_quelle')lokalisieren(option,BODEN_TEXTE[v],t);
   if(key==='pufferart')lokalisieren(option,{wind:'ui.simulation.buffer_type.wind',gleichmaessig:'ui.simulation.buffer_type.uniform'}[v],t);
   if(key==='fft_anpassung')lokalisieren(option,{'':'ui.simulation.fft_adjustment.default',kleiner:'ui.simulation.fft_adjustment.smaller',groesser:'ui.simulation.fft_adjustment.larger',keine:'ui.simulation.fft_adjustment.none'}[v],t);
   input.append(option)
  }input.value=value==null?'':String(value)}
  else if(art==='bool'){input.type='checkbox';input.checked=!!value}
  else if(art==='text'){input.type='text';input.maxLength=500;input.value=value??''}
  else{input.type=art==='date'?'date':'number';input.value=value??'';if(key==='puffer')input.required=true;if(key==='richtung')lokalisieren(input,'ui.forcing.calm_no_direction','Windstille',{},'placeholder');   // leer = Windstille ohne Richtung (W2)
  if(art!=='date'){input.step=art==='integer'?'1':'any';if(lo!=null)input.min=lo;if(hi!=null)input.max=hi}}
  let auto=null;if(art==='optional'){auto=el('input');auto.type='checkbox';auto.checked=value===null;const a=el('label',undefined,'ff-auto');a.append(auto,' ',F('span','auto.'+key,automatik));l.append(a);auto.disabled=gesperrt;
   auto.onchange=()=>{input.disabled=gesperrt||auto.checked;if(!auto.checked&&input.value==='')input.value=key==='sonne_ab'?'1.5':lo??'0'}}
  input.disabled=gesperrt||!!auto?.checked;l.append(input);if(gesperrt)l.append(F('small','fixed_input',"Durch das Lehrprofil oder die eingefrorene Eingabe festgelegt."));
  l.append(hilfe.inhalt);ziel.append(l);return {input,titel,hilfe,auto,setzen:v=>{if(auto){auto.checked=v===null;input.disabled=gesperrt||auto.checked}if(art==='bool')input.checked=!!v;else input.value=v??''},lesen:()=>art==='bool'?input.checked:auto?.checked?null:art==='date'?input.value:art==='text'?(input.value.trim()||null):art==='select'?(['vorlauf_verfahren','boden_quelle','fft_anpassung'].includes(key)&&input.value===''?null:input.value):['boden_tief_c','puffer','richtung'].includes(key)&&input.value===''?null:Number(input.value)};
 }
 function vorgabe(){return {titel:'Simulationsassistent',einleitung:'',schritte:Object.entries({ueberblick:'Überblick',modell:'Modell',wetter:'Wetter',rechnung:'Rechnung',pruefen:'Prüfen'}).map(([baustein,titel])=>({baustein,titel,text:'',grafik:''})),beschriftungen:{}}}
 const AKTIONEN={ansehen:'Ort auf der Karte ansehen',baum:'Baum als Maßnahme setzen',rechteck:'Fläche entsiegeln',vergleichen:'Vorhandene Ergebnisse vergleichen',planen:'Fall planen',messen:'Messung und Modell',
  // Lernpfad „Schulhof planen“ (4b-2, creu 26.12.2026)
  ist_zeigen:'Ist zeigen',plan_zeigen:'Plan zeigen',idee:'Meine Idee anlegen oder öffnen',berechnen:'Meine Idee berechnen',idee_ist:'Meine Idee mit dem Ist vergleichen',idee_plan:'Meine Idee mit dem Plan vergleichen'},lernstaende=new Map();
 const AKTIONSTEXTE={ansehen:'ui.learning.action.view',baum:'ui.learning.action.tree',rechteck:'ui.learning.action.unseal',vergleichen:'ui.learning.action.compare',planen:'ui.learning.action.plan',messen:'ui.learning.action.measure',
  ist_zeigen:'ui.learning.action.show_baseline',plan_zeigen:'ui.learning.action.show_plan',idee:'ui.learning.action.idea',berechnen:'ui.learning.action.compute_idea',idee_ist:'ui.learning.action.idea_vs_baseline',idee_plan:'ui.learning.action.idea_vs_plan'};
 const PAARAKTIONEN=['vergleichen','ist_zeigen','plan_zeigen','idee_ist','idee_plan'];
 const aktionText=id=>U(AKTIONSTEXTE[id],AKTIONEN[id]);
 function schweben(dialog,titel,inhalt){
  dialog.classList.add('ff-schwebend');const kopf=el('header',undefined,'ff-kopf'),min=knopf('',()=>{inhalt.hidden=!inhalt.hidden;kopfTexte();min.setAttribute('aria-expanded',String(!inhalt.hidden))});
  min.id='ff-minimieren';min.setAttribute('aria-expanded','true');const zu=knopf('',()=>{dialog.close();dialog.remove()});zu.id='ff-schliessen';kopf.append(titel,min,zu);dialog.append(kopf,inhalt);
  function kopfTexte(){min.textContent=inhalt.hidden?U('ui.dialog.resume','Fortsetzen'):U('ui.dialog.minimize','Verkleinern');zu.textContent=U('ui.dialog.close','Schließen')}kopfTexte();sprachwechsel(dialog,kopfTexte);
  let drag=null;kopf.onpointerdown=e=>{if(e.button!==0||e.target.closest('button'))return;const r=dialog.getBoundingClientRect();drag={x:e.clientX-r.left,y:e.clientY-r.top};kopf.setPointerCapture(e.pointerId);e.preventDefault()};
  kopf.onpointermove=e=>{if(!drag)return;dialog.style.left=Math.max(0,Math.min(innerWidth-dialog.offsetWidth,e.clientX-drag.x))+'px';dialog.style.top=Math.max(0,Math.min(innerHeight-kopf.offsetHeight,e.clientY-drag.y))+'px';dialog.style.right='auto'};
  kopf.onpointerup=kopf.onpointercancel=()=>{drag=null};document.body.append(dialog);dialog.show();return dialog;
 }
 function lernpfad(ctx,cfg){
  const lerntext=ctx.lerntext??globalThis.kcD??String;
  const lerninhalt=(ziel,wert)=>{
   if(ctx.markdown)KCLernpfade.inhaltRendern(ziel,lerntext(wert));
   else ziel.textContent=lerntext(wert);
  };
  // Schlüssel nur aus Zugang, Kurs, Projekt und Pfad (Korrektur C3, creu 26.12.2026): geänderte Kurstexte lassen
  // Notizen und Fortschritt stehen; Notizen hängen an der Schritt-id (baustein)
  const sid=ctx.werte.standort,key=JSON.stringify([ctx.profil?.login||ctx.profil?.ansicht_als||'',ctx.profil?.kennung||ctx.profil?.id,sid,ctx.kursschluessel||'']);
  let stand=lernstaende.get(key);
  // Notizen und Fortschritt in sessionStorage (4b-2 Punkt 6): nach dem Neuladen derselben Seite wieder da, nichts geht
  // an den Server; ohne ctx.sitzung wie bisher nur in der geöffneten Seite
  const ablage=ctx.sitzung?'kc_lernpfad:'+key:null;
  if(!stand&&ablage){try{const alt=JSON.parse(sessionStorage.getItem(ablage)||'null');if(alt&&typeof alt==='object')stand={schritt:0,notizen:{},fertig:{},aktionen:{},...alt}}catch(e){}}
  if(!stand)stand={schritt:0,notizen:{},fertig:{},aktionen:{}};lernstaende.set(key,stand);
  const merken=()=>{if(ablage)try{sessionStorage.setItem(ablage,JSON.stringify(stand))}catch(e){}};
  const freiwillig=new Set(ctx.freiwillig||[]);if(stand.schritt>=cfg.schritte.length)stand.schritt=0;
  // Eigene id, getrennt vom fest eingehängten Fallformular (Risiko 10, Auftrag „Ein Formular“ Teil 2, creu 25.12.2026)
  const dialog=el('dialog',undefined,'ff-dialog');dialog.id='lernpfadfenster';dialog.dataset.lernpfad='true';dialog.dataset.vorschau=String(!!ctx.vorschau);dialog.dataset.konfiguration=JSON.stringify(cfg);dialog.setAttribute('aria-labelledby','ff-lp-titel');
  const titel=el('h2',cfg.titel);titel.id='ff-lp-titel';const body=el('div',undefined,'ff-lerninhalt');
  const einleitung=el('div'),hinweisProjekt=el('small'),hinweisVorschau=el('p',undefined,'ff-vorschauhinweis');body.append(einleitung,hinweisProjekt);
  if(ctx.vorschau)body.prepend(hinweisVorschau);
  if(globalThis.KCSprache){const wahl=KCSprache.auswahl();wahl.id='ff-lp-sprache';body.prepend(wahl)}
  function rahmen(){titel.textContent=lerntext(cfg.titel);lerninhalt(einleitung,cfg.einleitung);
   hinweisProjekt.textContent=ctx.sitzung?U('ui.learning.project_note_session','Projekt: {project} · Notizen bleiben in diesem Browserfenster, auch nach dem Neuladen. Nichts davon geht an den Server. Kein automatischer Modellstart.',{project:sid})
    :U('ui.learning.project_note','Projekt: {project} · Lernnotizen bleiben in dieser geöffneten Seite erhalten. Kein automatischer Modellstart.',{project:sid});
   if(ctx.vorschau)hinweisVorschau.textContent=U('ui.learning.admin_preview','Admin-Vorschau: {profile}. Gespeicherter Lernpfad am aktuell geöffneten Ort; keine Projektfreigabe oder Nutzerzuordnung. Kartenänderungen sind in der Vorschau ausgeschaltet.',{profile:ctx.profil.kennung});
   nav.setAttribute('aria-label',U('ui.learning.steps','Lernschritte'))}
  const fortschritt=el('p');fortschritt.id='ff-fortschritt';fortschritt.setAttribute('role','status');const nav=el('nav',undefined,'ff-tabs');
  const panel=el('section'),fuss=el('div',undefined,'row');body.append(fortschritt,nav,panel,fuss);
  const hatBeleg=s=>!!lerntext(s.abschluss).trim();
  const fortschrittText=()=>{
   // freiwillige Schritte zählen nicht: ohne sie ist der Pfad vollständig (4b-2 Punkt 1)
   const auftraege=cfg.schritte.filter(s=>hatBeleg(s)&&!freiwillig.has(s.baustein));
   const fertig=auftraege.filter(s=>stand.fertig[s.baustein]).length;
   return auftraege.length?U('ui.learning.progress','{done} von {total} Aufträgen selbst geprüft',{done:fertig,total:auftraege.length})
    +(freiwillig.size&&fertig===auftraege.length?' · '+U('ui.learning.required_done','Der Pflichtteil ist fertig. „Selbst ausprobieren“ ist freiwillig.'):''):'';
  };
  function zeichnen(){
   rahmen();const s=cfg.schritte[stand.schritt];fortschritt.textContent=fortschrittText();
   nav.replaceChildren();cfg.schritte.forEach((x,i)=>{
    if(freiwillig.has(x.baustein)&&!freiwillig.has(cfg.schritte[i-1]?.baustein)){const t=el('span',U('ui.learning.optional_part','Selbst ausprobieren (freiwillig)'),'ff-freiwillig');t.id='ff-lp-freiwillig';nav.append(t)}
    const b=knopf((i+1)+' · '+lerntext(x.titel),()=>{stand.schritt=i;merken();zeichnen()});b.setAttribute('aria-current',i===stand.schritt?'step':'false');nav.append(b)});
   const auftrag=el('div'),beleg=el('div');lerninhalt(auftrag,s.text);lerninhalt(beleg,s.abschluss);
   panel.replaceChildren(el('h3',(stand.schritt+1)+' · '+lerntext(s.titel)));
   if(hatBeleg(s))panel.append(el('strong',U('ui.learning.task','Auftrag')));
   panel.append(auftrag);
   if(s.grafik){
    if(ctx.markdown){
     const img=el('img',undefined,'ff-lernbild');img.src=KCLernpfade.bildURL(s.grafik);img.alt=lerntext(s.titel);img.loading='lazy';panel.append(img);
    }else panel.append(bild(s.grafik));
   }
   const aktionen=el('div',undefined,'row'),hinweis=el('p',stand.aktionen[s.baustein]||'');hinweis.id='ff-aktionshinweis';hinweis.setAttribute('role','status');
   const auswahl={};if(s.aktionen?.some(a=>PAARAKTIONEN.includes(a))&&ctx.paarFest){
    // Einfach: „Ist“ und der Name des Plans statt Laufkennungen (Korrektur C4, creu 26.12.2026)
    if(ctx.paar)panel.append(el('small',ctx.einfach?.()&&ctx.paar.plan_titel?U('ui.learning.assigned_pair_simple','Ist · Plan: {plan}',{plan:ctx.paar.plan_titel})
     :U('ui.learning.assigned_pair','Ist: {baseline} · Maßnahme: {intervention}',{baseline:ctx.paar.basis,intervention:ctx.paar.fall})));
    else if(ctx.paarFehler)hinweis.textContent=U('ui.learning.'+ctx.paarFehler,'Das zugeordnete Laufpaar ist nicht verfügbar.');
   }else if(s.aktionen?.includes('vergleichen')){const faelle=ctx.vergleichsfaelle?.()||[];for(const [key,name,ist] of [['basis',U('ui.learning.compare_baseline','Ist-Zustand'),true],['fall',U('ui.learning.compare_measure','Vorhandene Maßnahme'),false]]){
    const select=el('select');select.id='ff-vergleich-'+key;for(const f of faelle.filter(f=>(f.szenario_name==='ist')===ist))select.append(new Option(f.szenario_name+' · '+f.fall,f.fall));
    if(!select.options.length){select.append(new Option(U('ui.learning.no_surface_case','Noch kein fertiger Oberflächenfall'),''));select.disabled=true}const lab=el('label',name+' ');lab.append(select);panel.append(lab);auswahl[key]=select}
    panel.append(el('small',U('ui.learning.compare_note','Diese Auswahl zeigt gespeicherte Fälle. Eine neu gezeichnete Idee wird dadurch nicht berechnet.')))}
   for(const id of s.aktionen||[]){
    if(['baum','rechteck'].includes(id)&&!ctx.werkzeugErlaubt?.(id))continue;
    if(['planen','berechnen'].includes(id)&&(ctx.vorschau||!ctx.fallPlanenErlaubt?.()))continue;
    if(id==='idee'&&ctx.vorschau)continue;
    const b=knopf(aktionText(id),async()=>{b.disabled=true;try{if(ctx.aktuell&&ctx.aktuell().standort!==sid)throw Error(U('ui.learning.project_changed','Das Projekt wurde gewechselt. Öffne den Assistenten für das neue Projekt; diese Notizen gehören zu {project}.',{project:sid}));
     const daten=ctx.paarFest?ctx.paar:Object.fromEntries(Object.entries(auswahl).map(([k,v])=>[k,v.value]));
     hinweis.textContent=await ctx.kartenAktion?.(id,daten)||U('ui.learning.continue_on_map','Auf der Karte weiterarbeiten; der Lernpfad bleibt geöffnet.');
    }catch(e){hinweis.textContent=e.message}finally{stand.aktionen[s.baustein]=hinweis.textContent;merken();b.disabled=false}});
    b.disabled=ctx.paarFest&&PAARAKTIONEN.includes(id)&&!ctx.paar;b.id='ff-lp-aktion-'+id;aktionen.append(lokalisieren(b,AKTIONSTEXTE[id],AKTIONEN[id]))}
   panel.append(aktionen,hinweis);
   if(hatBeleg(s))panel.append(el('strong',U('ui.learning.done_when','Weiter, wenn …')),beleg);
   const label=el('label',U('ui.learning.note','Meine Beobachtung / Begründung')+' '),notiz=el('textarea');notiz.rows=3;notiz.maxLength=4000;notiz.id='ff-lernnotiz';notiz.value=stand.notizen[s.baustein]||'';notiz.oninput=()=>{stand.notizen[s.baustein]=notiz.value;merken()};label.append(notiz);panel.append(label);
   const fertig=el('input');fertig.type='checkbox';fertig.checked=!!stand.fertig[s.baustein];fertig.id='ff-erledigt';fertig.onchange=()=>{stand.fertig[s.baustein]=fertig.checked;merken();fortschritt.textContent=fortschrittText()};
   const fl=el('label',' '+U('ui.learning.self_checked','Abschlusskriterium selbst geprüft')+' ');fl.prepend(fertig);if(hatBeleg(s))panel.append(fl);
   fuss.replaceChildren();const zurueck=knopf(U('ui.case_form.back','Zurück'),()=>{stand.schritt--;merken();zeichnen()});zurueck.disabled=stand.schritt===0;
   const weiter=knopf(U('ui.case_form.next','Weiter'),()=>{stand.schritt++;merken();zeichnen()});weiter.disabled=stand.schritt===cfg.schritte.length-1;
   const download=knopf(U('ui.learning.download','Lernnotiz herunterladen'),()=>{const aktuell=ctx.aktuell?.()||ctx.werte;
    const text=[lerntext(cfg.titel),U('ui.learning.file.project','Projekt: {project}',{project:sid}),U('ui.learning.file.selection','Aktuelle Kartenauswahl: {site} / {scenario}',{site:aktuell.standort,scenario:aktuell.szenario}),U('ui.learning.file.date','Datum: {date}',{date:new Date().toISOString()}),
     U('ui.learning.file.disclaimer','Lernnotizen und Selbsteinschätzung; kein Simulations- oder Validierungsnachweis.'),...cfg.schritte.map(s=>'\n'+lerntext(s.titel)+'\n'+U('ui.learning.file.task','Auftrag: {text}',{text:lerntext(s.text)})+'\n'+U('ui.learning.file.criterion','Abschlusskriterium: {text}',{text:lerntext(s.abschluss)})+'\n'+U('ui.learning.file.checked','Selbst geprüft: {answer}',{answer:stand.fertig[s.baustein]?U('ui.learning.file.yes','ja'):U('ui.learning.file.no','nein')})+'\n'+U('ui.learning.file.last_action','Letzte Kartenaktion: {text}',{text:stand.aktionen[s.baustein]||U('ui.learning.file.none','(keine)')})+'\n'+U('ui.learning.file.note','Notiz: {text}',{text:stand.notizen[s.baustein]||U('ui.learning.file.open','(offen)')}))].join('\n');
    const url=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'})),a=el('a');a.href=url;a.download='lernnotiz_'+sid+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});download.id='ff-lernnotiz-download';fuss.append(zurueck,weiter,download);
  }zeichnen();sprachwechsel(dialog,zeichnen);return schweben(dialog,titel,body);
 }
 function feldschema(key,s,cfg){const name=cfg.beschriftungen[key];if(!name)return s;const unit=s[0].match(/\((m\/s|°C|m|%|°|h|× Gebäudehöhe)\)$/);return [name+(unit&&!name.includes(unit[1])?' ('+unit[1]+')':''),...s.slice(1)]}
 function lernpfadOeffnen(ctx,cfg){
  const alt=document.getElementById('lernpfadfenster'),sid=ctx.werte.standort;
  const konfig=JSON.stringify([ctx.profil?.kennung||ctx.profil?.id,ctx.kursschluessel,ctx.paar,ctx.paarFehler,cfg]);
  if(alt?.dataset.lernpfad&&alt.dataset.projekt===sid&&alt.dataset.vorschau===String(!!ctx.vorschau)&&alt.dataset.konfiguration===konfig){
   alt.querySelector('#ff-minimieren')[alt.querySelector('.ff-lerninhalt').hidden?'click':'focus']();
   return alt;
  }
  alt?.remove();
  const neu=lernpfad(ctx,cfg);neu.dataset.projekt=sid;neu.dataset.konfiguration=konfig;return neu;
 }
 function rechenarten(ablauf,bearbeiten){
  const option=(wert,key,deutsch)=>lokalisieren(new Option(deutsch,wert),'ui.case_form.mode.'+key,deutsch);
  const optionen=[option('oberflaeche','surface','Oberflächenrechnung – Luft vorgeben')];
  // Stufen (Teil 4a-C, creu 25.12.2026): Einfach und Unterricht nur Oberfläche, LES nur in Forschung
  if(ablauf==='wissenschaft')optionen.push(option('les','les','LES – Luftströmung berechnen'));
  if(ablauf==='wissenschaft'&&bearbeiten)optionen.push(option('rans','rans','RANS (TKE-l, experimentell)'));
  return optionen;
 }
 function palmFelder(ziel,meta,werte,druckloeserWert){
  const box=el('details'),kopf=el('summary'),hinweis=el('p'),gruppen={},felder={},kopfTitel=el('b'),kopfHinweis=el('span');
  const kopfZahl=bereichKopf(kopf,kopfTitel,kopfHinweis);
  const quelle=el('a');quelle.href='https://docs.palm-model.com/25.10/Reference/LES_Model/Namelists/';
  quelle.target='_blank';quelle.rel='noopener';
  box.id='ff-palm-expertenmodus';box.className='ff-bereich';box.append(kopf,hinweis);ziel.append(box);
  // Zugeklappter Abschnitt (Teil 4a-C Punkt 4): beim ersten Aufklappen je Sitzung die Warnung zum Expertenmodus;
  // ohne Zustimmung bleibt er zu
  let ohneWarnung=false;
  box.addEventListener('toggle',()=>{
   if(!box.open||ohneWarnung){ohneWarnung=false;return}
   let gewarnt=false;try{gewarnt=sessionStorage.getItem('kc_palm_warnung')==='1'}catch(e){}
   if(gewarnt)return;
   const ok=typeof globalThis.confirm!=='function'||globalThis.confirm(U('ui.palm.expert_warning','Der PALM-Expertenmodus ist experimentell. Einstellungen hier können Läufe verlängern oder fehlschlagen lassen und sind nicht für den Unterricht geprüft. Trotzdem aufklappen?'));
   if(!ok){box.open=false;return}
   try{sessionStorage.setItem('kc_palm_warnung','1')}catch(e){}
  });
  for(const [key,f] of Object.entries(meta.palm_parameter||{})){
   if(!gruppen[f.gruppe]){
    // jede Parametergruppe ein eigener zugeklappter Bereich mit dem bisherigen Titel (creu 26.12.2026)
    const gruppe=el('details',undefined,'ff-bereich'),gkopf=el('summary'),titel=el('b'),text=el('span'),inhalt=el('div',undefined,'ff-felder');
    gruppe.dataset.palmGruppe=f.gruppe;const zahl=bereichKopf(gkopf,titel,text);
    gruppe.append(gkopf,inhalt);box.append(gruppe);gruppen[f.gruppe]={gruppe,titel,text,inhalt,zahl};
   }
   const standard=el('small');
   const input=el(f.typ==='choice'||f.typ==='boolean'?'select':'input');input.dataset.palmParameter=key;
   const hilfe=feldRahmen(input,'ff-palm-'+key);
   if(f.typ==='boolean'||f.typ==='choice'){
    const optionen=f.typ==='boolean'?['true','false']:f.optionen;
    for(const v of ['',...optionen])input.add(new Option(v,v));
   }else if(f.typ==='profile'){
    input.type='text';input.placeholder=meta.palm_bodentiefen_m.join(' / ')+' m';
    input.setAttribute('aria-describedby','ff-palm-profilhilfe');
   }else{
    input.type='number';input.min=f.min;input.max=f.max;input.step=f.typ==='integer'?'1':'any';
   }
   const value=werte[key];
   input.value=Array.isArray(value)?value.join(' '):value??'';
   input.addEventListener('input',()=>input.setCustomValidity(''));
   hilfe.rahmen.append(input,standard,hilfe.inhalt);gruppen[f.gruppe].inhalt.append(hilfe.rahmen);
   felder[key]={f,input,standard,hilfe};
  }
  // Drucklöser (creu 29.12.2026): nur im PALM-Expertenmodus und nur bei LES; Vorgabe automatisch (nach_prozessen)
  const dlInput=el('select');dlInput.id='ff-palm-druckloeser';const dlHilfe=feldRahmen(dlInput,'ff-palm-druckloeser');
  for(const v of ['nach_prozessen','poisfft','poisfft_sm'])dlInput.add(new Option(v,v));
  dlInput.value=druckloeserWert||'nach_prozessen';dlHilfe.rahmen.append(dlInput,dlHilfe.inhalt);box.append(dlHilfe.rahmen);
  box.append(quelle);
  hinweis.id='ff-palm-profilhilfe';
  const boolText=v=>v?U('ui.common.yes','Ja'):U('ui.common.no','Nein');
  function aktualisieren(ablauf,modell){
   box.hidden=ablauf!=='wissenschaft'||!Object.keys(felder).length;
   kopfTitel.textContent=U('ui.palm.settings_heading','PALM-Parameter im Detail');kopfHinweis.textContent=U('ui.palm.settings_hint','Experimentell, nur in Forschung.');zaehlen();
   hinweis.textContent=U('ui.palm.help','Leere Felder folgen den Vorgaben. Die erzeugten Werte stehen nach „Nur Eingaben bauen“ am Rezept. Für ein eigenes Bodenprofil gib acht Werte von der Oberfläche zur Tiefe ein, getrennt durch Leerzeichen.');
   quelle.textContent=U('ui.palm.reference','PALM-Referenz der Namelists');
   for(const [id,g] of Object.entries(gruppen)){
    g.titel.textContent=U('ui.palm.group.'+id,id);
    g.text.textContent=T('ui.palm.group_help.'+id);
   }
   const sichtbareGruppen=new Set(),zahl=new Intl.NumberFormat(globalThis.KCSprache?.sprache(),{maximumFractionDigits:5,useGrouping:false});
   for(const [key,{f,input,standard,hilfe}] of Object.entries(felder)){
    // Abstand der Ausgaben steht bei LES in den Grundeinstellungen (Auftrag „Ein Formular“ Teil 1 Punkt 5)
    const anwendbar=(!f.les||modell==='les')&&!(key==='output_interval_s'&&modell==='les');
    if(anwendbar)sichtbareGruppen.add(f.gruppe);
    input.disabled=box.hidden||!anwendbar||!meta.palm_bearbeiten;
    hilfe.rahmen.hidden=!anwendbar;
    const name=U('ui.palm.parameter.'+key,key);
    const fallabhaengig=f.standard===null||(key==='output_interval_s'&&modell!=='oberflaeche');
    const standardwert=f.standard;
    standard.textContent=fallabhaengig?U('ui.palm.derived','Fallabhängig, nach dem Bau einsehbar')
     :key==='canopy_drag'?U('ui.palm.default_canopy_drag','Vorgabe: 0,15–0,20 (eingesetzt wird 0,15)')
     :U('ui.palm.default','Vorgabe: {value}',{value:typeof standardwert==='boolean'?boolText(standardwert):standardwert});
    const grenzen=key==='canopy_drag'?U('ui.palm.range_canopy_drag','Eingabebereich > 0 bis 2')
     :Number.isFinite(f.min)&&Number.isFinite(f.max)
     ?U('ui.palm.range','Eingabebereich {min} bis {max}',{min:zahl.format(f.min),max:zahl.format(f.max)})+(f.einheit?' '+f.einheit:''):'';
    hilfe.beschriften(name+(f.einheit?' ('+f.einheit+')':''),[T('ui.palm.parameter_help.'+key),grenzen]);
    if(input.tagName==='SELECT'){
     input.options[0].textContent=U('ui.palm.use_default','Vorgabe verwenden');
     if(f.typ==='boolean'){input.options[1].textContent=boolText(true);input.options[2].textContent=boolText(false)}
    }
   }
   for(const [id,g] of Object.entries(gruppen))g.gruppe.hidden=!sichtbareGruppen.has(id);
   dlHilfe.rahmen.hidden=modell!=='les';dlInput.disabled=box.hidden||modell!=='les'||!meta.palm_bearbeiten;
   dlHilfe.beschriften(U('ui.palm.pressure_solver','Drucklöser (psolver)'),[T('ui.palm.pressure_solver_help')]);
   dlInput.options[0].textContent=U('ui.palm.pressure_solver_auto','automatisch (nach Prozesszahl)');
  }
  function lesen(){
   const werte={};
   for(const [key,{f,input}] of Object.entries(felder)){
    const wert=input.value.trim();
    if(input.disabled||!wert)continue;
    if(f.typ==='profile'){
     const liste=wert.split(/\s+/).map(v=>Number(v.replace(',','.')));
     if(liste.length!==meta.palm_bodentiefen_m.length||liste.some(v=>!Number.isFinite(v)||v<f.min||v>f.max)){
      input.setCustomValidity(U('ui.palm.profile_invalid','Gib acht Zahlen innerhalb des zulässigen Bereichs ein.'));
      throw Object.assign(Error(input.validationMessage),{feld:input});
     }
     werte[key]=liste;
    }else if(f.typ==='choice')werte[key]=wert;
    else if(f.typ==='boolean')werte[key]=wert==='true';
    else werte[key]=Number(wert);
    if(key==='canopy_drag'&&werte[key]===0){                  // PALM bricht mit PCM0004 ab
     const text=U('ui.palm.range_canopy_drag','Eingabebereich > 0 bis 2');
     input.setCustomValidity(text);throw Error(text);
    }
   }
   return werte;
  }
  // Öffnen aus einem Rezept mit PALM-Werten (Teil 4a-C Punkt 4): ohne Rückfrage, das Bearbeiten war die ausdrückliche Wahl
  // gesetzte Werte je Gruppe und im ganzen Bereich (leer = Vorgabe)
  function zaehlen(){let alle=0;for(const [id,g] of Object.entries(gruppen)){const n=Object.values(felder).filter(x=>x.f.gruppe===id&&!x.hilfe.rahmen.hidden&&x.input.value.trim()!=='').length;g.zahl(n);alle+=n}kopfZahl(alle)}
  const druckloeser=()=>dlInput.disabled?null:dlInput.value;
  return {aktualisieren,lesen,zaehlen,druckloeser,oeffnen:()=>{if(!box.open){ohneWarnung=true;box.open=true}}};
 }

 function palmEingabetabelle(gruppen){
  const ansicht=el('div');
  ansicht.append(el('p',U('ui.palm.built_help','Diese Werte dokumentieren den Fallbau. PALM kann nach dem Start weitere Einstellungen intern ableiten.')));
  const spalten=[
   U('ui.palm.table_parameter','Parameter'),U('ui.palm.table_value','Wert'),U('ui.palm.table_source','Quelle')];
  const quellen={
   namelist:['ui.palm.source.namelist','Namelist'],palm_meteo:['ui.palm.source.palm_meteo','PALM-meteo-Eingaben'],
   palm_default:['ui.palm.source.palm_default','PALM-Vorgabe'],case_build:['ui.palm.source.case_build','Fallbau'],
   inactive:['ui.palm.source.inactive','Inaktiv']};
  function wertText(wert,key){
   if(wert===null||wert===undefined)return '–';
   if(Array.isArray(wert))return wert.map(v=>wertText(v,key)).join(key==='grid_cells'?' × ':' / ');
   if(typeof wert==='boolean')return wert?U('ui.common.yes','Ja'):U('ui.common.no','Nein');
   if(typeof wert==='number')return new Intl.NumberFormat(globalThis.KCSprache?.sprache(),{maximumFractionDigits:5,useGrouping:false}).format(wert);
   return String(wert);
  }
  for(const [gruppe,werte] of Object.entries(gruppen)){
   const tabelle=el('table'),caption=el('caption',U('ui.palm.group.'+gruppe,gruppe)),kopf=el('thead'),zeile=el('tr');
   for(const spalte of spalten){const th=el('th',spalte);th.scope='col';zeile.append(th)}
   kopf.append(zeile);
   const wertezeilen=el('tbody');
   for(const [name,{wert,quelle,einheit}] of Object.entries(werte)){
    const row=el('tr'),label=el('th',U('ui.palm.parameter.'+name,name)+(einheit?' ('+einheit+')':''));
    label.scope='row';row.append(label,el('td',wertText(wert,name)),
      el('td',quellen[quelle]?U(...quellen[quelle]):quelle));wertezeilen.append(row);
   }
   tabelle.append(caption,kopf,wertezeilen);ansicht.append(tabelle);
  }
  return ansicht;
 }

 // Geänderte Eingaben des fest eingehängten Formulars nur nach Rückfrage verwerfen. Lehnt der Nutzer bei einem
 // automatischen Einhängen ab (Projektwechsel), bleibt das Formular stehen und die Frage kommt für dieses Ziel nicht
 // erneut; es speichert weiter in sein eigenes Projekt (Auftrag „Ein Formular“ Teil 2, creu 25.12.2026).
 async function verwerfenErlaubt(ctx,ziel){
  const bisher=document.getElementById('fallformular');
  if(bisher?.dataset.formular!=='true'||bisher.dataset.geaendert!=='true')return true;
  if(ctx.still&&bisher.dataset.behalten===String(ziel))return false;
  const frage=U('ui.case_form.discard_confirm','Im Fallformular für {project} gibt es ungespeicherte Eingaben. Verwerfen und neu beginnen?',{project:bisher.dataset.projekt});
  const ja=await (ctx.bestaetigen??(t=>globalThis.confirm?.(t)??true))(frage);
  if(!ja){bisher.dataset.behalten=String(ziel);bisher.dispatchEvent(new Event('kc-behalten'))}
  return !!ja;
 }
 // Fest eingehängtes Formular entfernen (Projekt ohne Recht zum Planen); mit Rückfrage bei geänderten Eingaben
 // Nacheinander (Teil 3, Wettlauf aus Teil 2, creu 25.12.2026): oeffnen und entfernen laufen nie gleichzeitig. Kommt
 // während eines Aufbaus ein weiterer Aufruf, gilt danach der letzte ausdrückliche Einstieg; ein automatisches
 // Einhängen (still) verdrängt ihn nicht. Ein überholter Aufruf baut nichts; ein fehlgeschlagener lässt keinen Rest.
 let kette=Promise.resolve(),aufrufNr=0,ausdruecklichNr=0;
 const ueberholt=(ctx,nr)=>ausdruecklichNr>nr||(!!ctx.still&&aufrufNr>nr);
 function nacheinander(ctx,fn){const nr=++aufrufNr;if(!ctx.still)ausdruecklichNr=nr;
  const p=kette.then(()=>fn(nr));kette=p.catch(()=>{});return p}
 // Nach einem Fehler: halb gebaute Formulare entfernen, die Wetterwerkzeuge zurück an ihren Platz
 function aufraeumen(ctx){for(const f of new Set([...(document.querySelectorAll?.('[id=fallformular]')??[]),document.getElementById('fallformular')]))if(f&&f.dataset.fertig!=='true')f.remove();
  const w=ctx.wetterAnhang;if(w&&!w.closest?.('#fallformular'))ctx.vorAustausch?.()}
 function entfernen(ctx={}){return nacheinander(ctx,async nr=>{if(ueberholt(ctx,nr))return false;
  const f=document.getElementById('fallformular');if(!f)return true;if(!(await verwerfenErlaubt(ctx,ctx.ziel??'')))return false;
  if(ueberholt(ctx,nr))return false;ctx.vorAustausch?.();f.remove();return true})}
 function oeffnen(ctx){
  const lerncfg=ctx.profil?.profil?.darstellung.assistent;
  if(lerncfg?.lernmodus&&ctx.lernpfad!==false&&!ctx.vorlage&&!ctx.experte)return lernpfadOeffnen(ctx,lerncfg);
  return nacheinander(ctx,nr=>ueberholt(ctx,nr)?document.getElementById('fallformular'):aufbauen(ctx,nr,lerncfg).catch(e=>{aufraeumen(ctx);throw e}));
 }
 async function aufbauen(ctx,nr,lerncfg){
  // Fest eingehängt (Auftrag „Ein Formular“ Teil 2, creu 25.12.2026): ein Formular in „Simulation planen“, ohne
  // Schließen. Gleiches Projekt und gleiche Vorlage: dasselbe Formular weiterverwenden, das Szenario der Hauptseite
  // übernehmen, Eingaben behalten. Ein anderes Projekt, eine andere Vorlage, „Neuer Fall“ oder der Pufferknopf bauen
  // neu auf; geänderte Eingaben gehen nur nach Rückfrage verloren.
  // Ausdrücklich mitgegebene Startwerte (außer dem Szenario) zählen wie eine andere Vorlage
  const startwerte=v=>{const {szenario,...rest}=v||{};return JSON.stringify(rest)};
  const bisher=document.getElementById('fallformular'),sidNeu=ctx.vorlage?ctx.vorlage.rezept.projekt.kennung:ctx.werte.standort;
  // Automatisches Einhängen zur Laufzeit erneut geprüft: eine Vorlage und ein Formular desselben Projekts bleiben
  // (ein vorher eingereihter ausdrücklicher Einstieg wird nicht verdrängt); nur das Szenario wird nachgezogen
  if(ctx.still&&bisher?.dataset.formular==='true'&&(bisher.dataset.vorlage||bisher.dataset.projekt===sidNeu)){
   if(bisher.dataset.projekt===sidNeu)bisher.dispatchEvent(new Event('kc-modellstand'));return bisher}
  if(bisher?.dataset.formular==='true'&&!ctx.neu&&ctx.pufferStufe==null&&bisher.dataset.projekt===sidNeu&&bisher.dataset.vorlage===(ctx.vorlage?.fall||'')
   &&(ctx.vorlage||bisher.dataset.werte===startwerte(ctx.werte))){
   bisher.dispatchEvent(new Event('kc-modellstand'));
   if(ctx.experte){
    bisher.querySelector('[data-ablauf=wissenschaft]')?.click();
    // ausdrücklicher Einstieg „PALM-Expertenmodus“: nur dieser Bereich öffnet, nicht durch die Stufe (creu 26.12.2026)
    const details=bisher.querySelector('#ff-palm-expertenmodus');if(details)details.open=true;
   }
   const start=ctx.startschritt||(ctx.experte?'rechnung':null);
   const ziel=start&&bisher.querySelector('#ff-tab-'+start);
   if(ziel&&!ziel.hidden)ziel.click();
   return bisher;
  }
  if(!(await verwerfenErlaubt(ctx,sidNeu)))return bisher;
  await globalThis.KCSprache?.bereitstellen().catch(()=>null);
  const meta=await ctx.api('/api/fall/formular'+(ctx.werte?.standort&&!ctx.vorlage?'?standort='+encodeURIComponent(ctx.werte.standort):''));
  // Nach dem Warten: überholt (neuerer Einstieg) oder Projekt der Hauptseite inzwischen ein anderes → nichts einhängen
  if(ueberholt(ctx,nr)||(!ctx.vorlage&&ctx.aktuell&&ctx.aktuell()?.standort!==sidNeu))return document.getElementById('fallformular');
  const alt=document.getElementById('fallformular');if(alt){ctx.vorAustausch?.();alt.remove()}
  // Kurs eines Mitglieds (Korrektur C1, creu 26.12.2026): Werte des Basislaufs, gesperrt; gerechnet wird damit
  const kb=!ctx.vorlage&&meta.kursbasis||null;
  // Als Kopie bearbeiten (creu 27.12.2026): ctx.kopie = {fall, wetter} und alle Werte des Rezepts in ctx.werte; das
  // Formular ist ein neuer Fall. Vom Profil feste Rechenwerte bleiben bei der Vorgabe, Profil und Rechte gelten wie sonst.
  const kopie=!ctx.vorlage&&ctx.kopie||null,startWerte=kopie?Object.fromEntries(Object.entries(ctx.werte).filter(([k])=>
   !(k in (meta.vorgaben||{}))||meta.veraenderbar.includes(k))):ctx.werte;
  const d=ctx.vorlage,r={...meta.vorgaben,...(d?d.rezept.rechnung:{...startWerte,...(kb?.rechnung||{})})},sid=d?d.rezept.projekt.kennung:ctx.werte.standort,cfg=(!lerncfg?.lernmodus&&lerncfg)||vorgabe();
  const dialog=el('section',undefined,'ff-dialog ff-formular ff-fest');dialog.id='fallformular';dialog.dataset.formular='true';dialog.dataset.projekt=sid;dialog.dataset.vorlage=d?.fall||'';dialog.dataset.werte=d?'':startwerte(ctx.werte);dialog.dataset.geaendert='false';dialog.setAttribute('aria-labelledby','ff-titel');
  let aenderungen=0;const geaendert=()=>{aenderungen++;dialog.dataset.geaendert='true'};   // Zähler für das Speichern (C3)
  const titel=el('h2',d?'Simulationsassistent – Rezept bearbeiten':'Simulationsassistent');titel.id='ff-titel';
  const form=el('form'),nav=el('nav',undefined,'ff-tabs');form.noValidate=true;nav.setAttribute('role','tablist');lokalisieren(nav,'ui.case_form.nav','Fall einstellen',{},'aria-label');
  // Stufe statt Kacheln, Erweitert und PALM-Häkchen (Teil 4a-C, creu 25.12.2026): ctx.stufe() ist die oben gewählte
  // Stufe (einfach, unterricht, forschung) und bestimmt den Ablauf; ohne ctx.stufe gilt ctx.ablauf
  const STUFE_ABLAUF={einfach:'entdecken',unterricht:'unterricht',forschung:'wissenschaft'};
  const stufenAblauf=()=>STUFE_ABLAUF[ctx.stufe?.()]||(ctx.experte?'wissenschaft':ctx.ablauf||'unterricht');
  const bereiche=[];   // {zahl, zaehlen}: Kopfzeilen der aufklappbaren Bereiche (creu 26.12.2026)
  const bereicheZaehlen=()=>{for(const b of bereiche)b.zahl(b.zaehlen());palmRef?.zaehlen?.()};
  // ungültiger Wert in einem zugeklappten Bereich: Reiter wählen, alle umgebenden Bereiche öffnen, Feld fokussieren
  // (creu 26.12.2026); Speichern scheitert nie ohne sichtbaren Grund
  function feldZeigen(input){const panel=input.closest('[role="tabpanel"]');if(panel&&panel.hidden)tab(panel.id.replace('ff-panel-',''));
   for(let p=input.parentElement;p&&p!==dialog;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;input.focus()}
  const panels={},tabs={},controls={},weatherControls={};let modus=stufenAblauf(),wetterDirty=false,wetterOriginal={},vorEntdecken=null;
  const expertenansicht=()=>stufenAblauf()==='wissenschaft'&&meta.palm_bearbeiten;
  // Expertenrezept: RANS oder PALM-Parameter über den Standardfall und den freien Abstand der Ausgaben hinaus; die Regel
  // rechnet der Server (standardfaelle.rezept_freigabe_noetig, als palm_freigabe am Rezept; creu 25.12.2026)
  const expertenrezept=!!d?.palm_freigabe;
  const status=el('p','', 'ff-status');status.setAttribute('role','status');
  const summary=el('div'),details=[];
  function tab(id){for(const k in panels){panels[k].hidden=k!==id;tabs[k].setAttribute('aria-selected',k===id?'true':'false');tabs[k].tabIndex=k===id?0:-1}save.hidden=id!=='pruefen';next.hidden=id==='pruefen';back.disabled=id==='ueberblick';if(id==='pruefen')pruefen()}
  const standard=vorgabe().schritte,folge=[...cfg.schritte,...standard.filter(s=>!cfg.schritte.some(x=>x.baustein===s.baustein))];
  for(const s of folge){const id=s.baustein,name=schrittTitel(s);
   const b=knopf(name,()=>tab(id));b.id='ff-tab-'+id;b.setAttribute('role','tab');b.setAttribute('aria-controls','ff-panel-'+id);b.addEventListener('keydown',e=>{const keys=Object.keys(tabs).filter(k=>!tabs[k].hidden),n=keys.indexOf(id);let x;if(e.key==='ArrowRight')x=(n+1)%keys.length;if(e.key==='ArrowLeft')x=(n+keys.length-1)%keys.length;if(e.key==='Home')x=0;if(e.key==='End')x=keys.length-1;if(x!==undefined){e.preventDefault();tab(keys[x]);tabs[keys[x]].focus()}});
   if(SCHRITTE[id]&&s.titel===SCHRITTE[id][1])lokalisieren(b,...SCHRITTE[id]);
   const p=el('section');p.id='ff-panel-'+id;p.setAttribute('role','tabpanel');p.setAttribute('aria-labelledby',b.id);panels[id]=p;tabs[id]=b;nav.append(b);
  }
  function wegBeschriften(id){
   panels.ueberblick.querySelector('[data-wegtext]').textContent=wegText(id);
   titel.textContent=id==='wissenschaft'&&expertenansicht()?U('ui.palm.title','PALM-Expertenmodus (experimentell)'):cfg.titel!=='Simulationsassistent'?cfg.titel:id==='entdecken'?U('ui.case_form.title_discover','Simulationsassistent – Entdecken'):d?U('ui.case_form.title_edit','Simulationsassistent – Rezept bearbeiten'):U('ui.case_form.title','Simulationsassistent');
   // Einfach: beim Ist „Ist berechnen“, Mitglieder rechnen das Ist selbst (creu 26.12.2026)
   save.textContent=id==='entdecken'?(dialog.querySelector('#ff-szenario')?.value==='ist'?U('ui.case_form.compute_baseline','Ist berechnen'):U('ui.case_form.compute_idea','Meine Idee berechnen')):d?U('ui.case_form.save_new','Als neues Rezept speichern'):U('ui.case_form.save','Fallrezept speichern');
   back.textContent=U('ui.case_form.back','Zurück');next.textContent=U('ui.case_form.next','Weiter');
   wl.firstChild.textContent=U('ui.case_form.choose_weather','Wetter auswählen')+' ';
   let nr=0;for(const k of Object.keys(tabs))if(!tabs[k].hidden)tabs[k].textContent=(++nr)+' · '+schrittTitel(cfg.schritte.find(s=>s.baustein===k));
  }
  function weg(id){if(id==='entdecken'&&modus!=='entdecken')vorEntdecken={modus:controls.modus.lesen(),ensemble:controls.ensemble.lesen(),minuten:controls.minuten.lesen()};
   const zurueck=id!=='entdecken'&&modus==='entdecken'?vorEntdecken:null;if(zurueck)for(const [k,v] of Object.entries(zurueck))if(k!=='modus')controls[k].setzen(v);
   modus=id;dialog.dataset.ablauf=id;ctx.ablaufSetzen?.(id);for(const k of Object.keys(tabs))tabs[k].hidden=!cfg.schritte.some(s=>s.baustein===k)||(id==='entdecken'&&['wetter','rechnung'].includes(k));
   sz.disabled=!!d;aktionen.hidden=id==='wissenschaft';wegBeschriften(id);   // Einfach: Szenario wählbar (4a-C C6)
   // Einfach (Teil 4a-C Punkt 2): Tag, Wetter, Rand und Rechenwerte sind fest und nur als kurzer Text sichtbar
   festText.hidden=id!=='entdecken';gehoert.hidden=id==='entdecken';
   if(id==='entdecken'&&kb)festText.textContent=U('ui.case_form.fixed_course','Fest eingestellt wie im Ist-Lauf: Tag {date}, {from} bis {to} Uhr, Wetter {weather}, Rand und die übrigen Rechenwerte.',
    {date:datumAnzeige(controls.tag?controls.tag.lesen():r.tag),from:r.von,to:r.bis,weather:weather.selectedOptions[0]?.textContent||'–'});
   else if(id==='entdecken')festText.textContent=U('ui.case_form.fixed_simple','Fest eingestellt: Tag {date}, Wetter {weather}, ein schmaler Rand aus Rasen und die übrigen Rechenwerte.',
    {date:datumAnzeige(controls.tag?controls.tag.lesen():r.tag),weather:weather.selectedOptions[0]?.textContent||'–'});
   const alt=zurueck?.modus||controls.modus.input.value||'oberflaeche';
   const optionen=rechenarten(id,expertenansicht());
   controls.modus.input.replaceChildren(...optionen);
   controls.modus.input.value=optionen.some(option=>option.value===alt)?alt:optionen.at(-1).value;
   if(id==='entdecken'){controls.ensemble.setzen(0);controls.minuten.setzen(null)}
   rechenartZeigen();
  }
  // Einfach (Schritt 4, creu 26.12.2026): ohne Rezeptbegriffe; „Meine Idee berechnen“ speichert und rechnet
  const gehoert=F('p','belongs_to',"Dieser Fall gehört zu {project}. Du kannst die Einstellungen prüfen und als neues Rezept speichern. Das startet keine Simulation.",{project:sid});panels.ueberblick.append(gehoert);
  const wegtext=el('p');wegtext.dataset.wegtext='';panels.ueberblick.append(wegtext);
  const festText=el('p',undefined,'hint');festText.id='ff-fest';festText.hidden=true;panels.ueberblick.append(festText);
  if(kb){const k=el('p',U('ui.case_form.course_baseline_fixed','Im Kurs rechnest du mit Tag, Wetter, Rand und Zeitfenster des Ist-Laufs deiner Lehrkraft. Darum sind diese Felder gesperrt: So bleibt deine Idee mit dem Ist vergleichbar.'),'hint');k.id='ff-kursbasis';panels.ueberblick.append(k)}
  if(cfg.einleitung)panels.ueberblick.append(el('p',cfg.einleitung));
  const aktionen=el('div',undefined,'row');
  for(const [id,[key,text]] of Object.entries({ansehen:['view','Untersuchungsgebiet ansehen'],baum:['tree','Baum pflanzen'],rechteck:['ground','Boden verändern'],vergleichen:['compare','Vergleichen']})){
   if(['baum','rechteck'].includes(id)&&!ctx.werkzeugErlaubt?.(id))continue;
   const b=knopf(text,async()=>{try{if(ctx.aktuell&&ctx.aktuell().standort!==sid)throw Error(U('ui.case_form.project_changed','Das Projekt wurde gewechselt. Öffne den Assistenten für das neue Projekt.'));await ctx.kartenAktion?.(id);const z=ctx.modellAktuell?.();if(!d&&z?.standort===sid){sz.replaceChildren(...z.szenarien.map(s=>new Option(z.szenario_titel?.[s]||s,s)));sz.value=z.szenario;modellstandZeigen()}}catch(e){status.textContent=e.message}});
   lokalisieren(b,'ui.case_form.action.'+key,text);b.id='ff-aktion-'+id;aktionen.append(b);
  }panels.ueberblick.append(aktionen);
  const vorschau=el('canvas');vorschau.width=300;vorschau.height=180;lokalisieren(vorschau,'ui.case_form.yard_preview','Vorschau des gewählten Untersuchungsgebiets',{},'aria-label');
  const vorschautext=F('p','preview_note',"Vorschau des Untersuchungsgebiets in der aktuellen Kartenauswahl.");
  if(d){panels.modell.append(bild('gebaeude'),F('p','frozen_preview',"Die Vorlage verwendet ihren eingefrorenen Modellstand. Die aktuelle Karte wird hier nicht als historische Vorschau ausgegeben."))}
  else panels.modell.append(vorschau,vorschautext);
  panels.modell.append(d?F('p','project_domain',"Projekt / Domain: {project} / {domain}",{project:sid,domain:d.rezept.projekt.domain}):F('p','project',"Projekt: {project}",{project:sid}));
  const sz=el('select');sz.id='ff-szenario';for(const name of d?[d.rezept.projekt.szenario]:ctx.modell.szenarien)sz.append(new Option(name,name));sz.value=d?d.rezept.projekt.szenario:ctx.werte.szenario;sz.disabled=!!d||modus==='entdecken';const szlabel=el('label');szlabel.append(F('span','scenario',"Szenario"),' ',sz);panels.modell.append(szlabel);
  if(kopie){panels.modell.append(F('p','copy_current_state',"Kopie von {case}: Es gilt der heutige Stand von Variante, Materialien und Messreihen, nicht der Stand beim Anlegen des Rezepts.",{case:kopie.fall}));
   // Szenario gibt es nicht mehr: Hinweis und freie Auswahl, kein Abbruch
   if(!ctx.modell.szenarien.includes(ctx.werte.szenario)){sz.value=ctx.modell.szenarien[0]??'';
    panels.modell.append(F('p','copy_scenario_missing',"Das Szenario „{scenario}“ des Rezepts gibt es nicht mehr. Bitte ein Szenario wählen.",{scenario:ctx.werte.szenario}))}}
  const modellstand=el('p',undefined,'ff-modellstand');modellstand.id='ff-modellstand';modellstand.setAttribute('role','status');
  if(!d)panels.modell.append(modellstand);
  function modellstandZeigen(){
   if(d)return;
   const karte=ctx.modellAktuell?.(),modell=karte?.standort===sid?karte:ctx.modell;
   const bestaetigt=modell.bestaetigte_kartierungen?.includes(sz.value)||
    (modell.szenario===sz.value&&!!modell.kartierung_bestaetigt);
   modellstand.hidden=!modell.opendata_import;
   modellstand.textContent=modellstand.hidden?'':sz.value==='ist'
    ?U('ui.case_form.model_import_basis','Importbasis aus offenen Geodaten')
    :bestaetigt?U('ui.case_form.model_confirmed','Bestätigter Ist-Zustand')
    :U('ui.case_form.model_scenario','Szenario ohne eigene Ist-Bestätigung');
   vorschau.hidden=vorschautext.hidden=!modell.gebaeude_hoehe||(modell.szenario??ctx.werte.szenario)!==sz.value;
   if(vorschau.hidden)return;
   const c=vorschau.getContext('2d'),ny=modell.zeilen,nx=modell.spalten;
   for(let i=0;i<ny;i++)for(let j=0;j<nx;j++){
    const h=modell.gebaeude_hoehe[i][j];
    c.fillStyle=h>0?'#697c84':modell.boden_code?.[i]?.[j]===3?'#8bb86d':'#d2d3c9';
    c.fillRect(j*300/nx,i*180/ny,Math.ceil(300/nx),Math.ceil(180/ny));
   }
  }
  // Einfach: „Ist berechnen“ beim Ist, sonst „Meine Idee berechnen“ (creu 26.12.2026); nur der Knopf
  sz.addEventListener('change',()=>{modellstandZeigen();
   if(modus==='entdecken')save.textContent=sz.value==='ist'?U('ui.case_form.compute_baseline','Ist berechnen'):U('ui.case_form.compute_idea','Meine Idee berechnen')});
  // Szenariowechsel der Hauptseite: Auswahl übernehmen, alle anderen Eingaben bleiben (Teil 2, creu 25.12.2026)
  dialog.addEventListener('kc-modellstand',()=>{const z=ctx.modellAktuell?.();
   if(!d&&z?.standort===sid&&Array.isArray(z.szenarien)){const alt=sz.value;sz.replaceChildren(...z.szenarien.map(s=>new Option(z.szenario_titel?.[s]||s,s)));sz.value=z.szenarien.includes(z.szenario)?z.szenario:alt}
   modellstandZeigen()});
  modellstandZeigen();
  panels.modell.append(d?F('p','frozen_geometry',"Die eingefrorene Geometrie dieser Vorlage bleibt erhalten. Für ein anderes Modell einen neuen Fall einstellen."):F('p','map_interventions',"Maßnahmen wie Bäume und Beläge bearbeitest du auf der Karte. Wähle oben zuerst das gewünschte Projekt."));
  const weather=el('select');weather.id='ff-wetter';
  let zuordnungFehler=false;
  const zuordnungFehlt=()=>ctx.messreihen.some(a=>'reihe:'+a.id===weather.value&&a.zuordnung_fehlt);
  function zuordnungAktualisiert(){if(zuordnungFehler&&!zuordnungFehlt()){
   status.textContent='';status.classList.remove('fehler');zuordnungFehler=false}}
  if(d)weather.append(lokalisieren(new Option('','eingefroren'),...(d.rezept.eingaben.antrieb_reihe
   ?['ui.case_form.frozen_series','Eingefrorene Messreihe']:['ui.case_form.frozen_weather','Eingefrorenes Fallwetter'])));
  // Nur die vom Profil freigegebene Art ist wählbar: Idealtage über antrieb, Messreihen über antrieb_reihe
  const idealFrei=meta.veraenderbar.includes('antrieb'),reiheFrei=meta.veraenderbar.includes('antrieb_reihe');
  function wetterListe(wahl){weather.replaceChildren();
   // Kurs (C1): nur das Wetter des Basislaufs, auch wenn die Liste der Wetter neu kommt
   if(kb){const o=new Option(kb.wetter_name||U(kb.reihe?'ui.case_form.frozen_series':'ui.case_form.frozen_weather',kb.reihe?'Eingefrorene Messreihe':'Eingefrorenes Fallwetter'),
    !kb.reihe&&ctx.antriebe.some(a=>a.name===kb.wetter_name)?kb.wetter_name:'');weather.append(o);weather.value=o.value;return}
   for(const a of ctx.antriebe){const o=new Option(a.name,a.name);o.disabled=!idealFrei&&reiheFrei;weather.append(o)}for(const a of ctx.messreihen){const o=new Option(reiheName(a),'reihe:'+a.id);o.disabled=!reiheFrei&&idealFrei;
   // Fehlende Zuordnung darf ausgewählt werden, damit der Zuordnungsdialog erreichbar ist (creu 31.12.2026).
   if(a.zuordnung_fehlt)o.textContent=reiheName(a)+' – '+U('ui.case_form.series_assignment_missing','Standort und Stationslage fehlen');weather.append(o)}
   weather.value=wahl??'';if(!weather.value||weather.selectedOptions?.[0]?.disabled)weather.value=[...weather.options].find(o=>!o.disabled)?.value??''}
  // Neuer Fall: Wetter wie vom Server vorgegeben (meta.wetter_vorgabe, Entscheidung (9)); Werte des Aufrufers nur,
  // wenn er sie ausdrücklich mitgibt
  const wv={...(meta.wetter_vorgabe||{}),...Object.fromEntries(['antrieb','antrieb_reihe'].filter(k=>ctx.werte?.[k]!==undefined).map(k=>[k,ctx.werte[k]]))};
  if(!d)wetterListe(wv.antrieb_reihe?'reihe:'+wv.antrieb_reihe:wv.antrieb);
  // Kopie: Wetter oder Reihe des Rezepts gibt es nicht mehr (ctx.werte ohne antrieb und antrieb_reihe): Hinweis, freie Wahl
  const kopieOhneWetter=kopie&&!ctx.werte.antrieb&&!ctx.werte.antrieb_reihe?F('p','copy_weather_missing',
   "Das Wetter „{weather}“ des Rezepts gibt es nicht mehr. Bitte ein Wetter wählen.",{weather:kopie.wetter||'–'}):null;
  weather.disabled=!!d||!!kb||(!meta.veraenderbar.includes('antrieb')&&!meta.veraenderbar.includes('antrieb_reihe'));
  const wl=el('label');wl.append(F('span','choose_weather',"Wetter auswählen"),' ',weather);panels.wetter.append(wl,F('p','ideal_day',"Ein Idealtag beschreibt einen vereinfachten Tagesgang. Eine Messreihe verwendet vorbereitete Messdaten."));if(kopieOhneWetter)panels.wetter.append(kopieOhneWetter);
  // Tags der Messreihe (Teil 3 A, creu 25.12.2026): vorn in der Auswahl und hier zu lesen; ändern nur die Verwaltung
  // (ctx.reiheTagsSpeichern, POST /api/admin/messreihe/tags). Beim Anlegen friert der Server sie im Fall ein.
  const tagBox=el('div',undefined,'ff-reihetags');tagBox.id='ff-reihetags';panels.wetter.append(tagBox);
  function reiheTagsZeigen(){tagBox.replaceChildren();const reihe=d?null:ctx.messreihen.find(a=>'reihe:'+a.id===weather.value);tagBox.hidden=!reihe;if(!reihe)return;
   if(reihe.tags_fehler)tagBox.append(el('p',reihe.tags_fehler.text||reihe.tags_fehler.code,'warn'));
   if(!ctx.reiheTagsSpeichern){if(reihe.tags?.length)tagBox.append(F('p','series_tags.show',"Tags der Reihe: {tags}",{tags:reihe.tags.join(', ')}));return}
   const input=el('input');input.type='text';input.maxLength=2000;input.value=(reihe.tags||[]).join(', ');
   const h=feldRahmen(input,'ff-reihe-tags'),meldung=el('p',undefined,'hint');meldung.setAttribute('aria-live','polite');
   h.beschriften(U('ui.case_form.series_tags.label','Tags der Reihe'),[U('ui.case_form.series_tags.help',"Stichwörter zur Reihe, mehrere durch Komma, je höchstens 80 Zeichen, höchstens 20. Sie stehen in der Auswahl vor dem Namen und werden beim Anlegen eines Falls eingefroren. Leer entfernt sie. Ändern darf nur die Verwaltung; die Messwerte bleiben unverändert.")]);
   const speichern=async()=>{meldung.textContent='';try{const r=await ctx.reiheTagsSpeichern(reihe.id,input.value);reihe.tags=r.tags;input.value=r.tags.join(', ');
     const o=[...weather.options].find(x=>x.value==='reihe:'+reihe.id);if(o)o.textContent=reiheName(reihe)+(reihe.zuordnung_fehlt?' – '+U('ui.case_form.series_assignment_missing','Standort und Stationslage fehlen'):'');
     meldung.textContent=U('ui.case_form.series_tags.saved','Tags gespeichert.')}catch(err){meldung.textContent=err.message}};
   input.addEventListener('keydown',ev=>{if(ev.key==='Enter'){ev.preventDefault();speichern()}});   // Enter speichert die Tags, nicht den Fall
   const b=knopf(U('ui.case_form.series_tags.save','Tags speichern'),speichern);b.id='ff-reihe-tags-speichern';
   h.rahmen.append(input,b,meldung,h.inhalt);tagBox.append(h.rahmen)}
  const wf=el('details',undefined,'ff-bereich'),ws=el('summary'),wg=el('div',undefined,'ff-felder');wf.id='ff-wetterwerte';wf.append(ws,wg);panels.wetter.append(wf);details.push(wf);
  bereiche.push({zahl:bereichKopf(ws,F('b','weather_values',"Wetterwerte ansehen / bearbeiten"),F('span','weather_values_hint','Temperatur, Feuchte und Wind des gewählten Wetters.')),
   zaehlen:()=>Object.entries(weatherControls).filter(([k,c])=>!gleicheWerte(c.lesen(),wetterOriginal[k]??null)).length});
  let nachTagwechsel=null;   // Datum durch die Wetterwahl geändert: Ortszeit, Boden und Richtung neu (Prüfbericht C6)
  function wetterZeigen(){wg.replaceChildren();for(const k in weatherControls)delete weatherControls[k];const vals=d?d.wetter:ctx.antriebe.find(a=>a.name===weather.value)?.werte;wetterOriginal={...(vals||{})};
   if(!vals){const reihe=ctx.messreihen.find(a=>'reihe:'+a.id===weather.value),datum=controls.tag?.input;
    wg.append(d?F('p','frozen_date_wind',"Die eingefrorene Messreihe bleibt unverändert. Datum und Mindestwind sind fest."):reihe?F('p','series_dates',"Messdaten: {station} · {first} bis {last}. Wähle ein Datum aus diesem Zeitraum.",{station:reihe.station||reihe.name,first:reihe.tage[0],last:reihe.tage.at(-1)}):F('p','no_series',"Keine Messreihe ausgewählt."));
    if(datum&&reihe){datum.min=reihe.tage[0];datum.max=reihe.tage[reihe.tage.length-1];if(!datum.disabled&&!reihe.tage.includes(datum.value)){datum.value=reihe.tage[reihe.tage.length-1];nachTagwechsel?.()}}return}
   if(controls.tag){controls.tag.input.removeAttribute('min');controls.tag.input.removeAttribute('max')}
   for(const [key,schema] of Object.entries(WETTER))weatherControls[key]=feld(wg,key,feldschema(key,schema,cfg),vals[key]??null,!meta.wetter_bearbeiten);
   beschriften(weatherControls,cfg);wg.oninput=()=>{wetterDirty=true};wg.onchange=()=>{wetterDirty=true};
  }weather.onchange=()=>{wetterDirty=false;wetterZeigen();reiheTagsZeigen();zuordnungAktualisiert();ctx.wetterGeaendert?.()};wetterZeigen();reiheTagsZeigen();
  // Neue Wetterliste der Hauptseite (Wetterprofil gespeichert, Reihe hochgeladen oder zugeordnet): Auswahl setzen
  dialog.addEventListener('kc-wetterliste',e=>{if(d)return;const x=e.detail||{};if(x.antriebe)ctx.antriebe=x.antriebe;if(x.messreihen)ctx.messreihen=x.messreihen;
   const alt=weather.value;wetterListe(x.wahl??alt);if(weather.value!==alt){wetterDirty=false;geaendert()}wetterZeigen();reiheTagsZeigen();zuordnungAktualisiert();ctx.wetterGeaendert?.()});
  // Werkzeuge der Hauptseite zum gewählten Wetter (Tagesgang, Kalender mit Merkern, Reihe hochladen, Zuordnung,
  // Reiheninfo, Strahlungs- und Druckhinweis, Wetterprofile): nur beim neuen Fall, im Schritt Wetter
  if(!d&&ctx.wetterAnhang)panels.wetter.append(ctx.wetterAnhang);
  const basis=el('div',undefined,'ff-felder'),extra=el('details',undefined,'ff-bereich'),exKopf=el('summary'),ex=el('div',undefined,'ff-felder');extra.id='ff-weitere';extra.append(exKopf,ex);details.push(extra);panels.rechnung.append(basis,extra);
  // gezählt werden die Felder des Bereichs mit einem anderen Wert als der Vorgabe (meta.vorgaben), auch bei einem Rezept
  const abweichend=feld=>[...feld.querySelectorAll('[data-feld]')].filter(x=>{const c=controls[x.dataset.feld];return c&&!c.hilfe.rahmen.hidden&&!gleicheWerte(c.lesen(),meta.vorgaben?.[x.dataset.feld]??null)}).length;
  bereiche.push({zahl:bereichKopf(exKopf,F('b','more_settings',"Weitere Recheneinstellungen"),F('span','more_settings_hint','Rand, Bäume, Wind, Höhe und Boden.')),zaehlen:()=>abweichend(ex)});
  const auswahl=el('fieldset'),auswahlTitel=el('legend'),auswahlText=el('p'),auswahlUmfang=el('p',undefined,'hint');
  auswahl.append(auswahlTitel);panels.rechnung.prepend(auswahl);
  // Standardfall (ADR 0006): Vorgabe auf dem vollen PALM-Katalog, setzt die Rechenart; Auswahl je Ablauf
  const fallwahl=el('select'),fallRahmen=feldRahmen(fallwahl,'ff-standardfall'),fallHinweis=el('p',undefined,'hint');
  fallRahmen.rahmen.append(fallwahl,fallHinweis,fallRahmen.inhalt);auswahl.append(fallRahmen.rahmen);
  let fallStart=(r.palm||{}).standard_case||'';
  function standardfallZeigen(){
   const faelle=meta.standardfaelle||{},alt=fallwahl.value||fallStart,modell=controls.modus.lesen();fallStart='';
   const codes=Object.keys(faelle).filter(c=>faelle[c].ablaeufe.includes(modus)&&(!faelle[c].modus||[...controls.modus.input.options].some(o=>o.value===faelle[c].modus))&&(expertenansicht()||(!faelle[c].pflicht?.length&&c!=='expert')));
   fallwahl.replaceChildren(new Option(U('ui.case_form.standard_case.none','Kein Standardfall (Einstellungen selbst wählen)'),''),...codes.map(c=>new Option(U('ui.case_form.standard_case.'+c+'.title',c),c)));
   fallwahl.value=codes.includes(alt)&&(!faelle[alt].modus||faelle[alt].modus===modell)?alt:'';
   fallwahl.disabled=!meta.veraenderbar.includes('modus');fallRahmen.rahmen.hidden=!codes.length;
   fallRahmen.beschriften(U('ui.case_form.standard_case','Standardfall'),[T('ui.case_form.standard_case.help')]);
   fallHinweis.textContent=fallwahl.value?T('ui.case_form.standard_case.'+fallwahl.value+'.text'):'';
  }
  fallwahl.addEventListener('change',()=>{const f=meta.standardfaelle?.[fallwahl.value];if(f?.modus&&controls.modus.lesen()!==f.modus)controls.modus.setzen(f.modus);rechenartZeigen()});
  // Mindestwind (DECISIONS W1): bei Messreihen sichtbare Frage unter den Grundeinstellungen; leer = Vorgabe der Rechenart
  const primary=['tag','sonne_ab','von','bis','wind_min'];for(const [key,schema] of Object.entries(FELDER)){
   const fest=!meta.veraenderbar.includes(key)||(d?.rezept.eingaben.antrieb_reihe&&['tag','wind_min'].includes(key))||!!(kb&&key in kb.rechnung);controls[key]=feld(key==='modus'?auswahl:primary.includes(key)?basis:ex,key,feldschema(key,schema,cfg),r[key],fest);
   controls[key].hilfe.rahmen.dataset.feld=key;
  }
  // Mehr als etwa acht Felder: nach Thema in einzeln aufklappbare Gruppen in der Reihenfolge von FELDER (creu 26.12.2026);
  // Titel aus vorhandenen Feldbegriffen, der Hinweis nennt die Felder
  const GRUPPEN=[['edge','Rand und Umgebung',['puffer','pufferart','kontext']],['trees','Bäume',['transpiration','baeume_weglassen']],
   ['flow','Wind, Höhe und Dauer',['winddamp','ensemble','hmax','minuten']],['soil','Vorlauf und Boden',['vorlauf_verfahren','boden_quelle','boden_tief_c','boden_begruendung']]];
  if(ex.querySelectorAll(':scope>[data-feld]').length>8)for(const [id,titel,keys] of GRUPPEN){
   const da=keys.filter(k=>controls[k]&&controls[k].hilfe.rahmen.parentElement===ex);if(!da.length)continue;
   const g=el('details',undefined,'ff-bereich ff-untergruppe'),gk=el('summary'),gi=el('div',undefined,'ff-felder');g.id='ff-gruppe-'+id;g.append(gk,gi);
   ex.insertBefore(g,controls[da[0]].hilfe.rahmen);for(const k of da)gi.append(controls[k].hilfe.rahmen);
   const hinweis=el('span');const namen=()=>{hinweis.textContent=da.map(k=>controls[k].hilfe.rahmen.querySelector('label')?.textContent||k).join(', ')};namen();sprachwechsel(g,namen);
   bereiche.push({zahl:bereichKopf(gk,F('b','group.'+id,titel),hinweis),zaehlen:()=>abweichend(gi)});
  }
  // Ortszeit (creu 24.12.2026): kein Eingabefeld; /api/ortszeit bestimmt sie wie das Anlegen aus der Zeitzone des
  // Standortpakets und dem Tag, das Formular zeigt sie an (etwa „MEZ, UTC+1“) und rechnet damit den Bodenmonat
  const abfrage=q=>Object.entries(q).map(([k,v])=>encodeURIComponent(k)+'='+encodeURIComponent(v)).join('&');
  const ortszeitHinweis=el('small',undefined,'hint');ortszeitHinweis.id='ff-ortszeit';controls.tag?.hilfe.rahmen.append(ortszeitHinweis);
  let ortszeit=null;
  async function ortszeitZeigen(){const tag=controls.tag?controls.tag.lesen():r.tag;
   try{const o=await ctx.api('/api/ortszeit?'+abfrage({standort:sid,tag}));ortszeit=o;
    ortszeitHinweis.textContent=U('ui.case_form.local_time','Ortszeit am gewählten Tag: {local_time}',{local_time:o.anzeige})
     +(o.umstellungstag?' '+U('ui.case_form.local_time_changeover','(Umstellungstag: es gilt der Versatz um 12 Uhr)'):'')}
   catch(e){ortszeit=null;ortszeitHinweis.textContent=e.message}
   bodenZeigen()}
  // Umgebung um das Untersuchungsgebiet (Prüfbericht C10, creu 25.12.2026): ab der Stufe Unterricht (CSS .ab-unterricht, Teil 4a-C),
  // Vorgabe 0; daneben die Umgebung je Seite im Paket; höchstens die schmalste Seite (speicher.kontext_pruefen);
  // ohne Umgebung im Paket gesperrt mit einem Satz
  if(controls.kontext){const k=controls.kontext,karte=ctx.modellAktuell?.(),um=(karte?.standort===sid?karte:ctx.modell)?.umgebung_m;
   k.hilfe.rahmen.classList.add('ab-unterricht');
   if(um){const info=el('small',undefined,'hint');info.id='ff-umgebung-info';k.hilfe.rahmen.append(info);
    const zahl=v=>new Intl.NumberFormat(globalThis.KCSprache?.sprache()||'de',{maximumFractionDigits:1}).format(v),max=Math.min(...['west','sued','ost','nord'].map(x=>um[x]??0));
    if(max>0){k.input.max=String(max);
     info.textContent=U('ui.case_form.context.available','Im Paket: West {west} m, Süd {sued} m, Ost {ost} m, Nord {nord} m. Höchstens {max} m.',{west:zahl(um.west),sued:zahl(um.sued),ost:zahl(um.ost),nord:zahl(um.nord),max:zahl(max)})}
    else{k.input.max='0';k.input.disabled=true;
     info.textContent=U('ui.case_form.context.none','Aus: Das Paket enthält keine Umgebung um das Untersuchungsgebiet.')}}}
  // Feste Windrichtung des Falls (Grundsatz W2, creu 24.12.2026): nur bei einem neuen Fall aus einer Reihe ohne
  // Richtung mit Rechenwind über 0; die Frage stellt /api/messreihe/richtung_bedarf (dieselbe Rechnung wie das Anlegen)
  const richtungFest=feld(basis,'richtung_fest',['Feste Windrichtung des Falls (°)','number',0,360],null,false);
  richtungFest.hilfe.rahmen.hidden=true;
  async function richtungBedarf(){const a=String(weather.value);let noetig=false;
   if(!d&&a.startsWith('reihe:')){const q={id:a.slice(6),standort:sid,tag:controls.tag.lesen(),modus:controls.modus.lesen()},w=controls.wind_min?.lesen();
    if(w!=null&&q.modus!=='les')q.wind_min=w;
    try{noetig=(await ctx.api('/api/messreihe/richtung_bedarf?'+abfrage(q))).benoetigt}catch(e){noetig=false}}
   richtungFest.hilfe.rahmen.hidden=!noetig;richtungFest.input.required=noetig;if(!noetig)richtungFest.setzen(null)}
  // Vorlauf-Luft: Text der Vorgabe nach dem gewählten Wetter (eingefroren: nach der Vorlage)
  function vorlaufVorgabeZeigen(){const o=controls.vorlauf_verfahren?.input.options[0];if(!o)return;
   const reihe=d?!!d.rezept.eingaben.antrieb_reihe:String(weather.value).startsWith('reihe:');lokalisieren(o,...VORLAUF_VORGABE[reihe?'reihe':'ideal'])}
  vorlaufVorgabeZeigen();
  // Mindestwind nur mit Messreihe und nur bei Oberflächenrechnung und RANS (DECISIONS W1, F2: LES wie gemessen);
  // Vorgabe je Rechenart aus /api/fall/formular (fallrezept.MINDESTWIND_VORGABE). Neuer Fall: ausgeblendet = null;
  // Rezept aus einer Vorlage: Wert bleibt, es entscheidet der Server
  const windVorgabe=el('small',undefined,'hint');windVorgabe.id='ff-windmin-vorgabe';controls.wind_min?.hilfe.rahmen.append(windVorgabe);
  function windminZeigen(){if(!controls.wind_min)return;
   const reihe=d?!!d.rezept.eingaben.antrieb_reihe:String(weather.value).startsWith('reihe:'),v=meta.mindestwind_vorgabe?.[controls.modus.lesen()];
   const sicht=reihe&&controls.modus.lesen()!=='les';
   controls.wind_min.hilfe.rahmen.hidden=!sicht;
   // geleert nur, wenn wind_min veränderbar ist; ein vom Unterrichtsprofil gesperrter Wert geht unverändert mit
   if(!sicht&&!d&&meta.veraenderbar.includes('wind_min'))controls.wind_min.setzen(null);
   windVorgabe.textContent=sicht&&v!=null?U('ui.display.wind_matches','Vorgabe der Rechenart: {speed} m/s',{speed:v}):''}
  windminZeigen();
  // Bodenstart: beim Idealtag automatisch (Potsdam), sonst Quelle; Handwert mit Pflicht-Begründung und Vorschlägen
  // (Potsdam-Monatsmittel 2 m des Monats des Vorlaufbeginns wie im Fallbau, vorlaufBeginn; heissler2021 Tab. B-9; glocke2025 Tab. 3)
  const bodenVorschlag=el('p',undefined,'hint');bodenVorschlag.id='ff-boden-vorschlag';controls.boden_tief_c?.hilfe.rahmen.append(bodenVorschlag);
  const bodenIdeal=el('p',undefined,'hint');bodenIdeal.id='ff-boden-idealtag';controls.boden_quelle?.hilfe.rahmen.append(bodenIdeal);
  // Vorauswahl (creu 27.12.2026): Reihe aus dem Testreferenzjahr (quelle_art TRY) „try“, aus HOSTRADA „hostrada“, eigene
  // Messreihe nach meta.boden_praeferenz wie bisher. Sie folgt dem Wetter, bis jemand die Bodenquelle selbst wählt.
  let bodenSelbst=false;
  function bodenVorauswahl(){const art=String(ctx.messreihen.find(a=>'reihe:'+a.id===weather.value)?.quelle_art||'').toUpperCase();
   return art==='TRY'?'try':art==='HOSTRADA'?'hostrada':(meta.boden_praeferenz||['hostrada'])[0]}
  function bodenZeigen(){if(!controls.boden_quelle)return;
   const reihe=d?!!d.rezept.eingaben.antrieb_reihe:String(weather.value).startsWith('reihe:'),hand=reihe&&controls.boden_quelle.lesen()==='handwert';
   controls.boden_quelle.input.disabled=!reihe||!meta.veraenderbar.includes('boden_quelle')||!!d;
   bodenIdeal.textContent=reihe?'':U('ui.case_form.soil_source.ideal_day','Idealtag: Bodenstart automatisch aus dem Potsdam-Monatsmittel in 2 m (standortfremde Ersatzparametrisierung).');
   if(!reihe)controls.boden_quelle.setzen(null);
   else if(controls.boden_quelle.lesen()===null&&!d)controls.boden_quelle.setzen(bodenVorauswahl());   // Vorauswahl nach Reihe und Präferenz
   for(const k of ['boden_tief_c','boden_begruendung'])if(controls[k]){controls[k].hilfe.rahmen.hidden=!hand;
    if(!hand)controls[k].setzen(null);else if(controls[k].lesen()===null)controls[k].setzen('')}   // Handwert: Eingabe frei, leer = Pflichtmeldung
   // Monat des Vorlaufbeginns exakt wie im Fallbau (Startzeit, UTC-Versatz, Vorlaufdauer; B4)
   const w=k=>controls[k]?controls[k].lesen():r[k],spinup=palmRef?.lesen?.().surface_spinup_h??r.palm?.surface_spinup_h??24,mitte=(ctx.modellAktuell?.()||ctx.modell)?.gebietsmitte;
   const monat=bodenMonat({tag:w('tag'),modus:w('modus'),von:w('von'),bis:w('bis'),sonne_ab:w('sonne_ab'),utc_versatz:ortszeit?.utc_versatz,vorlauf_h:spinup,breite:mitte?.breite,laenge:mitte?.laenge});
   const v=monat&&meta.boden_vorschlaege?.[String(monat)];
   bodenVorschlag.textContent=hand&&v?U('ui.case_form.soil_source.proposal','Vorschläge: Potsdam, Monatsmittel in 2 m ({month}): {potsdam} °C ({potsdam_source}); glocke2025 Tab. 3 in 2 m: {glocke}',
    {month:v.monat,potsdam:v.potsdam.wert_c,potsdam_source:v.potsdam.quelle,glocke:Object.entries(v.glocke2025.werte_c).map(([o,w])=>o+' '+w.sommer+'/'+w.winter+' °C').join('; ')+' '+U('ui.case_form.soil_source.summer_winter','(Sommer/Winter)')}):'';
  }
  let palmRef=null;
  weather.addEventListener('change',()=>{vorlaufVorgabeZeigen();windminZeigen();if(!bodenSelbst&&!d)controls.boden_quelle?.setzen(null);bodenZeigen();richtungBedarf()});controls.boden_quelle?.input.addEventListener('change',()=>{bodenSelbst=true;bodenZeigen()});
  // Tag: Ortszeit neu; Tag, Rechenart und Mindestwind: Bedarf einer festen Richtung neu (ein Listener je Ereignis)
  const nachAenderung=(k,ev)=>()=>{bodenZeigen();if(ev!=='change')return;if(k==='tag')ortszeitZeigen();if(k==='tag'||k==='modus')richtungBedarf()};
  for(const k of ['tag','modus','von','bis','sonne_ab'])for(const ev of ['change','input'])controls[k]?.input.addEventListener(ev,nachAenderung(k,ev));
  nachTagwechsel=nachAenderung('tag','change');
  // Sonnenfenster (Teil 4a A1, creu 25.12.2026): von und bis wirken dann nicht (antrieb.rechenbeginn) und sind ausgeblendet
  const fensterZeigen=()=>{const sonne=!!controls.sonne_ab&&controls.sonne_ab.lesen()!=null;for(const k of ['von','bis'])if(controls[k])controls[k].hilfe.rahmen.hidden=sonne};
  controls.sonne_ab?.auto?.addEventListener('change',fensterZeigen);controls.sonne_ab?.input.addEventListener('input',fensterZeigen);fensterZeigen();
  controls.wind_min?.input.addEventListener('change',richtungBedarf);
  bodenZeigen();ortszeitZeigen();richtungBedarf();
  const palm=palmFelder(panels.rechnung,meta,r.palm||{},r.druckloeser);palmRef=palm;panels.rechnung.addEventListener('change',bodenZeigen);
  auswahl.append(auswahlText,auswahlUmfang);
  // Pufferwahl (Auftrag „Ein Formular“ Teil 1 Punkt 1, creu 25.12.2026): nur LES, zwei Karten im Schritt Rechnung.
  // „Nach Literatur“ = pufferart wind, „Maximal verkleinert“ = pufferart gleichmaessig; Stufen und Vorgaben vom Server
  // (fallrezept.PUFFERKARTEN). Neue LES: winddamp bei beiden Karten ein, kein eigener Schalter. Rezept bearbeiten:
  // andere Werte der Vorlage (Faktor außerhalb der Stufen, winddamp aus) bleiben stehen und gehen unverändert mit.
  // Oberfläche und RANS behalten das Faktorfeld nach heutiger Regel. Risiko, Seiten, Punkte, Zellen und Dauer rechnet
  // der Server (fft_vorschau: risiko, schmalste_seite, dauer), der Browser zeigt nur an.
  const PK=meta.pufferkarten||{},KARTEN=Object.keys(PK),zahlFormat=(x,n=2)=>new Intl.NumberFormat(globalThis.KCSprache?.sprache()||'de',{maximumFractionDigits:n}).format(x);
  const lesStart=r.modus==='les';
  let karte=lesStart&&r.pufferart==='gleichmaessig'?'verkleinert':'literatur';
  const stufen=Object.fromEntries(KARTEN.map(k=>[k,PK[k].vorgabe]));
  if(lesStart&&r.puffer!=null&&KARTEN.includes(karte))stufen[karte]=r.puffer;
  if(ctx.pufferStufe!=null&&KARTEN.includes(karte))stufen[karte]=ctx.pufferStufe;   // Knopf „Mit größerem Puffer neu anlegen“
  const vorlageWert={karte:lesStart?karte:null,puffer:lesStart?r.puffer:null};          // Wert der Vorlage, auch außerhalb der Stufen
  const wdVorlage=d?!!r.winddamp:null,wdFest=!meta.veraenderbar.includes('winddamp');let wdOhneLes=controls.winddamp.lesen();
  controls.winddamp.input.addEventListener('change',()=>{if(controls.modus.lesen()!=='les')wdOhneLes=controls.winddamp.lesen()});
  // Rezeptfeld fft_unten (Punkt 4). „Rezept bearbeiten“ behält es; der Knopf „Mit größerem Puffer neu anlegen“ nicht,
  // sonst verkleinert „Weiter nach unten“ den größeren Puffer wieder (Korrektur creu 25.12.2026)
  let fftUnten=ctx.pufferStufe!=null?{}:{...(r.fft_unten||{})};
  const pw=el('fieldset',undefined,'ff-pufferwahl');pw.id='ff-pufferwahl';
  const pwTitel=el('legend'),pwText=el('p',undefined,'hint'),pwKarten=el('div',undefined,'ff-pufferkarten'),pwWind=el('p',undefined,'hint');
  pwWind.id='ff-puffer-winddamp';pw.append(pwTitel,pwText,pwKarten,pwWind);
  const kk={};
  for(const id of KARTEN){
   const box=el('div',undefined,'ff-pufferkarte');box.dataset.karte=id;box.id='ff-pufferkarte-'+id;
   // Kartenwahl und Stufe mit i-Knopf und Erklärung aus dem Katalog (feldRahmen)
   const radio=el('input');radio.type='radio';radio.name='ff-pufferkarte';radio.value=id;
   const kh=feldRahmen(radio,'ff-karte-'+id);kh.rahmen.className='ff-kartenkopf';kh.rahmen.children[0].prepend(radio);
   const titelEl={set textContent(t){kh.wahlName=t},get textContent(){return kh.wahlName||''}};
   const marke=el('span',undefined,'ff-risiko-marke');marke.hidden=true;marke.setAttribute('role','status');
   const stufe=el('select');const sh=feldRahmen(stufe,'ff-stufe-'+id);sh.rahmen.classList.add('ff-stufe');sh.rahmen.append(stufe,sh.inhalt);
   const text=el('p'),zusatz=el('p',undefined,'hint'),werte=el('div',undefined,'ff-kartenwerte');text.id='ff-kartentext-'+id;zusatz.id='ff-kartenzusatz-'+id;werte.setAttribute('aria-live','polite');
   box.append(kh.rahmen,kh.inhalt,marke,sh.rahmen,text,werte);pwKarten.append(box);
   radio.addEventListener('change',()=>{if(radio.checked){karte=id;pufferZeigen();pufferVorschauSpaeter()}});
   stufe.addEventListener('change',()=>{stufen[id]=Number(stufe.value);if(karte!==id){karte=id}pufferZeigen();pufferVorschauSpaeter()});
   kk[id]={box,radio,titelEl,kh,sh,marke,stufe,text,zusatz,werte,vorschau:null};
  }
  // „Genauer einstellen“: FFT-Anpassung, Tabelle der Alternativen und „Weiter nach unten“ je Achse (Punkt 3)
  const genauer=el('details');genauer.id='ff-puffer-genauer';const genauerKopf=el('summary'),fftBox=el('div',undefined,'hint');fftBox.id='ff-fftvorschau';fftBox.setAttribute('aria-live','polite');
  genauer.append(genauerKopf,controls.fft_anpassung.hilfe.rahmen,fftBox);pw.append(genauer);
  auswahl.after(pw);
  // Oberflächenrechnung (Teil 4a-B, creu 25.12.2026): kein Pufferfeld, schmaler Rand nach fester Regel; Erklärung hinter i
  const randBox=el('div',undefined,'ff-feld');randBox.id='ff-rand-oberflaeche';randBox.hidden=true;
  {const kopf=el('div',undefined,'ff-feldkopf'),name=F('span','edge_strip.title','Schmaler Rand, nötig für die Strahlung'),hilfe=el('div',undefined,'ff-feldhilfe');
   hilfe.id='ff-rand-oberflaeche-hilfe';hilfe.hidden=true;
   const info=knopf('i',()=>{hilfe.hidden=!hilfe.hidden;info.setAttribute('aria-expanded',String(!hilfe.hidden))});info.className='ibtn';
   info.setAttribute('aria-controls',hilfe.id);info.setAttribute('aria-expanded','false');
   const zugang=U('ui.field_help.open','{field}: Erklärung',{field:U('ui.case_form.edge_strip.title','Schmaler Rand, nötig für die Strahlung')});info.setAttribute('aria-label',zugang);info.title=zugang;
   hilfe.append(F('p','edge_strip.help_1','Die Oberflächenrechnung braucht keinen Windpuffer. Am Modellrand liegt nur ein schmaler Streifen Rasen. Er sorgt dafür, dass kein Haus am Rand steht und die Strahlung am Rand des Untersuchungsgebiets richtig gerechnet wird.'),
    F('p','edge_strip.help_2','Regel je Seite: Zwischen dem Untersuchungsgebiet und dem Modellrand liegen mindestens 10 m. Echte Umgebung zählt mit, der Rest ist Rasen, ganz außen immer mindestens 2 m.'));
   kopf.append(name,info);randBox.append(kopf,hilfe)}
  controls.puffer.hilfe.rahmen.after(randBox);
  const stufeText=(id,s)=>id==='verkleinert'?(Number(s)===1?U('ui.case_form.buffer_card.stage_uniform_one','1 Haushöhe'):U('ui.case_form.buffer_card.stage_uniform','{factor} Haushöhen',{factor:zahlFormat(s)})):U('ui.case_form.buffer_card.stage_factor','Faktor {factor}',{factor:zahlFormat(s)});
  let warLes=lesStart,faktorVorRand=null;   // Faktor vor dem Wechsel zur Oberfläche (Rand 0), für die Rückkehr
  function stufenListe(id){const s=[...PK[id].stufen];for(const w of [stufen[id],vorlageWert.karte===id?vorlageWert.puffer:null])if(w!=null&&!s.some(x=>Math.abs(x-w)<1e-9))s.push(w);return s.sort((a,b)=>a-b)}
  function pufferZeigen(){
   const les=controls.modus.lesen()==='les'&&KARTEN.length>0,art=controls.pufferart,pf=controls.puffer;   // ohne Karten vom Server: Faktorfeld
   pw.hidden=!les;art.hilfe.rahmen.hidden=true;if(!les)warLes=false;
   const ofl=controls.modus.lesen()==='oberflaeche';
   pf.hilfe.rahmen.hidden=les||ofl;randBox.hidden=!ofl;controls.winddamp.hilfe.rahmen.hidden=les||controls.modus.lesen()==='rans';
   if(!les){
    if(art.lesen()==='gleichmaessig'){art.setzen('wind');pf.setzen(String(stufen.literatur))}   // RANS: Faktor nach heutiger Regel
    controls.fft_anpassung.setzen('');fftUnten={};
    if(controls.winddamp.lesen()!==wdOhneLes&&!wdFest&&!d)controls.winddamp.setzen(wdOhneLes);
    // Oberfläche: puffer 0 ist die Kennung des schmalen Rands (fallrezept.PUFFER_RAND); RANS behält den Faktor
    if(ofl){if(pf.lesen()>=.25)faktorVorRand=pf.lesen();pf.input.min=0;pf.setzen('0')}
    else{if(!(pf.lesen()>=.25))pf.setzen(String(faktorVorRand??stufen.literatur));pf.input.min=.25}
    pf.input.max=10;pf.input.step='any';return}
   if(!KARTEN.includes(karte))karte=KARTEN[0];
   // Wechsel aus RANS: der dort eingestellte Faktor wird die Stufe der Karte „Nach Literatur“ (nicht der Rand 0)
   const vorher=pf.lesen()>=.25?pf.lesen():faktorVorRand;
   if(!warLes&&karte==='literatur'&&vorher>=.25)stufen.literatur=vorher;
   warLes=true;
   const fest=!meta.veraenderbar.includes('pufferart'),festStufe=!meta.veraenderbar.includes('puffer');
   for(const id of KARTEN){const c=kk[id],wert=stufen[id];
    c.radio.checked=id===karte;c.radio.disabled=fest;   // festes Profil: keine Karte anwählbar, auch die gewählte nicht (Teil 3 C)
    c.box.classList.toggle('ff-gewaehlt',id===karte);
    c.stufe.replaceChildren(...stufenListe(id).map(s=>{const o=new Option(stufeText(id,s),String(s));
     if(!PK[id].stufen.some(x=>Math.abs(x-s)<1e-9))o.textContent+=' '+(d?U('ui.case_form.buffer_card.from_template','(aus der Vorlage)'):U('ui.case_form.buffer_card.own_value','(eigener Wert)'));return o}));
    c.stufe.value=String(wert);c.stufe.disabled=festStufe||(fest&&id!==karte);
   }
   art.setzen(PK[karte].pufferart);pf.setzen(String(stufen[karte]));
   // winddamp: gleichmäßig immer ein (fallrezept.pufferart_pruefen); neue LES ein; Vorlage behält ihren Wert; Profilwert bleibt
   const wd=controls.winddamp;
   if(karte==='verkleinert')wd.setzen(true);else if(wdFest)wd.setzen(r.winddamp);else wd.setzen(d?wdVorlage:true);
   pufferTexte();
  }
  function pufferTexte(){if(!KARTEN.length)return;
   pwTitel.textContent=U('ui.case_form.buffer_card.heading','Rand um das Untersuchungsgebiet');
   pwText.textContent=U('ui.case_form.buffer_card.intro','Die Modelldomain ist das Untersuchungsgebiet plus ein Rand (Puffer) auf allen Seiten. Ausgewertet wird nur das Untersuchungsgebiet; den Rand braucht die Strömung, um sich einzustellen. Punkte und Zellen auf den Karten gelten für die ganze Modelldomain.');
   // aus: aus der Vorlage (Rezept bearbeiten) oder aus einem festen Profil (winddamp nicht veränderbar; Teil 4a A2)
   pwWind.textContent=controls.winddamp.lesen()?U('ui.case_form.buffer_card.winddamp_on','Startwind dämpfen: ein.')
    :wdFest&&!d?U('ui.case_form.buffer_card.winddamp_off_profile','Startwind dämpfen: aus (aus dem Profil).')
    :U('ui.case_form.buffer_card.winddamp_off_template','Startwind dämpfen: aus (aus der Vorlage).');
   genauerKopf.textContent=U('ui.case_form.buffer_card.details','Genauer einstellen');
   for(const id of KARTEN){const c=kk[id],s=stufen[id];
    c.titelEl.textContent=id==='verkleinert'?U('ui.case_form.buffer_card.reduced.title','Maximal verkleinert'):U('ui.case_form.buffer_card.literature.title','Nach Literatur');
    c.sh.beschriften(U('ui.case_form.buffer_card.stage','Stufe'),[id==='verkleinert'?U('ui.case_form.buffer_card.stage_help_uniform','Breite des Randes auf jeder Seite in Haushöhen; die Haushöhe ist die höchste Oberkante von Gebäuden und Bäumen (h_max).')
     :U('ui.case_form.buffer_card.stage_help_factor','Faktor für den Rand nach dem Wind: vorn Faktor × h_max, hinten das Doppelte, an den Seiten die Hälfte; h_max ist die höchste Oberkante von Gebäuden und Bäumen.')],id==='verkleinert'?null:'puffer');
    const erklaerung=id==='verkleinert'?U('ui.case_form.buffer_card.reduced.text','Schnell, aber mit Risiko. Um das Untersuchungsgebiet liegt nur ein schmaler Streifen. Die Rechnung ist dadurch viel kürzer. Was das bedeutet: Am äußeren Rand der Modelldomain ist der Wind fest vorgegeben. Liegt dieser Rand nah an den Häusern, kann er den Wind im Untersuchungsgebiet verfälschen, vor allem an den äußeren Gebäuden. Wie stark, ist noch nicht untersucht. Gut für: Ausprobieren und schnelle Vergleiche mit derselben Einstellung. Nicht für: Ergebnisse, die du als belastbar weitergibst. Stürzt die Rechnung ab, wähle die nächstgrößere Stufe.')
     // Faktor 5 = Luv und Lee in voller Breite der Richtlinie (Zheng et al. 2021); Seiten eigene Annahme (C5)
     :Math.abs(s-5)<1e-9?U('ui.case_form.buffer_card.literature.text_full','Hinter Gebäuden braucht der Wind am meisten Platz, bis er wieder gleichmäßig strömt. Luv und Lee folgen der LES-Richtlinie von Zheng et al. 2021; die Seiten sind eine eigene Annahme. Bei Faktor 5 haben Luv und Lee die volle Breite dieser Richtlinie.')
     :s>5?U('ui.case_form.buffer_card.literature.text_wider','Hinter Gebäuden braucht der Wind am meisten Platz, bis er wieder gleichmäßig strömt. Luv und Lee folgen der LES-Richtlinie von Zheng et al. 2021; die Seiten sind eine eigene Annahme. Bei Faktor {factor} sind Luv und Lee {percent} % so breit wie in dieser Richtlinie, also breiter.',{factor:zahlFormat(s),percent:zahlFormat(s/5*100,0)})
     :U('ui.case_form.buffer_card.literature.text','Hinter Gebäuden braucht der Wind am meisten Platz, bis er wieder gleichmäßig strömt. Luv und Lee folgen der LES-Richtlinie von Zheng et al. 2021; die Seiten sind eine eigene Annahme. Die Breite beträgt bei Faktor {factor} aus Zeitgründen {percent} % davon.',{factor:zahlFormat(s),percent:zahlFormat(s/5*100,0)});
    c.zusatz.textContent=id!=='verkleinert'?'':Math.abs(s-.5)<1e-9?U('ui.case_form.buffer_card.reduced.test_0_5','Im Kurztest war der stärkste Aufwind 7 % höher als mit 2 Haushöhen.')
     :Math.abs(s-.25)<1e-9?U('ui.case_form.buffer_card.reduced.test_0_25','Bringt gegenüber 0,5 kaum Zeit. Im Kurztest war der stärkste Aufwind rund ein Drittel zu hoch.'):'';
    c.zusatz.hidden=!c.zusatz.textContent;
    c.kh.beschriften(c.titelEl.textContent,[erklaerung,U('ui.case_form.buffer_card.choice_help','Die Karte legt fest, wie breit der Rand um das Untersuchungsgebiet ist: nach dem Wind (Nach Literatur) oder auf allen Seiten gleich (Maximal verkleinert). Eine Karte ist immer gewählt.')]);
    c.kh.inhalt.append(c.zusatz);
    c.text.textContent=id==='verkleinert'?U('ui.case_form.buffer_card.reduced.short','Ein schmaler Rand spart Rechenaufwand, kann aber die Strömung im Untersuchungsgebiet verfälschen.')
     :U('ui.case_form.buffer_card.literature.short','Der Rand folgt der Windrichtung und wird über den gewählten Faktor bemessen.');
    kartenwerte(id);
   }
  }
  const SEITE={west:['ui.simulation.fft_preview.west','Puffer West'],ost:['ui.simulation.fft_preview.east','Puffer Ost'],sued:['ui.simulation.fft_preview.south','Puffer Süd'],nord:['ui.simulation.fft_preview.north','Puffer Nord']};
  const FFT_NAME={kleiner:['ui.simulation.fft_adjustment.smaller','kleiner'],groesser:['ui.simulation.fft_adjustment.larger','größer'],keine:['ui.simulation.fft_adjustment.none','keine']};
  const fftArt=()=>controls.fft_anpassung.lesen()||'kleiner';
  // ungültige Variante (Prüfbericht C2, creu 25.12.2026): einzeln mit Grund, die anderen bleiben sichtbar
  const GRUND={puffer_unter_null:['ui.simulation.fft_preview.invalid.buffer_below_zero','der Puffer wäre auf einer Seite kleiner als null'],
   keine_fft_laenge:['ui.simulation.fft_preview.invalid.no_fft_length','es gibt keine günstige FFT-Länge'],
   ungueltig:['ui.simulation.fft_preview.invalid.other','der Fallbau würde diese Größe ablehnen']};
  const ungueltigText=g=>U('ui.simulation.fft_preview.invalid','Nicht möglich: {reason}.',{reason:U(...(GRUND[g.grund]||GRUND.ungueltig))});
  const stunden=s=>zahlFormat(s/3600,1);
  function kartenwerte(id){const c=kk[id],v=c.vorschau;
   const g=v?.fehler?null:v&&(v.gewaehlt||v.varianten.kleiner);
   c.box.classList.toggle('ff-risiko',!!g?.risiko);c.stufe.classList.toggle('ff-risiko',!!g?.risiko);c.marke.hidden=!g?.risiko;
   c.marke.textContent=g?.risiko?'⚠ '+U('ui.case_form.buffer_card.risk','Risiko')+': '+U('ui.case_form.buffer_card.risk_text','schmalste Seite {m} m, {h} Haushöhen; unter 1 Haushöhe kann der Rand den Wind verfälschen.',{m:zahlFormat(g.schmalste_seite.m,0),h:zahlFormat(g.schmalste_seite.haushoehen)}):'';
   if(!v){c.werte.textContent=U('ui.simulation.fft_preview.loading','Wird berechnet …');return}
   if(v.fehler){c.werte.textContent=v.fehler;return}
   if(g.ungueltig){c.werte.replaceChildren(el('p',U(...FFT_NAME[g.anpassung])+': '+ungueltigText(g)));return}
   const zeilen=[U('ui.case_form.buffer_card.sides','Puffer je Seite: {sides}',{sides:['west','ost','sued','nord'].map(k=>U(...SEITE[k])+' '+U('ui.simulation.fft_preview.side','{m} m, {h} h_max',{m:zahlFormat(g.seiten[k].m,0),h:zahlFormat(g.seiten[k].haushoehen)})).join(' · ')}),
    U('ui.case_form.buffer_card.domain','Modelldomain: {x} × {y} × {z} Punkte, {cells} Zellen',{x:g.punkte.x,y:g.punkte.y,z:g.punkte.z,cells:zahlFormat(g.zellen,0)}),
    g.dauer?U('ui.case_form.buffer_card.duration','Geschätzte Rechendauer für {hours} Modellstunden: {low} bis {high} h (Schätzung)',{hours:stunden(g.dauer.modell_s),low:stunden(g.dauer.von_s),high:stunden(g.dauer.bis_s)})
     :U('ui.case_form.buffer_card.no_duration','Keine Dauerschätzung (nur für 1 m Gitter)'),
    U('ui.case_form.buffer_card.fft','FFT-Anpassung: {choice}',{choice:U(...FFT_NAME[id===karte?fftArt():'kleiner'])})];
   c.werte.replaceChildren(...zeilen.map(z=>el('p',z)));
  }
  const fftLaenge=f=>`${f.laenge} = ${f.faktoren.join(' · ')}`+(f.guenstig?'':' '+U('ui.simulation.fft_preview.unfavourable','(ungünstig)'));
  const fftSchaetzung=s=>s?U('ui.simulation.fft_preview.estimate','etwa {seconds} s (Schätzung)',{seconds:zahlFormat(s.s_je_zeitschritt)}):U('ui.simulation.fft_preview.no_estimate','keine Schätzung (FFT-Zeiten fehlen)');
  function fftTabelle(){const v=kk[karte]?.vorschau;if(!v||v.fehler){fftBox.textContent=v?.fehler||'';return}
   const arten=['kleiner','groesser','keine'],zeilen=[[U('ui.simulation.fft_preview.points','Punkte x × y × z'),g=>`${g.punkte.x} × ${g.punkte.y} × ${g.punkte.z}`],
    [U('ui.simulation.fft_preview.length_x','FFT-Länge x'),g=>fftLaenge(g.fft.x)],[U('ui.simulation.fft_preview.length_y','FFT-Länge y'),g=>fftLaenge(g.fft.y)],
    ...['west','ost','sued','nord'].map(k=>[U(...SEITE[k]),g=>U('ui.simulation.fft_preview.side','{m} m, {h} h_max',{m:zahlFormat(g.seiten[k].m,0),h:zahlFormat(g.seiten[k].haushoehen)})]),
    [U('ui.simulation.fft_preview.cells','Zellen'),g=>zahlFormat(g.zellen,0)],[U('ui.simulation.fft_preview.time','Zeit je Zeitschritt'),g=>fftSchaetzung(g.schaetzung)]];
   const tab=el('table'),kopf=el('tr');kopf.append(el('td'));tab.append(kopf);
   for(const a of arten){const c=el(a===fftArt()?'th':'td',U(...FFT_NAME[a]));kopf.append(c)}
   for(const [n,[t,f]] of zeilen.entries()){const z=el('tr');
    z.append(el('td',t),...arten.map(a=>{const g=v.varianten[a];return el('td',g.ungueltig?(n?'–':ungueltigText(g)):f(g))}));tab.append(z)}
   const kern=v.varianten[fftArt()]?.kerne;
   fftBox.replaceChildren(tab,...(kern?[el('p',U('ui.simulation.fft_preview.cores','Gebiet {nx} x {ny} Punkte, {n} Kerne',kern))]:[]),el('p',U('ui.simulation.fft_preview.estimate_note','Geschätzt für PALM mit der Korrektur des Turbulenzgenerators, die jede neue LES erhält; der Generator ist dann vernachlässigbar.')));
   const warn=v.varianten[fftArt()].warnung_unter_haushoehe||[];
   if(warn.length)fftBox.append(el('p',U('ui.simulation.fft_preview.narrow','Puffer unter 1 h_max: {sides}. Die LES kann am Rand gestört werden oder abbrechen.',{sides:warn.map(k=>U(...SEITE[k])).join(', ')})));
   if(fftArt()!=='kleiner'||v.varianten.kleiner.ungueltig)return;
   for(const achse of ['x','y']){const liste=v.unten[achse];if(!liste.length)continue;
    const sel=el('select');sel.dataset.achse=achse;const h=feldRahmen(sel,'ff-fft-unten-'+achse);
    h.beschriften(U('ui.simulation.fft_preview.down','Weiter nach unten, Achse {axis}:',{axis:achse}),[T('field.simulation.fft_adjustment.short'),T('field.simulation.fft_adjustment.text')]);
    sel.append(new Option(`${v.varianten.kleiner.punkte[achse]} (${fftLaenge(v.varianten.kleiner.fft[achse])})`,'0'));
    for(const u of liste)sel.append(new Option(`${u.punkte} (${fftLaenge(u.fft)}) · ${fftSchaetzung(u.schaetzung)}`+(u.risiko?' · ⚠ '+U('ui.case_form.buffer_card.risk','Risiko'):''),String(u.schritt)));
    sel.value=String(fftUnten[achse]||0);sel.disabled=!meta.veraenderbar.includes('fft_unten');
    sel.onchange=()=>{if(+sel.value)fftUnten[achse]=+sel.value;else delete fftUnten[achse];pufferVorschau()};
    h.rahmen.append(sel,h.inhalt);fftBox.append(h.rahmen)}
  }
  // Vorschau je Karte vom Server (/api/fall/fft_vorschau) mit den Formularwerten, den PALM-Gitterwerten (dz,
  // Verfeinerung usw.) und bei einer Vorlage deren eingefrorenen Eingaben
  let pufferAnfrage=0,pufferTakt=null;
  function vorschauKoerper(id){let palmWerte={};try{palmWerte=palm.lesen()}catch(e){palmWerte={}}
   const w=lesen(),a=String(weather.value),body={...w,standort:sid,szenario:sz.value,pufferart:PK[id].pufferart,puffer:stufen[id],
    winddamp:id==='verkleinert'?true:w.winddamp,fft_anpassung:id===karte?w.fft_anpassung:null,fft_unten:id===karte?w.fft_unten:null};
   delete body.richtung_fest;
   if(d)body.fall=d.fall;else{body.antrieb=a.startsWith('reihe:')?null:a;body.antrieb_reihe=a.startsWith('reihe:')?a.slice(6):null}
   if(Object.keys(palmWerte).length)body.palm=palmWerte;
   for(const k of Object.keys(body))if(body[k]===null&&!['antrieb','antrieb_reihe'].includes(k))delete body[k];
   return body}
  async function pufferVorschau(){if(controls.modus.lesen()!=='les'||!KARTEN.length)return;const nr=++pufferAnfrage;
   for(const id of KARTEN){kk[id].vorschau=null;kartenwerte(id)}
   await Promise.all(KARTEN.map(async id=>{let v;try{v=await ctx.post('/api/fall/fft_vorschau',vorschauKoerper(id))}catch(e){v={fehler:e.message}}
    if(nr!==pufferAnfrage)return;kk[id].vorschau=v;kartenwerte(id)}));
   if(nr===pufferAnfrage)fftTabelle()}
  function pufferVorschauSpaeter(){clearTimeout(pufferTakt);pufferTakt=setTimeout(pufferVorschau,400)}
  controls.fft_anpassung.input.addEventListener('change',()=>{if(fftArt()!=='kleiner')fftUnten={};pufferVorschau()});
  function pufferartZeigen(){pufferZeigen()}
  // Abstand der Ausgaben (Teil 1 Punkt 5; ADR 0006 Punkt 4): bei LES sichtbar in den Grundeinstellungen. Ohne das
  // Recht palm_bearbeiten 60 Minuten (Vorgabe) oder 30 Minuten, mit dem Recht jeder Wert nach palm_parameter.FELDER
  // (Eingabe in Minuten). Der Server prüft (standardfaelle.eingabe_ohne_freigabe); ein Profil mit festen Rechenwerten
  // sperrt das Feld (meta.ausgabe_abstand_frei). Das Mittelungsfenster folgt dem Abstand (palm_parameter.ausgabe).
  const abstandF=meta.palm_parameter?.output_interval_s||{min:30,max:7200},abstandStart=(r.palm||{}).output_interval_s??null;
  const abstandFrei=!!meta.palm_bearbeiten,abstandWerte=meta.ausgabe_abstaende_s||[3600,1800];
  const abstand=el(abstandFrei?'input':'select'),abstandH=feldRahmen(abstand,'ff-ausgabeabstand');
  if(abstandFrei){abstand.type='number';abstand.min=String(abstandF.min/60);abstand.max=String(abstandF.max/60);abstand.step='any';
   abstand.value=abstandStart==null?'':String(abstandStart/60)}
  abstand.disabled=!meta.ausgabe_abstand_frei;
  abstandH.rahmen.append(abstand,abstandH.inhalt);basis.append(abstandH.rahmen);
  function abstandTexte(){
   const minuten=s=>U('ui.case_form.output_interval.minutes','{minutes} Minuten',{minutes:zahlFormat(s/60)});
   abstandH.beschriften(U('ui.case_form.output_interval.title','Abstand der Ausgaben'),[U('ui.case_form.output_interval.short','So oft schreibt PALM Karten, Schnitte und Mittelwerte.'),
    U('ui.case_form.output_interval.help','Vorgabe 60 Minuten. 30 Minuten zeigt den Tagesgang feiner und ergibt doppelt so viele Ausgaben. Gemittelt wird jeweils über den Abstand. Einen anderen Abstand und ein eigenes Mittelungsfenster gibt es nur im PALM-Expertenmodus.')]);
   if(abstandFrei){abstand.placeholder=U('ui.case_form.output_interval.default','60 Minuten (Vorgabe)');return}
   const wert=abstand.options.length?abstand.value:abstandStart==null?'':String(abstandStart);
   const werte=[...abstandWerte.slice(1),...(abstandStart!=null&&!abstandWerte.slice(1).includes(abstandStart)?[abstandStart]:[])];
   abstand.replaceChildren(new Option(U('ui.case_form.output_interval.default','60 Minuten (Vorgabe)'),''),...werte.map(s=>{const o=new Option(minuten(s),String(s));
    if(!abstandWerte.includes(s))o.textContent+=' '+U('ui.case_form.buffer_card.from_template','(aus der Vorlage)');return o}));
   abstand.value=wert}
  function abstandLesen(){if(abstandH.rahmen.hidden)return null;const v=abstand.value.trim();if(!v)return null;
   return abstandFrei?Math.round(Number(v.replace(',','.'))*60):Number(v)}
  function abstandZeigen(){abstandH.rahmen.hidden=controls.modus.lesen()!=='les';abstandTexte()}
  // Eingaben in den Werkzeugen der Hauptseite (eigene Formulare, etwa Merker) gehören nicht zum Fall (Teil 2)
  function eigen(e){return !(e?.target?.form&&e.target.form!==form)&&!e?.target?.closest?.('#wetterwerkzeuge')&&!e?.target?.closest?.('#ff-reihetags')}
  function rechenartZeigen(){
   const modell=controls.modus.lesen(),rans=modell==='rans';
   auswahlTitel.textContent=U('ui.palm.mode.heading','Rechenart');
   auswahlText.textContent=T('ui.palm.mode.'+({les:'les',rans:'rans'}[modell]||'surface'));
   controls.ensemble.hilfe.rahmen.hidden=rans;
   pufferartZeigen();abstandZeigen();pufferVorschauSpaeter();
   auswahlUmfang.textContent=T('ui.palm.mode.scope');auswahlUmfang.hidden=modus!=='wissenschaft';
   palm.aktualisieren(expertenansicht()?modus:null,modell);
   standardfallZeigen();windminZeigen();
  }
  controls.modus.input.addEventListener('change',rechenartZeigen);
  controls.pufferart?.input.addEventListener('change',pufferartZeigen);
  beschriften(controls,cfg);beschriften({richtung_fest:richtungFest},cfg);for(const c of Object.values(controls))c.input.addEventListener('input',()=>c.input.setCustomValidity(''));
  // Die Sprache wird im Seitenkopf gewählt; das eingebettete Formular übernimmt den Wechsel.
  if(globalThis.KCSprache){
   sprachwechsel(dialog,()=>{
    beschriften(controls,cfg);beschriften({richtung_fest:richtungFest},cfg);beschriften(weatherControls,cfg);feldpruefung(controls);feldpruefung(weatherControls);
    wegBeschriften(modus);rechenartZeigen();pufferTexte();fftTabelle();modellstandZeigen();vorlaufVorgabeZeigen();windminZeigen();bodenZeigen();
    ortszeitZeigen();   // Kürzel in der neuen Sprache (MEZ/MESZ, CET/CEST), vom Server zum Tag (creu 24.12.2026)
    if(!panels.pruefen.hidden)pruefen();
   })}
  panels.rechnung.append(F('p','sun_note',"Sonnenfenster: Die passenden Stunden zeigt der Schritt Prüfen; sie werden beim Bau genauso bestimmt."));
  // Vorschau neu bei geänderten Eingaben (Wetter, Tag, Fenster, Umgebung, PALM-Gitterwerte), nicht bei der Pufferwahl selbst
  // Jede Eingabe merkt das Formular als geändert (Rückfrage vor dem Verwerfen, Teil 2); Wetter und Tag melden sich bei
  // den Werkzeugen der Hauptseite (Kalender, Tagesgang, Reiheninfo)
  form.addEventListener('input',e=>{if(eigen(e))geaendert()});
  form.addEventListener('change',e=>{if(!eigen(e))return;geaendert();
   if(e.target===controls.tag?.input||e.target===weather)ctx.wetterGeaendert?.();
   if(!e.target?.closest?.('#ff-pufferwahl')&&controls.modus.lesen()==='les')pufferVorschauSpaeter()});
  wetterZeigen();
  const zweck=el('input');zweck.id='ff-zweck';zweck.maxLength=80;zweck.value=d?.rezept.laufkennzeichnung.zweck||ctx.zweck||'';
  const tags=el('input');tags.id='ff-tags';tags.value=(d?.rezept.laufkennzeichnung.tags||ctx.tags||[]).join(', ');
  const zl=el('label');zl.append(F('span','purpose',"Fragestellung / Zweck"),' ',zweck);const tl=el('label');tl.append(F('span','tags',"Stichwörter (Komma)"),' ',tags);panels.pruefen.append(summary,zl,tl,F('p','standard_output',"Ausgabe: Standardprofil mit den vorhandenen Karten und Schnitten. Nach dem Bau stehen Domain und Materialexporte bereit."));
  const save=el('button',d?'Als neues Rezept speichern':'Fallrezept speichern','haupt');save.type='submit';save.id='ff-speichern';save.disabled=!meta.rechnen;
  const back=knopf((globalThis.kcD??String)('Zurück'),()=>{const ids=Object.keys(tabs).filter(k=>!tabs[k].hidden),n=ids.findIndex(k=>!panels[k].hidden);tab(ids[Math.max(0,n-1)])});
  const next=knopf((globalThis.kcD??String)('Weiter'),()=>{const ids=Object.keys(tabs).filter(k=>!tabs[k].hidden),n=ids.findIndex(k=>!panels[k].hidden);tab(ids[Math.min(ids.length-1,n+1)])});
  function lesen(){
   const werte=Object.fromEntries(Object.entries(controls).map(([k,v])=>[k,v.lesen()]));
   if(werte.modus==='rans')Object.assign(werte,{ensemble:0,winddamp:false});
   if(werte.modus!=='les'){werte.pufferart='wind';werte.fft_anpassung=null}
   if(werte.pufferart==='gleichmaessig')werte.winddamp=true;
   // fft_unten (Teil 1 Punkt 4): Schritte nach unten je Achse nur mit „kleiner“; Vorgabe (leer) wird dann „kleiner“
   const unten=Object.fromEntries(Object.entries(fftUnten).filter(([,k])=>k>0));
   werte.fft_unten=werte.modus==='les'&&(werte.fft_anpassung??'kleiner')==='kleiner'&&Object.keys(unten).length?unten:null;
   if(werte.fft_unten&&werte.fft_anpassung==null)werte.fft_anpassung='kleiner';
   return werte;
  }
  // Prüfen (Teil 1 Punkt 7): beim Sonnenfenster die Stunden, die der Fallbau rechnet (/api/ortszeit mit
  // fallrezept.rechenfenster), nie die Ersatzwerte von und bis; der Browser rechnet nicht selbst
  let pruefNr=0;
  function pruefen(){const v=lesen(),nr=++pruefNr,zeit=el('p');zeit.id='ff-pruefen-zeit';
   const art=({les:'LES',rans:'RANS'}[v.modus]||U('ui.recipe.preview_surface','Oberflächenrechnung'));
   const fenster=(von,bis)=>{
    if(v.modus==='oberflaeche'){
     const dauer=palmRef?.lesen?.().surface_spinup_h??r.palm?.surface_spinup_h??24;
     return U('ui.case_form.review_surface_window','Vorlauf {hours} h bis {end} Uhr Ortszeit',{hours:zahlFormat(dauer),end:bis});
    }
    return U('ui.case_form.review_hours','{start}–{end} Uhr',{start:von,end:bis})+
     (v.sonne_ab===null?'':' ('+U('ui.case_form.review_sun','Sonne höher als {angle}°',{angle:zahlFormat(v.sonne_ab)})+')');
   };
   zeit.textContent=art+' · '+(v.sonne_ab===null?fenster(v.von,v.bis):U('ui.case_form.review_sun','Sonne höher als {angle}°',{angle:zahlFormat(v.sonne_ab)}));
   if(v.sonne_ab!==null)ctx.api('/api/ortszeit?'+abfrage({standort:sid,tag:v.tag,modus:v.modus,sonne_ab:v.sonne_ab,von:v.von,bis:v.bis,...(v.minuten?{minuten:v.minuten}:{})}))
    .then(o=>{if(nr===pruefNr&&o.rechenfenster)zeit.textContent=art+' · '+fenster(o.rechenfenster.von,o.rechenfenster.bis)}).catch(()=>{});
   const puffer=v.modus!=='les'||!KARTEN.length?null:el('p',U('ui.case_form.review_buffer','Puffer: {card}, {stage}',{card:kk[karte].titelEl.textContent,stage:stufeText(karte,stufen[karte])})
    +((kk[karte].vorschau?.gewaehlt||kk[karte].vorschau?.varianten?.kleiner)?.risiko?' · ⚠ '+U('ui.case_form.buffer_card.risk','Risiko'):''));
   // Stufe Einfach ohne „Fall“ und mit dem Namen der Idee statt ihrer Kennung (4b-1b Punkt 6, creu 26.12.2026)
   const einfach=modus==='entdecken',name=sz.selectedOptions[0]?.textContent||sz.value;
   summary.replaceChildren(einfach?F('h3','your_idea',"Deine Idee"):F('h3','your_case',"Dein Fall"),el('p',einfach?name+' · '+v.tag:sid+' / '+sz.value+' · '+v.tag),zeit,...(puffer?[puffer]:[]),
   d?F('p','review_template',"Vorlage: {case}. Geometrie und Quellen bleiben eingefroren.",{case:d.fall}):F('p','review_weather',"Wetter: {weather}",{weather:weather.selectedOptions[0]?.textContent||'–'}),
   einfach?F('p','review_save_simple',"„Meine Idee berechnen“ speichert deine Idee und startet die Rechnung."):F('p','review_save',"Beim Speichern werden die Einstellungen geprüft und als neuer Fall festgehalten."));}
  for(const s of cfg.schritte){const intro=el('div',undefined,'ff-schritttext');if(s.text)intro.append(el('p',s.text));if(s.grafik)intro.append(bild(s.grafik));panels[s.baustein].prepend(intro)}
  form.append(nav,...Object.values(panels),status,back,next,save);
  // Stufenwechsel oben (Teil 4a-C): im selben Formular den Ablauf wechseln, Eingaben bleiben stehen
  dialog.addEventListener('kc-stufe',()=>weg(stufenAblauf()));
  weg(modus);
  const start=ctx.startschritt||(ctx.experte&&modus==='wissenschaft'?'rechnung':'ueberblick');
  tab(tabs[start]&&!tabs[start].hidden?start:Object.keys(tabs).find(k=>!tabs[k].hidden));
  if(ctx.experte&&modus==='wissenschaft'&&expertenansicht())palm.oeffnen();
  // Fest in „Simulation planen“ eingehängt (Teil 2): kein Schließen, kein Verkleinern; bei einer Vorlage führt
  // „Neuer Fall“ zurück zu einem neuen Fall mit den Vorgaben des Servers
  const kopf=el('header',undefined,'ff-kopf');kopf.append(titel);
  if(d&&ctx.neuerFall){const neu=knopf('',()=>ctx.neuerFall());neu.id='ff-neuerfall';neu.type='button';kopf.append(neu);
   const neuText=()=>{neu.textContent=U('ui.case_form.new_case','Neuer Fall');neu.title=U('ui.case_form.new_case_help','Diese Vorlage verlassen und einen neuen Fall mit den Vorgaben beginnen')};neuText();sprachwechsel(dialog,neuText)}
  dialog.append(kopf,form);(ctx.ort||document.body).append(dialog);
  // Auf einen Projektwechsel hin behalten: sagen, wohin das Formular speichert
  dialog.addEventListener('kc-behalten',()=>{status.classList.remove('fehler');status.textContent=U('ui.case_form.other_project','Dieses Formular gehört zu {project}. Speichern legt den Fall dort an.',{project:sid})});
  ctx.wetterGeaendert?.();
  // Gültigkeit beim Speichern: nur Felder des Fallformulars (form.elements), nicht die Werkzeuge der Hauptseite
  form.onsubmit=async ev=>{ev.preventDefault();
   if(expertenrezept&&!expertenansicht()){
    status.textContent=U('ui.palm.enable_advanced','Wähle oben die Stufe Forschung, um dieses Rezept mit PALM-Parametern zu bearbeiten.');return;
   }
   if(!d&&zuordnungFehlt()){
    tab('wetter');zuordnungFehler=true;status.textContent=U('ui.case_form.series_assignment_required','Ordne der Messreihe zuerst Standort und Stationslage zu. Danach kannst du den Fall speichern.');status.classList.add('fehler');return}
   if(panels.pruefen.hidden){tab('pruefen');return}feldpruefung(controls);feldpruefung(weatherControls);const invalid=[...(form.elements??[])].find(x=>x.willValidate&&!x.checkValidity())??null;if(invalid){feldZeigen(invalid);invalid.reportValidity();status.textContent=invalid.validationMessage;status.classList.add('fehler');return}
   // poisfft_sm unter 4 Kernen bricht PALM ab (PAC0231): Eingabe verweigert (creu 29.12.2026; der Bau prüft ebenso)
   if(palm.druckloeser?.()==='poisfft_sm'){const n=kk[karte]?.vorschau?.varianten?.[fftArt()]?.kerne?.n;
    if(n!=null&&n<4){status.classList.add('fehler');status.textContent=U('ui.palm.pressure_solver_too_few','poisfft_sm braucht mindestens 4 Kerne, dieses Gebiet rechnet mit {n}. Automatisch oder poisfft wählen.',{n});return}}
   save.disabled=true;status.textContent=U('ui.case_form.saving','Prüfe und speichere das Fallrezept …');
   const stand=aenderungen;   // Eingaben während des Speicherns bleiben ungespeichert (Prüfbericht C3)
   try{const rechnung=lesen(),a=weather.value,body={standort:sid,szenario:sz.value,rechnung,ablauf:modus,zweck:zweck.value.trim()||null,tags:tags.value.trim()?tags.value.split(',').map(s=>s.trim()).filter(Boolean):null};
    const parameter=palm.lesen();if(fallwahl.value&&!fallwahl.disabled)parameter.standard_case=fallwahl.value;
    if(rechnung.modus==='les'){const vorher=parameter.output_interval_s??r.palm?.output_interval_s;delete parameter.output_interval_s;const a=abstandLesen();if(a!=null)parameter.output_interval_s=a;
     // Mittelungsfenster gleich dem Abstand ist kein eigener Wert (Prüfbericht C11a): folgt dem Abstand ohne Expertenmodus
     if(!expertenansicht()&&parameter.averaging_interval_s!=null&&parameter.averaging_interval_s===vorher){if(a!=null)parameter.averaging_interval_s=a;else delete parameter.averaging_interval_s}}
    if(Object.keys(parameter).length)rechnung.palm=parameter;
    const dl=palm.druckloeser?.();if(dl)rechnung.druckloeser=dl;
    if(d){body.fall=d.fall;body.sha256=d.sha256}else{body.antrieb=a.startsWith('reihe:')?null:a;body.antrieb_reihe=a.startsWith('reihe:')?a.slice(6):null}
    if(!richtungFest.hilfe.rahmen.hidden&&richtungFest.lesen()!=null)body.richtung_fest=richtungFest.lesen();
    if(wetterDirty){body.wetter={...wetterOriginal,...Object.fromEntries(Object.entries(weatherControls).map(([k,v])=>[k,v.lesen()]))};
     if(body.wetter.wasser_t==null)delete body.wetter.wasser_t}   // leer: Standort oder Jahreszeit
    const result=await ctx.post('/api/fall/formular',body);
    const einfach=await ctx.gespeichert(result,{ablauf:modus,anzeigen:t=>{status.classList.remove('fehler');status.textContent=t}});
    // Das Formular bleibt stehen (Teil 2): gleiche Eingaben, ein weiteres Speichern ergibt ein neues Rezept
    if(aenderungen===stand)dialog.dataset.geaendert='false';delete dialog.dataset.behalten;status.classList.remove('fehler');
    status.textContent=modus==='entdecken'&&typeof einfach==='string'?einfach:U('ui.case_form.saved_stays','Gespeichert als {case}. Das Formular bleibt stehen; erneutes Speichern legt ein weiteres Rezept an.',{case:result.fall});
   }catch(e){status.textContent=e.message;status.classList.add('fehler');if(e.feld){feldZeigen(e.feld);e.feld.reportValidity()}}finally{save.disabled=!meta.rechnen}
  };
  // Zahl der geänderten Werte in den Kopfzeilen bleibt beim Bearbeiten aktuell (creu 26.12.2026)
  for(const art of ['input','change'])dialog.addEventListener(art,()=>queueMicrotask(bereicheZaehlen));
  sprachwechsel(dialog,bereicheZaehlen);bereicheZaehlen();
  dialog.dataset.fertig='true';   // vollständig aufgebaut (aufraeumen entfernt nur halb gebaute)
  return dialog;
 }
 function editor(ziel,gespeichert,{simulation=false}={}){const cfg=JSON.parse(JSON.stringify(gespeichert||vorgabe())),standard=vorgabe(),felder={...FELDER,...WETTER};ziel.replaceChildren();
  const rahmen=el('fieldset'),legend=(simulation?F("legend","editor.recipe","Simulationsrezept"):F("legend","editor.custom","Eigenen Assistenten gestalten")),wahl=el('label'),eigen=el('input');eigen.type='checkbox';eigen.id='assistent-eigen';eigen.checked=!!gespeichert;wahl.append(simulation?F("span","editor.use_custom","Eigenen Simulationsassistenten verwenden"):F("span","editor.use_learning","Eigenen Lernpfad verwenden"),document.createTextNode(' '),eigen);rahmen.append(legend,wahl);
  const body=el('fieldset');body.disabled=body.hidden=!eigen.checked;eigen.onchange=()=>{body.disabled=body.hidden=!eigen.checked};
  const titel=el('input');titel.id='assistent-titel';titel.maxLength=100;titel.value=cfg.titel;const tl=el('label');tl.append(F("span","editor.window_title","Fenstertitel"),document.createTextNode(' '),titel);
  const intro=el('textarea');intro.id='assistent-einleitung';intro.rows=3;intro.maxLength=2000;intro.value=cfg.einleitung;const il=el('label');il.append(F("span","editor.introduction","Einleitung / Aufgabe"),document.createTextNode(' '),intro);
  const lernmodus=el('input');lernmodus.type='checkbox';lernmodus.id='assistent-lernmodus';lernmodus.checked=!!cfg.lernmodus;const ll=el('label');ll.append(F("span","editor.floating","Schwebender Lernpfad mit Aufträgen und Notizen (ohne Fallbau)"),document.createTextNode(' '),lernmodus);
  const liste=el('div');liste.id='assistent-schritte';body.append(tl,il);if(!simulation)body.append(ll);
  body.append(simulation?F("p","editor.recipe_forms","Wähle die sichtbaren Reiter und ihre Beschriftungen. Unterrichtsaufträge legst du unter „Lernpfade“ an."):F("p","editor.learning_forms","Überblick und Prüfen bilden den Rahmen. Texte, Abschlusskriterien und Kartenaktionen stehen im Lernpfad anstelle der Rechenformulare. Das Lehrprofil legt die Rechte fest."),liste);
  let schritte=[...cfg.schritte.filter(s=>s.baustein!=='pruefen').map(s=>({...s,aktiv:true})),...standard.schritte.filter(s=>!cfg.schritte.some(x=>x.baustein===s.baustein)).map(s=>({...s,aktiv:false})),{...cfg.schritte.find(s=>s.baustein==='pruefen'),aktiv:true}],zeilen=[];
  function merken(){for(const z of zeilen)Object.assign(z.s,{aktiv:z.an.checked,titel:z.t.value,text:z.text.value,grafik:z.g.value,abschluss:z.abschluss.value,aktionen:z.aktionen.filter(x=>x.input.checked).map(x=>x.id)})}
  function zeichnen(){liste.replaceChildren();zeilen=[];schritte.forEach((s,i)=>{
   const box=el('fieldset');box.dataset.assistentBaustein=s.baustein;box.append(lokalisieren(el('legend'),...SCHRITTE[s.baustein]));
   const an=el('input');an.type='checkbox';an.checked=s.aktiv;an.disabled=['ueberblick','pruefen'].includes(s.baustein);const al=el('label');al.append(F("span","editor.show","Anbieten"),document.createTextNode(' '),an);
   const t=el('input');t.value=s.titel;t.maxLength=100;t.dataset.assistentTitel=s.baustein;const lab=el('label');lab.append(F("span","editor.caption","Beschriftung"),document.createTextNode(' '),t);
   const text=el('textarea');text.value=s.text;text.rows=3;text.maxLength=2000;text.dataset.assistentText=s.baustein;const textlab=el('label');textlab.append(F("span","editor.explanation","Erklärung / Arbeitsauftrag"),document.createTextNode(' '),text);
   const g=el('select');g.dataset.assistentGrafik=s.baustein;for(const [v,name] of Object.entries({'':'Keine Grafik',gebaeude:'Gebäude',utci:'Gefühlte Hitze',begruenung:'Begrünung',baum:'Baum',palmbaum:'PALM-Baum',tiefe:'Bodenaufbau',oberflaeche:'Oberflächen',wind:'Wind',bilanz:'Energiebilanz',luft:'Luft',mrt:'Strahlung',vegetation:'Vegetation'}))g.append(lokalisieren(new Option(name,v),'ui.case_form.editor.graphic.'+(v||'none'),name));g.value=s.grafik;
   const gl=el('label');gl.append(F("span","editor.graphic","Vorhandene Grafik"),document.createTextNode(' '),g);const vorschau=bild(g.value||'baum');vorschau.hidden=!g.value;vorschau.style.cssText='max-width:180px;max-height:100px';g.onchange=()=>{vorschau.hidden=!g.value;if(g.value)vorschau.src='/groessen/'+g.value+'.svg'};
   const abschluss=el('textarea');abschluss.value=s.abschluss||'';abschluss.maxLength=1000;abschluss.rows=2;abschluss.dataset.assistentAbschluss=s.baustein;const abl=el('label');abl.append(F("span","editor.completion","Lernpfad: Weiter, wenn … (Abschlusskriterium)"),document.createTextNode(' '),abschluss);
   const akt=el('fieldset');akt.append(F("legend","editor.map_actions","Lernpfad: Kartenaktionen (optional)"));const aktionen=[];for(const [id,name] of Object.entries(AKTIONEN)){const input=el('input');input.type='checkbox';input.checked=!!s.aktionen?.includes(id);const l=el('label');l.append(lokalisieren(el('span'),AKTIONSTEXTE[id],name),document.createTextNode(' '),input);akt.append(l);aktionen.push({id,input})}
   const reihe=el('div',undefined,'row');for(const [delta,zeichen] of [[-1,'↑'],[1,'↓']]){const b=knopf(zeichen,()=>{merken();const j=i+delta;[schritte[i],schritte[j]]=[schritte[j],schritte[i]];zeichnen()});lokalisieren(b,delta<0?'ui.case_form.editor.move_up':'ui.case_form.editor.move_down',delta<0?'{step} nach oben':'{step} nach unten',{step:s.titel},'aria-label');b.disabled=i===0||i===schritte.length-1||i+delta===0||i+delta===schritte.length-1;reihe.append(b)}
   box.append(al,lab,textlab,gl,vorschau);if(!simulation)box.append(abl,akt);box.append(reihe);liste.append(box);zeilen.push({s,an,t,text,g,abschluss,aktionen});
  })}zeichnen();
  const labels=el('details');labels.append(F("summary","editor.field_labels","Feldbeschriftungen anpassen (optional)"));const beschriftungen={};for(const [k,s] of Object.entries(felder)){
   const input=el('input');input.maxLength=120;const titleKey=KATALOG[k]?KATALOG[k][0]+'.title':'ui.field_title.simulation.'+ZUSATZHILFEN[k][0];lokalisieren(input,titleKey,s[0],{},'placeholder');input.value=cfg.beschriftungen[k]||'';input.dataset.assistentFeld=k;const l=el('label');l.append(lokalisieren(el('span'),titleKey,s[0]),document.createTextNode(' '),input);labels.append(l);beschriftungen[k]=input;
  }body.append(labels);rahmen.append(body);ziel.append(rahmen);
  return {lesen:()=>{if(!eigen.checked)return null;merken();return {titel:titel.value.trim(),einleitung:intro.value,...(lernmodus.checked?{lernmodus:true}:{}),schritte:schritte.filter(s=>s.aktiv).map(({baustein,titel,text,grafik,abschluss,aktionen})=>({baustein,titel,text,grafik,...(lernmodus.checked?{abschluss:abschluss||'',aktionen:aktionen||[]}: {})})),beschriftungen:Object.fromEntries(Object.entries(beschriftungen).filter(([,i])=>i.value.trim()).map(([k,i])=>[k,i.value.trim()]))}}};
 }
 return {oeffnen,entfernen,lernpfadOeffnen,editor,palmEingabetabelle,reiheName,wege:WEGE,wegTitel,vorgabe,felder:{...FELDER,...WETTER},vorlaufBeginn,bodenMonat};
})();
