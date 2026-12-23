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
from . import palm_parameter

# Vorgaben für Weboberfläche und Server (DECISIONS 21.12., Entscheidung 1; sonne_ab 1,5 nach S0-9, ersetzt 30).
# wasser_temperatur bleibt im Schema, neue Fälle setzen ihn nie (Entscheidung 6).
VORGABEN = dict(stufe=1, puffer=2.0, kontext=0.0, hmax=None, tag="2026-07-20", von=9, bis=18,
                utc_versatz=2, sonne_ab=1.5, winddamp=False, modus="les", wasser_temperatur=None,
                ensemble=0, minuten=None, transpiration=True, baeume_weglassen=True, wind_min=None,
                vorlauf_verfahren=None, boden_quelle=None, boden_tief_c=None, boden_begruendung=None)
# Rechenfelder, die nach dem ersten Rezeptvertrag hinzukamen: gespeicherte Rezepte ohne sie bleiben lesbar und
# erhalten beim Lesen die Vorgabe (vorlauf_verfahren: DECISIONS 21.12., S0-4; boden_*: Bodenquelle, 22.12.2026).
NACHGETRAGEN = {"vorlauf_verfahren", "boden_quelle", "boden_tief_c", "boden_begruendung"}
# Bodenquelle (DECISIONS S0-5, Projektleiter 22.12.2026): Jahresreihe aus HOSTRADA, TRY oder der Messung, sonst
# Handwert der tiefsten Temperatur mit Begründung. Bei Messreihen Pflicht (Vorauswahl nach Präferenz nur im
# Formular, kein Standardwert im Fallbau); beim Idealtag gilt das Potsdam-Monatsmittel automatisch (boden_quelle muss dann None sein, Prüfung im Fallbau).
BODEN_QUELLEN = ("hostrada", "try", "messung", "handwert")
VORLAUF_VERFAHREN = ("extreme", "wettergang")
# Vorlauf-Luft ohne Angabe im Rezept (None): Vorgabe nach Antriebsart (Projektleiter 21.12.2026, S0-4).
# Messreihe (eingaben.antrieb_reihe, mehrtägig mit wechselndem Tmin) „wettergang“, Idealtag (eingaben.antrieb,
# periodischer Tagesgang) „extreme“. Aufgelöst wird beim Fallbau (fall_bauen.py), weil rechnung() die Eingaben
# nicht kennt; der Fall hält Verfahren und Herkunft fest.
VORLAUF_VORGABE = {"messreihe": "wettergang", "idealtag": "extreme"}


def vorlauf_verfahren(wert, messreihe: bool):
    """(Verfahren, Herkunft): der Rezeptwert, sonst die Vorgabe der Antriebsart."""
    if wert is not None:
        return wert, "rezept"
    return VORLAUF_VORGABE["messreihe" if messreihe else "idealtag"], "vorgabe_antriebsart"


# Mindestwind je Fall und Rechenart (DECISIONS W1, umgesetzt 23.12.2026): Reihen speichern nur den gemessenen Wind;
# der Fall setzt je Stunde wind = max(wind_gemessen, wind_min) beim Einfrieren der Reihe (speicher.fall_vorbereiten,
# antrieb.reihe_ausschnitt). rechnung.wind_min None = Vorgabe der Rechenart; nur mit Messreihe, der Idealtag bleibt
# unverändert. 0,5 m/s = UTCI-Untergrenze (komfort.py, biometeorology_mod.f90); RANS 2 m/s wie bisher.
MINDESTWIND_VORGABE = {"les": 0.0, "oberflaeche": 0.5, "rans": 2.0}


def mindestwind(wert, modus: str):
    """(Mindestwind m/s, Herkunft): der Rezeptwert, sonst die Vorgabe der Rechenart."""
    if wert is not None:
        return float(wert), "rezept"
    return MINDESTWIND_VORGABE[modus], "vorgabe_rechenart"


