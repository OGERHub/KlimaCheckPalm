"""Rein lesende Gesamtübersicht: keine Statusmarken, Logs oder Prozesse verändern."""
from __future__ import annotations

import json
import os
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from klimacheck_core.meldungen import Meldung

from klimacheck_core import pufferangabe, reihe_tags

from . import sprachmodul

OFFEN = {"laeuft", "wartet", "vorbereitung", "geplant", "vorbereitet"}
MODELLZEIT = re.compile(r"^\s*\d+\s+(?:\d+\s+)?(-?)(\d+):(\d+):(\d+(?:\.\d+)?)\s")


def modellsekunden(zeilen):
    for zeile in reversed(zeilen):
        m = MODELLZEIT.match(zeile)
        if m:
            vz, h, minuten, s = m.groups()
            return (int(h) * 3600 + int(minuten) * 60 + float(s)) * (-1 if vz else 1)
    return None


def _fortschritt(arbeitsdateien, fallmeta):
    """Momentaufnahme aus den Verzeichnissen lebender PALM-Prozesse."""
    if len(arbeitsdateien) != 1:
        return None
    for datei in sorted(arbeitsdateien):
        try:
            with datei.open("rb") as f:
                stat = os.fstat(f.fileno())
                offset = max(0, stat.st_size - 65536)
                f.seek(offset)
                zeilen = f.read(65536).decode(errors="replace").splitlines()
            t = modellsekunden(zeilen[bool(offset):])
        except OSError:
            continue
        if t is None:
            continue
        modus, fenster = fallmeta.get("modus"), fallmeta.get("les_ortszeit")
        vorlauf = t < 0 or modus == "oberflaeche"
        anteil = None
        if vorlauf and (modus == "oberflaeche" or (modus in ("les", "rans") and fallmeta.get("fallrezept"))):
            vorlauf_s = fallmeta.get("oberflaechenvorlauf_s", 86400)
            if isinstance(vorlauf_s, (int, float)) and vorlauf_s > 0:
                anteil = (vorlauf_s + t) / vorlauf_s
        elif not vorlauf and modus in ("les", "rans"):
            minuten = fallmeta.get("les_minuten")
            if isinstance(minuten, (float, int)) and minuten > 0:
                ende = minuten * 60
            elif (isinstance(fenster, list) and len(fenster) == 2
                  and all(isinstance(v, (int, float)) for v in fenster)):
                ende = (fenster[1] - fenster[0]) * 3600
            else:
                ende = 0
            if ende > 0:
                anteil = t / ende
        nullzeit = fallmeta.get("zeit_null_ortszeit")
        if not isinstance(nullzeit, (int, float)) and isinstance(fenster, list) and len(fenster) == 2:
            nullzeit = fenster[1 if modus == "oberflaeche" else 0]
        return {"phase": "Vorlauf" if vorlauf else modus.upper() if modus in ("les", "rans") else "Rechnung",
                "anteil": None if anteil is None else max(0.0, min(1.0, anteil)),
                "simulierte_zeit_s": t,
                "ortszeit_h": nullzeit + t / 3600 if isinstance(nullzeit, (int, float)) else None,
                "stand_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(timespec="seconds")}
    return None


def lauftitel(projekt, szenario, modus, ensemble=None, titel=None, *, sprache="de"):
    """Anzeigetext für denselben Fall in Pipeline, Simulation und Ergebniswahl."""
    if isinstance(titel, str) and titel.strip():
        return titel.strip()
    def text(key, params=None):
        return sprachmodul.text(f"ui.runs.{key}", params, sprache)

    namen = {"liebig": "Liebigstraße", "opendata_steinmuehle": "OpenData Steinmühle",
             "steinmuehle": "Steinmühle", "legacy_hof": text("synthetic_courtyard")}
    szenarien = {"ist": "baseline", "dc_baeume": "trees", "dc_entsiegelung": "unsealing",
                 "dc_kombi": "trees_and_unsealing", "dc_alle": "combined_variant"}
    standort = namen.get(projekt, projekt) or text("no_project")
    variante = text(szenarien[szenario]) if szenario in szenarien else szenario or text("unknown_scenario")
    verfahren = modus.upper() if modus in ("les", "rans") else text("surface_mode" if modus == "oberflaeche" else "unknown_mode")
    teile = [standort, variante, verfahren]
    if type(ensemble) is int and ensemble > 0:
        teile.append(text("random_sequence", {"number": ensemble}))
    return " · ".join(teile)


def _zeitfenster(d: dict, rezept: dict, einstellungen: dict) -> list | None:
    """Modellstunden in Ortszeit: gebaut aus fall.json (les_ortszeit); vor dem Bau beim Sonnenfenster die Stunden, die
    der Fallbau rechnet (fallrezept.rezept_rechenfenster), nie die eingegebenen von und bis, die dann nicht wirken
    (Teil 4a A1, creu 25.12.2026); ohne bestimmbares Fenster keine Stunden (die Laufliste nennt die Sonnenhöhe)."""
    if d.get("les_ortszeit"):
        return d["les_ortszeit"]
    if einstellungen.get("sonne_ab") is not None:
        if not rezept:
            return None
        from klimacheck_core.fallrezept import rezept_rechenfenster
        f = rezept_rechenfenster(rezept)
        return [f["von"], f["bis"]] if f else None
    return [einstellungen["von"], einstellungen["bis"]] if "von" in einstellungen and "bis" in einstellungen else None


def _objekt(pfad, warnung, item, kind, *, listenschluessel=None):
    try:
        d = json.loads(pfad.read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            raise ValueError("Expected a JSON object")
        if listenschluessel and not isinstance(d.get(listenschluessel, []), list):
            raise ValueError(f"Expected a list in {listenschluessel}")
        return d
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        warnung(item, kind, f"{pfad}: {e}")
        return None


def _palm_jobs(proc, arbeitskataloge):
    aus = {}
    if not proc.exists():
        return aus
    for p in proc.iterdir():
        if not p.name.isdigit():
            continue
        try:
            if (p / "comm").read_text().strip() != "palm":
                continue
            cwd = Path(os.readlink(p / "cwd"))
            if cwd.parent.resolve() in arbeitskataloge:
                fall = cwd.name.rsplit(".", 1)[0]
                gruppe = aus.setdefault(fall, {"pids": [], "dateien": set()})
                gruppe["pids"].append(int(p.name))
                gruppe["dateien"].add(cwd / "RUN_CONTROL")
        except OSError:
            continue
    return aus


def _zweck(fall, d, einstellungen, szenario):
    """Empfehlungen beziehen sich ausdrücklich auf den technischen Referenzvergleich."""
    ensemble = d.get("ensemble", einstellungen.get("ensemble", 0))
    if fall.startswith("kb_"):
        return "Bestehender technischer Prüflauf", "Kein neuer Lauf nötig; vorhandene Ergebnisse behalten."
    if ensemble:
        return (f"LES-Streuung, Zufallsfolge {ensemble} (Studie C/F4)",
                "Für Eingabeparität nicht erforderlich; für Streuungsabschätzung neben dem Ist-Lauf begründet.")
    zwecke = {"dc_entsiegelung": "Wirkung der Entsiegelung",
              "dc_baeume": "Wirkung sechs zusätzlicher Parameterbäume",
              "dc_kombi": "Gemeinsame Wirkung von Entsiegelung und sechs Bäumen",
              "dc_alle": "Gesamtvariante einschließlich Gebäudeänderungen und Begrünung"}
    if szenario in zwecke:
        return (zwecke[szenario] + " (Studie C/C1)",
                "Für Eingabeparität nicht erforderlich; für den dokumentierten Maßnahmenvergleich begründet.")
    if d.get("standort_id") == "legacy_hof" or "legacy" in fall:
        return "Älterer synthetischer Demonstrationsfall", "Für den neuen 50-m-Referenzfall kein zusätzlicher Langlauf nötig."
    if szenario and szenario != "ist":
        return ("Standortvariante: " + szenario,
                "Fachlicher Zweck gesondert; vor Maßnahmenvergleich gleichen Antrieb, Zeitraum und Gitter sicherstellen.")
    if d.get("standort_id") == "liebig" or fall.startswith("kc_liebig"):
        return ("Liebig-Istzustand unter der festgelegten Wetterlage",
                "Laufenden Fall fertig rechnen lassen; keine Voraussetzung für den technischen 50-m-Vergleich.")
    return "Standort-Istzustand / Bezugsfall", "Vorhandenen Bezugsfall nutzen; erneuter Lauf nur bei geänderten Eingaben."


def uebersicht(konfig, *, proc=Path("/proc"), sprache="de", protokolliere=None):
    from .speicher import laufabbruchmeldung
    from . import warteschlange as ws

    def melden(meldung):
        befund = meldung.objekt()
        meldungen.append({**befund, "text": sprachmodul.meldungstext(meldung.code, meldung.params, sprache)})
        if protokolliere:
            protokolliere("fehler", **befund, nur_protokoll=meldung.nur_protokoll)

    def warnung(item, kind, diagnose):
        melden(Meldung("msg.batch.overview_item_invalid", "Eintrag in der Übersicht ungültig",
                       item=item, kind=kind, nur_protokoll={"diagnostic_detail": diagnose}))

    jobs, batches = Path(konfig.jobs), Path(konfig.batches)
    lokal = getattr(konfig, "rolle", None) == "gesamt"
    wartende = [e for e in ws.eintraege(konfig) if
                (ws.status(jobs / e["fall"]) or {}).get("zustand") == ws.WARTEND] if lokal else []
    wartende = {e["fall"]: {"position": position, "pausiert": e.get("pausiert") is True,
                          "ressourcen_override": e.get("ressourcen_override") is True}
                for position, e in enumerate(wartende, 1)}
    meldungen, batchliste, zuordnung = [], [], {}
    for datei in sorted(batches.glob("*/batch.json")):
        name = datei.parent.name
        d = _objekt(datei, warnung, name, "batch_structure", listenschluessel="eintraege")
        if d is None:
            continue
        # Ein Batch ist aktiv, solange einer seiner Fälle in der Warteschlange wartet oder rechnet.
        zustaende = [(ws.status(jobs / e["fall"]) or {}).get("zustand") for e in d.get("eintraege", [])
                     if isinstance(e, dict) and isinstance(e.get("fall"), str) and Path(e["fall"]).name == e["fall"]]
        aktiv = any(z == ws.WARTEND or z in ws.AKTIV for z in zustaende)
        pausiert = False
        batchliste.append({"name": name, "aktiv": aktiv, "beendet": bool(zustaende) and all(z in ws.ENDE for z in zustaende),
                           "pid": None, "notiz": d.get("notiz", ""),
                           "faelle": []})
        eintraege = d.get("eintraege", [])
        for position, e in enumerate(eintraege, 1):
            if not isinstance(e, dict):
                warnung(name, "batch_entry", f"{datei}: entry {position} is not an object")
                continue
            fall = e.get("fall")
            if not isinstance(fall, str) or Path(fall).name != fall or fall in (".", ".."):
                warnung(name, "case_name", f"{datei}: invalid case ID in entry {position}")
                continue
            batchliste[-1]["faelle"].append(fall)
            zuordnung.setdefault(fall, []).append({"name": name, "aktiv": aktiv, "pausiert": pausiert,
                                                   "position": position, "anzahl": len(eintraege), "eintrag": e,
                                                   "standort": d.get("standort"), "notiz": d.get("notiz", "")})
    from .batch import run_control
    from .palmteile import arbeitskataloge
    kataloge = {p.resolve() for p in arbeitskataloge(Path(konfig.palm_arbeit), getattr(konfig, "palmrun_optionen", ""))}
    palm = _palm_jobs(proc, kataloge)
    ordner = {p.name for p in jobs.iterdir() if p.is_dir()} if jobs.exists() else set()
    faelle = []
    for fall in sorted(ordner | set(zuordnung) | set(palm)):
        job = jobs / fall
        d = _objekt(job / f"{fall}_fall.json", warnung, fall, "case_metadata") or {}
        rezept = _objekt(job / f"{fall}_rezept.json", warnung, fall, "case_recipe") or {}
        if rezept:
            from klimacheck_core.fallrezept import pruefen
            try:
                rezept = pruefen(rezept)
            except (ValueError, TypeError) as e:
                warnung(fall, "case_recipe", f"Invalid case recipe: {e}")
                rezept = {}
        refs = zuordnung.get(fall, [])
        refs.sort(key=lambda b: not b["aktiv"])
        eintrag = refs[0]["eintrag"] if refs else {}
        einstellungen = rezept.get("rechnung") or eintrag.get("einstellungen", {})
        st = ws.status(job) if job.is_dir() else None   # Zustand der Warteschlange (status.json)
        if fall in palm:
            status = "laeuft"
        elif st and st["zustand"] == ws.WARTEND:
            status = "wartet"
        elif st and st["zustand"] == "building" and ws.lebt(st):
            status = "vorbereitung"
        elif st and st["zustand"] == "running" and ws.lebt(st):
            status = "laeuft"
        elif (st and st["zustand"] == "done") or (job / "FERTIG").exists():
            status = "fertig"
        elif st or (job / "ABGEBROCHEN").exists():
            status = "abgebrochen"
        elif not job.is_dir():
            status = "job_fehlt"
        elif d or rezept:
            status = "vorbereitet"
        elif refs:
            status = "geplant"
        else:
            status = "eingabeartefakt"
        sz = d.get("szenario_name", rezept.get("projekt", {}).get("szenario", eintrag.get("szenario")))
        zweck, empfehlung = _zweck(fall, d, einstellungen, sz)
        gefroren = _objekt(job / f"{fall}_szenario.json", warnung, fall, "case_scenario") or {}
        massnahmen = gefroren.get("massnahmen", []) if isinstance(gefroren, dict) else []
        typen = Counter(m.get("typ", "unbekannt") for m in massnahmen if isinstance(m, dict))
        from klimacheck_core.laufkennzeichnung import erstellen, lesen
        sid = d.get("standort_id") or rezept.get("projekt", {}).get("kennung") or (refs[0]["standort"] if refs else None)
        kenn = rezept.get("laufkennzeichnung") or d.get("laufkennzeichnung") or eintrag.get("laufkennzeichnung")
        if kenn is None:
            kenn = _objekt(job / f"{fall}_kennzeichnung.json", warnung, fall, "case_classification") or None
        if kenn is not None:
            try:
                kenn = lesen(kenn)
            except ValueError as e:
                warnung(fall, "case_classification", f"Invalid run classification: {e}")
                kenn = None
        if kenn is None:
            kenn = erstellen(sid or "ohne_projekt", szenario=sz,
                             ensemble=d.get("ensemble", einstellungen.get("ensemble", 0)), typen=typen)
            kenn["quelle"] = "abgeleitet"
        else:
            zweck = kenn["zweck"]
            empfehlung = "Nach hinterlegtem Zweck beurteilen; Vergleichbarkeit von Antrieb, Zeitraum und Gitter prüfen."
        rastercode = ("grid_from_metadata" if d.get("zellen") else
                      "grid_not_built" if status in OFFEN and not d else "grid_missing")
        rastergrund = sprachmodul.text(f"ui.pipeline.{rastercode}", sprache=sprache)
        gruppe = palm.get(fall, {})
        kontrolle = gruppe.get("dateien", ())
        if not kontrolle and status == "laeuft":
            if datei := run_control(konfig, job):
                kontrolle = (datei,)
        wartegrund = None
        if status == "wartet" and st:
            wartegrund = sprachmodul.wartetext(st, sprache)
        modus = d.get("modus", einstellungen.get("modus"))
        ensemble = d.get("ensemble", einstellungen.get("ensemble"))
        if status == "abgebrochen" and st and st.get("message"):
            baumeldung = sprachmodul.meldungstext(st["message"]["code"], st["message"].get("params") or {}, sprache)
        else:
            fehler_bau = laufabbruchmeldung(job, fall) if status == "abgebrochen" else None
            baumeldung = sprachmodul.meldungstext(fehler_bau.code, fehler_bau.params, sprache) if fehler_bau else None
        faelle.append({"fall": fall, "status": status, "offen": status in OFFEN,
                       "bau_meldung": baumeldung,
                       "titel": lauftitel(sid, sz, modus, ensemble, rezept.get("notizen", {}).get("titel"), sprache=sprache),
                       "standort": sid,
                       "szenario": sz, "modus": modus,
                       "wetter": d.get("antrieb_name") or rezept.get("notizen", {}).get("antrieb_name")
                                 or einstellungen.get("antrieb") or einstellungen.get("antrieb_reihe"),
                       # Puffer und fehlende Generatorkorrektur eines gebauten Laufs (Teil 3 B, pufferangabe)
                       "puffer_angabe": pufferangabe.angabe(d) if d else None,
                       # nur gerechnete Läufe: vor dem Start trägt palm_quelltext.nachtragen die Korrektur nach
                       "generator_korrektur_fehlt": bool(d) and status in ("laeuft", "fertig", "abgebrochen")
                       and pufferangabe.generator_korrektur_fehlt(d),
                       # ohne die Korrekturen der PALM-Randfehler (Westrand v, Südrand q_p; creu 25.12.2026), nur gerechnete Läufe
                       "randkorrektur_fehlt": bool(d) and status in ("laeuft", "fertig", "abgebrochen")
                       and pufferangabe.randkorrektur_fehlt(d),
                       # eingefrorene Tags der Messreihe (Teil 3 A): aus fall.json, vor dem Bau aus dem Rezept
                       "reihe_tags": reihe_tags.aus_notiz(d.get("reihe_tags") or rezept.get("notizen", {}).get("reihe_tags")),
                       "zeitfenster": _zeitfenster(d, rezept, einstellungen),
                       "sonne_ab": einstellungen.get("sonne_ab"),
                       "ensemble": ensemble,
                       "teilausgabe": status == "abgebrochen" and (
                           any((job / "OUTPUT").glob(f"{fall}_xy*.nc")) or
                           any(p.exists() for p in (Path(konfig.palm_arbeit) / "tmp").glob(f"{fall}.*/PLOT2D_XY_000000"))),
                       "gebaut": bool(d), "rezept_gespeichert": bool(rezept),
                       "fortschritt": _fortschritt(kontrolle, d),
                       "wartegrund": wartegrund,
                       "warteschlange": wartende.get(fall) if status == "wartet" else None,
                       "batchfolge": [{k: b[k] for k in ("name", "position", "anzahl", "aktiv", "pausiert")} for b in refs],
                       "gitter": d.get("zellen"), "dx_m": d.get("dx_m"), "gitter_hinweis": rastergrund,
                       "laufkennzeichnung": kenn,
                       "metadaten": {"fall": d, "fallrezept": rezept, "batch_einstellungen": einstellungen,
                                     "szenario_massnahmentypen": dict(typen)}, "batches": [b["name"] for b in refs],
                       "palm_pids": sorted(gruppe.get("pids", [])), "massnahmentypen": dict(typen),
                       "zweck": zweck, "empfehlung_referenz": empfehlung,
                       "beleg": "docs/studien.md, Abschnitt 4; docs/palm/burntest.md" if sz in ("dc_entsiegelung", "dc_baeume", "dc_kombi", "dc_alle") or d.get("ensemble", einstellungen.get("ensemble", 0)) else "Fall-/Batchmetadaten"})
    faelle.sort(key=lambda f: (not f["offen"], f["status"] != "laeuft", f["status"] != "wartet", f["fall"]))
    mem = {}
    try:
        mem = {z.split(":")[0]: int(z.split()[1])*1024 for z in (proc / "meminfo").read_text().splitlines()
               if z.startswith(("MemTotal:", "MemAvailable:"))}
    except (OSError, ValueError) as e:
        melden(Meldung("msg.run.ram_status_unreadable", "RAM-Status nicht lesbar",
                       nur_protokoll={"diagnostic_detail": str(e)}))
    if getattr(konfig, "rolle", None) != "web" and getattr(konfig, "pmeteo_venv", None):
        from .installationsstand import fehlende_patches       # nur anzeigen; das Protokoll schreibt der Serverstart
        for name in fehlende_patches(konfig.pmeteo_venv):
            m = Meldung("msg.install.pmeteo_patch_missing", "PALM-meteo-Patch nicht angewendet", patch=name)
            meldungen.append({**m.objekt(), "text": sprachmodul.meldungstext(m.code, m.params, sprache)})
    from klimacheck_core.ressourcen import Grenzen, kernobergrenze, physische_kerne, summenbudget
    try:
        physisch = len(physische_kerne())
    except OSError:
        physisch = None
    try:
        grenzen = Grenzen.umgebung()
    except ValueError:                                       # ungültige Grenzen meldet die Warteschlange selbst
        grenzen = Grenzen()
    return {"zeit_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "warteschlange_verwaltbar": lokal,
            "faelle": faelle, "batches": batchliste, "zaehler": dict(Counter(f["status"] for f in faelle)),
            "offene_faelle": sum(f["offen"] for f in faelle), "jobordner": len(ordner),
            "fehler": [m["text"] for m in meldungen], "messages": meldungen,
            "ressourcen": {"physische_kerne": physisch, "kerne_budget": summenbudget(physisch, grenzen) if physisch is not None else None,
                            "kerne_einzellauf": kernobergrenze(physisch, grenzen) if physisch is not None else None,
                            "palm_prozesse": sum(len(p["pids"]) for p in palm.values()),
                            "ram_gesamt_bytes": mem.get("MemTotal"), "ram_verfuegbar_bytes": mem.get("MemAvailable"),
                            "ram_mindestreserve_bytes": (mem["MemAvailable"]+4)//5 if "MemAvailable" in mem else None},
            "grenze": "Zweck aus eingefrorenen Metadaten; Empfehlungen gelten für den technischen Referenzvergleich. "
                      "Keine Prüfung von Simulationsergebnissen und keine automatische Abbruch-/Löschentscheidung."}
