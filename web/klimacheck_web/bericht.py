"""Lauf- und Vergleichsbericht eines PALM-Falls (docs/auswertung-konzept.md).

    python -m klimacheck_web.bericht <fall> [--jobs <KC_JOBS>]
    python -m klimacheck_web.bericht <basis> --vergleich <szenario> [--jobs <KC_JOBS>]
    python -m klimacheck_web.bericht <fall>|alle --fassung2     zweite Fassung für ältere Läufe (laufmappe.py)

Schreibt einmalig in den Jobordner und überschreibt nie:
  <fall>_bericht.html            Bericht zum Lesen (Steckbrief, Eingaben und Herkunft, Materialgrundlagen,
                                 Szenario, Antrieb, Ausgaben, PALM-Anpassungen,
                                 PALM-Namelist und Kopf, Rechenzeit, Kennzahlen im Untersuchungsgebiet, Prüfsummen,
                                 Grenzen)
  <fall>_bericht.json            dieselben Angaben maschinenlesbar (Datenpaket)
  <fall>_bericht.sha256          Prüfsummen von HTML und JSON
Vergleich: vergleich/<basis>__<szenario>_vergleich.{de.html,en.html,json,sha256} im Jobordner des Basislaufs.

Manipulation erkennbar, nicht verhindert: Bericht und JSON enthalten die SHA-256 aller Eingaben, Ausgaben und
Protokolle des Laufs; die .sha256-Datei die des Berichts selbst. Wer eine Datei ändert, bricht die Kette.
Kennzahlen brauchen netCDF4 (venv); fehlt es, steht der Grund im Bericht und der Rest wird trotzdem geschrieben.
"""
from __future__ import annotations

import argparse
import bisect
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
    # B19 (creu 28.12.2026): Bodenfeuchte aus fall.json des Laufs (grenzen_lauf), nicht mehr fest 0,25
    "Materialien und Vegetation sind Zuordnungen aus Kartierung und Katalog, keine Messungen.",
    "Oberflächenmodus: Luft und Wind sind vorgegeben. Oberflächentemperatur, mittlere Strahlungstemperatur und UTCI "
    "gelten unter diesen Bedingungen. Die Messgüte vor Ort ist gesondert zu prüfen.",
    "Kennzahlen gelten für das Untersuchungsgebiet (Kern ohne Puffer) und die Ausgabehöhe der jeweiligen Größe.",
]


from klimacheck_core.ablage import sha256  # noqa: E402  (eine Stelle für Prüfsummen)


def bodenfeuchte_text(fj: dict, sprache: str = "de") -> str:
    """Startfeuchte des Falls aus fall.json (boden, boden.anfangszustand): gerechnete Werte je Schicht, bei
    Begrenzung auf die Sättigung auch die eingegebenen; alte Fälle ohne Angabe: „nicht gespeichert“ (B19)."""
    from . import sprachmodul
    t = lambda key, **p: sprachmodul.text(f"comparison_report.{key}", p, sprache)
    boden = (fj or {}).get("boden") or {}
    werte = boden.get("feuchte_gerechnet_m3m3") or boden.get("feuchte_m3m3")
    if not werte:
        return t("soil_moisture_not_stored")
    zahl = (lambda x: f"{float(x):g}".replace(".", ",")) if sprache == "de" else (lambda x: f"{float(x):g}")
    trenner = "; " if sprache == "de" else ", "

    def liste(w):
        return (t("soil_moisture_uniform", value=zahl(w[0])) if len(set(w)) == 1
                else t("soil_moisture_layers", values=trenner.join(zahl(x) for x in w)))
    text = liste(werte)
    if boden.get("feuchte_begrenzt") and boden.get("feuchte_m3m3"):
        text = t("soil_moisture_capped", value=text, entered=liste(boden["feuchte_m3m3"]))
    if boden.get("feuchte_gerechnet_m3m3") and boden.get("bodentyp") is not None:
        text = t("soil_moisture_reference", value=text, soil_type=boden["bodentyp"])
    return text


