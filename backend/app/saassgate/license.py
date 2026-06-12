"""Entitlements resolution for host apps."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.saassgate import (
    SaasGateApp,
    SaasGatePlan,
    SaasGatePlanModule,
    SaasGateProvision,
)
from app.saassgate.builtin_apps import PRIMARY_HOST_APP, host_login_path


def get_entitlements_by_slug(db: Session, *, slug: str) -> dict[str, Any]:
    slug_n = str(slug or "").strip().lower()
    if not slug_n:
        raise ValueError("slug is required.")

    row = (
        db.execute(
            select(SaasGateProvision, SaasGatePlan, SaasGateApp)
            .join(SaasGatePlan, SaasGatePlan.id == SaasGateProvision.plan_id)
            .join(SaasGateApp, SaasGateApp.id == SaasGateProvision.app_id)
            .where(SaasGateProvision.slug == slug_n)
        )
        .first()
    )
    if not row:
        raise ValueError("Unknown tenant slug.")

    provision, plan, app = row
    if str(provision.status or "") != "active":
        raise ValueError("Tenant subscription is not active.")

    module_rows = (
        db.execute(
            select(SaasGatePlanModule.module_id).where(SaasGatePlanModule.plan_id == plan.id)
        )
        .scalars()
        .all()
    )
    modules = sorted({str(m) for m in module_rows})

    manifest_modules = (app.modules_json or {}).get("modules") or []
    module_labels = {
        str(m.get("id")): str(m.get("label") or m.get("id"))
        for m in manifest_modules
        if isinstance(m, dict) and m.get("id")
    }

    return {
        "success": True,
        "slug": provision.slug,
        "app_code": app.app_code,
        "host_entry_path": host_login_path(app_code=app.app_code, slug=provision.slug),
        "is_primary_host": app.app_code == PRIMARY_HOST_APP,
        "plan_code": plan.plan_code,
        "plan_name": plan.display_name,
        "license_key": provision.license_key,
        "company_name": provision.company_name,
        "modules": modules,
        "module_details": [
            {"module_id": mid, "label": module_labels.get(mid, mid)} for mid in modules
        ],
        "max_seats": int(plan.max_seats or 5),
        "tenant_id": str(provision.tenant_id) if provision.tenant_id else None,
    }
