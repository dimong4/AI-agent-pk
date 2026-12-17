import logging
from functools import cached_property
from itertools import product

from pydantic import ValidationError

from app.agents.contracts import Catalog, PickerUnavailableError
from app.agents.specifications import SpecificationIndex
from app.agents.yandex_picker import PurchaseOption, choose_option
from app.config import get_settings
from app.schemas import BuildRequest, Currency, Part, PartCategory

logger = logging.getLogger(__name__)

MISSING_SOCKET_EVIDENCE = "В спецификациях недостаточно данных для подтверждения сокетов."


def _format_rub(value: float) -> str:
    return f"{round(value):,}".replace(",", " ") + " ₽"


class RagPicker:
    """Подбирает покупки CPU и платы по бюджету и спецификациям сокетов."""

    def __init__(self, catalog: Catalog, specifications: SpecificationIndex | None = None) -> None:
        self._catalog = catalog
        self._settings = get_settings()
        self._provided_index = specifications

    @cached_property
    def _specifications(self) -> SpecificationIndex:
        if self._provided_index is not None:
            return self._provided_index
        path = self._settings.picker_spec_index
        if path is None:
            return SpecificationIndex([])
        try:
            return SpecificationIndex.from_json(path)
        except (OSError, ValidationError) as exc:
            logger.warning("Не удалось загрузить индекс спецификаций (%s)", type(exc).__name__)
            raise PickerUnavailableError("Индекс спецификаций недоступен.") from None

    async def pick(self, request: BuildRequest, owned: list[Part]) -> list[list[str]]:
        owned_by_id = {part.id: part for part in owned}
        cpus = [part for part in owned_by_id.values() if part.category == PartCategory.CPU]
        boards = [
            part for part in owned_by_id.values() if part.category == PartCategory.MOTHERBOARD
        ]
        if len(cpus) > 1 or len(boards) > 1:
            return []
        if cpus and boards:
            cpu, board = cpus[0], boards[0]
            if not self._has_socket_conflict(cpu, board) and not all(
                self._has_socket_evidence(part) for part in (cpu, board)
            ):
                raise PickerUnavailableError(MISSING_SOCKET_EVIDENCE)
            return [[]]
        if request.currency != Currency.RUB:
            return []

        cpus = cpus or self._catalog.list_parts(PartCategory.CPU)
        boards = boards or self._catalog.list_parts(PartCategory.MOTHERBOARD)
        compatible, missing_evidence = self._compatible_options(owned_by_id, cpus, boards)
        affordable = [option for option in compatible if option.price <= request.budget]

        shortlist = sorted(set(affordable), key=lambda option: (option.price, option.ids))[:3]
        if not shortlist and missing_evidence and not compatible:
            raise PickerUnavailableError(MISSING_SOCKET_EVIDENCE)
        if self._settings.picker_use_yandex and len(shortlist) > 1:
            selected = await choose_option(shortlist, self._settings)
            if selected is not None:
                shortlist.insert(0, shortlist.pop(selected))
        return [list(option.ids) for option in shortlist]

    def explain_empty(self, request: BuildRequest, owned: list[Part]) -> str:
        """Объясняет пользователю, почему не удалось подобрать ни одного варианта."""
        owned_by_id = {part.id: part for part in owned}
        cpus = [part for part in owned_by_id.values() if part.category == PartCategory.CPU]
        boards = [
            part for part in owned_by_id.values() if part.category == PartCategory.MOTHERBOARD
        ]
        if len(cpus) > 1 or len(boards) > 1:
            return (
                "Выберите не более одного процессора и одной материнской платы "
                "среди уже имеющихся деталей."
            )
        if request.currency != Currency.RUB:
            return (
                f"Подбор поддерживает только бюджет в рублях (RUB), "
                f"передана валюта {request.currency.value}."
            )

        compatible, _ = self._compatible_options(
            owned_by_id,
            cpus or self._catalog.list_parts(PartCategory.CPU),
            boards or self._catalog.list_parts(PartCategory.MOTHERBOARD),
        )
        if not compatible:
            return (
                "В каталоге не найдено совместимой пары процессора и материнской платы "
                "для выбранных комплектующих."
            )

        cheapest = min(compatible, key=lambda option: (option.price, option.ids))
        shortfall = cheapest.price - request.budget
        names = " + ".join(
            part.name for part_id in cheapest.ids if (part := self._catalog.get_part(part_id))
        )
        if cpus:
            return (
                f"Недостаточно бюджета ({_format_rub(request.budget)}): самая доступная "
                f"совместимая плата под {cpus[0].name} ({cpus[0].normalized_socket}) — "
                f"{names} за {_format_rub(cheapest.price)} (не хватает {_format_rub(shortfall)})."
            )
        if boards:
            return (
                f"Недостаточно бюджета ({_format_rub(request.budget)}): самый доступный "
                f"совместимый процессор под {boards[0].name} ({boards[0].normalized_socket}) — "
                f"{names} за {_format_rub(cheapest.price)} (не хватает {_format_rub(shortfall)})."
            )
        return (
            f"Недостаточно бюджета ({_format_rub(request.budget)}): минимальная совместимая "
            f"сборка ({names}) стоит {_format_rub(cheapest.price)} — "
            f"не хватает {_format_rub(shortfall)}."
        )

    def _compatible_options(
        self, owned_by_id: dict[str, Part], cpus: list[Part], boards: list[Part]
    ) -> tuple[list[PurchaseOption], bool]:
        options: list[PurchaseOption] = []
        missing_evidence = False
        for cpu, board in product(cpus, boards):
            if self._has_socket_conflict(cpu, board):
                continue
            if not all(self._has_socket_evidence(part) for part in (cpu, board)):
                missing_evidence = True
                continue
            purchase = [part for part in (cpu, board) if part.id not in owned_by_id]
            price = sum(part.price for part in purchase)
            options.append(PurchaseOption(tuple(part.id for part in purchase), price))
        return options, missing_evidence

    def _has_socket_evidence(self, part: Part) -> bool:
        evidence = self._specifications.find_socket(part.id)
        return evidence is not None and evidence.socket == part.normalized_socket

    @staticmethod
    def _has_socket_conflict(cpu: Part, board: Part) -> bool:
        cpu_socket, board_socket = cpu.normalized_socket, board.normalized_socket
        return cpu_socket is not None and board_socket is not None and cpu_socket != board_socket
