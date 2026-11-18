#!/usr/bin/env python3
"""Oberflächenwerte der Beläge aus dem PALM-Quelltext lesen (nur Zahlen, kein Code) und als
web/klimacheck_web/materialien_palm.json für die Erklärung der Beläge in der Oberfläche schreiben.

Gelesen werden die Tabellen in land_surface_model_mod.f90 (pavement_pars,
pavement_subsurface_pars_1/_2, vegetation_pars, water_pars) und radiation_model_mod.f90
(albedo_pars, Spalte breitbandig). Je Material des KlimaCheck-Katalogs (palm-Zuordnung) entstehen:
Albedo, Emissivität, Rauigkeit z0; bei Belägen Wärmeleitfähigkeit und Wärmespeicher der obersten
Schicht (0–1 cm) und Schichtaufbau; bei Vegetation LAI, Bedeckungsgrad, kleinster Bestandeswiderstand
und Wärmeleitung der Blatt-/Streuschicht; bei Vegetation und offenem Boden die Bodenart (soil_pars:
Porenraum, Feldkapazität, Welkepunkt, Restwasser) und die Konstanten, aus denen PALM Wärmeleitung und
Wärmespeicher des Bodens je nach Feuchte berechnet; bei Wasser nur Albedo und Emissivität.

Aufruf (nach einem PALM-Update erneut):
  python3 scripts/palm_materialwerte.py [--palm ~/dev/_palm_src/palm_model_system-master]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GRENZEN = [0.01, 0.03, 0.07, 0.13, 0.27, 0.53, 1.07, 2.93]   # Summe dz_soil_default, PALM 25.10.1 [m]
KATALOG = REPO / "core" / "klimacheck_core" / "materialkatalog_v0_1.json"
ZIEL = REPO / "web" / "klimacheck_web" / "materialien_palm.json"


def tabelle(text: str, name: str) -> tuple[list[list[float]], int]:
    """Zeilen einer RESHAPE-Tabelle 'name = RESHAPE( (/ … /), (/ n, m /) )' und ihre Startzeile."""
    m = re.search(rf"::\s*{name}\s*=\s*RESHAPE\(\s*\(/(.*?)/\)\s*,\s*\(/\s*(\d+)\s*,\s*(\d+)\s*/\)", text, re.S)
    if not m:
        raise SystemExit(f"Tabelle {name} nicht gefunden")
    zeile = text[: m.start()].count("\n") + 1
    rumpf = re.sub(r"!.*", "", m.group(1))                      # Kommentare
    zahlen = [float(z.replace("_wp", "").replace("E", "e")) for z in re.findall(r"[-0-9.]+(?:E[-+]?\d+)?_wp", rumpf)]
    n, k = int(m.group(2)), int(m.group(3))
    if len(zahlen) != n * k:
        raise SystemExit(f"{name}: {len(zahlen)} Zahlen statt {n} × {k}")
    return [zahlen[i * n:(i + 1) * n] for i in range(k)], zeile


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--palm", default=str(Path.home() / "dev/_palm_src/palm_model_system-master"))
    a = ap.parse_args()
    src = Path(a.palm).expanduser() / "packages/palm/model/src"
    version = (Path(a.palm).expanduser() / "VERSION").read_text().strip()
    lsm = (src / "land_surface_model_mod.f90").read_text(errors="replace")
    rad = (src / "radiation_model_mod.f90").read_text(errors="replace")
    pav, z_pav = tabelle(lsm, "pavement_pars")                 # z0, z0h, albedo_type, emissivity
    lam, z_lam = tabelle(lsm, "pavement_subsurface_pars_1")    # W/m/K je Schicht
    rho, z_rho = tabelle(lsm, "pavement_subsurface_pars_2")    # J/m3/K je Schicht
    veg, z_veg = tabelle(lsm, "vegetation_pars")               # r_c_min, lai, c_veg, g_d, z0, z0h, …, albedo_type (10), emis (11)
    wat, z_wat = tabelle(lsm, "water_pars")                    # temp, z0, z0h, lambda_s, lambda_u, albedo_type (5), emis (6)
    alb, z_alb = tabelle(rad, "albedo_pars")                   # bb, lw, sw, uv
    soi, z_soi = tabelle(lsm, "soil_pars")                     # alpha_vg, l_vg, n_vg, gamma_w_sat, m_sat, m_fc, m_wilt, m_res
    konst = {}
    for n in ("lambda_h_dry", "lambda_h_sm", "lambda_h_water", "rho_c_soil", "rho_c_water"):
        m = re.search(rf"::\s*{n}\s*=\s*([-0-9.E+]+)_wp", lsm)
        if not m:
            raise SystemExit(f"Konstante {n} nicht gefunden")
        konst[n] = float(m.group(1))
    kat = json.loads(KATALOG.read_text(encoding="utf-8"))
    aus = {}
    for code, m in kat["materialien"].items():
        p = m["palm"]
        if "pavement_type" in p:
            t = p["pavement_type"]; r = pav[t - 1]
            w = {"art": "belag", "albedo": alb[int(r[2]) - 1][0], "emissivitaet": r[3], "z0_m": r[0],
                 "waermeleitung_w_mk": lam[t - 1][0], "waermespeicher_mj_m3k": round(rho[t - 1][0] / 1e6, 2),
                 # Schichtaufbau bis 3 m (Grenzen wie die Kopfzeile der Tabelle); 9999999.9 = Boden darunter
                 "schichten": [{"bis_m": GRENZEN[k], "waermeleitung_w_mk": lam[t - 1][k],
                                "waermespeicher_mj_m3k": round(rho[t - 1][k] / 1e6, 2)}
                               for k in range(8) if lam[t - 1][k] < 9e6 and rho[t - 1][k] < 9e6]}
        elif "vegetation_type" in p:
            t = p["vegetation_type"]; r = veg[t - 1]
            at = int((m.get("palm_pars") or {}).get("vegetation_pars", {}).get("10", r[10]))   # Katalog überschreibt
            w = {"art": "boden" if t == 1 else "vegetation", "albedo": alb[at - 1][0], "emissivitaet": r[11],
                 "albedo_eigen": at != int(r[10]),
                 "z0_m": r[4], "lai": r[1], "bedeckung": r[2],
                 "r_c_min_s_m": r[0], "waermeleitung_decke_w_m2k": r[6]}
            st = p.get("soil_type", 2); b = soi[st - 1]
            w["boden"] = {"soil_type": st, "porenraum": b[4], "feldkapazitaet": b[5], "welkepunkt": b[6], "restwasser": b[7]}
        else:
            t = p["water_type"]; r = wat[t - 1]
            w = {"art": "wasser", "albedo": alb[int(r[5]) - 1][0], "emissivitaet": r[6], "z0_m": r[1]}
        albedo = (m.get("palm_pars") or {}).get("albedo_pars", {}).get("0")
        if albedo is not None:
            w["albedo"] = float(albedo)
            w["albedo_eigen"] = True
        if m.get("hinweis"):
            w["hinweis"] = m["hinweis"]
        aus[m["name"]] = dict(w, palm_name=m["palm_name"])
    ZIEL.write_text(json.dumps({
        "quelle": f"PALM {version}: land_surface_model_mod.f90 (pavement_pars Z. {z_pav}, pavement_subsurface_pars_1 "
                  f"Z. {z_lam}, _2 Z. {z_rho}, vegetation_pars Z. {z_veg}, water_pars Z. {z_wat}, soil_pars Z. {z_soi}), radiation_model_mod.f90 "
                  f"(albedo_pars Z. {z_alb}, breitbandig, Sonne 60° nach Briegleb 1992); Belag: oberste Schicht 0–1 cm. "
                  f"Erzeugt mit scripts/palm_materialwerte.py",
        "boden_konstanten": konst,
        "boden_formel": "rho_c = rho_c_soil*(1-m_sat) + rho_c_water*m; lambda_sat = lambda_h_sm**(1-m_sat) * "
                        "lambda_h_water**m; ke = 1 + log10(max(0.1, m/m_sat)); lambda = ke*(lambda_sat-lambda_h_dry) + "
                        "lambda_h_dry (land_surface_model_mod.f90, Bodenschichten)",
        "materialien": aus}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("geschrieben:", ZIEL, len(aus), "Materialien")


if __name__ == "__main__":
    main()
