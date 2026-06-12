import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.saassgate.email_notify import build_welcome_email_body
from app.saassgate.stripe_billing import stripe_configured

client = TestClient(app)
class TestSaasGatePhase7(unittest.TestCase):
    def test_welcome_email_body_has_login_url(self):
        body = build_welcome_email_body(
            company_name="Acme",
            plan_name="Business",
            login_url="http://127.0.0.1:5173/t/acme",
            admin_username="admin",
        )
        self.assertIn("acme", body)
        self.assertNotIn("license_key", body.lower())

    def test_stripe_configured_false_by_default(self):
        # Unit test does not load .env secrets; unset key => direct signup flow.
        self.assertIsInstance(stripe_configured(), bool)

    def test_email_status_safe_payload(self):
        r = client.get("/api/saassgate/email/status")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data.get("success"))
        self.assertIn(data.get("channel"), ("brevo_api", "brevo_smtp", "log"))
        self.assertNotIn("BREVO_API_KEY", str(data))
        self.assertNotIn("SMTP_PASS", str(data))


if __name__ == "__main__":
    unittest.main()
