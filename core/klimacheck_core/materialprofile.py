"""Gemeinsamer Materialbestand -> vollständige, unveränderliche Paketdefinitionen.

Keine Bibliotheksdatei wird beim Rechnen nachgeladen. Eine Zuweisung enthält
alle referenzierten Einträge und verwendet denselben Übersetzer in
Web, CLI und Fallbau. Zahlenwerte stammen ausschließlich aus den Einträgen.
Neue Arbeitsstände erhalten ihre Prüfsumme beim Auflösen; alte Hashstände bleiben prüfbar.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math

from . import materialbestand as mb

# Paketname -> gemeinsame Eigenschaft, SI-Einheit.
FELDER = {
    'albedo': ('albedo', '1'), 'emissivity': ('emissivitaet', '1'),
    'z0': ('z0m', 'm'), 'lai': ('lai', 'm2/m2'),
    'lambda': ('waermeleitfaehigkeit', 'W/(m K)'),
    'rho_c': ('volumetrische_waermekapazitaet', 'J/(m3 K)'),
    'fenster': ('fensteranteil', '1'), 'transmissivitaet': ('transmission', '1'),
    'alpha_vangenuchten': ('vg_alpha', '1/m'), 'l_vangenuchten': ('vg_l', '1'),
    'n_vangenuchten': ('vg_n', '1'), 'hydraulic_conductivity': ('hydraulische_leitfaehigkeit', 'm/s'),
    'saturation_moisture': ('wassergehalt_gesaettigt', 'm3/m3'),
    'residual_moisture': ('restwasser', 'm3/m3'),
    'field_capacity': ('feldkapazitaet', 'm3/m3'), 'wilting_point': ('welkepunkt', 'm3/m3'),
}
HYDRAULIK = tuple(FELDER)[8:]
TYPEN = ('material', 'bodenprofil', 'oberflaeche', 'wandprofil', 'dachprofil')


def sha256(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def eigenschaft(wert, einheit, quelle):
    return dict(wert=wert, einheit=einheit, status='eigene_Angabe',
                literaturpruefung='in_diesem_Arbeitsschritt_nicht_unabhaengig_geprueft',
                belege=[{'quelle': quelle, 'zeile': 1}])


def editor_typ(r):
    if r.get('editor_typ') in TYPEN:
        return r['editor_typ']
    ident = r.get('id', '')
    if ident.startswith('palm:gebaeudeaufbau:'):
        return 'dachprofil' if ':wall_roof:' in ident else 'wandprofil'
    if r.get('zuordnungen', {}).get('palm_tabelle') in ('pavement_pars', 'vegetation_pars', 'water_pars'):
        return 'oberflaeche'
    if ident.startswith('palm:belagaufbau:'):
        return 'oberflaeche'
    if r.get('kategorie') == 'boden':
        return 'bodenprofil'
    return 'material' if r.get('kategorie') == 'material' else 'oberflaeche'


def bodentiefen():
    return [(s['oben_m'], s['dicke_m']) for s in mb.eintraege()['palm:belagaufbau:1']['schichten']]


def wert(r, paketname, pflicht=False, vorgabe=False):
    e = r.get('eigenschaften', {}).get(FELDER[paketname][0], {})
    v = e.get('wert')
    if v is None:
        if pflicht:
            raise ValueError('missing:'+FELDER[paketname][0])
        return None
    if type(v) not in (int, float) or not math.isfinite(v):
        raise ValueError('number:'+FELDER[paketname][0])
    # Einheiten sind Teil der Definition, kein stilles Umrechnen.
    aliases = {'W/(m K)': {'W/(m K)', 'W/(m*K)', 'W/(m·K)'},
               'J/(m3 K)': {'J/(m3 K)', 'J/(m3*K)', 'J/(m³·K)'},
               '1': {'1', '-'}, 'm2/m2': {'m2/m2', 'm²/m²'}}
    erwartet = FELDER[paketname][1]
    if e.get('einheit') not in aliases.get(erwartet, {erwartet}):
        raise ValueError('unit:'+FELDER[paketname][0])
    if vorgabe:
        return v
    if paketname in ('albedo', 'emissivity', 'fenster', 'transmissivitaet',
                     'saturation_moisture', 'residual_moisture', 'field_capacity', 'wilting_point') and not 0 <= v <= 1:
        raise ValueError('range:'+paketname)
    if paketname in ('lambda', 'rho_c', 'alpha_vangenuchten', 'hydraulic_conductivity') and v <= 0:
        raise ValueError('positive:'+paketname)
    if paketname in ('z0', 'lai') and v < 0:
        raise ValueError('positive:'+paketname)
    if paketname == 'n_vangenuchten' and v <= 1:
        raise ValueError('range:'+paketname)
    return v


def palm_vorgabe(r, feld):
    """Unveränderte PALM-Vorgabe: gleich der Eigenschaft des Datenbankeintrags derselben Kennung, Status
    modellvorgabe und nur Belege auf den PALM-Quelltext (z. B. palm:gruensubstrat:7 vg_alpha = 0)."""
    e = (r.get('eigenschaften') or {}).get(feld)
    ref = mb.eintraege().get(r.get('id')) if isinstance(r.get('id'), str) else None
    belege = (e or {}).get('belege') if isinstance(e, dict) else None
    return (ref is not None and isinstance(e, dict) and ref.get('eigenschaften', {}).get(feld) == e
            and e.get('status') == 'modellvorgabe' and isinstance(belege, list) and bool(belege)
            and all(isinstance(b, dict) and str(b.get('quelle', '')).startswith('palm:') for b in belege))


def pruefe_eintrag(r):
    if not isinstance(r, dict) or not isinstance(r.get('name'), str) or not r['name'].strip():
        raise ValueError('missing:name')
    if r.get('editor_typ') not in TYPEN:
        raise ValueError('missing:editor_typ')
    if 'id' in r and not isinstance(r['id'], str):
        raise ValueError('property:id')
    for feld in ('eigenschaften', 'zuordnungen', 'referenzen', 'paket_zusatz'):
        if feld in r and not isinstance(r[feld], dict):
            raise ValueError('property:'+feld)
    if not isinstance(r.get('schichten', []), list):
        raise ValueError('property:schichten')
    for k, e in r.get('eigenschaften', {}).items():
        if not isinstance(e, dict) or 'wert' not in e or not e.get('einheit'):
            raise ValueError('property:'+k)
        if e['wert'] is not None and type(e['wert']) in (int, float) and not math.isfinite(e['wert']):
            raise ValueError('number:'+k)
        if e['wert'] is not None and (not isinstance(e.get('belege'), list) or not e['belege']
                or any(not isinstance(b, dict) or not isinstance(b.get('quelle'), str)
                       or not b['quelle'].strip() for b in e['belege'])):
            raise ValueError('source:'+k)
    # Bereichsprüfung streng für Nutzer- und neue Einträge; unveränderte PALM-Vorgaben nur auf Zahl und Einheit.
    for k in FELDER:
        wert(r, k, vorgabe=palm_vorgabe(r, FELDER[k][0]))
    for s in r.get('schichten', []):
        if not isinstance(s, dict) or s.get('art') not in (None, 'soil', 'pavement'):
            raise ValueError('property:schicht')
        if s.get('dicke_m') is not None and (type(s['dicke_m']) not in (int, float) or not math.isfinite(s['dicke_m']) or s['dicke_m'] <= 0):
            raise ValueError('positive:dicke_m')
        if s.get('dicke_m') is not None and (not isinstance(s.get('belege'), list) or not s['belege']
                or any(not isinstance(b, dict) or not isinstance(b.get('quelle'), str)
                       or not b['quelle'].strip() for b in s['belege'])):
            raise ValueError('source:dicke_m')
        if s.get('eigenschaften'):
            pruefe_eintrag(dict(name='Schicht', editor_typ='material', eigenschaften=s['eigenschaften']))


def einfrieren(ident, bestand):
    eintraege, unterwegs = {}, set()

    def sammeln(n):
        if n in unterwegs:
            raise ValueError('cycle:'+n)
        if n in eintraege:
            return
        if n not in bestand:
            raise ValueError('reference:'+n)
        unterwegs.add(n)
        r = deepcopy(bestand[n])
        for s in r.get('schichten', []):
            if s.get('material_ref'):
                sammeln(s['material_ref'])
        for rolle in ('aufbau', 'bodenprofil', 'fensterprofil'):
            if r.get('referenzen', {}).get(rolle):
                sammeln(r['referenzen'][rolle])
        eintraege[n] = r
        unterwegs.remove(n)

    sammeln(ident)
    # PALM-Belagaufbauten können eine Null-Referenz „Bodenart des Falls“ enthalten.
    # Auch deren hydraulische Werte gehören zum eingefrorenen Definitionsstand.
    for r in list(eintraege.values()):
        st = r.get('zuordnungen', {}).get('soil_type')
        if type(st) is int:
            sammeln(f'palm:soil_pars:{st}')
    inhalt = {'wurzel': ident, 'eintraege': eintraege}
    return dict(inhalt, sha256=sha256(inhalt))


def hydraulisch_vollstaendig(r):
    """Bodenstoff mit allen van-Genuchten- und Wassergehaltswerten (PALM soil_pars)."""
    e = r.get('eigenschaften', {})
    return all(e.get(FELDER[k][0], {}).get('wert') is not None for k in HYDRAULIK)


def paketdefinition(snapshot, _gesehen=None, *, _soil_type=None):
    """``_soil_type``: Bodentyp des Belags, wenn ein Bodenprofil als dessen Referenz aufgelöst wird."""
    inhalt = {k: snapshot[k] for k in ('wurzel', 'eintraege')}
    if snapshot.get('sha256') != sha256(inhalt):
        raise ValueError('hash:snapshot')
    alle = inhalt['eintraege']
    r = alle[inhalt['wurzel']]
    gesehen = set(_gesehen or ())
    if inhalt['wurzel'] in gesehen:
        raise ValueError('cycle:profile')
    gesehen.add(inhalt['wurzel'])
    typ = editor_typ(r)
    z = r.get('zuordnungen', {})
    if typ == 'material':
        return 'material', {k: wert(r, k, True) for k in ('lambda', 'rho_c')}
    gebaeude = typ in ('wandprofil', 'dachprofil')
    tab = z.get('palm_tabelle')
    art = z.get('art') or {'pavement_pars': 'pavement', 'vegetation_pars': 'vegetation',
                            'water_pars': 'water'}.get(tab)
    if not gebaeude and art is None:
        if typ == 'bodenprofil':
            art = 'vegetation'
        elif r['id'].startswith('palm:belagaufbau:'):
            art = 'pavement'
        else:
            raise ValueError('missing:art')
    if typ == 'bodenprofil' and art != 'vegetation':
        raise ValueError('kind:soil_profile')
    aus = deepcopy(r.get('paket_zusatz', {}))
    aus.pop('massnahmen_name', None)
    aus.update(name=r['name'], herkunft='Materialbestand '+r['id'],
               bibliothek={'id': r['id'], 'sha256': snapshot['sha256'], 'editor_typ': typ})
    for k in ('albedo', 'emissivity', 'z0', 'fenster', 'transmissivitaet') if gebaeude else ('albedo', 'emissivity', 'z0', 'lai'):
        if (v := wert(r, k, gebaeude and k in ('albedo', 'emissivity'))) is not None:
            aus[k] = v
    if gebaeude and 'fenster' not in aus:
        aus.setdefault('fensteranteil_palm_vorgabe', True)
    fensterprofil = r.get('referenzen', {}).get('fensterprofil')
    if gebaeude and fensterprofil:
        if aus.get('fenster_palm_vorgabe'):
            raise ValueError('kind:window_default')
        anderer, f = paketdefinition(dict(wurzel=fensterprofil, eintraege=alle,
                                    sha256=sha256(dict(wurzel=fensterprofil, eintraege=alle))), gesehen)
        if anderer != 'gebaeude':
            raise ValueError('kind:window_profile')
        aus['fenster_schichten'] = f['schichten']
        aus['fenster_albedo'] = f['albedo']
        aus['fenster_emissivity'] = f['emissivity']
        if 'transmissivitaet' in f:
            aus.setdefault('transmissivitaet', f['transmissivitaet'])
    if not gebaeude:
        if art not in ('pavement', 'vegetation', 'water'):
            raise ValueError('range:art')
        aus['art'] = art
        for k in ('pavement_type', 'vegetation_type', 'water_type', 'soil_type'):
            v = z.get(k)
            if v is None and k == art+'_type':
                v = z.get('palm_typ')
            if v is None and k == 'soil_type' and tab == 'soil_pars':
                v = z.get('palm_typ')
            if v is not None:
                if type(v) is not int or v < 1:
                    raise ValueError('range:'+k)
                # Typnummern werden gegen den vorhandenen PALM-Bestand geprüft.
                tabelle = {'pavement_type': 'pavement_pars', 'vegetation_type': 'vegetation_pars',
                           'water_type': 'water_pars', 'soil_type': 'soil_pars'}[k]
                if f'palm:{tabelle}:{v}' not in mb.eintraege():
                    raise ValueError('range:'+k)
                aus[k] = v
        # Ein Bodenprofil liefert nur Schichten und Bodentyp; einen Oberflächentyp liest der Treiber nicht
        # (palm_treiber: boden_profil_code). DECISIONS 13.12.
        if art+'_type' not in aus and typ != 'bodenprofil':
            raise ValueError('missing:'+art+'_type')
        if art != 'water' and 'soil_type' not in aus:
            if _soil_type is None:
                raise ValueError('missing:soil_type')
            aus['soil_type'] = _soil_type
    lagen = r.get('schichten')
    referenzen = r.get('referenzen', {})
    if not lagen and referenzen.get('aufbau'):
        lagen = alle[referenzen['aufbau']].get('schichten')
    # Annahme (DECISIONS 13.12.): Ein einzelner Bodenstoff mit vollständiger Hydraulik gilt als gleichförmige Säule
    # über die PALM-Bodenschichten, wie bisher die PALM-Bodenarten (soil_pars).
    if not lagen and typ == 'bodenprofil' and not (tab == 'soil_pars' or hydraulisch_vollstaendig(r)):
        raise ValueError('missing:hydraulics')
    if not lagen and typ == 'bodenprofil':
        lagen = [dict(oben_m=o, dicke_m=d, material_ref=r['id']) for o, d in bodentiefen()]
    if not lagen and not gebaeude and art != 'water' and referenzen.get('bodenprofil'):
        bereich_boden, boden = paketdefinition(dict(wurzel=referenzen['bodenprofil'], eintraege=alle,
                                       sha256=sha256(dict(wurzel=referenzen['bodenprofil'], eintraege=alle))), gesehen,
                                       _soil_type=aus['soil_type'])
        if bereich_boden != 'boden' or boden['bibliothek']['editor_typ'] != 'bodenprofil':
            raise ValueError('kind:soil_profile')
        aus['schichten'] = deepcopy(boden['schichten'])
        return 'boden', aus
    if not gebaeude and art == 'water':
        return 'boden', aus
    if not lagen or len(lagen) != (4 if gebaeude else 8):
        raise ValueError('layers:4' if gebaeude else 'layers:8')
    aus['schichten'] = []
    oben = 0
    for i, s in enumerate(lagen):
        dicke = s.get('dicke_m')
        if type(dicke) not in (int, float) or not math.isfinite(dicke) or dicke <= 0:
            raise ValueError('positive:dicke_m')
        if not gebaeude and (not math.isclose(dicke, bodentiefen()[i][1], abs_tol=1e-8)
                            or not math.isclose(s.get('oben_m', oben), bodentiefen()[i][0], abs_tol=1e-8)):
            raise ValueError('depth:soil')
        m = alle.get(s.get('material_ref')) if s.get('material_ref') else (
            {'eigenschaften': s['eigenschaften']} if s.get('eigenschaften') else None)
        # Null-Referenz einer PALM-Belaglage bezeichnet ausdrücklich den Bodentyp des Falls.
        if m is None:
            if gebaeude or s.get('bedeutung') != 'Bodenart des Falls; kein thermischer Materialwert':
                raise ValueError('reference:layer')
            m = alle.get(f"palm:soil_pars:{aus['soil_type']}")
            if m is None:
                raise ValueError('reference:soil_type')
        if s.get('art') == 'soil' or 'vg_alpha' in m.get('eigenschaften', {}):
            lg = {'art': 'soil', **{k: wert(m, k, True) for k in HYDRAULIK}}
            if not (lg['residual_moisture'] <= lg['wilting_point'] <= lg['field_capacity'] <= lg['saturation_moisture']):
                raise ValueError('order:soil_moisture')
            if gebaeude:
                raise ValueError('kind:building_layer')
        else:
            if typ == 'bodenprofil':
                raise ValueError('kind:soil_layer')
            lg = {'lambda' if gebaeude else 'lambda_h': wert(m, 'lambda', True), 'rho_c': wert(m, 'rho_c', True)}
            lg.update({'dicke': dicke} if gebaeude else {'art': 'pavement'})
        aus['schichten'].append(lg)
        oben += dicke
    return ('gebaeude' if gebaeude else 'boden'), aus


def paket_eintrag(ident, bereich, definition, typ=None):
    """Vorhandenen Paketstand ohne Werteänderung in das gemeinsame Datenmodell überführen."""
    quelle = definition.get('herkunft') or 'Standortpaket '+ident
    r = dict(id=ident, name=definition.get('name', ident), kategorie='aufbau',
             editor_typ=typ or ('wandprofil' if bereich == 'gebaeude' else 'oberflaeche'),
             eigenschaften={}, quellparameter={}, belege=[{'quelle': quelle, 'zeile': 1}],
             zuordnungen={k: deepcopy(definition[k]) for k in ('art', 'soil_type', 'pavement_type', 'vegetation_type', 'water_type') if k in definition})
    for k in FELDER:
        if k in definition and definition[k] is not None:
            n, u = FELDER[k]
            r['eigenschaften'][n] = eigenschaft(definition[k], u, quelle)
    r['schichten'] = []
    oben = 0
    for i, lg in enumerate(definition.get('schichten', [])):
        d = lg.get('dicke', bodentiefen()[i][1] if bereich == 'boden' else None)
        s = dict(index=i, oben_m=oben, dicke_m=d, material_ref=None,
                 art=lg.get('art', 'pavement'), eigenschaften={}, belege=[{'quelle': quelle, 'zeile': 1}])
        for k, v in lg.items():
            n = 'lambda' if k == 'lambda_h' else k
            if n in FELDER and v is not None:
                eig, u = FELDER[n]
                s['eigenschaften'][eig] = eigenschaft(v, u, quelle)
        r['schichten'].append(s)
        oben += d or 0
    # Angaben, die der Editor nicht verändert, müssen im Export erhalten bleiben.
    r['paket_zusatz'] = {k: deepcopy(v) for k, v in definition.items()
                        if k not in {*FELDER, 'name', 'herkunft', 'schichten', 'bibliothek', 'massnahmen_name', *r['zuordnungen']}}
    if bereich == 'gebaeude':
        # Bestehende Paketsätze ohne Fensterangabe bedeuteten im Adapter Fensteranteil null.
        r['paket_zusatz'].setdefault('fensteranteil_palm_vorgabe', False)
    return r


def bindungsstand(bindung):
    """Arbeitsfassungen erhalten beim Auflösen eine Prüfsumme, keine Bibliotheksrevision."""
    stand = bindung['stand']
    if bindung.get('arbeitsfassung') is True:
        if set(stand) != {'wurzel', 'eintraege'}:
            raise ValueError('hash:draft')
        return dict(stand, sha256=sha256(stand))
    return stand


def einbinden(s, bindungen):
    from dataclasses import replace
    materialien = deepcopy(s.materialien or {})
    for rolle, b in bindungen.items():
        bereich, definition = paketdefinition(bindungsstand(b))
        if bereich not in ('boden', 'gebaeude') or bereich != b['bereich']:
            raise ValueError('kind:binding')
        typ = definition['bibliothek']['editor_typ']
        if rolle not in ('material', 'bodenprofil', 'wand', 'dach') or (
            rolle == 'bodenprofil' and typ != 'bodenprofil' or
            rolle in ('wand', 'dach') and typ != ('wandprofil' if rolle == 'wand' else 'dachprofil') or
            rolle == 'material' and bereich != 'boden'):
            raise ValueError('kind:assignment')
        code = b['code']
        if type(code) is not int or not 101 <= code <= 65535:
            raise ValueError('range:code')
        saetze = materialien.setdefault(bereich, {})
        if str(code) in saetze and saetze[str(code)] != definition:
            raise ValueError('conflict:code')
        saetze[str(code)] = definition
    return replace(s, materialien=materialien)
