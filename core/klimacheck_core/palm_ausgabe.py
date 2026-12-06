"""PALM-Ausgabekatalog: welche Größen ein LES-Lauf speichert (Entwurf zu ADR 0006, Festlegung 06.12.2026).

Zwei Auswahlen:
  standard  Stadtklima: Strömung und Thermik in 3D, maximale Vegetation (alle pcm_*-Größen und die Strahlung in
            den Kronen), Hitze und Mensch (mittlere Strahlungstemperatur, Biometeorologie), Bodenanbindung
            (t_soil, m_soil, Landoberflächenflüsse) und alle Boden-, Dach- und Wandflächen über das
            Oberflächenmodul (surface_data_output). Vorgabe-Ausgabeintervall 30 min.
  alles     zusätzlich alles, was PALM 25.10.1 mit dieser Modellkonfiguration ausgeben kann: alle
            Flussprodukte, RTM- und USM-Größen je Richtung als 3D-Felder, weitere Diagnosen.

Namen und Bedingungen aus dem PALM-Quelltext 25.10.1 (Prüfroutinen): check_parameters.f90 (Atmosphäre,
Oberflächen-Schnitte mit *), diagnostic_output_quantities_mod.f90 (doq_check_data_output),
plant_canopy_model_mod.f90 (pcm_check_data_output; pcm_lad und pcm_bad ohne Zeitmittel, PCM0002),
radiation_model_mod.f90 (radiation_check_data_output; Richtungen dirname Z. 814; rad_*_hr nur mit rrtmg),
urban_surface_mod.f90 (usm_check_data_output, varlist1/varlist2), land_surface_model_mod.f90,
biometeorology_mod.f90, surface_data_output_mod.f90 (Chemie-, Wolken-, Ozean- und Indoor-Größen
ausgenommen). Ob PALM eine Größe mit der jeweiligen Fallkonfiguration annimmt, prüft
validation/palm/ausgabe_test.sh; abgelehnte Größen werden hier mit Grund nachgetragen.
"""
from __future__ import annotations

RICHTUNGEN = ("_up", "_down", "_south", "_north", "_west", "_east")

# 3D-Volumen
# qv nur mit bulk_cloud_model (PAC0121, Ausgabetest 06.12.2026); ohne Wolkenphysik ist q der Wasserdampf.
ATMOSPHAERE = ("u", "v", "w", "theta", "q", "thetav", "e", "p", "ta", "hr", "wspeed", "wdir")
FLUSSPRODUKTE_STANDARD = ("wtheta_product", "wq_product", "uu_product", "vv_product", "ww_product")
FLUSSPRODUKTE_ALLES = ("uv_product", "uw_product", "vu_product", "vw_product", "wu_product", "wv_product")
DIAGNOSE_ALLES = ("rh", "ti")
BODEN = ("t_soil", "m_soil")
# pcm_* nur mit aktivem Pflanzenmodell: ohne Kronenzellen entfernt fall_bauen &plant_canopy_parameters, dann
# lehnt PALM sie ab (PAC0133 „illegal value“, Ausgabetest 06.12.2026 an HumF ohne Bäume).
VEGETATION = ("pcm_lad", "pcm_bad", "pcm_heatrate", "pcm_heatflux", "pcm_transpirationrate",
              "pcm_transpirationvolume", "pcm_transpirationvolume_pot", "pcm_latentrate", "pcm_latentflux")
STRAHLUNG_KRONEN = ("rtm_rad_pc_insw", "rtm_rad_pc_inlw", "rtm_rad_pc_inswdir", "rtm_rad_pc_inswdif",
                    "rtm_rad_pc_inswref", "rtm_rad_pc_sw_in", "rtm_rad_pc_sw_dir", "rtm_rad_pc_sw_dif",
                    "rtm_rad_vol_sw")
