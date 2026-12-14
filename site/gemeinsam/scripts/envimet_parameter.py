"""ENVI-met-Kennungen über eine Parameterliste in PALM-Größen übersetzen.

Die Werte kommen ausschließlich aus der Parameterliste des Nutzers, niemals aus
einer ENVI-met-Datenbank. Schlüssel ist immer (Klasse, Kennung), weil
ENVI-met-Kennungen nur innerhalb ihrer Klasse eindeutig sind.

Die Übersetzungsregeln hängen nur von der Klasse ab, nicht von einzelnen
Kennungen. Jedes ENVI-met-Modell mit Kennungen, die in der Liste stehen, wird
deshalb gleich behandelt. Fehlt etwas, wird es als Lücke gemeldet und nicht
geschätzt.

Listenformat (Blatt „Parameterwerte“ einer .xlsx oder eine .csv/.tsv mit
denselben Spalten): Typ, Kennung, Beschreibung, Parameter, Wert, Einheit,
Original-Quelle, Datenstatus. Ein optionales Blatt „Übersicht“ mit den
Spalten Typ, Kennung, „Status je Item“ und „Offener Punkt / Warnung“ liefert
den Prüfstatus je Kennung; in einer CSV dürfen diese beiden Spalten direkt
in den Zeilen stehen.

PALM-Zielgrößen und Indizes nach PALM 25.10 (land_surface_model_mod,
radiation_model_mod, urban_surface_mod).
"""
from __future__ import annotations

import csv
import os
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

SPALTEN = ("Typ", "Kennung", "Beschreibung", "Parameter", "Wert", "Einheit", "Original-Quelle", "Datenstatus")

# Erwartete Einheiten, so wie sie in der Liste stehen. Abweichung = Lücke,
# damit z. B. eine Wärmekapazität in J statt MJ nicht still falsch wird.
EINHEIT = {
    ("SOIL", "versiegelung"): "0 Boden / 1 versiegelt / 2 Wasser",
    ("SOIL", "nfc"): "m³/m³", ("SOIL", "nwilt"): "m³/m³", ("SOIL", "ns"): "m³/m³",
    ("SOIL", "volumenw"): "10⁶ J/(m³·K)", ("SOIL", "waerme_lf"): "W/(m·K)",
    ("SOIL", "VG_theta_r"): "m³/m³", ("SOIL", "VG_theta_s"): "m³/m³",
    ("SOIL", "VG_alpha"): "m⁻¹", ("SOIL", "VG_n"): "–", ("SOIL", "VG_Ks"): "m/s", ("SOIL", "VG_l"): "–",
    ("PROFILE", "Albedo"): "0–1", ("PROFILE", "Emissivität"): "0–1", ("PROFILE", "z0_Length"): "m",
    ("PROFILE", "soilprofil"): "Bodenmaterial-IDs",
    ("WALL", "Materials"): "Material-IDs", ("WALL", "ThicknessLayers"): "m pro Schicht",
    ("WALL", "RoughnessLength"): "m", ("WALL", "Fensteranteil"): "0–1", ("WALL", "Fenster_WALL"): "WALL-ID",
    ("MATERIAL", "ThermalConductivity"): "W/(m·K)", ("MATERIAL", "Density"): "kg/m³",
    ("MATERIAL", "SpecificHeat"): "J/(kg·K)", ("MATERIAL", "Reflection"): "0–1",
    ("MATERIAL", "Emissivity"): "0–1", ("MATERIAL", "Transmission"): "0–1",
    ("PLANT3D", "Height"): "m", ("PLANT3D", "Width"): "m", ("PLANT", "Height"): "m",
    ("PLANT", "PALM_vegetation_type"): "–", ("PLANT", "LAI"): "m²/m²", ("PLANT", "Hoehe_PALM"): "m",
}

FLAECHE = {0: "vegetation", 1: "pavement", 2: "water"}      # SOIL versiegelung -> PALM-Flächenart
# PALM-Ziel der Oberflächenwerte je Flächenart: (Feld, Index)
ZIEL = {
    "vegetation": {"z0": ("vegetation_pars", 4), "emissivity": ("vegetation_pars", 11)},
    "pavement": {"z0": ("pavement_pars", 0), "emissivity": ("pavement_pars", 3)},
    "water": {"z0": ("water_pars", 1), "emissivity": ("water_pars", 6)},
}
# Untergrenzen der 19 ENVI-met-Bodenschichten [m], fest im ENVI-met-Bodenmodell
# (ENVI-met 5.9, Profileditor; Bildschirmfoto des Nutzers vom 12.11.2026).
ENVIMET_BODEN_UNTEN = (0.01, 0.02, 0.03, 0.04, 0.06, 0.08, 0.10, 0.20, 0.30, 0.40, 0.50,
                       1.00, 1.50, 2.00, 2.50, 3.00, 3.50, 4.00, 4.50)
# PALM-Bodenschichtdicken [m], dz_soil_default in land_surface_model_mod (PALM 25.10).
# Andere dz_soil sind mit Belagsflächen aus dem Treiber nicht erlaubt (LSM0029).
PALM_DZ_SOIL = (0.01, 0.02, 0.04, 0.06, 0.14, 0.26, 0.54, 1.86)
VG_NAMEN = ("alpha_vangenuchten", "n_vangenuchten", "hydraulic_conductivity", "saturation_moisture",
            "residual_moisture", "field_capacity", "wilting_point")
ALBEDO = ("albedo_pars", 0)                                   # Breitband-Albedo

