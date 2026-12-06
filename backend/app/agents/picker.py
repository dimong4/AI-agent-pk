import logging
from itertools import product

from app.agents.contracts import Catalog
from app.agents.specifications import SpecificationIndex
from app.agents.yandex_picker import PurchaseOption, choose_option
from app.config import get_settings
from app.schemas import BuildRequest, Currency, Part, PartCategory

logger = logging.getLogger(__name__)


class RagPicker:
    """Подбирает покупки CPU и платы по бюджету и спецификациям сокетов."""

    def __init__(self, catalog: Catalog, specifications: SpecificationIndex | None = None) -> None:
        self._catalog = catalog
        self._settings = get_settings()
        path = self._settings.picker_spec_index
        if specifications is not None:
            self._specifications = specifications
        elif path is not None:
            self._specifications = SpecificationIndex.from_json(path)
        else:
            self._specifications = SpecificationIndex([])

    async def pick(self, request: BuildRequest, owned: list[Part]) -> list[list[str]]:
        owned_by_id = {part.id: part for part in owned}
        cpus = [part for part in owned_by_id.values() if part.category == PartCategory.CPU]
        boards = [
            part for part in owned_by_id.values() if part.category == PartCategory.MOTHERBOARD
        ]
        if len(cpus) > 1 or len(boards) > 1:
            return []
        if cpus and boards:
            # Передаём имеющуюся пару проверяющему без новых покупок.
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
            if price > request.budget or cpu.socket != board.socket:
                continue
            if not all(self._has_socket_evidence(part) for part in (cpu, board)):
                missing_evidence = True
                continue
            options.append(PurchaseOption(tuple(part.id for part in purchase), price))

        shortlist = sorted(set(options), key=lambda option: (option.price, option.ids))[:3]
        if missing_evidence:
            logger.info("Пропущены варианты без согласованных сведений о сокете")
        if self._settings.picker_use_yandex and len(shortlist) > 1:
            selected = await choose_option(shortlist, self._settings)
            if selected is not None:
                shortlist.insert(0, shortlist.pop(selected))
        return [list(option.ids) for option in shortlist]

    def _has_socket_evidence(self, part: Part) -> bool:
        evidence = self._specifications.find_socket(part.id)
        return bool(part.socket and evidence and evidence.socket == part.socket.strip().upper())
