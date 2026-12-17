import pytest
from fastapi.testclient import TestClient

from app.agents.stubs import SocketChecker, StubCatalog, StubPicker
from app.api.dependencies import get_build_service
from app.config import Settings, get_settings
from app.main import app
from app.services.build_service import BuildService


@pytest.fixture
def auth_client(monkeypatch: pytest.MonkeyPatch):
    catalog = StubCatalog()
    service = BuildService(catalog, StubPicker(catalog), SocketChecker(), timeout_s=5)
    monkeypatch.setitem(app.dependency_overrides, get_build_service, lambda: service)
    get_settings.cache_clear()
    with TestClient(app) as client:
        yield client
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("method", "url", "payload"),
    [
        ("GET", "/api/health", None),
        ("GET", "/api/parts", None),
        ("GET", "/api/demo/compatible", None),
        ("POST", "/api/builds", {"budget": 100_000, "owned_part_ids": []}),
    ],
)
def test_api_requires_password(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    url: str,
    payload: dict | None,
) -> None:
    monkeypatch.setenv("API_PASSWORD", "super-secret")
    response = auth_client.request(method, url, json=payload)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "header",
    [
        "Bearer wrong-password",
        "Basic c3VwZXItc2VjcmV0",
        "super-secret",
    ],
)
def test_api_rejects_invalid_credentials(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    header: str,
) -> None:
    monkeypatch.setenv("API_PASSWORD", "super-secret")
    response = auth_client.get("/api/parts", headers={"Authorization": header})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("configured_password", [None, ""])
def test_api_fails_closed_when_password_not_configured(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    configured_password: str | None,
) -> None:
    monkeypatch.setattr(
        "app.api.auth.get_settings",
        lambda: Settings(_env_file=None, api_password=configured_password),
    )
    response = auth_client.get("/api/health", headers={"Authorization": "Bearer anything"})
    assert response.status_code == 503


@pytest.mark.parametrize("password", ["super-secret", "P@ssw0rd_123!"])
def test_api_allows_valid_password(
    auth_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    password: str,
) -> None:
    monkeypatch.setenv("API_PASSWORD", password)
    response = auth_client.get("/api/health", headers={"Authorization": f"Bearer {password}"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_docs_disabled_by_default(auth_client: TestClient, path: str) -> None:
    response = auth_client.get(path)
    assert response.status_code == 404
