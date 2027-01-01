"""PALM-Quelltextkorrekturen je LES-Fall (DECISIONS, 24., 25. und 30.12.2026).

1. synthetic_turbulence_generator_mod.f90 (Grund stg_a33_sqrt_vectorized, 24.12.2026): PALM 25.10.1 bricht mit SIGFPE
   in calc_coeff_matrix, dritte Schleife (a33), ab. Die Wurzel steht dort im Zweig IF ( a33(k) > 10E-6_wp ). GCC 13.3
   vektorisiert die Schleife mit -O3 und rechnet die Wurzel vor der Abfrage (sqrtpd); bei negativem a33 löst
   -ffpe-trap=invalid aus, obwohl das Ergebnis verworfen würde. Korrektur: genau eine Zeile "!GCC$ NOVECTOR" direkt
   vor diese Schleife. Formeln bleiben gleich.
2. nesting_offl_mod.f90 (Grund nesting_offl_corner_ghost_points, 25.12.2026): nesting_offl_bc setzt u und v an allen
   Rändern, aber nicht an den Eckpunkten außerhalb des Gebiets; dort bleibt der Startwind stehen. Bei drehendem Wind
   entsteht in der Eckzelle eine künstliche Scherung (production_e nutzt u(k,j+1,i+1), v(k,j+1,i+1)), die SGS-TKE
   wächst und das Diffusionskriterium drückt den Zeitschritt des ganzen Gebiets. Korrektur: ein Block vor
   "!-- Finally, set second time level.", der die Eckpunkte aus dem benachbarten Randwert belegt.
3. synthetic_turbulence_generator_mod.f90, dieselbe Datei wie 1 (Grund stg_seed_separable_filter, 25.12.2026):
   stg_generate_seed_yz und stg_generate_seed_xz summieren je Randpunkt über ein Rechteck in Wirbelgröße
   (b_y(jj,k) · b_z(kk,k) · rand_it). Der Filter ist je Höhe trennbar: erst über z in ein Hilfsfeld seed_z, dann
   waagerecht summieren gibt dasselbe bis auf Rundung. Korrektur: die vier Seed-Schleifen (je Routine lokal und
   verteilt) umgestellt, je Routine eine Deklaration seed_z; genau vier Fundstellen, sonst Meldung. Vorlage des
   Projektleiters: docs/intern/palm-stg/patch_stg.py. Beide Korrekturen dieser Datei wirken zusammen.
4. synthetic_turbulence_generator_mod.f90 (Grund stg_west_boundary_v, PALM-Randfehler, creu 25.12.2026): stg_main setzt
   am linken Rand im Zweig nesting_offline/child_domain v(k,j,-1) = ( v(k,j,nxr+1) + dist_yz(k,j,2) ), also aus dem
   Ostrand des eigenen Teilgebiets. Korrektur: rechts v(k,j,-1). Die gleich aussehende Zuweisung am rechten Rand
   (v(k,j,nxr+1) auf beiden Seiten) ist richtig und bleibt. Genau eine Fundstelle in stg_main, sonst Meldung.
5. nesting_offl_mod.f90 (Grund nesting_offl_south_q_p, PALM-Randfehler, creu 25.12.2026): nesting_offl_bc, bc_dirichlet_s,
   q_p(:,nys+1,:) = q(:,nys-1,:) setzt das zweite Zeitniveau der Feuchte in der ersten Zeile im Gebiet statt im
   Geisterpunkt. Korrektur: q_p(:,nys-1,:). Genau eine Fundstelle in nesting_offl_bc, sonst Meldung.
   4 und 5 sind von den PALM-Entwicklern nicht bestätigt (DECISIONS).
6. diagnostic_output_quantities_mod.f90: calc_2m_mixing_ratio teilt für die lineare Interpolation von qv_2m
   durch den Abstand der beiden Stützstellen. Der Zweig für das Ähnlichkeitsprofil bleibt unverändert.

Die Quellen kommen aus dem MAKE_DEPOSITORY der palmrun-Konfiguration (-c) im PALM-Arbeitsordner (KC_PALM_ARBEIT) und
werden nur gelesen. Die Ergebnisse liegen in <job>/USER_CODE/; palmrun übersetzt sie über %user_source_path mit.
Der Nachweis steht in fall.json unter palm_quelltext, je Korrektur ein Eintrag (Datei, Grund, SHA-256 der Quelle und der
korrigierten Datei).

Aufruf von Hand (Kommandozeile, nach einem Fallbau ohne bekannte Konfiguration):
  (in web/) PYTHONPATH=../core python -m klimacheck_core.palm_quelltext <job> --palm-arbeit <KC_PALM_ARBEIT> \
      --optionen "<KC_PALMRUN_OPTIONEN>"
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import tempfile
from pathlib import Path

from .meldungen import Meldung

ORDNER = "USER_CODE"

# 1. Turbulenzgenerator
DATEI = "synthetic_turbulence_generator_mod.f90"
ZEILE = "!GCC$ NOVECTOR"
GRUND = "stg_a33_sqrt_vectorized"     # Grund, Text im Sprachkatalog report.sheet.model_adjustment.reason.*
SCHLEIFE = re.compile(r"^(\s*)DO\s+k\s*=\s*nzb\s*\+\s*1\s*,\s*nzt\s*\+\s*1\s*$", re.IGNORECASE)
ZUWEISUNG = re.compile(r"^\s*a33\(k\)\s*=\s*r33\(k\)\s*-\s*a31\(k\)\*\*2\s*-\s*a32\(k\)\*\*2\s*$", re.IGNORECASE)
MARKE = re.compile(r"^\s*!GCC\$\s*NOVECTOR\s*$", re.IGNORECASE)

# 3. Trennbarer Filter der Seeds (Vorlage docs/intern/palm-stg/patch_stg.py, creu 25.12.2026)
GRUND_SEED = "stg_seed_separable_filter"
MARKE_SEED = "!--    KlimaCheck: the filter is separable. Sum along z first, then along the horizontal direction."
SEED_SCHLEIFE = re.compile(r"""       DO  (?P<i>[ij]) = (?P<a>n[xy][sl]), (?P<e>n[xy][nr])
          DO  k = (?P<k0>\w+), (?P<k1>[\w+]+)
             DO  (?P<ii>ii|jj) = -(?P<n>n_[xy])\(k\), n_[xy]\(k\)
                DO  kk = -n_z\(k\), n_z\(k\)
                   (?P<f>f_n(?:_l)?)\(k,(?P=i)\) = (?P=f)\(k,(?P=i)\) \+ (?P<b>b_[xy])\((?P=ii),k\) \* b_z\(kk,k\) \* rand_it\(k\+kk,(?P=i)\+(?P=ii)\)
                ENDDO
             ENDDO
          ENDDO
       ENDDO
