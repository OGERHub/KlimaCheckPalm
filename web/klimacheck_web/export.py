"""Export einer Simulation für QGIS: GeoTIFF je Größe (ein Band je Ausgabezeit), optional der Unterschied zu
einer zweiten Simulation, Messpunkte und Flächen mit Tagesgängen als GeoPackage, Stil je Raster als
QML-Datei gleichen Namens (QGIS lädt sie beim Hinzufügen der Ebene) und eine LIESMICH.txt.

Georeferenz: das Kerngitter der Simulation ist das Gitter des Standorts (Zeile 0 = Norden); die Lage kommt aus
dem Standortpaket (x0, y0, Zellgröße, Drehung, EPSG), bei gedrehtem Gitter als gedrehte Geotransformation.

  python3 -m klimacheck_web.export <fall> [--vergleich <fall>] [--ziel <ordner>] [--groessen utci tsurf …]
                                          [--zeit <index>]
Ohne --ziel: <KC_DATEN>/exporte/<fall>[_gegen_<vergleich>]_<zeitstempel>.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
from pathlib import Path

import numpy as np

from . import ergebnisse

KATALOG = Path(__file__).parent / "groessen.json"
FUELL = np.nan


def nullzeit(job: Path, fall: str) -> float:
    d = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    return float(d.get("zeit_null_ortszeit", (d.get("les_ortszeit") or [0])[0]))


def georeferenz(sp, fall: str, form: tuple[int, int]):
    """Affine (rasterio) und EPSG des Kerngitters aus dem Standort des Falls."""
    from rasterio.transform import Affine
    d = json.loads((sp.k.jobs / fall / f"{fall}_fall.json").read_text(encoding="utf-8"))
    s, _ = sp.standort(d["standort_id"])
    if tuple(s.form) != tuple(form):
        raise ValueError(f"{fall}: Kern {form} passt nicht zum Standort {s.form}; Lage unbekannt")
    t, z, ny = np.radians(s.drehung_grad), s.zelle, s.form[0]
    # x = x0 + u cos t + v sin t, y = y0 - u sin t + v cos t; u = Spalte · z, v = (ny - Zeile) · z
    return Affine(z * np.cos(t), -z * np.sin(t), s.x0 + ny * z * np.sin(t),
                  -z * np.sin(t), -z * np.cos(t), s.y0 + ny * z * np.cos(t)), s.epsg, s


def _uhr(h: float) -> str:
    h = h % 24
    m = int(round((h % 1) * 60))
    return f"{int(h) + (m == 60):02d}:{m % 60:02d}"


def qml(lo: float, hi: float, divergierend: bool, einheit: str) -> str:
    """Stil für QGIS: Pseudofarben mit fester Skala (Farben wie die Weboberfläche)."""
    farben = (["#2166ac", "#f7f7f7", "#b2182b"] if divergierend else
              ["#313695", "#4575b4", "#abd9e9", "#fee090", "#f46d43", "#a50026"])
    werte = np.linspace(lo, hi, len(farben))
    items = "\n".join(f'          <item alpha="255" value="{w:g}" label="{w:g} {einheit}" color="{f}"/>'
                      for w, f in zip(werte, farben))
    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology">
  <pipe>
    <rasterrenderer type="singlebandpseudocolor" band="1" opacity="1" classificationMin="{lo:g}" classificationMax="{hi:g}" nodataColor="">
      <rastershader>
        <colorrampshader colorRampType="INTERPOLATED" classificationMode="1" clip="0" minimumValue="{lo:g}" maximumValue="{hi:g}">
{items}
        </colorrampshader>
      </rastershader>
    </rasterrenderer>
  </pipe>
</qgis>
"""


