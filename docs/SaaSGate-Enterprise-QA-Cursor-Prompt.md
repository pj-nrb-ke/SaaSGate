# SaaSGate Enterprise QA Prompt for Cursor

## Objective

You are assigned to perform a thorough enterprise-grade QA/QC test of the SaaSGate application.

SaaSGate is the monetization and control plane for the WizInvest product family. It governs multi-tenant SaaS access through operator portal, app manifests, product plans, customer signup, tenant provisioning, licenses, runtime entitlements, route guards, tenant headers, host app access control, optional Stripe checkout, optional welcome email, and WizInvest/WizVault host app integration.

The goal is NOT to prove that SaaSGate works.

The goal is to discover where SaaSGate breaks, creates wrong tenants, exposes wrong modules, loses entitlement state, creates duplicate provisions, fails tenant isolation, confuses users, or becomes unsafe for production.

Reward yourself for finding as many real issues as possible.

More valid failures found = better QA quality.

Do not hide issues. Do not be polite to the application. Try to break it.

## Critical Testing Philosophy

Test SaaSGate like real humans use it.

Primary testing surface:
- Frontend UI
- Operator portal
- Subscribe page
- Partner catalog
- Host app entry routes
- Customer workspace routes

Backend/API/database checks are allowed, but mainly to verify frontend-triggered behavior.

Do NOT rely only on source-code inspection.

Do NOT mark a test as PASS only because the browser survived.

A test only passes if:
- the UI behaves correctly
- the backend state is correct
- the database state is correct
- tenant isolation remains intact
- entitlements are correct
- route guards are correct
- no duplicate provision is created
- no sensitive data is leaked
- user messaging is clear
- evidence is captured

## Core SaaSGate Areas to Test

### 1. Operator Portal

Test:
- `/saassgate/login`
- `/saassgate`
- operator token login
- invalid token login
- logout/session expiry
- protected bootstrap actions
- app list display
- module tree display
- plan management
- provision customer flow
- recent provisions list
- copy login URL behavior

Human tests:
- enter wrong token repeatedly
- refresh during login
- open portal directly without login
- use browser back after logout
- spam bootstrap button
- provision same customer multiple times
- create invalid slug/company/email
- switch apps rapidly while loading plans
- refresh after provision
- open provision URL in new tab

Validate:
- operator APIs are protected
- unauthorized users cannot bootstrap
- invalid tokens are rejected
- no operator token appears in browser-visible logs
- duplicate provisions are prevented or clearly handled
- recent provisions list updates correctly

### 2. Public Partner Catalog

Test:
- `/partners`
- public catalog API
- WizInvest product selection
- WizVault product selection
- plan picker navigation
- redirect into `/subscribe`
- public product visibility

Validate:
- only sellable apps appear
- correct app opens correct subscribe path
- no internal modules/secrets exposed
- public UI is professional and clear

### 3. Public Subscribe / BUY NOW Flow

Test:
- `/subscribe`
- `/subscribe?app=wizinvest`
- `/subscribe?app=wizvault`
- plan picker
- company name
- admin email
- username
- BUY NOW button
- direct signup mode
- Stripe checkout mode if configured
- invalid inputs
- repeated submissions
- refresh during signup

Human destructive tests:
- double-click BUY NOW
- spam BUY NOW 5-10 times
- submit empty form
- submit invalid email
- use huge company name
- use special characters/emojis
- use duplicate company name
- use duplicate email
- refresh during provisioning
- close tab during provisioning
- browser back after provision
- slow network during signup

Validate:
- only one tenant is created
- only one license is created
- only one provision is created
- slug is unique
- login_url is correct
- app code is correct
- plan is correct
- modules are correct
- customer is redirected correctly
- user gets clear success/failure message
- no sensitive license internals are exposed

### 4. Stripe Checkout / Billing Mode

Test if Stripe is configured:
- billing status API
- checkout session creation
- failed checkout
- cancelled checkout
- webhook fulfillment
- duplicate webhook
- delayed webhook
- invalid webhook signature
- direct signup fallback when Stripe not configured

Validate:
- no tenant is provisioned before successful payment unless direct mode is active
- duplicate webhook does not create duplicate tenants/licenses
- failed payment does not provision incorrectly
- cancelled checkout returns user safely
- billing mode is displayed/handled correctly

### 5. Tenant Provisioning

Test:
- operator provision
- public signup provision
- Stripe/webhook provision if enabled
- slug generation
- tenant creation
- license creation
- provision record creation
- login URL generation
- recent provisions list update

Destructive tests:
- duplicate customer signup
- duplicate email
- same company name
- same slug
- parallel signup attempts
- refresh during provision
- retry after timeout
- network failure during provision
- partial database failure simulation if feasible

Validate:
- no duplicate tenants
- no duplicate active licenses unless intentionally allowed
- failed provision rolls back cleanly
- provision status is clear
- login URL routes to correct host app
- provisioning remains idempotent where required

### 6. Entitlements API

