"""Vorgelagerter Vertrag des Fallbaus (spec/fallrezept.md), ohne Modellimport."""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from .laufkennzeichnung import erstellen as kennzeichnen, lesen as kennzeichnung_lesen
from .meldungen import Meldung

VORGABEN = dict(stufe=1, puffer=None, kontext=0.0, hmax=None, tag="2026-07-20", von=8, bis=18,
                utc_versatz=2, sonne_ab=None, winddamp=True, modus="les", wasser_temperatur=None,
                ensemble=0, minuten=None, transpiration=True, baeume_weglassen=False, wind_min=None)
RECHNUNGSFELDER = {
    "stufe": "buffer_level", "puffer": "buffer_factor", "kontext": "context_m", "hmax": "h_max_m",
    "tag": "date", "von": "start_local_h", "bis": "end_local_h", "utc_versatz": "utc_offset_h",
    "sonne_ab": "sun_elevation_min_deg", "winddamp": "winddamp", "ensemble": "ensemble", "modus": "mode",
    "wasser_temperatur": "water_temperature_c", "minuten": "les_duration_min", "transpiration": "transpiration_enabled",
    "baeume_weglassen": "skip_incomplete_trees", "wind_min": "wind_min_ms",
}
EINGABEN = {"paket", "quelle", "szenario", "antrieb", "antrieb_reihe"}
AUSFUEHRUNG = {"palm_arbeit", "palmrun", "palmrun_optionen", "pmeteo_venv"}
# Ausschließlich Dateien, die standort.lade_paket benutzt; Abwesenheit optionaler Dateien gehört zum Stand.
PAKET_DATEIEN = ("paket.json", "gebaeude_hoehe_m.tif", "boden_code.tif", "herkunft.tif", "gelaende_m.tif",
                 "veg_typ.tif", "veg_hoehe_m.tif", "gebaeude_typ.tif", "gruen_eg.tif", "gruen_og.tif",
                 "gruen_dach.tif", "gruen_dach_art.tif", "wand_code.tif", "dach_code.tif", "veg_lad.tif",
                 "veg_lai.tif", "materialien.json", "pflanzen.json", "baeume.gpkg")
FELDER = {"version", "fall", "jobs", "projekt", "eingaben", "rechnung", "ausgabe", "ausfuehrung",
          "laufkennzeichnung", "notizen", "pruefsummen"}


def _felder(d, soll, name):
    if not isinstance(d, dict) or set(d) != set(soll):
        raise ValueError(f"{name}: Felder müssen vollständig {sorted(soll)} sein")


def rechnung(werte):
    """Entwürfe vervollständigen; gespeicherte Rezepte müssen bereits vollständig sein."""
    if not isinstance(werte, dict):
        raise Meldung("msg.common.object_required", "Unbekannte Rechenparameter im Fallrezept", field="simulation")
    unbekannt = set(werte) - VORGABEN.keys()
    if unbekannt:
        raise Meldung("msg.case_recipe.simulation_unknown_fields", "Unbekannte Rechenparameter im Fallrezept",
                      fields=sorted(str(field) for field in unbekannt))
    r = {**VORGABEN, **werte}
    for k, v in r.items():
        feld = f"simulation.{RECHNUNGSFELDER[k]}"
        if k in ("winddamp", "transpiration", "baeume_weglassen"):
            if type(v) is not bool:
                raise Meldung("msg.common.boolean_required", f"{k}: wahr oder falsch erforderlich", field=feld)
        elif k in ("stufe", "von", "bis", "utc_versatz", "ensemble"):
            if type(v) is not int:
                raise Meldung("msg.common.integer_required", f"{k}: ganze Zahl erforderlich", field=feld)
        elif k not in ("tag", "modus") and v is not None:
            if type(v) not in (int, float) or not math.isfinite(v):
                raise Meldung("msg.common.finite_number_required", f"{k}: endliche Zahl erforderlich", field=feld)
    try:
        if not isinstance(r["tag"], str) or len(r["tag"]) != 10:
            raise ValueError()
        date.fromisoformat(r["tag"])
    except (TypeError, ValueError):
        raise Meldung("msg.common.date_required", "tag: gültiges Datum JJJJ-MM-TT erforderlich", field="simulation.date") from None
    if r["modus"] not in ("les", "oberflaeche") or r["stufe"] not in (1, 2, 3):
        raise Meldung("msg.case_recipe.mode_or_buffer_level_invalid", "Modus oder Pufferstufe ungültig")
    if not 0 <= r["von"] < r["bis"] <= 24 or not -12 <= r["utc_versatz"] <= 14:
        raise Meldung("msg.case_recipe.time_window_or_utc_offset_invalid", "Zeitfenster oder UTC-Versatz ungültig")
    for k, unten, oben in (("puffer", .25, 10), ("kontext", 0, 300), ("hmax", 0, math.inf),
                           ("sonne_ab", 0, 90), ("wasser_temperatur", 0, 40), ("wind_min", 0, 10),
                           ("ensemble", 0, 99)):
        if r[k] is not None and not unten <= r[k] <= oben:
            raise Meldung("msg.common.out_of_range", f"{k}: außerhalb {unten} bis {oben}",
                          field=f"simulation.{RECHNUNGSFELDER[k]}", min=unten, max=None if oben == math.inf else oben)
    if r["kontext"] is None:
        raise Meldung("msg.common.number_required", "kontext: Zahl erforderlich", field="simulation.context_m")
    max_minuten = (r["bis"] - r["von"]) * 60
    if r["minuten"] is not None and not 0 < r["minuten"] <= max_minuten:
        raise Meldung("msg.case_recipe.les_minutes_invalid", "minuten: größer null und höchstens das gewählte Zeitfenster",
                      max_duration_min=max_minuten)
    if r["modus"] == "oberflaeche" and (r["ensemble"] or r["minuten"] is not None):
        raise Meldung("msg.case_recipe.ensemble_requires_les", "Ensemble und verkürzte LES nur im LES-Modus")
    return r