# Rauigkeit der PALM-Gebäudeflächen: immer PALMs eigener Wert, nicht die ENVI-met-RoughnessLength.
# building_pars Parameter 18/36 (z0 über bzw. im Erdgeschoss) ist in allen sieben building_type 0,001 m
# (urban_surface_mod.f90, usm_define_pars, PALM 25.10.1). An senkrechten Wänden geht z0 linear als relative
# Rauigkeit rw = z0 / roughness_concrete (0,001 m) in den Wärmeübergang nach TUF3D ein,
# httc = rw·(11,8 + 4,2·Ueff) − 4 (usm_surface_energy_balance). 0,02 m hieße dort etwa 20-fachen
# konvektiven Übergang; die ENVI-met-Zahl ist für diese Formulierung nicht kalibriert.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core import materialbestand  # noqa: E402
PALM_GEBAEUDE_Z0 = materialbestand.quellwert("palm:gebaeudetyp:1", "building_pars[18]")   # Materialdatenbank
PALM_GEBAEUDE_Z0_HERKUNFT = ("PALM 25.10.1 urban_surface_mod building_pars z0 (alle building_type) "
                             "[palm_source25101]; ENVI-met-RoughnessLength nicht übernommen")
KLASSEN_MIT_REGEL = ("PROFILE", "WALL", "PLANT3D", "PLANT", "GREENING")

# Säulenpflanzen (PLANT): LAI nach Pocock, Evans & Memmott (2010), Tab. 3 (Sommermonate 2007/08).
#   Gras, halbnatürlich: LAI = a + b*log10(h); Hecken: LAI = a + b*s, s = Höhe + halbe Breite [m]
#   (LAI bezogen auf die senkrechte Projektion der Hecke, um 10 % Holzanteil reduziert).
# Vorzeichen geprüft an Tab. 1: alte Hecken s = 4,1 + 3,6/2 -> 6,85 (Tab. 1: 6,8),
# neue Hecken s = 1,9 + 1,3/2 -> 5,96 (Tab. 1: 5,9).
POCOCK = {
    "gras": {"a": 7.06, "b": 4.05, "groesse": "log10_h", "bereich": (0.05, 1.45)},
    "halbnatuerlich": {"a": 4.31, "b": 3.33, "groesse": "log10_h", "bereich": (0.05, 1.70)},
    "hecke_alt": {"a": 10.27, "b": -0.58, "groesse": "s", "bereich": (1.5, 5.5)},     # alt und jährlich geschnitten
    "hecke_neu": {"a": 2.54, "b": 1.34, "groesse": "s", "bereich": (1.0, 3.0)},       # 2–20 Jahre
}
# Pflanzengeometrie (Höhe, Kronenbreite) ist Modellwahl: im ENVI-met-Modell vom Projektleiter angepasst
# (Angabe 12.11.2026), auch wo die Liste einen Datenbankeintrag als Herkunft nennt.
GEOMETRIE = "Geometrie des Modells (vom Projektleiter angepasst);"
FLAECHIG = ("gras", "halbnatuerlich")              # PALM-Oberflächenvegetation (vegetation_pars[1] = LAI)
HECKEN = ("hecke_alt", "hecke_neu")                # aufgelöste LAD-Säule, LAD = LAI/h (konstant: Annahme)
# Gehölzbestand (z. B. Ufergehölz aus ENVI-met-Baumsäulen): palm_csd-Vegetationsfläche
# (vegetation_height, lai, vegetation_type); LAI und PALM-Vegetationstyp frei in der Zuordnungsliste,
# Höhe aus der Pflanzenliste oder Hoehe_PALM. Das senkrechte LAD-Profil setzt palm_csd
# (Markkanen et al. 2003, lad_alpha/lad_beta der palm_csd-Einstellungen, für alle Flächen gleich).
GEHOELZ = "gehoelz"
PLANT_KLASSEN = "gras, halbnatuerlich, hecke_alt, hecke_neu, gehoelz"


def pocock_lai(klasse: str, hoehe: float, breite: float | None = None) -> tuple[float, bool]:
    """LAI nach Pocock et al. (2010) und ob die Größe im Messbereich lag.

    Außerhalb des Messbereichs gilt der Wert am Bereichsrand (keine Extrapolation); der Aufrufer meldet es.
    """
    import math
    p = POCOCK[klasse]
    g = hoehe if p["groesse"] == "log10_h" else hoehe + breite / 2
    im_bereich = p["bereich"][0] <= g <= p["bereich"][1]
    g = min(max(g, p["bereich"][0]), p["bereich"][1])          # nicht extrapolieren: Rand des Messbereichs
    x = math.log10(g) if p["groesse"] == "log10_h" else g
    return p["a"] + p["b"] * x, im_bereich
# Kronenform der ENVI-met-Legacy-Bäume ohne Art aus dem Namen; Formnummern wie palm_csd vegetation.Tree.shape.
FORM_AUS_NAME = {"conic": 3, "spherical": 1, "cylindric": 2}
# ENVI-met schreibt für Zellen ohne eigenes Profil die Kennung 000000; sie steht für das
# Standard-Bodenprofil „Loamy Soil“ (Angabe des Projektleiters, 12.11.2026). In der Liste ist
# das PROFILE/0200LO; über envimet_import.py --standardprofil änderbar.
PLATZHALTER_PROFIL = "000000"
STANDARDPROFIL = "0200LO"


def platzhalter_aufloesen(kennungen: dict[tuple[str, str], int],
                          standardprofil: str = STANDARDPROFIL) -> dict[tuple[str, str], int]:
    """PROFILE/000000 auf das Standardprofil umlegen (Zellzahlen addieren)."""
    k = dict(kennungen)
    n = k.pop(("PROFILE", PLATZHALTER_PROFIL), 0)
    if n:
        k[("PROFILE", standardprofil)] = k.get(("PROFILE", standardprofil), 0) + n
    return k                       # SOIL/MATERIAL nur indirekt


KORREKTUR = "korrektur"                     # Datenstatus, der frühere Werte ausdrücklich ersetzt


@dataclass
class Wert:
    wert: object
    einheit: str
    quelle: str
    status: str


