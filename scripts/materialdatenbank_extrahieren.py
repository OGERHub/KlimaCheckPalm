#!/usr/bin/env python3
"""Gemeinsame Materialdatenbank aus vorhandenen Definitionen extrahieren.

Liest ausschließlich explizite Quellen; startet keine Modelle und verändert keine
Eingabedatei. Bestehende PALM-Tabellen- und ENVI-met-Listenleser werden verwendet.
Die Ausgabe wird noch von keinem produktiven Modellpfad eingelesen.
"""
from __future__ import annotations

import argparse
import ast
import bisect
import copy
import csv
import hashlib
import importlib.util
import io
import json
import math
import re
import subprocess
import sys
import types
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "site/gemeinsam/scripts"))
sys.path.insert(0, str(REPO / "core"))
from palm_materialwerte import tabelle  # noqa: E402
from klimacheck_core import materialbestand as mb  # noqa: E402
from klimacheck_core.ablage import wurzel as kc_daten  # noqa: E402
import envimet_parameter as ep  # noqa: E402

UNITS = {
    "albedo": "1", "emissivitaet": "1", "absorption": "1", "transmission": "1",
    "waermeleitfaehigkeit": "W/(m K)", "dichte": "kg/m3",
    "spezifische_waermekapazitaet": "J/(kg K)", "volumetrische_waermekapazitaet": "J/(m3 K)",
    "z0m": "m", "z0h": "m", "lai": "m2/m2", "hoehe": "m", "tiefe": "m",
    "kronendurchmesser": "m", "stammdurchmesser": "m", "kronenverhaeltnis": "1",
    "lad": "m2/m3", "rad": "m2/m3", "saisonfaktoren": "1", "form": "1",
    "vg_alpha": "1/m", "vg_l": "1", "vg_n": "1", "hydraulische_leitfaehigkeit": "m/s",
    "wassergehalt_gesaettigt": "m3/m3", "feldkapazitaet": "m3/m3",
    "welkepunkt": "m3/m3", "restwasser": "m3/m3", "temperatur": "K",
    "bedeckungsgrad": "1", "minimaler_bestandeswiderstand": "s/m",
    "waermeleitwert_decke_stabil": "W/(m2 K)", "waermeleitwert_decke_instabil": "W/(m2 K)",
    "speichertiefe": "m", "waermewiderstand": "m2 K/W",
    "temperaturleitfaehigkeit": "m2/s", "wanddicke": "m", "lai_winter": "m2/m2",
    "vegetationsschichtdicke": "m", "luftspalt": "m", "minimaler_blattwiderstand": "s/m",
}
ENV_NAMES = {
    "Reflection": "albedo", "Albedo": "albedo", "subAlbedo": "albedo",
    "Emissivity": "emissivitaet", "Emissivität": "emissivitaet", "subEmissivity": "emissivitaet",
    "Absorption": "absorption", "Transmission": "transmission", "Transmittance": "transmission",
    "ThermalConductivity": "waermeleitfaehigkeit", "waerme_lf": "waermeleitfaehigkeit",
    "Density": "dichte", "SpecificHeat": "spezifische_waermekapazitaet",
    "volumenw": "volumetrische_waermekapazitaet", "z0_Length": "z0m", "RoughnessLength": "z0m",
    "Height": "hoehe", "Width": "kronendurchmesser", "Depth": "tiefe", "LAI": "lai",
    "LAD-Profile": "lad", "RAD-Profile": "rad", "Season-Profile": "saisonfaktoren",
    "VG_alpha": "vg_alpha", "VG_l": "vg_l", "VG_n": "vg_n", "VG_Ks": "hydraulische_leitfaehigkeit",
    "VG_theta_s": "wassergehalt_gesaettigt", "VG_theta_r": "restwasser", "nfc": "feldkapazitaet",
    "nwilt": "welkepunkt", "ns": "wassergehalt_gesaettigt", "hydro_lf": "hydraulische_leitfaehigkeit",
    "SimplePlantThickness": "vegetationsschichtdicke", "AirGap": "luftspalt", "rs_min": "minimaler_blattwiderstand",
}
CATEGORIES = {"MATERIAL": "material", "SOIL": "boden", "PROFILE": "aufbau",
              "WALL": "aufbau", "PLANT": "pflanze_1d", "PLANT3D": "pflanze_3d", "GREENING": "begruenung"}
PAV = [("z0m", "m"), ("z0h", "m"), ("albedo_typ", "1"), ("emissivitaet", "1")]
SOIL = [("vg_alpha", "1/m"), ("vg_l", "1"), ("vg_n", "1"), ("hydraulische_leitfaehigkeit", "m/s"),
        ("wassergehalt_gesaettigt", "m3/m3"), ("feldkapazitaet", "m3/m3"), ("welkepunkt", "m3/m3"), ("restwasser", "m3/m3")]
VEG = [("minimaler_bestandeswiderstand", "s/m"), ("lai", "m2/m2"), ("bedeckungsgrad", "1"),
       ("leitfaehigkeit_vpd_faktor", "hPa-1"), ("z0m", "m"), ("z0h", "m"),
       ("waermeleitwert_decke_stabil", "W/(m2 K)"), ("waermeleitwert_decke_instabil", "W/(m2 K)"),
       ("strahlungsschwelle", "W/m2"), ("oberflaechenwaermekapazitaet", "J/(m2 K)"),
       ("albedo_typ", "1"), ("emissivitaet", "1")]
WATER = [("temperatur", "K"), ("z0m", "m"), ("z0h", "m"),
         ("waermeleitwert_decke_stabil", "W/(m2 K)"), ("waermeleitwert_decke_instabil", "W/(m2 K)"),
         ("albedo_typ", "1"), ("emissivitaet", "1")]
SOLWEIG_SOURCES = {
    "UMEP": ("0a4b7f97391ac1b9188ee49aa76f078bb3d389de", ["LICENSE", "SOLWEIG/landcoverclasses_2016a.txt", "SOLWEIG/solweig.py", "SOLWEIG/SOLWEIGpython/Tgmaps_v1.py"]),
    "UMEP-processing": ("a7798db1698c29fa5ba667e082e7ad564c20e8e8", ["LICENSE", "processor/parametersforsolweig.json"]),
    "solweig": ("c76dacf48dcdac9decda1353348a68df4789482b", ["LICENSE", "CITATION.cff", "pyproject.toml", "pysrc/solweig/data/default_materials.json", "pysrc/solweig/models/materials.py", "pysrc/solweig/constants.py", "pysrc/solweig/components/ground_scheme.py", "pysrc/solweig/components/ground.py", "docs/physics/ground_temperature.md"]),
}


