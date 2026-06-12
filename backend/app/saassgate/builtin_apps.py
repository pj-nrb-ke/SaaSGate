"""Built-in SaaSGate host apps shipped in saassgate/apps/*.manifest.json."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

# (plan_code, display_name, price_inr, module_ids)
BuiltinPlanSpec = tuple[str, str, Decimal, tuple[str, ...]]

BUILTIN_APP_SPECS: dict[str, dict[str, Any]] = {
    "wizinvest": {
        "git_repo_url": "https://github.com/pj-nrb-ke/WizInvest",
        "plans": (
            ("lite", "Lite", Decimal("999.00"), ("dashboard", "portfolio_advisor", "reports")),
            (
                "business",
                "Business",
                Decimal("4999.00"),
                (
                    "dashboard",
                    "portfolio_advisor",
                    "autopilot_buy",
                    "wealth_builder",
                    "reports",
                ),
            ),
            (
                "corporate",
                "Corporate",
                Decimal("14999.00"),
                (
                    "dashboard",
                    "portfolio_advisor",
                    "autopilot_buy",
                    "autopilot_sell",
                    "wealth_builder",
                    "ai_advisor",
                    "trader_desk",
                    "reports",
                ),
            ),
        ),
    },
    "wizvault": {
        "git_repo_url": "https://github.com/pj-nrb-ke/WizInvest",
        "plans": (
            ("starter", "Starter", Decimal("499.00"), ("dashboard", "learning_vault")),
            (
                "professional",
                "Professional",
                Decimal("1999.00"),
                ("dashboard", "learning_vault", "research_hub"),
            ),
            (
                "enterprise",
                "Enterprise",
                Decimal("7999.00"),
                (
                    "dashboard",
                    "learning_vault",
                    "research_hub",
                    "knowledge_exports",
                ),
            ),
        ),
    },
}

PRIMARY_HOST_APP = "wizinvest"


def list_builtin_app_codes() -> list[str]:
    return sorted(BUILTIN_APP_SPECS.keys())


def host_login_path(*, app_code: str, slug: str) -> str:
    """Relative path where the customer lands after signup (host app implements UI)."""
    code = str(app_code or "").strip().lower()
    s = str(slug or "").strip().lower()
    if code == PRIMARY_HOST_APP:
        return f"/t/{s}"
    return f"/h/{code}/{s}"


def host_login_url(*, app_code: str, slug: str, host_base_url: str) -> str:
    base = str(host_base_url or "").rstrip("/")
    return f"{base}{host_login_path(app_code=app_code, slug=slug)}"
