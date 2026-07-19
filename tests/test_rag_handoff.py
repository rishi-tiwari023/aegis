from rag.fact_shield import FactShieldReportGenerator
from rag.handoff import generate_retrieval_report


class StubRetriever:
    def __init__(self, results):
        self.results = results

    def retrieve(self, query, top_k=5):
        return self.results[:top_k]


def test_high_similarity_neutral_evidence_does_not_verify_claim():
    evidence = [
        {
            "text": "Related information.",
            "source": "Test source",
            "source_url": "https://example.org/article",
            "relevance_score": 0.99,
            "stance": "NEUTRAL",
        }
    ]
    report = FactShieldReportGenerator().generate_report(
        "A claim requiring verification.", evidence
    )
    assert report["verdict"] == "UNVERIFIED"


def test_handoff_preserves_evidence_and_counts_unique_urls():
    item = {
        "content": "Relevant reference text.",
        "metadata": {
            "source_name": "Test source",
            "source_url": "https://example.org/article",
        },
        "score": 0.99,
    }
    report = generate_retrieval_report(
        "A claim requiring verification.",
        retriever=StubRetriever([item, item]),
    )
    assert report["verdict"] == "UNVERIFIED"
    assert report["retrieval_status"] == "evidence_found"
    assert report["sources_consulted"] == 1
    assert len(report["evidence"]) == 2
    assert report["evidence"][0]["text"] == item["content"]
    assert report["evidence"][0]["relevance_score"] == 0.99


def test_empty_retrieval_reports_insufficient_evidence():
    report = generate_retrieval_report(
        "An unsupported claim.",
        retriever=StubRetriever([]),
    )
    assert report["verdict"] == "UNVERIFIED"
    assert report["retrieval_status"] == "insufficient_evidence"
    assert report["evidence"] == []
    assert report["sources_consulted"] == 0
