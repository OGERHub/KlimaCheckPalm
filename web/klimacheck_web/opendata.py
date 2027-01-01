"""OpenData-Projekte mit den Standortwerkzeugen bauen und erst danach freigeben."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import logging
import math
import os
import subprocess
import tempfile
import threading
from time import monotonic
import uuid

from klimacheck_core import ablage
from klimacheck_core.meldungen import Meldung

from . import sprachmodul
from .speicher import LEERPROJEKT_MAX_M, LEERPROJEKT_MIN_M, NAME

SKRIPTE = Path(__file__).resolve().parents[2] / 'site/gemeinsam/scripts'
ADAPTER = {'HE': 'land_he.py', 'NRW': 'land_nrw.py'}
RAND_M = 100
ABRUF_STILLSTAND_S = 180


class ImportFehlgeschlagen(ValueError):
    def __init__(self, daten, grund=None):
        super().__init__('OpenData-Import fehlgeschlagen')
        self.daten = daten
        self.grund = grund


def abrufuebersicht(detail):
    return [{'ebene': name, 'status': info['status'], 'pflicht': info.get('pflicht', False),
             'uebernommen': info.get('uebernommen', 0), 'quelle': info.get('quelle'), 'grund': info.get('grund'),
             'gebiet_epsg25832': info.get('gebiet_epsg25832', detail.get('aoi_epsg25832'))}
            for name, info in detail['datasources'].items() if name != 'bodenmaterial_1m']


def _json(datei, inhalt):
    datei.write_text(json.dumps(inhalt, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def validieren(q):
    from pyproj import Transformer

    if not NAME.fullmatch(q.name):
        raise Meldung('msg.project.project_name_invalid', 'Projektkennung ungültig', max_length=24)
    if not 1 <= len(q.titel.strip()) <= 100 or any(ord(c) < 32 for c in q.titel):
        raise Meldung('msg.access.project_title_invalid', 'Titel ungültig', max_length=100)
    if not (47 <= q.breite <= 56 and 5 <= q.laenge <= 16):
        raise Meldung('msg.project.blank_center_invalid', 'Mittelpunkt in Deutschland angeben')
    if not all(LEERPROJEKT_MIN_M <= m <= LEERPROJEKT_MAX_M for m in (q.breite_m, q.laenge_m)):
        raise Meldung('msg.project.blank_extent_invalid', 'Ausdehnung ungültig',
                      min_m=LEERPROJEKT_MIN_M, max_m=LEERPROJEKT_MAX_M)
    x, y = Transformer.from_crs(4326, 25832, always_xy=True).transform(q.laenge, q.breite)
    x, y = round(x), round(y)
    return [x, y], [x - q.breite_m / 2, y - q.laenge_m / 2, x + q.breite_m / 2, y + q.laenge_m / 2]


def _herkunft(entwurf, detail, land, sprache=None):
    """HERKUNFT.md des Imports in der Sprache der startenden Person (Texte doc.provenance.*)."""
    sprache = sprache or sprachmodul.RUECKFALL

    def T(schluessel, **params):
        return sprachmodul.text(f'doc.provenance.{schluessel}', params, sprache)
    landesrezept = json.loads((SKRIPTE.parent / 'laender' / f'{land.lower()}.json').read_text(encoding='utf-8'))
    quellen = landesrezept['quellen']
    zeilen = [T('title'), '', T('retrieved', datetime=detail['checked_at_utc']), '', T('intro'), '', T('osm')]
    katalogquellen = ['lod2', 'alkis', 'dgm1', 'dom1']
    if 'baumkataster_koeln' in detail['datasources']:
        katalogquellen.append('baumkataster_koeln')
    for key in katalogquellen:
        quelle = quellen.get(key)
        if quelle:
            resultat = detail['datasources'].get(key, {}).get('result', {})
            kennung = quelle.get('featuretyp') or quelle.get('coverage') or resultat.get('featuretyp') or key
            zeilen.append(T('source_line', agency=quelle.get('stelle', landesrezept['stelle']), title=quelle.get('titel', key),
                            identifier=kennung, url=quelle['url'], licence=quelle['lizenz']))
    zeilen += ['', T('table_head'), '| --- | --- | --- | --- | --- |']
    for zeile in abrufuebersicht(detail):
        zeilen.append(f"| {zeile['ebene']} | {zeile['quelle'] or T('see_recipe')} | "
                      f"{T('yes') if zeile['pflicht'] else T('no')} | {zeile['status']} | {zeile['uebernommen']} |")
    zeilen += ['', T('area', area=str(detail.get('aoi_epsg25832', []))), T('closing'), '']
    (entwurf / 'HERKUNFT.md').write_text('\n'.join(zeilen), encoding='utf-8')


def abruf_ueberwachen(args, *, env, stdout, stderr, timeout, check, melden=None):
    """Beende den Adapter erst nach einer Frist ohne protokollierten Fortschritt."""
    with subprocess.Popen(args, env=env, stdout=stdout, stderr=stderr) as prozess:
        groesse = os.fstat(stdout.fileno()).st_size
        zuletzt = monotonic()
        datei = Path(env['KC_OPENDATA_FORTSCHRITT']) if melden else None
        letzte_meldung = None
        try:
            while True:
                try:
                    code = prozess.wait(timeout=min(1., timeout))
                    break
                except subprocess.TimeoutExpired:
                    neu = os.fstat(stdout.fileno()).st_size
                    jetzt = monotonic()
                    if neu != groesse:
                        groesse, zuletzt = neu, jetzt
                        if datei and datei.is_file():
                            aktuell = json.loads(datei.read_text(encoding='utf-8'))
                            if aktuell != letzte_meldung:
                                melden(aktuell)
                                letzte_meldung = aktuell
                    elif jetzt - zuletzt >= timeout:
                        raise subprocess.TimeoutExpired(args, timeout) from None
        finally:
            if prozess.poll() is None:
                prozess.kill()
    if check and code:
        raise subprocess.CalledProcessError(code, args)


def bauen(sp, q, mitte, kern, registrieren, phase, ausfuehren=None, sprache=None):
    ziel = sp._projekt(q.name)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.opendata-', dir=ziel.parent) as temp:
        staging = Path(temp)
        entwurf = staging / 'projekte' / q.name
        ort = entwurf / 'eingaben'
        ort.mkdir(parents=True)
        (entwurf / 'basis').mkdir()
        (entwurf / 'varianten').mkdir()
        titel = q.titel.strip()
        hof = 'gebiet.geojson'
        x0, y0, x1, y1 = kern
        dgm_gebiet = [math.floor(x0 - RAND_M), math.floor(y0 - RAND_M),
                      math.ceil(x1 + RAND_M), math.ceil(y1 + RAND_M)]
        ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
        _json(ort / hof, {'type': 'FeatureCollection', 'crs': {'type': 'name', 'properties': {'name': 'EPSG:25832'}},
                          'features': [{'type': 'Feature', 'properties': {'name': titel, 'quelle': 'Webauswahl',
                                        'pruefstatus': 'provisorisch'},
                                        'geometry': {'type': 'Polygon', 'coordinates': [ring]}}]})
        _json(ort / 'standort.json', {'name': q.name, 'titel': titel, 'land': q.land, 'hof': hof,
                                    'gpkg': 'data/kartierung.gpkg', 'puffer_m': RAND_M,
                                    'dgm1': True, 'dom1': True, 'dgm1_gebiet_epsg25832': dgm_gebiet,
                                    'mitte_epsg25832': mitte, 'fenster_m': max(q.breite_m, q.laenge_m) + 2 * RAND_M})
        rezept = entwurf / 'basis' / 'standort.json'
        _json(rezept, {'name': q.name, 'titel': titel, 'quelle': 'download', 'land': q.land,
                       'standortordner': '../eingaben', 'export': {'kern': kern, 'rand': RAND_M}})
        _json(entwurf / 'projekt.json', {'titel': titel, 'kuerzel': sp.kuerzel_neu(titel, getattr(q, 'kuerzel', '') or None),
                                       'basis': 'basis/standort.json', 'varianten': [],
                                       'klima': [], 'rechnung': [], 'batch': f'{q.name}_projekt',
                                       'angelegt': datetime.now(timezone.utc).isoformat(timespec='seconds')})
        env = {**sprachmodul.mit_sprache(sprache=sprache), 'KC_DATEN': str(staging), 'KC_SITE_ROOT': str(ort),
               'KC_OPENDATA_FORTSCHRITT': str(staging / 'abruf_fortschritt.json')}   # Import-Log in der Startsprache
        statusdatei = ort / 'data/autoimport_status.json'
        for status, skript, args, timeout, starten in (
            ('downloading', ADAPTER[q.land], [], ABRUF_STILLSTAND_S, abruf_ueberwachen),
            ('building', 'standort_bauen.py', [str(rezept)], 180, subprocess.run),
        ):
            phase(status)
            with (entwurf / 'import.log').open('a+b') as log:
                try:
                    zusatz = {'melden': lambda d: phase('downloading', fortschritt=d)} if status == 'downloading' and ausfuehren is None else {}
                    (ausfuehren or starten)([sp.k.python, str(SKRIPTE / skript), *args], env=env, stdout=log,
                                           stderr=subprocess.STDOUT, timeout=timeout, check=True, **zusatz)
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                    log.seek(max(0, log.seek(0, os.SEEK_END) - 8192))
                    diagnose = log.read().decode('utf-8', errors='replace').strip()
                    if diagnose:
                        logging.getLogger(__name__).error(f'OpenData-Import {q.name}, {skript}:\n{diagnose}')
                    zeitablauf = isinstance(exc, subprocess.TimeoutExpired)
                    grund = ('BUILD_TIMEOUT' if status == 'building' else 'DOWNLOAD_TIMEOUT') if zeitablauf else None
                    if not statusdatei.is_file() and not zeitablauf:
                        raise
                    detail = json.loads(statusdatei.read_text(encoding='utf-8')) if statusdatei.is_file() else {'datasources': {}}
                    for ebene in detail['datasources'].values():
                        if ebene['status'] == 'RUNNING':
                            ebene.update(status='FAILED', grund='TIMEOUT' if zeitablauf else None)
                    raise ImportFehlgeschlagen(abrufuebersicht(detail), grund) from None
            if status == 'downloading':
                detail = json.loads(statusdatei.read_text(encoding='utf-8'))
                dgm_status = detail['datasources'].get('dgm1', {}).get('status')
                if dgm_status != 'OK' or any(z['pflicht'] and z['status'] not in {'OK', 'EMPTY', 'UNVERIFIED'} for z in abrufuebersicht(detail)):
                    raise ImportFehlgeschlagen(abrufuebersicht(detail))
        _herkunft(entwurf, detail, q.land, sprache)
        paket = entwurf / 'paket'
        if not (paket / 'paket.json').is_file():
            raise FileNotFoundError('Standortpaket fehlt')
        # Der Export schreibt Diagnosepfade aus der Staging-Ablage. Im Projekt relativ speichern.
        kopf = json.loads((paket / 'paket.json').read_text(encoding='utf-8'))
        if not (paket / 'gelaende_m.tif').is_file() or 'gelaende_ursprung_m_nhn' not in kopf:
            raise ValueError('Der Paketbau hat kein DGM1-Geländeraster mit NHN-Bezug geschrieben.')
        if 'export' in kopf:
            kopf['export']['geopackage'] = '../eingaben/data/kartierung.gpkg'
        import rasterio
        from rasterio.windows import Window
        z0, z1, s0, s1 = kopf['dynamik_ausdehnung']
        dx = kopf['zelle_m']
        with rasterio.open(paket / 'herkunft.tif') as raster:
            flaeche = (raster.read(1, window=Window(s0, z0, s1-s0, z1-z0)) == 3).sum() * dx ** 2
        kopf['opendata_import'] = {'kern_m': [(s1-s0)*dx, (z1-z0)*dx], 'fallback_m2': float(flaeche),
                                  'abrufe': abrufuebersicht(detail)}
        # Stammzellen auf angenommenem Belag geöffnet (creu 29.12.2026, A3): Zahl als Hinweis in der Oberfläche
        if (paket / 'export_bericht.json').is_file():
            geoeffnet = json.loads((paket / 'export_bericht.json').read_text(encoding='utf-8')).get('stammzellen_geoeffnet')
            if geoeffnet:
                kopf['opendata_import']['stammzellen_geoeffnet'] = len(geoeffnet)
        _json(paket / 'paket.json', kopf)
        for datei in ('export_bericht.json', 'bericht.json'):
            if (paket / datei).is_file():
                bericht = json.loads((paket / datei).read_text(encoding='utf-8'))
                if 'paket' in bericht:
                    bericht['paket'] = '.'
                    _json(paket / datei, bericht)
        (paket / 'PRUEFSUMMEN.sha256').write_text(''.join(f'{ablage.sha256(p)}  {p.name}\n'
            for p in sorted(paket.iterdir()) if p.is_file()), encoding='utf-8')
        # Erfassungsregeln vor dem Anlegen (creu 28.12.2026): bei Verstößen entsteht kein Projekt, die Meldung nennt
        # jeden Baum mit Kennung und Ort
        from klimacheck_core.standort import erfassung_pruefen, lade_katalog, lade_paket
        erfassung_pruefen(lade_paket(paket), lade_katalog())
        with sp._sperre:
            projekt_frei(sp, q.name)
            if registrieren:
                registrieren(lambda: entwurf.rename(ziel))
            else:
                entwurf.rename(ziel)
        return kopf['opendata_import']


def projekt_frei(sp, name):
    if sp._projekt(name).exists() or (sp.k.pakete / name / 'paket.json').is_file():
        raise Meldung('msg.project.project_exists', f'Projekt {name} gibt es schon', project_id=name)


QUELLEBENEN = {
    'osm_baeume': ('OpenStreetMap', 'punkt'),
    'stadtbaeume': ('Baumkataster', 'punkt'),
    'osm_flaechen': ('OpenStreetMap', 'flaeche'),
    'alkis_nutzung': ('ALKIS', 'flaeche'),
}


def kartierung(standortordner):
    # Eine eigenständige Projektkopie bewahrt gemeinsam genutzte Ursprungsdaten separat.
    if not (standortordner / 'eingaben/standort.json').is_file() and (standortordner / 'basisquellen/eingaben/standort.json').is_file():
        standortordner = standortordner / 'basisquellen'
    eingaben = (standortordner / 'eingaben').resolve()
    try:
        konfig = json.loads((eingaben / 'standort.json').read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if not isinstance(konfig, dict) or not isinstance(konfig.get('gpkg'), str):
        return None
    gpkg = (eingaben / konfig['gpkg']).resolve()
    return gpkg if gpkg.is_relative_to(eingaben) and gpkg.suffix == '.gpkg' and gpkg.is_file() else None


def _messwert(wert):
    return wert if isinstance(wert, (float, int)) and math.isfinite(wert) else None


def kartenrahmen(kern):
    from shapely.geometry import Polygon
    from klimacheck_core.standort import modell_zu_welt

    breite, laenge = kern.form[1] * kern.zelle, kern.form[0] * kern.zelle
    return Polygon([modell_zu_welt(kern, x, y) for x, y in ((0, 0), (breite, 0), (breite, laenge), (0, laenge))])


def polygon_koordinaten(g, rahmen):
    from shapely.validation import make_valid

    wartend = [(g if g.is_valid else make_valid(g)).intersection(rahmen)]
    polygone = []
    while wartend:
        teil = wartend.pop()
        if teil.geom_type == 'Polygon' and teil.area > 0:
            polygone.append([[(x, y) for x, y, *_ in ring.coords]
                             for ring in (teil.exterior, *teil.interiors)])
        elif teil.geom_type in ('MultiPolygon', 'GeometryCollection'):
            wartend.extend(teil.geoms)
    return polygone


def _koelner_baummasse(gpkg):
    from xml.etree import ElementTree as ET

    daten = {}
    gml_id = '{http://www.opengis.net/gml/3.2}id'
    ordner = gpkg.parent.parent / 'inputs' / 'baumkataster_koeln'
    for pfad in sorted(ordner.glob('seite_*.gml')):
        try:
            wurzel = ET.parse(pfad).getroot()
        except ET.ParseError:
            continue
        for mitglied in wurzel.findall('{http://www.opengis.net/wfs/2.0}member'):
            for baum in mitglied:
                if not (kennung := baum.get(gml_id)):
                    continue
                masse = {}
                for feld, attribut, faktor in (('hoehe_m', 'Höhe_-_m', 1), ('krone_m', 'Kronendurchmesser_-_m', 1),
                                                ('stammdurchmesser_m', 'Stammdurchmesser_-_cm', 0.01)):
                    try:
                        wert = float(baum.findtext(f'{{*}}{attribut}', '').replace(',', '.'))
                    except ValueError:
                        continue
                    if math.isfinite(wert) and wert > 0:
                        masse[feld] = wert * faktor
                if masse:
                    daten[kennung] = masse
    return daten


def quellobjekte(gpkg, kern):
    import fiona
    from shapely.geometry import shape
    from klimacheck_core.standort import welt_zu_modell

    rahmen = kartenrahmen(kern)
    breite, laenge = kern.form[1] * kern.zelle, kern.form[0] * kern.zelle
    vorhanden = set(fiona.listlayers(gpkg))
    koelner_masse = _koelner_baummasse(gpkg) if 'stadtbaeume' in vorhanden else {}
    daten = {}
    for name, (quelle, typ) in QUELLEBENEN.items():
        if name not in vorhanden:
            continue
        with fiona.open(gpkg, layer=name) as layer:
            if layer.crs.to_epsg() != kern.epsg:
                continue
            objekte = []
            for f in layer.filter(bbox=rahmen.bounds):
                if f['geometry'] is None:
                    continue
                g = shape(f['geometry'])
                if g.is_empty or not g.intersects(rahmen):
                    continue
                if typ == 'punkt' and g.geom_type == 'Point':
                    u, v = welt_zu_modell(kern, g.x, g.y)
                    if not (0 <= u < breite and 0 <= v < laenge):
                        continue
                    koordinaten = [g.x, g.y]
                elif typ == 'flaeche' and g.geom_type in ('Polygon', 'MultiPolygon'):
                    koordinaten = polygon_koordinaten(g, rahmen)
                    if not koordinaten:
                        continue
                else:
                    continue
                p = f['properties']
                kennung = str(p.get('osm_id') or p.get('objekt_id') or f.id)
                bezeichnung = next((str(p[k]) for k in ('art', 'surface', 'landuse', 'leisure', 'natural') if p.get(k)), kennung)
                if name == 'alkis_nutzung' and p.get('attribute_json'):
                    try:
                        attribute = json.loads(p['attribute_json'])
                    except json.JSONDecodeError:
                        attribute = {}
                    if isinstance(attribute, dict):
                        bezeichnung = ' · '.join(str(v) for k in ('nutzart', 'bez', 'name')
                                                 if (v := attribute.get(k)) and v != 'nan') or kennung
                objekte.append({'kennung': kennung, 'bezeichnung': bezeichnung, 'koordinaten': koordinaten,
                                'hoehe_m': _messwert(p.get('hoehe_m')), 'krone_m': _messwert(p.get('krone_m')),
                                'art': p.get('art'), 'quelle': (p.get('quelle') or quelle) if name == 'stadtbaeume' else quelle,
                                **(koelner_masse.get(kennung, {}) if name == 'stadtbaeume' else {})})
            if objekte:
                daten[name] = {'quelle': quelle, 'typ': typ, 'objekte': objekte}
    return daten


def kontext_vorhanden(kopf):
    schnitt = kopf.get('dynamik_ausdehnung')
    return bool(schnitt and schnitt != [0, kopf['zeilen'], 0, kopf['spalten']])


def kartenkontext(paket, kopf):
    import numpy as np
    import rasterio

    if not kontext_vorhanden(kopf):
        return None
    zeilen, spalten = kopf['zeilen'], kopf['spalten']
    faktor = min(1, 360 / max(zeilen, spalten))
    groesse = (max(1, round(zeilen * faktor)), max(1, round(spalten * faktor)))
    with rasterio.open(paket / 'boden_code.tif') as r:
        boden = r.read(1, out_shape=groesse)
    with rasterio.open(paket / 'gebaeude_hoehe_m.tif') as r:
        gebaeude = r.read(1, out_shape=groesse) > 0
    return {'zellen': np.where(gebaeude, 0, boden).tolist(), 'kern': kopf['dynamik_ausdehnung'],
            'zeilen': zeilen, 'spalten': spalten, 'zelle_m': kopf.get('zelle_m', 1)}


class Importe:
    def __init__(self):
        self._sperre = threading.Lock()
        self._auftraege = {}
        self._aktiv = False

    def starten(self, sp, q, akteur, registrieren):
        mitte, kern = validieren(q)
        projekt_frei(sp, q.name)
        sp.kuerzel_neu(q.titel.strip(), getattr(q, 'kuerzel', '') or None)   # Kürzel vor dem Abruf prüfen
        with self._sperre:
            if self._aktiv:
                raise Meldung('msg.project.opendata_busy', 'Ein anderer OpenData-Import läuft bereits')
            self._aktiv = True
            if len(self._auftraege) >= 32:
                self._auftraege.pop(next(iter(self._auftraege)))
            kennung = uuid.uuid4().hex
            self._auftraege[kennung] = {'owner': akteur['id'], 'status': 'queued', 'projekt': q.name}

        def phase(status, **details):
            with self._sperre:
                self._auftraege[kennung].update(status=status, **details)

        sprache = sprachmodul.startsprache()        # der Thread erbt die Sprache der Anfrage nicht von selbst

        def arbeit():
            try:
                ergebnis = bauen(sp, q, mitte, kern, registrieren, phase, sprache=sprache)
                phase('finished', **ergebnis)
            except ImportFehlgeschlagen as exc:
                phase('failed', abrufe=exc.daten, grund=exc.grund)
            except Exception:
                logging.getLogger(__name__).exception(f'OpenData-Import für {q.name} fehlgeschlagen')
                phase('failed')
            finally:
                with self._sperre:
                    self._aktiv = False

        try:
            threading.Thread(target=arbeit, daemon=True, name='klimacheck-opendata').start()
        except RuntimeError:
            with self._sperre:
                self._aktiv = False
                del self._auftraege[kennung]
            raise
        return kennung

    def status(self, kennung, akteur):
        with self._sperre:
            eintrag = self._auftraege.get(kennung)
            if eintrag is None or (not akteur['admin'] and eintrag['owner'] != akteur['id']):
                return None
            return {k: v for k, v in eintrag.items() if k != 'owner'}
