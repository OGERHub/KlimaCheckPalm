"""CSV lesen (Korrekturen nach externer Prüfung, creu 24.12.2026, Punkte 1 bis 3 und 4a): Spaltennamen, unbekannte
Spalten mit Bestätigung, deutsches Excel, csv.Error, Wertebereiche (WMO-No. 8, BSRN), Druck füllen, Zeitbezug,
Richtungsregel. Upload und Kommandozeile nutzen dieselben Funktionen (reihen_import.csv_lesen, richtung_pruefen)."""
import csv
import datetime as dt
import unittest

from klimacheck_core import reihen_import as ri
from klimacheck_core.meldungen import Meldung

LAGE = (50.81, 8.77)                     # Marburg


def text(zeilen=48, kopf="zeit_utc,t_c,rh,wind,richtung,p_hpa,sw_global,sw_dif,lw", start=dt.datetime(2026, 6, 26),
         wert=None, trenner=",", zeit=None) -> str:
    """Stundenreihe in UTC; wert(h, z) liefert die Felder nach der Zeit (Vorgabe: Sommertag, Strahlung 4–18 UTC)."""
    z = [kopf]
    for h in range(zeilen):
        t = start + dt.timedelta(hours=h)
        g = max(0, 600 - 75 * abs(t.hour - 11))
        felder = wert(h, t) if wert else ["20.5", "60", "2", "250", "1001.5", str(g), str(min(100, g)), "340"]
        z.append(trenner.join([zeit(t) if zeit else t.isoformat()] + felder))
    return "\n".join(z) + "\n"


def meldung(fn) -> Meldung:
    try:
        fn()
    except Meldung as e:
        return e
    raise AssertionError("keine Meldung")


class Spalten(unittest.TestCase):
    def test_namen_rand_und_gross_klein(self):
        g = ri.csv_lesen(text(kopf=" Zeit_UTC ,T_C,RH, Wind ,richtung,P_HPA,SW_global,sw_DIF,LW"))
        self.assertEqual((len(g["stunden"]), g["stunden"][12]["sw_global"], g["nicht_verwendet"]), (48, 525.0, []))

    def test_doppelte_spalte_abgelehnt(self):
        e = meldung(lambda: ri.csv_lesen(text(kopf="zeit_utc,t_c,rh,wind,richtung,p_hpa,sw_global,SW_global ,lw")))
        self.assertEqual((e.code, e.params["columns"]), ("msg.series_import.csv_columns_duplicate", "sw_global"))

    def test_unbekannte_spalte_nur_mit_genau_dieser_bestaetigung(self):
        t = text(kopf="zeit_utc,t_c,rh,wind,richtung,druck_hpa,sw_global,sw_dif,lw")
        e = meldung(lambda: ri.csv_lesen(t))
        self.assertEqual((e.code, e.params["columns"]), ("msg.series_import.csv_columns_unknown", "druck_hpa"))
        self.assertIn("p_hpa", e.params["valid"])
        for falsch in ([], ["druck"], ["druck_hpa", "boee"]):
            with self.subTest(bestaetigt=falsch):
                self.assertEqual(meldung(lambda: ri.csv_lesen(t, nicht_verwenden=falsch)).code,
                                 "msg.series_import.csv_columns_confirmation")
        g = ri.csv_lesen(t, nicht_verwenden=["DRUCK_HPA"])
        self.assertEqual((g["nicht_verwendet"], g["druck"]["spalte"]), (["druck_hpa"], False))
        self.assertIn("`druck_hpa`", ri.einlesen_text(g))
        self.assertEqual(meldung(lambda: ri.csv_lesen(text(), nicht_verwenden=["x"])).code,
                         "msg.series_import.csv_columns_confirmation")


