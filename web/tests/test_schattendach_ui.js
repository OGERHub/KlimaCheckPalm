/* Tatsächliche Zeichenfunktionen, Eingabeprüfung und Kartenkennzeichnung; kein Browserlayout. */
'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
const elemente={sdh:{value:'3.2'},sdach:{value:'1'}};
const massnahmen=[],meldungen=[],flaechen=[];
const c=vm.createContext({$:id=>elemente[id],werkzeug:'schattendach',
 setze:m=>massnahmen.push(m),meldung:t=>meldungen.push(t),
 seitentext:(k,t,p={})=>t.replace(/\{(\w+)\}/g,(_,n)=>p[n]),
 gebaeudeWerte:()=>({}),belagsMassnahme:(typ,fl)=>({typ,...fl})});
vm.runInContext(html.slice(html.indexOf('function flaecheSetzen('),html.indexOf("$('karte').addEventListener('dblclick'")),c);
for(const fl of [{rechteck:[1,2,3,4]},{polygon:[[1,2],[3,4],[5,2]]},{kreis:[1,2,3]}]){
 c.flaecheSetzen(fl);
 assert.deepEqual(JSON.parse(JSON.stringify(massnahmen.at(-1))),{typ:'schattendach',unterkante:3.2,dach:1,...fl});
}
for(const value of ['', '-1', 'NaN']){elemente.sdh.value=value;c.flaecheSetzen({rechteck:[1,2,3,4]})}
assert.equal(massnahmen.length,3);assert.equal(meldungen.length,3);
elemente.sdh.value='0';c.flaecheSetzen({kreis:[1,2,3]});assert.equal(massnahmen.at(-1).unterkante,0);
c.werkzeug='rechteck';c.flaecheSetzen({kreis:[1,2,3]});assert.equal(massnahmen.at(-1).typ,'belag');
vm.runInContext(html.slice(html.indexOf('function schattendaecherMalen('),html.indexOf('function zeichnen(){')),c);
c.schattendaecherMalen({fillRect:(...a)=>flaechen.push(a),strokeRect(){}},
 {zeilen:2,spalten:2,schattendach_unterkante:[[0,3.2],[0,0]]},10);
assert.deepEqual(flaechen,[[10,0,10,10]]);
for(const sprache of ['de','en']){
 const katalog=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n',sprache+'.json'),'utf8'));
 for(const key of [...html.matchAll(/(?:data-i18n="|seitentext\(')((?:ui\.shade_roof|tool\.shade_roof)[^'"\s]*)/g)].map(m=>m[1]))assert(katalog[key],sprache+': '+key);
 for(const id of ['erklaernotiz','erklaergrafik','erklaerbild','erklaertitel','erklaerkurz','erklaertext','erklaerhilfe','erklaerbox'])elemente[id]={style:{}};
 c.ERKLTEXT={};c.seitentext=(key)=>katalog[key];
 vm.runInContext(html.slice(html.indexOf('function erklaeren(quelle){'),html.indexOf("document.querySelectorAll('[data-erkl]').forEach")),c);
 c.erklaeren('!ui.shade_roof.hint');
 assert.equal(elemente.erklaertitel.textContent,katalog['ui.shade_roof.hint_title']);
 assert.equal(elemente.erklaertext.textContent,katalog['ui.shade_roof.hint']);
 assert.equal(elemente.erklaerhilfe.href,'/hilfe#schattendach');
}
console.log('Schattendach: Flächenformen, Höhe, Entfernen, Belagweg und Kartensymbol geprüft.');
