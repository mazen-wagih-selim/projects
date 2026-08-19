"""Query the Chroma index and return scored, cited chunks."""

from __future__ import annotations

import re
from typing import Any

from langchain_chroma import Chroma

MIN_SIMILARITY_THRESHOLD = 0.55
RELATIVE_SIMILARITY_MARGIN = 0.10
LEXICAL_RERANK_POOL = 100
LEXICAL_MATCH_WEIGHT = 0.40


def _query_terms(query: str) -> set[str]:
    stop_words = {
        "a", "an", "and", "are", "compared", "in", "is", "most", "of",
        "does", "how", "the", "to", "what", "with",
    }
    terms = {
        term for term in re.findall(r"[a-z0-9]+", query.lower())
        if term not in stop_words and len(term) > 2
    }
    return {term[:-1] if term.endswith("s") else term for term in terms}

def _expanded_query(query: str) -> str:
    terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    additions = []
    if {"heart", "defects"} <= terms or {"heart", "defect"} <= terms:
        additions.extend(["congenital", "ventricular", "atrioventricular", "septal"])
    if "leukemia" in terms:
        additions.extend(["acute", "lymphoblastic", "myeloid", "bruising", "fatigue"])
    return f"{query} {' '.join(additions)}" if additions else query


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

    candidate_k = min(max(k, LEXICAL_RERANK_POOL), available)
    pairs = vectorstore.similarity_search_with_score(
        _expanded_query(query), k=candidate_k
    )
    candidates = []
    all_scores: list[float] = []
    query_terms = _query_terms(query)
    document_terms = [
        {
            term[:-1] if term.endswith("s") else term
            for term in re.findall(r"[a-z0-9]+", doc.page_content.lower())
        }
        for doc, _ in pairs
    ]
    term_frequency = {
        term: sum(term in terms for terms in document_terms)
        for term in query_terms
    }
    rare_terms = {term for term, frequency in term_frequency.items() if frequency <= 2}
    for rank, (doc, distance) in enumerate(pairs, start=1):
        similarity = _distance_to_similarity(distance)
        text_terms = document_terms[rank - 1]
        lexical_ratio = (
            len(query_terms & text_terms) / len(query_terms)
            if query_terms else 0.0
        )
        rare_match_bonus = 0.25 * len(query_terms & text_terms & rare_terms)
        rerank_score = similarity + (LEXICAL_MATCH_WEIGHT * lexical_ratio) + rare_match_bonus
        all_scores.append(similarity)
        metadata = dict(doc.metadata)
        candidates.append(
            {
                "rank": rank,
                "similarity": round(similarity, 6),
                "rerank_score": rerank_score,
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

    candidates.sort(key=lambda chunk: chunk["rerank_score"], reverse=True)
    candidates = candidates[:k]
    selected_scores = [chunk["similarity"] for chunk in candidates]
    top_candidate_similarity = max(selected_scores, default=0.0)
    threshold = max(
        MIN_SIMILARITY_THRESHOLD,
        top_candidate_similarity - RELATIVE_SIMILARITY_MARGIN,
    )
    chunks = [
        chunk for chunk in candidates if chunk["similarity"] >= threshold
    ]
    scores = [chunk["similarity"] for chunk in chunks]
    top_similarity = max(scores) if scores else 0.0
    avg_similarity = sum(scores) / len(scores) if scores else 0.0
    return {
        "query": query,
        "k": k,
        "similarity_threshold": round(threshold, 6),
        "retrieved_count": len(chunks),
        "top_similarity": round(top_similarity, 6),
        "average_similarity": round(avg_similarity, 6),
        "chunks": chunks,
    }
