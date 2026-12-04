#!/usr/bin/env python3
"""Daten für die statische Ergebnisdemo außerhalb des Code-Repositories auslesen."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'core'), str(ROOT / 'web')]
import numpy as np
from klimacheck_web import ergebnisse
from klimacheck_web.speicher import lade_standort_datei

CASES = ('kc_opendata_steinmuehle_ist_ofl_3', 'kc_opendata_steinmuehle_dc_entsiegelung_ofl_3')
QUANTITIES = ('tsurf', 'bio_mrt', 'utci')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def export(paket, ziel):
    if ziel.resolve().is_relative_to(ROOT):
        raise ValueError('Numerische Raster bleiben außerhalb des Code-Repositories.')
    ziel.mkdir(parents=True, exist_ok=True)
    os.environ['NUMBA_CACHE_DIR'] = str(ziel / 'numba')
    with tempfile.TemporaryDirectory(prefix='kc-demo-export-') as tmp:
        temp = Path(tmp)
        with zipfile.ZipFile(paket) as z:
            for n in z.namelist():
                if Path(n).is_absolute() or '..' in Path(n).parts:
                    raise ValueError('Ungültiger Archivpfad')
            z.extractall(temp)
        for line in (temp / 'SHA256SUMS').read_text().splitlines():
            sha, n = line.split('  ', 1)
            if not (temp / n).resolve().is_relative_to(temp) or digest(temp / n) != sha:
                raise ValueError('Archivprüfsumme ungültig')
        jobs = temp / 'JOBS'
        meta = [json.loads((jobs / c / f'{c}_fall.json').read_text()) for c in CASES]
        field = []
        hours = []
        for ci, case in enumerate(CASES):
            m = ergebnisse.meta(jobs / case, case)
            qfields = []
            for q in QUANTITIES:
                frames = []
                for i in range(len(m['zeiten']['xy'])):
                    values, seconds = ergebnisse.feld(jobs / case, case, q, i)
                    frames.append(values)
                    hour = meta[ci]['zeit_null_ortszeit'] + seconds / 3600.
                    if ci == 0 and q == QUANTITIES[0]:
                        hours.append(hour)
                    elif not np.isclose(hour, hours[i], atol=1e-6, rtol=0):
                        raise ValueError(f'Abweichende Modellortszeit: {case}, {q}, Ausgabe {i}')
                qfields.append(frames)
            field.append(qfields)
        fields = np.asarray(field)
        raum = [ergebnisse.raumbezug(jobs / case, case) for case in CASES]
        ergebnisse.pruefe_vergleichsgitter(raum[0], fields.shape[-2:], raum[1], fields.shape[-2:])
        scene, _ = lade_standort_datei(temp / 'Daten/projekte/opendata_steinmuehle/paket')
        if scene.form != fields.shape[-2:] or not np.allclose(
            (scene.x0, scene.y0, scene.zelle, scene.drehung_grad),
            (raum[0]['x0'], raum[0]['y0'], raum[0]['dx_m'], raum[0]['drehung_grad']),
            atol=1e-6, rtol=0,
        ) or scene.epsg != raum[0]['epsg']:
            raise ValueError('Standortkarte und Auswertekern unterscheiden sich.')
        context = np.where(scene.gebaeude_hoehe > 0, 1, 0)
        np.savez_compressed(ziel / 'felder.npz', fields=fields, context=context)
        info = {
            'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'readout_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'export_script_sha256': digest(Path(__file__)), 'archive_sha256': digest(paket),
            'case_ids': CASES, 'hours': hours, 'quantities': QUANTITIES,
            'width_m': scene.form[1] * scene.zelle, 'height_m': scene.form[0] * scene.zelle,
            'origin': {'x': raum[0]['x0'], 'y': raum[0]['y0'], 'epsg': raum[0]['epsg']},
        }
        (ziel / 'HERKUNFT.md').write_bytes((temp / 'HERKUNFT.md').read_bytes())
        (ziel / 'metadaten.json').write_text(json.dumps(info, indent=2) + '\n')
    return info


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--lernpaar', type=Path, required=True)
    p.add_argument('--ziel', type=Path, required=True)
    a = p.parse_args()
    result = export(a.lernpaar, a.ziel)
    print(f"Ausgelesen: {len(result['hours'])} Zeitpunkte, zwei Fälle, drei Größen; Daten außerhalb des Codes.")
