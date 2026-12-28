#!/usr/bin/env python3
"""Merkmal "stammzelle": "offen" am durchlässigen Parkplatzpflaster setzen (creu 28.12.2026, C4), nur palm_liebig_v2.

Das Paketmaterial 111 „durchlässiges Parkplatzpflaster“ (pavement_type 5) ist offen; das Merkmal am Material
gewinnt über die Einstufung nach pavement_type (standort.belag_klasse). Treiberfelder ändern sich nicht, nur die
Erfassungsprüfung. palm_liebig_ist bleibt unverändert. Ohne Schalter nur der Plan (schreibt nichts): Material,
alter und neuer Wert, Bäume, deren Verstoß damit entfällt, und die SHA-256 des Plans. Ausführung nur mit
--ausfuehren --freigabe <SHA-256>: materialien.json und der Vermerk in paket.json (quellen) werden zuerst
vollständig vorbereitet, dann ersetzt (Sicherung unter <KC_DATEN>/.sicherung/); schlägt etwas fehl, bleibt der
alte Stand (paket_ersetzen.py).

    python3 scripts/stammzelle_merkmal_setzen.py --daten <KC_DATEN>
    python3 scripts/stammzelle_merkmal_setzen.py --daten <KC_DATEN> --ausfuehren --freigabe <SHA-256>
"""
import argparse
import hashlib
import json
import sys
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WURZEL / "core"), str(WURZEL / "scripts")]

from klimacheck_core.standort import belag_klasse, erfassungsbefunde, lade_katalog, lade_paket  # noqa: E402

PROJEKT = "palm_liebig_v2"                  # nur dieses Projekt (C4); palm_liebig_ist bleibt unverändert
MATERIAL = "111"
NAME = "durchlässiges Parkplatzpflaster"
MERKMAL = {"stammzelle": "offen"}


def plan(paket: Path, katalog: dict) -> dict:
    s = lade_paket(paket)
    boden = (s.materialien or {}).get("boden") or {}
    m = boden.get(MATERIAL)
    if m is None or m.get("name") != NAME or m.get("art") != "pavement" or m.get("pavement_type") != 5:
        raise SystemExit(f"Material {MATERIAL} ist nicht „{NAME}“ mit pavement_type 5, nichts geplant")
    alt = m.get("stammzelle")
    if alt not in (None, "offen"):
        raise SystemExit(f"Material {MATERIAL} hat schon stammzelle = {alt!r}, nichts geplant")
    vorher = erfassungsbefunde(s, katalog)[0]
    neu_mat = deepcopy(s.materialien)
    neu_mat["boden"][MATERIAL].update(MERKMAL)
    nachher = {k for k, _ in erfassungsbefunde(replace(s, materialien=neu_mat), katalog)[0]}
    entfaellt = [{"kennung": mel.params.get("tree_id"), "x_m": mel.params.get("x_m"), "y_m": mel.params.get("y_m")}
                 for k, mel in vorher if k not in nachher]
    d = {"projekt": PROJEKT, "datei": "paket/materialien.json",
         "materialien_sha256": hashlib.sha256((paket / "materialien.json").read_bytes()).hexdigest(),
         "material": MATERIAL, "name": NAME, "klasse_vorher": belag_klasse(s, katalog, int(MATERIAL)),
         "stammzelle_alt": alt, "stammzelle_neu": MERKMAL["stammzelle"], "verstoesse_vorher": len(vorher),
         "verstoesse_nachher": len(nachher), "entfaellt": entfaellt}
    d["sha256"] = hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return d


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--daten", type=Path, required=True, help="Datenwurzel (KC_DATEN)")
    a.add_argument("--ausfuehren", action="store_true")
    a.add_argument("--freigabe", help="SHA-256 des Plans")
    o = a.parse_args(argv)
    daten = o.daten.expanduser().resolve()
    paket = daten / "projekte" / PROJEKT / "paket"
    katalog = lade_katalog()
    p = plan(paket, katalog)
    print(f"Projekt {PROJEKT}: Material {MATERIAL} „{NAME}“ (pavement_type 5), Einstufung bisher {p['klasse_vorher']}")
    print(f"stammzelle: {p['stammzelle_alt']!r} -> {p['stammzelle_neu']!r}")
    print(f"Verstöße im Ist: {p['verstoesse_vorher']} -> {p['verstoesse_nachher']}")
    for b in p["entfaellt"]:
        print(f"  entfällt: Baum {b['kennung']} ({b['x_m']}, {b['y_m']})")
    print(f"Plan SHA-256: {p['sha256']}")
    if not o.ausfuehren:
        print("Nur Plan, nichts geschrieben. Ausführen mit --ausfuehren --freigabe <SHA-256>.")
        return 0
    if o.freigabe != p["sha256"]:
        print("Freigabe passt nicht zum Plan, nichts geändert.", file=sys.stderr)
        return 2
    if p["stammzelle_alt"] == p["stammzelle_neu"]:
        print("Merkmal schon gesetzt, nichts zu tun.")
        return 0
    from paket_ersetzen import ersetzen, json_format, json_text, vorbereiten
    stempel = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    sicherung = daten / ".sicherung" / f"stammzelle_merkmal_{PROJEKT}_{stempel}"
    vorbereitet = [vorbereiten(paket, n) for n in ("materialien.json", "paket.json")]
    try:
        text = (paket / "materialien.json").read_text(encoding="utf-8")
        mat = json.loads(text)
        mat["boden"][MATERIAL].update(MERKMAL)
        vorbereitet[0].write_text(json_text(mat, *json_format(text)), encoding="utf-8")
        text = (paket / "paket.json").read_text(encoding="utf-8")
        kopf = json.loads(text)
        kopf.setdefault("quellen", []).append({
            "inhalt": f"Material {MATERIAL} „{NAME}“ als offene Stammzelle markiert (stammzelle: offen), "
                      "Erfassungsregel A3 (creu 28.12.2026)",
            "quelle": f"scripts/stammzelle_merkmal_setzen.py, Plan SHA-256 {p['sha256']}, Sicherung {sicherung.name}",
            "abruf": {"zeit": datetime.now(timezone.utc).isoformat(timespec="seconds")}})
        vorbereitet[1].write_text(json_text(kopf, *json_format(text)), encoding="utf-8")
    except BaseException:
        for v in vorbereitet:
            v.unlink(missing_ok=True)
        raise
    ersetzen(paket, ["materialien.json", "paket.json"], sicherung)
    (sicherung / "plan.json").write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rest = [m for _, m in erfassungsbefunde(lade_paket(paket), katalog)[0]]
    print(f"Ausgeführt, Sicherung {sicherung}; verbleibende Verstöße: {len(rest)}")
    return 0 if not rest else 1


if __name__ == "__main__":
    sys.exit(main())
