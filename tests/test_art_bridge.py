import functools
import http.server
import pathlib
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.request
from types import SimpleNamespace
import art_bridge as bridge

class BridgeTests(unittest.TestCase):
    def test_project_url(self):
        self.assertEqual(bridge.project_url("NIGHT-PATROL-404"),"http://127.0.0.1:8765/visual-engine/unified/?project=NIGHT-PATROL-404")
        self.assertNotIn("?",bridge.project_url())
        for project in ("../other","a&project=b","https://example.com","x"*81,123):
            with self.assertRaises(ValueError):bridge.project_url(project)
    def test_dependency_failure_does_not_open(self):
        b=bridge.ArtBridge(0)
        with patch.object(bridge,"art_module",return_value=SimpleNamespace(check=lambda:["missing"])),patch.object(bridge.webbrowser,"open") as opener:
            with self.assertRaises(ValueError):b.open("Demo")
            opener.assert_not_called();self.assertIsNone(b.server)
    def test_loopback_lifecycle(self):
        # Real HTTP loopback with accepted handler; dependency presence is mocked only.
        module=bridge.art_module();b=bridge.ArtBridge(0)
        with patch.object(bridge,"art_module",return_value=module),patch.object(module,"check",return_value=[]),patch.object(bridge.webbrowser,"open",return_value=True) as opener:
            try:
                url=b.open("Demo");port=b.server.server_port
                self.assertEqual(b.server.server_address[0],"127.0.0.1")
                self.assertEqual(url,bridge.project_url("Demo",port))
                with urllib.request.urlopen(url,timeout=5) as response:
                    self.assertIn(b"UNIFIED ART DEPARTMENT",response.read())
                self.assertEqual(b.start(),port)
                self.assertEqual(b.open(),bridge.project_url(None,port))
                self.assertEqual(opener.call_count,2)
            finally:b.close()
            self.assertIsNone(b.server);self.assertIsNone(b.thread)
    def test_occupied_port_fails_closed(self):
        with http.server.ThreadingHTTPServer(("127.0.0.1",0),http.server.SimpleHTTPRequestHandler) as server:
            b=bridge.ArtBridge(server.server_port)
            module=bridge.art_module()
            with patch.object(bridge,"art_module",return_value=module),patch.object(module,"check",return_value=[]),patch.object(bridge.webbrowser,"open") as opener:
                with self.assertRaises(ValueError):b.open()
                opener.assert_not_called()
    def test_second_listener_cannot_reuse_bridge_port(self):
        module=bridge.art_module()
        b=bridge.ArtBridge(0)
        with patch.object(bridge,"art_module",return_value=module),patch.object(module,"check",return_value=[]):
            try:
                port=b.start()
                with self.assertRaises(OSError):
                    with module.ExclusiveServer(("127.0.0.1",port),http.server.SimpleHTTPRequestHandler):
                        self.fail("A second exclusive listener was opened")
            finally:b.close()
    def test_actual_launcher_is_available(self):
        self.assertTrue(callable(bridge.art_module().check))

if __name__=="__main__":
    unittest.main()
