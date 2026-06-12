"""Replicate default tenant-owned rows for a new SaaSGate customer."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.db import engine
from app.models.app_setting import AppSetting
from app.models.autopilot_buy_setting import AutoPilotBuySetting
from app.models.strategy_mode_setting import StrategyModeSetting

logger = logging.getLogger("wizinvest.saassgate.replicate")

_DEFAULT_APP_SETTINGS = (
    ("gtt_mode", "manual"),
    ("gtt_polling_interval_seconds", "300"),
    ("decimal_places", "4"),
    ("buy_monthly_budget", "100000"),
)

_TEMPLATE_STRATEGY_MODES = (
    ("conservative", "Conservative", 25.0, 70, 1),
    ("balanced", "Balanced", 50.0, 60, 2),
    ("aggressive", "Aggressive", 75.0, 50, 3),
)


def ensure_dedicated_schema(slug: str) -> str | None:
    """Create an isolated PostgreSQL schema for enterprise profile (metadata hook)."""
    if engine.dialect.name != "postgresql":
        return None
    schema_name = ("saas_" + str(slug or "").replace("-", "_"))[:63]
    if not schema_name.replace("_", "").isalnum():
        return None
    try:
        with engine.begin() as conn:
            conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"'))
        return schema_name
    except Exception:
        logger.exception("ensure_dedicated_schema failed slug=%s", slug)
        return None


def replicate_tenant_defaults(db: Session, *, tenant_id: uuid.UUID) -> dict[str, Any]:
    """Seed per-tenant settings so new customers are not empty after signup."""
    now = datetime.now(timezone.utc)
    counts = {"app_settings": 0, "strategy_modes": 0, "autopilot_buy": 0}

    ap_exists = (
        db.execute(
            select(AutoPilotBuySetting.id).where(AutoPilotBuySetting.tenant_id == tenant_id)
        )
        .scalars()
        .first()
    )
    if not ap_exists:
        db.add(
            AutoPilotBuySetting(
                monthly_buy_budget=100000,
                budget_mode="RECURRING",
                strategy_mode="BALANCED",
                tenant_id=tenant_id,
                created_at=now,
                updated_at=now,
            )
        )
        counts["autopilot_buy"] = 1

    db.flush()
    return counts
