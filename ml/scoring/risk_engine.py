"""
Real-Time Composite Risk Scoring Engine

Computes continuous composite threat risk scores (0-100) and severity bands
from transformer detection scores, intent classification, and stylometry features.
"""

import functools
import time
from typing import Any, Dict, List, Optional

from ml.features.stylometry import extract_stylometric_features


class RiskScoringEngine:
    """
    Stateful real-time risk engine configured with configurable weights and caching.
    """

    def __init__(
        self,
        weight_detection: float = 0.50,
        weight_intent: float = 0.30,
        weight_stylometry: float = 0.20,
        cache_size: int = 1024,
    ):
        self.w_det = weight_detection
        self.w_intent = weight_intent
        self.w_sty = weight_stylometry
        self.cache_size = cache_size
        self._cache: Dict[str, Dict[str, Any]] = {}

        # Intent weight factors
        self.intent_threat_weights = {
            "PHISHING": 0.95,
            "PROPAGANDA": 0.85,
            "DISINFORMATION": 0.90,
            "MALICIOUS": 0.88,
            "NEUTRAL": 0.15,
            "HUMAN": 0.05,
        }

    def _get_severity(self, composite_score: int) -> str:
        """Categorizes score into standardized severity bands."""
        if composite_score >= 90:
            return "CRITICAL"
        elif composite_score >= 70:
            return "HIGH"
        elif composite_score >= 30:
            return "MEDIUM"
        else:
            return "LOW"

    def compute_composite_score(
        self,
        detection_score: float,
        intent_label: str = "NEUTRAL",
        stylometry: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """
        Calculates composite risk score (0-100) from component metrics.
        """
        det_component = max(0.0, min(1.0, detection_score))

        intent_weight_factor = self.intent_threat_weights.get(
            intent_label.upper(), 0.30
        )
        intent_component = intent_weight_factor

        # Stylometry anomaly indicator score
        sty_component = 0.50
        if stylometry:
            # Low perplexity + low burstiness is a characteristic AI pattern
            ppl = stylometry.get("perplexity", 50.0)
            burst = stylometry.get("burstiness", 0.0)

            anom = 0.0
            if ppl < 25.0:
                anom += 0.4
            if burst < 0.1:
                anom += 0.4
            sty_component = max(0.1, min(0.95, anom + 0.2))

        weighted_val = (
            (self.w_det * det_component)
            + (self.w_intent * intent_component)
            + (self.w_sty * sty_component)
        )

        composite_score = int(round(weighted_val * 100))
        composite_score = max(0, min(100, composite_score))
        severity = self._get_severity(composite_score)

        return {
            "composite_score": composite_score,
            "severity": severity,
            "detection_score": round(det_component, 4),
            "intent": intent_label.upper(),
            "stylometric_summary": {
                "score": round(sty_component, 4),
                "perplexity": stylometry.get("perplexity", 0.0) if stylometry else 0.0,
                "burstiness": stylometry.get("burstiness", 0.0) if stylometry else 0.0,
            },
        }

    def score(
        self, text: str, detection_score: float = 0.5, intent_label: str = "NEUTRAL"
    ) -> Dict[str, Any]:
        """
        Full continuous scoring for a single text payload.
        """
        if not text or len(text.strip()) == 0:
            return self.compute_composite_score(0.0, "NEUTRAL", None)

        text_key = hash(text)
        if text_key in self._cache:
            return self._cache[text_key]

        start_time = time.time()
        stylometry = extract_stylometric_features(text)
        res = self.compute_composite_score(detection_score, intent_label, stylometry)
        res["latency_ms"] = round((time.time() - start_time) * 1000, 2)

        if len(self._cache) < self.cache_size:
            self._cache[text_key] = res

        return res

    def score_batch(
        self,
        texts: List[str],
        detection_scores: Optional[List[float]] = None,
        intent_labels: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Batch risk scoring for multi-item streams.
        """
        results = []
        for i, t in enumerate(texts):
            det = (
                detection_scores[i]
                if detection_scores and i < len(detection_scores)
                else 0.5
            )
            intent = (
                intent_labels[i]
                if intent_labels and i < len(intent_labels)
                else "NEUTRAL"
            )
            results.append(self.score(t, det, intent))
        return results
