"""Vegetationsdarstellungen und ihr gemeinsamer Adapter auf die PALM-Felder LAD/BAD.

Das Bearbeitungsformat ist von PALM unabhängig; lad_bad_feld() bündelt die Übersetzung nach PALM
(Felder [zlad, Zeile, Spalte], Zeile 0 = Norden wie im Standortpaket; palm_treiber dreht).
Die Darstellungen lassen sich in einem Standort mischen; sie sind keine Bedienungsstufen
(Einfach, Unterricht, Forschung) und legen keine Werkzeugrechte fest:

  1 Zellvegetation (Legacy-Logik)
      Raster veg_typ (0 keine, 1 Baum, 2 Hecke) und veg_hoehe [m], mit Pinsel bemalbar.
      Übersetzung wie validation/palm/schulhof_synthetisch.py (szene_legacy):
      Baum LAD 1,0 m²/m³ für 0,4·h <= z <= h, Hecke LAD 2,0 m²/m³ für z <= h.
      Diese LAD-Werte und die 40-%-Regel sind Annahmen ohne Messgrundlage.
      Optional: veg_lad gibt die Hecken-LAD je Zelle vor (z. B. aus Literatur-LAI / Höhe),
      veg_typ 3 (Bestand) mit veg_lai: LAD-Profil von palm_csd (palm_baum.lad_flaeche).
  2 Parameterbaum
      standort.Baum: Höhe, Kronenansatz, Kronenradius, Dichteklasse -> Rotationsellipsoid,
      LAD aus dem Materialkatalog (kronendichte_lad_m2_m3, mit Herkunft in der Materialdatenbank).
  3 PALM-Baum
      standort.pflanzen: Gattung, Position und wahlweise Höhe, Kronendurchmesser,
      Stammdurchmesser, LAI, Form. LAD und BAD erzeugt der Baumgenerator von PALM
      (palm_csd), siehe palm_baum.py; fehlende Werte aus der projekteigenen
      Baumbibliothek (mit Literaturquelle) oder den palm_csd-Vorgaben.

Zellvegetation, Bestand und Parameterbäume erzeugen nur LAD, kein BAD. Aufgelöste Kronenvolumen
nimmt der Adapter über kronenvolumen.lagen_ueber_grund entgegen, getrennt von Baumgeneratoren.
Überlagerung: je Zelle und Höhe das Maximum. Kein Laub unterhalb der Gebäudehöhe einer Zelle.
"""
from __future__ import annotations

import numpy as np

from . import kronenvolumen, materialbestand

# Legacy-Hof (schulhof_synthetisch.szene_legacy): LAD in m²/m³ und Kronenansatz als Anteil der Höhe, Annahmen;
# Werte aus der Materialdatenbank (regeln, ADR 0006 Entscheidung 9)
LEGACY_BAUM_LAD = materialbestand.regel("LEGACY_BAUM_LAD")["wert"]
LEGACY_BAUM_ANSATZ = materialbestand.regel("LEGACY_BAUM_ANSATZ")["wert"]
LEGACY_HECKE_LAD = materialbestand.regel("LEGACY_HECKE_LAD")["wert"]
VEG_KEINE, VEG_BAUM, VEG_HECKE, VEG_BESTAND = 0, 1, 2, 3


def zlad_achse(hoehe_max: float, dz: float, mindest_ebenen: int = 0) -> np.ndarray:
    """Höhen der LAD-Achse auf den PALM-Zellmitten: 0, dz/2, 3dz/2, ..."""
    n = max(int(np.ceil(hoehe_max / dz)), mindest_ebenen - 1)
    return np.append(0.0, dz / 2 + dz * np.arange(n)).astype(np.float32)


def _zellmitten(s):
    """Zellmitten in Modellkoordinaten (Ursprung x0/y0, ungedreht); Zeile 0 = Norden."""
    ny, nx = s.form
    xc = s.x0 + (np.arange(nx) + 0.5) * s.zelle
    yc = s.y0 + (np.arange(ny)[::-1] + 0.5) * s.zelle            # Zeile 0 = Norden
    return np.meshgrid(xc, yc)


