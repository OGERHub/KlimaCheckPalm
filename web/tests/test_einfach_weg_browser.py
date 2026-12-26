"""Browserprüfung des Wegs in der Stufe Einfach mit einem SuS-Zugang (Teil 4b-1b Punkt 6, creu 26.12.2026).

Echte Oberfläche und API mit Testdaten; Bau, Start, Laufstand und Ergebnisse sind Attrappen (kein PALM). Weg: Gebiet,
neue Idee, Belag ändern, Baum setzen, berechnen, Stand (wartet, läuft), fertig, vergleichen mit dem Ist, freigeben.
Auf der Seite steht dabei nach keinem Schritt sichtbar „Rezept“, „Fall“ oder „LES“. Je 1280 und 360 px. Dazu Punkt 5: nach
dem Neuladen zeigt die Seite einen eigenen wartenden Lauf wieder in einfachen Worten. Korrektur C zu 4b-2: eine
gescheiterte Standabfrage beendet die Anzeige nicht, dieselbe Meldung wird nicht wiederholt.
"""
import asyncio
import html
import json
import re
import shutil
import socket
import subprocess
import threading
import time
import unittest
from unittest.mock import patch

import numpy as np

PW = "Startpasswort!9"
IST = "kc_hof_ist_ofl_v0_2_0_1"