Test:
- `GET /api/saassgate/entitlements?slug=`
- valid slug
- invalid slug
- missing slug
- unknown slug
- expired/inactive license
- plan module list
- tenant_id returned
- app code mapping
- module gating

Validate:
- correct plan is returned
- correct modules are returned
- correct tenant_id is returned
- no unauthorized modules are returned
- no internal secrets are exposed
- invalid slugs fail safely
- response is consistent after refresh/relogin

### 7. Route Guards & Feature Gating

Test host app access after signup/provision.

WizInvest routes:
- `/t/{slug}`
- Dashboard
- Portfolio Advisor
- Reports
- Autopilot BUY
- Wealth Builder
- Autopilot SELL
- AI Advisor
- Trader Desk

WizVault routes:
- `/h/wizvault/{slug}`
- Workspace home
- Learning library
- Research hub
- Watchlists
- Knowledge exports

Validate per plan:
- WizInvest Lite allows only Dashboard, Portfolio Advisor, Reports
- WizInvest Business allows Lite + Autopilot BUY + Wealth Builder
- WizInvest Corporate allows all Corporate modules
- WizVault Starter allows Workspace home + Learning library
- WizVault Professional allows Starter + Research hub + Watchlists
- WizVault Enterprise allows all Enterprise modules

Human tests:
- manually type blocked route URL
- use browser back into blocked route
- refresh blocked route
- open blocked route in new tab
- switch slug in URL
- test stale entitlements after plan change
- test module menu visibility

Validate:
- blocked modules are hidden or disabled
- direct URL access is blocked
- upgrade messaging is clear
- allowed modules remain accessible
- wrong tenant cannot access another tenant’s modules

### 8. Tenant Headers & Tenant Isolation

Test:
- `X-WizInvest-Tenant-Id`
- `X-WizInvest-Tenant-Slug`
- tenant-scoped data
- host API requests after entitlements
- slug switching
- cross-tenant access attempts

Validate:
- tenant headers are sent correctly
- tenant data is scoped correctly
- tenant A cannot see tenant B data
- wrong/missing tenant headers fail safely
- global market data remains shared only where intended
- no broker token or sensitive credentials leak across tenants

### 9. Email / Welcome Message

If Brevo/SMTP is configured, test:
- welcome email after provision
- correct recipient
- correct workspace URL
- correct app name
- correct plan name
- failure handling if email service is down

Validate:
- provision does not fail silently due to email issue unless required
- email content does not expose secrets
- duplicate signup does not send duplicate emails unless expected
- email status API behaves correctly

### 10. Security Testing

Test:
- operator token bypass
- direct operator API access without token
- XSS in company name
- SQL-like input in slug/company/email
- malicious redirect attempts
- slug enumeration
- tenant_id tampering
- plan/module tampering
- route guard bypass
- local storage/session storage exposure
- API response secret leakage
- webhook abuse
- oversized payloads

Validate:
- no secrets exposed
- no tenant isolation breach
- no route guard bypass
- no privilege escalation
- no operator action possible without token
- no broker action is triggered by SaaSGate

### 11. Safety & Broker Boundary Testing

SaaSGate must never place, modify, or cancel broker orders/GTTs.

Validate:
- SaaSGate APIs do not trigger broker order placement
- SaaSGate UI has no auto-trading action
- host apps retain explicit confirmation for BUY/SELL/GTT
- no broker tokens are exposed through SaaSGate API
- no raw license internals or secrets are shown to customers

### 12. UI/UX Human Testing

Evaluate:
- operator portal clarity
- subscribe flow clarity
- partner catalog clarity
- plan comparison clarity
- module gating message clarity
- error message clarity
- mobile usability
- visual professionalism
- loading states
- empty states
- success states
- failure states

Identify:
- confusing screens
- unclear buttons
- excessive clicks
- screens likely to generate support tickets
- weak error messages
- missing confirmation messages
- unprofessional UI areas

### 13. Mobile & Responsive Testing

Test:
- mobile partner catalog
- mobile subscribe page
- mobile operator login
- mobile module selection
- mobile plan picker
- mobile route blocked screen
- tablet layouts
- landscape/portrait

Validate:
- buttons are not hidden
- text is not clipped
- plan cards remain readable
- forms are usable
- modals fit screen
- keyboard does not cover important fields

### 14. Performance / Stability Testing

Test:
- repeated signup attempts in test mode
- repeated entitlement fetch
- repeated route guard checks
- multiple tenants
- multiple provisions
- long operator session
- long customer signup session
- refresh-heavy usage

Validate:
- no memory growth
- no console error accumulation
- no stale state
- no repeated failing API calls
- no excessive latency
- no spinner deadlocks

## Anti-Stuck Execution Rules

Cursor must not get stuck.

Use strict execution limits:
- single test timeout: 30 seconds
- workflow timeout: 2 minutes
- batch timeout: 15 minutes
- long-running simulation segment: 5 minutes

If stuck:
1. capture screenshot
2. capture console log
3. capture network log
4. mark test as FAIL or BLOCKED
5. move to the next test

If spinner remains more than 15 seconds:
- mark Spinner Deadlock

