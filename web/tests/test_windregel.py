"""Block B1 23.12.2026: Wind- und Pufferregel (DECISIONS W2/W3) auf den Webwegen mit echtem Fallbau.

Falltabelle des Auftrags B1 mit der Antwort creu 23.12.2026: Zeilen 1 bis 12, 17, 18 und 20. Gebaut wird über
Speicher.rezept_bauen (fall_bauen.py --rezept) aus einem geschriebenen Standortpaket; PALM läuft nicht.
"""
import datetime as dt
import hashlib
import json
import math
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

WEB = Path(__file__).resolve().parents[1]
REPO = WEB.parent
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "validation" / "palm" / "les_tag"))
from klimacheck_core import fallrezept  # noqa: E402
from klimacheck_core.domain import puffer_stetig, puffer_zellen  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_core.standort import lage_aus_paket, schreibe_paket  # noqa: E402
from klimacheck_web.speicher import Konfig, Speicher  # noqa: E402
from test_web import hof, stammzellen_oeffnen  # noqa: E402

TAG = "2015-07-05"
BODEN = dict(boden_quelle="handwert", boden_tief_c=10.0, boden_begruendung="Test")
FENSTER = dict(von=10, bis=13, sonne_ab=None)          # 08–11 UTC, vier Randzeitpunkte
T0 = dt.datetime(2015, 7, 1, 1)                        # Modellzeit der ersten Stunde (MEZ)


def drehende_richtung(h):
    return (200.0 + 10.0 * (h % 24)) % 360.0           # 280° bis 310° im Rechenfenster


class Basis(unittest.TestCase):
    drehung = 0.0

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = self.r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        s = stammzellen_oeffnen(replace(hof()[0], drehung_grad=self.drehung))     # Stammzelle im gedrehten Gitter
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r, daten=r,
                                  protokoll=r / "web.jsonl", batches=r / "batches"),
                           lader=lambda _o=None: (s, hof()[1]))
        schreibe_paket(s, self.sp.paket_ordner("hof"))
        self.zelle = lage_aus_paket(self.sp.paket_ordner("hof"))["zelle_3034"]
        self.try_reihe = self.reihe("ganz")

    def reihe(self, name, *, wind=lambda h: 2.0, richtung=drehende_richtung, kopf=None):
        k = self.r / "gemeinsam" / "klima" / "try" / "z" / "reihen" / name
        k.mkdir(parents=True)
        st = []
        for h in range(10 * 24):
            s = {"modellzeit": (T0 + dt.timedelta(hours=h)).isoformat(),
                 "utc": (T0 + dt.timedelta(hours=h - 1)).isoformat(), "t_c": 20.0 + (h % 24) / 2, "rh": 60.0,
                 "wind_gemessen": wind(h), "wind": wind(h), "p_hpa": 1000.0, "sw_global": 0.0, "sw_dif": 0.0,
                 "lw": 380.0}
            if richtung is not None:
                s["richtung_gemessen"] = richtung(h)
            st.append(s)
        pfad = k / f"{name}_protokoll.json"
        pfad.write_text(json.dumps({"quelle": {"art": "TRY"}, "station": "TRY x", "gesamt": True, "richtung": 180.0,
                                    "richtung_herkunft": "Vektormittel", "tage": [f"2015-07-{d:02d}" for d in range(3, 10)],
                                    "stunden": st, "messhoehen_m": {"wind": 10.0, "t": 2.0}, "zelle_3034": self.zelle,
                                    **(kopf or {})}))
        return str(pfad)

    def neu(self, *, reihe=True, modus="les", **kw):
        if reihe:
            kw = {"antrieb_reihe": self.try_reihe if reihe is True else reihe, **BODEN, **kw}
        return self.sp.fall_vorbereiten("hof", "ist", tag=TAG, modus=modus, **{**FENSTER, **kw})

    def bauen(self, v):
        return self.sp.rezept_bauen(v["fall"], v["fallrezept"]["sha256"])

    def rechnung(self, v):
        return fallrezept.laden(Path(v["fallrezept"]["datei"]))["rechnung"]

    def kopie(self, fall):
        return json.loads((self.sp.k.jobs / fall / f"{fall}_antrieb_reihe.json").read_text(encoding="utf-8"))

    def yaml_richtung(self, fall):
        """Richtung im Modellrahmen je YAML-Zeitpunkt aus u, v der höchsten Ebene."""
        import yaml
        y = yaml.safe_load((self.sp.k.jobs / fall / f"{fall}.yaml").read_text(encoding="utf-8"))
        u, v = (np.array(y["synthetic"]["prof_vars"][k]["profiles"], dtype=float)[:, -1] for k in ("u", "v"))
        zeiten = [z if isinstance(z, dt.datetime) else dt.datetime.fromisoformat(str(z))
                  for z in y["synthetic"]["prof_vars"]["u"]["times"]]
        return zeiten, np.degrees(np.arctan2(-u, -v)) % 360.0, y

    def stufig(self, fj, richtung_modell):
        """Zellen nach der Regel bis 23.12.2026 (puffer_zellen) für den Kern des Pakets. Mit FFT-Anpassung im Fall
        (fall.json fft, neue LES ab 25.12.2026) dieselben Breiten ohne Rundung auf VIELFACHES, danach domain.fft_zellen
        wie im Fallbau."""
        import fall_bauen as fb
        from klimacheck_core.domain import fft_zellen
        hm, f = fj["h_max_m"], fj["puffer_faktor"]
        if fj.get("fft"):
            n, _ = puffer_zellen((20, 30), 1.0, richtung_modell, f * hm, 2 * f * hm, f / 2 * hm, 1, False)
            return fft_zellen((20, 30), n, fj["fft"]["anpassung"], fj["fft"].get("unten"))[0]
        n, _ = puffer_zellen((20, 30), 1.0, richtung_modell, f * hm, 2 * f * hm, f / 2 * hm, fb.VIELFACHES,
                             fb.FFT_RUNDUNG)
        return n


class Zeile1Bis3(Basis):
    def test_1_les_try_gesamtreihe_var_stetig(self):
        v = self.neu()
        r = self.rechnung(v)
        self.assertEqual((r["richtung_regel"], r["puffer_regel"]), ("var", "stetig"))
        kopie = self.kopie(v["fall"])
        self.assertTrue(all(h["richtung_fall"] == h["richtung_gemessen"] for h in kopie["stunden"]))
        self.assertEqual(kopie["richtung_fall_vermerk"], {"regel": "var", "interpoliert": 0, "uhrzeiten_utc": [],
                                                          "laengste_luecke_h": 0})
        fj = self.bauen(v)
        self.assertEqual((fj["windregel"]["richtung_regel"], fj["windregel"]["puffer_regel"]), ("var", "stetig"))
        zeiten, richtung, y = self.yaml_richtung(v["fall"])
        self.assertIn("Richtung je Stunde", (self.sp.k.jobs / v["fall"] / f"{v['fall']}.yaml").read_text().splitlines()[0])
        nach_zeit = {dt.datetime.fromisoformat(h["utc"]): h for h in kopie["stunden"]}
        soll = [(nach_zeit[z]["richtung_fall"] - self.drehung) % 360.0 for z in zeiten]
        np.testing.assert_allclose(richtung, soll, atol=0.02)          # u, v in der YAML auf 3 Stellen
        self.assertGreater(np.ptp(richtung), 20.0)                     # die Richtung wechselt im Fenster
        # Puffer je Seite (F-d) aus genau den Randzeitpunkten
        st = puffer_stetig([(nach_zeit[z]["wind"], (nach_zeit[z]["richtung_fall"] - self.drehung) % 360.0)
                            for z in zeiten], 2.0, fj["h_max_m"])
        for seite, w in fj["windregel"]["puffer_seiten"].items():
            self.assertAlmostEqual(w["breite_m"], st["breite_m"][seite], places=5)
            self.assertEqual((w["E"], w["A"]), (st["E"][seite], st["A"][seite]))
        z = {s: w["zellen"] for s, w in fj["windregel"]["puffer_seiten"].items()}
        self.assertEqual(fj["zellen"][:2], [30 + z["west"] + z["ost"], 20 + z["sued"] + z["nord"]])
        self.assertIsNone(fj["puffer_m"])
        self.assertEqual(z, fj["puffer"]["zellen"])


