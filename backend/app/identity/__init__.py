"""The Guardian — SaaSGate identity (Constitution, Article I & III).

Responsibilities (to be built in Phase 1):
- Customer accounts (org + users), signup/login, sessions, MFA.
- SSO token issuance; apps validate SaaSGate tokens (no parallel app login).
- SSO handoff that launches a cell in its own tab and meters at the gate.

Binding rule: real auth, least privilege, rotation — never a shared secret.
"""
