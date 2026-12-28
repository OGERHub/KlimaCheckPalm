"""Reihen-Import: Testreferenzjahr (TRY) und eigene CSV → Messreihe, Ablage der TRY-Dateien einer Kachel.

Eine Fassung der Rechenregeln für die Kommandozeile (site/gemeinsam/scripts/reihe_bauen.py, try_holen.py) und den
Upload in der Weboberfläche (DECISIONS W5, Block C, creu 24.12.2026). Ergebnis ist das Zwischenformat
<name>_protokoll.json (docs/palm/antrieb-wege.md, Abschnitt 3), gelesen von klimacheck_core.antrieb.reihe_laden,
dazu HERKUNFT.md. Fehler sind Meldungen mit Sprachschlüssel (de/en); die Skripte machen daraus SystemExit.

TRY-Zeitbezug (Handbuch, Abschnitt 3.1): t und RF ½ h vor der Stunde HH, Wind 10-min-Mittel vor HH, B und D Mittel
der vergangenen Stunde, A zur vollen Stunde, alles MEZ, HH 1..24. Werte zur vollen Stunde h: t, RF, x, B, D als Mittel
der Zeilen h und h+1; Wind, Richtung, Druck und A aus Zeile h.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import shutil
import zipfile
from pathlib import Path

from .antrieb import (RICHTUNG_AUFGEHOBEN, STRAHLUNG_MIN_W_M2, lage_wgs84, richtungsmittel, strahlung_pruefen, strahlung_rechenwerte,
                      strahlung_text)
from .meldungen import Meldung

MEZ = dt.timedelta(hours=1)
TRY_SPALTEN = ("RW", "HW", "MM", "DD", "HH", "t", "p", "WR", "WG", "N", "x", "RF", "B", "D", "A", "E", "IL")
TRY_STUNDEN = 8760
DAT = re.compile(r"TRY(\d{4})_(\w+?)_(Jahr|Somm|Wint)\.dat$")
QUELLENVERMERK = "Quelle: Deutscher Wetterdienst (DWD) / Bundesinstitut für Bau-, Stadt- und Raumforschung (BBSR)"
NAME = re.compile(r"[a-z0-9_\-]{1,80}")
# Fenster eines Falls aus einer Gesamtreihe: Vortag 0 Uhr MEZ minus 1 h bis Folgetag 1 Uhr MEZ, passend zu
# antrieb.reihe_ausschnitt bei 24 h Vorlauf und Sommerzeit (Lauf ab 0 Uhr MESZ; creu 24.12.2026)
FENSTER_VOR_H = 1
FENSTER_STUNDEN = 51


def rel(pfad: Path, ziel: Path) -> str:
    """Pfad relativ zum Zielordner, damit HERKUNFT.md beim Umzug des Datenordners stimmt."""
    return os.path.relpath(Path(pfad).resolve(), Path(ziel).resolve())


def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def magnus_rh(t_c: float, x_gkg: float, p_hpa: float) -> float:
    """Nur zur Gegenprobe: rH aus Mischungsverhältnis (Magnus über Wasser)."""
    e = x_gkg / 1000.0 * p_hpa / (0.622 + x_gkg / 1000.0)
    es = 6.112 * math.exp(17.62 * t_c / (243.12 + t_c))
    return 100.0 * e / es


# ---------------------------------------------------------------- TRY
def try_lesen(datei: Path, text: str | None = None) -> tuple[list[str], list[dict]]:
    """Kopf und Zeilen einer TRY-Datei (Format laut TRY-Handbuch 2017); genau 8760 Stunden."""
    name = Path(datei).name
    zeilen = (Path(datei).read_text(encoding="latin-1") if text is None else text).splitlines()
    try:
        ende = next(i for i, z in enumerate(zeilen) if z.strip() == "***")
    except StopIteration:
        raise Meldung("msg.series_import.try_header_end_missing",
                      f"{name}: Kopfende '***' fehlt; kein TRY-Format nach Handbuch 2017", file=name) from None
    kopf = [z.rstrip() for z in zeilen[:ende] if z.strip()]
    daten = []
    for nr, z in enumerate(zeilen[ende + 1:], start=ende + 2):
        teile = z.split()
        if not teile:
            continue
        if len(teile) != len(TRY_SPALTEN):
            raise Meldung("msg.series_import.try_row_columns",
                          f"{name}: Zeile {nr} mit {len(teile)} statt {len(TRY_SPALTEN)} Werten",
                          file=name, line=nr, count=len(teile), expected=len(TRY_SPALTEN))
        try:
            daten.append({k: float(v) for k, v in zip(TRY_SPALTEN, teile)})
        except ValueError:
            raise Meldung("msg.series_import.try_row_invalid", f"{name}: Zeile {nr} enthält keine Zahlen",
                          file=name, line=nr) from None
    if len(daten) != TRY_STUNDEN:
        raise Meldung("msg.series_import.try_hours", f"{name}: {len(daten)} Stunden statt {TRY_STUNDEN}",
                      file=name, count=len(daten), expected=TRY_STUNDEN)
    return kopf, daten


def try_jahr(dateiname: str, jahr: int | None = None) -> int:
    """Kalenderjahr für ein TRY (es hat keins): Vorgabe aus dem Dateinamen (TRY2015 → 2015), kein Schaltjahr."""
    j = jahr or int((re.search(r"TRY(\d{4})", dateiname) or [None, 2015])[1])
    if j % 4 == 0:
        raise Meldung("msg.series_import.try_leap_year", f"--jahr {j} ist ein Schaltjahr; das TRY hat 365 Tage", year=j)
    return j


def tag_lesen(text: str, jahr: int) -> dt.date:
    m = re.fullmatch(r"(?:\d{4}-)?(\d{1,2})-(\d{1,2})", text.strip())
    if not m:
        raise Meldung("msg.series_import.date_invalid", f"Datum {text!r}: MM-TT oder JJJJ-MM-TT", value=text)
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
CSV_SPALTEN = PFLICHT_CSV + ("richtung", "p_hpa", "sw_global", "sw_dif", "lw", "wasser_c")
# Wertebereiche je Spalte (Block C, creu 24.12.2026); None = ohne Grenze.
# - wind 0 bis 75 m/s und wasser_c −2 bis 40 °C: Messbereiche nach WMO-No. 8 (2008), Annex 1.B, 5.1 Wind speed und
#   1.3 Sea surface temperature (S. I.1–19, I.1–20; literatur.bib wmo_no8_2008; Wasser als Meeresoberfläche).
# - lw 40 bis 700 W/m²: BSRN, Physically Possible Limits für LWdn (Long und Dutton 2002, S. 1).
# - sw_global und sw_dif ab −4 W/m² (BSRN; Rechenwert dann 0, antrieb.strahlung_rechenwerte), darunter Fehlkennung wie
#   −999; die Obergrenze hängt vom Sonnenstand ab (strahlung_obergrenzen). Diffus über global wird nie abgelehnt, nur
#   eingestuft (antrieb.strahlung_pruefen).
CSV_BEREICHE = {"t_c": (-60.0, 60.0), "rh": (0.0, 100.0), "wind": (0.0, 75.0), "richtung": (0.0, 360.0),
                "p_hpa": (800.0, 1100.0), "sw_global": (STRAHLUNG_MIN_W_M2, None), "sw_dif": (STRAHLUNG_MIN_W_M2, None),
                "lw": (40.0, 700.0),
                "wasser_c": (-2.0, 40.0)}
# Obergrenzen der Kurzwelle nach BSRN (Physically Possible Limits, S. 1): global ≤ Sa·1,5·µ0^1,2 + 100, diffus ≤
# Sa·0,95·µ0^1,2 + 50 W/m². Sa = PALM solar_constant 1368 W/m² (basic_constants_and_equations_mod.f90, Z. 57) · 1,034
# (größter Wert im Jahr, Sonnennähe). µ0 = größter Kosinus des Zenitwinkels innerhalb ± 1 h um den Bezugszeitpunkt
# der Zeile (antrieb.cos_zenit), nachts 0; ohne Lage µ0 = 1 (Festlegung creu 24.12.2026).
SOLARKONSTANTE_PALM_W_M2 = 1368.0
SA_W_M2 = SOLARKONSTANTE_PALM_W_M2 * 1.034
SW_GLOBAL_MAX = (1.5, 100.0)            # Faktor auf Sa·µ0^1,2, Zuschlag W/m²
SW_DIF_MAX = (0.95, 50.0)
MU0_ZEITRAUM_S = 3600.0
# Zeitbezug der CSV (Pflichtangabe beim Upload, Kommandozeile --zeitbezug; creu 24.12.2026). Bezugszeitpunkt einer
# Zeile für den Sonnenstand: Mittel um die volle Stunde oder Augenblickswert = h, Mittel der Stunde davor = h − 30 min,
# Mittel der Stunde danach = h + 30 min.
ZEITBEZUG = ("mittel_um", "stunde_davor", "stunde_danach")
ZEITBEZUG_VERSATZ_MIN = {"mittel_um": 0, "stunde_davor": -30, "stunde_danach": 30}
ZEITBEZUG_TEXT = {"mittel_um": "Mittel um die volle Stunde oder Augenblickswert (Werte unverändert)",
                  "stunde_davor": "Mittel der Stunde davor (Wert zur Stunde h aus den Zeilen h und h+1)",
                  "stunde_danach": "Mittel der Stunde danach (Wert zur Stunde h aus den Zeilen h−1 und h)"}
DRUCK_ANNAHME_HPA = 1000.0
CSV_VORLAGE = ("zeit_utc,t_c,rh,wind,richtung,p_hpa,sw_global,sw_dif,lw,wasser_c\n"
               "2026-06-27T00:00:00,18.4,71,1.2,240,1003.5,0,0,330,\n"
               "2026-06-27T01:00:00,17.9,74,0.8,235,1003.4,0,0,328,\n")
_ZEIT_DE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?")


def csv_dekodieren(inhalt: bytes) -> tuple[str, str]:
    """Text und Kodierung einer CSV: UTF-8 (mit oder ohne BOM), sonst Windows-1252 (deutsches Excel)."""
    try:
        return inhalt.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        pass
    try:
        return inhalt.decode("cp1252"), "windows-1252"
    except UnicodeDecodeError:
        raise Meldung("msg.series_import.csv_encoding", "Die CSV ist weder UTF-8 noch Windows-1252") from None


def _zeit_csv(roh: str, nr: int) -> dt.datetime:
    """Zeit einer Zeile in UTC: ISO (2026-06-27T13:00:00, ohne Versatz, Z erlaubt) oder TT.MM.JJJJ HH:MM[:SS]."""
    wert = (roh or "").strip()
    m = _ZEIT_DE.fullmatch(wert)
    try:
        utc = (dt.datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4]), int(m[5]), int(m[6] or 0)) if m else
               dt.datetime.fromisoformat(wert.removesuffix("Z")))
    except ValueError:
        raise Meldung("msg.series_import.csv_time_invalid",
                      f"Zeile {nr}: Zeit {wert!r} ist weder ISO-Zeit noch TT.MM.JJJJ HH:MM (UTC)",
                      line=nr, value=wert) from None
    if utc.tzinfo is not None:
        raise Meldung("msg.series_import.csv_time_offset",
                      f"Zeile {nr}: Zeit {wert!r} mit Versatz; zeit_utc ohne Versatz in UTC angeben", line=nr, value=wert)
    if utc.minute or utc.second or utc.microsecond:
        raise Meldung("msg.series_import.csv_time_not_full_hour", f"Zeile {nr}: Zeit {wert!r} ist keine volle Stunde",
                      line=nr, value=wert)
    return utc


def sw_dir_begrenzt(sw_global: float, sw_dif: float) -> float:
    """sw_dir im Protokoll aus den begrenzten Werten (antrieb.strahlung_rechenwerte): global und diffus erst auf ≥ 0,
    diffus dann auf höchstens global (Nachtrag creu 24.12.2026; global −2, diffus −3 ergibt 0, nicht 1). Auch für den
    Stationsweg (station_antrieb.py, Abschlusskorrektur creu 24.12.2026)."""
    g, d = strahlung_rechenwerte([sw_global], [sw_dif])
    return round(float(g[0] - d[0]), 1)


def mu0_max(t_bezug: dt.datetime, lage: tuple[float, float] | None) -> float:
    """Größter Kosinus des Zenitwinkels innerhalb ± 1 h um t_bezug (UTC), nachts 0; ohne Lage 1 (BSRN-Obergrenzen).
    Genau: Randpunkte und, falls im Fenster, der Sonnenhöchststand der PALM-Sonnenformel (Stundenwinkel 0)."""
    if lage is None:
        return 1.0
    from .antrieb import cos_zenit
    a, b = t_bezug - dt.timedelta(seconds=MU0_ZEITRAUM_S), t_bezug + dt.timedelta(seconds=MU0_ZEITRAUM_S)

    def cz(t: dt.datetime) -> float:
        return cos_zenit(lage[0], lage[1], t.timetuple().tm_yday, t.hour * 3600.0 + t.minute * 60.0 + t.second)
    werte = [cz(a), cz(b)]
    mittag_s = 43200.0 - lage[1] / 360.0 * 86400.0          # Stundenwinkel 2π·s/86400 + λ − π = 0
    for k in (-1, 0, 1):
        m = dt.datetime.combine(t_bezug.date() + dt.timedelta(days=k), dt.time()) + dt.timedelta(seconds=mittag_s)
        if a <= m <= b:
            werte.append(cz(m))
    return max(0.0, max(werte))


def strahlung_obergrenzen(mu0: float) -> tuple[float, float]:
    """(global, diffus) höchstens in W/m² nach BSRN für µ0."""
    return (SA_W_M2 * SW_GLOBAL_MAX[0] * mu0 ** 1.2 + SW_GLOBAL_MAX[1],
            SA_W_M2 * SW_DIF_MAX[0] * mu0 ** 1.2 + SW_DIF_MAX[1])


def _zahl_csv(z: dict, k: str, nr: int, dezimalkomma: bool) -> float | None:
    v = z.get(k)
    if v is None or str(v).strip() == "":
        return None
    s = str(v).strip()
    if dezimalkomma and "," in s:
        s = s.replace(",", ".") if "." not in s and s.count(",") == 1 else "nan"   # keine Tausendertrennzeichen
    try:
        x = float(s)
    except ValueError:
        x = math.nan
    if not math.isfinite(x):
        raise Meldung("msg.series_import.csv_value_invalid", f"Zeile {nr}: {k} = {str(v).strip()!r} ist keine endliche Zahl",
                      line=nr, column=k, value=str(v).strip())
    unten, oben = CSV_BEREICHE[k]
    if oben is None and unten is not None and x < unten:
        raise Meldung("msg.series_import.csv_value_below", f"Zeile {nr}: {k} = {x:g} kleiner als {unten:g}",
                      line=nr, column=k, value=x, min=unten)
    if oben is not None and not unten <= x <= oben:
        raise Meldung("msg.series_import.csv_value_range", f"Zeile {nr}: {k} = {x:g} außerhalb von {unten:g} bis {oben:g}",
                      line=nr, column=k, value=x, min=unten, max=oben)
    return x


def _kopf_pruefen(kopf: list[str], nicht_verwenden) -> tuple[list[str], list[str]]:
    """Spaltennamen ohne Rand und klein; doppelte ablehnen; unbekannte nur mit genau dieser bestätigten Liste."""
    namen = [k.strip().lstrip("\ufeff").strip().lower() for k in kopf]
    doppelt = sorted({k for k in namen if namen.count(k) > 1})
    if doppelt:
        raise Meldung("msg.series_import.csv_columns_duplicate", f"Spalten doppelt: {', '.join(doppelt)}",
                      columns=", ".join(doppelt))
    fehlen = [k for k in PFLICHT_CSV if k not in namen]
    if fehlen:
        raise Meldung("msg.series_import.csv_columns_missing", f"Spalten fehlen: {fehlen} (Aufbau im Kopf von reihe_bauen.py)",
                      columns=", ".join(fehlen))
    unbekannt = [k for k in namen if k not in CSV_SPALTEN]
    bestaetigt = None if nicht_verwenden is None else [str(k).strip().lower() for k in nicht_verwenden]
    if unbekannt and bestaetigt is None:
        raise Meldung("msg.series_import.csv_columns_unknown",
                      f"Unbekannte Spalten: {', '.join(unbekannt)}; gültig sind {', '.join(CSV_SPALTEN)}. Bestätigen, "
                      "dass diese Spalten nicht verwendet werden", columns=", ".join(unbekannt),
                      valid=", ".join(CSV_SPALTEN), unbekannt=unbekannt)
    if bestaetigt is not None and sorted(bestaetigt) != sorted(unbekannt):
        raise Meldung("msg.series_import.csv_columns_confirmation",
                      f"Bestätigt wurden {', '.join(bestaetigt) or 'keine'}, unbekannt sind {', '.join(unbekannt) or 'keine'}",
                      confirmed=", ".join(bestaetigt) or "–", columns=", ".join(unbekannt) or "–", unbekannt=unbekannt)
    return namen, unbekannt


def _druck_fuellen(zeilen: list[dict]) -> dict:
    """Lücken in p_hpa linear füllen, am Rand den nächsten Messwert; ohne jeden Messwert 1000 hPa (Annahme). Die
    betroffenen Zeilen bekommen p_hpa_herkunft („interpoliert“, „randwert“, „angenommen“). Zurück die Zahlen."""
    p = [z["p_hpa"] for z in zeilen]
    da = [i for i, x in enumerate(p) if x is not None]
    aus = {"spalte": any(x is not None for x in p), "interpoliert": 0, "randwert": 0, "angenommen": 0,
           "laengste_luecke_h": 0}
    if not da:
        for z in zeilen:
            z.update(p_hpa=DRUCK_ANNAHME_HPA, p_hpa_herkunft="angenommen")
        aus.update(angenommen=len(zeilen), laengste_luecke_h=len(zeilen))
        return aus
    luecke = 0
    for i, z in enumerate(zeilen):
        if p[i] is not None:
            luecke = 0
            continue
        vor = max((j for j in da if j < i), default=None)
        nach = min((j for j in da if j > i), default=None)
        if vor is None or nach is None:
            z.update(p_hpa=p[nach if vor is None else vor], p_hpa_herkunft="randwert")
            aus["randwert"] += 1
        else:
            z.update(p_hpa=round(p[vor] + (p[nach] - p[vor]) * (i - vor) / (nach - vor), 2), p_hpa_herkunft="interpoliert")
            aus["interpoliert"] += 1
        luecke += 1
        aus["laengste_luecke_h"] = max(aus["laengste_luecke_h"], luecke)
    return aus


def _mittel(a, b):
    return None if a is None or b is None else round((a + b) / 2.0, 3)


def _zeitbezug_umrechnen(zeilen: list[dict], zeitbezug: str) -> tuple[list[dict], str | None]:
    """Werte zur vollen Stunde h: Stunde davor aus den Zeilen h und h+1, Stunde danach aus h−1 und h; Skalare und
    Windgeschwindigkeit als Mittel, Richtung mit antrieb.richtungsmittel (Richtungen bei Wind 0 zählen nicht; fehlt
    eine, gilt die andere). Die Stunde ohne Partner am Rand entfällt (zurück ihre UTC-Zeit)."""
    from .antrieb import richtungsmittel
    if zeitbezug == "mittel_um":
        return zeilen, None
    aus = []
    for a, b in zip(zeilen, zeilen[1:]):                       # aufeinanderfolgende Zeilen

        z = dict(a if zeitbezug == "stunde_davor" else b)       # Zeitstempel h
        for k in ("t_c", "rh", "p_hpa", "sw_global", "sw_dif", "lw", "wasser_c"):
            z.pop(k, None)
            if a.get(k) is not None and b.get(k) is not None:
                z[k] = _mittel(a[k], b[k])
        z["wind_gemessen"] = _mittel(a["wind_gemessen"], b["wind_gemessen"])
        ra = a["richtung_gemessen"] if a["wind_gemessen"] > 0 else None
        rb = b["richtung_gemessen"] if b["wind_gemessen"] > 0 else None
        z["richtung_gemessen"] = (richtungsmittel([ra, rb], [a["wind_gemessen"], b["wind_gemessen"]])
                                  if ra is not None and rb is not None else ra if ra is not None else rb)
        herk = a.get("p_hpa_herkunft") or b.get("p_hpa_herkunft")
        z.pop("p_hpa_herkunft", None)
        if herk:
            z["p_hpa_herkunft"] = herk
        if "sw_global" in z:
            z["sw_dir"] = sw_dir_begrenzt(z["sw_global"], z["sw_dif"])
        aus.append(z)
    weg = zeilen[-1] if zeitbezug == "stunde_davor" else zeilen[0]
    return aus, (weg["mez"] - MEZ).isoformat()


def csv_lesen(text: str, *, nicht_verwenden=None, zeitbezug: str = "mittel_um", lage: tuple[float, float] | None = None,
              kodierung: str = "utf-8") -> dict:
    """Eine eigene CSV lesen und prüfen (Upload und Kommandozeile gleich; Spalten im Kopf von reihe_bauen.py).

    Komma-CSV oder Semikolon (deutsches Excel, Dezimalkomma oder -punkt, keine Tausendertrennzeichen); Zeit ISO oder
    TT.MM.JJJJ HH:MM[:SS], immer UTC; Spaltennamen ohne Rand und Groß-/Kleinschreibung; doppelte Spalten abgelehnt,
    unbekannte nur mit der bestätigten Liste nicht_verwenden. Prüft je Originalzeile mit Zeilennummer: volle Stunden,
    lückenlos und ohne Doppelte, keine leeren Pflichtwerte, endliche Zahlen, Wertebereiche (CSV_BEREICHE, Kurzwelle
    nach Sonnenstand zum Zeitbezug, ohne Lage µ0 = 1), Strahlung ganz oder gar nicht; ganz leere Zeilen am Ende
    übergangen. Danach Druck füllen (_druck_fuellen) und auf den Zeitbezug umrechnen (_zeitbezug_umrechnen). Der
    Strahlungsbericht gilt den Originalzeilen.

    Zurück: stunden (umgerechnet), zeilen (Anzahl Originalzeilen), format, nicht_verwendet, druck, zeitbezug,
    entfallen_utc, strahlung (antrieb.strahlung_pruefen auf den Originalzeilen oder None)."""
    if zeitbezug not in ZEITBEZUG:
        raise Meldung("msg.series_import.csv_time_reference_invalid", f"Zeitbezug {zeitbezug!r}: {', '.join(ZEITBEZUG)}",
                      value=str(zeitbezug), valid=", ".join(ZEITBEZUG))
    text = text.removeprefix("\ufeff")
    erste = next((z for z in text.splitlines() if z.strip()), "")
    trenner = ";" if ";" in erste else ","
    try:
        r = csv.reader(io.StringIO(text, newline=""), delimiter=trenner)
        zeilen_roh = [(r.line_num, z) for z in r]
    except csv.Error as e:
        raise Meldung("msg.series_import.csv_unreadable", f"Zeile {r.line_num}: CSV nicht lesbar ({e})",
                      line=r.line_num, detail=str(e)) from None
    while zeilen_roh and not any(f.strip() for f in zeilen_roh[-1][1]):
        zeilen_roh.pop()                                          # ganz leere Zeilen am Ende
    zeilen_roh = [(nr, z) for nr, z in zeilen_roh if z]           # Leerzeilen ohne Felder (csv liest sie als [])
    if not zeilen_roh:
        raise Meldung("msg.series_import.csv_empty", "Die CSV enthält keine Stunden")
    namen, unbekannt = _kopf_pruefen(zeilen_roh[0][1], nicht_verwenden)
    dezimalkomma = trenner == ";"
    zeilen, gesehen, vorige, zeitform = [], set(), None, set()
    versatz = dt.timedelta(minutes=ZEITBEZUG_VERSATZ_MIN[zeitbezug])
    for nr, felder in zeilen_roh[1:]:
        if not any(f.strip() for f in felder):
            raise Meldung("msg.series_import.csv_row_empty", f"Zeile {nr}: leer", line=nr)
        if len(felder) != len(namen):
            raise Meldung("msg.series_import.csv_row_columns", f"Zeile {nr}: {len(felder)} statt {len(namen)} Felder",
                          line=nr, count=len(felder), expected=len(namen))
        z = dict(zip(namen, felder))
        zeitform.add("de" if _ZEIT_DE.fullmatch(z["zeit_utc"].strip()) else "iso")
        utc = _zeit_csv(z["zeit_utc"], nr)
        if utc in gesehen:
            raise Meldung("msg.series_import.csv_time_duplicate", f"Zeile {nr}: Stunde {utc.isoformat()} doppelt",
                          line=nr, value=utc.isoformat())
        if vorige is not None and utc - vorige != dt.timedelta(hours=1):
            raise Meldung("msg.series_import.csv_gap", f"Zeile {nr}: nach {vorige.isoformat()} folgt {utc.isoformat()}; "
                          "eine Zeile je Stunde, lückenlos und aufsteigend", line=nr, previous=vorige.isoformat(),
                          value=utc.isoformat())
        gesehen.add(utc)
        vorige = utc
        werte = {k: _zahl_csv(z, k, nr, dezimalkomma) for k in CSV_SPALTEN[1:]}
        leer = [k for k in ("t_c", "rh", "wind") if werte[k] is None]
        if leer:
            raise Meldung("msg.series_import.csv_value_missing", f"Zeile {nr}: {', '.join(leer)} leer",
                          line=nr, column=", ".join(leer))
        s = {"mez": utc + MEZ, "t_c": werte["t_c"], "rh": werte["rh"], "wind_gemessen": werte["wind"],
             "richtung_gemessen": werte["richtung"], "p_hpa": werte["p_hpa"]}
        strahlung = [werte[k] for k in ("sw_global", "sw_dif", "lw")]
        if any(v is not None for v in strahlung):
            if any(v is None for v in strahlung):
                raise Meldung("msg.series_import.csv_radiation_partial",
                              f"Zeile {nr}: Strahlung nur vollständig (sw_global, sw_dif, lw)", line=nr)
            mu0 = mu0_max(utc + versatz, lage)
            for k, grenze in zip(("sw_global", "sw_dif"), strahlung_obergrenzen(mu0)):
                if werte[k] > grenze:
                    raise Meldung("msg.series_import.csv_radiation_above_limit",
                                  f"Zeile {nr}: {k} = {werte[k]:g} über der physikalisch möglichen Grenze "
                                  f"{grenze:.0f} W/m² (BSRN, Sonnenstand µ0 = {mu0:.3f})",
                                  line=nr, column=k, value=werte[k], max=round(grenze), mu0=round(mu0, 3))
            s.update(sw_global=strahlung[0], sw_dif=strahlung[1], sw_dir=sw_dir_begrenzt(strahlung[0], strahlung[1]),
                     lw=strahlung[2])
        if werte["wasser_c"] is not None:
            s["wasser_c"] = werte["wasser_c"]
        s["_zeile"] = nr
        zeilen.append(s)
    if not zeilen:
        raise Meldung("msg.series_import.csv_empty", "Die CSV enthält keine Stunden")
    if any("sw_global" in s for s in zeilen) and not all("sw_global" in s for s in zeilen):
        nr = next(s["_zeile"] for s in zeilen if "sw_global" not in s)
        raise Meldung("msg.series_import.csv_radiation_partial",
                      f"Zeile {nr}: Strahlung nur vollständig (sw_global, sw_dif, lw)", line=nr)
    from .antrieb import strahlung_pruefen
    bericht = (strahlung_pruefen([s["mez"] - MEZ for s in zeilen], [s["sw_global"] for s in zeilen],
                                 [s["sw_dif"] for s in zeilen], lage, versatz_min=ZEITBEZUG_VERSATZ_MIN[zeitbezug])
               if "sw_global" in zeilen[0] else None)
    for s in zeilen:
        del s["_zeile"]
    druck = _druck_fuellen(zeilen)
    stunden, entfallen = _zeitbezug_umrechnen(zeilen, zeitbezug)
    if not stunden:
        raise Meldung("msg.series_import.csv_empty", "Die CSV enthält keine Stunden")
    return {"stunden": stunden, "zeilen": len(zeilen), "nicht_verwendet": unbekannt, "druck": druck,
            "zeitbezug": zeitbezug, "entfallen_utc": entfallen, "strahlung": bericht,
            "format": {"trennzeichen": trenner, "dezimal": "komma oder punkt" if dezimalkomma else "punkt",
                       "kodierung": kodierung, "zeit": "/".join(sorted(zeitform))}}


def csv_stunden(datei: Path | None = None, text: str | None = None, **k) -> list[dict]:
    """Stunden einer eigenen CSV (csv_lesen; Datei UTF-8 oder Windows-1252)."""
    if text is None:
        text, k["kodierung"] = csv_dekodieren(Path(datei).read_bytes())
    return csv_lesen(text, **k)["stunden"]


def richtung_pruefen(stunden: list[dict], richtung: float | None) -> None:
    """Feste Richtung einer CSV (Upload und Kommandozeile gleich; Entscheidung creu 24.12.2026): Richtungswerte bei
    Wind 0 zählen nicht. Stunden mit Wind über 0 und Richtung: keine feste Richtung; Wind über 0 ohne jede Richtung:
    feste Richtung Pflicht; durchgehend windstill: keine verlangt, eine angegebene angenommen."""
    wind = [s for s in stunden if (s.get("wind_gemessen") or 0) > 0]
    mit = any(s.get("richtung_gemessen") is not None for s in wind)
    if mit and richtung is not None:
        raise Meldung("msg.series_import.direction_not_allowed",
                      "Die CSV enthält eine Windrichtung; eine feste Richtung ist dann nicht vorgesehen")
    if wind and not mit and richtung is None:
        raise Meldung("msg.series_import.fixed_direction_required",
                      "Die CSV hat Wind, aber keine Windrichtung: feste Richtung angeben")


# ---------------------------------------------------------------- gemeinsam
def tage_mit_fenster(stunden: list[dict]) -> list[dt.date]:
    """Tage, für die Vortag 0 Uhr MEZ minus 1 h bis Folgetag 1 Uhr MEZ lückenlos vorliegen (Ausschnitt eines Falls bei
    24 h Vorlauf, auch im Sommer ab 0 Uhr MESZ; antrieb.reihe_ausschnitt)."""
    da = {s["mez"] for s in stunden}
    tage = sorted({s["mez"].date() for s in stunden})
    return [d for d in tage
            if all(dt.datetime.combine(d - dt.timedelta(days=1), dt.time()) + dt.timedelta(hours=h - FENSTER_VOR_H) in da
                   for h in range(FENSTER_STUNDEN))]


def protokoll(stunden: list[dict], richtung: float | None, tage: list[dt.date], quelle: dict) -> dict:
    zeiten = [s["mez"] for s in stunden]
    if any(b - a != dt.timedelta(hours=1) for a, b in zip(zeiten, zeiten[1:])):
        raise Meldung("msg.series_import.hours_not_contiguous", "Stunden nicht lückenlos")
    mit_strahlung = all("sw_global" in s for s in stunden)
    if not mit_strahlung and any("sw_global" in s for s in stunden):
        raise Meldung("msg.series_import.radiation_partial_hours", "Strahlung nur in einem Teil der Stunden")
    # Übersichtsmittel der Richtung (nur Anzeige, geht in keinen Fall ein; Entscheidung creu 24.12.2026): 6–20 Uhr
    # MESZ der nutzbaren Tage; dort leer: alle Stunden mit Wind und Richtung, vermerkt; durchgehend windstill ohne
    # Angabe: keine Richtung (None) mit Herkunft „Windstille“. Wind über 0 ohne jede Richtung: feste Richtung Pflicht.
    tag_h = [s for s in stunden if s["mez"].date() in tage and 6 <= (s["mez"] + MEZ).hour <= 20]   # MESZ 6–20
    herkunft = "--richtung" if richtung is not None else RICHTUNG_TAGE
    r = richtung if richtung is not None else richtungsmittel([s["richtung_gemessen"] for s in tag_h],
                                                               [s["wind_gemessen"] for s in tag_h])
    if r is None:
        r = richtungsmittel([s["richtung_gemessen"] for s in stunden], [s["wind_gemessen"] for s in stunden])
        herkunft = RICHTUNG_ALLE
    if r is None:
        windig = any((s["wind_gemessen"] or 0) > 0 for s in stunden)
        # Feste Richtung nur, wenn wirklich keine Richtung in den Daten steht; heben sich gemessene Richtungen auf,
        # bleibt die Richtung je Stunde (N6, creu 28.12.2026)
        if windig and not any(s.get("richtung_gemessen") is not None for s in stunden):
            raise Meldung("msg.series_import.direction_required", "Keine Windrichtung in den Daten: feste Richtung angeben "
                          "(--richtung)")
        herkunft = RICHTUNG_AUFGEHOBEN if windig else RICHTUNG_WINDSTILLE
    aus = []
    for s in stunden:
        e = {"modellzeit": s["mez"].isoformat(), "utc": (s["mez"] - MEZ).isoformat(), "t_c": s["t_c"], "rh": s["rh"],
             "wind_gemessen": s["wind_gemessen"], "wind": s["wind_gemessen"], "richtung_gemessen": s.get("richtung_gemessen"),
             "p_hpa": s["p_hpa"] if s.get("p_hpa") is not None else DRUCK_ANNAHME_HPA}
        if s.get("p_hpa_herkunft"):          # gefüllter oder angenommener Druck (Punkt 2, creu 24.12.2026)
            e["p_hpa_herkunft"] = s["p_hpa_herkunft"]
        for k in ("q_gkg", "sw_global", "sw_dif", "sw_dir", "lw", "wasser_c", "bedeckung_achtel", "il"):
            if k in s:
                e[k] = s[k]
        aus.append(e)
    return {"quelle": quelle, "station": f"{quelle['art']} {quelle['datei']}", "tage": [t.isoformat() for t in tage], "zeit_modell_utc": 1.0,
            "gesamt": False,
            "richtung": r,
            "richtung_herkunft": herkunft,
            "druck_hpa": (None if all(s.get("p_hpa") is not None and s.get("p_hpa_herkunft") != "angenommen"
                                      for s in stunden) else DRUCK_ANNAHME_HPA),
            "strahlung": "aus der Quelle" if mit_strahlung else "keine (PALM rechnet clear-sky)",
            "stunden": aus}


RICHTUNG_TAGE = "Vektormittel der Richtung, gewichtet mit der Geschwindigkeit, gewählte Tage 6–20 Uhr MESZ"
RICHTUNG_ALLE = ("Vektormittel der Richtung, gewichtet mit der Geschwindigkeit, alle Stunden mit Wind und Richtung "
                 "(6–20 Uhr MESZ ohne Richtung)")
RICHTUNG_WINDSTILLE = "Windstille"
RICHTUNG_GESAMT = "Vektormittel über alle Tage (Übersicht); jeder Fall mittelt für seinen Tag neu"


def als_gesamtreihe(prot: dict, richtung: float | None) -> dict:
    """Protokoll als Gesamtreihe kennzeichnen: Tag, Richtung und Mindestwind wählt jeder Fall (Kalender). Die Richtung
    im Kopf ist nur Übersicht (Anzeige); Windstille und der Rückfall auf alle Stunden bleiben vermerkt."""
    prot["gesamt"] = True
    if richtung is not None:
        prot["richtung_herkunft"] = "--richtung"
    elif prot["richtung_herkunft"] == RICHTUNG_ALLE:
        prot["richtung_herkunft"] = RICHTUNG_ALLE + " (Übersicht); jeder Fall mittelt für seinen Tag neu"
    elif prot["richtung_herkunft"] not in (RICHTUNG_WINDSTILLE, RICHTUNG_AUFGEHOBEN):
        prot["richtung_herkunft"] = RICHTUNG_GESAMT
    return prot


def annahmen(prot: dict) -> str:
    if prot.get("richtung") is None and prot.get("richtung_herkunft") == RICHTUNG_AUFGEHOBEN:     # N6, 28.12.2026
        fest, zusatz = "", (" Die gemessenen Winde heben sich im Vektormittel auf; die Reihe hat keine Übersichtsrichtung "
                            "(richtung null). LES rechnet mit der Richtung je Stunde; ein Fall mit fester Richtung "
                            "braucht eine im Fall vorgegebene Richtung.")
    elif prot.get("richtung") is None:      # durchgehend windstill ohne Angabe (creu 24.12.2026)
        fest, zusatz = "", (" Die Reihe ist durchgehend windstill und hat keine Richtung (richtung null); ein Fall, "
                            "dessen Rechenwind über 0 liegt (Mindestwind in Oberfläche oder RANS), braucht eine im Fall "
                            "vorgegebene feste Richtung.")
    elif not prot.get("gesamt"):
        fest, zusatz = f" {prot['richtung']}° ({prot['richtung_herkunft']})", ""
    elif prot["richtung_herkunft"] == "--richtung":
        fest, zusatz = "", f" Die feste Richtung ist vorgegeben (--richtung): {prot['richtung']}° in jedem Fall."
    else:                 # Gesamtreihe: jeder Fall mittelt für seinen Tag neu (antrieb.reihe_ausschnitt), Korrektur creu 24.12.2026
        wie = ("Vektormittel aller Stunden mit Wind und Richtung, 6–20 Uhr MESZ hatten keine"
               if prot["richtung_herkunft"].startswith(RICHTUNG_ALLE) else "Vektormittel über alle Tage")
        fest, zusatz = "", (f" Die feste Richtung mittelt jeder Fall für seinen Tag neu; {prot['richtung']}° "
                            f"({wie}) ist nur eine Übersicht.")
    return (f"- Wind wie gemessen (wind = wind_gemessen); den Mindestwind setzt jeder Fall nach Rechenart "
            f"(DECISIONS W1).\n"
            f"- Windrichtung je Stunde im Protokoll (richtung_gemessen). LES rechnet mit der Richtung je Stunde; "
            f"Oberflächenmodus und RANS rechnen mit fester Richtung{fest}, ebenso LES bei vorgegebener Richtung oder "
            f"ganz ohne gemessene Richtung (DECISIONS W2).{zusatz}\n"
            f"- Strahlung: {prot['strahlung']}.\n"
            f"- Modellzeit MEZ (UTC+1); die Ortszeit eines Falls folgt aus der Zeitzone des Standortpakets und dem "
            f"Lauftag (Sommer MESZ, UTC+2; Winter MEZ, UTC+1).\n")


def zusammenfassung(name: str, prot: dict) -> str:
    st = prot["stunden"]
    t = [s["t_c"] for s in st]
    tage = (prot["tage"][0] + " bis " + prot["tage"][-1] + " (Gesamtreihe)") if prot.get("gesamt") else ", ".join(prot["tage"])
    return (f"{name}: {len(st)} Stunden {st[0]['modellzeit']} bis {st[-1]['modellzeit']} (MEZ), Tage {tage}; "
            f"T {min(t)}–{max(t)} °C; Richtung "
            + (f"{prot['richtung']}° ({prot['richtung_herkunft']}); " if prot["richtung"] is not None else
               f"keine ({prot.get('richtung_herkunft') or RICHTUNG_WINDSTILLE}); ") +
            f"Wind wie gemessen (Mindestwind je Fall); Strahlung {prot['strahlung']}")


def eigene_dateien(name: str) -> set[str]:
    """Dateien im Ordner einer Reihe, die zu ihr gehören: Protokoll, HERKUNFT.md, Periodenmerker (perioden.py) und
    Tags (reihe_tags.py)."""
    return {f"{name}_protokoll.json", "HERKUNFT.md", f"{name}_perioden.json", f"{name}_tags.json"}


def protokoll_text(prot: dict) -> str:
    return json.dumps(prot, ensure_ascii=False, indent=1) + "\n"


def schreiben(ziel: Path, name: str, prot: dict, herkunft: str, ersetzen: bool = False) -> list[Path]:
    """Protokoll und HERKUNFT.md in den Ordner ziel; mit ersetzen nur, wenn dort nichts Fremdes liegt. Periodenmerker
    (<name>_perioden.json) und Tags (<name>_tags.json) bleiben dabei erhalten."""
    vorhanden = {f.name for f in ziel.iterdir()} if ziel.exists() else set()
    if vorhanden and not (ersetzen and vorhanden <= eigene_dateien(name)):
        if ersetzen:
            raise Meldung("msg.series_import.target_not_empty", f"{ziel} ist nicht leer; anderen Namen wählen",
                          name=name, nur_protokoll={"path": str(ziel)})
        raise Meldung("msg.series_import.target_not_empty_replace",
                      f"{ziel} ist nicht leer; anderen Namen wählen oder --ersetzen (überschreibt nur Protokoll und "
                      "HERKUNFT.md)", name=name, nur_protokoll={"path": str(ziel)})
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / f"{name}_protokoll.json").write_text(protokoll_text(prot), encoding="utf-8")
    (ziel / "HERKUNFT.md").write_text(herkunft, encoding="utf-8")
    return [ziel / f"{name}_protokoll.json", ziel / "HERKUNFT.md"]


def name_pruefen(name: str) -> str:
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise Meldung("msg.series_import.name_invalid", "Name: a–z, 0–9, _ und -")
    return name


def vorbereitungsordner(eltern: Path) -> Path:
    """Leerer Ordner .upload-<zufall> in eltern (Rechte nach umask wie ein normaler Ordner, nicht 0700 wie mkdtemp);
    Punktordner sieht keine Reihenliste (speicher.messreihen, boden.gesamtreihe_finden)."""
    import secrets
    while True:
        o = Path(eltern) / f".upload-{secrets.token_hex(8)}"
        try:
            o.mkdir()
            return o
        except FileExistsError:
            continue


def jetzt_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- Reihe bauen (TRY, CSV)
def try_reihe(datei: Path, name: str, ziel: Path, *, jahr: int | None = None, ganz: bool = False, von: str | None = None,
              bis: str | None = None, richtung: float | None = None, jetzt: str | None = None,
              werkzeug: str = "site/gemeinsam/scripts/reihe_bauen.py try", roh_ordner: Path | None = None) -> tuple[dict, str]:
    """Protokoll und HERKUNFT.md einer Reihe aus einer TRY-Datei: Zeitraum von/bis (MM-TT) oder die Gesamtreihe.
    roh_ordner: endgültiger Ordner der Rohdaten, wenn die Datei noch vorbereitet liegt (Upload)."""
    jetzt = jetzt or jetzt_utc()
    kopf, daten = try_lesen(datei)
    jahr = try_jahr(Path(datei).name, jahr)
    alle = try_stunden(daten, jahr)
    if ganz:
        if von or bis:
            raise Meldung("msg.series_import.full_or_range", "--ganz oder --von/--bis")
        stunden = alle
        tage = tage_mit_fenster(stunden)
        t_von, t_bis = tage[0], tage[-1]
    else:
        if not (von and bis):
            raise Meldung("msg.series_import.range_required", "--von und --bis angeben oder --ganz")
        t_von, t_bis = tag_lesen(von, jahr), tag_lesen(bis, jahr)
        if t_bis < t_von:
            raise Meldung("msg.series_import.range_order", "--bis vor --von (über den Jahreswechsel nicht unterstützt)")
        # ein Tag davor (Vorlauf, Bodenstart) und bis 24 Uhr MESZ des letzten Tags
        a0 = dt.datetime.combine(t_von - dt.timedelta(days=1), dt.time())
        a1 = dt.datetime.combine(t_bis + dt.timedelta(days=1), dt.time(1))
        stunden = [s for s in alle if a0 <= s["mez"] <= a1]
        if len(stunden) != int((a1 - a0).total_seconds() // 3600) + 1:
            raise Meldung("msg.series_import.range_outside_try",
                          "Zeitraum reicht über den Jahresanfang oder das Jahresende des TRY hinaus")
        tage = [t_von + dt.timedelta(days=k) for k in range((t_bis - t_von).days + 1)]
    prot = protokoll(stunden, richtung, tage,
                     {"art": "TRY", "datei": Path(datei).name, "sha256": sha256(datei), "kopf": kopf, "jahr": jahr})
    prot["kontrolle_rh_aus_x_max_abweichung"] = round(max(abs(magnus_rh(s["t_c"], s["q_gkg"], s["p_hpa"]) - s["rh"])
                                                          for s in prot["stunden"]), 1)
    if ganz:              # vor dem Text, damit die Annahmen die Gesamtreihe beschreiben; Protokoll unverändert
        als_gesamtreihe(prot, richtung)
    herkunft = (f"# Herkunft: {name}\n\nGebaut am {jetzt} mit `{werkzeug}` aus "
                f"`{Path(datei).name}` (sha256 `{prot['quelle']['sha256']}`).\n\n## Quelle\n\n"
                "DWD-Testreferenzjahr (ortsgenaue TRY, Projekt von BBR und DWD; Aufbau und Zeitbezug laut "
                "TRY-Handbuch, Juli 2017). Kopf der Datei:\n\n" + "\n".join(f"    {z}" for z in kopf) +
                f"\n\nAbruf, Lizenz und Ort der Zelle: siehe HERKUNFT.md im Ordner der Rohdaten "
                f"(`{rel(roh_ordner or Path(datei).parent, ziel)}`); dort von Hand festzuhalten.\n\nQuellenvermerk bei Weitergabe (GeoNutzV § 3): "
                "„Quelle: Deutscher Wetterdienst (DWD) / Bundesinstitut für Bau-, Stadt- und Raumforschung (BBSR), "
                "bearbeitet (KlimaCheck reihe_bauen.py)“.\n\n## Auswahl\n\n"
                + (f"Gesamtreihe: das ganze Jahr, Kalenderjahr gesetzt auf {jahr} (das TRY hat kein Jahr). Nutzbar "
                   f"sind die Tage {t_von:%m-%d} bis {t_bis:%m-%d} (Vortag und Folgetag nötig). Tag, Mindestwind und "
                   "Richtung für PALM legt jeder Fall fest (klimacheck_core.antrieb.reihe_ausschnitt); die Werte "
                   "unten gelten für die Gesamtreihe.\n\n" if ganz else
                   f"Tage {t_von:%m-%d} bis {t_bis:%m-%d}, Kalenderjahr gesetzt auf {jahr} (das TRY hat kein Jahr); "
                   "dazu der Vortag für Vorlauf und Bodenstart.\n\n") + "## Verarbeitung\n\n"
                "- Werte zur vollen Stunde h (MEZ): t, RF, x, B, D als Mittel der Zeilen h und h+1 (t und RF "
                "sind ½ h vor HH gemessen, B und D Mittel der vergangenen Stunde); Wind, Richtung, Druck und A "
                "aus Zeile h.\n- Globalstrahlung = B + D, diffus = D, langwellig = A.\n"
                f"- Gegenprobe rH aus x und p (Magnus): größte Abweichung {prot['kontrolle_rh_aus_x_max_abweichung']} "
                "Prozentpunkte.\n\n## Annahmen\n\n" + annahmen(prot))
    return prot, herkunft


def csv_reihe(datei: Path, roh_herkunft: Path, name: str, ziel: Path, *, ganz: bool = False,
              richtung: float | None = None, zu: dict | None = None, jetzt: str | None = None, text: str | None = None,
              werkzeug: str = "site/gemeinsam/scripts/reihe_bauen.py csv", woher: str = "Aufruf reihe_bauen.py csv",
              gelesen: dict | None = None, datei_sha: str | None = None, zeitbezug: str = "mittel_um",
              nicht_verwenden=None) -> tuple[dict, str]:
    """Protokoll und HERKUNFT.md einer Reihe aus einer eigenen CSV; roh_herkunft ist die HERKUNFT.md der Rohdaten.
    datei und roh_herkunft sind die Orte, an denen die Dateien liegen (oder nach dem Upload liegen werden); text und
    gelesen (Ergebnis von csv_lesen) ersetzen das Lesen, wenn die Datei noch nicht dort liegt. Sonst liest csv_lesen
    die Datei mit zeitbezug, nicht_verwenden und der Stationslage aus zu (Sonnenstand der Strahlungsgrenzen).
    Feste Richtung nach richtung_pruefen (Upload und Kommandozeile gleich)."""
    jetzt = jetzt or jetzt_utc()
    roh_text = roh_herkunft.read_text(encoding="utf-8") if text is None else text
    if gelesen is None:
        inhalt, kodierung = csv_dekodieren(Path(datei).read_bytes())
        gelesen = csv_lesen(inhalt, nicht_verwenden=nicht_verwenden, zeitbezug=zeitbezug, kodierung=kodierung,
                            lage=lage_wgs84((zu or {}).get("station_lage")))
    stunden = gelesen["stunden"]
    richtung_pruefen(stunden, richtung)
    tage = (tage_mit_fenster(stunden) if ganz else
            sorted({s["mez"].date() for s in stunden})[1:-1] or sorted({s["mez"].date() for s in stunden}))
    if not tage:
        raise Meldung("msg.series_import.no_usable_day",
                      "Kein nutzbarer Tag: ein Tag braucht Vortag 0 Uhr MEZ minus 1 h bis Folgetag 1 Uhr MEZ lückenlos")
    datei_sha = datei_sha or sha256(datei)
    prot = protokoll(stunden, richtung, tage, {"art": "CSV", "datei": datei.name, "sha256": datei_sha,
                                                "herkunft_roh": roh_text})
    if zu is not None:
        prot.update(zu)
    if ganz:              # vor dem Text, damit die Annahmen die Gesamtreihe beschreiben; Protokoll unverändert
        als_gesamtreihe(prot, richtung)
    strahlung = gelesen["strahlung"]             # Originalzeilen, vor der Umrechnung (Punkt 3)
    herkunft = (f"# Herkunft: {name}\n\nGebaut am {jetzt} mit `{werkzeug}` aus "
                f"`{rel(datei, ziel)}` (sha256 `{prot['quelle']['sha256']}`).\n\n## Angaben zu den Rohdaten "
                f"(aus `{rel(roh_herkunft, ziel)}`)\n\n" + roh_text.strip() + "\n\n## Einlesen\n\n"
                + einlesen_text(gelesen) + "\n## Annahmen\n\n" + annahmen(prot)
                + (_herkunft_zuordnung(zu, woher) if zu else
                   "\n## Standort und Stationslage\n\n- Nicht zugeordnet: vor der Verwendung in einem Fall mit "
                   "`reihe_bauen.py zuordnen` nachtragen.\n")
                + ("" if strahlung is None or not strahlung["begrenzt"] else "\n## Strahlung\n\n" + strahlung_text(strahlung)))
    return prot, herkunft


def einlesen_text(g: dict) -> str:
    """Abschnitt „Einlesen“ der HERKUNFT.md: Format, Zeitbezug mit Umrechnung, nicht verwendete Spalten, Druck."""
    f, d = g["format"], g["druck"]
    z = [f"- Format: Trennzeichen „{f['trennzeichen']}“, Dezimalzeichen {f['dezimal']}, Kodierung {f['kodierung']}, "
         f"Zeit {'TT.MM.JJJJ HH:MM' if f['zeit'] == 'de' else 'ISO' if f['zeit'] == 'iso' else 'ISO und TT.MM.JJJJ HH:MM'}"
         f" (UTC); {g['zeilen']} Zeilen.",
         f"- Zeitbezug: {ZEITBEZUG_TEXT[g['zeitbezug']]}."
         + ("" if g["zeitbezug"] == "mittel_um" else
            f" Skalare und Windgeschwindigkeit als Mittel der beiden Zeilen, Richtung als Vektormittel (Richtung bei "
            f"Wind 0 zählt nicht; fehlt eine, gilt die andere); die Stunde {g['entfallen_utc']} UTC ohne Partner "
            f"entfällt. Prüfungen und Strahlungsbericht gelten den Originalzeilen, der Sonnenstand dem Bezugszeitpunkt "
            f"({ZEITBEZUG_VERSATZ_MIN[g['zeitbezug']]:+d} min); die Roh-CSV bleibt unverändert."),
         "- Nicht verwendete Spalten (bestätigt): " + (", ".join(f"`{k}`" for k in g["nicht_verwendet"]) or "keine") + "."]
    if not d["spalte"]:
        z.append(f"- Druck: Spalte p_hpa fehlt oder ist leer; Annahme {DRUCK_ANNAHME_HPA:g} hPa in allen "
                 f"{d['angenommen']} Zeilen (p_hpa_herkunft „angenommen“).")
    elif d["interpoliert"] or d["randwert"]:
        z.append(f"- Druck: {d['interpoliert'] + d['randwert']} Zeilen ohne p_hpa gefüllt ({d['interpoliert']} linear "
                 f"zwischen Messwerten, {d['randwert']} am Rand mit dem nächsten Messwert), längste Lücke "
                 f"{d['laengste_luecke_h']} h; im Protokoll p_hpa_herkunft.")
    else:
        z.append("- Druck: in allen Zeilen gemessen.")
    return "\n".join(z) + "\n"


def strahlung_bericht(prot: dict) -> dict | None:
    """Abweichungen der gemessenen Strahlung eines Protokolls (antrieb.strahlung_pruefen), mit der Stationslage, falls
    zugeordnet; None ohne Strahlung oder ohne UTC-Zeit je Stunde (sehr alte oder Test-Protokolle; alle Protokolle in
    KC_DATEN mit Strahlung tragen utc, geprüft 24.12.2026)."""
    st = prot["stunden"]
    if not st or "sw_global" not in st[0] or "utc" not in st[0]:
        return None
    return strahlung_pruefen([s["utc"] for s in st], [s["sw_global"] for s in st], [s["sw_dif"] for s in st],
                             lage_wgs84(prot.get("station_lage")))


def _herkunft_zuordnung(zu: dict, woher: str) -> str:
    from .messreihe import herkunft_text
    return herkunft_text(zu, woher)


# ---------------------------------------------------------------- CSV-Upload (Weboberfläche)
CSV_MAX_BYTES = 10 * 1024 * 1024
ANGABEN_TEXT = {"anbieter": 200, "station": 200, "ort": 300, "lizenz": 300, "bearbeitung": 2000}


def _text_pflicht(a: dict, k: str, n: int) -> str:
    v = a.get(k)
    if not isinstance(v, str) or not v.strip():
        raise Meldung("msg.series_import.field_required", f"Angabe fehlt: {k}", field=k)
    v = v.strip()
    if len(v) > n or any(ord(c) < 32 and c not in "\n\t" for c in v):
        raise Meldung("msg.series_import.field_too_long", f"Angabe {k}: höchstens {n} Zeichen, keine Steuerzeichen",
                      field=k, max=n)
    return v


def upload_angaben(a: dict) -> dict:
    """Pflichtangaben zum CSV-Upload prüfen: Name, Anbieter, Station/Gerät, Ort, Stationslage, Abrufdatum, Lizenz,
    Bearbeitung, Zeitbezug; Messhöhen, feste Richtung (richtung_pruefen) und die bestätigte Liste nicht verwendeter
    Spalten (nicht_verwenden) optional."""
    if not isinstance(a, dict):
        raise Meldung("msg.series_import.field_required", "Angaben fehlen", field="angaben")
    aus = {"name": name_pruefen(a.get("name")), **{k: _text_pflicht(a, k, n) for k, n in ANGABEN_TEXT.items()}}
    abruf = a.get("abruf")
    try:
        aus["abruf"] = dt.date.fromisoformat(abruf).isoformat() if isinstance(abruf, str) else None
    except ValueError:
        aus["abruf"] = None
    if aus["abruf"] is None:
        raise Meldung("msg.series_import.date_field_invalid", "Abrufdatum: JJJJ-MM-TT", field="abruf")
    if not isinstance(a.get("lage"), dict):
        raise Meldung("msg.series_import.field_required", "Angabe fehlt: lage", field="lage")
    aus["lage"] = a["lage"]
    hoehen = a.get("messhoehen_m") or {}
    if not isinstance(hoehen, dict):
        raise Meldung("msg.series_import.field_required", "Messhöhen: Größe und Höhe", field="messhoehen_m")
    aus["messhoehen_m"] = hoehen
    r = a.get("richtung")
    if r is not None and (isinstance(r, bool) or not isinstance(r, (int, float)) or not math.isfinite(r)
                          or not 0 <= r <= 360):
        raise Meldung("msg.series_import.fixed_direction_invalid", "feste Richtung: Zahl von 0 bis 360")
    aus["richtung"] = None if r is None else float(r)
    zb = a.get("zeitbezug")                       # Pflicht ohne Vorauswahl (creu 24.12.2026)
    if zb is None or zb == "":
        raise Meldung("msg.series_import.field_required", "Angabe fehlt: zeitbezug", field="zeitbezug")
    if zb not in ZEITBEZUG:
        raise Meldung("msg.series_import.csv_time_reference_invalid", f"Zeitbezug {zb!r}: {', '.join(ZEITBEZUG)}",
                      value=str(zb), valid=", ".join(ZEITBEZUG))
    aus["zeitbezug"] = zb
    nv = a.get("nicht_verwenden")
    if nv is not None and (not isinstance(nv, list) or not all(isinstance(k, str) and len(k) <= 200 for k in nv)):
        raise Meldung("msg.series_import.field_required", "nicht_verwenden: Liste von Spaltennamen", field="nicht_verwenden")
    aus["nicht_verwenden"] = nv
    return aus


def roh_herkunft_text(a: dict, zu: dict, stunden: list[dict], datei_name: str, jetzt: str) -> str:
    """HERKUNFT.md der hochgeladenen Rohdaten mit den Pflichtangaben (docs/palm/antrieb-wege.md, Abschnitt 7)."""
    lage = zu["station_lage"]
    ort = (f"{lage['breite']}° N, {lage['laenge']}° O (WGS84)" if "breite" in lage else
           f"Rechtswert {lage['rechtswert']} m, Hochwert {lage['hochwert']} m (EPSG:{lage['epsg']})")
    hoehen = ", ".join(f"{k} {v:g} m" for k, v in zu["messhoehen_m"].items()) or "nicht angegeben"
    if "wind" not in zu["messhoehen_m"]:
        hoehen += "; Windmesshöhe fehlt: im Fallbau gilt die Annahme 10 m"
    utc0, utc1 = stunden[0]["mez"] - MEZ, stunden[-1]["mez"] - MEZ    # Stunden nach dem Zeitbezug
    zeilen = [f"# Herkunft der Rohdaten: {a['name']}", "",
              f"- Anbieter oder Betreiber: {a['anbieter']}", f"- Station oder Gerät: {a['station']}",
              f"- Ort: {a['ort']}", f"- Lage der Station: {ort}", f"- Messhöhen über Grund: {hoehen}",
              f"- Zeitbezug: Spalte zeit_utc in UTC, ein Wert je volle Stunde; {ZEITBEZUG_TEXT[a['zeitbezug']]} "
              "(Angabe beim Upload)",
              f"- Zeitraum: {utc0.isoformat()} bis {utc1.isoformat()} UTC (aus den Daten, {len(stunden)} Stunden)",
              f"- Abrufdatum: {a['abruf']}", f"- Abrufweg: Upload in der Weboberfläche am {jetzt}, Datei `{datei_name}`",
              f"- Lizenz oder Nutzungserlaubnis: {a['lizenz']}",
              "- Bearbeitung von der Rohdatei zur CSV: " + a["bearbeitung"].replace("\n", " ")]
    if a["richtung"] is not None:
        zeilen.append(f"- Feste Windrichtung: {a['richtung']:g}° (Angabe beim Upload; die CSV enthält keine Richtung "
                      "bei Wind über 0)")
    return "\n".join(zeilen) + "\n"


# ---------------------------------------------------------------- TRY ablegen
def _kopfzeilen(text: str) -> list[str]:
    kopf = []
    for zeile in text.splitlines():
        if zeile.startswith("Format"):
            break
        if zeile.strip():
            kopf.append(zeile.rstrip())
    return kopf


def _kachel_herkunft(kachel: str, weg: str, quelle_name: str, kopf: list[str], jetzt: str, lage=None, zelle=None,
                     werkzeug: str = "site/gemeinsam/scripts/try_holen.py", abruf: str | None = None) -> str:
    return (f"# Herkunft: DWD-Testreferenzjahre, Kachel {kachel}\n\n"
            "Ortsgenaue Testreferenzjahre (TRY 2017) von DWD und BBSR; Aufbau und Zeitbezug im TRY-Handbuch.\n\n"
            f"- **Bezugsweg:** {weg}\n"
            + (f"- **Abrufdatum:** {abruf}\n" if abruf else "")
            + f"- **Abgelegt:** {jetzt} mit `{werkzeug}` aus `{quelle_name}`.\n"
            + (f"- **Angefragter Ort:** {lage[0]}° N, {lage[1]}° O (WGS84).\n" if lage else "")
            + (f"- **Gitterzelle:** {zelle['id']} (EPSG:3034, x {zelle['x']} m, y {zelle['y']} m).\n" if zelle else "")
            + f"- **Kennung im Dateinamen:** {kachel} (Bezugskoordinate der Zelle in WGS84, wie im Portal angezeigt).\n"
            "- **Dateikopf:**\n\n" + "\n".join(f"      {k}" for k in kopf) + "\n\n"
            "- **Nutzung:** GeoNutzV (geldleistungsfrei; Quellenvermerk Pflicht, Bearbeitung mit Veränderungshinweis). "
            f"Bei Weitergabe von Ergebnissen: „{QUELLENVERMERK}“. Quellen im KlimaCheck-Repository: "
            "`docs/literatur/literatur.bib`, Schlüssel `geonutzv`, `gmodg_try2017`.\n"
            "- **Prüfsummen:** `eingaben.sha256`.\n\nMessreihen daraus: `site/gemeinsam/scripts/reihe_bauen.py try`.\n")


def try_ablegen(inhalt: bytes, quelle_name: str, weg: str, lage=None, zelle=None, *, wurzel: Path) -> Path:
    """DWD-ZIP einer Kachel nach <wurzel>/<kachel>/ ablegen (Kommandozeile try_holen.py): alle Dateien flach,
    eingaben.sha256 und HERKUNFT.md; liegt die Kachel schon vor, Meldung."""
    try:
        z = zipfile.ZipFile(io.BytesIO(inhalt))
    except zipfile.BadZipFile:
        raise Meldung("msg.series_import.try_zip_invalid", "Keine ZIP-Datei") from None
    dats = [n for n in z.namelist() if DAT.search(n)]
    kacheln = {DAT.search(n).group(2) for n in dats}
    if len(kacheln) != 1:
        raise Meldung("msg.series_import.try_tile_count",
                      f"Erwartet genau eine Kachel mit TRY-Dateien, gefunden {sorted(kacheln) or 'keine'}",
                      tiles=", ".join(sorted(kacheln)) or "–")
    kachel = kacheln.pop()
    ziel = Path(wurzel) / kachel
    if ziel.exists():
        raise Meldung("msg.series_import.try_tile_exists", f"{ziel} gibt es schon; die Kachel liegt vor", tile=kachel)
    ziel.mkdir(parents=True)
    namen = []
    for n in z.namelist():
        base = Path(n).name                                     # flach, keine Pfade aus der ZIP
        if n.endswith("/") or not base or base.startswith("."):
            continue
        (ziel / base).write_bytes(z.read(n))
        namen.append(base)
    (ziel / "eingaben.sha256").write_text(
        "".join(f"{hashlib.sha256((ziel / n).read_bytes()).hexdigest()}  {n}\n" for n in sorted(namen)), encoding="utf-8")
    kopf = _kopfzeilen((ziel / Path(dats[0]).name).read_text(encoding="latin-1"))
    (ziel / "HERKUNFT.md").write_text(_kachel_herkunft(kachel, weg, quelle_name, kopf, jetzt_utc(), lage, zelle),
                                      encoding="utf-8")
    return ziel


# ---------------------------------------------------------------- TRY-Upload (Weboberfläche, nur Admin)
TRY_MAX_BYTES = 50 * 1024 * 1024
TRY_ENTPACKT_MAX_BYTES = 100 * 1024 * 1024
TRY_WEG = ("manueller Download aus dem Klimaberatungsmodul des DWD (https://kunden.dwd.de/obt/) mit dem Konto des "
           "Nutzers, Upload in der Weboberfläche (Verwaltung)")
TRY_WERKZEUG = "KlimaCheck-Weboberfläche, Upload (klimacheck_core.reihen_import.try_hochladen)"
TRY_REIHEN = tuple(f"{j}_{v}" for j in ("2015", "2045") for v in ("jahr", "somm", "wint"))
TRY_REIHEN_VORGABE = ("2015_somm", "2045_somm")


def handbuch(name: str) -> bool:
    return name.lower().endswith(".pdf") and "handbuch" in name.lower()


def try_upload_dateien(inhalt: bytes, dateiname: str) -> list[tuple[str, bytes]]:
    """Dateien eines TRY-Uploads: eine .dat oder eine ZIP; aus der ZIP nur TRY-.dat und Handbuch-PDF, flach (ohne
    Pfade), entpackt höchstens TRY_ENTPACKT_MAX_BYTES (beim Lesen geprüft)."""
    base = Path(str(dateiname)).name
    if DAT.search(base):
        return [(base, inhalt)]
    try:
        z = zipfile.ZipFile(io.BytesIO(inhalt))
    except zipfile.BadZipFile:
        raise Meldung("msg.series_import.try_zip_invalid", "Weder ZIP noch TRY-Datei (TRY<jahr>_<kachel>_<art>.dat)") from None
    aus, namen, summe = [], set(), 0
    with z:
        for info in z.infolist():
            name = Path(info.filename.replace("\\", "/")).name
            if info.is_dir() or not name or name.startswith(".") or not (DAT.search(name) or handbuch(name)):
                continue
            if name in namen:
                raise Meldung("msg.series_import.try_duplicate_name", f"{name} steht mehrfach in der ZIP", file=name)
            with z.open(info) as f:
                daten = f.read(TRY_ENTPACKT_MAX_BYTES - summe + 1)
            summe += len(daten)
            if summe > TRY_ENTPACKT_MAX_BYTES:
                raise Meldung("msg.series_import.try_unpacked_too_large",
                              f"ZIP entpackt größer als {TRY_ENTPACKT_MAX_BYTES // 2**20} MB",
                              max_mb=TRY_ENTPACKT_MAX_BYTES // 2**20)
            namen.add(name)
            aus.append((name, daten))
    if not any(DAT.search(n) for n, _ in aus):
        raise Meldung("msg.series_import.try_tile_count", "Erwartet genau eine Kachel mit TRY-Dateien, gefunden keine",
                      tiles="–")
    return aus


def _dat_pruefen(name: str, daten: bytes) -> list[str]:
    text = daten.decode("latin-1")
    kopf = _kopfzeilen(text)
    if not any(z.startswith("Rechtswert") for z in kopf) or not any(z.startswith("Hochwert") for z in kopf):
        raise Meldung("msg.series_import.try_header_coordinates", f"{name}: Kopf ohne Rechtswert und Hochwert", file=name)
    try_lesen(Path(name), text)                                 # Format und 8760 Stunden
    return kopf


def _sha256_lesen(datei: Path) -> dict[str, str]:
    aus = {}
    if datei.exists():
        for z in datei.read_text(encoding="utf-8").splitlines():
            h, _, n = z.partition("  ")
            if h and n:
                aus[n] = h
    return aus


def try_hochladen(dateien: list[tuple[str, bytes]], quelle_name: str, abruf: str, reihen, *, wurzel: Path,
                  jetzt: str | None = None) -> dict:
    """TRY-Dateien einer Kachel ablegen und gewählte Gesamtreihen bauen (Block C, creu 24.12.2026; nur Admin).

    Genau eine Kachel; jede .dat mit Kopf (Rechtswert, Hochwert) und 8760 Stunden. Neue Kachel: Ordner wie
    try_ablegen, vorbereitet und in einem Schritt an den Ort. Vorhandene Kachel: fehlende Dateien ergänzen,
    eingaben.sha256 und HERKUNFT.md fortschreiben; gleicher Name mit gleicher Prüfsumme nutzt die vorhandene Datei,
    andere Prüfsumme: Meldung, nichts geändert. Gesamtreihen try<jahr>_<art>_<kachel> aus den hochgeladenen Dateien;
    eine vorhandene Gesamtreihe wird nie überschrieben (ihre Prüfsumme sperrte sonst Rezepte), sie bleibt und wird
    als vorhanden gemeldet.

    Bestand selbst geprüft (Punkt 5, creu 24.12.2026), nicht nur der Eintrag in eingaben.sha256: weicht eine
    vorhandene Datei von ihrem Eintrag ab, Meldung try_stored_file_differs und nichts geändert. Fehlt eine
    eingetragene Datei und hat der Upload die eingetragene Prüfsumme, wird sie wieder ergänzt; sonst abgelehnt.
    Liegt eine Datei ohne Eintrag vor und hat der Upload denselben Inhalt, wird der Eintrag nachgetragen.
    Scheitert ein Schritt, sind Dateien, eingaben.sha256 und HERKUNFT.md wieder im alten Stand."""
    import fcntl
    jetzt = jetzt or jetzt_utc()
    try:
        abruf = dt.date.fromisoformat(abruf).isoformat() if isinstance(abruf, str) else None
    except ValueError:
        abruf = None
    if abruf is None:
        raise Meldung("msg.series_import.date_field_invalid", "Abrufdatum: JJJJ-MM-TT", field="abruf")
    reihen = list(dict.fromkeys(reihen or []))
    falsch = [r for r in reihen if r not in TRY_REIHEN]
    if falsch:
        raise Meldung("msg.series_import.try_series_choice_invalid", f"Gesamtreihe {falsch[0]!r} unbekannt",
                      choice=str(falsch[0]))
    dats = {n: d for n, d in dateien if DAT.search(n)}
    kacheln = {DAT.search(n).group(2) for n in dats}
    if len(kacheln) != 1:
        raise Meldung("msg.series_import.try_tile_count",
                      f"Erwartet genau eine Kachel mit TRY-Dateien, gefunden {sorted(kacheln) or 'keine'}",
                      tiles=", ".join(sorted(kacheln)) or "–")
    kachel = kacheln.pop()
    if not re.fullmatch(r"[0-9A-Za-z]{1,40}", kachel):
        raise Meldung("msg.series_import.try_file_name_invalid", f"Kachelkennung {kachel!r} ungültig", file=kachel)
    koepfe = {n: _dat_pruefen(n, d) for n, d in sorted(dats.items())}
    quellen = {}                                               # Reihe → Dateiname
    for r in reihen:
        jahr, art = r.split("_")
        n = f"TRY{jahr}_{kachel}_{art.capitalize()}.dat"
        if n not in dats:
            raise Meldung("msg.series_import.try_series_source_missing",
                          f"Gesamtreihe {r}: {n} ist nicht im Upload", choice=r, file=n)
        quellen[r] = n
    wurzel = Path(wurzel)
    wurzel.mkdir(parents=True, exist_ok=True)
    sperre = os.open(wurzel, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        ziel = wurzel / kachel
        neu = not ziel.exists()
        vorhanden = _sha256_lesen(ziel / "eingaben.sha256") if not neu else {}
        for n, eintrag in sorted(vorhanden.items()):        # Bestand selbst prüfen, nicht nur den Eintrag
            if (ziel / n).is_file() and sha256(ziel / n) != eintrag:
                raise Meldung("msg.series_import.try_stored_file_differs",
                              f"{n}: vorhandene Datei weicht von ihrem Eintrag in eingaben.sha256 ab; nichts geändert",
                              file=n)
        genutzt, ergaenzt, wiederhergestellt, nachgetragen = [], [], [], []
        for n, d in sorted(dateien):
            h = hashlib.sha256(d).hexdigest()
            eintrag = vorhanden.get(n)
            datei = None if neu or not (ziel / n).is_file() else sha256(ziel / n)
            if eintrag is None and datei is None:
                ergaenzt.append(n)
            elif (eintrag or datei) != h:
                raise Meldung("msg.series_import.try_checksum_differs",
                              f"{n}: andere Prüfsumme als die vorhandene Datei der Kachel; nichts geändert", file=n)
            elif datei is None:                               # eingetragen, aber fehlend: gleiche Prüfsumme
                ergaenzt.append(n)
                wiederhergestellt.append(n)
            elif eintrag is None:                             # Datei ohne Eintrag, gleicher Inhalt
                genutzt.append(n)
                nachgetragen.append(n)
            else:
                genutzt.append(n)
        reihen_ziel = {r: f"try{r.split('_')[0]}_{r.split('_')[1]}_{kachel}" for r in reihen}
        reihen_vorhanden = [r for r, nm in reihen_ziel.items() if (ziel / "reihen" / nm).exists()]
        bauen = [r for r in reihen if r not in reihen_vorhanden]
        temp = vorbereitungsordner(wurzel if neu else ziel)
        verschoben: list[Path] = []
        ersetzt: list[str] = []
        alt_inhalt: dict[str, bytes | None] = {}
        try:
            for n in ergaenzt:
                (temp / n).write_bytes(dict(dateien)[n])
            for r in bauen:                                     # Reihe gegen den endgültigen Ort der Datei bauen
                nm = reihen_ziel[r]
                quelle = (temp / quellen[r]) if quellen[r] in ergaenzt else (ziel / quellen[r])
                prot, herkunft = try_reihe(quelle, nm, ziel / "reihen" / nm, ganz=True, jetzt=jetzt,
                                           werkzeug=TRY_WERKZEUG, roh_ordner=ziel)
                (temp / "reihen" / nm).mkdir(parents=True)
                schreiben(temp / "reihen" / nm, nm, prot, herkunft)
            if neu:
                kopf = koepfe[sorted(koepfe)[0]]
                (temp / "eingaben.sha256").write_text(
                    "".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in sorted(dateien)), encoding="utf-8")
                (temp / "HERKUNFT.md").write_text(_kachel_herkunft(kachel, TRY_WEG, quelle_name, kopf, jetzt,
                                                                   werkzeug=TRY_WERKZEUG, abruf=abruf), encoding="utf-8")
                os.rename(temp, ziel)
                verschoben.append(ziel)
            elif ergaenzt or bauen or nachgetragen:
                summen = {**vorhanden, **{n: hashlib.sha256(d).hexdigest() for n, d in dateien
                                          if n in ergaenzt or n in nachgetragen}}
                (temp / "eingaben.sha256").write_text("".join(f"{summen[n]}  {n}\n" for n in sorted(summen)),
                                                      encoding="utf-8")
                alt_h = (ziel / "HERKUNFT.md").read_text(encoding="utf-8") if (ziel / "HERKUNFT.md").exists() else ""
                (temp / "HERKUNFT.md").write_text(
                    alt_h.rstrip("\n") + f"\n\n## Ergänzt am {jetzt}\n\n- **Bezugsweg:** {TRY_WEG}\n"
                    f"- **Abrufdatum:** {abruf}\n- **Abgelegt:** mit `{TRY_WERKZEUG}` aus `{quelle_name}`.\n"
                    f"- **Neue Dateien:** {', '.join(f'`{n}`' for n in ergaenzt) or 'keine'}\n"
                    f"- **Vorhandene Dateien genutzt (gleiche Prüfsumme):** "
                    f"{', '.join(f'`{n}`' for n in genutzt) or 'keine'}\n"
                    f"- **Gesamtreihen gebaut:** {', '.join(f'`{reihen_ziel[r]}`' for r in bauen) or 'keine'}\n"
                    + (f"- **Fehlende Dateien wieder ergänzt (eingetragene Prüfsumme):** "
                       f"{', '.join(f'`{n}`' for n in wiederhergestellt)}\n" if wiederhergestellt else "")
                    + (f"- **Eintrag in eingaben.sha256 nachgetragen (gleicher Inhalt):** "
                       f"{', '.join(f'`{n}`' for n in nachgetragen)}\n" if nachgetragen else ""),
                    encoding="utf-8")
                if bauen and not (ziel / "reihen").exists():
                    (ziel / "reihen").mkdir()
                    verschoben.append(ziel / "reihen")
                for n in ergaenzt:                              # einzeln an den Ort; bei Fehler zurück
                    os.link(temp / n, ziel / n)
                    verschoben.append(ziel / n)
                for r in bauen:
                    os.rename(temp / "reihen" / reihen_ziel[r], ziel / "reihen" / reihen_ziel[r])
                    verschoben.append(ziel / "reihen" / reihen_ziel[r])
                for n in ("eingaben.sha256", "HERKUNFT.md"):    # alter Inhalt für die Rücknahme
                    alt_inhalt[n] = (ziel / n).read_bytes() if (ziel / n).exists() else None
                for n in ("eingaben.sha256", "HERKUNFT.md"):
                    os.replace(temp / n, ziel / n)
                    ersetzt.append(n)
        except BaseException:
            for n in reversed(ersetzt):                         # eingaben.sha256 und HERKUNFT.md zurück
                if alt_inhalt.get(n) is None:
                    (ziel / n).unlink(missing_ok=True)
                else:
                    zurueck = ziel / f".{n}.zurueck"
                    zurueck.write_bytes(alt_inhalt[n])
                    os.replace(zurueck, ziel / n)
            for p in reversed(verschoben):
                if neu and p == ziel:
                    continue                                    # neue Kachel liegt vollständig vor
                if p == ziel / "reihen":
                    p.rmdir() if p.exists() and not any(p.iterdir()) else None
                elif p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    p.unlink(missing_ok=True)
            raise
        finally:
            shutil.rmtree(temp, ignore_errors=True)
    finally:
        os.close(sperre)
    kennung = [str(Path("gemeinsam/klima/try") / kachel / "reihen" / reihen_ziel[r] / f"{reihen_ziel[r]}_protokoll.json")
               for r in reihen]
    return {"kachel": kachel, "neu": neu, "dateien_neu": [] if not neu else [n for n, _ in sorted(dateien)],
            "dateien_ergaenzt": [] if neu else ergaenzt, "dateien_genutzt": genutzt,
            "dateien_wiederhergestellt": wiederhergestellt, "eintraege_nachgetragen": nachgetragen,
            "reihen_gebaut": [reihen_ziel[r] for r in bauen], "reihen_vorhanden": [reihen_ziel[r] for r in reihen_vorhanden],
            "reihen": kennung}