def mindestwind_les_pruefen(wert, modus: str) -> None:
    """Neue LES-Fälle rechnen immer mit dem gemessenen Wind (DECISIONS W1, Ergänzung F2 vom 23.12.2026): leer und 0
    zulässig, ein Mindestwind über 0 nicht. Nur beim Anlegen eines Falls (speicher.fall_vorbereiten, Direktaufruf
    fall_bauen.py ohne --rezept); vorhandene Rezepte bleiben ladbar und baubar (F3), daher nicht in rechnung,
    laden, pruefen oder mindestwind."""
    if modus == "les" and wert is not None and float(wert) > 0:
        raise Meldung("msg.case_recipe.wind_min_not_for_les", "LES rechnet mit dem gemessenen Wind; Mindestwind nur bei Oberflächenrechnung und RANS")
RANS_MINUTEN = 15
RECHNUNGSFELDER = {
    "stufe": "buffer_level", "puffer": "buffer_factor", "kontext": "context_m", "hmax": "h_max_m",
    "tag": "date", "von": "start_local_h", "bis": "end_local_h", "utc_versatz": "utc_offset_h",
    "sonne_ab": "sun_elevation_min_deg", "winddamp": "winddamp", "ensemble": "ensemble", "modus": "mode",
    "wasser_temperatur": "water_temperature_c", "minuten": "les_duration_min", "transpiration": "transpiration_enabled",
    "baeume_weglassen": "skip_incomplete_trees", "wind_min": "wind_min_ms",
    "vorlauf_verfahren": "spinup_air_method",
    "boden_quelle": "soil_source", "boden_tief_c": "soil_deep_temperature_c", "boden_begruendung": "soil_reason",
}
EINGABEN = {"paket", "quelle", "szenario", "antrieb", "antrieb_reihe"}
AUSFUEHRUNG = {"palm_arbeit", "palmrun", "palmrun_optionen", "pmeteo_venv"}
ABSCHNITTE = {"Fallrezept": "case_recipe", "rechnung": "simulation", "eingaben": "inputs",
              "projekt": "project", "ausfuehrung": "execution"}
JSON_EINGABEFELDER = {"szenario": "inputs.scenario", "antrieb": "inputs.forcing",
                      "antrieb_reihe": "inputs.forcing_series"}
ZUORDNUNGSFELDER = {"standort_id": "annotations.site_id", "szenario_name": "annotations.scenario_name"}
FALLKENNUNG_MAX = 80
# Ausschließlich Dateien, die standort.lade_paket benutzt; Abwesenheit optionaler Dateien gehört zum Stand.
PAKET_DATEIEN = ("paket.json", "gebaeude_hoehe_m.tif", "boden_code.tif", "herkunft.tif", "gelaende_m.tif",
                 "veg_typ.tif", "veg_hoehe_m.tif", "gebaeude_typ.tif", "gruen_eg.tif", "gruen_og.tif",
                 "gruen_dach.tif", "gruen_dach_art.tif", "wand_code.tif", "dach_code.tif", "veg_lad.tif",
                 "veg_lai.tif", "materialien.json", "pflanzen.json", "baeume.gpkg")
FELDER = {"version", "fall", "jobs", "projekt", "eingaben", "rechnung", "ausgabe", "ausfuehrung",
          "laufkennzeichnung", "notizen", "pruefsummen"}


def _felder(d, soll, name):
    if not isinstance(d, dict) or set(d) != set(soll):
        felder = sorted(soll)
        raise Meldung("msg.case_recipe.fields_incomplete", f"{name}: Felder müssen vollständig {felder} sein",
                      section=ABSCHNITTE[name], expected_fields=felder)