def _modell(s, x, y):
    """Weltkoordinaten eines Punkts in die Modellkoordinaten von _zellmitten (bei Drehung)."""
    if not getattr(s, "drehung_grad", 0.0):
        return x, y
    from .standort import welt_zu_modell
    u, v = welt_zu_modell(s, x, y)
    return s.x0 + float(u), s.y0 + float(v)


def _stammzelle(s, x, y):
    from .standort import welt_zu_modell
    u, v = welt_zu_modell(s, x, y)
    ze, sp = s.form[0] - 1 - int(np.floor(v / s.zelle)), int(np.floor(u / s.zelle))
    return (ze, sp) if 0 <= ze < s.form[0] and 0 <= sp < s.form[1] else None


def dach_schichten(s, dz: float) -> np.ndarray:
    """Schichten, die PALM je Zelle über dem lokalen Gelände mit Gebäude füllt (wie palm_treiber.gebaeude_schichten
    mit dem Gelände des Treibers); Dachbäume beginnen dort (A4, A8, creu 28.12.2026)."""
    from .palm_treiber import gebaeude_ids, gebaeude_schichten
    geb = s.gebaeude_hoehe > 0
    terrain = s.gelaende if s.gelaende is not None else np.zeros(s.form)
    if s.gelaende_ursprung_m_nhn is not None:
        terrain = terrain - float(terrain.min())
    return gebaeude_schichten(terrain, np.where(geb, s.gebaeude_hoehe, 0.0), np.where(geb, gebaeude_ids(geb), 0), dz)


def _dachhoehe(s, x, y) -> float:
    z = _stammzelle(s, x, y)
    return float(s.gebaeude_hoehe[z]) if z is not None else 0.0


def hoehe_max(s) -> float:
    """Höchste Vegetationsoberkante aller Stufen [m]."""
    if s.kronen_lad is not None:
        aktiv = (s.kronen_lad > 0).any(axis=(1, 2))
        if s.kronen_bad is not None:
            aktiv |= (s.kronen_bad > 0).any(axis=(1, 2))
        return float(np.max(np.flatnonzero(aktiv) + 1, initial=0) * s.kronen_dz_m)
    h = [0.0]
    if s.veg_hoehe is not None and s.veg_typ is not None and np.any(s.veg_typ > 0):
        h.append(float(np.max(np.where(s.veg_typ > 0, s.veg_hoehe, 0.0))))
    h += [b.hoehe + (_dachhoehe(s, b.x, b.y) if b.auf_dach else 0.0) for b in s.baeume if b.hoehe is not None]
    if s.pflanzen:
        from .palm_baum import aufgeloest
        h += [float(aufgeloest(p)[0]["hoehe"]) + (_dachhoehe(s, p["x"], p["y"]) if p.get("auf_dach") else 0.0)
              for p in s.pflanzen]
    return max(h)