def _tif(pfad: Path, baender: list[np.ndarray], namen: list[str], transform, epsg: int, tags: dict) -> None:
    import rasterio
    ny, nx = baender[0].shape
    with rasterio.open(pfad, "w", driver="GTiff", height=ny, width=nx, count=len(baender), dtype="float32",
                       crs=f"EPSG:{epsg}", transform=transform, nodata=FUELL, compress="deflate") as r:
        for i, (b, n) in enumerate(zip(baender, namen), 1):
            r.write(np.where(np.isfinite(b), b, FUELL).astype("float32"), i)
            r.set_band_description(i, n)
        r.update_tags(**{k: str(v) for k, v in tags.items()})


def _orte_geometrie(s, orte: list[dict]):
    from shapely.geometry import Point, Polygon
    from klimacheck_core.standort import modell_zu_welt
    z, ny = s.zelle, s.form[0]
    welt = lambda i, j: tuple(float(c) for c in modell_zu_welt(s, j * z, (ny - i) * z))   # Zellecke
    aus = []
    for o in orte:
        if "i0" in o:
            i0, i1 = sorted((int(o["i0"]), int(o["i1"]))); j0, j1 = sorted((int(o["j0"]), int(o["j1"])))
            aus.append(Polygon([welt(i0, j0), welt(i0, j1 + 1), welt(i1 + 1, j1 + 1), welt(i1 + 1, j0)]))
        else:
            x, y = modell_zu_welt(s, (int(o["j"]) + 0.5) * z, (ny - int(o["i"]) - 0.5) * z)
            aus.append(Point(float(x), float(y)))
    return aus


def _ortswert(f: np.ndarray, o: dict):
    if "i0" in o:
        i0, i1 = sorted((int(o["i0"]), int(o["i1"]))); j0, j1 = sorted((int(o["j0"]), int(o["j1"])))
        a = f[max(i0, 0): i1 + 1, max(j0, 0): j1 + 1]
        with np.errstate(all="ignore"):
            v = float(np.nanmean(a)) if np.isfinite(a).any() else np.nan
    else:
        i, j = int(o["i"]), int(o["j"])
        v = float(f[i, j]) if 0 <= i < f.shape[0] and 0 <= j < f.shape[1] else np.nan
    return round(v, 3) if np.isfinite(v) else None


