"""Fachlich gerahmte PALM-Parameter für den bestehenden Oberflächen- und LES-Weg."""
from __future__ import annotations

import math
import re

from .meldungen import Meldung

# Werte außerhalb dieser Arbeitsbereiche benötigen einen gesondert geprüften Fallweg.
# Metadaten dienen zugleich der Validierung und dem Webformular.
def _zahl(gruppe, einheit, minimum, maximum, standard, *, les=False, ganz=False):
    return dict(gruppe=gruppe, einheit=einheit, min=minimum, max=maximum,
                standard=standard, les=les, typ='integer' if ganz else 'number')


FELDER = {
    'horizontal_refinement': _zahl('grid', '×', 1, 2, 1, ganz=True),
    'dz_m': _zahl('grid', 'm', 0.5, 5, 1),
    'fine_buffer_m': _zahl('grid', 'm', 5, 100, 5),
    'stretch_factor': _zahl('grid', '', 1, 1.12, 1.08),
    'dz_max_m': _zahl('grid', 'm', 0.5, 30, 4),
    'min_domain_height_m': _zahl('grid', 'm', 30, 1500, 30),
    'building_height_factor': _zahl('grid', '', 1, 15, 7.5),
    'theta_gradient_k_m': _zahl('atmosphere', 'K/m', 0.0001, 0.03, 0.0033, les=True),
    'wind_profile_top_m': _zahl('atmosphere', 'm', 10, 3000, 200, les=True),
    'rayleigh_factor_s': _zahl('atmosphere', 's⁻¹', 0, 0.2, 0.01, les=True),
    'rayleigh_height_m': _zahl('atmosphere', 'm', 1, 2500, None, les=True),
    'turbulence_closure': dict(gruppe='atmosphere', einheit='', optionen=['1.5-order', '1.5-order-dai'],
                               standard='1.5-order', les=True, typ='choice'),
    'disturbances': dict(gruppe='atmosphere', einheit='', standard=True, les=True, typ='boolean'),
    'max_timestep_s': _zahl('atmosphere', 's', 0.01, 20, 20, les=True),
    'surface_spinup_h': _zahl('time', 'h', 0, 72, 24),
    'atmosphere_spinup_min': _zahl('time', 'min', 0, 1200, 0, les=True),
    'output_interval_s': _zahl('time', 's', 30, 7200, 1800),
    'averaging_interval_s': _zahl('time', 's', 1, 7200, None, les=True),
    'radiation_interval_s': _zahl('surface', 's', 10, 600, 60),
    'surface_reflections': dict(gruppe='surface', einheit='', standard=True, les=False, typ='boolean'),
    'reflection_steps': _zahl('surface', '', 1, 10, 3, ganz=True),
    'soil_temperature_c': dict(gruppe='surface', einheit='°C', min=-30, max=60, standard=None,
                               les=False, typ='profile'),
    'soil_moisture': dict(gruppe='surface', einheit='m³/m³', min=0, max=0.6, standard=0.25,
                          les=False, typ='profile'),
    'deep_soil_temperature_c': _zahl('surface', '°C', -30, 60, None),
    'canopy_drag': _zahl('surface', '', 0, 2, 0.3),
}

# Mittelpunkte der acht Standardbodenschichten in PALM 25.10 (dz_soil in der Namelist-Referenz).
BODENTIEFEN_M = (0.005, 0.020, 0.050, 0.100, 0.200, 0.400, 0.800, 2.000)
GITTER = dict(dz_m='dz', fine_buffer_m='fein_puffer', stretch_factor='faktor', dz_max_m='dz_max',
              min_domain_height_m='mindest_hoehe', building_height_factor='hoehe_faktor')
ANTRIEB = dict(theta_gradient_k_m='gamma', wind_profile_top_m='z_log_max')


def _nummer(v, lo, hi, *, ganz=False):
    return type(v) in ((int,) if ganz else (int, float)) and lo <= v <= hi and math.isfinite(v)


def _feldfehler(k):
    return Meldung('msg.case_recipe.palm_parameter_invalid', f'PALM-Parameter {k}: ungültiger Wert', parameter=k)


def pruefen(werte, modus):
    if not isinstance(werte, dict):
        raise Meldung('msg.common.object_required', 'PALM-Parameter als Objekt angeben', field='palm_parameters')
    for key, wert in werte.items():
        regel = FELDER.get(key)
        if regel is None or (regel['les'] and modus != 'les'):
            raise _feldfehler(key)
        typ = regel['typ']
        if typ == 'boolean':
            gueltig = type(wert) is bool
        elif typ == 'choice':
            gueltig = wert in regel['optionen']
        elif typ == 'profile':
            gueltig = isinstance(wert, list) and len(wert) == len(BODENTIEFEN_M) and all(
                _nummer(v, regel['min'], regel['max']) for v in wert)
        else:
            gueltig = _nummer(wert, regel['min'], regel['max'], ganz=typ == 'integer')
        if not gueltig:
            raise _feldfehler(key)
    if werte.get('dz_max_m', 4) < werte.get('dz_m', 1):
        raise _feldfehler('dz_max_m')
    if modus == 'oberflaeche' and werte.get('surface_spinup_h', 24) == 0:
        raise _feldfehler('surface_spinup_h')
    return dict(werte)


