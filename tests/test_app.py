import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from app import Handler

class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
    def test_health_and_readiness(self):
        for path in ("/healthz", "/readyz"):
            with urllib.request.urlopen(self.base+path) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(json.load(r)["status"], "ok")
    def test_status(self):
        with urllib.request.urlopen(self.base+"/api/status") as r:
            info=json.load(r)
            self.assertEqual(info["status"],"operational")
            self.assertIn("release",info)
            self.assertIn("pod",info)
    def test_dashboard(self):
        self.assertIn(b"Cloud Service Status", urllib.request.urlopen(self.base+"/").read())
    def test_not_found(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(self.base+"/not-here")
        self.assertEqual(e.exception.code,404)
