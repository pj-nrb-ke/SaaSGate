"""The Data Bus — event-driven inter-app exchange (Constitution, Article V).

Responsibilities (to be built):
- Publish/subscribe event backbone with versioned, documented schemas
  (apps never reach into each other's tables).
- Entitlement-aware routing: only connect cells the tenant actively uses.
- Tenant-isolated and audited end to end; loosely coupled (cells degrade
  gracefully if a peer is absent).
"""
