"""TRY-Ausschnitt nach eingetragenem Vorlauf (creu 24.12.2026): Fall aus einer TRY-Gesamtreihe über
Speicher.fall_vorbereiten und Speicher.rezept_bauen wirklich bauen (fall_bauen.py --rezept, ohne PALM).

LES beginnt um 0 Uhr Ortszeit (MESZ); kopiert wird so viel, wie der Vorlauf verlangt (24 h oder surface_spinup_h
bis 72 h). TRY ist ein synthetisches Jahr: reicht der Vorlauf vor den 1. Januar, wird der Dezember derselben Reihe
davorgehängt (antrieb.reihe_ausschnitt)."""
import datetime as dt
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_windregel import BODEN, Basis, drehende_richtung  # noqa: E402

T0 = dt.datetime(2015, 1, 1, 1)                        # erste Stunde eines TRY-Jahrs, Modellzeit (MEZ)


class TRYVorlaufBau(Basis):
    def setUp(self):
        super().setUp()
        k = self.r / "gemeinsam" / "klima" / "try" / "z" / "reihen" / "jahr"
        k.mkdir(parents=True)
        st = []
        for h in range(8760):
            s = {"modellzeit": (T0 + dt.timedelta(hours=h)).isoformat(),
                 "utc": (T0 + dt.timedelta(hours=h - 1)).isoformat(), "t_c": 10.0 + (h % 24) / 2, "rh": 60.0,
                 "wind_gemessen": 2.0, "wind": 2.0, "richtung_gemessen": drehende_richtung(h), "p_hpa": 1000.0,
                 "sw_global": 0.0, "sw_dif": 0.0, "lw": 380.0}
            st.append(s)
        self.jahr = k / "jahr_protokoll.json"
        self.jahr.write_text(json.dumps({"quelle": {"art": "TRY"}, "station": "TRY x", "gesamt": True, "richtung": 180.0,
                                         "richtung_herkunft": "Vektormittel", "tage": [], "stunden": st,
                                         "messhoehen_m": {"wind": 10.0, "t": 2.0}, "zelle_3034": self.zelle}))

    def bauen_aus_jahr(self, tag, spinup):
        rechenwerte = {"palm": {"surface_spinup_h": spinup}} if spinup != 24 else None
        v = self.sp.fall_vorbereiten("hof", "ist", tag=tag, modus="les", von=0, bis=3, sonne_ab=None,
                                     antrieb_reihe=str(self.jahr), rechenwerte=rechenwerte, **BODEN)
        kopie = self.kopie(v["fall"])
        fj = self.sp.rezept_bauen(v["fall"], v["fallrezept"]["sha256"])
        return v, kopie, fj

    def test_sommer_24_sommer_72_und_januar_72_werden_gebaut(self):
        # Lauf 0 Uhr MESZ = 22 UTC am Vortag; Vorlaufbeginn N h davor (UTC), Ende Folgetag 1 Uhr MEZ (0 UTC)
        for tag, spinup, erste_utc, stunden in (("2015-07-08", 24, "2015-07-06T22:00:00", 51),
                                                ("2015-07-08", 72, "2015-07-04T22:00:00", 99),
                                                ("2015-01-03", 72, "2014-12-30T22:00:00", 99)):
            with self.subTest(tag=tag, spinup=spinup):
                v, kopie, fj = self.bauen_aus_jahr(tag, spinup)
                self.assertEqual((kopie["stunden"][0]["utc"], len(kopie["stunden"]), kopie["tage"]),
                                 (erste_utc, stunden, [tag]))
                job = self.sp.k.jobs / v["fall"]
                for datei in (f"{v['fall']}_fall.json", f"{v['fall']}.yaml", "INPUT"):
                    self.assertTrue((job / datei).exists(), datei)
                self.assertEqual(fj["fall"], v["fall"])
        # Januar: die vorgehängten Dezemberstunden stammen aus derselben Reihe (synthetisches Jahr)
        jan = kopie["stunden"]
        dez = json.loads(self.jahr.read_text())["stunden"]
        self.assertEqual([h["t_c"] for h in jan[:50]], [h["t_c"] for h in dez[-50:]])


if __name__ == "__main__":
    unittest.main()
