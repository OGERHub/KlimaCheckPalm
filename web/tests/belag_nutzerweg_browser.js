/* Ende-zu-Ende-Bedienung für test_belag_nutzerweg_browser.py (Playwright, Headless-Chrome, künstliche Daten).
   Aufruf: node belag_nutzerweg_browser.js <url> <login> <passwort> <startwert> <chrome> <login ohne Materialrecht> <passwort>
   Nutzerweg wie im Browser: anmelden, Szenario öffnen, im Materialeditor einen Belag mit zufällig gewähltem
   angebotenem Bodenprofil anlegen und speichern, einen unvollständigen Belag speichern, Werkzeug Belag öffnen,
   den vollständigen zuweisen; Zugang ohne Materialrecht sieht den Sperrgrund am Knopf. Erwartete Meldungen aus dem Sprachkatalog (de). */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const [url,login,passwort,startwert,chrome,leselogin,lesepasswort]=process.argv.slice(2);
const de=JSON.parse(fs.readFileSync(path.join(__dirname,'../klimacheck_web/i18n/de.json'),'utf8'));
const t=(k,p={})=>{assert(k in de,'Katalogschlüssel fehlt: '+k);return de[k].replace(/\{(\w+)\}/g,(_,n)=>p[n])};
let zufall=Number(startwert)||1;const wahl=n=>{zufall=(zufall*1103515245+12345)%2147483648;return zufall%n};

// Debian-Playwright 1.38 wirft beim Aufräumen des Profilordners „rimraf: callback function required“.
process.on('uncaughtException',e=>{if(/rimraf: callback function required/.test(String(e?.message)))return;console.error(e);process.exit(1)});

// Feld über den sichtbaren Beschriftungstext (bei Auswahllisten enthält der zugängliche Name auch den Wert)
const feld=(ort,key,tag='select')=>ort.locator('label').filter({has:ort.page().locator('span').getByText(t(key),{exact:true})}).locator(tag);
const speicherstand=dlg=>dlg.locator('[data-speicherstand]').innerText();
async function belagAnlegen(dlg,name,{pavement_type,bodenprofil}){
 await dlg.getByRole('button',{name:t('ui.material_editor.new'),exact:true}).click();
 assert.equal(await speicherstand(dlg),t('ui.material_editor.state.new'));
 const form=dlg.locator('fieldset');
 await form.getByLabel(t('ui.material_editor.name'),{exact:true}).fill(name);
 await feld(form,'ui.material_editor.category').selectOption('oberflaeche');
 await feld(form,'ui.material_editor.surface_kind').selectOption('pavement');
 // Pflichtangabe Bodentyp: mit der Katalogannahme vorbelegt und als Annahme gekennzeichnet
 assert.equal(await form.getByLabel(t('ui.material_editor.soil_type'),{exact:true}).inputValue(),'2');
 await form.getByText(t('ui.material_editor.soil_type_assumed',{value:2}),{exact:true}).waitFor();
 if(pavement_type)await form.getByLabel(t('ui.material_editor.pavement_type'),{exact:true}).fill(String(pavement_type));
 const profile=feld(form,'ui.material_editor.soil_profile_ref');
 if(!bodenprofil){
  const optionen=await profile.locator('option').evaluateAll(os=>os.map(o=>({wert:o.value,text:o.textContent,aus:o.disabled})));
  const angeboten=optionen.filter(o=>o.wert&&!o.aus),grau=optionen.filter(o=>o.aus);
  assert(angeboten.length>=20,'zu wenige verwendbare Bodenprofile: '+angeboten.length);
  assert(grau.length>0&&grau.every(o=>o.text.includes(' – ')),'nicht verwendbare Bodenprofile ohne Grund');
  bodenprofil=angeboten[wahl(angeboten.length)].wert;
 }
 await profile.selectOption(bodenprofil);
 await form.getByLabel(t('ui.material_editor.reason'),{exact:true}).fill('Künstlicher Nutzerweg im Test');
 await form.getByRole('button',{name:t('ui.material_editor.save'),exact:true}).click();
 return bodenprofil;
}

