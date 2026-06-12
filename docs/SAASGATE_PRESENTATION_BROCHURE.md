# SaaSGate — Presentation & Brochure Guide

**Audience:** Product owners, sales, partners, investors  
**Purpose:** Source material for slides, one-pagers, and customer-facing brochures  
**Status:** Production-ready on branch **`PJ`** (merged 2026-05-29)  
**Last updated:** 2026-05-29

---

## Elevator pitch (30 seconds)

**SaaSGate** is the monetization and control plane for WizInvest’s product family. It turns manifest-backed applications into **multi-tenant SaaS products** with plans, licenses, customer signup, and runtime feature gating — while keeping **broker safety** in the host apps (no auto-trading, explicit order confirmation).

One control plane. Multiple products. Tenant-isolated data. Plan-based entitlements.

---

## What is SaaSGate?

| Term | Meaning |
| --- | --- |
| **SaaSGate** | Control plane: portal, plans, provisioning, licenses, entitlements API |
| **Host app** | The product customers use (e.g. WizInvest, WizVault) |
| **Manifest** | JSON catalog of modules/features per app (`saassgate/apps/*.manifest.json`) |
| **Plan** | Priced SKU with a set of allowed `module_id`s |
| **Provision** | Creating a tenant + license when a customer subscribes |
| **Slug** | Customer workspace identifier (e.g. `acme-capital`) |
| **Entitlements** | Runtime allow-list of modules for a slug/plan |

SaaSGate does **not** replace the host app. It **governs who gets what** and **creates the tenant record**; the host app enforces access and runs domain logic (portfolio, GTT, learning vault, etc.).

---

## Key features

### Control plane & operator tools

- **Operator portal** at `/saassgate` — bootstrap apps, view module trees, manage plans, list provisions
- **Operator security** — token-based login (`/saassgate/login`); protected bootstrap and internal APIs
- **Multi-app bootstrap** — one action seeds all built-in apps and default plans
- **App registration** — register new host apps from manifest JSON
- **Plan editor** — map modules to plans (Lite / Business / Corporate, etc.)
- **Provision customer** — operator-driven test/prod tenant creation
- **Recent provisions list** — slug, app, plan, login URL

### Customer-facing monetization

- **Public subscribe** (`/subscribe`) — BUY NOW flow with plan picker
- **Partner catalog** (`/partners`) — choose WizInvest or WizVault, then subscribe
- **Direct signup** — instant provision when Stripe is not configured (dev / B2B)
- **Stripe checkout** — optional paid checkout + webhook fulfillment (test/live keys)
- **Welcome email** — Brevo/SMTP on successful provision (configurable)
- **Corporate profile** — dedicated DB schema option for enterprise tier

### Runtime integration (host apps)

- **Entitlements API** — `GET /api/saassgate/entitlements?slug=` returns plan, modules, `tenant_id`
- **Route guards** — hide/disable UI routes not in the customer’s plan
- **Tenant headers** — `X-WizInvest-Tenant-Id` / `X-WizInvest-Tenant-Slug` on API calls
- **Tenant-scoped data** — holdings, settings, GTT logs, Wealth Builder, learning vault, etc.
- **Host SDK** — frontend helpers for entitlements and headers (`saassgateHostSdk.js`)

### Multi-product channel

- **WizInvest** — primary trading & portfolio host (`/t/{slug}`)
- **WizVault** — learning & research workspace (`/h/wizvault/{slug}`)
- **Public catalog API** — list sellable apps for marketing sites
- **Per-app login paths** — WizInvest vs partner apps

### Safety & compliance posture

- SaaSGate **never** places, modifies, or cancels broker orders or GTTs
- Host apps retain **explicit user confirmation** for BUY/SELL/GTT
- No broker tokens, API secrets, or raw license internals in customer-facing API responses
- AI Advisor remains **advisory only**

---

## Architecture

### Three layers

