# The SaaSGate Constitution

> **Status:** Living document — the canonical guardrails for SaaSGate.
> Both the team and any AI assistant MUST consult this before designing or
> building SaaSGate, and propose amendments here rather than quietly diverging.
> Last ratified: 2026-06-13.
>
> Related: [Readiness & Hardening Checklist](SAASGATE_READINESS_CHECKLIST.md).

---

## Preamble — What SaaSGate Is

SaaSGate is **our primary product**: an independent entity that is the **front
door, identity guardian, wallet, and distribution channel** for a family of
business applications. Every application — ours first, third parties later —
**subscribes to SaaSGate** and lives as one **cell** in a **honeycomb**. The
honeycomb is owned by SaaSGate; each cell is a sovereign application.

The promise to the customer: **one account, one wallet, many apps, pay for what
you use** — and no more juggling dozens of vendors, logins, and invoices.

SaaSGate is **not** a boilerplate, not a per-vendor white-label tool, and not a
generic "make any app multi-tenant" library. Those framings were considered and
rejected (see Decision Log).

---

## Article I — The Three Pillars (+ two connective tissues)

SaaSGate stands on three pillars and two connective systems:

1. **The Guardian (Identity / IdP).** SaaSGate owns authentication. Users log in
   to *SaaSGate*; apps trust SaaSGate-issued tokens (SSO). This is how SaaSGate
   "guards" provisioning and access.
2. **The Wallet (Commerce / Metering).** Credits, ecommerce top-up, and metering
   at the gate. Default model: **pay-per-login** (per user, per app, per day).
3. **The Honeycomb (Launcher / Brand).** The catalog and front door. The
   signature visual: a honeycomb where each cavity holds one app.
4. **The Data Bus (connective tissue).** Backend wiring that lets cells exchange
   data — see Article V.
5. **VisBI (intelligence layer).** Cross-app + per-app business intelligence that
   proves the price–value matrix — see Article VI.

---

## Article II — The Cell Contract (what it means to be an app in SaaSGate)

Each app is **an entity in itself** — sovereign over its own code, data, and
domain. To be a cell, an app MUST:

1. **Accept SaaSGate identity** — validate SaaSGate SSO tokens; never run its own
   parallel login for SaaSGate customers.
2. **Respect entitlement** — honor SaaSGate's "is this user allowed / does the
   wallet permit this launch" decision.
3. **Be metered at the gate** — launch/login is gated and counted by SaaSGate.
4. **Speak the Data Bus contract** — publish and/or subscribe to events via the
   bus using versioned, tenant-scoped schemas (Article V).
5. **Wear the SaaSGate bar** — present the persistent SaaSGate chrome (wallet
   balance, app-switcher, back-to-hub) so the suite feels unified.

Sovereignty principle: **the bus integrates apps; it does not merge them.** Apps
own their data; cross-app data moves only by explicit, entitlement-aware events.

---

## Article III — The Launch Model (how apps open)

**Default: SSO handoff, app opens in its own tab, unified by a persistent
SaaSGate bar (the Google-waffle / Okta-dashboard pattern).**

**Cross-origin iframes are NOT the universal mechanism.** Rationale (binding):
- Broker/OAuth logins (e.g., Zerodha Kite, Google) send `X-Frame-Options: DENY`
  and refuse to load in frames — iframing WizInvest would break Zerodha login.
- Third-party cookies in iframes are increasingly blocked (Safari ITP, Chrome).
- Back button, deep links, history, and clickjacking surface all worsen in frames.

**Where iframes are allowed:** lightweight, iframe-safe, first-party widgets or
previews that SaaSGate controls — never for full apps with external auth.

**Metering chokepoint:** because SaaSGate issues the token, it meters at launch
regardless of tab or iframe. Launch architecture and metering share one gate.

---

## Article IV — Metering & Pricing

1. **Primary unit: pay-per-login** — one charge per user, per app, per day;
   **deduplicated within the day** (re-opening the same app same day = free).