def grenzen_lauf(fj: dict) -> list[str]:
    """Grenzen des Laufberichts (deutsch), Bodenfeuchte aus dem Fall (B19)."""
    from . import sprachmodul
    return [sprachmodul.text("comparison_report.limit.soil_moisture_run", {"value": bodenfeuchte_text(fj, "de")}, "de"),
            *GRENZEN]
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
            if (hoehe := e.feldhoehe_m(job, fall, g, t)) is not None:
                s["hoehe_m"] = hoehe                             # B18: Höhe der zur Zeit verwendeten Quelle
            if g == "utci":
                s["klassen"] = utci_anteile(f)
            reihe.append(s)
            felder[i] = f
        titel = e.lauftitel(job, fall, g, [z["zeit_s"] for z in reihe if "zeit_s" in z])
        aus["groessen"][g] = {"text": titel or m["groessen"][g], "art": art, "zeiten": reihe}
        aus["felder"][g] = felder                               # nur für den Vergleich, nicht ins JSON
    return aus


def zeitpaare(ha: list[float | None], hb: list[float | None], toleranz_s: float) -> list[tuple[int, int]]:
    """Paare (i, j) nach Ortszeit (h, ohne Modulo 24): ein Paar nur, wenn i und j gegenseitig die nächste Ausgabe
    sind (bei Gleichstand die frühere) und höchstens ``toleranz_s`` auseinanderliegen (creu 28.12.2026,
    Nachbesserung N1). Jede Ausgabe höchstens einmal. None: keine Zeit, kein Paar. Dieselbe Funktion paart den
    QGIS-Export (export.exportieren)."""
    def naechste(ziel):
        werte = sorted({h for h in ziel if h is not None})
        erster: dict[float, int] = {}
        for k, h in enumerate(ziel):
            if h is not None:
                erster.setdefault(h, k)

        def finde(h):
            p = bisect.bisect_left(werte, h)
            return erster[min(werte[max(p - 1, 0):p + 1], key=lambda w: (round(abs(w - h) * 3600.0, 6), w))]
        return finde if werte else None
    zu_b, zu_a = naechste(hb), naechste(ha)
    if zu_a is None or zu_b is None:
        return []
    paare = []
    for i, h in enumerate(ha):
        if h is None:
            continue
        j = zu_b(h)
        if zu_a(hb[j]) == i and abs(hb[j] - h) * 3600.0 <= toleranz_s + 1e-8:
            paare.append((i, j))
    return paare


def _ortszeit_paarung(k: dict, z: dict) -> float | None:
    """Ortszeit (h) einer Ausgabe für die Paarung: ortszeit_null_h + zeit_s/3600, ohne Modulo 24 wie server.ergebnis."""
    if "mittel" not in z or not isinstance(z.get("zeit_s"), (int, float)):
        return None
    return float(k.get("ortszeit_null_h") or 0.0) + float(z["zeit_s"]) / 3600.0


