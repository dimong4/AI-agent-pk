"""Локальный MCP-сервер (JSON-RPC 2.0 по stdio) для каталога, бюджета, совместимости и RAG."""

import json
import sys
from typing import Any

from app.mcp.tools import McpToolBackend

PROTOCOL_VERSION = "2024-11-05"

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "search_catalog",
        "description": "Поиск комплектующих в каталоге CSV по категории, сокету, тексту и максимальной цене в RUB.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {"type": "string"},
                "max_price": {"type": "number"},
                "query": {"type": "string"},
                "socket": {"type": "string"},
            },
        },
    },
    {
        "name": "calculate_budget",
        "description": "Сверяет список id с каталогом, считает стоимость докупаемых деталей, остаток и нехватку бюджета.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "part_ids": {"type": "array", "items": {"type": "string"}},
                "budget_rub": {"type": "number"},
                "owned_part_ids": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["part_ids", "budget_rub"],
        },
    },
    {
        "name": "verify_compatibility",
        "description": "Проверяет совместимость сборки: сокет, DDR4/DDR5, длину GPU в корпусе, мощность БП и bottleneck.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "part_ids": {"type": "array", "items": {"type": "string"}},
                "monitor_resolution": {"type": "string"},
            },
            "required": ["part_ids"],
        },
    },
    {
        "name": "search_specs",
        "description": "Поиск по RAG-индексу спецификаций и руководств с возвратом документа, страницы и раздела.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": {"type": "integer"},
            },
            "required": ["query"],
        },
    },
]


def handle_rpc_request(request: dict[str, Any], backend: McpToolBackend) -> dict[str, Any] | None:
    """Обрабатывает одно JSON-RPC 2.0 сообщение MCP."""
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "ai-agent-pk-mcp", "version": "1.0.0"},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOL_DEFINITIONS}}

    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            if name == "search_catalog":
                data = backend.search_catalog(**args)
            elif name == "calculate_budget":
                data = backend.calculate_budget(**args)
            elif name == "verify_compatibility":
                data = backend.verify_compatibility(**args)
            elif name == "search_specs":
                data = backend.search_specs(**args)
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Неизвестный инструмент MCP: {name}"},
                }
        except (TypeError, ValueError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Некорректные аргументы инструмента: {exc}"},
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}],
                "structuredContent": data,
            },
        }

    if req_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Метод не поддерживается: {method}"},
    }


def main() -> None:
    backend = McpToolBackend()
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            req = json.loads(stripped)
        except json.JSONDecodeError as exc:
            err = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Ошибка JSON: {exc}"},
            }
            sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue

        resp = handle_rpc_request(req, backend)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