def rechnung(werte):
    """Entwürfe vervollständigen; gespeicherte Rezepte müssen bereits vollständig sein."""
    if not isinstance(werte, dict):
        raise Meldung("msg.common.object_required", "Unbekannte Rechenparameter im Fallrezept", field="simulation")
    unbekannt = set(werte) - VORGABEN.keys() - {"palm"}
    if unbekannt:
        raise Meldung("msg.case_recipe.simulation_unknown_fields", "Unbekannte Rechenparameter im Fallrezept",
                      fields=sorted(str(field) for field in unbekannt))
    r = {**VORGABEN, **werte}
    for k, v in r.items():
        if k == "palm":
            continue
        feld = f"simulation.{RECHNUNGSFELDER[k]}"
        if k in ("winddamp", "transpiration", "baeume_weglassen"):
            if type(v) is not bool:
                raise Meldung("msg.common.boolean_required", f"{k}: wahr oder falsch erforderlich", field=feld)
        elif k in ("stufe", "von", "bis", "utc_versatz", "ensemble"):
            if type(v) is not int:
                raise Meldung("msg.common.integer_required", f"{k}: ganze Zahl erforderlich", field=feld)
        elif k not in ("tag", "modus", "vorlauf_verfahren", "boden_quelle", "boden_begruendung") and v is not None:
            if type(v) not in (int, float) or not math.isfinite(v):
                raise Meldung("msg.common.finite_number_required", f"{k}: endliche Zahl erforderlich", field=feld)
    try:
        if not isinstance(r["tag"], str) or len(r["tag"]) != 10:
            raise ValueError()
        date.fromisoformat(r["tag"])
    except (TypeError, ValueError):
        raise Meldung("msg.common.date_required", "tag: gültiges Datum JJJJ-MM-TT erforderlich", field="simulation.date") from None
    if r["vorlauf_verfahren"] is not None and r["vorlauf_verfahren"] not in VORLAUF_VERFAHREN:
        raise Meldung("msg.case_recipe.spinup_air_method_invalid", "Vorlaufverfahren unbekannt",
                      method=str(r["vorlauf_verfahren"]), allowed=", ".join(VORLAUF_VERFAHREN))
    if r["boden_quelle"] is not None and r["boden_quelle"] not in BODEN_QUELLEN:
        raise Meldung("msg.case_recipe.soil_source_invalid", "Bodenquelle unbekannt",
                      source=str(r["boden_quelle"]), allowed=", ".join(BODEN_QUELLEN))
    if r["boden_quelle"] == "handwert":
        if r["boden_tief_c"] is None:
            raise Meldung("msg.case_recipe.soil_deep_value_required", "Handwert: tiefste Bodentemperatur fehlt",
                          field="simulation.soil_deep_temperature_c")
        if not isinstance(r["boden_begruendung"], str) or not r["boden_begruendung"].strip():
            raise Meldung("msg.case_recipe.soil_reason_required", "Handwert: Begründung fehlt",
                          field="simulation.soil_reason")
    elif r["boden_tief_c"] is not None or r["boden_begruendung"] is not None:
        raise Meldung("msg.case_recipe.soil_hand_value_without_source",
                      "Tiefste Bodentemperatur und Begründung nur mit Bodenquelle „handwert“")
    if r["modus"] not in ("les", "oberflaeche", "rans") or r["stufe"] not in (1, 2, 3):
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
    if r["modus"] == "rans" and r["minuten"] is None:
        r["minuten"] = RANS_MINUTEN
    max_minuten = (r["bis"] - r["von"]) * 60
    if r["minuten"] is not None and not 0 < r["minuten"] <= max_minuten:
        raise Meldung("msg.case_recipe.les_minutes_invalid", "minuten: größer null und höchstens das gewählte Zeitfenster",
                      max_duration_min=max_minuten)
    if r["modus"] == "oberflaeche" and (r["ensemble"] or r["minuten"] is not None):
        raise Meldung("msg.case_recipe.ensemble_requires_les", "Ensemble und verkürzte LES nur im LES-Modus")
    if r["modus"] == "rans" and r["ensemble"]:
        raise Meldung("msg.case_recipe.ensemble_les_only", "Zufällige Anfangsstörungen sind der LES vorbehalten")
    if "palm" in r:
        r["palm"] = palm_parameter.pruefen(r["palm"], r["modus"])
        if r["palm"] and (r["sonne_ab"] is None or r["modus"] == "oberflaeche"):
            dauer = r["minuten"] * 60 if r["minuten"] is not None else (r["bis"] - r["von"]) * 3600
            palm_parameter.ausgabe(r["palm"], r["modus"], dauer)
    return r