class Zeile2GedrehtesGitter(Zeile1Bis3):
    """Zeile 2: wie Zeile 1 mit drehung_grad 30 (Richtung je Stunde im Modellrahmen)."""
    drehung = 30.0

    def test_drehung_im_fall(self):
        fj = self.bauen(self.neu())
        self.assertEqual(fj["drehung_grad"], 30.0)


class Zeile3EigeneReihe(Basis):
    def test_3_luecken_vermerk_und_quelle_unveraendert(self):
        luecke = {104: None, 105: None, 106: None}                  # 08–10 UTC ohne Richtung, Wind > 0
        richtung = lambda h: luecke.get(h, 350.0 if h < 104 else 10.0)     # noqa: E731
        quelle = self.reihe("luecke", richtung=richtung)
        vorher = hashlib.sha256(Path(quelle).read_bytes()).hexdigest()
        v = self.neu(reihe=quelle)
        kopie = {h["utc"]: h for h in self.kopie(v["fall"])["stunden"]}
        self.assertEqual(hashlib.sha256(Path(quelle).read_bytes()).hexdigest(), vorher)
        werte = [round(kopie[f"2015-07-05T{i:02d}:00:00"]["richtung_fall"], 6) for i in range(7, 12)]
        self.assertEqual(werte, [350.0, 355.0, 0.0, 5.0, 10.0])        # 350° → 10° über 0°
        vermerk = self.kopie(v["fall"])["richtung_fall_vermerk"]
        self.assertEqual((vermerk["interpoliert"], vermerk["laengste_luecke_h"]), (3, 3))
        self.assertEqual(vermerk["uhrzeiten_utc"], [f"2015-07-05T{i:02d}:00:00" for i in (8, 9, 10)])
        fj = self.bauen(v)
        self.assertEqual(fj["windregel"]["richtung_fall_vermerk"], vermerk)


class Zeile4Bis7(Basis):
    def test_4_reihe_ohne_richtung_braucht_feste_richtung_im_fall(self):
        # Grundsatz W2 (creu 24.12.2026): Wind über 0 ohne Richtung nie; früher galt still das Übersichtsmittel 180°
        reihe = self.reihe("ohne", richtung=None)
        with self.assertRaises(Meldung) as e:
            self.neu(reihe=reihe)
        self.assertEqual(e.exception.code, "msg.forcing.case_direction_required")
        self.assertEqual(list(self.sp.k.jobs.glob("*")) if self.sp.k.jobs.exists() else [], [])   # Abbruch beim Anlegen
        v = self.neu(reihe=reihe, richtung_fest=180.0)
        r = self.rechnung(v)
        self.assertEqual((r["richtung_regel"], r["puffer_regel"]), ("fix", "stetig"))
        kopie = self.kopie(v["fall"])
        self.assertEqual((kopie["richtung"], kopie["richtung_herkunft"]), (180.0, "im Fall vorgegeben"))
        self.assertEqual(kopie["richtung_fall_vermerk"]["grund"], "richtung_im_fall")
        self.assertFalse(any("richtung_fall" in h for h in kopie["stunden"]))
        fj = self.bauen(v)
        self.assertEqual((fj["windregel"]["richtung_grund"], fj["antrieb"]["richtung"]), ("richtung_im_fall", 180.0))
        self.assertEqual(fj["puffer"]["zellen"], self.stufig(fj, 180.0))       # bei 180° Zellen wie bisher
        with self.assertRaises(Meldung) as e:                                   # Reihe mit Richtung: abgelehnt
            self.neu(richtung_fest=90.0)
        self.assertEqual(e.exception.code, "msg.forcing.case_direction_not_allowed")

    def test_5_vorgegebene_richtung(self):
        for richtung in (180.0, 210.0):
            with self.subTest(richtung=richtung):
                quelle = self.reihe(f"vorgabe{int(richtung)}", richtung=lambda h: 90.0,
                                    kopf={"richtung": richtung, "richtung_herkunft": "--richtung"})
                v = self.neu(reihe=quelle)
                self.assertEqual(self.rechnung(v)["richtung_regel"], "fix")
                fj = self.bauen(v)
                self.assertEqual((fj["windregel"]["richtung_grund"], fj["windregel"]["puffer_regel"]),
                                 ("richtung_vorgegeben", "stetig"))
                self.assertFalse(any("richtung_fall" in h for h in self.kopie(v["fall"])["stunden"]))
                b = {s: w["breite_m"] / fj["h_max_m"] for s, w in fj["windregel"]["puffer_seiten"].items()}
                if richtung == 180.0:
                    self.assertEqual(fj["puffer"]["zellen"], self.stufig(fj, 180.0))
                else:
                    self.assertEqual([round(b[s], 2) for s in ("west", "sued", "ost", "nord")], [1.15, 2.0, 2.31, 4.0])

    def test_6_idealtag(self):
        for richtung in (None, 225.0, 210.0):
            with self.subTest(richtung=richtung):
                werte = None if richtung is None else {"richtung": richtung}
                v = self.neu(reihe=False, wetter_werte=werte)
                r = self.rechnung(v)
                self.assertEqual((r["richtung_regel"], r["puffer_regel"]), ("fix", "stetig"))
                fj = self.bauen(v)
                self.assertEqual(fj["windregel"]["richtung_grund"], "idealtag")
                b = {s: w["breite_m"] / fj["h_max_m"] for s, w in fj["windregel"]["puffer_seiten"].items()}
                if richtung == 210.0:
                    self.assertEqual([round(b[s], 2) for s in ("west", "sued", "ost", "nord")], [1.15, 2.0, 2.31, 4.0])
                else:
                    self.assertEqual(fj["puffer"]["zellen"], self.stufig(fj, richtung or 180.0))

    def test_6b_idealtag_windstill_ohne_richtung(self):
        """Grundsatz W2 (creu 24.12.2026): Wind 0 hat keine Richtung. Ein windstiller Idealtag mit richtung null läuft
        auf dem Webweg durch Rezept und Fallbau (LES, Oberfläche, RANS); Wind über 0 mit null ergibt genau
        msg.forcing.wind_without_direction, beim Rezept wie beim Meteo-Profil."""
        from klimacheck_core.antrieb import ANTRIEB_FELDER, SimpleForcing
        from klimacheck_web import sprachmodul
        for modus in ("les", "oberflaeche", "rans"):
            with self.subTest(modus=modus):
                v = self.neu(reihe=False, modus=modus, wetter_werte={"wind_10m": 0.0, "richtung": None})
                fj = self.bauen(v)
                self.assertIsNone(fj["antrieb"]["richtung"])
                # Oberfläche: schmaler Rand ohne Windpuffer, kein Pufferzusatz (Teil 4a-B, creu 25.12.2026)
                self.assertEqual(fj["windregel"]["puffer_zusatz"],
                                 None if modus == "oberflaeche" else "windstill_ohne_richtung")
        with self.assertRaises(Meldung) as m:
            self.neu(reihe=False, wetter_werte={"wind_10m": 2.0, "richtung": None})
        self.assertEqual(m.exception.code, "msg.forcing.wind_without_direction")
        for sprache in ("de", "en"):
            text = sprachmodul.text(m.exception.code, m.exception.params, sprache)
            self.assertTrue(text and "{" not in text and not text.startswith("msg."), (sprache, text))
        vorgabe = SimpleForcing()
        w = {k: getattr(vorgabe, k) for k in ANTRIEB_FELDER}
        self.sp.antrieb_speichern("still", dict(w, wind_10m=0.0, richtung=None))
        self.assertIsNone(self.sp.antrieb("still")["werte"]["richtung"])
        with self.assertRaises(Meldung) as m:
            self.sp.antrieb_speichern("still_wind", dict(w, richtung=None))
        self.assertEqual(m.exception.code, "msg.forcing.wind_without_direction")

    def test_7_windstill_im_fenster_rueckfall_stufig(self):
        still = lambda h: 0.0 if 103 <= h <= 108 else 2.0             # noqa: E731  06–11 UTC windstill
        v = self.neu(reihe=self.reihe("still", wind=still))
        self.assertEqual(self.rechnung(v)["puffer_regel"], "stetig")
        fj = self.bauen(v)
        w = fj["windregel"]
        self.assertEqual((w["richtung_regel"], w["puffer_regel"], w["puffer_zusatz"]), ("var", "stufig", "windstill"))
        self.assertNotIn("puffer_seiten", w)
        self.assertEqual(fj["puffer"]["zellen"], self.stufig(fj, fj["antrieb"]["richtung"]))
        self.assertEqual(fj["puffer_m"]["luv"], 2.0 * fj["h_max_m"])


