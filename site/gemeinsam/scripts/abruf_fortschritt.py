"""Empfangene HTTP-Antwortblöcke für die Stillstandsüberwachung protokollieren."""

import json
import os
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit


def fortschritt_melden(quelle, gelesen):
    datei = os.environ.get('KC_OPENDATA_FORTSCHRITT')
    if datei:
        ziel = Path(datei)
        temp = ziel.with_suffix('.tmp')
        try:
            temp.write_text(json.dumps({'quelle': quelle, 'bytes': gelesen}), encoding='utf-8')
            temp.replace(ziel)
        except OSError as exc:
            print(f'Abrufstatus konnte nicht aktualisiert werden: {exc.strerror}', flush=True)
    print(f'Abruf {quelle}: {gelesen} Bytes gelesen', flush=True)


def antwortbloecke(antwort):
    quelle = urlsplit(getattr(antwort, 'url', '')).hostname or 'HTTP'
    zuletzt = monotonic()
    gelesen = gemeldet = 0
    for block in antwort.iter_content(chunk_size=8192):
        if not block:
            continue
        gelesen += len(block)
        jetzt = monotonic()
        if gelesen == len(block) or jetzt - zuletzt >= 5:
            fortschritt_melden(quelle, gelesen)
            zuletzt, gemeldet = jetzt, gelesen
        yield block
    if gelesen > gemeldet:
        fortschritt_melden(quelle, gelesen)
