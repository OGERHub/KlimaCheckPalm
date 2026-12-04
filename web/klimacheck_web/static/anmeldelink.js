/* Token aus dem Direktlink an das vorhandene Anmeldeformular übergeben. */
(()=>{'use strict';
 const url=new URL(location.href),fragment=new URLSearchParams(url.hash.slice(1));
 const token=fragment.get('token')||url.searchParams.get('token');
 const feld=document.getElementById('s'),formular=document.getElementById('f');
 if(!token||!feld||!formular)return;
 fragment.delete('token');url.searchParams.delete('token');url.hash=fragment.toString();
 history.replaceState(null,'',url.pathname+url.search+url.hash);
 feld.value=token;
 // Die Kenntnisnahme der Datenschutzhinweise fragt der Server nach der Prüfung des Tokens einmal ab (409 → Kästchen).
 const meldung=document.getElementById('m');
 if(meldung)meldung.textContent=(globalThis.kcD??String)('Anmeldung läuft …');
 formular.requestSubmit();
})();
