"""Долговременная память пользователя (сохраняется между чатами и перезапусками)."""

from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field, TypeAdapter


class MemoryItem(BaseModel):
    """Один факт или предпочтение пользователя в долговременной памяти."""

    id: str
    key: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=500)
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )


class MemoryStore:
    """JSON-хранилище долговременной памяти пользователя."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def list_items(self) -> list[MemoryItem]:
        if not self._path.exists():
            return []
        raw = self._path.read_bytes()
        if not raw.strip():
            return []
        return TypeAdapter(list[MemoryItem]).validate_json(raw)

    def _save_items(self, items: list[MemoryItem]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_bytes(TypeAdapter(list[MemoryItem]).dump_json(items, indent=2))

    def upsert(self, item_id: str, key: str, label: str, value: str) -> MemoryItem:
        items = self.list_items()
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        new_item = MemoryItem(id=item_id, key=key, label=label, value=value, updated_at=now)
        for idx, existing in enumerate(items):
            if existing.id == item_id or existing.key == key:
                new_item = MemoryItem(
                    id=existing.id, key=key, label=label, value=value, updated_at=now
                )
                items[idx] = new_item
                self._save_items(items)
                return new_item
        items.append(new_item)
        self._save_items(items)
        return new_item

    def delete(self, item_id: str) -> bool:
        items = self.list_items()
        filtered = [item for item in items if item.id != item_id]
        if len(filtered) == len(items):
            return False
        self._save_items(filtered)
        return True
