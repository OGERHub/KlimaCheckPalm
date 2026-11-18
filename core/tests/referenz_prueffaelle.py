"""Isolierte synthetische Standorte, ohne Verfügbarkeitsprüfungen/Installationen.

Geometrie und Materialsätze nach den repositoryinternen Prüffällen
test_palm_treiber.py und test_paket_materialien.py; keine Imports dieser
Testmodule, da deren Dekoratoren externe Installationen prüfen können.
"""
import numpy as np

from klimacheck_core.standort import Standort


def mini(baeume=None):
    shape = (6, 8)
    building = np.zeros(shape)
    building[:2, :3] = 10.
    ground = np.full(shape, 4)
    ground[:, 5:] = 3
    ground[building > 0] = 0
    return Standort("mini", 50., 7., 25832, 1000., 2000., 1., building,
                    ground, np.full(shape, 2), baeume or [])


def paket(drehung=0.):
    soil = {"alpha_vangenuchten": 3.83, "l_vangenuchten": 1.25, "n_vangenuchten": 1.38,
            "hydraulic_conductivity": 6.94e-6, "saturation_moisture": .403,
            "field_capacity": .244, "wilting_point": .059, "residual_moisture": .025}
    materials = {
        "boden": {
            "101": {"art": "pavement", "albedo": .31, "emissivity": .91, "z0": .01,
                    "schichten": [{"art": "pavement", "lambda_h": .12, "rho_c": 2.12e6}] * 3
                                  + [dict(art="soil", **soil)] * 5},
            "102": {"art": "vegetation", "vegetation_type": 3, "lai": 2.,
                    "schichten": [dict(art="soil", **soil)] * 8}},
        "gebaeude": {
            "1": {"schichten": [{"dicke": .15, "lambda": .4, "rho_c": 1.35e6}] * 2
                               + [{"dicke": .075, "lambda": .4, "rho_c": 1.35e6}] * 2,
                  "albedo": .4, "emissivity": .9, "z0": .02},
            "2": {"schichten": [{"dicke": .01, "lambda": 1., "rho_c": 1.875e6}] * 2
                               + [{"dicke": .005, "lambda": 1., "rho_c": 1.875e6}] * 2,
                  "albedo": .05, "emissivity": .9, "z0": .02,
                  "fenster": 1., "transmissivitaet": .9}}}
    shape = (4, 5)
    building = np.zeros(shape)
    building[0, :2] = 6.
    ground = np.full(shape, 101)
    ground[:, 3:] = 102
    ground[building > 0] = 0
    wall = np.zeros(shape, int)
    wall[building > 0] = 1
    roof = wall.copy()
    roof[0, 1] = 2
    return Standort("p", 50., 8., 32632, 1000., 2000., 1., building, ground,
                    np.full(shape, 2), materialien=materials, wand_code=wall,
                    dach_code=roof, drehung_grad=drehung)
