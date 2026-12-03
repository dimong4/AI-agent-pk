"""Загрузка реализаций агентов по строкам вида "модуль:Класс" из настроек."""

import importlib
import inspect
from typing import Any


def load_class(path: str) -> type:
    module_name, sep, class_name = path.partition(":")
    if not sep or not class_name:
        raise ValueError(f"Ожидается формат 'модуль:Класс', получено {path!r}")
    return getattr(importlib.import_module(module_name), class_name)


def instantiate(path: str, **deps: Any) -> Any:
    """Создаёт объект, передавая только те зависимости, которые принимает конструктор."""
    cls = load_class(path)
    params = inspect.signature(cls).parameters
    return cls(**{name: dep for name, dep in deps.items() if name in params})