def unterschiede(ka: dict, kb: dict, *, raum_a: dict, raum_b: dict, regel_a: dict | None = None,
                 regel_b: dict | None = None) -> dict:
    """Ist (A) − Soll (B) je gemeinsamer Größe und Paar gleicher Ortszeit (zeitpaare, Toleranz
    ergebnisse.VERGLEICHSTOLERANZ_S; creu 28.12.2026). Ausgaben ohne Partner bekommen keine Kennzahlen und stehen
    je Größe unter „ohne_partner“. Verschiedene Wind- oder Pufferregel oder verschiedene Tage der Läufe
    (DECISIONS W2/W3, 28.12.2026): Eintrag „hinweise“ ohne Sperre, bei gleichen Angaben keiner."""
    from .ergebnisse import VERGLEICHSTOLERANZ_S, pruefe_vergleichsgitter

    aus = {}
    hinweise = []
    ohne = {}
    for g in ka.get("groessen", {}):
        if g not in kb.get("groessen", {}):
            continue
        za, zb = ka["groessen"][g]["zeiten"], kb["groessen"][g]["zeiten"]
        fa, fb = ka["felder"][g], kb["felder"][g]
        ha, hb = [_ortszeit_paarung(ka, z) for z in za], [_ortszeit_paarung(kb, z) for z in zb]
        paare = zeitpaare(ha, hb, VERGLEICHSTOLERANZ_S)
        reihe = []
        for i, j in paare:
            a, b = za[i], zb[j]
            for h in pruefe_vergleichsgitter(raum_a, fa[i].shape, raum_b, fb[j].shape, regel_a=regel_a, regel_b=regel_b):
                if h not in hinweise:
                    hinweise.append(h)
            r = {"index_a": a.get("index", i), "index_b": b.get("index", j), "zeit_a_s": a["zeit_s"], "zeit_b_s": b["zeit_s"],
                 "ortszeit_h": a.get("ortszeit_h"), "scenario_local_time_h": b.get("ortszeit_h"),
                 **({"hoehe_a_m": a.get("hoehe_m"), "hoehe_b_m": b.get("hoehe_m")}
                    if a.get("hoehe_m") is not None or b.get("hoehe_m") is not None else {}),
                 "d_mittel": a["mittel"] - b["mittel"],
                 "d_p95": a["p95"] - b["p95"], "d_max": a["max"] - b["max"]}
            d = fa[i] - fb[j]
            r["zelle"] = statistik(d)
            v = d[np.isfinite(d)]
            r["anteil_kuehler_1K"] = float((v >= 1).mean()) if v.size else None
            r["anteil_waermer_1K"] = float((v <= -1).mean()) if v.size else None
            reihe.append(r)
        aus[g] = reihe
        gepaart_a, gepaart_b = {i for i, _ in paare}, {j for _, j in paare}
        rest_a = [{"index": za[i].get("index", i), "ortszeit_h": za[i].get("ortszeit_h")}
                  for i, h in enumerate(ha) if h is not None and i not in gepaart_a]
        rest_b = [{"index": zb[j].get("index", j), "ortszeit_h": zb[j].get("ortszeit_h")}
                  for j, h in enumerate(hb) if h is not None and j not in gepaart_b]
        if rest_a or rest_b:
            ohne[g] = {"a": rest_a, "b": rest_b}
    if ohne:
        aus["ohne_partner"] = ohne
    if hinweise:
        aus["hinweise"] = hinweise
    return aus


def _hoehe_wechselt(eintraege: list[dict], *schluessel: str) -> bool:
    """Nennt die Quelle von Θ oder Wind innerhalb der Einträge verschiedene Höhen? Dann bekommt die Tabelle eine
    Höhenspalte; sonst steht die Höhe nur im Titel (creu 29.12.2026)."""
    return any(len({z.get(k) for z in eintraege if z.get(k) is not None}) > 1 for k in schluessel)


_KEIN_GROESSENEINTRAG = ("hinweise", "ohne_partner")


def _uhrzeiten(eintraege: list[dict]) -> str:
    """Ortszeiten als HH:MM, durch Komma getrennt."""
    def uhr(h):
        if not isinstance(h, (int, float)):
            return "?"
        m = round(h * 60) % 1440
        return f"{m // 60:02d}:{m % 60:02d}"
    return ", ".join(uhr(e.get("ortszeit_h")) for e in eintraege) or "–"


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
                 '(ergebnisse.OFL_ANFANGSWERT). T_mrt, Oberflächentemperatur und UTCI gelten für die '
                 'vorgegebene Luft und den vorgegebenen Wind.</p>')
    for g, d in k["groessen"].items():
        zeilen = [[z["index"], z.get("ortszeit_h"), z.get("zellen"), z.get("min"), z.get("p5"), z.get("mittel"),
                   z.get("median"), z.get("p95"), z.get("max")] for z in d["zeiten"]]
        kopf = ["Nr", "Ortszeit (h)", "Zellen", "Min", "P5", "Mittel", "Median", "P95", "Max"]
        if _hoehe_wechselt(d["zeiten"], "hoehe_m"):
            kopf.append("Höhe (m)")
            zeilen = [r + [z.get("hoehe_m")] for r, z in zip(zeilen, d["zeiten"])]
        t.append(f"<h3>{_e(d['text'])}</h3>" + _tabelle(kopf, zeilen, set(range(1, len(kopf))) - {2}))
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


