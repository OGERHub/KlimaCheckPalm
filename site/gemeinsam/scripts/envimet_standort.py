#!/usr/bin/env python3
"""ENVI-met-Modell (INX) über die Parameterliste als Standortpaket (spec/standortpaket.md) schreiben.

    python3 envimet_standort.py <modell.inx> <Liste> [<Liste> ...] [--lage lage.json] [--ziel <ordner>]
                                [--bericht bericht.json] [--standardprofil 0200LO] [--name NAME]

Ohne --ziel wird nur gebaut und geprüft (core.standort.pruefe); --ziel braucht rasterio (hal2).
--lage: Ausgabe von envimet_lage.py (Drehung, Modellecke, EPSG der Referenz); ohne sie gelten
modelRotation und realworldLowerLeft der INX (beim Liebig-Modell 15,6 m daneben).

Regeln (Annahmen gekennzeichnet in envimet-adapter.md, Abschnitt Standortpaket):
- Raster in Kartenorientierung: Zeile 0 = Modell-Nordrand; x0/y0 = Modellecke i = 0, j = 0.
- Boden: je Kombination aus Bodenprofil und flächiger Pflanze ein Paket-Materialcode ab 101.
  Belag: PALM pavement_type 1 als Basistyp, Schichten, Albedo, Emissivität aus dem Profil; z0 PALM-Vorgabe des Typs.
  Natürlicher Boden ohne Pflanze: vegetation_type 1 (nackter Boden), Albedo des Profils.
  Mit flächiger Pflanze: deren vegetation_type und LAI, Albedo der Vegetationsklasse (Profil-Albedo nicht).
  Unter Hecken und Gehölzbeständen: Profil ohne Pflanze bzw. kurzes Gras (vegetation_type 3).
  Wasser: water_type 1 mit Emissivität des Profils, z0 PALM-Vorgabe. Albedo 0 im Profil heißt: keine Vorgabe.
  soil_type 2 als Basistyp; soil_pars kommen je Schicht aus der Liste.
  Zellen ohne Profilkennung erhalten wie 000000 das Standardprofil (Annahme).
- Hecken (lad_saeule): veg_typ 2, veg_hoehe, veg_lad nach Pocock. Gehölz: veg_typ 3, veg_lai, veg_hoehe.
- Gebäude: Höhe zTop; je WALL-Kennung ein Gebäudesatz (4 Schichten außen -> innen), Fensteranteil 0,
  außer das äußere Material transmittiert (Glas): Fensteranteil 1, transmissivitaet = Transmission,
  oder die Liste nennt Fensteranteil und Fenster_WALL: Fenster mit Schichten und Optik der Fensterwand.
- Dachbegrünung aus GREENING (gruen_dach, gruen_dach_art); Fassadenbegrünung wird nicht übertragen.
- PLANT3D -> pflanzen.json in Weltkoordinaten des Pakets.
- Lage in WGS 84 / UTM 32N (EPSG:32632, INX ohne --lage) wird als ETRS89 / UTM 32N (EPSG:25832)
  geschrieben, mit unveränderten Zahlen: EPSG-Transformation 1149 (ETRS89 to WGS 84 (1)) hat
  Verschiebung null und Genauigkeit 1 m; beide Abbildungen sind UTM-Zone 32 mit gleichen Parametern.
  So passen alle Pakete zu den Geobasisdaten der Länder (EPSG:25832). Der Bericht nennt die Umstellung.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

# WGS 84 / UTM-Zone -> ETRS89 / UTM-Zone (EPSG 1149, Nulltransformation, 1 m); nur Zone 32 (Deutschland West)
NACH_ETRS89 = {32632: 25832}

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[2]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(REPO / "core"))
import envimet_inx  # noqa: E402
import envimet_parameter as ep  # noqa: E402
from klimacheck_core.standort import Standort, lade_katalog, modell_zu_welt, pruefe  # noqa: E402

CODE_START = 101
KLARTEXT = HIER / "envimet_klartext.csv"          # deutsche Namen für Karte und Legende (nur Anzeige)


def klartext(liste, pfad: Path = KLARTEXT) -> callable:
    """(Klasse, Kennung) -> Anzeigename: Klartexttabelle, sonst Beschreibung der Parameterliste, sonst Kennung."""
    import csv
    t = {}
    if pfad.exists():
        with pfad.open(encoding="utf-8") as f:
            t = {(r["Klasse"], r["Kennung"]): r["Klartext"] for r in csv.DictReader(f)}

    def name(klasse: str, kennung: str) -> str:
        if (klasse, kennung) in t:
            return t[(klasse, kennung)]
        e = liste.get((klasse, kennung))
        return (e.name if e is not None and e.name else f"{klasse}/{kennung}")
    return name
PAVEMENT_BASIS, BODEN_NACKT, GRAS_KURZ, WASSER_BASIS, SOIL_BASIS = 1, 1, 3, 1, 2


def _karte(feld: np.ndarray) -> np.ndarray:
    """ENVI-met Feld[j, i] (j = 0 Süd) -> Kartenorientierung [zeile, spalte] (Zeile 0 Nord)."""
    return np.ascontiguousarray(np.flipud(feld))


def _wert(palm: dict, feld: str, idx: int):
    return palm.get(f"{feld}[{idx}]")


def bodensatz(profil: dict, pflanze: dict | None, unter: str | None, warn: list[str], name=None) -> dict:
    """Paket-Bodensatz (spec/standortpaket.md, materialien.boden) aus PROFILE- und PLANT-Satz."""
    name = name or (lambda k, n: f"{k}/{n}")
    anzeige = name("PROFILE", profil["kennung"]) + (f" + {name('PLANT', pflanze['kennung'])}" if pflanze else
                                                     " unter Gehölz" if unter else "")
    art = profil["flaechenart"]
    p = profil["palm"]
    alb = _wert(p, *ep.ALBEDO)
    alb = None if not alb else float(alb)
    z0 = _wert(p, *ep.ZIEL[art]["z0"]); em = _wert(p, *ep.ZIEL[art]["emissivity"])   # z0: None = PALM-Vorgabe des Typs
    # Emissivität des Profils ist die des Bodens. Für Wasser und bewachsene Flächen gilt PALMs Wert des Typs
    # (water_pars/vegetation_pars, land_surface_model_mod.f90: Wasser 0,95, Vegetation 0,94–0,97).
    em_profil = em
    if art == "water" or (art == "vegetation" and (pflanze or unter == ep.GEHOELZ)):
        em = None
    sz = {"art": art, "name": anzeige, "herkunft": f"ENVI-met PROFILE/{profil['kennung']}", "z0": z0, "emissivity": em}
    if em is None and em_profil is not None:
        sz["emissivity_envimet"] = em_profil
    if art == "water":
        sz.update(water_type=WASSER_BASIS, albedo=alb)
        if pflanze:
            warn.append(f"PLANT/{pflanze['kennung']} auf Wasser PROFILE/{profil['kennung']}: Pflanze nicht übertragen")
        if unter:
            warn.append(f"Gehölzbestand über Wasser PROFILE/{profil['kennung']}: Bestand übertragen, Boden bleibt Wasser")
        return sz
    sz["schichten"] = [{k: v for k, v in lg.items() if k not in ("oben", "unten", "envimet", "anteil_belag", "soil")}
                       for lg in profil["palm_boden"]]
    if art == "pavement":
        sz.update(pavement_type=PAVEMENT_BASIS, albedo=alb, soil_type=SOIL_BASIS)
        if pflanze:
            warn.append(f"PLANT/{pflanze['kennung']} auf Belag PROFILE/{profil['kennung']}: Pflanze nicht übertragen")
        return sz
    sz["soil_type"] = SOIL_BASIS
    if pflanze:
        sz.update(vegetation_type=pflanze["vegetation_type"], lai=pflanze["palm"]["vegetation_pars[1]"], albedo=None,
                  herkunft=sz["herkunft"] + f" + PLANT/{pflanze['kennung']}")
    elif unter == ep.GEHOELZ:
        sz.update(vegetation_type=GRAS_KURZ, albedo=None, herkunft=sz["herkunft"] + " unter Gehölz (kurzes Gras, Annahme)")
    else:
        sz.update(vegetation_type=BODEN_NACKT, albedo=alb)
    return sz


def _schichten(p: dict) -> list[dict]:
    return [{"material": s["material"], "dicke": s["dicke"], "lambda": s["lambda"], "rho_c": s["rho_c"]}
            for s in p["schichten"]]


def gebaeudesatz(w: dict, saetze: dict | None = None, name=None) -> dict:
    """Gebäudesatz aus WALL-Satz. Transmittierendes Außenmaterial: ganz Fenster (Glasdach).
    Fensteranteil aus der Liste (Fenster_WALL). Fensterflächen bekommen PALMs Fenster des building_type
    (fenster_palm_vorgabe): Eine ENVI-met-Glaswand ist massives Glas ohne Scheibenzwischenraum
    (z. B. 0200G1: 3 cm, λ 1, Transmission 0,9), PALMs Fenster eine wirksame Verglasung (building_type 5:
    8 cm, λ 0,19, Transmissivität 0,65, Albedotyp 37, Emissivität 0,87; urban_surface_mod.f90). Die
    ENVI-met-Fensterwand bleibt als Angabe in fenster_envimet."""
    p = w["palm"]
    glas = float(p.get("transmission") or 0.0) > 0
    sz = {"name": (name or (lambda k, n: f"{k}/{n}"))("WALL", w["kennung"]),
          "herkunft": f"ENVI-met WALL/{w['kennung']}", "albedo": float(p["albedo"]), "emissivity": float(p["emissivity"]),
          "z0": float(p["z0"]), "fenster": 1.0 if glas else 0.0, "schichten": _schichten(p)}
    if glas:
        sz.update(fenster_palm_vorgabe=True,
                  fenster_envimet={"wand": w["kennung"], "transmission": float(p["transmission"]),
                                   "albedo": float(p["albedo"]), "emissivity": float(p["emissivity"])},
                  herkunft=sz["herkunft"] + " (Glas: ganz Fenster, PALM-Fenster des building_type)")
    elif p.get("fenster"):
        fw = (saetze or {}).get(f"WALL/{p['fenster_wand']}")
        if fw is None:
            raise ValueError(f"WALL/{w['kennung']}: Fensterwand WALL/{p['fenster_wand']} nicht übersetzt")
        q = fw["palm"]
        sz.update(fenster=float(p["fenster"]), fenster_palm_vorgabe=True,
                  fenster_envimet={"wand": p["fenster_wand"], "transmission": float(q["transmission"]),
                                   "albedo": float(q["albedo"]), "emissivity": float(q["emissivity"])},
                  herkunft=sz["herkunft"] + f", Fenster {p['fenster']:.0%} (PALM-Fenster des building_type; "
                                            f"ENVI-met WALL/{p['fenster_wand']} nicht übertragen)")
    return sz


def baue(inx: Path, listen: list[Path], lage: dict | None = None,
         standardprofil: str = ep.STANDARDPROFIL) -> tuple[Standort, dict]:
    m = envimet_inx.lies(inx)
    kenn = ep.platzhalter_aufloesen(m.kennungen(), standardprofil)
    liste = ep.lies_listen(listen)
    erg = ep.uebersetze(kenn, liste, m.wandverwendung())
    nm = klartext(liste)
    if erg.luecken:
        raise ValueError("Übersetzung unvollständig:\n  " + "\n  ".join(erg.luecken))
    S = erg.saetze
    warn: list[str] = []
    ny, nx = m.ny, m.nx
    nr = m.raster.get("buildingNr", np.zeros((ny, nx), int))
    ztop = m.raster.get("zTop", np.zeros((ny, nx)))
    geb = (nr > 0) & (ztop > 0)
    if np.any((nr > 0) & ~(ztop > 0)):
        warn.append(f"{int(np.sum((nr > 0) & ~(ztop > 0)))} Gebäudezellen mit zTop 0, als frei behandelt")
    zb = m.raster.get("zBottom")
    if zb is not None and np.any(geb & (zb > 0)):
        warn.append(f"{int(np.sum(geb & (zb > 0)))} Gebäudezellen mit zBottom > 0 (Überhang), bis zum Boden gefüllt")

    # Boden und Säulenpflanzen
    prof = m.raster["ID_soilprofile"].astype(object)
    leer = (prof == "") & ~geb
    if leer.any():
        warn.append(f"{int(leer.sum())} freie Zellen ohne Bodenprofil, als Standardprofil {standardprofil} (Annahme)")
    prof = np.where((prof == ep.PLATZHALTER_PROFIL) | (prof == ""), standardprofil, prof)
    ids = m.raster.get("ID_plants1D", np.full((ny, nx), "", object))
    boden_code = np.zeros((ny, nx), np.int32)
    veg_typ = np.zeros((ny, nx), np.uint8); veg_hoehe = np.zeros((ny, nx)); veg_lai = np.zeros((ny, nx))
    lad, hh, hecken = ep.hecken_lad(m, S)
    codes: dict[tuple[str, str], int] = {}
    boden: dict[str, dict] = {}
    for j in range(ny):
        for i in range(nx):
            if geb[j, i]:
                continue
            pk = prof[j, i]
            ps = S[f"PROFILE/{pk}"]
            pid = ids[j, i] or ""
            pfl = S.get(f"PLANT/{pid}") if pid else None
            unter, flach = None, None
            if pfl is not None:
                d = pfl.get("darstellung")
                if d == "flaechig":
                    flach = pfl
                elif d == "lad_saeule":
                    veg_typ[j, i], veg_hoehe[j, i] = 2, hh[j, i]
                elif d == "vegetationsflaeche":
                    veg_typ[j, i], veg_hoehe[j, i], veg_lai[j, i] = 3, pfl["palm"]["vegetation_height"], pfl["palm"]["lai"]
                    unter = ep.GEHOELZ
            key = (pk, flach["kennung"] if flach else (unter or ""))
            if key not in codes:
                codes[key] = CODE_START + len(codes)
                boden[str(codes[key])] = bodensatz(ps, flach, unter, warn, nm)
            boden_code[j, i] = codes[key]
    # Gebäude
    wand = np.zeros((ny, nx), np.int32); dach = np.zeros((ny, nx), np.int32)
    gruen = np.zeros((ny, nx)); gruen_art = np.zeros((ny, nx), np.uint8)
    wcodes: dict[str, int] = {}
    gebaeude: dict[str, dict] = {}
    ohne_fassade = set()
    for n in sorted(set(np.unique(nr[geb]).tolist())):
        g = m.gebaeude.get(n, {})
        sel = geb & (nr == n)
        for raster, feld, vorgabe in ((wand, "wand", "commonWallMaterial"), (dach, "dach", "commonRoofMaterial")):
            k = g.get(feld) or m.vorgaben.get(vorgabe, "")
            if k not in wcodes:
                wcodes[k] = len(wcodes) + 1
                gebaeude[str(wcodes[k])] = gebaeudesatz(S[f"WALL/{k}"], S, nm)
            raster[sel] = wcodes[k]
        if g.get("dachgruen"):
            gs = S[f"GREENING/{g['dachgruen']}"]["palm"]
            gruen[sel], gruen_art[sel] = gs["gruen_dach"], gs["gruen_dach_art"]
        if g.get("fassadengruen"):
            ohne_fassade.add(g["fassadengruen"])
    if ohne_fassade:
        warn.append(f"Fassadenbegrünung nicht übertragen: {sorted(ohne_fassade)}")
    # Lage und Bäume
    x0, y0, dreh, epsg = m.x0, m.y0, m.rotation, m.epsg
    if lage:
        x0, y0, dreh = lage["x0"], lage["y0"], lage["drehung_grad"]
        epsg = lage.get("epsg_referenz") or epsg
    umgestellt = None
    if int(epsg) in NACH_ETRS89:
        umgestellt, epsg = int(epsg), NACH_ETRS89[int(epsg)]
        warn.append(f"EPSG {umgestellt} als EPSG {epsg} geschrieben (Nulltransformation EPSG 1149, Genauigkeit 1 m)")
    s = Standort(name=m.ort or inx.stem, breite=m.breite, laenge=m.laenge, epsg=int(epsg), x0=float(x0), y0=float(y0),
                 zelle=float(m.dx), gebaeude_hoehe=_karte(np.where(geb, ztop, 0.0)), boden_code=_karte(boden_code),
                 herkunft=np.full((ny, nx), 2, np.uint8), katalog_version=lade_katalog()["katalog_version"],
                 drehung_grad=float(dreh), materialien={"boden": boden, "gebaeude": gebaeude},
                 wand_code=_karte(wand), dach_code=_karte(dach))
    if m.dx != m.dy:
        raise ValueError(f"dx {m.dx} ≠ dy {m.dy}: Standortpaket verlangt quadratische Zellen")
    if "terrainheight" in m.raster and np.any(m.raster["terrainheight"] != 0):
        s.gelaende = _karte(m.raster["terrainheight"].astype(float))
    if np.any(veg_typ):
        s.veg_typ, s.veg_hoehe = _karte(veg_typ), _karte(veg_hoehe)
        s.veg_lad = _karte(np.where(veg_typ == 2, lad, 0.0))
        if np.any(veg_typ == 3):
            s.veg_lai = _karte(veg_lai)
    if np.any(gruen > 0):
        s.gruen_dach, s.gruen_dach_art = _karte(gruen), _karte(gruen_art)
    for b in ep.palm_baeume(m, S):
        x, y = modell_zu_welt(s, b["x"], b["y"])
        s.pflanzen.append(dict(b, x=float(x), y=float(y)))
    bericht = {"inx": inx.name, "gitter": [nx, ny], "zelle_m": m.dx, "epsg": s.epsg, "x0": s.x0, "y0": s.y0,
               "drehung_grad": s.drehung_grad, "lage": "envimet_lage" if lage else "INX realworldLowerLeft",
               "epsg_inx": umgestellt,
               "bodensaetze": {str(v): f"{k[0]}+{k[1]}" if k[1] else k[0] for k, v in codes.items()},
               "gebaeudesaetze": {str(v): k for k, v in wcodes.items()},
               "zellen": {"gebaeude": int(geb.sum()), "hecke": int((veg_typ == 2).sum()), "gehoelz": int((veg_typ == 3).sum())},
               "baeume": len(s.pflanzen), "hecken": hecken, "warnungen": list(dict.fromkeys(warn + erg.warnungen)),
               "korrekturen": len(erg.korrekturen)}
    return s, bericht


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("inx", type=Path)
    a.add_argument("listen", type=Path, nargs="+")
    a.add_argument("--lage", type=Path)
    a.add_argument("--ziel", type=Path)
    a.add_argument("--bericht", type=Path)
    a.add_argument("--standardprofil", default=ep.STANDARDPROFIL)
    a.add_argument("--name", help="Paketname (paket.json); sonst locationName der INX")
    o = a.parse_args(argv)
    lage = json.loads(o.lage.read_text(encoding="utf-8")) if o.lage else None
    s, b = baue(o.inx, o.listen, lage, o.standardprofil)
    if o.name:
        s.name = o.name
    befunde = pruefe(s, lade_katalog())
    b["befunde"] = befunde
    print(f"{o.inx.name}: {b['gitter'][0]}×{b['gitter'][1]} Zellen à {b['zelle_m']} m, EPSG {b['epsg']}, "
          f"Ursprung {s.x0:.2f} {s.y0:.2f} ({b['lage']}), Drehung {s.drehung_grad:.2f}°")
    print(f"Bodensätze {len(b['bodensaetze'])}, Gebäudesätze {len(b['gebaeudesaetze'])}, Zellen {b['zellen']}, "
          f"Bäume {b['baeume']}")
    for w in b["warnungen"]:
        print("  Warnung:", w)
    for f in befunde:
        print("  BEFUND:", f)
    if o.bericht:
        o.bericht.write_text(json.dumps(b, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    if befunde:
        return 1
    if o.ziel:
        from klimacheck_core.standort import schreibe_paket
        schreibe_paket(s, o.ziel, {"quelle": f"ENVI-met {o.inx.name}", "werkzeug": "envimet_standort.py"})
        print("geschrieben:", o.ziel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
