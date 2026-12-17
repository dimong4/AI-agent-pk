import asyncio
import logging
import time
from collections.abc import Awaitable
from typing import TypeVar

from app.agents.contracts import Catalog, Checker, Picker
from app.agents.full_builder import (
    check_full_compatibility,
    explain_empty_full_build,
    pick_full_builds,
)
from app.schemas import BuildOption, BuildRequest, BuildResponse, Currency, Part

logger = logging.getLogger(__name__)

T = TypeVar("T")


class UnknownPartError(LookupError):
    def __init__(self, part_id: str) -> None:
        super().__init__(f"Деталь {part_id!r} не найдена в каталоге")
        self.part_id = part_id


class AgentTimeoutError(TimeoutError):
    pass


class BuildService:
    """Склеивает каталог, подборщика и проверяющего в один сценарий."""

    def __init__(
        self, catalog: Catalog, picker: Picker, checker: Checker, timeout_s: float
    ) -> None:
        self._catalog = catalog
        self._picker = picker
        self._checker = checker
        self._timeout_s = timeout_s

    @property
    def catalog(self) -> Catalog:
        return self._catalog

    def resolve_parts(self, part_ids: list[str]) -> list[Part]:
        parts = []
        for part_id in part_ids:
            part = self._catalog.get_part(part_id)
            if part is None:
                raise UnknownPartError(part_id)
            parts.append(part)
        return parts

    async def build(self, request: BuildRequest) -> BuildResponse:
        owned = self.resolve_parts(request.owned_part_ids)
        if request.full_build:
            return await self._build_full(request, owned)

        candidates = await self._call("picker", self._picker.pick(request, owned))

        options = []
        for index, part_ids in enumerate(candidates, start=1):
            to_buy = self.resolve_parts(part_ids)
            options.append(await self.make_option(f"Вариант {index}", owned + to_buy, to_buy))
        message: str | None = None
        if not options:
            explainer = getattr(self._picker, "explain_empty", None)
            if callable(explainer):
                message = explainer(request, owned)
            if not message:
                message = "Подходящих вариантов сборки не найдено."
        return BuildResponse(owned_parts=owned, options=options, message=message)

    async def _build_full(self, request: BuildRequest, owned: list[Part]) -> BuildResponse:
        """Подбор полной 7-детальной сборки (CPU, плата, RAM, GPU, БП, корпус, SSD)."""
        if owned:
            owned_report = check_full_compatibility(owned)
            if not owned_report.is_compatible:
                return BuildResponse(
                    owned_parts=owned,
                    options=[
                        BuildOption(
                            title="Вариант 1",
                            parts=owned,
                            purchase_price=0.0,
                            report=owned_report,
                        )
                    ],
                )

        if request.currency != Currency.RUB:
            return BuildResponse(
                owned_parts=owned,
                options=[],
                message=(
                    f"Полный подбор поддерживает только бюджет в рублях (RUB), "
                    f"передана валюта {request.currency.value}."
                ),
            )

        plan = pick_full_builds(
            catalog=self._catalog,
            budget_rub=request.budget,
            owned=owned,
        )
        owned_ids = {p.id for p in owned}
        options: list[BuildOption] = []
        for index, part_ids in enumerate(plan.candidate_id_lists, start=1):
            all_parts = self.resolve_parts(part_ids)
            to_buy = [p for p in all_parts if p.id not in owned_ids]
            report = check_full_compatibility(all_parts)
            options.append(
                BuildOption(
                    title=f"Вариант {index}",
                    parts=all_parts,
                    purchase_price=sum(p.price for p in to_buy),
                    report=report,
                )
            )

        message = None if options else explain_empty_full_build(request, owned, plan)
        return BuildResponse(owned_parts=owned, options=options, message=message)

    async def make_option(self, title: str, parts: list[Part], to_buy: list[Part]) -> BuildOption:
        report = await self._call("checker", self._checker.check(parts))
        return BuildOption(
            title=title,
            parts=parts,
            purchase_price=sum(part.price for part in to_buy),
            report=report,
        )

    async def _call(self, agent: str, coro: Awaitable[T]) -> T:
        started = time.perf_counter()
        try:
            result = await asyncio.wait_for(coro, timeout=self._timeout_s)
        except asyncio.TimeoutError as exc:
            logger.warning("agent=%s timeout after %.1fs", agent, self._timeout_s)
            raise AgentTimeoutError(f"Агент {agent} не ответил за {self._timeout_s:.0f} с") from exc
        logger.info("agent=%s ok in %.2fs", agent, time.perf_counter() - started)
        return result
