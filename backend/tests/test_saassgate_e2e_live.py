"""Live API E2E against running backend (skip if unreachable)."""

from __future__ import annotations

import os
import time
import unittest
import uuid

import requests

BASE = (os.getenv("SAASGATE_E2E_BASE") or "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = 30


def _operator_headers() -> dict[str, str]:
    from pathlib import Path

    tok = ""
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("SAASGATE_OPERATOR_TOKEN="):
                tok = line.split("=", 1)[1].strip()
                break
    if not tok:
        tok = (os.getenv("SAASGATE_OPERATOR_TOKEN") or "").strip()
    if not tok:
        raise unittest.SkipTest("SAASGATE_OPERATOR_TOKEN required for live bootstrap")
    return {"X-SaaSGate-Operator-Token": tok}


def _ok(path: str, method: str = "GET", **kwargs) -> dict:
    url = f"{BASE}{path}"
    r = requests.request(method, url, timeout=TIMEOUT, **kwargs)
    if r.status_code >= 400:
        raise AssertionError(f"{method} {path} -> {r.status_code}: {r.text[:500]}")
    return r.json()


@unittest.skipUnless(
    os.getenv("SAASGATE_E2E_SKIP") != "1",
    "Set SAASGATE_E2E_SKIP=1 to skip live E2E",
)
@unittest.skipIf(
    os.getenv("SAASGATE_E2E_FORCE") != "1",
    "Live E2E skipped by default (stale :8014 common). Set SAASGATE_E2E_FORCE=1 to run.",
)
class SaasGateLiveE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            requests.get(f"{BASE}/api/health", timeout=5)
        except Exception as exc:
            raise unittest.SkipTest(f"Backend not reachable at {BASE}: {exc}") from exc

    def test_01_health_and_billing(self):
        h = _ok("/api/health")
        self.assertEqual(h.get("status"), "ok")
        bill = _ok("/api/saassgate/billing/status")
        self.assertTrue(bill.get("success"))
        self.assertIn(bill.get("flow"), ("direct_signup", "stripe_checkout"))

    def test_02_bootstrap_and_plans(self):
        boot = _ok("/api/saassgate/bootstrap", "POST", headers=_operator_headers())
        self.assertTrue(boot.get("success"))
        plans = _ok("/api/saassgate/apps/wizinvest/plans")
        self.assertTrue(plans.get("success"))
        codes = {p["plan_code"] for p in plans.get("items") or []}
        self.assertTrue({"lite", "business", "corporate"}.issubset(codes))

    def test_03_direct_signup_entitlements(self):
        tag = uuid.uuid4().hex[:8]
        body = {
            "app_code": "wizinvest",
            "plan_code": "lite",
            "company_name": f"E2E Test Co {tag}",
            "admin_email": f"e2e-{tag}@example.com",
            "admin_username": "admin",
        }
        signup = _ok("/api/saassgate/signup", "POST", json=body)
        self.assertTrue(signup.get("success"))
        slug = signup.get("slug")
        self.assertTrue(slug)
        self.assertTrue(signup.get("login_url"))
        self.assertIn("tenant_id", signup)
        self.assertIn("modules", signup)
        self.assertIn("dashboard", signup["modules"])

        ent = _ok(f"/api/saassgate/entitlements?slug={slug}")
        self.assertTrue(ent.get("success"))
        self.assertEqual(ent.get("slug"), slug)
        self.assertEqual(ent.get("plan_code"), "lite")
        self.assertIn("dashboard", ent.get("modules") or [])

    def test_04_checkout_session_direct_mode(self):
        tag = uuid.uuid4().hex[:8]
        body = {
            "app_code": "wizinvest",
            "plan_code": "business",
            "company_name": f"Checkout Co {tag}",
            "admin_email": f"chk-{tag}@example.com",
            "admin_username": "admin",
        }
        chk = _ok("/api/saassgate/checkout/session", "POST", json=body)
        self.assertTrue(chk.get("success"))
        bill = _ok("/api/saassgate/billing/status")
        if not bill.get("stripe_configured"):
            self.assertEqual(chk.get("mode"), "direct")

    def test_05_tenant_settings_header(self):
        tag = uuid.uuid4().hex[:8]
        signup = _ok(
            "/api/saassgate/signup",
            "POST",
            json={
                "app_code": "wizinvest",
                "plan_code": "business",
                "company_name": f"Hdr Co {tag}",
                "admin_email": f"hdr-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        tid = signup.get("tenant_id")
        self.assertTrue(tid)
        r = requests.get(
            f"{BASE}/api/settings/gtt-mode",
            headers={"X-WizInvest-Tenant-Id": tid, "Accept": "application/json"},
            timeout=TIMEOUT,
        )
        self.assertEqual(r.status_code, 200, r.text[:300])
        data = r.json()
        self.assertIn("gtt_mode", data)

    def test_06_corporate_provision_profile(self):
        tag = uuid.uuid4().hex[:8]
        signup = _ok(
            "/api/saassgate/signup",
            "POST",
            json={
                "app_code": "wizinvest",
                "plan_code": "corporate",
                "company_name": f"Corp Co {tag}",
                "admin_email": f"corp-{tag}@example.com",
                "admin_username": "admin",
            },
        )
        self.assertEqual(signup.get("provision_profile"), "dedicated_schema")
        self.assertTrue(signup.get("data_replicated"))


if __name__ == "__main__":
    unittest.main()