class Zeile8Bis12(Basis):
    def test_8_oberflaeche_und_rans_fix_stufig(self):
        for modus in ("oberflaeche", "rans"):
            for reihe in (True, False):
                with self.subTest(modus=modus, reihe=reihe):
                    v = self.neu(modus=modus, reihe=reihe, **({"bis": 14} if modus == "rans" else {}))
                    r = self.rechnung(v)
                    self.assertEqual((r["richtung_regel"], r["puffer_regel"]), ("fix", "stufig"))
                    if reihe:
                        kopie = self.kopie(v["fall"])
                        self.assertFalse(any("richtung_fall" in h for h in kopie["stunden"]))
                        self.assertNotIn("richtung_fall_vermerk", kopie)
                    fj = self.bauen(v)
                    self.assertEqual(fj["windregel"]["richtung_grund"], "rechenart")
                    if modus == "oberflaeche":   # schmaler Rand statt Windpuffer (Teil 4a-B, creu 25.12.2026)
                        import fall_bauen as fb
                        from klimacheck_core.domain import rand_oberflaeche
                        self.assertEqual((r["puffer"], fj["puffer_m"]), (0.0, None))
                        self.assertEqual(fj["puffer"]["zellen"],
                                         rand_oberflaeche((20, 30), 1.0, None, fb.VIELFACHES)["zellen"])
                    else:
                        self.assertEqual(fj["puffer"]["zellen"], self.stufig(fj, fj["antrieb"]["richtung"]))

    def test_9_batch_wie_hauptseite(self):
        from klimacheck_web.batch import Batches
        b = Batches(self.sp, self.r / "batches")
        eintrag = {"einstellungen": {"modus": "les", "tag": TAG, "antrieb_reihe": self.try_reihe, **BODEN, **FENSTER}}
        with unittest.mock.patch.object(self.sp, "palmrun_pruefen"), \
                unittest.mock.patch.object(self.sp, "lokaler_auftrag"):
            # Zeilen 16, 24, 25, 27 (Nachtrag B1): Batch und projekt.py (über Batches.anlegen) mit derselben Meldung
            # wie die anderen Wege; neues Rezept ohne Faktor: Meldung
            for zusatz, code in (({"richtung_regel": "var"}, "msg.case_recipe.wind_rule_not_settable"),
                                 ({"puffer_regel": "stetig"}, "msg.case_recipe.wind_rule_not_settable"),
                                 ({"stufe": 2}, "msg.case_recipe.buffer_level_not_settable"),
                                 ({"puffer": None}, "msg.case_recipe.buffer_factor_required")):
                with self.subTest(zusatz=zusatz), self.assertRaises(Meldung) as e:
                    b.anlegen("b_regel", "hof", [{"einstellungen": {**eintrag["einstellungen"], **zusatz}}])
                self.assertEqual(e.exception.code, code)
            self.assertEqual(list((self.r / "jobs").glob("*/*_rezept.json")), [])
            try:
                b.anlegen("b1", "hof", [eintrag])
            except Exception:                                           # noqa: BLE001 Startskript braucht palmrun
                pass
        rezepte = list((self.r / "jobs").glob("*/*_rezept.json"))
        self.assertEqual(len(rezepte), 1)
        r = fallrezept.laden(rezepte[0])
        self.assertEqual((r["rechnung"]["richtung_regel"], r["rechnung"]["puffer_regel"]), ("var", "stetig"))
        self.assertEqual(r["notizen"].get("batch"), "b1")

    def _alt_machen(self, v, *, ohne_richtung_fall=True):
        """Vorlage im Stand vor B1: Rezept ohne die Felder, Reihenkopie ohne richtung_fall, Prüfsummen neu."""
        pfad = Path(v["fallrezept"]["datei"])
        d = json.loads(pfad.read_text(encoding="utf-8"))
        for k in fallrezept.REGELFELDER:
            del d["rechnung"][k]
        kopie = Path(d["eingaben"]["antrieb_reihe"]) if d["eingaben"]["antrieb_reihe"] else None
        if kopie is not None and ohne_richtung_fall:
            p = json.loads(kopie.read_text(encoding="utf-8"))
            p.pop("richtung_fall_vermerk", None)
            for h in p["stunden"]:
                h.pop("richtung_fall", None)
            kopie.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        d["pruefsummen"] = fallrezept._quellen(d["eingaben"]) | fallrezept._bodenquellen(d)
        pfad.write_bytes(fallrezept._json_bytes(d))
        alt = fallrezept.laden(pfad)
        self.assertEqual((alt["rechnung"]["richtung_regel"], alt["rechnung"]["puffer_regel"]), ("fix", "stufig"))
        return d, fallrezept.sha256(pfad), {p: p.read_bytes() for p in pfad.parent.iterdir() if p.is_file()}

    def test_10_kopie_alter_les_vorlage(self):
        v = self.neu()
        d, sha, vorher = self._alt_machen(v)
        neu = self.sp.rezept_kopieren(v["fall"], sha, dict(d["rechnung"]))
        r = neu["rezept"]
        self.assertEqual((r["rechnung"]["richtung_regel"], r["rechnung"]["puffer_regel"]), ("var", "stetig"))
        kopie = self.kopie(neu["fall"])
        self.assertTrue(all(h["richtung_fall"] is not None for h in kopie["stunden"]))
        fallrezept.laden(Path(r["jobs"]) / neu["fall"] / f"{neu['fall']}_rezept.json")     # Prüfsummen stimmen
        self.assertEqual(r["pruefsummen"][r["eingaben"]["antrieb_reihe"]],
                         hashlib.sha256(Path(r["eingaben"]["antrieb_reihe"]).read_bytes()).hexdigest())
        self.assertEqual({p: p.read_bytes() for p in vorher}, vorher)          # Vorlage bytegleich
        fj = self.sp.rezept_bauen(neu["fall"], neu["sha256"])
        self.assertEqual(fj["windregel"]["richtung_regel"], "var")

    def test_11_kopie_oberflaeche_auf_les_und_angehobener_wind(self):
        v = self.neu(modus="oberflaeche")
        d, sha, vorher = self._alt_machen(v)
        neu = self.sp.rezept_kopieren(v["fall"], sha, {**d["rechnung"], "modus": "les"})
        self.assertEqual(neu["rezept"]["rechnung"]["richtung_regel"], "var")
        self.assertTrue(any(h.get("richtung_fall") for h in self.kopie(neu["fall"])["stunden"]))
        self.assertEqual({p: p.read_bytes() for p in vorher}, vorher)
        # Mindestwind-Regeln unverändert: Vorlage mit angehobenem Wind nicht auf LES (DECISIONS W1, F2)
        schwach = self.neu(modus="oberflaeche", reihe=self.reihe("schwach", wind=lambda h: 0.3))
        d, sha, _ = self._alt_machen(schwach)
        with self.assertRaises(Meldung) as e:
            self.sp.rezept_kopieren(schwach["fall"], sha, {**d["rechnung"], "modus": "les"})
        self.assertEqual(e.exception.code, "msg.case_recipe.copy_les_with_raised_wind")

    def test_12_kopie_rans_und_oberflaeche_bleiben_stufig(self):
        for modus in ("rans", "oberflaeche"):
            with self.subTest(modus=modus):
                v = self.neu(modus=modus, **({"bis": 14} if modus == "rans" else {}))
                fj_alt = self.bauen(v)
                rz = self.sp.fall_rezept(v["fall"])
                r = rz["rezept"]["rechnung"]          # Kopie mit anderer Endstunde: sonst derselbe Lauf (creu 29.12.2026)
                neu = self.sp.rezept_kopieren(v["fall"], rz["sha256"], dict(r, bis=r["bis"] + 1))
                self.assertEqual((neu["rezept"]["rechnung"]["richtung_regel"], neu["rezept"]["rechnung"]["puffer_regel"]),
                                 ("fix", "stufig"))
                self.assertFalse(any("richtung_fall" in h for h in self.kopie(neu["fall"])["stunden"]))
                fj = self.sp.rezept_bauen(neu["fall"], neu["sha256"])
                self.assertEqual((fj["puffer"]["zellen"], fj["zellen"]), (fj_alt["puffer"]["zellen"], fj_alt["zellen"]))

    def test_kopie_les_auf_oberflaeche_behaelt_richtung_fall(self):
        v = self.neu()
        rz = self.sp.fall_rezept(v["fall"])
        neu = self.sp.rezept_kopieren(v["fall"], rz["sha256"], {**rz["rezept"]["rechnung"], "modus": "oberflaeche",
                                                                "wind_min": rz["rezept"]["rechnung"]["wind_min"]})
        self.assertEqual(neu["rezept"]["rechnung"]["richtung_regel"], "fix")
        self.assertEqual(Path(neu["rezept"]["eingaben"]["antrieb_reihe"]).read_bytes(),
                         Path(rz["rezept"]["eingaben"]["antrieb_reihe"]).read_bytes())


