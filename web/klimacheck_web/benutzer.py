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
        if not isinstance(n, dict) or set(n) != {"token", "profil", "sitzungsrevision"}:
            raise ValueError("Nutzereintrag: token, profil und sitzungsrevision erwartet")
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
    return copy.deepcopy(d)


class Benutzer:
    def __init__(self, datei: Path):
        self.datei = datei

    def _lesen(self):
        return pruefe(json.loads(self.datei.read_text(encoding="utf-8"))) if self.datei.exists() else {"benutzer": {}}

    def lesen(self):
        with profile._sperre:
            return self._lesen()

    def speichern(self, d, erwartet, profilkonfiguration):
        d = pruefe(d)
        with profile._sperre:
            alt = self._lesen()
            if profile.revision(alt) != erwartet:
                raise profile.Konflikt("Nutzer wurden inzwischen geändert; bitte neu laden")
            for kennung, n in d["benutzer"].items():
                if n["profil"] not in profilkonfiguration["profile"]:
                    raise ValueError(f"{kennung}: zugewiesenes Profil existiert nicht")
                vorher = alt["benutzer"].get(kennung)
                n["sitzungsrevision"] = (vorher["sitzungsrevision"] + int(n["token"] != vorher["token"])) if vorher else 1
            text = json.dumps(d, ensure_ascii=False, indent=2) + "\n"
            self.datei.parent.mkdir(parents=True, exist_ok=True)
            name = None
            try:
                # Dieselbe atomare Speicherung und derselbe Konkurrenzschutz wie bei Profilen.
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
    if treffer is None or treffer[1]["profil"] not in konfiguration["profile"]:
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
        return {"kennung": payload["kennung"], "id": n["profil"], "profil": p,
                "revision": profile.revision({"profile": konfiguration, "kennung": payload["kennung"],
                    "profil": n["profil"], "sitzungsrevision": n["sitzungsrevision"]})}
    except (ValueError, KeyError, TypeError, UnicodeError, OverflowError):
        raise KeinZugang("Anmeldung erforderlich oder Nutzerprofil nicht mehr verfügbar") from None


SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>KlimaCheck – Anmelden</title>
<style>body{font:16px system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:0 1rem;color:#202d32}
input,button{font:inherit;padding:.5rem}input{width:100%;box-sizing:border-box;margin:.6rem 0}#m{color:#a8231c}</style>
</head><body><h1>KlimaCheck</h1><p>Bitte das persönliche Zugangstoken oder das Token deiner Gruppe eingeben.</p>
<form id="f"><label>Zugangstoken <input id="s" type="password" autocomplete="current-password" required></label>
<button>Anmelden</button></form><p id="m" role="status"></p><a href="/admin">Admin-Anmeldung</a>
<script>document.getElementById('f').onsubmit=async e=>{e.preventDefault();const m=document.getElementById('m');
try{const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({schluessel:document.getElementById('s').value})});
if(r.ok){location.href='/'}else{const d=await r.json();m.textContent=d.detail||'Anmeldung abgelehnt'}}
catch(e){m.textContent='Anmeldung nicht erreichbar. Bitte erneut versuchen.'}};</script></body></html>"""
