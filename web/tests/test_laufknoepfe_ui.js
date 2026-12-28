'use strict';
// Laufliste „Simulationen dieses Standorts“ (creu 24.12.2026): Knöpfe in einer eigenen Zeile unter dem Lauf über die
// ganze Breite, in fester Reihenfolge, als Gruppe mit dem Fallnamen; „Ab Sicherung weiterrechnen“ zuerst und
// hervorgehoben. „Neu starten“ fragt bei einer Sicherung nach, nennt die Modellstunden und sendet erst dann
// sicherung_verwerfen. Der Code wird aus index.html gelesen und mit Attrappen ausgeführt.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const J=x=>JSON.parse(JSON.stringify(x));   // Werte aus dem vm-Kontext vergleichbar machen

const html=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/index.html'),'utf8');
function stueck(anfang,ende){const a=html.indexOf(anfang),e=html.indexOf(ende,a);assert.ok(a>=0&&e>a,anfang);return html.slice(a,e)}
const code=stueck('function falltabelleZeigen(){','// Notiz zum Lauf (<fall>_notiz.md');
const tagCode=stueck('function tagText(','function fallText(');   // Tag hinter dem Wetter (creu 28.12.2026)

function umgebung(faelle,antworten){
 const el={},fragen=[],posts=[],meldungen=[];
 const $=id=>el[id]||(el[id]={id,value:'',innerHTML:'',querySelectorAll:()=>[]});
 const besc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 const ctx={$,faelle,Z:{h_max_alle_szenarien:12},besc,ZUSTAND:{gebaut:'vorbereitet',abgebrochen:'abgebrochen',gesichert:'gesichert',laeuft:'läuft'},
  seitentext:(k,d,p)=>String(d).replace(/\{(\w+)\}/g,(_,n)=>p&&n in p?p[n]:`{${n}}`),
  KCProfil:{aktuell:()=>({admin:true})},laufText:()=>'',anpassungMarke:()=>'',notizZeile:()=>'',laufStatusHinweis:()=>'',
  laufberichtTitel:(_,t)=>t,meldung:(t,f)=>meldungen.push([t,!!f]),faelleLaden:()=>{},
  frage:async t=>{fragen.push(t);return antworten.shift()},
  post:async(p,b)=>{posts.push([p,b]);const a=antworten.shift();if(a instanceof Error)throw a;return {}},
  KCSprache:{sprache:()=>'de'}};
 vm.createContext(ctx);
 vm.runInContext(tagCode,ctx);
 vm.runInContext(code.replace('function falltabelleZeigen(){','globalThis.falltabelleZeigen=function(){')
  .replace('async function laufNeuStarten(fl){','globalThis.laufNeuStarten=async function(fl){'),ctx);
 return {ctx,el,$,fragen,posts,meldungen};
}

