"""Zulassung: reine Budgetprüfungen, keine Modell-, Speicherlast- oder Abbruchtests (Warteschlange: web/tests/test_batch.py)."""
import json
import multiprocessing
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from klimacheck_core import ressourcen as r

def bild(eintraege=(),grenzen=None):
    return {"physische_kerne":24,"belegte_kerne":sum(e["kerne"] for e in eintraege),
            "ram_gesamt":96*r.GIB,"ram_verfuegbar":70*r.GIB,
            "ram_offen_reserviert":sum(e["ram"] for e in eintraege),
            "ram_reserve_laufend":max((e.get("reserve",0) for e in eintraege),default=0)}

def konkurrierender_start(ordner,nummer,fertig,ergebnis):
    p=r.Planer(ordner,r.Grenzen(8,2*r.GIB),aufnehmen=bild)
    ergebnis.put(p.reservieren(str(nummer),4,str(nummer))["startbar"])
    fertig.wait(15)

class Ressourcen(unittest.TestCase):
    def test_physisch_minus_zwei_und_reale_available_reserve(self):
        info=r.zulassung(bild(),r.Grenzen(),8)
        self.assertEqual(info["kerne_budget"],24)   # alle physischen Kerne, ohne Abzug (creu 27.12.2026)
        self.assertEqual(info["ram_reserve"],14*r.GIB)  # 20 % von wirklich verfügbaren 70 GiB.
        self.assertTrue(info["startbar"])
        self.assertTrue(r.zulassung(dict(bild(),belegte_kerne=16),r.Grenzen(),8)["startbar"])
        self.assertFalse(r.zulassung(dict(bild(),belegte_kerne=17),r.Grenzen(),8)["startbar"])
        self.assertFalse(r.zulassung(dict(bild(),ram_verfuegbar=19*r.GIB),r.Grenzen(),8)["startbar"])
        self.assertFalse(r.zulassung(dict(bild(),ram_offen_reserviert=60*r.GIB),r.Grenzen(),8)["startbar"])

    def test_reserve_nicht_schrittweise_aufzehren(self):
        b=dict(bild(),ram_verfuegbar=30*r.GIB,ram_reserve_laufend=14*r.GIB)
        self.assertEqual(r.zulassung(b,r.Grenzen(),8)["ram_reserve"],14*r.GIB)
        self.assertTrue(r.zulassung(b,r.Grenzen(),8)["startbar"])
        self.assertFalse(r.zulassung(dict(b,ram_verfuegbar=29*r.GIB),r.Grenzen(),8)["startbar"])

    def test_unmoegliche_anforderung(self):
        # Kernregel creu 27.12.2026: abgelehnt wird nur, wer mehr Kerne verlangt, als der Rechner hat (Regel vom 18.11.:
        # schon 8 von 8 Kernen wurden abgelehnt).
        self.assertTrue(r.zulassung(dict(bild(),physische_kerne=8,belegte_kerne=0),r.Grenzen(),8)["startbar"])
        with self.assertRaisesRegex(ValueError,"höchstens 8"):
            r.zulassung(dict(bild(),physische_kerne=8),r.Grenzen(),9)
        with self.assertRaisesRegex(ValueError,"höchstens 6"):  # KC_RECHNER_KERNE bleibt feste Obergrenze
            r.zulassung(dict(bild(),physische_kerne=8,belegte_kerne=0),r.Grenzen(6),8)
        with self.assertRaises(ValueError):
            r.zulassung(dict(bild(),ram_gesamt=4*r.GIB),r.Grenzen(),4)
        for n in (0,-1,2.5,True):
            with self.subTest(n=n),self.assertRaises(ValueError):
                r.zulassung(bild(),r.Grenzen(),n)

    def test_einzellauf_mit_allen_kernen_zweiter_wartet(self):
        """laufzeit.kerne() auf 4, 8, 16, 32 gleichen Kernen und auf 8 P- plus 16 E-Kernen (creu 27.12.2026)."""
        from klimacheck_core import laufzeit
        for p_kerne,e_kerne in ((4,0),(8,0),(16,0),(32,0),(8,16)):
            with self.subTest(p=p_kerne,e=e_kerne),tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                sysfs=Path(tmp)
                for c in range(p_kerne+e_kerne):
                    t=sysfs/"system"/"cpu"/f"cpu{c}"/"topology"
                    t.mkdir(parents=True)
                    (t/"physical_package_id").write_text("0\n")
                    (t/"core_id").write_text(f"{c}\n")
                (sysfs/"system"/"cpu"/"online").write_text(f"0-{p_kerne+e_kerne-1}\n")
                if e_kerne:
                    (sysfs/"cpu_core").mkdir()
                    (sysfs/"cpu_core"/"cpus").write_text(f"0-{p_kerne-1}\n")
                with mock.patch.dict("os.environ",{"KC_KERNE":""}):
                    n=laufzeit.kerne(sysfs=sysfs)
                self.assertEqual(n,p_kerne)
                b=dict(bild(),physische_kerne=p_kerne+e_kerne,belegte_kerne=0)
                info=r.zulassung(b,r.Grenzen(),n)
                self.assertTrue(info["startbar"],info["hinweis"])
                self.assertEqual(info["kerne_einzellauf"],p_kerne+e_kerne)
                self.assertEqual(info["kerne_budget"],p_kerne+e_kerne)
                zweiter=r.zulassung(dict(b,belegte_kerne=n),r.Grenzen(),n)
                if 2*n>p_kerne+e_kerne:
                    self.assertFalse(zweiter["startbar"])
                    self.assertEqual([g["code"] for g in zweiter["reasons"]],["msg.run.wait_cores"])
                else:                                          # 8+8 passt auf 24 Kerne, 17+8 nicht
                    self.assertTrue(zweiter["startbar"])
                    self.assertFalse(r.zulassung(dict(b,belegte_kerne=17),r.Grenzen(),n)["startbar"])

    def test_hyperthreads_zaehlen_nicht_doppelt(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            root=Path(tmp)
            for cpu,kern in ((0,0),(1,0),(2,1),(3,1),(4,2)):
                p=root/f"cpu{cpu}"/"topology";p.mkdir(parents=True)
                (p/"physical_package_id").write_text("0");(p/"core_id").write_text(str(kern))
            self.assertEqual(r.physische_kerne(root,{0,1,2,3,4}),[[0,1],[2,3],[4]])

    def test_bloecke_gegen_handrechnung(self):
        meta={"zellen":[2,3,4],"puffer":{"treiber":{"gebaeude_zellen":0}}}
        d=r.speicherbedarf(meta,1)
        self.assertEqual(d["bytes"],202266624)
        self.assertEqual(sum(d["bloecke_bytes"].values()),134844416)
        self.assertIn("Angenommene",d["grundlage"])
        with self.assertRaises(ValueError):
            r.speicherbedarf({},1)

    def test_mpi_hilfsthreads_und_pss(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            root=Path(tmp)
            (root/"meminfo").write_text(f"MemTotal: {96*1024**2} kB\nMemAvailable: {70*1024**2} kB\n")
            for pid in (1,2,3):
                p=root/str(pid);p.mkdir()
                (p/"stat").write_text(f"{pid} (palm) R 0 {200 if pid==3 else 99} 0")
                (p/"comm").write_text("palm")
                (p/"status").write_text("Threads: 3\n")
                (p/"smaps_rollup").write_text(f"Pss: {6*1024**2} kB\n")
            e={"id":"verwaltet","kerne":8,"ram":16*r.GIB,"gruppe":200,"reserve":14*r.GIB}
            with mock.patch.object(r,"physische_kerne",return_value=[[i] for i in range(24)]):
                info=r.momentaufnahme([e],r.Grenzen(),root)
            self.assertEqual(info["belegte_kerne"],10)
            self.assertEqual(info["ram_offen_reserviert"],10*r.GIB)
            self.assertEqual(info["ram_reserve_laufend"],14*r.GIB)

    def test_palm_raenge_in_eigener_gruppe_zaehlen_zur_sitzung(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            root=Path(tmp)
            (root/"meminfo").write_text(f"MemTotal: {96*1024**2} kB\nMemAvailable: {70*1024**2} kB\n")
            for pid in range(10,18):                      # 8 Ränge, je eigene Gruppe, Sitzung des Laufprozesses 200
                p=root/str(pid);p.mkdir()
                (p/"stat").write_text(f"{pid} (palm) R 1 {pid} 200")
                (p/"comm").write_text("palm")
                (p/"smaps_rollup").write_text(f"Pss: {1024**2} kB\n")
            e={"id":"lauf","kerne":8,"ram":16*r.GIB,"gruppe":200,"reserve":14*r.GIB}
            with mock.patch.object(r,"physische_kerne",return_value=[[i] for i in range(24)]):
                info=r.momentaufnahme([e],r.Grenzen(),root)
            self.assertEqual(info["belegte_kerne"],8)
            self.assertEqual(info["ram_offen_reserviert"],8*r.GIB)

    def test_atomare_reservierung_mehrerer_prozesse(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            ctx=multiprocessing.get_context("fork");fertig,q=ctx.Event(),ctx.Queue()
            kinder=[ctx.Process(target=konkurrierender_start,args=(tmp,i,fertig,q)) for i in range(6)]
            try:
                for p in kinder:p.start()
                self.assertEqual(sum(q.get(timeout=10) for _ in kinder),2)
                e=json.loads((Path(tmp)/"reservierungen.json").read_text())
                self.assertEqual(sum(x["kerne"] for x in e),8)
            finally:
                fertig.set()
                for p in kinder:p.join(10)

    def test_pid_wiederverwendung_und_weiterlaufende_sitzung(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            p=r.Planer(tmp,aufnehmen=bild);p.reservieren("alt",8,"alt")
            datei=Path(tmp)/"reservierungen.json";e=json.loads(datei.read_text())[0]
            e.update(start="falsche-startzeit",gruppe=8877);datei.write_text(json.dumps([e]))
            with mock.patch.object(r,"_prozesse",return_value=iter([(Path("/proc/123"),123,8877)])):
                self.assertFalse(p.reservieren("neu",17,"neu")["startbar"])   # 8+17 > 24 (alle Kerne, 27.12.2026)
            with mock.patch.object(r,"_prozesse",return_value=iter([])):
                self.assertTrue(p.reservieren("neu",17,"neu")["startbar"])

    def test_doppelter_lauf_und_defekte_tabelle(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            p=r.Planer(tmp,aufnehmen=bild);p.reservieren("fall",8,"eins")
            with self.assertRaises(ValueError):p.reservieren("fall",8,"zwei")
            (Path(tmp)/"reservierungen.json").write_text("kaputt")
            with self.assertRaises(ValueError):p.reservieren("zweiter",8,"drei")

    def test_palmrun_prozesszahl(self):
        self.assertEqual(r.kernanforderung('-c test -X 8'),8)
        for text in ('-c test','-X','-X 0','-X -2','-X 4 -X 8'):
            with self.subTest(text=text),self.assertRaises(ValueError):r.kernanforderung(text)

if __name__=="__main__":unittest.main()
