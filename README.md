# SaaSGate

**SaaSGate is the front door, identity guardian, wallet, and distribution channel
for a family of business applications.** One account, one wallet, many apps —
pay for what you use.

Each application is a sovereign **cell** in a **honeycomb** owned by SaaSGate.
Apps subscribe to SaaSGate for identity (SSO), entitlement, and metering, and
exchange data through the **Data Bus**. **VisBI** proves the value back to the
customer.

> Primary domain: **saasgate.app** · This is a clean-slate, independent build.
> The binding design rules live in [docs/SAASGATE_CONSTITUTION.md](docs/SAASGATE_CONSTITUTION.md)
> — read it before changing architecture.

## Repository layout

```
backend/        FastAPI service (the SaaSGate platform)
  app/
    core/       config, shared infrastructure
    identity/   the Guardian — accounts, SSO/IdP, token issuance
    wallet/     credits ledger, top-up, pay-per-login metering
    catalog/    the honeycomb cells: registry + manifest schema
    databus/    event-driven inter-app data exchange (Article V)
    visbi/      cross-app + per-app BI / ROI engine (Article VI)
frontend/       the honeycomb launcher shell (React + Vite)
sdk/            the cell integration contract for apps
docs/           constitution, architecture, readiness checklist
```

## Quickstart (backend)

```bash
cd backend
python -m venv .venv && . .venv/Scripts/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
# health check: http://127.0.0.1:8000/health
pytest
```

## Status

Phase 0 — foundations. See the roadmap in the Constitution (Article IX).
