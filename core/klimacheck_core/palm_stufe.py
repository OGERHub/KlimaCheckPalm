"""PALM-Übersetzung nach CPU-Stufe (creu 25.12.2026).

Vorgabe bleibt die konservative Übersetzung: gfortran ohne -march, also dessen Vorgabe -march=x86-64 -mtune=generic.
Daneben kann das Setup je Stufe eine eigene palmrun-Konfiguration und ein eigenes MAKE_DEPOSITORY bauen, Name
``<basis>_<stufe>``, nie als Link auf die konservative Fassung:

    konservativ  gfortran-Vorgabe (-march=x86-64 -mtune=generic), Konfiguration unverändert
    v2           -march=x86-64-v2 (SSE4.2, POPCNT)
    v3           -march=x86-64-v3 (AVX2, FMA)
    v4           -march=x86-64-v4 (AVX-512)
    nativ        -march=native (alle Befehle der CPU, auf der übersetzt wird)

Angeboten wird eine Stufe nur, wenn alle Kerne die Merkmale haben (/proc/cpuinfo, Schnittmenge über alle
Prozessoren) und ein Probeprogramm mit den Optionen übersetzt und läuft. Eine optimierte Stufe gibt es nur nach
ausdrücklicher Bestätigung; ohne Terminal, ohne Antwort oder bei unbekannter CPU bleibt es konservativ.

Neben dem Depository liegt ``MAKE_DEPOSITORY_<konf>.stufe.json`` mit CPU, Stufe, Optionen und Compilerversion.
Vor jedem Start prüft ``vor_start``, ob die CPU die Stufe kann (Meldung statt SIGILL), und dass eine Sicherung nur
mit derselben Fassung fortgesetzt wird; fall.json ``palm_fassung`` nennt Konfiguration, Stufe und Optionen.

Kommandozeile (in core/): python -m klimacheck_core.palm_stufe abfragen | waehlen | ableiten | metadaten | pruefen
"""
from __future__ import annotations

import json
import os
import platform
import shlex
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .meldungen import Meldung

STUFEN = ("konservativ", "v2", "v3", "v4", "nativ")
OPTIONEN = {"konservativ": "", "v2": "-march=x86-64-v2", "v3": "-march=x86-64-v3", "v4": "-march=x86-64-v4",
            "nativ": "-march=native"}
KONSERVATIV_OPTIONEN = "-march=x86-64 -mtune=generic"   # gfortran-Vorgabe, steht nicht in der Konfiguration
# Merkmale je Stufe nach den x86-64-Mikroarchitekturstufen (psABI); Namen wie in /proc/cpuinfo (LZCNT = abm,
# SSE3 = pni, OSXSAVE erscheint als xsave)
_V2 = frozenset({"cx16", "lahf_lm", "popcnt", "pni", "sse4_1", "sse4_2", "ssse3"})
_V3 = _V2 | {"avx", "avx2", "bmi1", "bmi2", "f16c", "fma", "abm", "movbe", "xsave"}
_V4 = _V3 | {"avx512f", "avx512bw", "avx512cd", "avx512dq", "avx512vl"}
MERKMALE = {"v2": _V2, "v3": _V3, "v4": _V4}
ENDUNG = ".stufe.json"

PROBE = """program kc_stufe_probe
  implicit none
  integer, parameter :: n = 4096
  double precision :: a(n), b(n), c(n), s
  integer :: i
  do i = 1, n
    a(i) = dble(i) * 0.5d0
    b(i) = 1.0d0 / dble(i)
  end do
  do i = 1, n
    c(i) = a(i) * b(i) + sqrt(abs(a(i) - b(i)))
  end do
  s = sum(c)
  if (s > 0.0d0) then
    print '(A)', 'kc_stufe_probe ok'
  else
    stop 1
  end if
end program kc_stufe_probe
"""


