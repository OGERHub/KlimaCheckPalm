"""PALM-LES in Teilen rechnen: Sicherungspunkte an Ausgabeslots, „Anhalten und sichern“, Fortsetzen ab Sicherung.

Jeder LES-Lauf schreibt Restart-Daten (palmrun -a "d3# restart"; palmrun setzt write_binary, PALM schreibt am Ende
jedes Teils RESTART/<fall>_d3d.<zyklus>, palm.f90). Sichtfaktoren berechnet jeder Teil selbst, kein Teil bekommt
svfout oder svfin (creu 28.12.2026): radiation_presimulate_solar_pos zählt die Sonnenstände bis end_time; Teil 0 hat
das volle end_time, die Fortsetzungsteile ein gekürztes (_p3dr), die Zahl weicht je nach Tag ab, und das Lesen der
Sichtfaktordatei bricht dann mit RAD0058 (ndsidir) ab (kc_palm_liebig_ist_ist_v0_2_0_5, Teil 1; nachgerechnet für
Marburg, 21 h Lauf, Mai bis September: 126 von 153 Tagen betroffen).
Weil PALM 25.10.1 die laufenden Mittelungssummen des Strahlungsmodells (RTM *_av, radiation_model_mod.f90) nicht in
Restart-Dateien sichert (und USM-Teilsummen verwirft), müssen Sicherungspunkte immer bei average_count_3d == 0 liegen:
- Teil 0 (d3#) nutzt INPUT/<fall>_p3d unverändert (namelist_sha256 bleibt gültig). Bei Vorlauf (spinup_time > 0) oder
  mehreren Ausgabeslots setzt dieser Treiber DO_STOP_NOW schon während des Vorlaufs: PALM beendet den Vorlauf
  vollständig, stoppt nach dem ersten LES-Zeitschritt (vor dt_averaging_input, average_count_3d == 0) und sichert
  d3d.000.
- Jeder Fortsetzungsteil (d3r) liest die jüngste Sicherung (-a "d3r restart") über INPUT/<fall>_p3dr mit
  initializing_actions = 'read_restart_data' und setzt end_time deterministisch auf das nächste Ziel-Vielfache des
  Ausgabeintervalls (dt_data_output_av bzw. dt_data_output, ggf. mehrere Slots bis KC_SICHERUNG_MIN Wandzeit). PALM
  schreibt die Ausgabe des Slots, setzt average_count_3d = 0 zurück und beendet den Teil sauber mit neuer Sicherung.
  Die ursprüngliche Laufendzeit aus _p3d bleibt die Obergrenze, auch für den Rundungsaufschlag an Ausgabeslots.

Behalten wird nur die jüngste Sicherung; nach dem vollständigen Lauf werden Restart-Daten und Sichtfaktoren gelöscht.
Jeder Teil schreibt eigene Ausgabedateien (<fall>_3d.000.nc, .001.nc …); zuschnitt.py bereinigt ungeschriebene
Parallel-NetCDF-Slots und wandelt sie in NETCDF4_CLASSIC für netCDF4.MFDataset. Restart-Daten von PALM 25.10 sind an
die Prozesszahl gebunden (restart_data_format 'mpi_shared_memory'): eine Fortsetzung läuft mit denselben
palmrun-Optionen wie der Anfang.

  python3 -m klimacheck_web.palmteile <fall> --job J --palm-arbeit P --palmrun X --optionen "..." [--fortsetzen]
                                      [--sicherung-verwerfen]
Ein Start von vorn (ohne --fortsetzen) löscht Sicherung, Ausgaben und MONITORING. Hat der Fall eine Sicherung, bricht
er ab, außer --sicherung-verwerfen ist gesetzt; dieselbe Regel wie für alle Startwege (creu 24.12.2026,
warteschlange.sicherung_pruefen). Die Warteschlange setzt den Schalter nur nach ausdrücklicher Bestätigung.
Rückgabe: 0 Lauf bis end_time gerechnet, 3 auf Wunsch gesichert und beendet, 1 Fehler.
Überblick: docs/laufverwaltung.md (Abschnitt Sicherungspunkte).
"""
from __future__ import annotations

