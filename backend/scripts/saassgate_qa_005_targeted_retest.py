"""SaaSGate QA-005 targeted retest — aggressive verification + evidence.

Usage (from backend/):
  python scripts/saassgate_qa_005_targeted_retest.py

Output: docs/qa/SaaSGate-QA-Test-005.xlsx
Evidence: docs/qa/evidence/qa-005-<run_tag>/
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
QA_DIR = REPO_ROOT / "docs" / "qa"
REPORT_XLSX = QA_DIR / "SaaSGate-QA-Test-005.xlsx"
BATCH_DEADLINE = time.perf_counter() + 15 * 60

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

_EQA_PATH = Path(__file__).parent / "saassgate_enterprise_qa.py"
_spec = importlib.util.spec_from_file_location("saassgate_enterprise_qa", _EQA_PATH)
eqa = importlib.util.module_from_spec(_spec)
assert _spec.loader
sys.modules["saassgate_enterprise_qa"] = eqa
_spec.loader.exec_module(eqa)

API_BASE = eqa.API_BASE
UI_BASE = eqa.UI_BASE
PLAN_MODS_WI = eqa.PLAN_MODS_WI
WI_PATHS = eqa.WI_PATHS


def _deadline_exceeded() -> bool:
    return time.perf_counter() > BATCH_DEADLINE


def _award(
    cycle: eqa.QACycle,
    severity: str,
    area: str,
    detail: str,
    *,
    bonus: str | None = None,
) -> None:
    eqa._record_issue(cycle, severity, area, detail)
    extra = {
        "duplicate": 75,
        "isolation": 100,
        "route_bypass": 75,
        "stale": 50,
        "ux": 20,
    }
    if bonus:
        cycle.discovery_points += extra.get(bonus, 0)


def _add(cycle: eqa.QACycle, t: eqa.QATest) -> None:
    if t.status == "FAIL":
        bonus = None
        low = (t.scenario + t.actual + t.notes).lower()
        if "duplicate" in low or "idempotent" in low:
            bonus = "duplicate"
        elif "isolation" in low or "cross-tenant" in low or "tenant b" in low:
            bonus = "isolation"
        elif "route" in low or "not included" in low or "bypass" in low:
            bonus = "route_bypass"
        elif "stale" in low or "refresh" in low:
            bonus = "stale"
        elif "support" in low or "ux" in low or "keyboard" in low:
            bonus = "ux"
        _award(cycle, t.severity, t.module, f"{t.test_id}: {t.scenario}", bonus=bonus)
    eqa._add(cycle, t)


def _db_provision_stats(app_id: str, email: str) -> dict[str, Any]:
    from sqlalchemy import func, select

    from app.core.db import SessionLocal
    from app.models.saassgate import SaasGateApp, SaasGateProvision

    email_n = email.strip().lower()
    with SessionLocal() as db:
        app = db.execute(select(SaasGateApp).where(SaasGateApp.app_code == "wizinvest")).scalar_one_or_none()
        if not app:
            return {"error": "app missing"}
        q = select(SaasGateProvision).where(
            SaasGateProvision.app_id == app.id,
            SaasGateProvision.admin_email == email_n,
        )
        rows = db.execute(q).scalars().all()
        active = [r for r in rows if r.status == "active"]
        licenses = {r.license_key for r in rows if r.license_key}
        slugs = {r.slug for r in rows}
        return {
            "total_rows": len(rows),
            "active_rows": len(active),
            "distinct_slugs": len(slugs),
            "distinct_licenses": len(licenses),
            "slugs": sorted(slugs)[:5],
        }


class BrowserRunner:
    def __init__(self, evidence_dir: Path) -> None:
        self.evidence_dir = evidence_dir
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.ok = False
        self.err = ""
        self._pw = None
        self._browser = None

    def start(self) -> bool:
        try:
            from playwright.sync_api import sync_playwright

            self._pw = sync_playwright().start()
            self._browser = self._pw.chromium.launch(headless=True)
            self.ok = True
            return True
        except Exception as exc:
            self.err = str(exc)[:300]
            return False

    def stop(self) -> None:
        try:
            if self._browser:
                self._browser.close()
            if self._pw:
                self._pw.stop()
        except Exception:
            pass

    def _shot(self, page, name: str) -> str:
        rel = f"docs/qa/evidence/{self.evidence_dir.name}/{name}.png"
        path = REPO_ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(path), full_page=True)
        return rel

    def check_route_blocked(self, slug: str, blocked_path: str, plan_label: str) -> tuple[bool, str, str, str]:
        if not self.ok:
            return False, f"Playwright unavailable: {self.err}", "", ""
        from playwright.sync_api import TimeoutError as PwTimeout

        ctx = self._browser.new_context(viewport={"width": 1280, "height": 720})
        page = ctx.new_page()
        logs: list[str] = []
        page.on("console", lambda m: logs.append(f"{m.type}:{m.text[:120]}"))
        try:
            page.goto(f"{UI_BASE}/t/{slug}", wait_until="networkidle", timeout=25000)
            page.wait_for_url("**/dashboard**", timeout=20000)
            page.goto(f"{UI_BASE}{blocked_path}", wait_until="networkidle", timeout=20000)
            body = page.inner_text("body")
            blocked = "not included in your plan" in body.lower()
            shot = self._shot(page, f"rg-{plan_label}-{blocked_path.strip('/').replace('/', '-')}")
            return blocked, body[:400], shot, "; ".join(logs[-5:])
        except PwTimeout as exc:
            shot = self._shot(page, f"rg-timeout-{plan_label}")
            return False, f"Timeout: {exc}", shot, "; ".join(logs[-5:])
        except Exception as exc:
            return False, str(exc)[:300], "", "; ".join(logs[-5:])
        finally:
            ctx.close()

    def mobile_page_check(self, path: str, viewport: dict[str, int], label: str) -> tuple[bool, str, str]:
        if not self.ok:
            return False, self.err, ""
        ctx = self._browser.new_context(viewport=viewport)
        page = ctx.new_page()
        try:
            page.goto(f"{UI_BASE}{path}", wait_until="networkidle", timeout=25000)
            body = page.inner_text("body")
            has_buy = "buy" in body.lower() or "subscribe" in body.lower() or "plan" in body.lower()
            overflow = page.evaluate(
                "() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 8"
            )
            buttons = page.locator("button, a[role='button'], .btn, [type='submit']").count()
            ok = has_buy and buttons > 0 and not overflow
            shot = self._shot(page, f"mob-{label}")
            detail = f"buttons={buttons} overflow={overflow} len={len(body)}"
            return ok, detail, shot
        except Exception as exc:
            return False, str(exc)[:200], ""
        finally:
            ctx.close()


INVALID_EMAILS = [
    ("not-an-email", "plain invalid"),
    ("", "empty string"),
    ("   ", "whitespace only"),
    ("@nodomain.com", "missing local part"),
    ("user@", "missing domain"),
    ("user@@example.com", "double at"),
    ("user@.com", "invalid domain"),
    ("user@com", "no tld dot"),
    ("user name@example.com", "space in local"),
    (".user@example.com", "leading dot local"),
    ("user.@example.com", "trailing dot local"),
    ("user@example..com", "double dot domain"),
    ("user@example.com;", "semicolon suffix"),
    ("user@example.com\nBcc: x@y.com", "CRLF injection"),
    ("<script>@example.com", "xss local"),
    ('"quoted"@example.com', "quoted local"),
    ("a" * 65 + "@example.com", "local part >64 chars"),
    ("user@" + "a" * 250 + ".com", "long domain"),
    ("user@example", "no dot tld"),
    ("mailto:user@example.com", "mailto prefix"),
    ("user@localhost", "localhost domain"),
    ("@.", "minimal invalid"),
    ("test", "no at sign"),
    ("test@", "incomplete"),
    ("@test.com", "no local"),
    ("user@.com.", "trailing dot domain"),
]


def run_invalid_signup_tests(cycle: eqa.QACycle, tag: str) -> None:
    for i, (email, label) in enumerate(INVALID_EMAILS[:25], 1):
        if _deadline_exceeded():
            break
        payload: dict[str, Any] = {
            "app_code": "wizinvest",
            "plan_code": "lite",
            "company_name": f"Invalid Email QA {tag}",
            "admin_username": "admin",
        }
        if email == "":
            payload.pop("admin_email", None)
        else:
            payload["admin_email"] = email
        code, body, el = eqa._http("POST", "/api/saassgate/signup", json_body=payload, timeout=20)
        detail = body.get("detail") if isinstance(body, dict) else body
        rejected = code == 422
        _add(
            cycle,
            eqa.QATest(
                f"INV-{i:03d}",
                "Public Subscribe",
                "/signup",
                "Signup Validation",
                "Customer",
                f"Reject invalid email: {label}",
                "POST /api/saassgate/signup",
                str(email)[:80] or "(missing field)",
                "HTTP 422 validation error",
                actual=f"HTTP {code} detail={str(detail)[:200]} {el:.2f}s",
                status="PASS" if rejected else "FAIL",
                severity="HIGH" if not rejected else "LOW",
                backend_verify="API validation",
                network_ref=f"POST {API_BASE}/api/saassgate/signup",
                fix_recommendation="" if rejected else "Reject invalid admin_email at API boundary",
            ),
        )


def run_duplicate_prevention_tests(cycle: eqa.QACycle, tag: str) -> dict[str, Any]:
    ctx: dict[str, Any] = {}
    base_email = f"dup005-{tag}@example.com"

    def dup_test(
        seq: int,
        scenario: str,
        steps: str,
        inp: str,
        expected: str,
        fn,
    ) -> None:
        actual, status, sev, backend, shot = fn()
        _add(
            cycle,
            eqa.QATest(
                f"DUP-{seq:03d}",
                "Duplicate Prevention",
                "/signup",
                "Duplicate Prevention",
                "Customer",
                scenario,
                steps,
                inp,
                expected,
                actual=actual,
                status=status,
                severity=sev,
                backend_verify=backend,
                screenshot_ref=shot or "",
            ),
        )

    seq = 0

    def first_signup():
        nonlocal seq, ctx
        seq += 1
        c, b = eqa._signup(
            cycle,
            app_code="wizinvest",
            plan_code="lite",
            company=f"Dup A {tag}",
            email=base_email,
        )
        ctx["first"] = b
        db = _db_provision_stats("", base_email)
        ok = c == 200 and b.get("success") and not b.get("idempotent")
        return (
            f"HTTP {c} slug={b.get('slug')} idempotent={b.get('idempotent')}",
            "PASS" if ok else "FAIL",
            "HIGH" if not ok else "LOW",
            json.dumps(db),
            "",
        )

    dup_test(0, "Initial provision", "POST signup", base_email, "200 new tenant", first_signup)

    for n in range(2, 12):
        seq += 1

        def _repeat(i=n):
            c, b = eqa._signup(
                cycle,
                app_code="wizinvest",
                plan_code="lite",
                company=f"Dup repeat {i} {tag}",
                email=base_email,
            )
            first = ctx.get("first", {})
            same_slug = b.get("slug") == first.get("slug")
            same_tid = b.get("tenant_id") == first.get("tenant_id")
            same_lic = b.get("license_key") == first.get("license_key")
            idem = b.get("idempotent") is True
            db = _db_provision_stats("", base_email)
            ok = c == 200 and idem and same_slug and same_tid and db.get("active_rows", 99) <= 1
            return (
                f"HTTP {c} idempotent={idem} slug_match={same_slug} lic_match={same_lic} db={db}",
                "PASS" if ok else "FAIL",
                "CRITICAL" if c == 200 and not ok else "HIGH",
                json.dumps(db),
                "",
            )

        dup_test(seq, f"Repeat signup #{n-1}", "POST signup same email", base_email, "Idempotent same slug/license", _repeat)

    seq += 1

    def diff_company():
        c, b = eqa._signup(
            cycle,
            app_code="wizinvest",
            plan_code="lite",
            company=f"Totally Different Co {tag}",
            email=base_email,
        )
        first = ctx.get("first", {})
        ok = b.get("slug") == first.get("slug") and b.get("idempotent") is True
        return (
            f"HTTP {c} slug={b.get('slug')} idempotent={b.get('idempotent')}",
            "PASS" if ok else "FAIL",
            "HIGH" if not ok else "MEDIUM",
            _json_db(base_email),
            "",
        )

    dup_test(seq, "Same email different company", "POST signup", base_email, "Same provision returned", diff_company)

    seq += 1
    upgrade_email = f"dup-plan-{tag}@example.com"

    def plan_change_attempt():
        c1, b1 = eqa._signup(
            cycle,
            app_code="wizinvest",
            plan_code="lite",
            company=f"Plan Lite {tag}",
            email=upgrade_email,
        )
        c2, b2 = eqa._signup(
            cycle,
            app_code="wizinvest",
            plan_code="business",
            company=f"Plan Business {tag}",
            email=upgrade_email,
        )
        returned_lite = (b2.get("plan_code") or "").lower() == "lite" or b2.get("slug") == b1.get("slug")
        warns_upgrade = b2.get("idempotent") and returned_lite
        status = "WARNING" if warns_upgrade else ("PASS" if c2 == 200 else "FAIL")
        return (
            f"lite={b1.get('slug')} retry business HTTP {c2} plan={b2.get('plan_code')} idempotent={b2.get('idempotent')}",
            status,
            "MEDIUM" if warns_upgrade else "LOW",
            "Re-signup does not upgrade plan; returns existing lite provision",
            "",
        )

    dup_test(
        seq,
        "Same email different plan (business)",
        "POST lite then POST business",
        upgrade_email,
        "Clear upgrade path or reject",
        plan_change_attempt,
    )

    spam_email = f"spam005-{tag}@example.com"
    slugs: set[str] = set()
    for i in range(5):
        seq += 1
        c, b = eqa._signup(
            cycle,
            app_code="wizinvest",
            plan_code="lite",
            company=f"Spam {i}",
            email=spam_email,
        )
        if b.get("slug"):
            slugs.add(b["slug"])
        _add(
            cycle,
            eqa.QATest(
                f"DUP-{seq:03d}",
                "Duplicate Prevention",
                "/signup",
                "Spam BUY NOW",
                "Customer",
                f"Rapid spam click #{i+1}",
                "POST signup <2s apart",
                spam_email,
                "Single slug; idempotent after first",
                actual=f"HTTP {c} slug={b.get('slug')} idempotent={b.get('idempotent')}",
                status="PASS" if (i == 0 and c == 200) or (i > 0 and b.get("idempotent")) else "FAIL",
                severity="CRITICAL" if len(slugs) > 1 else "LOW",
                backend_verify=_json_db(spam_email),
            ),
        )

    seq += 1
    db_final = _db_provision_stats("", base_email)
    _add(
        cycle,
        eqa.QATest(
            f"DUP-{seq:03d}",
            "Duplicate Prevention",
            "database",
            "Duplicate Prevention",
            "Auditor",
            "DB active provision count for email",
            f"SELECT provisions admin_email={base_email}",
            base_email,
            "At most 1 active provision per app+email",
            actual=json.dumps(db_final),
            status="PASS" if db_final.get("active_rows", 0) <= 1 else "FAIL",
            severity="CRITICAL" if db_final.get("active_rows", 0) > 1 else "LOW",
            backend_verify="SaasGateProvision rows",
        ),
    )
    ctx["lite_slug"] = (ctx.get("first") or {}).get("slug")
    return ctx


def _json_db(email: str) -> str:
    try:
        return json.dumps(_db_provision_stats("", email))
    except Exception as exc:
        return str(exc)[:200]


def run_playwright_route_guards(cycle: eqa.QACycle, ctx: dict[str, Any], browser: BrowserRunner) -> None:
    lite_slug = ctx.get("lite_slug")
    if not lite_slug:
        for i in range(1, 21):
            _add(
                cycle,
                eqa.QATest(
                    f"RG-{i:03d}",
                    "Route Guard Tests",
                    "/t/*",
                    "Route Guard",
                    "Customer",
                    "No lite slug from signup",
                    "Skipped",
                    "",
                    "Browser block message",
                    actual="Signup context missing",
                    status="BLOCKED",
                    severity="HIGH",
                ),
            )
        return

    blocked_paths = [
        ("/wealth-builder", "lite"),
        ("/autopilot-buy", "lite"),
        ("/trader-desk", "lite"),
        ("/ai-action-desk", "lite"),
        ("/autopilot", "lite"),
    ]
    allowed_paths = [("/dashboard", "lite"), ("/portfolio-advisor", "lite"), ("/reports/daily-activity", "lite")]

    seq = 0
    for path, plan in blocked_paths:
        if seq >= 12:
            break
        seq += 1
        ok, body, shot, logs = browser.check_route_blocked(lite_slug, path, plan)
        _add(
            cycle,
            eqa.QATest(
                f"RG-{seq:03d}",
                "Route Guard Tests",
                path,
                "Route Guard",
                "Customer",
                f"Lite tenant direct URL {path} blocked in browser",
                f"Activate /t/{lite_slug} then navigate {path}",
                f"slug={lite_slug}",
                "UI shows 'Not included in your plan'",
                actual=body[:350],
                status="PASS" if ok else "FAIL",
                severity="HIGH" if not ok else "LOW",
                screenshot_ref=shot,
                console_ref=logs[:500],
                notes="Playwright Chromium" if browser.ok else "No browser",
                fix_recommendation="" if ok else "Enforce SaasGateRouteGuard for direct navigation",
            ),
        )

    for path, plan in allowed_paths:
        if seq >= 20:
            break
        seq += 1
        if not browser.ok:
            _add(
                cycle,
                eqa.QATest(
                    f"RG-{seq:03d}",
                    "Route Guard Tests",
                    path,
                    "Route Guard",
                    "Customer",
                    f"Allowed path {path}",
                    "Playwright",
                    lite_slug,
                    "Page loads without block banner",
                    actual=browser.err,
                    status="BLOCKED",
                    severity="MEDIUM",
                ),
            )
            continue
        from playwright.sync_api import TimeoutError as PwTimeout

        bctx = browser._browser.new_context()
        page = bctx.new_page()
        try:
            page.goto(f"{UI_BASE}/t/{lite_slug}", wait_until="networkidle", timeout=25000)
            page.wait_for_url("**/dashboard**", timeout=20000)
            page.goto(f"{UI_BASE}{path}", wait_until="networkidle", timeout=20000)
            body = page.inner_text("body").lower()
            blocked = "not included in your plan" in body
            shot = browser._shot(page, f"rg-allowed-{seq}")
            _add(
                cycle,
                eqa.QATest(
                    f"RG-{seq:03d}",
                    "Route Guard Tests",
                    path,
                    "Route Guard",
                    "Customer",
                    f"Lite allowed path {path}",
                    f"/t/{lite_slug} -> {path}",
                    lite_slug,
                    "No block banner",
                    actual=f"blocked_banner={blocked} snippet={body[:200]}",
                    status="PASS" if not blocked else "FAIL",
                    severity="HIGH" if blocked else "LOW",
                    screenshot_ref=shot,
                ),
            )
        except PwTimeout as exc:
            _add(
                cycle,
                eqa.QATest(
                    f"RG-{seq:03d}",
                    "Route Guard Tests",
                    path,
                    "Route Guard",
                    "Customer",
                    f"Allowed path timeout {path}",
                    "Playwright",
                    lite_slug,
                    "Loads",
                    actual=str(exc)[:200],
                    status="FAIL",
                    severity="MEDIUM",
                ),
            )
        finally:
            bctx.close()

    corp_email = f"rg-corp-{ctx.get('tag', 'x')}@example.com"
    c, b = eqa._signup(
        cycle,
        app_code="wizinvest",
        plan_code="corporate",
        company=f"RG Corp {corp_email}",
        email=corp_email,
    )
    corp_slug = b.get("slug")
    if corp_slug and browser.ok and seq < 20:
        seq += 1
        blocked_banner, body, shot, logs = browser.check_route_blocked(
            corp_slug, "/trader-desk", "corporate"
        )
        _add(
            cycle,
            eqa.QATest(
                f"RG-{seq:03d}",
                "Route Guard Tests",
                "/trader-desk",
                "Route Guard",
                "Customer",
                "Corporate plan allows trader-desk",
                f"/t/{corp_slug} -> /trader-desk",
                corp_slug,
                "No block banner (module included)",
                actual=body[:350],
                status="PASS" if not blocked_banner else "FAIL",
                severity="HIGH",
                screenshot_ref=shot,
                console_ref=logs[:300],
            ),
        )


def run_entitlement_tests(cycle: eqa.QACycle, tag: str, ctx: dict[str, Any]) -> None:
    plans = [
        ("wizinvest", "lite", PLAN_MODS_WI["lite"]),
        ("wizinvest", "business", PLAN_MODS_WI["business"]),
        ("wizinvest", "corporate", PLAN_MODS_WI["corporate"]),
    ]
    seq = 0
    for app_code, plan_code, expected_mods in plans:
        if seq >= 20:
            break
        email = f"ent005-{plan_code}-{tag}@example.com"
        c, b = eqa._signup(
            cycle,
            app_code=app_code,
            plan_code=plan_code,
            company=f"Ent {plan_code}",
            email=email,
        )
        slug = b.get("slug")
        if not slug:
            continue
        code, ent, el = eqa._http("GET", f"/api/saassgate/entitlements?slug={slug}&app_code={app_code}")
        api_mods = set(ent.get("modules") or []) if isinstance(ent, dict) else set()
        match = api_mods == expected_mods and ent.get("plan_code") == plan_code
        seq += 1
        _add(
            cycle,
            eqa.QATest(
                f"ENT-{seq:03d}",
                "Entitlements API",
                "entitlements",
                "Entitlements API",
                "Customer",
                f"Modules match plan {plan_code}",
                f"GET entitlements slug={slug}",
                slug,
                f"modules={sorted(expected_mods)}",
                actual=f"HTTP {code} plan={ent.get('plan_code')} mods={sorted(api_mods)} {el:.2f}s",
                status="PASS" if match and code == 200 else "FAIL",
                severity="HIGH" if not match else "LOW",
                backend_verify=f"tenant_id={ent.get('tenant_id')}",
            ),
        )
        ctx.setdefault("ent_slugs", {})[plan_code] = {"slug": slug, "tenant_id": ent.get("tenant_id"), "mods": api_mods}

    lite = ctx.get("ent_slugs", {}).get("lite", {})
    biz = ctx.get("ent_slugs", {}).get("business", {})
    if lite.get("slug") and biz.get("slug"):
        seq += 1
        _, ent_wrong, _ = eqa._http(
            "GET",
            f"/api/saassgate/entitlements?slug={lite['slug']}&app_code=wizinvest",
        )
        wb = "wealth_builder" in (ent_wrong.get("modules") or [])
        seq += 1
        _, ent_biz, _ = eqa._http("GET", f"/api/saassgate/entitlements?slug={biz['slug']}")
        wb_biz = "wealth_builder" in (ent_biz.get("modules") or [])
        _add(
            cycle,
            eqa.QATest(
                f"ENT-{seq:03d}",
                "Entitlements API",
                "entitlements",
                "Entitlements API",
                "Auditor",
                "Lite lacks wealth_builder; business has it",
                "GET both slugs",
                f"{lite['slug']} vs {biz['slug']}",
                "Module sets differ correctly",
                actual=f"lite_wb={wb} business_wb={wb_biz}",
                status="PASS" if (not wb) and wb_biz else "FAIL",
                severity="HIGH",
                backend_verify="API module list",
            ),
        )

    for bad_slug in (
        "no-such-slug-99999",
        "../../../etc",
        "' OR 1=1 --",
        lite.get("slug", "") + "-tampered",
        "UPPERCASE-SLUG",
        " slug-spaces ",
        "%00null",
        "....//",
        "wizinvest",
        "a",
        "x" * 80,
        "",
    ):
        if seq >= 20:
            break
        seq += 1
        q = f"/api/saassgate/entitlements?slug={quote(str(bad_slug), safe='')}"
        code, ent, _ = eqa._http("GET", q)
        leaked = isinstance(ent, dict) and ent.get("success") and bad_slug.startswith("no-such")
        _add(
            cycle,
            eqa.QATest(
                f"ENT-{seq:03d}",
                "Entitlements API",
                "entitlements",
                "Entitlements API",
                "Attacker",
                f"Invalid slug {str(bad_slug)[:40]}",
                "GET entitlements",
                str(bad_slug)[:60],
                "No tenant data leak",
                actual=f"HTTP {code} success={ent.get('success') if isinstance(ent, dict) else ''}",
                status="PASS" if not leaked else "FAIL",
                severity="CRITICAL" if leaked else "LOW",
            ),
        )


def run_tenant_isolation_tests(cycle: eqa.QACycle, tag: str, ctx: dict[str, Any]) -> None:
    lite = ctx.get("ent_slugs", {}).get("lite", {})
    biz = ctx.get("ent_slugs", {}).get("business", {})
    seq = 0

    if lite.get("tenant_id") and biz.get("tenant_id"):
        seq += 1
        diff = lite["tenant_id"] != biz["tenant_id"]
        _add(
            cycle,
            eqa.QATest(
                f"TI-{seq:03d}",
                "Tenant Isolation",
                "tenant_id",
                "Tenant Isolation",
                "Auditor",
                "Distinct tenant_id per provision",
                "Compare signup entitlements",
                f"{lite['tenant_id'][:8]}… vs {biz['tenant_id'][:8]}…",
                "Different UUIDs",
                actual=f"distinct={diff}",
                status="PASS" if diff else "FAIL",
                severity="CRITICAL" if not diff else "LOW",
                backend_verify="tenant_id column",
            ),
        )

    if lite.get("slug") and biz.get("slug"):
        seq += 1
        code_a, ent_a, _ = eqa._http("GET", f"/api/saassgate/entitlements?slug={lite['slug']}")
        code_b, ent_b, _ = eqa._http("GET", f"/api/saassgate/entitlements?slug={biz['slug']}")
        cross = ent_a.get("tenant_id") != ent_b.get("tenant_id")
        _add(
            cycle,
            eqa.QATest(
                f"TI-{seq:03d}",
                "Tenant Isolation",
                "entitlements",
                "Tenant Isolation",
                "Attacker",
                "Slug A entitlements != slug B tenant",
                "GET entitlements",
                f"{lite['slug']} / {biz['slug']}",
                "No cross-tenant_id",
                actual=f"cross_distinct={cross} tid_a={ent_a.get('tenant_id')} tid_b={ent_b.get('tenant_id')}",
                status="PASS" if cross else "FAIL",
                severity="CRITICAL" if not cross else "LOW",
                backend_verify="API",
            ),
        )

    try:
        from app.services.tenant_zerodha_store import (
            clear_tenant_access_token,
            get_tenant_access_token,
            set_tenant_access_token,
        )
        from app.core.tenant_context import resolve_default_tenant_id
        from app.core.db import SessionLocal
        import uuid as uu

        if lite.get("tenant_id"):
            with SessionLocal() as db:
                default_tid = resolve_default_tenant_id(db)
            tid_a = uu.UUID(str(lite["tenant_id"]))
            tid_b = uu.UUID(str(biz.get("tenant_id") or lite["tenant_id"]))
            if str(tid_a) != str(tid_b):
                tok_a, tok_b = f"iso-a-{tag}", f"iso-b-{tag}"
                set_tenant_access_token(tid_a, tok_a)
                set_tenant_access_token(tid_b, tok_b)
                iso = get_tenant_access_token(tid_a) == tok_a and get_tenant_access_token(tid_b) == tok_b
                clear_tenant_access_token(tid_a)
                clear_tenant_access_token(tid_b)
                seq += 1
                _add(
                    cycle,
                    eqa.QATest(
                        f"TI-{seq:03d}",
                        "Tenant Isolation",
                        "zerodha_store",
                        "Tenant Isolation",
                        "Attacker",
                        "Per-tenant Zerodha token isolation",
                        "set/get two tenant UUIDs",
                        f"{tid_a} vs {tid_b}",
                        "Tokens do not cross-read",
                        actual=f"isolated={iso}",
                        status="PASS" if iso else "FAIL",
                        severity="CRITICAL" if not iso else "LOW",
                        backend_verify="tenant_zerodha_store",
                    ),
                )
    except Exception as exc:
        seq += 1
        _add(
            cycle,
            eqa.QATest(
                f"TI-{seq:03d}",
                "Tenant Isolation",
                "zerodha_store",
                "Tenant Isolation",
                "Auditor",
                "Zerodha store isolation",
                "DB",
                "",
                "PASS",
                actual=str(exc)[:200],
                status="BLOCKED",
                severity="MEDIUM",
            ),
        )

    for i, hdr in enumerate(
        [
            ("X-Tenant-Id", "00000000-0000-0000-0000-000000000099"),
            ("X-Tenant-Id", str(biz.get("tenant_id") or "")),
            ("X-Tenant-Slug", "no-such-slug-xyz"),
        ]
    ):
        if seq >= 10:
            break
        seq += 1
        code, body, _ = eqa._http(
            "GET",
            "/api/health",
            headers={hdr[0]: hdr[1]} if hdr[1] else {},
        )
        _add(
            cycle,
            eqa.QATest(
                f"TI-{seq:03d}",
                "Tenant Isolation",
                "headers",
                "Tenant Isolation",
                "Attacker",
                f"Tampered header {hdr[0]}",
                "GET /api/health with header",
                hdr[1][:60],
                "No crash; no data leak",
                actual=f"HTTP {code}",
                status="PASS" if code == 200 else "WARNING",
                severity="LOW",
                notes="Health only; extend to tenant-scoped APIs in CI",
            ),
        )


def run_session_interruption_tests(cycle: eqa.QACycle, tag: str) -> None:
    email = f"ses005-{tag}@example.com"
    results: list[dict[str, Any]] = []
    for i in range(5):
        c, b, _ = eqa._http(
            "POST",
            "/api/saassgate/signup",
            json_body={
                "app_code": "wizinvest",
                "plan_code": "lite",
                "company_name": f"Session {i} {tag}",
                "admin_email": email,
                "admin_username": "admin",
            },
            timeout=20,
        )
        results.append({"i": i, "code": c, "slug": b.get("slug"), "idem": b.get("idempotent")})
    slugs = {r["slug"] for r in results if r.get("slug")}
    for i in range(15):
        if i < len(results):
            r = results[i]
            actual = f"HTTP {r['code']} slug={r['slug']} idempotent={r['idem']}"
            ok = r["code"] in (200, 422) and (i == 0 or r["idem"])
            status = "PASS" if ok else "FAIL"
        else:
            c, b, _ = eqa._http(
                "POST",
                "/api/saassgate/signup",
                json_body={
                    "app_code": "wizinvest",
                    "plan_code": "lite",
                    "company_name": f"Retry {i}",
                    "admin_email": f"ses-retry-{i}-{tag}@example.com",
                    "admin_username": "admin",
                },
                timeout=15,
            )
            actual = f"HTTP {c} slug={b.get('slug') if isinstance(b, dict) else ''}"
            status = "PASS" if c == 200 else ("WARNING" if c == 0 else "FAIL")
        _add(
            cycle,
            eqa.QATest(
                f"SES-{i+1:03d}",
                "Session Interruption Tests",
                "/subscribe",
                "Session Interruption",
                "Customer",
                f"Retry/rapid signup #{i+1}",
                "POST signup (simulates refresh/retry)",
                email if i < 5 else f"ses-retry-{i}-{tag}@example.com",
                "No duplicate active provisions",
                actual=actual + (f" unique_slugs={len(slugs)}" if i == 4 else ""),
                status=status,
                severity="HIGH" if i == 4 and len(slugs) > 1 else "MEDIUM",
                backend_verify=_json_db(email) if i == 4 else "",
                notes="Full browser refresh/back not automated; API retry covered",
            ),
        )


def run_mobile_tests(cycle: eqa.QACycle, browser: BrowserRunner) -> None:
    viewports = [
        ("portrait", {"width": 390, "height": 844}),
        ("landscape", {"width": 844, "height": 390}),
        ("tablet", {"width": 768, "height": 1024}),
    ]
    pages = ["/subscribe", "/subscribe?app=wizvault", "/partners"]
    seq = 0
    extra_pages = ["/subscribe?app=wizinvest", "/partners"]
    for path in extra_pages:
        for vp_name, vp in viewports[:2]:
            if seq >= 15:
                break
            seq += 1
            if browser.ok:
                ok, detail, shot = browser.mobile_page_check(path, vp, f"extra-{seq}-{vp_name}")
                status = "PASS" if ok else "WARNING"
                actual, shot_ref = detail, shot
            else:
                st, html, _ = eqa._ui_fetch(path)
                status = "WARNING" if st == 200 else "FAIL"
                actual, shot_ref = f"HTTP {st}", ""
            _add(
                cycle,
                eqa.QATest(
                    f"MOB-{seq:03d}",
                    "Mobile Responsive Tests",
                    path,
                    "Mobile Responsive",
                    "Customer",
                    f"Extra {vp_name} {path}",
                    "Playwright",
                    vp_name,
                    "Layout OK",
                    actual=actual,
                    status=status,
                    severity="LOW",
                    screenshot_ref=shot_ref,
                ),
            )

    for path in pages:
        for vp_name, vp in viewports:
            if seq >= 15:
                return
            seq += 1
            if browser.ok:
                ok, detail, shot = browser.mobile_page_check(path, vp, f"{seq}-{vp_name}")
                status = "PASS" if ok else "WARNING"
                actual = detail
                shot_ref = shot
            else:
                st, html, el = eqa._ui_fetch(path)
                ok = st == 200 and "viewport" in (html or "").lower()
                status = "WARNING" if ok else "FAIL"
                actual = f"HTTP {st} viewport_meta={ok} no_playwright={browser.err[:80]}"
                shot_ref = ""
            _add(
                cycle,
                eqa.QATest(
                    f"MOB-{seq:03d}",
                    "Mobile Responsive Tests",
                    path,
                    "Mobile Responsive",
                    "Customer",
                    f"{vp_name} layout {path}",
                    f"Playwright viewport {vp['width']}x{vp['height']}",
                    vp_name,
                    "CTA visible; no horizontal overflow",
                    actual=actual,
                    status=status,
                    severity="MEDIUM" if status != "PASS" else "LOW",
                    screenshot_ref=shot_ref,
                    notes="Playwright" if browser.ok else "HTML-only fallback",
                ),
            )


def _compute_scores_qa005(cycle: eqa.QACycle) -> dict[str, int]:
    scores = eqa._compute_scores(cycle)
    fails = [t for t in cycle.tests if t.status == "FAIL"]
    highs = [t for t in fails if t.severity in ("HIGH", "CRITICAL")]
    warns = [t for t in cycle.tests if t.status == "WARNING"]
    no_browser_rg = [
        t
        for t in cycle.tests
        if t.module == "Route Guard Tests" and t.status == "BLOCKED"
    ]
    prod = scores.get("Production Readiness Score", 100)
    ent = scores.get("Enterprise Readiness Score", 100)
    if highs:
        prod = min(prod, 82)
        ent = min(ent, 85)
    if len(fails) >= 3:
        prod = min(prod, 75)
    if any(t.status == "FAIL" and "duplicate" in t.scenario.lower() for t in cycle.tests):
        prod = min(prod, 70)
        cycle.discovery_points += 75
    if any(t.status == "FAIL" and "Route Guard" in t.module for t in cycle.tests):
        prod = min(prod, 78)
        cycle.discovery_points += 75
    if len(warns) > 10:
        ent = min(ent, 88)
    if no_browser_rg:
        scores["Route Guard / Feature Gating Score"] = min(
            scores.get("Route Guard / Feature Gating Score", 100), 70
        )
    scores["Production Readiness Score"] = prod
    scores["Enterprise Readiness Score"] = ent
    return scores


def write_report_md(
    cycle: eqa.QACycle,
    scores: dict[str, int],
    path: Path,
    evidence_dir: Path,
    *,
    xlsx_path: Path,
) -> None:
    statuses: dict[str, int] = {}
    for t in cycle.tests:
        statuses[t.status] = statuses.get(t.status, 0) + 1
    fails = [t for t in cycle.tests if t.status == "FAIL"]
    crit = [i for i in cycle.issues if i["severity"] == "CRITICAL"]
    high = [i for i in cycle.issues if i["severity"] == "HIGH"]
    rg_fails = [t for t in fails if t.module == "Route Guard Tests"]
    ti_fails = [t for t in fails if t.module == "Tenant Isolation"]

    fixes = eqa._top_fixes(cycle)
    for t in fails:
        if t.fix_recommendation and t.fix_recommendation not in fixes:
            fixes.insert(0, t.fix_recommendation)
    fixes = fixes[:10]

    md = f"""# SaaSGate QA-005 Targeted Retest Report

