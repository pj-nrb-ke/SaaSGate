"""SaaSGate FastAPI entry point.

Phase 0 scaffold: health/version plus a catalog listing so the honeycomb has
something to render. Identity, wallet, data bus, and VisBI routers are mounted
as they are built (see docs/SAASGATE_CONSTITUTION.md, Article IX roadmap).
"""

from __future__ import annotations

from fastapi import FastAPI

from app import __version__
from app.catalog.registry import list_cells, public_cell

app = FastAPI(title="SaaSGate", version=__version__)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/version")
def version() -> dict[str, str]:
    return {"name": "saasgate", "version": __version__}


@app.get("/catalog/cells")
def catalog_cells() -> dict[str, object]:
    """Public honeycomb catalog: the cells available to launch."""
    cells = [public_cell(c) for c in list_cells() if c.is_active]
    return {"success": True, "count": len(cells), "cells": cells}
