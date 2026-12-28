"""C1 und C4 (creu 28.12.2026): Paketänderungen mit Plan, Freigabe und gemeinsamem Ersetzen; bei einem Fehler bleibt
der alte Stand."""
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "scripts"), str(REPO / "core")]
import paket_ersetzen  # noqa: E402
import stammzellen_oeffnen as c1  # noqa: E402
from klimacheck_core import materialprofile as mp, palm_baum  # noqa: E402
from klimacheck_core.standort import (Standort, belag_klasse, erfassungsbefunde, lade_katalog,  # noqa: E402
                                      lade_paket, schreibe_paket)
from klimacheck_core.szenario import anwenden  # noqa: E402

K = lade_katalog()
MIT_CSD = (palm_baum.PALM_CSD / "palm_csd" / "vegetation.py").exists()
BODEN = {
    "105": {"art": "vegetation", "name": "offener Lehm", "vegetation_type": 1, "soil_type": 2},
    "107": {"art": "pavement", "name": "Asphalt", "pavement_type": 2, "soil_type": 2},
    "111": {"art": "pavement", "name": "durchlässiges Parkplatzpflaster", "pavement_type": 5, "soil_type": 2,
            "albedo": 0.25, "emissivity": 0.93, "herkunft": "Test wie palm_liebig_v2",
            # Aufbau wie palm_liebig_v2 (sieben Belagschichten, eine Bodenschicht)
            "schichten": [{"art": "pavement", "lambda_h": 2.19, "rho_c": 2250000.0}] * 7 + [
                {"art": "soil", "alpha_vangenuchten": 3.14, "n_vangenuchten": 1.28, "l_vangenuchten": -2.342,
                 "hydraulic_conductivity": 1.16e-06, "saturation_moisture": 0.439, "residual_moisture": 0.01,
                 "field_capacity": 0.347, "wilting_point": 0.151}]},
}


def baum(x, y):
    return {"gattung": "Default", "x": x, "y": y, "hoehe": 6.0, "kronendurchmesser": 4.0, "herkunft": "test"}


def paket(wurzel: Path, projekt: str) -> Path:
    """Künstliches Paket wie palm_steinmuehle_ist (C1) bzw. palm_liebig_v2 (C4), Altbestand mit Verstößen."""
    ny, nx = 12, 14
    geb = np.zeros((ny, nx)); geb[0:3, 0:4] = 8.0
    bc = np.full((ny, nx), 105); bc[geb > 0] = 0
    bc[6:9, 6:9] = 107; bc[3, 11] = 111
    s = Standort(projekt, 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, bc, np.full((ny, nx), 2),
                 materialien={"boden": json.loads(json.dumps(BODEN))},
                 pflanzen=[baum(1006.5, 2004.5), baum(1007.5, 2003.5), baum(1002.5, 2001.5), baum(1011.5, 2008.5)])
    ziel = wurzel / "projekte" / projekt / "paket"
    with patch("klimacheck_core.standort.erfassung_pruefen", return_value=[]):   # Altbestand vor 28.12.2026
        schreibe_paket(s, ziel)
    return ziel


def stumm(f, *a):
    with redirect_stdout(io.StringIO()) as out:
        rc = f(*a)
    return rc, out.getvalue()


def zweiter_scheitert():
    """os.replace, das beim zweiten Ersetzen scheitert (die erste Datei ist dann schon neu)."""
    import os
    echt, aufrufe = os.replace, []

    def ersetzen(a, b):
        aufrufe.append(b)
        if len(aufrufe) == 2:
            raise OSError("erzwungen")
        return echt(a, b)
    return ersetzen


def bytes_aller(ordner: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted(ordner.iterdir()) if p.is_file()}


class StammzellenOeffnen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.wurzel = Path(t.name)
        self.paket = paket(self.wurzel, c1.PROJEKT)

    def test_ausfuehrung_nur_geplante_zellen_mit_vermerk(self):
        vorher = lade_paket(self.paket).boden_code.copy()
        rc, out = stumm(c1.main, ["--daten", str(self.wurzel)])
        self.assertEqual(rc, 0)
        p = c1.plan(self.paket, 105, K)
        self.assertEqual(len(p["zellen"]), 3)            # zwei auf Asphalt, einer auf Material 111 (dicht)
        rc, out = stumm(c1.main, ["--daten", str(self.wurzel), "--ausfuehren", "--freigabe", p["sha256"]])
        self.assertEqual(rc, 0, out)
        nachher = lade_paket(self.paket).boden_code
        geaendert = {tuple(int(i) for i in z) for z in np.argwhere(nachher != vorher)}
        self.assertEqual(geaendert, {(z["zeile"], z["spalte"]) for z in p["zellen"]})
        self.assertTrue(all(int(nachher[z]) == 105 for z in geaendert))
        vermerk = json.loads((self.paket / "paket.json").read_text(encoding="utf-8"))["quellen"][-1]
        self.assertIn(p["sha256"], vermerk["quelle"])
        self.assertIn("3 Bäumen", vermerk["inhalt"])
        self.assertEqual(erfassungsbefunde(lade_paket(self.paket), K)[0], [])
        self.assertEqual([n.name for n in self.paket.iterdir() if n.name.startswith(".")], [])
        sicherung = next((self.wurzel / ".sicherung").iterdir())
        self.assertEqual(sorted(n.name for n in sicherung.iterdir()), ["boden_code.tif", "paket.json", "plan.json"])

    def test_erzwungener_fehler_laesst_alten_stand(self):
        alt = bytes_aller(self.paket)
        p = c1.plan(self.paket, 105, K)
        with patch.object(paket_ersetzen.os, "replace", side_effect=zweiter_scheitert()), self.assertRaises(OSError):
            stumm(c1.main, ["--daten", str(self.wurzel), "--ausfuehren", "--freigabe", p["sha256"]])
        self.assertEqual(bytes_aller(self.paket), alt)                      # boden_code.tif wieder alt
        self.assertEqual([n.name for n in self.paket.iterdir() if n.name.startswith(".")], [])

    def test_falsche_freigabe_aendert_nichts(self):
        alt = bytes_aller(self.paket)
        rc, _ = stumm(c1.main, ["--daten", str(self.wurzel), "--ausfuehren", "--freigabe", "0" * 64])
        self.assertEqual((rc, bytes_aller(self.paket)), (2, alt))
        self.assertFalse((self.wurzel / ".sicherung").exists())


