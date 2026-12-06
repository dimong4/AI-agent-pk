from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    catalog_class: str = "app.agents.stubs:StubCatalog"
    picker_class: str = "app.agents.stubs:StubPicker"
    checker_class: str = "app.agents.stubs:SocketChecker"

    agent_timeout_s: float = 60.0
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
