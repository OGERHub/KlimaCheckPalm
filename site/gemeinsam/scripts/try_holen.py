#!/usr/bin/env python3
"""DWD-Testreferenzjahre (TRY 2017) für einen Ort mit dem eigenen Konto aus dem Klimaberatungsmodul holen und ablegen.

Jeder Nutzer meldet sich mit seinem eigenen Konto an (kostenfrei, einmalig beim DWD einzurichten). Das Skript fragt
Benutzername und Passwort beim Aufruf ab, speichert beides nicht und fragt die beiden Zustimmungen des Portals
(Nutzungsbedingungen AGB/Disclaimer, Datenschutzinformation) ausdrücklich ab. Danach wählt es die 1-km-Gitterzelle,
die den Ort enthält, lässt das Portal die ZIP erzeugen, lädt sie, meldet sich ab und legt die Dateien ab:

    <KC_DATEN>/gemeinsam/klima/try/<kachel>/   TRY…_<kachel>_{Jahr,Somm,Wint}.dat, Handbuch, eingaben.sha256, HERKUNFT.md

Aufruf:
    $PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge> [--benutzer NAME] [--trocken]
    $PY site/gemeinsam/scripts/try_holen.py --paket <KC_DATEN>/projekte/<p>/paket [--trocken]   # Gebietsmitte
    $PY site/gemeinsam/scripts/try_holen.py --zip <im Browser geladene ZIP> [--lage …]   # nur ablegen

Ablauf im Portal (gelesen am 15.11.2026 aus https://kunden.dwd.de/obt/, js/base.js, js/main.js, checkout.jsp):
1. Anmeldung: POST https://kunden.dwd.de/obt/ (Formular username, password, agb, datenschutz).
2. Zellen: POST rest/categories/eub/products/TRY/coordinates mit {minX, minY, maxX, maxY} in EPSG:3034
   (Kartenprojektion des Portals); Antwort [{id, x, y}], id = f"{x}{y}", x/y wie Rechts-/Hochwert im TRY-Kopf.
3. Auftrag: POST rest/categories/eub/products/TRY/zipJobs mit {coordinates: [{id, x, y}]}; Antwort Auftragsnummer.
4. Status: GET rest/jobs/<nr>/status bis state == DONE; Ergebnis: GET rest/jobs/<nr>/result (ZIP).
5. Abmelden: POST rest/logout.
Ein Abruf je Aufruf, keine Schleifen über viele Orte. Nutzung der Daten: GeoNutzV, Quellenvermerk
„Quelle: Deutscher Wetterdienst (DWD) / Bundesinstitut für Bau-, Stadt- und Raumforschung (BBSR)“.
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import hashlib
import http.cookiejar
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
BASIS = "https://kunden.dwd.de/obt/"
REST = BASIS + "rest/"
QUELLENVERMERK = "Quelle: Deutscher Wetterdienst (DWD) / Bundesinstitut für Bau-, Stadt- und Raumforschung (BBSR)"
DAT = re.compile(r"TRY(\d{4})_(\w+?)_(Jahr|Somm|Wint)\.dat$")
AGENT = "KlimaCheck try_holen.py (Einzelabruf mit Nutzerkonto)"


def try_ordner() -> Path:
    import daten
    return daten.gemeinsam() / "klima" / "try"


def nach_3034(breite: float, laenge: float) -> tuple[float, float]:
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", "EPSG:3034", always_xy=True).transform(laenge, breite)


def zelle_waehlen(zellen: list[dict], x: float, y: float) -> dict:
    """Die Zelle, die den Ort (x, y) in EPSG:3034 enthält, nach der Rasterregel wie standort.zelle_3034
    (Zelle [k·1000, (k+1)·1000), Bezugspunkt Zellmitte); nicht der nächste Mittelpunkt (Projektleiter 22.12.2026, C1).
    Liefert das Portal diese Zelle nicht, Abbruch."""
    sys.path.insert(0, str(HIER.parents[2] / "core"))
    from klimacheck_core.standort import zelle_3034
    if not zellen:
        raise SystemExit("Das Portal liefert hier keine TRY-Zelle (außerhalb Deutschlands?)")
    soll = zelle_3034(x, y, 3034)
    z = next((c for c in zellen if c["x"] == soll["rechtswert"] and c["y"] == soll["hochwert"]), None)
    if z is None:
        raise SystemExit(f"Das Portal liefert die Zelle {soll['rechtswert']}/{soll['hochwert']} des Orts nicht; Ort prüfen")
    return {"id": str(z["id"]), "x": z["x"], "y": z["y"]}


# ---------------------------------------------------------------- Portal
class Portal:
    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def _anfrage(self, url, daten=None, art=None, methode=None):
        kopf = {"User-Agent": AGENT}
        if art:
            kopf["Content-Type"] = art
        req = urllib.request.Request(url, data=daten, headers=kopf, method=methode)
        with self.op.open(req, timeout=180) as r:
            return r.read(), r.headers

    def anmelden(self, benutzer: str, passwort: str) -> None:
        form = urllib.parse.urlencode({"username": benutzer, "password": passwort, "agb": "agb",
                                       "datenschutz": "datenschutz", "next": ""}).encode()
        self._anfrage(BASIS, form, "application/x-www-form-urlencoded", "POST")
        try:
            inhalt, kopf = self._anfrage(REST + "categories")
            json.loads(inhalt)
        except (urllib.error.HTTPError, ValueError):
            raise SystemExit("Anmeldung fehlgeschlagen (Benutzername oder Passwort falsch, oder Konto nicht freigeschaltet)")

    def zellen(self, x: float, y: float, rand: float = 600.0) -> list[dict]:
        bbox = {"minX": x - rand, "minY": y - rand, "maxX": x + rand, "maxY": y + rand}
        inhalt, _ = self._anfrage(REST + "categories/eub/products/TRY/coordinates", json.dumps(bbox).encode(),
                                  "application/json", "POST")
        return json.loads(inhalt)

    def zip_holen(self, zelle: dict, warte_s: int = 600) -> tuple[bytes, str]:
        inhalt, _ = self._anfrage(REST + "categories/eub/products/TRY/zipJobs",
                                  json.dumps({"coordinates": [zelle]}).encode(), "application/json", "POST")
        nr = inhalt.decode().strip().strip('"')
        if not nr.isdigit():
            raise SystemExit(f"Unerwartete Antwort auf den Auftrag: {nr[:80]!r}")
        ende = time.monotonic() + warte_s
        while True:
            st = json.loads(self._anfrage(REST + f"jobs/{nr}/status")[0])
            if st.get("state") == "DONE":
                break
            if st.get("state") in ("FAILED", "ERROR") or time.monotonic() > ende:
                raise SystemExit(f"Auftrag {nr} nicht fertig: {st}")
            time.sleep(2)
        daten, kopf = self._anfrage(REST + f"jobs/{nr}/result")
        name = re.search(r'filename="?([^";]+)', kopf.get("Content-Disposition", "") or "")
        return daten, name.group(1) if name else f"job_{nr}.zip"

    def abmelden(self) -> None:
        try:
            self._anfrage(REST + "logout", b"", "application/x-www-form-urlencoded", "POST")
        except Exception:                                       # Abmelden ist Höflichkeit, kein Fehlergrund
            pass


# ---------------------------------------------------------------- ablegen
def ablegen(inhalt: bytes, quelle_name: str, weg: str, lage=None, zelle=None, wurzel: Path | None = None) -> Path:
    try:
        z = zipfile.ZipFile(io.BytesIO(inhalt))
    except zipfile.BadZipFile:
        raise SystemExit("Keine ZIP-Datei")
    dats = [n for n in z.namelist() if DAT.search(n)]
    kacheln = {DAT.search(n).group(2) for n in dats}
    if len(kacheln) != 1:
        raise SystemExit(f"Erwartet genau eine Kachel mit TRY-Dateien, gefunden {sorted(kacheln) or 'keine'}")
    kachel = kacheln.pop()
    ziel = (wurzel or try_ordner()) / kachel
    if ziel.exists():
        raise SystemExit(f"{ziel} gibt es schon; die Kachel liegt vor")
    ziel.mkdir(parents=True)
    namen = []
    for n in z.namelist():
        base = Path(n).name                                     # flach, keine Pfade aus der ZIP
        if n.endswith("/") or not base or base.startswith("."):
            continue
        (ziel / base).write_bytes(z.read(n))
        namen.append(base)
    (ziel / "eingaben.sha256").write_text(
        "".join(f"{hashlib.sha256((ziel / n).read_bytes()).hexdigest()}  {n}\n" for n in sorted(namen)), encoding="utf-8")
    kopf = []
    for zeile in (ziel / Path(dats[0]).name).read_text(encoding="latin-1").splitlines():
        if zeile.startswith("Format"):
            break
        if zeile.strip():
            kopf.append(zeile.rstrip())
    jetzt = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    (ziel / "HERKUNFT.md").write_text(
        f"# Herkunft: DWD-Testreferenzjahre, Kachel {kachel}\n\n"
        "Ortsgenaue Testreferenzjahre (TRY 2017) von DWD und BBSR; Aufbau und Zeitbezug im TRY-Handbuch.\n\n"
        f"- **Bezugsweg:** {weg}\n"
        f"- **Abgelegt:** {jetzt} mit `site/gemeinsam/scripts/try_holen.py` aus `{quelle_name}`.\n"
        + (f"- **Angefragter Ort:** {lage[0]}° N, {lage[1]}° O (WGS84).\n" if lage else "")
        + (f"- **Gitterzelle:** {zelle['id']} (EPSG:3034, x {zelle['x']} m, y {zelle['y']} m).\n" if zelle else "")
        + f"- **Kennung im Dateinamen:** {kachel} (Bezugskoordinate der Zelle in WGS84, wie im Portal angezeigt).\n"
        "- **Dateikopf:**\n\n" + "\n".join(f"      {k}" for k in kopf) + "\n\n"
        "- **Nutzung:** GeoNutzV (geldleistungsfrei; Quellenvermerk Pflicht, Bearbeitung mit Veränderungshinweis). "
        f"Bei Weitergabe von Ergebnissen: „{QUELLENVERMERK}“. Quellen im KlimaCheck-Repository: "
        "`docs/literatur/literatur.bib`, Schlüssel `geonutzv`, `gmodg_try2017`.\n"
        "- **Prüfsummen:** `eingaben.sha256`.\n\nMessreihen daraus: `site/gemeinsam/scripts/reihe_bauen.py try`.\n",
        encoding="utf-8")
    print(f"abgelegt: {ziel} ({len(namen)} Dateien)")
    return ziel


def zustimmen(frage: str) -> bool:
    return input(f"{frage} [j/N] ").strip().lower() in ("j", "ja", "y", "yes")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ort = ap.add_mutually_exclusive_group()
    ort.add_argument("--lage", nargs=2, type=float, metavar=("BREITE", "LAENGE"), help="Ort in WGS84")
    ort.add_argument("--paket", type=Path, help="Standortpaket: Ort = Gebietsmitte aus der Georeferenz "
                     "(Projektleiter 22.12.2026, nicht paket.json breite/laenge)")
    ap.add_argument("--benutzer", help="Benutzername im Klimaberatungsmodul (sonst Abfrage)")
    ap.add_argument("--zip", type=Path, help="eine im Browser geladene ZIP nur ablegen")
    ap.add_argument("--trocken", action="store_true", help="nur anmelden und die Zelle zeigen, nichts laden")
    a = ap.parse_args(argv)
    if a.paket:
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
        from klimacheck_core.standort import lage_aus_paket
        lage = lage_aus_paket(a.paket)
        a.lage = [lage["breite"], lage["laenge"]]
        print(f"Gebietsmitte des Pakets {a.paket}: Zelle EPSG:3034 {lage['zelle_3034']}")
    if a.zip:
        ablegen(a.zip.read_bytes(), a.zip.name, "manueller Download aus dem Klimaberatungsmodul des DWD "
                "(https://kunden.dwd.de/obt/) mit dem Konto des Nutzers", tuple(a.lage) if a.lage else None)
        return 0
    if not a.lage:
        raise SystemExit("--lage BREITE LAENGE, --paket ORDNER oder --zip angeben")
    x, y = nach_3034(*a.lage)
    print(f"Ort {a.lage[0]}° N, {a.lage[1]}° O = EPSG:3034 x {x:.0f}, y {y:.0f}")
    print("Anmeldung im Klimaberatungsmodul des DWD mit deinem eigenen Konto (kostenfrei beim DWD einzurichten).")
    print("Das Portal verlangt zwei Zustimmungen; Texte unter https://kunden.dwd.de/obt/ (Links AGB/Disclaimer, "
          "Datenschutzinformation).")
    if not zustimmen("Ich stimme den Nutzungsbedingungen (AGB/Disclaimer) des Klimaberatungsmoduls zu.") or \
            not zustimmen("Ich habe die Datenschutzinformation zur Kenntnis genommen und bin einverstanden."):
        raise SystemExit("Ohne die beiden Zustimmungen ist keine Anmeldung möglich; abgebrochen")
    benutzer = a.benutzer or input("Benutzername: ").strip()
    passwort = getpass.getpass("Passwort (unsichtbar): ")
    p = Portal()
    p.anmelden(benutzer, passwort)
    del passwort
    try:
        zelle = zelle_waehlen(p.zellen(x, y), x, y)
        print(f"Gitterzelle {zelle['id']} (x {zelle['x']}, y {zelle['y']})")
        if a.trocken:
            print("trocken: nichts geladen")
            return 0
        daten, name = p.zip_holen(zelle)
    finally:
        p.abmelden()
    ablegen(daten, name, "Klimaberatungsmodul des DWD (https://kunden.dwd.de/obt/), Abruf mit try_holen.py und dem "
            "Konto des Nutzers (Name nicht gespeichert)", tuple(a.lage), zelle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
