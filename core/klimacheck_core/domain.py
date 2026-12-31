"""Domainaufbau für den LES-Lauf: vertikales Gitter und homogene Puffer.

Projektentscheidungen 2026-11-11 (docs/palm/sparsamer-aufbau-100m.md, 8.4–8.6):

* Der gemeinsame Höhenanker der Szenarien ist eine Untergrenze für h_max
  (höchste Oberkante aus Gebäuden und Kronen im Fall).
* Der Streckungsbeginn ergibt sich aus h_max, Relief und feinem Puffer,
  mit einer Untergrenze von 20 m über dem Modellnullpunkt.
  Die alten PALM-Parameter dz_stretch_level / dz_stretch_factor / dz_max gelten
  auch für PALM-meteo. Zielhöhe mindestens hoehe_faktor · h_max + Relief
  (Standardfaktor 7,5 nach Zheng et al. 2021).
* Puffer luv, lee und seitlich mit homogener Oberfläche, schrittweise zu
  erweitern und auf Stabilität über den Tag zu testen; in der GUI ausblendbar
  (Maske `kern`).

Höhenstufen: PALM (init_grid.f90) und ungepatchtes PALM-meteo
(palmmeteo_stdplugins/setup.py) beginnen die Streckung nach unterschiedlichen
Bedingungen. Der Fallbau wählt ein ganzzahliges Vielfaches von dz als
Streckungsbeginn und vergleicht die nachgebildeten Höhenstufen beider Verfahren.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .meldungen import Laufzeitfehler, Meldung
from .standort import Baum, Standort, modell_zu_welt, welt_zu_modell


def h_max(standorte: list[Standort], dz: float | None = None) -> float:
    """Höchste Oberkante aus Gebäuden, Schattendächern und Vegetation über alle Szenarien."""
    from .vegetation import hoehe_max
    werte = [0.0]
    for s in standorte:
        werte.append(float(np.nanmax(s.gebaeude_hoehe)) if s.gebaeude_hoehe.size else 0.0)
        werte.append(hoehe_max(s))
        if s.schattendach_unterkante is not None:
            h = s.schattendach_unterkante[s.schattendach_unterkante > 0]
            if h.size:
                z = dz or 1.0  # Standard von vertikales_gitter; im Fallbau gilt die gewählte dz_m.
                werte.append(float((np.ceil(h.max() / z) + 1) * z))
    return max(werte)


def _zu_palm(dz, nz, level, faktor, dz_max):
    """zu(1..nz) nach PALM init_grid.f90 (alte Streckungsparameter)."""
    start = int((level - dz / 2.0) / dz) * dz + dz / 2.0          # auf zu-Ebene abgebildet
    zu = [0.0, dz / 2.0]
    dzs = dz
    for k in range(2, nz + 1):
        if start <= zu[k - 1]:
            dzs = min(dzs * faktor, dz_max)
        zu.append(zu[k - 1] + dzs)
    return np.array(zu[1:])


def _zu_palmmeteo(dz, nz, level, faktor, dz_max):
    """z_levels nach PALM-meteo setup.py."""
    z = [dz * 0.5]
    dzs, gestartet = dz, False
    for _ in range(1, nz):
        if gestartet or z[-1] + dzs >= level:
            dzs = min(dzs * faktor, dz_max)
            gestartet = True
        z.append(z[-1] + dzs)
    return np.array(z)


MINDEST_STRECKHOEHE_M = 20.0


def vertikales_gitter(hmax: float, dz: float = 1.0, fein_puffer: float = 5.0,
                      faktor: float = 1.08, dz_max: float = 4.0, hoehe_faktor: float = 7.5,
                      mindest_hoehe: float = 30.0, nz_vielfaches: int = 1, relief: float = 0.0) -> dict:
    """Parameter für PALM (&initialization_parameters) und PALM-meteo (domain:).

    nz_vielfaches: nz auf ein Vielfaches aufrunden (Zerlegung für den FFT-Löser).
    relief: Geländeunterschied im Gebiet (m). Die Objekte stehen bis zu `relief` höher als der
    tiefste Punkt; feines Gitter und Gesamthöhe zählen ab dort. PALM-meteo verlangt, dass die
    Streckung über Gelände plus Oberkante plus nscl_free (3) Ebenen beginnt (setup_staticdriver.py).
    """
    if faktor > 1.12:
        raise Meldung("msg.case_build.stretch_factor_too_large",
                      "Streckfaktor über 1,12 (PALM-Doku: Diskretisierungsfehler)", max=1.12, stretch_factor=float(faktor))
    streckhoehe = max(MINDEST_STRECKHOEHE_M, hmax + relief + fein_puffer)
    level = math.ceil(streckhoehe / dz) * dz                      # ganzzahliges Vielfaches von dz
    if level <= 1.5 * dz:
        level = 2 * dz                                             # PAC0216: nicht in der Bodenschicht
    ziel = max(hoehe_faktor * hmax + relief, mindest_hoehe, level + 4 * dz)
    nz = int(level / dz) + 1
    while True:
        zu = _zu_palm(dz, nz, level, faktor, dz_max)
        dz_oben = zu[-1] - zu[-2] if nz > 1 else dz
        if zu[-1] + dz_oben / 2.0 >= ziel and nz % nz_vielfaches == 0:
            break
        nz += 1
    zm = _zu_palmmeteo(dz, nz, level, faktor, dz_max)
    if np.max(np.abs(zu - zm)) > 0.1 * dz:
        raise Laufzeitfehler("msg.case_build.vertical_levels_mismatch_palm_meteo", "Höhenstufen PALM und PALM-meteo weichen ab (DRV0005)")
    oben = zu[-1] + dz_oben / 2.0
    return {
        "dz": dz, "nz": nz, "dz_stretch_level": level, "dz_stretch_factor": faktor,
        "dz_max": dz_max, "zu": zu, "oberrand": oben, "h_max": hmax, "relief": relief,
        "fein_bis": level, "rayleigh_damping_height": round(2.0 / 3.0 * zu[-1], 1),
    }


def _seiten(richtung: float | None, grenzwinkel: float = 67.5) -> dict:
    """Ordnet N/O/S/W 'luv', 'lee' oder 'seite' zu (Windrichtung meteorologisch = Herkunft). Ohne Richtung
    (Windstille ohne Richtung, creu 24.12.2026) sind alle Seiten 'seite'; die Breiten setzt der Fallbau gleich."""
    if richtung is None:
        return {s: "seite" for s in ("nord", "ost", "sued", "west")}
    rolle = {}
    for seite, normal in (("nord", 0.0), ("ost", 90.0), ("sued", 180.0), ("west", 270.0)):
        d = abs((richtung - normal + 180.0) % 360.0 - 180.0)
        rolle[seite] = "luv" if d < grenzwinkel else ("lee" if d > 180.0 - grenzwinkel else "seite")
    return rolle


def fft_guenstig(n: int) -> bool:
    """True, wenn n nur aus 2, 3, 5, 7 und höchstens je einmal 11 und 13 besteht (PALM-Doku PAC0203)."""
    for p in (2, 3, 5, 7):
        while n % p == 0:
            n //= p
    for p in (11, 13):
        if n % p == 0:
            n //= p
    return n == 1


def puffer_zellen(form: tuple[int, int], zelle: float, richtung: float, luv: float, lee: float,
                  seite: float, vielfaches: int = 1, fft: bool = False) -> tuple[dict, dict]:
    """Pufferbreiten in Zellen je Himmelsrichtung.

    form = (Zeilen, Spalten) des Kerns. Die Gesamtpunktzahl je Richtung wird auf ein
    Vielfaches von `vielfaches` aufgerundet (Zerlegung auf die Kerne); der Rest geht
    auf die Lee-Seite, sonst je zur Hälfte auf die Seitenpuffer. Mit fft=True wird
    zusätzlich so lange erhöht, bis die FFT-Länge (bei nicht-zyklischen Rändern
    Punktzahl - 1, fft_xy_mod.f90) günstig ist (PAC0203).
    """
    rolle = _seiten(richtung)
    breite = {"luv": luv, "lee": lee, "seite": seite}
    n = {k: int(round(breite[r] / zelle)) for k, r in rolle.items()}
    for a, b, n0 in (("west", "ost", form[1]), ("sued", "nord", form[0])):
        gesamt = n0 + n[a] + n[b]
        punkte = gesamt
        while punkte % vielfaches or (fft and not fft_guenstig(punkte - 1)):
            punkte += 1
        rest = punkte - gesamt
        if rolle[a] == "lee" or rolle[b] == "lee":
            n[a if rolle[a] == "lee" else b] += rest
        else:
            n[a] += rest // 2
            n[b] += rest - rest // 2
    return n, rolle


SEITEN = ("west", "sued", "ost", "nord")

# Schmaler Rand der Oberflächenrechnung (creu 25.12.2026, Teil 4a-B; DECISIONS „Schmaler Rand“). Die Oberflächen-
# rechnung berechnet keine Strömung und braucht keinen Windpuffer. PALM rechnet aber mit zyklischen Rändern
# (modules.f90 bc_lr/bc_ns = 'cyclic'). Zwei Befunde im Quelltext: ein Gebäude direkt am Rand erhält seine Außenwand
# an der Gegenseite (surface_data_handling.f90, Wände über die Geisterzellen; topography_mod.f90 exchange_horiz_int),
# und Strahlen, die seitlich das Gebiet verlassen, zählen als Himmel (radiation_model_mod.f90 raytrace_segment,
# „no vertical surfaces at lateral boundaries“). Regel je Seite: zwischen ausgewerteter Fläche und Modellrand
# mindestens RAND_ABSTAND_M; vorhandene, nicht ausgewertete Umgebung zählt mit, der Rest wird homogener Rasen; ganz
# außen immer mindestens RAND_RASEN_MIN_M Rasen. Unabhängig von Haushöhe und Wind; nicht einstellbar.
RAND_ABSTAND_M = 10.0
RAND_RASEN_MIN_M = 2.0
RAND_RASEN_MIN_ZELLEN = 2


def rand_oberflaeche(form: tuple[int, int], zelle: float, umgebung_zellen: dict | None = None,
                     vielfaches: int = 1) -> dict:
    """Rasenstreifen je Seite für den schmalen Rand der Oberflächenrechnung (RAND_ABSTAND_M, RAND_RASEN_MIN_M).

    form = (Zeilen, Spalten) des Gebiets vor dem Rand, einschließlich der Umgebung; umgebung_zellen: Zellen echter
    Umgebung je Seite, die nicht ausgewertet werden (fall_bauen.paket_laden). Rasen je Seite = max(2 m, 10 m −
    Umgebung), auf volle Zellen aufgerundet, mindestens RAND_RASEN_MIN_ZELLEN. Danach je Achse auf eine gerade Punktzahl
    und ein Vielfaches von `vielfaches` (Zerlegung) aufgerundet; die Zusatzzellen gehen in den Rasen, je zur Hälfte auf
    beide Seiten, ein ungerader Rest nach Ost bzw. Nord. Zurück: zellen (gerechnet), regel_zellen (vor der Rundung),
    umgebung_m und rasen_m je Seite."""
    u = {s: int((umgebung_zellen or {}).get(s, 0)) for s in SEITEN}
    umgebung_m = {s: u[s] * zelle for s in SEITEN}
    regel = {s: max(RAND_RASEN_MIN_ZELLEN,
                    math.ceil(round(max(RAND_RASEN_MIN_M, RAND_ABSTAND_M - umgebung_m[s]) / zelle, 9)))
             for s in SEITEN}
    n = dict(regel)
    schritt = max(1, int(vielfaches))
    for a, b, n0 in (("west", "ost", form[1]), ("sued", "nord", form[0])):
        gesamt = n0 + n[a] + n[b]
        punkte = gesamt
        while punkte % schritt or punkte % 2:
            punkte += 1
        rest = punkte - gesamt
        n[a] += rest // 2
        n[b] += rest - rest // 2
    return {"zellen": n, "regel_zellen": regel, "umgebung_m": {s: round(umgebung_m[s], 6) for s in SEITEN},
            "rasen_m": {s: round(n[s] * zelle, 6) for s in SEITEN}}


def puffer_stetig(stunden, faktor: float, hm: float) -> dict | None:
    """Pufferbreiten je Seite aus dem Wind (DECISIONS W3, Puffer „stetig“, creu 23.12.2026).

    stunden: (Wind in Bezugshöhe, Richtung im Modellrahmen in Grad meteorologisch) je Stunde, die PALM als Randwert
    erhält (Zeiten der synthetischen YAML, Anfang bis Ende); Richtung None/NaN bei Wind 0. Je Stunde
    u = −|U|·sin θ, v = −|U|·cos θ; Zustrom West = max(u, 0), Ost = max(−u, 0), Süd = max(v, 0), Nord = max(−v, 0),
    Abstrom die Gegenseite. B = größter Zustrom über Seiten und Stunden; E und A je Seite = Maximum ÷ B (auf 12
    Stellen gerundet, damit Haupt- und Zwischenrichtungen ohne Rundungsreste genau 0 oder 1 ergeben); Breite =
    h_max · max(F·E, 2·F·A, F/2). Ein fester Faktor auf |U| (Bezugshöhe statt Messhöhe) ändert E und A nicht.
    Zurück None bei B = 0 (windstill: Rückfall auf den stufigen Puffer mit der festen Richtung des Falls)."""
    zu = dict.fromkeys(SEITEN, 0.0)
    ab = dict.fromkeys(SEITEN, 0.0)
    for wind, richtung in stunden:
        if not wind or richtung is None or not np.isfinite(richtung) or wind <= 0:
            continue
        th = np.radians(float(richtung))
        u, v = -float(wind) * float(np.sin(th)), -float(wind) * float(np.cos(th))
        for seite, w in (("west", max(u, 0.0)), ("ost", max(-u, 0.0)), ("sued", max(v, 0.0)), ("nord", max(-v, 0.0))):
            zu[seite] = max(zu[seite], w)
        for seite, w in (("ost", max(u, 0.0)), ("west", max(-u, 0.0)), ("nord", max(v, 0.0)), ("sued", max(-v, 0.0))):
            ab[seite] = max(ab[seite], w)
    b = max(zu.values())
    if b <= 0.0:
        return None
    e = {k: round(zu[k] / b, 12) for k in SEITEN}
    a = {k: round(ab[k] / b, 12) for k in SEITEN}
    breite = {k: hm * max(faktor * e[k], 2 * faktor * a[k], faktor / 2) for k in SEITEN}
    return {"breite_m": breite, "E": e, "A": a, "B": b}


def puffer_gleichmaessig(faktor: float, hm: float) -> dict:
    """Pufferart „gleichmäßig“ (creu 25.12.2026, nur LES): auf allen vier Seiten dieselbe Breite N × h_max, unabhängig
    von Windrichtung und -geschwindigkeit. Form wie puffer_stetig für puffer_zellen_stetig: A überall 0, damit der
    Rest einer Achse (Zerlegung, günstige FFT-Länge) je zur Hälfte auf beide Seiten geht."""
    return {"breite_m": {k: hm * faktor for k in SEITEN}, "A": dict.fromkeys(SEITEN, 0.0)}


# Günstige FFT-Länge beim stetigen Puffer (creu 24.12.2026, PAC0203): höchstens so viel Zuschlag an Punkten je Achse.
# Liebig, kc_liebig_ist_v0_2_0_3: fft_y mit 479 (Primzahl) rund 20,5 % der Rechenzeit; pauschales Aufrunden
# (FFT_RUNDUNG) wäre zu teuer (296 → 344, +16 %).
FFT_ZUSCHLAG_MAX = 0.06


def fft_punkte(punkte: int, vielfaches: int = 1, zuschlag_max: float = FFT_ZUSCHLAG_MAX) -> int:
    """Punktzahl einer Achse mit günstiger FFT-Länge (Punkte − 1, fft_guenstig): die nächste Punktzahl, die ein
    Vielfaches von `vielfaches` und günstig ist, wenn sie höchstens `zuschlag_max` größer ist; sonst unverändert."""
    if fft_guenstig(punkte - 1):
        return punkte
    schritt = max(1, vielfaches)
    q = punkte + schritt
    while q - punkte <= round(zuschlag_max * punkte, 9):
        if fft_guenstig(q - 1):
            return q
        q += schritt
    return punkte


# FFT-Anpassung (creu 25.12.2026, Nachtrag „LES schneller“, nur LES, beide Pufferarten): PALM 25.10.1 lässt ungleiche
# Teilgebiete zu (init_pegrid.f90, check_subdomain_uniformity; gesperrt nur für den Mehrgitterlöser, PAC0239) und
# verlangt gerade Punktzahlen nur bei zyklischen Rändern (check_parameters.f90, PAC0071/PAC0072). Bei nichtzyklischen
# Rändern plant fft_xy_mod.f90 FFTW_REDFT00 über nx + 1 Punkte; PAC0203 prüft nx = Punkte − 1. Darum gilt hier jede ganze
# Punktzahl je Achse; „kleiner“ nimmt die nächste günstige Länge nach unten, „groesser“ nach oben, „keine“ die
# gewünschte Punktzahl. Der Unterschied geht gleichmäßig auf die gegenüberliegenden Seiten (ein ungerader Rest auf Ost
# bzw. Nord). Keine Obergrenze für den Unterschied; über FFT_HINWEIS_ABWEICHUNG je Achse ein Hinweis.
FFT_ANPASSUNGEN = ("kleiner", "groesser", "keine")
FFT_HINWEIS_ABWEICHUNG = 0.10
FFT_UNTEN_MAX = 3                              # weitere günstige Größen nach unten zur Auswahl (Schritte nach „kleiner“)
ACHSEN = {"x": ("west", "ost"), "y": ("sued", "nord")}


def primfaktoren(n: int) -> list[int]:
    """Primfaktoren von n aufsteigend, mit Wiederholung (n ≥ 1; 1 ergibt [])."""
    aus, p = [], 2
    while p * p <= n:
        while n % p == 0:
            aus.append(p)
            n //= p
        p += 1
    if n > 1:
        aus.append(n)
    return aus


def fft_punkte_anpassen(gesamt: int, anpassung: str, unten: int = 0) -> int:
    """Punktzahl einer Achse nach der FFT-Anpassung: „kleiner“ die größte Punktzahl ≤ gesamt mit günstiger Länge
    (fft_guenstig(Punkte − 1)), mit unten > 0 so viele günstige Größen weiter nach unten; „groesser“ die kleinste
    Punktzahl ≥ gesamt mit günstiger Länge; „keine“ gesamt."""
    if anpassung not in FFT_ANPASSUNGEN:
        raise ValueError(f"FFT-Anpassung {anpassung!r} unbekannt")
    if anpassung == "keine":
        return gesamt
    if anpassung == "groesser":
        p = gesamt
        while not fft_guenstig(p - 1):
            p += 1
        return p
    p, schritte = gesamt, 0
    while p > 2:
        if fft_guenstig(p - 1):
            if schritte == unten:
                return p
            schritte += 1
        p -= 1
    raise ValueError(f"keine günstige FFT-Länge unter {gesamt}")


def fft_groessen_unten(punkte: int, anzahl: int = FFT_UNTEN_MAX) -> list[int]:
    """Die nächsten `anzahl` Punktzahlen mit günstiger Länge unterhalb von punkte (absteigend)."""
    aus, p = [], punkte - 1
    while len(aus) < anzahl and p > 2:
        if fft_guenstig(p - 1):
            aus.append(p)
        p -= 1
    return aus


def fft_zellen(form: tuple[int, int], gewuenscht: dict, anpassung: str, unten: dict | None = None) -> tuple[dict, dict]:
    """Zellen je Seite nach der FFT-Anpassung, ausgehend vom gewünschten Puffer (Zellen je Seite).

    form = (Zeilen, Spalten) des Kerns; unten = {"x": k, "y": k}, k = 0 … FFT_UNTEN_MAX weitere günstige Größen nach
    unten (nur „kleiner“). Rückgabe (Zellen je Seite, Angaben je Achse: gewünschte und gerechnete Punktzahl, FFT-Länge
    mit Primfaktoren, Abweichung). Wird ein Puffer dabei kleiner als 0 Zellen: ValueError."""
    n = {k: int(gewuenscht[k]) for k in SEITEN}
    achsen = {}
    for achse, (a, b), n0 in (("x", ACHSEN["x"], form[1]), ("y", ACHSEN["y"], form[0])):
        gesamt = n0 + n[a] + n[b]
        punkte = fft_punkte_anpassen(gesamt, anpassung, int((unten or {}).get(achse, 0)))
        diff = punkte - gesamt
        halb = int(diff / 2)                     # gegen null gerundet: ein ungerader Rest geht auf Ost bzw. Nord
        n[a] += halb
        n[b] += diff - halb
        if n[a] < 0 or n[b] < 0:
            raise ValueError(f"FFT-Anpassung {anpassung}: Puffer {achse} unter 0 Zellen")
        achsen[achse] = {"gewuenscht": gesamt, "gerechnet": punkte, "laenge": punkte - 1,
                         "faktoren": primfaktoren(punkte - 1), "guenstig": fft_guenstig(punkte - 1),
                         "abweichung": round(diff / gesamt, 6)}
    return n, achsen


def puffer_zellen_stetig(form: tuple[int, int], zelle: float, breite: dict, abstrom: dict, vielfaches: int = 1,
                         fft: bool = False) -> dict:
    """Zellen je Seite für den stetigen Puffer (puffer_stetig): Rundung wie puffer_zellen, danach je Achse die nächste
    günstige FFT-Länge, wenn sie höchstens FFT_ZUSCHLAG_MAX (6 %) mehr Punkte kostet (fft_punkte, creu 24.12.2026);
    der Rest einer Achse geht auf die Seite mit dem größeren A, bei Gleichstand je zur Hälfte (DECISIONS W3)."""
    n = {k: int(round(breite[k] / zelle)) for k in SEITEN}
    for a, b, n0 in (("west", "ost", form[1]), ("sued", "nord", form[0])):
        gesamt = n0 + n[a] + n[b]
        punkte = gesamt
        while punkte % vielfaches or (fft and not fft_guenstig(punkte - 1)):
            punkte += 1
        punkte = fft_punkte(punkte, vielfaches)
        rest = punkte - gesamt
        if abstrom[a] != abstrom[b]:
            n[a if abstrom[a] > abstrom[b] else b] += rest
        else:
            n[a] += rest // 2
            n[b] += rest - rest // 2
    return n


def ausschneiden(s: Standort, z0: int, z1: int, s0: int, s1: int) -> Standort:
    """Zeilen z0:z1, Spalten s0:s1 (halboffen, Zeile 0 = Norden) eines Standorts.

    Bäume bleiben erhalten, wenn ihre Krone (bzw. ihr Punkt) den Ausschnitt berührt.
    breite/laenge werden nicht umgerechnet (kein CRS-Werkzeug in core).
    """
    ny, nx = s.form
    if not (0 <= z0 < z1 <= ny and 0 <= s0 < s1 <= nx):
        raise Meldung("msg.case_build.subset_outside_raster",
                      f"Ausschnitt {[z0, z1, s0, s1]} außerhalb des Rasters {s.form}",
                      subset=[int(z0), int(z1), int(s0), int(s1)], shape=list(s.form))
    z = s.zelle
    u0, v0 = s0 * z, (ny - z1) * z                     # neue Modellecke im alten Modellrahmen
    u1, v1 = s1 * z, (ny - z0) * z
    x0, y0 = (float(w) for w in modell_zu_welt(s, u0, v0))   # gedrehtes Gitter: entlang der Modellachsen

    def innen(x, y, rand):
        u, v = welt_zu_modell(s, x, y)
        return u0 - rand <= u <= u1 + rand and v0 - rand <= v <= v1 + rand
    cut = lambda a: None if a is None else a[..., z0:z1, s0:s1].copy()
    pfl = [dict(p) for p in s.pflanzen if innen(p["x"], p["y"], 15)]
    bleiben = [Baum(**vars(b)) for b in s.baeume if innen(b.x, b.y, b.kronenradius or 0)]
    return replace(s, x0=x0, y0=y0, gebaeude_hoehe=cut(s.gebaeude_hoehe), boden_code=cut(s.boden_code), boden_typ=cut(s.boden_typ),
                   boden_profil_code=cut(s.boden_profil_code),
                   herkunft=cut(s.herkunft), gelaende=cut(s.gelaende), baeume=bleiben,
                   veg_typ=cut(s.veg_typ), veg_hoehe=cut(s.veg_hoehe), gebaeude_typ=cut(s.gebaeude_typ),
                   gruen_eg=cut(s.gruen_eg), gruen_og=cut(s.gruen_og), gruen_dach=cut(s.gruen_dach),
                   gruen_dach_art=cut(s.gruen_dach_art),
                   wand_code=cut(s.wand_code), dach_code=cut(s.dach_code), veg_lad=cut(s.veg_lad),
                   veg_lai=cut(s.veg_lai), pflanzen=pfl,
                   schattendach_unterkante=cut(s.schattendach_unterkante), schattendach_code=cut(s.schattendach_code),
                   kronen_lad=cut(s.kronen_lad), kronen_bad=cut(s.kronen_bad))


def horizontal_verfeinern(s: Standort, faktor: int) -> Standort:
    """Zellen unterteilen und ihren Inhalt erhalten. Lage, Fläche und metrische Objekte bleiben erhalten."""
    raster = {}
    for feld, wert in vars(s).items():
        if isinstance(wert, np.ndarray):
            raster[feld] = np.repeat(np.repeat(wert, faktor, axis=-2), faktor, axis=-1)
    return replace(s, zelle=s.zelle / faktor, **raster)


def mit_puffer(s: Standort, richtung: float, luv: float, lee: float, seite: float,
               boden_code: int, vielfaches: int = 1, fft: bool = False,
               zellen: dict | None = None) -> tuple[Standort, np.ndarray, dict]:
    """Standort mit homogenen Puffern (in m) und Kernmaske für Auswertung und GUI.

    Reihe 0 des Rasters ist Norden (wie im Standortpaket). Baumkoordinaten sind
    absolut im Paket-CRS und bleiben gültig; x0/y0 werden verschoben (bei gedrehtem Gitter
    entlang der Modellachsen), breite/laenge nicht (Umrechnung im Aufrufer, core hat kein CRS-Werkzeug).
    richtung: Windrichtung im Modellrahmen (bei gedrehtem Gitter: geografisch − drehung_grad).
    vielfaches: Punktzahl je Richtung aufrunden (siehe puffer_zellen); fft: zusätzlich so, dass
    PALM keine ungünstigen Primfaktoren meldet (PAC0203, siehe puffer_zellen).
    zellen: schon bestimmte Zellen je Seite (stetiger Puffer, puffer_zellen_stetig; DECISIONS W3); dann gelten
    richtung/luv/lee/seite nicht, rollen ist None.
    """
    if zellen is None:
        n, rolle = puffer_zellen(s.form, s.zelle, richtung, luv, lee, seite, vielfaches, fft)
    else:
        n, rolle = dict(zellen), None
    pad = ((n["nord"], n["sued"]), (n["west"], n["ost"]))
    geb = np.pad(s.gebaeude_hoehe, pad, constant_values=0.0)
    bod = np.pad(s.boden_code, pad, constant_values=boden_code)
    her = np.pad(s.herkunft, pad, constant_values=2)
    gel = None if s.gelaende is None else np.pad(s.gelaende, pad, mode="edge")
    kern = np.pad(np.ones(s.form, bool), pad, constant_values=False)
    def opt(a, w):
        return None if a is None else np.pad(a, ((0, 0),) * (a.ndim - 2) + pad, constant_values=w)
    x0, y0 = (float(w) for w in modell_zu_welt(s, -n["west"] * s.zelle, -n["sued"] * s.zelle))
    neu = replace(s, x0=x0, y0=y0,
                  gebaeude_hoehe=geb, boden_code=bod, boden_typ=opt(s.boden_typ, 0),
                  boden_profil_code=opt(s.boden_profil_code, 0), herkunft=her, gelaende=gel,
                  baeume=[Baum(**vars(b)) for b in s.baeume],
                  veg_typ=opt(s.veg_typ, 0), veg_hoehe=opt(s.veg_hoehe, 0.0),
                  gebaeude_typ=opt(s.gebaeude_typ, 0), pflanzen=[dict(p) for p in s.pflanzen],
                  gruen_eg=opt(s.gruen_eg, 0.0), gruen_og=opt(s.gruen_og, 0.0), gruen_dach=opt(s.gruen_dach, 0.0),
                  gruen_dach_art=opt(s.gruen_dach_art, 0),
                  wand_code=opt(s.wand_code, 0), dach_code=opt(s.dach_code, 0),
                  veg_lad=opt(s.veg_lad, 0.0), veg_lai=opt(s.veg_lai, 0.0),
                  schattendach_unterkante=opt(s.schattendach_unterkante, 0.0), schattendach_code=opt(s.schattendach_code, 0),
                  kronen_lad=opt(s.kronen_lad, 0.0), kronen_bad=opt(s.kronen_bad, 0.0))
    return neu, kern, {"rollen": rolle, "zellen": n}
