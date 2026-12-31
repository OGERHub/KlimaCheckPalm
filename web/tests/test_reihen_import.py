"""Block C (S4, creu 24.12.2026): Reihen-Import in der Oberfläche und Periodenmerker; Falltabelle Zeilen 1 bis 9.

Nur synthetische Daten: CSV und TRY-Dateien werden im Test erzeugt. Anfragen gehen als echte ASGI-Anfragen an den
Server (Rechte, Projektleitung, Anfrageprüfung vor dem Schreiben); der Fallbau läuft über den Speicher wie im
Webablauf (fall_vorbereiten, rezept_bauen), ohne PALM.
"""
import asyncio
import datetime as dt
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from urllib.parse import urlencode, urlsplit

from web.tests import test_profile as hilfe
from klimacheck_web import profile
from klimacheck_web.speicher import Konfig, Speicher
from klimacheck_core import fallrezept, perioden, reihen_import as ri
from klimacheck_core.meldungen import Meldung

KACHEL = "500000070000"
LAGE = {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832}    # Zelle EPSG:3034 3915500/2668500


def hof_marburg(_ordner=None):
    """Wie test_web.hof, aber mit realer Lage (EPSG:25832 nahe LAGE), damit Paket, CSV und TRY dieselbe 1-km-Zelle
    haben (TRY nur aus der eigenen Zelle, fall_bauen.antrieb_zuordnung)."""
    import numpy as np
    from klimacheck_core.standort import Baum, Standort
    ny, nx, x0, y0 = 20, 30, 482900.0, 5624200.0
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = 9.0
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    s = Standort("hof", 50.76, 8.76, 25832, x0, y0, 1.0, geb, boden, her,
                 [Baum(x0 + 20.5, y0 + 5.5, 10.0, 3.0, 2.5, "mittel", "ist")])
    from web.tests.test_web import stammzellen_oeffnen
    return stammzellen_oeffnen(s), {"name": "hof", "quellen": []}


def csv_text(start=dt.datetime(2026, 6, 25, 23), stunden=120, richtung=True, strahlung=True, sw=None) -> str:
    """Stundenreihe in UTC; Vorgabe ab 25.06. 23 UTC (= 26.06. 0 Uhr MEZ), fünf Tage; diffus nie über global.
    sw: {Stundenindex: (global, diffus)} ersetzt einzelne Strahlungswerte (Zeile der CSV = Index + 2)."""
    kopf = ["zeit_utc", "t_c", "rh", "wind"] + (["richtung"] if richtung else []) + ["p_hpa"] + \
        (["sw_global", "sw_dif", "lw"] if strahlung else [])
    zeilen = [",".join(kopf)]
    for h in range(stunden):
        z = start + dt.timedelta(hours=h)
        w = [z.isoformat(), f"{18 + (z.hour % 24) / 2:.1f}", "60", "1.5"] + (["250"] if richtung else []) + ["1001.5"]
        g = max(0, 600 - 75 * abs(z.hour - 11))            # 04 bis 18 UTC, nachts 0 (BSRN-Obergrenzen)
        g, d = (sw or {}).get(h, (g, min(100, g)))
        w += [f"{g}", f"{d}", "340"] if strahlung else []
        zeilen.append(",".join(w))
    return "\n".join(zeilen) + "\n"


def angaben(**k) -> dict:
    a = {"name": "schule_2026-06", "anbieter": "Schule am Hof", "station": "Ecowitt GW2000", "ort": "Dach der Schule",
         "lage": LAGE, "messhoehen_m": {"wind": 8, "t": 2}, "abruf": "2026-07-01", "lizenz": "eigene Daten",
         "bearbeitung": "Export als CSV, °F in °C, mph in m/s, Stundenmittel", "richtung": None, "zeitbezug": "mittel_um"}
    a.update(k)
    return a


def try_dat(art="Somm", jahr=2015, kachel=KACHEL, t0=0.0) -> tuple[str, bytes]:
    """Synthetisches TRY nach Handbuch 2017: Kopf mit Rechtswert und Hochwert, 8760 Stunden."""
    kopf = ("Koordinatensystem : Lambert konform konisch\nRechtswert        : 3915500 Meter\n"
            "Hochwert          : 2668500 Meter\nArt des TRY       : extremer Sommer\n\nFormat: (i7)\n\n"
            "     RW      HW MM DD HH     t    p  WR   WG N    x  RF    B    D   A    E IL\n***\n")
    zeilen, tag = [], dt.date(jahr, 1, 1)
    for _ in range(365):
        for hh in range(1, 25):
            t = t0 + 15 + 10 * (tag.month in (6, 7, 8)) + hh / 4
            zeilen.append(f"3915500 2668500 {tag.month:2d} {tag.day:2d} {hh:2d} {t:5.1f}  990 {200 + hh:3d}  2.0 2 "
                          f" 8.0  50  {100 if 6 <= hh <= 18 else 0:3d}   50 350 -400  0")
        tag += dt.timedelta(days=1)
    return f"TRY{jahr}_{kachel}_{art}.dat", (kopf + "\n".join(zeilen) + "\n").encode("latin-1")


def zip_bytes(dateien: dict) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in dateien.items():
            z.writestr(n, d)
    return b.getvalue()


async def asgi_roh(app, methode, url, body: bytes, cookie=None):
    """Wie test_profile.asgi, aber mit Binärkörper (Upload) und längerer Frist (Gesamtreihen bauen)."""
    u = urlsplit(url)
    h = [(b"host", b"testserver"), (b"content-type", b"application/octet-stream")]
    if cookie:
        h.append((b"cookie", cookie.encode()))
    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"}, "http_version": "1.1",
             "method": methode, "scheme": "http", "path": u.path, "raw_path": u.path.encode(),
             "query_string": u.query.encode(), "headers": h, "client": ("127.0.0.1", 12345),
             "server": ("testserver", 80), "root_path": ""}
    gesendet, fertig, aus = False, asyncio.Event(), []

    async def receive():
        nonlocal gesendet
        if not gesendet:
            gesendet = True
            return {"type": "http.request", "body": body, "more_body": False}
        await fertig.wait()
        return {"type": "http.disconnect"}

    async def send(m):
        aus.append(m)
        if m["type"] == "http.response.body" and not m.get("more_body", False):
            fertig.set()
    # Derselbe Takt wie hilfe.asgi_getaktet: echte Uploadthreads behalten;
    # das vorhandene Zeitlimit umfasst weiterhin den gesamten Aufruf.
    aufgabe = asyncio.create_task(asyncio.wait_for(app(scope, receive, send), 120))
    try:
        while not aufgabe.done():
            await asyncio.sleep(0.02)
        await aufgabe
    finally:
        if not aufgabe.done():
            aufgabe.cancel()
            try:
                await aufgabe
            except asyncio.CancelledError:
                pass
    start = next(m for m in aus if m["type"] == "http.response.start")
    text = b"".join(m.get("body", b"") for m in aus if m["type"] == "http.response.body")
    try:
        return start["status"], json.loads(text)
    except (ValueError, UnicodeError):
        return start["status"], text


