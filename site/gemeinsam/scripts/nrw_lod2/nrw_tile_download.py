"""Official NRW LoD2 CityGML 1-km tile downloader.

NRW source template documented by ldproxy/demo and geospatial data catalog.
Not network-tested in this build environment. Preserve provenance.
"""
from __future__ import annotations
from contextlib import contextmanager
import hashlib
import math
import re
from pathlib import Path
import requests
from lxml import etree
from urllib3.exceptions import ReadTimeoutError

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import laender  # noqa: E402
from abruf_fortschritt import antwortbloecke  # noqa: E402
from wfs_abruf import Unvollstaendig  # noqa: E402

BASE = laender.url('nrw', 'lod2')             # Quellenrezept site/gemeinsam/laender/nrw.json
MAX_TILE_BYTES = 400_000_000
HEADERS = {'User-Agent':'KlimaCheck-Research-Pilot/0.1.4', 'Accept':'application/xml, application/json, */*'}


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


@contextmanager
def antwort(session, url):
    try:
        with session.get(url, stream=True, timeout=(10, 30), headers=HEADERS) as response:
            yield response
    except requests.exceptions.RequestException as exc:
        if isinstance(exc, requests.exceptions.Timeout) or any(isinstance(a, ReadTimeoutError) for a in exc.args):
            raise TimeoutError(f'Zeitüberschreitung beim Abruf: {url}') from exc
        raise


def schreibe_antwort(response, ausgabe, url):
    size = 0
    for block in antwortbloecke(response):
        size += len(block)
        if size > MAX_TILE_BYTES:
            raise ValueError(f'Antwort zu groß (> {MAX_TILE_BYTES} Bytes): {url}')
        ausgabe.write(block)


def download_nrw_tiles(bounds, target, *, force=False, session=None):
    target=Path(target);target.mkdir(parents=True,exist_ok=True)
    owns_session = session is None
    session = session if session is not None else requests.Session()
    if owns_session:
        session.max_redirects = 3
    try:
        return _download_nrw_tiles(bounds, target, force, session)
    finally:
        if owns_session:
            session.close()


def _download_nrw_tiles(bounds, target, force, session):
    files=[]; report=[]; fehlend=[]; katalog=None
    for filename in tile_names(bounds):
        url=BASE+filename
        path=target/filename
        if path.is_file() and not force:
            check_xml_start(path)
            state='reused'
        else:
            temp=path.with_suffix('.gml.part')
            try:
                print(f'NRW-LoD2: Abruf {filename}', flush=True)
                with antwort(session, url) as r:
                    if r.status_code == 404:
                        if katalog is None:
                            index_url = BASE + laender.quelle('nrw', 'lod2')['index']
                            print('NRW-LoD2: Prüfe amtlichen Kachelindex', flush=True)
                            index_datei = target.parent / 'nrw_lod2_index.json'
                            index_temp = index_datei.with_suffix('.json.part')
                            try:
                                with antwort(session, index_url) as index, index_temp.open('wb') as ausgabe:
                                    index.raise_for_status()
                                    schreibe_antwort(index, ausgabe, index_url)
                                namen = re.findall(r'"name"\s*:\s*"(LoD2_32_\d+_\d+_1_NW\.gml)"', index_temp.read_text(encoding='utf-8'))
                                if not namen:
                                    raise ValueError('NRW-LoD2-Kachelindex enthält keine lesbaren Dateinamen')
                                katalog = set(namen)
                                index_temp.replace(index_datei)
                            finally:
                                index_temp.unlink(missing_ok=True)
                        if filename not in katalog:
                            fehlend.append({'filename': filename, 'index': index_url})
                            continue
                        raise Unvollstaendig(f'Im NRW-LoD2-Verzeichnis angebotene Kachel fehlt: {filename}', len(files))
                    if r.status_code!=200:
                        raise RuntimeError(f'{url}: HTTP {r.status_code}; please use official download portal instead')
                    with temp.open('wb') as f:
                        schreibe_antwort(r, f, url)
                check_xml_start(temp)
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
            state='downloaded'
        with path.open('rb') as quelle:
            digest=hashlib.file_digest(quelle, 'sha256').hexdigest()
        files.append(path)
        report.append({'url':url,'filename':filename,'status':state,'bytes':path.stat().st_size,'sha256':digest})
    return files, {'source':'Geobasis NRW official LoD2 CityGML download','crs':'EPSG:25832', 'tiles':report,
                   'absent_tiles': fehlend,
                   'notice':'No claims about year/completeness; inspect CityGML & orthophoto before simulation.'}
