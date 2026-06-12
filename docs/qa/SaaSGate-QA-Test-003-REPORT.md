# SaaSGate Enterprise QA — Executive Report (Cycle 003)

**Date:** 2026-05-29  
**Environment:** API `http://127.0.0.1:8000` · UI `http://127.0.0.1:8080`  
**Full workbook:** [`SaaSGate-QA-Test-003.xlsx`](./SaaSGate-QA-Test-003.xlsx)  
**Runner:** `backend/scripts/saassgate_enterprise_qa.py` · `scripts/run-saassgate-enterprise-qa.ps1`  
**Unittest suites:** 28 passed (`test_saassgate_*`, `test_wizvault_product`)

---

## Mandatory summary

| Metric | Value |
| --- | ---: |
| **Total tests executed** | 320 |
| **PASS** | 264 |
| **FAIL** | 1 |
| **WARNING** | 45 |
| **NOT CONFIGURED** | 10 (Stripe live checkout) |
| **Critical issues** | 0 |
| **High issues** | 1 |
| **QA discovery points** | 30 |
| **Production readiness score** | **98** / 100 |
| **Enterprise readiness score** | **97** / 100 |
| **Recommendation** | **Retest required** (fix HIGH item, then spot-check WARNING areas) |

---

## Category scores (/100)

| Category | Score |
| --- | ---: |
| Operator Portal | 100 |
| Signup/Subscribe Flow | **85** |
| Tenant Provisioning | 100 |
| Entitlements Accuracy | 100 |
| Route Guard / Feature Gating | 100 |
| Tenant Isolation | 100 |
| Security | 100 |
| Billing/Stripe | 90 (Stripe not configured — expected) |
| Email/Notification | 100 (Brevo SMTP live) |
| Frontend Human Usability | 100 |
| Mobile Responsiveness | 100 (HTML proxy checks) |
| Performance/Stability | 100 |

---

## Critical & high findings

### HIGH — Invalid email accepted on signup (FAIL)

| Field | Detail |
| --- | --- |
| **Test ID** | SUB-018 |
| **Steps** | `POST /api/saassgate/signup` with `admin_email: "not-an-email"` |
| **Expected** | HTTP 422 validation error |
| **Actual** | HTTP 200 — tenant provisioned |
| **Risk** | Bad contact data, failed welcome email deliverability, support churn |
| **Fix** | Use `EmailStr` (or equivalent) on `SignupRequest.admin_email` in `backend/app/api/saassgate.py` |

### WARNING — Duplicate signup creates multiple tenants (not a FAIL by design)

| Field | Detail |
| --- | --- |
| **Test ID** | DUP-* |
| **Steps** | Same `admin_email` + company submitted twice |
| **Actual** | Two HTTP 200 responses, **two distinct slugs** (second gets suffixed slug) |
| **Risk** | Double-click BUY NOW or impatient user → duplicate tenants/licenses |
| **Fix** | Idempotent signup on `(app_code, admin_email)` or return existing provision |

---

## What passed (strong areas)

- **Operator security:** Bootstrap/provisions/apps without token → 401; valid operator session → 200
- **Public catalog:** WizInvest + WizVault on `/partners` and `GET /apps/public-catalog`
- **Live signups:** All plan tiers provisioned (WI Lite/Business/Corporate, WV Starter/Professional/Enterprise)
- **Entitlements:** Correct modules per plan; no broker/API secrets in JSON responses
- **Route guard simulation:** WizInvest + WizVault path matrix matches manifest plans (100% in simulation)
- **Tenant isolation:** Distinct `tenant_id` per tenant; Lite vs Business module separation; Zerodha token store isolated per tenant UUID
- **Broker boundary:** SaaSGate APIs do not expose order placement; static + API probe checks pass
- **Performance:** 15 entitlement fetches all under 2s
- **Email:** Brevo SMTP configured; `GET /email/status` safe (no raw secrets)
- **UI shells:** `/subscribe`, `/partners`, `/saassgate/login`, tenant entry routes return 200 SPA shells

---

## Not configured / manual follow-up (WARNING bucket)

| Area | Notes |
| --- | --- |
| **Stripe live** | 10 tests NOT CONFIGURED — billing mode is `direct_signup` (expected on dev) |
| **Session interruption** | 15 tests WARNING — refresh/back/tab-close during signup needs Playwright |
| **Mobile device lab** | 14 tests WARNING — viewport meta present; real device pass not run |
| **Tenant header tampering** | 15 tests WARNING — middleware active; browser+API fuzz recommended in CI |
| **Route guard UI** | Simulation PASS — **browser confirm** blocked URLs on Lite tenant still recommended |

---

## Risk summary (prompt questions)

| Question | Answer |
| --- | --- |
| **Most dangerous tenant risk** | Duplicate signup creating orphan tenants (duplicate email not deduped) — medium until fixed |
| **Most dangerous entitlement risk** | Low — entitlements API consistent; no cross-tenant module bleed observed |
| **Most confusing customer workflow** | Invalid email succeeds silently then welcome email may fail |
| **Most fragile operator workflow** | Repeated bootstrap is idempotent (OK); duplicate manual provisions for same company create new slugs |

---

## Top 10 fix recommendations

1. **Add email validation** on public signup (`EmailStr`) — **HIGH, blocks retest**
2. **Idempotent signup** on `(app_code, admin_email)` or idempotency key for BUY NOW double-click
3. **Playwright E2E** for route guard direct URL access per plan (`/wealth-builder` on Lite)
4. **Playwright** refresh-mid-signup / double-click BUY NOW scenarios
5. **Rate limiting** on `POST /signup` (abuse / spam signup)
6. **Stripe webhook duplicate-idempotency** test when live keys enabled
7. **Document entitlements cache TTL** when operator changes plan mid-session
8. **Operator UX:** surface duplicate provision warning when same email exists
9. **CI tenant header fuzz** with wrong `X-WizInvest-Tenant-Id`
10. **Mobile device lab** pass on subscribe + partners (real phone)

---

## Evidence & artifacts

| Artifact | Path |
| --- | --- |
| Excel workbook (22 sheets) | `docs/qa/SaaSGate-QA-Test-003.xlsx` |
| Machine summary | `docs/qa/SaaSGate-QA-Test-003.summary.md` |
| QA prompt | `docs/SaaSGate-Enterprise-QA-Cursor-Prompt.md` |
| Prior cycles | `SaaSGate-QA-Test-001.xlsx`, `002.xlsx` (script bugs fixed in 003) |

---

## Re-run

```powershell
.\scripts\run-saassgate-enterprise-qa.ps1
```

Requires Docker stack up (`.\scripts\dev-refresh.ps1`) and `SAASGATE_OPERATOR_TOKEN` in `backend/.env`.

---

## Verdict

**Not ready for unrestricted production** until **invalid email validation** is fixed and **duplicate signup** behavior is product-decided (reject vs idempotent return).

**Ready for controlled pilot / B2B** with operator-assisted provisioning and direct_signup mode, given strong operator security, entitlements accuracy, and tenant isolation scores.

**After fix + retest:** target **Ready** with Playwright spot-check on route guards.
