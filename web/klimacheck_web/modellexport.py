"""Fallbezogener Domain-/Eingabedownload, ohne aktuellen Standort nachzuladen."""
import json
from pathlib import Path

from klimacheck_core.meldungen import Meldung

from .ergebnisse import _NC_SPERRE


def schreiben(sp, fall, art, ziel):
    from klimacheck_core import modellexport as ex
    from klimacheck_core.ablage import sha256
    fall = sp._fall(fall)
    job = sp.k.jobs / fall
    fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    domain = job / f"{fall}_domain.nc"
    info = fj.get("domain_export")
    if art in ("gpkg", "domain"):
        if not info or not domain.is_file():
            raise Meldung("msg.export.no_frozen_domain", "Dieser Fall besitzt keinen eingefrorenen Domainzustand; keine Rekonstruktion aus dem aktuellen Projekt")
        if sha256(domain) != info["sha256"]:
            raise Meldung("msg.export.domain_changed", "Gespeicherter Domainzustand verändert; Export gesperrt")
    if art == "netcdf" and sp.lauf_status(fall)["zustand"] in ("laeuft", "wartet"):
        raise Meldung("msg.export.inputs_while_running", "Vollständiges Eingabearchiv vor dem Start oder nach Laufende exportieren; der Meteotreiber könnte gerade entstehen")
    if art == "netcdf":
        rezept = job / f"{fall}_rezept.json"
        if not fj.get("fallrezept") or not rezept.is_file() or sha256(rezept) != fj["fallrezept"]["sha256"]:
            raise Meldung("msg.export.recipe_changed_or_missing", "Kein unverändertes, beim Bau gebundenes Fallrezept vorhanden")
        if info and (not domain.is_file() or sha256(domain) != info["sha256"]):
            raise Meldung("msg.export.domain_changed", "Gespeicherter Domainzustand verändert; Export gesperrt")
    if art not in ("gpkg", "netcdf", "domain"):
        raise Meldung("msg.common.value_not_allowed", "Unbekanntes Exportformat",
                      field="export.format", value=art, allowed=["gpkg", "netcdf", "domain"])
    ziel = Path(ziel)
    # Dieselbe Sperre wie Ergebnis-/Schnittzugriffe: netCDF-C ist nicht threadsicher.
    with _NC_SPERRE:
        if art == "gpkg":
            ex.domain_gpkg(ziel, domain)
        elif art == "netcdf":
            ex.eingaben_schreiben(ziel, job, fall)
        else:
            import shutil
            with ex.neue_datei(ziel) as tmp, tmp.open("wb") as fh, domain.open("rb") as src:
                shutil.copyfileobj(src, fh, length=ex.BLOCK)
    return ziel
