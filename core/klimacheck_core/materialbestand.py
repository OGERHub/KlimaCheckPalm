"""Materialdatenbank: einzige Quelle der Materialwerte (ADR 0006, Entscheidung 9).

``materialdatenbank.json`` neben diesem Modul enthält mit Beleg die PALM-Tabellen (``palm:*``, aus dem PALM-Quelltext
mit Zeilenangabe), die belegten Projektmaterialien als flache Einträge (``material:``, ``aufbau:``, ``boden:``,
``pflanze_1d:``), Baumwerte (``pflanze:*``), SOLWEIG-, Katalog- und Legacy-Einträge. Der Code liest Materialwerte
von hier (``wert``, ``palm_tabelle``) und verdrahtet keine; ``scripts/materialdatenbank_extrahieren.py`` ist das
Werkzeug für bewusste Aktualisierungen.

ENVI-met-Datenbankwerte gehören nicht dazu (Entscheidung 07.12.2026: der frühere lokale ENVI-met-Teil ist entfernt);
ENVI-met-Kennungen stehen nur als Zuordnung (``zuordnungen.envimet_klasse``/``envimet_id``). ``ohne_envimet`` hält
beim Aufbereiten Rohwerte und Ableitungen aus einer ENVI-met-Datenbank heraus.

Vorrang bei der Parametrisierung: PALM vor Literatur-Projektwerten vor anderen Modellfamilien (``VORRANG``).
"""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

from .meldungen import Meldung

OFFEN = Path(__file__).with_name("materialdatenbank.json")
VORRANG = ("palm", "material", "aufbau", "boden", "pflanze_1d", "klimacheck", "pflanze", "solweig", "legacy", "envimet")
LOKALE_REGELN = ("envimet_",)
# Quellen mit ENVI-met-Datenbankinhalt (die Projektlisten selbst sind Projektdateien und bleiben neutral)
ENVI_QUELLEN = re.compile(r"\.edb$|envi_materials\.py$|plant_library/catalog\.json$|material_library/catalog\.json$")


