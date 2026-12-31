"""Schattenreichweite je Himmelsrichtung im Auswertefenster (Sonnenhöhe über einer Mindesthöhe).

  python3 schattenreichweite.py [--breite 50.94] [--laenge 6.96] [--tag 2026-07-20] [--mindest 30] [--hoehe 20]

Ein Gebäude der Höhe H im Abstand d in Richtung der Sonne beschattet den Bezugspunkt, wenn
d <= H / tan(Sonnenhöhe). Ausgegeben wird je Richtung das Maximum der Komponente von H / tan(e)
in Sonnenrichtung über das Fenster, als Vielfaches von H. Sonnenstand: Deklination und
Zeitgleichung als Fourierreihe im Jahreswinkel, Stundenwinkel aus wahrer Ortszeit; 5-min-Schritte.
Näherung für die Planung des Gebiets, keine astronomische Präzision.
"""
import argparse
import math
from datetime import date


def sonne(breite, laenge, tag_im_jahr, stunde_utc):
    phi = math.radians(breite)
    g = 2 * math.pi / 365 * (tag_im_jahr - 1 + (stunde_utc - 12) / 24)
    dekl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    zgl = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    ha = math.radians((stunde_utc * 60 + zgl + 4 * laenge) / 4 - 180)
    hoehe = 90 - math.degrees(math.acos(math.sin(phi) * math.sin(dekl)
                                        + math.cos(phi) * math.cos(dekl) * math.cos(ha)))
    azimut = (math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(phi)
                                      - math.tan(dekl) * math.cos(phi))) + 180) % 360
    return hoehe, azimut


def reichweite(breite, laenge, tag: date, mindest=30.0, schritt_min=5):
    r = {"nord": 0.0, "ost": 0.0, "sued": 0.0, "west": 0.0}
    fenster = []
    for m in range(0, 24 * 60, schritt_min):
        e, az = sonne(breite, laenge, tag.timetuple().tm_yday, m / 60)
        if e < mindest:
            continue
        fenster.append(m / 60)
        l = 1 / math.tan(math.radians(e))
        n, o = l * math.cos(math.radians(az)), l * math.sin(math.radians(az))
        r["nord"], r["sued"] = max(r["nord"], n), max(r["sued"], -n)
        r["ost"], r["west"] = max(r["ost"], o), max(r["west"], -o)
    return r, (min(fenster), max(fenster)) if fenster else None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--breite", type=float, default=50.94)
    ap.add_argument("--laenge", type=float, default=6.96)
    ap.add_argument("--tag", default="2026-07-20")
    ap.add_argument("--mindest", type=float, default=30.0)
    ap.add_argument("--hoehe", type=float, default=20.0)
    a = ap.parse_args(argv)
    r, f = reichweite(a.breite, a.laenge, date.fromisoformat(a.tag), a.mindest)
    if f is None:
        print(f"Kein Zeitfenster mit Sonnenhöhe mindestens {a.mindest:g}° am {a.tag}.")
        return 0
    print(f"Fenster {f[0]:.2f}–{f[1]:.2f} h UTC")
    for k, v in r.items():
        print(f"{k:5s} {v:5.2f} H = {v * a.hoehe:5.1f} m bei H = {a.hoehe} m")
    return 0


if __name__ == "__main__":
    main()
