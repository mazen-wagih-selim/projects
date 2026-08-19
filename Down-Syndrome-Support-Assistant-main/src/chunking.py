"""Chunking strategies with citation metadata attached to every chunk."""

from __future__ import annotations

import re
from typing import Iterable

from langchain_core.documents import Document
from langchain_text_splitters import (
    CharacterTextSplitter,
    MarkdownTextSplitter,
    RecursiveCharacterTextSplitter,
    TokenTextSplitter,
)

from src.config import PipelineParams


def _recursive_splitter(params: PipelineParams) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=params.chunk_size,
        chunk_overlap=params.chunk_overlap,
        separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
        length_function=len,
    )


def _character_splitter(params: PipelineParams) -> CharacterTextSplitter:
    return CharacterTextSplitter(
        separator="\n\n",
        chunk_size=params.chunk_size,
        chunk_overlap=params.chunk_overlap,
        length_function=len,
    )


def _token_splitter(params: PipelineParams):
    try:
        splitter = TokenTextSplitter(
            chunk_size=params.chunk_size,
            chunk_overlap=params.chunk_overlap,
        )
        splitter.split_text("test")
        return splitter
    except Exception:
        return RecursiveCharacterTextSplitter(
            chunk_size=params.chunk_size,
            chunk_overlap=params.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )


def _markdown_splitter(params: PipelineParams) -> MarkdownTextSplitter:
    return MarkdownTextSplitter(
        chunk_size=params.chunk_size,
        chunk_overlap=params.chunk_overlap,
    )


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [part.strip() for part in parts if part.strip()]


def _sentence_chunks(documents: list[Document], params: PipelineParams) -> list[Document]:
    """Group sentences into windows of about chunk_size characters."""
    chunks: list[Document] = []
    for doc in documents:
        sentences = _split_sentences(doc.page_content)
        if not sentences:
            continue

        current: list[str] = []
        current_len = 0
        overlap_buffer: list[str] = []

        def flush() -> None:
            nonlocal current, current_len, overlap_buffer
            if not current:
                return
            text = " ".join(current).strip()
            if text:
                chunks.append(
                    Document(page_content=text, metadata=dict(doc.metadata))
                )
            # Keep a tail of sentences for overlap.
            overlap_text = ""
            overlap_sentences: list[str] = []
            for sentence in reversed(current):
                candidate = f"{sentence} {overlap_text}".strip()
                if len(candidate) > params.chunk_overlap and overlap_sentences:
                    break
                overlap_sentences.insert(0, sentence)
                overlap_text = candidate
            overlap_buffer = overlap_sentences
            current = list(overlap_buffer)
            current_len = len(" ".join(current))

        for sentence in sentences:
            extra = len(sentence) + (1 if current else 0)
            if current and current_len + extra > params.chunk_size:
                flush()
            current.append(sentence)
            current_len = len(" ".join(current))
        flush()
    return chunks


def _attach_citations(
    chunks: Iterable[Document],
    params: PipelineParams,
) -> list[Document]:
    cited: list[Document] = []
    for index, chunk in enumerate(chunks):
        filename = chunk.metadata.get("filename") or "unknown.pdf"
        page_label = chunk.metadata.get("page_label", chunk.metadata.get("page", 0))
        chunk_id = f"{filename}::p{page_label}::c{index}"
        metadata = dict(chunk.metadata)
        metadata.update(
            {
                "chunk_index": index,
                "chunk_id": chunk_id,
                "citation": f"{filename}, p.{page_label}",
                "chunk_method": params.chunk_method,
                "chunk_size": params.chunk_size,
                "chunk_overlap": params.chunk_overlap,
                "embedding_model": params.embedding_model,
            }
        )
        content = chunk.page_content.strip()
        if not content:
            continue
        cited.append(
            Document(page_content=content, metadata=_chroma_safe_metadata(metadata))
        )
    return cited


def _chroma_safe_metadata(metadata: dict) -> dict:
    cleaned = {}
    for key, value in metadata.items():
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            cleaned[str(key)] = value
        else:
            cleaned[str(key)] = str(value)
    return cleaned


def chunk_documents(documents: list[Document], params: PipelineParams) -> list[Document]:
    if params.chunk_method == "sentence":
        raw_chunks = _sentence_chunks(documents, params)
    else:
        splitters = {
            "recursive": _recursive_splitter,
            "character": _character_splitter,
            "token": _token_splitter,
            "markdown": _markdown_splitter,
        }
        splitter = splitters[params.chunk_method](params)
        raw_chunks = splitter.split_documents(documents)

    chunks = _attach_citations(raw_chunks, params)
    if not chunks:
        raise ValueError("Chunking produced no text chunks. Try a smaller chunk size.")
    return chunks
