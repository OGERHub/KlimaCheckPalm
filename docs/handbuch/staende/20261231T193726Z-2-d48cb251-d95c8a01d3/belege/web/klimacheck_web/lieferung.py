"""Herunterladen je Fall (docs/ablage.md): Ergebnisse (Schicht 2) als ZIP, Rohpaket (Schicht 3) als tar.

Ergebnisse: der Ordner, den klimacheck_web.ablegen nach jedem Lauf in projekte/<p>/ergebnisse/<fall>/ schreibt
(Bericht, Fallangaben, Szenario-Paket, Analysepaket, ablage.json mit Prüfsummen).
Das ZIP liefert den geprüften Einzelbericht unter berichte/<berichtsstamm>/.
Rohpaket: site/gemeinsam/scripts/lauf_paket.py packen <job> schreibt <jobs>/../LIEFERUNG/<fall>_roh.tar und
erst am Ende <fall>_roh.sha256; fertig ist es also, wenn die .sha256 da ist. Gepackt wird im Hintergrund.
"""
from __future__ import annotations

import json
import hashlib
import os
import shlex
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from . import run_report
from .ablegen import ziel_ordner
from .ergebnisse import _NC_SPERRE
from klimacheck_core import materialherkunft as mh
from klimacheck_core.meldungen import Meldung
from klimacheck_core.modellexport import domain_schreiben
from klimacheck_core.szenario import anwenden

REPO = Path(__file__).resolve().parents[2]
LAUF_PAKET = REPO / "site" / "gemeinsam" / "scripts" / "lauf_paket.py"


def lieferordner(sp) -> Path:
    return sp.k.jobs.parent / "LIEFERUNG"


def roh_befehl(sp, fall: str) -> list[str]:
    return [sys.executable, str(LAUF_PAKET), "packen", str(sp.k.jobs / fall), "--ziel", str(lieferordner(sp))]


def stand(sp, fall: str) -> dict:
    """Was es zu einem Fall herunterzuladen gibt."""
    job = sp.k.jobs / fall
    erg = ziel_ordner(sp.daten, job, fall)
    a = erg / "ablage.json"
    ab = json.loads(a.read_text(encoding="utf-8")) if a.exists() else None
    dateien = []
    if ab:
        for rel, h in sorted(ab.get("dateien", {}).items()):
            p = erg / rel
            dateien.append({"pfad": rel, "sha256": h, "bytes": p.stat().st_size if p.exists() else None})
    einzelbericht = run_report.report_for_run(sp.daten, fall, erg) if ab is not None else None
    tar, summe = lieferordner(sp) / f"{fall}_roh.tar", lieferordner(sp) / f"{fall}_roh.sha256"
    roh = {"datei": tar.name, "fertig": summe.exists(), "laeuft": tar.exists() and not summe.exists(),
           "bytes": tar.stat().st_size if tar.exists() else None,
           "sha256": summe.read_text(encoding="utf-8").split()[0] if summe.exists() else None,
           "bericht": (job / f"{fall}_bericht.json").exists(),
           "befehl": shlex.join(roh_befehl(sp, fall))}
    try:
        ordner = str(erg.relative_to(sp.daten))
    except ValueError:
        ordner = str(erg)
    return {"fall": fall, "ergebnisse": {"ordner": ordner, "vorhanden": ab is not None,
                                         "abgelegt": (ab or {}).get("abgelegt"), "dateien": dateien,
                                         "bytes": sum(d["bytes"] or 0 for d in dateien),
                                         "einzelbericht": einzelbericht.name if einzelbericht else None},
            "rohpaket": roh}


def ergebnisse_zip(sp, fall: str) -> Path:
    """ZIP des Ergebnisordners in einer Zwischendatei (der Aufrufer löscht sie nach dem Senden)."""
    erg = ziel_ordner(sp.daten, sp.k.jobs / fall, fall)
    if not (erg / "ablage.json").exists():
        command = shlex.join(["python", "-m", "klimacheck_web.ablegen", fall])
        raise Meldung("msg.run.not_yet_archived", f"{fall}: noch nicht abgelegt ({command})",
                      case_id=fall, command=command)
    berichtsdateien = {}
    bundle = run_report.report_for_run(sp.daten, fall, erg)
    if bundle is not None:
        for endung, inhalt in run_report.read_verified_report_files(bundle).items():
            relativ = Path("berichte") / bundle.name / f"{bundle.name}.{endung}"
            archivdatei = erg / relativ
            if archivdatei.exists():
                if archivdatei.read_bytes() != inhalt:
                    raise ValueError(f"Einzelbericht {bundle.name} weicht von der archivierten Fassung ab")
            berichtsdateien[relativ] = inhalt
    fd, name = tempfile.mkstemp(prefix=f"{fall}_", suffix=".zip")
    ziel = Path(name)
    try:
        with os.fdopen(fd, "wb") as fh, zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(erg.rglob("*")):
                if p.is_file() and p.relative_to(erg) not in berichtsdateien:
                    z.write(p, f"{fall}/{p.relative_to(erg).as_posix()}")
            for relativ, inhalt in berichtsdateien.items():
                z.writestr(f"{fall}/{relativ.as_posix()}", inhalt)
    except BaseException:
        ziel.unlink(missing_ok=True)
        raise
    return ziel


