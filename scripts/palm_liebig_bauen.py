#!/usr/bin/env python3
"""Palm_Liebig aus der freigegebenen Lieferung und dem Liebig-Eingangsstand bauen."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

import fiona
import numpy as np
from netCDF4 import Dataset

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "core"), str(REPO / "validation/palm/les_tag")]
from fall_bauen import FFT_RUNDUNG, VIELFACHES, paket_static, referenz_puffer  # noqa: E402
from klimacheck_core.domain import h_max, mit_puffer, vertikales_gitter  # noqa: E402
from klimacheck_core.fallrezept import sha256  # noqa: E402
from klimacheck_core.modellexport import domain_laden, domain_schreiben  # noqa: E402
from klimacheck_core.palm_baum import PARAMETER, PALM_CSD, aufgeloest  # noqa: E402
from klimacheck_core.palm_treiber import SOIL_PARS  # noqa: E402
from klimacheck_core.szenario import _zelle, anwenden  # noqa: E402
from klimacheck_core.szenario_paket import code_stand  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket, pruefe, schreibe_paket  # noqa: E402

PROJEKT = "palm_liebig"
TITEL = {"ist": "IST", "r_1": "R_1", "r_2": "R_2"}
FREIGABE_DATEI = REPO / "docs/palm/palm-liebig-freigabe.json"
FREIGABE = json.loads(FREIGABE_DATEI.read_text(encoding="utf-8"))
ALBEDO = {int(code): werte for code, werte in FREIGABE["albedo_nach_code"].items()}
STOFF = FREIGABE["stoffwerte_lambda_w_mk_rho_c_j_m3k"]
PROFILE = {104: ("B1", 3), 105: ("B2", 3), 122: ("B3", 4), 123: ("B3", 3),
           103: ("B4", 3), 113: ("B3", 3)}
GRANIT = {16: (122, "Granitfahrbahn grau-rot-bunt"), 17: (123, "Granitparktasche rot")}
PRUNUS = {5, 18, 19, 23, 25, 26, 30, 36, 38, 39, 42, 61, 67, 88}
GEOMETRIE = {2: ("Magnolia", 9, 10), 85: ("Picea", 9, 3), 7: ("Betula", 19, 12), 33: ("Juglans", 15, 16)}
R2_STAMM = {"Gleditsia": .197, "Tilia": .192, "Acer": .193, "Prunus": .175,
            "Liquidambar": .199, "Quercus": .279, "Fraxinus": .172}
GPKG = "eingaben/historie/liebig_cleanup.gpkg"
QUELLEN = {
    "paket/paket.json": "bba661c81263ef605e1c639a4db349254aa51f6004ee8d8e547b9cbded1adce0",
    "paket/pflanzen.json": "28dd1b4f3fd35966c7460f29e65bf1346765489b96fcc39c680ff4ca25220a21",
    "paket/materialien.json": "b9ec489e2b6dfaa9e77b4b39416a48d678237d3f20dbc3919d14b3b84cc5c94e",
    "paket/boden_code.tif": "8fc37bebd310b1c130e462440e6ad3495ec749bc373fcc3c3d46232b4129ece3",
    "varianten/r1.json": "f50e575305ade959a8eff51cd7b3660f95beecbfe1685666c08372a6b845615b",
    "varianten/r2.json": "9738389fa7ad04e99cc7f9c33db4682c031a91244bd52e8cbeab6db7c50c91de",
    GPKG: "0db0bf21f873f97977a06dfa929c21b180c0e267433ca6e3bc14118f7ac70714",
}
PDF_SHA = "bd58e9199a6d5383575919547b152913bc066ca88e39eb59444b402608b05afb"


def voraussetzung(ok, meldung):
    if not ok:
        raise ValueError(meldung)


def lies(pfad):
    return json.loads(pfad.read_text(encoding="utf-8"))


def schreibe(pfad, daten):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps(daten, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def kopiere(quelle, ziel):
    ziel.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(quelle, ziel)


def materialien(basis, katalog):
    mat = deepcopy(basis.materialien)
    boden = mat["boden"]
    natur = deepcopy(boden["104"]["schichten"][-1])
    voraussetzung(natur["art"] == "soil" and boden["104"]["soil_type"] == 2, "Natürlicher Quellboden ist nicht Typ 2")
    for alt, (code, name) in GRANIT.items():
        voraussetzung(str(code) not in boden and str(code) not in katalog["materialien"], f"Code {code} belegt")
        eintrag = katalog["materialien"][str(alt)]
        boden[str(code)] = {"art": "pavement", "name": name, "massnahmen_name": eintrag["name"], **eintrag["palm"]}
    for code, (entscheidung, albedo) in ALBEDO.items():
        sz = boden[str(code)]
        sz["albedo"] = albedo
        basisquelle = sz.get("herkunft", f"KlimaCheck-Katalog ({sz.get('massnahmen_name')})")
        sz["herkunft"] = f"{basisquelle} · Liebig-Freigabe 09.12.2026 {entscheidung}"
        if code in PROFILE:
            stoff, decklagen = PROFILE[code]
            def thermisch(kennung):
                lam, rho = STOFF[kennung]
                return {"art": "pavement", "lambda_h": lam, "rho_c": rho}
            sz["soil_type"] = 2
            sz["schichten"] = [thermisch(stoff) for _ in range(decklagen)] + [
                thermisch("B5") for _ in range(6 - decklagen)] + [deepcopy(natur) for _ in range(2)]
            sz["herkunft"] += f", {stoff}, B5, natürlicher PALM-Boden Typ 2"
    return mat


def baumwerte(pflanze):
    werte, quelle = aufgeloest(pflanze)
    return {k: werte[k] for k in PARAMETER}, quelle


def bestandsbaeume(basis, pfad, referenz):
    zuordnung, frei = {}, []
    pflanzen = basis.pflanzen
    vorher = referenz["puffer"]["treiber"]["palm_baeume"]
    voraussetzung(len(pflanzen) == len(vorher) == 87 and not basis.baeume and basis.kronen_lad is None,
                   "Unerwarteter Ausgangsbestand")
    with fiona.open(pfad, layer="plants3d_export") as quelle:
        voraussetzung(quelle.crs.to_epsg() == basis.epsg, "GeoPackage und Paket haben verschiedene Bezugssysteme")
        for feature in quelle:
            fid = int(feature.id)
            x, y = feature.geometry.coordinates[:2]
            eig = dict(feature.properties)
            d = np.asarray([np.hypot(p["x"] - x, p["y"] - y) for p in pflanzen])
            treffer = np.flatnonzero(d < .75)
            if not len(treffer):
                frei.append({"fid": fid, "kennung": eig["ENVIMET_ID"], "abstand_m": float(d.min())})
                continue
            voraussetzung(len(treffer) == 1, f"Mehrdeutige Position für fid {fid}")
            index = int(treffer[0])
            voraussetzung(index not in zuordnung and str(eig["ENVIMET_ID"]) in pflanzen[index]["herkunft"],
                           f"Quellkennung stimmt bei fid {fid} nicht eindeutig")
            zuordnung[index] = (fid, eig, float(d[index]))
    voraussetzung(len(zuordnung) == 87 and [p["fid"] for p in frei] == [13], "GeoPackage-Zuordnung abweichend")
    massnahmen, nachweis = [], []
    for index, p in enumerate(pflanzen):
        fid, eig, abstand = zuordnung[index]
        alt, altquelle = baumwerte(p)
        voraussetzung(vorher[index]["gattung"] == p["gattung"] and vorher[index]["werte"] == alt,
                       f"Alte Baumparameter stimmen bei fid {fid} nicht mit Referenzfall überein")
        gattung, hoehe, krone = GEOMETRIE.get(fid, (p["gattung"], alt["hoehe"], alt["kronendurchmesser"]))
        stamm = alt["stammdurchmesser"]
        entscheidung = []
        if fid in PRUNUS:
            voraussetzung(gattung == "Prunus" and stamm == 1.6, f"Unerwarteter Prunus fid {fid}")
            entscheidung.append("P1 vorläufig")
        if fid in (2, 7):
            voraussetzung(stamm == {2: .35, 7: .50}[fid], f"Unerwarteter Stamm fid {fid}")
            entscheidung.append(f"P{2 if fid == 2 else 3} vorläufig")
        neu = {**alt, "hoehe": hoehe, "kronendurchmesser": krone}
        if fid == 7:
            neu["lai"] = 3.0
            voraussetzung(baumwerte({"gattung": "Betula"})[0]["lai"] == neu["lai"], "PALM-Vorgabe P4 abweichend")
            entscheidung.append("P4 PALM-Vorgabe")
        quelle = {"ebene": "plants3d_export", "kennung": str(fid), "fid": fid, "quellkennung": str(eig["ENVIMET_ID"]),
                  "quelle": "PALM_Bestand_08122026.pdf", "massfelder": (
                      ["hoehe", "kronendurchmesser"] if fid in GEOMETRIE else [])}
        pos = [p["x"], p["y"]]
        zelle = _zelle(basis, *pos)
        auf_gebaeude = bool(basis.gebaeude_hoehe[zelle] > 0)
        if auf_gebaeude:
            voraussetzung(fid == 73, f"Unerwarteter Stamm auf Gebäude fid {fid}")
            quelle["bestandsposition"] = pos
        massnahmen.append({"typ": "palm_baum", "gattung": gattung, **neu,
                           "x": p["x"], "y": p["y"], "quellobjekt": quelle, "entscheidungen": entscheidung})
        nachweis.append({"fid": fid, "paket_index": index, "quellkennung": quelle["quellkennung"],
                         "erfassung": str(eig["TreeType"]), "position": pos,
                         "abstand_zur_erfassung_m": abstand, "gebaeudezelle": auf_gebaeude,
                         "alt": {"gattung": p["gattung"], **alt}, "alt_herkunft": altquelle,
                         "neu": {"gattung": gattung, **neu}, "entscheidungen": entscheidung})
    return massnahmen, nachweis, frei


def variante(basis, korrigiert, bestand, daten, variante, katalog):
    massnahmen = daten["massnahmen"]
    alt, bericht = anwenden(basis, massnahmen, katalog)
    start_neu = 192
    voraussetzung(len(massnahmen) == 210 and len(alt.pflanzen) == 105 and not alt.baeume, "Unerwartete Variantenfolge")
    ident = lambda p: (p["x"], p["y"], p["gattung"])
    voraussetzung([ident(p) for p in alt.pflanzen[:87]] == [ident(p) for p in basis.pflanzen], "Bestand verändert")
    treffer = Counter(m["gattung"] for m in massnahmen[start_neu:])
    voraussetzung(treffer == Counter({g: 6 if g == "Gleditsia" else 2 for g in R2_STAMM}),
                   "Gattungszahlen der Neupflanzungen abweichend")
    quellindizes = [i for i, m in enumerate(massnahmen) if m["typ"] == "belag"]
    neu = [*bestand, *(massnahmen[i] for i in quellindizes)]
    nachweis = []
    for i, (m, p) in enumerate(zip(massnahmen[start_neu:], alt.pflanzen[87:], strict=True), start_neu):
        voraussetzung(m["typ"] == "palm_baum" and ident(m) == ident(p), f"Unerwartete Pflanzung {i}")
        werte, altquelle = baumwerte(p)
        stamm = .054 if variante == "r1" else R2_STAMM[m["gattung"]]
        entscheidung = "N1" if variante == "r1" else "N2"
        aktualisiert = {**werte, "stammdurchmesser": stamm}
        neu.append({**m, **aktualisiert, "quellobjekt": {"ebene": variante, "kennung": str(i),
                    "quelle": "PALM_Bestand_08122026.pdf", "massfelder": ["stammdurchmesser"]},
                    "entscheidungen": [entscheidung]})
        nachweis.append({"quell_index": i, "szenario_index": len(neu) - 1, "position": [m["x"], m["y"]],
                         "gattung": m["gattung"], "alt": werte, "neu": aktualisiert, "alt_herkunft": altquelle,
                         "entscheidung": entscheidung})
    szene, _ = anwenden(korrigiert, neu, katalog)
    voraussetzung(len(szene.pflanzen) == 105 and not szene.baeume, "Korrigierte Variante enthält falsche Baumzahl")
    vergleich = alt.boden_code.copy()
    for c, (ziel, _) in GRANIT.items():
        vergleich[alt.boden_code == c] = ziel
    np.testing.assert_array_equal(szene.boden_code, vergleich)
    for feld in ("gebaeude_hoehe", "herkunft", "boden_typ", "boden_profil_code"):
        np.testing.assert_array_equal(getattr(szene, feld), getattr(alt, feld))
    return neu, {"neupflanzungen": nachweis, "belag_quellindizes": quellindizes, "original_replay": bericht["massnahmen"]}


def static_pruefen(pfad, szene, kern, puffer, referenz, info):
    bericht = {}
    with Dataset(pfad) as nc:
        z = nc["zsoil"][:]
        np.testing.assert_allclose(z, [.005, .020, .050, .100, .200, .400, .800, 2.000], atol=1e-7)
        np.testing.assert_array_equal(nc["buildings_2d"][:].filled(0), puffer.gebaeude_hoehe[::-1])
        np.testing.assert_array_equal(nc["zt"][:], puffer.gelaende[::-1])
        boden = puffer.boden_code[::-1]
        geb = puffer.gebaeude_hoehe[::-1]
        for c, (_, wert) in ALBEDO.items():
            sel = (boden == c) & (geb == 0)
            np.testing.assert_allclose(nc["albedo_pars"][0].filled(-9999)[sel], wert)
            bericht[str(c)] = int(sel.sum())
            if c in (110, 111, 115):
                sz = szene.materialien["boden"][str(c)]
                np.testing.assert_array_equal(nc["vegetation_type"][:][sel], sz["vegetation_type"])
                np.testing.assert_array_equal(nc["pavement_type"][:][sel].mask, np.ones(int(sel.sum()), dtype=bool))
            if c not in PROFILE or not sel.any():
                continue
            stoff, anzahl = PROFILE[c]
            lam, rho = np.array([STOFF[stoff]] * anzahl + [STOFF["B5"]] * (6 - anzahl)).T
            np.testing.assert_array_equal(nc["soil_type"][:][sel], np.full(int(sel.sum()), 2))
            f = nc["pavement_subsurface_pars"][:]
            np.testing.assert_allclose(f[:, :6, sel].filled(-9999),
                                       np.broadcast_to(np.array([lam, rho])[:, :, None], (2, 6, int(sel.sum()))))
            voraussetzung(f[:, 6:, sel].mask.all(), f"Thermischer Füllwert ab 53 cm fehlt bei {c}")
            natur = szene.materialien["boden"][str(c)]["schichten"][-1]
            bodenwerte = [natur[k] for k in SOIL_PARS]
            soil = nc["soil_pars"][:]
            np.testing.assert_allclose(soil[:len(SOIL_PARS), 6:, sel].filled(-9999),
                                       np.broadcast_to(np.array(bodenwerte)[:, None, None], (len(bodenwerte), 2, int(sel.sum()))))
        stat = {}
        zlad = nc["zlad"][:].filled(0)
        verbaut = (geb > 0)[None, :, :] & (zlad[:, None, None] <= geb[None, :, :])
        for feld in ("lad", "bad"):
            a = nc[feld][:].filled(0)
            voraussetzung(np.isfinite(a).all() and (a >= 0).all() and not a[verbaut].any() and a.any(),
                           f"{feld}: ungültig, leer oder innerhalb eines Gebäudes")
            stat[feld] = {"positive_werte": int(np.count_nonzero(a)), "max": float(a.max()),
                          "sha256_werte": hashlib.sha256(a.tobytes()).hexdigest()}
    baumbericht = info["treiber"]["palm_baeume"]
    voraussetzung(len(baumbericht) == len(szene.pflanzen) and all("werte" in b for b in baumbericht),
                   "palm_csd hat Bäume ausgelassen")
    voraussetzung(list(kern.shape[::-1]) == referenz["zellen"][:2] and int(kern.sum()) == np.prod(szene.form),
                   "Abweichende Geometrie oder Kernmaske")
    return {"albedo_zellen": bericht, "kronenfelder": stat, "baeume": len(baumbericht), "puffer": info}


def bauen(quelle, pdf, referenzdatei, ziel):
    voraussetzung(ziel.name == PROJEKT and not ziel.exists(), f"Neues Projektziel {PROJEKT} erwartet")
    freigabe_sha = sha256(FREIGABE_DATEI)
    for rel, sha in QUELLEN.items():
        voraussetzung(sha256(quelle / rel) == sha, f"Nicht abgeglichener Eingangsstand: {rel}")
    voraussetzung(sha256(pdf) == PDF_SHA, "PDF stimmt nicht mit der freigegebenen Lieferung überein")
    referenz = lies(referenzdatei)
    katalog = lade_katalog()
    basis = lade_paket(quelle / "paket")
    kopf = lies(quelle / "paket/paket.json")
    voraussetzung("dynamik_ausdehnung" not in kopf, "Die Referenz nutzt die vollständige Paketfläche")
    bestand, baeume, frei = bestandsbaeume(basis, quelle / GPKG, referenz)
    raster = basis.boden_code.copy()
    for code, (zielcode, _) in GRANIT.items():
        raster[basis.boden_code == code] = zielcode
    paket = replace(basis, name="Palm_Liebig", pflanzen=[], boden_code=raster, materialien=materialien(basis, katalog))
    sz = {"ist": bestand}
    aenderungen = {"bestand": baeume, "nicht_zugeordnet": frei, "varianten": {}, "materialien": {
        str(c): {"entscheidung": e, "alt": basis.materialien["boden"].get(str(c), katalog["materialien"].get(
                 str(next((alt for alt, (neu, _) in GRANIT.items() if neu == c), c)))),
                 "neu": paket.materialien["boden"][str(c)]} for c, (e, _) in ALBEDO.items()}}
    for name, alt in zip(list(TITEL)[1:], ("r1", "r2"), strict=True):
        sz[name], aenderungen["varianten"][name] = variante(
            basis, paket, bestand, lies(quelle / f"varianten/{alt}.json"), alt, katalog)
    quelle_dateien = sorted({*QUELLEN, "eingaben/liebig_lage.json",
                            *(str(p.relative_to(quelle)) for p in (quelle / "paket").glob("*.tif"))})
    eingang = {rel: sha256(quelle / rel) for rel in quelle_dateien}
    referenz_sha = sha256(referenzdatei)
    dz = referenz["gitter"]["dz"]
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".palm-liebig-", dir=ziel.parent) as temp:
        aus = Path(temp) / PROJEKT
        extra = {k: kopf[k] for k in ("land", "zeitzone", "hoehenbezug") if k in kopf}
        schreibe_paket(paket, aus / "paket", {**extra, "basis_szenario": "ist",
                       "szenario_titel": TITEL,
                       "werkzeug": "scripts/palm_liebig_bauen.py"},
                       [*kopf["quellen"], {"inhalt": "Modellkorrektur", "quelle": pdf.name, "sha256": PDF_SHA}])
        schreibe(aus / "projekt.json", {"titel": "Palm_Liebig", "varianten": list(TITEL)[1:]})
        for rel in quelle_dateien:
            if rel.startswith("paket/") and rel.endswith(".tif"):
                continue
            kopiere(quelle / rel, aus / "eingaben/ursprung" / rel)
        kopiere(pdf, aus / "eingaben" / pdf.name)
        kopiere(FREIGABE_DATEI, aus / "eingaben" / FREIGABE_DATEI.name)
        schreibe(aus / "eingaben/referenzgitter.json", {
            "kennung": referenz["fall"], "sha256_fallbeschreibung": referenz_sha,
            **{k: referenz[k] for k in ("zellen", "gitter", "origin_utc", "puffer_m", "h_max_m")},
            "richtung_modell_grad": referenz["antrieb"]["richtung"], "puffer_zellen": referenz["puffer"]["zellen"]})
        (aus / "HERKUNFT.md").write_text(
            "# Palm_Liebig\n\n"
            "Lieferung von Elisabeth Schick, fachlicher Stand 07.12.2026, PDF vom 08.12.2026. "
            "Umsetzungsfreigabe des Projektleiters vom 09.12.2026. Lizenz der Lieferung und der historischen "
            "Projektgeometrie ist in den bereitgestellten Unterlagen nicht angegeben. "
            "Die PDF und die Eingaben zur Modellgeometrie und Baumzuordnung liegen in eingaben/. "
            "Der PALM-Referenzfall liefert die gemeinsame Rechendomäne.\n\n"
            "A1–A10 beruhen auf der Belegzuordnung des Projektleiters. Für A7 nennt er VDI 3787 Blatt 2 "
            "sowie FLL-Empfehlungen und Stoffwerttabellen nach Zürcher/Künzel beziehungsweise VDI 6007. "
            "Für N1 und N2 verweist er auf den Bericht und auf PALM beziehungsweise die Baumparametrisierung "
            "im Modellbau. Für diese Zuordnungen erfolgte keine neue Primärtextprüfung.\n\n"
            "P1 und P2/P3 sind vorläufige Einzelstämme. P4 verwendet die PALM-Vorgabe für Betula. "
            "Für P5 fehlen die fid-Auswahl und bestätigte Einzelmaße. Die erfassten Bestandsbäume sind "
            "einzeln in R_1 und R_2 bearbeitbar. IST dient als schreibgeschützte Referenz. "
            "Die Position von fid 73 stammt aus dem Altbestand und "
            "liegt auf einer Gebäudezelle. Der Static Driver unterdrückt dort LAD und BAD innerhalb des Gebäudes. "
            "B5 ist die freigegebene thermische Näherung. B6 enthält keinen hydraulischen Zusatzansatz.\n\n"
            "Der Projektordner enthält die drei korrigierten Modellzustände und ihre Static Driver.\n", encoding="utf-8")
        basis_neu = lade_paket(aus / "paket")
        szenen = {}
        for name, m in sz.items():
            schreibe(aus / "varianten" / f"{name}.json", {"name": name, "basis": PROJEKT, "massnahmen": m})
            szene, _ = anwenden(basis_neu, m, katalog)
            voraussetzung(not (befunde := pruefe(szene, katalog)), f"{name}: {befunde}")
            szenen[name] = szene
        hmax = h_max(list(szenen.values()))
        voraussetzung(hmax == referenz["h_max_m"], "Neue gemeinsame Gebäude-/Kronenhöhe verändert die Referenzdomain")
        gitter = vertikales_gitter(hmax, dz, nz_vielfaches=VIELFACHES, relief=referenz["gitter"]["relief"])
        for k, v in referenz["gitter"].items():
            np.testing.assert_allclose(gitter[k], v)
        richtung = referenz["antrieb"]["richtung"]
        rasen = next(int(c) for c, m in katalog["materialien"].items() if m["name"] == "rasen")
        pruefungen = {}
        for name, szene in szenen.items():
            ordner = aus / "domains" / name
            ordner.mkdir(parents=True)
            domain = ordner / f"{name}_domain.nc"
            domain_schreiben(domain, szene, katalog, metadaten={"projekt": PROJEKT, "szenario": name, "titel": TITEL[name]})
            geladen, _, _ = domain_laden(domain)
            np.testing.assert_array_equal(geladen.boden_code, szene.boden_code)
            voraussetzung(geladen.pflanzen == szene.pflanzen and geladen.materialien == szene.materialien,
                           "Domain-Rücklesen verändert Pflanzen oder Materialwerte")
            static = ordner / f"{name}_static"
            # stetiger Puffer (puffer_m null): Zellen des Referenzfalls (fall_bauen.referenz_puffer, DECISIONS W3)
            puffer = referenz_puffer(referenz["puffer_m"], referenz["puffer"]["zellen"])
            _, _, _, kern, info, _, _ = paket_static(szene, str(static), richtung,
                **puffer, origin_time=referenz["origin_utc"], dz=dz)
            voraussetzung(info["zellen"] == referenz["puffer"]["zellen"], "Referenzpuffer abweichend")
            gepuffert, _, _ = mit_puffer(szene, richtung, **puffer, boden_code=rasen,
                                        vielfaches=VIELFACHES, fft=FFT_RUNDUNG)
            np.save(ordner / f"{name}_kern.npy", kern)
            pruefungen[name] = static_pruefen(static, szene, kern, gepuffert, referenz, info)
        voraussetzung(sha256(FREIGABE_DATEI) == freigabe_sha
                       and all(sha256(quelle / rel) == sha for rel, sha in eingang.items())
                       and sha256(pdf) == PDF_SHA and sha256(referenzdatei) == referenz_sha,
                       "Eingaben haben sich während des Baus verändert")
        generator_dateien = ("palm_csd/vegetation.py", "palm_csd/data/tree_defaults.csv")
        schreibe(aus / "aenderungen.json", aenderungen)
        code_dateien = ("scripts/palm_liebig_bauen.py", "core/klimacheck_core/szenario.py",
                       "core/klimacheck_core/palm_treiber.py", "core/klimacheck_core/palm_baum.py",
                       "validation/palm/les_tag/fall_bauen.py")
        schreibe(aus / "bauprotokoll.json", {"code_stand": code_stand(REPO), "eingaben_sha256": eingang,
                 "code_sha256": {rel: sha256(REPO / rel) for rel in code_dateien},
                 "generator_sha256": {rel: sha256(PALM_CSD / rel) for rel in generator_dateien},
                 "referenz_sha256": referenz_sha, "pdf_sha256": PDF_SHA, "freigabe_sha256": freigabe_sha,
                 "gitter": referenz["gitter"],
                 "szenarien": pruefungen})
        (aus / "MANIFEST.sha256").write_text("".join(
            f"{sha256(p)}  {p.relative_to(aus).as_posix()}\n" for p in sorted(aus.rglob("*")) if p.is_file()), encoding="utf-8")
        voraussetzung(not ziel.exists(), f"Ziel inzwischen belegt: {ziel}")
        aus.rename(ziel)
    return ziel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quelle", type=Path, required=True, help="Freigegebenes Liebig-Datenprojekt")
    parser.add_argument("--pdf", type=Path, required=True, help="Freigegebene PDF-Lieferung")
    parser.add_argument("--referenz-fall", type=Path, required=True, help="Fallbeschreibung für das gemeinsame Gitter")
    parser.add_argument("--ziel", type=Path, required=True, help="Neuer Projektordner palm_liebig")
    args = parser.parse_args()
    print(bauen(args.quelle, args.pdf, args.referenz_fall, args.ziel))


if __name__ == "__main__":
    main()
