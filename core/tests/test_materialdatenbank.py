"""Materialextraktion: Quellwerte, Schichtidentitaeten und aktuelle Adaptertreue.

Golden-Zahlen aus den angegebenen PALM-/Projektquellen, keine Modellvalidierung.
Diese Tests greifen nicht selbst auf Installationen oder Projektdaten zu.
"""
import json
import copy
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO/"scripts"))
import materialdatenbank_extrahieren as extraction


class Materialdatenbank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=json.loads((REPO/"core/klimacheck_core/materialdatenbank.json").read_text())
        cls.entries=cls.db["eintraege"]

    def value(self, ident, key):
        return self.entries[ident]["eigenschaften"][key]["wert"]

    def test_palm_originalwerte(self):
        # PALM 25.10.1 land_surface_model_mod.f90:499 (coarse), 516 (paving stones).
        self.assertEqual(self.value("palm:soil_pars:1","vg_alpha"),3.83)
        self.assertEqual(self.value("palm:soil_pars:1","wassergehalt_gesaettigt"),.403)
        self.assertEqual(self.value("palm:soil_pars:1","hydraulische_leitfaehigkeit"),6.94e-6)
        self.assertEqual(self.value("palm:water_pars:4","temperatur"),283.)

    def test_echte_lsm_schichten_statt_alter_tabellenbeschriftung(self):
        # Original dz_soil_default:213; Summe von acht expliziten Dicken.
        d=self.db["regeln"]["palm_bodengitter"]["dicken_m"]
        self.assertEqual(d,[.01,.02,.04,.06,.14,.26,.54,1.86])
        self.assertAlmostEqual(sum(d),2.93)
        stack=self.entries["palm:belagaufbau:5"]["schichten"]
        self.assertAlmostEqual(stack[3]["oben_m"],.07)
        self.assertAlmostEqual(stack[3]["dicke_m"],.06)
        self.assertIsNone(stack[-1]["material_ref"])  # Bodenvorgabe, kein Stoff lambda=9999999.9

    def test_projektkorrektur_und_ursprung_bleiben_erhalten(self):
        # material_quellen.csv: korrigierter Default-Plaster, rho=1350, c=1000, lambda=.56.
        mat=self.entries["envimet:MATERIAL:–"]["eigenschaften"]
        self.assertEqual(mat["dichte"]["wert"],1350.)
        self.assertEqual(mat["waermeleitfaehigkeit"]["wert"],.56)
        self.assertEqual(mat["volumetrische_waermekapazitaet"]["wert"],1350000.)
        self.assertTrue(mat["dichte"]["vorherige_angaben"])
        self.assertTrue(any("material_quellen.csv" in b["quelle"] for b in mat["dichte"]["belege"]))

    def test_aufbau_waermewiderstand_beim_halbieren_erhalten(self):
        # Bestehende 3->4-Regel muss Widerstand und Waermespeicher identisch erhalten.
        found=0
        for rec in self.entries.values():
            a=rec.get("adapter_aufgeloest",{})
            if a.get("klasse")!="WALL":continue
            old=a["schichten_envimet"];new=a["palm"]["schichten"]
            self.assertEqual(len(old),3);self.assertEqual(len(new),4)
            self.assertAlmostEqual(sum(x["dicke"]/x["lambda"] for x in old),sum(x["dicke"]/x["lambda"] for x in new))
            self.assertAlmostEqual(sum(x["dicke"]*x["rho_c"] for x in old),sum(x["dicke"]*x["rho_c"] for x in new))
            found+=1
        self.assertGreater(found,0)

    def test_baum_modifikationen_mit_default_als_vorherige_angabe(self):
        # baumbibliothek: Tilia cordata LAI 3.64; palm_csd-Vorgabe 3.0 bleibt nachweisbar.
        lai=self.entries["pflanze:palm:Tilia"]["eigenschaften"]["lai"]
        self.assertEqual(lai["wert"],3.64)
        self.assertEqual(lai["vorherige_angaben"][0]["wert"],3.)

    def test_granit_bleibt_pflaster_mit_expliziter_albedoannahme(self):
        for name in ["granit_fahrbahn","granit_parktasche"]:
            rec=self.entries["klimacheck:oberflaeche:"+name]
            self.assertEqual(rec["zuordnungen"]["pavement_type"],5)
            self.assertEqual(rec["eigenschaften"]["albedo"]["wert"],.22)
            self.assertEqual(rec["referenzen"]["aufbau"],"palm:belagaufbau:5")

    def test_solweig_referenz_und_port_sind_erkennbar(self):
        self.assertEqual(self.value("solweig:umep:1","albedo"),.18)
        self.assertEqual(self.value("solweig:processing:Concrete_wall","waermeleitfaehigkeit"),1.7)
        self.assertEqual(self.value("solweig:port:Concrete_wall","waermeleitfaehigkeit"),1.7)
        self.assertIsNone(self.value("solweig:processing:Dark_asphalt","spezifische_waermekapazitaet"))

    def test_greening_substrat_und_effektive_legacy_daemmung(self):
        # GREENING/–: drei Substratschichten zu 5 cm; Pflanzenreferenz bleibt erhalten.
        green=self.entries["envimet:GREENING:–"]
        self.assertAlmostEqual(sum(l["dicke_m"] for l in green["schichten"]),.15)
        self.assertEqual(green["referenzen"]["pflanze"],"envimet:PLANT:–")
        # Legacy-Daemmung ist R=0.08/0.07, keine weitere gespeicherte Materialschicht.
        rec=self.entries["legacy:reduzierter_aufbau:beton:1"]
        self.assertAlmostEqual(rec["eigenschaften"]["waermewiderstand"]["wert"],.08/.07)
        self.assertEqual(len(rec["schichten"]),1)

    def test_nicht_verwendeter_nullwert_ist_keine_bodenleitfaehigkeit(self):
        rec=self.entries["envimet:SOIL:–"]
        self.assertIsNone(rec["eigenschaften"]["waermeleitfaehigkeit"]["wert"])
        self.assertEqual(rec["quellparameter"]["waerme_lf"]["wert"],0.)

    def test_schichtreferenzen_und_herkunft(self):
        self.assertFalse(extraction.check_database(type("DB",(),{"records":self.entries})()))
        for rec in self.entries.values():
            self.assertIn(rec["kategorie"],json.loads((REPO/"spec/materialdatenbank.schema.json").read_text())["properties"]["eintraege"]["additionalProperties"]["properties"]["kategorie"]["enum"])
            for prop in list(rec["eigenschaften"].values())+list(rec["quellparameter"].values()):
                for ev in prop["belege"]:
                    self.assertIn(ev["quelle"],self.db["quellen"])
                    self.assertGreater(ev["zeile"],0)

    def test_pflanzenprofile_haben_getrennte_wurzel_und_blattgeometrie(self):
        plants=[p for p in self.entries.values() if p.get("blattprofil_1d")]
        self.assertTrue(plants)
        for p in plants:
            self.assertEqual(len(p["blattprofil_1d"]),10)
            self.assertAlmostEqual(sum(x["dicke_m"] for x in p["blattprofil_1d"]),p["eigenschaften"]["hoehe"]["wert"])
            self.assertAlmostEqual(sum(x["dicke_m"]*x["lad_m2_m3"] for x in p["blattprofil_1d"]),p["eigenschaften"]["lai_profil_unskaliert"]["wert"])


