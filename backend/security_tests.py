"""
AI Health Guardian v4.0
Centralized Security Regression Tests

Run:
    python security_tests.py
"""

import io
import unittest

from fastapi.testclient import TestClient

from server import app


class SecurityTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app, base_url="http://localhost")

    def test_health_endpoint(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["status"],
            "healthy"
        )

    def test_security_headers(self):
        response = self.client.get("/health")

        self.assertEqual(
            response.headers.get("x-content-type-options"),
            "nosniff"
        )

        self.assertEqual(
            response.headers.get("x-frame-options"),
            "DENY"
        )

        self.assertEqual(
            response.headers.get("cache-control"),
            "no-store"
        )

        self.assertEqual(
            response.headers.get("referrer-policy"),
            "no-referrer"
        )

    def test_invalid_pdf(self):
        endpoints = [
            "/upload-policy",
            "/analyze-policy",
            "/hospital-bill/analyze",
            "/claim/analyze",
        ]

        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.post(
                    endpoint,
                    files={
                        "file": (
                            "invalid.pdf",
                            io.BytesIO(b"Not a valid PDF"),
                            "application/pdf"
                        )
                    }
                )

                self.assertEqual(
                    response.status_code,
                    400
                )

    def test_oversized_pdf(self):
        content = (
            b"%PDF-1.4\n"
            + b"A" * (11 * 1024 * 1024)
        )

        response = self.client.post(
            "/hospital-bill/analyze",
            files={
                "file": (
                    "oversized.pdf",
                    io.BytesIO(content),
                    "application/pdf"
                )
            }
        )

        self.assertEqual(
            response.status_code,
            413
        )

    def test_missing_pdf(self):
        response = self.client.post(
            "/hospital-bill/analyze"
        )

        self.assertEqual(
            response.status_code,
            422
        )

    def test_chatbot_health(self):
        response = self.client.get(
            "/insurance-chatbot/health"
        )

        self.assertEqual(
            response.status_code,
            200
        )

    def test_untrusted_host(self):
        response = self.client.get(
            "/health",
            headers={
                "Host": "untrusted.example"
            }
        )

        self.assertEqual(
            response.status_code,
            400
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)