class MerkmalStammzelle(unittest.TestCase):
    def setUp(self):
        import stammzelle_merkmal_setzen as c4
        self.c4 = c4
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.wurzel = Path(t.name)
        self.paket = paket(self.wurzel, c4.PROJEKT)
        s = lade_paket(self.paket)                                       # nur der Baum auf dem Parkplatzpflaster
        s.pflanzen = [baum(1011.5, 2008.5)]
        with patch("klimacheck_core.standort.erfassung_pruefen", return_value=[]):
            schreibe_paket(s, self.paket)

    def test_plan_ausfuehrung_und_treiber(self):
        p = self.c4.plan(self.paket, K)
        self.assertEqual((p["klasse_vorher"], p["verstoesse_vorher"], p["verstoesse_nachher"]), ("dicht", 1, 0))
        vor = lade_paket(self.paket)
        rc, out = stumm(self.c4.main, ["--daten", str(self.wurzel), "--ausfuehren", "--freigabe", p["sha256"]])
        self.assertEqual(rc, 0, out)
        nach = lade_paket(self.paket)
        self.assertEqual(nach.materialien["boden"]["111"]["stammzelle"], "offen")
        self.assertEqual(belag_klasse(nach, K, 111), "offen")
        self.assertEqual(erfassungsbefunde(nach, K)[0], [])
        vermerk = json.loads((self.paket / "paket.json").read_text(encoding="utf-8"))["quellen"][-1]
        self.assertIn(p["sha256"], vermerk["quelle"])
        mat = (self.paket / "materialien.json").read_text(encoding="utf-8")
        self.assertEqual(mat, json.dumps(nach.materialien, ensure_ascii=False, indent=1))   # Format erhalten
        if MIT_CSD:
            from klimacheck_core.palm_treiber import pids_felder
            def summe(s):
                f = pids_felder(s, K, streng=False)["felder"]
                return {k: hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
                        for k, v in f.items() if hasattr(v, "shape")}
            self.assertEqual(summe(vor), summe(nach))
        self.assertEqual(self.c4.plan(self.paket, K)["stammzelle_alt"], "offen")    # zweiter Plan: nichts zu tun

    def test_erzwungener_fehler_laesst_alten_stand(self):
        alt = bytes_aller(self.paket)
        p = self.c4.plan(self.paket, K)
        with patch.object(paket_ersetzen.os, "replace", side_effect=zweiter_scheitert()), self.assertRaises(OSError):
            stumm(self.c4.main, ["--daten", str(self.wurzel), "--ausfuehren", "--freigabe", p["sha256"]])
        self.assertEqual(bytes_aller(self.paket), alt)

    def test_merkmal_bleibt_erhalten(self):
        s = lade_paket(self.paket)
        s.materialien["boden"]["111"]["stammzelle"] = "offen"
        with tempfile.TemporaryDirectory() as t:                          # Schreiben und Laden
            schreibe_paket(s, Path(t) / "p")
            self.assertEqual(lade_paket(Path(t) / "p").materialien["boden"]["111"]["stammzelle"], "offen")
        # Materialeditor: Paketmaterial -> Editoreintrag -> Paketdefinition (paket_zusatz)
        ident = "paket:x:boden:111:oberflaeche"
        r = mp.paket_eintrag(ident, "boden", s.materialien["boden"]["111"], "oberflaeche")
        stand = {"wurzel": ident, "eintraege": {ident: r}}
        stand["sha256"] = mp.sha256(stand)
        bereich, definition = mp.paketdefinition(stand)
        self.assertEqual((bereich, definition["stammzelle"]), ("boden", "offen"))
        # Szenario: Belag mit dem Paketmaterial, danach ein neuer Baum darauf
        neu, _ = anwenden(s, [{"typ": "belag", "material": "paket:111", "kreis": [1009.5, 2009.5, 0.6]},
                              {"typ": "palm_baum", "gattung": "Default", "x": 1009.5, "y": 2009.5}], K)
        self.assertEqual(neu.materialien["boden"]["111"]["stammzelle"], "offen")
        self.assertEqual(erfassungsbefunde(neu, K)[0], [])


if __name__ == "__main__":
    unittest.main()
