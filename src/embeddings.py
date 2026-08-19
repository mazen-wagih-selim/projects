"""Embedding model factory used by both ingest and retrieve."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from langchain_core.embeddings import Embeddings

from src.config import EMBEDDING_MODELS


def _model_meta(model_id: str) -> dict[str, str]:
    for item in EMBEDDING_MODELS:
        if item["id"] == model_id:
            return item
    raise ValueError(f"Unknown embedding model: {model_id}")


def _device() -> str:
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
    except Exception:
        pass
    return "cpu"


def _is_e5(model_id: str) -> bool:
    name = model_id.lower()
    return "e5-" in name or name.endswith("/e5-small") or name.endswith("/e5-base")


class PrefixedEmbeddings(Embeddings):
    """Wraps an embeddings object and adds E5 query/passage prefixes."""

    def __init__(self, inner: Any, query_prefix: str, doc_prefix: str) -> None:
        self._inner = inner
        self._query_prefix = query_prefix
        self._doc_prefix = doc_prefix

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        prefixed = [f"{self._doc_prefix}{text}" for text in texts]
        return self._inner.embed_documents(prefixed)

    def embed_query(self, text: str) -> list[float]:
        return self._inner.embed_query(f"{self._query_prefix}{text}")

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


def build_embeddings(model_id: str) -> Any:
    meta = _model_meta(model_id)

    if meta["provider"] == "openai":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise ValueError(
                "OpenAI embeddings require OPENAI_API_KEY in the environment."
            )
        try:
            from langchain_openai import OpenAIEmbeddings
        except ImportError as exc:
            raise ValueError("Install langchain-openai to use OpenAI embeddings.") from exc

        openai_name = model_id.split(":", 1)[1]
        return OpenAIEmbeddings(model=openai_name, api_key=api_key)

    from langchain_huggingface import HuggingFaceEmbeddings

    inner = HuggingFaceEmbeddings(
        model_name=model_id,
        model_kwargs={"device": _device()},
        encode_kwargs={"normalize_embeddings": True},
    )
    if _is_e5(model_id):
        return PrefixedEmbeddings(inner, "query: ", "passage: ")
    return inner


@lru_cache(maxsize=2)
def get_cached_embeddings(model_id: str) -> Any:
    return build_embeddings(model_id)


def clear_embedding_cache() -> None:
    get_cached_embeddings.cache_clear()
