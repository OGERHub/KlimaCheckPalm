"""Export einer Simulation für QGIS: GeoTIFF je Größe (ein Band je Ausgabezeit), optional der Unterschied zu
einer zweiten Simulation, Messpunkte und Flächen als GeoPackage, Tagesgänge als CSV, Stil je Raster als
QML-Datei gleichen Namens (QGIS lädt sie beim Hinzufügen der Ebene) und eine README.txt.

Georeferenz: Lage, Zellgröße, EPSG, Drehung und Form des Kerngitters (Zeile 0 = Norden) kommen nur aus dem
gespeicherten Fall (INPUT-Static und Kernmaske, auch bei verfeinertem Gitter), bei gedrehtem Gitter als gedrehte
Geotransformation; fehlt der gespeicherte Raumbezug, Meldung mit Grund (creu 28.12.2026).
Zeit: Ortszeit mit dem festen Versatz des Laufs (fall.json, ortszeit.utc_versatz) wie Karte und Bericht.

  python3 -m klimacheck_web.export <fall> [--vergleich <fall>] [--ziel <ordner>] [--groessen utci tsurf …]
                                          [--zeit <index>] [--sprache de|en]
Ohne --ziel: <KC_DATEN>/exporte/<fall>[_gegen_<vergleich>]_<zeitstempel>.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
from klimacheck_core.meldungen import Meldung

from . import ergebnisse, report_data, sprachmodul

KATALOG = Path(__file__).parent / "groessen.json"
FUELL = np.nan
EINHEITEN = {"°C": "degC", "m/s": "m s-1", "W/m²": "W m-2", "%": "%", "h": "h"}
VERGLEICHSTOLERANZ_S = ergebnisse.VERGLEICHSTOLERANZ_S    # festgelegt in ergebnisse (creu 28.12.2026)


@dataclasses.dataclass(frozen=True)
class Kerngitter:
    """Lage des exportierten Kerngitters: Ursprung der Südwestecke, Zellgröße, EPSG, Drehung, Form (Zeilen, Spalten).
    Attribute wie standort.Standort, soweit modell_zu_welt und _orte_geometrie sie brauchen."""
    x0: float
    y0: float
    zelle: float
    epsg: int
    drehung_grad: float
    form: tuple[int, int]


def _bandzeiten(job, fall, art, zeitwerte, bau, zeitzone, *, sonnenstunden=False):
    """Ausgabestempel und ggf. Grenzen in Modellsekunden je Band."""
    from .ergebnisse import Dataset                   # Sperre und alle Zyklen eines Laufs in Teilen

    null = bau.get("zeit_null_ortszeit", (bau.get("les_ortszeit") or [None])[0])
    has_null = isinstance(null, (int, float)) and np.isfinite(null)
    versatz = utc_versatz(bau)                       # fester Versatz des Laufs wie Karte und Bericht (28.12.2026)
    mittel = art in (*ergebnisse.ROH_MITTEL, "vorschau_av")
    datei = ergebnisse._datei(job, fall, "3d" if art == "ofl" else art) if not art.startswith("vorschau") else None
    result = []
    for t in zeitwerte:
        tag = {"model_time_s": t, "time_aggregation": "sum" if sonnenstunden else "mean" if mittel else "instantaneous"}
        if has_null:
            tag.update(local_time_h=(null + t / 3600) % 24, time_reference="build_record")
        else:
            tag["time_reference"] = "missing"
        if mittel:
            tag["averaging_reason"] = "averaging_window_missing"
        result.append(tag)
    if not datei:
        return result
    with Dataset(datei) as nc:
        time = nc.variables["time"]
        origin, _ = report_data.axis_origin(time)
        bounds = getattr(time, "bounds", None)
        if mittel and bounds is None:
            duration, basis = report_data.palm_averaging_interval(nc, job / "INPUT" / f"{fall}_p3d")
        for k, tag in enumerate(result):
            t = report_data.model_seconds(time, k)
            if origin is not None and t is not None:
                utc = origin + dt.timedelta(seconds=t)
                tag["timestamp_utc"] = utc.isoformat()
                if versatz is not None:
                    local = utc.astimezone(dt.timezone(dt.timedelta(hours=versatz)))
                    tag.update(local_time_h=local.hour + local.minute / 60 + (local.second + local.microsecond / 1e6) / 3600,
                               time_reference="netcdf_axis", local_timestamp=local.isoformat(), utc_offset_h=versatz)
                elif zeitzone is not None:                   # ältere Fälle ohne Versatz: Zeitzonenregel wie bisher
                    local = utc.astimezone(zeitzone)
                    tag.update(local_time_h=local.hour + local.minute / 60 + (local.second + local.microsecond / 1e6) / 3600,
                               time_reference="netcdf_axis", local_timestamp=local.isoformat())
            if not mittel:
                continue
            if bounds is not None:
                span = report_data.netcdf_time_bounds(nc, time, k, t)
                basis = "netcdf_bounds"
                if span is None:
                    tag["averaging_reason"] = "averaging_window_unreadable"
            else:
                span = (t - duration, t) if duration is not None and t is not None else None
                if duration is not None and t is None:
                    tag["averaging_reason"] = "averaging_time_missing"
            if span is not None:
                tag.pop("averaging_reason")
                tag.update(interval_start_model_s=span[0], interval_end_model_s=span[1], interval_source=basis)
                if origin is not None:
                    tag.update(interval_start_utc=(origin + dt.timedelta(seconds=span[0])).isoformat(),
                               interval_end_utc=(origin + dt.timedelta(seconds=span[1])).isoformat())
    return result


def utc_versatz(bau: dict) -> float | None:
    """Fester Versatz des Laufs zu UTC in h (fall.json, ortszeit.utc_versatz); None ohne Angabe."""
    v = (bau.get("ortszeit") or {}).get("utc_versatz") if isinstance(bau.get("ortszeit"), dict) else None
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(v) else None


def _paarzeiten(bau: dict, zeitwerte) -> list[float | None]:
    """Ortszeit (h) je Ausgabe ohne Modulo 24 für die Paarung (Ortszeit der Modellzeit 0 + Modellzeit), wie
    bericht._ortszeit_paarung; ohne Ortszeit der Modellzeit 0 None (kein Paar). Nachbesserung N2 (creu 28.12.2026)."""
    null = bau.get("zeit_null_ortszeit", (bau.get("les_ortszeit") or [None])[0])
    if not (isinstance(null, (int, float)) and not isinstance(null, bool) and np.isfinite(null)):
        return [None] * len(zeitwerte)
    return [float(null) + float(t) / 3600.0 for t in zeitwerte]


def _zonentext(bau: dict, zone, unbekannt: str) -> str:
    """Zeitbezug für README: bei festem Versatz des Laufs „UTC+x“, sonst die Zeitzone des Pakets (N7, 28.12.2026)."""
    v = utc_versatz(bau)
    if v is None:
        return zone.key if zone else unbekannt
    minuten = round(abs(v) * 60)
    return f"UTC{'+' if v >= 0 else '-'}{minuten // 60}" + (f":{minuten % 60:02d}" if minuten % 60 else "")


def _zeitzone(sp, bau):
    if not hasattr(sp, "paket_ordner"):
        return None
    path = sp.paket_ordner(bau["standort_id"]) / "paket.json"
    if not path.is_file():
        return None
    package = json.loads(path.read_text(encoding="utf-8"))
    name = package.get("time_zone") or package.get("zeitzone")
    try:
        return ZoneInfo(name) if isinstance(name, str) and name else None
    except (ZoneInfoNotFoundError, ValueError):
        return None


def georeferenz(sp, fall: str, form: tuple[int, int]):
    """Affine (rasterio), EPSG und Kerngitter eines Felds der Form ``form``.

    Lage, Zellgröße, EPSG, Drehung und Form nur aus dem gespeicherten Fall (ergebnisse.raumbezug mit Form), auch bei
    verfeinertem Gitter; das Feld muss diese Form haben. Fehlt der gespeicherte Raumbezug: Meldung mit Grund, kein
    Ersatz durch den heutigen Standort (creu 28.12.2026)."""
    from rasterio.transform import Affine
    r = ergebnisse.raumbezug(sp.k.jobs / fall, fall, mit_form=True)
    if "epsg" not in r:
        grund = r.get("hinweis", "")
        raise Meldung("msg.qgis.georeference_missing", f"{fall}: gespeicherter Raumbezug fehlt ({grund})",
                      case_id=fall, reason=grund)
    if tuple(r["form"]) != tuple(form):
        detail = f"{fall}: Feld {tuple(form)} passt nicht zum gespeicherten Kern {tuple(r['form'])}; Lage unbekannt"
        raise Meldung("msg.results.georeference_unavailable", detail, nur_protokoll={"diagnostic_detail": detail})
    s = Kerngitter(x0=r["x0"], y0=r["y0"], zelle=r["dx_m"], epsg=r["epsg"], drehung_grad=r["drehung_grad"],
                   form=tuple(r["form"]))
    raum = {"x0": s.x0, "y0": s.y0, "dx_m": s.zelle, "drehung_grad": s.drehung_grad}
    return Affine(*ergebnisse.kartentransformation(raum, s.form[0])), s.epsg, s


def _uhr(h: float) -> str:
    m = round(h * 60) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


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


def _tif(pfad: Path, baender: list[np.ndarray], bandtags: list[dict], transform, epsg: int, tags: dict,
         hoehen: list[str] | None = None) -> None:
    """hoehen: Höhentext je Band für den Bandnamen (nur Θ und Wind, B18)."""
    import rasterio
    ny, nx = baender[0].shape
    with rasterio.open(pfad, "w", driver="GTiff", height=ny, width=nx, count=len(baender), dtype="float32",
                       crs=f"EPSG:{epsg}", transform=transform, nodata=FUELL, compress="deflate") as r:
        for i, (b, metadaten) in enumerate(zip(baender, bandtags, strict=True), 1):
            r.write(np.where(np.isfinite(b), b, FUELL).astype("float32"), i)
            h = metadaten.get("local_time_h")
            teile = ([_uhr(h)] if h is not None else []) + ([hoehen[i - 1]] if hoehen and hoehen[i - 1] else [])
            r.set_band_description(i, " · ".join(teile) or None)
            r.update_tags(i, **metadaten)
            r.set_band_unit(i, tags["unit"])
        r.update_tags(**{k: str(v) for k, v in tags.items()})


def _orte_geometrie(s, orte: list[dict]):
    from shapely.geometry import Point, Polygon
    from klimacheck_core.standort import modell_zu_welt, welt_zu_modell
    z, ny = s.zelle, s.form[0]

    def rechteck(xa, ya, xb, yb):                     # Fläche mit der Drehung des Gitters (N5, 28.12.2026)
        u, v = welt_zu_modell(s, [float(xa), float(xb)], [float(ya), float(yb)])
        (u0, u1), (v0, v1) = sorted(u), sorted(v)
        return Polygon([tuple(float(c) for c in modell_zu_welt(s, a, b))
                        for a, b in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
    welt = lambda i, j: tuple(float(c) for c in modell_zu_welt(s, j * z, (ny - i) * z))   # Zellecke
    aus = []
    for o in orte:
        if o.get("ausserhalb"):                      # außerhalb des Laufs: an der eingegebenen Stelle, nicht verschoben
            aus.append(Point(float(o["x"]), float(o["y"])) if "x" in o else rechteck(o["x0"], o["y0"], o["x1"], o["y1"]))
        elif "i0" in o:
            i0, i1 = sorted((int(o["i0"]), int(o["i1"]))); j0, j1 = sorted((int(o["j0"]), int(o["j1"])))
            aus.append(Polygon([welt(i0, j0), welt(i0, j1 + 1), welt(i1 + 1, j1 + 1), welt(i1 + 1, j0)]))
        else:
            x, y = modell_zu_welt(s, (int(o["j"]) + 0.5) * z, (ny - int(o["i"]) - 0.5) * z)
            aus.append(Point(float(x), float(y)))
    return aus


def _ortswert(f: np.ndarray, o: dict):
    if o.get("ausserhalb"):                          # außerhalb des Laufs: kein Wert
        return None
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
                groessen: list[str] | None = None, zeit: int | None = None, orte: list[dict] | None = None,
                *, sprache: str = "de") -> Path:
    """Export schreiben; gibt den Zielordner zurück."""
    def text(key, **params):
        return sprachmodul.text(f"qgis.{key}", params, sprache)

    kat = json.loads(KATALOG.read_text(encoding="utf-8"))["groessen"]
    job = sp.k.jobs / fall
    orte_welt = list(orte or [])
    orte = ergebnisse.orte_im_lauf(job, fall, orte_welt) if orte_welt else []   # je Lauf umgerechnet (28.12.2026)
    bau = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    zone = _zeitzone(sp, bau)
    m = ergebnisse.meta(job, fall)
    en = ergebnisse.meta(job, fall, sprache="en")["groessen"]
    titel = m["groessen"] if sprache == "de" else en if sprache == "en" else ergebnisse.meta(job, fall, sprache=sprache)["groessen"]
    groessen = groessen or [g for g in m["groessen"] if g in kat]
    if not groessen:
        raise Meldung("msg.qgis.no_exportable_quantities", f"{fall}: keine exportierbaren Größen in der Ausgabe", case_id=fall)
    stempel = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    ziel = Path(ziel) if ziel else sp.k.daten / "exporte" / f"{fall}{'_gegen_' + vergleich if vergleich else ''}_{stempel}"
    tag_a = tag_b = None
    if vergleich:
        vjob = sp.k.jobs / vergleich
        vbau = json.loads((vjob / f"{vergleich}_fall.json").read_text(encoding="utf-8"))
        vzone = _zeitzone(sp, vbau)
        mv = ergebnisse.meta(vjob, vergleich)
        tag_a, tag_b = ergebnisse.lauftag(bau), ergebnisse.lauftag(vbau)   # gerechnete Tage (creu 28.12.2026)
    else:
        mv = None
    try:
        code = subprocess.run(["git", "-C", str(Path(__file__).resolve().parents[2]), "describe", "--always", "--dirty"],
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        code = "?"
    transform = epsg = s = None
    tagesgang, liste, fehlt = [], [], []
    zeitachsen, vergleichsachsen = {}, {}
    for g in groessen:
        if g not in kat or g not in m["groessen"]:
            fehlt.append(text("quantity_missing", quantity=g))
            continue
        art = m["art"][g]
        achse = "sun_hours" if g == "sun_hours" else art
        if achse not in zeitachsen:
            zeitachsen[achse] = _bandzeiten(job, fall, art, m["zeiten"][art], bau, zone,
                                            sonnenstunden=g == "sun_hours")
        baender = zeitachsen[achse]
        ks = [len(baender) - 1] if g == "sun_hours" and baender else ([zeit] if zeit is not None else list(range(len(baender))))
        if not ks:
            fehlt.append(text("quantity_missing", quantity=g))
            continue
        if zeit is not None and not -len(baender) <= zeit < len(baender):
            raise Meldung("msg.qgis.time_index_invalid", f"{fall}: ungültiger Zeitindex {zeit}",
                          case_id=fall, index=zeit)
        gv = ergebnisse.entsprechung(mv, g) if mv else None
        if gv:
            artv = mv["art"][gv]
            if artv not in vergleichsachsen:
                vergleichsachsen[artv] = _bandzeiten(vjob, vergleich, artv, mv["zeiten"][artv], vbau, vzone)
            zeitv = vergleichsachsen[artv]
            # Paarung wie im Vergleichsbericht (bericht.zeitpaare, Ortszeit ohne Modulo 24), immer über alle Zeiten,
            # damit eine einzelne Zeit dieselbe Zuordnung bekommt wie der Export aller Zeiten (N2, 28.12.2026)
            from .bericht import zeitpaare
            ha, hb = _paarzeiten(bau, m["zeiten"][art]), _paarzeiten(vbau, mv["zeiten"][artv])
            paare = dict(zeitpaare(ha, hb, VERGLEICHSTOLERANZ_S))
        werte, diff, bandtags, difftags = [], [], [], []
        hoehen, diffhoehen, zeiten_s, zeitenv_s = [], [], [], []      # B18: Höhe von Θ und Wind je Band
        for k in ks:
            f, t_s = ergebnisse.feld(job, fall, g, k)
            zeiten_s.append(t_s)
            if transform is None:
                transform, epsg, s = georeferenz(sp, fall, f.shape)
            werte.append(f)
            tag = dict(baender[k])
            tag.update({f"title_{sp_}": x for sp_ in ("de", "en")
                        if (x := ergebnisse.feldtitel(job, fall, g, t_s, sprache=sp_))})
            hoehe = ergebnisse.feldhoehe_m(job, fall, g, t_s)
            hoehen.append(ergebnisse.hoehentext(hoehe, sprache) if hoehe is not None else "")
            if hoehe is not None:
                tag["height_m"] = hoehe
            bandtags.append(tag)
            h = tag.get("local_time_h")
            if gv:
                iv = paare.get(k % len(baender))
                dtag = {**tag, "comparison_status": "no_matching_local_time"}
                df = np.full_like(f, np.nan)
                diffhoehen.append(hoehen[-1])
                if iv is not None:
                    abstand = abs(ha[k % len(baender)] - hb[iv])
                    fb, tb_s = ergebnisse.feld(vjob, vergleich, gv, iv)
                    trv, epsgv, _ = georeferenz(sp, vergleich, fb.shape)
                    if f.shape == fb.shape and epsg == epsgv and transform.almost_equals(trv, precision=1e-7):
                        df = f - fb
                        dtag.update(comparison_status="matched", comparison_offset_s=round(abstand * 3600, 6))
                        dtag.update({f"comparison_{key}": value for key, value in zeitv[iv].items()})
                        zeitenv_s.append(tb_s)
                        dtag.update({f"comparison_title_{sp_}": x for sp_ in ("de", "en")
                                     if (x := ergebnisse.feldtitel(vjob, vergleich, gv, tb_s, sprache=sp_))})
                        if (hoehe_b := ergebnisse.feldhoehe_m(vjob, vergleich, gv, tb_s)) is not None:
                            dtag["comparison_height_m"] = hoehe_b
                            if hoehe_b != hoehe:
                                diffhoehen[-1] = f"{hoehen[-1]} − {ergebnisse.hoehentext(hoehe_b, sprache)}".strip()
                    else:
                        dtag["comparison_status"] = "grid_mismatch"
                diff.append(df)
                difftags.append(dtag)
            for o in orte or []:
                tagesgang.append({"name": o.get("name", ""), "quantity": g,
                                  "local_time_h": round(h, 3) if h is not None else None, "value": _ortswert(f, o)})
        ziel.mkdir(parents=True, exist_ok=True)
        e = kat[g]
        lt = {sp_: ergebnisse.lauftitel(job, fall, g, zeiten_s, sprache=sp_) for sp_ in {"de", "en", sprache}}
        tags = {"case_id": fall, "quantity": g, "title_de": lt["de"] or m["groessen"][g], "title_en": lt["en"] or en[g],
                "unit": EINHEITEN[e["einheit"]], "code_version": code, "time_basis": "local",
                "time_zone": zone.key if zone else "unknown", "output_kind": art,
                "utc_offset_h": utc_versatz(bau) if utc_versatz(bau) is not None else "unknown"}
        if ergebnisse.palm_bio(g):                          # B21: Kennzeichnung im Raster, keine Sperre
            tags["quality_note"] = sprachmodul.text("qgis.palm_bio_flawed", sprache="en")
        _tif(ziel / f"{g}.tif", werte, bandtags, transform, epsg, tags, hoehen)
        (ziel / f"{g}.qml").write_text(qml(*e["skala"], False, e["einheit"]), encoding="utf-8")
        liste.append(text("raster", quantity=g, title=lt[sprache] or titel[g], count=len(werte)))
        if gv:
            name = f"{g}_minus_comparison"
            ltv = {sp_: ergebnisse.lauftitel(vjob, vergleich, gv, zeitenv_s, sprache=sp_) for sp_ in lt}
            _tif(ziel / f"{name}.tif", diff, difftags, transform, epsg, dict(
                tags, **{f"comparison_title_{sp_}": ltv[sp_] for sp_ in ("de", "en") if ltv[sp_]}, comparison_case_id=vergleich, comparison_quantity=gv, operation="a_minus_b",
                comparison_time_zone=vzone.key if vzone else "unknown", comparison_max_offset_s=VERGLEICHSTOLERANZ_S,
                run_day=tag_a or "unknown", comparison_run_day=tag_b or "unknown"), diffhoehen)
            (ziel / f"{name}.qml").write_text(qml(-e["differenz"], e["differenz"], True, e["einheit"]),
                                             encoding="utf-8")
            liste.append(text("comparison", name=name, case_id=fall, other=vergleich, quantity=gv,
                              max_offset_s=VERGLEICHSTOLERANZ_S))
            if ltv[sprache] and ltv[sprache] != lt[sprache]:
                liste.append(text("comparison_titles", case_id=fall, title=lt[sprache] or titel[g],
                                  other=vergleich, title_other=ltv[sprache]))
        elif vergleich:
            fehlt.append(text("comparison_quantity_missing", quantity=g, other=vergleich))
    if not liste:
        raise Meldung("msg.qgis.no_exportable_quantities", f"{fall}: keine exportierbaren Größen in der Ausgabe", case_id=fall)
    if orte:
        import geopandas as gpd
        import pandas as pd
        gpd.GeoDataFrame({"name": [o.get("name", "") for o in orte],
                          "kind": ["area" if "i0" in o or "x0" in o else "point" for o in orte],
                          "outside_run": [bool(o.get("ausserhalb")) for o in orte]},
                         geometry=_orte_geometrie(s, orte), crs=f"EPSG:{epsg}").to_file(
            ziel / "measurement_points.gpkg", layer="measurement_points", driver="GPKG")
        pd.DataFrame(tagesgang).to_csv(ziel / "diurnal_cycle.csv", index=False)
        liste.extend(text(key) for key in ("locations", "diurnal_cycle"))
    kopf = [text("title", stamp=stempel), text("case", case_id=fall)]
    if vergleich:
        kopf.append(text("comparison_case", case_id=vergleich, zone=_zonentext(vbau, vzone, text("zone_unknown"))))
        if tag_a and tag_b and tag_a != tag_b:               # nur Hinweis, keine Sperre (creu 28.12.2026)
            kopf.append(ergebnisse.hinweistext({"code": "day_differs", "a": tag_a, "b": tag_b}, sprache))
    kopf.extend((text("geometry", epsg=epsg, code_version=code),
                 text("time", zone=_zonentext(bau, zone, text("zone_unknown"))),
                 text("time_interval"), text("symbology"), text("values")))
    if any(ergebnisse.palm_bio(g) for g in groessen if g in m["groessen"]):
        kopf.append(text("palm_bio_flawed"))                 # B21
    inhalt = "\n".join(kopf) + "\n\n" + "\n".join(liste)
    if fehlt:
        inhalt += "\n\n" + text("omitted") + "\n" + "\n".join(fehlt)
    (ziel / "README.txt").write_text(inhalt + "\n", encoding="utf-8")
    return ziel


def main(argv=None) -> int:
    from .speicher import Speicher
    sprache = sprachmodul.argv_sprache(argv)

    def text(key, **params):
        return sprachmodul.text(f"cli.export.{key}", params, sprache)
    ap = argparse.ArgumentParser(description=text("description"))
    ap.add_argument("fall", help=text("case"))
    ap.add_argument("--vergleich", help=text("comparison"))
    ap.add_argument("--ziel", help=text("target"))
    ap.add_argument("--groessen", nargs="*", help=text("quantities"))
    ap.add_argument("--zeit", type=int, help=text("time"))
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    a = ap.parse_args(argv)
    sprache = sprachmodul.kommandozeilensprache(a.sprache)
    try:
        print(exportieren(Speicher(), a.fall, a.ziel, a.vergleich, a.groessen, a.zeit, sprache=sprache))
    except Meldung as m:
        print(sprachmodul.meldungstext(m.code, m.params, sprache), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
