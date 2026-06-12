"""SaaSGate operator authentication."""

from __future__ import annotations

import os
import unittest

from fastapi.testclient import TestClient

from app.main import app
from tests.saassgate_test_helpers import TEST_OPERATOR_TOKEN, operator_headers

client = TestClient(app)


class SaasGateOperatorAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["SAASGATE_OPERATOR_TOKEN"] = TEST_OPERATOR_TOKEN
        from app.core.saassgate_schema import ensure_saassgate_schema

        ensure_saassgate_schema()

    def test_operator_config(self):
        r = client.get("/api/saassgate/operator/config")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body.get("auth_required"))

    def test_bootstrap_rejects_without_token(self):
        r = client.post("/api/saassgate/bootstrap")
        self.assertEqual(r.status_code, 401)

    def test_bootstrap_accepts_operator_token(self):
        r = client.post("/api/saassgate/bootstrap", headers=operator_headers())
        self.assertEqual(r.status_code, 200, r.text[:200])

    def test_operator_session_validates_token(self):
        bad = client.post(
            "/api/saassgate/operator/session",
            json={"token": "wrong-token-value"},
        )
        self.assertEqual(bad.status_code, 401)
        ok = client.post(
            "/api/saassgate/operator/session",
            json={"token": TEST_OPERATOR_TOKEN},
        )
        self.assertEqual(ok.status_code, 200)

    def test_public_signup_without_operator_token(self):
        slug = f"pub-{os.getpid()}"
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizinvest",
                "plan_code": "lite",
                "company_name": f"Public Co {slug}",
                "admin_email": f"pub-{slug}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text[:300])

    def test_provisions_requires_operator(self):
        r = client.get("/api/saassgate/provisions?limit=5")
        self.assertEqual(r.status_code, 401)


if __name__ == "__main__":
    unittest.main()