2. **Per-app pricing varies by value** (e.g., HR Genie 2 credits/user/day,
   WizFlow 1 credit/user/day). Indicative pack: 100 credits = $20.
3. **Hybrid is the end state** — pay-per-use for light/occasional users, **flat
   horizontal & vertical suites** for committed/heavy users. Build for both.
4. **No module limits.** A subscribed app is available in full; we price access,
   not feature-gating within an app.
5. **Never let an essential app go dark silently** — mandatory low-balance
   alerts and optional auto-topup before a zero-balance lockout.
6. **Credits must not hide price abusively** — changes to per-app credit cost are
   communicated, not stealthed.

---

## Article V — The Data Bus

**Purpose:** the honeycomb is wired internally so cells can exchange information,
turning isolated apps into a connected suite. The bus is SaaSGate-owned backend
infrastructure (an event/message backbone), referred to as the **data bus**.

**Principles (binding):**
1. **Publish/subscribe, not shared database.** Apps emit and consume **events**
   with versioned, documented schemas. No app reaches into another's tables.
2. **Entitlement-aware routing.** Data flows **depend on which apps the customer
   actually uses** — the bus only connects cells the tenant has active.
3. **Tenant-isolated by default.** Every event is scoped to a tenant; cross-tenant
   leakage is a critical defect (see Article VII).
4. **Consent & auditability.** Cross-app data movement is logged and, where
   sensitive, gated by explicit customer consent.
5. **Loose coupling.** A cell must function if a peer is absent; the bus degrades
   gracefully, it does not create hard dependencies between apps.

**Illustrative flows:** HR Genie "employee onboarded" → WizAccountant payroll;
WizFlow "task completed" → VisBI usage/insight; any app launch → VisBI metering.

---

## Article VI — VisBI (the intelligence & justification layer)

**VisBI is a first-class app/module** that is both **cross-cutting** (spans all
cells) and **per-app**. Its job is to make SaaSGate's value undeniable.

**Mandate:**
1. **Management dashboards** showing usage of cells/apps by the customer's own
   users — who uses what, how often, value delivered.
2. **The price–value matrix** — translate spend into demonstrated ROI so the
   customer sees that money spent on SaaSGate is money well spent. This is our
   **retention and justification engine.**
