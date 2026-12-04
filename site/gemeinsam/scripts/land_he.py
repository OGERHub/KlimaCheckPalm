#!/usr/bin/env python3
"""Landesadapter Hessen: HVBG LoD2 (INSPIRE-WFS), ALKIS Nutzung, OSM -> QGIS.

Aufruf über site/standort.sh <standortordner> laden (Land "HE" in standort.json). Gemeinsame Teile
(GeoPackage, OSM, Materialkarte, Export) wie beim NRW-Adapter. Abweichungen zu NRW:

  Gebäude   Hessen liefert LoD2 über den INSPIRE-WFS (bu-core3d:Building) als INSPIRE-GML, nicht als
            CityGML-Kachel. Ausgabe-CRS nur EPSG:7423/4326 (Breite, Länge), kein Paging; Dach- und
            Wandflächen sind nicht semantisch benannt (nur geometrisch geschätzt). Lesen und Prüfen in
            hessen_wfs.py (aus dem Pilotimport) (lehnt Nullkoordinaten ab, siehe BEFUND_HESSEN_ORIGINALDATEI.md).
  ALKIS     WFS HE ALKIS Vereinfacht (gds.hessen.de); Featuretyp für Nutzung aus GetCapabilities.
  Bäume     kein offenes Baumkataster Marburg gefunden; nur OSM natural=tree.
  Luftbild  WMS HE DOP (gds-srv.hessen.de) im QGIS-Projekt.

Nichts wird erfunden: fehlgeschlagene Quellen stehen im Status, nie als leere Landschaft.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
from standort_mitte import standort_setzen  # noqa: E402

if __name__ == '__main__' and os.environ.get('KC_SITE_ROOT'):     # vor dem Import: Gebiet aus standort.json
    standort_setzen(sys.argv[1:], Path(os.environ['KC_SITE_ROOT']) / 'standort.json')

import import_referenzen as imp  # noqa: E402
import quellen  # noqa: E402
from modellkarte_aktualisieren import effective_and_report  # noqa: E402
from shapely.geometry import shape  # noqa: E402

ROOT = imp.ROOT                       # Standortordner (KC_SITE_ROOT)
import laender  # noqa: E402

ALKIS_HE = laender.url("he", "alkis")   # Quellenrezept site/gemeinsam/laender/he.json


def nutzung_typ(capabilities: bytes) -> str:
    """Featuretyp für die tatsächliche Nutzung aus den Capabilities (AdV-vereinfachtes Schema)."""
    from lxml import etree
    root = etree.fromstring(capabilities)
    namen = [n.text.strip() for n in root.iter() if n.tag.split('}')[-1] == 'Name' and n.text
             and n.getparent() is not None and n.getparent().tag.split('}')[-1] == 'FeatureType']
    for bevorzugt in ("ave:Nutzung",):
        if bevorzugt in namen:
            return bevorzugt
    kand = [n for n in namen if n.split(':')[-1].lower() == 'nutzung']
    if not kand:
        raise ValueError(f"Kein Nutzung-Featuretyp in den Capabilities: {namen[:20]}")
    return kand[0]


def fetch_alkis_he():
    cap = quellen.safe_get(ALKIS_HE, params={'SERVICE': 'WFS', 'REQUEST': 'GetCapabilities', 'VERSION': '2.0.0'},
                      timeout=(20, 90)).content
    (ROOT / 'inputs').mkdir(exist_ok=True)
    (ROOT / 'inputs' / 'alkis_capabilities.xml').write_bytes(cap)
    typ = nutzung_typ(cap)
    erg = quellen.fetch_alkis(ALKIS_HE, typ, f'HVBG Hessen ALKIS Vereinfacht {typ}')
    erg['featuretyp'] = typ
    return erg


def gebaeude_zeilen(fc: dict) -> list:
    """INSPIRE-Gebäude (EPSG:4326-GeoJSON aus hessen_wfs) -> Zeilen für die Ebene gebauede_amtlich."""
    rows = []
    for feat in fc['features']:
        geom = imp.polygonal(imp.transform(imp.XY.transform, shape(feat['geometry'])).intersection(imp.BBOX))
        if geom is None:
            continue
        p = feat['properties']
        rows.append((geom, dict(objekt_id=str(feat.get('id')), quelle='HVBG Hessen INSPIRE Gebäude 3D LoD2 (WFS)',
                                hoehe_m=p.get('measuredHeight'),
                                pruefstatus='amtliche Geometrie aus INSPIRE-GML, Grundriss projiziert, prüfen',
                                bemerkung=f"Höhe: {p.get('height_source')}")))
    return rows


def cache_passt(raw: Path, aoi) -> bool:
    """Zwischengespeicherte WFS-Seiten nur nutzen, wenn sie für dasselbe Gebiet geholt wurden."""
    marke = raw / 'aoi.json'
    if not list(raw.glob('page_*.gml')) or not marke.exists():
        return False
    return [round(v, 1) for v in json.loads(marke.read_text())] == [round(v, 1) for v in aoi]


def download_buildings_he(*, force=False):
    from hessen_wfs import fetch_hessen_wfs, load_inspire_pages
    raw = ROOT / 'inputs' / 'hessen_wfs'
    if force or not cache_passt(raw, imp.AOI):
        for alt in raw.glob('page_*.gml'):
            alt.unlink()
        fetch_hessen_wfs(imp.AOI, raw)
        (raw / 'aoi.json').write_text(json.dumps(list(imp.AOI)))
    fc, info = load_inspire_pages(raw, imp.AOI)
    if not fc['features']:
        raise ValueError('Hessen WFS: keine Gebäude im Untersuchungsgebiet')
    count = imp.output('gebauede_amtlich', gebaeude_zeilen(fc))
    quellen.save_json(ROOT / 'data' / 'lod2_3d_oberflaechen.json', {'source_crs': 'EPSG:25832', 'surfaces': info['surfaces']})
    ohne = sum(1 for f in fc['features'] if f['properties'].get('measuredHeight') is None)
    return {'buildings': count, 'ohne_hoehe': ohne, 'raw_surfaces_3d': info['3d_surface_count'],
            'files': info['files'], 'warnings': len(info['warnings'])}


def run(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--nur-osm', action='store_true')
    ap.add_argument('--ohne-alkis', action='store_true')
    ap.add_argument('--force-lod2', action='store_true', help='Hessen-WFS neu abfragen statt inputs/hessen_wfs zu nutzen')
    ap.add_argument('--mitte', type=float, nargs=2, metavar=('X', 'Y'),
                    help='Mitte des Importgebiets in EPSG:25832 (wird in standort.json gespeichert)')
    ap.add_argument('--mitte-ll', type=float, nargs=2, metavar=('BREITE', 'LAENGE'),
                    help='Mitte als geografische Breite und Länge (WGS84), statt --mitte')
    ap.add_argument('--fenster', type=float, metavar='M', help='Kantenlänge des Importgebiets in m (Vorgabe standort.json)')
    args = ap.parse_args(argv)
    print('Importgebiet', [round(v, 1) for v in imp.AOI], f'({imp.AOI[2]-imp.AOI[0]:.0f} x {imp.AOI[3]-imp.AOI[1]:.0f} m), Mitte',
          imp.KONFIG.get('mitte_epsg25832'), flush=True)
    if not imp.GPKG.exists():
        from gpkg_anlegen import anlegen
        print('GeoPackage fehlt, leere Vorlage angelegt:', anlegen(imp.GPKG), flush=True)
    else:
        from gpkg_anlegen import gebiet_aktualisieren
        if gebiet_aktualisieren(imp.GPKG):
            print('Untersuchungsgebiet auf', [round(v, 1) for v in imp.AOI], 'gesetzt', flush=True)
    steps = [('lod2_hessen', lambda: download_buildings_he(force=args.force_lod2)), ('osm', quellen.download_osm),
             ('alkis_nutzung_hessen', fetch_alkis_he)]
    if args.nur_osm:
        steps = [steps[1]]
    elif args.ohne_alkis:
        steps = steps[:2]
    checks = {}
    for name, fn in steps:
        print(f'\n--- {name} ---', flush=True)
        try:
            res = fn()
            checks[name] = {'status': 'OK', 'result': res}
            print(json.dumps(res, ensure_ascii=False, default=str)[:1000], flush=True)
        except Exception as exc:
            checks[name] = {'status': 'FAILED', 'error': str(exc), 'error_type': type(exc).__name__}
            print(f'FEHLER {name}: {type(exc).__name__}: {exc}', file=sys.stderr, flush=True)
    try:
        material = effective_and_report()
        checks['bodenmaterial_1m'] = {'status': 'OK', 'result': {k: material[k] for k in (
            'fallback_anteil_boden_prozent', 'nachkartierte_bodenflaeche_m2', 'fallback_flaeche_m2') if k in material}}
    except Exception as exc:
        checks['bodenmaterial_1m'] = {'status': 'FAILED', 'error': str(exc)}
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'site': imp.KONFIG['name'],
              'aoi_epsg25832': imp.AOI, 'mitte_epsg25832': imp.KONFIG.get('mitte_epsg25832'),
              'fenster_m': imp.KONFIG.get('fenster_m'), 'datasources': checks,
              'hof': 'PROVISORISCH' if 'provisorisch' in imp.HOF.read_text(encoding='utf-8') else 'vermessen',
              'warning': 'Datenstand/Materialzuordnung ungeprüft. Default-Pflaster bleibt für Lücken.'}
    quellen.save_json(ROOT / 'data' / 'autoimport_status.json', report)
    print('\nSTATUS:', ROOT / 'data' / 'autoimport_status.json')
    if checks.get('osm', {}).get('status') != 'OK':
        return 2
    if not args.nur_osm and checks.get('lod2_hessen', {}).get('status') != 'OK':
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(run())
