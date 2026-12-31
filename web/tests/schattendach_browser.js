/* Echter Browserweg für test_schattendach_browser.py mit künstlichem Zugang. */
'use strict';
const assert=require('node:assert/strict');
const [url,cookie,chrome]=process.argv.slice(2);
process.on('uncaughtException',e=>{if(/rimraf: callback function required/.test(String(e?.message)))return;console.error(e);process.exit(1)});
(async()=>{
 const {chromium}=require('playwright');
 const browser=await chromium.launch({executablePath:chrome,headless:true,args:['--disable-dev-shm-usage']});
 try{
  const context=await browser.newContext({viewport:{width:1500,height:1000}});
  const trenner=cookie.indexOf('=');
  await context.addCookies([{name:cookie.slice(0,trenner),value:cookie.slice(trenner+1),url}]);
  const page=await context.newPage(),fehler=[];
  page.on('pageerror',e=>fehler.push(e.message));
  await page.goto(url+'/#standort=hof&szenario=dach');
  await page.waitForFunction(()=>typeof Z!=='undefined'&&Z?.szenario==='dach');
  await page.evaluate(()=>{stufeSetzen('forschung');$('modellbaureiter').open=true;werkzeugWahl('schattendach')});
  await page.locator('#sdh').fill('3.2');
  await page.locator('#form').selectOption('rechteck');
  const karte=page.locator('#karte');
  await karte.scrollIntoViewIfNeeded();
  const r=await karte.boundingBox();
  await page.mouse.move(r.x+r.width*.1,r.y+r.height*.5);
  await page.mouse.down();
  await page.mouse.move(r.x+r.width*.3,r.y+r.height*.7);
  await page.mouse.up();
  await page.waitForFunction(()=>Z.massnahmen.length===1);
  assert.equal(await page.evaluate(()=>Z.massnahmen[0].typ),'schattendach');
  const vorher=await page.evaluate(()=>JSON.stringify(Z.schattendach_unterkante));
  await page.reload();
  await page.waitForFunction(()=>typeof Z!=='undefined'&&Z?.szenario==='dach'&&Z.massnahmen.length===1);
  assert.equal(await page.evaluate(()=>JSON.stringify(Z.schattendach_unterkante)),vorher);
  await page.evaluate(()=>{stufeSetzen('forschung');$('modellbaureiter').open=true;werkzeugWahl('schattendach')});
  await page.locator('#sdh').fill('0');
  await page.locator('#form').selectOption('rechteck');
  await karte.scrollIntoViewIfNeeded();
  const s=await karte.boundingBox();
  await page.mouse.move(s.x+s.width*.1,s.y+s.height*.5);await page.mouse.down();
  await page.mouse.move(s.x+s.width*.3,s.y+s.height*.7);await page.mouse.up();
  await page.waitForFunction(()=>Z.massnahmen.length===2&&Z.schattendach_unterkante.flat().every(h=>h===0));
  assert.deepEqual(fehler,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
