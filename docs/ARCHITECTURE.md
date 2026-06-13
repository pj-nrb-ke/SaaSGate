# SaaSGate Architecture (overview)

The authoritative rules are in [SAASGATE_CONSTITUTION.md](SAASGATE_CONSTITUTION.md).
This is the engineering map.

## The three pillars + two connective systems

| Concern | Backend module | Role |
|---|---|---|
| **Guardian** (identity) | `app/identity` | Accounts, SSO/IdP, token issuance, launch handoff |
| **Wallet** (commerce) | `app/wallet` | Credit ledger, top-up, pay-per-login metering |
| **Honeycomb** (launcher) | `frontend` + `app/catalog` | The front door; cell catalog |
| **Data Bus** | `app/databus` | Entitlement-aware inter-app events |
| **VisBI** | `app/visbi` | Cross-app + per-app BI / ROI |

## Launch model (binding)

Apps open in **their own tab via SSO handoff**, unified by a persistent SaaSGate
bar. Cross-origin iframes are **not** the default mechanism (they break broker /
OAuth logins and third-party cookies). SaaSGate meters at the launch gate.

## The cell contract

To be a cell, an app must: (1) accept SaaSGate SSO, (2) respect entitlement,
(3) be metered at the gate, (4) speak the Data Bus contract, (5) wear the
SaaSGate bar. See `sdk/`.

## Data model (to design — Phase 0.3)

Accounts (org + users) · Wallet (ledger + transactions) · Catalog (cells) ·
Entitlements · Login-metering events.