def _seite(titel: str, inhalt: str, meta: dict, vorspann: str = "", sprache: str = "de") -> str:
    from . import sprachmodul
    t = lambda k, **p: _e(sprachmodul.text(f"comparison_report.{k}", p, sprache))
    return (f"<!DOCTYPE html><html lang=\"{_e(sprache)}\"><head><meta charset=\"utf-8\"><title>{_e(titel)}</title>"
            f"<style>{STIL}</style></head><body><h1>{_e(titel)}</h1><p>{t('issued_prefix', created=meta['erstellt'])} "
            f"<code>{_e(meta['werkzeug'])}</code>{t('issued_version')} <code>{_e(meta['code_stand'])}</code>"
            f"{t('issued_note')}</p>{vorspann}{inhalt}</body></html>\n")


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
              "<h2 id=\"grenzen\">Grenzen</h2><ul>" + "".join(f"<li>{_e(g)}</li>" for g in grenzen_lauf(L["fall_json"]))
              + "</ul>" +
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
                 mappe=mappe, kennzahlen=_ohne_felder(k), grenzen=grenzen_lauf(L["fall_json"]))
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


def _schreiben_zweisprachig(ziel: Path, name: str, html_de: str, html_en: str, daten: dict) -> list[Path]:
    import fcntl
    import hashlib
    import shutil
    import tempfile

    h_de, h_en = ziel / f"{name}.de.html", ziel / f"{name}.en.html"
    j, manifest = ziel / f"{name}.json", ziel / f"{name}.sha256"
    dateien = [h_de, h_en, j, manifest]
    entwurf = ziel / f".{name}.entwurf"
    ziel.mkdir(parents=True, exist_ok=True)
    with (ziel / ".bericht-sperre").open("a") as sperre:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        for pfad in (manifest, ziel / f"{name}.html"):
            if pfad.exists() or pfad.is_symlink():
                raise FileExistsError(f"{pfad} gibt es schon; Berichte werden nie überschrieben")
        if not entwurf.exists():
            for pfad in dateien[:-1]:
                if pfad.exists() or pfad.is_symlink():
                    raise FileExistsError(f"{pfad} gibt es schon; Berichte werden nie überschrieben")
            inhalt = {h_de: html_de, h_en: html_en, j: json.dumps(daten, ensure_ascii=False, indent=1, default=str) + "\n"}
            inhalt[manifest] = "".join(f"{hashlib.sha256(txt.encode('utf-8')).hexdigest()}  {pfad.name}\n"
                                        for pfad, txt in inhalt.items())
            with tempfile.TemporaryDirectory(prefix=".bericht-", dir=ziel) as tmp:
                zwischenstand = Path(tmp) / "entwurf"
                zwischenstand.mkdir()
                for pfad, txt in inhalt.items():
                    (zwischenstand / pfad.name).write_text(txt, encoding="utf-8")
                zwischenstand.rename(entwurf)
        # Bei einem Abbruch bleiben Entwurf und bereits verlinkte Dateien für den Wiederanlauf erhalten.
        # Erst das zuletzt verlinkte Manifest macht den vollständigen Bericht lesbar.
        for pfad in dateien:
            quelle = entwurf / pfad.name
            try:
                pfad.hardlink_to(quelle)
            except FileExistsError:
                if pfad.is_symlink() or not pfad.samefile(quelle):
                    raise
        shutil.rmtree(entwurf)
    return dateien


def pruefe_vergleichsbericht(ordner: Path, fall_a: str, fall_b: str) -> dict[str, Path] | None:
    """Prüft einen vorhandenen Vergleichsbericht (neu DE/EN oder Altbestand) gegen seine .sha256-Datei."""
    if not ordner.is_dir():
        return None
    for stamm, erwartet, schluessel in (
        (f"{fall_a}__{fall_b}_vergleich", (".de.html", ".en.html", ".json"), ("de.html", "en.html", "json")),
        (f"{fall_a}__{fall_b}_ist_minus_soll", (".html", ".json"), ("html", "json")),
    ):
        manifest = ordner / f"{stamm}.sha256"
        if not manifest.is_file() or manifest.is_symlink():
            continue
        dateien = {"sha256": manifest}
        zeilen = [z.strip() for z in manifest.read_text(encoding="utf-8", errors="replace").splitlines() if z.strip()]
        erwartete_namen = {f"{stamm}{endung}": key for endung, key in zip(erwartet, schluessel)}
        gesehen = {}
        for zeile in zeilen:
            teile = zeile.split("  ", 1)
            if len(teile) != 2 or teile[1] not in erwartete_namen:
                raise Meldung("msg.run.comparison_report_corrupt",
                              f"Prüfsummen des Vergleichsberichts stimmen nicht überein ({manifest.name})",
                              name=manifest.name)
            gesehen[teile[1]] = teile[0]
        if set(gesehen) != set(erwartete_namen):
            raise Meldung("msg.run.comparison_report_corrupt",
                          f"Prüfsummen des Vergleichsberichts stimmen nicht überein ({manifest.name})",
                          name=manifest.name)
        for dateiname, soll_hash in gesehen.items():
            pfad = ordner / dateiname
            if not pfad.is_file() or pfad.is_symlink() or sha256(pfad) != soll_hash:
                raise Meldung("msg.run.comparison_report_corrupt",
                              f"Prüfsummen des Vergleichsberichts stimmen nicht überein ({dateiname})",
                              name=dateiname)
            dateien[erwartete_namen[dateiname]] = pfad
        return dateien
    return None


