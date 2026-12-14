#!/usr/bin/env python3
"""Read official CityGML LoD2 downloads (.gml/.xml/.zip or a directory).

Preserves input XYZ polygons, limits results to the AOI, and never fills
missing building heights. Source CRS must be declared, not inferred from
coordinates. Only CityGML 1/2 GroundSurface/RoofSurface/WallSurface supported.
"""
from __future__ import annotations
from pathlib import Path, PurePosixPath
import tempfile
from zipfile import ZipFile
from citygml_import import parse_file


def _iter_sources(source):
    if isinstance(source, (list, tuple)):
        paths = [Path(p) for p in source]
    else:
        source = Path(source)
        if not source.exists():
            raise FileNotFoundError(source)
        paths = sorted(p for p in source.rglob('*') if p.is_file()) if source.is_dir() else [source]
    for p in paths:
        if p.suffix.lower() in ('.gml', '.xml'):
            yield (p.name, p)
        elif p.suffix.lower() == '.zip':
            with ZipFile(p) as zf, tempfile.TemporaryDirectory(prefix='kc_gml_') as temp:
                # Extract a bounded set of member files to an isolated directory;
                # never trust archive paths and never unpack unrelated data.
                for index, member in enumerate(zf.infolist()):
                    base=PurePosixPath(member.filename)
                    if member.is_dir() or base.suffix.lower() not in ('.gml','.xml'):
                        continue
                    if member.file_size > 600_000_000:
                        raise ValueError(f'CityGML ZIP member too large: {member.filename}')
                    dst=Path(temp)/f'{index:05d}_{base.name}'
                    with zf.open(member) as src, open(dst,'wb') as out:
                        import shutil
                        shutil.copyfileobj(src,out)
                    yield (f"{p.name}!{member.filename}", dst)


def load_citygml(source, site_aoi_bounds, source_crs='EPSG:25832'):
    """Return merged FeatureCollection and preserved raw 3D polygons."""
    features=[]; surfaces=[]; warnings=[]; inspected=0; files=[]
    for label, path in _iter_sources(source):
        inspected+=1
        fc, diag=parse_file(path,source_crs=source_crs,aoi_bounds=site_aoi_bounds)
        files.append({'name':label, 'within_aoi':len(fc['features']), 'surfaces':len(diag['surfaces'])})
        for feat in fc['features']:
            feat['properties']['source_file']=label
            feat['properties']['source_format']='CityGML_1_or_2'
        features.extend(fc['features'])
        for surf in diag['surfaces']:
            surf['source_file']=label
        surfaces.extend(diag['surfaces'])
        warnings.extend(diag['warnings'])
    if not inspected:
        raise ValueError('No .gml, .xml or ZIP-contained CityGML files found')
    # Deduplicate globally unique CityGML IDs appearing in overlapping tiles.
    unique={}
    for feat in features:
        unique.setdefault(str(feat['id']),feat)
    kept_ids=set(unique)
    surfaces_unique=[]; seen_surfaces=set()
    for surf in surfaces:
        identifier=surf['building_id']
        if identifier not in kept_ids:continue
        if unique[identifier]['properties']['source_file']!=surf['source_file']:continue
        key=(identifier,surf['kind'],str(surf['ring_xyz']))
        if key not in seen_surfaces:
            surfaces_unique.append(surf);seen_surfaces.add(key)
    surfaces=surfaces_unique
    return {'type':'FeatureCollection','features':list(unique.values())}, {
        'source_crs':source_crs,'source':str(source),'files':files,'inspected_files':inspected,
        'surfaces':surfaces,'warnings':warnings,'3d_surface_count':len(surfaces),
        'limitations':'Only CityGML 1/2 ground, roof and wall rings; source vertical datum retained unchanged'}
