/* Reine UI-Entscheidungen mit denselben bekannten Fällen wie die API, ohne DOM-Paket. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const P=require('../klimacheck_web/static/profile.js');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/unterrichtsprofile.json'),'utf8'));
P._setzen({profil:d.profile.unterricht,admin:false,offen:false,rechnung:{transpiration:true,puffer:2}});
assert.equal(P.darstellung(true),false,'Browserwunsch entsperrt keine Detailanzeige');
assert.equal(P.werkzeug('neubau'),true);
assert.equal(P.werkzeug('abriss'),true);
assert.equal(P.werkzeug('gaendern'),true);
assert.equal(P.werkzeug('vzelle'),false);
assert.equal(P.recht('laeufe_loeschen'),false);
assert.equal(P.groesse('bio_perct'),true);
assert.equal(P.groesse('bio_mrt_av'),true);
assert.equal(P.groesse('tsurf'),false);
assert.equal(P.groesse('roh|xy|theta'),false);
assert.deepEqual(P.einstellungen({transpiration:false,puffer:9,standort:'hof'}),{transpiration:true,puffer:2,standort:'hof'});
P._setzen({profil:d.profile.offen,admin:false,offen:true});
assert.equal(P.darstellung(true),true);
assert.deepEqual(P.einstellungen({transpiration:false,puffer:9}),{transpiration:false,puffer:9});
P._setzen({profil:d.profile.unterricht,admin:true,offen:false});
assert.equal(P.darstellung(true),true);
assert.equal(P.recht('laeufe_loeschen'),true);
assert.equal(P.werkzeug('vzelle'),true);
console.log('Profil-UI: Darstellung, Auswahl, feste Werte und Admin geprüft.');
P._setzen({profil:d.profile.offen,admin:false,offen:true,start:{projekt:'gruppe',szenario:'plan'}});
assert.deepEqual(P.startzuordnung(),{projekt:'gruppe',szenario:'plan'});
assert.equal(P.recht('projekte_verwalten'),false);
assert.equal(P.recht('szenarien_bearbeiten'),true);
P._setzen({profil:d.profile.offen,admin:true,offen:true,start:{projekt:'gruppe',szenario:'plan'}});
assert.equal(P.startzuordnung(),null);
assert.equal(P.recht('projekte_verwalten'),true);

(async()=>{
 const aufrufe=[],ziele=[];
 global.fetch=async(url,optionen)=>{aufrufe.push([url,optionen.method]);return {ok:true}};
 global.location={assign:ziel=>ziele.push(ziel)};
 await P.abmelden();await P.zugangLoeschen();
 assert.deepEqual(aufrufe,[['/api/abmelden','POST'],['/api/zugang','DELETE']]);
 assert.deepEqual(ziele,['/anmelden','/anmelden']);
 global.fetch=async()=>({ok:false});
 await assert.rejects(()=>P.abmelden());await assert.rejects(()=>P.zugangLoeschen());
 assert.equal(ziele.length,2,'Bei Fehler keine Weiterleitung als vermeintlich abgemeldet');
 console.log('Profil-UI: Abmelden und Zugangslöschung geprüft.');
 const originalIntervall=global.setInterval,abrufe=[];let kontakt;
 try{
  P._setzen({besuch:'abgelaufen',revision:'gleich',admin:false});
  global.MutationObserver=class{observe(){}};global.document={body:{}};
  global.setInterval=fn=>{kontakt=fn};
  global.fetch=async url=>{abrufe.push(url);return {ok:true,json:async()=>({besuch:'neu',revision:'gleich',admin:false})}};
  global.location.reload=()=>{throw Error('Besuchswechsel darf keinen Reload auslösen')};
  P.beobachten();await kontakt();await kontakt();
  assert.deepEqual(abrufe,['/api/profil?besuch=abgelaufen','/api/profil?besuch=neu']);
 }finally{global.setInterval=originalIntervall}
 console.log('Profil-UI: Erneuerte Besuchskennung ohne neuen Timer übernommen.');
})().catch(e=>{console.error(e);process.exitCode=1});
