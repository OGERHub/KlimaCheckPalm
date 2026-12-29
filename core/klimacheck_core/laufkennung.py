"""Laufkennung: Prüfsumme über die Rechenparameter eines Fallrezepts (creu 29.12.2026).

Ein Laufname ist ``<projektkürzel>_<szenario>_<kennung>``. Die Kennung (8 Hexadezimalzeichen) ist der Anfang der
SHA-256 über den Inhalt des Rezepts, der das Ergebnis bestimmt: Projekt und Szenario, alle Rechenwerte, Ausgabe,
die Prüfsummen der Eingaben (Szenario, Antrieb, Paketdateien) und der Code-Stand. Gleiche Parameter ergeben
dieselbe Kennung und damit denselben Namen; einen Lauf mit gleichen Parametern gibt es nur einmal.

Nicht in der Kennung: der Name selbst, Pfade (Eingaben werden nach ihrer Rolle und ihrem Inhalt gezählt),
Zweck und Tags (laufkennzeichnung), Notizen bis auf den Code-Stand, die Ausführung (Rechner, palmrun-Optionen,
Prozesszahl) und der Drucklöser (creu 29.12.2026: Drucklöser und Prozesszahl ändern das Ergebnis nicht).

``anzeige`` und ``unterschiede`` wandeln die Kennung zurück in lesbare Parameter (scripts/kennung.py, der Knopf „Parameter“ in
der Oberfläche, <fall>_kennung.txt im Laufordner). Das Register ``<KC_DATEN>/laufkennungen/<kennung>.json``
hält den Inhalt fest, auch wenn Laufordner und Ablage fehlen.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

LAENGE = 8
KUERZEL_MAX = 8
# Kürzel (creu 29.12.2026): a–z, 0–9 und _ als einziges Sonderzeichen, Anfang ein Buchstabe, kein _ am Ende
KUERZEL = re.compile(rf"^[a-z](?:[a-z0-9_]{{0,{KUERZEL_MAX - 2}}}[a-z0-9])?$")
STAMM_MAX = 5
KENNUNG = re.compile(rf"^[0-9a-f]{{{LAENGE}}}$")
OHNE_RECHNUNG = ("druckloeser",)          # Drucklöser nicht in der Kennung (creu 29.12.2026)
REGISTER = "laufkennungen"
# Zeilen der Rückwandlung in fester Reihenfolge; Beschriftung ui.run_id.<schluessel> (de.json, en.json)
ZEILEN = ("project", "scenario", "mode", "weather", "day", "hours", "sun_min", "window", "ensemble", "buffer", "context", "hmax",
          "code", "code_build", "grid", "processes", "pressure_solver")


def code_stand(repo: Path | None = None) -> str:
    """git describe des Repositorys (wie szenario_paket.code_stand); ``unbekannt`` ohne git."""
    repo = repo or Path(__file__).resolve().parents[2]
    try:
        return subprocess.run(["git", "-C", str(repo), "describe", "--always", "--dirty", "--tags"],
                              capture_output=True, text=True, timeout=10).stdout.strip() or "unbekannt"
    except (OSError, subprocess.SubprocessError):
        return "unbekannt"


def inhalt(rezept: dict) -> dict:
    """Der Teil des Rezepts, über den die Kennung gebildet wird; unabhängig von Name und Pfaden."""
    e, ps = rezept["eingaben"], rezept.get("pruefsummen") or {}
    eingaben = {}
    for k in sorted(e):
        p = e[k]
        if not p:
            eingaben[k] = None
        elif k == "paket":
            vor = str(Path(p)) + os.sep
            eingaben[k] = {q[len(vor):]: s for q, s in sorted(ps.items()) if q.startswith(vor)}
        else:
            eingaben[k] = ps.get(str(Path(p)))
    return {"version": rezept["version"], "projekt": rezept["projekt"],
            "rechnung": {k: v for k, v in rezept["rechnung"].items() if k not in OHNE_RECHNUNG},
            "ausgabe": rezept.get("ausgabe"), "eingaben": eingaben,
            "code_stand": (rezept.get("notizen") or {}).get("code_stand")}


def _json(d) -> str:
    return json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def kennung_aus_inhalt(i: dict) -> str:
    return hashlib.sha256(_json(i).encode("utf-8")).hexdigest()[:LAENGE]


def kennung(rezept: dict) -> str:
    return kennung_aus_inhalt(inhalt(rezept))


def laufname(kuerzel: str, szenario: str, k: str) -> str:
    return f"{kuerzel}_{szenario}_{k}"


def kennung_im_namen(fall: str) -> str | None:
    """Kennung am Ende eines Laufnamens nach dem neuen Schema, sonst None (alte Namen enden auf _<n>)."""
    teil = fall.rsplit("_", 1)[-1]
    return teil if KENNUNG.match(teil) and "_" in fall else None


def kuerzel_vorschlag(titel: str, belegt: set[str] | frozenset = frozenset()) -> str:
    """Vorschlag für das Projektkürzel (creu 29.12.2026): die ersten 5 Buchstaben des längsten Worts im Titel und eine
    Nummer ab 1, die je Örtlichkeit hochzählt (``liebi_1``, ``liebi_2``; bis 99 in 8 Zeichen). Versionsangaben im
    Titel (v2, 3) zählen nicht als Wort. Eigene Kürzel (z. B. ``lieb_d``) trägt die Projektleitung selbst ein."""
    t = (titel or "").lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        t = t.replace(a, b)
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode("ascii")
    woerter = [w for w in re.findall(r"[a-z0-9]+", t) if not re.fullmatch(r"v?\d+", w)]
    stamm = max(woerter, key=len) if woerter else "projekt"
    if not stamm[0].isalpha():
        stamm = "p" + stamm
    n = 1
    while True:
        k = f"{stamm[:min(STAMM_MAX, KUERZEL_MAX - 1 - len(str(n)))]}_{n}"
        if k not in belegt:
            return k
        n += 1


# --- Rückwandlung ----------------------------------------------------------------------------------------------
def _wert(v) -> str:
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:g}"
    if isinstance(v, (dict, list)):
        return _json(v)
    return str(v)


def anzeige(i: dict, *, wetter: str | None = None, fall_json: dict | None = None) -> list[tuple[str, str]]:
    """Lesbare Zeilen (Schlüssel aus ZEILEN, Wert als Text) aus dem Inhalt; fall_json ergänzt, was erst der Bau
    festlegt (Gitter, Prozesse, Drucklöser, Code-Stand des Baus)."""
    r, p = i["rechnung"], i["projekt"]
    z = {"project": p.get("kennung"), "scenario": p.get("szenario"), "mode": r.get("modus"),
         "weather": wetter, "day": r.get("tag"),
         "hours": f"{r.get('von')}–{r.get('bis')} h (UTC+{r.get('utc_versatz')})", "sun_min": r.get("sonne_ab"),
         "ensemble": r.get("ensemble"), "buffer": f"{_wert(r.get('puffer'))} ({r.get('pufferart')})",
         "context": r.get("kontext"), "hmax": r.get("hmax"), "code": i.get("code_stand")}
    if fall_json:
        zellen = fall_json.get("zellen")
        z["grid"] = (f"{' × '.join(str(n) for n in zellen)}, dx {_wert(fall_json.get('dx_m'))} m"
                     if isinstance(zellen, list) else None)
        fenster = fall_json.get("les_ortszeit")                # gerechnete Ortsstunden der LES (Bau)
        z["window"] = f"{fenster[0]}–{fenster[1]} h" if isinstance(fenster, list) and len(fenster) == 2 else None
        z["processes"] = fall_json.get("palm_prozesse")
        z["pressure_solver"] = (fall_json.get("druckloeser") or {}).get("psolver")
        if fall_json.get("code_stand_bau") and fall_json["code_stand_bau"] != i.get("code_stand"):
            z["code_build"] = fall_json["code_stand_bau"]
    return [(k, _wert(z[k])) for k in ZEILEN if k in z and z[k] is not None]


def _flach(d, vor=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from _flach(v, f"{vor}.{k}" if vor else k)
    else:
        yield vor, d


def unterschiede(a: dict, b: dict) -> list[tuple[str, str, str]]:
    """Abweichende Felder zweier Inhalte als (Feld, Wert A, Wert B); Prüfsummen der Eingaben auf 8 Zeichen."""
    fa, fb = dict(_flach(a)), dict(_flach(b))
    aus = []
    for k in sorted(set(fa) | set(fb)):
        va, vb = fa.get(k), fb.get(k)
        if va != vb:
            kurz = (lambda v: v[:LAENGE] if isinstance(v, str) and k.startswith("eingaben.") else _wert(v))
            aus.append((k, kurz(va), kurz(vb)))
    return aus


# --- Register --------------------------------------------------------------------------------------------------
def eintrag(fall: str, rezept: dict) -> dict:
    i = inhalt(rezept)
    return {"fall": fall, "kennung": kennung_aus_inhalt(i), "inhalt": i,
            "wetter": (rezept.get("notizen") or {}).get("antrieb_name"),
            "angelegt": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def register_schreiben(daten: Path, e: dict) -> Path:
    """Eintrag einmalig schreiben; ein vorhandener Eintrag mit anderem Inhalt ist eine Kollision (ValueError)."""
    ordner = Path(daten) / REGISTER
    ordner.mkdir(parents=True, exist_ok=True)
    p = ordner / f"{e['kennung']}.json"
    if p.exists():
        alt = json.loads(p.read_text(encoding="utf-8"))
        if alt.get("inhalt") != e["inhalt"]:
            raise ValueError(f"Laufkennung {e['kennung']} ist schon für einen anderen Inhalt vergeben")
        return p
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def register_lesen(daten: Path, k: str) -> dict | None:
    if not KENNUNG.match(k or ""):
        return None
    try:
        return json.loads((Path(daten) / REGISTER / f"{k}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def kopf(job: Path, fall: str) -> str:
    """Inhalt von <fall>_kennung.txt als Kopf eines Protokolls (fall_bauen.log, lauf.log); leer ohne Datei."""
    p = Path(job) / f"{fall}_kennung.txt"
    return p.read_text(encoding="utf-8") + "\n" if p.is_file() else ""
