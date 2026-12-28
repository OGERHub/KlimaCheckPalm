"""Create the versioned, bilingual single-run report in a separate output directory."""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from html import escape
from hashlib import sha256 as sha256_bytes
from pathlib import Path
from typing import get_args

from pydantic import ValidationError

from . import sprachmodul
from .report_data import CASE_ID, SCHEMA_VERSION, AveragingIssue, JobSources, QuantityIssue, RunReport, TimeIssue, collect, sha256
from .report_sheet import TEXT_KEYS as SHEET_TEXT_KEYS, render_sheet

from klimacheck_core import ablage


LANGUAGES = ("de", "en")
COLUMNS = ("index", "time_s", "timestamp_utc", "local_time_h", "cell_count", "min", "p5", "mean", "median", "p95", "max")
QUANTITIES = ("tsurf", "bio_mrt", "ta2m", "theta", "wind", "utci")
# The output height or prescribed wind reference belongs in the series description.
QUANTITY_TITLE_KEYS = {
    key: f"report.quantity.{key}" if key in {"theta", "wind"} else f"quantity.{key}.title"
    for key in QUANTITIES
}
METHODS = ("masked_above_ground", "xy_level", "les_diagnostics", "surface_prescribed")
TEXT_KEYS = {
    "report.title", "report.mode", "report.recipe", "report.version",
    "report.issued", "report.metrics", "report.sources", "report.limitations", "report.mode.surface",
    "report.mode.les", "report.mode.rans", "report.temporal.instantaneous", "report.height.surface", "report.area.core",
    "report.unit.degc", "report.unit.seconds", "report.unit.hours", "report.file", "report.axis_origin",
    "report.build_origin", "report.variable", "report.sha256", "report.not_available",
    "report.limitation.surface_mode_relative_only", "report.limitation.metrics_core_area_output_height",
    "report.reason.recipe_missing", "report.reason.no_valid_cells",
    "report.temporal.mean", "report.height.palm_bio", "report.height.radiation_column", "report.height.above_ground",
    "report.column.averaging", "report.missing_quantities", "report.averaging_basis.netcdf_bounds",
    "report.averaging_basis.palm_time_avg", "report.averaging_basis.palm_namelist",
    "report.unit.m_s", "report.height.output_level", "report.height.profile_10m",
    "report.height.diagnostics_2m_10m", "report.method", "report.inputs", "report.algorithm.klimacheck_komfort_utci",
    "report.radiation_limit", "report.radiation_limit.counts", "report.radiation_limit.large",
    "report.radiation_limit.more", "report.radiation_limit.no_location", "report.radiation_limit.location.station",
    "report.radiation_limit.location.case", "report.fft_adjustment", "report.fft_adjustment.value",
    "report.fft_adjustment.smaller", "report.fft_adjustment.larger", "report.fft_adjustment.none",
    "report.pressure_solver", "report.pressure_solver.by_processes", "report.pressure_solver.fixed",
    "report.buffer", "report.buffer.value", "report.buffer.risk", "report.buffer.card.literature",
    "report.buffer.card.reduced", "report.buffer.card.before", "report.buffer.side.west", "report.buffer.side.south",
    "report.buffer.side.east", "report.buffer.side.north", "report.series_tags", "report.generator_missing",
    "report.generator_missing.value", "report.edge_strip", "report.edge_strip.value", "report.boundary_correction_missing",
    "report.boundary_correction_missing.value", "report.mask_times",
} | {f"report.method.{key}" for key in METHODS} | set(QUANTITY_TITLE_KEYS.values()) | {f"report.column.{key}" for key in COLUMNS} | {
    f"report.reason.{key}" for issue in (TimeIssue, AveragingIssue, QuantityIssue) for key in get_args(issue)
} | SHEET_TEXT_KEYS


def check_catalogs() -> None:
    catalogs = {language: sprachmodul.laden(language) for language in LANGUAGES}
    for key in sorted(TEXT_KEYS):
        for language, catalog in catalogs.items():
            if key not in catalog or not catalog[key].strip():
                raise ValueError(f"Missing report text: {language}/{key}")
        if sprachmodul.platzhalter(catalogs["de"][key]) != sprachmodul.platzhalter(catalogs["en"][key]):
            raise ValueError(f"Report text placeholders differ: {key}")


