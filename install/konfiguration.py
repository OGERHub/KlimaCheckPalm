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
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import auftraege  # noqa: E402

GEMEINSAM = ("KC_DATEN", "KC_JOBS", "KC_BATCHES", "KC_PAKETE", "KC_SZENARIEN")


def pfad(name, vorgabe=None):
    wert = os.environ.get(name) or vorgabe
    if not wert or not Path(wert).is_absolute() or any(c in str(wert) for c in "\n\r"):
        raise ValueError(f"{name} braucht einen absoluten Pfad")
    return Path(wert)


def ausserhalb(name, datei, wurzeln):
    if any(datei.resolve().is_relative_to(p.resolve()) for p in wurzeln):
        raise ValueError(f"{name} muss außerhalb der gemeinsamen Ablage liegen: {datei}")


def schluessel(pruefen=True):
    ziel = pfad("KC_KNOTENSCHLUESSEL")
    if ziel.is_symlink():
        raise ValueError(f"Knotenschlüssel muss eine lokale reguläre Datei sein: {ziel}")
    if ziel.exists():
        info = ziel.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError(f"Knotenschlüssel muss dem Dienstbenutzer gehören und privat sein (chmod 600): {ziel}")
        auftraege.schluessel_laden(ziel)
    elif pruefen or os.environ["KC_ROLLE"] == "rechner":
        raise ValueError(f"Knotenschlüssel fehlt: {ziel}. Die lokale Kopie des Webknotens wird benötigt.")
    else:
        return ziel
    return None


def gemeinsame_pfade(*, bereit):
    rolle = os.environ["KC_ROLLE"]
    wurzeln = [pfad(name) for name in GEMEINSAM]
    daten, jobs, batches, pakete, szenarien = wurzeln
    repo = REPO.resolve()
    for name, ordner in zip(GEMEINSAM, wurzeln):
        if ordner != ordner.resolve():
            raise ValueError(f"{name} braucht den auf beiden Knoten identischen, aufgelösten Pfad: {ordner.resolve()}")
        if ordner.is_relative_to(repo) or repo.is_relative_to(ordner):
            raise ValueError(f"{name} und das Code-Repository brauchen getrennte Ablagen: {ordner}")
        muss_existieren = bereit or name == "KC_DATEN" or not ordner.is_relative_to(daten)
        pruefpfad = ordner
        if not muss_existieren:
            while not pruefpfad.exists():
                pruefpfad = pruefpfad.parent
        if not pruefpfad.is_dir() or not os.access(pruefpfad, os.R_OK | os.W_OK | os.X_OK):
            raise ValueError(f"{name} muss auf der bereitgestellten Datenablage les- und schreibbar sein: {ordner}")

    vertraulich = ("KC_UMGEBUNG", "KC_KNOTENSCHLUESSEL")
    for name in vertraulich:
        ausserhalb(name, pfad(name), (*wurzeln, repo))
    if len({pfad(name).resolve() for name in vertraulich}) != len(vertraulich):
        raise ValueError("Umgebungsdatei und Knotenschlüssel brauchen verschiedene Pfade")
    for name in ("KC_VENV", "KC_PALM_CSD", "KC_PALM_SRC"):
        ausserhalb(name, pfad(name), wurzeln)
    if os.environ.get("KC_INSTALL_LOG"):
        ausserhalb("KC_INSTALL_LOG", pfad("KC_INSTALL_LOG"), wurzeln)
    if rolle == "web":
        ausserhalb("KC_BENUTZER", pfad("KC_BENUTZER", Path.home() / ".config/klimacheck/benutzer_profile.json"),
                   (*wurzeln, repo))
        port = os.environ.get("KC_PORT") or "8008"
        if not port.isascii() or not port.isdecimal() or not 1 <= int(port) <= 65535:
            raise ValueError("KC_PORT muss zwischen 1 und 65535 liegen")
        modus = os.environ.get("KC_PUBLIC_MODE") or "0"
        if modus not in {"0", "1"}:
            raise ValueError("KC_PUBLIC_MODE muss 0 oder 1 sein")
        if modus == "1" and os.environ.get("KC_HOST", "127.0.0.1") != "127.0.0.1":
            raise ValueError("KC_PUBLIC_MODE=1 benötigt KC_HOST=127.0.0.1")
    if rolle == "rechner":
        for name in ("KC_PALM_BUILD", "KC_PALM_ARBEIT", "KC_PMETEO", "KC_PMETEO_VENV"):
            ausserhalb(name, pfad(name), wurzeln)
        ausserhalb("PALM-Temporärordner", pfad("KC_PALM_ARBEIT") / "tmp", wurzeln)
        # PALM liest Pfade als einzelne Wörter und expandiert sie in Shellbefehlen.
        for name in ("KC_JOBS", "KC_PALM_ARBEIT", "KC_PALM_BUILD", "KC_PALM_SRC"):
            if not re.fullmatch(r"[\w./-]+", str(pfad(name))):
                raise ValueError(f"{name} enthält für PALM unzulässige Pfadzeichen")
        kerne = os.environ["KC_KERNE"]
        if not re.fullmatch(r"[1-9][0-9]*", kerne):
            raise ValueError("KC_KERNE muss eine positive Prozesszahl sein")
    schlange = batches / ".auftraege"
    for ordner in (daten / "projekte", daten / "gemeinsam", daten / "gemeinsam/klima",
                   daten / "gemeinsam/klima/meteo", daten / "protokoll", schlange,
                   *(schlange / teil for teil in auftraege.ORDNER)):
        if ordner.is_symlink() or ((bereit or ordner.exists()) and
                                   (not ordner.is_dir() or not os.access(ordner, os.R_OK | os.W_OK | os.X_OK))):
            raise ValueError(f"Gemeinsamer Ordner fehlt, ist verlinkt oder nicht schreibbar: {ordner}")