class Zeile17Profilansicht(Basis):
    drehung = 30.0

    def test_17_u_v_je_stunde_und_alter_fall(self):
        v = self.neu()
        fj = self.bauen(v)
        p = self.sp.fall_profile(v["fall"])
        self.assertEqual(p["richtung_regel"], "var")
        u, w = np.array(p["u_ms"])[:, -1], np.array(p["v_ms"])[:, -1]
        richtung = np.degrees(np.arctan2(-u, -w)) % 360.0
        _, yaml_richtung, _ = self.yaml_richtung(v["fall"])
        np.testing.assert_allclose(richtung, yaml_richtung, atol=1.0)          # wie gerechnet (2 Stellen gerundet)
        # älterer Fall: fall.json ohne windregel → feste Richtung
        datei = self.sp.k.jobs / v["fall"] / f"{v['fall']}_fall.json"
        alt = {k: x for k, x in fj.items() if k != "windregel"}
        datei.write_text(json.dumps(alt), encoding="utf-8")
        p = self.sp.fall_profile(v["fall"])
        self.assertEqual(p["richtung_regel"], "fix")
        u, w = np.array(p["u_ms"])[:, -1], np.array(p["v_ms"])[:, -1]
        np.testing.assert_allclose(np.degrees(np.arctan2(-u, -w)) % 360.0, fj["antrieb"]["richtung"], atol=1.0)


class Zeile18Laufmappe(unittest.TestCase):
    def test_18_texte_in_allen_rechenarten(self):
        from klimacheck_web.laufmappe import windregel_text
        faelle = (({"windregel": {"richtung_regel": "var", "richtung_grund": None, "puffer_regel": "stetig",
                                  "puffer_zusatz": None}},
                   "Richtung je Stunde; Puffer stetig je Seite aus dem Wind"),
                  ({"windregel": {"richtung_regel": "var", "richtung_grund": None, "puffer_regel": "stufig",
                                  "puffer_zusatz": "windstill"}},
                   "Richtung je Stunde; Puffer stufig nach einer Richtung (Regel bis 23.12.2026) (windstill)"),
                  ({"windregel": {"richtung_regel": "fix", "richtung_grund": "idealtag", "puffer_regel": "stetig",
                                  "puffer_zusatz": None}},
                   "feste Richtung (Idealtag); Puffer stetig je Seite aus dem Wind"),
                  ({"modus": "rans"}, "feste Richtung (Oberfläche/RANS); Puffer stufig nach einer Richtung (Regel bis 23.12.2026)"),
                  ({"modus": "les"}, "feste Richtung (Rezept ohne Angabe); Puffer stufig nach einer Richtung (Regel bis 23.12.2026)"))
        for fj, text in faelle:
            with self.subTest(fj=fj):
                self.assertEqual(windregel_text(fj, html_text=False), text)
        self.assertEqual(windregel_text({"modus": "oberflaeche"}, "en", html_text=False),
                         "fixed direction (surface mode/RANS); stepped buffer from one direction (rule until 23.12.2026)")