@dataclass
class Eintrag:
    name: str = ""
    werte: dict[str, Wert] = field(default_factory=dict)
    pruefstatus: str = ""
    warnung: str = ""
    varianten: int = 1                       # >1: Kennung in der Quelle mehrdeutig (z. B. PLANT3D/0000PA)
    korrekturen: list = field(default_factory=list)   # durch eine Korrekturliste ersetzte Werte


Liste = dict[tuple[str, str], Eintrag]


def _zeilen_xlsx(pfad: Path):
    try:
        import openpyxl
    except ModuleNotFoundError:
        raise SystemExit(f"{pfad.name}: zum Lesen von .xlsx fehlt openpyxl. KlimaCheck-venv nutzen "
                         "(.venv/bin/python, bash scripts/venv_anlegen.sh) oder die Liste als .csv exportieren.")
    wb = openpyxl.load_workbook(pfad, read_only=True, data_only=True)

    def blatt(name):
        z = list(wb[name].iter_rows(values_only=True))
        kopf = [str(k).strip() if k is not None else "" for k in z[0]]
        return [dict(zip(kopf, r)) for r in z[1:] if any(c is not None for c in r)]

    if "Parameterwerte" in wb.sheetnames:                     # Materialliste
        return blatt("Parameterwerte"), (blatt("Übersicht") if "Übersicht" in wb.sheetnames else [])
    if "Detailparameter" in wb.sheetnames:                    # Pflanzenliste (Klasse, ID, Variante, …)
        werte = [{"Typ": z.get("Klasse"), "Kennung": z.get("ID"), "Variante": z.get("Variante"),
                  "Beschreibung": z.get("Bezeichnung"), "Parameter": z.get("Original-Feldname"),
                  "Wert": z.get("Originalwert"), "Einheit": z.get("Einheit"),
                  "Original-Quelle": z.get("Herkunft"), "Datenstatus": z.get("Literaturstatus")}
                 for z in blatt("Detailparameter")]
        status = [{"Typ": z.get("Kategorie"), "Kennung": z.get("ID"), "Status je Item": z.get("DB-Abschluss"),
                   "Offener Punkt / Warnung": z.get("Prüfhinweis")}
                  for z in (blatt("Status je Item") if "Status je Item" in wb.sheetnames else [])]
        return werte, status
    raise ValueError(f"{pfad.name}: weder Blatt „Parameterwerte“ noch „Detailparameter“")


def _zeilen_csv(pfad: Path):
    with pfad.open(encoding="utf-8-sig", newline="") as f:
        z = list(csv.DictReader(f, delimiter="\t" if pfad.suffix == ".tsv" else ","))
    return z, z


def lies_liste(pfad: str | Path) -> Liste:
    pfad = Path(pfad)
    werte, uebersicht = _zeilen_xlsx(pfad) if pfad.suffix == ".xlsx" else _zeilen_csv(pfad)
    if werte and not set(SPALTEN) <= set(werte[0]):
        raise ValueError(f"{pfad.name}: Spalten fehlen: {sorted(set(SPALTEN) - set(werte[0]))}")
    liste: Liste = {}
    for z in werte:
        typ, kennung, par = (str(z["Typ"] or "").strip(), str(z["Kennung"] or "").strip(),
                             str(z["Parameter"] or "").strip())
        if not (typ and kennung and par):
            continue
        e = liste.setdefault((typ, kennung), Eintrag())
        variante = int(z.get("Variante") or 1)
        if variante > 1:                                   # nur Variante 1 lesen, Mehrdeutigkeit merken
            e.varianten = max(e.varianten, variante)
            continue
        e.name = e.name or str(z["Beschreibung"] or "")
        if par in e.werte:
            raise ValueError(f"{typ}/{kennung}: Parameter {par} doppelt")
        e.werte[par] = Wert(z["Wert"], str(z["Einheit"] or ""), str(z["Original-Quelle"] or ""),
                            str(z["Datenstatus"] or ""))
    for z in uebersicht:
        k = (str(z.get("Typ") or "").strip(), str(z.get("Kennung") or "").strip())
        if k in liste:
            liste[k].pruefstatus = liste[k].pruefstatus or str(z.get("Status je Item") or "").strip()
            liste[k].warnung = liste[k].warnung or str(z.get("Offener Punkt / Warnung") or "").strip()
    return liste


def lies_listen(pfade) -> Liste:
    """Mehrere Listen zusammenführen (z. B. Materialliste + Ergänzungen).

    Ein Parameter darf in mehreren Listen stehen, aber nur mit gleichem Wert und gleicher Einheit;
    sonst bricht das Lesen ab, damit keine Liste eine andere still überschreibt. Ausnahme: Zeilen mit
    Datenstatus „Korrektur“ ersetzen den Wert ausdrücklich; der Bericht nennt jede Ersetzung.
    """
    gesamt: Liste = {}
    for pfad in pfade:
        for k, e in lies_liste(pfad).items():
            g = gesamt.setdefault(k, Eintrag(name=e.name))
            for par, w in e.werte.items():
                alt = g.werte.get(par)
                if KORREKTUR in w.status.lower():      # ausdrückliche Korrektur: ersetzt, wird berichtet
                    if alt is not None:
                        g.korrekturen.append(f"{par}: {alt.wert} {alt.einheit} -> {w.wert} {w.einheit} ({w.quelle})")
                    g.werte[par] = w
                    continue
                if alt is not None and KORREKTUR in alt.status.lower():
                    continue                           # Korrektur aus früherer Liste bleibt
                if alt is not None and (str(alt.wert) != str(w.wert) or alt.einheit != w.einheit):
                    raise ValueError(f"{k[0]}/{k[1]}: {par} widersprüchlich ({alt.wert} {alt.einheit} "
                                     f"gegen {w.wert} {w.einheit} in {Path(pfad).name}); "
                                     f"gewollte Änderung mit Datenstatus „Korrektur“ eintragen")
                g.werte.setdefault(par, w)
            g.name = g.name or e.name
            g.pruefstatus = g.pruefstatus or e.pruefstatus
            g.warnung = g.warnung or e.warnung
            g.varianten = max(g.varianten, e.varianten)
    return gesamt


