"""Laufmappe im Bericht: Paketstand nach Beleg, Materialgrundlagen, zweite Fassung neben der ersten."""
import hashlib
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from klimacheck_web import bericht, ergebnisse, laufmappe as lm  # noqa: E402
from test_bericht import falsches_feld, falsches_meta, job  # noqa: E402


def paket(ordner: Path, albedo: float, stempel: float | None = None) -> Path:
    ordner.mkdir(parents=True)
    (ordner / "rezept.json").write_text(json.dumps({"titel": "T", "quelle": "envimet", "herkunft_hinweis": "Test"}))
    (ordner / "bericht.json").write_text(json.dumps({"warnungen": ["w1"], "korrekturen": 3}))
    (ordner / "materialien.json").write_text(json.dumps({
        "boden": {"101": {"art": "pavement", "name": "Pflaster", "herkunft": "ENVI-met PROFILE/X", "albedo": albedo,
                          "schichten": [{"art": "pavement", "lambda_h": 1.6, "rho_c": 2.2e6}]}},
        "gebaeude": {"1": {"name": "Wand", "herkunft": "ENVI-met WALL/W", "z0": 0.001,
                           "schichten": [{"material": "M", "dicke": 0.1, "lambda": 1.0, "rho_c": 1e6}]}}}))
    if stempel is not None:
        os.utime(ordner / "materialien.json", (stempel, stempel))
    return ordner


def lauf(wurzel: Path, quelle: Path, bauzeit: float, rezept_sha: str | None = None) -> Path:
    j = job(wurzel / "JOBS", "a", 0.0)
    fj = json.loads((j / "a_fall.json").read_text())
    fj.update(art="paket", quelle=str(quelle), szenario_name="v",
              antrieb_name="heisser_tag")
    (j / "a_fall.json").write_text(json.dumps(fj))
    (j / "a_szenario.json").write_text(json.dumps({"massnahmen": [{"typ": "belag", "material": "pflaster_standard"}]}))
    if rezept_sha:
        (j / "a_rezept.json").write_text(json.dumps({"eingaben": {"paket": str(quelle)},
                                                    "pruefsummen": {str(quelle / "materialien.json"): rezept_sha}}))
    os.utime(j / "a_fall.json", (bauzeit, bauzeit))
    return j


@mock.patch.object(ergebnisse, "feld", falsches_feld)
@mock.patch.object(ergebnisse, "meta", falsches_meta)
class Laufmappe(unittest.TestCase):
    def test_stand_nach_pruefsumme_zeit_und_kopie(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); p = t / "daten" / "projekte" / "s" / "paket"
            alt = paket(p.parent / ".sicherung" / "paket_20261121-092016", 0.3)
            paket(p, 0.25)
            sha_alt = hashlib.sha256((alt / "materialien.json").read_bytes()).hexdigest()
            bau = time.mktime((2026, 11, 14, 10, 50, 0, 0, 0, -1))
            with mock.patch.object(lm, "ORTSZEIT", lm.ZoneInfo("UTC")):
                j = lauf(t, p, time.mktime(time.gmtime(bau)), sha_alt)
                s = lm.paketstand(j, "a", json.loads((j / "a_fall.json").read_text()))
                self.assertEqual((s["ordner"], "Prüfsumme" in s["beleg"]), (alt, True))
                (j / "a_rezept.json").unlink()
                s = lm.paketstand(j, "a", json.loads((j / "a_fall.json").read_text()))
                self.assertEqual(s["ordner"], alt)                       # erste Sicherung nach der Bauzeit
                self.assertIn("kein Prüfsummenbeleg", s["beleg"])
            (j / "a_paketstand").mkdir(); (j / "a_paketstand" / "materialien.json").write_text("{}")
            self.assertEqual(lm.paketstand(j, "a", {})["ordner"], j / "a_paketstand")

    def test_reihenquelle_im_archiv_des_schnitts_0_2(self):
        """Nachauftrag S1: Quellreihen unter archiv/reihen-0.1 (DECISIONS W4) werden gefunden, .sicherung nicht."""
        from klimacheck_web import sprachmodul
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "daten"
            kennung = "projekte/s/klima/x_hitze/x_hitze_protokoll.json"
            q = d / lm.ARCHIV_0_2 / kennung
            q.parent.mkdir(parents=True); q.write_text("{}"); (q.parent / "HERKUNFT.md").write_text("Herkunft X")
            s = d / "projekte" / "s" / "klima" / ".sicherung" / "x_hitze" / "x_hitze_protokoll.json"
            s.parent.mkdir(parents=True); s.write_text("{}")                      # Sicherung zählt nicht
            self.assertEqual(lm.reihenquelle(d, kennung, "reihe_x_hitze"), (q, "archived_0_2"))
            self.assertEqual(lm.reihenquelle(d, None, "reihe_x_hitze"), (q, "archived_0_2"))
            aktiv = d / kennung                                                   # aktive Reihe hat Vorrang
            aktiv.parent.mkdir(parents=True); aktiv.write_text("{}")
            self.assertEqual(lm.reihenquelle(d, kennung, "reihe_x_hitze"), (aktiv, "web_profile"))
            self.assertEqual(lm.reihenquelle(d, None, "reihe_x_hitze"), (aktiv, "series_name"))
            aktiv.unlink()
            j = Path(t) / "job"; j.mkdir()
            (j / "a_webprofil.json").write_text(json.dumps({"einstellungen": {"antrieb_reihe": kennung}}))
            h = lm._wetter_html(j, "a", {"antrieb_name": "reihe_x_hitze", "antrieb_reihe": {"datei": "a_antrieb_reihe.json"}}, d)
            self.assertIn("archiviert mit dem Schnitt 0.2 (DECISIONS W4)", h)
            self.assertIn("Herkunft X", h)
        self.assertIn("archived with the 0.2 cut (DECISIONS W4)",
                      sprachmodul.text("report.sheet.origin_basis.archived_0_2", {}, "en"))

    def test_bericht_mit_mappe_und_zweite_fassung(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); p = paket(t / "daten" / "projekte" / "s" / "paket", 0.25)
            j = lauf(t, p, time.time(), hashlib.sha256((p / "materialien.json").read_bytes()).hexdigest())
            bericht.bericht(j, "a")
            h = (j / "a_bericht.html").read_text()
            for s in ("Eingaben und Herkunft", "Materialgrundlagen", "Pflaster", "Warnungen beim Paketbau (1)",
                      "Katalogmaterialien der Maßnahmen", "pflaster_standard", "Ausgaben", "Prüfsumme aus dem Fallrezept stimmt"):
                self.assertIn(s, h)
            # Paket ohne KAM_: weder ENVI-met noch alte Kennung, auch nicht der Weg „envimet“ (creu 26.12.2026)
            self.assertNotRegex(h, r"ENVI-met|envimet|WALL/")
            self.assertLess(h.index('id="kennzahlen"'), h.index('id="ausgaben"'))
            v1 = (j / "a_bericht.html").read_bytes()
            r = bericht.zweite_fassung(j, "a", t / "daten")
            self.assertEqual(r["status"], "geschrieben")
            self.assertEqual((j / "a_bericht.html").read_bytes(), v1)
            self.assertIn("Zweite Fassung", (j / "a_bericht_v2.html").read_text())
            self.assertNotIn("a_bericht_v2.html", bericht.pruefsummen(j, "a"))
            self.assertEqual(bericht.zweite_fassung(j, "a")["status"], "schon vorhanden")
