"""Zugangsmodell 3: Projekte mit Projektleitung, Mitgliedern und Teilen (Nutzerverwaltung Schritt 3, DECISIONS 14.12.2026).

Ein **Zugang** (Person oder Gruppe) hat Loginname, Passwort (nur als scrypt-Hash), eine Rolle (``nutzervorlage``:
was er tun darf) mit Abweichungen je Feld, den Schalter Gast (nur lesen) und ein Startprojekt. Ein **Projekt** hat
höchstens eine Projektleitung (sonst verwaltet nur der Admin), Mitglieder und kann geteilt sein:

- **Projektleitung** (Chef im Projekt, creu 26.12.2026): sieht und ändert alle Varianten und Läufe ihres Projekts wie
  der Admin, auch das Ist, auch wenn das Projekt geteilt oder eine Kopie ist; gibt frei und archiviert. Ausnahme:
  Zugänge mit höchster Stufe Einfach ändern das Ist nie. Der Ersteller bleibt vermerkt.
- **Mitglied** (Schritt 4, creu 26.12.2026): sieht das Ist, eigene Varianten und für das Projekt freigegebene
  (``szenarioeigentum`` ``freigegeben``); bearbeitet nur eigene. Eine vorhandene ``variantenauswahl`` gilt übergangsweise
  weiter (zusätzlich sichtbar und bearbeitbar). Mit ``szenarien_bearbeiten`` legt es Varianten an (Kopie von allem,
  was es sieht), mit ``rechnen`` rechnet es eigene Varianten und das Ist (in jeder Stufe, ändert es aber nicht).
  Läufe: fertige Läufe sichtbarer Varianten und eigene. Höchsthöhen je Projekt (``hoehen_max``) gelten für Mitglieder
  in Einfach und Unterricht und für Zugänge mit höchster Stufe Einfach (``hoehengrenze_gilt``).
- **Geteilt** (``geteilt_mit``: ``"alle"`` ohne Gäste oder Liste von Zugängen): kein Mitglied; sieht nur das Ist und
  dessen fertige Läufe und darf es als neues Projekt kopieren.
- **Geteilte Läufe** (``geteilte_laeufe``, nur beim bisherigen Legacy-Projekt): Wer das Projekt nicht leitet, sieht dort
  außer eigenen Läufen nur diese.
- **Gast**: sieht wie sein Verhältnis zum Projekt, bearbeitet nichts.
- Sonst nichts. Die Verwaltung (Admin) ist eine eigene Anmeldung und nicht Teil dieses Moduls.

Die Umstellung aus Zugangsmodell 2 und dessen Regeln stehen nur noch in ``mitgliedschaft.py``.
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

VERSION = 3
LOGIN = re.compile(r"^[a-z0-9][a-z0-9_.-]{1,39}$")
KENNUNG = re.compile(r"^[a-z0-9_]{1,40}$")
SZENARIO = re.compile(r"[a-z0-9_]{1,24}")
ARTEN = ("leitung", "mitglied", "geteilt")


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

# Höchste Höhe für Bäume und Gebäude je Projekt (creu 26.12.2026); fehlt der Wert, gilt die Vorgabe
HOEHEN_VORGABE = {"baum": 30.0, "gebaeude": 30.0}
HOEHEN_BEREICH = (1.0, 300.0)


def hoehen(d: dict, sid: str) -> dict:
    """Höchsthöhen eines Projekts in m: {"baum", "gebaeude"}; fehlende Werte nach HOEHEN_VORGABE."""
    p = projekt(d, sid) if d else None
    return {**HOEHEN_VORGABE, **((p or {}).get("hoehen_max") or {})}


def hoehen_setzen(d: dict, sid: str, werte: dict) -> None:
    """Höchsthöhen setzen (Projektleitung auf „Unterricht vorbereiten“, Admin in der Projektverwaltung)."""
    p = projekt(d, sid)
    if p is None:
        raise Meldung("msg.access.project_unknown", "Projekt unbekannt", project_id=sid)
    neu = {**hoehen(d, sid)}
    for k, v in werte.items():
        if k not in HOEHEN_VORGABE or type(v) not in (int, float) or not HOEHEN_BEREICH[0] <= v <= HOEHEN_BEREICH[1]:
            raise Meldung("msg.access.height_limit_invalid", "Höchsthöhe von 1 bis 300 m", min_m=HOEHEN_BEREICH[0],
                          max_m=HOEHEN_BEREICH[1])
        neu[k] = float(v)
    p["hoehen_max"] = neu


def hoehengrenze_gilt(d: dict, z: dict, sid: str, stufe: str) -> bool:
    """Höchsthöhen gelten für Mitglieder in Einfach und Unterricht und für Zugänge mit höchster Stufe Einfach auch im
    eigenen Projekt; nicht für Admin (ohne Zugang), Forschung und Lehrkräfte als Projektleitung (creu 26.12.2026)."""
    return stufe == "einfach" or (rolle(d, z, sid) == "mitglied" and stufe == "unterricht")


def hoehengrenzen_aktuell(sid: str) -> dict | None:
    """Höchsthöhen des Projekts für den Zugang der laufenden Anfrage, wenn sie für ihn gelten; sonst None (Admin,
    Forschung, Lehrkraft als Projektleitung)."""
    p, a, d = profile_modul.AKTUELL.get(), profile_modul.AKTEUR.get(), profile_modul.ORDNUNG.get()
    if p is None or not a or a.get("admin") or not d:
        return None
    z = nach_id(d, a.get("id"))
    if z is None or not hoehengrenze_gilt(d, z, sid, profile_modul.stufe(p)):
        return None
    return hoehen(d, sid)


def leer() -> dict:
    return {"version": VERSION, "zugaenge": {}, "projekte": {}, "szenarioeigentum": {}, "laufordnung": {}}


def projekt_neu(titel: str = "", projektleitung: str | None = None, kopie_von: str | None = None) -> dict:
    return {"titel": titel, "projektleitung": projektleitung, "mitglieder": [projektleitung] if projektleitung else [],
            "geteilt_mit": [], "variantenauswahl": {}, "kopie_von": kopie_von, "angelegt": jetzt(),
            "ist_bestaetigt": None}


def zugang_neu(login: str, passwort: str, nutzervorlage: str, *, alias: str | None = None, gast: bool = False) -> dict:
    if not LOGIN.match(login or ""):
        raise Meldung("msg.access.login_name_invalid", "Loginname: Kleinbuchstaben, Ziffern, _ . -; 2 bis 40 Zeichen", min_length=2, max_length=40)
    return {"id": uuid.uuid4().hex, "login": login, "passwort": passwort_hash(passwort), "nutzervorlage": nutzervorlage,
            "abweichungen": {}, "aktiv": True, "gast": bool(gast), "alias": alias or login, "sitzungsrevision": 1}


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


# Forschung je Zugang freigeben (Teil 4a-C Punkt 6, creu 25.12.2026): höchste Stufe Forschung mit Wechsel und freien
# Rechenwerten in einem Schritt; die Zurücknahme entfernt dieselben Abweichungen und den Expertenmodus.
FORSCHUNG = {("darstellung", "ablauf"): "wissenschaft", ("darstellung", "wechsel"): True,
             ("rechnung", "veraenderbar"): None}


def forschung_freigegeben(nutzervorlage: dict, abweichungen: dict) -> bool:
    """True, wenn der Zugang über eine Abweichung (nicht schon die Rolle) die Stufe Forschung hat."""
    return (profile_modul.stufe(nutzervorlage) != "forschung"
            and profile_modul.stufe(wirksames_profil(nutzervorlage, abweichungen)) == "forschung")


def forschung_setzen(z: dict, nutzervorlage: dict, an: bool, lernpfade: dict | None = None) -> None:
    """Forschung am Zugang setzen oder zurücknehmen. Zurückgenommen wird nur, was die Freigabe gesetzt hat: nur wenn
    Forschung über den Zugang freigegeben war (`forschung_freigegeben`) und nur Felder mit genau dem Wert aus
    FORSCHUNG; andere Abweichungen (etwa ablauf entdecken, veraenderbar ["tag"]) bleiben (creu 26.12.2026)."""
    if profile_modul.stufe(nutzervorlage) == "forschung":     # die Rolle hat Forschung schon: nichts abweichen
        return
    if not an and not forschung_freigegeben(nutzervorlage, z["abweichungen"]):
        return
    profil = copy.deepcopy(z["abweichungen"].get("profil", {}))
    for (bereich, feld), wert in FORSCHUNG.items():
        if an:
            profil.setdefault(bereich, {})[feld] = wert
        elif feld in profil.get(bereich, {}) and profil[bereich][feld] == wert:
            profil[bereich].pop(feld)
    profil = {b: f for b, f in profil.items() if f}
    profil_abweichen(z, nutzervorlage, profil, lernpfade)
    if not an:
        rechte_abweichen(z, nutzervorlage, {"palm_bearbeiten": False})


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


def nutzerdateifehler(diagnose: str, detail: str = "Die Zugangsdatei ist ungültig") -> Meldung:
    return Meldung("msg.access.user_file_invalid", detail, nur_protokoll={"diagnostic_detail": diagnose})


def pruefe(d: dict) -> dict:
    """Struktur des Zugangsmodells prüfen und technische Details intern halten."""
    try:
        return _struktur(d)
    except (ValueError, AttributeError, KeyError, TypeError) as e:
        raise nutzerdateifehler(str(e)) from e


ENTFALLEN_ZUGANG = ("bereich", "beobachter", "nur_zugewiesen")


def _struktur(d: dict) -> dict:
    if d.get("version") != VERSION:
        raise ValueError(f"Account file must use access model {VERSION}")
    if "bereiche" in d or "legacy" in d:
        raise ValueError("Access model 3 has no areas and no legacy section")
    ids = set()
    for key, z in d["zugaenge"].items():
        if key != z.get("login") or not LOGIN.match(key):
            raise ValueError(f"Account {key!r}: key must be the login name")
        for feld in ("id", "passwort", "nutzervorlage", "abweichungen", "sitzungsrevision"):
            if feld not in z:
                raise ValueError(f"Account {key}: missing field {feld}")
        if "profil" in z or "palm_experte" in z or any(f in z for f in ENTFALLEN_ZUGANG):
            raise ValueError(f"Account {key}: previous format is not read")
        abweichungen_pruefen(z["abweichungen"])
        if z["id"] in ids:
            raise ValueError(f"Account {key}: duplicate ID")
        ids.add(z["id"])
        if any(type(z.get(feld, standard)) is not bool for feld, standard in (("aktiv", True), ("gast", False))):
            raise ValueError(f"Account {key}: flags must be boolean")
        if z.get("startprojekt") is not None:
            projektkennung(z["startprojekt"])
        h = z.get("hinweise")
        if h is not None and not (isinstance(h, dict) and set(h) == {"fassung", "bestaetigt_utc"}
                                  and all(isinstance(v, str) and 0 < len(v) <= 40 for v in h.values())):
            raise ValueError(f"Account {key}: invalid privacy acknowledgement")
    namen = lambda x: isinstance(x, list) and all(isinstance(n, str) and SZENARIO.fullmatch(n) for n in x)  # noqa: E731
    for sid, p in d["projekte"].items():
        if not KENNUNG.match(sid):
            raise ValueError(f"Project {sid!r}: invalid ID")
        l, m, g = p.get("projektleitung"), p.get("mitglieder"), p.get("geteilt_mit")
        if l is not None and l not in ids:
            raise ValueError(f"Project {sid}: project lead is not an account")
        if not isinstance(m, list) or len(set(m)) != len(m) or not set(m) <= ids or (l is not None and l not in m):
            raise ValueError(f"Project {sid}: invalid members")
        if not (g == "alle" or (isinstance(g, list) and set(g) <= ids and not set(g) & set(m))):
            raise ValueError(f"Project {sid}: shared_with must be \"alle\" or accounts that are not members")
        for zid, a in p.get("variantenauswahl", {}).items():
            if zid not in m or set(a) != {"sichtbar", "bearbeitbar"} or not namen(a["sichtbar"]) \
                    or not namen(a["bearbeitbar"]) or not set(a["bearbeitbar"]) <= set(a["sichtbar"]) or "ist" in a["bearbeitbar"]:
                raise ValueError(f"Project {sid}: invalid variant selection")
        if not isinstance(p.get("titel", ""), str) or not all(isinstance(f, str) for f in p.get("geteilte_laeufe", [])):
            raise ValueError(f"Project {sid}: invalid title or shared runs")
        if p.get("kopie_von") is not None:
            projektkennung(p["kopie_von"])
        h = p.get("hoehen_max")
        if h is not None and not (isinstance(h, dict) and set(h) <= set(HOEHEN_VORGABE) and all(
                type(v) in (int, float) and HOEHEN_BEREICH[0] <= v <= HOEHEN_BEREICH[1] for v in h.values())):
            raise ValueError(f"Project {sid}: invalid height limits")
    for key, e in d.get("szenarioeigentum", {}).items():     # Freigabe für das Projekt (Schritt 4): nur wahr/falsch
        if type(e.get("freigegeben", False)) is not bool or (e.get("freigegeben") and key.endswith("/ist")):
            raise ValueError(f"Scenario {key}: invalid project release")
    return d


def nach_id(d: dict, zid: str) -> dict | None:
    return next((z for z in d["zugaenge"].values() if z["id"] == zid), None)


def projekt(d: dict, sid: str) -> dict | None:
    return d["projekte"].get(sid)


# ---------------------------------------------------------------- Mitgliedschaft und Sichtbarkeit

def geteilt_fuer(p: dict, z: dict) -> bool:
    g = p.get("geteilt_mit")
    if g == "alle":
        return not z.get("gast", False)                       # wie die frühere Freigabe „alle“: nicht für Gäste
    return isinstance(g, list) and z["id"] in g


def ist_geteilt(p: dict) -> bool:
    return p.get("geteilt_mit") == "alle" or bool(p.get("geteilt_mit"))


def rolle(d: dict, z: dict, sid: str) -> str | None:
    """Verhältnis eines Zugangs zu einem Projekt: leitung, mitglied, geteilt oder None."""
    p = projekt(d, sid)
    if p is None:
        return None
    if p.get("projektleitung") == z["id"]:
        return "leitung"
    if z["id"] in p.get("mitglieder", []):
        return "mitglied"
    if geteilt_fuer(p, z):
        return "geteilt"
    return None


def sichtbare_projekte(d: dict, z: dict, alle: list[str]) -> list[str]:
    reihenfolge = {a: i for i, a in enumerate(ARTEN)}
    treffer = [(reihenfolge[r], sid) for sid in alle if (r := rolle(d, z, sid))]
    return [sid for _, sid in sorted(treffer)]


def _ersteller(d, feld, key):
    e = d.get(feld, {}).get(key)
    return e.get("ersteller_id") if e else None


def _auswahl(d: dict, z: dict, sid: str) -> dict | None:
    return projekt(d, sid).get("variantenauswahl", {}).get(z["id"])


def _eigentum(d: dict, sid: str, name: str) -> dict:
    return d.get("szenarioeigentum", {}).get(sid + "/" + name) or {}


def szenario_eigen(d: dict, z: dict, sid: str, name: str) -> bool:
    """Variante dieses Zugangs (Ersteller in ``szenarioeigentum``); das Ist gehört niemandem."""
    return name != "ist" and _eigentum(d, sid, name).get("ersteller_id") == z["id"]


def szenario_freigegeben(d: dict, sid: str, name: str) -> bool:
    """Für das Projekt freigegeben: andere Gruppen sehen und kopieren sie, ändern sie nie (Schritt 4); die
    Projektleitung ändert jede Variante ihres Projekts."""
    return name != "ist" and _eigentum(d, sid, name).get("freigegeben") is True


def szenario_sichtbar(d: dict, z: dict, sid: str, name: str) -> bool:
    r = rolle(d, z, sid)
    if r == "leitung":
        return True
    if r == "mitglied":
        w = _auswahl(d, z, sid)
        # Schritt 4 (creu 26.12.2026): Ist, eigene und freigegebene; eine vorhandene Auswahl gilt weiter.
        # Gäste als Mitglied ebenso (4b-1b Punkt 4); sie legen nichts an, haben also keine eigenen
        return (name == "ist" or szenario_eigen(d, z, sid, name) or szenario_freigegeben(d, sid, name)
                or (w is not None and name in w["sichtbar"]))
    if r == "geteilt":
        return name == "ist"
    return False


def szenario_bearbeitbar(d: dict, z: dict, sid: str, name: str, stufe: str | None = None) -> bool:
    """Ändern einer Variante oder des Ist. Grundsatz (creu 26.12.2026): Im Projekt ist die Projektleitung Chef; sie
    ändert alle Varianten und das Ist, auch wenn es geteilt oder eine Kopie ist. Ausnahme: Zugänge mit höchster Stufe
    Einfach (``stufe``) ändern das Ist nie, auch nicht als Leitung; sie arbeiten mit Varianten. Mitglieder ändern nur
    eigene Varianten (Gruppen stören sich nicht)."""
    if z.get("gast"):
        return False
    r = rolle(d, z, sid)
    if r == "leitung":
        return name != "ist" or stufe != "einfach"
    if r == "mitglied":
        w = _auswahl(d, z, sid)
        return name != "ist" and (szenario_eigen(d, z, sid, name) or (w is not None and name in w["bearbeitbar"]))
    return False


def szenario_anlegen_erlaubt(d: dict, z: dict, sid: str) -> bool:
    """Neue Varianten: Projektleitung und Mitglieder (Schritt 4); das Recht szenarien_bearbeiten prüft der Weg."""
    return not z.get("gast") and rolle(d, z, sid) in ("leitung", "mitglied")


def szenario_rechenbar(d: dict, z: dict, sid: str, name: str, stufe: str | None = None) -> bool:
    """Rechnen für ein Szenario: Leitung alles Sichtbare; Mitglied eigene Varianten und das Ist, in jeder Stufe
    (creu 26.12.2026). Das Recht rechnen und die Rechenart prüfen Weg und Profil; ``stufe`` gilt nicht mehr."""
    if z.get("gast"):
        return False
    r = rolle(d, z, sid)
    if r == "leitung":
        return True
    if r == "mitglied":
        return szenario_eigen(d, z, sid, name) or name == "ist"
    return False


def szenario_freigabe_aenderbar(d: dict, z: dict, sid: str, name: str) -> bool:
    """Freigabe setzen oder zurücknehmen: Ersteller oder Projektleitung, nie Gäste, nie das Ist."""
    if z.get("gast") or name == "ist":
        return False
    r = rolle(d, z, sid)
    return r == "leitung" or (r == "mitglied" and szenario_eigen(d, z, sid, name))


def lauf_sichtbar(d: dict, z: dict, fall: str, sid: str | None, szenario: str | None, fertig: bool) -> bool:
    eigen = _ersteller(d, "laufordnung", fall) == z["id"]
    if sid is None:
        return eigen
    r = rolle(d, z, sid)
    if r == "leitung":
        return True
    if r is None:
        return eigen
    geteilte = projekt(d, sid).get("geteilte_laeufe")
    if geteilte is not None:              # bisheriges Legacy-Projekt: außer eigenen nur die festgelegten Läufe
        return eigen or (fall in geteilte
                         and (not z.get("gast") or (fertig and szenario_sichtbar(d, z, sid, szenario))))
    if r == "mitglied":
        return eigen or (fertig and szenario_sichtbar(d, z, sid, szenario))
    return eigen or (fertig and szenario == "ist")


def lauf_schreibbar(d: dict, z: dict, fall: str, sid: str | None) -> bool:
    """Starten, Abbrechen, Weiterrechnen, Löschen, Archivieren: Ersteller oder Projektleitung, nie Gäste. Die Leitung
    ist im Projekt Chef wie der Admin (creu 26.12.2026), auch für geteilte Altläufe; der Ersteller nur außerhalb davon."""
    if z.get("gast"):
        return False
    if sid is not None and rolle(d, z, sid) == "leitung":
        return True
    if sid is not None and fall in (projekt(d, sid) or {}).get("geteilte_laeufe", []):
        return False
    return _ersteller(d, "laufordnung", fall) == z["id"]


# ---------------------------------------------------------------- Verwaltung

def jetzt() -> str:
    return datetime.now(timezone.utc).isoformat()


def eintragen(d: dict, feld: str, key: str, z: dict, **extra) -> None:
    """Ersteller festhalten (Information und private Legacy-Ableitungen)."""
    d.setdefault(feld, {}).setdefault(key, {"ersteller_id": z["id"], "ersteller": z.get("alias") or z["login"],
                                            "erstellt": jetzt(), **extra})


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

    ``szenarien(sid)`` liefert die vorhandenen Varianten eines Projekts. ``nutzervorlage`` ist die Rolle des Zugangs;
    mit seinen Abweichungen ergibt sie das wirksame Profil. Seine Projektliste ersetzen die sichtbaren Projekte.
    """
    grenzen = {}
    stufe = profile_modul.stufe(wirksames_profil(nutzervorlage, z["abweichungen"]))
    for sid in sichtbare_projekte(d, z, alle):
        namen = [n for n in szenarien(sid) if szenario_sichtbar(d, z, sid, n)]
        if namen:
            grenzen[sid] = {"sichtbar": namen,
                            "bearbeitbar": [n for n in namen if szenario_bearbeitbar(d, z, sid, n, stufe)]}
    projekte = list(grenzen)
    rollen = {sid: rolle(d, z, sid) for sid in projekte}
    leitung = [sid for sid, r in rollen.items() if r == "leitung"]
    geteilt = [sid for sid, r in rollen.items() if r == "geteilt"]
    start = z.get("startprojekt")
    if start not in projekte:
        start = next(iter(leitung), None) or next(iter(projekte), None)
    namen_start = grenzen[start]["sichtbar"] if start is not None else []
    p = wirksames_profil(nutzervorlage, z["abweichungen"])
    p["unterricht"]["projekte"] = list(projekte)
    gast = z.get("gast", False)
    if gast:
        p["rechte"] = []
    # Expertenmodus nur für aktive Bearbeiter und nur mit freigegebener Forschung (Teil 4a-C C3)
    if gast or not z.get("aktiv", True) or profile_modul.stufe(p) != "forschung":
        p["rechte"] = [r for r in p["rechte"] if r not in profile_modul.NUR_AM_ZUGANG]
    return {"kennung": z["login"], "id": z["nutzervorlage"], "profil": p, "zugangs_id": z["id"],
            "alias": z.get("alias") or z["login"], "konto": True, "modell": VERSION, "gast": gast,
            "projekte": projekte, "rollen": rollen, "referenzen": geteilt, "eigene_raeume": leitung,
            "vorlagen": geteilt, "szenarien": grenzen, "projekt": start, "startszenario": next(iter(namen_start), None)}


