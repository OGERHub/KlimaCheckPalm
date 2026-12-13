"""Sprache ohne Cookie (13.12.2026): kc_sprache entsteht nur beim aktiven Umstellen; sonst gilt die Browsersprache
(Accept-Language), auch für Seiten und Meldungen des Servers."""
import unittest

from starlette.requests import Request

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
        self.assertEqual(server._sprache_aus_cookie(anfrage("kc_sprache=de", "en-US,en;q=0.9")), "de")

    def test_browsersprache_ohne_cookie(self):
        for kopf, erwartet in (("en-US,en;q=0.9,de;q=0.8", "en"), ("de-DE,de;q=0.9", "de"),
                               ("it-IT,en;q=0.5", "en"), ("it-IT", "de"), ("", "de"), (None, "de"),
                               ("en;q=0.2,de;q=0.8", "de"), ("*", "de"), ("EN", "en")):
            with self.subTest(kopf=kopf):
                self.assertEqual(server._sprache_aus_cookie(anfrage(None, kopf)), erwartet)

    def test_unbekanntes_cookie_faellt_auf_browsersprache(self):
        self.assertEqual(server._sprache_aus_cookie(anfrage("kc_sprache=xx", "en")), "en")

    def test_datenschutzseite_in_browsersprache(self):
        self.assertTrue(str(server.datenschutz_seite(anfrage(None, "en-GB"), None).path).endswith("datenschutz.en.html"))
        self.assertTrue(str(server.datenschutz_seite(anfrage(None, "de"), None).path).endswith("datenschutz.html"))


if __name__ == "__main__":
    unittest.main()
