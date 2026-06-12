"""SaaSGate control-plane API (portal + license + signup)."""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, select
from app.core.db import SessionLocal
from app.models.saassgate import SaasGateApp, SaasGatePlan, SaasGatePlanModule, SaasGateProvision
from app.saassgate.license import get_entitlements_by_slug
from app.saassgate.manifest import load_manifest_file, manifest_module_tree, normalize_manifest
from app.saassgate.provision import provision_customer
from app.saassgate.seed import ensure_saassgate_bootstrap, upsert_app_from_manifest
from app.saassgate.operator_auth import (
    operator_token_configured,
    require_operator,
    verify_operator_token,
)
from app.saassgate.stripe_billing import (
    create_checkout_session_row,
    fulfill_checkout,
    handle_stripe_webhook,
    host_base_url,
    stripe_configured,
)
from app.services.brevo_config import brevo_config_status

router = APIRouter(prefix="/api/saassgate", tags=["saassgate"])
logger = logging.getLogger("wizinvest.saassgate.api")


class RegisterAppRequest(BaseModel):
    app_code: str | None = None
    git_repo_url: str | None = None
    manifest: dict[str, Any] | None = None
    load_builtin: str | None = Field(
        default=None,
        description="Load manifest from saassgate/apps/{code}.manifest.json",
    )


class PlanUpsertRequest(BaseModel):
    plan_code: str = Field(min_length=1, max_length=50)
    display_name: str = Field(min_length=1, max_length=120)
    price_inr: float = Field(ge=0)
    billing_cycle: str = "monthly"
    max_seats: int = Field(default=5, ge=1, le=500)
    module_ids: list[str] = Field(default_factory=list)
    is_public: bool = True
    sort_order: int = 0


class SignupRequest(BaseModel):
    app_code: str = "wizinvest"
    plan_code: str
    company_name: str = Field(min_length=2, max_length=255)
    admin_email: EmailStr
    admin_username: str = Field(min_length=2, max_length=100)


class OperatorSessionRequest(BaseModel):
    token: str = Field(min_length=8, max_length=512)


def _plan_payload(plan: SaasGatePlan, module_ids: list[str]) -> dict[str, Any]:
    return {
        "plan_code": plan.plan_code,
        "display_name": plan.display_name,
        "price_inr": float(plan.price_inr or 0),
        "billing_cycle": plan.billing_cycle,
        "max_seats": int(plan.max_seats or 5),
        "is_public": bool(plan.is_public),
        "sort_order": int(plan.sort_order or 0),
        "module_ids": module_ids,
    }


@router.get("/operator/config")
async def operator_config() -> dict[str, Any]:
    """Tell the portal UI whether operator login is required (no secret exposed)."""
    configured = operator_token_configured()
    return {
        "success": True,
        "configured": configured,
        "auth_required": configured,
        "header": "X-SaaSGate-Operator-Token",
    }


@router.post("/operator/session")
async def operator_session(body: OperatorSessionRequest) -> dict[str, Any]:
    """Validate operator token before the portal stores it in sessionStorage."""
    if not operator_token_configured():
        raise HTTPException(
            status_code=503,
            detail="SaaSGate operator access is not configured. Set SAASGATE_OPERATOR_TOKEN in the backend environment.",
        )
    if not verify_operator_token(body.token):
        raise HTTPException(status_code=401, detail="Invalid operator token.")
    return {"success": True, "message": "Operator session accepted."}


@router.post("/bootstrap")
async def bootstrap_saassgate(_: None = Depends(require_operator)) -> dict[str, Any]:
    """Idempotent seed: all built-in host apps (wizinvest, wizvault, …) and default plans."""
    with SessionLocal() as db:
        try:
            result = ensure_saassgate_bootstrap(db)
        except Exception as exc:
            logger.exception("saassgate bootstrap failed")
            raise HTTPException(status_code=400, detail="Bootstrap failed.") from exc
    return {"success": True, **result}


