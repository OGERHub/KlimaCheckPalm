"""Fachlich gerahmte PALM-Parameter für den bestehenden Oberflächen- und LES-Weg."""
from __future__ import annotations

import json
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
    'output_interval_s': _zahl('time', 's', 30, 7200, 3600),     # Vorgabe 1 h (ADR 0006)
    # Ausgabestufe (palm_ausgabe.STUFEN): minimal für Oberfläche und RANS, standard oder all für die LES;
    # Vorgabe je Rechenart (palm_ausgabe.STUFE_VORGABE)
    'output_level': dict(gruppe='time', einheit='', optionen=['minimal', 'standard', 'all'], standard=None,
                         les=False, typ='choice'),
    # Forschungsfall: Ausgabe nicht zuschneiden, volle Rechendomain und volle Höhe behalten (zuschnitt.py,
    # DECISIONS 07.12.2026); komprimiert wird weiter. Kein PALM-Parameter, wirkt nur in der Nachbearbeitung.
    'keep_full_domain': dict(gruppe='time', einheit='', standard=False, les=False, typ='boolean'),
    'averaging_interval_s': _zahl('time', 's', 1, 7200, None, les=True),
    'radiation_interval_s': _zahl('surface', 's', 10, 600, 60),
    'surface_reflections': dict(gruppe='surface', einheit='', standard=True, les=False, typ='boolean'),
    'reflection_steps': _zahl('surface', '', 1, 10, 3, ganz=True),
    'soil_temperature_c': dict(gruppe='surface', einheit='°C', min=-30, max=60, standard=None,
                               les=False, typ='profile'),
    'soil_moisture': dict(gruppe='surface', einheit='m³/m³', min=0, max=0.6, standard=0.25,
                          les=False, typ='profile'),
    'deep_soil_temperature_c': _zahl('surface', '°C', -30, 60, None),
    # Vorgabe 0,15 und üblicher Bereich 0,15–0,20 stehen fest in ui.palm.default_canopy_drag und
    # ui.palm.range_canopy_drag (i18n/de.json, en.json); bei Änderung mitziehen.
    'canopy_drag': _zahl('surface', '', 0, 2, 0.15),   # PALM-Vorgabe (Festlegung 06.12.2026)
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
    from .standardfaelle import anwenden
    werte = anwenden(werte, modus)                   # Standardfall: Vorgaben ausdrücklich in die Parameter
    for key, wert in werte.items():
        if key == 'standard_case':
            continue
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
    if werte.get('canopy_drag', 0.15) == 0:            # PALM bricht mit PCM0004 ab (canopy_drag_coeff = 0)
        raise _feldfehler('canopy_drag')
    if 'output_level' in werte:
        from .palm_ausgabe import STUFEN
        if werte['output_level'] not in STUFEN[modus]:
            raise _feldfehler('output_level')
    return dict(werte)


def ausgabe(werte, modus, dauer_s):
    """Ausgabeintervalle nach der tatsächlichen, gegebenenfalls automatisch bestimmten Laufzeit."""
    vorlauf = werte.get('atmosphere_spinup_min', 0) * 60
    if modus == 'oberflaeche':
        dauer_s = werte.get('surface_spinup_h', 24) * 3600
    verfuegbar = dauer_s - vorlauf
    if verfuegbar <= 0:
        raise _feldfehler('atmosphere_spinup_min')
    standard = 300 if modus == 'rans' else 3600
    intervall = werte.get('output_interval_s', min(standard, verfuegbar))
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


# Oberflächenläufe (creu 28.12.2026): Ohne dt_averaging_input_pr setzt PALM (check_parameters) es auf
# dt_averaging_input = 0, und time_integration_spinup.f90 ruft flow_statistics in jedem Schritt auf (gemessen
# 83077 Aufrufe, 20 bis 46 % der Zeit). Abtastung 60 s, höchstens die Hälfte des Mittelungsintervalls (PAC0108:
# kleiner als averaging_interval_pr). LES und RANS unverändert.
PROFIL_ABTASTUNG_S = 60.0


