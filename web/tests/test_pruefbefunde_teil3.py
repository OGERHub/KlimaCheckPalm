"""Prüfbefunde Teil 3 (creu 28.12.2026), Web-Teil: B11, B19 und weitere Punkte; je Punkt ein Gegenbeispiel."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_bericht import RAUM, falsches_feld, falsches_meta, job  # noqa: E402
from klimacheck_web import bericht as b, ergebnisse  # noqa: E402

WURZEL = Path(__file__).resolve().parents[1] / "klimacheck_web"


def texte(sprache):
    return json.loads((WURZEL / "i18n" / f"{sprache}.json").read_text(encoding="utf-8"))


class B11RansText(unittest.TestCase):
    def test_vorlauf_24_stunden(self):
        from klimacheck_core import palm_parameter
        h = palm_parameter.FELDER["surface_spinup_h"]["standard"]
        self.assertEqual(h, 24)
        self.assertIn("24 Stunden Oberflächenvorlauf", texte("de")["ui.palm.mode.rans"])
        self.assertIn("24 hours of surface spin-up", texte("en")["ui.palm.mode.rans"])
        for sp in ("de", "en"):
            self.assertNotIn("sechs" if sp == "de" else "six", texte(sp)["ui.palm.mode.rans"])


def mit_boden(j: Path, fall: str, boden):
    d = json.loads((j / f"{fall}_fall.json").read_text())
    if boden is not None:
        d["boden"] = boden
    (j / f"{fall}_fall.json").write_text(json.dumps(d))


class B19Bodenfeuchte(unittest.TestCase):
    def test_referenzprofil_ist_keine_flaechendeckende_feuchte(self):
        # Zwei Bodentypen: Das gespeicherte Profil gehört zum häufigeren Typ 3.
        # Die Eingabe und die Begrenzung bleiben als getrennte Angaben erhalten.
        boden = {"bodentyp": 3, "bodentyp_zellen": {"3": 7, "2": 2},
                 "feuchte_m3m3": [0.55] * 8, "feuchte_gerechnet_m3m3": [0.439] * 8,
                 "feuchte_begrenzt": True}
        for sprache, referenz, eingabe, oertlich in (
                ("de", "häufigsten Bodentyp (3)", "eingegeben 0,55", "örtlich"),
                ("en", "most frequent soil type (3)", "entered 0.55", "locally")):
            with self.subTest(sprache=sprache):
                aus = b.bodenfeuchte_text({"boden": boden}, sprache)
                self.assertIn(referenz, aus)
                self.assertIn(eingabe, aus)
                self.assertIn(oertlich, aus)
        self.assertEqual(boden["feuchte_m3m3"], [0.55] * 8)

    def test_startwerte_und_bedingte_modellwerte(self):
        for sprache, messung, relativ in (("de", "keine Messung", "nur relativ"),
                                          ("en", "not a measurement", "only relative")):
            t = texte(sprache)
            for key in ("soil_moisture", "soil_moisture_run"):
                self.assertNotIn(messung, t["comparison_report.limit." + key])
            for key in ("report.limitation.surface_mode_relative_only", "comparison_report.limit.surface_mode",
                        "ui.results.surface_summary"):
                self.assertNotIn(relativ, t[key])
        self.assertIn("Startwert 0,3", b.grenzen_lauf({"boden": {"feuchte_m3m3": [0.3] * 8}})[0])
        self.assertIn("RANS", texte("de")["cli.case_build.les_window"].format(
            mode="RANS", start=0, end=12, origin="00:00", hours=24))

    def test_text(self):
        self.assertEqual(b.bodenfeuchte_text({"boden": {"feuchte_m3m3": [0.3] * 8, "feuchte_gerechnet_m3m3": [0.3] * 8}}),
                         "0,3 m³/m³ in allen Schichten")
        self.assertEqual(b.bodenfeuchte_text({}, "en"), "not stored")
        self.assertEqual(b.bodenfeuchte_text({"boden": {"feuchte_gerechnet_m3m3": [0.3, 0.2]}}, "en"),
                         "0.3, 0.2 m³/m³ from top to bottom")
        begrenzt = {"boden": {"feuchte_m3m3": [0.55] * 8, "feuchte_gerechnet_m3m3": [0.439] * 8, "feuchte_begrenzt": True}}
        self.assertEqual(b.bodenfeuchte_text(begrenzt),
                         "0,439 m³/m³ in allen Schichten, auf die Sättigung begrenzt (eingegeben 0,55 m³/m³ in allen Schichten)")

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", falsches_feld)
    @mock.patch.object(ergebnisse, "meta", falsches_meta)
    def test_lauf_und_vergleich(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = job(Path(t), "a", 0.0), job(Path(t), "b", 1.0)
            mit_boden(ja, "a", {"feuchte_m3m3": [0.3] * 8, "feuchte_gerechnet_m3m3": [0.3] * 8})
            mit_boden(jb, "b", None)                                         # alter Fall ohne Angabe
            html = b.bericht(ja, "a")[0].read_text(encoding="utf-8")
            self.assertIn("Bodenfeuchte: Startwert 0,3 m³/m³ in allen Schichten", html)
            self.assertNotIn("0,25", html)
            h_de, h_en, datei, _ = b.vergleich(ja, "a", jb, "b")
            de, en = h_de.read_text(encoding="utf-8"), h_en.read_text(encoding="utf-8")
            self.assertIn("Startwert Basis 0,3 m³/m³ in allen Schichten, Szenario nicht gespeichert", de)
            self.assertIn("initial value base 0.3 m³/m³ in all layers, scenario not stored", en)
            self.assertIn("Szenario nicht gespeichert", json.loads(datei.read_text())["grenzen"][0])


def les_ausgabe(job: Path, zu, maske=False, maskenzeit=3600.0, zeiten=(3600.0,)):
    """Künstliche LES-Ausgabe: av_xy und xy mit theta, u, v; optional geländefolgende Maske (nur Datei)."""
    import numpy as np
    from netCDF4 import Dataset
    (job / "OUTPUT").mkdir()
    ny = nx = 3
    np.save(job / "f_kern.npy", np.ones((ny, nx), bool))
    (job / "f_fall.json").write_text(json.dumps({"modus": "les", "gitter": {"dz": 2.0}}))
    for art in ("xy", "av_xy"):
        with Dataset(job / "OUTPUT" / f"f_{art}.000.nc", "w") as nc:
            for d, n in (("time", len(zeiten)), ("zu_xy", len(zu)), ("y", ny), ("x", nx)):
                nc.createDimension(d, n)
            nc.createVariable("time", "f8", ("time",))[:] = list(zeiten)
            nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = zu
            for name in ("theta_xy", "u_xy", "v_xy"):
                nc.createVariable(name, "f4", ("time", "zu_xy", "y", "x"))[:] = 300.0 if name == "theta_xy" else 1.0
    if maske:
        with Dataset(job / "OUTPUT" / "f_av_masked_M01.000.nc", "w") as nc:
            nc.createDimension("time", 1)
            nc.createVariable("time", "f8", ("time",))[:] = [maskenzeit]


class B17B18WindUndHoehe(unittest.TestCase):
    def test_hoehe_aus_ausgabe_und_mittlerer_vektor(self):
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0])                                  # dz 2 m: nächste Höhe zu 1,5 m ist 1 m
            de, en = ergebnisse.meta(job, "f")["groessen"], ergebnisse.meta(job, "f", sprache="en")["groessen"]
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av"), 1.0)
            self.assertIn("Θ 1 m", de["theta"])
            self.assertIn("Wind 1 m", de["wind"])
            self.assertNotIn("1,5 m", de["theta"] + de["wind"])
            self.assertIn("at 1 m", en["wind"])
            self.assertIn("Betrag des mittleren Windvektors", de["wind"])         # Zeitmittel (B17)
            self.assertIn("magnitude of the mean wind vector", en["wind"])
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0], maske=True)                      # Maske: Ebene 2 bei dz 2 m = 3 m
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av"), 3.0)
            self.assertIn("Θ 3 m", ergebnisse.meta(job, "f")["groessen"]["theta"])

    def test_maske_zu_weit_entfernt_nennt_xy_hoehe(self):
        # creu 29.12.2026: Maske vorhanden, aber 120 s (> MASKE_ZEITABSTAND_S) von der Ausgabezeit entfernt; feld()
        # nimmt dann die xy-Ausgabe, der Titel nennt deren Höhe (1 m), nicht die Maskenhöhe (3 m)
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0], maske=True, maskenzeit=3720.0)
            self.assertIsNone(ergebnisse.maske_zeitindex(job, "f", True, 3600.0))
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av", 3600.0), 1.0)
            self.assertEqual(ergebnisse.luft_hoehe_m(job, "f", "av"), 1.0)
            self.assertIn("Θ 1 m", ergebnisse.meta(job, "f")["groessen"]["theta"])
            self.assertIn("Θ 1 m", ergebnisse.feldtitel(job, "f", "theta", 3600.0))
            self.assertIn("Wind 1 m", ergebnisse.feldtitel(job, "f", "wind", 3600.0, sprache="de"))
        with tempfile.TemporaryDirectory() as t:
            job = Path(t)
            les_ausgabe(job, [1.0, 3.0], maske=True, maskenzeit=3630.0)          # 30 s: Maske gilt
            self.assertIn("Θ 3 m", ergebnisse.feldtitel(job, "f", "theta", 3600.0))

    @unittest.skipUnless(shutil.which("node"), "Node fehlt")
    def test_alle_ansichten_nennen_die_hoehe_der_gewaehlten_zeit(self):
        r = subprocess.run([shutil.which("node"), str(Path(__file__).with_name("test_hoehentitel_ui.js"))],
                           capture_output=True, text=True, timeout=15)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def laeufe(self, wurzel: Path):
        """a: Quelle wechselt (1 h xy = 1 m, 2 h Maske = 3 m); b: immer xy = 1 m; c: immer 1 m wie b."""
        for fall, maske in (("a", True), ("b", False), ("c", False)):
            j = job(wurzel, fall, 0.0)
            alt = json.loads((j / f"{fall}_fall.json").read_text())
            les_ausgabe(j, [1.0, 3.0], maske=maske, maskenzeit=7200.0, zeiten=(3600.0, 7200.0))
            for p in list(j.rglob("f_*")):
                p.rename(p.with_name(fall + p.name[1:]))
            (j / f"{fall}_fall.json").write_text(json.dumps(dict(alt, gitter={"dz": 2.0})))

    @staticmethod
    def feld(job, fall, g, i):
        import numpy as np
        return np.full((3, 3), 20.0 + i), 3600.0 * (range(2)[i] + 1)

    def test_bericht_nennt_dieselben_hoehen_wie_die_karte(self):
        # creu 29.12.2026: Bericht und Export dürfen nichts anderes sagen als die Karte
        with tempfile.TemporaryDirectory() as t, mock.patch.object(ergebnisse, "raumbezug", return_value=RAUM), \
                mock.patch.object(ergebnisse, "feld", self.feld):
            w = Path(t)
            self.laeufe(w)
            k = b.kennzahlen(w / "a", "a")
            for g in ("theta", "wind"):
                self.assertEqual([z["hoehe_m"] for z in k["groessen"][g]["zeiten"]], [1.0, 3.0])
                for z in k["groessen"][g]["zeiten"]:                   # dieselbe Höhe wie der Kartentitel
                    self.assertIn(f"{z['hoehe_m']:g} m", ergebnisse.feldtitel(w / "a", "a", g, z["zeit_s"]))
            html = b.bericht(w / "a", "a")[0].read_text(encoding="utf-8")
            self.assertIn("Θ 1 / 3 m", html); self.assertIn("Wind 1 / 3 m", html); self.assertIn("<th>Höhe (m)</th>", html)
            html = b.bericht(w / "b", "b")[0].read_text(encoding="utf-8")
            self.assertIn("Θ 1 m", html); self.assertNotIn("<th>Höhe (m)</th>", html)
            de, en, _, _ = b.vergleich(w / "a", "a", w / "b", "b")
            de, en = de.read_text(encoding="utf-8"), en.read_text(encoding="utf-8")
            self.assertRegex(de, r"Θ 1 / 3 m[^<]*\(Basislauf\), Θ 1 m[^<]*\(Szenariolauf\)")
            self.assertIn("<th>Höhe Szenariolauf (m)</th>", de)
            self.assertRegex(en, r"Wind at 1 / 3 m[^<]*\(base run\), Wind at 1 m[^<]*\(scenario run\)")
            de = b.vergleich(w / "b", "b", w / "c", "c")[0].read_text(encoding="utf-8")
            self.assertNotIn("(Basislauf), ", de); self.assertNotIn("Höhe Basislauf", de)

    @unittest.skipUnless(importlib.util.find_spec("rasterio"), "rasterio fehlt")
    def test_qgis_export_nennt_dieselben_hoehen_wie_die_karte(self):
        from types import SimpleNamespace
        import numpy as np
        import rasterio
        from rasterio.transform import Affine
        from klimacheck_web import export
        with tempfile.TemporaryDirectory() as t, mock.patch.object(ergebnisse, "feld", self.feld), \
                mock.patch.object(export, "georeferenz", return_value=(Affine(1, 0, 0, 0, -1, 3), 25832, None)):
            w = Path(t)
            self.laeufe(w)
            sp = SimpleNamespace(k=SimpleNamespace(jobs=w, daten=w))
            z = export.exportieren(sp, "a", w / "ex", "b", ["theta", "wind"])
            with rasterio.open(z / "wind.tif") as r:
                self.assertEqual(r.descriptions, ("10:00 · 1 m", "11:00 · 3 m"))
                self.assertIn("Wind 1 / 3 m", r.tags()["title_de"])
                for i, h in ((1, 1), (2, 3)):
                    self.assertEqual(r.tags(i)["title_de"], ergebnisse.feldtitel(w / "a", "a", "wind", 3600.0 * i))
                    self.assertEqual(float(r.tags(i)["height_m"]), h)
                np.testing.assert_allclose(r.read(2), 21.0)              # Werte unverändert
            with rasterio.open(z / "theta_minus_comparison.tif") as r:
                self.assertEqual(r.descriptions, ("10:00 · 1 m", "11:00 · 3 m − 1 m"))
                self.assertIn("Θ 1 m", r.tags()["comparison_title_de"])
                self.assertEqual(float(r.tags(2)["comparison_height_m"]), 1.0)
            liesmich = (z / "README.txt").read_text(encoding="utf-8")
            self.assertIn("Θ 1 / 3 m", liesmich); self.assertIn("b: Θ 1 m", liesmich)
            z = export.exportieren(sp, "a", w / "eine", None, ["wind"], 1)   # eine Zeit: nur deren Höhe
            with rasterio.open(z / "wind.tif") as r:
                self.assertIn("Wind 3 m", r.tags()["title_de"])

    @unittest.skipUnless(importlib.util.find_spec("fastapi"), "FastAPI fehlt")
    def test_vergleich_nennt_je_lauf_die_eigene_hoehe(self):
        # A: xy-Ausgabe bei 1 m; B: Maske bei dz 2 m = 3 m. Die Route liefert beide Titel (creu 29.12.2026).
        import numpy as np
        from klimacheck_web.speicher import Konfig, Speicher
        with tempfile.TemporaryDirectory() as t:
            wurzel = Path(t)
            for fall, maske in (("a", False), ("b", True)):
                (wurzel / fall).mkdir()
                les_ausgabe(wurzel / fall, [1.0, 3.0], maske=maske)
                for alt in list((wurzel / fall).rglob("f_*")):
                    alt.rename(alt.with_name(fall + alt.name[1:]))
            sp = Speicher(Konfig(daten=wurzel, jobs=wurzel, pakete=wurzel / "pakete",
                                 protokoll=wurzel / "web.jsonl", batches=wurzel / "batches"))
            with mock.patch("klimacheck_web.speicher.Speicher", return_value=sp):
                server = importlib.import_module("klimacheck_web.server")
            with mock.patch.object(server, "sp", sp), mock.patch.object(server, "_nullzeit", return_value=0.0), \
                    mock.patch.object(ergebnisse, "raumbezug", return_value=RAUM), \
                    mock.patch.object(ergebnisse, "pruefe_vergleichsgitter", return_value=[]), \
                    mock.patch.object(ergebnisse, "feld", return_value=(np.ones((3, 3)), 3600.0)):
                for g, name in (("theta", "Θ"), ("wind", "Wind")):
                    r = server.ergebnis("a", g, vergleich="b", sprache="de")
                    self.assertIn(f"{name} 1 m", r["titel"])
                    self.assertIn(f"{name} 3 m", r["vergleich_titel"])
                self.assertIn("at 3 m", server.ergebnis("a", "wind", vergleich="b", sprache="en")["vergleich_titel"])

    def test_texte(self):
        for sp, satz in (("de", "Betrag des mittleren Windvektors"), ("en", "magnitude of the mean wind vector")):
            t = texte(sp)
            self.assertIn(satz, t["quantity.wind.explanation"])
            self.assertIn(satz, t["quantity.utci_av.explanation"])
        self.assertEqual(texte("de")["figure.wind.label_4"], "1,5 m bei 1 m Schichtdicke")
        self.assertEqual(texte("en")["figure.wind.label_4"], "1.5 m at 1 m layer thickness")


def bio_meta(job, fall, sprache="de"):
    return {"groessen": {"bio_utci": ergebnisse.groessentitel("bio_utci", sprache)}, "art": {"bio_utci": "xy"},
            "zeiten": {"xy": [3600.0, 7200.0]}}


class B21PalmBio(unittest.TestCase):
    def test_kennzeichnung(self):
        self.assertTrue(all(ergebnisse.palm_bio(g) for g in ("bio_utci", "bio_utci_av", "bio_perct", "bio_pet",
                                                             "roh|av|bio_utci*_xy|0")))
        self.assertFalse(any(ergebnisse.palm_bio(g) for g in ("utci", "utci_av", "bio_mrt", "roh|xy|theta_xy|1")))
        self.assertTrue(ergebnisse.groessentitel("bio_utci").endswith("PALM-BIO, fehlerhafte Eingangswerte"))
        self.assertTrue(ergebnisse.groessentitel("bio_perct", "en").endswith("PALM-BIO, flawed inputs"))
        self.assertNotIn("PALM-BIO", ergebnisse.groessentitel("utci"))
        for sp, satz in (("de", "Summe der Komponentenbeträge"), ("en", "sum of the component magnitudes")):
            t = texte(sp)
            for k in ("quantity.bio_utci.explanation", "quantity.bio_utci_av.explanation", "quantity.bio_perct.explanation",
                      "report.limitation.palm_bio_air_temperature_without_pressure", "ui.results.palm_bio_flawed",
                      "comparison_report.limit.palm_bio", "qgis.palm_bio_flawed"):
                self.assertIn(satz, t[k], (sp, k))
        seite = (WURZEL / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("if(palmBio(e.g))leg+=", seite)                    # Legende jeder Karte, auch der großen

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", falsches_feld)
    @mock.patch.object(ergebnisse, "meta", bio_meta)
    def test_vergleichsbericht(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = job(Path(t), "a", 0.0), job(Path(t), "b", 1.0)
            h_de, h_en, _, _ = b.vergleich(ja, "a", jb, "b")
            self.assertIn("PALM-BIO rechnet mit fehlerhaften Eingangswerten", h_de.read_text(encoding="utf-8"))
            self.assertIn("PALM-BIO uses flawed inputs", h_en.read_text(encoding="utf-8"))


class B8B9Dokumentiert(unittest.TestCase):
    def test_texte(self):
        # PALM 25.10.1 urban_surface_mod.f90, extensive/intensive Vorgaben:
        # LAI 2/4 und letzte Substratgrenze 0,20/0,80 m. Die intensive Vorgabe
        # ist keine Aussage über jede Fassadenbegrünung (green_type_roof == 2).
        for sprache, datei, tiefen, dick, duenner in (
                ("de", "SCIENCE.md", ("LAI 4 und 0,80 m", "LAI 2 und 0,20 m"),
                 "dickere Stämme", "höchstens der Rasterweite"),
                ("en", "SCIENCE.en.md", ("LAI 4 and 0.80 m", "LAI 2 and 0.20 m"),
                 "Thicker trunks", "no larger than the horizontal cell size")):
            with self.subTest(sprache=sprache):
                science = (WURZEL.parents[1] / datei).read_text(encoding="utf-8")
                for wert in (*tiefen, dick, duenner):
                    self.assertIn(wert, science)
                hilfe = texte(sprache)["ui.topic.begruenung.text"]
                for wert in (("Blattflächenindex 4", "Blattflächenindex 2") if sprache == "de"
                             else ("leaf area index of 4", "leaf area index of 2")):
                    self.assertIn(wert, hilfe)
                self.assertNotIn("statt 1,5" if sprache == "de" else "instead of 1.5", hilfe)
        self.assertIn("0,28 statt 0,60 m²/m³", (WURZEL.parents[1] / "SCIENCE.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
