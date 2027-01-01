"""KlimaCheck Web: Standort laden, Szenarien bearbeiten, PALM-Fall bauen/starten, Ergebnisse zeigen.

Aufbau nach legacy/klimacheck-v0.8/app/server.py (FastAPI, ein Prozess,
statisches HTML), aber mit Standortpaket, Szenarioverwaltung und PALM als
Rechenkern. Lokal starten:

  KC_PAKETE=... KC_SZENARIEN=... KC_JOBS=~/dev/_palm_runs/JOBS \\
  uvicorn klimacheck_web.server:app --app-dir web --port 8008
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Annotated, Any, Literal
import os
import sys
import contextlib
import threading
import json
import uuid

import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import BaseModel, StrictBool, StrictInt
from starlette.concurrency import run_in_threadpool

from . import anmeldestatistik, loeschlauf, zugriffsprotokoll
from . import benutzer, besuche, ergebnisse, lernpfade, lieferung, neuigkeiten, plan, profile, schnitte, sprachmodul, werkzeuge, wertelisten, zugang
from . import zugaenge as za
from . import beobachtungen, opendata, unterricht, vektorvorlagen
from . import materialeditor
from .batch import Batches
from . import warteschlange as ws
from .speicher import LEERPROJEKT_MAX_M, LEERPROJEKT_MIN_M, Speicher
from klimacheck_core.meldungen import Laufzeitfehler, Meldung
from klimacheck_core.ressourcen import SPEICHERHINWEIS
from klimacheck_core.standort import PALM_BODENTYPEN, lage_synthetisch

from .version import VERSION  # eine Versionsnummer für das ganze Repository
from . import programmstand
# Härtung 13.12.2026: keine API-Dokumentation (/docs, /redoc, /openapi.json), auch nicht für Angemeldete.
app = FastAPI(title=f"KlimaCheck Web {VERSION}", docs_url=None, redoc_url=None, openapi_url=None)
sp = Speicher()
# Zugriffsprotokoll als Sicherheitsspur, 14 Tage, nicht im Journal (nur mit KC_ZUGRIFFSPROTOKOLL, web/starten.sh).
zugriffsprotokoll.aus_umgebung()
# Sammeleinträge zu Anmeldeversuchen je Minute in KC_PROTOKOLL, ohne Adresse und Login.
anmeldungen = anmeldestatistik.Sammler(lambda aktion, **d: sp.protokolliere(aktion, **d))
if sp.k.rolle == "rechner":
    raise RuntimeError("KC_ROLLE=rechner verwendet klimacheck_web.rechenknoten")
bt = Batches(sp, sp.k.batches)
open_importe = opendata.Importe()


_PROGRAMMSTAND = programmstand.stand()           # Stand dieses Serverprozesses beim Start (Phase A Punkt 3)


@app.on_event("startup")
def abarbeiter_starten():
    """Warteschlange abarbeiten (klimacheck_web.warteschlange, docs/laufverwaltung.md); nur im Betrieb
    (web/starten.sh setzt KC_ABARBEITER=1), nie in Tests. Läuft schon ein Abarbeiter für diesen Datenordner,
    bleibt es bei diesem."""
    if sp.k.rolle == "gesamt" and os.environ.get("KC_ABARBEITER") == "1":
        from .warteschlange import im_hintergrund
        im_hintergrund(sp.k)
@app.on_event("shutdown")
def anmeldungen_schreiben():
    anmeldungen.leeren()


_loeschplan = None


@app.on_event("startup")
def loeschlauf_starten():
    """Speicherfristen automatisch durchsetzen, beim Start und danach täglich (loeschlauf.py); nur im Betrieb
    (web/starten.sh setzt KC_LOESCHLAUF=1), nie in Tests."""
    global _loeschplan
    if not loeschlauf.im_betrieb() or _loeschplan is not None:
        return
    _loeschplan = loeschlauf.Zeitplan(lambda: loeschlauf.ausfuehren(
        protokoll=sp.k.protokoll, besuche_speicher=kontakte, besuche_datei=history_datei(),
        zugriffsprotokoll=os.environ.get("KC_ZUGRIFFSPROTOKOLL") or None, schreiben=sp.protokolliere,
        sicherungsorte=sicherungsorte()))
    _loeschplan.starten()


def sicherungsorte() -> list:
    """Sicherungsorte der Dateien mit personenbezogenen Daten (sicherungen.py): neben Zugangsdatei (mit Besuchsverlauf),
    Profildatei, Aktions- und Zugriffsprotokoll und Umgebungsdatei (web/starten.sh setzt KC_UMGEBUNG)."""
    from . import sicherungen
    return sicherungen.orte([benutzer_speicher().datei, profile.datei_pfad(sp.k.daten), sp.k.protokoll,
                             os.environ.get("KC_ZUGRIFFSPROTOKOLL") or None, os.environ.get("KC_UMGEBUNG") or None])


@app.on_event("shutdown")
def loeschlauf_anhalten():
    if _loeschplan is not None:
        _loeschplan.anhalten()


@app.on_event("startup")
def installationsstand_melden():
    """Fehlende KlimaCheck-Patches an PALM-meteo beim Start melden (installationsstand.py); nur mit Rechnung."""
    if sp.k.rolle == "web":
        return
    from .installationsstand import fehlende_patches
    for name in fehlende_patches(sp.k.pmeteo_venv):
        print(sprachmodul.meldungstext("msg.install.pmeteo_patch_missing", {"patch": name},
                                       sprachmodul.kommandozeilensprache()), file=sys.stderr)
        sp.protokolliere("fehler", code="msg.install.pmeteo_patch_missing", params={"patch": name})


kontakte = besuche.Besuche(lambda *args, **kwargs: sp.protokolliere(*args, **kwargs))
STATIC = Path(__file__).parent / "static"


def _gepruefte_sprache(sprache: str = sprachmodul.RUECKFALL) -> str:
    if sprache not in sprachmodul.sprachen():
        raise HTTPException(422, "Unbekannte Sprache")
    return sprache


Oberflaechensprache = Annotated[str, Depends(_gepruefte_sprache)]


def _browsersprache(kopf: str | None) -> str:
    """Beste angebotene Sprache aus Accept-Language (Gewichte q), sonst Deutsch."""
    verfuegbar = {c.lower(): c for c in sprachmodul.sprachen()}
    wahl = []
    for i, teil in enumerate((kopf or "").split(",")):
        tag, _, rest = teil.strip().partition(";")
        q = 1.0
        for p in rest.split(";"):
            name, _, wert = p.strip().partition("=")
            if name == "q":
                try:
                    q = float(wert)
                except ValueError:
                    q = 0.0
        tag = tag.strip().lower()
        code = verfuegbar.get(tag) or verfuegbar.get(tag.split("-")[0])
        if code and q > 0:
            wahl.append((-q, i, code))
    return min(wahl)[2] if wahl else sprachmodul.RUECKFALL


# Nacharbeit 13.12.2026 (Muster kc_nutzer → kc_zugang2): Das alte Sprachcookie entstand früher auch ohne Umstellen.
# Es wirkt nicht mehr und wird bei der nächsten Anfrage gelöscht (alte_cookies_loeschen); gesetzt wird nur das neue,
# und zwar ausschließlich im Browser beim aktiven Umstellen (static/sprache.js).
SPRACH_COOKIE = "kc_sprache2"
ALTER_SPRACH_COOKIE = "kc_sprache"


def _sprache_aus_cookie(request: Request) -> str:
    """Sprache der Anfrage: aktiv gewählte (Cookie kc_sprache2, nur nach Umstellen gesetzt), sonst Browsersprache."""
    code = request.cookies.get(SPRACH_COOKIE)
    if code in sprachmodul.sprachen():
        return code
    return _browsersprache(request.headers.get("accept-language"))


def profil_speicher():
    import os
    return profile.Profile(profile.datei_pfad(sp.k.daten))


def benutzer_speicher():
    return benutzer.Benutzer(benutzer.datei_pfad())


def history_datei():
    return benutzer_speicher().datei.with_name("benutzer_history.json")


def neuigkeiten_speicher():
    return neuigkeiten.Neuigkeiten(sp.k.daten / "gemeinsam/neuigkeiten.json")


def nutzerprofil(request):
    """Middleware und Profilantwort verwenden denselben Stand des Zugangsmodells je Anfrage."""
    if not hasattr(request.state, "nutzerprofil"):
        d = benutzer_speicher().lesen()
        request.state.ordnung = d
        request.state.nutzerprofil = zuordnung_v2(request, d)
    return request.state.nutzerprofil


ALTER_LAN_COOKIE = "kc_zugang"   # LAN-Schlüssel bis Schritt A (13.12.2026); nur noch beim Abmelden löschen
ALTER_NUTZER_COOKIE = "kc_nutzer"   # Tokenzugang Modell 1 bis Schritt C (13.12.2026); nur noch beim Abmelden löschen
ANSICHT = "kc_ansicht"   # Admin: „Ansicht als Zugang X“ (Login im Cookie, gilt nur mit gültiger Adminsitzung)


def zuordnung_v2(request, d):
    """Sicht nach dem aktuellen Zugangsmodell aus zugaenge.zuordnung, auch für die Admin-Ansicht als Zugang."""
    import time
    if getattr(request.state, "ansicht_als", None):
        z = d["zugaenge"].get(request.state.ansicht_als)
        if z is None:
            raise za.KeinZugang("msg.access.view_access_gone", "Zugang der Ansicht gibt es nicht mehr")
    else:
        z = za.aufloesen(d, request.cookies.get(za.COOKIE), profile.sitzungsschluessel(), int(time.time()))
    konfig = profil_speicher().lesen()
    if z["nutzervorlage"] not in konfig["profile"]:
        raise za.KeinZugang("msg.access.no_teaching_profile", "Dem Zugang ist kein vorhandenes Unterrichtsprofil zugeordnet")
    zu = za.zuordnung(d, z, konfig["profile"][z["nutzervorlage"]], [e["id"] for e in sp.standorte()], sp.szenarien)
    zu["ansicht_als"] = bool(getattr(request.state, "ansicht_als", None))
    if zu["ansicht_als"]:
        for grenze in zu["szenarien"].values():
            grenze["bearbeitbar"] = []
    # Varianten gehören nicht zur Revision (creu 26.12.2026, Korrektur A zu 4b-2): Profil, Zugang, Rollen und Projekte
    # laden die Seite neu (profile.js); neue, freigegebene oder zurückgenommene Varianten meldet der Variantenstand,
    # die Seite frischt dann nur ihre Auswahlfelder auf (index.html variantenAuffrischen)
    zu["revision"] = profile.revision({"profile": konfig, "zugang": {k: v for k, v in z.items() if k != "passwort"},
                                       "rollen": zu["rollen"], "projekte": zu["projekte"]})
    eigentum = d.get("szenarioeigentum", {})
    zu["variantenstand"] = profile.revision({sid: {"grenzen": g, "zustand": {
        n: [e.get("freigegeben", False), e.get("archiviert", False)]
        for n in g["sichtbar"] if (e := eigentum.get(sid + "/" + n))}} for sid, g in zu["szenarien"].items()})
    return zu


# Wege mit Binärkörper (Upload); die Angaben für die Anfrageprüfung (standort) stehen in der Abfrage
BINAERKOERPER = {"/api/plan", "/api/messreihe/hochladen", "/api/projekt/import"}
LESEN_POST = {"/api/antrieb/vorschau", "/api/fall/fft_vorschau", "/api/ergebnis/reihe", "/api/ergebnis/bilanz", "/api/ergebnis/tiefe",
              "/api/modell/export", "/api/export", "/api/lieferung/roh"}
GAST_AUSWERTUNGEN = threading.BoundedSemaphore(4)
GAST_MAX_AUSWERTUNGSORTE = 16


# Schritt 4 (creu 26.12.2026): Mitglieder legen eigene Varianten an und rechnen sie. Welche Variante und welcher
# Lauf, prüfen v2_anfrage_pruefen (Rechnen: zugaenge.szenario_rechenbar), szenario_anfrage_pruefen (Sichtbarkeit,
# Laufeigentum) und benutzer (Archiv, Freigabe); das Recht prüft profile.WEGRECHTE.
MITGLIED_SZENARIOWEGE = {("POST", "/api/szenario"), ("POST", "/api/szenario/archiv"), ("POST", "/api/szenario/freigabe")}
MITGLIED_RECHENWEGE = {("POST", "/api/fall/formular"), ("POST", "/api/fall"), ("POST", "/api/berechnen"),
                       ("POST", "/api/fall/ausfuehren"), ("POST", "/api/lauf"), ("POST", "/api/lauf/weiterrechnen")}
MITGLIED_LAUFWEGE = {("POST", "/api/lauf/abbrechen"), ("POST", "/api/fall/archiv"), ("DELETE", "/api/fall")}


def _mitglied_rechnen_pruefen(z, a, ordnung):
    """Rechnen im Projekt als Mitglied: eigene Varianten und das Ist, in jeder Stufe (creu 26.12.2026)."""
    sid = a.get("standort")
    if a.get("fall"):
        sid, sz = fall_zuordnung(a["fall"])
    else:
        sz = a.get("szenario", "ist")
    d = ordnung if ordnung is not None else profile.ORDNUNG.get()
    zz = za.nach_id(d, z["zugangs_id"]) if d else None
    if zz is None or not za.szenario_rechenbar(d, zz, sid, sz):
        raise profile.Verbotenmeldung("msg.access.member_not_own_scenario", "Rechnen nur für eigene Varianten")


def v2_anfrage_pruefen(z, methode, pfad, q, d, ordnung=None):
    """Zusätzliche Regeln des Zugangsmodells: Gäste, geteilte Projekte und Admin-Ansicht nur lesend; Mitglieder
    legen eigene Varianten an und rechnen sie (Schritt 4), alles Übrige im Projekt nur die Projektleitung."""
    if z.get("gast") and pfad == "/api/ergebnis/reihe" and isinstance(d.get("orte"), list):
        if len(d["orte"]) > GAST_MAX_AUSWERTUNGSORTE:
            raise profile.Verbotenmeldung("msg.access.guest_series_limit",
                                           "Zu viele Auswertungsorte für einen Gastzugang",
                                           max_locations=GAST_MAX_AUSWERTUNGSORTE)
    if methode in ("GET", "HEAD", "OPTIONS") or pfad in LESEN_POST or pfad == "/api/abmelden":
        return
    if z.get("gast"):
        raise profile.Verbotenmeldung("msg.access.guest_read_only", "Gastzugang: nur lesen")
    if z.get("ansicht_als"):
        raise profile.Verbotenmeldung("msg.access.admin_view_read_only", "Admin-Ansicht als Zugang: nur lesend")
    if pfad == "/api/lauf/vergleichsbericht":
        return  # Sichtbarkeit beider Läufe prüft szenario_anfrage_pruefen.
    if pfad in ("/api/unterricht", "/api/unterricht/beobachtungen", "/api/unterricht/hoehen"):
        return  # Kursleitung bzw. Projektleitung wird für die konkrete Profil- bzw. Projektkennung geprüft.
    if pfad == "/api/arbeitsraum":
        return                                                   # Vorlage prüft der Endpunkt
    a = {**q, **d}
    if pfad == "/api/lauf/log/oeffnen":
        raise profile.Verbotenmeldung("msg.access.logs_download_only", "Protokolle bitte herunterladen")
    sid = a.get("standort")
    if sid is None and a.get("fall"):
        try:
            sid = fall_zuordnung(a["fall"])[0]
        except (ValueError, OSError, KeyError, TypeError):
            sid = None
    r = z["rollen"].get(sid) if sid is not None else None
    if pfad == "/api/plan" and r != "leitung":
        raise profile.Verbotenmeldung("msg.access.owner_only", "Standortpläne pflegt die Projektleitung", resource="site_plans")
    if r == "mitglied" and methode == "POST" and pfad in (
        "/api/materialien", "/api/materialien/vorschau",
        "/api/massnahme", "/api/rueckgaengig", "/api/szenario/beschreibung", "/api/szenario/kartierung_bestaetigen",
        "/api/szenario/quellzuweisung_aufheben",
    ):
        return  # Die nachfolgende Szenarioprüfung prüft den Schreibzugriff auf das angeforderte Szenario.
    if r == "mitglied" and (methode, pfad) in MITGLIED_SZENARIOWEGE | MITGLIED_LAUFWEGE:
        return  # Sichtbarkeit und Laufeigentum: szenario_anfrage_pruefen; Archiv und Freigabe: benutzer
    if r == "mitglied" and (methode, pfad) in MITGLIED_RECHENWEGE:
        _mitglied_rechnen_pruefen(z, a, ordnung)
        return
    if r == "mitglied":
        raise profile.Verbotenmeldung("msg.access.member_lead_only", "Das darf in diesem Projekt nur die Projektleitung")
    if sid is not None and r != "leitung":
        raise profile.Verbotenmeldung("msg.access.template_read_only", "Geteiltes Projekt ist schreibgeschützt. Zuerst als eigenes Projekt kopieren (Meine Arbeit).")


def nutzerakteur(z):
    return {"id": z["zugangs_id"], "kennung": z["kennung"], "admin": False,
            "konto": z.get("konto", False), "alias": z.get("alias")}


def projekt_anfrage_pruefen(projekte, methode, pfad, q, d):
    """Zusätzliche Tokengrenze; fachliche Profilregeln bleiben unverändert."""
    a = {**q, **d}
    if (a.get("standort") is not None and a["standort"] not in projekte) or (methode == "POST" and pfad == "/api/projekt"):
        raise profile.Verbotenmeldung("msg.access.project_not_assigned", "Dieser Zugang ist auf seine zugewiesenen Projekte begrenzt")
    grenze = {"unterricht": {"projekte": projekte}}
    for k in ("fall", "vergleich"):
        if a.get(k):
            profile.fall_pruefen(sp, grenze, a[k])
    if pfad.startswith("/api/batch") and a.get("name") and not (pfad == "/api/batch" and methode == "POST"):
        if bt._lesen(a["name"])["standort"] not in projekte:
            raise profile.Verbotenmeldung("msg.access.batch_not_assigned", "Batch gehört nicht zum zugewiesenen Projekt")


def fall_zuordnung(fall):
    from klimacheck_core.fallrezept import rezept_json_lesen

    job = sp.k.jobs / sp._fall(fall)
    for suffix in ("fall", "rezept", "webprofil"):
        datei = job / f"{fall}_{suffix}.json"
        if datei.exists():
            if suffix == "rezept":
                f = rezept_json_lesen(datei)
                return f["projekt"]["kennung"], f["projekt"]["szenario"]
            f = json.loads(datei.read_text(encoding="utf-8"))
            return f.get("standort_id"), f.get("szenario_name", f.get("szenario"))
    raise Meldung("msg.project.run_assignment_unknown", "Fall ohne lesbare Projekt-/Szenariozuordnung", case_id=fall)


def lauf_erlaubt(fall, schreiben=False, akteur=None, ordnung=None, grenzen=None):
    a = profile.AKTEUR.get() if akteur is None else akteur
    if a is None or a["admin"]:
        return True
    d = profile.ORDNUNG.get() if ordnung is None else ordnung
    z = za.nach_id(d, a["id"]) if benutzer.aktuelles_modell(d) else None   # ohne lesbare Zugangsdatei: nichts
    if z is None:
        return False
    try:
        sid, szenario = fall_zuordnung(fall)
    except (ValueError, OSError, KeyError, TypeError):
        sid = szenario = None
    if schreiben:
        return za.lauf_schreibbar(d, z, fall, sid)
    return za.lauf_sichtbar(d, z, fall, sid, szenario, (sp.k.jobs / sp._fall(fall) / "FERTIG").exists())


def szenario_anfrage_pruefen(grenzen, methode, pfad, q, d, akteur=None, ordnung=None):
    a = {**q, **d}
    lesen_post = {"/api/antrieb/vorschau", "/api/fall/fft_vorschau", "/api/ergebnis/reihe", "/api/ergebnis/bilanz", "/api/ergebnis/tiefe",
                  "/api/export", "/api/modell/export", "/api/lieferung/roh", "/api/lauf/log/oeffnen",
                  "/api/lauf/vergleichsbericht"}
    schreiben = methode not in ("GET", "HEAD", "OPTIONS") and pfad not in lesen_post
    quelle_lesen = pfad in ("/api/fall", "/api/berechnen", "/api/fall/formular")
    def pruefen(sid, sz, edit=False):
        if not profile.szenario_erlaubt(sid, sz, edit, grenzen):
            if edit:
                raise profile.Verbotenmeldung("msg.access.scenario_read_only",
                                              "Szenario ist für diesen Zugang schreibgeschützt; zuerst eine Kopie anlegen")
            raise profile.Verbotenmeldung("msg.access.scenario_not_visible", "Szenario ist für diesen Zugang nicht sichtbar")
    if a.get("standort") is not None:
        if methode == "POST" and pfad == "/api/szenario":
            pruefen(a["standort"], a.get("kopie_von", "ist"))
        elif a.get("szenario") is not None or pfad == "/api/zustand":
            nur_sicht = quelle_lesen or pfad in ("/api/szenario/archiv", "/api/szenario/freigabe")
            pruefen(a["standort"], a.get("szenario", "ist"), schreiben and not nur_sicht)
        if pfad.startswith("/api/szenario/version") or (pfad == "/api/szenario" and a.get("version")):
            sz = a.get("szenario", a.get("kopie_von", "ist"))
            e = (ordnung or {}).get("szenarioeigentum", {}).get(a["standort"]+"/"+sz)
            zz = za.nach_id(ordnung, (akteur or {}).get("id")) if ordnung and akteur else None
            leitung = zz is not None and za.rolle(ordnung, zz, a["standort"]) == "leitung"   # Leitung ist Chef
            if not leitung and (not e or e["ersteller_id"] != (akteur or {}).get("id")):
                raise profile.Verbotenmeldung("msg.access.scenario_versions_creator_only", "Frühere Szenarioversionen sind nur für den Ersteller und Admins zugänglich")
        if methode == "POST" and pfad == "/api/batch":
            for e in a.get("eintraege", []):
                pruefen(a["standort"], e.get("szenario", "ist"))
    for k in ("fall", "vergleich"):
        if a.get(k):
            if not lauf_erlaubt(a[k], schreiben and k == "fall" and not quelle_lesen and pfad != "/api/fall/archiv", akteur, ordnung, grenzen):
                raise profile.Verbotenmeldung("msg.access.run_not_permitted", "Dieser Modelllauf ist privat oder nur lesend freigegeben")
    if pfad.startswith("/api/batch") and a.get("name") and not (pfad == "/api/batch" and methode == "POST"):
        b = bt._lesen(a["name"])
        for e in b["eintraege"]:
            if not lauf_erlaubt(e["fall"], schreiben, akteur, ordnung, grenzen):
                raise profile.Verbotenmeldung("msg.access.batch_runs_not_permitted", "Batch enthält nicht freigegebene Modellläufe")


_EIN_LAUF = threading.Lock()
_EIN_LAUF_ZUGANG: dict[str, threading.Lock] = {}


@contextlib.contextmanager
def ein_lauf_einfach(fall=None):
    """Stufe Einfach: höchstens ein wartender oder laufender eigener Lauf je Zugang (Schritt 4, creu 26.12.2026).
    Maß ist der Ersteller in laufordnung; Prüfen und Einreihen unter einer Sperre je Zugang, damit zwei gleichzeitige
    Anfragen nicht beide durchkommen (ein Serverprozess). fall: der Lauf dieser Anfrage zählt nicht mit."""
    p, akteur = profile.AKTUELL.get(), profile.AKTEUR.get()
    if p is None or not akteur or akteur.get("admin") or profile.stufe(p) != "einfach":
        yield
        return
    with _EIN_LAUF:
        sperre = _EIN_LAUF_ZUGANG.setdefault(akteur["id"], threading.Lock())
    with sperre:
        for f, e in sorted(benutzer_speicher().lesen().get("laufordnung", {}).items()):
            if f == fall or e.get("ersteller_id") != akteur["id"] or (sp.k.jobs / f / "FERTIG").exists():
                continue
            try:
                st = sp.lauf_status(f)
            except (ValueError, OSError, KeyError, TypeError, Meldung):
                continue
            if st.get("zustand") in ("wartet", "laeuft"):
                code = "msg.run.one_run_simple_waiting" if st["zustand"] == "wartet" else "msg.run.one_run_simple_running"
                raise profile.Konfliktmeldung(code, "In der Stufe Einfach ein Lauf zur Zeit", case_id=f)
        yield


def szenario_anlegen_antwort(request, sid, name, erzeugen, *, typ, tags):
    """Neue Kopie und ihre private Zugangsfreigabe zusammen abschließen."""
    typ, tags = benutzer.szenariokennung(typ, tags)
    with sp._sperre:
        erzeugen()
        z = getattr(request.state, "nutzerprofil", None)
        akteur = profile.AKTEUR.get() or {"id": "admin", "kennung": "Admin", "admin": True}
        try:
            vorlage = sp.szenario(sid, name).get("kopie_von")
            d = benutzer_speicher().szenario_registrieren(akteur, sid, name, vorlage, typ=typ, tags=tags)
        except Exception:
            sp._sz_datei(sid, name).unlink()
            raise
        grenzen = profile.SZENARIEN.get()
        if z:
            grenzen = za.zuordnung(d, za.nach_id(d, akteur["id"]), z["profil"], z["projekte"], sp.szenarien)["szenarien"]
        token = profile.SZENARIEN.set(grenzen)
        ordnung = profile.ORDNUNG.set(d)
        try:
            return sp.zustand(sid, name)
        finally:
            profile.SZENARIEN.reset(token)
            profile.ORDNUNG.reset(ordnung)


def _sichtbar(liste, feld, kennung):
    p = profile.AKTUELL.get()
    return [e for e in liste if profile.auswahl(p, feld, e.get(kennung)) and
            (feld != "projekte" or kennung == "id" or profile.szenario_erlaubt(e.get(kennung), e.get("szenario_name", e.get("szenario")))) and
            (not e.get("fall") or lauf_erlaubt(e["fall"]))]


def _baumnamen():
    import json
    return json.loads((Path(__file__).parent / "baumnamen.json").read_text(encoding="utf-8"))


def _fehler(fn):
    try:
        return fn()
    except Meldung:
        raise
    except profile.Konflikt as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except profile.Verboten as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except (ValueError, FileNotFoundError) as e:
        sp.protokolliere("abgelehnt", meldung=str(e)[:500])
        raise HTTPException(status_code=400, detail=str(e)) from e
    except RuntimeError as e:
        sp.protokolliere("fehler", meldung=str(e)[:2000])
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:                                   # Programmfehler: protokollieren, Text zeigen
        import traceback
        raise Laufzeitfehler("msg.common.internal_error", "Interner Programmfehler",
                             nur_protokoll={"diagnostic_detail": traceback.format_exc(limit=4)[-2000:]}) from e


def _json(a: np.ndarray, nachkomma: int = 2):
    return [[None if not np.isfinite(v) else round(float(v), nachkomma) for v in zeile] for zeile in a]


@app.middleware("http")
async def kein_cache(request, call_next):
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.middleware("http")
async def anfragesprache(request, call_next):
    """Oberflächensprache (Cookie kc_sprache2) für Prozesse, die diese Anfrage startet (sprachmodul.ANFRAGE)."""
    marke = sprachmodul.ANFRAGE.set(_sprache_aus_cookie(request))
    try:
        return await call_next(request)
    finally:
        sprachmodul.ANFRAGE.reset(marke)


@app.middleware("http")                                     # vorletzt registriert: läuft nach alte_cookies_loeschen zuerst
async def zugang_pruefen(request: Request, call_next):
    """Admin, Zugang oder offener Pfad; sonst Anmeldung (Schritt A: kein Modus ohne Anmeldung, kein LAN-Schlüssel)."""
    pfad = request.url.path
    if request.method == "GET" and pfad.rpartition("/")[0] == "/api/sprache":
        return await call_next(request)
    try:
        admin = profile.ist_admin(request.cookies.get(profile.COOKIE))
    except Meldung as e:
        return _fachantwort(request, e)
    if (admin and request.cookies.get(ANSICHT) and not pfad.startswith(("/api/admin/", "/admin"))
            and pfad not in ("/api/abmelden",)):
        request.state.ansicht_als = request.cookies.get(ANSICHT)    # Admin sieht wie dieser Zugang
        admin = False
    request.state.admin = admin
    offen = {"/admin", "/api/admin/anmelden", "/api/admin/session", "/api/abmelden", "/api/zugang", "/datenschutz", "/kc_logo.png", "/favicon.ico"}
    # Jede Anfrage braucht einen Zugang oder die Admin-Anmeldung (Schritt A, DECISIONS 13.12.2026), auch vom Rechner selbst.
    if pfad.startswith("/api/admin/") and pfad not in offen and not admin:
        return _sprachmeldung(request, "msg.access.admin_login_required", 401, detail="Admin-Anmeldung erforderlich")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        from urllib.parse import urlsplit
        origin = request.headers.get("origin")
        if (origin and (urlsplit(origin).netloc != request.url.netloc or urlsplit(origin).scheme != request.url.scheme)) or request.headers.get("sec-fetch-site") == "cross-site":
            return _sprachmeldung(request, "msg.access.origin_rejected", 403, detail="Fremder Ursprung nicht erlaubt")
    p = None
    zuordnung = None
    try:
        if not admin and pfad not in offen and pfad not in ("/anmelden", "/api/anmelden", "/benutzer.js", "/pipeline.js", "/neuigkeiten.js", "/fallformular.js", "/lernpfade.js", "/sprache.js", "/zugaenge.js", "/zugangseditor.js"):
            try:
                zuordnung = nutzerprofil(request)
                p = zuordnung["profil"]
            except (ValueError, OSError, KeyError, TypeError) as e:
                if pfad.startswith("/api/"):
                    detail = "Anmeldung erforderlich oder Nutzerprofil nicht mehr verfügbar"
                    if isinstance(e, Meldung):
                        if e.nur_protokoll:
                            return _fachantwort(request, e, status=403, detail=detail)
                        return _sprachmeldung(request, e.code, 403, e.params, detail=detail)
                    return _sprachmeldung(request, "msg.access.login_required", 403, detail=detail)
                return HTMLResponse(za_seite(), status_code=403)   # wie /anmelden
            if zuordnung or p is not None:
                body = {}
                # Die API verwendet JSON-Modelle; nur die Uploads (BINAERKOERPER) haben einen Binärkörper, ihre
                # Angaben stehen in der Abfrage. Auch +json und Anfragen ohne Content-Type dürfen die Prüfung nicht umgehen.
                if request.method == "POST" and pfad not in BINAERKOERPER:
                    body = await request.json()
                    if not isinstance(body, dict):
                        return _sprachmeldung(request, "msg.common.json_object_expected", 400, detail="JSON-Objekt erwartet")
                if zuordnung:
                    projekt_anfrage_pruefen(zuordnung["projekte"], request.method, pfad, dict(request.query_params), body)
                    v2_anfrage_pruefen(zuordnung, request.method, pfad, dict(request.query_params), body,
                                       getattr(request.state, "ordnung", None))
                    szenario_anfrage_pruefen(zuordnung.get("szenarien", {}), request.method, pfad, dict(request.query_params), body,
                        nutzerakteur(zuordnung), request.state.ordnung)
                if p is not None:
                    profile.pruefe_anfrage(sp, bt, p, request.method, pfad, dict(request.query_params), body,
                                           rans_erlaubt=palm_bearbeiten(request))
    except Meldung as e:
        detail = str(e) if isinstance(e, profile.Verboten) else f"Profil oder Anfrage ungültig: {e}"
        return await fachmeldung(request, e, detail=detail)
    except profile.Verboten as e:
        return JSONResponse({"detail": str(e)}, status_code=403)
    except (ValueError, OSError, KeyError, TypeError) as e:
        return JSONResponse({"detail": f"Profil oder Anfrage ungültig: {e}"}, status_code=400)
    # Ohne Zugang (offene Pfade) gibt es keinen Akteur mit Rechten; lauf_erlaubt findet ihn in keiner Zugangsdatei.
    akteur = ({"id": "admin", "kennung": "Admin", "admin": True} if admin
              else {"id": "ohne_anmeldung", "kennung": "Ohne Anmeldung", "admin": False})
    grenzen = None
    ordnung = getattr(request.state, "ordnung", None)
    if zuordnung:
        akteur = nutzerakteur(zuordnung)
        grenzen = zuordnung["szenarien"]
    if ordnung is None and admin and not pfad.startswith("/api/admin/"):
        try:
            ordnung = benutzer_speicher().lesen()
        except (ValueError, OSError) as e:
            fehler = e if isinstance(e, Meldung) else za.nutzerdateifehler(str(e))
            return _fachantwort(request, fehler, status=403, detail="Zugangsverwaltung nicht lesbar")
    gast_auswertung = zuordnung and zuordnung.get("gast") and (
        pfad.startswith("/api/ergebnis") or pfad in (
            "/api/zustand", "/api/plan/bild", "/api/plan/luftbild", "/api/antrieb/vorschau",
            "/api/projekt/quellobjekte", "/api/projekt/kartenkontext", "/api/lauf/vergleichsbericht",
        )
    )
    if gast_auswertung and not GAST_AUSWERTUNGEN.acquire(blocking=False):
        return _sprachmeldung(request, "msg.access.guest_busy", 429)
    token = profile.AKTUELL.set(p)
    projekt_token = profile.PROJEKTE.set(tuple(zuordnung["projekte"]) if zuordnung else None)
    szenario_token = profile.SZENARIEN.set(grenzen)
    akteur_token = profile.AKTEUR.set(akteur)
    ordnung_token = profile.ORDNUNG.set(ordnung)
    try:
        return await call_next(request)
    finally:
        profile.AKTUELL.reset(token)
        profile.PROJEKTE.reset(projekt_token)
        profile.SZENARIEN.reset(szenario_token)
        profile.AKTEUR.reset(akteur_token)
        profile.ORDNUNG.reset(ordnung_token)
        if gast_auswertung:
            GAST_AUSWERTUNGEN.release()


@app.middleware("http")                                     # nach zugang_pruefen registriert: umschließt auch Abweisungen
async def alte_cookies_loeschen(request: Request, call_next):
    """Altes Sprachcookie bei jeder Antwort löschen, auch bei offenen Pfaden und Abweisungen (Nacharbeit 13.12.2026)."""
    r = await call_next(request)
    if ALTER_SPRACH_COOKIE in request.cookies:
        r.delete_cookie(ALTER_SPRACH_COOKIE, path="/", samesite="lax")
    return r


@app.get("/anmelden")
def anmelden_seite():
    return HTMLResponse(za_seite())


def za_seite():
    return benutzer.SEITE_V2


class Anmeldung(BaseModel):
    schluessel: str
    login: str | None = None
    hinweise_gelesen: StrictBool = False


_anmeldeversuche = {}  # Zugangsmodell 2: je Adresse höchstens zehn Fehlversuche pro Minute


def _sprachmeldung(request, code, status, params=None, *, detail=None, zusatz=None):
    params = params or {}
    sprache = _sprache_aus_cookie(request)
    text = sprachmodul.meldungstext(code, params, sprache)
    deutsch = sprachmodul.text(code, params) if detail is None else detail
    return JSONResponse({**(zusatz or {}), "detail": deutsch,
                         "message": {"code": code, "params": params, "text": text}}, status_code=status)


def _statusmeldung(status, sprache):
    meldungen = list(status.get("reasons", ()))
    if status.get("message"):
        meldungen.append(status["message"])
    for meldung in meldungen:
        meldung["text"] = sprachmodul.meldungstext(meldung["code"], meldung["params"], sprache)
    if status.get("zustand") == "wartet":
        status["hinweis"] = sprachmodul.wartetext(status, sprache)
    return status


@app.exception_handler(Meldung)
async def fachmeldung(request: Request, fehler: Meldung, *, detail: str | None = None):
    return _fachantwort(request, fehler, detail=detail)


def _fachantwort(request: Request, fehler: Meldung, *, status: int | None = None, detail: str | None = None):
    if status is None:
        status = 400
        for klasse, code in ((Laufzeitfehler, 500), (profile.Verboten, 403),
                             (za.KeinZugang, 403), (profile.Konflikt, 409)):
            if isinstance(fehler, klasse):
                status = code
                break
    daten = {"code": fehler.code, "params": fehler.params}
    if fehler.nur_protokoll:
        daten["nur_protokoll"] = fehler.nur_protokoll
    sp.protokolliere("fehler" if status == 500 else "abgelehnt", **daten)
    return _sprachmeldung(request, fehler.code, status, fehler.params,
                          detail=str(fehler) if detail is None else detail)


def _hinweise_nachfragen(request, eintrag, gelesen, **wer):
    """Nach geprüftem Login: Kenntnisnahme der Datenschutzhinweise einmal je Fassung speichern. Fehlt sie und ist das
    Kästchen nicht markiert, 409 ohne Cookie; die Anmeldeseite zeigt dann das Kästchen. Vorher wird nichts verraten."""
    if benutzer.hinweise_bestaetigt(eintrag):
        return None
    if not gelesen:
        geaendert = bool(eintrag.get("hinweise"))
        code = ("msg.access.privacy_notice_changed"
                if geaendert else "msg.access.privacy_notice_required")
        return _sprachmeldung(request, code, 409, zusatz={"hinweise_noetig": True})
    benutzer_speicher().hinweise_bestaetigen(zugang_id=wer["zugang_id"])
    sp.protokolliere("hinweise_bestaetigt", fassung=benutzer.hinweise_fassung(), **wer)
    return None


@app.post("/api/anmelden")
def anmelden(q: Anmeldung, request: Request):
    """Kontoanmeldung im aktuellen Zugangsmodell mit Begrenzung der Fehlversuche je Absender."""
    import time
    host = zugang.absender(request.client.host if request.client else None, request.headers)
    jetzt = time.monotonic()
    with _admin_sperre:
        for k, v in list(_anmeldeversuche.items()):
            if jetzt - v[0] >= 60:
                del _anmeldeversuche[k]
        seit, zahl = _anmeldeversuche.get(host, (jetzt, 0))
    if zahl >= 10:
        anmeldungen.zaehlen("zugang_abgewiesen")
        return _sprachmeldung(request, "msg.access.too_many_attempts", 429, {"wait_s": 60},
                               detail="Zu viele Versuche. Bitte eine Minute warten.")
    try:
        d = benutzer_speicher().lesen()
        z, cookie = za.anmelden(d, q.login or "", q.schluessel, profile.sitzungsschluessel(), int(time.time()))
        if z["nutzervorlage"] not in profil_speicher().lesen()["profile"]:
            raise za.KeinZugang("msg.access.no_teaching_profile", "Kein Unterrichtsprofil")
    except (ValueError, OSError, KeyError, TypeError) as e:
        if isinstance(e, Meldung) and e.nur_protokoll:
            sp.protokolliere("anmeldung_abgelehnt", code=e.code, nur_protokoll=e.nur_protokoll)
        with _admin_sperre:
            _anmeldeversuche[host] = (seit, zahl + 1)
        anmeldungen.zaehlen("zugang_fehlversuche")
        if zahl + 1 >= 10:
            anmeldungen.zaehlen("zugang_sperren")
        return _sprachmeldung(request, "msg.access.login_failed", 403)
    with _admin_sperre:
        _anmeldeversuche.pop(host, None)
    nachfrage = _hinweise_nachfragen(request, z, q.hinweise_gelesen, zugang_id=z["id"], login=z["login"])
    if nachfrage is not None:
        return nachfrage
    sp.protokolliere("angemeldet", zugang_id=z["id"], login=z["login"])   # Löschlauf: 90 Tage nach letzter Anmeldung
    r = JSONResponse({"ok": True})
    r.set_cookie(za.COOKIE, cookie, max_age=za.GUELTIG_S, httponly=True, samesite="lax", secure=True)
    return r


@app.post("/api/abmelden")
def abmelden():
    """Nur die Zugangscookies dieses Browsers löschen, auch bei abgelaufener Zuordnung."""
    r = JSONResponse({"ok": True})
    for name in (ALTER_NUTZER_COOKIE, profile.COOKIE, ALTER_LAN_COOKIE, za.COOKIE, ANSICHT):
        r.delete_cookie(name, path="/", httponly=True, secure=True)
    return r


@app.delete("/api/zugang")
def eigener_zugang_loeschen(request: Request):
    """Zugänge verwaltet die Administration; ein Selbstlöschen gibt es seit Schritt C (Modell 1) nicht mehr."""
    return _sprachmeldung(request, "msg.access.managed_by_admin", 403,
                          detail="Zugänge verwaltet die Administration; bitte dort melden")


@app.get("/datenschutz")
def datenschutz_seite(request: Request, sprache: str | None = None):
    code = _sprache_aus_cookie(request) if sprache is None else _gepruefte_sprache(sprache)
    datei = benutzer.datenschutz_datei(code)
    if not datei.is_file():
        return Response(status_code=503, headers={"Cache-Control": "no-store"})
    return FileResponse(datei, media_type="text/html", headers={"Cache-Control": "no-store"})


@app.get("/favicon.ico")
def favicon():
    """Kleines Symbol aus dem Logo (static/favicon.ico, 16–64 px)."""
    return FileResponse(Path(__file__).resolve().parent / "static" / "favicon.ico", media_type="image/x-icon",
                        headers={"Cache-Control": "max-age=86400"})


@app.get("/kc_logo.png")
def anmeldelogo():
    return FileResponse(Path(__file__).resolve().parents[2] / "docs" / "logo" / "kc_logo.png", media_type="image/png")


@app.get("/")
def root():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})   # nie veraltete Oberfläche


@app.get("/profile.js")
def profil_script():
    return FileResponse(STATIC / "profile.js", media_type="text/javascript")


@app.get('/materialeditor.js')
def materialeditor_script():
    return FileResponse(STATIC / 'materialeditor.js', media_type='text/javascript')


@app.get("/benutzer.js")
def benutzer_script():
    return FileResponse(STATIC / "benutzer.js", media_type="text/javascript")


@app.get("/hilfeknopf.js")
def hilfeknopf_script():
    """i-Knöpfe aus parameter.json für alle Seiten (static/hilfeknopf.js, 29.12.2026)."""
    return FileResponse(STATIC / "hilfeknopf.js", media_type="text/javascript", headers={"Cache-Control": "no-store"})


@app.get("/kartenwerte.js")
def kartenwerte_script():
    return FileResponse(STATIC / "kartenwerte.js", media_type="text/javascript", headers={"Cache-Control": "no-store"})


@app.get("/quellkarte.js")
def quellkarte_script():
    return FileResponse(STATIC / "quellkarte.js", media_type="text/javascript")


@app.get("/fallformular.js")
def fallformular_script():
    return FileResponse(STATIC / "fallformular.js", media_type="text/javascript")


@app.get("/lernpfade.js")
def lernpfade_script():
    return FileResponse(STATIC / "lernpfade.js", media_type="text/javascript", headers={"Cache-Control": "no-store"})


@app.get("/api/lernpfad/kartieren")
def kartierlernpfad():
    return lernpfade.vorlagen()["schulhof_kartieren"]


@app.post("/api/admin/lernpfad/bild")
async def admin_lernpfad_bild(request: Request):
    bild = bytearray()
    async for block in request.stream():
        if len(bild) + len(block) > lernpfade.BILD_MAX:
            return _sprachmeldung(request, "msg.learning.image_limit", 413)
        bild.extend(block)
    try:
        name = await run_in_threadpool(lernpfade.bild_ablegen, sp.k.daten, bytes(bild))
    except ValueError as e:
        return _sprachmeldung(request, "msg.learning.invalid_image", 400, detail=str(e))
    return {"name": name, "url": f"/lernpfad-bild/{name}"}


@app.get("/lernpfad-illustration/{name}")
def lernpfad_illustration(name: str, sprache: Oberflaechensprache = "de"):
    if name not in lernpfade.LERNBILDER:
        raise HTTPException(404)
    suffix = "" if name == "kursort" else ".en" if sprache == "en" else ".de"
    datei = STATIC / "lernpfad-illustrationen" / f"{name}{suffix}.png"
    if not datei.is_file():
        raise HTTPException(404)
    return FileResponse(datei)


@app.get("/lernpfad-bild/{name}")
def lernpfad_bild(name: str):
    path = sp.k.daten / "gemeinsam" / "lernpfad-bilder" / name
    if not lernpfade.BILD.fullmatch(name) or not path.is_file():
        raise HTTPException(404)
    akteur = profile.AKTEUR.get() or {}
    if not akteur.get("admin"):
        konfig = profil_speicher().lesen()
        p = profile.AKTUELL.get()
        bindung = p["darstellung"].get("lernpfad") if p else None
        projekte = profile.PROJEKTE.get()
        if (not bindung or not profile.auswahl(p, "projekte", bindung["projekt"]) or
                (projekte is not None and bindung["projekt"] not in projekte)):
            raise HTTPException(404)
        pfade = lernpfade.vorlagen() | konfig.get("lernpfade", {})
        if not lernpfade.bild_verwendet(pfade[bindung["id"]], name):
            raise HTTPException(404)
    return FileResponse(path, media_type="image/png", headers={"X-Content-Type-Options": "nosniff"})


@app.get("/sprache.js")
def sprache_script():
    return FileResponse(STATIC / "sprache.js", media_type="text/javascript")


@app.get("/api/sprache/{sprache}")
def sprachkatalog(sprache: str):
    """Oberflächentexte (Schicht 1): gewählte Sprache über dem deutschen Rückfall."""
    sprachen = sprachmodul.sprachen()
    if sprache not in sprachen:
        raise HTTPException(404, "Unbekannte Sprache")
    de = sprachmodul.laden(sprachmodul.RUECKFALL)
    return {"sprache": sprache, "sprachen": sprachen, "texte": {**de, **sprachmodul.laden(sprache)},
            "laufzeit": {k: v for k, v in de.items() if k.startswith("ui.js.")}}   # deutscher Quelltext -> Schlüssel


@app.get("/zugaenge.js")
def zugaenge_script():
    return FileResponse(STATIC / "zugaenge.js", media_type="text/javascript")


@app.get("/zugangseditor.js")
def zugangseditor_script():
    return FileResponse(STATIC / "zugangseditor.js", media_type="text/javascript")


@app.get("/kartenfenster.js")
def kartenfenster_script():
    return FileResponse(STATIC / "kartenfenster.js", media_type="text/javascript")


@app.get("/schnitte.js")
def schnitt_script():
    return FileResponse(STATIC / "schnitte.js", media_type="text/javascript")


@app.get("/admin")
def admin_seite():
    return FileResponse(STATIC / "admin.html")


@app.get("/api/admin/session")
def admin_session(request: Request):
    return {"admin": profile.ist_admin(request.cookies.get(profile.COOKIE)), "ansicht_als": request.cookies.get(ANSICHT)}


@app.get("/neuigkeiten.js")
def neuigkeiten_script():
    return FileResponse(STATIC / "neuigkeiten.js", media_type="text/javascript")


@app.get("/api/neuigkeiten")
def neuigkeiten_lesen():
    return _fehler(lambda: {"neuigkeit": neuigkeiten_speicher().lesen()["veroeffentlicht"]})


def neuigkeiten_admin_antwort(d):
    return {"konfiguration": d, "revision": profile.revision(d)}


@app.get("/api/admin/neuigkeiten")
def neuigkeiten_admin_lesen(request: Request):
    return _fehler(lambda: neuigkeiten_speicher().editor(_sprache_aus_cookie(request)))


class NeuigkeitSpeichern(BaseModel):
    entwurf: dict
    revision: str
    aktion: str


@app.post("/api/admin/neuigkeiten")
def neuigkeiten_admin_speichern(q: NeuigkeitSpeichern):
    return _fehler(lambda: neuigkeiten_admin_antwort(neuigkeiten_speicher().speichern(q.entwurf, q.revision, q.aktion)))


class AdminAnmeldung(BaseModel):
    passwort: str


_admin_versuche = {}  # je Adresse höchstens fünf Fehlversuche pro Minute
_admin_sperre = threading.Lock()


@app.post("/api/admin/anmelden")
def admin_anmelden(q: AdminAnmeldung, request: Request):
    import time
    host = zugang.absender(request.client.host if request.client else None, request.headers)
    jetzt = time.monotonic()
    with _admin_sperre:
        for k, v in list(_admin_versuche.items()):
            if jetzt - v[0] >= 60:
                del _admin_versuche[k]
        seit, zahl = _admin_versuche.get(host, (jetzt, 0))
        gesperrt = zahl >= 5
        richtig = not gesperrt and profile.passwort_pruefen(q.passwort)
        if not gesperrt and not richtig:
            _admin_versuche[host] = (seit, zahl + 1)
        elif richtig:
            _admin_versuche.pop(host, None)
    # Sammeleinträge und Anmeldung in KC_PROTOKOLL, ohne Adresse (Härtung 13.12.2026)
    if gesperrt:
        anmeldungen.zaehlen("admin_abgewiesen")
        return _sprachmeldung(request, "msg.access.too_many_attempts", 429, {"wait_s": 60},
                               detail="Bitte eine Minute warten")
    if not richtig:
        anmeldungen.zaehlen("admin_fehlversuche")
        if zahl + 1 >= 5:
            anmeldungen.zaehlen("admin_sperren")
        return _sprachmeldung(request, "msg.access.admin_password_wrong", 401)
    sp.protokolliere("admin_angemeldet")
    r = JSONResponse({"ok": True})
    r.set_cookie(profile.COOKIE, profile.admin_cookie(), max_age=profile.GUELTIG_S,
                 httponly=True, samesite="strict", secure=True)
    return r


@app.post("/api/admin/abmelden")
def admin_abmelden():
    r = JSONResponse({"ok": True})
    r.delete_cookie(profile.COOKIE)
    return r


@app.get("/api/admin/praesenz")
def admin_praesenz(request: Request):
    d = _fehler(benutzer_speicher().lesen)
    # Besuchsübersicht erwartet Kennung -> Projekte
    d = {"benutzer": {z["login"]: {"projekte": [s for s, pr in d["projekte"].items() if z["id"] in pr["mitglieder"]]}
                      for z in d["zugaenge"].values()}}
    status = kontakte.uebersicht(history_datei(), d)
    # Fehler des Löschlaufs nicht still: in der Admin-Übersicht (und im Journal, loeschlauf.py)
    status["loeschlauf"] = deepcopy(loeschlauf.STATUS) or None
    if loeschlauf.STATUS.get("fehler"):
        teile = ", ".join(f["teil"] for f in loeschlauf.STATUS["fehler"])
        meldung = Meldung("msg.cleanup.failed", f"Löschlauf fehlgeschlagen: {teile}", parts=teile,
                          time=loeschlauf.STATUS.get("zuletzt", ""))
        if status.get("message"):
            status.setdefault("reasons", []).append(meldung.objekt())
        else:
            status["message"] = meldung.objekt()
            status["fehler"] = str(meldung)
    return _statusmeldung(status, _sprache_aus_cookie(request))


@app.get("/api/admin/zugaenge")
def admin_zugaenge():
    """Zugangsmodell 3: Zugänge, Projekte mit Leitung, Mitgliedern und Teilen (ohne Passwort-Hashes)."""
    def lesen():
        d = benutzer_speicher().lesen()
        konfig = profil_speicher().lesen()
        katalog = [{"id": e["id"], "name": e.get("name") or e["id"], "standort": e.get("standort"),
                    "szenarien": sp.szenarien(e["id"])} for e in sp.standorte()]
        projekte = [e["id"] for e in katalog]
        namen = {z["id"]: z["login"] for z in d["zugaenge"].values()}
        # Stände nur zur Anzeige (Bearbeitung ab Schritt 4): Varianten mit Ersteller und Herkunft.
        staende = {}
        for e in katalog:
            staende[e["id"]] = []
            for n in e["szenarien"]:
                eintrag = d["szenarioeigentum"].get(f"{e['id']}/{n}") or {}
                try:
                    kopie = sp.szenario(e["id"], n).get("kopie_von") if n != "ist" else None
                    kopie = kopie if isinstance(kopie, str) else None
                except Exception:                                   # unlesbare Variante: ohne Herkunft
                    kopie = None
                staende[e["id"]].append({"name": n, "ersteller": namen.get(eintrag.get("ersteller_id")),
                                         "kopie_von": kopie})
        return {"modell": za.VERSION, "revision": profile.revision(d), **za.uebersicht(d),
                # Rollen mit Titel; die Oberfläche zeigt „Titel (Kennung)“, gespeichert wird die Kennung (Schritt 2).
                "profile": [{"id": k, "titel": v["titel"], "expertenmodus": v.get("expertenmodus", False),
                             "stufe": profile.stufe(v),                    # höchste Stufe der Rolle (Teil 4a-C)
                             "nutzer": sum(z["nutzervorlage"] == k for z in d["zugaenge"].values()),
                             "abweichend": sum(z["nutzervorlage"] == k and bool(z["abweichungen"])
                                               for z in d["zugaenge"].values())}
                            for k, v in konfig["profile"].items()],
                "katalog": katalog, "staende": staende,
                "startauswahl": {z["login"]: za.sichtbare_projekte(d, z, projekte) for z in d["zugaenge"].values()}}
    return _fehler(lesen)


class ZugangAktion(BaseModel):
    aktion: str
    daten: dict
    revision: str


@app.post("/api/admin/zugaenge")
def admin_zugaenge_aendern(q: ZugangAktion):
    def aendern():
        if q.aktion not in za.AKTIONEN:
            raise Meldung("msg.access.admin_action_unknown", "Unbekannte Aktion", action=q.aktion)
        if q.aktion in ("projekt_setzen", "mitglied_hinzufuegen", "mitglied_entfernen"):
            sp._sid(za.projektkennung(q.daten.get("projekt")))
        if q.aktion == "zugang_aendern" and q.daten.get("startprojekt") is not None:
            sp._sid(za.projektkennung(q.daten["startprojekt"]))
        konfig = profil_speicher().lesen()
        if q.aktion == "zugang_aendern" and "lernpfad" in (q.daten.get("profil") or {}).get("darstellung", {}):
            _lernpfad_abweichung_pruefen(konfig, q.daten)
        aus = benutzer_speicher().verwalten(q.aktion, q.daten, konfig["profile"], q.revision,
                                            lernpfade=konfig.get("lernpfade", {}))
        sp.protokolliere("zugaenge_geaendert", art=q.aktion, **aus.get("palm_freigabe", {}))
        antwort = admin_zugaenge()
        if aus.get("startpasswort"):
            antwort["startpasswort"] = aus["startpasswort"]       # nur in dieser Antwort, nie gespeichert
        return antwort
    return _fehler(aendern)


def _lernpfad_abweichung_pruefen(konfig, daten):
    """Lernpfad als Abweichung am Zugang: dieselben Prüfungen wie beim Speichern einer Rolle."""
    lernkurs = daten["profil"]["darstellung"]["lernpfad"]
    if lernkurs == za.ENTFERNEN or not isinstance(lernkurs, dict):
        return
    z = benutzer_speicher().lesen()["zugaenge"].get(daten.get("login"))
    rolle = konfig["profile"].get(daten.get("nutzervorlage") or (z or {}).get("nutzervorlage"))
    if rolle is not None and lernkurs == rolle["darstellung"].get("lernpfad"):
        return
    if (z or {}).get("abweichungen", {}).get("profil", {}).get("darstellung", {}).get("lernpfad") == lernkurs:
        return                                                     # unveränderte Abweichung
    projekt = lernkurs.get("projekt")
    sp._sid(projekt)
    fehler = _lernpaar_fehler(projekt, lernkurs.get("basis"), lernkurs.get("massnahme"))
    if fehler:
        raise ValueError(f"Learning path: {fehler}")


class AnsichtAls(BaseModel):
    login: str | None = None


@app.post("/api/admin/ansicht")
def admin_ansicht(q: AnsichtAls, request: Request):
    """Admin sieht die Oberfläche wie ein Zugang (nur lesend); login leer beendet die Ansicht."""
    r = JSONResponse({"ok": True, "login": q.login})
    if not q.login:
        r.delete_cookie(ANSICHT, path="/")
        return r
    d = _fehler(benutzer_speicher().lesen)
    if q.login not in d["zugaenge"]:
        return _sprachmeldung(request, "msg.access.admin_access_not_found", 400, {"login": q.login}, detail="Zugang gibt es nicht")
    r.set_cookie(ANSICHT, q.login, max_age=profile.GUELTIG_S, httponly=True, samesite="strict",
                 secure=True)
    return r


def _revision(d):
    return profile.revision(d)


@app.get("/api/admin/profile")
def admin_profile():
    d = _fehler(profil_speicher().lesen)
    return {"konfiguration": d, "revision": _revision(d), "datei": str(profil_speicher().datei)}


@app.get("/api/admin/pipeline")
def admin_pipeline(sprache: Oberflaechensprache = "de"):
    from .pipeline import uebersicht
    return _fehler(lambda: uebersicht(sp.k, sprache=sprache, protokolliere=sp.protokolliere))


@app.get("/pipeline.js")
def pipeline_js():
    return FileResponse(STATIC / "pipeline.js", headers={"Cache-Control": "no-store"})


@app.get("/api/admin/katalog")
def admin_katalog(sprache: Oberflaechensprache = "de"):
    import json
    reihen = sp.messreihen()
    baumkatalog, baumhinweis = [], ""
    try:
        from klimacheck_core.palm_baum import aufgeloest, bibliothek
        repo_gattungen = set(bibliothek()["gattungen"])
        for g in sorted(sp.gattungen(), key=lambda e: e["gattung"]):
            massnahme = {"typ": "palm_baum", "gattung": g["gattung"]}
            werte, herkunft = aufgeloest(massnahme)
            baumkatalog.append({"id": f"palm_{g['typ']}", "name": g["gattung"],
                                "massnahme": massnahme, "werte": werte, "herkunft": herkunft,
                                "bibliothek": g["gattung"] in repo_gattungen})
    except (RuntimeError, ImportError, OSError, ValueError) as e:
        baumhinweis = f"Baumbibliothek kann nicht vollständig aufgelöst werden: {e}. Gespeicherte Vorlagen bleiben erhalten."
    return {"werkzeuge": wertelisten.beschriftungen(wertelisten.WERKZEUGE, sprache),
            "rechte": {k: v for k, v in wertelisten.beschriftungen(wertelisten.RECHTE, sprache).items()
                       if k not in profile.NUR_AM_ZUGANG},           # Profileditor: nur Rechte einer Nutzervorlage
            "auswertungen": wertelisten.beschriftungen(wertelisten.AUSWERTUNGEN, sprache),
            "profilvorlagen": profile.pruefe(json.loads(profile.VORLAGE.read_text(encoding="utf-8")))["profile"],
            "lernpfadvorlagen": lernpfade.vorlagen(), "lernpfadgrafiken": sorted(lernpfade.GRAFIKEN),
            "baumkatalog": baumkatalog, "baumhinweis": baumhinweis,
            "baumnamen": {g: wertelisten.baumname(g, sprache) for g in _baumnamen()},
            "materialien": {m["name"]: wertelisten.materialname(m["name"], sprache) for m in sp.katalog["materialien"].values()},
            "projekte": {s["id"]: s.get("name") or s["id"] for s in sp.standorte()},
            "wetter": {a["name"]: a["name"] for a in sp.antriebe()} | {r["id"]: r["name"] for r in reihen},
            "messreihen": [r["id"] for r in reihen],
            "rechenprofile": {k: v for k, v in json.loads((profile.REPO / "site/gemeinsam/rechenprofile.json").read_text()).items() if isinstance(v, dict)},
            "einstellungen": list(profile.RECHNUNG), "vorgaben": profile.RECHNUNG}


class ProfilSpeichern(BaseModel):
    konfiguration: dict
    revision: str


def _lernfall(fall, akteur=None, ordnung=None):
    if not fall:
        return None
    try:
        fall = sp._fall(fall)
        if not lauf_erlaubt(fall, akteur=akteur, ordnung=ordnung):
            return None
        job = sp.k.jobs / fall
        daten = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        return {**daten, "fall": fall, "status": sp.lauf_status(fall)}
    except (ValueError, OSError):
        return None


def _lernpaar_fehler(projekt, basis, massnahme, akteur=None, ordnung=None):
    if not basis and not massnahme:
        return None
    ist, soll = _lernfall(basis, akteur, ordnung), _lernfall(massnahme, akteur, ordnung)
    fehler = lernpfade.paar_fehler(ist, soll, projekt)
    if fehler:
        return fehler
    try:
        raum = [ergebnisse.raumbezug(sp.k.jobs / fall, fall) for fall in (basis, massnahme)]
    except (ValueError, OSError):
        return "incompatible_runs"
    return None if raum[0] and "epsg" in raum[0] and raum[0] == raum[1] else "incompatible_runs"


def _plantitel(sid: str, fall: str | None) -> str | None:
    """Anzeigename der Variante des Plan-Laufs: Titel der Szenariodatei, sonst Paketname, sonst die Kennung."""
    if not fall:
        return None
    try:
        name = fall_zuordnung(fall)[1]
        kopf = sp.standort(sid)[1]
        return sp.szenario(sid, name, kopf).get("titel") or kopf.get("szenario_titel", {}).get(name) or name
    except (ValueError, OSError, KeyError, TypeError, Meldung):
        return None


def _lernkurs(konfig, profil, projekte=None, akteur=None, ordnung=None):
    zuordnung = profil["darstellung"].get("lernpfad")
    if not zuordnung:
        return None
    projekt = zuordnung["projekt"]
    sichtbar = ((projekte is None or projekt in projekte) and
                profile.auswahl(profil, "projekte", projekt))
    fehler = (_lernpaar_fehler(projekt, zuordnung["basis"], zuordnung["massnahme"], akteur, ordnung)
              if sichtbar else "project_unavailable")
    pfade = lernpfade.vorlagen() | konfig.get("lernpfade", {})
    inhalt = lernpfade.wirksam(pfade[zuordnung["id"]], zuordnung)
    return {"id": zuordnung["id"], "inhalt": inhalt,
            # freiwillige Schritte („Selbst ausprobieren“, 4b-2): ohne sie ist der Pfad vollständig
            "freiwillig": [s["id"] for s in inhalt["schritte"] if s["id"] in lernpfade.freiwillig(zuordnung["id"])],
            "sitzung": bool(lernpfade.PFADREGELN.get(zuordnung["id"], {}).get("sitzung")),   # Notizen in sessionStorage
            "projekt": projekt if sichtbar else None,
            "paar": {"basis": zuordnung["basis"], "fall": zuordnung["massnahme"],
                     "plan_titel": _plantitel(projekt, zuordnung["massnahme"])}   # Einfach zeigt den Namen (C4)
            if not fehler and zuordnung["basis"] else None,
            "fehler": fehler}


@app.get("/api/lernpfad/vergleich")
def lernpfad_vergleich(fall: str, gegen: str):
    """Darf der eigene Lauf ``fall`` mit ``gegen`` verglichen werden (4b-2 Punkt 4)? Nur lesend; dieselbe Regel wie
    das Laufpaar eines Kurses (lernpfade.paar_fehler und Raumbezug). frueher: die Variante wurde nach dem Lauf
    geändert, das Ergebnis gehört zu einer früheren Fassung."""
    def pruefen():
        lauf = _lernfall(fall)
        if lauf is None:
            return {"fehler": "missing_pair", "frueher": False}
        fehler = _lernpaar_fehler(lauf.get("standort_id"), gegen, fall)
        frueher = False
        eingefroren = sp.k.jobs / lauf["fall"] / f"{lauf['fall']}_szenario.json"
        try:
            heute = sp.szenario(lauf["standort_id"], lauf["szenario_name"])["massnahmen"]
            damals = json.loads(eingefroren.read_text(encoding="utf-8"))["massnahmen"] if eingefroren.is_file() else []
            frueher = heute != damals
        except (ValueError, OSError, KeyError, TypeError, Meldung):
            frueher = True
        return {"fehler": fehler, "frueher": frueher}
    return _fehler(pruefen)


def _kurszugang(konfig, request):
    a = profile.AKTEUR.get() or {}
    d = profile.ORDNUNG.get() or {}
    if a.get("admin") and not request.cookies.get(ANSICHT):
        return True, d, set(konfig["profile"])
    z = za.nach_id(d, a.get("id")) if d else None
    ids = {k for k, v in konfig.get("kursleitungen", {}).items() if v == a.get("id")}
    if not z or not ids or z.get("gast") or getattr(request.state, "ansicht_als", None):
        raise profile.Verbotenmeldung("msg.course.forbidden", "Dieser Zugang verwaltet keinen Unterrichtskurs")
    return False, d, ids


@app.get("/unterricht")
def unterricht_seite(request: Request):
    _kurszugang(profil_speicher().lesen(), request)
    return FileResponse(STATIC / "unterricht.html")


@app.get("/unterricht.js")
def unterricht_skript():
    return FileResponse(STATIC / "unterricht.js")


@app.get("/api/unterricht")
def unterricht_laden(request: Request):
    konfig = profil_speicher().lesen()
    admin, d, ids = _kurszugang(konfig, request)
    pfade = lernpfade.vorlagen()
    kurse = {}
    for id in sorted(ids):
        p = konfig["profile"][id]
        if bindung := p["darstellung"].get("lernpfad"):
            kurse[id] = {"titel": p["titel"], "ablauf": p["darstellung"].get("ablauf", "unterricht"),
                         "bindung": bindung, "kartieren": profile.hat(p, "szenarien_bearbeiten"),
                         "planen": profile.hat(p, "rechnen")}
            lernid = bindung["id"]
            if lernid in konfig.get("lernpfade", {}):
                pfade[lernid] = konfig["lernpfade"][lernid]
    if admin:
        pfade.update(konfig.get("lernpfade", {}))
    leitungen = konfig.get("kursleitungen", {})
    konten = {z["login"]: {"alias": z.get("alias") or z["login"], "nutzervorlage": z["nutzervorlage"]}
             for z in d.get("zugaenge", {}).values() if admin and z.get("aktiv")}
    projekte = {s["id"]: s.get("name") or s["id"] for s in sp.standorte()
                if admin or profile.auswahl(profile.AKTUELL.get(), "projekte", s["id"])}
    for id, kurs in kurse.items():
        kurs["leitung"] = next((z["login"] for z in d.get("zugaenge", {}).values()
                                 if admin and z["id"] == leitungen.get(id)), None)
    return {"admin": admin, "kurse": kurse, "projekte": projekte, "konten": konten,
            "pfade": {id: p["titel"] for id, p in pfade.items()},
            # Originaltexte je Schritt für die Kurstexte (4b-2 Punkt 5) und freiwillige Schritte
            "schritte": {id: [{k: s[k] for k in ("id", "titel", "aktionen", "auftrag", "beleg")} for s in p["schritte"]]
                         for id, p in pfade.items()},
            "freiwillig": {id: list(lernpfade.freiwillig(id)) for id in pfade if lernpfade.freiwillig(id)},
            # Höchsthöhen je Projekt, das dieser Zugang leitet (Admin: alle gezeigten), creu 26.12.2026
            "hoehen": {sid: za.hoehen(d, sid) for sid in projekte if admin or _leitet(d, sid)},
            "revision": _revision(konfig)}


def _leitet(d: dict, sid: str) -> bool:
    a = profile.AKTEUR.get() or {}
    z = za.nach_id(d, a.get("id")) if d else None
    return bool(z) and not z.get("gast") and za.rolle(d, z, sid) == "leitung"


class Hoehen(BaseModel):
    projekt: str
    baum: float
    gebaeude: float


@app.post("/api/unterricht/hoehen")
def unterricht_hoehen(q: Hoehen, request: Request):
    """Höchsthöhen für Bäume und Gebäude eines Projekts: Projektleitung und Admin (creu 26.12.2026)."""
    def setzen():
        a = profile.AKTEUR.get() or {}
        if request.cookies.get(ANSICHT) or getattr(request.state, "ansicht_als", None):
            raise profile.Verbotenmeldung("msg.access.admin_view_read_only", "Admin-Ansicht als Zugang: nur lesend")
        sp._sid(za.projektkennung(q.projekt))
        with profile._sperre:
            b = benutzer_speicher()
            d = b._lesen()
            if not a.get("admin") and not _leitet(d, q.projekt):
                raise profile.Verbotenmeldung("msg.access.project_lead_only", "Nur die Projektleitung ändert das")
            if q.projekt not in d["projekte"]:
                d["projekte"][q.projekt] = za.projekt_neu()
            za.hoehen_setzen(d, q.projekt, {"baum": q.baum, "gebaeude": q.gebaeude})
            b._schreiben(za.pruefe(d))
        sp.protokolliere("hoehen_geaendert", standort=q.projekt)
        return {"hoehen": za.hoehen(d, q.projekt)}
    return _fehler(setzen)


class KursSpeichern(BaseModel):
    id: str
    titel: str
    ablauf: Literal["entdecken", "unterricht", "wissenschaft"]
    projekt: str
    lernpfad: str
    basis: str | None = None
    massnahme: str | None = None
    kartieren: StrictBool
    planen: StrictBool
    zugang: str | None = None
    leitung: str | None = None
    pruefen: StrictBool = False
    aktionen: dict[str, list[str]] | None = None
    texte: dict | None = None              # Kurstexte je Schritt (4b-2 Punkt 5), leer = Original
    ausprobieren: StrictBool | None = None  # „Selbst ausprobieren“ an oder aus (Pfade mit freiwilligen Schritten)
    revision: str


@app.post("/api/unterricht")
def unterricht_speichern(q: KursSpeichern, request: Request):
    def speichern():
        speicher = profil_speicher()
        konfig = speicher.lesen()
        admin, daten, ids = _kurszugang(konfig, request)
        kurs_id = q.id or f"kurs_{uuid.uuid4().hex[:16]}"
        if not admin and kurs_id not in ids:
            raise profile.Verbotenmeldung("msg.course.forbidden", "Dieser Zugang verwaltet diesen Kurs nicht")
        alt = konfig["profile"].get(kurs_id)
        vorher = alt["darstellung"].get("lernpfad") if alt else None
        pfade = lernpfade.vorlagen()
        if admin or vorher and q.lernpfad == vorher["id"]:
            pfade.update(konfig.get("lernpfade", {}))
        bindung = {"id": q.lernpfad, "projekt": q.projekt, "basis": q.basis, "massnahme": q.massnahme}
        if q.aktionen:
            bindung["aktionen"] = q.aktionen
        if q.texte:
            bindung["texte"] = q.texte
        if q.ausprobieren is not None and lernpfade.freiwillig(q.lernpfad):
            bindung["ausprobieren"] = q.ausprobieren
        if not admin and (vorher is None or vorher["projekt"] != q.projekt or
                          not profile.auswahl(profile.AKTUELL.get(), "projekte", q.projekt)):
            raise profile.Verbotenmeldung("msg.course.forbidden", "Projekt gehört nicht zum zugewiesenen Kurs")
        sp._sid(q.projekt)
        try:
            lernpfade.zuordnung_pruefen(bindung, pfade)
        except ValueError as e:
            raise Meldung("msg.course.assignment", str(e)) from e
        vorlagen = json.loads(profile.VORLAGE.read_bytes())["profile"]
        p = deepcopy(alt if alt else vorlagen[q.ablauf])
        p["titel"] = q.titel.strip()
        p["darstellung"].update(ablauf=q.ablauf, lernpfad=bindung)
        if admin:
            # Stufe des Kurses (Teil 4a-C C8): Wechsel nur bei wissenschaft, sonst genau eine Stufe ohne Schalter;
            # darstellung.modus gilt nicht mehr (D1)
            p["darstellung"].pop("modus", None)
            p["darstellung"].update(wechsel=q.ablauf == "wissenschaft")
            p["unterricht"]["projekte"] = [q.projekt]
            p["rechte"] = [r for r, an in (("szenarien_bearbeiten", q.kartieren), ("rechnen", q.planen)) if an]
            if q.lernpfad == "mikroklima_messen_modellieren":
                p["unterricht"].update(auswertungen=["ofl", "luft", "schatten"], wetter=None)
                p["rechnung"]["veraenderbar"] = None
        konten = daten.get("zugaenge", {})
        leitung = konten.get(q.leitung) if admin and q.leitung else None
        if admin and q.leitung and (not leitung or not leitung["aktiv"] or leitung.get("gast")
                                  or not any(za.szenario_sichtbar(daten, leitung, q.projekt, sz)
                                             for sz in sp.szenarien(q.projekt))):
            raise Meldung("msg.course.teacher_scope", "Die gewählte Kursleitung braucht Zugang zum Kursprojekt")
        if admin and q.leitung and q.leitung == q.zugang:
            raise Meldung("msg.course.accounts_distinct", "Kursleitung und Lernzugang müssen getrennte Zugänge sein")
        if not admin and (q.leitung or q.zugang):
            raise profile.Verbotenmeldung("msg.course.forbidden", "Zugänge werden durch die Administration zugewiesen")
        konten_pruefen = [z for z in konten.values() if z["nutzervorlage"] == kurs_id and z.get("aktiv")]
        if admin and q.zugang in konten and konten[q.zugang] not in konten_pruefen:
            konten_pruefen.append(konten[q.zugang])
        if admin and q.zugang and q.zugang not in konten:
            raise Meldung("msg.course.account_scope", "Der gewählte Lernzugang hat keinen Zugriff auf das Kursprojekt")
        fehler = _lernpaar_fehler(q.projekt, q.basis, q.massnahme)
        darf_kartieren = darf_planen = True
        for z in konten_pruefen:
            zu = za.zuordnung(daten, z, p, [q.projekt], sp.szenarien)
            if q.projekt not in zu["projekte"] or not z.get("aktiv"):
                raise Meldung("msg.course.account_scope", "Der gewählte Lernzugang hat keinen Zugriff auf das Kursprojekt")
            rolle = zu["rollen"][q.projekt]
            # Mitglieder legen eigene Varianten an und rechnen sie (Schritt 4, 4b-1); vorher nur die Leitung
            konto_planen = not zu["gast"] and rolle in ("leitung", "mitglied")
            darf_planen &= konto_planen
            darf_kartieren &= konto_planen or bool(zu["szenarien"][q.projekt]["bearbeitbar"])
            fehler = fehler or _lernpaar_fehler(q.projekt, q.basis, q.massnahme, nutzerakteur(zu), daten)
        regel = lernpfade.PFADREGELN.get(q.lernpfad, {})
        if regel.get("mitglieder"):
            # Lernzugänge nur als Mitglieder des Kursprojekts (4b-2 Punkt 5): sofort mit Grund, nichts gespeichert
            ohne = sorted(z["login"] for z in konten_pruefen if za.rolle(daten, z, q.projekt) != "mitglied")
            if ohne:
                raise Meldung("msg.course.learner_not_member",
                              "Lernzugänge müssen Mitglieder des Kursprojekts sein: " + ", ".join(ohne),
                              accounts=", ".join(ohne))
        if regel.get("plan_freigegeben") and not fehler:
            # Ist-Lauf aus dem Ist, Plan aus einer für das Projekt freigegebenen Variante (4b-2 Punkt 5)
            ist, plan = _lernfall(q.basis), _lernfall(q.massnahme)
            if ist and ist.get("szenario_name") != "ist":
                fehler = "baseline_not_ist"
            elif plan and not daten.get("szenarioeigentum", {}).get(
                    q.projekt + "/" + str(plan.get("szenario_name")), {}).get("freigegeben"):
                fehler = "plan_not_shared"
        befund = unterricht.hinweise(p, lernpfade.wirksam(pfade[q.lernpfad], bindung), paar_fehler=fehler,
                                    beobachtungen=bool(beobachtungen.katalog(_beobachtungsordner(q.projekt))),
                                    darf_kartieren=darf_kartieren, darf_planen=darf_planen)
        if q.pruefen or fehler:
            return {"gespeichert": False, "hinweise": befund, "fehler": fehler, "revision": _revision(konfig)}
        konfig["profile"][kurs_id] = p
        if admin and q.leitung:
            konfig.setdefault("kursleitungen", {})[kurs_id] = leitung["id"]
        elif admin:
            konfig.get("kursleitungen", {}).pop(kurs_id, None)
        neu = speicher.speichern(konfig, q.revision)
        if admin and q.zugang:
            benutzer_speicher().verwalten("zugang_aendern", {"login": q.zugang, "nutzervorlage": kurs_id},
                                         neu["profile"], _revision(daten))
        return {"gespeichert": True, "id": kurs_id, "hinweise": befund, "fehler": None, "revision": _revision(neu)}
    return _fehler(speichern)


@app.get("/api/admin/lernpfad")
def admin_lernpfad(profil: str):
    d = profil_speicher().lesen()
    p = d["profile"].get(profil)
    if p is None:
        raise HTTPException(404, "Unknown profile")
    return _lernkurs(d, p)


class LernpfadSpeichern(BaseModel):
    id: str
    inhalt: dict
    revision: str


@app.post("/api/admin/lernpfad")
def admin_lernpfad_speichern(q: LernpfadSpeichern):
    if q.id in lernpfade.vorlagen():
        raise profile.Konfliktmeldung("msg.learning.template_copy", "Kopiere die Vorlage, um sie zu bearbeiten.")
    speicher = profil_speicher()
    try:
        lernpfade.pruefen({q.id: q.inhalt})
        d = speicher.lesen()
        d.setdefault("lernpfade", {})[q.id] = q.inhalt
        d = speicher.speichern(d, q.revision)
    except Meldung:
        raise
    except ValueError as e:
        raise Meldung("msg.learning.invalid_path", str(e)) from e
    return {"lernpfade": d["lernpfade"], "revision": _revision(d)}


@app.get("/api/admin/lernpfad/paar")
def admin_lernpaar(projekt: str, basis: str, massnahme: str):
    return {"fehler": _lernpaar_fehler(projekt, basis, massnahme)}


class LernpfadZugang(BaseModel):
    profil: str
    login: str


@app.post("/api/admin/lernpfad/zugang")
def admin_lernpfad_zugang(q: LernpfadZugang):
    """Evaluate the selected profile against the account's existing grants (login in the body, not in the URL)."""
    profil, login = q.profil, q.login
    konfig, daten = profil_speicher().lesen(), benutzer_speicher().lesen()
    p = konfig["profile"].get(profil)
    z = daten["zugaenge"].get(login)
    if p is None or z is None or not z["aktiv"]:
        raise HTTPException(404, "Unknown profile or active account")
    zu = za.zuordnung(daten, {**z, "nutzervorlage": profil}, p,
                      [site["id"] for site in sp.standorte()], sp.szenarien)
    kurs = _lernkurs(konfig, zu["profil"], zu["projekte"], nutzerakteur(zu), daten)
    return {"fehler": kurs["fehler"] if kurs else "no_assignment"}