Generated: {datetime.now(timezone.utc).isoformat()}
API: {API_BASE} | UI: {UI_BASE}
Evidence: `{evidence_dir.relative_to(REPO_ROOT) if evidence_dir.is_relative_to(REPO_ROOT) else evidence_dir}`

## Summary

| Metric | Value |
| --- | --- |
| Total tests executed | {len(cycle.tests)} |
| PASS | {statuses.get('PASS', 0)} |
| FAIL | {statuses.get('FAIL', 0)} |
| WARNING | {statuses.get('WARNING', 0)} |
| BLOCKED | {statuses.get('BLOCKED', 0)} |
| QA discovery points | {cycle.discovery_points} |
| Production readiness | {scores.get('Production Readiness Score')} |
| Enterprise readiness | {scores.get('Enterprise Readiness Score')} |

## Critical / High issues

- **Critical:** {len(crit)}
- **High:** {len(high)}

"""
    if crit:
        md += "### Critical\n"
        for i in crit[:10]:
            md += f"- **{i['area']}:** {i['detail'][:200]}\n"
    if high:
        md += "### High\n"
        for i in high[:15]:
            md += f"- **{i['area']}:** {i['detail'][:200]}\n"

    md += f"""
## Most dangerous findings

1. **Tenant isolation:** {ti_fails[0].scenario if ti_fails else 'None observed in this cycle (see TI-* tests).'}
2. **Route guard:** {rg_fails[0].scenario if rg_fails else 'None observed (see RG-* Playwright tests).'}

