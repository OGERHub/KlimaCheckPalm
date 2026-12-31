"""Materialdatenbank: Quellwerte, Schichtidentitaeten und Wächter.

Golden-Zahlen aus den angegebenen PALM-/Projektquellen, keine Modellvalidierung.
Diese Tests greifen nicht selbst auf Installationen oder Projektdaten zu.
"""
import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO/"scripts"))
sys.path.insert(0, str(REPO/"core"))
from klimacheck_core import materialbestand as mb

OFFEN = json.loads((REPO/"core/klimacheck_core/materialdatenbank.json").read_text())
GESAMT = OFFEN


class Materialdatenbank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=GESAMT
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

    def test_baum_modifikationen_mit_default_als_vorherige_angabe(self):
        # baumbibliothek: Tilia cordata LAI 3.64; palm_csd-Vorgabe 3.0 bleibt nachweisbar.
        lai=self.entries["pflanze:palm:Tilia"]["eigenschaften"]["lai"]
        self.assertEqual(lai["wert"],3.64)
        self.assertEqual(lai["vorherige_angaben"][0]["wert"],3.)

    def test_granit_bleibt_pflaster_mit_expliziter_albedoannahme(self):
        for name, soll in [("granit_fahrbahn", .28), ("granit_parktasche", .22)]:
            rec=self.entries["klimacheck:oberflaeche:"+name]
            self.assertEqual(rec["zuordnungen"]["pavement_type"],5)
            self.assertEqual(rec["eigenschaften"]["albedo"]["wert"],soll)
            self.assertEqual(rec["referenzen"]["aufbau"],"palm:belagaufbau:5")

    def test_solweig_referenz_und_port_sind_erkennbar(self):
        self.assertEqual(self.value("solweig:umep:1","albedo"),.18)
        self.assertEqual(self.value("solweig:processing:Concrete_wall","waermeleitfaehigkeit"),1.7)
        self.assertEqual(self.value("solweig:port:Concrete_wall","waermeleitfaehigkeit"),1.7)
        self.assertIsNone(self.value("solweig:processing:Dark_asphalt","spezifische_waermekapazitaet"))

    def test_keine_envimet_eintraege_quellen_oder_werte(self):
        text=(REPO/"core/klimacheck_core/materialdatenbank.json").read_text()
        self.assertEqual(OFFEN.get("teil"),"offen")
        self.assertFalse([k for k in OFFEN["eintraege"] if k.startswith("envimet:")])
        self.assertNotRegex(text,r"envimet:[A-Z0-9]+:")
        self.assertNotIn(".edb",text)
        self.assertNotIn("Ausgangswert ",text.replace("Ausgangswerte",""))
        self.assertFalse([k for k in OFFEN["quellen"] if mb.ENVI_QUELLEN.search(k)])
        self.assertNotIn("envimet:",(REPO/"docs/materialdatenbank.md").read_text())

    def test_belege_haben_quellen(self):
        for rec in OFFEN["eintraege"].values():
            for ev in mb._alle_belege(rec):
                if ev.get("quelle"):self.assertIn(ev["quelle"],OFFEN["quellen"])

    def test_vorrang_ohne_envimet(self):
        self.assertNotIn("envimet",mb.VORRANG)
        self.assertLess(mb.vorrang("palm:a"),mb.vorrang("material:a"))
        self.assertEqual(mb.vorrang("envimet:X"),len(mb.VORRANG))
        for name in ("ist_envimet","ohne_envimet","LOKALE_REGELN"):
            self.assertFalse(hasattr(mb,name),name)

    def test_waechter_kein_envimet_in_der_datenbank(self):
        # Nachauftrag J2 (23.12.2026): weder Kennungen noch Namen noch Verweise auf ENVI-met-Skripte.
        text=(REPO/"core/klimacheck_core/materialdatenbank.json").read_text(encoding="utf-8")
        self.assertNotIn("envimet",text.lower())
        self.assertNotIn("envi-met",text.lower())

    def test_belege_ohne_projektlisten(self):
        # Belege nennen die Originalquelle direkt (Literaturschlüssel in literatur.bib), nicht mehr die Projektlisten.
        text=(REPO/"core/klimacheck_core/materialdatenbank.json").read_text(encoding="utf-8")
        self.assertNotIn("projektlisten",text)
        self.assertNotIn("material_quellen.csv",text)
        self.assertNotIn("pflanzen_zuordnung.csv",text)

    def test_literaturbelege_zeigen_auf_kopfzeile_ihres_schluessels(self):
        # Nachauftrag K3: jede Belegzeile in literatur.bib ist die Kopfzeile genau des genannten Schlüssels.
        import hashlib
        pfad=REPO/"docs/literatur/literatur.bib";bib=pfad.read_text(encoding="utf-8").splitlines()
        def belege(o):
            if isinstance(o,dict):
                if o.get("quelle")=="repository:docs/literatur/literatur.bib":yield o
                for v in o.values():yield from belege(v)
            elif isinstance(o,list):
                for v in o:yield from belege(v)
        alle=list(belege({k:OFFEN[k] for k in ("eintraege","regeln","befunde")}))
        self.assertGreater(len(alle),300)
        for b in alle:
            self.assertLessEqual(b["zeile"],len(bib))
            m=re.match(r"^@\w+\{([^,]+),$",bib[b["zeile"]-1])
            self.assertTrue(m,(b["zeile"],b["literatur"][:60]))
            self.assertEqual(m.group(1),b["schluessel"])
            self.assertIn(b["schluessel"],b["literatur"])
        self.assertEqual(OFFEN["quellen"]["repository:docs/literatur/literatur.bib"]["sha256"],
                         hashlib.sha256(pfad.read_bytes()).hexdigest())

    def test_alle_eintraege_bestehen_die_editorpruefung(self):
        from klimacheck_core import materialprofile
        fehler={}
        for k,rec in OFFEN["eintraege"].items():
            # wie der Editor (materialeditor.systembestand): Typ aus materialprofile.editor_typ
            r=dict(rec,editor_typ=materialprofile.editor_typ(rec))
            try:materialprofile.pruefe_eintrag(r)
            except ValueError as e:fehler[k]=str(e)
        self.assertEqual(fehler,{})

    def test_palm_vorgabe_null_nur_unveraendert_zugelassen(self):
        # palm:gruensubstrat:7 vg_alpha = 0 aus urban_surface_mod.f90 (PALM-Vorgabe) besteht; derselbe Wert in einem
        # Nutzereintrag oder als bearbeiteter Eintrag wird abgewiesen (Nachauftrag K1).
        from klimacheck_core import materialprofile
        import copy
        rec=self.entries["palm:gruensubstrat:7"];self.assertEqual(rec["eigenschaften"]["vg_alpha"]["wert"],0.0)
        materialprofile.pruefe_eintrag(dict(rec,editor_typ=materialprofile.editor_typ(rec)))
        nutzer=copy.deepcopy(dict(rec,id="nutzer:substrat",editor_typ=materialprofile.editor_typ(rec)))
        with self.assertRaisesRegex(ValueError,"positive:alpha_vangenuchten"):materialprofile.pruefe_eintrag(nutzer)
        bearbeitet=copy.deepcopy(dict(rec,editor_typ=materialprofile.editor_typ(rec)))
        bearbeitet["eigenschaften"]["vg_alpha"]["status"]="eigene_Angabe"
        with self.assertRaisesRegex(ValueError,"positive:alpha_vangenuchten"):materialprofile.pruefe_eintrag(bearbeitet)
        ohne_palm=copy.deepcopy(dict(rec,editor_typ=materialprofile.editor_typ(rec)))
        ohne_palm["eigenschaften"]["vg_alpha"]["belege"]=[{"quelle":"repository:x.py","zeile":1}]
        with self.assertRaisesRegex(ValueError,"positive:alpha_vangenuchten"):materialprofile.pruefe_eintrag(ohne_palm)

    def test_aussenwand_wdvs_belege_je_schicht(self):
        s=self.entries["aufbau:schule_buero_aussenwand_wdvs"]["schichten"]
        self.assertEqual([x["dicke_m"] for x in s],[.01,.12,.18])
        dicke=[{b["schluessel"] for b in x["belege_dicke"]} for x in s]
        self.assertEqual(dicke,[{"gima_haftmoertel_klar_leicht"},{"eickehennig_aussenwaende","gmodg_anlage2"},
                                {"eickehennig_aussenwaende"}])
        for x in s:
            self.assertIn("[pfafferott2021]",x["belege_material"][0]["literatur"])
        self.assertEqual(s[0]["belege_dicke"][0]["datenstatus"],"projektannahme")
        putz=s[0]["belege_dicke"][0]["literatur"]
        self.assertTrue(putz.startswith("Projektannahme: gerundeter Modellwert 0,01 m"))
        for teil in ("zusammen 5–9 mm","zusammen 6–8 mm","Brandschutzkontext","1 mm über den belegten Ausführungen"):
            self.assertIn(teil,putz)
        lam=[self.value(x["material_ref"],"waermeleitfaehigkeit") for x in s]
        u=1/(.13+.04+sum(x["dicke_m"]/l for x,l in zip(s,lam)))
        self.assertAlmostEqual(u,.275,places=3);self.assertLessEqual(u,.28)

    def test_pocock_regel_belegt_mit_hecken_und_pocock2010(self):
        b=self.db["regeln"]["pocock_lai"]["belege"]
        self.assertEqual(b[0]["quelle"],"repository:core/klimacheck_core/hecken.py")
        zeile=(REPO/"core/klimacheck_core/hecken.py").read_text().splitlines()[b[0]["zeile"]-1]
        self.assertTrue(zeile.startswith("def pocock_lai("))
        self.assertIn("[pocock2010]",b[1]["literatur"])

    def test_lesen_und_fehlende_werte(self):
        self.assertEqual(mb.wert("palm:albedo_pars:11","albedo"),0.43)
        self.assertEqual(mb.palm_tabelle("gebaeudetyp","building_pars[1]",quelle=True)[3],0.29)
        with self.assertRaises(mb.Meldung):
            mb.wert("palm:albedo_pars:11","gibt_es_nicht")

    def test_projektannahmen_mit_beleg(self):
        self.assertEqual(mb.wert("annahme:granitpflaster_albedo","albedo"),0.22)
        self.assertEqual([mb.wert(f"annahme:kronendichte:{n}","lad") for n in ("licht","mittel","dicht")],[0.5,1.0,1.5])
        for k in ("annahme:granitpflaster_albedo","annahme:kronendichte:licht"):
            for p in OFFEN["eintraege"][k]["eigenschaften"].values():
                self.assertTrue(p["belege"]);[self.assertIn(b["quelle"],OFFEN["quellen"]) for b in p["belege"]]

    def test_repository_ohne_envimet_dateien(self):
        import subprocess
        dateien=subprocess.run(["git","ls-files"],cwd=REPO,capture_output=True,text=True).stdout.split()
        if not dateien:self.skipTest("kein git")
        erlaubt=("legacy/",)                              # eingefroren; Bereinigung der Historie später
        self.assertFalse([d for d in dateien if d.endswith(".edb") and not d.startswith(erlaubt)])
        self.assertFalse([d for d in dateien if "/belege/envimet_" in d])

