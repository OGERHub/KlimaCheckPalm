"""PALM-Quelltextkorrekturen je LES-Fall (klimacheck_core.palm_quelltext, creu 24.12.2026 und 25.12.2026).

Eine Attrappe des PALM-Arbeitsordners (.palm.config.<konf>, MAKE_DEPOSITORY_<konf>) ersetzt das installierte PALM;
das echte PALM wird nie verändert. Die gfortran-Tests übersetzen die korrigierte Schleife und den Eckblock mit den
Optionen aus der palmrun-Konfiguration dieses Rechners und laufen nur, wenn gfortran und diese Konfiguration vorhanden
sind."""
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web"))
from klimacheck_core import laufzeit, palm_quelltext as pq  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402


def _seed_schleife(i, a, e, k0, k1, ii, n, f, b):
    return (f"       DO  {i} = {a}, {e}\n          DO  k = {k0}, {k1}\n             DO  {ii} = -{n}(k), {n}(k)\n"
            f"                DO  kk = -n_z(k), n_z(k)\n"
            f"                   {f}(k,{i}) = {f}(k,{i}) + {b}({ii},k) * b_z(kk,k) * rand_it(k+kk,{i}+{ii})\n"
            f"                ENDDO\n             ENDDO\n          ENDDO\n       ENDDO\n")


def _seed_routine(r, i, a, e, ii, n, b):
    return (f" SUBROUTINE stg_generate_seed_{r}( n_{i}, n_z, {b}, b_z, f_n )\n"
            f"    REAL(wp), DIMENSION(:,:), ALLOCATABLE ::  rand_it  !< global array of random numbers\n"
            f"    IF ( compute_velocity_seeds_local )  THEN\n       f_n  = 0.0_wp\n"
            + _seed_schleife(i, a, e, "nzb", "nzt+1", ii, n, "f_n", b)
            + "    ELSE\n       f_n_l  = 0.0_wp\n"
            + _seed_schleife(i, a, e, "nzb_x_stg", "nzt_x_stg+1", ii, n, "f_n_l", b)
            + f"    ENDIF\n END SUBROUTINE stg_generate_seed_{r}\n")


# Auszug wie in PALM 25.10.1 stg_generate_seed_yz und _xz (Formatierung wie im Original, creu 25.12.2026)
SEED_ROUTINEN = (_seed_routine("yz", "j", "nys", "nyn", "jj", "n_y", "b_y")
                 + _seed_routine("xz", "i", "nxl", "nxr", "ii", "n_x", "b_x"))
# Auszug wie in PALM 25.10.1 calc_coeff_matrix: davor eine andere Schleife mit demselben Kopf
QUELLE = """MODULE synthetic_turbulence_generator_mod
 CONTAINS
 SUBROUTINE calc_coeff_matrix
    DO  k = nzb+1, nzt+1
       a22(k) = r22(k) - a21(k)**2
    ENDDO

    DO  k = nzb+1, nzt+1
       a33(k) = r33(k) - a31(k)**2 - a32(k)**2
       IF ( a33(k) > 10E-6_wp )  THEN
          a33(k) =  SQRT( a33(k) )
       ELSE
          a33(k) = 10E-8_wp
       ENDIF
    ENDDO
 END SUBROUTINE calc_coeff_matrix
""" + SEED_ROUTINEN + """ SUBROUTINE stg_main
          IF ( myidx == id_stg_left  )  THEN
             IF ( .NOT. nesting_offline  .AND.  .NOT. child_domain )  THEN
                DO  j = nysv, nyn
                   DO  k = nzb, nzt+1
                      v(k,j,-nbgp:-1)  = ( mean_inflow_profiles(k,2) + dist_yz(k,j,2) ) *          &
                                      MERGE( 1.0_wp, 0.0_wp, BTEST( topo_flags(k,j,-nbgp:-1), 2 ) )
                   ENDDO
                ENDDO
             ELSE
                DO  j = nysv, nyn
                   DO  k = nzb, nzt+1
                      v(k,j,-1)  = ( v(k,j,nxr+1) + dist_yz(k,j,2) ) *                             &
                                   MERGE( 1.0_wp, 0.0_wp, BTEST( topo_flags(k,j,-1), 2 ) )
                   ENDDO
                ENDDO
             ENDIF
          ENDIF
          IF ( myidx == id_stg_right  )  THEN
             DO  j = nysv, nyn
                DO  k = nzb+1, nzt
                   v(k,j,nxr+1) = ( v(k,j,nxr+1) + dist_yz(k,j,2) ) *                              &
                                  MERGE( 1.0_wp, 0.0_wp, BTEST( topo_flags(k,j,nxr+1), 2 ) )
                ENDDO
             ENDDO
          ENDIF
 END SUBROUTINE stg_main
END MODULE synthetic_turbulence_generator_mod
"""
WEST_ALT = "v(k,j,-1)  = ( v(k,j,nxr+1) + dist_yz(k,j,2) ) *"
WEST_NEU = "v(k,j,-1)  = ( v(k,j,-1) + dist_yz(k,j,2) ) *"
OST = "v(k,j,nxr+1) = ( v(k,j,nxr+1) + dist_yz(k,j,2) ) *"
# Auszug wie in PALM 25.10.1 nesting_offl_bc: Einfügestelle vor dem zweiten Zeitniveau
QUELLE_ECKEN = """MODULE nesting_offl_mod
 CONTAINS
 SUBROUTINE nesting_offl_bc
    IF ( bc_dirichlet_l )  u(:,:,nxl) = 1.0_wp
!
!-- Finally, set second time level. This is required to have the same boundary values at
!-- all following RK3 timesteps.
    u_p = u
    IF ( bc_dirichlet_s )  THEN
       IF ( humidity )  q_p(:,nys+1,:) = q(:,nys-1,:)
    ENDIF
    IF ( bc_dirichlet_n )  THEN
       IF ( humidity )  q_p(:,nyn+1,:) = q(:,nyn+1,:)
    ENDIF
 END SUBROUTINE nesting_offl_bc
 SUBROUTINE nesting_offl_bc_modules
!-- Finally, set second time level (anderer Text in einer anderen Routine)
 END SUBROUTINE nesting_offl_bc_modules
END MODULE nesting_offl_mod
"""
OPTIONEN = '-c gfortran_test -a "d3#" -X 8 -v -z'
QUELLE_DIAGNOSEN = """MODULE diagnostic_output_quantities_mod
 CONTAINS
 SUBROUTINE calc_2m_mixing_ratio
             qv_2m(j,i) = qv_m + ( qv - qv_m ) * ( zw(k-1) + 2.0_wp - zu(kk-1) ) *                 &
                                                 ( zu(kk)           - zu(kk-1) )
 END SUBROUTINE calc_2m_mixing_ratio
END MODULE diagnostic_output_quantities_mod
"""