def wind_rule_text(rule, text) -> str:
    """Wind- und Pufferregel ausgeschrieben (DECISIONS W2/W3, Schema 5)."""
    direction = (text("report.wind_rule.direction.hourly") if rule.direction == "hourly" else
                 text("report.wind_rule.direction.fixed", reason=text(f"report.wind_rule.reason.{rule.direction_reason}")))
    buffer = text(f"report.wind_rule.buffer.{rule.buffer}")
    if rule.buffer_type == "uniform":     # Pufferart gleichmäßig (creu 25.12.2026): N und Breite je Seite
        w = rule.buffer_widths_m
        buffer = text("report.wind_rule.buffer.uniform", factor=f"{rule.buffer_factor:g}",
                      **{s: f"{w[s]:.1f}" for s in ("nord", "ost", "sued", "west")})
    if rule.buffer_note is not None:
        buffer += " " + text(f"report.wind_rule.buffer.{rule.buffer_note}")
    return f"{direction}; {buffer}"


def pressure_solver_text(d, text) -> str:
    """Drucklöser (creu 28.12.2026): psolver und, nach der Regel, die Prozesszahl des Baus."""
    if d.rule == "fixed":
        return text("report.pressure_solver.fixed", solver=d.psolver)
    return text("report.pressure_solver.by_processes", solver=d.psolver, threshold=d.threshold,
                processes="–" if d.processes is None else d.processes)


def fft_adjustment_text(f, text) -> str:
    """FFT-Anpassung des LES-Gitters: Wahl, gewünschte und gerechnete Punktzahl, FFT-Länge (creu 25.12.2026)."""
    return text("report.fft_adjustment.value", choice=text(f"report.fft_adjustment.{f.choice}"),
                requested=f"{f.requested_points['x']} × {f.requested_points['y']}",
                computed=f"{f.computed_points['x']} × {f.computed_points['y']}",
                length=f"{f.fft_length['x']} × {f.fft_length['y']}")


def buffer_text(b, text, number) -> str:
    """Puffer des Laufs: Karte, Stufe, schmalste Seite in m und Haushöhen, Risiko (Teil 3 B, creu 25.12.2026)."""
    wert = text("report.buffer.value", card=text(f"report.buffer.card.{b.card}"),
                level=number(b.level, 2) if b.level is not None else "–", side=text(f"report.buffer.side.{b.narrowest_side}"),
                m=number(b.narrowest_m, 1),
                heights=number(b.narrowest_building_heights, 2) if b.narrowest_building_heights is not None else "–")
    return wert + (" " + text("report.buffer.risk") if b.risk else "")


def edge_strip_text(e, text, number) -> str:
    """Schmaler Rand der Oberflächenrechnung: Rasen und Umgebung je Seite in m (Teil 4a-B, creu 25.12.2026)."""
    g, c = e.grass_m, e.context_m
    return text("report.edge_strip.value", west=number(g.west, 1), south=number(g.south, 1), east=number(g.east, 1),
                north=number(g.north, 1), west_context=number(c.west, 1), south_context=number(c.south, 1),
                east_context=number(c.east, 1), north_context=number(c.north, 1))


def radiation_limit_text(r, text, number) -> str:
    """Begrenzte Strahlung der Reihenkopie (fall.json antrieb_reihe.strahlung_begrenzt, creu 24.12.2026)."""
    teile = [text("report.radiation_limit.counts", limited=r.limited, hours=r.hours, negative=r.negative,
                  over=r.diffuse_over_global)]
    if r.classification == "no_location":
        teile.append(text("report.radiation_limit.no_location"))
    else:
        zeiten = ", ".join(r.large_times_utc) + (" " + text("report.radiation_limit.more", n=r.large_more) if r.large_more else "")
        teile.append(text("report.radiation_limit.large", minimal=r.minimal, large=r.large,
                          difference=number(r.large_max_difference_w_m2, 1) if r.large_max_difference_w_m2 is not None else "–",
                          times=zeiten or "–", location=text(f"report.radiation_limit.location.{r.location}")))
    return " ".join(teile)


