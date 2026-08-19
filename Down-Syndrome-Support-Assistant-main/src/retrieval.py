"""Query the Chroma index and return scored, cited chunks."""

from __future__ import annotations

from typing import Any

from langchain_chroma import Chroma


def _distance_to_similarity(distance: float) -> float:
    """Convert Chroma cosine distance to a 0–1 similarity score."""
    similarity = 1.0 - float(distance)
    return max(0.0, min(1.0, similarity))


def retrieve_chunks(vectorstore: Chroma, query: str, k: int) -> dict[str, Any]:
    query = query.strip()
    if not query:
        raise ValueError("Query cannot be empty.")

    collection = vectorstore._collection
    available = collection.count()
    k = min(k, available) if available else k
    if available == 0:
        raise ValueError("The index is empty. Run Process first.")

    pairs = vectorstore.similarity_search_with_score(query, k=k)
    chunks = []
    scores: list[float] = []
    for rank, (doc, distance) in enumerate(pairs, start=1):
        similarity = _distance_to_similarity(distance)
        scores.append(similarity)
        metadata = dict(doc.metadata)
        chunks.append(
            {
                "rank": rank,
                "similarity": round(similarity, 6),
                "distance": round(float(distance), 6),
                "text": doc.page_content,
                "citation": metadata.get("citation"),
                "filename": metadata.get("filename"),
                "page_label": metadata.get("page_label"),
                "chunk_id": metadata.get("chunk_id"),
                "chunk_index": metadata.get("chunk_index"),
                "metadata": metadata,
            }
        )

    top_similarity = max(scores) if scores else 0.0
    avg_similarity = sum(scores) / len(scores) if scores else 0.0
    return {
        "query": query,
        "k": k,
        "retrieved_count": len(chunks),
        "top_similarity": round(top_similarity, 6),
        "average_similarity": round(avg_similarity, 6),
        "chunks": chunks,
    }