@app.post("/api/admin/profile")
def admin_profile_speichern(q: ProfilSpeichern):
    try:
        speicher = profil_speicher()
        try:
            neu = profile.pruefe(q.konfiguration)
        except profile.Strukturfehler as e:
            raise Meldung("msg.teaching_profile.save_request_invalid", "Gesendetes Unterrichtsprofil ist ungültig",
                          nur_protokoll={"diagnostic_detail": str(e)}) from e
        alt = speicher.lesen()["profile"]
        entfernt = set(alt) - set(neu["profile"])
        benutzt = {z["nutzervorlage"] for z in benutzer_speicher().lesen()["zugaenge"].values()} if entfernt else set()
        if weg := sorted(benutzt & entfernt):
            # Eine Rolle wird nur ohne Nutzer entfernt (Schritt 2).
            raise Meldung("msg.teaching_profile.role_in_use", "Die Rolle hat noch Nutzer", profiles=", ".join(weg))
        for id, p in neu["profile"].items():
            lernkurs = p["darstellung"].get("lernpfad")
            if not lernkurs or lernkurs == alt.get(id, {}).get("darstellung", {}).get("lernpfad"):
                continue
            projekt = lernkurs["projekt"]
            sp._sid(projekt)
            if not profile.auswahl(p, "projekte", projekt):
                raise ValueError(f"Learning project is not permitted by profile {id}")
            fehler = _lernpaar_fehler(projekt, lernkurs["basis"], lernkurs["massnahme"])
            if fehler:
                raise ValueError(f"Learning path for {id}: {fehler}")
        d = speicher.speichern(neu, q.revision)
    except Meldung:
        raise
    except profile.Konflikt as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except (ValueError, TypeError, OSError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    sp.protokolliere("unterrichtsprofil_gespeichert", profile=len(d["profile"]))
    return {"konfiguration": d, "revision": _revision(d), "datei": str(profil_speicher().datei)}


@app.get("/api/profil")
def unterrichtsprofil(request: Request):
    d = _fehler(profil_speicher().lesen)
    admin = profile.ist_admin(request.cookies.get(profile.COOKIE)) and not getattr(request.state, "ansicht_als", None)
    zuordnung = nutzerprofil(request) if not admin else None
    besuch = None
    if zuordnung and not zuordnung.get("ansicht_als"):
        # Besuchskennung nur aus der Kopfzeile, nie aus der Query: Die URL steht im Zugriffsprotokoll und im Journal
        # des Tunnels (Nacharbeit 13.12.2026).
        wunsch = request.headers.get("x-kc-besuch", "")[:64]
        besuch = kontakte.gesehen(history_datei(), zuordnung["kennung"], zuordnung["projekte"], wunsch, neu=wunsch == "neu")
    # Schritt B (DECISIONS 13.12.2026): Der Admin ohne „Ansicht als“ hat kein Profil; Rechenvorgaben aus RECHNUNG.
    p = zuordnung["profil"] if zuordnung else None
    lerninhalt = _lernkurs(d, p, zuordnung["projekte"] if zuordnung else None) if p else None
    if lerninhalt:
        p = {**p, "darstellung": {k: v for k, v in p["darstellung"].items() if k != "lernpfad"}}
    login = zuordnung["kennung"] if zuordnung else None
    return {"id": zuordnung["id"] if zuordnung else None,
            "revision": zuordnung["revision"] if zuordnung else _revision(d), "admin": admin, "profil": p,
            "kursprojekte": [] if admin or not zuordnung else sorted({
                kurs["projekt"] for k, v in d.get("kursleitungen", {}).items()
                if v == zuordnung.get("zugangs_id")
                and (kurs := d["profile"][k]["darstellung"].get("lernpfad"))
                and kurs["projekt"] in zuordnung["projekte"]
            }),
            "lernpfad": lerninhalt,
            "rechnung": profile.rechenwerte(p) if p else dict(profile.RECHNUNG), "szenarioschutz": 1,
            "leerprojekt": {"min_m": LEERPROJEKT_MIN_M, "max_m": LEERPROJEKT_MAX_M}
            if leerprojekt_erlaubt(admin, p, zuordnung) else None,
            "palm_bearbeiten": palm_bearbeiten(request),
            "stufe": profile.stufe(p), "stufen": profile.stufen(p),    # Teil 4a-C: höchste und wählbare Stufen
            "opendata_import": opendata_erlaubt(admin, p, zuordnung),
            "modell": za.VERSION if zuordnung else None,
            "gast": bool(zuordnung and zuordnung.get("gast")),
            "ansicht_als": zuordnung["kennung"] if zuordnung and zuordnung.get("ansicht_als") else None,
            "rollen": zuordnung.get("rollen") if zuordnung else None,
            "arbeitsuebersicht": bool(zuordnung),
            "konto": bool(zuordnung and zuordnung.get("konto")),
            "login": login,
            "alias": zuordnung.get("alias") if zuordnung else None,
            "szenarien": zuordnung["szenarien"] if zuordnung else None,
            "variantenstand": zuordnung["variantenstand"] if zuordnung else None,
            "besuch": besuch, "start": {"projekt": zuordnung["projekt"], "szenario": zuordnung["startszenario"],
                      "projekte": zuordnung["projekte"]} if zuordnung else None}


@app.get("/api/admin/programmstand")
def admin_programmstand():
    """Programmstand von Webserver und Warteschlange gegen die Dateien (programmstand.lage); nur Admins (Pfad
    /api/admin/). Hinweise für die Laufverwaltung: server_old, queue_old."""
    return _fehler(lambda: programmstand.lage(_PROGRAMMSTAND, ws.ordner(sp.k)))


@app.get("/api/health")
def health():
    return {"ok": True, "version": VERSION, "daten": str(sp.daten), "pakete": str(sp.k.pakete), "jobs": str(sp.k.jobs),
            "palmrun": sp.k.palmrun or None}


@app.get("/api/katalog")
def katalog(sprache: Oberflaechensprache = "de"):
    k = sp.katalog
    return {"version": k["katalog_version"],
            "materialien": [{"code": int(c), "name": m["name"], "palm": m.get("palm_name"),
                             "wasser": "water_type" in m["palm"],
                             "bezeichnung": wertelisten.materialname(m["name"], sprache)}
                            for c, m in k["materialien"].items()],
            "boden_typen": PALM_BODENTYPEN,
            "dichten": [d for d in k["kronendichte_lad_m2_m3"] if d != "hinweis"]}


@app.get("/api/gattungen")
def gattungen(sprache: Oberflaechensprache = "de"):
    """PALM-Baumgattungen (palm_csd tree_defaults) mit Vorgaben; Projektwerte markiert."""
    def lesen():
        from klimacheck_core.palm_baum import aufgeloest
        aus = []
        namen = _baumnamen()
        for g in sp.gattungen():
            w, _ = aufgeloest({"gattung": g["gattung"]})
            aus.append(dict(g, deutsch=namen.get(g["gattung"]), bezeichnung=wertelisten.baumname(g["gattung"], sprache),
                            hoehe_m=w["hoehe"], kronendurchmesser_m=w["kronendurchmesser"],
                            form=w["form"], lai_sommer=w["lai"]))
        return sorted(aus, key=lambda g: g["gattung"])
    return _fehler(lesen)


class ProjektArchiv(BaseModel):
    projekt: str
    archiviert: StrictBool


def _mit_projektarchiv(standorte):
    archiv = sp.projektarchiv()
    return [{**ort, "archiviert": ort["id"] in archiv} for ort in standorte]


@app.get("/api/admin/projektarchiv")
def admin_projektarchiv():
    return _fehler(lambda: _mit_projektarchiv(sp.standorte()))


@app.post("/api/admin/projektarchiv")
def admin_projekt_archivieren(q: ProjektArchiv):
    def speichern():
        sp.projekt_archivieren(q.projekt, q.archiviert)
        return _mit_projektarchiv(sp.standorte())
    return _fehler(speichern)


@app.get("/api/standorte")
def standorte():
    sichtbar = _sichtbar(sp.standorte(), "projekte", "id")
    liste = _fehler(lambda: _mit_projektarchiv(sichtbar))
    d = profile.ORDNUNG.get() or {}
    a = profile.AKTEUR.get() or {}
    if not a.get("admin") and d and (z := za.nach_id(d, a.get("id"))):
        art = {"leitung": "leitung", "mitglied": "mitglied", "geteilt": "geteilt"}
        return [{**p, "bereich": art.get(za.rolle(d, z, p["id"]), "geteilt")} for p in liste]
    return liste


class NeuerArbeitsraum(BaseModel):
    standort: str
    titel: str


@app.post("/api/arbeitsraum")
def arbeitsraum_anlegen(q: NeuerArbeitsraum, request: Request):
    z = getattr(request.state, "nutzerprofil", None)
    detail = "Zugang mit Modellierungsrecht erforderlich"
    if not z:
        raise za.KeinZugang("msg.access.user_access_required", detail)
    if not profile.hat(z["profil"], "szenarien_bearbeiten"):
        raise profile.rechtmeldung("szenarien_bearbeiten", detail)
    return projekt_als_kopie(z, q)


def projekt_als_kopie(z, q):
    """Zugangsmodell 3: eigenes Projekt als Kopie des Ist eines geteilten oder selbst geleiteten Projekts.
    Das neue Projekt teilt Basismodell, Pläne und Klima des Standorts der Vorlage; Varianten und Läufe sind eigen."""
    import re
    titel = q.titel.strip()
    if not 1 <= len(titel) <= 100 or any(ord(c) < 32 for c in titel):
        raise Meldung("msg.access.project_title_invalid", "Titel: 1–100 Zeichen ohne Steuerzeichen", max_length=100)
    if z.get("gast") or z.get("ansicht_als") or z["rollen"].get(q.standort) not in ("geteilt", "leitung"):
        raise za.KeinZugang("msg.access.template_not_permitted", "Diese Vorlage ist für den Zugang nicht freigegeben")
    stamm = re.sub(r"[^a-z0-9]+", "_", titel.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})))
    stamm = stamm.strip("_")[:17] or "projekt"

    def anlegen():
        with sp._sperre:
            for _ in range(20):
                sid = f"{stamm}_{uuid.uuid4().hex[:6]}"
                if not sp._projekt(sid).exists():
                    break
            else:
                raise Meldung("msg.access.project_id_generation_failed", "Projektkennung nicht frei. Bitte erneut versuchen.")
            benutzer_speicher().projekt_registrieren(nutzerakteur(z), sid, q.standort, titel)
            sp.projekt_anlegen(sid, q.standort, titel)
        sp.protokolliere("projekt_kopiert", projekt=sid, vorlage=q.standort)
        return {"id": sid}
    return _fehler(anlegen)