def _pfad(p, basis):
    if not isinstance(p, str) or not p.strip():
        raise Meldung("msg.common.path_required", "Nichtleerer Dateipfad erforderlich")
    p = Path(p).expanduser()
    return str((p if p.is_absolute() else basis / p).resolve())


def pruefen(d, *, basis=None):
    """Nur Struktur/Parameter prüfen; keine Eingaben öffnen oder Dateien schreiben."""
    d = json.loads(json.dumps(d, allow_nan=False))
    _felder(d, FELDER, "Fallrezept")
    if type(d["version"]) is not int or d["version"] not in (1, 2):
        raise Meldung("msg.case_recipe.version_unsupported", "Nicht unterstützte Fallrezeptversion",
                      version=d["version"])
    if not isinstance(d["fall"], str) or not re.fullmatch(rf"[A-Za-z0-9_]{{1,{FALLKENNUNG_MAX}}}", d["fall"]):
        raise Meldung("msg.case_recipe.case_id_invalid",
                      f"Fallkennung: 1–{FALLKENNUNG_MAX} Buchstaben, Ziffern oder Unterstriche",
                      max_length=FALLKENNUNG_MAX)
    soll = VORGABEN.keys() | ({"palm"} if d["version"] == 2 else set())
    if isinstance(d["rechnung"], dict) and set(d["rechnung"]) <= soll and soll - set(d["rechnung"]) <= NACHGETRAGEN:
        soll = set(d["rechnung"])                        # Rezept vor einem Nachtrag: Vorgabe ergänzt rechnung()
    _felder(d["rechnung"], soll, "rechnung")
    d["rechnung"] = rechnung(d["rechnung"])
    _felder(d["eingaben"], EINGABEN, "eingaben")
    e = d["eingaben"]
    if bool(e["paket"]) == bool(e["quelle"]) or bool(e["antrieb"]) == bool(e["antrieb_reihe"]):
        raise Meldung("msg.case_recipe.base_and_forcing_required", "Genau eine Basis und genau ein Wetterantrieb erforderlich")
    if e["szenario"] and not e["paket"]:
        raise Meldung("msg.case_recipe.scenario_requires_site_package", "Szenario nur mit Standortpaket")
    if not e["paket"] and d["rechnung"].get("palm", {}).get("horizontal_refinement", 1) != 1:
        raise Meldung("msg.case_recipe.palm_parameter_invalid", "Horizontale Verfeinerung benötigt ein Standortpaket",
                      parameter="horizontal_refinement")
    if d["rechnung"]["wind_min"] is not None and not e["antrieb_reihe"]:
        raise Meldung("msg.forcing.wind_min_requires_series", "Mindestwind nur mit Messreihe")
    _felder(d["projekt"], {"kennung", "domain", "szenario"}, "projekt")
    if any(not isinstance(v, str) or not v for v in d["projekt"].values()):
        raise Meldung("msg.case_recipe.project_ids_missing", "Projekt-/Domain-/Szenariokennung fehlt")
    d["laufkennzeichnung"] = kennzeichnung_lesen(d["laufkennzeichnung"])
    if d["laufkennzeichnung"]["domain"] != d["projekt"]["domain"]:
        raise Meldung("msg.case_recipe.domain_conflicts_run_label", "Domain widerspricht der Laufkennzeichnung")
    if d["ausgabe"] != {"profil": "standard-v1"}:
        ausgabe = d["ausgabe"]
        raise Meldung("msg.case_recipe.output_profile_unknown", "Unbekanntes Ausgabeprofil",
                      output_profile=ausgabe.get("profil") if isinstance(ausgabe, dict) else None)
    if not isinstance(d["notizen"], dict) or any(not re.fullmatch(r"[a-z_][a-z0-9_]{0,40}", k)
            or not isinstance(v, str) for k, v in d["notizen"].items()):
        raise Meldung("msg.case_recipe.notes_invalid", "Notizen: Textwerte mit gültigen Schlüsseln erforderlich")
    for k, v in (("standort_id", d["projekt"]["kennung"]), ("szenario_name", d["projekt"]["szenario"])):
        if k in d["notizen"] and d["notizen"][k] != v:
            raise Meldung("msg.case_recipe.conflicts_project_assignment", f"{k} widerspricht der Projektzuordnung",
                          field=ZUORDNUNGSFELDER[k])
    basis = Path.cwd() if basis is None else Path(basis)
    d["jobs"] = _pfad(d["jobs"], basis)
    for k, p in e.items():
        if p is not None:
            e[k] = _pfad(p, basis)
    if d["ausfuehrung"] is not None:
        _felder(d["ausfuehrung"], AUSFUEHRUNG, "ausfuehrung")
        if any(not isinstance(v, str) or not v for v in d["ausfuehrung"].values()):
            raise Meldung("msg.case_recipe.execution_incomplete", "Ausführungsangaben müssen vollständig sein")
        for k in ("palm_arbeit", "pmeteo_venv"):
            d["ausfuehrung"][k] = _pfad(d["ausfuehrung"][k], basis)
    if not isinstance(d["pruefsummen"], dict) or any(v is not None and
            (not isinstance(v, str) or not re.fullmatch(r"[0-9a-f]{64}", v)) for v in d["pruefsummen"].values()):
        raise Meldung("msg.case_recipe.input_checksums_invalid", "Ungültige Eingabeprüfsummen")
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
        from .kronenvolumen import RASTER
        paket = Path(e["paket"])
        pfade += [paket / name for name in PAKET_DATEIEN]
        pfade += [paket / name for name in RASTER.values() if (paket / name).is_file()]
    return {str(p): sha256(p) if p.is_file() else None for p in pfade}


