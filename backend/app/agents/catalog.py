"""Каталог комплектующих, загружаемый из CSV-файла."""

import csv
from pathlib import Path

from app.config import get_settings
from app.schemas import Part, PartCategory

DEFAULT_CSV_PATH = Path(__file__).resolve().parents[3] / "data" / "components.csv"


def _load_parts(path: Path) -> dict[str, Part]:
    parts: dict[str, Part] = {}
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            part_id = row["id"].strip()
            if not part_id:
                raise ValueError(f"Пустой id комплектующего в {path}")
            if part_id in parts:
                raise ValueError(f"Дублирующийся id комплектующего {part_id!r} в {path}")
            raw_price = (row.get("price") or "").strip()
            parts[part_id] = Part(
                id=part_id,
                category=PartCategory(row["category"].strip().lower()),
                name=row["name"].strip(),
                price=float(raw_price) if raw_price else 0.0,
                socket=(row.get("socket") or "").strip() or None,
                spec_url=(row.get("doc_url") or "").strip() or None,
                price_source=(row.get("price_source") or "").strip() or None,
            )
    return parts


class CsvCatalog:
    """Каталог комплектующих на основе CSV-таблицы."""

    def __init__(self, csv_path: Path | None = None) -> None:
        path = csv_path or get_settings().catalog_csv_path or DEFAULT_CSV_PATH
        self._parts = _load_parts(path)

    def get_part(self, part_id: str) -> Part | None:
        return self._parts.get(part_id)

    def list_parts(self, category: PartCategory | None = None) -> list[Part]:
        parts = self._parts.values()
        return [p for p in parts if category is None or p.category == category]
