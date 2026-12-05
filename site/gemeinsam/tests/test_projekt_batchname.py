"""Batchnamen aus projekt.py faelle: höchstens 32 Zeichen (klimacheck_web.batch.NAME), eindeutig je Auswahl
und Durchgang, Präfix <batch>_ bleibt (batch_faelle findet die Batches darüber)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "web"))
import projekt  # noqa: E402


class Batchname(unittest.TestCase):
    def test_kurz_bleibt(self):
        self.assertEqual(projekt.batchname({"batch": "steinmuehle_a"}, "messung_20260627"), "steinmuehle_a_messung_20260627")

    def test_lang_gekuerzt_eindeutig(self):
        import re
        r = {"batch": "opendata_steinmuehle_a"}
        namen = {projekt.batchname(r, t, n) for t in ("ist_heiss37_r180_les_standard", "dc_alle_heiss37_r180_les_standard",
                                                      "heiss37_r180_oberflaeche_standard") for n in (1, 2)}
        self.assertEqual(len(namen), 6)
        for n in namen:
            self.assertRegex(n, r"^[a-z0-9_]{1,32}$")
            self.assertTrue(n.startswith("opendata_steinmuehle_a_"))
        self.assertTrue(re.match(r"^[a-z0-9_]{1,32}$", projekt.batchname(r, "", 1)))

    def test_projekt_neu_nutzt_denselben_namen(self):
        """site/projekt_neu.sh muss den Batch über projekt.batchname bilden, sonst löscht und erwartet es bei
        langen Auswahlnamen einen anderen Ordner (Prüfbericht 14.11.2026, E8)."""
        skript = (Path(__file__).resolve().parents[2] / "projekt_neu.sh").read_text(encoding="utf-8")
        self.assertIn("projekt.batchname(r,", skript)
        for option in ("--szenario", "--klima", "--rechnung"):
            self.assertIn(option, skript)


if __name__ == "__main__":
    unittest.main()
