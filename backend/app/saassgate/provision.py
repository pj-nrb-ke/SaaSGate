"""Provision tenant + license for SaaSGate signups."""

from __future__ import annotations

import re
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.saas_foundation import Tenant, TenantSubscription, TenantUser
from app.models.saassgate import SaasGateLicenseEvent, SaasGatePlan, SaasGateProvision
from app.models.saassgate_checkout import SaasGateCheckoutSession
from app.saassgate.builtin_apps import host_login_url
from app.saassgate.email_notify import send_welcome_email
from app.saassgate.tenant_replicate import ensure_dedicated_schema, replicate_tenant_defaults

_SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")


def slugify_company(name: str, *, suffix: str | None = None) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", str(name or "").strip().lower()).strip("-")
    if not base:
        base = "tenant"
    base = base[:40].strip("-") or "tenant"
    if suffix:
        base = f"{base}-{suffix}"[:63]
    return base


def _unique_slug(db: Session, company_name: str) -> str:
    base = slugify_company(company_name)
    for attempt in range(12):
        candidate = base if attempt == 0 else slugify_company(company_name, suffix=secrets.token_hex(2))
        exists = (
            db.execute(select(SaasGateProvision.id).where(SaasGateProvision.slug == candidate))
            .scalars()
            .first()
        )
        if not exists and _SLUG_RE.match(candidate):
            return candidate
    return slugify_company(company_name, suffix=secrets.token_hex(4))


def _license_key() -> str:
    return f"sg_{secrets.token_urlsafe(24)}"


def _provision_profile_for_plan(plan: SaasGatePlan) -> str:
    code = str(plan.plan_code or "").strip().lower()
    if code == "corporate":
        return "dedicated_schema"
    return "shared_row"


def provision_customer(
    db: Session,
    *,
    app_id: uuid.UUID,
    app_code: str,
    plan: SaasGatePlan,
    company_name: str,
    admin_email: str,
    admin_username: str,
    host_base_url: str = "http://127.0.0.1:8080",
    stripe_checkout_session_id: str | None = None,
) -> dict[str, Any]:
    slug = _unique_slug(db, company_name)
    license_key = _license_key()
    tenant_code = slug.replace("-", "_")[:50]
    profile = _provision_profile_for_plan(plan)

    tenant = Tenant(
        tenant_code=tenant_code,
        company_name=company_name.strip()[:255],
        status="active",
    )
    db.add(tenant)
    db.flush()

    db.add(
        TenantSubscription(
            tenant_id=tenant.id,
            plan_code=plan.plan_code,
            billing_status="active",
            billing_cycle=str(plan.billing_cycle or "monthly"),
            subscription_starts_at=datetime.now(timezone.utc),
        )
    )
    db.add(
        TenantUser(
            tenant_id=tenant.id,
            user_id=None,
            role_code="tenant_owner",
            status="active",
        )
    )

    replicate_summary = replicate_tenant_defaults(db, tenant_id=tenant.id)
    schema_name = None
    if profile == "dedicated_schema":
        schema_name = ensure_dedicated_schema(slug)

    login_url = host_login_url(
        app_code=app_code,
        slug=slug,
        host_base_url=host_base_url,
    )
    meta: dict[str, Any] = {
        "admin_bootstrap": "pending_first_login",
        "data_replicated": replicate_summary,
        "stripe_checkout_session_id": stripe_checkout_session_id,
    }
    if schema_name:
        meta["dedicated_schema"] = schema_name

    provision = SaasGateProvision(
        app_id=app_id,
        plan_id=plan.id,
        tenant_id=tenant.id,
        slug=slug,
        company_name=company_name.strip()[:255],
        admin_email=admin_email.strip().lower()[:255],
        admin_username=admin_username.strip()[:100],
        provision_profile=profile,
        status="active",
        license_key=license_key,
        login_url=login_url,
        metadata_json=meta,
    )
    db.add(provision)
    db.flush()

    email_result = send_welcome_email(
        to_email=admin_email,
        company_name=company_name.strip()[:255],
        plan_name=str(plan.display_name or plan.plan_code),
        login_url=login_url,
        admin_username=admin_username.strip()[:100],
    )
    provision.metadata_json = {**meta, "welcome_email": email_result}

    db.add(
        SaasGateLicenseEvent(
            provision_id=provision.id,
            event_type="license_created",
            detail=f"plan={plan.plan_code}",
        )
    )
    db.add(
        SaasGateLicenseEvent(
            provision_id=provision.id,
            event_type="tenant_provisioned",
            detail=f"tenant_code={tenant_code};profile={profile}",
        )
    )
    if stripe_checkout_session_id:
        db.add(
            SaasGateLicenseEvent(
                provision_id=provision.id,
                event_type="stripe_checkout_completed",
                detail="payment_confirmed",
            )
        )
    db.commit()

    return {
        "provision_id": str(provision.id),
        "slug": slug,
        "tenant_id": str(tenant.id),
        "license_key": license_key,
        "login_url": login_url,
        "status": provision.status,
        "provision_profile": profile,
        "welcome_email": email_result,
        "data_replicated": replicate_summary,
        "dedicated_schema": schema_name,
    }


def fulfill_checkout_record(
    db: Session,
    *,
    checkout: SaasGateCheckoutSession,
    provision: SaasGateProvision,
) -> None:
    checkout.status = "completed"
    checkout.provision_id = provision.id
    checkout.updated_at = datetime.now(timezone.utc)
    db.commit()
