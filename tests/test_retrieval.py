import pytest

from rag.retrieval import Retriever, normalize_query


class StubEmbedder:
    def encode(self, texts):
        return [[1.0, 0.0] for _ in texts]


class StubCollection:
    def count(self):
        return 3

    def query(self, **kwargs):
        return {
            "ids": [["a", "b", "c"]],
            "documents": [["First evidence", "Near duplicate", "Different evidence"]],
            "metadatas": [[{}, {}, {}]],
            "distances": [[0.1, 0.11, 0.3]],
            "embeddings": [[[1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]],
        }


def make_retriever(**kwargs):
    return Retriever(
        embedder=StubEmbedder(),
        collection=StubCollection(),
        **kwargs,
    )


def test_query_normalization():
    assert normalize_query("  HELLO,\nWorld! ") == "hello world"


def test_mmr_selects_diverse_evidence():
    results = make_retriever().retrieve("Example query", top_k=2)
    assert [item["metadata"]["chunk_id"] for item in results] == ["a", "c"]
    assert results[0]["score"] == pytest.approx(0.9)
    assert set(results[0]) == {"content", "metadata", "score"}


def test_threshold_filters_all_candidates():
    result = make_retriever(min_similarity=0.95).search("Example query")
    assert result["status"] == "insufficient_evidence"
    assert result["evidence"] == []


@pytest.mark.parametrize("top_k", [0, -1, True, 1.5])
def test_invalid_top_k(top_k):
    with pytest.raises(ValueError):
        make_retriever().retrieve("Example query", top_k=top_k)


def test_empty_query():
    with pytest.raises(ValueError):
        make_retriever().retrieve("   ")


def test_empty_collection_skips_embedding():
    class EmptyCollection:
        def count(self):
            return 0

    class FailIfCalled:
        def encode(self, texts):
            raise AssertionError("Embedding should not run")

    retriever = Retriever(
        embedder=FailIfCalled(),
        collection=EmptyCollection(),
    )
    assert retriever.retrieve("Example query") == []


def test_database_failure_is_not_reported_as_no_evidence():
    class BrokenCollection(StubCollection):
        def query(self, **kwargs):
            raise RuntimeError("Database unavailable")

    retriever = Retriever(
        embedder=StubEmbedder(),
        collection=BrokenCollection(),
    )
    with pytest.raises(RuntimeError, match="Database unavailable"):
        retriever.search("Example query")
