# SaaSGate end-to-end test flow (Phase 7)

Use this checklist to test the full monetization path on branch **`SaaSGate`**.

## Prerequisites

1. Backend running (e.g. port **8014**).
2. Frontend running (e.g. Vite **5173**) or UI on **8080** with proxy.
3. PostgreSQL with SaaSGate + tenant tables (startup runs `ensure_saassgate_schema` + `ensure_tenant_scope_schema`).
4. One-time deploy data (schema + default tenant + backfill + SaaSGate bootstrap):

```powershell
# From repo root (Docker backend running):
.\scripts\deploy-tenant-data.ps1
```

Manual equivalent:

```bash
cd backend
python tenants/seed_default_tenant.py
python tenants/backfill_tenant_id.py
python tenants/verify_tenant_backfill.py
```

## Mode A — Dev (no Stripe)

Leave `STRIPE_SECRET_KEY` unset.

| Step | Action | Expected |
| --- | --- | --- |
| 1 | Open `/subscribe` | Plans load; banner says **direct provision** |
| 2 | Pick **Business**, fill company/email, **Buy now** | Provision succeeds; redirect `/t/{slug}` |
| 3 | Dashboard | Nav shows plan badge; modules per Business plan |
| 4 | Open disallowed route (e.g. Corporate-only module on Lite) | Upgrade message if plan excludes module |
| 5 | `/saassgate` portal | New provision in list |
| 6 | Backend logs / inbox | Welcome email **sent via Brevo** when `GET /api/saassgate/email/status` shows `configured: true` |

Optional SMTP in `backend/.env`:

```env
SAASGATE_SMTP_HOST=smtp.example.com
SAASGATE_SMTP_PORT=587
SAASGATE_SMTP_FROM=saas@example.com
SAASGATE_SMTP_USER=...
SAASGATE_SMTP_PASSWORD=...
SAASGATE_HOST_BASE_URL=http://127.0.0.1:5173
```

## Mode B — Stripe test mode

Set in `backend/.env`:

```env
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
SAASGATE_HOST_BASE_URL=http://127.0.0.1:5173
```

| Step | Action | Expected |
| --- | --- | --- |
| 1 | `POST /api/saassgate/bootstrap` or open subscribe page | Plans seeded |
| 2 | `/subscribe` → **Buy now** | Redirect to **Stripe Checkout** |
| 3 | Pay with test card `4242 4242 4242 4242` | Redirect `/subscribe/success?session_id=...` |
| 4 | Success page | Provisioning → redirect `/t/{slug}` |
| 5 | Stripe CLI webhook (optional) | `stripe listen --forward-to localhost:8014/api/saassgate/stripe/webhook` |

## Corporate plan (dedicated schema)

Subscribe with plan **Corporate**:

- `provision_profile` = `dedicated_schema`
- PostgreSQL schema `saas_{slug}` created (metadata on provision)
- Tenant rows still scoped by `tenant_id` in shared tables

## API smoke

```http
GET  /api/saassgate/billing/status
POST /api/saassgate/checkout/session
POST /api/saassgate/checkout/complete?session_id=cs_test_...
GET  /api/saassgate/entitlements?slug=your-slug
```

## Host SDK

```javascript
import { activateTenantSlug, getTenantApiHeaders } from './sdk/saassgateHostSdk'
await activateTenantSlug('acme-corp')
// fetch(..., { headers: getTenantApiHeaders() })
```

## Product sign-off (automated)

On branch **`PJ`**, against local Docker (`http://127.0.0.1:8000` API, `http://127.0.0.1:8080` UI):

```powershell
.\scripts\run-saassgate-signoff.ps1
```

Report: [`docs/SAASGATE_PRODUCT_SIGNOFF.md`](./SAASGATE_PRODUCT_SIGNOFF.md)

## Safety

- No broker tokens in entitlements JSON; `license_key` is returned for host binding (not shown on customer nav).
- GTT placement still requires explicit user confirmation in WizInvest.