@router.get("/apps")
async def list_apps(_: None = Depends(require_operator)) -> dict[str, Any]:
    with SessionLocal() as db:
        apps = db.execute(select(SaasGateApp).order_by(SaasGateApp.app_code)).scalars().all()
        items = []
        for app in apps:
            manifest = app.modules_json or {}
            items.append(
                {
                    "app_code": app.app_code,
                    "display_name": app.display_name,
                    "git_repo_url": app.git_repo_url,
                    "status": app.status,
                    "module_count": len(manifest.get("modules") or []),
                }
            )
    return {"success": True, "items": items}


@router.post("/apps/register")
async def register_app(
    body: RegisterAppRequest,
    _: None = Depends(require_operator),
) -> dict[str, Any]:
    with SessionLocal() as db:
        try:
            if body.load_builtin:
                manifest = load_manifest_file(body.load_builtin)
                app = upsert_app_from_manifest(
                    db, manifest=manifest, git_repo_url=body.git_repo_url
                )
            elif body.manifest:
                app = upsert_app_from_manifest(
                    db, manifest=body.manifest, git_repo_url=body.git_repo_url
                )
            else:
                raise ValueError("Provide load_builtin or manifest JSON.")
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="Builtin manifest not found.")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            logger.exception("register_app failed")
            raise HTTPException(status_code=400, detail="Could not register app.") from exc

        manifest = app.modules_json or {}
        return {
            "success": True,
            "app_code": app.app_code,
            "display_name": app.display_name,
            "module_tree": manifest_module_tree(manifest),
        }


@router.get("/apps/{app_code}/module-tree")
async def get_module_tree(
    app_code: str,
    _: None = Depends(require_operator),
) -> dict[str, Any]:
    code = str(app_code or "").strip().lower()
    with SessionLocal() as db:
        app = (
            db.execute(select(SaasGateApp).where(SaasGateApp.app_code == code))
            .scalars()
            .first()
        )
        if not app or not app.modules_json:
            raise HTTPException(status_code=404, detail="App or manifest not found.")
        return {
            "success": True,
            "app_code": app.app_code,
            "git_repo_url": app.git_repo_url,
            "module_tree": manifest_module_tree(app.modules_json),
        }


@router.get("/apps/{app_code}/plans")
async def list_plans(
    request: Request,
    app_code: str,
    public_only: bool = True,
) -> dict[str, Any]:
    code = str(app_code or "").strip().lower()
    if not public_only:
        from app.saassgate.operator_auth import enforce_operator_access

        enforce_operator_access(request)
    with SessionLocal() as db:
        app = (
            db.execute(select(SaasGateApp).where(SaasGateApp.app_code == code))
            .scalars()
            .first()
        )
        if not app:
            raise HTTPException(status_code=404, detail="App not found.")
        q = select(SaasGatePlan).where(SaasGatePlan.app_id == app.id).order_by(SaasGatePlan.sort_order)
        if public_only:
            q = q.where(SaasGatePlan.is_public.is_(True))
        plans = db.execute(q).scalars().all()
        items = []
        for plan in plans:
            mods = (
                db.execute(
                    select(SaasGatePlanModule.module_id).where(
                        SaasGatePlanModule.plan_id == plan.id
                    )
                )
                .scalars()
                .all()
            )
            items.append(_plan_payload(plan, sorted(str(m) for m in mods)))
    return {"success": True, "app_code": code, "items": items}


