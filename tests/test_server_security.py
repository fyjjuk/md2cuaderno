import http.client
import json
import threading
import unittest

from md2cuaderno.paths import PROFILES_DIR, safe_resolve_under
from md2cuaderno.studio.server import create_server


class TestServerSecurity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _get(self, path: str):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        conn.request("GET", path)
        resp = conn.getresponse()
        body = resp.read()
        conn.close()
        return resp.status, body

    def test_safe_resolve_blocks_traversal(self):
        with self.assertRaises(ValueError):
            safe_resolve_under(PROFILES_DIR, "../../etc/passwd")
        with self.assertRaises(ValueError):
            safe_resolve_under(PROFILES_DIR, "/etc/passwd")
        valid = safe_resolve_under(PROFILES_DIR, "profiles/justus_2caras.json", allowed_suffixes=(".json",))
        self.assertTrue(valid.exists())

    def test_api_blocks_path_traversal(self):
        for endpoint in (
            "/api/input_content?file=../../etc/passwd",
            "/api/profile?file=../../etc/passwd",
            "/api/calibration_info?file=../../etc/passwd",
            "/api/calibration_page?file=../../etc/passwd&page=1",
        ):
            with self.subTest(endpoint=endpoint):
                status, _ = self._get(endpoint)
                self.assertEqual(status, 403)

    def test_api_lists_profiles_and_inputs(self):
        status, body = self._get("/api/profiles")
        self.assertEqual(status, 200)
        profiles = json.loads(body.decode("utf-8"))
        self.assertTrue(any("justus_2caras.json" in p for p in profiles))


if __name__ == "__main__":
    unittest.main()
