# SaaSGate Integration Guide (for agents)

**Canonical path:** `docs/SaaSGate-Integration.md`  
**Maintainers:** Any agent that changes SaaSGate APIs, manifests, provisioning, or host-app entitlement wiring **must update this file** in the same task.

---

## Purpose

SaaSGate is the **control plane** (plans, modules, licenses, customer signup, entitlements). A **host app** (e.g. WizInvest) remains responsible for domain logic, UI, and **runtime enforcement** of what the customer is allowed to use.

This document tells other agents **how to integrate** a new or existing app with SaaSGate without re-deriving architecture from chat history.

**Read first:** `docs/SAASGATE_README.md` (operator quick start), `docs/SAASGATE_UNIFIED_ROADMAP.md` (phases).  
**In-app tenancy (separate concern):** `docs/SAAS_ARCHITECTURE.md`, `docs/SAAS_BACKEND_GUARDRAIL_PLAN.md`.

---

## Non-negotiables (all host apps)

| Rule | Detail |
| --- | --- |
| **No broker automation via SaaSGate** | SaaSGate never places, modifies, or cancels orders/GTTs. |
| **Host app keeps confirm flows** | BUY/SELL/GTT placement stays explicit user confirm in the host app. |
| **No secrets in logs/API responses** | Never return license internals, broker tokens, or admin passwords in entitlements API. |
| **Module IDs are stable contracts** | `module_id` strings in the manifest must match route guards and API checks in the host app. |
| **Branch for SaaSGate platform work** | Use git branch **`SaaSGate`** unless the product owner specifies otherwise. |
| **Operator control plane** | Bootstrap, app register, internal plans, provisions, portal provision require **`SAASGATE_OPERATOR_TOKEN`** (header `X-SaaSGate-Operator-Token` or portal login). Public signup/entitlements/plans (`public_only=true`) stay open. |

---

## Operator security (portal + API)

1. Set `SAASGATE_OPERATOR_TOKEN` in `backend/.env` (see `backend/.env.example`).
2. Sign in at **`/saassgate/login`** (token stored in `sessionStorage` for the session).
3. Operator-only routes use dependency `require_operator` in `backend/app/api/saassgate.py`.
4. Portal provision: `POST /api/saassgate/operator/provision` (not `/signup`).
5. Customer BUY NOW remains `POST /api/saassgate/signup` (no operator token).

**Agent / CI tests:** `tests/saassgate_test_helpers.py` sets a fixed test token; pass `operator_headers()` on bootstrap and other operator calls.

---

## Integration overview

```text
Operator (SaaSGate Portal — login required)
  → registers app + manifest (with operator token)
  → defines plans (Lite / Business / …) and module_ids per plan
  → optional portal provision → POST /api/saassgate/operator/provision
  → customer BUY NOW → POST /api/saassgate/signup (public)
       → creates saassgate_provisions + tenants row + license_key

End user (Host app)
  → lands on host URL with slug (e.g. /t/{slug} or subdomain — host implements)
  → host resolves slug → GET /api/saassgate/entitlements?slug=
  → host hides/disables routes and APIs not in entitlements.modules
  → host enforces tenant_id on data (see SAAS docs; parallel track)
```

---

## Checklist: integrate a new host app

Use this checklist in order. Tick and document in your PR/summary.

### 1. Manifest (required)

1. Add `saassgate/apps/{app_id}.manifest.json` (see schema below).
2. `app_id`: lowercase `[a-z][a-z0-9_-]{1,48}`.
3. Each `modules[].id`: lowercase `[a-z][a-z0-9_]{1,48}` — **same strings** used in host code.
4. List every **route prefix** the plan should gate (frontend) or **feature flag** name (backend).
5. Run validation: `python -m unittest tests.test_saassgate_manifest` after adding tests for your manifest if non-trivial.

**Register in portal / API:**

```http
POST /api/saassgate/apps/register
Content-Type: application/json
X-SaaSGate-Operator-Token: <SAASGATE_OPERATOR_TOKEN>

{ "load_builtin": "your_app_id", "git_repo_url": "https://github.com/org/repo" }
```

Or POST full `manifest` object in body (see `RegisterAppRequest` in `backend/app/api/saassgate.py`).

### 2. Plans and modules (operator / agent seed)

1. `POST /api/saassgate/bootstrap` (operator token required) seeds **all built-in apps** (`wizinvest`, `wizvault`). Custom apps: `POST /apps/register` then `PUT` plans.
2. For each plan:

```http
PUT /api/saassgate/apps/{app_code}/plans/{plan_code}
Content-Type: application/json

{
  "display_name": "Business",
  "price_inr": 4999,
  "billing_cycle": "monthly",
  "max_seats": 5,
  "module_ids": ["dashboard", "reports"],
  "is_public": true,
  "sort_order": 1
}
```

3. `module_ids` must exist in the app manifest.

### 3. Signup / BUY NOW (host marketing site)

1. Host landing page **BUY NOW** redirects to SaaSGate signup UI or calls API directly:

```http
POST /api/saassgate/signup
Content-Type: application/json

{
  "app_code": "your_app_id",
  "plan_code": "business",
  "company_name": "Acme Capital",
  "admin_email": "owner@acme.example",
  "admin_username": "admin"
}
```

