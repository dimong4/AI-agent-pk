from functools import lru_cache

from app.agents.orchestrator import MultiAgentChatOrchestrator
from app.agents.registry import instantiate
from app.chat.store import ChatStore
from app.config import get_settings
from app.mcp.client import McpCatalogClient
from app.memory.store import MemoryStore
from app.services.approval import ApprovalService
from app.services.build_service import BuildService


@lru_cache
def get_build_service() -> BuildService:
    settings = get_settings()
    catalog = instantiate(settings.catalog_class)
    return BuildService(
        catalog=catalog,
        picker=instantiate(settings.picker_class, catalog=catalog),
        checker=instantiate(settings.checker_class, catalog=catalog),
        timeout_s=settings.agent_timeout_s,
    )


def get_memory_store() -> MemoryStore:
    settings = get_settings()
    return MemoryStore(settings.runtime_dir / "user_memory.json")


def get_approval_service() -> ApprovalService:
    settings = get_settings()
    return ApprovalService(
        actions_path=settings.runtime_dir / "pending_actions.json",
        memory_store=get_memory_store(),
    )


def get_chat_store() -> ChatStore:
    settings = get_settings()
    return ChatStore(settings.runtime_dir / "chats.json")


def get_chat_orchestrator() -> MultiAgentChatOrchestrator:
    settings = get_settings()
    build_service = get_build_service()
    return MultiAgentChatOrchestrator(
        catalog=build_service.catalog,
        mcp_client=McpCatalogClient(timeout_s=min(settings.agent_timeout_s, 15.0)),
        memory_store=get_memory_store(),
        approval_service=get_approval_service(),
        settings=settings,
    )
