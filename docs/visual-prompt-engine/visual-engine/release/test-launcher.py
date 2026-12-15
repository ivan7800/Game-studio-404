"""Tests local launcher access controls and missing-dependency diagnostic."""
import functools
import http.client
import http.server
import threading
import unittest
from launch import ART, Handler, check, version_matches

class LauncherTests(unittest.TestCase):
    def test_exact_package_version(self):
        for value in ("0.8.24", "v0.8.24"):
            self.assertTrue(version_matches(value, "0.8.24"))
        for value in ("0.8.23", "v0.8.25", "0.8.24-beta", " 0.8.24", "vv0.8.24", None, 824):
            self.assertFalse(version_matches(value, "0.8.24"))

    def test_check_dependencies(self):
        self.assertEqual(check(), [])

    def test_loopback_static(self):
        handler=functools.partial(Handler,directory=str(ART))
        with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            def get(path,host=None):
                conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                conn.request("GET",path,headers={} if host is None else {"Host":host})
                res=conn.getresponse()
                result=(res.status,res.read(),res.getheader("X-Content-Type-Options"))
                conn.close()
                return result
            try:
                status,body,nosniff=get("/visual-engine/unified/")
                self.assertEqual(status,200)
                self.assertIn(b"UNIFIED ART DEPARTMENT",body)
                self.assertEqual(nosniff,"nosniff")
                self.assertEqual(get("/visual-engine/unified/","evil.invalid")[0],403)
                self.assertEqual(get("/visual-engine/release/launch.py")[0],403)
                self.assertEqual(get("/%2e%2e/README.md")[0],403)
                self.assertEqual(get("/visual-engine/unified/.gitignore")[0],403)
                self.assertNotEqual(get("/visual-engine/release/")[0],200)
            finally:
                server.shutdown()

if __name__=="__main__":
    unittest.main()