def _lauf_html_sprache(L: dict, sprache: str) -> str:
    from . import sprachmodul
    t = lambda k, **p: sprachmodul.text(f"comparison_report.{k}", p, sprache)
    fj = L["fall_json"]
    steck = {k: fj.get(k) for k in ("standort", "standort_id", "szenario_name", "antrieb_name", "modus", "batch",
                                    "origin_utc", "les_ortszeit", "dx_m", "zellen", "gitter", "ensemble")}
    steck.update({"PALM": L["palm_version"], t("runtime_h"): round(L["rechenzeit_s"] / 3600, 2)
                  if L["rechenzeit_s"] else None, t("completed"): L["fertig"]})
    anp = sprachmodul.fallanpassungstexte(fj, sprache)
    kv_kopf = [t("col.field"), t("col.value")]
    kv = lambda d: _tabelle(kv_kopf, [[k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v]
                                      for k, v in d.items()])
    teile = [f"<h3>{_e(t('profile_heading'))}</h3>{kv(steck)}",
             f"<h3>{_e(t('adjustments_heading'))}</h3>" + (
                 '<div class="warn"><ul>' + "".join(f"<li>{_e(a)}</li>" for a in anp) + "</ul></div>"
                 if anp else f"<p>{_e(t('none'))}</p>")]
    sz = L["szenario"] or {}
    mass = sz.get("massnahmen", [])
    teile.append(f"<h3>{_e(t('scenario_heading'))}</h3>" + (
        _tabelle([t("col.index"), t("col.type"), t("col.details")], [[i, m.get("typ"), json.dumps(
            {k: v for k, v in m.items() if k != "typ"}, ensure_ascii=False)] for i, m in enumerate(mass, 1)])
        if mass else f"<p>{_e(t('no_interventions'))}</p>"))
    if fj.get("szenario_bericht"):
        teile.append(f"<details><summary>{_e(t('scenario_report'))}</summary><pre>" +
                     _e(json.dumps(fj["szenario_bericht"], ensure_ascii=False, indent=1)) + "</pre></details>")
    p = L["szenario_paket"]
    teile.append(f"<p>{_e(t('scenario_package'))}" + (
        f"<code>{_e(fj.get('fall'))}_szenario_paket/</code>{_e(t('scenario_sha'))}"
        f"<code>{_e(p.get('szenario_sha256'))}</code>" if p else _e(t("not_present"))) + "</p>")
    teile.append(f"<h3>{_e(t('forcing_heading'))}</h3>" + kv(fj.get("antrieb") or {}) +
                 (f"<details><summary>{_e(t('forcing_file'))}</summary><pre>" + _e(json.dumps(L["antrieb_json"],
                  ensure_ascii=False, indent=1)) + "</pre></details>" if L["antrieb_json"] else ""))
    teile.append(f"<h3>{_e(t('case_json_heading'))}</h3><details><summary>fall.json</summary><pre>" +
                 _e(json.dumps(fj, ensure_ascii=False, indent=1)) + "</pre></details>")
    teile.append(f"<h3>{_e(t('palm_params_heading'))}</h3><details open><summary>{_e(t('namelist_summary'))}</summary><pre>"
                 + _e(L["palm_parin"] or t("missing")) + f"</pre></details><details><summary>{_e(t('header_summary'))}</summary><pre>"
                 + _e(L["palm_header"] or t("missing")) + "</pre></details>")
    return "".join(teile)


