"""Fallrezept gegen Dateigrenzen und Eingabevertrag, ohne Raster-/PALM-Import."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import fallrezept as fr


class Fallrezept(unittest.TestCase):
    def test_rechenfehler_mit_parametervertrag(self):
        from klimacheck_core.meldungen import Meldung
        for werte, code, params in (
            ({"puffer": 20}, "msg.common.out_of_range", {"field": "simulation.buffer_factor", "min": 0.25, "max": 10}),
            ({"hmax": -1}, "msg.common.out_of_range", {"field": "simulation.h_max_m", "min": 0, "max": None}),
            ({"von": 8, "bis": 10, "minuten": 121}, "msg.case_recipe.les_minutes_invalid", {"max_duration_min": 120}),
            ({"unerwartet": True}, "msg.case_recipe.simulation_unknown_fields", {"fields": ["unerwartet"]}),
        ):
            with self.subTest(werte=werte), self.assertRaises(Meldung) as e:
                fr.rechnung(werte)
            self.assertEqual((e.exception.code, e.exception.params), (code, params))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.quelle = self.r / "static.nc"
        self.quelle.write_bytes(b"synthetische Eingabe, hier kein NetCDF erforderlich")
        self.wetter = self.r / "wetter.json"
        self.wetter.write_text('{"werte":{"wind_10m":2.0}}')

    def entwurf(self, **kw):
        return fr.vorbereiten(fall="kc_test", jobs=self.r / "jobs",
            eingaben={"quelle": str(self.quelle), "antrieb": str(self.wetter)}, werte={"utc_versatz": 2, **kw})

    def test_vollstaendig_vorgelagert_und_quellenkopie(self):
        d = self.entwurf(von=12, bis=13, puffer=2.0, transpiration=False)
        p = fr.speichern(d)
        job = p.parent
        self.assertFalse((job / "INPUT").exists())
        self.assertFalse((job / "kc_test_fall.json").exists())
        self.assertEqual(set(d["rechnung"]), set(fr.VORGABEN))
        self.assertEqual(d["ausgabe"], {"profil": "standard-v1"})
        kopie = Path(d["eingaben"]["antrieb"])
        self.assertNotEqual(kopie, self.wetter)
        vorher = p.read_bytes()
        self.wetter.write_text('{"werte":{"wind_10m":9}}')
        self.assertEqual(fr.laden(p), d)
        self.assertEqual(fr.argumente(d).ohne_transpiration, True)
        self.assertEqual(fr.speichern(d), p)
        self.assertEqual(p.read_bytes(), vorher)

    def test_aenderung_der_basis_kopie_und_rezept_hash(self):
        d = self.entwurf();p = fr.speichern(d);hashwert = fr.sha256(p)
        self.quelle.write_bytes(b"andere Basis")
        with self.assertRaisesRegex(ValueError, "Eingaben.*verändert"):
            fr.laden(p)
        # Reine Anzeige/Startkonfiguration lädt keine Basisfelder erneut.
        self.assertEqual(fr.laden(p, quellen_pruefen=False), d)
        with self.assertRaisesRegex(ValueError, "Fallrezept.*verändert"):
            fr.laden(p, erwartet="0"*64)
        self.assertEqual(fr.sha256(p), hashwert)
        self.quelle.write_bytes(b"synthetische Eingabe, hier kein NetCDF erforderlich")
        Path(d["eingaben"]["antrieb"]).write_text("{}")
        with self.assertRaisesRegex(ValueError, "Eingaben.*verändert"):
            fr.laden(p)

    def test_palm_parameter_version_und_zeitbedingungen(self):
        alt = self.entwurf()
        self.assertEqual(alt["version"], 1)
        self.assertFalse(fr.argumente(alt).palm)
        parameter = {"dz_m": 2, "atmosphere_spinup_min": 15, "output_interval_s": 600}
        neu = self.entwurf(von=8, bis=9, palm=parameter)
        p = fr.speichern(neu)
        self.assertEqual(fr.laden(p, erwartet=fr.sha256(p))["rechnung"]["palm"], parameter)
        self.assertEqual(neu["version"], 2)
        for falsche_werte in (
            {"palm": {"datei": "/tmp/test"}},
            {"modus": "oberflaeche", "palm": {"atmosphere_spinup_min": 5}},
            # Ausgabeintervalle prüft das Rezept nur bei festem Zeitfenster (fallrezept.py:105); die Vorgabe
            # sonne_ab 1,5 (DECISIONS 21.12., S0-9) verschiebt die Prüfung in den Fallbau.
            {"von": 8, "bis": 9, "sonne_ab": None, "palm": {"atmosphere_spinup_min": 50, "output_interval_s": 900}},
            {"sonne_ab": None, "palm": {"output_interval_s": 30, "averaging_interval_s": 60}},
            {"palm": {"soil_temperature_c": [21] * 7}},
        ):
            with self.subTest(falsche_werte=falsche_werte), self.assertRaises(ValueError):
                fr.rechnung(falsche_werte)

    def test_rans_vorgabe_und_les_parametergrenzen(self):
        rezept = self.entwurf(modus="rans", palm={"output_interval_s": 300})
        self.assertEqual(rezept["rechnung"]["minuten"], 15)
        self.assertEqual(fr.laden(fr.speichern(rezept)), rezept)
        self.assertEqual(self.entwurf(modus="rans", minuten=3)["rechnung"]["minuten"], 3)
        for werte in ({"ensemble": 1}, {"palm": {"turbulence_closure": "1.5-order"}},
                      {"sonne_ab": None, "palm": {"output_interval_s": 1800}}):
            with self.subTest(werte=werte), self.assertRaises(ValueError):
                self.entwurf(modus="rans", **werte)

    def test_optionale_neue_paketdatei_erkannt(self):
        paket = self.r / "paket";paket.mkdir()
        (paket / "paket.json").write_text('{"name":"synthetisch","zeitzone":"Europe/Berlin"}')
        d = fr.vorbereiten(fall="kc_paket", jobs=self.r / "jobs", eingaben={"paket": str(paket)}, werte={})
        p = fr.speichern(d)
        (paket / "pflanzen.json").write_text('{"pflanzen":[]}')
        with self.assertRaisesRegex(ValueError, "pflanzen.json"):
            fr.laden(p)

    def test_fehlende_eingabe_beim_vorbereiten_und_nach_dem_einfrieren(self):
        from klimacheck_core.meldungen import Meldung

        entwurf = self.entwurf()
        rezept = fr.speichern(entwurf)
        Path(entwurf["eingaben"]["antrieb"]).unlink()
        with self.assertRaises(Meldung) as e:
            fr.laden(rezept)
        self.assertEqual((e.exception.code, e.exception.params), ("msg.case_recipe.input_file_missing", {}))

        self.wetter.unlink()
        with self.assertRaises(Meldung) as e:
            self.entwurf()
        self.assertEqual((e.exception.code, e.exception.params), ("msg.case_recipe.input_file_missing", {}))

    def test_rezept_nicht_ueberschreiben_und_fehler_vor_schreiben(self):
        for kw in ({"winddamp": "false"}, {"von": 24}, {"puffer": float("inf")},
                   {"modus": "oberflaeche", "ensemble": 1}, {"unbekannt": 1}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.entwurf(**kw)
        self.assertFalse((self.r / "jobs").exists())
        d = self.entwurf();p = fr.speichern(d);vorher = p.read_bytes()
        anders = copy.deepcopy(d);anders["rechnung"]["bis"] = 20
        with self.assertRaisesRegex(ValueError, "unterscheidet"):
            fr.speichern(anders)
        self.assertEqual(p.read_bytes(), vorher)

    def test_eingefrorene_datei_auch_beim_schreiben_schuetzen(self):
        from klimacheck_core.meldungen import Meldung

        vorher = self.wetter.read_bytes()
        fr._neu(self.wetter, vorher)
        with self.assertRaises(Meldung) as e:
            fr._neu(self.wetter, b"{}")
        self.assertEqual(e.exception.code, "msg.case_recipe.frozen_file_differs")
        self.assertEqual(e.exception.params, {"file_name": "wetter.json"})
        self.assertEqual(e.exception.nur_protokoll, {"path": str(self.wetter)})
        self.assertEqual(self.wetter.read_bytes(), vorher)

    def test_striktes_schema_und_relative_pfade(self):
        d = self.entwurf();p = fr.speichern(d)
        for aendern in (lambda x: x.update(version=99), lambda x: x.update(unbekannt=1),
                       lambda x: x["rechnung"].pop("winddamp"), lambda x: x["eingaben"].update(paket="/tmp"),
                       lambda x: x.update(ausgabe={"profil":"unbekannt"}),
                       lambda x: x["projekt"].update(domain="anders")):
            x = copy.deepcopy(d);aendern(x)
            with self.assertRaises(ValueError):
                fr.pruefen(x)
        relativ = copy.deepcopy(d)
        relativ["jobs"] = "jobs"
        relativ["eingaben"]["quelle"] = "static.nc"
        self.assertEqual(fr.pruefen(relativ, basis=self.r), d)
        self.assertEqual(json.loads(p.read_text())["version"], 1)

    def test_rezept_vor_vorlaufverfahren_bleibt_lesbar(self):
        """Gespeicherte Rezepte ohne vorlauf_verfahren (vor S0) erhalten beim Lesen die Vorgabe None (nach
        Antriebsart, aufgelöst beim Fallbau); die Datei bleibt unverändert, sonst bleibt der Feldvergleich streng."""
        alt = self.entwurf();alt["rechnung"].pop("vorlauf_verfahren")
        self.assertIsNone(fr.pruefen(alt)["rechnung"]["vorlauf_verfahren"])
        x = copy.deepcopy(alt);x["rechnung"].pop("winddamp")
        with self.assertRaises(ValueError):
            fr.pruefen(x)
        self.assertIsNone(fr.argumente(fr.pruefen(alt)).vorlauf_verfahren)


class Vorlaufverfahren(unittest.TestCase):
    """DECISIONS 21.12., S0-4: Rechenfeld vorlauf_verfahren, Vorgabe nach Antriebsart (None: Messreihe wettergang,
    Idealtag extreme; Projektleiter 21.12.2026); ältere Rezepte ohne Feld lesbar."""

    def test_vorgabe_pruefung_und_alte_rezepte(self):
        from klimacheck_core.meldungen import Meldung
        self.assertIsNone(fr.VORGABEN["vorlauf_verfahren"])
        self.assertIsNone(fr.rechnung({})["vorlauf_verfahren"])
        self.assertEqual(fr.VORLAUF_VORGABE, {"messreihe": "wettergang", "idealtag": "extreme"})
        self.assertEqual(fr.vorlauf_verfahren(None, True), ("wettergang", "vorgabe_antriebsart"))
        self.assertEqual(fr.vorlauf_verfahren(None, False), ("extreme", "vorgabe_antriebsart"))
        for wert in fr.VORLAUF_VERFAHREN:                  # eigene Wahl gilt bei beiden Antriebsarten
            for reihe in (True, False):
                self.assertEqual(fr.vorlauf_verfahren(wert, reihe), (wert, "rezept"))
        self.assertEqual(fr.rechnung({"vorlauf_verfahren": "extreme"})["vorlauf_verfahren"], "extreme")
        self.assertEqual(fr.rechnung({"vorlauf_verfahren": "wettergang"})["vorlauf_verfahren"], "wettergang")
        with self.assertRaises(Meldung) as e:
            fr.rechnung({"vorlauf_verfahren": "mittel"})
        self.assertEqual(e.exception.code, "msg.case_recipe.spinup_air_method_invalid")
        self.assertEqual(fr.RECHNUNGSFELDER["vorlauf_verfahren"], "spinup_air_method")


class Mindestwind(unittest.TestCase):
    """DECISIONS W1 (umgesetzt 23.12.2026): Mindestwind je Fall und Rechenart, Vorgabe LES 0, Oberfläche 0,5,
    RANS 2 m/s; nur mit Messreihe, angewandt als max(wind_gemessen, wind_min)."""

    def test_vorgabe_je_rechenart_und_rezeptwert(self):
        from klimacheck_core.antrieb import reihe_ausschnitt
        from klimacheck_core.meldungen import Meldung
        self.assertEqual(fr.MINDESTWIND_VORGABE, {"les": 0.0, "oberflaeche": 0.5, "rans": 2.0})
        self.assertIsNone(fr.rechnung({})["wind_min"])
        for modus, w in fr.MINDESTWIND_VORGABE.items():
            self.assertEqual(fr.mindestwind(None, modus), (w, "vorgabe_rechenart"))
            self.assertEqual(fr.mindestwind(1, modus), (1.0, "rezept"))
        with self.assertRaises(Meldung):
            fr.rechnung({"wind_min": 11})
        st = [{"modellzeit": f"2026-06-27T{h:02d}:00:00", "wind_gemessen": g, "wind": g} for h, g in enumerate((0.0, 0.4, 1.0, 3.0))]
        for modus, erwartet in (("les", [0.0, 0.4, 1.0, 3.0]), ("oberflaeche", [0.5, 0.5, 1.0, 3.0]), ("rans", [2.0, 2.0, 2.0, 3.0])):
            with self.subTest(modus=modus):
                a = reihe_ausschnitt({"stunden": st, "richtung": 180.0}, "2026-06-27", *fr.mindestwind(None, modus))
                self.assertEqual([h["wind"] for h in a["stunden"]], erwartet)
                self.assertEqual([h["wind_gemessen"] for h in a["stunden"]], [0.0, 0.4, 1.0, 3.0])
                self.assertEqual((a["wind_min"], a["wind_min_herkunft"]), (fr.MINDESTWIND_VORGABE[modus], "vorgabe_rechenart"))


class MindestwindErgaenzung(unittest.TestCase):
    """Ergänzung F1/F2 zu W1 (23.12.2026): gemeinsame Anhebung, LES nur wie gemessen."""

    def test_les_pruefung_nur_beim_anlegen(self):
        from klimacheck_core.meldungen import Meldung
        for modus, wert in (("les", None), ("les", 0), ("oberflaeche", 1.0), ("rans", 3.0), ("rans", None)):
            fr.mindestwind_les_pruefen(wert, modus)
        with self.assertRaises(Meldung) as m:
            fr.mindestwind_les_pruefen(1.0, "les")
        self.assertEqual(m.exception.code, "msg.case_recipe.wind_min_not_for_les")
        self.assertEqual(fr.rechnung({"modus": "les", "wind_min": 1.0})["wind_min"], 1.0)   # Altbestand ladbar (F3)
        self.assertEqual(fr.mindestwind(1.0, "les"), (1.0, "rezept"))

    def test_mindestwind_anwenden(self):
        from klimacheck_core.antrieb import mindestwind_anwenden
        from klimacheck_core.meldungen import Meldung
        prot = {"wind_min": 0.0, "richtung": 90.0, "stunden": [{"wind_gemessen": g, "wind": 9.0} for g in (0.2, 1.0, 3.0)]}
        a = mindestwind_anwenden(prot, 2.0, "rezept")
        self.assertEqual([h["wind"] for h in a["stunden"]], [2.0, 2.0, 3.0])       # aus wind_gemessen, nicht aus wind
        self.assertEqual((a["wind_min"], a["wind_min_herkunft"], a["wind_angehoben"], a["richtung"]), (2.0, "rezept", 2, 90.0))
        self.assertEqual(prot["stunden"][0]["wind"], 9.0)                            # Eingabe unverändert
        for st in ([{"wind": 1.0}], [{"wind": 1.0, "wind_gemessen": None}]):
            with self.assertRaises(Meldung) as m:
                mindestwind_anwenden({"stunden": st}, 0.5)
            self.assertEqual(m.exception.code, "msg.forcing.wind_min_requires_measured_wind")
        with self.assertRaises(Meldung):
            mindestwind_anwenden(prot, 11.0)


class Schnitt02(unittest.TestCase):
    """DECISIONS W4/W6: entfallene TRY-Projektauszüge werden erkannt und gemeldet, nicht umgestellt."""

    def test_entfallen(self):
        from klimacheck_core import messreihe
        from klimacheck_core.meldungen import Meldung
        self.assertEqual(len(messreihe.ENTFALLEN_0_2), 6)
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "projekte"
            for p, n in (("liebig", "try2015_hitze"), ("steinmuehle", "try2045_hitze"), ("liebig", "try2015_spitze")):
                self.assertEqual(messreihe.entfallen(d / p / "klima" / n / f"{n}_protokoll.json"),
                                 f"projekte/{p}/klima/{n}/{n}_protokoll.json")
                self.assertEqual(messreihe.entfallen(d / "gruppe" / ".." / p / "klima" / n / f"{n}_protokoll.json"),
                                 f"projekte/{p}/klima/{n}/{n}_protokoll.json")
            for n in ("try2015_hitze_still", "mofwiese_20180623"):
                self.assertIsNone(messreihe.entfallen(d / "liebig" / "klima" / n / f"{n}_protokoll.json"))
            self.assertIsNone(messreihe.entfallen(d / "andere" / "klima" / "try2015_hitze" / "try2015_hitze_protokoll.json"))
            messreihe.entfallen_meldung(d / "liebig" / "klima" / "x" / "x_protokoll.json")      # keine Meldung
            with self.assertRaises(Meldung) as e:
                messreihe.entfallen_meldung(d / "steinmuehle" / "klima" / "try2015_spitze" / "try2015_spitze_protokoll.json")
            self.assertEqual((e.exception.code, str(e.exception)),
                             ("msg.forcing.series_removed_0_2", "Reihe mit dem Schnitt 0.2 entfallen, Gesamtreihe mit Periode verwenden"))


class Bodenquelle(unittest.TestCase):
    """DECISIONS S0-5 (Projektleiter 22.12.2026, Festlegung 7): boden_quelle, Pflicht-Handwert mit Begründung."""

    def test_felder_pruefung_und_alte_rezepte(self):
        from klimacheck_core.meldungen import Meldung
        r = fr.rechnung({})
        self.assertEqual((r["boden_quelle"], r["boden_tief_c"], r["boden_begruendung"]), (None, None, None))
        self.assertEqual(fr.BODEN_QUELLEN, ("hostrada", "try", "messung", "handwert"))
        for q in ("hostrada", "try", "messung"):
            self.assertEqual(fr.rechnung({"boden_quelle": q})["boden_quelle"], q)
        hand = fr.rechnung({"boden_quelle": "handwert", "boden_tief_c": 9.5, "boden_begruendung": "Erdsonde"})
        self.assertEqual((hand["boden_tief_c"], hand["boden_begruendung"]), (9.5, "Erdsonde"))
        for werte, code in (({"boden_quelle": "potsdam"}, "msg.case_recipe.soil_source_invalid"),
                            ({"boden_quelle": "handwert", "boden_begruendung": "x"}, "msg.case_recipe.soil_deep_value_required"),
                            ({"boden_quelle": "handwert", "boden_tief_c": 9.0}, "msg.case_recipe.soil_reason_required"),
                            ({"boden_quelle": "handwert", "boden_tief_c": 9.0, "boden_begruendung": "  "},
                             "msg.case_recipe.soil_reason_required"),
                            ({"boden_quelle": "try", "boden_tief_c": 9.0}, "msg.case_recipe.soil_hand_value_without_source")):
            with self.subTest(werte=werte):
                with self.assertRaises(Meldung) as e:
                    fr.rechnung(werte)
                self.assertEqual(e.exception.code, code)
        self.assertEqual(fr.RECHNUNGSFELDER["boden_quelle"], "soil_source")

    def test_jahresdaten_des_bodens_eingefroren_und_geprueft(self):
        """Korrektur 22.12.2026 (B6): HOSTRADA-Monate und die für den Boden gelesene vollständige Reihe (hinter dem
        Tagesausschnitt im Job) stehen in den Prüfsummen; Änderungen daran erkennt der spätere Bau."""
        import os
        from datetime import datetime, timedelta
        from unittest import mock
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from hostrada_testdaten import monat_schreiben
        from klimacheck_core import boden
        from klimacheck_core.meldungen import Meldung
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        r = Path(tmp.name)
        quelle = r / "static.nc"
        quelle.write_bytes(b"synthetisch")
        daten = r / "daten"
        # Vorgaben: LES 20.07.2026 ab 9 Uhr Ortszeit (UTC+2), ohne Sonnenfenster; Vorlauf 24 h → 19.07. 07 UTC
        beginn = datetime(2026, 7, 19, 7)
        monate = boden.zwoelf_monate(beginn)
        for j, m in monate:
            monat_schreiben(daten, "tas", j, m, lambda z, ix, iy: 15.0, nx=3, ny=3, x0=3915500.0, y0=2671500.0)
        t0 = datetime(2026, 7, 18)
        voll = r / "projekt" / "mess_protokoll.json"
        voll.parent.mkdir()
        voll.write_text(json.dumps({"quelle": {"art": "CSV"}, "standort": "p", "zelle_3034": {
            "rechtswert": 3916500, "hochwert": 2672500}, "stunden": [
            {"utc": (t0 + timedelta(hours=i)).isoformat(), "t_c": 20.0} for i in range(96)]}))
        ausschnitt = r / "ausschnitt_protokoll.json"
        ausschnitt.write_text(json.dumps({"stunden": [], "ausschnitt_quelle": str(voll)}))
        with mock.patch.dict(os.environ, {"KC_DATEN": str(daten)}):
            d = fr.vorbereiten(fall="kc_boden", jobs=r / "jobs", werte={"boden_quelle": "messung", "sonne_ab": None, "utc_versatz": 2},
                               eingaben={"quelle": str(quelle), "antrieb_reihe": str(ausschnitt)})
            gelesen = {Path(k).name for k in d["pruefsummen"]}
            self.assertIn(voll.name, gelesen)
            self.assertLessEqual({Path(boden._hostrada_tas(daten, [m])[0]).name for m in monate}, gelesen)
            fr.eingaben_pruefen(d)
            tas = boden._hostrada_tas(daten, [monate[3]])[0]
            alt = tas.read_bytes()
            tas.write_bytes(alt + b"x")
            with self.assertRaises(Meldung) as e:
                fr.eingaben_pruefen(d)
            self.assertEqual((e.exception.code, e.exception.params["inputs"]), ("msg.case_recipe.inputs_changed", [tas.name]))
            tas.write_bytes(alt)
            voll.write_text(voll.read_text().replace("20.0", "21.0"))
            with self.assertRaises(Meldung) as e:
                fr.eingaben_pruefen(d)
            self.assertEqual(e.exception.params["inputs"], [voll.name])
            # Handwert und Idealtag lesen keine Jahresdaten
            self.assertEqual(fr._bodenquellen({**d, "rechnung": {**d["rechnung"], "boden_quelle": "handwert"}}), {})

    def test_vorbereiten_pflicht_bei_messreihe_und_idealtag_ohne(self):
        """Abschluss 22.12.2026: Messreihe ohne boden_quelle bricht ab (kein Standardwert); Idealtag mit Quelle ebenso."""
        import tempfile
        from klimacheck_core.meldungen import Meldung
        with tempfile.TemporaryDirectory() as d:
            reihe = Path(d) / "r_protokoll.json"
            reihe.write_text("{}")
            basis = {"paket": d}
            for eingaben, werte, code in (({**basis, "antrieb_reihe": str(reihe)}, {}, "msg.case_build.soil_source_required"),
                                          (basis, {"boden_quelle": "try"}, "msg.case_build.soil_source_ideal_day")):
                with self.subTest(code=code), self.assertRaises(Meldung) as e:
                    fr.vorbereiten(fall="kc_x", jobs=d, eingaben=eingaben, werte=werte)
                self.assertEqual(e.exception.code, code)
        self.assertLessEqual({"boden_quelle", "boden_tief_c", "boden_begruendung"}, fr.NACHGETRAGEN)


class Pufferart(unittest.TestCase):
    """Pufferart (creu 25.12.2026): Vorgabe „wind“; „gleichmaessig“ nur bei LES, N 1 bis 6 in Schritten von 0,5,
    winddamp immer ein; ältere Rezepte ohne Feld bauen nach Wind; fall.json nennt Pufferart und Breiten."""

    def test_vorgabe_pruefung_und_alte_rezepte(self):
        from klimacheck_core.meldungen import Meldung
        self.assertEqual(fr.VORGABEN["pufferart"], "wind")
        self.assertEqual(fr.rechnung({})["pufferart"], "wind")
        self.assertIn("pufferart", fr.NACHGETRAGEN)
        self.assertEqual(fr.RECHNUNGSFELDER["pufferart"], "buffer_type")
        r = fr.rechnung({"pufferart": "gleichmaessig", "puffer": 2})
        self.assertTrue(r["winddamp"])                       # ohne Angabe eingeschaltet
        for n in (0.25, 0.5, 1, 1.5, 2.25, 6):              # N 0,25 bis 6 in 0,25 (Nachtrag creu 25.12.2026)
            self.assertEqual(fr.rechnung({"pufferart": "gleichmaessig", "puffer": n})["puffer"], n)
        for werte, code in (({"pufferart": "rund"}, "msg.case_recipe.buffer_type_unknown"),
                            ({"pufferart": "gleichmaessig", "modus": "oberflaeche"}, "msg.case_recipe.buffer_type_les_only"),
                            ({"pufferart": "gleichmaessig", "modus": "rans"}, "msg.case_recipe.buffer_type_les_only"),
                            ({"pufferart": "gleichmaessig", "puffer": 6.25}, "msg.case_recipe.uniform_buffer_factor_invalid"),
                            ({"pufferart": "gleichmaessig", "puffer": 2.1}, "msg.case_recipe.uniform_buffer_factor_invalid"),
                            ({"pufferart": "gleichmaessig", "puffer": 2, "winddamp": False},
                             "msg.case_recipe.uniform_buffer_requires_winddamp")):
            with self.subTest(werte=werte), self.assertRaises(Meldung) as e:
                fr.rechnung(werte)
            self.assertEqual(e.exception.code, code)
        for modus in ("oberflaeche", "rans"):                 # Vorgabe bleibt in allen Rechenarten gültig
            self.assertEqual(fr.rechnung({"modus": modus, "pufferart": "wind"})["pufferart"], "wind")

    def test_windregel_aus_fall(self):
        self.assertEqual(fr.windregel_aus_fall({})["pufferart"], "wind")
        self.assertEqual(fr.windregel_aus_fall({"windregel": {"richtung_regel": "fix", "puffer_regel": "stetig"}})["pufferart"], "wind")
        seiten = {s: {"breite_m": 40.0, "zellen": 40} for s in ("nord", "ost", "sued", "west")}
        w = fr.windregel_aus_fall({"windregel": {"richtung_regel": "var", "puffer_regel": "stetig", "pufferart": "gleichmaessig",
                                                 "puffer_faktor": 2.0, "puffer_seiten": seiten}})
        self.assertEqual((w["pufferart"], w["puffer_faktor"], w["puffer_seiten"]), ("gleichmaessig", 2.0, seiten))


class SchmalerRandRezept(unittest.TestCase):
    """puffer 0 ist die Kennung des schmalen Rands, nur bei der Oberflächenrechnung (Teil 4a-B, creu 25.12.2026)."""

    def test_puffer_null_nur_oberflaeche(self):
        from klimacheck_core.meldungen import Meldung
        r = fr.rechnung({"modus": "oberflaeche", "puffer": 0})
        self.assertTrue(fr.schmaler_rand(r))
        self.assertNotIn("rand", fr.VORGABEN)
        self.assertEqual(fr.VORGABEN["puffer"], 2.0)
        for modus in ("les", "rans"):
            with self.subTest(modus=modus), self.assertRaises(Meldung) as e:
                fr.rechnung({"modus": modus, "puffer": 0})
            self.assertEqual(e.exception.code, "msg.common.out_of_range")
        with self.assertRaises(Meldung):
            fr.rechnung({"modus": "oberflaeche", "puffer": 0.1})
        alt = fr.rechnung({"modus": "oberflaeche", "puffer": 2.0})   # alte Oberflächenrezepte bleiben gültig
        self.assertFalse(fr.schmaler_rand(alt))

    def test_vorbereiten_setzt_den_rand(self):
        with tempfile.TemporaryDirectory() as tmp:
            q = Path(tmp) / "static.nc"
            q.write_bytes(b"x")
            for name, werte, kw, erwartet in (("neu", {"modus": "oberflaeche", "puffer": 3.0}, {}, 0.0),
                                              ("ohne", {"modus": "oberflaeche"}, {}, 0.0),
                                              ("vergleich", {"modus": "oberflaeche", "puffer": 2.0},
                                               {"oberflaeche_windpuffer": True}, 2.0),
                                              ("les", {"modus": "les", "puffer": 3.0}, {}, 3.0)):
                with self.subTest(name=name):
                    (Path(tmp) / name).mkdir()
                    d = fr.vorbereiten(fall=name, jobs=tmp, werte={**werte, "utc_versatz": 2},
                                       eingaben=dict(quelle=str(q), paket=None, szenario=None, antrieb=None,
                                                     antrieb_reihe=None), **kw)
                    self.assertEqual(d["rechnung"]["puffer"], erwartet)


class Pufferkarten(unittest.TestCase):
    """Pufferkarten des Fallformulars (Auftrag „Ein Formular“, creu 25.12.2026): Stufen, nächste Stufe, Rechenfenster."""

    def test_verkleinert_eins_entspricht_gleichmaessig_eins_in_kennung_und_ergebnis(self):
        """Nachfrage creu 31.12.2026: Kartenname ist keine zusätzliche Rechenwahl; FFT-Breite bleibt sichtbar."""
        from klimacheck_core import laufkennung, pufferangabe
        karte = fr.PUFFERKARTEN["verkleinert"]
        aus_karte = fr.rechnung({"modus": "les", "pufferart": karte["pufferart"], "puffer": karte["vorgabe"]})
        direkt = fr.rechnung({"modus": "les", "pufferart": "gleichmaessig", "puffer": 1.0, "winddamp": True})
        self.assertEqual(aus_karte, direkt)
        self.assertTrue(aus_karte["winddamp"])
        # Synthetischer Rezeptinhalt: gleiche Eingaben, gleicher Softwarestand, keine Rechnung.
        basis = {"version": 1, "projekt": {}, "eingaben": {}, "notizen": {"code_stand": "synthetischer-test"}}
        a, b = ({**basis, "rechnung": r} for r in (aus_karte, direkt))
        self.assertEqual(laufkennung.kennung(a), laufkennung.kennung(b))
        self.assertEqual(dict(laufkennung.anzeige(laufkennung.inhalt(a)))["buffer"], "1 (gleichmaessig)")
        nach_wind = {**basis, "rechnung": fr.rechnung({"modus": "les", "pufferart": "wind", "puffer": 1.0})}
        self.assertNotEqual(laufkennung.kennung(a), laufkennung.kennung(nach_wind))
        # Beispiel eines gespeicherten Gitters: Wunsch 1 Haushöhe, nach FFT an einer Seite 0,9.
        angabe = pufferangabe.angabe({"modus": "les", "pufferart": aus_karte["pufferart"],
            "puffer_faktor": aus_karte["puffer"], "dx_m": 1.0, "h_max_m": 10.0,
            "puffer": {"zellen": {"nord": 10, "ost": 10, "sued": 10, "west": 9}}})
        self.assertEqual((angabe["karte"], angabe["stufe"]), ("verkleinert", 1.0))
        self.assertEqual(angabe["schmalste_seite"], {"seite": "west", "m": 9.0, "haushoehen": 0.9})

    def test_naechste_stufe(self):
        n = fr.naechste_pufferstufe
        self.assertEqual([n("wind", 2.0), n(None, 2.25), n("wind", 6.0), n("wind", 8.0)], [2.5, 2.5, None, None])
        self.assertEqual([n("gleichmaessig", 0.5), n("gleichmaessig", 1.75), n("gleichmaessig", 2.0),
                          n("gleichmaessig", 3.0)], [0.75, 2.0, None, None])
        self.assertIsNone(n("wind", None))
        self.assertEqual(fr.pufferkarte("gleichmaessig"), "verkleinert")
        self.assertEqual(fr.pufferkarte(None), "literatur")
        for k in fr.PUFFERKARTEN.values():               # jede Stufe ist ein gültiger Rezeptwert
            self.assertIn(k["vorgabe"], k["stufen"])
        self.assertNotIn("pufferkarte", fr.VORGABEN)

    def test_rechenfenster_wie_fallbau(self):
        """Liebig am 10.07.2015, Sonne über 1,5°, UTC+2: LES ab 00:00 bis Sonnenuntergang aufgerundet, also 0–22 Uhr."""
        r = fr.rechnung({"tag": "2015-07-10", "modus": "les", "sonne_ab": 1.5})
        r["utc_versatz"] = 2
        f = fr.rechenfenster(r, 50.58, 8.68)
        self.assertEqual((f["von"], f["bis"], f["sonnenfenster"], f["dauer_s"]), (0, 22, True, 22 * 3600.0))
        self.assertIsNone(fr.rechenfenster(r))                          # ohne Lage nicht bestimmbar
        fest = fr.rechnung({"tag": "2015-07-10", "modus": "les", "sonne_ab": None, "von": 10, "bis": 14,
                                    "minuten": 30})
        self.assertEqual(fr.rechenfenster(fest), {"von": 10, "bis": 14, "sonnenfenster": False, "dauer_s": 1800.0})