# rtm_mrt* verlangen mrt_nlevels > 0 (RAD0006); der Fallbau setzt dafür dieselbe MRT-Ebene wie die
# Oberflächenrechnung (mrt_nlevels = 1, mrt_minlevel = Zelle mit 1,1 m über Grund, fall_bauen.mrt_ebene).
HITZE = ("rtm_mrt", "rtm_mrt_sw", "rtm_mrt_lw", "bio_mrt")
# PALM-Schatten und Sonnenstunden der Weboberfläche (ergebnisse.py) lesen dieses Richtungsfeld
SCHATTEN = ("rtm_rad_inswdir_up",)
RTM_RICHTUNG = ("rtm_rad_net", "rtm_rad_insw", "rtm_rad_inlw", "rtm_rad_inswdir", "rtm_rad_inswdif",
                "rtm_rad_inswref", "rtm_rad_inlwdif", "rtm_rad_inlwref", "rtm_rad_outsw", "rtm_rad_outlw",
                "rtm_rad_ressw", "rtm_rad_reslw", "rtm_surfalb", "rtm_surfemis")
# rtm_svf_<d>_<i>_<j>_<k> und rtm_dif_<d>_<i>_<j>_<k> gelten je Flächenpaar (output_quantities.yml), keine Felder.
# urban_surface_mod.f90 usm_check_data_output: varlist1 je Richtung; varlist2 je Wandschicht l = nzb_wall..nzt_wall
# (0..3, Z. 292–293) und Richtung als <name>_<l>_<richtung>. usm_swc steht in keiner der Listen.
USM_RICHTUNG = ("usm_wshf", "usm_wghf", "usm_wghf_window", "usm_wghf_green", "usm_iwghf", "usm_iwghf_window",
                "usm_surfz", "usm_surfwintrans", "usm_surfcat", "usm_t_surf_wall", "usm_t_surf_window",
                "usm_t_surf_green", "usm_t_green", "usm_qsws")
USM_SCHICHTEN = ("usm_t_wall", "usm_t_window", "usm_t_green")
WANDSCHICHTEN = range(0, 4)

# Horizontalschnitte (section_xy) und Oberflächenwerte als Schnitt (*)
SCHNITT_LUFT = ("u", "v", "w", "theta", "q")
OBERFLAECHE_XY = ("tsurf*", "shf*", "qsws*", "ghf*", "rad_net*", "us*", "t*", "ol*", "r_a*", "z0*", "qsurf*",
                  "c_liq*", "c_soil*", "c_veg*", "lai*", "m_liq*", "qsws_liq*", "qsws_soil*", "qsws_veg*", "r_s*",
                  "bio_mrt*", "bio_utci*", "bio_perct*", "bio_pet*",
                  "theta_2m*", "ta_2m*", "qv_2m*", "wspeed_10m*", "wdir_10m*")
OBERFLAECHE_XY_ALLES = ("z0h*", "z0q*", "rad_sw_in*", "rad_sw_out*", "rad_lw_in*", "rad_lw_out*")

# Oberflächenmodul: jede Boden-, Dach- und Wandfläche (OUTPUT/<fall>_surf*.nc). qsws_liq, qsws_soil, qsws_veg
# „not yet implemented in the surface output“ (SDO0007, surface_data_output_mod.f90 Z. 3293–3296, Ausgabetest
# 06.12.2026); sie stehen als Schnitt (qsws_liq*_xy …) in der Auswahl.
FLAECHEN = ("shf", "qsws", "ghf", "rad_net", "rad_sw_in", "rad_sw_out", "rad_sw_dir", "rad_sw_dif", "rad_sw_ref",
            "rad_sw_res", "rad_lw_in", "rad_lw_out", "rad_lw_dif", "rad_lw_ref", "rad_lw_res", "theta_surface",
            "thetav_surface", "ts", "theta1", "thetav1", "q_surface", "qs", "qv1", "r_a", "r_canopy", "r_soil", "r_s", "us", "uvw1", "usws", "vsws", "ol", "z0", "z0h", "z0q",
            "albedo", "emissivity")

# Ohne Zeitmittel: statische Größen (pcm: PCM0002) und Geometrie
OHNE_MITTEL = {"pcm_lad", "pcm_bad", "albedo", "emissivity"}

AUSWAHLEN = ("standard", "alles")
INTERVALL_VORGABE_S = 1800.0


