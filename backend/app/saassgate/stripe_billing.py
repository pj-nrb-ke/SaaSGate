"""Stripe Checkout + webhook fulfillment for SaaSGate Phase 7."""

from __future__ import annotations

import json
import logging
import os
from typing import Any
from uuid import UUID

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.saassgate import SaasGateApp, SaasGatePlan, SaasGateProvision
from app.models.saassgate_checkout import SaasGateCheckoutSession
from app.saassgate.provision import fulfill_checkout_record, provision_customer

logger = logging.getLogger("wizinvest.saassgate.stripe")

_STRIPE_API = "https://api.stripe.com/v1"


def stripe_configured() -> bool:
    return bool((os.getenv("STRIPE_SECRET_KEY") or "").strip())


def host_base_url() -> str:
    return (
        (os.getenv("SAASGATE_HOST_BASE_URL") or os.getenv("VITE_APP_ORIGIN") or "")
        .strip()
        .rstrip("/")
        or "http://127.0.0.1:8080"
    )


def api_base_url() -> str:
    return (
        (os.getenv("SAASGATE_API_BASE_URL") or os.getenv("VITE_API_BASE_URL") or "")
        .strip()
        .rstrip("/")
        or "http://127.0.0.1:8014"
    )


def _stripe_request(method: str, path: str, *, data: dict[str, str] | None = None) -> dict[str, Any]:
    key = (os.getenv("STRIPE_SECRET_KEY") or "").strip()
    if not key:
        raise ValueError("Stripe is not configured.")
    url = f"{_STRIPE_API}{path}"
    resp = requests.request(
        method,
        url,
        data=data,
        auth=(key, ""),
        timeout=45,
        headers={"Stripe-Version": "2024-06-20"},
    )
    try:
        payload = resp.json()
    except Exception:
        payload = {}
    if resp.status_code >= 400:
        err = payload.get("error", {}) if isinstance(payload, dict) else {}
        message = err.get("message") if isinstance(err, dict) else "Stripe request failed."
        raise ValueError(str(message or "Stripe request failed."))
    return payload if isinstance(payload, dict) else {}


def create_checkout_session_row(
    db: Session,
    *,
    app: SaasGateApp,
    plan: SaasGatePlan,
    company_name: str,
    admin_email: str,
    admin_username: str,
) -> dict[str, Any]:
    row = SaasGateCheckoutSession(
        app_id=app.id,
        plan_id=plan.id,
        company_name=company_name.strip()[:255],
        admin_email=admin_email.strip().lower()[:255],
        admin_username=admin_username.strip()[:100],
        status="pending",
        metadata_json={"app_code": app.app_code, "plan_code": plan.plan_code},
    )
    db.add(row)
    db.flush()

    if not stripe_configured():
        db.commit()
        return {
            "mode": "direct",
            "checkout_session_id": str(row.id),
            "stripe_session_id": None,
            "checkout_url": None,
            "message": "Stripe not configured — provision directly after form submit.",
        }

    success_url = (
        f"{host_base_url()}/subscribe/success"
        f"?session_id={{CHECKOUT_SESSION_ID}}&local_id={row.id}"
    )
    cancel_url = f"{host_base_url()}/subscribe?app={app.app_code}&cancelled=1"

    amount_paise = max(0, int(float(plan.price_inr or 0) * 100))
    if amount_paise < 100:
        amount_paise = 100

    stripe_data = {
        "mode": "subscription",
        "success_url": success_url,
        "cancel_url": cancel_url,
        "customer_email": row.admin_email,
        "client_reference_id": str(row.id),
        "metadata[saassgate_checkout_id]": str(row.id),
        "metadata[app_code]": app.app_code,
        "metadata[plan_code]": plan.plan_code,
        "line_items[0][quantity]": "1",
        "line_items[0][price_data][currency]": "inr",
        "line_items[0][price_data][unit_amount]": str(amount_paise),
        "line_items[0][price_data][recurring][interval]": "month",
        "line_items[0][price_data][product_data][name]": (
            f"{app.display_name} — {plan.display_name}"
        ),
    }

    session = _stripe_request("POST", "/checkout/sessions", data=stripe_data)
    stripe_id = str(session.get("id") or "")
    checkout_url = str(session.get("url") or "")
    row.stripe_checkout_session_id = stripe_id
    db.commit()

    return {
        "mode": "stripe",
        "checkout_session_id": str(row.id),
        "stripe_session_id": stripe_id,
        "checkout_url": checkout_url,
    }


