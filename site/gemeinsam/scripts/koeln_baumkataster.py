"""Amtliche Kölner Baumpunkte als Referenz für die Nachkartierung laden."""
from __future__ import annotations

import hashlib
import math

import geopandas as gpd
from pyproj import CRS, Transformer
from shapely.geometry import box

import import_referenzen as imp
import laender
import quellen
import wfs_abruf as wfs


QUELLE = laender.quelle('nrw', 'baumkataster_koeln')
UTM = CRS.from_epsg(25832)


def im_suchraum(gebiet):
    suchraum = QUELLE['suchraum']
    x, y = imp.XY.transform(*suchraum['zentrum_wgs84'])
    d = suchraum['halbe_kantenlaenge_m']
    return box(x - d, y - d, x + d, y + d).intersects(box(*gebiet))


def _abdeckung(typ):
    rahmen = next((n for n in typ if wfs.lokal(n.tag) == 'WGS84BoundingBox'), None)
    if rahmen is None:
        return None
    ecken = {wfs.lokal(n.tag): n.text or '' for n in rahmen}
    try:
        west, sued = map(float, ecken.get('LowerCorner', '').split())
        ost, nord = map(float, ecken.get('UpperCorner', '').split())
    except ValueError:
        return None
    if -180 <= west < ost <= 180 and -90 <= sued < nord <= 90:
        return [west, sued, ost, nord]
    return None


def _abfrage(capabilities, gebiet):
    root = wfs.xml(capabilities)
    if root.get('version') != '2.0.0':
        raise ValueError('Kölner Baumkataster lieferte keine WFS-2.0.0-Capabilities')
    typen = [ft for ft in root.iter() if wfs.lokal(ft.tag) == 'FeatureType']
    if len(typen) != 1:
        raise ValueError('Kölner Baumkataster: Baumebene oder ihr KBS ist nicht eindeutig')
    werte = [(wfs.lokal(n.tag), n.text.strip()) for n in typen[0] if n.text and n.text.strip()]
    felder = dict(werte)
    if not felder.get('Name') or not felder.get('DefaultCRS'):
        raise ValueError('Kölner Baumkataster: Name oder Standard-KBS der Baumebene fehlt')
    crs = CRS.from_user_input(felder['DefaultCRS'])
    if crs != UTM and any(CRS.from_user_input(v).to_epsg() == 25832 for k, v in werte if k == 'OtherCRS'):
        crs = UTM
    epsg = crs.to_epsg()
    if epsg is None:
        raise ValueError('Kölner Baumkataster: kein EPSG-Code für das angebotene KBS')
    srs = f'urn:ogc:def:crs:EPSG::{epsg}'
    bounds = Transformer.from_crs(UTM, crs, always_xy=True).transform_bounds(*gebiet)
    if crs.axis_info[0].direction == 'north':
        bounds = (bounds[1], bounds[0], bounds[3], bounds[2])
    bbox = ','.join(map(str, (*bounds, srs)))
    return {'SERVICE': 'WFS', 'VERSION': '2.0.0', 'REQUEST': 'GetFeature',
            'TYPENAMES': felder['Name'], 'SRSNAME': srs, 'BBOX': bbox}, _abdeckung(typen[0])