3. **Two altitudes:** business-level BI (the customer's data across their apps)
   and platform-level analytics (usage/metering signals).
4. **Fed by the Data Bus + metering** — VisBI is the primary, privileged
   consumer of bus events and login/usage data.

VisBI is strategic, not cosmetic: it is how we defend the pay-per-use model
against "are we getting our money's worth?"

---

## Article VII — Security & Isolation (non-negotiable)

SaaSGate is the single point of trust; if it falls, everything falls.

1. **Deny-by-default tenant isolation**, enforced at the data layer — never
   merely trusted to the app. Cross-tenant access is a critical defect.
2. **SaaSGate is a high-value target** — assume constant attack; design for it.
3. **Treat all external input as hostile** — validate, rate-limit, bot-protect
   every public surface; sanitize anything rendered.
4. **The Guardian is real auth** — accounts, sessions/MFA, least privilege,
   rotation; not a shared secret.
5. **The Data Bus carries the isolation guarantee** — events are tenant-scoped
   and audited end to end.
6. Detailed controls live in the [Readiness & Hardening Checklist](SAASGATE_READINESS_CHECKLIST.md).

---

## Article VIII — UI/UX Principles

1. **The honeycomb is the brand** — invest in it; it is the product on first
   impression.
2. **Beauty must not cost usability** — past ~12 cells, pair the honeycomb with
   search, categories, and a list-view fallback; keep it accessible.
3. **Each cell shows:** icon, name, cost/login, status (subscribed/active),
   one-click launch; details on hover/long-press.
4. **Persistent SaaSGate bar everywhere** — wallet balance, app-switcher,
   back-to-hub, account — so apps feel "housed" even in their own tab.
5. **One design system** across SaaSGate and all cells.

---

## Article IX — Phased Roadmap (the order we build)

- **Phase 0 — Independence:** SaaSGate as its own product/repo/domain/brand;
  lock core decisions; finish app decoupling (AppConfig work).
- **Phase 1 — First-party MVP (the "taste"):** Guardian (SSO) + Wallet
  (credits, pay-per-login, top-up, alerts) + Honeycomb launcher + SDK; onboard
  2–3 pilot apps opening in own tab; account/billing dashboard. Seed Data Bus +
  VisBI v1.
- **Phase 2 — Breadth & suites:** all 18–20 apps; horizontal/vertical flat
  suites alongside pay-per-use; iterate pricing/UX from client feedback; mature
  Data Bus + VisBI.
- **Phase 3 — Open marketplace (3rd-party):** developer portal, app review &
  security vetting, competitive rev-share (**~85:15, 0% intro — not 70:30**),
  payouts, iframe/redirect SDK for external domains.

Strategic note: seeding the marketplace with our own apps solves the two-sided
cold-start problem — we open the shelves only once the rails are proven.

---

## Article X — Decision Log (what we chose and rejected)

- **Chosen:** SaaSGate as independent, primary product (front door + guardian +
  wallet + marketplace).
- **Chosen:** pay-per-login metering; hybrid with flat suites; no module limits.
- **Chosen:** SSO + own-tab launch; iframes only for safe first-party widgets.
- **Chosen:** first-party-first sequencing; marketplace later at 85:15.
- **Chosen:** Data Bus (event-driven, entitlement-aware) + VisBI (ROI engine).
- **Rejected:** selling SaaSGate as a per-vendor white-label "make your app SaaS"
  platform — red ocean (Frontegg/WorkOS/boilerplates), no moat, hostile to the
  2026 anti-lock-in trend, and the hard 80% (tenant data isolation) stays with
  the host app anyway.
- **Rejected:** cross-origin iframes as the default launch mechanism.
- **Rejected:** 70:30 marketplace rev-share (uncompetitive vs Atlassian/Shopify).

---

## Article XI — Amendments & Catalog (2026-06-13)

1. **Domain:** the primary domain is **SaaSGate.app** (secured). `.ai` deferred;
   `saasgate.com` to be backordered.
2. **Build approach:** SaaSGate is built **clean-slate** as an independent product
   in its own folder/repo `saasgate-platform` (local folder = git branch name),
   pushed to GitHub `pj-nrb-ke/SaaSGate`. We **salvage** only the already-clean,
   decoupled pieces (the app/cell registry pattern, manifest schema, entitlements
   model); the WizInvest-coupled control plane is **not** carried over.
3. **WizInvest is explicitly NOT a cell.** It is a personal/individual investing
   product. Mixing a personal-investor product into a business honeycomb conflates
   buyers and creates integration/trust problems. It stays outside SaaSGate.
4. **Candidate cell pipeline (business apps):** WizFlow, WizVault, WizWorks,
   WizAccountant, HR Genie, **Kazi** (project management), **Harvest management**,
   **Livestock management**, **VisBI** (intelligence layer) — plus more to come.
   This is the first-party fuel that seeds the marketplace (Article IX strategy).

---

## Glossary

- **Cell** — one application occupying one cavity of the honeycomb; a sovereign entity.
- **Honeycomb** — the SaaSGate launcher/catalog; the whole is owned by SaaSGate.
- **Guardian** — SaaSGate's identity/SSO layer.
- **Wallet** — credit balance, top-up, and metering.
- **Pay-per-login** — charge per user, per app, per day (daily-deduped).
- **Data Bus** — SaaSGate's event backbone for entitlement-aware inter-app data exchange.
- **VisBI** — cross-app + per-app BI app that proves the price–value matrix.
- **Suite** — a flat-priced bundle of apps (horizontal or vertical).
