"""SaaSGate operator portal authentication (shared secret, MVP)."""

from __future__ import annotations

import os
import secrets

from fastapi import Header, HTTPException, Request

OPERATOR_HEADER = "X-SaaSGate-Operator-Token"


def operator_token_configured() -> bool:
    return bool((os.getenv("SAASGATE_OPERATOR_TOKEN") or "").strip())


def expected_operator_token() -> str:
    return (os.getenv("SAASGATE_OPERATOR_TOKEN") or "").strip()


def extract_operator_token(
    request: Request,
    *,
    header_token: str | None = None,
) -> str:
    if header_token and str(header_token).strip():
        return str(header_token).strip()
    auth = (request.headers.get("Authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return (request.headers.get(OPERATOR_HEADER) or "").strip()


def verify_operator_token(token: str) -> bool:
    expected = expected_operator_token()
    if not expected:
        return False
    supplied = str(token or "").strip()
    if not supplied:
        return False
    return secrets.compare_digest(supplied, expected)


def require_operator_configured() -> None:
    if not operator_token_configured():
        raise HTTPException(
            status_code=503,
            detail="SaaSGate operator access is not configured. Set SAASGATE_OPERATOR_TOKEN in the backend environment.",
        )


def enforce_operator_access(
    request: Request,
    *,
    header_token: str | None = None,
) -> None:
    """Raise HTTPException when operator token is missing or invalid."""
    require_operator_configured()
    token = extract_operator_token(request, header_token=header_token)
    if not verify_operator_token(token):
        raise HTTPException(status_code=401, detail="Invalid or missing operator credentials.")


async def require_operator(
    request: Request,
    x_saassgate_operator_token: str | None = Header(default=None, alias=OPERATOR_HEADER),
) -> None:
    """FastAPI dependency: operator-only control-plane actions."""
    enforce_operator_access(request, header_token=x_saassgate_operator_token)
