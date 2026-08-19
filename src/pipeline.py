"""End-to-end ingest + retrieve template. Pass parameters from the UI."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator

from src.chunking import chunk_documents
from src.config import PipelineParams, new_persist_dir
from src.embeddings import build_embeddings, clear_embedding_cache, get_cached_embeddings
from src.loaders import list_pdfs, load_pdf
from src.retrieval import retrieve_chunks
from src.vectorstore import (
    EMBED_BATCH_SIZE,
    add_chunk_batch,
    create_index,
    load_index,
    load_index_meta,
    prune_old_indexes,
    save_index_meta,
)


class RAGPipeline:
    """Reusable retrieval pipeline. All tunables live in PipelineParams."""

    def ingest(self, params: PipelineParams) -> Iterator[dict[str, Any]]:
        params.validate()
        yield {"stage": "start", "message": "Starting ingestion", "percent": 2}

        pdfs = list_pdfs(params.data_dir)
        yield {
            "stage": "load",
            "message": f"Found {len(pdfs)} PDF(s)",
            "percent": 6,
        }

        documents = []
        for index, pdf_path in enumerate(pdfs, start=1):
            yield {
                "stage": "load",
                "message": f"Parsing {pdf_path.name} ({index}/{len(pdfs)})",
                "percent": int(8 + (index / len(pdfs)) * 22),
            }
            documents.extend(load_pdf(pdf_path))

        if not documents:
            raise ValueError("PDFs were found but no text pages could be parsed.")

        yield {
            "stage": "chunk",
            "message": f"Chunking {len(documents)} pages with {params.chunk_method}",
            "percent": 32,
        }
        chunks = chunk_documents(documents, params)

        yield {"stage": "reset", "message": "Rebuilding Chroma index", "percent": 38}
        params.persist_dir = str(new_persist_dir())
        clear_embedding_cache()

        yield {
            "stage": "embed",
            "message": f"Loading embedding model {params.embedding_model}",
            "percent": 40,
        }
        embeddings = build_embeddings(params.embedding_model)
        vectorstore = create_index(embeddings, params.persist_dir)

        total = len(chunks)
        for start in range(0, total, EMBED_BATCH_SIZE):
            batch = chunks[start : start + EMBED_BATCH_SIZE]
            add_chunk_batch(vectorstore, batch)
            done = min(start + EMBED_BATCH_SIZE, total)
            yield {
                "stage": "embed",
                "message": f"Embedding chunks {done}/{total}",
                "percent": 40 + int((done / total) * 50),
            }

        sources = sorted(pdf.name for pdf in pdfs)
        extra = {
            "num_pdfs": len(pdfs),
            "num_pages": len(documents),
            "num_chunks": len(chunks),
            "sources": sources,
        }
        save_index_meta(params, extra)
        prune_old_indexes(params.persist_dir)
        yield {
            "stage": "complete",
            "message": "Index updated",
            "percent": 100,
            "result": {
                "ok": True,
                "message": "Index rebuilt",
                "num_pdfs": extra["num_pdfs"],
                "num_pages": extra["num_pages"],
                "num_chunks": extra["num_chunks"],
                "sources": sources,
                "params": params.to_dict(),
                "persist_dir": params.persist_dir,
                "embedding_model": params.embedding_model,
                "chunk_method": params.chunk_method,
                "chunk_size": params.chunk_size,
                "chunk_overlap": params.chunk_overlap,
            },
        }

    def retrieve(self, query: str, k: int) -> dict[str, Any]:
        meta = load_index_meta()
        if not meta:
            raise FileNotFoundError("No index metadata found. Run Process first.")

        params = PipelineParams(
            embedding_model=meta["embedding_model"],
            chunk_method=meta["chunk_method"],
            chunk_size=int(meta["chunk_size"]),
            chunk_overlap=int(meta["chunk_overlap"]),
            k=k,
            data_dir=meta.get("data_dir", ""),
            persist_dir=meta["persist_dir"],
        )
        params.validate()
        embeddings = get_cached_embeddings(params.embedding_model)
        try:
            vectorstore = load_index(embeddings, params.persist_dir)
        except KeyError as exc:
            # Chroma versions before the collection configuration migration
            # persist a config that newer clients cannot deserialize.
            if "_type" not in str(exc):
                raise
            for _ in self.ingest(params):
                pass
            refreshed_meta = load_index_meta()
            if not refreshed_meta:
                raise RuntimeError("Index rebuild completed without metadata.") from exc
            embeddings = get_cached_embeddings(refreshed_meta["embedding_model"])
            vectorstore = load_index(embeddings, refreshed_meta["persist_dir"])
        result = retrieve_chunks(vectorstore, query, k)
        result["index"] = {
            "embedding_model": params.embedding_model,
            "chunk_method": params.chunk_method,
            "chunk_size": params.chunk_size,
            "chunk_overlap": params.chunk_overlap,
            "num_chunks": meta.get("num_chunks"),
            "num_pdfs": meta.get("num_pdfs"),
            "sources": meta.get("sources", []),
        }
        return result

    def status(self) -> dict[str, Any]:
        meta = load_index_meta()
        if not meta:
            return {
                "ready": False,
                "message": "No index yet. Choose parameters and hit Process.",
            }
        return {"ready": True, "index": meta}
