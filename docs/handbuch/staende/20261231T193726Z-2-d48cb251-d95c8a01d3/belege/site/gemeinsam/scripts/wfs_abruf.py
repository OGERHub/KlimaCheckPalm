"""Vollständigkeitsprüfung für GetFeature nach WFS 2.0."""
from __future__ import annotations

import hashlib

from lxml import etree


class Unvollstaendig(ValueError):
    def __init__(self, meldung, anzahl=0):
        super().__init__(meldung)
        self.anzahl = anzahl


def lokal(tag):
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def xml(data):
    return etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True))


def optionen(capabilities):
    root = xml(capabilities)
    if lokal(root.tag) != 'WFS_Capabilities':
        raise ValueError('Keine WFS-Capabilities')
    werte = {n.get('name'): v.text.strip() for n in root.iter() if lokal(n.tag) == 'Constraint'
             for v in n.iter() if lokal(v.tag) == 'DefaultValue' and v.text}
    paging = werte.get('ImplementsResultPaging', '').lower()
    return {'paging': {'true': True, 'false': False}.get(paging), 'count_default': zahl(werte.get('CountDefault'))}


def zahl(wert):
    return int(wert) if isinstance(wert, str) and wert.isdecimal() else None


def collection(data):
    root = xml(data)
    if lokal(root.tag) != 'FeatureCollection':
        raise ValueError(f'WFS lieferte {lokal(root.tag)} statt FeatureCollection')
    return root


def seiten(holen, parameter, erste, *, paging, limit, max_seiten=40, nullzahl_ignorieren=False):
    """Liefert Antwortseiten und die anhand des Trefferzählers belegbare Vollständigkeit."""
    root = collection(erste[0])
    erwartet = zahl(root.get('numberMatched'))
    if erwartet is None:
        try:
            hits, _ = holen({**parameter, 'RESULTTYPE': 'hits'})
            erwartet = zahl(collection(hits).get('numberMatched'))
        except (ValueError, RuntimeError, OSError, etree.XMLSyntaxError):
            pass  # Kein belegbarer Trefferzähler. Die Seiten bleiben prüfbar.
    geliefert, alle, gesehen = 0, [], set()
    data, url = erste
    for _ in range(max_seiten):
        root = collection(data)
        n = zahl(root.get('numberMatched'))
        if erwartet is None:
            erwartet = n
        if n is not None and n != erwartet:
            raise Unvollstaendig('WFS-Trefferzahl hat sich zwischen Abfragen geändert', geliefert)
        mitglieder = [m for m in root if lokal(m.tag) in ('member', 'featureMember') and len(m)]
        ids = [next((v for k, v in m[0].attrib.items() if lokal(k) in ('id', 'fid')), None)
               or hashlib.sha256(etree.tostring(m, with_tail=False)).hexdigest() for m in mitglieder]
        if len(set(ids)) != len(ids) or gesehen.intersection(ids):
            raise Unvollstaendig('WFS lieferte wiederholte Objekte beim Seitenabruf', geliefert)
        gesehen.update(ids)
        zurueck = zahl(root.get('numberReturned'))
        if zurueck not in (None, len(ids)) and not (nullzahl_ignorieren and zurueck == 0):
            raise Unvollstaendig('WFS-Objektzahl stimmt nicht mit der Antwort überein', geliefert + len(ids))
        geliefert += len(ids)
        alle.append((data, url, len(ids)))
        if erwartet is not None and geliefert > erwartet:
            raise Unvollstaendig('WFS lieferte mehr Objekte als die gemeldete Trefferzahl', geliefert)
        if erwartet is not None and geliefert == erwartet:
            return alle, geliefert, erwartet, 'EMPTY' if geliefert == 0 else 'OK'
        if not ids:
            if erwartet is not None:
                raise Unvollstaendig('WFS-Abruf endete vor der gemeldeten Trefferzahl', geliefert)
            return alle, geliefert, erwartet, 'EMPTY' if geliefert == 0 else 'UNVERIFIED'
        if paging is False:
            if erwartet is not None or len(ids) >= limit or root.get('next'):
                raise Unvollstaendig('WFS-Antwort abgeschnitten und Paging deaktiviert', geliefert)
            return alle, geliefert, erwartet, 'UNVERIFIED'
        if paging is None and erwartet is None and len(ids) < limit and not root.get('next'):
            return alle, geliefert, erwartet, 'UNVERIFIED'
        try:
            data, url = holen({**parameter, 'COUNT': limit, 'STARTINDEX': geliefert})
        except (ValueError, RuntimeError, OSError, etree.XMLSyntaxError) as exc:
            raise Unvollstaendig(f'WFS-Folgeseite fehlgeschlagen: {exc}', geliefert) from exc
    raise Unvollstaendig('WFS-Seitenlimit erreicht, bevor der Abruf abgeschlossen war', geliefert)
