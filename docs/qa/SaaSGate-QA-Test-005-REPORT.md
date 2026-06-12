# SaaSGate QA-005 Targeted Retest Report

Generated: 2026-05-29T20:14:02.307299+00:00
API: http://127.0.0.1:8000 | UI: http://127.0.0.1:8080
Evidence: `docs\qa\evidence\qa-005-87b767d0`

## Summary

| Metric | Value |
| --- | --- |
| Total tests executed | 103 |
| PASS | 96 |
| FAIL | 1 |
| WARNING | 6 |
| BLOCKED | 0 |
| QA discovery points | 60 |
| Production readiness | 82 |
| Enterprise readiness | 85 |

## Critical / High issues

- **Critical:** 0
- **High:** 2

### High
- **Public Subscribe:** INV-017: Reject invalid email: long local part
- **Public Subscribe:** INV-017: Reject invalid email: long local part — HTTP 200 detail=None 0.05s

## Most dangerous findings

1. **Tenant isolation:** None observed in this cycle (see TI-* tests).
2. **Route guard:** None observed (see RG-* Playwright tests).

## Top 10 recommended fixes

1. Reject invalid admin_email at API boundary
2. Add duplicate admin_email detection before creating new tenant
3. Add Playwright E2E for route guard direct URL access per plan
4. Add idempotent signup key (email+app) for double-click BUY NOW
5. Browser tests for session interruption during provision
6. Mobile device lab pass on subscribe + partners
7. Rate limiting on public /signup endpoint
8. Entitlements cache TTL documentation for plan changes
9. Stripe live webhook duplicate-idempotency test when enabled
10. Operator portal: confirm duplicate provision UX messaging

## Excel workbook

`C:\Users\pj\WizInvest\docs\qa\SaaSGate-QA-Test-005-REPORT.md`

## Philosophy

Cycle 004 reported 0 FAIL with weak browser evidence. QA-005 re-tested signup validation, duplicate prevention (API + DB), Playwright route guards, entitlements accuracy, tenant isolation, and mobile layouts with screenshots where possible.
