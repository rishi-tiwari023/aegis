import logging
import time
from typing import Any, Dict, List, Optional

from cachetools import TTLCache

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
except ImportError:
    chromadb = None


# Mock LangChain until real integration
class MockLangChainLLM:
    def invoke(self, prompt: str) -> str:
        return f"Generated response based on: {prompt[:50]}..."


from app.core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        self.cache = TTLCache(maxsize=1000, ttl=settings.RAG_CACHE_TTL_SECONDS)
        self.chroma_client = None
        self.collection = None
        self.llm = MockLangChainLLM()

        if chromadb:
            try:
                self.chroma_client = chromadb.HttpClient(
                    host=settings.CHROMADB_HOST or "localhost",
                    port=settings.CHROMADB_PORT or 8000,
                )
                self.chroma_client.heartbeat()
                self.collection = self.chroma_client.get_or_create_collection(
                    name=settings.CHROMADB_COLLECTION_NAME
                )
                logger.info("Successfully connected to ChromaDB")
            except Exception as e:
                logger.warning(
                    f"Failed to connect to ChromaDB: {e}. Running in degraded mode."
                )
                self.chroma_client = None

    def search_similar(
        self, query: str, top_k: int = 3
    ) -> List[Dict[str, Any]]:
        """Retrieve similar documents from ChromaDB."""
        if not self.collection:
            return [
                {
                    "id": "mock_id",
                    "document": "Mock document because ChromaDB is unavailable.",
                    "metadata": {},
                }
            ]

        cache_key = f"search_{query}_{top_k}"
        if cache_key in self.cache:
            logger.debug("Cache hit for search")
            return self.cache[cache_key]

        try:
            results = self.collection.query(
                query_texts=[query], n_results=top_k
            )

            formatted_results = []
            if (
                results
                and results.get("documents")
                and len(results["documents"]) > 0
            ):
                for i in range(len(results["documents"][0])):
                    doc = {
                        "id": results["ids"][0][i] if "ids" in results else "",
                        "document": results["documents"][0][i],
                        "metadata": (
                            results["metadatas"][0][i]
                            if "metadatas" in results and results["metadatas"]
                            else {}
                        ),
                    }
                    formatted_results.append(doc)

            self.cache[cache_key] = formatted_results
            return formatted_results
        except Exception as e:
            logger.error(f"Error querying ChromaDB: {e}")
            return [
                {
                    "id": "error",
                    "document": "Error retrieving context.",
                    "metadata": {},
                }
            ]

    def generate_fact_shield_report(self, claim: str) -> Dict[str, Any]:
        """Mock Fact-Shield generator"""
        cache_key = f"verify_{claim}"
        if cache_key in self.cache:
            logger.debug("Cache hit for verify")
            return self.cache[cache_key]

        context_docs = self.search_similar(claim)
        context_str = "\n".join([d.get("document", "") for d in context_docs])

        prompt = f"Verify this claim: {claim}\nContext: {context_str}"
        generation = self.llm.invoke(prompt)

        result = {
            "verdict": "PARTIALLY_TRUE",
            "confidence": 0.75,
            "evidence": [{"content": generation, "source": "mock_llm"}],
            "sources": context_docs,
        }

        self.cache[cache_key] = result
        return result

    def generate_counter_narrative(
        self, text: str, tone: str = "neutral"
    ) -> Dict[str, Any]:
        """Mock counter-narrative generator"""
        cache_key = f"counternarrative_{text}_{tone}"
        if cache_key in self.cache:
            logger.debug("Cache hit for counter-narrative")
            return self.cache[cache_key]

        context_docs = self.search_similar(text)
        context_str = "\n".join([d.get("document", "") for d in context_docs])

        prompt = f"Write a {tone} counter-narrative for: {text}\nContext: {context_str}"
        generation = self.llm.invoke(prompt)

        result = {
            "counter_narrative": generation,
            "citations": context_docs,
            "evidence_strength": 0.8,
        }

        self.cache[cache_key] = result
        return result
