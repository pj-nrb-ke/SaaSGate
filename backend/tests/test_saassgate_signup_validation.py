"""SaaSGate signup validation and idempotent provision."""

from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient

from app.main import app
from tests.saassgate_test_helpers import ensure_test_operator_token, operator_headers

client = TestClient(app)


class SaasGateSignupValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.core.saassgate_schema import ensure_saassgate_schema
        from app.core.tenant_scope_schema import ensure_tenant_scope_schema

        ensure_saassgate_schema()
        ensure_tenant_scope_schema()
        ensure_test_operator_token()
        r = client.post("/api/saassgate/bootstrap", headers=operator_headers())
        if r.status_code != 200:
            raise unittest.SkipTest(f"bootstrap failed: {r.status_code}")

    def test_invalid_email_rejected(self):
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizinvest",
                "plan_code": "lite",
                "company_name": "Bad Email Co",
                "admin_email": "not-an-email",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 422, r.text)

    def test_duplicate_signup_returns_existing(self):
        tag = uuid.uuid4().hex[:8]
        email = f"dup-{tag}@example.com"
        payload = {
            "app_code": "wizinvest",
            "plan_code": "lite",
            "company_name": f"Dup Co {tag}",
            "admin_email": email,
            "admin_username": "admin",
        }
        r1 = client.post("/api/saassgate/signup", json=payload)
        self.assertEqual(r1.status_code, 200, r1.text)
        d1 = r1.json()
        self.assertTrue(d1.get("success"))
        self.assertFalse(d1.get("idempotent"))
        slug1 = d1.get("slug")

        r2 = client.post("/api/saassgate/signup", json=payload)
        self.assertEqual(r2.status_code, 200, r2.text)
        d2 = r2.json()
        self.assertTrue(d2.get("success"))
        self.assertTrue(d2.get("idempotent"))
        self.assertEqual(d2.get("slug"), slug1)
        self.assertEqual(d2.get("tenant_id"), d1.get("tenant_id"))


if __name__ == "__main__":
    unittest.main()
