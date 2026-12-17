"""Скрипт построения RAG-индекса (`data/rag_index.json`) из документов `data/docs/*.md`."""

import sys
from pathlib import Path

from pydantic import TypeAdapter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.rag.retriever import (  # noqa: E402
    DEFAULT_DOCS_DIR,
    DEFAULT_RAG_INDEX_PATH,
    RagChunk,
    build_chunks_from_dir,
)


def main() -> None:
    chunks = build_chunks_from_dir(DEFAULT_DOCS_DIR)
    payload = TypeAdapter(list[RagChunk]).dump_json(chunks, indent=2)
    DEFAULT_RAG_INDEX_PATH.write_bytes(payload)
    docs = {chunk.doc_id for chunk in chunks}
    print(
        f"Построен RAG-индекс: {len(docs)} документов, {len(chunks)} страниц -> {DEFAULT_RAG_INDEX_PATH}"
    )


if __name__ == "__main__":
    main()
