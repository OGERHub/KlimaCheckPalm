"""Revisionen und Vorschau des gemeinsamen Materialbestands, ohne globale Neuzuordnung."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import uuid

from klimacheck_core import materialbestand as mb, materialprofile as mp
from klimacheck_core.meldungen import Meldung


def fehler(e):
    return Meldung('msg.material_editor.invalid', 'Materialdefinition nicht verwendbar: '+str(e), reason=str(e))


class Materialeditor:
    def __init__(self, daten):
        self.ordner = Path(daten) / 'gemeinsam/materialien'

    def _revisionen(self):
        for datei in sorted(self.ordner.glob('*/*.json')):
            d = json.loads(datei.read_text(encoding='utf-8'))
            if d['id'] != d['stand']['wurzel'] or datei.parent.name != mp.sha256(d['id']):
                raise fehler('hash:identity')
            if d['revision'] != d['stand']['sha256'] or d['revision'] != datei.stem:
                raise fehler('hash:revision')
            if mp.sha256({k: d['stand'][k] for k in ('wurzel', 'eintraege')}) != d['revision']:
                raise fehler('hash:snapshot')
            yield d

    def bestand(self, sp=None, sid=None, szenario='ist'):
        bestand = deepcopy(mb.eintraege())
        # Metadaten machen den bestehenden Bestand im Editor bedienbar.
        for r in bestand.values():
            r.setdefault('editor_typ', mp.editor_typ(r))
            if r.get('zuordnungen', {}).get('palm_tabelle') == 'soil_pars':
                r['zuordnungen'].update(art='vegetation', vegetation_type=1, soil_type=r['zuordnungen']['palm_typ'])
            if r['id'].startswith('palm:gebaeudeaufbau:'):
                r['paket_zusatz'] = {'fenster_palm_vorgabe': True}
        if sp is not None:
            for code, k in sp.katalog['materialien'].items():
                p = k['palm']
                art = next(n for n in ('pavement', 'vegetation', 'water') if n+'_type' in p)
                native = deepcopy(bestand[f"palm:{art}_pars:{p[art+'_type']}"])
                ident = 'katalog:'+code
                native.update(id=ident, name=k['name'], editor_typ='oberflaeche')
                native['zuordnungen'].update(art=art, **p)
                if art != 'water':
                    native['zuordnungen']['soil_type'] = p.get('soil_type', sp.katalog['unterbau_belag']['soil_type'])
                    if art == 'vegetation':
                        boden = f"palm:soil_pars:{native['zuordnungen']['soil_type']}"
                        native['schichten'] = [dict(index=i, oben_m=o, dicke_m=d, material_ref=boden,
                            belege=deepcopy(bestand[boden]['belege'])) for i, (o, d) in enumerate(mp.bodentiefen())]
                for tab, werte in (k.get('palm_pars') or {}).items():
                    if tab == 'albedo_pars' and '0' in werte:
                        native['eigenschaften']['albedo'] = mp.eigenschaft(werte['0'], '1', 'Katalog '+k['name'])
                    elif tab == 'vegetation_pars' and '10' in werte:
                        native['eigenschaften']['albedo'] = deepcopy(bestand[f"palm:albedo_pars:{int(werte['10'])}"]['eigenschaften']['albedo'])
                bestand[ident] = native
            if sid:
                s, _ = sp.angewendet(sid, szenario)
                for bereich in ('boden', 'gebaeude'):
                    for code, d in (s.materialien or {}).get(bereich, {}).items():
                        for typ in (('wandprofil', 'dachprofil') if bereich == 'gebaeude' else ('oberflaeche',)):
                            ident = f'paket:{sid}:{bereich}:{code}:{typ}'
                            bestand[ident] = mp.paket_eintrag(ident, bereich, d, typ)
        revisionen = sorted(self._revisionen(), key=lambda d: (d['nummer'], d['revision']))
        for d in revisionen:
            bestand[d['id']] = deepcopy(d['stand']['eintraege'][d['id']])
            bestand[d['id']+'@'+d['revision']] = deepcopy(d['stand']['eintraege'][d['id']])
        return bestand

    def lesen(self, ident, revision=None, sp=None, sid=None, szenario='ist'):
        if revision is not None:
            for d in self._revisionen():
                if (d['id'], d['revision']) == (ident, revision):
                    return d
            raise fehler('reference:revision')
        ds = [d for d in self._revisionen() if d['id'] == ident]
        if ds:
            return max(ds, key=lambda d: d['nummer'])
        bestand = self.bestand(sp, sid, szenario)
        try:
            stand = mp.einfrieren(ident, bestand)
        except (ValueError, KeyError) as e:
            raise fehler(e) from e
        return dict(id=ident, revision=stand['sha256'], stand=stand, nummer=0, zeit=None, begruendung='')

    @staticmethod
    def vorschau(stand):
        try:
            bereich, definition = mp.paketdefinition(stand)
            albedotypen = []
            if bereich == 'gebaeude':
                from klimacheck_core.palm_treiber import albedo_typ
                for k in ('albedo', 'fenster_albedo'):
                    if k in definition:
                        typ, wirksam = albedo_typ(definition[k])
                        albedotypen.append(dict(feld=k, eingabe=definition[k], wirksam=wirksam, typ=typ))
            return dict(zuweisbar=bereich != 'material', bereich=bereich, definition=definition, befunde=[],
                        albedotypen=albedotypen)
        except (ValueError, KeyError, TypeError) as e:
            return dict(zuweisbar=False, bereich=None, definition=None, befunde=[str(e)])

    def liste(self, sp, sid=None, szenario='ist'):
        bestand = self.bestand(sp, sid, szenario)
        ds = {}
        for d in self._revisionen():
            if d['nummer'] > ds.get(d['id'], {}).get('nummer', -1):
                ds[d['id']] = d
        liste = []
        for ident, r in bestand.items():
            if '@' in ident:
                continue
            if r.get('kategorie') not in ('material', 'aufbau', 'boden', 'oberflaeche', 'wasser', 'pflanze_1d'):
                continue
            liste.append(dict(id=ident, name=r['name'], typ=mp.editor_typ(r),
                              revision=ds.get(ident, {}).get('revision'), eigen=ident.startswith('eigen:')))
        return sorted(liste, key=lambda r: (r['typ'], r['name'].casefold(), r['id']))

    def entwurf(self, r, sp, sid=None, szenario='ist'):
        r = deepcopy(r)
        r.setdefault('id', 'entwurf')
        r.setdefault('quellparameter', {})
        r.setdefault('belege', [])
        try:
            mp.pruefe_eintrag(r)
            bestand = self.bestand(sp, sid, szenario)
            # Qualifizierte Referenzen behalten die ausdrücklich ausgewählte Revision.
            for d in self._revisionen():
                for k, e in d['stand']['eintraege'].items():
                    if '@' in k:
                        bestand.setdefault(k, deepcopy(e))
            bestand[r['id']] = r
            stand = mp.einfrieren(r['id'], bestand)
        except (ValueError, KeyError, TypeError) as e:
            raise fehler(e) from e
        return stand

    def speichern(self, r, elternrevision, begruendung, sp, sid=None, szenario='ist', autor=''):
        if not isinstance(begruendung, str) or not begruendung.strip():
            raise fehler('missing:begruendung')
        r = deepcopy(r)
        ursprung = r.get('ursprung') if r.get('id') in (None, 'entwurf') else r['id']
        if not str(r.get('id')).startswith('eigen:'):
            r['ursprung'] = ursprung
            r['id'] = 'eigen:'+uuid.uuid4().hex
            elternrevision = None
        if len(json.dumps(r, allow_nan=False)) > 1_000_000:
            raise fehler('size:entry')
        self.ordner.mkdir(parents=True, exist_ok=True)
        with (self.ordner / '.sperre').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            alt = [d for d in self._revisionen() if d['id'] == r['id']]
            vorher = max(alt, key=lambda d: d['nummer']) if alt else None
            if elternrevision != (vorher['revision'] if vorher else None):
                raise Meldung('msg.material_editor.conflict', 'Die Definition wurde inzwischen geändert. Neu laden.')
            if vorher:
                a = vorher['stand']['eintraege'][r['id']]
                for k, e in r.get('eigenschaften', {}).items():
                    if a.get('eigenschaften', {}).get(k) != e and k in a.get('eigenschaften', {}):
                        e['vorherige_angaben'] = [deepcopy(a['eigenschaften'][k])]
            r['revision_vorgaenger'] = elternrevision
            stand = self.entwurf(r, sp, sid, szenario)
            d = dict(id=r['id'], revision=stand['sha256'], stand=stand,
                     elternrevision=elternrevision, ursprung=ursprung,
                     nummer=(vorher['nummer']+1 if vorher else 1),
                     zeit=datetime.now(timezone.utc).isoformat(), autor=autor, begruendung=begruendung.strip())
            ordner = self.ordner / mp.sha256(r['id'])
            ordner.mkdir(exist_ok=True)
            datei = ordner / (d['revision']+'.json')
            # Atomare Veröffentlichung: Leser sehen ausschließlich vollständige Revisionen.
            import os
            temporaer = ordner / ('.'+uuid.uuid4().hex)
            try:
                temporaer.write_text(json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False), encoding='utf-8')
                # Der Inhaltshash ist unveränderlich, auch Metadaten werden nie überschrieben.
                os.link(temporaer, datei)
            finally:
                temporaer.unlink(missing_ok=True)
        return d

    def binden(self, sp, sid, szenario, m, auswahl):
        if not isinstance(auswahl, dict) or set(auswahl) - {'material', 'bodenprofil', 'wand', 'dach'}:
            raise fehler('kind:assignment')
        m = deepcopy(m)
        if m.get('materialbindungen'):
            raise fehler('conflict:bindings')
        s, _ = sp.angewendet(sid, szenario)
        benutzt = {int(c) for art in ('boden', 'gebaeude') for c in (s.materialien or {}).get(art, {})}
        benutzt.update(int(c) for c in sp.katalog['materialien'])
        bindungen = {}
        for rolle, ref in auswahl.items():
            if not isinstance(ref, dict) or set(ref) != {'id', 'revision'} or not ref['revision']:
                raise fehler('missing:revision')
            d = self.lesen(ref['id'], sp=sp, sid=sid, szenario=szenario)
            if d['revision'] != ref['revision']:
                d = self.lesen(ref['id'], ref['revision'], sp, sid, szenario)
            p = self.vorschau(d['stand'])
            if not p['zuweisbar']:
                raise fehler(', '.join(p['befunde']))
            bereich = p['bereich']
            code = next((int(c) for c, v in (s.materialien or {}).get(bereich, {}).items()
                         if v.get('bibliothek', {}).get('sha256') == d['revision']), None)
            if code is None:
                code = max(100, *benutzt)+1
                benutzt.add(code)
            if rolle in ('material', 'bodenprofil') and m.get('typ') not in ('belag', 'abriss'):
                raise fehler('kind:assignment')
            if rolle in ('wand', 'dach') and m.get('typ') not in ('gebaeude', 'gebaeude_aendern'):
                raise fehler('kind:assignment')
            bindungen[rolle] = dict(code=code, bereich=bereich, stand=d['stand'])
            if rolle == 'material':
                m['material'] = 'paket:'+str(code)
            elif rolle == 'bodenprofil':
                m['boden_profil'] = code
            else:
                m[rolle] = code
        try:
            mp.einbinden(s, bindungen)
        except (ValueError, KeyError, TypeError) as e:
            raise fehler(e) from e
        return dict(m, materialbindungen=bindungen)

    def verwendungen(self, sp, ident, sid=None, szenario='ist', alle=False):
        import numpy as np
        projekte = [p['id'] for p in sp.standorte()] if alle else ([sid] if sid else [])
        ergebnis = []
        for projekt in projekte:
            for sz in sp.szenarien(projekt) if alle else [szenario]:
                try:
                    s, _ = sp.angewendet(projekt, sz)
                except (ValueError, KeyError, TypeError, OSError, ImportError) as e:
                    ergebnis.append(dict(standort=projekt, szenario=sz, fehler=str(e)))
                    continue
                staende = {b['stand']['sha256']: b['stand']['eintraege']
                           for m in sp.szenario(projekt, sz)['massnahmen']
                           for b in m.get('materialbindungen', {}).values()}
                for rolle, raster, bereich in (('material', s.boden_code, 'boden'),
                    ('bodenprofil', s.boden_profil_code, 'boden'), ('wand', s.wand_code, 'gebaeude'),
                    ('dach', s.dach_code, 'gebaeude')):
                    if raster is None:
                        continue
                    for code in np.unique(raster):
                        definition = (s.materialien or {}).get(bereich, {}).get(str(int(code)), {})
                        kandidaten = {definition.get('bibliothek', {}).get('id')}
                        kandidaten.update(k.split('@', 1)[0] for k in staende.get(
                            definition.get('bibliothek', {}).get('sha256'), {}))
                        if bereich == 'boden' and not definition:
                            kandidaten.add('katalog:'+str(int(code)))
                            p = sp.katalog['materialien'].get(str(int(code)), {}).get('palm', {})
                            kandidaten.update(f'palm:{art}_pars:{p[art+"_type"]}'
                                              for art in ('pavement', 'vegetation', 'water') if art+'_type' in p)
                        kandidaten.update(f'paket:{projekt}:{bereich}:{int(code)}:{t}'
                                           for t in (('wandprofil', 'dachprofil') if bereich == 'gebaeude' else ('oberflaeche',)))
                        if ident in kandidaten:
                            ergebnis.append(dict(standort=projekt, szenario=sz, rolle=rolle,
                                zellen=int((raster == code).sum()), code=int(code),
                                revision=definition.get('bibliothek', {}).get('sha256')))
        return ergebnis


def gebaeude(sp, sid, szenario, x, y):
    import math
    import numpy as np
    from klimacheck_core.szenario import _zelle
    from klimacheck_core.palm_treiber import gebaeude_ids
    if not all(math.isfinite(v) for v in (x, y)):
        raise fehler('number:position')
    s, _ = sp.angewendet(sid, szenario)
    i, j = _zelle(s, x, y)
    if not (0 <= i < s.form[0] and 0 <= j < s.form[1]) or s.gebaeude_hoehe[i, j] <= 0:
        raise fehler('missing:building')
    ids = gebaeude_ids(s.gebaeude_hoehe > 0)
    sel = ids == ids[i, j]
    werte = dict(hoehe=np.unique(s.gebaeude_hoehe[sel]).tolist())
    for feld, raster, vorgabe in (('gebaeudetyp', s.gebaeude_typ, sp.katalog['gebaeude']['palm_building_type']),
                                ('wand', s.wand_code, 0), ('dach', s.dach_code, 0)):
        werte[feld] = [vorgabe] if raster is None else np.unique(raster[sel]).tolist()
    stand = dict(maske=sel.tolist(), hoehe=s.gebaeude_hoehe[sel].tolist())
    for feld in ('gebaeude_typ', 'wand_code', 'dach_code'):
        raster = getattr(s, feld)
        stand[feld] = None if raster is None else raster[sel].tolist()
    return dict(x=x, y=y, zellen=int(sel.sum()), flaeche_m2=float(sel.sum()*s.zelle**2),
                werte=werte, sha256=mp.sha256(stand))
