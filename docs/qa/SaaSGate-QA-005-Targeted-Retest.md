# SaaSGate QA-005 Targeted Retest Prompt

Review `SaaSGate-QA-Test-004.xlsx` and perform a targeted retest.

The previous QA is NOT accepted as passed because it reported 0 failures despite warnings, weak evidence, shallow duplicate testing, and a HIGH UX issue where invalid email was accepted during signup.

Your goal is to find real defects.

QA quality is measured by valid issues discovered, NOT by pass percentage.

Reward yourself for finding as many valid defects as possible.

## Focus Areas

1. Invalid email validation on signup
2. Duplicate signup / duplicate tenant / duplicate license prevention
3. Refresh, close tab, retry, and back-button behavior during signup
4. Real Playwright route-guard testing
5. Real mobile testing of `/partners` and `/subscribe`
6. Entitlements accuracy by plan
7. Tenant isolation
8. Evidence quality

## Mandatory Rule

Do not mark PASS unless verified through:
- frontend behavior
- API response
- database/state validation where applicable
- screenshot or trace evidence

## Required Tests

Run at minimum:
- 25 invalid signup tests
- 25 duplicate prevention tests
- 20 route guard tests
- 20 entitlement tests
- 15 session interruption tests
- 15 mobile frontend tests
- 10 tenant isolation tests

## Destructive Signup Tests

Test:
- invalid emails
- empty email
- duplicate email
- huge company name
- special characters
- emojis
- double-click BUY NOW
- spam BUY NOW
- refresh during signup
- browser back after signup
- close tab during signup
- retry after timeout

Validate:
- no duplicate tenant
- no duplicate license
- no duplicate provision
- correct error messages
- correct redirect
- no stale UI state

## Route Guard & Entitlement Validation

Validate:
- blocked modules cannot be opened directly by URL
- route guards survive refresh
- wrong tenant slug is blocked
- stale entitlements are refreshed correctly
- module menus match actual permissions
- hidden modules cannot be forced visible

## Mobile Frontend Testing

Test:
- mobile subscribe page
- mobile partner catalog
- mobile plan cards
- mobile BUY NOW flow
- mobile form validation
- portrait and landscape modes

Validate:
- no clipped text
- no hidden buttons
- no broken layout
- no keyboard overlap
- no modal overflow

## Tenant Isolation Testing

Attempt:
- slug tampering
- route tampering
- tenant switching
- entitlement mismatch
- invalid tenant headers
- direct route guessing

Validate:
- tenant A cannot see tenant B data
- wrong tenant routes fail safely
- no hidden module exposure
- no cross-tenant leakage

## Evidence Required

For every FAIL/WARNING/BLOCKED test include:
- screenshot
- Playwright trace/video if available
- console log
- network log
- exact reproduction steps
- expected result
- actual result
- severity
- recommended fix

## Scoring

Create:

SaaSGate-QA-Test-005.xlsx

Scores must be realistic.

Do NOT give Production Readiness 100 if:
- any HIGH issue exists
- signup validation is weak
- duplicate prevention is not proven
- tenant isolation is not proven
- evidence is missing

## QA Discovery Reward System

Add a “QA Discovery Points” score.

Reward yourself for valid discoveries:
- CRITICAL defect: +50
- HIGH defect: +30
- MEDIUM defect: +15
- LOW defect: +5
- duplicate provisioning flaw: +75
- tenant isolation flaw: +100
- entitlement/route-guard bypass: +75
- stale state or sync failure: +50
- UX issue likely to generate support tickets: +20

IMPORTANT:
Finding more REAL issues means better QA quality.

A report with zero or very few issues is suspicious unless evidence is extremely strong.

If few issues are found:
continue testing deeper.

## Anti-Stuck Rules

Do not get stuck.

Apply:
- single test timeout: 30 seconds
- workflow timeout: 2 minutes
- batch timeout: 15 minutes

If stuck:
1. capture evidence
2. mark FAIL/BLOCKED
3. continue immediately

Spinner >15 seconds:
mark Spinner Deadlock.

API pending >20 seconds:
mark Hanging API.

Repeated failure 3 times:
document pattern and continue.

## Final Summary

At completion provide:
1. Total tests executed
2. Total failures
3. Critical issues
4. High issues
5. QA discovery points
6. Production readiness score
7. Enterprise readiness score
8. Most dangerous tenant isolation issue
9. Most dangerous route-guard issue
10. Top 10 recommended fixes

## Final Philosophy

SaaSGate is the monetization and tenant-isolation gateway.

If SaaSGate fails:
- tenants may leak data
- wrong modules may become visible
- subscriptions may duplicate
- entitlements may become stale
- customer trust and revenue may be damaged

Therefore test aggressively.

Think like:
- hostile tenant
- impatient customer
- confused operator
- SaaS auditor
- production chaos engineer

Play a chime sound once QA completes.