def lad_bad_feld(s, katalog: dict, dz: float):
    """(zlad, lad, bad, bericht) aus allen Vegetationsstufen; 0 = leer."""
    if s.kronen_lad is not None:
        if probleme := kronenvolumen.befunde(s):
            raise ValueError("\n".join(probleme))
        return kronenvolumen.lagen_ueber_grund(s, dz)
    ny, nx = s.form
    geb = s.gebaeude_hoehe
    palm = None
    dachk = dach_schichten(s, dz) if (any(b.auf_dach for b in s.baeume) or any(p.get("auf_dach") for p in s.pflanzen)) else None
    def k_dach(x, y):
        z = _stammzelle(s, x, y)
        return int(dachk[z]) if dachk is not None and z is not None else 0
    dach_palm = []                                 # (Index, LAD, BAD, Schichten, Bericht) der PALM-Dachbäume
    if s.pflanzen:
        from .palm_baum import lad_bad
        pfl = [dict(p, x=_modell(s, p["x"], p["y"])[0], y=_modell(s, p["x"], p["y"])[1]) for p in s.pflanzen]
        boden = [i for i, p in enumerate(s.pflanzen) if not p.get("auf_dach")]
        palm = lad_bad([pfl[i] for i in boden], ny, nx, dz, s.zelle, s.x0, s.y0) if boden else None
        for i, p in enumerate(s.pflanzen):
            if p.get("auf_dach"):
                l1, b1, n1, ber1 = lad_bad([pfl[i]], ny, nx, dz, s.zelle, s.x0, s.y0)
                k = k_dach(p["x"], p["y"])
                dach_palm.append((i, l1, b1, n1 + k, k, ber1[0]))
        berichte_alle = [None] * len(s.pflanzen)
        for i, b in zip(boden, palm[3] if palm else []):
            berichte_alle[i] = b
        for i, *_, k, b in dach_palm:
            berichte_alle[i] = dict(b, auf_dach=True, dach_schichten=k)
    mindest = max([palm[2] if palm else 0] + [n for _, _, _, n, _, _ in dach_palm])
    zlad = zlad_achse(max(hoehe_max(s), dz), dz, mindest)
    nz = len(zlad)
    lad = np.zeros((nz, ny, nx), dtype=np.float32)
    bad = np.zeros((nz, ny, nx), dtype=np.float32)

    # Stufe 1: Zellen
    hecken_hoehen = []
    if s.veg_typ is not None:
        vt, vh = s.veg_typ, s.veg_hoehe
        # B7 (creu 28.12.2026): Hecken mit eigenem veg_lad rechnen ganze Schichten (Schichtmitte <= Höhe, mindestens
        # eine) mit LAD · eingegebene / gerechnete Höhe, damit der Blattflächenindex bleibt; ohne veg_lad unverändert
        eigen = (vt == VEG_HECKE) & (s.veg_lad > 0) if s.veg_lad is not None else np.zeros(s.form, bool)
        n_eigen = np.where(eigen, np.maximum(np.floor(vh / dz + 0.5 + 1e-9), 1), 0).astype(int)
        for hh in sorted(set(vh[eigen].tolist())):
            sel = eigen & (vh == hh)
            hecken_hoehen.append({"hoehe_m": float(hh), "hoehe_gerechnet_m": float(n_eigen[sel][0] * dz),
                                  "zellen": int(sel.sum())})
        for k, z in enumerate(zlad):
            baum = (vt == VEG_BAUM) & (z >= LEGACY_BAUM_ANSATZ * vh) & (z <= vh)
            hecke = (vt == VEG_HECKE) & (z <= vh) & ~eigen
            eigen_k = eigen & (k <= n_eigen)
            if eigen_k.any():
                lad[k][eigen_k] = np.maximum(lad[k][eigen_k], (s.veg_lad * vh / np.maximum(n_eigen * dz, dz))[eigen_k])
            lad[k][baum] = np.maximum(lad[k][baum], LEGACY_BAUM_LAD)
            hl = np.where(s.veg_lad > 0, s.veg_lad, LEGACY_HECKE_LAD) if s.veg_lad is not None else LEGACY_HECKE_LAD
            lad[k][hecke] = np.maximum(lad[k][hecke], (hl[hecke] if np.ndim(hl) else hl))
        if np.any(vt == VEG_BESTAND):
            from .palm_baum import lad_flaeche
            best = vt == VEG_BESTAND
            lb = lad_flaeche(np.where(best, vh, 0.0), np.where(best, s.veg_lai, 0.0), dz, s.zelle)
            n = min(len(lb), nz)
            lad[:n] = np.maximum(lad[:n], lb[:n])

    # Stufe 2: Parameterbäume (Ellipsoid)
    X, Y = _zellmitten(s)
    werte = katalog["kronendichte_lad_m2_m3"]
    baumberichte = []
    for b in s.baeume:
        if None in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte):
            baumberichte.append(None)
            continue
        hz = (b.hoehe - b.kronenansatz) / 2
        # Dachbaum (A4): Höhen ab der Dachoberkante an der Stammzelle, auf ganze Schichten wie PALM
        aufsatz = k_dach(b.x, b.y) * dz if b.auf_dach else 0.0
        zc = aufsatz + b.kronenansatz + hz
        bx, by = _modell(s, b.x, b.y)
        d2 = (X - bx) ** 2 + (Y - by) ** 2
        schichten = []
        for k, z in enumerate(zlad):
            q = 1 - ((z - zc) / hz) ** 2
            if q <= 0:
                continue
            innen = (d2 <= (b.kronenradius ** 2) * q) & (geb < z)
            lad[k][innen] = np.maximum(lad[k][innen], werte[b.dichte])
            if k >= 1 and (d2 <= (b.kronenradius ** 2) * q).any():
                schichten.append(k)
        if not schichten:
            # Keine Schichtmitte in der Krone: die senkrechte Sehne des Ellipsoids
            # je Rasterspalte auf die nächste freie Schicht verteilen (LAD · dz bleibt).
            i, j = np.nonzero(d2 < b.kronenradius ** 2)
            halb = hz * np.sqrt(1 - d2[i, j] / b.kronenradius ** 2)
            frei = np.maximum(0.0, zc + halb - np.maximum(zc - halb, geb[i, j]))
            ebene = np.maximum(int(np.ceil(zc / dz)), np.searchsorted(zlad, geb[i, j], side="right"))
            nutzbar = (frei > 0) & (ebene < nz)
            pos = (ebene[nutzbar], i[nutzbar], j[nutzbar])
            lad[pos] = np.maximum(lad[pos], werte[b.dichte] * frei[nutzbar] / dz)
            schichten = np.unique(ebene[nutzbar]).tolist()
        baumberichte.append({"oberkante_gerechnet_m": float(max(schichten) * dz - aufsatz),
                             "kronenunterkante_gerechnet_m": float((min(schichten) - 1) * dz - aufsatz),
                             **({"auf_dach": True} if b.auf_dach else {})} if schichten else {})

    # Stufe 3: PALM-Bäume (palm_csd, PALM-Orientierung -> Kartenorientierung)
    berichte = []
    if palm:
        l3, b3, n3, _ = palm
        lad[:n3] = np.maximum(lad[:n3], l3[:, ::-1, :])
        bad[:n3] = np.maximum(bad[:n3], b3[:, ::-1, :])
    # PALM-Dachbäume: um die Gebäudeschichten der Stammzelle angehoben; im Treiber senkt B1 das Laub über dem Dach
    # wieder ab, die über die Dachkante ragende Krone bleibt auf derselben Höhe (A4)
    for _, l1, b1, n, k, ber in dach_palm:
        m1 = len(l1)
        lad[k:k + m1] = np.maximum(lad[k:k + m1], l1[:, ::-1, :])
        bad[k:k + m1] = np.maximum(bad[k:k + m1], b1[:, ::-1, :])
    if s.pflanzen:
        berichte = berichte_alle             # gerechnete Höhen der Dachbäume ab Dachoberkante

    ueber = zlad[:, None] > geb[geb > 0][None, :]
    lad[:, geb > 0] = np.where(ueber, lad[:, geb > 0], 0.0)
    bad[:, geb > 0] = np.where(ueber, bad[:, geb > 0], 0.0)
    return zlad, lad, bad, {"palm_baeume": berichte, "hecken_hoehen": hecken_hoehen, "baeume": baumberichte}


def lad_feld(s, katalog: dict, dz: float):
    """(zlad, lad) wie lad_bad_feld, ohne BAD."""
    zlad, lad, _, _ = lad_bad_feld(s, katalog, dz)
    return zlad, lad
