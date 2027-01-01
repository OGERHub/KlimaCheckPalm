"""HOSTRADA (DWD, Version 1.0) aus dem lokalen Spiegel lesen und daraus Antriebsgrößen ableiten.

Festlegungen des Projektleiters vom 22.12.2026 (DECISIONS, Datenbezug):

* Spiegel unter <KC_DATEN>/gemeinsam/klima/hostrada/<Parameterverzeichnis wie opendata>/, Monatsdateien unverändert,
  daneben SHA256SUMS und Download-Protokoll (site/gemeinsam/scripts/hostrada_holen.py). Fehlt ein benötigter Monat:
  Abbruch mit Meldung, kein Ausweichen.
* Gitter 720 × 938, EPSG:3034, X ab 3670500, Y ab 2242500, aufsteigend, 1000 m; Zellmitten auf …500 m wie die
  Zellen nach standort.zelle_3034.
* Alle Größen außer rsds sind Augenblickswerte zur vollen UTC-Stunde (cell_methods „time: point“). rsds mit Stempel t
  ist das Mittel über [t − 1 h, t); time_bnds der Datei ([t, t + 1 h)) ist falsch (geprüft am Juni 2026, Zelle
  Steinmühle; deckt sich mit DWD-Beschreibung und TRY-Handbuch: B, D, A = Mittel der vergangenen Stunde).
* ps und psl stehen in hPa (ganzzahlig), obwohl units = „Pa“; das units-Attribut wird ignoriert.
* tdew: long_name „Daily Mean …“ ist falsch, es sind stündliche Augenblickswerte.
* uhi ist in tas enthalten; nicht addieren, nicht im Antrieb verwenden.

Strahlung („Version 2“, eigene Ableitung):

* Globalstrahlung um die volle Stunde t: (rsds(t) + rsds(t + 1 h)) / 2, also das Mittel über [t − 1 h, t + 1 h).
* Diffusstrahlung: sw_global · (1 − Direktanteil), Direktanteil B/(B + D) aus der TRY derselben Zelle; Struktur nach
  TRY-Handbuch Kap. 4.6.2 (dort SID/SIS aus dem Satellitendatensatz). Auflösung der Tabelle nach Bedeckung N ×
  Sonnenhöhe (< 10°, 10–30°, ≥ 30°), Projektleiter 22.12.2026; Klassenwert energiegewichtet ΣB/ΣG (je Klasse
  Σ G·(1 − ΣB/ΣG) = ΣD). Kreuzvalidierung scripts/direktanteil_pruefen.py an der TRY der Liebig-Zelle, RMSE von D:
  konstant 82,3, N 47,8, N × 3 Klassen 45,1 W/m² (ungewichtet 48,8); „n“ nur zum Überschreiben.
* Gegenstrahlung nach [flerchinger2009], Tab. 1 und 2: wolkenlos Dilley und O'Brien (1998) nach Flerchinger et al.,
  Lclr = 59,38 + 113,7·(To/273,16)^6 + 96,96·√(w/25), w = 4650·eo/To, eo in kPa, To in K, wie gedruckt.
  Die Fußnote zu Tab. 1 nennt für w cm; der Zahlenwert entspricht mm bzw. kg/m². Wie gedruckt plausibel: 20 °C,
  Taupunkt 10 °C → Lclr ≈ 318 W/m², εclr ≈ 0,76 (als cm gelesen 260 W/m², 0,62); gegen die vom DWD berechnete
  TRY-Gegenstrahlung bei N = 0 (Liebig-Zelle) Bias +13,6 statt −36,3 W/m². Original Dilley und O'Brien (1998) nicht
  eingesehen (Projektleiter 22.12.2026). Wolkenkorrektur
  Unsworth und Monteith (1975) nach Flerchinger et al., εa = (1 − 0,84·c)·εclr + 0,84·c, εclr = Lclr/(σ·To^4),
  Ld = εa·σ·To^4; eo aus tdew mit der Magnus-Formel von antrieb.magnus (Konstanten wie PALM magnus_0d), c = clt/8.
  σ wie PALM sigma_sb (basic_constants_and_equations_mod.f90:56).
"""
from __future__ import annotations

