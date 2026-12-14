"""Zugangsmodell 2: ein Zugang, ein Eigentümer je Projekt, Legacy für alle (Festlegung 21.11.2026).

Ein **Zugang** (Person oder Gruppe) hat Loginname, Passwort (nur als scrypt-Hash), Unterrichtsprofil
(was er tun darf: Lernpfad, Auswahl, Rechte), Bereich und den Schalter Beobachter. Ein **Projekt** hat
genau einen Eigentümer-Zugang (oder keinen: dann nur Admin) sowie eine Freigabe seines Ist:
``keine``, ``bereich`` (Zugänge desselben Bereichs) oder ``alle``.

Sichtbarkeit:

- **Legacy** (``legacy_hof``) sieht jeder Zugang: den Stamm (festgelegte Szenarien und Läufe) und seine
  eigenen daraus abgeleiteten Szenarien und Läufe. Ableitungen anderer bleiben privat.
- **Eigene Projekte**: alles, alle Szenarien und Läufe.
- **Freigegebene fremde Projekte**: nur das Ist und dessen fertige Läufe, nur lesend; Vorlage für eine
  eigene Kopie.
- **Gezielte Projektfreigaben** legen sichtbare und bearbeitbare Szenarien je Zugang fest.
- **Nur zugewiesene Projekte** begrenzt einen Zugang auf seine gezielten Freigaben.
- **Gast** sieht gezielte Freigaben und den Legacy-Stamm lesend, ohne Exportrechte.
- **Beobachter** sehen zusätzlich alles lesend, verwalten aber nichts.
- Sonst nichts. Die Verwaltung (Admin) ist eine eigene Anmeldung und nicht Teil dieses Moduls.

Das Ist eines Projekts darf der Eigentümer nur bearbeiten, solange es nicht freigegeben und keine
Kopie ist (eigenes, von Grund auf angelegtes Projekt). Freigegebene Stände bleiben stabil.

Das Modul ist frei von Web-Abhängigkeiten, damit die Regeln ohne Server prüfbar sind.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import json
import re
import secrets
import string
import uuid
from datetime import datetime, timezone

from klimacheck_core.meldungen import Meldung

from . import profile as profile_modul

VERSION = 2
LEGACY = "legacy_hof"
FREIGABEN = ("keine", "bereich", "alle")
LOGIN = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,39}$")
KENNUNG = re.compile(r"^[a-z0-9_]{1,40}$")
SZENARIO = re.compile(r"[a-z0-9_]{1,24}")
HAUPT = "haupt"


# ---------------------------------------------------------------- Passwort

PASSWORT_SONDERZEICHEN = '_-!"§$%&/()=?+#'
PASSWORT_GRUPPEN = (string.ascii_uppercase, string.ascii_lowercase, string.digits, PASSWORT_SONDERZEICHEN)
PASSWORT_ZEICHEN = frozenset("".join(PASSWORT_GRUPPEN))


def passwort_manuell_pruefen(passwort: str) -> str:
    if not isinstance(passwort, str) or not 8 <= len(passwort) <= 200:
        raise Meldung("msg.access.password_length", "Passwort: 8 bis 200 Zeichen", min_length=8, max_length=200)
    zeichen = set(passwort)
    if not zeichen <= PASSWORT_ZEICHEN or any(zeichen.isdisjoint(gruppe) for gruppe in PASSWORT_GRUPPEN):
        raise Meldung("msg.access.password_characters",
                      "Verwende A–Z, a–z, 0–9 und die erlaubten Sonderzeichen, mindestens eines je Gruppe.",
                      special_chars=PASSWORT_SONDERZEICHEN)
    return passwort


def passwort_hash(passwort: str, *, n: int = 2 ** 14, r: int = 8, p: int = 1) -> str:
    if not isinstance(passwort, str) or len(passwort) < 8 or len(passwort) > 200:
        raise Meldung("msg.access.password_length", "Passwort: 8 bis 200 Zeichen", min_length=8, max_length=200)
    salz = secrets.token_bytes(16)
    h = hashlib.scrypt(passwort.encode(), salt=salz, n=n, r=r, p=p, dklen=32)
    b = lambda x: base64.b64encode(x).decode()
    return f"scrypt${n}${r}${p}${b(salz)}${b(h)}"


def passwort_pruefen(passwort: str, gespeichert: str) -> bool:
    try:
        art, n, r, p, salz, h = gespeichert.split("$")
        if art != "scrypt":
            return False
        neu = hashlib.scrypt(str(passwort).encode(), salt=base64.b64decode(salz), n=int(n), r=int(r), p=int(p),
                             dklen=len(base64.b64decode(h)))
        return hmac.compare_digest(neu, base64.b64decode(h))
    except (ValueError, TypeError):
        return False


def hash_gueltig(gespeichert: str) -> bool:
    """Form eines Hashs aus passwort_hash (scrypt$n$r$p$salz$hash), ohne ein Passwort zu prüfen."""
    try:
        art, n, r, p, salz, h = str(gespeichert).split("$")
        return (art == "scrypt" and int(n) >= 2 ** 14 and int(r) > 0 and int(p) > 0
                and len(base64.b64decode(salz, validate=True)) >= 16 and len(base64.b64decode(h, validate=True)) >= 32)
    except (ValueError, TypeError):
        return False


def startpasswort() -> str:
    """Lesbares Startpasswort für die Admin-Vergabe (wird nur einmal angezeigt)."""
    return secrets.token_urlsafe(12)


# ---------------------------------------------------------------- Datenmodell

def leer() -> dict:
    return {"version": VERSION, "bereiche": {HAUPT: {"name": "Allgemein", "obergruppe": None}},
            "zugaenge": {}, "projekte": {},
            "legacy": {"projekt": LEGACY, "stamm_szenarien": ["ist"], "stamm_laeufe": []},
            "szenarioeigentum": {}, "laufordnung": {}}


def zugang_neu(login: str, passwort: str, nutzervorlage: str, *, bereich: str = HAUPT, beobachter: bool = False,
               alias: str | None = None) -> dict:
    if not LOGIN.match(login or ""):
        raise Meldung("msg.access.login_name_invalid", "Loginname: Kleinbuchstaben, Ziffern, _ . -; 2 bis 40 Zeichen", min_length=2, max_length=40)
    return {"id": uuid.uuid4().hex, "login": login, "passwort": passwort_hash(passwort), "nutzervorlage": nutzervorlage,
            "abweichungen": {}, "bereich": bereich, "beobachter": bool(beobachter), "aktiv": True,
            "alias": alias or login, "sitzungsrevision": 1}


# ---------------------------------------------------------------- Nutzervorlage plus Abweichungen
# „Nutzervorlage“ ist ein Profil der Profildatei, auf das ein Zugang verweist; nicht die Projektrolle „vorlage“
# (rolle) und nicht die Lernwegvorlagen. In Schritt 1 nehmen die Abweichungen nur Rechte auf.

# Felder, in denen ein Zugang von seiner Rolle abweichen kann (Schritt 2, DECISIONS 14.12.2026). Projekte fehlen:
# Die sichtbaren Projekte setzt die Zuordnung. Ein Wert ersetzt das Rollenfeld ganz; ENTFERNEN nimmt ein optionales
# Feld der Rolle (z. B. einen Lernpfad) für diesen Zugang heraus.
PROFILFELDER = {"darstellung": ("modus", "wechsel", "ablauf", "assistent", "kartentitel", "lernpfad"),
                "unterricht": ("werkzeuge", "materialien", "baumvorlagen", "wetter", "auswertungen",
                               "baumparameter_frei"),
                "rechnung": ("profil", "werte", "veraenderbar")}
ENTFERNEN = {"$entfernen": True}
OPTIONAL = {("darstellung", k) for k in ("ablauf", "assistent", "kartentitel", "lernpfad")} | {
    ("unterricht", "baumparameter_frei")}


def abweichungen_pruefen(abw) -> None:
    if not isinstance(abw, dict) or set(abw) - {"rechte", "profil"}:
        raise ValueError("deviations: only 'rechte' and 'profil' allowed")
    rechte = abw.get("rechte", {})
    if (not isinstance(rechte, dict) or not rechte and "rechte" in abw
            or any(k not in profile_modul.RECHTE or type(v) is not bool for k, v in rechte.items())):
        raise ValueError("deviations: 'rechte' maps known permissions to true/false")
    profil = abw.get("profil", {})
    if not isinstance(profil, dict) or not profil and "profil" in abw or set(profil) - set(PROFILFELDER):
        raise ValueError("deviations: 'profil' maps display/teaching/calculation sections")
    for bereich, felder in profil.items():
        if (not isinstance(felder, dict) or not felder or set(felder) - set(PROFILFELDER[bereich])
                or any(v == ENTFERNEN and (bereich, k) not in OPTIONAL for k, v in felder.items())):
            raise ValueError(f"deviations: invalid fields in profil.{bereich}")


def profil_abweichungen(abweichungen: dict) -> int:
    """Zahl der abweichenden Felder eines Zugangs (Rechte einzeln gezählt)."""
    return len(abweichungen.get("rechte", {})) + sum(len(f) for f in abweichungen.get("profil", {}).values())


def wirksames_profil(nutzervorlage: dict, abweichungen: dict) -> dict:
    """Profil der Nutzervorlage mit den Abweichungen des Zugangs; Rechte in der Reihenfolge von profile.RECHTE."""
    p = copy.deepcopy(nutzervorlage)
    for bereich, felder in abweichungen.get("profil", {}).items():
        for k, v in felder.items():
            if v == ENTFERNEN:
                p[bereich].pop(k, None)
            else:
                p[bereich][k] = copy.deepcopy(v)
    abw = abweichungen.get("rechte", {})
    if abw:
        p["rechte"] = [r for r in profile_modul.RECHTE if abw.get(r, r in nutzervorlage["rechte"])]
    return p


def profil_abweichen(z: dict, nutzervorlage: dict, profil, lernpfade: dict | None = None) -> dict:
    """Feldabweichungen des Zugangs ganz ersetzen; Einträge gleich der Rolle entfallen.

    ``profil`` hat die Form {bereich: {feld: wert}}; ein fehlendes Feld bedeutet „wie die Rolle“ (Zurücknahme). Das
    wirksame Profil muss das Profilschema erfüllen. Rückgabe: die gespeicherten Feldabweichungen.
    """
    try:
        abweichungen_pruefen({"profil": profil} if profil else {})
    except ValueError as e:
        raise Meldung("msg.access.deviation_invalid", "Abweichung vom Rollenwert ist ungültig",
                      nur_protokoll={"diagnostic_detail": str(e)}) from e
    neu = {}
    for bereich, felder in profil.items():
        for k, v in felder.items():
            hat = k in nutzervorlage[bereich]
            if (v == ENTFERNEN and not hat) or (v != ENTFERNEN and hat and nutzervorlage[bereich][k] == v):
                continue
            neu.setdefault(bereich, {})[k] = copy.deepcopy(v)
    rest = {k: v for k, v in z["abweichungen"].items() if k != "profil"}
    probe = wirksames_profil(nutzervorlage, {**rest, "profil": neu} if neu else rest)
    probe["rechte"] = [r for r in probe["rechte"] if r not in profile_modul.NUR_AM_ZUGANG]
    try:
        profile_modul.pruefe({"version": 1, "profile": {"zugang": probe}, "lernpfade": lernpfade or {}})
    except profile_modul.Strukturfehler as e:
        raise Meldung("msg.access.deviation_invalid", "Abweichung vom Rollenwert ist ungültig",
                      nur_protokoll={"diagnostic_detail": str(e)}) from e
    z["abweichungen"] = {**rest, "profil": neu} if neu else rest
    return neu


def rechte_abweichen(z: dict, nutzervorlage: dict, rechte: dict) -> dict:
    """Rechte am Zugang setzen; ein Eintrag gleich der Nutzervorlage entfällt. Rückgabe: geänderte Rechte."""
    if not isinstance(rechte, dict) or any(k not in profile_modul.RECHTE or type(v) is not bool
                                           for k, v in rechte.items()):
        raise Meldung("msg.access.rights_invalid", "Rechte: bekannte Rechte mit wahr oder falsch")
    vorher = set(wirksames_profil(nutzervorlage, z["abweichungen"])["rechte"])
    abw = {**z["abweichungen"].get("rechte", {}), **rechte}
    abw = {k: v for k, v in abw.items() if v != (k in nutzervorlage["rechte"])}
    rest = {k: v for k, v in z["abweichungen"].items() if k != "rechte"}
    z["abweichungen"] = {**rest, "rechte": abw} if abw else rest
    nachher = set(wirksames_profil(nutzervorlage, z["abweichungen"])["rechte"])
    return {r: r in nachher for r in vorher ^ nachher}


def nutzervorlage_migrieren(alt: dict) -> tuple[dict, dict]:
    """Zugangsdatei mit ``profil``/``palm_experte`` -> ``nutzervorlage``/``abweichungen``; Eingabe bleibt unverändert."""
    if any("nutzervorlage" in z for z in alt.get("zugaenge", {}).values()):
        raise ValueError("already in the new format")
    neu = copy.deepcopy(alt)
    experten = 0
    for z in neu["zugaenge"].values():
        z["nutzervorlage"] = z.pop("profil")
        experte = z.pop("palm_experte", False)
        z["abweichungen"] = {"rechte": {"palm_bearbeiten": True}} if experte is True else {}
        experten += experte is True
    return pruefe(neu), {"zugaenge": len(neu["zugaenge"]), "palm_bearbeiten": experten}


def nutzerdateifehler(diagnose: str, detail: str = "Die Zugangsdatei ist ungültig") -> Meldung:
    return Meldung("msg.access.user_file_invalid", detail, nur_protokoll={"diagnostic_detail": diagnose})


def pruefe(d: dict) -> dict:
    """Struktur des Zugangsmodells prüfen und technische Details intern halten."""
    try:
        return _struktur(d)
    except (ValueError, AttributeError, KeyError, TypeError) as e:
        raise nutzerdateifehler(str(e)) from e


def _struktur(d: dict) -> dict:
    if d.get("version") != VERSION:
        raise ValueError("Account file must use access model 2")
    bereiche = d.get("bereiche", {})
    for b, e in bereiche.items():
        if not KENNUNG.match(b) or not isinstance(e.get("name"), str):
            raise ValueError(f"Area {b!r}: ID and name required")
        if e.get("obergruppe") is not None and e["obergruppe"] not in bereiche:
            raise ValueError(f"Area {b}: parent area {e['obergruppe']} is missing")
    ids, logins = set(), set()
    for key, z in d["zugaenge"].items():
        if key != z.get("login") or not LOGIN.match(key):
            raise ValueError(f"Account {key!r}: key must be the login name")
        for feld in ("id", "passwort", "nutzervorlage", "abweichungen", "bereich", "sitzungsrevision"):
            if feld not in z:
                raise ValueError(f"Account {key}: missing field {feld}")
        if "profil" in z or "palm_experte" in z:
            raise ValueError(f"Account {key}: previous format (profil/palm_experte) is not read")
        abweichungen_pruefen(z["abweichungen"])
        if z["bereich"] not in bereiche:
            raise ValueError(f"Account {key}: area {z['bereich']} is unknown")
        if z["id"] in ids:
            raise ValueError(f"Account {key}: duplicate ID")
        ids.add(z["id"]); logins.add(key)
        if type(z.get("beobachter", False)) is not bool or type(z.get("aktiv", True)) is not bool:
            raise ValueError(f"Account {key}: flags must be boolean")
        if any(type(z.get(feld, False)) is not bool for feld in ("nur_zugewiesen", "gast")):
            raise ValueError(f"Account {key}: project scope and guest setting must be boolean")
        if z.get("startprojekt") is not None:
            projektkennung(z["startprojekt"])
        h = z.get("hinweise")
        if h is not None and not (isinstance(h, dict) and set(h) == {"fassung", "bestaetigt_utc"}
                                  and all(isinstance(v, str) and 0 < len(v) <= 40 for v in h.values())):
            raise ValueError(f"Account {key}: invalid privacy acknowledgement")
    for sid, p in d["projekte"].items():
        if not KENNUNG.match(sid):
            raise ValueError(f"Project {sid!r}: invalid ID")
        if p.get("eigentuemer") is not None and p["eigentuemer"] not in ids:
            raise ValueError(f"Project {sid}: owner is not an account")
        if p.get("freigabe", "keine") not in FREIGABEN:
            raise ValueError(f"Project {sid}: unknown sharing setting {p.get('freigabe')!r}")
        if p.get("bereich", HAUPT) not in bereiche:
            raise ValueError(f"Project {sid}: area {p.get('bereich')} is unknown")
        freigaben = p.get("szenariofreigaben", {})
        if freigaben and sid == d["legacy"]["projekt"]:
            raise ValueError("Legacy project: explicit scenario sharing is unavailable")
        for uid, g in freigaben.items():
            if uid not in ids or set(g) != {"sichtbar", "bearbeitbar"}:
                raise ValueError(f"Project {sid}: invalid account grant")
            if not all(isinstance(g[k], list) and all(isinstance(n, str) and SZENARIO.fullmatch(n) for n in g[k]) for k in g):
                raise ValueError(f"Project {sid}: invalid scenario list")
            if not g["sichtbar"] or "ist" in g["bearbeitbar"] or not set(g["bearbeitbar"]) <= set(g["sichtbar"]):
                raise ValueError(f"Project {sid}: incompatible scenario scopes")
    lg = d["legacy"]
    if not isinstance(lg.get("stamm_szenarien"), list) or not isinstance(lg.get("stamm_laeufe"), list):
        raise ValueError("Legacy baseline: expected lists")
    return d


def nach_id(d: dict, zid: str) -> dict | None:
    return next((z for z in d["zugaenge"].values() if z["id"] == zid), None)


def projekt(d: dict, sid: str) -> dict:
    return d["projekte"].get(sid) or {"eigentuemer": None, "bereich": HAUPT, "freigabe": "keine"}


# ---------------------------------------------------------------- Rollen und Sichtbarkeit

def nur_zugewiesen(z: dict) -> bool:
    return z.get("gast", False) or z.get("nur_zugewiesen", False)


def rolle(d: dict, z: dict, sid: str) -> str | None:
    """Beziehung eines Zugangs zu einem Projekt."""
    p = projekt(d, sid)
    zugewiesen = z["id"] in p.get("szenariofreigaben", {})
    if nur_zugewiesen(z):
        if z.get("gast") and sid == d["legacy"]["projekt"]:
            return "legacy_stamm"
        return "zugewiesen" if zugewiesen else None
    if sid == d["legacy"]["projekt"]:
        return "legacy"
    if p.get("eigentuemer") == z["id"]:
        return "eigentum"
    if zugewiesen:
        return "zugewiesen"
    f = p.get("freigabe", "keine")
    if f == "alle" or (f == "bereich" and p.get("bereich", HAUPT) == z.get("bereich", HAUPT)):
        return "vorlage"
    if z.get("beobachter"):
        return "beobachter"
    return None


def sichtbare_projekte(d: dict, z: dict, alle: list[str]) -> list[str]:
    reihenfolge = {"legacy": 0, "legacy_stamm": 0, "eigentum": 1, "zugewiesen": 2, "vorlage": 3, "beobachter": 4}
    treffer = [(reihenfolge[r], sid) for sid in alle if (r := rolle(d, z, sid))]
    return [sid for _, sid in sorted(treffer)]


def _ersteller(d, feld, key):
    e = d.get(feld, {}).get(key)
    return e.get("ersteller_id") if e else None


def szenario_sichtbar(d: dict, z: dict, sid: str, name: str) -> bool:
    r = rolle(d, z, sid)
    if r == "zugewiesen":
        return name in projekt(d, sid)["szenariofreigaben"][z["id"]]["sichtbar"]
    if r in ("eigentum", "beobachter"):
        return True
    if r == "legacy_stamm":
        return name in d["legacy"]["stamm_szenarien"]
    if r == "legacy":
        return name in d["legacy"]["stamm_szenarien"] or _ersteller(d, "szenarioeigentum", f"{sid}/{name}") == z["id"]
    if r == "vorlage":
        return name == "ist"
    return False


def szenario_bearbeitbar(d: dict, z: dict, sid: str, name: str) -> bool:
    if z.get("beobachter") or z.get("gast"):
        return False
    r = rolle(d, z, sid)
    if r == "zugewiesen":
        return name in projekt(d, sid)["szenariofreigaben"][z["id"]]["bearbeitbar"]
    if r == "eigentum":
        if name != "ist":
            return True
        p = projekt(d, sid)
        return p.get("freigabe", "keine") == "keine" and not p.get("kopie_von")
    if r == "legacy":
        return name not in d["legacy"]["stamm_szenarien"] and _ersteller(d, "szenarioeigentum", f"{sid}/{name}") == z["id"]
    return False


def szenario_anlegen_erlaubt(d: dict, z: dict, sid: str) -> bool:
    """Neue Szenarien: im eigenen Projekt und in Legacy (dort privat)."""
    return rolle(d, z, sid) in ("eigentum", "legacy")


def lauf_sichtbar(d: dict, z: dict, fall: str, sid: str | None, szenario: str | None, fertig: bool) -> bool:
    if sid is None:
        return not nur_zugewiesen(z) and (bool(z.get("beobachter")) or _ersteller(d, "laufordnung", fall) == z["id"])
    r = rolle(d, z, sid)
    if r == "zugewiesen":
        return fertig and szenario_sichtbar(d, z, sid, szenario)
    if r == "legacy_stamm":
        return fertig and fall in d["legacy"]["stamm_laeufe"] and szenario_sichtbar(d, z, sid, szenario)
    if nur_zugewiesen(z):
        return False
    if r in ("eigentum", "beobachter"):
        return True
    if _ersteller(d, "laufordnung", fall) == z["id"]:
        return True
    if r == "legacy":
        return fall in d["legacy"]["stamm_laeufe"]
    if r == "vorlage":
        return szenario == "ist" and fertig
    return False


def lauf_schreibbar(d: dict, z: dict, fall: str, sid: str | None) -> bool:
    """Löschen, Archivieren, Neustart: Ersteller oder Eigentümer des Projekts; Stamm nie."""
    if nur_zugewiesen(z) or (sid is not None and rolle(d, z, sid) == "zugewiesen") or fall in d["legacy"]["stamm_laeufe"]:
        return False
    return _ersteller(d, "laufordnung", fall) == z["id"] or (sid is not None and rolle(d, z, sid) == "eigentum")


# ---------------------------------------------------------------- Verwaltung

def jetzt() -> str:
    return datetime.now(timezone.utc).isoformat()


def eintragen(d: dict, feld: str, key: str, z: dict, **extra) -> None:
    """Ersteller festhalten (Information und private Legacy-Ableitungen)."""
    d.setdefault(feld, {}).setdefault(key, {"ersteller_id": z["id"], "ersteller": z.get("alias") or z["login"],
                                            "erstellt": jetzt(), **extra})


def klonen(d: dict, quelle: str, login: str) -> tuple[dict, str]:
    """Zugang mit gleicher Nutzervorlage, Abweichungen (ohne Expertenmodus), Bereich und Beobachter-Schalter;
    neues Login und Passwort, kein Eigentum."""
    q = d["zugaenge"].get(quelle)
    if q is None:
        raise Meldung("msg.access.admin_access_not_found", f"Zugang {quelle} gibt es nicht", login=quelle)
    if login in d["zugaenge"]:
        raise Meldung("msg.access.login_name_taken", "Loginname ist vergeben", login=login)
    pw = startpasswort()
    z = zugang_neu(login, pw, q["nutzervorlage"], bereich=q["bereich"], beobachter=q.get("beobachter", False))
    rechte = {k: v for k, v in q["abweichungen"].get("rechte", {}).items() if k not in profile_modul.NUR_AM_ZUGANG}
    z["abweichungen"] = ({"rechte": rechte} if rechte else {}) | (
        {"profil": copy.deepcopy(q["abweichungen"]["profil"])} if q["abweichungen"].get("profil") else {})
    if q.get("gast"):
        z["gast"] = True
    d["zugaenge"][login] = z
    return z, pw


def passwort_setzen(d: dict, login: str, passwort: str) -> None:
    z = d["zugaenge"][login]
    z["passwort"] = passwort_hash(passwort)
    z["sitzungsrevision"] += 1


# ---------------------------------------------------------------- Anmeldung und Sitzung

COOKIE = "kc_zugang2"
GUELTIG_S = 30 * 24 * 3600


class KeinZugang(Meldung):
    """Anmeldung fehlt, ist abgelaufen oder passt nicht mehr zum Zugang."""


def _sitzungssignatur(inhalt: str, z: dict, geheim: str) -> str:
    if not geheim:
        raise KeinZugang("msg.access.session_key_missing", "Server ohne Adminpasswort: keine Sitzungen", env_var="KC_SITZUNG_SCHLUESSEL")
    # Der Passwort-Hash geht in den Schlüssel ein: neues Passwort beendet alle Sitzungen des Zugangs.
    k = hmac.new(geheim.encode(), b"kc-zugang-v2\0" + z["passwort"].encode(), hashlib.sha256).digest()
    return hmac.new(k, inhalt.encode(), hashlib.sha256).hexdigest()


def sitzung(z: dict, geheim: str, jetzt_s: int) -> str:
    inhalt = base64.urlsafe_b64encode(json.dumps({"id": z["id"], "rev": z["sitzungsrevision"],
                                                  "bis": jetzt_s + GUELTIG_S}, separators=(",", ":")).encode())
    inhalt = inhalt.decode().rstrip("=")
    return "v2." + inhalt + "." + _sitzungssignatur(inhalt, z, geheim)


_BLIND = None


def anmelden(d: dict, login: str, passwort: str, geheim: str, jetzt_s: int) -> tuple[dict, str]:
    """Login und Passwort prüfen; bei unbekanntem Login gleich lange rechnen (kein Hinweis auf Logins)."""
    global _BLIND
    z = d["zugaenge"].get((login or "").strip().lower())
    if z is None:
        _BLIND = _BLIND or passwort_hash("blindpasswort")
        passwort_pruefen(passwort or "", _BLIND)
        raise KeinZugang("msg.access.login_failed", "Login oder Passwort falsch")
    if not passwort_pruefen(passwort or "", z["passwort"]) or not z.get("aktiv", True):
        raise KeinZugang("msg.access.login_failed", "Login oder Passwort falsch")
    return z, sitzung(z, geheim, jetzt_s)


def aufloesen(d: dict, cookie: str | None, geheim: str, jetzt_s: int) -> dict:
    try:
        if not cookie or len(cookie) > 1024:
            raise ValueError
        version, inhalt, sig = cookie.split(".")
        if version != "v2":
            raise ValueError
        x = json.loads(base64.urlsafe_b64decode(inhalt + "=" * (-len(inhalt) % 4)))
        if set(x) != {"id", "rev", "bis"} or type(x["bis"]) is not int or not jetzt_s < x["bis"] <= jetzt_s + GUELTIG_S:
            raise ValueError
        z = nach_id(d, x["id"])
        if (z is None or not z.get("aktiv", True) or x["rev"] != z["sitzungsrevision"]
                or not hmac.compare_digest(sig.encode(), _sitzungssignatur(inhalt, z, geheim).encode())):
            raise ValueError
        return z
    except (ValueError, KeyError, TypeError, UnicodeError):
        raise KeinZugang("msg.access.login_required", "Anmeldung erforderlich") from None


# ---------------------------------------------------------------- Zuordnung für die Weboberfläche

def zuordnung(d: dict, z: dict, nutzervorlage: dict, alle: list[str], szenarien) -> dict:
    """Sicht eines Zugangs in der Form, die Server und Oberfläche erwarten.

    ``szenarien(sid)`` liefert die vorhandenen Szenarien eines Projekts. ``nutzervorlage`` ist das Profil,
    auf das der Zugang verweist; mit seinen Abweichungen ergibt es das wirksame Profil (``wirksames_profil``). Es
    bestimmt nur die Fähigkeiten, seine Projektliste wird durch die sichtbaren Projekte ersetzt.
    """
    grenzen = {}
    for sid in sichtbare_projekte(d, z, alle):
        namen = [n for n in szenarien(sid) if szenario_sichtbar(d, z, sid, n)]
        if namen:
            grenzen[sid] = {"sichtbar": namen, "bearbeitbar": [n for n in namen if szenario_bearbeitbar(d, z, sid, n)]}
    projekte = list(grenzen)
    rollen = {sid: rolle(d, z, sid) for sid in projekte}
    lesend = [sid for sid, r in rollen.items() if r in ("vorlage", "beobachter", "legacy_stamm")]
    eigen = [sid for sid, r in rollen.items() if r == "eigentum"]
    start = z.get("startprojekt")
    if start not in projekte:
        start = next(iter(eigen), None) or next(iter(projekte), None)
    namen_start = grenzen[start]["sichtbar"] if start is not None else []
    p = wirksames_profil(nutzervorlage, z["abweichungen"])
    p["unterricht"]["projekte"] = list(projekte)
    gast = z.get("gast", False)
    beobachter = gast or z.get("beobachter", False)
    if gast:
        p["rechte"] = []
    if beobachter or not z.get("aktiv", True):                 # Expertenmodus wie bisher nur für aktive Bearbeiter
        p["rechte"] = [r for r in p["rechte"] if r not in profile_modul.NUR_AM_ZUGANG]
    return {"kennung": z["login"], "id": z["nutzervorlage"], "profil": p, "zugangs_id": z["id"],
            "alias": z.get("alias") or z["login"], "konto": True, "modell": VERSION,
            "gast": gast, "beobachter": beobachter, "bereich": z.get("bereich", HAUPT),
            "projekte": projekte, "rollen": rollen, "referenzen": lesend,
            "eigene_raeume": eigen + [s for s in projekte if rollen[s] == "legacy"],
            "vorlagen": [sid for sid, r in rollen.items() if r == "vorlage"],
            "szenarien": grenzen, "projekt": start, "startszenario": next(iter(namen_start), None),
            "nur_zugewiesen": nur_zugewiesen(z)}


def projekt_anlegen_erlaubt(d: dict, z: dict, vorlage: str) -> bool:
    """Eigenes Projekt als Kopie eines freigegebenen Ist (oder des eigenen bzw. des Legacy-Ist)."""
    return not (z.get("beobachter") or nur_zugewiesen(z)) and rolle(d, z, vorlage) in ("vorlage", "eigentum", "legacy")


def projekt_eintragen(d: dict, z: dict, sid: str, vorlage: str, titel: str = "") -> None:
    if sid in d["projekte"]:
        raise Meldung("msg.access.project_id_taken", "Projektkennung ist vergeben", project_id=sid)
    d["projekte"][sid] = {"eigentuemer": z["id"], "bereich": z.get("bereich", HAUPT), "freigabe": "keine",
                          "kopie_von": vorlage, "titel": titel, "angelegt": jetzt()}


def projektkennung(sid) -> str:
    if not isinstance(sid, str) or not KENNUNG.fullmatch(sid):
        raise Meldung("msg.access.project_id_invalid", "Projektkennung ungültig")
    return sid


def szenariofreigabe(q: dict) -> dict:
    g = {art: q.get(art) for art in ("sichtbar", "bearbeitbar")}
    gueltig = all(isinstance(namen, list) and all(isinstance(n, str) and SZENARIO.fullmatch(n) for n in namen)
                   for namen in g.values())
    if not gueltig or "ist" in g["bearbeitbar"] or not set(g["bearbeitbar"]) <= set(g["sichtbar"]):
        raise Meldung("msg.access.scenario_grant_invalid", "Bearbeitbare Szenarien müssen sichtbar sein. Ist ist geschützt.")
    return {art: sorted(set(namen)) for art, namen in g.items()}


# ---------------------------------------------------------------- Verwaltung durch den Admin

AKTIONEN = ("zugang_anlegen", "zugang_klonen", "zugang_aendern", "passwort_neu", "zugang_entfernen",
            "projekt_setzen", "projekt_szenarien_setzen", "bereich_setzen", "bereich_entfernen", "legacy_setzen")


def verwalten(d: dict, aktion: str, q: dict, profile: dict, *, eigene_rechte: set[str] | None = None,
              lernpfade: dict | None = None) -> dict:
    """Eine Admin-Aktion auf einer Kopie ausführen; Rückgabe {"daten": neu, "startpasswort"?: …}.

    ``profile``: Nutzervorlagen nach Kennung. ``eigene_rechte``: Rechte des Handelnden; ``None`` ist der Admin. Ein
    Recht vergeben oder entziehen kann nur, wer es selbst hat (DECISIONS 12.12., Schritt 1).
    """
    d = copy.deepcopy(d)
    aus = {}
    zg = d["zugaenge"]

    def zugang(login):
        if login not in zg:
            raise Meldung("msg.access.admin_access_not_found", f"Zugang {login} gibt es nicht", login=login)
        return zg[login]

    def profil_ok(pid):
        if pid not in profile:
            raise Meldung("msg.access.teaching_profile_not_found", f"Profil {pid} gibt es nicht", profile_id=pid)
        return pid

    def neues_passwort():
        if q.get("passwort") is not None:
            return passwort_manuell_pruefen(q["passwort"])
        aus["startpasswort"] = startpasswort()
        return aus["startpasswort"]

    if aktion == "zugang_anlegen":
        login = str(q.get("login", "")).strip().lower()
        if login in zg:
            raise Meldung("msg.access.login_name_taken", "Loginname ist vergeben", login=login)
        zg[login] = zugang_neu(login, neues_passwort(), profil_ok(q.get("nutzervorlage")), bereich=q.get("bereich", HAUPT),
                               beobachter=bool(q.get("beobachter")), alias=q.get("alias") or None)
        if "gast" in q:
            zg[login]["gast"] = q["gast"]
    elif aktion == "zugang_klonen":
        login = str(q.get("login", "")).strip().lower()
        _, aus["startpasswort"] = klonen(d, q["quelle"], login)
    elif aktion == "zugang_aendern":
        z = zugang(q["login"])
        if "nutzervorlage" in q:
            z["nutzervorlage"] = profil_ok(q["nutzervorlage"])
            rechte_abweichen(z, profile[z["nutzervorlage"]], {})          # Einträge gleich der neuen Vorlage entfallen
        if "rechte" in q:
            nv = profile[profil_ok(z["nutzervorlage"])]
            probe = copy.deepcopy(z)
            geaendert = rechte_abweichen(probe, nv, q["rechte"])
            fremd = sorted(set(geaendert) - eigene_rechte) if eigene_rechte is not None else []
            if fremd:
                raise profile_modul.Verbotenmeldung(
                    "msg.access.grant_own_rights_only", "Nur eigene Rechte vergeben oder entziehen",
                    permission=profile_modul.wertelisten.RECHTE[fremd[0]].removeprefix("permission."))
            z["abweichungen"] = probe["abweichungen"]
            if "palm_bearbeiten" in geaendert:
                aus["palm_freigabe"] = {"zugang_id": z["id"], "palm_bearbeiten": geaendert["palm_bearbeiten"]}   # Protokoll ohne Login
        if "profil" in q:
            profil_abweichen(z, profile[profil_ok(z["nutzervorlage"])], q["profil"], lernpfade)
        if (("nutzervorlage" in q or q.get("rechte", {}).get("palm_bearbeiten") is True)
                and z["abweichungen"].get("rechte", {}).get("palm_bearbeiten") is True
                and not profile[z["nutzervorlage"]].get("expertenmodus", False)):
            # Expertenmodus nur in Rollen, die ihn vorsehen (Forschung); Bestand bleibt bis zur nächsten Änderung.
            raise Meldung("msg.access.expert_mode_role", "Der Expertenmodus ist in dieser Rolle nicht wählbar",
                          role=z["nutzervorlage"])
        if "bereich" in q:
            z["bereich"] = q["bereich"]
        for feld in ("beobachter", "aktiv", "nur_zugewiesen", "gast"):
            if feld in q:
                if type(q[feld]) is not bool:
                    raise Meldung("msg.common.boolean_required", f"{feld}: wahr oder falsch",
                                  field={"beobachter": "access.observer", "aktiv": "access.active",
                                         "nur_zugewiesen": "ui.access_admin.assigned_only",
                                         "gast": "ui.access_admin.guest"}[feld])
                z[feld] = q[feld]
        if "startprojekt" in q:
            start = q["startprojekt"]
            z["startprojekt"] = projektkennung(start) if start is not None else None
        if "alias" in q:
            alias = str(q["alias"]).strip()
            if not 1 <= len(alias) <= 60 or "@" in alias or any(c in alias for c in "<>"):
                raise Meldung("msg.access.alias_invalid", "Alias: 1–60 Zeichen, keine E-Mail-Adresse, kein HTML", max_length=60)
            z["alias"] = alias
        z["sitzungsrevision"] += int(q.get("aktiv", True) is False)
    elif aktion == "passwort_neu":
        zugang(q["login"])
        passwort_setzen(d, q["login"], neues_passwort())
    elif aktion == "zugang_entfernen":
        z = zugang(q["login"])
        projekte = sorted(sid for sid, p in d["projekte"].items() if p.get("eigentuemer") == z["id"])
        if projekte:
            raise Meldung("msg.access.access_owns_projects", "Zugang besitzt Projekte: zuerst Eigentum übertragen",
                          projects=projekte)
        for feld in ("szenarioeigentum", "laufordnung"):
            for e in d.get(feld, {}).values():
                if e.get("ersteller_id") == z["id"]:
                    e["ersteller"] = "former_access"
        for p in d["projekte"].values():
            p.get("szenariofreigaben", {}).pop(z["id"], None)
        del zg[q["login"]]
    elif aktion == "projekt_setzen":
        sid = projektkennung(q.get("projekt"))
        p = d["projekte"].setdefault(sid, {"eigentuemer": None, "bereich": HAUPT, "freigabe": "keine", "kopie_von": None})
        if "eigentuemer" in q:
            p["eigentuemer"] = None if q["eigentuemer"] in (None, "") else zugang(q["eigentuemer"])["id"]
        for feld in ("bereich", "freigabe"):
            if feld in q:
                p[feld] = q[feld]
    elif aktion == "projekt_szenarien_setzen":
        sid = projektkennung(q.get("projekt"))
        if sid == d["legacy"]["projekt"]:
            raise Meldung("msg.access.legacy_baseline_fixed", "Das Legacy-Ist gehört immer zum Stamm")
        uid = zugang(q["login"])["id"]
        g = szenariofreigabe(q)
        p = d["projekte"].setdefault(sid, {"eigentuemer": None, "bereich": HAUPT, "freigabe": "keine", "kopie_von": None})
        freigaben = p.setdefault("szenariofreigaben", {})
        if g["sichtbar"]:
            freigaben[uid] = g
        else:
            freigaben.pop(uid, None)
    elif aktion == "bereich_setzen":
        k = q["kennung"]
        if not KENNUNG.match(k or ""):
            raise Meldung("msg.access.area_id_invalid", "Bereichskennung: a–z, 0–9, _")
        name = str(q.get("name", "")).strip()
        if not 1 <= len(name) <= 80:
            raise Meldung("msg.access.area_name_length", "Bereichsname: 1–80 Zeichen", max_length=80)
        og = q.get("obergruppe") or None
        b, schritte = og, 0
        while b is not None:                                     # keine Kreise
            if b == k or schritte > len(d["bereiche"]):
                raise Meldung("msg.access.area_parent_cycle", "Obergruppe ergäbe einen Kreis")
            b, schritte = d["bereiche"].get(b, {}).get("obergruppe"), schritte + 1
        d["bereiche"][k] = {"name": name, "obergruppe": og}
    elif aktion == "bereich_entfernen":
        k = q["kennung"]
        if k == HAUPT:
            raise Meldung("msg.access.main_area_fixed", "Der Bereich Allgemein bleibt")
        if (any(z["bereich"] == k for z in zg.values()) or any(p.get("bereich") == k for p in d["projekte"].values())
                or any(b.get("obergruppe") == k for b in d["bereiche"].values())):
            raise Meldung("msg.access.area_in_use", "Bereich ist noch zugeordnet")
        d["bereiche"].pop(k, None)
    elif aktion == "legacy_setzen":
        for feld in ("stamm_szenarien", "stamm_laeufe"):
            if feld in q:
                if not isinstance(q[feld], list) or not all(isinstance(x, str) for x in q[feld]):
                    raise Meldung("msg.access.id_list_required", f"{feld}: Liste von Kennungen", field={"stamm_szenarien": "legacy.base_scenarios", "stamm_laeufe": "legacy.base_runs"}[feld])
                d["legacy"][feld] = list(dict.fromkeys(q[feld]))
        if "ist" not in d["legacy"]["stamm_szenarien"]:
            raise Meldung("msg.access.legacy_baseline_fixed", "Das Legacy-Ist gehört immer zum Stamm")
    else:
        raise Meldung("msg.access.admin_action_unknown", f"Unbekannte Aktion {aktion!r}", action=aktion)
    aus["daten"] = pruefe(d)
    return aus


def uebersicht(d: dict) -> dict:
    """Admin-Sicht ohne Passwort-Hashes."""
    namen = {z["id"]: z["login"] for z in d["zugaenge"].values()}
    return {"zugaenge": [{k: v for k, v in z.items() if k not in ("passwort",)} for z in d["zugaenge"].values()],
            "projekte": {sid: {**p, "eigentuemer": namen.get(p.get("eigentuemer")),
                              "szenariofreigaben": {namen[uid]: g for uid, g in p.get("szenariofreigaben", {}).items()}}
                         for sid, p in d["projekte"].items()},
            "bereiche": copy.deepcopy(d["bereiche"]), "legacy": copy.deepcopy(d["legacy"])}


# ---------------------------------------------------------------- Migration aus Modell 1

def migrieren(alt: dict, plan: dict) -> tuple[dict, dict]:
    """Nutzerdatei Modell 1 -> Modell 2 nach einem ausdrücklichen Plan; nichts wird geraten.

    plan = {"zugaenge": {alter_schluessel: {"login": ..., "profil"?: ..., "bereich"?: ..., "beobachter"?: bool,
                                             "entfernen"?: true}},
            "projekte": {sid: {"eigentuemer": login|None, "bereich"?: ..., "freigabe"?: ...}},
            "legacy": {"stamm_szenarien": [...], "stamm_laeufe": [...]},
            "neue_zugaenge": {login: {"klon_von": login}}}
    Das bisherige Token wird Startpasswort (nur gehasht gespeichert). Rückgabe: (neu, bericht).
    """
    neu = leer()
    neu["bereiche"].update(copy.deepcopy(plan.get("bereiche", {})))
    bericht = {"zugaenge": [], "projekte": [], "hinweise": [], "verschieben": [], "archiviert": []}
    idmap = {}
    for key, n in alt.get("benutzer", {}).items():
        p = plan["zugaenge"].get(key)
        if p is None:
            raise ValueError(f"Plan nennt den Bestandszugang {key[:3]}… nicht")
        if p.get("entfernen"):
            bericht["zugaenge"].append({"login": p.get("login", "?"), "aktion": "entfernt"})
            continue
        z = zugang_neu(p["login"], n["token"] if len(n["token"]) >= 8 else startpasswort(),
                       p.get("profil", n["profil"]), bereich=p.get("bereich", HAUPT),
                       beobachter=p.get("beobachter", False), alias=(n.get("konto") or {}).get("alias") or p["login"])
        z["id"] = n.get("zugangs_id") or z["id"]               # Erstellerverweise bleiben gültig
        idmap[key] = z["id"]
        neu["zugaenge"][p["login"]] = z
        bericht["zugaenge"].append({"login": p["login"], "aktion": "übernommen", "nutzervorlage": z["nutzervorlage"],
                                    "bereich": z["bereich"], "beobachter": z["beobachter"],
                                    "vorher_projekte": list(n.get("projekte", []))})
    for login, p in plan.get("neue_zugaenge", {}).items():
        z, pw = klonen(neu, p["klon_von"], login)
        bericht.setdefault("startpasswoerter", {})[login] = pw     # nur zur einmaligen Ausgabe, nie gespeichert
        bericht["zugaenge"].append({"login": login, "aktion": f"Klon von {p['klon_von']}",
                                    "nutzervorlage": z["nutzervorlage"]})
    logins = {z["login"]: z["id"] for z in neu["zugaenge"].values()}
    for sid, p in plan["projekte"].items():
        eig = p.get("eigentuemer")
        if eig is not None and eig not in logins:
            raise ValueError(f"Projekt {sid}: Eigentümer {eig} ist kein Zugang im Plan")
        neu["projekte"][sid] = {"eigentuemer": logins.get(eig), "bereich": p.get("bereich", HAUPT),
                                "freigabe": p.get("freigabe", "keine"), "kopie_von": p.get("kopie_von")}
        bericht["projekte"].append({"projekt": sid, "eigentuemer": eig, "freigabe": neu["projekte"][sid]["freigabe"],
                                    "bereich": neu["projekte"][sid]["bereich"]})
    neu["legacy"].update(copy.deepcopy(plan.get("legacy", {})))
    for feld in ("szenarioeigentum", "laufordnung"):
        neu[feld] = copy.deepcopy(alt.get(feld, {}))
    for v in plan.get("verschieben", []):                       # Szenario in eigenes Projekt (Dateien: Skript)
        if v["nach"] not in neu["projekte"]:
            raise ValueError(f"Verschieben nach {v['nach']}: Projekt fehlt im Plan")
        alt_key, neu_key = f"{v['von']}/{v['szenario']}", f"{v['nach']}/{v['szenario']}"
        if alt_key in neu["szenarioeigentum"]:
            neu["szenarioeigentum"][neu_key] = neu["szenarioeigentum"].pop(alt_key)
        bericht["verschieben"].append({**v, "von_key": alt_key, "nach_key": neu_key})
    for fall in plan.get("archivieren", []):
        e = neu["laufordnung"].setdefault(fall, {"ersteller_id": "altbestand", "ersteller": "Altbestand",
                                                 "erstellt": jetzt()})
        e["archiviert"] = True
        bericht["archiviert"].append(fall)
    if alt.get("arbeitsraeume") or alt.get("referenzen"):
        bericht["hinweise"].append("Arbeitsräume/Referenzen im Bestand: im Plan als Projekte abbilden")
    return pruefe(neu), bericht
