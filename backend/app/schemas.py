"""Pydantic-модели — общий контракт между фронтендом, API и агентами."""

from enum import Enum

from pydantic import BaseModel, Field


class Currency(str, Enum):
    RUB = "RUB"
    USD = "USD"


class PartCategory(str, Enum):
    CPU = "cpu"
    MOTHERBOARD = "motherboard"
    GPU = "gpu"
    RAM = "ram"
    PSU = "psu"
    CASE = "case"
    STORAGE = "storage"


class Part(BaseModel):
    id: str
    category: PartCategory
    name: str
    price: float = Field(ge=0)
    socket: str | None = None
    spec_url: str | None = None
    price_source: str | None = None

    @property
    def normalized_socket(self) -> str | None:
        return (self.socket or "").strip().upper() or None


class BuildRequest(BaseModel):
    budget: int = Field(gt=0, le=10_000_000)
    currency: Currency = Currency.RUB
    owned_part_ids: list[str] = Field(default_factory=list, max_length=20)
    comment: str = Field(default="", max_length=2000)
    full_build: bool = False


class CheckStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"


class CompatibilityIssue(BaseModel):
    status: CheckStatus
    message: str
    part_ids: list[str] = Field(default_factory=list)
    source_url: str | None = None


class CompatibilityReport(BaseModel):
    is_compatible: bool
    issues: list[CompatibilityIssue] = Field(default_factory=list)


class BuildOption(BaseModel):
    title: str
    parts: list[Part]
    purchase_price: float = Field(description="Стоимость только докупаемых деталей")
    report: CompatibilityReport


class BuildResponse(BaseModel):
    owned_parts: list[Part]
    options: list[BuildOption]
    message: str | None = None