2. **Response fields to use:** `slug`, `login_url`, `license_key`, `tenant_id`, `modules` (plan module list).
3. **Welcome email:** sent on successful signup when Brevo is live (`config/secrets/brevo.local.txt`, Docker mount `./config:/config:ro`) — see [email-integration.md](./email-integration.md). Check `GET /api/saassgate/email/status` (`configured`, `channel`). Set `SAASGATE_HOST_BASE_URL` (e.g. `http://127.0.0.1:8080`) for correct workspace links.
4. **Provisioning profile (current):** `shared_row` — creates row in `tenants` + `saassgate_provisions`; does **not** clone a separate database yet.

### 4. Runtime entitlements (host app — required for gating)

On each session or tenant switch (cache 5–15 minutes):

```http
GET /api/saassgate/entitlements?slug={customer_slug}
```

**Success response (use these fields):**

| Field | Use |
| --- | --- |
| `app_code` | Verify host app matches |
| `plan_code` / `plan_name` | Display in UI |
| `modules` | string[] — **allow list** for features/routes |
| `module_details` | Labels for UI |
| `tenant_id` | UUID string — bind to host DB `tenant_id` when enforced |
| `max_seats` | Future seat enforcement |
| `company_name` | Header/branding |

**403/404:** treat as inactive or unknown tenant; safe message only.

**Frontend pattern (React example):**

```javascript
const allowed = new Set(entitlements.modules || [])
// route guard
if (!allowed.has('autopilot_buy')) return <Navigate to="/upgrade" replace />
```

Map routes to `module_id` exactly as in manifest (see WizInvest: `frontend/src/App.jsx` routes ↔ `saassgate/apps/wizinvest.manifest.json`).

**Backend pattern (FastAPI example):**

- Dependency: resolve `slug` from host header/subdomain/path → fetch entitlements (or cache) → `require_module("autopilot_buy")`.
- Do not gate **platform-global** tables (e.g. shared market candles) unless product says so — see `docs/SAAS_TENANT_ID_IMPACT_ASSESSMENT.md`.

### 5. Tenant slug on host URL (host implements)

SaaSGate returns `login_url` like `http://127.0.0.1:8080/t/{slug}` — **host must implement** `/t/:slug` (or subdomain `{slug}.example.com`):

1. Persist `slug` in session/localStorage after login redirect.
2. Pass slug to entitlements API on load.
3. Optional: map `slug` → `tenant_id` for DB queries when in-app `tenant_id` enforcement is enabled.

**WizInvest status (branch `SaaSGate`):** implemented — `/t/:slug`, `/subscribe`, session slug + entitlements cache, `SaasGateRouteGuard`, nav filtered by plan. Legacy single-user mode when no slug is stored (all routes allowed).

### 6. In-app multi-tenancy (Phase 3 + 5 on `SaaSGate`)

SaaSGate provision creates a `tenants` record. WizInvest host wiring:

| Piece | Location |
| --- | --- |
| DDL (nullable `tenant_id`) | `backend/app/core/tenant_scope_schema.py` (startup) |
| Deploy data (seed + backfill + bootstrap) | `.\scripts\deploy-tenant-data.ps1` from repo root (Docker backend up) |
| Backfill default tenant | `python tenants/backfill_tenant_id.py` (after `tenants/seed_default_tenant.py`; verify with `tenants/verify_tenant_backfill.py`) |
| Request context | `TenantContextMiddleware` — headers below |
| Query scoping (pilot) | `GET/PUT /api/settings/*` via `apply_tenant_filter` |

**Request headers (host → API):**

| Header | When |
| --- | --- |
| `X-WizInvest-Tenant-Id` | UUID from `entitlements.tenant_id` (set in `sessionStorage` after subscribe) |
| `X-WizInvest-Tenant-Slug` | Optional; resolves provision → `tenant_id` |

If neither header is sent and default tenant exists (`skillmind-default`), APIs scope to that tenant (legacy MVP dataset).

**Scoped domains (Phase 5):** settings, holdings sync, portfolio analytics, GTT execution logs, Autopilot BUY (incl. audits), Zerodha GTT/holdings reads, Wealth Builder goal/plan/tranche, trader desk symbol lookup.

**Zerodha + candles (MVP):** per-tenant encrypted access tokens; deployment-wide Kite API key; shared `wizinvest_daily_candles` (platform-global). See [`docs/SAAS_TENANT_ISOLATION_ZERODHA_CANDLES.md`](./SAAS_TENANT_ISOLATION_ZERODHA_CANDLES.md).

### 7. Update this document

If you add endpoints, change request/response shapes, or new provisioning profiles, update **this file** and bump **Document revision** below.

---

## Manifest format

**File:** `saassgate/apps/{app_id}.manifest.json`  
**Schema:** `saassgate/manifest.schema.json`  
**Parser:** `backend/app/saassgate/manifest.py` (`normalize_manifest`, `load_manifest_file`)

