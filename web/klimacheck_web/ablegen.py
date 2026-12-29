"""Ergebnisse eines fertigen Falls in den Datenordner ablegen (Schicht 2 in docs/ablage.md).

    python -m klimacheck_web.ablegen <fall> [--git]
    python -m klimacheck_web.ablegen --batch <name> [--batch …] [--git]   fertige Fälle dieser Batches nachholen
    python -m klimacheck_web.ablegen --projekt <id> [--git]              fertige Fälle dieses Projekts (standort_id)
    python -m klimacheck_web.ablegen --alle [--git]                      alle fertigen Fälle in KC_JOBS

Ziel: <KC_DATEN>/projekte/<standort_id>/ergebnisse/<fall>/, ohne Projektordner <KC_DATEN>/ergebnisse/<fall>/:
  berichte/<berichtsstamm>/           Einzelbericht (JSON, HTML DE und EN, SHA-256-Manifest)
  <fall>_bericht.html/.json/.sha256   Laufbericht zur Prüfung des Rohpakets
  lauf/                               fall.json, antrieb.json, szenario.json, PALM parin, header, cpu, <fall>_paketstand/,
                                      <fall>_ausgabe.json (Zuschnitt-Manifest: Ausschnitt und Prüfsummen je Datei)
  szenario_paket/                     Kopie von <fall>_szenario_paket/ (falls vorhanden)
  analyse/                            Export des Untersuchungsgebiets (klimacheck_web.export: GeoTIFF je Größe,
                                      ein Band je Ausgabezeit, QML, GPKG, CSV, README.txt)
  ablage.json                         SHA-256 jeder abgelegten Datei, Prüfsumme des Berichts, Code-Stand, Fehler
  notiz.md                            Notiz zum Lauf (laufnotiz.py), änderbar, daher nicht in ablage.json

Einmalig: Ein vorhandener Zielordner bleibt unverändert; gehört er zu einem anderen Lauf (andere fall.json), meldet
ablegen das (ANDERER_LAUF, Rückgabe 1). Der Server ist die einzige Stelle, die rechnet und
ablegt; der Datenordner ist der Spiegel zum Lesen. Mit --git werden nur die Textdateien dieses Ordners ins
git des Datenordners eingetragen (Raster und GeoPackages schließt dessen .gitignore aus; ihre Prüfsummen stehen
in ablage.json). Fehler beim Analyseexport stehen in ablage.json. Ein Fehler beim Einzelbericht lässt die
Ablage für einen erneuten Versuch offen.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

_CORE = Path(__file__).resolve().parents[2] / "core"
if _CORE.is_dir() and str(_CORE) not in sys.path:
    sys.path.insert(0, str(_CORE))

from . import bericht as br
from . import run_report, sprachmodul

LAUF_DATEIEN = ("{f}_fall.json", "{f}_rezept.json", "{f}_kennung.txt", "{f}_kennzeichnung.json", "{f}_domain.nc",
                "{f}_antrieb.json", "{f}_antrieb_reihe.json", "{f}_szenario.json", "{f}_ausgabe.json",
                "MONITORING/{f}_parin.000", "MONITORING/{f}_header.000", "MONITORING/{f}_cpu.000")
BERICHT_FEHLER = "Einzelbericht fehlgeschlagen"
# Unter dem Namen liegt schon die Ablage eines anderen Laufs (andere fall.json); sie bleibt unverändert (29.12.2026)
ANDERER_LAUF = "anderer Lauf unter diesem Namen abgelegt"


def ziel_ordner(daten: Path, job: Path, fall: str) -> Path:
    try:
        sid = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8")).get("standort_id")
    except (OSError, ValueError):
        sid = None
    if sid and (daten / "projekte" / sid).is_dir():
        return daten / "projekte" / sid / "ergebnisse" / fall
    if not sid:                    # ohne Laufordner: die vorhandene Ablage im Projekt finden (29.12.2026)
        vorhanden = [p for p in (daten / "projekte").glob(f"*/ergebnisse/{fall}") if p.is_dir()]
        if len(vorhanden) == 1:
            return vorhanden[0]
    return daten / "ergebnisse" / fall


def gleicher_lauf(ziel: Path, job: Path, fall: str) -> bool | None:
    """Gehört die Ablage in ``ziel`` zu diesem Laufordner? Vergleich der Prüfsumme von <fall>_fall.json aus
    ablage.json mit der Datei im Laufordner; None, wenn eine Seite fehlt."""
    try:
        alt = json.loads((ziel / "ablage.json").read_text(encoding="utf-8"))["dateien"][f"lauf/{fall}_fall.json"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    neu = job / f"{fall}_fall.json"
    return br.sha256(neu) == alt if neu.is_file() else None


def _git(daten: Path, ziel: Path, fall: str) -> str:
    """Nur diesen Ordner eintragen und committen; andere Änderungen im Datenordner bleiben unberührt."""
    if not (daten / ".git").exists():
        return "kein git im Datenordner"
    pfad = subprocess.run(["git", "-C", str(daten), "rev-parse", "--git-path", "klimacheck-ablage.lock"],
                          capture_output=True, text=True)
    if pfad.returncode:
        return "git-Pfad: " + pfad.stderr.strip()
    lockdatei = Path(pfad.stdout.strip())
    if not lockdatei.is_absolute():
        lockdatei = daten / lockdatei
    with lockdatei.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _git_eintragen(daten, ziel, fall)


def _git_eintragen(daten: Path, ziel: Path, fall: str) -> str:
    """add und commit bilden gemeinsam einen geschützten Ablageschritt."""
    rel = str(ziel.relative_to(daten))
    r = subprocess.run(["git", "-C", str(daten), "add", "--", rel], capture_output=True, text=True)
    if r.returncode:
        return "git add: " + r.stderr.strip()
    r = subprocess.run(["git", "-C", str(daten), "commit", "-q", "-m", f"Ergebnisse {fall} abgelegt", "--", rel],
                       capture_output=True, text=True)
    return "eingetragen" if r.returncode == 0 else "git commit: " + (r.stderr or r.stdout).strip()


def ablegen(sp, fall: str, git: bool = False) -> dict:
    job = sp.k.jobs / fall
    try:
        fertig = (job / "FERTIG").open("rb")
    except FileNotFoundError:
        return {"fall": fall, "status": "nicht fertig, übersprungen"}
    with fertig:
        # Einzelstart und Batchende können denselben fertigen Fall ablegen.
        fcntl.flock(fertig, fcntl.LOCK_EX)
        ziel = ziel_ordner(sp.k.daten, job, fall)
        if ziel.exists() and any(ziel.iterdir()):
            if gleicher_lauf(ziel, job, fall) is False:
                return {"fall": fall, "status": ANDERER_LAUF, "ziel": str(ziel)}
            return {"fall": fall, "status": "schon abgelegt", "ziel": str(ziel)}
        ziel.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ziel.parent, prefix=f".{fall}-") as tmp:
            entwurf = Path(tmp) / ziel.name
            try:
                publiziert = run_report.published_report(run_report.report_directory(sp.k.daten), fall)
                schema, fassung = run_report.bundle_version(publiziert) if publiziert else (0, 0)
                revision = fassung + 1 if schema == run_report.SCHEMA_VERSION else 1
                bundle = run_report.create_report(job, fall, entwurf / "berichte", report_version=revision)
                run_report.verify_report_files(bundle)
            except Exception as e:                                   # noqa: BLE001
                return {"fall": fall, "status": BERICHT_FEHLER, "fehler": {"einzelbericht": f"{type(e).__name__}: {e}"}}
            fehler = _ablage_schreiben(sp, job, fall, entwurf)
            entwurf.rename(ziel)
        aus = {"fall": fall, "status": "abgelegt", "ziel": str(ziel), "fehler": fehler}
        if git:
            aus["git"] = _git(sp.k.daten, ziel, fall)
        return aus


def _ablage_schreiben(sp, job: Path, fall: str, ziel: Path) -> dict:
    fehler = {}
    if not (job / f"{fall}_bericht.json").exists():
        try:
            br.bericht(job, fall)
        except Exception as e:                                       # noqa: BLE001
            fehler["bericht"] = f"{type(e).__name__}: {e}"
    for n in ("html", "json", "sha256"):
        for q in (job / f"{fall}_bericht.{n}", job / f"{fall}_bericht_v2.{n}"):
            if q.exists():
                shutil.copy2(q, ziel / q.name)
    (ziel / "lauf").mkdir()
    for muster in LAUF_DATEIEN:
        q = job / muster.format(f=fall)
        if q.exists():
            shutil.copy2(q, ziel / "lauf" / q.name)
    if (job / f"{fall}_paketstand").is_dir():
        shutil.copytree(job / f"{fall}_paketstand", ziel / "lauf" / f"{fall}_paketstand")
    if (job / f"{fall}_szenario_paket").is_dir():
        shutil.copytree(job / f"{fall}_szenario_paket", ziel / "szenario_paket")
    if (job / "USER_CODE").is_dir():          # PALM-Quelltextkorrekturen der LES (fall.json palm_quelltext)
        shutil.copytree(job / "USER_CODE", ziel / "lauf" / "USER_CODE", symlinks=True)
    try:
        from .export import exportieren
        exportieren(sp, fall, ziel / "analyse")
    except Exception as e:                                           # noqa: BLE001
        fehler["analyse"] = f"{type(e).__name__}: {e}"
    from klimacheck_core.szenario_paket import code_stand
    b = job / f"{fall}_bericht.json"
    meta = {
        "fall": fall, "abgelegt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "werkzeug": "klimacheck_web.ablegen", "code_stand": code_stand(), "quelle_job": str(job),
        "bericht_sha256": br.sha256(b) if b.exists() else None,
        "hinweis": "Spiegel zum Lesen. Rohausgabe (NetCDF, Treiber) bleibt auf dem Server; ihre Prüfsummen "
                   "stehen im Bericht unter lauf.pruefsummen.",
        "fehler": fehler,
        "dateien": {p.relative_to(ziel).as_posix(): br.sha256(p) for p in sorted(ziel.rglob("*")) if p.is_file()},
    }
    (ziel / "ablage.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if (job / f"{fall}_notiz.md").exists():                          # änderbar, daher nach ablage.json und nicht darin
        shutil.copy2(job / f"{fall}_notiz.md", ziel / "notiz.md")
    return fehler


def auswahl(sp, batches: list[str] | None = None, projekt: str | None = None, alle: bool = False) -> list[str]:
    """Fertige Fälle nach Batch (batch.json, eintraege[].fall), Projekt (fall.json, standort_id) oder alle."""
    fertig = {p.parent.name for p in sp.k.jobs.glob("*/FERTIG")}
    if alle:
        return sorted(fertig)
    faelle = set()
    for b in batches or []:
        d = sp.k.batches / b / "batch.json"
        if not d.exists():
            raise SystemExit(sprachmodul.text("cli.archive.batch_missing", {"batch_id": b, "path": str(d)}, sprachmodul.kommandozeilensprache()))
        faelle |= {e["fall"] for e in json.loads(d.read_text(encoding="utf-8"))["eintraege"]}
    if projekt:
        for f in fertig:
            try:
                if json.loads((sp.k.jobs / f / f"{f}_fall.json").read_text(encoding="utf-8")).get("standort_id") == projekt:
                    faelle.add(f)
            except (OSError, ValueError):
                pass
    return sorted(faelle & fertig)


def main(argv=None) -> int:
    from .speicher import Speicher
    sprache = sprachmodul.argv_sprache(argv)

    def text(key, **params):
        return sprachmodul.text(key, params, sprache)

    ap = argparse.ArgumentParser(description=text("cli.archive.description"))
    ap.add_argument("fall", nargs="?")
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(), help=text("cli.help.language"))
    ap.add_argument("--batch", action="append", metavar="NAME", help=text("cli.archive.batch"))
    ap.add_argument("--projekt", metavar="ID", help=text("cli.archive.project"))
    ap.add_argument("--alle", action="store_true", help=text("cli.archive.all"))
    ap.add_argument("--git", action="store_true", help=text("cli.archive.git"))
    a = ap.parse_args(argv)
    wahl = [bool(a.fall), bool(a.batch or a.projekt), a.alle]
    if sum(wahl) != 1:
        ap.error(text("cli.archive.missing_selection"))
    sp = Speicher()
    faelle = [a.fall] if a.fall else auswahl(sp, a.batch, a.projekt, a.alle)
    print(text("cli.archive.count", count=len(faelle)), file=sys.stderr)
    status = 0
    for f in faelle:
        ergebnis = ablegen(sp, f, a.git)
        print(json.dumps(ergebnis, ensure_ascii=False))
        if ergebnis["status"] in (BERICHT_FEHLER, ANDERER_LAUF):
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
