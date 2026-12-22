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
            eingaben={"quelle": str(self.quelle), "antrieb": str(self.wetter)}, werte=kw)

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
        (paket / "paket.json").write_text('{"name":"synthetisch"}')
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
