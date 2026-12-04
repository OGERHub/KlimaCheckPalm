'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
require('../klimacheck_web/static/quellkarte.js');

const ring=(x0,y0,x1,y1)=>[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]];

test('wählt den nächsten importierten Stammpunkt ohne Rundung',()=>{
 const ebene={typ:'punkt',objekte:[{koordinaten:[100.23,200.58]},{koordinaten:[103.91,202.71]}]};
 assert.equal(KCQuellkarte.treffer(ebene,[103.95,202.6],3),1);
 assert.equal(KCQuellkarte.treffer(ebene,[98,190],3),-1);
 assert.deepEqual(ebene.objekte[1].koordinaten,[103.91,202.71]);
});

test('erkennt beide Teile eines Multipolygons und lässt das Loch aus',()=>{
 const ebene={typ:'flaeche',objekte:[{koordinaten:[[ring(0,0,10,10),ring(3,3,7,7)],[ring(12,0,16,6)]]}]};
 assert.equal(KCQuellkarte.treffer(ebene,[2,2],0),0);
 assert.equal(KCQuellkarte.treffer(ebene,[5,5],0),-1);
 assert.equal(KCQuellkarte.treffer(ebene,[14,4],0),0);
});

test('markiert den Kern im Kontext auch bei anderer Rasterauflösung',()=>{
 const rechtecke=[];
 const canvas={getContext:()=>({fillRect(){},strokeRect(...r){rechtecke.push(r)}})};
 KCQuellkarte.uebersicht(canvas,{zellen:Array.from({length:3},()=>Array(6).fill(1)),
  zeilen:150,spalten:300,kern:[50,100,100,200]},()=> '#fff');
 assert.deepEqual(rechtecke,[[4,2,4,2],[4,2,4,2]]);
});
