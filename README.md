# SaaSGate

SaaSGate is a manifest-driven control plane that converts an existing application into a multi-tenant, SaaS-enabled product: app/module manifests, plan tiers & entitlements, tenant provisioning, operator portal, and Stripe billing.

> This repository was extracted from the WizInvest monorepo. It gathers all SaaSGate-related code preserving its original paths (`backend/app/saassgate`, `backend/app/api/saassgate.py`, `frontend/src/.../saassgate`, `saassgate/` manifests, `docs/`). It depends on shared host-app infrastructure and is not independently runnable as-is.

## Layout
- `backend/app/saassgate/` — provisioning, licensing, manifests, billing, email services
- `backend/app/api/saassgate.py` — control-plane REST API
- `backend/app/models/` — SaaSGate ORM models
- `frontend/src/` — operator portal, subscribe/entitlements UI, host SDK
- `saassgate/` — app manifests + JSON schema
- `docs/` — roadmap, integration guide, QA reports
- `backend/tests/` — E2E, manifest, auth, phase tests

## Documentation
Start with [docs/SAASGATE_README.md](docs/SAASGATE_README.md) and [docs/SaaSGate-Integration.md](docs/SaaSGate-Integration.md).
