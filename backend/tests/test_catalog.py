from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agents.catalog import CsvCatalog
from app.api.dependencies import get_build_service
from app.config import get_settings
from app.main import app
from app.schemas import PartCategory


@pytest.fixture
def csv_api_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("API_PASSWORD", "test-api-password")
    monkeypatch.delenv("CATALOG_CLASS", raising=False)
    monkeypatch.delenv("CATALOG_CSV_PATH", raising=False)
    monkeypatch.delenv("PICKER_CLASS", raising=False)
    monkeypatch.delenv("PICKER_SPEC_INDEX", raising=False)
    monkeypatch.delenv("CHECKER_CLASS", raising=False)
    get_settings.cache_clear()
    get_build_service.cache_clear()
    with TestClient(app, headers={"Authorization": "Bearer test-api-password"}) as client:
        yield client
    get_build_service.cache_clear()
    get_settings.cache_clear()


def test_csv_catalog_loads_all_50_parts() -> None:
    catalog = CsvCatalog()
    parts = catalog.list_parts()
    assert len(parts) == 50
    assert len(catalog.list_parts(PartCategory.CPU)) == 10
    assert len(catalog.list_parts(PartCategory.MOTHERBOARD)) == 10
    assert len(catalog.list_parts(PartCategory.GPU)) == 10
    assert len(catalog.list_parts(PartCategory.RAM)) == 5
    assert len(catalog.list_parts(PartCategory.PSU)) == 5
    assert len(catalog.list_parts(PartCategory.CASE)) == 5
    assert len(catalog.list_parts(PartCategory.STORAGE)) == 5

    for part in parts:
        assert part.price > 0
        assert part.price_source in {
            "DNS (dns-shop.ru)",
            "Ситилинк (citilink.ru)",
            "М.Видео (mvideo.ru)",
        }
        assert part.spec_url
        if part.category in (PartCategory.CPU, PartCategory.MOTHERBOARD):
            assert part.normalized_socket is not None
        else:
            assert part.socket is None

    assert {part.price_source for part in parts} == {
        "DNS (dns-shop.ru)",
        "Ситилинк (citilink.ru)",
        "М.Видео (mvideo.ru)",
    }


def test_csv_catalog_get_part() -> None:
    catalog = CsvCatalog()
    cpu = catalog.get_part("9")
    assert cpu is not None
    assert cpu.name == "AMD Ryzen 5 7600X"
    assert cpu.category == PartCategory.CPU
    assert cpu.normalized_socket == "AM5"
    assert cpu.price > 0
    assert cpu.price_source

    board = catalog.get_part("19")
    assert board is not None
    assert board.name == "Gigabyte B650 AORUS ELITE AX"
    assert board.category == PartCategory.MOTHERBOARD
    assert board.normalized_socket == "AM5"

    assert catalog.get_part("nonexistent") is None


def test_csv_catalog_defaults_empty_price_to_zero(tmp_path: Path) -> None:
    csv_file = tmp_path / "parts.csv"
    csv_file.write_text(
        "id,category,tier,name,socket,doc_url,price,price_source\np1,GPU,mid,Test GPU,,,,\n",
        encoding="utf-8",
    )
    catalog = CsvCatalog(csv_path=csv_file)
    part = catalog.get_part("p1")
    assert part is not None
    assert part.price == 0.0
    assert part.socket is None
    assert part.spec_url is None
    assert part.price_source is None


@pytest.mark.parametrize(
    ("csv_body", "match"),
    [
        (
            "id,category,tier,name,socket,doc_url,price,price_source\n"
            "1,CPU,mid,CPU A,AM5,,10000,src\n"
            "1,CPU,mid,CPU B,AM5,,12000,src\n",
            "Дублирующийся id",
        ),
        (
            "id,category,tier,name,socket,doc_url,price,price_source\n"
            ",CPU,mid,CPU A,AM5,,10000,src\n",
            "Пустой id",
        ),
    ],
)
def test_csv_catalog_rejects_invalid_ids(tmp_path: Path, csv_body: str, match: str) -> None:
    csv_file = tmp_path / "invalid.csv"
    csv_file.write_text(csv_body, encoding="utf-8")
    with pytest.raises(ValueError, match=match):
        CsvCatalog(csv_path=csv_file)


