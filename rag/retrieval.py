"""Semantic retrieval with maximal marginal relevance (MMR)."""

from functools import lru_cache
import re
import unicodedata

import numpy as np

from rag.embeddings import Embedder
from rag.vector_store import get_collection


def normalize_query(query: str) -> str:
    if not isinstance(query, str):
        raise TypeError("query must be a string")

    query = unicodedata.normalize("NFKC", query).lower()
    query = "".join(
        " " if unicodedata.category(char).startswith("P") else char for char in query
    )
    query = re.sub(r"\s+", " ", query).strip()

    if not query:
        raise ValueError("query must contain searchable text")

    return query


class Retriever:
    def __init__(
        self,
        embedder=None,
        collection=None,
        min_similarity: float = 0.35,
        diversity_weight: float = 0.7,
    ):
        if not 0 <= min_similarity <= 1:
            raise ValueError("min_similarity must be between 0 and 1")
        if not 0 <= diversity_weight <= 1:
            raise ValueError("diversity_weight must be between 0 and 1")

        self.embedder = embedder
        self.collection = collection if collection is not None else get_collection()
        self.min_similarity = min_similarity
        # Higher values favor query relevance over diversity.
        self.diversity_weight = diversity_weight

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        cleaned = normalize_query(query)

        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer")

        count = self.collection.count()
        if count == 0:
            return []

        if self.embedder is None:
            self.embedder = Embedder()

        query_vector = self.embedder.encode([cleaned])[0]
        candidate_count = min(count, max(20, top_k * 4))

        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=candidate_count,
            include=["documents", "metadatas", "distances", "embeddings"],
        )

        candidates = []
        vectors = []

        for index, distance in enumerate(results["distances"][0]):
            similarity = float(np.clip(1.0 - distance, -1.0, 1.0))

            if not np.isfinite(similarity):
                raise ValueError("Non-finite retrieval similarity")

            if similarity < self.min_similarity:
                continue

            content = results["documents"][0][index]
            if not content or not content.strip():
                continue

            candidates.append(
                {
                    "content": content,
                    "metadata": {
                        **(results["metadatas"][0][index] or {}),
                        "chunk_id": results["ids"][0][index],
                    },
                    "score": similarity,
                }
            )
            vectors.append(results["embeddings"][0][index])

        if not candidates:
            return []

        matrix = np.asarray(vectors, dtype=float)
        norms = np.linalg.norm(matrix, axis=1)

        if not np.isfinite(matrix).all() or np.any(norms <= 0):
            raise ValueError("Invalid stored candidate embeddings")

        matrix = matrix / norms[:, None]
        relevance = np.asarray([item["score"] for item in candidates])

        selected = []
        remaining = list(range(len(candidates)))

        while remaining and len(selected) < top_k:
            if not selected:
                best = max(remaining, key=lambda index: relevance[index])
            else:
                redundancy = np.max(
                    matrix[remaining] @ matrix[selected].T,
                    axis=1,
                )
                mmr_scores = (
                    self.diversity_weight * relevance[remaining]
                    - (1 - self.diversity_weight) * redundancy
                )
                best = remaining[int(np.argmax(mmr_scores))]

            selected.append(best)
            remaining.remove(best)

        # Scores remain cosine similarities; order reflects MMR selection.
        return [candidates[index] for index in selected]

    def search(self, query: str, top_k: int = 5) -> dict:
        evidence = self.retrieve(query, top_k)
        return {
            "status": "evidence_found" if evidence else "insufficient_evidence",
            "message": (
                "Retrieved potentially relevant evidence."
                if evidence
                else "Insufficient evidence in the indexed knowledge base."
            ),
            "evidence": evidence,
        }


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()


def retrieve(query: str, top_k: int = 5) -> list[dict]:
    """Return ranked evidence; an empty list means no qualifying results."""
    return get_retriever().retrieve(query, top_k)
