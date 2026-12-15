"""Tests für scripts/pakete_palm_bodenaufbauten.py gegen ein künstliches palm_liebig_ist (keine Betriebsdaten)."""
from __future__ import annotations

from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

import numpy as np

REPO = Path(__file__).resolve().parents[2]
for p in ("core", "scripts", "web"):
    if str(REPO / p) not in sys.path:
        sys.path.insert(0, str(REPO / p))

import pakete_palm_bodenaufbauten as umbau  # noqa: E402
from klimacheck_core import materialbestand as mb  # noqa: E402
from klimacheck_core import palm_treiber as pt  # noqa: E402
from klimacheck_core.domain import h_max  # noqa: E402
from klimacheck_core.standort import Standort, lade_katalog, lade_paket, schreibe_paket  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402

BODEN_LEHM = {"art": "soil", "alpha_vangenuchten": 1.0, "n_vangenuchten": 1.2, "hydraulic_conductivity": 1e-6,
              "saturation_moisture": 0.4, "residual_moisture": 0.01, "field_capacity": 0.3, "wilting_point": 0.1}
ALT_BODEN = {
    "101": {"art": "vegetation", "name": "Lehmboden", "herkunft": "ENVI-met PROFILE/–", "vegetation_type": 1,
            "soil_type": 2, "emissivity": 0.94, "schichten": [BODEN_LEHM] * 8},
    "104": {"art": "pavement", "name": "Asphaltstraße",
            "herkunft": "ENVI-met PROFILE/– · Liebig-Freigabe 09.12.2026 A1, B1, B5, natürlicher PALM-Boden Typ 2",
            "pavement_type": 1, "soil_type": 2, "albedo": 0.13, "emissivity": 0.95,
            "schichten": [{"art": "pavement", "lambda_h": 0.82, "rho_c": 1940000.0}] * 6 + [BODEN_LEHM] * 2},
    "110": {"art": "vegetation", "name": "heller loser Schotter/Kies",
            "herkunft": "ENVI-met PROFILE/– · Liebig-Freigabe 09.12.2026 A10", "vegetation_type": 1,
            "soil_type": 2, "albedo": 0.50, "emissivity": 0.92, "schichten": [BODEN_LEHM] * 8},
    "122": {"art": "pavement", "name": "Granitfahrbahn grau-rot-bunt", "massnahmen_name": "granit_fahrbahn",
            "herkunft": "KlimaCheck-Katalog (granit_fahrbahn) · Liebig-Freigabe 09.12.2026 A3, B3, B5, natürlicher PALM-Boden Typ 2",
            "pavement_type": 5, "soil_type": 2, "albedo": 0.28,
            "schichten": [{"art": "pavement", "lambda_h": 2.8, "rho_c": 2600000.0}] * 6 + [BODEN_LEHM] * 2},
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def kuenstlicher_nachweis(szene, ordner, referenz, katalog):
    ordner.mkdir(parents=True, exist_ok=True)
    codes = json.dumps(szene.boden_code.tolist()).encode()
    (ordner / "ist_static").write_bytes(b"static " + codes + json.dumps(szene.materialien["boden"]).encode())
    (ordner / "ist_domain.nc").write_bytes(b"domain " + codes)
    np.save(ordner / "ist_kern.npy", np.ones(szene.form, bool))
    return {"domain_sha256": sha(ordner / "ist_domain.nc"), "static_sha256": sha(ordner / "ist_static"),
            "baeume": 0, "zellen": referenz["puffer_zellen"]}


class PaketePalmBodenaufbauten(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.wurzel = Path(t.name)
        self.daten = self.wurzel / "daten"
        self.p = self.daten / "projekte" / umbau.PROJEKT
        s = Standort(name="Palm_Liebig IST", breite=50.8, laenge=8.77, epsg=25832, x0=483400.0, y0=5628100.0,
                     zelle=1.0, gebaeude_hoehe=np.zeros((2, 2)), boden_code=np.array([[101, 104], [110, 122]], np.int32),
                     herkunft=np.full((2, 2), 2, np.uint8), katalog_version=lade_katalog()["katalog_version"],
                     materialien={"boden": json.loads(json.dumps(ALT_BODEN)), "gebaeude": {}})
        schreibe_paket(s, self.p / "paket", {"erstellt": "2026-12-13T23:16:00+00:00"}, [{"inhalt": "alt", "quelle": "x"}])
        (self.p / "varianten").mkdir()
        ganz = [[483399.5, 5628097.5], [483402.5, 5628097.5], [483402.5, 5628102.5], [483399.5, 5628102.5], [483399.5, 5628097.5]]
        self.schreibe("varianten/ist_basalt_neu.json", {"name": "ist_basalt_neu", "basis": umbau.PROJEKT, "kopie_von": "ist",
                      "massnahmen": [{"typ": "belag", "material": "paket:104", "polygon": ganz}]})
        self.schreibe("varianten/v1.json", {"name": "v1", "basis": umbau.PROJEKT, "kopie_von": "ist", "massnahmen": []})
        self.schreibe("eingaben/referenzgitter.json", {"h_max_m": h_max([lade_paket(self.p / "paket")]),
                                                       "puffer_zellen": [4, 4, 2], "zellen": [2, 2, 10]})
        self.schreibe("paketpruefung.json", {"projekt": umbau.PROJEKT, "pflanzen": 0, "domain_sha256": "a" * 64,
                                             "static_sha256": "b" * 64, "befunde": []})
        (self.p / "HERKUNFT.md").write_text("# Herkunft\n\nalter Stand\n", encoding="utf-8")
        (self.p / "nachweis").mkdir()
        for n in ("ist_static", "ist_domain.nc", "ist_kern.npy"):
            (self.p / "nachweis" / n).write_bytes(b"alt " + n.encode())
        rels = sorted(str(f.relative_to(self.p)) for f in self.p.rglob("*") if f.is_file() and "varianten" not in f.parts)
        (self.p / "MANIFEST.sha256").write_text("".join(f"{sha(self.p / r)}  {r}\n" for r in rels), encoding="utf-8")
        d = za.leer()
        d["szenarioeigentum"][f"{umbau.PROJEKT}/ist_basalt_neu"] = {"ersteller": "x", "archiviert": False}
        self.zugang = self.wurzel / "konfig/benutzer_profile.json"
        self.zugang.parent.mkdir()
        self.zugang.write_text(json.dumps(d), encoding="utf-8")

    def schreibe(self, rel, daten):
        (self.p / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.p / rel).write_text(json.dumps(daten), encoding="utf-8")

    def stand(self):
        return {str(f.relative_to(self.daten)): sha(f) for f in self.daten.rglob("*") if f.is_file()}

    def planen(self, arbeit="arbeit"):
        with redirect_stdout(io.StringIO()):
            return umbau.planen(self.daten, self.wurzel / arbeit, "ist_basalt_neu", lade_katalog(), kuenstlicher_nachweis)

    def test_trockenlauf_aendert_nichts_und_plant_umstellung(self):
        vorher = self.stand()
        e = self.planen()
        self.assertEqual(self.stand(), vorher)
        codes = {c["code"]: c for c in e["protokoll"]["codes"]}
        self.assertEqual(codes["104"]["neu"]["pavement_type"], 2)
        self.assertEqual((codes["104"]["alt"]["albedo"], codes["104"]["neu"]["albedo"]), (0.13, 0.08))
        self.assertEqual(codes["104"]["neu"]["albedo"], mb.wert("palm:pavement_pars:2", "albedo"))
        self.assertEqual((codes["110"]["neu"]["art"], codes["110"]["neu"]["pavement_type"], codes["110"]["neu"]["albedo"]),
                         ("pavement", 9, 0.50))
        self.assertEqual(codes["122"]["neu"]["albedo"], 0.28)
        ein = e["protokoll"]["einarbeitung"]
        self.assertEqual((ein["zellen_geaendert"], ein["codewechsel"]), (3, {"101->104": 1, "110->104": 1, "122->104": 1}))
        self.assertIn("paket/materialien.json", e["plan"]["neu_sha256"])
        self.assertIn("nachweis/ist_static", e["plan"]["neu_sha256"])
        # zweiter Trockenlauf ergibt dieselbe Freigabe
        self.assertEqual(self.planen("arbeit2")["freigabe"], e["freigabe"])

    def test_ausfuehren_sichert_uebernimmt_und_archiviert(self):
        e = self.planen()
        vorher = self.stand()
        with self.assertRaises(SystemExit):
            umbau.ausfuehren(self.daten, self.wurzel / "arbeit", "0" * 64, self.zugang)
        self.assertEqual(self.stand(), vorher)

        umbau.ausfuehren(self.daten, self.wurzel / "arbeit", e["freigabe"], self.zugang)
        umbau.manifest_lesen(self.p)                         # Manifest stimmt
        s = lade_paket(self.p / "paket")
        self.assertEqual(s.boden_code.tolist(), [[104, 104], [104, 104]])
        b104 = s.materialien["boden"]["104"]
        self.assertEqual((b104["pavement_type"], b104["albedo"]), (2, 0.08))
        self.assertEqual(b104["schichten"][0]["lambda_h"], mb.wert("palm:belagstoff:2:0", "waermeleitfaehigkeit"))
        self.assertEqual(b104["schichten"][7]["alpha_vangenuchten"], mb.wert("palm:soil_pars:2", "vg_alpha"))
        self.assertNotIn("vegetation_type", s.materialien["boden"]["110"])
        self.assertIn("pavement_subsurface_pars", pt.pids_felder(s, lade_katalog())["felder"])
        self.assertEqual(json.loads((self.p / "paket/paket.json").read_text())["erstellt"], "2026-12-13T23:16:00+00:00")
        pp = json.loads((self.p / "paketpruefung.json").read_text())
        self.assertEqual(pp["static_sha256"], sha(self.p / "nachweis/ist_static"))
        self.assertIn("Nachführung Bodenaufbauten", (self.p / "HERKUNFT.md").read_text())
        self.assertTrue((self.p / "nachweis/bodenaufbauten.json").is_file())
        self.assertEqual((self.p / "varianten/v1.json").read_text(), json.dumps({"name": "v1", "basis": umbau.PROJEKT,
                                                                                 "kopie_von": "ist", "massnahmen": []}))
        z = json.loads(self.zugang.read_text())
        self.assertTrue(z["szenarioeigentum"][f"{umbau.PROJEKT}/ist_basalt_neu"]["archiviert"])
        self.assertTrue(list((self.zugang.parent / "sicherungen").iterdir()))
        archiv = next((self.daten / ".sicherung").glob("palm-bodenaufbauten-*/vorher.tar.gz"))
        with tarfile.open(archiv) as tar:
            namen = tar.getnames()
            alt = tar.extractfile(f"projekte/{umbau.PROJEKT}/paket/materialien.json").read()
        self.assertIn(f"projekte/{umbau.PROJEKT}/MANIFEST.sha256", namen)
        self.assertEqual(sha_bytes(alt), vorher[f"projekte/{umbau.PROJEKT}/paket/materialien.json"])

        # Zweite Ausführung desselben Plans bricht ab
        with self.assertRaises(SystemExit):
            umbau.ausfuehren(self.daten, self.wurzel / "arbeit", e["freigabe"], self.zugang)

    def test_abweichendes_manifest_bricht_ab(self):
        (self.p / "varianten/v1.json").write_text("{}", encoding="utf-8")   # nicht im Manifest: kein Abbruch
        (self.p / "HERKUNFT.md").write_text("geändert\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            self.planen()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


if __name__ == "__main__":
    unittest.main()
