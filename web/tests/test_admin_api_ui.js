'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const test=require('node:test');

const seite=fs.readFileSync(path.join(__dirname,'../klimacheck_web/static/admin.html'),'utf8');
const code=seite.slice(seite.indexOf('async function api(p,b)'),seite.indexOf('\nfunction optionen'));
const client=antwort=>new Function('fetch','adminText',code+'\nreturn api;')(
 async()=>antwort,(_,text)=>text);

test('zeigt bei einer Textantwort HTTP 401 die Anmeldung am vorgeschalteten Zugang an',async()=>{
 const api=client(new Response('Unauthorized',{status:401}));
 await assert.rejects(api('/api/admin/anmelden',{}),/vorgeschaltete Zugang/);
});

test('zeigt bei einer JSON-Ablehnung die Meldung der Anwendung an',async()=>{
 const api=client(new Response(JSON.stringify({detail:'Passwort ungültig'}),{status:401}));
 await assert.rejects(api('/api/admin/anmelden',{}),/Passwort ungültig/);
});

test('gibt eine erfolgreiche JSON-Antwort zurück',async()=>{
 const api=client(new Response(JSON.stringify({ok:true})));
 assert.deepEqual(await api('/api/admin/anmelden',{}),{ok:true});
});
