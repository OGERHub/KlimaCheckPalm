#!/usr/bin/env python3
"""ENVI-met-Modell (INX) über die eigene Parameterliste nach PALM-Größen übersetzen.

Liest nur die INX und die Parameterliste, nie eine ENVI-met-Datenbank.

    python3 envimet_import.py pruefen <modell.inx> <liste.xlsx|.csv> [<weitere Liste> ...] [--bericht bericht.json]

Rückgabe 0: alle verwendeten Kennungen vollständig übersetzt; 1: Lücken (im Bericht aufgelistet).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envimet_inx  # noqa: E402
import envimet_parameter  # noqa: E402


def bericht(inx: Path, listen: list[Path], standardprofil: str = envimet_parameter.STANDARDPROFIL) -> dict:
    m = envimet_inx.lies(inx)
    roh = m.kennungen()
    kenn = envimet_parameter.platzhalter_aufloesen(roh, standardprofil)
    erg = envimet_parameter.uebersetze(kenn, envimet_parameter.lies_listen(listen), m.wandverwendung())
    nummern = set(np.unique(m.raster.get("buildingNr", np.zeros(1, int))).tolist()) - {0}
    ohne = sorted(set(m.gebaeude) - nummern)
    hinweise = []
    n0 = roh.get(("PROFILE", envimet_parameter.PLATZHALTER_PROFIL), 0)
    if n0:
        hinweise.append(f"PROFILE/{envimet_parameter.PLATZHALTER_PROFIL} ({n0} Zellen) als Standardprofil "
                        f"PROFILE/{standardprofil} übersetzt")
    if ohne:
        hinweise.append(f"{len(ohne)} Gebäudeeinträge (Buildinginfo) ohne Zelle im Gitter, ignoriert")
    if m.rotation:
        hinweise.append(f"Gitter um {m.rotation}° im Uhrzeigersinn gedreht (= PALM rotation_angle); "
                        "realworldLowerLeft ist nicht sicher die Modellecke, Lage mit envimet_lage.py prüfen")
    return {
        "modell": {"datei": m.datei, "ort": m.ort, "gitter": [m.nx, m.ny, m.nz], "dx": [m.dx, m.dy, m.dz],
                   "vertikal": m.vertikal, "rotation": m.rotation, "epsg": m.epsg,
                   "ursprung": [m.x0, m.y0], "breite": m.breite, "laenge": m.laenge,
                   "gelaende_referenz": m.dem_referenz, "gebaeude": len(nummern),
                   "pflanzen3d": len(m.pflanzen3d)},
        "parameterlisten": [p.name for p in listen],
        "kennungen": {f"{k}/{i}": n for (k, i), n in sorted(kenn.items())},
        "vollstaendig": sorted(erg.saetze), "luecken": erg.luecken, "warnungen": erg.warnungen,
        "korrekturen": erg.korrekturen,
        "hinweise": hinweise, "saetze": erg.saetze,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="befehl", required=True)
    p = sub.add_parser("pruefen", help="Kennungen übersetzen, Lücken und Warnungen melden")
    p.add_argument("inx", type=Path)
    p.add_argument("listen", type=Path, nargs="+", help="Parameterlisten; spätere ergänzen frühere")
    p.add_argument("--bericht", type=Path, help="vollständigen Bericht als JSON schreiben")
    p.add_argument("--standardprofil", default=envimet_parameter.STANDARDPROFIL,
                   help="PROFILE-Kennung für den Platzhalter 000000 (Vorgabe: %(default)s, Loamy Soil)")
    a = ap.parse_args(argv)
    b = bericht(a.inx, a.listen, a.standardprofil)
    mo = b["modell"]
    print(f"{mo['datei']}: {mo['ort']}, Gitter {mo['gitter']}, dx {mo['dx'][0]} m, "
          f"Rotation {mo['rotation']}°, EPSG {mo['epsg']}")
    print(f"Kennungen: {len(b['kennungen'])}, vollständig übersetzt: {len(b['vollstaendig'])}")
    for titel, schluessel in (("Lücken", "luecken"), ("Korrekturen", "korrekturen"), ("Warnungen", "warnungen"),
                              ("Hinweise", "hinweise")):
        if b[schluessel]:
            print(f"{titel} ({len(b[schluessel])}):")
            for z in b[schluessel]:
                print(f"  - {z}")
    if a.bericht:
        a.bericht.write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Bericht: {a.bericht}")
    return 1 if b["luecken"] else 0


if __name__ == "__main__":
    sys.exit(main())
