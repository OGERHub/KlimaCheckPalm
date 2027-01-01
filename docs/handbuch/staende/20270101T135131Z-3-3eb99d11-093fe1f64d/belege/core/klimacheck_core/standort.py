"""Standortpaket im Speicher und Prüfung gegen die Regeln aus spec/standortpaket.md.

Raster liegen als numpy-Arrays in Kartenorientierung vor (Zeile 0 = Norden,
wie in GeoTIFF). Das Einlesen von Dateien (GeoTIFF/GeoPackage) ist in
lade_paket() gekapselt und braucht rasterio/geopandas nur dort.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import kronenvolumen
from .meldungen import Meldung


@dataclass
class Baum:
    x: float                      # Rechtswert im Paket-CRS [m]
    y: float                      # Hochwert im Paket-CRS [m]
    hoehe: float | None           # Gesamthöhe [m]
    kronenansatz: float | None    # Höhe Kronenunterkante [m]
    kronenradius: float | None    # [m]
    dichte: str | None            # 'licht' | 'mittel' | 'dicht'
    herkunft: str = "unbekannt"
    auf_dach: bool = False        # Dachbaum: Höhen ab Dachoberkante an der Stammzelle (creu 28.12.2026, A4)


@dataclass
class Standort:
    name: str
    breite: float
    laenge: float
    epsg: int
    x0: float                     # Westkante des Rasters [m]
    y0: float                     # Südkante des Rasters [m]
    zelle: float                  # Zellgröße [m]
    gebaeude_hoehe: np.ndarray    # [zeilen, spalten], 0 = kein Gebäude
    boden_code: np.ndarray        # Materialcodes, 0 = Gebäude
    herkunft: np.ndarray          # 1 geprüft, 2 automatisch, 3 Fallback
    baeume: list[Baum] = field(default_factory=list)
    gelaende: np.ndarray | None = None
    katalog_version: str = "0.1"
    # Vegetation in Stufen (core/klimacheck_core/vegetation.py); alle optional
    veg_typ: np.ndarray | None = None        # Zellvegetation: 0 keine, 1 Baum, 2 Hecke
    veg_hoehe: np.ndarray | None = None      # Höhe der Zellvegetation [m]
    pflanzen: list[dict] = field(default_factory=list)   # PALM-Bäume: gattung, x, y, optional Maße, herkunft
    gebaeude_typ: np.ndarray | None = None   # PALM building_type je Zelle; sonst Katalogvorgabe
    # Gebäudebegrünung je Gebäudezelle (Anteil 0–1); PALM-Übersetzung in palm_treiber (building_fraction)
    gruen_eg: np.ndarray | None = None       # Fassade Erdgeschoss, Anteil der Wandfläche
    gruen_og: np.ndarray | None = None       # Fassade Obergeschosse, Anteil der Wandfläche
    gruen_dach: np.ndarray | None = None     # Dach, Anteil der Dachfläche
    gruen_dach_art: np.ndarray | None = None  # PALM green_type_roof: 2 extensiv, 1 intensiv
    # Paket-eigene Materialsätze (z. B. aus einem ENVI-met-Modell), siehe spec/standortpaket.md:
    # {"boden": {code: satz}, "gebaeude": {code: satz}}; Codes in boden_code bzw. wand_code/dach_code.
    materialien: dict | None = None
    wand_code: np.ndarray | None = None      # Gebäudezellen: Code aus materialien["gebaeude"], 0 = Vorgabe
    dach_code: np.ndarray | None = None
    veg_lad: np.ndarray | None = None        # LAD [m²/m³] der Hecken (veg_typ 2), konstant bis veg_hoehe
    veg_lai: np.ndarray | None = None        # LAI [m²/m²] der Bestände (veg_typ 3), Profil nach palm_csd
    drehung_grad: float = 0.0                # Modellnord gegen geografisch Nord, im Uhrzeigersinn (PALM rotation_angle)

    kronen_lad: np.ndarray | None = None   # [Schicht über Grund, Zeile, Spalte], m²/m³
    kronen_bad: np.ndarray | None = None
    kronen_dz_m: float | None = None
    boden_typ: np.ndarray | None = None   # PALM-Standardtyp im Szenario, 0 = Vorgabe des Materials
    boden_profil_code: np.ndarray | None = None  # ursprünglicher Bodensatz bei reiner Belagszuweisung
    gelaende_ursprung_m_nhn: float | None = None  # NHN-Höhe, zu der das Geländeraster relativ ist
    schattendach_unterkante: np.ndarray | None = None  # [m über lokalem Grund], 0 = kein Dach
    schattendach_code: np.ndarray | None = None        # Gebäudesatz; 0 = PALM-Brückenvorgabe

    @property
    def form(self) -> tuple[int, int]:
        return self.gebaeude_hoehe.shape


GRUEN = ("gruen_eg", "gruen_og", "gruen_dach", "gruen_dach_art")
PAKET_CODE_RASTER = ("wand_code", "dach_code", "boden_typ", "boden_profil_code", "schattendach_code")
PAKET_RASTER = (*PAKET_CODE_RASTER, "veg_lad", "veg_lai", "schattendach_unterkante")
VEG_TYPEN = {0, 1, 2, 3}                     # keine, Baum, Hecke, Bestand
PALM_BODENTYPEN = tuple(range(1, 7))         # soil_type_name in land_surface_model_mod.f90, PALM 25.10.1


def modell_zu_welt(s: "Standort", u, v):
    """Modellkoordinaten (u nach Modell-Ost, v nach Modell-Nord, ab Ursprung x0/y0) -> Welt [m]."""
    t = np.radians(s.drehung_grad)
    return s.x0 + u * np.cos(t) + v * np.sin(t), s.y0 - u * np.sin(t) + v * np.cos(t)


def welt_zu_modell(s: "Standort", x, y):
    """Umkehrung von modell_zu_welt."""
    t = np.radians(s.drehung_grad)
    dx, dy = np.asarray(x) - s.x0, np.asarray(y) - s.y0
    return dx * np.cos(t) - dy * np.sin(t), dx * np.sin(t) + dy * np.cos(t)


def _materialcodes(s: "Standort", art: str) -> set[int]:
    return {int(k) for k in (s.materialien or {}).get(art, {})}


def pruefe(s: Standort, katalog: dict, *, erfassung: bool = False) -> list[str]:
    """Deutsche Befundliste für vorhandene Werkzeuge und Paketprotokolle."""
    return [str(befund) for befund in standortbefunde(s, katalog, erfassung=erfassung)]


# Stammzelle (creu 28.12.2026, A3): Einstufung nach PALM pavement_type (pavement_type_name,
# land_surface_model_mod.f90 380–397). Offen: 9 gravel, 10 fine gravel, 11 pebblestone, 12 woodchips, 15 clay;
# dicht: 1–8, 13 tartan, 14 artificial turf. Vegetation und Wasser: Stamm erlaubt. Ein ausdrückliches Merkmal
# "stammzelle" ("offen" | "dicht") am Material geht vor.
PAVEMENT_OFFEN = frozenset({9, 10, 11, 12, 15})
PAVEMENT_DICHT = frozenset({1, 2, 3, 4, 5, 6, 7, 8, 13, 14})
# Dachbaum (A4): Klassengrenze nach Bundesverband GebäudeGrün (BuGG), Geeignete Gehölze für Dachbegrünungen,
# 14.10.2019, Tab. 4 (ab 60–70 cm Wurzelraum Gehölze 5–10 m) und Tab. 5 (ab 80–120 cm über 10 m); PALM rechnet das
# intensive Gründach mit 0,80 m Substrat (urban_surface_mod.f90 2104–2126). Keine biologische Obergrenze.
DACHBAUM_HOEHE_MAX_M = 10.0


def belag_klasse(s: "Standort", katalog: dict, code: int) -> str | None:
    """'offen', 'dicht' oder None (Belag ohne pavement_type und ohne Merkmal) für den Bodencode einer Zelle."""
    m = (s.materialien or {}).get("boden", {}).get(str(int(code)))
    if m is not None:
        art, pt = m.get("art"), m.get("pavement_type")
    else:
        m = katalog["materialien"].get(str(int(code)))
        if m is None:
            return None
        p = m["palm"]
        art = "pavement" if "pavement_type" in p else "water" if "water_type" in p else "vegetation"
        pt = p.get("pavement_type")
    if m.get("stammzelle") in ("offen", "dicht"):
        return m["stammzelle"]
    if art in ("vegetation", "water"):
        return "offen"
    if pt is not None and int(pt) in PAVEMENT_OFFEN:
        return "offen"
    if pt is not None and int(pt) in PAVEMENT_DICHT:
        return "dicht"
    return None


def _materialname(s: "Standort", katalog: dict, code: int) -> str:
    m = (s.materialien or {}).get("boden", {}).get(str(int(code))) or katalog["materialien"].get(str(int(code))) or {}
    return str(m.get("name") or code)


def baum_schluessel(b) -> tuple:
    """Kennung eines Baums für den Vergleich vorher/nachher (jede geänderte Angabe gilt als neue Eingabe)."""
    if isinstance(b, dict):
        return ("palm_baum", json.dumps({k: v for k, v in b.items() if k != "herkunft"}, sort_keys=True, default=str))
    return ("baum", json.dumps({k: v for k, v in vars(b).items() if k != "herkunft"}, sort_keys=True, default=str))


def baum_kennung(b, nr: int) -> str:
    """Kennung für Listen: Quellkennung, sonst laufende Nummer (ab 1)."""
    q = b.get("quellobjekt") if isinstance(b, dict) else None
    if isinstance(q, dict) and q.get("kennung") is not None:
        return str(q["kennung"])
    return str(nr)


def erfassungsbefunde(s: "Standort", katalog: dict) -> tuple[list[tuple[tuple, Meldung]], list[Meldung]]:
    """Regeln der sauberen Erfassung (creu 28.12.2026, A3, A4, A7): (Verstöße mit Kennung, Hinweise).

    Verstöße: Stamm am Boden im Gebäude oder auf dichtem Belag, Dachbaum ohne intensives Gründach oder über
    DACHBAUM_HOEHE_MAX_M, ungültige Fensteroptik (wie B20, auch ohne angegebenen Durchlass). Hinweis: Stammzelle auf
    einem Belag ohne pavement_type und ohne Merkmal."""
    verstoesse, hinweise = [], []
    ny, nx = s.form
    geb = s.gebaeude_hoehe > 0
    gd = s.gruen_dach if s.gruen_dach is not None else np.zeros(s.form)
    ga = s.gruen_dach_art if s.gruen_dach_art is not None else np.zeros(s.form, int)
    baeume = [("palm_tree", i, p, p["x"], p["y"], bool(p.get("auf_dach"))) for i, p in enumerate(s.pflanzen)
              if "x" in p and "y" in p]
    baeume += [("tree", i, b, b.x, b.y, bool(b.auf_dach)) for i, b in enumerate(s.baeume)]
    for art, i, b, x, y, dach in baeume:
        u, v = welt_zu_modell(s, x, y)
        ze, sp = ny - 1 - int(np.floor(v / s.zelle)), int(np.floor(u / s.zelle))
        if not (0 <= ze < ny and 0 <= sp < nx):
            continue
        ort = dict(tree_kind=art, tree_id=baum_kennung(b, i + 1), x_m=round(float(x), 2), y_m=round(float(y), 2))
        k = baum_schluessel(b)
        if dach:
            if not (geb[ze, sp] and gd[ze, sp] > 0 and int(ga[ze, sp]) == 1):
                verstoesse.append((k + ("dach",), Meldung(
                    "msg.site.roof_tree_needs_intensive_green_roof",
                    f"Dachbaum {ort['tree_id']} ({x:.1f}, {y:.1f}) steht nicht auf einem intensiven Gründach", **ort)))
            if art == "palm_tree":
                hoehe = b.get("hoehe")
                if hoehe is None:
                    try:
                        from .palm_baum import aufgeloest
                        hoehe = aufgeloest(b)[0]["hoehe"]
                    except Exception:
                        hoehe = None
            else:
                hoehe = b.hoehe
            if hoehe is not None and float(hoehe) > DACHBAUM_HOEHE_MAX_M + 1e-9:
                verstoesse.append((k + ("dachhoehe",), Meldung(
                    "msg.site.roof_tree_too_tall", f"Dachbaum {ort['tree_id']}: {float(hoehe):g} m über "
                    f"{DACHBAUM_HOEHE_MAX_M:g} m", height_m=float(hoehe), max_m=DACHBAUM_HOEHE_MAX_M, **ort)))
            continue
        if geb[ze, sp]:
            verstoesse.append((k + ("gebaeude",), Meldung(
                "msg.site.tree_stem_in_building", f"Baum {ort['tree_id']} ({x:.1f}, {y:.1f}): Stamm im Gebäude", **ort)))
            continue
        code = int(s.boden_code[ze, sp])
        klasse = belag_klasse(s, katalog, code)
        if klasse == "dicht":
            verstoesse.append((k + ("belag",), Meldung(
                "msg.site.tree_stem_on_sealed_surface",
                f"Baum {ort['tree_id']} ({x:.1f}, {y:.1f}): Stamm auf dichtem Belag {_materialname(s, katalog, code)}; "
                "zuerst die Stammzelle öffnen", material=_materialname(s, katalog, code), **ort)))
        elif klasse is None and code > 0:
            hinweise.append(Meldung("msg.site.tree_stem_surface_unclassified",
                                    f"Baum {ort['tree_id']}: Belag {_materialname(s, katalog, code)} ohne Angabe offen/dicht",
                                    material=_materialname(s, katalog, code), **ort))
    # A7: Fensteroptik wie B20, je Satz, Ebene und Gebäudetyp
    from .palm_treiber import fenster_befunde
    for k, mel in fenster_befunde(s, int(katalog["gebaeude"]["palm_building_type"])):
        verstoesse.append((("fenster",) + k, mel))
    return verstoesse, hinweise


def erfassung_pruefen(neu: "Standort", katalog: dict, vorher: "Standort | None" = None) -> list[Meldung]:
    """Vor jedem Speichern (A2): lehnt nur Verstöße ab, die vorher nicht bestanden (neue oder geänderte Eingabe).
    Gibt die Hinweise zurück; alte Verstöße an anderer Stelle hindern nicht."""
    v_neu, hinweise = erfassungsbefunde(neu, katalog)
    alt = {k for k, _ in erfassungsbefunde(vorher, katalog)[0]} if vorher is not None else set()
    neu_verstoesse = [m for k, m in v_neu if k not in alt]
    if neu_verstoesse:
        from .meldungen import sammelmeldung
        raise sammelmeldung("msg.site.capture_rejected", "Eingabe abgelehnt:\n  ", neu_verstoesse)
    return hinweise


def standortbefunde(s: Standort, katalog: dict, *, erfassung: bool = False) -> list[Meldung]:
    """Strukturierte Liste von Befunden für Fallbau und Modellexport.

    erfassung=True hängt die Regeln der sauberen Erfassung an (Verstöße und Hinweise, erfassungsbefunde); der
    Fallbau (pids_felder) prüft ohne sie und führt alte Verstöße als Einschränkung (A9)."""
    if erfassung:
        basis = standortbefunde(s, katalog)
        if basis:
            return basis
        v, h = erfassungsbefunde(s, katalog)
        return [m for _, m in v] + h
    f: list[Meldung] = []
    if probleme := kronenvolumen.befunde(s):
        detail = "\n".join(probleme)
        f.append(Meldung("msg.case_build.canopy_volume_invalid", detail,
                         nur_protokoll={"diagnostic_detail": detail}))
    form = s.form
    for name in ("boden_code", "herkunft", "gelaende", "veg_typ", "veg_hoehe", "gebaeude_typ") + GRUEN + PAKET_RASTER:
        a = getattr(s, name)
        if a is not None and a.shape != form:
            f.append(Meldung("msg.case_build.raster_shape_mismatch", f"{name}: Form {a.shape} statt {form}",
                             raster=name, shape=list(a.shape), expected_shape=list(form)))
    if (s.veg_typ is None) != (s.veg_hoehe is None):
        f.append(Meldung("msg.case_build.vegetation_type_height_pair", "veg_typ und veg_hoehe nur gemeinsam"))
    if f:
        return f
    if s.gelaende_ursprung_m_nhn is not None and (s.gelaende is None
            or not np.isfinite(s.gelaende_ursprung_m_nhn) or not np.isfinite(s.gelaende).all()):
        f.append(Meldung("msg.case_build.dgm1_invalid", "Das NHN-bezogene Gelände ist nicht vollständig oder sein Höhenbezug ist ungültig."))
    geb = s.gebaeude_hoehe > 0
    if np.any(np.isnan(s.gebaeude_hoehe)):
        f.append(Meldung("msg.case_build.building_height_nan", "gebaeude_hoehe enthält NaN"))
    sh = s.schattendach_unterkante
    sd = np.zeros(form, bool) if sh is None else sh > 0
    if sh is not None and (not np.isfinite(sh).all() or np.any(sh < 0) or np.any(sd & geb)):
        f.append(Meldung("msg.case_build.shade_roof_invalid", "Ungültige Schattendachgeometrie."))
    if s.schattendach_code is not None:
        codes = s.schattendach_code
        fehlt = sorted(set(np.unique(codes[sd]).tolist()) - {0} - _materialcodes(s, "gebaeude"))
        if fehlt or np.any(codes < 0) or np.any((codes != 0) & ~sd):
            f.append(Meldung("msg.case_build.shade_roof_material_invalid", "Ungültige Dachaufbaucodes."))
    n = int(np.count_nonzero(s.boden_code[geb]))
    if n:
        f.append(Meldung("msg.case_build.building_cells_with_ground_material",
                         f"{n} Gebäudezellen mit Bodenmaterial (erwartet Code 0)", cell_count=n))
    bekannt = {int(k) for k in katalog["materialien"]} | _materialcodes(s, "boden")
    doppelt = sorted({int(k) for k in katalog["materialien"]} & _materialcodes(s, "boden"))
    if doppelt:
        f.append(Meldung("msg.case_build.package_codes_overlap_catalog",
                         f"Paket-Materialcodes überschneiden den Katalog: {doppelt}", codes=doppelt))
    for name in ("wand_code", "dach_code"):
        a = getattr(s, name)
        if a is None:
            continue
        codes = set(np.unique(a[geb]).astype(int).tolist()) - {0}
        fehlt = sorted(codes - _materialcodes(s, "gebaeude"))
        if fehlt:
            f.append(Meldung("msg.case_build.building_codes_without_set",
                             f"{name}: Codes ohne Gebäudesatz in materialien: {fehlt}", raster=name, codes=fehlt))
        n = int(np.count_nonzero((a > 0) & ~geb))
        if n:
            f.append(Meldung("msg.case_build.building_material_outside_buildings",
                             f"{name}: {n} Zellen ohne Gebäude", raster=name, cell_count=n))
    frei_codes = set(np.unique(s.boden_code[~geb]).astype(int).tolist())
    if 0 in frei_codes:
        n = int(np.count_nonzero((s.boden_code == 0) & ~geb))
        f.append(Meldung("msg.case_build.cells_without_material",
                         f"{n} Zellen ohne Gebäude und ohne Material (Code 0)", cell_count=n))
    profil_codes = set() if s.boden_profil_code is None else set(np.unique(s.boden_profil_code).tolist())
    unbekannt = sorted((frei_codes | profil_codes) - bekannt - {0})
    version = katalog["katalog_version"]
    if unbekannt:
        f.append(Meldung("msg.case_build.material_codes_unknown", f"Materialcodes nicht im Katalog {version}: {unbekannt}",
                         catalog_version=version, codes=unbekannt))
    if s.katalog_version != version:
        f.append(Meldung("msg.case_build.catalog_version_mismatch",
                         f"Paket nennt Katalog {s.katalog_version}, geladen ist {version}",
                         package_version=s.katalog_version, loaded_version=version))
    if not set(np.unique(s.herkunft).astype(int).tolist()) <= {1, 2, 3}:
        f.append(Meldung("msg.case_build.provenance_values_invalid", "herkunft enthält Werte außer 1, 2, 3", allowed=[1, 2, 3]))
    if s.veg_typ is not None:
        if not set(np.unique(s.veg_typ).astype(int).tolist()) <= VEG_TYPEN:
            f.append(Meldung("msg.case_build.vegetation_type_values_invalid",
                             "veg_typ enthält Werte außer 0, 1, 2, 3", allowed=sorted(VEG_TYPEN)))
        if np.any(s.veg_typ == 3) and (s.veg_lai is None or np.any((s.veg_typ == 3) & ~(s.veg_lai > 0))):
            f.append(Meldung("msg.case_build.stand_cells_without_lai", "Bestandszellen (veg_typ 3) ohne LAI (veg_lai)"))
        if s.veg_lad is not None and np.any(s.veg_lad < 0):
            f.append(Meldung("msg.case_build.lad_negative", "veg_lad negativ"))
        n = int(np.count_nonzero((s.veg_typ > 0) & ~(s.veg_hoehe > 0)))
        if n:
            f.append(Meldung("msg.case_build.vegetation_cells_without_height",
                             f"{n} Vegetationszellen ohne Höhe", cell_count=n))
        n = int(np.count_nonzero((s.veg_typ > 0) & geb))
        if n:
            f.append(Meldung("msg.case_build.vegetation_cells_on_buildings",
                             f"{n} Vegetationszellen auf Gebäuden", cell_count=n))
    for name in ("gruen_eg", "gruen_og", "gruen_dach"):
        a = getattr(s, name)
        if a is None:
            continue
        if np.any((a < 0) | (a > 1)):
            f.append(Meldung("msg.case_build.greening_fraction_out_of_range", f"{name}: Anteile außerhalb 0–1", raster=name))
        n = int(np.count_nonzero((a > 0) & ~geb))
        if n:
            f.append(Meldung("msg.case_build.greening_outside_buildings",
                             f"{name}: {n} Zellen ohne Gebäude", raster=name, cell_count=n))
    if s.gruen_dach_art is not None and not set(np.unique(s.gruen_dach_art).astype(int).tolist()) <= {0, 1, 2}:
        f.append(Meldung("msg.case_build.green_roof_kind_invalid", "gruen_dach_art: nur 1 (intensiv) oder 2 (extensiv)"))
    palm_felder = {"gattung": "palm_tree.palm_csd_default_species", "x": "palm_tree.x", "y": "palm_tree.y"}
    for i, p in enumerate(s.pflanzen):
        fehlt = [code for name, code in palm_felder.items() if name not in p]
        if fehlt:
            f.append(Meldung("msg.case_build.palm_tree_fields_missing",
                             f"PALM-Baum {i}: gattung, x, y nötig", tree_number=i + 1, fields=fehlt))
        elif any(p.get(k) is not None and not float(p[k]) > 0
                 for k in ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai")):
            f.append(Meldung("msg.case_build.palm_tree_dimensions_not_positive",
                             f"PALM-Baum {i}: Maße müssen > 0 sein", tree_number=i + 1))
    dichten = set(katalog["kronendichte_lad_m2_m3"]) - {"hinweis"}
    baum_felder = {"hoehe": "tree.height_m", "kronenansatz": "tree.crown_base_height_m",
                   "kronenradius": "tree.crown_radius_m", "dichte": "tree.density"}
    for i, b in enumerate(s.baeume):
        fehlt = [name for name in baum_felder if getattr(b, name) is None]
        if fehlt:
            f.append(Meldung("msg.case_build.tree_incomplete",
                             f"Baum {i} ({b.x:.1f}, {b.y:.1f}): fehlende Angaben {fehlt} – wird nicht ergänzt",
                             tree_number=i + 1, x_m=float(b.x), y_m=float(b.y),
                             fields=[baum_felder[name] for name in fehlt]))
            continue
        if not (0 <= b.kronenansatz < b.hoehe) or b.kronenradius <= 0:
            f.append(Meldung("msg.case_build.tree_dimensions_implausible",
                             f"Baum {i}: unplausible Maße (Höhe {b.hoehe}, Ansatz {b.kronenansatz}, Radius {b.kronenradius})",
                             tree_number=i + 1, height_m=float(b.hoehe),
                             crown_base_height_m=float(b.kronenansatz), crown_radius_m=float(b.kronenradius)))
        if b.dichte not in dichten:
            f.append(Meldung("msg.case_build.tree_density_unknown", f"Baum {i}: Dichteklasse {b.dichte!r} unbekannt",
                             tree_number=i + 1, density=b.dichte))
    return f


def _affin(zelle: float, drehung: float) -> tuple[float, float, float, float]:
    """Koeffizienten a, b, d, e der GeoTIFF-Transformation (Spalte nach Modell-Ost, Zeile nach
    Modell-Süd) bei Drehung des Modellnords im Uhrzeigersinn."""
    t = np.radians(drehung)
    return (zelle * np.cos(t), -zelle * np.sin(t), -zelle * np.sin(t), -zelle * np.cos(t))


# Lage und Zelle eines Standorts (Projektleiter 22.12.2026, Festlegung 3): Lage = Gebietsmitte aus der
# Georeferenz des Pakets (EPSG, Ursprung, Zellgröße, Spalten, Zeilen, Drehung), nicht paket.json breite/laenge;
# Zelle = die 1-km-Zelle in EPSG:3034 (ETRS89-LCC, Gitter von TRY und HOSTRADA, Zellmitten auf …500 m), die die
# Lage enthält. Eine Lage genau auf einer Zellgrenze gehört zur östlichen bzw. nördlichen Zelle.
ZELLE_EPSG = 3034
ZELLE_M = 1000.0


def zelle_3034(x: float, y: float, epsg: int) -> dict:
    """Rechts- und Hochwert (EPSG:3034, Zellmitte) der 1-km-Zelle, die den Punkt (x, y) in EPSG epsg enthält."""
    if int(epsg) != ZELLE_EPSG:
        from pyproj import Transformer
        x, y = Transformer.from_crs(f"EPSG:{int(epsg)}", f"EPSG:{ZELLE_EPSG}", always_xy=True).transform(x, y)
    return {"rechtswert": int(np.floor(x / ZELLE_M) * ZELLE_M + ZELLE_M / 2),
            "hochwert": int(np.floor(y / ZELLE_M) * ZELLE_M + ZELLE_M / 2)}


def zelle_aus_lage(lage: dict) -> dict:
    """Zelle aus einer Lagenangabe: {"breite", "laenge"} (WGS84) oder {"rechtswert", "hochwert", "epsg"}."""
    if not isinstance(lage, dict):
        raise Meldung("msg.forcing.station_location_required", "Lage der Station fehlt")
    def zahl(v) -> float:          # ungültige Angaben als fachliche Meldung, kein TypeError (Projektleiter 22.12.2026, C3)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise Meldung("msg.forcing.station_location_invalid", "Lage der Station ungültig")
        return float(v)
    if {"breite", "laenge"} <= set(lage):
        b, l = zahl(lage["breite"]), zahl(lage["laenge"])
        if not (-90 <= b <= 90 and -180 <= l <= 180):
            raise Meldung("msg.forcing.station_location_invalid", "Lage der Station ungültig")
        try:                              # wie im EPSG-Zweig (Nachauftrag 22.12.2026, K5), etwa Pol: nicht abbildbar
            return zelle_3034(l, b, 4326)
        except Meldung:
            raise
        except Exception:
            raise Meldung("msg.forcing.station_location_invalid",
                          "Lage der Station ungültig: nicht nach EPSG:3034 transformierbar") from None
    if {"rechtswert", "hochwert", "epsg"} <= set(lage):
        e = lage["epsg"]
        if isinstance(e, bool) or not isinstance(e, int) or e <= 0:
            raise Meldung("msg.forcing.station_location_invalid", "Lage der Station ungültig: EPSG als ganze Zahl")
        try:
            return zelle_3034(zahl(lage["rechtswert"]), zahl(lage["hochwert"]), e)
        except Meldung:
            raise
        except Exception:                 # unbekannter EPSG-Code oder nicht transformierbar (pyproj)
            raise Meldung("msg.forcing.station_location_invalid", "Lage der Station ungültig: EPSG unbekannt") from None
    raise Meldung("msg.forcing.station_location_required",
                  "Lage der Station: breite/laenge (WGS84) oder rechtswert/hochwert mit epsg")


def gebietsmitte_xy(x0: float, y0: float, zelle: float, spalten: int, zeilen: int, drehung: float) -> tuple[float, float]:
    """Mitte des (gedrehten) Modellgitters aus der unteren linken Ecke (x0, y0) im Paket-CRS."""
    a, b, d, e = _affin(zelle, drehung)
    return (x0 + a * spalten / 2 - b * zeilen / 2, y0 + d * spalten / 2 - e * zeilen / 2)


def nach_wgs84(x: float, y: float, epsg: int) -> tuple[float, float]:
    """(breite, laenge) eines Punkts im CRS epsg."""
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(f"EPSG:{int(epsg)}", "EPSG:4326", always_xy=True).transform(x, y)
    return float(lat), float(lon)


def ecke_wgs84(s: "Standort") -> tuple[float, float]:
    """(breite, laenge) der unteren linken Ecke des Modellgitters (x0, y0): PALM origin_lat/origin_lon
    (netcdf_data_input_mod.f90:454 „latitude of lower left corner“), Projektleiter 22.12.2026."""
    return nach_wgs84(s.x0, s.y0, s.epsg)


def lage_aus_paket(ordner: str | Path) -> dict:
    """Gebietsmitte, untere linke Ecke und Zelle eines Standortpakets aus seiner Georeferenz.

    Transformation (Ursprung, Zellgröße) und Rastermaße (Spalten, Zeilen) aus dem Bezugsraster gebaeude_hoehe_m.tif
    (wie lade_paket), EPSG und Drehung aus paket.json; paket.json breite/laenge werden nicht verwendet."""
    import rasterio
    o = Path(ordner)
    kopf = json.loads((o / "paket.json").read_text(encoding="utf-8"))
    with rasterio.open(o / "gebaeude_hoehe_m.tif") as r:
        t, zeilen, spalten = r.transform, r.height, r.width
    epsg, dr = int(kopf["epsg"]), float(kopf.get("drehung_grad", 0.0))
    mx, my = t * (spalten / 2, zeilen / 2)
    ex, ey = t * (0, zeilen)                                   # untere linke Ecke = linke Kante der letzten Zeile
    mb, ml = nach_wgs84(mx, my, epsg)
    eb, el = nach_wgs84(ex, ey, epsg)
    return {"epsg": epsg, "mitte_x": float(mx), "mitte_y": float(my), "breite": mb, "laenge": ml,
            "ecke_x": float(ex), "ecke_y": float(ey), "ecke_breite": eb, "ecke_laenge": el,
            "zelle_3034": zelle_3034(mx, my, epsg), "drehung_grad": dr, "spalten": spalten, "zeilen": zeilen,
            "bezug": "Gebietsmitte aus der Georeferenz (gebaeude_hoehe_m.tif, paket.json epsg/drehung)"}


KATALOG = Path(__file__).with_name("materialkatalog_v0_1.json")


def katalog_aufloesen(obj):
    """Verweise "db:<Kennung>#<Eigenschaft>" im Belagkatalog durch die Werte der Materialdatenbank ersetzen
    (ADR 0006, Entscheidung 9: der Katalog ordnet zu, die Zahlen stehen in der Datenbank)."""
    from . import materialbestand
    if isinstance(obj, dict):
        return {k: katalog_aufloesen(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [katalog_aufloesen(v) for v in obj]
    if isinstance(obj, str) and obj.startswith("db:"):
        ident, _, eigenschaft = obj[3:].partition("#")
        return materialbestand.wert(ident, eigenschaft)
    return obj


def lade_katalog(pfad: str | Path | None = None, *, roh: bool = False) -> dict:
    """Belagkatalog mit aufgelösten Datenbankverweisen; roh=True liefert die Datei wie gespeichert."""
    d = json.loads((Path(pfad) if pfad else KATALOG).read_text(encoding="utf-8"))
    return d if roh else katalog_aufloesen(d)


def lage_synthetisch(kopf: dict) -> bool:
    """Fiktiven Kartenbezug auch in älteren Beispielpaketen erkennen."""
    if kopf.get("lage_synthetisch") is True or kopf.get("name") == "legacy_hof_v08":
        return True
    # Kopien des alten Schulhofs können unter einem anderen Namen gespeichert sein.
    beispielquellen = (
        "legacy/klimacheck-v0.8/app/geometry.json (synthetischer Hof, kein realer Standort)",
        "Synthetische Geometrie aus `validation/palm/schulhof_synthetisch.py`.",
    )
    return any(isinstance(q, dict) and q.get("quelle") in beispielquellen
               for q in (kopf.get("quellen") or ()))


def lade_paket(ordner: str | Path) -> Standort:
    """Standortpaket aus Dateien lesen (braucht rasterio und geopandas)."""
    import rasterio
    o = Path(ordner)
    kopf = json.loads((o / "paket.json").read_text(encoding="utf-8"))

    bezug = {}

    def raster(name):
        with rasterio.open(o / name) as r:
            a = r.read(1).astype(float)
            t = r.transform
            drehung = kopf.get("drehung_grad", 0.0)
            soll = _affin(kopf["zelle_m"], float(drehung))
            if any(abs(x - y) > 1e-6 for x, y in zip((t.a, t.b, t.d, t.e), soll)):
                raise Meldung("msg.case_build.raster_grid_mismatch",
                              f"{name}: Raster passt nicht zu Zellgröße {kopf['zelle_m']} m und Drehung {drehung}°",
                              raster=name, cell_size_m=float(kopf["zelle_m"]), rotation_deg=float(drehung))
            epsg = r.crs.to_epsg() if r.crs is not None else None
            if epsg is not None and epsg != int(kopf["epsg"]):
                raise Meldung("msg.case_build.raster_crs_mismatch",
                              f"{name}: CRS EPSG:{epsg}, Paket verlangt EPSG:{kopf['epsg']}",
                              raster=name, epsg=epsg, expected_epsg=int(kopf["epsg"]))
            if not bezug:                                   # erstes Raster (Gebäudehöhe) ist der Bezug
                bezug.update(c=t.c, f=t.f, name=name)
            elif abs(t.c - bezug["c"]) > 1e-6 or abs(t.f - bezug["f"]) > 1e-6:
                raise Meldung("msg.case_build.raster_origin_mismatch",
                              f"{name}: Ursprung ({t.c}, {t.f}) weicht von {bezug['name']} "
                              f"({bezug['c']}, {bezug['f']}) ab; Raster wären gegeneinander verschoben",
                              raster=name, origin_x=t.c, origin_y=t.f, reference_raster=bezug["name"],
                              reference_origin_x=bezug["c"], reference_origin_y=bezug["f"])
            return a, t

    geb, t = raster("gebaeude_hoehe_m.tif")
    volumen = {}
    for attr, name in kronenvolumen.RASTER.items():
        if (o / name).is_file():
            with rasterio.open(o / name) as r:
                if (r.shape != geb.shape or r.crs is None or r.crs.to_epsg() != kopf["epsg"]
                        or not r.transform.almost_equals(t, precision=1e-6) or r.nodata is not None):
                    raise ValueError(f"{name}: Gitter, CRS oder NoData passt nicht zum Standortpaket")
                volumen[attr] = r.read()
    boden, _ = raster("boden_code.tif")
    herk, _ = raster("herkunft.tif")
    gel = raster("gelaende_m.tif")[0] if (o / "gelaende_m.tif").exists() else None
    vt = raster("veg_typ.tif")[0].astype(int) if (o / "veg_typ.tif").exists() else None
    vh = raster("veg_hoehe_m.tif")[0] if (o / "veg_hoehe_m.tif").exists() else None
    gt = raster("gebaeude_typ.tif")[0].astype(int) if (o / "gebaeude_typ.tif").exists() else None
    gr = {n: (raster(f"{n}.tif")[0] if (o / f"{n}.tif").exists() else None) for n in GRUEN}
    if gr["gruen_dach_art"] is not None:
        gr["gruen_dach_art"] = gr["gruen_dach_art"].astype(int)
    extra = {n: (raster(f"{n}.tif")[0] if (o / f"{n}.tif").exists() else None) for n in PAKET_RASTER}
    for n in PAKET_CODE_RASTER:
        if extra[n] is not None:
            extra[n] = extra[n].astype(int)
    mat = (json.loads((o / "materialien.json").read_text(encoding="utf-8"))
           if (o / "materialien.json").exists() else None)
    pfl = (json.loads((o / "pflanzen.json").read_text(encoding="utf-8"))["pflanzen"]
           if (o / "pflanzen.json").exists() else [])
    baeume: list[Baum] = []
    if (o / "baeume.gpkg").exists():
        import geopandas as gpd
        for _, z in gpd.read_file(o / "baeume.gpkg").iterrows():
            g = lambda k: (None if k not in z or z[k] is None or (isinstance(z[k], float) and np.isnan(z[k])) else z[k])
            baeume.append(Baum(z.geometry.x, z.geometry.y, g("hoehe_m"), g("kronenansatz_m"),
                               g("kronenradius_m"), g("dichteklasse"), str(g("herkunft") or "unbekannt"),
                               bool(g("auf_dach") or False)))
    dr = float(kopf.get("drehung_grad", 0.0))
    hoehe = geb.shape[0] * kopf["zelle_m"]                   # Ursprung = linke untere Ecke des Modellgitters
    x0, y0 = t.c - hoehe * np.sin(np.radians(dr)), t.f - hoehe * np.cos(np.radians(dr))
    return Standort(name=kopf["name"], breite=kopf["breite"], laenge=kopf["laenge"], epsg=kopf["epsg"],
                    x0=float(x0), y0=float(y0), zelle=kopf["zelle_m"], materialien=mat, drehung_grad=dr, **extra,
                    gebaeude_hoehe=geb, boden_code=boden.astype(int), herkunft=herk.astype(int),
                    baeume=baeume, gelaende=gel, katalog_version=str(kopf.get("katalog_version", "0.1")),
                    veg_typ=vt, veg_hoehe=vh, pflanzen=pfl, gebaeude_typ=gt,
                    kronen_dz_m=kopf.get("kronen_dz_m"), gelaende_ursprung_m_nhn=kopf.get("gelaende_ursprung_m_nhn"), **volumen, **gr)


def optionale_paketdateien() -> set[str]:
    """Dateien, die schreibe_paket nur schreibt, wenn der Standort sie hat."""
    return ({"gelaende_m.tif", "veg_typ.tif", "veg_hoehe_m.tif", "gebaeude_typ.tif", "materialien.json",
             "pflanzen.json", "baeume.gpkg"} | {f"{n}.tif" for n in GRUEN} | {f"{n}.tif" for n in PAKET_RASTER}
            | set(kronenvolumen.RASTER.values()))


def schreibe_paket(s: Standort, ordner: str | Path, kopf_extra: dict | None = None,
                   quellen: list[dict] | None = None, *, katalog: dict | None = None) -> Path:
    """Standort als Standortpaket schreiben (braucht rasterio). Gegenstück zu lade_paket.

    Vor dem Schreiben die Erfassungsregeln (erfassung_pruefen, creu 28.12.2026): abgelehnt wird nur, was gegenüber
    einem schon vorhandenen Paket im Zielordner neu ist; ein neues Paket wird ganz geprüft."""
    import datetime as _dt
    vorher = None
    if (Path(ordner) / "paket.json").exists():
        try:
            vorher = lade_paket(ordner)
        except Exception:                      # unlesbares altes Paket: alles als neu prüfen
            vorher = None
    erfassung_pruefen(s, katalog or lade_katalog(), vorher)

    import rasterio
    from rasterio.transform import from_origin
    o = Path(ordner)
    o.mkdir(parents=True, exist_ok=True)
    ny, nx = s.form
    from rasterio.transform import Affine
    dr = np.radians(s.drehung_grad)
    a, b, d, e = _affin(s.zelle, s.drehung_grad)
    tr = (from_origin(s.x0, s.y0 + ny * s.zelle, s.zelle, s.zelle) if not s.drehung_grad else
          Affine(a, b, s.x0 + ny * s.zelle * np.sin(dr), d, e, s.y0 + ny * s.zelle * np.cos(dr)))
    prof = dict(driver="GTiff", width=nx, height=ny, count=1, crs=f"EPSG:{s.epsg}", transform=tr,
                compress="deflate")
    raster = {"gebaeude_hoehe_m.tif": s.gebaeude_hoehe.astype("float32"),
              "boden_code.tif": s.boden_code.astype("uint16" if s.boden_code.max() > 255 else "uint8"),
              "herkunft.tif": s.herkunft.astype("uint8")}
    if s.gelaende is not None:
        raster["gelaende_m.tif"] = s.gelaende.astype("float32")
    if s.veg_typ is not None:
        raster["veg_typ.tif"] = s.veg_typ.astype("uint8")
        raster["veg_hoehe_m.tif"] = s.veg_hoehe.astype("float32")
    if s.gebaeude_typ is not None:
        raster["gebaeude_typ.tif"] = s.gebaeude_typ.astype("uint8")
    for n in GRUEN:
        if getattr(s, n) is not None:
            raster[f"{n}.tif"] = getattr(s, n).astype("uint8" if n == "gruen_dach_art" else "float32")
    for n in PAKET_RASTER:
        if getattr(s, n) is not None:
            raster[f"{n}.tif"] = getattr(s, n).astype("int32" if n in PAKET_CODE_RASTER else "float32")
    if s.materialien:
        (o / "materialien.json").write_text(json.dumps(s.materialien, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    for name, arr in raster.items():
        with rasterio.open(o / name, "w", dtype=arr.dtype, **prof) as r:
            r.write(arr, 1)
    for attr, name in kronenvolumen.RASTER.items():
        values = getattr(s, attr)
        if values is not None:
            with rasterio.open(o / name, "w", **dict(prof, count=len(values), dtype=values.dtype)) as r:
                r.write(values)
    if s.pflanzen:
        (o / "pflanzen.json").write_text(json.dumps({"pflanzen": s.pflanzen}, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    if s.baeume:
        import geopandas as gpd
        from shapely.geometry import Point
        gpd.GeoDataFrame({"hoehe_m": [b.hoehe for b in s.baeume],
                          "kronenansatz_m": [b.kronenansatz for b in s.baeume],
                          "kronenradius_m": [b.kronenradius for b in s.baeume],
                          "dichteklasse": [b.dichte for b in s.baeume],
                          "herkunft": [b.herkunft for b in s.baeume],
                          **({"auf_dach": [bool(b.auf_dach) for b in s.baeume]} if any(b.auf_dach for b in s.baeume)
                             else {})},
                         geometry=[Point(b.x, b.y) for b in s.baeume], crs=f"EPSG:{s.epsg}"
                         ).to_file(o / "baeume.gpkg", driver="GPKG")
    # Optionale Dateien eines früheren Stands entfernen, die dieser Standort nicht mehr hat; sonst liest
    # lade_paket sie als Altbestand wieder ein (Prüfbericht 14.11.2026, E9).
    geschrieben = set(raster) | ({"materialien.json"} if s.materialien else set()) \
        | {name for attr, name in kronenvolumen.RASTER.items() if getattr(s, attr) is not None} \
        | ({"pflanzen.json"} if s.pflanzen else set()) | ({"baeume.gpkg"} if s.baeume else set())
    for name in optionale_paketdateien() - geschrieben:
        (o / name).unlink(missing_ok=True)
    kopf = {"schema_version": "0.1", "name": s.name, "breite": s.breite, "laenge": s.laenge,
            "zeitzone": "Europe/Berlin", "epsg": s.epsg, "zelle_m": s.zelle, "spalten": nx, "zeilen": ny,
            "nordrichtung_grad": 0, "drehung_grad": s.drehung_grad,
            "zelle_3034": zelle_3034(*gebietsmitte_xy(s.x0, s.y0, s.zelle, nx, ny, s.drehung_grad), s.epsg),
            "hoehenbezug": "nur Höhen über Grund", "katalog_version": s.katalog_version,
            "erstellt": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
            "quellen": quellen or []}
    kopf.update(kopf_extra or {})
    if s.kronen_lad is not None:
        kopf["kronen_dz_m"] = s.kronen_dz_m
    if s.gelaende_ursprung_m_nhn is not None:
        kopf["gelaende_ursprung_m_nhn"] = s.gelaende_ursprung_m_nhn
    (o / "paket.json").write_text(json.dumps(kopf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return o
