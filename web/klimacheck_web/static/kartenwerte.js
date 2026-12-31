/* Gemeinsame Ablesung bereits geladener Raster: keine Datenabfragen oder Interpolation. */
'use strict';
globalThis.KCKartenwerte=(()=>{
 function textKey(name,deutsch,params){
  const key='ui.map_reading.'+name,wert=globalThis.KCSprache?.t(key,params);
  return wert&&wert!==key?wert:deutsch.replace(/\{([a-z_]+)\}/g,(m,n)=>params?.[n]??m);
 }

 const zahl=v=>Number.isFinite(v)?String(v):textKey('missing',"kein Wert");
 const zeigerHinweis=()=> (globalThis.kcD??String)(aktiv?'Zeiger: Position und Wert · Rechtsklick: kopieren':'Rechtsklick: Position und Wert kopieren');
 const wert=v=>typeof v==='string'?v:zahl(v);
 function text(p){return [p.titel,p.kontext,
  Object.entries(p.position||{}).map(([k,v])=>`${k==='Ost'?textKey('east','Ost'):k==='Nord'?textKey('north','Nord'):k} = ${zahl(v)} m`).join(' · '),p.bezug,
  ...(p.werte||[]).map(w=>`${w.name}: ${wert(w.wert)}${w.wert!=null&&w.einheit?' '+w.einheit:''}`)].filter(Boolean).join('\n')}
 function raster(ev,c,ny,nx){const r=c.getBoundingClientRect();
  if(!r.width||!r.height)return null;
  const x=(ev.clientX-r.left)/r.width,y=(ev.clientY-r.top)/r.height;
  return x<0||y<0||x>=1||y>=1?null:{i:Math.floor(y*ny),j:Math.floor(x*nx)};
 }
 let aktiv=true;try{aktiv=localStorage.getItem('kc_kartenwerte')!=='aus'}catch(e){}
 function schalter(e){e.checked=aktiv;e.onchange=()=>setzen(e.checked)}
 const hauptschalter=document.getElementById?.('kartenwerte_an');if(hauptschalter)schalter(hauptschalter)
 function beschriften(){document.querySelectorAll?.('.kartenablesung').forEach(e=>e.textContent=zeigerHinweis())}
 function setzen(an){aktiv=!!an;ausblenden();document.querySelectorAll?.('[data-kartenwerte]').forEach(e=>e.checked=aktiv);
  try{localStorage.setItem('kc_kartenwerte',aktiv?'an':'aus')}catch(e){}
  beschriften();
 }
 function projiziert(p,r){if(!r||![r.x0,r.y0,r.drehung_grad,p.position?.X,p.position?.Y].every(Number.isFinite)||!Number.isInteger(r.epsg)){
   return {...p,bezug:[p.bezug,r?.hinweis||textKey('projected_missing',"Projizierter Raumbezug dieses Falls nicht verfügbar")].filter(Boolean).join(' · ')}
  }
  const t=r.drehung_grad*Math.PI/180,x=p.position.X,y=p.position.Y;
  return {...p,position:{...p.position,Ost:r.x0+x*Math.cos(t)+y*Math.sin(t),Nord:r.y0-x*Math.sin(t)+y*Math.cos(t)},
   bezug:[p.bezug,textKey('epsg','projiziert: EPSG:{code}',{code:r.epsg})].filter(Boolean).join(' · ')};
 }
 function bodenTyp(z,i,j){
  if(z.gebaeude_hoehe?.[i]?.[j]>0)return null;
  const code=z.boden_code?.[i]?.[j],definition=z.bodenparameter?.[code];
  if(!(code>0)||!definition||definition.water_type!=null)return null;
  const profil=z.bodenparameter?.[z.boden_profil_code?.[i]?.[j]];
  const boden=profil?.pavement_type!=null||profil?.vegetation_type!=null?profil:definition;
  return z.boden_typ?.[i]?.[j]||(boden.soil_type??
   (boden.pavement_type!=null||boden.vegetation_type!=null?z.unterbau_vorgabe:null));
 }
 function eingabezelle(z,i,j,{text: t,material,herkunft,gebaeudetyp,bodenart=(code)=>code}){
  if(i<0||j<0||i>=z.zeilen||j>=z.spalten)return null;
  const raster=key=>z[key]?.[i]?.[j],werte=[];
  const add=(name,wert,einheit)=>{if(Number.isFinite(wert)||(typeof wert==='string'&&wert))werte.push({name,wert,einheit})};
  const titel=key=>t(`ui.map.cell.${key}`);
  const p=projiziert({titel:z.szenario,kontext:`${titel('site')} ${z.standort}`,bezug:titel('centre'),werte,
   position:{X:(j+.5)*z.zelle_m,Y:(z.zeilen-i-.5)*z.zelle_m}},z);
  const gelaende=raster('gelaende');
  const nhn=z.gelaende_ursprung_m_nhn;
  if(Number.isFinite(gelaende)&&Number.isFinite(nhn))add(titel('terrain_nhn'),gelaende+nhn,'m');
  else add(titel('terrain'),gelaende,'m');
  const ursprung=raster('kartenherkunft')??raster('herkunft');if(ursprung!=null)add(titel('source'),herkunft(ursprung));
  const hoehe=raster('gebaeude_hoehe');
  if(hoehe>0){
   add(t('ui.page.t_gebaudehohe'),hoehe,'m');
   add(titel('building'),gebaeudetyp(raster('gebaeude_typ')||z.gebaeude_typ_vorgabe));
   for(const [feld,key] of [['wand_code','wall'],['dach_code','roof']]){
    const code=raster(feld);if(code>0)add(titel(key),z.gebaeude_materialien?.[code]??code);
   }
   for(const [feld,key] of [['gruen_eg','green_ground'],['gruen_og','green_upper'],['gruen_dach','green_roof']]){
    const anteil=raster(feld);if(anteil>0)add(titel(key),Math.round(anteil*100),'%');
   }
   const art=raster('gruen_dach_art');if(art===1||art===2)add(titel('roof_type'),titel(art===1?'intensive':'extensive'));
  }else{
   const code=raster('boden_code');
   if(code>0){
    add(t('ui.page.t_material'),material(code));
    add(titel('material_code'),code);
    const definition=z.bodenparameter?.[code]??{};
    const typ=bodenTyp(z,i,j);
    if(typ>0)add(titel('soil_type'),bodenart(typ));
    for(const [key,einheit] of Object.entries({vegetation_type:'',pavement_type:'',water_type:'',
      albedo:'',emissivity:'',z0:'m',lai:'m²/m²',herkunft:''}))add(titel(key),definition[key],einheit);
   }
  }
  const unterkante=raster('schattendach_unterkante');
  if(unterkante>0){
   add(t('ui.shade_roof.base'),unterkante,'m');
   const code=raster('schattendach_code');
   add(titel('roof'),code>0?(z.gebaeude_materialien?.[code]??code):t('ui.shade_roof.default'));
  }
  const typ=['','tree','hedge','stand'][raster('veg_typ')];
  if(typ){add(t('ui.map.vegetation'),titel(typ));add(titel('vegetation_height'),raster('veg_hoehe'),'m');}
  for(const [feld,einheit] of Object.entries({veg_lad:'m²/m³',veg_lai:'m²/m²',kronen_lai:'m²/m²',kronen_bai:'m²/m²'})){
   const wert=raster(feld);if(wert>0)add(titel(feld),wert,einheit);
  }
  const {Ost,Nord}=p.position;
  // A5 (creu 28.12.2026): mit gerechneter Laubmaske nur Zellen mit Laub (beschnittene Krone); eingegebene Maße
  // bleiben, daneben gerechnete Oberkante und Kronenunterkante (nur Anzeige); Dachbaum mit Hinweis
  const laubHier=!z.laub||!!z.laub[i]?.[j];
  const inKrone=(x,y,r)=>laubHier&&r>0&&Math.hypot(x-Ost,y-Nord)<=r;
  const gerechnet=g=>g&&Number.isFinite(g.oberkante_gerechnet_m)?textKey('tree_computed',"gerechnet: Oberkante {top} m, Kronenunterkante {base} m",
   {top:g.oberkante_gerechnet_m,base:g.kronenunterkante_gerechnet_m}):null;
  const dach=b=>b.auf_dach?textKey('roof_tree',"Dachbaum: Höhe ab Dachoberkante; Tragfähigkeit und Windsicherung sind nicht geprüft."):null;
  for(const b of z.baeume??[]){
   if(inKrone(b.x,b.y,b.kronenradius))add(titel('crown'),[b.herkunft,b.hoehe!=null?`${b.hoehe} m`:null,gerechnet(b.gerechnet),dach(b)].filter(Boolean).join(' · '));
  }
  for(const b of z.pflanzen??[]){
   const w=b.werte;if(!w||!inKrone(b.x,b.y,w.kronendurchmesser/2))continue;
   add(titel('crown'),[b.gattung,`${w.hoehe} m`, `LAI ${w.lai} m²/m²`,gerechnet(b.gerechnet),dach(b)].filter(Boolean).join(' · '));
  }
  return p;
 }
 let box=null,marke=null;
 function elemente(){if(box)return;box=document.createElement('div');box.id='kartenwert-tooltip';box.hidden=true;box.setAttribute('role','tooltip');document.body.appendChild(box);
  marke=document.createElement('div');marke.id='kartenwert-marke';marke.hidden=true;marke.setAttribute('aria-hidden','true');document.body.appendChild(marke)}
 function ausblenden(){if(box)box.hidden=true;if(marke)marke.hidden=true}
 async function kopieren(inhalt){
  if(navigator.clipboard?.writeText){try{await navigator.clipboard.writeText(inhalt);return}catch(e){/* LAN ohne Clipboardfreigabe: lokale Browserfunktion versuchen. */}}
  const vorher=document.activeElement,t=document.createElement('textarea');t.value=inhalt;t.style.position='fixed';t.style.left='-10000px';document.body.appendChild(t);
  try{t.select();if(!document.execCommand('copy'))throw Error(textKey('clipboard_unavailable',"Zwischenablage nicht verfügbar"))}finally{t.remove();vorher?.focus({preventScroll:true})}
 }
 function binden(c,abfrage,zeile=null,melden=()=>{},sichtbar=()=>true){
  ausblenden();
  if(!zeile){zeile=c._kartenwertZeile;if(!zeile){zeile=document.createElement('div');zeile.className='hover kartenablesung';
    (c.closest('.zoomrahmen')||c).insertAdjacentElement('afterend',zeile)}}
  c._kartenwertZeile=zeile;zeile.classList.add('kartenablesung');zeile.textContent=zeigerHinweis();c.title='';
  c.onpointermove=ev=>{if(!aktiv||!sichtbar()){ausblenden();zeile.textContent=(globalThis.kcD??String)('Rechtsklick: Position und Wert kopieren');return}const p=abfrage(ev);if(!p){ausblenden();zeile.textContent='';return}const inhalt=text(p);zeile.textContent=inhalt.replaceAll('\n',' · ');
   elemente();box.textContent=inhalt;box.hidden=false;
   const maxbreite=Math.max(160,innerWidth-16);box.style.maxWidth=Math.min(400,maxbreite)+'px';
   box.style.left=Math.max(8,Math.min(ev.clientX+16,innerWidth-box.offsetWidth-8))+'px';
   box.style.top=Math.max(8,Math.min(ev.clientY+16,innerHeight-box.offsetHeight-8))+'px';
   marke.hidden=false;marke.style.left=ev.clientX+'px';marke.style.top=ev.clientY+'px';
  };
  c.onpointerleave=()=>{ausblenden();zeile.textContent=zeigerHinweis()};
  c.oncontextmenu=async ev=>{const p=abfrage(ev);if(!p)return;ev.preventDefault();const inhalt=text(p);
   try{await kopieren(inhalt);zeile.textContent=textKey('copy_result',"Kopiert: {reading}",{reading:inhalt.replaceAll('\n',' · ')});melden(textKey('copied',"Position und Kartenwerte kopiert."))}
   catch(e){zeile.textContent=textKey('copy_fallback',"Kopieren nicht möglich. Ablesung: {reading}",{reading:inhalt.replaceAll('\n',' · ')});melden(textKey('copy_failed',"Zwischenablage nicht verfügbar. Den angezeigten Text markieren und kopieren."),true)}
  };
 }
 document.addEventListener?.('kc-sprache',()=>{ausblenden();beschriften()});
 return {raster,text,binden,kopieren,ausblenden,setzen,projiziert,bodenTyp,eingabezelle,schalter,beschriften};
})();