def _groessentitel_sprache(job: Path, fall: str, groesse: str, standard: str, sprache: str, zeiten=()) -> str:
    """zeiten: Ausgabezeiten (s), deren Höhen der Titel von Θ und Wind nennt."""
    from . import ergebnisse, wertelisten
    try:
        if (titel := ergebnisse.lauftitel(job, fall, groesse, zeiten, sprache=sprache)):
            return titel
    except Exception:  # noqa: BLE001
        pass
    if sprache == "de":
        return standard
    try:
        m = ergebnisse.meta(job, fall, sprache=sprache)
        if groesse in m.get("groessen", {}):
            return m["groessen"][groesse]
    except Exception:  # noqa: BLE001
        pass
    try:
        return wertelisten.groessentitel(groesse, sprache)
    except Exception:  # noqa: BLE001
        return standard


def _kenn_html_sprache(job: Path, fall: str, k: dict, modus: str | None, sprache: str) -> str:
    from . import sprachmodul
    t = lambda key, **p: sprachmodul.text(f"comparison_report.{key}", p, sprache)
    if "fehler" in k:
        return f'<p class="warn">{_e(t("metrics_not_computed", error=k["fehler"]))}</p>'
    teile = []
    if modus == "oberflaeche":
        teile.append(f'<p class="warn">{_e(t("surface_warning"))}</p>')
    de_klassen = [n for *_, n in UTCI_KLASSEN]
    lok_klassen = [t(f"utci_class.{i}") for i in range(len(UTCI_KLASSEN))]
    for g, d in k["groessen"].items():
        zeilen = [[z["index"], z.get("ortszeit_h"), z.get("zellen"), z.get("min"), z.get("p5"), z.get("mittel"),
                   z.get("median"), z.get("p95"), z.get("max")] for z in d["zeiten"]]
        titel = _groessentitel_sprache(job, fall, g, d["text"], sprache,
                                       [z["zeit_s"] for z in d["zeiten"] if "zeit_s" in z])
        kopf = [t("col.index"), t("col.local_time_h"), t("col.cells"), t("col.min"), t("col.p5"),
                t("col.mean"), t("col.median"), t("col.p95"), t("col.max")]
        if _hoehe_wechselt(d["zeiten"], "hoehe_m"):
            kopf.append(t("col.height_m"))
            zeilen = [r + [z.get("hoehe_m")] for r, z in zip(zeilen, d["zeiten"])]
        teile.append(f"<h3>{_e(titel)}</h3>" + _tabelle(kopf, zeilen, set(range(1, len(kopf))) - {2}))
        if g == "utci":
            zeilen = [[z["index"], z.get("ortszeit_h")] + [100 * z.get("klassen", {}).get(n, 0) for n in de_klassen]
                      for z in d["zeiten"] if "klassen" in z]
            teile.append(f"<p>{_e(t('utci_classes_caption'))}</p>" +
                         _tabelle([t("col.index"), t("col.local_time_h")] + lok_klassen,
                                  zeilen, set(range(1, 2 + len(lok_klassen)))))
    return "".join(teile) or f"<p>{_e(t('no_metrics'))}</p>"


def _pruef_html_sprache(L: dict, sprache: str) -> str:
    from . import sprachmodul
    t = lambda key, **p: sprachmodul.text(f"comparison_report.{key}", p, sprache)
    return (f"<details><summary>{_e(t('files_of_case', count=len(L['pruefsummen']), case_id=L['fall']))}</summary>" +
            _tabelle([t("col.file"), t("col.sha256")], [[k, v] for k, v in L["pruefsummen"].items()]) + "</details>")