@dataclass
class Ergebnis:
    saetze: dict[str, dict] = field(default_factory=dict)    # "KLASSE/Kennung" -> PALM-Satz
    luecken: list[str] = field(default_factory=list)
    warnungen: list[str] = field(default_factory=list)
    korrekturen: list[str] = field(default_factory=list)      # verwendete Korrekturen


def _nutzt(satz: dict, k: tuple[str, str]) -> bool:
    """Verwendet der Satz die Kennung k als Baustein (SOIL-Schicht, MATERIAL-Schicht)?"""
    typ, kennung = k
    if typ == "SOIL":
        return any(b.get("soil") == kennung for b in satz.get("bodenschichten", []))
    if typ == "MATERIAL":
        return any(x.get("material") == kennung for x in satz.get("schichten_envimet", []))
    return False


class _Leser:
    """Werte einer Kennung holen; jede fehlende Angabe wird als Lücke vermerkt."""

    def __init__(self, liste: Liste, erg: Ergebnis):
        self.liste, self.erg = liste, erg
        self.offen: dict[str, list[str]] = {}       # Lücke -> wer sie braucht
        self.zaehler = 0                            # Lückenmeldungen insgesamt (auch doppelte)

    def luecke(self, text: str, wer: str = ""):
        self.zaehler += 1
        w = self.offen.setdefault(text, [])
        if wer and wer not in w:
            w.append(wer)

    def eintrag(self, typ, kennung, wer):
        e = self.liste.get((typ, kennung))
        if e is None:
            self.luecke(f"{typ}/{kennung}: nicht in der Parameterliste", wer)
        return e

    def zahl(self, typ, kennung, par, wer):
        e = self.liste.get((typ, kennung))
        w = None if e is None else e.werte.get(par)
        if w is None or w.wert in (None, ""):
            self.luecke(f"{typ}/{kennung}: Parameter {par} fehlt", wer)
            return None
        soll = EINHEIT.get((typ, par))
        if soll is not None and w.einheit != soll:
            self.luecke(f"{typ}/{kennung}: {par} in „{w.einheit}“, erwartet „{soll}“", wer)
            return None
        try:
            return float(w.wert)
        except (TypeError, ValueError):
            self.luecke(f"{typ}/{kennung}: {par}={w.wert!r} ist keine Zahl", wer)
            return None

    def fehlende(self, typ, kennung, pars, wer) -> bool:
        """Mehrere Pflichtparameter auf einmal prüfen; True, wenn alle da sind."""
        e = self.liste.get((typ, kennung))
        weg = [p for p in pars if e is None or p not in e.werte or e.werte[p].wert in (None, "")]
        if weg:
            self.luecke(f"{typ}/{kennung}: {', '.join(weg)} fehlen", wer)
        return not weg

    def kennliste(self, typ, kennung, par, wer):
        e = self.liste.get((typ, kennung))
        w = None if e is None else e.werte.get(par)
        if w is None or not str(w.wert or "").strip():
            self.luecke(f"{typ}/{kennung}: Parameter {par} fehlt", wer)
            return None
        return [s.strip() for s in str(w.wert).split(",")]

    def herkunft(self, typ, kennung, par):
        w = self.liste[(typ, kennung)].werte[par]
        return f"{typ}/{kennung}:{par} [{w.quelle}; {w.status}]"


def _boden(l: _Leser, kennung: str, wer: str) -> dict | None:
    """Eine ENVI-met-Bodenschicht (SOIL) als PALM-Bodengrößen."""
    if l.eintrag("SOIL", kennung, wer) is None:
        return None
    art = l.zahl("SOIL", kennung, "versiegelung", wer)
    if art is None:
        return None
    if int(art) not in FLAECHE:
        l.luecke(f"SOIL/{kennung}: versiegelung={art} unbekannt")
        return None
    s = {"soil": kennung, "art": FLAECHE[int(art)]}
    if s["art"] == "pavement":                      # pavement_subsurface_pars: 0 lambda_h, 1 rho_c
        lam, cv = (l.zahl("SOIL", kennung, p, wer) for p in ("waerme_lf", "volumenw"))
        if lam is not None and cv is not None:
            s["lambda_h"], s["rho_c"] = lam, cv * 1e6
    elif s["art"] == "vegetation":                  # soil_pars (van Genuchten)
        pars = ("VG_alpha", "VG_n", "VG_Ks", "VG_theta_s", "VG_theta_r")
        if not l.fehlende("SOIL", kennung, pars, wer):
            return s
        vg = {p: l.zahl("SOIL", kennung, p, wer) for p in pars}
        fw = {p: l.zahl("SOIL", kennung, p, wer) for p in ("nfc", "nwilt")}
        if None not in vg.values() and None not in fw.values():
            s.update(alpha_vangenuchten=vg["VG_alpha"], n_vangenuchten=vg["VG_n"],
                     hydraulic_conductivity=vg["VG_Ks"], saturation_moisture=vg["VG_theta_s"],
                     residual_moisture=vg["VG_theta_r"], field_capacity=fw["nfc"], wilting_point=fw["nwilt"])
            e = l.liste[("SOIL", kennung)]
            if "VG_l" in e.werte:                    # optional; sonst PALM-Vorgabe der Bodenart
                s["l_vangenuchten"] = l.zahl("SOIL", kennung, "VG_l", wer)
    return s


