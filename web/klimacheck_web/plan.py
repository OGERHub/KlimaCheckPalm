"""Georeferenzierte Pläne als Zeichenvorlage in „Hof bearbeiten“ (docs/web/de/anleitung.md, „Plan als Vorlage“).

Ein Plan ist ein GeoTIFF mit Koordinatensystem, z. B. aus dem QGIS-Georeferenzierer. Er liegt mit Herkunft in
``projekte/<p>/eingaben/planung/`` und wird für die Anzeige auf das (gedrehte) Modellgitter des Standorts
umgerechnet. Er ist nie Teil des Modells: digitalisiert wird mit den Werkzeugen der Oberfläche in die
Szenario-JSON.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from collections import OrderedDict
from concurrent.futures import Future
from datetime import datetime, timezone
from functools import lru_cache
from http.client import HTTPException
from pathlib import Path
from threading import Lock
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
from klimacheck_core.meldungen import Meldung

ENDUNGEN = (".tif", ".tiff")
MAX_BYTES = 200 * 1024 * 1024
MAX_KANTE_PX = 1400                     # längste Bildkante der Anzeige
_cache: dict[tuple, bytes] = {}
LUFTBILD_REZEPTE = Path(__file__).resolve().parents[2] / "site/gemeinsam/laender"
LUFTBILD_KBS = "EPSG:25832"
# Grobe Vorauswahl (W/S/O/N in Grad). Die Abdeckung wird am gelieferten Bild geprüft.
LUFTBILD_GEBIETE = {"he": (7.7, 49.3, 10.4, 51.7), "nrw": (5.8, 50.2, 9.6, 52.6)}
LUFTBILD_LIMIT = 8 * 1024 * 1024
LUFTBILD_TTL_S = 24 * 60 * 60
_luftbilder = OrderedDict()
_luftbilder_laufend = {}
_luftbild_sperre = Lock()


class KeinLuftbild(ValueError):
    """Keiner der unterstützten Dienste hat ein Bild für den Ausschnitt."""


class LuftbildNichtErreichbar(RuntimeError):
    """Der Luftbilddienst konnte kein gültiges Bild liefern."""


def ordner(projekt: Path) -> Path:
    return projekt / "eingaben" / "planung"


def name_aus(dateiname: str) -> str:
    stamm = Path(dateiname or "").stem.lower()
    stamm = re.sub(r"[^a-z0-9_-]+", "_", stamm).strip("_-")[:60]
    if not stamm:
        raise Meldung("msg.plan.file_name_unusable", "Dateiname ohne verwendbare Zeichen")
    return stamm


def gitter_transform(s, p: int):
    """Affine (rasterio) für ein Bild mit p Pixeln je Zelle, Zeile 0 = Modell-Nord, wie die Karte im Browser.

    Pixel (Spalte c, Zeile r) liegt bei u = c·d, v = H − r·d (d = zelle/p, H = zeilen·zelle);
    Welt nach core.standort.modell_zu_welt.
    """
    from rasterio.transform import Affine
    t = np.radians(s.drehung_grad)
    d, hoehe = s.zelle / p, s.form[0] * s.zelle
    return Affine(d * np.cos(t), -d * np.sin(t), s.x0 + hoehe * np.sin(t),
                  -d * np.sin(t), -d * np.cos(t), s.y0 + hoehe * np.cos(t))


MAX_P = 16                              # feinste Anzeige: 16 Pixel je Zelle (6,25 cm bei 1-m-Gitter)
MAX_BILD_PX = 6000                      # längste Bildkante auch beim Hineinzoomen


def pixel_je_zelle(s, wunsch: int | None = None) -> int:
    """Pixel je Zelle des Anzeigebildes: Vorgabe nach MAX_KANTE_PX, auf Wunsch feiner (Zoom), begrenzt."""
    grob = max(1, MAX_KANTE_PX // max(s.form))
    if not wunsch:
        return grob
    return max(grob, min(int(wunsch), MAX_P, MAX_BILD_PX // max(s.form)))      # nie gröber als die Vorgabe


def _rgba(r, ziel_tr, breite, hoehe, epsg, *, bildreferenz=None) -> np.ndarray:
    """Plan auf das Zielgitter umrechnen; außerhalb des Plans durchsichtig."""
    from rasterio.enums import Resampling
    from rasterio.warp import reproject
    ziel_crs = f"EPSG:{epsg}"
    quell_tr, quell_crs = bildreferenz if bildreferenz is not None else (r.transform, r.crs)

    def umrechnen(band, art=Resampling.bilinear, nodata=None):
        aus = np.zeros((hoehe, breite), dtype=np.float32)
        reproject(band.astype(np.float32), aus, src_transform=quell_tr, src_crs=quell_crs, src_nodata=nodata,
                  dst_transform=ziel_tr, dst_crs=ziel_crs, dst_nodata=0, resampling=art)
        return aus

    if r.count == 1 and r.colorinterp[0].name == "palette":
        tab = r.colormap(1)
        idx = r.read(1)
        lut = np.zeros((256, 4), dtype=np.uint8)
        for k, v in tab.items():
            if 0 <= k < 256:
                lut[k] = v
        quelle = np.moveaxis(lut[idx], -1, 0)
    else:
        quelle = r.read()
    if quelle.dtype != np.uint8:                         # z. B. 16 bit: 2.–98. Perzentil auf 0–255
        q = quelle.astype(np.float64)
        lo, hi = np.nanpercentile(q, 2), np.nanpercentile(q, 98)
        quelle = np.clip((q - lo) / max(hi - lo, 1e-9) * 255, 0, 255).astype(np.uint8)
    if quelle.shape[0] in (1, 2):                        # Grau (+ Alpha)
        quelle = np.concatenate([quelle[:1]] * 3 + [quelle[1:]], axis=0)
    farben = [umrechnen(quelle[i]) for i in range(3)]
    if quelle.shape[0] >= 4:
        maske_q = quelle[3]
    else:
        maske_q = r.dataset_mask()                       # 0 = nodata, 255 = gültig
    maske = umrechnen((maske_q > 0).astype(np.uint8) * 255, Resampling.nearest)   # außerhalb: 0
    alpha = np.where(maske > 127, 255, 0)
    return np.stack(farben + [alpha]).round().clip(0, 255).astype(np.uint8)


def png(rgba: np.ndarray) -> bytes:
    """PNG ohne Georeferenz (die Lage steckt im Modellgitter); rasterio warnt sonst bei jedem Bild."""
    import warnings
    from rasterio.errors import NotGeoreferencedWarning
    from rasterio.io import MemoryFile
    warnings.filterwarnings("ignore", category=NotGeoreferencedWarning)
    with MemoryFile() as m:
        with m.open(driver="PNG", width=rgba.shape[2], height=rgba.shape[1], count=4, dtype="uint8") as d:
            d.write(rgba)
        return m.read()


def bild(s, pfad: Path, p: int | None = None) -> bytes:
    """PNG des Plans im Modellgitter (Seitenverhältnis der Karte, Norden der Karte oben); p Pixel je Zelle."""
    import rasterio
    p = pixel_je_zelle(s, p)
    schluessel = (str(pfad), pfad.stat().st_mtime_ns, s.form, s.x0, s.y0, s.drehung_grad, s.zelle, p)
    if schluessel not in _cache:
        with rasterio.open(pfad) as r:
            if r.crs is None:
                raise Meldung("msg.plan.no_crs", f"{pfad.name}: kein Koordinatensystem", file_name=pfad.name)
            rgba = _rgba(r, gitter_transform(s, p), s.form[1] * p, s.form[0] * p, s.epsg)
        if len(_cache) > 8:
            _cache.clear()
        _cache[schluessel] = png(rgba)
    return _cache[schluessel]


def _luftbild_groesse(breite_m, hoehe_m):
    faktor = min(5, MAX_KANTE_PX / max(breite_m, hoehe_m))  # 20 cm je Pixel oder gröber
    return max(1, round(breite_m * faktor)), max(1, round(hoehe_m * faktor))


@lru_cache(maxsize=2)
def _luftbild_quelle(land):
    rezept = json.loads((LUFTBILD_REZEPTE / f"{land}.json").read_text(encoding="utf-8"))
    dop = rezept["quellen"]["dop"]
    return dop["url"], next(ebene for ebene in dop["ebenen"] if ebene.endswith("_rgb"))


def _luftbild_abrufen(land, bbox, breite, hoehe):
    url, ebene = _luftbild_quelle(land)
    parameter = {"SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": ebene,
                 "STYLES": "", "CRS": LUFTBILD_KBS, "BBOX": ",".join(f"{v:.6f}" for v in bbox),
                 "WIDTH": breite, "HEIGHT": hoehe, "FORMAT": "image/png", "TRANSPARENT": "TRUE"}
    request = Request(f"{url}?{urlencode(parameter)}", headers={"Accept": "image/png", "User-Agent": "KlimaCheck"})
    with urlopen(request, timeout=8) as antwort:
        if antwort.headers.get_content_type() != "image/png":
            raise ValueError("Luftbilddienst liefert kein PNG")
        inhalt = antwort.read(LUFTBILD_LIMIT + 1)
    if len(inhalt) > LUFTBILD_LIMIT or not inhalt.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Ungültiges Luftbild")
    return inhalt


def _luftbild(ziel_tr, breite, hoehe, epsg):
    import warnings
    from rasterio.errors import NotGeoreferencedWarning, RasterioError
    from rasterio.io import MemoryFile
    from rasterio.transform import from_bounds
    from rasterio.warp import transform_bounds

    a, b, c, d, e, f = ziel_tr[:6]
    ecken = [(a*x + b*y + c, d*x + e*y + f) for x in (0, breite) for y in (0, hoehe)]
    x, y = zip(*ecken)
    ausdehnung = (min(x), min(y), max(x), max(y))
    try:
        w, s, o, n = transform_bounds(f"EPSG:{epsg}", "EPSG:4326", *ausdehnung)
        bbox = transform_bounds(f"EPSG:{epsg}", LUFTBILD_KBS, *ausdehnung)
    except (ValueError, RasterioError) as fehler:
        raise KeinLuftbild from fehler
    if not all(math.isfinite(v) for v in (*bbox, w, s, o, n)) or bbox[0] >= bbox[2] or bbox[1] >= bbox[3]:
        raise KeinLuftbild
    wms_breite, wms_hoehe = _luftbild_groesse(bbox[2] - bbox[0], bbox[3] - bbox[1])
    quelle_tr = from_bounds(*bbox, wms_breite, wms_hoehe)
    fehlgeschlagen = False
    for land, (west, sued, ost, nord) in LUFTBILD_GEBIETE.items():
        if o < west or n < sued or w > ost or s > nord:
            continue
        try:
            inhalt = _luftbild_abrufen(land, bbox, wms_breite, wms_hoehe)
            with warnings.catch_warnings():
                # Das WMS-PNG hat keine eingebettete Georeferenz. Sie kommt aus dem GetMap-Aufruf.
                warnings.simplefilter("ignore", NotGeoreferencedWarning)
                with MemoryFile(inhalt) as m, m.open(driver="PNG") as r:
                    if (r.width, r.height) != (wms_breite, wms_hoehe) or not 1 <= r.count <= 4:
                        raise ValueError("Luftbilddienst liefert ein anderes Bildformat")
                    rgba = _rgba(r, ziel_tr, breite, hoehe, epsg, bildreferenz=(quelle_tr, LUFTBILD_KBS))
        except (OSError, HTTPException, ValueError, RasterioError):
            fehlgeschlagen = True
            continue
        if rgba[3].any():
            return png(rgba), land
    if fehlgeschlagen:
        raise LuftbildNichtErreichbar
    raise KeinLuftbild


def _luftbild_aus_cache(gitter, breite, hoehe, epsg):
    schluessel = (gitter, breite, hoehe, epsg)
    with _luftbild_sperre:
        alt = _luftbilder.pop(schluessel, None)
        if alt is not None and alt[0] > time.monotonic():
            _luftbilder[schluessel] = alt
            fertig = alt[1]
            abrufen = False
        else:
            fertig = _luftbilder_laufend.get(schluessel)
            abrufen = fertig is None
            if abrufen:
                fertig = Future()
                _luftbilder_laufend[schluessel] = fertig
    if not abrufen:
        return fertig.result()
    ttl = 0
    try:
        fertig.set_result(_luftbild(*schluessel))
        ttl = LUFTBILD_TTL_S
    except (KeinLuftbild, LuftbildNichtErreichbar) as fehler:
        fertig.set_exception(fehler)
        ttl = 60
    except BaseException as fehler:
        fertig.set_exception(fehler)
        raise
    finally:
        with _luftbild_sperre:
            del _luftbilder_laufend[schluessel]
            if ttl:
                _luftbilder[schluessel] = (time.monotonic() + ttl, fertig)
                if len(_luftbilder) > 8:
                    _luftbilder.popitem(last=False)
    return fertig.result()


def luftbild(s):
    """Amtliches Farbluftbild als PNG im Modellgitter und Kennung seiner Quelle."""
    from rasterio.transform import Affine

    ny, nx = s.form
    breite, hoehe = _luftbild_groesse(nx * s.zelle, ny * s.zelle)
    a, b, c, d, e, f = gitter_transform(s, 1)[:6]
    gitter = Affine(a * nx / breite, b * ny / hoehe, c, d * nx / breite, e * ny / hoehe, f)
    return _luftbild_aus_cache(gitter, breite, hoehe, s.epsg)


def _ueberdeckung(s, r) -> float:
    """Anteil der Modellzellen (Stichprobe), deren Mittelpunkt im Planrechteck liegt."""
    from klimacheck_core.standort import modell_zu_welt
    from rasterio.warp import transform as umproj
    ny, nx = s.form
    jj, ii = np.meshgrid(np.arange(0, nx, max(1, nx // 40)) + 0.5, np.arange(0, ny, max(1, ny // 40)) + 0.5)
    x, y = modell_zu_welt(s, jj * s.zelle, (ny - ii) * s.zelle)
    x, y = (np.asarray(v).ravel() for v in (x, y))
    px_, py_ = umproj(f"EPSG:{s.epsg}", r.crs, x.tolist(), y.tolist())
    i, px_, py_ = ~r.transform, np.asarray(px_), np.asarray(py_)
    spalte, zeile = i.a * px_ + i.b * py_ + i.c, i.d * px_ + i.e * py_ + i.f
    drin = (spalte >= 0) & (spalte < r.width) & (zeile >= 0) & (zeile < r.height)
    return float(drin.mean())


def liste(projekt: Path) -> list[dict]:
    o = ordner(projekt)
    aus = []
    for f in sorted(o.glob("*")) if o.is_dir() else []:
        if f.suffix.lower() not in ENDUNGEN:
            continue
        h = f.with_name(f.stem + ".herkunft.json")
        d = json.loads(h.read_text(encoding="utf-8")) if h.exists() else {}
        aus.append({"name": f.stem, "datei": f.name, "bytes": f.stat().st_size,
                    "bemerkung": d.get("bemerkung", ""), "hochgeladen": d.get("hochgeladen"),
                    "ueberdeckung": d.get("ueberdeckung"), "epsg_plan": d.get("epsg_plan")})
    return aus


def pfad(projekt: Path, name: str) -> Path:
    if not re.fullmatch(r"[a-z0-9_-]{1,60}", name or ""):
        raise Meldung("msg.plan.plan_name_invalid", "Planname ungültig")
    for e in ENDUNGEN:
        f = ordner(projekt) / f"{name}{e}"
        if f.exists():
            return f
    raise FileNotFoundError(f"Plan {name} nicht vorhanden")


def ablegen(projekt: Path, s, dateiname: str, inhalt: bytes, bemerkung: str = "") -> dict:
    """GeoTIFF prüfen und mit Herkunft ablegen; gleicher Inhalt unter gleichem Namen ist kein Fehler."""
    from rasterio.errors import RasterioIOError
    from rasterio.io import MemoryFile
    if Path(dateiname or "").suffix.lower() not in ENDUNGEN:
        raise Meldung("msg.plan.geotiff_only", "Nur GeoTIFF (.tif). Fotos und PDF erst in QGIS georeferenzieren "
                      "(Layer › Georeferenzierer, Ausgabe GeoTIFF), siehe Hilfe, Anleitung „Plan als Vorlage“.")
    if not inhalt:
        raise Meldung("msg.plan.empty_file", "Leere Datei")
    if len(inhalt) > MAX_BYTES:
        raise Meldung("msg.plan.too_large", f"Plan größer als {MAX_BYTES // 2**20} MB", max_mb=MAX_BYTES // 2**20)
    name = name_aus(dateiname)
    try:
        with MemoryFile(inhalt) as m, m.open() as r:
            if r.crs is None:
                raise Meldung("msg.plan.no_crs", f"{dateiname}: kein Koordinatensystem. Erst in QGIS georeferenzieren "
                              "(Ausgabe GeoTIFF mit Ziel-KBS, z. B. EPSG:25832).", file_name=dateiname)
            if r.transform.is_identity:
                raise Meldung("msg.plan.no_georeference", f"{dateiname}: keine Georeferenz (Einheitstransformation)",
                              file_name=dateiname)
            anteil = _ueberdeckung(s, r)
            epsg_plan = r.crs.to_epsg()
            baender = r.count
    except RasterioIOError as e:
        raise Meldung("msg.plan.unreadable_geotiff", f"{dateiname}: kein lesbares GeoTIFF", file_name=dateiname,
                      nur_protokoll={"diagnostic_detail": str(e)}) from e
    if anteil == 0:
        raise Meldung("msg.plan.outside_site",
                      f"{dateiname}: Plan überdeckt das Gebiet des Standorts nicht (Koordinatensystem prüfen)",
                      file_name=dateiname)
    sha = hashlib.sha256(inhalt).hexdigest()
    o = ordner(projekt)
    o.mkdir(parents=True, exist_ok=True)
    # Gleicher Inhalt schon da (unter welchem Namen auch immer): nichts tun. Anderer Inhalt unter belegtem
    # Namen: neue Fassung <name>_2, _3 …; abgelegte Pläne werden nie überschrieben (Herkunft).
    for alt in sorted(o.glob("*.tif")):
        if hashlib.sha256(alt.read_bytes()).hexdigest() == sha:
            return {"name": alt.stem, "neu": False, "ueberdeckung": anteil, "fassung_von": None}
    basis, n = name, 1
    while (o / f"{name}.tif").exists():
        n += 1
        name = f"{basis}_{n}"
    ziel = o / f"{name}.tif"
    ziel.write_bytes(inhalt)
    herkunft = {"datei": ziel.name, "original": dateiname, "sha256": sha, "bytes": len(inhalt),
                "hochgeladen": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "bemerkung": bemerkung, "epsg_plan": epsg_plan, "baender": baender,
                "ueberdeckung": round(anteil, 3), "standort_epsg": s.epsg, "fassung_von": basis if n > 1 else None,
                "verwendung": "nur Zeichenvorlage, nicht Teil des Modells"}
    (o / f"{name}.herkunft.json").write_text(json.dumps(herkunft, ensure_ascii=False, indent=1) + "\n",
                                             encoding="utf-8")
    with open(o / "PRUEFSUMMEN.sha256", "a", encoding="utf-8") as fh:
        fh.write(f"{sha}  ./{ziel.name}\n")   # wie sha256sum im Ordner (docs/ablage.md)
    return {"name": name, "neu": True, "ueberdeckung": anteil, "fassung_von": basis if n > 1 else None}