def cpu_lesen(text: str, kernarten: list[str] | None = None, architektur: str | None = None) -> dict:
    """/proc/cpuinfo auswerten: Modelle, Kerne, gemeinsame Merkmale aller Prozessoren, gemischte Kernarten.

    kernarten: Namen aus /sys/devices (cpu_core, cpu_atom) bei Hybrid-CPUs. Unbekannt ist eine CPU ohne Merkmale
    oder eine andere Architektur als x86_64."""
    bloecke, aktuell = [], {}
    for zeile in text.splitlines() + [""]:
        if not zeile.strip():
            if aktuell:
                bloecke.append(aktuell)
                aktuell = {}
            continue
        name, _, wert = zeile.partition(":")
        aktuell[name.strip()] = wert.strip()
    mengen = [frozenset(b.get("flags", "").split()) for b in bloecke if "processor" in b]
    modelle = sorted({b.get("model name", "") for b in bloecke if "processor" in b} - {""})
    arch = architektur or platform.machine()
    gemeinsam = frozenset.intersection(*mengen) if mengen else frozenset()
    bekannt = arch == "x86_64" and bool(gemeinsam)
    arten = sorted(kernarten or [])
    return {"modelle": modelle, "kerne": len(mengen), "architektur": arch, "bekannt": bekannt,
            "merkmale": sorted(gemeinsam), "merkmale_gleich": len(set(mengen)) <= 1,
            "kernarten": arten, "gemischt": len(arten) > 1 or len(set(mengen)) > 1 or len(modelle) > 1}


def cpu_abfragen(cpuinfo: str | Path = "/proc/cpuinfo", sysfs: str | Path = "/sys/devices") -> dict:
    """CPU dieses Rechners (oder die vorgetäuschte aus den Pfaden der Tests)."""
    try:
        text = Path(cpuinfo).read_text(encoding="utf-8", errors="replace")
    except OSError:
        text = ""
    arten = [p.name for p in Path(sysfs).glob("cpu_*") if (p / "cpus").is_file()] if Path(sysfs).is_dir() else []
    return cpu_lesen(text, arten)


def cpu_kann(cpu: dict, stufe: str, merkmale_bau: list[str] | None = None) -> list[str]:
    """Fehlende Merkmale für die Stufe (leer: die CPU kann sie). nativ: alle Merkmale der Bau-CPU."""
    if stufe == "konservativ":
        return []
    if not cpu.get("bekannt"):
        return ["cpu_unbekannt"]
    noetig = set(merkmale_bau or []) if stufe == "nativ" else MERKMALE[stufe]
    return sorted(noetig - set(cpu["merkmale"]))