class Format(unittest.TestCase):
    def test_deutsches_excel_semikolon_dezimalkomma_windows1252(self):
        def wert(h, t):
            g = max(0, 600 - 75 * abs(t.hour - 11))
            return ["20,5", "60", "2.0", "250", "1001,5", str(g), str(min(100, g)), "340"]
        t = text(trenner=";", kopf="zeit_utc;t_c;rh;wind;richtung;p_hpa;sw_global;sw_dif;lw;Bemerkung äöü",
                 wert=lambda h, z: wert(h, z) + ["Prüfung"], zeit=lambda z: z.strftime("%d.%m.%Y %H:%M"))
        t += ";;;;;;;;;\n;;;;;;;;;\n"                          # ganz leere Zeilen am Ende
        inhalt, kodierung = ri.csv_dekodieren(t.encode("cp1252"))
        self.assertEqual(kodierung, "windows-1252")
        g = ri.csv_lesen(inhalt, nicht_verwenden=["bemerkung äöü"], kodierung=kodierung)
        s = g["stunden"][12]
        self.assertEqual((len(g["stunden"]), s["t_c"], s["p_hpa"], s["wind_gemessen"]), (48, 20.5, 1001.5, 2.0))
        self.assertEqual((g["format"]["trennzeichen"], g["format"]["zeit"], g["format"]["kodierung"]), (";", "de", "windows-1252"))
        self.assertIn("Kodierung windows-1252", ri.einlesen_text(g))
        self.assertEqual(ri.csv_dekodieren("ä".encode())[1], "utf-8")

    def test_tausendertrennzeichen_und_leere_zeile_mitten(self):
        t = text(trenner=";", kopf="zeit_utc;t_c;rh;wind;richtung;p_hpa;sw_global;sw_dif;lw",
                 wert=lambda h, z: ["20,5", "60", "2", "250", "1.001,5", "0", "0", "340"])
        e = meldung(lambda: ri.csv_lesen(t))
        self.assertEqual((e.code, e.params["line"], e.params["column"]), ("msg.series_import.csv_value_invalid", 2, "p_hpa"))
        z = text().splitlines()
        z.insert(5, ",,,,,,,,")
        e = meldung(lambda: ri.csv_lesen("\n".join(z) + "\n"))
        self.assertEqual((e.code, e.params["line"]), ("msg.series_import.csv_row_empty", 6))

    def test_uebergrosses_feld_meldung_statt_fehler(self):
        t = text(zeilen=3) + '2026-06-26T03:00:00,"' + "x" * (csv.field_size_limit() + 10) + '",60,2,250,1000,0,0,340\n'
        e = meldung(lambda: ri.csv_lesen(t))
        self.assertEqual((e.code, e.params["line"]), ("msg.series_import.csv_unreadable", 5))


