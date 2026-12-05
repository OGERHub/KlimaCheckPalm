"""Projektbezogene GeoPackage-Vorlagen für die Nachkartierung im Auswertekern."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from klimacheck_core.ablage import sha256
from klimacheck_core.meldungen import Meldung
from klimacheck_core.standort import PALM_BODENTYPEN, welt_zu_modell

from . import opendata


def ordner(projekt: Path) -> Path:
    return projekt / 'eingaben' / 'vektorvorlagen'


def vorlagen(projekt: Path) -> dict:
    ebenen = {}
    for pfad in sorted(ordner(projekt).glob('gpkg_*/kartenausschnitt.json')):
        ebenen.update(json.loads(pfad.read_text(encoding='utf-8')))
    return ebenen


def _zahlencode(wert):
    if type(wert) is int or (type(wert) is float and wert.is_integer()):
        return int(wert)
    if isinstance(wert, str):
        wert = wert.strip()
        if len(wert) <= 10 and wert.isascii() and wert.isdecimal():
            return int(wert)
    return None


def _attribute(props, katalog):
    p = {str(k).strip().casefold(): v for k, v in props.items()}
    info = {feld: opendata._messwert(p.get(feld)) for feld in (
        'hoehe_m', 'krone_m', 'kronenradius_m', 'kronenansatz_m')}
    if info['krone_m'] is None:
        info['krone_m'] = opendata._messwert(p.get('kronendurchmesser_m'))
    info['art'] = str(p.get('art') or p.get('baumart') or p.get('botanischer_name') or '')
    dichte = p.get('dichteklasse')
    if dichte in ('licht', 'mittel', 'dicht'):
        info['dichteklasse'] = dichte
    code = _zahlencode(p.get('boden_code'))
    referenz = p.get('boden_ref')
    material = katalog['materialien'].get(str(code)) if not referenz or referenz == f'katalog:boden:{code}' else None
    if material:
        info['material'] = material['name']
    boden = _zahlencode(p.get('boden_typ'))
    if boden in (0, *PALM_BODENTYPEN):
        info['boden_typ'] = boden
    if ((p.get('boden_code') is not None and not material) or (p.get('boden_typ') is not None and 'boden_typ' not in info)
            or (material and 'water_type' in material['palm'] and info.get('boden_typ', 0))):
        info['code_unbekannt'] = True
    return info


def _objekte(geometrie, kern, rahmen):
    from shapely import get_parts

    if geometrie.geom_type in ('Polygon', 'MultiPolygon'):
        polygone = opendata.polygon_koordinaten(geometrie, rahmen)
        if polygone:
            yield 'flaeche', polygone
    elif geometrie.geom_type in ('Point', 'MultiPoint'):
        for punkt in get_parts(geometrie):
            u, v = welt_zu_modell(kern, punkt.x, punkt.y)
            if 0 <= u < kern.form[1] * kern.zelle and 0 <= v < kern.form[0] * kern.zelle:
                yield 'punkt', [punkt.x, punkt.y]
    elif geometrie.geom_type in ('LineString', 'MultiLineString'):
        linien = [[(x, y) for x, y, *_ in linie.coords]
                  for linie in get_parts(geometrie.intersection(rahmen))
                  if linie.geom_type == 'LineString' and not linie.is_empty]
        if linien:
            yield 'linie', linien


def zuschneiden(datei, kennung, dateiname, quelle, kern, katalog):
    import fiona
    import numpy as np
    from fiona.errors import FionaError
    from pyproj import CRS, Transformer
    from pyproj.exceptions import ProjError
    from shapely import transform
    from shapely.errors import GEOSException
    from shapely.geometry import shape

    rahmen = opendata.kartenrahmen(kern)
    ziel = CRS.from_epsg(kern.epsg)
    daten, meldungen = {}, []
    try:
        ebenen = fiona.listlayers(datei, enabled_drivers=['GPKG'])
        for index, name in enumerate(ebenen):
            gruppen = {}
            with fiona.open(datei, layer=name, enabled_drivers=['GPKG']) as ebene:
                if ebene.schema['geometry'] in ('None', None):
                    continue
                if not ebene.crs:
                    meldungen.append({'ebene': name, 'grund': 'no_crs'})
                    continue
                crs = CRS.from_user_input(ebene.crs_wkt)
                if 'undefined' in crs.name.lower():
                    meldungen.append({'ebene': name, 'grund': 'no_crs'})
                    continue
                vor = Transformer.from_crs(ziel, crs, always_xy=True)
                zurueck = Transformer.from_crs(crs, ziel, always_xy=True)
                for feature in ebene.filter(bbox=vor.transform_bounds(*rahmen.bounds)):
                    if feature.geometry is None:
                        continue
                    g = transform(shape(feature.geometry),
                                  lambda xy: np.column_stack(zurueck.transform(xy[:, 0], xy[:, 1])))
                    props = feature.properties
                    titel = next((str(props[k]) for k in ('name', 'art', 'bezeichnung') if props.get(k)), str(feature.id))
                    info = _attribute(props, katalog)
                    for teil, (typ, koordinaten) in enumerate(_objekte(g, kern, rahmen)):
                        gruppen.setdefault(typ, []).append({
                            'kennung': f'{feature.id}:{teil}', 'bezeichnung': titel,
                            'koordinaten': koordinaten, **info,
                        })
            if not gruppen:
                meldungen.append({'ebene': name, 'grund': 'no_features'})
            for typ, objekte in gruppen.items():
                label = f'{dateiname} · {name}'
                if len(gruppen) > 1:
                    label += f' ({typ})'
                daten[f'{kennung}_{index}_{typ}'] = {'titel': label, 'quelle': quelle, 'typ': typ, 'objekte': objekte}
    except (FionaError, ProjError, GEOSException, ValueError) as exc:
        raise Meldung('msg.vector.invalid', 'GeoPackage kann nicht gelesen oder räumlich verarbeitet werden',
                      nur_protokoll={'diagnostic_detail': str(exc)}) from exc
    return daten, meldungen


def ablegen(projekt, datei, name, kern, katalog, quelle='', stand='', lizenz=''):
    if datei.suffix.lower() != '.gpkg':
        raise Meldung('msg.vector.invalid', 'GeoPackage kann nicht gelesen oder räumlich verarbeitet werden')
    with datei.open('rb') as f:
        header = f.read(72)
    if not header.startswith(b'SQLite format 3\x00') or header[68:72] not in (b'GPKG', b'GP10', b'GP11'):
        raise Meldung('msg.vector.invalid', 'GeoPackage kann nicht gelesen oder räumlich verarbeitet werden')
    digest = sha256(datei)
    kennung = 'gpkg_' + digest
    name = Path(name).name
    basis = ordner(projekt)
    ziel = basis / kennung
    daten, meldungen = zuschneiden(datei, kennung, name, quelle.strip() or name, kern, katalog)
    if not daten:
        # Für eine einzelne Datei ohne kartierbare Objekte den konkreten Befund zurückgeben.
        return {'ebenen': [], 'befunde': meldungen}
    if not ziel.is_dir():
        basis.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.vorlage-', dir=basis) as temp:
            staging = Path(temp)
            datei.replace(staging / 'original.gpkg')
            opendata._json(staging / 'kartenausschnitt.json', daten)
            opendata._json(staging / 'herkunft.json', {
                'originaldatei': name, 'sha256': digest, 'quelle': quelle.strip() or name,
                'datenstand': stand.strip() or None, 'lizenz': lizenz.strip() or None,
                'upload_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'ziel_epsg': kern.epsg, 'auswertekern': list(opendata.kartenrahmen(kern).exterior.coords),
                'befunde': meldungen,
            })
            try:
                staging.rename(ziel)
            except OSError:
                if not (ziel / 'kartenausschnitt.json').is_file():
                    raise
    return {'ebenen': list(daten), 'befunde': meldungen}
