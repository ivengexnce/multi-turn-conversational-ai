import unittest
from app import app


class TestConversationalAI(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)

    def test_chat_and_memory_history(self):
        r1 = self.client.post("/chat", json={"message": "Hello there!"})
        self.assertEqual(r1.status_code, 200)
        d1 = r1.get_json()
        self.assertIn("response", d1)
        self.assertIn("latency_ms", d1)

        hist = self.client.get("/history")
        self.assertEqual(hist.status_code, 200)
        self.assertGreaterEqual(len(hist.get_json()["history"]), 1)

    def test_security_headers_and_dos_length_guard(self):
        r = self.client.get("/health")
        self.assertEqual(r.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(r.headers.get("X-Frame-Options"), "DENY")
        oversized = self.client.post("/chat", json={"message": "A" * 2001})
        self.assertEqual(oversized.status_code, 400)


if __name__ == "__main__":
    unittest.main()
