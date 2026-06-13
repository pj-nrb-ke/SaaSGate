"""Runtime configuration, sourced from environment variables.

Secrets never live in code (Constitution, Article VII). Provide them via env or
a secret manager in deployment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env(key: str, default: str = "") -> str:
    return str(os.environ.get(key, default)).strip()


@dataclass(frozen=True)
class Settings:
    # Public base URL of the SaaSGate honeycomb.
    base_url: str = _env("SAASGATE_BASE_URL", "https://saasgate.app")
    # Default fiat currency for credit purchases (multi-currency to follow).
    default_currency: str = _env("SAASGATE_DEFAULT_CURRENCY", "USD")
    # Indicative credit pack economics (100 credits = $20 => $0.20/credit).
    credit_unit_price: float = float(_env("SAASGATE_CREDIT_UNIT_PRICE", "0.20"))
    environment: str = _env("SAASGATE_ENV", "development")


settings = Settings()