```text
┌─────────────────────────────────────────────────────────────┐
│  SaaSGate (control plane)                                    │
│  Portal · Plans · Signup · Licenses · Entitlements API     │
└──────────────────────────┬──────────────────────────────────┘
                           │ slug, tenant_id, modules
┌──────────────────────────▼──────────────────────────────────┐
│  SaaS kit (tenant foundation)                                │
│  tenants · tenant_id columns · middleware · scoping helpers  │
└──────────────────────────┬──────────────────────────────────┘
                           │ scoped queries
┌──────────────────────────▼──────────────────────────────────┐
│  Host app (domain)                                           │
│  WizInvest · WizVault · future apps                          │
│  UI · API · Zerodha · reports · learning vault · AI          │
└─────────────────────────────────────────────────────────────┘
```

### Component map

| Layer | Responsibility | Key locations |
| --- | --- | --- |
| **Manifests** | Module catalog per app | `saassgate/apps/*.manifest.json` |
| **SaaSGate API** | REST control plane | `backend/app/api/saassgate.py` |
| **Services** | Provision, license, billing, email | `backend/app/saassgate/` |
| **Database** | Apps, plans, provisions, tenants | PostgreSQL (`saassgate_*`, `tenants`) |
| **Operator UI** | Portal, login, subscribe | `frontend/src/pages/saassgate/` |
| **Host integration** | Guards, headers, entitlements | `SaasGateRouteGuard`, `tenantApiHeaders.js` |
| **Tenant middleware** | Resolve tenant from headers/slug | `TenantContextMiddleware` |

### Data flow (customer subscribe → workspace)

```mermaid
sequenceDiagram
  participant C as Customer
  participant S as Subscribe UI
  participant SG as SaaSGate API
  participant DB as PostgreSQL
  participant H as Host app

  C->>S: Choose app + plan + company
  S->>SG: POST /signup or Stripe checkout
  SG->>DB: Create tenant + provision + license
  SG-->>S: slug, login_url, modules, tenant_id
  S->>C: Redirect to /t/{slug} or /h/{app}/{slug}
  C->>H: Open workspace
  H->>SG: GET /entitlements?slug=
  SG-->>H: modules, plan, tenant_id
  H->>H: Gate routes + send tenant headers to API
```

### Tenant isolation model

| Data type | Scope | Notes |
| --- | --- | --- |
| Holdings, settings, GTT logs | Per tenant | Filtered via `tenant_id` when scope active |
| Wealth Builder, Autopilot BUY | Per tenant | Same |
| Learning vault sources | Per tenant | WizVault library |
| Zerodha access token | Per tenant (encrypted) | Shared Kite API key per deployment (MVP) |
| Daily OHLC candles | Platform-global | Shared market reference data |
| SaaSGate control tables | Platform-global | Not tenant-owned |

---

## Working methodology

### How a new host app is onboarded

1. **Define manifest** — list modules (`module_id`) and route prefixes
2. **Register app** — operator portal or `POST /apps/register`
3. **Create plans** — price + `module_ids` per SKU
4. **Bootstrap** — seed apps and plans (`POST /bootstrap`)
5. **Wire host UI** — entitlements fetch, route guard, tenant headers
6. **Wire host API** — tenant scoping on owned tables
7. **Test E2E** — signup → entitlements → gated routes
8. **Document** — update `docs/SaaSGate-Integration.md`

**Design principle:** ~80% shared SaaSGate mechanics, ~20% per-app wiring (routes, domain tables, safety rules).

### Operator workflow (day-to-day)

1. Sign in at **`/saassgate/login`** (operator token)
2. Open **`/saassgate`** portal
3. Click **Refresh** → bootstrap (idempotent)
4. Select app (WizInvest / WizVault) → review module tree and plans
5. **Provision customer** for demos or manual B2B onboarding
6. Copy **login URL** from result → send to customer
7. Monitor **Recent provisions**