@app.get("/api/meine-arbeit")
def meine_arbeit(request: Request):
    z = getattr(request.state, "nutzerprofil", None)
    if not z:
        raise za.KeinZugang("msg.access.user_access_required", "Persönlicher Zugang oder Gruppenzugang erforderlich")
    d = profile.ORDNUNG.get() or {}
    from .pipeline import lauftitel
    eigene_projekte = set(z["projekte"])
    raeume = {p["id"]: {"id": p["id"], "name": p.get("name") or p["id"],
                        "szenarien": [], "laeufe": []} for p in standorte() if p["id"] in eigene_projekte}
    for s, e in d.get("szenarioeigentum", {}).items():
        sid, name = s.split("/", 1)
        if (sid in raeume and e["ersteller_id"] == z["zugangs_id"] and not e["archiviert"]
                and name in z["szenarien"][sid]["sichtbar"]):
            raeume[sid]["szenarien"].append(name)
    for fall, e in d.get("laufordnung", {}).items():
        if e["ersteller_id"] != z["zugangs_id"] or e["archiviert"]:
            continue
        try:
            sid, sz = fall_zuordnung(fall)
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if sid not in raeume:
            continue
        job = sp.k.jobs / fall
        rezept = (job / f"{fall}_rezept.json").is_file()
        meta = job / f"{fall}_fall.json"
        try:
            m = json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {}
            if not isinstance(m, dict):
                m = {}
        except (OSError, ValueError):
            m = {}
        ergebnis = (job / "FERTIG").is_file() or sp._teilausgabe(job, fall)
        ergebniszip = bool(m and (lieferung.ziel_ordner(sp.daten, job, fall) / "ablage.json").is_file())
        # Code; die Oberfläche setzt ui.my_work.stand.<code> ein (Prüfbogen 9, H2)
        stand = ("fertig" if (job / "FERTIG").is_file()
                 else "teilausgabe" if ergebnis
                 else "abgebrochen" if (job / "ABGEBROCHEN").is_file()
                 else "eingereiht" if (ws.status(job) or {}).get("zustand") == ws.WARTEND
                 else "im_batch" if (job / "BATCH").is_file() and not m
                 else "gebaut" if m else "rezept" if rezept else "ohne_eingaben")
        raeume[sid]["laeufe"].append({"fall": fall, "szenario": sz, "stand": stand, "rezept": rezept,
                                      "ergebnis": ergebnis, "ergebniszip": ergebniszip,
                                      "titel": lauftitel(raeume[sid]["name"], sz, m.get("modus"), m.get("ensemble"))})
    return {"raeume": list(raeume.values())}


