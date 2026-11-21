"""Tunnel gilt nie als lokal; Absender aus Cf-Connecting-Ip; Sitzungsschlüssel und Admin-Hash (ohne Server)."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import profile, zugaenge, zugang  # noqa: E402

CF = {"cf-connecting-ip": "203.0.113.7", "cf-ray": "8a1b2c3d4e5f-FRA"}


class Tunnel(unittest.TestCase):
    def test_lokal_nur_ohne_tunnelkopf(self):
        self.assertTrue(zugang.lokal("127.0.0.1"))
        self.assertTrue(zugang.lokal("127.0.0.1", {}))
        for kopf in ({"cf-connecting-ip": "203.0.113.7"}, {"cf-ray": "x"}, {"x-forwarded-for": "1.2.3.4"},
                     {"forwarded": "for=1.2.3.4"}):
            self.assertFalse(zugang.lokal("127.0.0.1", kopf), kopf)

    def test_lan_modus_ueber_tunnel_braucht_schluessel(self):
        with patch.dict(os.environ, {"KC_ZUGANG": "geheim"}):
            self.assertTrue(zugang.erlaubt("/api/faelle", "127.0.0.1", None, None))           # am Rechner selbst
            self.assertFalse(zugang.erlaubt("/api/faelle", "127.0.0.1", None, None, CF))      # über den Tunnel
            self.assertTrue(zugang.erlaubt("/api/faelle", "127.0.0.1", zugang.merkmal("geheim"), None, CF))
            self.assertTrue(zugang.erlaubt("/anmelden", "127.0.0.1", None, None, CF))
        with patch.dict(os.environ, {"KC_ZUGANG": ""}):
            self.assertFalse(zugang.erlaubt("/api/faelle", "127.0.0.1", None, None, CF))

    def test_absender(self):
        self.assertEqual(zugang.absender("127.0.0.1", CF), "203.0.113.7")
        self.assertEqual(zugang.absender("127.0.0.1", {"cf-connecting-ip": "kein-ip"}), "127.0.0.1")
        self.assertEqual(zugang.absender("192.168.1.5", CF), "192.168.1.5")    # fremder Absender: Kopf nicht glauben
        self.assertEqual(zugang.absender(None, {}), "unbekannt")


class Schluessel(unittest.TestCase):
    def test_sitzungsschluessel_getrennt_vom_passwort(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "alt", "KC_SITZUNG_SCHLUESSEL": "s" * 40}, clear=False):
            c = profile.admin_cookie()
            self.assertTrue(profile.ist_admin(c))
            with patch.dict(os.environ, {"KC_SITZUNG_SCHLUESSEL": "t" * 40}):
                self.assertFalse(profile.ist_admin(c))                         # neuer Schlüssel beendet Sitzungen
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "alt", "KC_SITZUNG_SCHLUESSEL": ""}):
            self.assertTrue(profile.ist_admin(profile.admin_cookie()))         # Übergang wie bisher
        with patch.dict(os.environ, {"KC_SITZUNG_SCHLUESSEL": "kurz"}), self.assertRaises(ValueError):
            profile.sitzungsschluessel()

    def test_ohne_schluessel_kein_admincookie(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "", "KC_SITZUNG_SCHLUESSEL": "",
                                     "KC_ADMIN_PASSWORT_HASH": zugaenge.passwort_hash("adminpasswort1")}):
            self.assertTrue(profile.passwort_pruefen("adminpasswort1"))
            with self.assertRaises(ValueError):
                profile.admin_cookie()
            self.assertFalse(profile.ist_admin("123.abc"))

    def test_admin_hash_statt_klartext(self):
        h = zugaenge.passwort_hash("adminpasswort1")
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT_HASH": h, "KC_ADMIN_PASSWORT": ""}):
            self.assertTrue(profile.passwort_pruefen("adminpasswort1"))
            self.assertFalse(profile.passwort_pruefen("falsch"))
            self.assertTrue(profile.admin_eingerichtet())
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT_HASH": "", "KC_ADMIN_PASSWORT": "klar"}):
            self.assertTrue(profile.passwort_pruefen("klar"))


if __name__ == "__main__":
    unittest.main()
