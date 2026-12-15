# Aus agy-Sitzung a372439e, Schritt 270 (14.12.2026); Aufruf im Repo: PYTHONPATH=core:web python3 <diese Datei>
import json
from pathlib import Path
from klimacheck_web.wertelisten import materialname

ROOT = Path(".")
db = json.loads((ROOT / "core/klimacheck_core/materialdatenbank.json").read_text(encoding="utf-8"))
kat = json.loads((ROOT / "core/klimacheck_core/materialkatalog_v0_1.json").read_text(encoding="utf-8"))
E = db["eintraege"]

def fmt_num(v, prec=4):
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "ja" if v else "nein"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if abs(v) >= 1e6 or (0 < abs(v) < 1e-4):
            return f"{v:.3g}"
        s = f"{v:.{prec}f}".rstrip("0").rstrip(".")
        return s if s else "0"
    if isinstance(v, list):
        return "/".join(fmt_num(x, 2) for x in v)
    return str(v).replace("|", "\\|").replace("\n", " ")

def esc(s):
    if s is None:
        return "–"
    return str(s).replace("|", "\\|").replace("\n", " ").strip()

def get_val(rec, key, bucket="eigenschaften"):
    d = rec.get(bucket, {}).get(key)
    if not isinstance(d, dict):
        return None
    return d.get("wert")

def format_beleg(b):
    if not isinstance(b, dict):
        return str(b)
    if b.get("literatur"):
        return b["literatur"]
    if b.get("originalquelle"):
        return b["originalquelle"]
    q = b.get("quelle", "")
    t = b.get("tabelle")
    z = b.get("zeile")
    part = q
    if t:
        part += f" ({t})"
    if z is not None:
        part += f" Z.{z}"
    return part

def collect_all_sources(rec):
    out = []
    for b in rec.get("belege", []):
        s = format_beleg(b)
        if s and s not in out:
            out.append(s)
    for bucket in ("eigenschaften", "quellparameter"):
        for v in rec.get(bucket, {}).values():
            if isinstance(v, dict):
                for b in v.get("belege", []):
                    s = format_beleg(b)
                    if s and s not in out:
                        out.append(s)
    for s_obj in rec.get("schichten", []):
        for b in s_obj.get("belege", []):
            s = format_beleg(b)
            if s and s not in out:
                out.append(s)
    return out

def fmt_herkunft(h):
    if not h:
        return ""
    if isinstance(h, str):
        return h
    if isinstance(h, dict):
        parts = []
        if h.get("projekte"):
            parts.append("Projekte: " + ", ".join(h["projekte"]))
        if h.get("listen"):
            parts.append("Listen: " + ", ".join(h["listen"]))
        return "; ".join(parts)
    return str(h)

lines = []
def add(s=""):
    lines.append(s.rstrip())

