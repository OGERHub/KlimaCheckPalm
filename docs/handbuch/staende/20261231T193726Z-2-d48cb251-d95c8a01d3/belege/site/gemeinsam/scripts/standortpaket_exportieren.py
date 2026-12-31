#!/usr/bin/env python3
"""Helios-Kartierung (data/helios_kartierung.gpkg) -> KlimaCheck-Standortpaket.

Vertrag: spec/standortpaket.md (Entwurf 0.1), geprüft mit
core/klimacheck_core/standort.py (lade_paket, pruefe).

Quelle je Inhalt:
- boden_code.tif, herkunft.tif: Ebene modell_materialien, die
  modellkarte_aktualisieren.py aus Edits > automatischen Vorschlägen > Standard
  schreibt. Status NACHDIGITALISIERT -> 1, AUTOMATISCH_UNGEPRUEFT -> 2,
  UNGEPRUEFTER FALLBACK -> 3. Gebäudezellen haben Code 0 und Herkunft 2
  (amtliche LoD2-Geometrie, Luftbildvergleich offen).
- gebaeude_hoehe_m.tif, gebaeude.gpkg: Ebene gebauede_amtlich, Feld hoehe_m
  (LoD2 measuredHeight, sonst Firstz minus Grundz; siehe nrw_lod2/citygml_import.py).
  Ein Wert je Gebäude: Dachformen werden nicht aufgelöst (spec, offener Punkt).
  Gebäude ohne Höhe bleiben ohne Höhe und werden gemeldet.
- baeume.gpkg: kronen_edit (Kronenpolygon -> Mittelpunkt, Radius des
  flächengleichen Kreises, Höhe, Unterkante, LAD-Profil als Dichteklasse falls
  'licht'|'mittel'|'dicht') und baeume_edit (Punkt, Höhe, krone_m als
  Kronendurchmesser). Ein Punkt in einem Kronenpolygon ergänzt dieses.
  Referenzbäume (stadtbaeume, osm_baeume) nur mit --referenzbaeume.
  Fehlende Maße werden nicht ergänzt.

Gitter: das 1-m-Gitter des Untersuchungsgebiets (Ursprung AOI); ein
--ausschnitt wird auf dieses Gitter eingerastet.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import fiona
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from shapely.geometry import box, mapping, shape

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[2]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(REPO / "core"))
import laender  # noqa: E402
import modellkarte_aktualisieren as mk  # noqa: E402
from standort_konfig import KONFIG  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket, pruefe, zelle_3034  # noqa: E402

VERSION = "0.1"
STATUS_HERKUNFT = {"NACHDIGITALISIERT": 1, "AUTOMATISCH_UNGEPRUEFT": 2, "UNGEPRUEFTER FALLBACK": 3}
HERKUNFT_GEBAEUDE = 2
DICHTEN = ("licht", "mittel", "dicht")
GEBAEUDEQUELLE = {"NRW": "Geobasis NRW, 3D-Gebäudemodell LoD2 (CityGML)",
                  "HE": "HVBG Hessen, INSPIRE Gebäude 3D LoD2 (WFS, INSPIRE-GML)"}
LIZENZ_OSM = "Open Database License (ODbL) 1.0, © OpenStreetMap-Mitwirkende"


def _ebene(gpkg: Path, name: str) -> list[tuple]:
    if name not in fiona.listlayers(gpkg):
        return []
    with fiona.open(gpkg, layer=name) as db:
        return [(shape(f["geometry"]), dict(f["properties"])) for f in db if f["geometry"]]


def _zahl(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def gitter(aoi, ausschnitt=None, zelle=1.0):
    """(x0, y0, spalten, zeilen) auf dem Zellraster des Untersuchungsgebiets."""
    ax0, ay0, ax1, ay1 = aoi
    x0, y0, x1, y1 = ausschnitt or aoi
    s0 = math.floor((x0 - ax0) / zelle + 1e-9)
    z0 = math.floor((y0 - ay0) / zelle + 1e-9)
    s1 = math.ceil((x1 - ax0) / zelle - 1e-9)
    z1 = math.ceil((y1 - ay0) / zelle - 1e-9)
    if s0 < 0 or z0 < 0 or ax0 + s1 * zelle > ax1 + 1e-6 or ay0 + z1 * zelle > ay1 + 1e-6:
        raise ValueError("Ausschnitt liegt nicht vollständig im Untersuchungsgebiet")
    return ax0 + s0 * zelle, ay0 + z0 * zelle, s1 - s0, z1 - z0


def baeume_sammeln(gpkg: Path, rahmen, referenz: bool) -> tuple[list[dict], dict]:
    kronen = [(g, p) for g, p in _ebene(gpkg, "kronen_edit") if g.intersects(rahmen)]
    punkte = [(g, p) for g, p in _ebene(gpkg, "baeume_edit") if g.within(rahmen)]
    benutzt, aus = set(), []
    for g, p in kronen:
        drin = [i for i, (pg, _) in enumerate(punkte) if i not in benutzt and g.contains(pg)]
        pp = punkte[drin[0]][1] if drin else {}
        benutzt.update(drin[:1])
        c = g.centroid
        lad = str(p.get("lad_profil") or "").strip().lower()
        aus.append(dict(x=c.x, y=c.y, art=str(pp.get("art") or p.get("typ") or ""),
                        hoehe_m=_zahl(p.get("hoehe_m")) or _zahl(pp.get("hoehe_m")),
                        kronenansatz_m=_zahl(p.get("unterkante_m")),
                        kronenradius_m=math.sqrt(g.area / math.pi),
                        dichteklasse=lad if lad in DICHTEN else None,
                        herkunft="kronen_edit (Radius flächengleicher Kreis)"
                                 + (" + baeume_edit" if drin else ""),
                        pruefstatus=str(p.get("pruefstatus") or "")))
    for i, (g, p) in enumerate(punkte):
        if i in benutzt:
            continue
        d = _zahl(p.get("krone_m"))
        aus.append(dict(x=g.x, y=g.y, art=str(p.get("art") or ""), hoehe_m=_zahl(p.get("hoehe_m")),
                        kronenansatz_m=None, kronenradius_m=d / 2 if d else None, dichteklasse=None,
                        herkunft="baeume_edit (krone_m als Durchmesser)",
                        pruefstatus=str(p.get("pruefstatus") or "")))
    zaehl = {"kronen_edit": len(kronen), "baeume_edit": len(punkte)}
    for name, herkunft in (("stadtbaeume", "Baumkataster, ungeprüft"),
                           ("osm_baeume", "OpenStreetMap, ungeprüft")):
        ref = [(g, p) for g, p in _ebene(gpkg, name) if g.within(rahmen)]
        zaehl[name] = len(ref)
        if not referenz:
            continue
        for g, p in ref:
            d = _zahl(p.get("krone_m"))
            quelle = p.get("quelle") if name == "stadtbaeume" else None
            if quelle == "stadtbaeume_historisch.geojson":
                quelle = "Stadt Köln, historischer Spiegel ~2017"
            aus.append(dict(x=g.x, y=g.y, art=str(p.get("art") or ""), hoehe_m=_zahl(p.get("hoehe_m")),
                            kronenansatz_m=None, kronenradius_m=d / 2 if d else None, dichteklasse=None,
                            herkunft=f"{quelle}, ungeprüft" if quelle else herkunft,
                            pruefstatus=str(p.get("pruefstatus") or "")))
    return aus, zaehl


def exportieren(gpkg, ziel, name=KONFIG["name"], ausschnitt=None, kern=None,
                referenzbaeume=False, zelle=1.0, aoi=None, dgm1=False) -> dict:
    gpkg, ziel = Path(gpkg), Path(ziel)
    aoi = aoi or tuple(_ebene(gpkg, "gebietsgrenze")[0][0].bounds)
    x0, y0, nx, ny = gitter(aoi, ausschnitt, zelle)
    y1 = y0 + ny * zelle
    rahmen = box(x0, y0, x0 + nx * zelle, y1)
    tr = from_origin(x0, y1, zelle, zelle)
    form = (ny, nx)
    if dgm1:
        from dgm1 import RASTER, pakethoehen
        abrufe = json.loads((gpkg.parent / 'autoimport_status.json').read_text(encoding='utf-8'))
        gelaende, bezug_nhn, dgm_beleg = pakethoehen(gpkg.parent / RASTER, abrufe['datasources'].get('dgm1', {}), tr, form)

    def raster(paare, fill, dtype):
        paare = [(mapping(g), v) for g, v in paare if not g.is_empty and g.intersects(rahmen)]
        if not paare:
            return np.full(form, fill, dtype)
        return rasterize(paare, out_shape=form, transform=tr, fill=fill, dtype=dtype)

    # Boden und Herkunft
    mats = _ebene(gpkg, "modell_materialien")
    if not mats:
        raise ValueError("modell_materialien ist leer: zuerst modellkarte_aktualisieren.py ausführen")
    unbekannt = sorted({p["material"] for _, p in mats if p.get("material") not in mk.CODES})
    if unbekannt:
        raise ValueError(f"modell_materialien enthält unbekannte Materialien {unbekannt}")
    boden = raster([(g, mk.CODES[p["material"]]) for g, p in mats], 0, "uint8")
    herkunft = raster([(g, STATUS_HERKUNFT.get(p.get("status"), 3)) for g, p in mats], 0, "uint8")

    # Gebäude
    geb = [(g.intersection(rahmen), p) for g, p in _ebene(gpkg, "gebauede_amtlich") if g.intersects(rahmen)]
    mit_h = [(g, _zahl(p.get("hoehe_m"))) for g, p in geb if (_zahl(p.get("hoehe_m")) or 0) > 0]
    ohne_h = [p.get("objekt_id") for g, p in geb if not (_zahl(p.get("hoehe_m")) or 0) > 0]
    hoehe = raster(mit_h, 0.0, "float32")
    istgeb = hoehe > 0
    korrigiert = int(np.sum(istgeb & (boden != 0)))
    boden[istgeb] = 0
    herkunft[istgeb] = HERKUNFT_GEBAEUDE
    luecke = (boden == 0) & ~istgeb

    ndom = dom_beleg = None
    if dgm1 and (dom_status := abrufe['datasources'].get('dom1', {})).get('status') == 'OK':
        from dgm1 import DOM_RASTER, paketraster
        dom, dom_beleg = paketraster(gpkg.parent / DOM_RASTER, dom_status, tr, form, 'DOM1')
        if dom_beleg['hoehenbezug'] != dgm_beleg['hoehenbezug']:
            raise ValueError('DOM1 und DGM1 haben unterschiedliche Höhenbezüge.')
        ndom = dom - (gelaende + bezug_nhn)
        # Annahme: ein Meter Abstand schützt bei geringem Versatz vor Dachkanten.
        if geb:
            gebmaske = rasterize([(mapping(g.buffer(1.0)), 1) for g, _ in geb], out_shape=form,
                                 transform=tr, dtype='uint8', all_touched=True)
            ndom[gebmaske != 0] = np.nan

    # Bäume
    baeume, baumzahl = baeume_sammeln(gpkg, rahmen, referenzbaeume)
    unvollstaendig = [b for b in baeume if None in (b["hoehe_m"], b["kronenansatz_m"],
                                                    b["kronenradius_m"], b["dichteklasse"])]

    # Stammzelle bei angenommenem Belag (creu 29.12.2026, A3): Steht ein Stamm am Boden auf dichtem Belag
    # (standort.belag_klasse) und ist die Zelle nur angenommen (herkunft 3, basis_default), wird genau diese Zelle
    # boden_offen; herkunft bleibt 3. Kartierter (1) und automatischer (2) Belag sowie Stämme im Gebäude bleiben und
    # werden von der Erfassungsprüfung abgelehnt.
    from types import SimpleNamespace
    from klimacheck_core.standort import belag_klasse
    ohne_paketmaterial = SimpleNamespace(materialien=None)
    katalog_boden = lade_katalog()
    namen = {c: n for n, c in mk.CODES.items()}
    offen = mk.CODES["boden_offen"]
    stammzellen_geoeffnet = []
    for nr, b in enumerate(baeume, 1):
        ze, sp = ny - 1 - int(np.floor((b["y"] - y0) / zelle)), int(np.floor((b["x"] - x0) / zelle))
        if not (0 <= ze < ny and 0 <= sp < nx) or istgeb[ze, sp] or int(herkunft[ze, sp]) != 3:
            continue
        alt = int(boden[ze, sp])
        if alt == 0 or belag_klasse(ohne_paketmaterial, katalog_boden, alt) != "dicht":
            continue
        boden[ze, sp] = offen
        stammzellen_geoeffnet.append({"baum": nr, "art": b.get("art"), "x_m": round(float(b["x"]), 2),
                                      "y_m": round(float(b["y"]), 2), "zeile": ze, "spalte": sp,
                                      "belag_alt": namen.get(alt, str(alt)), "belag_alt_code": alt,
                                      "belag_neu": "boden_offen", "belag_neu_code": offen})

    # Schreiben
    ziel.mkdir(parents=True, exist_ok=True)
    prof = dict(driver="GTiff", width=nx, height=ny, count=1, crs="EPSG:25832", transform=tr,
                compress="deflate")
    rasterdateien = [("gebaeude_hoehe_m.tif", hoehe), ("boden_code.tif", boden), ("herkunft.tif", herkunft)]
    if dgm1:
        rasterdateien.append(("gelaende_m.tif", gelaende))
    for datei, arr in rasterdateien:
        with rasterio.open(ziel / datei, "w", dtype=arr.dtype, **prof) as r:
            r.write(arr, 1)
    if ndom is not None:
        from hashlib import file_digest
        from klimacheck_core.dom_baum import RASTER as DOM_MODELLRASTER, METADATEN as DOM_METADATEN
        rasterpfad = ziel / DOM_MODELLRASTER
        with rasterio.open(rasterpfad, "w", dtype=ndom.dtype, nodata=np.nan, **prof) as r:
            r.write(ndom, 1)
            r.set_band_unit(1, "m")
        with rasterpfad.open('rb') as r:
            dom_modell_sha = file_digest(r, 'sha256').hexdigest()
    gschema = {"geometry": "MultiPolygon", "properties": dict(
        objekt_id="str", hoehe_m="float", hoehe_quelle="str", dachklasse="str",
        fassadenklasse="str", gedaemmt="str", herkunft="str", pruefstatus="str")}
    with fiona.open(ziel / "gebaeude.gpkg", "w", driver="GPKG", schema=gschema, crs="EPSG:25832") as db:
        for g, p in geb:
            g = mk.polygonize(g)
            if g is None:
                continue
            db.write({"geometry": mapping(g), "properties": dict(
                objekt_id=str(p.get("objekt_id")), hoehe_m=_zahl(p.get("hoehe_m")),
                hoehe_quelle="LoD2 measuredHeight bzw. Firstz minus Grundz",
                dachklasse=None, fassadenklasse=None, gedaemmt=None,
                herkunft=str(p.get("quelle") or ""), pruefstatus=str(p.get("pruefstatus") or ""))})
    bschema = {"geometry": "Point", "properties": dict(
        art="str", hoehe_m="float", kronenansatz_m="float", kronenradius_m="float",
        dichteklasse="str", herkunft="str", pruefstatus="str")}
    with fiona.open(ziel / "baeume.gpkg", "w", driver="GPKG", schema=bschema, crs="EPSG:25832") as db:
        for b in baeume:
            db.write({"geometry": {"type": "Point", "coordinates": (b["x"], b["y"])},
                      "properties": {k: v for k, v in b.items() if k not in ("x", "y")}})

    lon, lat = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True).transform(x0, y0)
    katalog = lade_katalog()
    kopf = {
        "schema_version": "0.1", "name": name, "breite": round(lat, 7), "laenge": round(lon, 7),
        "lage_bezug": "Südwestecke des Rasters (PALM origin_lat/origin_lon)",
        # Zelle der Gebietsmitte (Projektleiter 22.12.2026, Festlegung 3); Raster hier ungedreht
        "zelle_3034": zelle_3034(x0 + nx * zelle / 2, y0 + ny * zelle / 2, 25832),
        "zeitzone": "Europe/Berlin", "epsg": 25832, "zelle_m": zelle, "spalten": nx, "zeilen": ny,
        "nordrichtung_grad": 0,
        "hoehenbezug": "nur Höhen über Grund; kein Geländemodell exportiert",
        "katalog_version": katalog["katalog_version"],
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "quellen": [
            {"inhalt": "Gebäudegrundrisse und -höhen", "quelle": GEBAEUDEQUELLE.get(KONFIG["land"], KONFIG["land"]),
             **{k: laender.quelle(KONFIG["land"].lower(), "lod2")[k] for k in ("lizenz", "beleg")}},
            {"inhalt": "automatische Belagsvorschläge", "quelle": "OpenStreetMap (Overpass)", "lizenz": LIZENZ_OSM},
            {"inhalt": "Belag-, Grün-, Kronen- und Baumkartierung", "quelle": "Nachdigitalisierung in QGIS (_edit-Ebenen)"},
            {"inhalt": "Standardbelag für nicht kartierte Flächen", "quelle": "Annahme (basis_default), ungeprüft"},
        ],
        "export": {"werkzeug": f"site/gemeinsam/scripts/standortpaket_exportieren.py {VERSION} ({KONFIG['name']})",
                   "geopackage": str(gpkg), "ursprung_x": x0, "ursprung_y": y0},
    }
    if referenzbaeume:
        kopf["quellen"].append({"inhalt": "Referenzbäume", "quelle": KONFIG.get("baumquelle", "Köln Baumkataster (historischer ArcGIS-Spiegel) und OSM"),
                                "lizenz": "siehe Quelle; OSM: " + LIZENZ_OSM})
    if dgm1:
        kopf['hoehenbezug'] = 'Gebäude über Grund, Gelände über dem NHN-Ursprung des Standortpakets'
        kopf['gelaende_ursprung_m_nhn'] = bezug_nhn
        kopf['quellen'].append({'inhalt': 'Geländehöhen (DGM1)', 'quelle': dgm_beleg['source'],
                               'lizenz': dgm_beleg['lizenz'], 'abruf': dgm_beleg})
    if ndom is not None:
        kopf[DOM_METADATEN] = {'sha256': dom_modell_sha, 'dom1_sha256': dom_beleg['sha256'],
                               'dgm1_sha256': dgm_beleg['sha256'], 'verfahren': 'dom1_minus_dgm1'}
        kopf['quellen'].append({'inhalt': 'Oberflächenhöhen (DOM1)', 'quelle': dom_beleg['source'],
                               'lizenz': dom_beleg['lizenz'], 'abruf': dom_beleg})
    if stammzellen_geoeffnet:
        kopf["quellen"].append({
            "inhalt": f"Stammzellen von {len(stammzellen_geoeffnet)} Bäumen auf angenommenem Belag (herkunft 3) "
                      "geöffnet (boden_offen), Erfassungsregel A3 (creu 29.12.2026)",
            "quelle": "site/gemeinsam/scripts/standortpaket_exportieren.py", "baeume": stammzellen_geoeffnet})
    if kern:
        kx0, ky0, ks, kz = gitter(rahmen.bounds, kern, zelle)
        s0 = round((kx0 - x0) / zelle)
        z0 = round((y1 - (ky0 + kz * zelle)) / zelle)   # Zeile 0 = Norden
        kopf["dynamik_ausdehnung"] = [z0, z0 + kz, s0, s0 + ks]
        kopf["dynamik_ausdehnung_hinweis"] = "[z0, z1, s0, s1], halboffen, Zeile 0 = Norden"
    (ziel / "paket.json").write_text(json.dumps(kopf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    befunde = pruefe(lade_paket(ziel), katalog)
    # Erfassungsregeln (creu 28.12.2026): verstoßende Bäume werden weder übernommen noch verschoben noch weggelassen,
    # sondern mit Kennung und Ort aufgeführt; das Paket gilt dann als nicht verwendbar
    from klimacheck_core.standort import erfassungsbefunde
    verstoesse = [str(m) for _, m in erfassungsbefunde(lade_paket(ziel), katalog)[0]]
    bericht = {
        "paket": str(ziel), "zellen": [nx, ny], "ursprung": [x0, y0],
        "gebaeude": len(geb), "gebaeude_ohne_hoehe": ohne_h,
        "gebaeudezellen": int(istgeb.sum()), "material_unter_gebaeude_auf_0_gesetzt": korrigiert,
        "zellen_ohne_gebaeude_und_material": int(luecke.sum()),
        "herkunft_anteile": {str(k): round(float(np.mean(herkunft == k)), 4) for k in (1, 2, 3)},
        "baeume": len(baeume), "baeume_unvollstaendig": len(unvollstaendig),
        "baumquellen_im_ausschnitt": baumzahl, "referenzbaeume_uebernommen": referenzbaeume,
        "befunde_pruefe": befunde,
        "erfassung_verstoesse": verstoesse,
        "stammzellen_geoeffnet": stammzellen_geoeffnet,
        "verwendbar": not befunde and not verstoesse,
    }
    if dgm1:
        bericht['gelaende'] = dict(ursprung_m_nhn=bezug_nhn, relief_m=float(gelaende.max()))
    (ziel / "export_bericht.json").write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
    return bericht


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gpkg", default=str(mk.GPKG))
    ap.add_argument("--ziel", required=True, help="Ordner des Standortpakets")
    ap.add_argument("--name", default=KONFIG["name"])
    ap.add_argument("--ausschnitt", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                    help="Rasterausschnitt in EPSG:25832, wird auf das 1-m-Gitter eingerastet")
    ap.add_argument("--kern", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                    help="dynamisches Gebiet (dynamik_ausdehnung) in EPSG:25832")
    ap.add_argument("--kern-ebene", metavar="EBENE",
                    help="dynamisches Gebiet = umschließendes Rechteck der Flächen einer Ebene, z. B. campus_edit")
    ap.add_argument("--rand", type=float, default=0.0,
                    help="Ausschnitt = Kern plus dieser Rand in m (nur mit --kern/--kern-ebene, ohne --ausschnitt)")
    ap.add_argument("--referenzbaeume", action="store_true",
                    help="stadtbaeume und osm_baeume ungeprüft übernehmen")
    ap.add_argument("--ohne-modellkarte", action="store_true",
                    help="modell_materialien nicht vorher mit modellkarte_aktualisieren neu berechnen")
    a = ap.parse_args(argv)
    gpkg = Path(a.gpkg)
    if a.kern_ebene:
        if a.kern:
            ap.error("--kern und --kern-ebene schließen sich aus")
        flaechen = _ebene(gpkg, a.kern_ebene)
        if not flaechen:
            ap.error(f"Ebene {a.kern_ebene} ist leer oder fehlt: Kerngebiet in QGIS als Fläche zeichnen")
        from shapely.ops import unary_union
        a.kern = list(unary_union([g for g, _ in flaechen]).bounds)
    if a.kern and not a.ausschnitt and a.rand > 0:
        a.ausschnitt = [a.kern[0] - a.rand, a.kern[1] - a.rand, a.kern[2] + a.rand, a.kern[3] + a.rand]
    if not a.ohne_modellkarte:
        mk.GPKG, mk.OUT = gpkg, gpkg.parent
        mk.effective_and_report()
    b = exportieren(gpkg, a.ziel, a.name, a.ausschnitt, a.kern, a.referenzbaeume, dgm1=bool(KONFIG.get('dgm1')))
    print(json.dumps(b, ensure_ascii=False, indent=2))
    return 0 if b["verwendbar"] else 1


if __name__ == "__main__":
    sys.exit(main())
