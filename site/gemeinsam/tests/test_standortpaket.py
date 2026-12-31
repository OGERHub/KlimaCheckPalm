"""Export eines synthetischen Standorts als Standortpaket."""
import json
import os
import sys
import tempfile
from types import SimpleNamespace
import unittest
from pathlib import Path
from unittest.mock import patch

import importlib.util as _iu
_FEHLT = [m for m in ("fiona", "rasterio", "geopandas") if _iu.find_spec(m) is None]
if _FEHLT:
    raise unittest.SkipTest(f"braucht {_FEHLT} (auf dem Rechenrechner mit der Repo-venv ausführen)")
import fiona
import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely.geometry import MultiPolygon, Point, box, mapping

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE / "scripts"))
sys.path.insert(0, str(REPO / "core"))
with patch.dict(os.environ, KC_SITE_ROOT=str(HERE / "tests" / "standort_nrw")):
    import gpkg_anlegen  # noqa: E402
    import dgm1  # noqa: E402
    import modellkarte_aktualisieren as mk  # noqa: E402
    import standortpaket_exportieren as ex  # noqa: E402
    import hof_eintragen  # noqa: E402
from klimacheck_core import palm_treiber  # noqa: E402
from klimacheck_core.domain import ausschneiden  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket  # noqa: E402
from wfs_abruf import Unvollstaendig  # noqa: E402

X, Y = mk.AOI[:2]


def schreibe(gpkg, ebene, geom, **props):
    with fiona.open(gpkg, "a", layer=ebene) as db:
        felder = db.schema["properties"]
        db.write({"geometry": mapping(geom), "properties": {k: props.get(k) for k in felder}})


def tiff(werte, west, nord, crs='EPSG:25832'):
    with MemoryFile() as speicher:
        with speicher.open(driver='GTiff', crs=crs, transform=from_origin(west, nord, 1, 1),
                            width=werte.shape[1], height=werte.shape[0], count=1, dtype='float32', nodata=-9999) as raster:
            raster.write(werte.astype('float32'), 1)
        return speicher.read()


