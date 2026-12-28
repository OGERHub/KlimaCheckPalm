#!/usr/bin/env python3
"""Stammzellen von Bestandsbäumen auf dichtem Belag öffnen (creu 28.12.2026, Teil B3), nur palm_steinmuehle_ist.

Der Baum bleibt; die Zelle unter dem Stamm wird eine Baumscheibe mit einem vorhandenen offenen Boden des Pakets
(Vorschlag: Code 105 „offener Lehm“). Ohne Schalter nur der Plan (schreibt nichts): je Baum Nummer, Gattung, Ort,
Zelle, alter und neuer Boden, dazu die SHA-256 des Plans. Ausführung nur mit --ausfuehren --freigabe <SHA-256>;
vorher Sicherung von boden_code.tif und paket.json unter <KC_DATEN>/.sicherung/, danach nur diese Zellen in
boden_code.tif geändert und die Änderung in paket.json unter quellen vermerkt.

    python3 scripts/stammzellen_oeffnen.py --daten <KC_DATEN> [--material 105]
    python3 scripts/stammzellen_oeffnen.py --daten <KC_DATEN> --material 105 --ausfuehren --freigabe <SHA-256>
"""
import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WURZEL / "core")]

from klimacheck_core.standort import (belag_klasse, erfassungsbefunde, lade_katalog, lade_paket,  # noqa: E402
                                      welt_zu_modell)

PROJEKT = "palm_steinmuehle_ist"          # nur dieses Projekt (B3); liebig, palm_liebig_ist, steinmuehle nicht


def plan(paket: Path, material: int, katalog: dict) -> dict:
    s = lade_paket(paket)
    boden = (s.materialien or {}).get("boden") or {}
    if str(material) not in boden:
        raise SystemExit(f"Boden {material} gibt es im Paket nicht (vorhanden: {sorted(boden, key=int)})")
    if belag_klasse(s, katalog, material) != "offen":
        raise SystemExit(f"Boden {material} ({boden[str(material)].get('name')}) ist nicht offen")
    eintraege = []
    for k, m in erfassungsbefunde(s, katalog)[0]:
        if m.code != "msg.site.tree_stem_on_sealed_surface":
            raise SystemExit(f"anderer Verstoß, nicht Teil dieses Skripts: {m}")
        p = m.params
        nr = next(i for i, b in enumerate(s.pflanzen) if abs(b["x"] - p["x_m"]) < 0.01 and abs(b["y"] - p["y_m"]) < 0.01)
        u, v = welt_zu_modell(s, s.pflanzen[nr]["x"], s.pflanzen[nr]["y"])
        ze, sp = s.form[0] - 1 - int(v // s.zelle), int(u // s.zelle)
        alt = int(s.boden_code[ze, sp])
        eintraege.append({"nr": nr + 1, "kennung": p["tree_id"], "gattung": s.pflanzen[nr].get("gattung"),
                          "x_m": p["x_m"], "y_m": p["y_m"], "zeile": ze, "spalte": sp,
                          "boden_alt": alt, "boden_alt_name": boden.get(str(alt), {}).get("name"),
                          "boden_neu": material, "boden_neu_name": boden[str(material)].get("name")})
    d = {"projekt": PROJEKT, "datei": "paket/boden_code.tif",
         "boden_code_sha256": hashlib.sha256((paket / "boden_code.tif").read_bytes()).hexdigest(),
         "zellen": eintraege}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return d


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--daten", type=Path, required=True, help="Datenwurzel (KC_DATEN)")
    a.add_argument("--material", type=int, default=105, help="vorhandener offener Boden des Pakets (Vorschlag 105)")
    a.add_argument("--ausfuehren", action="store_true")
    a.add_argument("--freigabe", help="SHA-256 des Plans")
    o = a.parse_args(argv)
    daten = o.daten.expanduser().resolve()
    paket = daten / "projekte" / PROJEKT / "paket"
    katalog = lade_katalog()
    p = plan(paket, o.material, katalog)
    print(f"Projekt {PROJEKT}: {len(p['zellen'])} Stammzellen auf dichtem Belag")
    print("Nr\tKennung\tGattung\tx_m\ty_m\tZeile\tSpalte\tBoden alt\tBoden neu")
    for z in p["zellen"]:
        print(f"{z['nr']}\t{z['kennung']}\t{z['gattung']}\t{z['x_m']}\t{z['y_m']}\t{z['zeile']}\t{z['spalte']}\t"
              f"{z['boden_alt']} {z['boden_alt_name']}\t{z['boden_neu']} {z['boden_neu_name']}")
    print(f"Plan SHA-256: {p['sha256']}")
    if not o.ausfuehren:
        print("Nur Plan, nichts geschrieben. Ausführen mit --ausfuehren --freigabe <SHA-256>.")
        return 0
    if o.freigabe != p["sha256"]:
        print("Freigabe passt nicht zum Plan, nichts geändert.", file=sys.stderr)
        return 2
    if not p["zellen"]:
        print("Nichts zu tun.")
        return 0
    import rasterio
    stempel = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    sicherung = daten / ".sicherung" / f"stammzellen_{PROJEKT}_{stempel}"
    sicherung.mkdir(parents=True)
    for n in ("boden_code.tif", "paket.json"):
        shutil.copy2(paket / n, sicherung / n)
    (sicherung / "plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    with rasterio.open(paket / "boden_code.tif", "r+") as r:
        b = r.read(1)
        for z in p["zellen"]:
            assert int(b[z["zeile"], z["spalte"]]) == z["boden_alt"]
            b[z["zeile"], z["spalte"]] = z["boden_neu"]
        r.write(b, 1)
    kopf = json.loads((paket / "paket.json").read_text(encoding="utf-8"))
    kopf.setdefault("quellen", []).append({
        "inhalt": f"Stammzellen von {len(p[zellen])} Bäumen auf dichtem Belag geöffnet (Baumscheibe, Boden "
                  f"{o.material}), Erfassungsregel A3 (creu 28.12.2026)",
        "quelle": f"scripts/stammzellen_oeffnen.py, Plan SHA-256 {p[sha256]}, Sicherung {sicherung.name}",
        "abruf": {"zeit": datetime.now(timezone.utc).isoformat(timespec="seconds")}})
    (paket / "paket.json").write_text(json.dumps(kopf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rest = [m for _, m in erfassungsbefunde(lade_paket(paket), katalog)[0]]
    print(f"Ausgeführt, Sicherung {sicherung}; verbleibende Verstöße: {len(rest)}")
    return 0 if not rest else 1


if __name__ == "__main__":
    sys.exit(main())
