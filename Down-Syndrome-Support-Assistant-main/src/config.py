"""Single source of truth for pipeline parameters and UI options."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CHROMA_DIR = ROOT_DIR / "chroma"
INDEX_META_PATH = CHROMA_DIR / "index_meta.json"
COLLECTION_NAME = "rag_documents"


def new_persist_dir() -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = CHROMA_DIR / "indexes" / stamp
    path.mkdir(parents=True, exist_ok=True)
    return path

CHUNK_SIZE_MIN = 100
CHUNK_SIZE_MAX = 3000
CHUNK_OVERLAP_MIN = 50
CHUNK_OVERLAP_MAX = 100
K_MIN = 1
K_MAX = 20

CHUNK_METHODS: dict[str, dict[str, str]] = {
    "recursive": {
        "label": "Recursive character",
        "description": "Splits on paragraphs, then lines, then sentences. Best default for PDFs.",
    },
    "character": {
        "label": "Character",
        "description": "Splits on a fixed separator (double newline, then characters).",
    },
    "token": {
        "label": "Token",
        "description": "Splits by tokenizer tokens so chunks stay within model token limits.",
    },
    "sentence": {
        "label": "Sentence window",
        "description": "Groups whole sentences until the chunk size is reached.",
    },
    "markdown": {
        "label": "Markdown / heading-aware",
        "description": "Prefers heading and paragraph boundaries when the text has structure.",
    },
}

EMBEDDING_MODELS: list[dict[str, str]] = [
    {
        "id": "sentence-transformers/all-MiniLM-L6-v2",
        "label": "MiniLM L6 v2",
        "group": "Fast (local)",
        "provider": "huggingface",
        "note": "384-d · fastest local default",
    },
    {
        "id": "sentence-transformers/all-MiniLM-L12-v2",
        "label": "MiniLM L12 v2",
        "group": "Fast (local)",
        "provider": "huggingface",
        "note": "384-d · a bit stronger than L6",
    },
    {
        "id": "sentence-transformers/paraphrase-MiniLM-L6-v2",
        "label": "Paraphrase MiniLM L6",
        "group": "Fast (local)",
        "provider": "huggingface",
        "note": "384-d · paraphrase-tuned",
    },
    {
        "id": "sentence-transformers/multi-qa-MiniLM-L6-cos-v1",
        "label": "Multi-QA MiniLM L6",
        "group": "Fast (local)",
        "provider": "huggingface",
        "note": "384-d · tuned for question answering",
    },
    {
        "id": "sentence-transformers/all-mpnet-base-v2",
        "label": "MPNet base v2",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "768-d · strong general quality",
    },
    {
        "id": "sentence-transformers/multi-qa-mpnet-base-dot-v1",
        "label": "Multi-QA MPNet base",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "768-d · retrieval / QA tuned",
    },
    {
        "id": "sentence-transformers/all-distilroberta-v1",
        "label": "DistilRoBERTa v1",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "768-d · compact RoBERTa",
    },
    {
        "id": "BAAI/bge-small-en-v1.5",
        "label": "BGE small en v1.5",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "384-d · strong small retriever",
    },
    {
        "id": "BAAI/bge-base-en-v1.5",
        "label": "BGE base en v1.5",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "768-d · high-quality English retriever",
    },
    {
        "id": "thenlper/gte-small",
        "label": "GTE small",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "384-d · General Text Embeddings",
    },
    {
        "id": "thenlper/gte-base",
        "label": "GTE base",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "768-d · General Text Embeddings",
    },
    {
        "id": "intfloat/e5-small-v2",
        "label": "E5 small v2",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "384-d · prefix query/passage (handled automatically)",
    },
    {
        "id": "intfloat/e5-base-v2",
        "label": "E5 base v2",
        "group": "Balanced (local)",
        "provider": "huggingface",
        "note": "768-d · prefix query/passage (handled automatically)",
    },
    {
        "id": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "label": "Multilingual MiniLM L12",
        "group": "Multilingual (local)",
        "provider": "huggingface",
        "note": "384-d · 50+ languages",
    },
    {
        "id": "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
        "label": "Multilingual MPNet base",
        "group": "Multilingual (local)",
        "provider": "huggingface",
        "note": "768-d · stronger multilingual",
    },
    {
        "id": "intfloat/multilingual-e5-small",
        "label": "Multilingual E5 small",
        "group": "Multilingual (local)",
        "provider": "huggingface",
        "note": "384-d · multilingual E5",
    },
    {
        "id": "BAAI/bge-large-en-v1.5",
        "label": "BGE large en v1.5",
        "group": "High quality (local, slower / more RAM)",
        "provider": "huggingface",
        "note": "1024-d · heavy; first download is large",
    },
    {
        "id": "thenlper/gte-large",
        "label": "GTE large",
        "group": "High quality (local, slower / more RAM)",
        "provider": "huggingface",
        "note": "1024-d · heavy; first download is large",
    },
    {
        "id": "intfloat/e5-large-v2",
        "label": "E5 large v2",
        "group": "High quality (local, slower / more RAM)",
        "provider": "huggingface",
        "note": "1024-d · heavy; first download is large",
    },
    {
        "id": "openai:text-embedding-3-small",
        "label": "OpenAI text-embedding-3-small",
        "group": "OpenAI (needs OPENAI_API_KEY)",
        "provider": "openai",
        "note": "API · 1536-d",
    },
    {
        "id": "openai:text-embedding-3-large",
        "label": "OpenAI text-embedding-3-large",
        "group": "OpenAI (needs OPENAI_API_KEY)",
        "provider": "openai",
        "note": "API · 3072-d",
    },
    {
        "id": "openai:text-embedding-ada-002",
        "label": "OpenAI text-embedding-ada-002",
        "group": "OpenAI (needs OPENAI_API_KEY)",
        "provider": "openai",
        "note": "API · legacy 1536-d",
    },
]

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
DEFAULT_CHUNK_METHOD = "recursive"
DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 80
DEFAULT_K = 5


@dataclass
class PipelineParams:
    embedding_model: str = DEFAULT_EMBEDDING_MODEL
    chunk_method: str = DEFAULT_CHUNK_METHOD
    chunk_size: int = DEFAULT_CHUNK_SIZE
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP
    k: int = DEFAULT_K
    data_dir: str = field(default_factory=lambda: str(DATA_DIR))
    persist_dir: str = field(default_factory=lambda: str(CHROMA_DIR))

    def validate(self) -> None:
        model_ids = {m["id"] for m in EMBEDDING_MODELS}
        if self.embedding_model not in model_ids:
            raise ValueError(f"Unknown embedding model: {self.embedding_model}")
        if self.chunk_method not in CHUNK_METHODS:
            raise ValueError(f"Unknown chunk method: {self.chunk_method}")
        if not CHUNK_SIZE_MIN <= self.chunk_size <= CHUNK_SIZE_MAX:
            raise ValueError(
                f"chunk_size must be between {CHUNK_SIZE_MIN} and {CHUNK_SIZE_MAX}"
            )
        if not CHUNK_OVERLAP_MIN <= self.chunk_overlap <= CHUNK_OVERLAP_MAX:
            raise ValueError(
                f"chunk_overlap must be between {CHUNK_OVERLAP_MIN} and {CHUNK_OVERLAP_MAX}"
            )
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        if not K_MIN <= self.k <= K_MAX:
            raise ValueError(f"k must be between {K_MIN} and {K_MAX}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def ui_options() -> dict[str, Any]:
    return {
        "embedding_models": EMBEDDING_MODELS,
        "chunk_methods": [
            {"id": key, **value} for key, value in CHUNK_METHODS.items()
        ],
        "chunk_size": {
            "min": CHUNK_SIZE_MIN,
            "max": CHUNK_SIZE_MAX,
            "default": DEFAULT_CHUNK_SIZE,
        },
        "chunk_overlap": {
            "min": CHUNK_OVERLAP_MIN,
            "max": CHUNK_OVERLAP_MAX,
            "default": DEFAULT_CHUNK_OVERLAP,
        },
        "k": {"min": K_MIN, "max": K_MAX, "default": DEFAULT_K},
        "defaults": {
            "embedding_model": DEFAULT_EMBEDDING_MODEL,
            "chunk_method": DEFAULT_CHUNK_METHOD,
            "chunk_size": DEFAULT_CHUNK_SIZE,
            "chunk_overlap": DEFAULT_CHUNK_OVERLAP,
            "k": DEFAULT_K,
        },
    }
