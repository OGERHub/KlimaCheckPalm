"""Echter Browser mit temporärer Webinstanz: zeichnen, laden und entfernen, ohne PALM."""
from pathlib import Path
import shutil
import socket
import subprocess
import threading
import time
import unittest
from unittest.mock import patch

from web.tests import test_profile as hilfe


class SchattendachBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        hilfe.ProfilAPI.setUpClass()

    @classmethod
    def tearDownClass(cls):
        hilfe.ProfilAPI.tearDownClass()

    def test_zeichnen_neu_laden_und_entfernen(self):
        node = shutil.which('node')
        chrome = shutil.which('google-chrome') or shutil.which('chromium')
        if not node or not chrome:
            self.skipTest('Node und Chrome/Chromium erforderlich')
        import uvicorn
        h = hilfe.ProfilAPI('test_localhost_ist_kein_admin')
        h.setUp()
        self.addCleanup(h.tearDown)
        code, _, d = h.api('POST', '/api/szenario', {'standort': 'hof', 'name': 'dach'})
        self.assertEqual(code, 200, d)
        cookie = h.zugang_cookie()
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            url = f'http://127.0.0.1:{sock.getsockname()[1]}'
            server = uvicorn.Server(uvicorn.Config(h.server.app, log_level='error', access_log=False, lifespan='off'))
            with patch.object(h.sp, 'gattungen', return_value=[]):
                thread = threading.Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
                thread.start()
                try:
                    for _ in range(300):
                        if server.started:
                            break
                        time.sleep(.01)
                    self.assertTrue(server.started)
                    result = subprocess.run([node, str(Path(__file__).with_name('schattendach_browser.js')),
                                             url, cookie, chrome], capture_output=True, text=True, timeout=90)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                finally:
                    server.should_exit = True
                    thread.join(timeout=5)
        massnahmen = h.sp.szenario('hof', 'dach')['massnahmen']
        self.assertEqual([m['unterkante'] for m in massnahmen], [3.2, 0])


if __name__ == '__main__':
    unittest.main()