def fetch_solweig(folder):
    """Explizit angeforderte Originaldateien, feste gepruefte Commits, kein Fremdcodeimport."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, (commit, paths) in SOLWEIG_SOURCES.items():
        for relative in paths:
            url = f"https://raw.githubusercontent.com/UMEP-dev/{name}/{commit}/{relative}"
            request = urllib.request.Request(url, headers={"User-Agent": "KlimaCheck-Materialextraktion"})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
            path = folder/name/relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        (folder/(name+"-manifest.json")).write_text(json.dumps(dict(repository=f"https://github.com/UMEP-dev/{name}",commit=commit,gelesene_dateien=paths),indent=2)+"\n")


def json_lines(text):
    """JSON-Pointer auf echte Dateizeilen abbilden, auch bei wiederholten Schluesseln."""
    decoder = json.JSONDecoder()
    newlines = [i for i,c in enumerate(text) if c=="\n"]
    locations = {}
    def skip(pos):
        while pos<len(text) and text[pos].isspace():pos+=1
        return pos
    def visit(pos, pointer):
        pos=skip(pos);locations[pointer]=bisect.bisect_right(newlines,pos)+1
        if text[pos]=="{":
            pos=skip(pos+1)
            while text[pos]!="}":
                key,end=decoder.raw_decode(text,pos);pos=skip(end)
                if text[pos]!=":":raise ValueError("Ungueltiges JSON")
                pos=visit(pos+1,pointer+"/"+key.replace("~","~0").replace("/","~1"));pos=skip(pos)
                if text[pos]==",":pos=skip(pos+1)
                else:break
            return pos+1
        if text[pos]=="[":
            pos=skip(pos+1);index=0
            while text[pos]!="]":
                pos=visit(pos,pointer+"/"+str(index));index+=1;pos=skip(pos)
                if text[pos]==",":pos=skip(pos+1)
                else:break
            return pos+1
        return decoder.raw_decode(text,pos)[1]
    visit(0,"")
    return locations


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scalar(value):
    """Nur Zahlen/Listen umwandeln, niemals Quelltext ausführen."""
    if isinstance(value, (int, float, list, dict, bool)) or value is None:
        return value
    s = str(value).strip()
    try:
        f = float(s)
        return f if math.isfinite(f) else None
    except ValueError:
        return s


def literal_constants(path):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    result = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for name in node.targets:
            if isinstance(name, ast.Name):
                try:
                    result[name.id] = (ast.literal_eval(node.value), node.lineno)
                except (ValueError, TypeError):
                    pass
    return result


def raster_materialcodes(text, katalog):
    """Bekannte Katalogableitung statisch erkennen; Rasterizer nicht importieren."""
    tree = ast.parse(text)
    value = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "CODES" for t in n.targets))
    if isinstance(value, ast.Dict):
        return ast.literal_eval(value)
    expected = ast.parse('{m["name"]: int(c) for c, m in lade_katalog()["materialien"].items()}', mode="eval").body
    imported = any(isinstance(n, ast.ImportFrom) and n.module == "klimacheck_core.standort"
                   and any(a.name == "lade_katalog" and a.asname is None for a in n.names)
                   for n in tree.body)
    if imported and ast.dump(value) == ast.dump(expected):
        return {m["name"]: int(c) for c, m in katalog["materialien"].items()}
    raise ValueError("Unbekannte CODES-Ableitung; zuerst Rasterizer-Zuordnung prüfen")


class Database:
    def __init__(self):
        self.sources, self.records, self.rules, self.coverage, self.findings = {}, {}, {}, [], []
        self._json_positions = {}

    def source(self, path, family="repository", root=REPO, version=None, license_name=None, url=None):
        path, root = Path(path), Path(root)
        relative = path.relative_to(root).as_posix()
        sid = family + ":" + relative
        if sid not in self.sources:
            self.sources[sid] = {"pfad": relative, "familie": family, "sha256": sha(path),
                                 "version": version, "lizenz": license_name or "nicht gesondert geklaert"}
            if url:
                self.sources[sid]["url"] = url
            if path.suffix==".json":
                self._json_positions[sid]=json_lines(path.read_text())
        return sid

    def evidence(self, sid, line=1, **kwargs):
        if "json_pointer" in kwargs:
            line=self._json_positions.get(sid,{}).get(kwargs["json_pointer"],line)
        return dict(quelle=sid, zeile=int(line), **kwargs)

    def record(self, ident, category, name, **kwargs):
        if ident not in self.records:
            self.records[ident] = dict(id=ident, kategorie=category, name=name,
                                       eigenschaften={}, quellparameter={}, belege=[], **kwargs)
        return self.records[ident]

    def put(self, record, key, value, evidence, unit=None, status="uebernommen", raw=False):
        is_identifier = raw and (key=="ID" or key.endswith("ID") or key in ["soilprofil","Materials","Name","Description","AlternativeName","Group","KC_Klasse","Fenster_WALL"])
        value = value if is_identifier else scalar(value)
        prop = dict(wert=value, einheit=unit or UNITS.get(key, "nicht zugeordnet"), status=status,
                    belege=[evidence])
        dest = record["quellparameter" if raw else "eigenschaften"]
        previous = dest.get(key)
        if previous:
            if previous["wert"] == value and previous["einheit"] == prop["einheit"]:
                if evidence not in previous["belege"]:
                    previous["belege"].append(evidence)
                return
            prop["vorherige_angaben"] = previous.get("vorherige_angaben", []) + [
                {k: v for k, v in previous.items() if k != "vorherige_angaben"}]
        dest[key] = prop

    def note(self, ident, kind, text, evidence, consequence):
        self.findings.append(dict(id=ident, art=kind, befund=text, belege=evidence, konsequenz=consequence))

    def count(self, component, before, evidence, scope):
        self.coverage.append(dict(komponente=component, eintraege=len(self.records)-before,
                                  umfang=scope, belege=evidence, status="extrahiert"))


def table_rows(text, name):
    rows, start = tabelle(text, name)
    m = re.search(rf"::\s*{name}\s*=\s*RESHAPE\(\s*\(/(.*?)/\)\s*,", text, re.S)
    data_lines = []
    for offset, line in enumerate(m.group(1).splitlines()):
        if re.search(r"\d[\d.Ee+-]*_wp", line.split("!")[0]):
            data_lines.append(text[:m.start(1)].count("\n") + 1 + offset)
    # Eine Quellenzeile pro Typ ist nur bei den hier verwendeten Tabellen erlaubt.
    if len(data_lines) != len(rows):
        raise ValueError(f"{name}: Tabellenzeilen nicht eindeutig zuordenbar")
    return rows, data_lines, start


def fortran_vector(text, name):
    clean = re.sub(r"!.*", "", text)
    m = re.search(rf"::\s*{name}\s*=\s*(?:&\s*)?\(/(.*?)/\)", clean, re.S)
    if not m:
        raise ValueError(f"Vektor {name} fehlt")
    body = re.sub(r"!.*", "", m.group(1))
    return [float(x.replace("_wp", "")) for x in re.findall(r"[-+]?\d[\d.Ee+-]*_wp", body)], clean[:m.start()].count("\n")+1


def extract_palm(db, root):
    before = len(db.records)
    version = (root/"VERSION").read_text().strip()
    license_name = "GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme)"
    db.source(root/"LICENSE", "palm", root, version, license_name)
    db.source(root/"VERSION", "palm", root, version, license_name)
    src = root/"packages/palm/model/src"
    texts, sids = {}, {}
    for stem in ["land_surface_model_mod", "radiation_model_mod", "urban_surface_mod", "plant_canopy_model_mod"]:
        p = src/(stem+".f90"); texts[stem] = p.read_text(); sids[stem] = db.source(p,"palm",root,version,license_name)
    lsm, rad = texts["land_surface_model_mod"], texts["radiation_model_mod"]
    dz, line = fortran_vector(lsm,"dz_soil_default")
    db.rules["palm_bodengitter"] = dict(dicken_m=dz, untergrenzen_m=[sum(dz[:k+1]) for k in range(len(dz))],
                                       belege=[db.evidence(sids["land_surface_model_mod"],line)])
    tabs = {}
    specs = [("vegetation_pars","oberflaeche",VEG),("soil_pars","boden",SOIL),
             ("pavement_pars","oberflaeche",PAV),("water_pars","wasser",WATER),
             ("albedo_pars","optik",[("albedo","1"),("albedo_langwellig","1"),("albedo_kurzwellig","1"),("albedo_uv","1")])]
    for tab, cat, fields in specs:
        txt, sid = (rad,sids["radiation_model_mod"]) if tab=="albedo_pars" else (lsm,sids["land_surface_model_mod"])
        rows, lines, _ = table_rows(txt,tab); tabs[tab] = rows
        name_table=tab.replace("_pars","_type_name")
        names=re.search(rf"::\s*{name_table}\s*=\s*\(/(.*?)/\)",lsm,re.S)
        names=[v.strip() for v in re.findall(r"'([^']+)'",names.group(1))] if names else []
        if len(rows[0]) != len(fields):
            raise ValueError(f"{tab}: Anzahl Parameter geaendert")
        for index,(row,ln) in enumerate(zip(rows,lines),1):
            label=names[index] if len(names)>index else f"PALM {tab}, Typ {index}"
            rec=db.record(f"palm:{tab}:{index}",cat,label, zuordnungen={"palm_tabelle":tab,"palm_typ":index})
            ev=db.evidence(sid,ln,tabelle=tab,typ=index);rec["belege"].append(ev)
            for (key,unit),value in zip(fields,row):db.put(rec,key,value,ev,unit,"modellvorgabe")
    for tab in ["pavement_pars","vegetation_pars","water_pars"]:
        for i,row in enumerate(tabs[tab],1):
            rec=db.records[f"palm:{tab}:{i}"];at=int(rec["eigenschaften"]["albedo_typ"]["wert"])
            rec["referenzen"]={"optik":f"palm:albedo_pars:{at}"}
            rec["eigenschaften"]["albedo"]=copy.deepcopy(db.records[f"palm:albedo_pars:{at}"]["eigenschaften"]["albedo"])
    lam,ll,_=table_rows(lsm,"pavement_subsurface_pars_1");rho,rl,_=table_rows(lsm,"pavement_subsurface_pars_2")
    for i,(lams,rhos) in enumerate(zip(lam,rho),1):
        rec=db.record(f"palm:belagaufbau:{i}","aufbau",f"PALM Belagaufbau Typ {i}",schichten=[])
        for k,(conduct,cap) in enumerate(zip(lams,rhos)):
            ev=db.evidence(sids["land_surface_model_mod"],ll[i-1],tabelle="pavement_subsurface_pars_1",spalte=k)
            er=db.evidence(sids["land_surface_model_mod"],rl[i-1],tabelle="pavement_subsurface_pars_2",spalte=k)
            if conduct==9999999.9 or cap==9999999.9:
                rec["schichten"].append(dict(index=k,oben_m=sum(dz[:k]),dicke_m=dz[k],
                                             material_ref=None,bedeutung="Bodenart des Falls; kein thermischer Materialwert",belege=[ev,er]))
                continue
            mat=db.record(f"palm:belagstoff:{i}:{k}","material",f"Effektive PALM-Belagsschicht {i}/{k}")
            db.put(mat,"waermeleitfaehigkeit",conduct,ev,status="modellvorgabe")
            db.put(mat,"volumetrische_waermekapazitaet",cap,er,status="modellvorgabe")
            rec["schichten"].append(dict(index=k,oben_m=sum(dz[:k]),dicke_m=dz[k],material_ref=mat["id"],belege=[ev,er]))
        db.records[f"palm:pavement_pars:{i}"]["referenzen"]["aufbau"]=rec["id"]
    root_dist,rdlines,_=table_rows(lsm,"root_distribution")
    ref,refline=fortran_vector(lsm,"zs_ref")
    for i,row in enumerate(root_dist,1):
        rec=db.records[f"palm:vegetation_pars:{i}"]
        db.put(rec,"wurzelanteile_referenzschichten",row,db.evidence(sids["land_surface_model_mod"],rdlines[i-1]),"1","modellvorgabe")
        db.put(rec,"wurzel_referenztiefen",ref,db.evidence(sids["land_surface_model_mod"],refline),"m","modellvorgabe")
    for stem,txt in texts.items():
        rec=db.record(f"palm:konstanten:{stem}","modellparameter",f"PALM {stem}: deklarierte numerische Vorgaben")
        for m in re.finditer(r"(?mi)^\s*(?:REAL\(wp\)|INTEGER\(iwp\))(?:[^\n:]*)::\s*(\w+)\s*=\s*([-+]?\d[\d.Ee+-]*)(?:_wp|_iwp)?\s*(?:!<(.*))?$",txt):
            name,value,comment=m.groups();comment=comment or ""
            if float(value)==9999999.9:continue
            unit=re.search(r"\(([^()]*(?:/|K|W|m3)[^()]*)\)",comment)
            db.put(rec,name,float(value),db.evidence(sids[stem],txt[:m.start()].count("\n")+1,beschreibung=comment.strip()),unit.group(1) if unit else "siehe Quellbeschreibung","modellvorgabe",raw=True)
    lsm_constants=db.records["palm:konstanten:land_surface_model_mod"]["quellparameter"]
    for ident,title,mapping in [
        ("palm:stoff:wasser","Wasser, thermische PALM-Konstanten",{"lambda_h_water":"waermeleitfaehigkeit","rho_c_water":"volumetrische_waermekapazitaet"}),
        ("palm:stoff:bodenmatrix","Bodenmatrix, thermische PALM-Konstanten",{"lambda_h_sm":"waermeleitfaehigkeit","rho_c_soil":"volumetrische_waermekapazitaet"})]:
        rec=db.record(ident,"material",title)
        for raw,target in mapping.items():
            prop=lsm_constants[raw];db.put(rec,target,prop["wert"],prop["belege"][0],status="modellvorgabe")
    db.rules["boden_thermik"]=dict(formel_rho_c="rho_c_soil*(1-theta_sat)+rho_c_water*theta",
        formel_lambda_sat="lambda_h_sm**(1-theta_sat)*lambda_h_water**theta",
        formel_ke="1+log10(max(0.1,theta/theta_sat))",formel_lambda="ke*(lambda_sat-lambda_h_dry)+lambda_h_dry",
        belege=[db.evidence(sids["land_surface_model_mod"],3788)],hinweis="PALM-Quellformel uebernommen; theta und theta_sat sind fall-/zustandsabhaengig. Keine konstante Leitfaehigkeit fuer feuchten Boden erfunden.")
    extract_usm(db,texts["urban_surface_mod"],sids["urban_surface_mod"])
    extract_csd(db,root,version,license_name)
    db.count("PALM/palm_csd",before,list(sids.values()),"Alle LSM-/RTM-Typentabellen, Belag- und Gebaeudeschichten, Dachsubstrate, Bodenhydraulik, Wurzeln, Baum- und Profilvorgaben; keine Modellrechnung")


def extract_usm(db,text,sid):
    soil,lines,_=table_rows(text,"soil_pars");water,wlines,_=table_rows(text,"m_soil_pars")
    for i,(a,b) in enumerate(zip(soil,water),1):
        rec=db.record(f"palm:gruensubstrat:{i}","boden",f"PALM USM Gruensubstrat {i}")
        for (key,unit),value in zip(SOIL,a+b):db.put(rec,key,value,db.evidence(sid,lines[i-1] if key in dict(SOIL[:4]) else wlines[i-1]),unit,"modellvorgabe")
    start=text.index(" SUBROUTINE usm_define_pars");end=text.index(" END SUBROUTINE usm_define_pars",start)
    body=text[start:end]
    matrices={}
    for m in re.finditer(r"(?m)^\s*(building_\w+)\s*\(([^\n]*?)\)\s*=\s*&?\s*\(/(.*?)/\)",body,re.S):
        name,selector,values=m.groups();clean=re.sub(r"!.*","",values).replace("&","").replace("_wp","").replace("_iwp","")
        numbers=[float(v.strip()) for v in clean.split(",") if v.strip()]
        ln=text[:start+m.start()].count("\n")+1
        if name=="building_pars":
            typ=int(selector.split(",")[1]);rec=db.record(f"palm:gebaeudetyp:{typ}","modellparameter",f"PALM Gebaeudetyp {typ}")
            for match in re.finditer(r"([-+]?\d[\d.Ee+-]*)_wp.*?!<\s*parameter\s+(\d+)\s*-\s*\[([^]]+)\]\s*(.*)",values):
                val,index,unit,desc=match.groups()
                db.put(rec,f"building_pars[{index}]",float(val),db.evidence(sid,text[:start+m.start(3)+match.start()].count("\n")+1,beschreibung=desc.strip()),unit,"modellvorgabe",raw=True)
        elif selector.endswith("1:7") and len(numbers)==7:
            sel=selector[:-4].rstrip(",").strip().replace(" ","");matrices[(name,sel)]=(numbers,ln)
            for typ,val in enumerate(numbers,1):
                rec=db.record(f"palm:gebaeudetyp:{typ}","modellparameter",f"PALM Gebaeudetyp {typ}")
                db.put(rec,f"{name}({sel})",val,db.evidence(sid,ln),"siehe Quellbeschreibung","modellvorgabe",raw=True)
        else:
            raise ValueError(f"Unverstandene USM-Tabellenzuweisung {name}({selector})")
    for kind in ["wall_gfl","wall_agfl","wall_roof","win_gfl","win_agfl","win_roof"]:
        for typ in range(1,8):
            rec=db.record(f"palm:gebaeudeaufbau:{kind}:{typ}","aufbau",f"PALM {kind}, Gebaeudetyp {typ}",schichten=[])
            above=0.
            for k in range(4):
                vals,ln=matrices[("building_depth",f"ind_{kind},{k}")];depth=vals[typ-1]
                cond,cl=matrices[("building_hcond",f"ind_{kind},{k}")];caps,hl=matrices[("building_hcap",f"ind_{kind},{k}")]
                mat=db.record(f"palm:gebaeudestoff:{kind}:{typ}:{k}","material",f"Effektiver PALM-Baustoff {kind}/{typ}/{k}")
                db.put(mat,"waermeleitfaehigkeit",cond[typ-1],db.evidence(sid,cl),status="modellvorgabe")
                db.put(mat,"volumetrische_waermekapazitaet",caps[typ-1],db.evidence(sid,hl),status="modellvorgabe")
                rec["schichten"].append(dict(index=k,oben_m=above,dicke_m=round(depth-above,12),material_ref=mat["id"],belege=[db.evidence(sid,ln)]));above=depth
            for var,key,unit in [("building_emis","emissivitaet","1"),("building_alb_type","albedo_typ","1")]:
                vals,ln=matrices[(var,f"ind_{kind}")];db.put(rec,key,vals[typ-1],db.evidence(sid,ln),unit,"modellvorgabe")
            at=int(rec["eigenschaften"]["albedo_typ"]["wert"]);rec["referenzen"]={"optik":f"palm:albedo_pars:{at}"}
            rec["eigenschaften"]["albedo"]=copy.deepcopy(db.records[f"palm:albedo_pars:{at}"]["eigenschaften"]["albedo"])
    for name,selector,substrate in [("extensiv","== 2.0_wp",3),("intensiv","ELSE",6)]:
        begin=text.index("!--       "+("Extensive" if name=="extensiv" else "Intensive")+" green roof")
        block=text[begin:text.index("ELSE" if name=="extensiv" else "ENDIF",begin)]
        lai=re.search(r"%lai\(m\)\s*=\s*([\d.]+)_wp",block)
        depths=[float(v) for v in re.findall(r"%zw_green\([^\n=]+\)\s*=\s*([\d.]+)_wp",block)]
        rec=db.record(f"palm:gruendach:{name}","begruenung",f"PALM Gruendach {name}",schichten=[])
        ev=db.evidence(sid,text[:begin].count("\n")+1)
        db.put(rec,"lai",float(lai.group(1)),ev,status="modellvorgabe")
        for k,d in enumerate(depths):rec["schichten"].append(dict(index=k,oben_m=depths[k-1] if k else 0,dicke_m=d-(depths[k-1] if k else 0),material_ref=f"palm:gruensubstrat:{substrate}",belege=[ev]))


def extract_csd(db,root,version,license_name):
    folder=root/"packages/static_driver/palm_csd/palm_csd/data"
    for file in ["tree_defaults.csv","value_defaults.csv"]:
        p=folder/file;sid=db.source(p,"palm",root,version,license_name)
        lines=p.read_text().splitlines();clean=[(i,line) for i,line in enumerate(lines,1) if line.strip() and not line.startswith("#")]
        reader=csv.DictReader(io.StringIO("\n".join(line for _,line in clean)),skipinitialspace=True)
        for i,row in enumerate(reader):
            row={k.strip():str(v).strip() for k,v in row.items() if k is not None};ev=db.evidence(sid,clean[i+1][0])
            if file=="tree_defaults.csv":
                genus=row["species"];rec=db.record("pflanze:palm:"+genus,"pflanze_3d",genus,zuordnungen={"palm_tree_type":i,"gattung":genus})
                names={"height":"hoehe","crown_diameter":"kronendurchmesser","trunk_diameter":"stammdurchmesser","shape":"form","crown_ratio":"kronenverhaeltnis","lai_summer":"lai","lai_winter":"lai_winter"}
                for key,value in row.items():
                    if key=="species":continue
                    db.put(rec,names.get(key,key),value,ev,UNITS.get(names.get(key,key),"1"),"modellvorgabe")
            else:
                rec=db.record("palm:csd:wertebereiche","modellparameter","palm_csd Wertebereiche und Vorgaben")
                db.put(rec,row["variable"],{k:scalar(v) if v!="None" else None for k,v in row.items() if k!="variable"},ev,"siehe Kommentar","modellvorgabe",raw=True)
    p=REPO/"core/klimacheck_core/baumbibliothek.json";sid=db.source(p);data=json.loads(p.read_text())
    for genus,values in data["gattungen"].items():
        rec=db.records.get("pflanze:palm:"+genus)
        if rec is None:raise ValueError(f"Projektgattung {genus} fehlt in palm_csd")
        line=next(i for i,l in enumerate(p.read_text().splitlines(),1) if '"'+genus+'"' in l)
        ev=db.evidence(sid,line,json_pointer="/gattungen/"+genus,literatur=values.get("quelle",""))
        for key,value in values.items():
            if key in ("quelle","art"):continue
            db.put(rec,key,value,ev,status="literaturgestuetzter_projektwert")
        if values.get("art"):rec["art"]=values["art"]


def extract_envimet(db,lists):
    before=len(db.records)
    # Vorhandener Legacy-Parser: nur seine reinen Lesehelfer, nicht make_catalog().
    parser=REPO/"legacy/klimacheck-v0.8/scripts/import_envi_materials.py"
    spec=importlib.util.spec_from_file_location("kc_legacy_material_reader",parser)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    p=REPO/"legacy/klimacheck-v0.8/source/database_withAGs_species.edb";raw=p.read_text(encoding="utf-8-sig")
    sid=db.source(p,license_name="ENVI-met-Datenbank; Weitergaberechte nicht aus Datei ableitbar")
    for cls in ["MATERIAL","SOIL","PROFILE","WALL","PLANT","GREENING"]:
        for match in re.finditer(fr"<{cls}\s*>(.*?)</{cls}\s*>",raw,re.I|re.S):
            block=match.group(1);ident=mod.field(block,"ID").upper()
            if not ident:
                db.rules.setdefault("envimet_quellbloecke_ohne_kennung",[]).append(dict(
                    klasse=cls,belege=[db.evidence(sid,raw[:match.start()].count("\n")+1)],
                    originalfelder={m.group(1):m.group(2).strip() for m in re.finditer(r"<([^<>/\s]+)>\s*([^<>]*)</\1>",block,re.S)},
                    status="Quellblock ohne Kennung; kein referenzierbarer Materialeintrag"))
                continue
            rec=db.record(f"envimet:{cls}:{ident}",CATEGORIES[cls],mod.field(block,"Description") or mod.field(block,"Name") or ident,
                          zuordnungen={"envimet_klasse":cls,"envimet_id":ident})
            for m in re.finditer(r"<([^<>/\s]+)>\s*([^<>]*)</\1>",block,re.S):
                key,val=m.groups();ev=db.evidence(sid,raw[:match.start(1)+m.start()].count("\n")+1,klasse=cls,kennung=ident,parameter=key)
                env_put(db,rec,key,val.strip(),ev,"Datenbankwert; unabhaengiger Nachweis nicht mitgeliefert")
    plantp=REPO/"legacy/klimacheck-v0.8/app/plant_library/catalog.json";ps=db.source(plantp)
    for i,p in enumerate(json.loads(plantp.read_text())):
        ident=p["id"].upper();rec=db.record(f"envimet:PLANT3D:{ident}","pflanze_3d",p["name"],zuordnungen={"envimet_klasse":"PLANT3D","envimet_id":ident})
        rec["darstellung_quelle"]="ENVI-met-Voxelkrone; keine parametrisierte PALM-Krone daraus abgeleitet"
        for key,value in p.items():
            if key in ["id","key","name"]:continue
            db.put(rec,key,value,db.evidence(ps,json_pointer=f"/{i}/{key}"),"siehe Feldname","legacy_import",raw=True)
        names={"height_m":"hoehe","width_m":"kronendurchmesser","depth_m":"tiefe","albedo":"albedo","leaf_transmittance":"transmission"}
        for key,target in names.items():
            if p.get(key) is not None:db.put(rec,target,p[key],db.evidence(ps,json_pointer=f"/{i}/{key}"),status="legacy_import")
    base=["ENVI_met_PALM_Material_Literaturmatrix.xlsx","ENVI_met_Plants_Greenings_Quellenmatrix.xlsx",
          "vg_projektboeden.csv","pflanzen_zuordnung.csv","default_wand_000000.csv","fenster_zuordnung.csv","material_quellen.csv"]
    available=[lists/name for name in base if (lists/name).exists()]
    discovered=sorted(p for p in lists.iterdir() if p.suffix.lower() in [".csv",".tsv",".xlsx"])
    if set(discovered)!=set(available):raise ValueError("Neue/unbekannte Parameterlisten: Reihenfolge und Rolle zuerst pruefen")
    merged=ep.lies_listen(available)  # bestehende Konflikt-/Korrekturlogik, keine eigene Auswahlregel
    evidence_map={}
    for path in available:
        sid=db.source(path,"projektlisten",lists,license_name="Projektparameter; jeweilige Originalquelle je Wert")
        rows,overview=ep._zeilen_xlsx(path) if path.suffix==".xlsx" else ep._zeilen_csv(path)
        for i,row in enumerate(rows,2):
            cls,ident,key=(str(row.get(k) or "").strip() for k in ["Typ","Kennung","Parameter"])
            if not cls or not ident or not key:continue
            variant=int(row.get("Variante") or 1);suffix=f":variante:{variant}" if variant>1 else ""
            rec=db.record(f"envimet:{cls}:{ident}"+suffix,CATEGORIES.get(cls,"modellparameter"),str(row.get("Beschreibung") or ident),
                          zuordnungen={"envimet_klasse":cls,"envimet_id":ident,"variante":variant})
            if variant>1:rec["auswahl_offen"]="Kennung mehrdeutig; vorhandener Adapter verwirft Mehrdeutigkeit"
            ev=db.evidence(sid,i,**({"blatt":"Parameterwerte" if "Material_Literaturmatrix" in path.name else "Detailparameter"} if path.suffix==".xlsx" else {}),
                           originalquelle=str(row.get("Original-Quelle") or ""),datenstatus=str(row.get("Datenstatus") or ""))
            if row.get("Externe Referenz"):ev["literatur"]=str(row["Externe Referenz"])
            if row.get("Link"):ev["literaturlink_ungeprueft"]=str(row["Link"])
            # Rohangaben mit Varianten und verworfenen Korrekturen bleiben erhalten.
            env_put(db,rec,key,row["Wert"],ev,str(row.get("Datenstatus") or "Projektliste"),raw_only=True,unit=row.get("Einheit"))
            if variant==1:evidence_map.setdefault((cls,ident,key),[]).append((str(row["Wert"]),str(row.get("Einheit") or ""),ev))
    for (cls,ident),entry in merged.items():
        rec=db.records[f"envimet:{cls}:{ident}"];rec["pruefstatus_quelle"]=entry.pruefstatus;rec["warnung_quelle"]=entry.warnung
        if entry.varianten>1:rec["auswahl_offen"]=f"{entry.varianten} Varianten; durch Adapter nicht eindeutig aufloesbar"
        for key,prop in entry.werte.items():
            candidates=[e for v,u,e in evidence_map[(cls,ident,key)] if v==str(prop.wert) and u==prop.einheit]
            if not candidates:raise ValueError(f"Herkunft des aufgeloesten Parameters {cls}/{ident}/{key} fehlt")
            env_put(db,rec,key,prop.wert,candidates[-1],prop.status,unit=prop.einheit)
        rec["korrekturen_adapter"]=entry.korrekturen
        if cls=="SOIL":
            rec["nutzung_aktueller_adapter"]={
                "natuerlicher_boden":"Hydraulische Parameter aus dieser Definition; thermische Werte aus PALM-Konstanten und aktuellem Wassergehalt",
                "versiegelte_schicht":"waerme_lf und volumenw; volumenw wird mit 10^6 in SI umgerechnet"}
            phase=rec["quellparameter"].get("versiegelung",{}).get("wert")
            thermal=rec["eigenschaften"].get("waermeleitfaehigkeit")
            if phase==0 and thermal and thermal["wert"]==0:
                thermal["wert"]=None
                thermal["status"]="Quellfeld 0 ist hier kein verwendbarer thermischer Stoffwert; PALM berechnet feuchteabhaengig. Originalwert steht in quellparameter."
    build_env_stacks(db)
    build_plant_profiles(db)
    # Uebersetzung bestehender Klassen pruefen, ohne einen Standort und seine Raster zu lesen.
    result=ep.uebersetze({key:1 for key in merged if key[0] in ep.KLASSEN_MIT_REGEL},merged)
    for key,val in result.saetze.items():
        cls,ident=key.split("/",1);rec=db.records.get(f"envimet:{cls}:{ident}")
        if rec:
            rec["adapter_aufgeloest"]=val
            rec["adapter_aufgeloest_hinweis"]="Probe ohne konkrete Domain: Anzahl=1; Heckenbreite, Position und Zellnutzung nicht bestimmt"
    for rec in db.records.values():
        if rec.get("zuordnungen",{}).get("envimet_klasse")!="SOIL":continue
        for key in ["waermeleitfaehigkeit","volumetrische_waermekapazitaet"]:
            prop=rec["eigenschaften"].get(key)
            if prop and isinstance(prop["wert"],(int,float)) and prop["wert"]<=0:
                prop["nicht_als_stoffwert_verwendbarer_quellwert"]=prop["wert"]
                prop["wert"]=None
                prop["status"]="Thermischer Quellwert nicht positiv; bleibt im Originalparameter erhalten. Kein aufgeloester physikalischer Stoffwert."
    db.rules["envimet_adapter_pruefung"]={"luecken":result.luecken,"warnungen":result.warnungen}
    db.count("ENVI-met und Projektlisten",before,[sid],"Alle vorhandenen sechs Legacy-EDB-Klassen, 3D-Pflanzenmetadaten, alle sieben aktuellen Listen samt Varianten/Korrekturen; Klassenuebersetzung mit bestehendem Adapter")
    return merged


FREI_SCHLUESSEL = re.compile(r"\[([A-Za-z0-9_]+)\]")
ENVI_QUELLEN_MB = mb.ENVI_QUELLEN
PROJEKT_KATEGORIE = {"MATERIAL": "material", "SOIL": "boden", "PROFILE": "aufbau", "WALL": "aufbau", "PLANT": "pflanze_1d"}


def _bibschluessel():
    return set(re.findall(r"@\w+\{([^,\s]+),", (REPO/"docs/literatur/literatur.bib").read_text(encoding="utf-8")))


def _frei(ev, bib):
    """Beleg mit freier Quelle: Literaturschlüssel aus literatur.bib oder PALM-Quellstand."""
    q = ENVI_HINWEIS.sub("", str(ev.get("originalquelle", "")))
    if re.search(r"\.edb|Datenbank|database", q, re.I) or ENVI_QUELLEN_MB.search(str(ev.get("quelle", ""))):
        return False                                   # Wert der ENVI-met-Datenbank, auch mit Literaturhinweis daneben
    return any(k in bib for k in FREI_SCHLUESSEL.findall(q)) or "PALM" in q


ENVI_HINWEIS = re.compile(r";\s*(ENVI-met-Ausgangswert|Wert wie ENVI-met-Datenbank)\b.*$")


def _ohne_envimet(ev):
    """Beleg ohne Rückübertragungsvermerk: ENVI-met-Ausgangswerte stehen nur im lokalen Teil."""
    ev = copy.deepcopy(ev)
    if ev.get("originalquelle"):
        ev["originalquelle"] = ENVI_HINWEIS.sub("", str(ev["originalquelle"]))
    return ev


def _slug(text):
    tr = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss", "Ä": "ae", "Ö": "oe", "Ü": "ue"})
    s = re.sub(r"[^a-z0-9]+", "_", str(text).translate(tr).lower()).strip("_")
    return s or "ohne_name"


def projekt_nutzung(daten):
    """(Klasse, Kennung) -> Projekte, deren Standortpaket die ENVI-met-Kennung nutzt (bericht.json)."""
    nutzung = {}
    for bericht in sorted(Path(daten).glob("projekte/*/paket/bericht.json")):
        projekt = bericht.parent.parent.name
        b = json.loads(bericht.read_text(encoding="utf-8"))
        for v in (b.get("gebaeudesaetze") or {}).values():
            nutzung.setdefault(("WALL", v), set()).add(projekt)
        for v in (b.get("bodensaetze") or {}).values():
            teile = str(v).split("+")
            nutzung.setdefault(("PROFILE", teile[0]), set()).add(projekt)
            for x in teile[1:]:
                if x and x != "gehoelz":
                    nutzung.setdefault(("PLANT", x), set()).add(projekt)
    return nutzung


def projekt_eintraege(db, daten):
    """Belegte Werte der ENVI-met-Projektmodelle als flache, ENVI-met-freie Einträge.

    Übernommen werden nur Eigenschaften, deren aktueller Wert eine freie Quelle hat (Literatur aus
    literatur.bib oder PALM); Belege auf die ENVI-met-Datenbank und Vorwerte fallen weg. Die
    ENVI-met-Kennung bleibt Zuordnung, die Herkunft nennt Projekte und Liste.
    """
    bib = _bibschluessel()
    nutzung = projekt_nutzung(daten)
    for (cls, ident), projekte in list(nutzung.items()):          # Schichtmaterialien erben die Nutzung
        rec = db.records.get(f"envimet:{cls}:{ident}")
        for lg in (rec or {}).get("schichten", []) or []:
            ref = str(lg.get("material_ref") or "")
            if ref.startswith("envimet:"):
                _, c, i = ref.split(":", 2)
                nutzung.setdefault((c, i), set()).update(projekte)
    for ident in [k for k in db.records if k.split(":")[0] in set(PROJEKT_KATEGORIE.values())]:
        del db.records[ident]                                      # flache Einträge immer neu bilden
    namen, neu = {}, {}
    for ident, rec in sorted(db.records.items()):
        if not ident.startswith("envimet:") or ":variante:" in ident:
            continue
        cls, ken = ident.split(":")[1:3]
        if cls not in PROJEKT_KATEGORIE:
            continue
        eig = {}
        for key, prop in rec["eigenschaften"].items():
            frei = [ev for ev in prop.get("belege", []) if _frei(ev, bib)]
            if frei and prop.get("wert") is not None:
                eig[key] = {k: copy.deepcopy(v) for k, v in prop.items()
                            if k not in ("belege", "vorherige_angaben", "nicht_als_stoffwert_verwendbarer_quellwert")}
                eig[key]["belege"] = [_ohne_envimet(ev) for ev in frei]
                eig[key]["status"] = str(frei[-1].get("datenstatus") or "Literatur- oder PALM-Wert")
        schichten = []
        for lg in rec.get("schichten", []) or []:
            gefiltert = {k: [_ohne_envimet(ev) for ev in lg[k] if _frei(ev, bib)]
                         for k in ("belege", "belege_material", "belege_dicke") if k in lg}
            if not all(gefiltert.values()):
                schichten = None
                break
            schichten.append(dict({k: copy.deepcopy(v) for k, v in lg.items() if k not in gefiltert}, **gefiltert))
        if not eig and not schichten:
            continue
        kat = PROJEKT_KATEGORIE[cls]
        nid = f"{kat}:{_slug(rec['name'])}"
        if nid in namen:
            nid = f"{nid}_{ken.lower()}"
        namen[nid] = ident
        quellen = sorted({str(ev["quelle"]) for p_ in eig.values() for ev in p_["belege"]}
                         | {str(ev["quelle"]) for lg in (schichten or []) for ev in lg["belege"]})
        neu[nid] = dict(id=nid, kategorie=CATEGORIES[cls], name=rec["name"], eigenschaften=eig, quellparameter={},
                        belege=[], zuordnungen={"envimet_klasse": cls, "envimet_id": ken},
                        herkunft={"projekte": sorted(nutzung.get((cls, ken), [])), "listen": quellen,
                                  "hinweis": "Belegte Projektwerte; Material und Aufbau sind die Quelle. Werte der "
                                             "ENVI-met-Datenbank und Vorwerte stehen nur im lokalen Teil."})
        if schichten:
            neu[nid]["schichten"] = schichten
        elif rec.get("schichten"):
            neu[nid]["schichten_hinweis"] = "Schichtaufbau aus dem ENVI-met-Modell ohne freien Beleg; nur im lokalen Teil"
    offen_id = {v: k for k, v in namen.items()}
    for rec in neu.values():
        for lg in rec.get("schichten", []):
            ref = str(lg.get("material_ref") or "")
            if ref.startswith("envimet:"):
                lg["material_ref"] = offen_id.get(ref)
                lg["material_envimet"] = ref.split(":", 2)[2]
    db.records.update(neu)
    db.coverage = [c for c in db.coverage if c["komponente"] != "Belegte Projektmaterialien"]
    db.coverage.append(dict(komponente="Belegte Projektmaterialien", eintraege=len(neu),
                            umfang="Flache Einträge aus den ENVI-met-Projektmodellen, nur Eigenschaften mit Literatur- oder PALM-Beleg; ENVI-met-Kennung als Zuordnung",
                            belege=["projektlisten:material_quellen.csv"], status="abgeleitet"))
    return neu


def einheitenschluessel(unit):
    text = str(unit or "").strip()
    if text in ["–", "-", "0–1", "0-1", "1"]:
        return "1"
    return text.translate(str.maketrans({"³":"3", "²":"2", "⁶":"6", "⁻":"-", "·":""})).replace(" ", "")


def env_normalisiert(key, value, unit):
    """Nur belegte Einheiten umrechnen; Rohwerte bleiben beim Aufrufer erhalten."""
    name = ENV_NAMES[key]
    value = scalar(value)
    if name in ["lad", "rad", "saisonfaktoren"] and isinstance(value, str):
        try:
            value = [float(x.strip()) for x in value.split(",")]
        except ValueError:
            return None, "Quellfeld enthält kein numerisches 1D-Profil; keine Voxelkrone daraus ableiten."
    source = einheitenschluessel(unit)
    target = einheitenschluessel(UNITS[name])
    if key == "hydro_lf":
        factors = {"m/s": 1., "10-6m/s": 1e-6, "10^-6m/s": 1e-6, "1e-6m/s": 1e-6}
    elif key == "volumenw":
        factors = {"106J/(m3K)": 1e6, "10^6J/(m3K)": 1e6, "J/(m3K)": 1.}
    else:
        factors = {target: 1.}
        if target == "1":
            factors.update({"0–1": 1., "0-1": 1.})
    if source not in factors:
        return None, f"Quelleinheit {unit!r} ist für {name} nicht eindeutig nach {UNITS[name]} übersetzbar."
    factor = factors[source]
    if isinstance(value, list):
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in value):
            return None, "Profil enthält nicht numerische oder nicht endliche Werte."
        result = [x * factor for x in value]
    elif isinstance(value, (int, float)) and math.isfinite(value):
        result = value * factor
    else:
        return None, "Quellwert ist keine endliche Zahl."
    return (result, factor), None


def env_put(db,rec,key,value,ev,status,raw_only=False,unit=None):
    db.put(rec,key,value,ev,str(unit or ep.EINHEIT.get((rec["zuordnungen"]["envimet_klasse"],key),"nicht in Quelle benannt")),status,raw=True)
    if raw_only:return
    if key not in ENV_NAMES:return
    name=ENV_NAMES[key];v=scalar(value)
    if name in ["lad","rad","saisonfaktoren"] and isinstance(v,str):
        try:v=[float(x.strip()) for x in v.split(",")]
        except ValueError:return
    if key in ["volumenw", "hydro_lf"]:
        source_unit = unit or ep.EINHEIT.get((rec["zuordnungen"]["envimet_klasse"],key))
        converted, reason = env_normalisiert(key, value, source_unit)
        if reason:
            rec.setdefault("normalisierung_offen", {})[key] = reason
            return
        v, factor = converted
        ev = dict(ev, umrechnung=f"{source_unit} -> {UNITS[name]}; Faktor {factor:g}")
    db.put(rec,name,v,ev,UNITS[name],status)
    derive_heat_capacity(db,rec)


def derive_heat_capacity(db,rec):
    props=rec["eigenschaften"]
    if "dichte" in props and "spezifische_waermekapazitaet" in props:
        rho,c=props["dichte"],props["spezifische_waermekapazitaet"]
        if isinstance(rho["wert"],(int,float)) and isinstance(c["wert"],(int,float)):
            ev=dict(rho["belege"][0],ableitung="rho*c",weitere_belege=c["belege"])
            db.put(rec,"volumetrische_waermekapazitaet",rho["wert"]*c["wert"],ev,status="abgeleitet")


def build_env_stacks(db):
    for rec in list(db.records.values()):
        cls=rec.get("zuordnungen",{}).get("envimet_klasse");raw=rec["quellparameter"]
        if cls not in ["WALL","PROFILE","GREENING"]:continue
        if cls=="GREENING":
            pid=raw.get("SimplePlantID",{}).get("wert")
            if pid:rec["referenzen"]={"pflanze":"envimet:PLANT:"+str(pid).upper()}
            if not raw.get("HasSubstrate",{}).get("wert"):continue
        key={"WALL":"Materials","PROFILE":"soilprofil","GREENING":"SoilID"}[cls]
        if key not in raw:continue
        refs=[x.strip().upper() for x in str(raw[key]["wert"]).split(",")]
        if cls in ["WALL","GREENING"]:
            if "ThicknessLayers" not in raw:continue
            thickness=[float(x) for x in str(raw["ThicknessLayers"]["wert"]).split(",")]
        else:
            if len(refs)!=len(ep.ENVIMET_BODEN_UNTEN):
                rec["schichtluecke"]="Profil hat nicht die 19 vom aktuellen Adapter vorausgesetzten Schichten";continue
            thickness=[b-a for a,b in zip((0.,)+ep.ENVIMET_BODEN_UNTEN[:-1],ep.ENVIMET_BODEN_UNTEN)]
        if len(refs)!=len(thickness):
            rec["schichtluecke"]="Anzahl Materialien und Dicken verschieden";continue
        if cls in ["WALL", "GREENING"]:
            depth_evidence = raw["ThicknessLayers"]["belege"]
        else:
            depth_evidence = db.rules.get("envimet_bodenschichten", {}).get("belege", [])
            if not depth_evidence:
                source = db.source(REPO/"site/gemeinsam/scripts/envimet_parameter.py")
                line = literal_constants(REPO/"site/gemeinsam/scripts/envimet_parameter.py")["ENVIMET_BODEN_UNTEN"][1]
                depth_evidence = [db.evidence(source, line)]
        rec["schichten"]=[];above=0.
        for i,(ident,dz) in enumerate(zip(refs,thickness)):
            ref=f"envimet:{'MATERIAL' if cls=='WALL' else 'SOIL'}:{ident}"
            rec["schichten"].append(dict(
                index=i, oben_m=above, dicke_m=dz, material_ref=ref,
                belege_material=copy.deepcopy(raw[key]["belege"]),
                belege_dicke=copy.deepcopy(depth_evidence),
                ableitung_oben="Summe der Dicken aller vorherigen Schichten; Ursprung 0 m.",
                belege=copy.deepcopy(raw[key]["belege"] + depth_evidence)))
            above+=dz
            if ref not in db.records:rec.setdefault("fehlende_referenzen",[]).append(ref)


def build_plant_profiles(db):
    for rec in db.records.values():
        props=rec["eigenschaften"]
        if rec["kategorie"]!="pflanze_1d" or "hoehe" not in props:continue
        height=props["hoehe"]["wert"]
        lad=props.get("lad",{}).get("wert")
        if isinstance(height,(int,float)) and height>0 and isinstance(lad,list) and len(lad)==10:
            rec["blattprofil_1d"]=[dict(oben_m=k*height/10,dicke_m=height/10,lad_m2_m3=v) for k,v in enumerate(lad)]
            db.put(rec,"lai_profil_unskaliert",sum(lad)*height/10,dict(props["lad"]["belege"][0],ableitung="Summe LAD_i * H/10; ohne Monatsfaktor"),"m2/m2","abgeleitet_aus_Quellprofil")
        depth=props.get("tiefe",{}).get("wert");rad=props.get("rad",{}).get("wert")
        if isinstance(depth,(int,float)) and depth>0 and isinstance(rad,list) and len(rad)==10:
            rec["wurzelprofil_1d"]=[dict(oben_m=k*depth/10,dicke_m=depth/10,rad_m2_m3=v) for k,v in enumerate(rad)]
        rec["hinweis_aktueller_adapter"]="Originalprofile sind erhalten; aktueller PALM-Adapter nutzt je Zuordnung Pocock-LAI, konstante Hecken-LAD oder palm_csd-Bestandsprofil, nicht pauschal dieses Quellprofil."


def extract_catalog(db):
    before=len(db.records);p=REPO/"core/klimacheck_core/materialkatalog_v0_1.json";sid=db.source(p);kat=json.loads(p.read_text());lines=p.read_text().splitlines()
    for code,item in kat["materialien"].items():
        rec=db.record("klimacheck:oberflaeche:"+item["name"],"oberflaeche",item["name"],zuordnungen=dict(klimacheck_code=int(code),**item["palm"]))
        ev=db.evidence(sid,next(i for i,l in enumerate(lines,1) if f'"{item["name"]}"' in l),json_pointer="/materialien/"+code)
        rec["belege"].append(ev);rec["annahme"]=item.get("annahme",False);rec["hinweis"]=item.get("hinweis",kat["hinweis"])
        tab,typ=next((t,int(item["palm"][k])) for k,t in [("pavement_type","pavement_pars"),("vegetation_type","vegetation_pars"),("water_type","water_pars")] if k in item["palm"])
        base=db.records[f"palm:{tab}:{typ}"];rec["eigenschaften"]=copy.deepcopy(base["eigenschaften"]);rec["referenzen"]=copy.deepcopy(base.get("referenzen",{}));rec["referenzen"]["modellvorgabe"]=base["id"]
        if tab!="water_pars":rec["referenzen"]["boden"]=f"palm:soil_pars:{item['palm'].get('soil_type',kat['unterbau_belag']['soil_type'])}"
        fields={"pavement_pars":PAV,"vegetation_pars":VEG,"water_pars":WATER,"albedo_pars":[("albedo","1")]+[(f"albedo_parameter_{i}","1") for i in range(1,7)]}
        for table,values in item.get("palm_pars",{}).items():
            for index,value in values.items():
                key,unit=fields[table][int(index)];db.put(rec,key,value,dict(ev,parameter=f"palm_pars/{table}/{index}"),unit,"projektannahme")
                if key=="albedo_typ":
                    opt=db.records[f"palm:albedo_pars:{int(value)}"];rec["eigenschaften"]["albedo"]=copy.deepcopy(opt["eigenschaften"]["albedo"]);rec["referenzen"]["optik"]=opt["id"]
        if rec["referenzen"].get("aufbau"):
            rec["referenzen"]["aufbau"]=base["referenzen"]["aufbau"]
    for name,(value,line) in literal_constants(REPO/"core/klimacheck_core/vegetation.py").items():
        if name.startswith("LEGACY_"):
            ev=db.evidence(db.source(REPO/"core/klimacheck_core/vegetation.py"),line)
            db.rules[name]=dict(wert=value,belege=[ev],status="Annahme ohne Messgrundlage")
    db.rules["kronendichteklassen"]=dict(werte=kat["kronendichte_lad_m2_m3"],einheit="m2/m3",belege=[db.evidence(sid,next(i for i,l in enumerate(lines,1) if '"kronendichte_lad_m2_m3"' in l))])
    sid2=db.source(REPO/"site/gemeinsam/scripts/envimet_parameter.py")
    db.rules["pocock_lai"]=dict(klassen=ep.POCOCK,bereichsregel="Am Bereichsrand begrenzen; Heckenbreite domainabhaengig; LAD=LAI/H als Annahme",belege=[db.evidence(sid2,76)],literatur="pocock2010 Tab. 3")
    db.rules["envimet_bodenschichten"]=dict(untergrenzen_m=ep.ENVIMET_BODEN_UNTEN,belege=[db.evidence(sid2,61)])
    db.rules["uebersetzung_schichten"]=dict(belag_lambda="dickengewichtet harmonisch",belag_rho_c="dickengewichtet arithmetisch",boden="dickste natuerliche Ausgangsschicht",belag_anteil_schwelle=0.5,wand="3 -> 4: innerste Schicht halbieren",belege=[db.evidence(sid2,351),db.evidence(sid2,453)])
    for relative in ["core/klimacheck_core/palm_treiber.py","core/klimacheck_core/palm_baum.py","site/gemeinsam/scripts/envimet_standort.py","validation/palm/les_tag/fall_bauen.py","site/gemeinsam/scripts/modellkarte_aktualisieren.py","validation/palm/legacy_standort.py"]:
        source=db.source(REPO/relative)
        constants=literal_constants(REPO/relative)
        selected={k:dict(wert=v,belege=[db.evidence(source,ln)]) for k,(v,ln) in constants.items() if k in ["FENSTER_ANTEIL","ALBEDO_TYP","VEG_Z0","DZ_SOIL","GEDAEMMT_LAMBDA","GRUEN_LEITWERT_MAX","PARAMETER","FORMEN","SOIL_BASIS","WASSER_BASIS","GRAS_KURZ","BODEN_NACKT","PAVEMENT_BASIS","CODES","BODEN","LEGACY_GEBAEUDETYP"]}
        db.rules[relative]=selected
    source=db.source(REPO/"validation/palm/les_tag/fall_bauen.py")
    rec=db.record("klimacheck:laufvorgaben","initialisierung","KlimaCheck Fallbau: Boden- und Kronenvorgaben")
    text=(REPO/"validation/palm/les_tag/fall_bauen.py").read_text()
    for key,unit in [("soil_moisture","m3/m3"),("canopy_drag_coeff","1"),("soil_temperature","K"),("deep_soil_temperature","K")]:
        match=re.search(rf"(?m)^\s*{key}\s*=([^\n]+)",text)
        value=match.group(1).strip().rstrip(",")
        try:value=[float(v.strip()) for v in value.split(",")]
        except ValueError:pass
        db.put(rec,key,value,db.evidence(source,text[:match.start()].count("\n")+1),unit,"Fallbau-Vorgabe; Temperaturwerte erst mit Antrieb aufgeloest",raw=True)
    db.count("KlimaCheck-Katalog und Vegetationsregeln",before,[sid],"Alle Katalogoberflaechen mit vollstaendiger PALM-Aufloesung und ausdruecklichen Projektueberschreibungen; vorhandene Reduktionsregeln")


def extract_legacy(db):
    before=len(db.records);p=REPO/"legacy/klimacheck-v0.8/app/core.py";sid=db.source(p)
    fields=["albedo","emissivitaet","mass","evap","wmax","wetness","initialer_wasseranteil"]
    for name,(values,line) in literal_constants(p).items():
        if name not in ["MATERIAL","SPECIAL"]:continue
        for key,row in values.items():
            rec=db.record("legacy:oberflaeche:"+key,"oberflaeche",key,zuordnungen={"legacy_schluessel":key})
            for field,value in zip(fields,row):db.put(rec,field,value,db.evidence(sid,line,schluessel=key),UNITS.get(field,"Legacy-Modellkoeffizient; keine SI-Groesse belegt"),"eingefrorener_legacy_wert")
    p=REPO/"legacy/klimacheck-v0.8/MATERIALPARAMETER.csv";sid=db.source(p)
    with p.open() as f:
        for i,row in enumerate(csv.DictReader(f),2):
            rec=db.record("legacy:reduziert:"+row["material"],"material",row["material"]+" (reduziert)")
            mappings={"albedo":"albedo","emissivity":"emissivitaet","shortwave_transmission":"transmission","density_kgm3":"dichte","specific_heat_jkgk":"spezifische_waermekapazitaet","conductivity_wmk":"waermeleitfaehigkeit","effective_active_depth_m":"speichertiefe"}
            for k,key in mappings.items():db.put(rec,key,float(row[k]),db.evidence(sid,i,originalquelle=row["provenance"]),status="legacy_reduktion")
            rec["referenzen"]={"ausgangsmaterial":"envimet:MATERIAL:"+row["source_id"]} if row["source_id"]!="external" else {}
            rec["referenz_hinweis"]="Kennungsbezug. Eigene Werte dieses eingefrorenen Legacy-Satzes gelten; aktuelle Projektkorrekturen am gleichnamigen ENVI-met-Satz ersetzen sie nicht."
            derive_heat_capacity(db,rec)
    package_name="_kc_material_legacy_readonly"
    package=types.ModuleType(package_name);package.__path__=[str(REPO/"legacy/klimacheck-v0.8/app")]
    sys.modules[package_name]=package
    module=importlib.import_module(package_name+".reduced_materials")
    p=REPO/"legacy/klimacheck-v0.8/app/reduced_materials.py";sid=db.source(p)
    db.source(REPO/"legacy/klimacheck-v0.8/app/envi_materials.py")
    db.source(REPO/"legacy/klimacheck-v0.8/app/material_library/catalog.json")
    db.source(REPO/"legacy/klimacheck-v0.8/app/envelope.py")
    for ident,value in module.reduced_catalog().items():
        rec=db.record("legacy:reduzierter_aufbau:"+ident,"aufbau",value.name,schichten=[])
        ev=db.evidence(sid,64,schluessel=ident,originalquelle=value.source)
        for old,key in [("albedo","albedo"),("emissivity","emissivitaet"),("absorption","absorption"),("transmission","transmission"),("density_kgm3","dichte"),("specific_heat_jkgk","spezifische_waermekapazitaet"),("conductivity_wmk","waermeleitfaehigkeit"),("active_depth_m","speichertiefe"),("r_insulation_m2kw","waermewiderstand")]:
            db.put(rec,key,getattr(value,old),ev,status="eingefrorene_effektive_Legacy-Parametrisierung")
        derive_heat_capacity(db,rec)
        rec["schichten"]=[dict(index=0,oben_m=0.,dicke_m=value.active_depth_m,material_ref="legacy:reduziert:"+module.MATERIALS[value.material]["name"],belege=[ev])]
        rec["hinweis"]=value.notes+" Daemmung ist ein zusaetzlicher Widerstand, keine erfundene Stoffschicht. Effektive Speichertiefe ist kein baulicher Wandaufbau."
    db.count("Eingefrorene Legacy-Verwendung",before,[sid],"Urspruengliche MATERIAL/SPECIAL-Tupel und reduzierte Stoffparameter; kein Eingriff in Legacy")


def extract_solweig(db,folder):
    before=len(db.records)
    for name in ["UMEP","UMEP-processing","solweig"]:
        mf=folder/(name+"-manifest.json")
        if not mf.exists():raise ValueError(f"SOLWEIG-Quellenmanifest fehlt: {mf}")
        meta=json.loads(mf.read_text());root=folder/name
        for path in meta["gelesene_dateien"]:
            db.source(root/path,"solweig_"+name,root,meta["commit"],"GPL-3.0; Zahlenextraktion, keine Codeuebernahme",meta["repository"]+"/blob/"+meta["commit"]+"/"+path)
        if name=="UMEP":
            p=root/"SOLWEIG/landcoverclasses_2016a.txt";sid="solweig_UMEP:SOLWEIG/landcoverclasses_2016a.txt"
            for i,line in enumerate(p.read_text().splitlines()[1:],2):
                if not line.strip():continue
                vals=line.split();rec=db.record("solweig:umep:"+vals[1],"oberflaeche",vals[0],zuordnungen={"solweig_code":int(vals[1]),"stand":meta["commit"]})
                for key,val in zip(["albedo","emissivitaet","Ts_deg","Tstart","TmaxLST"],vals[2:]):
                    db.put(rec,key,float(val),db.evidence(sid,i),UNITS.get(key,"empirischer Temperaturparameter; siehe SOLWEIG Tgmaps_v1.py"),"SOLWEIG-Referenzvorgabe")
        else:
            rel="pysrc/solweig/data/default_materials.json" if name=="solweig" else "processor/parametersforsolweig.json"
            p=root/rel;sid="solweig_"+name+":"+rel;d=json.loads(p.read_text())
            prefix="solweig:port:" if name=="solweig" else "solweig:processing:"
            status="experimenteller_SOLWEIG_Port" if name=="solweig" else "SOLWEIG_processing_Referenzvorgabe"
            def walk(data,trail=()):
                if isinstance(data,dict):
                    if "Value" in data:
                        yield trail,data["Value"],data.get("Comment","")
                    else:
                        for k,v in data.items():yield from walk(v,trail+(k,))
            mapping={"Albedo":"albedo","Emissivity":"emissivitaet","Specific_heat":"spezifische_waermekapazitaet","Thermal_conductivity":"waermeleitfaehigkeit","Density":"dichte","Heat capacity":"volumetrische_waermekapazitaet","Thermal_diffusivity":"temperaturleitfaehigkeit","Wall_thickness":"wanddicke"}
            for trail,values,comment in walk(d):
                if trail[0] in ["Names","Code"]:continue
                for material,value in values.items():
                    if material not in d["Code"]["Value"]:
                        rec=db.record(prefix+"globale_vorgaben","modellparameter",name+": globale Vorgaben")
                        db.put(rec,"/".join(trail)+"/"+material,value,db.evidence(sid,json_pointer="/"+"/".join(trail)+"/Value/"+material,beschreibung=comment),"siehe Quellbeschreibung",status,raw=True)
                        continue
                    category="material" if material.endswith("_wall") else ("wasser" if material=="Water" else "oberflaeche")
                    rec=db.record(prefix+material,category,material,
                                  zuordnungen={"solweig_code":d["Code"]["Value"][material],"stand":meta["commit"]})
                    ev=db.evidence(sid,json_pointer="/"+"/".join(trail)+"/Value/"+material,beschreibung=comment)
                    key=mapping.get(trail[0],"/".join(trail))
                    # Platzhalter duerfen vorhandene aus rho*c abgeleitete Werte nicht verdecken.
                    if value==-9999 and key in rec["eigenschaften"] and rec["eigenschaften"][key]["wert"] is not None:
                        db.put(rec,"/".join(trail),value,ev,"Platzhalter",status,raw=True)
                        continue
                    db.put(rec,key,None if value==-9999 else value,ev,UNITS.get(key,"siehe Quellbeschreibung"),"fehlend (-9999)" if value==-9999 else status)
                    derive_heat_capacity(db,rec)
            for rec in list(db.records.values()):
                if not rec["id"].startswith(prefix) or "wanddicke" not in rec["eigenschaften"]:continue
                thickness=rec["eigenschaften"]["wanddicke"]
                if thickness["wert"] is None:continue
                assembly=db.record(prefix+"aufbau:"+rec["name"],"aufbau",name+" homogener Wandaufbau "+rec["name"],schichten=[dict(index=0,oben_m=0.,dicke_m=thickness["wert"],material_ref=rec["id"],belege=thickness["belege"])])
                assembly["hinweis"]="Homogene Wand fuer charakteristische thermische Zeit; keine Gleichsetzung mit einem PALM-Mehrschichtaufbau"
    db.count("SOLWEIG",before,[],"UMEP- und UMEP-processing-Referenzparameter sowie experimenteller Port; Materialwerte, homogene Waende, empirische Temperaturkoeffizienten und Baumvorgaben; keine lokale Installation an den geprueften Standardpfaden, feste GitHub-Commits gelesen")


def check_database(db):
    issues=[]
    for ident,r in db.records.items():
        for key,prop in r["eigenschaften"].items():
            for item in [prop] + prop.get("vorherige_angaben", []):
                if key in UNITS and item["einheit"] != UNITS[key]:
                    issues.append(f"{ident}/{key}: unerwartete normalisierte Einheit")
                if item["wert"] is None and not item.get("fehlgrund"):
                    issues.append(f"{ident}/{key}: Nullwert ohne Fehlgrund")
            if not prop["belege"]:issues.append(f"{ident}/{key}: Herkunft fehlt")
            if prop["wert"]==9999999.9 or prop["wert"]==-9999:issues.append(f"{ident}/{key}: Fuellwert als Physik")
            val=prop["wert"]
            if key in ["albedo","emissivitaet","transmission","absorption"] and isinstance(val,(int,float)) and not 0<=val<=1:issues.append(f"{ident}/{key}: ausserhalb 0..1")
        for layer in r.get("schichten",[]):
            if layer["dicke_m"]<=0:issues.append(f"{ident}: nicht positive Schicht")
            ref=layer.get("material_ref")
            if ref and ref not in db.records and ref not in r.get("fehlende_referenzen",[]):issues.append(f"{ident}: unmarkierte fehlende Referenz {ref}")
            if r.get("zuordnungen", {}).get("envimet_klasse") in ["WALL", "PROFILE", "GREENING"]:
                if not layer.get("belege_material") or not layer.get("belege_dicke") or not layer.get("ableitung_oben"):
                    issues.append(f"{ident}: getrennte Schichtbelege oder Tiefenableitung fehlen")
        raw = r["quellparameter"].get("hydro_lf")
        if raw:
            candidates = [raw] + raw.get("vorherige_angaben", [])
            prop = r["eigenschaften"].get("hydraulische_leitfaehigkeit")
            for item in ([prop] + prop.get("vorherige_angaben", [])) if prop else []:
                for original in candidates:
                    shared = {(b["quelle"], b["zeile"], b.get("blatt")) for b in item["belege"]} & {(b["quelle"], b["zeile"], b.get("blatt")) for b in original["belege"]}
                    if not shared:
                        continue
                    expected, reason = env_normalisiert("hydro_lf", original["wert"], original["einheit"])
                    if not reason and not math.isclose(item["wert"], expected[0], rel_tol=1e-12, abs_tol=1e-15):
                        issues.append(f"{ident}: hydro_lf-Skalierung widerspricht dem Rohwert")
    return issues


def prepare_database(db):
    """Gespeicherte Rohangaben aufbereiten; keine externen Quelldateien öffnen."""
    changes = []
    for ident, rec in db.records.items():
        raw = rec["quellparameter"].get("hydro_lf")
        prop = rec["eigenschaften"].get("hydraulische_leitfaehigkeit")
        if raw and prop:
            for item in [prop] + prop.get("vorherige_angaben", []):
                for original in [raw] + raw.get("vorherige_angaben", []):
                    matching = [(b, rb) for b in item["belege"] for rb in original["belege"]
                                if (b["quelle"], b["zeile"], b.get("blatt")) == (rb["quelle"], rb["zeile"], rb.get("blatt"))]
                    if not matching:
                        continue
                    converted, reason = env_normalisiert("hydro_lf", original["wert"], original["einheit"])
                    if reason:
                        item["wert"] = None
                        item["fehlgrund"] = reason
                    else:
                        value, factor = converted
                        if item["wert"] != value:
                            changes.append(dict(id=ident, vorher=item["wert"], nachher=value, einheit="m/s"))
                        item["wert"] = value
                        for ev, _ in matching:
                            ev["umrechnung"] = f"{original['einheit']} -> m/s; Faktor {factor:g}"
                    break
        if ":variante:" in ident:
            for key, original in rec["quellparameter"].items():
                if key not in ENV_NAMES:
                    continue
                converted, reason = env_normalisiert(key, original["wert"], original["einheit"])
                if reason:
                    rec.setdefault("normalisierung_offen", {})[key] = reason
                    continue
                value, factor = converted
                ev = dict(original["belege"][0], umrechnung=f"{original['einheit']} -> {UNITS[ENV_NAMES[key]]}; Faktor {factor:g}")
                db.put(rec, ENV_NAMES[key], value, ev, UNITS[ENV_NAMES[key]], original["status"])
    build_env_stacks(db)
    for rec in db.records.values():
        for group in ["eigenschaften", "quellparameter"]:
            for key, prop in rec[group].items():
                for item in [prop] + prop.get("vorherige_angaben", []):
                    item["literaturpruefung"] = "in_diesem_Arbeitsschritt_nicht_unabhaengig_geprueft"
                    if item["wert"] is None:
                        item.setdefault("fehlgrund", "Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert." if item["status"] == "fehlend (-9999)" else item["status"])
                if group == "quellparameter" and key not in ENV_NAMES:
                    prop["normalisierung_hinweis"] = "Originalfeld bleibt erhalten; keine gemeinsame physikalische Eigenschaft zugeordnet."
        for key, reason in rec.get("normalisierung_offen", {}).items():
            if key in rec["quellparameter"]:
                rec["quellparameter"][key]["normalisierung_hinweis"] = reason
        if not rec["eigenschaften"]:
            rec["umfang_hinweis"] = "Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien." if rec.get("schichten") else "Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert."
    return changes


def audit_usage(db):
    def ref(relative,needle):
        path=REPO/relative;sid=db.source(path)
        ln=next(i for i,l in enumerate(path.read_text().splitlines(),1) if needle in l)
        return db.evidence(sid,ln)
    generator=literal_constants(REPO/"scripts/palm_materialwerte.py")
    displayed=generator["GRENZEN"][0];actual=db.rules["palm_bodengitter"]["untergrenzen_m"]
    if any(abs(a-b)>1e-8 for a,b in zip(displayed,actual)):
        db.note("N01","nachgewiesene_Inkonsistenz",
            f"Web-Materialabzug beschriftet Belagsschichten mit {displayed} m; PALM verwendet {actual} m.",
            [ref("scripts/palm_materialwerte.py","GRENZEN ="),db.rules["palm_bodengitter"]["belege"][0],ref("web/klimacheck_web/static/index.html","function schichtGrafik")],
            "Die Tiefenbeschriftung der Materialhilfe stimmt nicht mit dem Rechengitter ueberein. Die aktiven PALM-Eingabeschichtdicken werden hierdurch nicht geaendert; der neue Abzug verwendet die Originalwerte. Bestehende Anzeige nicht gepatcht.")
    catalog=json.loads((REPO/"core/klimacheck_core/materialkatalog_v0_1.json").read_text())["materialien"]
    codes=raster_materialcodes((REPO/"site/gemeinsam/scripts/modellkarte_aktualisieren.py").read_text(), {"materialien":catalog})
    missing=[v["name"] for v in catalog.values() if v["name"] not in codes]
    if missing:
        db.note("N02","nachgewiesene_Inkonsistenz","Der OpenData-Rasterizer hat eine eigene CODES-Tabelle ohne: "+", ".join(missing)+".",
            [ref("site/gemeinsam/scripts/modellkarte_aktualisieren.py","CODES="),ref("site/gemeinsam/scripts/modellkarte_aktualisieren.py","unbekanntes Material"),ref("core/klimacheck_core/materialkatalog_v0_1.json",'"tartan"')],
            "Diese Namen sind im Katalog vorhanden, werden beim Nachkartieren ueber diesen Rasterizer aber als unbekannt gemeldet; der dokumentierte Standard bleibt dort bestehen. Die Web-Massnahmen verwenden den Katalog und sind ein anderer Weg. Keine Aussage ueber bereits gebaute konkrete Projekte.")
    db.note("R01","dokumentierte_Modellreduktion","Legacy-Hof uebernimmt Materialnamen als PALM-Klassen, nicht die urspruenglichen thermischen Koeffizienten und Albedos.",
        [ref("validation/palm/legacy_standort.py","BODEN ="),ref("legacy/klimacheck-v0.8/app/core.py","MATERIAL={")],
        "Die gleiche Hofgeometrie ist bisher kein Beleg fuer materialgleiche Legacy-/PALM-Rechnungen. Die Datenbank behaelt die Ausgangswerte und diese Zuordnung getrennt nachvollziehbar.")
    db.note("R02","dokumentierte_Modellreduktion","Saeulenpflanzen nutzen im aktuellen PALM-Import abhaengig von KC_Klasse Pocock-LAI, konstante Hecken-LAD oder palm_csd-Profil. GREENING ersetzt ENVI-met-Substrat/Pflanze durch PALM-Gruendachvorgaben.",
        [ref("site/gemeinsam/scripts/envimet_parameter.py","def _pflanze("),ref("site/gemeinsam/scripts/envimet_parameter.py","Substrat und Pflanze aus ENVI-met nicht übertragen")],
        "Urspruengliche Blatt-/Wurzelprofile und Begruenungsstoffe sind fuer die gemeinsame Referenz erhalten; Modellgleichwertigkeit folgt aus dem bestehenden Import nicht.")
    db.note("R03","dokumentierte_Modellreduktion","Bei flaechenhafter Pflanze bzw. Gehölz ersetzt der Standortadapter die Profil-Albedo durch die Vegetationsklasse; Albedo 0 wird bewusst als keine Vorgabe behandelt.",
        [ref("site/gemeinsam/scripts/envimet_standort.py","alb = None if not alb"),ref("site/gemeinsam/scripts/envimet_standort.py","lai=pflanze")],
        "Profilwerte allein beschreiben nicht die wirksame Zelloptik. Der spaetere Szenenresolver muss Profil/Pflanze gemeinsam auswerten und Nullwert-Semantik explizit erhalten.")
    source=REPO/"core/klimacheck_core/palm_treiber.py";constants=literal_constants(source)
    alb=constants["ALBEDO_TYP"][0];z0=constants["VEG_Z0"][0]
    if any(abs(v-db.records[f"palm:albedo_pars:{i}"]["eigenschaften"]["albedo"]["wert"])>1e-8 for i,v in alb.items()):raise ValueError("ALBEDO_TYP weicht vom gelesenen PALM ab")
    if any(tuple(v)!=tuple(db.records[f"palm:vegetation_pars:{i}"]["eigenschaften"][k]["wert"] for k in ["z0m","z0h"]) for i,v in z0.items()):raise ValueError("VEG_Z0 weicht vom gelesenen PALM ab")
    db.rules["konsistenzpruefung"]={"albedo_typen":len(alb),"vegetationsrauigkeiten":len(z0),"status":"zahlenweise identisch zum gelesenen PALM-Quellstand", "belege":[ref("core/klimacheck_core/palm_treiber.py","ALBEDO_TYP ="),ref("core/klimacheck_core/palm_treiber.py","VEG_Z0 =")]}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--palm",type=Path)
    ap.add_argument("--listen",type=Path)
    ap.add_argument("--solweig-quellen",type=Path)
    ap.add_argument("--bestand",type=Path,help="Gespeicherte Rohangaben aufbereiten; keine externen Quellen erneut lesen")
    ap.add_argument("--hole-solweig",action="store_true",help="Die festgehaltenen Originaldateien in --solweig-quellen herunterladen; kein Installieren/Ausfuehren")
    ap.add_argument("--ziel",type=Path,default=REPO/"core/klimacheck_core/materialdatenbank.json")
    ap.add_argument("--bericht",type=Path,default=REPO/"docs/materialdatenbank.md")
    ap.add_argument("--lokal",type=Path,default=None,help="ENVI-met-Teil (Vorgabe: <KC_DATEN>/gemeinsam/envimet/materialdatenbank_envimet.json)")
    ap.add_argument("--daten",type=Path,default=None,help="Datenordner mit projekte/*/paket/bericht.json (Vorgabe KC_DATEN)")
    args=ap.parse_args()
    args.lokal=args.lokal or mb.lokaler_pfad()
    args.daten=args.daten or kc_daten()
    db=Database()
    if args.bestand:
        if args.palm or args.solweig_quellen or args.hole_solweig:
            ap.error("--bestand darf nur mit --listen (ENVI-met-Teil neu lesen) kombiniert werden")
        original_bytes=args.bestand.read_bytes()
        result=json.loads(original_bytes)
        if result.get("teil")=="offen":
            if not args.lokal.exists():ap.error(f"Lokaler ENVI-met-Teil fehlt: {args.lokal}")
            lokal_bytes=args.lokal.read_bytes()
            original_bytes+=lokal_bytes
            result=mb.zusammenfuehren(result,json.loads(lokal_bytes))
        db.sources=result["quellen"];db.records=result["eintraege"];db.rules=result["regeln"]
        db.coverage=result["abdeckung"];db.findings=result["befunde"]
        previous=result.get("aufbereitung",{})
        if args.listen:                                  # ENVI-met-Teil aus den aktuellen Listen neu lesen
            for k in [k for k in db.records if k.startswith("envimet:")]:del db.records[k]
            for k in [k for k in db.rules if k.startswith("envimet_")]:del db.rules[k]
            db.coverage=[c for c in db.coverage if not c["komponente"].startswith("ENVI-met")]
            previous={**previous,"einheitenkorrekturen":[c for c in previous.get("einheitenkorrekturen",[]) if not c["id"].startswith("envimet:")]}
            extract_envimet(db,args.listen)
    else:
        if not all([args.palm,args.listen,args.solweig_quellen]):
            ap.error("Ohne --bestand sind --palm, --listen und --solweig-quellen erforderlich")
        if args.hole_solweig:fetch_solweig(args.solweig_quellen)
        extract_palm(db,args.palm);extract_envimet(db,args.listen);extract_catalog(db);extract_legacy(db);extract_solweig(db,args.solweig_quellen);audit_usage(db)
        db.source(Path(__file__))
        commit=subprocess.run(["git","rev-parse","HEAD"],cwd=REPO,capture_output=True,text=True,check=True).stdout.strip()
        result=dict(erstellt_utc=datetime.now(timezone.utc).isoformat(),repo_commit=commit,
                    zweck="Extrahierter gemeinsamer Parameterbestand; noch kein produktiver Szenenresolver und keine empirische Validierung",
                    groessen=UNITS,quellen=db.sources,eintraege=db.records,regeln=db.rules,abdeckung=db.coverage,befunde=db.findings)
        previous={}
    for k in [k for k in db.records if k.split(":")[0] in set(PROJEKT_KATEGORIE.values())]:del db.records[k]  # abgeleitet, wird neu gebildet
    changes=prepare_database(db)
    issues=check_database(db)
    if issues:raise ValueError("\n".join(issues))
    projekt_eintraege(db,args.daten)
    result["schema_version"]="0.2"
    result["eintraege"]=dict(sorted(db.records.items()))
    result["aufbereitung"]=dict(
        zeitpunkt_utc=datetime.now(timezone.utc).isoformat(),
        modus="gespeicherter_Bestand" if args.bestand else "Quellenextraktion",
        extraktor_sha256=sha(Path(__file__)),
        eingangsbestand_sha256=hashlib.sha256(original_bytes).hexdigest() if args.bestand else None,
        externe_quellen_erneut_gelesen=not bool(args.bestand),
        einheitenkorrekturen=previous.get("einheitenkorrekturen",[])+changes)
    result["abdeckung"]=db.coverage
    offen,lokal=mb.aufteilen(result)
    args.ziel.parent.mkdir(parents=True,exist_ok=True);args.ziel.write_text(json.dumps(offen,ensure_ascii=False,indent=1,allow_nan=False)+"\n")
    args.lokal.parent.mkdir(parents=True,exist_ok=True);args.lokal.write_text(json.dumps(lokal,ensure_ascii=False,indent=1,allow_nan=False)+"\n")
    write_report(offen,args.bericht)
    write_report(result,args.lokal.with_suffix(".md"),lokal=True)
    print(json.dumps(dict(offen=len(offen["eintraege"]),lokal=len(lokal["eintraege"]),lokal_pfad=str(args.lokal)),ensure_ascii=False))
    print(json.dumps(dict(eintraege=len(db.records),kategorien=dict(Counter(r["kategorie"] for r in db.records.values())),quellen=len(db.sources)),ensure_ascii=False))


def write_report(data,path,lokal=False):
    lines=["# Gemeinsame Materialdatenbank"+(" (mit lokalem ENVI-met-Teil, nicht weitergeben)" if lokal else ""), "",
           "Aufteilung: Der offene Teil im Repository enthält PALM, SOLWEIG, Katalog, Legacy und die belegten Projektmaterialien (flache Einträge `material:`, `aufbau:`, `boden:`, `pflanze_1d:`). ENVI-met-Datenbankwerte, die daraus abgeleiteten Legacy-Reduktionen und die ENVI-met-Prüfungen stehen nur im lokalen Teil `<KC_DATEN>/gemeinsam/envimet/materialdatenbank_envimet.json` (Lader: `klimacheck_core.materialbestand`). Für PALM gelten PALM- und Literaturwerte; ENVI-met-Werte sind keine Parametrisierungsquelle.", "",f"Extraktion: {data['erstellt_utc']}; Ausgangscommit `{data['repo_commit']}`.","",
           "Dieser Stand fuehrt vorhandene Definitionen in einem Datenmodell zusammen. Herkunft bleibt je Eigenschaft erhalten. Modelltypen sind Zuordnungen; eine gleiche Bezeichnung behauptet keine physikalische Gleichheit. Die produktiven Adapter und die GUI lesen weiterhin ihre bisherigen Dateien.","",
           "Die vollstaendige maschinenlesbare Fassung steht in [materialdatenbank.json](../core/klimacheck_core/materialdatenbank.json); Struktur: [Schema](../spec/materialdatenbank.schema.json).", "", "## Umfang", "", "| Komponente | Zusaetzliche Eintraege | Tatsaechlicher Umfang |", "| --- | ---: | --- |"]
    for c in data["abdeckung"]:lines.append(f"| {c['komponente']} | {c['eintraege']} | {c['umfang']} |")
    lines += ["", "## Gemeinsame Eintraege", "", "Eigenschaften stehen in SI-Einheiten, soweit ihre Bedeutung geklaert ist. Quellparameter bleiben daneben mit Originaleinheit erhalten. `vorherige_angaben` dokumentiert abweichende Ausgangswerte; Auswahl der aktuellen Projektlisten erfolgt durch den vorhandenen ENVI-met-Leser. `schichten` beschreibt den Ausgangsaufbau; `adapter_aufgeloest` dessen vorhandene PALM-Reduktion. JSON-null bedeutet fehlend/unaufgeloest, nicht den Zahlenwert 0. Nicht positive thermische Platzhalter bleiben im Originalparameter erhalten, werden aber nicht als verwendbarer Stoffwert ausgegeben.","", "| Kategorie | Zahl |", "| --- | ---: |"]
    for cat,n in sorted(Counter(r["kategorie"] for r in data["eintraege"].values()).items()):lines.append(f"| {cat} | {n} |")
    lines += ["", "## Aktuelle Katalogoberflaechen", "", "Dies sind aufgeloeste Katalogvorgaben, keine Werte einer bereits gebauten realen Domain. Paketmaterialien, Pflanzenkombinationen und Laufanpassungen koennen sie ersetzen.", "", "| Name | Albedo | Emissivitaet | z0 [m] | Aufbau/Boden |", "| --- | ---: | ---: | ---: | --- |"]
    for rec in data["eintraege"].values():
        if not rec["id"].startswith("klimacheck:oberflaeche:"):continue
        values=rec["eigenschaften"]
        lines.append(f"| {rec['name']} | {values['albedo']['wert']} | {values['emissivitaet']['wert']} | {values['z0m']['wert']} | {'; '.join(rec.get('referenzen',{}).get(k,'') for k in ['aufbau','boden']).strip('; ')} |")
    tested=data["regeln"]["konsistenzpruefung"]
    lines += [f"Zahlenweiser Gegencheck: {tested['albedo_typen']} hinterlegte Albedotypen und {tested['vegetationsrauigkeiten']} Rauigkeitspaare stimmen mit den gelesenen PALM-Tabellen ueberein. Das ist ein Konsistenznachweis, keine Modellvalidierung.", "", "## Noch offene Nachweise", "", "- Keine Rechnung einer realen Domain und kein Vergleich mit Messungen ausgefuehrt. Bestehende Ergebnisdateien oder laufende Pipelines wurden nicht gelesen oder veraendert.", "- Der Szenenresolver ist der naechste Schritt: konkrete Kombinationen aus Oberflaeche, Untergrund, Pflanze, Gebaeudeflaeche und Laufbedingungen sind noch nicht in einen vollstaendigen Fallzustand eingefroren.", "- Beim ENVI-met-3D-Katalog sind skalare Geometrie-/Blatteigenschaften und Metadaten erhalten; die urspruenglichen Voxelmatrizen wurden nicht als neue Pflanzendarstellung uebernommen. PALM-Pflanzen bleiben parametrische Vorlagen mit sechs Formkennungen und versioniertem Generatorbezug.", "- Unabhaengige Literaturpruefung aller urspruenglichen Datenbankangaben ist nicht Bestandteil dieser Extraktion. Die Literaturstatus der Projektlisten bleiben erhalten; nicht belegte Annahmen werden nicht aufgewertet.", "- Keine automatische Gleichsetzung von Stoffen allein wegen gleicher Namen und keine Behauptung identischer Modellphysik. Effektive PALM-Schichtwerte und reduzierte Legacy-Speichertiefen bleiben entsprechend benannt.", "- Wasser: PALM-Oberflaechenvorgaben und thermische Stoffkonstanten sind vorhanden, aber daraus wurde weder eine Wassertiefe noch ein unbelegtes 1D-Wassertemperaturprofil konstruiert.", "", "## Wiederholen", "", "Die Parameterlisten werden ueber den bestehenden Leser eingelesen; Reihenfolge und Korrekturbehandlung sind festgelegt. SOLWEIG wird nur mit `--hole-solweig` heruntergeladen, an den festgehaltenen Commits. Keine Installation und keine Ausfuehrung fremden Codes.", "", "```bash", ".venv/bin/python -B scripts/materialdatenbank_extrahieren.py \\", "  --palm /pfad/zu/palm \\", "  --listen /pfad/zu/KC_DATEN/gemeinsam/listen \\", "  --solweig-quellen /tmp/klimacheck-materialquellen --hole-solweig", "```", "", "ENVI-met-Teil aus den aktuellen Listen neu lesen, PALM/SOLWEIG aus dem gespeicherten Bestand (kein Netz nötig):", "", "```bash", ".venv/bin/python -B scripts/materialdatenbank_extrahieren.py --bestand core/klimacheck_core/materialdatenbank.json \\", "  --listen /pfad/zu/KC_DATEN/gemeinsam/listen", "```", "", "Das Ausgangscommit bezeichnet den vorhandenen Repositorystand; der noch uncommittete Extraktor ist zusaetzlich mit seiner eigenen SHA-256 unter den Quellen erfasst."]
    lines += ["", "## Auswahl und Nachweis", "", "Die Herkunftsangaben belegen die Extraktion, nicht die empirische Guete der Werte. Literaturverweise aus Projektlisten sind uebernommen und nicht erneut anhand aller Volltexte geprueft. PALM-/SOLWEIG-Zahlen sind Modellvorgaben. Zahlen aus der ENVI-met-Datenbank stehen nur im lokalen Teil; ihre Weitergaberechte sind nicht geklaert. Keine fremden Programmdateien wurden ins Repository kopiert."]
    if lokal:
      lines += ["", "## Adapterluecken der vollstaendigen Klassenprobe", "", "Die Probe verwendet Anzahl 1 je Kennung und keine reale Domain. Damit wird keine Aussage ueber tatsaechlich betroffene Zellen oder Laeufe getroffen.", ""]
      for message in data["regeln"]["envimet_adapter_pruefung"]["luecken"]:lines.append("- "+str(message))
      lines += ["",f"Zusaetzlich sind {len(data['regeln'].get('envimet_quellbloecke_ohne_kennung',[]))} Originalbloecke ohne Materialkennung unter `regeln.envimet_quellbloecke_ohne_kennung` erhalten. Sie sind keine referenzierbaren Materialdefinitionen und werden nicht still mit einer erfundenen ENVI-met-Kennung versehen."]
    lines += ["", "## Verzeichnis aller Definitionen", "", "| Kennung | Kategorie | Name | Eigenschaften | Ausgangsschichten |", "| --- | --- | --- | ---: | ---: |"]
    for ident,r in data["eintraege"].items():lines.append(f"| `{ident}` | {r['kategorie']} | {r['name'].replace('|','/').replace(chr(10),' ')} | {len(r['eigenschaften'])} | {len(r.get('schichten',[]))} |")
    lines += ["", "## Quellen", "", "Jede Quelle besitzt SHA-256, Version, Pfad und Lizenzstatus in der JSON-Datei. XLSX-Verweise nennen Blatt und Zeile; Code und Text Zeilen; JSON zusaetzlich den Objektpfad.", "", "| Quelle | Version | SHA-256 |", "| --- | --- | --- |"]
    for key,s in data["quellen"].items():lines.append(f"| `{key}` | {s['version'] or 'Repository-/Dateistand'} | `{s['sha256']}` |")
    lines += ["", "Wissenschaftliche und Software-Referenzen: [PALM-Quellstand](literatur/literatur.md#palm_source25101), [UMEP-processing](literatur/literatur.md#umep_processing_source), [UMEP-Referenzklassen](literatur/literatur.md#umep_materialquelle2026), [experimenteller SOLWEIG-Port](literatur/literatur.md#solweig_port_materialquelle2026). Die Dateiquellen und Uebertragungen stehen eigenschaftsbezogen in der JSON-Datei."]
    lines += correction_report(data)
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")


def correction_report(data):
    """Eigenschaftsbezogenes Register; Quellenangaben bleiben ungeprüfte Angaben."""
    prep=data["aufbereitung"]
    lines=["", "## Aufbereitung und freigegebene Fixliste", "",
           f"Aufbereitung: {prep['zeitpunkt_utc']}; Modus `{prep['modus']}`; Extraktor-SHA-256 `{prep['extraktor_sha256']}`.", "",
           "Bei einer Bestandsaufbereitung bleiben Datum, Commit und Quellenhashes der ursprünglichen Extraktion erhalten. Keine erneute Sichtung externer Quellen, keine neue Literaturrecherche, keine Modellvalidierung. Der Eingangsbestand ist über seine SHA-256 in `aufbereitung` belegt.", "",
           "Wiederholen ohne externe Zugriffe:", "", "```bash",
           "PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B scripts/materialdatenbank_extrahieren.py --bestand core/klimacheck_core/materialdatenbank.json",
           "```", "",
           "- [x] Skalierung von hydro_lf aus der angegebenen Einheit, einschließlich gespeicherter Vorwerte; Rohwerte unverändert.",
           "- [x] Materialreferenz und Schichtdicke getrennt belegt; Tiefenlage als Summe der vorherigen Dicken erklärt.",
           "- [x] Zusätzliche Pflanzenvariante nur bei geklärter Einheit normalisiert; Varianten nicht automatisch ausgewählt.",
           "- [x] Literaturprüfung je Eigenschaft und Rohparameter ausdrücklich als in diesem Arbeitsschritt nicht unabhängig durchgeführt gekennzeichnet; konkrete vorhandene Quellenangaben bleiben erhalten.",
           "- [x] Gründe für Nullwerte und nicht normalisierte Rohparameter ausgewiesen; keine Ersatzwerte eingeführt.",
           "- [x] Gezielte Regressionstests ergänzt; deren Ausführung und Ergebnis sind in STATE.md getrennt dokumentiert.",
           "- [x] Datenbank und dieser Bericht aus demselben aufbereiteten Bestand erzeugt.", "",
           "Prüfaufruf: `.venv/bin/python -B -m unittest discover -s core/tests -p test_materialdatenbank.py -v`; vollständige Schemaprüfung mit `jsonschema.Draft202012Validator`. Tatsächlich ausgeführte Prüfungen, Datum und Ergebnis stehen in STATE.md. Das Erzeugen dieses Berichts führt keine Tests aus und belegt keine empirische Material- oder Modellvalidierung.", "",
           "### Tatsächlich korrigierte Einheitenwerte", "",
           "| Eintrag | Vorher [falsch als m/s geführt] | Nachher [m/s] |", "| --- | ---: | ---: |"]
    for change in prep["einheitenkorrekturen"]:
        lines.append(f"| `{change['id']}` | {change['vorher']} | {change['nachher']} |")
    lines += ["", "### Offene Literaturprüfung je Eigenschaft", "",
              "Die folgenden Verweise sind ein Arbeitsregister, kein Nachweis fehlender Literatur überhaupt. Die Originalbelege wurden hier nicht unabhängig geprüft; ihre Zugänglichkeit wurde nicht erneut untersucht. Frühere Literaturstatus bleiben erhalten und werden damit weder bestätigt noch verworfen. Namen, Links und Fundstellen stehen je Eigenschaft unter `belege` (auch `originalquelle`, `literatur`, `literaturlink_ungeprueft`, `weitere_belege`). Für Rohparameter gilt dieselbe Kennzeichnung unmittelbar in der JSON-Datei.", "",
              "| Eintrag | Betroffene normalisierte Eigenschaften | Angegebene Literaturstellen; ungeprüft |", "| --- | --- | --- |"]
    for ident,rec in data["eintraege"].items():
        if not rec["eigenschaften"]:continue
        groups={}
        for key,prop in rec["eigenschaften"].items():
            citations=[]
            def collect(evidence):
                for ev in evidence:
                    for name in ["literatur", "literaturlink_ungeprueft", "originalquelle"]:
                        if ev.get(name):citations.append(str(ev[name]))
                    collect(ev.get("weitere_belege",[]))
            collect(prop["belege"])
            label="; ".join(dict.fromkeys(citations)) or "Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden."
            groups.setdefault(label,[]).append(key)
        for label,keys in groups.items():
            lines.append(f"| `{ident}` | {', '.join(keys)} | {label.replace('|','/').replace(chr(10),' ')} |")
    lines += ["", "### Fehlende Werte und Normalisierungslücken", "",
              "| Eintrag | Feld | Konkreter Grund |", "| --- | --- | --- |"]
    for ident,rec in data["eintraege"].items():
        for key,prop in rec["eigenschaften"].items():
            if prop["wert"] is None:lines.append(f"| `{ident}` | {key} | {prop['fehlgrund']} |")
        for key,reason in rec.get("normalisierung_offen",{}).items():
            lines.append(f"| `{ident}` | Originalfeld {key} | {reason.replace('|','/')} |")
        if not rec["eigenschaften"]:
            lines.append(f"| `{ident}` | eigenschaften | {rec.get('umfang_hinweis') or rec.get('schichten_hinweis') or 'Schichtaufbau; Eigenschaften bei den Schichtmaterialien'} |")
    return lines


if __name__=="__main__":main()