add("# Vollständige GUI-Materialliste mit Parametern und Quellen")
add()
add(f"Automatisch aus den maßgeblichen Repository-Quellen erzeugt (Schema-Version `{db.get('schema_version')}`, Katalog `{kat.get('katalog_version')}`, Stand `{kat.get('stand')}`, Datenbank-Commit `{db.get('repo_commit')}`).")
add()
add("**Maßgebliche Datenquellen im Repository:**")
add("- [materialdatenbank.json](../../core/klimacheck_core/materialdatenbank.json) (einzige autoritative Wertedatenbank gemäß ADR 0006)")
add("- [materialkatalog_v0_1.json](../../core/klimacheck_core/materialkatalog_v0_1.json) (GUI-Auswahlkatalog der 17 Oberflächen, Belag-Unterbauten, Kronendichten und Gebäudeklassen)")
add("- [wertelisten.py](../../web/klimacheck_web/wertelisten.py) (lokalisierte GUI-Bezeichnungen Deutsch/Englisch)")
add("- [literatur.md](literatur.md) und [literatur.bib](literatur.bib) (vollständige bibliografische Nachweise in APA 7)")
add()
add("## Inhalt")
add("1. [GUI-Materialkatalog (17 Oberflächen)](#1-gui-materialkatalog-17-oberflächen)")
add("   - [1.1 PALM-Belagaufbauten (15 Typen, je 8 Bodenschichten)](#11-palm-belagaufbauten-15-typen-je-8-bodenschichten)")
add("   - [1.2 PALM-Vegetationsklassen (18 Typen)](#12-palm-vegetationsklassen-18-typen)")
add("   - [1.3 PALM-Wasserklassen (5 Typen) und Wassertemperatur-Annahme](#13-palm-wasserklassen-5-typen-und-wassertemperatur-annahme)")
add("2. [Böden und Gründachsubstrate](#2-böden-und-gründachsubstrate)")
add("   - [2.1 PALM-Bodentypen (`soil_pars`, 6 Typen)](#21-palm-bodentypen-soil_pars-6-typen)")
add("   - [2.2 PALM-Gründachsubstrate (`gruensubstrat`, 7 Typen)](#22-palm-gründachsubstrate-gruensubstrat-7-typen)")
add("3. [Gebäude und Gründächer](#3-gebäude-und-gründächer)")
add("   - [3.1 PALM-Gebäudetypen (7 Typen, `building_pars`)](#31-palm-gebäudetypen-7-typen-building_pars)")
add("   - [3.2 PALM-Gebäudeaufbauten (42 Wand-/Dach-/Fensteraufbauten, je 4 Schichten)](#32-palm-gebäudeaufbauten-42-wand-dach-fensteraufbauten-je-4-schichten)")
add("   - [3.3 PALM-Gründach-Vorgaben (extensiv / intensiv)](#33-palm-gründach-vorgaben-extensiv--intensiv)")
add("4. [Vegetation und 3D-Bäume](#4-vegetation-und-3d-bäume)")
add("   - [4.1 Kronendichte-Annahmen und Legacy-Regeln (Stufe 1–2)](#41-kronendichte-annahmen-und-legacy-regeln-stufe-12)")
add("   - [4.2 87 Baumgattungen (`palm_csd` + Literatur-Korrekturen, Stufe 3)](#42-87-baumgattungen-palm_csd--literatur-korrekturen-stufe-3)")
add("5. [System-Vorlagen im Materialeditor (67 belegte Projektvorlagen)](#5-system-vorlagen-im-materialeditor-67-belegte-projektvorlagen)")
add("   - [5.1 Baustoffe (`material:*`, 18 Einträge)](#51-baustoffe-material-18-einträge)")
add("   - [5.2 Aufbauten (`aufbau:*`, 22 Einträge)](#52-aufbauten-aufbau-22-einträge)")
add("   - [5.3 Boden- und Untergrundstoffe (`boden:*`, 24 Einträge)](#53-boden--und-untergrundstoffe-boden-24-einträge)")
add("   - [5.4 1D-Pflanzenprofile (`pflanze_1d:*`, 3 Einträge)](#54-1d-pflanzenprofile-pflanze_1d-3-einträge)")
add("6. [Quellenverzeichnis und dokumentierte Befunde](#6-quellenverzeichnis-und-dokumentierte-befunde)")
add()

# --- SECTION 1 ---
add("## 1. GUI-Materialkatalog (17 Oberflächen)")
add()
add("Diese 17 Oberflächen stehen in der Web-GUI für Maßnahmenflächen und Nachkartierungen zur Auswahl. Alle Werte stammen aus `materialkatalog_v0_1.json` und `klimacheck:oberflaeche:*` in `materialdatenbank.json`.")
add()
add("| Code | Schlüssel | GUI-Name (DE) | GUI-Name (EN) | PALM-Zuordnung | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | Status / Quelle |")
add("| ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |")

