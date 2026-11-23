"""Vorschau eines laufenden PALM-Falls aus den Binärdateien der xy-Schnitte (ohne netCDF4).

PALM 25.10.1 schreibt xy-Schnitte während des Laufs nicht in NetCDF, solange
``data_output_2d_on_each_pe = .TRUE.`` gilt (Vorgabe, modules.f90 Z. 786): jeder Prozess hängt seine
Teilfelder an ``PLOT2D_XY_<id>`` im temporären Laufordner an; erst nach dem Lauf fügt
combine_plot_fields sie zu ``<fall>_xy.nc`` und ``<fall>_av_xy.nc`` zusammen. Format, nachgelesen in
check_open.f90 (Z. 303–315) und data_output_2d.f90 (Z. 1472–1582), Fortran ``unformatted sequential``
(je Datensatz 4-Byte-Länge davor und dahinter):

  nur Prozess 0, einmal:   0, nx, 0, ny                              (4 × int32)
  je Größe und Schnitt:
    nur Prozess 0:         Zeit (float64, s seit LES-Beginn), Zähler, av (int32; 1 = Mittelwert)
    jeder Prozess:         nxl, nxr, nys, nyn, nys, nyn              (6 × int32)
                           Teilfeld local_2d(nxl:nxr, nys:nyn)        (float64, Fortran-Reihenfolge)

Die Größe steht nicht in der Datei. Sie folgt aus der Reihenfolge: PALM läuft durch die Einträge von
``data_output`` mit Endung ``_xy`` in Namelist-Reihenfolge, getrennt nach Momentan- und Mittelwerten
(Liste do2d(av,:)), und je Eintrag durch alle ``section_xy``; Größen mit ``*`` sind zweidimensional
und haben genau einen Datensatz. Füllwert in Gebäuden und unter Gelände: output_fill_value = −999999
(modules.f90 Z. 541).

Gelesen werden nur vollständige Ausgabezeiten (alle Datensätze in allen Prozessdateien). Ergebnis in
PALM-Orientierung (Zeile 0 = Süden), wie die NetCDF-Ausgabe.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

import numpy as np

from klimacheck_core.meldungen import Meldung


class VorschauDateiFehlt(Meldung, FileNotFoundError):
    """Der Lauf hat noch keine lesbare Vorschau-Ausgabe."""


def vorschaufehler(pfad, diagnose):
    return Meldung("msg.results.preview_unavailable", "Die Laufvorschau kann nicht gelesen werden",
                  nur_protokoll={"path": str(pfad), "diagnostic_detail": diagnose})

FUELLWERT = -999999.0


def xy_liste(p3d: str) -> tuple[list[str], list[str], list[int]]:
    """Momentan- und Mittelwertgrößen (PALM-Namen mit _xy) und section_xy aus dem Namelist-Text."""
    def werte(name):
        m = re.search(rf"^\s*{name}\s*=(.*?)(?=^\s*\w+\s*=|^\s*/)", p3d, re.M | re.S)
        return re.findall(r"'([^']*)'|(-?\d+)", m.group(1)) if m else []
    ausgabe = [a for a, _ in werte("data_output") if a]
    schnitte = [int(z) for _, z in werte("section_xy") if z]
    inst = [a for a in ausgabe if a.endswith("_xy")]
    av = [a[:-3] for a in ausgabe if a.endswith("_xy_av")]
    return inst, av, schnitte


def _datensaetze(daten: bytes):
    """(Anfang, Länge) jedes vollständigen Datensatzes."""
    p, aus = 0, []
    while p + 4 <= len(daten):
        n = struct.unpack_from("<i", daten, p)[0]
        if n < 0 or p + 8 + n > len(daten) or struct.unpack_from("<i", daten, p + 4 + n)[0] != n:
            break
        aus.append((p + 4, n))
        p += 8 + n
    return aus


def lesen(tmp: Path, p3d: str) -> dict:
    """Alle vollständigen Ausgabezeiten: {"nx", "ny", "zeiten": {0: [...], 1: [...]}, "felder": Funktion}.

    felder(av, zeitindex) -> {(name, schnitt): Feld [y, x]}; schnitt None bei zweidimensionalen Größen.
    """
    dateien = sorted(Path(tmp).glob("PLOT2D_XY_[0-9]*"))
    if not dateien:
        raise VorschauDateiFehlt("msg.results.preview_unavailable", "Keine PLOT2D_XY-Dateien für die Vorschau",
                                nur_protokoll={"path": str(tmp), "diagnostic_detail": "No PLOT2D_XY files"})
    inst, av, schnitte = xy_liste(p3d)
    blocks = {0: [(n, None) if "*" in n else (n, s) for n in inst for s in ([None] if "*" in n else schnitte)],
              1: [(n, None) if "*" in n else (n, s) for n in av for s in ([None] if "*" in n else schnitte)]}
    roh = [d.read_bytes() for d in dateien]
    rec = [_datensaetze(b) for b in roh]
    kopf = struct.unpack_from("<4i", roh[0], rec[0][0][0])
    nx, ny = kopf[1] + 1, kopf[3] + 1
    # Prozess 0: Zeitdatensatz + Grenzen + Feld je Block; alle anderen: Grenzen + Feld
    zeiten0 = [struct.unpack_from("<dii", roh[0], a) for a, n in rec[0][1::3] if n == 16]
    n_bloecke = min(len(zeiten0), min((len(r) - 1) // 3 for r in rec[:1]), *(len(r) // 2 for r in rec[1:]))
    gruppen = []                                          # (av, zeit, erster Block)
    k = 0
    while k < n_bloecke:
        t, _, a = zeiten0[k]
        laenge = len(blocks[a])
        if laenge == 0 or k + laenge > n_bloecke:
            break
        if any(zeiten0[j][2] != a for j in range(k, k + laenge)):
            raise vorschaufehler(tmp, "PLOT2D_XY record order does not match the namelist (data_output, section_xy)")
        gruppen.append((a, t, k))
        k += laenge

    def block(pe: int, nr: int) -> tuple[tuple[int, ...], np.ndarray]:
        r = rec[pe]
        g, f = (r[2 + 3 * nr], r[3 + 3 * nr]) if pe == 0 else (r[2 * nr], r[2 * nr + 1])
        nxl, nxr, nys, nyn = struct.unpack_from("<4i", roh[pe], g[0])
        a = np.frombuffer(roh[pe], dtype="<f8", count=f[1] // 8, offset=f[0])
        return (nxl, nxr, nys, nyn), a.reshape((nxr - nxl + 1, nyn - nys + 1), order="F")

    def felder(a: int, index: int) -> dict:
        auswahl = [g for g in gruppen if g[0] == a]
        _, _, erster = auswahl[index]
        aus = {}
        for j, schluessel in enumerate(blocks[a]):
            voll = np.full((ny, nx), np.nan)
            for pe in range(len(roh)):
                (nxl, nxr, nys, nyn), teil = block(pe, erster + j)
                voll[nys:nyn + 1, nxl:nxr + 1] = teil.T
            voll[voll <= FUELLWERT + 1.0] = np.nan
            aus[schluessel] = voll
        return aus

    return {"nx": nx, "ny": ny, "schnitte": schnitte,
            "zeiten": {a: [t for g, t, _ in gruppen if g == a] for a in (0, 1)}, "felder": felder}
