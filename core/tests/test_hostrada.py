"""HOSTRADA aus dem lokalen Spiegel (Projektleiter 22.12.2026, Festlegungen 4 und 5) mit synthetischen Monatsdateien:
Zellwerte, hPa trotz units „Pa“, rsds-Zeitbezug und Mittel um die volle Stunde, Gegenstrahlung nach flerchinger2009,
Direktanteil aus der TRY, Abbruch bei fehlendem Monat, Lücke, Fehlwert und Zelle außerhalb."""
import math
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from klimacheck_core import hostrada  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from hostrada_testdaten import monat_schreiben  # noqa: E402

LIEBIG = {"rechtswert": 3916500, "hochwert": 2672500}


def try_datei(pfad: Path, zeilen: list[tuple]) -> Path:
    """TRY-Kopf mit Zelle Liebig; zeilen = (MM, DD, HH, N, B, D)."""
    kopf = ["Rechtswert        : 3916500 Meter", "Hochwert          : 2672500 Meter", "***"]
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text("\n".join(kopf + [f"3916500 2672500 {mm} {dd} {hh} 20.0 980 200 2.0 {n} 8.0 60 {b} {d} 330 -400 1"
                                      for mm, dd, hh, n, b, d in zeilen]) + "\n", encoding="latin-1")
    return pfad


