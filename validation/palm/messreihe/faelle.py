#!/usr/bin/env python3
"""Fälle der Messreihe: Name, Prozesse, Vorlage, Änderungen an der Parameterdatei, Treiber.

Alle Fälle nutzen die Legacy-Szene v0.8 (100 x 100 m). Bezug für die
Genauigkeitsvergleiche ist m_x8 (1 m, Strahlung alle 60 s, 3 Reflexionen).
"""
GROSS = {"nx                   = 99,": "nx                   = 299,",
         "ny                   = 99,": "ny                   = 199,"}

FAELLE = [
    # A Skalierung, gleicher Fall wie kc_hof100 (2 Prozesse)
    dict(id="m_x8",  X=8,  vorlage="tag", aend={}, treiber="1m", aktiv="d3# svfout"),
    # an Kerngruppen gebunden (Intel-Hybrid: P = schnelle Kerne, je ein Thread; E = sparsame Kerne)
    dict(id="m_p8",  X=8,  vorlage="tag", aend={}, treiber="1m", kerne="P"),
    dict(id="m_e8",  X=8,  vorlage="tag", aend={}, treiber="1m", kerne="E"),
    dict(id="m_e16", X=16, vorlage="tag", aend={}, treiber="1m", kerne="E"),
    # ungebunden
    dict(id="m_x16", X=16, vorlage="tag", aend={}, treiber="1m"),
    # 100 Zellen je Richtung: 32 Prozesse lassen sich nicht aufteilen (100 = 2*2*5*5); 20 = 4 x 5 geht
    dict(id="m_x20", X=20, vorlage="tag", aend={"end_time           = 0.0,": "end_time           = 0.0,\n    npex               = 4,\n    npey               = 5,"}, treiber="1m"),
    # Wiederholungen des Bezugsfalls (Streuung zwischen Läufen)
    dict(id="m_x8_w1", X=8, vorlage="tag", aend={}, treiber="1m"),
    dict(id="m_x8_w2", X=8, vorlage="tag", aend={}, treiber="1m"),
    # Größeres Gebiet 300 x 200 m (Legacy-Szene gestreckt, nur für Laufzeit)
    dict(id="m_g8",  X=8,  vorlage="tag", aend=GROSS, treiber="g"),
    dict(id="m_g16", X=16, vorlage="tag", aend=GROSS, treiber="g"),
    dict(id="m_g24", X=24, vorlage="tag", aend={**GROSS, "end_time           = 0.0,": "end_time           = 0.0,\n    npex               = 6,\n    npey               = 4,"}, treiber="g"),
    # Durchsatz: drei gleichzeitige Läufe (nur über durchsatz.sh starten)
    dict(id="m_d1", X=8, vorlage="tag", aend={}, treiber="1m"),
    dict(id="m_d2", X=8, vorlage="tag", aend={}, treiber="1m"),
    dict(id="m_d3", X=8, vorlage="tag", aend={}, treiber="1m"),
    # B Abstriche, alle mit 8 Prozessen
    dict(id="m_svfin",  X=8, vorlage="tag", aend={}, treiber="1m", aktiv="d3# svfin", svf_von="m_x8"),
    dict(id="m_rad300", X=8, vorlage="tag", aend={"dt_radiation         = 60.0,": "dt_radiation         = 300.0,"}, treiber="1m"),
    dict(id="m_ref1",   X=8, vorlage="tag", aend={"nrefsteps            = 3,": "nrefsteps            = 1,"}, treiber="1m"),
    dict(id="m_ray",    X=8, vorlage="tag", aend={"nrefsteps            = 3,": "nrefsteps            = 3,\n    raytrace_discrete_azims = 40,\n    raytrace_discrete_elevs = 20,"}, treiber="1m"),
    dict(id="m_dx2",    X=8, vorlage="tag", aend={"nx                   = 99,": "nx                   = 49,",
                                                  "ny                   = 99,": "ny                   = 49,",
                                                  "nz                   = 40,": "nz                   = 20,",
                                                  "dx                   = 1.0,": "dx                   = 2.0,",
                                                  "dy                   = 1.0,": "dy                   = 2.0,",
                                                  "dz                   = 1.0,": "dz                   = 2.0,"}, treiber="2m"),
    # C Atmosphärenfenster: 6 h Oberflächenmodus bis 12 UTC, dann 15 min Atmosphäre
    dict(id="m_rans_l", X=8, vorlage="fenster", aend={}, treiber="1m"),
    dict(id="m_rans_e", X=8, vorlage="fenster", aend={"turbulence_closure   = 'tke-l',": "turbulence_closure   = 'tke-e',"}, treiber="1m"),
    dict(id="m_les",    X=8, vorlage="fenster", aend={"turbulence_closure   = 'tke-l',": "turbulence_closure   = '1.5-order',",
                                                  "end_time           = 900.0,": "end_time           = 900.0,\n    create_disturbances = .T.,"}, treiber="1m"),
]

if __name__ == "__main__":
    import sys
    from pathlib import Path
    basis = Path(__file__).resolve().parent
    jobs = basis.parent / "JOBS"
    for f in FAELLE:
        s = (basis / f"vorlage_{f['vorlage']}_p3d").read_text()
        for alt, neu in f["aend"].items():
            if alt not in s:
                sys.exit(f"{f['id']}: Zeile nicht gefunden: {alt}")
            s = s.replace(alt, neu)
        ziel = jobs / f["id"] / "INPUT"
        ziel.mkdir(parents=True, exist_ok=True)
        (ziel / f"{f['id']}_p3d").write_text(s)
        print(f"{f['id']}\t{f['X']}\t{f.get('aktiv', 'd3#')}\t{f['treiber']}\t{f.get('svf_von') or '-'}\t{f.get('kerne') or '-'}")
