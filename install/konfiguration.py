"""Lokale Konfiguration und gemeinsame Pfade der KlimaCheck-Installation."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import secrets
import shlex
import stat
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "core"), str(REPO / "web")]
from klimacheck_core import auftraege, laufzeit  # noqa: E402
from klimacheck_web import sprachmodul  # noqa: E402

GEMEINSAM = ("KC_DATEN", "KC_JOBS", "KC_BATCHES", "KC_PAKETE", "KC_SZENARIEN")
# Entfallen mit Schritt A der Nutzerverwaltung (DECISIONS 13.12.2026): kein Modus ohne Anmeldung, kein LAN-Schlüssel.
# Zeilen damit werden nicht geduldet (web/starten.sh, Installer); scripts/umgebung_bereinigen.py entfernt sie.
ENTFALLEN = ("KC_PUBLIC_MODE", "KC_ZUGANG")
# Compileroptionen einer neuen .palm.config.gfortran_default (creu 26.12.2026): wie auf dem Arbeitsrechner aus PALMs
# Testbau-Vorlage, PALM 25.10.1, packages/palm/model/tests/builds/gfortran_default/build_config.yml:
# compiler_options = options.default ohne -Werror (neuere GCC-Fassungen können neue Warnungen melden; Warnungen ändern
# das Ergebnis nicht), compiler_options_rrtmg = rrtmg_options.default. Statt PALMs -Ofast aus .palm.config.default;
# die Include-Pfade (-I) des Rechners bleiben. Nur beim Anlegen durch install/02_palm.sh; vorhandene Dateien bleiben.
PALM_VORLAGE = "PALM 25.10.1, packages/palm/model/tests/builds/gfortran_default/build_config.yml"
PALM_COMPILEROPTIONEN = {
    "compiler_options": "-cpp -O3 -ffpe-trap=invalid,zero,overflow -fimplicit-none -g -fbacktrace -Wall -Wextra "
                        "-pedantic -Wno-maybe-uninitialized -Wno-conversion -Wno-compare-reals -Wno-do-subscript "
                        "-Wno-surprising -ffree-line-length-none",
    "compiler_options_rrtmg": "-cpp -O3 -ffpe-trap=invalid,zero,overflow -g -fbacktrace",
}
# Ebenfalls wie auf dem Arbeitsrechner (Nachtrag creu 26.12.2026), nur in einer neuen Datei:
# - %cpp_options: -D__netcdf4 und -D__netcdf4_parallel ergänzen, falls sie fehlen; vorhandene Angaben bleiben. Ohne
#   __netcdf4_parallel bricht PALM 25.10.1 ab, sobald die Flächenausgabe nach NetCDF schreibt
#   (surface_data_output_mod.f90:3224 ff., SDO0004), und check_parameters.f90:2431–2449 schaltet das Ausgabeformat
#   zurück (PAC0145, PAC0146).
# - %linker_options und %linker_options_rrtmg: -Ofast entfällt, Bibliotheken und übrige Angaben bleiben. Mit -Ofast
#   bindet gcc beim Linken crtfastmath.o ein (gcc -dumpspecs), das sehr kleine Zahlen auf null setzt.
# %c_compiler_options bleibt (auf dem Arbeitsrechner gleich).
PALM_CPP_SCHALTER = ("-D__netcdf4", "-D__netcdf4_parallel")
PALM_LINKER_OHNE = {"linker_options": ("-Ofast",), "linker_options_rrtmg": ("-Ofast",)}
_ALTZEILE = re.compile(r"^\s*(?:export\s+)?(" + "|".join(ENTFALLEN) + r")=")
SPRACHE: str | None = None


def T(key: str, **params) -> str:
    return sprachmodul.text(f"cli.config.{key}", params, sprachmodul.kommandozeilensprache(SPRACHE))


def altzeilen(datei: Path) -> list[tuple[int, str]]:
    """Zeilen einer Umgebungsdatei, die eine entfallene Variable setzen: (Zeilennummer, Name), ohne Werte."""
    return [(i, m[1]) for i, z in enumerate(Path(datei).read_text(encoding="utf-8").splitlines(), 1)
            if (m := _ALTZEILE.match(z))]


def altzeilen_pruefen():
    """Abbruch, wenn die Umgebungsdatei oder die Prozessumgebung eine entfallene Variable enthält."""
    datei = os.environ.get("KC_UMGEBUNG")
    funde = altzeilen(datei) if datei and Path(datei).is_file() else []
    if funde:
        raise ValueError(T("obsolete_line", datei=datei, stellen=", ".join(f"{datei}:{n} ({name})" for n, name in funde)))
    gesetzt = [name for name in ENTFALLEN if name in os.environ]
    if gesetzt:
        raise ValueError(T("obsolete_env", names=", ".join(gesetzt)))


def host_pruefen():
    """Der Webdienst lauscht nur auf 127.0.0.1; andere Rechner erreichen ihn über HTTPS-Tunnel oder Proxy."""
    if (os.environ.get("KC_HOST") or "127.0.0.1") != "127.0.0.1":
        raise ValueError(T("host_local_only", host=os.environ["KC_HOST"]))


def pfad(name, vorgabe=None):
    wert = os.environ.get(name) or vorgabe
    if not wert or not Path(wert).is_absolute() or any(c in str(wert) for c in "\n\r"):
        raise ValueError(T("abs_path", name=name))
    return Path(wert)


def ausserhalb(name, datei, wurzeln):
    if any(datei.resolve().is_relative_to(p.resolve()) for p in wurzeln):
        raise ValueError(T("outside_shared", name=name, path=str(datei)))


def schluessel(pruefen=True):
    ziel = pfad("KC_KNOTENSCHLUESSEL")
    if ziel.is_symlink():
        raise ValueError(T("key_regular", path=str(ziel)))
    if ziel.exists():
        info = ziel.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError(T("key_private", path=str(ziel)))
        auftraege.schluessel_laden(ziel)
    elif pruefen or os.environ["KC_ROLLE"] == "rechner":
        raise ValueError(T("key_missing", path=str(ziel)))
    else:
        return ziel
    return None


def gemeinsame_pfade(*, bereit):
    altzeilen_pruefen()
    rolle = os.environ["KC_ROLLE"]
    from netzablage import installationsgrenze
    installationsgrenze(pfad("KC_UMGEBUNG"), os.environ, rolle)
    wurzeln = [pfad(name) for name in GEMEINSAM]
    daten, jobs, batches, pakete, szenarien = wurzeln
    repo = REPO.resolve()
    for name, ordner in zip(GEMEINSAM, wurzeln):
        if ordner != ordner.resolve():
            raise ValueError(T("resolved_path", name=name, path=str(ordner.resolve())))
        if ordner.is_relative_to(repo) or repo.is_relative_to(ordner):
            raise ValueError(T("separate_repo", name=name, path=str(ordner)))
        muss_existieren = bereit or name == "KC_DATEN" or not ordner.is_relative_to(daten)
        pruefpfad = ordner
        if not muss_existieren:
            while not pruefpfad.exists():
                pruefpfad = pruefpfad.parent
        if not pruefpfad.is_dir() or not os.access(pruefpfad, os.R_OK | os.W_OK | os.X_OK):
            raise ValueError(T("read_write", name=name, path=str(ordner)))

    vertraulich = ("KC_UMGEBUNG", "KC_KNOTENSCHLUESSEL")
    for name in vertraulich:
        ausserhalb(name, pfad(name), (*wurzeln, repo))
    if len({pfad(name).resolve() for name in vertraulich}) != len(vertraulich):
        raise ValueError(T("distinct_secrets"))
    for name in ("KC_VENV", "KC_PALM_CSD", "KC_PALM_SRC"):
        ausserhalb(name, pfad(name), wurzeln)
    if os.environ.get("KC_INSTALL_LOG"):
        ausserhalb("KC_INSTALL_LOG", pfad("KC_INSTALL_LOG"), wurzeln)
    if rolle == "web":
        ausserhalb("KC_BENUTZER", pfad("KC_BENUTZER", Path.home() / ".config/klimacheck/benutzer_profile.json"),
                   (*wurzeln, repo))
        port = os.environ.get("KC_PORT") or "8008"
        if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
            raise ValueError(T("port_range"))
        host_pruefen()
    if rolle == "rechner":
        for name in ("KC_PALM_BUILD", "KC_PALM_ARBEIT", "KC_PMETEO", "KC_PMETEO_VENV"):
            ausserhalb(name, pfad(name), wurzeln)
        ausserhalb("PALM-Temporärordner", pfad("KC_PALM_ARBEIT") / "tmp", wurzeln)
        # PALM liest Pfade als einzelne Wörter und expandiert sie in Shellbefehlen.
        for name in ("KC_JOBS", "KC_PALM_ARBEIT", "KC_PALM_BUILD", "KC_PALM_SRC"):
            if not re.fullmatch(r"[\w./-]+", str(pfad(name))):
                raise ValueError(T("palm_chars", name=name))
        kerne = os.environ["KC_KERNE"]
        if not re.fullmatch(r"[1-9][0-9]*", kerne):
            raise ValueError(T("cores_positive"))
    schlange = batches / ".auftraege"
    for ordner in (daten / "projekte", daten / "gemeinsam", daten / "gemeinsam/klima",
                   daten / "gemeinsam/klima/meteo", daten / "protokoll", schlange,
                   *(schlange / teil for teil in auftraege.ORDNER)):
        if ordner.is_symlink() or ((bereit or ordner.exists()) and
                                   (not ordner.is_dir() or not os.access(ordner, os.R_OK | os.W_OK | os.X_OK))):
            raise ValueError(T("shared_dir_invalid", path=str(ordner)))


def ablage_anlegen():
    gemeinsame_pfade(bereit=False)
    daten = pfad("KC_DATEN")
    for ordner in (daten / "projekte", daten / "gemeinsam/klima/meteo", daten / "protokoll",
                   *(pfad(name) for name in GEMEINSAM[1:])):
        ordner.mkdir(parents=True, exist_ok=True)
    auftraege.anlegen(pfad("KC_BATCHES") / ".auftraege")


def schreiben(ziel, inhalt, mode, *, ersetzen=True):
    if ziel.is_symlink():
        raise ValueError(T("no_symlink", path=str(ziel)))
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ziel.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        try:
            os.fchmod(tmp.fileno(), mode)
            tmp.write(inhalt)
            tmp.close()
            if ersetzen:
                temp.replace(ziel)
            else:
                os.link(temp, ziel)
        finally:
            temp.unlink(missing_ok=True)


def zugangsdatei_anlegen():
    """Ersteinrichtung (Schritt C, DECISIONS 13.12.2026): leere Zugangsdatei im Zugangsmodell 3 anlegen, damit der
    Webdienst startet und sich der Admin anmelden kann. Eine vorhandene Datei (auch ein Symlink) bleibt unberührt;
    der Rechenknoten braucht keine. Rückgabe: angelegte Datei oder None."""
    if os.environ["KC_ROLLE"] == "rechner":
        return None
    datei = pfad("KC_BENUTZER", Path.home() / ".config/klimacheck/benutzer_profile.json")
    if datei.exists() or datei.is_symlink():
        return None
    from klimacheck_web import zugaenge
    try:
        schreiben(datei, json.dumps(zugaenge.leer(), ensure_ascii=False, indent=2) + "\n", 0o600, ersetzen=False)
    except FileExistsError:
        return None
    print(T("access_file_created", path=str(datei)))
    return datei


def profildatei_anlegen():
    """Ersteinrichtung (Schritt B, DECISIONS 13.12.2026): Unterrichtsprofildatei aus der mitgelieferten Vorlage
    anlegen, damit der Webdienst startet (kein Rückfall auf die Vorlage zur Laufzeit). Eine vorhandene Datei (auch
    ein Symlink) bleibt unberührt; der Rechenknoten braucht keine. Rückgabe: angelegte Datei oder None."""
    if os.environ["KC_ROLLE"] == "rechner":
        return None
    from klimacheck_core import ablage
    from klimacheck_web import profile
    daten = pfad("KC_DATEN", str(Path(ablage.VORGABE).expanduser()))
    datei = pfad("KC_PROFILE", str(daten / "gemeinsam/unterrichtsprofile.json"))
    if datei.exists() or datei.is_symlink():
        return None
    try:
        schreiben(datei, profile.VORLAGE.read_text(encoding="utf-8"), 0o600, ersetzen=False)
    except FileExistsError:
        return None
    print(T("profile_file_created", path=str(datei)))
    return datei


def palm_stufe_optionen(optionen: str, env) -> str:
    """-c der palmrun-Optionen nach der bestätigten Vorgabe der CPU-Stufe (creu 25.12.2026): KC_PALM_STUFE_VORGABE=1
    mit gebauter Stufe → <PALM_KONFIG>_<stufe>; =0 → zurück auf <PALM_KONFIG> ohne Neuübersetzung; ohne Angabe
    unverändert. Die Stufe muss gebaut sein (MAKE_DEPOSITORY und Metadaten), sonst Abbruch."""
    vorgabe = env.get("KC_PALM_STUFE_VORGABE")
    if vorgabe not in ("0", "1"):
        return optionen
    teile = shlex.split(optionen)
    if "-c" not in teile[:-1]:
        raise SystemExit("KC_PALMRUN_OPTIONEN ohne -c")
    stufe = env.get("KC_PALM_STUFE") or "konservativ"
    konf = laufzeit.PALM_KONFIG
    stufen_konf = {f"{laufzeit.PALM_KONFIG}_{x}" for x in ("v2", "v3", "v4", "nativ")}
    if vorgabe == "0" and teile[teile.index("-c") + 1] not in stufen_konf:
        return optionen                               # andere Konfiguration (Instanz): nicht anfassen
    if vorgabe == "1" and stufe != "konservativ":
        konf = f"{laufzeit.PALM_KONFIG}_{stufe}"
        arbeit = Path(env["KC_PALM_ARBEIT"])
        dep = arbeit / f"MAKE_DEPOSITORY_{konf}"
        if dep.is_symlink() or not (dep / "palm").is_file() or not (arbeit / f"{dep.name}.stufe.json").is_file():
            raise SystemExit(f"PALM-Stufe {stufe} ist nicht gebaut ({dep}); Vorgabe bleibt {laufzeit.PALM_KONFIG}")
    teile[teile.index("-c") + 1] = konf
    return shlex.join(teile)


def umgebung_schreiben():
    altzeilen_pruefen()
    rolle = os.environ["KC_ROLLE"]
    ziel = pfad("KC_UMGEBUNG")
    env = os.environ
    namen = ("KC_REPO", "KC_ROLLE", "KC_VENV", "KC_PALM_CSD",
             "KC_DATEN", "KC_PAKETE", "KC_SZENARIEN", "KC_JOBS", "KC_BATCHES", "KC_PROTOKOLL")
    rechen_namen = ("KC_DEV", "KC_PALM_SRC", "KC_PALM_BUILD", "KC_PALM_ARBEIT", "KC_PMETEO", "KC_PMETEO_VENV", "KC_KERNE")
    werte = {name: env[name] for name in namen}
    werte["KC_PYTHON"] = str(pfad("KC_VENV") / "bin/python")
    werte["KC_SPRACHE"] = env.get("KC_SPRACHE") or "de"
    if rolle != "web":
        werte.update({name: env[name] for name in rechen_namen})
        werte["KC_PALMRUN_OPTIONEN"] = palm_stufe_optionen(
            env.get("KC_PALMRUN_OPTIONEN") or laufzeit.palmrun_optionen(int(env["KC_KERNE"])), env)
        for name in ("KC_PALM_STUFE", "KC_PALM_STUFE_VORGABE"):
            if env.get(name):
                werte[name] = env[name]
    if rolle != "gesamt":
        werte["KC_KNOTENSCHLUESSEL"] = env["KC_KNOTENSCHLUESSEL"]
    if rolle != "rechner":
        for name in ("KC_HOST", "KC_PORT", "KC_ABARBEITER", "KC_BENUTZER", "KC_DATENSCHUTZ"):
            if name in env:
                werte[name] = env[name]
        werte["KC_SITZUNG_SCHLUESSEL"] = env.get("KC_SITZUNG_SCHLUESSEL") or secrets.token_urlsafe(36)
    verwaltet = set(werte) | set(rechen_namen) | {"KC_PALMRUN_OPTIONEN", "KC_PALM_STUFE", "KC_PALM_STUFE_VORGABE"}
    altes = ziel.read_text(encoding="utf-8").splitlines() if ziel.exists() else []
    uebrig = []
    for zeile in altes:
        m = re.match(r"^\s*(?:export\s+)?(KC_\w+)=", zeile)
        if m and m[1] in verwaltet:
            continue
        if zeile.startswith('# KlimaCheck-Umgebung, geschrieben von install/04_') or re.fullmatch(
            r'case ":\$PATH:" in \*:.+:\*\) ;; \*\) export PATH=.+:"\$PATH";; esac', zeile
        ):
            continue
        uebrig.append(zeile)
    zeilen = ["# KlimaCheck-Umgebung, geschrieben von install/04_klimacheck.sh"]
    zeilen.extend(f"export {name}={shlex.quote(wert)}" for name, wert in werte.items())
    if rolle != "web":
        binpfad = shlex.quote(str(pfad("KC_PALM_BUILD") / "bin"))
        zeilen.append(f'case ":$PATH:" in *:{binpfad}:*) ;; *) export PATH={binpfad}:"$PATH";; esac')
    inhalt = "\n".join(zeilen + uebrig).rstrip() + "\n"
    schreiben(ziel, inhalt, 0o600)


def _geraet(ordner: Path) -> int:
    p = ordner
    while not p.exists():
        p = p.parent
    return p.stat().st_dev


def _includes(wert: str) -> list[str]:
    """Die -I-Angaben einer Optionszeile in ihrer Reihenfolge (``-I pfad`` oder ``-Ipfad``)."""
    teile, aus = wert.split(), []
    for i, t in enumerate(teile):
        if t == "-I" and i + 1 < len(teile):
            aus += [t, teile[i + 1]]
        elif t.startswith("-I") and t != "-I":
            aus.append(t)
    return aus


def palm_compileroptionen(zeilen: list[str]) -> list[str]:
    """Setzt :data:`PALM_COMPILEROPTIONEN` in die Zeilen einer neuen PALM-Konfiguration, mit den Include-Pfaden der
    Vorlage, ergänzt :data:`PALM_CPP_SCHALTER` in %cpp_options und streicht -Ofast in den Linkerzeilen
    (:data:`PALM_LINKER_OHNE`); meldet alles fürs Installationsprotokoll. Andere Zeilen bleiben."""
    aus = []
    for zeile in zeilen:
        treffer = re.match(r"^\s*%(\w+)\s+(.*)$", zeile)
        if treffer and (name := treffer[1]) in PALM_COMPILEROPTIONEN:
            inc = _includes(treffer[2])
            neu = " ".join([PALM_COMPILEROPTIONEN[name], *inc])
            weg = [t for t in treffer[2].split() if t not in neu.split()]
            zeile = f"{'%' + name:<24} {neu}"
            print(T("palm_compiler", name=name, options=neu, source=PALM_VORLAGE, dropped=" ".join(weg) or "-"))
        elif treffer and treffer[1] == "cpp_options":
            teile = treffer[2].split()
            dazu = [s for s in PALM_CPP_SCHALTER if s not in teile]
            zeile = f"{'%cpp_options':<24} {' '.join(teile + dazu)}"
            print(T("palm_cpp", options=" ".join(teile + dazu), added=" ".join(dazu) or "-"))
        elif treffer and (name := treffer[1]) in PALM_LINKER_OHNE:
            teile = treffer[2].split()
            weg = [t for t in teile if t in PALM_LINKER_OHNE[name]]
            zeile = f"{'%' + name:<24} {' '.join(t for t in teile if t not in PALM_LINKER_OHNE[name])}"
            print(T("palm_linker", name=name, dropped=" ".join(weg) or "-"))
        aus.append(zeile)
    for name in PALM_COMPILEROPTIONEN:
        if not any(re.match(rf"^\s*%{name}\s", z) for z in zeilen):
            print(T("palm_compiler_missing", name=name))
    print(T("palm_werror_dropped"))
    return aus


def palm_konfiguration(aktion, ziel, vorlage=None, *, fast_io=None, compiler_vorgabe=False):
    jobs = os.environ["KC_JOBS"]
    arbeit = os.environ["KC_PALM_ARBEIT"]
    if fast_io is None:
        # PALMs .palm.iofiles verlinkt BININ/SVFIN beim Fortsetzen (d3r) per Hardlink (in:lnpe) nach %fast_io_catalog;
        # im Einzelrechnerbetrieb müssen %base_data (KC_JOBS) und %fast_io_catalog auf demselben Dateisystem liegen.
        if os.environ.get("KC_ROLLE") != "rechner" and _geraet(Path(jobs)) != _geraet(Path(arbeit)):
            fast_io = str(Path(jobs).parent / "palm_tmp")
        else:
            fast_io = arbeit + "/tmp"
    else:
        fast_io = str(fast_io)
    if aktion != "palm-pruefen":
        Path(fast_io).mkdir(parents=True, exist_ok=True)
    # Sicherungen im Fallordner (creu 28.12.2026): PALM schreibt BINOUT und SVFOUT nach
    # $restart_data_path/<fall>/RESTART und SVF; palmteile.sicherungen sucht in KC_JOBS/<fall>. Daher
    # restart_data_path = KC_JOBS; %fast_io_catalog liegt oben schon auf demselben Dateisystem (Hardlinks BININ/SVFIN).
    # Rolle rechner: fast_io kann auf einem anderen Dateisystem liegen, und palmrun bindet einzelne Eingabedateien
    # (BININ, SVFIN) mit ln ohne Kopie ein (out:lnpe kopiert ersatzweise, in:lnpe nur bei Ordnern); dort unverändert.
    restart = fast_io if os.environ.get("KC_ROLLE") == "rechner" else jobs
    werte = {
        "base_directory": arbeit,
        "base_data": jobs,
        "user_source_path": jobs + "/$run_identifier/USER_CODE",
        "fast_io_catalog": fast_io,
        "restart_data_path": restart,
        "output_data_path": jobs,
        "local_jobcatalog": jobs + "/$run_identifier/LOG_FILES",
    }
    quelle = ziel if ziel.exists() or vorlage is None else vorlage
    zeilen = quelle.read_text(encoding="utf-8").splitlines()
    if compiler_vorgabe and quelle != ziel and aktion == "palm-schreiben":
        zeilen = palm_compileroptionen(zeilen)          # nur eine neue Datei; eine vorhandene bleibt, wie sie ist
    gesetzt = set()
    aenderungen = []
    for i, zeile in enumerate(zeilen):
        treffer = re.match(r"^\s*%(\w+)\s+(\S+)(.*)$", zeile)
        if not treffer or (name := treffer[1]) not in werte:
            continue
        if name in gesetzt:
            raise ValueError(T("palm_duplicate", name=name, path=str(quelle)))
        gesetzt.add(name)
        if treffer[2] != werte[name]:
            aenderungen.append(name)
            zeilen[i] = f"%{name:<20} {werte[name]}{treffer[3]}"
    for name in (name for name in werte if name not in gesetzt):
        aenderungen.append(name)
        zeilen.append(f"%{name:<20} {werte[name]}")
    if aktion == "palm-pruefen":
        if aenderungen:
            raise ValueError(T("palm_mismatch", path=str(ziel), names=", ".join(aenderungen)))
        return
    if ziel == quelle and not aenderungen:
        return
    mode = stat.S_IMODE(quelle.stat().st_mode)
    if ziel == quelle:
        sicherung = ziel.with_name(ziel.name + ".vor-knoten")
        if not sicherung.exists():
            schreiben(sicherung, quelle.read_text(encoding="utf-8"), mode, ersetzen=False)
        print(T("palm_adjusted", path=str(sicherung)))
    schreiben(ziel, "\n".join(zeilen) + "\n", mode)


def dienst_pfad():
    name = "rechenknoten" if os.environ["KC_ROLLE"] == "rechner" else "web"
    basis = pfad("XDG_CONFIG_HOME", Path.home() / ".config")
    return basis / "systemd/user" / f"klimacheck-{name}.service"


def dienst_inhalt():
    def literal(wert):
        return '"' + str(wert).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'

    rolle = os.environ["KC_ROLLE"]
    vorlage = (REPO / "install/systemd" / ("klimacheck-web.service.in" if rolle == "gesamt"
                                          else "klimacheck-knoten.service.in")).read_text(encoding="utf-8")
    if rolle == "gesamt":
        vorlage = "# Erstellt von install/installieren.sh\n" + vorlage
    werte = {"NAME": "Webknoten" if rolle == "web" else "Rechenknoten",
             "UMGEBUNG": literal("KC_UMGEBUNG=" + str(pfad("KC_UMGEBUNG"))),
             "START": literal(str(REPO / "install/knoten_starten.sh").replace("$", "$$")),
             "ROLLE": rolle}
    if rolle == "gesamt":
        werte.update(WEB=literal(str(REPO / "web")),
                     START=literal(str(REPO / "web/starten.sh").replace("$", "$$")),
                     PRUEFUNG=literal(str(REPO / "scripts/betriebsstand_pruefen.py").replace("$", "$$")),
                     REPO=literal(str(REPO).replace("$", "$$")))
    return re.sub(r"@(\w+)@", lambda m: werte[m[1]], vorlage)


def dienst_pruefen():
    ziel = dienst_pfad()
    if ziel.is_symlink() or not ziel.is_file() or ziel.read_text(encoding="utf-8") != dienst_inhalt():
        raise ValueError(T("service_profile_mismatch", path=str(ziel)))
    print(ziel)


def dienst_schreiben():
    ziel = dienst_pfad()
    ausserhalb("systemd-Benutzerdienst", ziel, [pfad(name) for name in GEMEINSAM])
    inhalt = dienst_inhalt()
    if ziel.exists():
        alt = ziel.read_text(encoding="utf-8")
        if alt == inhalt:
            print(ziel)
            return
        if not alt.startswith("# Erstellt von install/installieren.sh\n"):
            raise ValueError(T("service_exists", path=str(ziel)))
        # Derselbe Dienstname ist kein zusätzlicher Instanzdienst. Auch eine
        # verwaltete Hauptinstanz darf durch eine Testumgebung nicht übernommen werden.
        neu_umgebung = next(z for z in inhalt.splitlines() if z.startswith("Environment="))
        if neu_umgebung not in alt.splitlines():
            raise ValueError(T("service_profile_mismatch", path=str(ziel)))
    schreiben(ziel, inhalt, 0o644)
    print(ziel)


async def web_pruefen():
    from klimacheck_web.server import app

    pfad = "/api/sprache/de"
    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
             "http_version": "1.1", "method": "GET", "scheme": "http", "path": pfad,
             "raw_path": pfad.encode(), "root_path": "", "query_string": b"",
             "headers": [(b"host", b"localhost")], "client": ("127.0.0.1", 8000),
             "server": ("localhost", 80)}
    fertig = asyncio.Event()
    anfragedaten_gesendet = False
    status = None
    antwort = bytearray()

    async def empfangen():
        nonlocal anfragedaten_gesendet
        if not anfragedaten_gesendet:
            anfragedaten_gesendet = True
            return {"type": "http.request", "body": b"", "more_body": False}
        await fertig.wait()
        return {"type": "http.disconnect"}

    async def senden(nachricht):
        nonlocal status
        if nachricht["type"] == "http.response.start":
            status = nachricht["status"]
        elif nachricht["type"] == "http.response.body":
            antwort.extend(nachricht.get("body", b""))
            if not nachricht.get("more_body", False):
                fertig.set()

    try:
        await asyncio.wait_for(app(scope, empfangen, senden), timeout=15)
    except TimeoutError as e:
        raise ValueError(T("web_timeout", path=pfad)) from e
    if not fertig.is_set() or status != 200:
        raise ValueError(T("web_status", path=pfad, status=status))
    katalog = json.loads(antwort)
    if katalog.get("sprache") != "de" or not katalog.get("texte"):
        raise ValueError(T("web_no_catalog", path=pfad))


def main(argv=None):
    global SPRACHE
    sprache = sprachmodul.argv_sprache(argv)
    SPRACHE = sprache
    parser = argparse.ArgumentParser(description=sprachmodul.text("cli.config.description", sprache=sprache))
    parser.add_argument("aktion", choices=("vorpruefen", "daten", "ablage-anlegen", "umgebung",
                                          "palm-schreiben", "palm-pruefen", "dienst", "dienst-pruefen", "web-pruefen"),
                        help=sprachmodul.text("cli.config.action", sprache=sprache))
    parser.add_argument("palm_ziel", nargs="?", type=Path, help=sprachmodul.text("cli.config.palm_target", sprache=sprache))
    parser.add_argument("palm_vorlage", nargs="?", type=Path, help=sprachmodul.text("cli.config.palm_template", sprache=sprache))
    parser.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    parser.add_argument("--compileroptionen", action="store_true",
                        help=sprachmodul.text("cli.config.compiler_options", sprache=sprache))
    args = parser.parse_args(argv)
    SPRACHE = args.sprache
    try:
        if args.aktion in ("vorpruefen", "daten"):
            gemeinsame_pfade(bereit=args.aktion == "daten")
            schluessel(pruefen=args.aktion == "daten")
        elif args.aktion == "ablage-anlegen":
            ablage_anlegen()
        elif args.aktion == "umgebung":
            if os.environ["KC_ROLLE"] != "gesamt":
                gemeinsame_pfade(bereit=True)
                ziel = schluessel(pruefen=False)
                if ziel is not None:
                    try:
                        schreiben(ziel, secrets.token_hex(32) + "\n", 0o600, ersetzen=False)
                    except FileExistsError:
                        schluessel()
            umgebung_schreiben()
            zugangsdatei_anlegen()
            profildatei_anlegen()
        elif args.aktion == "dienst":
            dienst_schreiben()
        elif args.aktion == "dienst-pruefen":
            dienst_pruefen()
        elif args.aktion == "web-pruefen":
            asyncio.run(web_pruefen())
        else:
            if args.palm_ziel is None:
                parser.error(T("palm_file_missing"))
            palm_konfiguration(args.aktion, args.palm_ziel, args.palm_vorlage,
                               compiler_vorgabe=args.compileroptionen)
    except (OSError, ValueError) as e:
        print(T("error", error=str(e)), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