def arbeitsordner(r: Path, quelle: str = QUELLE, user_source: str | None = None, konf: str = "gfortran_test",
                  quelle_ecken: str = QUELLE_ECKEN, arbeit: Path | None = None) -> Path:
    """Attrappe von KC_PALM_ARBEIT mit Konfiguration und den Quelldateien im MAKE_DEPOSITORY."""
    arbeit = arbeit or r / "palm"
    (arbeit / f"MAKE_DEPOSITORY_{konf}").mkdir(parents=True, exist_ok=True)
    (arbeit / f"MAKE_DEPOSITORY_{konf}" / pq.DATEI).write_text(quelle, encoding="utf-8")
    (arbeit / f"MAKE_DEPOSITORY_{konf}" / pq.DATEI_ECKEN).write_text(quelle_ecken, encoding="utf-8")
    (arbeit / f"MAKE_DEPOSITORY_{konf}" / pq.DATEI_DIAGNOSEN).write_text(QUELLE_DIAGNOSEN, encoding="utf-8")
    wert = user_source if user_source is not None else f"{r}/jobs/$run_identifier/USER_CODE"
    (arbeit / f".palm.config.{konf}").write_text(
        f"%base_data           {r}/jobs\n%user_source_path    {wert}\n%compiler_name_ser  gfortran\n", encoding="utf-8")
    return arbeit


def fall(r: Path, name="kc_t", modus="les", **mehr) -> Path:
    job = r / "jobs" / name
    job.mkdir(parents=True, exist_ok=True)
    (job / f"{name}_fall.json").write_text(json.dumps({"fall": name, "modus": modus, **mehr}), encoding="utf-8")
    return job


