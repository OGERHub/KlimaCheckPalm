"""Lauf- und Vergleichsbericht eines PALM-Falls (docs/auswertung-konzept.md).

    python -m klimacheck_web.bericht <fall> [--jobs <KC_JOBS>]
    python -m klimacheck_web.bericht <fall_ist> --vergleich <fall_soll> [--jobs <KC_JOBS>]
    python -m klimacheck_web.bericht <fall>|alle --fassung2     zweite Fassung für ältere Läufe (laufmappe.py)

Schreibt einmalig in den Jobordner und überschreibt nie:
  <fall>_bericht.html            Bericht zum Lesen (Steckbrief, Eingaben und Herkunft, Materialgrundlagen,
                                 Szenario, Antrieb, Ausgaben, PALM-Anpassungen,
                                 PALM-Namelist und Kopf, Rechenzeit, Kennzahlen im Untersuchungsgebiet, Prüfsummen,
                                 Grenzen)
  <fall>_bericht.json            dieselben Angaben maschinenlesbar (Datenpaket)
  <fall>_bericht.sha256          Prüfsummen von HTML und JSON
Vergleich: vergleich/<ist>__<soll>_ist_minus_soll.html/.json/.sha256 im Jobordner des Ist-Laufs.

Manipulation erkennbar, nicht verhindert: Bericht und JSON enthalten die SHA-256 aller Eingaben, Ausgaben und
Protokolle des Laufs; die .sha256-Datei die des Berichts selbst. Wer eine Datei ändert, bricht die Kette.
Kennzahlen brauchen netCDF4 (venv); fehlt es, steht der Grund im Bericht und der Rest wird trotzdem geschrieben.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

_CORE = Path(__file__).resolve().parents[2] / "core"      # klimacheck_core ohne gesetzten PYTHONPATH
if _CORE.is_dir() and str(_CORE) not in sys.path:
    sys.path.insert(0, str(_CORE))

UTCI_KLASSEN = [(-1e9, 9, "keine/leichte Kältebelastung und darunter"), (9, 26, "keine thermische Belastung"),
                (26, 32, "mäßige Wärmebelastung"), (32, 38, "starke Wärmebelastung"),
                (38, 46, "sehr starke Wärmebelastung"), (46, 1e9, "extreme Wärmebelastung")]
KENN_GROESSEN = ("utci", "bio_mrt", "ta2m", "theta", "wind", "tsurf")
GRENZEN = [
    "Bodenfeuchte: Startwert 0,25 m³/m³ in allen Schichten, keine Messung (docs/palm/antrieb-wege.md, 2.4).",
    "Materialien und Vegetation sind Zuordnungen aus Kartierung und Katalog, keine Messungen.",
    "Oberflächenmodus: Luft und Wind sind vorgegeben, nur Strahlung und Oberflächen werden gerechnet; "
    "Ergebnisse nur relativ zwischen Varianten deuten.",
    "Kennzahlen gelten für das Untersuchungsgebiet (Kern ohne Puffer) und die Ausgabehöhe der jeweiligen Größe.",
]


from klimacheck_core.ablage import sha256  # noqa: E402  (eine Stelle für Prüfsummen)
from klimacheck_core.meldungen import Meldung  # noqa: E402


def _lesen(p: Path) -> str | None:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def pruefsummen(job: Path, fall: str) -> dict[str, str]:
    """SHA-256 aller Lauf-Dateien (ohne Berichte, Vergleiche und Notiz), Pfade relativ zum Jobordner."""
    aus = {}
    for p in sorted(job.rglob("*")):
        r = p.relative_to(job).as_posix()
        if (not p.is_file() or r.startswith("vergleich/") or "_bericht." in p.name or p.suffix == ".pid"
                or re.match(rf"{re.escape(fall)}_bericht_v\d+\.", p.name)
                or p.name == f"{fall}_notiz.md" or p.name.endswith("_notiz.md.tmp")):   # Notiz bleibt änderbar
            continue
        aus[r] = sha256(p)
    return aus


def rechenzeit_s(text: str | None) -> float | None:
    m = re.search(r"^\s*total\s+([\d.]+)", text or "", re.M)
    return float(m.group(1)) if m else None


def palm_version(text: str | None) -> str | None:
    m = re.search(r"\*\s*(PALM\s+[\w.\-]+)", text or "")
    return m.group(1) if m else None


def statistik(f: np.ndarray) -> dict:
    v = f[np.isfinite(f)]
    if v.size == 0:
        return {"zellen": 0}
    q = np.percentile(v, [5, 50, 95])
    return {"zellen": int(v.size), "min": float(v.min()), "p5": float(q[0]), "mittel": float(v.mean()),
            "median": float(q[1]), "p95": float(q[2]), "max": float(v.max())}


def utci_anteile(f: np.ndarray) -> dict[str, float]:
    v = f[np.isfinite(f)]
    return {name: (float(((v >= lo) & (v < hi)).mean()) if v.size else 0.0) for lo, hi, name in UTCI_KLASSEN}


def ortszeit_null(fj: dict) -> float:
    """Ortszeit (h) der Modellzeit 0 wie in export.py und server.py."""
    return float(fj.get("zeit_null_ortszeit", (fj.get("les_ortszeit") or [0])[0]))


def kennzahlen(job: Path, fall: str) -> dict:
    """Kennzahlen je Größe und Ausgabezeit im Untersuchungsgebiet; {"fehler": ...} ohne netCDF4."""
    try:
        from . import ergebnisse as e
        m = e.meta(job, fall)
    except Exception as ex:                                     # noqa: BLE001
        return {"fehler": f"{type(ex).__name__}: {ex}"}
    try:
        t0 = ortszeit_null(json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        t0 = 0.0
    aus = {"groessen": {}, "felder": {}, "ortszeit_null_h": t0}
    for g in KENN_GROESSEN:
        if g not in m["groessen"]:
            continue
        art = m["art"][g]
        zeiten = m["zeiten"].get(art, [])
        reihe, felder = [], [None] * len(zeiten)
        for i in range(len(zeiten)):
            try:
                f, t = e.feld(job, fall, g, i)
            except Exception as ex:                             # noqa: BLE001
                reihe.append({"index": i, "fehler": str(ex)}); continue
            s = dict(statistik(f), index=i, zeit_s=t, ortszeit_h=(t0 + t / 3600.0) % 24)
            if g == "utci":
                s["klassen"] = utci_anteile(f)
            reihe.append(s)
            felder[i] = f
        aus["groessen"][g] = {"text": m["groessen"][g], "art": art, "zeiten": reihe}
        aus["felder"][g] = felder                               # nur für den Vergleich, nicht ins JSON
    return aus


def unterschiede(ka: dict, kb: dict, *, raum_a: dict, raum_b: dict) -> dict:
    """Ist (A) − Soll (B) je gemeinsamer Größe und Ausgabeindex."""
    from .ergebnisse import pruefe_vergleichsgitter

    aus = {}
    for g in ka.get("groessen", {}):
        if g not in kb.get("groessen", {}):
            continue
        za, zb = ka["groessen"][g]["zeiten"], kb["groessen"][g]["zeiten"]
        fa, fb = ka["felder"][g], kb["felder"][g]
        reihe = []
        for i, (a, b) in enumerate(zip(za, zb)):
            if "mittel" not in a or "mittel" not in b:
                continue
            pruefe_vergleichsgitter(raum_a, fa[i].shape, raum_b, fb[i].shape)
            r = {"index": i, "zeit_a_s": a["zeit_s"], "zeit_b_s": b["zeit_s"],
                 "ortszeit_h": a.get("ortszeit_h"), "plan_local_time_h": b.get("ortszeit_h"),
                 "d_mittel": a["mittel"] - b["mittel"],
                 "d_p95": a["p95"] - b["p95"], "d_max": a["max"] - b["max"]}
            d = fa[i] - fb[i]
            r["zelle"] = statistik(d)
            v = d[np.isfinite(d)]
            r["anteil_kuehler_1K"] = float((v >= 1).mean()) if v.size else None
            r["anteil_waermer_1K"] = float((v <= -1).mean()) if v.size else None
            reihe.append(r)
        aus[g] = reihe
    return aus


def lauf(job: Path, fall: str) -> dict:
    """Alle Angaben eines Laufs ohne Felder (für JSON und HTML)."""
    from .sprachmodul import fallanpassungstexte

    def js(p):
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
    mon = job / "MONITORING"
    header, parin, cpu = (_lesen(mon / f"{fall}_{n}.000") for n in ("header", "parin", "cpu"))
    fj = js(job / f"{fall}_fall.json") or {}
    return {
        "fall": fall, "job": str(job), "fertig": (job / "FERTIG").exists(),
        "fall_json": fj, "antrieb_json": js(job / f"{fall}_antrieb.json"),
        "szenario": js(job / f"{fall}_szenario.json"),
        "szenario_paket": js(job / f"{fall}_szenario_paket" / "paket.json"),
        "palm_version": palm_version(header), "rechenzeit_s": rechenzeit_s(cpu),
        "palm_parin": parin, "palm_header": header,
        "palm_anpassungen": fallanpassungstexte(fj),
        "pruefsummen": pruefsummen(job, fall),
    }


# --- HTML ---------------------------------------------------------------------------------------------------
STIL = """body{font:14px/1.45 system-ui,sans-serif;max-width:1100px;margin:2em auto;padding:0 1em;color:#222}
h1{font-size:1.5em}h2{border-bottom:1px solid #ccc;margin-top:2em}table{border-collapse:collapse;margin:.5em 0}
td,th{border:1px solid #ccc;padding:2px 6px;text-align:left;vertical-align:top}th{background:#f2f2f2}
td.z{text-align:right;font-variant-numeric:tabular-nums}pre{background:#f7f7f7;padding:.6em;overflow:auto;
font-size:12px;max-height:30em}.warn{background:#fff3cd;border:1px solid #e0c060;padding:.5em}
code{font-size:12px}details{margin:.5em 0}"""


def _e(x) -> str:
    return html.escape("" if x is None else str(x))


def _z(x, n=2) -> str:
    return f"{x:.{n}f}" if isinstance(x, (int, float)) and x is not None else _e(x)


def _tabelle(kopf: list[str], zeilen: list[list], zahl: set[int] = frozenset()) -> str:
    h = "<tr>" + "".join(f"<th>{_e(k)}</th>" for k in kopf) + "</tr>"
    z = "".join("<tr>" + "".join(f'<td class="z">{_z(c)}</td>' if i in zahl else f"<td>{_e(c)}</td>"
                                 for i, c in enumerate(r)) + "</tr>" for r in zeilen)
    return f"<table>{h}{z}</table>"


def _kv(d: dict) -> str:
    return _tabelle(["Feld", "Wert"], [[k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v]
                                       for k, v in d.items()])


def _kenn_html(k: dict, modus: str | None = None) -> str:
    if "fehler" in k:
        return f'<p class="warn">Kennzahlen nicht berechnet: {_e(k["fehler"])}</p>'
    t = []
    if modus == "oberflaeche":
        t.append('<p class="warn">Oberflächenmodus: Luft und Wind sind vorgegeben, nicht berechnet. Θ zeigt die '
                 'Vorgabe der untersten Höhe. Die 2-m- und 10-m-Diagnosen von PALM (theta_2m*, ta_2m*, qv_2m*, '
                 'wspeed_10m*) bleiben im Vorlauf auf dem Anfangsprofil und fehlen deshalb hier '
                 '(ergebnisse.OFL_ANFANGSWERT). Aussagekräftig sind T_mrt, Oberflächentemperatur und UTCI relativ '
                 'zwischen Varianten.</p>')
    for g, d in k["groessen"].items():
        zeilen = [[z["index"], z.get("ortszeit_h"), z.get("zellen"), z.get("min"), z.get("p5"), z.get("mittel"),
                   z.get("median"), z.get("p95"), z.get("max")] for z in d["zeiten"]]
        t.append(f"<h3>{_e(d['text'])}</h3>" + _tabelle(
            ["Nr", "Ortszeit (h)", "Zellen", "Min", "P5", "Mittel", "Median", "P95", "Max"], zeilen, {1, 3, 4, 5, 6, 7, 8}))
        if g == "utci":
            namen = [n for *_, n in UTCI_KLASSEN]
            zeilen = [[z["index"], z.get("ortszeit_h")] + [100 * z.get("klassen", {}).get(n, 0) for n in namen]
                      for z in d["zeiten"] if "klassen" in z]
            t.append("<p>UTCI-Klassen, Anteil der Zellen in %</p>" +
                     _tabelle(["Nr", "Ortszeit (h)"] + namen, zeilen, set(range(1, 2 + len(namen)))))
    return "".join(t) or "<p>Keine Kenngrößen in der Ausgabe gefunden.</p>"


def _lauf_html(L: dict, einschub: str = "") -> str:
    fj = L["fall_json"]
    steck = {k: fj.get(k) for k in ("standort", "standort_id", "szenario_name", "antrieb_name", "modus", "batch",
                                    "origin_utc", "les_ortszeit", "dx_m", "zellen", "gitter", "ensemble")}
    steck.update({"PALM": L["palm_version"], "Rechenzeit (h)": round(L["rechenzeit_s"] / 3600, 2)
                  if L["rechenzeit_s"] else None, "fertig": L["fertig"]})
    anp = L["palm_anpassungen"]
    teile = [f"<h2 id=\"steckbrief\">Steckbrief</h2>{_kv(steck)}",
             "<h2>PALM-Anpassungen</h2>" + ('<div class="warn"><ul>' + "".join(f"<li>{_e(a)}</li>" for a in anp)
                                            + "</ul></div>" if anp else "<p>Keine.</p>"), einschub]
    sz = L["szenario"] or {}
    mass = sz.get("massnahmen", [])
    teile.append("<h2 id=\"szenario\">Szenario</h2>" + (_tabelle(["Nr", "Typ", "Angaben"], [[i, m.get("typ"), json.dumps(
        {k: v for k, v in m.items() if k != "typ"}, ensure_ascii=False)] for i, m in enumerate(mass, 1)])
        if mass else "<p>Keine Maßnahmen (Bestand).</p>"))
    if fj.get("szenario_bericht"):
        teile.append("<details><summary>Umsetzungsbericht der Maßnahmen</summary><pre>" +
                     _e(json.dumps(fj["szenario_bericht"], ensure_ascii=False, indent=1)) + "</pre></details>")
    p = L["szenario_paket"]
    teile.append("<p>Szenario-Paket (GIS-Fassung): " + (f"<code>{_e(fj.get('fall'))}_szenario_paket/</code>, "
                 f"Szenario-SHA-256 <code>{_e(p.get('szenario_sha256'))}</code>" if p else "nicht vorhanden") + "</p>")
    teile.append("<h2 id=\"antrieb\">Antrieb</h2>" + _kv(fj.get("antrieb") or {}) +
                 ("<details><summary>Antriebsdatei</summary><pre>" + _e(json.dumps(L["antrieb_json"],
                  ensure_ascii=False, indent=1)) + "</pre></details>" if L["antrieb_json"] else ""))
    teile.append("<h2>Alle Fallangaben</h2><details><summary>fall.json</summary><pre>" +
                 _e(json.dumps(fj, ensure_ascii=False, indent=1)) + "</pre></details>")
    teile.append("<h2>PALM-Parameter</h2><details open><summary>Namelist wie von PALM gelesen (parin)</summary><pre>"
                 + _e(L["palm_parin"] or "fehlt") + "</pre></details><details><summary>PALM-Kopf (header)</summary><pre>"
                 + _e(L["palm_header"] or "fehlt") + "</pre></details>")
    return "".join(teile)


def _seite(titel: str, inhalt: str, meta: dict, vorspann: str = "") -> str:
    return (f"<!DOCTYPE html><html lang=\"de\"><head><meta charset=\"utf-8\"><title>{_e(titel)}</title>"
            f"<style>{STIL}</style></head><body><h1>{_e(titel)}</h1><p>Erstellt {_e(meta['erstellt'])} mit "
            f"<code>{_e(meta['werkzeug'])}</code>, Code-Stand <code>{_e(meta['code_stand'])}</code>. "
            "Einmalig geschrieben; die Prüfsummen unten und in der .sha256-Datei machen Änderungen erkennbar.</p>"
            f"{vorspann}{inhalt}</body></html>\n")


INHALT = [("steckbrief", "Steckbrief"), ("eingaben", "Eingaben und Herkunft"), ("material", "Materialgrundlagen"),
          ("szenario", "Szenario"), ("antrieb", "Antrieb"), ("kennzahlen", "Kennzahlen"), ("ausgaben", "Ausgaben"),
          ("grenzen", "Grenzen"), ("pruefsummen", "Prüfsummen")]


def _pruef_html(L: dict) -> str:
    return (f"<details><summary>{len(L['pruefsummen'])} Dateien von {_e(L['fall'])}</summary>" +
            _tabelle(["Datei", "SHA-256"], [[k, v] for k, v in L["pruefsummen"].items()]) + "</details>")


def _meta() -> dict:
    from klimacheck_core.szenario_paket import code_stand
    return {"erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "werkzeug": "klimacheck_web.bericht", "code_stand": code_stand()}


def _schreiben(ziel: Path, name: str, html_text: str, daten: dict) -> list[Path]:
    h, j, s = ziel / f"{name}.html", ziel / f"{name}.json", ziel / f"{name}.sha256"
    for p in (h, j, s):
        if p.exists():
            raise FileExistsError(f"{p} gibt es schon; Berichte werden nie überschrieben")
    ziel.mkdir(parents=True, exist_ok=True)
    h.write_text(html_text, encoding="utf-8")
    j.write_text(json.dumps(daten, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    s.write_text(f"{sha256(h)}  {h.name}\n{sha256(j)}  {j.name}\n", encoding="utf-8")
    return [h, j, s]


def _ohne_felder(k: dict) -> dict:
    return {kk: vv for kk, vv in k.items() if kk != "felder"}


def bericht(job: Path, fall: str, fassung: int = 1) -> list[Path]:
    """Laufbericht. fassung=2: zweite Fassung <fall>_bericht_v2.* neben einer vorhandenen ersten (ältere Läufe,
    ergänzt um Eingaben, Materialgrundlagen und Ausgaben); die erste bleibt unverändert."""
    from .laufmappe import abschnitte
    L, k, meta = lauf(job, fall), kennzahlen(job, fall), _meta()
    mappe_html, mappe = abschnitte(job, fall, L["fall_json"], L["szenario"])
    inhalt = (_lauf_html(L, mappe_html) + "<h2 id=\"kennzahlen\">Kennzahlen im Untersuchungsgebiet</h2>" +
              _kenn_html(k, L["fall_json"].get("modus")) +
              "<h2 id=\"grenzen\">Grenzen</h2><ul>" + "".join(f"<li>{_e(g)}</li>" for g in GRENZEN) + "</ul>" +
              "<h2 id=\"pruefsummen\">Prüfsummen</h2>" + _pruef_html(L))
    # Ausgaben gehören inhaltlich nach den Kennzahlen: aus dem Einschub dorthin verschieben
    a = inhalt.find('<h2 id="ausgaben">')
    if a >= 0:
        b = inhalt.find("<h2", a + 4)
        teil = inhalt[a:b]
        inhalt = inhalt[:a] + inhalt[b:]
        g = inhalt.find('<h2 id="grenzen">')
        inhalt = inhalt[:g] + teil + inhalt[g:]
    vorspann = ("<p><b>Inhalt:</b> " + " · ".join(f'<a href="#{i}">{_e(t)}</a>' for i, t in INHALT) + "</p>")
    if fassung == 2:
        vorspann = (f'<p class="warn">Zweite Fassung für einen älteren Lauf, ergänzt um Eingaben und Herkunft, '
                    f'Materialgrundlagen und Ausgaben. Die erste Fassung <code>{_e(fall)}_bericht.html</code> bleibt '
                    "unverändert; Kennzahlen und Prüfsummen sind hier neu berechnet.</p>") + vorspann
    daten = dict(meta, fassung=fassung, lauf={kk: vv for kk, vv in L.items() if kk not in ("palm_header",)},
                 mappe=mappe, kennzahlen=_ohne_felder(k), grenzen=GRENZEN)
    name = f"{fall}_bericht" if fassung == 1 else f"{fall}_bericht_v{fassung}"
    return _schreiben(job, name, _seite(f"Laufbericht {fall}", inhalt, meta, vorspann), daten)


def zweite_fassung(job: Path, fall: str, daten_ordner: Path | None = None) -> dict:
    """Zweite Fassung für einen Lauf mit erster Fassung; liegt er schon in der Ablage, dorthin mitkopieren
    (nicht in ablage.json, die nur den Stand beim Ablegen belegt)."""
    import shutil
    if not (job / f"{fall}_bericht.json").exists():
        return {"fall": fall, "status": "keine erste Fassung; regulär beim Ablegen"}
    if (job / f"{fall}_bericht_v2.json").exists():
        dateien = [job / f"{fall}_bericht_v2.{n}" for n in ("html", "json", "sha256")]
        status = "schon vorhanden"
    else:
        dateien, status = bericht(job, fall, fassung=2), "geschrieben"
    if daten_ordner is not None:
        from .ablegen import ziel_ordner
        z = ziel_ordner(daten_ordner, job, fall)
        if z.is_dir():
            for p in dateien:
                if not (z / p.name).exists():
                    shutil.copy2(p, z / p.name)
    return {"fall": fall, "status": status}


def vergleich(job_a: Path, fall_a: str, job_b: Path, fall_b: str) -> list[Path]:
    from . import ergebnisse

    raum_a, raum_b = ergebnisse.raumbezug(job_a, fall_a), ergebnisse.raumbezug(job_b, fall_b)
    ergebnisse.pruefe_vergleichsgitter(raum_a, None, raum_b, None)
    La, Lb, meta = lauf(job_a, fall_a), lauf(job_b, fall_b), _meta()
    ka, kb = kennzahlen(job_a, fall_a), kennzahlen(job_b, fall_b)
    d = unterschiede(ka, kb, raum_a=raum_a, raum_b=raum_b) if "fehler" not in ka and "fehler" not in kb else {}
    fa, fb = La["fall_json"], Lb["fall_json"]
    gleich = ["standort_id", "antrieb_name", "modus", "dx_m", "zellen", "gitter", "origin_utc", "les_ortszeit"]
    zeilen = [[k, fa.get(k), fb.get(k), "ja" if fa.get(k) == fb.get(k) else "NEIN"] for k in gleich]
    teile = ["<h2>Vergleichbarkeit</h2>"
             f"<p>Ist: <code>{_e(fall_a)}</code> · Soll: <code>{_e(fall_b)}</code></p>"
             "<p>Alle Differenzen sind Ist − Soll. Positive Temperaturdifferenzen bedeuten Abkühlung im Soll. "
             "Die Ausgaben werden nach Index gepaart. Die Ortszeiten stehen für beide Läufe in der Tabelle. "
             "Differenzen setzen gleiche Rasterform, Koordinatenreferenz und affine Rastertransformation voraus. "
             "Für eine Aussage zur Maßnahmenwirkung müssen die Ausgabezeiten und die übrigen "
             "Rechenbedingungen übereinstimmen.</p>"
             + _tabelle(["Feld", "Ist", "Soll", "gleich"], zeilen)]
    for g, reihe in d.items():
        z = [[r["index"], r["ortszeit_h"], r["plan_local_time_h"], r["d_mittel"], r["d_p95"], r["d_max"],
              r["zelle"].get("min") if isinstance(r["zelle"], dict) else r["zelle"],
              r["zelle"].get("max") if isinstance(r["zelle"], dict) else None,
              100 * r["anteil_kuehler_1K"] if r.get("anteil_kuehler_1K") is not None else None,
              100 * r["anteil_waermer_1K"] if r.get("anteil_waermer_1K") is not None else None] for r in reihe]
        teile.append(f"<h3>{_e(ka['groessen'][g]['text'])}: Ist − Soll</h3>" + _tabelle(
            ["Nr", "Ortszeit Ist (h)", "Ortszeit Soll (h)", "Δ Mittel", "Δ P95", "Δ Max",
             "Zelle Δ min", "Zelle Δ max", "% Δ ≥ +1", "% Δ ≤ −1"],
            z, set(range(1, 10))))
    if not d:
        teile.append('<p class="warn">Keine Unterschiede berechnet: ' + _e(ka.get("fehler") or kb.get("fehler")
                                                                          or "keine gemeinsamen Größen") + "</p>")
    teile += [f"<h2>Ist: {_e(fall_a)}</h2>" + _lauf_html(La) + _kenn_html(ka, fa.get("modus")),
              f"<h2>Soll: {_e(fall_b)}</h2>" + _lauf_html(Lb) + _kenn_html(kb, fb.get("modus")),
              "<h2>Grenzen</h2><ul>" + "".join(f"<li>{_e(g)}</li>" for g in GRENZEN) + "</ul>",
              "<h2>Prüfsummen</h2>" + _pruef_html(La) + _pruef_html(Lb)]
    vergleichsdaten = {"baseline_case": fall_a, "plan_case": fall_b,
                      "direction": "baseline_minus_plan", "time_pairing": "output_index"}
    daten = dict(meta, comparison=vergleichsdaten, a={kk: vv for kk, vv in La.items() if kk != "palm_header"},
                 b={kk: vv for kk, vv in Lb.items() if kk != "palm_header"},
                 kennzahlen_a=_ohne_felder(ka), kennzahlen_b=_ohne_felder(kb), unterschiede=d, grenzen=GRENZEN)
    return _schreiben(job_a / "vergleich", f"{fall_a}__{fall_b}_ist_minus_soll",
                      _seite(f"Vergleich Ist − Soll: {fall_a} − {fall_b}", "".join(teile), meta), daten)


def main(argv=None) -> int:
    from . import sprachmodul
    sprache = sprachmodul.argv_sprache(argv)

    def text(key, **params):
        return sprachmodul.text(f"cli.report.{key}", params, sprache)
    ap = argparse.ArgumentParser(description=text("description"))
    ap.add_argument("fall", metavar="FALL", help=text("case"))
    ap.add_argument("--vergleich", metavar="FALL_SOLL", help=text("comparison"))
    ap.add_argument("--jobs", type=Path, help=text("jobs"))
    ap.add_argument("--fassung2", action="store_true", help=text("version2"))
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    a = ap.parse_args(argv)
    if a.jobs is None:
        from klimacheck_core import ablage
        a.jobs = ablage.jobs()
    if a.fassung2:
        from klimacheck_core import ablage
        try:
            daten = ablage.wurzel()
        except Exception:                                        # noqa: BLE001
            daten = None
        faelle = sorted(p.parent.name for p in a.jobs.glob("*/FERTIG")) if a.fall == "alle" else [a.fall]
        for f in faelle:
            try:
                print(zweite_fassung(a.jobs / f, f, daten))
            except Exception as e:                               # noqa: BLE001
                print({"fall": f, "status": text("error", error=f"{type(e).__name__}: {e}")})
        return 0
    ja = a.jobs / a.fall
    if not ja.is_dir():
        raise SystemExit(text("job_missing", path=str(ja)))
    try:
        if a.vergleich:
            jb = a.jobs / a.vergleich
            if not jb.is_dir():
                raise SystemExit(text("job_missing", path=str(jb)))
            dateien = vergleich(ja, a.fall, jb, a.vergleich)
        else:
            dateien = bericht(ja, a.fall)
    except (FileExistsError, Meldung) as e:
        raise SystemExit(str(e))
    for p in dateien:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
