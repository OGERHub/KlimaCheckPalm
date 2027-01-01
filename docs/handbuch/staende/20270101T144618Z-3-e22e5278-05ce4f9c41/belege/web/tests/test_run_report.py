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

    def add_xy_diagnostic(self, name, values, *, unit="degree_"):
        with Dataset(self.nc_path, "r+") as nc:
            diagnostic = nc.createVariable(name, "f8", ("time", "z", "y", "x"))
            diagnostic.units = unit
            diagnostic[:, 0] = values

    def add_averaged_air(self, *, duration=None, bounds=None):
        path = self.job / "OUTPUT/demo_av_xy.000.nc"
        with Dataset(path, "w") as nc:
            for name, size in (("time", 2), ("z", 1), ("y", 2), ("x", 2)):
                nc.createDimension(name, size)
            time = nc.createVariable("time", "f8", ("time",))
            time.units = "seconds since 2026-06-27 16:00:00 +00"
            time[:] = [600, 1200]
            if duration is not None:
                nc.time_avg = duration
            if bounds is not None:
                nc.createDimension("bound", 2)
                time.bounds = "time_bounds"
                nc.createVariable("time_bounds", "f8", ("time", "bound"))[:] = bounds
            air = nc.createVariable("ta_2m*_xy", "f8", ("time", "z", "y", "x"))
            air.units = "degC"
            air[:, 0] = [[[10, 12], [14, 99]], [[16, 18], [20, 99]]]
        return path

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

    def test_publication_prefers_latest_complete_bundle_and_verifies_it(self):
        self.prepare()
        first = run_report.create_report(self.job, "demo", self.output)
        current = run_report.create_report(self.job, "demo", self.output, report_version=10)
        incomplete = self.output / f"demo_report_v{report_data.SCHEMA_VERSION}_r11"
        incomplete.mkdir()
        (incomplete / f"{incomplete.name}.de.html").write_text("partial")
        self.assertEqual(run_report.published_report(self.output, "demo"), current)
        self.assertIsNone(run_report.published_report(self.output, "other"))
        self.assertEqual(run_report.verify_report_files(first)["json"].parent, first)
        en = run_report.verify_report_files(current)["en.html"]
        en.write_bytes(en.read_bytes() + b"changed")
        with self.assertRaisesRegex(ValueError, "Prüfsummen"):
            run_report.verify_report_files(current)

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
        de = sprachmodul.laden("de")
        for key in ("quantity.tsurf.title", "report.column.averaging", "report.sheet.materials"):
            en = sprachmodul.laden("en").copy()
            en.pop(key)
            with self.subTest(key=key), patch.object(sprachmodul, "laden", side_effect={"de": de, "en": en}.__getitem__):
                with self.assertRaisesRegex(ValueError, "en/" + key):
                    run_report.create_report(self.job, "demo", self.output)
        self.assertFalse(self.output.exists())

    def test_plant_canopy_limitations(self):
        """ADR 0006: fixed soil moisture of crown transpiration and omitted pcm_* outputs appear as limitations."""
        self.prepare()
        record = json.loads(self.build_record.read_text())
        record.update(pcm_aktiv=True, transpiration=True)
        self.build_record.write_text(json.dumps(record))
        report = self.read_report(run_report.create_report(self.job, "demo", self.output))
        self.assertIn("pcm_transpiration_fixed_soil_moisture", report.limitations)
        self.assertNotIn("plant_canopy_outputs_omitted", report.limitations)
        record.update(pcm_aktiv=False, ausgabe={"stufe": "standard", "ausgelassen": [{"groesse": "pcm_lad"}]})
        self.build_record.write_text(json.dumps(record))
        report = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports2"))
        self.assertIn("plant_canopy_outputs_omitted", report.limitations)
        self.assertNotIn("pcm_transpiration_fixed_soil_moisture", report.limitations)

    def test_schema_is_current_and_requires_version(self):
        schema = WEB.parent / "spec/run-report.schema.json"
        self.assertEqual(json.loads(schema.read_text()), report_data.RunReport.model_json_schema())
        self.prepare()
        target = run_report.create_report(self.job, "demo", self.output)
        data = json.loads((target / f"{target.name}.json").read_text())
        data.pop("schema_version")
        with self.assertRaises(ValidationError):
            report_data.RunReport.model_validate_json(json.dumps(data))

    def test_report_contains_research_parameters_in_both_languages(self):
        from klimacheck_core import fallrezept

        self.prepare()
        quelle = self.root / "static.nc"
        quelle.touch()
        parameter = {"dz_m": 2, "output_interval_s": 900}
        recipe = fallrezept.vorbereiten(fall="demo", jobs=self.job.parent,
            eingaben={"quelle": str(quelle)}, werte={"palm": parameter, "utc_versatz": 2})
        pfad = fallrezept.speichern(recipe)
        meta = json.loads(self.build_record.read_text())
        meta["fallrezept"] = {"sha256": checksum(pfad)}
        self.build_record.write_text(json.dumps(meta))
        target = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(target)
        self.assertEqual(report.run.case_recipe.version, 2)
        self.assertEqual(report.run.case_recipe.palm_parameters, parameter)
        for sprache, label in (("de", "Abstand der Ausgaben"), ("en", "Output interval")):
            html = (target / f"{target.name}.{sprache}.html").read_text()
            self.assertIn(f"<dt>{label}</dt><dd>900</dd>", html)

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

    def test_surface_mrt_uses_own_axis_and_filters_empty_columns(self):
        self.prepare(mode="oberflaeche")
        self.add_xy_diagnostic("ta_2m*_xy", np.full((2, 2, 2), 34.0))
        path = self.job / "OUTPUT/demo_3d.000.nc"
        with Dataset(path, "w") as nc:
            for name in ("time", "z", "y", "x"):
                nc.createDimension(name, 2)
            time = nc.createVariable("time", "f8", ("time",))
            time.units = "seconds since 2026-06-27 15:00:00 +00"
            time[:] = [120, 300]
            field = nc.createVariable("rtm_mrt", "f8", ("time", "z", "y", "x"))
            field.units = "K"
            field[:] = [np.zeros((2, 2, 2)), [[[300, 0], [0, 400]], [[0, 310], [0, 500]]]]
        target = run_report.create_report(self.job, "demo", self.output)
        metrics = self.read_report(target).metrics
        mrt = metrics.quantities.bio_mrt
        self.assertEqual((mrt.output_kind, mrt.variable), ("3d", "rtm_mrt"))
        self.assertEqual(mrt.output.sha256, checksum(path))
        self.assertEqual(mrt.times[0].statistics_reason, "no_valid_cells")
        self.assertEqual(mrt.times[1].time.timestamp_utc.isoformat(), "2026-06-27T15:05:00+00:00")
        self.assertAlmostEqual(mrt.times[1].time.local_time_h, 17 + 5 / 60)
        self.assertEqual(mrt.times[1].statistics.cell_count, 2)
        self.assertAlmostEqual(mrt.times[1].statistics.mean, 31.85)
        self.assertIsNone(metrics.quantities.ta2m)
        self.assertEqual(metrics.unavailable["ta2m"], "surface_mode_initial_profile")
        self.assertNotIn("bio_mrt", metrics.unavailable)
        for language in run_report.LANGUAGES:
            document = (target / f"{target.name}.{language}.html").read_text()
            self.assertIn(sprachmodul.laden(language)["report.reason.surface_mode_initial_profile"], document)

    def test_les_bio_and_mean_air_use_original_celsius_and_metadata(self):
        self.prepare()
        self.add_xy_diagnostic("bio_mrt*_xy", np.full((2, 2, 2), 39.0))
        self.add_xy_diagnostic("ta_2m*_xy", np.full((2, 2, 2), 90.0))
        average_nc = self.add_averaged_air(duration=" 300.0 s avg")
        target = run_report.create_report(self.job, "demo", self.output)
        metrics = self.read_report(target).metrics
        self.assertFalse({"bio_mrt", "ta2m"} & set(metrics.unavailable))
        self.assertEqual(metrics.quantities.bio_mrt.times[-1].statistics.mean, 39.0)
        air = metrics.quantities.ta2m
        self.assertEqual((air.output_kind, air.time_aggregation, air.height_m), ("av", "mean", 2.0))
        self.assertEqual(air.times[0].statistics.mean, 12.0)
        window = air.times[0].averaging
        self.assertEqual((window.start_time_s, window.end_time_s, window.basis), (300.0, 600.0, "palm_time_avg"))
        self.assertEqual(window.source.sha256, checksum(average_nc))
        for language in run_report.LANGUAGES:
            document = (target / f"{target.name}.{language}.html").read_text()
            self.assertIn('id="quantity-ta2m"', document)
            self.assertIn("300 – 600", document)

    def test_explicit_bounds_override_duration_and_flag_invalid_bounds(self):
        self.prepare()
        self.add_averaged_air(duration=" 17.0 s avg", bounds=[[500, 700], [1250, 1150]])
        target = run_report.create_report(self.job, "demo", self.output)
        times = self.read_report(target).metrics.quantities.ta2m.times
        window = times[0].averaging
        self.assertEqual((window.start_time_s, window.end_time_s, window.basis), (500.0, 700.0, "netcdf_bounds"))
        self.assertIsNone(times[1].averaging)
        self.assertEqual(times[1].averaging_reason, "averaging_window_unreadable")

    def test_namelist_fallback_and_missing_averaging_window(self):
        self.prepare()
        self.add_averaged_air()
        path = self.job / "INPUT/demo_p3d"
        path.parent.mkdir()
        path.write_text("! averaging_interval = 42,\n&runtime_parameters\n averaging_interval = 3.0d2,\n/\n")
        target = run_report.create_report(self.job, "demo", self.output)
        window = self.read_report(target).metrics.quantities.ta2m.times[0].averaging
        self.assertEqual((window.start_time_s, window.end_time_s, window.basis), (300.0, 600.0, "palm_namelist"))
        self.assertEqual(window.source.sha256, checksum(path))
        path.unlink()
        target = run_report.create_report(self.job, "demo", self.output, report_version=2)
        first = self.read_report(target).metrics.quantities.ta2m.times[0]
        self.assertIsNone(first.averaging)
        self.assertEqual(first.averaging_reason, "averaging_window_missing")
        self.assertEqual(first.statistics.mean, 12.0)

    def test_schema_5_wind_rule_and_schema_4_remains_readable(self):
        """Block B1 (DECISIONS W2/W3), Falltabelle Zeile 21: angewandte Wind- und Pufferregel ab Schema 5."""
        self.prepare()
        target = run_report.create_report(self.job, "demo", self.output)
        data = json.loads((target / f"{target.name}.json").read_text())
        self.assertEqual(data["schema_version"], 6)
        self.assertEqual(data["run"]["case"]["wind_rule"], {"direction": "fixed", "direction_reason": "recipe_without_rule",
                                                            "buffer": "stepped", "buffer_note": None,
                                                            "buffer_type": "from_wind", "buffer_factor": None,
                                                            "buffer_widths_m": None})
        report = report_data.RunReport.model_validate_json(json.dumps(data))
        ohne = json.loads(json.dumps(data))                   # Schema 6 vor der Pufferart (25.12.2026) bleibt lesbar
        for k in ("buffer_type", "buffer_factor", "buffer_widths_m"):
            del ohne["run"]["case"]["wind_rule"][k]
        self.assertEqual(report_data.RunReport.model_validate_json(json.dumps(ohne)).run.case.wind_rule.buffer_type, "from_wind")
        self.assertIn("feste Richtung (Rezept ohne Angabe); Puffer stufig nach einer Richtung (Regel bis 23.12.2026)",
                      run_report.render(report, "de"))
        fall = json.loads(self.build_record.read_text())
        fall["windregel"] = {"richtung_regel": "var", "richtung_grund": None, "puffer_regel": "stufig",
                             "puffer_zusatz": "windstill"}
        self.build_record.write_text(json.dumps(fall))
        neu = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=2))
        self.assertEqual((neu.run.case.wind_rule.direction, neu.run.case.wind_rule.buffer_note), ("hourly", "calm"))
        self.assertIn("Direction per hour; stepped buffer from one direction (rule until 23.12.2026) (calm)",
                      run_report.render(neu, "en"))
        ohne = json.loads(json.dumps(data))
        del ohne["run"]["case"]["wind_rule"]
        with self.assertRaises(ValidationError):                  # Schema 5 verlangt die Regel
            report_data.RunReport.model_validate_json(json.dumps(ohne))
        ohne["schema_version"] = 4                                # Schema 4 bleibt lesbar
        alt = report_data.RunReport.model_validate_json(json.dumps(ohne))
        self.assertNotIn("Wind- und Pufferregel", run_report.render(alt, "de"))
        data["schema_version"] = 4
        with self.assertRaises(ValidationError):                  # die Regel gehört erst zu Schema 5
            report_data.RunReport.model_validate_json(json.dumps(data))

    def test_wind_rule_direction_in_case_and_calm_without_direction(self):
        """Grundsatz W2 (creu 24.12.2026): feste Richtung im Fall und Windstille ohne Richtung erscheinen als Grund und
        Pufferzusatz der Windregel (Schema 6), in beiden Sprachen."""
        self.prepare()
        fall = json.loads(self.build_record.read_text())
        for version, (grund, zusatz, reason, note, de, en) in enumerate((
                ("richtung_im_fall", None, "direction_in_case", None, "feste Richtung (im Fall vorgegeben)",
                 "fixed direction (given in the case)"),
                ("windstille", "windstill_ohne_richtung", "calm_without_direction", "calm_without_direction",
                 "(windstill ohne Richtung: alle Seiten mit der größten Stufenbreite)",
                 "(calm without direction: all sides with the largest step width)")), start=2):
            with self.subTest(grund=grund):
                fall["windregel"] = {"richtung_regel": "fix", "richtung_grund": grund, "puffer_regel": "stufig",
                                     "puffer_zusatz": zusatz}
                self.build_record.write_text(json.dumps(fall))
                r = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=version))
                self.assertEqual((r.run.case.wind_rule.direction_reason, r.run.case.wind_rule.buffer_note), (reason, note))
                self.assertIn(de, run_report.render(r, "de"))
                self.assertIn(en.lower(), run_report.render(r, "en").lower())

    def test_wind_rule_uniform_buffer_with_factor_and_widths(self):
        """Pufferart gleichmäßig (creu 25.12.2026): Bericht nennt Pufferart, N und Breite je Seite in beiden Sprachen;
        fall.json ohne Pufferart bleibt „from_wind“; Laufmappe ohne E und A; Vergleich mit anderer Pufferart weist hin."""
        from klimacheck_core import fallrezept
        from klimacheck_web import ergebnisse, laufmappe
        self.prepare()
        fall = json.loads(self.build_record.read_text())
        seiten = {"nord": {"breite_m": 24.0, "zellen": 24}, "ost": {"breite_m": 24.0, "zellen": 25},
                  "sued": {"breite_m": 24.0, "zellen": 24}, "west": {"breite_m": 24.0, "zellen": 24}}
        fall["windregel"] = {"richtung_regel": "var", "richtung_grund": None, "puffer_regel": "stetig", "puffer_zusatz": None,
                             "pufferart": "gleichmaessig", "puffer_faktor": 2.0, "puffer_seiten": seiten}
        self.build_record.write_text(json.dumps(fall))
        r = self.read_report(run_report.create_report(self.job, "demo", self.output))
        w = r.run.case.wind_rule
        self.assertEqual((w.buffer_type, w.buffer_factor, w.buffer_widths_m["ost"]), ("uniform", 2.0, 24.0))
        self.assertIn("2 · h_max gleichmäßig auf allen Seiten (Nord 24.0 m", run_report.render(r, "de"))
        self.assertIn("2 · h_max uniform on all sides (north 24.0 m", run_report.render(r, "en"))
        html = laufmappe._windregel_html(fall)
        self.assertIn("<th>Zellen</th>", html)
        self.assertNotIn("<th>E</th>", html)
        wind = {"richtung_regel": "var", "richtung_grund": None, "puffer_regel": "stetig", "puffer_zusatz": None}
        gleich = fallrezept.windregel_aus_fall(fall)
        alt = fallrezept.windregel_aus_fall({"windregel": wind})
        raum = {"epsg": 25832, "x0": 0.0, "y0": 0.0, "dx_m": 1.0, "drehung_grad": 0.0}
        self.assertEqual([h["code"] for h in ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=gleich, regel_b=alt)],
                         ["wind_rule_differs"])
        self.assertEqual(ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=alt, regel_b=dict(wind)), [])
        self.assertEqual(ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=gleich, regel_b=dict(gleich)), [])

    def test_teil3_puffer_tags_generatorhinweis_und_vergleichswarnung(self):
        """Ein Formular Teil 3 B (creu 25.12.2026): Karte, Stufe und schmalste Seite im Bericht; Tags der Reihe (beim
        Anlegen eingefroren); Generatorhinweis nur bei LES ohne die Korrektur; Warnung beim Vergleich verschiedener
        Puffer bei gleicher Regel. Alte fall.json ohne Angaben: keine Zeilen."""
        from klimacheck_web import ergebnisse
        self.prepare()
        alt = self.read_report(run_report.create_report(self.job, "demo", self.output))
        # Vorlage: LES ohne Puffer- und Quelltextangabe (vor der Korrektur gerechnet): nur der Generatorhinweis
        self.assertEqual((alt.run.case.buffer_choice, alt.run.case.series_tags, alt.run.case.generator_correction_missing),
                         (None, None, True))
        self.assertNotIn("<dt>Puffer</dt>", run_report.render(alt, "de"))
        self.assertNotIn("<dt>Tags der Messreihe</dt>", run_report.render(alt, "de"))
        nachweis = lambda grund: {"datei": "USER_CODE/fehlt.f90", "grund": grund, "quelle_sha256": "0" * 64, "sha256": "1" * 64}
        fall = json.loads(self.build_record.read_text())
        fall.update({"modus": "les", "pufferart": "gleichmaessig", "puffer_faktor": 0.5, "dx_m": 1.0, "h_max_m": 25.0,
                     "puffer": {"zellen": {"west": 13, "sued": 13, "ost": 10, "nord": 13}}, "reihe_tags": "hitze, schule",
                     "palm_quelltext": [nachweis("stg_a33_sqrt_vectorized")]})
        self.build_record.write_text(json.dumps(fall))
        r = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=2))
        b = r.run.case.buffer_choice
        self.assertEqual((b.card, b.level, b.narrowest_side, b.narrowest_m, b.narrowest_building_heights, b.risk),
                         ("reduced", 0.5, "east", 10.0, 0.4, True))
        self.assertEqual((r.run.case.series_tags, r.run.case.generator_correction_missing), (["hitze", "schule"], True))
        de, en = run_report.render(r, "de"), run_report.render(r, "en")
        for html, teile in ((de, ("Maximal verkleinert, Stufe 0,5, schmalste Seite Ost 10 m (0,4 Haushöhen)", "Risiko:",
                                  "hitze, schule", "Ohne die Korrektur des Turbulenzgenerators")),
                            (en, ("Reduced to the minimum, level 0.5, narrowest side east 10 m (0.4 building heights)",
                                  "Risk:", "hitze, schule", "without the turbulence generator correction"))):
            for teil in teile:
                self.assertIn(teil, html)
        fall["palm_quelltext"].append(nachweis("stg_seed_separable_filter"))
        self.build_record.write_text(json.dumps(fall))
        r = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=3))
        self.assertIsNone(r.run.case.generator_correction_missing)
        self.assertNotIn("Turbulenzgenerators gerechnet", run_report.render(r, "de"))
        # Vergleich: gleiche Regel, andere Stufe → buffer_differs mit Text in de und en
        a = ergebnisse.windregel(self.job, "demo")
        self.assertEqual(a["puffer_angabe"]["stufe"], 0.5)
        b2 = {**a, "puffer_angabe": {**a["puffer_angabe"], "stufe": 1, "schmalste_seite": {"seite": "ost", "m": 24.0, "haushoehen": 0.96}}}
        raum = {"epsg": 25832, "x0": 0.0, "y0": 0.0, "dx_m": 1.0, "drehung_grad": 0.0}
        h = ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=a, regel_b=b2)
        self.assertEqual([x["code"] for x in h], ["buffer_differs"])
        self.assertIn("Maximal verkleinert, Stufe 0,5, schmalste Seite Ost 10 m (0,4 Haushöhen)", ergebnisse.hinweistext(h[0], "de"))
        self.assertIn("level 1, narrowest side east 24 m (0.96 building heights)", ergebnisse.hinweistext(h[0], "en"))
        self.assertTrue(ergebnisse.hinweistext(h[0], "de", "comparison_report"))
        self.assertEqual(ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=a, regel_b=dict(a)), [])
        anders = {**a, "pufferart": "wind" if a.get("pufferart") == "gleichmaessig" else "gleichmaessig"}   # andere Regel: nur der bisherige Hinweis
        self.assertEqual([x["code"] for x in ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=a, regel_b=anders)],
                         ["wind_rule_differs"])

    def test_teil4a_winddamp_verschieden_bei_zwei_les(self):
        """Teil 4a A2 (creu 25.12.2026): Vergleich zweier LES warnt bei verschiedenem winddamp; ohne Angabe, bei
        Oberfläche oder RANS kein Hinweis; Startwind-Text in de und en, auch für den Vergleichsbericht.
        Die Dämpfung betrifft die Initialisierung, besonders beim verkleinerten Puffer (creu 31.12.2026)."""
        from klimacheck_web import ergebnisse
        self.prepare()
        fall = json.loads(self.build_record.read_text())
        raum = {"epsg": 25832, "x0": 0.0, "y0": 0.0, "dx_m": 1.0, "drehung_grad": 0.0}
        regeln = []
        for wd in (True, False, None):
            fall.update(modus="les", winddamp=wd)
            self.build_record.write_text(json.dumps(fall))
            regeln.append(ergebnisse.windregel(self.job, "demo"))
        ein, aus, ohne = regeln
        self.assertEqual((ein["winddamp"], aus["winddamp"], ohne["winddamp"]), (True, False, None))
        h = ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=ein, regel_b=aus)
        self.assertEqual(h, [{"code": "winddamp_differs", "a": True, "b": False}])
        self.assertEqual(ergebnisse.hinweistext(h[0], "de"),
                         "Die Dämpfung des Startwinds (winddamp) ist bei den Läufen verschieden: ein gegenüber aus. Der Unterschied kann auch daher kommen.")
        self.assertEqual(ergebnisse.hinweistext(h[0], "en"),
                         "Initial wind damping (winddamp) differs between the runs: on versus off. The difference can also come from this.")
        self.assertEqual(ergebnisse.hinweistext(h[0], "de", "comparison_report"),
                         "Dämpfung des Startwinds (winddamp) verschieden: Basis ein; Szenario aus. Der Unterschied kann auch daher kommen.")
        self.assertEqual(ergebnisse.hinweistext(h[0], "en", "comparison_report"),
                         "Initial wind damping (winddamp) differs: baseline on; scenario off. The difference can also come from this.")
        self.assertEqual(ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a=ein, regel_b=ohne), [])
        for modus in ("oberflaeche", "rans"):
            self.assertEqual(ergebnisse.pruefe_vergleichsgitter(raum, None, raum, None, regel_a={**ein, "modus": modus},
                                                                regel_b={**aus, "modus": modus}), [])

    def test_schema_6_radiation_limit_and_schema_5_remains_readable(self):
        """Nachtrag Block C (creu 24.12.2026): begrenzte Strahlung der an PALM übergebenen Stunden ab Schema 6, nur wenn
        begrenzt; Berichte mit Schema 5 und fall.json ohne Angabe bleiben lesbar."""
        self.prepare()
        data = json.loads((lambda t: (t / f"{t.name}.json").read_text())(run_report.create_report(self.job, "demo", self.output)))
        self.assertEqual((data["schema_version"], data["run"]["case"]["radiation_limit"]), (6, None))   # alte fall.json
        build = json.loads(self.build_record.read_text())
        build["antrieb_reihe"] = {"strahlung_begrenzt": {
            "stunden": 2, "negativ": 1, "begrenzt": 2, "diffus_ueber_global": 1, "max_differenz_w_m2": 100.0,
            "einstufung": "bsrn_stundenwerte", "minimal": 0, "gross": 1, "gross_max_differenz_w_m2": 100.0,
            "gross_zeiten_utc": ["2026-06-27T11:00:00"], "gross_weitere": 0, "lage": "station"}}
        self.build_record.write_text(json.dumps(build))
        neu = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=2))
        r = neu.run.case.radiation_limit
        self.assertEqual((neu.schema_version, r.limited, r.negative, r.large, r.large_times_utc, r.location),
                         (6, 2, 1, 1, ["2026-06-27T11:00:00"], "station"))
        self.assertIn("Strahlung begrenzt", run_report.render(neu, "de"))
        self.assertIn("größte Differenz 100 W/m², UTC 2026-06-27T11:00:00", run_report.render(neu, "de"))
        self.assertIn("largest difference 100 W/m², UTC 2026-06-27T11:00:00", run_report.render(neu, "en"))
        neu_json = json.loads(neu.model_dump_json())
        neu_json["schema_version"] = 5
        with self.assertRaises(ValidationError):                  # die Angabe gehört erst zu Schema 6
            report_data.RunReport.model_validate_json(json.dumps(neu_json))
        alt = json.loads(json.dumps(data))                         # ein alter Bericht mit Schema 5
        del alt["run"]["case"]["radiation_limit"]
        alt["schema_version"] = 5
        alt = report_data.RunReport.model_validate_json(json.dumps(alt))
        self.assertIsNone(alt.run.case.radiation_limit)
        self.assertNotIn("Strahlung begrenzt", run_report.render(alt, "de"))

    def test_pressure_solver_only_with_entry(self):
        """Drucklöser (creu 28.12.2026): aus fall.json druckloeser, de und en; ältere Fälle und Berichte ohne Angabe."""
        self.prepare()
        data = json.loads((lambda t: (t / f"{t.name}.json").read_text())(run_report.create_report(self.job, "demo", self.output)))
        self.assertIsNone(data["run"]["case"]["pressure_solver"])
        build = json.loads(self.build_record.read_text())
        build["druckloeser"] = {"psolver": "poisfft_sm", "regel": "nach_prozessen", "prozesse": 16, "poisfft_sm_ab": 8}
        self.build_record.write_text(json.dumps(build))
        neu = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=2))
        d = neu.run.case.pressure_solver
        self.assertEqual((d.psolver, d.rule, d.processes, d.threshold), ("poisfft_sm", "by_processes", 16, 8))
        self.assertIn("poisfft_sm (poisfft_sm ab 8 Prozessen; gebaut für 16)", run_report.render(neu, "de"))
        self.assertIn("poisfft_sm (poisfft_sm from 8 processes; built for 16)", run_report.render(neu, "en"))
        build["druckloeser"] = {"psolver": "poisfft", "regel": "poisfft", "prozesse": 16, "poisfft_sm_ab": 8}
        self.build_record.write_text(json.dumps(build))
        neu = self.read_report(run_report.create_report(self.job, "demo", self.output, report_version=3))
        self.assertIn("poisfft (wie die Vorlage)", run_report.render(neu, "de"))
        alt = json.loads(json.dumps(data))
        del alt["run"]["case"]["pressure_solver"]
        alt = report_data.RunReport.model_validate_json(json.dumps(alt))
        self.assertIsNone(alt.run.case.pressure_solver)
        self.assertNotIn("Drucklöser", run_report.render(alt, "de"))

    def test_schema_1_reports_remain_readable(self):
        self.prepare()
        target = run_report.create_report(self.job, "demo", self.output)
        data = json.loads((target / f"{target.name}.json").read_text())
        self.assertIsNotNone(data.pop("run_sheet"))
        self.assertIsNotNone(data["run"]["case"].pop("wind_rule"))
        data["schema_version"] = 1
        metrics = data["metrics"]
        del metrics["unavailable"]
        quantities = metrics["quantities"]
        for key in ("bio_mrt", "ta2m", "theta", "wind", "utci"):
            del quantities[key]
        for sample in quantities["tsurf"]["times"]:
            del sample["averaging"], sample["averaging_reason"]
        earlier = report_data.RunReport.model_validate_json(json.dumps(data))
        self.assertEqual(earlier.schema_version, 1)
        self.assertIn("quantity-tsurf", run_report.render(earlier, "de"))

    def test_gruendach_bodenwerte_erste_flaeche(self):
        """B3 (creu 28.12.2026): verschiedene Gründacharten oder Fassadengrün -> Hinweis im Laufbericht."""
        self.prepare()
        report = self.read_report(run_report.create_report(self.job, "demo", self.output))
        self.assertNotIn("green_roof_soil_first_surface", report.limitations)
        build = json.loads(self.build_record.read_text())
        build.setdefault("puffer", {}).setdefault("treiber", {})["gruendach_bodenwerte"] = "erste_flaeche"
        self.build_record.write_text(json.dumps(build))
        report = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports_b3"))
        self.assertIn("green_roof_soil_first_surface", report.limitations)
        for sprache, text in (("de", "ersten Gebäudefläche je Prozess"), ("en", "first building surface per process")):
            self.assertIn(text, run_report.render(report, sprache))

    def test_pressure_and_spinup_air_in_sheet_and_limitations(self):
        """DECISIONS 21.12., S0-2 to S0-4 and S0-7: case pressure and spinup air in the run sheet; LES notes
        PALM-BIO without pressure; cases built before S0 are marked."""
        self.prepare()
        report = self.read_report(run_report.create_report(self.job, "demo", self.output))
        self.assertIn("built_before_pressure_theta_correction", report.limitations)
        self.assertIn("palm_bio_air_temperature_without_pressure", report.limitations)
        self.assertNotIn("surface_pressure_hpa", report.run_sheet.weather.fields)
        build = json.loads(self.build_record.read_text())
        build["druck"] = {"quelle": "messreihe_mittel", "p_boden_pa": 99412.5}
        build["vorlauf_luft"] = {"verfahren": "extreme", "formel_t_min_c": 18.7, "formel_t_max_c": 32.2,
                                 "abweichung_mittel_k": -0.28, "abweichung_max_k": -4.37,
                                 "abweichung_max_ortszeit": "20:00"}
        self.build_record.write_text(json.dumps(build))
        report = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports_s0"))
        self.assertNotIn("built_before_pressure_theta_correction", report.limitations)
        fields = report.run_sheet.weather.fields
        self.assertEqual((fields["surface_pressure_hpa"], fields["pressure_source"], fields["spinup_air_method"]),
                         (994.12, "series_mean", "extremes"))
        self.assertEqual((fields["spinup_air_mean_deviation_k"], fields["spinup_air_max_deviation_local_time"]),
                         (-0.28, "20:00"))
        for lang, text in (("de", "Extreme treffen"), ("en", "Hit extremes")):
            self.assertIn(text, run_report.render(report, lang))

    def test_filled_and_assumed_pressure_in_sheet(self):
        """Point 2 (creu 24.12.2026): filled or assumed pressure hours of the case are named in the run sheet
        (pressure_source, pressure_hours, pressure_filled_hours, pressure_assumed_hours), in both languages."""
        self.prepare()
        build = json.loads(self.build_record.read_text())
        for druck, source in (({"quelle": "messreihe_mittel_gefuellt", "p_boden_pa": 99412.5, "stunden": 27,
                                "stunden_gefuellt": 13, "stunden_angenommen": 0}, "series_mean_filled"),
                              ({"quelle": "messreihe_annahme", "p_boden_pa": 100000.0, "stunden": 27,
                                "stunden_gefuellt": 0, "stunden_angenommen": 27}, "series_assumed")):
            with self.subTest(source=source):
                build["druck"] = druck
                self.build_record.write_text(json.dumps(build))
                report = self.read_report(run_report.create_report(self.job, "demo", self.root / f"reports_{source}"))
                fields = report.run_sheet.weather.fields
                self.assertEqual((fields["pressure_source"], fields["pressure_hours"], fields["pressure_filled_hours"],
                                  fields["pressure_assumed_hours"]),
                                 (source, 27, druck["stunden_gefuellt"], druck["stunden_angenommen"]))
                for lang in ("de", "en"):
                    text = run_report.render(report, lang)
                    katalog = json.loads((Path(run_report.__file__).parent / "i18n" / f"{lang}.json").read_text())
                    self.assertIn(katalog[f"report.sheet.pressure.{source}"], text)

    def test_run_sheet_uses_saved_values_for_both_languages(self):
        self.prepare()
        build = json.loads(self.build_record.read_text())
        build["antrieb"] = {"t_min": 18.5, "wind_10m": 1.5}
        build["art"] = "paket"
        self.build_record.write_text(json.dumps(build))
        snapshot = self.job / "demo_paketstand"
        snapshot.mkdir()
        (snapshot / "rezept.json").write_text(json.dumps({"titel": "Test & Hof"}))
        materials = snapshot / "materialien.json"
        materials.write_text(json.dumps({"boden": {"101": {
            "name": "Belegtes Pflaster", "albedo": 0.375, "herkunft": "ENVI-met PROFILE/X",
            "parameter_quellen": {"albedo": {"quelle": "PALM Modellvorgabe", "einheit": "1",
                                               "geltungsbereich": "Laubstreuzellen"}},
            "schichten": [{"art": "pavement", "lambda_h": 1.25, "rho_c": 2200000}]
        }}}))
        (self.job / "demo_szenario.json").write_text(json.dumps({"massnahmen": [{"material": "pflaster_standard"}]}))
        target = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(target)
        sheet = report.run_sheet
        self.assertEqual(report.schema_version, 6)
        self.assertEqual(sheet.package.basis, "build_snapshot")
        self.assertEqual(sheet.weather.fields["min_temperature_c"], 18.5)
        self.assertEqual((sheet.materials[0].albedo, sheet.materials[0].layers[0].conductivity_w_m_k), (0.375, 1.25))
        self.assertIn("PALM Modellvorgabe; 1; Laubstreuzellen", sheet.materials[0].origin)
        material_source = next(s for s in sheet.sources if s.path.endswith("materialien.json"))
        self.assertEqual(material_source.sha256, checksum(materials))
        repo_sources = {s.path for s in sheet.sources if s.context == "repository"}
        self.assertIn("core/klimacheck_core/materialkatalog_v0_1.json", repo_sources)
        self.assertIn("core/klimacheck_core/materialdatenbank.json", repo_sources)
        self.assertIn("OUTPUT/demo_xy.000.nc", sheet.output_files)
        materials.write_text("{}")
        for lang, heading, value in (("de", "Materialgrundlagen", "0,375"), ("en", "Material inputs", "0.375")):
            html = run_report.render(report, lang)
            self.assertEqual(html, (target / f"{target.name}.{lang}.html").read_text())
            self.assertIn(f"<h2>{heading}</h2>", html)
            self.assertIn(f"<td>{value}</td>", html)
            self.assertIn("Test &amp; Hof", html)
            # Paket ohne KAM_: Herkunft ohne ENVI-met (materialherkunft, creu 26.12.2026)
            self.assertNotIn("ENVI-met", html)
        data = report.model_dump(mode="json")
        data.pop("run_sheet")
        with self.assertRaisesRegex(ValidationError, "run sheet"):
            report_data.RunReport.model_validate_json(json.dumps(data))
        data["schema_version"] = 3
        data["run"]["case"].pop("wind_rule")                       # Wind- und Pufferregel erst ab Schema 5
        earlier = report_data.RunReport.model_validate_json(json.dumps(data))
        self.assertNotIn("run-sheet-materials", run_report.render(earlier, "en"))

    def test_palm_source_correction_is_a_model_adjustment_not_a_warning(self):
        """fall.json palm_quelltext (creu 24.12.2026) erscheint in der Laufmappe unter „Modellanpassungen“ mit
        Datei, Grund und Prüfsummen, ohne Warnstil; ältere fall.json ohne den Eintrag bleiben lesbar."""
        self.prepare()
        report = self.read_report(run_report.create_report(self.job, "demo", self.output / "alt"))
        self.assertEqual(report.run_sheet.model_adjustments, [])
        self.assertNotIn("Modellanpassungen", run_report.render(report, "de"))
        user = self.job / "USER_CODE"
        user.mkdir()
        datei = user / "synthetic_turbulence_generator_mod.f90"
        datei.write_text("    !GCC$ NOVECTOR\n")
        build = json.loads(self.build_record.read_text())
        build["palm_quelltext"] = [{"datei": "USER_CODE/synthetic_turbulence_generator_mod.f90",
                                    "grund": "stg_a33_sqrt_vectorized", "palm_konfiguration": "gfortran_parallel",
                                    "quelle": "/x/MAKE_DEPOSITORY_gfortran_parallel/synthetic_turbulence_generator_mod.f90",
                                    "quelle_sha256": "a" * 64, "sha256": checksum(datei), "zustand": "geschrieben"}]
        ecken = user / "nesting_offl_mod.f90"                      # Eckenkorrektur (creu 25.12.2026)
        ecken.write_text("!-- KlimaCheck: update the corner ghost points\n")
        build["palm_quelltext"].append({"datei": "USER_CODE/nesting_offl_mod.f90",
                                        "grund": "nesting_offl_corner_ghost_points", "palm_konfiguration": "gfortran_parallel",
                                        "quelle": "/x/MAKE_DEPOSITORY_gfortran_parallel/nesting_offl_mod.f90",
                                        "quelle_sha256": "b" * 64, "sha256": checksum(ecken), "zustand": "geschrieben"})
        diagnose = user / "diagnostic_output_quantities_mod.f90"
        diagnose.write_text("! diagnostic interpolation\n")
        build["palm_quelltext"].append({"datei": "USER_CODE/diagnostic_output_quantities_mod.f90",
                                        "grund": "diagnostic_2m_mixing_ratio_spacing",
                                        "quelle_sha256": "c" * 64, "sha256": checksum(diagnose),
                                        "zustand": "geschrieben"})
        self.build_record.write_text(json.dumps(build))
        target = run_report.create_report(self.job, "demo", self.output / "neu")
        report = self.read_report(target)
        a, b, qv = report.run_sheet.model_adjustments
        self.assertEqual((b.file, b.reason, b.sha256),
                         ("USER_CODE/nesting_offl_mod.f90", "nesting_offl_corner_ghost_points", checksum(ecken)))
        for lang, text in (("de", "Eckpunkte"), ("en", "corner points")):
            self.assertIn(text, run_report.render(report, lang))
        self.assertEqual((qv.reason, qv.sha256), ("diagnostic_2m_mixing_ratio_spacing", checksum(diagnose)))
        for lang, text in (("de", "Abstand der beiden Stützstellen"), ("en", "distance between the two grid levels")):
            self.assertIn(text, run_report.render(report, lang))
        self.assertEqual((a.file, a.reason, a.config, a.source_sha256, a.sha256),
                         ("USER_CODE/synthetic_turbulence_generator_mod.f90", "stg_a33_sqrt_vectorized",
                          "gfortran_parallel", "a" * 64, checksum(datei)))
        self.assertIn("USER_CODE/synthetic_turbulence_generator_mod.f90",
                      {s.path for s in report.run_sheet.sources if s.context == "job"})
        for lang, heading, text in (("de", "Modellanpassungen", "!GCC$ NOVECTOR"), ("en", "Model adjustments", "!GCC$ NOVECTOR")):
            html = run_report.render(report, lang)
            teil = html[html.index(f"<h3>{heading}</h3>"):html.index("run-sheet-materials")]
            self.assertIn(text, teil)
            self.assertIn(checksum(datei), teil)
            self.assertNotIn("warn", teil)
        datei.write_text("geändert\n")                          # Prüfsumme passt nicht mehr: kein Bericht
        with self.assertRaisesRegex(ValueError, "model adjustment"):
            run_report.create_report(self.job, "demo", self.output / "geaendert")

    def add_air(self, path, names, values, heights=(0.5, 1.5)):
        """theta and wind inputs; the result map reader needs a rectangular core."""
        np.save(self.job / "demo_kern.npy", np.ones((2, 2), dtype=bool))
        with Dataset(path, "r+") as nc:
            nc.createDimension("zu_xy", len(heights))
            nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = heights
            for name, value in zip(names, values):
                nc.createVariable(name, "f8", ("time", "zu_xy", "y", "x"))[:] = value

    def test_les_mean_theta_and_wind_from_level_nearest_1_5_m(self):
        self.prepare()
        average = self.add_averaged_air(duration=" 300.0 s avg")
        theta = np.zeros((2, 2, 2, 2)); theta[:, 1] = 300.0; theta[:, 0] = 280.0
        self.add_air(average, ("theta_xy", "u_xy", "v_xy"), (theta, np.full((2, 2, 2, 2), 3.0), np.full((2, 2, 2, 2), 4.0)))
        target = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(target)
        quantities = report.metrics.quantities
        self.assertEqual((quantities.theta.method, quantities.theta.height_m, quantities.theta.output_kind),
                         ("xy_level", 1.5, "av"))
        self.assertEqual([(item.variable, item.level_index) for item in quantities.theta.inputs], [("theta_xy", 1)])
        self.assertAlmostEqual(quantities.theta.times[0].statistics.mean, 26.85)
        self.assertEqual(quantities.theta.times[0].statistics.cell_count, 4)
        self.assertEqual(quantities.theta.times[0].averaging.start_time_s, 300.0)
        self.assertEqual(quantities.wind.unit, "m_s")
        self.assertAlmostEqual(quantities.wind.times[1].statistics.mean, 5.0)
        self.assertEqual(report.metrics.unavailable["utci"], "output_missing")
        for language in run_report.LANGUAGES:
            document = (target / f"{target.name}.{language}.html").read_text()
            self.assertIn('id="quantity-wind"', document)
            self.assertIn(sprachmodul.laden(language)["report.method.xy_level"], document)

    def test_wind_direction_geographic_and_model_frame(self):
        """A8 (creu 28.12.2026): Windrichtung geografisch (richtung_geografisch), Modellrichtung nur zusätzlich;
        alte Fälle ohne geografische Angabe nur als Modellrichtung."""
        self.prepare()
        build = json.loads(self.build_record.read_text())
        build.update(antrieb={"richtung": 228.27, "wind_10m": 2.0}, richtung_geografisch=302.5)
        self.build_record.write_text(json.dumps(build))
        report = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports_geo"))
        fields = report.run_sheet.weather.fields
        self.assertEqual((fields["wind_direction_deg"], fields["wind_direction_model_deg"]), (302.5, 228.27))
        for lang, text in (("de", "Windrichtung im Modellrahmen"), ("en", "Wind direction in the model frame")):
            self.assertIn(text, run_report.render(report, lang))
        del build["richtung_geografisch"]
        self.build_record.write_text(json.dumps(build))
        fields = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports_alt")).run_sheet.weather.fields
        self.assertNotIn("wind_direction_deg", fields)
        self.assertEqual(fields["wind_direction_model_deg"], 228.27)
        # Ergänzung zu W2: Oberfläche mit aufgehobenen Winden, 2 m/s ohne Richtung: keine Richtung im Bericht
        build.update(antrieb={"richtung": None, "wind_10m": 2.0}, richtung_geografisch=None)
        self.build_record.write_text(json.dumps(build))
        fields = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports_ofl")).run_sheet.weather.fields
        self.assertFalse({"wind_direction_deg", "wind_direction_model_deg"} & set(fields))

    def test_catalogue_code_in_intervention_is_listed(self):
        """A9 (creu 28.12.2026): katalog:<code> wird wie szenario._code aufgelöst und steht im Steckbrief."""
        from klimacheck_core import standort
        code, row = next(iter(standort.lade_katalog()["materialien"].items()))
        self.prepare()
        (self.job / "demo_szenario.json").write_text(json.dumps({"massnahmen": [{"typ": "belag", "material": f"katalog:{code}"}]}))
        report = self.read_report(run_report.create_report(self.job, "demo", self.root / "reports_kat"))
        self.assertIn((code, row["name"]), [(m.code, m.name) for m in report.run_sheet.materials])

    def test_mask_method_uses_same_60_s_rule_as_results(self):
        """A10 (creu 28.12.2026): Methode und Eingangsdatei nach ergebnisse.maske_zeitindex, auch 60 s."""
        self.prepare()
        average = self.add_averaged_air(duration=" 300.0 s avg")
        theta = np.zeros((2, 2, 2, 2)); theta[:, 1] = 300.0; theta[:, 0] = 280.0
        self.add_air(average, ("theta_xy", "u_xy", "v_xy"), (theta, np.full((2, 2, 2, 2), 3.0), np.full((2, 2, 2, 2), 4.0)))
        mask = self.job / "OUTPUT/demo_av_masked.000.nc"
        for versatz, methode in (((120.0, 120.0), "xy_level"), ((30.0, 30.0), "masked_above_ground"),
                                 ((30.0, 120.0), "xy_level")):
            with self.subTest(versatz=versatz):
                with Dataset(mask, "w") as nc:
                    for name, size in (("time", 2), ("ku_above_surf", 3), ("y", 2), ("x", 2)):
                        nc.createDimension(name, size)
                    nc.createVariable("time", "f8", ("time",))[:] = [600 + versatz[0], 1200 + versatz[1]]
                    for name, wert in (("theta", 301.0), ("q", 0.01), ("u", 0.0), ("v", 0.0)):
                        nc.createVariable(name, "f8", ("time", "ku_above_surf", "y", "x"))[:] = wert
                report = self.read_report(run_report.create_report(self.job, "demo", self.root / f"reports_m{versatz[0]:.0f}_{versatz[1]:.0f}"))
                theta_q = report.metrics.quantities.theta
                self.assertEqual(theta_q.method, methode)
                gemischt = versatz == (30.0, 120.0)
                self.assertEqual((theta_q.mask_times.used, theta_q.mask_times.total) if theta_q.mask_times else None,
                                 (1, 2) if gemischt else None)
                if gemischt:
                    self.assertEqual({i.source.path for i in theta_q.inputs},
                                     {str(average.relative_to(self.job)), str(mask.relative_to(self.job))})
                    self.assertAlmostEqual(theta_q.times[0].statistics.mean, 27.85)
                    self.assertAlmostEqual(theta_q.times[1].statistics.mean, 26.85)
                    for lang, text in (("de", "bei 1 von 2 Ausgabezeiten"), ("en", "at 1 of 2 output times")):
                        self.assertIn(text, run_report.render(report, lang))
                    continue
                erwartet = 27.85 if methode == "masked_above_ground" else 26.85      # Karte und Bericht gleich
                self.assertAlmostEqual(theta_q.times[0].statistics.mean, erwartet)

    def test_les_diagnostics_utci_lists_case_pressure(self):
        """Block A 23.12.2026 (DECISIONS 21.12., S0-3): the diagnostic UTCI uses the case pressure for the relative
        humidity (komfort.druck_aus_t), so druck.p_boden_pa is an input like in the other three branches; cases
        without druck have no such input."""
        self.prepare()
        full = np.full((2, 2, 2, 2), 1.0)
        self.add_air(self.nc_path, ("theta_xy", "q_xy", "u_xy", "v_xy"), (full * 305.15, full * 0.011, full * 2.0, full * 0.0))
        for name, value in (("bio_mrt*_xy", 55.0), ("ta_2m*_xy", 31.0), ("qv_2m*_xy", 0.011), ("wspeed_10m*_xy", 2.0)):
            self.add_xy_diagnostic(name, np.full((2, 2, 2), value), unit="degree_C" if name != "qv_2m*_xy" else "kg/kg")
        for case, pressure in (("with_pressure", 99400.0), ("without_pressure", None)):
            with self.subTest(case=case):
                record = json.loads(self.build_record.read_text())
                record.pop("druck", None)
                if pressure is not None:
                    record["druck"] = {"quelle": "messreihe_mittel", "p_boden_pa": pressure}
                self.build_record.write_text(json.dumps(record))
                target = run_report.create_report(self.job, "demo", self.root / f"reports_{case}")
                utci = self.read_report(target).metrics.quantities.utci
                self.assertEqual(utci.method, "les_diagnostics")
                variables = [item.variable for item in utci.inputs]
                self.assertEqual(variables[:4], ["ta_2m*_xy", "qv_2m*_xy", "wspeed_10m*_xy", "bio_mrt*_xy"])
                if pressure is None:
                    self.assertNotIn("druck.p_boden_pa", variables)
                    self.assertEqual(len(variables), 4)
                else:
                    self.assertEqual(variables[4:], ["druck.p_boden_pa"])
                    self.assertEqual(utci.inputs[4].source.path, "demo_fall.json")
                for language in run_report.LANGUAGES:
                    document = (target / f"{target.name}.{language}.html").read_text()
                    section = document.split('id="quantity-utci">', 1)[1].split("</section>", 1)[0]
                    self.assertIn(sprachmodul.laden(language)["report.method.les_diagnostics"], section)
                    self.assertEqual("<code>druck.p_boden_pa</code>" in section, pressure is not None)

    def test_surface_wind_comes_from_build_record(self):
        self.prepare(mode="oberflaeche")
        record = json.loads(self.build_record.read_text())
        record["antrieb"] = {"wind_10m": 1.5}
        self.build_record.write_text(json.dumps(record))
        self.add_air(self.nc_path, ("theta_xy",), (np.full((2, 2, 2, 2), 303.15),), heights=(0.5, 1.5))
        target = run_report.create_report(self.job, "demo", self.output)
        report = self.read_report(target)
        wind, theta = report.metrics.quantities.wind, report.metrics.quantities.theta
        self.assertEqual((wind.method, wind.height_reference, wind.inputs[0].variable),
                         ("surface_prescribed", "profile_10m", "antrieb.wind_10m"))
        self.assertEqual(wind.inputs[0].source.path, "demo_fall.json")
        self.assertEqual(wind.times[0].statistics.mean, 1.5)
        self.assertEqual((theta.method, theta.inputs[0].level_index, theta.height_m), ("surface_prescribed", 0, 0.5))
        self.assertAlmostEqual(theta.times[0].statistics.mean, 30.0)
        for language, theta_title, theta_height, wind_title, wind_height in (
            ("de", "Potenzielle Temperatur (Θ)", "Feste Ausgabeebene 0,5 m", "Windgeschwindigkeit", "10-m-Wind des Meteo-Profils"),
            ("en", "Potential temperature (Θ)", "Fixed output level 0.5 m", "Wind speed", "10 m wind of the meteorological profile"),
        ):
            with self.subTest(language=language):
                document = (target / f"{target.name}.{language}.html").read_text()
                theta_section = document.split('id="quantity-theta">', 1)[1].split("</section>", 1)[0]
                wind_section = document.split('id="quantity-wind">', 1)[1].split("</section>", 1)[0]
                self.assertIn(f"<h3>{theta_title} (°C)</h3>", theta_section)
                self.assertIn(theta_height, theta_section)
                self.assertIn(f"<h3>{wind_title} (m/s)</h3>", wind_section)
                self.assertIn(wind_height, wind_section)
