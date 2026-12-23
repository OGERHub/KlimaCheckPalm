#!/usr/bin/env python3
"""Entscheidungsvermerke aufnehmen, ohne Quelldateien zu verändern (Stufe 1).

Liest den Arbeitsstand der mit git ls-files ermittelten versionierten Dateien,
außer legacy/. Jede Wortfundstelle erhält eine CSV-Zeile; Wiederholungen im
selben Satz bleiben einzelne Fundstellen. Erzeugte Dateien erhalten die Klasse
erzeugt. Unklare Zuschreibungen bleiben ohne Person und ohne Neufassung.

    python3 -B scripts/entscheider_zuordnen.py --csv docs/intern/entscheider-zuordnung-2026-12-23.csv
    python3 -B scripts/entscheider_zuordnen.py --selbsttest

Stufe 2 (--anwenden <tabelle>) gehört nicht zu diesem Skriptstand.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import csv
import io
import json
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPALTEN = ('datei', 'zeile', 'form', 'klasse', 'vorschlag', 'grund', 'kontext',
           'vorgeschlagene_neufassung')
FUND = re.compile(r'\bprojekt[-_ \t\r\n]*leit(?:er\w*|ung\w*|end\w*)', re.I)
DIDAKTIK = re.compile(r'\b(?:didakt\w*|lernpfad\w*|lernweg\w*|lernwege\w*|lernauftrag\w*|'
                      r'lernauftr[aä]g\w*|lernend\w*|lernzugang\w*|lernzug[aä]ng\w*|'
                      r'lernfortschritt\w*|lernstand\w*|unterricht\w*|schüler\w*|schueler\w*|'
                      r'schülerinnen\w*|lehrkr[aä]ft\w*|kurs(?:e|en|profil\w*|inhalt\w*|sitzung\w*)?|sus)\b', re.I)
TECHNIK = re.compile(r'\b(?:zugangsmodell\w*|mitgliedschaft\w*|passw[oö]rt\w*|passwort\w*|'
                     r'authent\w*|server\w*|datenformat\w*|api\w*|json|cookie\w*|'
                     r'cpu|ram|scheduler\w*|netcdf|fortran|hydraul\w*|theta|exner|'
                     r'les|rans|windprofil\w*|bodenfeuchte\w*|bodentemperatur\w*|'
                     r'prüfsumm\w*|pruefsumm\w*|sha256|git|datenbank\w*|warteschlange\w*|'
                     r'install\w*|rechner\w*|software\w*|rechte\w*|rollen\w*|profileditor\w*|'
                     r'nutzerverwaltung\w*|anmeldung\w*|gitter\w*|qgis|rezept\w*|reihen\w*|'
                     r'kennung\w*|urls?|zugriffsprotokoll\w*|sichtbarkeit\w*|eigentum\w*|'
                     r'bearbeitbarkeit\w*|modellarbeit\w*|oberflächenmodus|fallsteuerung\w*|'
                     r'oberfläche\w*|platzierung\w*|fenster\w*|button\w*|ansicht\w*|'
                     r'zugriffsrecht\w*|berechtigung\w*|schnittstelle\w*)\b', re.I)
ENTSCHEIDUNG = re.compile(r'\b(?:vorgab\w*|vorgegeb\w*|festleg\w*|festgelegt\w*|entscheid\w*|'
                         r'freigab\w*|freigegeb\w*|verlang\w*|fordert\w*|gefordert\w*|'
                         r'wünsch\w*|wünschte\w*|wunsch|wünscht\w*|präzisiert\w*|'
                         r'begründung\w*|beauftragt\w*|auftrag\w*|aufträge\w*|'
                         r'bestätigt\w*|genehmigt\w*|angenommen|zurückgestellt|'
                         r'korrektur\w*|maßstab|beschloss\w*|abgenommen|abnahme\w*|'
                         r'entschieden|klarstellung\w*|klargestellt|absprache|regel\w*|will|möchte|'
                         r'präzisierung\w*|präzisierungen|korrigier\w*|benennungswunsch)\b', re.I)
ROLLEN = re.compile(r'\b(?:zugang\w*|mitglied\w*|admin\w*|konto\w*|konten|login\w*|'
                    r'rollen?\w*|eigentum\w*|geteilt\w*|teilen|szenario\w*|varianten?\w*|'
                    r'zugriffsrecht\w*|berechtigung\w*|verwalte\w*|verwaltung\w*|'
                    r'projekt_setzen|leitung\w*|gast|nutzervorlage\w*|lehrkraft|lehrkräfte|lernwege\w*)\b', re.I)
GEMEINSAM = re.compile(r'\b(?:ammo|ammoneit|rieke|christoph|reudenbach|creu)\b', re.I)
ABKUERZUNGEN = ('z. b.', 'd. h.', 'u. a.', 'u. ä.', 'bzw.', 'ca.', 'vgl.',
                'abschn.', 'abb.', 'tab.', 'nr.', 's.', 'ff.', 'et al.')


@dataclass(frozen=True)
class Kontext:
    satz: str
    vorher: str
    nachher: str
    rahmen: str


def erzeugt(pfad: str) -> bool:
    return (pfad in {'docs/i18n/textliste.csv', 'docs/literatur/literatur.md',
                     'docs/literatur/gui-materialien.md'}
            or bool(re.fullmatch(r'web/klimacheck_web/static/hilfe[^/]*\.html', pfad)))


def versionierte_dateien(wurzel: Path) -> list[str]:
    out = subprocess.run(['git', '-C', str(wurzel), 'ls-files', '-z', '--cached'],
                         capture_output=True, check=True).stdout
    return sorted({p.decode('utf-8') for p in out.split(b'\0') if p and not p.startswith(b'legacy/')})


def _grenzen(text: str) -> list[int]:
    """Satzgrenzen; Dezimalwerte, Daten, Abkürzungen und Inline-Code bleiben zusammen."""
    maskiert = list(text)
    for m in re.finditer(r'`[^`]*`|https?://\S+|\b[\w/.-]+\.(?:py|md|json|f90|html|js|csv|bib)(?::[\d–-]+)?', text):
        maskiert[m.start():m.end()] = ' ' * (m.end() - m.start())
    pruef = ''.join(maskiert)
    # Auch den ersten Punkt mehrteiliger Abkürzungen maskieren.
    maske = list(pruef)
    for kuerzel in ABKUERZUNGEN:
        for m in re.finditer(re.escape(kuerzel), pruef, re.I):
            maske[m.start():m.end()] = ' ' * (m.end() - m.start())
    pruef = ''.join(maske)
    grenzen = [0]
    for m in re.finditer(r'[.!?](?=\s|$)', pruef):
        i = m.start()
        if pruef[i] == '.':
            # Datum (auch 22.12. ohne Jahr), Dezimalwert, Gliederungsziffer.
            if i and pruef[i - 1].isdigit():
                continue
            anfang = pruef[max(0, i - 12):i + 1].lower()
            if any(anfang.endswith(a) for a in ABKUERZUNGEN):
                continue
            if re.search(r'\b[A-ZÄÖÜ]\.$', pruef[max(0, i - 3):i + 1]):
                continue
        grenzen.append(m.end())
    return grenzen + [len(text)]


def quellbereiche(text: str, endung: str) -> list[tuple[int, int]]:
    """Python-Kommentare und Zeichenketten begrenzen; keinen Funktionsrumpf als Satz lesen."""
    if endung != '.py':
        return []
    starts = [0] + [m.end() for m in re.finditer('\n', text)]
    out = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type not in (tokenize.STRING, tokenize.COMMENT):
                continue
            a, b = starts[t.start[0] - 1] + t.start[1], starts[t.end[0] - 1] + t.end[1]
            if t.type == tokenize.COMMENT:
                a += 1
            else:
                q = re.match(r'[rubf]*(\x22{3}|\x27{3}|\x22|\x27)', t.string, re.I)
                if q:
                    a += q.end()
                    b -= len(q[1])
            out.append((a, b))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return out


def kontext(text: str, beginn: int, ende: int, bereiche=None, endung='') -> Kontext:
    """Satz der Fundstelle, mit Absatz/Zelle als zusätzlichem Zuordnungsrahmen."""
    # Innerhalb eines Python-Tokens bleiben: Unterrichtsbezeichner aus einem
    # benachbarten Codeblock dürfen die Zuschreibung nicht beeinflussen.
    if bereiche:
        bereich = next(((a, b) for a, b in bereiche if a <= beginn and ende <= b), None)
        if bereich:
            a, b = bereich
            return kontext(text[a:b], beginn - a, ende - a)
    a = text.rfind('\n', 0, beginn) + 1
    b = text.find('\n', ende)
    if b < 0:
        b = len(text)
    # Tabellenzellen nicht mit Nachbarzellen oder Nachbarzeilen vermischen.
    zeile = text[a:b]
    if zeile.lstrip().startswith('|'):
        links = text.rfind('|', a, beginn)
        rechts = text.find('|', ende, b)
        a = links + 1 if links >= a else a
        b = rechts if rechts >= 0 else b
    elif endung in ('.js', '.html', '.json', '.csv'):
        # Einzelne sichtbare Zeichenkette/HTML-Text, keine Nachbaranweisungen.
        for m in re.finditer(r'\x22(?:[^\x22\\]|\\.)*\x22|\x27(?:[^\x27\\]|\\.)*\x27|>[^<>]*<', zeile):
            if a + m.start() < beginn and ende < a + m.end():
                a, b = a + m.start() + 1, a + m.end() - 1
                break
    else:
        # Zusammenhängende Fließtext- und Kommentarzeilen aufnehmen.
        while a > 0:
            pa = text.rfind('\n', 0, a - 1) + 1
            alt = text[pa:a - 1]
            if not alt.strip() or re.match(r'^\s*(?:#{1,6}\s|\||```)', alt):
                break
            a = pa
            if re.match(r'^\s*(?:[-*+]\s|\d+\.\s)', alt):
                break
        while b < len(text):
            nb = text.find('\n', b + 1)
            if nb < 0:
                nb = len(text)
            neu = text[b + 1:nb]
            if not neu.strip() or re.match(r'^\s*(?:#{1,6}\s|\||[-*+]\s|\d+\.\s|```)', neu):
                break
            b = nb
    roh = text[a:b]
    # Präfixe von umgebrochenen Python-/JS-Kommentaren gehören nicht zum Satz.
    roh = re.sub(r'\n[ \t]*(?:#|//)?[ \t]*', ' ', roh)
    # Position nach derselben Normalisierung auf dem Präfix bestimmen.
    vor = re.sub(r'\n[ \t]*(?:#|//)?[ \t]*', ' ', text[a:beginn])
    ziel = re.sub(r'\s+', ' ', text[beginn:ende])
    pos = len(vor)
    grenzen = _grenzen(roh)
    sa = max(g for g in grenzen if g <= pos)
    sb = next((g for g in grenzen if g >= pos + len(ziel)), len(roh))
    # Bei einer Attribution nach einem abgeschlossenen Satz dessen Inhalt mitführen.
    teil = roh[sa:sb]
    rest = FUND.sub('', teil)
    rest = re.sub(r'\d|[\W_]|\b(?:vom|von|am|festlegung|vorgabe|entscheidung)\b', '', rest, flags=re.I)
    if len(rest) < 5 and sa > 0:
        sa = max(g for g in grenzen if g < sa)
    satz = roh[sa:sb].strip().strip('|').strip()
    # Das genaue Ziel im Satz anhand der bekannten Präfixlänge lokalisieren.
    offset = pos - sa - (len(roh[sa:sb]) - len(roh[sa:sb].lstrip()))
    return Kontext(satz, satz[:max(0, offset)], satz[max(0, offset) + len(ziel):], roh.strip())


def _marken(muster, text):
    return sorted({m.group(0) for m in muster.finditer(text)}, key=str.casefold)


def klassifizieren(datei: str, form: str, k: Kontext) -> tuple[str, str, str]:
    if erzeugt(datei):
        return 'erzeugt', '', 'Erzeugte Datei; später aus der bearbeiteten Quelle neu erzeugen.'
    if datei == 'DECISIONS.md' and 'Entschieden hat jeweils' in k.satz:
        return 'unklar', '', 'Pauschale Zuschreibung aller Entscheidungen; neue Unterscheidung creu/ammo satzweise festlegen.'
    vor, nach = k.vorher, k.nachher
    rollenform = re.sub(r'[-_\s]', '', form).lower()
    nah = vor[-100:] + form + nach[:100]
    # Schlüssel und Kennungen der Mitgliedschaft sind keine Personenvermerke.
    if form == 'projektleitung' and (not vor.strip() and not nach.strip() or re.search(r'["\'._\[]$', vor)):
        return 'rolle', '', 'Technische Kennung der Projektrolle; unverändert lassen.'
    if k.satz.strip() in ('Projektleitung', 'projektleitung') and datei.endswith(('.py', '.js', '.json', '.html')):
        return 'rolle', '', 'Rollenbezeichnung als Zeichenkette der Oberfläche; unverändert lassen.'
    if rollenform == 'projektleitung' and k.satz.strip().startswith('--projektleitung'):
        return 'rolle', '', 'CLI-Option für die Projektrolle; unverändert lassen.'
    rolle = bool(ROLLEN.search(k.satz))
    if re.fullmatch(r'projektleitung(?:en)?', rollenform) and (
            re.match(r'(?:\*\*)?\s*(?::\s*je Projekt|von\s+`)', nach, re.I)
            or re.search(r'fachlich\s*$', vor, re.I)):
        return 'rolle', '', 'Explizite Projektrolle (je Projekt, benanntes Projekt oder Lehrkraft); unverändert lassen.'
    attribution = bool(ENTSCHEIDUNG.search(k.satz)) or bool(re.search(
        r'(?:\(|;|,|:)\s*' + re.escape(form) + r'\s*[,:(]?\s*(?:\d{1,4}[./-])', nah, re.I))
    if re.fullmatch(r'projektleitung(?:en)?', rollenform) and not re.search(
            r'(?:entscheidung|festlegung|vorgabe|begründung|auftrag|wunsch|korrektur|freigabe)'
            r'\s+(?:(?:der|von|durch die)\s+)?(?:\*\*)?$', vor[-65:], re.I):
        if (rolle or datei.endswith(('/zugaenge.py', '/mitgliedschaft.py', '/zugaenge.js', '/de.json', '/en.json',
                                    '/zugaenge.md'))
                or not attribution and re.search(r'\b(?:projekt\w*|modellpaket|standortpläne|fortschritt|ansicht|bitte|übertragen|leitet)\b', k.satz, re.I)):
            return 'rolle', '', 'Projektleitung als Rolle im Zugangsmodell oder in der Oberfläche.'
    if rolle and not attribution and re.search(r'projektleit(?:ung|ungen)', form, re.I):
        return 'rolle', '', 'Mitgliedschafts- oder Bedienkontext; keine historische Zuschreibung.'
    # Auch in einer Tabelle mit Rollen kann ein einzelner Treffer eine Zuschreibung sein.
    if not attribution:
        if datei == 'DECISIONS.md' and re.search(r'Entschieden hat jeweils', k.satz):
            attribution = True
        elif re.search(re.escape(form) + r'(?:\*\*)?\s*(?:vom\s+)?\d', nah, re.I):
            attribution = True
    if not attribution:
        return 'unklar', '', 'Keine eindeutige Entscheidungszuschreibung; Rolle, Herkunft oder allgemeine Zuständigkeit prüfen.'
    if GEMEINSAM.search(k.satz):
        return 'unklar', '', 'Namentliche/gemeinsame Erwähnung im Kontext; Personenzuordnung durch creu erforderlich.'
    # Für Tabellenbeschlüsse und kurze Zuschreibungen ist die vollständige Zelle
    # maßgeblich; DECISIONS benötigt zusätzlich den Gegenstand der gesamten Zeile.
    rahmen = k.rahmen if datei == 'DECISIONS.md' else k.satz
    # Links, Schlüssel und Pfade sind keine Themenwörter: Ein Verweis auf
    # unterrichtsprofile.md macht einen technischen Beschluss nicht didaktisch.
    thema = re.sub(r'\[[^]]*\]\([^)]*\)', '', rahmen)
    thema = re.sub(r'`[^`]*`', '', thema)
    if re.search(r'\bLernzug[aä]ng\w*\b', thema, re.I) and re.search(r'\b(?:Abnahme|Durchlauf)\b', thema, re.I):
        return 'unklar', '', 'Abnahme mit Lernzugang: technische Nutzbarkeit und didaktischer Einsatz nicht eindeutig getrennt.'
    if datei == 'DECISIONS.md' and 'Kurssitzung' in k.satz and 'Hausaufgabe' in k.satz:
        return 'entscheidung', 'ammo', 'Didaktische Zeitplanung: Kurssitzung und spätere Hausaufgabe; keine Festlegung eines Modellparameters.'
    didaktik, technik = _marken(DIDAKTIK, thema), _marken(TECHNIK, thema)
    if didaktik and technik:
        return 'unklar', '', ('Mischthema; didaktisch: ' + ', '.join(didaktik)
                              + '; technisch: ' + ', '.join(technik) + '.')
    if didaktik:
        return 'entscheidung', 'ammo', 'Didaktischer Kontext: ' + ', '.join(didaktik) + '.'
    # Eine isolierte Datumsklammer oder Überschrift belegt noch keinen Gegenstand.
    ohne = FUND.sub('', k.satz)
    ohne = re.sub(r'https?://\S+|\b\d[\d./–,: -]*|\b(?:festlegung|vorgabe|entscheidung|vom|von|am|des|der|dem|den|projekt|leiter)\b',
                  '', ohne, flags=re.I)
    woerter = re.findall(r'[A-Za-zÄÖÜäöüß_]{3,}', ohne)
    if len(woerter) < 2 and not technik:
        return 'unklar', '', 'Gegenstand der Entscheidung im Satz nicht hinreichend bestimmt.'
    stop = {'die', 'der', 'das', 'des', 'dem', 'den', 'ein', 'eine', 'einer', 'einem', 'einen',
            'und', 'oder', 'mit', 'von', 'vom', 'für', 'auf', 'aus', 'nach', 'vor', 'bei',
            'hat', 'ist', 'sind', 'wird', 'werden', 'nicht', 'nur', 'als', 'zur', 'zum',
            'dieser', 'diese', 'dieses', 'jeweils', 'auch', 'durch', 'keine', 'kein'}
    stichwort = ', '.join(technik) if technik else ', '.join(w for w in woerter if w.lower() not in stop)[:150]
    return 'entscheidung', 'creu', 'Nichtdidaktischer Entscheidungsgegenstand: ' + stichwort + '.'


def neufassung(satz: str, person: str, form: str | None = None) -> str:
    """Personennamen ohne Artikel einsetzen; Datum und übrigen Wortlaut erhalten."""
    p = person
    wort = re.escape(form) if form else r'projekt(?:[-_ ]*)leit(?:er(?:s|n|in(?:nen)?)?|ung(?:en)?)'
    neu = re.sub(r'\bvom(?=\s+(?:\*\*)?' + wort + r'\b)',
                 lambda m: 'Von' if m[0][0].isupper() else 'von', satz, flags=re.I)
    neu = re.sub(r'\bdes(?=\s+(?:\*\*)?' + wort + r'\b)', 'von', neu, flags=re.I)
    neu = re.sub(r'\b(Vorgabe|Festlegung|Entscheidung|Begründung|Auftrag|Wunsch|Korrektur|Klarstellung|Präzisierung)'
                 r'\s+der(?=\s+(?:\*\*)?Projektleitung\b)', lambda m: m[1] + ' von', neu, flags=re.I)
    neu = re.sub(r'\b(?:der|dem|den|die)\s+(?=(?:\*\*)?' + wort + r'\b)', '', neu, flags=re.I)
    neu = re.sub(r'\b' + re.escape(form) + r'\b', p, neu) if form else FUND.sub(p, neu)
    # Reine datierte Attributionen in die vereinbarte Klammerform bringen.
    datum = r'(?:\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.(?:\d{4})?)'
    neu = re.sub(r'\((?:(?:Festlegung|Entscheidung|Vorgabe|Freigabe|Auftrag)\s+(?:von\s+)?)?'
                 + re.escape(p) + r'\s*,?\s*(?:vom\s+)?(' + datum + r')',
                 lambda m: '(' + p + ' ' + m[1], neu, flags=re.I)
    neu = re.sub(r'\b(Festlegung|Entscheidung|Vorgabe|Freigabe|Auftrag|Wunsch|Korrektur)\s+'
                 + re.escape(p) + r'\b', lambda m: m[1] + ' von ' + p, neu)
    neu = re.sub(r'\b' + re.escape(p) + r' (\d{4})-(\d{2})-(\d{2})\b',
                 lambda m: p + ' ' + m[3] + '.' + m[2] + '.' + m[1], neu)
    return neu


def sammeln(wurzel: Path = ROOT) -> list[dict]:
    zeilen = []
    for rel in versionierte_dateien(wurzel):
        pfad = wurzel / rel
        ziel = pfad.resolve()
        if not ziel.is_relative_to(wurzel.resolve()) or ziel.is_relative_to((wurzel / 'legacy').resolve()):
            raise ValueError(f'Nicht freigegebenes Dateiziel: {rel}')
        if not pfad.exists():
            print(f'Hinweis: versionierte Datei im Arbeitsbaum gelöscht: {rel}', file=sys.stderr)
            continue
        roh = pfad.read_bytes()
        if b'\0' in roh:
            continue
        try:
            text = roh.decode('utf-8')
        except UnicodeDecodeError:
            # Alte Textdateien müssen ebenfalls mitgezählt werden; Bytes bleiben unangetastet.
            text = roh.decode('latin-1')
        starts = [0] + [m.end() for m in re.finditer('\n', text)]
        bereiche = quellbereiche(text, pfad.suffix)
        for m in FUND.finditer(text):
            k = kontext(text, m.start(), m.end(), bereiche, pfad.suffix)
            # Gegenstand einer DECISIONS-Zeile liegt oft in einer anderen Zelle.
            if rel == 'DECISIONS.md':
                a = text.rfind('\n', 0, m.start()) + 1
                b = text.find('\n', m.end())
                k = Kontext(k.satz, k.vorher, k.nachher, text[a:b if b >= 0 else len(text)])
            klasse, vorschlag, grund = klassifizieren(rel, m.group(), k)
            neu = neufassung(k.satz, vorschlag, m.group()) if vorschlag else ''
            # Ein Satz mit verschieden verwendeten Zielwörtern braucht Handarbeit.
            if vorschlag and len(list(FUND.finditer(k.satz))) > 1:
                urteile = []
                for zielwort in FUND.finditer(k.satz):
                    if zielwort.group() != m.group():
                        continue
                    teil = Kontext(k.satz, k.satz[:zielwort.start()], k.satz[zielwort.end():], k.rahmen)
                    urteile.append(klassifizieren(rel, zielwort.group(), teil)[:2])
                if any(u != (klasse, vorschlag) for u in urteile):
                    klasse, vorschlag, neu = 'unklar', '', ''
                    grund = 'Mehrere Zielwörter mit unterschiedlicher Rolle/Zuschreibung im selben Satz; satzweise Handprüfung.'
            zeilen.append(dict(zip(SPALTEN, (rel, bisect.bisect_right(starts, m.start()), m.group(),
                                            klasse, vorschlag, grund, k.satz, neu))))
    return zeilen


def schreiben(zeilen: list[dict], pfad: Path) -> None:
    # Keine Elternordner erzeugen, keine Quellen ersetzen, kein implizites Überschreiben.
    if pfad.suffix.lower() != '.csv':
        raise ValueError('Ausgabe muss eine neue CSV-Datei sein.')
    if pfad.exists() or pfad.is_symlink():
        raise ValueError(f'Ausgabe existiert bereits; neue Datei wählen: {pfad}')
    with pfad.open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=SPALTEN)
        w.writeheader()
        # Zur Durchsicht zuerst alle ammo-Vorschläge, danach sämtliche unklaren
        # Stellen. Innerhalb der Gruppen Reihenfolge nach Datei und Quellzeile.
        def reihenfolge(z):
            gruppe = 0 if z['vorschlag'] == 'ammo' else {'unklar': 1, 'entscheidung': 2, 'rolle': 3, 'erzeugt': 4}[z['klasse']]
            return gruppe, z['datei'], z['zeile']
        w.writerows(sorted(zeilen, key=reihenfolge))


def bericht(zeilen):
    return {'fundstellen': len(zeilen), 'dateien': len({z['datei'] for z in zeilen}),
            'klassen': dict(sorted(collections.Counter(z['klasse'] for z in zeilen).items())),
            'vorschlaege': dict(sorted(collections.Counter(z['vorschlag'] or 'leer' for z in zeilen).items())),
            'haeufigste_dateien': collections.Counter(z['datei'] for z in zeilen).most_common(15),
            'ammo_und_unklar': [z for z in zeilen if z['vorschlag'] == 'ammo' or z['klasse'] == 'unklar']}


def selbsttest():
    import tempfile
    import unittest
    from unittest.mock import patch

    class Pruefung(unittest.TestCase):
        def satz(self, text, form='Projektleiter', datei='docs/beispiel.md'):
            m = next(m for m in FUND.finditer(text) if m.group() == form)
            k = kontext(text, m.start(), m.end())
            return k, klassifizieren(datei, form, k)

        def test_rolle(self):
            _, u = self.satz('Die Projektleitung verwaltet die Mitglieder ihres Projekts.', 'Projektleitung')
            self.assertEqual(u[:2], ('rolle', ''))
            _, u = self.satz('- **Projektleitung:** je Projekt, in der Regel die Lehrkraft.', 'Projektleitung')
            self.assertEqual(u[:2], ('rolle', ''))

        def test_python_kommentar(self):
            text = 'def f():\n    sus = "Unterricht"\n    x = 1  # Rechtezuwachs verboten (Projektleiter 14.12.).\n'
            m = FUND.search(text)
            k = kontext(text, m.start(), m.end(), quellbereiche(text, '.py'), '.py')
            self.assertEqual(k.satz, 'Rechtezuwachs verboten (Projektleiter 14.12.).')
            self.assertEqual(klassifizieren('scripts/beispiel.py', m.group(), k)[:2], ('entscheidung', 'creu'))

        def test_kein_nachbarsatz(self):
            _, u = self.satz('Unterricht für Lehrkräfte. Der Projektleiter bestätigt die Abnahme auf einem zweiten Rechner.')
            self.assertEqual(u[:2], ('entscheidung', 'creu'))

        def test_technik(self):
            _, u = self.satz('Festlegung des Projektleiters: Die Bodenfeuchte beträgt 0,25.', 'Projektleiters')
            self.assertEqual(u[:2], ('entscheidung', 'creu'))

        def test_didaktik(self):
            _, u = self.satz('Der Projektleiter verlangt einen Lernauftrag für den Unterricht.')
            self.assertEqual(u[:2], ('entscheidung', 'ammo'))

        def test_mischthema(self):
            _, u = self.satz('Der Projektleiter verlangt Lernpfade und neue API-Endpunkte.')
            self.assertEqual(u[:2], ('unklar', ''))

        def test_gemeinsam(self):
            _, u = self.satz('Vorgabe des Projektleiters gemeinsam mit ammo: Bodenfeuchte 0,25.', 'Projektleiters')
            self.assertEqual(u[:2], ('unklar', ''))

        def test_kein_gegenstand(self):
            _, u = self.satz('Vorgabe des Projektleiters.', 'Projektleiters')
            self.assertEqual(u[:2], ('unklar', ''))

        def test_satzkontext(self):
            k, _ = self.satz('Einleitung.\n\nDie Vorgabe des\nProjektleiters vom 22.12.2026 betrifft z. B. den Wind.\n\nEnde.', 'Projektleiters')
            self.assertEqual(k.satz, 'Die Vorgabe des Projektleiters vom 22.12.2026 betrifft z. B. den Wind.')

        def test_grammatik(self):
            for alt, neu in [('Vorgabe des Projektleiters.', 'Vorgabe von creu.'),
                             ('Vom Projektleiter bestätigt.', 'Von creu bestätigt.'),
                             ('Der Projektleiter verlangt einen Lernauftrag.', 'ammo verlangt einen Lernauftrag.'),
                             ('Wind (Projektleiter, 2026-11-11).', 'Wind (creu 11.11.2026).')]:
                self.assertEqual(neufassung(alt, 'ammo' if 'Lernauftrag' in alt else 'creu'), neu)
            self.assertEqual(neufassung('Vorgabe des **Projektleiters**.', 'creu'), 'Vorgabe von **creu**.')
            self.assertEqual(neufassung('Projektleitung: Entscheidung des Projektleiters.', 'creu', 'Projektleiters'),
                             'Projektleitung: Entscheidung von creu.')

        def test_erzeugt(self):
            k = Kontext('Festlegung Projektleiter: Wind.', 'Festlegung ', ': Wind.', 'Wind')
            for pfad in ['docs/i18n/textliste.csv', 'docs/literatur/literatur.md',
                         'docs/literatur/gui-materialien.md', 'web/klimacheck_web/static/hilfe_admin.en.html']:
                self.assertEqual(klassifizieren(pfad, 'Projektleiter', k)[:2], ('erzeugt', ''))

        def test_nur_versioniert_und_kein_ueberschreiben(self):
            with tempfile.TemporaryDirectory() as name:
                r = Path(name)
                (r / 'a.md').write_text('Wind (Projektleiter 22.12.2026).', encoding='utf-8')
                (r / 'unversioniert.md').write_text('Vorgabe Projektleiter.', encoding='utf-8')
                with patch(__name__ + '.versionierte_dateien', return_value=['a.md']):
                    ergebnis = sammeln(r)
                self.assertEqual(len(ergebnis), 1)
                ziel = r / 'neu.csv'
                schreiben(ergebnis, ziel)
                vorher = ziel.read_bytes()
                with self.assertRaises(ValueError):
                    schreiben(ergebnis, ziel)
                self.assertEqual(ziel.read_bytes(), vorher)
                self.assertEqual(len(list(csv.DictReader(io.StringIO(vorher.decode())))), 1)

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Pruefung))
    return 0 if result.wasSuccessful() else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--csv', type=Path, help='Neue Zuordnungstabelle schreiben; keine Quellenänderung')
    ap.add_argument('--selbsttest', action='store_true', help='Eingebaute Tests ohne Quellenänderung ausführen')
    args = ap.parse_args(argv)
    if args.selbsttest:
        if args.csv:
            ap.error('--selbsttest nicht mit --csv verbinden')
        return selbsttest()
    try:
        zeilen = sammeln()
        if args.csv:
            ziel = args.csv.resolve()
            if not ziel.is_relative_to(ROOT) or ziel.is_relative_to(ROOT / 'legacy'):
                raise ValueError('Die neue CSV muss innerhalb des Repositorys und außerhalb von legacy/ liegen.')
            if ziel.relative_to(ROOT).as_posix() in versionierte_dateien(ROOT):
                raise ValueError('Keine versionierte Datei als Ausgabe zulässig.')
            schreiben(zeilen, args.csv)
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        ap.exit(1, f'Abbruch: {e}\n')
    print(json.dumps(bericht(zeilen), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