### Customer workflow (self-serve)

1. Visit **`/partners`** or **`/subscribe?app=wizinvest`**
2. Pick product and plan (Lite / Business / Corporate, etc.)
3. Enter company name, admin email, username
4. **BUY NOW** → tenant provisioned
5. Redirect to workspace:
   - WizInvest → **`/t/{slug}`** → dashboard
   - WizVault → **`/h/wizvault/{slug}`** → workspace home
6. UI shows only modules included in plan; upgrade message on blocked routes
7. Optional welcome email with workspace link

### Developer / deploy workflow

```powershell
# From repo root (branch PJ)
git checkout PJ
git pull origin PJ
.\scripts\dev-refresh.ps1
.\scripts\deploy-tenant-data.ps1
```

| Step | Purpose |
| --- | --- |
| `dev-refresh.ps1` | Restart Docker stack (API :8000, UI :8080) |
| `deploy-tenant-data.ps1` | Schema, default tenant, backfill, bootstrap |

**Sign-off script:** `.\scripts\run-saassgate-signoff.ps1` (21 automated checks, PASS on target env)

---

## Products & plans (brochure-ready)

### WizInvest — Intelligent portfolio & GTT workspace

**Tagline:** Portfolio intelligence, Autopilot BUY/SELL, Wealth Builder, and reports — with safety-first broker integration.

| Plan | Price (INR/mo) | Modules |
| --- | ---: | --- |
| **Lite** | ₹999 | Dashboard, Portfolio Advisor, Reports |
| **Business** | ₹4,999 | Lite + Autopilot BUY, Wealth Builder |
| **Corporate** | ₹14,999 | Business + Autopilot SELL, AI Advisor, Trader Desk |

**Entry URL:** `/subscribe?app=wizinvest` → `/t/{slug}`

**Module highlights:**

| Module | Customer value |
| --- | --- |
| Dashboard | Portfolio overview and activity |
| Portfolio Advisor | Holdings analytics and guidance |
| Autopilot BUY | Systematic buy-side GTT workflow (confirm required) |
| Autopilot SELL | Sell-side automation (Corporate) |
| Wealth Builder | Goal-based SIP / tranche planning |
| AI Advisor | Informational AI desk (no order placement) |
| Trader Desk | Learning vault, TraderView Advance |
| Reports | Daily activity, profit journey, GTT inventory |

---

### WizVault — Learning & research workspace

**Tagline:** Store playbooks, research notes, and watchlists — advisory-only, no broker execution.

| Plan | Price (INR/mo) | Modules |
| --- | ---: | --- |
| **Starter** | ₹499 | Workspace home, Learning library |
| **Professional** | ₹1,999 | Starter + Research hub, Watchlists |
| **Enterprise** | ₹7,999 | Professional + Knowledge exports (CSV) |

**Entry URL:** `/subscribe?app=wizvault` → `/h/wizvault/{slug}`

**Module highlights:**

| Module | Customer value |
| --- | --- |
| Workspace home | Plan-aware module hub |
| Learning library | Sources, notes, tags, secure attachments |
| Research hub | Thematic lanes + Nifty 100 universe slice |
| Watchlists | Tenant-scoped symbol lists |
| Knowledge exports | CSV export of library metadata |

---

## Security model

| Surface | Who | Authentication |
| --- | --- | --- |
| Operator portal `/saassgate` | Internal ops | `SAASGATE_OPERATOR_TOKEN` via login |
| Operator APIs (bootstrap, provisions, plan edit) | Portal / CI | Header `X-SaaSGate-Operator-Token` |
| Public subscribe, entitlements, public plans | Customers | Open (no operator token) |
| Host app APIs | Tenant users | Tenant headers from entitlements session |

**Rules for brochures:**

- “Bank-grade discipline on broker actions — every GTT requires explicit confirmation.”
- “Tenant data isolation for portfolio, settings, and vault content.”
- “No trading credentials exposed through SaaSGate APIs.”

