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
import ipaddress
import os

# Köpfe, die ein vorgeschalteter Tunnel oder Proxy setzt (Cloudflare: Cf-Connecting-Ip, Cf-Ray). Kommt eine
# Anfrage mit einem davon, stammt sie nicht vom Rechner selbst, auch wenn der Tunnel sie über 127.0.0.1 zustellt.
TUNNEL_KOEPFE = ("cf-connecting-ip", "cf-ray", "x-forwarded-for", "forwarded")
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


def ueber_tunnel(koepfe) -> bool:
    return any(k in (koepfe or {}) for k in TUNNEL_KOEPFE)


def lokal(host: str | None, koepfe=None) -> bool:
    """Anfrage vom Rechner selbst: lokale Adresse und kein Tunnel- oder Proxykopf."""
    return (host or "") in LOKAL and not ueber_tunnel(koepfe)


def absender(host: str | None, koepfe=None) -> str:
    """Adresse des Browsers für Sperren und Protokoll. Den Kopf Cf-Connecting-Ip glauben wir nur, wenn die
    Verbindung selbst vom Rechner kommt (der lokale Tunnelprozess); sonst zählt die Verbindungsadresse."""
    wert = (koepfe or {}).get("cf-connecting-ip")
    if (host or "") in LOKAL and wert:
        try:
            return str(ipaddress.ip_address(wert.strip()))
        except ValueError:
            pass
    return host or "unbekannt"


def erlaubt(pfad: str, host: str | None, cookie: str | None, kopf: str | None, koepfe=None) -> bool:
    if pfad in OFFEN or lokal(host, koepfe):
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


ANMELDEKOPF = (
    '<h1>KlimaCheck</h1><span id="sprachwahl" data-sprachwahl-ohne-neuladen data-sprachwahl-browser></span>'
    '<p data-i18n="ui.login.intro">KlimaCheck simuliert das Mikroklima von Schulhöfen und Stadtquartieren '
    'bis hin zu Wäldern und anderen Ökosystemen. Damit kannst du untersuchen, wie Gelände, Vegetation, '
    'Bebauung und Bodenoberflächen Temperatur, Luftströmung und Wärmebelastung beeinflussen.</p>'
)


SEITE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title data-i18n="ui.login.page_title">KlimaCheck – Anmelden</title>
<style>body{font-family:system-ui,sans-serif;max-width:26rem;margin:4rem auto;padding:0 1rem;color:#222}
input,button{font:inherit;padding:.4rem .6rem}input{width:100%;box-sizing:border-box;margin:.5rem 0}
#m{color:#a00;min-height:1.2em}</style></head><body>
""" + ANMELDEKOPF + """
<p><span data-i18n="ui.login.lan_prompt">Dieser Rechner greift über das Netz auf den KlimaCheck-Server zu. Bitte den Zugangsschlüssel eingeben (steht auf dem Server in</span> <code>~/.config/klimacheck/umgebung.sh</code><span data-i18n="ui.login.lan_key_context">, Zeile</span> <code>KC_ZUGANG</code><span data-i18n="ui.login.lan_key_end">).</span></p>
<form id="f"><input id="s" type="password" autocomplete="current-password" placeholder="Zugangsschlüssel" data-i18n-placeholder="ui.login.lan_key" autofocus>
<button data-i18n="ui.login.submit">Anmelden</button></form><p id="m"></p>
<script src="/sprache.js"></script><script>
document.getElementById('f').onsubmit=async e=>{e.preventDefault();
 const r=await fetch('/api/anmelden',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({schluessel:document.getElementById('s').value})});
 if(r.ok){location.href='/'}else{const d=await r.json().catch(()=>({}));document.getElementById('m').textContent=globalThis.KCSprache?.meldung(d,'ui.login.denied','Anmeldung abgelehnt')||(d.detail||'Anmeldung abgelehnt')}};
</script><script src="/anmeldelink.js"></script></body></html>
"""