class Korrektur(unittest.TestCase):
    def test_genau_eine_zeile_unterschied(self):
        neu, schon = pq.korrigieren(QUELLE)
        self.assertFalse(schon)
        alt_z, neu_z = QUELLE.splitlines(), neu.splitlines()
        self.assertEqual(len(neu_z), len(alt_z) + 1)
        i = neu_z.index("    !GCC$ NOVECTOR")
        self.assertEqual(neu_z[:i] + neu_z[i + 1:], alt_z)          # sonst bytegleich
        self.assertEqual(neu_z[i + 1].strip(), "DO  k = nzb+1, nzt+1")
        self.assertTrue(neu_z[i + 2].strip().startswith("a33(k) = r33(k)"))

    def test_zweimal_anwenden_aendert_nichts(self):
        neu, _ = pq.korrigieren(QUELLE)
        self.assertEqual(pq.korrigieren(neu), (neu, True))
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            n1, s1, w1 = pq.anwenden(job, arbeit, OPTIONEN)
            ziel = job / "USER_CODE" / pq.DATEI
            inhalt, zeit = ziel.read_bytes(), ziel.stat().st_mtime_ns
            n2, s2, w2 = pq.anwenden(job, arbeit, OPTIONEN)
            self.assertEqual((w1["grund"], w1["zustand"], w2["zustand"]), ("stg_west_boundary_v", "geschrieben", "vorhanden"))
            self.assertEqual((s1["grund"], s1["zustand"], s2["zustand"], s1["sha256"]),
                             ("stg_seed_separable_filter", "geschrieben", "vorhanden", n1["sha256"]))
            self.assertEqual((ziel.read_bytes(), ziel.stat().st_mtime_ns), (inhalt, zeit))
            self.assertEqual((n1["zustand"], n2["zustand"]), ("geschrieben", "vorhanden"))
            self.assertEqual(n1["sha256"], n2["sha256"])
            self.assertEqual(n1["quelle_sha256"], pq.sha256(QUELLE.encode()))
            self.assertEqual(n1["sha256"], pq.sha256(inhalt))
            self.assertEqual((n1["datei"], n1["grund"], n1["palm_konfiguration"]),
                             ("USER_CODE/synthetic_turbulence_generator_mod.f90", "stg_a33_sqrt_vectorized", "gfortran_test"))
            # Quelle im MAKE_DEPOSITORY bleibt unverändert
            self.assertEqual((arbeit / "MAKE_DEPOSITORY_gfortran_test" / pq.DATEI).read_text(), QUELLE)

    def test_schon_korrigierte_quelle_gilt_als_erledigt(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            neu, _ = pq.korrigieren(QUELLE)
            arbeit, job = arbeitsordner(r, quelle=neu), fall(r)
            n, seed, west = pq.anwenden(job, arbeit, OPTIONEN)
            self.assertEqual((n["zustand"], seed["zustand"], west["zustand"]), ("quelle_korrigiert", "geschrieben", "geschrieben"))
            self.assertEqual((job / "USER_CODE" / pq.DATEI).read_text(),
                             pq.korrigieren_west_v(pq.korrigieren_seed(neu)[0])[0])
            ganz = pq.datei_korrigieren(QUELLE, pq.DATEI)[0]
            arbeit = arbeitsordner(r, quelle=ganz)
            job2 = fall(r, "kc_t2")
            self.assertEqual([e["zustand"] for e in pq.anwenden(job2, arbeit, OPTIONEN)], ["quelle_korrigiert"] * 3)

    def test_geaenderte_quelle_ergibt_meldung(self):
        doppelt = QUELLE.replace(" END SUBROUTINE", "    DO  k = nzb+1, nzt+1\n"
                                 "       a33(k) = r33(k) - a31(k)**2 - a32(k)**2\n    ENDDO\n END SUBROUTINE", 1)
        for text, anzahl in ((QUELLE.replace("a32(k)**2\n", "a32(k)**2 + eps\n"), 0), (doppelt, 2)):
            with self.subTest(anzahl=anzahl), tempfile.TemporaryDirectory() as t:
                r = Path(t)
                arbeit, job = arbeitsordner(r, quelle=text), fall(r)
                with self.assertRaises(Meldung) as m:
                    pq.anwenden(job, arbeit, OPTIONEN)
                self.assertEqual(m.exception.code, "msg.palm_source.location_not_unique")
                self.assertEqual(m.exception.params["count"], anzahl)
                self.assertFalse((job / "USER_CODE").exists())

    def test_fehlende_quelle_konfiguration_und_user_source_path(self):
        from klimacheck_web import sprachmodul
        faelle = (
            (lambda r, a: (a / "MAKE_DEPOSITORY_gfortran_test" / pq.DATEI).unlink(), "msg.palm_source.source_missing"),
            (lambda r, a: (a / ".palm.config.gfortran_test").unlink(), "msg.palm_source.config_missing"),
            (lambda r, a: arbeitsordner(r, user_source=f"{r}/anderswo/$run_identifier/USER_CODE"),
             "msg.palm_source.user_source_path_unsuitable"),
            (lambda r, a: (a / ".palm.config.gfortran_test").write_text("%base_data x\n"),
             "msg.palm_source.user_source_path_unsuitable"),
        )
        for aendern, code in faelle:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as t:
                r = Path(t)
                arbeit, job = arbeitsordner(r), fall(r)
                aendern(r, arbeit)
                with self.assertRaises(Meldung) as m:
                    pq.anwenden(job, arbeit, OPTIONEN)
                self.assertEqual(m.exception.code, code)
                for sprache in ("de", "en"):
                    text = sprachmodul.meldungstext(code, m.exception.params, sprache)
                    self.assertNotIn("{", text)
                    self.assertIn("PALM", text)

    def test_eckblock_vor_dem_zweiten_zeitniveau_sonst_unveraendert(self):
        neu, schon = pq.korrigieren_ecken(QUELLE_ECKEN)
        self.assertFalse(schon)
        alt_z, neu_z = QUELLE_ECKEN.splitlines(), neu.splitlines()
        i = neu_z.index(pq.BLOCK_ECKEN[0])
        self.assertEqual(neu_z[i:i + len(pq.BLOCK_ECKEN)], list(pq.BLOCK_ECKEN))
        self.assertEqual(neu_z[:i] + neu_z[i + len(pq.BLOCK_ECKEN):], alt_z)
        self.assertTrue(neu_z[i + len(pq.BLOCK_ECKEN)].startswith("!-- Finally, set second time level."))
        self.assertEqual(pq.korrigieren_ecken(neu), (neu, True))
        self.assertEqual(pq.korrigieren_ecken(neu.replace("\n", "\r\n"))[1], True)
        crlf, _ = pq.korrigieren_ecken(QUELLE_ECKEN.replace("\n", "\r\n"))
        self.assertEqual(crlf, neu.replace("\n", "\r\n"))

    def test_eckblock_geaenderte_quelle_ergibt_meldung(self):
        anker = "!-- Finally, set second time level. This"
        faelle = (QUELLE_ECKEN.replace(anker, "!-- Zuletzt. This"),                        # fehlt
                  QUELLE_ECKEN.replace("    u_p = u\n", "    u_p = u\n" + anker + "\n"),   # doppelt
                  QUELLE_ECKEN.replace(" SUBROUTINE nesting_offl_bc\n", " SUBROUTINE andere\n", 1))  # außerhalb
        for text in faelle:
            with self.subTest(text=text[:80]), tempfile.TemporaryDirectory() as t:
                r = Path(t)
                arbeit, job = arbeitsordner(r, quelle_ecken=text), fall(r)
                with self.assertRaises(Meldung) as m:
                    pq.alle_anwenden(job, arbeit, OPTIONEN)
                self.assertEqual(m.exception.code, "msg.palm_source.location_not_unique")
                self.assertEqual(m.exception.params["file"], pq.DATEI_ECKEN)
                self.assertFalse((job / "USER_CODE").exists())          # auch die erste Datei nicht

    def test_alle_dateien_mit_nachweis(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            n = pq.alle_anwenden(job, arbeit, OPTIONEN)
            self.assertEqual([(e["datei"], e["grund"], e["zustand"]) for e in n],
                             [("USER_CODE/synthetic_turbulence_generator_mod.f90", "stg_a33_sqrt_vectorized", "geschrieben"),
                              ("USER_CODE/synthetic_turbulence_generator_mod.f90", "stg_seed_separable_filter", "geschrieben"),
                              ("USER_CODE/synthetic_turbulence_generator_mod.f90", "stg_west_boundary_v", "geschrieben"),
                              ("USER_CODE/nesting_offl_mod.f90", "nesting_offl_corner_ghost_points", "geschrieben"),
                              ("USER_CODE/nesting_offl_mod.f90", "nesting_offl_south_q_p", "geschrieben"),
                              ("USER_CODE/diagnostic_output_quantities_mod.f90", pq.GRUND_QV_2M, "geschrieben")])
            self.assertEqual(pq.GRUENDE, tuple(e["grund"] for e in n))
            quellen = {pq.DATEI: QUELLE, pq.DATEI_ECKEN: QUELLE_ECKEN, pq.DATEI_DIAGNOSEN: QUELLE_DIAGNOSEN}
            for e in n:
                d = Path(e["datei"]).name
                q = quellen[d]
                self.assertEqual(e["quelle_sha256"], pq.sha256(q.encode()))
                self.assertEqual(e["sha256"], pq.sha256((job / "USER_CODE" / d).read_bytes()))
                self.assertEqual((arbeit / "MAKE_DEPOSITORY_gfortran_test" / d).read_text(), q)
            self.assertEqual([e["zustand"] for e in pq.alle_anwenden(job, arbeit, OPTIONEN)], ["vorhanden"] * 6)

    def test_seed_schleifen_getrennt_sonst_unveraendert(self):
        """Dritte Korrektur (stg_seed_separable_filter, creu 25.12.2026): genau vier Seed-Schleifen umgestellt, je Routine
        eine Deklaration seed_z mit der Richtung der Routine; sonst bytegleich; zweimal anwenden ändert nichts; CRLF."""
        neu, schon = pq.korrigieren_seed(QUELLE)
        self.assertFalse(schon)
        self.assertEqual(neu.count(pq.MARKE_SEED), 4)
        self.assertNotIn("b_z(kk,k) * rand_it(k+kk,j+jj)", neu)
        self.assertEqual(neu.count("seed_z(jj) = seed_z(jj) + b_z(kk,k) * rand_it(k+kk,jj)"), 2)
        self.assertEqual(neu.count("seed_z(ii) = seed_z(ii) + b_z(kk,k) * rand_it(k+kk,ii)"), 2)
        self.assertEqual(neu.count("f_n_l(k,i) = f_n_l(k,i) + b_x(ii,k) * seed_z(i+ii)"), 1)
        yz, xz = neu.split(" SUBROUTINE stg_generate_seed_xz(", 1)
        self.assertIn("DIMENSION(-mergp_y+nys:nyn+mergp_y) ::  seed_z", yz)
        self.assertIn("DIMENSION(-mergp_x+nxl:nxr+mergp_x) ::  seed_z", xz)
        self.assertNotIn("mergp_x", yz)
        self.assertTrue(neu.startswith(QUELLE.split(" SUBROUTINE stg_generate_seed_yz")[0]))
        self.assertEqual(pq.korrigieren_seed(neu), (neu, True))
        crlf, _ = pq.korrigieren_seed(QUELLE.replace("\n", "\r\n"))
        self.assertEqual(crlf, neu.replace("\n", "\r\n"))
        # beide Korrekturen der Datei wirken zusammen, in jeder Reihenfolge
        self.assertEqual(pq.korrigieren(neu)[0], pq.korrigieren_seed(pq.korrigieren(QUELLE)[0])[0])

    def test_seed_geaenderte_quelle_ergibt_meldung(self):
        eine = "                   f_n(k,j) = f_n(k,j) + b_y(jj,k) * b_z(kk,k) * rand_it(k+kk,j+jj)\n"
        faelle = ((QUELLE.replace(eine, eine.replace("b_z(kk,k)", "b_z(kk,k) * 2.0_wp")), 3),        # fehlt eine
                  (QUELLE.replace(" END SUBROUTINE stg_generate_seed_xz\n",
                                  _seed_schleife("i", "nxl", "nxr", "nzb", "nzt+1", "ii", "n_x", "f_n", "b_x")
                                  + " END SUBROUTINE stg_generate_seed_xz\n"), 5),                   # eine zu viel
                  (pq.korrigieren_seed(QUELLE)[0].replace(pq.MARKE_SEED, "!", 1), 3))                  # halb korrigiert
        for text, anzahl in faelle:
            with self.subTest(anzahl=anzahl), tempfile.TemporaryDirectory() as t:
                r = Path(t)
                arbeit, job = arbeitsordner(r, quelle=text), fall(r)
                with self.assertRaises(Meldung) as m:
                    pq.alle_anwenden(job, arbeit, OPTIONEN)
                self.assertEqual(m.exception.code, "msg.palm_source.location_count")
                self.assertEqual((m.exception.params["count"], m.exception.params["expected"]), (anzahl, 4))
                self.assertFalse((job / "USER_CODE").exists())
        from klimacheck_web import sprachmodul
        for sprache in ("de", "en"):
            self.assertNotIn("{", sprachmodul.meldungstext("msg.palm_source.location_count",
                                                          {"count": 3, "file": pq.DATEI, "expected": 4}, sprache))

    def test_ohne_c_gilt_default_wie_palmteile(self):
        self.assertEqual(pq.konfigname("-X 8 -v"), "default")
        self.assertEqual(pq.konfigname(OPTIONEN), "gfortran_test")


class Randwerte(unittest.TestCase):
    """PALM-Randfehler (creu 25.12.2026): v am Westrand (stg_west_boundary_v) und q_p am Südrand
    (nesting_offl_south_q_p), je genau eine Zeile; die gleich aussehende Zeile am Ostrand bleibt."""

    def test_west_v_original_nur_diese_zuweisung(self):
        neu, schon = pq.korrigieren_west_v(QUELLE)
        self.assertFalse(schon)
        alt_z, neu_z = QUELLE.splitlines(), neu.splitlines()
        anders = [(a, b) for a, b in zip(alt_z, neu_z) if a != b]
        self.assertEqual(len(alt_z), len(neu_z))
        self.assertEqual(len(anders), 1)
        self.assertIn(WEST_ALT, anders[0][0])
        self.assertIn(WEST_NEU, anders[0][1])
        self.assertEqual(neu.count(OST), 1)                       # Ostrand (Zeile 1563 im Original) unverändert
        crlf, _ = pq.korrigieren_west_v(QUELLE.replace("\n", "\r\n"))
        self.assertEqual(crlf, neu.replace("\n", "\r\n"))

    def test_bereits_korrigiert(self):
        neu = pq.korrigieren_west_v(QUELLE)[0]
        self.assertEqual(pq.korrigieren_west_v(neu), (neu, True))
        q = pq.korrigieren_sued_q(QUELLE_ECKEN)[0]
        self.assertEqual(pq.korrigieren_sued_q(q), (q, True))

    def test_sued_q_p_original_nur_diese_zuweisung(self):
        neu, schon = pq.korrigieren_sued_q(QUELLE_ECKEN)
        self.assertFalse(schon)
        self.assertEqual(neu, QUELLE_ECKEN.replace("q_p(:,nys+1,:) = q(:,nys-1,:)", "q_p(:,nys-1,:) = q(:,nys-1,:)"))

    def test_mit_den_anderen_korrekturen_derselben_datei(self):
        ganz, schon = pq.datei_korrigieren(QUELLE, pq.DATEI)
        self.assertEqual(set(schon.values()), {False})
        self.assertIn(WEST_NEU, ganz)
        self.assertIn(pq.ZEILE, ganz)
        self.assertEqual(ganz.count(pq.MARKE_SEED), pq.SEED_STELLEN)
        self.assertEqual(set(pq.datei_korrigieren(ganz, pq.DATEI)[1].values()), {True})
        ecken, schon = pq.datei_korrigieren(QUELLE_ECKEN, pq.DATEI_ECKEN)
        self.assertEqual(set(schon.values()), {False})
        self.assertIn("q_p(:,nys-1,:) = q(:,nys-1,:)", ecken)
        self.assertIn(pq.MARKE_ECKEN, ecken)

    def test_fundstelle_fehlt_oder_doppelt_ergibt_meldung(self):
        zeile_q = "       IF ( humidity )  q_p(:,nys+1,:) = q(:,nys-1,:)\n"
        faelle = ((pq.korrigieren_west_v, QUELLE.replace(WEST_ALT, "v(k,j,-1)  = 0.0 *")),                  # fehlt
                  (pq.korrigieren_west_v, QUELLE.replace(" END SUBROUTINE stg_main\n",
                                                         "      " + WEST_ALT + " 1\n END SUBROUTINE stg_main\n")),  # doppelt
                  (pq.korrigieren_west_v, QUELLE.replace(" SUBROUTINE stg_main\n", " SUBROUTINE andere\n")),   # außerhalb
                  (pq.korrigieren_west_v, QUELLE.replace(WEST_ALT, WEST_ALT + " 1\n      " + WEST_NEU)),          # alt und neu
                  (pq.korrigieren_sued_q, QUELLE_ECKEN.replace(zeile_q, "")),                                   # fehlt
                  (pq.korrigieren_sued_q, QUELLE_ECKEN.replace(zeile_q, zeile_q * 2)),                          # doppelt
                  (pq.korrigieren_sued_q, QUELLE_ECKEN.replace(" SUBROUTINE nesting_offl_bc\n", " SUBROUTINE andere\n", 1)))
        for f, text in faelle:
            with self.subTest(f=f.__name__, text=text[-120:]), self.assertRaises(Meldung) as m:
                f(text)
            self.assertEqual(m.exception.code, "msg.palm_source.location_not_unique")

    def test_fundstelle_fehlt_bricht_den_fall_ab(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r, quelle=QUELLE.replace(WEST_ALT, "v(k,j,-1)  = 0.0 *")), fall(r)
            with self.assertRaises(Meldung):
                pq.alle_anwenden(job, arbeit, OPTIONEN)
            self.assertFalse((job / "USER_CODE").exists())

    def test_hinweis_ohne_korrekturen(self):
        from klimacheck_core.pufferangabe import randkorrektur_fehlt
        beide = [{"grund": "stg_west_boundary_v"}, {"grund": "nesting_offl_south_q_p"}]
        self.assertTrue(randkorrektur_fehlt({"modus": "les", "palm_quelltext": [{"grund": "stg_a33_sqrt_vectorized"}]}))
        self.assertTrue(randkorrektur_fehlt({"modus": "les", "palm_quelltext": beide[:1]}))
        self.assertFalse(randkorrektur_fehlt({"modus": "les", "palm_quelltext": beide}))
        self.assertFalse(randkorrektur_fehlt({"modus": "oberflaeche"}))


class Feuchtdiagnose(unittest.TestCase):
    def test_linearer_zweig_teilt_durch_schichtweite(self):
        alt = QUELLE_DIAGNOSEN
        neu, schon = pq.korrigieren_qv_2m(alt)
        self.assertFalse(schon)
        self.assertEqual(neu, alt.replace("zu(kk-1) ) *", "zu(kk-1) ) /"))
        self.assertEqual(pq.korrigieren_qv_2m(neu), (neu, True))
        with self.assertRaises(Meldung):
            pq.korrigieren_qv_2m(alt.replace("zu(kk)           - zu(kk-1)", "anderer_abstand"))


class Nachtragen(unittest.TestCase):
    def test_les_bekommt_datei_und_nachweis_rans_und_oberflaeche_nicht(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit = arbeitsordner(r)
            for modus in ("les", "rans", "oberflaeche"):
                job = fall(r, f"kc_{modus}", modus, palm_quelltext_offen="konfiguration_fehlt")
                n = pq.nachtragen(job, job.name, arbeit, OPTIONEN)
                fj = json.loads((job / f"{job.name}_fall.json").read_text())
                if modus == "les":
                    self.assertTrue((job / "USER_CODE" / pq.DATEI).is_file())
                    self.assertTrue((job / "USER_CODE" / pq.DATEI_ECKEN).is_file())
                    self.assertTrue((job / "USER_CODE" / pq.DATEI_DIAGNOSEN).is_file())
                    self.assertEqual(fj["palm_quelltext"], [{**e, "nachgetragen": True} for e in n])
                    self.assertEqual(len(n), 6)
                    self.assertNotIn("palm_quelltext_offen", fj)
                else:
                    self.assertIsNone(n)
                    self.assertFalse((job / "USER_CODE").exists())
                    self.assertNotIn("palm_quelltext", fj)

    def test_vorhandene_datei_ohne_nachweis_falscher_inhalt_meldung(self):
        """Prüfbericht C7 (creu 25.12.2026): vorhandene Datei ohne Nachweis wird geprüft, nicht überschrieben; ohne die
        Korrekturen Meldung, fall.json und Dateien bleiben unverändert (früher: stillschweigend übernommen)."""
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            (job / "USER_CODE").mkdir()
            (job / "USER_CODE" / pq.DATEI).write_text("von Hand\n")
            (job / "USER_CODE" / pq.DATEI_ECKEN).write_text("von Hand\n")
            vorher = (job / "kc_t_fall.json").read_bytes()
            with self.assertRaises(Meldung) as m:
                pq.nachtragen(job, "kc_t", arbeit, OPTIONEN)
            self.assertIn(m.exception.code, ("msg.palm_source.location_not_unique", "msg.palm_source.user_code_mismatch"))
            self.assertEqual((job / "kc_t_fall.json").read_bytes(), vorher)
            self.assertEqual((job / "USER_CODE" / pq.DATEI).read_text(), "von Hand\n")

    def test_vorhandene_korrigierte_dateien_bekommen_nachweis(self):
        """Prüfbericht C7: Dateien mit allen Korrekturen, aber ohne Nachweis in fall.json: Inhalt geprüft, Nachweis je
        Korrektur ergänzt (zustand vorhanden, nachweis_ergaenzt), Dateien unverändert; danach nichts mehr zu tun."""
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            pq.alle_anwenden(job, arbeit, OPTIONEN)
            dateien = {d: (job / "USER_CODE" / d).read_bytes() for d in pq.DATEIEN}
            zeiten = {d: (job / "USER_CODE" / d).stat().st_mtime_ns for d in pq.DATEIEN}
            n = pq.nachtragen(job, "kc_t", arbeit, OPTIONEN)
            self.assertEqual([e["grund"] for e in n], list(pq.GRUENDE))
            self.assertTrue(all(e["zustand"] == "vorhanden" and e["nachweis_ergaenzt"] for e in n))
            self.assertEqual({e["sha256"] for e in n if e["datei"] == f"USER_CODE/{pq.DATEI}"}, {pq.sha256(dateien[pq.DATEI])})
            self.assertEqual({d: (job / "USER_CODE" / d).read_bytes() for d in pq.DATEIEN}, dateien)
            self.assertEqual({d: (job / "USER_CODE" / d).stat().st_mtime_ns for d in pq.DATEIEN}, zeiten)
            fj = json.loads((job / "kc_t_fall.json").read_text())
            self.assertEqual(fj["palm_quelltext"], [{**e, "nachgetragen": True} for e in n])
            self.assertIsNone(pq.nachtragen(job, "kc_t", arbeit, OPTIONEN))

    def test_alte_datei_ohne_neue_korrektur_meldung(self):
        """Prüfbericht C7: Fall mit den drei älteren Korrekturen (Nachweise vorhanden), Datei ohne die Randkorrektur:
        Meldung mit den fehlenden Gründen, nichts überschrieben, fall.json unverändert."""
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            (job / "USER_CODE").mkdir()
            alt, _ = pq.korrigieren(QUELLE, pq.DATEI)
            alt, _ = pq.korrigieren_seed(alt, pq.DATEI)
            (job / "USER_CODE" / pq.DATEI).write_text(alt, encoding="utf-8")
            ecken, _ = pq.korrigieren_ecken(QUELLE_ECKEN, pq.DATEI_ECKEN)
            (job / "USER_CODE" / pq.DATEI_ECKEN).write_text(ecken, encoding="utf-8")
            alte = [{"datei": f"USER_CODE/{d}", "grund": g, "zustand": "geschrieben"}
                    for d, g in ((pq.DATEI, pq.GRUND), (pq.DATEI, pq.GRUND_SEED), (pq.DATEI_ECKEN, pq.GRUND_ECKEN))]
            (job / "kc_t_fall.json").write_text(json.dumps({"fall": "kc_t", "modus": "les", "palm_quelltext": alte}))
            vorher = (job / "kc_t_fall.json").read_bytes()
            with self.assertRaises(Meldung) as m:
                pq.nachtragen(job, "kc_t", arbeit, OPTIONEN)
            self.assertEqual(m.exception.code, "msg.palm_source.user_code_mismatch")
            self.assertEqual(m.exception.params["reasons"], pq.GRUND_WEST_V)
            self.assertEqual((job / "kc_t_fall.json").read_bytes(), vorher)
            self.assertEqual((job / "USER_CODE" / pq.DATEI).read_text(encoding="utf-8"), alt)

    def test_fehlende_datei_wird_je_datei_nachgetragen(self):
        """Für neu hinzugekommene Quelldateien ergänzt der Start den Nachweis, vorhandene Einträge bleiben."""
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit = arbeitsordner(r)
            job = fall(r)
            alt = pq.anwenden(job, arbeit, OPTIONEN)[0]
            fj = job / "kc_t_fall.json"
            fj.write_text(json.dumps({"fall": "kc_t", "modus": "les", "palm_quelltext": [alt]}), encoding="utf-8")
            erste = (job / "USER_CODE" / pq.DATEI).stat().st_mtime_ns
            n = pq.nachtragen(job, "kc_t", arbeit, OPTIONEN)
            self.assertEqual([e["grund"] for e in n],
                             [pq.GRUND_ECKEN, pq.GRUND_SUED_Q, pq.GRUND_QV_2M, pq.GRUND_SEED, pq.GRUND_WEST_V])
            self.assertEqual(json.loads(fj.read_text())["palm_quelltext"], [alt, *({**e, "nachgetragen": True} for e in n)])
            self.assertEqual((job / "USER_CODE" / pq.DATEI).stat().st_mtime_ns, erste)
            self.assertIsNone(pq.nachtragen(job, "kc_t", arbeit, OPTIONEN))

    def test_kommandozeile(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            with redirect_stdout(io.StringIO()) as aus:
                self.assertEqual(pq.main([str(job), "--palm-arbeit", str(arbeit), "--optionen", OPTIONEN, "--sprache", "en"]), 0)
            self.assertEqual([e["zustand"] for e in json.loads(aus.getvalue())], ["geschrieben"] * 6)
            self.assertTrue((job / "USER_CODE" / pq.DATEI).is_file())
            (arbeit / f"MAKE_DEPOSITORY_gfortran_test" / pq.DATEI).unlink()
            shutil.rmtree(job / "USER_CODE")
            with redirect_stderr(io.StringIO()) as fehler:
                self.assertEqual(pq.main([str(job), "--palm-arbeit", str(arbeit), "--optionen", OPTIONEN]), 1)
            self.assertIn("PALM-Quelltextkorrektur", fehler.getvalue())


PROGRAMM = """PROGRAM stg_a33
   IMPLICIT NONE
   INTEGER, PARAMETER :: wp = KIND( 1.0D0 )
   INTEGER, PARAMETER :: nzb = 0, nzt = 15
   INTEGER :: k
   REAL(wp), DIMENSION(nzb:nzt+1) :: a31, a32, a33, r33
   DO  k = nzb, nzt+1
      r33(k) = 1.0_wp
      a31(k) = 0.5_wp
      a32(k) = 0.5_wp
   ENDDO
   a31(5) = 2.0_wp
   a31(11) = 3.0_wp
   CALL rechnen( a31, a32, a33, r33 )
   DO  k = nzb+1, nzt+1
      WRITE( *, '(I3,1X,ES25.17)' )  k, a33(k)
   ENDDO
CONTAINS
   SUBROUTINE rechnen( a31, a32, a33, r33 )
      REAL(wp), DIMENSION(nzb:nzt+1), INTENT(IN)    :: a31, a32, r33
      REAL(wp), DIMENSION(nzb:nzt+1), INTENT(INOUT) :: a33
      INTEGER :: k
    DO  k = nzb+1, nzt+1
       a33(k) = r33(k) - a31(k)**2 - a32(k)**2
       IF ( a33(k) > 10E-6_wp )  THEN
          a33(k) =  SQRT( a33(k) )
       ELSE
          a33(k) = 10E-8_wp
       ENDIF
    ENDDO
   END SUBROUTINE rechnen
END PROGRAM stg_a33
"""


def palm_optionen() -> list[str] | None:
    """%compiler_options der palmrun-Konfiguration dieses Rechners (nur lesen), sonst None."""
    arbeit = Path(os.environ.get("KC_PALM_ARBEIT", "~/dev/_palm_runs")).expanduser()
    cfg = arbeit / f".palm.config.{laufzeit.PALM_KONFIG}"
    if not cfg.is_file():
        return None
    for zeile in cfg.read_text(errors="replace").splitlines():
        if zeile.split(None, 1)[:1] == ["%compiler_options"]:
            return shlex.split(zeile.split(None, 1)[1])
    return None


@unittest.skipUnless(shutil.which("gfortran") and palm_optionen(), "gfortran oder palmrun-Konfiguration fehlt")
class Gfortran(unittest.TestCase):
    def test_korrigierte_schleife_laeuft_mit_negativem_a33(self):
        neu, _ = pq.korrigieren(PROGRAMM, "stg_a33.f90")
        with tempfile.TemporaryDirectory() as t:
            quelle, programm = Path(t) / "stg_a33.f90", Path(t) / "stg_a33"
            quelle.write_text(neu)
            subprocess.run(["gfortran", *palm_optionen(), str(quelle), "-o", str(programm)], check=True,
                           capture_output=True, text=True, cwd=t)
            r = subprocess.run([str(programm)], capture_output=True, text=True, cwd=t, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            werte = {int(k): float(v) for k, v in (z.split() for z in r.stdout.splitlines())}
            for k in (5, 11):                                    # a33 = 1 - a31² - 0,25 < 0
                self.assertEqual(werte[k], 10E-8)
            self.assertAlmostEqual(werte[4], 0.5 ** 0.5, places=12)


# Vergleich alt gegen neu für die Seed-Schleifen (stg_seed_separable_filter, Vorlage docs/intern/palm-stg/stg_vergleich.f90,
# creu 25.12.2026): dieselben Routinen im Wortlaut von PALM 25.10.1, einmal unverändert (Modul seed_alt) und einmal mit
# korrigieren_seed (Modul seed_neu), mit denselben Zufallszahlen und Filtern; Wirbelgrößen L = 3, 30 und 90 Punkte.
SEED_GEMEINSAM = """MODULE gemeinsam
   IMPLICIT NONE
   INTEGER, PARAMETER :: wp = KIND( 1.0D0 ), iwp = KIND( 1 )
   INTEGER(iwp) :: nzb = 0, nzt = 88, nys = 0, nyn = 104, nxl = 0, nxr = 70
   INTEGER(iwp) :: nzb_x_stg = 0, nzt_x_stg = 88, mergp_x, mergp_y, mergp_z
   LOGICAL :: compute_velocity_seeds_local = .TRUE.
   REAL(wp), DIMENSION(:,:), ALLOCATABLE :: rand_yz, rand_xz
END MODULE gemeinsam
"""


def _seed_modul(name: str) -> str:
    def routine(r, i, n, b, mergp, lo, hi, rand):
        kopf = (f" SUBROUTINE stg_generate_seed_{r}( {n}, n_z, {b}, b_z, f_n )\n"
                f"    INTEGER(iwp) :: {i}, {i * 2}, k, kk\n"
                f"    INTEGER(iwp), DIMENSION(nzb:nzt+1) :: {n}, n_z\n"
                f"    REAL(wp), DIMENSION(-{mergp}:{mergp},nzb:nzt+1) :: {b}\n"
                f"    REAL(wp), DIMENSION(-mergp_z:mergp_z,nzb:nzt+1) :: b_z\n"
                f"    REAL(wp), DIMENSION(nzb_x_stg:nzt_x_stg+1,{lo}:{hi}) ::  f_n_l\n"
                f"    REAL(wp), DIMENSION(nzb:nzt+1,{lo}:{hi}) ::  f_n\n"
                f"    REAL(wp), DIMENSION(:,:), ALLOCATABLE ::  rand_it  !< global array of random numbers\n"
                f"    ALLOCATE( rand_it(nzb-mergp_z:nzt+1+mergp_z,-{mergp}+{lo}:{hi}+{mergp}) )\n"
                f"    rand_it = {rand}\n"
                f"    IF ( compute_velocity_seeds_local )  THEN\n       f_n  = 0.0_wp\n")
        return (kopf + _seed_schleife(i, lo, hi, "nzb", "nzt+1", i * 2, n, "f_n", b)
                + "    ELSE\n       f_n_l  = 0.0_wp\n"
                + _seed_schleife(i, lo, hi, "nzb_x_stg", "nzt_x_stg+1", i * 2, n, "f_n_l", b)
                + f"       f_n = f_n_l\n    ENDIF\n    DEALLOCATE( rand_it )\n END SUBROUTINE stg_generate_seed_{r}\n")
    return (f"MODULE {name}\n   USE gemeinsam\n   IMPLICIT NONE\nCONTAINS\n"
            + routine("yz", "j", "n_y", "b_y", "mergp_y", "nys", "nyn", "rand_yz")
            + routine("xz", "i", "n_x", "b_x", "mergp_x", "nxl", "nxr", "rand_xz") + f"END MODULE {name}\n")


SEED_HAUPT = """PROGRAM seed_vergleich
   USE gemeinsam
   USE seed_alt, ONLY: alt_yz => stg_generate_seed_yz, alt_xz => stg_generate_seed_xz
   USE seed_neu, ONLY: neu_yz => stg_generate_seed_yz, neu_xz => stg_generate_seed_xz
   IMPLICIT NONE
   INTEGER(iwp) :: r, l, k, lokal
   INTEGER(iwp), ALLOCATABLE :: n_x(:), n_y(:), n_z(:)
   REAL(wp), ALLOCATABLE :: b_x(:,:), b_y(:,:), b_z(:,:), ay(:,:), ny(:,:), ax(:,:), nx(:,:)
   INTEGER(8) :: c0, c1, c2, cr
   DO  r = 1, 3
      l = MERGE( 3, MERGE( 30, 90, r == 2 ), r == 1 )
      mergp_x = l;  mergp_y = l;  mergp_z = l
      ALLOCATE( n_x(nzb:nzt+1), n_y(nzb:nzt+1), n_z(nzb:nzt+1), b_x(-l:l,nzb:nzt+1), b_y(-l:l,nzb:nzt+1),         &
                b_z(-l:l,nzb:nzt+1), rand_yz(nzb-l:nzt+1+l,nys-l:nyn+l), rand_xz(nzb-l:nzt+1+l,nxl-l:nxr+l),       &
                ay(nzb:nzt+1,nys:nyn), ny(nzb:nzt+1,nys:nyn), ax(nzb:nzt+1,nxl:nxr), nx(nzb:nzt+1,nxl:nxr) )
      CALL RANDOM_NUMBER( rand_yz );  CALL RANDOM_NUMBER( rand_xz )
      CALL RANDOM_NUMBER( b_x );  CALL RANDOM_NUMBER( b_y );  CALL RANDOM_NUMBER( b_z )
      rand_yz = rand_yz - 0.5_wp;  rand_xz = rand_xz - 0.5_wp
      DO  k = nzb, nzt+1
         n_y(k) = MAX( 1, l - k / 9 );  n_x(k) = MAX( 1, l - k / 7 );  n_z(k) = MAX( 1, l - k / 5 )
      ENDDO
      DO  lokal = 0, 1
         compute_velocity_seeds_local = lokal == 1
         CALL SYSTEM_CLOCK( c0, cr )
         CALL alt_yz( n_y, n_z, b_y, b_z, ay );  CALL alt_xz( n_x, n_z, b_x, b_z, ax )
         CALL SYSTEM_CLOCK( c1 )
         CALL neu_yz( n_y, n_z, b_y, b_z, ny );  CALL neu_xz( n_x, n_z, b_x, b_z, nx )
         CALL SYSTEM_CLOCK( c2 )
         WRITE( *, '(2I4,2ES12.4,2ES12.4)' )  l, lokal, MAXVAL( ABS( ay - ny ) ) / MAXVAL( ABS( ay ) ),             &
                MAXVAL( ABS( ax - nx ) ) / MAXVAL( ABS( ax ) ), REAL( c1 - c0, wp ) / cr, REAL( c2 - c1, wp ) / cr
      ENDDO
      DEALLOCATE( n_x, n_y, n_z, b_x, b_y, b_z, rand_yz, rand_xz, ay, ny, ax, nx )
   ENDDO
END PROGRAM seed_vergleich
"""


@unittest.skipUnless(shutil.which("gfortran") and palm_optionen(), "gfortran oder palmrun-Konfiguration fehlt")
class GfortranSeed(unittest.TestCase):
    def test_seed_neu_gleich_alt_bis_auf_rundung(self):
        alt = _seed_modul("seed_alt")
        neu, schon = pq.korrigieren_seed(_seed_modul("seed_neu"), "seed.f90")
        self.assertFalse(schon)
        self.assertEqual(neu.count(pq.MARKE_SEED), 4)
        with tempfile.TemporaryDirectory() as t:
            quelle, programm = Path(t) / "seed.f90", Path(t) / "seed"
            quelle.write_text(SEED_GEMEINSAM + alt + neu + SEED_HAUPT)
            subprocess.run(["gfortran", *palm_optionen(), str(quelle), "-o", str(programm)], check=True,
                           capture_output=True, text=True, cwd=t)
            r = subprocess.run([str(programm)], capture_output=True, text=True, cwd=t, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr)
        zeilen = [z.split() for z in r.stdout.splitlines() if z.strip()]
        self.assertEqual(len(zeilen), 6)                          # L = 3, 30, 90, je lokal und verteilt
        for l, lokal, dy, dx, t_alt, t_neu in zeilen:
            with self.subTest(L=l, lokal=lokal):
                self.assertLessEqual(float(dy), 1e-12)
                self.assertLessEqual(float(dx), 1e-12)


# Kleines Feld wie in PALM: Ränder nach nesting_offl_bc (links u(:,nys:nyn,nxlu-1), v(:,nysv:nyn,nxl-1), rechts
# u und v bei nxr+1, Süden u(:,nys-1,nxlu:nxr), v(:,nysv-1,nxl:nxr), Norden bei nyn+1); Eckpunkte behalten den Startwert.
PROGRAMM_ECKEN = """MODULE ecken
   IMPLICIT NONE
   INTEGER, PARAMETER :: wp = KIND( 1.0D0 )
   INTEGER, PARAMETER :: nzb = 0, nzt = 3, nxl = 0, nxr = 3, nys = 0, nyn = 4
   INTEGER, PARAMETER :: nxlu = nxl + 1, nysv = nys + 1
   LOGICAL :: bc_dirichlet_l = .TRUE., bc_dirichlet_r = .TRUE., bc_dirichlet_s = .TRUE., bc_dirichlet_n = .TRUE.
   REAL(wp), DIMENSION(nzb:nzt+1,nys-1:nyn+1,nxl-1:nxr+1) :: u, v, u_p
CONTAINS
 SUBROUTINE nesting_offl_bc
    INTEGER :: k
    DO  k = nzb, nzt+1
       u(k,nys:nyn,nxlu-1)  = 1.0_wp + k
       v(k,nysv:nyn,nxl-1)  = 2.0_wp + k
       u(k,nys:nyn,nxr+1)   = 3.0_wp + k
       v(k,nysv:nyn,nxr+1)  = 4.0_wp + k
       u(k,nys-1,nxlu:nxr)  = 5.0_wp + k
       v(k,nysv-1,nxl:nxr)  = 6.0_wp + k
       u(k,nyn+1,nxlu:nxr)  = 7.0_wp + k
       v(k,nyn+1,nxl:nxr)   = 8.0_wp + k
    ENDDO
!
!-- Finally, set second time level. This is required to have the same boundary values at
!-- all following RK3 timesteps.
    u_p = u
 END SUBROUTINE nesting_offl_bc
END MODULE ecken
PROGRAM ecken_test
   USE ecken
   IMPLICIT NONE
   u = -99.0_wp
   v = -99.0_wp
   CALL nesting_offl_bc
   WRITE( *, '(A)' )  'u'
   WRITE( *, '(ES25.17)' )  u
   WRITE( *, '(A)' )  'v'
   WRITE( *, '(ES25.17)' )  v
END PROGRAM ecken_test
"""


@unittest.skipUnless(shutil.which("gfortran") and palm_optionen(), "gfortran oder palmrun-Konfiguration fehlt")
class GfortranEcken(unittest.TestCase):
    """Alle acht u- und v-Eckbereiche tragen nach der Korrektur den aktuellen Randwind, nicht den Startwert."""

    def lauf(self, text: str):
        import numpy as np
        with tempfile.TemporaryDirectory() as t:
            quelle, programm = Path(t) / "ecken.f90", Path(t) / "ecken"
            quelle.write_text(text)
            subprocess.run(["gfortran", *palm_optionen(), str(quelle), "-o", str(programm)], check=True,
                           capture_output=True, text=True, cwd=t)
            r = subprocess.run([str(programm)], capture_output=True, text=True, cwd=t, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        teile = r.stdout.split("v\n")
        form = (6, 7, 5)                                     # i, j, k (Fortran-Reihenfolge rückwärts)
        u = np.array([float(x) for x in teile[0].split()[1:]]).reshape(form)
        v = np.array([float(x) for x in teile[1].split()]).reshape(form)
        return u, v      # Index [i+1, j+1, k]

    def test_alle_eckbereiche_mit_randwind(self):
        korr, schon = pq.korrigieren_ecken(PROGRAMM_ECKEN, "ecken.f90")
        self.assertFalse(schon)
        u0, v0 = self.lauf(PROGRAMM_ECKEN)
        u, v = self.lauf(korr)
        nxl, nxr, nys, nyn, nxlu, nysv = 0, 3, 0, 4, 1, 1
        U = lambda f, j, i: f[i + 1, j + 1, :]                # noqa: E731
        k = __import__("numpy").arange(5)
        ecken = {   # Bereich: (Feld, Punkte, erwarteter Randwind je Höhe)
            "u Südwest": ("u", [(nys - 1, nxl), (nys - 1, nxl - 1)], 5.0 + k),
            "u Südost": ("u", [(nys - 1, nxr + 1)], 5.0 + k),
            "u Nordwest": ("u", [(nyn + 1, nxl), (nyn + 1, nxl - 1)], 7.0 + k),
            "u Nordost": ("u", [(nyn + 1, nxr + 1)], 7.0 + k),
            "v Südwest": ("v", [(nys, nxl - 1), (nys - 1, nxl - 1)], 2.0 + k),
            "v Südost": ("v", [(nys, nxr + 1), (nys - 1, nxr + 1)], 4.0 + k),
            "v Nordwest": ("v", [(nyn + 1, nxl - 1)], 8.0 + k),
            "v Nordost": ("v", [(nyn + 1, nxr + 1)], 8.0 + k),
        }
        self.assertEqual(len(ecken), 8)
        for name, (feld, punkte, soll) in ecken.items():
            vorher, nachher = (u0, u) if feld == "u" else (v0, v)
            for j, i in punkte:
                with self.subTest(bereich=name, j=j, i=i):
                    self.assertTrue((U(vorher, j, i) == -99.0).all())          # ohne Korrektur Startwert
                    self.assertEqual(list(U(nachher, j, i)), list(soll))
        # Außerhalb der Eckpunkte ändert der Block nichts
        for feld, nachher, vorher in (("u", u, u0), ("v", v, v0)):
            maske = __import__("numpy").ones_like(nachher, dtype=bool)
            for f, punkte, _ in ecken.values():
                for j, i in punkte if f == feld else ():
                    maske[i + 1, j + 1, :] = False
            self.assertTrue((nachher[maske] == vorher[maske]).all(), feld)


class PatchDatei(unittest.TestCase):
    """Teil D1 (creu 25.12.2026): install/patches/palm_25.10.1_klimacheck.patch entspricht palm_quelltext.KORREKTUREN,
    erzeugt mit scripts/palm_patch_erzeugen.py gegen die unveränderten Quellen von PALM 25.10.1."""

    def test_patch_entspricht_dem_code(self):
        import importlib.util
        repo = Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location("palm_patch_erzeugen", repo / "scripts" / "palm_patch_erzeugen.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        datei = repo / "install" / "patches" / "palm_25.10.1_klimacheck.patch"
        text = datei.read_text(encoding="utf-8", errors="surrogateescape")
        for k in pq.KORREKTUREN:
            self.assertIn(f"  {k['grund']} ({k['datei']})", text)
        self.assertEqual(len(pq.KORREKTUREN), 6)
        if not (mod.QUELLBAUM / mod.UNTERORDNER).is_dir():
            self.skipTest(f"PALM-Quelltext 25.10.1 fehlt ({mod.QUELLBAUM}); Patch nicht gegen den Code geprüft")
        self.assertEqual(text, mod.patch_text(mod.QUELLBAUM))


if __name__ == "__main__":
    unittest.main()