import calendar
import hashlib
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

from .meldungen import Meldung

URL = "https://opendata.dwd.de/climate_environment/CDC/grids_germany/hourly/hostrada/"
VERSION = "HOSTRADA-v1-0"
# Parameterverzeichnis (wie opendata) → Variablenname in der Datei
PARAMETER = {"air_temperature_mean": "tas", "cloud_cover": "clt", "dew_point": "tdew",
             "humidity_mixing_ratio": "mixr", "humidity_relative": "hurs", "pressure_sealevel": "psl",
             "pressure_surface": "ps", "radiation_downwelling": "rsds",
             "urban_heat_island_intensity": "uhi", "wind_direction": "sfcWind_direction", "wind_speed": "sfcWind"}
VERZEICHNIS = {v: k for k, v in PARAMETER.items()}
# Für eine Antriebsreihe gebraucht (uhi ist in tas enthalten und wird nicht verwendet; mixr, psl ebenfalls nicht)
ANTRIEB = ("tas", "hurs", "sfcWind", "sfcWind_direction", "ps", "rsds", "tdew", "clt")
SIGMA_SB = 5.67037e-08          # PALM basic_constants_and_equations_mod.f90:56
T0 = 273.15
ZITIERWEISE = "HOSTRADA – High-resolution grids of hourly variables for Germany, Version 1.0 (DWD 2024)"
LIZENZ = "GeoNutzV (Verordnung zur Festlegung der Nutzungsbestimmungen für die Bereitstellung von Geodaten des Bundes)"
METHODENQUELLE = "Krähenmann et al. 2018 (beschreibt die Vorgängerraster 1995–2012)"
# Auflösungen der Direktanteil-Tabelle aus der TRY: Grenzen der Sonnenhöhenklassen in Grad (leer = nur nach N).
# Vorgabe n_sonnenhoehe (Projektleiter 22.12.2026); n nur zum Überschreiben.
DIREKTANTEIL_AUFLOESUNGEN = {"n": (), "n_sonnenhoehe": (10.0, 30.0)}
DIREKTANTEIL_VORGABE = "n_sonnenhoehe"
# Messhöhen laut Datensatzbeschreibung (DESCRIPTION_gridsgermany_hourly_hostrada_en.pdf, Abschnitt ABSTRACT, im Archiv
# neben den Monatsdateien): „wind speed and direction (at 10m height)“; Temperatur, Taupunkt, relative Feuchte und
# Mischungsverhältnis „at 2m height“ (Projektleiter 22.12.2026).
WIND_HOEHE_M = 10.0
T_HOEHE_M = 2.0
MESSHOEHEN_FUNDSTELLE = ("HOSTRADA-Datensatzbeschreibung (EN), DESCRIPTION_gridsgermany_hourly_hostrada_en.pdf, "
                         "Abschnitt ABSTRACT: „wind speed and direction (at 10m height)“, Temperatur, Taupunkt, "
                         "relative Feuchte und Mischungsverhältnis „at 2m height“")


def wurzel(daten) -> Path:
    return Path(daten) / "gemeinsam" / "klima" / "hostrada"


def dateiname(var: str, jahr: int, monat: int) -> str:
    letzter = calendar.monthrange(jahr, monat)[1]
    return f"{var}_1hr_{VERSION}_BE_gn_{jahr}{monat:02d}0100-{jahr}{monat:02d}{letzter:02d}23.nc"


def datei(daten, var: str, jahr: int, monat: int) -> Path:
    """Pfad der Monatsdatei im Spiegel; fehlt sie: Meldung (Abbruch, kein Ausweichen)."""
    p = wurzel(daten) / VERZEICHNIS[var] / dateiname(var, jahr, monat)
    if not p.is_file():
        raise Meldung("msg.forcing.hostrada_month_missing",
                      f"HOSTRADA {var} {jahr}-{monat:02d} fehlt im lokalen Archiv ({p}); mit hostrada_holen.py "
                      "spiegeln, sobald der Monat veröffentlicht ist", variable=var, month=f"{jahr}-{monat:02d}",
                      nur_protokoll={"path": str(p)})
    return p