def exportieren(sp, fall: str, ziel: Path | None = None, vergleich: str | None = None,
                groessen: list[str] | None = None, zeit: int | None = None, orte: list[dict] | None = None) -> Path:
    """Export schreiben; gibt den Zielordner zurück."""
    kat = json.loads(KATALOG.read_text(encoding="utf-8"))["groessen"]
    job = sp.k.jobs / fall
    m = ergebnisse.meta(job, fall)
    groessen = groessen or [g for g in m["groessen"] if g in kat]
    if not groessen:
        raise ValueError(f"{fall}: keine exportierbaren Größen in der Ausgabe")
    stempel = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    ziel = Path(ziel) if ziel else sp.k.daten / "exporte" / f"{fall}{'_gegen_' + vergleich if vergleich else ''}_{stempel}"
    ziel.mkdir(parents=True, exist_ok=True)
    h0 = nullzeit(job, fall)
    mv = ergebnisse.meta(sp.k.jobs / vergleich, vergleich) if vergleich else None
    h0v = nullzeit(sp.k.jobs / vergleich, vergleich) if vergleich else 0.0
    try:
        code = subprocess.run(["git", "-C", str(Path(__file__).resolve().parents[2]), "describe", "--always", "--dirty"],
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        code = "?"
    transform = epsg = s = None
    zeilen, tagesgang, liste, fehlt = [], [], [], []
    for g in groessen:
        if g not in m["groessen"]:
            fehlt.append(f"{g}: nicht in der Ausgabe"); continue
        zeiten = m["zeiten"][m["art"][g]]
        ks = [zeit] if zeit is not None else list(range(len(zeiten)))
        werte, diff, namen = [], [], []
        gv = ergebnisse.entsprechung(mv, g) if mv else None
        zv = mv["zeiten"][mv["art"][gv]] if gv else []
        for k in ks:
            f, t = ergebnisse.feld(job, fall, g, k)
            h = h0 + t / 3600.0
            werte.append(f); namen.append(f"{_uhr(h)} Ortszeit")
            if gv:
                iv = int(np.argmin([abs(h0v + x / 3600.0 - h) for x in zv])) if zv else -1
                if iv >= 0 and abs(h0v + zv[iv] / 3600.0 - h) <= 0.26:
                    fb, _ = ergebnisse.feld(sp.k.jobs / vergleich, vergleich, gv, iv)
                    diff.append(f - fb)
                else:
                    diff.append(np.full_like(f, np.nan))
            for o in orte or []:
                tagesgang.append({"name": o.get("name", ""), "groesse": g, "ortszeit": round(h, 3),
                                  "wert": _ortswert(f, o)})
        if transform is None:
            transform, epsg, s = georeferenz(sp, fall, werte[0].shape)
        e = kat[g]
        tags = {"fall": fall, "groesse": g, "titel": m["groessen"][g], "einheit": e["einheit"], "code": code}
        _tif(ziel / f"{g}.tif", werte, namen, transform, epsg, tags)
        (ziel / f"{g}.qml").write_text(qml(*e["skala"], False, e["einheit"]), encoding="utf-8")
        liste.append(f"{g}.tif  {m['groessen'][g]}, {len(werte)} Band/Bänder ({namen[0]} … {namen[-1]})")
        if gv:
            _tif(ziel / f"{g}_minus_vergleich.tif", diff, namen, transform, epsg,
                 dict(tags, vergleich=vergleich, vergleich_groesse=gv, rechnung=f"{fall} − {vergleich}"))
            (ziel / f"{g}_minus_vergleich.qml").write_text(qml(-e["differenz"], e["differenz"], True, e["einheit"]),
                                                           encoding="utf-8")
            liste.append(f"{g}_minus_vergleich.tif  {fall} − {vergleich} ({gv}), gleiche Ortszeit")
        elif vergleich:
            fehlt.append(f"{g}: im Vergleich {vergleich} nicht vorhanden")
    if orte and s is not None:
        import geopandas as gpd
        import pandas as pd
        gpd.GeoDataFrame({"name": [o.get("name", "") for o in orte],
                          "art": ["Fläche" if "i0" in o else "Punkt" for o in orte]},
                         geometry=_orte_geometrie(s, orte), crs=f"EPSG:{epsg}").to_file(
            ziel / "messpunkte.gpkg", layer="messpunkte", driver="GPKG")
        pd.DataFrame(tagesgang).to_csv(ziel / "tagesgang.csv", index=False)
        liste.append("messpunkte.gpkg  Messpunkte und Flächen (Ebene messpunkte)")
        liste.append("tagesgang.csv  Tagesgang je Messpunkt und Größe (name, groesse, ortszeit h, wert; Fläche = Mittel)")
    (ziel / "LIESMICH.txt").write_text(
        f"KlimaCheck-Export {stempel}\nSimulation: {fall}" + (f"\nVergleich: {vergleich}" if vergleich else "") +
        f"\nCode: {code}\nKoordinaten: EPSG:{epsg}; ein Band je Ausgabezeit (Bandname = Ortszeit).\n"
        "Stile: <größe>.qml mit derselben festen Farbskala wie die Weboberfläche (groessen.json); QGIS lädt sie\n"
        "beim Hinzufügen der Ebene. Werte ohne Umrechnung wie in der Weboberfläche angezeigt; Gebäude ohne Wert.\n\n"
        + "\n".join(liste) + ("\n\nNicht exportiert:\n" + "\n".join(fehlt) if fehlt else "") + "\n", encoding="utf-8")
    return ziel


def main(argv=None) -> int:
    from .speicher import Speicher
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("fall")
    ap.add_argument("--vergleich")
    ap.add_argument("--ziel")
    ap.add_argument("--groessen", nargs="*")
    ap.add_argument("--zeit", type=int)
    a = ap.parse_args(argv)
    print(exportieren(Speicher(), a.fall, a.ziel, a.vergleich, a.groessen, a.zeit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
