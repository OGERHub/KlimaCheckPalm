#!/usr/bin/env python3
"""Messreihe (Antrieb für PALM) aus einem Testreferenzjahr oder einer von Hand zusammengestellten CSV bauen.

Ergebnis ist dasselbe Zwischenformat, das antrieb_bauen.py aus Stationsdaten schreibt
(<name>_protokoll.json, gelesen von klimacheck_core.antrieb.reihe_laden; docs/palm/antrieb-wege.md,
Abschnitt 3), dazu HERKUNFT.md. Liegt das Ergebnis unter <KC_DATEN>/projekte/<projekt>/klima/<name>/,
erscheint es in der Weboberfläche unter „Wetter“ → „Messreihen“. Nichts wird abgerufen; die Eingaben legt
man vorher selbst ab (Ablage: docs/palm/antrieb-wege.md, Abschnitt 7).

  try   DWD-Testreferenzjahr (*.dat, Format laut TRY-Handbuch 2017): gewählter Zeitraum einer TRY-Zelle
        oder mit --ganz das ganze Jahr als Gesamtreihe (Tag, Mindestwind und Richtung wählt dann der Fall;
        in der Oberfläche über den Kalender).
        $PY site/gemeinsam/scripts/reihe_bauen.py try <TRY….dat> --von 07-24 --bis 07-26 \\
            --ziel <KC_DATEN>/projekte/<projekt>/klima/<name> [--jahr 2045] [--richtung 180]
        $PY site/gemeinsam/scripts/reihe_bauen.py try <KC_DATEN>/gemeinsam/klima/try/<kachel>/TRY2015_<kachel>_Somm.dat \\
            --ganz --ziel <KC_DATEN>/gemeinsam/klima/try/<kachel>/reihen/try2015_somm_<kachel>
  csv   Eigene Stundenreihe (Ecowitt, Weather Underground, Logger …), von Hand in die Spalten unten gebracht.
        Neben der CSV muss eine HERKUNFT.md liegen (Anbieter/Gerät, Ort, Messhöhe, Zeitraum, Abruf, Lizenz,
        Bearbeitung); sie wird ins Ergebnis übernommen.
        $PY site/gemeinsam/scripts/reihe_bauen.py csv <reihe.csv> --ziel <…>/klima/<name> [--ganz] \\
            [--standort <projekt> --lage-wgs84 <breite> <länge> | --lage <rw> <hw> --epsg <code>] [--messhoehe wind=8 …] \\
            [--zeitbezug mittel_um|stunde_davor|stunde_danach] [--nicht-verwenden <spalte> …]
        --ganz: Gesamtreihe wie bei try (Tag, Richtung und Mindestwind je Fall).
        --zeitbezug (Vorgabe mittel_um, in HERKUNFT.md vermerkt): mittel_um = Mittel um die volle Stunde oder
        Augenblickswert; stunde_davor = Mittel der Stunde davor (Wert zur Stunde h aus den Zeilen h und h+1);
        stunde_danach = Mittel der Stunde danach (aus h−1 und h). Skalare und Wind als Mittel, Richtung als
        Vektormittel; die Stunde ohne Partner am Rand entfällt.
        --nicht-verwenden: unbekannte Spalten ausdrücklich übergehen (genau die unbekannten, sonst Abbruch).
        Standort und Stationslage sind Pflicht, bevor die Reihe in einem Fall verwendet wird (Projektleiter
        22.12.2026, Festlegung 6); beim Import oder nachträglich mit „zuordnen“. In der Weboberfläche: „Reihe
        hochladen“ (immer als Gesamtreihe, Herkunftsangaben im Dialog; Block C, creu 24.12.2026).
  zuordnen  Standort, Stationslage und Messhöhen einer gebauten eigenen Messreihe nachtragen (Protokoll und HERKUNFT.md).
        $PY site/gemeinsam/scripts/reihe_bauen.py zuordnen <…>_protokoll.json --standort <projekt> \\
            --lage <rw> <hw> --epsg 25832 --messhoehe wind=8 --messhoehe t=2 --messhoehe rh=2 --angaben "<woher>"
  periode   Periodenmerker einer Gesamtreihe anlegen oder entfernen (benannter Zeitraum, im Kalender wählbar; eigene
        Datei <name>_perioden.json neben dem Protokoll, das Protokoll bleibt unverändert; DECISIONS W4).
        $PY site/gemeinsam/scripts/reihe_bauen.py periode <…>_protokoll.json --name Hitze --von 2015-07-08 \\
            --bis 2015-07-10 [--bemerkung "…"]
        $PY site/gemeinsam/scripts/reihe_bauen.py periode <…>_protokoll.json --entfernen Hitze
  hostrada  Antriebsreihe einer 1-km-Zelle aus dem lokalen HOSTRADA-Spiegel (hostrada_holen.py); Umrechnungen siehe
        klimacheck_core.hostrada. Fehlt ein Monat: Abbruch.
        $PY site/gemeinsam/scripts/reihe_bauen.py hostrada (--zelle <rw> <hw> | --paket <paketordner>) \\
            --von 2026-06-10 --bis 2026-06-12 [--wind-hoehe <m>] [--direktanteil n] --ziel <…>/<name>
        Windhöhe 10 m laut Datensatzbeschreibung; Direktanteil N × Sonnenhöhe (Projektleiter 22.12.2026).

CSV-Spalten (Komma und Punkt als Dezimalzeichen oder deutsches Excel: Semikolon mit Dezimalkomma oder -punkt, ohne
Tausendertrennzeichen; UTF-8 oder Windows-1252; eine Zeile je volle Stunde, lückenlos; Spaltennamen ohne Rand und
Groß-/Kleinschreibung, jede nur einmal; ganz leere Zeilen am Ende werden übergangen):
  zeit_utc   Zeit in UTC ohne Versatz, volle Stunde: ISO (2026-06-27T12:00:00) oder
             TT.MM.JJJJ HH:MM[:SS] (27.06.2026 12:00)                                    Pflicht
  t_c        Lufttemperatur 2 m, °C, −60 bis 60                                      Pflicht
  rh         relative Feuchte, %, 0 bis 100                                          Pflicht
  wind       Windgeschwindigkeit in der Messhöhe (--messhoehe wind=M; ohne Angabe gilt
             im Fallbau die vermerkte Annahme 10 m), m/s, 0 bis 75 (WMO-No. 8)        Pflicht
  richtung   Windrichtung, Grad (Herkunft, 0/360 = Nord), 0 bis 360, leer erlaubt;
             bei Wind 0 zählt sie nicht als Richtung                                 optional
  p_hpa      Luftdruck in Standorthöhe, hPa, 800 bis 1100; Lücken linear zwischen
             Messwerten gefüllt, am Rand der nächste Messwert; ganz ohne Druck
             1000 hPa (Annahme); gefüllte Stunden mit p_hpa_herkunft im Protokoll     optional
  sw_global, sw_dif, lw   Global-, Diffus-, langwellige Gegenstrahlung, W/m², horizontal,
                          Zeitbezug wie --zeitbezug; nur alle drei oder keine           optional
                          sw_global und sw_dif ab −4 (BSRN, physikalisch möglich), darunter
                          abgelehnt (Fehlkennung wie −999); höchstens Sa·1,5·µ0^1,2 + 100
                          bzw. Sa·0,95·µ0^1,2 + 50 (BSRN; Sa = 1368 · 1,034 W/m², µ0 größter
                          Kosinus des Zenitwinkels ± 1 h um den Bezugszeitpunkt, ohne Lage 1);
                          lw 40 bis 700 (BSRN); diffus über global wird nie abgelehnt. Gerechnet wird mit global ≥ 0 und diffus zwischen 0
                          und global (antrieb.reihe_laden), Protokoll und CSV behalten den
                          Messwert; sw_dir im Protokoll aus den begrenzten Werten (global −2,
                          diffus −3 ergibt 0). Anzahl negativer Werte und Einstufung diffus
                          über global (minimal oder groß, antrieb.strahlung_pruefen; ohne
                          Stationslage nicht möglich) stehen bei Abweichungen in HERKUNFT.md
                          und in der Ausgabe; zuordnen stuft dann mit der neuen Lage ein.
  wasser_c   Wassertemperatur, °C, −2 bis 40 (WMO-No. 8, Meeresoberfläche)           optional
Andere Spalten nur mit --nicht-verwenden (HERKUNFT.md nennt sie). Geprüft wird je Originalzeile mit Zeilennummer
(klimacheck_core.reihen_import.csv_lesen, auch für den Upload): keine Doppelten, keine leeren Pflichtwerte, nur
endliche Zahlen, Wertebereiche. Feste Richtung (--richtung): verboten, wenn Stunden mit Wind über 0 eine Richtung
haben; Pflicht, wenn es Wind über 0, aber keine Richtung gibt; bei durchgehender Windstille angenommen, ohne Angabe
steht keine Richtung im Protokoll (Herkunft „Windstille“).

Annahmen (stehen im Protokoll und in HERKUNFT.md):
- Wind wie gemessen (wind = wind_gemessen, DECISIONS W1): Die Reihe hebt nichts an; den Mindestwind setzt jeder Fall
  nach Rechenart (klimacheck_core.fallrezept.MINDESTWIND_VORGABE, angewandt in antrieb.reihe_ausschnitt).
- Die Richtung ist im Protokoll je Stunde erhalten (richtung_gemessen). LES rechnet mit der Richtung je Stunde;
  Oberflächenmodus und RANS rechnen mit fester Richtung (DECISIONS W2): --richtung oder, ohne Angabe, das mit der
  Windgeschwindigkeit gewichtete Richtungsmittel der gewählten Tage (6–20 Uhr MESZ; dort leer: alle Stunden mit Wind
  und Richtung, vermerkt); ebenso LES bei
  vorgegebener Richtung oder ganz ohne gemessene Richtung. Jeder Fall mittelt die feste Richtung für seinen Tag neu
  (6–20 Uhr Ortszeit des Lauftags, antrieb.richtung_des_falls), außer sie ist mit --richtung vorgegeben; der Wert im
  Protokoll (6–20 Uhr MESZ, unverändert) ist nur eine Übersicht. Grundsatz W2: Wind über 0 ohne Richtung kommt in
  keiner Rechnung vor; --richtung nur, wenn die CSV Wind, aber keine Richtung hat; durchgehend windstill ohne
  Angabe: Richtung null, Herkunft „Windstille“.
- Modellzeit = MEZ (UTC+1) wie bei den Stationsreihen.
TRY-Zeitbezug (Handbuch, Abschnitt 3.1): t und RF ½ h vor der Stunde HH, Wind 10-min-Mittel vor HH, B und D
Mittel der vergangenen Stunde, A zur vollen Stunde, alles MEZ, HH 1..24. Werte zur vollen Stunde h: t, RF, x, B,
D als Mittel der Zeilen h und h+1; Wind, Richtung, Druck und A aus Zeile h. Das Kalenderjahr fehlt im TRY;
--jahr setzt es (Vorgabe 2015 bzw. 2045 aus dem Dateinamen, beide keine Schaltjahre).
Gesamtreihe (--ganz): nutzbar sind die Tage mit Vortag 0 Uhr MEZ minus 1 h bis Folgetag 1 Uhr MEZ (reicht für einen
Lauf ab 0 Uhr Ortszeit mit 24 h Vorlauf, auch im Sommer ab 0 Uhr MESZ); beim TRY der 03.01. bis 30.12.
Rechenregeln, Prüfungen und Texte: klimacheck_core.reihen_import (eine Fassung für Kommandozeile und Oberfläche).
"""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from daten import sha256  # noqa: E402,F401  (eine Stelle für Prüfsummen)
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core import antrieb, hostrada, messreihe, perioden, reihen_import as ri  # noqa: E402
from klimacheck_core.antrieb import richtungsmittel  # noqa: E402,F401
from klimacheck_core.meldungen import Meldung  # noqa: E402

