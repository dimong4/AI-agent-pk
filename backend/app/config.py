from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
DEFAULT_SPEC_INDEX = Path(__file__).resolve().parents[2] / "data" / "picker_specs.json"
DEFAULT_RAG_INDEX = Path(__file__).resolve().parents[2] / "data" / "rag_index.json"
DEFAULT_RUNTIME_DIR = Path(__file__).resolve().parents[2] / "data" / "runtime"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(BACKEND_ENV_FILE, ".env"), extra="ignore")

    api_password: SecretStr | None = None
    enable_docs: bool = False

    catalog_class: str = "app.agents.catalog:CsvCatalog"
    catalog_csv_path: Path | None = None
    picker_class: str = "app.agents.picker:RagPicker"
    checker_class: str = "app.agents.stubs:SocketChecker"

    picker_spec_index: Path | None = DEFAULT_SPEC_INDEX
    rag_index_path: Path = DEFAULT_RAG_INDEX
    runtime_dir: Path = DEFAULT_RUNTIME_DIR

    picker_use_yandex: bool = False
    yandex_api_key: SecretStr | None = None
    yandex_folder_id: str | None = None

    agent_timeout_s: float = 60.0
    max_agent_steps: int = 12
    max_agent_tokens: int = 16_000
    cors_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
