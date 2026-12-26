"""Versioned learning activities and project-specific assignments."""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
import warnings
from pathlib import Path


DATEI = Path(__file__).with_name("lernpfade.json")
AKTIONEN = frozenset({"ansehen", "baum", "rechteck", "vergleichen", "planen", "messen",
                      # Lernpfad „Schulhof planen“ (4b-2, creu 26.12.2026): Ist-Lauf und Plan zeigen, eigene Idee anlegen
                      # oder öffnen, berechnen, eigenen Lauf mit dem Ist und mit dem Plan vergleichen
                      "ist_zeigen", "plan_zeigen", "idee", "berechnen", "idee_ist", "idee_plan"})
# Pfadregeln je Vorlage (4b-2): freiwillige Schritte („Selbst ausprobieren“, im Kurs ein- und ausschaltbar; ohne sie ist
# der Pfad vollständig), Lernzugänge nur als Mitglieder des Kursprojekts, Plan nur als freigegebene Variante
PFADREGELN = {"schulhof_planen": {"freiwillig": ("idee", "rechnen", "vergleich_idee"),
                                  "mitglieder": True, "plan_freigegeben": True, "sitzung": True}}
PAARAKTIONEN = {"vergleichen", "ist_zeigen", "plan_zeigen", "idee_ist", "idee_plan"}   # brauchen Ist und Maßnahme
KURSTEXTE = ("auftrag", "beleg")                       # je Schritt im Kurs änderbar, leer = Original
LERNBILDER = frozenset({"kursort", "kursesensor", "kurszeit", "kursvergleich"})
GRAFIKEN = LERNBILDER | frozenset({"", "gebaeude", "utci", "begruenung", "baum", "palmbaum",
                     "tiefe", "oberflaeche", "wind", "bilanz", "luft", "mrt", "vegetation"})
KENNUNG = re.compile(r"[a-z0-9_]{1,48}")
BEZUG = re.compile(r"[A-Za-z0-9_.-]{1,200}")
FALL = re.compile(r"[A-Za-z0-9_]{1,80}")   # Fallnamen bis 80 Zeichen (PALM run_identifier)
BILD = re.compile(r"[0-9a-f]{64}\.png")
BILD_MAX = 5 * 1024 * 1024


def vorlagen():
    return json.loads(DATEI.read_text(encoding="utf-8"))


def bild_ablegen(daten, inhalt):
    """Decode an uploaded photo or illustration and store it as a metadata-free PNG."""
    import numpy as np
    from rasterio.errors import NotGeoreferencedWarning, RasterioIOError
    from rasterio.io import MemoryFile

    from .plan import png

    if not 0 < len(inhalt) <= BILD_MAX:
        raise ValueError("Upload a PNG or JPEG up to 5 MiB")
    if not inhalt.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        raise ValueError("Only PNG and JPEG illustrations are accepted")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", NotGeoreferencedWarning)
            with MemoryFile(inhalt) as source, source.open() as image:
                if (image.driver not in ("PNG", "JPEG") or not 1 <= image.count <= 4 or
                        not 1 <= image.width <= 3000 or not 1 <= image.height <= 3000 or
                        any(dtype != "uint8" for dtype in image.dtypes)):
                    raise ValueError("Select an 8-bit image up to 3000 × 3000 pixels")
                values = image.read()
                if image.colorinterp[0].name == "palette":
                    colours = np.zeros((256, 4), dtype=np.uint8)
                    for index, colour in image.colormap(1).items():
                        colours[index] = colour
                    rgba = colours[values[0]].transpose(2, 0, 1)
                else:
                    rgb = np.repeat(values[:1], 3, axis=0) if image.count < 3 else values[:3]
                    alpha = values[-1:] if image.count in (2, 4) else np.full_like(values[:1], 255)
                    rgba = np.concatenate((rgb, alpha))
    except RasterioIOError as e:
        raise ValueError("The image could not be decoded") from e
    encoded = png(rgba)
    name = hashlib.sha256(encoded).hexdigest() + ".png"
    folder = daten / "gemeinsam" / "lernpfad-bilder"
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as file:
        temp = Path(file.name)
        try:
            file.write(encoded)
            file.close()
            temp.replace(folder / name)
        finally:
            temp.unlink(missing_ok=True)
    return name


def bild_verwendet(pfad, name):
    adresse = f"/lernpfad-bild/{name}"
    return (any(adresse in text for text in pfad["einleitung"].values()) or
            any(s["grafik"] == name or
                any(adresse in text for block in (s["auftrag"], s["beleg"]) for text in block.values())
                for s in pfad["schritte"]))


def _objekt(wert, felder):
    if not isinstance(wert, dict) or set(wert) != set(felder):
        raise ValueError(f"Learning path expected fields: {', '.join(felder)}")


def _text(wert, maximum):
    _objekt(wert, ("de", "en"))
    for sprache, text in wert.items():
        if not isinstance(text, str) or len(text) > maximum:
            raise ValueError(f"Invalid {sprache} learning text (limit: {maximum})")