for code in sorted(kat["materialien"].keys(), key=lambda x: int(x)):
    m = kat["materialien"][code]
    mat_key = m["name"]
    de_name = materialname(mat_key, "de")
    en_name = materialname(mat_key, "en")
    rec = E.get(f"klimacheck:oberflaeche:{mat_key}", {})
    palm_map = m.get("palm", {})
    ptyp_parts = [f"{k}={v}" for k, v in palm_map.items()]
    ptyp = ", ".join(ptyp_parts) if ptyp_parts else "–"
    palm_name = m.get("palm_name", "–")
    alb = get_val(rec, "albedo")
    emi = get_val(rec, "emissivitaet")
    z0m = get_val(rec, "z0m")
    z0h = get_val(rec, "z0h")
    alb_rec = rec.get("eigenschaften", {}).get("albedo", {})
    status = alb_rec.get("status", "annahme" if m.get("annahme") else "modellvorgabe")
    src_list = collect_all_sources(rec)
    extras = []
    if m.get("annahme"):
        extras.append("Annahme")
    if m.get("hinweis"):
        extras.append(m["hinweis"])
    if src_list:
        extras.extend(src_list[:2])
    src_str = f"{status}; " + "; ".join(extras) if extras else status
    add(f"| {code} | `{mat_key}` | {esc(de_name)} | {esc(en_name)} | `{ptyp}` | {esc(palm_name)} | {fmt_num(alb, 3)} | {fmt_num(emi, 3)} | {fmt_num(z0m, 4)} | {fmt_num(z0h, 5)} | {esc(src_str)} |")

add()
add("### 1.1 PALM-Belagaufbauten (15 Typen, je 8 Bodenschichten)")
add()
gitter = db["regeln"]["palm_bodengitter"]
dicken_cm = [int(round(x * 100)) for x in gitter["dicken_m"]]
unter_cm = [int(round(x * 100)) for x in gitter["untergrenzen_m"]]
add(f"PALM verwendet für alle 15 Belagtypen (`pavement_type` 1–15) ein festes 8-Schicht-Bodengitter (`land_surface_model_mod.f90` Z.213): Schichtdicken **{', '.join(str(x) for x in dicken_cm)} cm** (Untergrenzen {', '.join(str(x) for x in unter_cm)} cm, Gesamttiefe 2,93 m). Für jede Schicht sind effektive Wärmeleitfähigkeit $\\lambda$ [W/(m·K)] und volumetrische Wärmekapazität $C$ [MJ/(m³·K)] aus `pavement_subsurface_pars_1` und `pavement_subsurface_pars_2` hinterlegt; Schicht 8 (`186 cm`) nutzt den natürlichen `soil_type` des Falls.")
add()
add("| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | Schichten 1–8: λ [W/(m·K)] / C [MJ/(m³·K)] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | --- |")

for idx in range(1, 16):
    pp = E.get(f"palm:pavement_pars:{idx}", {})
    ba = E.get(f"palm:belagaufbau:{idx}", {})
    name = pp.get("name", f"Typ {idx}")
    alb = get_val(pp, "albedo")
    emi = get_val(pp, "emissivitaet")
    z0m = get_val(pp, "z0m")
    z0h = get_val(pp, "z0h")
    sch_parts = []
    for s in ba.get("schichten", []):
        mref = s.get("material_ref")
        if mref is None:
            sch_parts.append(f"S{s['index']+1}({int(round(s['dicke_m']*100))}cm): Naturboden")
        else:
            srec = E.get(mref, {})
            lam = get_val(srec, "waermeleitfaehigkeit")
            cap = get_val(srec, "volumetrische_waermekapazitaet")
            cap_mj = cap / 1e6 if isinstance(cap, (int, float)) else None
            sch_parts.append(f"S{s['index']+1}({int(round(s['dicke_m']*100))}cm): {fmt_num(lam,2)}/{fmt_num(cap_mj,2)}")
    add(f"| {idx} | {esc(name)} | {fmt_num(alb, 3)} | {fmt_num(emi, 3)} | {fmt_num(z0m, 4)} | {fmt_num(z0h, 5)} | {esc('; '.join(sch_parts))} |")

add()
add("**Unterbau-Optionen in `materialkatalog_v0_1.json` (`unterbau_belag`):**")
for uk, uv in kat.get("unterbau_belag", {}).items():
    add(f"- `{uk}`: {esc(json.dumps(uv, ensure_ascii=False))}")

add()
add("### 1.2 PALM-Vegetationsklassen (18 Typen)")
add()
add("Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`vegetation_pars`, Z.471 ff.) und `radiation_model_mod.f90` (`albedo_pars`).")
add()
add("| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | LAI [m²/m²] | Bedeckung | r_min [s/m] | C_skin [J/(m²·K)] | λ_stab [W/(m²·K)] | λ_instab [W/(m²·K)] | VPD-Fakt. | Wurzelanteile (Referenzschichten) |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")