def _fallmitte(e) -> tuple[float, float]:
    """Breite und Länge der Gebietsmitte wie im Fallbau: Paket-Georeferenz, sonst origin_lat/lon des Static-Treibers."""
    if e["paket"]:
        from .standort import lage_aus_paket
        lage = lage_aus_paket(e["paket"])
        return lage["breite"], lage["laenge"]
    from netCDF4 import Dataset
    with Dataset(e["quelle"]) as src:
        return float(getattr(src, "origin_lat", 50.94)), float(getattr(src, "origin_lon", 6.96))


def _bodenquellen(d) -> dict:
    """Jahresdaten des Bodenstarts (HOSTRADA-Monate, für den Boden gelesene TRY- oder Messreihe) mit SHA-256, als Teil
    der geprüften Eingaben (Projektleiter 22.12.2026, B6). Monate und Zelle wie im Fallbau: Vorlaufbeginn =
    Rechenbeginn (antrieb.rechenbeginn) − Vorlaufdauer, Zelle aus der Paket-Georeferenz."""
    from datetime import datetime, timedelta
    r, e = d["rechnung"], d["eingaben"]
    quelle = r.get("boden_quelle")
    if quelle in (None, "handwert") or not e.get("antrieb_reihe") or not Path(e["antrieb_reihe"]).is_file():
        return {}
    if e["paket"] and not (Path(e["paket"]) / "gebaeude_hoehe_m.tif").is_file():
        return {}           # ohne Georaster keine Lage und Zelle; der Fallbau bricht dann selbst ab (lage_aus_paket)
    from . import ablage, boden
    from .antrieb import rechenbeginn
    lage = _fallmitte(e) if r["sonne_ab"] is not None else (None, None)
    zelle = None
    if e["paket"]:
        from .standort import lage_aus_paket
        zelle = lage_aus_paket(e["paket"])["zelle_3034"]
    beginn = rechenbeginn(datetime.fromisoformat(r["tag"]), r["modus"], r["von"], r["bis"], r["sonne_ab"],
                          r["utc_versatz"], *lage)[4]
    vorlauf_beginn = beginn - timedelta(hours=(r.get("palm") or {}).get("surface_spinup_h", 24))
    dateien = boden.jahresdateien(quelle, e["antrieb_reihe"], ablage.wurzel(), zelle, vorlauf_beginn)
    return {str(Path(p).resolve()): sha256(p) if Path(p).is_file() else None for p in dateien}