def _pfad(p, basis):
    if not isinstance(p, str) or not p.strip():
        raise ValueError("Nichtleerer Dateipfad erforderlich")
    p = Path(p).expanduser()
    return str((p if p.is_absolute() else basis / p).resolve())


def pruefen(d, *, basis=None):
    """Nur Struktur/Parameter prüfen; keine Eingaben öffnen oder Dateien schreiben."""
    d = json.loads(json.dumps(d, allow_nan=False))
    _felder(d, FELDER, "Fallrezept")
    if type(d["version"]) is not int or d["version"] != 1:
        raise ValueError("Nicht unterstützte Fallrezeptversion")
    if not isinstance(d["fall"], str) or not re.fullmatch(r"[A-Za-z0-9_]{1,80}", d["fall"]):
        raise ValueError("Fallkennung: 1–80 Buchstaben, Ziffern oder Unterstriche")
    _felder(d["rechnung"], VORGABEN, "rechnung")
    d["rechnung"] = rechnung(d["rechnung"])
    _felder(d["eingaben"], EINGABEN, "eingaben")
    e = d["eingaben"]
    if bool(e["paket"]) == bool(e["quelle"]) or bool(e["antrieb"]) == bool(e["antrieb_reihe"]):
        raise ValueError("Genau eine Basis und genau ein Wetterantrieb erforderlich")
    if e["szenario"] and not e["paket"]:
        raise ValueError("Szenario nur mit Standortpaket")
    if d["rechnung"]["wind_min"] is not None and not e["antrieb_reihe"]:
        raise ValueError("Mindestwind nur mit Messreihe")
    _felder(d["projekt"], {"kennung", "domain", "szenario"}, "projekt")
    if any(not isinstance(v, str) or not v for v in d["projekt"].values()):
        raise ValueError("Projekt-/Domain-/Szenariokennung fehlt")
    d["laufkennzeichnung"] = kennzeichnung_lesen(d["laufkennzeichnung"])
    if d["laufkennzeichnung"]["domain"] != d["projekt"]["domain"]:
        raise ValueError("Domain widerspricht der Laufkennzeichnung")
    if d["ausgabe"] != {"profil": "standard-v1"}:
        raise ValueError("Unbekanntes Ausgabeprofil")
    if not isinstance(d["notizen"], dict) or any(not re.fullmatch(r"[a-z_][a-z0-9_]{0,40}", k)
            or not isinstance(v, str) for k, v in d["notizen"].items()):
        raise ValueError("Notizen: Textwerte mit gültigen Schlüsseln erforderlich")
    for k, v in (("standort_id", d["projekt"]["kennung"]), ("szenario_name", d["projekt"]["szenario"])):
        if k in d["notizen"] and d["notizen"][k] != v:
            raise ValueError(f"{k} widerspricht der Projektzuordnung")
    basis = Path.cwd() if basis is None else Path(basis)
    d["jobs"] = _pfad(d["jobs"], basis)
    for k, p in e.items():
        if p is not None:
            e[k] = _pfad(p, basis)
    if d["ausfuehrung"] is not None:
        _felder(d["ausfuehrung"], AUSFUEHRUNG, "ausfuehrung")
        if any(not isinstance(v, str) or not v for v in d["ausfuehrung"].values()):
            raise ValueError("Ausführungsangaben müssen vollständig sein")
        for k in ("palm_arbeit", "pmeteo_venv"):
            d["ausfuehrung"][k] = _pfad(d["ausfuehrung"][k], basis)
    if not isinstance(d["pruefsummen"], dict) or any(v is not None and
            (not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v)) for v in d["pruefsummen"].values()):
        raise ValueError("Ungültige Eingabeprüfsummen")
    d["pruefsummen"] = {_pfad(k, basis): v for k, v in d["pruefsummen"].items()}
    return d