class Zellwerte(unittest.TestCase):
    def setUp(self):
        self.daten = Path(tempfile.mkdtemp())

    def test_skaliert_und_hpa_trotz_pa(self):
        monat_schreiben(self.daten, "tas", 2026, 6, lambda z, ix, iy: 10.0 + ix + 0.1 * z.hour)
        monat_schreiben(self.daten, "ps", 2026, 6, lambda z, ix, iy: 985 + iy)
        zeiten, t = hostrada.zellwerte(self.daten, "tas", LIEBIG, datetime(2026, 6, 3, 10), datetime(2026, 6, 3, 12))
        self.assertEqual(zeiten, [datetime(2026, 6, 3, h) for h in (10, 11, 12)])
        np.testing.assert_allclose(t, [13.0, 13.1, 13.2], atol=1e-6)          # Spalte ix = 2 (3916500)
        _, p = hostrada.zellwerte(self.daten, "ps", LIEBIG, datetime(2026, 6, 3, 10), datetime(2026, 6, 3, 10))
        self.assertEqual(float(p[0]), 987.0)                                  # Zeile iy = 2 (2672500); hPa, nicht Pa

    def test_nicht_quadratisches_raster_spalte_und_zeile_getrennt(self):
        """Korrektur 22.12.2026 (D2): 6 Spalten × 4 Zeilen, Testzelle in Spalte ix = 3 und Zeile iy = 1 (ix ≠ iy). Ein
        Vertauschen von X und Y fiele auf: [iy, ix] = 3 + 100·1 = 103, vertauscht 301 bzw. außerhalb des Rasters."""
        monat_schreiben(self.daten, "tas", 2026, 6, lambda z, ix, iy: ix + 100.0 * iy, x0=3913500.0, y0=2671500.0,
                        nx=6, ny=4)
        _, t = hostrada.zellwerte(self.daten, "tas", LIEBIG, datetime(2026, 6, 3, 10), datetime(2026, 6, 3, 10))
        self.assertEqual(float(t[0]), 103.0)
        _, t = hostrada.zellwerte(self.daten, "tas", {"rechtswert": 3918500, "hochwert": 2674500},
                                  datetime(2026, 6, 3, 10), datetime(2026, 6, 3, 10))
        self.assertEqual(float(t[0]), 305.0)                                  # Ecke oben rechts: ix = 5, iy = 3
        with self.assertRaises(Meldung) as m:                                 # x innerhalb, y außerhalb (iy = 5)
            hostrada.zellwerte(self.daten, "tas", {"rechtswert": 3914500, "hochwert": 2676500},
                               datetime(2026, 6, 3, 10), datetime(2026, 6, 3, 10))
        self.assertEqual(m.exception.code, "msg.forcing.hostrada_cell_outside")

    def test_monat_fehlt_luecke_fehlwert_zelle_ausserhalb(self):
        monat_schreiben(self.daten, "tas", 2026, 6, lambda z, ix, iy: 15.0)
        with self.assertRaises(Meldung) as m:
            hostrada.zellwerte(self.daten, "tas", LIEBIG, datetime(2026, 6, 30, 22), datetime(2026, 7, 1, 1))
        self.assertEqual((m.exception.code, m.exception.params["month"]), ("msg.forcing.hostrada_month_missing", "2026-07"))
        with self.assertRaises(Meldung) as m:
            hostrada.zellwerte(self.daten, "tas", {"rechtswert": 3920500, "hochwert": 2672500},
                               datetime(2026, 6, 1), datetime(2026, 6, 1, 1))
        self.assertEqual(m.exception.code, "msg.forcing.hostrada_cell_outside")
        monat_schreiben(self.daten, "hurs", 2026, 6, lambda z, ix, iy: 50.0, luecke=5)
        with self.assertRaises(Meldung) as m:
            hostrada.zellwerte(self.daten, "hurs", LIEBIG, datetime(2026, 6, 1), datetime(2026, 6, 1, 10))
        self.assertEqual((m.exception.code, m.exception.params["found"]), ("msg.forcing.hostrada_hours_incomplete", 10))
        monat_schreiben(self.daten, "clt", 2026, 6, lambda z, ix, iy: 4, fehlwert=3)
        with self.assertRaises(Meldung) as m:
            hostrada.zellwerte(self.daten, "clt", LIEBIG, datetime(2026, 6, 1), datetime(2026, 6, 1, 10))
        self.assertEqual(m.exception.code, "msg.forcing.hostrada_missing_values")

    def test_rsds_mittel_um_die_volle_stunde(self):
        # rsds(t) = Mittel über [t − 1 h, t). Wahre Einstrahlung linear G(τ) = 100·τ (τ in h UTC):
        # rsds(10) = Mittel über [9, 10) = 950; rsds(11) = 1050. Global um 10 Uhr = Mittel über [9, 11) = 1000 = G(10).
        monat_schreiben(self.daten, "rsds", 2026, 6, lambda z, ix, iy: 100.0 * (z.hour - 0.5) if z.hour else 0.0)
        _, r = hostrada.zellwerte(self.daten, "rsds", LIEBIG, datetime(2026, 6, 3, 10), datetime(2026, 6, 3, 11))
        np.testing.assert_allclose(r, [950.0, 1050.0], atol=1e-6)
        self.assertAlmostEqual(float(hostrada.global_um_stunde(r[:1], r[1:])[0]), 1000.0, places=6)

    def test_spiegel_angaben_aus_sha256sums_und_protokoll(self):
        p = monat_schreiben(self.daten, "tas", 2026, 6, lambda z, ix, iy: 15.0)
        w = hostrada.wurzel(self.daten)
        (w / "SHA256SUMS").write_text(f"{'a' * 64}  ./air_temperature_mean/{p.name}\n")
        (w / "download_2026-06.log").write_text(f"--2026-12-22 10:48:20--  {hostrada.URL}air_temperature_mean/{p.name}\n")
        a = hostrada.spiegel_angaben(self.daten, [p])[0]
        self.assertEqual((a["sha256"], a["abruf"], a["datei"]), ("a" * 64, "2026-12-22", f"air_temperature_mean/{p.name}"))


class Gegenstrahlung(unittest.TestCase):
    def test_dilley_unsworth_handrechnung(self):
        # T = 20 °C, Taupunkt 10 °C, clt = 4 Achtel (c = 0,5):
        # eo = 611,2·exp(17,62·10/(283,15 − 29,65)) = 1224,75 Pa = 1,22475 kPa; To = 293,15 K
        # w = 4650·1,22475/293,15 = 19,4272; Lclr = 59,38 + 113,7·(293,15/273,16)^6 + 96,96·√(19,4272/25) = 318,552
        # σ·To^4 = 418,766; εclr = 0,760692; εa = (1 − 0,42)·0,760692 + 0,42 = 0,861202; Ld = 360,642 W/m²
        self.assertAlmostEqual(float(hostrada.gegenstrahlung([20.0], [10.0], [4])[0]), 360.642, places=2)
        # wolkenlos: Ld = Lclr
        self.assertAlmostEqual(float(hostrada.gegenstrahlung([20.0], [10.0], [0])[0]), 318.552, places=2)
        # bedeckt: εa = 0,16·εclr + 0,84
        self.assertAlmostEqual(float(hostrada.gegenstrahlung([20.0], [10.0], [8])[0]),
                               (0.16 * 0.760692 + 0.84) * 418.766, places=1)


