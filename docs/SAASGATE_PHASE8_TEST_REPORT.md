# SaaSGate Phase 8 — test report

**Date:** 2026-05-22  
**Branch:** `SaaSGate`  
**Scope:** Second host app (`wizvault`), multi-app bootstrap, partner subscribe flow, host shell UI.

---

## Test cases (designed)

| ID | Area | Case | Expected |
| --- | --- | --- | --- |
| P8-M1 | Manifest | Load `wizvault.manifest.json` | Valid app_id, ≥4 modules |
| P8-M2 | Manifest | Reject duplicate module ids | ValueError |
| P8-B1 | Bootstrap | `POST /bootstrap` | Registers `wizinvest` + `wizvault` |
| P8-B2 | Catalog | `GET /apps/public-catalog` | Both apps with subscribe paths |
| P8-B3 | Plans | `GET /apps/wizvault/plans` | starter, professional, enterprise |
| P8-R1 | Routing | `host_login_path` wizinvest | `/t/{slug}` |
| P8-R2 | Routing | `host_login_path` wizvault | `/h/wizvault/{slug}` |
| P8-S1 | Signup | WizVault starter signup | 200, `app_code=wizvault`, login URL has `/h/wizvault/` |
| P8-S2 | Signup | WizInvest lite signup | login URL has `/t/`, not `/h/wizinvest/` |
| P8-S3 | Signup | Unknown app | 404 |
| P8-E1 | Entitlements | WizVault slug | `app_code`, `host_entry_path`, `is_primary_host=false` |
| P8-E2 | Entitlements | `app_code` mismatch query | 404 |
| P8-I1 | Regression | Phase 7 + E2E integration suite | Pass (with DB) |

---

## Execution

```bash
cd backend
python -m unittest tests.test_saassgate_manifest tests.test_saassgate_phase8 -v
python -m unittest discover -s tests -p "test_saassgate*.py" -v
python -c "import app.main"
```

```bash
cd frontend
npm run build
```

---

## Results (2026-05-22 run)

| Suite | Result | Notes |
| --- | --- | --- |
| `test_saassgate_manifest` | **PASS** (3) | wizinvest + wizvault manifests |
| `test_saassgate_phase8` | **PASS** (11) | Multi-app bootstrap, signup, entitlements |
| `test_saassgate_phase7` | **PASS** (2) | Stripe flag + welcome email body |
| `test_saassgate_e2e_integration` | **PASS** (7) | Regression with live DB |
| **Total** | **24 passed**, 0 failed | Includes `test_wizvault_public_catalog_and_signup` in E2E suite |
| `import app.main` | **PASS** | |
| `npm run build` | **PASS** | Vite production build |

---

## Manual smoke (optional)

1. Open `/partners` — two products listed.
2. Open `/subscribe?app=wizvault` — WizVault plans (Starter / Professional / Enterprise).
3. Provision a test company — redirect to `/h/wizvault/{slug}`.
4. Host shell shows Included/Upgrade per module.
5. WizInvest subscribe still lands on `/t/{slug}` → dashboard.

---

## Known limits

- WizVault host shell is a **reference UI** inside WizInvest repo (not a separate deployable repo yet).
- Tenant data replication still seeds WizInvest-style defaults for all apps (shared platform DB).
- Zerodha session remains global per deployment.