@app.get("/api/zustand")
def zustand(standort: str, szenario: str = "ist"):
    return _fehler(lambda: sp.zustand(standort, szenario))


class NeuesSzenario(BaseModel):
    standort: str
    name: str
    kopie_von: str = "ist"
    typ: str
    tags: list[str]
    version: str | None = None
    titel: str | None = None              # Anzeigename (Stufe Einfach, 4b-1b); die Kennung ist name


@app.post("/api/szenario")
def szenario_neu(q: NeuesSzenario, request: Request):
    return _fehler(lambda: szenario_anlegen_antwort(request, q.standort, q.name,
                         lambda: sp.neues_szenario(q.standort, q.name, q.kopie_von, q.titel) if q.version is None else
                         sp.szenario_import(q.standort, q.name, sp.szenario_version(q.standort, q.kopie_von, q.version),
                                            kopie_von=q.kopie_von, vorlagenversion=q.version), typ=q.typ, tags=q.tags))


@app.delete("/api/szenario")
def szenario_loeschen(standort: str, szenario: str, request: Request):
    return _sprachmeldung(request, "msg.scenario.delete_archives_instead", 403,
                          detail="Szenarien werden archiviert; Originaldateien bleiben erhalten")


class SzenarioArchiv(BaseModel):
    standort: str
    szenario: str
    archiviert: StrictBool = True


@app.post("/api/szenario/archiv")
def szenario_archiv(q: SzenarioArchiv):
    def ordnen():
        if q.szenario == "ist":
            raise Meldung("msg.scenario.baseline_not_archivable", "Ist bleibt als Referenz erhalten")
        sp.szenario(q.standort, q.szenario)
        benutzer_speicher().archivieren(profile.AKTEUR.get(), "szenarioeigentum", q.standort+"/"+q.szenario, q.archiviert)
        return {"archiviert": q.archiviert}
    return _fehler(ordnen)


class SzenarioFreigabe(BaseModel):
    standort: str
    szenario: str
    freigegeben: StrictBool


@app.post("/api/szenario/freigabe")
def szenario_freigabe(q: SzenarioFreigabe):
    """Variante für das Projekt freigeben oder zurücknehmen (Schritt 4, creu 26.12.2026): Ersteller oder
    Projektleitung (benutzer.szenario_freigeben); Mitglieder sehen und kopieren sie dann, ändern sie nie."""
    def freigeben():
        sp.szenario(q.standort, q.szenario)
        benutzer_speicher().szenario_freigeben(profile.AKTEUR.get() or {"id": "admin", "kennung": "Admin", "admin": True},
                                               q.standort, q.szenario, q.freigegeben)
        return {"freigegeben": q.freigegeben}
    return _fehler(freigeben)


class Massnahme(BaseModel):
    standort: str
    szenario: str
    massnahme: dict
    dom_radius_m: float | None = None
    baum_index: StrictInt | None = None
    baum_vorher: dict | None = None
    materialauswahl: dict | None = None
    gebaeude_vorher: str | None = None


def _erfassungstexte(e: dict | None, request: Request) -> list[str]:
    """Hinweise nach dem Speichern einer Maßnahme als Texte in der Sprache der Oberfläche."""
    if not e:
        return []
    sprache = _sprache_aus_cookie(request)
    texte = [sprachmodul.meldungstext(h["code"], h["params"], sprache) for h in e.get("hinweise", [])]
    for schluessel, code in (("stammzellen_behalten", "ui.map.stem_cells_kept"),
                             ("dachbaeume_entfernt", "ui.map.roof_trees_removed")):
        if e.get(schluessel):
            texte.append(sprachmodul.text(code, {"count": e[schluessel]}, sprache))
    return texte


def _hoehengrenzen(sid: str) -> dict | None:
    """Höchsthöhen des Projekts, wenn sie für diesen Zugang gelten (zugaenge.hoehengrenze_gilt), sonst None."""
    return za.hoehengrenzen_aktuell(sid)


@app.post("/api/massnahme")
def massnahme(q: Massnahme, request: Request):
    def speichern():
        hoehen = _hoehengrenzen(q.standort)     # beim Setzen und Ändern geprüft, nicht erst beim Rechnen
        if q.dom_radius_m is None:
            erg = sp.massnahme(q.standort, q.szenario, q.massnahme, baum_index=q.baum_index, baum_vorher=q.baum_vorher,
                               materialauswahl=q.materialauswahl, gebaeude_vorher=q.gebaeude_vorher, hoehen=hoehen)
        else:
            p = profile.AKTUELL.get()
            if p is not None and p["unterricht"]["baumvorlagen"] is not None and not p["unterricht"].get("baumparameter_frei"):
                raise profile.Verbotenmeldung("msg.teaching_profile.tree_not_permitted",
                                              "Baumparameter sind im Unterrichtsprofil festgelegt")
            erg = sp.massnahme(q.standort, q.szenario, q.massnahme, dom_radius_m=q.dom_radius_m, hoehen=hoehen)
        # Hinweise der Erfassung (behaltene Stammzellen, entfernte Dachbäume, Belag ohne Angabe), creu 28.12.2026
        return {**sp.zustand(q.standort, q.szenario), "erfassung": _erfassungstexte(erg.get("erfassung"), request)}
    return _fehler(speichern)


class Ziel(BaseModel):
    standort: str
    szenario: str


class Quellzuweisung(Ziel):
    ebene: str
    kennung: str
    art: Literal["belag", "bodenprofil", "baum"]


@app.post("/api/szenario/quellzuweisung_aufheben")
def quellzuweisung_aufheben(q: Quellzuweisung):
    def speichern():
        sp.quellzuweisung_aufheben(q.standort, q.szenario, q.ebene, q.kennung, q.art)
        return sp.zustand(q.standort, q.szenario)
    return _fehler(speichern)


@app.post('/api/szenario/kartierung_bestaetigen')
def kartierung_bestaetigen(q: Ziel):
    def speichern():
        sp.kartierung_bestaetigen(q.standort, q.szenario)
        return sp.zustand(q.standort, q.szenario)
    return _fehler(speichern)


@app.post("/api/rueckgaengig")
def rueckgaengig(q: Ziel):
    return _fehler(lambda: (sp.rueckgaengig(q.standort, q.szenario), sp.zustand(q.standort, q.szenario))[1])


@app.get("/api/antriebe")
def antriebe():
    return _sichtbar(_fehler(sp.antriebe), "wetter", "name")


class Antrieb(BaseModel):
    name: str
    werte: dict


@app.post("/api/antrieb")
def antrieb_speichern(q: Antrieb, request: Request):
    """Gemeinsame Wetterprofile speichert nur die Verwaltung (Teil 4a-C, creu 25.12.2026); Zugänge ändern die
    Idealtag-Werte je Fall mit wetter_bearbeiten."""
    if not getattr(request.state, "admin", False):
        raise profile.Verbotenmeldung("msg.forcing.shared_profile_admin_only",
                                      "Gemeinsame Wetterprofile speichert nur die Verwaltung")
    return _fehler(lambda: sp.antrieb_speichern(q.name, q.werte))


@app.post("/api/antrieb/vorschau")
def antrieb_vorschau(q: Antrieb):
    """Stündlicher Tagesgang des Meteo-Profils (core.antrieb, linear zwischen festen Uhrzeiten)."""
    def rechnen():
        from klimacheck_core.antrieb import SimpleForcing, stundenprofile
        # richtung None: Windstille ohne Richtung (W2); Wind über 0 ohne Richtung meldet stundenprofile
        f = SimpleForcing(**{k: (None if v is None and k == "richtung" else float(v)) if not k.startswith("h_")
                             else int(v) for k, v in q.werte.items() if k != "wasser_t"})   # Wasser: nur Fallbau
        p = stundenprofile(f)
        k10 = int(np.argmin(abs(p["z"] - 10.0)))
        return {"stunde": list(range(24)), "t_c": [round(float(x), 2) for x in p["t"]],
                "rh": [round(float(x), 1) for x in p["rh"]], "zi_m": [round(float(x)) for x in p["zi"]],
                "q_gkg": [round(float(x) * 1000, 2) for x in p["qv"][:, 0]],
                "wind_10m": round(float(np.hypot(p["u"][0, k10], p["v"][0, k10])), 2)}
    return _fehler(rechnen)


class Beschreibung(BaseModel):
    standort: str
    szenario: str
    beschreibung: str = ""
    fokus: str = ""


@app.post("/api/szenario/beschreibung")
def szenario_beschreibung(q: Beschreibung):
    return _fehler(lambda: (sp.szenario_beschreiben(q.standort, q.szenario, q.beschreibung, q.fokus),
                            sp.zustand(q.standort, q.szenario))[1])


@app.get("/api/szenario/export")
def szenario_export(standort: str, szenario: str):
    from fastapi.responses import JSONResponse
    d = _fehler(lambda: sp.szenario(standort, szenario))
    return JSONResponse(d, headers={"Content-Disposition": f'attachment; filename="{standort}_{szenario}.json"'})


class Import(BaseModel):
    standort: str
    name: str
    inhalt: dict
    typ: str
    tags: list[str]


