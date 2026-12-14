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
import hashlib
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
from texte import T  # noqa: E402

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
    return quellen.fetch_alkis(ALKIS_HE, typ, f'HVBG Hessen ALKIS Vereinfacht {typ}', capabilities=cap)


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
    if [round(v, 1) for v in json.loads(marke.read_text())] != [round(v, 1) for v in aoi]:
        return False
    manifest = raw / 'wfs_download_manifest.json'
    if manifest.is_file():
        seiten = json.loads(manifest.read_text()).get('pages', [])
        return bool(seiten) and all((p := raw/s['file']).is_file() and
                                    hashlib.sha256(p.read_bytes()).hexdigest() == s['sha256'] for s in seiten)
    return True  # Altdaten ohne Abrufbeleg bleiben lesbar und gelten als ungeprüft.


def download_buildings_he(*, force=False):
    from hessen_wfs import fetch_hessen_wfs, load_inspire_pages
    raw = ROOT / 'inputs' / 'hessen_wfs'
    manifest = raw / 'wfs_download_manifest.json'
    if force or not cache_passt(raw, imp.AOI):
        dateien, abruf = fetch_hessen_wfs(imp.AOI, raw)
        (raw / 'aoi.json').write_text(json.dumps(list(imp.AOI)))
    else:
        abruf = json.loads(manifest.read_text()) if manifest.is_file() else {}
        dateien = [raw / s['file'] for s in abruf['pages']] if 'pages' in abruf else None
    fc, info = load_inspire_pages(raw, imp.AOI, dateien=dateien)
    rows = gebaeude_zeilen(fc)
    if info['warnings'] or any(p['hoehe_m'] is None for _, p in rows):
        from wfs_abruf import Unvollstaendig
        raise Unvollstaendig('LoD2 enthält Gebäude ohne modellierbare Geometrie oder Höhe', abruf.get('feature_count', 0))
    count = imp.output('gebauede_amtlich', rows)
    quellen.save_json(ROOT / 'data' / 'lod2_3d_oberflaechen.json', {'source_crs': 'EPSG:25832', 'surfaces': info['surfaces']})
    ohne = sum(1 for f in fc['features'] if f['properties'].get('measuredHeight') is None)
    return {'buildings': count, 'uebernommen': count, 'ohne_hoehe': ohne, 'raw_surfaces_3d': info['3d_surface_count'],
            'files': info['files'], 'warnings': len(info['warnings']), 'abruf': abruf,
            'status': abruf.get('status') if abruf.get('status') in quellen.ABGESCHLOSSEN else 'UNVERIFIED'}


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
    print(T('cli.site.import_area', area=str([round(v, 1) for v in imp.AOI]), width=f'{imp.AOI[2]-imp.AOI[0]:.0f}',
            height=f'{imp.AOI[3]-imp.AOI[1]:.0f}', centre=str(imp.KONFIG.get('mitte_epsg25832'))), flush=True)
    if not imp.GPKG.exists():
        from gpkg_anlegen import anlegen
        print(T('cli.site.gpkg_created', path=str(anlegen(imp.GPKG))), flush=True)
    else:
        from gpkg_anlegen import gebiet_aktualisieren
        if gebiet_aktualisieren(imp.GPKG):
            print(T('cli.site.study_area_set', area=str([round(v, 1) for v in imp.AOI])), flush=True)
    steps = [('lod2_hessen', lambda: download_buildings_he(force=args.force_lod2), laender.url('he', 'lod2'), True),
             ('osm', quellen.download_osm, 'OpenStreetMap / Overpass', True),
             ('alkis_nutzung_hessen', fetch_alkis_he, ALKIS_HE, False)]
    if args.nur_osm:
        steps = [steps[1]]
    elif args.ohne_alkis:
        steps = steps[:2]
    checks = {}
    report = {'checked_at_utc': datetime.now(timezone.utc).isoformat(), 'site': imp.KONFIG['name'],
              'aoi_epsg25832': imp.AOI, 'mitte_epsg25832': imp.KONFIG.get('mitte_epsg25832'),
              'fenster_m': imp.KONFIG.get('fenster_m'), 'datasources': checks,
              'hof': 'PROVISORISCH' if 'provisorisch' in imp.HOF.read_text(encoding='utf-8') else 'vermessen',
              'warning': 'Datenstand/Materialzuordnung ungeprüft. Default-Pflaster bleibt für Lücken.'}
    dgm_gebiet = imp.KONFIG.get('dgm1_gebiet_epsg25832', imp.AOI)
    if not args.nur_osm and imp.KONFIG.get('dgm1'):
        from dgm1 import abrufen
        steps.insert(0, ('dgm1', lambda: abrufen('HE', ROOT, dgm_gebiet), laender.url('he', 'dgm1'), True))
    if not args.nur_osm and imp.KONFIG.get('dgm1') and imp.KONFIG.get('dom1'):
        from dgm1 import abrufen
        steps.append(('dom1', lambda: abrufen('HE', ROOT, dgm_gebiet, 'dom1'), laender.url('he', 'dom1'), False))
    quellen.abrufschritte(steps, report, gebiete={'dgm1': dgm_gebiet, 'dom1': dgm_gebiet})
    try:
        material = effective_and_report()
        checks['bodenmaterial_1m'] = {'status': 'OK', 'result': {k: material[k] for k in (
            'fallback_anteil_boden_prozent', 'nachkartierte_bodenflaeche_m2', 'fallback_flaeche_m2') if k in material}}
    except Exception as exc:
        checks['bodenmaterial_1m'] = {'status': 'FAILED', 'error': str(exc)}
    quellen.save_json(ROOT / 'data' / 'autoimport_status.json', report, atomar=True)
    print('\n' + T('cli.site.status_file', path=str(ROOT / 'data' / 'autoimport_status.json')))
    if checks['osm']['status'] in quellen.ABRUFFEHLER:
        return 2
    if not args.nur_osm and checks['lod2_hessen']['status'] in quellen.ABRUFFEHLER:
        return 3
    if 'dgm1' in checks and checks['dgm1']['status'] != 'OK':
        return 5
    return 0 if checks['bodenmaterial_1m']['status'] == 'OK' else 4


if __name__ == '__main__':
    sys.exit(run())