---

## Billing modes

| Mode | When | Customer experience |
| --- | --- | --- |
| **Direct signup** | Stripe not configured (dev, pilot B2B) | Instant provision on BUY NOW |
| **Stripe checkout** | Live/test Stripe keys configured | Pay → webhook → provision |
| **Operator provision** | Sales-assisted | Portal creates tenant without public checkout |

Check active mode: `GET /api/saassgate/billing/status`

---

## Technology stack (for technical slides)

| Area | Stack |
| --- | --- |
| Backend | Python, FastAPI, SQLAlchemy, PostgreSQL |
| Frontend | React, Vite, Tailwind-style UI |
| Deploy | Docker Compose, nginx reverse proxy |
| Email | Brevo API or SMTP (`config/secrets/brevo.local.txt`) |
| Payments | Stripe Checkout + webhooks (optional) |
| Broker | Zerodha Kite (host app only; not SaaSGate) |

---

## Implementation status (phases)

| Phase | Focus | Status |
| --- | --- | --- |
| 0 | Governance, safety rules | Done |
| 1 | WizInvest manifest | Done |
| 2 | License API contract | Done |
| 3 | `tenant_id` columns + backfill | Done |
| 4 | SaaSGate MVP (portal, signup, entitlements) | Done |
| 5 | Runtime enforcement in WizInvest | Done |
| 6 | BUY NOW + slug + UI gating | Done |
| 7 | Stripe, tenant replicate, welcome email, SDK | Done |
| 8 | Second host app (WizVault) | Done |
| — | WizVault full product (modules + API) | Done |
| — | Operator security | Done |
| — | Brevo/SMTP live welcome email | Done |
| — | Zerodha per-tenant token isolation | Done |

**Product sign-off:** PASS — 21/21 automated checks on `:8000` / `:8080` (see `docs/SAASGATE_PRODUCT_SIGNOFF.md`)

---

## Brochure copy blocks (ready to paste)

### Headline options

- **One gate. Many products. Plan-perfect access.**
- **From single-user tool to multi-tenant SaaS — without rewriting your app.**
- **Sell WizInvest and WizVault from one control plane.**

### Value bullets (B2B)

- Multi-tenant SaaS from a single deployment
- Plan-based feature gating — upsell paths built in
- Operator portal for provisioning and plan management
- Stripe-ready billing with dev/direct fallback
- Tenant-isolated portfolio and vault data
- Safety-first: no auto-trading through the control plane
- Second product (WizVault) proves the partner channel model

### Value bullets (end customers)

- Subscribe in minutes — workspace link by email
- Pay only for the modules you need
- Clear upgrade path when you outgrow Lite/Starter
- Corporate tier for full desk + AI + dedicated schema option

### Differentiators vs “just multi-user login”

| Typical multi-user | SaaSGate |
| --- | --- |
| One product, one price | Multiple apps, multiple plan SKUs |
| Feature flags in code only | Manifest + portal + entitlements API |
| Manual onboarding | Self-serve BUY NOW + operator provision |
| Ad-hoc tenant IDs | Provision creates tenant + license + slug |
| Trading UI mixed with billing | Clean separation: control plane vs host app |

---

## Customer URLs (reference)

| Audience | URL | Purpose |
| --- | --- | --- |
| Public | `/partners` | Product picker |
| Public | `/subscribe` | WizInvest subscribe (default) |
| Public | `/subscribe?app=wizvault` | WizVault subscribe |
| Customer | `/t/{slug}` | WizInvest workspace entry |
| Customer | `/h/wizvault/{slug}` | WizVault workspace |
| Operator | `/saassgate/login` | Operator sign-in |
| Operator | `/saassgate` | Control plane portal |

Local dev: UI **http://127.0.0.1:8080**, API **http://127.0.0.1:8000**

---

## API quick reference (for appendix slides)