@app.post("/api/szenario/import")
def szenario_import(q: Import, request: Request):
    return _fehler(lambda: szenario_anlegen_antwort(request, q.standort, q.name,
                         lambda: sp.szenario_import(q.standort, q.name, q.inhalt), typ=q.typ, tags=q.tags))


@app.get("/api/szenario/versionen")
def szenario_versionen(standort: str, szenario: str):
    return _fehler(lambda: sp.szenario_versionen(standort, szenario))


def _plan_ablage(standort: str) -> Path | None:
    """Pläne gehören zum Basisstandort, auch wenn sie in einer Projektkopie angezeigt werden."""
    sp._sid(standort)
    o = sp.standort_ordner(standort)
    if o.is_dir():
        return o
    if lage_synthetisch(sp.standort(standort)[1]):
        return sp.daten / "gemeinsam" / "standortplaene" / sp.standort_von(standort)
    return None


def _plan_ordner(standort: str) -> Path:
    o = _plan_ablage(standort)
    if o is None:
        raise Meldung("msg.project.site_folder_missing", "Pläne gibt es nur für Standorte im Datenordner",
                      project_id=standort, nur_protokoll={"path": str(sp.standort_ordner(standort))})
    return o


@app.get("/api/plan")
def plan_liste(standort: str):
    """Georeferenzierte Pläne des Projekts (eingaben/planung/*.tif), nur Zeichenvorlage."""
    def liste():
        o = _plan_ablage(standort)
        return {"projekt": o is not None, "plaene": plan.liste(o) if o is not None else [],
                "standort": sp.standort_von(standort)}
    return _fehler(liste)


@app.post("/api/plan")
async def plan_hochladen(standort: str, datei: str, request: Request, bemerkung: str = "",
                          quelle: str = "", stand: str = "", lizenz: str = ""):
    """Georeferenzierte Vorlagen als Binärdaten ablegen."""
    if Path(datei).suffix.lower() == '.gpkg':
        from tempfile import TemporaryDirectory

        def zielprojekt():
            kern, kopf = sp.standort(standort)
            projekt = sp._projekt(sp._sid(standort))
            if not (projekt / 'projekt.json').is_file() or lage_synthetisch(kopf):
                raise Meldung('msg.vector.project_required', 'GeoPackages brauchen ein eigenes Projekt mit realer Kartenlage')
            return projekt, kern

        projekt, kern = _fehler(zielprojekt)
        basis = vektorvorlagen.ordner(projekt)
        basis.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.upload-', dir=basis) as temp:
            quelle_gpkg = Path(temp) / 'upload.gpkg'
            with quelle_gpkg.open('wb') as fh:
                async for block in request.stream():
                    fh.write(block)
            return await run_in_threadpool(
                _fehler, lambda: vektorvorlagen.ablegen(projekt, quelle_gpkg, datei, kern, sp.katalog, quelle, stand, lizenz))
    inhalt = await request.body()

    def ablegen():
        r = plan.ablegen(_plan_ordner(standort), sp.standort(standort)[0], datei, inhalt, bemerkung)
        sp.protokolliere("plan_abgelegt", standort=standort, plan=r["name"], neu=r["neu"],
                         ueberdeckung=round(r["ueberdeckung"], 3))
        return r
    return _fehler(ablegen)


@app.get("/api/plan/bild")
def plan_bild(standort: str, name: str, p: int = 0):
    """Plan als PNG im Modellgitter des Standorts (wie die Karte: Spalten × Zeilen, Modell-Nord oben)."""
    def lesen():
        o = _plan_ordner(standort)
        try:
            pfad = plan.pfad(o, name)
        except FileNotFoundError as e:
            raise Meldung("msg.plan.plan_not_found", str(e), plan_name=name) from e
        return plan.bild(sp.standort(standort)[0], pfad, p or None)

    return Response(_fehler(lesen), media_type="image/png")


@app.get("/api/plan/luftbild")
def plan_luftbild(standort: str):
    """Luftbildausschnitt für ein Standortgitter mit realer Lage."""
    s, kopf = _fehler(lambda: sp.standort(standort))
    if lage_synthetisch(kopf):
        return Response(status_code=404)
    try:
        bild, land = plan.luftbild(s)
    except plan.KeinLuftbild:
        return Response(status_code=404)
    except plan.LuftbildNichtErreichbar:
        return Response(status_code=502)
    return Response(bild, media_type="image/png", headers={"X-KlimaCheck-Luftbild": land})


class NeuesProjekt(BaseModel):
    name: str
    standort: str
    titel: str = ""
    kuerzel: str = ""          # Projektkürzel für Laufnamen; leer: Vorschlag aus dem Titel (creu 29.12.2026)


@app.post("/api/projekt")
def projekt_neu(q: NeuesProjekt):
    """Neues Projekt am Standort von q.standort (docs/ablage.md, Standort und Projekt)."""
    def anlegen():
        with sp._sperre:
            sp.projekt_anlegen(q.name, q.standort, q.titel, q.kuerzel or None)
        return {"standorte": sp.standorte(), "id": q.name}
    return _fehler(anlegen)


def leerprojekt_erlaubt(admin, p, z):
    if admin:
        return True
    if not profile.hat(p, "szenarien_bearbeiten"):
        return False
    if z is None:
        return False
    return z.get("modell") == za.VERSION and not (z.get("gast") or z.get("ansicht_als"))


def opendata_erlaubt(admin, p, z):
    return admin or (profile.hat(p, "projekte_verwalten") and leerprojekt_erlaubt(admin, p, z))


class Leerprojekt(BaseModel):
    name: str
    titel: str
    breite: float
    laenge: float
    breite_m: StrictInt
    laenge_m: StrictInt
    kuerzel: str = ""          # wie NeuesProjekt


@app.post("/api/projekt/leer")
def projekt_leer(q: Leerprojekt, request: Request):
    akteur = profile.AKTEUR.get()
    z = getattr(request.state, "nutzerprofil", None)
    if not akteur or not leerprojekt_erlaubt(akteur["admin"], profile.AKTUELL.get(), z):
        raise profile.rechtmeldung("szenarien_bearbeiten", "Ein Leerprojekt braucht einen Modellierungszugang")

    def registrieren(ablegen):
        benutzer_speicher().leerprojekt_registrieren(akteur, q.name, q.titel.strip(), ablegen)

    _fehler(lambda: sp.leerprojekt_anlegen(q.name, q.titel, q.breite, q.laenge, q.breite_m, q.laenge_m,
                                          registrieren if z else None, kuerzel=q.kuerzel or None))
    return {"id": q.name}


class OpenDataProjekt(Leerprojekt):
    land: Literal["HE", "NRW"]


@app.post("/api/projekt/opendata", status_code=202)
def projekt_opendata(q: OpenDataProjekt, request: Request):
    akteur = profile.AKTEUR.get()
    z = getattr(request.state, "nutzerprofil", None)
    if not akteur or not opendata_erlaubt(akteur["admin"], profile.AKTUELL.get(), z):
        raise profile.rechtmeldung("projekte_verwalten", "OpenData-Import erfordert Projektverwaltung")

    def registrieren(ablegen):
        benutzer_speicher().leerprojekt_registrieren(akteur, q.name, q.titel.strip(), ablegen)

    return {"auftrag": _fehler(lambda: open_importe.starten(sp, q, akteur, registrieren if z else None))}


@app.get("/api/projekt/opendata")
def projekt_opendata_status(auftrag: str):
    eintrag = open_importe.status(auftrag, profile.AKTEUR.get())
    if eintrag is None:
        raise HTTPException(404)
    return eintrag


@app.get("/api/projekt/domkronenkreis")
def projekt_domkronenkreis(standort: str, szenario: str, x: float, y: float, radius_m: float):
    return _fehler(lambda: sp.dom_kronenkreis(standort, szenario, x, y, radius_m))


@app.get("/api/projekt/quellobjekte")
def projekt_quellobjekte(standort: str):
    def laden():
        kern, _ = sp.standort(standort)
        gpkg = opendata.kartierung(sp.standort_ordner(standort))
        quellen = opendata.quellobjekte(gpkg, kern) if gpkg else {}
        return {**quellen, **vektorvorlagen.vorlagen(sp._projekt(standort))}
    return _fehler(laden)


@app.get("/api/projekt/kopie")
def projektkopie_export(standort: str, request: Request):
    from . import projektkopie
    from starlette.background import BackgroundTask

    sid = sp._sid(standort)
    z = getattr(request.state, "nutzerprofil", None)
    akteur = profile.AKTEUR.get() or {}
    if z and not akteur.get("admin") and z.get("rollen", {}).get(sid) != "leitung":
        raise profile.Verbotenmeldung("msg.access.model_package_lead_only",
                                      "Nur die Projektleitung kann das Modellpaket exportieren")
    basis = sp.standort_von(sid)
    basisquellen = bool(akteur.get("admin") or not z or z.get("rollen", {}).get(basis) == "leitung")
    ordnung = benutzer_speicher().lesen()
    pfad = _fehler(lambda: projektkopie.exportieren(sp, sid, ordnung.get("szenarioeigentum"),
                                                  basisquellen=basisquellen))
    return FileResponse(pfad, media_type="application/zip", filename=f"{sid}_projektkopie.zip",
                        background=BackgroundTask(pfad.unlink))


@app.post("/api/projekt/import")
async def projektkopie_import(name: str, request: Request, titel: str = ""):
    from . import projektkopie
    from tempfile import TemporaryDirectory

    akteur = profile.AKTEUR.get()
    z = getattr(request.state, "nutzerprofil", None)
    if not akteur or not leerprojekt_erlaubt(akteur["admin"], profile.AKTUELL.get(), z):
        raise profile.rechtmeldung("szenarien_bearbeiten", "Eine Projektkopie braucht einen Modellierungszugang")

    def registrieren(titel, szenarien, ablegen):
        benutzer_speicher().projektkopie_registrieren(akteur, name, titel, szenarien, ablegen)

    with TemporaryDirectory(prefix="klimacheck-projektupload-") as temp:
        pfad = Path(temp) / "projekt.zip"
        with pfad.open("wb") as f:
            async for block in request.stream():
                f.write(block)
        return await run_in_threadpool(_fehler, lambda: projektkopie.importieren(sp, pfad, name, titel, registrieren))


@app.get('/api/projekt/modellpaket')
def projekt_modellpaket(standort: str, szenario: str, request: Request):
    from klimacheck_core.ablage import sha256
    from starlette.background import BackgroundTask

    sid = sp._sid(standort)
    z = getattr(request.state, 'nutzerprofil', None)
    akteur = profile.AKTEUR.get() or {}
    if z and not akteur.get('admin') and z.get('rollen', {}).get(sid) != 'leitung':
        raise profile.Verbotenmeldung('msg.access.model_package_lead_only',
                                      'Nur die Projektleitung kann das Modellpaket exportieren')
    basis = sp.standort_von(sid)
    basis_eigen = bool(akteur.get('admin') or not z or z.get('rollen', {}).get(basis) == 'leitung')
    pfad = _fehler(lambda: lieferung.modellpaket_zip(sp, sid, szenario, quellen_des_basisstandorts=basis_eigen))
    return FileResponse(pfad, media_type='application/zip', filename=f'{sid}_{szenario}_modellpaket.zip',
                        headers={'X-SHA256': sha256(pfad)}, background=BackgroundTask(pfad.unlink))


@app.get("/api/projekt/kartenkontext")
def projekt_kartenkontext(standort: str):
    def laden():
        _, kopf = sp.standort(standort)
        return opendata.kartenkontext(sp.paket_ordner(standort), kopf)
    return _fehler(laden)


@app.get("/api/befehle")
def befehle(n: int = 50, standort: str | None = None):
    """Über die Oberfläche ausgeführte Kommandozeilenbefehle (Protokolleinträge mit Feld befehle)."""
    return _sichtbar(sp.befehle_lesen(n, standort), "projekte", "standort")


@app.get("/api/protokoll")
def protokoll(n: int = 100, standort: str | None = None):
    return _sichtbar(sp.protokoll_lesen(n, standort), "projekte", "standort")


@app.get("/api/lauf/log")
def lauf_log(fall: str, datei: str = "palmrun.log", zeilen: int = 200, sprache: Oberflaechensprache = "de"):
    daten = _fehler(lambda: sp.lauf_log(fall, datei, zeilen))
    if datei == "starten.log" and SPEICHERHINWEIS in daten["zeilen"]:
        text = sprachmodul.text("ui.runs.memory_below_reserve", sprache=sprache)
        daten["zeilen"] = [text if zeile == SPEICHERHINWEIS else zeile for zeile in daten["zeilen"]]
    return daten


@app.get("/api/belegt")
def belegt():
    laeufe = sp.aktive_laeufe()
    p = profile.AKTUELL.get()
    if profile.PROJEKTE.get() is not None or profile.SZENARIEN.get() is not None or (p is not None and p["unterricht"]["projekte"] is not None):
        import json
        sichtbar = []
        for fall in laeufe:
            f = sp.k.jobs / fall / f"{fall}_fall.json"
            if f.exists():
                meta = json.loads(f.read_text())
                if profile.auswahl(p, "projekte", meta.get("standort_id")) and lauf_erlaubt(fall):
                    sichtbar.append(fall)
        laeufe = sichtbar
    return {"laeufe": laeufe}


@app.get("/werkzeuge")
def werkzeuge_seite():
    return FileResponse(STATIC / "werkzeuge.html", headers={"Cache-Control": "no-store"})


@app.get("/api/werkzeuge")
def werkzeuge_liste(sprache: Oberflaechensprache = "de"):
    return _fehler(lambda: {"gruppen": werkzeuge.werkzeuge(sprache=sprache), "rezepte": werkzeuge.rezepte(),
                            "quelle": "docs/werkzeuge.md"})


@app.get("/api/parameter")
def parameter_erklaert(sprache: Oberflaechensprache = "de"):
    """Erklärungen der Eingabefelder (klimacheck_web/parameter.json)."""
    katalog = json.loads(Path(__file__).with_name("parameter.json").read_text(encoding="utf-8"))
    for feld in katalog["felder"].values():
        schluessel = feld.pop("text_key")
        feld["titel"] = sprachmodul.text(f"{schluessel}.title", sprache=sprache)
        feld["kurz"] = sprachmodul.text(f"{schluessel}.short", sprache=sprache)
        feld["text"] = sprachmodul.text(f"{schluessel}.text", sprache=sprache)
        if feld.get("bild"):                                   # Zeichnung zum Feld (creu 24.12.2026): Alternativtext
            feld["bild_alt"] = sprachmodul.text(f"figure.{Path(feld['bild']).stem}.label_1", sprache=sprache)
    return katalog


@app.get("/api/groessen")
def groessen_katalog(sprache: Oberflaechensprache = "de"):
    """Größenkatalog mit festen Farbskalen (klimacheck_web/groessen.json)."""
    katalog = json.loads(Path(__file__).with_name("groessen.json").read_text(encoding="utf-8"))
    gruppencodes = {"Komfort": "comfort", "Luft": "air", "Oberfläche": "surface",
                   "Strahlung": "radiation", "Energiebilanz": "energy_balance"}
    katalog["gruppen_titel"] = {
        gruppe: sprachmodul.text(f"quantity_group.{gruppencodes[gruppe]}", sprache=sprache)
        for gruppe in katalog["gruppen"]
    }
    for groesse, eintrag in katalog["groessen"].items():
        eintrag["erklaerung"] = sprachmodul.text(f"quantity.{groesse}.explanation", sprache=sprache)
    for thema, eintrag in katalog["themen"].items():
        eintrag["titel"] = sprachmodul.text(f"ui.topic.{thema}.title", sprache=sprache)
        eintrag["text"] = sprachmodul.text(f"ui.topic.{thema}.text", sprache=sprache)
        if ort_key := eintrag.pop("ort_key", None):
            eintrag["ort"] = sprachmodul.text(ort_key, sprache=sprache)
    katalog["vergleichstoleranz_s"] = ergebnisse.VERGLEICHSTOLERANZ_S     # eine Stelle für die Oberfläche (28.12.2026)
    katalog["zeitabstand_lauf_s"] = ergebnisse.MASKE_ZEITABSTAND_S        # innerhalb eines Laufs (N3, 28.12.2026)
    return katalog


@app.get("/api/impressum")
def impressum():
    return _fehler(werkzeuge.impressum)


class Export(BaseModel):
    fall: str
    vergleich: str | None = None
    groessen: list[str] | None = None
    zeit: int | None = None
    orte: list[dict] = []


class ModellExport(BaseModel):
    fall: str
    art: str = "gpkg"


@app.post("/api/modell/export")
def modell_export(q: ModellExport):
    import shutil
    import tempfile
    from starlette.background import BackgroundTask
    from . import modellexport
    def schreiben():
        ordner = Path(tempfile.mkdtemp(prefix="klimacheck-modellexport-"))
        try:
            suffix = ".gpkg" if q.art == "gpkg" else ".nc"
            pfad = modellexport.schreiben(sp, q.fall, q.art, ordner / f"{q.fall}_{q.art}{suffix}")
            sp.protokolliere("modellexport", fall=q.fall, format=q.art)
            return pfad
        except BaseException:
            shutil.rmtree(ordner)
            raise
    pfad = _fehler(schreiben)
    return FileResponse(pfad, media_type="application/octet-stream", filename=pfad.name,
                        background=BackgroundTask(shutil.rmtree, pfad.parent))


@app.post("/api/export")
def export(q: Export, request: Request):
    """Export für QGIS (klimacheck_web.export) in <KC_DATEN>/exporte/…, Rückgabe als ZIP zum Herunterladen."""
    import shutil
    from . import export as ex

    def lesen():
        if len(q.orte) > 20:
            raise Meldung("msg.results.location_count", "höchstens 20 Messpunkte", min_count=0, max_count=20)
        sprache = _sprache_aus_cookie(request)
        ziel = ex.exportieren(sp, sp._fall(q.fall), None, sp._fall(q.vergleich) if q.vergleich else None,
                              q.groessen, q.zeit, q.orte, sprache=sprache)
        zipdatei = shutil.make_archive(str(ziel), "zip", root_dir=ziel)
        sp.protokolliere("export", fall=q.fall, vergleich=q.vergleich, ziel=str(ziel),
                         befehle=[f"python3 -m klimacheck_web.export {q.fall}" + (f" --vergleich {q.vergleich}" if q.vergleich else "")
                                  + f" --ziel {ziel} --sprache {sprache}"])
        return zipdatei
    pfad = _fehler(lesen)
    return FileResponse(pfad, media_type="application/zip", filename=Path(pfad).name,
                        headers={"X-Export-Ordner": str(Path(pfad).with_suffix(""))})


@app.get("/api/lieferung")
def lieferung_stand(fall: str):
    """Was es zu einem Fall herunterzuladen gibt: Ergebnisse (Schicht 2), Rohpaket (Schicht 3)."""
    return _fehler(lambda: lieferung.stand(sp, sp._fall(fall)))


@app.get("/api/lieferung/ergebnisse")
def lieferung_ergebnisse(fall: str):
    import os
    from starlette.background import BackgroundTask
    pfad = _fehler(lambda: lieferung.ergebnisse_zip(sp, sp._fall(fall)))
    sp.protokolliere("heruntergeladen", fall=fall, was="ergebnisse")
    return FileResponse(pfad, media_type="application/zip", filename=f"{fall}_ergebnisse.zip",
                        background=BackgroundTask(os.remove, pfad))


class FallWahl(BaseModel):
    fall: str


@app.post("/api/lieferung/roh")
def lieferung_roh_packen(q: FallWahl):
    """Rohpaket im Hintergrund packen (lauf_paket.py packen), Befehl im Protokoll."""
    def los():
        sp.lokaler_auftrag()
        r = lieferung.roh_packen(sp, sp._fall(q.fall))
        sp.protokolliere("rohpaket", fall=q.fall, befehle=[r["befehl"]])
        return r
    return _fehler(los)


@app.get("/api/lieferung/roh")
def lieferung_roh(fall: str):
    def pfad():
        s = lieferung.stand(sp, sp._fall(fall))["rohpaket"]
        if not s["fertig"]:
            raise Meldung("msg.run.raw_package_not_ready", f"{fall}: Rohpaket noch nicht gepackt", case_id=fall)
        return lieferung.lieferordner(sp) / s["datei"]
    p = _fehler(pfad)
    sp.protokolliere("heruntergeladen", fall=fall, was="rohpaket")
    return FileResponse(p, media_type="application/x-tar", filename=p.name)


@app.get("/api/materialwerte")
def materialwerte():
    """Oberflächenwerte der Katalogbeläge aus der Materialdatenbank für die Erklärung."""
    from klimacheck_core import materialbestand
    from klimacheck_core.standort import lade_katalog
    return materialbestand.oberflaechen(lade_katalog())


def materialien_schreibgrund(request, standort, szenario):
    """Warum der Materialeditor für diesen Zugang nicht schreibt (None: schreibbar). Die Oberfläche zeigt den Grund
    am gesperrten Knopf (DECISIONS 13.12.: nichts still sperren)."""
    if getattr(request.state, 'admin', False):
        return None
    p = profile.AKTUELL.get()
    if not profile.hat(p, 'materialien_bearbeiten'):
        return 'recht'
    if not standort:
        return 'ist'
    if szenario == 'ist' and not _ist_material_erlaubt(request, p, standort):
        return 'ist'
    if not profile.auswahl(p, 'projekte', standort):
        return 'projekt'
    if not profile.szenario_erlaubt(standort, szenario, True):
        return 'szenario'
    z = getattr(request.state, 'nutzerprofil', None)
    if z:
        a = dict(standort=standort, szenario=szenario)
        try:
            projekt_anfrage_pruefen(z['projekte'], 'POST', '/api/materialien', {}, a)
        except (Meldung, profile.Verboten):
            return 'projekt'
        try:
            v2_anfrage_pruefen(z, 'POST', '/api/materialien', {}, a)
        except (Meldung, profile.Verboten):
            return 'szenario'
    return None if szenario in sp.szenarien(standort) else 'szenario'


def _ist_material_erlaubt(request, p, standort) -> bool:
    """Materialeditor im Ist: die Projektleitung wie der Admin (Projektleitung ist Chef, creu 26.12.2026), nicht
    Zugänge mit höchster Stufe Einfach (wie zugaenge.szenario_bearbeitbar); Mitglieder und alte Profile ohne
    Zugangsmodell nicht."""
    z = getattr(request.state, 'nutzerprofil', None)
    return bool(z) and not z.get('gast') and z['rollen'].get(standort) == 'leitung' and profile.stufe(p) != 'einfach'


def materialien_schreibbar(request, standort, szenario):
    return materialien_schreibgrund(request, standort, szenario) is None


@app.get('/api/materialien')
def materialien_liste(request: Request, standort: str | None = None, szenario: str = 'ist',
                     komponente: Literal['wirksam', 'system', 'nutzer'] = 'wirksam'):
    from klimacheck_core import materialprofile as mp
    def lesen():
        editor = materialeditor.Materialeditor(sp.k.daten)
        return dict(eintraege=editor.liste(sp, standort, szenario, komponente), komponente=komponente,
                    schreiben=(grund := materialien_schreibgrund(request, standort, szenario)) is None,
                    schreibgrund=grund,
                    felder=mp.FELDER, bodentiefen=mp.bodentiefen(),
                    unterbau_belag=sp.katalog['unterbau_belag'])   # Vorbelegung des Bodentyps bei Belägen
    return _fehler(lesen)


@app.get('/api/materialien/belaege')
def materialien_belaege(standort: str, szenario: str):
    """Eigene Oberflächen für Maßnahmen → Belag, auch nicht zuweisbare mit Befund. Fehlt dem Zugang eine
    Voraussetzung, nennt ``voraussetzung`` sie (DECISIONS 13.12.: nichts still ausblenden)."""
    p = profile.AKTUELL.get()
    for grund, erfuellt in (
            ('ist', lambda: szenario != 'ist'),
            ('projekt', lambda: profile.auswahl(p, 'projekte', standort)),
            ('szenario', lambda: profile.szenario_erlaubt(standort, szenario, True)),
            ('recht_szenarien', lambda: profile.hat(p, 'szenarien_bearbeiten')),
            ('werkzeug', lambda: any(profile.auswahl(p, 'werkzeuge', w) for w in ('belag', 'abriss'))),
            ('recht_materialien', lambda: profile.bibliothek_erlaubt(p))):
        if not erfuellt():
            return dict(eintraege=[], voraussetzung=grund)
    return _fehler(lambda: dict(eintraege=materialeditor.Materialeditor(sp.k.daten).nutzerbelaege(sp, standort, szenario),
                                voraussetzung=None))


@app.get('/api/materialien/eintrag')
def materialien_eintrag(request: Request, id: str, revision: str | None = None,
                       standort: str | None = None, szenario: str = 'ist',
                       komponente: Literal['wirksam', 'system', 'nutzer'] = 'wirksam'):
    def lesen():
        editor = materialeditor.Materialeditor(sp.k.daten)
        d = dict(editor.lesen(id, revision, sp, standort, szenario, komponente))
        d.setdefault('komponente', 'nutzer' if d['nummer'] else 'system')
        d.setdefault('schreibrevision', d['revision'] if d['nummer'] else None)
        system = editor.systembestand(sp, standort, szenario)
        d['basis_vorhanden'] = id in system
        if d['basis_vorhanden']:
            d['system_name'] = system[id]['name']
            d['system_vorschau'] = editor.vorschau(editor.lesen(id, sp=sp, sid=standort, szenario=szenario,
                                                               komponente='system')['stand'])
        return dict(d, vorschau=editor.vorschau(d['stand']),
                    verwendungen=editor.verwendungen(sp, id, standort, szenario,
                        alle=bool(getattr(request.state, 'admin', False))),
                    revisionen=[dict(revision=r['revision'], nummer=r['nummer'], zeit=r['zeit'], begruendung=r['begruendung'],
                                     zurueckgesetzt=r.get('zurueckgesetzt', False))
                                for r in editor._revisionen() if r['id'] == id and komponente != 'system'])
    return _fehler(lesen)


