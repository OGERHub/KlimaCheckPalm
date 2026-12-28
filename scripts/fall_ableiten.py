#!/usr/bin/env python3
"""Neuen Fall aus dem eingefrorenen Rezept eines vorhandenen Falls ableiten (z. B. Strahlungslauf zu einer LES).

Alle Rechenwerte und Eingaben bleiben gleich; geändert werden nur Fallkennung und die ausdrücklich
genannten Werte (``--modus``, ``--puffer``). Pufferstufe und Wind-/Pufferregel bestimmt ``fallrezept.vorbereiten`` wie für
jede Rezeptkopie (DECISIONS W2/W3, creu 23.12.2026); die Eingaben werden in den neuen Jobordner eingefroren. Das Laden prüft die Prüfsummen der Eingaben: Haben sich Paket, Szenario
oder Antrieb seit dem Ausgangsfall geändert, bricht es ab, statt einen scheinbar gleichen Fall zu bauen.

    $PY scripts/fall_ableiten.py --von kc_legacy_hof_ist_3 --fall kc_legacy_hof_ist_strahlung --modus oberflaeche

Danach rechnen wie jeden gebauten Fall (Weboberfläche oder Batch).
"""
from __future__ import annotations

import argparse
import copy
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "core"), str(REPO / "web"), str(REPO / "validation/palm/les_tag")]
from klimacheck_core import fallrezept  # noqa: E402
from klimacheck_web import sprachmodul  # noqa: E402


PUFFER_BEREICH = (0.25, 10.0)          # wie das Fallformular (fallformular.js, puffer 0,25–10)


def ableiten(rezept: dict, fall: str, *, modus: str | None = None, puffer: float | None = None,
             sprache: str | None = None) -> dict:
    """Neues Rezept über fallrezept.vorbereiten wie jede Rezeptkopie (Nachtrag B1, creu 23.12.2026): die Rechnung
    der Vorlage ohne Pufferstufe und ohne Wind-/Pufferregel (fallrezept.GESPERRT); die Regeln bestimmt vorbereiten
    nach der Rechenart (wind_regeln), eine LES-Reihenkopie erhält die Richtung je Stunde. Die Eingaben der Vorlage
    werden in den neuen Jobordner eingefroren.

    Pufferfaktor (Dritter Nachtrag B1, creu 23.12.2026): puffer, sonst der Faktor der Vorlage; hat die Vorlage keinen
    (alte Pufferstufe, puffer None), die Vorgabe 2,0 („Vorgabe 2,0 auf allen Wegen“), mit Vermerk in den Notizen
    (puffer_vorlage_stufe, puffer_vermerk; Notizen sind Texte, fallrezept.pruefen)."""
    d = copy.deepcopy(rezept)
    if fall == d["fall"]:
        raise ValueError(sprachmodul.text("cli.derive.new_id_required", sprache=sprachmodul.kommandozeilensprache()))
    # Ortszeit (creu 24.12.2026): mit Standortpaket wird der Versatz zum Tag neu bestimmt (fallrezept.vorbereiten),
    # nicht geerbt; ohne Paket (--quelle) bleibt der angegebene Wert der Vorlage
    werte = {k: v for k, v in d["rechnung"].items()
             if k not in fallrezept.GESPERRT and not (k in fallrezept.BESTIMMT and d["eingaben"]["paket"])}
    if modus is not None:
        werte["modus"] = modus
    if werte.get("modus") != "les":             # FFT-Anpassung nur bei LES (creu 25.12.2026): geerbte Angabe entfällt
        werte.update(fft_anpassung=None, fft_unten=None)
    # Drucklöser (creu 28.12.2026): Löser der Vorlage; eine alte LES-Vorlage ohne Angabe ergibt ausdrücklich poisfft
    werte["druckloeser"] = fallrezept.druckloeser_kopie(d["rechnung"], {**werte, "druckloeser": None})
    notizen = {**d["notizen"], "abgeleitet_von": d["fall"]}
    for k in ("puffer_vorlage_stufe", "puffer_vermerk"):      # gilt nur für das Rezept, in dem er gesetzt wurde
        notizen.pop(k, None)
    if puffer is not None:
        werte["puffer"] = float(puffer)
    elif werte.get("puffer") is None:
        werte["puffer"] = fallrezept.VORGABEN["puffer"]
        stufe = d["rechnung"].get("stufe")
        notizen["puffer_vorlage_stufe"] = str(stufe)
        notizen["puffer_vermerk"] = sprachmodul.text("cli.derive.buffer_default_note",
                                                     {"level": stufe, "factor": werte["puffer"]},
                                                     sprache or sprachmodul.kommandozeilensprache())
    # Ziel LES: angehobener Wind der Reihenkopie wie bei der Webkopie (DECISIONS W1, F2; Vierter Nachtrag B1, creu
    # 24.12.2026), vor dem neuen Jobordner; wind_min bleibt der Wert der Vorlage
    fallrezept.kopie_les_pruefen(d["eingaben"]["antrieb_reihe"], werte["modus"])
    return fallrezept.vorbereiten(fall=fall, jobs=d["jobs"], eingaben=d["eingaben"], werte=werte,
                                  notizen=notizen,
                                  kennzeichnung=d["laufkennzeichnung"], projekt=d["projekt"],
                                  ausfuehrung=d["ausfuehrung"])


def main(argv=None) -> int:
    sprache = sprachmodul.argv_sprache(argv)
    text = lambda k, **p: sprachmodul.text(f"cli.derive.{k}", p, sprache)
    a = argparse.ArgumentParser(description=text("description"))
    a.add_argument("--von", required=True, help=text("from_case"))
    a.add_argument("--fall", required=True, help=text("case"))
    a.add_argument("--modus", choices=("les", "oberflaeche"), help=text("mode"))

    def faktor(wert):
        try:
            f = float(wert)
        except ValueError:
            f = None
        if f is None or not PUFFER_BEREICH[0] <= f <= PUFFER_BEREICH[1]:
            raise argparse.ArgumentTypeError(text("buffer_range", value=wert, min=PUFFER_BEREICH[0],
                                                  max=PUFFER_BEREICH[1]))
        return f
    a.add_argument("--puffer", type=faktor, metavar="F", help=text("buffer"))
    a.add_argument("--jobs", default=os.environ.get("KC_JOBS"), help=text("jobs"))
    a.add_argument("--nur-rezept", action="store_true", help=text("recipe_only"))
    a.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    o = a.parse_args(argv)
    sprache = sprachmodul.kommandozeilensprache(o.sprache)
    jobs = Path(o.jobs or "~/dev/_palm_runs/JOBS").expanduser()
    quelle = jobs / o.von / f"{o.von}_rezept.json"
    if (jobs / o.fall / f"{o.fall}_fall.json").exists():
        raise SystemExit(text("already_built"))
    d = ableiten(fallrezept.laden(quelle), o.fall, modus=o.modus, puffer=o.puffer, sprache=sprache)
    pfad = fallrezept.speichern(d)
    print(text("recipe_written", path=str(pfad), source=o.von, mode=d["rechnung"]["modus"]))
    if "puffer_vorlage_stufe" in d["notizen"]:
        print(text("buffer_default", level=d["notizen"]["puffer_vorlage_stufe"], factor=d["rechnung"]["puffer"]))
    if o.nur_rezept:
        return 0
    import fall_bauen
    bau_args = ["--rezept", str(pfad)] + (["--sprache", o.sprache] if o.sprache else [])
    fall_bauen.main(bau_args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
