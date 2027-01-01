"""Unterrichtsprofile: Darstellung, fachliche Auswahl und Web-Berechtigungen.

Keine Änderung am Rechenkern oder an bereits laufenden Jobs. Jeder Zugang trägt eine
Nutzervorlage (Rolle); ohne eigene Konfiguration gelten die mitgelieferten Vorlagen
(unterrichtsprofile.json), ein Zugang ohne vorhandene Vorlage wird abgewiesen
(msg.access.no_teaching_profile). Die Vorlage „offen“ ist noch mitgeliefert und entfällt im
Wartungsfenster (scripts/rollen_zusammenlegen.py, Abbildung auf „forschung“). Der Admin ohne
„Ansicht als“ hat kein Profil. Die Admin-Anmeldung ist unabhängig vom LAN-Zugang, auch auf
localhost.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import json
import math
import os
import re
import sys
import tempfile
import threading
import time
from contextvars import ContextVar
from pathlib import Path

from klimacheck_core.fallrezept import RECHNUNGSFELDER
from klimacheck_core.meldungen import Laufzeitfehler, Meldung
from klimacheck_core.szenario import PALMBAUMFELDER

from . import lernpfade, wertelisten

REPO = Path(__file__).resolve().parents[2]
ASSISTENT_SCHRITTE = {"ueberblick", "modell", "wetter", "rechnung", "pruefen"}
ASSISTENT_GRAFIKEN = {"", "gebaeude", "utci", "begruenung", "baum", "palmbaum", "tiefe", "oberflaeche", "wind", "bilanz", "luft", "mrt", "vegetation"}
ASSISTENT_AKTIONEN = {"ansehen", "baum", "rechteck", "vergleichen", "planen"}
VORLAGE = Path(__file__).with_name("unterrichtsprofile.json")
COOKIE = "kc_admin"
GUELTIG_S = 8 * 3600
AKTUELL = ContextVar("kc_unterrichtsprofil", default=None)  # None = Admin/außerhalb einer Webanfrage
PROJEKTE = ContextVar("kc_tokenprojekte", default=None)  # Zusätzliche Projektgrenze des Tokens.
SZENARIEN = ContextVar("kc_tokenszenarien", default=None)  # Sichtbarkeit und Bearbeitung getrennt.
AKTEUR = ContextVar("kc_akteur", default=None)  # Keine personenbezogenen Angaben in Modelleingaben.
ORDNUNG = ContextVar("kc_ordnung", default=None)  # Private Ersteller-/Archivmetadaten je Anfrage.
# ohne stufe: Pufferstufe entfällt als Eingabe, einzige Stellschraube ist puffer (DECISIONS W3, creu 23.12.2026)
RECHNUNG = {"von": 9, "bis": 18, "tag": "2026-07-20", "winddamp": False,
            "baeume_weglassen": True, "sonne_ab": 1.5, "modus": "les", "antrieb": "heisser_tag",
            "puffer": 2.0, "transpiration": True, "kontext": 0.0, "antrieb_reihe": None,
            "ensemble": 0, "wind_min": None, "vorlauf_verfahren": None,
            "boden_quelle": None, "boden_tief_c": None, "boden_begruendung": None,
            "pufferart": "wind",    # Pufferart (creu 25.12.2026): wind oder gleichmaessig (nur LES, winddamp immer ein)
            # FFT-Anpassung (creu 25.12.2026, nur LES): None = Vorgabe der Rechenart (LES „kleiner“,
            # fallrezept.vorbereiten; Oberfläche und RANS ohne), sonst kleiner, groesser oder keine
            "fft_anpassung": None, "fft_unten": None}
RECHTE = {
    "materialien_bearbeiten": "Eigene Materialien und Profile bearbeiten",
    "szenarien_bearbeiten": "Szenarien anlegen, gestalten und zurücknehmen",
    "szenarien_loeschen": "Szenarien löschen", "importieren": "Szenarien importieren",
    "exportieren": "Export und Herunterladen", "rechnen": "Simulationen vorbereiten und starten",
    "batch": "Batches anlegen, starten und löschen", "projekte_verwalten": "Projekte anlegen",
    "wetter_bearbeiten": "Wetterparameter bearbeiten und Profile speichern",
    "palm_bearbeiten": "PALM-Einstellungen im Expertenmodus bearbeiten",
    "plaene_hochladen": "Pläne hochladen", "laeufe_loeschen": "Simulationen löschen",
    "diagnose": "Logs, Befehle und Randprofile ansehen"}
WERKZEUGE = {"belag": "Beläge", "vegetation_zellen": "Vegetation malen", "baum": "Baum",
             "baum_entfernen": "Baum entfernen", "palm_baum": "PALM-Baum",
             "palm_baum_entfernen": "PALM-Baum entfernen", "fassadengruen": "Fassade begrünen",
             "dachgruen": "Dach begrünen", "gebaeude": "Neubau", "abriss": "Abriss",
             "gebaeude_aendern": "Gebäude ändern", "schattendach": "Schattendach"}
AUSWERTUNGEN = {"utci": "UTCI", "pt": "PT (nicht PET)", "mrt": "Tₘᵣₜ", "ofl": "Oberflächentemperatur",
                "luft": "Lufttemperatur", "wind": "Wind", "bilanz": "Energiebilanz",
                "tiefe": "Bodentemperatur nach Tiefe", "schatten": "Schattenwurf und Sonnenstunden",
                "weitere": "Weitere PALM-Ausgaben"}
_sperre = threading.RLock()


class Verboten(ValueError):
    """Eine Webaktion ist im aktuellen Unterrichtsprofil nicht freigegeben."""


class Verbotenmeldung(Meldung, Verboten):
    """Lokalisierte Meldung für eine verweigerte Aktion."""


class Strukturfehler(ValueError):
    """Die Daten entsprechen nicht der Struktur eines Unterrichtsprofils."""


# Rechte, die keine Nutzervorlage (Profil) trägt, nur eine Abweichung am Zugang (DECISIONS 12.12., Schritt 1).
NUR_AM_ZUGANG = frozenset({"palm_bearbeiten"})

# Stufen (Teil 4a-C, creu 25.12.2026): Einfach, Unterricht, Forschung. Kein eigenes Datenfeld: darstellung.ablauf
# nennt die höchste erlaubte Stufe (entdecken = Einfach, unterricht = Unterricht, wissenschaft oder wahl = Forschung);
# höhere Stufen enthalten die niedrigeren, mit darstellung.wechsel sind sie wählbar. darstellung.modus gilt nicht mehr.
STUFEN = ("einfach", "unterricht", "forschung")
ABLAUF_STUFE = {"entdecken": "einfach", "unterricht": "unterricht", "wissenschaft": "forschung", "wahl": "forschung"}
STUFE_ABLAUF = {"einfach": "entdecken", "unterricht": "unterricht", "forschung": "wissenschaft"}


def stufe(p) -> str:
    """Höchste erlaubte Stufe eines Profils; der Admin (p None) hat Forschung."""
    if p is None:
        return "forschung"
    return ABLAUF_STUFE.get(p.get("darstellung", {}).get("ablauf", "wahl"), "forschung")


def stufen(p) -> list[str]:
    """Wählbare Stufen: mit darstellung.wechsel die höchste und alle darunter, sonst nur die höchste."""
    hoechste = stufe(p)
    if p is not None and not p.get("darstellung", {}).get("wechsel", False):
        return [hoechste]
    return list(STUFEN[:STUFEN.index(hoechste) + 1])


def stufe_erlaubt(p, gewuenscht: str) -> bool:
    return STUFEN.index(gewuenscht) <= STUFEN.index(stufe(p))


def rechenart_pruefen(p, modus, *, palm=False, palm_recht=False) -> None:
    """Eine Prüfung für alle Wege (Formular, Kopie, Bau, Einreihen, Weiterrechnen, Batch, /api/fall, /api/berechnen;
    Teil 4a-C D4): Maßstab ist die Rechenart im Rezept und die höchste erlaubte Stufe des Zugangs, nicht die gewählte
    Ansicht. LES und RANS nur mit erlaubter Forschung; RANS und PALM-Werte zusätzlich mit palm_bearbeiten."""
    if p is not None and modus in ("les", "rans") and stufe(p) != "forschung":
        raise Verbotenmeldung("msg.case_recipe.les_research_only",
                              "LES und RANS sind nur in der Stufe Forschung freigegeben")
    if (modus == "rans" or palm) and not palm_recht:
        raise Verbotenmeldung("msg.case_recipe.expert_access_required",
                              "Für diesen PALM-Fall muss der Expertenmodus am Zugang freigegeben sein")


def rechenfeld(k):
    return "simulation." + RECHNUNGSFELDER.get(k, {
        "antrieb": "forcing_name", "antrieb_reihe": "forcing_series",
    }.get(k, k))


def rechtmeldung(recht, detail):
    return Verbotenmeldung("msg.access.permission_denied", detail,
                           permission=wertelisten.RECHTE[recht].removeprefix("permission."))


def druckloeser_recht(wert, vorgabe, experte: bool) -> None:
    """Drucklöser wählt nur der PALM-Expertenmodus (palm_bearbeiten, creu 29.12.2026); ohne ihn gilt die Vorgabe,
    bei einer Kopie der Löser der Vorlage. Ohne Angabe oder mit der Vorgabe ist nichts zu prüfen."""
    if wert is not None and wert != vorgabe and not experte:
        raise rechtmeldung("palm_bearbeiten", "Den Drucklöser wählt nur der PALM-Expertenmodus")


def admin_passwort_hash() -> str:
    return os.environ.get("KC_ADMIN_PASSWORT_HASH", "")


def sitzungsschluessel() -> str:
    """Schlüssel für alle Sitzungen (Admin, Nutzer): nur KC_SITZUNG_SCHLUESSEL (Härtung 13.12.2026: kein Rückfall
    auf das Adminpasswort). Ein neuer Schlüssel beendet alle Sitzungen."""
    s = os.environ.get("KC_SITZUNG_SCHLUESSEL", "")
    if s and len(s) < 32:
        raise Laufzeitfehler("msg.access.session_key_too_short", "KC_SITZUNG_SCHLUESSEL: mindestens 32 Zeichen (scripts/geheimnisse.py sitzungsschluessel)",
                             env_var="KC_SITZUNG_SCHLUESSEL", min_length=32)
    return s


def geheimnisbefund() -> list[str]:
    """Für den Start: Namen der fehlenden oder ungültigen Geheimnisse, nie ihre Werte."""
    from . import zugaenge
    fehlt = []
    if not zugaenge.hash_gueltig(admin_passwort_hash()):
        fehlt.append("KC_ADMIN_PASSWORT_HASH")
    if len(os.environ.get("KC_SITZUNG_SCHLUESSEL", "")) < 32:
        fehlt.append("KC_SITZUNG_SCHLUESSEL")
    return fehlt


def geheimnispruefung(argv=None) -> int:
    """Für web/starten.sh: 0, wenn Hash und Sitzungsschlüssel vorliegen; sonst Meldung DE und EN, 2."""
    from . import sprachmodul
    fehlt = geheimnisbefund()
    for name in fehlt:
        for sprache in ("de", "en"):
            print(sprachmodul.text(f"cli.secrets.missing.{name}", {}, sprache), file=sys.stderr)
    return 2 if fehlt else 0


def admin_cookie() -> str:
    if not sitzungsschluessel():
        raise Laufzeitfehler("msg.access.session_key_missing", "Kein Sitzungsschlüssel: KC_SITZUNG_SCHLUESSEL setzen (scripts/geheimnisse.py sitzungsschluessel)",
                             env_var="KC_SITZUNG_SCHLUESSEL")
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
    """Adminpasswort prüfen, nur gegen KC_ADMIN_PASSWORT_HASH (scrypt); kein Klartext (Härtung 13.12.2026)."""
    h = admin_passwort_hash()
    if not h:
        return False
    from . import zugaenge
    return zugaenge.passwort_pruefen(eingabe or "", h)


def _objekt(wert, schluessel, ort):
    if not isinstance(wert, dict) or set(wert) != set(schluessel):
        raise Strukturfehler(f"{ort}: erwartet {', '.join(schluessel)}")


def _liste(wert, ort, erlaubt=None):
    if wert is None:
        return
    if not isinstance(wert, list) or any(not isinstance(x, str) or not x for x in wert):
        raise Strukturfehler(f"{ort}: null (= alle) oder Liste von Kennungen")
    if len(set(wert)) != len(wert) or (erlaubt is not None and set(wert) - set(erlaubt)):
        raise Strukturfehler(f"{ort}: doppelte oder unbekannte Kennungen")


def rechenwerte(p):
    r = p["rechnung"]
    gemeinsam = json.loads((REPO / "site/gemeinsam/rechenprofile.json").read_text(encoding="utf-8"))
    if r["profil"] not in gemeinsam or not isinstance(gemeinsam[r["profil"]], dict):
        raise Meldung("msg.teaching_profile.compute_profile_unknown", f"Rechenprofil {r['profil']!r} unbekannt", compute_profile=r["profil"])
    aus = {**RECHNUNG, **gemeinsam[r["profil"]], **r["werte"]}
    if p["darstellung"].get("ablauf") == "entdecken":
        aus.update(modus="oberflaeche",ensemble=0)
    return aus


def assistent_pruefen(a):
    """Inhalte und Anordnung prüfen; Berechtigungen bleiben davon getrennt."""
    _objekt(a,("titel","einleitung","schritte","beschriftungen") + (("lernmodus",) if "lernmodus" in a else ()),"Assistent")
    if "lernmodus" in a and type(a["lernmodus"]) is not bool:
        raise Strukturfehler("Assistent: lernmodus braucht true/false")
    def text(v,maximum,leer=True):
        if not isinstance(v,str) or len(v)>maximum or (not leer and not v.strip()):
            raise Meldung("msg.teaching_profile.assistant_text_invalid", "Assistent: Text fehlt oder ist zu lang", max_length=maximum)
    text(a["titel"],100,False);text(a["einleitung"],2000)
    schritte=a["schritte"]
    if not isinstance(schritte,list) or not 2<=len(schritte)<=5:
        raise Meldung("msg.teaching_profile.assistant_step_count", "Assistent: zwei bis fünf vorhandene Bausteine auswählen", min_count=2, max_count=5)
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
                raise Strukturfehler("Assistent: Aktionen brauchen eine explizite Liste")
        if not isinstance(s["baustein"],str) or not isinstance(s["grafik"],str) or s["baustein"] not in ASSISTENT_SCHRITTE or s["grafik"] not in ASSISTENT_GRAFIKEN:
            raise Strukturfehler("Assistent: unbekannter Baustein oder Grafik")
        text(s["titel"],100,False);text(s["text"],2000);ids.append(s["baustein"])
    if len(set(ids))!=len(ids) or ids[0]!="ueberblick" or ids[-1]!="pruefen":
        raise Meldung("msg.teaching_profile.assistant_step_order", "Assistent: Überblick zuerst, Prüfen zuletzt; jeden Baustein höchstens einmal")
    from klimacheck_core.fallrezept import VORGABEN
    from klimacheck_core.antrieb import ANTRIEB_FELDER
    if not isinstance(a["beschriftungen"],dict) or set(a["beschriftungen"])-set(VORGABEN)-set(ANTRIEB_FELDER)-{"wasser_t"}:
        raise Strukturfehler("Assistent: unbekannte Feldbeschriftung")
    for value in a["beschriftungen"].values():
        text(value,120,False)


def pruefe(d):
    """Strenges Schema; unbekannte Schlüssel und nicht endliche Zahlen ablehnen."""
    extra = tuple(k for k in ("lernpfade", "kursleitungen") if isinstance(d, dict) and k in d)
    # Schritt B der Nutzerverwaltung (DECISIONS 13.12.2026): kein „aktives Profil“ mehr; `aktiv` ist ein
    # unbekannter Schlüssel (scripts/profildatei_umstellen.py entfernt ihn aus einer bestehenden Datei).
    _objekt(d, ("version", "profile") + extra, "Konfiguration")
    if type(d["version"]) is not int or d["version"] != 1 or not isinstance(d["profile"], dict) or not d["profile"]:
        raise Strukturfehler("version = 1 und mindestens ein Profil nötig")
    leitungen = d.get("kursleitungen", {})
    if not isinstance(leitungen, dict) or any(
        k not in d["profile"] or not isinstance(v, str) or not re.fullmatch(r"[a-f0-9]{32}", v)
        for k, v in leitungen.items()
    ):
        raise Strukturfehler("Kursleitung braucht ein vorhandenes Profil und eine feste Zugangskennung")
    try:
        pfade = lernpfade.vorlagen() | lernpfade.pruefen(d.get("lernpfade", {}))
    except ValueError as e:
        raise Strukturfehler(str(e)) from e
    for name, p in d["profile"].items():
        if not re.fullmatch(r"[a-z0-9_]{1,32}", name):
            raise Meldung("msg.teaching_profile.profile_id_invalid", "Profilkennung: 1–32 Zeichen a–z, 0–9, _", max_length=32)
        _objekt(p, ("titel", "darstellung", "unterricht", "rechnung", "rechte")
                + (("expertenmodus",) if isinstance(p, dict) and "expertenmodus" in p else ()), name)
        if type(p.get("expertenmodus", False)) is not bool:
            raise Strukturfehler(f"{name}: expertenmodus = true/false")
        if not isinstance(p["titel"], str) or not 1 <= len(p["titel"]) <= 200:
            raise Meldung("msg.teaching_profile.title_length", f"{name}: Titel nötig (bis 200 Zeichen)", profile_id=name, max_length=200)
        a, u, r = p["darstellung"], p["unterricht"], p["rechnung"]
        # darstellung.modus gilt nicht mehr (Teil 4a-C D1); alte Dateien mit dem Feld bleiben lesbar
        _objekt(a, ("wechsel",) + tuple(k for k in ("modus", "ablauf", "assistent", "kartentitel", "lernpfad") if k in a),
                name + ".darstellung")
        if "lernpfad" in a:
            try:
                lernpfade.zuordnung_pruefen(a["lernpfad"], pfade)
            except ValueError as e:
                raise Strukturfehler(f"{name}: {e}") from e
        if a.get("kartentitel", "study_area") not in ("study_area", "schoolyard"):
            raise Meldung("msg.common.value_not_allowed", "Unbekannter Kartentitel", field="profile.map_title",
                          value=a["kartentitel"], allowed=["study_area", "schoolyard"])
        if "assistent" in a:
            assistent_pruefen(a["assistent"])
        if a.get("ablauf", "wahl") not in ("wahl", "wissenschaft", "unterricht", "entdecken"):
            raise Strukturfehler("Unbekannter Arbeitsablauf")
        if a.get("modus", "einfach") not in ("einfach", "ausfuehrlich") or type(a["wechsel"]) is not bool:
            raise Strukturfehler("Darstellung: einfach/ausfuehrlich und wechsel = true/false")
        felder = ("werkzeuge", "materialien", "baumvorlagen", "wetter", "auswertungen", "projekte")
        _objekt(u, felder + (("baumparameter_frei",) if "baumparameter_frei" in u else ()), name + ".unterricht")
        if "baumparameter_frei" in u and type(u["baumparameter_frei"]) is not bool:
            raise Strukturfehler("baumparameter_frei: true oder false")
        for k in ("werkzeuge", "materialien", "wetter", "auswertungen", "projekte"):
            _liste(u[k], name + "." + k, {"werkzeuge": WERKZEUGE, "auswertungen": AUSWERTUNGEN}.get(k))
        _liste(p["rechte"], name + ".rechte", RECHTE)
        if p["rechte"] is None:
            raise Strukturfehler("rechte muss eine explizite Liste sein")
        if NUR_AM_ZUGANG & set(p["rechte"]):
            raise Meldung("msg.teaching_profile.right_account_only",
                          f"{name}: Expertenmodus nur als Abweichung am Zugang, nicht im Profil", profile_id=name)
        _objekt(r, ("profil", "werte", "veraenderbar"), name + ".rechnung")
        from klimacheck_core.fallrezept import BESTIMMT, von_aussen_ablehnen
        # Alte Lehrprofile mit utc_versatz als Vorgabe oder veränderbar bleiben lesbar: der Eintrag gilt nicht mehr,
        # den Versatz bestimmt die Paketzeitzone (Ortszeit, creu 24.12.2026)
        if isinstance(r["werte"], dict):
            r["werte"] = {k: v for k, v in r["werte"].items() if k not in BESTIMMT}
        if isinstance(r["veraenderbar"], list):
            r["veraenderbar"] = [k for k in r["veraenderbar"] if k not in BESTIMMT]
        # Pufferstufe, Wind-/Pufferregel auch in Profildateien und im Rollen-Editor: dieselbe Meldung (23.12.2026)
        von_aussen_ablehnen(r["werte"] if isinstance(r["werte"], dict) else {})
        von_aussen_ablehnen(r["veraenderbar"] if isinstance(r["veraenderbar"], list) else [])
        if not isinstance(r["profil"], str) or not isinstance(r["werte"], dict) or set(r["werte"]) - set(RECHNUNG):
            raise Strukturfehler("Rechnung: unbekannte Vorgabe")
        _liste(r["veraenderbar"], "rechnung.veraenderbar", RECHNUNG)
        werte = rechenwerte(p)
        for k, v in werte.items():
            vorgabe = RECHNUNG[k]
            if v is not None and isinstance(v, (dict, list)):
                raise Strukturfehler(f"Rechnung: {k} braucht einen Einzelwert")
            if isinstance(v, float) and not math.isfinite(v):
                raise Strukturfehler(f"Rechnung: {k} ist nicht endlich")
            if type(vorgabe) is bool and type(v) is not bool:
                raise Strukturfehler(f"Rechnung: {k} braucht true/false")
        for k in ("von", "bis", "ensemble"):
            if type(werte[k]) is not int:
                raise Strukturfehler(f"Rechnung: {k} braucht eine ganze Zahl")
        for k in ("puffer", "sonne_ab", "kontext", "wind_min", "boden_tief_c"):
            v = werte[k]
            if v is None and k != "kontext":
                continue
            if type(v) not in (int, float):
                raise Strukturfehler(f"Rechnung: {k} braucht eine Zahl")
        from datetime import date
        try:
            date.fromisoformat(werte["tag"])
        except (ValueError, TypeError):
            raise Meldung("msg.common.date_required", "Rechnung: tag = JJJJ-MM-TT", field="simulation.date") from None
        for k in ("antrieb", "antrieb_reihe"):
            if werte[k] is not None and (not isinstance(werte[k], str) or not werte[k]):
                raise Strukturfehler(f"Rechnung: {k} braucht eine Kennung oder null")
        if werte["modus"] not in ("les", "oberflaeche"):
            raise Meldung("msg.teaching_profile.mode_invalid", "Rechnung: modus = les/oberflaeche", allowed=["les", "surface"])
        if werte["puffer"] is not None and not 0.25 <= werte["puffer"] <= 10:
            raise Meldung("msg.common.out_of_range", "Rechnung: Puffer 0,25 bis 10", field="simulation.buffer_factor", min=0.25, max=10)
        from klimacheck_core.fallrezept import pufferart_pruefen   # gleichmäßig: nur LES, N 1–6 in 0,5, winddamp ein
        pufferart_pruefen({**werte, "winddamp": True if werte["pufferart"] == "gleichmaessig" else werte["winddamp"]})
        from klimacheck_core.fallrezept import fft_pruefen     # nur LES; die Vorgabe gilt bei Oberfläche als nicht gesetzt
        fft_pruefen({**werte, "fft_anpassung": werte["fft_anpassung"] if werte["modus"] == "les" else None,
                     "fft_unten": werte["fft_unten"] if werte["modus"] == "les" else None})
        for key, maximum in (("kontext", 300), ("ensemble", 99)):
            if not 0 <= werte[key] <= maximum:
                raise Meldung("msg.common.out_of_range", "Rechnung: Umgebung 0 bis 300, Ensemble 0 bis 99",
                              field=rechenfeld(key), min=0, max=maximum)
        if not 0 <= werte["von"] < werte["bis"] <= 24:
            raise Meldung("msg.teaching_profile.time_window_invalid", "Rechnung: 0 <= von < bis <= 24")
        vorlagen = u["baumvorlagen"]
        if vorlagen is not None:
            if not isinstance(vorlagen, list):
                raise Strukturfehler("baumvorlagen: null oder Liste")
            ids = set()
            from klimacheck_core.szenario import pruefe_massnahme
            from klimacheck_core.standort import lade_katalog
            for t in vorlagen:
                _objekt(t, ("id", "name", "massnahme"), "Baumvorlage")
                if not isinstance(t["id"], str) or not re.fullmatch(r"[a-z0-9_]{1,32}", t["id"]) or t["id"] in ids:
                    raise Meldung("msg.teaching_profile.tree_template_id_invalid", "Baumvorlage: ungültige oder doppelte id")
                ids.add(t["id"])
                if not isinstance(t["name"], str) or not t["name"] or not isinstance(t["massnahme"], dict):
                    raise Meldung("msg.teaching_profile.tree_template_incomplete", "Baumvorlage: Name und massnahme nötig")
                m = t["massnahme"]
                if m.get("typ") not in ("baum", "palm_baum") or set(m) & {"x", "y"}:
                    raise Strukturfehler("Baumvorlage: Baumparameter ohne Position")
                erlaubt = ({"typ", "hoehe", "kronenansatz", "kronenradius", "dichte", "art"} if m["typ"] == "baum" else
                           {"typ", "gattung", "hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form"})
                if set(m) - erlaubt:
                    raise Strukturfehler("Baumvorlage: unbekannte Parameter")
                # PALM-Gattungsauflösung erfolgt wie bisher erst bei Anwendung,
                # damit Konfigurationspflege keine laufende PALM-Installation benötigt.
                if m["typ"] == "baum":
                    pruefe_massnahme(dict(m, x=0, y=0), lade_katalog())
                elif not isinstance(m.get("gattung"), str) or not m["gattung"]:
                    raise Meldung("msg.teaching_profile.palm_tree_template_genus_missing", "PALM-Baumvorlage: Gattung nötig")
                else:
                    for k in ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai"):
                        if k in m and (type(m[k]) not in (int, float) or not math.isfinite(m[k]) or m[k] <= 0):
                            raise Meldung("msg.teaching_profile.palm_tree_template_not_positive", f"PALM-Baumvorlage: {k} muss > 0 sein", field=f"palm_tree.{PALMBAUMFELDER[k]}")
                    if "form" in m and (type(m["form"]) is not int or m["form"] not in range(1, 7)):
                        raise Meldung("msg.teaching_profile.palm_tree_template_shape_invalid", "PALM-Baumvorlage: form = 1 bis 6", min=1, max=6)
    json.dumps(d, allow_nan=False)
    return copy.deepcopy(d)


def datei_pfad(daten: Path | None = None) -> Path:
    """Profildatei: KC_PROFILE, sonst <KC_DATEN>/gemeinsam/unterrichtsprofile.json (wie Server und Installer)."""
    wert = os.environ.get("KC_PROFILE")
    if wert:
        return Path(wert).expanduser()
    if daten is None:
        from klimacheck_core import ablage
        daten = ablage.wurzel()
    return Path(daten) / "gemeinsam/unterrichtsprofile.json"


def befund(datei: Path) -> str | None:
    """Prüfung der Profildatei für den Start: None oder fehlt|mit_aktiv|ungueltig_json|ungueltig."""
    if not datei.is_file():
        return "fehlt"
    try:
        d = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "ungueltig_json"
    if isinstance(d, dict) and "aktiv" in d:
        return "mit_aktiv"
    try:
        pruefe(d)
    except (Strukturfehler, Meldung):
        return "ungueltig"
    return None


def startpruefung(argv=None) -> int:
    """Für web/starten.sh: 0, wenn die Profildatei vorliegt und gültig ist; sonst Meldung DE und EN, 2."""
    from . import sprachmodul
    datei = datei_pfad()
    art = befund(datei)
    if art is None:
        return 0
    for sprache in ("de", "en"):
        print(sprachmodul.text(f"cli.profile_file.{art}", {"datei": str(datei)}, sprache), file=sys.stderr)
    return 2


def titelschluessel(titel: str) -> str:
    """Vergleichsform eines Rollentitels: getrimmt, Leerraum zusammengefasst, ohne Groß-/Kleinschreibung."""
    return " ".join(titel.split()).casefold()


def titel_pruefen(neu: dict, alt: dict | None = None) -> None:
    """Doppelte Titel abweisen (Schritt 2, DECISIONS 14.12.2026).

    Bestandsdateien können noch doppelte Titel enthalten; abgewiesen wird eine Gruppe gleicher Titel, sobald eine neue
    Rolle oder ein geänderter Titel zu ihr gehört. So lässt sich eine Altdatei weiter bearbeiten, ohne dass neue
    Doppelungen entstehen.
    """
    bisher = {k: p["titel"] for k, p in (alt or {}).get("profile", {}).items()}
    gruppen: dict[str, list[str]] = {}
    for k, p in neu["profile"].items():
        gruppen.setdefault(titelschluessel(p["titel"]), []).append(k)
    for kennungen in gruppen.values():
        if len(kennungen) > 1 and any(bisher.get(k) != neu["profile"][k]["titel"] for k in kennungen):
            titel = neu["profile"][kennungen[0]]["titel"].strip()
            raise Meldung("msg.teaching_profile.title_duplicate",
                          f"Der Titel „{titel}“ ist schon vergeben ({', '.join(sorted(kennungen))})",
                          title=titel, profiles=", ".join(sorted(kennungen)))


class Profile:
    def __init__(self, datei: Path):
        self.datei = datei

    def lesen(self):
        """Nur die Profildatei selbst; eine fehlende Datei ist ein Fehler, kein Rückfall auf die Vorlage."""
        with _sperre:
            if not self.datei.is_file():
                raise Meldung("msg.teaching_profile.file_missing", "Die Unterrichtsprofildatei fehlt",
                              nur_protokoll={"diagnostic_detail": str(self.datei)})
            try:
                return pruefe(json.loads(self.datei.read_text(encoding="utf-8")))
            except (Strukturfehler, json.JSONDecodeError) as e:
                raise Meldung("msg.teaching_profile.file_invalid", "Gespeichertes Unterrichtsprofil ist ungültig",
                              nur_protokoll={"diagnostic_detail": str(e)}) from e

    def speichern(self, d, erwartet=None):
        try:
            d = pruefe(d)
        except Strukturfehler as e:
            raise Meldung("msg.teaching_profile.save_request_invalid", "Gesendetes Unterrichtsprofil ist ungültig",
                          nur_protokoll={"diagnostic_detail": str(e)}) from e
        text = json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with _sperre:
            jetzt = None
            if erwartet is not None:
                jetzt = self.lesen()
            elif self.datei.is_file():
                try:
                    jetzt = self.lesen()
                except Meldung:                      # ungültige Altdatei: Ersetzen bleibt möglich
                    jetzt = None
            if erwartet is not None and revision(jetzt) != erwartet:
                raise Konfliktmeldung("msg.teaching_profile.changed_reload", "Profile wurden inzwischen geändert; bitte neu laden")
            titel_pruefen(d, jetzt)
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


class Konfliktmeldung(Meldung, Konflikt):
    """Lokalisierte Meldung bei einer konkurrierenden Änderung."""


def revision(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def hat(p, recht):
    return p is None or recht in p["rechte"]


def baum_erlaubt(p, m, vorlagen):
    parameter = {k: v for k, v in m.items() if k not in ("x", "y", "vorlage", "dom_kronenkreis")}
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
            "sw_dir": "schatten", "direct_sun": "schatten", "sun_hours": "schatten",
            "tsurf": "ofl", "ta2m": "luft", "ta_2m": "luft", "wind": "wind", "bilanz": "bilanz", "tiefe": "tiefe",
            "rad_net": "bilanz", "shf": "bilanz", "qsws": "bilanz", "ghf": "bilanz"}.get(b, "weitere")


def groesse_erlaubt(p, g):
    return auswahl(p, "auswertungen", gruppe(g))


def bibliothek_erlaubt(p):
    """Eigene Materialien und Profile verwenden: mit materialien_bearbeiten oder ohne Materialauswahl im Profil.
    Die Materialauswahl schränkt nur Katalog- und Paketmaterialien ein."""
    return hat(p, 'materialien_bearbeiten') or p['unterricht']['materialien'] is None


def massnahmen_pruefen(p, massnahmen, *, materialauswahl=None):
    """``materialauswahl``: Rollen der Bibliotheksauswahl einer einzelnen Anfrage, vor dem Binden."""
    auswahl_rollen = set(materialauswahl) if isinstance(materialauswahl, dict) else set()
    for m in massnahmen:
        art = m.get("typ") if isinstance(m, dict) else None
        if not isinstance(m, dict) or not auswahl(p, "werkzeuge", art):
            tool = wertelisten.WERKZEUGE.get(art, "") if isinstance(art, str) else ""
            raise Verbotenmeldung("msg.teaching_profile.tool_not_selected",
                                  "Dieses Werkzeug ist im Unterrichtsprofil nicht freigegeben",
                                  tool=tool.removeprefix("tool.") or art)
        boden_allein = art == "belag" and m.get("material") is None and bool({'boden_typ', 'boden_profil'} & m.keys())
        rollen = set(m.get('materialbindungen') or ()) | auswahl_rollen
        eigene_profile = bool(rollen) and hat(p, 'materialien_bearbeiten')
        if rollen and not bibliothek_erlaubt(p):
            raise Verbotenmeldung('msg.teaching_profile.material_not_selected',
                                  'Eigene Profile sind für diese Materialauswahl nicht freigegeben', material='Bibliothek')
        material = m.get("material")
        if isinstance(material, str) and material.startswith("katalog:"):
            from klimacheck_core.standort import lade_katalog
            material = lade_katalog()["materialien"].get(material.split(":", 1)[1], {}).get("name", material)
        eigene_oberflaeche = eigene_profile and 'material' in rollen
        if art in ("belag", "abriss") and not boden_allein and not eigene_oberflaeche and not auswahl(p, "materialien", material):
            name = m.get("material")
            key = wertelisten.MATERIALIEN.get(name, "") if isinstance(name, str) else ""
            raise Verbotenmeldung("msg.teaching_profile.material_not_selected",
                                  "Dieses Material ist im Unterrichtsprofil nicht freigegeben",
                                  material=key.removeprefix("material.").removesuffix(".label") or name)
        if p is not None and m.get("typ") in ("baum", "palm_baum"):
            t = p["unterricht"]["baumvorlagen"]
            if t is not None:
                if not baum_erlaubt(p, m, t):
                    raise Verbotenmeldung("msg.teaching_profile.tree_not_permitted", "Baum oder Parameter sind im Unterrichtsprofil nicht freigegeben")


def _fft_gleich(k, v, fest, modus) -> bool:
    """FFT-Anpassung: None (Vorgabe der Rechenart) und „kleiner“ sind bei LES dasselbe (creu 25.12.2026)."""
    if k != "fft_anpassung" or modus != "les":
        return False
    return {v, fest} <= {None, "kleiner"}


def einstellungen(p, geliefert, *, rans_erlaubt=False):
    from klimacheck_core.fallrezept import von_aussen_ablehnen
    von_aussen_ablehnen(geliefert)        # Pufferstufe, Wind-/Pufferregel: dieselbe Meldung wie ohne Profil
    if p is None:
        rechenart_pruefen(None, geliefert.get("modus"), palm_recht=rans_erlaubt)
        return geliefert
    werte = rechenwerte(p)
    frei = p["rechnung"]["veraenderbar"]
    gleich = geliefert.get("pufferart", werte.get("pufferart")) == "gleichmaessig"
    for k, v in geliefert.items():
        if k == "winddamp" and gleich:      # beim gleichmäßigen Puffer immer ein (creu 25.12.2026)
            if v is not True:
                raise Meldung("msg.case_recipe.uniform_buffer_requires_winddamp",
                              "Gleichmäßiger Puffer: winddamp ist immer eingeschaltet", field="simulation.winddamp")
            continue
        if k not in werte:
            raise Verbotenmeldung("msg.teaching_profile.setting_unknown", f"Unbekannte Recheneinstellung {k}", setting=k)
        if k == "puffer" and geliefert.get("modus", werte["modus"]) == "oberflaeche":
            continue                        # Oberfläche: schmaler Rand, kein Faktor (speicher.fall_vorbereiten, 4a-B)
        if frei is not None and k not in frei and _fft_gleich(k, v, werte[k], geliefert.get("modus", werte["modus"])):
            werte[k] = v
            continue
        if frei is not None and k not in frei and v != werte[k]:
            raise Verbotenmeldung("msg.teaching_profile.setting_fixed", f"Recheneinstellung {k} ist durch das Unterrichtsprofil festgelegt", field=rechenfeld(k))
        werte[k] = v
    if werte.get("pufferart") == "gleichmaessig":
        werte["winddamp"] = True          # gleichmäßiger Puffer: winddamp immer ein (creu 25.12.2026)
    if werte.get("modus") != "les":       # FFT-Anpassung nur bei LES: die Profilvorgabe entfällt, eine andere
        vorgabe = rechenwerte(p)          # gelieferte Angabe lehnt fallrezept.fft_pruefen ab
        for k in ("fft_anpassung", "fft_unten"):
            if werte.get(k) == vorgabe.get(k):
                werte[k] = None
    rechenart_pruefen(p, werte.get("modus"), palm_recht=rans_erlaubt)   # Stufe und Expertenrecht (Teil 4a-C)
    wetter = werte.get("antrieb_reihe") or werte.get("antrieb")
    if p["darstellung"].get("ablauf") == "entdecken" and (werte["modus"] != "oberflaeche" or werte["ensemble"]):
        raise Verbotenmeldung("msg.case_recipe.explore_surface_mode_only", "Entdecken verwendet ausschließlich die Oberflächenrechnung")
    if not auswahl(p, "wetter", wetter):
        raise Verbotenmeldung("msg.teaching_profile.weather_not_selected", "Diese Wetterlage ist im Unterrichtsprofil nicht freigegeben")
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
        from klimacheck_core.fallrezept import rezept_json_lesen

        datei = job / f"{fall}_rezept.json"
        if not datei.exists():
            raise Verbotenmeldung("msg.project.run_assignment_unknown", "Simulation ohne lesbare Projektzuordnung", case_id=fall)
        sid = rezept_json_lesen(datei)["projekt"]["kennung"]
    if not auswahl(p, "projekte", sid):
        raise Verbotenmeldung("msg.teaching_profile.run_project_not_selected", "Simulation gehört nicht zu einem freigegebenen Projekt")


def altschnappschuss(e: dict) -> dict:
    """Einstellungen eines vorbereiteten Falls (*_webprofil.json) für die Startprüfung (DECISIONS W3, Nachtrag B1,
    creu 23.12.2026). Schnappschüsse vor dem 23.12.2026 tragen die entfallene Pufferstufe; gebaut wird aus dem
    vorhandenen Rezept (Stufe, wenn puffer None). stufe ist dort kein Eingabewert, und puffer None gehört zur Stufe,
    nicht zu einem Faktor: beide zählen nicht gegen die festen Werte des Profils. Wind-/Pufferregel ebenso."""
    from klimacheck_core.fallrezept import GESPERRT
    alt = "stufe" in e
    return {k: v for k, v in e.items() if k not in GESPERRT and not (alt and k == "puffer" and v is None)}


def start_pruefen(sp, p, fall, *, rans_erlaubt=False):
    fall_pruefen(sp, p, fall)
    if p is None:                                       # Admin
        return
    job = sp.k.jobs / sp._fall(fall)
    meta = job / f"{fall}_webprofil.json"
    if not meta.exists():
        raise Verbotenmeldung("msg.teaching_profile.legacy_case_start_restricted", "Vorbereiteter Altfall: Start nur durch Admin")
    m = json.loads(meta.read_text(encoding="utf-8"))
    if m.get("wetter_bearbeitet") and not hat(p,"wetter_bearbeiten"):
        raise rechtmeldung("wetter_bearbeiten", "Eigene Wetterwerte sind nicht freigegeben")
    einstellungen(p, altschnappschuss(m["einstellungen"]), rans_erlaubt=rans_erlaubt)
    sz = job / f"{fall}_szenario.json"
    if sz.exists():
        massnahmen_pruefen(p, json.loads(sz.read_text(encoding="utf-8"))["massnahmen"])


# Recht je schreibendem Server-Weg. Ein neuer schreibender Weg braucht hier einen Eintrag oder eine benannte
# Ausnahme in web/tests/test_rechtetabelle.py (lesende Auswertungen, Anmeldung, Admin, Kursleitung).
WEGRECHTE = {
    ("POST", "/api/materialien"): "materialien_bearbeiten",
    ("POST", "/api/materialien/vorschau"): "materialien_bearbeiten",
    ("POST", "/api/szenario"): "szenarien_bearbeiten", ("POST", "/api/massnahme"): "szenarien_bearbeiten",
    ("POST", "/api/rueckgaengig"): "szenarien_bearbeiten", ("POST", "/api/szenario/beschreibung"): "szenarien_bearbeiten",
    ("POST", "/api/szenario/kartierung_bestaetigen"): "szenarien_bearbeiten",
    ("POST", "/api/szenario/quellzuweisung_aufheben"): "szenarien_bearbeiten",
    ("DELETE", "/api/szenario"): "szenarien_loeschen", ("POST", "/api/szenario/import"): "importieren",
    ("POST", "/api/szenario/archiv"): "szenarien_bearbeiten", ("POST", "/api/fall/archiv"): "rechnen",
    ("POST", "/api/szenario/freigabe"): "szenarien_bearbeiten",   # Freigabe für das Projekt (Schritt 4)
    ("POST", "/api/projekt"): "projekte_verwalten", ("POST", "/api/arbeitsraum"): "szenarien_bearbeiten",
    ("POST", "/api/projekt/leer"): "szenarien_bearbeiten",
    ("POST", "/api/projekt/opendata"): "projekte_verwalten",
    ("POST", "/api/antrieb"): "wetter_bearbeiten",
    ("POST", "/api/messreihe/zuordnen"): "wetter_bearbeiten",   # Zuordnung eigener Messreihen (22.12.2026)
    ("POST", "/api/messreihe/hochladen"): "wetter_bearbeiten",  # eigene CSV, Projektleitung (Block C, 24.12.2026)
    ("POST", "/api/plan"): "plaene_hochladen", ("POST", "/api/fall"): "rechnen",
    ("POST", "/api/berechnen"): "rechnen", ("POST", "/api/lauf"): "rechnen",
    ("POST", "/api/lauf/abbrechen"): "rechnen",
    ("POST", "/api/lauf/anhalten"): "rechnen",
    ("POST", "/api/lauf/sichern"): "rechnen", ("POST", "/api/lauf/weiterrechnen"): "rechnen",
    ("POST", "/api/lauf/notiz"): "rechnen",  # zusätzlich Laufzugriff: server.szenario_anfrage_pruefen
    ("POST", "/api/fall/ausfuehren"): "rechnen",
    ("POST", "/api/fall/formular"): "rechnen",
    ("DELETE", "/api/fall"): "laeufe_loeschen", ("POST", "/api/batch"): "batch",
    ("POST", "/api/batch/start"): "batch", ("DELETE", "/api/batch"): "batch",
    ("POST", "/api/export"): "exportieren", ("POST", "/api/lieferung/roh"): "exportieren",
    ("GET", "/api/projekt/modellpaket"): "exportieren",
    ("GET", "/api/projekt/kopie"): "exportieren",
    ("POST", "/api/projekt/import"): "importieren",
    ("POST", "/api/modell/export"): "exportieren",
    ("POST", "/api/lauf/log/oeffnen"): "diagnose"}


def pruefe_anfrage(sp, bt, p, methode, pfad, q, d, *, rans_erlaubt=False):
    """Vor Nebenwirkungen prüfen; schreibende API-Wege ohne Eintrag in WEGRECHTE sind gesperrt."""
    if pfad in ("/api/unterricht", "/api/unterricht/beobachtungen", "/api/unterricht/hoehen"):
        return  # Die Endpunkte begrenzen Schreibzugriff auf ausdrücklich zugewiesene Kurse.
    lesen_post = {"/api/antrieb/vorschau", "/api/fall/fft_vorschau", "/api/ergebnis/reihe", "/api/ergebnis/bilanz",
                  "/api/ergebnis/tiefe", "/api/lauf/vergleichsbericht"}
    if methode == "POST" and pfad == "/api/lauf/vergleichsbericht" and not (hat(p, "rechnen") or hat(p, "exportieren")):
        raise rechtmeldung("exportieren", f"Nicht freigegeben: {RECHTE['exportieren']}")
    recht = WEGRECHTE.get((methode, pfad))
    if recht and not hat(p, recht):
        raise rechtmeldung(recht, f"Nicht freigegeben: {RECHTE[recht]}")
    if methode not in ("GET", "HEAD", "OPTIONS") and recht is None and pfad not in lesen_post:
        raise Verbotenmeldung("msg.teaching_profile.action_not_permitted", "Diese Aktion ist im Unterrichtsprofil nicht freigegeben")
    if (pfad in ("/werkzeuge", "/api/werkzeuge", "/api/befehle", "/api/protokoll", "/api/fall/profile")
            or pfad.startswith("/api/lauf/log")) and not hat(p, "diagnose"):
        raise rechtmeldung("diagnose", "Diagnose ist nicht freigegeben")
    if (pfad == "/api/szenario/export" or pfad.startswith("/api/lieferung")) and not hat(p, "exportieren"):
        raise rechtmeldung("exportieren", "Export ist nicht freigegeben")
    if pfad.startswith("/api/batch") and not hat(p, "batch"):
        raise rechtmeldung("batch", "Batches sind nicht freigegeben")
    a = {**q, **d}
    sid = a.get("standort")
    if sid is not None and not auswahl(p, "projekte", sid):
        raise Verbotenmeldung("msg.teaching_profile.project_not_selected", "Projekt ist nicht freigegeben")
    for k in ("fall", "vergleich"):
        if a.get(k):
            fall_pruefen(sp, p, a[k])
    g = a.get("groesse")
    if g and not groesse_erlaubt(p, g):
        raise Verbotenmeldung("msg.teaching_profile.evaluation_not_selected", "Auswertung ist nicht freigegeben",
                              selection={"kind": "quantity", "code": g})
    auswertung = {"/api/ergebnis/bilanz": "bilanz", "/api/ergebnis/tiefe": "tiefe"}.get(pfad)
    if auswertung and not auswahl(p, "auswertungen", auswertung):
        code = wertelisten.AUSWERTUNGEN[auswertung].removeprefix("evaluation.")
        raise Verbotenmeldung("msg.teaching_profile.evaluation_not_selected", "Auswertung ist nicht freigegeben",
                              selection={"kind": "evaluation", "code": code})
    if pfad == "/api/messreihe/hochladen" and p["unterricht"].get("wetter") is not None:
        # beschränkte Wetterauswahl: die neue Reihe wäre danach unsichtbar (Block C, creu 24.12.2026)
        raise Verbotenmeldung("msg.teaching_profile.weather_list_restricted",
                              "Das Unterrichtsprofil beschränkt die Wetterauswahl; eine neue Reihe wäre nicht sichtbar")
    if pfad in ("/api/messreihe/tag", "/api/messreihe/kalender") and not auswahl(p, "wetter", a.get("id")):
        raise Verbotenmeldung("msg.teaching_profile.weather_not_selected", "Wetterlage ist nicht freigegeben")
    if (pfad == "/api/batch/start" or (pfad == "/api/batch" and methode in ("GET", "DELETE"))) and a.get("name"):
        b = bt._lesen(a["name"])
        if not auswahl(p, "projekte", b["standort"]):
            raise Verbotenmeldung("msg.teaching_profile.batch_project_not_selected", "Batch gehört nicht zu einem freigegebenen Projekt")
    if methode != "POST":
        return
    if pfad == "/api/massnahme":
        massnahmen_pruefen(p, [d.get("massnahme")], materialauswahl=d.get("materialauswahl"))
    if pfad == "/api/szenario/import":
        massnahmen_pruefen(p, d.get("inhalt", {}).get("massnahmen", []))
    if pfad == "/api/antrieb/vorschau" and not hat(p, "wetter_bearbeiten"):
        if not any(d.get("werte") == a["werte"] for a in sp.antriebe() if auswahl(p, "wetter", a["name"])):
            raise Verbotenmeldung("msg.teaching_profile.weather_preview_selected_only", "Nur die freigegebene Wetterlage darf angezeigt werden")
    if pfad == "/api/szenario":
        szenario_pruefen(sp, p, sid, d.get("kopie_von", "ist"))
    if pfad in ("/api/fall", "/api/berechnen"):
        einstellungen(p, {k: v for k, v in d.items() if k not in ("standort", "szenario", "zweck", "tags")})
        szenario_pruefen(sp, p, sid, d.get("szenario"))
    if pfad in ("/api/lauf", "/api/fall/ausfuehren"):
        start_pruefen(sp, p, d["fall"], rans_erlaubt=rans_erlaubt)
    if pfad == "/api/batch":
        if not hat(p, "rechnen"):
            raise rechtmeldung("rechnen", "Simulationen vorbereiten ist nicht freigegeben")
        for e in d.get("eintraege", []):
            einstellungen(p, e.get("einstellungen", {}))
            szenario_pruefen(sp, p, sid, e.get("szenario", "ist"))
    if pfad == "/api/batch/start":
        if not hat(p, "rechnen"):
            raise rechtmeldung("rechnen", "Simulationen starten ist nicht freigegeben")
        if a.get("name"):          # ohne Namen weist das Datenmodell des Endpunkts ab (422)
            for e in b["eintraege"]:
                start_pruefen(sp, p, e["fall"], rans_erlaubt=rans_erlaubt)


def snapshot(sp, fall, werte, standort):
    """Zusätzliche Web-Metadaten nur für neu über die API gebaute Fälle."""
    p = sp.k.jobs / sp._fall(fall) / f"{fall}_webprofil.json"
    p.write_text(json.dumps({"standort_id": standort, "einstellungen": werte}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
