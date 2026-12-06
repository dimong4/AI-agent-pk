from functools import lru_cache

from app.agents.registry import instantiate
from app.config import get_settings
from app.services.build_service import BuildService


@lru_cache
def get_build_service() -> BuildService:
    settings = get_settings()
    catalog = instantiate(settings.catalog_class)
    return BuildService(
        catalog=catalog,
        picker=instantiate(settings.picker_class, catalog=catalog),
        checker=instantiate(settings.checker_class, catalog=catalog),
        timeout_s=settings.agent_timeout_s,
    )