@router.put("/apps/{app_code}/plans/{plan_code}")
async def upsert_plan(
    app_code: str,
    plan_code: str,
    body: PlanUpsertRequest,
    _: None = Depends(require_operator),
) -> dict[str, Any]:
    code = str(app_code or "").strip().lower()
    pcode = str(plan_code or "").strip().lower()
    with SessionLocal() as db:
        app = (
            db.execute(select(SaasGateApp).where(SaasGateApp.app_code == code))
            .scalars()
            .first()
        )
        if not app:
            raise HTTPException(status_code=404, detail="App not found.")
        manifest_ids = {
            str(m.get("id"))
            for m in (app.modules_json or {}).get("modules") or []
            if isinstance(m, dict)
        }
        for mid in body.module_ids:
            if mid not in manifest_ids:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown module_id {mid} for app {code}.",
                )

        plan = (
            db.execute(
                select(SaasGatePlan).where(
                    SaasGatePlan.app_id == app.id,
                    SaasGatePlan.plan_code == pcode,
                )
            )
            .scalars()
            .first()
        )
        if not plan:
            plan = SaasGatePlan(
                app_id=app.id,
                plan_code=pcode,
                display_name=body.display_name,
                price_inr=Decimal(str(body.price_inr)),
                billing_cycle=body.billing_cycle,
                max_seats=body.max_seats,
                is_public=body.is_public,
                sort_order=body.sort_order,
            )
            db.add(plan)
            db.flush()
        else:
            plan.display_name = body.display_name
            plan.price_inr = Decimal(str(body.price_inr))
            plan.billing_cycle = body.billing_cycle
            plan.max_seats = body.max_seats
            plan.is_public = body.is_public
            plan.sort_order = body.sort_order

        db.execute(delete(SaasGatePlanModule).where(SaasGatePlanModule.plan_id == plan.id))
        for mid in body.module_ids:
            db.add(SaasGatePlanModule(plan_id=plan.id, module_id=mid))
        db.commit()
        db.refresh(plan)
        return {
            "success": True,
            "plan": _plan_payload(plan, list(body.module_ids)),
        }


@router.get("/billing/status")
async def billing_status() -> dict[str, Any]:
    return {
        "success": True,
        "stripe_configured": stripe_configured(),
        "flow": "stripe_checkout" if stripe_configured() else "direct_signup",
    }


@router.get("/email/status")
async def email_status() -> dict[str, Any]:
    """Safe Brevo/SMTP readiness for welcome emails (no secret values)."""
    status = brevo_config_status()
    live = bool(status.get("api_key_configured") or status.get("smtp_configured"))
    return {
        "success": True,
        "configured": live and status.get("mail_from_configured"),
        "channel": (
            "brevo_api"
            if status.get("api_key_configured")
            else ("brevo_smtp" if status.get("smtp_configured") else "log")
        ),
        "host_base_url": host_base_url(),
        **status,
    }


