/* Token aus dem Direktlink an das vorhandene Anmeldeformular übergeben. */
(()=>{'use strict';
 const url=new URL(location.href),fragment=new URLSearchParams(url.hash.slice(1));
 const token=fragment.get('token')||url.searchParams.get('token');
 const feld=document.getElementById('s'),formular=document.getElementById('f');
 if(!token||!feld||!formular)return;
 fragment.delete('token');url.searchParams.delete('token');url.hash=fragment.toString();
 history.replaceState(null,'',url.pathname+url.search+url.hash);
 feld.value=token;
 const meldung=document.getElementById('m'),hinweise=document.getElementById('hinweise');
 if(hinweise){if(meldung)meldung.textContent='Token übernommen. Bitte die Hinweise lesen, bestätigen und anmelden.';hinweise.focus();return}
 if(meldung)meldung.textContent='Anmeldung läuft …';
 formular.requestSubmit();
})();
