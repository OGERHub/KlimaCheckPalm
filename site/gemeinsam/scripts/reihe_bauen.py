#!/usr/bin/env python3
"""Messreihe (Antrieb für PALM) aus einem Testreferenzjahr oder einer von Hand zusammengestellten CSV bauen.

Ergebnis ist dasselbe Zwischenformat, das antrieb_bauen.py aus Stationsdaten schreibt
(<name>_protokoll.json, gelesen von klimacheck_core.antrieb.reihe_laden; docs/palm/antrieb-wege.md,
Abschnitt 3), dazu HERKUNFT.md. Liegt das Ergebnis unter <KC_DATEN>/projekte/<projekt>/klima/<name>/,
erscheint es in der Weboberfläche unter „Wetter“ → „Messreihen“. Nichts wird abgerufen; die Eingaben legt
man vorher selbst ab (Ablage: docs/palm/antrieb-wege.md, Abschnitt 6).

  try   DWD-Testreferenzjahr (*.dat, Format laut TRY-Handbuch 2017): gewählter Zeitraum einer TRY-Zelle
        oder mit --ganz das ganze Jahr als Gesamtreihe (Tag, Mindestwind und Richtung wählt dann der Fall;
        in der Oberfläche über den Kalender).
        $PY site/gemeinsam/scripts/reihe_bauen.py try <TRY….dat> --von 07-24 --bis 07-26 \\
            --ziel <KC_DATEN>/projekte/<projekt>/klima/<name> [--jahr 2045] [--wind-min 2] [--richtung 180]
        $PY site/gemeinsam/scripts/reihe_bauen.py try <KC_DATEN>/gemeinsam/klima/try/<kachel>/TRY2015_<kachel>_Somm.dat \\
            --ganz --ziel <KC_DATEN>/gemeinsam/klima/try/<kachel>/reihen/try2015_somm_<kachel>
  csv   Eigene Stundenreihe (Ecowitt, Weather Underground, Logger …), von Hand in die Spalten unten gebracht.
        Neben der CSV muss eine HERKUNFT.md liegen (Anbieter/Gerät, Ort, Messhöhe, Zeitraum, Abruf, Lizenz,
        Bearbeitung); sie wird ins Ergebnis übernommen.
        $PY site/gemeinsam/scripts/reihe_bauen.py csv <reihe.csv> --ziel <…>/klima/<name> [--wind-min 2] [--ganz] \\
            [--standort <projekt> --lage-wgs84 <breite> <länge> | --lage <rw> <hw> --epsg <code>] [--messhoehe wind=8 …]
        --ganz: Gesamtreihe wie bei try (Tag, Richtung und Mindestwind je Fall).
        Standort und Stationslage sind Pflicht, bevor die Reihe in einem Fall verwendet wird (Projektleiter
        22.12.2026, Festlegung 6); beim Import oder nachträglich mit „zuordnen“.
  zuordnen  Standort, Stationslage und Messhöhen einer gebauten eigenen Messreihe nachtragen (Protokoll und HERKUNFT.md).
        $PY site/gemeinsam/scripts/reihe_bauen.py zuordnen <…>_protokoll.json --standort <projekt> \\
            --lage <rw> <hw> --epsg 25832 --messhoehe wind=8 --messhoehe t=2 --messhoehe rh=2 --angaben "<woher>"
  hostrada  Antriebsreihe einer 1-km-Zelle aus dem lokalen HOSTRADA-Spiegel (hostrada_holen.py); Umrechnungen siehe
        klimacheck_core.hostrada. Fehlt ein Monat: Abbruch.
        $PY site/gemeinsam/scripts/reihe_bauen.py hostrada (--zelle <rw> <hw> | --paket <paketordner>) \\
            --von 2026-06-10 --bis 2026-06-12 [--wind-hoehe <m>] [--direktanteil n] --ziel <…>/<name>
        Windhöhe 10 m laut Datensatzbeschreibung; Direktanteil N × Sonnenhöhe (Projektleiter 22.12.2026).

CSV-Spalten (Komma, Punkt als Dezimalzeichen, eine Zeile je volle Stunde, lückenlos):
  zeit_utc   ISO-Zeit in UTC, Wert zur vollen Stunde (z. B. 2026-06-27T12:00:00)       Pflicht
  t_c        Lufttemperatur 2 m, °C                                                  Pflicht
  rh         relative Feuchte, %                                                     Pflicht
  wind       Windgeschwindigkeit in der Messhöhe (--messhoehe wind=M; ohne Angabe gilt
             im Fallbau die vermerkte Annahme 10 m), m/s                             Pflicht
  richtung   Windrichtung, Grad (Herkunft, 0/360 = Nord), leer erlaubt               optional
  p_hpa      Luftdruck in Standorthöhe, hPa; leer = 1000                             optional
  sw_global, sw_dif, lw   Global-, Diffus-, langwellige Gegenstrahlung, W/m², horizontal,
                          Mittel um die volle Stunde; nur alle drei oder keine           optional
  wasser_c   Wassertemperatur, °C                                                    optional

Annahmen (stehen im Protokoll und in HERKUNFT.md):
- Wind mindestens --wind-min (Vorgabe 2 m/s wie antrieb_bauen.py); gezählt wird, wie oft angehoben wurde.
- Die Richtung ist im Protokoll je Stunde erhalten (richtung_gemessen). PALM rechnet heute mit einer festen
  Richtung: --richtung oder, ohne Angabe, das mit der Windgeschwindigkeit gewichtete Richtungsmittel der
  gewählten Tage (6–20 Uhr Ortszeit).
- Modellzeit = MEZ (UTC+1) wie bei den Stationsreihen.
TRY-Zeitbezug (Handbuch, Abschnitt 3.1): t und RF ½ h vor der Stunde HH, Wind 10-min-Mittel vor HH, B und D
Mittel der vergangenen Stunde, A zur vollen Stunde, alles MEZ, HH 1..24. Werte zur vollen Stunde h: t, RF, x, B,
D als Mittel der Zeilen h und h+1; Wind, Richtung, Druck und A aus Zeile h. Das Kalenderjahr fehlt im TRY;
--jahr setzt es (Vorgabe 2015 bzw. 2045 aus dem Dateinamen, beide keine Schaltjahre).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
from pathlib import Path

MEZ = dt.timedelta(hours=1)
TRY_SPALTEN = ("RW", "HW", "MM", "DD", "HH", "t", "p", "WR", "WG", "N", "x", "RF", "B", "D", "A", "E", "IL")


def rel(pfad: Path, ziel: Path) -> str:
    """Pfad relativ zum Zielordner, damit HERKUNFT.md beim Umzug des Datenordners stimmt."""
    return os.path.relpath(Path(pfad).resolve(), Path(ziel).resolve())


sys.path.insert(0, str(Path(__file__).resolve().parent))
from daten import sha256  # noqa: E402,F401  (eine Stelle für Prüfsummen)
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core import hostrada, messreihe  # noqa: E402


def richtungsmittel(rs, ws) -> float | None:
    """Mit der Geschwindigkeit gewichtetes Mittel der Richtungen (Vektormittel), Grad."""
    x = sum(w * math.sin(math.radians(r)) for r, w in zip(rs, ws) if r is not None)
    y = sum(w * math.cos(math.radians(r)) for r, w in zip(rs, ws) if r is not None)
    if x == 0 and y == 0:
        return None
    return round(math.degrees(math.atan2(x, y)) % 360.0, 1)


def magnus_rh(t_c: float, x_gkg: float, p_hpa: float) -> float:
    """Nur zur Gegenprobe: rH aus Mischungsverhältnis (Magnus über Wasser)."""
    e = x_gkg / 1000.0 * p_hpa / (0.622 + x_gkg / 1000.0)
    es = 6.112 * math.exp(17.62 * t_c / (243.12 + t_c))
    return 100.0 * e / es


# ---------------------------------------------------------------- TRY
def try_lesen(datei: Path) -> tuple[list[str], list[dict]]:
    zeilen = datei.read_text(encoding="latin-1").splitlines()
    try:
        ende = next(i for i, z in enumerate(zeilen) if z.strip() == "***")
    except StopIteration:
        raise SystemExit(f"{datei}: Kopfende '***' fehlt; kein TRY-Format nach Handbuch 2017")
    kopf = [z.rstrip() for z in zeilen[:ende] if z.strip()]
    daten = []
    for z in zeilen[ende + 1:]:
        teile = z.split()
        if not teile:
            continue
        if len(teile) != len(TRY_SPALTEN):
            raise SystemExit(f"{datei}: Zeile mit {len(teile)} statt {len(TRY_SPALTEN)} Werten: {z!r}")
        daten.append({k: float(v) for k, v in zip(TRY_SPALTEN, teile)})
    if len(daten) != 8760:
        raise SystemExit(f"{datei}: {len(daten)} Stunden statt 8760")
    return kopf, daten


def tag_lesen(text: str, jahr: int) -> dt.date:
    m = re.fullmatch(r"(?:\d{4}-)?(\d{1,2})-(\d{1,2})", text.strip())
    if not m:
        raise SystemExit(f"Datum {text!r}: MM-TT oder JJJJ-MM-TT")
    return dt.date(jahr, int(m.group(1)), int(m.group(2)))


def try_stunden(daten: list[dict], jahr: int) -> list[dict]:
    """Werte zur vollen Stunde (MEZ) für das ganze Jahr; die letzte Stunde nutzt zyklisch die erste Zeile."""
    n = len(daten)
    aus = []
    for i, z in enumerate(daten):
        f = daten[(i + 1) % n]                                   # Zeile h+1 (½ h nach h bzw. Stunde nach h)
        zeit_mez = dt.datetime(jahr, int(z["MM"]), int(z["DD"])) + dt.timedelta(hours=int(z["HH"]))
        t = (z["t"] + f["t"]) / 2
        b, d = (z["B"] + f["B"]) / 2, (z["D"] + f["D"]) / 2
        aus.append({"mez": zeit_mez, "t_c": round(t, 2), "rh": round((z["RF"] + f["RF"]) / 2, 1),
                    "q_gkg": round((z["x"] + f["x"]) / 2, 3), "p_hpa": z["p"], "wind_gemessen": z["WG"],
                    "richtung_gemessen": None if z["WR"] >= 999 else z["WR"],
                    "sw_global": round(b + d, 1), "sw_dif": round(d, 1), "sw_dir": round(b, 1), "lw": z["A"],
                    "bedeckung_achtel": None if z["N"] >= 9 else int(z["N"]), "il": int(z["IL"])})
    return aus


# ---------------------------------------------------------------- CSV
PFLICHT_CSV = ("zeit_utc", "t_c", "rh", "wind")


def csv_stunden(datei: Path) -> list[dict]:
    with datei.open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        fehlen = [k for k in PFLICHT_CSV if k not in (r.fieldnames or [])]
        if fehlen:
            raise SystemExit(f"{datei}: Spalten fehlen: {fehlen} (Aufbau im Kopf von reihe_bauen.py)")
        zahl = lambda v: None if v is None or str(v).strip() == "" else float(v)   # noqa: E731
        aus = []
        for z in r:
            utc = dt.datetime.fromisoformat(z["zeit_utc"].strip().replace("Z", ""))
            s = {"mez": utc + MEZ, "t_c": zahl(z["t_c"]), "rh": zahl(z["rh"]), "wind_gemessen": zahl(z["wind"]),
                 "richtung_gemessen": zahl(z.get("richtung")), "p_hpa": zahl(z.get("p_hpa"))}
            if any(s[k] is None for k in ("t_c", "rh", "wind_gemessen")):
                raise SystemExit(f"{datei}: {z['zeit_utc']}: t_c, rh oder wind leer")
            strahlung = [zahl(z.get(k)) for k in ("sw_global", "sw_dif", "lw")]
            if any(v is not None for v in strahlung):
                if any(v is None for v in strahlung):
                    raise SystemExit(f"{datei}: {z['zeit_utc']}: Strahlung nur vollständig (sw_global, sw_dif, lw)")
                s.update(sw_global=strahlung[0], sw_dif=strahlung[1], sw_dir=round(strahlung[0] - strahlung[1], 1),
                         lw=strahlung[2])
            if zahl(z.get("wasser_c")) is not None:
                s["wasser_c"] = zahl(z["wasser_c"])
            aus.append(s)
    return aus


# ---------------------------------------------------------------- gemeinsam
def tage_mit_fenster(stunden: list[dict]) -> list[dt.date]:
    """Tage, für die Vortag 0 Uhr bis Folgetag 1 Uhr (MEZ) lückenlos vorliegen (Ausschnitt eines Falls)."""
    da = {s["mez"] for s in stunden}
    tage = sorted({s["mez"].date() for s in stunden})
    return [d for d in tage if all(dt.datetime.combine(d - dt.timedelta(days=1), dt.time()) + dt.timedelta(hours=h) in da
                                   for h in range(49 + 1))]


def protokoll(stunden: list[dict], wind_min: float, richtung: float | None, tage: list[dt.date],
              quelle: dict) -> dict:
    zeiten = [s["mez"] for s in stunden]
    if any(b - a != dt.timedelta(hours=1) for a, b in zip(zeiten, zeiten[1:])):
        raise SystemExit("Stunden nicht lückenlos")
    mit_strahlung = all("sw_global" in s for s in stunden)
    if not mit_strahlung and any("sw_global" in s for s in stunden):
        raise SystemExit("Strahlung nur in einem Teil der Stunden")
    tag_h = [s for s in stunden if s["mez"].date() in tage and 6 <= (s["mez"] + MEZ).hour <= 20]   # MESZ 6–20
    r = richtung if richtung is not None else richtungsmittel([s["richtung_gemessen"] for s in tag_h],
                                                               [s["wind_gemessen"] for s in tag_h])
    if r is None:
        raise SystemExit("Keine Windrichtung in den Daten: --richtung angeben")
    angehoben = 0
    aus = []
    for s in stunden:
        w = max(s["wind_gemessen"], wind_min)
        angehoben += w > s["wind_gemessen"]
        e = {"modellzeit": s["mez"].isoformat(), "utc": (s["mez"] - MEZ).isoformat(), "t_c": s["t_c"], "rh": s["rh"],
             "wind_gemessen": s["wind_gemessen"], "wind": w, "richtung_gemessen": s.get("richtung_gemessen"),
             "p_hpa": s["p_hpa"] if s.get("p_hpa") is not None else 1000.0}
        for k in ("q_gkg", "sw_global", "sw_dif", "sw_dir", "lw", "wasser_c", "bedeckung_achtel", "il"):
            if k in s:
                e[k] = s[k]
        aus.append(e)
    return {"quelle": quelle, "station": f"{quelle['art']} {quelle['datei']}", "tage": [t.isoformat() for t in tage], "zeit_modell_utc": 1.0,
            "gesamt": False,
            "wind_min": wind_min, "richtung": r,
            "richtung_herkunft": "--richtung" if richtung is not None else
            "Vektormittel der Richtung, gewichtet mit der Geschwindigkeit, gewählte Tage 6–20 Uhr MESZ",
            "druck_hpa": None if all(s.get("p_hpa") is not None for s in stunden) else 1000.0,
            "strahlung": "aus der Quelle" if mit_strahlung else "keine (PALM rechnet clear-sky)",
            "wind_angehoben": angehoben, "stunden": aus}


def schreiben(ziel: Path, name: str, prot: dict, herkunft: str, trocken: bool, ersetzen: bool = False) -> None:
    st = prot["stunden"]
    t = [s["t_c"] for s in st]
    print(f"{name}: {len(st)} Stunden {st[0]['modellzeit']} bis {st[-1]['modellzeit']} (MEZ), Tage {(prot['tage'][0] + ' bis ' + prot['tage'][-1] + ' (Gesamtreihe)') if prot.get('gesamt') else ', '.join(prot['tage'])}; "
          f"T {min(t)}–{max(t)} °C; Richtung {prot['richtung']}° ({prot['richtung_herkunft']}); "
          f"Wind in {prot['wind_angehoben']} von {len(st)} Stunden auf {prot['wind_min']} m/s angehoben; "
          f"Strahlung {prot['strahlung']}")
    if trocken:
        print("trocken: nichts geschrieben")
        return
    eigene = {f"{name}_protokoll.json", "HERKUNFT.md"}
    vorhanden = {f.name for f in ziel.iterdir()} if ziel.exists() else set()
    if vorhanden and not (ersetzen and vorhanden <= eigene):
        raise SystemExit(f"{ziel} ist nicht leer; anderen Namen wählen"
                         + ("" if ersetzen else " oder --ersetzen (überschreibt nur Protokoll und HERKUNFT.md)"))
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / f"{name}_protokoll.json").write_text(json.dumps(prot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ziel / "HERKUNFT.md").write_text(herkunft, encoding="utf-8")
    print(f"geschrieben: {ziel / (name + '_protokoll.json')}, {ziel / 'HERKUNFT.md'}")


def annahmen(prot: dict) -> str:
    return (f"- Wind in {prot['wind_angehoben']} von {len(prot['stunden'])} Stunden auf mindestens {prot['wind_min']} m/s "
            f"angehoben (wind_gemessen bleibt im Protokoll).\n"
            f"- Windrichtung je Stunde im Protokoll (richtung_gemessen); PALM rechnet heute mit fester Richtung "
            f"{prot['richtung']}° ({prot['richtung_herkunft']}).\n"
            f"- Strahlung: {prot['strahlung']}.\n"
            f"- Modellzeit MEZ (UTC+1); in der Oberfläche liegt der Tag in MESZ (UTC+2).\n")


def hostrada_bauen(a, name: str, jetzt: str) -> tuple[dict, str]:
    """Antriebsreihe einer Zelle aus dem lokalen HOSTRADA-Spiegel (Projektleiter 22.12.2026, Festlegungen 4 und 5)."""
    from klimacheck_core import ablage
    from klimacheck_core.antrieb import sonnenhoehe
    from klimacheck_core.standort import lage_aus_paket, nach_wgs84
    if a.ganz:
        raise SystemExit("hostrada: --ganz nicht vorgesehen; Zeitraum mit --von/--bis")
    daten = ablage.wurzel()
    if a.wind_hoehe is None:
        wind_hoehe, hoehe_herkunft = hostrada.WIND_HOEHE_M, hostrada.MESSHOEHEN_FUNDSTELLE
    else:
        # wie messreihe.zuordnung: endliche Zahl über 0 bis 200 m (Projektleiter 22.12.2026, B8)
        wind_hoehe, hoehe_herkunft = messreihe.messhoehe_pruefen("wind", a.wind_hoehe), "überschrieben mit --wind-hoehe"
    beschreibungen = hostrada.beschreibungen(daten)      # Abbruch, wenn eine Beschreibung oder ihre SHA-256 fehlt (B9)
    zelle = (lage_aus_paket(a.paket)["zelle_3034"] if a.paket else
             {"rechtswert": a.zelle[0], "hochwert": a.zelle[1]})
    breite, laenge = nach_wgs84(zelle["rechtswert"], zelle["hochwert"], 3034)      # Zellmitte für die Sonnenhöhe
    von, bis = dt.date.fromisoformat(a.von), dt.date.fromisoformat(a.bis)
    if bis < von:
        raise SystemExit("--bis vor --von")
    # wie try: Vortag 0 Uhr bis Folgetag 1 Uhr (MEZ) = UTC eine Stunde früher; rsds eine Stunde darüber hinaus
    u0 = dt.datetime.combine(von - dt.timedelta(days=1), dt.time()) - MEZ
    u1 = dt.datetime.combine(bis + dt.timedelta(days=1), dt.time(1)) - MEZ
    werte, dateien = {}, []
    for var in hostrada.ANTRIEB:
        ende = u1 + dt.timedelta(hours=1) if var == "rsds" else u1
        zeiten, werte[var] = hostrada.zellwerte(daten, var, zelle, u0, ende)
        dateien += [hostrada.datei(daten, var, j, m) for j, m in hostrada.monate(u0, ende)]
    zeiten = [u0 + dt.timedelta(hours=k) for k in range(len(werte["tas"]))]
    sw = hostrada.global_um_stunde(werte["rsds"][:-1], werte["rsds"][1:])
    h = [sonnenhoehe(breite, laenge, z.timetuple().tm_yday, z.hour * 3600.0) for z in zeiten]
    try_dat = hostrada.try_der_zelle(daten, zelle)
    tabelle = hostrada.direktanteil_tabelle(try_dat, breite, laenge, a.direktanteil)
    dif = hostrada.diffus(sw, werte["clt"], h, tabelle)
    lw = hostrada.gegenstrahlung(werte["tas"], werte["tdew"], werte["clt"])
    stunden = []
    for k, z in enumerate(zeiten):
        stunden.append({"mez": z + MEZ, "t_c": round(float(werte["tas"][k]), 2), "rh": round(float(werte["hurs"][k]), 1),
                        "wind_gemessen": round(float(werte["sfcWind"][k]), 2),
                        "richtung_gemessen": float(werte["sfcWind_direction"][k]) % 360.0,
                        "p_hpa": float(werte["ps"][k]),                 # hPa trotz units „Pa“ (Festlegung 4)
                        "sw_global": round(float(sw[k]), 1), "sw_dif": round(float(dif[k]), 1),
                        "sw_dir": round(float(sw[k] - dif[k]), 1), "lw": round(float(lw[k]), 1),
                        "bedeckung_achtel": int(round(float(werte["clt"][k])))})
    tage = [von + dt.timedelta(days=k) for k in range((bis - von).days + 1)]
    angaben = hostrada.spiegel_angaben(daten, sorted(set(dateien)))
    from netCDF4 import Dataset
    with Dataset(dateien[0]) as d0:
        dank = str(getattr(d0, "acknowledgment", ""))
    prot = protokoll(stunden, a.wind_min, a.richtung, tage,
                     {"art": "HOSTRADA", "datei": f"{hostrada.VERSION} Zelle {zelle['rechtswert']}/{zelle['hochwert']}",
                      "version": "v1.0", "dateien": angaben, "zitierweise": hostrada.ZITIERWEISE,
                      "lizenz": hostrada.LIZENZ, "methodenquelle": hostrada.METHODENQUELLE, "acknowledgment": dank})
    prot.update(zelle_3034=zelle, messhoehen_m={"wind": wind_hoehe, "t": hostrada.T_HOEHE_M, "rh": hostrada.T_HOEHE_M},
                messhoehen_herkunft=hoehe_herkunft, direktanteil=tabelle,
                strahlung_ableitung={
                    "sw_global": "(rsds(t) + rsds(t+1 h))/2; rsds(t) = Mittel über [t−1 h, t) (time_bnds der Datei falsch)",
                    "sw_dif": f"sw_global·(1 − Direktanteil B/(B+D)), TRY {try_dat.name}, Auflösung {a.direktanteil}",
                    "lw": "flerchinger2009 Tab. 1/2: Dilley & O'Brien wolkenlos, Unsworth & Monteith Wolken, c = clt/8, "
                          "eo aus tdew (Magnus wie PALM)",
                    "zeitbezug": "tas, hurs, sfcWind, sfcWind_direction, ps, tdew, clt: Augenblickswerte zur vollen UTC-Stunde"})
    prot["strahlung"] = "abgeleitet aus HOSTRADA (Version 2, siehe strahlung_ableitung)"
    zeilen = [f"# Herkunft: {name}", "", f"Gebaut am {jetzt} mit `site/gemeinsam/scripts/reihe_bauen.py hostrada` aus dem "
              f"lokalen HOSTRADA-Spiegel, Zelle EPSG:3034 Rechtswert {zelle['rechtswert']}, Hochwert {zelle['hochwert']} "
              f"(Mitte {breite:.5f}° N, {laenge:.5f}° O).", "", "## Quelle", "",
              f"- Zitierweise: „{hostrada.ZITIERWEISE}“.", f"- Lizenz: {hostrada.LIZENZ}; Quellenvermerk: Deutscher Wetterdienst.",
              f"- Methodenquelle: {hostrada.METHODENQUELLE}.",
              "- Rastergröße, Format, Projektion und UTC-Bezug: DWD-Methodenseite "
              "(dwd.de/DE/leistungen/uhi/info_methodic/01_hostrada.html, Abruf 22.12.2026).",
              f"- Satellitendaten laut acknowledgment im Dateikopf: {dank}", "", "## Dateien", ""]
    zeilen += [f"- `{x['datei']}` sha256 `{x['sha256']}`, Abruf {x['abruf'] or 'nicht im Protokoll'}, {x['url']}" for x in angaben]
    zeilen += [f"- Datensatzbeschreibung `{x['datei']}` sha256 `{x['sha256']}`" for x in beschreibungen]
    zeilen += ["", "## Bearbeitung", "",
               "- t_c = tas, rh = hurs (2 m), wind = sfcWind (Messhöhe " + f"{wind_hoehe:g} m; {hoehe_herkunft}), "
               "richtung = sfcWind_direction (Nord als 0 und 360), p_hpa = ps (Werte in hPa, units-Attribut „Pa“ ignoriert); "
               "Augenblickswerte zur vollen UTC-Stunde. uhi nicht verwendet (in tas enthalten).",
               "- sw_global um die volle Stunde t = (rsds(t) + rsds(t+1 h))/2; rsds(t) ist das Mittel über [t−1 h, t) "
               "(time_bnds der Datei [t, t+1 h) falsch; geprüft am Juni 2026, Zelle Steinmühle).",
               f"- sw_dif = sw_global·(1 − Direktanteil), Direktanteil = Summe B/Summe (B+D) aus `{try_dat.name}` derselben "
               f"Zelle je Klasse ({a.direktanteil}; eigene Ableitung „Version 2“, Struktur nach TRY-Handbuch Kap. 4.6.2).",
               "- lw nach Flerchinger et al. (2009), Tab. 1 und 2: Lclr = 59,38 + 113,7·(To/273,16)^6 + 96,96·√(w/25), "
               "w = 4650·eo/To wie gedruckt (die Fußnote zu Tab. 1 nennt für w cm, der Zahlenwert entspricht mm bzw. "
               "kg/m²; Original Dilley & O'Brien nicht eingesehen), eo (kPa) aus tdew mit der Magnus-Formel wie PALM; εa = (1 − 0,84·c)·εclr + 0,84·c, "
               "εclr = Lclr/(σ·To^4), Ld = εa·σ·To^4, c = clt/8, σ = 5,67037E-08 wie PALM.",
               "- Zeitraum: Vortag 0 Uhr bis Folgetag 1 Uhr (MEZ) um die gewählten Tage.", "", "## Annahmen", "", annahmen(prot)]
    return prot, "\n".join(zeilen)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    u = ap.add_subparsers(dest="art", required=True)
    t = u.add_parser("try", help="DWD-Testreferenzjahr")
    t.add_argument("datei", type=Path)
    t.add_argument("--von", help="erster Tag, MM-TT")
    t.add_argument("--bis", help="letzter Tag, MM-TT")
    t.add_argument("--jahr", type=int, help="Kalenderjahr (Vorgabe aus dem Dateinamen: TRY2015 → 2015, TRY2045 → 2045)")
    c = u.add_parser("csv", help="eigene Stundenreihe")
    c.add_argument("datei", type=Path)
    messreihe.argumente(c)
    h = u.add_parser("hostrada", help="Zelle aus dem lokalen HOSTRADA-Spiegel")
    zort = h.add_mutually_exclusive_group(required=True)
    zort.add_argument("--zelle", nargs=2, type=int, metavar=("RECHTSWERT", "HOCHWERT"), help="Zellmitte EPSG:3034")
    zort.add_argument("--paket", type=Path, help="Standortpaket: Zelle der Gebietsmitte")
    h.add_argument("--von", required=True, help="erster Tag JJJJ-MM-TT (MEZ)")
    h.add_argument("--bis", required=True, help="letzter Tag JJJJ-MM-TT (MEZ)")
    h.add_argument("--wind-hoehe", type=float, default=None,
                   help=f"nur zum Überschreiben: Höhe von sfcWind über Grund in m (Vorgabe {hostrada.WIND_HOEHE_M:g} m "
                        "laut Datensatzbeschreibung, Abschnitt ABSTRACT)")
    h.add_argument("--direktanteil", default=hostrada.DIREKTANTEIL_VORGABE, choices=sorted(hostrada.DIREKTANTEIL_AUFLOESUNGEN),
                   help="Auflösung des Direktanteils B/(B+D) aus der TRY2015 Jahr derselben Zelle "
                        f"(Vorgabe {hostrada.DIREKTANTEIL_VORGABE}; n nur zum Überschreiben)")
    z = u.add_parser("zuordnen", help="Standort und Stationslage einer eigenen Messreihe nachtragen")
    z.add_argument("protokoll", type=Path)
    messreihe.argumente(z)
    z.add_argument("--angaben", required=True, help="woher die Angaben stammen (z. B. HERKUNFT.md der Rohdaten)")
    for p in (t, c, h):
        p.add_argument("--ziel", required=True, type=Path, help="neuer Ordner, z. B. <KC_DATEN>/projekte/<p>/klima/<name>")
        p.add_argument("--name", help="Name der Reihe (Vorgabe: Name des Zielordners)")
        p.add_argument("--wind-min", type=float, default=2.0)
        p.add_argument("--richtung", type=float, help="feste Richtung für PALM, Grad; sonst Mittel der Daten")
        p.add_argument("--ganz", action="store_true",
                       help="Gesamtreihe: alle Tage; Tag, Richtung und Mindestwind wählt der Fall (Kalender)")
        p.add_argument("--trocken", action="store_true")
        p.add_argument("--ersetzen", action="store_true", help="eine früher gebaute Reihe gleichen Namens überschreiben")
    a = ap.parse_args(argv)
    if a.art == "zuordnen":
        zu = messreihe.aus_argumenten(a)
        if zu is None:
            raise SystemExit("zuordnen: --standort und Lage angeben")
        d = json.loads(a.protokoll.read_text(encoding="utf-8"))
        if (d.get("quelle") or {}).get("art") in ("TRY", "HOSTRADA"):
            raise SystemExit("zuordnen gilt für eigene Messreihen; TRY und HOSTRADA tragen ihre Zelle selbst")
        messreihe.zuordnen(a.protokoll, zu, a.angaben)
        print(f"zugeordnet: {a.protokoll} → Standort {zu['standort']}, Zelle {zu['zelle_3034']}, Messhöhen {zu['messhoehen_m']}")
        return 0
    name = a.name or a.ziel.name
    if not re.fullmatch(r"[a-z0-9_\-]+", name):
        raise SystemExit("Name: a–z, 0–9, _ und -")
    jetzt = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    if a.art == "try":
        kopf, daten = try_lesen(a.datei)
        jahr = a.jahr or int((re.search(r"TRY(\d{4})", a.datei.name) or [None, 2015])[1])
        if jahr % 4 == 0:
            raise SystemExit(f"--jahr {jahr} ist ein Schaltjahr; das TRY hat 365 Tage")
        alle = try_stunden(daten, jahr)
        if a.ganz:
            if a.von or a.bis:
                raise SystemExit("--ganz oder --von/--bis")
            stunden = alle
            tage = tage_mit_fenster(stunden)
            von, bis = tage[0], tage[-1]
        else:
            if not (a.von and a.bis):
                raise SystemExit("--von und --bis angeben oder --ganz")
            von, bis = tag_lesen(a.von, jahr), tag_lesen(a.bis, jahr)
            if bis < von:
                raise SystemExit("--bis vor --von (über den Jahreswechsel nicht unterstützt)")
            # ein Tag davor (Vorlauf, Bodenstart) und bis 24 Uhr MESZ des letzten Tags
            a0 = dt.datetime.combine(von - dt.timedelta(days=1), dt.time())
            a1 = dt.datetime.combine(bis + dt.timedelta(days=1), dt.time(1))
            stunden = [s for s in alle if a0 <= s["mez"] <= a1]
            if len(stunden) != int((a1 - a0).total_seconds() // 3600) + 1:
                raise SystemExit("Zeitraum reicht über den Jahresanfang oder das Jahresende des TRY hinaus")
            tage = [von + dt.timedelta(days=k) for k in range((bis - von).days + 1)]
        prot = protokoll(stunden, a.wind_min, a.richtung, tage,
                         {"art": "TRY", "datei": a.datei.name, "sha256": sha256(a.datei), "kopf": kopf, "jahr": jahr})
        prot["kontrolle_rh_aus_x_max_abweichung"] = round(max(abs(magnus_rh(s["t_c"], s["q_gkg"], s["p_hpa"]) - s["rh"])
                                                              for s in prot["stunden"]), 1)
        herkunft = (f"# Herkunft: {name}\n\nGebaut am {jetzt} mit `site/gemeinsam/scripts/reihe_bauen.py try` aus "
                    f"`{a.datei.name}` (sha256 `{prot['quelle']['sha256']}`).\n\n## Quelle\n\n"
                    "DWD-Testreferenzjahr (ortsgenaue TRY, Projekt von BBR und DWD; Aufbau und Zeitbezug laut "
                    "TRY-Handbuch, Juli 2017). Kopf der Datei:\n\n" + "\n".join(f"    {z}" for z in kopf) +
                    f"\n\nAbruf, Lizenz und Ort der Zelle: siehe HERKUNFT.md im Ordner der Rohdaten "
                    f"(`{rel(a.datei.parent, a.ziel)}`); dort von Hand festzuhalten.\n\nQuellenvermerk bei Weitergabe (GeoNutzV § 3): "
                    "„Quelle: Deutscher Wetterdienst (DWD) / Bundesinstitut für Bau-, Stadt- und Raumforschung (BBSR), "
                    "bearbeitet (KlimaCheck reihe_bauen.py)“.\n\n## Auswahl\n\n"
                    + (f"Gesamtreihe: das ganze Jahr, Kalenderjahr gesetzt auf {jahr} (das TRY hat kein Jahr). Nutzbar "
                       f"sind die Tage {von:%m-%d} bis {bis:%m-%d} (Vortag und Folgetag nötig). Tag, Mindestwind und "
                       "Richtung für PALM legt jeder Fall fest (klimacheck_core.antrieb.reihe_ausschnitt); die Werte "
                       "unten gelten für die Gesamtreihe.\n\n" if a.ganz else
                       f"Tage {von:%m-%d} bis {bis:%m-%d}, Kalenderjahr gesetzt auf {jahr} (das TRY hat kein Jahr); "
                       "dazu der Vortag für Vorlauf und Bodenstart.\n\n") + "## Verarbeitung\n\n"
                    "- Werte zur vollen Stunde h (MEZ): t, RF, x, B, D als Mittel der Zeilen h und h+1 (t und RF "
                    "sind ½ h vor HH gemessen, B und D Mittel der vergangenen Stunde); Wind, Richtung, Druck und A "
                    "aus Zeile h.\n- Globalstrahlung = B + D, diffus = D, langwellig = A.\n"
                    f"- Gegenprobe rH aus x und p (Magnus): größte Abweichung {prot['kontrolle_rh_aus_x_max_abweichung']} "
                    "Prozentpunkte.\n\n## Annahmen\n\n" + annahmen(prot))
    elif a.art == "hostrada":
        prot, herkunft = hostrada_bauen(a, name, jetzt)
    else:
        roh = a.datei.parent / "HERKUNFT.md"
        if not roh.exists():
            raise SystemExit(f"{roh} fehlt: Neben der CSV muss stehen, woher die Daten kommen (Anbieter/Gerät, Ort, "
                             "Messhöhe, Zeitraum, Abruf, Lizenz, Bearbeitung)")
        stunden = csv_stunden(a.datei)
        tage = (tage_mit_fenster(stunden) if a.ganz else
                sorted({s["mez"].date() for s in stunden})[1:-1] or sorted({s["mez"].date() for s in stunden}))
        prot = protokoll(stunden, a.wind_min, a.richtung, tage,
                         {"art": "CSV", "datei": a.datei.name, "sha256": sha256(a.datei),
                          "herkunft_roh": roh.read_text(encoding="utf-8")})
        zu = messreihe.aus_argumenten(a)
        if zu is not None:
            prot.update(zu)
        herkunft = (f"# Herkunft: {name}\n\nGebaut am {jetzt} mit `site/gemeinsam/scripts/reihe_bauen.py csv` aus "
                    f"`{rel(a.datei, a.ziel)}` (sha256 `{prot['quelle']['sha256']}`).\n\n## Angaben zu den Rohdaten "
                    f"(aus `{rel(roh, a.ziel)}`)\n\n" + roh.read_text(encoding="utf-8").strip() + "\n\n## Annahmen\n\n" + annahmen(prot)
                    + (messreihe.herkunft_text(zu, "Aufruf reihe_bauen.py csv") if zu else
                       "\n## Standort und Stationslage\n\n- Nicht zugeordnet: vor der Verwendung in einem Fall mit "
                       "`reihe_bauen.py zuordnen` nachtragen.\n"))
    if a.ganz:
        prot["gesamt"] = True
        prot["richtung_herkunft"] = ("--richtung" if a.richtung is not None else
                                     "Vektormittel über alle Tage (Übersicht); jeder Fall mittelt für seinen Tag neu")
    schreiben(a.ziel, name, prot, herkunft, a.trocken, a.ersetzen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
