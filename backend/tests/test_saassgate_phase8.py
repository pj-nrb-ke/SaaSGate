"""Phase 8: second host app (wizvault) + multi-app bootstrap."""

from __future__ import annotations

import unittest
import uuid

from fastapi.testclient import TestClient

from app.main import app
from app.saassgate.builtin_apps import host_login_path, host_login_url, list_builtin_app_codes
from app.saassgate.manifest import load_manifest_file
from tests.saassgate_test_helpers import ensure_test_operator_token, operator_headers

client = TestClient(app)


class SaasGatePhase8Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.core.saassgate_schema import ensure_saassgate_schema
        from app.core.tenant_scope_schema import ensure_tenant_scope_schema

        ensure_saassgate_schema()
        ensure_tenant_scope_schema()
        ensure_test_operator_token()
        boot = client.post("/api/saassgate/bootstrap", headers=operator_headers())
        if boot.status_code != 200:
            raise unittest.SkipTest(f"bootstrap failed: {boot.status_code} {boot.text[:300]}")

    def test_builtin_registry_includes_wizvault(self):
        codes = list_builtin_app_codes()
        self.assertIn("wizinvest", codes)
        self.assertIn("wizvault", codes)

    def test_load_wizvault_manifest(self):
        m = load_manifest_file("wizvault")
        self.assertEqual(m["app_id"], "wizvault")
        ids = {x["id"] for x in m["modules"]}
        self.assertIn("learning_vault", ids)

    def test_host_login_paths(self):
        self.assertEqual(host_login_path(app_code="wizinvest", slug="acme"), "/t/acme")
        self.assertEqual(host_login_path(app_code="wizvault", slug="acme"), "/h/wizvault/acme")
        url = host_login_url(
            app_code="wizvault",
            slug="acme",
            host_base_url="http://127.0.0.1:5173",
        )
        self.assertTrue(url.endswith("/h/wizvault/acme"))

    def test_bootstrap_seeds_both_apps(self):
        boot = client.post("/api/saassgate/bootstrap", headers=operator_headers()).json()
        self.assertTrue(boot.get("success"))
        codes = set(boot.get("app_codes") or [])
        self.assertIn("wizinvest", codes)
        self.assertIn("wizvault", codes)

    def test_list_apps_includes_wizvault(self):
        items = client.get("/api/saassgate/apps", headers=operator_headers()).json().get("items") or []
        codes = {a["app_code"] for a in items}
        self.assertIn("wizvault", codes)

    def test_public_catalog(self):
        cat = client.get("/api/saassgate/apps/public-catalog").json()
        codes = {x["app_code"] for x in cat.get("items") or []}
        self.assertIn("wizvault", codes)
        self.assertIn("wizinvest", codes)

    def test_wizvault_plans(self):
        r = client.get("/api/saassgate/apps/wizvault/plans")
        self.assertEqual(r.status_code, 200)
        codes = {p["plan_code"] for p in r.json().get("items") or []}
        self.assertIn("starter", codes)
        self.assertIn("professional", codes)

    def test_wizvault_signup_and_entitlements(self):
        tag = uuid.uuid4().hex[:8]
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizvault",
                "plan_code": "starter",
                "company_name": f"Vault Co {tag}",
                "admin_email": f"vault-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        self.assertTrue(data.get("success"))
        self.assertEqual(data.get("app_code"), "wizvault")
        self.assertIn("learning_vault", data.get("modules") or [])
        self.assertIn("/h/wizvault/", data.get("login_url") or "")

        slug = data["slug"]
        e = client.get(f"/api/saassgate/entitlements?slug={slug}")
        self.assertEqual(e.status_code, 200)
        ent = e.json()
        self.assertEqual(ent.get("app_code"), "wizvault")
        self.assertEqual(ent.get("host_entry_path"), f"/h/wizvault/{slug}")
        self.assertFalse(ent.get("is_primary_host"))

    def test_entitlements_app_code_mismatch(self):
        tag = uuid.uuid4().hex[:8]
        signup = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizvault",
                "plan_code": "starter",
                "company_name": f"Mismatch {tag}",
                "admin_email": f"mis-{tag}@example.com",
                "admin_username": "admin",
            },
        ).json()
        slug = signup["slug"]
        bad = client.get(f"/api/saassgate/entitlements?slug={slug}&app_code=wizinvest")
        self.assertEqual(bad.status_code, 404)

    def test_wizinvest_signup_still_uses_t_path(self):
        tag = uuid.uuid4().hex[:8]
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "wizinvest",
                "plan_code": "lite",
                "company_name": f"WI {tag}",
                "admin_email": f"wi-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        login = r.json().get("login_url") or ""
        self.assertIn("/t/", login)
        self.assertNotIn("/h/wizinvest/", login)

    def test_unknown_app_signup_404(self):
        r = client.post(
            "/api/saassgate/signup",
            json={
                "app_code": "nonexistent_app",
                "plan_code": "lite",
                "company_name": "Unknown App Co",
                "admin_email": "unknown@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(r.status_code, 404)


if __name__ == "__main__":
    unittest.main()
