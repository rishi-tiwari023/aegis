from unittest.mock import MagicMock, patch

import pytest

from app.services.rag_service import RAGService


@pytest.fixture
def rag_service():
    with patch("chromadb.HttpClient"):
        service = RAGService()
        return service


def test_search_similar_chroma_unavailable():
    """Test fallback when ChromaDB is unavailable"""
    service = RAGService()
    service.collection = None

    results = service.search_similar("test query", top_k=1)
    assert len(results) == 1
    assert results[0]["id"] == "mock_id"


def test_search_similar_cache_hit(rag_service):
    """Test that search uses cache correctly"""
    rag_service.collection = MagicMock()

    rag_service.collection.query.return_value = {
        "ids": [["doc1"]],
        "documents": [["Test doc content"]],
        "metadatas": [[{"source": "test"}]],
    }

    results1 = rag_service.search_similar("test query", top_k=1)

    rag_service.collection.query.assert_called_once()

    assert len(results1) == 1
    assert results1[0]["id"] == "doc1"

    rag_service.collection.query.reset_mock()

    results2 = rag_service.search_similar("test query", top_k=1)

    rag_service.collection.query.assert_not_called()

    assert results1 == results2


def test_generate_fact_shield_report(rag_service):
    """Test mock generation logic"""
    with patch.object(rag_service, "search_similar") as mock_search:
        mock_search.return_value = [{"id": "doc1", "document": "context text"}]

        result = rag_service.generate_fact_shield_report("some claim")

        assert result["verdict"] == "PARTIALLY_TRUE"
        assert (
            "Generated response based on:" in result["evidence"][0]["content"]
        )
        assert len(result["sources"]) == 1


def test_generate_counter_narrative(rag_service):
    """Test mock generation logic"""
    with patch.object(rag_service, "search_similar") as mock_search:
        mock_search.return_value = [{"id": "doc1", "document": "context text"}]

        result = rag_service.generate_counter_narrative(
            "some text", tone="formal"
        )

        assert "Generated response based on:" in result["counter_narrative"]
        assert len(result["citations"]) == 1
