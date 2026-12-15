from enum import Enum
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.agents.contracts import PickerUnavailableError
from app.agents.stubs import SocketChecker, StubCatalog, StubPicker
from app.api.auth import require_api_password
from app.api.dependencies import get_build_service
from app.schemas import BuildRequest, BuildResponse, Part, PartCategory
from app.services.build_service import AgentTimeoutError, BuildService, UnknownPartError

router = APIRouter(prefix="/api", dependencies=[Depends(require_api_password)])

Service = Annotated[BuildService, Depends(get_build_service)]


class DemoScenario(str, Enum):
    COMPATIBLE = "compatible"
    SOCKET_CONFLICT = "socket_conflict"


DEMO_PAIRS: dict[DemoScenario, tuple[str, str]] = {
    DemoScenario.COMPATIBLE: ("cpu-r5-7600", "mb-b650"),
    DemoScenario.SOCKET_CONFLICT: ("cpu-r5-7600", "mb-b760"),
}

# Демо всегда работает на заглушках, чтобы тестовые ответы не зависели от агентов.
_demo_service = BuildService(StubCatalog(), StubPicker(), SocketChecker(), timeout_s=5)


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
