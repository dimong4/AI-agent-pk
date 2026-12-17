from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agents.stubs import STUB_PARTS, StubCatalog
from app.api.dependencies import get_build_service
from app.config import get_settings
from app.main import app

SPEC_INDEX = Path(__file__).with_name("fixtures") / "picker_specs.json"


class MixedCaseCatalog(StubCatalog):
    def __init__(self) -> None:
        super().__init__(
            part.model_copy(update={"socket": " am5 "}) if part.id == "mb-b650" else part
            for part in STUB_PARTS
        )


@pytest.fixture
def picker_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("API_PASSWORD", "test-api-password")
    monkeypatch.setenv("CATALOG_CLASS", "app.agents.stubs:StubCatalog")
    monkeypatch.setenv("CHECKER_CLASS", "app.agents.stubs:SocketChecker")
    monkeypatch.setenv("PICKER_CLASS", "app.agents.picker:RagPicker")
    monkeypatch.setenv("PICKER_SPEC_INDEX", str(SPEC_INDEX))
    monkeypatch.setenv("PICKER_USE_YANDEX", "false")
    get_settings.cache_clear()
    get_build_service.cache_clear()
    with TestClient(app, headers={"Authorization": "Bearer test-api-password"}) as client:
        yield client
    get_build_service.cache_clear()
    get_settings.cache_clear()


def test_picks_board_within_purchase_budget(picker_client: TestClient) -> None:
    response = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": ["cpu-r5-7600"]}
    )
    assert response.status_code == 200
    (option,) = response.json()["options"]
    assert [part["id"] for part in option["parts"]] == ["cpu-r5-7600", "mb-b650"]
    assert option["purchase_price"] == 17_000
    assert option["report"]["is_compatible"] is True


def test_passes_owned_conflict_to_checker(picker_client: TestClient) -> None:
    response = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": ["cpu-r5-7600", "mb-b760"]}
    )
    assert response.status_code == 200
    (option,) = response.json()["options"]
    assert option["purchase_price"] == 0
    assert option["report"]["is_compatible"] is False


@pytest.mark.parametrize("price,currency", [(16_999, "RUB"), (50_000, "USD")])
def test_rejects_unaffordable_or_unsupported_budget(
    picker_client: TestClient, price: int, currency: str
) -> None:
    response = picker_client.post(
        "/api/builds",
        json={"budget": price, "currency": currency, "owned_part_ids": ["cpu-r5-7600"]},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["options"] == []
    assert body["message"]


@pytest.mark.parametrize("owned_part_ids", [["cpu-r5-7600"], ["cpu-r5-7600", "mb-b650"]])
def test_missing_specifications_prevent_confirmation(
    picker_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    owned_part_ids: list[str],
) -> None:
    empty_index = tmp_path / "empty.json"
    empty_index.write_text("[]", encoding="utf-8")
    monkeypatch.setenv("PICKER_SPEC_INDEX", str(empty_index))
    response = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": owned_part_ids}
    )
    assert response.status_code == 503
    assert "недостаточно данных" in response.json()["detail"]


@pytest.mark.parametrize("contents", [None, "{}"])
def test_bad_index_leaves_catalog_and_known_conflict_available(
    picker_client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, contents: str | None
) -> None:
    index = tmp_path / "index.json"
    if contents is not None:
        index.write_text(contents, encoding="utf-8")
    monkeypatch.setenv("PICKER_SPEC_INDEX", str(index))
    assert picker_client.get("/api/parts").status_code == 200
    response = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": ["cpu-r5-7600"]}
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "Индекс спецификаций недоступен."
    conflict = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": ["cpu-r5-7600", "mb-b760"]}
    )
    assert conflict.status_code == 200
    assert conflict.json()["options"][0]["report"]["is_compatible"] is False


def test_socket_normalization_applies_to_picker_and_checker(
    picker_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CATALOG_CLASS", "tests.test_picker:MixedCaseCatalog")
    response = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": ["cpu-r5-7600"]}
    )
    assert response.status_code == 200
    (option,) = response.json()["options"]
    assert option["report"]["is_compatible"] is True
    assert option["report"]["issues"][0]["status"] == "ok"