class MaterialEntwurf(BaseModel):
    eintrag: dict
    standort: str | None = None
    szenario: str = 'ist'
    elternrevision: str | None = None
    begruendung: str = ''
    zuruecksetzen: StrictBool = False


@app.post('/api/materialien/vorschau')
@app.post('/api/admin/materialien/vorschau')
def materialien_vorschau(q: MaterialEntwurf, request: Request):
    def lesen():
        if not materialien_schreibbar(request, q.standort, q.szenario):
            raise profile.rechtmeldung('materialien_bearbeiten', 'Materialbearbeitung ist für diesen Zugang und Kontext nicht freigegeben')
        editor = materialeditor.Materialeditor(sp.k.daten)
        stand = editor.entwurf(q.eintrag, sp, q.standort, q.szenario)
        return dict(stand=stand, vorschau=editor.vorschau(stand))
    return _fehler(lesen)


@app.post('/api/materialien')
@app.post('/api/admin/materialien')
def materialien_speichern(q: MaterialEntwurf, request: Request):
    def speichern():
        if not materialien_schreibbar(request, q.standort, q.szenario):
            raise profile.rechtmeldung('materialien_bearbeiten', 'Materialbearbeitung ist für diesen Zugang und Kontext nicht freigegeben')
        editor = materialeditor.Materialeditor(sp.k.daten)
        autor = (profile.AKTEUR.get() or {}).get('kennung', '')
        if q.zuruecksetzen:
            d = editor.zuruecksetzen(q.eintrag.get('id'), q.elternrevision, q.begruendung, sp, q.standort, q.szenario, autor)
        else:
            d = editor.speichern(q.eintrag, q.elternrevision, q.begruendung, sp, q.standort, q.szenario, autor)
        sp.protokolliere('materialrevision', id=d['id'], revision=d['revision'], zurueckgesetzt=d.get('zurueckgesetzt', False))
        return dict(d, vorschau=editor.vorschau(d['stand']))
    return _fehler(speichern)


@app.get('/api/materialien/gebaeude')
def materialien_gebaeude(standort: str, szenario: str, x: float, y: float):
    return _fehler(lambda: materialeditor.gebaeude(sp, standort, szenario, x, y))


@app.get("/groessen/{name}")
def groessen_bild(name: str, request: Request, sprache: Oberflaechensprache = "de"):
    """Erklärgrafiken der Ergebnisgrößen (static/groessen/*.svg) für das i-Fenster und die Hilfe."""
    from html import escape
    import re
    d = STATIC / "groessen" / name
    if not re.fullmatch(r"[a-z_]+\.svg", name) or not d.is_file():
        return _sprachmeldung(request, "msg.results.graphic_not_found", 404, detail="keine solche Grafik")
    if sprache != sprachmodul.RUECKFALL:
        svg = d.read_text(encoding="utf-8")
        lokalisierung = r'(<(?:title|text)\b[^>]* data-i18n="([a-z0-9_.]+)"[^>]*>)[^<]*(</(?:title|text)>)'
        if re.search(lokalisierung, svg):
            svg = re.sub(lokalisierung, lambda m: m[1] + escape(sprachmodul.text(m[2], sprache=sprache)) + m[3], svg)
            return Response(svg, media_type="image/svg+xml")
    return FileResponse(d, media_type="image/svg+xml")


@app.get("/hilfe")
def hilfe(request: Request, sprache: str | None = None):
    return _hilfe_datei("hilfe", request, sprache)


@app.get("/hilfe/admin")
def admin_hilfe(request: Request, sprache: str | None = None):
    return _hilfe_datei("hilfe_admin", request, sprache)


def _hilfe_datei(name: str, request: Request, sprache: str | None):
    code = _sprache_aus_cookie(request) if sprache is None else _gepruefte_sprache(sprache)
    lokal = STATIC / f"{name}.{code}.html"
    datei = lokal if lokal.is_file() else STATIC / f"{name}.html"
    return FileResponse(datei, headers={"Cache-Control": "no-store"})


class Fall(BaseModel):
    zweck: str | None = None
    # feste Richtung des Falls (Grad), nur bei einer Reihe ohne Richtung mit Rechenwind über 0 (Grundsatz W2,
    # creu 24.12.2026); Bedarf: /api/messreihe/richtung_bedarf
    richtung_fest: float | None = None
    tags: list[str] | None = None
    standort: str
    szenario: str
    von: int = 9                           # Vorgaben wie fallrezept.VORGABEN (DECISIONS 21.12., Entscheidung 1)
    bis: int = 18
    tag: str = "2026-07-20"
    winddamp: bool | None = None           # None: Vorgabe der Pufferart (gleichmäßig ein, sonst aus; creu 25.12.2026)
    baeume_weglassen: bool = True
    sonne_ab: float | None = 1.5
    modus: str = "les"
    antrieb: str | None = None
    puffer: float | None = 2.0
    pufferart: str = "wind"                # wind oder gleichmaessig (nur LES); Prüfung fallrezept.pufferart_pruefen
    # FFT-Anpassung (creu 25.12.2026, nur LES): kleiner, groesser oder keine; None = Vorgabe „kleiner“ bei LES.
    # fft_unten = {"x": k, "y": k}: weitere günstige Größen nach unten (nur kleiner). Prüfung fallrezept.fft_pruefen
    fft_anpassung: str | None = None
    fft_unten: dict | None = None
    transpiration: bool = True
    kontext: float = 0.0
    antrieb_reihe: str | None = None
    ensemble: int = 0
    wind_min: float | None = None          # nur mit Messreihe: Mindestwind des Falls, sonst Vorgabe der Rechenart (W1)
    vorlauf_verfahren: str | None = None   # Vorlauf-Luft (S0-4): None = Vorgabe nach Antriebsart; Prüfung fallrezept.rechnung
    # Bodenquelle (S0-5, Projektleiter 22.12.2026): hostrada, try, messung oder handwert (dann Wert und Begründung
    # Pflicht); None = keine Bodenquelle: Pflicht außer beim Idealtag (Potsdam), der Fallbau bricht sonst mit
    # msg.case_build.soil_source_required ab; Vorauswahl nach Präferenz nur im Formular. Prüfung fallrezept.rechnung
    boden_quelle: str | None = None
    boden_tief_c: float | None = None
    boden_begruendung: str | None = None
    wasser_temperatur: float | None = None # nur zum Ablehnen: neue Fälle setzen ihn nie (DECISIONS 21.12., Entscheidung 6)
    # nur zum Ablehnen (fallrezept.von_aussen_ablehnen, creu 23.12.2026): Pufferstufe entfällt als Eingabe (W3),
    # Wind- und Pufferregel bestimmt fallrezept.vorbereiten (W2/W3). Any, damit jeder Wert, auch ein falscher
    # Datentyp, _regeln_ablehnen erreicht und dieselbe Fachmeldung ergibt (Vierter Nachtrag B1, creu 23.12.2026)
    stufe: Any = None
    richtung_regel: Any = None
    puffer_regel: Any = None


def _regeln_ablehnen(felder) -> None:
    """Pufferstufe, richtung_regel und puffer_regel sind von außen nicht setzbar (creu 23.12.2026)."""
    from klimacheck_core.fallrezept import von_aussen_ablehnen
    von_aussen_ablehnen(felder)


def _reihe_kennung(e: dict) -> dict:
    """antrieb_reihe aus dem Browser ist eine Kennung aus /api/messreihen; hier in den Pfad übersetzen."""
    if e.get("antrieb_reihe"):
        e = dict(e, antrieb_reihe=str(sp.messreihe_pfad(e["antrieb_reihe"])), antrieb=None)
    return e


def _wassertemperatur_ablehnen(wert):
    """Neue Web-Rezepte ohne Vorlage tragen keine Wassertemperatur; sie gehört ins Wetter (wasser_t)."""
    if wert is not None:
        raise Meldung("msg.case_recipe.water_temperature_weather_only",
                      "Wassertemperatur im Wetter eintragen, nicht in der Rechnung")


def _einstellungen(q: BaseModel) -> dict:
    _wassertemperatur_ablehnen(getattr(q, "wasser_temperatur", None))
    _regeln_ablehnen(q.model_fields_set)
    p = profile.AKTUELL.get()
    if getattr(q, "modus", None) == "rans":
        raise Meldung("msg.case_recipe.rans_research_only", "RANS über den Expertenmodus vorbereiten")
    fest = {"richtung_fest": q.richtung_fest} if getattr(q, "richtung_fest", None) is not None else {}
    if p is None:
        return {**_reihe_kennung({k: getattr(q, k) for k in sp.EINSTELLUNGEN}), **fest}
    geliefert = {k: v for k, v in q.model_dump(exclude_unset=True).items() if k in sp.EINSTELLUNGEN}
    e = {**_reihe_kennung(profile.einstellungen(p, geliefert)), **fest}
    anker = _hmax_anker(getattr(q, "standort", None), e.get("modus", _fallvorgabe_modus()))
    return {**e, "hmax_anker": anker} if anker is not None else e


def _fallvorgabe_modus() -> str:
    from klimacheck_core.fallrezept import VORGABEN
    return VORGABEN["modus"]


def _hmax_anker(sid: str | None, modus: str) -> float | None:
    """h_max-Anker der Oberflächenrechnung in Einfach und Unterricht ohne festes h_max: der größere der zwei
    Höchstwerte des Projekts (creu 26.12.2026). Dann passt jede erlaubte Idee zum Ist; ist die Szene höher, gilt beim
    Bau wie bisher die Szene. Forschung, Admin und LES unverändert (None)."""
    p, a = profile.AKTUELL.get(), profile.AKTEUR.get()
    if sid is None or modus != "oberflaeche" or p is None or not a or a.get("admin") \
            or profile.stufe(p) not in ("einfach", "unterricht"):
        return None
    return max(za.hoehen(profile.ORDNUNG.get(), sid).values())


def _web_snapshot(q, f):
    akteur = profile.AKTEUR.get()
    if akteur:
        benutzer_speicher().lauf_registrieren(akteur, f["fall"])
    p = profile.AKTUELL.get()
    if p is not None:
        geliefert = {k: v for k, v in q.model_dump(exclude_unset=True).items() if k in sp.EINSTELLUNGEN}
        profile.snapshot(sp, f["fall"], profile.einstellungen(p, geliefert), q.standort)
    return f


def lauf_erfassen(f):
    if profile.AKTEUR.get():
        benutzer_speicher().lauf_registrieren(profile.AKTEUR.get(), f["fall"])
    return f


def _verteilter_fallbau(q: Fall, *, starten: bool):
    plan = sp.fall_vorbereiten(q.standort, q.szenario, zweck=q.zweck, tags=q.tags, **_einstellungen(q))
    _web_snapshot(q, plan)
    return sp.rezept_bauen(plan["fall"], plan["fallrezept"]["sha256"], starten=starten)


@app.post("/api/fall")
def fall_bauen(q: Fall):
    def bauen():
        with ein_lauf_einfach():
            if sp.k.rolle == "web":
                return _verteilter_fallbau(q, starten=False)
            return _web_snapshot(q, sp.fall_bauen(q.standort, q.szenario, zweck=q.zweck, tags=q.tags, **_einstellungen(q)))
    return _fehler(bauen)


class FftVorschau(Fall):
    # Gitterwerte des Fallformulars (dz, Verfeinerung usw.; Auftrag „Ein Formular“ Teil 1 Punkt 3, creu 25.12.2026):
    # nur für die Vorschau, geprüft wie im Rezept (palm_parameter.pruefen); Fall selbst kennt kein Feld palm.
    # fall: Rezept bearbeiten, Vorschau mit den eingefrorenen Eingaben der Vorlage
    palm: dict | None = None
    fall: str | None = None
    minuten: float | None = None           # Dauer der Strömungsrechnung, für die Dauerspanne wie fall_bauen
    hmax: float | None = None              # Gebäudehöhenanker des Formulars, sonst h_max über die Szenarien


@app.post("/api/fall/fft_vorschau")
def fft_vorschau(q: FftVorschau):
    """Vorschau der FFT-Anpassung ohne Fallbau: kleiner, größer und keine nebeneinander (creu 25.12.2026)."""
    def rechnen():
        from klimacheck_core import palm_parameter
        e = _einstellungen(q)
        if q.palm:
            e["palm"] = palm_parameter.pruefen(q.palm, "les")
        if q.minuten:
            e["minuten"] = q.minuten
        if q.hmax:
            e["_hmax"] = q.hmax
        return sp.fft_vorschau(q.standort, vorlage=q.fall, szenario=q.szenario, **e)
    return _fehler(rechnen)


# POST /api/fall/vorbereiten entfällt (Umbau Simulationssteuerung (5), Auftrag „Ein Formular“ Teil 2, creu 25.12.2026):
# neue Fälle entstehen nur noch über das Fallformular (POST /api/fall/formular)


@app.get("/api/fall/rezepte")
def rezept_liste(standort: str):
    return [r for r in _fehler(lambda: sp.fall_rezepte(standort)) if lauf_erlaubt(r["fall"])]


@app.get("/api/fall/formular")
def fallformular(request: Request, standort: str | None = None):
    from klimacheck_core.fallrezept import MINDESTWIND_VORGABE, PUFFERKARTEN, VORGABEN
    from klimacheck_core.standardfaelle import AUSGABE_ABSTAND_FREI_S
    from klimacheck_core import standardfaelle
    from klimacheck_core.palm_parameter import BODENTIEFEN_M, FELDER
    from klimacheck_core import boden
    p = profile.AKTUELL.get()
    werte = profile.rechenwerte(p) if p is not None else profile.RECHNUNG
    frei = None if p is None else p["rechnung"]["veraenderbar"]
    from klimacheck_core.fallrezept import BESTIMMT, GESPERRT
    # Pufferstufe (entfällt), richtung_regel/puffer_regel (bestimmt der Server, DECISIONS W2/W3) und utc_versatz
    # (aus der Paketzeitzone, creu 24.12.2026): weder Vorgabe noch veränderbar
    return dict(vorgaben={k: v for k, v in {**VORGABEN, **{k:v for k,v in werte.items() if k in VORGABEN}}.items()
                          if k not in GESPERRT and k not in BESTIMMT},
                # Wetter (antrieb, antrieb_reihe) steht nicht in VORGABEN, ist bei freiem Profil und Admin aber frei
                # (Nachtrag zu Teil 2, creu 25.12.2026); feste Profile nennen es selbst
                veraenderbar=([k for k in VORGABEN if k not in GESPERRT and k not in BESTIMMT] + ["antrieb", "antrieb_reihe"]
                              if frei is None else [k for k in frei if k not in BESTIMMT]),
                wetter_bearbeiten=profile.hat(p,"wetter_bearbeiten"),rechnen=profile.hat(p,"rechnen"),
                palm_parameter=FELDER, palm_bodentiefen_m=BODENTIEFEN_M, palm_bearbeiten=palm_bearbeiten(request),
                standardfaelle=standardfaelle.formular(),
                # Vorschläge für den Pflicht-Handwert der Bodenquelle „handwert“ je Monat (S0-5, 22.12.2026)
                boden_vorschlaege={str(m): boden.vorschlaege(m) for m in range(1, 13)},
                boden_praeferenz=list(boden.PRAEFERENZ),
                # Mindestwind je Rechenart bei Messreihen (DECISIONS W1), Text der Vorgabe im Formular
                mindestwind_vorgabe=MINDESTWIND_VORGABE,
                # Pufferkarten (nur LES) und Abstand der Ausgaben ohne Expertenfreigabe (Auftrag „Ein Formular“,
                # creu 25.12.2026; fallrezept.PUFFERKARTEN, standardfaelle.AUSGABE_ABSTAND_FREI_S): frei nur ohne
                # feste Rechenwerte im Profil, sonst lehnt formular_speichern jeden PALM-Wert ab
                pufferkarten=PUFFERKARTEN, ausgabe_abstaende_s=list(AUSGABE_ABSTAND_FREI_S),
                ausgabe_abstand_frei=profile.hat(p, "rechnen") and frei is None,
                # Wetter eines neuen Falls (Entscheidung (9), Auftrag „Ein Formular“ Teil 2, creu 25.12.2026): aus den
                # Rechenwerten des Profils (profile.RECHNUNG, Rechenprofil, Profilwerte); kein Schlüssel in VORGABEN
                wetter_vorgabe={"antrieb": werte.get("antrieb"), "antrieb_reihe": werte.get("antrieb_reihe")},
                # Kurs eines Mitglieds (Korrektur C1, creu 26.12.2026): das Formular zeigt die Werte des Basislaufs,
                # mit denen formular_speichern rechnet (speicher.rezept_vom_basislauf), gesperrt
                kursbasis=_kursbasis_werte(standort))


def _kursbasis_werte(sid: str | None) -> dict | None:
    basis = _kursbasis(sid) if sid else None
    if not basis:
        return None
    from klimacheck_core.fallrezept import BESTIMMT, GESPERRT
    try:
        d = sp.fall_rezept(basis)
    except (ValueError, OSError, KeyError, Meldung):
        return None
    rz = d["rezept"]
    return {"fall": basis,
            "rechnung": {k: v for k, v in rz["rechnung"].items() if k not in GESPERRT and k not in BESTIMMT},
            "reihe": bool(rz["eingaben"].get("antrieb_reihe")),
            "wetter_name": rz["notizen"].get("antrieb_name")}


def palm_bearbeiten(request: Request) -> bool:
    if getattr(request.state, "admin", False):
        return True
    z = getattr(request.state, "nutzerprofil", None)
    if not z or z.get("modell") != za.VERSION or z.get("ansicht_als"):
        return False
    p = z["profil"]                    # wirksames Profil; ohne palm_bearbeiten für Gäste, Beobachter, Inaktive
    # nur mit freigegebener Forschung wirksam (Teil 4a-C C3): Stufe Forschung und freie Rechenwerte
    return (profile.hat(p, "palm_bearbeiten") and profile.hat(p, "rechnen") and p["rechnung"]["veraenderbar"] is None
            and profile.stufe(p) == "forschung")


def _kursbasis(sid: str) -> str | None:
    """Basislauf des Kurses, wenn ein Mitglied zu einem Kurs mit Basislauf gehört und im Kursprojekt rechnet (4b-2
    Punkt 3); sonst None. Admin, Projektleitung und Zugänge ohne Kurs sind nicht betroffen (creu 26.12.2026)."""
    p, a = profile.AKTUELL.get(), profile.AKTEUR.get()
    if p is None or not a or a.get("admin"):
        return None
    b = (p.get("darstellung") or {}).get("lernpfad") or {}
    if not b.get("basis") or b.get("projekt") != sid:
        return None
    d = profile.ORDNUNG.get()
    z = za.nach_id(d, a.get("id")) if d else None
    return b["basis"] if z is not None and za.rolle(d, z, sid) == "mitglied" else None


def _palm_rezeptfreigabe_pruefen(fall: str, request: Request):
    """Vor Bau, Einreihen, Weiterrechnen und Batch-Start die Rechenart eines vorhandenen Rezepts prüfen: Stufe des
    Zugangs und Expertenrecht (profile.rechenart_pruefen, Teil 4a-C D4). Bereits eingereihte Läufe rechnen weiter."""
    from klimacheck_core import fallrezept, standardfaelle

    pfad = sp.k.jobs / sp._fall(fall) / f"{fall}_rezept.json"
    if not pfad.is_file():  # Ältere gebaute Fälle ohne Rezept: start_pruefen prüft ihre Einstellungen (webprofil)
        return
    r = fallrezept.laden(pfad, quellen_pruefen=False)["rechnung"]
    # Gespeicherte Rezepte enthalten auch die aufgelösten Vorgaben eines Standardfalls; der Abstand der Ausgaben von 60
    # oder 30 Minuten bei LES braucht keine Freigabe (standardfaelle.rezept_freigabe_noetig, creu 25.12.2026)
    profile.rechenart_pruefen(profile.AKTUELL.get(), r["modus"], palm=standardfaelle.rezept_freigabe_noetig(r),
                              palm_recht=palm_bearbeiten(request))


class RezeptFormular(BaseModel):
    model_config = {"extra": "forbid"}
    fall: str | None = None
    sha256: str | None = None
    standort: str
    szenario: str
    rechnung: dict
    antrieb: str | None = None
    antrieb_reihe: str | None = None
    wetter: dict | None = None
    zweck: str | None = None
    tags: list[str] | None = None
    ablauf: str | None = None
    richtung_fest: float | None = None     # feste Richtung des Falls (W2, creu 24.12.2026), nur neuer Fall aus einer Reihe


