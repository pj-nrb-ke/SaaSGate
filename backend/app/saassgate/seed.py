"""Idempotent SaaSGate bootstrap (all built-in host apps + default plans)."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.saassgate import SaasGateApp, SaasGatePlan, SaasGatePlanModule
from app.saassgate.builtin_apps import BUILTIN_APP_SPECS, list_builtin_app_codes
from app.saassgate.manifest import load_manifest_file

logger = logging.getLogger("wizinvest.saassgate.seed")


def _seed_plans_for_app(
    db: Session,
    *,
    app: SaasGateApp,
    manifest: dict[str, object],
    plan_specs: tuple[tuple[str, str, object, tuple[str, ...]], ...],
) -> dict[str, int]:
    module_ids = {str(m["id"]) for m in manifest.get("modules") or [] if isinstance(m, dict)}
    plans_created = 0
    modules_linked = 0

    for sort_i, (code, label, price, mods) in enumerate(plan_specs):
        plan = (
            db.execute(
                select(SaasGatePlan).where(
                    SaasGatePlan.app_id == app.id,
                    SaasGatePlan.plan_code == code,
                )
            )
            .scalars()
            .first()
        )
        if not plan:
            plan = SaasGatePlan(
                app_id=app.id,
                plan_code=code,
                display_name=label,
                price_inr=price,
                billing_cycle="monthly",
                max_seats=10 if code in ("corporate", "enterprise") else 5,
                is_public=True,
                sort_order=sort_i,
            )
            db.add(plan)
            db.flush()
            plans_created += 1
        else:
            plan.display_name = label
            plan.price_inr = price
            plan.sort_order = sort_i
            plan.is_public = True

        existing = {
            str(r)
            for r in db.execute(
                select(SaasGatePlanModule.module_id).where(SaasGatePlanModule.plan_id == plan.id)
            )
            .scalars()
            .all()
        }
        for mid in mods:
            if mid not in module_ids or mid in existing:
                continue
            db.add(SaasGatePlanModule(plan_id=plan.id, module_id=mid))
            modules_linked += 1

    return {"plans_created": plans_created, "modules_linked": modules_linked}


def seed_builtin_app(db: Session, app_code: str) -> dict[str, object]:
    code = str(app_code or "").strip().lower()
    spec = BUILTIN_APP_SPECS.get(code)
    if not spec:
        raise ValueError(f"Unknown builtin app: {code}")

    manifest = load_manifest_file(code)
    app = (
        db.execute(select(SaasGateApp).where(SaasGateApp.app_code == code))
        .scalars()
        .first()
    )
    if not app:
        app = SaasGateApp(
            app_code=code,
            display_name=manifest["app_name"],
            git_repo_url=spec.get("git_repo_url"),
            manifest_path=f"saassgate/apps/{code}.manifest.json",
            modules_json=manifest,
        )
        db.add(app)
        db.flush()
        logger.info("saassgate_seed: created app %s", code)
    else:
        app.display_name = manifest["app_name"]
        app.modules_json = manifest
        app.status = "active"
        if spec.get("git_repo_url"):
            app.git_repo_url = spec["git_repo_url"]

    plan_stats = _seed_plans_for_app(
        db,
        app=app,
        manifest=manifest,
        plan_specs=spec["plans"],
    )
    return {
        "app_code": app.app_code,
        "module_count": len(manifest.get("modules") or []),
        "plans_seeded": len(spec["plans"]),
        **plan_stats,
    }


def ensure_saassgate_bootstrap(db: Session) -> dict[str, object]:
    """Register every built-in manifest and default public plans."""
    apps: list[dict[str, object]] = []
    for code in list_builtin_app_codes():
        apps.append(seed_builtin_app(db, code))
    db.commit()
    return {
        "apps": apps,
        "app_codes": [a["app_code"] for a in apps],
        "app_count": len(apps),
    }


def upsert_app_from_manifest(
    db: Session,
    *,
    manifest: dict[str, object],
    git_repo_url: str | None = None,
) -> SaasGateApp:
    """Register or update a custom app from inline manifest JSON (portal register API)."""
    from app.saassgate.manifest import normalize_manifest

    normalized = normalize_manifest(manifest)
    code = normalized["app_id"]
    app = (
        db.execute(select(SaasGateApp).where(SaasGateApp.app_code == code))
        .scalars()
        .first()
    )
    if not app:
        app = SaasGateApp(
            app_code=code,
            display_name=normalized["app_name"],
            git_repo_url=git_repo_url,
            manifest_path=f"saassgate/apps/{code}.manifest.json",
            modules_json=normalized,
        )
        db.add(app)
    else:
        app.display_name = normalized["app_name"]
        app.modules_json = normalized
        if git_repo_url:
            app.git_repo_url = git_repo_url
    db.commit()
    db.refresh(app)
    return app
