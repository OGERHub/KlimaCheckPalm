"""Projektgrenze für Fälle ohne fall.json: Web-Batch (webprofil) und Kommandozeilen-Batch (nur Fallrezept)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import profile  # noqa: E402


class FallPruefen(unittest.TestCase):
    def test_zuordnung_aus_fall_webprofil_oder_rezept(self):
        with tempfile.TemporaryDirectory() as t:
            jobs = Path(t)
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs), _fall=lambda f: f)
            p = {"unterricht": {"projekte": ["liebig"]}}
            for fall, name, inhalt in (("a", "fall", {"standort_id": "liebig"}),
                                       ("b", "webprofil", {"standort_id": "liebig"}),
                                       ("c", "rezept", {"projekt": {"kennung": "liebig"}}),
                                       ("d", "rezept", {"projekt": {"kennung": "fremd"}})):
                (jobs / fall).mkdir()
                (jobs / fall / f"{fall}_{name}.json").write_text(json.dumps(inhalt))
            for fall in ("a", "b", "c"):
                profile.fall_pruefen(sp, p, fall)
            with self.assertRaises(profile.Verboten):
                profile.fall_pruefen(sp, p, "d")
            (jobs / "e").mkdir()
            with self.assertRaises(profile.Verboten):
                profile.fall_pruefen(sp, p, "e")