@app.post("/api/fall/formular")
def formular_speichern(q: RezeptFormular, request: Request):
    def speichern():
        import json
        from klimacheck_core.fallrezept import rechnung, BESTIMMT, GESPERRT, VORGABEN
        p = profile.AKTUELL.get()
        # Stufe (Teil 4a-C, creu 25.12.2026): ablauf ist die gewählte Ansicht und wird im Rezept vermerkt; ohne Angabe
        # die höchste erlaubte Stufe. Eine höhere als die erlaubte Stufe wird abgelehnt.
        ablauf = q.ablauf or profile.STUFE_ABLAUF[profile.stufe(p)]
        if ablauf not in ("wissenschaft","unterricht","entdecken"):
            raise Meldung("msg.case_recipe.workflow_unknown", "Unbekannter Arbeitsablauf", workflow=ablauf)
        if not profile.stufe_erlaubt(p, profile.ABLAUF_STUFE[ablauf]):
            raise profile.Verbotenmeldung("msg.case_recipe.level_not_allowed", "Diese Stufe ist für den Zugang nicht freigegeben")
        if not profile.hat(p,"rechnen"):
            raise profile.rechtmeldung("rechnen", "Simulationen vorbereiten ist nicht freigegeben")
        basislauf = _kursbasis(q.standort)
        if basislauf:
            # Kurs mit Basislauf (4b-2 Punkt 3): Tag, Wetter, Rand, Umgebung, Bodenquelle, h_max-Anker und alle
            # Rechenwerte vom Basislauf; Werte der Anfrage (Rechnung, Wetter, Vorlage) zählen nicht
            if p is not None:
                profile.szenario_pruefen(sp, p, q.standort, q.szenario)
            d = sp.rezept_vom_basislauf(basislauf, q.standort, q.szenario, zweck=q.zweck, tags=q.tags, ablauf=ablauf)
            rv = d["rezept"]["rechnung"]
            profile.snapshot(sp, d["fall"], {k: rv[k] for k in sp.EINSTELLUNGEN if k in rv}, q.standort)
            return lauf_erfassen(d)
        _regeln_ablehnen(q.rechnung)                 # Pufferstufe, Wind-/Pufferregel (creu 23.12.2026)
        eingabe = dict(q.rechnung)
        if q.fall and eingabe.get("modus") not in (None, "les"):
            # FFT-Anpassung nur bei LES (creu 25.12.2026): die von der Vorlage geerbte Angabe entfällt bei einer Kopie
            # mit anderer Rechenart; eine andere Angabe lehnt fallrezept.fft_pruefen ab
            vorlage = sp.fall_rezept(q.fall)["rezept"]["rechnung"]
            for k in ("fft_anpassung", "fft_unten", "druckloeser"):    # Drucklöser ebenso (creu 28.12.2026)
                if k in eingabe and eingabe[k] == vorlage.get(k):
                    eingabe[k] = None
        r = rechnung(eingabe)
        from klimacheck_core.standardfaelle import eingabe_ohne_freigabe
        palm = r.get("palm", {})
        # ohne Freigabe: kein PALM-Parameter, ein im Ablauf wählbarer Standardfall (nicht „expert“) und bei LES der
        # Abstand der Ausgaben von 60 oder 30 Minuten, nur in Forschung (ADR 0006 Punkt 4; Teil 4a-C D4, creu 25.12.2026)
        palmdetails = bool(palm) and not eingabe_ohne_freigabe(q.rechnung.get("palm"), ablauf, r["modus"])
        experte = palm_bearbeiten(request)
        profile.rechenart_pruefen(p, r["modus"], palm=palmdetails, palm_recht=experte)
        if ablauf == "entdecken" and (r["modus"] != "oberflaeche" or r["ensemble"] or r["minuten"] is not None):
            raise Meldung("msg.case_recipe.explore_surface_mode_only", "Entdecken verwendet ausschließlich die Oberflächenrechnung")
        basis = dict(VORGABEN)
        alt_meta = {}
        if q.fall:
            if not q.sha256:
                raise Meldung("msg.case_recipe.template_checksum_missing", "Prüfsumme der Rezeptvorlage fehlt")
            alt = sp.fall_rezept(q.fall)["rezept"]
            if (q.standort,q.szenario) != (alt["projekt"]["kennung"],alt["projekt"]["szenario"]):
                raise Meldung("msg.case_recipe.template_other_project", "Vorlage gehört zu einem anderen Projekt/Szenario; neuen Fall einstellen")
            basis = alt["rechnung"]
            profile.druckloeser_recht(r.get("druckloeser"), basis.get("druckloeser"), experte)
            if "wasser_temperatur" not in q.rechnung:   # Kopie erbt den Wert der Vorlage (Entscheidung 6)
                r["wasser_temperatur"] = basis["wasser_temperatur"]
            meta = sp.k.jobs / q.fall / f"{q.fall}_webprofil.json"
            if meta.exists():
                alt_meta = json.loads(meta.read_text())
            # gespeicherte Einstellungen älterer Fälle können die entfallene Pufferstufe tragen (W3, 23.12.2026)
            e = {**{k:v for k,v in alt_meta.get("einstellungen",{}).items() if k not in GESPERRT},
                 **{k:v for k,v in r.items() if k in sp.EINSTELLUNGEN}}
            # Mindestwind (DECISIONS W1): das Rezept hält den aufgelösten Wert als Zahl. Ist wind_min im aktiven
            # Profil fest und die Zahl der Kopie unverändert, prüft das Profil seinen festen Wert w, wenn er für die
            # Rechenart der Kopie genau diese Zahl ergibt (fallrezept.mindestwind(w, modus)); sonst die Zahl selbst.
            # An rezept_kopieren geht weiter die Zahl; die Reihenkopie wird hier nicht gelesen.
            frei = p["rechnung"]["veraenderbar"] if p is not None else None
            if (alt["eingaben"]["antrieb_reihe"] and p is not None and frei is not None and "wind_min" not in frei
                    and r["wind_min"] is not None and r["wind_min"] == basis.get("wind_min")):
                from klimacheck_core.fallrezept import mindestwind
                w = profile.rechenwerte(p)["wind_min"]
                if r["wind_min"] == mindestwind(w, r["modus"])[0]:
                    e["wind_min"] = w
            if "antrieb" not in e:
                e.update(antrieb=alt["notizen"].get("antrieb_name"),antrieb_reihe=None)
            if p is not None and alt["eingaben"]["szenario"]:
                from klimacheck_core.fallrezept import eingabe_json_lesen
                _, szenario = eingabe_json_lesen(alt["eingaben"]["szenario"], "szenario")
                profile.massnahmen_pruefen(p, szenario["massnahmen"])
        else:
            profile.druckloeser_recht(r.get("druckloeser"), "nach_prozessen", experte)
            _wassertemperatur_ablehnen(r["wasser_temperatur"])
            e = {**{k:v for k,v in r.items() if k in sp.EINSTELLUNGEN},"antrieb":q.antrieb,"antrieb_reihe":q.antrieb_reihe}
            if p is not None:
                profile.szenario_pruefen(sp,p,q.standort,q.szenario)
        geprueft = profile.einstellungen(p,e,rans_erlaubt=experte)
        if p is not None and p["rechnung"]["veraenderbar"] is not None:
            for k,v in r.items():                      # Pufferstufe, Wind-/Pufferregel bestimmt die Kopie (W2/W3)
                if k == "druckloeser" and v is None:   # ohne Angabe bestimmt ihn die Kopie (fallrezept.druckloeser_kopie)
                    continue
                if k not in sp.EINSTELLUNGEN and k not in GESPERRT and k not in BESTIMMT and v != basis.get(k):
                    raise profile.Verbotenmeldung("msg.teaching_profile.setting_fixed",
                                                  "Diese Detaileinstellung ist im Unterrichtsprofil festgelegt: "+k,
                                                  field=profile.rechenfeld(k))
        if (q.wetter is not None or alt_meta.get("wetter_bearbeitet")) and not profile.hat(p,"wetter_bearbeiten"):
            raise profile.rechtmeldung("wetter_bearbeiten", "Eigene Wetterwerte sind nicht freigegeben")
        if q.fall:
            if q.richtung_fest is not None:              # die eingefrorene Reihenkopie trägt ihre Richtung schon
                raise Meldung("msg.forcing.case_direction_not_allowed", "Feste Richtung nur beim Anlegen aus einer Reihe",
                              field="forcing.case_direction_deg")
            d = sp.rezept_kopieren(q.fall,q.sha256,r,zweck=q.zweck,tags=q.tags,wetter_werte=q.wetter,ablauf=ablauf)
        else:
            normal = _reihe_kennung(geprueft)
            extras = {k:v for k,v in r.items() if k not in sp.EINSTELLUNGEN and k not in GESPERRT
                      and not (k=="hmax" and v is None)}
            anker = _hmax_anker(q.standort, r.get("modus") or _fallvorgabe_modus())
            v = sp.fall_vorbereiten(q.standort,q.szenario,**normal,rechenwerte=extras,richtung_fest=q.richtung_fest,
                                   **({"hmax_anker": anker} if anker is not None else {}),
                                   wetter_werte=q.wetter,zweck=q.zweck,tags=q.tags,notizen={"arbeitsablauf":ablauf})
            d = sp.fall_rezept(v["fall"])
        profile.snapshot(sp,d["fall"],geprueft,q.standort)
        if q.wetter is not None or alt_meta.get("wetter_bearbeitet"):
            meta = sp.k.jobs / d["fall"] / f'{d["fall"]}_webprofil.json'
            m = json.loads(meta.read_text());m["wetter_bearbeitet"] = True
            meta.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
        return lauf_erfassen(d)

    def gesperrt():
        # Stufe Einfach (4b-1b Punkt 3): kein Restrezept, solange ein eigener Lauf wartet oder rechnet
        with ein_lauf_einfach():
            return speichern()
    return _fehler(gesperrt)


@app.get("/api/fall/rezept")
def rezept_lesen(fall: str):
    return _fehler(lambda: sp.fall_rezept(fall))


@app.get("/api/fall/rezept/datei")
def rezept_datei(fall: str):
    _fehler(lambda: sp.fall_rezept(fall))
    return FileResponse(sp.k.jobs / fall / f"{fall}_rezept.json", media_type="application/json", filename=f"{fall}_rezept.json")


class RezeptBau(BaseModel):
    fall: str
    sha256: str
    starten: bool = False


@app.post("/api/fall/ausfuehren")
def rezept_ausfuehren(q: RezeptBau, request: Request):
    def bauen():
        _palm_rezeptfreigabe_pruefen(q.fall, request)
        sprache = _sprache_aus_cookie(request)
        if sp.k.rolle == "web":
            f = sp.rezept_bauen(q.fall, q.sha256, starten=q.starten)
            f["status"] = _statusmeldung(f["status"], sprache)
            return f
        f = sp.rezept_bauen(q.fall, q.sha256)
        f["palm_anpassungen"] = sprachmodul.fallanpassungstexte(f, sprache)
        if q.starten:
            f["status"] = _statusmeldung(sp.lauf_starten(q.fall), sprache)
        return f

    def gesperrt():
        with ein_lauf_einfach(q.fall):
            return bauen()
    return _fehler(gesperrt)


@app.get("/api/messreihen")
def messreihen(request: Request):
    """Sichtbare Reihen mit ihren Tags (Teil 3 A); eine defekte Tagdatei meldet tags_fehler mit Text."""
    aus = _sichtbar(_fehler(sp.messreihen), "wetter", "id")
    for r in aus if isinstance(aus, list) else ():
        if r.get("tags_fehler"):
            f = r["tags_fehler"]
            f["text"] = sprachmodul.meldungstext(f["code"], f["params"], _sprache_aus_cookie(request))
    return aus


class ReiheTags(BaseModel):
    id: str
    tags: str | list[str]


@app.post("/api/admin/messreihe/tags")
def messreihe_tags(q: ReiheTags):
    """Tags einer Reihe anlegen, ändern oder löschen (nur Verwaltung, Teil 3 A, creu 25.12.2026; Schutz aller
    /api/admin/-Wege in der Anfrageprüfung). Mehrere durch Komma; leer entfernt sie. Das Protokoll bleibt bytegleich."""
    return _fehler(lambda: sp.messreihe_tags_setzen(q.id, q.tags))


class Zuordnung(BaseModel):
    id: str
    standort: str
    lage: dict
    messhoehen_m: dict | None = None
    angaben: str


@app.post("/api/admin/messreihe/zuordnen")
def messreihe_zuordnen(q: Zuordnung):
    """Standort und Stationslage einer eigenen Messreihe nachtragen (Festlegung 6, 22.12.2026); Verwaltung
    (Schutz aller /api/admin/-Wege in der Anfrageprüfung)."""
    return _fehler(lambda: sp.messreihe_zuordnen(q.id, q.standort, q.lage, q.messhoehen_m, q.angaben))


@app.post("/api/messreihe/zuordnen")
def messreihe_zuordnen_nutzer(q: Zuordnung, request: Request):
    """Derselbe Weg im Dialog der Oberfläche (Projektleiter 22.12.2026): Recht wetter_bearbeiten (profile.WEGRECHTE),
    nur für Reihen, die das Profil sieht (Auswahl „wetter“ wie /api/messreihen). Die Anfrageprüfung prüft das
    Zielprojekt (standort); hier zusätzlich das Quellprojekt, in dem die Reihe liegt, mit denselben Regeln (C4).
    Das Quellprojekt kommt aus dem aufgelösten Pfad relativ zur aufgelösten Datenwurzel, nicht aus der Kennung: zeigt
    ein Link in ein anderes Projekt, gilt das Projekt des Ziels (Nachauftrag 22.12.2026, K6). Reihen unter gemeinsam/
    liegen in keinem Projekt und bleiben der Verwaltung (/api/admin/messreihe/zuordnen)."""
    p = profile.AKTUELL.get()
    if not profile.auswahl(p, "wetter", q.id):
        raise profile.rechtmeldung("wetter_bearbeiten", "Messreihe im Profil nicht freigegeben")
    if not getattr(request.state, "admin", False):
        ziel = sp.messreihe_pfad(q.id).resolve()          # Meldung series_not_found, wenn außerhalb oder fehlend
        teile = ziel.relative_to(sp.daten.resolve()).parts
        quelle = teile[1] if len(teile) > 2 and teile[0] == "projekte" else None
        if quelle is None:
            raise profile.Verbotenmeldung("msg.access.series_project_not_editable",
                                          "Messreihe liegt in keinem Projekt dieses Zugangs; gemeinsame Reihen ordnet die Verwaltung zu")
        if not profile.auswahl(p, "projekte", quelle):
            raise profile.Verbotenmeldung("msg.access.project_not_assigned", "Quellprojekt der Messreihe ist nicht freigegeben")
        z = getattr(request.state, "nutzerprofil", None)
        if z:
            a = {"standort": quelle}
            projekt_anfrage_pruefen(z["projekte"], "POST", "/api/messreihe/zuordnen", {}, a)
            v2_anfrage_pruefen(z, "POST", "/api/messreihe/zuordnen", {}, a)
    return _fehler(lambda: sp.messreihe_zuordnen(q.id, q.standort, q.lage, q.messhoehen_m, q.angaben))


@app.get("/api/messreihe/kalender")
def messreihe_kalender(id: str, request: Request):
    """Kalender mit Periodenmerkern (Block C); eine defekte Merkerdatei meldet perioden_fehler, der Kalender bleibt."""
    k = _fehler(lambda: sp.messreihe_kalender(id))
    if k.get("perioden_fehler"):
        f = k["perioden_fehler"]
        f["text"] = sprachmodul.meldungstext(f["code"], f["params"], _sprache_aus_cookie(request))
    return k


