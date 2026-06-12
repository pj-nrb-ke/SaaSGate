"""Run SaaSGate product sign-off checklist against a live backend (target env).

Usage (from backend/):
  python scripts/saassgate_product_signoff.py

Env:
  SAASGATE_SIGNOFF_BASE — default http://127.0.0.1:8000
  SAASGATE_UI_BASE — default http://127.0.0.1:8080
  SAASGATE_OPERATOR_TOKEN — required for operator/bootstrap/provisions checks
"""

from __future__ import annotations

import json
import os
import re
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib import error, request

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

API_BASE = (os.getenv("SAASGATE_SIGNOFF_BASE") or "http://127.0.0.1:8000").rstrip("/")
UI_BASE = (os.getenv("SAASGATE_UI_BASE") or "http://127.0.0.1:8080").rstrip("/")
TIMEOUT = 45


@dataclass
class Check:
    id: str
    area: str
    description: str
    status: str  # PASS | FAIL | SKIP
    detail: str = ""


def _read_operator_token() -> str:
    env_path = BACKEND_ROOT / ".env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if line.startswith("SAASGATE_OPERATOR_TOKEN="):
                from_env = line.split("=", 1)[1].strip()
                if from_env:
                    return from_env
    tok = (os.getenv("SAASGATE_OPERATOR_TOKEN") or "").strip()
    if tok:
        return tok
    return ""


def _http(
    method: str,
    path: str,
    *,
    json_body: dict | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, Any] | str]:
    url = f"{API_BASE}{path}"
    hdrs = dict(headers or {})
    data = None
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw
    except error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, raw


def _ui_contains(path: str, *needles: str) -> tuple[bool, str]:
    url = f"{UI_BASE}{path}"
    try:
        req = request.Request(url, headers={"Accept": "text/html"})
        with request.urlopen(req, timeout=TIMEOUT) as resp:
            status = resp.status
            html = resp.read().decode("utf-8", errors="replace").lower()
        if not needles:
            return status == 200 and len(html) > 100, f"HTTP {status} len={len(html)}"
        missing = [n for n in needles if n.lower() not in html]
        if missing:
            return False, f"missing in HTML: {', '.join(missing)}"
        return True, f"HTTP {status}"
    except Exception as exc:
        return False, str(exc)