| Action | Method | Path |
| --- | --- | --- |
| Bootstrap all apps | POST | `/api/saassgate/bootstrap` |
| Public product catalog | GET | `/api/saassgate/apps/public-catalog` |
| Plans for an app | GET | `/api/saassgate/apps/{app_code}/plans` |
| Customer signup | POST | `/api/saassgate/signup` |
| Runtime entitlements | GET | `/api/saassgate/entitlements?slug=` |
| Billing mode | GET | `/api/saassgate/billing/status` |
| Email status | GET | `/api/saassgate/email/status` |
| Stripe checkout | POST | `/api/saassgate/checkout/session` |

Full contract: `docs/SaaSGate-Integration.md`

---

## Suggested slide deck outline (12 slides)

1. **Title** — SaaSGate: Multi-tenant monetization for WizInvest
2. **Problem** — Single-user MVP → scalable B2B SaaS
3. **Solution** — Control plane + host apps
4. **Architecture** — Three-layer diagram (this doc)
5. **Customer journey** — Subscribe → slug → gated workspace
6. **WizInvest plans** — Lite / Business / Corporate table
7. **WizVault plans** — Starter / Professional / Enterprise
8. **Safety** — No auto-trading; explicit GTT confirm
9. **Tenant isolation** — What is scoped vs shared
10. **Operator portal** — Bootstrap, provision, monitor
11. **Status** — Phases complete, sign-off PASS
12. **Next steps** — Live Stripe, VPS deploy, partner onboarding

---

## FAQ (presentation Q&A)

**Q: Does SaaSGate execute trades?**  
A: No. Only host apps talk to Zerodha; every GTT still requires explicit user confirmation.

**Q: Can we sell more products later?**  
A: Yes. Add a manifest, register the app, define plans, bootstrap. WizVault is the reference second app.

**Q: Is data isolated between customers?**  
A: Yes for tenant-owned domains (holdings, settings, vault, etc.). Shared market candles are platform-global by design.

**Q: Do we need Stripe on day one?**  
A: No. Direct signup provisions tenants immediately; Stripe can be enabled when ready.

**Q: What about legacy single-user mode?**  
A: WizInvest still works without a slug (all routes) for the default tenant / MVP path.

**Q: Where do secrets live?**  
A: Operator token, Stripe keys, Brevo, Zerodha — in server env / gitignored config files, never in API responses.

---

## Related documentation

| Document | Use when |
| --- | --- |
| [`SAASGATE_README.md`](./SAASGATE_README.md) | Operator quick start |
| [`SaaSGate-Integration.md`](./SaaSGate-Integration.md) | Technical integration guide |
| [`SAASGATE_UNIFIED_ROADMAP.md`](./SAASGATE_UNIFIED_ROADMAP.md) | Phase history and status |
| [`SAASGATE_RELEASE_PJ.md`](./SAASGATE_RELEASE_PJ.md) | Deploy checklist |
| [`SAASGATE_PRODUCT_SIGNOFF.md`](./SAASGATE_PRODUCT_SIGNOFF.md) | E2E validation results |
| [`SAASGATE_PHASE8_USER_GUIDE.md`](./SAASGATE_PHASE8_USER_GUIDE.md) | Multi-app / partners |
| [`WIZVAULT_PRODUCT.md`](./WIZVAULT_PRODUCT.md) | WizVault module detail |
| [`SAAS_TENANT_ISOLATION_ZERODHA_CANDLES.md`](./SAAS_TENANT_ISOLATION_ZERODHA_CANDLES.md) | Broker token isolation |
| [`email-integration.md`](./email-integration.md) | Welcome email setup |

---

## Document maintenance

Update this file when:

- New host apps or plans are added
- Pricing changes
- Major architecture or safety rules change
- New customer/operator URLs are introduced

**Owner:** Product / platform team  
**Technical source of truth:** `docs/SaaSGate-Integration.md`
