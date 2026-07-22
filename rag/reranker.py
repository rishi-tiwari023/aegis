"""
Cross-Encoder Re-Ranking Module
Phase 2 Task 1 deliverable by Member 4 (Akhil Pandey)

Re-ranks top-K vector search results using Cross-Encoder models
to improve precise document relevance.
"""

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class CrossEncoderReranker:
    """
    Re-ranks retrieved knowledge chunks using cross-encoder architecture.
    """

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model_name = model_name
        self.model = None
        self._is_loaded = False

    def load_model(self) -> bool:
        """Attempts to load sentence-transformers CrossEncoder."""
        try:
            from sentence_transformers import CrossEncoder
            logger.info(f"Loading CrossEncoder model {self.model_name}...")
            self.model = CrossEncoder(self.model_name)
            self._is_loaded = True
            return True
        except Exception as e:
            logger.warning(f"CrossEncoder model unavailable ({e}). Using lexical re-ranking fallback.")
            self._is_loaded = False
            return False

    def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Re-ranks input documents based on relevance to query.
        Document format: [{'text': str, 'source': str, ...}]
        """
        if not documents or not query:
            return []

        if self._is_loaded and self.model:
            try:
                pairs = [(query, doc.get("text", "")) for doc in documents]
                scores = self.model.predict(pairs)

                scored_docs = []
                for score, doc in zip(scores, documents):
                    doc_copy = dict(doc)
                    doc_copy["relevance_score"] = round(float(score), 4)
                    scored_docs.append(doc_copy)

                scored_docs.sort(key=lambda x: x["relevance_score"], reverse=True)
                return scored_docs[:top_k]
            except Exception as e:
                logger.error(f"Error during CrossEncoder reranking: {e}")

        # Fallback keyword overlap & similarity re-ranking
        query_words = set(query.lower().split())
        scored_docs = []

        for doc in documents:
            text = doc.get("text", "").lower()
            doc_words = set(text.split())
            overlap = len(query_words.intersection(doc_words))
            score = overlap / max(len(query_words), 1)

            doc_copy = dict(doc)
            doc_copy["relevance_score"] = round(min(1.0, score + 0.5), 4)
            scored_docs.append(doc_copy)

        scored_docs.sort(key=lambda x: x["relevance_score"], reverse=True)
        return scored_docs[:top_k]
