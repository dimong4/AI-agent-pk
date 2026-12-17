"""Асинхронный stdio-клиент к собственному MCP-серверу (`app.mcp.server`)."""

import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

from app.security.guard import sanitize_tool_output

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]


class McpToolError(RuntimeError):
    """Ошибка вызова или протокола локального MCP-сервера."""


class McpCatalogClient:
    """Управляет подключением к MCP-серверу по stdio и санитизирует ответы."""

    def __init__(self, timeout_s: float = 15.0) -> None:
        self._timeout_s = timeout_s
        self._next_id = 0

    async def list_tools(self) -> list[dict[str, Any]]:
        result = await self._rpc_session("tools/list", {})
        return result.get("tools", [])

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        started = time.perf_counter()
        result = await self._rpc_session("tools/call", {"name": name, "arguments": arguments})
        raw_data = result.get("structuredContent")
        if raw_data is None:
            content = result.get("content") or []
            text = content[0].get("text", "{}") if content else "{}"
            raw_data = json.loads(text)
        sanitized, patterns = sanitize_tool_output(raw_data, name)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        logger.info(
            "mcp.tool_call tool=%s ok=true duration_ms=%s injection_flags=%s",
            name,
            elapsed_ms,
            ",".join(patterns) if patterns else "none",
        )
        return sanitized

    async def _rpc_session(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "app.mcp.server",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(BACKEND_DIR),
        )
        try:
            assert proc.stdin is not None
            assert proc.stdout is not None
            init_req = self._build_req(
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "ai-agent-pk-backend", "version": "1.0.0"},
                },
            )
            notif = {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}
            call_req = self._build_req(method, params)

            payload = (
                json.dumps(init_req, ensure_ascii=False)
                + "\n"
                + json.dumps(notif, ensure_ascii=False)
                + "\n"
                + json.dumps(call_req, ensure_ascii=False)
                + "\n"
            ).encode("utf-8")

            stdout_data, stderr_data = await asyncio.wait_for(
                proc.communicate(payload), timeout=self._timeout_s
            )
        except asyncio.TimeoutError as exc:
            proc.kill()
            await proc.wait()
            logger.warning("mcp.timeout method=%s after=%.1fs", method, self._timeout_s)
            raise McpToolError(f"MCP-сервер не ответил за {self._timeout_s:.0f} с") from exc

        if proc.returncode != 0:
            err_text = stderr_data.decode("utf-8", errors="replace").strip()
            logger.error("mcp.process_failed code=%s err=%s", proc.returncode, err_text)
            raise McpToolError(f"MCP-сервер завершился с ошибкой ({proc.returncode})")

        lines = [line for line in stdout_data.decode("utf-8").splitlines() if line.strip()]
        if len(lines) < 2:
            raise McpToolError("MCP-сервер вернул неполный ответ")

        response = json.loads(lines[-1])
        if "error" in response:
            msg = response["error"].get("message", "Неизвестная ошибка MCP")
            logger.warning("mcp.rpc_error method=%s error=%s", method, msg)
            raise McpToolError(msg)
        return response.get("result", {})

    def _build_req(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._next_id += 1
        return {"jsonrpc": "2.0", "id": self._next_id, "method": method, "params": params}