class TestStandortpaket(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.gpkg = gpkg_anlegen.anlegen(self.root / "data" / "test_kartierung.gpkg")
        self.orig = (mk.GPKG, mk.OUT)
        mk.GPKG, mk.OUT = self.gpkg, self.gpkg.parent
        schreibe(self.gpkg, "gebauede_amtlich", MultiPolygon([box(X + 40, Y + 40, X + 60, Y + 60)]),
                 objekt_id="G1", quelle="Geobasis NRW LoD2 CityGML", hoehe_m=10.0)
        schreibe(self.gpkg, "belag_edit", MultiPolygon([box(X + 10, Y + 70, X + 30, Y + 90)]),
                 klasse="boden", material="asphalt", quelle="MANUELL", pruefstatus="geprüft")
        schreibe(self.gpkg, "kronen_edit", MultiPolygon([Point(X + 30, Y + 20).buffer(4)]),
                 typ="Laubbaum", hoehe_m=12.0, unterkante_m=3.0, lad_profil="mittel")
        schreibe(self.gpkg, "baeume_edit", Point(X + 30, Y + 20), art="Tilia", hoehe_m=12.0)

    def tearDown(self):
        mk.GPKG, mk.OUT = self.orig
        self.tmp.cleanup()

    def export(self, **kw):
        mk.effective_and_report()
        return ex.exportieren(self.gpkg, self.root / "paket", ausschnitt=(X + 0.3, Y + 0.3, X + 100, Y + 100),
                              kern=(X + 20, Y + 20, X + 80, Y + 80), **kw)

    def test_frueher_fehlende_katalogbelaege_von_kartierung_bis_treiber(self):
        # Historischer Befund N02: diese fünf Namen fehlten in einer getrennten Rasterizer-Tabelle.
        namen = [("tartan", 13, 13), ("kunstrasen", 14, 14), ("tennenbelag", 15, 15),
                 ("granit_fahrbahn", 16, 5), ("granit_parktasche", 17, 5)]
        for n, (name, _, _) in enumerate(namen):
            schreibe(self.gpkg, "belag_edit", MultiPolygon([box(X + 1 + 12*n, Y + 2, X + 11 + 12*n, Y + 12)]),
                     klasse="boden", material=name, quelle="Synthetische Katalogprobe", pruefstatus="geprüft")
        self.assertTrue(self.export()["verwendbar"])
        s = lade_paket(self.root / "paket")
        f = palm_treiber.pids_felder(s, lade_katalog())["felder"]
        for name, code, typ in namen:
            with self.subTest(material=name):
                sel = s.boden_code == code
                self.assertEqual(int(sel.sum()), 100)
                self.assertTrue(np.all(f["pavement_type"][sel[::-1]] == typ))

    def test_qgis_felder_ohne_wirkung_stehen_im_bericht_und_aendern_keine_treiberwerte(self):
        schreibe(self.gpkg, 'gruen_edit', MultiPolygon([box(X + 70, Y + 10, X + 80, Y + 20)]),
                 vegetation='rasen', quelle='Synthetische Prüfung')
        self.assertTrue(self.export()['verwendbar'])
        vorher = palm_treiber.pids_felder(lade_paket(self.root / 'paket'), lade_katalog())['felder']
        aenderungen = {'belag_edit': {'albedo': .93, 'emissivitaet': .55},
                      'basis_default': {'albedo': .42, 'emissivitaet': .61},
                      'gruen_edit': {'deckungsgrad': 0.}, 'baeume_edit': {'stamm_m': .8}}
        for ebene, felder in aenderungen.items():
            with fiona.open(self.gpkg, layer=ebene) as db:
                schema, crs = db.schema, db.crs
                objekte = [{'geometry': f['geometry'], 'properties': dict(f['properties'], **felder)} for f in db]
            with fiona.open(self.gpkg, 'w', driver='GPKG', layer=ebene, schema=schema, crs=crs) as db:
                db.writerecords(objekte)
        self.assertTrue(self.export()['verwendbar'])
        nachher = palm_treiber.pids_felder(lade_paket(self.root / 'paket'), lade_katalog())['felder']
        self.assertEqual(set(vorher), set(nachher))
        for feld in vorher:
            np.testing.assert_array_equal(nachher[feld], vorher[feld], err_msg=feld)
        bericht = json.loads((self.gpkg.parent / 'qualitaetsbericht.json').read_text())['ohne_wirkung']
        ist = {(e['ebene'], e['feld'], e['wert']) for e in bericht}
        soll = {(ebene, feld, wert) for ebene, felder in aenderungen.items() for feld, wert in felder.items()}
        self.assertEqual(ist, soll)

    def test_vollstaendig_verwendbar(self):
        b = self.export()
        self.assertEqual(b["befunde_pruefe"], [])
        self.assertTrue(b["verwendbar"])
        s = lade_paket(self.root / "paket")
        self.assertEqual(s.form, (100, 100))
        self.assertAlmostEqual(s.x0, X)
        self.assertAlmostEqual(s.y0, Y)
        geb = s.gebaeude_hoehe > 0
        self.assertEqual(int(geb.sum()), 400)
        self.assertTrue(np.all(s.gebaeude_hoehe[geb] == 10))
        self.assertTrue(np.all(s.boden_code[geb] == 0))
        self.assertTrue(np.all(s.herkunft[geb] == 2))
        asphalt = s.boden_code == 4
        self.assertEqual(int(asphalt.sum()), 400)
        self.assertTrue(np.all(s.herkunft[asphalt] == 1))
        self.assertTrue(np.all(s.herkunft[s.boden_code == 1] == 3))
        self.assertEqual(len(s.baeume), 1)
        baum = s.baeume[0]
        self.assertAlmostEqual(baum.kronenradius, 4.0, delta=0.05)
        self.assertEqual((baum.hoehe, baum.kronenansatz, baum.dichte), (12.0, 3.0, "mittel"))
        self.assertIn("baeume_edit", baum.herkunft)
        kopf = json.loads((self.root / "paket" / "paket.json").read_text(encoding="utf-8"))
        self.assertEqual(kopf["dynamik_ausdehnung"], [20, 80, 20, 80])
        self.assertEqual(kopf["epsg"], 25832)
        self.assertNotIn("dom_baumhoehen", kopf)
        erg = palm_treiber.pids_felder(s, lade_katalog())
        self.assertEqual(erg["bericht"]["baeume_verwendet"], 1)
        self.assertEqual(erg["bericht"]["gebaeude_anzahl"], 1)

    def test_hessen_dgm1_bis_zum_nhn_bezogenen_static_driver(self):
        from netCDF4 import Dataset

        steigung = 230 + np.repeat(np.arange(100)[:, None], 100, axis=1) / 4
        mit_dgm = SimpleNamespace(content=tiff(steigung, X, Y+100), url='https://wcs.example/dgm1')
        with patch.object(dgm1, 'safe_get', return_value=mit_dgm) as abruf:
            info = dgm1.abrufen('HE', self.root, (X, Y, X+100, Y+100))
        params = abruf.call_args.kwargs['params']
        self.assertEqual(params['coverageid'], 'he_dgm1')
        self.assertEqual(params['SUBSET'], [f'e({int(X)},{int(X)+100})', f'n({int(Y)},{int(Y)+100})'])
        (self.gpkg.parent / 'autoimport_status.json').write_text(json.dumps({'datasources': {
            'dgm1': {'status': 'OK', 'result': info}}}), encoding='utf-8')
        bericht = self.export(dgm1=True)
        self.assertTrue(bericht['verwendbar'])
        self.assertEqual(bericht['gelaende'], {'ursprung_m_nhn': 230.0, 'relief_m': 24.75})
        s = lade_paket(self.root / 'paket')
        np.testing.assert_array_equal(s.gelaende + s.gelaende_ursprung_m_nhn, steigung)
        kern = ausschneiden(s, 20, 80, 20, 80)
        erg = palm_treiber.pids_felder(kern, lade_katalog())
        static = self.root / 'palm_static'
        palm_treiber.schreibe_static(str(static), erg, '2026-07-20 00:00:00 +00')
        with Dataset(static) as nc:
            self.assertEqual(nc.origin_z, 235)
            self.assertEqual(float(nc['zt'][:].min()), 0)
            np.testing.assert_array_equal(nc['zt'][:]+nc.origin_z, steigung[20:80, 20:80][::-1])
            self.assertEqual(float(nc['buildings_2d'][:].max()), 10)

    def test_dom_kronenkreis_ueber_geneigtem_gelaende_neben_einem_dach(self):
        from klimacheck_core.dom_baum import RASTER, vorschlag
        from klimacheck_core.meldungen import Meldung

        steigung = 230 + np.repeat(np.arange(100)[:, None], 100, axis=1) / 4
        hoehen = steigung.copy()
        hoehen[45:55, 60:68] += 12    # Krone neben der Ostfassade
        hoehen[40:60, 40:60] += 30    # Dach nicht in die Baumhöhe einrechnen
        umgriff = b"""<CoverageDescription xmlns:gml="http://www.opengis.net/gml/3.2">
          <gml:boundedBy><gml:Envelope srsName="http://www.opengis.net/def/crs/EPSG/0/25832" axisLabels="E N"/>
          </gml:boundedBy>
        </CoverageDescription>"""
        grenzen = (X, Y, X+100, Y+100)

        def amtliche_antwort(url, *, params):
            if params['REQUEST'] == 'DescribeCoverage':
                inhalt = umgriff
            else:
                ist_dom = params['coverageid'] == 'dom1'
                inhalt = tiff(hoehen if ist_dom else steigung, X, Y+100)
            return SimpleNamespace(content=inhalt, url=url)

        with patch.object(dgm1, 'safe_get', side_effect=amtliche_antwort) as abruf:
            terrain = dgm1.abrufen('HE', self.root, grenzen)
            dom = dgm1.abrufen('HE', self.root, grenzen, 'dom1')
            params = abruf.call_args.kwargs['params']
            self.assertEqual(params['FORMAT'], 'image/tiff')
            self.assertEqual(params['SUBSET'], [f'E({int(X)},{int(X)+100})', f'N({int(Y)},{int(Y)+100})'])
        self.assertIn('sha256', dom['describe_coverage'])
        (self.gpkg.parent / 'autoimport_status.json').write_text(json.dumps({'datasources': {
            'dgm1': {'status': 'OK', 'result': terrain}, 'dom1': {'status': 'OK', 'result': dom}}}), encoding='utf-8')
        self.export(dgm1=True)
        paket = self.root / 'paket'
        s = ausschneiden(lade_paket(paket), 20, 80, 20, 80)
        kopf = json.loads((paket / 'paket.json').read_text(encoding='utf-8'))
        kreis = vorschlag(paket, kopf, s, X+63, Y+50, 8)
        self.assertEqual((kreis['hoehe'], kreis['kronendurchmesser']), (12, 16))
        self.assertEqual(kreis['raster_sha256'], kopf['dom_baumhoehen']['sha256'])
        self.assertEqual(kopf['dom_baumhoehen']['dom1_sha256'], dom['sha256'])
        with self.assertRaisesRegex(Meldung, 'auf einem Gebäude'):
            vorschlag(paket, kopf, s, X+50, Y+50, 5)
        with self.assertRaisesRegex(Meldung, 'im Auswertekern'):
            vorschlag(paket, kopf, s, X+79, Y+50, 2)
        with self.assertRaisesRegex(Meldung, 'wenig auswertbare'):
            vorschlag(paket, kopf, s, X+70, Y+70, 5)
        (paket / RASTER).write_bytes(b'anderes Raster')
        with self.assertRaisesRegex(Meldung, 'stimmt nicht'):
            vorschlag(paket, kopf, s, X+63, Y+50, 8)

    def test_nrw_dom1_waehlt_die_neueste_listung(self):
        rezept = dgm1.laender.quelle('nrw', 'dom1')
        nordwest = (353999, 5644000, 354002, 5644002)
        kacheln = ['dom1_32_353_5644_1_nw_2021.tif', 'dom1_32_353_5644_1_nw_2023.tif',
                   'dom1_32_354_5644_1_nw_2024.tif']
        index = json.dumps({'files': [{'name': name} for name in kacheln]})
        self.assertEqual(dgm1.nrw_kacheln(index, rezept['muster'], nordwest),
                         [(2023, kacheln[1]), (2024, kacheln[2])])

    def test_nrw_dgm1_waehlt_kacheln_und_verweigert_luecken(self):
        links, sued = 353999, 5644000
        gebiet = (links, sued, links+3, sued+2)
        namen = ['dgm1_32_353_5644_1_nw_2021.tif', 'dgm1_32_353_5644_1_nw_2025.tif',
                 'dgm1_32_354_5644_1_nw_2024.tif']
        rechte_kachel = np.array([[42, 43], [44, 45]])
        antworten = {'index.json': json.dumps({'files': [{'name': n} for n in namen]}).encode(),
                    namen[1]: tiff(np.array([[40], [41]]), links, sued+2),
                    namen[2]: tiff(rechte_kachel, links+1+32_000_000, sued+2, crs='EPSG:4647')}

        def amtliche_antwort(url, **kwargs):
            return SimpleNamespace(content=antworten[url.rsplit('/',1)[1]], url=url)

        with patch.object(dgm1, 'safe_get', side_effect=amtliche_antwort) as abruf:
            info = dgm1.abrufen('NRW', self.root, gebiet)
            self.assertEqual([eintrag['jahr'] for eintrag in info['dateien']], [2025, 2024])
            self.assertEqual(abruf.call_count, 3)
            hoehen, bezug, _ = dgm1.pakethoehen(self.root / info['raster'], {'status': 'OK', 'result': info},
                                                from_origin(links, sued+2, 1, 1), (2, 3))
            np.testing.assert_array_equal(hoehen + bezug, [[40, 42, 43], [41, 44, 45]])
            rechte_kachel[-1, -1] = -9999
            antworten[namen[2]] = tiff(rechte_kachel, links+1+32_000_000, sued+2, crs='EPSG:4647')
            with self.assertRaisesRegex(Unvollstaendig, '1 von 6'):
                dgm1.abrufen('NRW', self.root, gebiet)
        with self.assertRaises(ValueError):
            dgm1.pakethoehen(self.root / info['raster'], {'status': 'FAILED'}, from_origin(links,sued+2,1,1), (2,3))

    def test_fehlendes_wird_gemeldet_nicht_ergaenzt(self):
        schreibe(self.gpkg, "gebauede_amtlich", MultiPolygon([box(X + 70, Y + 40, X + 80, Y + 50)]),
                 objekt_id="G2", quelle="Geobasis NRW LoD2 CityGML", hoehe_m=None)
        schreibe(self.gpkg, "baeume_edit", Point(X + 85, Y + 85), art="Acer", hoehe_m=9.0, krone_m=6.0)
        b = self.export()
        self.assertFalse(b["verwendbar"])
        self.assertEqual(b["gebaeude_ohne_hoehe"], ["G2"])
        self.assertEqual(b["zellen_ohne_gebaeude_und_material"], 100)
        self.assertEqual(b["baeume_unvollstaendig"], 1)
        text = " ".join(b["befunde_pruefe"])
        self.assertIn("ohne Gebäude und ohne Material", text)
        self.assertIn("fehlende Angaben", text)
        s = lade_paket(self.root / "paket")
        acer = [t for t in s.baeume if abs(t.x - (X + 85)) < 1e-6][0]
        self.assertAlmostEqual(acer.kronenradius, 3.0)
        self.assertIsNone(acer.kronenansatz)
        self.assertIsNone(acer.dichte)

    def test_referenzbaeume_nur_auf_wunsch(self):
        schreibe(self.gpkg, "stadtbaeume", Point(X + 60, Y + 80), objekt_id="S1",
                 hoehe_m=15.0, krone_m=8.0, quelle="Baumkataster - Stadt Köln")
        self.assertEqual(self.export()["baeume"], 1)
        self.assertEqual(self.export(referenzbaeume=True)["baeume"], 2)
        s = lade_paket(self.root / "paket")
        self.assertIn("Baumkataster - Stadt Köln, ungeprüft", [b.herkunft for b in s.baeume])

    def test_kern_aus_ebene_mit_rand(self):
        schreibe(self.gpkg, "campus_edit", MultiPolygon([box(X + 20.2, Y + 20.2, X + 79.6, Y + 79.6)]), name="Hof")
        ziel = self.root / "paket2"
        rc = ex.main(["--gpkg", str(self.gpkg), "--ziel", str(ziel), "--kern-ebene", "campus_edit", "--rand", "10"])
        self.assertEqual(rc, 0)
        kopf = json.loads((ziel / "paket.json").read_text(encoding="utf-8"))
        self.assertEqual((kopf["spalten"], kopf["zeilen"]), (80, 80))      # Kern 20..80 eingerastet, ±10 m
        self.assertEqual(kopf["dynamik_ausdehnung"], [10, 70, 10, 70])

    def test_synthetischer_hof(self):
        for _ in range(2):                                                   # wiederholbar, ein Objekt
            info = hof_eintragen.eintragen(self.gpkg)
        with fiona.open(self.gpkg, layer="campus_edit") as db:
            self.assertEqual(len(db), 1)
        self.assertEqual(info["flaeche_m2"], 140 * 100)
        ziel = self.root / "paket_hof"
        self.assertEqual(ex.main(["--gpkg", str(self.gpkg), "--ziel", str(ziel), "--kern-ebene", "campus_edit"]), 0)
        kopf = json.loads((ziel / "paket.json").read_text(encoding="utf-8"))
        # 50 m Puffer, nach außen auf Meter gerundet. Der Hof beginnt 50,25 m vom Rand.
        self.assertEqual(mk.AOI, (350000.0, 5640000.0, 350241.0, 5640201.0))
        self.assertEqual((kopf["spalten"], kopf["zeilen"]), (241, 201))
        self.assertEqual(kopf["dynamik_ausdehnung"], [50, 151, 50, 191])

    def test_gebiet_aktualisieren(self):
        alt = self.root / "alt.gpkg"
        gpkg_anlegen.anlegen(alt, aoi=(X - 20, Y - 20, X + 260, Y + 220))
        self.assertTrue(gpkg_anlegen.gebiet_aktualisieren(alt))
        self.assertFalse(gpkg_anlegen.gebiet_aktualisieren(alt))
        for ebene in ("gebietsgrenze", "basis_default"):
            with fiona.open(alt, layer=ebene) as db:
                f = list(db)
            self.assertEqual(len(f), 1)
            from shapely.geometry import shape
            self.assertEqual(tuple(round(v, 3) for v in shape(f[0]["geometry"]).bounds), mk.AOI)
        self.assertEqual(f[0]["properties"]["material"], "pflaster_standard")

    def test_gpkg_wird_nicht_ueberschrieben(self):
        with self.assertRaises(FileExistsError):
            gpkg_anlegen.anlegen(self.gpkg)

    def test_ausschnitt_ausserhalb(self):
        with self.assertRaises(ValueError):
            ex.gitter(mk.AOI, (X - 10, Y, X + 50, Y + 50))


if __name__ == "__main__":
    unittest.main()