import argparse
import math
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

from . import sprachmodul, wiederanlauf

SICHERUNG_MIN_VORGABE = 60.0          # Festlegung 06.12.2026: Zielabstand der Sicherungspunkte in Minuten Wandzeit
GESICHERT = 3                         # Rückgabewert: auf Wunsch („Anhalten und sichern“) gesichert und beendet
SICHERN = ".sichern"                  # Merker im Jobordner: nach dem laufenden Slot/Teil sichern und beenden
PRUEF_S = 5.0
PALM_UNBEGRENZT = 9.0e6               # PALM-Vorgabe 9999999.9 für nicht gesetzte Zeitintervalle


def sicherung_min() -> float:
    """Abstand der Sicherungspunkte in Minuten Wandzeit (KC_SICHERUNG_MIN, Vorgabe 60)."""
    try:
        w = float(os.environ.get("KC_SICHERUNG_MIN", SICHERUNG_MIN_VORGABE))
    except ValueError:
        return SICHERUNG_MIN_VORGABE
    return w if w > 0 else SICHERUNG_MIN_VORGABE


def aktivierung(optionen: str, fortsetzung: bool) -> list[str]:
    """palmrun-Optionen eines Teils: Aktivierung d3# bzw. d3r, dazu restart; nie svfout oder svfin (RAD0058, Kopftext)."""
    teile = shlex.split(optionen)
    if "-a" in teile:
        i = teile.index("-a")
        alt = teile[i + 1].split() if i + 1 < len(teile) else []
        del teile[i:i + 2]
    else:
        alt = ["d3#"]
    neu = [w for w in alt if w not in ("d3#", "d3r", "restart", "svfout", "svfin")]
    neu = ["d3r" if fortsetzung else "d3#", *neu, "restart"]
    return [*teile, "-a", " ".join(neu)]


def _namelist_ohne_kommentare(text: str) -> str:
    return "\n".join(z.split("!", 1)[0] for z in text.splitlines())


def parameter_s(job: Path, fall: str, name: str) -> float | None:
    """Numerischen Namelist-Parameter aus INPUT/<fall>_p3d lesen (auch nach Komma in derselben Zeile)."""
    t = _namelist_ohne_kommentare((job / "INPUT" / f"{fall}_p3d").read_text(encoding="utf-8"))
    m = re.search(rf"(?:^|[\s,])\b{re.escape(name)}\s*=\s*([0-9.eEdD+-]+)", t, re.MULTILINE)
    if not m:
        return None
    return float(m.group(1).replace("d", "e").replace("D", "e"))


def endzeit_s(job: Path, fall: str) -> float:
    w = parameter_s(job, fall, "end_time")
    if w is None:
        raise ValueError(f"{fall}_p3d: end_time fehlt")
    return w


def ausgabeslot_s(job: Path, fall: str) -> float | None:
    """Ausgabe-/Mittelungsintervall für saubere Sicherungspunkte (average_count_3d == 0), sonst None."""
    for name in ("dt_data_output_av", "dt_data_output", "dt_do2d_xy", "dt_do3d"):
        w = parameter_s(job, fall, name)
        if w is not None and 0.0 < w < PALM_UNBEGRENZT:
            return w
    return None


def vorlaufzeit_s(job: Path, fall: str) -> float:
    w = parameter_s(job, fall, "spinup_time")
    return w if w is not None and w > 0.0 else 0.0


def mittelungseingang_s(job: Path, fall: str) -> float:
    w = parameter_s(job, fall, "dt_averaging_input")
    return w if w is not None and w >= 0.0 else 0.0


def _fortran_float(wert: float) -> str:
    s = f"{wert:.6f}".rstrip("0")
    return s + "0" if s.endswith(".") else s


