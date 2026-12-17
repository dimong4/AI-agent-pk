from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, TypeAdapter

Socket = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9-]{1,24}$")
]


class SocketEvidence(BaseModel):
    """Факт о сокете, извлечённый из раздела спецификации."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    part_id: str = Field(min_length=1)
    socket: Socket
    section: str = Field(min_length=1, max_length=160)
    url: HttpUrl


class SpecificationIndex:
    def __init__(self, evidence: list[SocketEvidence]) -> None:
        self._by_part: dict[str, list[SocketEvidence]] = {}
        for item in evidence:
            self._by_part.setdefault(item.part_id, []).append(item)

    @classmethod
    def from_json(cls, path: Path) -> "SpecificationIndex":
        evidence = TypeAdapter(list[SocketEvidence]).validate_json(path.read_bytes())
        return cls(evidence)

    def find_socket(self, part_id: str) -> SocketEvidence | None:
        matches = self._by_part.get(part_id, [])
        if matches and len({item.socket for item in matches}) == 1:
            return matches[0]
        return None