def _palm_schichten(l: _Leser, kennung: str, boden: list[dict], wer: str) -> list[dict] | None:
    """19 ENVI-met-Schichten auf die 8 PALM-Bodenschichten legen (Überlappung nach Dicke).

    Belag (pavement_subsurface_pars): λ als Reihenschaltung (dickengewichtet harmonisch),
    ρc dickengewichtet arithmetisch. Boden (soil_pars): die dickste natürliche ENVI-met-Schicht
    im PALM-Intervall. Eine PALM-Schicht gilt als Belag, wenn mehr als die Hälfte versiegelt ist;
    PALM verlangt den Belag zusammenhängend von oben.
    """
    if len(boden) != len(ENVIMET_BODEN_UNTEN):
        l.luecke(f"PROFILE/{kennung}: {len(boden)} Bodenschichten, ENVI-met hat {len(ENVIMET_BODEN_UNTEN)}", wer)
        return None
    if any(b["art"] == "water" for b in boden):
        l.luecke(f"PROFILE/{kennung}: Wasserschicht unter Land", wer)
        return None
    oben_e = (0.0,) + ENVIMET_BODEN_UNTEN[:-1]
    aus, oben, belag_zuende = [], 0.0, False
    for dz in PALM_DZ_SOIL:
        unten = oben + dz
        teile = [(min(unten, u) - max(oben, o), b) for o, u, b in zip(oben_e, ENVIMET_BODEN_UNTEN, boden)
                 if min(unten, u) > max(oben, o)]
        dicke = sum(d for d, _ in teile)
        versiegelt = [(d, b) for d, b in teile if b["art"] == "pavement"]
        anteil = sum(d for d, _ in versiegelt) / dicke
        s = {"oben": round(oben, 4), "unten": round(unten, 4),
             "envimet": sorted({b["soil"] for _, b in teile}), "anteil_belag": round(anteil, 3)}
        if anteil > 0.5:
            if belag_zuende:
                l.luecke(f"PROFILE/{kennung}: versiegelte Schicht unter Boden ({oben:.2f}–{unten:.2f} m); "
                         "PALM kennt Belag nur zusammenhängend von oben", wer)
                return None
            if not all("lambda_h" in b for _, b in versiegelt):
                return None                                  # Lücke bereits gemeldet
            d = sum(x for x, _ in versiegelt)
            s.update(art="pavement", lambda_h=d / sum(x / b["lambda_h"] for x, b in versiegelt),
                     rho_c=sum(x * b["rho_c"] for x, b in versiegelt) / d)
        else:
            belag_zuende = True
            natur = max(((d, b) for d, b in teile if b["art"] == "vegetation"), key=lambda t: t[0])[1]
            if not all(k in natur for k in VG_NAMEN):
                return None                                  # Lücke bereits gemeldet
            s.update(art="soil", soil=natur["soil"], **{k: natur[k] for k in VG_NAMEN})
            if "l_vangenuchten" in natur:
                s["l_vangenuchten"] = natur["l_vangenuchten"]
        if 0 < anteil < 1:
            l.erg.warnungen.append(f"PROFILE/{kennung}: PALM-Schicht {oben:.2f}–{unten:.2f} m gemischt "
                                   f"({anteil:.0%} versiegelt) → {s['art']}")
        aus.append(s)
        oben = unten
    return aus


def _profil(l: _Leser, kennung: str, zellen: int) -> dict | None:
    wer = f"PROFILE/{kennung} ({zellen} Zellen)"
    if l.eintrag("PROFILE", kennung, wer) is None:
        return None
    schichten = l.kennliste("PROFILE", kennung, "soilprofil", wer)
    werte = {p: l.zahl("PROFILE", kennung, p, wer) for p in ("Albedo", "Emissivität", "z0_Length")}
    if schichten is None:
        return None
    boden = [_boden(l, s, wer) for s in schichten]
    if None in boden:
        return None
    art = boden[0]["art"]                            # oberste Schicht entscheidet die Flächenart
    satz = {"klasse": "PROFILE", "kennung": kennung, "zellen": zellen, "flaechenart": art,
            "palm": {}, "herkunft": {}, "bodenschichten": boden}
    if art != "water":
        satz["palm_boden"] = _palm_schichten(l, kennung, boden, wer)
    if None in werte.values():
        return satz
    for name, par in (("albedo", "Albedo"), ("emissivity", "Emissivität")):
        feld, idx = ALBEDO if name == "albedo" else ZIEL[art][name]
        satz["palm"][f"{feld}[{idx}]"] = werte[par]
        satz["herkunft"][f"{feld}[{idx}]"] = l.herkunft("PROFILE", kennung, par)
    # z0 bleibt PALMs Vorgabe des gewählten pavement_/vegetation_/water_type (keine Überschreibung);
    # z0_Length ist eine ENVI-met-Größe und nur als Angabe mitgeführt (siehe PALM_GEBAEUDE_Z0).
    satz["z0_envimet"] = werte["z0_Length"]
    return satz