def profil_abtastung(mittel):
    """dt_averaging_input_pr der Oberflächenläufe: 60 s, höchstens die Hälfte von averaging_interval_pr."""
    return min(PROFIL_ABTASTUNG_S, float(mittel) / 2)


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
    if modus != 'les':
        if 'soil_temperature_c' in werte:
            text = _setzen(text, boden, 'soil_temperature', [round(v + 273.15, 4) for v in werte['soil_temperature_c']])
        if 'soil_moisture' in werte:
            text = _setzen(text, boden, 'soil_moisture', werte['soil_moisture'])
    intervall, mittel, vorlauf = ausgabe(werte, modus, dauer_s)
    if any(k in werte for k in ('output_interval_s', 'atmosphere_spinup_min', 'averaging_interval_s', 'surface_spinup_h')):
        for name in ('dt_data_output', 'dt_dopr'):
            text = _setzen(text, lauf, name, intervall)
        # PALM PAC0106–PAC0108: Profilmittel <= Ausgabeintervall, Abtastung < Mittelungsfenster.
        text = _setzen(text, lauf, 'averaging_interval_pr', 0 if modus == 'rans' else mittel)
        if modus == 'oberflaeche' and mittel:
            text = _setzen(text, lauf, 'dt_averaging_input_pr', profil_abtastung(mittel))
        if modus == 'les':
            for name in ('dt_data_output_av', 'dt_domask'):
                text = _setzen(text, lauf, name, intervall)
            text = _setzen(text, lauf, 'averaging_interval', mittel)
            text = _setzen(text, lauf, 'dt_averaging_input', min(10, mittel / 2))
            if vorlauf:
                text = _setzen(text, lauf, 'skip_time_data_output', vorlauf)
    return text


# Die kleine Auslese ist auf die einzeiligen Zuweisungen des KlimaCheck-Fallbauers beschränkt.
def _namelistwerte(text):
    muster = re.compile(r'(?:^|,)\s*([a-z][a-z0-9_]*)\s*=\s*', re.I)
    werte = {}
    for zeile in text.splitlines():
        zeile = zeile.partition('!')[0]
        felder = list(muster.finditer(zeile))
        for feld, ende in zip(felder, [f.start() for f in felder[1:]] + [len(zeile)]):
            werte[feld[1].lower()] = zeile[feld.end():ende].strip(' ,')
    return werte


def _namelist_zahl(wert):
    if wert in ('.T.', '.F.'):
        return wert == '.T.'
    if wert.startswith("'"):
        return wert.strip("'")
    teile = [float(v.replace('D', 'E').replace('d', 'e')) for v in wert.split(',')]
    return teile[0] if len(teile) == 1 else teile


def _yaml_bodenprofil(text, variable):
    profil = re.search(
        rf'^        {variable}:\n            profiles:\n                - (\[[^\n]+\])'
        r'\n            heights: (\[[^\n]+\])$', text, re.M,
    )
    return (json.loads(profil[1]), json.loads(profil[2])) if profil else (None, None)


