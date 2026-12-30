"""Projektbezogene Praktikumsbeobachtungen und Vergleich an gespeicherten PALM-Zellen."""
from __future__ import annotations

from bisect import bisect_left
import csv
import hashlib
import io
import json
import math
import re
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from affine import Affine
from pyproj import Transformer

from klimacheck_core.meldungen import Meldung
from klimacheck_core.standort import modell_zu_welt

from . import ergebnisse, report_data

FELDER = ("sensor", "lon_deg", "lat_deg", "height_m", "quantity", "unit", "time", "interval_s", "value")
KENNUNG = re.compile(r"[0-9a-f]{64}")
MAX_BYTES = 2 * 1024 * 1024
MAX_ZEILEN = 10000
GROESSEN = ("tsurf", "ta2m")


def utc(wert: str) -> datetime:
    zeit = datetime.fromisoformat(wert)
    if zeit.utcoffset() is None:
        raise ValueError("UTC offset required")
    return zeit.astimezone(timezone.utc)


def lesen(text: str) -> list[dict]:
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise Meldung("msg.observations.file_size", "Die Messwertdatei ist zu groß")
    r = csv.DictReader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    try:
        kopf = tuple(r.fieldnames or ())
    except csv.Error:
        kopf = ()
    if kopf != FELDER:
        raise Meldung("msg.observations.columns", "Die Kopfzeile entspricht nicht der CSV-Vorlage")
    werte, sensorlagen, schluessel = [], {}, set()
    try:
        for z in r:
            sensor = z["sensor"].strip()
            groesse = z["quantity"]
            lon, lat, hoehe, wert = (float(z[k]) for k in ("lon_deg", "lat_deg", "height_m", "value"))
            zeit = utc(z["time"])
            mittel = int(z["interval_s"])
            lage = lon, lat, hoehe
            key = sensor, groesse, zeit, mittel
            if (None in z or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,48}", sensor) or
                    not all(map(math.isfinite, (*lage, wert))) or
                    not (-180 <= lon <= 180 and -90 <= lat <= 90 and 0 <= hoehe and 0 <= mittel <= 86400) or
                    groesse not in GROESSEN or z["unit"] != "degC" or
                    (groesse == "tsurf" and hoehe != 0) or key in schluessel or
                    sensorlagen.setdefault(sensor, lage) != lage or len(werte) >= MAX_ZEILEN):
                raise ValueError("Invalid or duplicate observation")
            schluessel.add(key)
            werte.append(dict(sensor=sensor, lon_deg=lon, lat_deg=lat, height_m=hoehe, quantity=groesse,
                              time_utc=zeit.isoformat(), interval_s=mittel, value=wert))
    except (ValueError, KeyError, TypeError, AttributeError, csv.Error, OverflowError) as e:
        raise Meldung("msg.observations.row_invalid", "Messwertzeile ungültig", line=r.line_num) from e
    if not werte:
        raise Meldung("msg.observations.empty", "Die Datei enthält keine Messwerte")
    return werte


def ablegen(ordner: Path, text: str, herkunft: dict) -> dict:
    zeilen = lesen(text)
    roh = text.encode("utf-8")
    sha = hashlib.sha256(roh).hexdigest()
    d = {**herkunft, "sha256_csv": sha, "zeilen": len(zeilen),
         "sensoren": sorted({z["sensor"] for z in zeilen}), "von_utc": min(z["time_utc"] for z in zeilen),
         "bis_utc": max(z["time_utc"] for z in zeilen), "schema": 1}
    inhalt = json.dumps(d, ensure_ascii=False, sort_keys=True).encode("utf-8")
    kennung = hashlib.sha256(inhalt).hexdigest()
    ordner.mkdir(parents=True, exist_ok=True)
    ziel = ordner / kennung
    if not ziel.is_dir():
        with tempfile.TemporaryDirectory(dir=ordner, prefix=".import-") as tmp:
            t = Path(tmp)
            (t / "beobachtungen.csv").write_bytes(roh)
            (t / "herkunft.json").write_bytes(inhalt)
            try:
                t.rename(ziel)
            except OSError:
                if not ziel.is_dir():
                    raise
    return {"id": kennung, **d}


def katalog(ordner: Path) -> list[dict]:
    return [{"id": p.parent.name, **json.loads(p.read_bytes())}
            for p in sorted(ordner.glob("*/herkunft.json")) if KENNUNG.fullmatch(p.parent.name)]


def daten(ordner: Path, kennung: str):
    ziel = ordner / kennung
    if not KENNUNG.fullmatch(kennung) or not ziel.is_dir():
        raise Meldung("msg.observations.unknown", "Unbekannte Beobachtungsreihe")
    herkunft = json.loads((ziel / "herkunft.json").read_bytes())
    roh = (ziel / "beobachtungen.csv").read_bytes()
    if hashlib.sha256(roh).hexdigest() != herkunft["sha256_csv"]:
        raise Meldung("msg.observations.checksum", "Prüfsumme der Beobachtungsreihe weicht ab")
    return herkunft, lesen(roh.decode("utf-8"))


