"""Eigenständige Projektkopie: Basismodell und Varianten, ohne Rechnungen oder Konten."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from klimacheck_core.meldungen import Meldung
from .speicher import NAME

FORMAT = "klimacheck-projektkopie"


def _json(pfad, wert):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(wert, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _baum(quelle, ziel):
    """Dateien übernehmen, keine Lauf-/Zugangsdateien außerhalb der gewählten Eingabeordner."""
    if quelle.is_dir():
        for p in quelle.rglob("*"):
            if p.is_file() and not p.is_symlink() and not any(t.startswith('.') for t in p.relative_to(quelle).parts):
                nach = ziel / p.relative_to(quelle)
                nach.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, nach)


def exportieren(sp, sid, szenariodaten=None, *, basisquellen=False):
    sid = sp._sid(sid)
    fd, name = tempfile.mkstemp(prefix="klimacheck-projektkopie-", suffix=".zip")
    os.close(fd)
    ziel = Path(name)
    try:
        with tempfile.TemporaryDirectory(prefix="klimacheck-kopie-") as temp, sp._sperre:
            arbeit = Path(temp)
            projekt = arbeit / "projekt"
            quelle = sp._projekt(sid)
            basis = sp.standort_ordner(sid)
            _baum(sp.paket_ordner(sid), projekt / "paket")
            _baum(sp._varianten(sid), projekt / "varianten")
            for verzeichnis in ("eingaben", "basis"):
                _baum(quelle / verzeichnis, projekt / verzeichnis)
            if basis != quelle and basisquellen:
                _baum(basis / "eingaben", projekt / "basisquellen" / "eingaben")
                # Das kopierte Paket soll seine eigenen Kartierungsquellen wiederfinden.
                kopfpfad = projekt / "paket" / "paket.json"
                kopf = json.loads(kopfpfad.read_text(encoding="utf-8"))
                gpkg = kopf.get("export", {}).get("geopackage")
                if gpkg:
                    von = Path(gpkg)
                    von = von if von.is_absolute() else sp.paket_ordner(sid) / von
                    try:
                        relativ = von.resolve().relative_to((basis / "eingaben").resolve())
                    except ValueError:
                        pass
                    else:
                        kopf["export"]["geopackage"] = "../basisquellen/eingaben/" + relativ.as_posix()
                        _json(kopfpfad, kopf)
                        summen = projekt / "paket" / "PRUEFSUMMEN.sha256"
                        if summen.exists():
                            h = hashlib.sha256(kopfpfad.read_bytes()).hexdigest()
                            summen.write_text("".join(h + "  paket.json\n" if z.split()[-1:] == ["paket.json"] else z
                                                      for z in summen.read_text().splitlines(keepends=True)))
            for ort, prefix in ((quelle, ""), (basis, "basisquellen/")):
                if prefix and (basis == quelle or not basisquellen):
                    continue
                if (ort / "HERKUNFT.md").is_file():
                    p = projekt / prefix / "HERKUNFT.md"
                    p.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ort / "HERKUNFT.md", p)
            # Ein Ist kann selbst eine gespeicherte Kartierungsvariante des Ursprungs sein.
            # Eigene Momentaufnahme statt Verweis auf eine fremde Domain.
            _json(projekt / "ist.json", sp.szenario(sid, "ist"))
            original = quelle / "projekt.json"
            angaben = json.loads(original.read_text(encoding="utf-8")) if original.exists() else {}
            _, kopf = sp.standort(sid)
            _json(projekt / "projekt.json", {k: angaben[k] for k in ("titel", "kuerzel") if k in angaben}
                  | {"titel": angaben.get("titel") or kopf.get("name") or sid})
            varianten = [p.stem for p in (projekt / "varianten").glob("*.json") if p.stem != "ist"]
            manifest = {"format": FORMAT, "version": 1, "ursprungsprojekt": sid,
                        "erstellt": datetime.now(timezone.utc).isoformat(),
                        "szenarien": {n: {k: d[k] for k in ("typ", "tags", "archiviert") if k in d}
                                      for n in varianten for d in [(szenariodaten or {}).get(sid + "/" + n, {})]},
                        "dateien": {}}
            with zipfile.ZipFile(ziel, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
                for p in sorted(projekt.rglob("*")):
                    if p.is_file():
                        rel = p.relative_to(arbeit).as_posix()
                        h = hashlib.sha256()
                        with p.open("rb") as src, z.open(rel, "w", force_zip64=True) as dst:
                            for block in iter(lambda: src.read(1 << 20), b""):
                                h.update(block)
                                dst.write(block)
                        manifest["dateien"][rel] = h.hexdigest()
                z.writestr("projektkopie.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        return ziel
    except BaseException:
        ziel.unlink(missing_ok=True)
        raise


def importieren(sp, archiv, name, titel="", registrieren=None):
    """Neue unabhängige Kopie veröffentlichen; vorhandene Projekte bleiben unverändert."""
    if not NAME.fullmatch(name):
        raise Meldung("msg.project.project_name_invalid", "Projektname: 1–24 Zeichen a–z, 0–9, _", max_length=24)
    ziel = sp._projekt(name)
    with sp._sperre:
        if ziel.exists() or (sp.k.pakete / name / "paket.json").exists():
            raise Meldung("msg.project.project_exists", f"Projekt {name} gibt es schon", project_id=name)
        ziel.parent.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(archiv) as z, tempfile.TemporaryDirectory(prefix=".projektkopie-", dir=ziel.parent) as temp:
                arbeit = Path(temp)
                manifest = json.loads(z.read("projektkopie.json"))
                if manifest.get("format") != FORMAT or manifest.get("version") != 1:
                    raise ValueError("format")
                eintraege = [p for p in z.infolist() if not p.is_dir() and p.filename != "projektkopie.json"]
                dateien = manifest["dateien"]
                if len(eintraege) != len(dateien) or {p.filename for p in eintraege} != set(dateien):
                    raise ValueError("files")
                for info in eintraege:
                    rel = PurePosixPath(info.filename)
                    if (rel.is_absolute() or ".." in rel.parts or "\\" in info.filename
                            or len(rel.parts) < 2 or rel.parts[0] != "projekt"
                            or (info.external_attr >> 16) & 0o170000 == 0o120000):
                        raise ValueError("path")
                    p = arbeit.joinpath(*rel.parts)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    h = hashlib.sha256()
                    with z.open(info) as src, p.open("wb") as dst:
                        for block in iter(lambda: src.read(1 << 20), b""):
                            h.update(block)
                            dst.write(block)
                    if h.hexdigest() != dateien[info.filename]:
                        raise ValueError("checksum")
                entwurf = arbeit / "projekt"
                # Nur die vereinbarten Modelleingaben übernehmen, keine eingeschleusten Ergebnisse.
                erlaubt = {"paket", "varianten", "eingaben", "basis", "basisquellen", "projekt.json", "ist.json", "HERKUNFT.md"}
                if any(p.name not in erlaubt for p in entwurf.iterdir()):
                    raise ValueError("content")
                if not (entwurf / "paket/paket.json").is_file():
                    raise ValueError("base")
                angaben = json.loads((entwurf / "projekt.json").read_text(encoding="utf-8"))
                titel = titel.strip() or angaben.get("titel") or name
                _json(entwurf / "projekt.json", {"titel": titel, "kuerzel": sp.kuerzel_neu(titel),
                      "kopiert_von": manifest.get("ursprungsprojekt"),
                      "angelegt": datetime.now(timezone.utc).isoformat()})
                varianten = entwurf / "varianten"
                varianten.mkdir(exist_ok=True)
                for p in [entwurf / "ist.json", *varianten.glob("*.json")]:
                    if not NAME.fullmatch(p.stem):
                        raise ValueError("scenario")
                    sz = json.loads(p.read_text(encoding="utf-8"))
                    if not isinstance(sz.get("massnahmen"), list):
                        raise ValueError("scenario")
                    sz["basis"] = name
                    sz["name"] = p.stem
                    _json(p, sz)
                if registrieren is None:
                    entwurf.rename(ziel)
                else:
                    registrieren(titel, manifest.get("szenarien", {}), lambda: entwurf.rename(ziel))
        except (ValueError, KeyError, TypeError, zipfile.BadZipFile) as e:
            if isinstance(e, Meldung):
                raise
            raise Meldung("msg.project.copy_invalid", "Die Datei ist keine lesbare vollständige Projektkopie") from e
    sp.protokolliere("projekt_angelegt", projekt=name, kopie_von=manifest.get("ursprungsprojekt"))
    return {"id": name}
