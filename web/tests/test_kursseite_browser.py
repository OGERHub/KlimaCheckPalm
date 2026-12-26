"""Browserprüfung der Seite „Unterricht vorbereiten“ als Kursleitung (Korrektur C5 zu 4b-2, creu 26.12.2026).

Echte Seite und API mit Testdaten; Läufe sind Attrappen (kein PALM). Bei 1280 und 360 px: Seite öffnen, Ist- und
Plan-Lauf wählen, einen Text je Schritt ändern und auf das Original zurücksetzen, die Höchsthöhen des Projekts
ändern und speichern, den Kurs speichern. Der Ist-Lauf ist niedriger gebaut als die Höchsthöhen: Hinweis mit beiden
Höhen, Speichern geht trotzdem (Nachtrag 7, creu 26.12.2026). Danach prüft der Test die gespeicherten Werte in den Dateien.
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

PW = "Startpasswort!9"
IST = "kc_hof_ist_ofl_v0_2_0_1"
PLAN = "kc_hof_plan_ofl_v0_2_0_1"
KURS = "kurs_schulhof"

SKRIPT = """<script>window.addEventListener('error',e=>{if(document.body&&!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message});</script><script>
(async()=>{try{
  const $=id=>document.getElementById('kurs-'+id);
  const ok=(v,m)=>{if(!v){document.body.dataset.test='FEHLER: '+m;throw Error(m)}};
  const pause=ms=>new Promise(r=>setTimeout(r,ms));
  const warte=async(f,m,n=400)=>{for(let i=0;i<n&&!f();i++)await pause(30);ok(f(),m+' · '+($('status')?.textContent||''))};
  const ueberlauf=s=>ok(document.documentElement.scrollWidth<=window.innerWidth+1,s+': Überlauf '+document.documentElement.scrollWidth+' > '+window.innerWidth);
  const aendern=(f,wert)=>{f.value=wert;f.dispatchEvent(new Event('input'));f.dispatchEvent(new Event('change'))};
  // 1. öffnen: der Kurs der Leitung ist gewählt
  await warte(()=>$('form')&&!$('form').hidden,'Seite nicht geladen');
  ok($('auswahl').value==='"""+KURS+"""','Kurs nicht gewählt: '+$('auswahl').value);
  ueberlauf('offen');
  // 2. Läufe wählen: Ist-Lauf nur aus dem Ist, Plan aus der freigegebenen Variante
  await warte(()=>[...$('basis').options].some(o=>o.value==='"""+IST+"""')&&[...$('massnahme').options].some(o=>o.value==='"""+PLAN+"""'),'Läufe nicht angeboten');
  aendern($('basis'),'');aendern($('massnahme'),'');ok(!$('basis').value&&!$('massnahme').value,'Auswahl nicht geleert');
  aendern($('basis'),'"""+IST+"""');aendern($('massnahme'),'"""+PLAN+"""');
  await warte(()=>/passen|offene Voraussetzungen/.test($('status').textContent),'Prüfung nach der Laufwahl fehlt');
  // Ist-Lauf mit h_max 22 m unter der Höchsthöhe 30 m: Hinweis mit beiden Höhen, keine Sperre (Nachtrag 7)
  await warte(()=>!$('basis-hoehe').hidden,'Hinweis zur Höhe des Ist-Laufs fehlt');
  ok(/22 m/.test($('basis-hoehe').textContent)&&/30 m/.test($('basis-hoehe').textContent),'Höhen im Hinweis: '+$('basis-hoehe').textContent);
  // 3. Text ändern und zurücksetzen
  const box=$('texte-box');box.open=true;
  const schritt=$('texte').querySelector('[data-schritt="ort"]');ok(schritt,'Schritt ort fehlt');schritt.open=true;
  const auftrag=schritt.querySelector('textarea[data-feld="auftrag"][data-sprache="de"]');
  ok(auftrag.placeholder.length>0,'Originaltext fehlt als Platzhalter');
  aendern(auftrag,'Geht zu zwei Orten auf dem Hof.');
  const zurueck=[...schritt.querySelectorAll('button')].find(b=>/Original/.test(b.textContent));ok(zurueck,'Knopf Original fehlt');
  zurueck.click();ok(auftrag.value==='','Text nicht zurückgesetzt');
  aendern(auftrag,'Geht zu zwei Orten auf dem Hof.');
  ueberlauf('Texte');
  // 4. Höchsthöhen ändern und speichern
  ok(!$('hoehen-box').hidden,'Höhen nicht angeboten');$('hoehen-box').open=true;
  ok($('hoehe-baum').value==='30'&&$('hoehe-gebaeude').value==='30','Vorgabe 30 m fehlt: '+$('hoehe-baum').value);
  aendern($('hoehe-baum'),'20');aendern($('hoehe-gebaeude'),'25');
  $('hoehen-speichern').click();
  await warte(()=>$('status').textContent==='Höhen gespeichert.','Höhen nicht gespeichert');
  ok($('hoehe-baum').value==='20'&&$('hoehe-gebaeude').value==='25','Höhen nicht übernommen');
  ok(!$('basis-hoehe').hidden&&/25 m/.test($('basis-hoehe').textContent),'Hinweis nach dem Speichern der Höhen: '+$('basis-hoehe').textContent);
  ueberlauf('Höhen');
  // 5. Kurs speichern; nach dem Neuladen der Daten steht der geänderte Text wieder da
  $('form').querySelector('button[type="submit"]').click();
  await warte(()=>$('status').textContent==='Kurs gespeichert.','Kurs nicht gespeichert');
  await warte(()=>$('texte').querySelector('[data-schritt="ort"] textarea[data-feld="auftrag"][data-sprache="de"]')?.value==='Geht zu zwei Orten auf dem Hof.','Text nach dem Speichern verloren');
  await warte(()=>$('basis').value==='"""+IST+"""'&&$('massnahme').value==='"""+PLAN+"""','Läufe nach dem Speichern verloren: '+$('basis').value+' / '+$('massnahme').value);
  ueberlauf('gespeichert');
  document.body.dataset.test='PASS';
}catch(e){if(!document.body.dataset.test)document.body.dataset.test='FEHLER: '+e.message}})();</script>"""


@unittest.skipUnless(shutil.which("google-chrome") or shutil.which("chromium"), "Chrome/Chromium fehlt")
class Kursseite(unittest.TestCase):
    def test_kursseite_bei_1280_und_360_px(self):
        for breite, hoehe in ((1280, 900), (360, 800)):
            with self.subTest(breite=breite):
                self.lauf(breite, hoehe)

    def lauf(self, breite, hoehe):
        import uvicorn
        from fastapi.responses import HTMLResponse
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
            d = za.leer()
            lehrer = za.zugang_neu("lehrer", PW, "lehrkraft")
            g1 = za.zugang_neu("gruppe1", PW, KURS)
            d["zugaenge"].update(lehrer=lehrer, gruppe1=g1)
            d["projekte"]["hof"] = {**za.projekt_neu("Hof", lehrer["id"]), "mitglieder": [lehrer["id"], g1["id"]]}
            d["laufordnung"] = {f: {**benutzer.eigentum({"id": lehrer["id"], "kennung": "lehrer"}), "freigegeben": True}
                                for f in (IST, PLAN)}
            konfig["kursleitungen"] = {KURS: lehrer["id"]}
            profile.Profile(fall.pfad).speichern(konfig)
            (fall.r / "benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
            code, kopf, antwort = asyncio.run(asgi(server.app, "POST", "/api/anmelden", {
                "login": "lehrer", "schluessel": PW, "hinweise_gelesen": True}))
            self.assertEqual(code, 200, antwort)
            cookie = kopf[b"set-cookie"].decode().split(";")[0]
            for pfad, q in (("/api/szenario", {"standort": "hof", "name": "plan", "kopie_von": "ist", "typ": "unterricht",
                                               "tags": ["hof"]}),
                            ("/api/szenario/freigabe", {"standort": "hof", "szenario": "plan", "freigegeben": True})):
                code, _, antwort = asyncio.run(asgi(server.app, "POST", pfad, q, cookie))
                self.assertEqual(code, 200, antwort)
            sp = fall.sp
            for name, sz in ((IST, "ist"), (PLAN, "plan")):
                j = sp.k.jobs / name
                (j / "INPUT").mkdir(parents=True, exist_ok=True)
                (j / f"{name}_fall.json").write_text(json.dumps({
                    "fall": name, "standort_id": "hof", "szenario_name": sz, "modus": "oberflaeche",
                    "les_ortszeit": [9, 18], "dx_m": 1, "drehung_grad": 0, "antrieb_name": "Testwetter"}))
                (j / "FERTIG").write_text("")

            def liste(standort=None):
                return [dict(fall=f, standort_id="hof", szenario_name=s, modus="oberflaeche", les_ortszeit=[9, 18],
                             h_max_m=22.0 if f == IST else 18.0, status={"zustand": "fertig"})
                        for f, s in ((IST, "ist"), (PLAN, "plan"))]

            async def seite():
                return HTMLResponse((server.STATIC / "unterricht.html").read_text().replace("</body>", SKRIPT + "</body>"))
            server.app.add_api_route("/__kursseite", seite)
            sock = socket.socket()
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            webserver = uvicorn.Server(uvicorn.Config(server.app, log_level="error", access_log=False, lifespan="off"))
            angemeldet = {"cookie": cookie}
            with fall.browser_angemeldet(angemeldet), \
                    patch.object(sp, "faelle", side_effect=liste), \
                    patch.object(server, "_lernpaar_fehler", return_value=None):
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
                                    f"--user-data-dir={fall.r / f'chrome_kursseite_{breite}'}",
                                    f"--window-size={breite},{hoehe}", "--dump-dom", "--virtual-time-budget=60000",
                                    f"http://127.0.0.1:{port}/__kursseite"],
                                   capture_output=True, text=True, timeout=150)
                self.assertEqual(r.returncode, 0, r.stderr[-1000:])
                marke = re.search(r'<body[^>]*data-test="([^"]+)"', r.stdout)
                self.assertIsNotNone(marke, re.findall(r"<body[^>]*>", r.stdout))
                self.assertEqual(html.unescape(marke[1]), "PASS", (breite, html.unescape(marke[1])))
            # gespeichert: Läufe und Text im Kursprofil, Höhen im Projekt
            bindung = json.loads(fall.pfad.read_text())["profile"][KURS]["darstellung"]["lernpfad"]
            self.assertEqual((bindung["basis"], bindung["massnahme"]), (IST, PLAN))
            self.assertEqual(bindung["texte"]["ort"]["auftrag"]["de"], "Geht zu zwei Orten auf dem Hof.")
            d = json.loads((fall.r / "benutzer_profile.json").read_text())
            self.assertEqual(za.hoehen(d, "hof"), {"baum": 20.0, "gebaeude": 25.0})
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