def auswahl(name: str = "standard", *, pflanzen: bool = True) -> dict[str, list[str]]:
    """Größen je Ausgabeform: 3d (Volumen), xy (Schnitte), flaechen (Oberflächenmodul).

    pflanzen: Fall mit aktivem Pflanzenmodell (Kronenzellen); sonst ohne pcm_*-Größen."""
    if name not in AUSWAHLEN:
        raise ValueError(f"Ausgabeauswahl {name!r} unbekannt")
    d3 = [*ATMOSPHAERE, *FLUSSPRODUKTE_STANDARD, *BODEN, *(VEGETATION if pflanzen else ()), *STRAHLUNG_KRONEN,
          *HITZE, *SCHATTEN]
    xy = [*(f"{g}_xy" for g in SCHNITT_LUFT), *(f"{g}_xy" for g in OBERFLAECHE_XY)]
    if name == "alles":
        d3 += [*FLUSSPRODUKTE_ALLES, *DIAGNOSE_ALLES,
               *(f"{g}{r}" for g in (*RTM_RICHTUNG, *USM_RICHTUNG) for r in RICHTUNGEN
                 if f"{g}{r}" not in SCHATTEN),
               *(f"{g}_{k}{r}" for g in USM_SCHICHTEN for k in WANDSCHICHTEN for r in RICHTUNGEN)]
        xy += [f"{g}_xy" for g in OBERFLAECHE_XY_ALLES]
    return {"3d": list(dict.fromkeys(d3)), "xy": list(dict.fromkeys(xy)), "flaechen": list(FLAECHEN)}


# PALM nimmt höchstens 500 Einträge in data_output (modules.f90 Z. 609, DIMENSION(500)). „alles“ mit Zeitmitteln
# für jede Größe wären 540; die Richtungsfelder (RTM, USM) erhalten deshalb nur Momentanwerte. Ihre Flüsse stehen
# im Oberflächenmodul auch als Zeitmittel.
DATA_OUTPUT_MAX = 500


def richtungsfeld(name: str) -> bool:
    return name not in SCHATTEN and name.startswith(("rtm_", "usm_")) and name.endswith(RICHTUNGEN)


def mittelbar(name: str) -> bool:
    return name.removesuffix("_xy") not in OHNE_MITTEL and not richtungsfeld(name)


def data_output(a: dict[str, list[str]], mittel: bool = True) -> list[str]:
    """Einträge für data_output: Momentanwerte und, wo erlaubt, Zeitmittel (_av)."""
    aus = []
    for g in (*a["xy"], *a["3d"]):
        aus.append(g)
        if mittel and mittelbar(g):
            aus.append(f"{g}_av")
    if len(aus) > DATA_OUTPUT_MAX:
        raise ValueError(f"data_output: {len(aus)} Einträge, PALM erlaubt {DATA_OUTPUT_MAX}")
    return aus


def _liste(name: str, werte: list[str], einrueckung: int = 4) -> str:
    kopf = f"{' ' * einrueckung}{name:<19} = "
    zeilen, zeile = [], []
    for w in werte:
        zeile.append(f"'{w}'")
        if len(zeile) == 5:
            zeilen.append(", ".join(zeile)); zeile = []
    if zeile:
        zeilen.append(", ".join(zeile))
    return kopf + (",\n" + " " * len(kopf)).join(zeilen) + ","


def namelist_data_output(a: dict[str, list[str]], mittel: bool = True) -> str:
    return _liste("data_output", data_output(a, mittel))


def namelist_flaechen(a: dict[str, list[str]], intervall_s: float, mittel: bool = True) -> str:
    """Namelist des Oberflächenmoduls (surface_data_output_mod.f90); NetCDF braucht paralleles NetCDF4."""
    werte = []
    for g in a["flaechen"]:
        werte.append(g)
        if mittel and mittelbar(g):
            werte.append(f"{g}_av")
    return ("\n &surface_data_output_parameters\n"
            + _liste("data_output_surf", werte) + "\n"
            + f"    dt_dosurf           = {intervall_s:.1f},\n"
            + f"    dt_dosurf_av        = {intervall_s:.1f},\n"
            + f"    averaging_interval_surf = {intervall_s:.1f},\n"
            + "    to_netcdf           = .T.,\n"
            + "    to_vtk              = .F.,\n /\n")