def _fehlende_eingabe() -> Meldung:
    return Meldung("msg.case_recipe.input_file_missing", "Erforderliche Eingabedatei fehlt")


def eingabedatei_lesen(pfad: str | Path) -> bytes:
    """Rezept-Eingabedatei lesen und fehlende Quellen einheitlich melden."""
    try:
        return Path(pfad).read_bytes()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        raise _fehlende_eingabe() from None


def eingabe_json_lesen(pfad: str | Path, eingabe: str) -> tuple[bytes, dict]:
    """JSON-Eingabe lesen und ihre Originalbytes zum Einfrieren zurückgeben."""
    roh = eingabedatei_lesen(pfad)
    try:
        inhalt = json.loads(roh.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        inhalt = None
    if eingabe == "szenario" and (not isinstance(inhalt, dict) or not isinstance(inhalt.get("massnahmen", []), list)):
        raise Meldung("msg.case_recipe.scenario_invalid", "Ungültiges Szenario")
    if not isinstance(inhalt, dict):
        raise Meldung("msg.common.object_required", f"{eingabe}: JSON-Objekt erforderlich",
                      field=JSON_EINGABEFELDER[eingabe])
    return roh, inhalt


def eingaben_pruefen(d):
    e = d["eingaben"]
    erforderlich = [Path(p) for k, p in e.items() if p and k != "paket"]
    if e["paket"]:
        erforderlich.append(Path(e["paket"]) / "paket.json")
    if any(not p.is_file() for p in erforderlich):
        raise _fehlende_eingabe()
    ist = _quellen(e) | _bodenquellen(d)
    if ist != d["pruefsummen"]:
        anders = sorted(k for k in set(ist) | set(d["pruefsummen"]) if ist.get(k) != d["pruefsummen"].get(k)
                        or (k in ist) != (k in d["pruefsummen"]))
        dateinamen = [Path(p).name for p in anders]
        raise Meldung("msg.case_recipe.inputs_changed",
                      "Eingaben seit Rezeptvorbereitung verändert: " + ", ".join(dateinamen), inputs=dateinamen)


def _json_bytes(d):
    return (json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode()


def _neu(p, inhalt):
    """Vorhandene Eingaben niemals mit abweichendem Inhalt überschreiben."""
    if p.exists():
        if p.read_bytes() != inhalt:
            raise Meldung("msg.case_recipe.frozen_file_differs",
                          f"Bereits eingefrorene Datei unterscheidet sich: {p.name}",
                          file_name=p.name, nur_protokoll={"path": str(p)})
    else:
        with p.open("xb") as f:
            f.write(inhalt)


def _wetter(d):
    from .antrieb import ANTRIEB_FELDER, SimpleForcing
    werte = d.get("werte", d)
    if not isinstance(werte, dict):
        raise Meldung("msg.common.object_required", "Unbekannte Felder im idealen Wetter", field="forcing.ideal_day")
    unbekannt = set(werte) - set(ANTRIEB_FELDER) - {"wasser_t"}
    if unbekannt:
        raise Meldung("msg.forcing.ideal_day_unknown_fields", "Unbekannte Felder im idealen Wetter",
                      fields=sorted(str(feld) for feld in unbekannt))
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in werte.values()):
        raise Meldung("msg.forcing.values_not_finite", "Wetterparameter müssen endliche Zahlen sein")
    vorgaben = SimpleForcing()
    voll = {k: getattr(vorgaben, k) for k in ANTRIEB_FELDER}
    voll.update(werte)
    return {**d, "werte": voll} if "werte" in d else voll


def cli_werte(a):
    werte = {k: getattr(a, k) for k in VORGABEN if hasattr(a, k)}
    werte.update(winddamp=not a.ohne_winddamp, transpiration=not a.ohne_transpiration,
                 baeume_weglassen=a.unvollstaendige_baeume_weglassen)
    if getattr(a, "palm_parameter", None) is not None:
        werte["palm"] = a.palm_parameter
    return rechnung(werte)


def vorbereiten(*, fall, jobs, eingaben, werte, notizen=None, kennzeichnung=None, projekt=None, ausfuehrung=None,
                antrieb_reihe_inhalt=None):
    """Entwurf vervollständigen und Eingabe-JSONs vor dem Modellbau einfrieren.

    antrieb_reihe_inhalt: schon aufbereitetes Reihenprotokoll (Direktaufruf von fall_bauen.py mit angewandtem
    Mindestwind, DECISIONS W1/F1); eingefroren wird dann dieser Inhalt statt der Bytes der Quelldatei."""
    r = rechnung(werte)
    e = {k: _pfad(str(eingaben[k]), Path.cwd()) if eingaben.get(k) is not None else None for k in EINGABEN}
    if bool(e["paket"]) == bool(e["quelle"]) or (e["antrieb"] and e["antrieb_reihe"]):
        raise Meldung("msg.case_recipe.base_and_forcing_required", "Eindeutige Basis und Wetterantrieb erforderlich")
    if r["boden_quelle"] is not None and not e["antrieb_reihe"]:      # Idealtag: Potsdam automatisch (S0-5, 22.12.2026)
        raise Meldung("msg.case_build.soil_source_ideal_day", "Beim Idealtag keine Bodenquelle wählen")
    if r["boden_quelle"] is None and e["antrieb_reihe"]:              # keine Vorgabe im Fallbau (22.12.2026)
        raise Meldung("msg.case_build.soil_source_required", "Bodenquelle fehlt (Messreihe als Wetter)")
    notizen = dict(notizen or {})
    sz_roh, sz = eingabe_json_lesen(e["szenario"], "szenario") if e["szenario"] else (b"", {})
    domain = (kennzeichnung or {}).get("domain") or notizen.get("standort_id") or (Path(e["paket"]).name if e["paket"] else "legacy_static")
    projekt = projekt or dict(kennung=notizen.get("standort_id", domain), domain=domain,
                              szenario=notizen.get("szenario_name", sz.get("name", "ist")))
    kennzeichnung = kennzeichnung or kennzeichnen(domain, szenario=projekt["szenario"], ensemble=r["ensemble"],
                                                 typen=[m["typ"] for m in sz.get("massnahmen", [])])
    kopien = {}
    job = Path(jobs).expanduser().resolve() / fall
    for k in ("szenario", "antrieb", "antrieb_reihe"):
        if e[k]:
            roh, inhalt = (sz_roh, sz) if k == "szenario" else eingabe_json_lesen(e[k], k)
            ziel = job / f"{fall}_{k}.json"
            # Schon eingefrorene Dateien bytegenau erhalten (auch ihre Formatierung).
            if k == "antrieb":
                normal = _wetter(inhalt)
                if normal != inhalt:
                    roh = _json_bytes(normal)
            if k == "antrieb_reihe" and antrieb_reihe_inhalt is not None:
                roh = _json_bytes(antrieb_reihe_inhalt)
            kopien[ziel] = roh
            e[k] = str(ziel)
    if not e["antrieb"] and not e["antrieb_reihe"]:
        ziel = job / f"{fall}_antrieb.json"
        kopien[ziel] = _json_bytes(_wetter({}))
        e["antrieb"] = str(ziel)
    d = dict(version=2 if "palm" in r else 1, fall=fall, jobs=str(Path(jobs).expanduser().resolve()), projekt=projekt,
             eingaben=e, rechnung=r, ausgabe={"profil": "standard-v1"}, ausfuehrung=ausfuehrung,
             laufkennzeichnung=kennzeichnung, notizen=notizen, pruefsummen={})
    d = pruefen(d)
    # Vor Schreibzugriffen auch die Basis auf Lesbarkeit prüfen.
    if not Path(e["paket"] if e["paket"] else e["quelle"]).exists():
        raise Meldung("msg.case_recipe.base_missing", "Basis des Fallrezepts fehlt")
    for ziel, inhalt in kopien.items():
        if ziel.exists() and ziel.read_bytes() != inhalt:
            raise Meldung("msg.case_recipe.frozen_file_differs",
                          f"Eingefrorene Eingabe unterscheidet sich: {ziel.name}",
                          file_name=ziel.name, nur_protokoll={"path": str(ziel)})
    job.mkdir(parents=True, exist_ok=True)
    for ziel, inhalt in kopien.items():
        _neu(ziel, inhalt)
    d["pruefsummen"] = _quellen(e) | _bodenquellen(d)    # mit den Jahresdaten des Bodenstarts (B6)
    return d


def speichern(d):
    d = pruefen(d)
    eingaben_pruefen(d)
    job = Path(d["jobs"]) / d["fall"]
    job.mkdir(parents=True, exist_ok=True)
    p = job / f"{d['fall']}_rezept.json"
    if p.exists():
        if laden(p, quellen_pruefen=False) != d:
            raise Meldung("msg.case_recipe.frozen_recipe_differs",
                          f"Bereits eingefrorenes Fallrezept unterscheidet sich: {p.name}",
                          file_name=p.name, nur_protokoll={"path": str(p)})
    else:
        _neu(p, _json_bytes(d))
    return p


def _unlesbares_rezept(pfad: Path, fehler: Exception) -> Meldung:
    return Meldung("msg.case_recipe.recipe_file_unreadable", f"Fallrezeptdatei {pfad.name} enthält ungültiges JSON",
                  file_name=pfad.name, nur_protokoll={"diagnostic_detail": str(fehler)})


def rezept_json_lesen(pfad: Path, *, erwartet: str | None = None):
    try:
        roh = pfad.read_bytes()
    except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
        raise Meldung("msg.case_recipe.recipe_file_missing", f"Fallrezeptdatei {pfad.name} fehlt",
                      file_name=pfad.name) from None
    if erwartet is not None and hashlib.sha256(roh).hexdigest() != erwartet:
        raise Meldung("msg.case_recipe.changed_since_preparation",
                      "Fallrezept seit Vorbereitung verändert; neue Vorbereitung erforderlich")
    try:
        return json.loads(roh.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise _unlesbares_rezept(pfad, e) from e


def laden(pfad, *, erwartet=None, quellen_pruefen=True):
    p = Path(pfad).expanduser().absolute()
    roh = rezept_json_lesen(p, erwartet=erwartet)
    try:
        d = pruefen(roh, basis=p.resolve().parent)
    except Meldung:
        raise
    except ValueError as e:
        # Nicht endliche JSON-Werte sind im gespeicherten Rezept unzulässig.
        raise _unlesbares_rezept(p, e) from e
    if quellen_pruefen:
        eingaben_pruefen(d)
    return d


def argumente(d):
    """Explizites Rezept an den vorhandenen Fallbauer übergeben, ohne neue Defaults."""
    r, e = d["rechnung"], d["eingaben"]
    return SimpleNamespace(palm=r.get("palm", {}),
                           **{k: v for k, v in r.items() if k not in ("winddamp", "transpiration", "baeume_weglassen", "palm")},
                           **e, fall=d["fall"], jobs=d["jobs"], ohne_winddamp=not r["winddamp"],
                           ohne_transpiration=not r["transpiration"],
                           unvollstaendige_baeume_weglassen=r["baeume_weglassen"])
