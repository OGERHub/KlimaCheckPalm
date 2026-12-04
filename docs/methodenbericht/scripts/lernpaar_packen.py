#!/usr/bin/env python3
"""Package a compact, lossless teaching subset from the audited Steinmühle runs."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from netCDF4 import Dataset


PROJECT = "opendata_steinmuehle"
BASE = "kc_opendata_steinmuehle_ist_ofl_3"
INTERVENTION = "kc_opendata_steinmuehle_dc_entsiegelung_ofl_3"
FRAMES = [29, 33, 37, 41, 45, 47]
FIELDS = {
    "xy": ("tsurf*_xy", "theta_xy", "q_xy", "u_xy", "v_xy",
           "shf*_xy", "qsws*_xy", "rad_net*_xy", "ghf*_xy"),
    "3d": ("rtm_mrt",),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def copy_metadata(source, target):
    """Use archive-relative references without publishing machine-specific paths."""
    original = source.read_bytes()
    metadata = json.loads(original)
    replacements = {"quelle": f"Daten/projekte/{PROJECT}/paket"}
    if metadata.get("szenario") is not None:
        replacements["szenario"] = f"Daten/projekte/{PROJECT}/varianten/dc_entsiegelung.json"
    changed = {}
    for field, portable in replacements.items():
        if field not in metadata:
            raise ValueError(f"Missing archived metadata field: {field}")
        if metadata[field] != portable:
            metadata[field] = portable
            changed[field] = portable
    target.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"original_sha256": hashlib.sha256(original).hexdigest(),
            "subset_sha256": digest(target), "path_base": "archive_root",
            "portable_paths": changed}


def subset(source, target, fields):
    with Dataset(source) as src, Dataset(target, "w") as dst:
        dst.setncatts({k: src.getncattr(k) for k in src.ncattrs()})
        dst.setncattr("klimacheck_original_output_indices", FRAMES)
        for name, dim in src.dimensions.items():
            dst.createDimension(name, len(FRAMES) if name == "time" else len(dim))
        for name, original in src.variables.items():
            timed = "time" in original.dimensions
            if timed and name != "time" and name not in fields:
                continue
            original.set_auto_maskandscale(False)
            attrs = {k: original.getncattr(k) for k in original.ncattrs()}
            fill = attrs.pop("_FillValue", None)
            new = dst.createVariable(name, original.dtype, original.dimensions,
                                     compression="zlib", fill_value=fill)
            new.set_auto_maskandscale(False)
            new.setncatts(attrs)
            new[:] = original[FRAMES] if timed else original[:]


def copy_case(source, dest, case):
    original = source / case
    if not (original / "FERTIG").is_file():
        raise ValueError(f"{case} is not complete")
    job = dest / "JOBS" / case
    for folder in ("INPUT", "OUTPUT"):
        (job / folder).mkdir(parents=True, exist_ok=True)
    records = {}
    for name in (f"{case}_fall.json", f"{case}_kern.npy", f"{case}_antrieb.json",
                 f"INPUT/{case}_static", f"INPUT/{case}_p3d"):
        if name == f"{case}_fall.json":
            records[name] = copy_metadata(original / name, job / name)
        else:
            shutil.copyfile(original / name, job / name)
            records[name] = {"original_sha256": digest(original / name),
                             "subset_sha256": digest(job / name)}
    for kind, fields in FIELDS.items():
        name = f"{case}_{kind}.000.nc"
        raw = original / "OUTPUT" / name
        target = job / "OUTPUT" / name
        subset(raw, target, fields)
        records[name] = {"original_sha256": digest(raw), "subset_sha256": digest(target),
                         "original_frames": FRAMES, "time_dependent_fields": fields}
    (job / "FERTIG").touch()
    return records


def build(jobs, daten, folder):
    original = daten / "projekte" / PROJECT / "paket"
    project = folder / "Daten" / "projekte" / PROJECT
    for name in ("paket", "varianten"):
        (project / name).mkdir(parents=True)
    for name in ("boden_code.tif", "herkunft.tif", "gebaeude_hoehe_m.tif",
                 "gebaeude.gpkg", "baeume.gpkg"):
        shutil.copyfile(original / name, project / "paket" / name)
    meta = json.loads((original / "paket.json").read_text(encoding="utf-8"))
    meta["export"].pop("geopackage", None)
    (project / "paket/paket.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (project / "projekt.json").write_text(
        json.dumps({"titel": "OpenData-Steinmühle – Lernbeispiel",
                    "varianten": [], "klima": [], "rechnung": []}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    shutil.copyfile(jobs / INTERVENTION / f"{INTERVENTION}_szenario.json",
                    project / "varianten/dc_entsiegelung.json")
    records = {case: copy_case(jobs, folder, case) for case in (BASE, INTERVENTION)}
    (folder / "AUSWAHL.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    notices = """# OpenData-Steinmühle – vorberechnetes Lernpaar

Die sechs Ausgabezeitpunkte und die angegebenen Variablen wurden aus den
beiden archivierten Läufen des Methodenberichts ausgewählt und verlustfrei
mit NetCDF-Kompression gespeichert. Der Zeitpunkt gegen 15 Uhr bleibt
enthalten. Das Archiv ist zur Ergebnisanalyse und als Lernbeispiel vorgesehen.
Eine vollständige Ausgabe oder ein direkt startbarer PALM-Job ist ein eigenes
Artefakt. AUSWAHL.json dokumentiert Originale, Indizes und Prüfsummen.
Die Felder quelle und gegebenenfalls szenario in den kopierten Laufmetadaten
verweisen relativ zur Wurzel dieses Archivs auf die enthaltenen Projektdateien.
Die Originaldateien bleiben unverändert. AUSWAHL.json nennt ihre SHA-256-Summen,
die Prüfsummen der portablen Fassungen und die geänderten Felder. Numerische
Eingaben, Rasterwerte und die ausgewählten Ergebnisfelder werden nicht geändert.

Daten aus dem Ordner Daten/projekte in KC_DATEN/projekte übernehmen.
Die beiden JOBS-Unterordner gehören in KC_JOBS. Auf bestehende Projekte und
Jobs abstimmen und nur in freie Zielpfade entpacken.

Die Standortgeometrie verwendet HVBG Hessen, INSPIRE 3D LoD2 (dl-de/zero-2-0).
© OpenStreetMap-Mitwirkende, ODbL 1.0, https://www.openstreetmap.org/copyright.
Flächen und Vegetation wurden in QGIS aufbereitet. Herkunft und Modellvorgaben
sind in paket.json und im Methodenbericht dokumentiert. Die Nutzungsrechte
des Standortpakets richten sich nach den Quelllizenzen.
"""
    (folder / "HERKUNFT.md").write_text(notices, encoding="utf-8")
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    (folder / "SHA256SUMS").write_text(
        "".join(f"{digest(path)}  {path.relative_to(folder).as_posix()}\n" for path in files), encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", required=True, type=Path)
    parser.add_argument("--daten", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="klimacheck-lernpaar-") as tmp:
        folder = Path(tmp)
        build(args.jobs, args.daten, folder)
        with zipfile.ZipFile(args.output, "x", compression=zipfile.ZIP_DEFLATED) as out:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    out.write(path, path.relative_to(folder))


if __name__ == "__main__":
    main()
