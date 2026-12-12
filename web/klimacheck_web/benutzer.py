"""Optionaler Tokenzugang: individuelle Kennung zu einem bestehenden Unterrichtsprofil.

Keine E-Mail-Verifikation, keine Jobverwaltung. Der vorhandene Adminschlüssel
signiert auch Nutzer-Cookies, mit eigenem Cookie-Namen und Signatur-Namespace.
Die Bindung an das aktuelle Token verhindert das Wiederaufleben alter Cookies
auch nach Entfernen und erneutem Anlegen derselben Kennung.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import time
import uuid
from datetime import datetime, timezone

from klimacheck_core.meldungen import Meldung

from . import profile, sprachmodul
from . import zugaenge as za
from .zugang import ANMELDEKOPF

COOKIE = "kc_nutzer"
GUELTIG_S = profile.GUELTIG_S


KeinZugang = za.KeinZugang


def oeffentlich():
    wert = os.environ.get("KC_PUBLIC_MODE", "0")
    if wert not in ("0", "1"):
        raise Meldung("msg.access.public_mode_invalid", "KC_PUBLIC_MODE muss 0 oder 1 sein", env_var="KC_PUBLIC_MODE", allowed=[0, 1])
    return wert == "1"


def token_neu():
    return secrets.token_urlsafe(16)


def registrierungsdaten(email, alias):
    email = email.strip().lower() if isinstance(email, str) else ""
    alias = alias.strip() if isinstance(alias, str) else ""
    if len(email) > 254 or not re.fullmatch(r"[^\s@<>]+@[^\s@<>.]+(?:\.[^\s@<>.]+)+", email):
        raise Meldung("msg.access.registration_email_invalid", "Bitte eine gültige E-Mail-Adresse angeben")
    if (not 1 <= len(alias) <= 60 or "@" in alias
            or any(ord(c) < 32 or ord(c) == 127 or c in "<>" for c in alias)):
        raise Meldung("msg.access.alias_invalid", "Alias: 1–60 Zeichen, ohne E-Mail-Adresse oder HTML", max_length=60)
    return email, alias


DATENSCHUTZ = Path(__file__).with_name("static") / "datenschutz.html"


def datenschutz_datei(sprache: str) -> Path:
    """Liefere die Hinweise der Instanz, mit Rückfall auf ihre deutsche Fassung."""
    ordner = os.environ.get("KC_DATENSCHUTZ")
    deutsch = Path(ordner).expanduser() / DATENSCHUTZ.name if ordner else DATENSCHUTZ
    if sprache != sprachmodul.RUECKFALL and sprache in sprachmodul.sprachen():
        uebersetzung = deutsch.with_name(f"datenschutz.{sprache}.html")
        if uebersetzung.is_file():
            return uebersetzung
    return deutsch


def hinweise_fassung() -> str:
    """Alle ausgelieferten Sprachfassungen bestimmen die Kenntnisnahme."""
    pruefsumme = hashlib.sha256()
    for pfad in dict.fromkeys(datenschutz_datei(sprache) for sprache in sprachmodul.sprachen()):
        try:
            pruefsumme.update(hashlib.sha256(pfad.read_bytes()).digest())
        except OSError:
            return "fehlt"
    return pruefsumme.hexdigest()[:16]


def hinweise_eintrag_gueltig(h) -> bool:
    return (isinstance(h, dict) and set(h) == {"fassung", "bestaetigt_utc"}
            and all(isinstance(h[k], str) and 0 < len(h[k]) <= 40 for k in h))


def hinweise_bestaetigt(eintrag: dict) -> bool:
    """Kenntnisnahme der aktuellen Fassung schon gespeichert (einmal je Fassung, nicht bei jeder Anmeldung)."""
    return (eintrag.get("hinweise") or {}).get("fassung") == hinweise_fassung()


def pruefe(d):
    if not isinstance(d, dict) or not {"benutzer"} <= set(d) or set(d) - {"benutzer", "szenarioeigentum", "laufordnung", "referenzen", "arbeitsraeume"} or not isinstance(d["benutzer"], dict):
        raise ValueError("Nutzerkonfiguration: Objekt benutzer erwartet")
    def projektkennung(s):
        return isinstance(s, str) and bool(re.fullmatch(r"[a-z0-9_]{1,24}", s))

    referenzen, raeume = d.get("referenzen", []), d.get("arbeitsraeume", {})
    if (not isinstance(referenzen, list) or not all(projektkennung(s) for s in referenzen)
            or len(referenzen) != len(set(referenzen)) or not isinstance(raeume, dict)
            or any(not projektkennung(s) or not isinstance(k, str) or not re.fullmatch(r"[a-f0-9]{32}", k)
                   for s, k in raeume.items()) or set(referenzen) & set(raeume)):
        raise ValueError("Ungültiger Referenzkatalog oder Arbeitsraum")
    tokens, emails = set(), set()
    for kennung, n in d["benutzer"].items():
        if (not isinstance(kennung, str) or not 1 <= len(kennung) <= 200 or kennung != kennung.strip()
                or any(ord(c) < 32 or ord(c) == 127 for c in kennung)):
            raise ValueError("Kennung: 1–200 Zeichen, keine Rand-Leerzeichen oder Steuerzeichen")
        if (not isinstance(n, dict) or not {"token", "profil", "sitzungsrevision"} <= set(n)
                or set(n) - {"token", "profil", "sitzungsrevision", "projekt", "startszenario", "projekte", "szenarien", "zugangs_id", "konto", "hinweise"}
                or ("hinweise" in n and not hinweise_eintrag_gueltig(n["hinweise"]))):
            raise ValueError("Nutzereintrag: token, profil, sitzungsrevision sowie projekt/startszenario erwartet")
        if "konto" in n:
            konto = n["konto"]
            if not isinstance(konto, dict) or set(konto) != {"email", "alias", "freigegeben"} or type(konto["freigegeben"]) is not bool:
                raise ValueError("Ungültiges Nutzerkonto")
            email, alias = registrierungsdaten(konto["email"], konto["alias"])
            if email != konto["email"] or alias != konto["alias"] or email in emails:
                raise ValueError("Registrierungsadresse doppelt oder nicht normalisiert")
            emails.add(email)
        projekt, start = n.get("projekt"), n.get("startszenario")
        if "zugangs_id" in n and (not isinstance(n["zugangs_id"], str) or not re.fullmatch(r"[a-f0-9]{32}", n["zugangs_id"])):
            raise ValueError("Ungültige dauerhafte Zugangskennung")
        if (projekt is None) != (start is None):
            raise ValueError("Projekt und Startszenario müssen gemeinsam zugewiesen werden")
        for wert, ort in ((projekt, "Projekt"), (start, "Startszenario")):
            if wert is not None and (not isinstance(wert, str) or not re.fullmatch(r"[a-z0-9_]{1,24}", wert)):
                raise ValueError(f"{ort}: 1–24 Zeichen a–z, 0–9, _")
        projekte = n.get("projekte", [projekt] if projekt else [])
        if (not isinstance(projekte, list) or any(not isinstance(p, str) or not re.fullmatch(r"[a-z0-9_]{1,24}", p) for p in projekte)
                or len(set(projekte)) != len(projekte)):
            raise ValueError("Freigegebene Projekte: Liste eindeutiger Projektkennungen erforderlich")
        if (projekt is None and projekte) or (projekt is not None and projekt not in projekte):
            raise ValueError("Das Startprojekt muss zu den freigegebenen Projekten gehören")
        grenzen = n.get("szenarien", {})
        if not isinstance(grenzen, dict) or set(grenzen) - set(projekte):
            raise ValueError("Szenariofreigaben müssen zu freigegebenen Projekten gehören")
        for sid, grenze in grenzen.items():
            if not isinstance(grenze, dict) or set(grenze) != {"sichtbar", "bearbeitbar"}:
                raise ValueError("Szenariofreigabe: sichtbar und bearbeitbar erforderlich")
            for art, namen in grenze.items():
                if (not isinstance(namen, list) or any(not isinstance(x, str) or not re.fullmatch(r"[a-z0-9_]{1,24}", x) for x in namen)
                        or len(set(namen)) != len(namen)):
                    raise ValueError("Szenariofreigabe: eindeutige Szenariokennungen erforderlich")
            if not grenze["sichtbar"] or not set(grenze["bearbeitbar"]) <= set(grenze["sichtbar"]):
                raise ValueError("Mindestens ein sichtbares Szenario; Bearbeiten setzt Sichtbarkeit voraus")
            if "ist" in grenze["bearbeitbar"]:
                raise ValueError("Das Ist-Szenario bleibt schreibgeschützt")
        if projekt in grenzen and start not in grenzen[projekt]["sichtbar"]:
            raise ValueError("Das Startszenario muss sichtbar sein")
        t = n["token"]
        if not isinstance(t, str) or not re.fullmatch(r"[A-Za-z0-9_-]{22,128}", t):
            raise ValueError("Zugangstoken: automatisch generiertes Token mit mindestens 22 Zeichen erforderlich")
        if t in tokens:
            raise ValueError("Zugangstokens müssen eindeutig sein")
        tokens.add(t)
        if not isinstance(n["profil"], str) or not re.fullmatch(r"[a-z0-9_]{1,32}", n["profil"]):
            raise ValueError("Ungültige Profilkennung")
        if type(n["sitzungsrevision"]) is not int or n["sitzungsrevision"] < 1:
            raise ValueError("Sitzungsrevision: positive ganze Zahl erforderlich")
    for feld in ("szenarioeigentum", "laufordnung"):
        eintraege = d.get(feld, {})
        if not isinstance(eintraege, dict):
            raise ValueError("Ungültige Eigentums-/Archivverwaltung")
        for key, e in eintraege.items():
            muster = r"[a-z0-9_]{1,24}/[a-z0-9_]{1,24}" if feld == "szenarioeigentum" else r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,199}"
            if not isinstance(key, str) or not re.fullmatch(muster, key) or not isinstance(e, dict):
                raise ValueError("Ungültige Zuordnung in der Eigentumsverwaltung")
            if set(e) - {"ersteller_id", "ersteller", "erstellt", "kopie_von", "archiviert", "freigegeben", "typ", "tags"}:
                raise ValueError("Unbekannte Eigentumsangabe")
            if not all(isinstance(e.get(k), str) and e[k] for k in ("ersteller_id", "ersteller", "erstellt")) or type(e.get("archiviert")) is not bool:
                raise ValueError("Unvollständige Eigentums-/Archivangabe")
            if "freigegeben" in e and type(e["freigegeben"]) is not bool:
                raise ValueError("Ungültige Ergebnisfreigabe")
            if "typ" in e or "tags" in e:
                szenariokennung(e.get("typ"), e.get("tags"))
            if e.get("kopie_von") is not None and (not isinstance(e["kopie_von"], str) or not re.fullmatch(r"[a-z0-9_]{1,24}", e["kopie_von"])):
                raise ValueError("Ungültige Kopiervorlage")
    d = copy.deepcopy(d)
    for n in d["benutzer"].values():
        n.setdefault("projekt", None)
        n.setdefault("startszenario", None)
        n.setdefault("projekte", [n["projekt"]] if n["projekt"] else [])
    return d


def modell2(d) -> bool:
    """Nutzerdatei im Zugangsmodell 2 (docs/web/de/zugaenge.md)?"""
    return isinstance(d, dict) and d.get("version") == za.VERSION


def pruefe_modell(d):
    """Strukturprüfung passend zum Modell der Nutzerdatei (Tokenmodell oder Zugangsmodell 2)."""
    return za.pruefe(d) if modell2(d) else pruefe(d)


def _nur_modell1(d, was):
    if modell2(d):
        raise ValueError(f"{was} gibt es im Zugangsmodell 2 nicht mehr (docs/web/de/zugaenge.md)")


class Benutzer:
    def __init__(self, datei: Path):
        self.datei = datei

    def _lesen(self):
        if not self.datei.exists():
            return {"benutzer": {}}
        try:
            d = json.loads(self.datei.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            raise za.nutzerdateifehler(str(e)) from e
        if not isinstance(d, dict):
            raise za.nutzerdateifehler("Expected a JSON object")
        return pruefe_modell(d)

    def verwalten(self, aktion, q, profile_nach_id, erwartet=None):
        """Admin-Aktion im Zugangsmodell 2; atomar, mit Revisionsprüfung."""
        with profile._sperre:
            d = self._lesen()
            if not modell2(d):
                raise za.nutzerdateifehler("Account administration requires model 2",
                                          "Die Zugangsverwaltung braucht das Zugangsmodell 2 (scripts/zugaenge_migrieren.py)")
            if erwartet is not None and profile.revision(d) != erwartet:
                raise profile.Konfliktmeldung("msg.access.changed_reload", "Zugänge wurden inzwischen geändert; bitte neu laden")
            aus = za.verwalten(d, aktion, q, dict(profile_nach_id))
            self._schreiben(aus["daten"])
            return aus

    def projekt_registrieren(self, akteur, sid, vorlage, titel):
        """Neues eigenes Projekt (Modell 2): Eigentum steht, bevor das Projekt im Katalog erscheint."""
        with profile._sperre:
            d = self._lesen()
            z = za.nach_id(d, akteur["id"]) if modell2(d) else None
            if z is None or not za.projekt_anlegen_erlaubt(d, z, vorlage):
                raise KeinZugang("msg.access.template_not_permitted", "Diese Vorlage ist für den Zugang nicht freigegeben")
            za.projekt_eintragen(d, z, sid, vorlage, titel)
            self._schreiben(za.pruefe(d))

    def leerprojekt_registrieren(self, akteur, sid, titel, ablegen):
        """Privates Wurzelprojekt im Register eintragen und das vorbereitete Paket freigeben."""
        with profile._sperre:
            d = self._lesen()
            z = za.nach_id(d, akteur["id"]) if modell2(d) else None
            if z is None or not z.get("aktiv", True) or z.get("beobachter") or za.nur_zugewiesen(z):
                raise KeinZugang("msg.access.user_access_required", "Aktiver Zugang mit Modellierungsrecht erforderlich")
            za.projekt_eintragen(d, z, sid, None, titel)
            self._schreiben(za.pruefe(d))
            try:
                ablegen()
            except Exception:
                del d["projekte"][sid]
                self._schreiben(d)
                raise

    def lesen(self):
        with profile._sperre:
            return self._lesen()

    def hinweise_bestaetigen(self, *, zugang_id=None, kennung=None):
        """Kenntnisnahme der aktuellen Datenschutzhinweise mit Datum speichern (Modell 2: Zugangs-id, Modell 1: Kennung)."""
        eintrag = {"fassung": hinweise_fassung(),
                   "bestaetigt_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        with profile._sperre:
            d = self._lesen()
            if modell2(d):
                z = za.nach_id(d, zugang_id)
                if z is None:
                    raise KeinZugang("msg.access.access_not_found", "Zugang nicht gefunden")
                z["hinweise"] = eintrag
                self._schreiben(za.pruefe(d))
            else:
                n = d["benutzer"].get(kennung)
                if n is None:
                    raise KeinZugang("msg.access.access_not_found", "Zugang nicht gefunden")
                n["hinweise"] = eintrag
                self._schreiben(pruefe(d))
        return eintrag

    def registrieren(self, email, alias, profil_id):
        """Registrierungsantrag ohne aktivierte Sitzung oder freigegebene Eingaben."""
        email, alias = registrierungsdaten(email, alias)
        with profile._sperre:
            d = self._lesen()
            _nur_modell1(d, "Die Selbstregistrierung")
            if any(n.get("konto", {}).get("email") == email for n in d["benutzer"].values()):
                return
            if sum(n.get("konto", {}).get("freigegeben") is False for n in d["benutzer"].values()) >= 200:
                raise ValueError("Derzeit können keine weiteren Registrierungen angenommen werden")
            uid = uuid.uuid4().hex
            d["benutzer"]["konto_" + uid] = {
                "zugangs_id": uid, "token": token_neu(), "profil": profil_id, "sitzungsrevision": 1,
                "konto": {"email": email, "alias": alias, "freigegeben": False},
                "hinweise": {"fassung": hinweise_fassung(),             # bei der Registrierung bestätigt
                             "bestaetigt_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")},
                "projekt": None, "startszenario": None, "projekte": [],
            }
            self._schreiben(pruefe(d))

    def arbeitsraum_registrieren(self, kennung, uid, projekt, referenz):
        with profile._sperre:
            d = self._lesen()
            _nur_modell1(d, "Der Arbeitsraum alter Art")
            n = d["benutzer"].get(kennung, {})
            if n.get("zugangs_id") != uid or not n.get("konto", {}).get("freigegeben"):
                raise KeinZugang("msg.access.login_required", "Das Konto ist nicht mehr freigegeben")
            if referenz not in d.get("referenzen", []):
                raise KeinZugang("msg.access.template_not_permitted", "Die Vorlage ist nicht mehr als Referenz freigegeben")
            raeume = d.setdefault("arbeitsraeume", {})
            if projekt in raeume:
                raise ValueError("Der Arbeitsraum ist bereits zugeordnet")
            raeume[projekt] = uid
            self._schreiben(pruefe(d))

    def speichern(self, d, erwartet, profilkonfiguration, projekt_pruefen=None):
        d = pruefe(d)
        with profile._sperre:
            alt = self._lesen()
            _nur_modell1(alt, "Das Speichern der alten Nutzerliste")
            if profile.revision(alt) != erwartet:
                raise profile.Konflikt("Nutzer wurden inzwischen geändert; bitte neu laden")
            for kennung, n in d["benutzer"].items():
                if n["profil"] not in profilkonfiguration["profile"]:
                    raise ValueError(f"{kennung}: zugewiesenes Profil existiert nicht")
                vorher = alt["benutzer"].get(kennung)
                if vorher and "konto" in vorher and "konto" not in n:
                    n["konto"] = copy.deepcopy(vorher["konto"])
                if "konto" in n and (not vorher or "konto" not in vorher or n["konto"]["email"] != vorher["konto"]["email"]):
                    raise ValueError("Registrierungsadressen werden über den Registrierungsweg angelegt")
                n["zugangs_id"] = zugangs_id(kennung, vorher) if vorher else uuid.uuid4().hex
                if n["projekt"] is not None and projekt_pruefen:
                    projekt_pruefen(n, profilkonfiguration["profile"][n["profil"]])
                n["sitzungsrevision"] = (vorher["sitzungsrevision"] + int(
                    n["token"] != vorher["token"]
                    or n.get("konto", {}).get("freigegeben") != vorher.get("konto", {}).get("freigegeben"))) if vorher else 1
            # Nur die vorgesehenen Organisationsaktionen ändern Ersteller oder Archiv.
            for feld in ("szenarioeigentum", "laufordnung", "arbeitsraeume"):
                if feld in alt:
                    d[feld] = copy.deepcopy(alt[feld])
                else:
                    d.pop(feld, None)
            geloescht = {zugangs_id(k, n) for k, n in alt["benutzer"].items() if k not in d["benutzer"]}
            self._namen_entfernen(d, geloescht)
            self._schreiben(pruefe(d))
            return d

    def loeschen(self, cookie, konfiguration):
        """Nur den aktuell authentifizierten Zugang atomar entfernen; keine Projektdaten."""
        with profile._sperre:
            d = self._lesen()
            _nur_modell1(d, "Das Selbstlöschen")
            n = aufloesen(d, cookie, konfiguration)
            self._namen_entfernen(d, {n["zugangs_id"]})
            del d["benutzer"][n["kennung"]]
            self._schreiben(d)

    @staticmethod
    def _namen_entfernen(d, kennungen):
        for feld in ("szenarioeigentum", "laufordnung"):
            for e in d.get(feld, {}).values():
                if e["ersteller_id"] in kennungen:
                    e["ersteller"] = "Ehemaliger Zugang"

    def szenario_registrieren(self, akteur, projekt, szenario, kopie_von=None, *, typ, tags):
        """Ersteller und private Kopienfreigabe atomar im selben Register speichern."""
        with profile._sperre:
            d = self._lesen()
            if modell2(d) and akteur["id"] not in ("admin", "lan"):
                z = za.nach_id(d, akteur["id"])
                if z is None or z.get("beobachter") or not za.szenario_anlegen_erlaubt(d, z, projekt):
                    raise KeinZugang("msg.access.scenario_create_own_project_only", "Neue Szenarien nur im eigenen Projekt oder in Legacy")
            elif akteur["id"] not in ("admin", "lan"):
                n = d["benutzer"][akteur["kennung"]]
                eigener_raum = d.get("arbeitsraeume", {}).get(projekt) == akteur["id"] and n.get("konto", {}).get("freigegeben")
                if (projekt not in n["projekte"] and not eigener_raum) or zugangs_id(akteur["kennung"], n) != akteur["id"]:
                    raise KeinZugang("msg.access.assignment_changed", "Zugang oder Projektzuordnung inzwischen geändert")
                n["zugangs_id"] = akteur["id"]
                grenzen = n.get("szenarien", {})
                if projekt in grenzen:
                    for art in ("sichtbar", "bearbeitbar"):
                        if szenario not in grenzen[projekt][art]:
                            grenzen[projekt][art].append(szenario)
            key = projekt + "/" + szenario
            if key in d.get("szenarioeigentum", {}):
                raise Meldung("msg.access.scenario_creator_exists", "Für dieses Szenario ist bereits ein Ersteller erfasst")
            typ, tags = szenariokennung(typ, tags)
            d.setdefault("szenarioeigentum", {})[key] = {**eigentum(akteur, kopie_von), "typ": typ, "tags": tags}
            self._schreiben(pruefe_modell(d))
            return d

    def lauf_registrieren(self, akteur, fall):
        with profile._sperre:
            d = self._lesen()
            if fall not in d.get("laufordnung", {}):
                d.setdefault("laufordnung", {})[fall] = {**eigentum(akteur), "freigegeben": False}
                self._schreiben(pruefe_modell(d))

    def laeufe_freigeben(self, faelle, freigegeben):
        with profile._sperre:
            d = self._lesen()
            _nur_modell1(d, "Die Einzelfreigabe von Läufen")
            for fall in faelle:
                e = d.setdefault("laufordnung", {}).setdefault(fall,
                    eigentum({"id": "altbestand", "kennung": "Altbestand – Ersteller nicht erfasst"}))
                e["freigegeben"] = freigegeben
            self._schreiben(pruefe(d))
            return d

    def archivieren(self, akteur, feld, key, archiviert):
        if feld not in ("szenarioeigentum", "laufordnung") or type(archiviert) is not bool:
            raise Meldung("msg.access.archive_action_invalid", "Ungültige Archivaktion")
        with profile._sperre:
            d = self._lesen()
            e = d.get(feld, {}).get(key)
            eigentuemer = False
            if modell2(d) and not akteur["admin"]:
                z = za.nach_id(d, akteur["id"])
                sid = key.split("/", 1)[0] if feld == "szenarioeigentum" else None
                eigentuemer = bool(z and sid and za.rolle(d, z, sid) == "eigentum")
                if feld == "laufordnung" and key in d["legacy"]["stamm_laeufe"]:
                    raise profile.Verbotenmeldung("msg.access.legacy_runs_not_archivable", "Läufe des Legacy-Stamms bleiben in der Übersicht")
            if not akteur["admin"] and not eigentuemer and (not e or e["ersteller_id"] != akteur["id"]):
                raise profile.Verbotenmeldung("msg.access.archive_own_only", "Nur eigene Arbeiten können archiviert werden")
            if e is None:
                e = eigentum({"id": "altbestand", "kennung": "legacy_unknown"})
                if feld == "laufordnung":
                    e["freigegeben"] = True
                d.setdefault(feld, {})[key] = e
            e["archiviert"] = archiviert
            self._schreiben(pruefe_modell(d))
            return d

    def _schreiben(self, d):
        # Aufruf unter profile._sperre; bestehende atomare Speicherung auch für Selbstlöschung.
        text = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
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


def _signatur(inhalt, token):
    geheim = profile.sitzungsschluessel()
    if not geheim:
        raise KeinZugang("msg.access.session_key_missing", "Sitzungsschlüssel ist nicht eingerichtet", env_var="KC_SITZUNG_SCHLUESSEL")
    schluessel = hmac.new(geheim.encode(), b"kc-nutzer-schluessel:\0" + token.encode(), hashlib.sha256).digest()
    return hmac.new(schluessel, ("kc-nutzer:v1:" + inhalt).encode(), hashlib.sha256).hexdigest()


def zugangs_id(kennung, n):
    if n.get("zugangs_id"):
        return n["zugangs_id"]
    return hmac.new(profile.admin_passwort().encode(), ("kc-bestandskennung:"+kennung).encode(), hashlib.sha256).hexdigest()[:32]


def eigentum(akteur, kopie_von=None):
    return {"ersteller_id": akteur["id"], "ersteller": akteur.get("alias") or akteur["kennung"],
            "erstellt": datetime.now(timezone.utc).isoformat(), "kopie_von": kopie_von, "archiviert": False}


def szenariokennung(typ, tags):
    from klimacheck_core.laufkennzeichnung import pruefen
    typ, tags = pruefen(typ, tags)
    if typ is None or not tags:
        raise Meldung("msg.access.scenario_type_and_tag_required", "Für neue Szenarien sind Typ und mindestens ein Tag erforderlich")
    return typ.casefold(), tags


def freigaben(d, akteur, projekte, szenarien, manuell=None):
    """Privater Standard; ausdrückliche Adminfreigaben trennen Lesen und Schreiben."""
    aus = {}
    for sid in projekte:
        sichtbar, bearbeiten = [], []
        wunsch = (manuell or {}).get(sid)
        for name in szenarien(sid):
            e = d.get("szenarioeigentum", {}).get(sid+"/"+name)
            eigen = bool(e and e["ersteller_id"] == akteur["id"])
            lesen = name == "ist" or e is None or eigen
            if wunsch is not None:
                lesen = name in wunsch["sichtbar"]
            if lesen:
                sichtbar.append(name)
                if name != "ist" and (eigen if wunsch is None else name in wunsch["bearbeitbar"]):
                    bearbeiten.append(name)
        aus[sid] = {"sichtbar": sichtbar, "bearbeitbar": bearbeiten}
    return aus


def anmelden(d, eingabe, konfiguration):
    treffer = None
    for kennung, n in d["benutzer"].items():
        if hmac.compare_digest(eingabe.encode(), n["token"].encode()):
            treffer = (kennung, n)
    if (treffer is None or treffer[1]["profil"] not in konfiguration["profile"] or not anmeldung_erlaubt(treffer[1])):
        raise KeinZugang("msg.access.legacy_token_rejected", "Zugangstoken ungültig oder kein gültiges Profil zugeordnet")
    kennung, n = treffer
    inhalt = base64.urlsafe_b64encode(json.dumps({"kennung": kennung, "revision": n["sitzungsrevision"],
        "bis": int(time.time()) + GUELTIG_S}, ensure_ascii=False, separators=(",", ":")).encode()).decode().rstrip("=")
    return "v1." + inhalt + "." + _signatur(inhalt, n["token"])


def anmeldung_erlaubt(n):
    if "konto" in n:
        return n["konto"]["freigegeben"]
    return bool(n.get("projekt") and n.get("startszenario"))


def aufloesen(d, cookie, konfiguration):
    try:
        if not cookie or len(cookie) > 2048:
            raise ValueError()
        version, inhalt, sig = cookie.split(".")
        if version != "v1":
            raise ValueError()
        payload = json.loads(base64.b64decode(inhalt + "=" * (-len(inhalt) % 4), altchars=b"-_", validate=True))
        if not isinstance(payload, dict) or set(payload) != {"kennung", "revision", "bis"}:
            raise ValueError()
        if type(payload["bis"]) is not int or not int(time.time()) < payload["bis"] <= int(time.time()) + GUELTIG_S:
            raise ValueError()
        n = d["benutzer"][payload["kennung"]]
        if (type(payload["revision"]) is not int or payload["revision"] != n["sitzungsrevision"]
                or not hmac.compare_digest(sig.encode(), _signatur(inhalt, n["token"]).encode())):
            raise ValueError()
        p = konfiguration["profile"][n["profil"]]
        if not anmeldung_erlaubt(n):
            raise ValueError()
        konto = n.get("konto")
        return {"kennung": payload["kennung"], "id": n["profil"], "profil": p,
                **({"alias": konto["alias"], "konto": True} if konto else {}),
                "zugangs_id": zugangs_id(payload["kennung"], n),
                "projekt": n["projekt"], "startszenario": n["startszenario"],
                "projekte": list(n["projekte"]),
                "szenarien": copy.deepcopy(n.get("szenarien", {})),
                "revision": profile.revision({"profile": konfiguration, "kennung": payload["kennung"],
                    "profil": n["profil"], "sitzungsrevision": n["sitzungsrevision"],
                    "projekt": n["projekt"], "startszenario": n["startszenario"], "projekte": n["projekte"],
                    **({"szenarien": n["szenarien"]} if "szenarien" in n else {})})}
    except (ValueError, KeyError, TypeError, UnicodeError, OverflowError):
        raise KeinZugang("msg.access.login_required", "Anmeldung erforderlich oder Nutzerprofil nicht mehr verfügbar") from None


SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title data-i18n="ui.login.page_title">KlimaCheck – Anmelden</title>
<style>html{min-height:100%;background:#eef3f3 url('/kc_logo.png') center/contain no-repeat fixed}body{font:16px system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:1.5rem;color:#202d32;background:rgba(255,255,255,.9);border-radius:12px}
input,button{font:inherit;padding:.5rem}input{width:100%;box-sizing:border-box;margin:.6rem 0}input[type=checkbox]{width:auto;margin-right:.5rem}.hinweise{display:block;margin:.8rem 0;line-height:1.5}#m{color:#a8231c}</style>
</head><body>""" + ANMELDEKOPF + """
<p data-i18n="ui.login.token_prompt">Bitte das persönliche Zugangstoken oder das Token deiner Gruppe eingeben.</p>
<form id="f"><label><span data-i18n="ui.login.token">Zugangstoken</span> <input id="s" type="password" autocomplete="current-password" required></label>
<p><a href="/datenschutz" target="_blank" rel="noopener" data-i18n="ui.login.privacy">Impressum und Datenschutzhinweise</a> <small data-i18n="ui.login.privacy_once">(einmal bestätigen; erneut nur, wenn sie sich ändern)</small></p>
<div id="hinweisblock" hidden><label class="hinweise"><input id="hinweise" type="checkbox"><span data-i18n="ui.login.privacy_read_legacy">Ich habe die Hinweise zur Kenntnis genommen. Beim Löschen meines Zugangs bleiben Projekte und Ergebnisse sowie deren offene Lizenzen erhalten.</span></label></div>
<button data-i18n="ui.login.submit">Anmelden</button></form><p id="m" role="status"></p><a href="/admin" data-i18n="ui.login.admin">Admin-Anmeldung</a>
<details><summary data-i18n="ui.login.register">Zugang beantragen</summary>
<form id="registrierung"><label><span data-i18n="ui.login.email">E-Mail-Adresse</span> <input id="regmail" type="email" autocomplete="email" maxlength="254" required></label>
<label><span data-i18n="ui.login.alias">Arbeitsalias</span> <input id="regalias" autocomplete="nickname" maxlength="60" required></label>
<p data-i18n="ui.login.register_alias_help">Die Adresse dient der Administration zur Zuordnung. In der Anwendung arbeitest du unter deinem Alias.</p>
<label class="hinweise"><input id="reghinweise" type="checkbox" required><span data-i18n="ui.login.register_privacy_read">Ich habe die oben verlinkten Datenschutzhinweise zur Kenntnis genommen.</span></label>
<button data-i18n="ui.login.register_submit">Registrierung anfragen</button><p id="regmeldung" role="status"></p></form></details>
<script src="/sprache.js"></script><script>document.getElementById('f').onsubmit=async e=>{e.preventDefault();const m=document.getElementById('m');
try{const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({schluessel:document.getElementById('s').value,hinweise_gelesen:document.getElementById('hinweise').checked})});
if(r.ok){location.href='/'}else{const d=await r.json();m.textContent=globalThis.KCSprache?.meldung(d,'ui.login.denied','Anmeldung abgelehnt')||(d.detail||'Anmeldung abgelehnt');
 if(r.status===409&&d.hinweise_noetig){const h=document.getElementById('hinweise');document.getElementById('hinweisblock').hidden=false;h.required=true;h.focus()}}}
catch(e){m.textContent=globalThis.KCSprache?.meldung({},'ui.login.offline','Anmeldung nicht erreichbar. Bitte erneut versuchen.')||'Anmeldung nicht erreichbar. Bitte erneut versuchen.'}};
document.getElementById('registrierung').onsubmit=async e=>{
 e.preventDefault();const form=e.currentTarget,b=form.querySelector('button'),m=document.getElementById('regmeldung');b.disabled=true;
 try{const r=await fetch('/api/registrieren',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
  email:document.getElementById('regmail').value,alias:document.getElementById('regalias').value,
  hinweise_gelesen:document.getElementById('reghinweise').checked})});
  const d=await r.json();m.textContent=r.ok?(globalThis.KCSprache?.meldung(d,'ui.login.registration_sent',d.meldung)||d.meldung):(globalThis.KCSprache?.meldung(d,'ui.login.registration_failed','Registrierung nicht möglich')||d.detail||'Registrierung nicht möglich');if(r.ok)form.reset()
 }catch(e){m.textContent=globalThis.KCSprache?.meldung({},'ui.login.registration_offline','Registrierung ist derzeit nicht erreichbar.')||'Registrierung ist derzeit nicht erreichbar.'}finally{b.disabled=false}
};</script><script src="/anmeldelink.js"></script></body></html>"""


