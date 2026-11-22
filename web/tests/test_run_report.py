"""Synthetic PALM output with independently known cells, times and source hashes."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from netCDF4 import Dataset
from pydantic import ValidationError

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))
from klimacheck_web import report_data, run_report, sprachmodul
from klimacheck_core import fallrezept


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class SingleRunReport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.job = self.root / "jobs" / "demo"
        (self.job / "OUTPUT").mkdir(parents=True)
        self.output = self.root / "reports"
        self.build_record = self.job / "demo_fall.json"
        self.nc_path = self.job / "OUTPUT/demo_xy.000.nc"

    def prepare(self, *, mode="les", units="seconds since 2026-06-27 16:00:00 +00",
                with_time=True, local_reference=18):
        self.build_record.write_text(json.dumps({
            "fall": "demo", "modus": mode, "origin_utc": "2026-06-27 07:00:00",
            "zeit_null_ortszeit": local_reference, "szenario_name": "ist", "antrieb_name": "heiss37_still",
        }))
        np.save(self.job / "demo_kern.npy", np.array([[True, True], [True, False]]))
        with Dataset(self.nc_path, "w") as nc:
            for name, size in (("time", 2), ("z", 1), ("y", 2), ("x", 2)):
                nc.createDimension(name, size)
            if with_time:
                time = nc.createVariable("time", "f8", ("time",))
                time[:] = [-1800, 0]
                time.units = units
            field = nc.createVariable("tsurf*_xy", "f8", ("time", "z", "y", "x"), fill_value=-9999)
            field.units = "K"
            field[:, 0] = [[[290, -9999], [294, 500]], [[300, 304], [308, 500]]]

    def read_report(self, target):
        return report_data.RunReport.model_validate_json((target / f"{target.name}.json").read_bytes())

    def test_bundle_round_trip_and_sources(self):
        self.prepare(mode="oberflaeche")
        before = {path: checksum(path) for path in self.job.rglob("*") if path.is_file()}
        published = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(published)
        last = report.metrics.quantities.tsurf.times[-1]
        self.assertEqual(report.run.case.forcing_name, "hot37_calm")
        self.assertEqual(report.run.case_recipe_reason, "recipe_missing")
        self.assertEqual(last.time.time_s, 0.0)
        self.assertEqual(last.time.timestamp_utc.isoformat(), "2026-06-27T16:00:00+00:00")
        self.assertEqual(last.time.local_time_h, 18)
        self.assertEqual(report.run.case.origin_utc.hour, 7)
        self.assertEqual(last.statistics.cell_count, 3)
        self.assertAlmostEqual(last.statistics.mean, 30.85)
        self.assertAlmostEqual(last.statistics.p5, 27.25)
        self.assertEqual(report.metrics.quantities.tsurf.times[0].statistics.cell_count, 2)
        self.assertEqual(report.metrics.quantities.tsurf.output.sha256, before[self.nc_path])
        self.assertEqual(before, {path: checksum(path) for path in self.job.rglob("*") if path.is_file()})
        for line in (published / f"{published.name}.sha256").read_text().splitlines():
            digest, name = line.split("  ")
            self.assertEqual(digest, checksum(published / name))
        for language, value in (("de", "30,85"), ("en", "30.85")):
            html = (published / f"{published.name}.{language}.html").read_text()
            self.assertIn(f'<html lang="{language}">', html)
            self.assertIn("<td>" + value + "</td>", html)
            self.assertIn(before[self.nc_path], html)
            self.assertIn(sprachmodul.laden(language)["report.limitation.surface_mode_relative_only"], html)
        with self.assertRaises(FileExistsError):
            run_report.create_report(self.job, "demo", self.output)
        with self.assertRaisesRegex(ValueError, "outside the source"):
            run_report.create_report(self.job, "demo", self.job / "reports")

    def test_model_time_zero_without_readable_absolute_reference(self):
        self.prepare(units="seconds since invalid", local_reference=None)
        target = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(target)
        last = report.metrics.quantities.tsurf.times[-1].time
        self.assertEqual(last.time_s, 0.0)
        self.assertIsNone(last.timestamp_utc)
        self.assertEqual(last.missing["timestamp_utc"], "time_reference_unreadable")
        self.assertIsNone(last.local_time_h)
        for language in run_report.LANGUAGES:
            html = (target / f"{target.name}.{language}.html").read_text()
            self.assertNotIn(sprachmodul.laden(language)["report.limitation.surface_mode_relative_only"], html)

    def test_missing_axis_and_missing_offset(self):
        self.prepare(with_time=False)
        target = run_report.create_report(self.job, "demo", self.output)
        time = self.read_report(target).metrics.quantities.tsurf.times[0].time
        self.assertIsNone(time.time_s)
        self.assertEqual(time.missing["time_s"], "time_axis_missing")
        self.prepare(units="seconds since 2026-06-27 16:00:00")
        target = run_report.create_report(self.job, "demo", self.output, report_version=2)
        time = self.read_report(target).metrics.quantities.tsurf.times[-1].time
        self.assertEqual(time.time_s, 0)
        self.assertIsNone(time.timestamp_utc)

    def test_recipe_structure_and_expected_hash(self):
        self.prepare(mode="oberflaeche")
        static = self.root / "static.nc"
        static.write_bytes(b"synthetic")
        forcing = self.root / "forcing.json"
        forcing.write_text("{}")
        recipe = fallrezept.vorbereiten(
            fall="demo", jobs=self.job.parent, eingaben={"quelle": str(static), "antrieb": str(forcing)},
            werte={"modus": "oberflaeche", "utc_versatz": 2},
        )
        path = fallrezept.speichern(recipe)
        build = json.loads(self.build_record.read_text())
        build["fallrezept"] = {"sha256": checksum(path)}
        self.build_record.write_text(json.dumps(build))
        target = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(target)
        self.assertEqual(report.run.case_recipe.version, 1)
        self.assertEqual(report.run.case_recipe.source.sha256, checksum(path))
        self.assertEqual(report.metrics.quantities.tsurf.times[-1].time.local_time_h, 18)
        path.write_text(path.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            run_report.create_report(self.job, "demo", self.output, report_version=2)

    def test_catalog_gaps_prevent_publication(self):
        self.prepare()
        en = sprachmodul.laden("en").copy()
        en.pop("quantity.tsurf.title")
        de = sprachmodul.laden("de")
        with patch.object(sprachmodul, "laden", side_effect={"de": de, "en": en}.__getitem__):
            with self.assertRaisesRegex(ValueError, "en/quantity.tsurf.title"):
                run_report.create_report(self.job, "demo", self.output)
        self.assertFalse(self.output.exists())

    def test_schema_is_current_and_requires_version(self):
        schema = WEB.parent / "spec/run-report.schema.json"
        self.assertEqual(json.loads(schema.read_text()), report_data.RunReport.model_json_schema())
        self.prepare()
        target = run_report.create_report(self.job, "demo", self.output)
        data = json.loads((target / f"{target.name}.json").read_text())
        data.pop("schema_version")
        with self.assertRaises(ValidationError):
            report_data.RunReport.model_validate_json(json.dumps(data))

    def test_source_change_prevents_publication(self):
        self.prepare()
        render = run_report.render

        def change_after_reading(report, language):
            if language == "de":
                self.build_record.write_text(self.build_record.read_text() + "\n")
            return render(report, language)

        with patch.object(run_report, "render", side_effect=change_after_reading):
            with self.assertRaisesRegex(ValueError, "Source changed"):
                run_report.create_report(self.job, "demo", self.output)
        self.assertEqual(list(self.output.iterdir()), [])
