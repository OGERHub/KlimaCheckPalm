#!/usr/bin/env python3
"""KlimaCheck-Beispielprojekt in einer getrennten Datenablage anlegen."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "core"), str(REPO / "web"), str(REPO / "validation/palm")]
from klimacheck_core import ablage
from klimacheck_core.standort import Standort, lade_paket, schreibe_paket
from klimacheck_web import sprachmodul
from schulhof_synthetisch import szene

TESTHOF = "klimacheck_testhof"
SCHULHOF = "klimacheck_schulhof"


def beispiel_anlegen(daten: Path, quelle: Path | None = None, *, sprache: str | None = None) -> Path:
    titel = "KlimaCheck-Schulhof" if quelle else "KlimaCheck-Testhof"
    kennung = SCHULHOF if quelle else TESTHOF
    ziel = daten / "projekte" / kennung
    if ziel.exists():
        s = sprachmodul.kommandozeilensprache(sprache)
        raise FileExistsError(sprachmodul.text("cli.example.exists", {"path": str(ziel)}, s))
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".beispiel-", dir=ziel.parent) as temp:
        projekt = Path(temp) / kennung
        paket = projekt / "paket"
        projekt.mkdir()
        (projekt / "varianten").mkdir()
        if quelle:
            lade_paket(quelle)
            paket.mkdir()
            for pfad in sorted(quelle.glob("*.tif")):
                shutil.copyfile(pfad, paket / pfad.name)
            kopf = json.loads((quelle / "paket.json").read_text(encoding="utf-8"))
            kopf["name"] = titel
            kopf["lage_synthetisch"] = True
            (paket / "paket.json").write_text(json.dumps(kopf, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
            herkunft = (
                "Synthetische Geometrie aus KlimaCheck v0.8. Altablage: `legacy_hof`.\n"
                "Das frühere Lehrangebot ist [KlimaCheck-Schulhof]"
                "(https://github.com/OGERHub/KlimaCheck-Schulhof).\n"
                "Raster unverändert übernommen. Projektkennung und Anzeigename wurden neu vergeben.\n"
                f"SHA-256 der ursprünglichen paket.json: `{ablage.sha256(quelle / 'paket.json')}`.\n"
            )
        else:
            felder = szene(100, 100, 1)
            gebaeude = felder["bid"] > 0
            kronen = (felder["lad"] > 0).any(axis=0)
            standort = Standort(
                titel, 50.94, 6.96, 25832, 350000., 5640000., 1.,
                np.where(gebaeude, felder["hoehe"], 0)[::-1],
                np.where(gebaeude, 0, np.where(felder["veg"] > 0, 3, 4))[::-1],
                np.ones(gebaeude.shape, int), [],
                veg_typ=kronen[::-1].astype(int),
                veg_hoehe=np.where(kronen, 12., 0.)[::-1],
                gebaeude_typ=np.where(gebaeude, 2, 0)[::-1],
            )
            herkunft = (
                "Synthetische Geometrie aus `validation/palm/schulhof_synthetisch.py`.\n"
                "Geometrie, Material und Lage sind Prüfvorgaben. Der Ort ist fiktiv.\n"
            )
            schreibe_paket(standort, paket, kopf_extra={"lage_synthetisch": True},
                            quellen=[{"inhalt": "Szene", "quelle": herkunft.splitlines()[0]}])
        (projekt / "HERKUNFT.md").write_text(f"# {titel}\n\n{herkunft}", encoding="utf-8")
        (projekt / "projekt.json").write_text(
            json.dumps({"titel": titel, "varianten": [], "klima": [], "rechnung": []}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        (projekt / "MANIFEST.sha256").write_text("".join(
            f"{ablage.sha256(pfad)}  {pfad.relative_to(projekt)}\n" for pfad in sorted(paket.glob("*.tif"))
        ), encoding="utf-8")
        projekt.rename(ziel)
    return ziel


def main(argv=None) -> None:
    sprache = sprachmodul.argv_sprache(argv)
    text = lambda k, **p: sprachmodul.text(f"cli.example.{k}", p, sprache)
    parser = argparse.ArgumentParser(description=text("description"))
    parser.add_argument("--daten", type=Path, default=ablage.wurzel(), help=text("data"))
    parser.add_argument("--quelle", type=Path, help=text("source"))
    parser.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    args = parser.parse_args(argv)
    try:
        print(beispiel_anlegen(args.daten, args.quelle, sprache=args.sprache))
    except FileExistsError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
