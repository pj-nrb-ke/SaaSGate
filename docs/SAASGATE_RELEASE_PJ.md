# SaaSGate release on `PJ` (deploy story)

**Release:** merge `SaaSGate` → `PJ`  
**Integration branch:** `PJ` (`origin/PJ`) — default for WizInvest development  
**Feature branch:** `SaaSGate` — retained for follow-up SaaSGate-only work; keep in sync via merge or cherry-pick

## What shipped on `PJ`

| Area | Summary |
| --- | --- |
| **SaaSGate control plane** | Apps, plans, signup, entitlements, operator portal (`/saassgate/login`) |
| **Customer paths** | `/subscribe`, `/t/{slug}`, `/partners`, WizVault shell `/h/wizvault/{slug}` |
| **Tenant data** | Nullable `tenant_id` DDL, default tenant seed, backfill script, runtime scoping (Phase 5) |
| **Billing** | Direct signup (dev) + Stripe checkout hooks (test/live keys in env) |
| **Wealth Builder** | Goal/plan/GTT journey, research, purchase charts, manual page refresh |
| **Email** | Brevo/SMTP welcome on provision (optional `config/secrets/brevo.local.txt`) |

**Safety (unchanged):** no auto place/cancel GTT; BUY/SELL still requires explicit confirm; no broker tokens in SaaSGate API responses.

## Pre-deploy checklist (any environment)

- [ ] PostgreSQL reachable from backend (`DATABASE_URL` or `DB_*` in `backend/.env`)
- [ ] `SAASGATE_OPERATOR_TOKEN` set in `backend/.env` (portal + bootstrap)
- [ ] Optional: `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `SAASGATE_HOST_BASE_URL` for paid checkout
- [ ] Optional: Brevo/SMTP for welcome email (`docs/email-integration.md`)
- [ ] Zerodha redirect URL matches nginx port (`8014` or `8080`) if using Kite OAuth

## Local deploy (`PJ` on Docker — Windows)

From repo root after `git checkout PJ` and `git pull origin PJ`:

```powershell
.\scripts\dev-refresh.ps1
.\scripts\deploy-tenant-data.ps1
```

| Step | Script / action | Purpose |
| --- | --- | --- |
| 1 | `dev-refresh.ps1` | Recreate/restart backend, frontend, nginx; health on `:8000`, UI on `:8080` |
| 2 | `deploy-tenant-data.ps1` | Schema ensure, default tenant, `tenant_id` backfill, SaaSGate bootstrap |
| 3 | Browser | Hard refresh (Ctrl+F5) |

**Smoke URLs (local):**

| Check | URL |
| --- | --- |
| API health | http://127.0.0.1:8000/api/health |
| Operator login | http://127.0.0.1:8080/saassgate/login |
| Operator portal | http://127.0.0.1:8080/saassgate |
| Public subscribe | http://127.0.0.1:8080/subscribe |
| Partners | http://127.0.0.1:8080/partners |
| Legacy MVP (no slug) | http://127.0.0.1:8080/ — all routes when no tenant slug in session |

**Automated tests (optional, from `backend/`):**

```powershell
$env:SAASGATE_OPERATOR_TOKEN = "<same as backend/.env>"
python -m unittest tests.test_saassgate_operator_auth tests.test_saassgate_phase8 tests.test_saassgate_e2e_integration -q
python -c "import app.main"
cd ..\frontend; npm run build
```

Operator token for tests must match `backend/.env`; do not commit `.env`.

## Staging / VPS deploy (when a WizInvest host exists)

No WizInvest VPS script is checked in yet. Use this sequence on the server (adapt paths/service names):

1. `git fetch && git checkout PJ && git pull origin PJ`
2. Install deps / rebuild images: `docker compose build` (or project-specific build)
3. Update `backend/.env` on server (operator token, DB, Stripe, Brevo) — **never commit**
4. `docker compose up -d` (or restart `systemctl` units)
5. Run deploy data inside backend container:
   ```bash
   docker compose exec -T backend python tenants/seed_default_tenant.py
   docker compose exec -T backend python tenants/backfill_tenant_id.py
   docker compose exec -T backend python tenants/verify_tenant_backfill.py
   # bootstrap requires operator token in container env:
   curl -s -X POST -H "X-SaaSGate-Operator-Token: $SAASGATE_OPERATOR_TOKEN" \
     http://127.0.0.1:8000/api/saassgate/bootstrap
   ```
6. Smoke: `/api/health`, `/subscribe`, `/saassgate/login`

See `docs/PARALLEL-AGENT-NOTE.md` for SSH/git conventions used on other pj-nrb-ke projects.

## Post-deploy verification

| # | Test | Pass criteria |
| --- | --- | --- |
| 1 | `verify_tenant_backfill.py` | Exit 0, no NULL `tenant_id` on owned tables |
| 2 | Operator bootstrap | `POST /api/saassgate/bootstrap` → 200 with valid token; 401 without |
| 3 | Subscribe | Business plan BUY NOW → provision + redirect `/t/{slug}` |
| 4 | Entitlements | `GET /api/saassgate/entitlements?slug=…` modules match plan |
| 5 | MVP mode | Home/autopilot work with **no** slug (legacy single-user) |
| 6 | GTT safety | Place/cancel still requires explicit UI confirm |

Full checklist: [`docs/SAASGATE_E2E_TEST.md`](./SAASGATE_E2E_TEST.md)

## Rollback

If `PJ` must be reverted after a bad deploy:

```bash
git checkout PJ
git reset --hard <pre-merge-commit>   # e.g. 7a0ba77 before SaaSGate merge
git push origin PJ                    # coordinate with team; avoid force on shared branches unless agreed
```

Database: SaaSGate tables and `tenant_id` columns are additive; rollback is primarily **code**. Restoring pre-tenant data snapshots only if a bad backfill was applied (rare on idempotent re-run).

## Agent references

| Doc | Use |
| --- | --- |
| [`docs/SAASGATE_README.md`](./SAASGATE_README.md) | Operator quick start |
| [`docs/SaaSGate-Integration.md`](./SaaSGate-Integration.md) | Host app integration |
| [`docs/SAASGATE_UNIFIED_ROADMAP.md`](./SAASGATE_UNIFIED_ROADMAP.md) | Phase status |
| [`scripts/deploy-tenant-data.ps1`](../scripts/deploy-tenant-data.ps1) | Idempotent data deploy |

## Release log

| Date | Action |
| --- | --- |
| 2026-05-29 | Fast-forward merge `SaaSGate` → `PJ`; deploy data run on local Docker; release doc added |
| 2026-05-29 | Product sign-off E2E on target env (`:8000` / `:8080`) — see [`SAASGATE_PRODUCT_SIGNOFF.md`](./SAASGATE_PRODUCT_SIGNOFF.md) |
| 2026-05-29 | Brevo SMTP live in Docker (`config:/config` mount); welcome emails `sent via Brevo` |
