"""Zugang für Browser auf anderen Rechnern (Client-Server im lokalen Netz).

Der Server läuft auf dem Rechenrechner (hal2), der Browser auf einem beliebigen Rechner im LAN.
Anfragen vom Rechner selbst (127.0.0.1, ::1) brauchen keinen Schlüssel. Alle anderen brauchen
den gemeinsamen Zugangsschlüssel aus KC_ZUGANG (install/04_klimacheck.sh schreibt ihn nach
~/.config/klimacheck/umgebung.sh): einmal auf /anmelden eingeben, danach trägt ein Cookie ein
daraus abgeleitetes Merkmal (nicht den Schlüssel selbst). Skripte können den Schlüssel auch im
Kopf X-KC-Zugang mitschicken.

Ohne KC_ZUGANG lässt der Server nur den Rechner selbst zu; web/starten.sh startet mit einer
Adresse außer 127.0.0.1 (KC_HOST) gar nicht erst ohne Schlüssel. Die Verbindung ist unverschlüsseltes
HTTP: gedacht für ein vertrauenswürdiges lokales Netz, nicht für das Internet.
"""
from __future__ import annotations

import hashlib
import hmac
import os

COOKIE = "kc_zugang"
KOPF = "x-kc-zugang"
LOKAL = {"127.0.0.1", "::1", "localhost"}
OFFEN = {"/anmelden", "/api/anmelden"}
GUELTIG_S = 30 * 24 * 3600


def schluessel() -> str:
    return os.environ.get("KC_ZUGANG", "")


def merkmal(s: str) -> str:
    """Cookie-Wert: HMAC des Schlüssels, damit der Schlüssel selbst nicht im Browser liegt."""
    return hmac.new(s.encode(), b"klimacheck-sitzung", hashlib.sha256).hexdigest()


def lokal(host: str | None) -> bool:
    return (host or "") in LOKAL


def erlaubt(pfad: str, host: str | None, cookie: str | None, kopf: str | None) -> bool:
    if pfad in OFFEN or lokal(host):
        return True
    s = schluessel()
    if not s:
        return False
    if kopf and hmac.compare_digest(kopf.encode(), s.encode()):
        return True
    return bool(cookie) and hmac.compare_digest(cookie.encode(), merkmal(s).encode())


def pruefen(eingabe: str) -> bool:
    s = schluessel()
    return bool(s) and hmac.compare_digest((eingabe or "").strip().encode(), s.encode())


SEITE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>KlimaCheck – Anmelden</title>
<style>body{font-family:system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:0 1rem;color:#222}
input,button{font:inherit;padding:.4rem .6rem}input{width:100%;box-sizing:border-box;margin:.5rem 0}
#m{color:#a00;min-height:1.2em}</style></head><body>
<h1>KlimaCheck</h1>
<p>Dieser Rechner greift über das Netz auf den KlimaCheck-Server zu. Bitte den Zugangsschlüssel
eingeben (steht auf dem Server in <code>~/.config/klimacheck/umgebung.sh</code>, Zeile
<code>KC_ZUGANG</code>).</p>
<form id="f"><input id="s" type="password" autocomplete="current-password" placeholder="Zugangsschlüssel" autofocus>
<button>Anmelden</button></form><p id="m"></p>
<script>
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
 const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({schluessel:document.getElementById('s').value})});
 if(r.ok){location.href='/'}else{const d=await r.json().catch(()=>({}));document.getElementById('m').textContent=d.detail||'Abgelehnt'}};
</script><script src="/anmeldelink.js"></script></body></html>
"""
