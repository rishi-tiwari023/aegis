from unittest.mock import patch

from app.api.deps import get_rag_service


def test_rag_pipeline_end_to_end_mocked():
    """Test the full flow from service initialization to generation."""
    with patch("chromadb.HttpClient"):
        rag_service = get_rag_service()

        rag_service.collection = None

        claim = "The sky is green."
        report = rag_service.generate_fact_shield_report(claim)

        assert report["verdict"] in [
            "TRUE",
            "FALSE",
            "UNVERIFIED",
            "PARTIALLY_TRUE",
        ]
        assert "evidence" in report
        assert len(report["sources"]) > 0

        text = "This is a harmful narrative."
        cn = rag_service.generate_counter_narrative(text, tone="persuasive")

        assert "counter_narrative" in cn
        assert "citations" in cn
        assert cn["evidence_strength"] > 0