def _alle_belege(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("belege", "belege_material", "belege_dicke", "weitere_belege") and isinstance(v, list):
                for ev in v:
                    if isinstance(ev, dict):
                        yield ev
            yield from _alle_belege(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _alle_belege(v)


def ist_envimet(ident: str, rec: dict) -> bool:
    """ENVI-met-Rohdaten oder daraus abgeleitet; gehört nicht in die Materialdatenbank."""
    if ident.startswith("envimet:"):
        return True
    for ev in _alle_belege(rec):
        if str(ev.get("originalquelle", "")).startswith("ENVI-met") or ENVI_QUELLEN.search(str(ev.get("quelle", ""))):
            return True
    for lg in rec.get("schichten", []) or []:
        if str(lg.get("material_ref") or "").startswith("envimet:"):
            return True
    return any(str(v).startswith("envimet:") for v in (rec.get("referenzen") or {}).values())


def _quellen_in(obj) -> set[str]:
    return {str(ev["quelle"]) for ev in _alle_belege(obj) if ev.get("quelle")}


def ohne_envimet(daten: dict) -> dict:
    """Bestand ohne ENVI-met-Rohwerte und daraus Abgeleitetes; prüft, dass jeder Beleg eine Quelle hat."""
    offen = {k: copy.deepcopy(v) for k, v in daten.items() if k not in ("eintraege", "quellen", "regeln", "abdeckung", "aufbereitung")}
    e_off = {k: v for k, v in daten["eintraege"].items() if not ist_envimet(k, v)}
    r_off = {k: v for k, v in daten["regeln"].items() if not k.startswith(LOKALE_REGELN)}
    q_off = _quellen_in(e_off) | _quellen_in(r_off) | _quellen_in(daten.get("befunde", []))
    offen.update(teil="offen", eintraege=dict(sorted(e_off.items())), regeln=r_off,
                 quellen={k: v for k, v in daten["quellen"].items() if k in q_off})
    offen["abdeckung"] = [c for c in daten["abdeckung"] if not c["komponente"].startswith("ENVI-met")]
    auf = copy.deepcopy(daten.get("aufbereitung", {}))
    korr = auf.pop("einheitenkorrekturen", [])
    offen["aufbereitung"] = dict(auf, einheitenkorrekturen=[c for c in korr if c["id"] in e_off])
    fehlend = sorted(q_off - set(offen["quellen"]))
    if fehlend:
        raise ValueError(f"Open subset: evidence without a source {fehlend[:5]}")
    if any(ENVI_QUELLEN.search(k) for k in offen["quellen"]):
        raise ValueError("Open subset uses values from an ENVI-met database")
    rest = sorted(set(re.findall(r'"(envimet:[A-Z0-9]+:[^"]+)"', json.dumps(offen, ensure_ascii=False))))
    if rest:
        raise ValueError(f"Open subset references ENVI-met records: {rest[:5]}")
    return offen


def _kanonisch(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


@lru_cache(maxsize=4)
def _gelesen(pfad: str) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def laden(pfad: Path | None = None) -> dict:
    """Die Materialdatenbank (Kopie; der gelesene Stand wird je Datei einmal geparst)."""
    return copy.deepcopy(_gelesen(str(pfad or OFFEN)))


def eintraege(pfad: Path | None = None) -> dict:
    """Einträge ohne Kopie, nur lesen."""
    return _gelesen(str(pfad or OFFEN))["eintraege"]


def wert(ident: str, eigenschaft: str, pfad: Path | None = None) -> float:
    """Zahlenwert einer Eigenschaft; fehlt Eintrag oder Eigenschaft, Meldung statt stiller Vorgabe."""
    try:
        return eintraege(pfad)[ident]["eigenschaften"][eigenschaft]["wert"]
    except KeyError:
        raise Meldung("msg.case_build.material_value_missing",
                      f"Materialdatenbank: {ident} ohne {eigenschaft}", id=ident, property=eigenschaft) from None


def quellwert(ident: str, parameter: str, pfad: Path | None = None) -> float:
    """Originalparameter eines Eintrags (quellparameter, z. B. building_pars[1] eines PALM-Gebäudetyps)."""
    try:
        return eintraege(pfad)[ident]["quellparameter"][parameter]["wert"]
    except KeyError:
        raise Meldung("msg.case_build.material_value_missing",
                      f"Materialdatenbank: {ident} ohne {parameter}", id=ident, property=parameter) from None


def palm_tabelle(tabelle: str, eigenschaft: str, pfad: Path | None = None, *, quelle: bool = False) -> dict[int, float]:
    """Spalte einer PALM-Typtabelle als {Typ: Wert}, z. B. ("albedo_pars", "albedo") oder mit quelle=True
    ("gebaeudetyp", "building_pars[1]")."""
    vorsilbe = f"palm:{tabelle}:"
    lies = quellwert if quelle else wert
    return {int(k[len(vorsilbe):]): lies(k, eigenschaft, pfad)
            for k in sorted(eintraege(pfad), key=lambda k: (len(k), k)) if k.startswith(vorsilbe)}


def regel(name: str, pfad: Path | None = None) -> dict:
    return _gelesen(str(pfad or OFFEN))["regeln"][name]


def vorrang(ident: str) -> int:
    """Kleiner = höherer Vorrang bei konkurrierenden Definitionen (PALM zuerst)."""
    fam = ident.split(":")[0]
    return VORRANG.index(fam) if fam in VORRANG else len(VORRANG)


# Bodenformel von PALM (land_surface_model_mod.f90, Bodenschichten): Wärmeleitung und -speicher je Feuchte
BODEN_FORMEL = ("rho_c = rho_c_soil*(1-m_sat) + rho_c_water*m; lambda_sat = lambda_h_sm**(1-m_sat) * lambda_h_water**m; "
                "ke = 1 + log10(max(0.1, m/m_sat)); lambda = ke*(lambda_sat-lambda_h_dry) + lambda_h_dry "
                "(land_surface_model_mod.f90, Bodenschichten)")


def oberflaechen(katalog: dict, pfad: Path | None = None) -> dict:
    """Werte der Katalogoberflächen für Erklärungen in Oberfläche, Laufmappe und Hilfe, aus der Materialdatenbank
    (früher web/klimacheck_web/materialien_palm.json aus scripts/palm_materialwerte.py).

    Je Material: Albedo, Emissivität, z0; bei Belägen Wärmeleitung und -speicher der obersten Schicht und der
    Schichtaufbau; bei Vegetation LAI, Bedeckung, kleinster Bestandeswiderstand, Wärmeleitung der Decke und die
    Bodenart; bei Wasser Albedo und Emissivität. Eigene Katalogwerte (palm_pars) gehen den PALM-Vorgaben vor."""
    e = eintraege(pfad)
    ev = lambda ident: {k: v["wert"] for k, v in e[ident]["eigenschaften"].items()}
    albedo = lambda typ: wert(f"palm:albedo_pars:{int(typ)}", "albedo", pfad)
    aus = {}
    for m in katalog["materialien"].values():
        p, eigen = m["palm"], m.get("palm_pars") or {}
        if "pavement_type" in p:
            t = p["pavement_type"]; r = ev(f"palm:pavement_pars:{t}")
            lagen = []
            for lg in e[f"palm:belagaufbau:{t}"]["schichten"]:
                if not lg.get("material_ref"):
                    break
                s = ev(lg["material_ref"])
                lagen.append({"bis_m": round(lg["oben_m"] + lg["dicke_m"], 6), "waermeleitung_w_mk": s["waermeleitfaehigkeit"],
                              "waermespeicher_mj_m3k": round(s["volumetrische_waermekapazitaet"] / 1e6, 2)})
            w = {"art": "belag", "albedo": albedo(r["albedo_typ"]), "emissivitaet": r["emissivitaet"], "z0_m": r["z0m"],
                 "waermeleitung_w_mk": lagen[0]["waermeleitung_w_mk"], "waermespeicher_mj_m3k": lagen[0]["waermespeicher_mj_m3k"],
                 "schichten": lagen}
        elif "vegetation_type" in p:
            t = p["vegetation_type"]; r = ev(f"palm:vegetation_pars:{t}")
            at = int(eigen.get("vegetation_pars", {}).get("10", r["albedo_typ"]))
            w = {"art": "boden" if t == 1 else "vegetation", "albedo": albedo(at), "emissivitaet": r["emissivitaet"],
                 "albedo_eigen": at != int(r["albedo_typ"]), "z0_m": r["z0m"], "lai": r["lai"], "bedeckung": r["bedeckungsgrad"],
                 "r_c_min_s_m": r["minimaler_bestandeswiderstand"], "waermeleitung_decke_w_m2k": r["waermeleitwert_decke_stabil"]}
            st = p.get("soil_type", 2); b = ev(f"palm:soil_pars:{st}")
            w["boden"] = {"soil_type": st, "porenraum": b["wassergehalt_gesaettigt"], "feldkapazitaet": b["feldkapazitaet"],
                          "welkepunkt": b["welkepunkt"], "restwasser": b["restwasser"]}
        else:
            r = ev(f"palm:water_pars:{p['water_type']}")
            w = {"art": "wasser", "albedo": albedo(r["albedo_typ"]), "emissivitaet": r["emissivitaet"], "z0_m": r["z0m"]}
        if eigen.get("albedo_pars", {}).get("0") is not None:
            w["albedo"] = float(eigen["albedo_pars"]["0"])
            w["albedo_eigen"] = True
        if m.get("hinweis"):
            w["hinweis"] = m["hinweis"]
        aus[m["name"]] = dict(w, palm_name=m["palm_name"])
    k = e["palm:konstanten:land_surface_model_mod"]["quellparameter"]
    konst = {n: k[n]["wert"] for n in ("lambda_h_dry", "lambda_h_sm", "lambda_h_water", "rho_c_soil", "rho_c_water")}
    q = _gelesen(str(pfad or OFFEN))["quellen"]
    version = q["palm:packages/palm/model/src/land_surface_model_mod.f90"].get("version")
    return {"quelle": f"PALM {version}, Tabellen aus land_surface_model_mod.f90 und radiation_model_mod.f90 (albedo_pars, "
                      f"breitbandig) über die Materialdatenbank (palm:*, mit Zeilenbelegen); Belag: oberste Schicht 0–1 cm",
            "boden_konstanten": konst, "boden_formel": BODEN_FORMEL, "materialien": aus}
