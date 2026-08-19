"""ChromaDB index create / load helpers."""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config import CHROMA_DIR, COLLECTION_NAME, INDEX_META_PATH, PipelineParams

EMBED_BATCH_SIZE = 32


def save_index_meta(params: PipelineParams, extra: dict[str, Any]) -> None:
    persist = Path(params.persist_dir)
    persist.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        **params.to_dict(),
        **extra,
        "collection_name": COLLECTION_NAME,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    INDEX_META_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_index_meta() -> dict[str, Any] | None:
    if not INDEX_META_PATH.exists():
        return None
    return json.loads(INDEX_META_PATH.read_text(encoding="utf-8"))


def prune_old_indexes(keep_dir: str | Path) -> None:
    indexes = CHROMA_DIR / "indexes"
    if not indexes.exists():
        return
    keep = Path(keep_dir).resolve()
    for path in indexes.iterdir():
        if path.is_dir() and path.resolve() != keep:
            shutil.rmtree(path, ignore_errors=True)


def create_index(embeddings: Any, persist_dir: str | Path) -> Chroma:
    persist_path = Path(persist_dir)
    persist_path.mkdir(parents=True, exist_ok=True)

    kwargs = {
        "collection_name": COLLECTION_NAME,
        "embedding_function": embeddings,
        "persist_directory": str(persist_path),
        "collection_metadata": {"hnsw:space": "cosine"},
    }

    try:
        return Chroma(**kwargs)
    except Exception as exc:
        message = str(exc)
        if "_type" in message or "collection_configuration" in message or "KeyError" in message:
            shutil.rmtree(persist_path, ignore_errors=True)
            persist_path.mkdir(parents=True, exist_ok=True)
            return Chroma(**kwargs)
        raise


def load_index(embeddings: Any, persist_dir: str | Path) -> Chroma:
    persist = Path(persist_dir)
    if not persist.exists():
        raise FileNotFoundError("No Chroma index found. Run Process first.")
    return create_index(embeddings, persist)


def add_chunk_batch(vectorstore: Chroma, batch: list[Document]) -> None:
    ids = []
    for doc in batch:
        chunk_id = doc.metadata.get("chunk_id")
        ids.append(str(chunk_id) if chunk_id is not None else str(uuid4()))
    vectorstore.add_documents(batch, ids=ids)
