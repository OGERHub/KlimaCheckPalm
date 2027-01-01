#!/usr/bin/env python3
"""CityGML 1/2 local LoD2 extractor: 3D surfaces + verified building footprints.

Incorporates ground surfaces when present; otherwise projects roof polygons and
marks that approximation. This is an import adapter, not a CityGML renderer.
"""
import argparse
import json
from pathlib import Path
import re
from time import monotonic
from lxml import etree
from shapely.geometry import Polygon, mapping, box
from shapely.ops import unary_union
from pyproj import Transformer
import numpy as np
import shapely


def transform(f, geom):
    """Ersatz für das veraltete shapely.ops.transform (Shapely 2): f = pyproj Transformer.transform, 2D."""
    return shapely.transform(geom, lambda c: np.column_stack(f(c[:, 0], c[:, 1])))


def tag_name(tag):
    return tag.split('}')[-1] if isinstance(tag,str) else ''


def parse_poslist(node):
    s = (node.text or '').strip()
    if not s:return None
    try:values=[float(v) for v in s.replace(',',' ').split()]
    except ValueError:return None
    dimension=node.get('srsDimension') or node.get('dimension')
    if dimension is None:
        for ancestor in node.iterancestors():
            dimension=ancestor.get('srsDimension') or ancestor.get('dimension')
            if dimension:break
    dims=int(dimension) if dimension and dimension.isdigit() else 3
    if len(values)%dims!=0 and len(values)%2==0:dims=2
    if len(values)%dims:return None
    return [values[i:i+dims] for i in range(0,len(values),dims)]


def rings_of_surface(surface):
    result=[]
    for node in surface.iter():
        if tag_name(node.tag)=='posList':
            ring=parse_poslist(node)
            if ring and len(ring)>=4: result.append(ring)
        elif tag_name(node.tag)=='coordinates':
            try:
                ring=[[float(x) for x in tok.split(',')] for tok in (node.text or '').strip().split()]
                if len(ring)>=4: result.append(ring)
            except ValueError: pass
    return result


def _ring(node):
    for n in node.iter():
        if tag_name(n.tag)=='posList':
            r=parse_poslist(n)
            if r and len(r)>=4:return r
        elif tag_name(n.tag)=='coordinates':
            try:
                r=[[float(x) for x in tok.split(',')] for tok in (n.text or '').strip().split()]
                if len(r)>=4:return r
            except ValueError:pass
    return None


def polygons_of_surface(surface):
    """(Außenring, [Innenringe]) je gml:Polygon; Innenringe (Innenhöfe) bleiben Löcher."""
    out=[]
    for poly in surface.iter():
        if tag_name(poly.tag)!='Polygon':continue
        ext=None;holes=[]
        for child in poly:
            if tag_name(child.tag) in ('exterior','outerBoundaryIs'):ext=_ring(child)
            elif tag_name(child.tag) in ('interior','innerBoundaryIs'):
                r=_ring(child)
                if r:holes.append(r)
        if ext:out.append((ext,holes))
    return out


def ground_shape(coords, holes=()):
    if len(coords)<4:return None
    def xy(c):
        r=[(p[0],p[1]) for p in c]
        if r[0]!=r[-1]:r.append(r[0])
        return r
    poly=Polygon(xy(coords),[xy(h) for h in holes if len(h)>=4])
    if not poly.is_valid:poly=poly.buffer(0)
    return poly if not poly.is_empty and poly.area>0.1 else None


def _eigene(obj):
    """obj und seine Nachfahren ohne eingeschachtelte BuildingParts (B13, creu 28.12.2026: jeder Teil ist ein
    eigenes Objekt mit eigenem Grundriss, eigener Kennung und Höhe; nichts doppelt)."""
    yield obj
    stapel=list(obj)[::-1]
    while stapel:
        n=stapel.pop()
        if tag_name(n.tag)=='BuildingPart':continue
        yield n
        stapel.extend(list(n)[::-1])