def projekt_anlegen_erlaubt(d: dict, z: dict, vorlage: str) -> bool:
    """Eigenes Projekt als Kopie des Ist eines geteilten oder selbst geleiteten Projekts."""
    return not z.get("gast") and rolle(d, z, vorlage) in ("geteilt", "leitung")


def projekt_eintragen(d: dict, z: dict | None, sid: str, vorlage: str | None, titel: str = "") -> None:
    if sid in d["projekte"]:
        raise Meldung("msg.access.project_id_taken", "Projektkennung ist vergeben", project_id=sid)
    d["projekte"][sid] = projekt_neu(titel, z["id"] if z else None, vorlage)


def projektkennung(sid) -> str:
    if not isinstance(sid, str) or not KENNUNG.fullmatch(sid):
        raise Meldung("msg.access.project_id_invalid", "Projektkennung ungültig")
    return sid


AKTIONEN = ("zugang_anlegen", "zugang_aendern", "passwort_neu", "zugang_entfernen",
            "projekt_setzen", "mitglied_hinzufuegen", "mitglied_entfernen")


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
        if type(q.get("gast", False)) is not bool:
            raise Meldung("msg.common.boolean_required", "gast: wahr oder falsch", field="ui.access_admin.guest")
        zg[login] = zugang_neu(login, neues_passwort(), profil_ok(q.get("nutzervorlage")), alias=q.get("alias") or None,
                               gast=q.get("gast", False))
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
        if "forschung" in q:
            if eigene_rechte is not None:
                raise profile_modul.Verbotenmeldung("msg.access.research_admin_only",
                                                    "Forschung gibt nur der Admin frei")
            if type(q["forschung"]) is not bool:
                raise Meldung("msg.common.boolean_required", "forschung: wahr oder falsch",
                              field="ui.access_admin.research")
            forschung_setzen(z, profile[profil_ok(z["nutzervorlage"])], q["forschung"], lernpfade)
        if (("nutzervorlage" in q or "forschung" in q or "profil" in q
             or q.get("rechte", {}).get("palm_bearbeiten") is True)
                and z["abweichungen"].get("rechte", {}).get("palm_bearbeiten") is True):
            nv = profile[z["nutzervorlage"]]
            if not nv.get("expertenmodus", False):
                # Expertenmodus nur in Rollen, die ihn vorsehen (Forschung, Lehrkraft); Bestand bis zur nächsten Änderung.
                raise Meldung("msg.access.expert_mode_role", "Der Expertenmodus ist in dieser Rolle nicht wählbar",
                              role=z["nutzervorlage"])
            if profile_modul.stufe(wirksames_profil(nv, z["abweichungen"])) != "forschung":
                raise Meldung("msg.access.expert_mode_requires_research",
                              "Den Expertenmodus gibt es nur mit freigegebener Forschung")
        for feld in ("aktiv", "gast"):
            if feld in q:
                if type(q[feld]) is not bool:
                    raise Meldung("msg.common.boolean_required", f"{feld}: wahr oder falsch",
                                  field={"aktiv": "access.active", "gast": "ui.access_admin.guest"}[feld])
                z[feld] = q[feld]
        if "startprojekt" in q:
            start = q["startprojekt"]
            if start is not None and rolle(d, z, projektkennung(start)) is None:
                raise Meldung("msg.access.start_project_not_member", "Startprojekt: nur ein Mitglieds- oder geteiltes Projekt",
                              project_id=start)
            z["startprojekt"] = start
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
        projekte = sorted(sid for sid, p in d["projekte"].items() if p.get("projektleitung") == z["id"])
        if projekte:
            raise Meldung("msg.access.access_leads_projects", "Zugang leitet Projekte: zuerst die Projektleitung übertragen",
                          projects=projekte)
        for feld in ("szenarioeigentum", "laufordnung"):
            for e in d.get(feld, {}).values():
                if e.get("ersteller_id") == z["id"]:
                    e["ersteller"] = "former_access"
        for p in d["projekte"].values():
            _austragen(p, z["id"])
            if isinstance(p["geteilt_mit"], list) and z["id"] in p["geteilt_mit"]:
                p["geteilt_mit"].remove(z["id"])
        del zg[q["login"]]
    elif aktion == "projekt_setzen":
        sid = projektkennung(q.get("projekt"))
        p = d["projekte"].setdefault(sid, projekt_neu())
        if "titel" in q:
            titel = str(q["titel"]).strip()
            if len(titel) > 100 or any(ord(c) < 32 for c in titel):
                raise Meldung("msg.access.project_title_invalid", "Titel: 1–100 Zeichen ohne Steuerzeichen", max_length=100)
            p["titel"] = titel
        if "hoehen_max" in q:                                   # Höchsthöhen Bäume und Gebäude (creu 26.12.2026)
            if not isinstance(q["hoehen_max"], dict):
                raise Meldung("msg.access.height_limit_invalid", "Höchsthöhe von 1 bis 300 m",
                              min_m=HOEHEN_BEREICH[0], max_m=HOEHEN_BEREICH[1])
            hoehen_setzen(d, sid, q["hoehen_max"])
        if "projektleitung" in q:
            leitung = None if q["projektleitung"] in (None, "") else zugang(q["projektleitung"])
            if leitung is not None and leitung.get("gast"):
                raise Meldung("msg.access.project_lead_guest", "Ein Gast kann kein Projekt leiten")
            p["projektleitung"] = leitung["id"] if leitung else None
            if leitung is not None:                              # die Leitung ist Mitglied und sieht alles
                _beitreten(p, leitung["id"])
                p.get("variantenauswahl", {}).pop(leitung["id"], None)
        if "geteilt_mit" in q:
            g = q["geteilt_mit"]
            if g == "alle":
                p["geteilt_mit"] = "alle"
            elif isinstance(g, list):
                ids = [zugang(l)["id"] for l in dict.fromkeys(g)]
                if set(ids) & set(p["mitglieder"]):
                    raise Meldung("msg.access.shared_with_member", "Mitglieder sehen das Projekt schon; nicht zusätzlich teilen")
                p["geteilt_mit"] = ids
            else:
                raise Meldung("msg.access.shared_with_invalid", "Teilen: alle oder eine Liste von Logins")
    elif aktion in ("mitglied_hinzufuegen", "mitglied_entfernen"):
        sid = projektkennung(q.get("projekt"))
        p = d["projekte"].setdefault(sid, projekt_neu())
        z = zugang(q["login"])
        if aktion == "mitglied_hinzufuegen":
            _beitreten(p, z["id"])
        else:
            if p.get("projektleitung") == z["id"]:
                raise Meldung("msg.access.member_is_lead", "Die Projektleitung bleibt Mitglied; zuerst die Leitung übertragen")
            _austragen(p, z["id"])
            if z.get("startprojekt") == sid and rolle(d, z, sid) is None:
                z["startprojekt"] = None
    else:
        raise Meldung("msg.access.admin_action_unknown", f"Unbekannte Aktion {aktion!r}", action=aktion)
    aus["daten"] = pruefe(d)
    return aus