SKRIPT = """<script>window.addEventListener('error',e=>{if(document.body&&!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message});</script><script>(async()=>{try{
  const ok=(v,m)=>{if(!v){document.body.dataset.test='FEHLER: '+m;throw Error(m)}};
  const warte=async(f,m,n=400)=>{for(let i=0;i<n&&!f();i++)await new Promise(r=>setTimeout(r,30));ok(f(),m+' · '+$('status').textContent)};
  const sichtbar=e=>!!e&&e.getClientRects().length>0;
  // nirgends sichtbar „Rezept“, „Fall“ oder „LES“ (innerText enthält nur Gezeichnetes); kein waagerechter Überlauf
  const VERBOTEN=/Rezept|Fall|\\bLES\\b/g;
  const funde=t=>[...t.matchAll(VERBOTEN)].map(x=>t.slice(Math.max(0,x.index-40),x.index+40).replace(/\\s+/g,' '));
  const ansehen=schritt=>{const f=funde(document.body.innerText);ok(!f.length,schritt+': sichtbar: '+f.join(' ‖ '));
   ok(document.documentElement.scrollWidth<=window.innerWidth+1,schritt+': Überlauf '+document.documentElement.scrollWidth+' > '+window.innerWidth)};
  // Korrektur C zu 4b-2: die erste Standabfrage scheitert am Netz; die Anzeige läuft mit der nächsten weiter
  let netzfehler=0;const fetchAlt=window.fetch;
  window.fetch=(u,o)=>{if(!netzfehler&&String(u).startsWith('/api/lauf?fall=')){netzfehler++;return Promise.reject(new TypeError('Failed to fetch'))}return fetchAlt(u,o)};
  const gesehen=[];new MutationObserver(()=>gesehen.push($('status').textContent)).observe($('status'),{childList:true,characterData:true,subtree:true});
  // Gebiet
  await warte(()=>Z,'Projekt nicht geladen');
  ok(stufeAktuell()==='einfach'&&document.body.classList.contains('kc-entdecken'),'nicht in Einfach');
  ok(Z.standort==='hof','Gebiet fehlt');ansehen('Gebiet');
  // neue Idee mit Umlauten und Leerzeichen; Typ, Tags und Namensregel nicht sichtbar
  $('s_szenario').closest('details').open=true;
  ok(sichtbar($('szneueidee'))&&!sichtbar($('szneueinstellungen'))&&!sichtbar($('szversionskopie')),'Neue Idee nicht sichtbar oder Typ/Tags sichtbar');
  ok(!document.body.innerText.includes('a–z'),'Namensregel sichtbar');
  $('szideename').value='Bäume am Zaun';$('szideekopie').value='ist';$('szideeneu').click();
  await warte(()=>Z.szenario==='baeume_am_zaun','Idee nicht angelegt');
  ok(Z.szenario_titel.baeume_am_zaun==='Bäume am Zaun'&&$('szenario').selectedOptions[0].textContent.includes('Bäume am Zaun'),'Name der Idee fehlt');
  ansehen('neue Idee');
  // Belag ändern und Baum setzen wie ein Klick auf die Karte
  werkzeugWahl('rechteck');ok(await setze(belagsMassnahme('belag',{rechteck:[1002,2002,1006,2006]})),'Belag nicht gesetzt');
  werkzeugWahl('baum');ok(await setze(baumMassnahme(1015,2010)),'Baum nicht gesetzt');
  ok(Z.massnahmen.length===2,'Maßnahmen fehlen: '+Z.massnahmen.length);ansehen('Maßnahmen');
  // berechnen im Formular der Stufe Einfach
  simulationSeite('simulation-planung');
  await warte(()=>document.getElementById('fallformular'),'Formular fehlt');
  const ff=$('fallformular'),sz=ff.querySelector('#ff-szenario');
  await warte(()=>[...sz.options].some(o=>o.value==='baeume_am_zaun'),'Idee nicht im Formular');
  sz.value='baeume_am_zaun';sz.dispatchEvent(new Event('change'));
  ff.querySelector('#ff-tab-pruefen').click();ansehen('Prüfen');
  const knopf=ff.querySelector('#ff-speichern');ok(sichtbar(knopf)&&knopf.textContent==='Meine Idee berechnen','Knopf: '+knopf.textContent);
  knopf.click();
  // Stand in einfachen Worten, dann fertig
  await warte(()=>gesehen.some(t=>t.includes('wartet')),'Stand wartet fehlt',1000);ansehen('wartet');
  await warte(()=>/^Fertig/.test($('status').textContent),'nicht fertig',3000);
  ok(gesehen.some(t=>t.includes('wartet. Vor ihr sind noch 1 andere dran'))&&gesehen.some(t=>t.includes('läuft')),'Stand nicht gezeigt: '+gesehen.join(' | '));
  ok(!gesehen.some(t=>funde(t).length),'Stand mit verbotenem Wort: '+gesehen.join(' | '));
  // Die Laufliste folgt der Statuszeile mit eigener Abfrage: auf ihren aktualisierten Stand warten (Nachtrag 8)
  await warte(()=>faelle.some(f=>f.szenario_name==='baeume_am_zaun'&&f.status?.zustand==='fertig')&&!/läuft/.test($('faelle').innerText),'Laufliste nicht aktualisiert: '+$('faelle').innerText.slice(0,200),1000);
  ansehen('fertig');
  ok(netzfehler===1,'Netzfehler nicht ausgelöst');
  // dieselbe Meldung wird nicht erneut gesetzt (kein zweimal gleicher Stand hintereinander)
  const stand=gesehen.filter(t=>/wartet|läuft/.test(t));ok(stand.every((t,i)=>i===0||t!==stand[i-1]),'Meldung wiederholt: '+stand.join(' | '));
  // vergleichen mit dem Ist
  await faelleLaden();
  ff.querySelector('#ff-aktion-vergleichen').click();
  await warte(()=>$('vgbasis').value==='"""+IST+"""','Vergleich nicht geöffnet');
  ok(faelle.find(f=>f.fall===$('efall').value)?.szenario_name==='baeume_am_zaun','Vergleich nicht mit der Idee');
  ansehen('Vergleich');
  // freigeben
  $('szfreigabe').checked=true;$('szfreigabe').dispatchEvent(new Event('change'));
  await warte(()=>Z.szenario_organisation?.baeume_am_zaun?.freigegeben===true,'nicht freigegeben');
  ansehen('freigegeben');
  // Phase einer Oberflächenrechnung heißt „Oberfläche“, nicht „LES“ (laufText, Nachtrag 8)
  const phase=laufText({phase:'oberflaeche',anteil:0.5,ortszeit_h:12,rest_h:null,vorlauf:false});
  ok(phase.includes('Oberfläche 50 %')&&!funde(phase).length,'Phase: '+phase);
  document.body.dataset.test='PASS';
}catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""

# Nach dem Neuladen (Punkt 5): ein eigener wartender Lauf erscheint ohne Klick wieder in einfachen Worten
NACHLADEN = """<script>(async()=>{try{
  for(let i=0;i<400&&!/wartet/.test($('status').textContent);i++)await new Promise(r=>setTimeout(r,30));
  const t=$('status').textContent;
  document.body.dataset.test=t.includes('Deine Rechnung wartet. Vor ihr sind noch 1 andere dran')&&!/Rezept|Fall|\\bLES\\b/.test(t)?'PASS':'FEHLER: '+t;
}catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>"""


@unittest.skipUnless(shutil.which("google-chrome") or shutil.which("chromium"), "Chrome/Chromium fehlt")
class EinfachWeg(unittest.TestCase):
    def test_weg_sus_bei_1280_und_360_px(self):
        for breite, hoehe in ((1280, 900), (360, 800)):
            with self.subTest(breite=breite):
                self.weg(breite, hoehe)

    def test_stand_nach_dem_neuladen(self):
        self.weg(1280, 900, nachladen=True)

    def weg(self, breite, hoehe, nachladen=False):
        import uvicorn
        from fastapi.responses import HTMLResponse
        from web.tests.test_profile import ProfilAPI, asgi
        from klimacheck_web import benutzer, zugaenge as za

        ProfilAPI.setUpClass()
        fall = ProfilAPI("test_localhost_ist_kein_admin")
        fall.setUp()
        server = fall.server
        routen = list(server.app.router.routes)
        webserver = thread = sock = None
        try:
            d = za.leer()
            lehrer, sus = za.zugang_neu("lehrer", PW, "lehrkraft"), za.zugang_neu("gruppe1", PW, "sus")
            d["zugaenge"].update(lehrer=lehrer, gruppe1=sus)
            d["projekte"]["hof"] = {**za.projekt_neu("Hof", lehrer["id"]), "mitglieder": [lehrer["id"], sus["id"]]}
            d["laufordnung"] = {IST: {**benutzer.eigentum({"id": lehrer["id"], "kennung": "lehrer"}), "freigegeben": False}}
            (fall.r / "benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
            code, kopf, antwort = asyncio.run(asgi(server.app, "POST", "/api/anmelden", {
                "login": "gruppe1", "schluessel": PW, "hinweise_gelesen": True}))
            self.assertEqual(code, 200, antwort)
            cookie = kopf[b"set-cookie"].decode().split(";")[0]

            sp = fall.sp
            stand = {"faelle": {}, "abfragen": {}}

            def job(name, szenario):
                j = sp.k.jobs / name
                (j / "INPUT").mkdir(parents=True, exist_ok=True)
                (j / f"{name}_fall.json").write_text(json.dumps({
                    "fall": name, "standort_id": "hof", "szenario_name": szenario, "modus": "oberflaeche",
                    "les_ortszeit": [9, 18], "dx_m": 1, "drehung_grad": 0, "antrieb_name": "Testwetter"}))
                np.save(j / f"{name}_kern.npy", np.ones((20, 30), bool))
            job(IST, "ist")
            (sp.k.jobs / IST / "FERTIG").write_text("")

            def zustand(name, zaehlen=False):
                if name == IST:
                    return {"zustand": "fertig"}
                if name not in stand["abfragen"]:
                    return {"zustand": "gebaut"}
                n = stand["abfragen"][name]
                if zaehlen:
                    stand["abfragen"][name] = n + 1
                if n == 0:
                    return {"zustand": "wartet", "vor": 1, "reasons": [], "message": None}
                if n == 1:
                    return {"zustand": "laeuft", "fortschritt": {"anteil": 0.5, "phase": "oberflaeche", "ortszeit_h": 12,
                                                                 "rest_h": None, "vorlauf": False}}
                (sp.k.jobs / name / "FERTIG").write_text("")
                return {"zustand": "fertig"}

            def bauen(name, sha256, **kw):
                szenario = json.loads((sp.k.jobs / name / f"{name}_rezept.json").read_text())["projekt"]["szenario"]
                job(name, szenario)
                stand["faelle"][name] = szenario
                return {"fall": name, "modus": "oberflaeche", "les_ortszeit": [9, 18], "antrieb_name": "Testwetter"}

            def starten(name, **kw):
                stand["abfragen"][name] = 0
                return zustand(name)

            def liste(standort=None):
                eintrag = lambda f, s: dict(fall=f, standort_id="hof", szenario_name=s, modus="oberflaeche",  # noqa: E731
                                            les_ortszeit=[9, 18], h_max_m=None, status=zustand(f))
                return [eintrag(IST, "ist"), *(eintrag(f, s) for f, s in stand["faelle"].items())]

            groessen = {"utci": "UTCI (°C)", "bio_mrt": "T_mrt (°C)", "tsurf": "Oberflächentemperatur (°C)"}

            def meta(_, f, *, sprache="de"):
                t = list(range(0, 6 * 3600 + 1, 3600))
                return {"groessen": groessen, "zeiten": {"xy": t, "av": t}, "art": {g: "xy" for g in groessen},
                        "experte": [], "tiefe": False}

            def feld(_, f, g, zeit):
                return np.full((20, 30), 34.0 if f == IST else 32.0), meta(None, f)["zeiten"]["xy"][zeit]

            if nachladen:   # eigener Lauf des SuS-Zugangs, der schon wartet
                eigen = "kc_hof_meine_idee_ofl_v0_2_0_1"
                job(eigen, "ist")
                stand["faelle"][eigen], stand["abfragen"][eigen] = "ist", 0
                d = json.loads((fall.r / "benutzer_profile.json").read_text())
                d["laufordnung"][eigen] = {**benutzer.eigentum({"id": sus["id"], "kennung": "gruppe1"}), "freigegeben": False}
                (fall.r / "benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
            sp.rezept_bauen, sp.lauf_starten = bauen, starten
            sp.lauf_status = lambda name, **kw: zustand(name, zaehlen=True)

            async def seite():
                return HTMLResponse((server.STATIC / "index.html").read_text().replace("</body>", (NACHLADEN if nachladen else SKRIPT) + "</body>"))
            server.app.add_api_route("/__einfach_weg", seite)
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            webserver = uvicorn.Server(uvicorn.Config(server.app, log_level="error", access_log=False, lifespan="off"))
            with fall.browser_angemeldet({"cookie": cookie}), \
                 patch.object(sp, "faelle", side_effect=liste), \
                 patch.object(sp, "gattungen", return_value=[]), \
                 patch.object(server.ergebnisse, "meta", side_effect=meta), \
                 patch.object(server.ergebnisse, "feld", side_effect=feld):
                thread = threading.Thread(target=webserver.run, kwargs={"sockets": [sock]}, daemon=True)
                thread.start()
                for _ in range(100):
                    if webserver.started:
                        break
                    time.sleep(0.02)
                self.assertTrue(webserver.started)
                r = subprocess.run([shutil.which("google-chrome") or shutil.which("chromium"),
                                    "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox", "--disable-gpu",
                                    "--disable-background-networking", "--disable-component-update", "--disable-sync",
                                    "--no-first-run", "--no-default-browser-check",
                                    f"--user-data-dir={fall.r / f'chrome_einfach_{breite}'}", f"--window-size={breite},{hoehe}",
                                    "--dump-dom", "--virtual-time-budget=90000", f"http://127.0.0.1:{port}/__einfach_weg"],
                                   capture_output=True, text=True, timeout=150)
                self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                self.assertIsNotNone(marke, re.findall(r"<body[^>]*>", r.stdout))
                self.assertEqual(html.unescape(marke[1]), "PASS", html.unescape(marke[1]))
                if not nachladen:
                    self.assertEqual([m["typ"] for m in sp.szenario("hof", "baeume_am_zaun")["massnahmen"]], ["belag", "baum"])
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


if __name__ == "__main__":
    unittest.main()