def ablage_anlegen():
    gemeinsame_pfade(bereit=False)
    daten = pfad("KC_DATEN")
    for ordner in (daten / "projekte", daten / "gemeinsam/klima/meteo", daten / "protokoll",
                   *(pfad(name) for name in GEMEINSAM[1:])):
        ordner.mkdir(parents=True, exist_ok=True)
    auftraege.anlegen(pfad("KC_BATCHES") / ".auftraege")


def schreiben(ziel, inhalt, mode, *, ersetzen=True):
    if ziel.is_symlink():
        raise ValueError(f"Dateiziel darf kein symbolischer Link sein: {ziel}")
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


def umgebung_schreiben():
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
        werte["KC_PALMRUN_OPTIONEN"] = f'-c gfortran_default -a "d3#" -X {env["KC_KERNE"]} -v -z'
    if rolle != "gesamt":
        werte["KC_KNOTENSCHLUESSEL"] = env["KC_KNOTENSCHLUESSEL"]
    if rolle != "rechner":
        for name in ("KC_HOST", "KC_PORT", "KC_PUBLIC_MODE", "KC_BENUTZER", "KC_DATENSCHUTZ"):
            if name in env:
                werte[name] = env[name]
        werte["KC_ZUGANG"] = env.get("KC_ZUGANG") or secrets.token_urlsafe(18)
        werte["KC_SITZUNG_SCHLUESSEL"] = env.get("KC_SITZUNG_SCHLUESSEL") or secrets.token_urlsafe(36)
    verwaltet = set(werte) | set(rechen_namen) | {"KC_PALMRUN_OPTIONEN"}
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


