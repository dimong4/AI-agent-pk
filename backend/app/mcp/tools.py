"""Реализация инструментов MCP-сервера: каталог, бюджет, совместимость, RAG."""

from typing import Any

from app.agents.catalog import CsvCatalog
from app.agents.contracts import Catalog
from app.agents.full_builder import check_full_compatibility
from app.rag.retriever import NO_RAG_DATA_MESSAGE, RagRetriever
from app.schemas import Part, PartCategory


class McpToolBackend:
    """Набор доменных инструментов, предоставляемых через MCP."""

    def __init__(
        self, catalog: Catalog | None = None, retriever: RagRetriever | None = None
    ) -> None:
        self._catalog = catalog or CsvCatalog()
        self._retriever = retriever or RagRetriever.from_docs_or_index()

    def search_catalog(
        self,
        category: str | None = None,
        max_price: float | None = None,
        query: str | None = None,
        socket: str | None = None,
    ) -> dict[str, Any]:
        cat_enum: PartCategory | None = None
        if category:
            cat_enum = PartCategory(category.strip().lower())
        parts = self._catalog.list_parts(cat_enum)
        if max_price is not None:
            parts = [p for p in parts if p.price <= max_price]
        if socket:
            norm = socket.strip().upper()
            parts = [p for p in parts if p.normalized_socket == norm]
        if query:
            q = query.strip().lower()
            parts = [p for p in parts if q in p.name.lower() or q in (p.socket or "").lower()]

        return {
            "count": len(parts),
            "parts": [
                {
                    "id": p.id,
                    "category": p.category.value,
                    "name": p.name,
                    "price": p.price,
                    "socket": p.socket,
                    "price_source": p.price_source,
                    "spec_url": p.spec_url,
                }
                for p in sorted(parts, key=lambda item: item.price)
            ],
        }

    def calculate_budget(
        self,
        part_ids: list[str],
        budget_rub: float,
        owned_part_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        owned_set = set(owned_part_ids or [])
        missing_ids: list[str] = []
        breakdown: list[dict[str, Any]] = []
        purchase_total = 0.0
        full_value = 0.0

        for part_id in part_ids:
            part = self._catalog.get_part(part_id)
            if part is None:
                missing_ids.append(part_id)
                continue
            is_owned = part.id in owned_set
            full_value += part.price
            if not is_owned:
                purchase_total += part.price
            breakdown.append(
                {
                    "id": part.id,
                    "category": part.category.value,
                    "name": part.name,
                    "price": part.price,
                    "owned": is_owned,
                    "price_source": part.price_source,
                }
            )

        if missing_ids:
            return {
                "ok": False,
                "error": f"В каталоге не найдены детали с id: {', '.join(missing_ids)}",
            }

        delta = round(budget_rub - purchase_total, 2)
        return {
            "ok": True,
            "budget_rub": budget_rub,
            "purchase_total_rub": purchase_total,
            "full_build_value_rub": full_value,
            "within_budget": delta >= 0,
            "remaining_rub": max(delta, 0.0),
            "shortfall_rub": max(-delta, 0.0),
            "items": breakdown,
        }

    def verify_compatibility(
        self,
        part_ids: list[str],
        monitor_resolution: str | None = None,
    ) -> dict[str, Any]:
        parts: list[Part] = []
        unknown: list[str] = []
        for pid in part_ids:
            part = self._catalog.get_part(pid)
            if part is None:
                unknown.append(pid)
            else:
                parts.append(part)
        if unknown:
            return {"ok": False, "error": f"Неизвестные детали: {', '.join(unknown)}"}

        report = check_full_compatibility(parts, monitor_resolution=monitor_resolution)
        return {
            "ok": True,
            "is_compatible": report.is_compatible,
            "issues": [issue.model_dump() for issue in report.issues],
        }

    def search_specs(self, query: str, top_k: int = 4) -> dict[str, Any]:
        sources = self._retriever.search(query, top_k=top_k)
        if not sources:
            return {"found": False, "message": NO_RAG_DATA_MESSAGE, "sources": []}
        return {
            "found": True,
            "sources": [src.model_dump() for src in sources],
        }
