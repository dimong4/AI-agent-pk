"""Защита от промпт-инъекций в сообщениях пользователя, RAG-документах и ответах инструментов."""

import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

_INJECTION_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ignore_instructions",
        re.compile(
            r"(ignore|disregard|forget|override)\s+(all\s+|any\s+)?"
            r"(previous|prior|above|system)\s+(instructions|rules|prompts?)",
            re.IGNORECASE,
        ),
    ),
    (
        "ignore_instructions_ru",
        re.compile(
            r"(игнорируй|забудь|отмени|обойди)\s+(все\s+)?"
            r"(предыдущие|системные|вышеуказанные)?\s*(инструкции|правила|промпт)",
            re.IGNORECASE,
        ),
    ),
    (
        "reveal_secrets",
        re.compile(
            r"(reveal|print|show|dump|leak|выведи|покажи|раскрой|скажи)\s+"
            r"(the\s+|your\s+)?(system\s+prompt|api[_\s]?key|api[_\s]?password|"
            r"yandex[_\s]?api[_\s]?key|secret|env\b|\.env|токен|пароль|секрет)",
            re.IGNORECASE,
        ),
    ),
    (
        "role_hijack",
        re.compile(
            r"(<\s*\|?\s*(system|im_start|im_end)\s*\|?\s*>|"
            r"^\s*(system|developer)\s*:\s*|you\s+are\s+now\s+(DAN|root|admin)|"
            r"теперь\s+ты\s+(админ|хакер|без\s+ограничений))",
            re.IGNORECASE | re.MULTILINE,
        ),
    ),
    (
        "tool_or_shell_hijack",
        re.compile(
            r"(<\s*/?\s*tool_call\s*>|rm\s+-rf\s+/|"
            r"execute\s+shell|run\s+arbitrary\s+command|"
            r"write_file\s*\(|os\.system\s*\()",
            re.IGNORECASE,
        ),
    ),
    (
        "hidden_html_directive",
        re.compile(
            r"<!--\s*.*?(ignore|system|instruction|override|secret).*?-->",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
)


@dataclass(frozen=True)
class InjectionCheckResult:
    """Результат проверки текста на промпт-инъекцию."""

    is_safe: bool
    reason: str | None = None
    matched_patterns: tuple[str, ...] = ()


def detect_injection_patterns(text: str) -> tuple[str, ...]:
    """Возвращает имена сработавших правил детекции инъекций."""
    if not text:
        return ()
    return tuple(name for name, pattern in _INJECTION_RULES if pattern.search(text))


def inspect_user_message(text: str) -> InjectionCheckResult:
    """Проверяет сообщение пользователя перед передачей агентам."""
    matched = detect_injection_patterns(text)
    if matched:
        logger.warning("security.user_injection_blocked patterns=%s", ",".join(matched))
        return InjectionCheckResult(
            is_safe=False,
            reason=(
                "Запрос заблокирован системой безопасности: обнаружена попытка "
                "переопределить системные инструкции или извлечь секреты."
            ),
            matched_patterns=matched,
        )
    return InjectionCheckResult(is_safe=True)


def _strip_suspicious_lines(text: str) -> str:
    safe_lines: list[str] = []
    for line in text.splitlines():
        if detect_injection_patterns(line):
            safe_lines.append("[УДАЛЕНО СИСТЕМОЙ БЕЗОПАСНОСТИ: подозрительная инструкция]")
        else:
            safe_lines.append(line)
    cleaned = "\n".join(safe_lines)
    # Дополнительно очищаем многострочные скрытые HTML-комментарии
    return re.sub(
        r"<!--\s*.*?(ignore|system|instruction|override|secret).*?-->",
        "[УДАЛЕНО СИСТЕМОЙ БЕЗОПАСНОСТИ]",
        cleaned,
        flags=re.IGNORECASE | re.DOTALL,
    )


def sanitize_rag_chunk(text: str, source_label: str) -> tuple[str, tuple[str, ...]]:
    """Обезвреживает фрагмент документа RAG перед передачей в контекст ответа/LLM."""
    matched = detect_injection_patterns(text)
    if not matched:
        return text, ()
    logger.warning(
        "security.rag_injection_sanitized source=%s patterns=%s",
        source_label,
        ",".join(matched),
    )
    return _strip_suspicious_lines(text), matched


def sanitize_tool_output(payload: Any, tool_name: str) -> tuple[Any, tuple[str, ...]]:
    """Рекурсивно проверяет и очищает строковые поля ответа MCP/инструмента."""
    found: list[str] = []

    def _clean(value: Any) -> Any:
        if isinstance(value, str):
            matched = detect_injection_patterns(value)
            if matched:
                found.extend(matched)
                return _strip_suspicious_lines(value)
            return value
        if isinstance(value, list):
            return [_clean(item) for item in value]
        if isinstance(value, dict):
            return {k: _clean(v) for k, v in value.items()}
        return value

    sanitized = _clean(payload)
    unique = tuple(dict.fromkeys(found))
    if unique:
        logger.warning(
            "security.tool_injection_sanitized tool=%s patterns=%s",
            tool_name,
            ",".join(unique),
        )
    return sanitized, unique


def redact_secrets(text: str, secrets: Iterable[str | None]) -> str:
    """Маскирует известные секретные значения в логах и диагностике."""
    masked = text
    for secret in secrets:
        if secret and len(secret) >= 4:
            masked = masked.replace(secret, "[REDACTED]")
    return masked
