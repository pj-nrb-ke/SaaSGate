# SaaSGate Cell SDK (contract)

To live in the honeycomb, an app (a **cell**) integrates with SaaSGate. The full
contract is Constitution Article II. In short, a cell MUST:

1. **Accept SaaSGate identity** — validate the SaaSGate SSO token on entry;
   do not run a parallel login for SaaSGate customers.
2. **Respect entitlement** — honor SaaSGate's allow/deny + wallet decision before
   granting access.
3. **Be metered at the gate** — launch/login is counted by SaaSGate
   (pay-per-login, per user per day, daily-deduped). The cell does nothing here.
4. **Speak the Data Bus** — publish/subscribe events with versioned, tenant-scoped
   schemas; never read another cell's database directly.
5. **Wear the SaaSGate bar** — render the persistent SaaSGate chrome (wallet
   balance, app-switcher, back-to-hub) so the suite feels unified.

> SDK packages (token validation helpers, the SaaSGate bar component, Data Bus
> client) will be published here during Phase 1.
