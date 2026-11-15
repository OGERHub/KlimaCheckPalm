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
             wind_min (optional, nur messung): Mindestwind des Falls, z. B. 0 für Schwachwind
  rechnung   Namen von Rechenprofilen
  batch      Name des erzeugten Batchs
Der Läufer rechnet nichts selbst; jeder Schritt ruft die vorhandenen Werkzeuge und druckt den Aufruf.

Schritte (Vorgabe status):
  status      was vorliegt und ob es zu den Eingaben passt (Prüfsummen), Fälle und Vergleiche
  laden       nur Quelle download: Landesadapter über site/standort.sh <standortordner> laden (Daten nach
              eingaben/, QGIS öffnen); weitere Angaben gehen durch, z. B. --mitte X Y --fenster M
  hof         nur Quelle download: Hof-GeoJSON in campus_edit schreiben (site/standort.sh … hof)
  modellkarte nur Quelle download: Materialkarte im GeoPackage neu berechnen
  basis       standort_bauen.py mit dem Standortrezept (Quelle download oder envimet)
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


def rechenprofile() -> dict:
    return {k: v for k, v in json.loads(RECHENPROFILE.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def lies(angabe: str, voll: bool = True) -> dict:
    """Projektrezept lesen und prüfen; voll=False (laden, hof, modellkarte, basis) verlangt noch keine
    Klimabedingungen und Rechnungen, damit ein neues Projekt mit dem Basismodell beginnen kann."""
    datei = Path(angabe)
    if datei.suffix != ".json":
        datei = daten.projekt(angabe) / "projekt.json"
    if not datei.exists():
        raise SystemExit(f"kein Projektrezept {datei}")
    r = json.loads(datei.read_text(encoding="utf-8"))
    r["_ordner"] = datei.resolve().parent
    r["name"] = r["_ordner"].name
    # Projekt an einem fremden Standort (docs/ablage.md, Standort und Projekt): Basis, Paket, Pläne und kuratiertes
    # Klima kommen vom Standort; eigen sind Varianten, eigene Klimafassungen, Fälle, Ergebnisse
    r["_standort"] = r.get("standort") or r["name"]
    if r["_standort"] != r["name"]:
        if "basis" in r:
            raise SystemExit(f"{datei}: 'basis' und 'standort' zugleich; die Basis gehört zum Standort {r['_standort']}")
        r["basis"] = str(daten.projekt(r["_standort"]) / "basis" / "standort.json")
    r.setdefault("basis", "basis/standort.json")
    r.setdefault("varianten", [])
    r.setdefault("batch", f"{r['name']}_projekt")
    r.setdefault("klima", []); r.setdefault("rechnung", [])
    f = [k for k in ("klima", "rechnung") if voll and not r.get(k)]
    if BASIS in r["varianten"]:
        f.append(f"varianten ohne {BASIS!r} (die Basis ist das Projekt)")
    for k in r.get("klima", []):
        if k.get("art") == "ideal" and "werte" in k:
            f.append(f"klima[{k.get('name')}]: Werte gehören ins Meteo-Profil, hier nur 'profil'")
        if k.get("art") not in ("ideal", "messung") or \
                (k.get("art") == "messung" and bool(k.get("rezept")) == bool(k.get("reihe"))):
            f.append(f"klima[{k.get('name')}]: art ideal (profil) oder messung (rezept oder reihe)")
        if k.get("wind_min") is not None and (k.get("art") != "messung" or not 0 <= float(k["wind_min"]) <= 10):
            f.append(f"klima[{k.get('name')}]: wind_min 0–10 m/s, nur bei art messung")
    unbekannt = set(r.get("rechnung", [])) - set(rechenprofile())
    if unbekannt:
        f.append(f"rechnung: unbekannte Rechenprofile {sorted(unbekannt)} (site/gemeinsam/rechenprofile.json)")
    if f:
        raise SystemExit(f"{datei}: {f}")
    return r


def p(r: dict, x: str) -> Path:
    return pfad(x, r["_ordner"])


def speicher():
    from klimacheck_web.speicher import Speicher
    return Speicher()


def zeile(marke: str, text: str) -> None:
    print(f"  {marke:8s} {text}")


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
        print(f"Basis (model_base): Standort {r['_standort']} ohne Standortrezept (Altablage), Paket {paket}")
        sr = None
    else:
        sr = standortrezept(r)
    if sr is None:
        varianten_status(r, sp)
        return
    paket = sp.paket_ordner(r["name"])
    print(f"Basis (model_base): Standort {r['_standort']}" + (f" ({sr['titel']})" if sr.get("titel") else "")
          + f", Quelle {sr['quelle']}")
    if sr.get("herkunft_hinweis"):
        zeile("Hinweis", sr["herkunft_hinweis"])
    if sb.ziel_von(sr) != paket:
        zeile("WARNUNG", f"Standortrezept baut nach {sb.ziel_von(sr)}, die Weboberfläche liest {paket}")
    if not (paket / "paket.json").exists():
        zeile("fehlt", f"Paket {paket}; Schritt: basis")
    else:
        g = geaendert(pruefsummen(sb.eingaben(sr)), alte_summen(paket))
        zeile("veraltet" if g else "ok", f"Paket {paket}" + (f"; seit dem Bau geändert oder ohne Prüfsummen: "
                                                              f"{', '.join(g)}" if g else ""))
    varianten_status(r, sp)


def varianten_status(r: dict, sp) -> None:
    print("Varianten (model_adapted)")
    if not r["varianten"]:
        zeile("–", "keine; nur die Basis wird gerechnet")
    for v in r["varianten"]:
        d = sp._varianten(r["name"]) / f"{v}.json"
        if not d.exists():
            zeile("fehlt", f"{v}: {d} (in der Weboberfläche anlegen)")
            continue
        m = len(json.loads(d.read_text(encoding="utf-8")).get("massnahmen", []))
        zeile("ok" if m else "leer", f"{v}: {m} Maßnahmen, sha256 {hashlib.sha256(d.read_bytes()).hexdigest()[:12]}"
              + ("" if m else " (gleich der Basis, Vergleich ergibt null)"))


def standort_schritt(r: dict, schritt: str, rest: list[str]) -> int:
    """Download-Weg: site/standort.sh mit dem Standortordner des Projekts (eingaben/)."""
    import subprocess
    import standort_bauen as sb
    if (f := fremder_standort(r, schritt)) is not None:
        return f
    sr = standortrezept(r)
    if sr["quelle"] != "download":
        print(f"{schritt}: nur für Basismodelle aus offenen Daten (Quelle download), hier {sr['quelle']}")
        return 2
    cmd = ["bash", str(CODE / "site" / "standort.sh"), str(sb.standortordner(sr)), schritt, *rest]
    print("$", " ".join(cmd))
    return subprocess.call(cmd)


def fremder_standort(r: dict, schritt: str) -> int | None:
    if r["_standort"] != r["name"]:
        print(f"{schritt}: Das Basismodell gehört zum Standort {r['_standort']}; dort ausführen: "
              f"site/projekt.sh {r['_standort']} {schritt}")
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
    print("Klimabedingungen")
    for kl in r["klima"]:
        if kl["art"] == "ideal":
            pr = kl.get("profil", sp.ANTRIEB_VORGABE)
            da = pr == sp.ANTRIEB_VORGABE or (sp._antrieb_ordner() / f"{pr}.json").exists()
            zeile("ok" if da else "fehlt", f"{kl['name']}: ideal, Meteo-Profil {pr}, Tag {kl.get('tag', '–')}")
            continue
        prot = messreihe(r, kl)
        if not prot.exists():
            zeile("fehlt", f"{kl['name']}: Messreihe {prot}; Schritt: klima")
            continue
        if kl.get("reihe"):
            pr = json.loads(prot.read_text(encoding="utf-8"))
            zeile("ok", f"{kl['name']}: Messreihe {prot.name} ({(pr.get('quelle') or {}).get('art', '?')}), Tag "
                  f"{kl.get('tag')}; Wind in {pr.get('wind_angehoben', '?')} von {len(pr['stunden'])} Stunden auf "
                  f"{pr.get('wind_min', '?')} m/s angehoben")
            continue
        ar = antriebsrezept(r, kl)
        try:
            if not ar.get("dwd", {}).get("strahlung"):
                ab.dwd_aus_ordner(ar)
            g = geaendert(pruefsummen(ab.eingaben(ar)), alte_summen(prot.parent))
        except SystemExit as e:
            zeile("fehlt", f"{kl['name']}: {e}")
            continue
        zeile("veraltet" if g else "ok", f"{kl['name']}: Messreihe {prot.name}, Tag {kl.get('tag')}"
              + (f"; seit dem Bau geändert: {', '.join(g)}" if g else ""))


def klima_schritt(r: dict, trocken: bool) -> int:
    import antrieb_bauen as ab
    rc, gesehen = 0, set()
    for kl in r["klima"]:
        if kl["art"] == "ideal":
            print(f"{kl['name']}: Meteo-Profil {kl.get('profil', 'heisser_tag')} (Weboberfläche), nichts zu bauen")
            continue
        if kl.get("reihe"):
            print(f"{kl['name']}: fertige Messreihe {kl['reihe']} (reihe_bauen.py), nichts zu bauen")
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
        if kl.get("wind_min") is not None:                 # Mindestwind des Falls statt dem der Reihe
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
    print(f"Fälle: (Basis + {len(r['varianten'])} Varianten) x {len(r['klima'])} Klima x {len(r['rechnung'])} "
          f"Rechnungen = {len(faelle(r))}; Batch {r['batch']}")
    if not bf:
        zeile("fehlt", "Batch nicht angelegt; Schritt: faelle")
    kl_art = {k["name"]: k["art"] for k in r["klima"]}
    eingeschraenkt = False
    for f in faelle(r):
        fall, st = bf.get((f["szenario"], f["klima"], f["rechnung"]), ("–", "fehlt"))
        nur_kennwerte = kl_art[f["klima"]] == "messung" and f["einstellungen"].get("modus") == "oberflaeche"
        eingeschraenkt |= nur_kennwerte
        zeile(st, f"{f['szenario']:14s} {f['klima']:20s} {f['rechnung']:22s} {fall}" + (" *" if nur_kennwerte else ""))
    if eingeschraenkt:
        # PALM 25.10.1: im Vorlauf bei external immer clear-sky (radiation_model_mod.f90, Z. 1641–1646, 3398–3403)
        print("  * Messung im Oberflächenmodus: nur die Tageskennwerte wirken (Min/Max), Strahlung wolkenlos;\n"
              "    gemessene Strahlung und Stundenwerte erst in der LES (docs/palm/methode-les-tagesgang.md, 4.5)")
    return bf


def vergleich_status(r: dict, bf: dict) -> None:
    print("Vergleiche (Variante gegen Basis, gleiche Klimabedingung und Rechnung)")
    if not r["varianten"]:
        zeile("–", "keine Varianten")
    for v, kl, re_ in product(r["varianten"], r["klima"], r["rechnung"]):
        a, b = bf.get((v, kl["name"], re_)), bf.get((BASIS, kl["name"], re_))
        bereit = a and b and a[1] == b[1] == "fertig"
        zeile("bereit" if bereit else "wartet", f"{v} gegen {BASIS}, {kl['name']}, {re_}"
              + (f": Weboberfläche Fall {a[0]}, Vergleich {b[0]}" if bereit else ""))


def faelle_schritt(r: dict, trocken: bool, rechnung: str | None = None, klima: str | None = None,
                   szenario: str | None = None) -> int:
    auswahl = [f for f in faelle(r) if rechnung in (None, f["rechnung"]) and klima in (None, f["klima"])
               and szenario in (None, f["szenario"])]
    if not auswahl:
        raise SystemExit(f"keine Fälle mit Rechnung {rechnung!r} und Klima {klima!r}; im Projekt: Rechnungen "
                         f"{', '.join(r['rechnung'])}, Klima {', '.join(k['name'] for k in r['klima'])}")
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
            print(f"  fertig, übersprungen: {f['szenario']} {f['klima']} {f['rechnung']} ({fall})")
        elif st == "offen" and bt.laeuft(bname):
            print(f"  in Batch {bname} (läuft oder wartet), übersprungen: {f['szenario']} {f['klima']} {f['rechnung']}")
        elif st == "offen" and not (sp.k.batches / bname / "batch.pid").exists():      # nie gestartet
            print(f"  in Batch {bname} (angelegt, nicht gestartet), übersprungen: {f['szenario']} {f['klima']} "
                  f"{f['rechnung']}; dort starten")
        else:
            rest.append(f)
    if not rest:
        print("Alle ausgewählten Fälle sind fertig oder schon eingeplant; kein neuer Batch.")
        return 0
    from klimacheck_web.batch import MAX_EINTRAEGE
    if len(rest) > MAX_EINTRAEGE:                      # vor dem Anlegen, mit Hinweis statt Traceback
        raise SystemExit(f"{len(rest)} Fälle, ein Batch fasst höchstens {MAX_EINTRAEGE}. Mit --szenario, --klima und "
                         f"--rechnung eingrenzen (Klima: {', '.join(k['name'] for k in r['klima'])}; Rechnungen: "
                         f"{', '.join(r['rechnung'])}); Aufrufe je Studie in docs/studien.md, Abschnitt 5.")
    n = 1
    while (sp.k.batches / batchname(r, teil, n)).exists():
        n += 1
    name = batchname(r, teil, n)
    d = {"name": name, "standort": r["name"], "notiz": f"Projekt {r['name']}" + (f", nur {teil}" if teil else "")
         + (f", Durchgang {n}" if n > 1 else ""),
         "eintraege": [{"szenario": f["szenario"], "einstellungen": f["einstellungen"]} for f in rest]}
    auswahl = rest
    print(f"Batch {d['name']}: {len(d['eintraege'])} Fälle")
    for f in auswahl:
        print(f"  {f['szenario']:14s} {f['klima']:20s} {f['rechnung']}")
    if trocken:
        print("trocken: nichts angelegt. Ohne Projektläufer: python3 -m klimacheck_web.batch anlegen <datei.json> mit\n"
              + json.dumps(d, ensure_ascii=False, indent=1))
        return 0
    st = bt.anlegen(d["name"], d["standort"], d["eintraege"], d["notiz"])
    print(f"angelegt: {st['skript']}\nstarten, wenn die Pipeline frei ist: {st['start_befehl']}\n"
          f"oder in der Weboberfläche, Batch {d['name']}")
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
        zeile("fehlt", "kein Fall mit Ausgabe; erst rechnen (Schritt faelle)")
        return 1
    for fall, vg, z in auftraege:
        zeile("export", f"{fall}" + (f" − {vg}" if vg else "") + f" → {z}")
        if not trocken:
            exportieren(sp, fall, z, vg)
    print("In QGIS: Ebene hinzufügen → Raster, die .tif-Dateien wählen; die Stile (.qml) kommen mit.")
    return 0


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("projekt", help="Name oder Pfad zur projekt.json")
    a.add_argument("schritt", nargs="?", default="status", choices=SCHRITTE)
    a.add_argument("--trocken", action="store_true")
    a.add_argument("--rechnung", help="faelle: nur diese Rechnung (Batch <batch>_<rechnung>), z. B. erst die kurzen "
                   "Oberflächenläufe")
    a.add_argument("--klima", help="faelle: nur diese Klimabedingung, z. B. messung_20260627")
    a.add_argument("--szenario", help="faelle: nur dieses Szenario (ist oder eine Variante), z. B. für Rauschläufe")
    o, rest = a.parse_known_args(argv)
    if rest and o.schritt not in STANDORT_SCHRITTE:
        a.error(f"unbekannte Angaben: {' '.join(rest)}")
    r = lies(o.projekt, voll=o.schritt not in STANDORT_SCHRITTE + ("basis",))
    print(f"Projekt {r['name']} ({r['_ordner']}): {r.get('titel', '')}")
    if o.schritt in ("status", "vergleich"):
        sp = speicher()
        if o.schritt == "status":
            basis_status(r, sp)
            klima_status(r, sp)
            print(f"Rechnungen: {', '.join(r['rechnung'])}")
            bf = faelle_status(r, sp)
        else:
            bf = batch_faelle(r, sp)
        vergleich_status(r, bf)
        if o.schritt == "status":
            ex = Path(r["_ordner"]) / "export"
            print(f"Export nach QGIS: {len([d for d in ex.iterdir() if d.is_dir()]) if ex.is_dir() else 0} Ordner in {ex} "
                  "(Schritt: export)")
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