def sha256(pfad):
    h = hashlib.sha256()
    with Path(pfad).open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def _quellen(e):
    pfade = [Path(p) for k, p in e.items() if p and k != "paket"]
    if e["paket"]:
        pfade += [Path(e["paket"]) / name for name in PAKET_DATEIEN]
    return {str(p): sha256(p) if p.is_file() else None for p in pfade}


def eingaben_pruefen(d):
    e = d["eingaben"]
    erforderlich = [Path(p) for k, p in e.items() if p and k != "paket"]
    if e["paket"]:
        erforderlich.append(Path(e["paket"]) / "paket.json")
    if any(not p.is_file() for p in erforderlich):
        raise ValueError("Erforderliche Eingabedatei fehlt")
    ist = _quellen(e)
    if ist != d["pruefsummen"]:
        anders = sorted(k for k in set(ist) | set(d["pruefsummen"]) if ist.get(k) != d["pruefsummen"].get(k)
                        or (k in ist) != (k in d["pruefsummen"]))
        raise ValueError("Eingaben seit Rezeptvorbereitung verändert: " + ", ".join(anders))


def _json_bytes(d):
    return (json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def _neu(p, inhalt):
    """Vorhandene Eingaben niemals mit abweichendem Inhalt überschreiben."""
    if p.exists():
        if p.read_bytes() != inhalt:
            raise ValueError(f"Bereits eingefrorene Datei unterscheidet sich: {p}")
    else:
        with p.open("xb") as f:
            f.write(inhalt)


def _wetter(d):
    from .antrieb import ANTRIEB_FELDER, SimpleForcing
    werte = d.get("werte", d)
    if not isinstance(werte, dict) or set(werte) - set(ANTRIEB_FELDER) - {"wasser_t"}:
        raise ValueError("Unbekannte Felder im idealen Wetter")
    if any(type(v) not in (int, float) or not math.isfinite(v) for k, v in werte.items()):
        raise ValueError("Wetterparameter müssen endliche Zahlen sein")
    vorgaben = SimpleForcing()
    voll = {k: getattr(vorgaben, k) for k in ANTRIEB_FELDER}
    voll.update(werte)
    return {**d, "werte": voll} if "werte" in d else voll


def cli_werte(a):
    werte = {k: getattr(a, k) for k in VORGABEN if hasattr(a, k)}
    werte.update(winddamp=not a.ohne_winddamp, transpiration=not a.ohne_transpiration,
                 baeume_weglassen=a.unvollstaendige_baeume_weglassen)
    return rechnung(werte)


def vorbereiten(*, fall, jobs, eingaben, werte, notizen=None, kennzeichnung=None, projekt=None, ausfuehrung=None):
    """Entwurf vervollständigen und Eingabe-JSONs vor dem Modellbau einfrieren."""
    r = rechnung(werte)
    e = {k: _pfad(str(eingaben[k]), Path.cwd()) if eingaben.get(k) is not None else None for k in EINGABEN}
    if bool(e["paket"]) == bool(e["quelle"]) or (e["antrieb"] and e["antrieb_reihe"]):
        raise ValueError("Eindeutige Basis und Wetterantrieb erforderlich")
    notizen = dict(notizen or {})
    sz = json.loads(Path(e["szenario"]).read_text()) if e["szenario"] else {}
    if not isinstance(sz, dict) or not isinstance(sz.get("massnahmen", []), list):
        raise ValueError("Ungültiges Szenario")
    domain = (kennzeichnung or {}).get("domain") or notizen.get("standort_id") or (Path(e["paket"]).name if e["paket"] else "legacy_static")
    projekt = projekt or dict(kennung=notizen.get("standort_id", domain), domain=domain,
                              szenario=notizen.get("szenario_name", sz.get("name", "ist")))
    kennzeichnung = kennzeichnung or kennzeichnen(domain, szenario=projekt["szenario"], ensemble=r["ensemble"],
                                                 typen=[m["typ"] for m in sz.get("massnahmen", [])])
    kopien = {}
    job = Path(jobs).expanduser().resolve() / fall
    for k in ("szenario", "antrieb", "antrieb_reihe"):
        if e[k]:
            inhalt = json.loads(Path(e[k]).read_text(encoding="utf-8"))
            if not isinstance(inhalt, dict):
                raise ValueError(f"{k}: JSON-Objekt erforderlich")
            ziel = job / f"{fall}_{k}.json"
            # Schon eingefrorene Dateien bytegenau erhalten (auch ihre Formatierung).
            roh = Path(e[k]).read_bytes()
            if k == "antrieb":
                normal = _wetter(inhalt)
                if normal != inhalt:
                    roh = _json_bytes(normal)
            kopien[ziel] = roh
            e[k] = str(ziel)
    if not e["antrieb"] and not e["antrieb_reihe"]:
        ziel = job / f"{fall}_antrieb.json"
        kopien[ziel] = _json_bytes(_wetter({}))
        e["antrieb"] = str(ziel)
    d = dict(version=1, fall=fall, jobs=str(Path(jobs).expanduser().resolve()), projekt=projekt,
             eingaben=e, rechnung=r, ausgabe={"profil": "standard-v1"}, ausfuehrung=ausfuehrung,
             laufkennzeichnung=kennzeichnung, notizen=notizen, pruefsummen={})
    d = pruefen(d)
    # Vor Schreibzugriffen auch die Basis auf Lesbarkeit prüfen.
    if not Path(e["paket"] if e["paket"] else e["quelle"]).exists():
        raise ValueError("Basis des Fallrezepts fehlt")
    for ziel, inhalt in kopien.items():
        if ziel.exists() and ziel.read_bytes() != inhalt:
            raise ValueError(f"Eingefrorene Eingabe unterscheidet sich: {ziel}")
    job.mkdir(parents=True, exist_ok=True)
    for ziel, inhalt in kopien.items():
        _neu(ziel, inhalt)
    d["pruefsummen"] = _quellen(e)
    return d


def speichern(d):
    d = pruefen(d)
    eingaben_pruefen(d)
    job = Path(d["jobs"]) / d["fall"]
    job.mkdir(parents=True, exist_ok=True)
    p = job / f"{d['fall']}_rezept.json"
    if p.exists():
        if pruefen(json.loads(p.read_text(encoding="utf-8")), basis=p.parent) != d:
            raise ValueError(f"Bereits eingefrorenes Fallrezept unterscheidet sich: {p}")
    else:
        _neu(p, _json_bytes(d))
    return p


def laden(pfad, *, erwartet=None, quellen_pruefen=True):
    p = Path(pfad).expanduser().resolve()
    if erwartet is not None and sha256(p) != erwartet:
        raise ValueError("Fallrezept seit Vorbereitung verändert; neue Vorbereitung erforderlich")
    d = pruefen(json.loads(p.read_text(encoding="utf-8")), basis=p.parent)
    if quellen_pruefen:
        eingaben_pruefen(d)
    return d


def argumente(d):
    """Explizites Rezept an den vorhandenen Fallbauer übergeben, ohne neue Defaults."""
    r, e = d["rechnung"], d["eingaben"]
    return SimpleNamespace(**{k: v for k, v in r.items() if k not in ("winddamp", "transpiration", "baeume_weglassen")},
                           **e, fall=d["fall"], jobs=d["jobs"], ohne_winddamp=not r["winddamp"],
                           ohne_transpiration=not r["transpiration"],
                           unvollstaendige_baeume_weglassen=r["baeume_weglassen"])
