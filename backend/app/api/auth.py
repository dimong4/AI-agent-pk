"""Проверка доступа к API по паролю (Bearer-токен)."""

import secrets
from http import HTTPStatus
from typing import Annotated

from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings

_bearer_scheme = HTTPBearer(
    scheme_name="API Password",
    description="Введите пароль API (передаётся в заголовке Authorization: Bearer <пароль>).",
    auto_error=False,
)


async def require_api_password(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(_bearer_scheme)] = None,
) -> None:
    """Проверяет пароль доступа к API в режиме fail-closed."""
    secret = get_settings().api_password
    expected = secret.get_secret_value() if secret is not None else ""
    if not expected:
        raise HTTPException(
            status_code=HTTPStatus.SERVICE_UNAVAILABLE,
            detail="Доступ к API не настроен: задайте API_PASSWORD",
        )

    is_valid = (
        credentials is not None
        and credentials.scheme.lower() == "bearer"
        and secrets.compare_digest(
            credentials.credentials.encode("utf-8"),
            expected.encode("utf-8"),
        )
    )
    if not is_valid:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Неверный или отсутствующий пароль доступа",
            headers={"WWW-Authenticate": "Bearer"},
        )