def monate(von: datetime, bis: datetime) -> list[tuple[int, int]]:
    """Kalendermonate (UTC) von von bis bis, beide eingeschlossen."""
    aus, j, m = [], von.year, von.month
    while (j, m) <= (bis.year, bis.month):
        aus.append((j, m))
        j, m = (j + 1, 1) if m == 12 else (j, m + 1)
    return aus


def _index(werte, ziel: float, achse: str, pfad: Path) -> int:
    w = np.asarray(werte, dtype=float)
    if w.size < 2 or not np.allclose(np.diff(w), 1000.0):
        raise ValueError(f"{pfad.name}: {achse} nicht aufsteigend im Abstand 1000 m")
    i = int(round((ziel - w[0]) / 1000.0))
    if not 0 <= i < w.size or abs(w[i] - ziel) > 1e-3:
        raise Meldung("msg.forcing.hostrada_cell_outside",
                      f"Zelle {achse} = {ziel:.0f} liegt nicht im HOSTRADA-Gitter", axis=achse, value=ziel)
    return i


def zellwerte(daten, var: str, zelle: dict, von_utc: datetime, bis_utc: datetime) -> tuple[list[datetime], np.ndarray]:
    """Stundenwerte einer Zelle (Rechts-/Hochwert EPSG:3034) von von_utc bis bis_utc (beide eingeschlossen).

    Skaliert wie in der Datei angegeben (scale_factor); ps/psl bleiben in hPa (units-Attribut „Pa“ ist falsch).
    Fehlwerte und Lücken: Meldung."""
    from netCDF4 import Dataset, num2date
    zeiten, werte = [], []
    for j, m in monate(von_utc, bis_utc):
        p = datei(daten, var, j, m)
        with Dataset(p) as d:
            ix = _index(d["X"][:], float(zelle["rechtswert"]), "X", p)
            iy = _index(d["Y"][:], float(zelle["hochwert"]), "Y", p)
            t = d["time"]
            zt = [datetime(z.year, z.month, z.day, z.hour) for z in num2date(t[:], t.units, t.calendar)]
            a = d[var][:, iy, ix]
        for z, w in zip(zt, np.ma.filled(np.ma.asarray(a, dtype=float), np.nan)):
            if von_utc <= z <= bis_utc:
                zeiten.append(z)
                werte.append(float(w))
    soll = int((bis_utc - von_utc).total_seconds() // 3600) + 1
    if len(zeiten) != soll or any(b - a != timedelta(hours=1) for a, b in zip(zeiten, zeiten[1:])):
        raise Meldung("msg.forcing.hostrada_hours_incomplete",
                      f"HOSTRADA {var}: {len(zeiten)} von {soll} Stunden {von_utc:%Y-%m-%d %H} bis {bis_utc:%Y-%m-%d %H} UTC",
                      variable=var, found=len(zeiten), expected=soll)
    v = np.asarray(werte)
    if not np.isfinite(v).all():
        raise Meldung("msg.forcing.hostrada_missing_values",
                      f"HOSTRADA {var}: {int((~np.isfinite(v)).sum())} Fehlwerte in der Zelle", variable=var)
    return zeiten, v


def global_um_stunde(rsds_t, rsds_t_plus_1h):
    """Globalstrahlung um die volle Stunde t (W/m²): Mittel aus rsds(t) = [t − 1 h, t) und rsds(t + 1 h) = [t, t + 1 h)."""
    return (np.asarray(rsds_t, dtype=float) + np.asarray(rsds_t_plus_1h, dtype=float)) / 2.0


def gegenstrahlung(t_c, tdew_c, clt_achtel) -> np.ndarray:
    """Atmosphärische Gegenstrahlung (W/m²) nach [flerchinger2009], Tab. 1 und 2: Dilley und O'Brien (wolkenlos),
    Wolkenkorrektur Unsworth und Monteith, c = clt/8."""
    from .antrieb import magnus
    to = np.asarray(t_c, dtype=float) + T0
    eo_kpa = magnus(np.asarray(tdew_c, dtype=float) + T0) / 1000.0
    w_cm = 4650.0 * eo_kpa / to
    l_clr = 59.38 + 113.7 * (to / 273.16) ** 6 + 96.96 * np.sqrt(w_cm / 25.0)
    eps_clr = l_clr / (SIGMA_SB * to ** 4)
    c = np.asarray(clt_achtel, dtype=float) / 8.0
    eps_a = (1.0 - 0.84 * c) * eps_clr + 0.84 * c
    return eps_a * SIGMA_SB * to ** 4


TRY_SPALTEN = ("RW", "HW", "MM", "DD", "HH", "t", "p", "WR", "WG", "N", "x", "RF", "B", "D", "A", "E", "IL")


def try_zeilen(pfad) -> list[dict]:
    zeilen = Path(pfad).read_text(encoding="latin-1").splitlines()
    ende = next(i for i, z in enumerate(zeilen) if z.strip() == "***")
    return [dict(zip(TRY_SPALTEN, map(float, z.split()))) for z in zeilen[ende + 1:] if z.split()]


def _klasse(n: int, h: float, grenzen: tuple) -> str:
    return f"{n}" if not grenzen else f"{n}|{int(np.searchsorted(grenzen, h, side='right'))}"


def direktanteil_tabelle(try_pfad, breite: float, laenge: float, aufloesung: str) -> dict:
    """Direktanteil B/(B + D) je Klasse aus einer TRY-Datei („Version 2“, Struktur nach TRY-Handbuch Kap. 4.6.2).

    Klasse = Bedeckung N (Achtel), bei aufloesung „n_sonnenhoehe“ zusätzlich die Sonnenhöhe in der Mitte der
    Vorstunde (B und D sind Mittel der vergangenen Stunde, HH in MEZ) nach den Grenzen in DIREKTANTEIL_AUFLOESUNGEN.
    Anteil = Summe B / Summe (B + D) über die Stunden mit B + D > 0 (energiegewichtet)."""
    from .antrieb import sonnenhoehe
    if aufloesung not in DIREKTANTEIL_AUFLOESUNGEN:
        raise ValueError(f"Auflösung {aufloesung!r}: erlaubt {sorted(DIREKTANTEIL_AUFLOESUNGEN)}")
    grenzen = DIREKTANTEIL_AUFLOESUNGEN[aufloesung]
    summe_b, summe_g, stunden = {}, {}, {}
    for z in try_zeilen(try_pfad):
        g = z["B"] + z["D"]
        if g <= 0 or z["N"] > 8:
            continue
        tag = (datetime(2015, int(z["MM"]), int(z["DD"])) - datetime(2015, 1, 1)).days + 1
        sek = ((z["HH"] - 1.5) * 3600.0) % 86400.0          # Mitte der Vorstunde, MEZ → UTC
        k = _klasse(int(z["N"]), sonnenhoehe(breite, laenge, tag, sek) if grenzen else 0.0, grenzen)
        summe_b[k] = summe_b.get(k, 0.0) + z["B"]
        summe_g[k] = summe_g.get(k, 0.0) + g
        stunden[k] = stunden.get(k, 0) + 1
    return {"aufloesung": aufloesung, "sonnenhoehe_grenzen_grad": list(grenzen), "try": Path(try_pfad).name,
            "werte": {k: round(summe_b[k] / summe_g[k], 4) for k in sorted(summe_g)}, "stunden": stunden}


def diffus(sw_global, clt_achtel, sonnenhoehe_grad, tabelle: dict) -> np.ndarray:
    """Diffusstrahlung = sw_global · (1 − Direktanteil der Klasse); fehlt eine Klasse: Meldung."""
    grenzen = tuple(tabelle["sonnenhoehe_grenzen_grad"])
    aus = []
    for g, n, h in zip(np.atleast_1d(sw_global), np.atleast_1d(clt_achtel), np.atleast_1d(sonnenhoehe_grad)):
        if g <= 0:
            aus.append(0.0)
            continue
        k = _klasse(int(round(n)), float(h), grenzen)
        if k not in tabelle["werte"]:
            raise Meldung("msg.forcing.direct_fraction_class_missing",
                          f"Direktanteil: Klasse {k} kommt in {tabelle['try']} nicht vor", klasse=k)
        aus.append(float(g) * (1.0 - tabelle["werte"][k]))
    return np.asarray(aus)


def try_der_zelle(daten, zelle: dict, art: str = "TRY2015", teil: str = "Jahr") -> Path:
    """TRY-Datei derselben Zelle (Kopf Rechts-/Hochwert) unter gemeinsam/klima/try; fehlt sie: Meldung."""
    for p in sorted((Path(daten) / "gemeinsam" / "klima" / "try").glob(f"*/{art}_*_{teil}.dat")):
        kopf = {}
        for zeile in p.read_text(encoding="latin-1").splitlines()[:10]:
            m = re.match(r"\s*(Rechtswert|Hochwert)\s*:\s*([0-9.]+)", zeile)
            if m:
                kopf[m.group(1)] = float(m.group(2))
        if kopf.get("Rechtswert") == zelle["rechtswert"] and kopf.get("Hochwert") == zelle["hochwert"]:
            return p
    raise Meldung("msg.forcing.try_cell_missing",
                  f"{art} {teil} der Zelle {zelle['rechtswert']}/{zelle['hochwert']} fehlt unter gemeinsam/klima/try "
                  "(try_holen.py)", rechtswert=zelle["rechtswert"], hochwert=zelle["hochwert"])


def spiegel_angaben(daten, dateien: list[Path]) -> list[dict]:
    """Dateiname, SHA-256 (aus SHA256SUMS des Spiegels, sonst berechnet) und Abrufdatum (Download-Protokoll)."""
    w = wurzel(daten)
    summen = {}
    if (w / "SHA256SUMS").is_file():
        for z in (w / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            teile = z.split()
            if len(teile) == 2:
                summen[Path(teile[1]).name] = teile[0]
    abruf = {}
    for log in sorted(w.glob("download_*.log")):
        for m in re.finditer(r"--(\d{4}-\d{2}-\d{2}) [\d:]+--\s+(\S+\.nc)\b", log.read_text(encoding="utf-8", errors="replace")):
            abruf[Path(m.group(2)).name] = m.group(1)
    aus = []
    for p in dateien:
        s = summen.get(p.name)
        if s is None:
            h = hashlib.sha256()
            with p.open("rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
            s = h.hexdigest()
        aus.append({"datei": f"{p.parent.name}/{p.name}", "url": URL + f"{p.parent.name}/{p.name}", "sha256": s,
                    "abruf": abruf.get(p.name)})
    return aus


BESCHREIBUNGEN = ("DESCRIPTION_gridsgermany_hourly_hostrada_en.pdf", "BESCHREIBUNG_gridsgermany_hourly_hostrada_de.pdf")


def beschreibungen(daten) -> list[dict]:
    """Datensatzbeschreibungen im Spiegel mit SHA-256 aus SHA256SUMS. Fehlt eine PDF oder ihr Eintrag in SHA256SUMS,
    bricht der Reihenbau ab (Fundstelle der Messhöhen; Projektleiter 22.12.2026, B9)."""
    w = wurzel(daten)
    summen = {}
    if (w / "SHA256SUMS").is_file():
        summen = {Path(z.split()[1]).name: z.split()[0]
                  for z in (w / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if len(z.split()) == 2}
    aus = []
    for n in BESCHREIBUNGEN:
        if not (w / n).is_file() or not summen.get(n):
            raise Meldung("msg.forcing.hostrada_description_missing",
                          f"HOSTRADA-Datensatzbeschreibung {n} fehlt im Spiegel oder in SHA256SUMS", file=n)
        aus.append({"datei": n, "url": URL + n, "sha256": summen[n]})
    return aus


def tagesmittel_tas(daten, zelle: dict, jahr_monate: list[tuple[int, int]]) -> dict:
    """Tagesmittel der Lufttemperatur (MEZ-Stunden 1–24 = UTC 00–23 desselben Datums) je Tag der Monate."""
    aus = {}
    for j, m in jahr_monate:
        von = datetime(j, m, 1)
        bis = datetime(j, m, calendar.monthrange(j, m)[1], 23)
        zeiten, v = zellwerte(daten, "tas", zelle, von, bis)
        for k in range(0, len(v), 24):
            aus[zeiten[k].date()] = float(v[k:k + 24].mean())
    return aus