""")
SEED_NEU = """!
{marke}
       DO  k = {k0}, {k1}
          DO  {ii} = {a} - {n}(k), {e} + {n}(k)
             seed_z({ii}) = 0.0_wp
             DO  kk = -n_z(k), n_z(k)
                seed_z({ii}) = seed_z({ii}) + b_z(kk,k) * rand_it(k+kk,{ii})
             ENDDO
          ENDDO
          DO  {i} = {a}, {e}
             DO  {ii} = -{n}(k), {n}(k)
                {f}(k,{i}) = {f}(k,{i}) + {b}({ii},k) * seed_z({i}+{ii})
             ENDDO
          ENDDO
       ENDDO
"""
SEED_DEKLARATION = "    REAL(wp), DIMENSION(:,:), ALLOCATABLE ::  rand_it "
SEED_ROUTINE = re.compile(r"^\s*SUBROUTINE\s+stg_generate_seed_(yz|xz)\s*\(", re.IGNORECASE | re.MULTILINE)
# je Routine: Richtung der Schleife (j bzw. i), Filter b_y bzw. b_x, Deklaration von seed_z
SEED_ROUTINEN = {
    "yz": ("j", "b_y", "    REAL(wp), DIMENSION(-mergp_y+nys:nyn+mergp_y) ::  seed_z  !< random numbers filtered along z\n"),
    "xz": ("i", "b_x", "    REAL(wp), DIMENSION(-mergp_x+nxl:nxr+mergp_x) ::  seed_z  !< random numbers filtered along z\n"),
}
SEED_STELLEN = 4

# 2. Eckpunkte beim Offline-Nesting (Block wie in USER_CODE von kc_palm_liebig_ist_ist_v0_2_0_1, creu 25.12.2026)
DATEI_ECKEN = "nesting_offl_mod.f90"
GRUND_ECKEN = "nesting_offl_corner_ghost_points"
ANKER_ECKEN = re.compile(r"^\s*!-- Finally, set second time level\.")
MARKE_ECKEN = "!-- KlimaCheck: update the corner ghost points"
SUB_ANFANG = re.compile(r"^\s*SUBROUTINE\s+nesting_offl_bc\s*$", re.IGNORECASE)
SUB_ENDE = re.compile(r"^\s*END\s+SUBROUTINE\s+nesting_offl_bc\s*$", re.IGNORECASE)
BLOCK_ECKEN = (
    "!-- KlimaCheck: update the corner ghost points of u and v, which otherwise keep their initial values.",
    "    IF ( bc_dirichlet_s  .AND.  bc_dirichlet_l )  THEN",
    "       u(:,nys-1,nxl)   = u(:,nys-1,nxlu)",
    "       u(:,nys-1,nxl-1) = u(:,nys-1,nxlu)",
    "       v(:,nys,nxl-1)   = v(:,nysv,nxl-1)",
    "       v(:,nys-1,nxl-1) = v(:,nysv,nxl-1)",
    "    ENDIF",
    "    IF ( bc_dirichlet_s  .AND.  bc_dirichlet_r )  THEN",
    "       u(:,nys-1,nxr+1) = u(:,nys-1,nxr)",
    "       v(:,nys,nxr+1)   = v(:,nysv,nxr+1)",
    "       v(:,nys-1,nxr+1) = v(:,nysv,nxr+1)",
    "    ENDIF",
    "    IF ( bc_dirichlet_n  .AND.  bc_dirichlet_l )  THEN",
    "       u(:,nyn+1,nxl)   = u(:,nyn+1,nxlu)",
    "       u(:,nyn+1,nxl-1) = u(:,nyn+1,nxlu)",
    "       v(:,nyn+1,nxl-1) = v(:,nyn+1,nxl)",
    "    ENDIF",
    "    IF ( bc_dirichlet_n  .AND.  bc_dirichlet_r )  THEN",
    "       u(:,nyn+1,nxr+1) = u(:,nyn+1,nxr)",
    "       v(:,nyn+1,nxr+1) = v(:,nyn+1,nxr)",
    "    ENDIF",
    "!",
)


def sha256(daten: bytes) -> str:
    return hashlib.sha256(daten).hexdigest()


def _nicht_eindeutig(datei: str, anzahl: int) -> Meldung:
    return Meldung("msg.palm_source.location_not_unique",
                   f"PALM-Quelltextkorrektur: die Fundstelle steht {anzahl}-mal in {datei}, erwartet genau einmal",
                   file=datei, count=anzahl)


def korrigieren(text: str, datei: str = DATEI) -> tuple[str, bool]:
    """Turbulenzgenerator: (korrigierter Text, schon korrigiert). Genau eine Fundstelle, sonst Meldung."""
    zeilen = text.splitlines(keepends=True)
    stellen = [i for i in range(len(zeilen) - 1)
               if SCHLEIFE.match(zeilen[i].rstrip("\r\n")) and ZUWEISUNG.match(zeilen[i + 1].rstrip("\r\n"))]
    if len(stellen) != 1:
        raise _nicht_eindeutig(datei, len(stellen))
    i = stellen[0]
    if i > 0 and MARKE.match(zeilen[i - 1].rstrip("\r\n")):
        return text, True
    einzug = SCHLEIFE.match(zeilen[i].rstrip("\r\n")).group(1)
    ende = "\r\n" if zeilen[i].endswith("\r\n") else "\n"
    return "".join(zeilen[:i] + [f"{einzug}{ZEILE}{ende}"] + zeilen[i:]), False


def _anzahl_falsch(datei: str, anzahl: int, erwartet: int) -> Meldung:
    return Meldung("msg.palm_source.location_count",
                   f"PALM-Quelltextkorrektur: die Fundstelle steht {anzahl}-mal in {datei}, erwartet genau {erwartet}-mal",
                   file=datei, count=anzahl, expected=erwartet)


def _routine(text: str, pos: int) -> str | None:
    """Seed-Routine (yz oder xz), in der die Stelle pos liegt: die letzte Routinenkopfzeile davor."""
    vorher = [m.group(1).lower() for m in SEED_ROUTINE.finditer(text, 0, pos)]
    return vorher[-1] if vorher else None


def korrigieren_seed(text: str, datei: str = DATEI) -> tuple[str, bool]:
    """Turbulenzgenerator, Seeds: die vier Seed-Schleifen mit trennbarem Filter (erst über z, dann waagerecht) und je
    Seed-Routine eine Deklaration seed_z. Genau vier Fundstellen, je Routine zwei mit passender Richtung, und genau zwei
    Deklarationen von rand_it, je Routine eine; sonst Meldung. Schon korrigiert: genau vier Marken, keine alte Schleife."""
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    alt = list(SEED_SCHLEIFE.finditer(t))
    marken = t.count(MARKE_SEED)
    if marken:
        if marken != SEED_STELLEN or alt:
            raise _anzahl_falsch(datei, marken + len(alt), SEED_STELLEN)
        return text, True
    if len(alt) != SEED_STELLEN:
        raise _anzahl_falsch(datei, len(alt), SEED_STELLEN)
    je = {"yz": 0, "xz": 0}
    for m in alt:
        r = _routine(t, m.start())
        if r is None or m.group("i") != SEED_ROUTINEN[r][0] or m.group("b") != SEED_ROUTINEN[r][1]:
            raise _anzahl_falsch(datei, 0, SEED_STELLEN)
        je[r] += 1
    deklarationen = [m.start() for m in re.finditer(re.escape(SEED_DEKLARATION), t)]
    if je != {"yz": 2, "xz": 2} or len(deklarationen) != 2 or \
            sorted(_routine(t, d) or "" for d in deklarationen) != ["xz", "yz"]:
        raise _anzahl_falsch(datei, len(deklarationen), 2)
    # von hinten einfügen, damit die Stellen davor gültig bleiben
    teile = [(m.start(), m.end(), SEED_NEU.format(marke=MARKE_SEED, **m.groupdict())) for m in alt]
    teile += [(d, d, SEED_ROUTINEN[_routine(t, d)][2]) for d in deklarationen]
    for a, e, neu in sorted(teile, reverse=True):
        t = t[:a] + neu + t[e:]
    return t.replace("\n", nl), False


def korrigieren_ecken(text: str, datei: str = DATEI_ECKEN) -> tuple[str, bool]:
    """Offline-Nesting: Eckblock vor "!-- Finally, set second time level." in nesting_offl_bc. Die Einfügestelle muss
    in der ganzen Datei genau einmal stehen, und zwar in nesting_offl_bc; sonst Meldung."""
    zeilen = text.splitlines(keepends=True)
    roh = [z.rstrip("\r\n") for z in zeilen]
    marken = [i for i, z in enumerate(roh) if z.strip().startswith(MARKE_ECKEN)]
    anker = [i for i, z in enumerate(roh) if ANKER_ECKEN.match(z)]
    anfang = [i for i, z in enumerate(roh) if SUB_ANFANG.match(z)]
    ende = [i for i, z in enumerate(roh) if SUB_ENDE.match(z)]
    if len(anker) != 1 or len(anfang) != 1 or len(ende) != 1 or not anfang[0] < anker[0] < ende[0]:
        raise _nicht_eindeutig(datei, len(anker) if len(anker) != 1 else 0)
    if marken:
        if len(marken) != 1 or not anfang[0] < marken[0] < anker[0]:
            raise _nicht_eindeutig(datei, len(marken))
        return text, True
    zeilenende = "\r\n" if zeilen[anker[0]].endswith("\r\n") else "\n"
    block = [z + zeilenende for z in BLOCK_ECKEN]
    return "".join(zeilen[:anker[0]] + block + zeilen[anker[0]:]), False


# Westrand v (Grund stg_west_boundary_v, externe Prüfung, creu 25.12.2026): stg_main, linker Rand im Zweig
# nesting_offline/child_domain, setzt v(k,j,-1) aus v(k,j,nxr+1), dem Ostrand des eigenen Teilgebiets, statt aus
# v(k,j,-1). Korrektur: nur diese Zuweisung; die gleich aussehende Zeile am rechten Rand ist richtig.
GRUND_WEST_V = "stg_west_boundary_v"
WEST_V_ALT = re.compile(r"^(\s*v\(k,j,-1\)\s*=\s*\(\s*v\(k,j,)nxr\+1(\)\s*\+\s*dist_yz\(k,j,2\)\s*\).*)$",
                        re.IGNORECASE)
WEST_V_NEU = re.compile(r"^\s*v\(k,j,-1\)\s*=\s*\(\s*v\(k,j,-1\)\s*\+\s*dist_yz\(k,j,2\)\s*\)", re.IGNORECASE)
STG_MAIN_ANFANG = re.compile(r"^\s*SUBROUTINE\s+stg_main\s*$", re.IGNORECASE)
STG_MAIN_ENDE = re.compile(r"^\s*END\s+SUBROUTINE\s+stg_main\s*$", re.IGNORECASE)
# Südrand q_p (Grund nesting_offl_south_q_p, externe Prüfung, creu 25.12.2026): nesting_offl_bc, bc_dirichlet_s, setzt
# das zweite Zeitniveau der Feuchte in der ersten Zeile im Gebiet (nys+1) statt im Geisterpunkt (nys-1).
GRUND_SUED_Q = "nesting_offl_south_q_p"
SUED_Q_ALT = re.compile(r"^(\s*IF\s*\(\s*humidity\s*\)\s*q_p\(:,nys)\+1(,:\)\s*=\s*q\(:,nys-1,:\)\s*)$",
                        re.IGNORECASE)
SUED_Q_NEU = re.compile(r"^\s*IF\s*\(\s*humidity\s*\)\s*q_p\(:,nys-1,:\)\s*=\s*q\(:,nys-1,:\)\s*$", re.IGNORECASE)

# 6. Lineare Interpolation der 2-m-Feuchtdiagnose in PALM 25.10.1
DATEI_DIAGNOSEN = "diagnostic_output_quantities_mod.f90"
GRUND_QV_2M = "diagnostic_2m_mixing_ratio_spacing"
QV_2M_ANFANG = re.compile(r"^\s*SUBROUTINE\s+calc_2m_mixing_ratio\s*$", re.IGNORECASE)
QV_2M_ENDE = re.compile(r"^\s*END\s+SUBROUTINE\s+calc_2m_mixing_ratio\s*$", re.IGNORECASE)
QV_2M_ZEILE = r"^(\s*qv_2m\(j,i\)\s*=\s*qv_m\s*\+\s*\( qv - qv_m \) \* \( zw\(k-1\) \+ 2\.0_wp - zu\(kk-1\) \)\s*)"
QV_2M_ALT = re.compile(QV_2M_ZEILE + r"\*(\s*&\s*)$", re.IGNORECASE)
QV_2M_NEU = re.compile(QV_2M_ZEILE + r"/\s*&\s*$", re.IGNORECASE)
QV_2M_ABSTAND = re.compile(r"^\s*\( zu\(kk\)\s*-\s*zu\(kk-1\) \)\s*$", re.IGNORECASE)


def _zeile_ersetzen(text: str, datei: str, alt: re.Pattern, neu: re.Pattern, ersatz: str,
                    anfang: re.Pattern, ende: re.Pattern, folgezeile: re.Pattern | None = None) -> tuple[str, bool]:
    """Eine Zeile innerhalb einer Routine (anfang … ende) ersetzen: (Text, schon korrigiert). Die alte Zeile muss in
    der ganzen Datei genau einmal und in der Routine stehen; schon korrigiert: keine alte, genau eine neue Zeile in
    der Routine. Sonst Meldung."""
    zeilen = text.splitlines(keepends=True)
    roh = [z.rstrip("\r\n") for z in zeilen]
    a = [i for i, z in enumerate(roh) if anfang.match(z)]
    e = [i for i, z in enumerate(roh) if ende.match(z)]
    if len(a) != 1 or len(e) != 1 or not a[0] < e[0]:
        raise _nicht_eindeutig(datei, 0)
    def drin(i):
        return (a[0] < i < e[0] and
                (folgezeile is None or (i + 1 < e[0] and folgezeile.match(roh[i + 1]) is not None)))

    stellen_alt = [i for i, z in enumerate(roh) if alt.match(z)]
    stellen_neu = [i for i, z in enumerate(roh) if neu.match(z)]
    if not stellen_alt:
        if len(stellen_neu) == 1 and drin(stellen_neu[0]):
            return text, True
        raise _nicht_eindeutig(datei, len(stellen_neu))
    if len(stellen_alt) != 1 or not drin(stellen_alt[0]) or stellen_neu:
        raise _nicht_eindeutig(datei, len(stellen_alt) + len(stellen_neu))
    i = stellen_alt[0]
    zeilen[i] = alt.sub(ersatz, roh[i]) + zeilen[i][len(roh[i]):]
    return "".join(zeilen), False


def korrigieren_west_v(text: str, datei: str = DATEI) -> tuple[str, bool]:
    """Turbulenzgenerator, Westrand v: v(k,j,-1) = ( v(k,j,nxr+1) + … ) wird v(k,j,-1) = ( v(k,j,-1) + … ), genau einmal
    in stg_main; sonst Meldung."""
    return _zeile_ersetzen(text, datei, WEST_V_ALT, WEST_V_NEU, r"\g<1>-1\g<2>", STG_MAIN_ANFANG, STG_MAIN_ENDE)


def korrigieren_sued_q(text: str, datei: str = DATEI_ECKEN) -> tuple[str, bool]:
    """Offline-Nesting, Südrand: q_p(:,nys+1,:) = q(:,nys-1,:) wird q_p(:,nys-1,:) = q(:,nys-1,:), genau einmal in
    nesting_offl_bc; sonst Meldung."""
    return _zeile_ersetzen(text, datei, SUED_Q_ALT, SUED_Q_NEU, r"\g<1>-1\g<2>", SUB_ANFANG, SUB_ENDE)


def korrigieren_qv_2m(text: str, datei: str = DATEI_DIAGNOSEN) -> tuple[str, bool]:
    """Im linearen Zweig der 2-m-Feuchtdiagnose den Höhenunterschied normieren."""
    return _zeile_ersetzen(text, datei, QV_2M_ALT, QV_2M_NEU, r"\g<1>/\g<2>",
                           QV_2M_ANFANG, QV_2M_ENDE, QV_2M_ABSTAND)


KORREKTUREN = (
    {"datei": DATEI, "grund": GRUND, "korrigieren": korrigieren},
    {"datei": DATEI, "grund": GRUND_SEED, "korrigieren": korrigieren_seed},
    {"datei": DATEI, "grund": GRUND_WEST_V, "korrigieren": korrigieren_west_v},
    {"datei": DATEI_ECKEN, "grund": GRUND_ECKEN, "korrigieren": korrigieren_ecken},
    {"datei": DATEI_ECKEN, "grund": GRUND_SUED_Q, "korrigieren": korrigieren_sued_q},
    {"datei": DATEI_DIAGNOSEN, "grund": GRUND_QV_2M, "korrigieren": korrigieren_qv_2m},
)
DATEIEN = tuple(dict.fromkeys(k["datei"] for k in KORREKTUREN))
GRUENDE = tuple(k["grund"] for k in KORREKTUREN)


def _korrekturen(datei: str) -> list[dict]:
    aus = [k for k in KORREKTUREN if k["datei"] == datei]
    if not aus:
        raise KeyError(datei)
    return aus


def datei_korrigieren(text: str, datei: str) -> tuple[str, dict]:
    """Alle Korrekturen einer Datei nacheinander: (Text, {Grund: schon korrigiert}). Eine Meldung bricht alles ab."""
    schon = {}
    for k in _korrekturen(datei):
        text, schon[k["grund"]] = k["korrigieren"](text, datei)
    return text, schon


def konfigname(palmrun_optionen: str) -> str:
    """-c der palmrun-Optionen; ohne -c nimmt palmrun die Konfiguration default (wie palmteile)."""
    teile = shlex.split(palmrun_optionen or "")
    return teile[teile.index("-c") + 1] if "-c" in teile[:-1] else "default"


def konfigdatei(palm_arbeit, palmrun_optionen: str) -> Path:
    return Path(palm_arbeit) / f".palm.config.{konfigname(palmrun_optionen)}"


def _user_source_path(cfg: Path) -> str | None:
    for zeile in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
        teile = zeile.split(None, 1)
        if teile and teile[0] == "%user_source_path":
            return teile[1].strip() if len(teile) > 1 else ""
    return None


def quelle(job: Path, palm_arbeit, palmrun_optionen: str, datei: str = DATEI) -> Path:
    """Quelldatei im MAKE_DEPOSITORY der Konfiguration, nachdem %user_source_path geprüft ist."""
    job = Path(job)
    konf = konfigname(palmrun_optionen)
    cfg = konfigdatei(palm_arbeit, palmrun_optionen)
    if not cfg.is_file():
        raise Meldung("msg.palm_source.config_missing",
                      f"PALM-Quelltextkorrektur: palmrun-Konfiguration {cfg} fehlt", config=konf, path=str(cfg))
    wert = _user_source_path(cfg)
    ziel = job / ORDNER
    passend = False
    if wert and "$" not in wert.replace("$run_identifier", ""):
        pfad = Path(os.path.expanduser(wert.replace("$run_identifier", job.name)))
        passend = pfad.resolve() == ziel.resolve()
    if not passend:
        raise Meldung("msg.palm_source.user_source_path_unsuitable",
                      f"PALM-Quelltextkorrektur: %user_source_path in {cfg.name} zeigt nicht auf {ziel}",
                      config=konf, path=str(ziel), value=wert or "")
    q = Path(palm_arbeit) / f"MAKE_DEPOSITORY_{konf}" / datei
    if not q.is_file():
        raise Meldung("msg.palm_source.source_missing", f"PALM-Quelltextkorrektur: {q} fehlt",
                      config=konf, path=str(q))
    return q


def _schreiben(ziel: Path, daten: bytes) -> None:
    ziel.parent.mkdir(exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".palm_quelltext-", dir=ziel.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(daten)
        os.chmod(name, 0o644)
        os.replace(name, ziel)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def anwenden(job, palm_arbeit, palmrun_optionen: str, datei: str = DATEI) -> list[dict]:
    """Die Korrekturen einer Datei für einen LES-Fall nach <job>/USER_CODE/ schreiben; gibt je Korrektur den Nachweis
    für fall.json zurück (Reihenfolge wie KORREKTUREN).

    Eine schon korrigierte Zieldatei bleibt unverändert, eine schon korrigierte Quelle wird unverändert übernommen.
    Die Quelle im MAKE_DEPOSITORY wird nur gelesen."""
    job = Path(job)
    q = quelle(job, palm_arbeit, palmrun_optionen, datei)
    roh = q.read_bytes()
    ziel = job / ORDNER / datei
    if ziel.is_symlink():
        raise Meldung("msg.palm_source.target_is_link", f"PALM-Quelltextkorrektur: {ziel} ist ein symbolischer Link",
                      path=str(ziel))
    if ziel.is_file():
        vorhanden = ziel.read_bytes()
        neu, schon = datei_korrigieren(vorhanden.decode("utf-8", errors="surrogateescape"), datei)
        if not all(schon.values()):
            _schreiben(ziel, neu.encode("utf-8", errors="surrogateescape"))
        zustand = {g: "vorhanden" if s else "geschrieben" for g, s in schon.items()}
    else:
        neu, schon = datei_korrigieren(roh.decode("utf-8", errors="surrogateescape"), datei)
        _schreiben(ziel, neu.encode("utf-8", errors="surrogateescape"))
        zustand = {g: "quelle_korrigiert" if s else "geschrieben" for g, s in schon.items()}
    fertig = sha256(ziel.read_bytes())
    return [{"datei": f"{ORDNER}/{datei}", "grund": g, "palm_konfiguration": konfigname(palmrun_optionen),
             "quelle": str(q), "quelle_sha256": sha256(roh), "sha256": fertig, "zustand": z} for g, z in zustand.items()]


def alle_anwenden(job, palm_arbeit, palmrun_optionen: str) -> list[dict]:
    """Alle Korrekturen; erst alle Quellen prüfen, dann schreiben, damit eine Meldung nichts halb zurücklässt."""
    for d in DATEIEN:
        q = quelle(Path(job), palm_arbeit, palmrun_optionen, d)
        datei_korrigieren(q.read_bytes().decode("utf-8", errors="surrogateescape"), d)
    return [n for d in DATEIEN for n in anwenden(job, palm_arbeit, palmrun_optionen, d)]


def fehlende(job) -> list[str]:
    """Korrekturdateien, die in <job>/USER_CODE/ noch fehlen."""
    return [d for d in DATEIEN if not (Path(job) / ORDNER / d).exists()]


def ohne_nachweis(job, daten: dict) -> list[str]:
    """Vorhandene Korrekturdateien in <job>/USER_CODE/, zu denen in fall.json mindestens ein Nachweis fehlt (etwa nach
    einer neuen Korrektur in KORREKTUREN)."""
    belegt = {(e.get("datei"), e.get("grund")) for e in daten.get("palm_quelltext") or []}
    return [d for d in DATEIEN if (Path(job) / ORDNER / d).is_file()
            and any((f"{ORDNER}/{d}", k["grund"]) not in belegt for k in _korrekturen(d))]


def _vorhandene_pruefen(job, datei: str, palm_arbeit, palmrun_optionen: str) -> list[dict]:
    """Prüfbericht C7 (creu 25.12.2026): vorhandene Datei ohne vollständigen Nachweis nicht überschreiben, nur prüfen.
    Enthält sie alle Korrekturen ihrer Datei, je Korrektur der Nachweis (zustand vorhanden, nachweis_ergaenzt); sonst
    Meldung: der Lauf startet nicht mit einer Datei ohne alle Korrekturen."""
    ziel = Path(job) / ORDNER / datei
    if ziel.is_symlink():
        raise Meldung("msg.palm_source.target_is_link", f"PALM-Quelltextkorrektur: {ziel} ist ein symbolischer Link",
                      path=str(ziel))
    vorhanden = ziel.read_bytes()
    _, schon = datei_korrigieren(vorhanden.decode("utf-8", errors="surrogateescape"), datei)
    fehlt = [g for g, s in schon.items() if not s]
    if fehlt:
        raise Meldung("msg.palm_source.user_code_mismatch",
                      f"PALM-Quelltextkorrektur: {ORDNER}/{datei} ist vorhanden, enthält aber nicht alle Korrekturen",
                      file=f"{ORDNER}/{datei}", reasons=", ".join(fehlt))
    q = quelle(Path(job), palm_arbeit, palmrun_optionen, datei)
    roh, fertig = q.read_bytes(), sha256(vorhanden)
    return [{"datei": f"{ORDNER}/{datei}", "grund": g, "palm_konfiguration": konfigname(palmrun_optionen),
             "quelle": str(q), "quelle_sha256": sha256(roh), "sha256": fertig, "zustand": "vorhanden",
             "nachweis_ergaenzt": True} for g in schon]


def nachtragen(job, fall: str, palm_arbeit, palmrun_optionen: str) -> list[dict] | None:
    """Vor Start und Weiterrechnen: bei einer gebauten LES jede fehlende Datei in <job>/USER_CODE/ korrigiert anlegen
    und den Nachweis in fall.json ergänzen. Vorhandene Dateien werden nie überschrieben: fehlt ihr Nachweis (ganz oder
    für eine neuere Korrektur), wird ihr Inhalt geprüft und der Nachweis ergänzt; enthält sie nicht alle Korrekturen,
    Meldung (Prüfbericht C7, creu 25.12.2026). Vorhandene Einträge in fall.json bleiben. None, wenn nichts zu tun ist
    (keine LES, nicht gebaut, alle Dateien mit Nachweis vorhanden)."""
    job = Path(job)
    bau = job / f"{fall}_fall.json"
    if not bau.is_file():
        return None
    offen = fehlende(job)
    daten = json.loads(bau.read_text(encoding="utf-8"))
    if daten.get("modus") != "les":
        return None
    pruefen = ohne_nachweis(job, daten)
    if not offen and not pruefen:
        return None
    for d in offen:          # erst prüfen, dann schreiben
        datei_korrigieren(
            quelle(job, palm_arbeit, palmrun_optionen, d).read_bytes().decode("utf-8", errors="surrogateescape"), d)
    geprueft = [n for d in pruefen for n in _vorhandene_pruefen(job, d, palm_arbeit, palmrun_optionen)]
    belegt = {(e.get("datei"), e.get("grund")) for e in daten.get("palm_quelltext") or []}
    geprueft = [n for n in geprueft if (n["datei"], n["grund"]) not in belegt]
    nachweise = [n for d in offen for n in anwenden(job, palm_arbeit, palmrun_optionen, d)]
    neu = {n["datei"] for n in nachweise}
    daten["palm_quelltext"] = [e for e in daten.get("palm_quelltext") or [] if e.get("datei") not in neu]
    daten["palm_quelltext"].extend({**n, "nachgetragen": True} for n in nachweise + geprueft)
    daten.pop("palm_quelltext_offen", None)
    fd, name = tempfile.mkstemp(prefix=".fallbau-", dir=job)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(daten, ensure_ascii=False, indent=2, default=str) + "\n")
        os.chmod(name, bau.stat().st_mode & 0o777)
        os.replace(name, bau)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return nachweise + geprueft


def main(argv=None) -> int:
    """Kommandozeile in der Sprache aus --sprache oder KC_SPRACHE (Sprachmodul der Weboberfläche)."""
    import argparse
    import sys
    web = str(Path(__file__).resolve().parents[2] / "web")
    if web not in sys.path:
        sys.path.insert(0, web)
    from klimacheck_web import sprachmodul
    s = sprachmodul.argv_sprache(argv)
    ap = argparse.ArgumentParser(description=sprachmodul.text("cli.palm_source.help.description", sprache=s))
    ap.add_argument("job", type=Path, help=sprachmodul.text("cli.palm_source.help.job", sprache=s))
    ap.add_argument("--palm-arbeit", required=True, type=Path,
                    help=sprachmodul.text("cli.palm_source.help.palm_work", sprache=s))
    ap.add_argument("--optionen", required=True, help=sprachmodul.text("cli.palm_source.help.options", sprache=s))
    ap.add_argument("--sprache", choices=("de", "en"), help=sprachmodul.text("cli.help.language", sprache=s))
    a = ap.parse_args(argv)
    s = sprachmodul.kommandozeilensprache(a.sprache)
    try:
        n = nachtragen(a.job, a.job.name, a.palm_arbeit, a.optionen)
    except Meldung as m:
        print(sprachmodul.meldungstext(m.code, m.params, s), file=sys.stderr)
        return 1
    print(json.dumps(n, ensure_ascii=False, indent=1) if n else sprachmodul.text("cli.palm_source.nothing_to_do", sprache=s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