def _wand(l: _Leser, kennung: str, objekte: int) -> dict | None:
    wer = f"WALL/{kennung} ({objekte} Gebäude)"
    if l.eintrag("WALL", kennung, wer) is None:
        return None
    mats = l.kennliste("WALL", kennung, "Materials", wer)
    dicken = l.kennliste("WALL", kennung, "ThicknessLayers", wer)
    # RoughnessLength bleibt nur als Angabe der ENVI-met-Liste erhalten (z0_envimet); PALM bekommt PALM_GEBAEUDE_Z0.
    e0 = l.liste.get(("WALL", kennung))
    z0_envimet = l.zahl("WALL", kennung, "RoughnessLength", wer) if e0 and "RoughnessLength" in e0.werte else None
    if mats is None or dicken is None:
        return None
    if len(mats) != len(dicken):
        l.luecke(f"WALL/{kennung}: {len(mats)} Materialien, {len(dicken)} Schichtdicken")
        return None
    schichten = []
    for m, d in zip(mats, dicken):
        w = wer
        if l.eintrag("MATERIAL", m, w) is None:
            return None
        lam, rho, c = (l.zahl("MATERIAL", m, p, w) for p in ("ThermalConductivity", "Density", "SpecificHeat"))
        if None in (lam, rho, c):
            return None
        schichten.append({"material": m, "dicke": float(d), "lambda": lam, "rho_c": rho * c})
    aussen = mats[0]                                 # Schicht 1 = außen
    opt = {p: l.zahl("MATERIAL", aussen, p, wer) for p in ("Reflection", "Emissivity", "Transmission")}
    if None in opt.values():
        return None
    # PALM hat 4 Wandschichten, ENVI-met 3: innerste Schicht halbieren (Material und Gesamtdicke bleiben).
    innen = dict(schichten[-1], dicke=schichten[-1]["dicke"] / 2)
    palm4 = schichten[:-1] + [innen, dict(innen)] if len(schichten) == 3 else None
    if palm4 is None:
        l.luecke(f"WALL/{kennung}: {len(schichten)} Schichten, Regel erwartet 3")
        return None
    satz = {"klasse": "WALL", "kennung": kennung, "objekte": objekte, "schichten_envimet": schichten,
            "palm": {"albedo": opt["Reflection"], "emissivity": opt["Emissivity"], "z0": PALM_GEBAEUDE_Z0,
                     "transmission": opt["Transmission"], "schichten": palm4},
            "z0_envimet": z0_envimet,
            "herkunft": {"albedo": l.herkunft("MATERIAL", aussen, "Reflection"),
                         "emissivity": l.herkunft("MATERIAL", aussen, "Emissivity"),
                         "z0": PALM_GEBAEUDE_Z0_HERKUNFT}}
    e = l.liste[("WALL", kennung)]
    if "Fensteranteil" in e.werte:                   # nur für PALM; ENVI-met-2,5D kennt keinen Fensteranteil
        w = l.zahl("WALL", kennung, "Fensteranteil", wer)
        fw = l.kennliste("WALL", kennung, "Fenster_WALL", wer)
        if w is None or fw is None:
            return None
        if not 0 <= w <= 1 or len(fw) != 1:
            l.luecke(f"WALL/{kennung}: Fensteranteil {w} oder Fenster_WALL {fw} ungültig", wer)
            return None
        satz["palm"]["fenster"], satz["palm"]["fenster_wand"] = w, fw[0]
        satz["herkunft"]["fenster"] = l.herkunft("WALL", kennung, "Fensteranteil")
    v = l.wandverwendung.get(kennung)
    if v:
        satz["verwendung"] = v
    if opt["Transmission"] > 0:
        wo = (" als " + " und ".join(f"{t} ({n} Gebäude)" for t, n in (("Wand", v["wand"]), ("Dach", v["dach"])) if n)
              if v else "")
        l.erg.warnungen.append(f"WALL/{kennung}: äußeres Material {aussen} transmittiert ({opt['Transmission']}), "
                               f"verwendet{wo}; in PALM als Fensteranteil der Wand- bzw. Dachfläche zu führen")
    return satz


_WURZEL = Path(__file__).resolve().parents[min(3, len(Path(__file__).resolve().parents) - 1)]  # Repo-Wurzel
PALM_CSD = Path(os.environ.get("KC_PALM_CSD",
                               "~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd")).expanduser()


@lru_cache(maxsize=1)
def _palm_gattungen() -> frozenset[str]:
    """Gattungen aus palm_csd data/tree_defaults.csv (leer, wenn palm_csd nicht installiert ist)."""
    f = PALM_CSD / "palm_csd" / "data" / "tree_defaults.csv"
    if not f.exists():
        return frozenset()
    zeilen = [z for z in f.read_text().splitlines() if z.strip() and not z.lstrip().startswith("#")]
    return frozenset(z.split(",")[0].strip() for z in zeilen[1:])


@lru_cache(maxsize=1)
def _baumbibliothek() -> dict:
    sys.path.insert(0, str(_WURZEL / "core"))
    from klimacheck_core.palm_baum import bibliothek            # Literaturwerte aus der Materialdatenbank
    return bibliothek()["gattungen"]


def _gattung(texte: list[str]) -> tuple[str | None, str]:
    """Gattung aus lateinischem Namen: erstes Wort, das palm_csd als Gattung kennt.

    Ohne palm_csd gilt ein Binomen „Gattung art“ bzw. „Gattung spp.“ als erkannt.
    """
    bekannt = _palm_gattungen()
    for t in texte:
        t = t.replace("LEGACY:", "").strip()
        w = t.split()
        if not w:
            continue
        g = w[0].capitalize()
        if bekannt and g in bekannt:
            return g, t
        if not bekannt and len(w) >= 2 and w[0].isalpha() and w[0][0].isupper() and (w[1].islower() or w[1] == "spp."):
            return g, t
    return None, ""


