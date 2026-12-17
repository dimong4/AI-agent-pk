"""Подтверждения пользователя перед записью в память и значимыми действиями."""

import logging
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, TypeAdapter

from app.memory.store import MemoryStore

logger = logging.getLogger(__name__)


class ActionStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class PendingAction(BaseModel):
    """Ожидающее подтверждения действие агента."""

    id: str = Field(default_factory=lambda: uuid4().hex[:10])
    action_type: str  # "save_memory" | "save_build_plan"
    summary: str
    payload: dict[str, Any]
    status: ActionStatus = ActionStatus.PENDING
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    resolved_at: str | None = None


class ApprovalError(LookupError):
    """Ошибка поиска или повторного применения действия."""


class ApprovalService:
    """Кодовый шлюз подтверждения: без согласия пользователя запись в память невозможна."""

    def __init__(self, actions_path: Path, memory_store: MemoryStore) -> None:
        self._path = actions_path
        self._memory = memory_store

    def _load(self) -> list[PendingAction]:
        if not self._path.exists():
            return []
        raw = self._path.read_bytes()
        if not raw.strip():
            return []
        return TypeAdapter(list[PendingAction]).validate_json(raw)

    def _save(self, actions: list[PendingAction]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_bytes(TypeAdapter(list[PendingAction]).dump_json(actions, indent=2))

    def list_actions(self) -> list[PendingAction]:
        return self._load()

    def propose_memory_write(
        self, key: str, label: str, value: str, summary: str | None = None
    ) -> PendingAction:
        """Создаёт заявку на запись в память; сама память при этом не изменяется."""
        actions = self._load()
        # Если уже есть ожидающее действие с тем же ключом и значением, переиспользуем его
        for action in actions:
            if (
                action.status == ActionStatus.PENDING
                and action.action_type == "save_memory"
                and action.payload.get("key") == key
                and action.payload.get("value") == value
            ):
                return action

        action = PendingAction(
            action_type="save_memory",
            summary=summary or f"Сохранить в память: {label} — {value}",
            payload={"key": key, "label": label, "value": value},
        )
        actions.append(action)
        self._save(actions)
        logger.info(
            "approval.proposed action_id=%s type=%s key=%s", action.id, action.action_type, key
        )
        return action

    def confirm(self, action_id: str) -> PendingAction:
        """Выполняет отложенное действие строго после подтверждения пользователем."""
        actions = self._load()
        for idx, action in enumerate(actions):
            if action.id != action_id:
                continue
            if action.status != ActionStatus.PENDING:
                raise ApprovalError(f"Действие {action_id} уже обработано ({action.status.value}).")
            if action.action_type == "save_memory":
                key = str(action.payload["key"])
                label = str(action.payload["label"])
                value = str(action.payload["value"])
                self._memory.upsert(item_id=key, key=key, label=label, value=value)
            action = action.model_copy(
                update={
                    "status": ActionStatus.APPROVED,
                    "resolved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }
            )
            actions[idx] = action
            self._save(actions)
            logger.info("approval.confirmed action_id=%s type=%s", action.id, action.action_type)
            return action
        raise ApprovalError(f"Действие {action_id} не найдено.")

    def reject(self, action_id: str) -> PendingAction:
        """Отклоняет действие без изменения долговременной памяти."""
        actions = self._load()
        for idx, action in enumerate(actions):
            if action.id != action_id:
                continue
            if action.status != ActionStatus.PENDING:
                raise ApprovalError(f"Действие {action_id} уже обработано ({action.status.value}).")
            action = action.model_copy(
                update={
                    "status": ActionStatus.REJECTED,
                    "resolved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }
            )
            actions[idx] = action
            self._save(actions)
            logger.info("approval.rejected action_id=%s type=%s", action.id, action.action_type)
            return action
        raise ApprovalError(f"Действие {action_id} не найдено.")