class HmaxVorschau(Basis):
    def test_hmax_wie_fallbau_anker_und_szene(self):
        """Prüfbericht C1 (creu 25.12.2026): Die FFT-Vorschau nimmt h_max wie fall_bauen: max(Anker, h_max der Szene).
        Ein zu kleiner Anker (Formular oder Vorlage) ergibt das h_max der Szene (Baum 10 m), ein größerer bleibt."""
        e = dict(tag=TAG, modus="les", puffer=1.0, pufferart="gleichmaessig", kontext=0.0, von=10, bis=13, sonne_ab=None)
        self.assertEqual(self.sp.fft_vorschau("hof", szenario="ist", _hmax=1.0, **e)["h_max_m"], 10.0)
        self.assertEqual(self.sp.fft_vorschau("hof", szenario="ist", _hmax=25.0, **e)["h_max_m"], 25.0)
        self.assertEqual(self.sp.fft_vorschau("hof", szenario="ist", **e)["h_max_m"], 10.0)
        v = self.neu(reihe=False, rechenwerte={"hmax": 1.0})                     # Vorlage mit zu kleinem Anker
        self.assertEqual(self.rechnung(v)["hmax"], 1.0)
        self.assertEqual(self.sp.fft_vorschau("hof", vorlage=v["fall"], **e)["h_max_m"], 10.0)


class UmgebungOpenData(Basis):
    """Prüfbericht C10 (creu 25.12.2026): Paket wie der OpenData-Import mit Umgebung um das Untersuchungsgebiet
    (dynamik_ausdehnung, hier 30 m je Seite). Umgebung 30 m bei der Oberflächenrechnung: 30 m Umgebung und mindestens
    2 m Rasen je Seite, ausgewertet wird nur das Untersuchungsgebiet; mehr als im Paket abgelehnt."""

    def setUp(self):
        from klimacheck_core.standort import Baum, Standort
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = self.r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        ny, nx = 80, 90
        geb = np.zeros((ny, nx)); geb[5:10, 5:12] = 8.0; geb[40:44, 40:46] = 9.0   # Haus in Umgebung und Gebiet
        boden = np.full((ny, nx), 4); boden[geb > 0] = 0
        her = np.full((ny, nx), 3); her[geb > 0] = 2
        s = Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, her,
                     [Baum(1045.5, 2035.5, 10.0, 3.0, 2.5, "mittel", "ist")])
        stammzellen_oeffnen(s)
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r, daten=r,
                                  protokoll=r / "web.jsonl", batches=r / "batches"),
                           lader=lambda _o=None: (s, self.kopf))
        ordner = self.sp.paket_ordner("hof")
        schreibe_paket(s, ordner)
        kopf = json.loads((ordner / "paket.json").read_text(encoding="utf-8"))
        kopf["dynamik_ausdehnung"] = [30, 50, 30, 60]          # Untersuchungsgebiet 20 × 30 m, 30 m Umgebung je Seite
        (ordner / "paket.json").write_text(json.dumps(kopf), encoding="utf-8")
        self.kopf = kopf
        self.zelle = lage_aus_paket(ordner)["zelle_3034"]

    def test_umgebung_30_m_oberflaeche(self):
        self.assertEqual(self.sp.zustand("hof", "ist")["umgebung_m"], {"west": 30.0, "sued": 30.0, "ost": 30.0, "nord": 30.0})
        with self.assertRaises(Meldung) as m:
            self.neu(reihe=False, modus="oberflaeche", kontext=31.0)
        self.assertEqual(m.exception.code, "msg.case_recipe.context_too_large")
        v = self.neu(reihe=False, modus="oberflaeche", kontext=30.0)
        self.assertEqual(self.rechnung(v)["kontext"], 30.0)
        fj = self.bauen(v)
        rand = fj["rand_oberflaeche"]
        self.assertEqual(rand["umgebung_m"], {"west": 30.0, "sued": 30.0, "ost": 30.0, "nord": 30.0})
        self.assertTrue(all(w >= 2.0 for w in rand["rasen_m"].values()), rand)
        kern = np.load(self.sp.k.jobs / v["fall"] / f"{v['fall']}_kern.npy")
        self.assertEqual(int(kern.sum()), 20 * 30)                     # ausgewertet nur das Untersuchungsgebiet
        zeilen, spalten = np.where(kern)
        self.assertEqual((zeilen.max() - zeilen.min() + 1, spalten.max() - spalten.min() + 1), (20, 30))
        # Paket ohne Umgebung: 0 je Seite, jede Umgebung abgelehnt
        del self.kopf["dynamik_ausdehnung"]
        (self.sp.paket_ordner("hof") / "paket.json").write_text(json.dumps(self.kopf), encoding="utf-8")
        self.assertEqual(set(self.sp.zustand("hof", "ist")["umgebung_m"].values()), {0.0})
        with self.assertRaises(Meldung):
            self.neu(reihe=False, modus="oberflaeche", kontext=5.0)


class Zeile31VorbereiteteAltfaelle(Basis):
    """Zweiter Nachtrag B1, Punkt 3: vor dem 23.12.2026 vorbereitete, ungebaute Fälle (Rezept und Schnappschuss mit
    stufe, mit und ohne puffer) starten mit und ohne Unterrichtsprofil und bauen aus dem vorhandenen Rezept nach dem
    Lesepfad (Stufe, wenn puffer None); kein neues Rezept, keine Meldung buffer_factor_required. Der Bytevergleich
    zu b2c7389 läuft außerhalb der Suite."""

    def altfall(self, puffer):
        """Rezept und Schnappschuss im Stand vor B1 (Oberflächenweg und LES-Idealtag: stufe 1, puffer wie angegeben,
        ohne richtung_regel/puffer_regel); Prüfsumme der Rezeptdatei neu."""
        # eigenes Ensemble-Mitglied je Aufruf: gleiche Parameter ergäben denselben Lauf (Laufkennung, creu 29.12.2026)
        v = self.neu(reihe=False, ensemble=0 if puffer == 2.0 else 1)
        pfad = Path(v["fallrezept"]["datei"])
        d = json.loads(pfad.read_text(encoding="utf-8"))
        d["rechnung"].update(stufe=1, puffer=puffer)
        for k in fallrezept.REGELFELDER:
            del d["rechnung"][k]
        pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        job = self.sp.k.jobs / v["fall"]
        # Schnappschuss wie profile.snapshot vor B1 unter dem Unterrichtsprofil (Rechenwerte des Profils, dazu stufe)
        from klimacheck_web import profile
        werte = profile.rechenwerte(json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["unterricht"])
        (job / f"{v['fall']}_webprofil.json").write_text(json.dumps({"standort_id": "hof", "einstellungen": {
            **werte, "stufe": 1, "puffer": puffer}}, ensure_ascii=False, indent=2) + "\n")
        return v["fall"], hashlib.sha256(pfad.read_bytes()).hexdigest(), pfad

    def test_31_starten_und_bauen_mit_und_ohne_profil(self):
        import fall_bauen as fb
        from klimacheck_web import profile
        vorlage = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]
        unterricht = vorlage["unterricht"]                       # alle Recheneinstellungen fest (puffer 2,0)
        self.assertEqual(unterricht["rechnung"]["veraenderbar"], [])
        for puffer in (2.0, None):
            with self.subTest(puffer=puffer):
                fall, sha, pfad = self.altfall(puffer)
                vorher = pfad.read_bytes()
                for p in (unterricht, vorlage["offen"], None):    # mit festem und offenem Profil, ohne Profil
                    profile.start_pruefen(self.sp, p, fall)
                f = self.sp.rezept_bauen(fall, sha)
                self.assertEqual(pfad.read_bytes(), vorher)                         # kein neues Rezept
                self.assertEqual(sorted(x.name for x in self.sp.k.jobs.glob("*/*_rezept.json")).count(pfad.name), 1)
                fj = json.loads((self.sp.k.jobs / fall / f"{fall}_fall.json").read_text(encoding="utf-8"))
                self.assertEqual((fj["stufe"], fj["puffer_faktor"]), (1, puffer))
                self.assertEqual(fj["windregel"]["puffer_regel"], "stufig")
                faktoren = fb.STUFEN[1] if puffer is None else (puffer, 2 * puffer, puffer / 2)
                hm = fj["h_max_m"]
                self.assertEqual(fj["puffer_m"], dict(zip(("luv", "lee", "seite"), (k * hm for k in faktoren))))
                self.assertIn("fall", f)