def _baum(l: _Leser, kennung: str, anzahl: int) -> dict | None:
    """PLANT3D -> PALM-Einzelbaum (palm_csd): Gattung, Höhe, Kronendurchmesser, ggf. Form.

    Höhe und Kronendurchmesser sind Geometrie des ENVI-met-Modells; LAI und Kronenform kommen
    später aus der Baumbibliothek bzw. palm_csd (core/klimacheck_core/palm_baum.py). Die
    ENVI-met-LAD-Matrix wird nicht übernommen.
    """
    wer = f"PLANT3D/{kennung} ({anzahl} Bäume)"
    e = l.eintrag("PLANT3D", kennung, wer)
    if e is None:
        return None
    if e.varianten > 1:
        l.luecke(f"PLANT3D/{kennung}: {e.varianten} Varianten in der Liste, aus der Kennung nicht eindeutig", wer)
        return None
    h, b = (l.zahl("PLANT3D", kennung, p, wer) for p in ("Height", "Width"))
    if None in (h, b):
        return None
    texte = [str(e.werte[k].wert or "") for k in ("AlternativeName", "Description") if k in e.werte] + [e.name]
    gattung, art = _gattung(texte)
    satz = {"klasse": "PLANT3D", "kennung": kennung, "baeume": anzahl, "hoehe": h, "kronendurchmesser": b,
            "herkunft": {"hoehe": GEOMETRIE + " " + l.herkunft("PLANT3D", kennung, "Height"),
                         "kronendurchmesser": GEOMETRIE + " " + l.herkunft("PLANT3D", kennung, "Width")}}
    if gattung:
        satz["gattung"], satz["art"] = gattung, art
        satz["lai_quelle"] = ("Baumbibliothek" if gattung in _baumbibliothek() else "palm_csd-Vorgabe (ohne Literaturwert)")
        if gattung not in _baumbibliothek():
            l.erg.warnungen.append(f"PLANT3D/{kennung} ({art}): kein Literatur-LAI für {gattung} in der Baumbibliothek, "
                                   "palm_csd-Vorgabe")
    else:
        satz["gattung"], satz["lai_quelle"] = "Default", "palm_csd-Vorgabe (ohne Literaturwert)"
        name = e.name.lower()
        form = next((f for k, f in FORM_AUS_NAME.items() if k in name), None)
        if form:
            satz["form"] = form
            satz["herkunft"]["form"] = f"PLANT3D/{kennung}: Name „{e.name}“"
        l.erg.warnungen.append(f"PLANT3D/{kennung} ({e.name}): keine Gattung erkannt, Gattung Default"
                               + (f", Form {form} aus dem Namen" if form else ""))
    return satz


def _pflanze(l: _Leser, kennung: str, zellen: int) -> dict | None:
    """PLANT (Säulenpflanze) nach der Klasse aus der Zuordnungsliste (Parameter KC_Klasse)."""
    wer = f"PLANT/{kennung} ({zellen} Zellen)"
    e = l.eintrag("PLANT", kennung, wer)
    if e is None:
        return None
    if "KC_Klasse" not in e.werte:
        l.luecke(f"PLANT/{kennung}: KC_Klasse fehlt ({PLANT_KLASSEN})", wer)
        return None
    klasse = str(e.werte["KC_Klasse"].wert).strip()
    if klasse == GEHOELZ:
        return _gehoelz(l, kennung, zellen, e, wer)
    h = l.zahl("PLANT", kennung, "Height", wer)
    if klasse not in POCOCK:
        l.luecke(f"PLANT/{kennung}: KC_Klasse „{klasse}“ unbekannt", wer)
        return None
    if h is None:
        return None
    satz = {"klasse": "PLANT", "kennung": kennung, "zellen": zellen, "kc_klasse": klasse, "hoehe": h,
            "herkunft": {"hoehe": GEOMETRIE + " " + l.herkunft("PLANT", kennung, "Height"),
                         "kc_klasse": l.herkunft("PLANT", kennung, "KC_Klasse"),
                         "lai": f"pocock2010 Tab. 3 ({klasse})"}}
    if klasse in FLAECHIG:
        vt = l.zahl("PLANT", kennung, "PALM_vegetation_type", wer)
        if vt is None:
            return None
        lai, im_bereich = pocock_lai(klasse, h)
        satz.update(darstellung="flaechig", vegetation_type=int(vt), palm={"vegetation_pars[1]": round(lai, 3)})
        satz["herkunft"]["vegetation_type"] = l.herkunft("PLANT", kennung, "PALM_vegetation_type")
    else:
        satz["darstellung"] = "lad_saeule"           # LAI hängt von der Heckenbreite je Zelle ab
        im_bereich = True
    if not im_bereich:
        l.erg.warnungen.append(f"PLANT/{kennung}: Höhe {h} m außerhalb des Messbereichs {POCOCK[klasse]['bereich']} "
                               f"von Pocock et al. (2010), LAI am Bereichsrand")
    return satz


def _gehoelz(l: _Leser, kennung: str, zellen: int, e, wer: str) -> dict | None:
    """Gehölzbestand als palm_csd-Vegetationsfläche mit frei belegtem LAI."""
    hp = "Hoehe_PALM" if "Hoehe_PALM" in e.werte else "Height"
    h, lai, vt = (l.zahl("PLANT", kennung, p, wer) for p in (hp, "LAI", "PALM_vegetation_type"))
    if None in (h, lai, vt):
        return None
    return {"klasse": "PLANT", "kennung": kennung, "zellen": zellen, "kc_klasse": GEHOELZ,
            "darstellung": "vegetationsflaeche", "hoehe": h, "vegetation_type": int(vt),
            "palm": {"vegetation_height": h, "lai": lai, "vegetation_type": int(vt)},
            "herkunft": {"hoehe": (GEOMETRIE + " " if hp == "Height" else "") + l.herkunft("PLANT", kennung, hp),
                         "lai": l.herkunft("PLANT", kennung, "LAI"),
                         "vegetation_type": l.herkunft("PLANT", kennung, "PALM_vegetation_type"),
                         "kc_klasse": l.herkunft("PLANT", kennung, "KC_Klasse")}}


def _begruenung(l: _Leser, kennung: str, n: int) -> dict | None:
    """GREENING -> extensive Dachbegrünung des Kerns (gruen_dach = 1, gruen_dach_art = 2), PALM-Vorgaben."""
    wer = f"GREENING/{kennung} ({n}×)"
    e = l.eintrag("GREENING", kennung, wer)
    if e is None:
        return None
    if "KC_Klasse" not in e.werte:
        l.luecke(f"GREENING/{kennung}: KC_Klasse fehlt (gruendach_extensiv, gruendach_intensiv)", wer)
        return None
    klasse = str(e.werte["KC_Klasse"].wert).strip()
    art = {"gruendach_extensiv": 2, "gruendach_intensiv": 1}.get(klasse)
    if art is None:
        l.luecke(f"GREENING/{kennung}: KC_Klasse „{klasse}“ unbekannt", wer)
        return None
    l.erg.warnungen.append(f"GREENING/{kennung}: Substrat und Pflanze aus ENVI-met nicht übertragen, "
                           "PALM-Vorgaben für Gründächer")
    return {"klasse": "GREENING", "kennung": kennung, "objekte": n, "kc_klasse": klasse,
            "palm": {"gruen_dach": 1.0, "gruen_dach_art": art},
            "herkunft": {"kc_klasse": l.herkunft("GREENING", kennung, "KC_Klasse")}}


