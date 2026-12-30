#!/usr/bin/env python3
"""Fünf von creu markierte Ist-Flächen der PALM-Steinmühle berichtigen.

Ohne --ausfuehren nur lesender Plan. Übernahme mit Sicherung der betroffenen
Dateien unter KC_DATEN/.sicherung/, Herkunftsvermerk und Projektmanifest.
Kein Fallbau und kein Dienstaufruf. Nur die Oberfläche wird Sand; der
bisherige Lehm-Unterboden bleibt auf ausdrücklichen Auftrag erhalten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, label

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "core"), str(REPO / "site/gemeinsam/scripts")]
from klimacheck_core.standort import (GRUEN, lade_katalog, lade_paket,  # noqa: E402
                                      standortbefunde, welt_zu_modell)
import daten_manifest  # noqa: E402

PROJEKT = "palm_steinmuehle_ist"
KENNUNG = "steinmuehle-ist-flaechen-2026-12-30"
# Auswahlpunkte in Modellmetern ab Südwest; Zuordnung zur nummerierten Karte
# der Projektleitung. Die ganze zusammenhängende Lehmfläche wird übernommen.
FLAECHEN = ((1, 65, 177, 56), (2, 33, 51, 17), (3, 7, 103, 13),
            (4, 5, 63, 48), (5, 119, 5, 27))
GEBAEUDEFELDER = ("gebaeude_hoehe", "gebaeude_typ", "wand_code", "dach_code", *GRUEN)
RASTER = {"gebaeude_hoehe": "gebaeude_hoehe_m.tif", "herkunft": "herkunft.tif"}


def sha256(pfad):
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def vorbereiten(paket: Path):
    """Standortkopie und nachvollziehbaren Plan ohne Schreibzugriff erzeugen."""
    from copy import deepcopy
    s = lade_paket(paket)
    kopf = json.loads((paket / "paket.json").read_text(encoding="utf-8"))
    if any(q.get("kennung") == KENNUNG for q in kopf.get("quellen", [])):
        return s, {"projekt": PROJEKT, "bereits_eingespielt": True}
    if s.name != "PALM_Steinmuehle" or s.form != (132, 144) or s.zelle != 2:
        raise ValueError("Das Paket ist nicht das markierte Ist-Modell PALM_Steinmuehle (144 × 132, 2 m).")
    k = lade_katalog()
    sand = next(int(c) for c, m in k["materialien"].items() if m["name"] == "sand")
    lehm = next(int(c) for c, m in s.materialien["boden"].items() if m["name"] == "offener Lehm")
    flaechen, _ = label(s.boden_code == lehm)
    neu, eintraege, alle = deepcopy(s), [], np.zeros(s.form, bool)
    for nr, u, v, anzahl in FLAECHEN:
        ze, sp = s.form[0] - 1 - int(v // s.zelle), int(u // s.zelle)
        ident = flaechen[ze, sp]
        sel = (flaechen == ident) if ident else np.zeros(s.form, bool)
        if int(sel.sum()) != anzahl or np.any(alle & sel):
            raise ValueError(f"Fläche {nr} stimmt nicht mehr mit der markierten Karte überein.")
        alle |= sel
        zellen = np.argwhere(sel).tolist()
        neu.herkunft[sel] = 1  # geprüfte Kartierung, Standortpaket-Vertrag
        eintrag = {"nummer": nr, "anzahl": anzahl, "flaeche_m2": anzahl * s.zelle**2,
                   "auswahlpunkt_modell_m": [u, v], "zellen_zeile_spalte": zellen}
        if nr <= 2:
            neu.boden_code[sel] = sand
            if neu.boden_profil_code is None:
                neu.boden_profil_code = np.zeros(s.form, np.int32)
            # Vorhandene Unterbodenbindung hat Vorrang vor dem Oberflächencode.
            neu.boden_profil_code[sel & (neu.boden_profil_code == 0)] = lehm
            eintrag.update(ziel="sand", katalog_code=sand, unterboden="lehm")
        else:
            anschluss = binary_dilation(sel) & (s.gebaeude_hoehe > 0)
            if not anschluss.any():
                raise ValueError(f"Fläche {nr} hat keinen Gebäudeanschluss.")
            werte = {}
            for name in GEBAEUDEFELDER:
                a = getattr(s, name)
                if a is None:
                    continue  # gleiche Katalogvorgabe wie am anschließenden Bestand
                vorhanden = np.unique(a[anschluss])
                if len(vorhanden) != 1 or not np.isfinite(vorhanden[0]):
                    raise ValueError(f"Fläche {nr}: unterschiedliche Anschlusswerte für {name}; Zuordnung erforderlich.")
                wert = vorhanden[0].item()
                getattr(neu, name)[sel] = wert
                werte[name] = wert
            neu.boden_code[sel] = 0
            for name in ("veg_typ", "veg_hoehe", "veg_lad", "veg_lai", "boden_typ", "boden_profil_code"):
                a = getattr(neu, name)
                if a is not None:
                    a[sel] = 0
            for b in [*s.pflanzen, *s.baeume]:
                x, y = (b["x"], b["y"]) if isinstance(b, dict) else (b.x, b.y)
                bu, bv = welt_zu_modell(s, x, y)
                bz, bs = s.form[0] - 1 - int(bv // s.zelle), int(bu // s.zelle)
                if 0 <= bz < s.form[0] and 0 <= bs < s.form[1] and sel[bz, bs]:
                    raise ValueError(f"Fläche {nr}: Bestandsbaum betroffen; Zuordnung erforderlich.")
            eintrag.update(ziel="gebaeude", anschlusswerte=werte,
                           anschlusszellen_zeile_spalte=np.argwhere(anschluss).tolist())
        eintraege.append(eintrag)
    befunde = standortbefunde(neu, k, erfassung=True)
    if befunde:
        raise ValueError("Korrigiertes Paket: " + "; ".join(str(b) for b in befunde))
    return neu, {"projekt": PROJEKT, "kennung": KENNUNG, "sand_unterboden": "lehm",
                 "eingaben_sha256": {p.name: sha256(p) for p in sorted(paket.iterdir()) if p.is_file()},
                 "flaechen": eintraege}


def _ersetzen(projekt: Path, neu: Path, namen: list[str], sicherung: Path):
    """Vorbereitete Dateien übernehmen; bei Fehlern vorherigen Bestand zurückholen."""
    sicherung.mkdir(parents=True, exist_ok=False)
    vorhanden = {n for n in namen if (projekt / n).exists()}
    for n in vorhanden:
        ziel = sicherung / n
        ziel.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(projekt / n, ziel)
    ersetzt = []
    try:
        for n in namen:
            os.replace(neu / n, projekt / n)
            ersetzt.append(n)
    except BaseException:
        for n in reversed(ersetzt):
            if n in vorhanden:
                shutil.copy2(sicherung / n, neu / n)
                os.replace(neu / n, projekt / n)
            else:
                (projekt / n).unlink()
        raise


def einspielen(daten: Path, s, plan: dict):
    import rasterio
    projekt = daten / "projekte" / PROJEKT
    paket = projekt / "paket"
    stempel = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    sicherung = daten / ".sicherung" / f"steinmuehle_ist_flaechen_{stempel}"
    # Arbeitskopie liegt auf demselben Dateisystem wie die Zieldateien.
    with tempfile.TemporaryDirectory(prefix=".steinmuehle-flaechen-", dir=projekt) as tmp:
        arbeit = Path(tmp)
        shutil.copytree(paket, arbeit / "paket")
        namen = []
        for name in ("boden_code", "herkunft", *GEBAEUDEFELDER, "veg_typ", "veg_hoehe", "veg_lad", "veg_lai",
                     "boden_typ", "boden_profil_code"):
            a = getattr(s, name)
            if a is None:
                continue
            datei = RASTER.get(name, f"{name}_m.tif" if name == "veg_hoehe" else f"{name}.tif")
            alt, ziel = paket / datei, arbeit / "paket" / datei
            if alt.exists():
                with rasterio.open(alt) as r:
                    vorher, profil = r.read(1), r.profile
                if np.array_equal(vorher, a):
                    continue
            else:
                with rasterio.open(paket / "boden_code.tif") as r:
                    profil = r.profile
                profil.update(dtype="int32", nodata=0)
            with rasterio.open(ziel, "w", **profil) as r:
                r.write(a.astype(profil["dtype"]), 1)
            namen.append(f"paket/{datei}")
        kopf = json.loads((paket / "paket.json").read_text(encoding="utf-8"))
        zeit = datetime.now(timezone.utc).isoformat(timespec="seconds")
        kopf.setdefault("quellen", []).append({"kennung": KENNUNG,
            "inhalt": "Ist-Korrektur creu: Flächen 1/2 Sand, 3/4/5 anschließendes Gebäude mit gleichen Werten",
            "quelle": "Markierte Karte der Projektleitung, 30.12.2026; scripts/steinmuehle_ist_flaechen.py",
            "sand_unterboden": plan["sand_unterboden"], "plan_sha256": hashlib.sha256(
                json.dumps(plan, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
            "sicherung": sicherung.name, "abruf": {"zeit": zeit}})
        (arbeit / "paket/paket.json").write_text(json.dumps(kopf, ensure_ascii=False, indent=2) + "\n")
        namen.append("paket/paket.json")
        herkunft = projekt / "HERKUNFT.md"
        text = herkunft.read_text(encoding="utf-8") if herkunft.exists() else "# Herkunft\n"
        text += f"\n## Ist-Flächenkorrektur {zeit}\n\nKennung `{KENNUNG}`. Karte und Auftrag creu, 30.12.2026.\n\n"
        for f in plan["flaechen"]:
            ziel = (f"Sand aus dem Materialkatalog, Unterboden: {plan['sand_unterboden']}" if f["nummer"] <= 2
                    else "Gebäudeteil; Anschlusswerte: " + json.dumps(f["anschlusswerte"], ensure_ascii=False))
            text += f"- Fläche {f['nummer']}: {f['anzahl']} Zellen, {f['flaeche_m2']:g} m²; {ziel}.\n"
        text += f"\nWerkzeug: `scripts/steinmuehle_ist_flaechen.py`; Sicherung: `.sicherung/{sicherung.name}`.\n"
        (arbeit / "HERKUNFT.md").write_text(text, encoding="utf-8")
        namen.append("HERKUNFT.md")
        # Manifest des ganzen Projekts: neue Dateien aus der Arbeitskopie,
        # übrige Originaldateien; bestehende Fälle werden lediglich gehasht.
        grosse = {str(p.relative_to(projekt)): p for p in daten_manifest.dateien(projekt)
                  if daten_manifest.gross(p) and arbeit not in p.parents}
        grosse.update({n: arbeit / n for n in namen if daten_manifest.gross(Path(n))})
        (arbeit / "MANIFEST.sha256").write_text("".join(
            f"{sha256(p)}  {n}\n" for n, p in sorted(grosse.items())), encoding="utf-8")
        namen.append("MANIFEST.sha256")
        # Auch die vorbereitete Dateifassung noch einmal laden und prüfen.
        befunde = standortbefunde(lade_paket(arbeit / "paket"), lade_katalog(), erfassung=True)
        if befunde:
            raise ValueError("Vorbereitete Paketdateien: " + "; ".join(str(b) for b in befunde))
        if any(sha256(paket / n) != h for n, h in plan["eingaben_sha256"].items()):
            raise ValueError("Paket während der Vorbereitung geändert; nichts übernommen.")
        _ersetzen(projekt, arbeit, namen, sicherung)
        (sicherung / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
        print(f"Eingespielt. Sicherung: {sicherung}")


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--daten", type=Path, required=True)
    a.add_argument("--ausfuehren", action="store_true")
    o = a.parse_args(argv)
    daten = o.daten.expanduser().resolve()
    try:
        s, p = vorbereiten(daten / "projekte" / PROJEKT / "paket")
        if p.get("bereits_eingespielt"):
            print("Ist-Flächenkorrektur bereits eingespielt; nichts geändert.")
            return 0
        for f in p["flaechen"]:
            print(f"Fläche {f['nummer']}: {f['anzahl']} Zellen / {f['flaeche_m2']:g} m² → "
                  + ("Sand, bisheriger Lehm-Unterboden" if f["nummer"] <= 2 else
                     f"Gebäude, {f['anschlusswerte']['gebaeude_hoehe']:g} m; Wand/Dach wie Anschluss"))
        if o.ausfuehren:
            einspielen(daten, s, p)
        else:
            print("Nur Plan, nichts geschrieben. Einspielen mit zusätzlichem --ausfuehren.")
        return 0
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
