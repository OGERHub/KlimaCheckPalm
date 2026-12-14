#!/usr/bin/env python3
"""MOF-sapflow-Laubstreu-Profil in Standortpaket, ENVI-met-INX und EDB übernehmen.

Erhält Wiese (Materialcode 3) und Farn-/Krautschicht (101). Das neue ENVI-met-
Profil verweist auf dieselben Lehm-Soil-IDs wie das vorhandene Lehmprofil.
Vorgabewerte stammen ausschließlich aus PALM 25.10.1, bare soil / medium.

Eingaben und Aufruf stehen in docs/werkzeuge.md. Ohne --anwenden wird nur geprüft.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import rasterio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envimet_inx  # noqa: E402

MATERIAL_CODE = 102
ALT_CODE = 12
PROFILE_ID = "0100LS"
BASE_PROFILE_ID = "0100LO"
PROFILE_NAME = "MOF Laubstreu auf Lehm"
SOIL_ID = "HLOAM1"
# PALM bare soil (vegetation_type 1) aus der Materialdatenbank (ADR 0006, Entscheidung 9)
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core import materialbestand  # noqa: E402
ALBEDO = materialbestand.wert("palm:vegetation_pars:1", "albedo")
EMISSIVITY = materialbestand.wert("palm:vegetation_pars:1", "emissivitaet")
Z0_M = materialbestand.wert("palm:vegetation_pars:1", "z0m")


def _materialien(paket: Path) -> tuple[np.ndarray, dict]:
    with rasterio.open(paket / "boden_code.tif") as src:
        codes = src.read(1)
        geo = src.transform
        crs = src.crs
    if crs is None or crs.to_epsg() != 25832 or geo.b != 0 or geo.d != 0:
        raise ValueError("boden_code.tif muss ein ungedrehtes Raster in EPSG:25832 sein")
    if abs(geo.a - 1.0) > 1e-8 or abs(geo.e + 1.0) > 1e-8:
        raise ValueError("MOF-Laubstreu-Zuordnung verlangt 1-m-Zellen")
    meta_path = paket / "materialien.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {"boden": {}}
    boden = meta.setdefault("boden", {})
    key = str(MATERIAL_CODE)
    expected = {
        "name": "Laubstreu auf Lehm", "art": "vegetation", "vegetation_type": 1,
        "soil_type": 2, "albedo": ALBEDO, "emissivity": EMISSIVITY, "z0": Z0_M,
        "herkunft": "PALM 25.10.1, vegetation_type 1 (bare soil / medium); Modellproxy für die optischen und aerodynamischen Oberflächenparameter. Keine Messung der Laubstreu.",
        "parameter_quellen": {
            "albedo": {"wert": ALBEDO, "einheit": "1", "quelle": f"PALM 25.10.1 bare soil / medium, albedo {ALBEDO} (Materialdatenbank palm:vegetation_pars:1)", "geltungsbereich": "kurzwellige Oberflächenalbedo der kartierten Laubstreuzellen; Modellproxy"},
            "emissivity": {"wert": EMISSIVITY, "einheit": "1", "quelle": f"PALM 25.10.1 bare soil / medium, emissivity {EMISSIVITY} (Materialdatenbank palm:vegetation_pars:1)", "geltungsbereich": "langwelliger Emissionsgrad der kartierten Laubstreuzellen; Modellproxy"},
            "z0": {"wert": Z0_M, "einheit": "m", "quelle": "PALM 25.10.1 vegetation_type 1, vegetation_pars z0", "geltungsbereich": "aerodynamische Rauigkeitslänge der kartierten Laubstreuzellen; Modellvorgabe als Proxy"},
            "soil_type": {"wert": 2, "einheit": "PALM-Klassencode", "quelle": "PALM 25.10.1 bare soil / medium", "geltungsbereich": "mineralischer Lehm unter der Auflage"},
        },
    }
    if key in boden and boden[key] != expected:
        raise ValueError(f"Materialcode {MATERIAL_CODE} ist bereits anders belegt")
    boden[key] = expected
    changed = codes == ALT_CODE
    if not changed.any() and not np.any(codes == MATERIAL_CODE):
        raise ValueError(f"Weder Altcode {ALT_CODE} noch Laubstreu-Code {MATERIAL_CODE} im Raster")
    if not np.any(codes == 3) or not np.any(codes == 101):
        raise ValueError("Test-/MOF-Raster muss Wiese (3) und Farn-/Krautschicht (101) getrennt enthalten")
    codes = codes.copy()
    codes[changed] = MATERIAL_CODE
    return codes, {"json": meta, "transform": geo, "crs": crs, "changed": int(changed.sum())}


def _inx_text(path: Path, codes: np.ndarray, transform, *, inx_epsg: int | None = None) -> str:
    model = envimet_inx.lies(path)
    epsg = model.epsg if model.epsg is not None else inx_epsg
    if epsg is None:
        raise ValueError(f"{path}: INX enthält keinen EPSG-Code. Bestätigten Raumbezug mit --inx-epsg angeben")
    if epsg not in (25832, 32632):
        raise ValueError(f"{path}: UTM-32N-Raumbezug EPSG:{epsg} ist für das MOF-Gitter nicht unterstützt")
    if model.rotation != 0 or (model.ny, model.nx) != codes.shape:
        raise ValueError(f"{path}: INX-Gitter passt nicht zum Standortpaket")
    x0, y0 = transform.c, transform.f + codes.shape[0] * transform.e
    # Das MOF-Paket wurde aus derselben Referenz-INX ohne Verschiebung der Zellachsen gebaut.
    # Die Zuordnung erfolgt auf diesem gemeinsamen Modellgitter. Keine KBS-Umetikettierung.
    if abs(model.dx - transform.a) > 1e-7 or abs(model.dy + transform.e) > 1e-7 \
            or abs(model.x0 - x0) > 0.01 or abs(model.y0 - y0) > 0.01:
        raise ValueError(f"{path}: INX-Ursprung/Zellgröße passt nicht zum Materialraster")
    if "ID_soilprofile" not in model.raster:
        raise ValueError(f"{path}: soils2D/ID_soilprofile fehlt")
    profile = np.array(model.raster["ID_soilprofile"], dtype=object)  # Süd nach Nord
    # Rasterdatei beginnt im Norden; ENVI-met-INX-Matrix wird ebenfalls Nord nach Süd geschrieben.
    mask = codes[::-1] == MATERIAL_CODE
    if not mask.any():
        raise ValueError(f"{path}: keine Laubstreuzellen")
    profile[mask] = PROFILE_ID
    # ENVI-met verwendet auch Tags wie <3Dplants>. Das ENVI-met-Dokument unverändert lassen
    # und nur den Inhalt der geprüften Bodenprofilmatrix ersetzen.
    text = path.read_bytes().decode("utf-8")
    treffer = list(re.finditer(r"<ID_soilprofile\b[^>]*>(.*?)</ID_soilprofile>", text, re.DOTALL))
    if len(treffer) != 1:
        raise ValueError(f"{path}: erwartet genau eine ID_soilprofile-Matrix")
    anfang, ende = treffer[0].span(1)
    umbruch = "\r\n" if "\r\n" in treffer[0][1] else "\n"
    matrix = umbruch + umbruch.join(",".join(row) for row in profile[::-1]) + umbruch
    return text[:anfang] + matrix + text[ende:]


def _xml_edb_text(path: Path) -> str:
    tree = ET.parse(path)
    root = tree.getroot()
    profile = next((e for e in root.findall("PROFILE") if e.findtext("ID", "").strip() == PROFILE_ID), None)
    if profile is None:
        basis = next((e for e in root.findall("PROFILE") if e.findtext("ID", "").strip() == BASE_PROFILE_ID), None)
        if basis is None:
            raise ValueError(f"{path}: Lehmprofil {BASE_PROFILE_ID} fehlt")
        profile = copy.deepcopy(basis)
        profile.find("ID").text = PROFILE_ID
        profile.find("Description").text = PROFILE_NAME
        if profile.find("Group") is not None:
            profile.find("Group").text = "MOF-sapflow | PALM-Modellproxy"
        root.append(profile)
    _xml_set(profile, "z0_Length", Z0_M)
    _xml_set(profile, "Albedo", ALBEDO)
    _xml_set(profile, "Emissivität", EMISSIVITY)
    if [s.strip() for s in profile.findtext("soilprofil", "").split(",")] != [SOIL_ID] * 19:
        raise ValueError(f"{path}: Lehmprofil verwendet nicht ausschließlich {SOIL_ID} in 19 Schichten")
    return "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + ET.tostring(root, encoding="unicode") + "\n"


def _xml_set(element, tag, value):
    node = element.find(tag)
    if node is None:
        node = ET.SubElement(element, tag)
    node.text = f"{value:g}"


def _json_edb_text(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    container = data.get("envimetDatafile")
    if not isinstance(container, dict) or not isinstance(container.get("soilProfiles"), list):
        raise ValueError(f"{path}: JSON-EDB-Struktur envimetDatafile.soilProfiles fehlt")
    profiles = container["soilProfiles"]
    profile = next((p for p in profiles if p.get("id") == PROFILE_ID), None)
    if profile is None:
        basis = next((p for p in profiles if p.get("id") == BASE_PROFILE_ID), None)
        if basis is None:
            raise ValueError(f"{path}: Lehmprofil {BASE_PROFILE_ID} fehlt")
        profile = dict(basis)
        profiles.append(profile)
    profile.update({"id": PROFILE_ID, "desc": PROFILE_NAME, "z0": Z0_M, "alb": ALBEDO, "eps": EMISSIVITY,
                    "grp": "MOF-sapflow | PALM model proxy"})
    soil_ids = profile.get("soilIds")
    if not isinstance(soil_ids, list) or len(soil_ids) != 19 or not all(x == SOIL_ID for x in soil_ids):
        raise ValueError(f"{path}: Lehmprofil verwendet nicht ausschließlich {SOIL_ID} in 19 Schichten")
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _atomar_schreiben(datei: Path, text: str | bytes):
    datei.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{datei.name}.", dir=datei.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            if datei.exists():
                os.fchmod(stream.fileno(), stat.S_IMODE(datei.stat().st_mode))
            stream.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        os.replace(temp_name, datei)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _static_uebertragen(pfad: Path, paket: Path, codes: np.ndarray, kopf: dict, transform):
    """Standortmaterialien in einen vorbereiteten, gepufferten PALM-Static-Driver eintragen."""
    from netCDF4 import Dataset
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
    from klimacheck_core.palm_treiber import FILL_F, SPEZ_PARS, pids_felder
    from klimacheck_core.standort import lade_katalog, lade_paket

    standort = lade_paket(paket)
    standort.boden_code = codes.copy()
    standort.materialien = kopf
    pids = pids_felder(standort, lade_katalog())["felder"]
    ny, nx = codes.shape
    dx = float(transform.a)
    x0, y0 = float(transform.c), float(transform.f + ny * transform.e)
    with Dataset(pfad, "r+") as nc:
        if abs(float(getattr(nc, "rotation_angle", 0.0))) > 1e-7:
            raise ValueError(f"{pfad}: gedrehter PALM-Treiber; MOF-Gitter ist ungedreht")
        zelle_x = float(nc["x"][1] - nc["x"][0]); zelle_y = float(nc["y"][1] - nc["y"][0])
        if abs(zelle_x - dx) > 1e-7 or abs(zelle_y - dx) > 1e-7:
            raise ValueError(f"{pfad}: Zellgröße passt nicht zum Standortpaket")
        col = round((x0 - float(nc.origin_x)) / dx)
        row = round((y0 - float(nc.origin_y)) / dx)
        if abs(float(nc.origin_x) + col * dx - x0) > 0.01 or abs(float(nc.origin_y) + row * dx - y0) > 0.01:
            raise ValueError(f"{pfad}: Gitterursprung ist nicht zellgleich zum Standortpaket")
        if row < 0 or col < 0 or row + ny > len(nc.dimensions["y"]) or col + nx > len(nc.dimensions["x"]):
            raise ValueError(f"{pfad}: Standortpaket liegt außerhalb des vorbereiteten Static-Drivers")
        required = ("vegetation_type", "soil_type", "surface_fraction")
        if any(name not in nc.variables for name in required):
            raise ValueError(f"{pfad}: Pflichtfelder fehlen: {required}")
        names = [*required, "pavement_type", "water_type", *SPEZ_PARS]
        for name in names:
            if name not in pids:
                continue
            values = np.asarray(pids[name])
            if name not in nc.variables:
                spec = SPEZ_PARS.get(name)
                if spec is None and name in ("pavement_type", "water_type"):
                    nc.createVariable(name, "i1", ("y", "x"), fill_value=-127)
                    spec = None
                elif spec is None:
                    raise ValueError(f"{pfad}: Zielfeld {name} fehlt")
                if spec is None:
                    nc.variables[name][row:row + ny, col:col + nx] = values
                    continue
                dtype, fill, dims = spec
                for axis, size in zip(dims, values.shape):
                    if axis in ("x", "y", "zsoil") or axis in nc.dimensions:
                        continue
                    nc.createDimension(axis, size)
                    idx = nc.createVariable(axis, "i4", (axis,)); idx[:] = np.arange(size)
                nc.createVariable(name, dtype, dims, fill_value=fill)
            nc.variables[name][..., row:row + ny, col:col + nx] = values


def vorbereiten(paket: Path, inx59: list[Path], db59: list[Path], inx60: list[Path], db60: list[Path],
                statics: list[Path], anwenden=False, *, inx_epsg: int | None = None):
    codes, meta = _materialien(paket)
    if not (len(inx59) == len(db59) == len(inx60) == len(db60) == len(statics) == 3):
        raise ValueError("Für drei Szenarien je drei INX-, Static-Driver- und EDB-Dateien je Version angeben")
    ausgaben = {}
    for datei in inx59 + inx60:
        ausgaben[datei] = _inx_text(datei, codes, meta["transform"], inx_epsg=inx_epsg)
    for datei in db59:
        ausgaben[datei] = _xml_edb_text(datei)
    for datei in db60:
        ausgaben[datei] = _json_edb_text(datei)
    # Erst alle Treiber in Kopien bearbeiten. Bei einem fehlerhaften Treiber bleiben alle
    # Eingaben intakt, und der Prüflauf prüft dieselben Felder wie der Schreibaufruf.
    with tempfile.TemporaryDirectory(prefix="mof-laubstreu-static-") as kopien:
        for i, datei in enumerate(statics):
            kopie = Path(kopien) / str(i)
            shutil.copyfile(datei, kopie)
            try:
                _static_uebertragen(kopie, paket, codes, meta["json"], meta["transform"])
            except ValueError as fehler:
                raise ValueError(str(fehler).replace(str(kopie), str(datei))) from fehler
            if anwenden:
                ausgaben[datei] = kopie.read_bytes()
    ausgaben[paket / "materialien.json"] = json.dumps(meta["json"], ensure_ascii=False, indent=2) + "\n"
    with rasterio.open(paket / "boden_code.tif") as src:
        profile = src.profile.copy()
        raster = codes.copy()
    with rasterio.MemoryFile() as mem:
        with mem.open(**profile) as dst:
            dst.write(raster, 1)
        raster_bytes = mem.read()
    ausgaben[paket / "boden_code.tif"] = raster_bytes
    print(f"Laubstreuzellen: {meta['changed']}; Wiese-Code 3 und Kraut-Code 101 bleiben unverändert.")
    print(f"Profil-ID ENVI-met: {PROFILE_ID}; darunter unverändert {SOIL_ID} in 19 Schichten.")
    if inx_epsg is not None:
        print(f"INX-Quellbezug für Dateien ohne EPSG-Code: EPSG:{inx_epsg}.")
    print(f"PALM-Proxy: albedo={ALBEDO}, emissivity={EMISSIVITY}, z0={Z0_M} m, soil_type=2.")
    print(f"Geprüfte Ausgabedateien: {len(ausgaben)}")
    if anwenden:
        for path, text in ausgaben.items():
            _atomar_schreiben(path, text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--paket", type=Path, required=True)
    ap.add_argument("--inx59", type=Path, nargs=3, required=True)
    ap.add_argument("--db59", type=Path, nargs=3, required=True)
    ap.add_argument("--inx60", type=Path, nargs=3, required=True)
    ap.add_argument("--db60", type=Path, nargs=3, required=True)
    ap.add_argument("--inx-epsg", type=int, help="bestätigter Raumbezug für INX-Dateien ohne EPSG-Code")
    ap.add_argument("--static", type=Path, nargs=3, required=True, help="vorbereitete PALM-Static-Driver für die drei Szenarien")
    ap.add_argument("--anwenden", action="store_true", help="alle geprüften Paket-, INX- und EDB-Dateien ändern")
    a = ap.parse_args(argv)
    vorbereiten(a.paket, a.inx59, a.db59, a.inx60, a.db60, a.static, a.anwenden, inx_epsg=a.inx_epsg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