def heckenbreite(ids: "np.ndarray", kennung: str, dx: float) -> "np.ndarray":
    """Heckenbreite je Zelle: kürzere der beiden zusammenhängenden Läufe (Zeile/Spalte) gleicher Kennung."""
    import numpy as np
    m = ids == kennung

    def lauf(a):
        out = np.zeros(a.shape, int)
        for r in range(a.shape[0]):
            row, j = a[r], 0
            while j < row.size:
                if row[j]:
                    k = j
                    while k < row.size and row[k]:
                        k += 1
                    out[r, j:k] = k - j
                    j = k
                else:
                    j += 1
        return out

    return np.where(m, np.minimum(lauf(m), lauf(m.T).T) * dx, 0.0)


def hecken_lad(modell, saetze: dict[str, dict]) -> tuple["np.ndarray", "np.ndarray", list[dict]]:
    """LAD [m2/m3] und Höhe [m] je Zelle (Feld[j, i]) der Hecken; LAI nach Pocock, LAD = LAI/h."""
    import numpy as np
    ids = modell.raster.get("ID_plants1D")
    lad, hoehe, bericht = np.zeros((modell.ny, modell.nx)), np.zeros((modell.ny, modell.nx)), []
    if ids is None:
        return lad, hoehe, bericht
    for k, s in saetze.items():
        if not k.startswith("PLANT/") or s.get("darstellung") != "lad_saeule":
            continue
        b = heckenbreite(ids, s["kennung"], modell.dx)
        sel = b > 0
        lai = np.array([pocock_lai(s["kc_klasse"], s["hoehe"], x)[0] for x in b[sel]])
        lad[sel], hoehe[sel] = np.maximum(lai, 0) / s["hoehe"], s["hoehe"]
        aus = [x for x in b[sel] if not pocock_lai(s["kc_klasse"], s["hoehe"], x)[1]]
        bericht.append({"kennung": s["kennung"], "zellen": int(sel.sum()), "breite_m": [float(b[sel].min()),
                        float(np.median(b[sel])), float(b[sel].max())],
                        "lad": [float(lad[sel].min()), float(np.median(lad[sel])), float(lad[sel].max())],
                        "ausserhalb_messbereich": len(aus)})
    return lad, hoehe, bericht


def palm_baeume(modell, saetze: dict[str, dict]) -> list[dict]:
    """Bäume des INX-Modells als pflanzen.json-Einträge, Koordinaten im ENVI-met-Gitter (Zellmitte, m)."""
    aus = []
    for p in modell.pflanzen3d:
        s = saetze.get(f"PLANT3D/{p['kennung']}")
        if s is None:
            continue
        e = {"gattung": s["gattung"], "x": (p["i"] + 0.5) * modell.dx, "y": (p["j"] + 0.5) * modell.dy,
             "hoehe": s["hoehe"], "kronendurchmesser": s["kronendurchmesser"],
             "herkunft": f"ENVI-met {modell.datei} PLANT3D/{p['kennung']}"}
        if "form" in s:
            e["form"] = s["form"]
        aus.append(e)
    return aus


def uebersetze(kennungen: dict[tuple[str, str], int], liste: Liste,
               wandverwendung: dict[str, dict[str, int]] | None = None) -> Ergebnis:
    """Alle verwendeten Kennungen nach Klassenregeln übersetzen.

    wandverwendung: WALL-Kennung -> {"wand": n, "dach": n} (InxModell.wandverwendung), damit
    Hinweise zwischen Wand und Dach unterscheiden.
    """
    erg = Ergebnis()
    l = _Leser(liste, erg)
    l.wandverwendung = wandverwendung or {}
    for (klasse, kennung), n in sorted(kennungen.items()):
        if klasse not in KLASSEN_MIT_REGEL:
            l.luecke(f"{klasse}: keine Übersetzungsregel", f"{kennung} ({n}×)")
            continue
        vorher = l.zaehler
        regel = {"PROFILE": _profil, "WALL": _wand, "PLANT3D": _baum, "PLANT": _pflanze,
                 "GREENING": _begruenung}[klasse]
        satz = regel(l, kennung, n)
        if satz is None or l.zaehler > vorher:     # nur vollständige Sätze gelten
            continue
        erg.saetze[f"{klasse}/{kennung}"] = satz
        e = liste[(klasse, kennung)]
        for kk, ee in liste.items():                   # Korrekturen an diesem Eintrag und seinen Bausteinen
            if ee.korrekturen and (kk == (klasse, kennung) or _nutzt(satz, kk)):
                for t in ee.korrekturen:
                    erg.korrekturen.append(f"{kk[0]}/{kk[1]}: {t}")
        # Pflanzen nutzen nur Geometrie und Zuordnung; Prüfhinweise der Liste betreffen dort ungenutzte Felder.
        if klasse not in ("PLANT3D", "PLANT", "GREENING") and ("offen" in e.pruefstatus.lower() or e.warnung):
            erg.warnungen.append(f"{klasse}/{kennung} ({e.name}): {e.pruefstatus or 'Hinweis'}"
                                 + (f" – {e.warnung}" if e.warnung else ""))
    erg.luecken = [t + (f" – betrifft {', '.join(w)}" if w else "") for t, w in l.offen.items()]
    erg.korrekturen = list(dict.fromkeys(erg.korrekturen))
    erg.warnungen = list(dict.fromkeys(erg.warnungen))
    return erg