class Zeile30Aufrufer(Basis):
    """Zweiter Nachtrag B1, Punkt 2: scripts/fall_ableiten.py schickte die Rechnung der Vorlage samt Pufferstufe und
    Wind-/Pufferregel unmittelbar an fallrezept.pruefen; jetzt über fallrezept.vorbereiten ohne diese Schlüssel."""

    def ableiten(self, v, fall, modus):
        sys.path.insert(0, str(REPO / "scripts"))
        import fall_ableiten
        return fall_ableiten.ableiten(fallrezept.laden(Path(v["fallrezept"]["datei"])), fall, modus=modus)

    def test_30_fall_ableiten_ohne_gesperrte_schluessel(self):
        les = self.neu()                                                   # var/stetig mit Messreihe
        d = self.ableiten(les, "kc_abgeleitet_ofl", "oberflaeche")
        self.assertEqual((d["rechnung"]["stufe"], d["rechnung"]["richtung_regel"], d["rechnung"]["puffer_regel"]),
                         (None, "fix", "stufig"))
        self.assertEqual(Path(d["eingaben"]["antrieb_reihe"]).parent.name, "kc_abgeleitet_ofl")   # eingefroren
        ofl = self.neu(modus="oberflaeche")
        d = self.ableiten(ofl, "kc_abgeleitet_les", "les")                 # Kopie ohne richtung_fall: ergänzt
        self.assertEqual((d["rechnung"]["richtung_regel"], d["rechnung"]["puffer_regel"]), ("var", "stetig"))
        self.assertIn("richtung_fall_vermerk", json.loads(Path(d["eingaben"]["antrieb_reihe"]).read_text()))
        self.assertNotIn("richtung_fall_vermerk", self.kopie(ofl["fall"]))              # Vorlage unverändert
        # Vorlage mit Pufferstufe (vor B1) und Faktor: ohne Stufe abgeleitet (ohne Faktor: Zeile 34)
        alt = self.neu(reihe=False)
        pfad = Path(alt["fallrezept"]["datei"])
        roh = json.loads(pfad.read_text(encoding="utf-8"))
        r = dict(roh["rechnung"], stufe=1, puffer=2.0)
        for k in fallrezept.REGELFELDER:
            r.pop(k)
        pfad.write_text(json.dumps(dict(roh, rechnung=r)), encoding="utf-8")
        d = self.ableiten(alt, "kc_abgeleitet_stufe", None)
        self.assertEqual((d["rechnung"]["stufe"], d["rechnung"]["puffer"], d["rechnung"]["puffer_regel"]),
                         (None, 2.0, "stetig"))


class Zeile34FallAbleitenPuffer(Basis):
    """Dritter Nachtrag B1 (creu 23.12.2026): scripts/fall_ableiten.py --puffer F (0,25–10); ohne Option der Faktor
    der Vorlage, ohne Faktor in der Vorlage (alte Pufferstufe) die Vorgabe 2,0 mit Hinweis und Vermerk.
    Seit Teil 4a-B (creu 25.12.2026) erhält eine abgeleitete Oberflächenrechnung immer den schmalen Rand; der Faktor
    gilt darum hier für die Ableitung als LES (--modus les)."""

    def setUp(self):
        super().setUp()
        sys.path.insert(0, str(REPO / "scripts"))
        import fall_ableiten
        self.fa = fall_ableiten

    def vorlage(self, stufe, puffer):
        # je Aufruf eine andere Endstunde: gleiche Parameter ergäben denselben Lauf (Laufkennung, creu 29.12.2026)
        self._vorlagen = getattr(self, "_vorlagen", 0) + 1
        v = self.neu(reihe=False, modus="oberflaeche", bis=FENSTER["bis"] + self._vorlagen)
        pfad = Path(v["fallrezept"]["datei"])
        roh = json.loads(pfad.read_text(encoding="utf-8"))
        r = dict(roh["rechnung"], stufe=stufe, puffer=puffer)
        if stufe is not None:
            for k in getattr(fallrezept, "REGELFELDER", ()):    # Rezepte vor B1 ohne Regelfelder
                r.pop(k, None)
        pfad.write_text(json.dumps(dict(roh, rechnung=r)), encoding="utf-8")
        return v["fall"]

    def main(self, *args, sprache="de"):
        import contextlib, io
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            self.assertEqual(self.fa.main(["--jobs", str(self.sp.k.jobs), "--nur-rezept", "--sprache", sprache, *args]), 0)
        return aus.getvalue()

    def rezept(self, fall):
        return fallrezept.laden(self.sp.k.jobs / fall / f"{fall}_rezept.json")

    def test_34_vorlage_mit_faktor_uebernommen(self):
        von = self.vorlage(None, 3.5)
        aus = self.main("--von", von, "--fall", "kc_f34a", "--modus", "les")
        d = self.rezept("kc_f34a")
        self.assertEqual((d["rechnung"]["puffer"], d["rechnung"]["stufe"]), (3.5, None))
        self.assertNotIn("puffer_vermerk", d["notizen"])
        self.assertNotIn("Hinweis", aus)

    def test_34_vorlage_mit_stufe_ohne_faktor_vorgabe_mit_vermerk(self):
        for sprache, hinweis, vermerk in (
                ("de", "Hinweis: Die Vorlage hat die Pufferstufe 3 und keinen Pufferfaktor; gesetzt ist die Vorgabe 2.0",
                 "Vorlage mit Pufferstufe 3, Faktor 2.0 gesetzt"),
                ("en", "Note: the template has buffer level 3 and no buffer factor; the default 2.0 is set",
                 "Template with buffer level 3, factor 2.0 set")):
            with self.subTest(sprache=sprache):
                von = self.vorlage(3, None)
                aus = self.main("--von", von, "--fall", f"kc_f34b_{sprache}", "--modus", "les", sprache=sprache)
                d = self.rezept(f"kc_f34b_{sprache}")
                self.assertEqual((d["rechnung"]["puffer"], d["rechnung"]["stufe"]), (2.0, None))
                self.assertIn(hinweis, aus)
                self.assertEqual(d["notizen"]["puffer_vorlage_stufe"], "3")
                self.assertEqual(d["notizen"]["puffer_vermerk"], vermerk)

    def test_34_puffer_gesetzt(self):
        for stufe, puffer in ((None, 3.5), (2, None)):
            with self.subTest(stufe=stufe, puffer=puffer):
                von = self.vorlage(stufe, puffer)
                fall = f"kc_f34c_{stufe}"
                aus = self.main("--von", von, "--fall", fall, "--puffer", "0.25", "--modus", "les")
                d = self.rezept(fall)
                self.assertEqual((d["rechnung"]["puffer"], d["rechnung"]["stufe"]), (0.25, None))
                self.assertNotIn("puffer_vermerk", d["notizen"])
                self.assertNotIn("Hinweis", aus)
        von = self.vorlage(None, 3.5)                    # als Oberfläche abgeleitet: schmaler Rand (Teil 4a-B)
        self.main("--von", von, "--fall", "kc_f34d", "--puffer", "4")
        self.assertEqual(self.rezept("kc_f34d")["rechnung"]["puffer"], 0.0)
        import contextlib, io
        for wert in ("0.2", "10.5", "x"):
            with self.subTest(wert=wert), contextlib.redirect_stderr(io.StringIO()) as fehler:
                with self.assertRaises(SystemExit):
                    self.fa.main(["--jobs", str(self.sp.k.jobs), "--von", "x", "--fall", "y", "--puffer", wert,
                                  "--sprache", "de"])
                self.assertIn(f"Pufferfaktor {wert} ungültig; erlaubt 0.25 bis 10.0", fehler.getvalue())