class Leseregeln(unittest.TestCase):
    def test_hydraulik_umrechnung_und_unbekannte_einheit(self):
        converted, reason=extraction.env_normalisiert("hydro_lf",250,"10⁻⁶ m/s")
        self.assertIsNone(reason)
        self.assertAlmostEqual(converted[0],0.00025)
        converted, reason=extraction.env_normalisiert("hydro_lf",0.00025,"m/s")
        self.assertIsNone(reason)
        self.assertAlmostEqual(converted[0],0.00025)
        self.assertIsNone(extraction.env_normalisiert("hydro_lf",250,None)[0])
        db=extraction.Database()
        rec=db.record("test","boden","Test",zuordnungen={"envimet_klasse":"SOIL"})
        extraction.env_put(db,rec,"hydro_lf",250,{"quelle":"fixture","zeile":1},"Original",unit="unbekannt")
        self.assertNotIn("hydraulische_leitfaehigkeit",rec["eigenschaften"])
        self.assertEqual(rec["quellparameter"]["hydro_lf"]["wert"],250)

    def test_vorwerte_werden_korrigiert_rohwerte_bleiben(self):
        db=extraction.Database()
        rec=db.record("test","boden","Test",zuordnungen={"envimet_klasse":"SOIL"})
        ev={"quelle":"fixture","zeile":1}
        db.put(rec,"hydro_lf",250,ev,"10⁻⁶ m/s",raw=True)
        db.put(rec,"hydraulische_leitfaehigkeit",250,ev,"m/s")
        db.put(rec,"hydraulische_leitfaehigkeit",0.00025,{"quelle":"fixture","zeile":2},"m/s")
        original=copy.deepcopy(rec["quellparameter"])
        changes=extraction.prepare_database(db)
        self.assertEqual(len(changes),1)
        prop=rec["eigenschaften"]["hydraulische_leitfaehigkeit"]
        self.assertAlmostEqual(prop["vorherige_angaben"][0]["wert"],0.00025)
        self.assertEqual(rec["quellparameter"]["hydro_lf"]["wert"],original["hydro_lf"]["wert"])
        self.assertFalse(extraction.prepare_database(db))  # wiederholbar ohne doppelte Skalierung
        self.assertFalse(extraction.check_database(db))
        prop["vorherige_angaben"][0]["wert"]=250
        self.assertTrue(any("Skalierung" in x for x in extraction.check_database(db)))

    def test_schichtdicke_hat_eigenen_beleg(self):
        db=extraction.Database()
        rec=db.record("wall","aufbau","Wand",zuordnungen={"envimet_klasse":"WALL"})
        db.put(rec,"Materials","A,B",{"quelle":"fixture","zeile":10},"Material-IDs",raw=True)
        db.put(rec,"ThicknessLayers","0.1,0.2",{"quelle":"fixture","zeile":11},"m pro Schicht",raw=True)
        extraction.build_env_stacks(db)
        first,second=rec["schichten"]
        self.assertEqual(first["belege_material"][0]["zeile"],10)
        self.assertEqual(first["belege_dicke"][0]["zeile"],11)
        self.assertAlmostEqual(second["oben_m"],0.1)
        self.assertIn("Summe",second["ableitung_oben"])

    def test_variante_nur_mit_geklaerter_einheit(self):
        db=extraction.Database()
        rec=db.record("envimet:PLANT3D:X:variante:2","pflanze_3d","Variante",zuordnungen={"envimet_klasse":"PLANT3D"})
        for i,(key,value,unit) in enumerate([("Height",3.02,"m"),("Albedo",0.18,"–"),("RAD-Profile","0.1,0.1","relativ oder m²/m³*"),("LAD-Profile","3D sparse LAD: siehe LAD_3D","m²/m³")],1):
            db.put(rec,key,value,{"quelle":"fixture","zeile":i},unit,raw=True)
        extraction.prepare_database(db)
        self.assertAlmostEqual(rec["eigenschaften"]["hoehe"]["wert"],3.02)
        self.assertAlmostEqual(rec["eigenschaften"]["albedo"]["wert"],0.18)
        self.assertNotIn("rad",rec["eigenschaften"])
        self.assertNotIn("lad",rec["eigenschaften"])
        self.assertIn("RAD-Profile",rec["normalisierung_offen"])
        self.assertIn("LAD-Profile",rec["normalisierung_offen"])

    def test_bestand_hat_erklaerte_nullwerte_und_literaturstatus(self):
        data=json.loads((REPO/"core/klimacheck_core/materialdatenbank.json").read_text())
        for rec in data["eintraege"].values():
            for group in ["eigenschaften","quellparameter"]:
                for prop in rec[group].values():
                    self.assertIn("literaturpruefung",prop)
                    if prop["wert"] is None:self.assertTrue(prop["fehlgrund"])
        variant=data["eintraege"]["envimet:PLANT3D:–:variante:2"]
        self.assertAlmostEqual(variant["eigenschaften"]["hoehe"]["wert"],3.02)
        self.assertIn("auswahl_offen",variant)

    def test_kennung_mit_fuehrenden_nullen_bleibt_text(self):
        db=extraction.Database();rec=db.record("test","material","Test")
        db.put(rec,"SimplePlantID","000000",{"quelle":"fixture","zeile":1},"Kennung",raw=True)
        self.assertEqual(rec["quellparameter"]["SimplePlantID"]["wert"],"000000")

    def test_fortran_spaltenreihenfolge_und_kommentar(self):
        text="REAL(wp) :: x = RESHAPE( (/ 1.0_wp, 2.0_wp, & ! 99.0_wp Kommentar\n3.0_wp, 4.0_wp /), (/ 2, 2 /) )"
        rows,line=extraction.tabelle(text,"x")
        self.assertEqual(rows,[[1.,2.],[3.,4.]])
        self.assertEqual(line,1)

    def test_json_zeile_bei_wiederholtem_schluessel(self):
        lines=extraction.json_lines('{\n"a": {"wert":1},\n"b": {"wert":2}\n}')
        self.assertEqual(lines["/a/wert"],2)
        self.assertEqual(lines["/b/wert"],3)

    def test_pflanzenvarianten_nicht_weggeworfen(self):
        db=json.loads((REPO/"core/klimacheck_core/materialdatenbank.json").read_text())
        self.assertIn("envimet:PLANT3D:–:variante:2",db["eintraege"])
        self.assertIn("auswahl_offen",db["eintraege"]["envimet:PLANT3D:–"])


if __name__=="__main__":unittest.main()
