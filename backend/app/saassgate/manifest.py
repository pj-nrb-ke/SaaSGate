"""Parse and validate SaaSGate app manifests."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

_MODULE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,48}$")
_APP_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{1,48}$")


def _resolve_manifests_dir() -> Path:
    """Locate saassgate/apps (repo root locally, /app/saassgate/apps in Docker)."""
    env_dir = (os.environ.get("SAASGATE_MANIFESTS_DIR") or "").strip()
    if env_dir:
        path = Path(env_dir)
        if path.is_dir():
            return path
        raise FileNotFoundError(f"SAASGATE_MANIFESTS_DIR is not a directory: {env_dir}")

    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "saassgate" / "apps"
        if candidate.is_dir():
            return candidate

    raise FileNotFoundError(
        "SaaSGate manifests directory not found. Expected saassgate/apps at repo root "
        "or mount ./saassgate into the backend container (e.g. /app/saassgate)."
    )

def normalize_manifest(raw: dict[str, Any]) -> dict[str, Any]:
    app_id = str(raw.get("app_id") or "").strip().lower()
    app_name = str(raw.get("app_name") or "").strip()
    if not app_id or not _APP_ID_RE.match(app_id):
        raise ValueError("app_id must be lowercase alphanumeric (2–49 chars).")
    if not app_name:
        raise ValueError("app_name is required.")

    modules_in = raw.get("modules")
    if not isinstance(modules_in, list) or not modules_in:
        raise ValueError("modules must be a non-empty array.")

    modules: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in modules_in:
        if not isinstance(item, dict):
            continue
        mid = str(item.get("id") or "").strip().lower()
        label = str(item.get("label") or mid).strip()
        if not mid or not _MODULE_ID_RE.match(mid):
            raise ValueError(f"Invalid module id: {mid!r}")
        if mid in seen:
            raise ValueError(f"Duplicate module id: {mid}")
        seen.add(mid)
        routes = item.get("routes")
        route_list = (
            [str(r).strip() for r in routes if str(r).strip()]
            if isinstance(routes, list)
            else []
        )
        modules.append({"id": mid, "label": label, "routes": route_list})

    if not modules:
        raise ValueError("No valid modules in manifest.")

    return {
        "app_id": app_id,
        "app_name": app_name,
        "version": int(raw.get("version") or 1),
        "modules": modules,
    }


def load_manifest_file(app_code: str) -> dict[str, Any]:
    code = str(app_code or "").strip().lower()
    path = _resolve_manifests_dir() / f"{code}.manifest.json"
    if not path.is_file():
        raise FileNotFoundError(f"Manifest not found for app {code}.")
    with path.open(encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, dict):
        raise ValueError("Manifest must be a JSON object.")
    return normalize_manifest(raw)


def manifest_module_tree(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "module_id": m["id"],
            "label": m["label"],
            "routes": m.get("routes") or [],
        }
        for m in manifest.get("modules") or []
    ]
