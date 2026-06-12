# SaaSGate Unified Roadmap

SaaSGate is the monetizable control plane that turns any manifest-backed app into a multi-tenant SaaS product. WizInvest is the first reference app.

**Agent integration guide (maintain alongside code):** [`docs/SaaSGate-Integration.md`](./SaaSGate-Integration.md)

## Layers

| Layer | Responsibility |
| --- | --- |
| **SaaSGate** | Portal, plans, licenses, provisioning, slug, signup |
| **SaaS kit** | Tenant, membership, RBAC, registry (see `docs/SAAS_*`) |
| **Host app** | Domain logic + runtime entitlement checks |

## Phases (execution order)

| Phase | Focus | Monetization |
| --- | --- | --- |
| **0** | Governance, branch `SaaSGate`, safety rules | — |
| **1** | WizInvest stability + `saassgate.manifest.json` | Manual B2B |
| **2** | SaaSGate PRD + License API contract | SKU design |
| **3** | WizInvest `tenant_id` backfill | Enterprise prep |
| **4** | **SaaSGate MVP** (this branch): apps, plans, signup, entitlements API | Beta billing |
| **5** | WizInvest runtime enforcement | Hosted tiers |
| **6** | BUY NOW → SaaSGate → WizInvest slug | First MRR |
| **7** | Stripe, DB-per-tenant, SDK | Platform GA |
| **8** | Second host app | Partner channel |

## Status snapshot (merged to `PJ`, 2026-05-29)

**Deploy story:** [`docs/SAASGATE_RELEASE_PJ.md`](./SAASGATE_RELEASE_PJ.md)  
**Local release script:** `scripts/release-pj-local.ps1`

## Status snapshot (feature branch `SaaSGate`)

| Phase | Status |
| --- | --- |
| 4 SaaSGate MVP | Done (portal, signup, entitlements) |
| 6 BUY NOW + slug + UI gating | Done |
| 3 `tenant_id` columns + backfill script | Done (DDL + script; run backfill on deploy) |
| 5 Runtime enforcement | Done (portfolio, GTT, WB, autopilot, settings; broker token still global) |
| 7 Stripe / DB-per-tenant / SDK | Done — see `docs/SAASGATE_E2E_TEST.md` |
| 8 Second host app (WizVault) | Done — see `docs/SAASGATE_PHASE8_TEST_REPORT.md` |
| WizVault full product | Done — see `docs/WIZVAULT_PRODUCT.md` |

## WizVault product (on `PJ`)

- Host layout `/h/wizvault/{slug}` with module nav and entitlement guard
- Learning library (tenant-scoped), research lanes, watchlists, CSV export
- Manifest routes updated to match live paths

## Phase 8 deliverables (on `SaaSGate`)

- Second built-in manifest: `saassgate/apps/wizvault.manifest.json`
- Multi-app bootstrap (`wizinvest` + `wizvault` plans)
- Per-app login paths: WizInvest `/t/{slug}`, partner apps `/h/{app}/{slug}`
- Public catalog API: `GET /api/saassgate/apps/public-catalog`
- Partner picker UI: `/partners`, subscribe `?app=wizvault`
- Reference host shell: `/h/wizvault/{slug}` (entitlement-gated module cards)

## Phase 4 deliverables (on `SaaSGate`)

- Operator portal UI at `/saassgate`
- REST API under `/api/saassgate/*`
- App registration, plan ↔ module mapping, public signup stub
- Entitlements endpoint for host apps (`GET /api/saassgate/entitlements?slug=`)
- WizInvest manifest at `saassgate/apps/wizinvest.manifest.json`

## Non-negotiables

- SaaSGate never places or cancels broker orders.
- Host apps keep explicit GTT confirm flows.
- No secrets in API responses or logs.
