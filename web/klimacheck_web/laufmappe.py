"""Laufmappe: Eingaben mit Herkunft, Materialgrundlagen und Ausgaben eines Laufs an einer Stelle.

Teil des Laufberichts (bericht.py). Liest nur Dateien, die es schon gibt, und erklärt sie:

- Eingaben und Herkunft: Standortpaket (rezept.json, bericht.json des Pakets), Wetter (Messreihe mit HERKUNFT.md
  oder Wetterprofil), Szenario;
- Materialgrundlagen: Boden- und Gebäudesätze des Pakets (materialien.json) im Stand des Laufs und die
  Katalogmaterialien der Maßnahmen mit ihren PALM-Werten (Materialdatenbank);
- Ausgaben: was in Ablage, Analysepaket und Rohpaket liegt und wofür.

Stand des Pakets: Seit 22.11.2026 legt der Fallbau eine Kopie der Textdateien des Pakets in <fall>_paketstand/.
Ältere Läufe: das Paket mit der Prüfsumme aus dem Fallrezept, sonst das Paket, das zur Bauzeit galt (aktueller
Ordner oder die erste .sicherung/paket_<Zeitstempel> nach der Bauzeit; Zeitstempel in Ortszeit des Servers,
KC_ZEITZONE, Vorgabe Europe/Berlin; standort_bauen.tausche). Ohne Beleg steht „nicht mehr belegbar“ statt Werten.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from klimacheck_core import materialherkunft as mh

ORTSZEIT = ZoneInfo(os.environ.get("KC_ZEITZONE", "Europe/Berlin"))   # Zeitstempel der .sicherung-Ordner (Server)


def _e(x) -> str:
    return html.escape("" if x is None else str(x))


def _js(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _z(x, n=3) -> str:
    if x is None:
        return "PALM-Vorgabe"
    if isinstance(x, float):
        return f"{x:.{n}g}"
    return _e(x)


def _tab(kopf, zeilen) -> str:
    return ("<table><tr>" + "".join(f"<th>{_e(k)}</th>" for k in kopf) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in zeilen) + "</table>")


# --- Paketstand ---------------------------------------------------------------------------------------------
def paketordner(job: Path, fall: str, fj: dict) -> Path | None:
    r = _js(job / f"{fall}_rezept.json") or {}
    for p in ((r.get("eingaben") or {}).get("paket"), fj.get("quelle") if fj.get("art") == "paket" else None):
        if p and Path(p).is_dir():
            return Path(p)
    return None


@dataclass(frozen=True)
class Paketbezug:
    ordner: Path | None
    art: str
    bauzeit: datetime | None = None
    material_sha256: str | None = None
    aktuell: bool = False


def paketbezug(job: Path, fall: str, fj: dict, *, daten: Path | None = None) -> Paketbezug:
    """Paketstand und Belegart für den alten und den zweisprachigen Bericht ermitteln."""
    def erlaubt(pfad: Path, wurzel: Path) -> bool:
        return daten is None or pfad.resolve().is_relative_to(wurzel.resolve())

    eigen = job / f"{fall}_paketstand"
    if eigen.is_dir() and erlaubt(eigen, job):
        return Paketbezug(eigen, "build_snapshot")
    paket = paketordner(job, fall, fj)
    if paket is None or daten is not None and not erlaubt(paket, daten):
        return Paketbezug(None, "package_missing" if fj.get("art") == "paket" else "not_package_run")
    sich = [p for p in sorted((paket.parent / ".sicherung").glob(f"{paket.name}_*"))
            if p.is_dir() and erlaubt(p, daten or paket.parent)]
    pr = (_js(job / f"{fall}_rezept.json") or {}).get("pruefsummen") or {}
    soll = next((v for k, v in pr.items() if k.endswith("/materialien.json")), None)
    if soll:
        for d in [paket] + sich[::-1]:
            datei = d / "materialien.json"
            if datei.is_file() and erlaubt(datei, daten or d) and _sha(datei) == soll:
                return Paketbezug(d, "material_checksum", material_sha256=soll, aktuell=d == paket)
        return Paketbezug(None, "checksum_mismatch")
    if not (job / f"{fall}_fall.json").exists():
        return Paketbezug(None, "build_time_missing")
    bau = datetime.fromtimestamp((job / f"{fall}_fall.json").stat().st_mtime, timezone.utc).astimezone(ORTSZEIT)
    for d in sich:
        m = re.search(r"_(\d{8}-\d{6})$", d.name)
        if m and datetime.strptime(m.group(1), "%Y%m%d-%H%M%S").replace(tzinfo=ORTSZEIT) > bau:
            return Paketbezug(d, "build_time", bauzeit=bau)
    datei = paket / "materialien.json"
    if datei.exists() and erlaubt(datei, daten or paket) and datetime.fromtimestamp(datei.stat().st_mtime, timezone.utc) > bau:
        return Paketbezug(None, "changed_without_backup", bauzeit=bau)
    return Paketbezug(paket, "build_time", bauzeit=bau, aktuell=True)


def paketstand(job: Path, fall: str, fj: dict) -> dict:
    """Kompatibilitätsdarstellung für die deutschen Berichte."""
    bezug = paketbezug(job, fall, fj)
    if bezug.art == "build_time":
        paket = ": aktuelles Paket" if bezug.aktuell else f" zugeordnet: {bezug.ordner.name}"
        beleg = f"nach Bauzeit {bezug.bauzeit:%d.%m.%Y %H:%M}{paket} (kein Prüfsummenbeleg)"
    elif bezug.art == "material_checksum":
        paket = "aktuelles Paket" if bezug.aktuell else bezug.ordner.name
        beleg = f"Prüfsumme aus dem Fallrezept stimmt ({paket})"
    else:
        beleg = {
            "build_snapshot": "Kopie beim Fallbau (<fall>_paketstand/)",
            "package_missing": "kein Standortpaket gefunden",
            "not_package_run": "kein Paketlauf",
            "checksum_mismatch": "Prüfsumme aus dem Fallrezept passt zu keinem vorhandenen Paketstand: nicht mehr belegbar",
            "build_time_missing": "Bauzeit unbekannt: nicht belegbar",
            "changed_without_backup": "Paket nach dem Bau geändert, keine Sicherung des alten Stands: nicht mehr belegbar",
        }[bezug.art]
    return {"ordner": bezug.ordner, "beleg": beleg}


def _daten(paket: Path | None) -> Path | None:
    if paket is None:
        return None
    for p in [paket] + list(paket.parents):
        if p.name == "projekte":
            return p.parent
    return None


# --- Abschnitte ---------------------------------------------------------------------------------------------
def _paket_html(stand: dict, paket: Path | None) -> str:
    d = stand["ordner"]
    t = [f"<p>Stand für diesen Lauf: {_e(stand['beleg'])}.</p>"]
    if d is None:
        return "".join(t)
    r = _js(d / "rezept.json") or {}
    # Felder des Vorläufermodells nur bei KAM-Paketen, sonst ohne ENVI-met (materialherkunft, creu 26.12.2026)
    kam = mh.ist_kam(mh.paketname_lesen(d))
    namen = {"titel": "Titel", "name": "Kennung",
             "quelle": "Weg (envimet: ENVI-met-Modell, download: offene Daten)" if kam else "Weg (download: offene Daten)",
             "herkunft_hinweis": "Herkunft", "gebaut": "Gebaut", "commit": "Code-Stand beim Bau",
             **({"inx": "ENVI-met-Modell"} if kam else {}),
             "nachtrag": "Nachtrag", "wasser_t": "Wassertemperatur (°C)", "wasser_t_quelle": "Quelle der Wassertemperatur"}
    # ohne KAM entfällt eine Angabe, die das Vorläufermodell nennt (Weg „envimet“, Hinweise mit alten Kennungen)
    zeilen = [[_e(n), _e(r.get(k))] for k, n in namen.items() if r.get(k) not in (None, "")
              and (kam or (r.get(k) != "envimet" and not mh.enthaelt_alt(str(r.get(k)))))]
    if r.get("listen"):
        zeilen.append(["Parameterlisten", "<br>".join(_e(Path(x).name) for x in r["listen"])])
    t.append(_tab(["Angabe", "Wert"], zeilen) if zeilen else "<p>Kein Paketrezept.</p>")
    b = _js(d / "bericht.json") or {}
    for k, titel in (("warnungen", "Warnungen beim Paketbau"), ("korrekturen", "Korrekturen beim Paketbau"),
                     ("befunde", "Befunde")):
        v = b.get(k)
        if isinstance(v, (int, float)) and v:
            t.append(f"<p>{titel}: {v}.</p>")
        elif isinstance(v, list) and v:
            t.append(f"<details><summary>{titel} ({len(v)})</summary><ul>" +
                     "".join(f"<li>{_e(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))}</li>" for x in v)
                     + "</ul></details>")
    z = [[_e(k), _e(json.dumps(b[k], ensure_ascii=False) if isinstance(b[k], (dict, list)) else b[k])]
         for k in ("lage", "zellen", "baeume", "bodensaetze", "gebaeudesaetze") if b.get(k) not in (None, "", [], {})]
    if z:
        t.append("<details><summary>Paketbericht: Lage, Zellen, Zuordnung der Sätze</summary>" + _tab(["Angabe", "Wert"], z) + "</details>")
    if paket is not None and d != paket:
        t.append(f"<p>Heutiges Paket: <code>{_e(paket)}</code>; die Werte unten stammen aus <code>{_e(d)}</code>.</p>")
    return "".join(t)


# Mit dem Schnitt 0.2 archivierte Quellreihen (DECISIONS W4/W6): <KC_DATEN>/archiv/reihen-0.1/<alter Ort>
ARCHIV_0_2 = "archiv/reihen-0.1"


def reihenquelle(daten: Path | None, kennung: str | None, name: str) -> tuple[Path | None, str | None]:
    """Quellreihe eines Falls: Kennung aus dem Webprofil, sonst eindeutiger Name; erst im Datenordner, dann im
    Archiv des Schnitts 0.2 (Art „archived_0_2“). .sicherung bleibt ausgeschlossen."""
    if daten is None:
        return None, None
    if kennung:
        for p, art in ((daten / kennung, "web_profile"), (daten / ARCHIV_0_2 / kennung, "archived_0_2")):
            if p.is_file() and ".sicherung" not in p.parts and p.resolve().is_relative_to(daten.resolve()):
                return p, art
    stamm = re.sub(r"^reihe_", "", name)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", stamm):
        return None, None
    for muster, art in ((("projekte/*/klima/**", "gemeinsam/klima/**"), "series_name"),
                        ((f"{ARCHIV_0_2}/projekte/*/klima/**",), "archived_0_2")):
        treffer = [p for m in muster for p in daten.glob(f"{m}/{stamm}_protokoll.json")
                   if p.is_file() and ".sicherung" not in p.parts and p.resolve().is_relative_to(daten.resolve())]
        if treffer:
            return (treffer[0], art) if len(treffer) == 1 else (None, None)
    return None, None


def _wetter_html(job: Path, fall: str, fj: dict, daten: Path | None) -> str:
    name = fj.get("antrieb_name") or "heisser_tag"
    t = []
    reihe = fj.get("antrieb_reihe")
    if reihe:
        t.append(_tab(["Angabe", "Wert"], [[_e(k), _e(v)] for k, v in reihe.items()]))
        kennung = ((_js(job / f"{fall}_webprofil.json") or {}).get("einstellungen") or {}).get("antrieb_reihe")
        quelle, art = reihenquelle(daten, kennung, name)
        if quelle is not None:
            h = quelle.parent / "HERKUNFT.md"
            beleg = "Kennung aus dem Webprofil des Laufs" if art == "web_profile" else "nach dem Namen der Messreihe gefunden"
            if art == "archived_0_2":
                from . import sprachmodul
                beleg = sprachmodul.text("report.sheet.origin_basis.archived_0_2", {}, "de").rstrip(".")
            t.append(f"<p>Messreihe <code>{_e(quelle.relative_to(daten))}</code> ({_e(beleg)}).</p>")
            if h.exists():
                t.append("<details open><summary>Herkunft der Messreihe (HERKUNFT.md)</summary><pre style=\"white-space:pre-wrap\">"
                         + _e(h.read_text(encoding="utf-8", errors="replace")) + "</pre></details>")
            else:
                t.append('<p class="warn">Zur Messreihe fehlt HERKUNFT.md.</p>')
        else:
            t.append('<p class="warn">Quelle der Messreihe nicht eindeutig gefunden; Werte stehen im Abschnitt Antrieb.</p>')
    else:
        t.append(f"<p>Wetterprofil <b>{_e(name)}</b>: synthetischer Tagesgang aus Tmin/Tmax, Feuchte und Wind "
                 "(Werte im Abschnitt Antrieb), keine Messung.</p>")
    return "".join(t)


def windregel_text(fj: dict, sprache: str = "de", *, html_text: bool = True) -> str:
    """Wind- und Pufferregel des Laufs ausgeschrieben (DECISIONS W2/W3, creu 23.12.2026), in allen Rechenarten;
    fall.json ohne Angabe: feste Richtung, Puffer stufig."""
    from . import sprachmodul
    from .report_data import wind_rule
    from .run_report import wind_rule_text
    zeichen = _e if html_text else str
    return wind_rule_text(wind_rule(fj), lambda k, **p: zeichen(sprachmodul.text(k, p, sprache)))


def _windregel_html(fj: dict) -> str:
    from . import sprachmodul
    w = fj.get("windregel") or {}
    zeilen = [f"<p>{_e(sprachmodul.text('report.wind_rule', {}, 'de'))}: {windregel_text(fj)}.</p>"]
    if isinstance(fj.get("fft"), dict):    # FFT-Anpassung des LES-Gitters (creu 25.12.2026)
        from .report_data import fft_adjustment
        from .run_report import fft_adjustment_text
        zeilen.append(f"<p>{_e(sprachmodul.text('report.fft_adjustment', {}, 'de'))}: "
                      f"{_e(fft_adjustment_text(fft_adjustment(fj), lambda k, **p: sprachmodul.text(k, p, 'de')))}.</p>")
    if w.get("puffer_seiten") and w.get("pufferart") == "gleichmaessig":   # ohne E und A (creu 25.12.2026)
        zeilen.append(_tab(["Seite", "Breite (m)", "Zellen"],
                           [[_e(s), _e(f"{v['breite_m']:.1f}"), _e(v["zellen"])] for s, v in w["puffer_seiten"].items()]))
    elif w.get("puffer_seiten"):
        zeilen.append(_tab(["Seite", "Breite (m)", "Zellen", "E", "A"],
                           [[_e(s), _e(f"{v['breite_m']:.1f}"), _e(v["zellen"]), _e(f"{v['E']:.3f}"), _e(f"{v['A']:.3f}")]
                            for s, v in w["puffer_seiten"].items()]))
    vermerk = w.get("richtung_fall_vermerk")
    if vermerk and vermerk.get("regel") == "var" and vermerk.get("interpoliert"):
        zeilen.append(f"<p>Richtung in {_e(vermerk['interpoliert'])} Stunden interpoliert (UTC "
                      f"{_e(', '.join(vermerk['uhrzeiten_utc']))}); längste Lücke {_e(vermerk['laengste_luecke_h'])} h.</p>")
    return "".join(zeilen)


def _schichten_kurz(lagen: list[dict]) -> str:
    bel = [x for x in lagen if x.get("art") == "pavement"]
    bod = [x for x in lagen if x.get("art") == "soil"]
    teile = []
    if bel:
        teile.append(f"{len(bel)} Belagschicht(en), λ {_z(bel[0].get('lambda_h'))}–{_z(bel[-1].get('lambda_h'))} W/(m K), "
                     f"ρc {_z(bel[0].get('rho_c'))} J/(m³ K) oben")
    if bod:
        teile.append(f"{len(bod)} Bodenschicht(en), Porenraum {_z(bod[0].get('saturation_moisture'))}, "
                     f"Feldkapazität {_z(bod[0].get('field_capacity'))}")
    return _e("; ".join(teile)) or "PALM-Vorgabe des Typs"


def _material_html(stand: dict, fj: dict, sz: dict | None) -> str:
    t = ["<p>Werte, die PALM für die Flächen und Gebäude bekommt. „PALM-Vorgabe“ heißt: im Treiber nicht gesetzt, "
         "PALM nimmt den Wert seines Flächen- bzw. Gebäudetyps. Herkunft je Satz aus dem Paket.</p>"]
    m = _js(stand["ordner"] / "materialien.json") if stand.get("ordner") else None
    if m:
        m = mh.anzeige("materialien", m, mh.paketname_lesen(stand["ordner"]))
    if m:
        z = [[_e(c), _e(s.get("name")), _e(s.get("art")), _e(s.get("herkunft")), _z(s.get("albedo")),
              _z(s.get("emissivity")), _z(s.get("z0")), _schichten_kurz(s.get("schichten") or [])]
             for c, s in sorted((m.get("boden") or {}).items(), key=lambda x: int(x[0]) if x[0].isdigit() else 0)]
        if z:
            t.append("<h3>Flächen (Bodensätze des Pakets)</h3>" +
                     _tab(["Code", "Name", "Art", "Herkunft", "Albedo", "Emissivität", "z0 (m)", "Schichten"], z))
        z = []
        for c, s in sorted((m.get("gebaeude") or {}).items(), key=lambda x: int(x[0]) if x[0].isdigit() else 0):
            lg = "<br>".join(f"{_e(x.get('material', ''))} {_z(x.get('dicke'))} m, λ {_z(x.get('lambda'))}, "
                             f"ρc {_z(x.get('rho_c'))}" for x in s.get("schichten") or [])
            z.append([_e(c), _e(s.get("name")), _e(s.get("herkunft")), _z(s.get("albedo")), _z(s.get("emissivity")),
                      _z(s.get("z0")), _z(s.get("fenster")), lg or "PALM-Vorgabe"])
        if z:
            t.append("<h3>Gebäude (Wand- und Dachsätze)</h3><p>Schichten von außen nach innen: Material, Dicke, "
                     "Wärmeleitfähigkeit λ in W/(m K), Wärmekapazität ρc in J/(m³ K). Seit 21.11.2026 bekommen Gebäude "
                     "z0 = 0,001 m (PALM-Vorgabe); vorher war der Wärmeübergang an den Wänden 10- bis 20-fach zu hoch. "
                     "Die Tabelle zeigt den Stand dieses Laufs.</p>" +
                     _tab(["Code", "Name", "Herkunft", "Albedo", "Emissivität", "z0 (m)", "Fensteranteil", "Schichten"], z))
    elif fj.get("art") == "paket":
        t.append(f"<p>Keine paketeigenen Materialsätze: {_e(stand.get('beleg'))}. Pakete aus offenen Daten nutzen "
                 "nur den Materialkatalog.</p>")
    from klimacheck_core import materialbestand
    from klimacheck_core.standort import lade_katalog
    kat = lade_katalog()
    werte = materialbestand.oberflaechen(kat)
    namen = {m.get("material") for m in ((sz or {}).get("massnahmen") or []) if m.get("material")}
    alle = not m and fj.get("art") == "paket"
    zeilen = []
    for c, km in sorted((kat.get("materialien") or {}).items(), key=lambda x: int(x[0])):
        if not (alle or km["name"] in namen):
            continue
        w = (werte.get("materialien") or {}).get(km["name"]) or {}
        lagen = w.get("schichten") or []
        extra = (f"LAI {w['lai']}, " if w.get("lai") is not None else "") + \
                (f"{len(lagen)} Belagschichten, oben λ {lagen[0]['waermeleitung_w_mk']} W/(m K)" if lagen else
                 (f"Boden: Porenraum {w['boden']['porenraum']}" if w.get("boden") else ""))
        zeilen.append([_e(c), _e(km["name"]) + (" (Annahme)" if km.get("annahme") else ""), _e(w.get("palm_name") or km.get("palm_name")),
                       _e(json.dumps(km.get("palm"), ensure_ascii=False)), _z(w.get("albedo")), _z(w.get("emissivitaet")),
                       _z(w.get("z0_m")), _e(extra)])
    if zeilen:
        t.append(f"<h3>{'Materialkatalog' if alle else 'Katalogmaterialien der Maßnahmen'}</h3>"
                 "<p>PALM-Typwerte aus dem PALM-Quelltext: " + _e(werte.get("quelle")) + "</p>" +
                 _tab(["Code", "Material", "PALM-Typ", "Zuordnung", "Albedo", "Emissivität", "z0 (m)", "Weiteres"], zeilen))
        if fj.get("art") == "paket" and m and namen:
            t.append("<p>Katalogbeläge auf einem Paket mit eigenen Sätzen bekommen seit 22.11.2026 den PALM-Unterbau "
                     "ihres Typs (Treiber: belag_unterbau_ergaenzt).</p>")
    return "".join(t)


AUSGABEN = [
    ("<fall>_bericht.html / .json / .sha256", "dieser Bericht, maschinenlesbar und mit Prüfsummen; nie überschrieben"),
    ("lauf/", "Fallangaben, Fallrezept, Kennzeichnung, Antrieb, Szenario, PALM-Namelist (parin), Kopf und Rechenzeit"),
    ("lauf/<fall>_paketstand/", "Textdateien des Standortpakets zur Bauzeit (ab 22.11.2026)"),
    ("szenario_paket/", "GIS-Fassung des Szenarios (nur bei Maßnahmen)"),
    ("analyse/", "Untersuchungsgebiet: je Größe ein GeoTIFF (ein Band je Ausgabezeit) mit QGIS-Stil (.qml), "
                 "Messpunkte als GeoPackage, Tabellen als CSV, Erklärung in LIESMICH.txt"),
    ("ablage.json", "SHA-256 jeder abgelegten Datei, Code-Stand, Fehler beim Ablegen"),
    ("notiz.md", "eigene Notiz zum Lauf; änderbar, daher nicht in ablage.json"),
    ("Rohpaket (Herunterladen)", "alle Lauf-Dateien mit NetCDF; Prüfung gegen diesen Bericht mit lauf_paket.py pruefen"),
]


def _ausgaben_html(job: Path, fall: str, daten: Path | None) -> str:
    t = ["<p>Die Rohausgabe (NetCDF, Treiber) bleibt im Jobordner des Servers. Nach dem Lauf werden die Ergebnisse "
         "in den Datenordner abgelegt" + (f" (<code>{_e(_ziel(job, fall, daten))}</code>)" if daten else "") +
         "; „Herunterladen“ liefert sie als ZIP.</p>",
         _tab(["Teil", "Inhalt"], [[f"<code>{_e(a)}</code>", _e(b)] for a, b in AUSGABEN])]
    z = _ziel(job, fall, daten) if daten else None
    li = z / "analyse" / "LIESMICH.txt" if z else None
    if li is not None and li.exists():
        t.append("<details><summary>LIESMICH.txt des Analysepakets</summary><pre style=\"white-space:pre-wrap\">"
                 + _e(li.read_text(encoding="utf-8", errors="replace")) + "</pre></details>")
    return "".join(t)


def _ziel(job: Path, fall: str, daten: Path) -> Path:
    from .ablegen import ziel_ordner
    return ziel_ordner(daten, job, fall)


def abschnitte(job: Path, fall: str, fj: dict, sz: dict | None) -> tuple[str, dict]:
    """HTML der drei Abschnitte und die Angaben dazu für das JSON des Berichts."""
    stand = paketstand(job, fall, fj)
    paket = paketordner(job, fall, fj)
    daten = _daten(paket)
    teile = [
        '<h2 id="eingaben">Eingaben und Herkunft</h2><h3>Standortpaket</h3>' +
        (_paket_html(stand, paket) if fj.get("art") == "paket" else
         f"<p>Kein Standortpaket (Art {_e(fj.get('art'))}); Quelle <code>{_e(fj.get('quelle'))}</code>.</p>"),
        "<h3>Wetter</h3>" + _wetter_html(job, fall, fj, daten) + _windregel_html(fj),
        '<h2 id="material">Materialgrundlagen</h2>' + _material_html(stand, fj, sz),
        '<h2 id="ausgaben">Ausgaben</h2>' + _ausgaben_html(job, fall, daten),
    ]
    return "".join(teile), {"paketstand": {"ordner": str(stand["ordner"]) if stand.get("ordner") else None,
                                           "beleg": stand["beleg"]}}
