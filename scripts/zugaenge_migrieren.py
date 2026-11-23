#!/usr/bin/env python3
"""Nutzerdatei auf das Zugangsmodell 2 umstellen (docs/web/de/zugaenge.md).

Liest die bisherige Nutzerdatei und einen ausdrücklichen Plan (Eigentümer, Bereiche, Freigaben,
Legacy-Stamm; privat neben der Nutzerdatei, weil die alten Schlüssel E-Mail-Adressen sein können)
und zeigt je Zugang, welche Projekte und Läufe er vorher und nachher sieht. Ohne --schreiben wird
nichts verändert. Mit --schreiben: alte Datei nach <datei>.modell1-<Zeitstempel>, neue Datei
atomar ersetzt; neu angelegte Zugänge (Klone) bekommen ein Startpasswort, das nur hier ausgegeben wird.

    python3 scripts/zugaenge_migrieren.py --alt ~/.config/klimacheck/benutzer_profile.json \\
        --plan ~/.config/klimacheck/zugaenge_plan.json [--schreiben]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "web"))
from klimacheck_web import zugaenge as za  # noqa: E402


def daten() -> Path:
    return Path(os.environ.get("KC_DATEN") or "~/klimacheck_daten").expanduser()


def jobs() -> Path:
    v = os.environ.get("KC_JOBS")
    return Path(v).expanduser() if v else Path(os.environ.get("KC_PALM_ARBEIT") or "~/dev/_palm_runs").expanduser() / "JOBS"


def projekte() -> list[str]:
    p = daten() / "projekte"
    return sorted(x.name for x in p.iterdir() if (x / "projekt.json").exists()) + ["legacy_hof"]


def szenarien(sid: str) -> list[str]:
    if sid == "legacy_hof":
        return sorted(p.stem for p in (daten() / "szenarien/legacy_hof").glob("*.json"))
    v = daten() / "projekte" / sid / "varianten"
    return ["ist"] + (sorted(x.stem if x.is_file() else x.name for x in v.iterdir() if not x.name.startswith("."))
                      if v.exists() else [])


def laeufe() -> list[tuple[str, str | None, str | None, bool]]:
    aus = []
    for j in sorted(p for p in jobs().iterdir() if p.is_dir()):
        sid = sz = None
        for suf in ("fall", "rezept", "webprofil"):
            f = j / f"{j.name}_{suf}.json"
            if f.exists():
                x = json.loads(f.read_text(encoding="utf-8"))
                if suf == "rezept":
                    sid, sz = x["projekt"]["kennung"], x["projekt"]["szenario"]
                else:
                    sid, sz = x.get("standort_id"), x.get("szenario_name", x.get("szenario"))
                break
        if sz and "/" in str(sz):
            sz = None                                  # Szenariopfad statt Name: keine Projektzuordnung
        aus.append((j.name, sid, sz, (j / "FERTIG").exists()))
    return aus


def standort_von(sid: str) -> str:
    """wie Speicher.standort_von: eigenes Paket, sonst Verweis in projekt.json."""
    pr = daten() / "projekte" / sid
    if (pr / "paket" / "paket.json").exists():
        return sid
    return json.loads((pr / "projekt.json").read_text(encoding="utf-8")).get("standort", sid)


def verschieben(v: dict, titel: str, schreiben: bool) -> list[str]:
    """Szenario v["szenario"] von Projekt v["von"] in Projekt v["nach"]; legt das Zielprojekt wie
    Speicher.projekt_anlegen an (Verweis auf den Standort, Klimabedingungen übernommen). Gibt die Schritte zurück."""
    P = daten() / "projekte"
    ziel, quelle = P / v["nach"], P / v["von"] / "varianten"
    schritte = []
    if not (ziel / "projekt.json").exists():
        ref = standort_von(v["von"])
        q = json.loads((P / ref / "projekt.json").read_text(encoding="utf-8"))
        klima = []
        for k in q.get("klima", []):
            k = dict(k)
            for f in ("rezept", "reihe"):
                if k.get(f) and not Path(k[f]).is_absolute() and not k[f].startswith(("~", "../")):
                    k[f] = str(Path("..") / ref / k[f])
            klima.append(k)
        d = {"titel": titel or f"Projekt {v['nach']} am Standort {ref}", "standort": ref, "varianten": [],
             "klima": klima, "rechnung": list(q.get("rechnung", [])), "batch": f"{v['nach']}_projekt",
             "angelegt": datetime.now().astimezone().isoformat(timespec="seconds")}
        schritte.append(f"Projekt {v['nach']} anlegen (Standort {ref})")
        if schreiben:
            (ziel / "varianten").mkdir(parents=True)
            (ziel / "projekt.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for alt in (quelle / f"{v['szenario']}.json", quelle / ".verlauf" / v["szenario"]):
        if alt.exists():
            neu = ziel / "varianten" / alt.relative_to(quelle)
            if neu.exists():
                raise SystemExit(f"Ziel gibt es schon: {neu}")
            schritte.append(f"{alt.relative_to(P)} -> {neu.relative_to(P)}")
            if schreiben:
                neu.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(alt), str(neu))
    return schritte


def vorher(alt: dict, profile: dict, key: str, L) -> tuple[list[str], int]:
    """Näherung der bisherigen Regeln (Projektliste ∩ Profil, Szenariolisten, Altbestand)."""
    n = alt["benutzer"][key]
    erlaubt = profile[n["profil"]]["unterricht"].get("projekte")
    proj = [s for s in n.get("projekte", []) if erlaubt is None or s in erlaubt]
    own = alt.get("szenarioeigentum", {})
    sicht = {}
    for s in proj:
        liste = n.get("szenarien", {}).get(s)
        sicht[s] = set(liste["sichtbar"]) if liste else {x for x in szenarien(s) if x == "ist" or f"{s}/{x}" not in own
                                                         or own[f"{s}/{x}"]["ersteller_id"] == n.get("zugangs_id")}
    jobs_ = jobs()
    n_l = sum(1 for f, sid, sz, _ in L if sid in sicht and sz in sicht[sid] and (jobs_ / f / f"{f}_fall.json").exists())
    return proj, n_l


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--alt", type=Path, required=True)
    a.add_argument("--plan", type=Path, required=True)
    a.add_argument("--profile", type=Path, default=None, help="Unterrichtsprofile (Vorgabe KC_DATEN/gemeinsam)")
    a.add_argument("--schreiben", action="store_true")
    o = a.parse_args(argv)
    alt = json.loads(o.alt.read_text(encoding="utf-8"))
    plan = json.loads(o.plan.read_text(encoding="utf-8"))
    profile = json.loads((o.profile or daten() / "gemeinsam/unterrichtsprofile.json").read_text(encoding="utf-8"))["profile"]
    neu, bericht = za.migrieren(alt, plan)
    alle, L = sorted(set(projekte()) | set(neu["projekte"])), laeufe()   # Plan-Projekte vor dem Anlegen mitzählen
    rueck = {v["login"]: k for k, v in plan["zugaenge"].items() if not v.get("entfernen")}
    print(f"Projekte {len(alle)}, Läufe {len(L)}; ohne Projektzuordnung: "
          f"{', '.join(f for f, sid, sz, _ in L if not sid or not sz) or '-'}\n")
    print(f"{'Zugang':22} {'vorher Projekte / Läufe':38} {'nachher Projekte / Läufe'}")
    for login, z in neu["zugaenge"].items():
        if login in rueck:
            p0, l0 = vorher(alt, profile, rueck[login], L)
            v = f"{len(p0)} / {l0}"
        else:
            v = "neu"
        p1 = za.sichtbare_projekte(neu, z, alle)
        l1 = sum(1 for f, sid, sz, fe in L if za.lauf_sichtbar(neu, z, f, sid, sz, fe))
        rollen = ", ".join(f"{s}:{za.rolle(neu, z, s)}" for s in p1)
        print(f"{login:22} {v:38} {len(p1)} / {l1}   [{rollen}]")
    for e in bericht["zugaenge"]:
        if e["aktion"] == "entfernt":
            print("entfernt: ein Bestandszugang")
    print("\nProjekte:", *(f"{p['projekt']}: Eigentümer {p['eigentuemer'] or '— (Admin)'}, Freigabe {p['freigabe']}, "
                           f"Bereich {p['bereich']}" for p in bericht["projekte"]), sep="\n  ")
    fremde = [k for k, e in neu["szenarioeigentum"].items()
              if (pr := neu["projekte"].get(k.split("/")[0])) and pr["eigentuemer"] not in (None, e["ersteller_id"])]
    if fremde:
        print("\nSzenarien anderer Ersteller in fremdem Eigentum (verschieben oder belassen):", ", ".join(fremde))
    stamm = neu["legacy"]["stamm_laeufe"]
    fehlt = [f for f in stamm if f not in {x[0] for x in L}]
    print(f"\nLegacy-Stamm: Szenarien {neu['legacy']['stamm_szenarien']}, Läufe {stamm}"
          + (f"; noch nicht vorhanden: {fehlt}" if fehlt else ""))
    for h in bericht["hinweise"]:
        print("Hinweis:", h)
    for v in bericht["verschieben"]:
        titel = plan["projekte"][v["nach"]].get("titel", "")
        print("\nVerschieben:", *verschieben(v, titel, False), sep="\n  ")
    if bericht["archiviert"]:
        print(f"\nArchiviert ({len(bericht['archiviert'])}):", ", ".join(bericht["archiviert"]))
    if not o.schreiben:
        print("\nTrockenlauf: nichts geschrieben.")
        return 0
    for v in bericht["verschieben"]:
        verschieben(v, plan["projekte"][v["nach"]].get("titel", ""), True)
    sicherung = o.alt.with_name(o.alt.name + ".modell1-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(o.alt, sicherung)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=o.alt.parent, delete=False) as f:
        json.dump(neu, f, ensure_ascii=False, indent=2); f.write("\n")
    os.chmod(f.name, 0o600)
    os.replace(f.name, o.alt)
    print(f"\ngeschrieben: {o.alt}; Sicherung: {sicherung}")
    for login, pw in bericht.get("startpasswoerter", {}).items():          # nur hier, nie gespeichert
        print(f"Startpasswort {login}: {pw}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