@app.get("/api/messreihe/vorlage")
def messreihe_vorlage():
    """CSV-Vorlage mit den Spalten (klimacheck_core.reihen_import.CSV_VORLAGE, Kopf von reihe_bauen.py)."""
    from klimacheck_core import reihen_import as ri
    return Response(ri.CSV_VORLAGE, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="reihe_vorlage.csv"'})


async def _upload_lesen(request: Request, grenze: int) -> bytes | None:
    """Körper beim Lesen des Stroms begrenzen (wie /api/admin/lernpfad/bild); None, wenn größer als grenze."""
    inhalt = bytearray()
    async for block in request.stream():
        if len(inhalt) + len(block) > grenze:
            return None
        inhalt.extend(block)
    return bytes(inhalt)


@app.post("/api/messreihe/hochladen")
async def messreihe_hochladen(standort: str, angaben: str, request: Request, datei: str = "reihe.csv"):
    """Eigene CSV als Gesamtreihe ins Projekt (DECISIONS W5, Block C, creu 24.12.2026). Binärkörper wie /api/plan;
    standort und angaben (JSON) in der Abfrage, damit die Anfrageprüfung Projekt, Projektleitung (v2_anfrage_pruefen)
    und das Recht wetter_bearbeiten (profile.WEGRECHTE) sieht; eine beschränkte Wetterliste lehnt
    profile.pruefe_anfrage vor dem Schreiben ab. Höchstens 10 MB, beim Lesen geprüft."""
    from klimacheck_core import reihen_import as ri
    inhalt = await _upload_lesen(request, ri.CSV_MAX_BYTES)
    if inhalt is None:
        return _sprachmeldung(request, "msg.series_import.too_large", 413, {"max_mb": ri.CSV_MAX_BYTES // 2**20})
    try:
        a = json.loads(angaben)
    except ValueError:
        a = None
    return await run_in_threadpool(_fehler, lambda: sp.messreihe_hochladen(standort, a, inhalt, datei))


@app.post("/api/admin/try/hochladen")
async def try_hochladen(datei: str, abruf: str, request: Request, reihen: str = ""):
    """DWD-ZIP oder einzelne TRY-.dat einer Kachel ablegen und gewählte Gesamtreihen bauen (nur Verwaltung; Block C).
    Höchstens 50 MB, entpackt höchstens 100 MB (klimacheck_core.reihen_import)."""
    from klimacheck_core import reihen_import as ri
    inhalt = await _upload_lesen(request, ri.TRY_MAX_BYTES)
    if inhalt is None:
        return _sprachmeldung(request, "msg.series_import.too_large", 413, {"max_mb": ri.TRY_MAX_BYTES // 2**20})
    wahl = [r for r in reihen.split(",") if r]
    return await run_in_threadpool(_fehler, lambda: sp.try_hochladen(datei, inhalt, abruf, wahl))


class Periode(BaseModel):
    id: str
    name: str
    von: str
    bis: str
    bemerkung: str = ""


class PeriodeName(BaseModel):
    id: str
    name: str


@app.post("/api/admin/messreihe/periode")
def messreihe_periode(q: Periode):
    """Periodenmerker anlegen (nur Verwaltung; DECISIONS W4, Block C). Auswählen dürfen ihn alle, die die Reihe sehen."""
    return _fehler(lambda: sp.messreihe_periode_anlegen(q.id, q.name, q.von, q.bis, q.bemerkung))


@app.post("/api/admin/messreihe/periode/entfernen")
def messreihe_periode_entfernen(q: PeriodeName):
    return _fehler(lambda: {"perioden": sp.messreihe_periode_entfernen(q.id, q.name)})


@app.get("/api/messreihe/tag")
def messreihe_tag(id: str, tag: str):
    return _fehler(lambda: sp.messreihe_tag(id, tag))


@app.get("/api/ortszeit")
def ortszeit_anzeigen(standort: str, tag: str, modus: str | None = None, sonne_ab: float | None = None,
                      von: int | None = None, bis: int | None = None, minuten: float | None = None):
    """Ortszeit eines neuen Falls zum Tag (creu 24.12.2026): aus der Zeitzone des Standortpakets, wie
    fallrezept.vorbereiten; Formular und Hauptseite zeigen sie an, rechnen aber nicht selbst. Mit modus dazu die
    Modellzeit wie im Fallbau (fallrezept.rechenfenster; Prüfen-Schritt des Formulars, creu 25.12.2026)."""
    def lesen():
        from klimacheck_core import fallrezept, ortszeit
        paket = sp.paket_ordner(standort)
        a = ortszeit.versatz_fuer_fall(paket, tag)
        sprache = sprachmodul.startsprache()                   # Sprache der Anfrage: MEZ/MESZ oder CET/CEST (C2)
        aus = {**a, "kuerzel": ortszeit.kuerzel_anzeige(a["kuerzel"], sprache), "anzeige": ortszeit.text(a, sprache)}
        if modus is not None:
            r = fallrezept.rechnung({"tag": tag, "modus": modus, "sonne_ab": sonne_ab, "minuten": minuten,
                                     **({"von": von} if von is not None else {}),
                                     **({"bis": bis} if bis is not None else {})})
            r["utc_versatz"] = a["utc_versatz"]
            lage = {"breite": None, "laenge": None}
            if sonne_ab is not None:
                from klimacheck_core.standort import lage_aus_paket
                lage = lage_aus_paket(paket)
            aus["rechenfenster"] = fallrezept.rechenfenster(r, lage["breite"], lage["laenge"])
        return aus
    return _fehler(lesen)


@app.get("/api/messreihe/richtung_bedarf")
def richtung_bedarf(id: str, standort: str, tag: str, modus: str = "les", wind_min: float | None = None,
                    surface_spinup_h: float | None = None):
    """Braucht ein neuer Fall aus dieser Reihe eine feste Richtung? (Grundsatz W2, creu 24.12.2026): dieselbe
    Rechnung wie das Anlegen (fallrezept.reihenkopie); Formular, Hauptseite und Batch fragen sie genau dann ab."""
    def pruefen():
        import json as _json
        from klimacheck_core import fallrezept
        pfad = sp.messreihe_pfad(id)
        r = fallrezept.rechnung({"tag": tag, "modus": modus, "wind_min": wind_min,
                                 **({"palm": {"surface_spinup_h": surface_spinup_h}} if surface_spinup_h else {})})
        prot = _json.loads(Path(pfad).read_text(encoding="utf-8"))
        return {"benoetigt": fallrezept.richtung_bedarf(prot, r, paket=sp.paket_ordner(standort))}
    return _fehler(pruefen)


@app.post("/api/berechnen")
def berechnen(q: Fall):
    def rechnen():
        with ein_lauf_einfach():
            if sp.k.rolle == "web":
                return _verteilter_fallbau(q, starten=True)
            return _web_snapshot(q, sp.berechnen(q.standort, q.szenario, zweck=q.zweck, tags=q.tags, **_einstellungen(q)))
    return _fehler(rechnen)


@app.get("/api/fall/profile")
def fall_profile(fall: str, sprache: Oberflaechensprache = "de"):
    return _fehler(lambda: sp.fall_profile(fall, sprache))


class LogOeffnen(BaseModel):
    fall: str
    datei: str


@app.post("/api/lauf/log/oeffnen")
def log_oeffnen(q: LogOeffnen, request: Request):
    if not zugang.lokal(request.client.host if request.client else None, request.headers):
        return _sprachmeldung(request, "msg.access.editor_local_only", 400,
                             detail="Im Editor öffnen geht nur am Server selbst; hier: herunterladen")
    return _fehler(lambda: sp.log_oeffnen(q.fall, q.datei))


@app.get("/api/lauf/log/datei")
def log_datei(fall: str, request: Request, datei: str = "palmrun.log"):
    """Ganzes Log zum Herunterladen (Browser auf einem anderen Rechner)."""
    pfad = Path(_fehler(lambda: sp.lauf_log(fall, datei, 1))["datei"])
    if not pfad.exists():
        return _sprachmeldung(request, "msg.run.log_not_yet_written", 404, {"log_file": pfad.name},
                             detail=f"{pfad.name} gibt es noch nicht")
    return FileResponse(pfad, media_type="text/plain; charset=utf-8", filename=f"{fall}_{pfad.name}")


class LaufNotiz(BaseModel):
    fall: str
    text: str = ""
    zweck: str = ""
    tags: list[str] = []


@app.get("/api/lauf/kennung")
def lauf_kennung(fall: str, vergleich: str | None = None, sprache: Oberflaechensprache = "de"):
    """Parameter eines Laufs aus seiner Kennung (Knopf „Parameter“ hinter der Laufauswahl, creu 29.12.2026); mit vergleich dazu
    die Unterschiede. Lesen wie die übrigen Laufrouten (szenario_anfrage_pruefen prüft fall und vergleich)."""
    return _fehler(lambda: sp.lauf_kennung(fall, vergleich, sprache))


@app.get("/api/lauf/notiz")
def lauf_notiz(fall: str):
    return _fehler(lambda: sp.lauf_notiz(fall))


@app.post("/api/lauf/notiz")
def lauf_notiz_schreiben(q: LaufNotiz):
    """Notiz zum Lauf (laufnotiz.py); Schreibrecht wie beim Lauf selbst (szenario_anfrage_pruefen)."""
    return _fehler(lambda: sp.lauf_notiz_schreiben(q.fall, q.text, q.zweck, q.tags))


class VergleichsberichtAnfrage(BaseModel):
    model_config = {"extra": "forbid"}
    fall: str
    vergleich: str


@app.post("/api/lauf/vergleichsbericht")
def vergleichsbericht_erzeugen(q: VergleichsberichtAnfrage):
    """Zweisprachigen Vergleichsbericht (Basislauf − Szenariolauf) bei Bedarf einmalig erzeugen."""
    return _fehler(lambda: sp.vergleichsbericht_erzeugen(q.fall, q.vergleich))


@app.get("/api/lauf/vergleichsbericht")
def vergleichsbericht_abrufen(fall: str, vergleich: str, request: Request, sprache: str | None = None,
                              datei: Literal["html", "json", "sha256"] = "html"):
    """Gespeicherter Vergleichsbericht (DE/EN oder älterer HTML-Vergleichsbericht)."""
    code = _sprache_aus_cookie(request) if sprache is None else _gepruefte_sprache(sprache)
    pfad = _fehler(lambda: sp.vergleichsbericht_datei(fall, vergleich, sprache=code, datei=datei))
    kopf = {"Cache-Control": "no-store"}
    if datei == "html":
        kopf["Content-Language"] = "en" if pfad.name.endswith(".en.html") else "de"
        return FileResponse(pfad, media_type="text/html; charset=utf-8", headers=kopf)
    return FileResponse(pfad, filename=pfad.name, headers=kopf,
                        media_type="application/json" if datei == "json" else "text/plain")


@app.get("/api/lauf/bericht")
def lauf_bericht(fall: str, request: Request, sprache: str | None = None,
                 datei: Literal["html", "json", "sha256"] = "html"):
    """Gespeicherter Einzelbericht oder älterer HTML-Laufbericht."""
    code = _sprache_aus_cookie(request) if sprache is None else _gepruefte_sprache(sprache)
    pfad = _fehler(lambda: sp.lauf_bericht_datei(fall, sprache=code, datei=datei))
    kopf = {"Cache-Control": "no-store"}
    if datei == "html":
        kopf["Content-Language"] = "en" if pfad.name.endswith(".en.html") else "de"
        return FileResponse(pfad, media_type="text/html; charset=utf-8", headers=kopf)
    return FileResponse(pfad, filename=pfad.name, headers=kopf,
                        media_type="application/json" if datei == "json" else "text/plain")


@app.get("/api/faelle")
def faelle(standort: str | None = None, sprache: Oberflaechensprache = "de"):
    from .pipeline import lauftitel
    liste = [f for f in _fehler(lambda: sp.faelle(standort))
             if profile.auswahl(profile.AKTUELL.get(), "projekte", f.get("standort_id")) and lauf_erlaubt(f["fall"])]
    d, a = profile.ORDNUNG.get() or {}, profile.AKTEUR.get() or {"id": "admin", "admin": True}
    for f in liste:
        _statusmeldung(f["status"], sprache)
        f["palm_anpassungen"] = sprachmodul.fallanpassungstexte(f, sprache)
        f["titel"] = lauftitel(f.get("standort_id"), f.get("szenario_name"), f.get("modus"),
                               f.get("ensemble"), f.get("titel"), sprache=sprache)
        e = d.get("laufordnung", {}).get(f["fall"]) or {}
        eigen = e.get("ersteller_id") == a["id"]
        ersteller = e.get("ersteller") if a["admin"] else None
        if e.get("ersteller_id") == "altbestand" and ersteller in ("Altbestand – Ersteller nicht erfasst", "legacy_unknown"):
            ersteller = None
        if (ersteller in ("Ehemaliger Zugang", "former_access")
                and za.nach_id(d, e.get("ersteller_id")) is None):
            ersteller = sprachmodul.text("value.creator.former_access", sprache=sprache)
        if ersteller is None:
            key = "value.creator.legacy_unknown" if a["admin"] else "ui.runs.own_work" if eigen else "ui.runs.reference"
            ersteller = sprachmodul.text(key, sprache=sprache)
        # Knopf „Mit größerem Puffer neu anlegen“ (abgebrochene LES): nächste Stufe derselben Karte, None auf der
        # größten (fallrezept.naechste_pufferstufe, creu 25.12.2026)
        if f.get("modus") == "les":
            from klimacheck_core.fallrezept import naechste_pufferstufe, pufferkarte
            f["pufferkarte"] = pufferkarte(f.get("pufferart"))
            f["puffer_groesser"] = naechste_pufferstufe(f.get("pufferart"), f.get("puffer_faktor"))
        f["organisation"] = {"eigen": eigen, "archiviert": e.get("archiviert", False),
                             "freigegeben": not eigen,
                             "ersteller": ersteller}
    return liste


@app.delete("/api/fall")
def fall_loeschen(fall: str, bestaetigung: str = ""):
    """Endgültig löschen: Admin und die Projektleitung an Läufen ihres Projekts (Projektleitung ist Chef, creu
    26.12.2026), beide nur mit der genauen Fallkennung als Bestätigung; sonst archivieren."""
    if bestaetigung != fall or not ((profile.AKTEUR.get() or {}).get("admin") or _leitet_lauf(fall)):
        raise za.KeinZugang("msg.access.delete_run_admin_only",
                              "Endgültiges Löschen nur durch Admin oder Projektleitung mit genauer Fallkennung; sonst archivieren")
    return _fehler(lambda: sp.fall_loeschen(fall))


def _leitet_lauf(fall: str) -> bool:
    try:
        sid = fall_zuordnung(fall)[0]
    except (ValueError, OSError, KeyError, TypeError):
        return False
    d = profile.ORDNUNG.get()
    return sid is not None and bool(d) and _leitet(d, sid)


class Lauf(BaseModel):
    fall: str


class LaufArchiv(BaseModel):
    fall: str
    archiviert: StrictBool = True


@app.post("/api/fall/archiv")
def fall_archiv(q: LaufArchiv):
    def ordnen():
        if sp.lauf_status(q.fall)["zustand"] in ("laeuft", "wartet"):
            raise Meldung("msg.run.archive_while_running",
                          "Laufende oder wartende Simulationen bleiben in der aktiven Übersicht")
        try:
            sid = fall_zuordnung(q.fall)[0]
        except (ValueError, OSError, KeyError, TypeError):
            sid = None
        benutzer_speicher().archivieren(profile.AKTEUR.get(), "laufordnung", q.fall, q.archiviert, sid=sid)
        return {"archiviert": q.archiviert}
    return _fehler(ordnen)


class LaufStart(Lauf):
    # Start von vorn trotz Sicherungsdaten nur mit ausdrücklicher Bestätigung (speicher.sicherung_pruefen)
    sicherung_verwerfen: StrictBool = False


@app.post("/api/lauf")
def lauf_starten(q: LaufStart, request: Request):
    def starten():
        _palm_rezeptfreigabe_pruefen(q.fall, request)
        with ein_lauf_einfach(q.fall):
            return _statusmeldung(sp.lauf_starten(q.fall, sicherung_verwerfen=getattr(q, "sicherung_verwerfen", False)),
                                  _sprache_aus_cookie(request))
    return _fehler(starten)


class WarteschlangenAktion(LaufStart):
    aktion: Literal["override", "pausieren", "fortsetzen", "entfernen", "vorn", "hinten"]


@app.post("/api/admin/warteschlange")
def admin_warteschlange(q: WarteschlangenAktion, request: Request):
    if request.cookies.get(ANSICHT):
        raise profile.Verbotenmeldung("msg.access.admin_view_read_only", "Admin-Ansicht als Zugang: nur lesend")

    def verwalten():
        if sp.k.rolle != "gesamt":
            from .rechenknoten import nicht_verfuegbar
            raise nicht_verfuegbar()
        fall = sp._fall(q.fall)
        if q.aktion == "override":
            return sp.lauf_starten(fall, ressourcen_override=True, sicherung_verwerfen=q.sicherung_verwerfen)
        if q.aktion == "entfernen":
            ws.entfernen(sp.k, fall)
        elif q.aktion in ("pausieren", "fortsetzen"):
            ws.pausieren(sp.k, fall, pausiert=q.aktion == "pausieren")
        else:
            ws.verschieben(sp.k, fall, vorn=q.aktion == "vorn")
        return sp.lauf_status(fall)

    return _fehler(lambda: _statusmeldung(verwalten(), _sprache_aus_cookie(request)))


@app.post("/api/lauf/abbrechen")
def lauf_abbrechen(q: Lauf, request: Request):
    return _fehler(lambda: _statusmeldung(sp.lauf_abbrechen(q.fall), _sprache_aus_cookie(request)))


class LaufAnhalten(BaseModel):
    fall: str
    angehalten: StrictBool


@app.post("/api/lauf/anhalten")
def lauf_anhalten(q: LaufAnhalten, request: Request):
    """Laufenden Lauf schlafen legen (angehalten=true) oder fortsetzen; Reservierung bleibt bestehen."""
    return _fehler(lambda: _statusmeldung(sp.lauf_anhalten(q.fall, q.angehalten), _sprache_aus_cookie(request)))


@app.post("/api/lauf/sichern")
def lauf_sichern(q: Lauf, request: Request):
    """Laufende LES nach einer Sicherung beenden; Kerne und RAM werden frei (docs/laufverwaltung.md)."""
    return _fehler(lambda: _statusmeldung(sp.lauf_sichern(q.fall), _sprache_aus_cookie(request)))


@app.post("/api/lauf/weiterrechnen")
def lauf_weiterrechnen(q: Lauf, request: Request):
    """Lauf ab der letzten Sicherung wieder einreihen (nach Sichern, Abbruch oder Absturz)."""
    def weiterrechnen():
        _palm_rezeptfreigabe_pruefen(q.fall, request)
        with ein_lauf_einfach(q.fall):
            return _statusmeldung(sp.lauf_weiterrechnen(q.fall), _sprache_aus_cookie(request))
    return _fehler(weiterrechnen)


@app.get("/api/lauf")
def lauf_status(fall: str, request: Request, bau: bool = False):
    def lesen():
        sprache = _sprache_aus_cookie(request)
        status = _statusmeldung(sp.lauf_status(fall), sprache)
        if bau and status.get("art") == "fall_bauen" and status.get("phase") != "baut":
            pfad = sp.k.jobs / fall / f"{fall}_fall.json"
            if pfad.is_file():
                f = json.loads(pfad.read_text(encoding="utf-8"))
                f["palm_anpassungen"] = sprachmodul.fallanpassungstexte(f, sprache)
                status["bau"] = f
        return status
    return _fehler(lesen)


def _beobachtungsordner(standort):
    sp._sid(standort)
    if not profile.auswahl(profile.AKTUELL.get(), "projekte", standort):
        raise profile.Verbotenmeldung("msg.access.project_not_assigned", "Projekt ist nicht freigegeben")
    return sp._projekt(standort) / "beobachtungen"


@app.get("/beobachtungen")
def beobachtungen_seite():
    return FileResponse(STATIC / "beobachtungen.html")


@app.get("/beobachtungen.js")
def beobachtungen_skript():
    return FileResponse(STATIC / "beobachtungen.js")


@app.get("/api/beobachtungen")
def beobachtungen_liste(standort: str):
    return _fehler(lambda: beobachtungen.katalog(_beobachtungsordner(standort)))


@app.get("/api/beobachtungen/beispiel")
def beobachtungen_beispiel(standort: str, tag: date):
    _beobachtungsordner(standort)
    ort, _ = sp.standort(standort)
    return Response(beobachtungen.beispiel(ort, tag), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="synthetische-beobachtungen.csv"'})


class BeobachtungImport(BaseModel):
    standort: str
    dateiname: str
    csv: str
    quelle: str
    lizenz: str
    methode: str
    erfasst_am: date
    synthetisch: StrictBool


@app.post("/api/unterricht/beobachtungen")
@app.post("/api/admin/beobachtungen")
def beobachtungen_import(q: BeobachtungImport, request: Request):
    if request.cookies.get(ANSICHT):
        raise profile.Verbotenmeldung("msg.access.admin_view_read_only", "Admin-Ansicht als Zugang: nur lesend")
    konfig = profil_speicher().lesen()
    admin, _, ids = _kurszugang(konfig, request)
    if not admin and not any(
        (konfig["profile"][k]["darstellung"].get("lernpfad") or {}).get("projekt") == q.standort
        for k in ids
    ):
        raise profile.Verbotenmeldung("msg.course.forbidden", "Projekt gehört nicht zum zugewiesenen Kurs")
    herkunft = q.model_dump(mode="json", exclude={"standort", "csv"})
    for k in ("dateiname", "quelle", "lizenz", "methode"):
        wert = herkunft[k].strip()
        if not 0 < len(wert) <= 500:
            raise Meldung("msg.observations.provenance", "Dateiname, Quelle, Lizenz und Methode sind erforderlich")
        herkunft[k] = wert
    return _fehler(lambda: beobachtungen.ablegen(_beobachtungsordner(q.standort), q.csv, herkunft))


@app.get("/api/beobachtungen/vergleich")
def beobachtungen_vergleich(standort: str, reihe: str, fall: str, groesse: Literal["tsurf", "ta2m"],
                             toleranz_s: Annotated[int, Query(ge=0, le=3600)] = 0):
    def lesen():
        ordner = _beobachtungsordner(standort)
        p = profile.AKTUELL.get()
        if not lauf_erlaubt(fall) or not profile.groesse_erlaubt(p, groesse):
            raise profile.Verbotenmeldung("msg.observations.forbidden", "Lauf oder Ausgabegröße nicht freigegeben")
        sid, sz = fall_zuordnung(fall)
        if sid != standort or not profile.szenario_erlaubt(sid, sz):
            raise profile.Verbotenmeldung("msg.observations.forbidden", "Lauf oder Ausgabegröße nicht freigegeben")
        job = sp.k.jobs / sp._fall(fall)
        if sp.lauf_status(fall)["zustand"] != "fertig":
            raise Meldung("msg.observations.run_pending", "Wähle einen abgeschlossenen Lauf")
        herkunft, werte = beobachtungen.daten(ordner, reihe)
        bau = json.loads((job / f"{fall}_fall.json").read_bytes())
        return {"quelle": herkunft, "fall": fall, "groesse": groesse,
                "toleranz_s": toleranz_s,
                "werte": beobachtungen.vergleichen(job, fall, bau, werte, groesse, toleranz_s)}
    return _fehler(lesen)


@app.get("/api/ergebnis/meta")
def ergebnis_meta(fall: str, sprache: Oberflaechensprache = "de"):
    def lesen():
        m = dict(ergebnisse.meta(sp.k.jobs / sp._fall(fall), fall, sprache=sprache))
        m["groessen"] = {g: n for g, n in m["groessen"].items() if profile.groesse_erlaubt(profile.AKTUELL.get(), g)}
        m["entsprechungen"] = {g: ergebnisse.entsprechung(m, g) for g in ergebnisse.GROESSEN
                               if profile.groesse_erlaubt(profile.AKTUELL.get(), g)}
        if not profile.auswahl(profile.AKTUELL.get(), "auswertungen", "tiefe"):
            m["tiefe"] = False
        if not profile.auswahl(profile.AKTUELL.get(), "auswertungen", "schatten"):
            m["palm_schatten"] = None
        return m
    return _fehler(lesen)


def _nullzeit(fn: str) -> float:
    """Ortszeit (h) von t = 0 eines Falls: LES beginnt bei t = 0, Oberflächenmodus endet bei t = 0."""
    import json as jsonmod
    fj = sp.k.jobs / fn / f"{fn}_fall.json"
    d = jsonmod.loads(fj.read_text(encoding="utf-8")) if fj.exists() else {}
    return float(d.get("zeit_null_ortszeit", (d.get("les_ortszeit") or [0])[0]))


def _entsprechung(fall: str, groesse: str) -> str | None:
    """Größe des Vergleichsfalls, die zu `groesse` passt: dieselbe, sonst ohne Mittelung (der
    Oberflächenmodus hat keine Zeitmittel, etwa utci_av -> utci); None, wenn es keine gibt."""
    return ergebnisse.entsprechung(ergebnisse.meta(sp.k.jobs / sp._fall(fall), fall), groesse)


@app.get("/api/ergebnis")
def ergebnis(fall: str, groesse: str, zeit: int = -1, vergleich: str | None = None, sprache: Oberflaechensprache = "de"):
    def lesen():
        f, t = ergebnisse.feld(sp.k.jobs / sp._fall(fall), fall, groesse, zeit)
        aus = {"fall": fall, "groesse": groesse, "zeit_s": t, "feld": _json(f),
               "raumbezug": ergebnisse.raumbezug(sp.k.jobs / sp._fall(fall), fall)}
        # B18: Titel mit der Höhe der zur gewählten Zeit verwendeten Quelle (Maske oder xy-Ausgabe)
        if (titel := ergebnisse.feldtitel(sp.k.jobs / sp._fall(fall), fall, groesse, t, sprache=sprache)):
            aus["titel"] = titel
        if vergleich:
            null = _nullzeit
            ortszeit = null(fall) + t / 3600.0
            mv = ergebnisse.meta(sp.k.jobs / sp._fall(vergleich), vergleich)
            gv = _entsprechung(vergleich, groesse)
            if gv is None:
                raise Meldung("msg.results.quantity_not_in_output", f"{vergleich}: Größe {groesse!r} nicht in der Ausgabe",
                              case_id=vergleich, quantity=groesse)
            zv = mv["zeiten"].get(mv["art"].get(gv, "xy"), [])
            if not zv:
                raise Meldung("msg.results.no_output_for_quantity", f"{vergleich}: keine Ausgabe für {groesse}",
                              case_id=vergleich, quantity=groesse)
            iv = int(np.argmin([abs(null(vergleich) + s / 3600.0 - ortszeit) for s in zv]))
            if abs(null(vergleich) + zv[iv] / 3600.0 - ortszeit) > ergebnisse.VERGLEICHSTOLERANZ_S / 3600.0:
                raise Meldung("msg.results.no_output_at_time", f"{vergleich} hat keine Ausgabe um {ortszeit:.2f} Uhr Ortszeit",
                              case_id=vergleich, local_time_h=float(ortszeit))
            g, tv = ergebnisse.feld(sp.k.jobs / sp._fall(vergleich), vergleich, gv, iv)
            # B18: der zweite Lauf kann eine andere Schichtdicke oder Quelle haben, also eine andere Höhe
            if (titel := ergebnisse.feldtitel(sp.k.jobs / sp._fall(vergleich), vergleich, gv, tv, sprache=sprache)):
                aus["vergleich_titel"] = titel
            raum_a = aus["raumbezug"]
            raum_b = ergebnisse.raumbezug(sp.k.jobs / vergleich, vergleich)
            # Hinweis ohne Sperre bei verschiedener Wind- oder Pufferregel (DECISIONS W2/W3)
            hinweise = ergebnisse.pruefe_vergleichsgitter(
                raum_a, f.shape, raum_b, g.shape, regel_a=ergebnisse.windregel(sp.k.jobs / sp._fall(fall), fall),
                regel_b=ergebnisse.windregel(sp.k.jobs / sp._fall(vergleich), vergleich))
            aus.update(vergleich=vergleich, vergleich_groesse=gv, vergleich_zeit_s=float(zv[iv]), differenz=_json(f - g),
                       vergleich_raumbezug=raum_b, hinweise=[ergebnisse.hinweistext(h, sprache) for h in hinweise])
        return aus
    return _fehler(lesen)


@app.get("/api/ergebnis/schnitte/meta")
def schnitt_meta(fall: str, mittel: bool = True, sprache: Oberflaechensprache = "de"):
    def lesen():
        m = schnitte.meta(sp.k.jobs / sp._fall(fall), fall, mittel, sprache=sprache)
        m["groessen"] = {g: v for g, v in m["groessen"].items() if profile.groesse_erlaubt(profile.AKTUELL.get(), g)}
        return m
    return _fehler(lesen)


@app.get("/api/ergebnis/schnitt")
def schnitt_feld(fall: str, groesse: str, normal: str, position: float, zeit_s: float, mittel: bool = True,
                 sprache: Oberflaechensprache = "de", vegetation: bool = False):
    def lesen():
        job = sp.k.jobs / sp._fall(fall)
        d = schnitte.feld(job, fall, groesse, normal, position, zeit_s, mittel, sprache=sprache)
        d["feld"] = _json(d["feld"])
        if vegetation:
            erlaubt = tuple(g for g in ("pcm_lad", "pcm_bad") if profile.groesse_erlaubt(profile.AKTUELL.get(), g))
            d["vegetation"] = schnitte.vegetation(job, fall, normal, position, d["zeit_s"], mittel=mittel, sprache=sprache, groessen=erlaubt)
            for v in d["vegetation"]["volumen"]:
                v["feld"] = _json(v["feld"], nachkomma=6)
        return d
    return _fehler(lesen)


class Reihe(BaseModel):
    fall: str
    groesse: str
    # {"name", "x", "y"} Punkt oder {"name", "x0", "y0", "x1", "y1"} Fläche in Weltkoordinaten (je Lauf in Zeile und
    # Spalte umgerechnet, ergebnisse.orte_im_lauf, creu 28.12.2026); alte Form mit i, j bzw. i0 … j1 bleibt lesbar
    orte: list[dict]
    vergleich: str | None = None


def _ortswerte(f: np.ndarray, orte: list[dict]) -> list:
    aus = []
    for o in orte:
        if o.get("ausserhalb"):                         # außerhalb des Laufs: kein Wert, nicht verschoben
            aus.append(None)
            continue
        if "i0" in o:
            i0, i1 = sorted((int(o["i0"]), int(o["i1"]))); j0, j1 = sorted((int(o["j0"]), int(o["j1"])))
            a = f[max(i0, 0): i1 + 1, max(j0, 0): j1 + 1]
            with np.errstate(all="ignore"):
                v = float(np.nanmean(a)) if np.isfinite(a).any() else np.nan
        else:
            i, j = int(o["i"]), int(o["j"])
            v = float(f[i, j]) if 0 <= i < f.shape[0] and 0 <= j < f.shape[1] else np.nan
        aus.append(round(v, 2) if np.isfinite(v) else None)
    return aus


def _reihe(fall: str, groesse: str, orte: list[dict]) -> dict:
    job = sp.k.jobs / sp._fall(fall)
    m = ergebnisse.meta(job, fall)
    if groesse not in m["groessen"]:
        raise Meldung("msg.results.quantity_not_in_output", f"{fall}: Größe {groesse!r} nicht in der Ausgabe", case_id=fall, quantity=groesse)
    zeiten = m["zeiten"][m["art"][groesse]]
    h0 = _nullzeit(fall)
    orte = ergebnisse.orte_im_lauf(job, fall, orte)        # Weltkoordinaten je Lauf (creu 28.12.2026)
    if groesse == "sun_hours":
        kurve = ergebnisse.sonnenstunden_daten(job, fall)["kurve"]
        werte = [_ortswerte(kurve[k], orte) for k in range(len(zeiten))]
    else:
        werte = [_ortswerte(ergebnisse.feld(job, fall, groesse, k)[0], orte) for k in range(len(zeiten))]
    return {"fall": fall, "ortszeit": [round(h0 + s / 3600.0, 3) for s in zeiten],
            "werte": [list(w) for w in zip(*werte)] if werte else [[] for _ in orte],
            "ausserhalb": [bool(o.get("ausserhalb")) for o in orte]}


class Bilanz(BaseModel):
    fall: str
    ort: dict                        # ein Messpunkt oder eine Fläche wie in Reihe.orte


class Tiefe(BaseModel):
    fall: str
    ort: dict


@app.post("/api/ergebnis/tiefe")
def ergebnis_tiefe(b: Tiefe):
    """Bodentemperatur nach Tiefe an einem Ort für alle Ausgabezeiten (Ortszeit)."""
    def lesen():
        d = ergebnisse.tiefe(sp.k.jobs / sp._fall(b.fall), b.fall, b.ort)
        h0 = _nullzeit(b.fall)
        return {"fall": b.fall, "ort": b.ort, "tiefe_m": d["tiefe_m"],
                "ortszeit": [round(h0 + s / 3600.0, 3) for s in d["zeiten"]], "werte": d["werte"]}
    return _fehler(lesen)


@app.post("/api/ergebnis/bilanz")
def ergebnis_bilanz(b: Bilanz, sprache: Oberflaechensprache = "de"):
    """Energiebilanz der Oberfläche (Strahlungsbilanz, fühlbar, latent, Boden) über den Tag an einem Ort."""
    def lesen():
        m = ergebnisse.meta(sp.k.jobs / sp._fall(b.fall), b.fall, sprache=sprache)
        da = [g for g in ergebnisse.BILANZ if g in m["groessen"]]
        if not da:
            raise Meldung("msg.results.no_energy_balance", f"{b.fall}: keine Energiebilanz in der Ausgabe (rad_net*, shf*, qsws*, ghf*)", case_id=b.fall)
        serien = {g: _reihe(b.fall, g, [b.ort]) for g in da}
        return {"fall": b.fall, "ort": b.ort,
                "serien": {g: {"titel": m["groessen"][g], "ortszeit": s["ortszeit"], "werte": s["werte"][0]}
                           for g, s in serien.items()}}
    return _fehler(lesen)


@app.post("/api/ergebnis/reihe")
def ergebnis_reihe(r: Reihe, sprache: Oberflaechensprache = "de"):
    """Tagesgang an Messpunkten (Zellwert) oder Flächen (Mittel) für eine Größe, optional mit Vergleich."""
    def lesen():
        if not r.orte or len(r.orte) > 20:
            raise Meldung("msg.results.location_count", "1 bis 20 Messpunkte oder Flächen", min_count=1, max_count=20)
        aus = {"groesse": r.groesse, "orte": [o.get("name", "") for o in r.orte], "simulation": _reihe(r.fall, r.groesse, r.orte)}
        gv = _entsprechung(r.vergleich, r.groesse) if r.vergleich else None
        if r.vergleich and gv is None:                    # Tagesgang trotzdem, ohne Vergleich
            aus["hinweis"] = sprachmodul.text("msg.results.comparison_lacks_quantity", {"case_id": r.vergleich}, sprache)
        elif r.vergleich:
            a, b = (ergebnisse.raumbezug(sp.k.jobs / sp._fall(f), f, mit_form=True) for f in (r.fall, r.vergleich))
            hinweise = ergebnisse.pruefe_vergleichsgitter(
                a, a.get('form'), b, b.get('form'), regel_a=ergebnisse.windregel(sp.k.jobs / sp._fall(r.fall), r.fall),
                regel_b=ergebnisse.windregel(sp.k.jobs / sp._fall(r.vergleich), r.vergleich))
            # weitere Hinweise je als eigene Zeile (hinweise); hinweis bleibt wie bisher
            aus["hinweise"] = [ergebnisse.hinweistext(h, sprache) for h in hinweise]
            v = _reihe(r.vergleich, gv, r.orte)
            if gv != r.groesse:
                aus["hinweis"] = sprachmodul.text("msg.results.comparison_instantaneous", {"case_id": r.vergleich}, sprache)
            aus["vergleich"] = v
            # Differenz zur gleichen Ortszeit (bis ergebnisse.VERGLEICHSTOLERANZ_S, wie bei den Karten)
            diff = []
            for werte_a, werte_b in zip(aus["simulation"]["werte"], v["werte"]):
                zeile = []
                for h, a in zip(aus["simulation"]["ortszeit"], werte_a):
                    k = int(np.argmin([abs(h - hv) for hv in v["ortszeit"]])) if v["ortszeit"] else -1
                    b = (werte_b[k] if k >= 0 and abs(v["ortszeit"][k] - h) <= ergebnisse.VERGLEICHSTOLERANZ_S / 3600.0
                         else None)
                    zeile.append(None if a is None or b is None else round(a - b, 2))
                diff.append(zeile)
            aus["differenz"] = diff
        return aus
    return _fehler(lesen)


class BatchEintrag(BaseModel):
    zweck: str | None = None
    tags: list[str] | None = None
    szenario: str = "ist"
    einstellungen: dict = {}


class NeuerBatch(BaseModel):
    name: str
    standort: str
    eintraege: list[BatchEintrag]
    notiz: str = ""


@app.get("/api/batches")
def batches(standort: str | None = None):
    return [b for b in _fehler(lambda: bt.liste(standort)) if profile.auswahl(profile.AKTUELL.get(), "projekte", b["standort"]) and
            all(lauf_erlaubt(e["fall"]) for e in bt._lesen(b["name"])["eintraege"])]


@app.post("/api/batch")
def batch_anlegen(q: NeuerBatch):
    def anlegen():
        p = profile.AKTUELL.get()
        werte = [profile.einstellungen(p, e.einstellungen) for e in q.eintraege]
        d = bt.anlegen(q.name, q.standort, [dict(e.model_dump(), einstellungen=_reihe_kennung(w))
                                          for e, w in zip(q.eintraege, werte)], q.notiz)
        for e in d["eintraege"]:
            lauf_erfassen(e)
        if p is not None:
            for e, w in zip(d["eintraege"], werte):
                profile.snapshot(sp, e["fall"], w, q.standort)
        return d
    return _fehler(anlegen)


@app.get("/api/batch")
def batch_status(name: str, request: Request):
    sprache = _sprache_aus_cookie(request)
    d = _fehler(lambda: bt.status(name, sprache=sprache))
    for e in d["eintraege"]:
        _statusmeldung(e["status"], sprache)
    return d


class BatchName(BaseModel):
    name: str


@app.post("/api/batch/start")
def batch_starten(q: BatchName, request: Request):
    status = _fehler(lambda: bt.starten(q.name, fall_pruefen=lambda fall: _palm_rezeptfreigabe_pruefen(fall, request)))
    sprache = _sprache_aus_cookie(request)
    for e in status.get("eintraege", ()):
        _statusmeldung(e["status"], sprache)
    return _statusmeldung(status, sprache)


@app.delete("/api/batch")
def batch_loeschen(name: str):
    return _fehler(lambda: bt.loeschen(name))
