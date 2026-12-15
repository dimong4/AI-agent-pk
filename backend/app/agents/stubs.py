"""Заглушки агентов и каталога, чтобы фронтенд работал до готовности настоящих.

Удалять не нужно: на них держатся тесты и демо-сценарии.
"""

from collections.abc import Iterable

from app.agents.contracts import Catalog
from app.schemas import (
    BuildRequest,
    CheckStatus,
    CompatibilityIssue,
    CompatibilityReport,
    Part,
    PartCategory,
)

STUB_PARTS: tuple[Part, ...] = (
    Part(
        id="cpu-r5-7600",
        category=PartCategory.CPU,
        name="AMD Ryzen 5 7600",
        price=18_000,
        socket="AM5",
        spec_url="https://www.amd.com/en/products/processors/desktops/ryzen/7000-series/amd-ryzen-5-7600.html",
    ),
    Part(
        id="cpu-i5-12400f",
        category=PartCategory.CPU,
        name="Intel Core i5-12400F",
        price=11_000,
        socket="LGA1700",
        spec_url="https://www.intel.com/content/www/us/en/products/sku/134590/intel-core-i512400f-processor-18m-cache-up-to-4-40-ghz/specifications.html",
    ),
    Part(
        id="mb-b650",
        category=PartCategory.MOTHERBOARD,
        name="MSI B650 Gaming Plus WiFi",
        price=17_000,
        socket="AM5",
        spec_url="https://www.msi.com/Motherboard/B650-GAMING-PLUS-WIFI/Specification",
    ),
    Part(
        id="mb-b760",
        category=PartCategory.MOTHERBOARD,
        name="ASUS PRIME B760M-A D4",
        price=12_000,
        socket="LGA1700",
        spec_url="https://www.asus.com/motherboards-components/motherboards/prime/prime-b760m-a-d4/techspec/",
    ),
    Part(id="gpu-rtx4060", category=PartCategory.GPU, name="NVIDIA GeForce RTX 4060", price=32_000),
    Part(id="gpu-rx7700xt", category=PartCategory.GPU, name="AMD Radeon RX 7700 XT", price=45_000),
)

REQUIRED_CATEGORIES = (PartCategory.CPU, PartCategory.MOTHERBOARD, PartCategory.GPU)


class StubCatalog:
    def __init__(self, parts: Iterable[Part] = STUB_PARTS) -> None:
        self._parts = {part.id: part for part in parts}

    def get_part(self, part_id: str) -> Part | None:
        return self._parts.get(part_id)

    def list_parts(self, category: PartCategory | None = None) -> list[Part]:
        parts = self._parts.values()
        return [p for p in parts if category is None or p.category == category]


class StubPicker:
    """Детерминированный подбор: эконом-вариант и вариант «под сокет процессора»."""

    def __init__(self, catalog: Catalog | None = None) -> None:
        self._catalog = catalog or StubCatalog()

    async def pick(self, request: BuildRequest, owned: list[Part]) -> list[list[str]]:
        owned_categories = {part.category for part in owned}
        missing = [c for c in REQUIRED_CATEGORIES if c not in owned_categories]

        cheapest = [
            min(parts, key=lambda p: p.price).id
            for c in missing
            if (parts := self._catalog.list_parts(c))
        ]
        return [cheapest, self._pick_matching_socket(owned, missing)]

    def _pick_matching_socket(self, owned: list[Part], missing: list[PartCategory]) -> list[str]:
        socket = next((p.socket for p in owned if p.socket), None)
        picked: list[str] = []
        for category in missing:
            candidates = self._catalog.list_parts(category)
            if not candidates:
                continue
            if socket:
                candidates = [p for p in candidates if p.socket in (None, socket)] or candidates
            best = max(candidates, key=lambda p: p.price)
            socket = socket or best.socket
            picked.append(best.id)
        return picked


class SocketChecker:
    """Минимальная проверка: сокет процессора должен совпадать с сокетом платы."""

    async def check(self, parts: list[Part]) -> CompatibilityReport:
        cpus = [p for p in parts if p.category == PartCategory.CPU]
        boards = [p for p in parts if p.category == PartCategory.MOTHERBOARD]

        issues = [
            _socket_issue(cpu, board)
            for cpu in cpus
            for board in boards
            if cpu.normalized_socket and board.normalized_socket
        ]
        is_compatible = all(issue.status != CheckStatus.ERROR for issue in issues)
        return CompatibilityReport(is_compatible=is_compatible, issues=issues)


def _socket_issue(cpu: Part, board: Part) -> CompatibilityIssue:
    if cpu.normalized_socket == board.normalized_socket:
        return CompatibilityIssue(
            status=CheckStatus.OK,
            message=f"Сокеты совпадают: {cpu.name} и {board.name} — {cpu.normalized_socket}",
            part_ids=[cpu.id, board.id],
            source_url=board.spec_url,
        )
    return CompatibilityIssue(
        status=CheckStatus.ERROR,
        message=(
            f"Конфликт сокетов: {cpu.name} ({cpu.socket}) не встанет в {board.name} ({board.socket})"
        ),
        part_ids=[cpu.id, board.id],
        source_url=board.spec_url,
    )
