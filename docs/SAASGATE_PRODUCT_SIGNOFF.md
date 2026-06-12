# SaaSGate product sign-off (E2E checklist)

**Run:** 2026-05-29 18:14 UTC  
**Target API:** `http://127.0.0.1:8000`  
**Target UI:** `http://127.0.0.1:8080` (nginx -> Vite)  
**Branch:** `PJ` (post SaaSGate merge)  

**SIGN-OFF: PASS**

| Result | Count |
| --- | ---: |
| PASS | 21 |
| FAIL | 0 |
| SKIP | 1 |

Checklist source: [`docs/SAASGATE_E2E_TEST.md`](./SAASGATE_E2E_TEST.md)

## Results

| ID | Area | Check | Status | Detail |
| --- | --- | --- | --- | --- |
| PRE-1 | Prerequisites | API health | PASS | {'status': 'ok'} |
| PRE-2 | Prerequisites | Billing status | PASS | flow=direct_signup stripe=False |
| PRE-3 | Prerequisites | Bootstrap with operator token | PASS | HTTP 200 |
| PRE-4 | Operator security | Bootstrap without token -> 401 | PASS | HTTP 401 |
| A-1 | Mode A | Direct provision mode + public Business plan | PASS | flow=direct_signup plans=['business', 'corporate', 'lite'] |
| A-1b | Mode A | Subscribe SPA shell loads (nginx) | PASS | HTTP 200 len=848 |
| A-2 | Mode A | Business signup -> slug + /t/ login + modules | PASS | HTTP 200 slug=signoff-biz-ea67d0a3 |
| A-3 | Mode A | Business entitlements match plan | PASS | plan=business |
| A-4 | Mode A | Lite plan excludes wealth_builder (upgrade path) | PASS | modules=['dashboard', 'portfolio_advisor', 'reports'] |
| A-5 | Mode A | Operator provisions list includes new signup | PASS | found=True |
| A-6 | Mode A | Welcome email sent or logged | PASS | Tenant provisioned. Welcome email logged (add docs/brevo.local.txt — see docs/email-integration.md). |
| OP-1 | Operator | Operator config public | PASS | HTTP 200 |
| OP-2 | Operator | Operator session | PASS | HTTP 200 |
| OP-3 | Operator | Operator login page loads | PASS | HTTP 200 len=848 |
| P8-1 | Phase 8 | Public catalog wizinvest + wizvault | PASS | apps=['wizinvest', 'wizvault'] |
| P8-2 | Phase 8 | Partners page lists both apps | PASS | HTTP 200 len=848 |
| P8-3 | Phase 8 | WizVault signup -> /h/wizvault/ URL | PASS | http://127.0.0.1:5173/h/wizvault/signoff-vault-5329ea52 |
| CORP-1 | Corporate | Dedicated schema provision profile | PASS | dedicated_schema |
| SAFE-1 | Safety | Entitlements JSON has no broker secrets | PASS | ok |
| SAFE-2 | Safety | Entitlements returns license_key (host contract; not shown on customer nav) | PASS | present for host binding |
| MODE-B | Mode B Stripe | Stripe checkout E2E | SKIP | Stripe not configured — Mode A is active target env |
| PRE-5 | Prerequisites | tenant_id backfill verification | PASS | All tenant-owned tables with tenant_id are fully backfilled.  |

## Manual UI (manager spot-check)

Automated checks cover API + HTML shell. After sign-off, optionally confirm in browser (Ctrl+F5):

1. `/subscribe` -> Business -> Buy now -> lands on dashboard with plan badge.
2. Lite tenant -> open `/wealth-builder` -> upgrade message.
3. `/partners` -> WizVault subscribe -> host shell at `/h/wizvault/{slug}`.
4. GTT place flow still shows explicit confirm (no auto-place).

## Re-run

```powershell
cd backend
$env:SAASGATE_SIGNOFF_BASE = 'http://127.0.0.1:8000'
$env:SAASGATE_UI_BASE = 'http://127.0.0.1:8080'
python scripts/saassgate_product_signoff.py
```

Or from repo root: `.\scripts\run-saassgate-signoff.ps1`