def test_csv_catalog_uses_settings_csv_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    csv_file = tmp_path / "custom.csv"
    csv_file.write_text(
        "id,category,tier,name,socket,doc_url,price,price_source\n"
        "custom-1,CPU,mid,Custom CPU,AM5,https://example.com,15000,DNS\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("CATALOG_CSV_PATH", str(csv_file))
    get_settings.cache_clear()
    try:
        catalog = CsvCatalog()
        part = catalog.get_part("custom-1")
        assert part is not None
        assert part.price == 15_000
        assert part.price_source == "DNS"
    finally:
        get_settings.cache_clear()


def test_api_default_catalog_returns_all_categories(csv_api_client: TestClient) -> None:
    all_parts = csv_api_client.get("/api/parts").json()
    assert len(all_parts) == 50
    assert all(p["price"] > 0 and p["price_source"] for p in all_parts)

    expected_counts = {
        PartCategory.CPU: 10,
        PartCategory.MOTHERBOARD: 10,
        PartCategory.GPU: 10,
        PartCategory.RAM: 5,
        PartCategory.PSU: 5,
        PartCategory.CASE: 5,
        PartCategory.STORAGE: 5,
    }
    for category, count in expected_counts.items():
        filtered = csv_api_client.get("/api/parts", params={"category": category.value}).json()
        assert len(filtered) == count


def test_api_builds_with_csv_catalog_and_owned_cpu(csv_api_client: TestClient) -> None:
    response = csv_api_client.post("/api/builds", json={"budget": 40_000, "owned_part_ids": ["9"]})
    assert response.status_code == 200
    body = response.json()
    assert [p["id"] for p in body["owned_parts"]] == ["9"]
    assert body["message"] is None
    assert len(body["options"]) == 2

    matching = body["options"][0]
    assert matching["report"]["is_compatible"] is True
    assert matching["purchase_price"] == sum(
        p["price"] for p in matching["parts"] if p["id"] != "9"
    )
    board = next(p for p in matching["parts"] if p["category"] == "motherboard")
    assert board["socket"] == "AM5"


def test_api_builds_two_budgets_with_csv_catalog(csv_api_client: TestClient) -> None:
    affordable = csv_api_client.post("/api/builds", json={"budget": 40_000, "owned_part_ids": []})
    assert affordable.status_code == 200
    affordable_body = affordable.json()
    assert len(affordable_body["options"]) == 3
    assert affordable_body["message"] is None
    assert affordable_body["options"][0]["purchase_price"] == 36_672
    assert all(opt["report"]["is_compatible"] for opt in affordable_body["options"])

    too_low = csv_api_client.post("/api/builds", json={"budget": 30_000, "owned_part_ids": []})
    assert too_low.status_code == 200
    too_low_body = too_low.json()
    assert too_low_body["options"] == []
    assert "Недостаточно бюджета (30 000 ₽)" in too_low_body["message"]
    assert "Intel Core i5-14400F + ASUS TUF GAMING B760-PLUS WIFI" in too_low_body["message"]
    assert "36 672 ₽" in too_low_body["message"]
    assert "6 672 ₽" in too_low_body["message"]


def test_api_builds_detects_socket_conflict_for_owned_csv_parts(
    csv_api_client: TestClient,
) -> None:
    response = csv_api_client.post(
        "/api/builds", json={"budget": 150_000, "owned_part_ids": ["9", "13"]}
    )
    assert response.status_code == 200
    options = response.json()["options"]
    assert len(options) == 1
    report = options[0]["report"]
    assert report["is_compatible"] is False
    assert report["issues"][0]["part_ids"] == ["9", "13"]
    assert "AMD Ryzen 5 7600X" in report["issues"][0]["message"]
    assert "ASUS TUF GAMING B760-PLUS WIFI" in report["issues"][0]["message"]