def abrufen():
    url = QUELLE['url']

    def holen(params):
        antwort = quellen.safe_get(url, params=params)
        return antwort.content, antwort.url

    ziel = imp.ROOT / 'inputs' / 'baumkataster_koeln'
    ziel.mkdir(parents=True, exist_ok=True)
    cap, cap_url = holen({'SERVICE': 'WFS', 'REQUEST': 'GetCapabilities', 'ACCEPTVERSIONS': '2.0.0'})
    p = ziel / 'capabilities.xml'
    p.write_bytes(cap)
    dateien = [{'datei': p.name, 'url': cap_url, 'sha256': hashlib.sha256(cap).hexdigest()}]
    optionen = wfs.optionen(cap)
    params, abdeckung = _abfrage(cap, imp.AOI)
    beleg = {'source': url, 'featuretyp': params['TYPENAMES'], 'lizenz': QUELLE['lizenz'],
             'ordner': 'inputs/baumkataster_koeln', 'dateien': dateien, 'quellgebiet_wgs84': abdeckung}
    gebiet_wgs84 = Transformer.from_crs(UTM, 'EPSG:4326', always_xy=True).transform_bounds(*imp.AOI)
    if abdeckung and not box(*abdeckung).intersects(box(*gebiet_wgs84)):
        imp.output('stadtbaeume', [])
        return {**beleg, 'status': 'OUTSIDE_COVERAGE', 'uebernommen': 0}
    srs = CRS.from_user_input(params['SRSNAME'])
    # Ein im Dienst-KBS umschreibendes Rechteck kann nach Rückprojektion
    # über den Rand des ursprünglichen Modellgebiets hinausragen.
    tr = Transformer.from_crs(UTM, srs, always_xy=True)
    zurueck = Transformer.from_crs(srs, UTM, always_xy=True)
    pruefgebiet = box(*zurueck.transform_bounds(*tr.transform_bounds(*imp.AOI))).buffer(0.1)
    limit = min(optionen['count_default'] or 1000, 1000)
    if optionen['paging'] is False:
        limit = optionen['count_default'] or limit
    seiten, geliefert, erwartet, status = wfs.seiten(holen, params, holen({**params, 'COUNT': limit}),
                                                    paging=optionen['paging'], limit=limit)
    records = []
    for nr, (data, request_url, count) in enumerate(seiten):
        p = ziel / f'seite_{nr:04d}.gml'
        p.write_bytes(data)
        p.with_suffix('.gfs').unlink(missing_ok=True)
        dateien.append({'datei': p.name, 'url': request_url, 'objekte': count,
                        'sha256': hashlib.sha256(data).hexdigest()})
        if not count:
            continue
        daten = gpd.read_file(p, engine='fiona')
        if daten.crs is None or len(daten) != count or 'gml_id' not in daten:
            raise wfs.Unvollstaendig(f'Baumkataster-Seite {nr}: KBS, Kennung oder Objektzahl fehlt', geliefert)
        for _, baum in daten.to_crs(UTM).iterrows():
            g, kennung = baum.geometry, baum['gml_id']
            if (g is None or g.is_empty or g.geom_type != 'Point' or not math.isfinite(g.x)
                    or not math.isfinite(g.y) or not isinstance(kennung, str) or not kennung.strip()
                    or not pruefgebiet.covers(g)):
                raise wfs.Unvollstaendig(f'Baumkataster-Seite {nr}: Kennung oder Punktlage ungültig', geliefert)
            if not imp.BBOX.covers(g):
                continue
            attribute = {str(k).casefold(): str(v).strip() for k, v in baum.items()
                         if k != 'geometry' and v is not None and str(v).strip().lower() not in ('', 'nan')}
            art = next((attribute[k] for k in ('art', 'baumart', 'botanischer_name', 'deutscher_name', 'gattung')
                        if k in attribute), '')
            masse = {}
            for feld, attribut in (('hoehe_m', 'höhe_-_m'), ('krone_m', 'kronendurchmesser_-_m')):
                try:
                    wert = float(attribute.get(attribut, '').replace(',', '.'))
                except ValueError:
                    continue
                if math.isfinite(wert) and wert > 0:
                    masse[feld] = wert
            records.append((g, {'objekt_id': kennung, 'art': art, 'quelle': QUELLE['titel'], **masse,
                                'stand': 'amtlicher WFS-Abruf', 'pruefstatus': 'Positionsreferenz, Modellmaße prüfen'}))
    n = imp.output('stadtbaeume', records)
    return {**beleg, 'uebernommen': n, 'features_returned': geliefert, 'features_matched': erwartet,
            'status': status}
