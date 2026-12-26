"""Browserprüfung des Lernpfads „Schulhof planen“ (Teil 4b-2 Punkt 9, creu 26.12.2026) mit SuS-Zugängen eines Kurses.

Echte Oberfläche und API mit Testdaten; Ergebnisse, Laufpaarprüfung und Läufe sind Attrappen (kein PALM). Je 1280 und
360 px: Gruppe 1 geht den Pflichtteil (Ist zeigen, Plan zeigen, vergleichen), schreibt eine Notiz, legt in Schritt 7
„Meine Idee“ an und lädt die Seite neu: Notiz, Haken und Schritt sind wieder da (sessionStorage). Gruppe 2 legt danach
ebenfalls „Meine Idee“ an und erhält eine eigene Kennung (Korrektur B). Korrektur A: Seiten der Leitung und von
Gruppe 2 sind offen, Gruppe 1 legt eine Variante an und gibt sie frei, später zurück; keine der Seiten lädt neu,
Eingaben bleiben, die zurückgenommene offene Variante wechselt mit einem Satz zum Ist.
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
from copy import deepcopy
from unittest.mock import patch

import numpy as np

PW = "Startpasswort!9"
IST = "kc_hof_ist_ofl_v0_2_0_1"
PLAN = "kc_hof_plan_ofl_v0_2_0_1"
KURS = "kurs_schulhof"
IDEE_ALT = "kc_hof_meine_idee_ofl_v0_2_0_1"
IDEE_NEU = "kc_hof_meine_idee_ofl_v0_2_0_2"

GEMEINSAM = """<script>window.addEventListener('error',e=>{if(document.body&&!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message});</script><script>
  const ok=(v,m)=>{if(!v){document.body.dataset.test='FEHLER: '+m;throw Error(m)}};
  const pause=ms=>new Promise(r=>setTimeout(r,ms));
  const warte=async(f,m,n=400)=>{for(let i=0;i<n&&!f();i++)await pause(30);ok(f(),m+' · '+$('status').textContent)};
  const ueberlauf=s=>ok(document.documentElement.scrollWidth<=window.innerWidth+1,s+': Überlauf '+document.documentElement.scrollWidth+' > '+window.innerWidth);
  const fenster=()=>document.getElementById('lernpfadfenster');
  const schrittKnopf=i=>[...fenster().querySelectorAll('nav button')][i];
  const aktion=id=>fenster().querySelector('#ff-lp-aktion-'+id);
  const oeffnen=async()=>{await warte(()=>Z&&!$('lernpfadstart').hidden,'Lernpfad nicht angeboten');$('lernpfadstart').click();await warte(()=>fenster(),'Lernpfad nicht offen')};
</script>"""

# Gruppe 1: Pflichtteil, Notiz, Schritt 7, Neuladen
GRUPPE1 = GEMEINSAM + """<script>(async()=>{try{
  const phase=sessionStorage.getItem('kc_test_phase')||'1';
  await oeffnen();
  if(phase==='1'){
   ok(fenster().querySelector('#ff-lp-titel').textContent==='Schulhof planen','Titel: '+fenster().querySelector('#ff-lp-titel').textContent);
   ok(fenster().querySelectorAll('nav button').length===9&&fenster().querySelector('#ff-lp-freiwillig'),'neun Schritte mit freiwilligem Teil erwartet');
   ok(/Notizen bleiben in diesem Browserfenster/.test(fenster().textContent),'Hinweis zur Ablage fehlt');
   aktion('ist_zeigen').click();await warte(()=>$('efall').value==='"""+IST+"""','Ist nicht gezeigt');ueberlauf('Ist');
   schrittKnopf(1).click();
   const notiz=fenster().querySelector('#ff-lernnotiz');notiz.value='Im Schatten ist es kühler.';notiz.dispatchEvent(new Event('input'));
   const haken=fenster().querySelector('#ff-erledigt');haken.checked=true;haken.dispatchEvent(new Event('change'));
   schrittKnopf(3).click();ok(/Graue Flächen/.test(fenster().textContent),'Hinweis Graue Flächen fehlt');
   aktion('plan_zeigen').click();await warte(()=>$('efall').value==='"""+PLAN+"""','Plan nicht gezeigt');
   ok(Z.szenario==='plan','Plan-Variante nicht offen: '+Z.szenario);ueberlauf('Plan');
   schrittKnopf(4).click();aktion('vergleichen').click();
   await warte(()=>$('vgbasis').value==='"""+IST+"""'&&$('efall').value==='"""+PLAN+"""','Vergleich nicht geöffnet');ueberlauf('Vergleich');
   schrittKnopf(6).click();aktion('idee').click();
   await warte(()=>Z.szenario==='meine_idee','Meine Idee nicht angelegt: '+fenster().querySelector('#ff-aktionshinweis').textContent);
   ok(Z.szenario_titel.meine_idee==='Meine Idee','Titel der Idee: '+Z.szenario_titel.meine_idee);ueberlauf('Idee');
   sessionStorage.setItem('kc_test_phase','2');location.reload();return}
  // nach dem Neuladen: Schritt 7, Notiz und Haken aus sessionStorage
  ok(schrittKnopf(6).getAttribute('aria-current')==='step','Schritt nicht wieder da');
  schrittKnopf(1).click();
  ok(fenster().querySelector('#ff-lernnotiz').value==='Im Schatten ist es kühler.','Notiz verloren');
  ok(fenster().querySelector('#ff-erledigt').checked,'Haken verloren');
  ok(/^1 von 6 /.test(fenster().querySelector('#ff-fortschritt').textContent),'Fortschritt: '+fenster().querySelector('#ff-fortschritt').textContent);
  ueberlauf('nach dem Neuladen');
  document.body.dataset.test='PASS';
}catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""

# Gruppe 2: dieselbe Kartenaktion ergibt eine eigene Idee (Korrektur B)
GRUPPE2 = GEMEINSAM + """<script>(async()=>{try{
  await oeffnen();schrittKnopf(6).click();aktion('idee').click();
  await warte(()=>Z.szenario==='meine_idee_2','zweite Idee nicht angelegt: '+fenster().querySelector('#ff-aktionshinweis').textContent);
  ok(Z.szenario_titel.meine_idee_2==='Meine Idee','Titel der Idee: '+Z.szenario_titel.meine_idee_2);
  ok(!fenster().textContent.includes('existiert bereits'),'existiert bereits');
  document.body.dataset.test='PASS';
}catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""

# Korrektur A: offene Seite, Gruppe 1 legt an und gibt frei, dann zurück; kein Neuladen
OFFEN = GEMEINSAM + """<script>(async()=>{try{
  const n=Number(sessionStorage.getItem('kc_test_laden')||0)+1;sessionStorage.setItem('kc_test_laden',String(n));
  ok(n===1,'Seite neu geladen');
  await warte(()=>Z,'Projekt nicht geladen');
  const V=KCProfil.aktuell().rollen?.hof==='leitung'?'idee_l':'idee_g';   // je offener Seite eine eigene Variante
  const liste=()=>[...$('szideekopie').options,...$('szenario').options].map(o=>o.value);
  ok(!liste().includes(V),'Variante schon da');
  // Eingaben und offene Abschnitte, die bleiben sollen
  $('s_szenario').closest('details').open=true;$('szideename').value='Meine Eingabe';
  const r=await fetch('/__test_gruppe_a?schritt=anlegen&name='+V);ok(r.ok,'Hilfsweg anlegen: '+r.status+' '+(r.ok?'':await r.text()));
  await warte(()=>liste().includes(V),'neue Variante nicht in der Auswahl',1500);
  ok($('szideename').value==='Meine Eingabe'&&$('s_szenario').closest('details').open,'Eingabe oder Abschnitt verloren');
  await laden(V);ok(Z.szenario===V,'freigegebene Variante nicht offen');
  const r2=await fetch('/__test_gruppe_a?schritt=zurueck&name='+V);ok(r2.ok,'Hilfsweg zurück: '+r2.status);
  if(KCProfil.aktuell().rollen?.hof==='leitung'){
   // die Leitung sieht auch zurückgenommene Varianten: sie bleibt offen, der Stand der Freigabe folgt
   await warte(()=>Z.szenario_organisation?.[V]?.freigegeben===false,'Freigabe nicht nachgezogen',1500);
   ok(Z.szenario===V&&!$('szfreigabe').checked,'Leitung: Variante nicht mehr offen oder Schalter falsch');
  }else{
   await warte(()=>Z.szenario==='ist','nicht zum Ist gewechselt',1500);
   ok(/nicht mehr freigegeben/.test($('status').textContent),'Satz fehlt: '+$('status').textContent);
   ok(!liste().includes(V),'zurückgenommene Variante noch in der Auswahl');
  }
  ok(Number(sessionStorage.getItem('kc_test_laden'))===1,'Seite neu geladen');
  document.body.dataset.test='PASS';
}catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""


# Korrekturen C2 bis C4: Paar in Einfach als „Ist“ und Plan, Vergleich mit dem neuesten fertigen Lauf der Idee,
# Notizen bleiben, wenn die Lehrkraft einen Kurstext ändert
IDEE = GEMEINSAM + """<script>(async()=>{try{
  const phase=sessionStorage.getItem('kc_test_phase')||'1';
  await oeffnen();
  if(phase==='1'){
   schrittKnopf(4).click();
   const paar=[...fenster().querySelectorAll('small')].map(x=>x.textContent).find(x=>/Plan/.test(x))||'';
   ok(paar==='Ist · Plan: plan','Paar in Einfach: '+paar);ok(!paar.includes('kc_'),'Laufkennung im Paar');
   schrittKnopf(6).click();aktion('idee').click();
   await warte(()=>Z.szenario==='meine_idee','Meine Idee nicht angelegt: '+fenster().querySelector('#ff-aktionshinweis').textContent);
   schrittKnopf(8).click();aktion('idee_ist').click();
   await warte(()=>$('efall').value==='"""+IDEE_NEU+"""'&&$('vgbasis').value==='"""+IST+"""','nicht der neueste Lauf der Idee: '+$('efall').value);
   schrittKnopf(1).click();
   const notiz=fenster().querySelector('#ff-lernnotiz');notiz.value='Unter dem Baum ist es kühler.';notiz.dispatchEvent(new Event('input'));
   const r=await fetch('/__test_kurstext');ok(r.ok,'Hilfsweg Kurstext: '+r.status);
   sessionStorage.setItem('kc_test_phase','2');location.reload();return}
  // nach dem geänderten Kurstext: Text neu, Notiz und Schritt noch da
  schrittKnopf(0).click();
  ok(/Geht zuerst zum Brunnen/.test(fenster().textContent),'geänderter Kurstext fehlt');
  schrittKnopf(1).click();
  ok(fenster().querySelector('#ff-lernnotiz').value==='Unter dem Baum ist es kühler.','Notiz nach geändertem Kurstext verloren');
  document.body.dataset.test='PASS';
}catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""


@unittest.skipUnless(shutil.which("google-chrome") or shutil.which("chromium"), "Chrome/Chromium fehlt")
class SchulhofWeg(unittest.TestCase):
    def test_pfad_neuladen_und_zwei_gruppen_bei_1280_und_360_px(self):
        for breite, hoehe in ((1280, 900), (360, 800)):
            with self.subTest(breite=breite):
                self.lauf([("gruppe1", GRUPPE1), ("gruppe2", GRUPPE2)], breite, hoehe)

    def test_varianten_ohne_neuladen_leitung_und_gruppe(self):
        self.lauf([("lehrer", OFFEN), ("gruppe2", OFFEN)], 1280, 900)

    def test_neuester_lauf_paar_in_einfach_und_notizen_nach_neuem_kurstext(self):
        self.lauf([("gruppe1", IDEE)], 1280, 900, ideen=True)

    def lauf(self, seiten, breite, hoehe, ideen=False):
        import uvicorn
        from fastapi.responses import HTMLResponse, JSONResponse
        from web.tests.test_profile import ProfilAPI, asgi
        from klimacheck_web import benutzer, profile, zugaenge as za

        ProfilAPI.setUpClass()
        fall = ProfilAPI("test_localhost_ist_kein_admin")
        fall.setUp()
        server = fall.server
        routen = list(server.app.router.routes)
        webserver = thread = sock = None
        try:
            konfig = json.loads(fall.pfad.read_text())
            p = deepcopy(json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["sus"])
            p["titel"] = "Schulhof"
            p["darstellung"]["lernpfad"] = {"id": "schulhof_planen", "projekt": "hof", "basis": IST, "massnahme": PLAN}
            p["unterricht"]["projekte"] = ["hof"]
            konfig["profile"][KURS] = p
            profile.Profile(fall.pfad).speichern(konfig)
            d = za.leer()
            lehrer = za.zugang_neu("lehrer", PW, "lehrkraft")
            g1, g2 = za.zugang_neu("gruppe1", PW, "sus"), za.zugang_neu("gruppe2", PW, "sus")
            g1["nutzervorlage"] = g2["nutzervorlage"] = KURS
            d["zugaenge"].update(lehrer=lehrer, gruppe1=g1, gruppe2=g2)
            d["projekte"]["hof"] = {**za.projekt_neu("Hof", lehrer["id"]), "mitglieder": [lehrer["id"], g1["id"], g2["id"]]}
            d["laufordnung"] = {f: {**benutzer.eigentum({"id": lehrer["id"], "kennung": "lehrer"}), "freigegeben": True}
                                for f in (IST, PLAN)}
            ideenlaeufe = ((IDEE_NEU, "meine_idee"), (IDEE_ALT, "meine_idee")) if ideen else ()   # neueste zuerst
            for f, _ in ideenlaeufe:
                d["laufordnung"][f] = benutzer.eigentum({"id": g1["id"], "kennung": "gruppe1"})
            (fall.r / "benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
            cookies = {}
            for login in ("lehrer", "gruppe1", "gruppe2"):
                code, kopf, antwort = asyncio.run(asgi(server.app, "POST", "/api/anmelden", {
                    "login": login, "schluessel": PW, "hinweise_gelesen": True}))
                self.assertEqual(code, 200, antwort)
                cookies[login] = kopf[b"set-cookie"].decode().split(";")[0]
            for pfad, q in (("/api/szenario", {"standort": "hof", "name": "plan", "kopie_von": "ist", "typ": "unterricht",
                                               "tags": ["hof"]}),
                            ("/api/szenario/freigabe", {"standort": "hof", "szenario": "plan", "freigegeben": True})):
                code, _, antwort = asyncio.run(asgi(server.app, "POST", pfad, q, cookies["lehrer"]))
                self.assertEqual(code, 200, antwort)

            sp = fall.sp
            for name, sz in ((IST, "ist"), (PLAN, "plan"), *ideenlaeufe):
                j = sp.k.jobs / name
                (j / "INPUT").mkdir(parents=True, exist_ok=True)
                (j / f"{name}_fall.json").write_text(json.dumps({
                    "fall": name, "standort_id": "hof", "szenario_name": sz, "modus": "oberflaeche",
                    "les_ortszeit": [9, 18], "dx_m": 1, "drehung_grad": 0, "antrieb_name": "Testwetter"}))
                np.save(j / f"{name}_kern.npy", np.ones((20, 30), bool))
                (j / "FERTIG").write_text("")
            sp.lauf_status = lambda name, **kw: {"zustand": "fertig"}

            def liste(standort=None):
                return [dict(fall=f, standort_id="hof", szenario_name=s, modus="oberflaeche", les_ortszeit=[9, 18],
                             h_max_m=None, status={"zustand": "fertig"})
                        for f, s in (*ideenlaeufe, (IST, "ist"), (PLAN, "plan"))]
            groessen = {"utci": "UTCI (°C)", "bio_mrt": "T_mrt (°C)", "tsurf": "Oberflächentemperatur (°C)"}

            def meta(_, f, *, sprache="de"):
                t = list(range(0, 6 * 3600 + 1, 3600))
                return {"groessen": groessen, "zeiten": {"xy": t, "av": t}, "art": {g: "xy" for g in groessen},
                        "experte": [], "tiefe": False}

            def feld(_, f, g, zeit):
                return np.full((20, 30), 34.0 if f == IST else 32.0), meta(None, f)["zeiten"]["xy"][zeit]

            angemeldet = {"cookie": None}
            skripte = {}

            async def seite(wer: str):
                return HTMLResponse((server.STATIC / "index.html").read_text().replace("</body>", skripte[wer] + "</body>"))

            async def gruppe_a(schritt: str, name: str):
                """Gruppe 1 handelt, während eine andere Seite offen ist (als Gruppe 1 angemeldet)."""
                vorher = angemeldet["cookie"]
                angemeldet["cookie"] = cookies["gruppe1"]
                try:
                    anfragen = [("/api/szenario", {"standort": "hof", "name": name, "kopie_von": "ist",
                                                   "typ": "unterricht", "tags": ["hof"]})] if schritt == "anlegen" else []
                    anfragen.append(("/api/szenario/freigabe", {"standort": "hof", "szenario": name,
                                                                "freigegeben": schritt == "anlegen"}))
                    for pfad, q in anfragen:
                        code, _, antwort = await asgi(server.app, "POST", pfad, q, cookies["gruppe1"])
                        if code != 200:
                            return JSONResponse(antwort, status_code=code)
                    return JSONResponse({"ok": True})
                finally:
                    angemeldet["cookie"] = vorher
            async def kurstext():
                """Die Lehrkraft ändert den Auftrag von Schritt 1 (Korrektur C3)."""
                k = json.loads(fall.pfad.read_text())
                k["profile"][KURS]["darstellung"]["lernpfad"]["texte"] = {
                    "ort": {"auftrag": {"de": "Geht zuerst zum Brunnen und dann zur Bank."}}}
                profile.Profile(fall.pfad).speichern(k)
                return JSONResponse({"ok": True})
            server.app.add_api_route("/__schulhof/{wer}", seite)
            server.app.add_api_route("/__test_kurstext", kurstext)
            server.app.add_api_route("/__test_gruppe_a", gruppe_a)   # GET: die Middleware prüft schreibende Wege
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            webserver = uvicorn.Server(uvicorn.Config(server.app, log_level="error", access_log=False, lifespan="off"))
            with fall.browser_angemeldet(angemeldet), \
                    patch.object(sp, "faelle", side_effect=liste), \
                    patch.object(sp, "gattungen", return_value=[]), \
                    patch.object(server, "_lernpaar_fehler", return_value=None), \
                    patch.object(server.ergebnisse, "meta", side_effect=meta), \
                    patch.object(server.ergebnisse, "feld", side_effect=feld):
                thread = threading.Thread(target=webserver.run, kwargs={"sockets": [sock]}, daemon=True)
                thread.start()
                for _ in range(100):
                    if webserver.started:
                        break
                    time.sleep(0.02)
                self.assertTrue(webserver.started)
                for wer, skript in seiten:
                    angemeldet["cookie"] = cookies[wer]
                    skripte[wer] = skript
                    r = subprocess.run([shutil.which("google-chrome") or shutil.which("chromium"),
                                        "--headless", "--lang=de-DE", "--accept-lang=de-DE", "--no-sandbox", "--disable-gpu",
                                        "--disable-background-networking", "--disable-component-update", "--disable-sync",
                                        "--no-first-run", "--no-default-browser-check",
                                        f"--user-data-dir={fall.r / f'chrome_schulhof_{wer}_{breite}'}",
                                        f"--window-size={breite},{hoehe}", "--dump-dom", "--virtual-time-budget=90000",
                                        f"http://127.0.0.1:{port}/__schulhof/{wer}"],
                                       capture_output=True, text=True, timeout=150)
                    self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                    marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                    self.assertIsNotNone(marke, (wer, re.findall(r"<body[^>]*>", r.stdout)))
                    self.assertEqual(html.unescape(marke[1]), "PASS", (wer, breite, html.unescape(marke[1])))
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
