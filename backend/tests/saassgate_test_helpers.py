"""Shared headers for SaaSGate operator API tests."""

from __future__ import annotations

import os

TEST_OPERATOR_TOKEN = "test-saassgate-operator-token"


def ensure_test_operator_token() -> None:
    """Force test token so shell env cannot desync from operator_headers()."""
    os.environ["SAASGATE_OPERATOR_TOKEN"] = TEST_OPERATOR_TOKEN


def operator_headers() -> dict[str, str]:
    ensure_test_operator_token()
    return {"X-SaaSGate-Operator-Token": TEST_OPERATOR_TOKEN}
