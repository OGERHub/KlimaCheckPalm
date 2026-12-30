"""Anfangszustand des Bodens im Fallbau (DECISIONS S0-5, Projektleiter 21./22.12.2026; Bodenquelle 22.12.2026).

Bodentemperatur aus der analytischen Jahreswelle

    T(z, t) = Tm + A·exp(−z/d)·cos(ω(t − t_max) − z/d),   ω = 2π/(365 Tage),   d = √(2κ/ω),   κ = λ/C,

mit Tm, A, t_max aus der ersten Harmonischen (kleinste Quadrate) der Tagesmittel der Lufttemperatur einer
Jahresreihe. Die Bodenoberfläche folgt damit der Jahreswelle der Luft ohne Versatz; das ist eine Vereinfachung. Die
Werte sind Temperaturen in K, keine potentiellen Temperaturen.

Quelle der Jahresreihe im Fall ausdrücklich gewählt (Rezeptfeld boden_quelle, Pflicht außer beim Idealtag; die
Vorauswahl nach Präferenz hostrada, try, messung gibt es nur im Formular): „hostrada“ tas der Zelle des Standorts, „try“ (TRY-Lauf: seine Gesamtreihe, sonst TRY2015
Jahr der Zelle), „messung“ (fehlende Monate aus HOSTRADA derselben Zelle ergänzt). Jahresreihe = 12 Kalendermonate
rückwärts vom Monat des Vorlaufbeginns, dieser eingeschlossen. Fehlt eine Quelle oder ein Monat: Abbruch.

Ohne Jahresreihe (nicht Idealtag), boden_quelle „handwert“: tiefste Temperatur T_tief von Hand mit Begründung,
Oberfläche T_oben = Mittel der ersten 24 Stundenwerte im Anpassungsfenster der Vorlauf-Luft, dazwischen
T(z) = T_tief + (T_oben − T_tief)·exp(−z/d). Vorschläge für T_tief im Formular: Potsdam-Monatsmittel in 2 m
([heissler2021], Tab. B-9) und [glocke2025] Tab. 3. Idealtag: Potsdam-Monatsmittel automatisch für alle Schichten und
den Rand, als „standortfremde Ersatzparametrisierung“.

λ und C nach PALM 25.10.1 (land_surface_model_mod.f90:3788–3797) mit m_sat des Bodentyps (soil_pars :498–505)
und der Bodenfeuchte des Falls; Schichten nach dz_soil_default (:213–216), Schichtmitten und Tiefe des
Randwerts zs(nzt_soil+1) nach :1474–1484.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

# PALM 25.10.1, land_surface_model_mod.f90
DZ_SOIL = (0.01, 0.02, 0.04, 0.06, 0.14, 0.26, 0.54, 1.86)          # dz_soil_default, :213–216
LAMBDA_H_DRY, LAMBDA_H_SM, LAMBDA_H_WATER = 0.19, 3.44, 0.57          # W/(m K), :204–206
RHO_C_SOIL, RHO_C_WATER = 2.19e6, 4.20e6                              # J/(m³ K), :209–210
M_SAT = {1: 0.403, 2: 0.439, 3: 0.430, 4: 0.520, 5: 0.614, 6: 0.766}  # soil_pars(4,:), :498–505

TAGE = 365                                                            # Kalender der Welle (Projektleiter 22.12.)
OMEGA = 2.0 * math.pi / (TAGE * 86400.0)
MEZ = timedelta(hours=1)
KENNZEICHNUNG_ERSATZ = "standortfremde Ersatzparametrisierung"
POTSDAM = Path(__file__).with_name("boden_potsdam_heissler2021.json")
GLOCKE = Path(__file__).with_name("boden_glocke2025.json")
QUELLEN = ("hostrada", "try", "messung", "handwert")
PRAEFERENZ = ("hostrada", "try", "messung")        # Vorauswahl im Formular (Projektleiter 22.12.2026)
TRY_DAT = re.compile(r"TRY(\d{4})_(\w+?)_(Jahr|Somm|Wint)\.dat$")


def schichten(dz=DZ_SOIL) -> tuple[tuple[float, ...], float]:
    """Schichtmitten zs und Tiefe des Randwerts zs(nzt_soil+1) wie PALM (:1474–1484)."""
    zs, unten = [], 0.0
    for d in dz:
        zs.append(round(unten + d / 2, 6))
        unten += d
    return tuple(zs), round(unten + dz[-1] / 2, 6)


SCHICHTMITTEN_M, RANDTIEFE_M = schichten()


def waermeleitung(bodentyp: int, feuchte: float) -> dict:
    """λ, C, κ und Dämpfungstiefe d wie PALM für eine Schicht mit m_sat des Bodentyps und Feuchte m."""
    m_sat = M_SAT[int(bodentyp)]
    c = RHO_C_SOIL * (1.0 - m_sat) + RHO_C_WATER * feuchte
    lambda_sat = LAMBDA_H_SM ** (1.0 - m_sat) * LAMBDA_H_WATER ** feuchte
    ke = 1.0 + math.log10(max(0.1, feuchte / m_sat))
    lam = ke * (lambda_sat - LAMBDA_H_DRY) + LAMBDA_H_DRY
    kappa = lam / c
    return {"m_sat": m_sat, "lambda_w_mk": lam, "c_j_m3k": c, "kappa_m2_s": kappa,
            "daempfungstiefe_m": math.sqrt(2.0 * kappa / OMEGA)}


def erste_harmonische(tagesmittel, tage=None) -> dict:
    """Tm, A und t_max (Tage seit 1. Januar 00:00 MEZ) der ersten Harmonischen (Periode 365 d), kleinste Quadrate.

    tage: Lage jedes Tagesmittels in Tagen seit 1. Januar 00:00 MEZ (Tagesmitte); ohne Angabe 365 Tage n + 0,5.
    Bei 365 lückenlosen Tagen gleich der Fourier-Formel."""
    v = np.asarray(tagesmittel, dtype=float)
    if tage is None:
        if v.shape != (TAGE,):
            raise ValueError(f"Jahresreihe braucht {TAGE} vollständige Tagesmittel, gefunden {v.size}")
        tage = np.arange(TAGE) + 0.5
    n = np.asarray(tage, dtype=float)
    if n.shape != v.shape or v.size < 300 or not np.isfinite(v).all():
        raise ValueError(f"Jahresreihe unvollständig: {v.size} Tagesmittel")
    w = 2.0 * math.pi / TAGE
    x = np.column_stack([np.ones_like(n), np.cos(w * n), np.sin(w * n)])
    (tm, a, b), *_ = np.linalg.lstsq(x, v, rcond=None)
    return {"tm_c": float(tm), "amplitude_k": float(math.hypot(a, b)),
            "t_max_tag": float((math.atan2(b, a) / w) % TAGE)}


def welle_c(z: float, tag: float, tm_c: float, amplitude_k: float, t_max_tag: float, d: float) -> float:
    """T(z, t) in °C; tag und t_max_tag in Tagen seit 1. Januar 00:00 MEZ."""
    phase = 2.0 * math.pi * (tag - t_max_tag) / TAGE
    return tm_c + amplitude_k * math.exp(-z / d) * math.cos(phase - z / d)


def tag_im_jahr(zeit_utc: datetime) -> float:
    """Tage seit 1. Januar 00:00 MEZ des Jahres (Kalender 365 Tage: in Schaltjahren modulo 365)."""
    mez = zeit_utc + MEZ
    return ((mez - datetime(mez.year, 1, 1)).total_seconds() / 86400.0) % TAGE


def tagesmittel_stunden(stunden: list[dict]) -> list[float]:
    """Tagesmittel aus den MEZ-Stunden 1–24 einer Reihe (Protokoll mit modellzeit in MEZ und t_c)."""
    tage: dict = {}
    for s in stunden:
        tag = (datetime.fromisoformat(s["modellzeit"]) - timedelta(hours=1)).date()   # Stunde 24 gehört zum Vortag
        tage.setdefault(tag, []).append(float(s["t_c"]))
    voll = [sum(w) / 24.0 for _, w in sorted(tage.items()) if len(w) == 24]
    if len(voll) != TAGE or len(tage) != TAGE:
        raise ValueError(f"Reihe ist keine Jahresreihe: {len(voll)} volle Tage von {len(tage)}")
    return voll


def tagesmittel_try(pfad) -> list[float]:
    """Tagesmittel aus den Stunden HH 1–24 (MEZ) einer TRY-Datei (…_Jahr.dat)."""
    tage: dict = {}
    for zeile in Path(pfad).read_text(encoding="latin-1").splitlines():
        teile = zeile.split()
        if len(teile) < 6 or not teile[0].isdigit():
            continue
        tage.setdefault((int(teile[2]), int(teile[3])), []).append(float(teile[5]))
    voll = [sum(w) / 24.0 for _, w in sorted(tage.items()) if len(w) == 24]
    if len(voll) != TAGE or len(tage) != TAGE:
        raise ValueError(f"{Path(pfad).name}: {len(voll)} volle Tage von {len(tage)}")
    return voll


def try_kopf(pfad) -> tuple[float, float]:
    """Rechtswert und Hochwert (EPSG:3034, Zellmitte) aus dem Kopf einer TRY-Datei."""
    werte = {}
    for zeile in Path(pfad).read_text(encoding="latin-1").splitlines()[:10]:
        m = re.match(r"\s*(Rechtswert|Hochwert)\s*:\s*([0-9.]+)", zeile)
        if m:
            werte[m.group(1)] = float(m.group(2))
    return werte["Rechtswert"], werte["Hochwert"]


def potsdam_c(monat: int) -> float:
    return float(json.loads(POTSDAM.read_text(encoding="utf-8"))["monatsmittel_c"][str(int(monat))])


def bodentyp(static_pfad) -> tuple[int, dict]:
    """Bodentyp mit dem größten Flächenanteil (Zellen mit gültigem soil_type) im Static-Treiber; bei Gleichstand der
    kleinere Typ. Rückgabe Typ und Zellenzahl je Typ."""
    from netCDF4 import Dataset
    with Dataset(static_pfad) as d:
        werte = np.ma.compressed(d["soil_type"][:])            # Füllwert (ohne Boden) maskiert netCDF4
    typen, anzahl = np.unique(werte.astype(int), return_counts=True)
    if typen.size == 0:
        raise ValueError("Static-Treiber ohne gültigen soil_type")
    zellen = {int(t): int(n) for t, n in zip(typen, anzahl)}
    return min(zellen, key=lambda t: (-zellen[t], t)), zellen


def _try_wurzel(daten: Path) -> Path:
    return Path(daten) / "gemeinsam" / "klima" / "try"


def _kachel_aus_datei(name: str) -> str | None:
    m = TRY_DAT.search(name or "")
    return m.group(2) if m else None


def gesamtreihe_finden(quelle: dict, daten: Path) -> Path | None:
    """Gesamtreihe (Protokoll mit gesamt = true) derselben TRY-Datei (Name und SHA-256) unter gemeinsam/klima/try."""
    kachel = _kachel_aus_datei(quelle.get("datei", ""))
    if not kachel:
        return None
    for p in sorted((_try_wurzel(daten) / kachel / "reihen").glob("*/*_protokoll.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        q = d.get("quelle") or {}
        if d.get("gesamt") and q.get("datei") == quelle.get("datei") and q.get("sha256") == quelle.get("sha256"):
            return p
    return None


def zwoelf_monate(vorlauf_beginn_utc: datetime) -> list[tuple[int, int]]:
    """Jahresreihe = 12 Kalendermonate rückwärts vom Monat des Vorlaufbeginns (MEZ), dieser eingeschlossen."""
    mez = vorlauf_beginn_utc + MEZ
    j, m, aus = mez.year, mez.month, []
    for _ in range(12):
        aus.append((j, m))
        j, m = (j - 1, 12) if m == 1 else (j, m - 1)
    return aus[::-1]


def _tag_position(tag) -> float:
    """Tagesmitte in Tagen seit 1. Januar 00:00 MEZ (Kalender 365 Tage, Schaltjahr modulo 365)."""
    return ((tag - tag.replace(month=1, day=1)).days + 0.5) % TAGE


def _messung_tagesmittel(stunden: list[dict]) -> dict:
    """Tagesmittel einer Messreihe je MEZ-Tag (MEZ-Stunden 1–24 = UTC 00–23 desselben Datums), nur volle Tage:
    jede der 24 UTC-Stunden 0–23 genau einmal mit Wert (Projektleiter 22.12.2026, B3); doppelte Stunden machen den
    Tag unvollständig."""
    tage: dict = {}
    doppelt = set()
    for s in stunden:
        z = datetime.fromisoformat(s["utc"])
        stunde = tage.setdefault(z.date(), {})
        if z.hour in stunde or z.minute or z.second:
            doppelt.add(z.date())
        stunde[z.hour] = s.get("t_c")
    return {t: sum(float(v) for v in w.values()) / 24.0 for t, w in tage.items()
            if t not in doppelt and sorted(w) == list(range(24)) and all(v is not None for v in w.values())}


def volle_reihe(reihe_pfad) -> tuple[Path, dict]:
    """Die für den Boden gelesene Reihe: bei einem Tagesausschnitt im Job (speicher.fall_bauen, Feld
    ausschnitt_quelle) die vollständige Reihe, sonst die Reihe selbst (Projektleiter 22.12.2026, B1)."""
    p = Path(reihe_pfad)
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("ausschnitt_quelle"):
        p = Path(d["ausschnitt_quelle"])
        d = json.loads(p.read_text(encoding="utf-8"))
    return p, d


def _hostrada_tas(daten: Path, monate: list[tuple[int, int]]) -> list[Path]:
    """Pfade der tas-Monatsdateien im Spiegel, ohne Existenzprüfung (die macht der Bau mit Meldung)."""
    from . import hostrada
    return [hostrada.wurzel(daten) / hostrada.VERZEICHNIS["tas"] / hostrada.dateiname("tas", j, m) for j, m in monate]


def _messung_monate(d: dict, vorlauf_beginn_utc: datetime):
    """Messmonate (jeder Tag voll) und HOSTRADA-Ergänzungsmonate der 12 Monate vor dem Vorlaufbeginn."""
    import calendar
    gemessen = _messung_tagesmittel(d["stunden"])
    mon = zwoelf_monate(vorlauf_beginn_utc)
    aus_messung, aus_hostrada = [], []
    for j, m in mon:
        tage = [datetime(j, m, k).date() for k in range(1, calendar.monthrange(j, m)[1] + 1)]
        (aus_messung if all(t in gemessen for t in tage) else aus_hostrada).append((j, m))
    return mon, aus_messung, aus_hostrada, gemessen


def _try_gesamtreihe(reihe_pfad, daten: Path) -> tuple[Path | None, dict, dict]:
    p, d = volle_reihe(reihe_pfad)
    q = d.get("quelle") or {}
    return (p if d.get("gesamt") else gesamtreihe_finden(q, daten)), d, q


def jahresdateien(quelle: str | None, reihe_pfad, daten: Path, zelle: dict | None,
                  vorlauf_beginn_utc: datetime) -> list[Path]:
    """Dateien, aus denen jahresreihe() den Bodenstart liest (HOSTRADA-Monate, TRY-Datei oder -Gesamtreihe,
    vollständige Messreihe), für die Prüfsummen des Fallrezepts (Projektleiter 22.12.2026, B6). Was fehlt oder
    nicht passt, meldet erst der Bau; hier nur die Pfade."""
    from .meldungen import Meldung
    if quelle == "hostrada":
        return _hostrada_tas(daten, zwoelf_monate(vorlauf_beginn_utc)) if zelle else []
    if not reihe_pfad or quelle not in ("try", "messung"):
        return []
    if quelle == "try":
        p, _d, q = _try_gesamtreihe(reihe_pfad, daten)
        if q.get("art") == "TRY":
            return [p] if p else []
        try:
            from . import hostrada
            return [hostrada.try_der_zelle(daten, zelle)] if zelle else []
        except Meldung:
            return []
    p, d = volle_reihe(reihe_pfad)
    if (d.get("quelle") or {}).get("art") in ("TRY", "HOSTRADA") or not d.get("zelle_3034"):
        return [p]
    _mon, _m, aus_hostrada, _g = _messung_monate(d, vorlauf_beginn_utc)
    return [p, *_hostrada_tas(daten, aus_hostrada)]


def jahresreihe_hostrada(daten: Path, zelle: dict, vorlauf_beginn_utc: datetime) -> dict:
    """Bodenquelle „hostrada“: tas der Zelle über die 12 Monate; fehlt ein Monat: Meldung (Abbruch)."""
    from . import hostrada
    mon = zwoelf_monate(vorlauf_beginn_utc)
    tm = hostrada.tagesmittel_tas(daten, zelle, mon)
    tage = sorted(tm)
    dateien = [hostrada.datei(daten, "tas", j, m) for j, m in mon]
    return {"quelle": "hostrada", "zelle_3034": zelle, "monate": [f"{j}-{m:02d}" for j, m in mon],
            "monate_je_quelle": {"hostrada": [f"{j}-{m:02d}" for j, m in mon]},
            "dateien": hostrada.spiegel_angaben(daten, dateien),
            "tage": [_tag_position(t) for t in tage], "tagesmittel": [tm[t] for t in tage]}


def jahresreihe_try(reihe_pfad, daten: Path, zelle: dict | None) -> dict:
    """Bodenquelle „try“: TRY-Lauf (quelle.art TRY) seine Gesamtreihe (auch projektlokal, hinter dem Tagesausschnitt
    des Jobs, volle_reihe); sonst TRY2015 Jahr der Zelle. Das TRY ist ein
    repräsentatives Jahr ohne Kalender; es gilt als ganzes (365 Tage)."""
    p, d, q = _try_gesamtreihe(reihe_pfad, daten) if reihe_pfad else (None, {}, {})
    if q.get("art") == "TRY":
        if p is None:
            from .meldungen import Meldung
            raise Meldung("msg.case_build.soil_try_series_missing",
                          f"Bodenquelle try: keine Gesamtreihe zu {q.get('datei')} unter gemeinsam/klima/try",
                          file=str(q.get("datei")))
        g = d if d.get("gesamt") else json.loads(p.read_text(encoding="utf-8"))
        tm = tagesmittel_stunden(g["stunden"])
        return {"quelle": "try", "art": "try_gesamtreihe_des_laufs", "datei": str(p), "try_datei": q.get("datei"),
                "kachel": _kachel_aus_datei(q.get("datei")), "tage": [n + 0.5 for n in range(TAGE)], "tagesmittel": tm}
    from . import hostrada
    if zelle is None:
        from .meldungen import Meldung
        raise Meldung("msg.case_build.soil_cell_missing", "Bodenquelle try: Zelle des Standorts unbekannt")
    dat = hostrada.try_der_zelle(daten, zelle)
    return {"quelle": "try", "art": "try2015_jahr_der_zelle", "datei": str(dat), "try_datei": dat.name,
            "kachel": _kachel_aus_datei(dat.name), "zelle_3034": zelle,
            "tage": [n + 0.5 for n in range(TAGE)], "tagesmittel": tagesmittel_try(dat)}


def jahresreihe_messung(reihe_pfad, daten: Path, vorlauf_beginn_utc: datetime) -> dict:
    """Bodenquelle „messung“ (nur eigene Messreihen): Monate, die die vollständige Messreihe ganz abdeckt (jeder Tag
    mit jeder UTC-Stunde 0–23 genau einmal), aus der Messung; die übrigen der 12 Monate aus HOSTRADA derselben Zelle
    (Zelle der Messreihe), als ergänzt gekennzeichnet. Im Webablauf liest sie hinter dem Tagesausschnitt des Jobs die
    vollständige Reihe (volle_reihe)."""
    from . import hostrada
    from .meldungen import Meldung
    pfad, d = volle_reihe(reihe_pfad)
    art = (d.get("quelle") or {}).get("art")
    if art in ("TRY", "HOSTRADA"):                 # nur eigene Messreihen (Projektleiter 22.12.2026, B2)
        raise Meldung("msg.case_build.soil_measurement_own_series_only",
                      f"Bodenquelle messung nur mit eigener Messreihe, nicht mit einer {art}-Reihe; "
                      "Bodenquelle hostrada oder try wählen", art=art)
    zelle = d.get("zelle_3034")
    if not zelle:
        raise Meldung("msg.forcing.series_location_required",
                      "Messreihe ohne Standort und Stationslage (Zelle): erst zuordnen (reihe_bauen.py zuordnen)",
                      series=Path(reihe_pfad).stem.removesuffix("_protokoll"))
    mon, aus_messung, aus_hostrada, gemessen = _messung_monate(d, vorlauf_beginn_utc)
    tm = {t: v for t, v in gemessen.items() if (t.year, t.month) in aus_messung}
    dateien = []
    if aus_hostrada:
        tm.update(hostrada.tagesmittel_tas(daten, zelle, aus_hostrada))
        dateien = hostrada.spiegel_angaben(daten, [hostrada.datei(daten, "tas", j, m) for j, m in aus_hostrada])
    tage = sorted(tm)
    return {"quelle": "messung", "datei": str(pfad), "zelle_3034": zelle,
            "monate": [f"{j}-{m:02d}" for j, m in mon],
            "monate_je_quelle": {"messung": [f"{j}-{m:02d}" for j, m in aus_messung],
                                 "hostrada": [f"{j}-{m:02d}" for j, m in aus_hostrada]},
            "ergaenzt_aus_hostrada": bool(aus_hostrada), "dateien": dateien,
            "tage": [_tag_position(t) for t in tage], "tagesmittel": [tm[t] for t in tage]}


def jahresreihe(quelle: str, reihe_pfad, daten: Path, zelle: dict | None, vorlauf_beginn_utc: datetime) -> dict:
    """Jahresreihe der im Fall gewählten Bodenquelle (Projektleiter 22.12.2026, Festlegung 7)."""
    if quelle == "hostrada":
        if zelle is None:
            from .meldungen import Meldung
            raise Meldung("msg.case_build.soil_cell_missing", "Bodenquelle hostrada: Zelle des Standorts unbekannt")
        return jahresreihe_hostrada(daten, zelle, vorlauf_beginn_utc)
    if quelle == "try":
        return jahresreihe_try(reihe_pfad, daten, zelle)
    if quelle == "messung":
        if not reihe_pfad:
            from .meldungen import Meldung
            raise Meldung("msg.case_build.soil_measurement_requires_series", "Bodenquelle messung braucht eine Messreihe")
        return jahresreihe_messung(reihe_pfad, daten, vorlauf_beginn_utc)
    raise ValueError(f"Bodenquelle {quelle!r}: erlaubt {QUELLEN}")


def vorschlaege(monat: int) -> dict:
    """Vorschläge für den Pflicht-Handwert der tiefsten Temperatur (Formular): Potsdam-Monatsmittel 2 m
    (heissler2021, Tab. B-9) des Monats und glocke2025 Tab. 3 (2 m, Sommer/Winter je Oberfläche)."""
    p = json.loads(POTSDAM.read_text(encoding="utf-8"))
    g = json.loads(GLOCKE.read_text(encoding="utf-8"))
    return {"monat": int(monat),
            "potsdam": {"wert_c": float(p["monatsmittel_c"][str(int(monat))]), "quelle": "heissler2021, Tab. B-9, S. 193",
                        "kennzeichnung": KENNZEICHNUNG_ERSATZ},
            "glocke2025": {"werte_c": g["werte_c"], "quelle": f"glocke2025, {g['fundstelle']}", "tiefe_m": g["tiefe_m"]}}


def anfangszustand(vorlauf_beginn_utc: datetime, bodentyp_zellen: tuple[int, dict], feuchte: list[float],
                   reihe: dict | None, mit_rand: bool, handwert: dict | None = None) -> dict:
    """Schichtwerte (K, auf SCHICHTMITTEN_M) und Randwert für den Fall samt Fallangaben.

    reihe: Ergebnis von jahresreihe() (Welle); handwert: {"t_tief_c", "t_oben_c", "t_oben_herkunft", "begruendung"}
    (Exponentialprofil); beides None = Idealtag (Potsdam). mit_rand: Randwert bei RANDTIEFE_M (Oberflächenmodus,
    RANS); in der LES setzt PALM den Rand gleich der untersten Schicht (land_surface_model_mod.f90:3589).
    """
    typ, zellen = bodentyp_zellen
    # B10 (creu 28.12.2026): PALM begrenzt die Startfeuchte auf die Sättigung (land_surface_model_mod.f90 3620,
    # LSM0045); ebenso hier für die Wärmeleitung. Eingabe bleibt erlaubt, beide Werte stehen im Fall.
    m_sat = M_SAT.get(int(typ))
    gerechnet = [min(float(x), m_sat) if m_sat is not None else float(x) for x in feuchte]
    m = float(np.mean(gerechnet))
    tag = tag_im_jahr(vorlauf_beginn_utc)
    aus = {"vorlauf_beginn_utc": vorlauf_beginn_utc.isoformat(), "tag_im_jahr": round(tag, 4),
           "bodentyp": typ, "bodentyp_zellen": zellen, "feuchte_m3m3": [float(x) for x in feuchte],
           "feuchte_gerechnet_m3m3": gerechnet, "feuchte_saettigung_m3m3": m_sat,
           "feuchte_begrenzt": gerechnet != [float(x) for x in feuchte],
           "tiefen_m": list(SCHICHTMITTEN_M)}
    if reihe is not None:
        w = waermeleitung(typ, m)
        h = erste_harmonische(reihe["tagesmittel"], reihe.get("tage"))
        d = w["daempfungstiefe_m"]
        werte = [welle_c(z, tag, h["tm_c"], h["amplitude_k"], h["t_max_tag"], d) for z in SCHICHTMITTEN_M]
        rand = welle_c(RANDTIEFE_M, tag, h["tm_c"], h["amplitude_k"], h["t_max_tag"], d)
        aus.update(verfahren="jahreswelle", bodenquelle=reihe["quelle"],
                   reihe={k: v for k, v in reihe.items() if k not in ("tagesmittel", "tage")},
                   tage_in_reihe=len(reihe["tagesmittel"]),
                   feuchte_fuer_kappa_m3m3=m, **{k: v for k, v in w.items()}, **h,
                   phase_rad=2.0 * math.pi * (tag - h["t_max_tag"]) / TAGE,
                   vereinfachung="Bodenoberfläche = Jahreswelle der Lufttemperatur ohne Versatz; eine Welle für alle "
                                 "Schichten, auch unter Belagsflächen")
    elif handwert is not None:
        w = waermeleitung(typ, m)
        d = w["daempfungstiefe_m"]
        tt, to = float(handwert["t_tief_c"]), float(handwert["t_oben_c"])
        profil = lambda z: tt + (to - tt) * math.exp(-z / d)            # noqa: E731
        werte, rand = [profil(z) for z in SCHICHTMITTEN_M], profil(RANDTIEFE_M)
        aus.update(verfahren="handwert", bodenquelle="handwert", t_tief_c=tt, t_oben_c=round(to, 3),
                   t_oben_herkunft=handwert.get("t_oben_herkunft"), begruendung=handwert["begruendung"],
                   formel="T(z) = T_tief + (T_oben − T_tief)·exp(−z/d)", feuchte_fuer_kappa_m3m3=m,
                   **{k: v for k, v in w.items()})
    else:
        monat = (vorlauf_beginn_utc + MEZ).month
        wert = potsdam_c(monat)
        werte, rand = [wert] * len(SCHICHTMITTEN_M), wert
        aus.update(verfahren="potsdam_monat", bodenquelle="idealtag", monat=monat, kennzeichnung=KENNZEICHNUNG_ERSATZ,
                   quelle="heissler2021, Tab. B-9, S. 193 (Potsdam, 2 m)", grund="idealtag")
    aus["schichten_k"] = [round(v + 273.15, 2) for v in werte]
    if mit_rand:
        aus.update(rand_tiefe_m=RANDTIEFE_M, rand_k=round(rand + 273.15, 2),
                   uebergabe="namelist soil_temperature, deep_soil_temperature")
    else:
        aus.update(rand_tiefe_m=None, rand_k=aus["schichten_k"][-1],
                   uebergabe="palm_meteo init_soil_t auf palm_parameter.BODENTIEFEN_M; Rand = unterste Schicht "
                             "(land_surface_model_mod.f90:3589)")
    return aus
