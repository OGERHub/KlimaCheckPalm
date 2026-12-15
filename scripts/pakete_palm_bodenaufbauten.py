#!/usr/bin/env python3
"""Ist-Paket von palm_liebig_ist auf native PALM-8-Schicht-Bodenaufbauten umstellen und den Ist-Nachweis neu bauen.

Was sich ändert (Entscheidungen 15.12.2026, DECISIONS.md):
- Optional zuerst die Maßnahmen einer Variante ins Ist einarbeiten (--ist-aus-variante, z. B. ist_basalt_neu:
  bis auf ihre Maßnahmen identisch mit dem Ist, wird das neue Ist).
- Jeder Bodensatz aus dem ENVI-met-Vorläufer (herkunft "PROFILE/<id>") erhält die Zuordnung aus
  materialdatenbank.json (aufbau:* -> palm:belagaufbau:* bzw. palm:soil_pars:*): Art, pavement_type bzw.
  vegetation_type, soil_type und die 8 Schichten. Damit ändern sich auch die PALM-Belagparameter, die das Paket
  nicht selbst setzt (z. B. Rauigkeit), und einzelne Flächen wechseln von Vegetation zu Belag.
- Albedo, Emissivität und Name bleiben, außer bei ALBEDO_AUS_PALM (Asphaltstraße: 0,08 nach PALM-Belagtyp 2).
- Geometrie, Gebäude, Pflanzen, Referenzgitter und Varianten bleiben unverändert.

Trockenlauf (liest das Projekt nur; baut Paket und Nachweis vollständig in einem neuen Arbeitsordner):
    .venv/bin/python -B scripts/pakete_palm_bodenaufbauten.py --daten <KC_DATEN> --arbeit <neuer Ordner> \
        [--ist-aus-variante ist_basalt_neu]

Ausführung übernimmt genau den geprüften Arbeitsstand (sichert vorher als tar unter <KC_DATEN>/.sicherung/):
    .venv/bin/python -B scripts/pakete_palm_bodenaufbauten.py --daten <KC_DATEN> --arbeit <derselbe Ordner> \
        --ausfuehren --freigabe <SHA-256> [--zugangsdatei <benutzer_profile.json>]
Mit --zugangsdatei wird die eingearbeitete Variante dort archiviert (Sicherung in sicherungen/).
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile

REPO = Path(__file__).resolve().parents[1]
for _p in ("core", "web", "scripts", "validation/palm/les_tag"):
    if str(REPO / _p) not in sys.path:
        sys.path.insert(0, str(REPO / _p))

from klimacheck_core import materialbestand as mb  # noqa: E402
from klimacheck_core import materialprofile as mp  # noqa: E402
from klimacheck_core import palm_treiber as pt  # noqa: E402
from klimacheck_core import szenario as sz  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket, pruefe, schreibe_paket  # noqa: E402

PROJEKT = "palm_liebig_ist"
WERKZEUG = "scripts/pakete_palm_bodenaufbauten.py"
PROFIL_RE = re.compile(r"PROFILE/([A-Za-z0-9_]+)")
FREIGABE_ZUSATZ_RE = re.compile(r",\s*B[1-5],\s*B5,\s*natürlicher PALM-Boden Typ 2")
# Oberflächenalbedo aus PALM statt aus der Liebig-Freigabe (Entscheidung 15.12.2026)
ALBEDO_AUS_PALM = {"–": ("palm:pavement_pars:2", "PALM-Belagtyp 2 asphalt, Masson et al. (2002) [masson2002]")}
# Albedo bleibt, wird aber als Projektannahme gekennzeichnet (Entscheidung 15.12.2026)
ALBEDO_ANNAHME = {"–": "Albedo 0,12 Projektannahme (Liebig-Freigabe A2; laut Projektleitung nach McGreevy et al. 2000 [mcgreevy2000] "
                         "und Li et al. 2013 [li2013albedo], Tabellenstelle nicht eingesehen), Entscheidung 15.12.2026"}
NACHWEIS = ("nachweis/ist_static", "nachweis/ist_domain.nc", "nachweis/ist_kern.npy")


def sha_datei(pfad: Path) -> str:
    with pfad.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sha_bytes(daten: bytes) -> str:
    return hashlib.sha256(daten).hexdigest()


def json_bytes(daten) -> bytes:
    return (json.dumps(daten, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def lies(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def voraussetzung(ok, meldung: str) -> None:
    if not ok:
        raise SystemExit(f"ABBRUCH, nichts geändert: {meldung}")


# --------------------------------------------------------------------------- Zuordnung aus der Materialdatenbank

def profil_zuordnung_aus_db() -> dict[str, dict]:
    """ENVI-met-PROFILE-Kennung -> PALM-Unterbauzuordnung aus materialdatenbank.json."""
    aus: dict[str, dict] = {}
    for ident, rec in mb.eintraege().items():
        if not ident.startswith("aufbau:"):
            continue
        z = rec.get("zuordnungen", {})
        if z.get("envimet_klasse") != "PROFILE" or not z.get("envimet_id") or z.get("art") not in ("pavement", "vegetation"):
            continue
        aus[z["envimet_id"]] = {
            "aufbau_id": ident, "art": z["art"], "pavement_type": z.get("pavement_type"),
            "vegetation_type": z.get("vegetation_type"), "soil_type": z.get("soil_type", 2),
            "referenz": next(iter((rec.get("referenzen") or {}).values()), None),
        }
    return aus


def soil_schicht_aus_db(soil_type: int) -> dict:
    """Eine natürliche PALM-Bodenschicht aus palm:soil_pars:<soil_type>."""
    rec = mb.eintraege()[f"palm:soil_pars:{soil_type}"]["eigenschaften"]
    zuordnung = {"alpha_vangenuchten": "vg_alpha", "n_vangenuchten": "vg_n", "l_vangenuchten": "vg_l",
                 "hydraulic_conductivity": "hydraulische_leitfaehigkeit", "saturation_moisture": "wassergehalt_gesaettigt",
                 "residual_moisture": "restwasser", "field_capacity": "feldkapazitaet", "wilting_point": "welkepunkt"}
    return {"art": "soil", **{ziel: float(rec[quelle]["wert"]) for ziel, quelle in zuordnung.items()}}


def palm_schichten_aus_db(art: str, pavement_type: int | None, soil_type: int) -> list[dict]:
    """8-Schicht-PALM-Aufbau für einen Paket-Bodensatz aus materialdatenbank.json."""
    e = mb.eintraege()
    natur = soil_schicht_aus_db(soil_type)
    anzahl = len(mb.regel("palm_bodengitter")["dicken_m"])
    if art == "vegetation":
        return [deepcopy(natur) for _ in range(anzahl)]
    if art != "pavement" or not pavement_type:
        raise ValueError(f"Ungültige Belagszuordnung: art={art!r}, pavement_type={pavement_type!r}")
    schichten = []
    for lg in e[f"palm:belagaufbau:{pavement_type}"]["schichten"]:
        mref = lg.get("material_ref")
        if mref is None:
            schichten.append(deepcopy(natur))
        else:
            stoff = e[mref]["eigenschaften"]
            schichten.append({"art": "pavement", "lambda_h": float(stoff["waermeleitfaehigkeit"]["wert"]),
                              "rho_c": float(stoff["volumetrische_waermekapazitaet"]["wert"])})
    if len(schichten) != anzahl:
        raise ValueError(f"palm:belagaufbau:{pavement_type}: {len(schichten)} statt {anzahl} Schichten")
    return schichten


def bodensatz_umstellen(code: str, satz: dict, zuordnung: dict[str, dict], katalog: dict) -> tuple[dict, dict]:
    """Einen Bodensatz aus paket/materialien.json auf den nativen PALM-8-Schicht-Aufbau umstellen."""
    neu = deepcopy(satz)
    if neu.get("art") == "water":
        return neu, {"code": code, "name": neu.get("name", ""), "aktion": "unveraendert_wasser"}
    herkunft = str(neu.get("herkunft") or "")
    treffer = PROFIL_RE.search(herkunft)
    mname = neu.get("massnahmen_name")
    pid = None
    if treffer:
        pid = treffer.group(1)
        if pid not in zuordnung:
            raise ValueError(f"Bodensatz {code} ({herkunft}): PROFILE/{pid} nicht in materialdatenbank.json zugeordnet")
        ziel = zuordnung[pid]
        ziel_art, soil_type, ref_text = ziel["art"], int(ziel["soil_type"]), ziel["referenz"]
        pav_type = int(ziel["pavement_type"]) if ziel_art == "pavement" else None
    elif mname:
        kat = next((v for v in katalog["materialien"].values() if v["name"] == mname), None)
        if kat is None:
            raise ValueError(f"Bodensatz {code}: massnahmen_name {mname!r} nicht im Katalog")
        palm = kat["palm"]
        if "pavement_type" in palm:
            ziel_art, pav_type = "pavement", int(palm["pavement_type"])
            soil_type = int(palm.get("soil_type", katalog["unterbau_belag"]["soil_type"]))
            ref_text = f"palm:belagaufbau:{pav_type}"
        else:
            ziel_art, pav_type = "vegetation", None
            soil_type = int(palm.get("soil_type", 2))
            ref_text = f"palm:soil_pars:{soil_type}"
    else:
        raise ValueError(f"Bodensatz {code}: weder PROFILE-Kennung noch massnahmen_name vorhanden")

    alt_info = {k: satz.get(k) for k in ("art", "pavement_type", "vegetation_type", "soil_type", "albedo")}
    neu["art"] = ziel_art
    neu["soil_type"] = soil_type
    if ziel_art == "pavement":
        neu["pavement_type"] = pav_type
        neu.pop("vegetation_type", None)
        neu.pop("lai", None)
    else:
        neu.pop("pavement_type", None)
        neu.setdefault("vegetation_type", 1)
    neu["schichten"] = palm_schichten_aus_db(ziel_art, pav_type, soil_type)

    zusaetze = [f"PALM-Unterbau {ref_text} (soil_type {soil_type})"]
    if pid in ALBEDO_AUS_PALM:
        quelle, text = ALBEDO_AUS_PALM[pid]
        neu["albedo"] = float(mb.wert(quelle, "albedo"))
        zusaetze.append(f"Albedo {neu['albedo']:g} nach {text}, Entscheidung 15.12.2026")
    if pid in ALBEDO_ANNAHME:
        zusaetze.append(ALBEDO_ANNAHME[pid])
    bereinigt = FREIGABE_ZUSATZ_RE.sub("", herkunft)
    for z in zusaetze:
        if z not in bereinigt:
            bereinigt = f"{bereinigt} · {z}" if bereinigt else z
    neu["herkunft"] = bereinigt

    # Der umgestellte Satz muss im Materialeditor als Paketdefinition gültig sein
    pe = mp.paket_eintrag(f"paket:test:boden:{code}:oberflaeche", "boden", neu, "oberflaeche")
    snap = {"wurzel": pe["id"], "eintraege": {**mb.eintraege(), pe["id"]: pe}}
    snap["sha256"] = mp.sha256(snap)
    mp.paketdefinition(snap)

    neu_info = {k: neu.get(k) for k in ("art", "pavement_type", "vegetation_type", "soil_type", "albedo", "emissivity")}
    neu_info["referenz"] = ref_text
    return neu, {"code": code, "name": neu.get("name", ""), "aktion": "umgestellt", "alt": alt_info, "neu": neu_info}


# --------------------------------------------------------------------------- Manifest

def manifest_lesen(ordner: Path, pruefen: bool = True) -> list[tuple[str, str]]:
    """[(sha256, relpfad)] aus MANIFEST.sha256; mit pruefen=True muss jede Datei passen."""
    m = ordner / "MANIFEST.sha256"
    if not m.is_file():
        return []
    aus = []
    for zeile in m.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        h, trenn, rel = zeile.partition("  ")
        if not trenn or len(h) != 64:
            raise ValueError(f"{m}: ungültige Zeile {zeile!r}")
        if pruefen:
            voraussetzung((ordner / rel).is_file(), f"{m}: Datei fehlt: {rel}")
            ist = sha_datei(ordner / rel)
            voraussetzung(ist == h, f"{m}: Prüfsumme weicht ab bei {rel}; Manifest erst nachführen")
        aus.append((h, rel))
    return aus


# --------------------------------------------------------------------------- Planen (Trockenlauf)

def nachweis_bauen(szene, ziel: Path, referenz: dict, katalog) -> dict:
    """Domain, Static Driver und Kernmaske wie beim Neuaufbau (palm_liebig_neuaufbau.static_bauen)."""
    import palm_liebig_neuaufbau as na
    return na.static_bauen(szene, ziel, referenz, katalog)


def planen(daten: Path, arbeit: Path, variante: str | None, katalog: dict, nachweis_bauer=nachweis_bauen) -> dict:
    """Baut neues Paket und Nachweis vollständig in arbeit/<PROJEKT>; liest das Projekt nur."""
    from klimacheck_core.domain import h_max
    ist = daten / "projekte" / PROJEKT
    voraussetzung(ist.is_dir(), f"Projektordner fehlt: {ist}")
    manifest = manifest_lesen(ist)
    aus = arbeit / PROJEKT
    voraussetzung(not aus.exists(), f"Arbeitsziel belegt: {aus}")

    s0 = lade_paket(ist / "paket")
    kopf0 = lies(ist / "paket/paket.json")
    quellen = list(kopf0.get("quellen", []))
    einarbeitung = None
    s1 = s0
    if variante:
        vp = ist / "varianten" / f"{variante}.json"
        voraussetzung(vp.is_file(), f"Variante fehlt: {vp}")
        vd = lies(vp)
        voraussetzung(vd.get("basis") == PROJEKT and vd.get("kopie_von") == "ist", f"{variante}: keine Ist-Kopie")
        ms = vd.get("massnahmen", [])
        voraussetzung(ms and all(m.get("typ") == "belag" for m in ms), f"{variante}: nur Belag-Maßnahmen erwartet")
        s1, ber = sz.anwenden(s0, ms, katalog)
        s1.name = s0.name
        zellen = [b["zellen"] for b in ber["massnahmen"]]
        voraussetzung(all(z > 0 for z in zellen), f"{variante}: wirkungslose Maßnahme ({zellen})")
        geaendert = s1.boden_code != s0.boden_code
        wechsel: dict[str, int] = {}
        for a, b in zip(s0.boden_code[geaendert].tolist(), s1.boden_code[geaendert].tolist()):
            wechsel[f"{a}->{b}"] = wechsel.get(f"{a}->{b}", 0) + 1
        einarbeitung = {"variante": variante, "sha256": sha_datei(vp), "massnahmen": len(ms),
                        "zellen_je_massnahme": zellen, "zellen_geaendert": int(geaendert.sum()),
                        "codewechsel": dict(sorted(wechsel.items()))}
        quellen.append({"inhalt": f"Ist-Korrektur: {len(ms)} Beläge eingearbeitet", "quelle": f"Variante {variante}",
                        "sha256": einarbeitung["sha256"]})

    zuordnung = profil_zuordnung_aus_db()
    boden_neu, codes = {}, []
    for code in sorted(s1.materialien.get("boden", {}), key=int):
        boden_neu[code], bericht = bodensatz_umstellen(code, s1.materialien["boden"][code], zuordnung, katalog)
        codes.append(bericht)
    s2 = deepcopy(s1)
    s2.materialien = {**deepcopy(s1.materialien), "boden": boden_neu}
    voraussetzung(not (b := pruefe(s2, katalog)), f"Ist: {b}")
    pt.pids_felder(s2, katalog)
    quellen.append({"inhalt": "Bodensätze auf native PALM-8-Schicht-Aufbauten (materialdatenbank.json)",
                    "quelle": WERKZEUG, "materialdatenbank_sha256": sha_datei(REPO / "core/klimacheck_core/materialdatenbank.json")})

    # Paket im Arbeitsordner schreiben (Kopf wie bisher, "erstellt" unverändert) und rücklesen
    extra = {k: v for k, v in kopf0.items() if k != "quellen"}
    schreibe_paket(s2, aus / "paket", extra, quellen)
    basis = lade_paket(aus / "paket")
    import palm_liebig_neuaufbau as na
    voraussetzung(not (v := na.modellvergleich(s2, basis)), f"Paket nach Rücklesen verschieden: {v}")
    alt_namen = {p.name for p in (ist / "paket").iterdir() if p.is_file()}
    neu_namen = {p.name for p in (aus / "paket").iterdir() if p.is_file()}
    voraussetzung(alt_namen == neu_namen, f"Paketdateien verschieden: {sorted(alt_namen ^ neu_namen)}")

    # Varianten auf dem neuen Ist prüfen
    szenen, varianten = {"ist": basis}, {}
    for vf in sorted((ist / "varianten").glob("*.json")):
        szene, _ = sz.anwenden(basis, lies(vf).get("massnahmen", []), katalog)
        voraussetzung(not (b := pruefe(szene, katalog)), f"{vf.stem}: {b}")
        pt.pids_felder(szene, katalog)
        szenen[vf.stem] = szene
        varianten[vf.stem] = int((szene.boden_code != basis.boden_code).sum())
    referenz = lies(ist / "eingaben/referenzgitter.json")
    hm = h_max(list(szenen.values()))
    voraussetzung(hm == referenz["h_max_m"], f"h_max {hm} statt {referenz['h_max_m']}: Referenzgitter verändert")

    # Nachweis neu bauen
    static = nachweis_bauer(basis, aus / "nachweis", referenz, katalog)
    pp_alt = lies(ist / "paketpruefung.json") if (ist / "paketpruefung.json").is_file() else {}
    (aus / "paketpruefung.json").write_bytes(json_bytes({
        **{k: v for k, v in pp_alt.items() if k not in ("domain_sha256", "static_sha256", "pflanzen")},
        "projekt": PROJEKT, "pflanzen": len(basis.pflanzen),
        "domain_sha256": static["domain_sha256"], "static_sha256": static["static_sha256"],
        "vergleich": "Alle Standortfelder nach Schreiben und Rücklesen identisch", "befunde": [],
        "nachgefuehrt": {"werkzeug": WERKZEUG, "protokoll": "nachweis/bodenaufbauten.json"}}))
    protokoll = {"werkzeug": WERKZEUG, "projekt": PROJEKT, "einarbeitung": einarbeitung, "codes": codes,
                 "varianten_zellen_gegen_ist": varianten,
                 "nachweis_alt": {"static_sha256": pp_alt.get("static_sha256"), "domain_sha256": pp_alt.get("domain_sha256")},
                 "nachweis_neu": static}
    (aus / "nachweis/bodenaufbauten.json").write_bytes(json_bytes(protokoll))
    nachtrag = ("\n\n## Nachführung Bodenaufbauten (Entscheidungen 15.12.2026)\n\n"
                + (f"Ist-Korrektur aus Variante `{variante}` ({einarbeitung['zellen_geaendert']} Zellen). " if einarbeitung else "")
                + "Bodensätze auf native PALM-8-Schicht-Aufbauten aus `materialdatenbank.json` umgestellt "
                  "(Belag- und Bodentypen, einzelne Flächen von Vegetation zu Belag; Asphaltstraße Albedo 0,08 nach "
                  "PALM-Belagtyp 2). Neuer Nachweis: `nachweis/ist_static` (SHA-256 "
                  f"`{static['static_sha256']}`), `nachweis/ist_domain.nc` (SHA-256 `{static['domain_sha256']}`); "
                  "Protokoll `nachweis/bodenaufbauten.json`. Die SHA-Angaben weiter oben beschreiben den Stand davor.\n")
    (aus / "HERKUNFT.nachtrag.md").write_text(nachtrag, encoding="utf-8")

    # Ersetzungsliste und vorausberechnetes Manifest
    ersetzen = {f"paket/{n}": sha_datei(aus / "paket" / n) for n in sorted(neu_namen)}
    ersetzen |= {rel: sha_datei(aus / rel) for rel in (*NACHWEIS, "paketpruefung.json", "nachweis/bodenaufbauten.json")}
    ersetzen = {rel: h for rel, h in ersetzen.items()
                if not (ist / rel).is_file() or sha_datei(ist / rel) != h}
    herkunft_neu = ((ist / "HERKUNFT.md").read_bytes() if (ist / "HERKUNFT.md").is_file() else b"") + nachtrag.encode()
    manifest_neu = "".join(f"{ersetzen.get(rel, sha_bytes(herkunft_neu) if rel == 'HERKUNFT.md' else h)}  {rel}\n"
                           for h, rel in manifest)
    plan = {"projekt": PROJEKT, "variante": variante,
            "alt_sha256": {rel: (sha_datei(ist / rel) if (ist / rel).is_file() else None)
                           for rel in [*ersetzen, "HERKUNFT.md", "MANIFEST.sha256"]},
            "neu_sha256": ersetzen, "herkunft_neu_sha256": sha_bytes(herkunft_neu),
            "manifest_neu_sha256": sha_bytes(manifest_neu.encode())}
    (arbeit / "plan.json").write_bytes(json_bytes(plan))
    return {"plan": plan, "freigabe": sha_bytes(json_bytes(plan)), "protokoll": protokoll, "manifest_neu": manifest_neu}


# --------------------------------------------------------------------------- Ausführen

def atomar_schreiben(ziel: Path, inhalt: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=f".{ziel.name}.", dir=ziel.parent)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(inhalt)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, ziel.stat().st_mode if ziel.exists() else 0o664)
        os.replace(tmp, ziel)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def sichern(daten: Path, ist: Path, rels: list[str], zeit: str) -> Path:
    ordner = daten / ".sicherung" / f"palm-bodenaufbauten-{zeit}"
    ordner.mkdir(parents=True, exist_ok=False)
    summen = []
    with tarfile.open(ordner / "vorher.tar.gz", "w:gz") as tar:
        for rel in rels:
            p = ist / rel
            if p.is_file():
                roh = p.read_bytes()
                info = tarfile.TarInfo(name=f"projekte/{PROJEKT}/{rel}")
                info.size, info.mtime, info.mode = len(roh), int(p.stat().st_mtime), p.stat().st_mode & 0o777
                tar.addfile(info, io.BytesIO(roh))
                summen.append(f"{sha_bytes(roh)}  projekte/{PROJEKT}/{rel}")
    atomar_schreiben(ordner / "SHA256SUMS", ("\n".join(summen) + "\n").encode())
    return ordner


def variante_archivieren(zugangsdatei: Path, variante: str) -> str:
    from klimacheck_web import sicherungen
    d = lies(zugangsdatei)
    schluessel = f"{PROJEKT}/{variante}"
    voraussetzung(schluessel in d.get("szenarioeigentum", {}), f"{schluessel} fehlt in {zugangsdatei}")
    d["szenarioeigentum"][schluessel]["archiviert"] = True
    if d.get("version") == 3:                         # Zugangsmodell 3 (nach dem Wartungsfenster): vor dem Schreiben prüfen
        from klimacheck_web import mitgliedschaft as mg
        mg.pruefe(json.loads(json.dumps(d)))
    sicherung = sicherungen.sichern([zugangsdatei], "bodenaufbauten")
    atomar_schreiben(zugangsdatei, (json.dumps(d, ensure_ascii=False, indent=1) + "\n").encode())
    return str(sicherung)


def ausfuehren(daten: Path, arbeit: Path, freigabe: str, zugangsdatei: Path | None) -> dict:
    ist = daten / "projekte" / PROJEKT
    aus = arbeit / PROJEKT
    plan = lies(arbeit / "plan.json")
    voraussetzung(sha_bytes(json_bytes(plan)) == freigabe, "Freigabe passt nicht zum Plan im Arbeitsordner")
    for rel, h in plan["alt_sha256"].items():
        jetzt = sha_datei(ist / rel) if (ist / rel).is_file() else None
        voraussetzung(jetzt == h, f"{rel} seit dem Trockenlauf verändert")
    for rel, h in plan["neu_sha256"].items():
        voraussetzung(sha_datei(aus / rel) == h, f"Arbeitsstand {rel} verändert")
    nachtrag = (aus / "HERKUNFT.nachtrag.md").read_bytes()
    herkunft_neu = (ist / "HERKUNFT.md").read_bytes() + nachtrag
    voraussetzung(sha_bytes(herkunft_neu) == plan["herkunft_neu_sha256"], "HERKUNFT-Nachtrag verändert")
    manifest = manifest_lesen(ist)
    manifest_neu = "".join(f"{plan['neu_sha256'].get(rel, plan['herkunft_neu_sha256'] if rel == 'HERKUNFT.md' else h)}  {rel}\n"
                           for h, rel in manifest).encode()
    voraussetzung(sha_bytes(manifest_neu) == plan["manifest_neu_sha256"], "Manifest weicht vom Plan ab")
    if plan["variante"] and zugangsdatei:
        voraussetzung(zugangsdatei.is_file(), f"Zugangsdatei fehlt: {zugangsdatei}")

    zeit = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    sicherung = sichern(daten, ist, list(plan["alt_sha256"]), zeit)
    for rel in plan["neu_sha256"]:
        (ist / rel).parent.mkdir(parents=True, exist_ok=True)
        atomar_schreiben(ist / rel, (aus / rel).read_bytes())
    atomar_schreiben(ist / "HERKUNFT.md", herkunft_neu)
    atomar_schreiben(ist / "MANIFEST.sha256", manifest_neu)
    manifest_lesen(ist)
    archiv = variante_archivieren(zugangsdatei, plan["variante"]) if plan["variante"] and zugangsdatei else None
    return {"sicherung": str(sicherung), "zugang_sicherung": archiv}


# --------------------------------------------------------------------------- Ausgabe

def ausgeben(ergebnis: dict) -> None:
    pr, plan = ergebnis["protokoll"], ergebnis["plan"]
    if pr["einarbeitung"]:
        e = pr["einarbeitung"]
        print(f"Ist-Korrektur aus {e['variante']}: {e['massnahmen']} Maßnahmen, {e['zellen_geaendert']} Zellen, "
              f"Codewechsel {e['codewechsel']}")
    for c in pr["codes"]:
        if c["aktion"] == "unveraendert_wasser":
            print(f"  Code {c['code']:>3s} ({c['name']}): unverändert (Wasser)")
            continue
        a, n = c["alt"], c["neu"]
        alb = f" | Albedo {a['albedo']} -> {n['albedo']}" if a["albedo"] != n["albedo"] else f" | Albedo {n['albedo']}"
        print(f"  Code {c['code']:>3s} ({c['name']}): {a['art']} pav={a['pavement_type']} veg={a['vegetation_type']} "
              f"soil={a['soil_type']} -> {n['art']} pav={n['pavement_type']} veg={n['vegetation_type']} "
              f"soil={n['soil_type']} ({n['referenz']}){alb}")
    print(f"Varianten (Zellen anders als Ist): {pr['varianten_zellen_gegen_ist']}")
    print(f"Nachweis: static {pr['nachweis_alt']['static_sha256']} -> {pr['nachweis_neu']['static_sha256']}")
    print(f"Zu ersetzen: {', '.join(plan['neu_sha256'])}; dazu HERKUNFT.md (Nachtrag) und MANIFEST.sha256")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daten", type=Path, required=True, help="Datenordner KC_DATEN (enthält projekte/)")
    ap.add_argument("--arbeit", type=Path, required=True, help="Arbeitsordner (Trockenlauf: neu; Ausführung: derselbe)")
    ap.add_argument("--ist-aus-variante", help="Maßnahmen dieser Variante ins Ist einarbeiten (z. B. ist_basalt_neu)")
    ap.add_argument("--ausfuehren", action="store_true", help="Geprüften Arbeitsstand nach Sicherung übernehmen")
    ap.add_argument("--freigabe", help="Freigabe-SHA-256 aus dem Trockenlauf (Pflicht bei --ausfuehren)")
    ap.add_argument("--zugangsdatei", type=Path, help="Bei --ausfuehren: eingearbeitete Variante dort archivieren")
    args = ap.parse_args(argv)
    daten = args.daten.expanduser().resolve()
    arbeit = args.arbeit.expanduser().resolve()

    if args.ausfuehren:
        voraussetzung(args.freigabe, "--freigabe fehlt")
        ergebnis = ausfuehren(daten, arbeit, args.freigabe.strip(), args.zugangsdatei)
        print(f"UMSTELLUNG AUSGEFÜHRT. Sicherung: {ergebnis['sicherung']}")
        if ergebnis["zugang_sicherung"]:
            print(f"Variante archiviert; Sicherung der Zugangsdatei: {ergebnis['zugang_sicherung']}")
        return 0

    arbeit.mkdir(parents=True, exist_ok=True)
    ergebnis = planen(daten, arbeit, args.ist_aus_variante, lade_katalog())
    ausgeben(ergebnis)
    print("TROCKENLAUF (Projekt unverändert; Arbeitsstand in", arbeit, ")")
    print(f"Freigabe-SHA-256: {ergebnis['freigabe']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