def _beitreten(p: dict, zid: str) -> None:
    if zid not in p["mitglieder"]:
        p["mitglieder"].append(zid)
    if isinstance(p["geteilt_mit"], list) and zid in p["geteilt_mit"]:
        p["geteilt_mit"].remove(zid)                            # Mitglied statt geteilt


def _austragen(p: dict, zid: str) -> None:
    if zid in p["mitglieder"]:
        p["mitglieder"].remove(zid)
    p.get("variantenauswahl", {}).pop(zid, None)


def uebersicht(d: dict) -> dict:
    """Admin-Sicht ohne Passwort-Hashes; Zugänge in Projekten als Login."""
    namen = {z["id"]: z["login"] for z in d["zugaenge"].values()}
    return {"zugaenge": [{k: v for k, v in z.items() if k != "passwort"} for z in d["zugaenge"].values()],
            "projekte": {sid: {**p, "projektleitung": namen.get(p.get("projektleitung")),
                               "mitglieder": [namen[i] for i in p["mitglieder"]],
                               "geteilt_mit": p["geteilt_mit"] if p["geteilt_mit"] == "alle" else [namen[i] for i in p["geteilt_mit"]],
                               "variantenauswahl": {namen[i]: g for i, g in p.get("variantenauswahl", {}).items()}}
                         for sid, p in d["projekte"].items()}}
