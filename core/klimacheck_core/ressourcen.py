"""Zulassung nach physischen Kernen und real verfügbarem RAM, ohne Speicherabbrüche."""
from __future__ import annotations
import json
import math
import os
from dataclasses import dataclass, replace
from pathlib import Path

from .meldungen import Meldung

GIB = 1024**3
WAITING = "WAITING"


def wartemarker(datei, inhalt):
    # Lesende Web-Anfragen dürfen beim Wechsel des Grundes keine halbe JSON-Datei sehen.
    tmp = datei.with_suffix(".tmp")
    tmp.write_text(json.dumps(inhalt, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(datei)


def ressourcenfehler(detail, diagnose):
    return Meldung("msg.run.resource_state_invalid", detail, nur_protokoll={"diagnostic_detail": diagnose})

@dataclass(frozen=True)
class Grenzen:
    kerne: int | None = None
    ram_lauf: int = 16*GIB  # Deklarierter Ersatzbedarf, solange das Gitter fehlt.
    ram_reserve: int = 0

    @classmethod
    def umgebung(cls):
        cpu = os.environ.get("KC_RECHNER_KERNE")
        try:
            g = cls(int(cpu) if cpu else None, int(float(os.environ.get("KC_LAUF_RAM_GIB", "16"))*GIB),
                    int(float(os.environ.get("KC_RAM_RESERVE_GIB", "0"))*GIB))
        except (ValueError, OverflowError) as e:
            raise ressourcenfehler("Ungültige Ressourcengrenzen", f"Invalid resource configuration: {e}") from e
        if (g.kerne is not None and g.kerne < 1) or g.ram_lauf < 1 or g.ram_reserve < 0:
            raise ressourcenfehler("Ungültige Ressourcengrenzen", "Resource limits are out of range")
        return g

def physische_kerne(sysfs=Path("/sys/devices/system/cpu"), erlaubt=None):
    erlaubt = os.sched_getaffinity(0) if erlaubt is None else erlaubt
    gruppen = {}
    for cpu in sorted(erlaubt):
        t = sysfs/f"cpu{cpu}"/"topology"
        ident = ((t/"physical_package_id").read_text().strip(), (t/"core_id").read_text().strip())
        gruppen.setdefault(ident, []).append(cpu)
    return list(gruppen.values())

def prozesskennung(pid, proc=Path("/proc")):
    try:
        s = (proc/str(pid)/"stat").read_text().rsplit(")", 1)[1].split()
        return s[19] if s[0] != "Z" else None
    except (OSError, IndexError):
        return None

def _prozesse(proc):
    for p in proc.iterdir():
        if not p.name.isdigit():
            continue
        try:
            s = (p/"stat").read_text().rsplit(")", 1)[1].split()
            if s[0] != "Z":
                yield p, int(s[2]), int(s[3])                 # Prozessgruppe, Sitzung
        except FileNotFoundError:
            continue

def _pss(p):
    try:
        return next(int(z.split()[1])*1024 for z in (p/"smaps_rollup").read_text().splitlines() if z.startswith("Pss:"))
    except (OSError, StopIteration):
        return 0  # Nicht lesbar: gesamten offenen Bedarf reservieren, keine RSS-Doppelzählung.

def speicherbedarf(meta, kerne):
    """Planungsannahme, kein vollständiges PALM-Allokationsaudit und keine garantierte Obergrenze."""
    z = meta.get("zellen")
    if not isinstance(z, list) or len(z) != 3 or any(isinstance(n, bool) or not isinstance(n, (int, float))
            or not math.isfinite(n) or n <= 0 or int(n) != n for n in z):
        raise ressourcenfehler("Für die Speicherabschätzung fehlt ein gültiges dreidimensionales Gitter", "Memory estimate requires a valid three-dimensional grid")
    nx, ny, nz = (int(n) for n in z)
    volumen, flaeche = (nx+4)*(ny+4)*(nz+4), (nx+4)*(ny+4)
    treiber = (meta.get("puffer") or {}).get("treiber", {})
    gebaeude = int(treiber.get("gebaeude_zellen", nx*ny))
    gitter = meta.get("gitter") or {}
    hoehe, dz = float(gitter.get("h_max", nz)), float(gitter.get("dz", 1))
    if gebaeude < 0 or not math.isfinite(hoehe) or hoehe < 0 or not math.isfinite(dz) or dz <= 0:
        raise ressourcenfehler("Ungültige Oberflächenangaben für Speicherabschätzung", "Invalid surface data for memory estimate")
    oberflaechen = nx*ny+4*gebaeude*math.ceil(hoehe/dz)
    # Vorgaben ohne Messgrundlage: Zahl gleichzeitig gehaltener 64-Bit-Felder,
    # 512 Werte je geschätzter Oberfläche sowie 128 MiB Sockel je Prozess.
    bloecke = {"atmosphaere_und_arbeitsfelder": volumen*192*8,
               "horizontale_felder_und_schichten": flaeche*256*8,
               "strahlungs_und_oberflaechenfelder": oberflaechen*512*8,
               "prozesssockel": kerne*128*1024**2}
    roh = sum(bloecke.values())
    return {"bytes": (3*roh+1)//2, "bloecke_bytes": bloecke, "sicherheitsfaktor": 1.5,
            "grundlage": "Angenommene Feldzahlen; keine gemessene oder garantierte PALM-Speicherobergrenze"}

def momentaufnahme(eintraege, grenzen, proc=Path("/proc")):
    mem = {z.split(":")[0]: int(z.split()[1])*1024 for z in (proc/"meminfo").read_text().splitlines()
           if z.startswith(("MemTotal:", "MemAvailable:"))}
    nutzung = {e["id"]: 0 for e in eintraege}
    fremde_kerne = 0
    for p, gruppe, sitzung in _prozesse(proc):
        # Ein Lauf der Warteschlange hat eigene Sitzung (start_new_session); mpirun setzt die PALM-Ränge in
        # eigene Prozessgruppen, sie bleiben aber in der Sitzung. Sonst zählten sie als fremd und doppelt.
        e = next((e for e in eintraege if e.get("gruppe") in (gruppe, sitzung)), None)
        if e:
            nutzung[e["id"]] += _pss(p)
            continue
        try:
            name = (p/"comm").read_text().strip()
            if name == "palm":
                fremde_kerne += 1  # bisherige MPI-Konfiguration ohne OpenMP; Hilfsthreads nicht mitzählen
            elif name == "pmeteo":
                status = dict(z.split(":", 1) for z in (p/"status").read_text().splitlines() if ":" in z)
                fremde_kerne += max(1, int(status.get("Threads", "1")))
        except FileNotFoundError:
            continue
    return {"physische_kerne": len(physische_kerne()),
            "belegte_kerne": fremde_kerne+sum(e["kerne"] for e in eintraege),
            "ram_gesamt": mem["MemTotal"], "ram_verfuegbar": mem["MemAvailable"],
            "ram_offen_reserviert": sum(max(0, e["ram"]-nutzung[e["id"]]) for e in eintraege),
            "ram_reserve_laufend": max((e.get("reserve", 0) for e in eintraege), default=0)}

def zulassung(bild, grenzen, kerne):
    if isinstance(kerne, bool) or not isinstance(kerne, int) or kerne < 1:
        raise Meldung("msg.run.core_count_invalid", "Kernzahl muss eine positive ganze Zahl sein")
    budget = max(0, bild["physische_kerne"]-2)
    if grenzen.kerne is not None:
        budget = min(budget, grenzen.kerne)
    # Reale verfügbare Bytes; einmal gesetzte Reserve während einer laufenden Periode nicht abbauen.
    reserve = max(grenzen.ram_reserve, (bild["ram_verfuegbar"]+4)//5, bild.get("ram_reserve_laufend", 0))
    if kerne > budget:
        raise Meldung("msg.run.cores_exceed_budget", f"{kerne} Kerne angefordert, Rechnerbudget nur {budget}",
                      cores=kerne, budget=budget)
    if grenzen.ram_lauf+grenzen.ram_reserve > bild["ram_gesamt"]*4//5:
        raise Meldung("msg.run.ram_never_sufficient", "Geschätzter RAM-Bedarf passt grundsätzlich nicht neben die Mindestreserve")
    gruende = []
    if bild["belegte_kerne"]+kerne > budget:
        gruende.append(Meldung("msg.run.wait_cores", f"Kerne: {bild['belegte_kerne']} belegt, {kerne} benötigt, Budget {budget}",
                               cores_busy=bild["belegte_kerne"], cores=kerne, budget=budget))
    if grenzen.ram_lauf+reserve+bild["ram_offen_reserviert"] > bild["ram_verfuegbar"]:
        gruende.append(Meldung("msg.run.wait_ram", "RAM: real verfügbarer Speicher reicht neben geschätztem Bedarf und freizuhaltender Reserve nicht"))
    bereit = Meldung("msg.run.resources_available", "Kerne und RAM verfügbar")
    return {**bild, "startbar": not gruende, "hinweis": "; ".join(map(str, gruende)) or str(bereit),
            "reasons": [g.objekt() for g in gruende], "message": None if gruende else bereit.objekt(),
            "kerne_budget": budget, "ram_lauf": grenzen.ram_lauf, "ram_reserve": reserve}

def kernanforderung(optionen):
    import shlex
    try:
        teile = shlex.split(optionen)
    except ValueError as e:
        raise Meldung("msg.run.palmrun_process_count_invalid",
                      "palmrun-Optionen benötigen genau eine positive Prozesszahl -X") from e
    werte = [teile[i+1] if t == "-X" and i+1 < len(teile) else t[2:]
             for i, t in enumerate(teile) if t == "-X" or t.startswith("-X")]
    if len(werte) != 1 or not werte[0].isdigit() or int(werte[0]) < 1:
        raise Meldung("msg.run.palmrun_process_count_invalid", "palmrun-Optionen benötigen genau eine positive Prozesszahl -X")
    return int(werte[0])