def vergleich(job_a: Path, fall_a: str, job_b: Path, fall_b: str) -> list[Path]:
    from . import ergebnisse, sprachmodul

    raum_a, raum_b = ergebnisse.raumbezug(job_a, fall_a), ergebnisse.raumbezug(job_b, fall_b)
    regel_a, regel_b = ergebnisse.windregel(job_a, fall_a), ergebnisse.windregel(job_b, fall_b)
    hinweise = ergebnisse.pruefe_vergleichsgitter(raum_a, None, raum_b, None, regel_a=regel_a, regel_b=regel_b)
    La, Lb, meta = lauf(job_a, fall_a), lauf(job_b, fall_b), _meta()
    ka, kb = kennzahlen(job_a, fall_a), kennzahlen(job_b, fall_b)
    d = (unterschiede(ka, kb, raum_a=raum_a, raum_b=raum_b, regel_a=regel_a, regel_b=regel_b)
         if "fehler" not in ka and "fehler" not in kb else {})
    if hinweise:                                   # Wind- oder Pufferregel verschieden (DECISIONS W2/W3)
        d["hinweise"] = d.get("hinweise") or hinweise
    fa, fb = La["fall_json"], Lb["fall_json"]
    gleich = ["standort_id", "antrieb_name", "modus", "dx_m", "zellen", "gitter", "origin_utc", "les_ortszeit"]
    ist_ofl = (fa.get("modus") == "oberflaeche") or (fb.get("modus") == "oberflaeche")
    grenz_keys = ["soil_moisture", "materials", *(["surface_mode"] if ist_ofl else []), "core_area"]
    def mit_palm_bio(job, fall):
        try:
            return any(ergebnisse.palm_bio(g) for g in ergebnisse.meta(job, fall).get("groessen", {}))
        except Exception:  # noqa: BLE001 – nur Hinweis
            return False
    if mit_palm_bio(job_a, fall_a) or mit_palm_bio(job_b, fall_b):
        grenz_keys.append("palm_bio")                        # B21: PALM-BIO-Ausgaben mit fehlerhaften Eingangswerten

    def grenztext(k: str, sprache: str) -> str:
        if k == "soil_moisture":                   # B19: Startfeuchte beider Läufe aus fall.json
            return sprachmodul.text("comparison_report.limit.soil_moisture",
                                    {"base": bodenfeuchte_text(fa, sprache), "scenario": bodenfeuchte_text(fb, sprache)},
                                    sprache)
        return sprachmodul.text(f"comparison_report.limit.{k}", sprache=sprache)

    def render_sprache(sprache: str) -> str:
        t = lambda key, **p: sprachmodul.text(f"comparison_report.{key}", p, sprache)
        zeilen = [[k, fa.get(k), fb.get(k), t("yes") if fa.get(k) == fb.get(k) else t("no")] for k in gleich]
        teile = [f"<h2>{_e(t('comparability'))}</h2>"
                 f"<p>{_e(t('base_label'))}: <code>{_e(fall_a)}</code> · {_e(t('scenario_label'))}: <code>{_e(fall_b)}</code></p>"
                 f"<p>{_e(t('intro', max_offset_s=ergebnisse.VERGLEICHSTOLERANZ_S))}</p>"
                 + _tabelle([t("col.field"), t("col.base"), t("col.scenario"), t("col.equal")], zeilen)]
        teile += [f'<p class="warn">{_e(ergebnisse.hinweistext(h, sprache, "comparison_report"))}</p>'
                  for h in d.get("hinweise", [])]
        for g, reihe in ((g, r) for g, r in d.items() if g not in _KEIN_GROESSENEINTRAG):
            gtitel = _groessentitel_sprache(job_a, fall_a, g, ka["groessen"][g]["text"], sprache,
                                            [r["zeit_a_s"] for r in reihe])
            if g in ("theta", "wind"):             # B18: der Szenariolauf kann eine andere Höhe haben
                titel_b = _groessentitel_sprache(job_b, fall_b, g, kb["groessen"][g]["text"], sprache,
                                                 [r["zeit_b_s"] for r in reihe])
                if titel_b != gtitel:
                    gtitel = t("two_quantities", base=gtitel, scenario=titel_b)
            teile.append(f"<h3>{_e(t('quantity_heading', quantity=gtitel))}</h3>")
            rest = d.get("ohne_partner", {}).get(g)
            if not reihe:                                  # kein einziges Paar: Text statt Tabelle
                teile.append(f'<p class="warn">{_e(t("no_pairs", max_offset_s=ergebnisse.VERGLEICHSTOLERANZ_S))}</p>')
            if rest:
                teile.append(f'<p class="warn">{_e(t("unpaired", max_offset_s=ergebnisse.VERGLEICHSTOLERANZ_S, count_a=len(rest["a"]), times_a=_uhrzeiten(rest["a"]), count_b=len(rest["b"]), times_b=_uhrzeiten(rest["b"])))}</p>')
            if not reihe:
                continue
            z = [[r["index_a"], r["index_b"], r["ortszeit_h"], r["scenario_local_time_h"], r["d_mittel"], r["d_p95"], r["d_max"],
                  r["zelle"].get("min") if isinstance(r["zelle"], dict) else r["zelle"],
                  r["zelle"].get("max") if isinstance(r["zelle"], dict) else None,
                  100 * r["anteil_kuehler_1K"] if r.get("anteil_kuehler_1K") is not None else None,
                  100 * r["anteil_waermer_1K"] if r.get("anteil_waermer_1K") is not None else None] for r in reihe]
            kopf = [t("col.index_base"), t("col.index_scenario"), t("col.base_time_h"), t("col.scenario_time_h"),
                    t("col.d_mean"), t("col.d_p95"), t("col.d_max"), t("col.cell_d_min"), t("col.cell_d_max"),
                    t("col.pct_cooler_1k"), t("col.pct_warmer_1k")]
            if _hoehe_wechselt(reihe, "hoehe_a_m", "hoehe_b_m"):
                kopf += [t("col.height_base_m"), t("col.height_scenario_m")]
                z = [zeile + [r.get("hoehe_a_m"), r.get("hoehe_b_m")] for zeile, r in zip(z, reihe)]
            teile.append(_tabelle(kopf, z, set(range(2, len(kopf)))))
        if not any(g not in _KEIN_GROESSENEINTRAG for g in d):
            grund = ka.get("fehler") or kb.get("fehler") or t("no_common_quantities")
            teile.append(f'<p class="warn">{_e(t("no_differences", reason=grund))}</p>')
        teile += [f"<h2>{_e(t('run_base_heading', case_id=fall_a))}</h2>" + _lauf_html_sprache(La, sprache)
                  + _kenn_html_sprache(job_a, fall_a, ka, fa.get("modus"), sprache),
                  f"<h2>{_e(t('run_scenario_heading', case_id=fall_b))}</h2>" + _lauf_html_sprache(Lb, sprache)
                  + _kenn_html_sprache(job_b, fall_b, kb, fb.get("modus"), sprache),
                  f"<h2>{_e(t('limitations_heading'))}</h2><ul>"
                  + "".join(f"<li>{_e(grenztext(k, sprache))}</li>" for k in grenz_keys) + "</ul>",
                  f"<h2>{_e(t('checksums_heading'))}</h2>" + _pruef_html_sprache(La, sprache) + _pruef_html_sprache(Lb, sprache)]
        return _seite(t("title", base_run=fall_a, scenario_run=fall_b), "".join(teile), meta, sprache=sprache)

    vergleichsdaten = {"base_run": fall_a, "scenario_run": fall_b,
                       "direction": "base_minus_scenario", "time_pairing": "local_time"}
    grenzen_de = [grenztext(k, "de") for k in grenz_keys]
    daten = dict(meta, comparison=vergleichsdaten, a={kk: vv for kk, vv in La.items() if kk != "palm_header"},
                 b={kk: vv for kk, vv in Lb.items() if kk != "palm_header"},
                 kennzahlen_a=_ohne_felder(ka), kennzahlen_b=_ohne_felder(kb), unterschiede=d, grenzen=grenzen_de)
    return _schreiben_zweisprachig(job_a / "vergleich", f"{fall_a}__{fall_b}_vergleich",
                                   render_sprache("de"), render_sprache("en"), daten)


def main(argv=None) -> int:
    from . import sprachmodul
    sprache = sprachmodul.argv_sprache(argv)

    def text(key, **params):
        return sprachmodul.text(f"cli.report.{key}", params, sprache)
    ap = argparse.ArgumentParser(description=text("description"))
    ap.add_argument("fall", metavar="FALL", help=text("case"))
    ap.add_argument("--vergleich", metavar="SZENARIO_LAUF", help=text("comparison"))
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
