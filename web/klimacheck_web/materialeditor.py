"""Systembasis, aktuelle Nutzerfassungen und alte Revisionen ohne globale Neuzuordnung."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import uuid

from klimacheck_core import materialbestand as mb, materialherkunft as mh, materialprofile as mp
from klimacheck_core.meldungen import Meldung


def fehler(e):
    return Meldung('msg.material_editor.invalid', 'Materialdefinition nicht verwendbar: '+str(e), reason=str(e))


class Materialeditor:
    def __init__(self, daten):
        self.ordner = Path(daten) / 'gemeinsam/materialien'

    def _revisionen(self):
        for datei in sorted(self.ordner.glob('*/*.json')):
            if datei.name == 'entwurf.json':
                continue
            d = json.loads(datei.read_text(encoding='utf-8'))
            if d['id'] != d['stand']['wurzel'] or datei.parent.name != mp.sha256(d['id']):
                raise fehler('hash:identity')
            if d['revision'] != d['stand']['sha256'] or d['revision'] != datei.stem:
                raise fehler('hash:revision')
            if mp.sha256({k: d['stand'][k] for k in ('wurzel', 'eintraege')}) != d['revision']:
                raise fehler('hash:snapshot')
            yield d

    def _arbeitsfassungen(self):
        aus = {}
        for datei in self.ordner.glob('*/entwurf.json'):
            d = json.loads(datei.read_text(encoding='utf-8'))
            if (datei.parent.name != mp.sha256(d['id']) or d['eintrag']['id'] != d['id']
                    or type(d['version']) is not int or d['version'] < 1):
                raise fehler('reference:draft')
            aus[d['id']] = d
        return aus

    def systembestand(self, sp=None, sid=None, szenario='ist'):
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
                s, _ = sp.standort(sid)
                for bereich in ('boden', 'gebaeude'):
                    for code, d in (s.materialien or {}).get(bereich, {}).items():
                        # ohne ENVI-met außer bei KAM-Paketen (26.12.2026); Deutsch, weil die Herkunft als Beleg im
                        # Stand steht und dessen Prüfsumme nicht von der Sprache abhängen darf
                        d = mh.anzeige(bereich, d, s.name)
                        for typ in (('wandprofil', 'dachprofil') if bereich == 'gebaeude' else ('oberflaeche',)):
                            ident = f'paket:{sid}:{bereich}:{code}:{typ}'
                            bestand[ident] = mp.paket_eintrag(ident, bereich, d, typ)
        return bestand

    def _aktuell(self):
        ds = {}
        for d in self._revisionen():
            if d['nummer'] > ds.get(d['id'], {}).get('nummer', -1):
                ds[d['id']] = d
        return ds

    @staticmethod
    def _komponente(komponente):
        if komponente not in ('wirksam', 'system', 'nutzer'):
            raise fehler('kind:component')

    def bestand(self, sp=None, sid=None, szenario='ist', komponente='wirksam'):
        self._komponente(komponente)
        bestand = self.systembestand(sp, sid, szenario) if komponente != 'nutzer' else {}
        if komponente == 'system':
            return bestand
        revisionen = list(self._revisionen())
        # Qualifizierte Referenzen bleiben auch nach einer Rücknahme lesbar.
        for d in revisionen:
            bestand[d['id']+'@'+d['revision']] = deepcopy(d['stand']['eintraege'][d['id']])
        for d in self._aktuell().values():
            if not d.get('zurueckgesetzt'):
                bestand[d['id']] = deepcopy(d['stand']['eintraege'][d['id']])
        system = self.systembestand(sp, sid, szenario)
        for ident, d in self._arbeitsfassungen().items():
            if d.get('zurueckgesetzt'):
                bestand.pop(ident, None)
                if komponente != 'nutzer' and ident in system:
                    bestand[ident] = deepcopy(system[ident])
            else:
                bestand[ident] = deepcopy(d['eintrag'])
        return bestand

    def lesen(self, ident, revision=None, sp=None, sid=None, szenario='ist', komponente='wirksam'):
        self._komponente(komponente)
        ds = [d for d in self._revisionen() if d['id'] == ident]
        aktuell = max(ds, key=lambda d: d['nummer']) if ds else None
        arbeit = self._arbeitsfassungen().get(ident)
        schreibrevision = 'entwurf:'+str(arbeit['version']) if arbeit else aktuell['revision'] if aktuell else None
        if revision is not None and revision not in ('system', schreibrevision):
            for d in ds:
                if d['revision'] == revision and komponente != 'system':
                    return d
        elif not arbeit and aktuell and not aktuell.get('zurueckgesetzt') and komponente != 'system':
            return aktuell
        # Nach einer Rücknahme gilt wieder die aktuelle Systembasis, kein alter Systemabzug.
        if komponente == 'nutzer' and ident not in self.bestand(sp, sid, szenario, 'nutzer'):
            raise fehler('reference:identity')
        bestand = self.bestand(sp, sid, szenario, 'system' if komponente == 'system' else 'wirksam')
        try:
            stand = mp.einfrieren(ident, bestand)
        except (ValueError, KeyError) as e:
            raise fehler(e) from e
        quelle = 'nutzer' if arbeit and not arbeit.get('zurueckgesetzt') and komponente != 'system' else 'system'
        kennung = schreibrevision if quelle == 'nutzer' else 'system'
        if revision is not None and revision != kennung and revision != stand['sha256']:
            raise fehler('reference:revision')
        return dict(id=ident, revision=kennung, stand=stand, nummer=arbeit['version'] if arbeit else 0,
                    zeit=arbeit['zeit'] if arbeit else None, begruendung=arbeit['begruendung'] if arbeit else '',
                    komponente=quelle, schreibrevision=schreibrevision, arbeitsfassung=True,
                    zurueckgesetzt=bool(arbeit and arbeit.get('zurueckgesetzt')))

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

    def liste(self, sp, sid=None, szenario='ist', komponente='wirksam'):
        bestand = self.bestand(sp, sid, szenario, komponente)
        system = self.systembestand(sp, sid, szenario)
        ds = {k: v for k, v in self._aktuell().items() if not v.get('zurueckgesetzt')}
        for ident, d in self._arbeitsfassungen().items():
            if d.get('zurueckgesetzt'):
                ds.pop(ident, None)
            else:
                ds[ident] = dict(revision='entwurf:'+str(d['version']), arbeitsfassung=True)
        liste = []
        for ident, r in bestand.items():
            if '@' in ident:
                continue
            if r.get('kategorie') not in ('material', 'aufbau', 'boden', 'oberflaeche', 'wasser', 'pflanze_1d'):
                continue
            liste.append(dict(id=ident, name=r['name'], typ=mp.editor_typ(r),
                              revision=ds.get(ident, {}).get('revision') if komponente != 'system' else None,
                              eigen=ident.startswith('eigen:'), basis_vorhanden=ident in system,
                              arbeitsfassung=ds.get(ident, {}).get('arbeitsfassung', False),
                              komponente='nutzer' if ident in ds and komponente != 'system' else 'system',
                              angepasst=komponente != 'system' and ident in ds and ident in system))
            if liste[-1]['typ'] == 'bodenprofil':
                liste[-1]['als_bodenprofil'] = self.bodenprofil_grund(ident, bestand)
        return sorted(liste, key=lambda r: (r['typ'], r['name'].casefold(), r['id']))

    @staticmethod
    def bodenprofil_grund(ident, bestand):
        """None, wenn der Eintrag als Bodenprofil eines Belags taugt, sonst der Befund (nichts still ausblenden)."""
        try:
            mp.paketdefinition(mp.einfrieren(ident, bestand), _soil_type=1)   # Bodentyp kommt vom Belag
            return None
        except (ValueError, KeyError, TypeError) as e:
            return str(e)

    def nutzerbelaege(self, sp, sid, szenario):
        """Eigene Oberflächen für Maßnahmen → Belag: je Kennung ein Eintrag mit dem zuletzt gespeicherten Stand
        (DECISIONS 11.12.: Speichern ersetzt die Arbeitsfassung). Nicht zuweisbare stehen mit Befund in der Liste
        (DECISIONS 13.12.: nichts still ausblenden)."""
        aus = []
        for ident, r in self.bestand(sp, sid, szenario, 'nutzer').items():
            if '@' in ident or mp.editor_typ(r) != 'oberflaeche':
                continue
            eintrag = dict(id=ident, name=r['name'], revision=None, art=r.get('zuordnungen', {}).get('art'),
                           zuweisbar=False, befunde=[], definition=None)
            try:
                d = self.lesen(ident, sp=sp, sid=sid, szenario=szenario)
            except Meldung as e:
                eintrag['befunde'] = [e.params.get('reason') or e.code]
                aus.append(eintrag)
                continue
            v = self.vorschau(d['stand'])
            eintrag.update(revision=d['revision'], befunde=v['befunde'])
            if v['zuweisbar'] and v['bereich'] == 'boden':
                eintrag.update(zuweisbar=True, art=v['definition'].get('art'), definition=v['definition'])
            elif v['zuweisbar']:
                eintrag['befunde'] = ['kind:assignment']
            aus.append(eintrag)
        return sorted(aus, key=lambda e: (not e['zuweisbar'], e['name'].casefold(), e['id']))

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

    def speichern(self, r, elternrevision, begruendung, sp, sid=None, szenario='ist', autor='', *, _zuruecksetzen=False):
        if not isinstance(begruendung, str) or not begruendung.strip():
            raise fehler('missing:begruendung')
        r = deepcopy(r)
        ursprung = r.get('ursprung') if r.get('id') in (None, 'entwurf') else r['id']
        system = self.systembestand(sp, sid, szenario)
        if r.get('id') in (None, 'entwurf'):
            r['ursprung'] = ursprung
            r['id'] = 'eigen:'+uuid.uuid4().hex
            elternrevision = None
        elif not str(r['id']).startswith('eigen:') and r['id'] not in system:
            raise fehler('reference:identity')
        if _zuruecksetzen and r['id'] not in system:
            raise fehler('reference:system')
        if len(json.dumps(r, allow_nan=False)) > 1_000_000:
            raise fehler('size:entry')
        self.ordner.mkdir(parents=True, exist_ok=True)
        with (self.ordner / '.sperre').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            alt = [d for d in self._revisionen() if d['id'] == r['id']]
            vorher = max(alt, key=lambda d: d['nummer']) if alt else None
            arbeit = self._arbeitsfassungen().get(r['id'])
            erwartet = 'entwurf:'+str(arbeit['version']) if arbeit else vorher['revision'] if vorher else None
            if elternrevision != erwartet:
                raise Meldung('msg.material_editor.conflict', 'Die Definition wurde inzwischen geändert. Neu laden.')
            r.pop('revision_vorgaenger', None)
            stand = self.entwurf(r, sp, sid, szenario)  # prüfen, ohne den flüchtigen Vorschauhash zu speichern
            # B20 (creu 28.12.2026): Fensteroptik mit angegebenem Durchlass; ohne Durchlass prüft der Fallbau
            try:
                bereich, definition = mp.paketdefinition(stand)
            except (ValueError, KeyError, TypeError):
                bereich = None  # unvollständige Entwürfe bleiben speicherbar
            if bereich == 'gebaeude':
                from klimacheck_core.palm_treiber import fenster_satz_befund
                if (befund := fenster_satz_befund(definition)):
                    raise befund
            d = dict(id=r['id'], eintrag=r, version=(arbeit['version']+1 if arbeit else 1),
                     zeit=datetime.now(timezone.utc).isoformat(), autor=autor, begruendung=begruendung.strip(),
                     zurueckgesetzt=_zuruecksetzen)
            ordner = self.ordner / mp.sha256(r['id'])
            ordner.mkdir(exist_ok=True)
            datei = ordner / 'entwurf.json'
            # Genau eine aktuelle Arbeitsfassung; keine Hashdatei je Bearbeitung.
            import os
            temporaer = ordner / ('.'+uuid.uuid4().hex)
            try:
                temporaer.write_text(json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False), encoding='utf-8')
                os.replace(temporaer, datei)
            finally:
                temporaer.unlink(missing_ok=True)
        return self.lesen(r['id'], sp=sp, sid=sid, szenario=szenario)

    def zuruecksetzen(self, ident, elternrevision, begruendung, sp, sid=None, szenario='ist', autor=''):
        system = self.systembestand(sp, sid, szenario)
        if ident not in system:
            raise fehler('reference:system')
        if not elternrevision:
            raise fehler('missing:revision')
        return self.speichern(system[ident], elternrevision, begruendung, sp, sid, szenario, autor,
                              _zuruecksetzen=True)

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
            if (not isinstance(ref, dict) or not {'id', 'revision'} <= set(ref)
                    or set(ref) - {'id', 'revision', 'komponente'} or not ref['revision']):
                raise fehler('missing:revision')
            komponente = ref.get('komponente', 'wirksam')
            d = self.lesen(ref['id'], sp=sp, sid=sid, szenario=szenario, komponente=komponente)
            if d['revision'] != ref['revision']:
                d = self.lesen(ref['id'], ref['revision'], sp, sid, szenario, komponente)
            p = self.vorschau(d['stand'])
            if not p['zuweisbar']:
                raise fehler(', '.join(p['befunde']))
            bereich = p['bereich']
            code = next((int(c) for c, v in (s.materialien or {}).get(bereich, {}).items()
                         if v.get('bibliothek', {}).get('sha256') == d['stand']['sha256']), None)
            if code is None:
                code = max(100, *benutzt)+1
                benutzt.add(code)
            if rolle in ('material', 'bodenprofil') and m.get('typ') not in ('belag', 'abriss'):
                raise fehler('kind:assignment')
            if rolle in ('wand', 'dach') and m.get('typ') not in ('gebaeude', 'gebaeude_aendern'):
                raise fehler('kind:assignment')
            bindungen[rolle] = dict(code=code, bereich=bereich, stand=d['stand'])
            if d.get('arbeitsfassung'):
                bindungen[rolle].update(arbeitsfassung=True, stand={k: deepcopy(d['stand'][k]) for k in ('wurzel', 'eintraege')})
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
                staende = {mp.bindungsstand(b)['sha256']: b['stand']['eintraege']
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
