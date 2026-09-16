"""
Unit tests for Fact-Shield Report Generator
Phase 5 Task 1 deliverable by Member 4 (Akhil Pandey)
"""

from rag.fact_shield import FactShieldReportGenerator


def test_fact_shield_verdict_true():
    gen = FactShieldReportGenerator()
    claim = "The election date was officially confirmed for November."
    evidence = [
        {"text": "Official election commission confirmed date in November.", "source": "Reuters", "stance": "SUPPORTS", "relevance_score": 0.92}
    ]
    report = gen.generate_report(claim, evidence)

    assert report["verdict"] == "TRUE"
    assert report["confidence"] > 0.8
    assert report["sources_consulted"] == 1


def test_fact_shield_verdict_false():
    gen = FactShieldReportGenerator()
    claim = "Vaccines contain microchips."
    evidence = [
        {"text": "Extensive lab testing disproves microchip claims.", "source": "FactCheck.org", "stance": "REFUTES", "relevance_score": 0.95}
    ]
    report = gen.generate_report(claim, evidence)

    assert report["verdict"] == "FALSE"
    assert report["confidence"] > 0.8


def test_fact_shield_empty_evidence():
    gen = FactShieldReportGenerator()
    report = gen.generate_report("Unsubstantiated obscure claim", [])
    assert report["verdict"] == "UNVERIFIED"
    assert report["confidence"] == 0.20