class Zeile39FallAbleitenMindestwind(Basis):
    """Vierter Nachtrag B1, Mangel M1, Antwort creu 24.12.2026: scripts/fall_ableiten.py nach LES prüft wie die Webkopie
    (fallrezept.kopie_les_pruefen): angehobener Wind der Reihenkopie ergibt die Meldung der Webkopie, vor dem neuen
    Jobordner; eine Vorlage mit wind_min 0,5 ohne angehobene Stunde und eine LES-Vorlage bleiben ableitbar, die Kopie
    behält wind_min der Vorlage (DECISIONS W1, F2)."""

    def ableiten(self, v, fall):
        sys.path.insert(0, str(REPO / "scripts"))
        import fall_ableiten
        return fall_ableiten.ableiten(fallrezept.laden(Path(v["fallrezept"]["datei"])), fall, modus="les")

    def test_39_ableiten_nach_les_wie_webkopie(self):
        schwach = self.reihe("schwach", wind=lambda h: 0.3)
        ofl = self.neu(reihe=schwach, modus="oberflaeche")                 # 0,3 m/s gemessen, eingefroren 0,5 m/s
        self.assertTrue(any(h["wind"] > h["wind_gemessen"] for h in self.kopie(ofl["fall"])["stunden"]))
        fall = "kc_f39_angehoben"
        with self.assertRaises(Meldung) as e:
            self.ableiten(ofl, fall)
        self.assertEqual(e.exception.code, "msg.case_recipe.copy_les_with_raised_wind")
        self.assertFalse((self.sp.k.jobs / fall).exists())
        rz = fallrezept.laden(Path(ofl["fallrezept"]["datei"]))             # die Webkopie meldet dasselbe
        vorher = sorted(p.name for p in self.sp.k.jobs.iterdir())
        with self.assertRaises(Meldung) as e:
            self.sp.rezept_kopieren(ofl["fall"], ofl["fallrezept"]["sha256"], dict(rz["rechnung"], modus="les"))
        self.assertEqual(e.exception.code, "msg.case_recipe.copy_les_with_raised_wind")
        self.assertEqual(sorted(p.name for p in self.sp.k.jobs.iterdir()), vorher)
        ofl_min = self.neu(modus="oberflaeche", wind_min=0.5)               # 2 m/s gemessen: nicht angehoben
        self.assertEqual(self.rechnung(ofl_min)["wind_min"], 0.5)
        d = self.ableiten(ofl_min, "kc_f39_min")
        self.assertEqual((d["rechnung"]["modus"], d["rechnung"]["wind_min"]), ("les", 0.5))
        rz = fallrezept.laden(Path(ofl_min["fallrezept"]["datei"]))         # Webkopie wie das Ableiten
        neu = self.sp.rezept_kopieren(ofl_min["fall"], ofl_min["fallrezept"]["sha256"], dict(rz["rechnung"], modus="les"))
        self.assertEqual((neu["rezept"]["rechnung"]["modus"], neu["rezept"]["rechnung"]["wind_min"]), ("les", 0.5))
        les = self.neu()                                                   # LES mit gemessenem Wind
        d = self.ableiten(les, "kc_f39_les")
        self.assertEqual((d["rechnung"]["modus"], d["rechnung"]["wind_min"]), ("les", self.rechnung(les)["wind_min"]))


class Zeile29DokuOhnePufferstufe(unittest.TestCase):
    """Zweiter Nachtrag B1, Punkt 1: Doku, Hilfequellen, Werkzeuglisten, Skripte und Oberflächentexte nennen die
    Pufferstufe nicht mehr als Eingabe (docs/handbuch und docs/intern ausgenommen)."""

    def dateien(self):
        for ordner, muster in (("docs", "**/*.md"), ("scripts", "*.py"), ("site/gemeinsam/scripts", "*.py"),
                               ("install", "*.sh"), ("install", "*.md"), ("validation/palm", "**/*.md")):
            for q in sorted((REPO / ordner).glob(muster)):
                if not {"handbuch", "intern"} & set(q.relative_to(REPO).parts):
                    yield q
        yield from (REPO / n for n in ("README.md", "web/README.md", "web/klimacheck_web/i18n/werkzeuge/en.json"))

    def test_29_suche_findet_keine_pufferstufe_als_eingabe(self):
        import re
        aufruf = re.compile(r"--stufe(?:\s+[0-9]|\s+1\|2\|3)")
        treffer = [f"{q.relative_to(REPO)}:{n}" for q in self.dateien()
                   for n, z in enumerate(q.read_text(encoding="utf-8").splitlines(), 1) if aufruf.search(z)]
        self.assertEqual(treffer, [])
        for name in ("web/klimacheck_web/static/index.html", "web/klimacheck_web/static/fallformular.js",
                     "web/klimacheck_web/i18n/de.json", "web/klimacheck_web/i18n/en.json"):
            text = (REPO / name).read_text(encoding="utf-8")
            for alt in ("Stufenvorgabe", "preview_default_buffer", "ui.case_form.buffer.", "ui.case_form.help.buffer_level",
                        "Pufferstufe verwenden"):
                self.assertNotIn(alt, text, name)
        for name in ("site/gemeinsam/rechenprofile.json", "web/klimacheck_web/unterrichtsprofile.json"):
            self.assertNotIn('"stufe"', (REPO / name).read_text(encoding="utf-8"), name)
        for name, kopf in (("docs/i18n/codes-rezepte.csv", "fall,rechnung.stufe,"), ("docs/i18n/codes-fall.csv", "stufe,")):
            zeile, = [z for z in (REPO / name).read_text(encoding="utf-8").splitlines() if z.startswith(kopf)]
            self.assertIn("nur alte Rezepte (Lesepfad); keine Eingabe mehr, Pufferfaktor Vorgabe 2.0", zeile)


