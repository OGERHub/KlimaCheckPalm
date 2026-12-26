"""Learning content validation, fixed pair selection and project access."""

import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from web.tests.test_profile import profile
from klimacheck_web import lernpfade


class LernpfadeTest(unittest.TestCase):
    def setUp(self):
        self.pfade = lernpfade.vorlagen()
        self.zuordnung = {"id": "schulhof_hitze", "projekt": "hof",
                          "basis": "ist_1", "massnahme": "rasen_1"}

    def test_fallnamen_bis_80_zeichen_wie_beim_erzeugen(self):
        """Erzeugt werden Fallnamen bis 80 Zeichen (PALM run_identifier); Leser dürfen sie nicht verwerfen
        (Prüfbericht 14.11.2026, E11)."""
        import re
        self.assertTrue(lernpfade.FALL.fullmatch("a" * 80))
        self.assertFalse(lernpfade.FALL.fullmatch("a" * 81))
        wurzel = Path(__file__).resolve().parents[1] / "klimacheck_web"
        for datei in ("speicher.py", "rechenknoten.py", "lernpfade.py"):
            self.assertNotIn("[A-Za-z0-9_]{1,64}", (wurzel / datei).read_text(encoding="utf-8"), datei)
        self.assertTrue(re.search(r"len\(fall\) > 80", (wurzel / "speicher.py").read_text(encoding="utf-8")))

    def test_vorlagen_und_zuordnung_validieren(self):
        self.assertTrue({"erkundung", "beteiligung", "forschungsfrage"} <= lernpfade.pruefen(self.pfade).keys())
        self.assertIn("planen", self.pfade["forschungsfrage"]["schritte"][1]["aktionen"])
        lernpfade.zuordnung_pruefen(self.zuordnung, self.pfade)
        for aenderung in ({"id": "unbekannt"}, {"massnahme": "ist_1"}, {"basis": None},
                          {"projekt": "../hof"}):
            with self.subTest(aenderung=aenderung), self.assertRaises(ValueError):
                lernpfade.zuordnung_pruefen({**self.zuordnung, **aenderung}, self.pfade)
        kopie = copy.deepcopy(self.pfade)
        kopie["hotspot"]["schritte"][0]["auftrag"]["en"] = ""
        with self.assertRaisesRegex(ValueError, "Complete the EN title and content"):
            lernpfade.pruefen(kopie)
        kopie["hotspot"]["titel"]["en"] = ""
        kopie["hotspot"]["schritte"][0]["beleg"] = {"de": "", "en": ""}
        self.assertEqual(lernpfade.pruefen(kopie), kopie)

    def test_bestehende_profile_und_eigene_lernvorlage(self):
        import json
        davor = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))
        self.assertEqual(profile.pruefe(davor), davor)
        konfig = copy.deepcopy(davor)
        konfig["lernpfade"] = {"eigener_kurs": self.pfade["schulhof_hitze"]}
        konfig["profile"]["offen"]["darstellung"]["lernpfad"] = {
            **self.zuordnung, "id": "eigener_kurs",
        }
        self.assertEqual(profile.pruefe(konfig), konfig)
        konfig["lernpfade"]["eigener_kurs"]["schritte"][1]["id"] = "ort"
        with self.assertRaisesRegex(profile.Strukturfehler, "duplicate learning step"):
            profile.pruefe(konfig)

    def test_gleichwertige_metadaten_und_unpassende_laeufe(self):
        basis = {
            "fall": "ist_1", "standort_id": "hof", "modus": "oberflaeche",
            "status": {"zustand": "fertig"}, "zellen": [40, 40, 20],
            "gitter": {"dx": 1, "dy": 1}, "h_max_m": 5, "puffer_faktor": 2,
            "antrieb": {"t_max": 35}, "antrieb_name": "heiss", "les_ortszeit": [9, 18],
            "origin_utc": "2026-07-20", "zeit_null_ortszeit": 18, "dx_m": 1,
            "drehung_grad": 0,
        }
        soll = {**basis, "fall": "rasen_1", "gitter": {"dy": 1, "dx": 1}}
        self.assertIsNone(lernpfade.paar_fehler(basis, soll, "hof"))
        self.assertEqual(lernpfade.paar_fehler(basis, None, "hof"), "missing_pair")
        self.assertEqual(lernpfade.paar_fehler(basis, {**soll, "dx_m": 2}, "hof"), "incompatible_runs")

    def test_bildimport_normalisiert_und_lehnt_andere_formate_ab(self):
        import numpy as np
        from rasterio.io import MemoryFile
        from klimacheck_web.plan import png

        image = np.zeros((4, 8, 12), dtype=np.uint8)
        image[1] = 50
        image[3] = 255
        data = png(image)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = lernpfade.bild_ablegen(root, data)
            self.assertRegex(name, r"^[0-9a-f]{64}\.png$")
            self.assertEqual(name, lernpfade.bild_ablegen(root, data))
            with MemoryFile((root / "gemeinsam/lernpfad-bilder" / name).read_bytes()) as mem, mem.open() as raster:
                np.testing.assert_array_equal(raster.read(), image)
            with self.assertRaisesRegex(ValueError, "Only PNG and JPEG"):
                lernpfade.bild_ablegen(root, b"<svg></svg>")

    def test_lernzugang_ohne_projekt_sieht_keine_fallkennungen(self):
        from klimacheck_web import server

        profil = {"darstellung": {"lernpfad": self.zuordnung},
                  "unterricht": {"projekte": ["hof"]}}
        with patch.object(server, "_lernpaar_fehler", return_value=None) as validieren:
            kurs = server._lernkurs({}, profil, ["fremd"])
            self.assertEqual(kurs["fehler"], "project_unavailable")
            self.assertIsNone(kurs["paar"])
            self.assertIsNone(kurs["projekt"])
            validieren.assert_not_called()
            self.assertEqual(server._lernkurs({}, profil, ["hof"])["paar"],
                             {"basis": "ist_1", "fall": "rasen_1", "plan_titel": None})

    def test_bibliothek_speichert_ohne_projekt_oder_profilzuordnung(self):
        from klimacheck_web import server

        path = self.pfade["forschungsfrage"]
        with TemporaryDirectory() as tmp:
            (Path(tmp) / "profile.json").write_bytes(profile.VORLAGE.read_bytes())   # wie vom Installer angelegt
            store = profile.Profile(Path(tmp) / "profile.json")
            old = store.lesen()
            revision = profile.revision(old)
            request = server.LernpfadSpeichern(id="ungebunden", inhalt=path, revision=revision)
            with patch.object(server, "profil_speicher", return_value=store):
                result = server.admin_lernpfad_speichern(request)
                self.assertEqual(result["lernpfade"]["ungebunden"], path)
                self.assertEqual(store.lesen(), {**old, "lernpfade": {"ungebunden": path}})
                self.assertEqual(result["revision"], profile.revision(store.lesen()))
                with self.assertRaises(profile.Konfliktmeldung) as stale:
                    server.admin_lernpfad_speichern(request)
                self.assertEqual(stale.exception.code, "msg.teaching_profile.changed_reload")
