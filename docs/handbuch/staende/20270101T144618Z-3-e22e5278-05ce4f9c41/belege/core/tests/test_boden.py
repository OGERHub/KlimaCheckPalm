"""Anfangszustand des Bodens (DECISIONS S0-5, Projektleiter 22.12.2026): Jahreswelle der Bodenquelle (hostrada, try,
messung mit Ergänzung), Handwert, Potsdam beim Idealtag, Bodentyp."""
import json
import math
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from klimacheck_core import boden, hostrada  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from hostrada_testdaten import monat_schreiben  # noqa: E402
from klimacheck_core.palm_parameter import BODENTIEFEN_M  # noqa: E402

LIEBIG = {"rechtswert": 3916500, "hochwert": 2672500}
POTSDAM = {1: 5.33, 2: 4.29, 3: 4.45, 4: 6.55, 5: 10.03, 6: 13.55, 7: 15.93, 8: 17.07, 9: 16.19, 10: 13.61,
           11: 10.26, 12: 7.29}                       # heissler2021, Tab. B-9, S. 193 (literatur.bib)


def try_dat(pfad: Path, rw: int, hw: int, temp) -> None:
    """Kleine TRY-Datei im Format des DWD (Kopf mit Rechts-/Hochwert, Zeilen RW HW MM DD HH t …)."""
    zeilen = ["Koordinatensystem : Lambert konform konisch", f"Rechtswert        : {rw} Meter",
              f"Hochwert          : {hw} Meter", "***"]
    tag = datetime(2015, 1, 1)
    for n in range(365):
        d = tag + timedelta(days=n)
        for hh in range(1, 25):
            zeilen.append(f"{rw} {hw} {d.month:2d} {d.day:2d} {hh:2d} {temp(n):5.1f}  972 206  4.4 6  4.0  94    0    0 276 -316  2")
    pfad.write_text("\n".join(zeilen) + "\n", encoding="latin-1")


