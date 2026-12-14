/* Quellgeometrien anzeigen und die Originalkoordinaten für Zuweisungen beibehalten. */
'use strict';
globalThis.KCQuellkarte = (() => {
 function imRing([x,y], ring) {
  let innen = false;
  for (let i=0, j=ring.length-1; i<ring.length; j=i++) {
   const [xa,ya]=ring[j], [xb,yb]=ring[i];
   if ((ya>y)!==(yb>y) && x<xa+(y-ya)*(xb-xa)/(yb-ya)) innen=!innen;
  }
  return innen;
 }

 function treffer(ebene, [x,y], radius) {
  if (!ebene) return -1;
  if (ebene.typ==='linie') return -1;
  if (ebene.typ==='punkt') {
   let nummer=-1, abstand=radius;
   ebene.objekte.forEach(({koordinaten:[bx,by]},i)=>{
    const d=Math.hypot(x-bx,y-by);
    if (d<abstand) { abstand=d; nummer=i; }
   });
   return nummer;
  }
  return ebene.objekte.findIndex(({koordinaten:polygone})=>polygone.some(
   ([aussen,...loecher])=>imRing([x,y],aussen)&&!loecher.some(loch=>imRing([x,y],loch))));
 }

 function zeichnen(ctx, ebene, auswahl, pixel) {
  if (!ebene) return;
  ctx.save();
  ebene.objekte.forEach(({koordinaten},i)=>{
   const aktiv=i===auswahl;
   ctx.beginPath();
   if (ebene.typ==='punkt') {
    ctx.arc(...pixel(...koordinaten),aktiv?6:4,0,2*Math.PI);
   } else if (ebene.typ==='linie') {
    for (const linie of koordinaten) linie.forEach(([x,y],j)=>ctx[j?'lineTo':'moveTo'](...pixel(x,y)));
   } else {
    for (const polygon of koordinaten) for (const ring of polygon) {
     ring.forEach(([x,y],j)=>ctx[j?'lineTo':'moveTo'](...pixel(x,y)));
     ctx.closePath();
    }
   }
   ctx.lineWidth=aktiv?3:1.5;
   ctx.strokeStyle=aktiv?'#082a38':'#006676';
   ctx.fillStyle=aktiv?'#16c5d666':ebene.typ==='punkt'?'#f4fcfd':'#ecfeff38';
   if (ebene.typ!=='linie') ctx.fill('evenodd');
   ctx.stroke();
  });
  ctx.restore();
 }

 function uebersicht(canvas, daten, farbe) {
  const {zellen,kern:[z0,z1,s0,s1],zeilen,spalten}=daten;
  const [ny,nx]=[zellen.length,zellen[0].length], p=2;
  canvas.width=nx*p; canvas.height=ny*p;
  const ctx=canvas.getContext('2d');
  for (let y=0;y<ny;y++) for (let x=0;x<nx;x++) {
   ctx.fillStyle=zellen[y][x] ? farbe(zellen[y][x]) : '#4d5360';
   ctx.fillRect(x*p,y*p,p,p);
  }
  const rechteck=[s0*canvas.width/spalten,z0*canvas.height/zeilen,
                   (s1-s0)*canvas.width/spalten,(z1-z0)*canvas.height/zeilen];
  ctx.lineWidth=5; ctx.strokeStyle='#fff'; ctx.strokeRect(...rechteck);
  ctx.lineWidth=2; ctx.strokeStyle='#12333b'; ctx.strokeRect(...rechteck);
 }

 return {treffer, zeichnen, uebersicht};
})();