class Zeile20Vergleich(unittest.TestCase):
    """Zeile 20: Hinweis ohne Sperre bei verschiedener Regel an Karte, Tagesgang und Vergleichsbericht."""

    def setUp(self):
        from test_bericht import Vergleichsgitter
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._fall = Vergleichsgitter.fall

    def fall(self, name, kelvin, windregel=None):
        p = self._fall(self, name, kelvin)
        kopf = p / f"{name}_fall.json"
        d = json.loads(kopf.read_text())
        if windregel is not None:
            d["windregel"] = windregel
        kopf.write_text(json.dumps(d))
        return p

    def test_20_karte_tagesgang_und_vergleichsbericht(self):
        import importlib
        from unittest import mock
        from klimacheck_web import bericht as b
        var = {"richtung_regel": "var", "richtung_grund": None, "puffer_regel": "stetig", "puffer_zusatz": None}
        fix = {"richtung_regel": "fix", "richtung_grund": "idealtag", "puffer_regel": "stetig", "puffer_zusatz": None}
        self.fall("alt", 303.)                                      # Altfall ohne Angabe (auch ohne Rezept)
        self.fall("neu", 299., var)
        self.fall("neu2", 299., var)
        self.fall("ideal", 299., fix)
        sp = Speicher(Konfig(daten=self.root, jobs=self.root, pakete=self.root / "pakete",
                             protokoll=self.root / "web.jsonl", batches=self.root / "batches"))
        with mock.patch("klimacheck_web.speicher.Speicher", return_value=sp):
            server = importlib.import_module("klimacheck_web.server")
        with mock.patch.object(server, "sp", sp):
            for a, z, hinweis in (("alt", "neu", True), ("neu", "neu2", False), ("neu", "ideal", True),
                                  ("alt", "alt", False)):
                with self.subTest(a=a, b=z):
                    karte = server.ergebnis(a, "tsurf", vergleich=z)
                    reihe = server.ergebnis_reihe(server.Reihe(fall=a, vergleich=z, groesse="tsurf",
                                                               orte=[{"i": 0, "j": 0}]))
                    self.assertEqual(bool(karte["hinweise"]), hinweis)
                    self.assertEqual(bool(reihe["hinweise"]), hinweis)
                    self.assertNotIn("hinweis", reihe)                  # vorhandener Hinweis unverändert
                    if hinweis:
                        self.assertIn("Wind- und Pufferregel der Läufe verschieden", karte["hinweise"][0])
                    _, _, datei, html = b.vergleich(self.root / a, a, self.root / z, z)[:4]
                    u = json.loads(datei.read_text())["unterschiede"]
                    self.assertEqual("hinweise" in u, hinweis)
                    self.assertIn("tsurf", u)
            englisch = server.ergebnis("alt", "tsurf", vergleich="neu", sprache="en")["hinweise"][0]
            self.assertIn("The runs use different wind and buffer rules", englisch)


class OrtszeitKopie(Basis):
    """Punkt 7 (creu 24.12.2026): eine Kopie bestimmt den Versatz zu ihrem Tag neu (Juli UTC+2 → Januar UTC+1); ein
    mitgegebener abweichender Wert wird abgelehnt; die Vorlage behält ihren Wert."""

    def test_kopie_juli_nach_januar(self):
        from klimacheck_core.meldungen import Meldung
        v = self.sp.fall_vorbereiten("hof", "ist", tag="2026-07-20", modus="oberflaeche", **FENSTER)
        alt = self.rechnung(v)
        self.assertEqual(alt["utc_versatz"], 2)
        k = self.sp.rezept_kopieren(v["fall"], v["fallrezept"]["sha256"], {**alt, "tag": "2026-01-15"})
        self.assertEqual((k["rezept"]["rechnung"]["utc_versatz"], k["rezept"]["rechnung"]["tag"]), (1, "2026-01-15"))
        self.assertEqual(self.rechnung(v)["utc_versatz"], 2)                   # Vorlage unverändert
        with self.assertRaises(Meldung) as m:
            self.sp.rezept_kopieren(v["fall"], v["fallrezept"]["sha256"], {**alt, "tag": "2026-01-15", "utc_versatz": 3})
        self.assertEqual(m.exception.code, "msg.local_time.utc_offset_differs")


if __name__ == "__main__":
    unittest.main()


class Pufferart(Basis):
    """Pufferart gleichmäßig (creu 25.12.2026) auf dem Webweg (Speicher), im Batch und über die API: N · h_max auf
    allen Seiten, winddamp ein; Oberfläche und RANS lehnen die Wahl ab; Vorgabe „wind“ baut wie bisher."""

    def test_webweg_und_batch(self):
        from klimacheck_web.batch import Batches
        v = self.neu(pufferart="gleichmaessig", puffer=2.0)
        r = self.rechnung(v)
        self.assertEqual((r["pufferart"], r["winddamp"], r["puffer_regel"]), ("gleichmaessig", True, "stetig"))
        fj = self.bauen(v)
        self.assertEqual(fj["pufferart"], "gleichmaessig")
        self.assertEqual({s: w["breite_m"] for s, w in fj["windregel"]["puffer_seiten"].items()},
                         {s: round(2.0 * fj["h_max_m"], 6) for s in ("nord", "ost", "sued", "west")})
        self.assertEqual(self.rechnung(self.neu())["pufferart"], "wind")
        for zusatz, code in (({"modus": "oberflaeche"}, "msg.case_recipe.buffer_type_les_only"),
                             ({"winddamp": False}, "msg.case_recipe.uniform_buffer_requires_winddamp"),
                             ({"puffer": 2.2}, "msg.case_recipe.uniform_buffer_factor_invalid")):
            with self.subTest(zusatz=zusatz), self.assertRaises(Meldung) as e:
                self.neu(**{"pufferart": "gleichmaessig", "puffer": 2.0, **zusatz})
            self.assertEqual(e.exception.code, code)
        b = Batches(self.sp, self.r / "batches")
        eintrag = {"einstellungen": {"modus": "les", "tag": TAG, "antrieb_reihe": self.try_reihe, **BODEN, **FENSTER,
                                     "pufferart": "gleichmaessig", "puffer": 1.5}}
        with unittest.mock.patch.object(self.sp, "palmrun_pruefen"), \
                unittest.mock.patch.object(self.sp, "lokaler_auftrag"):
            with self.assertRaises(Meldung) as e:
                b.anlegen("b_gl_ofl", "hof", [{"einstellungen": {**eintrag["einstellungen"], "modus": "oberflaeche"}}])
            self.assertEqual(e.exception.code, "msg.case_recipe.buffer_type_les_only")
            try:
                b.anlegen("b_gl", "hof", [eintrag])
            except Exception:                                           # noqa: BLE001 Startskript braucht palmrun
                pass
        rezepte = [p for p in (self.r / "jobs").glob("*/*_rezept.json")
                   if fallrezept.laden(p)["notizen"].get("batch") == "b_gl"]
        self.assertEqual(len(rezepte), 1)
        rb = fallrezept.laden(rezepte[0])["rechnung"]
        self.assertEqual((rb["pufferart"], rb["puffer"], rb["winddamp"]), ("gleichmaessig", 1.5, True))