def render(report: RunReport, language: str) -> str:
    if language not in LANGUAGES:
        raise ValueError(f"Unsupported report language: {language}")
    catalog = sprachmodul.laden(language)

    def text(key: str, **params) -> str:
        return escape(catalog[key].format_map(params))

    def number(value: float, precision: int = 6) -> str:
        display = f"{value:.{precision}f}".rstrip("0").rstrip(".")
        return display.replace(".", ",") if language == "de" else display

    def time_cell(value, field, sample) -> str:
        reason = sample.time.missing.get(field)
        if reason is not None:
            return f"<td title='{text(f'report.reason.{reason}')}'>{text('report.not_available')}</td>"
        display = number(value) if isinstance(value, float) else value.isoformat()
        return f"<td>{escape(display)}</td>"

    def term(key, value):
        return f"<dt>{text(key)}</dt><dd>{value}</dd>"

    run = report.run
    title = text("report.title", case_id=run.case_id)
    parts = [
        f'<!doctype html><html lang="{language}"><head><meta charset="utf-8"><title>{title}</title>',
        "<style>body{font:16px system-ui;margin:2rem}table{border-collapse:collapse}"
        "td,th{padding:.3rem;text-align:left;border-bottom:1px solid #ccc}dd{margin-bottom:.35rem}</style>",
        f"</head><body><h1>{title}</h1><dl>",
        term("report.mode", text(f"report.mode.{run.case.mode}")),
        term("report.version", str(report.report_version)),
        term("report.issued", escape(report.created_at_utc.isoformat())),
        term("report.build_origin", escape(run.case.origin_utc.isoformat()) if run.case.origin_utc else text("report.not_available")),
        term("report.recipe", str(run.case_recipe.version) if run.case_recipe else text("report.reason.recipe_missing")),
        *([term("report.wind_rule", wind_rule_text(run.case.wind_rule, text))] if run.case.wind_rule else []),
        *([term("report.radiation_limit", radiation_limit_text(run.case.radiation_limit, text, number))]
          if run.case.radiation_limit else []),
        *([term("report.palm_build", text("report.palm_build.value", configuration=run.case.palm_build.configuration,
                                           level=run.case.palm_build.level, options=run.case.palm_build.options))]
          if run.case.palm_build else []),
        *([term("report.fft_adjustment", fft_adjustment_text(run.case.fft_adjustment, text))]
          if run.case.fft_adjustment else []),
        *([term("report.pressure_solver", pressure_solver_text(run.case.pressure_solver, text))]
          if run.case.pressure_solver else []),
        *([term("report.buffer", buffer_text(run.case.buffer_choice, text, number))] if run.case.buffer_choice else []),
        *([term("report.edge_strip", edge_strip_text(run.case.edge_strip, text, number))] if run.case.edge_strip else []),
        *([term("report.series_tags", escape(", ".join(run.case.series_tags)))] if run.case.series_tags else []),
        *([term("report.generator_missing", text("report.generator_missing.value"))]
          if run.case.generator_correction_missing else []),
        *([term("report.boundary_correction_missing", text("report.boundary_correction_missing.value"))]
          if run.case.boundary_correction_missing else []),
        "</dl>",
    ]
    if report.run_sheet is not None:
        parts.append(render_sheet(report.run_sheet, language, text, number))
    if run.case_recipe is not None and run.case_recipe.palm_parameters:
        parts.append(f"<h2>{text('ui.palm.title')}</h2><dl>")
        for key, value in run.case_recipe.palm_parameters.items():
            parts.append(term(f"ui.palm.parameter.{key}", escape(json.dumps(value, ensure_ascii=False))))
        parts.append("</dl>")
    parts.append(f"<h2>{text('report.metrics')}</h2>")
    sources = {run.case.source.path: run.case.source}
    if run.case_recipe is not None:
        sources[run.case_recipe.source.path] = run.case_recipe.source
    units = {"time_s": text("report.unit.seconds"), "local_time_h": text("report.unit.hours"),
             "averaging": text("report.unit.seconds")}
    for key in QUANTITIES:
        metric = getattr(report.metrics.quantities, key)
        if metric is None:
            continue
        for source in (metric.output, metric.core_mask):
            sources[source.path] = source
        height = text(f"report.height.{metric.height_reference}", height=number(getattr(metric, "height_m", None) or 0))
        description = f"{text(f'report.temporal.{metric.time_aggregation}')} · {text('report.area.core')} · {height}"
        origin = metric.times[0].time.axis_origin_utc
        parts.extend((
            f'<section id="quantity-{key}"><h3>{text(QUANTITY_TITLE_KEYS[key])} '
            f'({text("report.unit.m_s" if getattr(metric, "unit", "degC") == "m_s" else "report.unit.degc")})</h3>',
            f"<p>{description}</p><dl>",
            term("report.axis_origin", escape(origin.isoformat()) if origin else text("report.not_available")),
        ))
        inputs = getattr(metric, "inputs", None)
        if inputs is None:
            parts.append(term("report.variable", f"<code>{escape(metric.variable)}</code> · {escape(metric.output.path)}"))
        else:
            method = text(f"report.method.{metric.method}")
            if metric.algorithm is not None:
                method += " · " + text(f"report.algorithm.{metric.algorithm}")
            if getattr(metric, "mask_times", None) is not None:
                method += " · " + text("report.mask_times", used=metric.mask_times.used, total=metric.mask_times.total)
            listed = "<br>".join(
                f"<code>{escape(item.variable)}</code>"
                + (f"[{item.level_index}]" if item.level_index is not None else "") + f" · {escape(item.source.path)}"
                for item in inputs)
            parts.extend((term("report.method", method), term("report.inputs", listed)))
            for item in inputs:
                sources[item.source.path] = item.source
        averaged = metric.time_aggregation == "mean"
        columns = (*COLUMNS[:4], "averaging", *COLUMNS[4:]) if averaged else COLUMNS
        headings = [text(f"report.column.{column}") + (f" ({units[column]})" if column in units else "")
                    for column in columns]
        parts.append("</dl><table><thead><tr>" + "".join(f"<th>{label}</th>" for label in headings) + "</tr></thead><tbody>")
        for sample in metric.times:
            parts.append(
                f"<tr><td>{sample.index}</td>"
                + time_cell(sample.time.time_s, "time_s", sample)
                + time_cell(sample.time.timestamp_utc, "timestamp_utc", sample)
                + time_cell(sample.time.local_time_h, "local_time_h", sample)
            )
            if averaged:
                window = sample.averaging
                if window is None:
                    reason = text(f"report.reason.{sample.averaging_reason}")
                    parts.append(f"<td title='{reason}'>{text('report.not_available')}</td>")
                else:
                    evidence = text(f"report.averaging_basis.{window.basis}")
                    interval = f"{number(window.start_time_s)} – {number(window.end_time_s)}"
                    parts.append(f"<td title='{evidence}'>{interval}</td>")
                    sources[window.source.path] = window.source
            stats = sample.statistics
            if stats is None:
                parts.append(f"<td>0</td><td colspan='6'>{text('report.reason.no_valid_cells')}</td></tr>")
            else:
                values = (stats.min, stats.p5, stats.mean, stats.median, stats.p95, stats.max)
                parts.append(f"<td>{stats.cell_count}</td>" + "".join(f"<td>{number(value)}</td>" for value in values) + "</tr>")
        parts.append("</tbody></table></section>")
    if report.metrics.unavailable:
        parts.append(f"<h3>{text('report.missing_quantities')}</h3><ul>")
        for key, reason in report.metrics.unavailable.items():
            parts.append(f"<li>{text(QUANTITY_TITLE_KEYS[key])} – {text(f'report.reason.{reason}')}</li>")
        parts.append("</ul>")
    parts.append(f"<h2>{text('report.limitations')}</h2><ul>")
    parts.extend(f"<li>{text(f'report.limitation.{code}')}</li>" for code in report.limitations)
    parts.append(
        f"</ul><h2>{text('report.sources')}</h2><table><thead><tr><th>{text('report.file')}</th>"
        f"<th>{text('report.sha256')}</th></tr></thead><tbody>"
    )
    parts.extend(f"<tr><td>{escape(source.path)}</td><td><code>{source.sha256}</code></td></tr>"
                 for source in sources.values())
    if report.run_sheet is not None:
        for source in report.run_sheet.sources:
            if source.context == "job" and source.path in sources:
                continue
            root = text(f"report.sheet.context.{source.context}")
            parts.append(f"<tr><td>{root} · {escape(source.path)}</td><td><code>{source.sha256}</code></td></tr>")
    parts.append("</tbody></table></body></html>")
    return "\n".join(parts) + "\n"


