"""Frontend-Regressionen mit künstlichen Daten; keine laufende Serverinstanz oder PALM-Dateien."""
import base64
import html
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

WEB = Path(__file__).resolve().parents[1]


class ErgebnisUI(unittest.TestCase):
    @unittest.skipUnless(shutil.which("google-chrome") or shutil.which("chromium"), "Chrome/Chromium fehlt")
    def test_admin_ergebnisse_mit_laufendem_vergleich(self):
        """Echte Oberfläche und API; Ausgabezeitpunkte und Felder ausschließlich künstlich."""
        import socket
        import threading
        import time
        import numpy as np
        import uvicorn
        from fastapi.responses import HTMLResponse
        from web.tests.test_profile import ProfilAPI, profile

        ProfilAPI.setUpClass()
        fall = ProfilAPI("test_localhost_ist_kein_admin")
        fall.setUp()
        server = fall.server
        routen = list(server.app.router.routes)
        webserver = thread = sock = None
        try:
            p = fall.schule()
            p["unterricht"]["auswertungen"] = []
            p["rechte"] = []
            profile.Profile(fall.pfad).speichern(fall.d)
            fall.job("a")
            fall.job("b")
            # Abgeschlossener Fall mit einer kleinen echten 3D-NetCDF-Datei.
            from netCDF4 import Dataset
            job_a = fall.sp.k.jobs / 'a'
            f_a = job_a / 'a_fall.json'; f = json.loads(f_a.read_text()); f.update(dx_m=1, drehung_grad=0); f_a.write_text(json.dumps(f))
            (job_a / 'FERTIG').write_text('')
            np.save(job_a / 'a_kern.npy', np.ones((20, 30), bool))
            (job_a / 'OUTPUT').mkdir()
            for art in ('3d', 'av_3d'):
                with Dataset(job_a / 'OUTPUT' / f'a_{art}.000.nc', 'w') as nc:
                    for dim, c in {'time':[0,21600], 'zu_3d':[.5,1.5,25,26], 'y':np.arange(20)+.5, 'x':np.arange(30)+.5}.items():
                        nc.createDimension(dim,len(c)); v=nc.createVariable(dim,'f8',(dim,)); v[:]=c; v.units='s' if dim=='time' else 'm'
                    v=nc.createVariable('theta','f8',('time','zu_3d','y','x'),fill_value=-999999)
                    v.units='K'; v[:]=300; v[:,:,0,0]=-999999
            # Raumbezug aus den archivierten Eingaben; der aktuelle Hof hat andere Koordinaten.
            for name in ('a','b'):
                j=fall.sp.k.jobs/name;inp=j/'INPUT';inp.mkdir(exist_ok=True)
                fj=j/f'{name}_fall.json';kopf=json.loads(fj.read_text());kopf['dx_m']=1;fj.write_text(json.dumps(kopf))
                np.save(j/f'{name}_kern.npy',np.ones((20,30),bool))
                with Dataset(inp/f'{name}_static','w') as nc:
                    nc.origin_x=350000.;nc.origin_y=5600000.;nc.rotation_angle=90.
                    nc.createVariable('crs','i4').epsg_code='EPSG:25832'
            liste = [dict(fall=f, standort_id='hof', szenario_name=s, modus="les", les_ortszeit=[9, 18],
                          h_max_m=10, status={"zustand": z})
                     for f, s, z in (("a", "ist", "fertig"), ("b", "plan", "laeuft"))]
            stand = {"bis": 3, "felder": 0, "schnitte": 0, "oberflaeche_b": False}
            # Absichtlich entgegen der Gruppenfolge geliefert.
            groessen = {"wind": "Wind (m/s)", "rad_net": "Strahlungsbilanz (W/m²)",
                        "ta2m": "Lufttemperatur (°C)", "tsurf": "Oberflächentemperatur (°C)",
                        "bio_mrt": "T_mrt (°C)", "bio_mrt_av": "T_mrt (°C) – Mittel",
                        "bio_perct": "PT (°C)", "utci": "UTCI (°C)", "utci_av": "UTCI (°C) – Mittel"}

            roh = "roh|xy|theta_xy|0"
            groessen[roh] = "theta_xy (K), Ebene 0,5 m – Momentanwert"

            def meta(_, f, *, sprache="de"):
                t = list(range(0, (6 if f == "a" else stand["bis"]) * 3600 + 1, 3600))
                gs = {g: v for g, v in groessen.items() if not (f == "b" and stand["oberflaeche_b"]
                      and (g.endswith("_av") or g in ("bio_perct", "ta2m")))}
                return {"groessen": gs, "zeiten": {"xy": t, "av": t},
                        "art": {g: "av" if g.endswith("_av") else "xy" for g in gs},
                        "experte": [roh], "tiefe": False}

            def feld(_, f, g, zeit):
                stand["felder"] += 1
                if g not in meta(None, f)["groessen"]:
                    raise ValueError(f"{f}: {g} fehlt")
                t = meta(None, f)["zeiten"]["av" if g.endswith("_av") else "xy"][zeit]
                return np.full((20, 30), 34.0 if f == "a" else 32.0), t

            schnitt_lesen = server.schnitte.feld
            def schnitt(*a, **kw):
                stand['schnitte'] += 1
                return schnitt_lesen(*a, **kw)

            skript = """<script>window.addEventListener('error',e=>{if(document.body&&!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message});</script><script>(async()=>{try{
              const ok=(v,m)=>{if(!v)throw Error(m)};
              let kopie='';Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{kopie=t}}});
              async function ablesen(c,erwartet){const r=c.getBoundingClientRect(),e={clientX:r.left+r.width/2,clientY:r.top+r.height/2};
                c.dispatchEvent(new PointerEvent('pointermove',{...e,bubbles:true}));const t=$('kartenwert-tooltip');
                ok(t&&!t.hidden&&t.textContent.includes('X =')&&t.textContent.includes('Y ='),'Position nicht sichtbar: '+c.id);
                ok(t.textContent.includes(erwartet),'Ablesung falsch: '+t.textContent);
                if(c.id!=='karte')ok(t.textContent.includes('Ost =')&&t.textContent.includes('Nord =')&&t.textContent.includes('EPSG:25832'),'Projizierte Koordinate fehlt: '+c.id);
                const vorher=messpunkte.length;c.dispatchEvent(new PointerEvent('pointerdown',{...e,button:2,bubbles:true}));c.dispatchEvent(new PointerEvent('pointerup',{...e,button:2,bubbles:true}));
                let blockiert=false;await c.oncontextmenu({...e,preventDefault:()=>blockiert=true});
                ok(blockiert&&kopie.includes(erwartet)&&kopie.includes('X ='),'Zwischenablage fehlt: '+c.id);ok(messpunkte.length===vorher,'Rechtsklick setzt Messpunkt');
                c.dispatchEvent(new PointerEvent('pointerleave'));ok(t.hidden,'Tooltip bleibt nach Verlassen sichtbar');
              }
              for(let i=0;i<150&&(!Z||!$('efall').value);i++)await new Promise(r=>setTimeout(r,20));
              ok(Z,'Standort fehlt: '+$('status').textContent);
              $('standort').value='hof';await laden('ist');
              ok((await api('/api/profil')).admin,'Testbrowser hat keine Adminrechte');
              ok(!$('stufebox').classList.contains('profil-weg')&&KCProfil.stufen().length===3,'Admin-Stufenwahl gesperrt');
              ok(!$('kartenwerte_an').closest('header')&&$('kartenwerte_an').closest('.links'),'Werteschalter gehört zu den Kartenwerkzeugen');
              const spalten=['links','mitte','rechts'],positionen=()=>spalten.map(k=>document.querySelector('.'+k).getBoundingClientRect());
              let pos=positionen();ok(pos[0].right<pos[1].left&&pos[1].right<pos[2].left,'Spalten nicht Hof – Simulation – Ergebnisse');
              ok(!document.querySelector('header .felderwahl')&&spalten.every(k=>document.querySelector('.'+k+'>.klapp')&&document.querySelector('.'+k+'>.griff')),'Spalten nicht über Klappknopf und Griff schaltbar');
              for(let maske=1;maske<8;maske++){
                FELDER=Object.fromEntries(spalten.map((k,i)=>[k,!!(maske&(1<<i))]));felderSetzen();pos=positionen();
                ok(pos[0].right<pos[1].left&&pos[1].right<pos[2].left,'Einklappen vertauscht Spalten: '+maske);
                spalten.forEach((k,i)=>{if(!FELDER[k])ok(Math.abs(pos[i].width-30)<1,'Eingeklappte Breite falsch: '+k)});
              }
              FELDER={links:true,rechts:true,mitte:true};felderSetzen();
              FELDER.mitte=false;felderSetzen();
              const tr=document.querySelector('[data-t="1"]'),breite=positionen()[0].width;
              ok(tr.getClientRects().length&&document.querySelector('[data-t="2"]').classList.contains('weg'),'Trenner fehlt bei eingeklappter Simulation');
              tr.setPointerCapture=()=>{};
              tr.dispatchEvent(new PointerEvent('pointerdown',{button:0,clientX:breite,pointerId:1}));
              tr.dispatchEvent(new PointerEvent('pointermove',{clientX:breite+70,pointerId:1}));
              tr.dispatchEvent(new PointerEvent('pointerup',{pointerId:1}));
              ok(Math.abs(positionen()[0].width-breite-70)<2,'Kartenbreite folgt dem Ziehen nicht');
              tr.dispatchEvent(new MouseEvent('dblclick'));
              ok(Math.abs(positionen()[0].width-breite)<2,'Doppelklick setzt Kartenbreite nicht zurück');
              FELDER.mitte=true;felderSetzen();
              const rahmen=document.createElement('iframe');rahmen.style.width='1000px';rahmen.style.height='400px';
              rahmen.srcdoc='<style>'+document.querySelector('style').textContent+'</style><main><div class="links">Hof</div><div class="trenner" data-t="1"></div><div class="mitte panel">Steuerung</div><div class="trenner" data-t="2"></div><div class="rechts">Ergebnisse</div></main>';
              await new Promise(r=>{rahmen.onload=r;document.body.appendChild(rahmen)});
              const imRahmen=(s)=>rahmen.contentDocument.querySelector(s);
              const klein=k=>imRahmen('.'+k).getBoundingClientRect();
              // ab 821 px immer nebeneinander, kein Umbruch mehr bei geöffneter Mitte (creu 27.12.2026, 0c900f6)
              ok(klein('mitte').left>=klein('links').right&&klein('rechts').left>=klein('mitte').right&&Math.abs(klein('rechts').top-klein('links').top)<1,'Spalten bei geöffneter Mitte nicht nebeneinander');
              // Raster wie felderSetzen (spaltenVorlage seit 0c900f6): ab 821 px als Stil, bis 820 px aus dem Stylesheet
              imRahmen('.mitte').classList.add('zu');imRahmen('[data-t="2"]').classList.add('weg');
              imRahmen('main').style.gridTemplateColumns=spaltenVorlage({links:true,mitte:false,rechts:true},{}).vorlage;
              await new Promise(r=>setTimeout(r,30));
              ok(imRahmen('[data-t="1"]').getBoundingClientRect().width===TRENNER_PX&&klein('rechts').left>=klein('mitte').right,'Karte und Ergebnisse fehlen nebeneinander');
              rahmen.style.width='700px';imRahmen('main').style.removeProperty('grid-template-columns');await new Promise(r=>setTimeout(r,30));
              ok(!imRahmen('[data-t="1"]').getClientRects().length&&klein('mitte').top>=klein('links').bottom&&klein('rechts').top>=klein('mitte').bottom,'Schmale Ansicht bleibt nicht gestapelt');
              rahmen.remove();
              stufeSetzen('einfach');await ergebnisseLaden(false);
              ok(!$('mpdetails').open&&$('mpinhalt').hidden,'Leerer Tagesgang sichtbar');
              ok($('mpdetails').querySelector('summary').textContent.includes('Messpunkten'),'Hinweis zum Tagesgang fehlt');
              ok($('schnittdetails').querySelector('summary').textContent.includes('senkrechten'),'Hinweis zum räumlichen Schnitt fehlt');
              mpHinzufuegen({name:'P1',i:1,j:1});reiheZeichnen();
              ok($('mpdetails').open&&!$('mpinhalt').hidden,'Erster Punkt öffnet den Tagesgang nicht');
              await reiheLaden();
              const grafik=$('mpgrafik'),regler=$('ezeit');
              const ziel=ganglinienZeitfeld;
              ok(grafik.classList.contains('zeitwaehler')&&ziel,'Zeitmarke im Tagesgang fehlt');
              ok(Math.abs(grafik.width-grafik.clientWidth*devicePixelRatio)<2,'Zeichenfläche folgt nicht der Pixeldichte');
              grafik.setPointerCapture=()=>{};
              const gr=grafik.getBoundingClientRect(),zeigereignis=(typ,x)=>new PointerEvent(typ,{
                pointerId:1,button:0,clientX:gr.left+grafik.clientLeft+x*grafik.clientWidth/MP_GRAFIK.breite,
                clientY:gr.top+grafik.clientTop+(ziel.oben+10)*grafik.clientHeight/MP_GRAFIK.hoehe});
              const zeitVorher=regler.value,felderVor=(await api('/__ergebnis_test_stand')).felder;
              const zielX=+zeitVorher===0?ziel.rechts-1:ziel.links+1,zeitwechsel=regler.onchange;
              let nachladen;regler.onchange=()=>{nachladen=zeitwechsel()};
              grafik.dispatchEvent(zeigereignis('pointerdown',zielX));
              ok(regler.value!==zeitVorher&&(await api('/__ergebnis_test_stand')).felder===felderVor,'Zeitwahl beim Ziehen lädt Karten');
              grafik.dispatchEvent(zeigereignis('pointerup',zielX));
              await nachladen;regler.onchange=zeitwechsel;
              ok((await api('/__ergebnis_test_stand')).felder>felderVor,'Kartenzeit wird nach Loslassen nicht geladen');
              regler.value=zeitVorher;await regler.onchange();
              messpunkte=[];mpSpeichern();await reiheLaden();$('mpdetails').open=false;
              const gruppen=()=>[...$('ezkarten').querySelectorAll('details')];
              const gruppe=name=>gruppen().find(e=>e.firstElementChild.textContent===name);
              async function klappen(name,offen){
                const panel=gruppe(name);ok(panel,'Ergebnisgruppe fehlt: '+name);
                panel.open=offen;await panel.ontoggle();
              }
              ok(gruppen().length&&gruppen().every(e=>!e.open),'Geschlossene Ergebnisgruppen im einfachen Modus fehlen');
              ok(!einzelFelder.length,'Geschlossene Ergebnisgruppen lesen Karten');
              const raw='roh|xy|theta_xy|0';
              ok(!$('rohfelder').hidden&&!$('rohfelder').open,'Originalfelder fehlen oder sind voreingestellt geöffnet');
              ok(![...$('ansicht').options,...$('mpgroesse').options].some(o=>o.value.includes('roh|')),'Originalfelder stehen in der Standardauswahl');
              const vorRoh=(await api('/__ergebnis_test_stand')).felder;
              $('rohfelder').open=true;await $('rohfelder').ontoggle();
              ok((await api('/__ergebnis_test_stand')).felder===vorRoh,'Box ohne Auswahl lädt Felder');
              $('rohauswahl').value=raw;await $('rohauswahl').onchange();
              ok($('rohkarte').querySelectorAll('canvas').length===1,'Gewähltes Originalfeld fehlt');
              ok($('rohkarte').textContent.includes('34.0 K'),'Originaleinheit in der Legende fehlt');
              $('rohfelder').open=false;await $('rohfelder').ontoggle();
              await klappen('Luft',true);
              ok(einzelFelder.some(e=>e.g==='wind'&&e.feld),'Windkarte im einfachen Modus fehlt');
              ok($('einzelkarten').children.length===3,'Einfacher Modus hat nicht genau drei Kartenplätze');
              ok(getComputedStyle($('schnittpanel')).display==='none','Schnittpanel im einfachen Modus sichtbar');
              stufeSetzen('forschung');await ergebnisseLaden(false);
              ok(!$('schnittdetails').open,'Schnittbereich soll anfangs eingeklappt sein');
              ok($('schnittpanel').getBoundingClientRect().top<$('mpdetails').getBoundingClientRect().top&&$('schnittpanel').getBoundingClientRect().top<$('einzelkarten').getBoundingClientRect().top,'Schnittauswahl nicht oberhalb der Grafiken');
              const zugeklappt=(await api('/__ergebnis_test_stand')).schnitte;
              await KCSchnitte.aktualisieren();ok((await api('/__ergebnis_test_stand')).schnitte===zugeklappt,'Eingeklappter Schnitt liest Felder');
              $('schnittdetails').open=true;await new Promise(r=>setTimeout(r,0));await KCSchnitte.aktualisieren();
              ok(!$('schnittposition').disabled&&getComputedStyle($('schnittgrafik')).display!=='none','3D-Schnitt einer fertigen LES fehlt');
              await ablesen($('schnittgrafik'),'Z =');
              ok([...$('schnittposition').options].map(o=>+o.value).join('|')==='0.5|1.5|25|26','Z-Auswahl unterschlägt gespeicherte Höhen über 25 m');
              $('schnittachse').value='y';await $('schnittachse').onchange();
              await ablesen($('schnittgrafik'),'Z =');
              ok($('schnittposition').options.length===20&&$('schnitthinweis').textContent.includes('Y ='),'XZ-Auswahl dünnt Y aus oder fehlt');
              $('schnittachse').value='x';await $('schnittachse').onchange();
              await ablesen($('schnittgrafik'),'Z =');
              ok($('schnittposition').options.length===30&&$('schnitthinweis').textContent.includes('X ='),'YZ-Auswahl dünnt X aus oder fehlt');
              $('schnittachse').value='z';await $('schnittachse').onchange();$('schnittposition').value='26';await $('schnittposition').onchange();
              ok($('schnitthinweis').textContent.includes('Z = 26 m'),'Gewählte Schnitthöhe über 25 m nicht angewendet');
              const schnittzahl=(await api('/__ergebnis_test_stand')).schnitte;await faelleLaden(false);
              ok((await api('/__ergebnis_test_stand')).schnitte===schnittzahl,'Statusabfrage hat 3D-Felder nachgeladen');
              $('schnittdetails').open=false;await new Promise(r=>setTimeout(r,0));await KCSchnitte.aktualisieren();
              ok((await api('/__ergebnis_test_stand')).schnitte===schnittzahl,'Zuklappen liest neue Felder');
              $('schnittdetails').open=true;await new Promise(r=>setTimeout(r,0));await KCSchnitte.aktualisieren();
              ok(gruppe('Luft').open&&einzelFelder.some(e=>e.g==='wind'&&e.feld),'Luftgruppe nach Moduswechsel geschlossen');
              await klappen('Komfort',true);
              ok(einzelFelder.some(e=>e.g==='bio_perct'&&e.feld),'Zusätzliche PT-Karte fehlt');
              ok([...$('ezkarten').children].map(e=>e.firstElementChild.textContent).join('|')==='Komfort|Luft|Energiebilanz','Zusatzkarten folgen nicht der Gruppenwahl');
              ok(!einzelFelder.some(e=>e.g==='utci'||e.g==='utci_av'),'UTCI doppelt in Zusatzkarten');
              ok(felder.utci.g==='utci_av'&&felder.mrt.g==='bio_mrt_av','Vorhandene Mittelwertregel verändert');
              $('emittel').checked=false;await $('emittel').onchange();
              ok(felder.utci.g==='utci'&&felder.mrt.g==='bio_mrt','Momentanwertauswahl verändert');
              $('emittel').checked=true;await $('emittel').onchange();
              await klappen('Komfort',false);
              await ergebnisseLaden(false);
              ok(!einzelFelder.some(e=>e.g==='bio_perct')&&felder.utci,'Geschlossene Gruppe lädt neu oder entfernt Hauptkarte');
              await klappen('Komfort',true);
              await ablesen(einzelFelder.find(e=>e.g==='wind').c,'m/s');
              await ablesen($('karte_ofl'),'°C');await ablesen($('karte'),'EPSG:25832');
              $('kartenwerte_an').checked=false;$('kartenwerte_an').onchange();ok([...document.querySelectorAll('[data-kartenwerte]')].every(e=>!e.checked),'Kartenschalter sind nicht synchron');
              const r=$('karte_ofl').getBoundingClientRect(),pe={clientX:r.left+r.width/2,clientY:r.top+r.height/2};
              $('karte_ofl').dispatchEvent(new PointerEvent('pointermove',pe));ok($('kartenwert-tooltip').hidden,'Schalter blendet Tooltip nicht aus');
              await $('karte_ofl').oncontextmenu({...pe,preventDefault:()=>{}});ok(kopie.includes('Ost ='),'Kopieren ist mit abgeschalteter Ablesung gesperrt');
              $('kartenwerte_an').checked=true;$('kartenwerte_an').onchange();
              const setzeOriginal=setze,werkzeugOriginal=werkzeug;let gesetzt=0;setze=()=>gesetzt++;werkzeug='rechteck';
              $('karte').dispatchEvent(new PointerEvent('pointerdown',{button:2,bubbles:true}));setze=setzeOriginal;werkzeug=werkzeugOriginal;
              ok(!gesetzt,'Rechtsklick zeichnet Maßnahme');
              werkzeug='rechteck';const hr=$('karte').getBoundingClientRect();$('karte').dispatchEvent(new PointerEvent('pointermove',{clientX:hr.left+hr.width/2,clientY:hr.top+hr.height/2}));
              ok($('kartenwert-tooltip').hidden,'Tooltip behindert Digitalisierung');werkzeug=werkzeugOriginal;
              ok(ortszeitJetzt()===15,'Startzeit ist nicht 15 Uhr');
              for(const k of ['utci','mrt','ofl']){
                ok(felder[k]&&felder[k].feld[0][0]===34,'Admin-Feld fehlt: '+k);
                ok($('ergebniskarte_'+k).getClientRects().length,'Karte nach Zoom versteckt: '+k);
              }
              ok([...document.querySelectorAll('.kartengitter .zoomrahmen')].filter(z=>z.clientWidth>0).every(z=>{const a=z.getBoundingClientRect(),b=z.querySelector('.zoomknoepfe').getBoundingClientRect();return b.left>=a.left-1&&b.right<=a.right+1}),'Bedienleiste ragt über kleine Karte hinaus');
              $('k1art').value='pt';await $('k1art').onchange();
              ok(felder.utci.g==='bio_perct','PT fehlt');
              $('k1art').value='utci';await $('k1art').onchange();
              let sv,vg;const svOriginal=svZeigen,vgOriginal=vgZeigen;
              svZeigen=(...a)=>(sv=svOriginal(...a));vgZeigen=(...a)=>(vg=vgOriginal(...a));
              const anzahl=async()=>(await api('/__ergebnis_test_stand')).felder;
              let n=await anzahl();
              document.querySelector('[data-r="simulationen"]').click();await sv;
              ok(!$('svhinweis').textContent.includes('Achtung:'),'Ist gegen Maßnahme warnt trotz gleicher Rechenbedingungen');
              ok(await anzahl()===n,'Nicht vorhandene 15-Uhr-Ausgabe angefordert');
              ok($('svkarten').textContent.includes('noch nicht verfügbar'),'Wartehinweis fehlt');
              ok(getComputedStyle($('svhinweis')).color==='rgb(180, 35, 24)'&&getComputedStyle($('svhinweis'),'::before').content.includes('⚠'),'Warnfarbe oder Warnsymbol fehlt');
              ok($('svkarten').textContent.includes('UTCI')&&$('svkarten').textContent.includes('PT')&&$('svkarten').textContent.includes('T_mrt'),'Analyseüberschriften verschwunden');
              document.querySelector('[data-r="massnahmen"]').click();await vg;
              ok($('vggitter').textContent.includes('plan')&&$('vggitter').textContent.includes('noch nicht verfügbar'),'Maßnahmenvergleich verschwindet bei fehlender Uhrzeit');
              await post('/__ergebnis_test_fortschritt',{});n=await anzahl();
              const vorher=$('vggitter').innerHTML;await faelleLaden(false);
              ok(await anzahl()===n&&$('vggitter').innerHTML===vorher,'Status hat Karten nachgeladen');
              ok(ortszeitJetzt()===15,'Status hat Uhrzeit verschoben');
              await $('vgzeigen').onclick();
              ok($('vggitter').querySelector('canvas'),'Manuelles Neuladen zeigt keine Maßnahmenkarte');
              await ablesen($('vgk0'),'Unterschied');
              ok(kopie.includes(' K'),'Temperaturdifferenz ohne K');
              ok($('vgl0').textContent.includes('-2.00'),'Maßnahmendifferenz muss Variante minus Basis sein');
              n=await anzahl();document.querySelector('[data-r="simulationen"]').click();await sv;
              ok(await anzahl()>n,'Reiterwechsel lädt Vergleich nicht');
              await ablesen($('sva0'),'Fall a');await ablesen($('svb0'),'Fall b');await ablesen($('svd0'),'A a − B b');
              ok(kopie.includes(' K'),'A/B-Temperaturdifferenz ohne K');
              ok($('svkarten').querySelectorAll('canvas').length===21,'Vergleichsgruppen unvollständig');
              const reihenfolge=[...$('svkarten').children].map(e=>e.querySelector('h3').firstChild.textContent.trim());
              // Wind mit der Höhe der verwendeten Quelle aus ergebnisse.feldtitel (B18, 26a52a0, creu 29.12.2026)
              ok(reihenfolge.join('|')==='PT (°C)|UTCI (°C)|T_mrt (°C)|Oberflächentemperatur (°C)|Wind 1,5 m (m/s)|Lufttemperatur (°C)|Strahlungsbilanz (W/m²)','Vergleichskarten folgen nicht der Gruppenwahl: '+reihenfolge.join('|'));
              const tabellenfolge=[...$('svtabelle').querySelectorAll('tr')].slice(1).map(e=>e.firstElementChild.textContent);
              ok(tabellenfolge.join('|')===reihenfolge.join('|'),'Tabellen- und Kartenreihenfolge verschieden');
              ok(!$('svhinweis').classList.contains('warn')&&getComputedStyle($('svhinweis'),'::before').content==='none','Normale Vergleichsangaben als Warnung markiert');
              const partner=faelle.find(f=>f.fall==='b');partner.modus='oberflaeche';await svZeigen();
              ok($('svhinweis').classList.contains('warn')&&getComputedStyle($('svhinweis'),'::before').content.includes('⚠'),'Physikunterschied ohne Warnsymbol');
              partner.modus='les';await svZeigen();
              ok($('svtabelle').textContent.includes('2.00'),'Simulationsdifferenz muss A minus B sein');
              n=await anzahl();$('svb').onchange();await sv;ok(await anzahl()>n,'Vergleichswechsel lädt nicht');
              await post('/__ergebnis_test_oberflaeche',{});await faelleLaden(false);await $('svladen').onclick();
              const vergleichskarten=[...$('svkarten').children];
              ok(vergleichskarten.some(e=>e.querySelector('h3').textContent.includes('UTCI')&&e.querySelectorAll('canvas').length===3),'UTCI beim Vergleich LES-Mittel gegen Oberfläche ausgeblendet');
              ok(vergleichskarten.some(e=>e.querySelector('h3').textContent.includes('T_mrt')&&e.querySelectorAll('canvas').length===3),'T_mrt beim Vergleich LES-Mittel gegen Oberfläche ausgeblendet');
              ok(!vergleichskarten.some(e=>e.querySelector('h3').textContent.includes('PT (')),'Fehlende PT durch andere Größe ersetzt');
              ok([...$('svkarten').querySelectorAll('.hint')].filter(e=>e.textContent==='B · Momentanwert').length===2,'Abweichender Zeitbezug für UTCI/T_mrt nicht beschriftet');
              messpunkte=[{name:'P1',i:1,j:1}];$('mpgroesse').value='utci_av';reiheSchluessel='';await reiheLaden();
              ok(reihe&&reihe.vergleich&&reihe.vergleich.werte[0][0]===32,'UTCI-Tagesgang von B ausgeblendet');
              ok($('mphinweis').textContent.includes('Momentanwerte'),'Zeitbezug des Tagesgangs nicht sichtbar');
              document.querySelector('[data-r="einzeln"]').click();await ergebnisseLaden(false);
              ok(!document.getElementById('evergleich')&&!document.getElementById('eanzeige'),'Vergleichssteuerung noch in Einzelansicht');
              ok(vergleichFall()===''&&!diffAn()&&felder.utci&&!felder.utci.differenz,'Einzelansicht verwendet einen Vergleich');
              ok(reihe&&!reihe.vergleich,'Tagesgang in Einzelansicht verwendet einen Vergleich');
              messpunkte=[];await ergebnisseLaden(false);
              reiterSetzen('massnahmen',true);$('vgbasis').value='b';vgListen(metaCache.a);$('vggroesse').value='utci_av';
              document.querySelector('#vgwahl input[value="a"]').checked=true;await vgZeigen();
              ok($('vggitter').querySelector('canvas')&&$('vghinweis').textContent.includes('Basis: Momentanwert.'),'Maßnahmenvergleich verwendet vorhandene Basiszuordnung nicht');
              ok($('vgl0').textContent.includes('+2.00'),'Maßnahmenvergleich verändert Differenzrichtung');
              document.querySelector('[data-r="einzeln"]').click();
              $('efall').value='b';n=await anzahl();await $('efall').onchange();
              ok(await anzahl()>n&&felder.utci.feld[0][0]===32,'Simulationswechsel lädt nicht');
              ok($('schnittposition').disabled&&getComputedStyle($('schnittgrafik')).display==='none','Laufender Fall zeigt räumlichen Schnitt');
              ok($('schnitthinweis').textContent.includes('Oberflächenmodus'),'Konkreter Sperrgrund für Oberflächenmodus fehlt');
              const lauf=faelle.find(f=>f.fall==='b');lauf.modus='les';await KCSchnitte.aktualisieren();
              ok($('schnitthinweis').textContent.includes('Status „läuft“'),'Konkreter Sperrgrund für laufende LES fehlt');
              lauf.modus='oberflaeche';await KCSchnitte.aktualisieren();
              const eingeschraenkt=await api('/api/profil');eingeschraenkt.admin=false;
              ok(eingeschraenkt.profil===null,'Admin ohne Ansicht erhält ein Profil');
              eingeschraenkt.profil=structuredClone((await api('/api/admin/profile')).konfiguration.profile.unterricht);
              eingeschraenkt.profil.unterricht.auswertungen=['utci','pt','mrt','ofl'];
              eingeschraenkt.stufe='unterricht';eingeschraenkt.stufen=['unterricht'];
              KCProfil._setzen(eingeschraenkt);KCProfil.anwenden();stufeSetzen('forschung');await ergebnisseLaden(false);
              ok(!document.body.classList.contains('stufe-forschung')&&$('stufebox').classList.contains('profil-weg'),'Profil lässt Forschung zu');
              ok(!gruppe('Luft')&&!gruppe('Energiebilanz')&&$('rohfelder').hidden,'Nicht freigegebene Ergebnisgruppen sichtbar');
              ok(['utci','mrt','ofl'].every(k=>$('ergebniskarte_'+k).getClientRects().length),'Dreieransicht unter eingeschränktem Profil fehlt');
              await KCProfil.laden();KCProfil.anwenden();
              ok($('profilname').textContent==='Admin','Titelleiste des Admins ohne Profil: '+$('profilname').textContent);
              document.body.dataset.test='PASS';
            }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""

            async def seite():
                r = HTMLResponse((server.STATIC / "index.html").read_text().replace("</body>", skript + "</body>"))
                r.set_cookie(profile.COOKIE, profile.admin_cookie(), httponly=True, samesite="strict")
                return r

            async def fortschritt():
                stand["bis"] = 6
                return {"ok": True}

            async def oberflaeche():
                stand["oberflaeche_b"] = True
                liste[1]["modus"] = "oberflaeche"
                return {"ok": True}

            server.app.add_api_route("/__ergebnis_test", seite)
            server.app.add_api_route("/__ergebnis_test_stand", lambda: dict(stand))
            server.app.add_api_route("/__ergebnis_test_fortschritt", fortschritt, methods=["POST"])
            server.app.add_api_route("/__ergebnis_test_oberflaeche", oberflaeche, methods=["POST"])
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            webserver = uvicorn.Server(uvicorn.Config(server.app, log_level="error", access_log=False, lifespan="off"))
            with fall.browser_angemeldet(), \
                 patch.object(fall.sp, "faelle", return_value=liste), \
                 patch.object(fall.sp, "gattungen", return_value=[]), \
                 patch.object(server.ergebnisse, "meta", side_effect=meta), \
                 patch.object(server.ergebnisse, "feld", side_effect=feld), \
                 patch.object(server.schnitte, "feld", side_effect=schnitt):
                thread = threading.Thread(target=webserver.run, kwargs={"sockets": [sock]}, daemon=True)
                thread.start()
                for _ in range(100):
                    if webserver.started:
                        break
                    time.sleep(0.02)
                self.assertTrue(webserver.started)
                r = subprocess.run([shutil.which("google-chrome") or shutil.which("chromium"),
                                    "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox", "--disable-gpu", "--disable-background-networking",
                                    "--disable-component-update", "--disable-sync", "--no-first-run", "--no-default-browser-check",
                                    f"--user-data-dir={fall.r / 'chrome_ergebnis'}", "--window-size=1800,1100", "--dump-dom", "--virtual-time-budget=15000",
                                    f"http://127.0.0.1:{port}/__ergebnis_test#standort=hof&vergleich=b&anzeige=diff&reiter=einzeln"],
                                   capture_output=True, text=True, timeout=35)
                self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                self.assertIsNotNone(marke, r.stdout[-1500:])
                self.assertEqual(html.unescape(marke[1]), "PASS")
        finally:
            if webserver:
                webserver.should_exit = True
            if thread:
                thread.join(timeout=3)
            if sock:
                sock.close()
            server.app.router.routes[:] = routen
            fall.tearDown()
            ProfilAPI.tearDownClass()

    @unittest.skipUnless(shutil.which("node"), "Node fehlt")
    def test_status_und_aktive_wechsel(self):
        r = subprocess.run([shutil.which("node"), str(WEB / "tests/test_ergebnis_ui.js")],
                           capture_output=True, text=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    @unittest.skipUnless(shutil.which("google-chrome") or shutil.which("chromium"), "Chrome/Chromium fehlt")
    def test_geschlossene_dropdowns_bleiben_im_panel(self):
        quelle = (WEB / "klimacheck_web/static/index.html").read_text()
        css = re.search(r"<style>(.*?)</style>", quelle, re.S)[1]
        lang = "UTCI (°C) – nachberechnet, Luft und Wind vorgegeben: nur relativ; " * 3
        felder = "".join(f'<section class="panel" id="p{i}" style="width:{w}px"><div class="row">'
                          f'<label>Simulation <select id="s{i}"><option>{lang}</option></select></label></div>'
                          f'<div class="row"><b>Tagesgang</b><select id="g{i}"><option>{lang}</option></select></div></section>'
                          for i, w in enumerate((200, 360, 760)))
        js = """<script>document.body.dataset.test=JSON.stringify([0,1,2].map(i=>{
          const p=document.getElementById('p'+i).getBoundingClientRect();
          return ['s','g'].map(k=>{const s=document.getElementById(k+i).getBoundingClientRect();return s.left>=p.left&&s.right<=p.right});
        }).flat());</script>"""
        seite = f'<html><head><meta charset="utf-8"><style>{css}</style></head><body>{felder}{js}</body></html>'
        with tempfile.TemporaryDirectory(prefix="kc-dropdown-") as d:
            cmd = [shutil.which("google-chrome") or shutil.which("chromium"), "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox",
                   "--disable-gpu", "--disable-background-networking", "--disable-component-update", "--disable-sync",
                   "--no-first-run", "--no-default-browser-check", f"--user-data-dir={d}", "--dump-dom",
                   "data:text/html;base64," + base64.b64encode(seite.encode()).decode()]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr[-1000:])
        m = re.search(r'data-test="([^"]+)"', r.stdout)
        self.assertIsNotNone(m, r.stdout[-1000:])
        self.assertEqual(json.loads(html.unescape(m[1])), [True] * 6)
