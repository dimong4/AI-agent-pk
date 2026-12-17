from enum import Enum
from http import HTTPStatus
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.agents.contracts import PickerUnavailableError
from app.agents.orchestrator import MultiAgentChatOrchestrator
from app.agents.stubs import SocketChecker, StubCatalog, StubPicker
from app.api.auth import require_api_password
from app.api.dependencies import (
    get_approval_service,
    get_build_service,
    get_chat_orchestrator,
    get_chat_store,
    get_memory_store,
)
from app.chat.store import ChatMessage, ChatStore, ChatThread
from app.config import get_settings
from app.memory.store import MemoryItem, MemoryStore
from app.schemas import BuildRequest, BuildResponse, Part, PartCategory
from app.services.approval import ApprovalError, ApprovalService, PendingAction
from app.services.build_service import AgentTimeoutError, BuildService, UnknownPartError

router = APIRouter(prefix="/api", dependencies=[Depends(require_api_password)])

Service = Annotated[BuildService, Depends(get_build_service)]
Chats = Annotated[ChatStore, Depends(get_chat_store)]
Memory = Annotated[MemoryStore, Depends(get_memory_store)]
Approvals = Annotated[ApprovalService, Depends(get_approval_service)]
Orchestrator = Annotated[MultiAgentChatOrchestrator, Depends(get_chat_orchestrator)]


class DemoScenario(str, Enum):
    COMPATIBLE = "compatible"
    SOCKET_CONFLICT = "socket_conflict"


DEMO_PAIRS: dict[DemoScenario, tuple[str, str]] = {
    DemoScenario.COMPATIBLE: ("cpu-r5-7600", "mb-b650"),
    DemoScenario.SOCKET_CONFLICT: ("cpu-r5-7600", "mb-b760"),
}

# Демо всегда работает на заглушках, чтобы тестовые ответы не зависели от агентов.
_demo_service = BuildService(StubCatalog(), StubPicker(), SocketChecker(), timeout_s=5)


class CreateChatRequest(BaseModel):
    title: str = Field(default="Новый подбор ПК", min_length=1, max_length=120)


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


class ChatTurnResponse(BaseModel):
    thread: ChatThread
    reply: ChatMessage


class UpsertMemoryRequest(BaseModel):
    key: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=120)
    value: str = Field(min_length=1, max_length=500)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/parts")
async def list_parts(service: Service, category: PartCategory | None = None) -> list[Part]:
    return service.catalog.list_parts(category)


@router.post("/builds")
async def create_build(request: BuildRequest, service: Service) -> BuildResponse:
    try:
        return await service.build(request)
    except UnknownPartError as exc:
        raise HTTPException(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc)) from exc
    except PickerUnavailableError as exc:
        raise HTTPException(HTTPStatus.SERVICE_UNAVAILABLE, str(exc)) from exc
    except AgentTimeoutError as exc:
        raise HTTPException(HTTPStatus.GATEWAY_TIMEOUT, str(exc)) from exc


@router.get("/demo/{scenario}")
async def demo(scenario: DemoScenario) -> BuildResponse:
    """Фиксированные тестовые ответы — не зависят от подключённых агентов."""
    parts = _demo_service.resolve_parts(list(DEMO_PAIRS[scenario]))
    option = await _demo_service.make_option("Тестовая пара", parts, parts)
    return BuildResponse(owned_parts=[], options=[option])


@router.get("/chats")
async def list_chats(chats: Chats) -> list[ChatThread]:
    return chats.list_threads()


@router.post("/chats")
async def create_chat(body: CreateChatRequest, chats: Chats) -> ChatThread:
    return chats.create_thread(title=body.title)


@router.get("/chats/{chat_id}")
async def get_chat(chat_id: str, chats: Chats) -> ChatThread:
    thread = chats.get_thread(chat_id)
    if thread is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Диалог не найден")
    return thread


@router.post("/chats/{chat_id}/messages")
async def send_chat_message(
    chat_id: str,
    body: SendMessageRequest,
    chats: Chats,
    orchestrator: Orchestrator,
) -> ChatTurnResponse:
    thread = chats.get_thread(chat_id)
    if thread is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Диалог не найден")

    user_msg = ChatMessage(role="user", content=body.content.strip())
    reply_msg = await orchestrator.process_turn(chat_id, user_msg.content, thread.messages)
    new_title = (
        user_msg.content[:42] + ("…" if len(user_msg.content) > 42 else "")
        if not thread.messages
        else None
    )
    updated = chats.append_messages(chat_id, [user_msg, reply_msg], new_title=new_title)
    assert updated is not None
    return ChatTurnResponse(thread=updated, reply=reply_msg)


@router.get("/memory")
async def list_memory(memory: Memory) -> list[MemoryItem]:
    return memory.list_items()


@router.put("/memory/{item_id}")
async def upsert_memory(item_id: str, body: UpsertMemoryRequest, memory: Memory) -> MemoryItem:
    return memory.upsert(item_id=item_id, key=body.key, label=body.label, value=body.value)


@router.delete("/memory/{item_id}")
async def delete_memory(item_id: str, memory: Memory) -> dict[str, bool]:
    if not memory.delete(item_id):
        raise HTTPException(HTTPStatus.NOT_FOUND, "Запись памяти не найдена")
    return {"deleted": True}


@router.post("/actions/{action_id}/confirm")
async def confirm_action(action_id: str, approvals: Approvals, chats: Chats) -> PendingAction:
    try:
        action = approvals.confirm(action_id)
    except ApprovalError as exc:
        raise HTTPException(HTTPStatus.NOT_FOUND, str(exc)) from exc
    chats.update_action_status(action)
    return action


@router.post("/actions/{action_id}/reject")
async def reject_action(action_id: str, approvals: Approvals, chats: Chats) -> PendingAction:
    try:
        action = approvals.reject(action_id)
    except ApprovalError as exc:
        raise HTTPException(HTTPStatus.NOT_FOUND, str(exc)) from exc
    chats.update_action_status(action)
    return action


@router.get("/exchange/{filename}")
async def read_exchange_file(filename: str) -> dict[str, str]:
    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.endswith(".md"):
        raise HTTPException(HTTPStatus.BAD_REQUEST, "Некорректное имя файла обмена")
    target = get_settings().runtime_dir / "agent_exchange" / safe_name
    if not target.exists():
        raise HTTPException(HTTPStatus.NOT_FOUND, "Файл обмена не найден")
    return {"filename": safe_name, "content": target.read_text(encoding="utf-8")}