async function anmelden(page,login,passwort){
 await page.goto(url+'/anmelden');
 await page.locator('#l').fill(login);await page.locator('#s').fill(passwort);
 await page.getByRole('button',{name:'Anmelden'}).click();
 // Datenschutzhinweise nur, wenn die Seite sie verlangt (erste Anmeldung oder geänderte Fassung)
 await page.waitForFunction(()=>location.pathname==='/'||!document.getElementById('hinweisblock')?.hidden);
 if(await page.locator('#hinweise').isVisible()){await page.locator('#hinweise').check();await page.getByRole('button',{name:'Anmelden'}).click()}
 await page.waitForFunction(()=>typeof Z!=='undefined'&&Z&&Z.standort==='hof');
}
let schritt='0',seite=null;
(async()=>{
 const {chromium}=require('playwright');
 const b=await chromium.launch({executablePath:chrome,headless:true,args:['--disable-dev-shm-usage']});
 const page=await b.newPage({viewport:{width:1500,height:1000},locale:'de-DE'});seite=page;
 const fehler=[];page.on('pageerror',e=>fehler.push(e.message));page.on('dialog',d=>d.accept());
 page.setDefaultTimeout(20000);
 schritt='1';
 // 1. Anmelden
 await anmelden(page,login,passwort);
 schritt='2';
 // 2. Szenario öffnen
 await page.locator('#szenario').selectOption('plan');
 await page.waitForFunction(()=>Z.szenario==='plan'&&Z.szenario_bearbeitbar===true);
 schritt='3';
 // 3. Neuer Belag im Materialeditor (Bereich „Modellbau“ → „Materialien, Profile und Gebäude“)
 await page.locator('#modellbaureiter > summary').click();
 await page.getByRole('button',{name:t('ui.material_editor.title'),exact:true}).click();
 const dlg=page.locator('#materialeditor');
 const name='TEST Pflaster Nutzerweg';
 const bodenprofil=await belagAnlegen(dlg,name,{pavement_type:2});
 await dlg.getByText(t('ui.material_editor.saved')+' '+t('ui.material_editor.usable_yes'),{exact:true}).waitFor();
 assert.equal(await speicherstand(dlg),t('ui.material_editor.state.saved'));
 assert((await dlg.locator('[data-bezug]').innerText()).startsWith(t('ui.material_editor.usable_for.saved')));
 schritt='4';
 // 4. Unvollständiger Belag: speichern geht, Meldung nennt die fehlende Angabe
 const halb='TEST unvollständig';
 await belagAnlegen(dlg,halb,{bodenprofil});
 const fehlt=t('ui.material_editor.usable_missing',{fields:t('ui.material_editor.pavement_type')});
 await dlg.getByText(t('ui.material_editor.saved')+' '+fehlt,{exact:true}).waitFor();
 // Fehlende Pflichtangabe rot am Feld, mit der Meldung dort
 const belagtyp=dlg.locator('fieldset').getByLabel(t('ui.material_editor.pavement_type'),{exact:true});
 assert.equal(await belagtyp.getAttribute('aria-invalid'),'true');
 const am=page.locator('#'+await belagtyp.getAttribute('aria-describedby'));
 assert.equal(await am.innerText(),t('ui.material_editor.issue.missing')+': '+t('ui.material_editor.pavement_type'));
 assert(await am.isVisible());assert.equal(await am.evaluate(e=>getComputedStyle(e).color),'rgb(176, 0, 32)');
 assert.equal(await speicherstand(dlg),t('ui.material_editor.state.saved'));
 await dlg.getByRole('button',{name:t('ui.material_editor.close'),exact:true}).click();
 schritt='5';
 // 5. Werkzeug Belag (Bereich „Maßnahmen“): Gruppe „Eigene Materialien“, unvollständiger ausgegraut mit Grund
 await page.locator('details:has(#werkzeuge) > summary').click();
 await page.locator('#werkzeuge button[data-w="rechteck"]').click();
 const gruppe=page.locator('#material optgroup[data-quelle="user_selection"]');
 await page.waitForFunction(n=>[...document.querySelectorAll('#material optgroup[data-quelle="user_selection"] option')].length===n,2);
 assert.equal(await gruppe.getAttribute('label'),t('ui.material.user_selection'));
 const optionen=await gruppe.locator('option').evaluateAll(os=>os.map(o=>({wert:o.value,text:o.textContent,aus:o.disabled,titel:o.title})));
 const gut=optionen.find(o=>o.text===name),grau=optionen.find(o=>o.text.startsWith(halb));
 assert(gut&&!gut.aus,'neuer Belag fehlt oder ist gesperrt: '+JSON.stringify(optionen));
 const grund=t('ui.material_editor.issue.missing')+': '+t('ui.material_editor.pavement_type');
 assert.deepEqual({aus:grau?.aus,text:grau?.text,titel:grau?.titel},{aus:true,text:halb+' – '+grund,titel:grund});
 assert.equal(await page.locator('#eigenehinweis').innerText(),t('ui.material.user_incomplete'));
 schritt='6';
 // 6. Zuweisen: wählen und auf der Karte ein Rechteck ziehen
 await page.locator('#material').selectOption(gut.wert);
 await page.locator('#karte').scrollIntoViewIfNeeded();
 const k=await page.locator('#karte').boundingBox();
 const [xa,ya,xb,yb]=[k.x+k.width*.4,k.y+k.height*.4,k.x+k.width*.5,k.y+k.height*.5];
 const oben=await page.evaluate(([x,y])=>document.elementFromPoint(x,y)?.id||document.elementFromPoint(x,y)?.tagName,[xa,ya]);
 assert.equal(oben,'karte','Karte an der Zeichenstelle verdeckt');
 await page.mouse.move(xa,ya);await page.mouse.down();
 await page.mouse.move(xb,yb,{steps:5});await page.mouse.up();
 const id=gut.wert.slice('bibliothek:'.length);
 await page.waitForFunction(id=>Z.massnahmen?.some(m=>m.materialbindungen?.material?.stand?.wurzel===id),id);
 schritt='7';
 // 7. Zugang ohne Materialrecht (wie testzugang2): „Neu anlegen“ gesperrt, Grund sichtbar am Knopf
 const ctx2=await b.newContext({viewport:{width:1500,height:1000},locale:'de-DE'});const p2=await ctx2.newPage();seite=p2;
 p2.on('pageerror',e=>fehler.push(e.message));p2.on('dialog',d=>d.accept());p2.setDefaultTimeout(20000);
 await anmelden(p2,leselogin,lesepasswort);
 await p2.locator('#modellbaureiter > summary').click();
 await p2.getByRole('button',{name:t('ui.material_editor.title'),exact:true}).click();
 const neu=p2.locator('#materialeditor').getByRole('button',{name:t('ui.material_editor.new'),exact:true});
 assert(await neu.isDisabled());
 const sperre=p2.locator('#'+await neu.getAttribute('aria-describedby'));
 assert.equal(await sperre.innerText(),t('ui.material_editor.locked.recht'));assert(await sperre.isVisible());
 assert.deepEqual(fehler,[]);
 const unvollstaendig=grau.wert.slice('bibliothek:'.length);
 console.log('ERGEBNIS '+JSON.stringify({id,bodenprofil,unvollstaendig}));
 await Promise.race([b.close(),new Promise(r=>setTimeout(r,5000))]);
 process.exit(0);
})().catch(async e=>{
 let zustand='';
 try{zustand=JSON.stringify(await seite.evaluate(()=>({material:[...document.querySelectorAll('#material option')].map(o=>[o.value,o.textContent,o.disabled]),
  hinweis:document.getElementById('eigenehinweis')?.textContent,massnahmen:(globalThis.Z?.massnahmen||[]).map(m=>m.typ),
  meldung:document.getElementById('status')?.textContent,werkzeug:typeof werkzeug!=='undefined'?werkzeug:null,form:document.getElementById('form')?.value,quelle:typeof quelleAktiv==='function'?!!quelleAktiv():null,editorWartet:globalThis.KCMaterialeditor?.wartet(),karte:document.getElementById('karte')?.getBoundingClientRect?.(),status:document.querySelector('#materialeditor [role=status],#materialeditor [role=alert]')?.textContent})))}catch(_){}
 console.error('FEHLER in Schritt '+schritt+': '+(e.stack||e).toString().slice(0,2000)+'\nZustand: '+zustand.slice(0,3000));process.exit(1)});
