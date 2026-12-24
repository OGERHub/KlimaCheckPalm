"""Zuordnung eigener Messreihen zu Standort und Stationslage (Projektleiter 22.12.2026, Festlegung 6).

Bevor eine eigene Messreihe in einem Fall verwendet wird, braucht sie einen Standort und die Lage der Station
(Breite/Länge WGS84 oder Rechts-/Hochwert mit EPSG); daraus die 1-km-Zelle in EPSG:3034 (standort.zelle_aus_lage).
Messhöhen je Größe kommen aus Rezept bzw. HERKUNFT, nicht fest; die Windhöhe ist die Bezugshöhe des
Log-Windprofils (antrieb.SimpleForcing.wind_hoehe_m). Die Angaben stehen im Protokoll (<name>_protokoll.json:
standort, station_lage, zelle_3034, messhoehen_m) und in HERKUNFT.md. Zuordnen geht beim Import (antrieb_bauen.py,
station_antrieb.py, reihe_bauen.py csv) oder nachträglich (reihe_bauen.py zuordnen, speicher.messreihe_zuordnen).
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

from .meldungen import Meldung
from .standort import zelle_aus_lage

GROESSEN = ("wind", "t", "rh", "wasser")

# Schnitt 0.2 (DECISIONS W4 und W6, umgesetzt 23.12.2026): entfallene TRY-Projektauszüge, archiviert unter
# <KC_DATEN>/archiv/reihen-0.1/. Rezepte und Projekte, die darauf zeigen, werden nicht umgestellt; sie melden es.
ENTFALLEN_0_2 = frozenset(f"projekte/{p}/klima/{n}/{n}_protokoll.json" for p in ("liebig", "steinmuehle")
                          for n in ("try2015_hitze", "try2015_spitze", "try2045_hitze"))
ENTFALLEN_TEXT = "Reihe mit dem Schnitt 0.2 entfallen, Gesamtreihe mit Periode verwenden"


def entfallen(pfad) -> str | None:
    """Kennung projekte/<p>/klima/<n>/<n>_protokoll.json, wenn pfad auf eine mit dem Schnitt 0.2 entfallene Reihe
    zeigt (auch über ../<projekt>/… eines Projekts an fremdem Standort), sonst None."""
    teile = Path(pfad).expanduser().resolve().parts
    kennung = "/".join(("projekte",) + teile[-4:]) if len(teile) >= 4 else ""
    return kennung if kennung in ENTFALLEN_0_2 else None


def entfallen_meldung(pfad) -> None:
    """Meldung (DE/EN über den Code msg.forcing.series_removed_0_2), wenn pfad auf eine entfallene Reihe zeigt."""
    kennung = entfallen(pfad)
    if kennung:
        raise Meldung("msg.forcing.series_removed_0_2", ENTFALLEN_TEXT, series=kennung, nur_protokoll={"path": str(pfad)})


def messhoehe_pruefen(k, v) -> float:
    """Messhöhe einer Größe (m über Grund): endliche Zahl über 0 bis 200 m, sonst Meldung."""
    if k not in GROESSEN or isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 < v <= 200:
        raise Meldung("msg.forcing.measurement_height_invalid", f"Messhöhe {k}: Zahl über 0 bis 200 m", quantity=str(k))
    return float(v)


def zuordnung(standort: str, lage: dict, messhoehen_m: dict | None = None) -> dict:
    """Geprüfte Zuordnung: Standort (Projektname), Stationslage, Zelle, Messhöhen (m über Grund)."""
    if not isinstance(standort, str) or not re.fullmatch(r"[A-Za-z0-9_\-]{1,80}", standort):
        raise Meldung("msg.forcing.series_site_required", "Standort der Messreihe fehlt oder ist ungültig")
    zelle = zelle_aus_lage(lage)
    hoehen = {k: messhoehe_pruefen(k, v) for k, v in (messhoehen_m or {}).items()}
    return {"standort": standort, "station_lage": dict(lage), "zelle_3034": zelle, "messhoehen_m": hoehen}


def herkunft_text(z: dict, woher: str) -> str:
    lage = z["station_lage"]
    ort = (f"{lage['breite']}° N, {lage['laenge']}° O (WGS84)" if "breite" in lage else
           f"Rechtswert {lage['rechtswert']} m, Hochwert {lage['hochwert']} m (EPSG:{lage['epsg']})")
    hoehen = ", ".join(f"{k} {v:g} m" for k, v in z["messhoehen_m"].items()) or "nicht angegeben"
    if "wind" not in z["messhoehen_m"]:       # Messhöhen optional, die Windannahme aber nicht still (Projektleiter 22.12.2026, A3)
        hoehen += "; Windmesshöhe fehlt: im Fallbau gilt die Annahme 10 m (fall.json antrieb.wind_hoehe_herkunft)"
    return (f"\n## Standort und Stationslage\n\n- Standort: {z['standort']}\n- Lage der Station: {ort}\n"
            f"- Zelle (EPSG:3034, 1 km): Rechtswert {z['zelle_3034']['rechtswert']}, Hochwert {z['zelle_3034']['hochwert']}\n"
            f"- Messhöhen über Grund: {hoehen}\n- Angaben: {woher}\n")


def strahlung_nach_zuordnung(protokoll: dict) -> str:
    """Strahlungsabschnitt für HERKUNFT.md nach einer Zuordnung, mit der neuen Lage eingestuft; leer ohne Strahlung oder
    ohne begrenzte Stunden (Abschlusskorrektur creu 24.12.2026)."""
    from .antrieb import strahlung_text
    from .reihen_import import strahlung_bericht
    s = strahlung_bericht(protokoll)
    if s is None or not s["begrenzt"]:
        return ""
    return ("\n## Strahlung (nach Zuordnung)\n\n- Mit der zugeordneten Stationslage eingestuft; ersetzt die frühere "
            "Angabe zur Strahlung in dieser Datei.\n" + strahlung_text(s))


def zuordnen(protokoll: Path, z: dict, woher: str, daten: Path | None = None) -> None:
    """Zuordnung nachträglich ins Protokoll schreiben und in HERKUNFT.md daneben vermerken.

    Beide Pfade müssen aufgelöst (Symlinks verfolgt) innerhalb der Datenwurzel daten liegen (Vorgabe KC_DATEN,
    ablage.wurzel). Protokoll und HERKUNFT.md werden gemeinsam geschrieben: beide als Nachbardatei vorbereiten,
    dann ersetzen; scheitert das zweite Ersetzen, wird das erste zurückgenommen (keine halbe Zuordnung;
    Projektleiter 22.12.2026, C5). Zwischendateien mit eindeutigem Namen (tempfile im Zielordner, nach dem Ersetzen
    oder bei einem Fehler entfernt); die ganze Zuordnung (lesen, schreiben, gegebenenfalls zurücknehmen) läuft unter
    einer exklusiven Sperre (fcntl.flock) auf den Ordner der Reihe selbst, damit überlappende Zuordnungen nicht
    gemischt werden (Nachauftrag 22.12.2026, K7). Keine Sperrdatei: im Ordner liegen danach nur Protokoll und
    HERKUNFT.md, ein späteres reihe_bauen.py --ersetzen findet keine fremde Datei (K8).

    Hat die Reihe Stunden mit begrenzter Strahlung, hängt die Zuordnung den Strahlungsabschnitt mit der neuen Lage
    eingestuft an, mit dem Vermerk, dass er die frühere Angabe ersetzt; ohne begrenzte Stunden kein Eintrag
    (Abschlusskorrektur creu 24.12.2026)."""
    import fcntl
    import os
    import tempfile
    if daten is None:
        from . import ablage
        daten = ablage.wurzel()
    wurzel = Path(daten).resolve()
    protokoll = Path(protokoll)
    ziele = [protokoll.resolve(), (protokoll.parent / "HERKUNFT.md").resolve()]
    if any(not p.is_relative_to(wurzel) for p in ziele):
        raise Meldung("msg.forcing.series_path_outside_data",
                      "Messreihe oder HERKUNFT.md liegt (aufgelöst) außerhalb der Datenwurzel KC_DATEN",
                      nur_protokoll={"path": str(protokoll)})
    p_ziel, h_ziel = ziele

    def vorbereiten(ziel: Path, inhalt: bytes) -> Path:
        fd, name = tempfile.mkstemp(dir=ziel.parent, prefix=f".{ziel.name}.", suffix=".zuordnung")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(inhalt)
        except BaseException:
            Path(name).unlink(missing_ok=True)
            raise
        return Path(name)

    sperre = os.open(p_ziel.parent, os.O_RDONLY | os.O_DIRECTORY)   # Ordner innerhalb der Datenwurzel (oben geprüft)
    try:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        alt_p = p_ziel.read_bytes()
        d = json.loads(alt_p.decode("utf-8"))
        d.update(z, zuordnung_am=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        alt_h = h_ziel.read_text(encoding="utf-8") if h_ziel.exists() else None
        inhalte = [json.dumps(d, ensure_ascii=False, indent=1) + "\n",
                   (alt_h if alt_h is not None else f"# Herkunft: {protokoll.stem}\n").rstrip("\n") + "\n"
                   + herkunft_text(z, woher) + strahlung_nach_zuordnung(d)]
        temp: list[Path] = []
        try:
            for ziel, inhalt in zip(ziele, inhalte):
                temp.append(vorbereiten(ziel, inhalt.encode("utf-8")))
            os.replace(temp[0], p_ziel)
            try:
                os.replace(temp[1], h_ziel)
            except BaseException:
                zurueck = vorbereiten(p_ziel, alt_p)    # Protokoll zurück, HERKUNFT.md unverändert
                temp.append(zurueck)
                os.replace(zurueck, p_ziel)
                raise
        finally:
            for t in temp:
                t.unlink(missing_ok=True)
    finally:
        os.close(sperre)                                 # gibt die Sperre frei


def argumente(ap) -> None:
    """Optionen für Standort, Stationslage und Messhöhen an einen argparse-Parser hängen."""
    ap.add_argument("--standort", help="Standort (Projektname), dem die Messreihe zugeordnet ist")
    lage = ap.add_mutually_exclusive_group()
    lage.add_argument("--lage-wgs84", nargs=2, type=float, metavar=("BREITE", "LAENGE"), help="Lage der Station (WGS84)")
    lage.add_argument("--lage", nargs=2, type=float, metavar=("RECHTSWERT", "HOCHWERT"), help="Lage der Station; mit --epsg")
    ap.add_argument("--epsg", type=int, help="EPSG-Code zu --lage")
    ap.add_argument("--messhoehe", action="append", default=[], metavar="GROESSE=M",
                    help=f"Messhöhe über Grund je Größe ({', '.join(GROESSEN)}), z. B. wind=8")


def aus_argumenten(a) -> dict | None:
    """Zuordnung aus den Optionen; None, wenn weder Standort noch Lage angegeben ist."""
    if not (a.standort or a.lage_wgs84 or a.lage):
        if a.messhoehe:
            raise SystemExit("--messhoehe nur zusammen mit --standort und Lage")
        return None
    if not a.standort or not (a.lage_wgs84 or a.lage):
        raise SystemExit("Zuordnung: --standort und die Lage (--lage-wgs84 oder --lage mit --epsg) gemeinsam angeben")
    if a.lage and not a.epsg:
        raise SystemExit("--lage braucht --epsg")
    lage = ({"breite": a.lage_wgs84[0], "laenge": a.lage_wgs84[1]} if a.lage_wgs84 else
            {"rechtswert": a.lage[0], "hochwert": a.lage[1], "epsg": a.epsg})
    hoehen = {}
    for m in a.messhoehe:
        k, gleich, v = m.partition("=")
        try:
            hoehen[k.strip()] = float(v)
        except ValueError:
            raise SystemExit(f"--messhoehe {m!r}: GROESSE=M") from None
        if not gleich:
            raise SystemExit(f"--messhoehe {m!r}: GROESSE=M")
    return zuordnung(a.standort, lage, hoehen)