def p3dr_schreiben(job: Path, fall: str, *, endzeit: float | None = None) -> Path:
    """Fortsetzungs-Namelist mit optional früherem Teilende; die ursprüngliche Laufendzeit bleibt die Obergrenze."""
    quelle, ziel = job / "INPUT" / f"{fall}_p3d", job / "INPUT" / f"{fall}_p3dr"
    t, n = re.subn(r"initializing_actions\s*=\s*'[^']*'", "initializing_actions = 'read_restart_data'",
                   quelle.read_text(encoding="utf-8"))
    if n != 1:
        raise ValueError(f"{fall}_p3d: initializing_actions nicht eindeutig ({n})")
    if endzeit is not None:
        teilende = _fortran_float(endzeit)
        # Auch die Rundung auf die Namelist-Präzision darf die reguläre Endzeit nicht überschreiten.
        # Am Ende den ursprünglichen Zahlenwert erhalten: kein künstlich längerer Wetterantrieb nötig.
        regulaeres_ende = float(teilende) >= endzeit_s(job, fall)
        t, n_ende = re.subn(
            r"(^\s*end_time\s*=\s*)([0-9.eEdD+-]+)",
            lambda m: m[1] + (m[2] if regulaeres_ende else teilende),
            t,
            count=1,
            flags=re.MULTILINE,
        )
        if n_ende != 1:
            raise ValueError(f"{fall}_p3d: end_time nicht eindeutig ({n_ende})")
    if not ziel.exists() or ziel.read_text(encoding="utf-8") != t:
        ziel.write_text(t, encoding="utf-8")
    return ziel


def sicherungen(job: Path, fall: str) -> list[Path]:
    """Restart-Dateien nach Zyklus (RESTART/<fall>_d3d.NNN), älteste zuerst."""
    d = job / "RESTART"
    return sorted(p for p in d.glob(f"{fall}_d3d*") if p.is_file()) if d.is_dir() else []


def _altlasten_bereinigen(job: Path, fall: str) -> None:
    """Vor einem frischen Start (ohne --fortsetzen) alte Teil-Reste entfernen; SVF/ bleibt bis zum Laufende liegen."""
    (job / "INPUT" / f"{fall}_p3dr").unlink(missing_ok=True)
    (job / wiederanlauf.DATEI).unlink(missing_ok=True)
    (job / wiederanlauf.PALM_FERTIG).unlink(missing_ok=True)
    for ordner, muster in (
        ("RESTART", f"{fall}_d3d*"),
        ("OUTPUT", f"{fall}_*.nc"),
        ("MONITORING", f"{fall}_*"),
    ):
        d = job / ordner
        if d.is_dir():
            for p in d.glob(muster):
                if p.is_file():
                    p.unlink(missing_ok=True)


def modellzeit_s(job: Path, fall: str, seit_ns: int = 0) -> float | None:
    """Letzte Modellzeit im PALM-Laufprotokoll (MONITORING/<fall>_rc*), nur Dateien ab seit_ns."""
    from .pipeline import modellsekunden
    dateien = [p for p in (job / "MONITORING").glob(f"{fall}_rc*") if p.is_file() and p.stat().st_mtime_ns >= seit_ns]
    for p in sorted(dateien, key=lambda p: p.stat().st_mtime_ns, reverse=True):
        with p.open("rb") as f:
            groesse = p.stat().st_size
            f.seek(max(0, groesse - 65536))
            zeilen = f.read().decode(errors="replace").splitlines()
        t = modellsekunden(zeilen[1:] if groesse > 65536 else zeilen)
        if t is not None:
            return t
    return None


def arbeitskatalog(palm_arbeit: Path, optionen: str) -> Path:
    """Temporärer PALM-Ordner aus der mit -c gewählten Konfiguration."""
    teile = shlex.split(optionen)
    konf = teile[teile.index("-c") + 1] if "-c" in teile[:-1] else "default"
    katalog = Path("tmp")
    datei = palm_arbeit / f".palm.config.{konf}"
    if datei.is_file():
        for z in datei.read_text(errors="replace").splitlines():
            felder = z.split(None, 1)
            if len(felder) == 2 and felder[0] == "%fast_io_catalog":
                katalog = Path(os.path.expanduser(os.path.expandvars(felder[1].strip())))
    return palm_arbeit / katalog


