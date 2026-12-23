# Aus agy-Sitzung a372439e, Schritt 270 (14.12.2026); Aufruf im Repo: PYTHONPATH=core:web python3 <diese Datei>
# Nachauftrag K5 (23.12.2026): Zahlen, Anker, Zeilenbereiche und Schlüssel aus den Daten; --ziel für Tests.
# Nachauftrag L4: Kopf nennt die SHA-256 von Datenbank und Katalog statt eines Commits.
import argparse
import json
import re
import hashlib
from pathlib import Path
from klimacheck_web.wertelisten import materialname

ROOT = Path(__file__).resolve().parents[1]
_ap = argparse.ArgumentParser(description="GUI-Materialliste aus materialdatenbank.json und materialkatalog_v0_1.json")
_ap.add_argument("--ziel", type=Path, default=ROOT / "docs/literatur/gui-materialien.md")
ARGS = _ap.parse_args()
db = json.loads((ROOT / "core/klimacheck_core/materialdatenbank.json").read_text(encoding="utf-8"))
kat = json.loads((ROOT / "core/klimacheck_core/materialkatalog_v0_1.json").read_text(encoding="utf-8"))
E = db["eintraege"]
BIB = (ROOT / "docs/literatur/literatur.bib").read_text(encoding="utf-8")
BIBKEYS = set(re.findall(r"(?m)^@\w+\{([^,]+),", BIB))


def sha256(pfad):
    """Prüfsumme einer Eingabedatei; eine erzeugte Datei kann ihren eigenen Commit nicht kennen (Nachauftrag L4)."""
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def ids(prefix):
    """Kennungen mit Präfix, numerisch nach dem letzten Teil sortiert, sonst alphabetisch."""
    ks = [k for k in E if k.startswith(prefix)]
    return sorted(ks, key=lambda k: (0, int(k.rsplit(":", 1)[1]), k) if k.rsplit(":", 1)[1].isdigit() else (1, 0, k))


def _belege_von(rec):
    for b in rec.get("belege", []) or []:
        yield b
    for bucket in ("eigenschaften", "quellparameter"):
        for v in (rec.get(bucket) or {}).values():
            if isinstance(v, dict):
                yield from v.get("belege", []) or []
    for s in rec.get("schichten", []) or []:
        yield from s.get("belege", []) or []


def zeilen(prefix, datei):
    """Zeilenbereich der Belege auf eine Quelldatei über alle Einträge eines Präfixes, z. B. 'Z.499–504'."""
    zs = sorted({b["zeile"] for k in ids(prefix) for b in _belege_von(E[k])
                 if str(b.get("quelle", "")).endswith(datei) and isinstance(b.get("zeile"), int)})
    if not zs:
        return "ohne Zeilenbeleg"
    return f"Z.{zs[0]}" if len(zs) == 1 else f"Z.{zs[0]}–{zs[-1]}"


def anker(titel):
    """GitHub-Anker einer Überschrift."""
    s = re.sub(r"[^\w\- ]", "", titel.strip().lower())
    return "#" + s.replace(" ", "-")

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
        return "; ".join(parts)
    return str(h)

lines = []
def add(s=""):
    lines.append(s.rstrip())

N_KAT = len(kat["materialien"])
PAV, BELAG, VEG, WAS = ids("palm:pavement_pars:"), ids("palm:belagaufbau:"), ids("palm:vegetation_pars:"), ids("palm:water_pars:")
SOIL, GS, GT, GA = ids("palm:soil_pars:"), ids("palm:gruensubstrat:"), ids("palm:gebaeudetyp:"), ids("palm:gebaeudeaufbau:")
BAUM, GD = ids("pflanze:palm:"), ids("palm:gruendach:")
VORLAGEN = [("Baustoffe", "5.1", "material:"), ("Aufbauten", "5.2", "aufbau:"),
            ("Boden- und Untergrundstoffe", "5.3", "boden:"), ("1D-Pflanzenprofile", "5.4", "pflanze_1d:")]
N_VORLAGEN = sum(len(ids(v[2])) for v in VORLAGEN)
gitter = db["regeln"]["palm_bodengitter"]
N_BS = len(gitter["dicken_m"])
GA_SCHICHTEN = sorted({len(E[k].get("schichten", [])) for k in GA})
GA_ARTEN = sorted({k.split(":")[2] for k in GA})


def je(werte):
    return "/".join(str(x) for x in werte)