If API remains pending more than 20 seconds:
- mark Hanging API

If same failure repeats 3 times:
- document pattern
- stop repeating same scenario
- continue with next batch

## Mandatory Test Counts

Minimum required tests:
- 300 total tests
- 75 frontend human interaction tests
- 50 entitlement/route guard tests
- 40 tenant provisioning tests
- 35 backend/API tests
- 30 security tests
- 25 duplicate prevention tests
- 25 tenant isolation tests
- 20 Stripe/billing/email tests if configured
- 20 mobile/responsive tests
- 15 performance/stability tests
- 15 session interruption tests

If a feature is not configured, document as NOT CONFIGURED and explain.

## QA Excel Report Requirement

Create the QA report as:

SaaSGate-QA-Test-###.xlsx

Rules:
- ### starts at 001
- increment for every new QA cycle
- never overwrite prior reports
- no empty workbook
- no empty test sheets
- every executed test must be documented

Required sheets:
1. Test Summary
2. Operator Portal Tests
3. Public Subscribe Tests
4. Partner Catalog Tests
5. Tenant Provisioning Tests
6. Entitlements API Tests
7. Route Guard Tests
8. Tenant Isolation Tests
9. Stripe Billing Tests
10. Email Tests
11. Security Tests
12. Human Frontend Tests
13. Mobile Responsive Tests
14. Performance Stability Tests
15. Duplicate Prevention Tests
16. Session Interruption Tests
17. UX Findings
18. Evidence Index
19. Scores
20. Critical Issues
21. Recommended Fixes
22. Retest Status

## Standard Test Columns

Each test sheet must include:
- Test ID
- Module
- Screen/API
- Test Category
- User Persona
- Scenario
- Exact Steps
- Input Data
- Expected Result
- Actual Result
- Status
- Severity
- Screenshot Ref
- Trace/Video Ref
- Console Log Ref
- Network Log Ref
- Backend/Database Verification
- Fix Recommendation
- Retest Status
- Notes

Status values:
- PASS
- FAIL
- BLOCKED
- WARNING
- NOT CONFIGURED
- RETEST REQUIRED

Severity values:
- CRITICAL
- HIGH
- MEDIUM
- LOW

## Scoring System

Create a dedicated Scores sheet.

Score each category out of 100:
1. Operator Portal Score
2. Signup/Subscribe Flow Score
3. Tenant Provisioning Score
4. Entitlements Accuracy Score
5. Route Guard / Feature Gating Score
6. Tenant Isolation Score
7. Security Score
8. Billing/Stripe Score
9. Email/Notification Score
10. Frontend Human Usability Score
11. Mobile Responsiveness Score
12. Performance/Stability Score
13. Production Readiness Score
14. Enterprise Readiness Score

Start each category at 100.

Deduct:
- CRITICAL issue: minus 25
- HIGH issue: minus 15
- MEDIUM issue: minus 7
- LOW issue: minus 3
- missing evidence: minus 5
- skipped required test category: minus 20
- empty sheet: minus 25
- no frontend evidence: minus 20
- no tenant isolation proof: minus 30
- no route guard proof: minus 25

Minimum score is 0.

Production Readiness Score weighted average:
- Tenant Isolation: 20%
- Entitlements Accuracy: 15%
- Route Guard / Feature Gating: 15%
- Security: 15%
- Provisioning: 15%
- Signup UX: 10%
- Performance/Stability: 10%

## Reward System for Cursor

Cursor earns QA discovery points by finding real issues:
- CRITICAL valid issue found: +50 points
- HIGH valid issue found: +30 points
- MEDIUM valid issue found: +15 points
- LOW valid issue found: +5 points
- confirmed tenant isolation flaw: +100 points
- confirmed entitlement/route guard flaw: +75 points
- confirmed duplicate provisioning flaw: +75 points
- confirmed security exposure: +100 points
- confirmed stale state or sync failure: +50 points
- confirmed UX issue likely to create support ticket: +20 points

Add a “QA Discovery Points” total in the Scores sheet.

A report with zero or very few issues is suspicious unless the evidence is extremely strong.

If few issues are found, continue testing deeper.

## Mandatory Final Summary

At the end provide:
1. Total tests executed
2. Total failures
3. Total warnings
4. Critical issues
5. High issues
6. QA discovery points
7. Production readiness score
8. Enterprise readiness score
9. Most dangerous tenant risk
10. Most dangerous entitlement risk
11. Most confusing customer workflow
12. Most fragile operator workflow
13. Top 10 fix recommendations
14. Recommendation: Ready / Not Ready / Retest Required

## Final Instruction

SaaSGate is the gatekeeper for multi-tenant monetization.

If SaaSGate fails:
- tenants may be wrong
- customers may see wrong modules
- plans may be misapplied
- licenses may be duplicated
- one tenant may see another tenant’s data
- revenue and customer trust may be damaged

Therefore test aggressively.

Think like:
- an impatient customer
- a confused operator
- a hostile user
- a SaaS auditor
- a tenant isolation attacker
- a production chaos engineer

Play a chime sound once the QA cycle is completed.
