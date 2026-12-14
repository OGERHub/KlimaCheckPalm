"""Absender einer Anfrage: Rechner selbst oder über Tunnel/Proxy, Adresse für Sperren und Protokoll.

Seit Schritt A der Nutzerverwaltung (DECISIONS 13.12.2026) braucht jede Anfrage einen Zugang oder die
Admin-Anmeldung; der frühere gemeinsame LAN-Schlüssel (KC_ZUGANG, Cookie kc_zugang) entfällt. Der Server lauscht nur
auf 127.0.0.1 (web/starten.sh); andere Rechner erreichen ihn über einen HTTPS-Tunnel oder Proxy.
"""
from __future__ import annotations

import ipaddress

# Köpfe, die ein vorgeschalteter Tunnel oder Proxy setzt (Cloudflare: Cf-Connecting-Ip, Cf-Ray). Kommt eine
# Anfrage mit einem davon, stammt sie nicht vom Rechner selbst, auch wenn der Tunnel sie über 127.0.0.1 zustellt.
TUNNEL_KOEPFE = ("cf-connecting-ip", "cf-ray", "x-forwarded-for", "forwarded")
LOKAL = {"127.0.0.1", "::1", "localhost"}


def ueber_tunnel(koepfe) -> bool:
    return any(k in (koepfe or {}) for k in TUNNEL_KOEPFE)


def lokal(host: str | None, koepfe=None) -> bool:
    """Anfrage vom Rechner selbst: lokale Adresse und kein Tunnel- oder Proxykopf (etwa für „im Editor öffnen“)."""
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


ANMELDEKOPF = (
    '<h1>KlimaCheck</h1><span id="sprachwahl" data-sprachwahl-ohne-neuladen data-sprachwahl-browser></span>'
    '<p data-i18n="ui.login.intro">KlimaCheck simuliert das Mikroklima von Schulhöfen und Stadtquartieren '
    'bis hin zu Wäldern und anderen Ökosystemen. Damit kannst du untersuchen, wie Gelände, Vegetation, '
    'Bebauung und Bodenoberflächen Temperatur, Luftströmung und Wärmebelastung beeinflussen.</p>'
)