def _load_checkout(db: Session, *, local_id: UUID | None, stripe_session_id: str | None):
    row = None
    if local_id:
        row = db.get(SaasGateCheckoutSession, local_id)
    if row is None and stripe_session_id:
        row = (
            db.execute(
                select(SaasGateCheckoutSession).where(
                    SaasGateCheckoutSession.stripe_checkout_session_id == stripe_session_id
                )
            )
            .scalars()
            .first()
        )
    return row


def fulfill_checkout(
    db: Session,
    *,
    local_id: UUID | None = None,
    stripe_session_id: str | None = None,
    payment_status: str | None = None,
) -> dict[str, Any]:
    """Idempotent: create provision + tenant when checkout is paid."""
    row = _load_checkout(db, local_id=local_id, stripe_session_id=stripe_session_id)
    if not row:
        raise ValueError("Checkout session not found.")
    if row.status == "completed" and row.provision_id:
        prov = db.get(SaasGateProvision, row.provision_id)
        if prov:
            return {
                "success": True,
                "already_completed": True,
                "slug": prov.slug,
                "login_url": prov.login_url,
                "tenant_id": str(prov.tenant_id) if prov.tenant_id else None,
                "provision_id": str(prov.id),
                "welcome_email": (prov.metadata_json or {}).get("welcome_email"),
            }

    if stripe_session_id and stripe_configured():
        remote = _stripe_request("GET", f"/checkout/sessions/{stripe_session_id}")
        pay = str(remote.get("payment_status") or payment_status or "")
        if pay not in ("paid", "no_payment_required"):
            raise ValueError("Payment not completed yet.")

    app = db.get(SaasGateApp, row.app_id)
    plan = db.get(SaasGatePlan, row.plan_id)
    if not app or not plan:
        raise ValueError("App or plan missing for checkout.")

    result = provision_customer(
        db,
        app_id=app.id,
        app_code=app.app_code,
        plan=plan,
        company_name=row.company_name,
        admin_email=row.admin_email,
        admin_username=row.admin_username,
        host_base_url=host_base_url(),
        stripe_checkout_session_id=row.stripe_checkout_session_id,
    )
    prov = (
        db.execute(
            select(SaasGateProvision).where(SaasGateProvision.slug == result["slug"])
        )
        .scalars()
        .first()
    )
    if prov:
        fulfill_checkout_record(db, checkout=row, provision=prov)
    return result


def handle_stripe_webhook(payload: bytes, signature: str | None) -> dict[str, Any]:
    """Verify Stripe signature when secret configured; fulfill checkout.session.completed."""
    secret = (os.getenv("STRIPE_WEBHOOK_SECRET") or "").strip()
    event: dict[str, Any]
    if secret and signature:
        try:
            import stripe  # type: ignore

            event = stripe.Webhook.construct_event(payload, signature, secret)
        except ImportError:
            logger.warning("stripe package missing; webhook signature not verified")
            event = json.loads(payload.decode("utf-8"))
        except Exception as exc:
            raise ValueError("Invalid Stripe webhook signature.") from exc
    else:
        event = json.loads(payload.decode("utf-8"))

    etype = str(event.get("type") or "")
    if etype != "checkout.session.completed":
        return {"handled": False, "type": etype}

    obj = event.get("data", {}).get("object", {})
    stripe_sid = str(obj.get("id") or "")
    local_id_raw = str(obj.get("client_reference_id") or obj.get("metadata", {}).get("saassgate_checkout_id") or "")
    from app.core.db import SessionLocal

    with SessionLocal() as db:
        lid = UUID(local_id_raw) if local_id_raw else None
        result = fulfill_checkout(db, local_id=lid, stripe_session_id=stripe_sid, payment_status="paid")
    return {"handled": True, "type": etype, "result": result}