def eingabeuebersicht(fall, namelist_text, meteo_text=None):
    """Dokumentiert die erzeugten Eingaben. Intern von PALM gesetzte Werte sind gekennzeichnet."""
    nml = _namelistwerte(namelist_text)
    gitter = fall['gitter']
    antrieb = fall['antrieb']
    gruppen = {key: {} for key in ('grid', 'time', 'atmosphere', 'surface')}

    def eintrag(gruppe, name, wert, quelle, einheit=None):
        gruppen[gruppe][name] = {
            'wert': wert, 'quelle': quelle, 'einheit': einheit if einheit is not None else FELDER.get(name, {}).get('einheit', ''),
        }

    def nml_eintrag(gruppe, name, variable, *, faktor=1, standard=None, einheit=None, aktiv=True):
        if not aktiv:
            eintrag(gruppe, name, None, 'inactive', einheit)
        elif variable not in nml:
            eintrag(gruppe, name, standard, 'palm_default', einheit)
        else:
            wert = _namelist_zahl(nml[variable])
            if faktor != 1:
                wert *= faktor
            eintrag(gruppe, name, wert, 'namelist', einheit)

    eintrag('grid', 'grid_cells', fall['zellen'], 'case_build')
    nml_eintrag('grid', 'dx_m', 'dx', einheit='m')
    nml_eintrag('grid', 'dz_m', 'dz')
    nml_eintrag('grid', 'stretch_start_m', 'dz_stretch_level', einheit='m')
    nml_eintrag('grid', 'stretch_factor', 'dz_stretch_factor')
    nml_eintrag('grid', 'dz_max_m', 'dz_max')
    eintrag('grid', 'model_top_m', gitter['oberrand'], 'case_build', 'm')

    les = fall['modus'] == 'les'
    nml_eintrag('time', 'surface_spinup_h', 'spinup_time', faktor=1 / 3600)
    nml_eintrag('time', 'output_interval_s', 'dt_data_output')
    if fall.get('ausgabe'):
        eintrag('time', 'output_level', fall['ausgabe']['stufe'], 'case_build')
    if fall['modus'] != 'oberflaeche':
        nml_eintrag('time', 'run_duration_s', 'end_time', einheit='s')
    if fall['modus'] == 'rans':
        for name, einheit in (('ug_surface', 'm/s'), ('vg_surface', 'm/s'), ('pt_surface', 'K'), ('q_surface', 'kg/kg')):
            nml_eintrag('atmosphere', name, name, einheit=einheit)
    if les:
        nml_eintrag('time', 'atmosphere_spinup_min', 'skip_time_data_output', faktor=1 / 60, standard=0)
        nml_eintrag('time', 'averaging_interval_s', 'averaging_interval')
        nml_eintrag('atmosphere', 'disturbances', 'create_disturbances')
        nml_eintrag('atmosphere', 'max_timestep_s', 'dt_max', standard=20)
        nml_eintrag('atmosphere', 'rayleigh_factor_s', 'rayleigh_damping_factor')
        nml_eintrag('atmosphere', 'rayleigh_height_m', 'rayleigh_damping_height')
        eintrag('atmosphere', 'theta_gradient_k_m', antrieb['gamma'], 'palm_meteo')
        eintrag('atmosphere', 'wind_profile_top_m', antrieb['z_log_max'], 'palm_meteo')
    nml_eintrag('atmosphere', 'turbulence_closure', 'turbulence_closure')
    nml_eintrag('atmosphere', 'initializing_actions', 'initializing_actions')

    nml_eintrag('surface', 'radiation_scheme', 'radiation_scheme')
    nml_eintrag('surface', 'radiation_interval_s', 'dt_radiation')
    nml_eintrag('surface', 'surface_reflections', 'surface_reflections')
    nml_eintrag('surface', 'reflection_steps', 'nrefsteps', aktiv=nml.get('surface_reflections') != '.F.')
    nml_eintrag('surface', 'canopy_drag', 'canopy_drag_coeff', aktiv=fall['pcm_aktiv'])
    if les and meteo_text:
        temperatur, tiefen = _yaml_bodenprofil(meteo_text, 'soil_t')
        feuchte, _ = _yaml_bodenprofil(meteo_text, 'soil_m')
        eintrag('surface', 'soil_depths_m', tiefen, 'palm_meteo', 'm')
        eintrag('surface', 'soil_temperature_c', [round(v - 273.15, 4) for v in temperatur] if temperatur else None, 'palm_meteo')
        eintrag('surface', 'soil_moisture', feuchte, 'palm_meteo')
    else:
        eintrag('surface', 'soil_depths_m', BODENTIEFEN_M, 'palm_default', 'm')
        temperatur = _namelist_zahl(nml['soil_temperature'])
        eintrag('surface', 'soil_temperature_c', [round(v - 273.15, 4) for v in temperatur], 'namelist')
        nml_eintrag('surface', 'soil_moisture', 'soil_moisture')
    tief = nml.get('deep_soil_temperature')
    eintrag('surface', 'deep_soil_temperature_c', round(_namelist_zahl(tief) - 273.15, 4) if tief else None,
            'namelist' if tief else 'palm_default')
    return gruppen