class Wertebereiche(unittest.TestCase):
    def pruefen(self, spalte, wert, code, lage=None, stunde=5):
        idx = {"t_c": 0, "rh": 1, "wind": 2, "richtung": 3, "p_hpa": 4, "sw_global": 5, "sw_dif": 6, "lw": 7}
        kopf = "zeit_utc,t_c,rh,wind,richtung,p_hpa,sw_global,sw_dif,lw" + (",wasser_c" if spalte == "wasser_c" else "")

        def w(h, t):
            f = ["20.5", "60", "2", "250", "1001.5", "0", "0", "340"] + (["15"] if spalte == "wasser_c" else [])
            if h == stunde:
                f[idx.get(spalte, 8)] = str(wert)
            return f
        e = meldung(lambda: ri.csv_lesen(text(kopf=kopf, wert=w), lage=lage))
        self.assertEqual((e.code, e.params["line"], e.params["column"]), ("msg.series_import." + code, stunde + 2, spalte))
        return e

    def test_wmo_und_bsrn_grenzen(self):
        self.assertEqual(self.pruefen("wind", 999, "csv_value_range").params["max"], 75.0)
        self.assertEqual(self.pruefen("wasser_c", -999, "csv_value_range").params["min"], -2.0)
        self.assertEqual(self.pruefen("lw", 9999, "csv_value_range").params["max"], 700.0)
        self.pruefen("lw", 39, "csv_value_range")
        e = self.pruefen("sw_global", 9999, "csv_radiation_above_limit")
        self.assertEqual(e.params["mu0"], 1.0)                              # ohne Lage µ0 = 1
        self.assertEqual(e.params["max"], round(ri.SA_W_M2 * 1.5 + 100))
        self.pruefen("sw_dif", 9999, "csv_radiation_above_limit")
        self.pruefen("sw_global", -4.1, "csv_value_below")
        self.pruefen("sw_dif", -999, "csv_value_below")

    def test_konstanten_und_sonnenstand(self):
        self.assertEqual((ri.SOLARKONSTANTE_PALM_W_M2, round(ri.SA_W_M2, 3)), (1368.0, 1414.512))
        self.assertEqual(ri.CSV_BEREICHE["wind"], (0.0, 75.0))
        self.assertEqual(ri.CSV_BEREICHE["wasser_c"], (-2.0, 40.0))
        nacht = ri.mu0_max(dt.datetime(2026, 6, 26, 0), LAGE)
        mittag = ri.mu0_max(dt.datetime(2026, 6, 26, 11), LAGE)
        self.assertEqual(nacht, 0.0)
        self.assertGreater(mittag, ri.mu0_max(dt.datetime(2026, 6, 26, 9), LAGE))
        self.assertEqual(ri.strahlung_obergrenzen(0.0), (100.0, 50.0))
        # nachts mit Lage: global 101 abgelehnt, 100 angenommen
        self.pruefen("sw_global", 101, "csv_radiation_above_limit", lage=LAGE, stunde=1)
        ok = text(wert=lambda h, t: ["20.5", "60", "2", "250", "1001.5", "100" if h == 1 else "0", "50" if h == 1 else "0", "340"])
        self.assertEqual(ri.csv_lesen(ok, lage=LAGE)["stunden"][1]["sw_global"], 100.0)

    def test_untergrenze_minus4_bleibt(self):
        ok = text(wert=lambda h, t: ["20.5", "60", "2", "250", "1001.5", "-4", "-4", "40"])
        self.assertEqual(ri.csv_lesen(ok)["stunden"][0]["sw_dir"], 0.0)


class Druck(unittest.TestCase):
    def test_jede_zweite_stunde_leer_linear_und_rand(self):
        g = ri.csv_lesen(text(wert=lambda h, t: ["20.5", "60", "2", "250", "" if h % 2 else str(1000 + h), "0", "0", "340"]))
        st = g["stunden"]
        self.assertEqual([(s["p_hpa"], s.get("p_hpa_herkunft")) for s in st[:3]],
                         [(1000.0, None), (1001.0, "interpoliert"), (1002.0, None)])
        self.assertEqual((st[-1]["p_hpa"], st[-1]["p_hpa_herkunft"]), (1046.0, "randwert"))
        self.assertEqual(g["druck"], {"spalte": True, "interpoliert": 23, "randwert": 1, "angenommen": 0,
                                      "laengste_luecke_h": 1})
        prot = ri.protokoll(st, None, [dt.date(2026, 6, 26)], {"art": "CSV", "datei": "x"})
        self.assertEqual((prot["druck_hpa"], prot["stunden"][1]["p_hpa_herkunft"], "p_hpa_herkunft" in prot["stunden"][0]),
                         (None, "interpoliert", False))
        self.assertIn("24 Zeilen ohne p_hpa gefüllt (23 linear zwischen Messwerten, 1 am Rand", ri.einlesen_text(g))

    def test_druck_fehlt_ganz_annahme_1000(self):
        g = ri.csv_lesen(text(kopf="zeit_utc,t_c,rh,wind,richtung",
                              wert=lambda h, t: ["20.5", "60", "2", "250"]))
        self.assertEqual({(s["p_hpa"], s["p_hpa_herkunft"]) for s in g["stunden"]}, {(1000.0, "angenommen")})
        prot = ri.protokoll(g["stunden"], None, [dt.date(2026, 6, 26)], {"art": "CSV", "datei": "x"})
        self.assertEqual(prot["druck_hpa"], 1000.0)
        self.assertIn("Spalte p_hpa fehlt oder ist leer; Annahme 1000 hPa in allen 48 Zeilen", ri.einlesen_text(g))