H1 = f"1. GUI-Materialkatalog ({N_KAT} Oberflächen)"
H11 = f"1.1 PALM-Belagaufbauten ({len(BELAG)} Typen, je {N_BS} Bodenschichten)"
H12 = f"1.2 PALM-Vegetationsklassen ({len(VEG)} Typen)"
H13 = f"1.3 PALM-Wasserklassen ({len(WAS)} Typen) und Wassertemperatur-Annahme"
H2 = "2. Böden und Gründachsubstrate"
H21 = f"2.1 PALM-Bodentypen (`soil_pars`, {len(SOIL)} Typen)"
H22 = f"2.2 PALM-Gründachsubstrate (`gruensubstrat`, {len(GS)} Typen)"
H3 = "3. Gebäude und Gründächer"
H31 = f"3.1 PALM-Gebäudetypen ({len(GT)} Typen, `building_pars`)"
H32 = f"3.2 PALM-Gebäudeaufbauten ({len(GA)} Wand-/Dach-/Fensteraufbauten, je {je(GA_SCHICHTEN)} Schichten)"
H33 = "3.3 PALM-Gründach-Vorgaben (extensiv / intensiv)"
H4 = "4. Vegetation und 3D-Bäume"
H41 = "4.1 Kronendichte-Annahmen und Legacy-Regeln (Stufe 1–2)"
H42 = f"4.2 {len(BAUM)} Baumgattungen (`palm_csd` + Literatur-Korrekturen, Stufe 3)"
H5 = f"5. System-Vorlagen im Materialeditor ({N_VORLAGEN} belegte Projektvorlagen)"
H5X = {pre: f"{num} {titel} (`{pre}*`, {len(ids(pre))} Einträge)" for titel, num, pre in VORLAGEN}
H6 = "6. Quellenverzeichnis und dokumentierte Befunde"

add("# Vollständige GUI-Materialliste mit Parametern und Quellen")
add()
add(f"Automatisch aus den maßgeblichen Repository-Quellen erzeugt (Schema-Version `{db.get('schema_version')}`, Katalog `{kat.get('katalog_version')}`, Stand `{kat.get('stand')}`; SHA-256 `materialdatenbank.json` `{sha256(ROOT / 'core/klimacheck_core/materialdatenbank.json')}`, `materialkatalog_v0_1.json` `{sha256(ROOT / 'core/klimacheck_core/materialkatalog_v0_1.json')}`).")
add()
add("**Maßgebliche Datenquellen im Repository:**")
add("- [materialdatenbank.json](../../core/klimacheck_core/materialdatenbank.json) (einzige autoritative Wertedatenbank gemäß ADR 0006)")
add(f"- [materialkatalog_v0_1.json](../../core/klimacheck_core/materialkatalog_v0_1.json) (GUI-Auswahlkatalog der {N_KAT} Oberflächen, Belag-Unterbauten, Kronendichten und Gebäudeklassen)")
add("- [wertelisten.py](../../web/klimacheck_web/wertelisten.py) (lokalisierte GUI-Bezeichnungen Deutsch/Englisch)")
add("- [literatur.md](literatur.md) und [literatur.bib](literatur.bib) (vollständige bibliografische Nachweise in APA 7)")
add()
add("## Inhalt")
for h, unter in ((H1, (H11, H12, H13)), (H2, (H21, H22)), (H3, (H31, H32, H33)), (H4, (H41, H42)),
                 (H5, tuple(H5X.values())), (H6, ())):
    add(f"{h.split(' ', 1)[0]} [{h.split(' ', 1)[1]}]({anker(h)})")
    for u in unter:
        add(f"   - [{u}]({anker(u)})")
add()

# --- SECTION 1 ---
add(f"## {H1}")
add()
add(f"Diese {N_KAT} Oberflächen stehen in der Web-GUI für Maßnahmenflächen und Nachkartierungen zur Auswahl. Alle Werte stammen aus `materialkatalog_v0_1.json` und `klimacheck:oberflaeche:*` in `materialdatenbank.json`.")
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
add(f"### {H11}")
add()
dicken_cm = [int(round(x * 100)) for x in gitter["dicken_m"]]
unter_cm = [int(round(x * 100)) for x in gitter["untergrenzen_m"]]
pav_nr = [int(k.rsplit(":", 1)[1]) for k in PAV]
tiefe = f"{sum(gitter['dicken_m']):.2f}".replace(".", ",")
add(f"PALM verwendet für alle {len(PAV)} Belagtypen (`pavement_type` {min(pav_nr)}–{max(pav_nr)}) ein festes {N_BS}-Schicht-Bodengitter (`land_surface_model_mod.f90` Z.{gitter['belege'][0]['zeile']}): Schichtdicken **{', '.join(str(x) for x in dicken_cm)} cm** (Untergrenzen {', '.join(str(x) for x in unter_cm)} cm, Gesamttiefe {tiefe} m). Für jede Schicht sind effektive Wärmeleitfähigkeit $\\lambda$ [W/(m·K)] und volumetrische Wärmekapazität $C$ [MJ/(m³·K)] aus `pavement_subsurface_pars_1` und `pavement_subsurface_pars_2` hinterlegt; Schicht {N_BS} (`{dicken_cm[-1]} cm`) nutzt den natürlichen `soil_type` des Falls.")
add()
add(f"| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | Schichten 1–{N_BS}: λ [W/(m·K)] / C [MJ/(m³·K)] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | --- |")

