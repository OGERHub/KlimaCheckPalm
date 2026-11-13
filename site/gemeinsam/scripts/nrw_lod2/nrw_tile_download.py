"""Official NRW LoD2 CityGML 1-km tile downloader.

NRW source template documented by ldproxy/demo and geospatial data catalog.
Not network-tested in this build environment. Preserve provenance.
"""
from __future__ import annotations
import hashlib
import math
from pathlib import Path
import requests
from lxml import etree

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import laender  # noqa: E402

BASE = laender.url('nrw', 'lod2')             # Quellenrezept site/gemeinsam/laender/nrw.json
MAX_TILE_BYTES = 400_000_000


def tile_names(bounds):
    xmin,ymin,xmax,ymax = bounds
    if not (xmax>xmin and ymax>ymin): raise ValueError('Invalid UTM bbox')
    xs = range(math.floor(xmin/1000), math.floor((xmax-1e-6)/1000)+1)
    ys = range(math.floor(ymin/1000), math.floor((ymax-1e-6)/1000)+1)
    muster = laender.quelle('nrw', 'lod2')['muster']
    names=[muster.format(x=x, y=y) for x in xs for y in ys]
    if len(names)>25: raise ValueError(f'Unexpected AOI: {len(names)} tiles; abort')
    return names


def check_xml_start(path):
    with open(path,'rb') as f: head=f.read(2048).lstrip(b'\xef\xbb\xbf \n\r\t')
    if not head.startswith(b'<') or head.lower().startswith((b'<!doctype html', b'<html')):
        raise ValueError(f'Download does not look like CityGML/XML: {path}')
    try:
        for _, elem in etree.iterparse(str(path),events=('start',),resolve_entities=False,no_network=True):
            root=etree.QName(elem).localname
            break
    except (etree.XMLSyntaxError, ValueError) as exc:
        raise ValueError(f'Invalid CityGML XML (or service exception): {path}') from exc
    if root!='CityModel':
        raise ValueError(f'Expected CityGML CityModel root but got {root}: {path}')


def download_nrw_tiles(bounds, target, *, force=False, session=None):
    target=Path(target);target.mkdir(parents=True,exist_ok=True)
    session=session or requests.Session()
    files=[]; report=[]
    for filename in tile_names(bounds):
        url=BASE+filename
        path=target/filename
        if path.is_file() and not force:
            check_xml_start(path)
            state='reused'
        else:
            temp=path.with_suffix('.gml.part')
            try:
                with session.get(url,stream=True,timeout=(20,150),headers={'User-Agent':'KlimaCheck-Research-Pilot/0.1.4','Accept':'application/xml, text/xml, */*'}) as r:
                    if r.status_code!=200:
                        raise RuntimeError(f'{url}: HTTP {r.status_code}; please use official download portal instead')
                    n=0
                    with temp.open('wb') as f:
                        for block in r.iter_content(chunk_size=1<<19):
                            if block:
                                n+=len(block)
                                if n>MAX_TILE_BYTES: raise ValueError(f'Tile too large (> {MAX_TILE_BYTES} bytes)')
                                f.write(block)
                check_xml_start(temp)
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
            state='downloaded'
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        files.append(path)
        report.append({'url':url,'filename':filename,'status':state,'bytes':path.stat().st_size,'sha256':digest})
    return files, {'source':'Geobasis NRW official LoD2 CityGML download','crs':'EPSG:25832', 'tiles':report,
                   'notice':'No claims about year/completeness; inspect CityGML & orthophoto before simulation.'}