def _objekt(obj, bid, path, source_crs, transformer, site_mask):
    """(Feature, Flächen) eines Gebäudes oder BuildingParts aus seinen eigenen Flächen; sonst (None, Warnung) oder
    (None, None) außerhalb des Gebiets."""
    groups={'ground':[],'roof':[],'wall':[]}
    flaechen={'ground':[],'roof':[]}       # (Außenring, Innenringe) für die Grundrisse
    building_surfaces=[]
    for surf in _eigene(obj):
        typ=tag_name(surf.tag)
        if typ not in ('GroundSurface','RoofSurface','WallSurface'):continue
        name={'GroundSurface':'ground','RoofSurface':'roof','WallSurface':'wall'}[typ]
        if name in flaechen:
            flaechen[name].extend(polygons_of_surface(surf))
        for ring in rings_of_surface(surf):
            groups[name].append(ring)
            building_surfaces.append({'building_id':bid,'kind':name,'ring_xyz':ring,'source_crs':source_crs,'source_file':Path(path).name})
    source_kind='GroundSurface'
    paths=flaechen['ground'] or [(r,[]) for r in groups['ground']]
    if not paths:
        paths=flaechen['roof'] or [(r,[]) for r in groups['roof']];source_kind='projected_RoofSurface_CHECK'
    polygons=[p for ring,holes in paths if (p:=ground_shape(ring,holes)) is not None]
    if not polygons:
        return None, {'building_id':bid,'error':'No usable ground/roof surface; skipped'}
    geom=unary_union(polygons)
    if not geom.is_valid:geom=geom.buffer(0)
    if site_mask is not None and not geom.intersects(site_mask):
        return None, None
    geom4326=transform(transformer.transform, geom)
    mh=None
    for n in _eigene(obj):
        if tag_name(n.tag)=='measuredHeight':
            try:mh=float(n.text.strip());break
            except (AttributeError,ValueError):pass
    height_source='CityGML measuredHeight' if mh is not None else 'missing'
    if mh is None and groups['ground'] and groups['roof']:
        zr=[p[2] for ring in groups['roof'] for p in ring if len(p)>2]
        zg=[p[2] for ring in groups['ground'] for p in ring if len(p)>2]
        if zr and zg:
            h=max(zr)-min(zg)
            if 0.5 <= h <= 300:
                mh=h;height_source='geometric_z_extent_from_roof_and_ground'
    return {'type':'Feature','id':bid,'geometry':mapping(geom4326),
            'properties':{'measuredHeight':mh,'height_source_citygml':height_source,
                          'footprint_source':source_kind, 'source_file':Path(path).name}}, building_surfaces


def parse_file(path, source_crs='EPSG:25832', aoi_bounds=None):
    """Reads GML in streaming mode; exports geographic footprint GeoJSON.

    Keep 3D surfaces in source CRS because elevation reference depends on the file.
    """
    transformer=Transformer.from_crs(source_crs,'EPSG:4326',always_xy=True)
    site_mask=None
    if aoi_bounds is not None:
        # AOI is defined in EPSG:25832; intersect before converting to GeoJSON.
        if source_crs.upper() != 'EPSG:25832':
            t=Transformer.from_crs('EPSG:25832',source_crs,always_xy=True)
            corners=[t.transform(x,y) for x,y in ((aoi_bounds[0],aoi_bounds[1]),(aoi_bounds[0],aoi_bounds[3]),(aoi_bounds[2],aoi_bounds[1]),(aoi_bounds[2],aoi_bounds[3]))]
            site_mask=box(min(p[0] for p in corners),min(p[1] for p in corners),max(p[0] for p in corners),max(p[1] for p in corners))
        else:
            site_mask=box(*aoi_bounds)
    features=[];surfaces=[];warnings=[]
    context=etree.iterparse(str(path),events=('end',),huge_tree=True,recover=False)
    gelesen, zuletzt = 0, monotonic()
    for _, building in context:
        if tag_name(building.tag)!='Building':continue
        gelesen += 1
        jetzt = monotonic()
        if jetzt - zuletzt >= 5:
            print(f'CityGML {Path(path).name}: {gelesen} Gebäude gelesen', flush=True)
            zuletzt = jetzt
        bid=next((v for k,v in building.attrib.items() if tag_name(k)=='id'),f'building_{len(features)+1}')
        teile=[n for n in building.iterdescendants() if tag_name(n.tag)=='BuildingPart']
        for k,obj in enumerate([building,*teile]):
            oid=bid if obj is building else next((v for kk,v in obj.attrib.items() if tag_name(kk)=='id'),f'{bid}_part{k}')
            ft,rest=_objekt(obj,oid,path,source_crs,transformer,site_mask)
            if ft is None:
                # Gebäude nur aus Teilen hat keine eigenen Flächen: keine Warnung (B13)
                if rest and not (obj is building and teile):warnings.append(rest)
                continue
            features.append(ft);surfaces.extend(rest)
        building.clear()
        while building.getprevious() is not None:del building.getparent()[0]
    return {'type':'FeatureCollection','features':features}, {'surfaces':surfaces,'warnings':warnings,'source_crs':source_crs}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('citygml',help='Input .gml / .xml file (LoD2 in source CRS)')
    p.add_argument('--source-crs',default='EPSG:25832')
    p.add_argument('--out',default='lod2_citygml_footprints.geojson')
    args=p.parse_args()
    feat,geometry=parse_file(args.citygml,args.source_crs)
    Path(args.out).write_text(json.dumps(feat,ensure_ascii=False,indent=2))
    Path(args.out).with_suffix('.3d.json').write_text(json.dumps(geometry,ensure_ascii=False))
    print('Buildings:',len(feat['features']),'3D surfaces:',len(geometry['surfaces']),'warnings:',len(geometry['warnings']))
    print('Use the GeoJSON with pilot_import.py --site SITE --official-geojson',args.out)

if __name__=='__main__':main()
