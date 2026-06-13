from fastapi.testclient import TestClient

from app.main import app
from app.catalog.registry import CellConfig, register_cell, resolve_cell

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_version():
    r = client.get("/version")
    assert r.status_code == 200
    assert r.json()["name"] == "saasgate"


def test_catalog_lists_registered_active_cells():
    register_cell(
        CellConfig(
            app_code="kazi",
            display_name="Kazi",
            description="Project management",
            login_cost_credits=1,
        )
    )
    r = client.get("/catalog/cells")
    assert r.status_code == 200
    codes = [c["app_code"] for c in r.json()["cells"]]
    assert "kazi" in codes


def test_unknown_cell_resolves_to_safe_default():
    cell = resolve_cell("does_not_exist_yet")
    assert cell.display_name == "Does Not Exist Yet"
    assert cell.tenant_seeder is None  # never crashes provisioning