def arbeitskataloge(palm_arbeit: Path, optionen: str) -> tuple[Path, ...]:
    # Bereits gestartete Läufe können beim Neuschreiben der Konfiguration noch im alten tmp liegen.
    bisher = palm_arbeit / "tmp"
    try:
        katalog = arbeitskatalog(palm_arbeit, optionen)
    except (OSError, ValueError):
        return (bisher,)
    return (katalog,) if katalog == bisher else (katalog, bisher)


def arbeitsordner(palm_arbeit: Path, optionen: str, fall: str) -> list[Path]:
    """Laufende Arbeitsordner von palmrun: $fast_io_catalog/<fall>.<id>."""
    katalog = arbeitskatalog(palm_arbeit, optionen)
    return [d for d in katalog.glob(f"{fall}.*") if d.is_dir()] if katalog.is_dir() else []


def stopp_anfordern(palm_arbeit: Path, optionen: str, fall: str) -> int:
    n = 0
    for d in arbeitsordner(palm_arbeit, optionen, fall):
        (d / "DO_STOP_NOW").touch()
        n += 1
    return n


def _status(job: Path, **felder) -> None:
    from . import warteschlange as ws
    if (job / "status.json").exists():
        ws.status_setzen(job, **felder)


def _gespeicherter_stand(job: Path) -> tuple[float | None, int | None]:
    import json
    p = job / "status.json"
    if not p.is_file():
        return None, None
    try:
        s = (json.loads(p.read_text(encoding="utf-8")).get("sicherung") or {})
        t = float(s["modellzeit_s"]) if s.get("modellzeit_s") is not None else None
        teil = int(s["teil"]) if s.get("teil") is not None else None
        return t, teil
    except (OSError, ValueError, TypeError):
        return None, None


def aufraeumen_ende(job: Path, fall: str) -> None:
    """Nach dem vollständigen Lauf: Restart-Daten und Sichtfaktoren werden nicht mehr gebraucht."""
    wiederanlauf.palm_abschliessen(job, fall)
    for d, muster in (("RESTART", f"{fall}_d3d*"), ("SVF", f"{fall}_svf*")):
        for p in (job / d).glob(muster):
            p.unlink(missing_ok=True)
    (job / wiederanlauf.DATEI).unlink(missing_ok=True)


