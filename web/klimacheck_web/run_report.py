"""Create the versioned, bilingual single-run report in a separate output directory."""

from __future__ import annotations

import argparse
import re
import tempfile
from html import escape
from pathlib import Path
from typing import get_args

from . import sprachmodul
from .report_data import CASE_ID, JobSources, RunReport, TimeIssue, collect, sha256

from klimacheck_core import ablage


LANGUAGES = ("de", "en")
COLUMNS = ("index", "time_s", "timestamp_utc", "local_time_h", "cell_count", "min", "p5", "mean", "median", "p95", "max")
TEXT_KEYS = {
    "quantity.tsurf.title", "report.title", "report.mode", "report.recipe", "report.version",
    "report.issued", "report.metrics", "report.sources", "report.limitations", "report.mode.surface",
    "report.mode.les", "report.temporal.instantaneous", "report.height.surface", "report.area.core",
    "report.unit.degc", "report.unit.seconds", "report.unit.hours", "report.file", "report.axis_origin",
    "report.build_origin", "report.variable", "report.sha256", "report.not_available",
    "report.limitation.surface_mode_relative_only", "report.limitation.metrics_core_area_output_height",
    "report.reason.recipe_missing", "report.reason.no_valid_cells",
} | {f"report.column.{key}" for key in COLUMNS} | {f"report.reason.{key}" for key in get_args(TimeIssue)}


def check_catalogs() -> None:
    catalogs = {language: sprachmodul.laden(language) for language in LANGUAGES}
    for key in sorted(TEXT_KEYS):
        for language, catalog in catalogs.items():
            if key not in catalog or not catalog[key].strip():
                raise ValueError(f"Missing report text: {language}/{key}")
        if sprachmodul.platzhalter(catalogs["de"][key]) != sprachmodul.platzhalter(catalogs["en"][key]):
            raise ValueError(f"Report text placeholders differ: {key}")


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
    metric = report.metrics.quantities.tsurf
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
        f"</dl><h2>{text('report.metrics')}</h2>",
        f"<h3>{text('quantity.tsurf.title')} ({text('report.unit.degc')})</h3>",
        f"<p>{text('report.temporal.instantaneous')} · {text('report.area.core')} · {text('report.height.surface')}</p>",
        "<dl>",
    ]
    origin = metric.times[0].time.axis_origin_utc
    parts.append(term("report.axis_origin", escape(origin.isoformat()) if origin else text("report.not_available")))
    parts.append(term("report.variable", escape(metric.variable)))
    units = {"time_s": text("report.unit.seconds"), "local_time_h": text("report.unit.hours")}
    headings = [text(f"report.column.{key}") + (f" ({units[key]})" if key in units else "") for key in COLUMNS]
    parts.append("</dl><table><thead><tr>" + "".join(f"<th>{label}</th>" for label in headings) + "</tr></thead><tbody>")
    for sample in metric.times:
        stats = sample.statistics
        parts.append(
            f"<tr><td>{sample.index}</td>"
            + time_cell(sample.time.time_s, "time_s", sample)
            + time_cell(sample.time.timestamp_utc, "timestamp_utc", sample)
            + time_cell(sample.time.local_time_h, "local_time_h", sample)
        )
        if stats is None:
            parts.append(f"<td>0</td><td colspan='6'>{text('report.reason.no_valid_cells')}</td></tr>")
        else:
            values = (stats.min, stats.p5, stats.mean, stats.median, stats.p95, stats.max)
            parts.append(f"<td>{stats.cell_count}</td>" + "".join(f"<td>{number(value)}</td>" for value in values) + "</tr>")
    parts.append(f"</tbody></table><h2>{text('report.limitations')}</h2><ul>")
    parts.extend(f"<li>{text(f'report.limitation.{code}')}</li>" for code in report.limitations)
    parts.append(
        f"</ul><h2>{text('report.sources')}</h2><table><thead><tr><th>{text('report.file')}</th>"
        f"<th>{text('report.sha256')}</th></tr></thead><tbody>"
    )
    sources = [run.case.source, metric.output, metric.core_mask]
    if run.case_recipe is not None:
        sources.append(run.case_recipe.source)
    parts.extend(f"<tr><td>{escape(source.path)}</td><td><code>{source.sha256}</code></td></tr>" for source in sources)
    parts.append("</tbody></table></body></html>")
    return "\n".join(parts) + "\n"


def create_report(job: Path, case_id: str, output_dir: Path, *, report_version: int = 1) -> Path:
    if not re.fullmatch(CASE_ID, case_id) or report_version < 1:
        raise ValueError("Expected a valid case ID and positive report version")
    sources = JobSources(job)
    output_dir = output_dir.resolve()
    if output_dir.is_relative_to(sources.job):
        raise ValueError("Report output must be outside the source job directory")
    stem = f"{case_id}_report_v1_r{report_version}"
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
    parser.add_argument("--output-dir", type=Path, required=True)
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