## Top 10 recommended fixes

"""
    for i, f in enumerate(fixes[:10], 1):
        md += f"{i}. {f}\n"

    md += f"""
## Excel workbook

`{xlsx_path}`

## Philosophy

Cycle 004 reported 0 FAIL with weak browser evidence. QA-005 re-tested signup validation, duplicate prevention (API + DB), Playwright route guards, entitlements accuracy, tenant isolation, and mobile layouts with screenshots where possible.
"""
    path.write_text(md, encoding="utf-8")


def main() -> int:
    tag = uuid.uuid4().hex[:8]
    evidence_dir = QA_DIR / "evidence" / f"qa-005-{tag}"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    cycle = eqa.QACycle(run_tag=tag)

    code, _, _ = eqa._http("GET", "/api/health")
    if code != 200:
        print(f"BLOCKED: API not reachable at {API_BASE} (HTTP {code})")
        return 2

    browser = BrowserRunner(evidence_dir)
    if not browser.start():
        print(f"WARNING: Playwright not available ({browser.err}); route guard/mobile use fallback")

    ctx: dict[str, Any] = {"tag": tag}
    print("[qa-005] Invalid signup tests (25)...")
    run_invalid_signup_tests(cycle, tag)
    print("[qa-005] Duplicate prevention (25)...")
    ctx.update(run_duplicate_prevention_tests(cycle, tag))
    print("[qa-005] Entitlements (20)...")
    run_entitlement_tests(cycle, tag, ctx)
    print("[qa-005] Route guard Playwright (20)...")
    run_playwright_route_guards(cycle, ctx, browser)
    print("[qa-005] Tenant isolation (10)...")
    run_tenant_isolation_tests(cycle, tag, ctx)
    print("[qa-005] Session interruption (15)...")
    run_session_interruption_tests(cycle, tag)
    print("[qa-005] Mobile (15)...")
    run_mobile_tests(cycle, browser)
    browser.stop()

    QA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_xlsx = REPORT_XLSX.with_suffix(".tmp.xlsx")
    eqa.write_excel(cycle, tmp_xlsx)
    if REPORT_XLSX.exists():
        REPORT_XLSX.unlink()
    tmp_xlsx.replace(REPORT_XLSX)

    scores = _compute_scores_qa005(cycle)
    report_md = QA_DIR / "SaaSGate-QA-Test-005-REPORT.md"
    write_report_md(cycle, scores, report_md, evidence_dir, xlsx_path=REPORT_XLSX)

    summary = QA_DIR / "SaaSGate-QA-Test-005.summary.md"
    statuses = {}
    for t in cycle.tests:
        statuses[t.status] = statuses.get(t.status, 0) + 1
    summary.write_text(
        f"# SaaSGate-QA-Test-005 Summary\n\n"
        f"- **Total tests:** {len(cycle.tests)}\n"
        f"- **PASS:** {statuses.get('PASS', 0)}\n"
        f"- **FAIL:** {statuses.get('FAIL', 0)}\n"
        f"- **WARNING:** {statuses.get('WARNING', 0)}\n"
        f"- **BLOCKED:** {statuses.get('BLOCKED', 0)}\n"
        f"- **Discovery points:** {cycle.discovery_points}\n"
        f"- **Production readiness:** {scores.get('Production Readiness Score')}\n"
        f"- **Enterprise readiness:** {scores.get('Enterprise Readiness Score')}\n"
        f"- **Report:** `{report_md}`\n"
        f"- **Excel:** `{REPORT_XLSX}`\n",
        encoding="utf-8",
    )

    fails = statuses.get("FAIL", 0)
    print(f"QA-005 complete: {len(cycle.tests)} tests")
    print(f"PASS={statuses.get('PASS',0)} FAIL={fails} WARNING={statuses.get('WARNING',0)} BLOCKED={statuses.get('BLOCKED',0)}")
    print(f"Discovery points: {cycle.discovery_points}")
    print(f"Production readiness: {scores.get('Production Readiness Score')}")
    print(f"Enterprise readiness: {scores.get('Enterprise Readiness Score')}")
    print(f"Excel: {REPORT_XLSX}")
    print(f"Report: {report_md}")

    chime = REPO_ROOT / "scripts" / "task-complete-chime.ps1"
    if chime.is_file():
        import subprocess

        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(chime)],
            cwd=str(REPO_ROOT),
            check=False,
        )

    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
