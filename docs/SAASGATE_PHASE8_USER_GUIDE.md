# SaaSGate Phase 8 — mini user guide (multi-app / partner channel)

SaaSGate can sell **more than one product** from the same control plane. WizInvest is the primary host app; **WizVault** is the bundled second host app (learning vault & research).

---

## For customers (BUY NOW)

1. Open **Partner apps:** `http://127.0.0.1:5173/partners` (or your deployed host).
2. Pick **WizInvest** or **WizVault**, then **Subscribe**.
3. Choose a plan and enter company name + admin email.
4. After provision:
   - **WizInvest** → `/t/{your-slug}` → full trading dashboard (module-gated).
   - **WizVault** → `/h/wizvault/{your-slug}` → workspace home with module cards.

Direct links:

- WizInvest: `/subscribe?app=wizinvest`
- WizVault: `/subscribe?app=wizvault`

---

## For operators

1. Open **SaaSGate portal:** `/saassgate`.
2. Click **Refresh** (runs bootstrap for **all** built-in apps).
3. Use the **App** dropdown to switch between WizInvest and WizVault — view module trees and plans.
4. **Provision customer** creates a tenant for the selected app; copy **login URL** from the result.
5. **Recent provisions** lists `app_code`, slug, and login link.

---

## For developers adding a third app

1. Add `saassgate/apps/{app_id}.manifest.json`.
2. Register plans in `backend/app/saassgate/builtin_apps.py` (`BUILTIN_APP_SPECS`).
3. Run bootstrap or restart backend (startup may call schema ensure).
4. Optional: add a host shell route under `/h/{app_id}/:slug` or ship a separate frontend that calls `GET /api/saassgate/entitlements?slug=`.

See **`docs/SaaSGate-Integration.md`** for the full checklist.

---

## API quick reference

| Action | Endpoint |
| --- | --- |
| Seed all apps | `POST /api/saassgate/bootstrap` |
| Public product list | `GET /api/saassgate/apps/public-catalog` |
| Plans for one app | `GET /api/saassgate/apps/{app_code}/plans` |
| Signup | `POST /api/saassgate/signup` with `"app_code": "wizvault"` |
| Entitlements | `GET /api/saassgate/entitlements?slug={slug}` |

---

## One-time server setup

```bash
cd backend
python -c "from app.core.saassgate_schema import ensure_saassgate_schema; from app.core.tenant_scope_schema import ensure_tenant_scope_schema; ensure_saassgate_schema(); ensure_tenant_scope_schema()"
python tenants/seed_default_tenant.py
python tenants/backfill_tenant_id.py
```

Then restart backend and frontend.