class Zeitbezug(unittest.TestCase):
    def reihe(self):
        return text(zeilen=4, wert=lambda h, t: [str(10.0 + h), "60", ["0", "2", "4", "2"][h], ["90", "", "180", "270"][h],
                                                    "1000", "0", "0", "340"])

    def test_alle_drei_zeitbezuege(self):
        um = ri.csv_lesen(self.reihe())
        self.assertEqual(([s["t_c"] for s in um["stunden"]], um["entfallen_utc"]), ([10.0, 11.0, 12.0, 13.0], None))
        davor = ri.csv_lesen(self.reihe(), zeitbezug="stunde_davor")
        st = davor["stunden"]
        self.assertEqual([(s["mez"] - ri.MEZ).hour for s in st], [0, 1, 2])          # h aus Zeilen h und h+1
        self.assertEqual([s["t_c"] for s in st], [10.5, 11.5, 12.5])
        self.assertEqual([s["wind_gemessen"] for s in st], [1.0, 3.0, 3.0])
        # 0 Uhr: Richtung 90 bei Wind 0 zählt nicht, 1 Uhr ohne Richtung → keine; 1 Uhr: nur 180 (die andere fehlt);
        # 2 Uhr: Vektormittel 180 und 270, gewichtet mit 4 und 2
        self.assertEqual([s["richtung_gemessen"] for s in st][:2], [None, 180.0])
        self.assertAlmostEqual(st[2]["richtung_gemessen"], 206.6, places=1)
        self.assertEqual(davor["entfallen_utc"], "2026-06-26T03:00:00")
        danach = ri.csv_lesen(self.reihe(), zeitbezug="stunde_danach")
        self.assertEqual([(s["mez"] - ri.MEZ).hour for s in danach["stunden"]], [1, 2, 3])    # h aus h−1 und h
        self.assertEqual(([s["t_c"] for s in danach["stunden"]], danach["entfallen_utc"]),
                         ([10.5, 11.5, 12.5], "2026-06-26T00:00:00"))
        self.assertIn("Mittel der Stunde davor", ri.einlesen_text(davor))
        self.assertEqual(meldung(lambda: ri.csv_lesen(self.reihe(), zeitbezug="ende")).code,
                         "msg.series_import.csv_time_reference_invalid")

    def test_pruefung_auf_originalzeilen_mit_sonnenstand_zum_zeitbezug(self):
        # 04:00 UTC mit global 230: µ0 um 04:00 (± 1 h) erlaubt es; bei „Stunde davor“ gilt 03:30 (± 1 h, kleiner)
        def w(h, t):
            return ["20", "60", "2", "250", "1000", "230" if h == 4 else "0", "0", "340"]
        ri.csv_lesen(text(zeilen=8, wert=w), lage=LAGE)
        g_um, _ = ri.strahlung_obergrenzen(ri.mu0_max(dt.datetime(2026, 6, 26, 4), LAGE))
        g_vor, _ = ri.strahlung_obergrenzen(ri.mu0_max(dt.datetime(2026, 6, 26, 3, 30), LAGE))
        self.assertLess(g_vor, g_um)
        zu_viel = int(g_vor) + 1
        e = meldung(lambda: ri.csv_lesen(text(zeilen=8, wert=lambda h, t: ["20", "60", "2", "250", "1000",
                                                                           str(zu_viel) if h == 4 else "0", "0", "340"]),
                                         lage=LAGE, zeitbezug="stunde_davor"))
        self.assertEqual((e.code, e.params["line"]), ("msg.series_import.csv_radiation_above_limit", 6))
        g = ri.csv_lesen(text(zeilen=8, wert=lambda h, t: ["20", "60", "2", "250", "1000", "60" if h == 4 else "0",
                                                           "70" if h == 4 else "0", "340"]), lage=LAGE, zeitbezug="stunde_davor")
        self.assertEqual((g["strahlung"]["stunden"], g["strahlung"]["diffus_ueber_global"]), (8, 1))   # Originalzeilen