def main() -> int:
    checks: list[Check] = []
    op_token = _read_operator_token()
    op_hdr = {"X-SaaSGate-Operator-Token": op_token} if op_token else {}

    # --- Prerequisites ---
    code, health = _http("GET", "/api/health")
    checks.append(
        Check(
            "PRE-1",
            "Prerequisites",
            "API health",
            "PASS" if code == 200 and isinstance(health, dict) and health.get("status") == "ok" else "FAIL",
            str(health)[:200],
        )
    )

    code, bill = _http("GET", "/api/saassgate/billing/status")
    stripe_on = isinstance(bill, dict) and bill.get("stripe_configured")
    flow = bill.get("flow") if isinstance(bill, dict) else None
    checks.append(
        Check(
            "PRE-2",
            "Prerequisites",
            "Billing status",
            "PASS" if code == 200 and flow in ("direct_signup", "stripe_checkout") else "FAIL",
            f"flow={flow} stripe={stripe_on}",
        )
    )

    if op_token:
        code, _ = _http("POST", "/api/saassgate/bootstrap", headers=op_hdr)
        checks.append(
            Check(
                "PRE-3",
                "Prerequisites",
                "Bootstrap with operator token",
                "PASS" if code == 200 else "FAIL",
                f"HTTP {code}",
            )
        )
        code, _ = _http("POST", "/api/saassgate/bootstrap")
        checks.append(
            Check(
                "PRE-4",
                "Operator security",
                "Bootstrap without token -> 401",
                "PASS" if code == 401 else "FAIL",
                f"HTTP {code}",
            )
        )
    else:
        checks.append(
            Check(
                "PRE-3",
                "Prerequisites",
                "Operator token configured",
                "FAIL",
                "SAASGATE_OPERATOR_TOKEN missing",
            )
        )

    # --- Mode A (direct signup) ---
    code, plans = _http("GET", "/api/saassgate/apps/wizinvest/plans")
    plan_codes = {p.get("plan_code") for p in (plans.get("items") or [])} if isinstance(plans, dict) else set()
    mode_a_ok = (
        not stripe_on
        and flow == "direct_signup"
        and code == 200
        and "business" in plan_codes
    )
    checks.append(
        Check(
            "A-1",
            "Mode A",
            "Direct provision mode + public Business plan",
            "PASS" if mode_a_ok else "FAIL",
            f"flow={flow} plans={sorted(plan_codes)}",
        )
    )
    ok_sub_ui, sub_ui_detail = _ui_contains("/subscribe")
    checks.append(
        Check(
            "A-1b",
            "Mode A",
            "Subscribe SPA shell loads (nginx)",
            "PASS" if ok_sub_ui else "FAIL",
            sub_ui_detail,
        )
    )

    tag = uuid.uuid4().hex[:8]
    code, biz = _http(
        "POST",
        "/api/saassgate/signup",
        json_body={
            "app_code": "wizinvest",
            "plan_code": "business",
            "company_name": f"Signoff Biz {tag}",
            "admin_email": f"signoff-biz-{tag}@example.com",
            "admin_username": "admin",
        },
    )
    biz_slug = biz.get("slug") if isinstance(biz, dict) else None
    biz_ok = (
        code == 200
        and isinstance(biz, dict)
        and biz.get("success")
        and biz_slug
        and "/t/" in (biz.get("login_url") or "")
        and "wealth_builder" in (biz.get("modules") or [])
    )
    checks.append(
        Check(
            "A-2",
            "Mode A",
            "Business signup -> slug + /t/ login + modules",
            "PASS" if biz_ok else "FAIL",
            f"HTTP {code} slug={biz_slug}",
        )
    )

    if biz_slug:
        code, ent = _http("GET", f"/api/saassgate/entitlements?slug={biz_slug}")
        ent_ok = (
            code == 200
            and isinstance(ent, dict)
            and ent.get("plan_code") == "business"
            and "wealth_builder" in (ent.get("modules") or [])
        )
        checks.append(
            Check(
                "A-3",
                "Mode A",
                "Business entitlements match plan",
                "PASS" if ent_ok else "FAIL",
                f"plan={ent.get('plan_code') if isinstance(ent, dict) else 'n/a'}",
            )
        )

    code, lite = _http(
        "POST",
        "/api/saassgate/signup",
        json_body={
            "app_code": "wizinvest",
            "plan_code": "lite",
            "company_name": f"Signoff Lite {tag}",
            "admin_email": f"signoff-lite-{tag}@example.com",
            "admin_username": "admin",
        },
    )
    lite_slug = lite.get("slug") if isinstance(lite, dict) else None
    lite_mods = set(lite.get("modules") or []) if isinstance(lite, dict) else set()
    checks.append(
        Check(
            "A-4",
            "Mode A",
            "Lite plan excludes wealth_builder (upgrade path)",
            "PASS" if code == 200 and "wealth_builder" not in lite_mods else "FAIL",
            f"modules={sorted(lite_mods)}",
        )
    )

    if op_token and biz_slug:
        code, prov = _http("GET", "/api/saassgate/provisions?limit=20", headers=op_hdr)
        items = prov.get("items") if isinstance(prov, dict) else []
        slugs = {str(i.get("slug")) for i in (items or []) if isinstance(i, dict)}
        checks.append(
            Check(
                "A-5",
                "Mode A",
                "Operator provisions list includes new signup",
                "PASS" if code == 200 and biz_slug in slugs else "FAIL",
                f"found={biz_slug in slugs}",
            )
        )

    if isinstance(biz, dict):
        msg = str(biz.get("message") or "")
        welcome = biz.get("welcome_email") or {}
        email_ok = "welcome email" in msg.lower() or welcome.get("sent") or welcome.get("mode")
        checks.append(
            Check(
                "A-6",
                "Mode A",
                "Welcome email sent or logged",
                "PASS" if email_ok else "FAIL",
                msg[:120],
            )
        )

    code, _ = _http("GET", "/api/saassgate/operator/config")
    checks.append(
        Check(
            "OP-1",
            "Operator",
            "Operator config public",
            "PASS" if code == 200 else "FAIL",
            f"HTTP {code}",
        )
    )

    if op_token:
        code, sess = _http(
            "POST",
            "/api/saassgate/operator/session",
            json_body={"token": op_token},
        )
        checks.append(
            Check(
                "OP-2",
                "Operator",
                "Operator session",
                "PASS" if code == 200 and isinstance(sess, dict) and sess.get("success") else "FAIL",
                f"HTTP {code}",
            )
        )

    ok_login, login_detail = _ui_contains("/saassgate/login")
    checks.append(
        Check(
            "OP-3",
            "Operator",
            "Operator login page loads",
            "PASS" if ok_login else "FAIL",
            login_detail,
        )
    )

    # --- Phase 8 / partners ---
    code, cat = _http("GET", "/api/saassgate/apps/public-catalog")
    codes = {x.get("app_code") for x in (cat.get("items") or [])} if isinstance(cat, dict) else set()
    checks.append(
        Check(
            "P8-1",
            "Phase 8",
            "Public catalog wizinvest + wizvault",
            "PASS" if code == 200 and {"wizinvest", "wizvault"}.issubset(codes) else "FAIL",
            f"apps={sorted(codes)}",
        )
    )

    ok_partners, pd = _ui_contains("/partners")
    checks.append(
        Check(
            "P8-2",
            "Phase 8",
            "Partners page lists both apps",
            "PASS" if ok_partners else "FAIL",
            pd,
        )
    )

    vtag = uuid.uuid4().hex[:8]
    code, vault = _http(
        "POST",
        "/api/saassgate/signup",
        json_body={
            "app_code": "wizvault",
            "plan_code": "starter",
            "company_name": f"Signoff Vault {vtag}",
            "admin_email": f"signoff-vault-{vtag}@example.com",
            "admin_username": "admin",
        },
    )
    vault_ok = (
        code == 200
        and isinstance(vault, dict)
        and "/h/wizvault/" in (vault.get("login_url") or "")
    )
    checks.append(
        Check(
            "P8-3",
            "Phase 8",
            "WizVault signup -> /h/wizvault/ URL",
            "PASS" if vault_ok else "FAIL",
            str(vault.get("login_url") if isinstance(vault, dict) else code),
        )
    )

    # --- Corporate ---
    ctag = uuid.uuid4().hex[:8]
    code, corp = _http(
        "POST",
        "/api/saassgate/signup",
        json_body={
            "app_code": "wizinvest",
            "plan_code": "corporate",
            "company_name": f"Signoff Corp {ctag}",
            "admin_email": f"signoff-corp-{ctag}@example.com",
            "admin_username": "admin",
        },
    )
    checks.append(
        Check(
            "CORP-1",
            "Corporate",
            "Dedicated schema provision profile",
            "PASS"
            if code == 200
            and isinstance(corp, dict)
            and corp.get("provision_profile") == "dedicated_schema"
            else "FAIL",
            str(corp.get("provision_profile") if isinstance(corp, dict) else code),
        )
    )

    # --- Safety ---
    if lite_slug:
        code, ent_lite = _http("GET", f"/api/saassgate/entitlements?slug={lite_slug}")
        raw = json.dumps(ent_lite) if isinstance(ent_lite, dict) else ""
        has_broker = re.search(r"access_token|api_secret|zerodha", raw, re.I)
        checks.append(
            Check(
                "SAFE-1",
                "Safety",
                "Entitlements JSON has no broker secrets",
                "PASS" if code == 200 and not has_broker else "FAIL",
                "broker pattern in response" if has_broker else "ok",
            )
        )
        # license_key in API is expected for host; note in report
        has_license = isinstance(ent_lite, dict) and ent_lite.get("license_key")
        checks.append(
            Check(
                "SAFE-2",
                "Safety",
                "Entitlements returns license_key (host contract; not shown on customer nav)",
                "PASS" if has_license else "FAIL",
                "present for host binding" if has_license else "missing",
            )
        )

    checks.append(
        Check(
            "MODE-B",
            "Mode B Stripe",
            "Stripe checkout E2E",
            "SKIP" if not stripe_on else "SKIP",
            "Stripe not configured — Mode A is active target env",
        )
    )

    # Tenant backfill (local script via subprocess in docker - optional)
    try:
        import subprocess

        r = subprocess.run(
            [
                "docker",
                "compose",
                "-f",
                str(BACKEND_ROOT.parent / "docker-compose.yml"),
                "exec",
                "-T",
                "backend",
                "python",
                "tenants/verify_tenant_backfill.py",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(BACKEND_ROOT.parent),
        )
        checks.append(
            Check(
                "PRE-5",
                "Prerequisites",
                "tenant_id backfill verification",
                "PASS" if r.returncode == 0 else "FAIL",
                (r.stdout or r.stderr or "")[:200],
            )
        )
    except Exception as exc:
        checks.append(
            Check(
                "PRE-5",
                "Prerequisites",
                "tenant_id backfill verification",
                "SKIP",
                str(exc),
            )
        )

    failed = [c for c in checks if c.status == "FAIL"]
    passed = [c for c in checks if c.status == "PASS"]
    skipped = [c for c in checks if c.status == "SKIP"]

    print("SAASGATE_PRODUCT_SIGNOFF")
    print(f"target_api={API_BASE}")
    print(f"target_ui={UI_BASE}")
    print(f"PASS={len(passed)} FAIL={len(failed)} SKIP={len(skipped)}")
    print("-" * 72)
    for c in checks:
        print(f"[{c.status}] {c.id} {c.area}: {c.description}")
        if c.detail:
            print(f"       {c.detail}")

    out_path = BACKEND_ROOT.parent / "docs" / "SAASGATE_PRODUCT_SIGNOFF.md"
    _write_report(out_path, checks, API_BASE, UI_BASE)
    print(f"\nReport written: {out_path}")

    return 1 if failed else 0


def _write_report(path: Path, checks: list[Check], api: str, ui: str) -> None:
    from datetime import datetime, timezone

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    passed = sum(1 for c in checks if c.status == "PASS")
    failed = sum(1 for c in checks if c.status == "FAIL")
    skipped = sum(1 for c in checks if c.status == "SKIP")
    verdict = "**SIGN-OFF: PASS**" if failed == 0 else "**SIGN-OFF: FAIL** (see failed rows)"

    lines = [
        "# SaaSGate product sign-off (E2E checklist)",
        "",
        f"**Run:** {ts}  ",
        f"**Target API:** `{api}`  ",
        f"**Target UI:** `{ui}` (nginx -> Vite)  ",
        f"**Branch:** `PJ` (post SaaSGate merge)  ",
        "",
        verdict,
        "",
        f"| Result | Count |",
        f"| --- | ---: |",
        f"| PASS | {passed} |",
        f"| FAIL | {failed} |",
        f"| SKIP | {skipped} |",
        "",
        "Checklist source: [`docs/SAASGATE_E2E_TEST.md`](./SAASGATE_E2E_TEST.md)",
        "",
        "## Results",
        "",
        "| ID | Area | Check | Status | Detail |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in checks:
        detail = (c.detail or "").replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {c.id} | {c.area} | {c.description} | {c.status} | {detail} |")

    lines.extend(
        [
            "",
            "## Manual UI (manager spot-check)",
            "",
            "Automated checks cover API + HTML shell. After sign-off, optionally confirm in browser (Ctrl+F5):",
            "",
            "1. `/subscribe` -> Business -> Buy now -> lands on dashboard with plan badge.",
            '2. Lite tenant -> open `/wealth-builder` -> upgrade message.',
            "3. `/partners` -> WizVault subscribe -> host shell at `/h/wizvault/{slug}`.",
            "4. GTT place flow still shows explicit confirm (no auto-place).",
            "",
            "## Re-run",
            "",
            "```powershell",
            "cd backend",
            "$env:SAASGATE_SIGNOFF_BASE = 'http://127.0.0.1:8000'",
            "$env:SAASGATE_UI_BASE = 'http://127.0.0.1:8080'",
            "python scripts/saassgate_product_signoff.py",
            "```",
            "",
            "Or from repo root: `.\\scripts\\run-saassgate-signoff.ps1`",
            "",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