def report_directory(data_root: Path) -> Path:
    configured = os.environ.get("KC_REPORTS")
    return Path(configured).expanduser() if configured else data_root / "berichte"


def report_files(bundle: Path) -> dict[str, Path]:
    return {extension: bundle / f"{bundle.name}.{extension}"
            for extension in ("json", "de.html", "en.html", "sha256")}


def published_report(directory: Path, case_id: str) -> Path | None:
    """Newest complete bundle with a supported schema, ordered by schema and revision."""
    if not re.fullmatch(CASE_ID, case_id):
        return None
    pattern = re.compile(rf"{case_id}_report_v([1-9][0-9]*)_r([1-9][0-9]*)")
    candidates = []
    for bundle in directory.glob(f"{case_id}_report_v*_r*"):
        version = pattern.fullmatch(bundle.name)
        if not version or not bundle.is_dir() or bundle.is_symlink():
            continue
        schema, revision = map(int, version.groups())
        if schema <= SCHEMA_VERSION and all(path.is_file() and not path.is_symlink()
                                            for path in report_files(bundle).values()):
            candidates.append((schema, revision, bundle))
    return max(candidates)[2] if candidates else None


def bundle_version(bundle: Path) -> tuple[int, int]:
    """Schemaversion und Fassung aus einem bereits ausgewählten Paketnamen."""
    _, schema, revision = bundle.name.rsplit("_", 2)
    return int(schema[1:]), int(revision[1:])