def bestand(wurzel: Path) -> dict:
    """Alle Dateien unter wurzel mit SHA-256 (für „nichts geschrieben“ und „nichts geändert“)."""
    return {str(p.relative_to(wurzel)): (hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir")
            for p in sorted(wurzel.rglob("*"))} if wurzel.exists() else {}



class AufgehobeneRichtung(unittest.TestCase):
    def test_gemessene_richtungen_heben_sich_auf(self):
        """N6 b (creu 28.12.2026): heben sich gemessene Richtungen auf, keine feste Richtung verlangen."""
        import datetime as dt
        from klimacheck_core import reihen_import
        tag = dt.date(2026, 7, 20)
        stunden = []
        for k in range(24):
            mez = dt.datetime.combine(tag, dt.time()) + dt.timedelta(hours=k)
            h = mez.hour                    # 6–20 Uhr MESZ = 5–19 Uhr MEZ und alle Stunden heben sich genau auf
            w = 0.0 if h in (19, 20) else 2.0
            r = 0.0 if 5 <= h <= 11 else 180.0 if 12 <= h <= 18 else None if h in (19, 20) else (90.0 if h % 2 else 270.0)
            stunden.append({"mez": mez, "t_c": 20.0, "rh": 60.0, "wind_gemessen": w, "richtung_gemessen": r, "p_hpa": 1000.0})
        p = reihen_import.protokoll(stunden, None, [tag], {"art": "test", "datei": "t.csv"})
        self.assertEqual((p["richtung"], p["richtung_herkunft"]), (None, "Winde heben sich auf"))
        for s in stunden:
            s["richtung_gemessen"] = None
        with self.assertRaises(Meldung) as m:
            reihen_import.protokoll(stunden, None, [tag], {"art": "test", "datei": "t.csv"})
        self.assertEqual(m.exception.code, "msg.series_import.direction_required")

class UploadAPI(unittest.TestCase):
    """Zeilen 1 bis 6, 8 und 9 über den Server; Testzugang wie in test_profile.ProfilAPI (leitet alle Projekte)."""
    setUpClass = hilfe.ProfilAPI.__dict__["setUpClass"]
    tearDownClass = hilfe.ProfilAPI.__dict__["tearDownClass"]
    tearDown = hilfe.ProfilAPI.tearDown
    zugang_cookie = hilfe.ProfilAPI.zugang_cookie
    api = hilfe.ProfilAPI.api
    TESTZUGANG = hilfe.ProfilAPI.TESTZUGANG
    testvorlage = "offen"

    def setUp(self):
        hilfe.ProfilAPI.setUp(self)
        for sid in ("hof", "fremd"):
            (self.r / "projekte" / sid).mkdir(parents=True)

    def vorlage(self, name):
        self.testvorlage = name
        profile.Profile(self.pfad).speichern(self.d)

    def roh(self, url, body, admin=False, cookie=True):
        c = (profile.COOKIE + "=" + profile.admin_cookie()) if admin else (self.zugang_cookie() if cookie else None)
        return asyncio.run(asgi_roh(self.server.app, "POST", url, body, c))

    def hochladen(self, inhalt=None, standort="hof", admin=False, **k):
        q = urlencode({"standort": standort, "datei": "export.csv", "angaben": json.dumps(angaben(**k))})
        return self.roh("/api/messreihe/hochladen?" + q, (inhalt if inhalt is not None else csv_text()).encode()
                        if isinstance(inhalt, str) or inhalt is None else inhalt, admin=admin)

    def try_hochladen(self, inhalt, datei="TRY.zip", reihen="2015_somm", admin=True, cookie=True):
        q = urlencode({"datei": datei, "abruf": "2026-12-20", "reihen": reihen})
        return self.roh("/api/admin/try/hochladen?" + q, inhalt, admin=admin, cookie=cookie)

    # ------------------------------------------------------------ Zeile 1
    def test_zeile1_csv_projektleitung_reihe_waehlbar_herkunft_vollstaendig(self):
        self.assertEqual(profile.WEGRECHTE[("POST", "/api/messreihe/hochladen")], "wetter_bearbeiten")
        status, r = self.hochladen()
        self.assertEqual(status, 200, r)
        kennung = "projekte/hof/klima/schule_2026-06/schule_2026-06_protokoll.json"
        self.assertEqual(r["id"], kennung)
        status, _, liste = self.api("GET", "/api/messreihen")
        m = next(x for x in liste if x["id"] == kennung)
        self.assertEqual((m["gesamt"], m["zuordnung_fehlt"], m["projekt"], m["standort"], m["quelle_art"]),
                         (True, False, "hof", "hof", "CSV"))
        self.assertEqual(m["zelle_3034"], {"rechtswert": 3915500, "hochwert": 2668500})
        self.assertEqual(m["station_lage"], LAGE)
        # erster nutzbarer Tag: Daten ab 26.06. 0 Uhr MEZ; der 27.06. bräuchte den 25.06. 23 Uhr MEZ (Lauf ab 0 Uhr MESZ)
        self.assertEqual(m["tage"][0], "2026-06-28")
        roh = (self.r / "projekte/hof/eingaben/schule_2026-06/HERKUNFT.md").read_text()
        for teil in ("Anbieter oder Betreiber: Schule am Hof", "Station oder Gerät: Ecowitt GW2000",
                     "Ort: Dach der Schule", "Rechtswert 482950.78 m, Hochwert 5624263.05 m (EPSG:25832)",
                     "Messhöhen über Grund: wind 8 m, t 2 m", "Zeitbezug: Spalte zeit_utc in UTC",
                     "Zeitraum: 2026-06-25T23:00:00 bis 2026-06-30T22:00:00 UTC", "Abrufdatum: 2026-07-01",
                     "Abrufweg: Upload in der Weboberfläche", "Lizenz oder Nutzungserlaubnis: eigene Daten",
                     "Bearbeitung von der Rohdatei zur CSV: Export als CSV"):
            self.assertIn(teil, roh)
        h = (self.r / "projekte/hof/klima/schule_2026-06/HERKUNFT.md").read_text()
        self.assertIn(roh.strip(), h)
        self.assertIn("../../eingaben/schule_2026-06/reihe.csv", h)
        self.assertIn("## Standort und Stationslage", h)
        self.assertEqual((self.r / "projekte/hof/eingaben/schule_2026-06/reihe.csv").read_text(), csv_text())
        p = json.loads(self.sp.messreihe_pfad(kennung).read_text())
        self.assertEqual(p["quelle"]["sha256"], hashlib.sha256(csv_text().encode()).hexdigest())
        self.assertFalse(list((self.r / "projekte/hof").rglob(".upload-*")))
        status, r = self.hochladen()                                  # gleicher Name: Meldung, nichts überschrieben
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.name_exists"))
        status, _, k = self.api("GET", "/api/messreihe/kalender?id=" + kennung)
        self.assertEqual((status, k["perioden"], k["perioden_fehler"]), (200, [], None))
        self.assertEqual([d["tag"] for d in k["tage"] if d["nutzbar"]][0], "2026-06-28")

    def test_zuordnung_api_neuladen_fallbau_mit_umgebungsstation(self):
        """Nachträglich zugeordnete eigene Reihe aus anderer Zelle bleibt als Antrieb verwendbar."""
        from klimacheck_core.standort import schreibe_paket
        schreibe_paket(hof_marburg()[0], self.sp.paket_ordner("hof"))
        self.sp.lader = hof_marburg
        status, hoch = self.hochladen()
        self.assertEqual(status, 200, hoch)
        kennung = hoch["id"]
        pfad = self.sp.messreihe_pfad(kennung)
        original_reihe = json.loads(pfad.read_text())
        # Künstlicher Altbestand: Stunden vorhanden, Ortsangaben noch nicht nachgetragen.
        for fehlen in (("standort", "station_lage", "zelle_3034", "messhoehen_m"), ("station_lage",)):
            p = {k: v for k, v in original_reihe.items() if k not in fehlen}
            pfad.write_text(json.dumps(p))
            status, _, reihen = self.api("GET", "/api/messreihen")
            self.assertEqual(status, 200)
            self.assertTrue(next(r for r in reihen if r["id"] == kennung)["zuordnung_fehlt"], fehlen)
        roh = self.r / "projekte/hof/eingaben/schule_2026-06/reihe.csv"
        original = roh.read_bytes()

        lage = {**LAGE, "rechtswert": LAGE["rechtswert"] + 1000.0}
        status, _, zu = self.api("POST", "/api/messreihe/zuordnen", {
            "id": kennung, "standort": "hof", "lage": lage,
            "messhoehen_m": {"wind": 8}, "angaben": "Lage der künstlichen Umgebungsstation"})
        self.assertEqual(status, 200, zu)
        self.assertNotEqual(zu["zelle_3034"], {"rechtswert": 3915500, "hochwert": 2668500})
        self.sp = self.server.sp = Speicher(self.sp.k, lader=hof_marburg)
        status, _, reihen = self.api("GET", "/api/messreihen")
        zugeordnet = next(r for r in reihen if r["id"] == kennung)
        self.assertFalse(zugeordnet["zuordnung_fehlt"])
        self.assertEqual(zugeordnet["station_lage"], lage)
        self.assertEqual(json.loads(pfad.read_text())["stunden"], p["stunden"])
        self.assertIn("Lage der künstlichen Umgebungsstation", (pfad.parent / "HERKUNFT.md").read_text())

        status, _, plan = self.api("POST", "/api/fall/formular", {
            "standort": "hof", "szenario": "ist", "antrieb_reihe": kennung, "ablauf": "wissenschaft",
            "rechnung": {"tag": "2026-06-28", "modus": "oberflaeche", "von": 10, "bis": 11,
                         "sonne_ab": None, "boden_quelle": "handwert", "boden_tief_c": 12.0,
                         "boden_begruendung": "Künstlicher Test"}})
        self.assertEqual(status, 200, plan)
        fall = plan["fall"]
        status, _, gebaut = self.api("POST", "/api/fall/ausfuehren", {
            "fall": fall, "sha256": plan["sha256"], "starten": False})
        self.assertEqual(status, 200, gebaut)
        self.assertTrue(gebaut["antrieb_zuordnung"]["standortfremd"])
        self.assertEqual(gebaut["antrieb_zuordnung"]["station_lage"], lage)
        self.assertTrue(any(self.sp.k.jobs.rglob(f"{fall}_static")))
        self.assertEqual(roh.read_bytes(), original)
        self.sp = self.server.sp = Speicher(self.sp.k, lader=hof_marburg)
        gespeichert = self.sp.fall_rezept(fall)
        self.assertEqual(gespeichert["rezept"]["eingaben"]["antrieb_reihe"], str(self.sp.k.jobs / fall / f"{fall}_antrieb_reihe.json"))
        self.assertEqual(self.sp.messreihe_tag(kennung, "2026-06-28")["wind"], [1.5] * 24)

    # ------------------------------------------------------------ Zeile 2
    def test_zeile2_feste_richtung_nur_ohne_richtung_in_der_csv(self):
        status, r = self.hochladen(csv_text(richtung=False))
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.fixed_direction_required"))
        status, r = self.hochladen(csv_text(), richtung=200)
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.direction_not_allowed"))
        self.assertEqual(bestand(self.r / "projekte/hof"), {})
        status, r = self.hochladen(csv_text(richtung=False), richtung=200)
        self.assertEqual(status, 200, r)
        p = json.loads(self.sp.messreihe_pfad(r["id"]).read_text())
        self.assertEqual((p["richtung"], p["richtung_herkunft"]), (200.0, "--richtung"))
        self.assertIn("Feste Windrichtung: 200°", (self.r / "projekte/hof/eingaben/schule_2026-06/HERKUNFT.md").read_text())

    def test_windstille_richtung_bedarf_und_ortszeit_api(self):
        """Punkt 4 und 7 (creu 24.12.2026): durchgehende Windstille ohne Richtungsspalte wird ohne feste Richtung
        angelegt (Richtung null, Herkunft Windstille); /api/messreihe/richtung_bedarf meldet den Bedarf genau bei
        Rechenwind über 0 (Oberfläche mit Vorgabe-Mindestwind), nicht bei LES oder Mindestwind 0; /api/ortszeit
        nennt den Versatz der Paketzeitzone zum Tag."""
        still = csv_text(richtung=False).replace(",60,1.5,", ",60,0,")
        status, r = self.hochladen(still)
        self.assertEqual(status, 200, r)
        p = json.loads(self.sp.messreihe_pfad(r["id"]).read_text())
        self.assertEqual((p["richtung"], p["richtung_herkunft"]), (None, "Windstille"))
        tag = json.loads(self.sp.messreihe_pfad(r["id"]).read_text())["tage"][0]
        for modus, wind_min, erwartet in (("les", None, False), ("oberflaeche", None, True), ("rans", None, True),
                                          ("oberflaeche", 0, False)):
            q = {"id": r["id"], "standort": "hof", "tag": tag, "modus": modus}
            if wind_min is not None:
                q["wind_min"] = wind_min
            status, _, b = self.api("GET", "/api/messreihe/richtung_bedarf?" + urlencode(q))
            self.assertEqual((status, b), (200, {"benoetigt": erwartet}), (modus, wind_min))
        status, r2 = self.hochladen(csv_text(), name="mit_richtung")
        self.assertEqual(status, 200, r2)
        status, _, b = self.api("GET", "/api/messreihe/richtung_bedarf?" + urlencode(
            {"id": r2["id"], "standort": "hof", "tag": tag, "modus": "oberflaeche"}))
        self.assertEqual(b, {"benoetigt": False})
        for tag, versatz, anzeige in (("2026-07-20", 2, "MESZ, UTC+2"), ("2026-01-15", 1, "MEZ, UTC+1")):
            status, _, o = self.api("GET", "/api/ortszeit?" + urlencode({"standort": "hof", "tag": tag}))
            self.assertEqual((status, o["utc_versatz"], o["anzeige"], o["zeitzone"]), (200, versatz, anzeige, "Europe/Berlin"))
        status, _, o = self.api("GET", "/api/ortszeit?" + urlencode({"standort": "hof", "tag": "2026-10-25"}))
        self.assertTrue(o["umstellungstag"])
        # englische Oberfläche: CET und CEST statt MEZ und MESZ (creu 24.12.2026, C2)
        for tag, kuerzel, anzeige in (("2026-07-20", "CEST", "CEST, UTC+2"), ("2026-01-15", "CET", "CET, UTC+1")):
            status, _, o = self.api("GET", "/api/ortszeit?" + urlencode({"standort": "hof", "tag": tag}),
                                    headers={"cookie": "kc_sprache2=en"})
            self.assertEqual((status, o["kuerzel"], o["anzeige"]), (200, kuerzel, anzeige))
            self.assertNotIn("MEZ", o["anzeige"])

    # ------------------------------------------------------------ Zeile 3
    def test_zeile3_jede_pruefung_einzeln(self):
        gut = csv_text().splitlines()

        def mit(nr, alt, neu):
            z = list(gut)
            assert alt in z[nr], (z[nr], alt)
            z[nr] = z[nr].replace(alt, neu, 1)
            return "\n".join(z) + "\n"
        faelle = [
            ("Pflichtspalte", "\n".join([gut[0].replace(",rh,", ",feuchte,")] + gut[1:]) + "\n", {}, "csv_columns_missing", None),
            ("volle Stunde", mit(3, ":00:00,", ":30:00,"), {}, "csv_time_not_full_hour", 4),
            ("Versatz", mit(3, ":00:00,", ":00:00+02:00,"), {}, "csv_time_offset", 4),
            ("Zeit", mit(3, "2026-06-26T01:00:00", "26/06/2026 01:00"), {}, "csv_time_invalid", 4),
            ("Lücke", "\n".join(gut[:5] + gut[6:]) + "\n", {}, "csv_gap", 6),
            ("doppelt", "\n".join(gut[:5] + [gut[4]] + gut[5:]) + "\n", {}, "csv_time_duplicate", 6),
            ("leer", mit(5, ",60,1.5,", ",60,,"), {}, "csv_value_missing", 6),
            ("nicht endlich", mit(5, ",60,1.5,", ",60,nan,"), {}, "csv_value_invalid", 6),
            ("keine Zahl", mit(5, ",60,1.5,", ",sechzig,1.5,"), {}, "csv_value_invalid", 6),
            ("Strahlung teilweise", mit(7, ",100,340", ",,340"), {}, "csv_radiation_partial", 8),
            ("rh", mit(7, ",60,1.5,", ",101,1.5,"), {}, "csv_value_range", 8),
            ("wind", mit(7, ",60,1.5,", ",60,-0.1,"), {}, "csv_value_range", 8),
            ("richtung", mit(7, ",1.5,250,", ",1.5,361,"), {}, "csv_value_range", 8),
            ("Strahlung unter -4", csv_text(sw={6: (-4.1, 0)}), {}, "csv_value_below", 8),
            ("Fehlkennung -999", csv_text(sw={6: (0, -999)}), {}, "csv_value_below", 8),
            ("t_c", mit(7, gut[7].split(",")[1], "61.0"), {}, "csv_value_range", 8),
            ("p_hpa", mit(7, ",1001.5,", ",799,"), {}, "csv_value_range", 8),
            ("kein nutzbarer Tag", csv_text(stunden=50), {}, "no_usable_day", None),
            ("leer gesamt", gut[0] + "\n", {}, "csv_empty", None),
            ("Kodierung", "zeit_utc;t_c\n\x81", {}, "csv_encoding", None),     # weder UTF-8 noch Windows-1252
            ("Name", None, {"name": "Schule 2026"}, "name_invalid", None),
            ("Anbieter", None, {"anbieter": " "}, "field_required", None),
            ("Abrufdatum", None, {"abruf": "1.7.2026"}, "date_field_invalid", None),
            ("Bearbeitung", None, {"bearbeitung": "x" * 2001}, "field_too_long", None),
        ]
        for name, text, zusatz, code, zeile in faelle:
            with self.subTest(pruefung=name):
                inhalt = text.encode("latin-1") if name == "Kodierung" else text
                status, r = self.hochladen(inhalt, **zusatz)
                self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import." + code), r)
                if zeile is not None:
                    self.assertEqual(r["message"]["params"]["line"], zeile)
                    self.assertIn(f"Zeile {zeile}", r["message"]["text"])
                self.assertEqual(bestand(self.r / "projekte/hof"), {})
        status, r = self.hochladen(lage={"breite": None, "laenge": 8.7})
        self.assertEqual((status, r["message"]["code"]), (400, "msg.forcing.station_location_invalid"))
        status, r = self.hochladen(messhoehen_m={"wind": 500})
        self.assertEqual((status, r["message"]["code"]), (400, "msg.forcing.measurement_height_invalid"))
        status, r = self.roh("/api/messreihe/hochladen?" + urlencode({"standort": "hof", "angaben": "{kein json"}),
                             csv_text().encode())
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.field_required"))
        self.assertEqual(bestand(self.r / "projekte/hof"), {})

    # ------------------------------------------------------------ Zeile 4
    def zugaenge_aendern(self, aendern):
        datei = self.r / "benutzer_profile.json"
        d = json.loads(datei.read_text())
        aendern(d, d["zugaenge"][self.TESTZUGANG])
        from klimacheck_web import zugaenge as za
        datei.write_text(json.dumps(za.pruefe(d)))

    def test_zeile4_rollen_rechte_und_wetterliste(self):
        from klimacheck_web import zugaenge as za
        leer = {}
        self.zugang_cookie()

        def mitglied(d, z):
            andere = za.zugang_neu("leitung_hof", "passwort_leitung", "offen")
            d["zugaenge"]["leitung_hof"] = andere
            d["projekte"]["hof"].update(projektleitung=andere["id"], mitglieder=[andere["id"], z["id"]])
        self.zugaenge_aendern(mitglied)
        status, r = self.hochladen()                                   # Mitglied: nur die Projektleitung (Schritt 4)
        self.assertEqual((status, r["message"]["code"]), (403, "msg.access.member_lead_only"))
        status, r = self.hochladen(standort="fremd", name="fremd_x")   # leitet fremd weiter: erlaubt
        self.assertEqual(status, 200, r)
        self.zugaenge_aendern(lambda d, z: d["projekte"]["fremd"].update(
            projektleitung=d["zugaenge"]["leitung_hof"]["id"], mitglieder=[d["zugaenge"]["leitung_hof"]["id"]]))
        status, r = self.hochladen(standort="fremd", name="fremd_y")    # fremdes Projekt
        self.assertEqual(status, 403, r)
        self.assertIn(r["message"]["code"], ("msg.access.project_not_assigned", "msg.access.template_read_only"))
        self.assertFalse((self.r / "projekte/fremd/klima/fremd_y").exists())
        self.zugaenge_aendern(lambda d, z: z.update(gast=True))
        status, r = self.hochladen(standort="fremd", name="gast")
        self.assertEqual(status, 403, r)
        self.assertEqual(bestand(self.r / "projekte/hof"), leer)
        self.d["profile"]["ohne_wetter"] = dict(self.d["profile"]["offen"], titel="Ohne Wetter",
                                                rechte=[x for x in self.d["profile"]["offen"]["rechte"] if x != "wetter_bearbeiten"])
        self.d["profile"]["liste"] = dict(self.d["profile"]["offen"], titel="Wetterliste",
                                          unterricht=dict(self.d["profile"]["offen"]["unterricht"], wetter=["heisser_tag"]))
        for vorlage, code in (("ohne_wetter", "msg.access.permission_denied"),                 # Recht fehlt
                              ("liste", "msg.teaching_profile.weather_list_restricted")):          # Wetterliste
            with self.subTest(vorlage=vorlage):
                (self.r / "benutzer_profile.json").write_bytes(self._leere_zugangsdatei)
                self._testzugang_schluessel = None
                self.vorlage(vorlage)
                status, r = self.hochladen()
                self.assertEqual((status, r["message"]["code"]), (403, code), r)
                self.assertEqual(bestand(self.r / "projekte/hof"), leer)
        status, r = self.hochladen(admin=True, standort="fremd", name="admin_x")    # Admin: jedes Projekt
        self.assertEqual(status, 200, r)

    # ------------------------------------------------------------ Zeile 5
    def test_zeile5_zu_gross(self):
        status, r = self.hochladen(b"x" * (ri.CSV_MAX_BYTES + 1))
        self.assertEqual((status, r["message"]["code"], r["message"]["params"]), (413, "msg.series_import.too_large",
                                                                                   {"max_mb": 10}))
        status, r = self.try_hochladen(b"x" * (ri.TRY_MAX_BYTES + 1))
        self.assertEqual((status, r["message"]["params"]), (413, {"max_mb": 50}))
        bombe = zip_bytes({f"TRY2015_{KACHEL}_Somm.dat": b"0" * (ri.TRY_ENTPACKT_MAX_BYTES + 1)})
        self.assertLess(len(bombe), ri.TRY_MAX_BYTES)
        status, r = self.try_hochladen(bombe)
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.try_unpacked_too_large"))
        self.assertEqual((bestand(self.r / "projekte/hof"), bestand(self.r / "gemeinsam")), ({}, {}))

    # ------------------------------------------------------------ Zeile 6
    def test_zeile6_try_zip_neu_ergaenzung_pruefsummen_kacheln_pfade(self):
        somm, jahr = try_dat("Somm"), try_dat("Jahr")
        status, r = self.try_hochladen(zip_bytes({f"product/x/{somm[0]}": somm[1], "product/TRY-Handbuch.pdf": b"%PDF-1.4",
                                                  "product/liesmich.txt": b"fremd", f"../{try_dat('Wint')[0]}": try_dat("Wint")[1]}))
        self.assertEqual(status, 200, r)
        k = self.r / "gemeinsam/klima/try" / KACHEL
        self.assertEqual((r["kachel"], r["neu"], r["reihen_gebaut"]), (KACHEL, True, [f"try2015_somm_{KACHEL}"]))
        self.assertEqual(sorted(p.name for p in k.iterdir()),
                         ["HERKUNFT.md", "TRY-Handbuch.pdf", somm[0], try_dat("Wint")[0], "eingaben.sha256", "reihen"])
        self.assertFalse((self.r / "gemeinsam/klima" / try_dat("Wint")[0]).exists())          # keine Pfade aus der ZIP
        h = (k / "HERKUNFT.md").read_text()
        for teil in ("Bezugsweg:** manueller Download aus dem Klimaberatungsmodul", "Abrufdatum:** 2026-12-20",
                     "GeoNutzV", ri.QUELLENVERMERK, "Rechtswert        : 3915500 Meter"):
            self.assertIn(teil, h)
        summen = (k / "eingaben.sha256").read_text()
        self.assertIn(f"{hashlib.sha256(somm[1]).hexdigest()}  {somm[0]}", summen)
        g = json.loads((k / f"reihen/try2015_somm_{KACHEL}/try2015_somm_{KACHEL}_protokoll.json").read_text())
        self.assertEqual((g["gesamt"], g["tage"][0], g["tage"][-1], len(g["stunden"])), (True, "2015-01-03", "2015-12-30", 8760))
        self.assertIn("`../..`", (k / f"reihen/try2015_somm_{KACHEL}/HERKUNFT.md").read_text())
        status, _, liste = self.api("GET", "/api/messreihen")
        self.assertIn(r["reihen"][0], [x["id"] for x in liste])
        # Ergänzung: gleiche Somm (Prüfsumme gleich, vorhandene Datei genutzt), neue Jahr; vorhandene Gesamtreihe bleibt
        vorher_reihe = bestand(k / "reihen")
        status, r = self.try_hochladen(zip_bytes(dict([somm, jahr])), reihen="2015_somm,2015_jahr")
        self.assertEqual(status, 200, r)
        self.assertEqual((r["neu"], r["dateien_ergaenzt"], r["dateien_genutzt"], r["reihen_gebaut"], r["reihen_vorhanden"]),
                         (False, [jahr[0]], [somm[0]], [f"try2015_jahr_{KACHEL}"], [f"try2015_somm_{KACHEL}"]))
        self.assertEqual({p: v for p, v in bestand(k / "reihen").items() if "somm" in p}, vorher_reihe)
        self.assertIn(f"{hashlib.sha256(jahr[1]).hexdigest()}  {jahr[0]}", (k / "eingaben.sha256").read_text())
        self.assertEqual((k / "eingaben.sha256").read_text().count("\n"), 4)
        h2 = (k / "HERKUNFT.md").read_text()
        self.assertTrue(h2.startswith(h.rstrip("\n")))
        self.assertIn("## Ergänzt am", h2)
        self.assertIn(f"Neue Dateien:** `{jahr[0]}`", h2)
        # andere Prüfsumme: Meldung, nichts geändert
        vorher = bestand(self.r / "gemeinsam")
        status, r = self.try_hochladen(zip_bytes(dict([try_dat("Somm", t0=1.0), try_dat("Somm", 2045)])),
                                       reihen="2045_somm")
        self.assertEqual((status, r["message"]["code"], r["message"]["params"]["file"]),
                         (400, "msg.series_import.try_checksum_differs", somm[0]))
        self.assertEqual(bestand(self.r / "gemeinsam"), vorher)
        # zwei Kacheln
        status, r = self.try_hochladen(zip_bytes(dict([try_dat("Somm", kachel="111111111111"), try_dat("Somm", kachel="222222222222")])))
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.try_tile_count"))
        # einzelne .dat, falscher Kopf, zu wenige Stunden
        status, r = self.try_hochladen(try_dat("Somm", 2045)[1], datei=try_dat("Somm", 2045)[0], reihen="2045_somm")
        self.assertEqual((status, r["reihen_gebaut"]), (200, [f"try2045_somm_{KACHEL}"]))
        kaputt = try_dat("Wint", 2045)[1].replace(b"Hochwert ", b"Hoehe    ")
        status, r = self.try_hochladen(kaputt, datei=try_dat("Wint", 2045)[0], reihen="")
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.try_header_coordinates"))
        kurz = b"\n".join(try_dat("Wint", 2045)[1].split(b"\n")[:-30]) + b"\n"
        status, r = self.try_hochladen(kurz, datei=try_dat("Wint", 2045)[0], reihen="")
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.try_hours"))
        status, r = self.try_hochladen(b"keine zip", datei="x.zip")
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_import.try_zip_invalid"))
        self.assertFalse(list((self.r / "gemeinsam").rglob(".upload-*")))

    # ------------------------------------------------------------ Zeilen 8 und 9
    def test_zeile8_try_und_merker_nur_admin(self):
        somm = try_dat("Somm")
        for cookie in (True, False):
            status, r = self.try_hochladen(zip_bytes(dict([somm])), admin=False, cookie=cookie)
            self.assertEqual((status, r["message"]["code"]), (401, "msg.access.admin_login_required"))
        self.assertEqual(bestand(self.r / "gemeinsam"), {})
        status, r = self.try_hochladen(zip_bytes(dict([somm])))
        kennung = r["reihen"][0]
        protokoll = self.sp.messreihe_pfad(kennung)
        q = {"id": kennung, "name": "Hitze", "von": "2015-07-08", "bis": "2015-07-10"}
        for pfad, d in (("/api/admin/messreihe/periode", q), ("/api/admin/messreihe/periode/entfernen", {"id": kennung, "name": "Hitze"})):
            status, _, r = hilfe.asyncio.run(hilfe.asgi(self.server.app, "POST", pfad, d, self.zugang_cookie()))
            self.assertEqual((status, r["message"]["code"]), (401, "msg.access.admin_login_required"), pfad)
        self.assertFalse(perioden.pfad(protokoll).exists())

    def test_teil3_reihe_tags_nur_verwaltung_alle_sehen_protokoll_bytegleich(self):
        """Ein Formular Teil 3 A (creu 25.12.2026): Tags je Reihe; anlegen, ändern, löschen nur die Verwaltung; sehen
        alle, die die Reihe sehen; eigene Datei, Protokoll bytegleich."""
        from klimacheck_core import reihe_tags
        status, r = self.hochladen()
        kennung = r["id"]
        protokoll = self.sp.messreihe_pfad(kennung)
        vorher = protokoll.read_bytes()
        status, _, liste = self.api("GET", "/api/messreihen")
        self.assertEqual(next(x for x in liste if x["id"] == kennung)["tags"], [])          # ohne Tag wie bisher
        status, _, m = self.api("POST", "/api/admin/messreihe/tags", {"id": kennung, "tags": "x"})
        self.assertEqual((status, m["message"]["code"]), (401, "msg.access.admin_login_required"))
        self.assertFalse(reihe_tags.pfad(protokoll).exists())
        status, _, m = self.api("POST", "/api/admin/messreihe/tags", {"id": kennung, "tags": "Hitze, Schule,hitze"}, admin=True)
        self.assertEqual((status, m), (200, {"id": kennung, "tags": ["hitze", "schule"]}))
        status, _, liste = self.api("GET", "/api/messreihen")                 # Projektleitung sieht die Tags
        self.assertEqual(next(x for x in liste if x["id"] == kennung)["tags"], ["hitze", "schule"])
        status, _, m = self.api("POST", "/api/admin/messreihe/tags", {"id": kennung, "tags": ["<b>"]}, admin=True)
        self.assertEqual((status, m["message"]["code"]), (400, "msg.case_recipe.run_label_text_invalid"))
        status, _, m = self.api("POST", "/api/admin/messreihe/tags", {"id": "projekte/hof/klima/x/x_protokoll.json", "tags": "a"}, admin=True)
        self.assertEqual((status, m["message"]["code"]), (400, "msg.forcing.series_not_found"))   # wie bei den Merkern
        reihe_tags.pfad(protokoll).write_text("kaputt")                           # beschädigte Datei: Liste bleibt nutzbar
        status, _, liste = self.api("GET", "/api/messreihen")
        e = next(x for x in liste if x["id"] == kennung)
        self.assertEqual((status, e["tags"], e["tags_fehler"]["code"]), (200, [], "msg.series_tags.file_invalid"))
        self.assertTrue(e["tags_fehler"]["text"])
        status, _, m = self.api("POST", "/api/admin/messreihe/tags", {"id": kennung, "tags": ""}, admin=True)
        self.assertEqual((status, m["tags"]), (200, []))
        self.assertFalse(reihe_tags.pfad(protokoll).exists())
        self.assertEqual(protokoll.read_bytes(), vorher)
        log = [json.loads(z) for z in (self.r / "web.jsonl").read_text().splitlines()]
        self.assertTrue(any(z.get("aktion") == "messreihe_tags" and z.get("anzahl") == 2 for z in log))

    def test_zeile9_merker_anlegen_lesen_loeschen_protokoll_bytegleich(self):
        somm = try_dat("Somm")
        status, r = self.try_hochladen(zip_bytes(dict([somm])))
        kennung = r["reihen"][0]
        protokoll = self.sp.messreihe_pfad(kennung)
        vorher = protokoll.read_bytes()
        for name, von, bis in (("Hitze", "2015-07-08", "2015-07-10"), ("Spitze", "2015-07-19", "2015-07-21")):
            status, _, m = self.api("POST", "/api/admin/messreihe/periode",
                                    {"id": kennung, "name": name, "von": von, "bis": bis, "bemerkung": "TRY2015"}, admin=True)
            self.assertEqual((status, m["name"], m["von"], m["bis"]), (200, name, von, bis), m)
        for d, code in (({"name": "Hitze", "von": "2015-07-08", "bis": "2015-07-09"}, "name_exists"),
                        ({"name": "", "von": "2015-07-08", "bis": "2015-07-09"}, "name_invalid"),
                        ({"name": "x" * 41, "von": "2015-07-08", "bis": "2015-07-09"}, "name_invalid"),
                        ({"name": "Rand", "von": "2015-01-01", "bis": "2015-01-05"}, "outside_usable_days"),
                        ({"name": "Rück", "von": "2015-07-09", "bis": "2015-07-08"}, "range_order"),
                        ({"name": "Datum", "von": "08.07.2015", "bis": "2015-07-08"}, "date_invalid")):
            with self.subTest(code=code):
                status, _, e = self.api("POST", "/api/admin/messreihe/periode", {"id": kennung, **d}, admin=True)
                self.assertEqual((status, e["message"]["code"]), (400, "msg.series_period." + code))
        status, _, k = self.api("GET", "/api/messreihe/kalender?id=" + kennung)          # Zugang sieht die Merker
        self.assertEqual((status, [m["name"] for m in k["perioden"]]), (200, ["Hitze", "Spitze"]))
        self.assertEqual(protokoll.read_bytes(), vorher)                               # Protokoll bytegleich
        self.assertEqual(sorted(p.name for p in protokoll.parent.iterdir()),
                         ["HERKUNFT.md", f"try2015_somm_{KACHEL}_perioden.json", protokoll.name])
        status, _, r = self.api("POST", "/api/admin/messreihe/periode/entfernen", {"id": kennung, "name": "Hitze"}, admin=True)
        self.assertEqual((status, [m["name"] for m in r["perioden"]]), (200, ["Spitze"]))
        status, _, r = self.api("POST", "/api/admin/messreihe/periode/entfernen", {"id": kennung, "name": "Hitze"}, admin=True)
        self.assertEqual((status, r["message"]["code"]), (400, "msg.series_period.not_found"))
        self.assertEqual(protokoll.read_bytes(), vorher)
        # defekte Merkerdatei: Meldung, Kalender bleibt nutzbar
        perioden.pfad(protokoll).write_text("{kaputt")
        status, _, k = self.api("GET", "/api/messreihe/kalender?id=" + kennung)
        self.assertEqual((status, k["perioden"], k["perioden_fehler"]["code"]), (200, [], "msg.series_period.file_invalid"))
        self.assertTrue(k["perioden_fehler"]["text"])
        self.assertEqual(len(k["tage"]), 366)                  # 01.01. bis 31.12. und die Stunde 24 des 31.12.
        # nur Gesamtreihen
        status, r = self.hochladen()
        nicht_gesamt = protokoll.with_name("einzel_protokoll.json")
        nicht_gesamt.write_text(json.dumps({**json.loads(vorher), "gesamt": False}))
        with self.assertRaises(Meldung) as e:
            perioden.anlegen(nicht_gesamt, "x", "2015-07-08", "2015-07-08", daten=self.r)
        self.assertEqual(e.exception.code, "msg.series_period.full_series_only")

    def test_strahlung_keine_minimale_und_grosse_abweichung(self):
        """Korrektur creu 24.12.2026: Upload nimmt die Reihe in allen drei Fällen an; Antwort und HERKUNFT.md nennen
        dieselben Zahlen; Roh-CSV und Protokoll behalten den Messwert (-4 angenommen)."""
        # Index 12 = 2026-06-26T11:00 UTC (Zenitwinkel um 28°), Index 2 = 01:00 UTC (Nacht)
        faelle = (("ohne", {}, (0, 0, 0, None)),
                  ("minimal", {12: (600, 620), 2: (-4, -2), 3: (-2, -3)}, (4, 1, 0, None)),
                  ("gross", {12: (600, 700), 2: (0, 9), 13: (540, 560)}, (0, 1, 2, 100.0)))
        for name, sw, (negativ, minimal, gross, differenz) in faelle:
            with self.subTest(fall=name):
                text = csv_text(sw=sw)
                status, r = self.hochladen(text, name=f"strahlung_{name}")
                self.assertEqual(status, 200, r)
                s = r["strahlung"]
                self.assertEqual((s["negativ"], s["minimal"], s["gross"], s["gross_max_differenz_w_m2"], s["einstufung"]),
                                 (negativ, minimal, gross, differenz, "bsrn_stundenwerte"))
                h = (self.r / f"projekte/hof/klima/strahlung_{name}/HERKUNFT.md").read_text()
                if name == "ohne":                                     # ohne Abweichung kein Eintrag (Nachtrag)
                    self.assertNotIn("## Strahlung", h)
                else:
                    self.assertIn(f"negative Werte (global und diffus): {negativ}", h)
                    self.assertIn(f"Diffus über global: {minimal} minimal, {gross} groß", h)
                self.assertEqual((self.r / f"projekte/hof/eingaben/strahlung_{name}/reihe.csv").read_text(), text)
                p = json.loads(self.sp.messreihe_pfad(r["id"]).read_text())
                for i, (g, d) in sw.items():
                    gb = max(g, 0.0)                                   # sw_dir aus den begrenzten Werten (Nachtrag)
                    self.assertEqual((p["stunden"][i]["sw_global"], p["stunden"][i]["sw_dif"], p["stunden"][i]["sw_dir"]),
                                     (float(g), float(d), round(gb - min(max(d, 0.0), gb), 1)))
        self.assertIn("(größte Differenz 100,0 W/m²; UTC 2026-06-26T01:00:00, 2026-06-26T11:00:00)", h)
        self.assertEqual(s["gross_zeiten_utc"], ["2026-06-26T01:00:00", "2026-06-26T11:00:00"])   # Nacht: 9 > 5 W/m²
        self.assertIn(",-4,-2,", (self.r / "projekte/hof/eingaben/strahlung_minimal/reihe.csv").read_text())
        p = json.loads(self.sp.messreihe_pfad("projekte/hof/klima/strahlung_minimal/strahlung_minimal_protokoll.json").read_text())
        self.assertEqual((p["stunden"][3]["sw_global"], p["stunden"][3]["sw_dif"], p["stunden"][3]["sw_dir"]), (-2.0, -3.0, 0.0))

    def test_vorlage_zum_herunterladen(self):
        status, kopf, text = self.api("GET", "/api/messreihe/vorlage")
        self.assertEqual(status, 200)
        self.assertTrue(text.decode().startswith("zeit_utc,t_c,rh,wind,richtung,p_hpa,sw_global,sw_dif,lw,wasser_c\n"))
        self.assertEqual(ri.csv_stunden(text=text.decode())[0]["t_c"], 18.4)       # Vorlage besteht die Prüfung


class TryBestand(unittest.TestCase):
    """Punkt 5 (creu 24.12.2026): vorhandene Dateien selbst geprüft, nicht nur eingaben.sha256; Rücknahme von Dateien,
    eingaben.sha256 und HERKUNFT.md bei einem Fehler an jedem Ersetzungsschritt."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.wurzel = Path(self._tmp.name) / "try"
        self.somm, self.jahr = try_dat("Somm"), try_dat("Jahr")
        ri.try_hochladen([self.somm], "TRY.zip", "2026-12-20", [], wurzel=self.wurzel, jetzt="2026-12-24T10:00:00Z")
        self.k = self.wurzel / KACHEL

    def tearDown(self):
        self._tmp.cleanup()

    def laden(self, dateien, reihen=()):
        return ri.try_hochladen(dateien, "TRY.zip", "2026-12-20", list(reihen), wurzel=self.wurzel,
                                jetzt="2026-12-24T11:00:00Z")

    def abgelehnt(self, dateien, code):
        vorher = bestand(self.wurzel)
        with self.assertRaises(Meldung) as m:
            self.laden(dateien)
        self.assertEqual(m.exception.code, code)
        self.assertEqual(bestand(self.wurzel), vorher)                     # nichts geändert

    def test_veraenderte_bestandsdatei(self):
        (self.k / self.somm[0]).write_bytes(self.somm[1] + b"\n")          # weicht vom Eintrag ab
        self.abgelehnt([self.somm], "msg.series_import.try_stored_file_differs")
        self.abgelehnt([self.jahr], "msg.series_import.try_stored_file_differs")   # auch beim Ergänzen anderer Dateien

    def test_fehlende_bestandsdatei(self):
        (self.k / self.somm[0]).unlink()
        self.abgelehnt([try_dat("Somm", t0=1.0)], "msg.series_import.try_checksum_differs")   # andere Prüfsumme
        r = self.laden([self.somm])                                          # eingetragene Prüfsumme: wieder ergänzt
        self.assertEqual((r["dateien_ergaenzt"], r["dateien_wiederhergestellt"]), ([self.somm[0]], [self.somm[0]]))
        self.assertEqual((self.k / self.somm[0]).read_bytes(), self.somm[1])
        self.assertEqual((self.k / "eingaben.sha256").read_text().count(self.somm[0]), 1)
        self.assertIn(f"Fehlende Dateien wieder ergänzt (eingetragene Prüfsumme):** `{self.somm[0]}`",
                      (self.k / "HERKUNFT.md").read_text())

    def test_nicht_eingetragene_bestandsdatei(self):
        summen = self.k / "eingaben.sha256"
        summen.write_text("".join(z + "\n" for z in summen.read_text().splitlines() if self.somm[0] not in z))
        self.abgelehnt([try_dat("Somm", t0=1.0)], "msg.series_import.try_checksum_differs")
        r = self.laden([self.somm])                                          # gleicher Inhalt: Eintrag nachgetragen
        self.assertEqual((r["dateien_genutzt"], r["eintraege_nachgetragen"], r["dateien_ergaenzt"]),
                         ([self.somm[0]], [self.somm[0]], []))
        self.assertIn(f"{hashlib.sha256(self.somm[1]).hexdigest()}  {self.somm[0]}", summen.read_text())
        self.assertIn("Eintrag in eingaben.sha256 nachgetragen (gleicher Inhalt):**", (self.k / "HERKUNFT.md").read_text())

    def test_fehler_an_jedem_ersetzungsschritt(self):
        from unittest import mock
        import os as _os
        echt = {n: getattr(_os, n) for n in ("link", "rename", "replace")}
        aufrufe = []
        def wrapper(name, scheitern_bei):
            def f(*args, **kw):
                aufrufe.append((name, str(args[-1])))
                if len(aufrufe) == scheitern_bei:
                    raise OSError(f"Fehlereinfügung {name} {args[-1]}")
                return echt[name](*args, **kw)
            return f
        def lauf(scheitern_bei):
            aufrufe.clear()
            with mock.patch.multiple(ri.os, **{n: wrapper(n, scheitern_bei) for n in echt}):
                return self.laden([self.somm, self.jahr], ["2015_jahr"])
        vorher = bestand(self.wurzel)
        probe = Path(self._tmp.name) / "probe"
        import shutil
        shutil.copytree(self.wurzel, probe)                                  # Probelauf auf einer Kopie zählt die Schritte
        self.wurzel, original = probe, self.wurzel
        self.k = probe / KACHEL
        lauf(0)
        schritte = [a for a in aufrufe if str(self.k) in a[1] and ".vorbereitung" not in a[1]]
        ziele = [Path(a[1]).name for a in schritte]
        self.assertIn("eingaben.sha256", ziele)
        self.assertIn("HERKUNFT.md", ziele)
        self.assertIn(self.jahr[0], ziele)
        self.assertIn(f"try2015_jahr_{KACHEL}", ziele)
        self.wurzel, self.k = original, original / KACHEL
        geprueft = 0
        for i in range(1, len(aufrufe) + 1):
            with self.assertRaises(OSError, msg=f"Schritt {i}"):
                lauf(i)
            self.assertEqual(bestand(self.wurzel), vorher, f"Schritt {i}: {aufrufe[i - 1]}")
            geprueft += 1
        self.assertGreaterEqual(geprueft, 4)
        r = lauf(0)                                                          # danach geht es ohne Fehler durch
        self.assertEqual(r["reihen_gebaut"], [f"try2015_jahr_{KACHEL}"])


class FallAusUpload(unittest.TestCase):
    """Zeilen 1 und 7 (Fall wirklich gebaut) und 9 (altes Rezept mit Bodenquelle try lädt weiter), mit Paket wie im
    Webablauf (Speicher, fall_vorbereiten, rezept_bauen), ohne PALM."""

    def setUp(self):
        from klimacheck_core.standort import schreibe_paket
        self.tmp = tempfile.TemporaryDirectory()
        r = self.r = Path(self.tmp.name)
        s = hof_marburg()[0]
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r, daten=r,
                                  protokoll=r / "web.jsonl", batches=r / "batches"),
                           lader=lambda _o=None: (s, hof_marburg()[1]))
        schreibe_paket(s, self.sp.paket_ordner("hof"))
        (r / "projekte" / "hof").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def bauen(self, kennung, tag, modus="les", **k):
        v = self.sp.fall_vorbereiten("hof", "ist", tag=tag, von=10, bis=11, sonne_ab=None, modus=modus,
                                     antrieb_reihe=str(self.sp.messreihe_pfad(kennung)), **k)
        datei = Path(v["fallrezept"]["datei"])
        fj = self.sp.rezept_bauen(v["fall"], hashlib.sha256(datei.read_bytes()).hexdigest())
        return v, datei, fj

    def test_zeile1_fall_aus_hochgeladener_csv_am_ersten_nutzbaren_tag(self):
        r = self.sp.messreihe_hochladen("hof", angaben(), csv_text().encode(), "export.csv")
        k = self.sp.messreihe_kalender(r["id"])
        erster = next(d["tag"] for d in k["tage"] if d["nutzbar"])
        self.assertEqual(erster, "2026-06-28")                        # Sommer (MESZ)
        v, _, fj = self.bauen(r["id"], erster, boden_quelle="handwert", boden_tief_c=12.0, boden_begruendung="Test")
        p = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
        self.assertEqual((p["tage"], p["stunden"][0]["modellzeit"]), ([erster], "2026-06-26T23:00:00"))
        self.assertTrue(any(v["job"].rglob(f"{v['fall']}_static")), fj)               # Fall gebaut
        self.assertEqual((fj["antrieb_zuordnung"]["art"], fj["antrieb_zuordnung"]["standortfremd"]), ("CSV", False))
        self.assertNotIn("strahlung_begrenzt", fj["antrieb_reihe"])           # ohne Begrenzung keine Angabe
        with self.assertRaises(Meldung) as e:                           # Tag davor: Vorlauf ab 0 Uhr MESZ nicht gedeckt
            self.sp.fall_vorbereiten("hof", "ist", tag="2026-06-27", modus="les", antrieb_reihe=str(self.sp.messreihe_pfad(r["id"])),
                                     boden_quelle="handwert", boden_tief_c=12.0, boden_begruendung="Test")
        self.assertEqual(e.exception.code, "msg.forcing.series_day_not_covered")

    def test_tagesvorschau_bleibt_reihe_nach_fallbau_und_neuladen(self):
        """Die Tagesvorschau bleibt in MEZ und ohne den Mindestwind des gebauten Falls."""
        hoch = self.sp.messreihe_hochladen("hof", angaben(), csv_text().encode(), "export.csv")
        kennung, tag = hoch["id"], "2026-06-28"
        quelle = self.sp.messreihe_pfad(kennung)
        roh = self.r / "projekte/hof/eingaben/schule_2026-06/reihe.csv"
        original = (quelle.read_bytes(), roh.read_bytes())
        vorher = self.sp.messreihe_tag(kennung, tag)
        self.assertEqual(vorher["stunde"], list(range(24)))
        # 0 Uhr MEZ ist 23 Uhr UTC des Vortags: diese Temperatur steht ausdrücklich in der Test-CSV.
        self.assertEqual(vorher["t_c"][0], 29.5)
        self.assertEqual(vorher["wind"], [1.5] * 24)
        kalender = self.sp.messreihe_kalender(kennung)

        v, _, fj = self.bauen(kennung, tag, modus="oberflaeche", wind_min=3.0,
                             boden_quelle="handwert", boden_tief_c=12.0, boden_begruendung="Test")
        kopie_datei = v["job"] / f"{v['fall']}_antrieb_reihe.json"
        kopie = json.loads(kopie_datei.read_text())
        self.assertEqual({h["wind"] for h in kopie["stunden"]}, {3.0})
        self.assertEqual({h["wind_gemessen"] for h in kopie["stunden"]}, {1.5})
        self.assertEqual(fj["antrieb_reihe"]["wind_min"], 3.0)
        self.assertEqual(fj["ortszeit"]["utc_versatz"], 2)

        neu = Speicher(self.sp.k, lader=self.sp.lader)
        self.assertEqual(neu.messreihe_tag(kennung, tag), vorher)
        self.assertEqual(neu.messreihe_kalender(kennung), kalender)
        self.assertEqual((quelle.read_bytes(), roh.read_bytes()), original)
        self.assertEqual(json.loads(kopie_datei.read_text()), kopie)

    def test_fallbau_nur_an_palm_uebergebene_stunden(self):
        """Nachtrag Block C (creu 24.12.2026): Im Fall zählen nur die Stunden, die antrieb.strahlung_reihe an PALM
        übergibt (ab Rechenbeginn; der Vorlauf rechnet clear-sky); Begrenzung nur im Vorlauf ergibt keine Angabe, im
        Rechenfenster schon. fall.json antrieb_reihe.strahlung_begrenzt; die Reihenkopie behält den Messwert."""
        from klimacheck_web import report_data, run_report, sprachmodul
        # Lauf 28.06. 10–11 Uhr MESZ = 08:00 und 09:00 UTC (Index 57, 58); Index 36 = 27.06. 11:00 UTC liegt im Vorlauf
        nur_vorlauf = {36: (600, 700), 26: (-3, 1)}
        r = self.sp.messreihe_hochladen("hof", angaben(name="vorlauf"), csv_text(sw=nur_vorlauf).encode(), "export.csv")
        v, _, fj = self.bauen(r["id"], "2026-06-28", boden_quelle="handwert", boden_tief_c=12.0, boden_begruendung="Test")
        self.assertTrue(fj["strahlung_noetig"])                             # LES mit externer Strahlung
        self.assertNotIn("strahlung_begrenzt", fj["antrieb_reihe"])
        kopie = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
        st = {x["utc"]: x for x in kopie["stunden"]}
        self.assertEqual((st["2026-06-27T11:00:00"]["sw_dif"], st["2026-06-27T01:00:00"]["sw_global"]), (700.0, -3.0))
        im_fenster = {57: (480, 580), 58: (-2, -3)}
        r = self.sp.messreihe_hochladen("hof", angaben(name="fenster"), csv_text(sw=im_fenster).encode(), "export.csv")
        v, _, fj = self.bauen(r["id"], "2026-06-28", boden_quelle="handwert", boden_tief_c=12.0, boden_begruendung="Test")
        s = fj["antrieb_reihe"]["strahlung_begrenzt"]
        self.assertEqual((s["stunden"], s["begrenzt"], s["negativ"], s["minimal"], s["gross"], s["gross_max_differenz_w_m2"],
                          s["gross_zeiten_utc"], s["lage"]), (2, 2, 2, 0, 1, 100.0, ["2026-06-28T08:00:00"], "station"))
        strahlung = json.loads((v["job"] / f"{v['fall']}_strahlung.json").read_text())
        self.assertEqual((strahlung["rad_sw_in"], strahlung["rad_sw_in_dif"]), ([480.0, 0.0], [480.0, 0.0]))
        gebaut = json.loads(next(v["job"].glob("*_fall.json")).read_text())
        self.assertEqual(gebaut["antrieb_reihe"]["strahlung_begrenzt"], s)
        b = report_data.radiation_limit(gebaut)
        self.assertEqual((b.limited, b.negative, b.minimal, b.large, b.location), (2, 2, 0, 1, "station"))
        for sprache, teil in (("de", "größte Differenz 100 W/m², UTC 2026-06-28T08:00:00"),
                              ("en", "largest difference 100 W/m², UTC 2026-06-28T08:00:00")):
            katalog = sprachmodul.laden(sprache)
            text = run_report.radiation_limit_text(b, lambda k, **p: katalog[k].format_map(p),
                                                   lambda x, n=6: f"{x:.{n}f}".rstrip("0").rstrip("."))
            self.assertIn(teil, text)
        for modus in ("rans", "oberflaeche"):                          # Abschlusskorrektur: nur LES gibt Strahlung an PALM
            with self.subTest(modus=modus):
                v2, _, fj2 = self.bauen(r["id"], "2026-06-28", modus=modus, boden_quelle="handwert", boden_tief_c=12.0,
                                        boden_begruendung="Test")
                self.assertFalse(fj2["strahlung_noetig"])
                self.assertNotIn("strahlung_begrenzt", fj2["antrieb_reihe"])
                self.assertFalse((v2["job"] / f"{v2['fall']}_strahlung.json").exists())
        del gebaut["antrieb_reihe"]["strahlung_begrenzt"]              # alte fall.json ohne Angabe
        self.assertIsNone(report_data.radiation_limit(gebaut))
        self.assertIsNone(report_data.radiation_limit({"antrieb_reihe": None}))

    def test_teil3_tags_beim_anlegen_eingefroren_alte_faelle_unveraendert(self):
        """Teil 3 A 3: Tags werden beim Anlegen eines Falls in die Notizen eingefroren (notizen.reihe_tags, kein
        neuer Schlüssel in VORGABEN); spätere Änderungen an der Reihe ändern den Fall nicht; ohne Tags keine Notiz."""
        from klimacheck_core import reihe_tags
        from klimacheck_web import report_data
        r = self.sp.messreihe_hochladen("hof", angaben(), csv_text().encode(), "export.csv")
        bw = {"boden_quelle": "handwert", "boden_tief_c": 12.0, "boden_begruendung": "Test"}
        v0, datei0, fj0 = self.bauen(r["id"], "2026-06-28", modus="oberflaeche", **bw)
        self.assertNotIn("reihe_tags", fallrezept.laden(datei0)["notizen"])
        self.assertNotIn("reihe_tags", fj0)
        self.assertIsNone(report_data.series_tags(fj0))
        self.sp.messreihe_tags_setzen(r["id"], "Hitze, Schule")
        # Tags zählen nicht zur Laufkennung: zweiter Fall mit anderer Bodentemperatur (creu 29.12.2026)
        v, datei, fj = self.bauen(r["id"], "2026-06-28", modus="oberflaeche", **dict(bw, boden_tief_c=12.5))
        self.assertNotIn("reihe_tags", fallrezept.VORGABEN)
        self.assertEqual(fallrezept.laden(datei)["notizen"]["reihe_tags"], "hitze, schule")
        self.assertEqual(fj["reihe_tags"], "hitze, schule")
        self.assertEqual(report_data.series_tags(fj), ["hitze", "schule"])
        vorher = datei.read_bytes()
        self.sp.messreihe_tags_setzen(r["id"], "")
        self.assertEqual(datei.read_bytes(), vorher)
        self.assertEqual(reihe_tags.lesen(self.sp.messreihe_pfad(r["id"])), [])
        f = next(x for x in self.sp.faelle() if x["fall"] == v["fall"])
        self.assertIn("puffer_angabe", f)
        self.assertIsNone(f["puffer_angabe"])                                       # Oberfläche: kein Puffer
        self.assertFalse(f["generator_korrektur_fehlt"])
        # Prüfbericht C9 (creu 25.12.2026): schmaler Rand für die Ergebnisseite, wie fall.json rand_oberflaeche
        self.assertEqual(set(f["rand_angabe"]), {"rasen_m", "umgebung_m"})
        self.assertEqual(f["rand_angabe"]["rasen_m"], {k: float(v) for k, v in fj["rand_oberflaeche"]["rasen_m"].items()})
        self.assertTrue(all(v >= 2.0 for v in f["rand_angabe"]["rasen_m"].values()))

    def test_zeile7_und_9_try_upload_bodenquelle_try_merker_altes_rezept(self):
        r = self.sp.try_hochladen("TRY.zip", zip_bytes(dict([try_dat("Somm")])), "2026-12-20", ["2015_somm"])
        kennung = r["reihen"][0]
        v, datei, fj = self.bauen(kennung, "2015-07-09", boden_quelle="try")
        self.assertTrue(any(v["job"].rglob(f"{v['fall']}_static")), fj)               # Fall gebaut
        self.assertEqual((fj["boden"]["bodenquelle"], fj["boden"]["verfahren"], fj["boden"]["tage_in_reihe"]),
                         ("try", "jahreswelle", 365))
        self.assertEqual(fj["antrieb_zuordnung"]["zelle_der_reihe"], fj["antrieb_zuordnung"]["zelle_des_falls"])
        quellen = fallrezept.laden(datei)["pruefsummen"]
        self.assertIn(str(self.sp.messreihe_pfad(kennung)), quellen)               # Bodenquelle: die Gesamtreihe
        # Zeile 9: Merker in eigener Datei; das Rezept mit dieser Bodenquelle prüft und baut weiter
        protokoll = self.sp.messreihe_pfad(kennung)
        vorher = protokoll.read_bytes()
        self.sp.messreihe_periode_anlegen(kennung, "Hitze", "2015-07-08", "2015-07-10", "TRY2015")
        self.assertEqual(protokoll.read_bytes(), vorher)
        fallrezept.eingaben_pruefen(fallrezept.laden(datei))          # Prüfsummen unverändert: Rezept gilt weiter
        v2, _, _ = self.bauen(kennung, "2015-07-08", boden_quelle="try")   # erster Tag des Merkers, neuer Fall
        self.assertTrue(any(v2["job"].rglob(f"{v2['fall']}_static")))
        self.sp.messreihe_periode_entfernen(kennung, "Hitze")
        fallrezept.eingaben_pruefen(fallrezept.laden(datei))


if __name__ == "__main__":
    unittest.main()
