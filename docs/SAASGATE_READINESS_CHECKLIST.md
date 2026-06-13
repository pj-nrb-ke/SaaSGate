# SaaSGate Readiness & Hardening Checklist

Living checklist for getting SaaSGate (1) fully functional as a reusable plug-and-play
module and (2) hardened as the public-facing core that must not be the weak link.

Status keys: [ ] not started · [~] in progress · [x] done

---

## PART A — FUNCTIONAL / PLUG-AND-PLAY READINESS

### A1. De-couple from WizInvest (the blockers)
- [ ] Replace hardcoded tenant seeding (`tenant_replicate.py` creates investing-only
      `AutoPilotBuySetting`) with a per-app registered seeder hook.
- [ ] Move app + plan definitions out of Python (`builtin_apps.py`,
      `PRIMARY_HOST_APP="wizinvest"`) into config/manifest.
- [ ] Parameterize welcome email (`email_notify.py` hardcodes "WizInvest" / "Zerodha").
- [ ] Remove WizInvest URL bias (`/t/{slug}` primary vs `/h/{code}/{slug}` others).
- [ ] Frontend: drive routes/shell from manifest, not static `saassgateRouteMap.js`
      / per-app blocks in `App.jsx`; remove `hostAppCode` default of `'wizinvest'`.

### A2. Define the reusable boundary
- [ ] Extract `saasgate-core` (backend) = apps/plans/licenses/provisioning/entitlements.
- [ ] Extract host SDK (frontend) = entitlements + auth + guards, no route hardcoding.
- [ ] Define `AppConfig` adapter contract: seeders, email templates, URL prefix, branding,
      broker/feature names.

### A3. Tenant isolation (the unavoidable last mile)
- [ ] Ship documented tenant-scoping kit: middleware + query helper (`platform_scope.py`,
      `tenant_data_access.py`) so every host filters by `tenant_id` consistently.
- [ ] Tenant-scope broker/Zerodha tokens (`tenant_zerodha_store.py`) — currently global.
- [ ] Automated cross-tenant isolation tests as a CI gate (no leak between tenants).

### A4. Operational readiness
- [ ] Idempotent provisioning + clean failure/rollback on partial signup.
- [ ] Migrations versioned and reversible (Alembic) for the core tables.
- [ ] Health checks, structured logging, error monitoring on the public endpoints.
- [ ] Proof: onboard ONE non-investing app (WizAccountant) end-to-end as acceptance test.

---

## PART B — SECURITY HARDENING ("fortress" mode)

> SaaSGate is public-facing and the single point of failure. Treat every external input
> as hostile. Priority order: auth → input/abuse → isolation → secrets → monitoring.

### B1. Authentication & access control
- [ ] Replace single shared operator token (`operator_auth.py`) with real auth:
      per-user accounts, sessions/JWT with expiry, MFA for operators.
- [ ] Secret/token rotation + revocation; never log tokens or license keys.
- [ ] Role separation: operator (control plane) vs tenant user vs public — least privilege.
- [ ] Don't return the license key in the signup HTTP response; deliver out-of-band / one-time.

### B2. Input validation & abuse resistance (public endpoints)
- [ ] Rate limiting + throttling on signup/checkout/login (per IP + per email).
- [ ] Strict input validation on every public field (email, slug, app_code, plan_code).
- [ ] CAPTCHA / bot protection on signup.
- [ ] Slug generation collision-safe and non-enumerable; avoid sequential/guessable IDs.
- [ ] CORS locked to known origins; security headers (CSP, HSTS, X-Frame-Options).

### B3. Tenant isolation (data-leak prevention)
- [ ] Enforce `tenant_id` at the data layer, not just trust the host app.
- [ ] Deny-by-default: a missing tenant scope = reject, never "return all".
- [ ] Automated isolation tests in CI (see A3).

### B4. Billing & integration integrity
- [ ] Verify Stripe webhook signatures (already present — keep + test).
- [ ] Make webhook fulfillment idempotent; guard against replay.
- [ ] Validate amounts/plans server-side; never trust client-sent price/plan.

### B5. Secrets & supply chain
- [ ] All secrets from env/secret manager; none in code or git; confirm `.gitignore`.
- [ ] Secret scanning in CI (block commits with keys).
- [ ] Dependency vulnerability scanning (pip-audit / npm audit) in CI.

### B6. Monitoring, audit & response
- [ ] Audit log for ALL operator actions (bootstrap, provision, plan changes) with who/when.
- [ ] Alerting on anomalies: failed-auth spikes, signup bursts, webhook failures.
- [ ] Pen-test / security review before public launch; document incident response.

---

## PART C — E-COMMERCE / PLATFORM TIER (vendor self-service)

> Goal: SaaSGate as a platform where 3rd-party clients build a ready-made SaaS
> around their product, price their modules (multi-currency), and provision their
> own tenants. Adds a tier ABOVE tenants: Platform -> Vendor account -> App +
> priced modules/plans -> Tenants. Depends on Part A decoupling; the vendor-auth
> work IS the Part B operator-auth replacement.

- [ ] Client/vendor account tier: signup/login, ownership of apps/plans/modules/
      tenants; replaces shared operator token; scope all control-plane APIs.
- [ ] Module-level pricing + plan composition (a-la-carte module prices).
- [ ] Multi-currency + tax/GST (replace INR-hardcoded price_inr).
- [ ] Per-vendor payments via Stripe Connect (own payout account + platform fee).
- [ ] Self-service vendor console (manage manifest, modules, prices, tenants).

Note: already ~70% present at the OPERATOR level (SaasGatePlan + price, plan
update API, portal UI, Stripe checkout/webhooks). The new work is the vendor
tier, module pricing, multi-currency, and payment isolation.

### Two billing planes (do not conflate)
- Plane A — PLATFORM revenue: vendor pays US, **per active app / month**,
  unlimited modules + tenants (no metering), on OUR Stripe account. Non-payment
  -> dunning -> suspend app (gates its tenants).
- Plane B — VENDOR commerce: tenant pays vendor, vendor's own plans/prices,
  via the vendor's Stripe Connect account.

### Threat model at scale (multi-vendor)
Dominant new risk = untrusted vendor input (manifests, labels, routes, repo URLs,
prices). Treat as hostile: strict schema + quotas, sanitize rendered output (XSS),
block SSRF (git_repo_url) and path traversal (manifest_path). Plus deny-by-default
tenant+vendor isolation (Postgres RLS), vendor MFA, per-resource ownership checks,
rate limiting/WAF, audit + anomaly alerting, secret/dependency scanning in CI.

---

## How to make it a fortress (one-line principles)
1. Never trust input — validate, rate-limit, and bot-protect every public endpoint.
2. Real auth, not a shared secret — sessions, MFA, rotation, least privilege.
3. Deny-by-default tenant isolation enforced in code + proven by CI tests.
4. Secrets out of code; scanning in CI; verified/idempotent billing webhooks.
5. Log and alert on everything sensitive; assume breach and detect fast.