MEZ = ri.MEZ
TRY_SPALTEN = ri.TRY_SPALTEN
PFLICHT_CSV = ri.PFLICHT_CSV
rel = ri.rel
magnus_rh = ri.magnus_rh
annahmen = ri.annahmen
tage_mit_fenster = ri.tage_mit_fenster


def _kommandozeile(fn):
    """Meldung des Kernmoduls wie bisher als SystemExit (Text der Meldung)."""
    @functools.wraps(fn)
    def aufruf(*a, **k):
        try:
            return fn(*a, **k)
        except Meldung as e:
            raise SystemExit(str(e)) from None
    return aufruf


try_lesen = _kommandozeile(ri.try_lesen)
tag_lesen = _kommandozeile(ri.tag_lesen)
try_stunden = ri.try_stunden
csv_stunden = _kommandozeile(ri.csv_stunden)
protokoll = _kommandozeile(ri.protokoll)


@_kommandozeile
def schreiben(ziel: Path, name: str, prot: dict, herkunft: str, trocken: bool, ersetzen: bool = False) -> None:
    print(ri.zusammenfassung(name, prot))
    if trocken:
        print("trocken: nichts geschrieben")
        return
    ri.schreiben(ziel, name, prot, herkunft, ersetzen)
    print(f"geschrieben: {ziel / (name + '_protokoll.json')}, {ziel / 'HERKUNFT.md'}")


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
    # Wie tage_mit_fenster: im Sommer 24 h vor Mitternacht MESZ, auch am ersten angebotenen Tag.
    u0 = dt.datetime.combine(von - dt.timedelta(days=1), dt.time()) - MEZ - dt.timedelta(hours=1)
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
    prot = protokoll(stunden, a.richtung, tage,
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
               f"- Zeitraum: {u0:%Y-%m-%d %H:%M} bis {u1:%Y-%m-%d %H:%M} UTC, einschließlich Vorlauf.",
               "", "## Annahmen", "", annahmen(prot)]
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
    c.add_argument("--zeitbezug", choices=ri.ZEITBEZUG, default="mittel_um",
                   help="Zeitbezug der Zeilen: mittel_um (Vorgabe, Mittel um die volle Stunde oder Augenblickswert), "
                        "stunde_davor, stunde_danach")
    c.add_argument("--nicht-verwenden", nargs="+", metavar="SPALTE", default=None,
                   help="unbekannte Spalten ausdrücklich nicht verwenden (genau die unbekannten)")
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
    pe = u.add_parser("periode", help="Periodenmerker einer Gesamtreihe anlegen oder entfernen")
    pe.add_argument("protokoll", type=Path)
    pe.add_argument("--name", help="Name des Merkers (1–40 Zeichen, je Reihe eindeutig)")
    pe.add_argument("--von", help="erster Tag JJJJ-MM-TT (Modellzeit)")
    pe.add_argument("--bis", help="letzter Tag JJJJ-MM-TT")
    pe.add_argument("--bemerkung", default="", help="kurze Bemerkung")
    pe.add_argument("--entfernen", metavar="NAME", help="Merker dieses Namens entfernen")
    for p in (t, c, h):
        p.add_argument("--ziel", required=True, type=Path, help="neuer Ordner, z. B. <KC_DATEN>/projekte/<p>/klima/<name>")
        p.add_argument("--name", help="Name der Reihe (Vorgabe: Name des Zielordners)")
        p.add_argument("--richtung", type=float, help="feste Richtung für PALM, Grad; sonst Mittel der Daten")
        p.add_argument("--ganz", action="store_true",
                       help="Gesamtreihe: alle Tage; Tag, Richtung und Mindestwind wählt der Fall (Kalender)")
        p.add_argument("--trocken", action="store_true")
        p.add_argument("--ersetzen", action="store_true", help="eine früher gebaute Reihe gleichen Namens überschreiben")
    return _ausfuehren(ap.parse_args(argv))


