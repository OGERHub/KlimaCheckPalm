"""Grobe Laufzeitschätzung für PALM-Läufe. Die hier aufgeführten Wandzeitmessungen beziehen sich auf acht Kerne.

Gemessen je Puffer-Faktor, Wandzeit-Minuten je LES-Minute:
- Puffer 2: kb_d_r180_ist_les (136 x 192 x 56 Punkte, Legacy-Hof), 459 LES-Minuten in rund 741 min
  Wandzeit (12.–13.11.2026) = 1,6.
- Puffer 5: kc_legacyho_ist_les_5 (328 x 176 Zellen) = 2,1 (docs/palm/burntest.md).
Andere Puffer: 2,1. FEST_MIN deckt Treiberbau, PALM-meteo, Vorlauf und Ausgabe ab.
Kurze LES-Fenster (10 min) liegen wegen des LES-Anlaufs deutlich höher (Stufe A: 3,5).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

FEST_MIN = 8.0
WAND_JE_LES_MIN = 2.1
WAND_JE_LES_MIN_PUFFER = {2.0: 1.6, 5.0: 2.1}


def rate(puffer, tabelle: dict | None = None) -> float:
    """Wandzeit je LES-Minute; tabelle (z. B. gemessene Mediane) geht der Vorgabe vor."""
    tab = {**WAND_JE_LES_MIN_PUFFER, **(tabelle or {})}
    try:
        return tab.get(float(puffer), WAND_JE_LES_MIN)
    except (TypeError, ValueError):
        return WAND_JE_LES_MIN


def schaetzung_min(les_minuten: float, puffer=2.0, tabelle: dict | None = None) -> float:
    return FEST_MIN + rate(puffer, tabelle) * max(0.0, les_minuten)


# --- Kernzahl (Regel 14.11.2026, Projektleiter: konservativ, unabhängig vom Rechner) --------------
# Zahl der physischen Leistungskerne: bei Hybrid-Prozessoren (Intel P/E, Linux /sys/devices/cpu_core)
# nur die P-Kerne, sonst alle physischen Kerne; Hyperthreads zählen nicht. Abgerundet auf eine
# Zweierpotenz, weil die Gitterpunkte je Richtung Vielfache von 8 sind (core.domain) und PALM das Gebiet
# in npex × npey Teile zerlegt; höchstens KC_KERNE. Ohne Erkennung 8 (hal2: 8 P-Kerne, i9-14900HX).
# PALM rechnet im Gleichschritt, der langsamste Prozess bestimmt das Tempo; auf E-Kernen brachen Läufe am
# 11.11.2026 ab (docs/palm/stand-und-naechste-schritte.md). Mehr als die P-Kerne nur nach Messung.
# Messung 14.11.2026 (validation/palm/kerne_test.sh, Steinmühle, Puffer 5, 216 x 320 x 80 Punkte, 5 LES-Minuten
# ab 12 Uhr, 876 Schritte): 8 Prozesse 2,59 min Wandzeit je LES-Minute, 16 Prozesse 2,66; 16 bringen nichts.
KERNE_VORGABE = 8


def _liste(text: str) -> list[int]:
    aus = []
    for teil in text.strip().split(","):
        if "-" in teil:
            a, b = teil.split("-")
            aus += range(int(a), int(b) + 1)
        elif teil:
            aus.append(int(teil))
    return aus


def leistungskerne(sysfs: Path = Path("/sys/devices")) -> int | None:
    """Physische Leistungskerne laut Linux-sysfs, None wenn nicht feststellbar."""
    try:
        hybrid = sysfs / "cpu_core" / "cpus"
        cpus = _liste((hybrid if hybrid.exists() else sysfs / "system" / "cpu" / "online").read_text())
        kerne = set()
        for c in cpus:
            topo = sysfs / "system" / "cpu" / f"cpu{c}" / "topology"
            kerne.add(((topo / "physical_package_id").read_text().strip(), (topo / "core_id").read_text().strip()))
        return len(kerne) or None
    except (OSError, ValueError):
        return None


def kerne(obergrenze: int | None = None, sysfs: Path = Path("/sys/devices")) -> int:
    n = leistungskerne(sysfs) or KERNE_VORGABE
    if obergrenze is None and os.environ.get("KC_KERNE", "").isdigit():
        obergrenze = int(os.environ["KC_KERNE"])
    if obergrenze:
        n = min(n, obergrenze)
    p = 1
    while p * 2 <= n:
        p *= 2
    return p


# --- PALM-Übersetzung (ADR 0006, 07.12.2026) ----------------------------------------------------------------------
# KlimaCheck 0.2 rechnet mit der Konfiguration gfortran_parallel (install/02b_palm_parallel.sh): Die PALM-Flächenausgabe
# legt ihre Datei immer mit NF90_NETCDF4 + NF90_MPIIO an (surface_data_output_mod.f90 Z. 1297–1300), das verlangt
# paralleles NetCDF. 0.1 bleibt seriell (gfortran_default). Einzige Stelle für Webserver, Installer und Testskripte.
PALM_KONFIG = "gfortran_parallel"


def palmrun_optionen(n: int | None = None) -> str:
    """Vorgabe für KC_PALMRUN_OPTIONEN; -a setzt palmteile bei LES je Teil selbst."""
    return f'-c {PALM_KONFIG} -a "d3#" -X {n or kerne()} -v -z'


# PALM ohne Netzwerkverbindung starten (creu 27.12.2026). Open MPI 4.1 sucht bei jedem Start von mpirun eine
# Netzwerkschnittstelle für die Kommunikation außerhalb der Rechnung (out-of-band) und lässt die interne Schnittstelle
# lo von sich aus nicht gelten; ohne Netz bricht der Start ab („No network interfaces were found for out-of-band
# communications“, LES kc_palm_liebig_ist_ist_v0_2_0_4, Teil 14, 26.12.2026). Eine LES startet PALM je Teil neu. Mit
# dieser Einstellung startet mpirun bei getrenntem Netz (geprüft von creu am 27.12.2026, Open MPI 4.1.6). Ein schon
# gesetzter Wert gilt weiter. Einzige Stelle für Laufskript und Shellskripte.
MPI_OHNE_NETZ = ("OMPI_MCA_oob_tcp_if_include", "lo")

# Open MPI 5 ohne Netz (creu 27.12.2026, nachgestellt mit Open MPI 5.0.7, Debian 13): Die MPI-Prozesse halten ihre
# PMIx-Verbindung zu prterun über die Netzwerkkarte, auch mit OMPI_MCA_oob_tcp_if_include=lo. Geht das Netz während
# des Laufs aus, hängt MPI_FINALIZE rund 940 s und bricht mit „exiting improperly“ ab (kc_palm_liebig_ist_ist_v0_2_0_5).
# Mit PMIX_MCA_ptl_tcp_if_include=lo endet derselbe Test sauber; Open MPI 4.1.6 läuft damit ebenfalls. Ein schon
# gesetzter Wert gilt weiter.
MPI_PMIX_OHNE_NETZ = ("PMIX_MCA_ptl_tcp_if_include", "lo")

# Zwei Läufe nebeneinander (creu 27.12.2026, nachgestellt mit Open MPI 5.0.7): Open MPI 5 heftet jeden Lauf an die
# ersten Kerne; zwei Läufe lägen sonst auf denselben Kernen. Ohne Bindung verteilt Linux die Prozesse. Open MPI 4.1.6
# läuft mit dieser und der PMIx-Einstellung ebenfalls. Ein schon gesetzter Wert gilt weiter.
MPI_OHNE_BINDUNG = ("PRTE_MCA_hwloc_default_binding_policy", "none")

# XML-Absturz beim MPI-Start (creu 27.12.2026). Open MPI 5.0.7 (Debian 13) lädt über hwloc die Bibliothek libxml2; sie
# teilt beim Einrichten durch null (open-mpi/ompi #13291). PALM ist mit -ffpe-trap=invalid,zero,overflow übersetzt
# (install/konfiguration.py, PALM_COMPILEROPTIONEN), dadurch bricht jeder Prozess schon in MPI_INIT mit SIGFPE ab
# (Rauchtest kc_klimacheck_testhof_rauchtest_20261227101630_156534). Mit HWLOC_LIBXML=0 nimmt hwloc seinen eigenen
# XML-Leser; geprüft von creu am 27.12.2026 unter Debian 13 (Rauchtest …_20261227102348_162903 durchgelaufen). Ein schon
# gesetzter Wert gilt weiter. Kein Fehler in PALM (docs/palm/palm-source-corrections.md, Known platform issues).
MPI_HWLOC_XML = ("HWLOC_LIBXML", "0")


# Kernzahl nach Gebietsgröße (creu 28.12.2026): Bei zu kleinen Teilgebieten geht in PALM 25.10.1 ein Prozess beim
# Schreiben der Sichtfaktoren leer aus (restart_data_mpi_io_mod.f90, rd_mpi_io_surface_filetypes: Größe 0 an
# MPI_Type_create_subarray, MPI_ERR_ARG; kc_klimacheck_testhof_ist_v0_2_0_3 und _5, 129 x 129 Punkte, 16 Prozesse).
# Startwert aus einer Nachrechnung der Aufteilung, nicht aus der Literatur; Messung folgt.
PUNKTE_JE_PROZESS = 4000


def kerne_fuer_gebiet(nx: int, ny: int, hoechstens: int) -> int:
    """Größte Zweierpotenz n <= hoechstens mit nx*ny/n >= PUNKTE_JE_PROZESS, mindestens 1 (einzige Stelle der Regel)."""
    n = 1
    while 2 * n <= hoechstens and nx * ny / (2 * n) >= PUNKTE_JE_PROZESS:
        n *= 2
    return n


def mpi_ohne_netz() -> str:
    """Shellzeile für den MPI-Start: setzt :data:`MPI_OHNE_NETZ`, :data:`MPI_PMIX_OHNE_NETZ`, :data:`MPI_OHNE_BINDUNG`
    und :data:`MPI_HWLOC_XML`, jeweils nur, wenn der Wert noch nicht gesetzt ist."""
    return "export " + " ".join(f'{name}="${{{name}:-{wert}}}"' for name, wert in
                                (MPI_OHNE_NETZ, MPI_PMIX_OHNE_NETZ, MPI_OHNE_BINDUNG, MPI_HWLOC_XML))


# Eigener Startordner je Lauf (creu 28.12.2026). palmrun 25.10.1 schreibt beim Zusammenstellen der Eingabedateien die
# Liste „filelist“ ins aktuelle Verzeichnis und löscht sie danach (palmrun Z. 1128-1187). Vor dem Wechsel in den
# Arbeitsordner (Z. 1863) liest es dort außerdem .palm.config.<konfiguration> (palmrun Z. 302, palmbuild Z. 154) und,
# falls vorhanden, .palm.iofiles (Z. 571); sonst legt es dort nichts ab. Starten zwei Läufe gleichzeitig aus demselben
# Ordner, überschreiben oder löschen sie sich die Liste; PALM bricht dann ab („has wrong ending“ oder PAC0010, Messung
# 28.12.2026). Jeder Lauf startet palmrun deshalb aus <palm_arbeit>/start/<fall>, darin nur Verweise auf diese Dateien.
STARTORDNER = "start"


def _konfigname(palmrun_optionen: str) -> str:
    """-c der palmrun-Optionen; ohne -c nimmt palmrun die Konfiguration default (wie palm_quelltext.konfigname)."""
    import shlex
    teile = shlex.split(palmrun_optionen or "")
    return teile[teile.index("-c") + 1] if "-c" in teile[:-1] else "default"


def _verweisnamen(palmrun_optionen: str) -> tuple[str, str]:
    return f".palm.config.{_konfigname(palmrun_optionen)}", ".palm.iofiles"


def startordner(palm_arbeit, fall: str, palmrun_optionen: str) -> Path:
    """Startordner des Laufs anlegen und seine Verweise erneuern; wiederholter Aufruf unschädlich.

    Verweise auf .palm.config.<-c-Konfiguration> und, falls in palm_arbeit vorhanden, auf .palm.iofiles. Fehlt die
    Konfiguration, entsteht kein Verweis und palmrun meldet sie wie bisher als fehlend. Nur eigene Verweise werden
    ersetzt; eine echte Datei gleichen Namens bleibt stehen."""
    arbeit = Path(os.path.abspath(palm_arbeit))
    ordner = arbeit / STARTORDNER / fall
    ordner.mkdir(parents=True, exist_ok=True)
    for name in _verweisnamen(palmrun_optionen):
        ziel, verweis = arbeit / name, ordner / name
        if verweis.is_symlink():
            verweis.unlink()
        if ziel.is_file() and not verweis.exists():
            verweis.symlink_to(ziel)
    return ordner


def startordner_entfernen(palm_arbeit, fall: str) -> bool:
    """Startordner des Laufs löschen, nur wenn er außer Verweisen auf .palm.config.* und .palm.iofiles leer ist."""
    ordner = Path(os.path.abspath(palm_arbeit)) / STARTORDNER / fall
    if ordner.is_symlink() or not ordner.is_dir():
        return False
    inhalt = list(ordner.iterdir())
    if any(not (p.is_symlink() and (p.name.startswith(".palm.config.") or p.name == ".palm.iofiles")) for p in inhalt):
        return False
    for p in inhalt:
        p.unlink()
    ordner.rmdir()
    return True


if __name__ == "__main__":
    if sys.argv[1:2] == ["startordner"] and len(sys.argv) == 5:      # Shell: cd "$(python3 …/laufzeit.py startordner …)"
        print(startordner(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif sys.argv[1:2] == ["startordner-entfernen"] and len(sys.argv) == 4:
        startordner_entfernen(sys.argv[2], sys.argv[3])
    elif sys.argv[1:] == ["kerne"]:                    # Shell: install/lib.sh
        print(kerne())
    elif sys.argv[1:] == ["palm-konfig"]:            # Shell: Installer und Testskripte
        print(PALM_KONFIG)
    elif sys.argv[1:] == ["palmrun-optionen"]:
        print(palmrun_optionen())
    elif sys.argv[1:] == ["mpi-ohne-netz"]:          # Shell: eval "$(python3 …/laufzeit.py mpi-ohne-netz)"
        print(mpi_ohne_netz())
    else:
        sys.exit("Aufruf: python3 core/klimacheck_core/laufzeit.py kerne|palm-konfig|palmrun-optionen|mpi-ohne-netz|"
                 "startordner <palm_arbeit> <fall> <optionen>|startordner-entfernen <palm_arbeit> <fall>")