class Materialdokumentation(unittest.TestCase):
    """Datenbank und ihre gespeicherte Übersicht müssen dieselben Inhalte ausweisen."""

    def zeilen(self, titel, ende):
        text = (REPO / "docs/materialdatenbank.md").read_text(encoding="utf-8")
        abschnitt = text.split(f"## {titel}\n", 1)[1].split(f"## {ende}\n", 1)[0]
        return [[v.strip().replace(r"\|", "|") for v in re.split(r"(?<!\\)\|", z)[1:-1]]
                for z in abschnitt.splitlines() if z.startswith("| ") and not z.startswith("| ---")][1:]

    def untertabelle(self, titel):
        text = (REPO / "docs/materialdatenbank.md").read_text(encoding="utf-8")
        abschnitt = text.split(f"### {titel}\n", 1)[1].split("\n### ", 1)[0]
        return [[v.strip().replace(r"\|", "|") for v in re.split(r"(?<!\\)\|", z)[1:-1]]
                for z in abschnitt.splitlines() if z.startswith("| ") and not z.startswith("| ---")][1:]

    def test_literaturregister_nennt_jede_eigenschaft_genau_einmal_mit_ihren_belegen(self):
        def literatur(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k in ("literatur", "originalquelle", "literaturlink_ungeprueft") and isinstance(v, str):
                        yield v
                    elif isinstance(v, (dict, list)):
                        yield from literatur(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from literatur(v)

        ist = {}
        for ident, namen, belege in self.untertabelle("Literaturstatus bei der Bestandsaufbereitung"):
            for name in namen.split(", "):
                key = (ident.strip("`"), name)
                self.assertNotIn(key, ist, f"doppelte Eigenschaft: {key}")
                ist[key] = belege
        soll = {}
        for ident, r in OFFEN["eintraege"].items():
            for name, e in r["eigenschaften"].items():
                quellen = list(dict.fromkeys(literatur(e.get("belege", []))))
                soll[ident, name] = "; ".join(quellen) if quellen else (
                    "Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; "
                    "Dateiherkunft vorhanden.")
        self.assertEqual(ist, soll)

    def test_lueckentabelle_trennt_nullwerte_von_definitionen_ohne_stoffeigenschaften(self):
        zeilen = self.untertabelle("Fehlende Werte und Normalisierungslücken")
        ist = {(ident.strip("`"), feld, grund) for ident, feld, grund in zeilen}
        self.assertEqual(len(ist), len(zeilen), "doppelter Lückeneintrag")
        nullwerte = {(ident, name, e["fehlgrund"])
                     for ident, r in OFFEN["eintraege"].items() for name, e in r["eigenschaften"].items()
                     if e["wert"] is None}
        definitionen = {(ident, "eigenschaften", r["umfang_hinweis"])
                        for ident, r in OFFEN["eintraege"].items()
                        if not r["eigenschaften"] and r.get("umfang_hinweis")}
        self.assertEqual(ist, nullwerte | definitionen)
        self.assertTrue(all(ident.startswith("solweig:") for ident, _, _ in nullwerte))
        text = (REPO / "docs/materialdatenbank.md").read_text(encoding="utf-8")
        self.assertIn(f"Die {len(nullwerte)} Eigenschaften mit JSON-null", text)
        self.assertIn(f"Weitere {len(definitionen)} Einträge", text)

    def test_abdeckung_uebernimmt_die_gespeicherten_historischen_angaben(self):
        ist = self.zeilen("Umfang", "Gemeinsame Eintraege")
        soll = [[r["komponente"], str(r["eintraege"]), r["umfang"]] for r in OFFEN["abdeckung"]]
        self.assertEqual(ist, soll)

    def test_aufbereitungsdaten_und_leere_umrechnungsliste(self):
        text = (REPO / "docs/materialdatenbank.md").read_text(encoding="utf-8")
        for wert in (OFFEN["erstellt_utc"], OFFEN["repo_commit"],
                     OFFEN["aufbereitung"]["zeitpunkt_utc"], OFFEN["aufbereitung"]["extraktor_sha256"]):
            self.assertIn(wert, text)
        self.assertEqual(OFFEN["aufbereitung"]["einheitenkorrekturen"], [])
        self.assertIn("Liste `aufbereitung.einheitenkorrekturen`\nleer.", text)

    def test_definitionsverzeichnis_vollstaendig_mit_namen_und_schichten(self):
        soll = {k: [r["kategorie"], r["name"].replace("\n", " "),
                    str(len(r.get("eigenschaften", {}))), str(len(r.get("schichten", [])))]
                for k, r in OFFEN["eintraege"].items()}
        zeilen = self.zeilen("Verzeichnis aller Definitionen", "Quellen")
        ist = {z[0].strip("`"): z[1:] for z in zeilen}
        self.assertEqual(len(ist), len(zeilen), "doppelte Definition")
        self.assertEqual(ist, soll)

    def test_quellentabelle_zeigt_die_gespeicherten_quellenhashes(self):
        zeilen = self.zeilen("Quellen", "Aufbereitung und freigegebene Fixliste")
        ist = {z[0].strip("`"): z[2].strip("`") for z in zeilen}
        self.assertEqual(len(ist), len(zeilen), "doppelte Quelle")
        self.assertEqual(ist, {k: q["sha256"] for k, q in OFFEN["quellen"].items()})

    def test_kategorien_zaehlen_den_aktuellen_bestand(self):
        from collections import Counter
        zeilen = self.zeilen("Gemeinsame Eintraege", "Aktuelle Katalogoberflaechen")
        self.assertEqual({z[0]: int(z[1]) for z in zeilen},
                         Counter(r["kategorie"] for r in OFFEN["eintraege"].values()))

    def test_katalogtabelle_entspricht_den_wirksamen_oberflaechenwerten(self):
        from klimacheck_core.standort import lade_katalog
        zeilen = self.zeilen("Aktuelle Katalogoberflaechen", "Historische Befunde zur Nutzung")
        ist = {z[0]: [float(v) for v in z[1:4]] for z in zeilen}
        soll = {k: [m["albedo"], m["emissivitaet"], m["z0_m"]]
                for k, m in mb.oberflaechen(lade_katalog())["materialien"].items()}
        self.assertEqual(ist, soll)


if __name__=="__main__":unittest.main()