def palm_konfiguration(aktion, ziel, vorlage=None):
    jobs = os.environ["KC_JOBS"]
    arbeit = os.environ["KC_PALM_ARBEIT"]
    werte = {
        "base_directory": arbeit,
        "base_data": jobs,
        "user_source_path": jobs + "/$run_identifier/USER_CODE",
        "fast_io_catalog": arbeit + "/tmp",
        "restart_data_path": arbeit + "/tmp",
        "output_data_path": jobs,
        "local_jobcatalog": jobs + "/$run_identifier/LOG_FILES",
    }
    quelle = ziel if ziel.exists() or vorlage is None else vorlage
    zeilen = quelle.read_text(encoding="utf-8").splitlines()
    gesetzt = set()
    aenderungen = []
    for i, zeile in enumerate(zeilen):
        treffer = re.match(r"^\s*%(\w+)\s+(\S+)(.*)$", zeile)
        if not treffer or (name := treffer[1]) not in werte:
            continue
        if name in gesetzt:
            raise ValueError(f"Mehrfacher PALM-Pfadeintrag %{name} in {quelle}")
        gesetzt.add(name)
        if treffer[2] != werte[name]:
            aenderungen.append(name)
            zeilen[i] = f"%{name:<20} {werte[name]}{treffer[3]}"
    for name in (name for name in werte if name not in gesetzt):
        aenderungen.append(name)
        zeilen.append(f"%{name:<20} {werte[name]}")
    if aktion == "palm-pruefen":
        if aenderungen:
            raise ValueError(f"PALM-Pfade in {ziel} stimmen nicht: {', '.join(aenderungen)}")
        return
    if ziel == quelle and not aenderungen:
        return
    mode = stat.S_IMODE(quelle.stat().st_mode)
    if ziel == quelle:
        sicherung = ziel.with_name(ziel.name + ".vor-knoten")
        if not sicherung.exists():
            schreiben(sicherung, quelle.read_text(encoding="utf-8"), mode, ersetzen=False)
        print(f"PALM-Pfade angepasst. Ursprüngliche Konfiguration: {sicherung}")
    schreiben(ziel, "\n".join(zeilen) + "\n", mode)


def dienst_pfad():
    name = "web" if os.environ["KC_ROLLE"] == "web" else "rechenknoten"
    basis = pfad("XDG_CONFIG_HOME", Path.home() / ".config")
    return basis / "systemd/user" / f"klimacheck-{name}.service"


def dienst_schreiben():
    ziel = dienst_pfad()
    ausserhalb("systemd-Benutzerdienst", ziel, [pfad(name) for name in GEMEINSAM])

    def literal(wert):
        return '"' + str(wert).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'

    vorlage = (REPO / "install/systemd/klimacheck-knoten.service.in").read_text(encoding="utf-8")
    rolle = os.environ["KC_ROLLE"]
    werte = {"NAME": "Webknoten" if rolle == "web" else "Rechenknoten",
             "UMGEBUNG": literal("KC_UMGEBUNG=" + str(pfad("KC_UMGEBUNG"))),
             "START": literal(str(REPO / "install/knoten_starten.sh").replace("$", "$$")),
             "ROLLE": rolle}
    inhalt = re.sub(r"@(\w+)@", lambda m: werte[m[1]], vorlage)
    if ziel.exists():
        alt = ziel.read_text(encoding="utf-8")
        if alt == inhalt:
            print(ziel)
            return
        if not alt.startswith("# Erstellt von install/installieren.sh\n"):
            raise ValueError(f"Vorhandenen Benutzerdienst zuerst separat sichern und entfernen: {ziel}")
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
        raise ValueError(f"Webanfrage {pfad} hat das Zeitlimit überschritten") from e
    if not fertig.is_set() or status != 200:
        raise ValueError(f"Webanfrage {pfad} fehlgeschlagen (HTTP-Status {status})")
    katalog = json.loads(antwort)
    if katalog.get("sprache") != "de" or not katalog.get("texte"):
        raise ValueError(f"Webanfrage {pfad} hat keinen Sprachkatalog geliefert")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aktion", choices=("vorpruefen", "daten", "ablage-anlegen", "umgebung",
                                          "palm-schreiben", "palm-pruefen", "dienst", "web-pruefen"))
    parser.add_argument("palm_ziel", nargs="?", type=Path)
    parser.add_argument("palm_vorlage", nargs="?", type=Path)
    args = parser.parse_args()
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
        elif args.aktion == "dienst":
            dienst_schreiben()
        elif args.aktion == "web-pruefen":
            asyncio.run(web_pruefen())
        else:
            if args.palm_ziel is None:
                parser.error("PALM-Konfigurationsdatei fehlt")
            palm_konfiguration(args.aktion, args.palm_ziel, args.palm_vorlage)
    except (OSError, ValueError) as e:
        print(f"FEHLER: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
