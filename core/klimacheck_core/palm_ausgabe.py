"""PALM-Ausgabekatalog: welche Größen ein Lauf speichert (ADR 0006, Festlegungen 06.12.2026).

Drei Stufen:
  minimal   nur Oberflächenläufe (und RANS wie bisher): Luft und Oberflächen als Schnitt, 2-m/10-m-Diagnosen,
            mittlere Strahlungstemperatur, PALM-Schatten, Bodentemperatur; ohne Zeitmittel (Vorlauf).
  standard  LES, Stadtklima: Strömung und Thermik in 3D, volle Vegetation (alle pcm_*-Größen und die Strahlung
            in den Kronen), Hitze und Mensch (mittlere Strahlungstemperatur, Biometeorologie), voller Boden
            (t_soil, m_soil, Landoberflächenflüsse) und alle Boden-, Dach- und Wandflächen über das
            Oberflächenmodul (surface_data_output).
  all       („alles“) LES, zusätzlich alles, was PALM 25.10.1 mit dieser Modellkonfiguration ausgeben kann: alle
            Flussprodukte, RTM- und USM-Größen je Richtung und Wandschicht als 3D-Felder, weitere Diagnosen.
Ausgabeintervall Vorgabe 1 h.

Referenz ist der PALM-Katalog palm_katalog.json (scripts/palm_katalog_erzeugen.py aus der
Dokumentationsdatenbank des PALM-Quellbaums). Größen, die dort fehlen, stehen in ERGAENZT mit der Prüfroutine im
Quelltext, die sie annimmt. Bedingungen aus den Prüfroutinen in PALM 25.10.1: check_parameters.f90,
diagnostic_output_quantities_mod.f90, plant_canopy_model_mod.f90 (pcm_lad und pcm_bad ohne Zeitmittel, PCM0002),
radiation_model_mod.f90 (Richtungen dirname Z. 814; rad_*_hr nur mit rrtmg), urban_surface_mod.f90
(usm_check_data_output, varlist1/varlist2), land_surface_model_mod.f90, biometeorology_mod.f90,
surface_data_output_mod.f90 (Chemie-, Wolken-, Ozean- und Indoor-Größen ausgenommen). Ob PALM eine Größe mit der
jeweiligen Fallkonfiguration annimmt, prüft validation/palm/ausgabe_test.sh; abgelehnte Größen werden hier mit
Grund nachgetragen.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

KATALOG = Path(__file__).with_name("palm_katalog.json")

RICHTUNGEN = ("_up", "_down", "_south", "_north", "_west", "_east")

# 3D-Volumen
# qv nur mit bulk_cloud_model (PAC0121, Ausgabetest 06.12.2026); ohne Wolkenphysik ist q der Wasserdampf.
# wdir und wdir_10m* nicht ausgeben: PALM rechnet ATAN2(u_center, v_center) ab k = nzb, also atan2(0,0) am Boden
# und in Gebäudezellen (diagnostic_output_quantities_mod.f90 Z. 1351, 1370, 4249, 4755). gfortran -O3 ruft dafür
# die Vektorfassung aus glibc (libmvec _ZGVbN2vv_atan2, ab glibc 2.35); sie löst bei (0,0) „invalid“ aus, mit
# -ffpe-trap=invalid (PALM-Empfehlung) SIGFPE (Ausgabetest 07.12.2026, Gegentest auf 8-Kern-Testrechner mit glibc 2.39). Kein
# PALM-Testfall gibt wdir aus. Die Windrichtung rechnet der Leser aus u_av/v_av nach derselben Formel.
ATMOSPHAERE = ("u", "v", "w", "theta", "q", "thetav", "e", "p", "ta", "hr", "wspeed")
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
                "usm_t_surf_green", "usm_qsws")
# usm_t_green_<d> ohne Schicht nicht ausgeben: PALM nimmt es an (usm_t_green in varlist1 Z. 1395 und varlist2
# Z. 1402), usm_data_output_3d kennt usm_t_green aber nur mit Schicht; ohne Ziffer bleibt iwl ungesetzt (Z. 1616,
# 1688–1695) und t_green%val(iwl,:) (Z. 1905) bricht mit SIGSEGV ab (Ausgabetest 07.12.2026). Die PALM-Doku
# (output_quantities.yml) führt nur usm_t_green_<k>_<d>.
USM_SCHICHTEN = ("usm_t_wall", "usm_t_window", "usm_t_green")
WANDSCHICHTEN = range(0, 4)

# Horizontalschnitte (section_xy) und Oberflächenwerte als Schnitt (*)
SCHNITT_LUFT = ("u", "v", "w", "theta", "q")
OBERFLAECHE_XY = ("tsurf*", "shf*", "qsws*", "ghf*", "rad_net*", "us*", "t*", "ol*", "r_a*", "z0*", "qsurf*",
                  "c_liq*", "c_soil*", "c_veg*", "lai*", "m_liq*", "qsws_liq*", "qsws_soil*", "qsws_veg*", "r_s*",
                  "bio_mrt*", "bio_utci*", "bio_perct*", "bio_pet*",
                  "theta_2m*", "ta_2m*", "qv_2m*", "wspeed_10m*")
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

# Stufe minimal: die bisherige Ausgabe des Oberflächenmodus (validation/palm/les_tag/fall_bauen.py, P3D_PROFILE)
MINIMAL_XY = ("theta", "q", "u", "v", "tsurf*", "shf*", "qsws*", "rad_net*", "ghf*",
              "theta_2m*", "ta_2m*", "qv_2m*", "wspeed_10m*")
MINIMAL_3D = ("rtm_mrt", "rtm_rad_inswdir_up", "t_soil")

AUSWAHLEN = ("minimal", "standard", "all")
# Welche Stufen je Rechenart zulässig sind (ADR 0006: minimal nur für Oberflächenläufe; RANS rechnet wie bisher
# mit der Ausgabe des Oberflächenmodus).
STUFEN = {"oberflaeche": ("minimal",), "rans": ("minimal",), "les": ("standard", "all")}
STUFE_VORGABE = {"oberflaeche": "minimal", "rans": "minimal", "les": "standard"}
INTERVALL_VORGABE_S = 3600.0

# Größen, die PALM annimmt, die aber in der Dokumentationsdatenbank (output_quantities.yml) fehlen:
# Prüfroutine im Quelltext PALM 25.10.1, die sie annimmt.
ERGAENZT = {
    "bio_mrt": "biometeorology_mod.f90 Z. 635 (bio_check_data_output)",
    "bio_mrt*": "biometeorology_mod.f90 Z. 635 (bio_check_data_output)",
    "bio_perct*": "biometeorology_mod.f90 Z. 646 (bio_check_data_output)",
    "bio_utci*": "biometeorology_mod.f90 Z. 619–726 (bio_check_data_output)",
    "bio_pet*": "biometeorology_mod.f90 Z. 619–726 (bio_check_data_output)",
    "c_veg*": "land_surface_model_mod.f90 Z. 807 (lsm_check_data_output)",
    "lai*": "land_surface_model_mod.f90 Z. 807 (lsm_check_data_output)",
    "z0q*": "check_parameters.f90 Z. 2074",
    "pcm_heatflux": "plant_canopy_model_mod.f90 Z. 480 (pcm_check_data_output)",
    "pcm_latentflux": "plant_canopy_model_mod.f90 Z. 507 (pcm_check_data_output)",
    "rtm_rad_pc_sw_in": "radiation_model_mod.f90 Z. 1790 (radiation_check_data_output)",
    "rtm_rad_pc_sw_dir": "radiation_model_mod.f90 Z. 1790 (radiation_check_data_output)",
    "rtm_rad_pc_sw_dif": "radiation_model_mod.f90 Z. 1790 (radiation_check_data_output)",
    "rtm_rad_vol_sw": "radiation_model_mod.f90 Z. 1797 (radiation_check_data_output)",
}


@lru_cache(maxsize=1)
def katalog() -> dict:
    """PALM-Katalog (Parameter, Ausgabegrößen, Oberflächengrößen) mit Herkunft."""
    return json.loads(KATALOG.read_text(encoding="utf-8"))


def doku_name(name: str) -> str:
    """Name in der PALM-Dokumentationsdatenbank: ohne _xy und _av, Richtung als _<d>, Wandschicht als _<k>_<d>."""
    n = name.removesuffix("_av").removesuffix("_xy")
    for r in RICHTUNGEN:
        if n.endswith(r):
            n = n[: -len(r)]
            m = re.fullmatch(r"(.+)_([0-9]+)", n)
            return f"{m.group(1)}_<k>_<d>" if m and m.group(1) in USM_SCHICHTEN else f"{n}_<d>"
    return n


def herkunft(name: str, flaeche: bool = False) -> str | None:
    """Woher die Größe belegt ist: 'palm_doku', 'quelltext: …' oder None (unbelegt)."""
    k = katalog()
    if flaeche:
        return "palm_doku" if name in k["flaechenausgabe"] else None
    d = doku_name(name)
    if d in k["ausgabe"]:
        return "palm_doku"
    return f"quelltext: {ERGAENZT[d]}" if d in ERGAENZT else None


def unbelegt(a: dict[str, list[str]]) -> list[str]:
    """Größen einer Auswahl ohne Beleg in PALM-Doku oder Quelltextverweis."""
    return [g for art in ("3d", "xy") for g in a[art] if herkunft(g) is None] + \
        [g for g in a["flaechen"] if herkunft(g, flaeche=True) is None]


def auswahl(name: str = "standard", *, pflanzen: bool = True) -> dict[str, list[str]]:
    """Größen je Ausgabeform: 3d (Volumen), xy (Schnitte), flaechen (Oberflächenmodul).

    pflanzen: Fall mit aktivem Pflanzenmodell (Kronenzellen); sonst ohne pcm_*-Größen."""
    if name not in AUSWAHLEN:
        raise ValueError(f"Ausgabeauswahl {name!r} unbekannt")
    if name == "minimal":
        return {"3d": list(MINIMAL_3D), "xy": [f"{g}_xy" for g in MINIMAL_XY], "flaechen": []}
    d3 = [*ATMOSPHAERE, *FLUSSPRODUKTE_STANDARD, *BODEN,
          *((*VEGETATION, *STRAHLUNG_KRONEN) if pflanzen else ()),
          *HITZE, *SCHATTEN]
    xy = [*(f"{g}_xy" for g in SCHNITT_LUFT), *(f"{g}_xy" for g in OBERFLAECHE_XY)]
    if name == "all":
        d3 += [*FLUSSPRODUKTE_ALLES, *DIAGNOSE_ALLES,
               *(f"{g}{r}" for g in (*RTM_RICHTUNG, *USM_RICHTUNG) for r in RICHTUNGEN
                 if f"{g}{r}" not in SCHATTEN),
               *(f"{g}_{k}{r}" for g in USM_SCHICHTEN for k in WANDSCHICHTEN for r in RICHTUNGEN)]
        xy += [f"{g}_xy" for g in OBERFLAECHE_XY_ALLES]
    return {"3d": list(dict.fromkeys(d3)), "xy": list(dict.fromkeys(xy)), "flaechen": list(FLAECHEN)}


# PALM nimmt höchstens 500 Einträge in data_output (modules.f90 Z. 609, DIMENSION(500)). „all“ mit Zeitmitteln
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


def namelist_flaechen(a: dict[str, list[str]], intervall_s: float, mittel: bool = True,
                      *, mittel_intervall_s: float | None = None, vorlauf_s: float = 0.0) -> str:
    """Namelist des Oberflächenmoduls (surface_data_output_mod.f90); NetCDF braucht paralleles NetCDF4."""
    werte = []
    for g in a["flaechen"]:
        werte.append(g)
        if mittel and mittelbar(g):
            werte.append(f"{g}_av")
    avg_s = intervall_s if mittel_intervall_s is None else min(mittel_intervall_s, intervall_s)
    vorlauf = (f"    skip_time_dosurf    = {vorlauf_s:.1f},\n"
               + (f"    skip_time_dosurf_av = {vorlauf_s:.1f},\n" if mittel else "")
               ) if vorlauf_s > 0 else ""
    return ("\n &surface_data_output_parameters\n"
            + _liste("data_output_surf", werte) + "\n"
            + f"    dt_dosurf           = {intervall_s:.1f},\n"
            + f"    dt_dosurf_av        = {intervall_s:.1f},\n"
            + f"    averaging_interval_surf = {avg_s:.1f},\n"
            + vorlauf
            + "    to_netcdf           = .T.,\n"
            + "    to_vtk              = .F.,\n /\n")


def aufloesen(stufe: str | None, modus: str, *, pflanzen: bool) -> tuple[dict[str, list[str]], dict]:
    """Ausgabeauswahl eines Falls und Bericht für das Bauprotokoll (Stufe, Zahl der Einträge, Auslassungen).

    stufe None: Vorgabe der Rechenart. pflanzen: aktives Pflanzenmodell (Kronenzellen im statischen Treiber)."""
    stufe = stufe or STUFE_VORGABE[modus]
    if stufe not in STUFEN.get(modus, ()):
        raise ValueError(f"Ausgabestufe {stufe!r} gibt es für {modus!r} nicht")
    a = auswahl(stufe, pflanzen=pflanzen)
    mittel = modus == "les"
    ausgelassen = []
    if not pflanzen and stufe != "minimal":
        ausgelassen += [{"groesse": g, "grund": "no_plant_canopy"} for g in (*VEGETATION, *STRAHLUNG_KRONEN)]
    bericht = {"stufe": stufe, "data_output": len(data_output(a, mittel)), "flaechen": len(a["flaechen"]),
               "zeitmittel": mittel, "ausgelassen": ausgelassen,
               "katalog": katalog()["quelle"]["palm_version"]}
    return a, bericht


def p3d_setzen(text: str, a: dict[str, list[str]], intervall_s: float, mittel: bool = True) -> str:
    """data_output der Namelist durch die Auswahl ersetzen, Oberflächenmodul anhängen, MRT-Ebene setzen.

    Andere Ausgaben (Masken, Profile) bleiben. rtm_mrt* verlangt mrt_nlevels > 0 (RAD0006); die Ebene ist
    dieselbe wie im Oberflächenmodus (1,1 m über Grund, wie bio_init)."""
    zeilen, aus, im_block, gefunden = text.splitlines(), [], False, 0
    for z in zeilen:
        if re.match(r"^\s*data_output\s*=", z):
            im_block, gefunden = True, gefunden + 1
            aus.append(namelist_data_output(a, mittel))
            continue
        if im_block:
            if re.match(r"^\s*'", z):                     # Fortsetzungszeile der alten Liste
                continue
            im_block = False
        aus.append(z)
    if gefunden != 1:
        raise ValueError(f"data_output {gefunden}-mal in der Namelist")
    t = "\n".join(aus) + "\n"
    t = re.sub(r"\n &surface_data_output_parameters\n.*?\n /\n", "\n", t, flags=re.S)
    if any(g.startswith("rtm_mrt") for g in a["3d"]) and "mrt_nlevels" not in t:
        dz = float(re.search(r"\bdz\s*=\s*([0-9.]+)", t).group(1))
        if t.count(" &radiation_parameters\n") != 1:
            raise ValueError("&radiation_parameters fehlt oder ist doppelt")
        t = t.replace(" &radiation_parameters\n", " &radiation_parameters\n    mrt_nlevels          = 1,\n"
                      f"    mrt_minlevel         = {int(1.099 / dz)},\n    mrt_include_sw       = .T.,\n", 1)
    if a["flaechen"]:
        m_avg = re.search(r"\baveraging_interval\s*=\s*([0-9.eEdD+-]+)", t)
        m_skip = re.search(r"\bskip_time_data_output\s*=\s*([0-9.eEdD+-]+)", t)
        avg_s = float(m_avg.group(1).lower().replace("d", "e")) if m_avg else None
        skip_s = float(m_skip.group(1).lower().replace("d", "e")) if m_skip else 0.0
        t = t.rstrip("\n") + "\n" + namelist_flaechen(a, intervall_s, mittel,
                                                      mittel_intervall_s=avg_s, vorlauf_s=skip_s)
    return t