(async()=>{
 const gesichert={fall:'kc_lang_'+'x'.repeat(60),modus:'les',h_max_m:12,status:{zustand:'abgebrochen',
  sicherung:{modellzeit_s:10800,endzeit_s:79200}},organisation:{eigen:true},bericht:true,fallrezept:{}};
 const u=umgebung([gesichert],[]);
 u.ctx.falltabelleZeigen();
 const t=u.$('faelle').innerHTML;
 assert.equal((t.match(/<th>/g)||[]).length,3,'drei Spalten, keine schmale Knopfspalte');
 assert.match(t,/<tr class="laufknoepfe"><td colspan="3"><div class="knopfreihe" role="group" aria-label="Aktionen für kc_lang_x+">/);
 const reihe=t.slice(t.indexOf('class="knopfreihe"'));
 const folge=[...reihe.matchAll(/data-(weiter|start|anhalten|sichern|abbruch|notiz|rezept|profil|log|grund|archiv)=|href="\/api\/lauf\/bericht/g)]
  .map(m=>m[1]||'bericht');
 assert.deepEqual(folge,['weiter','start','bericht','notiz','rezept','profil','log','grund','archiv']);
 assert.match(reihe,/<button data-weiter="[^"]+" class="vorrang"/,'Weiterrechnen hervorgehoben');
 assert.match(reihe,/>Neu starten</);
 // Laufender Lauf: Pausieren, Anhalten und sichern, Abbrechen nach Weiterrechnen/Starten
 const laeuft={fall:'kc_l',modus:'les',h_max_m:12,status:{zustand:'laeuft',teile:true},organisation:{eigen:true}};
 const v=umgebung([laeuft],[]);v.ctx.falltabelleZeigen();
 const r2=v.$('faelle').innerHTML;
 const f2=[...r2.matchAll(/data-(anhalten|sichern|abbruch|notiz|profil|log)=/g)].map(m=>m[1]);
 assert.deepEqual(f2,['anhalten','sichern','abbruch','notiz','profil','log']);

 // Neu starten mit Sicherung: Rückfrage nennt die Modellstunden; Nein sendet nichts, Ja sendet sicherung_verwerfen
 let w=umgebung([gesichert],[false]);
 await w.ctx.laufNeuStarten(gesichert.fall);
 assert.match(w.fragen[0],/Sicherung bei 3:00 von 22:00 Modellstunden wird gelöscht/);
 assert.equal(w.posts.length,0);
 w=umgebung([gesichert],[true,{}]);
 await w.ctx.laufNeuStarten(gesichert.fall);
 assert.deepEqual(J(w.posts),[['/api/lauf',{fall:gesichert.fall,sicherung_verwerfen:true}]]);
 // Ohne Sicherung im Status: erst ohne Bestätigung; lehnt der Server wegen Sicherungsdaten ab, folgt die Rückfrage
 const gebaut={fall:'kc_g',modus:'les',h_max_m:12,status:{zustand:'gebaut'},organisation:{eigen:true}};
 w=umgebung([gebaut],[{}]);await w.ctx.laufNeuStarten('kc_g');
 assert.deepEqual(J(w.posts),[['/api/lauf',{fall:'kc_g'}]]);assert.equal(w.fragen.length,0);
 const abgelehnt=Object.assign(Error('Sicherungsdaten vorhanden'),{daten:{message:{code:'msg.run.restart_discards_backup_time_unknown'}}});
 w=umgebung([gebaut],[abgelehnt,true,{}]);await w.ctx.laufNeuStarten('kc_g');
 assert.deepEqual(J(w.posts),[['/api/lauf',{fall:'kc_g'}],['/api/lauf',{fall:'kc_g',sicherung_verwerfen:true}]]);
 assert.match(w.fragen[0],/Sicherungsdaten werden gelöscht/);
 const anders=Object.assign(Error('anderer Fehler'),{daten:{message:{code:'msg.run.palmrun_not_found'}}});
 w=umgebung([gebaut],[anders]);await w.ctx.laufNeuStarten('kc_g');
 assert.equal(w.posts.length,1);assert.equal(w.fragen.length,0);assert.deepEqual(J(w.meldungen.at(-1)),['anderer Fehler',true]);
 // Katalog: neue Schlüssel in beiden Sprachen mit denselben Platzhaltern
 const kat=l=>JSON.parse(fs.readFileSync(path.join(__dirname,`../klimacheck_web/i18n/${l}.json`),'utf8'));
 const de=kat('de'),en=kat('en'),ph=s=>[...s.matchAll(/\{(\w+)\}/g)].map(m=>m[1]).sort().join();
 for(const k of ['ui.runs.restart_confirm','ui.runs.restart_confirm_unknown','ui.runs.actions'])assert.equal(ph(de[k]),ph(en[k]),k);
 if(process.env.KC_LAUFKNOEPFE_HTML)fs.writeFileSync(process.env.KC_LAUFKNOEPFE_HTML,t+r2);
 console.log('Laufliste: Knopfzeile unter dem Lauf, Reihenfolge, Gruppe mit Fallnamen, Rückfrage vor Neu starten');
})().catch(e=>{console.error(e);process.exit(1)});
