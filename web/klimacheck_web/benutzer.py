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

from . import profile

COOKIE = "kc_nutzer"
GUELTIG_S = profile.GUELTIG_S


class KeinZugang(ValueError):
    """Keine gültige aktuelle Nutzerzuordnung."""


def oeffentlich():
    wert = os.environ.get("KC_PUBLIC_MODE", "0")
    if wert not in ("0", "1"):
        raise ValueError("KC_PUBLIC_MODE muss 0 oder 1 sein")
    return wert == "1"


def token_neu():
    return secrets.token_urlsafe(16)


def pruefe(d):
    if not isinstance(d, dict) or set(d) != {"benutzer"} or not isinstance(d["benutzer"], dict):
        raise ValueError("Nutzerkonfiguration: Objekt benutzer erwartet")
    tokens = set()
    for kennung, n in d["benutzer"].items():
        if (not isinstance(kennung, str) or not 1 <= len(kennung) <= 200 or kennung != kennung.strip()
                or any(ord(c) < 32 or ord(c) == 127 for c in kennung)):
            raise ValueError("Kennung: 1–200 Zeichen, keine Rand-Leerzeichen oder Steuerzeichen")
        if (not isinstance(n, dict) or not {"token", "profil", "sitzungsrevision"} <= set(n)
                or set(n) - {"token", "profil", "sitzungsrevision", "projekt", "startszenario", "projekte"}):
            raise ValueError("Nutzereintrag: token, profil, sitzungsrevision sowie projekt/startszenario erwartet")
        projekt, start = n.get("projekt"), n.get("startszenario")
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
    d = copy.deepcopy(d)
    for n in d["benutzer"].values():
        n.setdefault("projekt", None)
        n.setdefault("startszenario", None)
        n.setdefault("projekte", [n["projekt"]] if n["projekt"] else [])
    return d


class Benutzer:
    def __init__(self, datei: Path):
        self.datei = datei

    def _lesen(self):
        return pruefe(json.loads(self.datei.read_text(encoding="utf-8"))) if self.datei.exists() else {"benutzer": {}}

    def lesen(self):
        with profile._sperre:
            return self._lesen()

    def speichern(self, d, erwartet, profilkonfiguration, projekt_pruefen=None):
        d = pruefe(d)
        with profile._sperre:
            alt = self._lesen()
            if profile.revision(alt) != erwartet:
                raise profile.Konflikt("Nutzer wurden inzwischen geändert; bitte neu laden")
            for kennung, n in d["benutzer"].items():
                if n["profil"] not in profilkonfiguration["profile"]:
                    raise ValueError(f"{kennung}: zugewiesenes Profil existiert nicht")
                if n["projekt"] is not None and projekt_pruefen:
                    projekt_pruefen(n, profilkonfiguration["profile"][n["profil"]])
                vorher = alt["benutzer"].get(kennung)
                n["sitzungsrevision"] = (vorher["sitzungsrevision"] + int(n["token"] != vorher["token"])) if vorher else 1
            self._schreiben(d)
            return d

    def loeschen(self, cookie, konfiguration):
        """Nur den aktuell authentifizierten Zugang atomar entfernen; keine Projektdaten."""
        with profile._sperre:
            d = self._lesen()
            n = aufloesen(d, cookie, konfiguration)
            del d["benutzer"][n["kennung"]]
            self._schreiben(d)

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
    geheim = profile.admin_passwort()
    if not geheim:
        raise KeinZugang("Adminpasswort ist nicht eingerichtet")
    schluessel = hmac.new(geheim.encode(), b"kc-nutzer-schluessel:\0" + token.encode(), hashlib.sha256).digest()
    return hmac.new(schluessel, ("kc-nutzer:v1:" + inhalt).encode(), hashlib.sha256).hexdigest()


def anmelden(d, eingabe, konfiguration):
    treffer = None
    for kennung, n in d["benutzer"].items():
        if hmac.compare_digest(eingabe.encode(), n["token"].encode()):
            treffer = (kennung, n)
    if (treffer is None or treffer[1]["profil"] not in konfiguration["profile"]
            or not treffer[1].get("projekt") or not treffer[1].get("startszenario")):
        raise KeinZugang("Zugangstoken ungültig oder kein gültiges Profil zugeordnet")
    kennung, n = treffer
    inhalt = base64.urlsafe_b64encode(json.dumps({"kennung": kennung, "revision": n["sitzungsrevision"],
        "bis": int(time.time()) + GUELTIG_S}, ensure_ascii=False, separators=(",", ":")).encode()).decode().rstrip("=")
    return "v1." + inhalt + "." + _signatur(inhalt, n["token"])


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
        if not n.get("projekt") or not n.get("startszenario"):
            raise ValueError()
        return {"kennung": payload["kennung"], "id": n["profil"], "profil": p,
                "projekt": n["projekt"], "startszenario": n["startszenario"],
                "projekte": list(n["projekte"]),
                "revision": profile.revision({"profile": konfiguration, "kennung": payload["kennung"],
                    "profil": n["profil"], "sitzungsrevision": n["sitzungsrevision"],
                    "projekt": n["projekt"], "startszenario": n["startszenario"], "projekte": n["projekte"]})}
    except (ValueError, KeyError, TypeError, UnicodeError, OverflowError):
        raise KeinZugang("Anmeldung erforderlich oder Nutzerprofil nicht mehr verfügbar") from None


SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>KlimaCheck – Anmelden</title>
<style>html{min-height:100%;background:#eef3f3 url('/kc_logo.png') center/contain no-repeat fixed}body{font:16px system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:1.5rem;color:#202d32;background:rgba(255,255,255,.9);border-radius:12px}
input,button{font:inherit;padding:.5rem}input{width:100%;box-sizing:border-box;margin:.6rem 0}input[type=checkbox]{width:auto;margin-right:.5rem}.hinweise{display:block;margin:.8rem 0;line-height:1.5}#m{color:#a8231c}</style>
</head><body><h1>KlimaCheck</h1><p>Bitte das persönliche Zugangstoken oder das Token deiner Gruppe eingeben.</p>
<form id="f"><label>Zugangstoken <input id="s" type="password" autocomplete="current-password" required></label>
<p><a href="/datenschutz" target="_blank" rel="noopener">Impressum und Datenschutzhinweise lesen</a></p>
<label class="hinweise"><input id="hinweise" type="checkbox" required>Ich habe die Hinweise zur Kenntnis genommen. Beim Löschen meines Zugangs bleiben Projekte und Ergebnisse sowie deren offene Lizenzen erhalten.</label>
<button>Anmelden</button></form><p id="m" role="status"></p><a href="/admin">Admin-Anmeldung</a>
<script>document.getElementById('f').onsubmit=async e=>{e.preventDefault();const m=document.getElementById('m');
try{const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({schluessel:document.getElementById('s').value,hinweise_gelesen:document.getElementById('hinweise').checked})});
if(r.ok){location.href='/'}else{const d=await r.json();m.textContent=d.detail||'Anmeldung abgelehnt'}}
catch(e){m.textContent='Anmeldung nicht erreichbar. Bitte erneut versuchen.'}};</script><script src="/anmeldelink.js"></script></body></html>"""