def rechnen(fall: str, job: Path, palm_arbeit: Path, palmrun: str, optionen: str, *, fortsetzen: bool = False,
            minuten: float | None = None, log: Path | None = None, sprache: str | None = None,
            verwerfen: bool = False) -> int:
    sprache = sprachmodul.kommandozeilensprache(sprache)
    T = lambda k, **p: sprachmodul.text(f"log.palm_parts.{k}", p, sprache)   # noqa: E731
    log = log or job / "palmrun.log"
    minuten = minuten or sicherung_min()
    (job / SICHERN).unlink(missing_ok=True)
    _status(job, teile=True)                          # nur solche Läufe lassen sich sichern (warteschlange.sichern)
    if fortsetzen and wiederanlauf.palm_fertig(job, fall):
        # Stromausfall zwischen PALM-Ende und Abschluss der Nachbearbeitung.
        aufraeumen_ende(job, fall)
        return 0

    hat_p3d = (job / "INPUT" / f"{fall}_p3d").is_file()
    ende = endzeit_s(job, fall) if hat_p3d else None
    slot = ausgabeslot_s(job, fall) if hat_p3d else None
    vorlauf = vorlaufzeit_s(job, fall) if hat_p3d else 0.0
    dt_ein = mittelungseingang_s(job, fall) if hat_p3d else 0.0
    # 1 ms über dem Slot verhindert, dass simulated_time (inkl. spinup_time) infolge IEEE-754-Rundung einen
    # Zeitschritt vor time_do_av >= dt_data_output_av endet, und liegt weit unter dt_averaging_input (Standard 10 s).
    slot_eps = min(1e-3, 0.1 * dt_ein) if dt_ein > 0.0 else 0.0

    teil = 0
    t_stand = 0.0
    sek_je_slot: float | None = None
    if fortsetzen:
        if not sicherungen(job, fall):
            with log.open("a") as f:
                f.write(T("no_restart_data") + "\n")
            return 1
        stand = wiederanlauf.vorbereiten(job, fall)
        if stand is not None:
            # RUN_CONTROL kann bereits zur später unterbrochenen Rechnung gehören.
            t_stand, teil = stand["modellzeit_s"], stand["teil"] + 1
        else:
            t_rc = modellzeit_s(job, fall)
            t_st, teil_st = _gespeicherter_stand(job)
            t_stand = max(x for x in (0.0, t_rc, t_st) if x is not None)
            teil = (teil_st + 1) if teil_st is not None else max(1, len(list((job / "MONITORING").glob(f"{fall}_rc*"))))
    else:
        if sicherungen(job, fall) and not verwerfen:   # Sicherung nie stillschweigend löschen (creu 24.12.2026)
            with log.open("a") as f:
                f.write(T("restart_data_kept") + "\n")
            return 1
        _altlasten_bereinigen(job, fall)

    modus = "a" if fortsetzen else "w"
    while True:
        ziel_ende: float | None = None
        anzahl_slots = 1
        stopp_vorlauf = False

        if slot is not None:
            if teil == 0:
                # Teil 0 nutzt INPUT/<fall>_p3d unverändert (namelist_sha256 bleibt gültig). Bei Vorlauf oder mehreren
                # Slots sofort nach Vorlaufende (Schritt 1, average_count_3d == 0) sichern, danach Slot-Teile über _p3dr.
                stopp_vorlauf = vorlauf > 0.0 or ende > slot + 1e-6
                ziel_ende = 0.0 if stopp_vorlauf else ende
            else:
                erledigt = int(math.floor((t_stand + 0.5 * slot) / slot))
                if not (job / SICHERN).exists() and sek_je_slot and sek_je_slot > 0.0:
                    anzahl_slots = max(1, int((minuten * 60.0) // sek_je_slot))
                ziel_ende = min(ende, (erledigt + anzahl_slots) * slot)
                if ziel_ende <= t_stand + 1e-3:
                    ziel_ende = ende
                auf_slot = abs(ziel_ende - round(ziel_ende / slot) * slot) < 1e-6
                p3dr_ende = ziel_ende + (slot_eps if auf_slot else 0.0)
                p3dr_schreiben(job, fall, endzeit=p3dr_ende)
        elif teil:
            p3dr_schreiben(job, fall)

        befehl = [palmrun, "-r", fall, *aktivierung(optionen, teil > 0)]
        start_ns = time.time_ns()
        with log.open(modus) as f:
            f.write(T("part_start", part=teil, command=shlex.join(befehl), minutes=f"{minuten:g}") + "\n")
            if (kennung := job / f"{fall}_kennung.txt").is_file():   # eine Zeile Laufkennung (creu 29.12.2026)
                f.write("=== " + kennung.read_text(encoding="utf-8").splitlines()[0] + f" ({kennung.name})\n")
            f.flush()
            beginn = f.tell()
            # eigener Startordner je Lauf, Verweise je Teil erneuert (laufzeit.startordner, creu 28.12.2026); palm_arbeit
            # bleibt sonst überall gleich (Arbeitskatalog, DO_STOP_NOW, Modellzeit, Sicherungen)
            from klimacheck_core.laufzeit import startordner
            p = subprocess.Popen(befehl, cwd=startordner(palm_arbeit, fall, optionen), stdin=subprocess.DEVNULL,
                                 stdout=f, stderr=subprocess.STDOUT)
            angefordert = False
            gestartet = time.monotonic()
            while True:
                try:
                    rc = p.wait(timeout=PRUEF_S)
                    break
                except subprocess.TimeoutExpired:
                    pass
                if slot is not None:
                    if stopp_vorlauf and not angefordert:
                        angefordert = stopp_anfordern(palm_arbeit, optionen, fall) > 0
                elif not angefordert and ((job / SICHERN).exists() or time.monotonic() - gestartet >= minuten * 60):
                    angefordert = stopp_anfordern(palm_arbeit, optionen, fall) > 0
            dauer_s = time.monotonic() - gestartet
        modus = "a"
        with log.open("rb") as f:
            f.seek(beginn)
            ausgabe = f.read().decode(errors="replace")
        if "palmrun finished" not in ausgabe or "palmrun crashed" in ausgabe or rc:
            return 1

        if slot is None:
            if not angefordert:                      # ohne Stoppanforderung endet PALM nur bei end_time
                aufraeumen_ende(job, fall)
                _status(job, sicherung=None, teil=teil)
                return 0
            if ende is None:
                ende = endzeit_s(job, fall)
            t = modellzeit_s(job, fall, start_ns)
            if t is not None and t + 0.01 >= ende:
                aufraeumen_ende(job, fall)
                _status(job, sicherung=None, teil=teil)
                return 0
        else:
            assert ende is not None
            if teil > 0:
                sek_je_slot = dauer_s / max(1, anzahl_slots)
            t_rc = modellzeit_s(job, fall, start_ns)
            if stopp_vorlauf:
                if not angefordert and t_rc is not None and t_rc + 0.01 >= ende:
                    aufraeumen_ende(job, fall)
                    _status(job, sicherung=None, teil=teil)
                    return 0
                t = t_rc if t_rc is not None else 0.0
            else:
                assert ziel_ende is not None
                t = max(t_rc if t_rc is not None else 0.0, ziel_ende)
                if ziel_ende + 0.01 >= ende:
                    aufraeumen_ende(job, fall)
                    _status(job, sicherung=None, teil=teil)
                    return 0

        neu = [s for s in sicherungen(job, fall) if s.stat().st_mtime_ns >= start_ns]
        if not neu or t is None:
            with log.open("a") as f:
                f.write(T("restart_missing", part=teil) + "\n")
            return 1
        t_stand = t
        stand = {"modellzeit_s": round(t, 2), "endzeit_s": ende, "datei": neu[-1].name, "teil": teil,
                 "zeit": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        wiederanlauf.speichern(job, fall, stand)
        _status(job, sicherung=stand, teil=teil)
        for alt in sicherungen(job, fall):
            if alt != neu[-1]:
                alt.unlink(missing_ok=True)            # erst nach dauerhaft quittierter neuer Sicherung
        with log.open("a") as f:
            f.write(T("saved", part=teil, model_time=f"{t:.0f}", end_time=f"{ende:.0f}", file=neu[-1].name) + "\n")
        if (job / SICHERN).exists():
            (job / SICHERN).unlink(missing_ok=True)
            return GESICHERT
        teil += 1


def main(argv=None) -> int:
    s = sprachmodul.argv_sprache(argv)
    T = lambda k: sprachmodul.text(f"cli.palm_parts.{k}", sprache=s)   # noqa: E731
    ap = argparse.ArgumentParser(description=T("description"))
    ap.add_argument("fall", help=T("case"))
    ap.add_argument("--job", type=Path, required=True, help=T("job"))
    ap.add_argument("--palm-arbeit", type=Path, required=True, help=T("palm_work"))
    ap.add_argument("--palmrun", required=True, help=T("palmrun"))
    ap.add_argument("--optionen", required=True, help=T("options"))
    ap.add_argument("--fortsetzen", action="store_true", help=T("resume"))
    ap.add_argument("--sicherung-verwerfen", action="store_true", help=T("discard"))
    ap.add_argument("--minuten", type=float, help=T("minutes"))
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=s))
    a = ap.parse_args(argv)
    return rechnen(a.fall, a.job, a.palm_arbeit, a.palmrun, a.optionen, fortsetzen=a.fortsetzen,
                   minuten=a.minuten, sprache=a.sprache, verwerfen=a.sicherung_verwerfen)


if __name__ == "__main__":
    raise SystemExit(main())
