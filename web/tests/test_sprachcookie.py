"""Sprache ohne Cookie (13.12.2026): kc_sprache2 entsteht nur beim aktiven Umstellen; sonst gilt die Browsersprache
(Accept-Language), auch für Seiten und Meldungen des Servers.

Nacharbeit 13.12.2026 (Muster kc_nutzer/kc_zugang2): Das alte Cookie kc_sprache wurde bis dahin auch ohne Umstellen
gesetzt. Es hat keine Wirkung mehr und wird bei der nächsten Anfrage gelöscht, damit die Aussage der
Datenschutzhinweise sofort stimmt."""
import asyncio
import unittest

from starlette.requests import Request

from web.tests import test_profile as hilfe  # noqa: F401 (setzt den Importpfad)
from klimacheck_web import server


def anfrage(cookie=None, sprache=None):
    kopf = []
    if cookie is not None:
        kopf.append((b"cookie", cookie.encode()))
    if sprache is not None:
        kopf.append((b"accept-language", sprache.encode()))
    return Request({"type": "http", "headers": kopf})


class Anfragesprache(unittest.TestCase):
    def test_cookie_vor_browsersprache(self):
        self.assertEqual(server._sprache_aus_cookie(anfrage("kc_sprache2=de", "en-US,en;q=0.9")), "de")

    def test_browsersprache_ohne_cookie(self):
        for kopf, erwartet in (("en-US,en;q=0.9,de;q=0.8", "en"), ("de-DE,de;q=0.9", "de"),
                               ("it-IT,en;q=0.5", "en"), ("it-IT", "de"), ("", "de"), (None, "de"),
                               ("en;q=0.2,de;q=0.8", "de"), ("*", "de"), ("EN", "en")):
            with self.subTest(kopf=kopf):
                self.assertEqual(server._sprache_aus_cookie(anfrage(None, kopf)), erwartet)

    def test_unbekanntes_cookie_faellt_auf_browsersprache(self):
        self.assertEqual(server._sprache_aus_cookie(anfrage("kc_sprache2=xx", "en")), "en")

    def test_altes_cookie_ohne_wirkung(self):
        self.assertEqual(server.SPRACH_COOKIE, "kc_sprache2")
        self.assertEqual(server.ALTER_SPRACH_COOKIE, "kc_sprache")
        self.assertEqual(server._sprache_aus_cookie(anfrage("kc_sprache=en", "de-DE")), "de")
        self.assertEqual(server._sprache_aus_cookie(anfrage("kc_sprache=en; kc_sprache2=en", "de-DE")), "en")

    def test_datenschutzseite_in_browsersprache(self):
        self.assertTrue(str(server.datenschutz_seite(anfrage(None, "en-GB"), None).path).endswith("datenschutz.en.html"))
        self.assertTrue(str(server.datenschutz_seite(anfrage(None, "de"), None).path).endswith("datenschutz.html"))


class AltesCookieLoeschen(unittest.TestCase):
    """Jede Antwort auf eine Anfrage mit dem alten Cookie löscht es, auch offene Pfade und Abweisungen."""

    def anfrage(self, pfad, cookie):
        kopfzeilen = []

        async def mitschreiben(scope, receive, send):
            async def senden(m):
                if m["type"] == "http.response.start":
                    kopfzeilen.extend(v.decode() for k, v in m["headers"] if k == b"set-cookie")
                await send(m)
            await server.app(scope, receive, senden)
        code, _, _ = asyncio.run(hilfe.asgi(mitschreiben, "GET", pfad, None, cookie))
        return code, kopfzeilen

    def loeschungen(self, kopfzeilen):
        return [w for w in kopfzeilen if w.startswith("kc_sprache=")]

    def test_alte_cookies_werden_geloescht(self):
        for pfad in ("/api/sprache/de", "/anmelden", "/datenschutz", "/api/szenarien"):
            with self.subTest(pfad=pfad):
                code, kopf = self.anfrage(pfad, "kc_sprache=en")
                geloescht = self.loeschungen(kopf)
                self.assertEqual(len(geloescht), 1, (code, kopf))
                self.assertIn("Max-Age=0", geloescht[0])
                self.assertIn("Path=/", geloescht[0])

    def test_ohne_altes_cookie_kein_loeschkopf(self):
        for cookie in (None, "kc_sprache2=en"):
            with self.subTest(cookie=cookie):
                _, kopf = self.anfrage("/api/sprache/de", cookie)
                self.assertEqual(self.loeschungen(kopf), [])
                self.assertEqual([w for w in kopf if w.startswith("kc_sprache2=")], [])   # der Server setzt es nie


if __name__ == "__main__":
    unittest.main()