def pruefen(pfade):
    if not isinstance(pfade, dict):
        raise ValueError("Learning paths must be an object")
    for kennung, pfad in pfade.items():
        if not isinstance(kennung, str) or not KENNUNG.fullmatch(kennung):
            raise ValueError("Invalid learning path ID")
        _objekt(pfad, ("titel", "einleitung", "schritte"))
        _text(pfad["titel"], 100)
        _text(pfad["einleitung"], 2000)
        sprachen = [sprache for sprache, titel in pfad["titel"].items() if titel.strip()]
        if not sprachen:
            raise ValueError("Provide a learning path title in German or English")
        schritte = pfad["schritte"]
        if not isinstance(schritte, list) or not 1 <= len(schritte) <= 16:
            raise ValueError("A learning path needs one to sixteen steps")
        ids = set()
        for schritt in schritte:
            _objekt(schritt, ("id", "titel", "auftrag", "beleg", "grafik", "aktionen"))
            sid, grafik, aktionen = schritt["id"], schritt["grafik"], schritt["aktionen"]
            if not isinstance(sid, str) or not KENNUNG.fullmatch(sid) or sid in ids:
                raise ValueError("Invalid or duplicate learning step ID")
            ids.add(sid)
            _text(schritt["titel"], 100)
            _text(schritt["auftrag"], 2000)
            _text(schritt["beleg"], 1000)
            for sprache in sprachen:
                if not schritt["titel"][sprache].strip() or not schritt["auftrag"][sprache].strip():
                    raise ValueError(f"Complete the {sprache.upper()} title and content for step {sid}")
            if not isinstance(grafik, str) or (grafik not in GRAFIKEN and not BILD.fullmatch(grafik)):
                raise ValueError("Unknown learning step illustration")
            if (not isinstance(aktionen, list) or
                    any(not isinstance(a, str) or a not in AKTIONEN for a in aktionen) or
                    len(set(aktionen)) != len(aktionen)):
                raise ValueError("Unknown or duplicate learning step action")
    return pfade


def freiwillig(kennung):
    return PFADREGELN.get(kennung, {}).get("freiwillig", ())


def wirksam(pfad, zuordnung):
    """Kursbezogene Auswahl kann nur vorhandene Aktionen ausblenden. Kurstexte ersetzen Auftrag und Beleg je Schritt
    und Sprache; eine leere oder fehlende Sprache nimmt das Original (4b-2 Punkt 5). Ist „Selbst ausprobieren“ aus,
    entfallen die freiwilligen Schritte."""
    auswahl = zuordnung.get("aktionen", {})
    texte = zuordnung.get("texte", {})
    weg = () if zuordnung.get("ausprobieren", True) else freiwillig(zuordnung.get("id"))

    def text(s, feld):
        eigen = texte.get(s["id"], {}).get(feld, {})
        return {sprache: eigen.get(sprache) or original for sprache, original in s[feld].items()}
    return {**pfad, "schritte": [{**s, "aktionen": auswahl.get(s["id"], s["aktionen"]),
                                  **{feld: text(s, feld) for feld in KURSTEXTE}}
                                 for s in pfad["schritte"] if s["id"] not in weg]}


def zuordnung_pruefen(zuordnung, pfade):
    felder = ("id", "projekt", "basis", "massnahme")
    zusatz = tuple(k for k in ("aktionen", "texte", "ausprobieren") if isinstance(zuordnung, dict) and k in zuordnung)
    _objekt(zuordnung, felder + zusatz)
    kennung, projekt, *paare = (zuordnung[k] for k in ("id", "projekt", "basis", "massnahme"))
    if not isinstance(kennung, str) or kennung not in pfade:
        raise ValueError("Unknown learning path")
    if not isinstance(projekt, str) or not BEZUG.fullmatch(projekt) or projekt.startswith("."):
        raise ValueError("Choose a project for the learning path")
    pfad = pfade[kennung]
    erlaubt = {s["id"]: s["aktionen"] for s in pfad["schritte"]}
    auswahl = zuordnung.get("aktionen", {})
    if not isinstance(auswahl, dict) or any(
        id not in erlaubt or not isinstance(aktionen, list) or
        any(not isinstance(a, str) or a not in erlaubt[id] for a in aktionen) or len(set(aktionen)) != len(aktionen)
        for id, aktionen in auswahl.items()
    ):
        raise ValueError("Choose only existing actions from the specified learning step")
    texte = zuordnung.get("texte", {})
    if not isinstance(texte, dict) or any(
        id not in erlaubt or not isinstance(t, dict) or not set(t) <= set(KURSTEXTE) or any(
            not isinstance(w, dict) or not set(w) <= {"de", "en"} or any(
                not isinstance(v, str) or len(v) > (2000 if feld == "auftrag" else 1000) for v in w.values())
            for feld, w in t.items())
        for id, t in texte.items()
    ):
        raise ValueError("Course texts: per step only task and evidence in de or en within the length limit")
    if "ausprobieren" in zuordnung and not isinstance(zuordnung["ausprobieren"], bool):
        raise ValueError("Try it yourself must be on or off")
    braucht_paar = any(set(s["aktionen"]) & PAARAKTIONEN for s in wirksam(pfad, zuordnung)["schritte"])
    if braucht_paar or any(paare):
        if (len(set(v for v in paare if isinstance(v, str))) != 2 or
                any(not isinstance(v, str) or not FALL.fullmatch(v) for v in paare)):
            raise ValueError("Choose distinct baseline and intervention runs")
    elif paare != [None, None]:
        raise ValueError("Unused learning path runs must be null")


def paar_fehler(basis, massnahme, projekt):
    """Both inputs are already subject to the caller's access checks."""
    if basis is None or massnahme is None:
        return "missing_pair"
    if basis["fall"] == massnahme["fall"]:
        return "incompatible_runs"
    for lauf in (basis, massnahme):
        if (lauf.get("standort_id") != projekt or lauf.get("modus") != "oberflaeche" or
                (lauf.get("status") or {}).get("zustand") != "fertig"):
            return "incompatible_runs"
    for key in ("zellen", "gitter", "h_max_m", "puffer_faktor", "antrieb", "antrieb_name",
                "les_ortszeit", "origin_utc", "zeit_null_ortszeit", "dx_m", "drehung_grad"):
        if basis.get(key) is None or basis[key] != massnahme.get(key):
            return "incompatible_runs"
    return None