def report_for_run(data_root: Path, case_id: str, archive: Path) -> Path | None:
    """Jüngste vollständige Fassung aus Ergebnisarchiv und Publikationsordner."""
    archived = None
    if archive.resolve().is_relative_to(data_root.resolve()) and (archive / "ablage.json").is_file():
        archived = published_report(archive / "berichte", case_id)
    published = published_report(report_directory(data_root), case_id)
    return max((bundle for bundle in (archived, published) if bundle is not None),
               key=bundle_version, default=None)


def read_verified_report_files(bundle: Path) -> dict[str, bytes]:
    """Read a snapshot and verify the bytes that will be delivered."""
    files = report_files(bundle)
    contents = {extension: path.read_bytes() for extension, path in files.items()}
    manifest = contents["sha256"].decode("ascii").splitlines()
    expected = [f"{sha256_bytes(contents[extension]).hexdigest()}  {path.name}" for extension, path in files.items()
                if extension != "sha256"]
    if sorted(manifest) != sorted(expected):
        raise ValueError(f"Prüfsummen des Einzelberichts {bundle.name} stimmen nicht überein")
    try:
        report = RunReport.model_validate_json(contents["json"])
    except ValidationError as exc:
        raise ValueError(f"Einzelbericht {bundle.name} enthält ungültige Berichtsdaten") from exc
    stem = f"{report.run.case_id}_report_v{report.schema_version}_r{report.report_version}"
    if stem != bundle.name:
        raise ValueError(f"Fallkennung oder Version des Einzelberichts {bundle.name} stimmt nicht überein")
    return contents


def verify_report_files(bundle: Path) -> dict[str, Path]:
    read_verified_report_files(bundle)
    return report_files(bundle)


def create_report(job: Path, case_id: str, output_dir: Path, *, report_version: int = 1) -> Path:
    if not re.fullmatch(CASE_ID, case_id) or report_version < 1:
        raise ValueError("Expected a valid case ID and positive report version")
    sources = JobSources(job)
    output_dir = output_dir.resolve()
    if output_dir.is_relative_to(sources.job):
        raise ValueError("Report output must be outside the source job directory")
    stem = f"{case_id}_report_v{SCHEMA_VERSION}_r{report_version}"
    target = output_dir / stem
    if target.exists():
        raise FileExistsError(target)
    check_catalogs()
    report = collect(sources, case_id, report_version)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir) as staging:
        bundle = Path(staging) / stem
        bundle.mkdir()
        data_path = bundle / f"{stem}.json"
        data_path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
        saved = RunReport.model_validate_json(data_path.read_bytes())
        files = [data_path]
        for language in LANGUAGES:
            html_path = bundle / f"{stem}.{language}.html"
            html_path.write_text(render(saved, language), encoding="utf-8")
            files.append(html_path)
        manifest = "".join(f"{sha256(path)}  {path.name}\n" for path in files)
        (bundle / f"{stem}.sha256").write_text(manifest, encoding="utf-8")
        sources.verify()
        bundle.rename(target)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id")
    parser.add_argument("--jobs", type=Path, default=ablage.jobs())
    parser.add_argument("--output-dir", type=Path, default=report_directory(ablage.wurzel()),
                        help="publication directory (default: KC_REPORTS or KC_DATEN/berichte)")
    parser.add_argument("--report-version", type=int, default=1)
    args = parser.parse_args(argv)
    if not re.fullmatch(CASE_ID, args.case_id):
        parser.error("Invalid case ID")
    try:
        target = create_report(args.jobs / args.case_id, args.case_id, args.output_dir,
                               report_version=args.report_version)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