for idx in range(1, 19):
    vp = E.get(f"palm:vegetation_pars:{idx}", {})
    add(
        f"| {idx} | {esc(vp.get('name'))} "
        f"| {fmt_num(get_val(vp,'albedo'),3)} "
        f"| {fmt_num(get_val(vp,'emissivitaet'),3)} "
        f"| {fmt_num(get_val(vp,'z0m'),4)} "
        f"| {fmt_num(get_val(vp,'z0h'),5)} "
        f"| {fmt_num(get_val(vp,'lai'),2)} "
        f"| {fmt_num(get_val(vp,'bedeckungsgrad'),2)} "
        f"| {fmt_num(get_val(vp,'minimaler_bestandeswiderstand'),1)} "
        f"| {fmt_num(get_val(vp,'oberflaechenwaermekapazitaet'),0)} "
        f"| {fmt_num(get_val(vp,'waermeleitwert_decke_stabil'),2)} "
        f"| {fmt_num(get_val(vp,'waermeleitwert_decke_instabil'),2)} "
        f"| {fmt_num(get_val(vp,'leitfaehigkeit_vpd_faktor'),3)} "
        f"| {fmt_num(get_val(vp,'wurzelanteile_referenzschichten'),2)} |"
    )

add()
add("### 1.3 PALM-Wasserklassen (5 Typen) und Wassertemperatur-Annahme")
add()
add("Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`water_pars`, Z.575 ff.) und `radiation_model_mod.f90` (`albedo_pars`).")
add()
add("| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | PALM-Standard-T [K] | λ_Decke [W/(m²·K)] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |")

for idx in range(1, 6):
    wp = E.get(f"palm:water_pars:{idx}", {})
    add(
        f"| {idx} | {esc(wp.get('name'))} "
        f"| {fmt_num(get_val(wp,'albedo'),3)} "
        f"| {fmt_num(get_val(wp,'emissivitaet'),3)} "
        f"| {fmt_num(get_val(wp,'z0m'),5)} "
        f"| {fmt_num(get_val(wp,'z0h'),6)} "
        f"| {fmt_num(get_val(wp,'temperatur'),2)} "
        f"| {fmt_num(get_val(wp,'waermeleitwert_decke_stabil'),2)} |"
    )

add()
add("**KlimaCheck-Annahme zur Wassertemperatur:** In `fall_bauen.py` wird für Wasserflächen eine saisonal geschätzte Wassertemperatur gesetzt, sofern keine Messdaten vorliegen (Dokumentation als Annahme im Fallrezept).")
add()

