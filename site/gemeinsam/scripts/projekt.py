#!/usr/bin/env python3
"""Ein Projekt von Anfang bis Ende: Basismodell, Varianten, Klimabedingungen, Rechnungen, Vergleiche.

    $PY site/gemeinsam/scripts/projekt.py <projekt> [schritt] [--trocken]

<projekt> ist der Name (Ordner <KC_DATEN>/projekte/<projekt>/) oder der Pfad zu dessen projekt.json.
Ablage und Regeln: docs/ablage.md.

Das Projekt ist das Basismodell (model_base, Szenario "ist" des gleichnamigen Standorts). Verglichen
werden die Varianten (model_adapted: Szenarien mit Maßnahmen in varianten/) gegen die Basis, jeweils
unter derselben Klimabedingung (ideal = Meteo-Profil, messung = Messreihe aus einem Antriebsrezept)
und mit derselben Rechnung (benanntes Rechenprofil aus site/gemeinsam/rechenprofile.json).
Fälle = (Basis + Varianten) x Klima x Rechnungen.

projekt.json verweist nur (Pfade relativ zu seinem Ordner):
  basis      Standortrezept, Vorgabe basis/standort.json
  standort   statt basis: Name eines anderen Projekts, dessen Basismodell genutzt wird (Projekt an fremdem
             Standort, z. B. Schülergruppen am selben Hof); klima kann dessen kuratierte Reihen über
             ../<standort>/klima/… nennen (Verweis, keine Kopie)
  varianten  Namen der Szenarien in varianten/
  klima      [{"name", "art": "ideal", "profil", "tag"} | {"name", "art": "messung", "rezept", "tag"}
              | {"name", "art": "messung", "reihe": "klima/<name>/<name>_protokoll.json", "tag"}]
             reihe: fertig gebaute Messreihe (reihe_bauen.py, z. B. aus TRY), Pfad relativ zum Projekt;
             auch eine Gesamtreihe (--ganz), aus der der Fall den Tag schneidet
             wind_min (optional, nur messung): Mindestwind des Falls; ohne Angabe die Vorgabe der Rechenart
             (LES 0, Oberfläche 0,5 m/s, RANS 2 m/s; fallrezept.MINDESTWIND_VORGABE, DECISIONS W1)
             Verweist reihe auf einen mit dem Schnitt 0.2 entfallenen TRY-Auszug (DECISIONS W6), meldet das
             Laden es; der Eintrag wird nicht umgestellt.
  rechnung   Namen von Rechenprofilen
  batch      Name des erzeugten Batchs
Der Läufer rechnet nichts selbst; jeder Schritt ruft die vorhandenen Werkzeuge und druckt den Aufruf.

Schritte (Vorgabe status):
  status      was vorliegt und ob es zu den Eingaben passt (Prüfsummen), Fälle und Vergleiche
  laden       Landesadapter über site/standort.sh <standortordner> laden (Daten nach
              eingaben/, QGIS öffnen); weitere Angaben gehen durch, z. B. --mitte X Y --fenster M
  hof         Hof-GeoJSON in campus_edit schreiben (site/standort.sh … hof)
  modellkarte Materialkarte im GeoPackage neu berechnen
  basis       standort_bauen.py mit dem Standortrezept (Quelle download, offene Daten)
  klima       antrieb_bauen.py je Antriebsrezept; Meteo-Profile werden nur geprüft
  faelle      Batch anlegen (klimacheck_web.batch); startet nichts
  vergleich   Vergleichspaare Variante gegen Basis und wo sie zu sehen sind
  export      Fälle und Vergleiche als GeoTIFF/QML nach <projekt>/export (klimacheck_web.export)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from itertools import product
from pathlib import Path

HIER = Path(__file__).resolve().parent
CODE = HIER.parents[2]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(CODE / "web"))
import daten  # noqa: E402
from standort_bauen import alte_summen, pfad, pruefsummen  # noqa: E402

SCHRITTE = ("status", "laden", "hof", "modellkarte", "basis", "klima", "faelle", "vergleich", "export")
STANDORT_SCHRITTE = ("laden", "hof", "modellkarte")
RECHENPROFILE = HIER.parent / "rechenprofile.json"
BASIS = "ist"
PY = ".venv/bin/python"
SPRACHE = "de"                                     # --sprache, sonst KC_SPRACHE (Prüfbogen 10)
MARKE = {"fertig": "complete", "abgebr.": "aborted", "offen": "open", "fehlt": "missing"}


def T(schluessel: str, **params) -> str:
    """Ausgabe über das Sprachmodul (Schlüssel cli.project.*)."""
    from klimacheck_web import sprachmodul
    return sprachmodul.text(schluessel, params, SPRACHE)


def rechenprofile() -> dict:
    return {k: v for k, v in json.loads(RECHENPROFILE.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def lies(angabe: str, voll: bool = True) -> dict:
    """Projektrezept lesen und prüfen; voll=False (laden, hof, modellkarte, basis) verlangt noch keine
    Klimabedingungen und Rechnungen, damit ein neues Projekt mit dem Basismodell beginnen kann."""
    datei = Path(angabe)
    if datei.suffix != ".json":
        datei = daten.projekt(angabe) / "projekt.json"
    if not datei.exists():
        raise SystemExit(T("cli.project.recipe_missing", file=datei))
    r = json.loads(datei.read_text(encoding="utf-8"))
    r["_ordner"] = datei.resolve().parent
    r["name"] = r["_ordner"].name
    # Projekt an einem fremden Standort (docs/ablage.md, Standort und Projekt): Basis, Paket, Pläne und kuratiertes
    # Klima kommen vom Standort; eigen sind Varianten, eigene Klimafassungen, Fälle, Ergebnisse
    r["_standort"] = r.get("standort") or r["name"]
    if r["_standort"] != r["name"]:
        if "basis" in r:
            raise SystemExit(T("cli.project.base_and_site", file=datei, site=r["_standort"]))
        r["basis"] = str(daten.projekt(r["_standort"]) / "basis" / "standort.json")
    r.setdefault("basis", "basis/standort.json")
    r.setdefault("varianten", [])
    r.setdefault("batch", f"{r['name']}_projekt")
    r.setdefault("klima", []); r.setdefault("rechnung", [])
    f = [T("cli.project.check.missing", field=k) for k in ("klima", "rechnung") if voll and not r.get(k)]
    if BASIS in r["varianten"]:
        f.append(T("cli.project.check.variants_without_base", base=BASIS))
    for k in r.get("klima", []):
        if k.get("art") == "ideal" and "werte" in k:
            f.append(T("cli.project.check.ideal_values", name=k.get("name")))
        if k.get("art") not in ("ideal", "messung") or \
                (k.get("art") == "messung" and bool(k.get("rezept")) == bool(k.get("reihe"))):
            f.append(T("cli.project.check.weather_kind", name=k.get("name")))
        if k.get("wind_min") is not None and (k.get("art") != "messung" or not 0 <= float(k["wind_min"]) <= 10):
            f.append(T("cli.project.check.wind_min", name=k.get("name")))
    unbekannt = set(r.get("rechnung", [])) - set(rechenprofile())
    if unbekannt:
        f.append(T("cli.project.check.unknown_profiles", profiles=", ".join(sorted(unbekannt))))
    if f:
        raise SystemExit(T("cli.project.recipe_invalid", file=datei, detail="; ".join(f)))
    from klimacheck_core.messreihe import entfallen   # Schnitt 0.2 (DECISIONS W6): melden, nicht umstellen
    for k in r["klima"]:
        if k.get("art") == "messung" and k.get("reihe") and entfallen(p(r, k["reihe"])):
            print(T("cli.project.series_removed_0_2", name=k.get("name"), series=k["reihe"]), file=sys.stderr)
    return r


def p(r: dict, x: str) -> Path:
    return pfad(x, r["_ordner"])


def speicher():
    from klimacheck_web.speicher import Speicher
    return Speicher()


def zeile(marke: str, text: str) -> None:
    """marke: Schlüsselteil von cli.project.mark.* (ok, missing, …) oder ein Fallzustand aus MARKE."""
    m = T(f"cli.project.mark.{MARKE.get(marke, marke)}")
    print(f"  {m:8s} {text}")


def geaendert(neu: dict, alt: dict) -> list[str]:
    return [n for n, h in neu.items() if alt.get(n) != h]


# --- Basis und Varianten ------------------------------------------------------------------------
def standortrezept(r: dict) -> dict:
    import standort_bauen as sb
    return sb.lies_rezept(p(r, r["basis"]))


def basis_status(r: dict, sp) -> None:
    import standort_bauen as sb
    if not Path(p(r, r["basis"])).exists() and r["_standort"] != r["name"]:   # Standort der Altablage
        paket = sp.paket_ordner(r["name"])
        print(T("cli.project.base_legacy", site=r["_standort"], package=paket))
        sr = None
    else:
        roh = json.loads(Path(p(r, r["basis"])).read_text(encoding="utf-8"))
        if "standortordner" not in roh and ("inx" in roh or "listen" in roh or roh.get("quelle") == "envimet"):
            # Rezept mit ENVI-met-Quelle (vor dem Ausbau, DECISIONS 22.12.2026): Paket bleibt, Neubau entfällt
            paket = sp.paket_ordner(r["name"])
            gebaut = (paket / "paket.json").exists()
            zeile("ok" if gebaut else "missing",
                  T("cli.project.base_envimet_retired" if gebaut else "cli.project.base_envimet_retired_missing",
                    site=r["_standort"], package=paket))
            varianten_status(r, sp)
            return
        sr = standortrezept(r)
    if sr is None:
        varianten_status(r, sp)
        return
    paket = sp.paket_ordner(r["name"])
    print(T("cli.project.base", site=r["_standort"], title=sr["titel"], source=sr["quelle"]) if sr.get("titel")
          else T("cli.project.base_untitled", site=r["_standort"], source=sr["quelle"]))
    if sr.get("herkunft_hinweis"):
        zeile("note", sr["herkunft_hinweis"])
    if sb.ziel_von(sr) != paket:
        zeile("warning", T("cli.project.recipe_target_differs", target=sb.ziel_von(sr), package=paket))
    if not (paket / "paket.json").exists():
        zeile("missing", T("cli.project.package_missing", package=paket))
    else:
        g = geaendert(pruefsummen(sb.eingaben(sr)), alte_summen(paket))
        zeile("outdated" if g else "ok", T("cli.project.package_changed", package=paket, files=", ".join(g)) if g
              else T("cli.project.package", package=paket))
    varianten_status(r, sp)


def varianten_status(r: dict, sp) -> None:
    print(T("cli.project.variants_heading"))
    if not r["varianten"]:
        zeile("none", T("cli.project.no_variants_base_only"))
    for v in r["varianten"]:
        d = sp._varianten(r["name"]) / f"{v}.json"
        if not d.exists():
            zeile("missing", T("cli.project.variant_missing", variant=v, file=d))
            continue
        m = len(json.loads(d.read_text(encoding="utf-8")).get("massnahmen", []))
        sha = hashlib.sha256(d.read_bytes()).hexdigest()[:12]
        zeile("ok" if m else "empty", T("cli.project.variant", variant=v, count=m, sha256=sha) if m
              else T("cli.project.variant_empty", variant=v, sha256=sha))


def standort_schritt(r: dict, schritt: str, rest: list[str]) -> int:
    """Download-Weg: site/standort.sh mit dem Standortordner des Projekts (eingaben/)."""
    import subprocess
    import standort_bauen as sb
    if (f := fremder_standort(r, schritt)) is not None:
        return f
    sr = standortrezept(r)                       # nur Quelle download (standort_bauen.lies_rezept)
    cmd = ["bash", str(CODE / "site" / "standort.sh"), str(sb.standortordner(sr)), schritt, *rest]
    print("$", " ".join(cmd))
    return subprocess.call(cmd)


def fremder_standort(r: dict, schritt: str) -> int | None:
    if r["_standort"] != r["name"]:
        print(T("cli.project.run_at_site", step=schritt, site=r["_standort"]))
        return 2
    return None


def basis_schritt(r: dict, trocken: bool) -> int:
    import standort_bauen as sb
    if (f := fremder_standort(r, "basis")) is not None:
        return f
    datei = p(r, r["basis"])
    print(f"$ {PY} site/gemeinsam/scripts/standort_bauen.py {datei}" + (" --trocken" if trocken else ""))
    return sb.main([str(datei)] + (["--trocken"] if trocken else []))


# --- Klima --------------------------------------------------------------------------------------
def antriebsrezept(r: dict, kl: dict) -> dict:
    import antrieb_bauen as ab
    return ab.lies_rezept(p(r, kl["rezept"]))


def messreihe(r: dict, kl: dict) -> Path:
    if kl.get("reihe"):                                    # fertige Reihe (reihe_bauen.py)
        return p(r, kl["reihe"])
    ar = antriebsrezept(r, kl)
    return pfad(ar["ziel"], Path(ar["_ordner"])) / f"{ar['name']}_protokoll.json"


def klima_status(r: dict, sp) -> None:
    import antrieb_bauen as ab
    from klimacheck_core.messreihe import entfallen
    print(T("cli.project.weather_heading"))
    for kl in r["klima"]:
        if kl["art"] == "ideal":
            pr = kl.get("profil", sp.ANTRIEB_VORGABE)
            da = pr == sp.ANTRIEB_VORGABE or (sp._antrieb_ordner() / f"{pr}.json").exists()
            zeile("ok" if da else "missing", T("cli.project.weather_ideal", name=kl["name"], profile=pr, date=kl.get("tag", "–")))
            continue
        prot = messreihe(r, kl)
        if not prot.exists():
            zeile("missing", T("cli.project.series_removed_0_2", name=kl["name"], series=kl["reihe"])
                  if kl.get("reihe") and entfallen(prot) else T("cli.project.series_missing", name=kl["name"], file=prot))
            continue
        if kl.get("reihe"):
            pr = json.loads(prot.read_text(encoding="utf-8"))
            zeile("ok", T("cli.project.series", name=kl["name"], series=prot.name,
                          kind=(pr.get("quelle") or {}).get("art", "?"), date=kl.get("tag")))
            continue
        ar = antriebsrezept(r, kl)
        try:
            if not ar.get("dwd", {}).get("strahlung"):
                ab.dwd_aus_ordner(ar)
            g = geaendert(pruefsummen(ab.eingaben(ar)), alte_summen(prot.parent))
        except SystemExit as e:
            zeile("missing", T("cli.project.weather_error", name=kl["name"], detail=e))
            continue
        zeile("outdated" if g else "ok",
              T("cli.project.series_changed", name=kl["name"], series=prot.name, date=kl.get("tag"), files=", ".join(g))
              if g else T("cli.project.series_short", name=kl["name"], series=prot.name, date=kl.get("tag")))


def klima_schritt(r: dict, trocken: bool) -> int:
    import antrieb_bauen as ab
    rc, gesehen = 0, set()
    for kl in r["klima"]:
        if kl["art"] == "ideal":
            print(T("cli.project.profile_nothing_to_build", name=kl["name"], profile=kl.get("profil", "heisser_tag")))
            continue
        if kl.get("reihe"):
            print(T("cli.project.series_ready", name=kl["name"], series=kl["reihe"]))
            continue
        datei = p(r, kl["rezept"])
        if datei in gesehen:                               # mehrere Tage aus demselben Antriebsrezept
            continue
        gesehen.add(datei)
        rest = (["--holen"] if kl.get("holen") else []) + (["--trocken"] if trocken else [])
        print(f"$ {PY} site/gemeinsam/scripts/antrieb_bauen.py {datei} {' '.join(rest)}")
        rc = max(rc, ab.main([str(datei)] + rest))
    return rc


# --- Fälle und Vergleiche -----------------------------------------------------------------------
def einstellungen(r: dict, kl: dict, rechnung: str) -> dict:
    e = dict(rechenprofile()[rechnung])
    if kl.get("tag"):
        e["tag"] = kl["tag"]
    if kl["art"] == "messung":
        e["antrieb_reihe"] = str(messreihe(r, kl))
        if kl.get("wind_min") is not None:                 # sonst Vorgabe der Rechenart (speicher.fall_vorbereiten)
            e["wind_min"] = float(kl["wind_min"])
    else:
        e["antrieb"] = kl.get("profil", "heisser_tag")
    return e


def faelle(r: dict) -> list[dict]:
    return [{"szenario": sz, "klima": kl["name"], "rechnung": re_, "einstellungen": einstellungen(r, kl, re_)}
            for sz, kl, re_ in product([BASIS] + r["varianten"], r["klima"], r["rechnung"])]


def vergleichbar(e: dict) -> dict:
    """Einstellungen ohne ortsabhängige Pfade: die Messreihe zählt mit ihrem Dateinamen, damit ein
    Umzug des Datenordners (anderer absoluter Pfad) angelegte Batches nicht unkenntlich macht."""
    e = dict(e)
    if e.get("antrieb_reihe"):
        e["antrieb_reihe"] = Path(e["antrieb_reihe"]).name
    return e


def batch_dateien(r: dict, sp) -> list[Path]:
    """batch.json der Batches dieses Projekts (<batch> und <batch>_…), älteste zuerst."""
    d = [sp.k.batches / r["batch"] / "batch.json"] + list(sp.k.batches.glob(f"{r['batch']}_*/batch.json"))
    return sorted((b for b in d if b.exists()), key=lambda b: b.stat().st_mtime)


def batch_faelle(r: dict, sp, mit_batch: bool = False) -> dict:
    """(szenario, klima, rechnung) -> (Fallname, Zustand) aus den angelegten Batches des Projekts
    (<batch> und <batch>_… aus faelle mit Filtern). Ein fertiger Fall hat Vorrang, sonst gilt der jüngste
    Batch. Mit mit_batch zusätzlich der Batchname: (Fallname, Zustand, Batch)."""
    eintraege = [(e, b.parent.name) for b in batch_dateien(r, sp)
                 for e in json.loads(b.read_text(encoding="utf-8"))["eintraege"]]
    aus = {}
    for f in faelle(r):
        schluessel = (f["szenario"], f["klima"], f["rechnung"])
        for e, name in eintraege:
            if e["szenario"] == f["szenario"] and vergleichbar(e["einstellungen"]) == vergleichbar(f["einstellungen"]):
                job = sp.k.jobs / e["fall"]
                st = "fertig" if (job / "FERTIG").exists() else "abgebr." if (job / "ABGEBROCHEN").exists() else "offen"
                if aus.get(schluessel, (None, None))[1] == "fertig":
                    continue
                aus[schluessel] = (e["fall"], st, name)
    return aus if mit_batch else {k: v[:2] for k, v in aus.items()}


def batchname(r: dict, teil: str, n: int = 1) -> str:
    """Name des Batches für eine Auswahl; Batchnamen haben höchstens 32 Zeichen (klimacheck_web.batch), längere
    werden gekürzt und bekommen eine Prüfsumme des vollen Namens, damit sie eindeutig bleiben."""
    voll = (f"{r['batch']}_{teil}" if teil else r["batch"]) + (f"_{n}" if n > 1 else "")
    if len(voll) <= 32:
        return voll
    return f"{voll[:25]}_{hashlib.sha1(voll.encode()).hexdigest()[:6]}"


def faelle_status(r: dict, sp) -> dict:
    bf = batch_faelle(r, sp)
    print(T("cli.project.cases_summary", variants=len(r["varianten"]), weather=len(r["klima"]),
            profiles=len(r["rechnung"]), total=len(faelle(r)), batch=r["batch"]))
    if not bf:
        zeile("missing", T("cli.project.batch_missing"))
    kl_art = {k["name"]: k["art"] for k in r["klima"]}
    eingeschraenkt = False
    for f in faelle(r):
        fall, st = bf.get((f["szenario"], f["klima"], f["rechnung"]), ("–", "fehlt"))
        nur_kennwerte = kl_art[f["klima"]] == "messung" and f["einstellungen"].get("modus") == "oberflaeche"
        eingeschraenkt |= nur_kennwerte
        zeile(st, f"{f['szenario']:14s} {f['klima']:20s} {f['rechnung']:22s} {fall}" + (" *" if nur_kennwerte else ""))
    if eingeschraenkt:
        # PALM 25.10.1: im Vorlauf bei external immer clear-sky (radiation_model_mod.f90, Z. 1641–1646, 3398–3403)
        print(T("cli.project.surface_measured_note"))
    return bf


def vergleich_status(r: dict, bf: dict) -> None:
    print(T("cli.project.comparisons_heading"))
    if not r["varianten"]:
        zeile("none", T("cli.project.no_variants"))
    for v, kl, re_ in product(r["varianten"], r["klima"], r["rechnung"]):
        a, b = bf.get((v, kl["name"], re_)), bf.get((BASIS, kl["name"], re_))
        bereit = a and b and a[1] == b[1] == "fertig"
        zeile("ready" if bereit else "waiting",
              T("cli.project.comparison_ready", variant=v, base=BASIS, weather=kl["name"], profile=re_, case=a[0],
                comparison=b[0]) if bereit
              else T("cli.project.comparison", variant=v, base=BASIS, weather=kl["name"], profile=re_))


def faelle_schritt(r: dict, trocken: bool, rechnung: str | None = None, klima: str | None = None,
                   szenario: str | None = None) -> int:
    auswahl = [f for f in faelle(r) if rechnung in (None, f["rechnung"]) and klima in (None, f["klima"])
               and szenario in (None, f["szenario"])]
    if not auswahl:
        raise SystemExit(T("cli.project.no_matching_cases", profile=rechnung, weather=klima,
                           profiles=", ".join(r["rechnung"]), weathers=", ".join(k["name"] for k in r["klima"])))
    teil = "_".join(x for x in (szenario, klima, rechnung) if x)
    # Fortsetzen nach Abbruch: fertige Fälle und Fälle in einem noch laufenden oder wartenden Batch überspringen;
    # abgebrochene oder in einem toten Batch liegengebliebene Fälle kommen in einen neuen Durchgang.
    from klimacheck_web.batch import Batches
    sp = speicher()
    bt = Batches(sp, sp.k.batches)
    bf = batch_faelle(r, sp, mit_batch=True)
    rest = []
    for f in auswahl:
        fall, st, bname = bf.get((f["szenario"], f["klima"], f["rechnung"]), (None, None, None))
        if st == "fertig":
            print(T("cli.project.skip_complete", scenario=f["szenario"], weather=f["klima"], profile=f["rechnung"], case=fall))
        elif st == "offen" and bt.laeuft(bname):
            print(T("cli.project.skip_queued", batch=bname, scenario=f["szenario"], weather=f["klima"], profile=f["rechnung"]))
        elif st == "offen" and "geplant" in bt._zustaende(bt._lesen(bname)):   # älterer Batch, nie eingereiht
            print(T("cli.project.skip_not_queued", batch=bname, scenario=f["szenario"], weather=f["klima"],
                    profile=f["rechnung"]))
        else:
            rest.append(f)
    if not rest:
        print(T("cli.project.nothing_new"))
        return 0
    from klimacheck_web.batch import MAX_EINTRAEGE
    if len(rest) > MAX_EINTRAEGE:                      # vor dem Anlegen, mit Hinweis statt Traceback
        raise SystemExit(T("cli.project.too_many_cases", count=len(rest), max_count=MAX_EINTRAEGE,
                           weathers=", ".join(k["name"] for k in r["klima"]), profiles=", ".join(r["rechnung"])))
    n = 1
    while (sp.k.batches / batchname(r, teil, n)).exists():
        n += 1
    name = batchname(r, teil, n)
    d = {"name": name, "standort": r["name"], "notiz": f"Projekt {r['name']}" + (f", nur {teil}" if teil else "")
         + (f", Durchgang {n}" if n > 1 else ""),
         "eintraege": [{"szenario": f["szenario"], "einstellungen": f["einstellungen"]} for f in rest]}
    auswahl = rest
    print(T("cli.project.batch_plan", batch=d["name"], count=len(d["eintraege"])))
    for f in auswahl:
        print(f"  {f['szenario']:14s} {f['klima']:20s} {f['rechnung']}")
    if trocken:
        print(T("cli.project.dry_run", json=json.dumps(d, ensure_ascii=False, indent=1)))
        return 0
    st = bt.anlegen(d["name"], d["standort"], d["eintraege"], d["notiz"])
    print(T("cli.project.batch_queued", batch=d["name"], count=len(st["eintraege"]), command=st["start_befehl"]))
    return 0


def export_schritt(r: dict, trocken: bool) -> int:
    """Alle Fälle mit Ausgabe nach <projekt>/export/<fall>/ und je Vergleichspaar (Variante gegen Basis, beide
    fertig) den Unterschied nach export/<variante>_gegen_ist_<klima>_<rechnung>/ (klimacheck_web.export)."""
    from klimacheck_web.export import exportieren
    sp = speicher()
    bf = batch_faelle(r, sp)
    ziel = Path(r["_ordner"]) / "export"
    auftraege = [(fall, None, ziel / fall) for (_, _, _), (fall, st) in sorted(bf.items())
                 if st in ("fertig", "abgebr.") and (sp.k.jobs / fall / "OUTPUT").is_dir()]
    for v, kl, re_ in product(r["varianten"], r["klima"], r["rechnung"]):
        a, b = bf.get((v, kl["name"], re_)), bf.get((BASIS, kl["name"], re_))
        if a and b and a[1] == b[1] == "fertig":
            auftraege.append((a[0], b[0], ziel / f"{v}_gegen_{BASIS}_{kl['name']}_{re_}"))
    if not auftraege:
        zeile("missing", T("cli.project.no_output"))
        return 1
    for fall, vg, z in auftraege:
        zeile("export", f"{fall}" + (f" − {vg}" if vg else "") + f" → {z}")
        if not trocken:
            exportieren(sp, fall, z, vg)
    print(T("cli.project.qgis_hint"))
    return 0


def main(argv=None) -> int:
    global SPRACHE
    from klimacheck_web import sprachmodul
    SPRACHE = sprachmodul.argv_sprache(argv)
    a = argparse.ArgumentParser(description=T("cli.help.project"))
    a.add_argument("projekt", help=T("cli.help.project_name"))
    a.add_argument("schritt", nargs="?", default="status", choices=SCHRITTE, help=T("cli.help.project_step"))
    a.add_argument("--trocken", action="store_true", help=T("cli.help.dry_run"))
    a.add_argument("--rechnung", help=T("cli.help.project_profile"))
    a.add_argument("--klima", help=T("cli.help.project_weather"))
    a.add_argument("--szenario", help=T("cli.help.project_scenario"))
    a.add_argument("--sprache", choices=("de", "en"), help=T("cli.help.language"))
    o, rest = a.parse_known_args(argv)
    SPRACHE = sprachmodul.kommandozeilensprache(o.sprache)
    if rest and o.schritt not in STANDORT_SCHRITTE:
        a.error(T("cli.help.unknown_arguments", arguments=" ".join(rest)))
    r = lies(o.projekt, voll=o.schritt not in STANDORT_SCHRITTE + ("basis",))
    print(T("cli.project.header", project=r["name"], folder=r["_ordner"], title=r.get("titel", "")))
    if o.schritt in ("status", "vergleich"):
        sp = speicher()
        if o.schritt == "status":
            basis_status(r, sp)
            klima_status(r, sp)
            print(T("cli.project.profiles", profiles=", ".join(r["rechnung"])))
            bf = faelle_status(r, sp)
        else:
            bf = batch_faelle(r, sp)
        vergleich_status(r, bf)
        if o.schritt == "status":
            ex = Path(r["_ordner"]) / "export"
            print(T("cli.project.export_status", count=len([d for d in ex.iterdir() if d.is_dir()]) if ex.is_dir() else 0,
                    folder=ex))
        return 0
    if o.schritt in STANDORT_SCHRITTE:
        return standort_schritt(r, o.schritt, rest)
    if o.schritt == "basis":
        return basis_schritt(r, o.trocken)
    if o.schritt == "klima":
        return klima_schritt(r, o.trocken)
    if o.schritt == "faelle":
        return faelle_schritt(r, o.trocken, o.rechnung, o.klima, o.szenario)
    return export_schritt(r, o.trocken)


if __name__ == "__main__":
    sys.exit(main())
