"""Интерфейсы, которые должны реализовать агенты и каталог.

Любой класс с такими же методами подключается через .env
(см. CATALOG_CLASS / PICKER_CLASS / CHECKER_CLASS), наследоваться не обязательно.
"""

from typing import Protocol

from app.schemas import BuildRequest, CompatibilityReport, Part, PartCategory


class PickerUnavailableError(RuntimeError):
    """Подборщику недоступны данные, нужные для ответа."""


class Catalog(Protocol):
    """Каталог деталей (сейчас CSV, потом MCP-сервер)."""

    def get_part(self, part_id: str) -> Part | None: ...

    def list_parts(self, category: PartCategory | None = None) -> list[Part]: ...


class Picker(Protocol):
    """Агент-подборщик.

    Возвращает несколько вариантов сборки; каждый вариант — список ID деталей,
    которые нужно докупить к уже имеющимся.
    """

    async def pick(self, request: BuildRequest, owned: list[Part]) -> list[list[str]]: ...


class Checker(Protocol):
    """Агент-проверяющий: ищет несовместимости и узкие места в сборке."""

    async def check(self, parts: list[Part]) -> CompatibilityReport: ...
