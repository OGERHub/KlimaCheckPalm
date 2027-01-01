"""Official Hessian INSPIRE 3D buildings WFS 2.0 download + GML extraction.

Never infer missing heights. The source is INSPIRE GML (not CityGML). All
original XML pages are retained, and individual 3D rings are labelled by their
inferred orientation only when enough geometry is present. Network integration
requires a real WFS response and is not claimed by these local unit tests.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import urlencode
import requests
import numpy as np
from lxml import etree
from shapely.geometry import Polygon, mapping, box
from shapely.ops import unary_union
import shapely
from abruf_fortschritt import antwortbloecke


def transform(f, geom):
    """Ersatz für das veraltete shapely.ops.transform (Shapely 2): f = pyproj Transformer.transform, 2D."""
    return shapely.transform(geom, lambda c: np.column_stack(f(c[:, 0], c[:, 1])))
from pyproj import Transformer, CRS

import sys as _sys
_sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import laender  # noqa: E402
import wfs_abruf  # noqa: E402

WFS = laender.url('he', 'lod2')              # Quellenrezept site/gemeinsam/laender/he.json
SRS = 'urn:ogc:def:crs:EPSG::25832'
FEATURE_TYPE = laender.quelle('he', 'lod2')['featuretyp']
MAX_BYTES_PER_PAGE = 100_000_000


def local(tag):
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def parse_xml_safe(data: bytes):
    return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False))


def inspect_wfs(data):
    root = parse_xml_safe(data)
    if local(root.tag) in ('ExceptionReport', 'ServiceExceptionReport'):
        errors = [n.text.strip() for n in root.iter() if local(n.tag) in ('ExceptionText','ServiceException') and n.text]
        raise RuntimeError('WFS exception: ' + '; '.join(errors or [etree.tostring(root, encoding='unicode')[:300]]))
    if local(root.tag) not in ('WFS_Capabilities', 'FeatureCollection'):
        raise ValueError(f'Unexpected XML root {root.tag}; not WFS data')
    return root


def capabilities_info(data):
    root=inspect_wfs(data)
    if local(root.tag)!='WFS_Capabilities': raise ValueError('Not WFS capabilities')
    types=[]
    crss=[]
    for ft in root.iter():
        if local(ft.tag)=='FeatureType':
            name=next((n.text.strip() for n in ft if local(n.tag)=='Name' and n.text),None)
            if name: types.append(name)
            crss.extend(n.text.strip() for n in ft if local(n.tag) in ('DefaultCRS','OtherCRS','DefaultSRS','OtherSRS') and n.text)
    if not any(t == FEATURE_TYPE or t.endswith(':Building') for t in types):
        raise ValueError('Hessen WFS did not advertise a 3D Building feature type: '+repr(types[:20]))
    # WFS service explicitly advertises only these CRS; do not assume UTM
    # is an output SRS merely because the original LoD2 source uses UTM.
    return {'feature_types':types,'crs':sorted(set(crss)),
            'result_paging': next((str(n.text).strip().lower()=='true' for n in root.iter()
                if local(n.tag)=='DefaultValue' and local(n.getparent().tag)=='Constraint'
                and n.getparent().get('name')=='ImplementsResultPaging'), None)}


def request_xml(session, params, *, max_bytes=MAX_BYTES_PER_PAGE):
    try:
        print(f"Hessen-LoD2: {params['REQUEST']}", flush=True)
        r=session.get(WFS,params=params,stream=True,timeout=(15,120),headers={
            'Accept':'application/gml+xml, application/xml;q=0.9, text/xml;q=0.8',
            'User-Agent':'KlimaCheck-HE-NRW/0.1.5 research import'})
        if r.status_code!=200:
            body=(getattr(r,'text','') or '')[:350]
            raise RuntimeError(f'WFS HTTP {r.status_code} ({getattr(r,"url",WFS)}): {body}')
        buf=bytearray()
        for block in antwortbloecke(r):
            buf.extend(block)
            if len(buf)>max_bytes: raise RuntimeError('WFS page exceeded safety limit')
        data=bytes(buf)
        if not data.lstrip().startswith(b'<'):
            raise RuntimeError('WFS did not return XML')
        inspect_wfs(data)
        return data, getattr(r,'url',WFS+'?'+urlencode(params))
    finally:
        if 'r' in locals() and hasattr(r,'close'):r.close()


def _epsg(crs):
    import re
    m=re.search(r'(?:/|::|:)(4326|7423|25832)$', str(crs))
    if not m: raise ValueError(f'Unsupported/unknown GML CRS: {crs!r}')
    return int(m.group(1))


def _query_candidates(info, bounds):
    """Use only advertised output CRS, bbox always in its stated CRS.

    EPSG:4326 WFS 2.0 BBOX order is latitude, longitude, as are
    EPSG:7423 horizontal axes. The AOI is supplied in UTM 32N.
    """
    supported={_epsg(s) for s in info['crs'] if re.search(r'(4326|7423|25832)$',s)}
    x0,y0,x1,y1=bounds
    transformer=Transformer.from_crs('EPSG:25832','EPSG:4326',always_xy=True)
    corners=[transformer.transform(x,y) for x,y in ((x0,y0),(x0,y1),(x1,y0),(x1,y1))]
    lons=[p[0] for p in corners];lats=[p[1] for p in corners]
    latlon_bbox=(min(lats),min(lons),max(lats),max(lons))
    candidates=[]
    if 7423 in supported:
        candidates.append(('EPSG7423_3D','urn:ogc:def:crs:EPSG::7423',latlon_bbox,
                           'urn:ogc:def:crs:EPSG::4326'))
    if 4326 in supported:
        candidates.append(('EPSG4326_2D','urn:ogc:def:crs:EPSG::4326',latlon_bbox,
                           'urn:ogc:def:crs:EPSG::4326'))
    if 25832 in supported:
        candidates.append(('EPSG25832_UTM','urn:ogc:def:crs:EPSG::25832',bounds,
                           'urn:ogc:def:crs:EPSG::25832'))
    if not candidates:raise RuntimeError('WFS advertises no supported CRS for this importer: '+repr(info['crs']))
    return candidates


def _geometry_validity(root, source_crs):
    """Check nondegenerate coordinates before accepting any GML page."""
    count=0;nonzero=0;in_bounds=0;examples=[]
    for node in root.iter():
        if local(node.tag)!='posList':continue
        if 'LinearRing' not in {local(p.tag) for p in node.iterancestors()}:continue
        count+=1
        pts=poslist(node)
        if not pts:continue
        try: epsg=_epsg(_node_crs(node,source_crs))
        except ValueError: continue
        if all(all(abs(v)<1e-8 for v in p) for p in pts):continue
        nonzero+=1
        # Reject malformed geographic / projected values, including swapped axes.
        if epsg==25832:
            ok=any(100000<p[0]<900000 and 5000000<p[1]<6200000 for p in pts)
        else:
            ok=any(45<p[0]<56 and 5<p[1]<16 for p in pts)
        if ok:in_bounds+=1
        elif len(examples)<3: examples.append({'crs':epsg,'first_pos':pts[0]})
    return {'polygon_poslists':count,'nonzero_poslists':nonzero,'valid_coordinate_poslists':in_bounds,
            'bad_coordinate_examples':examples}


def fetch_hessen_wfs(bounds, output, *, session=None, page_size=500, max_pages=40):
    """Request only CRS offered by the server; reject zeroed geometries.

    Raw rejected responses are retained for transparent diagnostics.
    This cannot guarantee that the provider will return valid 3D geometry.
    """
    if not 1<=page_size<=2000:raise ValueError('Invalid WFS page size')
    session=session or requests.Session()
    dest=Path(output);dest.mkdir(parents=True,exist_ok=True)
    cap,cap_url=request_xml(session,{'SERVICE':'WFS','REQUEST':'GetCapabilities','VERSION':'2.0.0'})
    info=capabilities_info(cap)
    optionen = wfs_abruf.optionen(cap)
    limit = (optionen['count_default'] or page_size) if info['result_paging'] is False else page_size
    (dest/'capabilities.xml').write_bytes(cap)
    candidates=_query_candidates(info,bounds)
    attempts=[]; accepted=None
    for name,srs,bb,bbox_srs in candidates:
        bbox=','.join(f'{v:.8f}' for v in bb)+','+bbox_srs
        params={'SERVICE':'WFS','REQUEST':'GetFeature','VERSION':'2.0.0',
                'TYPENAMES':FEATURE_TYPE,'SRSNAME':srs,'BBOX':bbox,
                'COUNT':limit}
        try:
            data,url=request_xml(session,params)
            root=inspect_wfs(data)
            if local(root.tag)!='FeatureCollection':raise ValueError('GetFeature did not return FeatureCollection')
            count=sum(1 for e in root if local(e.tag) in ('member','featureMember') and len(e))
            geom=_geometry_validity(root,srs)
            diagnostic={'variant':name,'url':url,'members':count,'source_crs':srs,'geometry_check':geom}
            if count and not geom['valid_coordinate_poslists']:
                (dest/f'rejected_{name}.gml').write_bytes(data)
                diagnostic['status']='REJECTED_ZERO_OR_INVALID_GEOMETRY'
                attempts.append(diagnostic)
                continue
            diagnostic['status']='ACCEPTED' if count else 'EMPTY'
            attempts.append(diagnostic)
            if count or wfs_abruf.zahl(root.get('numberMatched')) == 0:
                accepted=(srs,params,data,url)
                break
            if accepted is None:
                accepted=(srs,params,data,url)
        except Exception as exc:
            attempts.append({'variant':name,'status':'FAILED','error':str(exc)[:600]})
    (dest/'wfs_attempts.json').write_text(json.dumps(attempts,indent=2,ensure_ascii=False))
    if accepted is None:
        raise RuntimeError('No valid geometry from Hessian WFS (consult wfs_attempts.json). '
                           'The provider may return zeroed posList data even with valid feature attributes; '
                           'use official GDS CityGML. '+str([(a['variant'],a['status']) for a in attempts]))
    srs, params, data, url = accepted
    geholt, total, erwartet, status = wfs_abruf.seiten(lambda q: request_xml(session, q),
        {k: v for k, v in params.items() if k != 'COUNT'}, (data, url),
        paging=info['result_paging'], limit=limit, max_seiten=max_pages,
        nullzahl_ignorieren=True)  # Archivbeleg: numberReturned=0 bei tatsächlich gelieferten Gebäuden.
    for i, (data, _, count) in enumerate(geholt):
        if count and not _geometry_validity(inspect_wfs(data), srs)['valid_coordinate_poslists']:
            raise wfs_abruf.Unvollstaendig(f'LoD2-Seite {i} enthält Objekte ohne gültige Koordinaten', total)
    pages = []
    for i, (data, url, count) in enumerate(geholt):
        p=dest/f'page_{i:04d}.gml';p.write_bytes(data)
        pages.append({'url':url,'features':count,'file':p.name,'sha256':hashlib.sha256(data).hexdigest()})
    result={'source':WFS,'capabilities_url':cap_url,'coordinate_system':srs,
            'feature_type':FEATURE_TYPE,'feature_count':total,'pages':pages,
            'features_matched': erwartet, 'capabilities':info,'attempts':attempts,'status':status,
            'note':'INSPIRE GML; geometric normals are not CityGML semantic roof/wall tags'}
    (dest/'wfs_download_manifest.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
    return [dest/p['file'] for p in pages],result

def poslist(node):
    try: values=[float(x) for x in (node.text or '').strip().split()]
    except ValueError: return None
    dim=node.get('srsDimension') or node.get('dimension')
    if not dim:
        for par in node.iterancestors():
            dim=par.get('srsDimension') or par.get('dimension')
            if dim:break
    if dim and dim.isdigit():d=int(dim)
    else:
        # GML can omit srsDimension. Geographic 4326 defaults to 2D;
        # compound 7423 and 3D UTM building geometry default to triples.
        try:d=2 if _epsg(_node_crs(node,''))==4326 else 3
        except ValueError:d=3
    if d not in (2,3) or not values or len(values)%d:return None
    return [values[j:j+d] for j in range(0,len(values),d)]


def _node_crs(node, default):
    for n in (node,*node.iterancestors()):
        v=n.get('srsName')
        if v:return v
    return default


def _utm_ring(ring, crs):
    epsg=_epsg(crs)
    if epsg==25832:
        return ring
    # WFS EPSG:4326 and EPSG:7423 specify axis order latitude, longitude.
    # Transform horizontal coordinates only: preserve source vertical values.
    tr=Transformer.from_crs('EPSG:4326','EPSG:25832',always_xy=True)
    result=[]
    for p in ring:
        lat,lon=p[:2]
        if not (45<lat<56 and 5<lon<16):
            raise ValueError(f'Geographic WFS coordinate invalid or axis order mismatched: {p}')
        x,y=tr.transform(lon,lat)
        result.append([x,y,*p[2:]])
    return result

def rings(feature):
    for n in feature.iter():
        if local(n.tag)=='posList':
            # Avoid envelopes and bounding boxes, not actual surfaces.
            parents=[local(p.tag) for p in n.iterancestors()]
            if 'boundedBy' in parents or 'Envelope' in parents:continue
            if not any(t in parents for t in ('LinearRing','Polygon','PolygonPatch','Surface')):continue
            pts=poslist(n)
            if pts and len(pts)>=4:yield pts
        elif local(n.tag)=='coordinates':
            try: pts=[[float(v) for v in item.split(',')] for item in (n.text or '').split()]
            except ValueError:continue
            if len(pts)>=4:yield pts


def normal_class(ring, global_min_z, global_max_z):
    if len(ring[0])<3:return 'unknown_2d'
    pts=np.asarray(ring,dtype=float)
    if len(pts)<3:return 'unclassified'
    v1=pts[1]-pts[0]
    normals=[np.cross(v1,p-pts[0]) for p in pts[2:]]
    n=next((v for v in normals if np.linalg.norm(v)>1e-9),None)
    if n is None:return 'unclassified'
    vertical=abs(n[2])/np.linalg.norm(n)
    if vertical<0.12:return 'wall_inferred'
    if vertical>=0.85 and abs(np.mean(pts[:,2])-global_min_z)<0.5:return 'ground_inferred'
    if np.mean(pts[:,2])>global_min_z+0.5:return 'roof_or_sloped_surface_inferred'
    return 'unclassified'


def _eigene(obj):
    """obj und seine Nachfahren ohne eingeschachtelte BuildingParts (B13, creu 28.12.2026: jeder Teil ist ein
    eigenes Objekt, nichts doppelt)."""
    yield obj
    stapel=list(obj)[::-1]
    while stapel:
        n=stapel.pop()
        if local(n.tag)=='BuildingPart':continue
        yield n
        stapel.extend(list(n)[::-1])


def _objekte(obj):
    """Gebäude und alle eingeschachtelten BuildingParts, je ein eigenes Objekt (B13)."""
    return [obj,*(n for n in obj.iterdescendants() if local(n.tag)=='BuildingPart')]


def _ringe(obj, source_crs):
    """[(Ring UTM, Ring roh, KBS, Polygon, innen)] der eigenen LinearRings. Ringe unter gml:interior
    (innerBoundaryIs) sind Löcher ihres gml:Polygon (B12, wie polygons_of_surface im NRW-Import)."""
    aus=[]
    for n in _eigene(obj):
        if local(n.tag)!='posList':continue
        vorfahren=list(n.iterancestors())
        if 'LinearRing' not in {local(p.tag) for p in vorfahren}:continue
        pts=poslist(n)
        if not pts or len(pts)<4:continue
        crs=_node_crs(n,source_crs)
        ring=_utm_ring(pts,crs)
        if not all(math.isfinite(v) for pt in ring for v in pt):continue
        if not any(abs(p[0])>1 or abs(p[1])>1 for p in ring):continue
        k=next((i for i,p in enumerate(vorfahren) if local(p.tag) in ('Polygon','PolygonPatch')),None)
        innen=k is not None and any(local(p.tag) in ('interior','innerBoundaryIs') for p in vorfahren[:k])
        aus.append((ring,pts,crs,vorfahren[k] if k is not None else n,innen))
    return aus


def _flaechen(ringe):
    """[(Polygon mit Löchern, Außenring)] je gml:Polygon; Ringe ohne Polygon einzeln wie bisher (B12)."""
    loecher={}
    for ring,_,_,poly,innen in ringe:
        if innen:loecher.setdefault(poly,[]).append([(p[0],p[1]) for p in ring])
    return [(Polygon([(p[0],p[1]) for p in ring],loecher.get(poly,[])),ring)
            for ring,_,_,poly,innen in ringe if not innen]


def parse_inspire_gml(path, aoi_bounds, *, source_crs=None):
    """Read real polygons only; never reconstruct from null-coordinate INSPIRE GML.

    For geographic EPSG:7423 or EPSG:4326 use the documented WFS axis order
    (latitude, longitude [, height]); output is in EPSG:25832 with source z
    unchanged, while raw pages retain exact original coordinates.
    """
    root=inspect_wfs(Path(path).read_bytes())
    if local(root.tag)!='FeatureCollection':raise ValueError('Not a WFS FeatureCollection')
    members=[n for n in root if local(n.tag) in ('member','featureMember')]
    # Validate geometry even if provider falsely sets numberReturned=0.
    if source_crs is None:
        first=next((n for n in root.iter() if local(n.tag)=='posList'),None)
        source_crs=_node_crs(first,'') if first is not None else ''
    if members:
        check=_geometry_validity(root,source_crs)
        if not check['valid_coordinate_poslists']:
            raise ValueError(f'ZERO_OR_INVALID_GML_GEOMETRY: {len(members)} WFS members, '
                             f'{check["polygon_poslists"]} polygon posLists, {check["nonzero_poslists"]} nonzero. '
                             'This is a source/CRS failure, not missing buildings.')
    mask=box(*aoi_bounds);features=[];surfaces=[];warnings=[]
    for member in members:
        for oben in member:
            if local(oben.tag) not in ('Building','BuildingPart'):continue
            objekte=_objekte(oben)
            for obj in objekte:
                bid=next((v for k,v in obj.attrib.items() if local(k)=='id'),f'wfs_{len(features):06d}')
                transformed=_ringe(obj,source_crs)
                if not transformed and obj is oben and len(objekte)>1:continue   # Gebäude nur aus Teilen (B13)
                flaechen=_flaechen(transformed)
                surface_polys=[]
                for poly,_ in flaechen:
                    if not poly.is_valid:poly=poly.buffer(0)
                    if poly.area>.1 and not poly.is_empty:surface_polys.append(poly)
                if not surface_polys:
                    warnings.append({'id':bid,'reason':'no nondegenerate polygon projection'})
                    continue
                bounds=unary_union(surface_polys)
                if not bounds.intersects(mask):continue
                zs=[p[2] for ring,_,_,_,_ in transformed for p in ring if len(p)>2]
                minz=min(zs) if zs else None; maxz=max(zs) if zs else None
                candidates=[]
                for poly,ring in flaechen:
                    if minz is None or len(ring[0])<3:continue
                    if np.mean([p[2] for p in ring])<=minz+0.4:continue
                    if poly.area>.1 and poly.is_valid:candidates.append(poly)
                footprint=unary_union(candidates or surface_polys).intersection(mask)
                if footprint.is_empty or footprint.area<=.1:continue
                height=None;hsrc='missing'
                # First prefer direct INSPIRE HeightAboveGround/value of the building (part).
                for ch in obj:
                    if local(ch.tag)!='heightAboveGround':continue
                    for n in ch.iter():
                        if local(n.tag)=='value' and n.text:
                            try:
                                v=float(n.text.strip())
                                if .5<=v<=300:height=v;hsrc='INSPIRE_heightAboveGround';break
                            except ValueError:pass
                    if height is not None:break
                if height is None and zs and .5<=maxz-minz<=300:
                    height=maxz-minz;hsrc='source_xyz_range'
                ft={'type':'Feature','id':bid,'geometry':mapping(transform(
                    Transformer.from_crs('EPSG:25832','EPSG:4326',always_xy=True).transform,footprint)),
                    'properties':{'measuredHeight':height,'footprint_source':'projected_INSPIRE_surface',
                                  'height_source':hsrc,'source_format':'INSPIRE_GML3',
                                  'requires_geometry_review':True}}
                features.append(ft)
                for ring,source_ring,crs,_,_ in transformed:
                    surfaces.append({'building_id':bid,
                        'kind':normal_class(ring,minz,maxz) if zs else 'unknown_2d',
                        'ring_xyz':ring,'raw_source_ring':source_ring,
                        'source_file':Path(path).name,'source_crs':crs,
                        'output_crs':'EPSG:25832',
                        'classification_quality':'heuristic_not_CityGML_semantics'})
    return {'type':'FeatureCollection','features':features}, {
        'surfaces':surfaces,'warnings':warnings,'source_crs':source_crs}

def load_inspire_pages(folder,aoi_bounds, *, dateien=None):
    root=Path(folder)
    if not root.is_dir():raise FileNotFoundError(f'Hessen WFS directory missing: {root}')
    pages=sorted(root.glob('page_*.gml')) if dateien is None else dateien
    if not pages:raise ValueError(f'No Hessen WFS page_*.gml files found in {root}')
    features=[];surfaces=[];files=[];seen=set();warnings=[]
    for path in pages:
        fc, diag=parse_inspire_gml(path,aoi_bounds)
        files.append({'file':path.name,'buildings':len(fc['features']),'surfaces':len(diag['surfaces'])})
        for f in fc['features']:
            if f['id'] not in seen:features.append(f);seen.add(f['id'])
        surfaces.extend(diag['surfaces']);warnings.extend(diag['warnings'])
    return {'type':'FeatureCollection','features':features},{'surfaces':surfaces,'warnings':warnings,'files':files,'3d_surface_count':sum(len(s['ring_xyz'][0])==3 for s in surfaces)}
