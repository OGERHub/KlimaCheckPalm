#!/usr/bin/env python3
"""Vorlauf-Luft von PALM gegen die Stundenwerte des Vorlaufs vergleichen (nur lesen, schreibt nichts).

PALM setzt im Oberflächenvorlauf in den Zellen über Oberflächen
pt = spinup_pt_mean + spinup_pt_amplitude · cos(Zenit), mit cos(Zenit) eine Stunde vor dem jeweiligen Zeitpunkt
(time_integration_spinup.f90:269–277, PALM 25.10.1). Das Werkzeug rechnet drei Belegungen von Mittel und
Amplitude und wertet jede mit derselben Formel aus:

* ``extreme`` und ``wettergang`` wie der Fallbau (``antrieb.vorlauf_luft``, DECISIONS 21.12., S0-4),
* ``alt``: Belegung der Fälle vor S0, ((Tmin + Tmax)/2 + 273,15 K, (Tmax − Tmin)/2) mit Tmin/Tmax des Lauftags
  (Messreihe: Kennwerte des Ortstags wie ``antrieb.reihe_als_simple``; Idealtag: t_min/t_max des Antriebs).
  PALM liest den Mittelwert als Θ.

Vergleichsgröße ist die Lufttemperatur T = pt · Exner(p) − 273,15 °C gegen die Stundenwerte von
Vorlaufende − N h bis Vorlaufende (beide Enden, N = max(24 h, Vorlaufdauer); ``antrieb.vorlauf_stunden``).
Die Kennzahlen beschreiben die Abweichung der vorgegebenen Luft von den Stundenwerten, nicht den Fehler der
Oberflächentemperaturen zu Rechenbeginn; der ist damit nicht bestimmt.

Bodendruck für Exner wie im Fallbau (``fall_bauen.py``, Bodendruck des Falls, DECISIONS 21.12., S0-2): Messreihe
Mittel über die Vorlaufstunden und die Stunden des Rechenfensters (Vorlaufende + 1 h … Fensterende; Fensterende
nach ``antrieb.les_fenster`` mit Beginn 00:00 und Schwelle ``SONNE_AB_GRAD``, wie LES und RANS), Idealtag 1000 hPa.

Kennzahlen je Belegung (K, Modell − Stundenwert): mittlere Abweichung über alle Stundenwerte, Abweichung am
Vorlaufende (letzter Stundenwert), Mittel der letzten 6 Stundenwerte (Vorlaufende − 5 h … Vorlaufende), größte
Abweichung (Betrag) mit Ortszeit.

Aufrufe:
  vorlauf_luft_vergleich.py --fall <Jobordner> --vorlaufende 2015-07-10T00:00 [--tag 2015-07-10] [--json]
  vorlauf_luft_vergleich.py --reihe <antrieb_reihe.json> --breite B --laenge L --tag T --vorlaufende ...
  vorlauf_luft_vergleich.py --idealtag heisser_tag --breite B --laenge L --tag T --vorlaufende ...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "core"))

from klimacheck_core.antrieb import (P0, SONNE_AB_GRAD, T0, SimpleForcing, _cos_zenit_palm,  # noqa: E402
                                     exner, les_fenster, linearer_tagesgang, reihe_als_simple, reihe_laden,
                                     vorlauf_luft, vorlauf_stunden)

VERZUG = timedelta(hours=1)        # time_integration_spinup.f90:274: simulated_time − spinup_time − seconds_per_hour
LETZTE = 6                         # Mittel der letzten 6 Stundenwerte


def bewerten(stunden_utc, t_c, mittel_k, amp_k, p_pa, breite, laenge, utc_versatz):
    """Kennzahlen für eine Belegung (Mittel, Amplitude in K) gegen die Stundenwerte (°C)."""
    ex = float(exner(p_pa))
    abw = []
    for z, t in zip(stunden_utc, t_c):
        modell = (mittel_k + amp_k * _cos_zenit_palm(breite, laenge, z - VERZUG)) * ex - T0
        abw.append(modell - float(t))
    i = max(range(len(abw)), key=lambda k: abs(abw[k]))
    ort = stunden_utc[i] + timedelta(hours=utc_versatz)
    return {"spinup_pt_mean_k": round(mittel_k, 4), "spinup_pt_amplitude_k": round(amp_k, 4),
            "abweichung_mittel_k": round(sum(abw) / len(abw), 3),
            "abweichung_vorlaufende_k": round(abw[-1], 3),
            "abweichung_letzte_6h_k": round(sum(abw[-LETZTE:]) / LETZTE, 3),
            "abweichung_max_k": round(abw[i], 3), "abweichung_max_ortszeit": ort.strftime("%Y-%m-%d %H:%M")}


def _sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def vergleichen(*, vorlaufende_ortszeit: datetime, tag, breite: float, laenge: float, utc_versatz: int,
                reihe_pfad: Path | None = None, ideal: SimpleForcing | None = None, ideal_name: str | None = None,
                vorlaufdauer_h: float = 24, druck_pa: float | None = None, rechenstunden: int | None = None) -> dict:
    beginn = vorlaufende_ortszeit - timedelta(hours=utc_versatz)
    stunden = vorlauf_stunden(beginn, vorlaufdauer_h)
    druck_stunden = None
    if reihe_pfad is not None:
        reihe = reihe_laden(reihe_pfad)
        t = [float(reihe.t[reihe.index(z)]) for z in stunden]
        if rechenstunden is None:      # Fensterende wie im Fallbau (LES und RANS ab 00:00), Projektleiter 22.12.2026
            ende = les_fenster(breite, laenge, tag, SONNE_AB_GRAD, utc_versatz, True)[1]
            rechenstunden = ende - vorlaufende_ortszeit.hour
        druck_zeiten = stunden + [beginn + timedelta(hours=h) for h in range(1, rechenstunden + 1)]
        p = druck_pa if druck_pa is not None else \
            sum(float(reihe.p[reihe.index(z)]) for z in druck_zeiten) / len(druck_zeiten)
        kennwerte = reihe_als_simple(reihe, tag, utc_versatz)
        quelle = {"art": "messreihe", "datei": str(reihe_pfad), "sha256": _sha256(Path(reihe_pfad))}
        druck_quelle = "eingabe" if druck_pa is not None else "mittel_vorlauf_und_rechenfenster"
        if druck_pa is None:
            druck_stunden = [druck_zeiten[0].isoformat(), druck_zeiten[-1].isoformat()]
    else:
        f = ideal or SimpleForcing()
        gang = linearer_tagesgang(f.t_min, f.h_t_min, f.t_max, f.h_t_max)
        t = [float(gang[(z + timedelta(hours=utc_versatz)).hour]) for z in stunden]
        p = druck_pa if druck_pa is not None else P0
        kennwerte = f
        quelle = {"art": "idealtag", "name": ideal_name or "heisser_tag",
                  "t_min_c": f.t_min, "h_t_min": f.h_t_min, "t_max_c": f.t_max, "h_t_max": f.h_t_max}
        druck_quelle = "eingabe" if druck_pa is not None else "idealtag_1000hpa"
    ergebnis = {}
    for verfahren in ("extreme", "wettergang"):
        v = vorlauf_luft(stunden, t, p, beginn, breite, laenge, verfahren, utc_versatz)
        ergebnis[verfahren] = bewerten(stunden, t, v["spinup_pt_mean_k"], v["spinup_pt_amplitude_k"], p,
                                       breite, laenge, utc_versatz)
    ergebnis["alt"] = bewerten(stunden, t, (kennwerte.t_min + kennwerte.t_max) / 2 + T0,
                               (kennwerte.t_max - kennwerte.t_min) / 2, p, breite, laenge, utc_versatz)
    ergebnis["alt"].update(lauftag_t_min_c=round(float(kennwerte.t_min), 3),
                           lauftag_t_max_c=round(float(kennwerte.t_max), 3))
    return {"quelle": quelle, "breite": breite, "laenge": laenge, "utc_versatz": utc_versatz,
            "lauftag": str(tag), "vorlaufende_ortszeit": vorlaufende_ortszeit.strftime("%Y-%m-%d %H:%M"),
            "stunden_utc": [stunden[0].isoformat(), stunden[-1].isoformat()], "stundenwerte": len(stunden),
            "t_min_c": round(min(t), 3), "t_max_c": round(max(t), 3),
            "p_pa": round(p, 2), "druck_quelle": druck_quelle, "druck_stunden_utc": druck_stunden,
            "formel": "T = (mean + amp · cos Z(τ − 1 h)) · Exner(p) − 273,15 (time_integration_spinup.f90:269–277)",
            "belegungen": ergebnis}


def tabelle(e: dict) -> str:
    q = e["quelle"]
    kopf = (f"Quelle: {q['art']} {q.get('datei', q.get('name'))} · Lage {e['breite']:.5f}/{e['laenge']:.5f} · "
            f"Lauftag {e['lauftag']} · Vorlaufende {e['vorlaufende_ortszeit']} Ortszeit (UTC{e['utc_versatz']:+d}) · "
            f"{e['stundenwerte']} Stundenwerte {e['stunden_utc'][0]} … {e['stunden_utc'][1]} UTC · "
            f"T {e['t_min_c']}…{e['t_max_c']} °C · p {e['p_pa']} Pa ({e['druck_quelle']})")
    zeilen = [kopf, "",
              "| Belegung | mean (K) | amp (K) | mittlere Abw. (K) | Abw. Vorlaufende (K) | Mittel letzte 6 h (K) "
              "| größte Abw. (K) | Ortszeit |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, b in e["belegungen"].items():
        zeilen.append(f"| {name} | {b['spinup_pt_mean_k']:.2f} | {b['spinup_pt_amplitude_k']:.2f} | "
                      f"{b['abweichung_mittel_k']:+.2f} | {b['abweichung_vorlaufende_k']:+.2f} | "
                      f"{b['abweichung_letzte_6h_k']:+.2f} | {b['abweichung_max_k']:+.2f} | {b['abweichung_max_ortszeit']} |")
    return "\n".join(zeilen)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    q = ap.add_mutually_exclusive_group(required=True)
    q.add_argument("--fall", type=Path, help="Jobordner eines gebauten Falls (<fall>_fall.json, <fall>_antrieb_reihe.json)")
    q.add_argument("--reihe", type=Path, help="Antriebsreihe (JSON wie <fall>_antrieb_reihe.json)")
    q.add_argument("--idealtag", help="heisser_tag (Vorgabe) oder JSON-Datei eines Idealtags")
    ap.add_argument("--vorlaufende", required=True, help="Ende des Vorlaufs = Rechenbeginn, Ortszeit JJJJ-MM-TTTHH:MM")
    ap.add_argument("--tag", help="Lauftag JJJJ-MM-TT (Kennwerte der alten Belegung); beim Fall Vorgabe aus dem Rezept")
    ap.add_argument("--breite", type=float)
    ap.add_argument("--laenge", type=float)
    ap.add_argument("--utc-versatz", type=int)
    ap.add_argument("--vorlaufdauer", type=float, default=24.0, help="Stunden (Vorgabe 24)")
    ap.add_argument("--druck-pa", type=float, help="Bodendruck für Exner (Vorgabe wie im Fallbau: Messreihe Mittel über Vorlauf und "
                                                   "Rechenfenster, Idealtag 1000 hPa)")
    ap.add_argument("--json", action="store_true", help="JSON statt Tabelle")
    a = ap.parse_args(argv)
    utc, reihe, ideal, ideal_name = a.utc_versatz, None, None, None
    if a.fall:
        name = a.fall.name
        fall = json.loads((a.fall / f"{name}_fall.json").read_text(encoding="utf-8"))
        rezept = json.loads(Path(fall["fallrezept"]["datei"]).read_text(encoding="utf-8")) \
            if Path(fall["fallrezept"]["datei"]).exists() else {}
        breite = a.breite if a.breite is not None else float(fall["origin_lat"])
        laenge = a.laenge if a.laenge is not None else float(fall["origin_lon"])
        if utc is None:                          # keine Vorgabe 2 (Ortszeit, creu 24.12.2026): Wert des Rezepts
            if rezept.get("rechnung", {}).get("utc_versatz") is None:
                ap.error("--utc-versatz erforderlich (Rezept ohne utc_versatz)")
            utc = int(rezept["rechnung"]["utc_versatz"])
        tag = a.tag or rezept.get("rechnung", {}).get("tag")
        reihe = a.fall / f"{name}_antrieb_reihe.json"
        if not reihe.exists():
            ap.error(f"{reihe} fehlt (Fall ohne Messreihe: --idealtag mit --breite/--laenge verwenden)")
    else:
        if a.breite is None or a.laenge is None or not a.tag:
            ap.error("--breite, --laenge und --tag erforderlich")
        breite, laenge, tag = a.breite, a.laenge, a.tag
        if utc is None:                          # ohne Fall: Pflicht (keine Vorgabe 2)
            ap.error("--utc-versatz erforderlich")
        if a.reihe:
            reihe = a.reihe
        elif a.idealtag == "heisser_tag":
            ideal, ideal_name = SimpleForcing(), "heisser_tag"
        else:
            d = json.loads(Path(a.idealtag).read_text(encoding="utf-8"))
            werte = {k: v for k, v in d.get("werte", d).items() if k != "wasser_t"}
            ideal, ideal_name = SimpleForcing(**werte), str(a.idealtag)
    from datetime import date
    e = vergleichen(vorlaufende_ortszeit=datetime.fromisoformat(a.vorlaufende), tag=date.fromisoformat(str(tag)),
                    breite=breite, laenge=laenge, utc_versatz=utc, reihe_pfad=reihe, ideal=ideal,
                    ideal_name=ideal_name, vorlaufdauer_h=a.vorlaufdauer, druck_pa=a.druck_pa)
    print(json.dumps(e, ensure_ascii=False, indent=1) if a.json else tabelle(e))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
