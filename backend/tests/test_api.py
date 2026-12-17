import pytest
from fastapi.testclient import TestClient

from app.agents.stubs import SocketChecker, StubCatalog, StubPicker
from app.api.dependencies import get_build_service
from app.config import get_settings
from app.main import app
from app.services.build_service import BuildService

TEST_PASSWORD = "test-api-password"
client = TestClient(app, headers={"Authorization": f"Bearer {TEST_PASSWORD}"})


@pytest.fixture(autouse=True)
def use_stub_service(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_PASSWORD", TEST_PASSWORD)
    get_settings.cache_clear()
    catalog = StubCatalog()
    service = BuildService(catalog, StubPicker(catalog), SocketChecker(), timeout_s=5)
    monkeypatch.setitem(app.dependency_overrides, get_build_service, lambda: service)
    yield
    get_settings.cache_clear()


def test_health() -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_parts_filtered_by_category() -> None:
    parts = client.get("/api/parts", params={"category": "cpu"}).json()
    assert parts
    assert {p["category"] for p in parts} == {"cpu"}


@pytest.mark.parametrize(
    ("scenario", "compatible"), [("compatible", True), ("socket_conflict", False)]
)
def test_demo_scenarios(scenario: str, compatible: bool) -> None:
    report = client.get(f"/api/demo/{scenario}").json()["options"][0]["report"]
    assert report["is_compatible"] is compatible


def test_build_buys_only_missing_parts() -> None:
    response = client.post(
        "/api/builds", json={"budget": 100_000, "owned_part_ids": ["cpu-r5-7600"]}
    )
    assert response.status_code == 200

    body = response.json()
    assert [p["id"] for p in body["owned_parts"]] == ["cpu-r5-7600"]
    matching = body["options"][1]
    assert matching["report"]["is_compatible"] is True
    assert matching["purchase_price"] == sum(
        p["price"] for p in matching["parts"] if p["id"] != "cpu-r5-7600"
    )


def test_unknown_part_returns_422() -> None:
    response = client.post("/api/builds", json={"budget": 50_000, "owned_part_ids": ["nope"]})
    assert response.status_code == 422
