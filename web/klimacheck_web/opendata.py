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
import uuid

from klimacheck_core import ablage
from klimacheck_core.meldungen import Meldung

from .speicher import LEERPROJEKT_MAX_M, LEERPROJEKT_MIN_M, NAME

SKRIPTE = Path(__file__).resolve().parents[2] / 'site/gemeinsam/scripts'
ADAPTER = {'HE': 'land_he.py', 'NRW': 'land_nrw.py'}
RAND_M = 100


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


def _herkunft(entwurf, detail, land):
    landesrezept = json.loads((SKRIPTE.parent / 'laender' / f'{land.lower()}.json').read_text(encoding='utf-8'))
    quellen = landesrezept['quellen']
    datum = detail['checked_at_utc']
    zeilen = ['# Herkunft der Standortdaten', '', f'Abruf und Verarbeitung: {datum} (UTC).', '',
              'Der Webimport lädt die Landesdaten und OpenStreetMap für das gewählte Gebiet. Der Standortpaketbau',
              'rastert Gebäudemodelle und die daraus und aus OSM abgeleitete Materialkarte auf 1 m.',
              'Fehlende Belagsinformationen können als Modellvorgabe ergänzt sein. Der Import ersetzt keine Nachkartierung.',
              'Der verwendete Export enthält kein Geländemodell. Referenzbäume brauchen eine Nachkartierung.', '',
              '- OpenStreetMap (Overpass), Lizenz ODbL 1.0, Landnutzung, Wege und Baumpositionen.']
    for key in ('lod2', 'alkis'):
        quelle = quellen.get(key)
        if quelle:
            kennung = quelle.get('featuretyp', key)
            zeilen.append(f"- {landesrezept['stelle']}, {quelle.get('titel', key)} ({kennung}), "
                          f"{quelle['url']}, {quelle['lizenz']}.")
    zeilen += ['', 'Abrufstatus und Verarbeitungsergebnisse stehen in `eingaben/data/autoimport_status.json`.',
               'Die Quellenaufnahme verwendet den Abrufzeitpunkt. Ein Veröffentlichungszeitraum der Geodaten',
               'ist nur bekannt, soweit er in den Anbietermetadaten dokumentiert ist.', '']
    (entwurf / 'HERKUNFT.md').write_text('\n'.join(zeilen), encoding='utf-8')


def bauen(sp, q, mitte, kern, registrieren, phase, ausfuehren=subprocess.run):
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
        ring = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]
        _json(ort / hof, {'type': 'FeatureCollection', 'crs': {'type': 'name', 'properties': {'name': 'EPSG:25832'}},
                          'features': [{'type': 'Feature', 'properties': {'name': titel, 'quelle': 'Webauswahl',
                                        'pruefstatus': 'provisorisch'},
                                        'geometry': {'type': 'Polygon', 'coordinates': [ring]}}]})
        _json(ort / 'standort.json', {'name': q.name, 'titel': titel, 'land': q.land, 'hof': hof,
                                    'gpkg': 'data/kartierung.gpkg', 'puffer_m': RAND_M,
                                    'mitte_epsg25832': mitte, 'fenster_m': max(q.breite_m, q.laenge_m) + 2 * RAND_M})
        rezept = entwurf / 'basis' / 'standort.json'
        _json(rezept, {'name': q.name, 'titel': titel, 'quelle': 'download', 'land': q.land,
                       'standortordner': '../eingaben', 'export': {'kern': kern, 'rand': RAND_M}})
        _json(entwurf / 'projekt.json', {'titel': titel, 'basis': 'basis/standort.json', 'varianten': [],
                                       'klima': [], 'rechnung': [], 'batch': f'{q.name}_projekt',
                                       'angelegt': datetime.now(timezone.utc).isoformat(timespec='seconds')})
        env = {**os.environ, 'KC_DATEN': str(staging), 'KC_SITE_ROOT': str(ort)}
        for status, skript, args, timeout in (
            ('downloading', ADAPTER[q.land], [], 420), ('building', 'standort_bauen.py', [str(rezept)], 180),
        ):
            phase(status)
            with (entwurf / 'import.log').open('a+b') as log:
                try:
                    ausfuehren([sp.k.python, str(SKRIPTE / skript), *args], env=env, stdout=log,
                               stderr=subprocess.STDOUT, timeout=timeout, check=True)
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    log.seek(max(0, log.seek(0, os.SEEK_END) - 8192))
                    diagnose = log.read().decode('utf-8', errors='replace').strip()
                    if diagnose:
                        logging.getLogger(__name__).error(f'OpenData-Import {q.name}, {skript}:\n{diagnose}')
                    raise
        detail = json.loads((ort / 'data/autoimport_status.json').read_text(encoding='utf-8'))
        _herkunft(entwurf, detail, q.land)
        paket = entwurf / 'paket'
        if not (paket / 'paket.json').is_file():
            raise FileNotFoundError('Standortpaket fehlt')
        # Der Export schreibt Diagnosepfade aus der Staging-Ablage. Im Projekt relativ speichern.
        kopf = json.loads((paket / 'paket.json').read_text(encoding='utf-8'))
        if 'export' in kopf:
            kopf['export']['geopackage'] = '../eingaben/data/kartierung.gpkg'
            _json(paket / 'paket.json', kopf)
        for datei in ('export_bericht.json', 'bericht.json'):
            if (paket / datei).is_file():
                bericht = json.loads((paket / datei).read_text(encoding='utf-8'))
                if 'paket' in bericht:
                    bericht['paket'] = '.'
                    _json(paket / datei, bericht)
        (paket / 'PRUEFSUMMEN.sha256').write_text(''.join(f'{ablage.sha256(p)}  {p.name}\n'
            for p in sorted(paket.iterdir()) if p.is_file()), encoding='utf-8')
        with sp._sperre:
            projekt_frei(sp, q.name)
            if registrieren:
                registrieren(lambda: entwurf.rename(ziel))
            else:
                entwurf.rename(ziel)
        return [name for name, info in detail['datasources'].items() if info['status'] != 'OK']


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


def quellobjekte(gpkg, kern):
    import fiona
    from shapely.geometry import Polygon, shape
    from shapely.validation import make_valid
    from klimacheck_core.standort import modell_zu_welt, welt_zu_modell

    breite, laenge = kern.form[1] * kern.zelle, kern.form[0] * kern.zelle
    rahmen = Polygon([modell_zu_welt(kern, x, y) for x, y in ((0, 0), (breite, 0), (breite, laenge), (0, laenge))])
    vorhanden = set(fiona.listlayers(gpkg))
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
                    beschnitten = make_valid(g).intersection(rahmen) if not g.is_valid else g.intersection(rahmen)
                    wartend = [beschnitten]
                    koordinaten = []
                    while wartend:
                        teil = wartend.pop()
                        if teil.geom_type == 'Polygon' and teil.area > 0:
                            koordinaten.append([[(x, y) for x, y, *_ in ring.coords]
                                                for ring in (teil.exterior, *teil.interiors)])
                        elif teil.geom_type in ('MultiPolygon', 'GeometryCollection'):
                            wartend.extend(teil.geoms)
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
                                'hoehe_m': _messwert(p.get('hoehe_m')), 'krone_m': _messwert(p.get('krone_m')), 'art': p.get('art')})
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

        def arbeit():
            try:
                warnungen = bauen(sp, q, mitte, kern, registrieren, phase)
                phase('finished', warnungen=warnungen)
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
