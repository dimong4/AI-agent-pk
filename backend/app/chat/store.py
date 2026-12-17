"""Файловое хранилище диалогов чата с сохранением истории между запросами."""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field, TypeAdapter

from app.observability.tracker import RunMetrics
from app.rag.retriever import RagSource
from app.schemas import BuildOption
from app.services.approval import PendingAction


class ChatMessage(BaseModel):
    """Одно сообщение в диалоге чата."""

    id: str = Field(default_factory=lambda: uuid4().hex[:10])
    role: str  # "user" | "assistant"
    content: str
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    sources: list[RagSource] = Field(default_factory=list)
    builds: list[BuildOption] = Field(default_factory=list)
    pending_actions: list[PendingAction] = Field(default_factory=list)
    exchange_files: list[str] = Field(default_factory=list)
    metrics: RunMetrics | None = None
    blocked: bool = False


class ChatThread(BaseModel):
    """Один диалог (сессия) пользователя."""

    id: str = Field(default_factory=lambda: uuid4().hex[:10])
    title: str = "Новый подбор ПК"
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    messages: list[ChatMessage] = Field(default_factory=list)


class ChatStore:
    """JSON-хранилище списка диалогов."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def _load(self) -> list[ChatThread]:
        if not self._path.exists():
            return []
        raw = self._path.read_bytes()
        if not raw.strip():
            return []
        return TypeAdapter(list[ChatThread]).validate_json(raw)

    def _save(self, threads: list[ChatThread]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_bytes(TypeAdapter(list[ChatThread]).dump_json(threads, indent=2))

    def list_threads(self) -> list[ChatThread]:
        return list(reversed(self._load()))

    def create_thread(self, title: str = "Новый подбор ПК") -> ChatThread:
        threads = self._load()
        thread = ChatThread(title=title)
        threads.append(thread)
        self._save(threads)
        return thread

    def get_thread(self, chat_id: str) -> ChatThread | None:
        for thread in self._load():
            if thread.id == chat_id:
                return thread
        return None

    def append_messages(
        self, chat_id: str, new_messages: list[ChatMessage], new_title: str | None = None
    ) -> ChatThread | None:
        threads = self._load()
        for idx, thread in enumerate(threads):
            if thread.id != chat_id:
                continue
            updated = thread.model_copy(
                update={
                    "title": new_title or thread.title,
                    "messages": [*thread.messages, *new_messages],
                }
            )
            threads[idx] = updated
            self._save(threads)
            return updated
        return None

    def update_action_status(self, updated_action: PendingAction) -> None:
        """Синхронизирует статус подтверждённого/отклонённого действия внутри сообщений."""
        threads = self._load()
        changed = False
        for t_idx, thread in enumerate(threads):
            new_msgs = []
            for msg in thread.messages:
                if any(act.id == updated_action.id for act in msg.pending_actions):
                    changed = True
                    new_acts = [
                        updated_action if act.id == updated_action.id else act
                        for act in msg.pending_actions
                    ]
                    new_msgs.append(msg.model_copy(update={"pending_actions": new_acts}))
                else:
                    new_msgs.append(msg)
            if changed:
                threads[t_idx] = thread.model_copy(update={"messages": new_msgs})
        if changed:
            self._save(threads)