```json
{
  "app_id": "your_app",
  "app_name": "Your App Display Name",
  "version": 1,
  "modules": [
    {
      "id": "feature_key",
      "label": "Human label",
      "routes": ["/optional/route/prefix"]
    }
  ]
}
```

**Rules:**

- At least one module; ids unique.
- `routes` are advisory for portal tree and agent documentation; enforcement uses `id` in code.

---

## SaaSGate API reference (control plane)

Base path: `/api/saassgate`  
Implementation: `backend/app/api/saassgate.py`

| Method | Path | Who calls | Purpose |
| --- | --- | --- | --- |
| POST | `/bootstrap` | Portal / dev | Seed all built-in apps + default plans |
| GET | `/apps` | Portal | List registered apps |
| POST | `/apps/register` | Portal / CI | Register app from manifest |
| GET | `/apps/{app_code}/module-tree` | Portal | Module tree for plan editor |
| GET | `/apps/{app_code}/plans` | Portal, host marketing | Public plans for BUY NOW |
| PUT | `/apps/{app_code}/plans/{plan_code}` | Portal | Upsert plan + module_ids |
| GET | `/billing/status` | Subscribe UI | `stripe_configured`, `flow` |
| POST | `/checkout/session` | Subscribe BUY NOW | Stripe Checkout URL or `direct` mode |
| POST | `/checkout/complete` | Stripe success redirect | Idempotent provision |
| POST | `/checkout/dev-complete` | Dev only (no Stripe) | Same as signup |
| POST | `/stripe/webhook` | Stripe | `checkout.session.completed` |
| POST | `/signup` | Host BUY NOW (direct) | Provision customer + license |
| GET | `/entitlements?slug=` | **Host app runtime** | Module allow list + tenant_id |
| GET | `/provisions` | Portal | Operator list of customers |

**Tables (ORM):** `backend/app/models/saassgate.py`  
**Startup DDL (dev):** `ensure_saassgate_schema()` in `backend/app/core/saassgate_schema.py`  
**Services:** `backend/app/saassgate/{manifest,provision,license,seed}.py`

---

## WizInvest reference (first host app)

| Item | Location |
| --- | --- |
| Manifest | `saassgate/apps/wizinvest.manifest.json` |
| Portal UI | `frontend/src/pages/saassgate/SaaSGatePortalPage.jsx` |
| Public subscribe (BUY NOW) | `frontend/src/pages/saassgate/SaasGateSubscribePage.jsx` → `/subscribe` |
| Tenant entry | `frontend/src/pages/saassgate/SaasGateTenantEntryPage.jsx` → `/t/:slug` |
| API client | `frontend/src/utils/saassgateApi.js` |
| Route → module map | `frontend/src/utils/saassgateRouteMap.js` |
| Entitlements context | `frontend/src/context/SaasGateEntitlementsContext.jsx` |
| Route guard | `frontend/src/components/SaasGateRouteGuard.jsx` |
| Nav + plan badge | `frontend/src/layouts/AppLayout.jsx` |
| App routes | `frontend/src/App.jsx` |
| Entitlements API | `GET /api/saassgate/entitlements?slug=` |

**Module IDs for WizInvest (contract):**  
`dashboard`, `portfolio_advisor`, `autopilot_sell`, `autopilot_buy`, `wealth_builder`, `ai_advisor`, `trader_desk`, `reports`

When adding a WizInvest feature behind a plan, add module id here **and** in manifest **and** gate route/API.

---

## Testing expectations for agents

| Test | Command |
| --- | --- |
| Manifest | `python -m unittest tests.test_saassgate_manifest` |
| Backend import | `python -c "import app.main"` |
| Frontend build | `npm run build` (if host UI changed) |

**Manual E2E:**

1. `POST /api/saassgate/bootstrap`
2. `POST /api/saassgate/signup` with test company
3. `GET /api/saassgate/entitlements?slug=...` returns expected `modules`

---

## Common mistakes (avoid)

- Using different strings for “same” module in manifest vs React route guard.
- Calling signup on every page load (provision once per customer).
- Caching entitlements forever (stale after plan change).
- Putting Zerodha/broker logic in SaaSGate API layer.
- Editing only portal UI without updating this doc when API contracts change.

---

## Document revision

| Revision | Date | Summary |
| --- | --- | --- |
| 1.5 | 2026-05-22 | Phase 8: WizVault second host app, multi-app bootstrap, `/partners`, `/h/{app}/{slug}` shell |
| 1.4 | 2026-05-22 | Phase 7: Stripe checkout, tenant replicate, welcome email, host SDK, E2E test doc |
| 1.3 | 2026-05-22 | Phase 5 complete: portfolio/GTT/WB/autopilot scoped; `tenant_data_access` helpers |
| 1.2 | 2026-05-22 | Phase 3/5: tenant_id columns, middleware, settings API scoping, tenant API headers |
| 1.1 | 2026-05-22 | WizInvest host wiring: `/subscribe`, `/t/:slug`, route guard, nav gating |
| 1.0 | 2026-05-22 | Initial agent integration guide (SaaSGate MVP: shared_row, entitlements API, wizinvest manifest) |

**When you change SaaSGate integration behavior:** add a row above and update affected sections in the same PR.