def gesamtreihe(werte) -> list[dict]:
    t0 = datetime(2015, 1, 1, 1)
    return [{"modellzeit": (t0 + timedelta(hours=i)).isoformat(), "t_c": werte(i // 24)} for i in range(365 * 24)]


class Physik(unittest.TestCase):
    def test_schichten_wie_palm(self):
        self.assertEqual(boden.SCHICHTMITTEN_M, BODENTIEFEN_M)
        self.assertAlmostEqual(boden.RANDTIEFE_M, 3.86)          # zs(nzt+1) = 2,93 m + 1,86 m / 2

    def test_waermeleitung_handrechnung(self):
        # Bodentyp 2 (m_sat 0,439), m = 0,25: C = 2,19E6·0,561 + 4,2E6·0,25 = 2 278 590 J/(m³ K);
        # λ_sat = 3,44^0,561·0,57^0,25 = 1,737713; Ke = 1 + log10(0,25/0,439) = 0,755475; λ = Ke·(λ_sat − 0,19) + 0,19.
        w = boden.waermeleitung(2, 0.25)
        self.assertAlmostEqual(w["c_j_m3k"], 2278590.0, places=3)
        self.assertAlmostEqual(w["lambda_w_mk"], 0.755475 * (1.737713 - 0.19) + 0.19, places=5)
        omega = 2 * math.pi / (365 * 86400)
        self.assertAlmostEqual(w["daempfungstiefe_m"], math.sqrt(2 * w["lambda_w_mk"] / w["c_j_m3k"] / omega), places=9)
        self.assertAlmostEqual(w["daempfungstiefe_m"], 2.447, places=3)

    def test_welle_handrechnung_eine_tiefe_ein_datum(self):
        # 01.06.2026 00:00 UTC = 01:00 MEZ: t = 151 + 1/24 d. Tm 10 °C, A 8 K, t_max 200 d, d 2,5 m, z 0,8 m:
        # T = 10 + 8·e^(−0,32)·cos(2π·(151,0417 − 200)/365 − 0,32) = 10 + 5,8092·cos(−1,16274) = 12,3050 °C.
        tag = boden.tag_im_jahr(datetime(2026, 6, 1, 0))
        self.assertAlmostEqual(tag, 151 + 1 / 24)
        self.assertAlmostEqual(boden.welle_c(0.8, tag, 10.0, 8.0, 200.0, 2.5), 12.3050, places=4)
        self.assertAlmostEqual(boden.welle_c(0.0, 200.0, 10.0, 8.0, 200.0, 2.5), 18.0)   # Oberfläche ohne Versatz

    def test_erste_harmonische(self):
        werte = [9.6 + 9.1 * math.cos(2 * math.pi * (n + 0.5 - 197.9) / 365) for n in range(365)]
        h = boden.erste_harmonische(werte)
        self.assertAlmostEqual(h["tm_c"], 9.6, places=9)
        self.assertAlmostEqual(h["amplitude_k"], 9.1, places=9)
        self.assertAlmostEqual(h["t_max_tag"], 197.9, places=9)
        with self.assertRaises(ValueError):
            boden.erste_harmonische(werte[:300])


class Ersatz(unittest.TestCase):
    def test_potsdam_je_monat_alle_schichten_und_rand(self):
        for monat, wert in POTSDAM.items():
            beginn = datetime(2026, monat, 15, 12)
            for mit_rand in (True, False):
                a = boden.anfangszustand(beginn, (2, {2: 1}), [0.25] * 8, None, mit_rand)
                self.assertEqual(a["verfahren"], "potsdam_monat")
                self.assertEqual(a["kennzeichnung"], "standortfremde Ersatzparametrisierung")
                self.assertEqual(a["grund"], "idealtag")
                self.assertEqual(a["schichten_k"], [round(wert + 273.15, 2)] * 8)
                self.assertEqual(a["rand_k"], round(wert + 273.15, 2))
                self.assertEqual(a["rand_tiefe_m"], 3.86 if mit_rand else None)

    def test_schaltjahr_modulo_365(self):
        """Korrektur 22.12.2026 (D1): Schaltjahr und Jahresende eines Schaltjahrs, Kalender 365 Tage (modulo 365)."""
        self.assertAlmostEqual(boden.tag_im_jahr(datetime(2024, 2, 29, 11)), 59.5)          # 12 Uhr MEZ
        self.assertAlmostEqual(boden.tag_im_jahr(datetime(2024, 3, 1, 11)), 60.5)
        self.assertAlmostEqual(boden.tag_im_jahr(datetime(2024, 12, 31, 11)), 365.5 % 365)   # Tag 366 → 0,5
        self.assertAlmostEqual(boden.tag_im_jahr(datetime(2024, 12, 31, 23)), 0.0)           # 01.01.2025 00 Uhr MEZ
        self.assertAlmostEqual(boden.tag_im_jahr(datetime(2025, 12, 31, 11)), 364.5)
        self.assertAlmostEqual(boden._tag_position(datetime(2024, 12, 31).date()), 0.5)
        self.assertAlmostEqual(boden._tag_position(datetime(2024, 2, 29).date()), 59.5)
        self.assertEqual(boden.zwoelf_monate(datetime(2024, 12, 31, 23))[-1], (2025, 1))
        self.assertEqual(boden.zwoelf_monate(datetime(2024, 12, 31, 22))[-1], (2024, 12))
        # Anfangszustand am Jahresende des Schaltjahrs wie am 01.01. (Potsdam-Monat und Welle)
        a = boden.anfangszustand(datetime(2024, 12, 31, 23, 30), (2, {2: 1}), [0.25] * 8, None, True)
        self.assertEqual(a["monat"], 1)

    def test_monat_des_vorlaufbeginns_in_mez(self):
        a = boden.anfangszustand(datetime(2026, 6, 30, 23, 30), (2, {2: 1}), [0.25] * 8, None, True)
        self.assertEqual(a["monat"], 7)                      # 01.07. 00:30 MEZ


def welle_tag(tag) -> float:
    """Jahreswelle Tm 9 °C, A 8 K, Maximum am Tag 200 (Position Tag − 1. Januar + 0,5)."""
    return 9.0 + 8.0 * math.cos(2 * math.pi * ((tag - tag.replace(month=1, day=1)).days + 0.5 - 200.0) / 365)


class Quellen(unittest.TestCase):
    """Bodenquellen hostrada, try, messung und Handwert (Projektleiter 22.12.2026, Festlegung 7)."""
    BEGINN = datetime(2026, 6, 23, 23)                     # Vorlaufbeginn 24.06. 00 Uhr MEZ → Monate 2025-07 … 2026-06

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.daten = self.tmp / "daten"
        self.kachel = "508068087732"
        k = self.daten / "gemeinsam" / "klima" / "try" / self.kachel
        (k / "reihen" / "g").mkdir(parents=True)
        self.welle = lambda n: 9.0 + 8.0 * math.cos(2 * math.pi * (n + 0.5 - 200.0) / 365)
        try_dat(k / f"TRY2015_{self.kachel}_Jahr.dat", 3916500, 2672500, self.welle)
        self.quelle = {"art": "TRY", "datei": f"TRY2015_{self.kachel}_Somm.dat", "sha256": "abc"}
        (k / "reihen" / "g" / "g_protokoll.json").write_text(json.dumps(
            {"quelle": self.quelle, "gesamt": True, "stunden": gesamtreihe(lambda n: 10.0 + 9.0 * math.cos(
                2 * math.pi * (n + 0.5 - 190.0) / 365))}))

    def reihe(self, inhalt: dict) -> Path:
        p = self.tmp / "lauf_protokoll.json"
        p.write_text(json.dumps({"stunden": [], **inhalt}))
        return p

    def hostrada_monate(self, ohne=()):
        for j, m in boden.zwoelf_monate(self.BEGINN):
            if (j, m) not in ohne:
                monat_schreiben(self.daten, "tas", j, m, lambda z, ix, iy: welle_tag(z.date()), nx=3, ny=3,
                                x0=3915500.0, y0=2671500.0)

    def test_zwoelf_monate_rueckwaerts_mit_monat_des_vorlaufbeginns(self):
        self.assertEqual(boden.zwoelf_monate(self.BEGINN)[0], (2025, 7))
        self.assertEqual(boden.zwoelf_monate(self.BEGINN)[-1], (2026, 6))
        self.assertEqual(boden.zwoelf_monate(datetime(2026, 6, 30, 23, 30))[-1], (2026, 7))   # 01.07. 00:30 MEZ

    def test_hostrada_der_zelle_und_abbruch_ohne_monat(self):
        self.hostrada_monate()
        j = boden.jahresreihe("hostrada", None, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((j["quelle"], j["monate"][0], j["monate"][-1], len(j["tagesmittel"])),
                         ("hostrada", "2025-07", "2026-06", 365))
        h = boden.erste_harmonische(j["tagesmittel"], j["tage"])
        self.assertAlmostEqual(h["amplitude_k"], 8.0, delta=0.05)
        self.assertAlmostEqual(h["t_max_tag"], 200.0, delta=0.2)
        with self.assertRaises(Meldung) as m:
            boden.jahresreihe("hostrada", None, self.daten, None, self.BEGINN)
        self.assertEqual(m.exception.code, "msg.case_build.soil_cell_missing")
        (hostrada.wurzel(self.daten) / "air_temperature_mean" / hostrada.dateiname("tas", 2025, 12)).unlink()
        with self.assertRaises(Meldung) as m:
            boden.jahresreihe("hostrada", None, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((m.exception.code, m.exception.params["month"]), ("msg.forcing.hostrada_month_missing", "2025-12"))

    def test_hostrada_ueber_ein_schaltjahr(self):
        """Korrektur 22.12.2026 (D1): Vorlaufbeginn 31.12.2024 22 Uhr MEZ → Monate 2024-01 … 2024-12 mit 366 Tagen;
        der 31.12. liegt modulo 365 bei 0,5 (wie der 01.01.), die Welle bleibt erhalten."""
        beginn = datetime(2024, 12, 31, 21)
        for j, m in boden.zwoelf_monate(beginn):
            monat_schreiben(self.daten, "tas", j, m, lambda z, ix, iy: welle_tag(z.date()), nx=3, ny=3,
                            x0=3915500.0, y0=2671500.0)
        r = boden.jahresreihe("hostrada", None, self.daten, LIEBIG, beginn)
        self.assertEqual((r["monate"][0], r["monate"][-1], len(r["tagesmittel"])), ("2024-01", "2024-12", 366))
        self.assertAlmostEqual(r["tage"][-1], 0.5)
        self.assertAlmostEqual(r["tage"][59], 59.5)                    # 29.02.
        h = boden.erste_harmonische(r["tagesmittel"], r["tage"])
        self.assertAlmostEqual(h["amplitude_k"], 8.0, delta=0.05)
        self.assertAlmostEqual(h["t_max_tag"], 200.0, delta=0.3)

    def test_try_lauf_nimmt_seine_gesamtreihe(self):
        j = boden.jahresreihe("try", self.reihe({"quelle": self.quelle}), self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((j["art"], j["kachel"]), ("try_gesamtreihe_des_laufs", self.kachel))
        self.assertAlmostEqual(boden.erste_harmonische(j["tagesmittel"])["t_max_tag"], 190.0, places=6)
        with self.assertRaises(Meldung) as m:
            boden.jahresreihe("try", self.reihe({"quelle": {**self.quelle, "sha256": "anders"}}), self.daten, LIEBIG,
                              self.BEGINN)
        self.assertEqual(m.exception.code, "msg.case_build.soil_try_series_missing")

    def test_try_sonst_try2015_jahr_der_zelle(self):
        j = boden.jahresreihe("try", self.reihe({"quelle": {"art": "CSV"}}), self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((j["art"], j["try_datei"]), ("try2015_jahr_der_zelle", f"TRY2015_{self.kachel}_Jahr.dat"))
        self.assertAlmostEqual(boden.erste_harmonische(j["tagesmittel"])["amplitude_k"], 8.0, delta=0.1)
        with self.assertRaises(Meldung) as m:
            boden.jahresreihe("try", None, self.daten, {"rechtswert": 3915500, "hochwert": 2668500}, self.BEGINN)
        self.assertEqual(m.exception.code, "msg.forcing.try_cell_missing")

    def test_messung_mit_ergaenzung_aus_hostrada(self):
        self.hostrada_monate(ohne=((2026, 6),))           # Juni nur aus der Messung
        t0 = datetime(2026, 5, 31, 12)                     # Mai unvollständig gemessen → HOSTRADA
        stunden = [{"utc": (t0 + timedelta(hours=i)).isoformat(), "t_c": 30.0} for i in range(int(30.5 * 24))]
        ohne_lage = self.reihe({"quelle": {"art": "CSV"}, "stunden": stunden})
        with self.assertRaises(Meldung) as m:
            boden.jahresreihe("messung", ohne_lage, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual(m.exception.code, "msg.forcing.series_location_required")
        mit = self.reihe({"quelle": {"art": "CSV"}, "stunden": stunden, "standort": "liebig", "zelle_3034": LIEBIG})
        j = boden.jahresreihe("messung", mit, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual(j["monate_je_quelle"]["messung"], ["2026-06"])
        self.assertEqual(len(j["monate_je_quelle"]["hostrada"]), 11)
        self.assertIn("2026-05", j["monate_je_quelle"]["hostrada"])
        self.assertTrue(j["ergaenzt_aus_hostrada"])
        self.assertAlmostEqual(j["tagesmittel"][j["tage"].index(max(j["tage"]))], welle_tag(datetime(2025, 12, 31)),
                               delta=0.05)                  # HOSTRADA-Werte auf 0,1 °C
        juni = [w for t, w in zip(j["tage"], j["tagesmittel"]) if 151 <= t < 181]
        self.assertEqual(juni, [30.0] * 30)
        with self.assertRaises(Meldung) as m:
            boden.jahresreihe("messung", None, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual(m.exception.code, "msg.case_build.soil_measurement_requires_series")

    def test_messung_nur_eigene_messreihen(self):
        """Korrektur 22.12.2026 (B2): Bodenquelle messung mit TRY- oder HOSTRADA-Reihe bricht ab."""
        for art in ("TRY", "HOSTRADA"):
            with self.subTest(art=art), self.assertRaises(Meldung) as m:
                boden.jahresreihe("messung", self.reihe({"quelle": {"art": art}, "zelle_3034": LIEBIG}), self.daten,
                                  LIEBIG, self.BEGINN)
            self.assertEqual((m.exception.code, m.exception.params["art"]),
                             ("msg.case_build.soil_measurement_own_series_only", art))

    def test_messtag_jede_stunde_genau_einmal(self):
        """Korrektur 22.12.2026 (B3): voll ist ein Tag nur mit jeder UTC-Stunde 0–23 genau einmal; 24 Einträge mit
        einer doppelten und einer fehlenden Stunde zählen nicht, ebenso 23 Stunden oder ein fehlender Wert."""
        def tag(datum, stunden, t=12.0):
            return [{"utc": datetime(*datum, h).isoformat(), "t_c": t} for h in stunden]
        voll = tag((2026, 6, 1), range(24))
        doppelt = tag((2026, 6, 2), [*range(23), 22])                     # 22 doppelt, 23 fehlt: 24 Einträge
        kurz = tag((2026, 6, 3), range(23))
        ohne_wert = tag((2026, 6, 4), range(24))
        ohne_wert[5]["t_c"] = None
        g = boden._messung_tagesmittel(voll + doppelt + kurz + ohne_wert)
        self.assertEqual(len(doppelt), 24)
        self.assertEqual(g, {datetime(2026, 6, 1).date(): 12.0})

    def test_ausschnitt_im_job_liest_vollstaendige_reihe(self):
        """Korrektur 22.12.2026 (B1): Der Job trägt nur den Tagesausschnitt (antrieb.reihe_ausschnitt mit
        ausschnitt_quelle wie speicher.fall_bauen); der Boden liest die vollständige Reihe: projektlokale TRY-Gesamtreihe
        (nicht unter gemeinsam/klima/try) und eigene Gesamtreihe mit vollständigen Monaten."""
        from klimacheck_core.antrieb import reihe_ausschnitt
        projekt = self.tmp / "projekte" / "p" / "klima"
        projekt.mkdir(parents=True)
        # TRY-Gesamtreihe nur im Projekt (andere SHA-256 als unter gemeinsam)
        q = {**self.quelle, "sha256": "projekt"}
        voll = projekt / "try_protokoll.json"
        voll.write_text(json.dumps({"quelle": q, "gesamt": True, "stunden": gesamtreihe(
            lambda n: 11.0 + 7.0 * math.cos(2 * math.pi * (n + 0.5 - 185.0) / 365))}))
        job = self.tmp / "job_try_protokoll.json"
        aus = reihe_ausschnitt(json.loads(voll.read_text()), "2015-06-25", utc_versatz=2)
        job.write_text(json.dumps({**aus, "ausschnitt_quelle": str(voll)}))
        self.assertLess(len(aus["stunden"]), 100)
        j = boden.jahresreihe("try", job, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((j["art"], j["datei"]), ("try_gesamtreihe_des_laufs", str(voll)))
        self.assertAlmostEqual(boden.erste_harmonische(j["tagesmittel"])["t_max_tag"], 185.0, places=6)
        self.assertEqual(boden.jahresdateien("try", job, self.daten, LIEBIG, self.BEGINN), [voll])
        # eigene Gesamtreihe: Mai und Juni 2026 voll gemessen, im Job nur drei Tage
        self.hostrada_monate(ohne=((2026, 5), (2026, 6)))
        t0 = datetime(2026, 5, 1)
        st = [{"utc": (t0 + timedelta(hours=i)).isoformat(), "modellzeit": (t0 + timedelta(hours=i + 1)).isoformat(),
               "t_c": 25.0, "wind_gemessen": 2.0, "wind": 2.0} for i in range(61 * 24)]
        voll = projekt / "mess_protokoll.json"
        voll.write_text(json.dumps({"quelle": {"art": "CSV"}, "gesamt": True, "stunden": st, "standort": "p",
                                    "zelle_3034": LIEBIG, "richtung": 180.0}))
        aus = reihe_ausschnitt(json.loads(voll.read_text()), "2026-06-10", utc_versatz=2)
        job.write_text(json.dumps({**aus, "ausschnitt_quelle": str(voll)}))
        j = boden.jahresreihe("messung", job, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((j["datei"], j["monate_je_quelle"]["messung"]), (str(voll), ["2026-05", "2026-06"]))
        self.assertEqual(len(j["monate_je_quelle"]["hostrada"]), 10)
        dateien = boden.jahresdateien("messung", job, self.daten, LIEBIG, self.BEGINN)
        self.assertEqual((dateien[0], len(dateien)), (voll, 11))

    def test_welle_im_anfangszustand(self):
        j = boden.jahresreihe("try", self.reihe({"quelle": self.quelle}), self.daten, LIEBIG, self.BEGINN)
        beginn = datetime(2026, 7, 9, 22)
        a = boden.anfangszustand(beginn, (2, {2: 7, 3: 2}), [0.25] * 8, j, True)
        d = boden.waermeleitung(2, 0.25)["daempfungstiefe_m"]
        tag = boden.tag_im_jahr(beginn)
        erwartet = [round(boden.welle_c(z, tag, 10.0, 9.0, 190.0, d) + 273.15, 2) for z in BODENTIEFEN_M]
        np.testing.assert_allclose(a["schichten_k"], erwartet, atol=0.011)
        self.assertAlmostEqual(a["rand_k"], boden.welle_c(3.86, tag, 10.0, 9.0, 190.0, d) + 273.15, delta=0.011)
        self.assertEqual((a["verfahren"], a["bodenquelle"], a["bodentyp"], a["reihe"]["kachel"]),
                         ("jahreswelle", "try", 2, self.kachel))
        les = boden.anfangszustand(beginn, (2, {2: 7}), [0.25] * 8, j, False)
        self.assertEqual(les["rand_k"], les["schichten_k"][-1])          # PALM :3589

    def test_handwert_exponentialprofil(self):
        hand = {"t_tief_c": 9.0, "t_oben_c": 21.0, "begruendung": "Erdsonde am Ort", "t_oben_herkunft": "Vorlauf"}
        a = boden.anfangszustand(self.BEGINN, (2, {2: 1}), [0.25] * 8, None, True, hand)
        d = boden.waermeleitung(2, 0.25)["daempfungstiefe_m"]
        erwartet = [round(9.0 + 12.0 * math.exp(-z / d) + 273.15, 2) for z in BODENTIEFEN_M]
        self.assertEqual(a["schichten_k"], erwartet)
        self.assertEqual(a["rand_k"], round(9.0 + 12.0 * math.exp(-3.86 / d) + 273.15, 2))
        self.assertEqual((a["verfahren"], a["begruendung"], a["t_tief_c"]), ("handwert", "Erdsonde am Ort", 9.0))

    def test_vorschlaege(self):
        v = boden.vorschlaege(6)
        self.assertEqual(v["potsdam"]["wert_c"], POTSDAM[6])
        self.assertEqual(v["glocke2025"]["werte_c"]["bare_soil"], {"sommer": 21.665, "winter": 12.501})
        self.assertEqual(v["glocke2025"]["tiefe_m"], 2.0)


class Bodentyp(unittest.TestCase):
    def test_groesster_flaechenanteil_im_gemischten_static(self):
        from netCDF4 import Dataset
        pfad = Path(tempfile.mkdtemp()) / "static"
        with Dataset(pfad, "w") as d:
            d.createDimension("y", 2)
            d.createDimension("x", 5)
            v = d.createVariable("soil_type", "i1", ("y", "x"), fill_value=-127)
            v[:] = np.array([[1, 1, 1, 3, 3], [3, 3, -127, -127, -127]], dtype=np.int8)
        self.assertEqual(boden.bodentyp(pfad), (3, {1: 3, 3: 4}))
        with Dataset(pfad, "a") as d:
            d["soil_type"][1, 2] = 1                                     # Gleichstand 4:4 → kleinerer Typ
        self.assertEqual(boden.bodentyp(pfad), (1, {1: 4, 3: 4}))


if __name__ == "__main__":
    unittest.main()
