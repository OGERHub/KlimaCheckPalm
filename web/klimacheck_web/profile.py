"""Unterrichtsprofile: Darstellung, fachliche Auswahl und Web-Berechtigungen.

Keine Änderung am Rechenkern oder an bereits laufenden Jobs. Ohne eigene
Konfiguration gilt das mitgelieferte offene Profil. Die Admin-Anmeldung ist
unabhängig vom LAN-Zugang, auch auf localhost.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import json
import math
import os
import re
import tempfile
import threading
import time
from contextvars import ContextVar
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ASSISTENT_SCHRITTE = {"ueberblick", "modell", "wetter", "rechnung", "pruefen"}
ASSISTENT_GRAFIKEN = {"", "gebaeude", "utci", "begruenung", "baum", "palmbaum", "tiefe", "oberflaeche", "wind", "bilanz", "luft", "mrt", "vegetation"}
ASSISTENT_AKTIONEN = {"ansehen", "baum", "rechteck", "vergleichen"}
VORLAGE = Path(__file__).with_name("unterrichtsprofile.json")
COOKIE = "kc_admin"
GUELTIG_S = 8 * 3600
AKTUELL = ContextVar("kc_unterrichtsprofil", default=None)  # None = Admin/außerhalb einer Webanfrage
PROJEKTE = ContextVar("kc_tokenprojekte", default=None)  # Zusätzliche Projektgrenze des Tokens.
SZENARIEN = ContextVar("kc_tokenszenarien", default=None)  # Sichtbarkeit und Bearbeitung getrennt.
AKTEUR = ContextVar("kc_akteur", default=None)  # Keine personenbezogenen Angaben in Modelleingaben.
ORDNUNG = ContextVar("kc_ordnung", default=None)  # Private Ersteller-/Archivmetadaten je Anfrage.
RECHNUNG = {"stufe": 1, "von": 9, "bis": 18, "tag": "2026-07-20", "winddamp": False,
            "baeume_weglassen": True, "sonne_ab": 30.0, "modus": "les", "antrieb": "heisser_tag",
            "puffer": 2.0, "transpiration": True, "kontext": 0.0, "antrieb_reihe": None,
            "ensemble": 0, "wind_min": None}
RECHTE = {
    "szenarien_bearbeiten": "Szenarien anlegen, gestalten und zurücknehmen",
    "szenarien_loeschen": "Szenarien löschen", "importieren": "Szenarien importieren",
    "exportieren": "Export und Herunterladen", "rechnen": "Simulationen vorbereiten und starten",
    "batch": "Batches anlegen, starten und löschen", "projekte_verwalten": "Projekte anlegen",
    "wetter_bearbeiten": "Wetterparameter bearbeiten und Profile speichern",
    "plaene_hochladen": "Pläne hochladen", "laeufe_loeschen": "Simulationen löschen",
    "diagnose": "Logs, Befehle und Randprofile ansehen"}
WERKZEUGE = {"belag": "Beläge", "vegetation_zellen": "Vegetation malen", "baum": "Baum",
             "baum_entfernen": "Baum entfernen", "palm_baum": "PALM-Baum",
             "palm_baum_entfernen": "PALM-Baum entfernen", "fassadengruen": "Fassade begrünen",
             "dachgruen": "Dach begrünen", "gebaeude": "Neubau", "abriss": "Abriss",
             "gebaeude_aendern": "Gebäude ändern"}
AUSWERTUNGEN = {"utci": "UTCI", "pt": "PT (nicht PET)", "mrt": "Tₘᵣₜ", "ofl": "Oberflächentemperatur",
                "luft": "Lufttemperatur", "wind": "Wind", "bilanz": "Energiebilanz",
                "tiefe": "Bodentemperatur nach Tiefe", "schatten": "Schattenwurf und Sonnenstunden",
                "weitere": "Weitere PALM-Ausgaben"}
_sperre = threading.Lock()


class Verboten(ValueError):
    """Eine Webaktion ist im aktuellen Unterrichtsprofil nicht freigegeben."""


def admin_passwort() -> str:
    """Adminpasswort im Klartext (Übergang). Nur noch für die Prüfung ohne Hash und für die bestehenden
    Bestandskennungen des Tokenmodells (benutzer.zugangs_id); Sitzungen nutzen sitzungsschluessel()."""
    return os.environ.get("KC_ADMIN_PASSWORT", "")


def admin_passwort_hash() -> str:
    return os.environ.get("KC_ADMIN_PASSWORT_HASH", "")


def admin_eingerichtet() -> bool:
    return bool(admin_passwort_hash() or admin_passwort())


def sitzungsschluessel() -> str:
    """Schlüssel für alle Sitzungen (Admin, Nutzer). Eigener Zufallswert KC_SITZUNG_SCHLUESSEL; ohne ihn
    übergangsweise das Klartext-Adminpasswort wie bisher. Ein neuer Schlüssel beendet alle Sitzungen."""
    s = os.environ.get("KC_SITZUNG_SCHLUESSEL", "")
    if s and len(s) < 32:
        raise ValueError("KC_SITZUNG_SCHLUESSEL: mindestens 32 Zeichen (scripts/geheimnisse.py sitzungsschluessel)")
    return s or admin_passwort()


def admin_cookie() -> str:
    if not sitzungsschluessel():
        raise ValueError("Kein Sitzungsschlüssel: KC_SITZUNG_SCHLUESSEL setzen (scripts/geheimnisse.py sitzungsschluessel)")
    bis = str(int(time.time()) + GUELTIG_S)
    sig = hmac.new(sitzungsschluessel().encode(), ("kc-admin:" + bis).encode(), hashlib.sha256).hexdigest()
    return bis + "." + sig


def ist_admin(cookie: str | None) -> bool:
    geheim = sitzungsschluessel()
    if not geheim or not cookie:
        return False
    try:
        bis, sig = cookie.split(".", 1)
        zeit = int(bis)
        if not int(time.time()) < zeit <= int(time.time()) + GUELTIG_S:
            return False
        soll = hmac.new(geheim.encode(), ("kc-admin:" + bis).encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, soll)
    except (ValueError, TypeError):
        return False


def passwort_pruefen(eingabe: str) -> bool:
    """Adminpasswort prüfen: gegen KC_ADMIN_PASSWORT_HASH (scrypt), sonst gegen den Klartext (Übergang)."""
    h = admin_passwort_hash()
    if h:
        from . import zugaenge
        return zugaenge.passwort_pruefen(eingabe or "", h)
    geheim = admin_passwort()
    return bool(geheim) and hmac.compare_digest((eingabe or "").encode(), geheim.encode())


def _objekt(wert, schluessel, ort):
    if not isinstance(wert, dict) or set(wert) != set(schluessel):
        raise ValueError(f"{ort}: erwartet {', '.join(schluessel)}")


def _liste(wert, ort, erlaubt=None):
    if wert is None:
        return
    if not isinstance(wert, list) or any(not isinstance(x, str) or not x for x in wert):
        raise ValueError(f"{ort}: null (= alle) oder Liste von Kennungen")
    if len(set(wert)) != len(wert) or (erlaubt is not None and set(wert) - set(erlaubt)):
        raise ValueError(f"{ort}: doppelte oder unbekannte Kennungen")


def rechenwerte(p):
    r = p["rechnung"]
    gemeinsam = json.loads((REPO / "site/gemeinsam/rechenprofile.json").read_text(encoding="utf-8"))
    if r["profil"] not in gemeinsam or not isinstance(gemeinsam[r["profil"]], dict):
        raise ValueError(f"Rechenprofil {r['profil']!r} unbekannt")
    aus = {**RECHNUNG, **gemeinsam[r["profil"]], **r["werte"]}
    if p["darstellung"].get("ablauf") == "entdecken":
        aus.update(modus="oberflaeche",ensemble=0)
    return aus


def assistent_pruefen(a):
    """Inhalte und Anordnung prüfen; Berechtigungen bleiben davon getrennt."""
    _objekt(a,("titel","einleitung","schritte","beschriftungen") + (("lernmodus",) if "lernmodus" in a else ()),"Assistent")
    if "lernmodus" in a and type(a["lernmodus"]) is not bool:
        raise ValueError("Assistent: lernmodus braucht true/false")
    def text(v,maximum,leer=True):
        if not isinstance(v,str) or len(v)>maximum or (not leer and not v.strip()):
            raise ValueError("Assistent: Text fehlt oder ist zu lang")
    text(a["titel"],100,False);text(a["einleitung"],2000)
    schritte=a["schritte"]
    if not isinstance(schritte,list) or not 2<=len(schritte)<=5:
        raise ValueError("Assistent: zwei bis fünf vorhandene Bausteine auswählen")
    ids=[]
    for s in schritte:
        _objekt(s,("baustein","titel","text","grafik") + tuple(k for k in ("abschluss","aktionen") if k in s),"Assistent-Schritt")
        if "abschluss" in s:
            text(s["abschluss"],1000)
        if a.get("lernmodus"):
            text(s.get("abschluss"),1000,False)
        if "aktionen" in s:
            _liste(s["aktionen"],"Assistent-Aktionen",ASSISTENT_AKTIONEN)
            if s["aktionen"] is None:
                raise ValueError("Assistent: Aktionen brauchen eine explizite Liste")
        if not isinstance(s["baustein"],str) or not isinstance(s["grafik"],str) or s["baustein"] not in ASSISTENT_SCHRITTE or s["grafik"] not in ASSISTENT_GRAFIKEN:
            raise ValueError("Assistent: unbekannter Baustein oder Grafik")
        text(s["titel"],100,False);text(s["text"],2000);ids.append(s["baustein"])
    if len(set(ids))!=len(ids) or ids[0]!="ueberblick" or ids[-1]!="pruefen":
        raise ValueError("Assistent: Überblick zuerst, Prüfen zuletzt; jeden Baustein höchstens einmal")
    from klimacheck_core.fallrezept import VORGABEN
    from klimacheck_core.antrieb import ANTRIEB_FELDER
    if not isinstance(a["beschriftungen"],dict) or set(a["beschriftungen"])-set(VORGABEN)-set(ANTRIEB_FELDER):
        raise ValueError("Assistent: unbekannte Feldbeschriftung")
    for value in a["beschriftungen"].values():
        text(value,120,False)


def pruefe(d):
    """Strenges Schema; unbekannte Schlüssel und nicht endliche Zahlen ablehnen."""
    _objekt(d, ("version", "aktiv", "profile"), "Konfiguration")
    if type(d["version"]) is not int or d["version"] != 1 or not isinstance(d["profile"], dict) or not d["profile"]:
        raise ValueError("version = 1 und mindestens ein Profil nötig")
    if not isinstance(d["aktiv"], str) or d["aktiv"] not in d["profile"]:
        raise ValueError("Aktives Profil fehlt")
    for name, p in d["profile"].items():
        if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
            raise ValueError("Profilkennung: 1–32 Zeichen a–z, 0–9, _")
        _objekt(p, ("titel", "darstellung", "unterricht", "rechnung", "rechte"), name)
        if not isinstance(p["titel"], str) or not 1 <= len(p["titel"]) <= 200:
            raise ValueError(f"{name}: Titel nötig (bis 200 Zeichen)")
        a, u, r = p["darstellung"], p["unterricht"], p["rechnung"]
        _objekt(a, ("modus", "wechsel") + tuple(k for k in ("ablauf","assistent") if k in a), name + ".darstellung")
        if "assistent" in a:
            assistent_pruefen(a["assistent"])
        if a.get("ablauf", "wahl") not in ("wahl", "wissenschaft", "unterricht", "entdecken"):
            raise ValueError("Unbekannter Arbeitsablauf")
        if a["modus"] not in ("einfach", "ausfuehrlich") or type(a["wechsel"]) is not bool:
            raise ValueError("Darstellung: einfach/ausfuehrlich und wechsel = true/false")
        felder = ("werkzeuge", "materialien", "baumvorlagen", "wetter", "auswertungen", "projekte")
        _objekt(u, felder + (("baumparameter_frei",) if "baumparameter_frei" in u else ()), name + ".unterricht")
        if "baumparameter_frei" in u and type(u["baumparameter_frei"]) is not bool:
            raise ValueError("baumparameter_frei: true oder false")
        for k in ("werkzeuge", "materialien", "wetter", "auswertungen", "projekte"):
            _liste(u[k], name + "." + k, {"werkzeuge": WERKZEUGE, "auswertungen": AUSWERTUNGEN}.get(k))
        _liste(p["rechte"], name + ".rechte", RECHTE)
        if p["rechte"] is None:
            raise ValueError("rechte muss eine explizite Liste sein")
        _objekt(r, ("profil", "werte", "veraenderbar"), name + ".rechnung")
        if not isinstance(r["profil"], str) or not isinstance(r["werte"], dict) or set(r["werte"]) - set(RECHNUNG):
            raise ValueError("Rechnung: unbekannte Vorgabe")
        _liste(r["veraenderbar"], "rechnung.veraenderbar", RECHNUNG)
        werte = rechenwerte(p)
        for k, v in werte.items():
            vorgabe = RECHNUNG[k]
            if v is not None and isinstance(v, (dict, list)):
                raise ValueError(f"Rechnung: {k} braucht einen Einzelwert")
            if isinstance(v, float) and not math.isfinite(v):
                raise ValueError(f"Rechnung: {k} ist nicht endlich")
            if type(vorgabe) is bool and type(v) is not bool:
                raise ValueError(f"Rechnung: {k} braucht true/false")
        for k in ("stufe", "von", "bis", "ensemble"):
            if type(werte[k]) is not int:
                raise ValueError(f"Rechnung: {k} braucht eine ganze Zahl")
        for k in ("puffer", "sonne_ab", "kontext", "wind_min"):
            v = werte[k]
            if v is None and k != "kontext":
                continue
            if type(v) not in (int, float):
                raise ValueError(f"Rechnung: {k} braucht eine Zahl")
        from datetime import date
        try:
            date.fromisoformat(werte["tag"])
        except (ValueError, TypeError):
            raise ValueError("Rechnung: tag = JJJJ-MM-TT") from None
        for k in ("antrieb", "antrieb_reihe"):
            if werte[k] is not None and (not isinstance(werte[k], str) or not werte[k]):
                raise ValueError(f"Rechnung: {k} braucht eine Kennung oder null")
        if werte["modus"] not in ("les", "oberflaeche"):
            raise ValueError("Rechnung: modus = les/oberflaeche")
        if werte["puffer"] is not None and not 0.25 <= werte["puffer"] <= 10:
            raise ValueError("Rechnung: Puffer 0,25 bis 10")
        if not 0 <= werte["kontext"] <= 300 or not 0 <= werte["ensemble"] <= 99:
            raise ValueError("Rechnung: Umgebung 0 bis 300, Ensemble 0 bis 99")
        if not 0 <= werte["von"] < werte["bis"] <= 24:
            raise ValueError("Rechnung: 0 <= von < bis <= 24")
        vorlagen = u["baumvorlagen"]
        if vorlagen is not None:
            if not isinstance(vorlagen, list):
                raise ValueError("baumvorlagen: null oder Liste")
            ids = set()
            from klimacheck_core.szenario import pruefe_massnahme
            from klimacheck_core.standort import lade_katalog
            for t in vorlagen:
                _objekt(t, ("id", "name", "massnahme"), "Baumvorlage")
                if not isinstance(t["id"], str) or not re.fullmatch(r"[a-z0-9_]{1,32}", t["id"]) or t["id"] in ids:
                    raise ValueError("Baumvorlage: ungültige oder doppelte id")
                ids.add(t["id"])
                if not isinstance(t["name"], str) or not t["name"] or not isinstance(t["massnahme"], dict):
                    raise ValueError("Baumvorlage: Name und massnahme nötig")
                m = t["massnahme"]
                if m.get("typ") not in ("baum", "palm_baum") or set(m) & {"x", "y"}:
                    raise ValueError("Baumvorlage: Baumparameter ohne Position")
                erlaubt = ({"typ", "hoehe", "kronenansatz", "kronenradius", "dichte", "art"} if m["typ"] == "baum" else
                           {"typ", "gattung", "hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form"})
                if set(m) - erlaubt:
                    raise ValueError("Baumvorlage: unbekannte Parameter")
                # PALM-Gattungsauflösung erfolgt wie bisher erst bei Anwendung,
                # damit Konfigurationspflege keine laufende PALM-Installation benötigt.
                if m["typ"] == "baum":
                    pruefe_massnahme(dict(m, x=0, y=0), lade_katalog())
                elif not isinstance(m.get("gattung"), str) or not m["gattung"]:
                    raise ValueError("PALM-Baumvorlage: Gattung nötig")
                else:
                    for k in ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai"):
                        if k in m and (type(m[k]) not in (int, float) or not math.isfinite(m[k]) or m[k] <= 0):
                            raise ValueError(f"PALM-Baumvorlage: {k} muss > 0 sein")
                    if "form" in m and (type(m["form"]) is not int or m["form"] not in range(1, 7)):
                        raise ValueError("PALM-Baumvorlage: form = 1 bis 6")
    json.dumps(d, allow_nan=False)
    return copy.deepcopy(d)


class Profile:
    def __init__(self, datei: Path):
        self.datei = datei

    def lesen(self):
        with _sperre:
            return pruefe(json.loads((self.datei if self.datei.exists() else VORLAGE).read_text(encoding="utf-8")))

    def speichern(self, d, erwartet=None):
        d = pruefe(d)
        text = json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with _sperre:
            if erwartet is not None:
                jetzt = pruefe(json.loads((self.datei if self.datei.exists() else VORLAGE).read_text(encoding="utf-8")))
                if revision(jetzt) != erwartet:
                    raise Konflikt("Profile wurden inzwischen geändert; bitte neu laden")
            self.datei.parent.mkdir(parents=True, exist_ok=True)
            name = None
            try:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.datei.parent,
                                                 prefix=self.datei.name + ".", delete=False) as f:
                    name = f.name
                    f.write(text)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(name, self.datei)
            finally:
                if name and os.path.exists(name):
                    os.unlink(name)
        return d


class Konflikt(ValueError):
    """Konkurrierende oder direkt an der Datei vorgenommene Änderung."""


def revision(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def hat(p, recht):
    return p is None or recht in p["rechte"]


def offen(p):
    return p is None or (p["darstellung"].get("ablauf") != "entdecken" and set(p["rechte"]) == set(RECHTE) and p["rechnung"]["veraenderbar"] is None
                         and p["rechnung"]["profil"] == "les_standard" and not p["rechnung"]["werte"]
                         and alle_auswahlen(p))


def alle_auswahlen(p):
    return all(p["unterricht"][k] is None for k in
               ("werkzeuge", "materialien", "baumvorlagen", "wetter", "auswertungen", "projekte"))


def baum_erlaubt(p, m, vorlagen):
    parameter = {k: v for k, v in m.items() if k not in ("x", "y", "vorlage")}
    if not parameter.get("art"):
        parameter.pop("art", None)
    if any(parameter == v["massnahme"] for v in vorlagen):
        return True
    if not p["unterricht"].get("baumparameter_frei", False):
        return False
    # Veränderbar sind die Baumparameter, nicht die freigegebene Gattung oder der Typ.
    aenderbar = ({"hoehe", "kronenansatz", "kronenradius", "dichte", "art"} if m["typ"] == "baum" else
                 {"hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form"})
    fest = {k: v for k, v in parameter.items() if k not in aenderbar}
    return any(m.get("vorlage") == t["id"] and
               fest == {k: v for k, v in t["massnahme"].items() if k not in aenderbar}
               for t in vorlagen)


def auswahl(p, feld, wert):
    if feld == "projekte" and PROJEKTE.get() is not None and wert not in PROJEKTE.get():
        return False
    if p is None:
        return True
    w = p["unterricht"][feld]
    return w is None or wert in w


def szenario_erlaubt(projekt, name, schreiben=False, freigaben=None):
    grenzen = SZENARIEN.get() if freigaben is None else freigaben
    grenze = (grenzen or {}).get(projekt)
    return grenze is None or name in grenze["bearbeitbar" if schreiben else "sichtbar"]


def gruppe(g):
    b = g.removesuffix("_av")
    return {"utci": "utci", "bio_utci": "utci", "bio_perct": "pt", "bio_mrt": "mrt",
            "tsurf": "ofl", "ta2m": "luft", "ta_2m": "luft", "wind": "wind", "bilanz": "bilanz", "tiefe": "tiefe",
            "rad_net": "bilanz", "shf": "bilanz", "qsws": "bilanz", "ghf": "bilanz"}.get(b, "weitere")


def groesse_erlaubt(p, g):
    return auswahl(p, "auswertungen", gruppe(g))


def massnahmen_pruefen(p, massnahmen):
    for m in massnahmen:
        if not isinstance(m, dict) or not auswahl(p, "werkzeuge", m.get("typ")):
            raise Verboten("Dieses Werkzeug ist im Unterrichtsprofil nicht freigegeben")
        if m.get("typ") in ("belag", "abriss") and not auswahl(p, "materialien", m.get("material")):
            raise Verboten("Dieses Material ist im Unterrichtsprofil nicht freigegeben")
        if p is not None and m.get("typ") in ("baum", "palm_baum"):
            t = p["unterricht"]["baumvorlagen"]
            if t is not None:
                if not baum_erlaubt(p, m, t):
                    raise Verboten("Baum oder Parameter sind im Unterrichtsprofil nicht freigegeben")


def einstellungen(p, geliefert):
    if p is None:
        return geliefert
    werte = rechenwerte(p)
    frei = p["rechnung"]["veraenderbar"]
    for k, v in geliefert.items():
        if k not in werte:
            raise Verboten(f"Unbekannte Recheneinstellung {k}")
        if frei is not None and k not in frei and v != werte[k]:
            raise Verboten(f"Recheneinstellung {k} ist durch das Unterrichtsprofil festgelegt")
        werte[k] = v
    wetter = werte.get("antrieb_reihe") or werte.get("antrieb")
    if p["darstellung"].get("ablauf") == "entdecken" and (werte["modus"] != "oberflaeche" or werte["ensemble"]):
        raise Verboten("Entdecken verwendet ausschließlich die Oberflächenrechnung")
    if not auswahl(p, "wetter", wetter):
        raise Verboten("Diese Wetterlage ist im Unterrichtsprofil nicht freigegeben")
    return werte


def szenario_pruefen(sp, p, sid, name):
    massnahmen_pruefen(p, sp.szenario(sid, name)["massnahmen"])


def fall_pruefen(sp, p, fall):
    if p is None or p["unterricht"]["projekte"] is None:
        return
    job = sp.k.jobs / sp._fall(fall)
    sid = None
    for name in ("fall", "webprofil"):                 # gebauter Fall, dann noch nicht gebauter Web-Batch-Fall
        datei = job / f"{fall}_{name}.json"
        if datei.exists():
            sid = json.loads(datei.read_text(encoding="utf-8")).get("standort_id")
            break
    else:                                               # Batch von der Kommandozeile: nur das Fallrezept
        datei = job / f"{fall}_rezept.json"
        if not datei.exists():
            raise Verboten("Simulation ohne lesbare Projektzuordnung")
        sid = json.loads(datei.read_text(encoding="utf-8"))["projekt"]["kennung"]
    if not auswahl(p, "projekte", sid):
        raise Verboten("Simulation gehört nicht zu einem freigegebenen Projekt")


def start_pruefen(sp, p, fall):
    fall_pruefen(sp, p, fall)
    # Im vollständig offenen Modus bleiben vorhandene Jobs ohne neue Metadaten startbar.
    if p is None or (p["rechnung"]["veraenderbar"] is None and
                     alle_auswahlen(p)):
        return
    job = sp.k.jobs / sp._fall(fall)
    meta = job / f"{fall}_webprofil.json"
    if not meta.exists():
        raise Verboten("Vorbereiteter Altfall: Start durch Admin oder im offenen Profil")
    m = json.loads(meta.read_text(encoding="utf-8"))
    if m.get("wetter_bearbeitet") and not hat(p,"wetter_bearbeiten"):
        raise Verboten("Eigene Wetterwerte sind nicht freigegeben")
    einstellungen(p, m["einstellungen"])
    sz = job / f"{fall}_szenario.json"
    if sz.exists():
        massnahmen_pruefen(p, json.loads(sz.read_text(encoding="utf-8"))["massnahmen"])


def pruefe_anfrage(sp, bt, p, methode, pfad, q, d):
    """Vor Nebenwirkungen prüfen; neue schreibende API-Wege sind zunächst gesperrt."""
    if offen(p):
        return
    erlaubt = {
        ("POST", "/api/szenario"): "szenarien_bearbeiten", ("POST", "/api/massnahme"): "szenarien_bearbeiten",
        ("POST", "/api/rueckgaengig"): "szenarien_bearbeiten", ("POST", "/api/szenario/beschreibung"): "szenarien_bearbeiten",
        ("DELETE", "/api/szenario"): "szenarien_loeschen", ("POST", "/api/szenario/import"): "importieren",
        ("POST", "/api/szenario/archiv"): "szenarien_bearbeiten", ("POST", "/api/fall/archiv"): "rechnen",
        ("POST", "/api/projekt"): "projekte_verwalten", ("POST", "/api/arbeitsraum"): "szenarien_bearbeiten",
        ("POST", "/api/antrieb"): "wetter_bearbeiten",
        ("POST", "/api/plan"): "plaene_hochladen", ("POST", "/api/fall"): "rechnen",
        ("POST", "/api/berechnen"): "rechnen", ("POST", "/api/lauf"): "rechnen",
        ("POST", "/api/fall/vorbereiten"): "rechnen", ("POST", "/api/fall/ausfuehren"): "rechnen",
        ("POST", "/api/fall/formular"): "rechnen",
        ("DELETE", "/api/fall"): "laeufe_loeschen", ("POST", "/api/batch"): "batch",
        ("POST", "/api/batch/start"): "batch", ("DELETE", "/api/batch"): "batch",
        ("POST", "/api/export"): "exportieren", ("POST", "/api/lieferung/roh"): "exportieren",
        ("POST", "/api/modell/export"): "exportieren",
        ("POST", "/api/lauf/log/oeffnen"): "diagnose"}
    lesen_post = {"/api/antrieb/vorschau", "/api/ergebnis/reihe", "/api/ergebnis/bilanz", "/api/ergebnis/tiefe"}
    recht = erlaubt.get((methode, pfad))
    if recht and not hat(p, recht):
        raise Verboten(f"Nicht freigegeben: {RECHTE[recht]}")
    if methode not in ("GET", "HEAD", "OPTIONS") and recht is None and pfad not in lesen_post:
        raise Verboten("Diese Aktion ist im Unterrichtsprofil nicht freigegeben")
    if (pfad in ("/werkzeuge", "/api/werkzeuge", "/api/befehle", "/api/protokoll", "/api/fall/profile")
            or pfad.startswith("/api/lauf/log")) and not hat(p, "diagnose"):
        raise Verboten("Diagnose ist nicht freigegeben")
    if (pfad == "/api/szenario/export" or pfad.startswith("/api/lieferung")) and not hat(p, "exportieren"):
        raise Verboten("Export ist nicht freigegeben")
    if pfad.startswith("/api/batch") and not hat(p, "batch"):
        raise Verboten("Batches sind nicht freigegeben")
    a = {**q, **d}
    sid = a.get("standort")
    if sid is not None and not auswahl(p, "projekte", sid):
        raise Verboten("Projekt ist nicht freigegeben")
    for k in ("fall", "vergleich"):
        if a.get(k):
            fall_pruefen(sp, p, a[k])
    g = a.get("groesse")
    if g and not groesse_erlaubt(p, g):
        raise Verboten("Auswertung ist nicht freigegeben")
    if pfad in ("/api/ergebnis/bilanz", "/api/ergebnis/tiefe") and not auswahl(p, "auswertungen", pfad.rsplit("/", 1)[1]):
        raise Verboten("Auswertung ist nicht freigegeben")
    if pfad == "/api/schatten" and not auswahl(p, "auswertungen", "schatten"):
        raise Verboten("Schattenauswertung ist nicht freigegeben")
    if pfad in ("/api/messreihe/tag", "/api/messreihe/kalender") and not auswahl(p, "wetter", a.get("id")):
        raise Verboten("Wetterlage ist nicht freigegeben")
    if (pfad == "/api/batch/start" or (pfad == "/api/batch" and methode in ("GET", "DELETE"))) and a.get("name"):
        b = bt._lesen(a["name"])
        if not auswahl(p, "projekte", b["standort"]):
            raise Verboten("Batch gehört nicht zu einem freigegebenen Projekt")
    if methode != "POST":
        return
    if pfad == "/api/massnahme":
        massnahmen_pruefen(p, [d.get("massnahme")])
    if pfad == "/api/szenario/import":
        massnahmen_pruefen(p, d.get("inhalt", {}).get("massnahmen", []))
    if pfad == "/api/antrieb/vorschau" and not hat(p, "wetter_bearbeiten"):
        if not any(d.get("werte") == a["werte"] for a in sp.antriebe() if auswahl(p, "wetter", a["name"])):
            raise Verboten("Nur die freigegebene Wetterlage darf angezeigt werden")
    if pfad == "/api/szenario":
        szenario_pruefen(sp, p, sid, d.get("kopie_von", "ist"))
    if pfad in ("/api/fall", "/api/berechnen", "/api/fall/vorbereiten"):
        einstellungen(p, {k: v for k, v in d.items() if k not in ("standort", "szenario", "zweck", "tags")})
        szenario_pruefen(sp, p, sid, d.get("szenario"))
    if pfad in ("/api/lauf", "/api/fall/ausfuehren"):
        start_pruefen(sp, p, d["fall"])
    if pfad == "/api/batch":
        if not hat(p, "rechnen"):
            raise Verboten("Simulationen vorbereiten ist nicht freigegeben")
        for e in d.get("eintraege", []):
            einstellungen(p, e.get("einstellungen", {}))
            szenario_pruefen(sp, p, sid, e.get("szenario", "ist"))
    if pfad == "/api/batch/start":
        if not hat(p, "rechnen"):
            raise Verboten("Simulationen starten ist nicht freigegeben")
        for e in b["eintraege"]:
            start_pruefen(sp, p, e["fall"])


def snapshot(sp, fall, werte, standort):
    """Zusätzliche Web-Metadaten nur für neu über die API gebaute Fälle."""
    p = sp.k.jobs / sp._fall(fall) / f"{fall}_webprofil.json"
    p.write_text(json.dumps({"standort_id": standort, "einstellungen": werte}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