class Richtung(unittest.TestCase):
    def stunden(self, wind, richtung):
        return [{"wind_gemessen": w, "richtung_gemessen": r} for w, r in zip(wind, richtung)]

    def test_regel(self):
        mit = self.stunden([0, 2], [None, 250])
        ri.richtung_pruefen(mit, None)
        self.assertEqual(meldung(lambda: ri.richtung_pruefen(mit, 180)).code, "msg.series_import.direction_not_allowed")
        ohne = self.stunden([0, 2], [270, None])                 # Richtung nur bei Wind 0 zählt nicht
        self.assertEqual(meldung(lambda: ri.richtung_pruefen(ohne, None)).code, "msg.series_import.fixed_direction_required")
        ri.richtung_pruefen(ohne, 180)
        for still in (self.stunden([0, 0], [250, 250]), self.stunden([0, 0], [None, None])):
            ri.richtung_pruefen(still, None)
            ri.richtung_pruefen(still, 90)

    def test_protokoll_windstille_und_nur_nachts(self):
        tag = dt.date(2026, 6, 26)
        for kopf, wert in (("zeit_utc,t_c,rh,wind,richtung", lambda h, t: ["20", "60", "0", "250"]),     # gefüllt
                           ("zeit_utc,t_c,rh,wind,richtung", lambda h, t: ["20", "60", "0", ""]),        # leer
                           ("zeit_utc,t_c,rh,wind", lambda h, t: ["20", "60", "0"])):                    # fehlt
            with self.subTest(kopf=kopf, beispiel=wert(0, None)):
                st = ri.csv_lesen(text(kopf=kopf, wert=wert))["stunden"]
                ri.richtung_pruefen(st, None)
                prot = ri.protokoll(st, None, [tag], {"art": "CSV", "datei": "x"})
                self.assertEqual((prot["richtung"], prot["richtung_herkunft"]), (None, "Windstille"))
                self.assertEqual(ri.als_gesamtreihe(prot, None)["richtung_herkunft"], "Windstille")
                self.assertIn("durchgehend windstill", ri.annahmen(prot))
                self.assertEqual(ri.protokoll(st, 120.0, [tag], {"art": "CSV", "datei": "x"})["richtung"], 120.0)
        # Richtung nur nachts (0–3 UTC): 6–20 Uhr MESZ leer → alle Stunden mit Wind und Richtung, vermerkt
        nachts = ri.csv_lesen(text(kopf="zeit_utc,t_c,rh,wind,richtung",
                                   wert=lambda h, t: ["20", "60", "2", "200" if t.hour < 3 else ""]))["stunden"]
        prot = ri.protokoll(nachts, None, [tag], {"art": "CSV", "datei": "x"})
        self.assertEqual((prot["richtung"], prot["richtung_herkunft"]), (200.0, ri.RICHTUNG_ALLE))
        self.assertIn("alle Stunden mit Wind und Richtung", ri.als_gesamtreihe(prot, None)["richtung_herkunft"])
        self.assertIn("6–20 Uhr MESZ hatten keine", ri.annahmen(prot))
        ohne = ri.csv_lesen(text(kopf="zeit_utc,t_c,rh,wind", wert=lambda h, t: ["20", "60", "2"]))["stunden"]
        self.assertEqual(meldung(lambda: ri.protokoll(ohne, None, [tag], {"art": "CSV", "datei": "x"})).code,
                         "msg.series_import.direction_required")


if __name__ == "__main__":
    unittest.main()