for idx in (int(k.rsplit(":", 1)[1]) for k in PAV):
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
add(f"### {H12}")
add()
add(f"Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`vegetation_pars`, Belege {zeilen('palm:vegetation_pars:', 'land_surface_model_mod.f90')}) und `radiation_model_mod.f90` (`albedo_pars`, {zeilen('palm:vegetation_pars:', 'radiation_model_mod.f90')}).")
add()
add("| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | LAI [m²/m²] | Bedeckung | r_min [s/m] | C_skin [J/(m²·K)] | λ_stab [W/(m²·K)] | λ_instab [W/(m²·K)] | VPD-Fakt. | Wurzelanteile (Referenzschichten) |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")

for idx in (int(k.rsplit(":", 1)[1]) for k in VEG):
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
add(f"### {H13}")
add()
add(f"Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`water_pars`, Belege {zeilen('palm:water_pars:', 'land_surface_model_mod.f90')}) und `radiation_model_mod.f90` (`albedo_pars`, {zeilen('palm:water_pars:', 'radiation_model_mod.f90')}).")
add()
add("| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | PALM-Standard-T [K] | λ_Decke [W/(m²·K)] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |")

for idx in (int(k.rsplit(":", 1)[1]) for k in WAS):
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
add(f"## {H2}")
add()
add(f"### {H21}")
add()
add(f"Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`soil_pars`, Belege {zeilen('palm:soil_pars:', 'land_surface_model_mod.f90')}). Die Boden-Thermik berechnet PALM zustandsabhängig aus der aktuellen Bodenfeuchte $\\theta$ nach `regeln.boden_thermik` (`land_surface_model_mod.f90` Z.{db['regeln']['boden_thermik']['belege'][0]['zeile']}): " "$\\rho c = \\rho c_{\\text{soil}}(1-\\theta_{\\text{sat}}) + \\rho c_{\\text{water}}\\theta$, $\\lambda_{\\text{sat}} = \\lambda_{\\text{sm}}^{1-\\theta_{\\text{sat}}}\\lambda_{\\text{water}}^{\\theta}$, $K_e = 1 + \\log_{10}(\\max(0.1, \\theta/\\theta_{\\text{sat}}))$, $\\lambda = K_e(\\lambda_{\\text{sat}} - \\lambda_{\\text{dry}}) + \\lambda_{\\text{dry}}$.")
add()
add("| Typ | Name | θ_sat [m³/m³] | Feldkapazität θ_fc [m³/m³] | Welkepunkt θ_wp [m³/m³] | Restwasser θ_res [m³/m³] | K_sat [m/s] | vg_α [1/m] | vg_l [-] | vg_n [-] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

for idx in (int(k.rsplit(":", 1)[1]) for k in SOIL):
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

add(f"### {H22}")
add()
add(f"Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Belege {zeilen('palm:gruensubstrat:', 'urban_surface_mod.f90')}, USM van-Genuchten-Substrate für Gründächer und Fassadenbegrünung).")
add()
add("| Typ | Name | θ_sat [m³/m³] | Feldkapazität θ_fc [m³/m³] | Welkepunkt θ_wp [m³/m³] | Restwasser θ_res [m³/m³] | K_sat [m/s] | vg_α [1/m] | vg_l [-] | vg_n [-] |")
add("| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

for idx in (int(k.rsplit(":", 1)[1]) for k in GS):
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
add(f"## {H3}")
add()
add(f"### {H31}")
add()
gt_nr = [int(k.rsplit(":", 1)[1]) for k in GT]
geb = kat.get("gebaeude", {})
add(f"Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (`building_pars`, Belege {zeilen('palm:gebaeudetyp:', 'urban_surface_mod.f90')}; PALM-Standardtypen {min(gt_nr)}–{max(gt_nr)} nach Baujahr/Nutzung: 1–3 Wohngebäude vor 1950 / 1950–2000 / ab 2000, 4–6 Büro/Gewerbe/Schule vor 1950 / 1950–2000 / ab 2000, 7 Altbau/Sonderbau). KlimaCheck verwendet laut `materialkatalog_v0_1.json` (`gebaeude`) `building_type={geb.get('palm_building_type')}` ({esc(geb.get('palm_name'))}){' als Annahme' if geb.get('annahme') else ''}: {esc(geb.get('hinweis'))}.")
add()
add("| Typ | Wandanteil OG/EG | Fensteranteil OG/EG | Grünanteil Wand/Dach | ε Wand / Fenster / Grün | τ Fenster | z0m / z0h [m] | Albedo-Typ Wand / Fenster / Grün | T_innen Sommer / Winter [K] | EG-Höhe [m] |")
add("| ---: | --- | --- | --- | --- | ---: | --- | --- | --- | ---: |")

for idx in gt_nr:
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
add(f"### {H32}")
add()
add(f"Für jeden der {len(GT)} Gebäudetypen definiert PALM {len(GA_ARTEN)} Bauteilaufbauten mit je {je(GA_SCHICHTEN)} Schichten ({', '.join(f'`{a}`' for a in GA_ARTEN)}) in `urban_surface_mod.f90` (Belege {zeilen('palm:gebaeudeaufbau:', 'urban_surface_mod.f90')}). Die nachfolgende Tabelle listet alle {len(GA)} Aufbauten mit Albedo, Emissivität und den {je(GA_SCHICHTEN)} effektiven Materialschichten (außen nach innen: Dicke [cm], $\\lambda$ [W/(m·K)], $C$ [kJ/(m³·K)] — Rohwert aus `building_hcap` in `urban_surface_mod.f90` ({zeilen('palm:gebaeudestoff:', 'urban_surface_mod.f90')}), in `building_pars` entsprechend als $10^3 \\times$ in J/(m³·K) geführt).")
add()
_n = max(GA_SCHICHTEN)
_kopf = ["Schicht 1 (außen)"] + [f"Schicht {i}" for i in range(2, _n)] + [f"Schicht {_n} (innen)"]
add(f"| Aufbau-ID | Albedo (Typ) | Emissivität | {' | '.join(_kopf)} |")
add("| --- | --- | ---: |" + " --- |" * _n)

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
    while len(sch_cells) < max(GA_SCHICHTEN):
        sch_cells.append("–")
    add(f"| `{k}` | {alb_str} | {fmt_num(emi,3)} | {' | '.join(sch_cells)} |")

add()
add(f"### {H33}")
add()
add(f"Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Belege {zeilen('palm:gruendach:', 'urban_surface_mod.f90')}).")
add()
add("| ID | Bezeichnung | LAI [m²/m²] | Substratschichten (Dicke [cm] & Substrat-Referenz) |")
add("| --- | --- | ---: | --- |")
for k in GD:
    gd = E.get(k, {})
    lai = get_val(gd, "lai")
    sch = [f"S{s['index']+1}: {fmt_num(s['dicke_m']*100,1)}cm (`{s['material_ref']}`)" for s in gd.get("schichten", [])]
    add(f"| `{k}` | {esc(gd.get('name'))} | {fmt_num(lai,2)} | {esc('; '.join(sch))} |")

add()
add("*Betrieblicher Hinweis (Gründach-Stabilität in PALM 25.10.1):* Bei Maßnahmen mit Gründach (`gruendach`) in der Web-GUI ist zu beachten, dass extrem trockene oder numerisch steife USM-Gründachkonfigurationen in PALM 25.10.1 ohne passende Substratfeuchte-/Zeitschritt-Abstimmung instabil werden können (vgl. PALM-Setup-Crosscheck).")
add()

# --- SECTION 4 ---
add(f"## {H4}")
add()
add(f"### {H41}")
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
add(f"### {H42}")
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
add(f"## {H5}")
add()
add(f"Diese {N_VORLAGEN} Einträge ({', '.join(f'`{v[2]}*`' for v in VORLAGEN)}) bilden die belegten System-Vorlagen im Materialeditor (`materialdatenbank.json`); die Belege nennen ihre Originalquelle.")
add()

def render_template_section(title, anchor_num, prefix):
    ks = sorted(k for k in E if k.startswith(prefix))
    add(f"### {H5X[prefix]}")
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

for _titel, _num, _pre in VORLAGEN:
    render_template_section(_titel, _num, _pre)

# --- SECTION 6 ---
add(f"## {H6}")
add()
add(f"### 6.1 Datenquellen aus `materialdatenbank.json` ({len(db.get('quellen', {}))} Einträge)")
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
_genannt = sorted(set(re.findall(r"[A-Za-z_]\w*", "\n".join(lines))) & BIBKEYS)
add(f"Alle {len(_genannt)} Literatur- und Regelwerkskürzel in den Tabellen ({', '.join(f'`{k}`' for k in _genannt)}) sind vollständig in APA 7 in [literatur.md](literatur.md) und maschinenlesbar in [literatur.bib](literatur.bib) nachgewiesen.")
add()

out_path = ARGS.ziel
out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Wrote {out_path} ({len(lines)} lines, {out_path.stat().st_size} bytes)")
