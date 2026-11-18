#!/usr/bin/env python3
"""Mittigen Referenzausschnitt bis 50 × 50 m als neues Standortpaket schreiben.

Kein PALM-/palm_csd-Import und kein Modellstart. Externe Quell- und Zielpfade
benötigen die konkrete Nutzerfreigabe nach AGENTS.local.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.domain import ausschneiden  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket, pruefe, schreibe_paket  # noqa: E402

PAKETDATEIEN = (
    "paket.json", "gebaeude_hoehe_m.tif", "boden_code.tif", "herkunft.tif",
    "gelaende_m.tif", "veg_typ.tif", "veg_hoehe_m.tif", "gebaeude_typ.tif",
    "gruen_eg.tif", "gruen_og.tif", "gruen_dach.tif", "gruen_dach_art.tif",
    "wand_code.tif", "dach_code.tif", "veg_lad.tif", "veg_lai.tif",
    "materialien.json", "pflanzen.json", "baeume.gpkg",
)


def summen(ordner: Path) -> dict:
    return {n: hashlib.sha256((ordner / n).read_bytes()).hexdigest()
            for n in PAKETDATEIEN if (ordner / n).is_file()}


def mittig(s, kante_m=50.0, ausdehnung=None):
    """Gittertreu ausschneiden; bei ungerader Differenz halbe Zelle nach Nord/West.

    Die Kantenlänge wird auf volle vorhandene Zellen abgerundet. Koordinaten
    beziehen sich auf die neue Südwestecke; die Drehung bleibt erhalten.
    """
    if not math.isfinite(kante_m) or not 0 < kante_m <= 50:
        raise ValueError("Kantenlänge muss größer als 0 und höchstens 50 m sein")
    if not math.isfinite(s.zelle) or s.zelle <= 0:
        raise ValueError("Zellgröße muss endlich und positiv sein")
    n = math.floor(kante_m / s.zelle)
    if n < 1:
        raise ValueError("Kantenlänge kleiner als eine vorhandene Rasterzelle")
    ny, nx = s.form
    e = list(ausdehnung) if ausdehnung is not None else [0, ny, 0, nx]
    if (len(e) != 4 or any(not isinstance(v, int) or isinstance(v, bool) for v in e)
            or not (0 <= e[0] < e[1] <= ny and 0 <= e[2] < e[3] <= nx)):
        raise ValueError("Ungültige dynamik_ausdehnung des Quellpakets")
    if n > min(e[1] - e[0], e[3] - e[2]):
        raise ValueError("Quellgebiet kleiner als die angeforderte Kantenlänge")
    z0 = e[0] + (e[1] - e[0] - n) // 2
    s0 = e[2] + (e[3] - e[2] - n) // 2
    fenster = [z0, z0 + n, s0, s0 + n]
    neu = ausschneiden(s, *fenster)
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(s.epsg, 4326, always_xy=True).transform(neu.x0, neu.y0)
    return replace(neu, name=f"{s.name}_mitte_{n * s.zelle:g}m", breite=lat, laenge=lon), fenster


def erzeugen(ziel, *, paket=None, legacy=False, kante_m=50.0):
    """Neues Paket samt Quellprüfsummen; Quelle vor/nach Einlesen auf Änderung prüfen."""
    if (paket is None) == (not legacy):
        raise ValueError("Genau eine Quelle angeben: paket oder legacy")
    ziel = Path(ziel).expanduser().resolve()
    if ziel.is_relative_to(REPO):
        raise ValueError("Rasterpakete gehören außerhalb des Code-Repositorys")
    if ziel.exists():
        raise FileExistsError(f"Ziel existiert bereits: {ziel}")
    if legacy:
        sys.path.insert(0, str(REPO / "validation" / "palm"))
        from legacy_standort import GEOMETRIE, standort_aus_legacy
        quelle = {"art": "synthetische Legacy-Szene", "pfad": str(GEOMETRIE),
                  "sha256": hashlib.sha256(GEOMETRIE.read_bytes()).hexdigest()}
        standort = standort_aus_legacy()
        if hashlib.sha256(GEOMETRIE.read_bytes()).hexdigest() != quelle["sha256"]:
            raise RuntimeError("Legacy-Geometrie während des Einlesens geändert")
        kopf = {}
    else:
        paket = Path(paket).expanduser().resolve()
        if ziel.is_relative_to(paket) or paket.is_relative_to(ziel):
            raise ValueError("Quell- und Zielordner müssen getrennt liegen")
        vorher = summen(paket)
        kopf = json.loads((paket / "paket.json").read_text(encoding="utf-8"))
        standort = lade_paket(paket)
        if summen(paket) != vorher:
            raise RuntimeError("Quellpaket während des Einlesens geändert; kein Ausschnitt geschrieben")
        quelle = {"art": "Standortpaket", "pfad": str(paket), "sha256": vorher,
                  "paket_kopf": kopf}
    neu, fenster = mittig(standort, kante_m, kopf.get("dynamik_ausdehnung"))
    befunde = pruefe(neu, lade_katalog())
    if befunde:
        raise ValueError("Ausschnitt nicht verwendbar: " + "; ".join(befunde))
    commit = subprocess.check_output(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    herkunft = {
        "quelle": quelle, "code_commit": commit,
        "werkzeug_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "kante_vorgabe_m": kante_m, "kante_tatsaechlich_m": neu.form[0] * neu.zelle,
        "quellfenster_zeilen_spalten": fenster,
        "verfahren": "Mitte des dynamischen Gebiets, sonst des vollständigen Pakets; "
                     "gittertreuer Ausschnitt ohne Skalierung und ohne Höhenverschiebung",
        "grenze": "Technischer Prüffall; abgeschnittene Gebäude und fehlende Umgebung möglich. "
                  "Kein Nachweis repräsentativer Standortströmung oder Maßnahmenwirkung.",
        "baumregel": "Bestehende domain.ausschneiden-Regel: Parameterbäume mit Kronenüberlappung, "
                     "PALM-Baumpunkte mit 15 m Rand (bestehende Auswahlregel, keine gemessene Kronenweite).",
    }
    # Ausschließlich neue Ziele; kein bestehendes Paket überschreiben.
    print(f"Schreibe neues Referenzpaket: {ziel}")
    ziel.mkdir(parents=True, exist_ok=False)
    kopf_extra = {k: kopf[k] for k in ("zeitzone", "hoehenbezug") if k in kopf}
    kopf_extra.update(dynamik_ausdehnung=[0, neu.form[0], 0, neu.form[1]],
                     lage_bezug="Südwestecke des Ausschnitts", referenzausschnitt=herkunft)
    schreibe_paket(neu, ziel, kopf_extra=kopf_extra, quellen=[quelle])
    (ziel / "HERKUNFT.md").write_text(
        "# Herkunft des technischen Referenzausschnitts\n\n"
        f"Quelle: `{quelle['pfad']}`. Quellprüfsummen, ursprüngliche Kopfdaten einschließlich "
        "vorhandener Quellen-/Lizenzangaben und Verarbeitung stehen in `paket.json`. "
        "Es wurde keine neue Herkunft oder Lizenz ermittelt.\n\n"
        f"Verarbeitung: {herkunft['verfahren']}. Fenster: {fenster}; Zeile 0 = Modell-Nord. "
        f"Kantenlänge: {neu.form[0] * neu.zelle:g} m. "
        "Bei ungerader Zellzahldifferenz liegt die Mitte eine halbe Zelle nach Nord/West. "
        "Alle Rasterfelder, Materialdefinitionen und die Drehung bleiben erhalten; "
        "Breite/Länge werden für die neue Südwestecke berechnet.\n\n"
        f"Baumauswahl: {herkunft['baumregel']}\n\n"
        f"Grenze: {herkunft['grenze']} Ein späterer PALM-Lauf benötigt separat festgelegte "
        "Randbedingungen, Puffer, Initialisierung und Dauer. Dieses Werkzeug startet keinen Lauf.\n",
        encoding="utf-8")
    manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(ziel.iterdir()) if p.is_file()}
    (ziel / "MANIFEST.sha256").write_text(
        "".join(f"{wert}  {name}\n" for name, wert in manifest.items()), encoding="utf-8")
    return neu, herkunft


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    quelle = ap.add_mutually_exclusive_group(required=True)
    quelle.add_argument("--paket", type=Path)
    quelle.add_argument("--legacy", action="store_true")
    ap.add_argument("--ziel", required=True, type=Path)
    ap.add_argument("--kante-m", type=float, default=50.0)
    a = ap.parse_args()
    neu, _ = erzeugen(a.ziel, paket=a.paket, legacy=a.legacy, kante_m=a.kante_m)
    print(f"Erstellt: {neu.name}, {neu.form[1] * neu.zelle:g} × {neu.form[0] * neu.zelle:g} m; kein Modelllauf")


if __name__ == "__main__":
    main()