class Direktanteil(unittest.TestCase):
    def setUp(self):
        self.daten = Path(tempfile.mkdtemp())
        # 21.06., MEZ-Stunde HH: Mitte der Vorstunde (HH − 1,5) UTC. HH 13 → 11:30 UTC (Sonne hoch), HH 6 → 04:30 UTC
        self.try_pfad = try_datei(self.daten / "gemeinsam/klima/try/508068087732/TRY2015_508068087732_Jahr.dat", [
            (6, 21, 13, 0, 600, 150), (6, 21, 14, 0, 500, 100), (6, 21, 6, 0, 20, 30), (6, 21, 12, 8, 10, 290),
            (6, 21, 2, 0, 0, 0)])

    def test_nach_bedeckung_summenverhaeltnis(self):
        t = hostrada.direktanteil_tabelle(self.try_pfad, 50.8, 8.77, "n")
        # N = 0: ΣB/Σ(B+D) = (600 + 500 + 20)/(750 + 600 + 50) = 1120/1400 = 0,8; Nachtstunde ohne Strahlung zählt nicht
        self.assertEqual(t["werte"], {"0": 0.8, "8": round(10 / 300, 4)})
        self.assertEqual(t["stunden"], {"0": 3, "8": 1})
        d = hostrada.diffus([500.0, 0.0, 300.0], [0, 0, 8], [40.0, -5.0, 40.0], t)
        np.testing.assert_allclose(d, [100.0, 0.0, 300.0 * (1 - round(10 / 300, 4))])

    def test_nach_bedeckung_und_sonnenhoehe(self):
        from klimacheck_core.antrieb import sonnenhoehe
        t = hostrada.direktanteil_tabelle(self.try_pfad, 50.8, 8.77, "n_sonnenhoehe")
        self.assertGreater(sonnenhoehe(50.8, 8.77, 172, 11.5 * 3600), 30.0)
        self.assertLess(sonnenhoehe(50.8, 8.77, 172, 4.5 * 3600), 10.0)
        self.assertEqual(t["werte"]["0|2"], round(1100 / 1350, 4))
        self.assertEqual(t["werte"]["0|0"], 0.4)
        with self.assertRaises(Meldung) as m:
            hostrada.diffus([200.0], [0], [20.0], t)                      # Klasse 0|1 fehlt
        self.assertEqual((m.exception.code, m.exception.params["klasse"]), ("msg.forcing.direct_fraction_class_missing", "0|1"))

    def test_try_der_zelle(self):
        self.assertEqual(hostrada.try_der_zelle(self.daten, {"rechtswert": 3916500, "hochwert": 2672500}), self.try_pfad)
        with self.assertRaises(Meldung) as m:
            hostrada.try_der_zelle(self.daten, {"rechtswert": 3915500, "hochwert": 2668500})
        self.assertEqual(m.exception.code, "msg.forcing.try_cell_missing")


class TagesmittelTas(unittest.TestCase):
    def test_utc_stunden_eines_datums(self):
        d = Path(tempfile.mkdtemp())
        monat_schreiben(d, "tas", 2026, 2, lambda z, ix, iy: z.day + z.hour / 23.0)
        tm = hostrada.tagesmittel_tas(d, LIEBIG, [(2026, 2)])
        self.assertEqual(len(tm), 28)
        self.assertAlmostEqual(tm[datetime(2026, 2, 5).date()], 5.5, delta=0.051)   # Rundung auf 0,1 °C
        self.assertTrue(math.isfinite(sum(tm.values())))


if __name__ == "__main__":
    unittest.main()
