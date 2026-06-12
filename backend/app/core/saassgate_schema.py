"""Best-effort DDL for SaaSGate tables when Alembic has not been applied."""

from __future__ import annotations

import logging

from sqlalchemy import inspect

from app.core.db import engine
from app.models.saassgate import (
    SaasGateApp,
    SaasGateLicenseEvent,
    SaasGatePlan,
    SaasGatePlanModule,
    SaasGateProvision,
)
from app.models.saassgate_checkout import SaasGateCheckoutSession

logger = logging.getLogger("wizinvest.saassgate_schema")


def ensure_saassgate_schema() -> bool:
    try:
        insp = inspect(engine)
    except Exception:
        logger.exception("saassgate_schema: inspect(engine) failed")
        return False

    ok = True
    for model in (
        SaasGateApp,
        SaasGatePlan,
        SaasGatePlanModule,
        SaasGateProvision,
        SaasGateLicenseEvent,
        SaasGateCheckoutSession,
    ):
        table_name = model.__tablename__
        if insp.has_table(table_name):
            continue
        logger.warning(
            "saassgate_schema: table %s missing — creating from ORM.",
            table_name,
        )
        try:
            model.__table__.create(bind=engine, checkfirst=True)
        except Exception:
            logger.exception("saassgate_schema: failed to create %s", table_name)
            ok = False

    return ok
