from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_build_service
from app.config import get_settings
from app.main import app

SPEC_INDEX = Path(__file__).with_name("fixtures") / "picker_specs.json"


@pytest.fixture
def picker_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PICKER_CLASS", "app.agents.picker:RagPicker")
    monkeypatch.setenv("PICKER_SPEC_INDEX", str(SPEC_INDEX))
    monkeypatch.setenv("PICKER_USE_YANDEX", "false")
    get_settings.cache_clear()
    get_build_service.cache_clear()
    with TestClient(app) as client:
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
    assert response.json()["options"] == []


def test_missing_specifications_block_purchase(
    picker_client: TestClient, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    empty_index = tmp_path / "empty.json"
    empty_index.write_text("[]", encoding="utf-8")
    monkeypatch.setenv("PICKER_SPEC_INDEX", str(empty_index))
    response = picker_client.post(
        "/api/builds", json={"budget": 17_000, "owned_part_ids": ["cpu-r5-7600"]}
    )
    assert response.status_code == 200
    assert response.json()["options"] == []
