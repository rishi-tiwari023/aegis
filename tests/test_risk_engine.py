"""
Unit tests for Real-Time Risk Scoring Engine
Phase 5 Task 1 deliverable by Member 4 (Akhil Pandey)
"""

from ml.scoring.risk_engine import RiskScoringEngine


def test_risk_engine_score_calculation():
    engine = RiskScoringEngine()
    res = engine.score("Targeted malicious payload attempt", detection_score=0.9, intent_label="PHISHING")

    assert "composite_score" in res
    assert "severity" in res
    assert 0 <= res["composite_score"] <= 100
    assert res["severity"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    assert res["severity"] in ["HIGH", "CRITICAL"]


def test_risk_engine_severity_boundary():
    engine = RiskScoringEngine()
    assert engine._get_severity(10) == "LOW"
    assert engine._get_severity(29) == "LOW"
    assert engine._get_severity(30) == "MEDIUM"
    assert engine._get_severity(69) == "MEDIUM"
    assert engine._get_severity(70) == "HIGH"
    assert engine._get_severity(89) == "HIGH"
    assert engine._get_severity(90) == "CRITICAL"


def test_risk_engine_batch_scoring():
    engine = RiskScoringEngine()
    texts = ["Sample text one", "Sample text two for testing"]
    batch_res = engine.score_batch(texts, detection_scores=[0.1, 0.85], intent_labels=["NEUTRAL", "PHISHING"])

    assert len(batch_res) == 2
    assert batch_res[0]["composite_score"] < batch_res[1]["composite_score"]