def compiler_version(compiler: str = "gfortran") -> str:
    try:
        r = subprocess.run([compiler, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (r.stdout.splitlines() or [""])[0].strip()


def probe(compiler: str, optionen: str, ordner: Path | None = None) -> tuple[bool, str]:
    """Probeprogramm mit -O3 und den Optionen übersetzen und ausführen; (gelungen, Ausgabe)."""
    with tempfile.TemporaryDirectory(prefix="kc-stufe-", dir=ordner) as d:
        quelle, programm = Path(d) / "probe.f90", Path(d) / "probe"
        quelle.write_text(PROBE, encoding="utf-8")
        try:
            r = subprocess.run([compiler, "-O3", *shlex.split(optionen), str(quelle), "-o", str(programm)],
                               capture_output=True, text=True, timeout=120)
            if r.returncode:
                return False, (r.stderr or r.stdout).strip()[-400:]
            r = subprocess.run([str(programm)], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as x:
            return False, f"{type(x).__name__}: {x}"
        return r.returncode == 0 and "kc_stufe_probe ok" in r.stdout, (r.stdout + r.stderr).strip()[-400:]


def abfrage(cpu: dict | None = None, compiler: str = "gfortran", probe_fn=probe) -> dict:
    """Welche Stufen CPU und Compiler können. Je Stufe: angeboten, Optionen, Grund (cpu_fehlt mit Merkmalen,
    cpu_unbekannt, gemischte_merkmale, probe_fehlgeschlagen). konservativ ist immer angeboten."""
    cpu = cpu_abfragen() if cpu is None else cpu
    stufen = []
    for s in STUFEN:
        e = {"stufe": s, "optionen": OPTIONEN[s] or KONSERVATIV_OPTIONEN, "angeboten": True, "grund": None}
        if s != "konservativ":
            fehlt = cpu_kann(cpu, s, cpu.get("merkmale"))
            if fehlt:
                e.update(angeboten=False, grund="cpu_unbekannt" if fehlt == ["cpu_unbekannt"] else "cpu_fehlt",
                         fehlt=fehlt)
            elif s == "nativ" and not cpu["merkmale_gleich"]:
                # -march=native nimmt die Befehle des Kerns, auf dem übersetzt wird; verschieden ausgestattete Kerne
                # könnten Befehle bekommen, die andere nicht haben
                e.update(angeboten=False, grund="gemischte_merkmale")
            else:
                ok, ausgabe = probe_fn(compiler, OPTIONEN[s])
                if not ok:
                    e.update(angeboten=False, grund="probe_fehlgeschlagen", ausgabe=ausgabe)
        stufen.append(e)
    return {"cpu": cpu, "compiler": compiler, "compiler_version": compiler_version(compiler), "stufen": stufen}


def angeboten(a: dict) -> list[str]:
    return [e["stufe"] for e in a["stufen"] if e["angeboten"]]


def waehlen(a: dict, stufe: str | None, bestaetigt: bool) -> str:
    """Gewählte Stufe nach den Regeln: optimierte Stufe nur angeboten und ausdrücklich bestätigt; sonst Meldung.
    Ohne Wahl: konservativ."""
    if not stufe or stufe == "konservativ":
        return "konservativ"
    if stufe not in STUFEN:
        raise Meldung("msg.palm_level.unknown", f"PALM-Stufe {stufe!r} unbekannt", level=stufe,
                      allowed=", ".join(STUFEN))
    if stufe not in angeboten(a):
        e = next(x for x in a["stufen"] if x["stufe"] == stufe)
        raise Meldung("msg.palm_level.not_offered", f"PALM-Stufe {stufe} auf diesem Rechner nicht möglich ({e['grund']})",
                      level=stufe, reason=e["grund"], missing=", ".join(e.get("fehlt") or []))
    if not bestaetigt:
        raise Meldung("msg.palm_level.confirmation_required",
                      f"PALM-Stufe {stufe} nur nach ausdrücklicher Bestätigung", level=stufe)
    return stufe


def konfigname(basis: str, stufe: str) -> str:
    return basis if stufe == "konservativ" else f"{basis}_{stufe}"


def ableiten(basis_cfg: Path, ziel_cfg: Path, stufe: str) -> Path:
    """palmrun-Konfiguration einer Stufe aus der konservativen: Optionen an %compiler_options und
    %compiler_options_rrtmg angehängt, sonst unverändert (auch %user_source_path). Die Basis wird nur gelesen."""
    if stufe == "konservativ":
        raise ValueError("konservativ hat keine eigene Konfiguration")
    basis_cfg, ziel_cfg = Path(basis_cfg), Path(ziel_cfg)
    if ziel_cfg.resolve() == basis_cfg.resolve():
        raise ValueError("Ziel und Basis sind dieselbe Datei")
    zeilen, ersetzt = [], 0
    for z in basis_cfg.read_text(encoding="utf-8").splitlines():
        teile = z.split(None, 1)
        if teile and teile[0] in ("%compiler_options", "%compiler_options_rrtmg"):
            if "-march=" in z:
                raise ValueError(f"{basis_cfg}: {teile[0]} hat schon -march")
            z = f"{z.rstrip()} {OPTIONEN[stufe]}"
            ersetzt += 1
        zeilen.append(z)
    if ersetzt != 2:
        raise ValueError(f"{basis_cfg}: %compiler_options und %compiler_options_rrtmg nicht genau je einmal")
    kopf = (f"# Abgeleitet von {basis_cfg.name} durch klimacheck_core.palm_stufe: Stufe {stufe} "
            f"({OPTIONEN[stufe]}); eigenes MAKE_DEPOSITORY")
    inhalt = kopf + "\n" + "\n".join(zeilen) + "\n"
    if not ziel_cfg.is_file() or ziel_cfg.read_text(encoding="utf-8") != inhalt:
        ziel_cfg.write_text(inhalt, encoding="utf-8")
    return ziel_cfg


def _depository(palm_arbeit, konf: str) -> Path:
    return Path(palm_arbeit) / f"MAKE_DEPOSITORY_{konf}"


def metadatei(palm_arbeit, konf: str) -> Path:
    """Metadaten neben dem Depository; bei einem Link (umgebung_ableiten.sh) die des Ziels."""
    dep = _depository(palm_arbeit, konf)
    return dep.resolve().with_name(dep.resolve().name + ENDUNG) if dep.exists() else dep.with_name(dep.name + ENDUNG)


def metadaten_schreiben(palm_arbeit, konf: str, stufe: str, cpu: dict, compiler: str = "gfortran") -> Path:
    dep = _depository(palm_arbeit, konf)
    if stufe != "konservativ" and dep.is_symlink():
        raise ValueError(f"{dep} ist ein Link; eine Stufe braucht ein eigenes Depository")
    if not (dep / "palm").is_file():
        raise ValueError(f"{dep / 'palm'} fehlt")
    d = {"konfiguration": konf, "stufe": stufe, "optionen": OPTIONEN[stufe] or KONSERVATIV_OPTIONEN,
         "cpu": {"modelle": cpu["modelle"], "kerne": cpu["kerne"], "kernarten": cpu["kernarten"],
                 "merkmale": cpu["merkmale"]},
         "compiler": compiler, "compiler_version": compiler_version(compiler),
         "gebaut_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    ziel = metadatei(palm_arbeit, konf)
    ziel.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return ziel


def fassung(palm_arbeit, konf: str) -> dict:
    """Fassung einer Konfiguration: aus den Metadaten, ohne Metadaten konservativ (alle Builds vor 25.12.2026)."""
    p = metadatei(palm_arbeit, konf)
    if p.is_file():
        d = json.loads(p.read_text(encoding="utf-8"))
        return {"konfiguration": konf, "stufe": d["stufe"], "optionen": d["optionen"],
                "compiler_version": d.get("compiler_version"), "merkmale_bau": d.get("cpu", {}).get("merkmale"),
                "cpu_bau": ", ".join(d.get("cpu", {}).get("modelle") or [])}
    return {"konfiguration": konf, "stufe": "konservativ", "optionen": KONSERVATIV_OPTIONEN,
            "compiler_version": None, "merkmale_bau": None, "cpu_bau": None}


def cpu_pruefen(f: dict, cpu: dict | None = None) -> None:
    """Meldung statt SIGILL, wenn die CPU dieses Rechners die Stufe der Fassung nicht kann."""
    if f["stufe"] == "konservativ":
        return
    cpu = cpu_abfragen() if cpu is None else cpu
    fehlt = cpu_kann(cpu, f["stufe"], f.get("merkmale_bau"))
    if fehlt:
        raise Meldung("msg.palm_level.cpu_unsupported",
                      f"PALM-Fassung {f['konfiguration']} (Stufe {f['stufe']}) läuft auf dieser CPU nicht",
                      config=f["konfiguration"], level=f["stufe"], cpu=", ".join(cpu.get("modelle") or ["?"]),
                      missing=", ".join(fehlt))


def _konf(palmrun_optionen: str) -> str:
    teile = shlex.split(palmrun_optionen or "")
    return teile[teile.index("-c") + 1] if "-c" in teile[:-1] else "default"


def vor_start(job, fall: str, palm_arbeit, palmrun_optionen: str, *, fortsetzen: bool, schreiben: bool = True,
              cpu: dict | None = None) -> dict:
    """Vor jedem Start: CPU kann die Stufe, eine Sicherung wird nur mit derselben Fassung fortgesetzt; beim Start von
    vorn steht die Fassung danach in fall.json (palm_fassung). Ältere Fälle ohne Angabe gelten als konservativ."""
    job = Path(job)
    f = fassung(palm_arbeit, _konf(palmrun_optionen))
    cpu_pruefen(f, cpu)
    eintrag = {k: f[k] for k in ("konfiguration", "stufe", "optionen", "compiler_version", "cpu_bau")}
    bau = job / f"{fall}_fall.json"
    if not bau.is_file():
        return eintrag
    daten = json.loads(bau.read_text(encoding="utf-8"))
    alt = daten.get("palm_fassung")
    if fortsetzen:
        vorher = alt or {"stufe": "konservativ", "optionen": KONSERVATIV_OPTIONEN}
        if (vorher["stufe"], vorher["optionen"]) != (f["stufe"], f["optionen"]):
            raise Meldung("msg.palm_level.backup_other_build",
                          "Sicherung stammt aus einer anderen PALM-Fassung; nur mit derselben fortsetzen",
                          level=vorher["stufe"], options=vorher["optionen"], current_level=f["stufe"],
                          current_options=f["optionen"], config=f["konfiguration"])
        # Compiler (Prüfbericht C4, creu 25.12.2026): nur wenn beide Seiten eine Angabe haben; ältere Fälle wie bisher
        if vorher.get("compiler_version") and f["compiler_version"] and vorher["compiler_version"] != f["compiler_version"]:
            raise Meldung("msg.palm_level.backup_other_compiler",
                          "Sicherung stammt aus einer PALM-Fassung mit anderem Compiler; nur mit demselben fortsetzen",
                          compiler=vorher["compiler_version"], current_compiler=f["compiler_version"],
                          config=f["konfiguration"])
        return eintrag
    if schreiben and alt != eintrag:
        daten["palm_fassung"] = eintrag
        fd, name = tempfile.mkstemp(prefix=".fallbau-", dir=job)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(json.dumps(daten, ensure_ascii=False, indent=2, default=str) + "\n")
            os.chmod(name, bau.stat().st_mode & 0o777)
            os.replace(name, bau)
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
    return eintrag


def bestaetigungstext(a: dict, stufe: str, text) -> str:
    """Abfrage vor einer optimierten Stufe: CPU, Optionen und Folgen (text: Katalogfunktion der Sprache)."""
    cpu = a["cpu"]
    return text("cli.palm_level.confirm", cpu=", ".join(cpu["modelle"]) or "?", cores=cpu["kerne"],
                core_types=", ".join(cpu["kernarten"]) or "-", level=stufe, options=OPTIONEN[stufe],
                compiler=a["compiler_version"] or a["compiler"])


def _texte():
    web = str(Path(__file__).resolve().parents[2] / "web")
    if web not in sys.path:
        sys.path.insert(0, web)
    from klimacheck_web import sprachmodul
    return sprachmodul


def bericht(a: dict, text) -> str:
    """Ausgabe der Abfrage: CPU, Compiler, je Stufe angeboten oder Grund."""
    cpu = a["cpu"]
    zeilen = [text("cli.palm_level.cpu", cpu=", ".join(cpu["modelle"]) or "?", cores=cpu["kerne"],
                   architecture=cpu["architektur"], core_types=", ".join(cpu["kernarten"]) or "-"),
              text("cli.palm_level.compiler", compiler=a["compiler_version"] or a["compiler"])]
    for e in a["stufen"]:
        grund = "" if e["angeboten"] else text(f"cli.palm_level.reason.{e['grund']}",
                                               missing=", ".join(e.get("fehlt") or []))
        zeilen.append(text("cli.palm_level.offered" if e["angeboten"] else "cli.palm_level.not_offered",
                           level=e["stufe"], options=e["optionen"], reason=grund))
    return "\n".join(zeilen)


def antwort_lesen(zeile):
    """Antwort auf die Frage nach der PALM-Stufe: Groß- und Kleinschreibung und Leerzeichen egal; leere Zeile oder
    Ende der Eingabe (zeile == "") = konservativ (creu 27.12.2026)."""
    return "".join(zeile.split()).lower() or "konservativ"


def stufe_erfragen(stufen, T, lesen=None):
    """Fragt, bis eine angebotene Stufe genannt ist; bei unbekannter Eingabe Hinweis und erneute Frage."""
    lesen = lesen or sys.stdin.readline
    while True:
        print(T("cli.palm_level.question", levels=", ".join(stufen)), end=" ", file=sys.stderr, flush=True)
        stufe = antwort_lesen(lesen())
        if stufe in stufen:
            return stufe
        print(T("cli.palm_level.unknown_answer", levels=", ".join(stufen)), file=sys.stderr)


def main(argv=None) -> int:
    import argparse
    sm = _texte()
    s = sm.argv_sprache(argv)
    T = lambda k, **p: sm.text(k, p, sprache=s)   # noqa: E731
    ap = argparse.ArgumentParser(description=T("cli.palm_level.help.description"))
    ap.add_argument("--sprache", choices=("de", "en"), help=T("cli.help.language"))
    unter = ap.add_subparsers(dest="aktion", required=True)
    u = unter.add_parser("abfragen", help=T("cli.palm_level.help.query"))
    u.add_argument("--compiler", default="gfortran")
    u.add_argument("--json", action="store_true")
    u = unter.add_parser("waehlen", help=T("cli.palm_level.help.choose"))
    u.add_argument("--compiler", default="gfortran")
    u.add_argument("--stufe", choices=STUFEN, help=T("cli.palm_level.help.level"))
    u.add_argument("--bestaetigt", action="store_true", help=T("cli.palm_level.help.confirmed"))
    u = unter.add_parser("ableiten", help=T("cli.palm_level.help.derive"))
    u.add_argument("basis", type=Path)
    u.add_argument("ziel", type=Path)
    u.add_argument("stufe", choices=STUFEN[1:])
    u = unter.add_parser("metadaten", help=T("cli.palm_level.help.metadata"))
    u.add_argument("palm_arbeit", type=Path)
    u.add_argument("konfiguration")
    u.add_argument("stufe", choices=STUFEN)
    u.add_argument("--compiler", default="gfortran")
    u = unter.add_parser("pruefen", help=T("cli.palm_level.help.check"))
    u.add_argument("palm_arbeit", type=Path)
    u.add_argument("konfiguration")
    a = ap.parse_args(argv)
    s = sm.kommandozeilensprache(a.sprache)
    try:
        if a.aktion == "abfragen":
            erg = abfrage(compiler=a.compiler)
            print(json.dumps(erg, ensure_ascii=False, indent=1) if a.json else bericht(erg, T))
        elif a.aktion == "waehlen":
            # Ausgabe auf stdout: nur der Name der Stufe; Abfrage und Bericht auf stderr. Ohne Terminal, ohne
            # Antwort oder bei unbekannter CPU: konservativ. Unbeaufsichtigt mit Angabe der Stufe und --bestaetigt.
            erg = abfrage(compiler=a.compiler)
            print(bericht(erg, T), file=sys.stderr)
            stufe = a.stufe
            bestaetigt = a.bestaetigt
            if stufe is None and sys.stdin.isatty() and len(angeboten(erg)) > 1:
                stufe = stufe_erfragen(angeboten(erg), T)
                if stufe != "konservativ" and stufe in angeboten(erg):
                    print(bestaetigungstext(erg, stufe, T), file=sys.stderr)
                    print(T("cli.palm_level.confirm_prompt", level=stufe), end=" ", file=sys.stderr, flush=True)
                    bestaetigt = antwort_lesen(sys.stdin.readline()) == stufe   # wie die Frage (creu 27.12.2026)
                    if not bestaetigt:
                        print(T("cli.palm_level.kept_conservative"), file=sys.stderr)
                        stufe = "konservativ"
            elif stufe not in (None, "konservativ") and bestaetigt:
                print(bestaetigungstext(erg, stufe, T), file=sys.stderr)
            print(waehlen(erg, stufe, bestaetigt))
        elif a.aktion == "ableiten":
            print(ableiten(a.basis, a.ziel, a.stufe))
        elif a.aktion == "metadaten":
            print(metadaten_schreiben(a.palm_arbeit, a.konfiguration, a.stufe, cpu_abfragen(), a.compiler))
        else:
            f = fassung(a.palm_arbeit, a.konfiguration)
            cpu_pruefen(f)
            print(T("cli.palm_level.check_ok", config=f["konfiguration"], level=f["stufe"], options=f["optionen"]))
    except Meldung as m:
        print(sm.meldungstext(m.code, m.params, s), file=sys.stderr)
        return 3
    except (OSError, ValueError) as x:
        print(T("cli.palm_level.error", error=str(x)), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