def beispiel(standort, tag: date) -> str:
    """Annahme für die Übung: zwei unabhängige analytische Tagesgänge an Modellpositionen."""
    flaechen = np.argwhere((standort.gebaeude_hoehe == 0) & (standort.boden_code > 0))
    if len(flaechen) < 2:
        raise Meldung("msg.observations.example_location", "Für das Beispiel werden zwei freie Zellen benötigt")
    proj = Transformer.from_crs(standort.epsg, 4326, always_xy=True)
    aus = io.StringIO(newline="")
    w = csv.writer(aus)
    w.writerow(FELDER)
    for n, index in enumerate((len(flaechen) // 4, len(flaechen) * 3 // 4), 1):
        i, j = flaechen[index]
        lon, lat = proj.transform(*modell_zu_welt(standort, (j + .5) * standort.zelle, (i + .5) * standort.zelle))
        for stunde in range(8, 17):
            zeit = datetime(tag.year, tag.month, tag.day, stunde, tzinfo=timezone.utc)
            wert = 19 + (12 + 3*n) * math.cos((stunde - 13)/6 * math.pi/2)
            w.writerow((f"demo_{n}", f"{lon:.9f}", f"{lat:.9f}", 0, "tsurf", "degC", zeit.isoformat(), 0, round(wert, 2)))
    return aus.getvalue()


def _ausgabe(job, fall, groesse, art):
    datei = ergebnisse._datei(job, fall, art)
    if datei is None:
        return {}
    variable = ergebnisse.GROESSEN[groesse][1]
    result = {}
    with ergebnisse.Dataset(datei) as nc:
        t = nc.variables.get("time")
        feld = nc.variables.get(variable)
        if t is None or feld is None:
            return {}
        einheit = getattr(feld, "units", None)
        if einheit not in ({"K"} if groesse == "tsurf" else report_data.CELSIUS_UNITS):
            raise Meldung("msg.observations.model_unit", "Die Einheit der Modellausgabe ist nicht vergleichbar")
        origin, _ = report_data.axis_origin(t)
        if origin is None:
            raise Meldung("msg.observations.model_time", "Der Modellausgabe fehlt der UTC-Bezug")
        mittel = art == "av"
        grenzen = getattr(t, "bounds", None)
        dauer = report_data.palm_averaging_interval(nc, job / "INPUT" / f"{fall}_p3d")[0] if mittel and grenzen is None else None
        for index in range(len(t)):
            sekunden = report_data.model_seconds(t, index)
            if sekunden is None:
                continue
            if mittel and grenzen is not None:
                fenster = report_data.netcdf_time_bounds(nc, t, index, sekunden)
                if fenster is None:
                    continue
                anfang, sekunden = fenster
                intervall = sekunden - anfang
            else:
                intervall = dauer if mittel else 0
            if intervall is not None:
                result[(origin + timedelta(seconds=sekunden), intervall)] = index
    return result


def _matching_time(achse, zeit, toleranz_s):
    j = bisect_left(achse, (zeit,))
    naechste = achse[max(0, j - 1):j + 1]
    if not naechste:
        return None, None
    kandidat, index = min(naechste, key=lambda x: abs((x[0] - zeit).total_seconds()))
    if abs((kandidat - zeit).total_seconds()) > toleranz_s:
        return None, None
    return kandidat, index


def vergleichen(job: Path, fall: str, bau: dict, daten: list[dict], groesse: str,
                 toleranz_s: int = 0) -> list[dict]:
    raum = ergebnisse.raumbezug(job, fall, mit_form=True)
    if "epsg" not in raum:
        raise Meldung("msg.results.georeference_unavailable", "Dem Lauf fehlt der gespeicherte Raumbezug")
    ny, nx = raum["form"]
    proj = Transformer.from_crs(4326, raum["epsg"], always_xy=True)
    pixel = ~Affine(*ergebnisse.kartentransformation(raum, ny))
    # Die Messreihe kann Mittel und Momentanwerte am gleichen Termin enthalten.
    # Jede Zeitachse behält deshalb ihre eigene Datei und ihren eigenen Index.
    daten = [z for z in daten if z["quantity"] == groesse]
    arten = {"xy" if z["interval_s"] == 0 else "av" for z in daten}
    achsen = {}
    if ergebnisse._vorschau(job, fall) is None and (groesse != "ta2m" or bau.get("modus") == "les"):
        for art in sorted(arten):
            # Im Oberflächenmodus gibt es nur Momentanwerte.
            if art == "av" and bau.get("modus") != "les":
                continue
            for (zeit, intervall), index in _ausgabe(job, fall, groesse, art).items():
                achsen.setdefault(intervall, []).append((zeit, (art, index)))
    for achse in achsen.values():
        achse.sort()
    aus, nach_zeit = [], {}
    for z in daten:
        x, y = pixel @ proj.transform(z["lon_deg"], z["lat_deg"])
        grund = None
        zeit = utc(z["time_utc"])
        modellzeit, index = _matching_time(achsen.get(z["interval_s"], []), zeit, toleranz_s)
        if not (0 <= x < nx and 0 <= y < ny):
            grund = "outside"
        elif z["height_m"] != (2 if groesse == "ta2m" else 0):
            grund = "height"
        elif index is None:
            grund = "time" if achsen else "quantity"
        eintrag = {**z, "model": None, "model_minus_observed": None, "reason": grund,
                   "model_time_utc": None, "time_offset_s": None}
        aus.append(eintrag)
        if grund is None:
            eintrag.update(model_time_utc=modellzeit.isoformat(),
                           time_offset_s=round((modellzeit - zeit).total_seconds(), 3))
            nach_zeit.setdefault(index, []).append((eintrag, int(y), int(x)))
    for (art, index), orte in nach_zeit.items():
        raster, _ = ergebnisse.feld(job, fall, groesse, index, ausgabeart=art)
        if raster.shape != (ny, nx):
            raise Meldung("msg.results.georeference_unavailable", "Modellfeld und Kerngitter passen nicht zusammen")
        for zeile, i, j in orte:
            wert = float(raster[i, j])
            if math.isfinite(wert):
                zeile.update(model=round(wert, 3), model_minus_observed=round(wert - zeile["value"], 3))
            else:
                zeile["reason"] = "missing"
    return aus