def modellpaket_zip(sp, standort, szenario, *, quellen_des_basisstandorts=False):
    """Exportiert den bearbeiteten Auswertekern, das Basispaket und verfügbare Projektquellen."""
    s, _ = sp.standort(standort)
    sz = sp.szenario(standort, szenario)
    if not sp.kartierungsstatus(standort, sz):
        sz.pop('kartierung_bestaetigt', None)
    modell, _ = anwenden(s, sz['massnahmen'], sp.katalog)
    projekt = sp._projekt(standort)
    basis = sp.standort_ordner(standort)
    pakete = [('paket', sp.paket_ordner(standort)), ('eingaben', projekt / 'eingaben')]
    if basis != projekt and quellen_des_basisstandorts:
        pakete.append(('basisquellen/eingaben', basis / 'eingaben'))
    dateien = {}
    for prefix, root in pakete:
        for p in sorted(root.rglob('*')):
            rel = p.relative_to(root)
            if p.is_file() and all(not t.startswith('.') for t in rel.parts) and not p.is_symlink():
                dateien[f'{prefix}/{rel.as_posix()}'] = p
    for prefix, root in (('', projekt), ('basisquellen/', basis)):
        if prefix and (basis == projekt or not quellen_des_basisstandorts):
            continue
        herkunft = root / 'HERKUNFT.md'
        if herkunft.is_file() and not herkunft.is_symlink():
            dateien[prefix + 'HERKUNFT.md'] = herkunft

    fd, name = tempfile.mkstemp(prefix='klimacheck-modellpaket-', suffix='.zip')
    os.close(fd)
    ziel = Path(name)
    try:
        with tempfile.TemporaryDirectory(prefix='klimacheck-modell-') as temp:
            arbeit = Path(temp)
            domain = arbeit / 'modell.nc'
            with _NC_SPERRE:
                domain_schreiben(domain, modell, sp.katalog, metadaten={'standort': standort, 'szenario': szenario})
            (arbeit / 'szenario.json').write_text(json.dumps(sz, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            dateien['modell.nc'] = domain
            dateien['szenario.json'] = arbeit / 'szenario.json'
            # Paketdateien ohne ENVI-met außer bei KAM-Paketen (materialherkunft.anzeige, creu 26.12.2026)
            paketname = mh.paketname_lesen(sp.paket_ordner(standort))
            for datei, art in (('materialien.json', 'materialien'), ('pflanzen.json', 'pflanzen'), ('paket.json', 'kopf')):
                quelle = dateien.get('paket/' + datei)
                if quelle is None or mh.ist_kam(paketname):
                    continue
                inhalt = json.loads(quelle.read_text(encoding='utf-8'))
                inhalt = ({**inhalt, 'pflanzen': mh.anzeige('pflanzen', inhalt.get('pflanzen'), paketname)}
                          if art == 'pflanzen' else mh.anzeige(art, inhalt, paketname))
                ziel_datei = arbeit / ('paket_' + datei)
                ziel_datei.write_text(json.dumps(inhalt, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
                dateien['paket/' + datei] = ziel_datei
            with zipfile.ZipFile(ziel, 'w', zipfile.ZIP_DEFLATED, compresslevel=2) as archiv:
                summen = []
                for rel, p in sorted(dateien.items()):
                    h = hashlib.sha256()
                    with p.open('rb') as quelle, archiv.open(rel, 'w', force_zip64=True) as datei:
                        for block in iter(lambda: quelle.read(1 << 20), b''):
                            h.update(block)
                            datei.write(block)
                    digest = h.hexdigest()
                    if p.name == 'original.gpkg' and p.parent.name.startswith('gpkg_') and p.parent.name != f'gpkg_{digest}':
                        raise Meldung('msg.vector.checksum_changed', 'Die Prüfsumme einer GeoPackage-Quelldatei hat sich geändert')
                    summen.append(f'{digest}  {rel}\n')
                archiv.writestr('PRUEFSUMMEN.sha256', ''.join(summen))
    except BaseException:
        ziel.unlink(missing_ok=True)
        raise
    return ziel


def roh_packen(sp, fall: str) -> dict:
    """lauf_paket.py packen im Hintergrund starten; Protokoll in LIEFERUNG/<fall>_roh.log."""
    s = stand(sp, fall)["rohpaket"]
    if s["fertig"] or s["laeuft"]:
        return s
    if not s["bericht"]:
        command = shlex.join(["python", "-m", "klimacheck_web.bericht", fall])
        raise Meldung("msg.run.report_missing", f"{fall}: kein Laufbericht; zuerst {command}",
                      case_id=fall, command=command)
    if sp.lauf_status(fall)["zustand"] == "laeuft":
        raise Meldung("msg.run.case_still_running", f"{fall} läuft noch", case_id=fall)
    lieferordner(sp).mkdir(parents=True, exist_ok=True)
    with open(lieferordner(sp) / f"{fall}_roh.log", "w") as log:     # der Kindprozess behält seine Kopie
        subprocess.Popen(roh_befehl(sp, fall), stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return dict(s, laeuft=True)
