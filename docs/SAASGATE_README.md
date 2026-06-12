# SaaSGate

SaaSGate is the WizInvest **control plane** for turning manifest-backed apps into multi-tenant SaaS products.

**Agent integration (required reading):** [`docs/SaaSGate-Integration.md`](./SaaSGate-Integration.md) — keep this updated when APIs or integration steps change.

## Quick start (dev)

1. Set **`SAASGATE_OPERATOR_TOKEN`** in `backend/.env` (see `backend/.env.example`), then restart the backend.
2. Open **http://127.0.0.1:8080/saassgate/login** — enter the same token to sign in.
3. Open **http://127.0.0.1:8080/saassgate** and click **Refresh** — runs bootstrap (WizInvest + WizVault apps and default plans).

**Docker:** `docker-compose.yml` mounts `./saassgate` into the backend container so `POST /api/saassgate/bootstrap` can read `saassgate/apps/*.manifest.json`. Without that mount (or a rebuilt image that includes `saassgate/`), bootstrap returns *Bootstrap failed.*

4. Use **Provision customer** to simulate tenant creation (operator API only).
5. Public subscribe: **http://127.0.0.1:5173/subscribe** (BUY NOW; no operator token). Partner catalog: **/partners**.
6. Full E2E checklist: [`docs/SAASGATE_E2E_TEST.md`](./SAASGATE_E2E_TEST.md).
7. Resolve entitlements: `GET /api/saassgate/entitlements?slug={slug}`

## Operator security

| Surface | Auth |
| --- | --- |
| `/saassgate` portal | `SAASGATE_OPERATOR_TOKEN` via `/saassgate/login` |
| Operator APIs | Header `X-SaaSGate-Operator-Token` |
| `/subscribe`, entitlements, public plans | Public (customer-facing) |

## Key paths

| Path | Purpose |
| --- | --- |
| `saassgate/apps/*.manifest.json` | Per-app module catalog |
| `backend/app/api/saassgate.py` | REST API |
| `backend/app/saassgate/` | Manifest, provision, license services |
| `frontend/src/pages/saassgate/` | Operator portal + subscribe UI |
| `frontend/src/sdk/saassgateHostSdk.js` | Host SDK (entitlements + headers) |
| `docs/SAASGATE_E2E_TEST.md` | Full-flow test guide |

## Branch

**Integration / deploy:** **`PJ`** (`origin/PJ`) — SaaSGate merged 2026-05-29; see [`docs/SAASGATE_RELEASE_PJ.md`](./SAASGATE_RELEASE_PJ.md).  
**Feature branch:** **`SaaSGate`** for follow-up control-plane work.

See `docs/SAASGATE_UNIFIED_ROADMAP.md` for the full phased plan.
