"""SaaSGate E2E via FastAPI TestClient (current code + real DB)."""

from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient

from app.main import app
from tests.saassgate_test_helpers import ensure_test_operator_token, operator_headers

client = TestClient(app)


class SaasGateIntegrationE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.core.saassgate_schema import ensure_saassgate_schema
        from app.core.tenant_scope_schema import ensure_tenant_scope_schema

        ensure_saassgate_schema()
        ensure_tenant_scope_schema()
        ensure_test_operator_token()
        r = client.post("/api/saassgate/bootstrap", headers=operator_headers())
        if r.status_code != 200:
            raise unittest.SkipTest(f"bootstrap failed: {r.status_code} {r.text[:200]}")

    def test_billing_status(self):
        r = client.get("/api/saassgate/billing/status")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data.get("success"))
        self.assertIn(data.get("flow"), ("direct_signup", "stripe_checkout"))

    def test_plans_public(self):
        r = client.get("/api/saassgate/apps/wizinvest/plans")
        self.assertEqual(r.status_code, 200)
        codes = {p["plan_code"] for p in r.json().get("items") or []}
        self.assertIn("business", codes)

    def test_signup_and_entitlements_lite(self):
        tag = uuid.uuid4().hex[:8]
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizinvest",
                "plan_code": "lite",
                "company_name": f"Integ Co {tag}",
                "admin_email": f"int-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        self.assertTrue(data.get("success"))
        slug = data["slug"]
        self.assertIn("dashboard", data.get("modules") or [])

        e = client.get(f"/api/saassgate/entitlements?slug={slug}")
        self.assertEqual(e.status_code, 200)
        ent = e.json()
        self.assertEqual(ent.get("plan_code"), "lite")

    def test_checkout_session_direct(self):
        tag = uuid.uuid4().hex[:8]
        r = client.post(
            "/api/saassgate/checkout/session",
            json={
                "app_code": "wizinvest",
                "plan_code": "business",
                "company_name": f"Chk {tag}",
                "admin_email": f"chk-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        self.assertTrue(data.get("success"))
        bill = client.get("/api/saassgate/billing/status").json()
        if not bill.get("stripe_configured"):
            self.assertEqual(data.get("mode"), "direct")

    def test_corporate_dedicated_schema(self):
        tag = uuid.uuid4().hex[:8]
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizinvest",
                "plan_code": "corporate",
                "company_name": f"Corp {tag}",
                "admin_email": f"corp-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json().get("provision_profile"), "dedicated_schema")

    def test_tenant_header_settings(self):
        tag = uuid.uuid4().hex[:8]
        signup = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizinvest",
                "plan_code": "business",
                "company_name": f"Hdr {tag}",
                "admin_email": f"hdr-{tag}@example.com",
                "admin_username": "admin",
            },
        ).json()
        tid = signup["tenant_id"]
        r = client.get(
            "/api/settings/gtt-mode",
            headers={"X-WizInvest-Tenant-Id": tid},
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn("gtt_mode", r.json())

    def test_provisions_list(self):
        r = client.get("/api/saassgate/provisions?limit=5", headers=operator_headers())
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json().get("success"))

    def test_wizvault_public_catalog_and_signup(self):
        cat = client.get("/api/saassgate/apps/public-catalog")
        self.assertEqual(cat.status_code, 200)
        codes = {x["app_code"] for x in cat.json().get("items") or []}
        self.assertIn("wizvault", codes)

        tag = uuid.uuid4().hex[:8]
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizvault",
                "plan_code": "starter",
                "company_name": f"E2E Vault {tag}",
                "admin_email": f"e2e-vault-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn("/h/wizvault/", r.json().get("login_url") or "")


if __name__ == "__main__":
    unittest.main()
