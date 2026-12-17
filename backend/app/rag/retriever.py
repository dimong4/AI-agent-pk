"""Поисковый индекс (BM25 + ключевые совпадения) по документации комплектующих."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from app.security.guard import sanitize_rag_chunk

NO_RAG_DATA_MESSAGE = (
    "В базе знаний (документации производителей) не найдено подтверждённых данных по этому запросу."
)

DEFAULT_DOCS_DIR = Path(__file__).resolve().parents[3] / "data" / "docs"
DEFAULT_RAG_INDEX_PATH = Path(__file__).resolve().parents[3] / "data" / "rag_index.json"

_TOKEN_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9]+")
_PAGE_RE = re.compile(r"^##\s+Страница\s+(\d+)\s*:\s*(.+)$", re.MULTILINE)


class RagChunk(BaseModel):
    """Единица RAG-индекса — одна содержательная страница/раздел документа."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: str
    doc_id: str
    doc_title: str
    page: int = Field(ge=1)
    section: str
    url: str
    text: str


class RagSource(BaseModel):
    """Ссылка на найденный источник для ответа и отображения в UI."""

    doc_id: str
    doc_title: str
    page: int
    section: str
    url: str
    snippet: str
    score: float


_STOPWORDS = frozenset(
    {
        "для",
        "или",
        "при",
        "без",
        "под",
        "над",
        "про",
        "как",
        "что",
        "это",
        "где",
        "чем",
        "кто",
        "какой",
        "какая",
        "какое",
        "какие",
        "какую",
        "выбрать",
        "лучше",
        "можно",
        "нужно",
        "есть",
        "нет",
        "все",
        "всё",
        "его",
        "них",
        "the",
        "and",
        "for",
        "with",
        "how",
        "what",
        "which",
    }
)


def _tokenize(text: str) -> list[str]:
    return [
        tok
        for raw in _TOKEN_RE.findall(text)
        if len(tok := raw.lower()) >= 2 and tok not in _STOPWORDS
    ]


def _extract_section_url(body: str, fallback_url: str) -> tuple[str, str]:
    """Извлекает `URL:` внутри секции и удаляет служебную строку из текста."""
    section_url = fallback_url
    clean_lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("URL:"):
            candidate = line[4:].strip()
            if candidate:
                section_url = candidate
        else:
            clean_lines.append(line)
    return section_url, "\n".join(clean_lines).strip()


def parse_markdown_doc(path: Path) -> list[RagChunk]:
    """Разбирает Markdown-документ с заголовком, URL и секциями `## Страница N: ...`."""
    raw = path.read_text(encoding="utf-8")
    matches = list(_PAGE_RE.finditer(raw))
    preamble = raw[: matches[0].start()] if matches else raw
    doc_title = path.stem
    doc_url = ""
    for line in preamble.splitlines():
        if line.startswith("# "):
            doc_title = line[2:].strip()
        elif line.startswith("URL:"):
            doc_url = line[4:].strip()

    if not matches:
        section_url, body = _extract_section_url(raw.strip(), doc_url)
        return [
            RagChunk(
                chunk_id=f"{path.stem}-p1",
                doc_id=path.stem,
                doc_title=doc_title,
                page=1,
                section=doc_title,
                url=section_url,
                text=body,
            )
        ]

    chunks: list[RagChunk] = []
    for idx, match in enumerate(matches):
        page_num = int(match.group(1))
        section = match.group(2).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(raw)
        section_url, body = _extract_section_url(raw[start:end].strip(), doc_url)
        if not body:
            continue
        chunks.append(
            RagChunk(
                chunk_id=f"{path.stem}-p{page_num}",
                doc_id=path.stem,
                doc_title=doc_title,
                page=page_num,
                section=section,
                url=section_url,
                text=body,
            )
        )
    return chunks


def build_chunks_from_dir(docs_dir: Path) -> list[RagChunk]:
    """Собирает все чанки из каталога `data/docs/*.md`."""
    chunks: list[RagChunk] = []
    for doc_path in sorted(docs_dir.glob("*.md")):
        chunks.extend(parse_markdown_doc(doc_path))
    return chunks


@dataclass
class _IndexedChunk:
    chunk: RagChunk
    tf: Counter[str]
    length: int


class RagRetriever:
    """BM25-поисковик по страницам технической документации с защитой от инъекций."""

    def __init__(self, chunks: list[RagChunk], min_score: float = 1.2) -> None:
        self._min_score = min_score
        self._items = [
            _IndexedChunk(
                chunk=chunk,
                tf=Counter(_tokenize(f"{chunk.doc_title} {chunk.section} {chunk.text}")),
                length=max(1, len(_tokenize(f"{chunk.doc_title} {chunk.section} {chunk.text}"))),
            )
            for chunk in chunks
        ]
        self._doc_count = len(self._items)
        self._avg_len = (
            sum(item.length for item in self._items) / self._doc_count if self._doc_count else 1.0
        )
        df: Counter[str] = Counter()
        for item in self._items:
            for term in item.tf:
                df[term] += 1
        self._idf: dict[str, float] = {
            term: math.log(1.0 + (self._doc_count - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    @classmethod
    def from_json(cls, index_path: Path | None = None) -> "RagRetriever":
        path = index_path or DEFAULT_RAG_INDEX_PATH
        chunks = TypeAdapter(list[RagChunk]).validate_json(path.read_bytes())
        return cls(chunks)

    @classmethod
    def from_docs_or_index(
        cls, index_path: Path | None = None, docs_dir: Path | None = None
    ) -> "RagRetriever":
        idx = index_path or DEFAULT_RAG_INDEX_PATH
        if idx.exists():
            return cls.from_json(idx)
        return cls(build_chunks_from_dir(docs_dir or DEFAULT_DOCS_DIR))

    @property
    def stats(self) -> dict[str, int]:
        docs = {item.chunk.doc_id for item in self._items}
        return {"documents": len(docs), "pages": len(self._items)}

    def search(self, query: str, top_k: int = 4) -> list[RagSource]:
        """Возвращает релевантные страницы со ссылками или `[]`, если данных нет."""
        terms = _tokenize(query)
        if not terms or not self._items:
            return []

        k1 = 1.5
        b = 0.75
        scored: list[tuple[float, RagChunk]] = []
        query_lower = query.lower()

        for item in self._items:
            score = 0.0
            for term in set(terms):
                freq = item.tf.get(term, 0)
                if not freq:
                    continue
                idf = self._idf.get(term, 0.0)
                denom = freq + k1 * (1.0 - b + b * (item.length / self._avg_len))
                score += idf * ((freq * (k1 + 1.0)) / denom)
            # Небольшой бонус за точное упоминание модели/сокета в заголовке секции
            section_l = item.chunk.section.lower()
            for term in set(terms):
                if len(term) >= 3 and term in section_l:
                    score += 0.65
            if any(
                phrase in item.chunk.text.lower() for phrase in (query_lower,) if len(phrase) >= 6
            ):
                score += 1.0

            if score >= self._min_score:
                scored.append((score, item.chunk))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        results: list[RagSource] = []
        for score, chunk in scored[:top_k]:
            clean_text, _ = sanitize_rag_chunk(chunk.text, chunk.chunk_id)
            snippet = clean_text[:1200].rstrip() + ("…" if len(clean_text) > 1200 else "")
            results.append(
                RagSource(
                    doc_id=chunk.doc_id,
                    doc_title=chunk.doc_title,
                    page=chunk.page,
                    section=chunk.section,
                    url=chunk.url,
                    snippet=snippet,
                    score=round(score, 3),
                )
            )
        return results