def _ausfuehren(a) -> int:
    if a.art == "periode":
        if a.entfernen:
            if a.name or a.von or a.bis:
                raise SystemExit("periode: --entfernen oder --name/--von/--bis")
            rest = _kommandozeile(perioden.entfernen)(a.protokoll, a.entfernen)
            print(f"entfernt: {a.entfernen}; Merker jetzt: {', '.join(m['name'] for m in rest) or 'keine'}")
            return 0
        if not (a.name and a.von and a.bis):
            raise SystemExit("periode: --name, --von und --bis angeben (oder --entfernen NAME)")
        m = _kommandozeile(perioden.anlegen)(a.protokoll, a.name, a.von, a.bis, a.bemerkung)
        print(f"angelegt: {m['name']} {m['von']} bis {m['bis']} in {perioden.pfad(a.protokoll)}")
        return 0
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
    name = _kommandozeile(ri.name_pruefen)(a.name or a.ziel.name)
    jetzt = ri.jetzt_utc()
    if a.art == "try":
        prot, herkunft = _kommandozeile(ri.try_reihe)(a.datei, name, a.ziel, jahr=a.jahr, ganz=a.ganz, von=a.von, bis=a.bis,
                                                      richtung=a.richtung, jetzt=jetzt)
    elif a.art == "hostrada":
        prot, herkunft = hostrada_bauen(a, name, jetzt)
    else:
        roh = a.datei.parent / "HERKUNFT.md"
        if not roh.exists():
            raise SystemExit(f"{roh} fehlt: Neben der CSV muss stehen, woher die Daten kommen (Anbieter/Gerät, Ort, "
                             "Messhöhe, Zeitraum, Abruf, Lizenz, Bearbeitung)")
        zu = messreihe.aus_argumenten(a)
        inhalt, kodierung = _kommandozeile(ri.csv_dekodieren)(a.datei.read_bytes())
        g = _kommandozeile(ri.csv_lesen)(inhalt, nicht_verwenden=a.nicht_verwenden, zeitbezug=a.zeitbezug,
                                         kodierung=kodierung, lage=antrieb.lage_wgs84((zu or {}).get("station_lage")))
        prot, herkunft = _kommandozeile(ri.csv_reihe)(a.datei, roh, name, a.ziel, ganz=a.ganz, richtung=a.richtung,
                                                      zu=zu, jetzt=jetzt, gelesen=g)
        print("Einlesen:\n" + ri.einlesen_text(g).rstrip("\n"))
        s = g["strahlung"]                            # dieselben Zahlen wie in HERKUNFT.md (Originalzeilen)
        if s is not None and s["begrenzt"]:
            print("Strahlung:\n" + antrieb.strahlung_text(s).split("\n- Gerechnet")[0])
    schreiben(a.ziel, name, prot, herkunft, a.trocken, a.ersetzen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
