"""Учёт шагов, токенов, длительности, стоимости и безопасное логирование."""

import logging
import time
from dataclasses import dataclass, field

from pydantic import BaseModel

from app.security.guard import redact_secrets

logger = logging.getLogger(__name__)

# Ориентировочная стоимость Yandex Cloud Qwen / YandexGPT (~0.40 ₽ за 1K токенов)
COST_PER_1K_TOKENS_RUB = 0.40


class BudgetLimitExceededError(RuntimeError):
    """Превышен лимит шагов или токенов на один ход агентов."""


class RunEvent(BaseModel):
    """Запись о вызове агента, инструмента MCP или ошибке."""

    kind: str  # "agent" | "mcp_tool" | "security" | "error"
    name: str
    duration_ms: float
    tokens: int = 0
    status: str = "ok"
    detail: str = ""


class RunMetrics(BaseModel):
    """Сводка выполнения одного запроса в чате."""

    steps_used: int
    max_steps: int
    total_tokens: int
    max_tokens: int
    duration_ms: float
    estimated_cost_rub: float
    events: list[RunEvent] = []


@dataclass
class RunTracker:
    """Контролирует лимиты шагов/токенов и ведёт журнал вызовов без утечки секретов."""

    max_steps: int = 12
    max_tokens: int = 16_000
    secrets: tuple[str, ...] = ()
    _started: float = field(default_factory=time.perf_counter)
    _steps: int = 0
    _tokens: int = 0
    _events: list[RunEvent] = field(default_factory=list)

    def register_step(self, label: str) -> None:
        self._steps += 1
        if self._steps > self.max_steps:
            logger.warning(
                "run.step_limit_exceeded step=%d limit=%d label=%s",
                self._steps,
                self.max_steps,
                label,
            )
            raise BudgetLimitExceededError(
                f"Превышен лимит шагов ({self.max_steps}) на шаге {label}."
            )

    def add_tokens(self, tokens: int) -> None:
        if tokens <= 0:
            return
        self._tokens += tokens
        if self._tokens > self.max_tokens:
            logger.warning(
                "run.token_limit_exceeded tokens=%d limit=%d", self._tokens, self.max_tokens
            )
            raise BudgetLimitExceededError(
                f"Превышен лимит токенов ({self.max_tokens}): использовано {self._tokens}."
            )

    def record(
        self,
        kind: str,
        name: str,
        duration_ms: float,
        tokens: int = 0,
        status: str = "ok",
        detail: str = "",
    ) -> None:
        safe_detail = redact_secrets(detail, self.secrets)
        self.add_tokens(tokens)
        event = RunEvent(
            kind=kind,
            name=name,
            duration_ms=round(duration_ms, 1),
            tokens=tokens,
            status=status,
            detail=safe_detail,
        )
        self._events.append(event)
        logger.info(
            "run.event kind=%s name=%s status=%s duration_ms=%s tokens=%d detail=%s",
            kind,
            name,
            status,
            event.duration_ms,
            tokens,
            safe_detail[:200],
        )

    def summary(self) -> RunMetrics:
        elapsed_ms = round((time.perf_counter() - self._started) * 1000, 1)
        est_cost = round((self._tokens / 1000.0) * COST_PER_1K_TOKENS_RUB, 4)
        return RunMetrics(
            steps_used=self._steps,
            max_steps=self.max_steps,
            total_tokens=self._tokens,
            max_tokens=self.max_tokens,
            duration_ms=elapsed_ms,
            estimated_cost_rub=est_cost,
            events=list(self._events),
        )


def collect_secret_values(*values: str | None) -> tuple[str, ...]:
    return tuple(v for v in values if v)
