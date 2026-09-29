"""Adapt retrieved chunks to Fact-Shield's evidence format."""

from rag.fact_shield import FactShieldReportGenerator
from rag.retrieval import get_retriever


def to_fact_shield_evidence(results: list[dict]) -> list[dict]:
    evidence = []

    for result in results:
        metadata = result["metadata"]
        evidence.append(
            {
                "text": result["content"],
                "source": metadata.get("source_name", "Unknown"),
                "source_url": metadata.get("source_url", ""),
                "relevance_score": result["score"],
                "stance": "NEUTRAL",
            }
        )

    return evidence


def generate_retrieval_report(
    claim: str,
    top_k: int = 5,
    retriever=None,
) -> dict:
    if retriever is None:
        retriever = get_retriever()

    results = retriever.retrieve(claim, top_k=top_k)
    evidence = to_fact_shield_evidence(results)

    report = FactShieldReportGenerator().generate_report(
        claim,
        evidence,
        context_notes=(
            "Retrieval measures relevance only. Claim-specific stance "
            "verification has not been performed."
        ),
    )

    report["sources_consulted"] = len(
        {item["source_url"] for item in evidence if item["source_url"]}
    )
    report["retrieval_status"] = (
        "evidence_found" if evidence else "insufficient_evidence"
    )
    return report
