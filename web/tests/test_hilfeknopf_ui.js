// static/hilfeknopf.js (29.12.2026): i-Knöpfe aus parameter.json je Seite, Verweis auf die Hilfe der Seite, kein Doppel.
'use strict';
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.join(__dirname,'..','klimacheck_web','static');
function element(attr){const e={attr,dataset:{},title:'',classList:{contains:()=>false},nach:[],
 matches:()=>false,querySelectorAll:()=>[],setAttribute(k,v){this[k]=v},
 insertAdjacentElement(_,n){this.nach.push(n);n.vor=this},closest:()=>null};return e}
const felder=[element({id:'efall'}),element({'data-hilfe':'projekt_kuerzel'}),element({id:'pv_neu_titel'})];
const doc={head:{append(){}},body:{},getElementById:()=>null,documentElement:{append(){}},
 createElement:t=>({tag:t,dataset:{},classList:{contains:()=>false},setAttribute(k,v){this[k]=v},append(){},onclick:null}),
 querySelectorAll(w){return felder.filter(e=>w.split(',').some(teil=>{const m=teil.match(/^#(.+)$/),d=teil.match(/^\[data-hilfe="(.+)"\]$/);
  return (m&&e.attr.id===m[1])||(d&&e.attr['data-hilfe']===d[1])}))}};
doc.matches=()=>false;
const c={document:doc,CSS:{escape:s=>s},MutationObserver:undefined,globalThis:null,console};c.globalThis=c;
vm.createContext(c);vm.runInContext(fs.readFileSync(path.join(root,'hilfeknopf.js'),'utf8'),c);
const katalog={efall:{titel:'Lauf',kurz:'k1',text:'t1'},projekt_kuerzel:{titel:'Kürzel',kurz:'k2',text:'t2',seite:'hauptseite'},
 pv_neu_titel:{titel:'Titel',kurz:'k3',text:'t3',seite:'verwaltung'}};
c.KCHilfeknopf.setzen(katalog,{seite:'hauptseite'});c.KCHilfeknopf.setzen(katalog,{seite:'hauptseite'});
assert.strictEqual(felder[0].nach.length,1,'genau ein Knopf an efall');
assert.strictEqual(felder[1].nach.length,1,'Knopf an data-hilfe');
assert.strictEqual(felder[2].nach.length,0,'Verwaltungsfeld nicht auf der Hauptseite');
assert.strictEqual(felder[0].title,'k1');
assert.strictEqual(c.KCHilfeknopf.hilfeLink('efall',katalog.efall),'/hilfe?sprache=de#par_efall');
assert.strictEqual(c.KCHilfeknopf.hilfeLink('pv_neu_titel',katalog.pv_neu_titel),'/hilfe/admin?sprache=de#par_pv_neu_titel');
console.log('ok');