@router.post("/checkout/session")
async def create_checkout_session(body: SignupRequest) -> dict[str, Any]:
    """Start BUY NOW: Stripe Checkout when configured, else direct-signup hint."""
    code = str(body.app_code or "").strip().lower()
    pcode = str(body.plan_code or "").strip().lower()
    with SessionLocal() as db:
        app, plan = _resolve_app_plan(db, code, pcode)
        try:
            result = create_checkout_session_row(
                db,
                app=app,
                plan=plan,
                company_name=body.company_name,
                admin_email=body.admin_email,
                admin_username=body.admin_username,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            logger.exception("checkout session failed")
            raise HTTPException(status_code=400, detail="Could not start checkout.") from exc
        return {"success": True, **result}


@router.post("/checkout/complete")
async def complete_checkout(
    session_id: str | None = Query(default=None, description="Stripe cs_ session id"),
    local_id: str | None = Query(default=None, description="SaaSGate checkout UUID"),
) -> dict[str, Any]:
    """Success redirect handler — idempotent provision after payment."""
    with SessionLocal() as db:
        try:
            lid = UUID(local_id) if local_id else None
            result = fulfill_checkout(
                db,
                local_id=lid,
                stripe_session_id=session_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            logger.exception("checkout complete failed")
            raise HTTPException(status_code=400, detail="Could not complete checkout.") from exc
        mods = _plan_module_ids(db, result.get("provision_id"))
        return {
            "success": True,
            "message": "Workspace provisioned.",
            "modules": mods,
            **result,
        }


@router.post("/checkout/dev-complete")
async def dev_complete_checkout(body: SignupRequest) -> dict[str, Any]:
    """E2E without Stripe: same as signup (only when Stripe is not configured)."""
    if stripe_configured():
        raise HTTPException(
            status_code=403,
            detail="Dev checkout bypass is disabled when Stripe is configured.",
        )
    return await public_signup(body)


@router.post("/stripe/webhook")
async def stripe_webhook(request: Request) -> dict[str, Any]:
    payload = await request.body()
    sig = request.headers.get("stripe-signature")
    try:
        return handle_stripe_webhook(payload, sig)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("stripe webhook failed")
        raise HTTPException(status_code=400, detail="Webhook processing failed.") from exc


def _resolve_app_plan(db, code: str, pcode: str):
    app = (
        db.execute(select(SaasGateApp).where(SaasGateApp.app_code == code))
        .scalars()
        .first()
    )
    if not app:
        raise HTTPException(status_code=404, detail="App not found.")
    plan = (
        db.execute(
            select(SaasGatePlan).where(
                SaasGatePlan.app_id == app.id,
                SaasGatePlan.plan_code == pcode,
                SaasGatePlan.is_public.is_(True),
            )
        )
        .scalars()
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found.")
    return app, plan


def _plan_module_ids(db, provision_id: str | None) -> list[str]:
    if not provision_id:
        return []
    prov = db.get(SaasGateProvision, UUID(str(provision_id)))
    if not prov:
        return []
    mods = (
        db.execute(
            select(SaasGatePlanModule.module_id).where(SaasGatePlanModule.plan_id == prov.plan_id)
        )
        .scalars()
        .all()
    )
    return sorted(str(m) for m in mods)


def _find_active_provision_by_email(
    db,
    *,
    app_id: UUID,
    admin_email: str,
) -> SaasGateProvision | None:
    email_n = str(admin_email or "").strip().lower()
    if not email_n:
        return None
    return (
        db.execute(
            select(SaasGateProvision)
            .where(
                SaasGateProvision.app_id == app_id,
                SaasGateProvision.admin_email == email_n,
                SaasGateProvision.status == "active",
            )
            .order_by(SaasGateProvision.created_at.desc())
            .limit(1)
        )
        .scalars()
        .first()
    )


def _signup_response_from_provision(
    db,
    *,
    app: SaasGateApp,
    plan: SaasGatePlan,
    provision: SaasGateProvision,
    idempotent: bool = False,
) -> dict[str, Any]:
    mods = (
        db.execute(
            select(SaasGatePlanModule.module_id).where(
                SaasGatePlanModule.plan_id == provision.plan_id
            )
        )
        .scalars()
        .all()
    )
    welcome = (provision.metadata_json or {}).get("welcome_email") or {}
    msg = (
        "Existing workspace returned — this email is already provisioned for this product."
        if idempotent
        else (
            "Tenant provisioned. Welcome email "
            + (
                "sent via Brevo."
                if welcome.get("sent")
                else "logged (add config/secrets/brevo.local.txt — see docs/email-integration.md)."
            )
        )
    )
    return {
        "success": True,
        "message": msg,
        "app_code": str(app.app_code or "").strip().lower(),
        "plan_code": str(plan.plan_code or "").strip().lower(),
        "modules": sorted(str(m) for m in mods),
        "provision_id": str(provision.id),
        "slug": provision.slug,
        "tenant_id": str(provision.tenant_id) if provision.tenant_id else None,
        "license_key": provision.license_key,
        "login_url": provision.login_url,
        "status": provision.status,
        "provision_profile": provision.provision_profile,
        "idempotent": idempotent,
    }


def _provision_signup_response(db, *, body: SignupRequest) -> dict[str, Any]:
    code = str(body.app_code or "").strip().lower()
    pcode = str(body.plan_code or "").strip().lower()
    app, plan = _resolve_app_plan(db, code, pcode)

    existing = _find_active_provision_by_email(db, app_id=app.id, admin_email=str(body.admin_email))
    if existing:
        existing_plan = db.get(SaasGatePlan, existing.plan_id)
        return _signup_response_from_provision(
            db,
            app=app,
            plan=existing_plan or plan,
            provision=existing,
            idempotent=True,
        )

    try:
        result = provision_customer(
            db,
            app_id=app.id,
            app_code=app.app_code,
            plan=plan,
            company_name=body.company_name,
            admin_email=str(body.admin_email),
            admin_username=body.admin_username,
            host_base_url=host_base_url(),
        )
    except Exception as exc:
        logger.exception("signup provision failed")
        raise HTTPException(status_code=400, detail="Provisioning failed.") from exc

    mods = (
        db.execute(
            select(SaasGatePlanModule.module_id).where(SaasGatePlanModule.plan_id == plan.id)
        )
        .scalars()
        .all()
    )
    email = result.get("welcome_email") or {}
    return {
        "success": True,
        "message": (
            "Tenant provisioned. Welcome email "
            + (
                "sent via Brevo."
                if email.get("sent")
                else "logged (add config/secrets/brevo.local.txt — see docs/email-integration.md)."
            )
        ),
        "app_code": code,
        "plan_code": pcode,
        "modules": sorted(str(m) for m in mods),
        "idempotent": False,
        **result,
    }


@router.post("/operator/provision")
async def operator_provision(
    body: SignupRequest,
    _: None = Depends(require_operator),
) -> dict[str, Any]:
    """Operator portal: create tenant (requires operator token)."""
    with SessionLocal() as db:
        return _provision_signup_response(db, body=body)


@router.post("/signup")
async def public_signup(body: SignupRequest) -> dict[str, Any]:
    """Public BUY NOW flow: create license + tenant (subscribe page)."""
    with SessionLocal() as db:
        return _provision_signup_response(db, body=body)


@router.get("/apps/public-catalog")
async def public_app_catalog() -> dict[str, Any]:
    """Host apps available on the public subscribe page (have ≥1 public plan)."""
    with SessionLocal() as db:
        apps = db.execute(select(SaasGateApp).order_by(SaasGateApp.app_code)).scalars().all()
        items = []
        for app in apps:
            plan_count = (
                db.execute(
                    select(SaasGatePlan.id).where(
                        SaasGatePlan.app_id == app.id,
                        SaasGatePlan.is_public.is_(True),
                    )
                )
                .scalars()
                .first()
            )
            if not plan_count:
                continue
            manifest = app.modules_json or {}
            items.append(
                {
                    "app_code": app.app_code,
                    "display_name": app.display_name,
                    "module_count": len(manifest.get("modules") or []),
                    "subscribe_path": f"/subscribe?app={app.app_code}",
                }
            )
    return {"success": True, "items": items}


@router.get("/entitlements")
async def entitlements(
    slug: str = Query(..., min_length=2),
    app_code: str | None = Query(default=None, description="Optional: verify slug belongs to this app"),
) -> dict[str, Any]:
    """Host apps call this to resolve module entitlements for a customer slug."""
    with SessionLocal() as db:
        try:
            data = get_entitlements_by_slug(db, slug=slug)
            if app_code:
                expected = str(app_code).strip().lower()
                if data.get("app_code") != expected:
                    raise ValueError("Slug does not belong to this host app.")
            return data
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/provisions")
async def list_provisions(
    limit: int = 50,
    _: None = Depends(require_operator),
) -> dict[str, Any]:
    lim = max(1, min(int(limit), 200))
    with SessionLocal() as db:
        rows = (
            db.execute(
                select(SaasGateProvision, SaasGatePlan, SaasGateApp)
                .join(SaasGatePlan, SaasGatePlan.id == SaasGateProvision.plan_id)
                .join(SaasGateApp, SaasGateApp.id == SaasGateProvision.app_id)
                .order_by(SaasGateProvision.created_at.desc())
                .limit(lim)
            )
            .all()
        )
        items = []
        for prov, plan, app in rows:
            items.append(
                {
                    "slug": prov.slug,
                    "company_name": prov.company_name,
                    "app_code": app.app_code,
                    "plan_code": plan.plan_code,
                    "status": prov.status,
                    "admin_email": prov.admin_email,
                    "login_url": prov.login_url,
                    "created_at": prov.created_at.isoformat() if prov.created_at else None,
                }
            )
    return {"success": True, "items": items}
