"""Локальный MCP-сервер и клиент для каталога, бюджета, совместимости и RAG."""

from app.mcp.client import McpCatalogClient, McpToolError

__all__ = ["McpCatalogClient", "McpToolError"]