def ausgabe(werte, modus, dauer_s):
    """Ausgabeintervalle nach der tatsächlichen, gegebenenfalls automatisch bestimmten Laufzeit."""
    vorlauf = werte.get('atmosphere_spinup_min', 0) * 60
    if modus == 'oberflaeche':
        dauer_s = werte.get('surface_spinup_h', 24) * 3600
    verfuegbar = dauer_s - vorlauf
    if verfuegbar <= 0:
        raise _feldfehler('atmosphere_spinup_min')
    intervall = werte.get('output_interval_s', min(1800, verfuegbar))
    if intervall > verfuegbar:
        raise _feldfehler('output_interval_s')
    mittel = werte.get('averaging_interval_s', intervall)
    if mittel > intervall:
        raise _feldfehler('averaging_interval_s')
    return intervall, mittel, vorlauf


def _fortran(wert):
    if type(wert) is bool:
        return '.T.' if wert else '.F.'
    if isinstance(wert, str):
        return f"'{wert}'"
    if isinstance(wert, list):
        return ', '.join(_fortran(v) for v in wert)
    return str(wert)


def _setzen(text, gruppe, name, wert):
    """Setzt eine vom Fallbauer kontrollierte Zuweisung in einer bekannten Gruppe."""
    block = re.compile(rf'(^\s*&{gruppe}\n)(.*?)(^\s*/[ \t]*$)', re.M | re.S)
    def ersetzen(treffer):
        inhalt = treffer[2]
        if isinstance(wert, list):
            zeile = re.compile(rf'(^[ \t]*{name}\s*=\s*)[^!\n]+', re.M)
        else:
            zeile = re.compile(rf'(^[ \t]*{name}\s*=\s*|(?<=,)[ \t]*{name}\s*=\s*)[^!,\n]+', re.M)
        neu, anzahl = zeile.subn(lambda m: m[1] + _fortran(wert) + (',' if isinstance(wert, list) else ''), inhalt)
        if anzahl == 0:
            neu = f'    {name} = {_fortran(wert)},\n' + inhalt
        elif anzahl != 1:
            raise RuntimeError(f'Doppelte PALM-Zuweisung: {gruppe}.{name}')
        return treffer[1]+neu+treffer[3]
    neu, anzahl = block.subn(ersetzen, text)
    if anzahl != 1:
        raise RuntimeError(f'PALM-Namelistgruppe fehlt oder ist doppelt: {gruppe}')
    return neu


def namelist(text, werte, modus, dauer_s):
    """Setzt geprüfte Abweichungen für den gebauten Fall, ohne freien Fortran-Text anzunehmen."""
    if not werte:
        return text
    init, lauf = 'initialization_parameters', 'runtime_parameters'
    strahlung, boden, krone = 'radiation_parameters', 'land_surface_parameters', 'plant_canopy_parameters'
    schluessel = {
        'surface_spinup_h': (init, 'spinup_time'), 'max_timestep_s': (lauf, 'dt_max'),
        'rayleigh_factor_s': (init, 'rayleigh_damping_factor'), 'rayleigh_height_m': (init, 'rayleigh_damping_height'),
        'turbulence_closure': (init, 'turbulence_closure'), 'disturbances': (lauf, 'create_disturbances'),
        'radiation_interval_s': (strahlung, 'dt_radiation'), 'surface_reflections': (strahlung, 'surface_reflections'),
        'reflection_steps': (strahlung, 'nrefsteps'), 'canopy_drag': (krone, 'canopy_drag_coeff'),
        'deep_soil_temperature_c': (boden, 'deep_soil_temperature'),
    }
    for key, (gruppe, name) in schluessel.items():
        if key in werte:
            wert = werte[key]
            if key == 'surface_spinup_h':
                wert *= 3600
            elif key == 'deep_soil_temperature_c':
                wert += 273.15
            text = _setzen(text, gruppe, name, wert)
    if modus == 'oberflaeche':
        if 'soil_temperature_c' in werte:
            text = _setzen(text, boden, 'soil_temperature', [round(v + 273.15, 4) for v in werte['soil_temperature_c']])
        if 'soil_moisture' in werte:
            text = _setzen(text, boden, 'soil_moisture', werte['soil_moisture'])
    intervall, mittel, vorlauf = ausgabe(werte, modus, dauer_s)
    if any(k in werte for k in ('output_interval_s', 'atmosphere_spinup_min', 'averaging_interval_s', 'surface_spinup_h')):
        for name in ('dt_data_output', 'dt_dopr'):
            text = _setzen(text, lauf, name, intervall)
        # PALM PAC0106–PAC0108: Profilmittel <= Ausgabeintervall, Abtastung < Mittelungsfenster.
        text = _setzen(text, lauf, 'averaging_interval_pr', mittel)
        if modus == 'les':
            for name in ('dt_data_output_av', 'dt_domask'):
                text = _setzen(text, lauf, name, intervall)
            text = _setzen(text, lauf, 'averaging_interval', mittel)
            text = _setzen(text, lauf, 'dt_averaging_input', min(10, mittel / 2))
            if vorlauf:
                text = _setzen(text, lauf, 'skip_time_data_output', vorlauf)
    return text
