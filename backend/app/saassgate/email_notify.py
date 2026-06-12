"""Welcome email for new SaaSGate provisions (Brevo via brevo.local.txt)."""

from __future__ import annotations

import html as html_lib
import logging
from typing import Any

from app.services.brevo_mail import send_transactional_email

logger = logging.getLogger("wizinvest.saassgate.email")


def build_welcome_email_body(
    *,
    company_name: str,
    plan_name: str,
    login_url: str,
    admin_username: str,
) -> str:
    return (
        f"Welcome to WizInvest — {company_name}\n\n"
        f"Your plan: {plan_name}\n"
        f"Workspace URL: {login_url}\n"
        f"Admin username: {admin_username}\n\n"
        "Open the workspace URL to activate your tenant and sign in to Zerodha from Settings.\n"
        "Do not share this link publicly.\n"
    )


def build_welcome_email_html(
    *,
    company_name: str,
    plan_name: str,
    login_url: str,
    admin_username: str,
) -> str:
    esc = html_lib.escape
    return (
        f"<p>Welcome to <strong>WizInvest</strong> — {esc(company_name)}.</p>"
        f"<p>Your plan: <strong>{esc(plan_name)}</strong></p>"
        f"<p><a href=\"{esc(login_url)}\">Open your workspace</a></p>"
        f"<p>Admin username: {esc(admin_username)}</p>"
        "<p>Sign in to Zerodha from Settings after opening your workspace.</p>"
        "<p><small>Do not share this link publicly.</small></p>"
    )


def send_welcome_email(
    *,
    to_email: str,
    company_name: str,
    plan_name: str,
    login_url: str,
    admin_username: str,
) -> dict[str, Any]:
    """Send welcome email. Never includes license_key or broker secrets."""
    text = build_welcome_email_body(
        company_name=company_name,
        plan_name=plan_name,
        login_url=login_url,
        admin_username=admin_username,
    )
    subject = f"Your WizInvest workspace is ready — {company_name}"
    return send_transactional_email(
        to_email=to_email,
        to_name=company_name,
        subject=subject,
        text_body=text,
        html_body=build_welcome_email_html(
            company_name=company_name,
            plan_name=plan_name,
            login_url=login_url,
            admin_username=admin_username,
        ),
    )
