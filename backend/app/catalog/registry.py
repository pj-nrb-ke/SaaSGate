"""Cell registry — the catalog of apps in the honeycomb.

Each cell is a sovereign application (Constitution, Article II). The registry
holds per-cell config used by identity (launch), the wallet (pay-per-login cost),
and the honeycomb UI (display). An unregistered code resolves to a safe generic
default so adding a cell never crashes the platform.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Callable, Optional

# Optional per-tenant default seeder a cell may run on first provisioning.
TenantSeeder = Callable[[object, uuid.UUID], dict[str, int]]


@dataclass(frozen=True)
class CellConfig:
    """Per-cell behaviour the SaaSGate core reads (no app-specific branching)."""

    app_code: str
    display_name: str
    description: str = ""
    icon: str = ""  # icon name or URL rendered in the honeycomb cavity

    # SSO handoff target — where launching the cell sends the user (own tab).
    launch_url: str = ""

    # Pay-per-login cost: credits charged per user, per day (Article IV).
    login_cost_credits: int = 1

    is_active: bool = True

    # Optional first-provisioning seeder (cell-owned defaults).
    tenant_seeder: Optional[TenantSeeder] = None

    def seed_tenant_defaults(self, db: object, tenant_id: uuid.UUID) -> dict[str, int]:
        if self.tenant_seeder is None:
            return {}
        return self.tenant_seeder(db, tenant_id)


_CATALOG: dict[str, CellConfig] = {}


def register_cell(config: CellConfig) -> None:
    """Register (or replace) a cell. Idempotent by app_code."""
    _CATALOG[str(config.app_code or "").strip().lower()] = config


def get_cell(app_code: str) -> Optional[CellConfig]:
    return _CATALOG.get(str(app_code or "").strip().lower())


def resolve_cell(app_code: str) -> CellConfig:
    """Return the registered cell, or a safe generic default for unknown codes."""
    cell = get_cell(app_code)
    if cell is not None:
        return cell
    code = str(app_code or "").strip().lower() or "app"
    return CellConfig(app_code=code, display_name=code.replace("_", " ").title())


def list_cells() -> list[CellConfig]:
    return [_CATALOG[k] for k in sorted(_CATALOG.keys())]


def public_cell(cell: CellConfig) -> dict[str, object]:
    """The safe, public-facing view of a cell for the honeycomb UI."""
    return {
        "app_code": cell.app_code,
        "display_name": cell.display_name,
        "description": cell.description,
        "icon": cell.icon,
        "login_cost_credits": cell.login_cost_credits,
    }
