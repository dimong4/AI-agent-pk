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
        options = []
        missing_evidence = False
        for cpu, board in product(cpus, boards):
            purchase = [part for part in (cpu, board) if part.id not in owned_by_id]
            price = sum(part.price for part in purchase)
            if price > request.budget or self._has_socket_conflict(cpu, board):
                continue
            if not all(self._has_socket_evidence(part) for part in (cpu, board)):
                missing_evidence = True
                continue
            options.append(PurchaseOption(tuple(part.id for part in purchase), price))

        shortlist = sorted(set(options), key=lambda option: (option.price, option.ids))[:3]
        if not shortlist and missing_evidence:
            raise PickerUnavailableError(MISSING_SOCKET_EVIDENCE)
        if self._settings.picker_use_yandex and len(shortlist) > 1:
            selected = await choose_option(shortlist, self._settings)
            if selected is not None:
                shortlist.insert(0, shortlist.pop(selected))
        return [list(option.ids) for option in shortlist]

    def _has_socket_evidence(self, part: Part) -> bool:
        evidence = self._specifications.find_socket(part.id)
        return evidence is not None and evidence.socket == part.normalized_socket

    @staticmethod
    def _has_socket_conflict(cpu: Part, board: Part) -> bool:
        cpu_socket, board_socket = cpu.normalized_socket, board.normalized_socket
        return cpu_socket is not None and board_socket is not None and cpu_socket != board_socket