# --- SECTION 2 ---
add("## 2. Böden und Gründachsubstrate")
add()
add("### 2.1 PALM-Bodentypen (`soil_pars`, 6 Typen)")
add()
add("Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`soil_pars`, Z.499–505). Die Boden-Thermik berechnet PALM zustandsabhängig aus der aktuellen Bodenfeuchte $\\theta$ nach `regeln.boden_thermik` (`land_surface_model_mod.f90` Z.3788): $\\rho c = \\rho c_{\\text{soil}}(1-\\theta_{\\text{sat}}) + \\rho c_{\\text{water}}\\theta$, $\\lambda_{\\text{sat}} = \\lambda_{\\text{sm}}^{1-\\theta_{\\text{sat}}}\\lambda_{\\text{water}}^{\\theta}$, $K_e = 1 + \\log_{10}(\\max(0.1, \\theta/\\theta_{\\text{sat}}))$, $\\lambda = K_e(\\lambda_{\\text{sat}} - \\lambda_{\\text{dry}}) + \\lambda_{\\text{dry}}$.")
add()
add("| Typ | Name | θ_sat [m³/m³] | Feldkapazität θ_fc [m³/m³] | Welkepunkt θ_wp [m³/m³] | Restwasser θ_res [m³/m³] | K_sat [m/s] | vg_α [1/m] | vg_l [-] | vg_n [-] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

for idx in range(1, 7):
    sp = E.get(f"palm:soil_pars:{idx}", {})
    add(
        f"| {idx} | {esc(sp.get('name'))} "
        f"| {fmt_num(get_val(sp,'wassergehalt_gesaettigt'),3)} "
        f"| {fmt_num(get_val(sp,'feldkapazitaet'),3)} "
        f"| {fmt_num(get_val(sp,'welkepunkt'),3)} "
        f"| {fmt_num(get_val(sp,'restwasser'),3)} "
        f"| {fmt_num(get_val(sp,'hydraulische_leitfaehigkeit'),3)} "
        f"| {fmt_num(get_val(sp,'vg_alpha'),3)} "
        f"| {fmt_num(get_val(sp,'vg_l'),3)} "
        f"| {fmt_num(get_val(sp,'vg_n'),3)} |"
    )

add()
add("*Hinweis zu `soil_type=2` (medium):* PALM 25.10.1 setzt in `land_surface_model_mod.f90` $\\theta_{\\text{sat}}=0{,}439$, $\\theta_{\\text{fc}}=0{,}347$, $\\theta_{\\text{wp}}=0{,}151$. In der KlimaCheck-Fallkonfiguration muss eine gewählte Anfangs-Bodenfeuchte konsistent innerhalb $[\\theta_{\\text{wp}}, \\theta_{\\text{sat}}]$ liegen.")
add()

add("### 2.2 PALM-Gründachsubstrate (`gruensubstrat`, 7 Typen)")
add()
add("Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Z.248–259, USM van-Genuchten-Substrate für Gründächer und Fassadenbegrünung).")
add()
add("| Typ | Name | θ_sat [m³/m³] | Feldkapazität θ_fc [m³/m³] | Welkepunkt θ_wp [m³/m³] | Restwasser θ_res [m³/m³] | K_sat [m/s] | vg_α [1/m] | vg_l [-] | vg_n [-] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

for idx in range(1, 8):
    gs = E.get(f"palm:gruensubstrat:{idx}", {})
    add(
        f"| {idx} | {esc(gs.get('name'))} "
        f"| {fmt_num(get_val(gs,'wassergehalt_gesaettigt'),3)} "
        f"| {fmt_num(get_val(gs,'feldkapazitaet'),3)} "
        f"| {fmt_num(get_val(gs,'welkepunkt'),3)} "
        f"| {fmt_num(get_val(gs,'restwasser'),3)} "
        f"| {fmt_num(get_val(gs,'hydraulische_leitfaehigkeit'),3)} "
        f"| {fmt_num(get_val(gs,'vg_alpha'),3)} "
        f"| {fmt_num(get_val(gs,'vg_l'),3)} "
        f"| {fmt_num(get_val(gs,'vg_n'),3)} |"
    )

add()

# --- SECTION 3 ---
add("## 3. Gebäude und Gründächer")
add()
add("### 3.1 PALM-Gebäudetypen (7 Typen, `building_pars`)")
add()
add("Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Z.6140 ff., PALM-Standardtypen 1–7 nach Baujahr/Nutzung: 1–3 Wohngebäude vor 1950 / 1950–2000 / ab 2000, 4–6 Büro/Gewerbe/Schule vor 1950 / 1950–2000 / ab 2000, 7 Altbau/Sonderbau). KlimaCheck verwendet für Schulen/Büros standardmäßig `building_type=5` (`materialkatalog_v0_1.json`: `gebaeude`).")
add()
add("| Typ | Wandanteil OG/EG | Fensteranteil OG/EG | Grünanteil Wand/Dach | ε Wand / Fenster / Grün | τ Fenster | z0m / z0h [m] | Albedo-Typ Wand / Fenster / Grün | T_innen Sommer / Winter [K] | EG-Höhe [m] |")
add("| ---: | --- | --- | --- | --- | ---: | --- | --- | --- | ---: |")

for idx in range(1, 8):
    gt = E.get(f"palm:gebaeudetyp:{idx}", {})
    qp = gt.get("quellparameter", {})
    bp = lambda i: qp.get(f"building_pars[{i}]", {}).get("wert")
    add(
        f"| {idx} "
        f"| {fmt_num(bp(0),2)} / {fmt_num(bp(21),2)} "
        f"| {fmt_num(bp(1),2)} / {fmt_num(bp(22),2)} "
        f"| {fmt_num(bp(2),2)} / {fmt_num(bp(3),2)} "
        f"| {fmt_num(bp(14),2)} / {fmt_num(bp(16),2)} / {fmt_num(bp(15),2)} "
        f"| {fmt_num(bp(17),2)} "
        f"| {fmt_num(bp(18),4)} / {fmt_num(bp(19),5)} "
        f"| {fmt_num(bp(38),0)} / {fmt_num(bp(40),0)} / {fmt_num(bp(39),0)} "
        f"| {fmt_num(bp(12),2)} / {fmt_num(bp(13),2)} "
        f"| {fmt_num(bp(20),2)} |"
    )

add()
add("### 3.2 PALM-Gebäudeaufbauten (42 Wand-/Dach-/Fensteraufbauten, je 4 Schichten)")
add()
add("Für jeden der 7 Gebäudetypen definiert PALM 6 vier-schichtige Bauteilaufbauten (`wall_gfl`, `wall_agfl`, `wall_roof`, `win_gfl`, `win_agfl`, `win_roof`) in `urban_surface_mod.f90`. Die nachfolgende Tabelle listet alle 42 Aufbauten mit Albedo, Emissivität und den 4 effektiven Materialschichten (außen nach innen: Dicke [cm], $\\lambda$ [W/(m·K)], $C$ [kJ/(m³·K)] — Rohwert aus `building_hcap` in `urban_surface_mod.f90` Z.6789, in `building_pars` entsprechend als $10^3 \\times$ in J/(m³·K) geführt).")
add()
add("| Aufbau-ID | Albedo (Typ) | Emissivität | Schicht 1 (außen) | Schicht 2 | Schicht 3 | Schicht 4 (innen) |")
add("| --- | --- | ---: | --- | --- | --- | --- |")

for k in sorted(E):
    if not k.startswith("palm:gebaeudeaufbau:"):
        continue
    ga = E[k]
    alb = get_val(ga, "albedo")
    albt = get_val(ga, "albedo_typ")
    emi = get_val(ga, "emissivitaet")
    alb_str = f"{fmt_num(alb,3)} (T{fmt_num(albt,0)})" if alb is not None else f"T{fmt_num(albt,0)}"
    sch_cells = []
    for s in ga.get("schichten", []):
        srec = E.get(s.get("material_ref", ""), {})
        lam = get_val(srec, "waermeleitfaehigkeit")
        cap = get_val(srec, "volumetrische_waermekapazitaet")
        d_cm = s.get("dicke_m", 0) * 100
        sch_cells.append(f"{fmt_num(d_cm,1)}cm: λ={fmt_num(lam,3)}, C={fmt_num(cap,1)}")
    while len(sch_cells) < 4:
        sch_cells.append("–")
    add(f"| `{k}` | {alb_str} | {fmt_num(emi,3)} | {sch_cells[0]} | {sch_cells[1]} | {sch_cells[2]} | {sch_cells[3]} |")

add()
add("### 3.3 PALM-Gründach-Vorgaben (extensiv / intensiv)")
add()
add("Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Z.2106–2120).")
add()
add("| ID | Bezeichnung | LAI [m²/m²] | Substratschichten (Dicke [cm] & Substrat-Referenz) |")
add("| --- | --- | ---: | --- |")
for k in ("palm:gruendach:extensiv", "palm:gruendach:intensiv"):
    gd = E.get(k, {})
    lai = get_val(gd, "lai")
    sch = [f"S{s['index']+1}: {fmt_num(s['dicke_m']*100,1)}cm (`{s['material_ref']}`)" for s in gd.get("schichten", [])]
    add(f"| `{k}` | {esc(gd.get('name'))} | {fmt_num(lai,2)} | {esc('; '.join(sch))} |")

add()
add("*Betrieblicher Hinweis (Gründach-Stabilität in PALM 25.10.1):* Bei Maßnahmen mit Gründach (`gruendach`) in der Web-GUI ist zu beachten, dass extrem trockene oder numerisch steife USM-Gründachkonfigurationen in PALM 25.10.1 ohne passende Substratfeuchte-/Zeitschritt-Abstimmung instabil werden können (vgl. PALM-Setup-Crosscheck).")
add()

# --- SECTION 4 ---
add("## 4. Vegetation und 3D-Bäume")
add()
add("### 4.1 Kronendichte-Annahmen und Legacy-Regeln (Stufe 1–2)")
add()
add("Für vereinfachte Maßnahmenbäume ohne artspezifisches Profil nutzt die GUI die drei Kronendichte-Klassen aus `materialkatalog_v0_1.json` (`kronendichte_lad_m2_m3`) bzw. `annahme:kronendichte:*` in `materialdatenbank.json`.")
add()
add("| Schlüssel | Bezeichnung | LAD [m²/m³] | Status | Quelle / Hinweis |")
add("| --- | --- | ---: | --- | --- |")
for k in sorted(E):
    if k.startswith("annahme:kronendichte:"):
        rec = E[k]
        lad = get_val(rec, "lad")
        st = rec.get("eigenschaften", {}).get("lad", {}).get("status", "annahme")
        src = "; ".join(collect_all_sources(rec)) or "–"
        add(f"| `{k}` | {esc(rec.get('name'))} | {fmt_num(lad,2)} | {esc(st)} | {esc(src)} |")

add()
add("**Dokumentierte Vegetations-Regeln in `materialdatenbank.json` (`regeln`):**")
for rk in ("LEGACY_BAUM_LAD", "LEGACY_BAUM_ANSATZ", "LEGACY_HECKE_LAD"):
    if rk in db.get("regeln", {}):
        rv = db["regeln"][rk]
        belege_str = "; ".join(format_beleg(b) for b in rv.get("belege", []))
        add(f"- `{rk}`: Wert `{rv.get('wert')}` — {esc(belege_str)}")

add()
add("### 4.2 87 Baumgattungen (`palm_csd` + Literatur-Korrekturen, Stufe 3)")
add()
add("Quelle: `palm:packages/static_driver/palm_csd/palm_csd/data/tree_defaults.csv` (PALM 25.10.1) mit projektspezifischen Literatur-Korrekturen aus Moser-Reischl et al. (2025) [`mosereischl2025`] und Franceschi et al. (2022) [`franceschi2022`] für ausgewählte Stadtbaumgattungen. Bei geänderten Werten ist die Literaturquelle explizit genannt.")
add()
add("| Gattung | Form | Kronenverh. | Höhe [m] | Kronen-Ø [m] | BHD [m] | LAI Sommer [m²/m²] | LAI Winter [m²/m²] | z_max_rel [-] | α [-] | β [-] | bad_scale [-] | Quellen |")
add("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")

tree_keys = sorted(k for k in E if k.startswith("pflanze:palm:"))
for k in tree_keys:
    t = E[k]
    gattung = t.get("name", k.split(":")[-1])
    srcs = []
    for prop, pval in t.get("eigenschaften", {}).items():
        for b in pval.get("belege", []):
            if b.get("literatur"):
                tag = f"{prop}: {b['literatur']}"
            elif "tree_defaults.csv" in b.get("quelle", ""):
                tag = "palm_csd tree_defaults.csv"
            else:
                tag = format_beleg(b)
            if tag and tag not in srcs:
                srcs.append(tag)
    add(
        f"| `{esc(gattung)}` "
        f"| {fmt_num(get_val(t,'form'),0)} "
        f"| {fmt_num(get_val(t,'kronenverhaeltnis'),2)} "
        f"| {fmt_num(get_val(t,'hoehe'),2)} "
        f"| {fmt_num(get_val(t,'kronendurchmesser'),2)} "
        f"| {fmt_num(get_val(t,'stammdurchmesser'),3)} "
        f"| {fmt_num(get_val(t,'lai'),2)} "
        f"| {fmt_num(get_val(t,'lai_winter'),2)} "
        f"| {fmt_num(get_val(t,'z_max_rel'),2)} "
        f"| {fmt_num(get_val(t,'alpha'),2)} "
        f"| {fmt_num(get_val(t,'beta'),2)} "
        f"| {fmt_num(get_val(t,'bad_scale'),4)} "
        f"| {esc('; '.join(srcs))} |"
    )

add()

# --- SECTION 5 ---
add("## 5. System-Vorlagen im Materialeditor (67 belegte Projektvorlagen)")
add()
add("Diese 67 Einträge (`material:*`, `aufbau:*`, `boden:*`, `pflanze_1d:*`) bilden die mit Literatur, Regelwerken und Projektlisten belegten System-Vorlagen im Materialeditor (`materialdatenbank.json`). Werte aus proprietären ENVI-met-Datenbanken sind nicht enthalten.")
add()

def render_template_section(title, anchor_num, prefix):
    ks = sorted(k for k in E if k.startswith(prefix))
    add(f"### {anchor_num} {title} (`{prefix}*`, {len(ks)} Einträge)")
    add()
    add("| ID | Name | Eigenschaften & Schichten | Herkunft & Originalquellen |")
    add("| --- | --- | --- | --- |")
    for k in ks:
        rec = E[k]
        props = []
        for pname, pval in rec.get("eigenschaften", {}).items():
            w = fmt_num(pval.get("wert"), 4)
            u = pval.get("einheit", "")
            st = pval.get("status", "")
            u_str = f" {u}" if u and u != "1" else ""
            st_str = f" [{st}]" if st else ""
            props.append(f"{pname}={w}{u_str}{st_str}")
        if rec.get("schichten"):
            sch_parts = [
                f"S{s['index']+1}({fmt_num(s['dicke_m']*100,1)}cm `{s['material_ref']}`)"
                for s in rec["schichten"]
            ]
            props.append("Schichten: " + " + ".join(sch_parts))
        src_parts = []
        h_str = fmt_herkunft(rec.get("herkunft"))
        if h_str:
            src_parts.append(h_str)
        for s in collect_all_sources(rec):
            if s not in src_parts:
                src_parts.append(s)
        add(f"| `{k}` | {esc(rec.get('name'))} | {esc('; '.join(props) or '–')} | {esc(' // '.join(src_parts) or '–')} |")
    add()

render_template_section("Baustoffe", "5.1", "material:")
render_template_section("Aufbauten", "5.2", "aufbau:")
render_template_section("Boden- und Untergrundstoffe", "5.3", "boden:")
render_template_section("1D-Pflanzenprofile", "5.4", "pflanze_1d:")

# --- SECTION 6 ---
add("## 6. Quellenverzeichnis und dokumentierte Befunde")
add()
add("### 6.1 Datenquellen aus `materialdatenbank.json` (27 Einträge)")
add()
add("| Quellen-ID | Familie | Version / Commit | Pfad / URL | Lizenz |")
add("| --- | --- | --- | --- | --- |")

for qid, q in sorted(db.get("quellen", {}).items()):
    fam = q.get("familie", "–")
    ver = q.get("version") or q.get("commit") or "–"
    pfad = q.get("pfad") or q.get("url") or "–"
    liz = q.get("lizenz", "–")
    add(f"| `{esc(qid)}` | {esc(fam)} | {esc(ver)} | `{esc(pfad)}` | {esc(liz)} |")

add()
add("### 6.2 Dokumentierte Befunde aus `materialdatenbank.json` (`befunde`)")
add()
for bf in db.get("befunde", []):
    add(f"- **{bf['id']} ({bf['art']}):** {bf['befund']} *Konsequenz:* {bf['konsequenz']}")

add()
add("### 6.3 Bibliografische Vollzitate")
add()
add("Alle Literatur- und Regelwerkskürzel in den Tabellen (u. a. `kotthaus2014`, `mosereischl2025`, `franceschi2022`, `iio2014`, `palm_source25101`, `rsto12_24`, `fgsv_mvv`, `fll_wassergebunden`, `din18035_6`, `din18035_7`, `din4108_4`) sind vollständig in APA 7 in [literatur.md](literatur.md) und maschinenlesbar in [literatur.bib](literatur.bib) nachgewiesen.")
add()

out_path = ROOT / "docs/literatur/gui-materialien.md"
out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {out_path} ({len(lines)} lines, {out_path.stat().st_size} bytes)")