# Zugangsmodell 2: Login und Passwort statt Token; Zugänge vergibt die Administration.
SEITE_V2 = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title data-i18n="ui.login.page_title">KlimaCheck – Anmelden</title>
<style>html{min-height:100%;background:#eef3f3 url('/kc_logo.png') center/contain no-repeat fixed}body{font:16px system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:1.5rem;color:#202d32;background:rgba(255,255,255,.9);border-radius:12px}
input,button{font:inherit;padding:.5rem}input{width:100%;box-sizing:border-box;margin:.6rem 0}input[type=checkbox]{width:auto;margin-right:.5rem}.hinweise{display:block;margin:.8rem 0;line-height:1.5}#m{color:#a8231c}</style>
</head><body>""" + ANMELDEKOPF + """
<p data-i18n="ui.login.password_prompt">Bitte mit dem Login und Passwort deines Zugangs (persönlich oder Gruppe) anmelden.</p>
<form id="f"><label><span data-i18n="ui.login.login">Login</span> <input id="l" autocomplete="username" autocapitalize="none" spellcheck="false" required></label>
<label><span data-i18n="ui.login.password">Passwort</span> <input id="s" type="password" autocomplete="current-password" required></label>
<p><a href="/datenschutz" target="_blank" rel="noopener" data-i18n="ui.login.privacy">Impressum und Datenschutzhinweise</a> <small data-i18n="ui.login.privacy_once">(einmal bestätigen; erneut nur, wenn sie sich ändern)</small></p>
<div id="hinweisblock" hidden><label class="hinweise"><input id="hinweise" type="checkbox"><span data-i18n="ui.login.privacy_read">Ich habe die Hinweise zur Kenntnis genommen.</span></label></div>
<button data-i18n="ui.login.submit">Anmelden</button></form><p id="m" role="status"></p>
<p data-i18n="ui.login.no_access">Noch kein Zugang? Bitte bei der Projektleitung melden.</p><a href="/admin" data-i18n="ui.login.admin">Admin-Anmeldung</a>
<script src="/sprache.js"></script><script>document.getElementById('f').onsubmit=async e=>{e.preventDefault();const m=document.getElementById('m');
try{const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({login:document.getElementById('l').value,schluessel:document.getElementById('s').value,hinweise_gelesen:document.getElementById('hinweise').checked})});
if(r.ok){location.href='/'}else{const d=await r.json();m.textContent=globalThis.KCSprache?.meldung(d,'ui.login.denied','Anmeldung abgelehnt')||(d.detail||'Anmeldung abgelehnt');
 if(r.status===409&&d.hinweise_noetig){const h=document.getElementById('hinweise');document.getElementById('hinweisblock').hidden=false;h.required=true;h.focus()}}}
catch(e){m.textContent=globalThis.KCSprache?.meldung({},'ui.login.offline','Anmeldung nicht erreichbar. Bitte erneut versuchen.')||'Anmeldung nicht erreichbar. Bitte erneut versuchen.'}};</script></body></html>"""
